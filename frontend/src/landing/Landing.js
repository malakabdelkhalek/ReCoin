import { Link } from "react-router-dom";
import { useLanguage } from "../i18n/LanguageContext";
import Calculator from "./Calculator";
import { scene } from "./street";
import StreetStory from "./StreetStory";
import "./landing.css";

const FACT_SOURCE = "https://kapitalis.com/tunisie/2026/06/05/tunisie-13-000-metres-cubes-de-dechets-ramasses-sur-les-plages/";

export default function Landing() {
  const { t, box } = useLanguage();
  return (
    <main className="landing" {...box}>
      <StreetStory />

      <Calculator />

      <section className="fact" style={{ backgroundImage: `url("${scene("beach")}")` }}>
        <h2>{t.fact.title}</h2>
        <p><a href={FACT_SOURCE} target="_blank" rel="noreferrer">{t.fact.source}</a></p>
      </section>

      <section className="roles">
        {Object.entries(t.roles).map(([key, r]) => (
          <div key={key}>
            <img src={scene(key)} alt="" loading="lazy" width="900" height="600" />
            <h3>{r.name}</h3>
            <p>{r.text}</p>
            <Link to={`/register?role=${key}`}>{r.join}</Link>
          </div>
        ))}
      </section>

      <footer className="site-footer">
        <p>{t.footer.about}</p>
      </footer>
    </main>
  );
}
