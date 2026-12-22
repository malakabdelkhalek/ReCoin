import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { showDate } from "../../utils/dates";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";

// US16: follow orders and see where the material of each lot comes from (traceability).
export default function FactoryOrders() {
  const tr = useTr();
  const [orders, setOrders] = useState([]);
  const [details, setDetails] = useState({});
  const [error, setError] = useState(null);

  const load = () => api.get("/lots/orders/").then((r) => setOrders(r.data));
  useEffect(() => { load(); }, []);

  const trace = async (o) => {
    if (details[o.id]) return setDetails({ ...details, [o.id]: null });
    setError(null);
    try {
      const r = await api.get(`/lots/orders/${o.id}/`);
      setDetails({ ...details, [o.id]: r.data.traceability });
    } catch (err) { setError(apiError(err)); }
  };

  const cancel = async (o) => {
    setError(null);
    try { await api.post(`/lots/orders/${o.id}/cancel/`); load(); } catch (err) { setError(apiError(err)); }
  };

  return (
    <div style={ui.container}>
      <h2>{tr("My orders")}</h2>
      {error && <p style={ui.error}>{error}</p>}
      {orders.length === 0 && <p style={ui.muted}>{tr("No orders yet. Order a lot from Lots.")}</p>}
      {orders.map((o) => (
        <div key={o.id} style={ui.card}>
          <div style={styles.head}>
            <strong><code>{o.lot.code}</code> — {Number(o.lot.quantity)} {tr.unit(o.lot.unit)} {tr.material(o.lot.material_name)}</strong>
            <Badge status={o.status} />
          </div>
          <div>{o.total_price} TND · {tr("ordered {date}", { date: showDate(o.created_at) })}
            {o.delivered_at && ` · ${tr("delivered {date}: +{n} Eco Points", { date: showDate(o.delivered_at), n: o.eco_points })}`}
          </div>
          <div style={{ ...ui.row, marginTop: 8 }}>
            <button style={ui.smallButton} onClick={() => trace(o)}>{details[o.id] ? tr("Hide") : tr("Traceability")}</button>
            {o.status === "placed" && <button style={ui.ghostButton} onClick={() => cancel(o)}>{tr("Cancel order")}</button>}
          </div>
          {details[o.id] && (
            <table style={{ ...ui.table, marginTop: 8 }}>
              <thead><tr><th style={ui.th}>{tr("Date")}</th><th style={ui.th}>{tr("Source")}</th><th style={ui.th}>{tr("Reference")}</th><th style={ui.th}>{tr("Quantity")}</th></tr></thead>
              <tbody>
                {details[o.id].map((row, i) => (
                  <tr key={i}>
                    <td style={ui.td}>{showDate(row.date)}</td>
                    <td style={ui.td}>{tr.server(row.source)}</td>
                    <td style={ui.td}>{row.reference}</td>
                    <td style={ui.td}>{Number(row.quantity)} {tr.unit(o.lot.unit)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ))}
    </div>
  );
}

const styles = { head: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 } };
