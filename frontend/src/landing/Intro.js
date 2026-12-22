import { useEffect, useRef, useState } from "react";
import LanguageSwitch from "../components/LanguageSwitch";
import { useLanguage } from "../i18n/LanguageContext";
import { background, photo } from "./media";
import StillStory from "./StillStory";
import useRecycleScene from "./useRecycleScene";

// Start of each step, in seconds: hello, Tunisia today, things break into flakes, what we protect, the Coin
const STARTS = [0, 3, 7, 10, 13.6];
const END = 17;
const between = (a, b, t) => Math.min(1, Math.max(0, (t - a) / (b - a)));

export default function Intro({ onDone }) {
  const { t, box, rtl } = useLanguage();
  const [step, setStep] = useState(0);
  const [leaving, setLeaving] = useState(false);
  const scene = useRef(null);
  const dialog = useRef(null);
  const done = useRef(onDone);
  done.current = onDone;
  const { canvas, failed } = useRecycleScene({ mirror: rtl, still: false, onReady: (s) => { scene.current = s; } });

  useEffect(() => {
    ["jendouba", "sidi"].forEach((key) => { new Image().src = photo(key); }); // loaded during the greeting
    let frame = 0, time = 0, last = performance.now();
    const tick = (now) => {
      time += Math.min(0.5, (now - last) / 1000); // a hidden tab pauses the intro instead of skipping it
      last = now;
      setStep(STARTS.filter((s) => time >= s).length - 1);
      scene.current?.setProgress(
        time < STARTS[3] ? 0.02 + between(STARTS[2], STARTS[3], time) * 0.5 : 0.52 + between(STARTS[4] - 0.4, END - 1.4, time) * 0.48);
      if (time >= END) setLeaving(true); else frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    const onKey = (e) => e.key === "Escape" && setLeaving(true);
    window.addEventListener("keydown", onKey);
    const scroll = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    dialog.current.focus({ preventScroll: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = scroll;
    };
  }, []);

  // Nothing to draw while a photo covers the 3D scene
  const covered = step === 1 || step === 3;
  useEffect(() => { if (covered) scene.current?.stop(); else scene.current?.start(); }, [covered]);

  useEffect(() => {
    if (!leaving) return undefined;
    const timer = setTimeout(() => done.current(), 600); // the time of the fade
    return () => clearTimeout(timer);
  }, [leaving]);

  return (
    <div ref={dialog} tabIndex={-1} className="intro" role="dialog" aria-modal="true" aria-label={t.intro.label} data-leaving={leaving} {...box}>
      <canvas ref={canvas} className="intro-canvas" hidden={failed} aria-hidden="true" data-on={step === 2 || step === 4} />
      {failed && (step === 2 || step === 4) && <StillStory step={step / 2} />}
      <div className="intro-photo" data-on={step === 1} style={background("jendouba")} />
      <div className="intro-photo" data-on={step === 3} style={background("sidi")} />
      <p key={step} className="intro-text" data-photo={covered} data-center={step === 0}>{t.intro.steps[step]}</p>
      <div className="intro-bar">
        <LanguageSwitch />
        <button type="button" className="btn btn-ink" onClick={() => setLeaving(true)}>{t.intro.skip}</button>
      </div>
    </div>
  );
}
