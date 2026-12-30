export type Point = {
  month: string;
  kwh: number;
  expected: number;
  saved: number;
  cost: number;
  carbon: number;
  solar_kwh: number;
  count?: number;
};
export type Reading = Point & {
  temp_c: number;
  hours: number;
  occupancy_pct: number;
  bill: number;
  rate_usd: number;
  kg_per_kwh: number;
  margin: number;
};
export type Note = {
  id: string;
  inspector: string;
  date: string;
  category: string;
  status: string;
  note: string;
};
export type Site = {
  id: string;
  rev: number;
  name: string;
  city: string;
  measure: string;
  kind: string;
  area: number;
  upgrade: string;
  truth: number | null;
  rows: Reading[];
  notes: Note[];
  result: {
    actual: number;
    expected: number;
    pct: number;
    saved: number;
    low: number;
    high: number;
    carbon: number;
    cost: number;
    solar: number;
    bill: number;
    eui: number;
    baseline: number;
    months: number;
    start: string;
    end: string;
    df: number;
    rank: number;
    sigma: number;
    holdout: number;
    flags: string[];
    advice: string[];
    terms: Record<string, number>;
  };
};
export type Portfolio = {
  sites: Site[];
  series: Point[];
  engine: string;
  db: string;
};
export const num = (v: number, d = 0) =>
  v.toLocaleString("en-US", {
    maximumFractionDigits: d,
    minimumFractionDigits: d,
  });
export const money = (v: number) =>
  v.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
export const date = (s: string, year = true) =>
  new Date(s + "-01T00:00Z").toLocaleString("en-US", {
    month: "short",
    year: year ? "numeric" : undefined,
    timeZone: "UTC",
  });
export const period = (s: Site) => date(s.upgrade) + " – " + date(s.result.end);
export const sum = (
  p: Point[],
  k: "kwh" | "expected" | "saved" | "cost" | "carbon" | "solar_kwh",
) => p.reduce((a, r) => a + r[k], 0);
export const path = (s: Site) => "/api/sites/" + s.id;
export async function api(url: string, method = "GET", data?: unknown) {
  const response = await fetch(url, {
    method,
    headers: { "X-Retrofit": "1", "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!response.ok) {
    const d = (await response.json().catch(() => ({}))).detail;
    throw Error(
      Array.isArray(d)
        ? d.map((e) => e.loc.slice(1).join(".") + " " + e.msg).join(", ")
        : d || "Cannot complete this request. Check the local server.",
    );
  }
  return response.json();
}
