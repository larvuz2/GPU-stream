/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/** Pixel art for the group portrait. Coordinates are cells, with the forehead at (0, 0). */
import { eyePixels, type Expression } from '../lib/moodyEyes';

type Brush = CanvasRenderingContext2D;
const ink = '#211c39';
const colors = {
  snow: ['#ffffff', '#fffcf4', '#deddee', '#aaa5cd'],
  lilac: ['#e1d4ff', '#c8aeff', '#a482ee', '#7356bd'],
  peach: ['#ffe7bf', '#ffbd89', '#fa936c', '#ca6275'],
  mint: ['#d3ffec', '#95ebc9', '#60cbb0', '#4588a0'],
  rose: ['#ffe3f4', '#ffaacc', '#ef7cb2', '#bd568c'],
  sun: ['#fff4b1', '#ffdb67', '#ffae46', '#d47a53'],
  sky: ['#dcf8ff', '#9ddaff', '#73b4f7', '#577dcc'],
} as const;
export type Coat = keyof typeof colors;

const palette: Readonly<Record<string, string>> = {
  x: ink, w: '#fffced', c: '#ffe385', y: '#ffbe35', o: '#ee782c', r: '#ff5371', p: '#fc93bf',
  v: '#9b78ec', l: '#d1baff', b: '#53467e', d: '#35304e', g: '#48c18b', m: '#adf68a', a: '#70edee',
};

/** Cell maps keep the accessories crisp at every distance. A dot leaves a cell transparent. */
function stamp(ctx: Brush, x: number, y: number, map: readonly string[]) {
  map.forEach((line, row) => {
    for (let i = 0; i < line.length; i++) {
      const color = palette[line.charAt(i)];
      if (color) {
        ctx.fillStyle = color;
        ctx.fillRect(x + i, y + row, 1, 1);
      }
    }
  });
}

const costumes = {
  crown: ['.....x.....','x...xcx...x','xc.xcwyx.cx','xcyycccyycx','xyyyryyyyyx','xcccccccccx','.xxxxxxxxx.'],
  sprout: ['.........xxxx','..xxxx..xmmgx','.xgmmmx.xggx.','..xgggxxgxx..','...xxxxgx....','......xgx....','......xxx....'],
  bow: ['.xxx.....xxx.','xpppx...xpppx','xprrrxxxrrrpx','xrrrxpppxrrrx','xprrrxxxrrrpx','xpppx...xpppx','.xxx.....xxx.'],
  cap: ['...xxxxxxx.....','..xrrrrrrrx....','.xrwrrrwrrox...','xrrwrwwwrroox..','xrrrwrwrrroox..','xxxxxxxxxxxxxxx','....xrrrrrrrrrx','.....xxxxxxxxx.'],
  antenna: ['.xxx.','xrwrx','xrrrx','.xxx.','..x..','..x..','..x..'],
  flower: ['..xxx..','xxpwwxx','xwpypwx','.xyoyx.','xwpypwx','xxpwwxx','..xxx..'],
  beret: ['.......xx.....','......xx......','...xxxxxxxx...','.xxrrrrrrrrxx.','xrpprrrrrroorx','xrrrrrrroooorx','.xxxxxxxxxxxx.'],
  headphones: ['....xxxxxxxxxxxx....','..xxbbbbbbbbbbbbxx..','.xbxxxxxxxxxxxxxxbx.','xbx..............xbx','xx................xx'],
  bunny: ['..xx......xx..','.xwwx....xwwx.','xwpwx....xwpwx','xwpwx....xwpwx','xwpwx....xwpwx','.xwwx....xwwx.','.xwwx....xwwx.'],
  party: ['....xx....','...xwwx...','....xx....','...xvvx...','...xllx...','..xcyyvx..','..xvvllx..','.xvvlyccx.','.xyccvvvx.','xxxxxxxxxx'],
  tuft: ['...xx.....','..xwwx.xx.','..xwwxxwwx','.xwwwwwwwx','xwwwwwwxx.'],
  bare: [],
};
export type Costume = keyof typeof costumes;

/** A stepped rectangle with a two-cell corner. */
function block(ctx: Brush, x: number, y: number, w: number, h: number, color: string) {
  ctx.fillStyle = color;
  ctx.fillRect(x + 2, y, w - 4, h);
  ctx.fillRect(x + 1, y + 1, w - 2, h - 2);
  ctx.fillRect(x, y + 2, w, h - 4);
}

/** Cache the body, stepped shading and headgear once. Feet, arms and faces move separately. */
export function sprite(coat: Coat, hat: Costume, row: number) {
  const canvas = document.createElement('canvas');
  canvas.width = 26 * 5;
  canvas.height = 28 * 5;
  const ctx = canvas.getContext('2d');
  if (!ctx) return canvas;
  ctx.scale(5, 5);
  ctx.translate(13, 10);
  const [light, base, shade, edge] = colors[coat];
  block(ctx, -10, 2, 20, 14, ink);
  block(ctx, -8, 0, 16, 18, ink);
  block(ctx, -9, 1, 18, 16, ink);
  block(ctx, -9, 3, 18, 12, edge);
  block(ctx, -7, 1, 14, 16, edge);
  block(ctx, -8, 2, 16, 14, edge);
  block(ctx, -9, 3, 17, 11, shade);
  block(ctx, -7, 1, 14, 15, shade);
  block(ctx, -8, 2, 15, 13, shade);
  block(ctx, -9, 3, 16, 10, base);
  block(ctx, -7, 1, 13, 13, base);
  block(ctx, -8, 2, 15, 11, base);
  ctx.fillStyle = light;
  ctx.fillRect(-5, 1, 10, 1);
  ctx.fillRect(-7, 2, 3, 1);
  ctx.fillRect(-8, 3, 2, 1);
  ctx.fillRect(-8, 4, 1, 2);
  ctx.fillRect(-9, 5, 1, 4);
  ctx.fillRect(-6, 4, 1, 1);
  const art = costumes[hat];
  const offset = hat === 'flower' || hat === 'bow' ? -5 : hat === 'beret' ? -2 : 0;
  stamp(ctx, offset - Math.floor((art[0]?.length ?? 0) / 2), (hat === 'flower' ? 6 : hat === 'headphones' ? 3 : 2) - art.length, art);
  if (hat === 'headphones') {
    for (const side of [-1, 1]) {
      ctx.save();
      ctx.scale(side, 1);
      stamp(ctx, 7, 2, ['..xx..','..xbx.','.xxxx.','xbdddx','xlvbxx','xlvbxx','xlvbxx','xvvbxx','xbbbdx','.xxxx.']);
      ctx.restore();
    }
  }
  // Tint distant coats once, leaving the moving eyes crisp.
  if (row) {
    ctx.globalCompositeOperation = 'source-atop';
    ctx.fillStyle = `rgb(149 132 216 / ${row * 0.1})`;
    ctx.fillRect(-13, -10, 26, 28);
  }
  return canvas;
}

export function limb(ctx: Brush, coat: Coat, x: number, y: number) {
  const [light, base, shade] = colors[coat];
  block(ctx, x - 3, y - 3, 6, 6, ink);
  ctx.fillStyle = shade;
  ctx.fillRect(x - 2, y - 2, 4, 4);
  ctx.fillStyle = base;
  ctx.fillRect(x - 2, y - 2, 3, 3);
  ctx.fillStyle = light;
  ctx.fillRect(x - 1, y - 2, 2, 1);
}

/** Use the same facial expressions as the agents at work inside the studio. */
export function face(ctx: Brush, mood: Expression, time: number, look: number, happy: boolean) {
  ctx.save();
  ctx.translate(look, 8.7);
  ctx.fillStyle = 'rgb(242 108 135 / 66%)';
  ctx.fillRect(-7, 2, 2.5, 1.25);
  ctx.fillRect(4.5, 2, 2.5, 1.25);
  ctx.fillStyle = ink;
  if (happy) {
    stamp(ctx, -5, -2, ['.xx....xx.', 'x..x..x..x']);
    stamp(ctx, -2, 1, ['x..x','.xx.']);
  } else {
    ctx.scale(1.28, 1.28);
    for (const [x, y, , w = 1, h = 1] of eyePixels(mood, time)) {
      ctx.fillRect(x - w / 2, y - h / 2, w + 0.06, h + 0.06);
    }
  }
  ctx.restore();
}

export function heart(ctx: Brush, x: number, y: number) {
  stamp(ctx, x - 4, y, ['.pp..pp.', 'pwrrprrr', 'prrrrrrr', '.rrrrrr.', '..rrrr..', '...rr...']);
}
