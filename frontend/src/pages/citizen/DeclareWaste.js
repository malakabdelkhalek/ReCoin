import { useEffect, useRef, useState } from "react";
import { Minus, Plus } from "lucide-react";
import api from "../../api/axios";
import BinPicker from "../../bins/BinPicker";
import { sortMaterials } from "../../bins/categories";
import { materialName, unitName } from "../../bins/names";
import { scene } from "../../landing/street";
import { fill, useLanguage } from "../../i18n/LanguageContext";
import { apiError } from "../../utils/errors";
import ui, { Badge } from "../../styles/ui";

export default function DeclareWaste() {
  const { t, box } = useLanguage();
  const d = t.declare;
  const [materials, setMaterials] = useState([]);
  const [material, setMaterial] = useState(null);
  const [quantity, setQuantity] = useState("1");
  const [photo, setPhoto] = useState(null);
  const [declarations, setDeclarations] = useState([]);
  const [sent, setSent] = useState(null); // the last declaration, for the success message
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const bins = useRef(null);
  const form = useRef(null);

  useEffect(() => {
    api.get("/waste/materials/").then((r) => setMaterials(sortMaterials(r.data))).catch((err) => setError(apiError(err, d.failed)));
    api.get("/waste/declarations/").then((r) => setDeclarations(r.data)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const choose = (m) => {
    setSent(null);
    setError(null);
    if (material?.id === m.id) { bins.current?.toss(); return; }
    setMaterial(m);
    setQuantity("1");
    setPhoto(null);
  };

  // On a phone the form can be below the screen
  useEffect(() => {
    if (material) form.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  }, [material]);

  const add = (step) => {
    setQuantity(String(Math.max(1, Math.floor(Number(quantity) || 0) + step)));
    if (step > 0) bins.current?.toss();
  };

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    setBusy(true);
    const data = new FormData(); // because there may be a file
    data.append("material", material.id);
    data.append("quantity", quantity);
    if (photo) data.append("photo", photo);
    try {
      const { data: created } = await api.post("/waste/declarations/", data, { headers: { "Content-Type": "multipart/form-data" } });
      setDeclarations([created, ...declarations]);
      setSent(created);
      setMaterial(null); // the lid closes
    } catch (err) {
      setError(apiError(err, d.failed));
    } finally {
      setBusy(false);
    }
  };

  const coins = (Number(quantity) || 0) * Number(material?.coins_per_unit || 0);
  return (
    <div className="declare" {...box}>
      {/* The bins stand on the pavement of the street, and the form opens in front of them */}
      <section className="declare-street" style={{ backgroundImage: `url("${scene("yard")}")` }}>
        <div>
          <h2>{d.title}</h2>
          <p>{d.help}</p>
          {materials.length > 0 && <BinPicker ref={bins} materials={materials} value={material?.id ?? null} onChange={choose} fed={sent?.material} />}

          <div className="declare-form" aria-live="polite">
            {sent && <p style={{ ...ui.success, textAlign: "center" }}>{fill(d.sent, { what: materialName(sent.material_name, t) })}</p>}
            {error && <p style={ui.error}>{error}</p>}
            {material && (
              <form ref={form} onSubmit={submit} style={{ ...ui.form, marginBottom: 0, border: 0, borderRadius: 18 }}>
                <div className="declare-amount">
                  <label htmlFor="quantity">{fill(d.howMuch, { what: materialName(material.name, t) })}</label>
                  <span className="stepper" dir="ltr">
                    <button type="button" aria-label={d.less} disabled={Number(quantity) <= 1} onClick={() => add(-1)}><Minus size={18} /></button>
                    <input id="quantity" name="quantity" type="number" inputMode="decimal" min="0.01" step="0.01" required
                      value={quantity} onChange={(e) => setQuantity(e.target.value)} />
                    <button type="button" aria-label={d.more} onClick={() => add(1)}><Plus size={18} /></button>
                  </span>
                  <span>{unitName(material.unit, t)}</span>
                  <span className="declare-coins">{coins.toLocaleString("en", { maximumFractionDigits: 2 })} {t.hero.coins}</span>
                </div>
                <label style={{ display: "flex", flexDirection: "column", ...ui.muted }}>
                  {d.photo}
                  <input key={material.id} type="file" accept="image/*" onChange={(e) => setPhoto(e.target.files[0])} style={{ marginTop: 4 }} />
                </label>
                <button type="submit" style={ui.button} disabled={busy}>{d.submit}</button>
                <p style={{ ...ui.muted, margin: 0 }}>{d.note}</p>
              </form>
            )}
          </div>
        </div>
      </section>

      <div className="declare-mine">
      <h3>{d.mine}</h3>
      {declarations.length === 0 ? <p>{d.none}</p> : (
        <table className="declare-list">
          <thead>
            <tr>{d.columns.map((c) => <th key={c} style={{ ...ui.th, textAlign: "start" }}>{c}</th>)}</tr>
          </thead>
          <tbody>
            {declarations.map((x) => (
              <tr key={x.id}>
                <td style={ui.td}>{materialName(x.material_name, t)}</td>
                <td style={ui.td}>{Number(x.quantity)}</td>
                <td style={ui.td}><Badge status={x.status} label={d.status[x.status]} /></td>
                <td style={ui.td}>{new Date(x.created_at).toLocaleDateString("en-GB")}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      </div>
    </div>
  );
}
