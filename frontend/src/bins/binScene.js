/**
 * The row of street bins on the Declare page.
 *
 * createBinScene(canvas, materials, { still, onLayout }) returns a promise of
 *   { select(index | null), toss(), close(index), hover(index | null), resize, dispose }
 * onFace(faces) gives, at each drawing, the place and the size of the face of each bin: { x, y, size }, in pixels.
 * onLayout(boxes) gives the place of each bin in the canvas, in pixels, so that a real button can lie over it.
 * It draws only while something moves.
 */
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import createRenderer from "./createRenderer";
import loadModels from "./loadModels";
import { look } from "./categories";

const OPEN = -1.95, AJAR = -0.3;      // lid angles
const TURN = 0.36;                    // the bins stand at a slight angle, so that a side and a wheel show
const STEP_X = 0.72, STEP_Y = 2.0;
const TOP = 1.56;                     // height of a row, with an open lid and a falling object
const RECYCLE = [
  "M7 19H4.815a1.83 1.83 0 0 1-1.57-.881 1.785 1.785 0 0 1-.004-1.784L7.196 9.5", "M11 19h8.203a1.83 1.83 0 0 0 1.556-.89 1.784 1.784 0 0 0 0-1.775l-1.226-2.12",
  "m14 16-3 3 3 3", "M8.293 13.596 7.196 9.5 3.1 10.598", "m9.344 5.811 1.093-1.892A1.83 1.83 0 0 1 11.985 3a1.784 1.784 0 0 1 1.546.888l3.943 6.843",
  "m13.378 9.633 4.096 1.098 1.097-4.096",
];

function drawing(size, draw) {
  const c = document.createElement("canvas");
  c.width = c.height = size;
  draw(c.getContext("2d"), size);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

export async function createBinScene(canvas, materials, { still = false, onLayout, onFace } = {}) {
  const renderer = createRenderer(canvas); // first: no need to download the models if it fails
  const models = await loadModels();
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environment = env;
  scene.environmentIntensity = 0.62;
  const sun = new THREE.DirectionalLight("#fff8ec", 1.75);
  sun.position.set(-3, 6, 5);
  scene.add(sun);
  const camera = new THREE.PerspectiveCamera(20, 1, 0.1, 60);

  const logo = drawing(256, (g) => {
    g.scale(256 / 24, 256 / 24);
    g.strokeStyle = "#fff"; g.lineWidth = 1.9; g.lineCap = "round"; g.lineJoin = "round";
    RECYCLE.forEach((d) => g.stroke(new Path2D(d)));
  });
  const shade = drawing(256, (g, w) => {
    const r = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2);
    r.addColorStop(0, "rgba(20,24,28,0.5)"); r.addColorStop(0.45, "rgba(20,24,28,0.26)"); r.addColorStop(1, "rgba(20,24,28,0)");
    g.fillStyle = r; g.fillRect(0, 0, w, w);
  });
  const logoMaterial = new THREE.MeshBasicMaterial({ map: logo, transparent: true, opacity: 0.92, depthWrite: false, toneMapped: false });
  const shadeMaterial = new THREE.MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false, toneMapped: false });
  const logoShape = new THREE.PlaneGeometry(0.2, 0.2), shadeShape = new THREE.PlaneGeometry(1, 1);
  const own = [logoMaterial, shadeMaterial, logoShape, shadeShape, logo, shade]; // freed at the end; the models are shared

  // Depth of the front of a bin at one height
  const ray = new THREE.Raycaster();
  const frontOf = (body, y) => {
    body.updateMatrixWorld(true);
    ray.set(new THREE.Vector3(0, y, 3), new THREE.Vector3(0, 0, -1));
    return ray.intersectObject(body, true)[0]?.point.z ?? 0.21;
  };

  const bins = materials.map((m) => {
    const { color, model } = look(m.name);
    const place = new THREE.Group(), body = models.getObjectByName("Bin").clone(true);
    const paint = models.getObjectByName("BinShell").material.clone();
    paint.color.set(color);
    own.push(paint);
    body.traverse((o) => { if (o.isMesh && o.material.name === "BinBody") o.material = paint; });
    const front = new THREE.Mesh(logoShape, logoMaterial); // on the lower half: the face is above it
    front.scale.setScalar(0.72);
    front.position.set(0, 0.27, frontOf(body, 0.27) + 0.003);
    front.rotation.x = 0.066;
    body.add(front);
    body.rotation.y = -TURN;
    const shadow = new THREE.Mesh(shadeShape, shadeMaterial);
    shadow.rotation.x = -Math.PI / 2;
    shadow.scale.set(0.86, 0.72, 1);
    shadow.position.set(0.02, 0.002, -0.02);
    place.add(shadow, body);
    scene.add(place);
    return {
      place, body, lid: body.getObjectByName("BinLid"), item: model && models.getObjectByName(model),
      turn: -TURN, angle: 0, speed: 0, goal: 0, forward: 0, hop: 0, hopSpeed: 0, falling: [], waiting: 0, next: 0,
    };
  });

  const v = new THREE.Vector3();
  let chosen = null, hovered = null, frame = 0, last = 0, time = 0, columns = 1;

  const goalOf = (i) => (i === chosen ? OPEN : i === hovered ? AJAR : 0);

  function move(b, dt) {
    // Lid: a spring, with a small bounce when it shuts
    b.speed += ((b.goal - b.angle) * 90 - b.speed * 11) * dt;
    b.angle += b.speed * dt;
    if (b.angle > 0) { b.angle = 0; if (b.speed > 1.5) b.hopSpeed += 0.5; b.speed *= -0.25; }
    // The chosen bin comes one step forward
    b.forward += ((b.goal === OPEN ? 1 : 0) - b.forward) * (1 - Math.exp(-dt * 9));
    // Objects waiting to fall
    if (b.waiting && b.item && b.angle < OPEN * 0.6 && time >= b.next) {
      const o = b.item.clone(true);
      const n = b.waiting + b.falling.length;
      o.position.set(((n * 37) % 7 - 3) * 0.012, 1.62, -0.05);
      o.scale.setScalar(0.9);
      o.rotation.set(0.12, 0.4 + n * 1.7, ((n * 53) % 9 - 4) * 0.09);
      b.body.add(o);
      b.falling.push({ o, v: -0.2, spin: ((n * 29) % 5 - 2) * 0.9 });
      b.waiting -= 1;
      b.next = time + 0.16;
    }
    b.falling = b.falling.filter((f) => {
      f.v -= 7.5 * dt;
      f.o.position.y += f.v * dt;
      f.o.rotation.z += f.spin * dt;
      f.o.rotation.x += f.spin * 0.15 * dt;
      if (f.o.position.y > 0.42) return true;
      b.body.remove(f.o);
      b.hopSpeed -= 0.55; // the bin gives a little under the weight
      return false;
    });
    b.hopSpeed += (-b.hop * 420 - b.hopSpeed * 16) * dt;
    b.hop += b.hopSpeed * dt;
    return Math.abs(b.goal - b.angle) + Math.abs(b.speed) * 0.1 > 0.004 || Math.abs(b.hopSpeed) > 0.004 || Math.abs(b.hop) > 0.0005
      || b.falling.length > 0 || (b.waiting > 0 && b.item) || Math.abs((b.goal === OPEN ? 1 : 0) - b.forward) > 0.004;
  }

  function draw() {
    bins.forEach((b) => {
      b.lid.rotation.x = b.angle;
      b.body.position.z = b.forward * 0.14;
      b.body.rotation.y = b.turn + TURN * b.forward * 0.35;
      b.body.scale.set(1 - b.hop * 0.8, 1 + b.hop, 1 - b.hop * 0.8);
      b.body.scale.multiplyScalar(1 + b.forward * 0.06);
    });
    renderer.render(scene, camera);
    onFace?.(bins.map((b) => {
      const at = (x) => { v.set(x, 0.71, 0.25); b.body.localToWorld(v).project(camera); return [((v.x + 1) / 2) * canvas.clientWidth, ((1 - v.y) / 2) * canvas.clientHeight]; };
      const [x1, y1] = at(-0.2), [x2, y2] = at(0.2);
      return { x: x1, y: y1, size: x2 - x1, slope: Math.atan2(y2 - y1, x2 - x1) };
    }));
  }

  function tick(now) {
    const dt = Math.min(0.033, (now - last) / 1000 || 0.016);
    last = now;
    // Two half steps keep the springs steady when the device is slow
    const step = () => { time += dt / 2; return bins.map((b) => move(b, dt / 2)).some(Boolean); };
    step();
    const moving = step();
    draw();
    frame = moving ? requestAnimationFrame(tick) : 0;
  }

  function wake() {
    bins.forEach((b, i) => { b.goal = goalOf(i); });
    if (still) {
      bins.forEach((b) => { b.angle = b.goal; b.forward = b.goal === OPEN ? 1 : 0; b.waiting = 0; });
      draw();
    } else if (!frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
  }

  const api = {
    select(i) {
      chosen = i;
      if (i !== null) { bins[i].waiting = 1; bins[i].next = time + 0.1; }
      wake();
    },
    // One more object falls in the chosen bin
    toss() { if (chosen !== null && bins[chosen].waiting < 4) { bins[chosen].waiting += 1; wake(); } },
    hover(i) { if (i !== hovered) { hovered = i; wake(); } },
    resize() {
      const { clientWidth: w, clientHeight: h } = canvas;
      if (!w || !h) return;
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(w, h, false);
      columns = w < 640 ? Math.ceil(bins.length / 2) : bins.length;
      const rows = Math.ceil(bins.length / columns);
      bins.forEach((b, i) => {
        const row = Math.floor(i / columns), inRow = Math.min(columns, bins.length - row * columns);
        b.place.position.set((i % columns - (inRow - 1) / 2) * STEP_X, -row * STEP_Y, 0);
      });
      const wide = columns * STEP_X + 0.1, tall = TOP + 0.14 + (rows - 1) * STEP_Y;
      camera.aspect = w / h;
      const half = Math.tan((camera.fov * Math.PI) / 360);
      const distance = Math.max(tall / 2 / half, wide / 2 / half / camera.aspect) + 0.4;
      const middle = TOP - tall / 2;
      // Seen from the camera, every bin is turned by the same angle
      bins.forEach((b) => { b.turn = -Math.atan2(b.place.position.x, distance) - TURN; });
      camera.position.set(0, middle + distance * 0.2, distance);
      camera.lookAt(0, middle, 0);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      draw();
      onLayout?.(bins.map((b) => {
        const xs = [], ys = [];
        [-0.29, 0.29].forEach((x) => [0, 0.99].forEach((y) => [-0.25, 0.3].forEach((z) => {
          v.set(x, y, z).add(b.place.position).project(camera);
          xs.push(((v.x + 1) / 2) * w); ys.push(((1 - v.y) / 2) * h);
        })));
        const left = Math.min(...xs), top = Math.min(...ys);
        return { left, top, width: Math.max(...xs) - left, height: Math.max(...ys) - top };
      }));
    },
    dispose() {
      cancelAnimationFrame(frame);
      own.forEach((o) => o.dispose());
      env.dispose(); pmrem.dispose(); renderer.dispose();
    },
  };
  api.resize();
  return api;
}
