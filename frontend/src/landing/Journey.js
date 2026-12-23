import { useEffect, useRef } from "react";
import { FRAMES, frameUrl } from "./journeyFrames";

/**
 * The can that goes down the home page with the visitor: whole on the first screen, crushed in the
 * middle, a Coin at the end. It leans and turns towards the cursor.
 * It is a set of pictures rendered in Blender (tools/blender/build_journey.py), so it needs no graphics card.
 */

// Where it is when the top of a section reaches the top of the screen (at: 1 is the bottom of the section).
// past: a part of the screen later than that.
// x, y: centre, in parts of the screen. size: in parts of its height. show: 0 or 1.
const WIDE = [
  { section: ".hero", at: 0, x: 0.79, y: 0.38, size: 0.74, show: 1 },
  { section: ".fact", at: 0, x: 0.8, y: 0.37, size: 0.8, show: 1 },
  { section: ".story", at: 0, x: 0.72, y: 0.5, size: 1.12, show: 1 },
  { section: ".story", at: 1, x: 0.72, y: 0.5, size: 1.12, show: 1 },
  { section: ".spend", at: 0, x: 0.8, y: 0.56, size: 0.84, show: 1 },
  { section: ".roles", at: 0, x: 0.86, y: 0.3, size: 0.4, show: 0 },
  { section: ".end", at: 0, x: 0.8, y: 0.6, size: 0.7, show: 1 },
];
const NARROW = [
  { section: ".hero", at: 0, x: 0.8, y: 0.21, size: 0.3, show: 1 },
  { section: ".hero", at: 0, past: 0.22, x: 0.8, y: 0.2, size: 0.3, show: 0 }, // not over the calculator
  { section: ".hero", at: 0, past: 0.72, x: 0.7, y: 0.24, size: 0.4, show: 0 },
  { section: ".fact", at: 0, x: 0.62, y: 0.28, size: 0.5, show: 1 },
  { section: ".story", at: 0, x: 0.5, y: 0.34, size: 0.7, show: 1 },
  { section: ".story", at: 1, x: 0.5, y: 0.34, size: 0.7, show: 1 },
  { section: ".spend", at: 0, x: 0.6, y: 0.68, size: 0.5, show: 1 },
  { section: ".roles", at: 0, x: 0.8, y: 0.3, size: 0.3, show: 0 },
  { section: ".end", at: 0, x: 0.62, y: 0.7, size: 0.46, show: 1 },
];
const smooth = (t) => t * t * (3 - 2 * t);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export default function Journey({ mirror }) {
  const canvas = useRef(null);

  useEffect(() => {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return undefined;
    const el = canvas.current, g = el.getContext("2d"), page = el.parentNode;
    const images = {};
    let frame = 0, alive = true, stops = [], w = 0, h = 0;
    let mx = 0, my = 0, turn = 0, spin = 0; // cursor from -1 to 1, smoothed below
    const now = { x: null, y: 0, mx: 0, my: 0 };

    const wake = () => { if (alive && !frame) frame = requestAnimationFrame(draw); };
    const load = (part) => {
      for (let i = 0; i < FRAMES[part]; i += 1) {
        const image = new Image();
        image.onload = wake;
        image.src = frameUrl(part, i);
        images[part + i] = image;
      }
    };
    const ready = (part, i) => { const image = images[part + i]; return image?.complete && image.naturalWidth ? image : null; };

    function measure() {
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth; h = window.innerHeight;
      el.width = w * ratio; el.height = h * ratio;
      g.setTransform(ratio, 0, 0, ratio, 0, 0);
      stops = (w > 860 ? WIDE : NARROW).map((stop) => {
        const box = page.querySelector(stop.section).getBoundingClientRect();
        return { ...stop, x: mirror ? 1 - stop.x : stop.x, top: box.top + window.scrollY + stop.at * (box.height - h) + (stop.past || 0) * h };
      });
      wake();
    }

    // Which picture: the can turns, then it is crushed, then the Coin stands up and turns
    function pictures(p, angle) {
      const round = (part, a) => [part, ((Math.round(a) % FRAMES[part]) + FRAMES[part]) % FRAMES[part]];
      if (p < 0.16) return round("a", angle * (1 - clamp((p - 0.04) / 0.12, 0, 1))); // faces us when the crush starts
      if (p < 0.64) return ["c", clamp(Math.floor(((p - 0.16) / 0.48) * FRAMES.c), 0, FRAMES.c - 1)];
      if (p < 0.76) return ["d", clamp(Math.floor(((p - 0.64) / 0.12) * FRAMES.d), 0, FRAMES.d - 1)];
      return round("e", angle * clamp((p - 0.78) / 0.12, 0, 1));
    }

    function draw() {
      frame = 0;
      const y = window.scrollY;
      let i = stops.findIndex((s) => s.top > y) - 1;
      if (i === -2) i = stops.length - 1;
      const a = stops[Math.max(0, i)], b = stops[Math.min(stops.length - 1, Math.max(0, i) + 1)];
      const t = b.top > a.top ? smooth(clamp((y - a.top) / (b.top - a.top), 0, 1)) : 0;
      const mix = (k) => a[k] + (b[k] - a[k]) * t;
      const story = stops.filter((s) => s.section === ".story");
      const p = clamp((y - story[0].top) / (story[1].top - story[0].top || 1), 0, 1);

      // The cursor pulls it and turns it
      now.mx += (mx - now.mx) * 0.09; now.my += (my - now.my) * 0.09;
      turn = (y / h) * 7 + now.mx * 3;
      spin += (turn - spin) * 0.2;
      const goalX = mix("x") * w + now.mx * w * 0.07, goalY = mix("y") * h + now.my * h * 0.07;
      if (now.x === null) { now.x = goalX; now.y = goalY; }
      now.x += (goalX - now.x) * 0.16; now.y += (goalY - now.y) * 0.16;

      g.clearRect(0, 0, w, h);
      const [part, n] = pictures(p, spin), image = ready(part, n) || ready("a", 0);
      const show = mix("show");
      if (image && show > 0.01) {
        const size = Math.min(mix("size") * h, w * 1.25);
        g.save();
        g.globalAlpha = show;
        g.translate(now.x, now.y);
        g.rotate(clamp((goalX - now.x) / w, -0.3, 0.3) * 1.6 + now.mx * 0.1);
        g.transform(1, 0, now.my * -0.05, 1, 0, 0);
        g.drawImage(image, -size / 2, -size / 2, size, size);
        g.restore();
      }
      if (Math.abs(mx - now.mx) + Math.abs(my - now.my) > 0.002 || Math.abs(turn - spin) > 0.02
        || Math.abs(goalX - now.x) + Math.abs(goalY - now.y) > 0.3) wake();
    }

    const move = (e) => { mx = (e.clientX / w) * 2 - 1; my = (e.clientY / h) * 2 - 1; wake(); };
    let all = false;
    const rest = () => { if (!all) { all = true; ["c", "d", "e"].forEach(load); } }; // before the can is crushed
    const scroll = () => { if (window.scrollY > h * 0.2) rest(); wake(); };
    load("a");
    measure();
    const later = setTimeout(rest, 4000);
    const size = new ResizeObserver(measure); // photos and fonts can change the height of the page
    size.observe(page);
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", scroll, { passive: true });
    window.addEventListener("pointermove", move, { passive: true });
    return () => {
      alive = false;
      clearTimeout(later);
      cancelAnimationFrame(frame);
      size.disconnect();
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", scroll);
      window.removeEventListener("pointermove", move);
    };
  }, [mirror]);

  return <canvas ref={canvas} className="journey" aria-hidden="true" />;
}
