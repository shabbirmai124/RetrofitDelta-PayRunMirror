import datetime as dt
import re
import uuid
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import duckdb
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .demo import SITES, simulate
from .model import ENGINE, ROOT, analyze, parse_csv, to_csv
from .storage import Store

Text = Annotated[str, Field(min_length=1, max_length=100)]


class Upload(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )
    name: Text
    city: Text
    kind: Text
    measure: Text
    area: float = Field(ge=1, le=1e9)
    upgrade: str = Field(max_length=7)
    csv: str = Field(max_length=200000)

    @field_validator("area", mode="before")
    @classmethod
    def numeric_area(cls, value):
        # The web form submits a decimal string. JSON booleans are not areas.
        if isinstance(value, bool):
            raise ValueError("Enter a numeric floor area.")
        return value

    @field_validator("csv", mode="before")
    @classmethod
    def csv_bytes(cls, value):
        if isinstance(value, str) and len(value.encode("utf-8")) > 200000:
            raise ValueError("File exceeds 200 KB.")
        return value


class Inspection(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    inspector: Text
    date: dt.date
    category: Literal["HVAC", "Lighting", "Solar", "Meter", "Envelope", "Other"]
    status: Literal["Follow up", "Observed", "Resolved"]
    note: str = Field(min_length=1, max_length=2000)

    @field_validator("date", mode="before")
    @classmethod
    def calendar_day(cls, value):
        if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError("Use YYYY-MM-DD for inspection dates.")
        return value


def compile_site(data, key, rev=1, truth=None):
    try:
        rows = parse_csv(data.csv)
        result = analyze(rows, data.upgrade, data.area)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return dict(
        **data.model_dump(exclude={"csv"}),
        id=key,
        rev=rev,
        truth=truth,
        rows=rows,
        result=result,
    )


def summarize(items):
    if not items:
        return []
    with duckdb.connect(config={"threads": 1}) as conn:
        conn.execute(
            "CREATE TABLE points (period VARCHAR, actual DOUBLE, baseline DOUBLE, saved DOUBLE, cost DOUBLE, carbon DOUBLE, solar DOUBLE)"
        )
        conn.executemany(
            "INSERT INTO points VALUES (?,?,?,?,?,?,?)",
            [
                (
                    r["month"],
                    r["kwh"],
                    r["expected"],
                    r["saved"],
                    r["cost"],
                    r["carbon"],
                    r["solar_kwh"],
                )
                for item in items
                for r in item["rows"]
                if "expected" in r
            ],
        )
        data = conn.execute(
            "SELECT period, count(*), sum(actual), sum(baseline), sum(saved), sum(cost),sum(carbon),sum(solar) FROM points GROUP BY period ORDER BY period"
        ).fetchall()
    return [
        dict(
            zip(
                [
                    "month",
                    "count",
                    "kwh",
                    "expected",
                    "saved",
                    "cost",
                    "carbon",
                    "solar_kwh",
                ],
                r,
            )
        )
        for r in data
    ]


def create_app(location=None):
    store = Store(location)

    @asynccontextmanager
    async def lifespan(app):
        examples = []
        for i in range(len(SITES)):
            d, truth = simulate(i)
            examples.append(compile_site(Upload(**d), f"demo-{i + 1}", truth=truth))
        store.init(examples)
        yield

    app = FastAPI(
        title="RetrofitDelta", lifespan=lifespan, redoc_url=None, docs_url=None
    )

    @app.middleware("http")
    async def guard(request: Request, call_next):
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        if not re.fullmatch(
            r"(localhost|127\.0\.0\.1|testserver)(:\d{1,5})?", host
        ) or (origin and origin != f"http://{host}"):
            return JSONResponse({"detail": "Local requests only."}, 403)
        if (
            request.method in ("POST", "PUT", "DELETE")
            and request.headers.get("x-retrofit") != "1"
        ):
            return JSONResponse({"detail": "Missing local client header."}, 403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(KeyError)
    async def missing(request, exc):
        return JSONResponse({"detail": "Building or revision not found."}, 404)

    @app.get("/api/portfolio")
    def portfolio(demo: bool = True):
        items = store.all(demo)
        return {
            "sites": items,
            "series": summarize(items),
            "engine": "Rust + SciPy" if ENGINE.is_file() else "NumPy + SciPy",
            "db": "PostgreSQL" if store.pg else "SQLite",
        }

    @app.post("/api/preview")
    def preview(data: Upload):
        return compile_site(data, "preview")

    @app.post("/api/sites", status_code=201)
    def add(data: Upload):
        item = compile_site(data, uuid.uuid4().hex)
        store.create(item)
        return item

    @app.put("/api/sites/{key}")
    def replace(key: str, rev: int, data: Upload):
        item = compile_site(data, key, rev + 1)
        if not store.replace(item):
            raise HTTPException(
                409,
                "Cannot replace this version. Reload and check the current building.",
            )
        return item

    @app.delete("/api/sites/{key}")
    def delete(key: str, rev: int):
        if not store.delete(key, rev):
            raise HTTPException(
                409, "Reload the current version. Demo buildings are protected."
            )
        return {"deleted": True}

    @app.post("/api/sites/{key}/notes", status_code=201)
    def note(key: str, data: Inspection):
        now = dt.datetime.now(dt.UTC)
        doc = dict(
            **data.model_dump(mode="json"), id=now.isoformat() + uuid.uuid4().hex
        )
        store.note(key, doc)
        return doc

    def download(raw, name):
        return Response(
            raw,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
        )

    @app.get("/api/template.csv")
    def template():
        return download(simulate(0)[0]["csv"], "example-2025-01")

    @app.get("/api/sites/{key}/readings.csv")
    def readings(key: str, rev: int | None = None):
        item = store.get(key, rev)
        return download(to_csv(item["rows"]), f"readings-{item['id']}-v{item['rev']}")

    @app.get("/api/sites/{key}/report")
    def report(key: str, rev: int | None = None):
        item = store.get(key, rev)
        return JSONResponse(
            item,
            headers={
                "Content-Disposition": f"attachment; filename=report-{item['id']}-v{item['rev']}.json"
            },
        )

    app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="web")
    return app
