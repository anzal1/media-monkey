/*
 * stage.js: a small 2.5D stage on a plain 2D canvas.
 *
 * Every layer is painted once, in the coordinates it has on screen when the
 * camera is at rest, and given a depth z. Moving the camera then slides and
 * scales each layer by its own depth, which is what makes the parallax. Focus
 * works the same way: a layer blurs by how far it sits from the focus depth.
 * Nothing here needs a graphics card, so it renders on a free Actions runner.
 */
const W = 1080, H = 1920, PAD = 260, F = 1000;

function rng(seed) {
  let a = seed >>> 0;
  return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

/** Tileable paper: soft clouding, fine tooth lit from the upper left, a few fibres. */
function paperTile(seed = 7, size = 768) {
  const r = rng(seed), oct = [4, 16, 64, 256].map((n) => ({ n, v: Float32Array.from({ length: n * n }, () => r()) }));
  const at = (o, x, y) => {
    const fx = (x / size) * o.n, fy = (y / size) * o.n, x0 = Math.floor(fx), y0 = Math.floor(fy), u = fx - x0, v = fy - y0;
    const s = (t) => t * t * (3 - 2 * t), g = (i, j) => o.v[((j % o.n) * o.n) + (i % o.n)];
    const a = g(x0, y0), b = g(x0 + 1, y0), c = g(x0, y0 + 1), d = g(x0 + 1, y0 + 1);
    return (a + (b - a) * s(u)) * (1 - s(v)) + (c + (d - c) * s(u)) * s(v);
  };
  const hgt = new Float32Array(size * size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) hgt[y * size + x] = at(oct[0], x, y) * 0.5 + at(oct[1], x, y) * 0.3 + at(oct[2], x, y) * 0.35 + at(oct[3], x, y) * 0.55;
  const c = mk(size, size), g = c.getContext('2d'), im = g.createImageData(size, size);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const i = y * size + x, l = hgt[i] - hgt[((y + 2) % size) * size + ((x + 2) % size)];
    const v = 128 + l * 74 + (hgt[i] - 0.85) * 22 + (r() - 0.5) * 9;
    im.data.set([v, v, v, 255], i * 4);
  }
  g.putImageData(im, 0, 0);
  g.lineWidth = 0.8;
  for (let i = 0; i < 90; i++) {
    const x = r() * size, y = r() * size, a = r() * 6.28, l = 8 + r() * 26;
    g.strokeStyle = r() < 0.5 ? 'rgba(255,255,255,.16)' : 'rgba(0,0,0,.13)';
    g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * l * 0.5 + r() * 6, y + Math.sin(a) * l * 0.5, x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  return c;
}

/** Scissors do not cut ruler lines: long edges get facets a pixel or two off true. */
function cutPath(pts, { wob = 1.6, step = 90, seed = 1, close = true } = {}) {
  const r = rng(seed), p = new Path2D(); let first = true;
  const n = pts.length;
  for (let i = 0; i < (close ? n : n - 1); i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[(i + 1) % n], d = Math.hypot(bx - ax, by - ay), k = Math.max(1, Math.round(d / step));
    for (let j = 0; j < k; j++) {
      const t = j / k + (j ? (r() - 0.5) * 0.3 / k : 0), o = (r() - 0.5) * 2 * wob, nx = -(by - ay) / (d || 1), ny = (bx - ax) / (d || 1);
      const x = ax + (bx - ax) * t + nx * o, y = ay + (by - ay) * t + ny * o;
      first ? p.moveTo(x, y) : p.lineTo(x, y); first = false;
    }
  }
  if (close) p.closePath(); else p.lineTo(...pts[n - 1]);
  return p;
}
const ring = (cx, cy, rx, ry = rx, n = 40, a0 = 0, a1 = Math.PI * 2) => Array.from({ length: n }, (_, i) => { const a = a0 + ((a1 - a0) * i) / n; return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]; });
const rect = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];

/** One sheet of card: shadow under it, tooth on it, a pale cut edge on the lit side. */
function card(g, path, color, { tile, shadow = null, edge = 'rgba(255,255,255,.5)', edgeW = 3, dark = 'rgba(0,0,0,.28)', tooth = 0.55, light = [-1, -1], shade = null, rule = 'nonzero' } = {}) {
  if (shadow) {
    g.save(); g.shadowColor = shadow.color || 'rgba(0,0,0,.45)'; g.shadowBlur = shadow.blur; g.shadowOffsetX = shadow.x; g.shadowOffsetY = shadow.y;
    g.fillStyle = color; g.fill(path, rule);
    // a tighter contact shadow, so the sheet sits on something
    g.shadowBlur = shadow.blur * 0.28; g.shadowOffsetX = shadow.x * 0.35; g.shadowOffsetY = shadow.y * 0.35; g.fill(path, rule); g.restore();
  }
  g.save(); g.fillStyle = color; g.fill(path, rule); g.clip(path, rule);
  if (shade) { g.fillStyle = shade; g.fillRect(-PAD, -PAD, W + 2 * PAD, H + 2 * PAD); }
  if (tile) { g.globalCompositeOperation = 'overlay'; g.globalAlpha = tooth; g.fillStyle = g.createPattern(tile, 'repeat'); g.fillRect(-PAD, -PAD, W + 2 * PAD, H + 2 * PAD); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; }
  g.lineJoin = 'round';
  g.save(); g.translate(light[0] * edgeW * -0.35, light[1] * edgeW * -0.35); g.strokeStyle = dark; g.lineWidth = edgeW * 1.6; g.translate(light[0] * edgeW * 0.9, light[1] * edgeW * 0.9); g.stroke(path); g.restore();
  g.save(); g.translate(light[0] * edgeW * -0.5, light[1] * edgeW * -0.5); g.strokeStyle = edge; g.lineWidth = edgeW; g.stroke(path); g.restore();
  g.restore();
}

class Stage {
  constructor({ bg = '#000', focus = 1500, aperture = 0, cam = {}, grain = 0.05, vignette = 0.35 } = {}) {
    this.layers = []; this.bg = bg; this.focus = focus; this.aperture = aperture; this.cam = { x: 0, y: 0, z: 0, ...cam }; this.grain = grain; this.vignette = vignette;
  }
  add(z, draw, o = {}) {
    const c = mk(W + 2 * PAD, H + 2 * PAD), g = c.getContext('2d'); g.translate(PAD, PAD); draw(g);
    this.layers.push({ z, c, ...o }); return this;
  }
  /** A surface that runs in depth (floor, side wall): redrawn for each camera, corners given as [x, y, z]. */
  live(z, draw, o = {}) { this.layers.push({ z, live: draw, ...o }); return this; }
  proj(z0) { const { x, y, z } = this.cam; return (px, py, pz) => { const d = pz - z; return [W / 2 + ((px - W / 2) * z0 - x * F) / d, H / 2 + ((py - H / 2) * z0 - y * F) / d]; }; }
  /** Text and captions: always sharp, still carried by the camera at their depth. */
  render(out) {
    const g = out.getContext('2d'), { x: cx, y: cy, z: cz } = this.cam;
    g.fillStyle = this.bg; g.fillRect(0, 0, W, H);
    for (const l of [...this.layers].sort((a, b) => b.z - a.z)) {
      if (l.live) { g.save(); l.live(g, this.proj(l.z0 || 1400)); g.restore(); continue; }
      const d = l.z - cz; if (d < 60) continue;
      const s = l.z / d, px = (cx * F) / d, py = (cy * F) / d;
      const blur = l.sharp ? 0 : Math.min(38, this.aperture * Math.abs(1000 / d - 1000 / this.focus));
      g.save(); g.globalCompositeOperation = l.blend || 'source-over'; g.globalAlpha = l.alpha ?? 1;
      if (blur > 0.5) g.filter = `blur(${blur.toFixed(2)}px)`;
      g.translate(W / 2 - px, H / 2 - py); g.scale(s, s); g.drawImage(l.c, -W / 2 - PAD, -H / 2 - PAD); g.restore();
    }
    if (this.vignette) { const v = g.createRadialGradient(W / 2, H * 0.46, H * 0.28, W / 2, H * 0.5, H * 0.72); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, `rgba(0,0,0,${this.vignette})`); g.fillStyle = v; g.fillRect(0, 0, W, H); }
    if (this.grain) {
      const r = rng(99), n = mk(W / 2, H / 2), q = n.getContext('2d'), im = q.createImageData(n.width, n.height);
      for (let i = 0; i < im.data.length; i += 4) { const v = r() * 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
      q.putImageData(im, 0, 0); g.save(); g.globalCompositeOperation = 'overlay'; g.globalAlpha = this.grain * 2; g.drawImage(n, 0, 0, W, H); g.restore();
    }
  }
}

/** The areas Instagram and Shorts cover, drawn on top for checking only. */
function zones(out) {
  const g = out.getContext('2d'); g.fillStyle = 'rgba(0,90,255,.22)';
  g.fillRect(0, 0, W, 288); g.fillRect(0, 1248, W, H - 1248); g.fillRect(0, 288, 65, 960); g.fillRect(888, 288, 192, 960);
}
