import { useEffect, useState } from "react";
import { Minus, Plus } from "lucide-react";
import api from "../api/axios";
import { Link } from "react-router-dom";
import { fill, useLanguage } from "../i18n/LanguageContext";

// How many Coins for your bottles, with the real rate set by the admin. Without the server, only the button shows.
export default function HeroCalc() {
  const { t } = useLanguage();
  const [rate, setRate] = useState(null);
  const [count, setCount] = useState(10);

  useEffect(() => {
    api.get("/waste/materials/").then((r) => {
      const bottle = r.data.find((m) => /plastic/i.test(m.name) && m.unit === "unit");
      if (bottle) setRate(Number(bottle.coins_per_unit));
    }).catch(() => {});
  }, []);

  return (
    <div className="hero-calc">
      {rate !== null && (
        <>
          <div>
            <span>{t.hero.bottles}</span>
            <span className="stepper">
              <button type="button" aria-label={t.hero.less} disabled={count <= 1} onClick={() => setCount(count - 1)}><Minus size={16} /></button>
              <output>{count}</output>
              <button type="button" aria-label={t.hero.more} disabled={count >= 999} onClick={() => setCount(count + 1)}><Plus size={16} /></button>
            </span>
          </div>
          <div aria-live="polite">
            <strong>{(count * rate).toLocaleString("en")} {t.hero.coins}</strong>
            <small>{fill(t.hero.each, { n: rate })}</small>
          </div>
        </>
      )}
      <Link className="btn btn-ink" to="/register">{t.hero.join}</Link>
    </div>
  );
}
