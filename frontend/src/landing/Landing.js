import { Link } from "react-router-dom";
import { useLanguage } from "../i18n/LanguageContext";
import Calculator from "./Calculator";
import { PHOTOS, background } from "./media";
import StreetStory from "./StreetStory";
import "./landing.css";

const FACT_SOURCE = "https://kapitalis.com/tunisie/2026/06/05/tunisie-13-000-metres-cubes-de-dechets-ramasses-sur-les-plages/";

export default function Landing() {
  const { t, box } = useLanguage();
  return (
    <main className="landing" {...box}>
      <StreetStory />

      <Calculator />

      <section className="shot fact" style={background("jendouba")}>
        <h2>{t.fact.title}</h2>
        <p><a href={FACT_SOURCE} target="_blank" rel="noreferrer">{t.fact.source}</a><br />{t.fact.photo}</p>
      </section>

      <section className="roles">
        {Object.entries(t.roles).map(([key, r]) => (
          <div key={key}>
            <h3>{r.name}</h3>
            <p>{r.text}</p>
            <Link to={`/register?role=${key}`}>{r.join}</Link>
          </div>
        ))}
      </section>

      <footer className="site-footer">
        <p>{t.footer.about}</p>
        <p>
          {t.footer.photos}{" "}
          {Object.values(PHOTOS).filter((p, i, all) => all.findIndex((q) => q.credit === p.credit) === i).map((p, i) => (
            <span key={p.file}>{i > 0 && ", "}<a href={p.url} target="_blank" rel="noreferrer">{p.credit}</a></span>
          ))} (Pexels)
        </p>
      </footer>
    </main>
  );
}
