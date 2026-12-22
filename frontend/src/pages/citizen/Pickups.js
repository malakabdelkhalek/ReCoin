import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";
import { localDate, showDate } from "../../utils/dates";
import { MapPin } from "lucide-react";

const tomorrow = () => localDate(1);

export default function Pickups() {
  const tr = useTr();
  const [declarations, setDeclarations] = useState([]);
  const [requests, setRequests] = useState([]);
  const [selected, setSelected] = useState([]);
  const [form, setForm] = useState({ address: "", preferred_date: tomorrow(), time_slot: "Morning", note: "" });
  const [coords, setCoords] = useState(null);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    api.get("/waste/declarations/").then((r) => setDeclarations(r.data));
    api.get("/pickups/requests/").then((r) => setRequests(r.data));
  };
  useEffect(load, []);

  // Pending declarations that are not already in an open request
  const busy = new Set(
    requests.filter((r) => ["pending", "accepted"].includes(r.status))
      .flatMap((r) => r.declaration_details.map((d) => d.id))
  );
  const available = declarations.filter((d) => d.status === "pending" && !busy.has(d.id));

  const toggle = (id) =>
    setSelected(selected.includes(id) ? selected.filter((x) => x !== id) : [...selected, id]);

  const useMyLocation = () => {
    navigator.geolocation?.getCurrentPosition(
      (p) => setCoords({ latitude: p.coords.latitude, longitude: p.coords.longitude }),
      () => setError(tr("Location not available — the address is enough."))
    );
  };

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await api.post("/pickups/requests/", { ...form, ...coords, declarations: selected });
      setSelected([]);
      setForm({ ...form, note: "" });
      setMessage(tr("Pickup requested! You'll be notified when a collector accepts it."));
      load();
    } catch (err) {
      setError(apiError(err, tr("Could not create the request.")));
    }
  };

  const cancel = async (id) => {
    try {
      await api.post(`/pickups/requests/${id}/cancel/`);
      load();
    } catch (err) {
      setError(apiError(err));
    }
  };

  return (
    <div style={ui.container}>
      <h2>{tr("Request a home pickup")}</h2>
      {available.length === 0 ? (
        <p style={ui.muted}>
          {tr("You have no pending declarations to collect. Declare your waste first, or bring it to a drop-off point.")}
        </p>
      ) : (
        <form onSubmit={submit} style={ui.form}>
          <div>
            <strong>{tr("What should be collected?")}</strong>
            {available.map((d) => (
              <label key={d.id} style={styles.check}>
                <input type="checkbox" checked={selected.includes(d.id)} onChange={() => toggle(d.id)} />
                {tr.material(d.material_name)} × {Number(d.quantity)} <span style={ui.muted}>({showDate(d.created_at)})</span>
              </label>
            ))}
          </div>
          <input style={ui.input} placeholder={tr("Address")} required value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })} />
          <div style={ui.row}>
            <input style={ui.input} type="date" required min={tomorrow()} value={form.preferred_date}
              onChange={(e) => setForm({ ...form, preferred_date: e.target.value })} />
            <select style={ui.input} value={form.time_slot}
              onChange={(e) => setForm({ ...form, time_slot: e.target.value })}>
              <option value="Morning">{tr("Morning")}</option><option value="Afternoon">{tr("Afternoon")}</option><option value="Evening">{tr("Evening")}</option>
            </select>
            <button type="button" onClick={useMyLocation} style={ui.smallButton}>
              <MapPin size={18} style={{ verticalAlign: "-3px" }} /> {coords ? tr("Location added") : tr("Use my location")}
            </button>
          </div>
          <input style={ui.input} placeholder={tr("Note for the collector (optional)")} value={form.note}
            onChange={(e) => setForm({ ...form, note: e.target.value })} />
          {error && <p style={ui.error}>{error}</p>}
          <button type="submit" style={ui.button} disabled={selected.length === 0}>{tr("Request pickup")}</button>
        </form>
      )}
      {message && <p style={ui.success}>{message}</p>}
      {error && available.length === 0 && <p style={ui.error}>{error}</p>}

      <h3>{tr("My pickup requests")}</h3>
      {requests.length === 0 ? <p>{tr("No requests yet.")}</p> : requests.map((r) => (
        <div key={r.id} style={ui.card}>
          <div style={styles.head}>
            <strong>#{r.id} — {showDate(r.preferred_date)} ({tr(r.time_slot)})</strong>
            <Badge status={r.status} />
          </div>
          <div>{r.declaration_details.map((d) => `${tr.material(d.material_name)} × ${Number(d.quantity)}`).join(", ")}</div>
          <div style={ui.muted}>{r.address}</div>
          {r.collector_name && <div>{tr("Collector")}: <strong>{r.collector_name}</strong></div>}
          {["pending", "accepted"].includes(r.status) && (
            <button onClick={() => cancel(r.id)} style={{ ...ui.ghostButton, marginTop: 8 }}>{tr("Cancel")}</button>
          )}
        </div>
      ))}
    </div>
  );
}

const styles = {
  check: { display: "flex", gap: 8, alignItems: "center", padding: "4px 0" },
  head: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 },
};
