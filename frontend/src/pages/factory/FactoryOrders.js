import { useEffect, useState } from "react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";

// US16: follow orders and see where the material of each lot comes from (traceability).
export default function FactoryOrders() {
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
      <h2>My orders</h2>
      {error && <p style={ui.error}>{error}</p>}
      {orders.length === 0 && <p style={ui.muted}>No orders yet. Order a lot from Lots.</p>}
      {orders.map((o) => (
        <div key={o.id} style={ui.card}>
          <div style={styles.head}>
            <strong><code>{o.lot.code}</code> — {o.lot.quantity} {o.lot.unit} of {o.lot.material_name}</strong>
            <Badge status={o.status} />
          </div>
          <div>{o.total_price} TND · ordered {new Date(o.created_at).toLocaleDateString()}
            {o.delivered_at && ` · delivered ${new Date(o.delivered_at).toLocaleDateString()} · +${o.eco_points} Eco Points`}
          </div>
          <div style={{ ...ui.row, marginTop: 8 }}>
            <button style={ui.smallButton} onClick={() => trace(o)}>{details[o.id] ? "Hide" : "Traceability"}</button>
            {o.status === "placed" && <button style={ui.ghostButton} onClick={() => cancel(o)}>Cancel order</button>}
          </div>
          {details[o.id] && (
            <table style={{ ...ui.table, marginTop: 8 }}>
              <thead><tr><th style={ui.th}>Date</th><th style={ui.th}>Source</th><th style={ui.th}>Reference</th><th style={ui.th}>Quantity</th></tr></thead>
              <tbody>
                {details[o.id].map((row, i) => (
                  <tr key={i}>
                    <td style={ui.td}>{row.date}</td>
                    <td style={ui.td}>{row.source}</td>
                    <td style={ui.td}>{row.reference}</td>
                    <td style={ui.td}>{row.quantity} {o.lot.unit}</td>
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
