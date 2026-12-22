import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { showDate, showDateTime } from "../../utils/dates";
import api from "../../api/axios";
import { useAuth } from "../../context/AuthContext";
import ui, { Badge, GreenLabel, currentPosition } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { MapPin, Sprout } from "lucide-react";

// US13 (Eco Points + green label) and US14 (spend them on visibility). Used by businesses and factories.
const CATEGORIES = ["cafe", "restaurant", "hotel", "gym", "shop", "factory", "other"];

export default function EcoPoints() {
  const tr = useTr();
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
      setInfo(tr("Done! Your visibility is active."));
      load();
    } catch (err) { setError(apiError(err, tr("Could not buy this option."))); }
  };

  const saveProfile = async (e) => {
    e.preventDefault();
    try {
      const r = await api.put("/business/profile/", profile);
      setProfile(r.data);
      setInfo(tr("Public listing saved."));
    } catch (err) { setError(apiError(err)); }
  };

  const locate = async () => {
    try { setProfile({ ...profile, ...(await currentPosition()) }); } catch (e) { setError(tr(e.message)); }
  };

  if (!data) return <div style={ui.container}><p>{tr("Loading…")}</p></div>;
  const { label } = data;
  const factory = user.role === "factory";

  return (
    <div style={ui.container}>
      <h2>{tr("Eco Points")}</h2>
      {error && <p style={ui.error}>{error}</p>}
      {info && <p style={ui.success}>{info}</p>}

      <div style={{ ...ui.row, alignItems: "stretch" }}>
        <div style={{ ...ui.card, flex: 1, textAlign: "center" }}>
          <div style={ui.muted}>{tr("Balance")}</div>
          <div style={styles.big}>{Number(data.balance)} <Sprout size={22} style={{ verticalAlign: "-3px" }} /></div>
          <div style={ui.muted}>{tr("{n} earned in total", { n: Number(label.earned) })}</div>
        </div>
        <div style={{ ...ui.card, flex: 1, textAlign: "center" }}>
          <div style={ui.muted}>{tr("Green label")}</div>
          <div style={{ margin: "12px 0" }}><GreenLabel level={label.level} /></div>
          {label.next ? (
            <div style={ui.muted}>
              {tr("Next")}: <strong>{tr(label.next.level)}</strong> — {[
                Number(label.next.missing_points) > 0 && tr("{n} more points", { n: Number(label.next.missing_points) }),
                label.next.missing_activity > 0 && tr(factory ? "{n} more deliveries in 90 days" : "{n} more pickups in 90 days", { n: label.next.missing_activity }),
              ].filter(Boolean).join(" + ")}
            </div>
          ) : <div style={ui.muted}>{tr("Highest level reached")}</div>}
          <div style={ui.muted}>{tr(factory ? "{n} deliveries in the last 90 days" : "{n} pickups in the last 90 days", { n: label.activity_90_days })}</div>
        </div>
      </div>

      {user.role === "business" && (
        <>
          <h3>{tr("Visibility")}</h3>
          <p style={ui.muted}>{tr("Turn your Eco Points into visibility. Spending points never lowers your green label.")}</p>
          {data.visibility_options.map((o) => (
            <div key={o.kind} style={ui.card}>
              <div style={styles.head}>
                <strong>{tr(o.name)}</strong>
                <span>{o.cost} <Sprout size={22} style={{ verticalAlign: "-3px" }} />{o.days ? ` · ${tr("{n} days", { n: o.days })}` : ""}</span>
              </div>
              {o.kind !== "featured" && (
                <input style={{ ...ui.input, width: "95%", marginTop: 8 }} maxLength={200}
                  placeholder={o.kind === "banner" ? tr("Banner text") : tr("Message sent to citizens")}
                  value={messages[o.kind] || ""} onChange={(e) => setMessages({ ...messages, [o.kind]: e.target.value })} />
              )}
              <button style={{ ...ui.smallButton, marginTop: 8 }} disabled={Number(data.balance) < o.cost} onClick={() => buy(o.kind)}>
                {Number(data.balance) < o.cost ? tr("Not enough points") : tr("Buy")}
              </button>
            </div>
          ))}
          {data.purchases.length > 0 && (
            <table style={ui.table}>
              <thead><tr><th style={ui.th}>{tr("Option")}</th><th style={ui.th}>{tr("Until")}</th><th style={ui.th}>{tr("Cost")}</th><th style={ui.th}></th></tr></thead>
              <tbody>
                {data.purchases.map((p) => (
                  <tr key={p.id}>
                    <td style={ui.td}>{tr(p.kind_name)}<div style={ui.muted}>{p.message}</div></td>
                    <td style={ui.td}>{showDate(p.ends_at)}</td>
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
          <h3>{tr("Public listing")}</h3>
          <p style={ui.muted}>{tr("Shown to citizens on the map and in the directory, with your green label.")}</p>
          <form onSubmit={saveProfile} style={ui.form}>
            <div style={ui.row}>
              <input style={ui.input} placeholder={tr("Public name")} required value={profile.display_name}
                onChange={(e) => setProfile({ ...profile, display_name: e.target.value })} />
              <select style={ui.input} value={profile.category} onChange={(e) => setProfile({ ...profile, category: e.target.value })}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{tr(c)}</option>)}
              </select>
              <button type="button" style={ui.smallButton} onClick={locate}>
                <MapPin size={18} style={{ verticalAlign: "-3px" }} /> {profile.latitude || profile.lat ? tr("Location set") : tr("Use my location")}
              </button>
            </div>
            <input style={ui.input} placeholder={tr("Address")} value={profile.address}
              onChange={(e) => setProfile({ ...profile, address: e.target.value })} />
            <button type="submit" style={ui.button}>{tr("Save listing")}</button>
          </form>
        </>
      )}

      <h3>{tr("History")}</h3>
      {data.transactions.length === 0 ? <p>{tr("No Eco Points yet.")}</p> : (
        <table style={ui.table}>
          <thead><tr><th style={ui.th}>{tr("Date")}</th><th style={ui.th}>{tr("Description")}</th><th style={ui.th}>{tr("Points")}</th></tr></thead>
          <tbody>
            {data.transactions.map((t) => (
              <tr key={t.id}>
                <td style={ui.td}>{showDateTime(t.created_at)}</td>
                <td style={ui.td}>{tr.server(t.description)}</td>
                <td style={{ ...ui.td, color: Number(t.amount) >= 0 ? "var(--ok)" : "var(--danger)" }}>
                  <bdi dir="ltr">{Number(t.amount) >= 0 ? "+" : ""}{Number(t.amount)}</bdi>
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
  big: { fontSize: "2.4rem", fontWeight: "bold", color: "var(--ok)", margin: "8px 0" },
  head: { display: "flex", justifyContent: "space-between", alignItems: "center" },
};
