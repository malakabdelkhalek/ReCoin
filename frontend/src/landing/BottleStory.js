import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

const STEPS = [
  { at: [0, 0.27], title: "Your empty bottle is worth something.",
    text: "Declare your sorted waste on ReCoin. A collector picks it up, and you get paid in Coins." },
  { at: [0.31, 0.68], title: "It gets weighed, never guessed.",
    text: "The collector scans your QR code and enters the real quantity. Only that quantity counts." },
  { at: [0.73, 1.01], title: "Then it turns into Coins.",
    text: "Swap them for a coffee, a gym discount or whatever local businesses put on offer." },
];

const calm = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// 0 outside the step, 1 inside, with a short fade at each end
function visibility([from, to], p) {
  const fade = 0.07;
  return Math.min(from === 0 ? 1 : (p - from) / fade, to > 1 ? 1 : (to - p) / fade, 1);
}

export default function BottleStory() {
  const section = useRef(null);
  const canvas = useRef(null);
  const panels = useRef([]);
  const [still] = useState(calm);

  useEffect(() => {
    let scene = null, alive = true, observer = null;
    const cleanups = [];

    const progress = () => {
      const box = section.current.getBoundingClientRect();
      return Math.min(1, Math.max(0, -box.top / (box.height - window.innerHeight || 1)));
    };
    const onScroll = () => {
      const p = progress();
      scene?.setProgress(p);
      panels.current.forEach((el, i) => {
        const v = Math.max(0, visibility(STEPS[i].at, p));
        el.style.opacity = v;
        el.style.visibility = v > 0.02 ? "visible" : "hidden";
      });
    };
    if (!still) {
      onScroll();
      window.addEventListener("scroll", onScroll, { passive: true });
      cleanups.push(() => window.removeEventListener("scroll", onScroll));
    }

    // Three.js is only downloaded here, so the rest of the app stays light
    Promise.all([import("./bottleScene"), document.fonts?.load("800 100px 'Archivo Variable'")])
      .then(([{ createBottleScene }]) => {
        if (!alive) return;
        scene = createBottleScene(canvas.current, { flakes: window.innerWidth < 860 ? 480 : 900 });
        const onResize = () => { scene.resize(); if (still) scene.still(0); else onScroll(); };
        window.addEventListener("resize", onResize);
        cleanups.push(() => window.removeEventListener("resize", onResize));
        if (still) { scene.still(0); return; }
        const onMove = (e) => scene.setPointer((e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1);
        window.addEventListener("pointermove", onMove, { passive: true });
        cleanups.push(() => window.removeEventListener("pointermove", onMove));
        onScroll();
        // Only draw while the scene is on screen
        observer = new IntersectionObserver(([e]) => (e.isIntersecting ? scene.start() : scene.stop()));
        observer.observe(section.current);
      })
      .catch(() => {}); // no WebGL on this device: the text tells the story alone

    return () => {
      alive = false;
      observer?.disconnect();
      cleanups.forEach((f) => f());
      scene?.dispose();
    };
  }, [still]);

  return (
    <section ref={section} className={still ? "story story-still" : "story"}>
      <div className="story-stage">
        <canvas ref={canvas} className="story-canvas" aria-hidden="true" />
        {STEPS.map((s, i) => (
          <div key={s.title} className="story-panel" ref={(el) => { panels.current[i] = el; }}>
            {i === 0 ? <h1>{s.title}</h1> : <h2>{s.title}</h2>}
            <p>{s.text}</p>
            {i !== 1 && (
              <div className="story-actions">
                <Link className="btn btn-coin" to="/register">Create an account</Link>
                <Link className="btn btn-outline" to="/login">Log in</Link>
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
