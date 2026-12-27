// Draws the street of the home page. The pictures come from tools/blender/street
export const LAST = 4; // steps 0 (the mess) to 4 (clean)
export const COINS = [0, 15, 30, 50, 50]; // the counter at each step: 50 is the price of a coffee on the café's menu

const WIDTH = 2400, HEIGHT = 1080; // of the five pictures
const TRUCK = { y: 690, width: 610, height: 300 }; // where it drives, and its size, in the same pixels
const ROOFS = 0.37; // the sky ends here
const SKY = [[185, 178, 168], [176, 180, 183], [166, 181, 195], [151, 180, 206], [144, 179, 208]]; // top row of each picture
const FOCUS = [0.36, 0.66, 0.4, 0.66, 0.84]; // the part of the street to look at on a phone, at each step

// The other pictures of the home page: one per material and per role, and the beach
export const scene = (name) => `${process.env.PUBLIC_URL}/models/street/${name}.webp`;

const mix = (a, b, t) => a + (b - a) * t;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const smooth = (t) => t * t * (3 - 2 * t);
const ready = (image) => image && image.complete && image.naturalWidth > 0;
const sky = (i, alpha = 1) => `rgba(${SKY[i].join(",")},${alpha})`;

// The first picture, then the others once it is there
export function loadStreet(onLoad) {
  let alive = true;
  const steps = [], trucks = [];
  const load = (list, i, name) => {
    const image = new Image();
    image.onload = () => { if (!alive) return; if (list === steps && i === 0) rest(); onLoad(); };
    image.src = scene(`${name}${i}`);
    list[i] = image;
  };
  const rest = () => {
    for (let i = 1; i <= LAST; i += 1) load(steps, i, "step");
    for (let i = 0; i < 3; i += 1) load(trucks, i, "truck");
  };
  load(steps, 0, "step");
  return { steps, trucks, layer: document.createElement("canvas"), stop: () => { alive = false; } };
}

// The street stands on the bottom of the window. On a tall window the sky goes on above it
function place(w, h, focus) {
  const wide = w > h * 1.3;
  const scale = wide ? Math.max(w / WIDTH, (h * 1.07) / HEIGHT) : Math.max(w, Math.min(h * 1.12, w * 2.3)) / 1920;
  const centre = wide ? WIDTH / 2 : 240 + focus * 1920;
  return { scale, x: clamp(w / 2 - centre * scale, w - WIDTH * scale, 0), y: h - (HEIGHT - (wide ? 76 : 26)) * scale };
}

function paint(g, pictures, step, p, w) {
  g.fillStyle = sky(step);
  g.fillRect(0, 0, w, Math.max(0, p.y) + 2);
  if (!ready(pictures.steps[step])) return;
  g.drawImage(pictures.steps[step], p.x, p.y, WIDTH * p.scale, HEIGHT * p.scale);
  if (p.y > 0) {
    const fade = g.createLinearGradient(0, p.y, 0, p.y + 60 * p.scale);
    fade.addColorStop(0, sky(step)); fade.addColorStop(1, sky(step, 0));
    g.fillStyle = fade;
    g.fillRect(0, p.y, w, 60 * p.scale);
  }
}

export function drawStreet(g, pictures, at, w, h) {
  const { canvas } = g, ratio = canvas.width / w, { layer } = pictures;
  const step = Math.min(LAST, Math.floor(at)), t = at - step;
  const p = place(w, h, mix(FOCUS[step], FOCUS[Math.min(LAST, step + 1)], smooth(t)));
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  paint(g, pictures, step, p, w);
  if (!t || !ready(pictures.steps[step + 1])) return;

  if (layer.width !== canvas.width || layer.height !== canvas.height) { layer.width = canvas.width; layer.height = canvas.height; }
  const l = layer.getContext("2d");
  const keep = (x0, y0, x1, y1) => { // keeps the side of x0, y0 and fades out towards x1, y1
    const mask = l.createLinearGradient(x0, y0, x1, y1);
    mask.addColorStop(0, "#000"); mask.addColorStop(1, "rgba(0,0,0,0)");
    l.fillStyle = mask;
    l.fillRect(0, 0, w, h);
  };
  const nextStep = (alpha, masks) => { // a part of the next picture, over this one
    l.setTransform(ratio, 0, 0, ratio, 0, 0);
    l.globalCompositeOperation = "source-over";
    l.clearRect(0, 0, w, h);
    paint(l, pictures, step + 1, p, w);
    l.globalCompositeOperation = "destination-in";
    masks();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalAlpha = alpha;
    g.drawImage(layer, 0, 0);
    g.globalAlpha = 1;
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
  };

  // The sky changes everywhere at once. From the roofs down, the street changes behind the truck
  const size = TRUCK.width * p.scale, x = mix(-size, w + size * 0.1, t);
  const roofs = p.y + HEIGHT * ROOFS * p.scale, sky0 = roofs - 90 * p.scale, edge = x + size * 0.42;
  nextStep(smooth(t), () => keep(0, sky0, 0, roofs));
  nextStep(1, () => { keep(edge - Math.max(60, w * 0.09), 0, edge, 0); keep(0, roofs, 0, sky0); });
  const truck = pictures.trucks[Math.min(2, step)]; // cans, clothes, then boxes
  if (ready(truck)) g.drawImage(truck, x, p.y + (TRUCK.y + Math.sin(x / (22 * p.scale)) * 0.9) * p.scale, size, TRUCK.height * p.scale);
}
