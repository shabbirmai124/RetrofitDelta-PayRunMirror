import { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  Download,
  Plus,
  LogOut,
  FileCheck2,
  Search,
  RefreshCw,
  ArrowRight,
  X,
  LockKeyhole,
} from "lucide-react";
import "./app.css";
type Item = {
  employee: string;
  rule: string;
  currency: string;
  expected: string;
  actual: string;
  difference: string;
  unit: string;
  status?: string;
  note?: string;
  request?: string;
  reviewer?: string;
};
type Entry = { period: string; id: string; approved: boolean; demo: boolean };
type Run = Entry & {
  items: Item[];
  version: number;
  created: string;
  employees: number;
  policy: number[];
  history: { at: string; actor: string; action: string; note: string }[];
  hashes: Record<string, string>;
};
const brand = (
  <b className="brand">
    <ShieldCheck size={30} />
    PayRunMirror
  </b>
);
function download(name: string, data: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([data], {
      type: name.endsWith("csv") ? "text/csv" : "application/json",
    }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
function csv(r: Run) {
  const keys: (keyof Item)[] = [
    "employee",
    "rule",
    "currency",
    "unit",
    "expected",
    "actual",
    "difference",
    "status",
    "reviewer",
  ];
  download(
    r.id + ".csv",
    [
      keys.join(","),
      ...r.items.map((x) =>
        keys
          .map((k) => x[k] ?? (k === "status" ? "Open" : ""))
          .map((v) => '"' + v.replaceAll('"', '""') + '"')
          .join(","),
      ),
    ].join("\r\n"),
  );
}
function App() {
  const [key, K] = useState(""),
    [user, U] = useState(""),
    [runs, L] = useState<Entry[]>([]),
    [run, R] = useState<Run>(),
    [busy, B] = useState(false),
    [error, E] = useState(""),
    [create, C] = useState(false),
    [q, Q] = useState(""),
    [filter, F] = useState("All"),
    [idx, I] = useState(-1),
    [note, N] = useState(""),
    [limit, M] = useState(40),
    [audit, A] = useState(false),
    [sent, S] = useState(false);
  const reviewer = user.startsWith("reviewer:"),
    employee = user.startsWith("employee:");
  async function api(path = "", method = "GET", body?: FormData | object) {
    const data = body instanceof FormData;
    const res = await fetch("/api" + path, {
      method,
      headers: {
        Authorization: "Bearer " + key,
        ...(data ? {} : { "Content-Type": "application/json" }),
      },
      body: data ? body : JSON.stringify(body),
    });
    const j = await res.json();
    if (!res.ok)
      throw Error(
        typeof j.detail === "string"
          ? j.detail
          : "Check the required fields and file formats.",
      );
    return j;
  }
  async function work(fn: () => Promise<void>) {
    B(true);
    E("");
    try {
      await fn();
    } catch (e) {
      E(String(e).replace("Error: ", ""));
    } finally {
      B(false);
    }
  }
  function open(r?: Run) {
    R(r);
    I(-1);
    N("");
    C(false);
    M(40);
    A(false);
    Q("");
    F("All");
  }
  async function refresh(id?: string) {
    const j = await api();
    L(j.runs);
    U(j.user);
    const next = id || j.runs[0]?.id;
    open(
      next && !j.user.startsWith("employee:")
        ? await api("/" + next)
        : undefined,
    );
  }
  async function generate(form?: FormData) {
    if (form)
      for (const k of ["approved", "proposed", "previous", "parallel"]) {
        const file = form.get(k);
        // Browsers submit a nameless empty part for an unselected optional input.
        if (!(file instanceof File) || !file.name) {
          if (k === "approved" || k === "proposed")
            throw Error("Choose the " + k + " CSV.");
          form.delete(k);
        } else if (file.size === 0) {
          const guidance = k === "previous" || k === "parallel"
            ? "Choose a populated file or clear this field."
            : "Choose a populated file.";
          throw Error("The " + k + " CSV is empty. " + guidance);
        }
      }
    const r = await api(form ? "/import" : "/demo", "POST", form);
    await refresh(r.id);
  }
  function action(action: string) {
    work(async () => {
      const r = await api("/" + run!.id, "POST", {
        action,
        note,
        index: idx,
        version: run!.version,
      });
      R(r);
      I(-1);
      N("");
      if (r.approved) L(runs.map((x) => (x.id === r.id ? r : x)));
    });
  }
  const items = run?.items || [],
    pending = items.filter((x) => x.status !== "Accepted").length;
  const rows = items
    .map((x, i) => ({ x, i }))
    .filter(
      ({ x }) =>
        (filter === "All" || (x.status || "Open") === filter) &&
        [x.employee, x.rule, x.currency]
          .join(" ")
          .toLowerCase()
          .includes(q.toLowerCase()),
    );
  const selected = items[idx];
  const notice = (
    <>
      {busy && <aside role="status">Processing…</aside>}
      {error && <aside role="alert">{error}</aside>}
    </>
  );
  if (!user)
    return (
      <main className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            work(() => refresh());
          }}
        >
          {brand}
          <h1>Payroll verification</h1>
          <p>Sign in to your private workspace.</p>
          <label>
            Access key
            <input
              type="password"
              autoComplete="off"
              value={key}
              onChange={(e) => K(e.target.value)}
              required
            />
          </label>
          <button disabled={busy}>
            Sign in <ArrowRight />
          </button>
          {notice}
          <small>
            <LockKeyhole size={15} /> Local service · 127.0.0.1
          </small>
        </form>
      </main>
    );
  return (
    <>
      <header>
        {brand}
        <span>{user}</span>
        <button className="ghost" onClick={() => location.reload()}>
          <LogOut />
          Sign out
        </button>
      </header>
      <main>
        {notice}
        <fieldset disabled={busy}>
          {employee ? (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                work(async () => {
                  await api("/" + data.get("run"), "POST", {
                    action: "Request",
                    note,
                  });
                  N("");
                  S(true);
                });
              }}
            >
              <h1>Request a correction</h1>
              <p>
                Include the component and reason. Omit bank and identity
                details.
              </p>
              <select name="run" required onChange={() => S(false)}>
                {runs.map((x) => (
                  <option key={x.id} value={x.id}>
                    {x.period} · {x.id.slice(0, 8)} {x.demo ? "Demo" : ""}
                  </option>
                ))}
              </select>
              <textarea
                required
                minLength={3}
                maxLength={500}
                aria-label="Correction details"
                value={note}
                onChange={(e) => {
                  N(e.target.value);
                  S(false);
                }}
              />
              <button disabled={!runs.length}>Send request</button>
              {sent && <p>Request received.</p>}
              {!runs.length && <p>No open runs.</p>}
            </form>
          ) : (
            <>
              <div className="bar">
                <div>
                  <small>WORKSPACE / PAYROLL</small>
                  <h1>Verification runs</h1>
                </div>
                <div className="tools">
                  {run && (
                    <>
                      <select
                        aria-label="Run"
                        value={run.id}
                        onChange={(e) => work(() => refresh(e.target.value))}
                      >
                        {runs.map((x) => (
                          <option key={x.id} value={x.id}>
                            {x.period} · {x.id.slice(0, 8)}{" "}
                            {x.demo ? "Demo" : ""} {x.approved ? "✓" : ""}
                          </option>
                        ))}
                      </select>
                      <button
                        className="white"
                        title="Refresh"
                        onClick={() => work(() => refresh(run.id))}
                      >
                        <RefreshCw />
                      </button>
                    </>
                  )}
                  {reviewer && (
                    <button onClick={() => C(!create)}>
                      {create ? <X /> : <Plus />}
                      {create ? "Close" : "New run"}
                    </button>
                  )}
                </div>
              </div>
              {create ? (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const data = new FormData(e.currentTarget);
                    work(() => generate(data));
                  }}
                >
                  <h2>Compare payroll files</h2>
                  <div className="grid">
                    {["approved", "proposed", "previous", "parallel"].map(
                      (k, i) => (
                        <label key={k}>
                          {k} CSV {i > 1 ? "(optional)" : ""}
                          <input
                            type="file"
                            name={k}
                            required={i < 2}
                            accept=".csv"
                          />
                        </label>
                      ),
                    )}
                    <label>
                      Period
                      <input
                        type="month"
                        name="period"
                        required
                        defaultValue="2026-03"
                      />
                    </label>
                    {["multiplier", "variation", "tolerance"].map((k, i) => (
                      <label key={k}>
                        {
                          [
                            "Overtime rate (%)",
                            "Salary change threshold (%)",
                            "Tolerance (minor units)",
                          ][i]
                        }
                        <input
                          type="number"
                          name={k}
                          required
                          min={[100, 0, 0][i]}
                          max={[500, 1000, 100][i]}
                          defaultValue={[150, 10, 0][i]}
                        />
                      </label>
                    ))}
                  </div>
                  <div className="tools">
                    <button>Verify files</button>
                    <button
                      type="button"
                      className="white"
                      onClick={() => work(() => generate())}
                    >
                      Run demo
                    </button>
                  </div>
                </form>
              ) : !run ? (
                <section className="empty">
                  <FileCheck2 size={44} />
                  <h2>No verification runs yet</h2>
                  {reviewer ? (
                    <button onClick={() => work(() => generate())}>
                      Run 10,000-employee demo
                    </button>
                  ) : (
                    <button onClick={() => work(() => refresh())}>
                      Refresh
                    </button>
                  )}
                </section>
              ) : (
                <>
                  <div className="metrics">
                    {[
                      ["Approved roster", run.employees],
                      [
                        "Employees flagged",
                        new Set(items.map((x) => x.employee)).size,
                      ],
                      ["Total findings", items.length],
                      ["Awaiting review", pending],
                    ].map(([k, v]) => (
                      <div key={k}>
                        <small>{k}</small>
                        <strong>{v.toLocaleString("en-US")}</strong>
                      </div>
                    ))}
                  </div>
                  <section>
                    <div className="bar">
                      <h2>
                        {audit ? "Review history" : "Findings"}{" "}
                        <em>{run.approved ? "Approved" : "In review"}</em>
                      </h2>
                      <div className="tools">
                        <button className="white" onClick={() => A(!audit)}>
                          {audit ? "Findings" : "History"}
                        </button>
                        <button className="white" onClick={() => csv(run)}>
                          <Download />
                          CSV
                        </button>
                        <button
                          className="white"
                          onClick={() =>
                            download(
                              run.id + ".json",
                              JSON.stringify(run, null, 2),
                            )
                          }
                        >
                          Full report
                        </button>
                      </div>
                    </div>
                    {audit ? (
                      <>
                        <p>
                          Overtime {run.policy[0]}% · Variation {run.policy[1]}%
                          · Tolerance {run.policy[2]} minor units
                        </p>
                        <p>Inputs · {Object.keys(run.hashes).join(", ")}</p>
                        {run.history
                          .slice()
                          .reverse()
                          .map((h, i) => (
                            <article key={i}>
                              <small>
                                {h.at} · {h.actor}
                              </small>
                              <b>{h.action}</b>
                              {h.note}
                            </article>
                          ))}
                      </>
                    ) : (
                      <>
                        <div className="tools">
                          <Search />
                          <input
                            placeholder="Search ID, rule, currency"
                            value={q}
                            onChange={(e) => {
                              Q(e.target.value);
                              M(40);
                            }}
                          />
                          <select
                            aria-label="Review status"
                            value={filter}
                            onChange={(e) => F(e.target.value)}
                          >
                            {[
                              "All",
                              "Open",
                              "Correction needed",
                              "Accepted",
                            ].map((v) => (
                              <option key={v}>{v}</option>
                            ))}
                          </select>
                          <small>{rows.length} results</small>
                        </div>
                        <div className="scroll">
                          <table>
                            <thead>
                              <tr>
                                {[
                                  "Employee",
                                  "Check",
                                  "Unit",
                                  "Expected",
                                  "Actual",
                                  "Δ Actual",
                                  "Status",
                                ].map((v) => (
                                  <th key={v}>{v}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {rows.slice(0, limit).map(({ x, i }) => (
                                <tr
                                  key={i}
                                  onClick={() => {
                                    I(i);
                                    N("");
                                  }}
                                >
                                  <td>
                                    <button className="link">
                                      {x.employee}
                                    </button>
                                  </td>
                                  <td>{x.rule}</td>
                                  <td>
                                    {x.unit === "money" ? x.currency : x.unit}
                                  </td>
                                  <td>{x.expected}</td>
                                  <td>{x.actual}</td>
                                  <td>{x.difference}</td>
                                  <td>
                                    <em
                                      className={
                                        x.status === "Accepted" ? "green" : ""
                                      }
                                    >
                                      {x.status || "Open"}
                                    </em>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        {!rows.length && (
                          <p>
                            {items.length
                              ? "No matching findings."
                              : "No discrepancies under this policy."}
                          </p>
                        )}
                        {rows.length > limit && (
                          <button onClick={() => M(limit + 100)}>
                            Show more
                          </button>
                        )}
                      </>
                    )}
                  </section>
                  {!reviewer && (
                    <section>
                      <h2>Manager controls</h2>
                      {!run.approved && (
                        <>
                          <p>
                            {pending
                              ? pending + " unresolved findings block approval."
                              : "Sign off on this verification report."}
                          </p>
                          <textarea
                            placeholder="Approval note"
                            maxLength={500}
                            value={note}
                            onChange={(e) => N(e.target.value)}
                          />
                          <button
                            disabled={!!pending || note.trim().length < 3}
                            onClick={() => action("Approve")}
                          >
                            Approve verification
                          </button>
                        </>
                      )}
                      <button
                        className="link"
                        onClick={() => {
                          if (
                            confirm(
                              "Permanently delete this run and its review history?",
                            )
                          )
                            work(async () => {
                              await api(
                                "/" + run.id + "?version=" + run.version,
                                "DELETE",
                              );
                              await refresh();
                            });
                        }}
                      >
                        Delete run
                      </button>
                    </section>
                  )}
                  {selected && (
                    <div className="shade">
                      <section role="dialog" aria-label="Review finding">
                        <div className="bar">
                          <h2>
                            {selected.employee} · {selected.rule}
                          </h2>
                          <button
                            className="white"
                            aria-label="Close finding"
                            onClick={() => I(-1)}
                          >
                            <X />
                          </button>
                        </div>
                        <p>
                          {selected.request ||
                            "Expected " +
                              selected.expected +
                              " · Actual " +
                              selected.actual +
                              " " +
                              (selected.unit === "money"
                                ? selected.currency
                                : selected.unit)}
                        </p>
                        <p>{selected.note}</p>
                        {reviewer && !run.approved && (
                          <>
                            <textarea
                              autoFocus
                              placeholder="Decision and evidence"
                              maxLength={500}
                              value={note}
                              onChange={(e) => N(e.target.value)}
                            />
                            <div className="tools">
                              {["Accepted", "Correction needed", "Open"].map(
                                (v) => (
                                  <button
                                    key={v}
                                    disabled={note.trim().length < 3}
                                    className={v === "Accepted" ? "" : "white"}
                                    onClick={() => action(v)}
                                  >
                                    {v === "Accepted"
                                      ? "Accept variance"
                                      : v === "Open"
                                        ? "Reopen"
                                        : v}
                                  </button>
                                ),
                              )}
                            </div>
                          </>
                        )}
                        {notice}
                      </section>
                    </div>
                  )}
                </>
              )}
            </>
          )}
        </fieldset>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
