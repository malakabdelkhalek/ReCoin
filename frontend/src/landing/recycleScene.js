/**
 * The 3D scene of the landing page: a box full of recyclables breaks into flakes and the flakes become a Coin.
 *
 * createRecycleScene(canvas) returns a promise of { setProgress(0..1), setPointer(x, y), resize, start, stop, still, dispose }.
 */
import * as THREE from "three";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { MeshSurfaceSampler } from "three/examples/jsm/math/MeshSurfaceSampler.js";
import createRenderer from "../bins/createRenderer";
import loadModels from "../bins/loadModels";

// What is in the box: node of recoin.glb, position, rotation, size
const THINGS = [
  ["Cardboard", [0, -1.62, 0], [0, 0.42, 0], 5.6],
  ["Plastic", [-0.42, -0.62, -0.16], [0.05, 0.3, 0.2], 5.2],
  ["Glass", [0.32, -0.66, -0.28], [-0.05, 0, -0.16], 5.2],
  ["Oil", [0.02, -0.72, 0.14], [0.08, -0.5, 0.06], 4.6],
  ["Textile", [0.66, -1.02, 0.28], [0.16, 0.5, -0.3], 4.6],
  ["Aluminium", [-1.12, -1.62, 0.95], [0, 0.4, 0], 4.6],
  ["Electronics", [0.72, -1.62, 1.12], [-0.12, -0.2, 0], 4.2],
];
const BRASS = new THREE.Color("#e3a72f");
const COIN_RADIUS = 1.3;
const COIN_DEPTH = 0.2;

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

function pointOnCoin(rand, out) {
  const a = rand() * Math.PI * 2;
  if (rand() < 0.2) return out.set(Math.cos(a) * COIN_RADIUS, Math.sin(a) * COIN_RADIUS, (rand() - 0.5) * COIN_DEPTH);
  const r = Math.sqrt(rand()) * COIN_RADIUS;
  return out.set(Math.cos(a) * r, Math.sin(a) * r, (rand() < 0.5 ? -1 : 1) * COIN_DEPTH / 2);
}

export async function createRecycleScene(canvas, { flakes = 900, mirror = false } = {}) {
  const renderer = createRenderer(canvas); // first: no need to download the models if it fails
  const models = await loadModels();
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

  // ---------- the things to recycle ----------
  const things = new THREE.Group();
  const meshes = [];
  THINGS.forEach(([name, position, rotation, size]) => {
    const o = models.getObjectByName(name).clone(true);
    o.position.set(...position); o.rotation.set(...rotation); o.scale.setScalar(size);
    o.userData.size = size;
    things.add(o);
  });
  things.position.y = 0.28;
  rig.add(things);
  things.updateMatrixWorld(true);
  things.traverse((o) => o.isMesh && meshes.push(o));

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
  // A random point on one of the things, with the colour of its material
  const samplers = meshes.map((o) => {
    o.geometry.computeBoundingBox();
    const d = o.geometry.boundingBox.getSize(new THREE.Vector3()).multiplyScalar(o.getWorldScale(new THREE.Vector3()).x);
    const sampler = new MeshSurfaceSampler(o).build();
    sampler.randomFunction = rand;
    return { o, sampler, color: o.material.color.clone(), weight: d.x * d.y + d.y * d.z + d.x * d.z };
  });
  // The light is set for the metal of the Coin: too strong for plain colours
  meshes.forEach((o) => { o.material = o.material.clone(); o.material.color.multiplyScalar(0.5); });
  const total = samplers.reduce((sum, x) => sum + x.weight, 0);
  function pointOnThings() {
    let pick = rand() * total, k = 0;
    while (k < samplers.length - 1 && (pick -= samplers[k].weight) > 0) k++;
    const from = new THREE.Vector3();
    samplers[k].sampler.sample(from);
    return { from: from.applyMatrix4(samplers[k].o.matrixWorld), color: samplers[k].color };
  }
  const flakeMaterial = new THREE.MeshPhysicalMaterial({
    roughness: 0.22, metalness: 0.15, clearcoat: 0.7, flatShading: true, envMapIntensity: 1.3,
  });
  const mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.085, 0.085, 0.014, 3), flakeMaterial, flakes);
  mesh.frustumCulled = false;
  const data = Array.from({ length: flakes }, () => ({
    ...pointOnThings(),
    to: pointOnCoin(rand, new THREE.Vector3()),
    out: new THREE.Vector3(rand() - 0.5, (rand() - 0.5) * 0.9, rand() - 0.5).normalize().multiplyScalar(0.7 + rand() * 1.5),
    axis: new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).normalize(),
    spin: 3 + rand() * 9, delay: rand() * 0.16, size: 0.55 + rand() * 0.9,
  }));
  rig.add(mesh);

  const v = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  const m = new THREE.Matrix4(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0);

  let target = 0, progress = 0, pointerX = 0, pointerY = 0, tiltX = 0, tiltY = 0;
  let frame = 0, last = 0, time = 0, baseX = 0, baseY = 0, baseScale = 1;

  function pose() {
    const p = progress;
    // The things shrink one after the other while flakes take their place
    things.children.forEach((o, i) => {
      const left = 1 - smooth(0.1 + i * 0.012, 0.18 + i * 0.012, p);
      o.visible = left > 0.01;
      o.scale.setScalar(o.userData.size * Math.max(0.001, left));
    });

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
      tiltY * 0.25 + 0.06 + 0.22 * (1 - turn),
      tiltX * 0.5 + (1 - turn) * (Math.sin(time * 0.35) * 0.18 - 0.3) + turn * (Math.PI * 2 - 0.35) + Math.sin(time * 0.6) * 0.18 * turn,
      -0.05 * (1 - smooth(0.5, 0.8, p))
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
      meshes.forEach((o) => o.material.dispose());
      [coin, mesh].forEach((o) => { // the models of the things are shared with other pages
        o.geometry.dispose();
        [].concat(o.material).forEach((mat) => { mat.bumpMap?.dispose(); mat.dispose(); });
      });
      env.dispose(); pmrem.dispose(); renderer.dispose();
    },
  };
  api.resize();
  return api;
}
