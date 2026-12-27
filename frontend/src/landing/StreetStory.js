import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";
import { useLanguage } from "../i18n/LanguageContext";
import { drawStreet, loadStreet, COINS, LAST } from "./street";

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/**
 * The opening of the home page: a street full of cans and old clothes. As the visitor scrolls, the
 * collector's truck drives across and leaves the street cleaner behind it, in five steps.
 * It is a set of pictures rendered in Blender (tools/blender/street), so it needs no graphics card.
 */
export default function StreetStory() {
  const { t } = useLanguage();
  const section = useRef(null), stage = useRef(null), canvas = useRef(null);
  const counter = useRef(null), number = useRef(null), words = useRef([]);

  useEffect(() => {
    const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const context = canvas.current.getContext("2d");
    let frame = 0, last = 0, at = null, w = 0, h = 0;

    const wake = () => { if (!frame) { last = performance.now(); frame = requestAnimationFrame(draw); } };
    const pictures = loadStreet(wake);

    function measure() {
      const ratio = Math.min(2, window.devicePixelRatio || 1);
      w = stage.current.clientWidth; h = stage.current.clientHeight;
      canvas.current.width = Math.round(w * ratio); canvas.current.height = Math.round(h * ratio);
      wake();
    }

    // 0 is the mess, 4 is the clean street. The street holds still for a moment at each step
    function goal() {
      const box = section.current.getBoundingClientRect();
      const p = clamp(-box.top / (box.height - h || 1), 0, 1) * LAST, step = Math.min(LAST, Math.floor(p));
      return step + clamp((p - step - 0.2) / 0.76, 0, 1);
    }

    function draw(now) {
      frame = 0;
      const to = calm ? Math.round(goal()) : goal();
      if (at === null || calm || Math.abs(to - at) < 0.0005) at = to;
      else at += (to - at) * (1 - Math.exp(-clamp(now - last, 0, 60) / 120));
      last = now;
      words.current.forEach((el, i) => { el.dataset.off = at < i ? at < i - 0.14 : at > i + 0.12; });
      const step = Math.min(LAST, Math.floor(at)), next = Math.min(LAST, step + 1);
      number.current.textContent = Math.round(COINS[step] + (COINS[next] - COINS[step]) * (at - step));
      counter.current.dataset.off = at < 0.05;
      drawStreet(context, pictures, at, w, h);
      if (at !== to) frame = requestAnimationFrame(draw);
    }

    measure();
    window.addEventListener("scroll", wake, { passive: true });
    window.addEventListener("resize", measure);
    return () => {
      cancelAnimationFrame(frame);
      pictures.stop();
      window.removeEventListener("scroll", wake);
      window.removeEventListener("resize", measure);
    };
  }, []);

  // To the first step: the truck goes past on the way
  const start = () => {
    const el = section.current;
    window.scrollTo({ top: el.offsetTop + (el.offsetHeight - stage.current.clientHeight) / LAST + 4, behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  };

  return (
    <section ref={section} className="street">
      <div ref={stage} className="street-stage">
        <canvas ref={canvas} aria-hidden="true" />
        <p ref={counter} className="street-coins" data-off="true"><i /><span><span ref={number}>0</span> {t.hero.coins}</span></p>
        {t.street.steps.map((s, i) => {
          const Title = i === 0 ? "h1" : "h2";
          return (
            <div key={i} className="street-words" data-off={i > 0} ref={(el) => { if (el) words.current[i] = el; }}>
              <Title>{s.title}</Title>
              <p>{s.text}</p>
              {i === 0 && <button type="button" className="btn btn-ink" onClick={start}>{t.street.go}</button>}
              {i === LAST && <Link className="btn btn-ink" to="/register">{t.hero.join}</Link>}
            </div>
          );
        })}
      </div>
    </section>
  );
}
