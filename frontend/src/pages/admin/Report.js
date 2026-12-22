import { useEffect, useState } from "react";
import { Download, Info, Printer } from "lucide-react";
import api from "../../api/axios";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/charts.css";
import CoinIcon from "../../components/CoinIcon";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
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
    [tr("By material"), tr("Material"), data.by_material.map((r) => [r.name === null ? tr("Others (small groups)") : tr.material(r.name), r])],
    [tr("By area"), tr("Area"), data.by_area.map((r) => [area(r.name), r])],
    [tr("Month by month"), tr("Month"), data.by_month.map((r) => [showMonth(r.month, box.lang, true), r])],
  ].filter(([, , rows]) => rows.length) : [];

  // Excel in French expects ";" and a decimal comma
  const download = () => {
    const [mark, number] = code === "en" ? [",", (v) => (v === null ? "" : v.toFixed(2))] : [";", (v) => (v === null ? "" : v.toFixed(2).replace(".", ","))];
    const cell = (v) => `"${String(v).replaceAll('"', '""')}"`;
    const lines = [[tr("Table"), tr("Name"), `${tr("Weight recycled")} (kg)`, `${tr("CO₂ avoided")} (kg)`].map(cell).join(mark),
      ...tables.flatMap(([title, , rows]) => rows.map(([name, r]) => [cell(title), cell(name), number(r.kg), number(r.kg > 0 && r.co2_kg === 0 ? null : r.co2_kg)].join(mark)))];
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
        <div className="filters">
          <label>{tr("Year")}
            <select value={choice.year} onChange={(e) => setChoice({ year: Number(e.target.value), area: "" })}>{[0, 1, 2, 3].map((n) => <option key={n}>{THIS_YEAR - n}</option>)}</select>
          </label>
          <label>{tr("Area")}
            <select value={choice.area} onChange={(e) => setChoice({ ...choice, area: e.target.value })}>
              <option value="">{tr("All areas")}</option>{(data?.areas || []).map((a) => <option key={a} value={a}>{area(a)}</option>)}
            </select>
          </label>
          {tables.length > 0 && <>
            <button type="button" style={ui.button} onClick={() => window.print()}><Printer size={18} style={{ verticalAlign: "-4px" }} /> {tr("Print or save as PDF")}</button>
            <button type="button" style={{ ...ui.button, background: "#fff", color: "var(--ink)", border: "1px solid #8fa19b" }} onClick={download}><Download size={18} style={{ verticalAlign: "-4px" }} /> {tr("Download for Excel")}</button>
          </>}
        </div>
      </div>
      {error && <p style={ui.error}>{error}</p>}
      {!data ? !error && <p>{tr("Loading…")}</p> : data.too_small ? (
        <p>{tr("Fewer than {n} people or businesses took part: a report could reveal who they are.", { n: data.minimum })}</p>
      ) : (
        <article className="paper report">
          <p style={{ display: "flex", gap: 10, alignItems: "center", margin: 0, fontWeight: 700, fontSize: "1.2rem" }}><CoinIcon size={28} />ReCoin</p>
          <h2 style={{ marginTop: 18 }}>{tr("Recycling in {year}", { year: data.year })}{data.area && ` — ${area(data.area)}`}</h2>
          {!data.finished && <p style={ui.muted}>{tr("The year is not finished: numbers up to {date}.", { date: showDate(data.today) })}</p>}
          {data.simulated && <p className="note"><Info size={19} />{tr("These numbers include simulated collections, made for the demonstration.")}</p>}
          <dl className="figures">
            <div><dt>{tr("Weight recycled")}</dt><dd>{showNumber(data.total.kg, code)} <small>{tr.unit("kg")}</small></dd></div>
            <div><dt>{tr("CO₂ avoided")} ({tr("estimate")})</dt><dd>{showNumber(data.total.co2_kg, code)} <small>{tr.unit("kg")}</small></dd></div>
            <div><dt>{tr("People and businesses")}</dt><dd>{showNumber(data.participants, code)}</dd></div>
          </dl>
          {tables.map(([title, first, rows]) => (
            <section key={title}>
              <h3>{title}</h3>
              <table style={ui.table}>
                <thead><tr><th style={ui.th}>{first}</th><th style={ui.th}>{tr("Weight recycled")}</th><th style={ui.th}>{tr("CO₂ avoided")}</th></tr></thead>
                <tbody>{rows.map(([name, r]) => <tr key={name}><td style={ui.td}>{name}</td><td style={ui.td}>{kg(r.kg)}</td><td style={ui.td}>{r.kg > 0 && r.co2_kg === 0 ? tr("not counted") : kg(r.co2_kg)}</td></tr>)}</tbody>
              </table>
            </section>
          ))}
          <h3>{tr("Method")}</h3>
          <p>{tr("Only quantities checked by a collector are counted. The weight of bottles and cans is an average per piece.")}</p>
          <p>{tr("CO₂ avoided is an estimate: weight × the factor of the material. Most factors are American averages, because we found none for Tunisia.")}</p>
          <p>{tr("Groups of fewer than {n} people or businesses are put together or hidden, so nobody can be recognised.", { n: data.minimum })}</p>
        </article>
      )}
    </div>
  );
}
