import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  LayoutDashboard,
  Building2,
  ClipboardCheck,
  FileText,
  Calculator,
  BookOpen,
  ArrowLeft,
  ArrowRight,
  Plus,
  Printer,
  Search,
  Download,
  Trash2,
  Upload,
  Menu,
  X,
  CalendarDays,
  Check,
  TriangleAlert,
  PanelsTopLeft,
  Factory,
  GraduationCap,
  Store,
  House,
  Sun,
} from "lucide-react";
import { api, num, date, path, money, period, Portfolio, Site } from "./data";
import { Metrics, Chart, Ranking } from "./charts";
import { Importer, Dialog, InspectionForm, Scenario } from "./forms";

const pages = [
  "Overview",
  "Buildings",
  "Inspections",
  "Scenarios",
  "Reports",
  "Methodology",
] as const;
type Page = (typeof pages)[number];
const icons = [
  LayoutDashboard,
  Building2,
  ClipboardCheck,
  Calculator,
  FileText,
  BookOpen,
];
const desc = [
  "Track energy performance across your buildings.",
  "Compare electricity use, floor area and savings.",
  "Record site visits and maintenance findings.",
  "Estimate payback for a proposed improvement.",
  "Review model results and export evidence.",
  "How RetrofitDelta calculates electricity savings.",
];

function Buildings({
  sites,
  open,
}: {
  sites: Site[];
  open: (s: Site) => void;
}) {
  const [q, search] = useState(""),
    [sort, order] = useState("Name");
  const rows = sites
    .filter((s) =>
      [s.name, s.city, s.kind, s.measure]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Name"
        ? a.name.localeCompare(b.name)
        : sort === "Savings"
          ? b.result.saved - a.result.saved
          : a.result.eui - b.result.eui,
    );
  return (
    <section className="panel buildings">
      <div className="between wrap">
        <h2>
          Building performance <small>{sites.length}</small>
        </h2>
        <div className="flex wrap">
          <label className="search">
            <Search />
            <input
              aria-label="Search buildings"
              placeholder="Search buildings"
              value={q}
              onChange={(e) => search(e.target.value)}
            />
          </label>
          <select
            aria-label="Sort buildings"
            value={sort}
            onChange={(e) => order(e.target.value)}
          >
            <option>Name</option>
            <option>Savings</option>
            <option>Lowest EUI</option>
          </select>
        </div>
      </div>
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Building",
                "Actual MWh",
                "Saved MWh",
                "Savings",
                "Cost savings",
                "EUI¹",
                "95% interval²",
                "",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((s) => {
              const Icon =
                (
                  {
                    Industrial: Factory,
                    Education: GraduationCap,
                    Retail: Store,
                    Residential: House,
                    Office: Building2,
                  } as Record<string, typeof Factory>
                )[s.kind] || Building2;
              const r = s.result,
                uncertain = r.low <= 0 && r.high >= 0;
              return (
                <tr key={s.id} onClick={() => open(s)}>
                  <td>
                    <button className="site">
                      <span className="mini">
                        <Icon size={18} />
                      </span>
                      <span>
                        {s.name}
                        <small>
                          {s.city} · {s.kind}
                        </small>
                      </span>
                    </button>
                  </td>
                  <td>{num(r.actual / 1000, 1)}</td>
                  <td>{num(r.saved / 1000, 1)}</td>
                  <td className={r.pct > 0 ? "green" : ""}>{num(r.pct, 1)}%</td>
                  <td>{money(r.cost)}</td>
                  <td>{num(r.eui, 1)}</td>
                  <td>
                    <span
                      className={
                        uncertain || r.high < 0 ? "pill amber" : "pill"
                      }
                    >
                      {uncertain ? <TriangleAlert /> : <Check />}
                      {uncertain
                        ? "Includes zero"
                        : r.high < 0
                          ? "Increase"
                          : "Reduction"}
                    </span>
                  </td>
                  <td>
                    <ArrowRight size={16} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {!rows.length && <p>No buildings match this search.</p>}
      <small>
        ¹ Gross kWh/m² over each building’s latest 12 months. ² Model interval
        for cumulative savings. Review site diagnostics before drawing
        conclusions.
      </small>
    </section>
  );
}

function Inspections({ s, add }: { s: Site; add: () => void }) {
  return (
    <section className="panel">
      <div className="between wrap">
        <h2>Site inspections</h2>
        <button className="outline noPrint" onClick={add}>
          <Plus />
          Record inspection
        </button>
      </div>
      {s.notes.length === 0 ? (
        <p>No visits recorded for {s.name}.</p>
      ) : (
        s.notes.map((n) => (
          <article key={n.id}>
            <div className="between wrap">
              <b>
                {n.category} · {n.inspector}
              </b>
              <span
                className={"pill " + (n.status === "Follow up" ? "amber" : "")}
              >
                {n.status}
              </span>
            </div>
            <small>{n.date}</small>
            <p>{n.note}</p>
          </article>
        ))
      )}
    </section>
  );
}
function Report({ s, inspect }: { s: Site; inspect: () => void }) {
  const r = s.result,
    post = s.rows.slice(r.baseline),
    [rev, setRev] = useState(s.rev);
  return (
    <>
      <div className="panel intro">
        <div className="between wrap">
          <div>
            <h2>{s.measure}</h2>
            <p>
              {s.city} · {s.kind} · {num(s.area)} m² · Revision {s.rev}
            </p>
          </div>
          <div className="flex noPrint wrap">
            <select
              aria-label="Revision"
              value={rev}
              onChange={(e) => setRev(Number(e.target.value))}
            >
              {Array.from({ length: s.rev }, (_, i) => (
                <option value={i + 1} key={i}>
                  Revision {i + 1}
                </option>
              ))}
            </select>
            <a className="outline" href={path(s) + "/readings.csv?rev=" + rev}>
              <Download />
              CSV
            </a>
            <a className="outline" href={path(s) + "/report?rev=" + rev}>
              <Download />
              Model JSON
            </a>
          </div>
        </div>
        <p>
          Baseline {date(s.rows[0].month)} –{" "}
          {date(s.rows[r.baseline - 1].month)} · Reporting {period(s)}{" "}
          {s.truth !== null ? " · Simulated data" : ""}
        </p>
      </div>
      <Metrics p={post} />
      <div className="split">
        <Chart p={post} />
        <section className="panel confidence">
          <h2>Estimated savings</h2>
          <strong>{num(r.saved / 1000, 1)} MWh</strong>
          <p>95% prediction interval</p>
          <b>
            {num(r.low / 1000, 1)} to {num(r.high / 1000, 1)} MWh
          </b>
          <hr />
          <p>
            {r.low > 0
              ? "The model indicates a reduction."
              : r.high < 0
                ? "The model indicates higher use."
                : "This interval includes zero. The evidence for a reduction is inconclusive."}
          </p>
          {s.truth !== null && (
            <div className="callout">
              Simulated savings {num(s.truth / 1000, 1)} MWh
              <br />
              Estimation error {num((r.saved - s.truth) / 1000, 1)} MWh
            </div>
          )}
        </section>
      </div>
      <section className="panel">
        <h2>Energy and billing</h2>
        <div className="facts">
          {[
            ["Adjusted baseline", num(r.expected) + " kWh"],
            ["Solar generation", num(r.solar) + " kWh"],
            ["Estimated grid charges", money(r.bill)],
            ["12-month EUI", num(r.eui, 1) + " kWh/m²"],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
        <small>
          Monthly net energy charges only. Gross load includes on-site
          generation used by this building. Solar exports receive no credit.
        </small>
        <details>
          <summary>
            <Sun size={15} /> Monthly readings and bills
          </summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Month",
                    "Load kWh",
                    "Solar kWh",
                    "°C",
                    "Occupied",
                    "Hours",
                    "USD/kWh",
                    "kg/kWh",
                    "Grid bill",
                  ].map((k) => (
                    <th key={k}>{k}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {s.rows.map((row) => (
                  <tr key={row.month}>
                    {[
                      row.month,
                      num(row.kwh),
                      num(row.solar_kwh),
                      row.temp_c,
                      row.occupancy_pct + "%",
                      row.hours,
                      row.rate_usd,
                      row.kg_per_kwh,
                      money(row.bill),
                    ].map((v, i) => (
                      <td key={i}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      </section>
      <div className="equal">
        <section className="panel">
          <h2>Model diagnostics</h2>
          <p>
            Six-month holdout CV(RMSE) {num(r.holdout, 2)}% · Residual standard
            error {num(r.sigma)} kWh · {r.df} residual degrees of freedom
          </p>
          {r.flags.map((t) => (
            <p className="warning" key={t}>
              {t}
            </p>
          ))}
          <details>
            <summary>Regression coefficients</summary>
            {Object.entries(r.terms).map(([k, v]) => (
              <p key={k} className="between">
                {k}
                <b>{num(v, 4)}</b>
              </p>
            ))}
          </details>
        </section>
        <section className="panel">
          <h2>Maintenance review</h2>
          {r.advice.map((t) => (
            <p key={t}>{t}</p>
          ))}
          <small>
            These suggestions require confirmation by a qualified reviewer.
          </small>
        </section>
      </div>
      <Inspections s={s} add={inspect} />
      <p>
        Prepared for engineering review. Estimates depend on baseline stability,
        reported conditions and the selected meter boundary. A model interval
        does not establish causality.
      </p>
    </>
  );
}

function Method() {
  return (
    <section className="panel method">
      <h2>What would this building have used without the upgrade?</h2>
      <p>
        RetrofitDelta fits one model per building using only pre-upgrade months.
        Each month’s energy is modeled using days, heating and cooling
        degree-days, occupancy-weighted days, operating hours and an annual sine
        and cosine pair. Degree-days approximate heating below 18°C and cooling
        above 22°C from monthly mean temperature.
      </p>
      <h3>Energy saved = adjusted baseline − actual load</h3>
      <p>
        Applying the fitted model to post-upgrade conditions gives the adjusted
        baseline. Negative savings mean consumption exceeded the prediction. A
        six-month holdout checks prediction error before refitting all baseline
        months.
      </p>
      <h3>Uncertainty and review</h3>
      <p>
        The 95% prediction interval includes regression uncertainty and
        unexplained monthly variation, assuming independent, normally
        distributed, constant-variance errors. Meter bias, changed building use
        and correlated errors can invalidate it. Investigate warnings and check
        engineering records before relying on estimates.
      </p>
      <h3>Inputs and assumptions</h3>
      <p>
        Use consecutive calendar months, one gross site electricity meter
        boundary, occupancy in percent, total operating hours, solar production
        in kWh, marginal USD per kWh and kilograms CO₂e per kWh. Enter zero for
        solar when absent. Enter the first full month under the upgrade as the
        reporting start.
      </p>
      <p>
        Cost savings and avoided emissions use each month’s estimated reduction
        and supplied factors. Grid charges approximate monthly net purchases
        without demand charges, fixed fees, taxes or export credits. The
        portfolio combines available reporting months. Different coverage can
        affect trends.
      </p>
      <h3>Demo and privacy</h3>
      <p>
        Six fictional buildings use seeded weather and meter data. My buildings
        contains your local imports. Data and field notes persist in the
        configured database. This single-user application provides no account
        controls or professional certification.
      </p>
    </section>
  );
}
function App() {
  const [data, setData] = useState<Portfolio>(),
    [demo, setDemo] = useState(true),
    [page, setPage] = useState<Page>("Overview"),
    [id, setID] = useState(""),
    [modal, setModal] = useState(""),
    [error, setError] = useState(""),
    [menu, toggle] = useState(false),
    [refresh, update] = useState(0);
  useEffect(() => {
    let active = true;
    setError("");
    api("/api/portfolio?demo=" + demo)
      .then((v) => {
        if (active) setData(v);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [demo, refresh]);
  const sites = data?.sites || [],
    s = sites.find((x) => x.id === id) || sites[0],
    p = data?.series || [];
  const detail =
    page === "Reports" || page === "Inspections" || page === "Scenarios";
  function go(to: Page, key?: string) {
    setPage(to);
    if (key !== undefined) setID(key);
    toggle(false);
    setModal("");
    window.scrollTo(0, 0);
  }
  function switchMode(mode: boolean) {
    setData(undefined);
    setDemo(mode);
    go("Overview", "");
  }
  function finish(key: string) {
    if (modal !== "inspection") {
      setData(undefined);
      setDemo(false);
      go("Reports", key);
    } else setModal("");
    update((n) => n + 1);
  }
  function open(x: Site) {
    go("Reports", x.id);
  }
  const inspect = () => setModal("inspection"),
    close = () => setModal("");
  const label =
    page === "Overview" ? "Portfolio overview" : detail && s ? s.name : page;
  return (
    <div className="app">
      {menu && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => toggle(false)}
        />
      )}
      <aside className={menu ? "visible" : ""}>
        <div className="brand">
          <svg width="35" height="34" viewBox="0 0 36 34" aria-hidden="true">
            <path fill="#88eac2" d="M17 1 1 30h8L21 8z" />
            <path fill="#51cfa2" d="m23 12-4 7 3 5h-6l-4 6h22z" />
          </svg>
          Retrofit<span>Delta</span>
          <button
            className="mobile"
            aria-label="Close menu"
            onClick={() => toggle(false)}
          >
            <X />
          </button>
        </div>
        <div className="switch">
          <PanelsTopLeft />
          <select
            aria-label="Workspace"
            value={demo ? "demo" : "own"}
            onChange={(e) => switchMode(e.target.value === "demo")}
          >
            <option value="demo">Demo portfolio</option>
            <option value="own">My buildings</option>
          </select>
        </div>
        <nav>
          {pages.map((item, i) => {
            const Icon = icons[i];
            return (
              <div key={item}>
                {[0, 3, 5].includes(i) && (
                  <small>
                    {i === 0 ? "Workspace" : i === 3 ? "Analysis" : "Resources"}
                  </small>
                )}
                <button
                  aria-current={page === item ? "page" : undefined}
                  onClick={() => go(item)}
                >
                  <Icon />
                  {item}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="local">
          <span />
          Local workspace
          <small>
            {data?.db} · {data?.engine}
          </small>
        </div>
      </aside>
      <main>
        <div className="mobile top">
          <button onClick={() => toggle(true)} aria-label="Open menu">
            <Menu />
          </button>
          RetrofitDelta <small>{demo ? "Demo" : "My buildings"}</small>
        </div>
        {detail && s && (
          <button className="back noPrint" onClick={() => go("Buildings")}>
            <ArrowLeft />
            All buildings
          </button>
        )}
        <header>
          <div>
            {detail && s && (
              <small>
                {page === "Reports" ? "Energy performance report" : page}
              </small>
            )}
            <h1>{label}</h1>
            {page === "Overview" && p.length ? (
              <div className="sub flex wrap">
                <CalendarDays />
                {date(p[0].month)} – {date(p.at(-1)!.month)}
                <i /> {sites.length}{" "}
                {sites.length === 1 ? "building" : "buildings"}
                <i />
                {demo ? "Simulated data" : "Imported data"}
              </div>
            ) : (
              !detail && <p>{desc[pages.indexOf(page)]}</p>
            )}
          </div>
          <div className="flex wrap noPrint">
            {detail && s && (
              <select
                aria-label="Building"
                value={s.id}
                onChange={(e) => setID(e.target.value)}
              >
                {sites.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name} · {t.city}
                  </option>
                ))}
              </select>
            )}
            {page === "Reports" && s && (
              <button className="primary" onClick={() => window.print()}>
                <Printer />
                Print / PDF
              </button>
            )}
            {(page === "Overview" || page === "Buildings") && s && (
              <button className="primary" onClick={() => setModal("import")}>
                <Plus />
                Import building
              </button>
            )}
          </div>
        </header>
        {error && (
          <div role="alert">
            {error} <button onClick={() => update((n) => n + 1)}>Retry</button>
          </div>
        )}
        {!data && !error ? (
          <p>Loading energy records…</p>
        ) : page === "Methodology" ? (
          <Method />
        ) : !s ? (
          <section className="panel empty">
            <Building2 />
            <h2>Start your portfolio</h2>
            <p>
              Import a building’s monthly electricity readings to estimate
              savings.
            </p>
            <button className="primary" onClick={() => setModal("import")}>
              <Upload /> Import building
            </button>
          </section>
        ) : (
          <>
            {page === "Overview" && (
              <>
                {(p.some((t) => t.count !== sites.length) ||
                  p.length !== s.result.months) && (
                  <div className="callout">
                    Reporting periods vary. Totals include all available
                    building-months. Check the monthly data for coverage.
                  </div>
                )}
                <Metrics p={p} />
                <div className="split">
                  <Chart p={p} />
                  <Ranking sites={sites} open={open} />
                </div>
              </>
            )}
            {(page === "Overview" || page === "Buildings") && (
              <Buildings sites={sites} open={open} />
            )}
            {page === "Reports" && (
              <>
                <Report key={s.id + s.rev} s={s} inspect={inspect} />
                {!demo && (
                  <div className="flex wrap noPrint">
                    <button
                      className="outline"
                      onClick={() => setModal("edit")}
                    >
                      <Upload />
                      Update readings
                    </button>
                    <button
                      className="danger"
                      onClick={() => setModal("delete")}
                    >
                      <Trash2 />
                      Delete building
                    </button>
                  </div>
                )}
              </>
            )}
            {page === "Inspections" && <Inspections s={s} add={inspect} />}
            {page === "Scenarios" && <Scenario key={s.id} s={s} />}
          </>
        )}
        {modal === "delete" && s && (
          <Dialog title="Delete building?" close={close}>
            <p>
              Remove {s.name}, all revisions and its inspection notes
              permanently?
            </p>
            <div className="flex">
              <button className="outline" onClick={close}>
                Cancel
              </button>
              <button
                className="danger"
                onClick={async () => {
                  try {
                    await api(path(s) + "?rev=" + s.rev, "DELETE");
                    setData(undefined);
                    update((n) => n + 1);
                    go("Buildings", "");
                  } catch (e) {
                    close();
                    setError((e as Error).message);
                  }
                }}
              >
                Delete permanently
              </button>
            </div>
          </Dialog>
        )}
        {(modal === "import" || modal === "edit") && (
          <Importer
            close={close}
            done={finish}
            site={modal === "edit" ? s : undefined}
          />
        )}
        {modal === "inspection" && s && (
          <InspectionForm site={s} close={close} done={finish} />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
