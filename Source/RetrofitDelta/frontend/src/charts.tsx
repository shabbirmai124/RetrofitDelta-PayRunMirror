import { useState, useLayoutEffect, useRef } from "react";
import { Zap, Leaf, Wallet, TrendingDown, ChevronRight } from "lucide-react";
import { Point, Site, num, date, sum, money } from "./data";

export function Metrics({ p }: { p: Point[] }) {
  const saved = sum(p, "saved"),
    pct = (saved / sum(p, "expected")) * 100;
  const metrics = [
    {
      label: "Energy saved",
      value: num(saved / 1000, 1),
      unit: "MWh",
      info: num(sum(p, "kwh") / 1000, 1) + " MWh consumed",
      icon: Zap,
    },
    {
      label: "Cost savings",
      value: money(sum(p, "cost")),
      unit: "",
      info: "At monthly energy rates",
      icon: Wallet,
    },
    {
      label: "Avoided emissions",
      value: num(sum(p, "carbon"), 1),
      unit: "tCO₂e",
      info: "Using supplied grid factors",
      icon: Leaf,
    },
    {
      label: "Savings rate",
      value: num(pct, 1) + "%",
      unit: "",
      info: "Of adjusted baseline",
      icon: TrendingDown,
    },
  ];
  return (
    <div className="metrics">
      {metrics.map(({ icon: Icon, label, value, unit, info }) => (
        <div key={label} className="panel metric">
          <div className="flex">
            <span className="mini">
              <Icon size={17} />
            </span>
            {label}
          </div>
          <strong>
            {value} <small>{unit}</small>
          </strong>
          <small>{info}</small>
        </div>
      ))}
    </div>
  );
}

export function Chart({
  p,
  title = "Electricity use",
}: {
  p: Point[];
  title?: string;
}) {
  const [mode, setMode] = useState("Usage"),
    [hover, setHover] = useState<number | null>(null);
  const ref = useRef<HTMLDivElement>(null),
    [width, setWidth] = useState(620);
  useLayoutEffect(() => {
    const ob = new ResizeObserver(([r]) =>
      setWidth(Math.max(230, r.contentRect.width)),
    );
    ob.observe(ref.current!);
    return () => ob.disconnect();
  }, []);
  const usage = mode === "Usage",
    baseline = p.map((a) => a.expected / 1000),
    vals = p.map((a) => (usage ? a.kwh : a.saved) / 1000);
  const top = Math.max(0.001, ...vals, ...(usage ? baseline : [])),
    bottom = Math.min(0, ...vals);
  const unit = 10 ** Math.floor(Math.log10((top - bottom) / 4));
  const step = Math.ceil((top - bottom) / (4 * unit)) * unit,
    lo = Math.floor(bottom / step) * step,
    hi = Math.ceil(top / step) * step;
  const left = 46,
    w = width - left - 12,
    h = 188,
    base = h + 16;
  const x = (i: number) => left + (w * (i + 0.5)) / p.length,
    y = (v: number) => base - (h * (v - lo)) / (hi - lo);
  const points = (a: number[]) => a.map((v, i) => x(i) + "," + y(v));
  const i = hover !== null && p[hover] ? hover : null;
  return (
    <section className="panel chart">
      <div className="between">
        <h2>{title}</h2>
        <div className="tabs">
          {["Usage", "Savings"].map((m) => (
            <button
              type="button"
              key={m}
              aria-pressed={mode === m}
              onClick={() => setMode(m)}
            >
              {m}
            </button>
          ))}
        </div>
      </div>
      <div className="legend flex">
        <span>
          <b /> {usage ? "Actual" : "Saved"}
        </span>
        {usage && (
          <span>
            <b className="dash" /> Adjusted baseline
          </span>
        )}
        <small>MWh</small>
      </div>
      <div ref={ref} className="plot" onPointerLeave={() => setHover(null)}>
        <svg
          width="100%"
          height="240"
          viewBox={"0 0 " + width + " 240"}
          role="img"
          aria-label="Monthly electricity in megawatt hours"
        >
          {Array.from(
            { length: Math.round((hi - lo) / step) + 1 },
            (_, j) => lo + step * j,
          ).map((v) => (
            <g key={v}>
              <line
                x1={left}
                x2={width - 2}
                y1={y(v)}
                y2={y(v)}
                stroke={Math.abs(v) < 1e-8 ? "#d0dad6" : "#e6edea"}
                strokeDasharray={v ? "4 4" : ""}
              />
              <text x={left - 8} y={y(v) + 4} textAnchor="end">
                {Math.abs(v) > 9999
                  ? (v / 1000).toFixed(0) + "k"
                  : num(v, Math.max(0, -Math.floor(Math.log10(step))))}
              </text>
            </g>
          ))}
          {usage ? (
            <>
              <polygon
                points={[...points(baseline), ...points(vals).reverse()].join(
                  " ",
                )}
                fill="#c6f2e0"
                opacity=".78"
              />
              <polyline
                points={points(baseline).join(" ")}
                fill="none"
                stroke="#71858c"
                strokeWidth="2"
                strokeDasharray="6 5"
              />
              <polyline
                points={points(vals).join(" ")}
                fill="none"
                stroke="#008561"
                strokeWidth="2.8"
                strokeLinejoin="round"
              />
            </>
          ) : null}
          {vals.map((v, j) => (
            <g key={j}>
              {usage ? (
                <>
                  <circle
                    cx={x(j)}
                    cy={y(v)}
                    r={i === j ? 5 : p.length > 36 ? 1 : 3.6}
                    fill="#008561"
                    stroke="white"
                    strokeWidth="1.3"
                  />
                  {p.length === 1 && (
                    <circle
                      cx={x(j)}
                      cy={y(baseline[j])}
                      r="4"
                      fill="#71858c"
                    />
                  )}
                </>
              ) : (
                <rect
                  x={x(j) - (w / p.length) * 0.29}
                  width={(w / p.length) * 0.58}
                  y={Math.min(y(0), y(v))}
                  height={Math.abs(y(v) - y(0))}
                  fill={v < 0 ? "#c46941" : "#099372"}
                  rx="2"
                />
              )}
              {j % Math.ceil(p.length / (w / (p.length > 12 ? 74 : 40))) ===
                0 && (
                <text y="228" x={x(j)} textAnchor="middle">
                  {date(p[j].month, p.length > 12)}
                </text>
              )}
              <rect
                x={x(j) - w / p.length / 2}
                y="0"
                width={w / p.length}
                height={base + 20}
                fill="transparent"
                onPointerMove={() => setHover(j)}
                onPointerDown={() => setHover(j)}
              />
            </g>
          ))}
        </svg>
        {i !== null && (
          <div
            className="tooltip"
            style={{ left: Math.max(0, Math.min(x(i) - 80, width - 190)) }}
          >
            <b>{date(p[i].month)} · MWh</b>
            <br />
            Baseline {num(baseline[i], 2)}
            <br />
            Actual {num(p[i].kwh / 1000, 2)}
            <br />
            Saved {num(p[i].saved / 1000, 2)}
            {p[i].count ? " · " + p[i].count + " sites" : ""}
          </div>
        )}
      </div>
      <details className="compact">
        <summary>Monthly data</summary>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Month",
                  "Sites",
                  "Baseline kWh",
                  "Actual kWh",
                  "Saved kWh",
                  "Savings",
                  "Solar kWh",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {p.map((r) => (
                <tr key={r.month}>
                  <td>{date(r.month)}</td>
                  <td>{r.count || 1}</td>
                  <td>{num(r.expected)}</td>
                  <td>{num(r.kwh)}</td>
                  <td>{num(r.saved)}</td>
                  <td>{money(r.cost)}</td>
                  <td>{num(r.solar_kwh)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}

export function Ranking({
  sites,
  open,
}: {
  sites: Site[];
  open: (s: Site) => void;
}) {
  const sorted = [...sites].sort((a, b) => b.result.pct - a.result.pct),
    hi = Math.max(1, ...sites.map((s) => Math.abs(s.result.pct)));
  return (
    <section className="panel ranking">
      <h2>Savings by building</h2>
      <p>Share of adjusted baseline</p>
      {sorted.slice(0, 6).map((s) => (
        <button key={s.id} onClick={() => open(s)}>
          <span className="between">
            <span>{s.name}</span>
            <b>{num(s.result.pct, 1)}%</b>
          </span>
          <span className="bar">
            <span
              style={{
                width: (Math.abs(s.result.pct) / hi) * 100 + "%",
                background: s.result.pct < 0 ? "#c46941" : undefined,
              }}
            />
          </span>
        </button>
      ))}
      {sorted.length > 6 && (
        <small>
          Highest six savings rates <ChevronRight size={12} />
        </small>
      )}
    </section>
  );
}
