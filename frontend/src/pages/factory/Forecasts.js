import { useEffect, useState } from "react";
import { Area, CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Info } from "lucide-react";
import api from "../../api/axios";
import { showMonth, showNumber } from "../../charts/format";
import "../../charts/charts.css";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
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
  const n = (v) => showNumber(v, code, v < 10 ? 1 : 0);
  const amount = (v) => `${n(v)} ${tr.unit(m.unit)}`;

  // The dashed line starts from the last known month, so both lines touch
  const rows = m ? [
    ...m.history.map((h, i) => (i === m.history.length - 1 && m.forecast.length ? { ...h, expected: h.quantity, range: [h.quantity, h.quantity] } : h)),
    ...m.forecast.map((f) => ({ month: f.month, expected: f.expected, range: [f.low, f.high] })),
  ] : [];

  const tip = ({ active, payload }) => {
    if (!active || !payload?.length) return null;
    const row = payload[0].payload;
    return (
      <div className="tip" dir={box.dir}>
        <strong>{showMonth(row.month, box.lang, true)}</strong>
        {row.quantity !== undefined ? <span>{tr("Collected")}: {amount(row.quantity)}</span>
          : <><span>{tr("Expected")}: {amount(row.expected)}</span><span>{tr("between {a} and {b}", { a: n(row.range[0]), b: n(row.range[1]) })}</span></>}
      </div>
    );
  };

  return (
    <div style={ui.container}>
      <h2>{tr("Volume forecasts")}</h2>
      <p style={ui.muted}>{tr("What the whole platform will probably collect, to plan your purchases.")}</p>
      {!m ? <p>{tr("Not calculated yet.")}</p> : (
        <>
          <div className="filters">
            <label>{tr("Material")}
              <select value={name} onChange={(e) => setName(e.target.value)}>{data.materials.map((x) => <option key={x.material} value={x.material}>{tr.material(x.material)}</option>)}</select>
            </label>
          </div>
          {data.simulated && <p className="note"><Info size={19} />{tr("This forecast was calculated with simulated collections, made for the demonstration. Do not use it to buy.")}</p>}
          {m.forecast.length === 0 ? <p>{tr("There is no forecast for this material yet: it needs at least 6 months of collections.")}</p> : (
            <>
              <h3>{tr.material(m.material)}, {tr("per month")} ({tr.unit(m.unit)})</h3>
              <div className="legend">
                <span><i />{tr("Collected")}</span><span><i className="dash" />{tr("Expected")}</span><span><i className="range" />{tr("Probable range")}</span>
                {m.need && <span><i className="need" />{tr("Your need: {n}", { n: amount(m.need) })}</span>}
              </div>
              <div className="chart">
                <ResponsiveContainer>
                  <ComposedChart data={rows} accessibilityLayer margin={{ right: 14 }}>
                    <CartesianGrid vertical={false} stroke="#e8eaec" />
                    <XAxis dataKey="month" tickFormatter={(v) => showMonth(v, box.lang)} tickLine={false} axisLine={{ stroke: "#c4c9cc" }} minTickGap={14} />
                    <YAxis tickFormatter={n} tickLine={false} axisLine={false} width={58} domain={[0, "auto"]} />
                    <Tooltip content={tip} isAnimationActive={false} />
                    <Area dataKey="range" stroke="none" fill="var(--pet)" fillOpacity={0.14} activeDot={false} isAnimationActive={false} />
                    {m.need && <ReferenceLine y={m.need} ifOverflow="extendDomain" stroke="var(--ink-soft)" strokeWidth={1.5} strokeDasharray="6 4" />}
                    <Line dataKey="quantity" stroke="var(--pet)" strokeWidth={2} dot={false} isAnimationActive={false} />
                    <Line dataKey="expected" stroke="var(--pet)" strokeWidth={2} strokeDasharray="5 5" dot={false} isAnimationActive={false} />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <p style={{ margin: "16px 0" }}>
                {m.error_pct !== null && tr("This is an estimate. Tested on the last 12 months, it was {n}% off on average.", { n: Math.round(m.error_pct) })}{" "}
                {m.method === "prophet" ? tr("Method: Prophet, a model that follows the trend and the seasons.")
                  : tr("Method: the average of the last 3 months, which was closer than the Prophet model in our tests.")}
              </p>
              <table style={ui.table}>
                <thead><tr><th style={ui.th}>{tr("Month")}</th><th style={ui.th}>{tr("Expected")}</th><th style={ui.th}>{tr("Probable range")}</th></tr></thead>
                <tbody>{m.forecast.map((f) => (
                  <tr key={f.month}><td style={ui.td}>{showMonth(f.month, box.lang, true)}</td><td style={ui.td}>{amount(f.expected)}</td>
                    <td style={ui.td}>{tr("between {a} and {b}", { a: n(f.low), b: n(f.high) })}</td></tr>
                ))}</tbody>
              </table>
            </>
          )}
        </>
      )}
    </div>
  );
}
