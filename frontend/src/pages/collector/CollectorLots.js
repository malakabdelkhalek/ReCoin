import { useEffect, useState } from "react";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";

// US10: group verified items into lots and sell them to factories; deliver the orders.
export default function CollectorLots() {
  const [groups, setGroups] = useState([]);
  const [lots, setLots] = useState([]);
  const [orders, setOrders] = useState([]);
  const [needs, setNeeds] = useState([]);
  const [picked, setPicked] = useState({}); // "type:id" -> true
  const [forms, setForms] = useState({}); // materialId -> {price_per_unit, region}
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    api.get("/lots/items/").then((r) => setGroups(r.data));
    api.get("/lots/").then((r) => setLots(r.data));
    api.get("/lots/orders/").then((r) => setOrders(r.data));
    api.get("/lots/needs/").then((r) => setNeeds(r.data));
  };
  useEffect(() => { load(); }, []);

  const key = (i) => `${i.type}:${i.id}`;
  const toggle = (i) => setPicked({ ...picked, [key(i)]: !picked[key(i)] });
  const selectAll = (g) => {
    const next = { ...picked };
    g.items.forEach((i) => { next[key(i)] = true; });
    setPicked(next);
  };
  const setForm = (mid, field, value) => setForms({ ...forms, [mid]: { ...(forms[mid] || {}), [field]: value } });

  const createLot = async (g) => {
    setError(null);
    setMessage(null);
    const chosen = g.items.filter((i) => picked[key(i)]);
    const f = forms[g.material] || {};
    try {
      const r = await api.post("/lots/", {
        material: g.material,
        collection_items: chosen.filter((i) => i.type === "collection").map((i) => i.id),
        business_items: chosen.filter((i) => i.type === "business").map((i) => i.id),
        price_per_unit: f.price_per_unit, region: f.region || "",
      });
      setMessage(`Lot ${r.data.code} created: ${r.data.quantity} ${r.data.unit} of ${r.data.material_name}. Factories that need it were notified.`);
      setPicked({});
      load();
    } catch (err) { setError(apiError(err, "Could not create the lot.")); }
  };

  const deliver = async (o) => {
    try {
      await api.post(`/lots/orders/${o.id}/deliver/`);
      setMessage(`Lot ${o.lot.code} marked as delivered.`);
      load();
    } catch (err) { setError(apiError(err)); }
  };

  return (
    <div style={ui.container}>
      <h2>Lots</h2>
      {error && <p style={ui.error}>{error}</p>}
      {message && <p style={ui.success}>{message}</p>}

      <h3>Group materials into a lot</h3>
      {groups.length === 0 && <p style={ui.muted}>No verified items waiting. Validate collections and business pickups first.</p>}
      {groups.map((g) => {
        const chosen = g.items.filter((i) => picked[key(i)]);
        const total = chosen.reduce((s, i) => s + Number(i.quantity), 0);
        return (
          <div key={g.material} style={ui.card}>
            <div style={styles.head}>
              <strong>{g.material_name}</strong>
              <span>{Number(g.total)} {g.unit} available · <button style={styles.link} onClick={() => selectAll(g)}>select all</button></span>
            </div>
            {g.items.map((i) => (
              <label key={key(i)} style={{ display: "block" }}>
                <input type="checkbox" checked={!!picked[key(i)]} onChange={() => toggle(i)} />{" "}
                {i.source} · {i.date} · {Number(i.quantity)} {g.unit}
              </label>
            ))}
            <div style={{ ...ui.row, marginTop: 8 }}>
              <input type="number" min="0.001" step="0.001" style={ui.input} placeholder={`Price per ${g.unit} (TND)`}
                value={forms[g.material]?.price_per_unit || ""} onChange={(e) => setForm(g.material, "price_per_unit", e.target.value)} />
              <input style={ui.input} placeholder="Region (e.g. Tunis)" value={forms[g.material]?.region || ""}
                onChange={(e) => setForm(g.material, "region", e.target.value)} />
              <button style={ui.smallButton} disabled={chosen.length === 0} onClick={() => createLot(g)}>
                Create lot ({total} {g.unit})
              </button>
            </div>
          </div>
        );
      })}

      <h3>Orders to deliver</h3>
      {orders.filter((o) => o.status === "placed").length === 0 && <p style={ui.muted}>No orders waiting.</p>}
      {orders.filter((o) => o.status === "placed").map((o) => (
        <div key={o.id} style={ui.card}>
          <div style={styles.head}>
            <strong>{o.lot.code} → {o.factory_name}</strong>
            <Badge status={o.status} />
          </div>
          <div>{o.lot.quantity} {o.lot.unit} {o.lot.material_name} · {o.total_price} TND</div>
          <button style={{ ...ui.smallButton, marginTop: 8 }} onClick={() => deliver(o)}>Mark as delivered</button>
        </div>
      ))}

      <h3>My lots</h3>
      {lots.length === 0 ? <p style={ui.muted}>No lots yet.</p> : (
        <table style={ui.table}>
          <thead><tr><th style={ui.th}>Lot</th><th style={ui.th}>Material</th><th style={ui.th}>Quantity</th>
            <th style={ui.th}>Price</th><th style={ui.th}>Status</th></tr></thead>
          <tbody>
            {lots.map((l) => (
              <tr key={l.id}>
                <td style={ui.td}><code>{l.code}</code><div style={ui.muted}>{l.region}</div></td>
                <td style={ui.td}>{l.material_name}</td>
                <td style={ui.td}>{l.quantity} {l.unit}</td>
                <td style={ui.td}>{l.total_price} TND</td>
                <td style={ui.td}><Badge status={l.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h3>What factories need</h3>
      {needs.length === 0 ? <p style={ui.muted}>No published needs.</p> : needs.map((n) => (
        <div key={n.id} style={ui.card}>
          <strong>{n.factory_name}</strong>: {n.quantity_per_month} {n.unit} of {n.material_name} per month in {n.region}
          {n.note && <div style={ui.muted}>{n.note}</div>}
        </div>
      ))}
    </div>
  );
}

const styles = {
  head: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
  link: { background: "none", border: "none", color: "var(--pet)", cursor: "pointer", padding: 0 },
};
