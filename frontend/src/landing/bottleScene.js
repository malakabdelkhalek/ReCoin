/**
 * The 3D scene of the landing page: a plastic bottle breaks into flakes
 * (that is how PET is really recycled) and the flakes become a Coin.
 *
 * createBottleScene(canvas) returns { setProgress(0..1), setPointer(x, y), resize, start, stop, dispose }.
 */
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

const PROFILE = [ // radius, height: the outline of the bottle, from the base to the neck
  [0.001, -1.62], [0.4, -1.7], [0.55, -1.64], [0.6, -1.5], [0.6, -1.1], [0.555, -1.04], [0.6, -0.98],
  [0.6, -0.72], [0.555, -0.66], [0.6, -0.6], [0.6, 0.42], [0.555, 0.48], [0.6, 0.54], [0.59, 0.74],
  [0.52, 0.98], [0.39, 1.2], [0.27, 1.36], [0.22, 1.44], [0.22, 1.52], [0.26, 1.53], [0.26, 1.57], [0.21, 1.58],
  [0.21, 1.72],
];
const PLASTICS = ["#cfe8ff", "#8cc4ff", "#4f97f0", "#a8c3d2", "#6fd0a2", "#7fb8e8"];
const BRASS = new THREE.Color("#e3a72f");
const COIN_RADIUS = 1.3;
const COIN_DEPTH = 0.2;
const CLEAR = 0.17; // opacity of the plastic

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

// Small deterministic random generator: the scene looks the same on every visit
function randomizer(seed) {
  let s = seed;
  return () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
}

function canvasTexture(width, height, draw) {
  const c = document.createElement("canvas");
  c.width = width; c.height = height;
  draw(c.getContext("2d"), width, height);
  const t = new THREE.CanvasTexture(c);
  t.anisotropy = 8;
  return t;
}

function coinFace(flip) {
  // Grey-scale relief: white is raised, black is sunk
  return canvasTexture(1024, 1024, (g, w) => {
    g.fillStyle = "#555"; g.fillRect(0, 0, w, w);
    g.translate(w / 2, w / 2);
    if (flip) g.scale(-1, 1);
    g.strokeStyle = "#ddd"; g.lineWidth = 46;
    g.beginPath(); g.arc(0, 0, 478, 0, 7); g.stroke();
    g.fillStyle = "#ddd";
    for (let i = 0; i < 60; i++) {
      g.save(); g.rotate((i / 60) * Math.PI * 2); g.beginPath(); g.arc(0, -418, 7, 0, 7); g.fill(); g.restore();
    }
    g.font = "800 430px 'Archivo Variable', Arial, sans-serif";
    g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText("R", 0, 26);
  });
}

function label() {
  return canvasTexture(2048, 512, (g, w, h) => {
    g.fillStyle = "#16191b"; g.fillRect(0, 0, w, h);
    g.fillStyle = "#e3a72f"; g.fillRect(0, h - 56, w, 26);
    g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "middle";
    g.font = "800 190px 'Archivo Variable', Arial, sans-serif";
    [0.25, 0.75].forEach((x) => g.fillText("ReCoin", w * x, h * 0.46));
  });
}

// A random point on the surface of the bottle
function pointOnBottle(rand, out) {
  const y = -1.66 + rand() * 3.36;
  let r = 0.2;
  for (let i = 1; i < PROFILE.length; i++) {
    const [r0, y0] = PROFILE[i - 1], [r1, y1] = PROFILE[i];
    if (y >= y0 && y <= y1 && y1 > y0) { r = r0 + ((y - y0) / (y1 - y0)) * (r1 - r0); break; }
  }
  if (r < 0.3 && rand() < 0.5) return pointOnBottle(rand, out); // fewer flakes on the thin neck
  const a = rand() * Math.PI * 2;
  return out.set(Math.cos(a) * r, y, Math.sin(a) * r);
}

function pointOnCoin(rand, out) {
  const a = rand() * Math.PI * 2;
  if (rand() < 0.2) return out.set(Math.cos(a) * COIN_RADIUS, Math.sin(a) * COIN_RADIUS, (rand() - 0.5) * COIN_DEPTH);
  const r = Math.sqrt(rand()) * COIN_RADIUS;
  return out.set(Math.cos(a) * r, Math.sin(a) * r, (rand() < 0.5 ? -1 : 1) * COIN_DEPTH / 2);
}

export function createBottleScene(canvas, { flakes = 900, mirror = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.03).texture;
  scene.environment = env;
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
  const key = new THREE.DirectionalLight("#fff4dc", 2.2);
  key.position.set(3, 5, 6);
  scene.add(key);
  const front = new THREE.DirectionalLight("#fff1cf", 0.7);
  front.position.set(-2.5, 1.5, 8);
  scene.add(front);

  const rig = new THREE.Group();
  scene.add(rig);

  // ---------- the bottle ----------
  const bottle = new THREE.Group();
  const points = PROFILE.map(([r, y]) => new THREE.Vector2(r, y));
  const plastic = new THREE.MeshPhysicalMaterial({
    color: "#cfe9ff", roughness: 0.06, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.05,
    transparent: true, opacity: CLEAR, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1.7,
  });
  // Edge colour of the plastic: set --rim in landing.css to suit the background
  const rim = getComputedStyle(canvas).getPropertyValue("--rim").trim() || "#46718a";
  const shell = new THREE.LatheGeometry(points, 72);
  bottle.add(new THREE.Mesh(shell, plastic));
  // Clear plastic is mostly visible at its edges: brighten the surface where it turns away
  const shine = new THREE.ShaderMaterial({
    uniforms: { strength: { value: 1 }, rim: { value: new THREE.Color(rim).convertLinearToSRGB() } }, transparent: true, depthWrite: false,
    side: THREE.DoubleSide,
    vertexShader: `varying vec3 n; varying vec3 e;
      void main() { vec4 p = modelViewMatrix * vec4(position, 1.0); n = normalMatrix * normal; e = -p.xyz; gl_Position = projectionMatrix * p; }`,
    fragmentShader: `uniform float strength; uniform vec3 rim; varying vec3 n; varying vec3 e;
      void main() { float f = pow(1.0 - abs(dot(normalize(n), normalize(e))), 2.6);
        gl_FragColor = vec4(rim, f * 0.9 * strength); }`,
  });
  bottle.add(new THREE.Mesh(shell, shine));
  const labelMaterial = new THREE.MeshStandardMaterial({ map: label(), roughness: 0.45, transparent: true });
  labelMaterial.map.colorSpace = THREE.SRGBColorSpace;
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.61, 0.61, 0.86, 72, 1, true), labelMaterial);
  band.position.y = -0.09;
  band.rotation.y = -Math.PI / 2; // the name faces the reader
  bottle.add(band);
  const capMaterial = new THREE.MeshStandardMaterial({ color: "#2f6fe0", roughness: 0.4, transparent: true });
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.24, 40), capMaterial);
  bottle.add(cap);
  rig.add(bottle);

  // ---------- the Coin ----------
  const metal = { color: BRASS, metalness: 1, roughness: 0.34, envMapIntensity: 1.9 };
  const edge = new THREE.MeshStandardMaterial({
    ...metal, bumpScale: 3,
    bumpMap: canvasTexture(2048, 8, (g, w, h) => {
      g.fillStyle = "#000"; g.fillRect(0, 0, w, h); g.fillStyle = "#fff";
      for (let x = 0; x < w; x += 16) g.fillRect(x, 0, 8, h);
    }),
  });
  const face = (flip) => new THREE.MeshStandardMaterial({ ...metal, bumpMap: coinFace(flip), bumpScale: 9 });
  const coin = new THREE.Mesh(
    new THREE.CylinderGeometry(COIN_RADIUS, COIN_RADIUS, COIN_DEPTH, 128), [edge, face(false), face(false)]
  );
  coin.geometry.rotateX(Math.PI / 2);
  coin.geometry.rotateZ(Math.PI / 2);
  rig.add(coin);

  // ---------- the flakes ----------
  const rand = randomizer(20261222);
  const flakeMaterial = new THREE.MeshPhysicalMaterial({
    roughness: 0.22, metalness: 0.15, clearcoat: 0.7, flatShading: true, envMapIntensity: 1.3,
  });
  const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.085, 0.085, 0.014, 3), flakeMaterial, flakes);
  mesh.frustumCulled = false;
  const data = Array.from({ length: flakes }, () => ({
    from: pointOnBottle(rand, new THREE.Vector3()),
    to: pointOnCoin(rand, new THREE.Vector3()),
    out: new THREE.Vector3(rand() - 0.5, (rand() - 0.5) * 0.9, rand() - 0.5).normalize().multiplyScalar(0.7 + rand() * 1.5),
    axis: new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize(),
    spin: 3 + rand() * 9, delay: rand() * 0.16, size: 0.55 + rand() * 0.9,
    color: new THREE.Color(PLASTICS[Math.floor(rand() * PLASTICS.length)]),
  }));
  rig.add(mesh);

  const v = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  const m = new THREE.Matrix4(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);

  let target = 0, progress = 0, pointerX = 0, pointerY = 0, tiltX = 0, tiltY = 0;
  let frame = 0, last = 0, time = 0, baseX = 0, baseY = 0, baseScale = 1;

  function pose() {
    const p = progress;
    // Bottle: whole at the start, gone once the flakes have taken its place
    const whole = 1 - smooth(0.13, 0.24, p);
    bottle.visible = whole > 0.01;
    plastic.opacity = CLEAR * whole;
    shine.uniforms.strength.value = whole;
    labelMaterial.opacity = whole;
    capMaterial.opacity = 1 - smooth(0.2, 0.32, p);
    const off = smooth(0.05, 0.3, p);
    cap.position.set(off * 0.9, 1.68 + Math.sin(off * Math.PI) * 0.7 - off * 0.2, off * 0.3);
    cap.rotation.set(off * 2.4, 0, -off * 3.2);

    // Flakes
    const grow = smooth(0.1, 0.2, p) * (1 - smooth(0.76, 0.84, p));
    mesh.visible = grow > 0.01;
    if (mesh.visible) {
      const gold = smooth(0.45, 0.72, p);
      data.forEach((f, i) => {
        const t = smooth(0.16 + f.delay, 0.58 + f.delay, p);
        const open = Math.sin(t * Math.PI);
        v.lerpVectors(f.from, f.to, t).addScaledVector(f.out, open);
        v.applyAxisAngle(up, t * Math.PI * 2);
        v.y += Math.sin(time * 0.9 + i) * 0.05 * open;
        q.setFromAxisAngle(f.axis, f.spin * t + time * 0.5 * open + i);
        s.setScalar(f.size * grow);
        mesh.setMatrixAt(i, m.compose(v, q, s));
        mesh.setColorAt(i, c.copy(f.color).lerp(BRASS, gold));
      });
      mesh.instanceMatrix.needsUpdate = true;
      mesh.instanceColor.needsUpdate = true;
      flakeMaterial.metalness = 0.15 + gold * 0.75;
    }

    // Coin: closes around the flakes, then turns to face the reader
    const minted = smooth(0.72, 0.82, p);
    coin.visible = minted > 0.01;
    coin.scale.setScalar(0.86 + 0.14 * minted);
    coin.scale.z = minted;

    const turn = smooth(0.72, 1, p);
    rig.position.set(baseX, baseY + Math.sin(time * 0.8) * 0.04, 0);
    rig.scale.setScalar(baseScale);
    rig.rotation.set(
      tiltY * 0.25 + 0.06,
      tiltX * 0.5 + (1 - turn) * (Math.sin(time * 0.35) * 0.18 - 0.3) + turn * (Math.PI * 2 - 0.35) + Math.sin(time * 0.6) * 0.18 * turn,
      -0.16 * (1 - smooth(0.5, 0.8, p))
    );
  }

  function draw(now) {
    const dt = Math.min(0.05, (now - last) / 1000 || 0);
    last = now;
    time += dt;
    const ease = 1 - Math.exp(-dt * 7);
    progress += (target - progress) * ease;
    tiltX += (pointerX - tiltX) * ease;
    tiltY += (pointerY - tiltY) * ease;
    pose();
    renderer.render(scene, camera);
  }

  const loop = (now) => { draw(now); frame = requestAnimationFrame(loop); };

  const api = {
    setProgress(p) { target = clamp01(p); },
    setPointer(x, y) { pointerX = x; pointerY = y; },
    resize() {
      const { clientWidth: w, clientHeight: h } = canvas;
      if (!w || !h) return;
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(w, h, false);
      camera.aspect = w / h;
      camera.position.set(0, 0, 9);
      camera.updateProjectionMatrix();
      // Wide screens: object on the right, text on the left (the opposite for Arabic script). Phones: object above the text.
      const wide = w > 860;
      const halfWidth = Math.tan((15 * Math.PI) / 180) * 9 * camera.aspect;
      baseX = wide ? halfWidth * 0.45 * (mirror ? -1 : 1) : 0;
      baseY = wide ? -0.12 : 0.85;
      baseScale = wide ? 1.02 : 0.58;
    },
    start() { if (!frame) { last = performance.now(); frame = requestAnimationFrame(loop); } },
    stop() { cancelAnimationFrame(frame); frame = 0; },
    // One still picture, without animation
    still(p) { target = progress = p; pose(); renderer.render(scene, camera); },
    dispose() {
      api.stop();
      scene.traverse((o) => {
        o.geometry?.dispose();
        [].concat(o.material || []).forEach((mat) => { mat.map?.dispose(); mat.bumpMap?.dispose(); mat.dispose(); });
      });
      env.dispose(); pmrem.dispose(); renderer.dispose();
    },
  };
  api.resize();
  return api;
}
