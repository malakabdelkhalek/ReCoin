import { useEffect, useRef, useState } from "react";
import { useLanguage } from "../i18n/LanguageContext";
import StillStory from "./StillStory";
import useRecycleScene from "./useRecycleScene";

const RANGES = [[0, 0.27], [0.31, 0.68], [0.73, 1.01]]; // part of the scroll during which each text shows

// 0 outside the range, 1 inside, with a short fade at each end
function visibility([from, to], p) {
  const fade = 0.07;
  return Math.min(from === 0 ? 1 : (p - from) / fade, to > 1 ? 1 : (to - p) / fade, 1);
}

export default function RecycleStory() {
  const { t, rtl } = useLanguage();
  const section = useRef(null);
  const panels = useRef([]);
  const scene = useRef(null);
  const [still] = useState(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);
  const update = useRef(() => {});
  const [step, setStep] = useState(0);
  const { canvas, failed } = useRecycleScene({ mirror: rtl, still, onReady: (s) => { scene.current = s; update.current(); } });

  useEffect(() => {
    if (still) return undefined;
    const onScroll = () => {
      const box = section.current.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, -box.top / (box.height - window.innerHeight || 1)));
      scene.current?.setProgress(p);
      setStep(p < 0.29 ? 0 : p < 0.7 ? 1 : 2);
      panels.current.forEach((el, i) => {
        const v = Math.max(0, visibility(RANGES[i], p));
        el.style.opacity = v;
        el.style.visibility = v > 0.02 ? "visible" : "hidden";
      });
    };
    const onMove = (e) => scene.current?.setPointer(
      (e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1);
    update.current = onScroll;
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("pointermove", onMove, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("pointermove", onMove);
    };
  }, [still]);

  return (
    <section ref={section} className={still ? "story story-still" : "story"}>
      <div className="story-stage">
        <canvas ref={canvas} className="story-canvas" hidden={failed} aria-hidden="true" />
        {failed && <StillStory step={step} />}
        {t.story.map((s, i) => (
          <div key={i} className="story-panel" ref={(el) => { if (el) panels.current[i] = el; }}>
            <h2>{s.title}</h2>
            <p>{s.text}</p>
          </div>
        ))}
      </div>
    </section>
  );
}
