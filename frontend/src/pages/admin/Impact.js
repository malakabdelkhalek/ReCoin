import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Info } from "lucide-react";
import api from "../../api/axios";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/charts.css";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
import ui from "../../styles/ui";
import { showDateTime } from "../../utils/dates";
import { apiError } from "../../utils/errors";

const PERIODS = [[3, "Last 3 months"], [6, "Last 6 months"], [12, "Last 12 months"], ["", "Since the beginning"]];
const MEASURES = [["kg", "Weight recycled"], ["co2_kg", "CO₂ avoided"]];

// US17: what was recycled, by material, area and period. The numbers come from the data warehouse.
export default function Impact() {
  const tr = useTr();
  const { code, box } = useLanguage();
  const [data, setData] = useState(null);
  const [choice, setChoice] = useState({ months: 12, area: "", material: "" });
  const [measure, setMeasure] = useState("kg");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    const params = Object.fromEntries(Object.entries(choice).filter(([, v]) => v !== ""));
    return api.get("/analytics/impact/", { params }).then((r) => { setData(r.data); setError(null); }).catch((err) => setError(apiError(err)));
  }, [choice]);
  useEffect(() => { load(); }, [load]);

  const refresh = async () => {
    setBusy(true);
    try { await api.post("/analytics/refresh/"); await load(); } catch (err) { setError(apiError(err)); }
    setBusy(false);
  };

  const pick = (key) => (e) => setChoice({ ...choice, [key]: e.target.value });
  const n = (value, digits) => showNumber(value, code, digits);
  const kg = (value) => `${n(value, value < 10 ? 1 : 0)} ${tr.unit("kg")}`;
  const area = (name) => (["Other", "Not located"].includes(name) ? tr(name) : name);
  const measureName = tr(MEASURES.find(([key]) => key === measure)[1]);

  if (!data) return <div style={ui.container}><p style={error ? ui.error : undefined}>{error || tr("Loading…")}</p></div>;

  const bars = (rows, label, amount) => {
    const most = Math.max(...rows.map((r) => r[measure]), 0) || 1;
    return (
      <ul className="bars">
        {[...rows].sort((a, b) => b[measure] - a[measure]).map((r) => (
          <li key={label(r)}>
            <p><span>{label(r)}</span><span>{amount(r)}</span></p>
            <i style={{ width: `${(r[measure] / most) * 100}%` }} />
          </li>
        ))}
      </ul>
    );
  };
  const factorOf = (name) => data.materials.find((m) => m.name === name) || {};
  const materialAmount = (r) => {
    const factor = factorOf(r.material);
    if (factor.kg_per_unit === null || (measure === "co2_kg" && factor.co2_per_kg === null)) return tr("not counted");
    return measure === "kg" && r.unit !== "kg" ? `${kg(r.kg)} (${n(r.quantity)} ${tr.unit(r.unit)})` : kg(r[measure]);
  };

  return (
    <div style={ui.container}>
      <h2>{tr("Recycling impact")}</h2>
      <div style={{ ...ui.row, justifyContent: "space-between" }}>
        <span style={ui.muted}>{data.updated_at ? tr("Updated {date}", { date: showDateTime(data.updated_at) }) : tr("Not calculated yet.")}</span>
        <button type="button" style={ui.smallButton} onClick={refresh} disabled={busy}>{busy ? tr("Updating…") : tr("Update now")}</button>
      </div>
      {error && <p style={ui.error}>{error}</p>}

      <div className="filters">
        <label>{tr("Period")}
          <select value={choice.months} onChange={pick("months")}>{PERIODS.map(([v, text]) => <option key={v} value={v}>{tr(text)}</option>)}</select>
        </label>
        <label>{tr("Area")}
          <select value={choice.area} onChange={pick("area")}>
            <option value="">{tr("All areas")}</option>{data.areas.map((a) => <option key={a} value={a}>{area(a)}</option>)}
          </select>
        </label>
        <label>{tr("Material")}
          <select value={choice.material} onChange={pick("material")}>
            <option value="">{tr("All materials")}</option>{data.materials.map((m) => <option key={m.name} value={m.name}>{tr.material(m.name)}</option>)}
          </select>
        </label>
        <label>{tr("Show")}
          <select value={measure} onChange={(e) => setMeasure(e.target.value)}>{MEASURES.map(([v, text]) => <option key={v} value={v}>{tr(text)}</option>)}</select>
        </label>
      </div>
      {data.simulated && <p className="note"><Info size={19} />{tr("These numbers include simulated collections, made for the demonstration.")}</p>}

      {data.total.lines === 0 ? <p>{tr("Nothing was collected with these choices.")}</p> : (
        <>
          <dl className="figures">
            <div><dt>{tr("Weight recycled")}</dt><dd>{n(data.total.kg)} <small>{tr.unit("kg")}</small></dd></div>
            <div><dt>{tr("CO₂ avoided")} ({tr("estimate")})</dt><dd>{n(data.total.co2_kg)} <small>{tr.unit("kg")}</small></dd></div>
            <div><dt>{tr("Items checked by collectors")}</dt><dd>{n(data.total.lines)}</dd></div>
          </dl>

          <h3>{measureName}, {tr("month by month")} ({tr.unit("kg")})</h3>
          <div className="chart">
            <ResponsiveContainer>
              <BarChart data={data.by_month} accessibilityLayer>
                <CartesianGrid vertical={false} stroke="#e8eaec" />
                <XAxis dataKey="month" tickFormatter={(m) => showMonth(m, box.lang)} tickLine={false} axisLine={{ stroke: "#c4c9cc" }} minTickGap={14} />
                <YAxis tickFormatter={(v) => n(v)} tickLine={false} axisLine={false} width={58} />
                <Tooltip cursor={{ fill: "#f1f2f3" }} isAnimationActive={false} content={({ active, payload }) => active && payload?.length ? (
                  <div className="tip" dir={box.dir}><strong>{showMonth(payload[0].payload.month, box.lang, true)}</strong><span>{measureName}: {kg(payload[0].value)}</span></div>
                ) : null} />
                <Bar dataKey={measure} fill="var(--pet)" maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p style={ui.muted}>{tr("The current month is not finished.")}</p>
          <details className="more">
            <summary>{tr("Show the table")}</summary>
            <table style={ui.table}>
              <thead><tr><th style={ui.th}>{tr("Month")}</th><th style={ui.th}>{tr("Weight recycled")}</th><th style={ui.th}>{tr("CO₂ avoided")}</th></tr></thead>
              <tbody>{data.by_month.map((m) => (
                <tr key={m.month}><td style={ui.td}>{showMonth(m.month, box.lang, true)}</td><td style={ui.td}>{kg(m.kg)}</td><td style={ui.td}>{kg(m.co2_kg)}</td></tr>
              ))}</tbody>
            </table>
          </details>

          <div className="two">
            <section><h3>{tr("By material")}</h3>{bars(data.by_material, (r) => tr.material(r.material), materialAmount)}</section>
            <section><h3>{tr("By area")}</h3>{bars(data.by_area, (r) => area(r.area), (r) => kg(r[measure]))}</section>
          </div>
        </>
      )}

      <details className="more">
        <summary>{tr("How the weight and CO₂ are calculated")}</summary>
        <p>{tr("CO₂ avoided is an estimate: weight × the factor of the material. Most factors are American averages, because we found none for Tunisia.")}</p>
        <table style={ui.table}>
          <thead><tr><th style={ui.th}>{tr("Material")}</th><th style={ui.th}>{tr("Weight of one")}</th><th style={ui.th}>{tr("CO₂ avoided per kg")}</th><th style={ui.th}>{tr("Source")}</th></tr></thead>
          <tbody>{data.materials.map((m) => (
            <tr key={m.name}>
              <td style={ui.td}>{tr.material(m.name)}</td>
              <td style={ui.td}>{m.kg_per_unit === null ? tr("not counted") : `${n(m.kg_per_unit, 3)} ${tr.unit("kg")} / ${tr.one(m.unit)}`}</td>
              <td style={ui.td}>{m.co2_per_kg === null ? tr("not counted") : `${n(m.co2_per_kg, 2)} ${tr.unit("kg")}`}</td>
              <td style={ui.td}>{tr.server(m.source)}</td>
            </tr>
          ))}</tbody>
        </table>
      </details>
    </div>
  );
}
