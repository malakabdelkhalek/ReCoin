import { useEffect, useState } from "react";
import { Printer } from "lucide-react";
import api from "../../api/axios";
import { look } from "../../bins/categories";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/impact.css";
import CoinIcon from "../../components/CoinIcon";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
import { scene } from "../../landing/street";
import ui from "../../styles/ui";
import { showDate } from "../../utils/dates";
import { apiError } from "../../utils/errors";
import "../awards.css";

const THIS_YEAR = new Date().getFullYear();

// Anonymous report of one year, for a municipality, a company or an association.
export default function Report() {
  const tr = useTr();
  const { code, box } = useLanguage();
  const [choice, setChoice] = useState({ year: THIS_YEAR, area: "" });
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let current = true;
    setError(null);
    api.get("/awards/report/", { params: { year: choice.year, ...(choice.area && { area: choice.area }) } })
      .then((r) => current && setData(r.data)).catch((err) => { setData(null); setError(apiError(err)); });
    return () => { current = false; };
  }, [choice]);

  const kg = (v) => (v === null ? tr("hidden") : `${showNumber(v, code)} ${tr.unit("kg")}`);
  const area = (name) => (name === null ? tr("Others (small groups)") : name === "Other" || name === "Not located" ? tr(name) : name);
  const tables = data && !data.too_small ? [
    [tr("By material"), data.by_material.map((r) => [r.name === null ? tr("Others (small groups)") : tr.material(r.name), r, r.name && look(r.name).color])],
    [tr("By area"), data.by_area.map((r) => [area(r.name), r])],
    [tr("Month by month"), data.by_month.map((r) => [showMonth(r.month, box.lang, true), r])],
  ].filter(([, rows]) => rows.length) : [];

  // Excel in French expects ";" and a decimal comma
  const download = () => {
    const [mark, number] = code === "en" ? [",", (v) => (v === null ? "" : v.toFixed(2))] : [";", (v) => (v === null ? "" : v.toFixed(2).replace(".", ","))];
    const cell = (v) => `"${String(v).replaceAll('"', '""')}"`;
    const lines = [[tr("Table"), tr("Name"), `${tr("Weight recycled")} (kg)`, `${tr("CO₂ avoided")} (kg)`].map(cell).join(mark),
      ...tables.flatMap(([title, rows]) => rows.map(([name, r]) => [cell(title), cell(name), number(r.kg), number(r.kg > 0 && r.co2_kg === 0 ? null : r.co2_kg)].join(mark)))];
    if (data.simulated) lines.push(cell(tr("These numbers include simulated collections, made for the demonstration.")));
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\ufeff" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" }));
    link.download = `recoin-${data.year}${data.area ? `-${data.area.normalize("NFD").replace(/[^A-Za-z]+/g, "").toLowerCase()}` : ""}.csv`;
    link.click();
    URL.revokeObjectURL(link.href);
  };

  return (
    <div style={ui.container}>
      <div className="no-print">
        <h2>{tr("Impact report")}</h2>
        <p style={ui.muted}>{tr("For municipalities, companies and associations. It contains no name.")}</p>
        <div className="impact-choices">
          <select aria-label={tr("Year")} value={choice.year} onChange={(e) => setChoice({ year: Number(e.target.value), area: "" })}>{[0, 1, 2, 3].map((n) => <option key={n}>{THIS_YEAR - n}</option>)}</select>
          <select aria-label={tr("Area")} value={choice.area} onChange={(e) => setChoice({ ...choice, area: e.target.value })}>
            <option value="">{tr("All areas")}</option>{(data?.areas || []).map((a) => <option key={a} value={a}>{area(a)}</option>)}
          </select>
          {tables.length > 0 && <>
            <button type="button" style={ui.button} onClick={() => window.print()}><Printer size={18} style={{ verticalAlign: "-4px" }} /> {tr("Print or save as PDF")}</button>
            <button type="button" className="as-link" onClick={download}>{tr("Download for Excel")}</button>
          </>}
        </div>
      </div>
      {error && <p style={ui.error}>{error}</p>}
      {!data ? !error && <p>{tr("Loading…")}</p> : data.too_small ? (
        <p>{tr("Fewer than {n} people or businesses took part: a report could reveal who they are.", { n: data.minimum })}</p>
      ) : (
        <article className="paper report">
          <img className="report-street" src={scene("strip-depot")} alt="" />
          <header>
            <h2>{tr("Recycling in {year}", { year: data.year })}{data.area && ` — ${area(data.area)}`}</h2>
            <p className="report-brand"><CoinIcon size={26} />ReCoin</p>
          </header>
          <p className="report-lead">{tr("{kg} recycled. That is about {co2} of CO₂ avoided, by our estimate. {n} people and businesses took part.", { kg: kg(data.total.kg), co2: kg(data.total.co2_kg), n: showNumber(data.participants, code) })}</p>
          {data.simulated && <p><strong>{tr("These numbers include simulated collections, made for the demonstration.")}</strong></p>}
          {!data.finished && <p>{tr("The year is not finished: numbers up to {date}.", { date: showDate(data.today) })}</p>}
          {tables.map(([title, rows]) => {
            const most = Math.max(...rows.map(([, r]) => r.kg || 0)) || 1;
            return (
              <table key={title}>
                <thead><tr><th colSpan={2}>{title}</th><th>{tr("Weight recycled")}</th><th>{tr("CO₂ avoided")}</th></tr></thead>
                <tbody>{rows.map(([name, r, color]) => (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    <td aria-hidden="true">{r.kg > 0 && <i style={{ width: `${(r.kg / most) * 100}%`, background: color || undefined }} />}</td>
                    <td>{kg(r.kg)}</td><td>{r.kg > 0 && r.co2_kg === 0 ? tr("not counted") : kg(r.co2_kg)}</td>
                  </tr>
                ))}</tbody>
              </table>
            );
          })}
          <h3>{tr("Method")}</h3>
          <p>{tr("Only quantities checked by a collector are counted. The weight of bottles and cans is an average per piece.")}</p>
          <p>{tr("CO₂ avoided is an estimate: weight × the factor of the material. Most factors are American averages, because we found none for Tunisia.")}</p>
          <p>{tr("Groups of fewer than {n} people or businesses are put together or hidden, so nobody can be recognised.", { n: data.minimum })}</p>
        </article>
      )}
    </div>
  );
}
