import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import { MapContainer, TileLayer, Marker, Popup, CircleMarker } from "react-leaflet";
import L from "leaflet";
import api from "../../api/axios";
import ui, { GreenLabel } from "../../styles/ui";

// Fix Leaflet's default marker icon broken by webpack
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import { Star } from "lucide-react";

delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
});

// Tunis center coordinates
const TUNIS_CENTER = [36.8065, 10.1815];

export default function Map() {
  const tr = useTr();
  const [points, setPoints] = useState([]);
  const [businesses, setBusinesses] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.get("/locations/dropoff-points/")
      .then((r) => setPoints(r.data))
      .catch(() => setError("Could not load drop-off points."));
    // Sprint 3: partner businesses with their green label (featured ones are highlighted)
    api.get("/business/directory/").then((r) => setBusinesses(r.data)).catch(() => {});
  }, []);

  return (
    <div style={ui.container}>
      <h2>{tr("Drop-off Points")}</h2>
      {error && <p style={ui.error}>{tr(error)}</p>}
      <MapContainer center={TUNIS_CENTER} zoom={12} style={{ height: 500, width: "100%", borderRadius: 14 }}>
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        />
        {points.map((point) => (
          <Marker key={point.id} position={[point.latitude, point.longitude]}>
            <Popup>
              <strong>{point.name}</strong><br />
              {point.address}<br />
              <em>{point.accepted_materials.split(",").map((x) => tr.material(x.trim())).join(", ")}</em>
            </Popup>
          </Marker>
        ))}
        {businesses.filter((b) => b.lat !== null).map((b) => (
          <CircleMarker key={`b${b.id}`} center={[b.lat, b.lng]} radius={b.featured ? 12 : 8}
            pathOptions={{ color: b.featured ? "#c9a227" : "var(--ok)", fillOpacity: 0.7 }}>
            <Popup>
              <strong>{b.name}</strong>{b.featured && ` (${tr("featured")})`}<br />
              {tr(b.category)} · {b.address}<br />
              <GreenLabel level={b.label} />
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
      {businesses.length > 0 && (
        <>
          <h3>{tr("Partner businesses")}</h3>
          <p style={{ color: "var(--ink-soft)" }}>{tr("Green circles are businesses; gold ones are featured this week.")}</p>
          <ul>
            {businesses.map((b) => (
              <li key={b.id} style={{ marginBottom: 6 }}>
                {b.featured && <Star size={16} style={{ verticalAlign: "-3px" }} />}{" "}<strong>{b.name}</strong> ({tr(b.category)}) <GreenLabel level={b.label} />
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
