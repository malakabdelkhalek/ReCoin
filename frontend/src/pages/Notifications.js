import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../api/axios";
import ui from "../styles/ui";

const ICONS = { pickup: "🚚", collection: "✅", coins: "🪙", offer: "🎁", coupon: "🎟️", account: "👤", eco_points: "🌱", lot: "📦", order: "🏭" };

export default function Notifications() {
  const [items, setItems] = useState([]);
  const navigate = useNavigate();

  const load = () => api.get("/notifications/").then((r) => setItems(r.data));
  useEffect(() => { load(); }, []);

  const open = async (n) => {
    if (!n.is_read) await api.post(`/notifications/${n.id}/read/`);
    if (n.link) navigate(n.link); else load();
  };

  const readAll = async () => {
    await api.post("/notifications/read-all/");
    load();
  };

  return (
    <div style={ui.container}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Notifications</h2>
        {items.some((n) => !n.is_read) && <button style={ui.smallButton} onClick={readAll}>Mark all as read</button>}
      </div>
      {items.length === 0 ? <p>No notifications yet.</p> : items.map((n) => (
        <div key={n.id} onClick={() => open(n)}
          style={{ ...ui.card, cursor: "pointer", background: n.is_read ? "white" : "#e8f5e9", display: "flex", gap: 12 }}>
          <span style={{ fontSize: "1.4rem" }}>{ICONS[n.kind] || "🔔"}</span>
          <div>
            <div style={{ fontWeight: n.is_read ? "normal" : "bold" }}>{n.message}</div>
            <div style={ui.muted}>{new Date(n.created_at).toLocaleString()}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
