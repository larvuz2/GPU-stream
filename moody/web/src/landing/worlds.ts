/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Choreography in the native pixel coordinates of the three panoramas. Each scene prepares
 * its masks and light textures once. Particle trajectories use elapsed time so that their
 * speed and spacing stay consistent on slower devices.
 * @module
 */

/** Paints the transparent parts of one frame at a time in seconds. */
export type Paint = (time: number) => void;

/** A drawing surface in panorama coordinates. */
type Surface = CanvasRenderingContext2D;

const { sin, cos, PI } = Math;

/** Stable, irregular spacing for successive particles. */
function seed(i: number): number {
  const n = sin(i * 735.17) * 43758.54;
  return n - Math.floor(n);
}

/**
 * Samples a neighboring piece of scenery through a soft mask to reveal the space behind
 * a moving subject. A shadow cast from outside the buffer feathers the seam on all browsers.
 *
 * @param image The original scene or a gradient matching the local light.
 * @param mask The area the subject vacates.
 * @param bounds The mask's padded rectangle, followed by the offset to the unobstructed texture.
 * @param blur The width of the soft edge.
 * @returns A layer painted in the same coordinates as the image.
 */
function backdrop(image: HTMLImageElement | CanvasGradient, mask: string,
  [x, y, w, h, dx, dy]: [number, number, number, number, number, number], blur = 12) {
  const buffer = document.createElement('canvas');
  buffer.width = w;
  buffer.height = h;
  const layer = buffer.getContext('2d');
  if (layer) {
    layer.shadowColor = 'black';
    layer.shadowBlur = blur;
    layer.shadowOffsetX = w;
    layer.translate(-x - w, -y);
    layer.fill(new Path2D(mask));
    layer.resetTransform();
    layer.shadowColor = 'transparent';
    layer.globalCompositeOperation = 'source-in';
    if (image instanceof HTMLImageElement) {
      layer.drawImage(image, x + dx, y + dy, w, h, 0, 0, w, h);
    } else {
      layer.fillStyle = image;
      layer.fillRect(0, 0, w, h);
    }
  }
  return (ctx: Surface) => { ctx.drawImage(buffer, x, y); };
}

/** Builds a reusable radial falloff for light, vapor, and foam. */
function glow(color: string) {
  const buffer = document.createElement('canvas');
  buffer.width = buffer.height = 96;
  const layer = buffer.getContext('2d');
  if (layer) {
    const light = layer.createRadialGradient(48, 48, 0, 48, 48, 48);
    light.addColorStop(0, color);
    light.addColorStop(0.4, color + '88');
    light.addColorStop(1, color + '00');
    layer.fillStyle = light;
    layer.fillRect(0, 0, 96, 96);
  }
  return (ctx: Surface, x: number, y: number, rx: number, ry: number, opacity: number) => {
    ctx.globalAlpha = opacity;
    ctx.drawImage(buffer, x - rx, y - ry, rx * 2, ry * 2);
    ctx.globalAlpha = 1;
  };
}

/** The sky above both dry landscapes, including a short meteor trail every few seconds. */
function night(ctx: Surface, time: number) {
  ctx.save();
  ctx.fillStyle = '#fff8e6';
  for (let i = 1; i <= 100; i++) {
    const x = 200 + seed(i) * 1440;
    const y = seed(i + 130) * 180;
    const size = 1 + sin(i * 34 + time * 2);
    ctx.globalAlpha = size * 0.42;
    ctx.fillRect(x, y, size, size);
    if (i % 7 === 0) {
      ctx.fillRect(x - size * 2, y, size * 5, 0.8);
      ctx.fillRect(x, y - size * 2, 0.8, size * 5);
    }
  }
  const phase = (time + 4) % 6;
  if (phase < 1.3) {
    ctx.translate(1490 - phase * 421, 9 + phase * 107);
    ctx.rotate(-0.25);
    ctx.globalAlpha = sin(PI * phase / 1.3);
    const trail = ctx.createLinearGradient(0, 0, 170, 0);
    trail.addColorStop(0, '#fff');
    trail.addColorStop(1, '#8ce1ff00');
    ctx.fillStyle = trail;
    ctx.fillRect(0, 0, 170, 1.6);
    ctx.fillRect(0, -1, 4, 4);
  }
  ctx.restore();
}

/** Accelerates plumes along the cliff and lets the spray expand downwind at the bottom. */
function waterfall(ctx: Surface): Paint {
  const water = new Path2D('M203 440 Q300 449 323 609 L363 748 L298 717 L279 685 L262 681 L248 640 L220 619 Z');
  const foam = glow('#f1ffff');
  const shadow = glow('#254453');
  return (time) => {
    ctx.save();
    ctx.clip(water);
    for (let i = 1; i <= 390; i++) {
      const age = (seed(i) + time * (0.69 + seed(i + 400) * 0.35)) % 1;
      const lane = seed(i + 800);
      const x = 206 + lane * 32 + age * (72 * lane + 42) + sin(age * 22 + i) * age * 4;
      const y = 438 + 279 * age * age + age * 26 + lane * 12;
      const plume = i % 4 === 0 ? shadow : foam;
      plume(ctx, x, y, 2 + lane * 6, 5 + age * 28, (0.12 + 0.28 * lane) * sin(PI * age));
    }
    ctx.restore();
    for (let i = 1; i <= 65; i++) {
      const age = (time * 0.27 + seed(i)) % 1;
      const r = 18 + age * 72;
      foam(ctx, 282 + 183 * age + 50 * sin(i), 700 + 50 * cos(i * 2) - age * 75, r, r * 0.84, 0.14 * sin(PI * age));
    }
  };
}

/** A ship rising clear of the station, banking over the valley, and receding into the distance. */
export function frontier(ctx: Surface, image: HTMLImageElement): Paint {
  const sky = backdrop(image, 'M237 151 L351 130 L428 170 L425 221 L238 205 Z', [205, 107, 250, 140, 231, 0]);
  const ship = new Path2D('M296 159 L319 155 L340 160 L341 143 L345 147 L345 161 L402 178 L407 199 L383 205 L316 195 L297 183 Z');
  const falls = waterfall(ctx);
  const amber = glow('#ff8129');
  const core = glow('#fff1b1');
  return (time) => {
    ctx.clearRect(0, 0, image.naturalWidth, image.naturalHeight);
    sky(ctx);
    night(ctx, time);
    const flight = (time + 2.3) % 18;
    const x = 227 + flight * 49 + flight ** 3 * 0.18;
    const y = 207 - 130 * sin(Math.min(flight * 0.16, PI / 2)) + 12 * sin(flight * 1.4) + 0.9 * Math.max(0, flight - 10) ** 2;
    const scale = Math.min(1, flight / 1.8) * (1.32 - flight * 0.052);
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.rotate(-0.29 + 0.022 * flight + 0.045 * sin(time * 1.8));
    ctx.translate(-351, -180);
    ctx.save();
    ctx.clip(ship);
    ctx.drawImage(image, 294, 140, 120, 70, 294, 140, 120, 70);
    ctx.restore();
    ctx.globalCompositeOperation = 'lighter';
    for (const offset of [0, 11]) {
      const power = 1 + 0.13 * sin(time * 22 + offset) + 0.1 * sin(time * 15);
      amber(ctx, 301 + offset, 172 + offset, 33, 18, 0.73);
      amber(ctx, 277 + offset, 172 + offset, 75 * power, 6, 0.85);
      core(ctx, 296 + offset, 172 + offset, 19 * power, 3, 1);
    }
    ctx.restore();
    falls(time);
    ctx.globalCompositeOperation = 'lighter';
    const pulse = Math.pow(0.5 + 0.5 * sin(time * 3), 6);
    amber(ctx, 248, 233, 12, 12, pulse);
    amber(ctx, 145, 44, 16, 16, 1 - pulse);
    for (let i = 1; i <= 75; i++) {
      const age = (seed(i) + time * 0.13) % 1;
      const size = 0.7 + seed(i + 170) * 3;
      const px = 1850 - seed(i + 80) * 430 - age * 130 + 25 * sin(time + i);
      const py = 765 - age * (150 + 410 * seed(i + 50));
      core(ctx, px, py, size, size, sin(PI * age));
      amber(ctx, px, py, size * 4, size * 4, 0.3 * sin(PI * age));
    }
    ctx.globalCompositeOperation = 'source-over';
  };
}

/** Reconstructs the skyline behind the sails, then rotates the two rotors in perspective. */
function village(ctx: Surface, image: HTMLImageElement): Paint {
  const cloud = backdrop(image, 'M99 99 L129 72 L160 149 L137 155 Z', [92, 64, 80, 102, 64, -46], 4);
  const wall = ctx.createLinearGradient(14, 42, 67, 54);
  wall.addColorStop(0, '#ed922c');
  wall.addColorStop(0.65, '#b84512');
  wall.addColorStop(1, '#852f0b');
  const tower = backdrop(wall, 'M96 217 L152 171 L162 220 L126 254 Z', [88, 165, 83, 99, 0, 0], 3);
  const sky = backdrop(image, 'M155 157 L202 96 L225 143 L176 175 L225 232 L197 270 L149 195 Z',
    [141, 84, 98, 193, 86, -15], 5);
  const distant = backdrop(image, 'M249 277 L280 260 L295 301 L315 273 L333 300 L310 322 L334 353 L314 376 L290 338 L273 368 L259 345 L277 320 Z',
    [240, 250, 102, 130, 100, 0], 4);
  const sail = new Path2D('M-8 -19 L-14 -82 L13 -82 L8 -19 Z');

  const rotor = (x: number, y: number, size: number, angle: number) => {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(size * 0.77, size * 1.17);
    ctx.rotate(angle);
    ctx.lineWidth = 3;
    for (let blade = 0; blade < 4; blade++) {
      ctx.rotate(PI / 2);
      ctx.fillStyle = '#8f4121';
      ctx.fillRect(-3, -85, 6, 85);
      ctx.fillStyle = '#ffcf93';
      ctx.strokeStyle = '#a8552c';
      ctx.fill(sail);
      ctx.stroke(sail);
      ctx.fillStyle = '#cb793f99';
      for (let k = 0; k < 6; k++) ctx.fillRect(-12 + k, -78 + k * 10, 24 - 2 * k, 1.5);
    }
    ctx.fillStyle = '#713629';
    ctx.beginPath();
    ctx.arc(0, 0, 9, 0, 2 * PI);
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  };
  return (time) => {
    cloud(ctx);
    tower(ctx);
    sky(ctx);
    distant(ctx);
    rotor(160, 173, 1, 0.83 + time * 0.79);
    rotor(295, 319, 0.56, 0.72 + time * 1.1);
  };
}

/** Wind carries the balloon and falling blossoms past the village at different depths. */
export function islands(ctx: Surface, image: HTMLImageElement): Paint {
  const sky = backdrop(image, 'M1408 44 L1600 41 L1619 157 L1552 303 L1475 303 L1402 175 Z',
    [1376, 10, 277, 324, -275, 0]);
  const balloon = new Path2D('M1435 145 C1425 39 1591 36 1590 140 Q1592 173 1571 190 L1539 252 L1538 284 L1490 284 L1490 248 L1452 187 Q1436 167 1435 145');
  const mills = village(ctx, image);
  const flame = glow('#ff9a27');
  return (time) => {
    ctx.clearRect(0, 0, image.naturalWidth, image.naturalHeight);
    sky(ctx);
    night(ctx, time);
    mills(time);
    ctx.save();
    ctx.translate(1485 + 83 * cos(time * 0.42 + 1), 151 + 31 * cos(time * 0.83));
    ctx.rotate(0.064 * sin(time * 1.3));
    ctx.translate(-1514, -158);
    ctx.clip(balloon);
    ctx.drawImage(image, 1420, 50, 190, 250, 1420, 50, 190, 250);
    ctx.globalCompositeOperation = 'lighter';
    flame(ctx, 1515, 221, 59, 67, Math.pow(0.5 + 0.5 * sin(time * 2.1), 3) * (0.8 + 0.1 * sin(time * 32)));
    ctx.restore();
    for (let i = 1; i <= 84; i++) {
      const size = 2 + 8 * seed(i + 95);
      const age = (seed(i) + time * (0.042 + size * 0.01)) % 1;
      const x = (i % 2 ? 0 : 1230) + age * 660 + 27 * sin(i + time * 1.4);
      const y = 165 + seed(i + 270) * 468 + age * 160 + 37 * sin(time * 1.9 + i * 22);
      ctx.fillStyle = i % 3 ? '#ffafce' : '#fff0b1';
      ctx.globalAlpha = 0.87 * sin(PI * age);
      ctx.beginPath();
      ctx.ellipse(x, y, size, size * (0.32 + 0.25 * sin(time * 3 + i)), i + time * 1.7, 0, 2 * PI);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  };
}

/** Broad shafts of refracted sunlight and thinner ripples sweep across the shoal. */
function sunbeams(ctx: Surface, time: number) {
  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  const light = ctx.createLinearGradient(0, 0, 0, 580);
  light.addColorStop(0, '#6dffff');
  light.addColorStop(1, '#228eff00');
  ctx.fillStyle = light;
  for (let i = 1; i <= 43; i++) {
    const x = (i % 3 ? 1500 : 125) + seed(i) * 236 + 27 * sin(i + time * 0.73);
    const end = x + (x < 500 ? 197 : -256) + 110 * sin(time * 0.63 + i * 0.17);
    const width = 5 + 30 * seed(i + 120);
    ctx.globalAlpha = 0.075 + 0.068 * sin(i + time * 1.84);
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + width, 0);
    ctx.lineTo(end + width * 3, 580);
    ctx.lineTo(end, 580);
    ctx.fill();
  }
  ctx.restore();
}

/** A school changes heading together, with individual tail beats and depth-dependent speeds. */
function shoal(ctx: Surface, time: number) {
  for (let i = 1; i <= 46; i++) {
    const group = i % 2;
    const drift = time * (group ? 90 : 66);
    const x = 1960 - (drift + 21 * sin(time + i) + 363 * seed(i) + (group ? 1320 : 25)) % 2240;
    const y = (group ? 564 : 257) + 61 * sin(time * 0.72 + i * 0.07) + 95 * seed(i + 59);
    const length = 0.44 + 0.78 * seed(i * 7);
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(-0.26 * cos(time * 0.72 + i * 0.07));
    ctx.scale(length, length);
    ctx.globalAlpha = 0.32 + length * 0.42;
    ctx.fillStyle = group ? '#1374a5' : '#81d3df';
    ctx.beginPath();
    ctx.moveTo(-13, 0);
    ctx.quadraticCurveTo(-3, -8, 10, 0);
    ctx.lineTo(17 + 3 * sin(time * 10 + i), -5);
    ctx.lineTo(16, 5);
    ctx.lineTo(10, 0);
    ctx.quadraticCurveTo(-5, 7, -13, 0);
    ctx.fill();
    ctx.fillStyle = '#bbfeff';
    ctx.fillRect(-8, -2, 10, 1);
    ctx.restore();
  }
}

/** A swimming diver trails expanding bubbles beneath the surface. */
export function reef(ctx: Surface, image: HTMLImageElement): Paint {
  const depths = ctx.createLinearGradient(60, 115, 350, 216);
  depths.addColorStop(0, '#024273');
  depths.addColorStop(0.33, '#003b71');
  depths.addColorStop(0.7, '#00235b');
  depths.addColorStop(1, '#002157');
  const sea = backdrop(depths, 'M1458 422 L1594 398 L1652 472 L1792 475 L1790 612 L1730 616 L1650 582 L1517 580 Z',
    [1410, 345, 426, 320, 0, 0], 19);
  const diver = new Path2D(
    'M1502 458 L1506 450 Q1522 438 1539 452 L1569 441 L1584 452 L1570 467 L1610 492 ' +
    'Q1616 497 1606 509 L1601 508 L1628 528 L1648 522 L1684 518 L1690 526 L1652 534 ' +
    'L1689 543 L1688 551 L1627 551 L1564 526 L1565 545 L1559 543 L1556 519 L1549 517 ' +
    'L1548 555 L1539 555 L1539 514 L1529 509 L1522 484 L1504 484 Z');
  const upperFin = new Path2D('M-7 -7 L80 -14 L87 15 L23 15 L-7 5 Z');
  const lowerFin = new Path2D('M-8 -9 L26 -1 L87 21 L76 49 L-8 5 Z');
  const shimmer = glow('#47e6ff');
  return (time) => {
    ctx.clearRect(0, 0, image.naturalWidth, image.naturalHeight);
    sea(ctx);
    sunbeams(ctx, time);
    shoal(ctx, time);
    const x = -47 + 60 * cos(time * 0.64 + 0.6);
    const y = 22 * sin(time * 1.43);
    ctx.save();
    ctx.translate(x, y);
    ctx.save();
    ctx.clip(diver);
    ctx.drawImage(image, 1498, 421, 205, 148, 1498, 421, 205, 148);
    ctx.restore();
    for (const top of [true, false]) {
      ctx.save();
      ctx.translate(1684, top ? 519 : 544);
      ctx.rotate((top ? 1 : -1) * (0.17 * sin(time * 4.7) + 0.03));
      ctx.clip(top ? upperFin : lowerFin);
      ctx.drawImage(image, -1684, top ? -519 : -544);
      ctx.restore();
    }
    ctx.restore();
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 1; i <= 90; i++) {
      const age = (seed(i) + time * (0.18 + seed(i + 230) * 0.15)) % 1;
      const r = 1 + seed(i + 300) * 5 + 2 * age;
      const emitted = time - age / (0.18 + seed(i + 230) * 0.15);
      const bx = 1459 + 60 * cos(emitted * 0.64 + 0.6) + age * (108 + 190 * seed(i + 105)) + 9 * sin(age * 24 + i);
      const by = 470 + 22 * sin(emitted * 1.43) - age * 500;
      shimmer(ctx, bx, by, 2 * r, 2 * r, 0.21);
      ctx.strokeStyle = '#98edff99';
      ctx.beginPath();
      ctx.arc(bx, by, r, 0, 2 * PI);
      ctx.stroke();
      ctx.fillStyle = '#e0feff';
      ctx.fillRect(bx - r * 0.6, by - r * 0.8, r * 0.61, r * 0.37);
    }
    for (let i = 1; i <= 56; i++) {
      const px = seed(i) * 505;
      const py = 104 + 0.29 * px + 16 * sin(i);
      shimmer(ctx, px, py, 20, 16, 0.33 + 0.32 * sin(i + time * 2.5 - px / 50));
    }
    ctx.globalCompositeOperation = 'source-over';
  };
}
