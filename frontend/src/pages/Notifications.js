import { useEffect, useState } from "react";
import { useTr } from "../i18n/LanguageContext";
import { showDateTime } from "../utils/dates";
import { useNavigate } from "react-router-dom";
import api from "../api/axios";
import ui from "../styles/ui";
import { Bell, CircleCheck, Factory, Gift, Package, Sprout, Ticket, Truck, User } from "lucide-react";
import CoinIcon from "../components/CoinIcon";

const ICONS = {
  pickup: Truck, collection: CircleCheck, coins: CoinIcon, offer: Gift, coupon: Ticket, account: User,
  eco_points: Sprout, lot: Package, order: Factory,
};

export default function Notifications() {
  const tr = useTr();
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
        <h2>{tr("Notifications")}</h2>
        {items.some((n) => !n.is_read) && <button style={ui.smallButton} onClick={readAll}>{tr("Mark all as read")}</button>}
      </div>
      {items.length === 0 ? <p>{tr("No notifications yet.")}</p> : items.map((n) => {
        const Icon = ICONS[n.kind] || Bell;
        return (
        <div key={n.id} role="button" tabIndex={0} onClick={() => open(n)}
          onKeyDown={(e) => e.key === "Enter" && open(n)}
          style={{ ...ui.card, cursor: "pointer", background: n.is_read ? "white" : "var(--glass-tint)", display: "flex", gap: 12 }}>
          <Icon size={24} />
          <div>
            <div style={{ fontWeight: n.is_read ? "normal" : "bold" }}>{tr.server(n.message)}</div>
            <div style={ui.muted}>{showDateTime(n.created_at)}</div>
          </div>
        </div>
        );
      })}
    </div>
  );
}
