import { useState, useRef, useEffect, FormEvent, ReactNode } from "react";
import { X, Download, Upload, ArrowRight } from "lucide-react";
import { Site, api, path, num, money } from "./data";
// File.text silently substitutes U+FFFD for damaged bytes.
async function readUtf8(file: File): Promise<string> {
  return new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer());
}

export function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog ref={ref} onCancel={close} aria-label={title}>
      <div className="between">
        <h2>{title}</h2>
        <button aria-label="Close" onClick={close}>
          <X size={20} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
type Props = { site?: Site; close: () => void; done: (id: string) => void };
export function Importer({ site, close, done }: Props) {
  const [error, setError] = useState(""),
    [preview, setPreview] = useState<Site>(),
    [busy, setBusy] = useState(false);
  const [csv, setCsv] = useState(""),
    [file, setFile] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = { ...Object.fromEntries(new FormData(e.currentTarget)), csv };
    setBusy(true);
    setError("");
    try {
      if (!preview) {
        setPreview(await api("/api/preview", "POST", data));
      } else {
        const s = await api(
          site ? path(site) + "?rev=" + site.rev : "/api/sites",
          site ? "PUT" : "POST",
          data,
        );
        done(s.id);
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog title={site ? "Update readings" : "Import building"} close={close}>
      <p>
        Use monthly gross electricity, including on-site solar consumed. Provide
        24 or more baseline months and at least one upgraded month.
      </p>
      <div className="flex wrap">
        <a href="/api/template.csv">
          <Download /> Example CSV
        </a>
        {site && (
          <a href={path(site) + "/readings.csv"}>
            <Download /> Current readings
          </a>
        )}
      </div>
      <form
        onSubmit={submit}
        onChangeCapture={() => {
          setPreview(undefined);
          setError("");
        }}
      >
        <div className="fields">
          {(
            [
              ["name", "Building name"],
              ["city", "City"],
              ["kind", "Building type"],
              ["measure", "Upgrade description"],
              ["area", "Floor area (m²)"],
              ["upgrade", "First upgraded month"],
            ] as const
          ).map(([key, label]) => (
            <label key={key}>
              {label}
              <input
                name={key}
                disabled={busy}
                defaultValue={site?.[key]}
                required
                type={
                  key === "area"
                    ? "number"
                    : key === "upgrade"
                      ? "month"
                      : "text"
                }
                min={key === "area" ? "1" : undefined}
                step={key === "area" ? "any" : undefined}
                placeholder={key === "upgrade" ? "YYYY-MM" : undefined}
                maxLength={100}
              />
            </label>
          ))}
        </div>
        <label className="file">
          <Upload />
          {file || "Choose monthly CSV"}
          <input
            aria-label="Choose monthly CSV"
            type="file"
            accept=".csv,text/csv"
            disabled={busy}
            required
            onChange={async (e) => {
              const f = e.target.files?.[0];
              setCsv("");
              setFile("");
              if (f) {
                if (f.size > 200000) {
                  setError("File exceeds 200 KB.");
                  return;
                }
                setBusy(true);
                try {
                  const contents = await readUtf8(f);
                  if (!contents.trim()) {
                    setError("The CSV is empty.");
                    return;
                  }
                  setCsv(contents);
                  setFile(f.name);
                } catch {
                  setError("Unable to read this file. Choose a UTF-8 CSV.");
                } finally {
                  setBusy(false);
                }
              }
            }}
          />
        </label>
        {preview && (
          <div className="callout">
            <b>
              {num(preview.result.saved)} kWh estimated savings ·{" "}
              {num(preview.result.pct, 1)}%
            </b>
            <p>
              95% interval {num(preview.result.low)} to{" "}
              {num(preview.result.high)} kWh
            </p>
            {preview.result.flags.map((t) => (
              <p key={t}>{t}</p>
            ))}
            {site && (
              <p>
                Saving creates a new revision. Earlier readings remain
                available.
              </p>
            )}
          </div>
        )}
        {error && <p role="alert">{error}</p>}
        <button className="primary" disabled={busy || !csv}>
          {preview ? "Save building" : "Check readings"}
          <ArrowRight />
        </button>
      </form>
    </Dialog>
  );
}

export function InspectionForm({ site, close, done }: Props & { site: Site }) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [version, reset] = useState(0);
  const [values, set] = useState<Record<string, string>>({});
  const today = new Date();
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    try {
      await api(
        path(site) + "/notes",
        "POST",
        Object.fromEntries(new FormData(e.currentTarget)),
      );
      done(site.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Dialog title="Record inspection" close={close}>
      <p>
        {site.name} · {site.city}
      </p>
      <label>
        Optional Android field note (.json)
        <input
          type="file"
          accept=".json,application/json"
          disabled={busy}
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            // Keep the draft intact unless the entire replacement is valid.
            e.currentTarget.value = "";
            setBusy(true);
            try {
              if (f.size > 40000) throw Error();
              const obj = JSON.parse(await readUtf8(f));
              if (
                ![
                  "HVAC",
                  "Lighting",
                  "Solar",
                  "Meter",
                  "Envelope",
                  "Other",
                ].includes(obj.category) ||
                !["Follow up", "Observed", "Resolved"].includes(obj.status)
              )
                throw Error();
              if (
                ![
                  "date",
                  "inspector",
                  "note",
                  "category",
                  "status",
                  "building",
                ].every((k) => typeof obj[k] === "string" &&
                  !/[\u0000\uD800-\uDFFF]/u.test(obj[k]))
              )
                throw Error();
              if (
                obj.building.trim().toLowerCase() !==
                site.name.trim().toLowerCase()
              ) {
                setError("This note is for a different building.");
                return;
              }
              const day = new Date(obj.date + "T00:00:00Z");
              if (
                !/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(obj.date) ||
                obj.date.startsWith("0000-") ||
                Number.isNaN(day.getTime()) ||
                day.toISOString().slice(0, 10) !== obj.date ||
                !obj.inspector.trim() || obj.inspector.length > 100 ||
                !obj.note.trim() || obj.note.length > 2000
              ) throw Error();
              set(obj);
              reset((v) => v + 1);
              setError("");
            } catch {
              setError("Select a valid RetrofitDelta field note. Your draft is unchanged.");
            } finally {
              setBusy(false);
            }
          }}
        />
      </label>
      <form key={version} onSubmit={submit} inert={busy}>
        <div className="fields">
          <label>
            Inspector
            <input
              required
              name="inspector"
              maxLength={100}
              defaultValue={values.inspector}
            />
          </label>
          <label>
            Visit date
            <input
              required
              name="date"
              type="date"
              defaultValue={
                values.date ||
                new Date(today.valueOf() - today.getTimezoneOffset() * 60000)
                  .toISOString()
                  .slice(0, 10)
              }
            />
          </label>
          {(
            [
              [
                "category",
                "Equipment",
                ["HVAC", "Lighting", "Solar", "Meter", "Envelope", "Other"],
              ],
              ["status", "Finding", ["Follow up", "Observed", "Resolved"]],
            ] as const
          ).map(([key, label, opts]) => (
            <label key={key}>
              {label}
              <select name={key} defaultValue={values[key]}>
                {opts.map((o) => (
                  <option key={o}>{o}</option>
                ))}
              </select>
            </label>
          ))}
        </div>
        <label>
          Inspection notes
          <textarea
            name="note"
            defaultValue={values.note}
            required
            maxLength={2000}
            rows={4}
          />
        </label>
        {error && <p role="alert">{error}</p>}
        <button disabled={busy} className="primary">
          Save inspection
        </button>
      </form>
    </Dialog>
  );
}

export function Scenario({ s }: { s: Site }) {
  const rows = s.rows.slice(-12),
    annual = rows.reduce((n, r) => n + r.kwh, 0);
  const [cap, setCap] = useState("25000"),
    [pct, setPct] = useState("12"),
    [price, setPrice] = useState(
      (
        rows.reduce((n, r) => n + r.kwh * r.rate_usd, 0) / (annual || 1)
      ).toFixed(4),
    ),
    [expense, setExpense] = useState("500");
  const kwh = (annual * Number(pct)) / 100,
    net = kwh * Number(price) - Number(expense);
  const valid =
    [cap, pct, price, expense].every(
      (v) => v !== "" && Number(v) >= 0 && Number(v) <= 1e12,
    ) && Number(pct) <= 100;
  return (
    <div className="panel scenario">
      <h2>Investment scenario</h2>
      <p>
        Explore an additional upgrade using the latest 12 months of metered load
        ({num(annual)} kWh). All figures use USD.
      </p>
      <div className="fields">
        {(
          [
            ["Project cost ($)", cap, setCap],
            ["Expected reduction (%)", pct, setPct],
            ["Energy rate ($/kWh)", price, setPrice],
            ["Annual extra upkeep ($)", expense, setExpense],
          ] as const
        ).map(([label, value, set]) => (
          <label key={label}>
            {label}
            <input
              type="number"
              step="any"
              min="0"
              value={value}
              onChange={(e) => set(e.target.value)}
            />
          </label>
        ))}
      </div>
      {valid ? (
        <div className="facts">
          {[
            ["Annual energy", num(kwh) + " kWh"],
            ["Net annual savings", money(net)],
            [
              "Simple payback",
              net > 0 ? num(Number(cap) / net, 1) + " years" : "No payback",
            ],
            ["10-year net", money(net * 10 - Number(cap))],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
      ) : (
        <p role="alert">
          Enter nonnegative values and a reduction from 0 to 100%.
        </p>
      )}
      <small>
        Illustrative constant rates and performance. Excludes financing, taxes,
        escalation and discounting.
      </small>
    </div>
  );
}
