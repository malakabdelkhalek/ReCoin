import { useEffect, useRef } from "react";

const CLICKABLE = "a, button, select, label, input[type=checkbox], input[type=file], [role=button]";

// A plastic flake follows the cursor and becomes a Coin over anything you can click.
// Off on touch screens and for people who asked for less motion.
export default function CursorFlake() {
  const el = useRef(null);

  useEffect(() => {
    const ok = window.matchMedia?.("(hover: hover) and (pointer: fine)").matches
      && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!ok) return undefined;
    let x = 0, y = 0, tx = 0, ty = 0, angle = 0, frame = 0, shown = false;

    const tick = () => {
      const dx = tx - x, dy = ty - y;
      x += dx * 0.16; y += dy * 0.16;
      angle += Math.min(14, Math.hypot(dx, dy) * 0.12);
      el.current.style.transform = `translate3d(${x}px, ${y}px, 0) rotate(${angle}deg)`;
      // Stop drawing once the flake has caught up with the cursor
      frame = Math.abs(dx) + Math.abs(dy) > 0.3 ? requestAnimationFrame(tick) : 0;
    };
    const move = (e) => {
      tx = e.clientX + 18; ty = e.clientY + 20;
      if (!shown) { shown = true; x = tx; y = ty; el.current.style.opacity = 1; }
      el.current.dataset.coin = Boolean(e.target.closest?.(CLICKABLE));
      if (!frame) frame = requestAnimationFrame(tick);
    };
    const leave = () => { shown = false; el.current.style.opacity = 0; };
    window.addEventListener("pointermove", move, { passive: true });
    document.documentElement.addEventListener("pointerleave", leave);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("pointermove", move);
      document.documentElement.removeEventListener("pointerleave", leave);
    };
  }, []);

  return <div ref={el} className="cursor-flake" aria-hidden="true"><i /><b /></div>;
}
