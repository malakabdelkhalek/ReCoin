import { useState } from "react";
import { Link } from "react-router-dom";
import { useLanguage } from "../i18n/LanguageContext";
import BottleStory from "./BottleStory";
import HeroCalc from "./HeroCalc";
import Intro from "./Intro";
import { PHOTOS, background } from "./media";
import "./landing.css";

const SEEN = "intro_seen";
const FACT_SOURCE = "https://kapitalis.com/tunisie/2026/06/05/tunisie-13-000-metres-cubes-de-dechets-ramasses-sur-les-plages/";

export default function Landing() {
  const { t, box } = useLanguage();
  // Plays by itself on the first visit only, and never for people who asked for less motion
  const [intro, setIntro] = useState(() =>
    !localStorage.getItem(SEEN) && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  const closeIntro = () => {
    localStorage.setItem(SEEN, "1");
    setIntro(false);
  };
  const replay = () => {
    window.scrollTo(0, 0);
    setIntro(true);
  };

  return (
    <main className="landing" {...box}>
      {intro && <Intro onDone={closeIntro} />}

      <section className="shot hero" style={background("hero")}>
        <h1>{t.hero.title}</h1>
        <HeroCalc />
      </section>

      <section className="shot fact" style={background("jendouba")}>
        <h2>{t.fact.title}</h2>
        <p><a href={FACT_SOURCE} target="_blank" rel="noreferrer">{t.fact.source}</a><br />{t.fact.photo}</p>
      </section>

      <BottleStory />

      <section className="shot spend" style={background("sidi")}>
        <h2>{t.spend.title}</h2>
        <p>{t.spend.text}</p>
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

      <section className="shot end" style={background("hand")}>
        <h2>{t.end.title}</h2>
        <Link className="btn btn-ink" to="/register">{t.hero.join}</Link>
      </section>

      <footer className="site-footer">
        <p>{t.footer.about}</p>
        <p>
          {t.footer.photos}{" "}
          {Object.values(PHOTOS).filter((p, i, all) => all.findIndex((q) => q.credit === p.credit) === i).map((p, i) => (
            <span key={p.file}>{i > 0 && ", "}<a href={p.url} target="_blank" rel="noreferrer">{p.credit}</a></span>
          ))} (Pexels)
        </p>
        <button type="button" onClick={replay}>{t.intro.again}</button>
      </footer>
    </main>
  );
}
