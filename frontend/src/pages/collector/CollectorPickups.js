import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { showDate } from "../../utils/dates";
import { Link } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({ iconRetinaUrl: markerIcon2x, iconUrl: markerIcon, shadowUrl: markerShadow });

const TUNIS_CENTER = [36.8065, 10.1815];

export default function CollectorPickups() {
  const tr = useTr();
  const [requests, setRequests] = useState([]);
  const [error, setError] = useState(null);

  const load = () =>
    api.get("/pickups/requests/").then((r) => setRequests(r.data))
      .catch(() => setError("Could not load pickup requests."));
  useEffect(() => { load(); }, []);

  const act = async (id, action) => {
    setError(null);
    try {
      await api.post(`/pickups/requests/${id}/${action}/`);
      load();
    } catch (err) {
      setError(apiError(err));
      load();
    }
  };

  const open = requests.filter((r) => r.status === "pending");
  const mine = requests.filter((r) => r.status === "accepted");
  const done = requests.filter((r) => r.status === "completed");
  const onMap = [...open, ...mine].filter((r) => r.lat !== null);

  const Card = ({ r, children }) => (
    <div style={ui.card}>
      <div style={styles.head}>
        <strong>#{r.id} — {r.citizen_name}</strong>
        <Badge status={r.status} />
      </div>
      <div>{showDate(r.preferred_date)} · {tr(r.time_slot)}</div>
      <div>{r.address}{r.citizen_phone && tr(", phone {phone}", { phone: r.citizen_phone })}</div>
      <div style={ui.muted}>{r.declaration_details.map((d) => `${tr.material(d.material_name)} × ${Number(d.quantity)}`).join(", ")}</div>
      {r.note && <div style={ui.muted}>“{r.note}”</div>}
      <div style={{ ...ui.row, marginTop: 8 }}>{children}</div>
    </div>
  );

  return (
    <div style={ui.container}>
      <h2>{tr("Pickup requests")}</h2>
      {error && <p style={ui.error}>{tr(error)}</p>}

      {onMap.length > 0 && (
        <MapContainer center={TUNIS_CENTER} zoom={12} style={styles.map}>
          <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' />
          {onMap.map((r) => (
            <Marker key={r.id} position={[r.lat, r.lng]}>
              <Popup><strong>#{r.id} {r.citizen_name}</strong><br />{r.address}<br />{tr(r.status)}</Popup>
            </Marker>
          ))}
        </MapContainer>
      )}

      <h3>{tr("My accepted pickups")} ({mine.length})</h3>
      {mine.length === 0 ? <p style={ui.muted}>{tr("None yet — accept a request below.")}</p> : mine.map((r) => (
        <Card key={r.id} r={r}>
          <Link to={`/collector/validate?pickup=${r.id}`} style={{ ...ui.smallButton, textDecoration: "none" }}>
            {tr("Scan QR & validate")}
          </Link>
          <button style={ui.ghostButton} onClick={() => act(r.id, "cancel")}>{tr("Release")}</button>
        </Card>
      ))}

      <h3>{tr("Open requests")} ({open.length})</h3>
      {open.length === 0 ? <p style={ui.muted}>{tr("No open requests.")}</p> : open.map((r) => (
        <Card key={r.id} r={r}>
          <button style={ui.smallButton} onClick={() => act(r.id, "accept")}>{tr("Accept")}</button>
        </Card>
      ))}

      {done.length > 0 && (
        <>
          <h3>{tr("Completed")}</h3>
          {done.map((r) => <Card key={r.id} r={r} />)}
        </>
      )}
    </div>
  );
}

const styles = {
  head: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
  map: { height: 300, width: "100%", borderRadius: 8, marginBottom: 16 },
};
