import { useEffect, useRef, useState } from "react";
import LanguageSwitch from "../components/LanguageSwitch";
import { useLanguage } from "../i18n/LanguageContext";
import { background, photo } from "./media";
import StillStory from "./StillStory";

// Start of each step, in seconds: hello, Tunisia today, the can is crushed, what we protect, the Coin
const STARTS = [0, 3, 7, 10, 13.6];
const END = 17;

export default function Intro({ onDone }) {
  const { t, box } = useLanguage();
  const [step, setStep] = useState(0);
  const [leaving, setLeaving] = useState(false);
  const dialog = useRef(null);
  const done = useRef(onDone);
  done.current = onDone;

  useEffect(() => {
    ["jendouba", "sidi"].forEach((key) => { new Image().src = photo(key); }); // loaded during the greeting
    let frame = 0, time = 0, last = performance.now();
    const tick = (now) => {
      time += Math.min(0.5, (now - last) / 1000); // a hidden tab pauses the intro instead of skipping it
      last = now;
      setStep(STARTS.filter((s) => time >= s).length - 1);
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

  const covered = step === 1 || step === 3; // a photo

  useEffect(() => {
    if (!leaving) return undefined;
    const timer = setTimeout(() => done.current(), 600); // the time of the fade
    return () => clearTimeout(timer);
  }, [leaving]);

  return (
    <div ref={dialog} tabIndex={-1} className="intro" role="dialog" aria-modal="true" aria-label={t.intro.label} data-leaving={leaving} {...box}>
      {!covered && <StillStory step={step / 2} />}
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
