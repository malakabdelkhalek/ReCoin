import { useEffect, useState } from "react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";

// Collector side of US11 + US12: accept regular and bulky pickups at businesses, then enter what was collected.
export default function CollectorBusinessPickups() {
  const [pickups, setPickups] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [quantities, setQuantities] = useState({}); // {pickupId: {materialId: qty}}
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => api.get("/business/pickups/").then((r) => setPickups(r.data))
    .catch(() => setError("Could not load the pickups."));
  useEffect(() => {
    load();
    api.get("/waste/materials/").then((r) => setMaterials(r.data));
  }, []);

  const act = async (id, action) => {
    setError(null);
    setMessage(null);
    try {
      await api.post(`/business/pickups/${id}/${action}/`);
      setMessage(action === "accept" ? "Pickup accepted." : "Pickup released.");
    } catch (err) { setError(apiError(err)); }
    load();
  };

  const setQty = (pid, mid, value) =>
    setQuantities({ ...quantities, [pid]: { ...(quantities[pid] || {}), [mid]: value } });

  const complete = async (p) => {
    setError(null);
    setMessage(null);
    const items = Object.entries(quantities[p.id] || {})
      .filter(([, q]) => q !== "" && Number(q) > 0)
      .map(([material, quantity]) => ({ material: Number(material), quantity }));
    try {
      const r = await api.post(`/business/pickups/${p.id}/complete/`, { items });
      setMessage(`Pickup #${p.id} completed: ${r.data.business_name} earned ${r.data.eco_points} Eco Points.`);
      load();
    } catch (err) { setError(apiError(err, "Could not complete the pickup.")); }
  };

  const open = pickups.filter((p) => p.status === "pending");
  const mine = pickups.filter((p) => p.status === "accepted");
  const done = pickups.filter((p) => p.status === "completed");

  const Head = ({ p }) => (
    <>
      <div style={styles.head}>
        <strong>#{p.id} — {p.business_name}</strong>
        <span><Badge status={p.kind} /> <Badge status={p.status} /></span>
      </div>
      <div>{new Date(p.date).toLocaleDateString()} · {p.time_slot}</div>
      <div>{p.address}{p.business_phone && `, phone ${p.business_phone}`}</div>
      <div style={ui.muted}>{p.description}{p.item_count ? ` (${p.item_count} items)` : ""}</div>
      {p.photo && <a href={p.photo} target="_blank" rel="noreferrer">See photo</a>}
    </>
  );

  return (
    <div style={ui.container}>
      <h2>Business pickups</h2>
      {error && <p style={ui.error}>{error}</p>}
      {message && <p style={ui.success}>{message}</p>}

      <h3>My accepted pickups ({mine.length})</h3>
      {mine.length === 0 && <p style={ui.muted}>None.</p>}
      {mine.map((p) => (
        <div key={p.id} style={ui.card}>
          <Head p={p} />
          <p style={ui.muted}>Weigh or count what you collect. Leave a material empty if there is none.</p>
          <div style={ui.row}>
            {materials.map((m) => (
              <label key={m.id} style={{ fontSize: "0.9rem" }}>
                {m.name} ({m.unit})<br />
                <input type="number" min="0" step="0.01" style={{ ...ui.input, width: 110 }}
                  value={quantities[p.id]?.[m.id] ?? ""} onChange={(e) => setQty(p.id, m.id, e.target.value)} />
              </label>
            ))}
          </div>
          <div style={{ ...ui.row, marginTop: 8 }}>
            <button style={ui.smallButton} onClick={() => complete(p)}>Confirm collection</button>
            <button style={ui.ghostButton} onClick={() => act(p.id, "cancel")}>Release</button>
          </div>
        </div>
      ))}

      <h3>Open pickups ({open.length})</h3>
      {open.length === 0 && <p style={ui.muted}>No open pickups.</p>}
      {open.map((p) => (
        <div key={p.id} style={ui.card}>
          <Head p={p} />
          <button style={{ ...ui.smallButton, marginTop: 8 }} onClick={() => act(p.id, "accept")}>Accept</button>
        </div>
      ))}

      {done.length > 0 && (
        <>
          <h3>Completed</h3>
          <table style={ui.table}>
            <thead><tr><th style={ui.th}>Pickup</th><th style={ui.th}>Collected</th><th style={ui.th}>Eco Points</th></tr></thead>
            <tbody>
              {done.map((p) => (
                <tr key={p.id}>
                  <td style={ui.td}>#{p.id} — {p.business_name}</td>
                  <td style={ui.td}>{p.items.map((i) => `${i.quantity} ${i.unit} ${i.material_name}`).join(", ")}</td>
                  <td style={ui.td}>+{p.eco_points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}

const styles = { head: { display: "flex", justifyContent: "space-between", alignItems: "center" } };
