import { useEffect, useState } from "react";
import { useTr } from "../../i18n/LanguageContext";
import api from "../../api/axios";
import ui, { Badge } from "../../styles/ui";
import { apiError } from "../../utils/errors";

// US16: publish material needs and order available lots (textile fibres too).
const EMPTY_NEED = { material: "", quantity_per_month: "", region: "", note: "" };

export default function FactoryLots() {
  const tr = useTr();
  const [materials, setMaterials] = useState([]);
  const [needs, setNeeds] = useState([]);
  const [lots, setLots] = useState([]);
  const [filter, setFilter] = useState({ material: "", region: "" });
  const [need, setNeed] = useState(EMPTY_NEED);
  const [message, setMessage] = useState(null);
  const [error, setError] = useState(null);

  const amount = (x) => `${Number(x.quantity ?? x.quantity_per_month)} ${tr.unit(x.unit)} ${tr.material(x.material_name)}`;
  const loadLots = (f = filter) => {
    const params = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
    api.get(`/lots/?${params}`).then((r) => setLots(r.data));
  };
  const loadNeeds = () => api.get("/lots/needs/").then((r) => setNeeds(r.data));
  useEffect(() => {
    api.get("/waste/materials/").then((r) => setMaterials(r.data));
    loadNeeds();
    loadLots();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const publish = async (e) => {
    e.preventDefault();
    setError(null);
    try {
      await api.post("/lots/needs/", need);
      setNeed(EMPTY_NEED);
      setMessage(tr("Need published. You'll be notified when a matching lot is created."));
      loadNeeds();
    } catch (err) { setError(apiError(err, tr("Could not publish the need."))); }
  };

  const toggleNeed = async (n) => {
    setError(null);
    try {
      await api.patch(`/lots/needs/${n.id}/`, { is_active: !n.is_active });
      loadNeeds();
    } catch (err) { setError(apiError(err)); }
  };

  const order = async (lot) => {
    setError(null);
    setMessage(null);
    try {
      await api.post("/lots/orders/", { lot_id: lot.id });
      setMessage(tr("Lot {code} ordered ({price} TND). Follow it in Orders.", { code: lot.code, price: lot.total_price }));
      loadLots();
    } catch (err) { setError(apiError(err, tr("Could not order this lot."))); loadLots(); }
  };

  const setN = (e) => setNeed({ ...need, [e.target.name]: e.target.value });

  return (
    <div style={ui.container}>
      <h2>{tr("Material lots")}</h2>
      {error && <p style={ui.error}>{error}</p>}
      {message && <p style={ui.success}>{message}</p>}

      <h3>{tr("Available lots")}</h3>
      <div style={ui.row}>
        <select style={ui.input} value={filter.material} onChange={(e) => { const f = { ...filter, material: e.target.value }; setFilter(f); loadLots(f); }}>
          <option value="">{tr("All materials")}</option>
          {materials.map((m) => <option key={m.id} value={m.id}>{tr.material(m.name)}</option>)}
        </select>
        <input style={ui.input} placeholder={tr("Region")} value={filter.region}
          onChange={(e) => setFilter({ ...filter, region: e.target.value })} onBlur={() => loadLots()} />
        <button style={ui.smallButton} onClick={() => loadLots()}>{tr("Search")}</button>
      </div>
      {lots.length === 0 ? <p style={ui.muted}>{tr("No lots available right now.")}</p> : lots.map((l) => (
        <div key={l.id} style={ui.card}>
          <div style={styles.head}>
            <strong><code>{l.code}</code> — {amount(l)}</strong>
            <Badge status={l.status} />
          </div>
          <div>{l.region} · {tr("traced sources: {n}", { n: l.entries_count })} · {tr("Collector")}: {l.collector_name}</div>
          <div>{l.price_per_unit} TND / {tr.one(l.unit)} → <strong>{l.total_price} TND</strong></div>
          <button style={{ ...ui.smallButton, marginTop: 8 }} onClick={() => order(l)}>{tr("Order this lot")}</button>
        </div>
      ))}

      <h3>{tr("My needs")}</h3>
      <form onSubmit={publish} style={ui.form}>
        <div style={ui.row}>
          <select name="material" style={ui.input} required value={need.material} onChange={setN}>
            <option value="">{tr("Material…")}</option>
            {materials.map((m) => <option key={m.id} value={m.id}>{tr.material(m.name)} ({tr.unit(m.unit)})</option>)}
          </select>
          <input name="quantity_per_month" type="number" min="1" style={ui.input} required placeholder={tr("Quantity per month")}
            value={need.quantity_per_month} onChange={setN} />
          <input name="region" style={ui.input} required placeholder={tr("Region (e.g. Sfax)")} value={need.region} onChange={setN} />
        </div>
        <input name="note" style={ui.input} placeholder={tr("Note (e.g. PET for textile fibre)")} value={need.note} onChange={setN} />
        <button type="submit" style={ui.button}>{tr("Publish need")}</button>
      </form>
      {needs.map((n) => (
        <div key={n.id} style={ui.card}>
          <div style={styles.head}>
            <span>{tr("{what} per month in {region}", { what: amount(n), region: n.region })}</span>
            <button style={n.is_active ? ui.ghostButton : ui.smallButton} onClick={() => toggleNeed(n)}>
              {n.is_active ? tr("Pause") : tr("Activate")}
            </button>
          </div>
          {n.note && <div style={ui.muted}>{n.note}</div>}
        </div>
      ))}
    </div>
  );
}

const styles = { head: { display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 } };
