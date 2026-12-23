import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import CoinIcon from "../components/CoinIcon";
import { useLanguage } from "../i18n/LanguageContext";
import BinFace from "./BinFace";
import StillBin from "./StillBin";
import { materialName } from "./names";
import "./bins.css";

/**
 * Street bins in 3D with one real button over each of them, so that they work with a keyboard and a screen reader.
 * A device that can't draw in 3D gets pictures of the same bins (StillBin).
 * Every bin has a face that looks at the cursor (or at the last touch).
 * ref.toss() drops one more object in the chosen bin. fed: id of the material that was just declared.
 */
const BinPicker = forwardRef(function BinPicker({ materials, value, onChange, fed }, ref) {
  const { t } = useLanguage();
  const canvas = useRef(null);
  const scene = useRef(null);
  const [boxes, setBoxes] = useState(null); // null: loading, []: no 3D
  const [tosses, setTosses] = useState(0); // for the pictures
  const [hovered, setHovered] = useState(null);
  const [full, setFull] = useState(false); // chews for two seconds
  const faces = useRef([]);
  const upUntil = useRef(0); // looks at the falling object until then
  const chosen = useRef(value);
  chosen.current = value;
  const index = (id) => { const i = materials.findIndex((m) => m.id === id); return i < 0 ? null : i; };

  useImperativeHandle(ref, () => ({ toss: () => { upUntil.current = Date.now() + 550; scene.current?.toss(); setTosses((n) => n + 1); } }));

  useEffect(() => {
    let alive = true, made = null;
    const resize = () => made?.resize();
    import("./binScene").then(({ createBinScene }) => alive && createBinScene(canvas.current, materials, {
      still: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches,
      onLayout: (b) => alive && setBoxes(b),
      onFace: (places) => places.forEach((p, i) => {
        const el = faces.current[i];
        if (!el) return;
        el.style.setProperty("--panel", `${p.size}px`);
        el.style.left = `${p.x - el.parentNode.offsetLeft}px`;
        el.style.top = `${p.y - el.parentNode.offsetTop}px`;
        el.style.transform = `skewY(${p.slope}rad)`;
      }),
    })).then((s) => {
      if (!s) return;
      if (!alive) { s.dispose(); return; }
      made = scene.current = s;
      if (index(chosen.current) !== null) s.select(index(chosen.current));
    }).catch((error) => {
      console.warn("ReCoin: no 3D on this device, showing pictures of the bins.", error);
      if (alive) setBoxes([]);
    });
    window.addEventListener("resize", resize);
    return () => { alive = false; window.removeEventListener("resize", resize); made?.dispose(); scene.current = null; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [materials]);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { scene.current?.select(index(value)); }, [value]);

  // The buttons exist one drawing after the scene: put the faces in place then
  useEffect(() => { if (boxes?.length) scene.current?.resize(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [boxes?.length]);

  useEffect(() => {
    if (!fed) return undefined;
    setFull(true);
    const timer = setTimeout(() => setFull(false), 2300);
    return () => clearTimeout(timer);
  }, [fed]);

  // The pupils follow the cursor
  useEffect(() => {
    let x = null, y = null, frame = 0;
    const turn = () => {
      frame = 0;
      const up = Date.now() < upUntil.current;
      faces.current.forEach((face, i) => face?.querySelectorAll(".eye").forEach((eye) => {
        const r = eye.getBoundingClientRect();
        let dx = x === null ? 0 : x - r.left - r.width / 2, dy = y === null ? r.width : y - r.top - r.height / 2;
        if (up && materials[i]?.id === chosen.current) { dx = r.width * 0.5; dy = -400; }
        const far = Math.hypot(dx, dy) || 1, reach = Math.min(1, far / (r.width * 1.6)) * 38; // % of the pupil
        eye.firstChild.style.transform = `translate(${(dx / far) * reach}%, ${(dy / far) * reach}%)`;
      }));
      if (up) frame = requestAnimationFrame(turn);
    };
    const move = (e) => { x = e.clientX; y = e.clientY; if (!frame) frame = requestAnimationFrame(turn); };
    turn();
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerdown", move, { passive: true });
    return () => { cancelAnimationFrame(frame); window.removeEventListener("pointermove", move); window.removeEventListener("pointerdown", move); };
  }, [materials, boxes, tosses]);

  const mood = (m, i) => (m.id === value ? "happy" : full && m.id === fed ? "yum" : i === hovered ? "curious" : "idle");
  const hover = (i) => { setHovered(i); scene.current?.hover(i); };
  const flat = boxes?.length === 0;
  return (
    <div className={flat ? "bins bins-flat" : "bins"} role="group" aria-label={t.declare.title} dir="ltr">
      {!flat && <canvas ref={canvas} aria-hidden="true" />}
      {boxes === null && <p className="bins-loading">{t.declare.loading}</p>}
      {boxes && materials.map((m, i) => (
        <button key={m.id} type="button" className="bin" aria-pressed={m.id === value} style={boxes[i]}
          onClick={() => onChange(m)}
          onPointerEnter={() => hover(i)} onPointerLeave={() => hover(null)}>
          {flat && <StillBin name={m.name} open={m.id === value} tosses={m.id === value ? tosses : 0} />}
          <BinFace ref={(el) => { faces.current[i] = el; }} name={m.name} index={i} mood={mood(m, i)} />
          <span dir="auto"><strong>{materialName(m.name, t)}</strong><small><CoinIcon size={14} />{Number(m.coins_per_unit)} / {t.unit[m.unit] || m.unit}</small></span>
        </button>
      ))}
    </div>
  );
});

export default BinPicker;
