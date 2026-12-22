import { useEffect, useState } from "react";
import { Minus, Plus } from "lucide-react";
import api from "../api/axios";
import CoinIcon from "../components/CoinIcon";

const STEP = { kg: 1, litre: 1, unit: 5 };
const plural = (unit, n) => (unit === "kg" || n === 1 ? unit : `${unit}s`);

// Uses the real Coin rates set by the admin. Hidden if the server can't be reached.
export default function Calculator() {
  const [materials, setMaterials] = useState([]);
  const [amounts, setAmounts] = useState({});

  useEffect(() => {
    api.get("/waste/materials/").then((r) => {
      setMaterials(r.data);
      if (r.data[0]) setAmounts({ [r.data[0].id]: 10 });
    }).catch(() => {});
  }, []);

  if (materials.length === 0) return null;
  const change = (m, by) =>
    setAmounts((a) => ({ ...a, [m.id]: Math.min(999, Math.max(0, (a[m.id] || 0) + by)) }));
  const total = materials.reduce((s, m) => s + (amounts[m.id] || 0) * Number(m.coins_per_unit), 0);

  return (
    <section className="calc">
      <div className="calc-list">
        <h2>What did you empty this week?</h2>
        <p className="lead">Add it up with today's real rates.</p>
        <ul>
          {materials.map((m) => {
            const n = amounts[m.id] || 0;
            const step = STEP[m.unit] || 1;
            return (
              <li key={m.id}>
                <div>
                  <strong>{m.name}</strong>
                  <span>{Number(m.coins_per_unit)} Coins per {m.unit}</span>
                </div>
                <div className="stepper">
                  <button type="button" onClick={() => change(m, -step)} disabled={n === 0} aria-label={`Less ${m.name}`}><Minus size={18} /></button>
                  <output>{n} {plural(m.unit, n)}</output>
                  <button type="button" onClick={() => change(m, step)} aria-label={`More ${m.name}`}><Plus size={18} /></button>
                </div>
              </li>
            );
          })}
        </ul>
      </div>
      <div className="calc-total" aria-live="polite">
        <CoinIcon size={96} />
        <strong>{total.toLocaleString("en")}</strong>
        <span>Coins, once a collector has checked it</span>
      </div>
    </section>
  );
}
