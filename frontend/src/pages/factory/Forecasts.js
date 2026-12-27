import { useEffect, useState } from "react";
import api from "../../api/axios";
import BinFace from "../../bins/BinFace";
import StillBin from "../../bins/StillBin";
import { sortMaterials } from "../../bins/categories";
import "../../bins/bins.css";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/impact.css";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
import { scene } from "../../landing/street";
import ui from "../../styles/ui";
import { apiError } from "../../utils/errors";

// US18: how much of each material will probably be collected in the next months.
export default function Forecasts() {
  const tr = useTr();
  const { code, box } = useLanguage();
  const [data, setData] = useState(null);
  const [name, setName] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get("/analytics/forecasts/").then((r) => {
      setData(r.data);
      const list = r.data.materials;
      setName((list.find((m) => m.need && m.forecast.length) || list.find((m) => m.forecast.length) || list[0])?.material);
    }).catch((err) => setError(apiError(err)));
  }, []);

  if (error) return <div style={ui.container}><p style={ui.error}>{error}</p></div>;
  if (!data) return <div style={ui.container}><p>{tr("Loading…")}</p></div>;
  const m = data.materials.find((x) => x.material === name);
  if (!m) return <div style={ui.container}><h2>{tr("Volume forecasts")}</h2><p>{tr("Not calculated yet.")}</p></div>;

  const n = (v) => showNumber(v, code, v < 10 ? 1 : 0);
  const amount = (v, unit = m.unit) => `${n(v)} ${tr.unit(unit)}`;
  // The forecast starts with the current month: the title is about the next one
  const next = (x) => x.forecast[1] || x.forecast[0];
  const soon = next(m);
  const need = m.need && amount(m.need);
  const most = Math.max(m.need || 0, ...m.history.map((h) => h.quantity), ...m.forecast.map((f) => f.high)) || 1;
  const bars = [
    ...m.history.map((h) => ({ month: h.month, value: h.quantity, top: h.quantity })),
    ...m.forecast.map((f) => ({ month: f.month, value: f.expected, top: f.high, low: f.low })),
  ];
  const range = (f) => tr("between {a} and {b}", { a: n(f.low), b: n(f.high) });

  return (
    <div className="impact">
      <section className="impact-street forecast-street" style={{ "--street": `url("${scene("yard")}")` }}>
        <div className="impact-title">
          <h2>{soon ? tr("{material}: about {amount} in {month}", { material: tr.material(m.material), amount: amount(soon.expected), month: showMonth(soon.month, box.lang, true) }) : tr.material(m.material)}</h2>
          <p>
            {!soon ? tr("There is no forecast for this material yet: it needs at least 6 months of collections.")
              : tr("The whole platform will probably collect between {a} and {b}.", { a: n(soon.low), b: amount(soon.high) })}{" "}
            {soon && need && (soon.low > m.need ? tr("That is more than your need: {n} per month.", { n: need })
              : soon.high < m.need ? tr("That is less than your need: {n} per month.", { n: need })
                : tr("Your need, {n} per month, is inside that range, so it may not be enough.", { n: need }))}
          </p>
        </div>
        <ul className="impact-bins" aria-label={tr("Material")}>
          {sortMaterials(data.materials.map((x) => ({ ...x, name: x.material }))).map((x, i) => (
            <li key={x.name}>
              <button type="button" aria-pressed={x.name === name} onClick={() => setName(x.name)}>
                <i className="impact-bin"><StillBin name={x.name} open={x.name === name} tosses={0} /><BinFace name={x.name} index={i} mood={x.name === name ? "happy" : "idle"} /></i>
                <span>{tr.material(x.name)}<small>{next(x) && amount(next(x).expected, x.unit)}</small></span>
              </button>
            </li>
          ))}
        </ul>
      </section>

      <div className="impact-more">
        {data.simulated && <p className="impact-fresh"><strong>{tr("This forecast was calculated with simulated collections, made for the demonstration. Do not use it to buy.")}</strong></p>}
        {soon && (
          <div className="impact-two">
            <section>
              <h3>{tr.material(m.material)}, {tr("per month")} ({tr.unit(m.unit)})</h3>
              <p className="impact-legend">
                <span><i />{tr("Collected")}</span><span><i className="soon" />{tr("Expected")}</span><span><i className="range" />{tr("Probable range")}</span>
                {need && <span><i className="need" />{tr("Your need: {n}", { n: need })}</span>}
              </p>
              <ol className="impact-months forecast-months" dir="ltr">
                {bars.map((b, i) => (
                  <li key={b.month} className={b.low === undefined ? undefined : "soon"} style={{ "--share": b.value / most, "--top": b.top / most, "--low": (b.low || 0) / most }}
                    title={`${showMonth(b.month, box.lang, true)}: ${amount(b.value)}${b.low === undefined ? "" : ` (${range({ low: b.low, high: b.top })})`}`}>
                    <b>{n(b.value)}</b><div><i />{b.low !== undefined && <em />}</div><span>{(bars.length - 1 - i) % 2 === 0 && showMonth(b.month, box.lang)}</span>
                  </li>
                ))}
                {need && <li className="forecast-need" style={{ "--share": m.need / most }} aria-hidden="true" />}
              </ol>
            </section>
            <section>
              <h3>{tr("The next months")}</h3>
              <table className="forecast-list">
                <tbody>{m.forecast.map((f) => (
                  <tr key={f.month}><th scope="row">{showMonth(f.month, box.lang, true)}</th><td><strong>{amount(f.expected)}</strong><small>{range(f)}</small></td></tr>
                ))}</tbody>
              </table>
              <p style={ui.muted}>
                {m.error_pct !== null && tr("This is an estimate. Tested on the last 12 months, it was {n}% off on average.", { n: Math.round(m.error_pct) })}{" "}
                {m.method === "prophet" ? tr("Method: Prophet, a model that follows the trend and the seasons.")
                  : tr("Method: the average of the last 3 months, which was closer than the Prophet model in our tests.")}
              </p>
            </section>
          </div>
        )}
      </div>
    </div>
  );
}
