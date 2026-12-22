import { useEffect, useState } from "react";
import api from "../../api/axios";
import { useAuth } from "../../context/AuthContext";
import ui, { Badge, GreenLabel, currentPosition } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { MapPin, Sprout } from "lucide-react";

// US13 (Eco Points + green label) and US14 (spend them on visibility). Used by businesses and factories.
const CATEGORIES = ["cafe", "restaurant", "hotel", "gym", "shop", "factory", "other"];

export default function EcoPoints() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [profile, setProfile] = useState(null);
  const [messages, setMessages] = useState({});
  const [info, setInfo] = useState(null);
  const [error, setError] = useState(null);

  const load = () => api.get("/business/eco-points/").then((r) => setData(r.data));
  useEffect(() => {
    load();
    api.get("/business/profile/").then((r) => setProfile(r.data));
  }, []);

  const buy = async (kind) => {
    setError(null);
    setInfo(null);
    try {
      await api.post("/business/visibility/", { kind, message: messages[kind] || "" });
      setInfo("Done! Your visibility is active.");
      load();
    } catch (err) { setError(apiError(err, "Could not buy this option.")); }
  };

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      const r = await api.put("/business/profile/", profile);
      setProfile(r.data);
      setInfo("Public listing saved.");
    } catch (err) { setError(apiError(err)); }
  };

  const locate = async () => {
    try { setProfile({ ...profile, ...(await currentPosition()) }); } catch (e) { setError(e.message); }
  };

  if (!data) return <div style={ui.container}><p>Loading…</p></div>;
  const { label } = data;

  return (
    <div style={ui.container}>
      <h2>Eco Points</h2>
      {error && <p style={ui.error}>{error}</p>}
      {info && <p style={ui.success}>{info}</p>}

      <div style={{ ...ui.row, alignItems: "stretch" }}>
        <div style={{ ...ui.card, flex: 1, textAlign: "center" }}>
          <div style={ui.muted}>Balance</div>
          <div style={styles.big}>{Number(data.balance)} <Sprout size={22} style={{ verticalAlign: "-3px" }} /></div>
          <div style={ui.muted}>{Number(label.earned)} earned in total</div>
        </div>
        <div style={{ ...ui.card, flex: 1, textAlign: "center" }}>
          <div style={ui.muted}>Green label</div>
          <div style={{ margin: "12px 0" }}><GreenLabel level={label.level} /></div>
          {label.next ? (
            <div style={ui.muted}>
              Next: <strong>{label.next.level}</strong> —{" "}
              {Number(label.next.missing_points) > 0 && `${Number(label.next.missing_points)} more points`}
              {Number(label.next.missing_points) > 0 && label.next.missing_activity > 0 && " and "}
              {label.next.missing_activity > 0 &&
                `${label.next.missing_activity} more ${user.role === "factory" ? "deliveries" : "pickups"} in 90 days`}
            </div>
          ) : <div style={ui.muted}>Highest level reached</div>}
          <div style={ui.muted}>{label.activity_90_days} {user.role === "factory" ? "deliveries" : "pickups"} in the last 90 days</div>
        </div>
      </div>

      {user.role === "business" && (
        <>
          <h3>Visibility</h3>
          <p style={ui.muted}>Turn your Eco Points into visibility. Spending points never lowers your green label.</p>
          {data.visibility_options.map((o) => (
            <div key={o.kind} style={ui.card}>
              <div style={styles.head}>
                <strong>{o.name}</strong>
                <span>{o.cost} <Sprout size={22} style={{ verticalAlign: "-3px" }} />{o.days ? ` · ${o.days} days` : ""}</span>
              </div>
              {o.kind !== "featured" && (
                <input style={{ ...ui.input, width: "95%", marginTop: 8 }} maxLength={200}
                  placeholder={o.kind === "banner" ? "Banner text" : "Message sent to citizens"}
                  value={messages[o.kind] || ""} onChange={(e) => setMessages({ ...messages, [o.kind]: e.target.value })} />
              )}
              <button style={{ ...ui.smallButton, marginTop: 8 }} disabled={Number(data.balance) < o.cost} onClick={() => buy(o.kind)}>
                {Number(data.balance) < o.cost ? "Not enough points" : "Buy"}
              </button>
            </div>
          ))}
          {data.purchases.length > 0 && (
            <table style={ui.table}>
              <thead><tr><th style={ui.th}>Option</th><th style={ui.th}>Until</th><th style={ui.th}>Cost</th><th style={ui.th}></th></tr></thead>
              <tbody>
                {data.purchases.map((p) => (
                  <tr key={p.id}>
                    <td style={ui.td}>{p.kind_name}<div style={ui.muted}>{p.message}</div></td>
                    <td style={ui.td}>{new Date(p.ends_at).toLocaleDateString()}</td>
                    <td style={ui.td}>{p.cost}</td>
                    <td style={ui.td}><Badge status={p.is_active ? "active" : "used"} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}

      {profile && (
        <>
          <h3>Public listing</h3>
          <p style={ui.muted}>Shown to citizens on the map and in the directory, with your green label.</p>
          <form onSubmit={saveProfile} style={ui.form}>
            <div style={ui.row}>
              <input style={ui.input} placeholder="Public name" required value={profile.display_name}
                onChange={(e) => setProfile({ ...profile, display_name: e.target.value })} />
              <select style={ui.input} value={profile.category} onChange={(e) => setProfile({ ...profile, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <button type="button" style={ui.smallButton} onClick={locate}>
                <MapPin size={18} style={{ verticalAlign: "-3px" }} /> {profile.latitude || profile.lat ? "Location set" : "Use my location"}
              </button>
            </div>
            <input style={ui.input} placeholder="Address" value={profile.address}
              onChange={(e) => setProfile({ ...profile, address: e.target.value })} />
            <button type="submit" style={ui.button}>Save listing</button>
          </form>
        </>
      )}

      <h3>History</h3>
      {data.transactions.length === 0 ? <p>No Eco Points yet.</p> : (
        <table style={ui.table}>
          <thead><tr><th style={ui.th}>Date</th><th style={ui.th}>Description</th><th style={ui.th}>Points</th></tr></thead>
          <tbody>
            {data.transactions.map((t) => (
              <tr key={t.id}>
                <td style={ui.td}>{new Date(t.created_at).toLocaleString()}</td>
                <td style={ui.td}>{t.description}</td>
                <td style={{ ...ui.td, color: Number(t.amount) >= 0 ? "var(--glass)" : "var(--danger)" }}>
                  {Number(t.amount) >= 0 ? "+" : ""}{Number(t.amount)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const styles = {
  big: { fontSize: "2.4rem", fontWeight: "bold", color: "var(--glass)", margin: "8px 0" },
  head: { display: "flex", justifyContent: "space-between", alignItems: "center" },
};
