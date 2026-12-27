import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Minus, Plus } from "lucide-react";
import api from "../api/axios";
import { categoryOf } from "../bins/categories";
import { rateText, unitName } from "../bins/names";
import { useLanguage } from "../i18n/LanguageContext";
import { scene } from "./street";

const KEYS = ["plastic", "aluminium", "glass", "cardboard", "textile", "oil", "electronics"];

// What each thing is worth: one picture of the street and one sentence per category, with the real rates set by the admin.
// It moves on by itself every 5 seconds until the visitor touches something.
export default function Calculator() {
  const { t } = useLanguage();
  const section = useRef(null);
  const [key, setKey] = useState(KEYS[0]);
  const [count, setCount] = useState(10);
  const [rates, setRates] = useState({});
  const [seen, setSeen] = useState([KEYS[0], KEYS[1]]); // pictures already asked for: each one loads just before its turn
  const [turn, setTurn] = useState(0);
  const [auto, setAuto] = useState(() => !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);

  useEffect(() => {
    api.get("/waste/materials/").then((r) => {
      const found = {};
      r.data.forEach((m) => { const c = categoryOf(m.name); if (c && !found[c]) found[c] = m; });
      setRates(found);
    }).catch(() => {}); // without the server the pictures and the button still work
  }, []);

  const show = (k) => {
    const next = KEYS[(KEYS.indexOf(k) + 1) % KEYS.length];
    setSeen((s) => [...new Set([...s, k, next])]);
    setKey(k);
  };

  useEffect(() => {
    if (!auto) return undefined;
    const timer = setTimeout(() => {
      const { top, bottom } = section.current.getBoundingClientRect();
      if (top < window.innerHeight / 2 && bottom > 0) show(KEYS[(KEYS.indexOf(key) + 1) % KEYS.length]);
      else setTurn((n) => n + 1); // not on the screen: look again later
    }, 5000);
    return () => clearTimeout(timer);
  }, [auto, key, turn]);

  const material = rates[key];
  const change = (n) => { setAuto(false); setCount(n); };
  return (
    <section ref={section} className="calc" onFocus={() => setAuto(false)}>
      <div className="calc-pictures" aria-hidden="true">
        {seen.map((k) => <div key={k} data-on={k === key} style={{ backgroundImage: `url("${scene(k)}")` }} />)}
      </div>
      <div className="calc-card">
        <h2>{t.hero.titles[key]}</h2>
        <div className="calc-tabs" role="group" aria-label={t.hero.choose}>
          {KEYS.map((k) => (
            <button key={k} type="button" aria-pressed={k === key} onClick={() => { setAuto(false); show(k); }}>{t.materials[k]}</button>
          ))}
        </div>
        {material && (
          <>
            <div className="calc-row">
              <span>{unitName(material.unit, t)}</span>
              <span className="stepper" dir="ltr">
                <button type="button" aria-label={t.declare.less} disabled={count <= 1} onClick={() => change(count - 1)}><Minus size={16} /></button>
                <output>{count}</output>
                <button type="button" aria-label={t.declare.more} disabled={count >= 999} onClick={() => change(count + 1)}><Plus size={16} /></button>
              </span>
            </div>
            <div className="calc-row">
              <strong>{(count * Number(material.coins_per_unit)).toLocaleString("en")} {t.hero.coins}</strong>
              <small>{rateText(material, t)}</small>
            </div>
          </>
        )}
        <Link className="btn btn-ink" to="/register">{t.hero.join}</Link>
      </div>
    </section>
  );
}
