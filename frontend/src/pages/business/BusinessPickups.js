import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import api from "../../api/axios";
import ui, { Badge, WEEKDAYS, currentPosition } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { localDate, showDate } from "../../utils/dates";
import { MapPin } from "lucide-react";

// US11 (regular pickups) + US12 (bulky items)
const EMPTY_SCHEDULE = { materials: [], weekday: 0, time_slot: "Morning", address: "", note: "", latitude: null, longitude: null };
const EMPTY_BULKY = { date: "", time_slot: "Morning", address: "", description: "", item_count: "" };

export default function BusinessPickups() {
  const tr = useTr();
  const [materials, setMaterials] = useState([]);
  const [schedules, setSchedules] = useState([]);
  const [pickups, setPickups] = useState([]);
  const [schedule, setSchedule] = useState(EMPTY_SCHEDULE);
  const [bulky, setBulky] = useState(EMPTY_BULKY);
  const [photo, setPhoto] = useState(null);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    api.get("/business/schedules/").then((r) => setSchedules(r.data));
    api.get("/business/pickups/").then((r) => setPickups(r.data));
  };
  useEffect(() => {
    api.get("/waste/materials/").then((r) => setMaterials(r.data));
    load();
  }, []);

  const done = (text) => { setMessage(text); setError(null); load(); };
  const fail = (err, text) => { setError(apiError(err, text)); setMessage(null); };

  const toggleMaterial = (id) => setSchedule((s) => ({
    ...s, materials: s.materials.includes(id) ? s.materials.filter((m) => m !== id) : [...s.materials, id],
  }));

  const useLocation = async () => {
    try { setSchedule({ ...schedule, ...(await currentPosition()) }); } catch (e) { setError(tr(e.message)); }
  };

  const addSchedule = async (e) => {
    e.preventDefault();
    try {
      await api.post("/business/schedules/", { ...schedule, weekday: Number(schedule.weekday) });
      setSchedule(EMPTY_SCHEDULE);
      done(tr("Regular pickup saved. The pickups of the coming week are created automatically."));
    } catch (err) { fail(err, tr("Could not save the schedule.")); }
  };

  const toggleSchedule = async (s) => {
    try {
      await api.patch(`/business/schedules/${s.id}/`, { is_active: !s.is_active });
      done(s.is_active ? tr("Schedule stopped; its open pickups were cancelled.") : tr("Schedule restarted."));
    } catch (err) { fail(err); }
  };

  const requestBulky = async (e) => {
    e.preventDefault();
    const data = new FormData();
    Object.entries(bulky).forEach(([k, v]) => v !== "" && data.append(k, v));
    if (photo) data.append("photo", photo);
    try {
      await api.post("/business/pickups/bulky/", data);
      setBulky(EMPTY_BULKY);
      setPhoto(null);
      done(tr("Bulky pickup requested. You'll be notified when a collector accepts it."));
    } catch (err) { fail(err, tr("Could not request the bulky pickup.")); }
  };

  const cancel = async (id) => {
    try { await api.post(`/business/pickups/${id}/cancel/`); done(tr("Pickup cancelled.")); } catch (err) { fail(err); }
  };

  const setB = (e) => setBulky({ ...bulky, [e.target.name]: e.target.value });

  return (
    <div style={ui.container}>
      <h2>{tr("Pickups")}</h2>
      {error && <p style={ui.error}>{error}</p>}
      {message && <p style={ui.success}>{message}</p>}

      <h3>{tr("Regular pickups")}</h3>
      <p style={ui.muted}>{tr("Example: oil and bottles every Monday morning. Each pickup earns you Eco Points.")}</p>
      <form onSubmit={addSchedule} style={ui.form}>
        <div style={ui.row}>
          {materials.map((m) => (
            <label key={m.id}>
              <input type="checkbox" checked={schedule.materials.includes(m.id)} onChange={() => toggleMaterial(m.id)} /> {tr.material(m.name)}
            </label>
          ))}
        </div>
        <div style={ui.row}>
          <select style={ui.input} value={schedule.weekday} onChange={(e) => setSchedule({ ...schedule, weekday: e.target.value })}>
            {WEEKDAYS.map((d, i) => <option key={d} value={i}>{tr("Every {day}", { day: tr(d) })}</option>)}
          </select>
          <select style={ui.input} value={schedule.time_slot} onChange={(e) => setSchedule({ ...schedule, time_slot: e.target.value })}>
            <option value="Morning">{tr("Morning")}</option><option value="Afternoon">{tr("Afternoon")}</option><option value="Evening">{tr("Evening")}</option>
          </select>
          <button type="button" style={ui.smallButton} onClick={useLocation}>
            <MapPin size={18} style={{ verticalAlign: "-3px" }} /> {schedule.latitude ? tr("Location saved") : tr("Use my location")}
          </button>
        </div>
        <input style={ui.input} placeholder={tr("Address")} required value={schedule.address}
          onChange={(e) => setSchedule({ ...schedule, address: e.target.value })} />
        <input style={ui.input} placeholder={tr("Note for the collector (optional)")} value={schedule.note}
          onChange={(e) => setSchedule({ ...schedule, note: e.target.value })} />
        <button type="submit" style={ui.button}>{tr("Save regular pickup")}</button>
      </form>

      {schedules.map((s) => (
        <div key={s.id} style={ui.card}>
          <div style={styles.head}>
            <strong>{tr("Every {day}", { day: tr(s.weekday_name) })} · {tr(s.time_slot)}</strong>
            <Badge status={s.is_active ? "active" : "cancelled"} />
          </div>
          <div>{s.material_names.map(tr.material).join(", ")}</div>
          <div style={ui.muted}>{s.address}</div>
          <button style={{ ...(s.is_active ? ui.ghostButton : ui.smallButton), marginTop: 8 }} onClick={() => toggleSchedule(s)}>
            {s.is_active ? tr("Stop") : tr("Restart")}
          </button>
        </div>
      ))}

      <h3>{tr("Bulky items")}</h3>
      <p style={ui.muted}>{tr("Broken machines, old furniture… a collector comes to remove them.")}</p>
      <form onSubmit={requestBulky} style={ui.form}>
        <textarea name="description" style={ui.input} rows={2} required placeholder={tr("What should be removed? (e.g. old espresso machine, 4 chairs)")}
          value={bulky.description} onChange={setB} />
        <div style={ui.row}>
          <input name="date" type="date" min={localDate()} style={ui.input} required value={bulky.date} onChange={setB} />
          <select name="time_slot" style={ui.input} value={bulky.time_slot} onChange={setB}>
            <option value="Morning">{tr("Morning")}</option><option value="Afternoon">{tr("Afternoon")}</option><option value="Evening">{tr("Evening")}</option>
          </select>
          <input name="item_count" type="number" min="1" style={ui.input} placeholder={tr("Number of items")} value={bulky.item_count} onChange={setB} />
        </div>
        <input name="address" style={ui.input} required placeholder={tr("Address")} value={bulky.address} onChange={setB} />
        <label style={ui.muted}>{tr("Photo (optional)")} <input type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0])} /></label>
        <button type="submit" style={ui.button}>{tr("Request bulky pickup")}</button>
      </form>

      <h3>{tr("My pickups")}</h3>
      {pickups.length === 0 ? <p>{tr("No pickups yet.")}</p> : (
        <table style={ui.table}>
          <thead>
            <tr><th style={ui.th}>{tr("Date")}</th><th style={ui.th}>{tr("Type")}</th><th style={ui.th}>{tr("Collector")}</th>
              <th style={ui.th}>{tr("Eco Points")}</th><th style={ui.th}>{tr("Status")}</th><th style={ui.th}></th></tr>
          </thead>
          <tbody>
            {pickups.map((p) => (
              <tr key={p.id}>
                <td style={ui.td}>{showDate(p.date)}<div style={ui.muted}>{tr(p.time_slot)}</div></td>
                <td style={ui.td}><Badge status={p.kind} /><div style={ui.muted}>{tr.server(p.description)}</div></td>
                <td style={ui.td}>{p.collector_name || "—"}</td>
                <td style={ui.td}>{Number(p.eco_points) > 0 ? <bdi dir="ltr">+{Number(p.eco_points)}</bdi> : "—"}</td>
                <td style={ui.td}><Badge status={p.status} /></td>
                <td style={ui.td}>
                  {["pending", "accepted"].includes(p.status) &&
                    <button style={ui.ghostButton} onClick={() => cancel(p.id)}>{tr("Cancel")}</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

const styles = { head: { display: "flex", justifyContent: "space-between", alignItems: "center" } };
