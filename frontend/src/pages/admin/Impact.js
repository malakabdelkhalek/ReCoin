import { useCallback, useEffect, useState } from "react";
import api from "../../api/axios";
import BinFace from "../../bins/BinFace";
import StillBin from "../../bins/StillBin";
import { look } from "../../bins/categories";
import "../../bins/bins.css";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/charts.css";
import { scene } from "../../landing/street";
import "../../charts/impact.css";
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

  const factorOf = (name) => data.materials.find((m) => m.name === name) || {};
  const notCounted = (r) => factorOf(r.material).kg_per_unit === null || (measure === "co2_kg" && factorOf(r.material).co2_per_kg === null);

  // The bins go from the lightest to the heaviest: the title stands in the sky above all but the last three
  const share = (rows) => { const most = Math.max(...rows.map((r) => r[measure]), 0) || 1; return rows.map((r) => ({ ...r, share: r[measure] / most })); };
  const bins = share(data.by_material).sort((a, b) => a.share - b.share);
  const underTitle = Math.max(0, ...bins.slice(0, -3).map((r) => r.share));
  const areas = share(data.by_area).sort((a, b) => b.share - a.share);
  const months = share(data.by_month);
  const every = Math.ceil(months.length / 12);
  const best = months.reduce((a, b) => (b.share > a.share ? b : a), months[0]);
  const total = data.total[measure] || 1;
  const nothing = data.total.lines === 0;

  const select = (label, value, onChange, options) => (
    <select aria-label={tr(label)} value={value} onChange={onChange}>{options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}</select>
  );

  return (
    <div className="impact">
      <section className="impact-street" style={{ "--street": `url("${scene("yard")}")`, "--free": Math.min(1 - underTitle, 0.75) }}>
        <div className="impact-title">
          <h2>{nothing ? tr("Nothing was collected with these choices.") : tr("{kg} recycled", { kg: kg(data.total.kg) })}</h2>
          {!nothing && <p>{tr("That is about {co2} of CO₂ avoided, by our estimate. Collectors checked {n} items.", { co2: kg(data.total.co2_kg), n: n(data.total.lines) })}</p>}
          <div className="impact-choices">
            {select("Period", choice.months, pick("months"), PERIODS.map(([v, text]) => [v, tr(text)]))}
            {select("Area", choice.area, pick("area"), [["", tr("All areas")], ...data.areas.map((a) => [a, area(a)])])}
            {select("Material", choice.material, pick("material"), [["", tr("All materials")], ...data.materials.map((m) => [m.name, tr.material(m.name)])])}
            {select("Show", measure, (e) => setMeasure(e.target.value), MEASURES.map(([v, text]) => [v, tr(text)]))}
          </div>
        </div>
        {!nothing && (
          <ul className="impact-bins" style={{ "--first": Math.max(8 - bins.length, 1) }} aria-label={`${measureName}, ${tr("By material")}`}>
            {bins.map((r, i) => (
              <li key={r.material} style={{ "--share": r.share, "--color": look(r.material).color }}>
                <strong>{notCounted(r) ? tr("not counted") : kg(r[measure])}</strong>
                <i className="impact-bar" />
                <i className="impact-bin"><StillBin name={r.material} tosses={0} /><BinFace name={r.material} index={i} mood={i === bins.length - 1 ? "happy" : "idle"} /></i>
                <span>{tr.material(r.material)}<small>{r.unit !== "kg" && `${n(r.quantity)} ${tr.unit(r.unit)}`}</small></span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <div className="impact-more">
        {error && <p style={ui.error}>{error}</p>}
        <p className="impact-fresh">
          {data.simulated && <span>{tr("These numbers include simulated collections, made for the demonstration.")}</span>}
          <span>{data.updated_at ? tr("Updated {date}", { date: showDateTime(data.updated_at) }) : tr("Not calculated yet.")} <button type="button" onClick={refresh} disabled={busy}>{busy ? tr("Updating…") : tr("Update now")}</button></span>
        </p>

        {!nothing && (
          <div className="impact-two">
            <section>
              <h3>{tr("Month by month")}</h3>
              <p>{tr("Best month: {month}, with {kg}.", { month: showMonth(best.month, box.lang, true), kg: kg(best[measure]) })} {tr("The current month is not finished.")}</p>
              <ol className="impact-months" dir="ltr" data-many={months.length > 12} aria-label={measureName}>
                {months.map((m, i) => (
                  <li key={m.month} style={{ "--share": m.share }} data-best={m === best} title={`${showMonth(m.month, box.lang, true)}: ${kg(m[measure])}`}>
                    <b>{n(m[measure])}</b><i /><span>{(months.length - 1 - i) % every === 0 && showMonth(m.month, box.lang)}</span>
                  </li>
                ))}
              </ol>
              <details className="more">
                <summary>{tr("Show the table")}</summary>
                <table style={ui.table}>
                  <thead><tr><th style={ui.th}>{tr("Month")}</th><th style={ui.th}>{tr("Weight recycled")}</th><th style={ui.th}>{tr("CO₂ avoided")}</th></tr></thead>
                  <tbody>{data.by_month.map((m) => (
                    <tr key={m.month}><td style={ui.td}>{showMonth(m.month, box.lang, true)}</td><td style={ui.td}>{kg(m.kg)}</td><td style={ui.td}>{kg(m.co2_kg)}</td></tr>
                  ))}</tbody>
                </table>
              </details>
            </section>
            <section>
              <h3>{tr("By area")}</h3>
              {areas.length > 1 && <p>{tr("{name} comes first, with {n}% of the total.", { name: area(areas[0].area), n: n((areas[0][measure] / total) * 100) })}</p>}
              <ol className="impact-areas">
                {areas.map((r) => <li key={r.area} style={{ "--share": r.share }}><span>{area(r.area)}</span><i /><b>{kg(r[measure])}</b></li>)}
              </ol>
            </section>
          </div>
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
    </div>
  );
}
