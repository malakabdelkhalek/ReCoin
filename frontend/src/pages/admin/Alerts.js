import { useEffect, useState } from "react";
import api from "../../api/axios";
import { useTr } from "../../i18n/LanguageContext";
import ui, { Badge } from "../../styles/ui";
import { showDateTime } from "../../utils/dates";
import { apiError } from "../../utils/errors";

const REASONS = {
  quantity: "{n} times the usual quantity for this material",
  many: "{n} declarations in 24 hours",
  overstated: "Before, this person declared {n} times what collectors found",
  refused: "{n}% of this person's checked declarations were refused",
};

// US20: declarations that look unusual. The admin always decides.
export default function Alerts() {
  const tr = useTr();
  const [alerts, setAlerts] = useState(null);
  const [reviewed, setReviewed] = useState([]);
  const [error, setError] = useState(null);

  const load = () => Promise.all([
    api.get("/analytics/alerts/").then((r) => setAlerts(r.data)),
    api.get("/analytics/alerts/?status=reviewed").then((r) => setReviewed(r.data)),
  ]);
  useEffect(() => { // new declarations are checked each time the page opens
    api.post("/analytics/alerts/").then(load).catch((err) => { setAlerts([]); setError(apiError(err)); });
  }, []);

  const review = async (a, reject) => {
    if (reject && !window.confirm(tr("Refuse this declaration? {name} will be told and will get no Coins for it.", { name: a.declaration.username }))) return;
    setError(null);
    try { await api.post(`/analytics/alerts/${a.id}/review/`, { reject }); } catch (err) { setError(apiError(err)); }
    load();
  };

  const what = ({ declaration: d }) => `${d.username} — ${Number(d.quantity)} ${tr.unit(d.unit)} ${tr.material(d.material)}`;
  if (!alerts) return <div style={ui.container}><p>{tr("Checking the declarations…")}</p></div>;

  return (
    <div style={ui.container}>
      <h2>{tr("Declarations to check")}</h2>
      <p style={ui.muted}>{tr("These declarations are different from the usual ones. That does not prove a fraud: look before you decide.")}</p>
      {error && <p style={ui.error}>{error}</p>}
      {alerts.length === 0 && <p>{tr("Nothing unusual at the moment.")}</p>}
      {alerts.map((a) => (
        <div key={a.id} style={ui.card}>
          <strong>{what(a)}</strong>
          <div style={ui.muted}>{tr(a.declaration.role)} · {showDateTime(a.declaration.created_at)}</div>
          <ul style={{ margin: "8px 0", paddingInlineStart: 20 }}>{a.reasons.map((r) => <li key={r.code}>{tr(REASONS[r.code], { n: r.value })}</li>)}</ul>
          {a.declaration.photo && <p><a href={a.declaration.photo} target="_blank" rel="noreferrer">{tr("See the photo")}</a></p>}
          <div style={ui.row}>
            <button type="button" style={ui.smallButton} onClick={() => review(a, false)}>{tr("It's fine")}</button>
            <button type="button" style={ui.ghostButton} onClick={() => review(a, true)}>{tr("Refuse the declaration")}</button>
          </div>
        </div>
      ))}
      {reviewed.length > 0 && (
        <>
          <h3>{tr("Already checked")}</h3>
          <table style={ui.table}>
            <thead><tr><th style={ui.th}>{tr("Declaration")}</th><th style={ui.th}>{tr("Decision")}</th><th style={ui.th}>{tr("Date")}</th></tr></thead>
            <tbody>{reviewed.map((a) => (
              <tr key={a.id}>
                <td style={ui.td}>{what(a)}</td>
                <td style={ui.td}><Badge status={a.status === "confirmed" ? "rejected" : "verified"} label={a.status === "confirmed" ? tr("Refused") : tr("Fine")} /></td>
                <td style={ui.td}>{showDateTime(a.reviewed_at)}</td>
              </tr>
            ))}</tbody>
          </table>
        </>
      )}
    </div>
  );
}
