import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";
import L from "leaflet";
import { Info, LocateFixed } from "lucide-react";
import api from "../../api/axios";
import { showNumber } from "../../charts/format";
import "../../charts/charts.css";
import { useLanguage, useTr } from "../../i18n/LanguageContext";
import ui, { currentPosition } from "../../styles/ui";
import { showDate } from "../../utils/dates";
import { apiError } from "../../utils/errors";

const pin = (text, start) => L.divIcon({ className: "", html: `<div class="pin${start ? " start" : ""}">${text}</div>`, iconSize: [30, 30], iconAnchor: [15, 15] });

// US19: the accepted pickups of one day, in the order that takes the least time.
export default function CollectorRoute() {
  const tr = useTr();
  const { code } = useLanguage();
  const [data, setData] = useState(null);
  const [date, setDate] = useState(null);
  const [start, setStart] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => api.get("/analytics/route/", { params: { ...(date && { date }), ...start } })
    .then((r) => setData(r.data)).catch((err) => setError(apiError(err))), [date, start]);
  useEffect(() => { load(); }, [load]);

  const locate = async () => {
    setError(null);
    try { setStart(await currentPosition()); } catch (err) { setError(tr(err.message)); }
  };

  if (!data) return <div style={ui.container}><p style={error ? ui.error : undefined}>{error || tr("Loading…")}</p></div>;
  const { route } = data;
  const n = (v) => showNumber(v, code, 1);
  const time = (min) => (min < 60 ? tr("{n} min", { n: min }) : tr("{h} h {n} min", { h: Math.floor(min / 60), n: min % 60 }));
  const saved = route ? route.list_km - route.total_km : 0;

  const Stop = ({ s, number }) => (
    <li>
      {number && <span className="pin">{number}</span>}
      <div>
        <strong>{s.name}</strong>{s.phone && tr(", phone {phone}", { phone: s.phone })}
        <div>{s.address}{s.time_slot && ` · ${tr(s.time_slot)}`}</div>
        {number && s.km > 0 && <div style={ui.muted}>{tr("{km} km, about {time} from the previous stop", { km: n(s.km), time: time(s.minutes) })}</div>}
      </div>
      <Link style={{ alignSelf: "center" }} to={s.kind === "citizen" ? `/collector/validate?pickup=${s.id}` : "/collector/business-pickups"}>{tr("Open")}</Link>
    </li>
  );

  return (
    <div style={ui.container}>
      <h2>{tr("My route")}</h2>
      {error && <p style={ui.error}>{error}</p>}
      {data.days.length === 0 ? (
        <p>{tr("You have no accepted pickups.")} <Link to="/collector/pickups">{tr("See the open requests")}</Link></p>
      ) : (
        <>
          <div className="filters">
            <label>{tr("Day")}
              <select value={data.date} onChange={(e) => setDate(e.target.value)}>
                {data.days.map((d) => <option key={d.date} value={d.date}>{showDate(d.date)} ({d.pickups})</option>)}
              </select>
            </label>
            <button type="button" style={ui.button} onClick={locate}><LocateFixed size={18} style={{ verticalAlign: "-4px" }} /> {tr("Start from my position")}</button>
          </div>
          {route && (
            <>
              <dl className="figures">
                <div><dt>{tr("Distance")}</dt><dd>{n(route.total_km)} <small>{tr("km")}</small></dd></div>
                <div><dt>{tr("Driving time")}</dt><dd>{time(route.total_minutes)}</dd></div>
                <div><dt>{tr("Stops")}</dt><dd>{route.stops.length}</dd></div>
              </dl>
              {saved >= 0.1 && <p>{tr("{km} km less than in the order you accepted them.", { km: n(saved) })}</p>}
              {!route.roads && <p className="note"><Info size={19} />{tr("The road service did not answer: distances and times are estimated from straight lines.")}</p>}
              <MapContainer key={String(route.line[0]) + data.date /* a new route is framed again */} bounds={L.latLngBounds(route.line).pad(0.15)} style={{ height: 400, width: "100%", borderRadius: 14 }}>
                <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · <a href="https://project-osrm.org/">OSRM</a>' />
                <Polyline positions={route.line} pathOptions={{ color: "var(--pet)", weight: 4, opacity: 0.8, dashArray: route.roads ? null : "8 8" }} />
                {start && <Marker position={[start.latitude, start.longitude]} icon={pin("", true)} title={tr("Start")} />}
                {route.stops.map((s, i) => (
                  <Marker key={s.kind + s.id} position={[s.latitude, s.longitude]} icon={pin(i + 1)}><Popup><strong>{s.name}</strong><br />{s.address}</Popup></Marker>
                ))}
              </MapContainer>
              <ol className="stops">{route.stops.map((s, i) => <Stop key={s.kind + s.id} s={s} number={i + 1} />)}</ol>
            </>
          )}
          {data.not_located.length > 0 && (
            <>
              <h3>{tr("Not on the map")}</h3>
              <p style={ui.muted}>{tr("These pickups have no position, so they are not in the route. Call to agree on the way.")}</p>
              <ul className="stops">{data.not_located.map((s) => <Stop key={s.kind + s.id} s={s} />)}</ul>
            </>
          )}
        </>
      )}
    </div>
  );
}
