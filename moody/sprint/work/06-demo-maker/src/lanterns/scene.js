/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/** V80's drawing: everything on screen as a function of the film's time. */
const SECONDS = 16.5;
const W = 1080;
const H = 1920;
const SHORE = 1140;
const root = document.documentElement;
const canvas = document.getElementById('scene').getContext('2d');
const upper = new OffscreenCanvas(W, SHORE);
const sky = upper.getContext('2d');

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const smooth = (a, b, v) => { const x = clamp((v - a) / (b - a)); return x * x * (3 - 2 * x); };
const random = (seed) => { const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

/** Piecewise interpolation through `[x, value]` pairs, each value a number or a list of numbers. */
function through(pairs, x) {
  if (x <= pairs[0][0]) return pairs[0][1];
  for (let i = 1; i < pairs.length; i++) {
    const [b, vb] = pairs[i];
    if (x <= b) {
      const [a, va] = pairs[i - 1];
      const k = (x - a) / (b - a);
      return Array.isArray(va) ? va.map((v, j) => v + (vb[j] - v) * k) : va + (vb - va) * k;
    }
  }
  return pairs[pairs.length - 1][1];
}
const rgb = (c, alpha = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${alpha})`;

/** The hour of the day at film time `t`: night, run back to noon, then noon to night. */
function hourAt(t) {
  if (t < 2.4) return 22;
  if (t < 3.8) return 22 - 10 * smooth(2.4, 3.8, t);
  return through([[3.8, 12], [4.9, 13], [6.8, 17.6], [8.2, 18.6], [9.8, 19.9], [12, 21], [14, 22]], t);
}

/** Seconds since the first lantern was let go; negative before, and run backward with the hour. */
function lanternClock(t) {
  if (t < 2.4) return 8 + t * 1.5;
  if (t < 3.8) return 11.6 - 13.1 * smooth(2.4, 3.8, t);
  if (t < 9.95) return -1.5;
  return (t - 9.95) * (1 + 1.1 * smooth(10.4, 12.5, t));
}

const TOP = [[12, [62, 139, 219]], [16.5, [86, 132, 196]], [18, [92, 92, 160]], [19, [62, 50, 118]], [20.2, [26, 24, 74]], [22, [9, 12, 44]]];
const MID = [[12, [138, 196, 238]], [16.5, [220, 188, 172]], [18, [244, 144, 112]], [19, [190, 90, 130]], [20.2, [72, 50, 112]], [22, [30, 30, 84]]];
const LOW = [[12, [214, 238, 246]], [16.5, [255, 220, 150]], [18, [255, 170, 84]], [19, [246, 126, 100]], [20.2, [142, 82, 128]], [22, [74, 62, 118]]];
const FAR = [[12, [112, 154, 186]], [17, [150, 116, 140]], [19, [108, 62, 112]], [20.2, [46, 38, 86]], [22, [24, 26, 66]]];
const NEAR = [[12, [62, 112, 92]], [17, [96, 74, 92]], [19, [62, 38, 76]], [20.2, [27, 24, 56]], [22, [13, 15, 40]]];
const WALL = [[12, [244, 232, 208]], [17, [236, 176, 138]], [19, [132, 84, 112]], [20.2, [60, 48, 88]], [22, [38, 34, 72]]];
const ROOF = [[12, [188, 82, 64]], [17, [150, 62, 66]], [19, [82, 38, 68]], [20.2, [34, 26, 56]], [22, [20, 18, 44]]];

/** A soft round light. */
function glow(c, x, y, r, color, alpha) {
  if (alpha <= 0.003) return;
  const g = c.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, rgb(color, alpha));
  g.addColorStop(1, rgb(color, 0));
  c.fillStyle = g;
  c.fillRect(x - r, y - r, r * 2, r * 2);
}

/** A mountain ridge across the frame, from a few sines. */
function ridge(c, base, height, seed, color) {
  c.fillStyle = color;
  c.beginPath();
  c.moveTo(0, SHORE);
  for (let x = 0; x <= W; x += 12) {
    const n = 0.55 * Math.sin(x * 0.0058 + seed) + 0.3 * Math.sin(x * 0.0137 + seed * 3) + 0.15 * Math.sin(x * 0.033 + seed * 7);
    c.lineTo(x, base - height * (0.5 + 0.5 * n));
  }
  c.lineTo(W, SHORE);
  c.fill();
}

const HOUSES = Array.from({ length: 13 }, (_, i) => ({
  x: -30 + i * 88 + random(i) * 22,
  w: 96 + random(i + 20) * 52,
  h: 92 + random(i + 40) * 96 + (i === 3 || i === 9 ? 76 : 0),
  lit: 18.1 + random(i + 60) * 1.7,
}));

/** One house with a curved roof; its windows come on at its own hour. */
function house(c, { x, w, h, lit }, hour) {
  const y = SHORE - 6 - h;
  const on = smooth(lit, lit + 0.12, hour);
  c.fillStyle = rgb(through(WALL, hour));
  c.fillRect(x, y, w, h + 6);
  c.fillStyle = rgb(through(ROOF, hour));
  c.beginPath();
  c.moveTo(x - 16, y + 6);
  c.quadraticCurveTo(x + w * 0.2, y - 8, x + w / 2, y - 36);
  c.quadraticCurveTo(x + w * 0.8, y - 8, x + w + 16, y + 6);
  c.fill();
  for (let row = 0; row < Math.floor((h - 12) / 52); row++) {
    for (const column of [0.18, 0.58]) {
      const wx = x + w * column;
      const wy = y + 20 + row * 52;
      glow(c, wx + w * 0.12, wy + 15, 60, [255, 176, 72], on * 0.55);
      c.fillStyle = on > 0 ? rgb([60 + 195 * on, 62 + 152 * on, 90 + 24 * on]) : rgb([70, 92, 120], 0.55);
      c.fillRect(wx, wy, w * 0.24, 30);
    }
  }
}

const LANTERNS = Array.from({ length: 150 }, (_, i) => {
  const depth = i < 6 ? 0.75 + random(i + 1) * 0.25 : random(i + 1) ** 2 * 0.7;
  return {
    born: i === 0 ? 0 : 0.35 + random(i + 2) * 7.5 * (i < 6 ? 0.6 : 1),
    x: i < 6 ? [520, 150, 900, 300, 780, 1000][i] : random(i + 3) * W,
    y: i === 0 ? 1500 : SHORE - 40 - random(i + 4) * 90 + (i < 6 ? 300 : 0),
    depth,
    speed: 70 + depth * 120 + random(i + 5) * 40,
  };
});

/** A paper lantern: a light around it, a rounded shade, and its flame low inside. */
function lantern(c, x, y, size, alpha, flicker) {
  if (alpha <= 0) return;
  glow(c, x, y, size * 2.1, [255, 140, 50], 0.34 * alpha * flicker);
  c.save();
  c.translate(x, y);
  c.globalAlpha = alpha;
  const g = c.createRadialGradient(0, size * 0.35, size * 0.05, 0, size * 0.1, size * 0.95);
  g.addColorStop(0, '#fff6cf');
  g.addColorStop(0.35, '#ffc65a');
  g.addColorStop(1, '#d9522c');
  c.fillStyle = g;
  c.beginPath();
  c.moveTo(-size * 0.34, size * 0.55);
  c.bezierCurveTo(-size * 0.66, -size * 0.1, -size * 0.5, -size * 0.66, 0, -size * 0.66);
  c.bezierCurveTo(size * 0.5, -size * 0.66, size * 0.66, -size * 0.1, size * 0.34, size * 0.55);
  c.fill();
  c.fillStyle = 'rgba(70, 20, 20, 0.75)';
  c.fillRect(-size * 0.36, size * 0.53, size * 0.72, size * 0.07);
  c.restore();
}

/** Where lantern `l` is at lantern-clock `clock`. */
function placeOf(l, clock) {
  const flown = clock - l.born;
  const age = flown > 0 ? flown % ((l.y + 240) / l.speed) : flown;
  const rise = l.speed * age;
  return { age, x: l.x + Math.sin(age * 0.9 + l.x) * (14 + 30 * l.depth), y: l.y - rise, size: 9 + l.depth * l.depth * 118 };
}

/** The sky, the hills, and the town, which the lake mirrors. */
function paintUpper(t, hour, clock) {
  const g = sky.createLinearGradient(0, 0, 0, SHORE);
  g.addColorStop(0, rgb(through(TOP, hour)));
  g.addColorStop(0.62, rgb(through(MID, hour)));
  g.addColorStop(1, rgb(through(LOW, hour)));
  sky.fillStyle = g;
  sky.fillRect(0, 0, W, SHORE);
  const night = smooth(19.3, 21, hour);
  for (let i = 0; i < 160; i++) {
    sky.fillStyle = rgb([255, 250, 235], night * (0.3 + 0.7 * random(i)) * (0.75 + 0.25 * Math.sin(t * 3 + i)));
    const r = 1 + random(i + 9) * 2;
    sky.fillRect(random(i + 3) * W, random(i + 5) * 760, r, r);
  }
  const day = (hour - 12) / 7;
  const sx = 690 + 250 * day;
  const sy = through([[12, 690], [15, 740], [17.5, 880], [19.2, 1120]], hour);
  const warm = through([[12, [255, 248, 214]], [17, [255, 196, 92]], [19, [255, 108, 70]]], hour);
  glow(sky, sx, sy, 330, warm, 0.75 * (1 - night));
  sky.fillStyle = rgb(warm);
  sky.beginPath();
  sky.arc(sx, sy, 72, 0, 7);
  sky.fill();
  for (let i = 0; i < 5; i++) {
    const x = ((random(i + 70) * 1500 + t * (26 + i * 7)) % 1500) - 200;
    const y = 640 + random(i + 80) * 190;
    for (let j = 0; j < 5; j++) glow(sky, x + j * 46 - 90, y + Math.sin(j * 2.1) * 14, 74, through(LOW, hour), 0.5 * (1 - night));
  }
  const gone = smooth(18.6, 19.6, hour);
  sky.strokeStyle = rgb([40, 50, 70], (1 - gone) * 0.8);
  sky.lineWidth = 4;
  for (let i = 0; i < 6; i++) {
    const x = ((t * 130 + i * 57 + 180) % 1300) - 100;
    const y = 760 + (i % 3) * 34 + Math.sin(t * 2 + i) * 8;
    const wing = 8 + 7 * Math.sin(t * 11 + i * 1.7);
    sky.beginPath();
    sky.moveTo(x - 17, y - wing);
    sky.quadraticCurveTo(x - 6, y - 3, x, y);
    sky.quadraticCurveTo(x + 6, y - 3, x + 17, y - wing);
    sky.stroke();
  }
  ridge(sky, SHORE - 40, 300, 2.3, rgb(through(FAR, hour)));
  ridge(sky, SHORE + 6, 170, 5.1, rgb(through(NEAR, hour)));
  for (const h of HOUSES) house(sky, h, hour);
  for (let i = 149; i >= 6; i--) {
    const l = LANTERNS[i];
    const p = placeOf(l, clock);
    if (p.age > 0 && p.y > -80) lantern(sky, p.x, p.y, p.size, smooth(0, 0.5, p.age), 0.9 + 0.1 * Math.sin(t * 9 + i));
  }
}

/** The moon, on the finished frame: mirrored in the rippled lake it reads as a gray stone. */
function paintMoon(hour) {
  const moon = smooth(19.5, 22, hour);
  if (moon <= 0) return;
  const y = 800 - 90 * moon;
  glow(canvas, 150, y, 200, [190, 205, 255], 0.4 * moon);
  canvas.fillStyle = rgb([240, 242, 255], moon);
  canvas.beginPath();
  canvas.arc(150, y, 46, 0, 7);
  canvas.fill();
}

/** The lake: the upper picture upside down, in strips that ripple, under a darkening wash. */
function paintLake(t, hour) {
  for (let y = 0; y < H - SHORE; y += 6) {
    const from = SHORE - 6 - y * 1.12;
    const sway = Math.sin(y * 0.09 + t * 2.6) * (2 + y * 0.022) + Math.sin(y * 0.031 - t * 1.7) * 5;
    canvas.drawImage(upper, 0, Math.max(0, from), W, 6, sway - 20, SHORE + y, W + 40, 6.5);
  }
  const g = canvas.createLinearGradient(0, SHORE, 0, H);
  const deep = through(NEAR, hour);
  g.addColorStop(0, rgb(deep, 0.2));
  g.addColorStop(1, rgb(deep, 0.82));
  canvas.fillStyle = g;
  canvas.fillRect(0, SHORE, W, H - SHORE);
  for (let i = 0; i < 60; i++) {
    const y = SHORE + 16 + random(i + 200) * 620;
    const x = (random(i + 300) * W + t * 22) % W;
    canvas.fillStyle = rgb([255, 236, 200], 0.2 * Math.max(0, Math.sin(t * 2.4 + i * 1.9)));
    canvas.fillRect(x, y, 30 + random(i) * 50, 3);
  }
}

/** A child and a grown-up at the end of the jetty, seen from behind; the child lifts the first lantern. */
function paintJetty(t, hour, clock) {
  const dark = through([[12, [46, 42, 52]], [19, [26, 17, 36]], [22, [8, 8, 22]]], hour);
  canvas.fillStyle = rgb(dark);
  canvas.beginPath();
  canvas.moveTo(130, H);
  canvas.lineTo(300, 1690);
  canvas.lineTo(800, 1690);
  canvas.lineTo(960, H);
  canvas.fill();
  for (const x of [305, 780]) canvas.fillRect(x, 1650, 26, 130);
  // While the hour runs back, the flame and the arms follow the lantern down, so that neither jumps.
  const lit = t < 5 ? smooth(-1.2, -0.3, clock) : smooth(9.2, 9.6, t);
  const lift = t < 5 ? smooth(-1.4, 0, clock) : smooth(9.3, 9.95, t);
  const figure = (x, foot, scale, color) => {
    canvas.fillStyle = color;
    canvas.beginPath();
    canvas.moveTo(x - 70 * scale, foot);
    canvas.bezierCurveTo(x - 76 * scale, foot - 150 * scale, x - 52 * scale, foot - 205 * scale, x, foot - 205 * scale);
    canvas.bezierCurveTo(x + 52 * scale, foot - 205 * scale, x + 76 * scale, foot - 150 * scale, x + 70 * scale, foot);
    canvas.fill();
    canvas.fillRect(x - 17 * scale, foot - 225 * scale, 34 * scale, 30 * scale);
    canvas.beginPath();
    canvas.arc(x, foot - 260 * scale, 50 * scale, 0, 7);
    canvas.fill();
  };
  const coat = through([[12, [190, 64, 56]], [19, [132, 38, 54]], [22, [84, 28, 50]]], hour);
  figure(715, 1800, 1.75, rgb(dark));
  figure(440, 1800, 1.3, rgb(coat));
  canvas.fillStyle = rgb(dark);
  for (const [x, y, r] of [[440, 1460, 68], [440, 1392, 30]]) {
    canvas.beginPath();
    canvas.arc(x, y, r, 0, 7);
    canvas.fill();
  }
  canvas.strokeStyle = rgb(coat);
  canvas.lineWidth = 34;
  canvas.lineCap = 'round';
  for (const side of [-1, 1]) {
    canvas.beginPath();
    canvas.moveTo(440 + side * 66, 1620);
    canvas.quadraticCurveTo(440 + side * 165, 1570 - 70 * lift, 440 + side * 80, 1440 - 80 * lift);
    canvas.stroke();
  }
  const first = LANTERNS[0];
  if (clock <= 0) {
    const y = 1330 - 70 * lift;
    const flame = 0.9 + 0.1 * Math.sin(t * 9);
    lantern(canvas, 440, y, 165, 1, flame);
    canvas.save();
    canvas.globalAlpha = (1 - lit) * 0.92;
    canvas.fillStyle = rgb([222, 204, 178]);
    canvas.beginPath();
    canvas.moveTo(440 - 56, y + 91);
    canvas.bezierCurveTo(440 - 109, y - 16, 440 - 82, y - 109, 440, y - 109);
    canvas.bezierCurveTo(440 + 82, y - 109, 440 + 109, y - 16, 440 + 56, y + 91);
    canvas.fill();
    canvas.restore();
  } else {
    const age = clock - first.born;
    const size = 165 + 30 * smooth(0, 3, age);
    lantern(canvas, 440 + Math.sin(age * 0.8) * 45, 1260 - first.speed * (age * 0.9 + 0.06 * age * age), size, 1, 0.9 + 0.1 * Math.sin(t * 9));
  }
  glow(canvas, 440, 1400, 340, [255, 150, 70], lit * (1 - smooth(0, 3, clock)) * 0.3);
}

const captions = window.CAPTIONS.slice(0, -1).map(({ start, end, words }) => {
  const line = document.createElement('div');
  line.className = 'caption';
  const spans = words.words.map((word) => {
    const span = document.createElement('span');
    span.textContent = word.text;
    line.append(span, ' ');
    return { span, at: start + word.start };
  });
  document.getElementById('captions').append(line);
  return { line, spans, start, end };
});
const last = window.CAPTIONS[window.CAPTIONS.length - 1].start;

/** Draws the whole frame at film time `t`. */
function draw(t) {
  root.style.setProperty('--hour', hourAt(t).toFixed(2));
  const hour = Number(root.style.getPropertyValue('--hour'));
  const clock = lanternClock(t);
  paintUpper(t, hour, clock);
  canvas.setTransform(1, 0, 0, 1, 0, 0);
  canvas.drawImage(upper, 0, 0);
  paintMoon(hour);
  paintLake(t, hour);
  paintJetty(t, hour, clock);
  for (let i = 5; i >= 1; i--) {
    const l = LANTERNS[i];
    const p = placeOf(l, clock);
    if (p.age > 0 && p.y > -200) lantern(canvas, p.x, p.y, p.size, smooth(0, 0.6, p.age), 0.9 + 0.1 * Math.sin(t * 9 + i));
  }
  captions.forEach(({ line, spans, start, end }, i) => {
    const next = captions[i + 1] ? captions[i + 1].start : last;
    const until = Math.min(end + 0.9, next - 0.05);
    line.style.opacity = String((i === 0 ? 1 : smooth(start - 0.1, start + 0.05, t)) * (1 - smooth(until - 0.15, until, t)));
    for (const { span, at } of spans) {
      const k = i === 0 ? 1 : smooth(at - 0.05, at + 0.12, t);
      span.style.opacity = String(k);
      span.style.transform = `translateY(${(1 - k) * 22}px)`;
    }
  });
  const chip = document.getElementById('chip');
  chip.style.opacity = String(smooth(2.2, 2.55, t) * (1 - smooth(11.3, 11.7, t)));
  document.getElementById('value').textContent = hour.toFixed(1);
  document.getElementById('knob').style.left = `${((hour - 12) / 10) * 100}%`;
  document.getElementById('small').style.opacity = String(smooth(last + 0.3, last + 0.7, t));
  const end = document.getElementById('end');
  end.style.opacity = String(smooth(last - 0.1, last + 0.25, t));
  end.style.transform = `scale(${0.92 + 0.08 * smooth(last - 0.1, last + 0.5, t)})`;
}

const clock = { t: 0 };
const timeline = gsap.timeline({ paused: true });
timeline.to(clock, { t: SECONDS, duration: SECONDS, ease: 'none', onUpdate: () => draw(clock.t) });
window.__timelines = window.__timelines || {};
window.__timelines.main = timeline;
draw(0);
