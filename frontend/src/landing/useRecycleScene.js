import { useEffect, useRef, useState } from "react";

// Loads Three.js only when the canvas comes near the screen, and draws only while it is visible.
// onReady(scene) is called once. failed: this device can't draw in 3D, show StillStory instead.
export default function useRecycleScene({ mirror, still, onReady }) {
  const canvas = useRef(null);
  const [failed, setFailed] = useState(false);
  const ready = useRef(onReady);
  ready.current = onReady;

  useEffect(() => {
    let scene = null, alive = true, loading = false;
    const resize = () => { scene?.resize(); if (still) scene?.still(0); };
    const load = async () => {
      loading = true;
      try {
        const [{ createRecycleScene }] = await Promise.all([
          import("./recycleScene"), document.fonts?.load("800 100px 'Archivo Variable'"),
        ]);
        if (!alive) return;
        const made = await createRecycleScene(canvas.current, { flakes: window.innerWidth < 860 ? 480 : 900, mirror });
        if (!alive) { made.dispose(); return; }
        scene = made;
        ready.current?.(scene);
        if (still) scene.still(0); else scene.start();
      } catch (error) {
        console.warn("ReCoin: no 3D on this device, showing pictures.", error);
        if (alive) setFailed(true);
      }
    };
    const observer = new IntersectionObserver(([e]) => {
      if (e.isIntersecting && !loading) load();
      else if (scene && !still) { if (e.isIntersecting) scene.start(); else scene.stop(); }
    }, { rootMargin: "300px" });
    observer.observe(canvas.current);
    window.addEventListener("resize", resize);
    return () => {
      alive = false;
      observer.disconnect();
      window.removeEventListener("resize", resize);
      scene?.dispose();
    };
  }, [mirror, still]);

  return { canvas, failed };
}
