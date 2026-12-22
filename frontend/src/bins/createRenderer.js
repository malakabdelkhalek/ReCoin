import { WebGLRenderer } from "three";

// Names of the drivers that draw 3D with the processor, without a graphics card
const SLOW = /swiftshader|llvmpipe|softpipe|software|basic render/i;

// Throws when the device can't draw in 3D, or only without a graphics card, which freezes the page for seconds:
// the caller then shows pictures instead. To test the 3D on such a machine: localStorage.setItem("force_3d", "1")
export default function createRenderer(canvas) {
  const force = Boolean(localStorage.getItem("force_3d"));
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, failIfMajorPerformanceCaveat: !force });
  const gl = renderer.getContext();
  const info = gl.getExtension("WEBGL_debug_renderer_info");
  const driver = String(gl.getParameter(info ? info.UNMASKED_RENDERER_WEBGL : gl.RENDERER));
  if (!force && SLOW.test(driver)) {
    renderer.dispose();
    renderer.forceContextLoss();
    throw new Error(`3D without a graphics card (${driver})`);
  }
  return renderer;
}
