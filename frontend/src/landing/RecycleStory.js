import { useEffect, useRef, useState } from "react";
import { useLanguage } from "../i18n/LanguageContext";
import StillStory from "./StillStory";

const RANGES = [[0, 0.27], [0.31, 0.68], [0.73, 1.01]]; // part of the scroll during which each text shows

// 0 outside the range, 1 inside, with a short fade at each end
function visibility([from, to], p) {
  const fade = 0.07;
  return Math.min(from === 0 ? 1 : (p - from) / fade, to > 1 ? 1 : (to - p) / fade, 1);
}

// The three texts beside the can while it becomes a Coin (Journey draws the can)
export default function RecycleStory() {
  const { t } = useLanguage();
  const section = useRef(null);
  const panels = useRef([]);
  const [still] = useState(() => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches);

  useEffect(() => {
    if (still) return undefined;
    const onScroll = () => {
      const box = section.current.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, -box.top / (box.height - window.innerHeight || 1)));
      panels.current.forEach((el, i) => {
        const v = Math.max(0, visibility(RANGES[i], p));
        el.style.opacity = v;
        el.style.visibility = v > 0.02 ? "visible" : "hidden";
      });
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [still]);

  return (
    <section ref={section} className={still ? "story story-still" : "story"}>
      <div className="story-stage">
        {still && <StillStory step={2} />}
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
