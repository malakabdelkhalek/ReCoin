import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import BottleStory from "./BottleStory";
import Calculator from "./Calculator";
import Roles from "./Roles";
import { PHOTOS, VIDEO, mediaUrl } from "./media";
import "./landing.css";

export default function Landing() {
  const [loaded, setLoaded] = useState([]); // photos really on the page, so only those are credited
  const [video, setVideo] = useState("loading");
  const onPhoto = useCallback((key) => setLoaded((l) => (l.includes(key) ? l : [...l, key])), []);
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const credits = [
    ...loaded.map((k) => PHOTOS[k]).filter((p) => p.credit),
    ...(video === "ready" ? [VIDEO] : []),
  ];

  return (
    <main className="landing">
      <BottleStory />
      <Calculator />
      <Roles onPhoto={onPhoto} />
      <section className="trace">
        {video === "missing" ? <div className="trace-media flakes flakes-factory" /> : (
          <video className="trace-media" src={mediaUrl(VIDEO.file)} muted loop playsInline autoPlay={!calm} controls={calm}
            onLoadedData={() => setVideo("ready")} onError={() => setVideo("missing")} />
        )}
        <div className="trace-text">
          <h2>Follow a lot back to where it started.</h2>
          <p>Collected items are grouped into lots. The factory that orders one sees each collection inside it, with its date and quantity.</p>
        </div>
      </section>
      <section className="join">
        <h2>Start with the bottle on your table.</h2>
        <Link className="btn btn-coin" to="/register">Create an account</Link>
      </section>
      <footer className="site-footer">
        <p>ReCoin is a student web project by Tasnim Ahmadi, Malak Abdelkhalek and Ayoub Ben Tili, TEK-UP University, 2026/2027.</p>
        {credits.length > 0 && (
          <p>Photos and video: {credits.map((c, i) => (
            <span key={c.file}>{i > 0 && ", "}<a href={c.url} target="_blank" rel="noreferrer">{c.credit}</a></span>
          ))}</p>
        )}
      </footer>
    </main>
  );
}
