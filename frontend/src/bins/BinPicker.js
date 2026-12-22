import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import CoinIcon from "../components/CoinIcon";
import { useLanguage } from "../i18n/LanguageContext";
import StillBin from "./StillBin";
import { materialName } from "./names";
import "./bins.css";

/**
 * Street bins in 3D with one real button over each of them, so that they work with a keyboard and a screen reader.
 * A device that can't draw in 3D gets pictures of the same bins (StillBin).
 * ref.toss() drops one more object in the chosen bin.
 */
const BinPicker = forwardRef(function BinPicker({ materials, value, onChange }, ref) {
  const { t } = useLanguage();
  const canvas = useRef(null);
  const scene = useRef(null);
  const [boxes, setBoxes] = useState(null); // null: loading, []: no 3D
  const [tosses, setTosses] = useState(0); // for the pictures
  const chosen = useRef(value);
  chosen.current = value;
  const index = (id) => { const i = materials.findIndex((m) => m.id === id); return i < 0 ? null : i; };

  useImperativeHandle(ref, () => ({ toss: () => { scene.current?.toss(); setTosses((n) => n + 1); } }));

  useEffect(() => {
    let alive = true, made = null;
    const resize = () => made?.resize();
    import("./binScene").then(({ createBinScene }) => alive && createBinScene(canvas.current, materials, {
      still: window.matchMedia?.("(prefers-reduced-motion: reduce)").matches,
      onLayout: (b) => alive && setBoxes(b),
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

  const flat = boxes?.length === 0;
  return (
    <div className={flat ? "bins bins-flat" : "bins"} role="group" aria-label={t.declare.title} dir="ltr">
      {!flat && <canvas ref={canvas} aria-hidden="true" />}
      {boxes === null && <p className="bins-loading">{t.declare.loading}</p>}
      {boxes && materials.map((m, i) => (
        <button key={m.id} type="button" className="bin" aria-pressed={m.id === value} style={boxes[i]}
          onClick={() => onChange(m)}
          onPointerEnter={() => scene.current?.hover(i)} onPointerLeave={() => scene.current?.hover(null)}>
          {flat && <StillBin name={m.name} open={m.id === value} tosses={m.id === value ? tosses : 0} />}
          <span dir="auto"><strong>{materialName(m.name, t)}</strong><small><CoinIcon size={14} />{Number(m.coins_per_unit)} / {t.unit[m.unit] || m.unit}</small></span>
        </button>
      ))}
    </div>
  );
});

export default BinPicker;
