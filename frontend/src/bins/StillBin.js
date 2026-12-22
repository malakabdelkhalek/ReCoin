import { useEffect, useRef } from "react";
import { strip } from "./categories";

const FRAMES = 12, OPENED = 5; // from frame 5 the lid is open and the object falls

// The bin as a small film of 12 pictures, for devices that can't draw in 3D.
// open: lid open or closed; tosses: each increase drops one more object.
export default function StillBin({ name, open, tosses }) {
  const el = useRef(null);
  const frame = useRef(0);

  useEffect(() => {
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const show = (f) => { frame.current = f; if (el.current) el.current.style.backgroundPositionX = `${(f / (FRAMES - 1)) * 100}%`; };
    if (still) { show(open ? FRAMES - 1 : 0); return undefined; }
    if (open && frame.current >= OPENED) show(OPENED);           // one more object
    if (!open && frame.current > OPENED - 1) show(OPENED - 1);   // close without showing the object again
    const goal = open ? FRAMES - 1 : 0;
    const timer = setInterval(() => {
      if (frame.current === goal) clearInterval(timer); else show(frame.current + (goal > frame.current ? 1 : -1));
    }, 60);
    return () => clearInterval(timer);
  }, [open, tosses]);

  return <i ref={el} className="still-bin" style={{ backgroundImage: `url("${strip(name)}")` }} />;
}
