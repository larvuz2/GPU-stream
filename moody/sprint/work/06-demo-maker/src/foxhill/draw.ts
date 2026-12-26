// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Has the real VectorCraft, run in its browser page from the studio's dev server, draw the fox poster on five layers
// and export each layer alone as a transparent PNG, then photograph its window with the poster open.
//
//   node draw.ts <output folder> <address of `npm run dev` in moody/web>
//
// Layers, back to front: day (sky and sun), night (sky, moon, stars), hills, fox, words. The fox is drawn once and
// its coat is one swatch, so the film's two posters cannot differ in it.
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site] = process.argv.slice(2);
const COAT = '#8f8a8c';
const CREAM = '#cdc8c6';

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
    '<script>window.got=[];addEventListener("message",e=>got.push(e.data))</script>' +
    '<iframe src="/engines/vectorcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
  await page.goto(`${site}/__host`);
  await page.waitForFunction(() => frames[0].vectorcraft, null, { timeout: 90000 });
  const call = async (method, params = {}) => {
    const out = await page.evaluate(async ([m, q]) => {
      const v = await frames[0].vectorcraft.request(m, q);
      return typeof v === 'string' ? v : JSON.stringify(v ?? null);
    }, [method, params]);
    try { return JSON.parse(out); } catch { return out; }
  };
  const run = (command, params = {}) => call('engine.execute', { command, params });
  await run('file.new', { name: 'fox-hill', width: 810, height: 1440, units: 'Points' });

  const id = async (command, params) => (await run(command, params)).id;
  const paint = async (obj, fill) => {
    await run('paint.setFill', typeof fill === 'string' ? { ids: [obj], color: fill } : { ids: [obj], gradient: fill });
    await run('paint.setStroke', { ids: [obj], none: true });
    return obj;
  };
  const rect = async (x, y, width, height, fill) => paint(await id('shape.rectangle', { x, y, width, height }), fill);
  const disc = async (cx, cy, rx, ry, fill) => paint(await id('shape.ellipse', { x: cx - rx, y: cy - ry, width: 2 * rx, height: 2 * ry }), fill);
  const path = async (d, fill) => paint(await id('path.create', { d }), fill);
  const line = async (d, color, weight) => {
    const obj = await id('path.create', { d });
    await run('paint.setFill', { ids: [obj], none: true });
    await run('paint.setStroke', { ids: [obj], color });
    await run('stroke.set', { ids: [obj], weight, cap: 'round', join: 'round' });
    return obj;
  };
  const down = (from, to) => ({ kind: 'linear', stops: from.map((color, i) => ({ offset: i / (from.length - 1), color })), start: [405, to[0]], end: [405, to[1]] });

  const layers = {};
  const layer = async (name) => { layers[name] = (await run('layer.new', { name })).id; };

  layers.day = 1;
  await run('layer.setProps', { id: 1, name: 'day' });
  await rect(0, 0, 810, 1440, down(['#f9d979', '#fbe9ae', '#fdf6da'], [0, 1150]));
  await disc(590, 330, 128, 128, '#fffbe8');
  for (const [x, y, w] of [[60, 250, 190], [130, 285, 120], [520, 560, 230], [600, 595, 130]]) await paint(await id('shape.rectangle', { x, y, width: w, height: 22, radius: 11 }), '#fffaf0');

  await layer('night');
  await rect(0, 0, 810, 1440, down(['#0b1030', '#141c48', '#2a2f66'], [0, 1150]));
  await disc(590, 330, 112, 112, '#dfe6ff');
  await disc(640, 292, 104, 104, '#111843');
  let seed = 7;
  const next = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  for (let i = 0; i < 46; i++) {
    const x = 30 + 750 * next(), y = 40 + 760 * next();
    if (Math.hypot(x - 590, y - 330) < 170) continue;
    if (i % 7 === 0) await paint(await id('shape.star', { cx: x, cy: y, radius1: 13, radius2: 3.5, points: 4 }), '#f3efd8');
    else await disc(x, y, 1.6 + 2.6 * next(), 1.6 + 2.6 * next(), '#cfd6f5');
  }

  await layer('hills');
  await path('M 0 935 C 110 870 200 885 300 940 C 420 1005 560 850 690 868 C 750 876 790 905 810 920 L 810 1440 L 0 1440 Z', '#56706a');
  await path('M 0 1050 C 90 1030 150 975 260 965 C 390 953 500 1010 600 1055 C 690 1095 750 1080 810 1060 L 810 1440 L 0 1440 Z', '#2f4a45');
  await path('M 0 1200 C 150 1150 280 1190 420 1210 C 560 1230 690 1160 810 1175 L 810 1440 L 0 1440 Z', '#1b2f2e');
  for (const [x, y, s] of [[70, 1010, 1.0], [118, 995, 0.72], [690, 1062, 1.15], [742, 1052, 0.8], [640, 1088, 0.6]]) {
    await path(`M ${x} ${y - 110 * s} L ${x + 30 * s} ${y - 40 * s} L ${x + 16 * s} ${y - 44 * s} L ${x + 40 * s} ${y + 8 * s} L ${x - 40 * s} ${y + 8 * s} L ${x - 16 * s} ${y - 44 * s} L ${x - 30 * s} ${y - 40 * s} Z`, '#1b2f2e');
  }

  // A sitting fox in three-quarter profile, facing right: tail behind and round the paws, haunch, chest, head turned out
  await layer('fox');
  const coat = [];
  coat.push(await path('M 262 966 C 150 985 70 930 82 830 C 90 760 140 720 160 672 C 190 730 212 750 208 815 C 205 870 235 905 312 908 Z', COAT));
  await path('M 160 672 C 185 718 208 742 210 790 C 190 772 185 795 170 778 C 165 800 140 782 128 788 C 120 758 148 718 160 672 Z', CREAM);
  coat.push(await path('M 300 975 C 238 972 214 920 232 855 C 252 782 320 752 352 700 C 372 664 376 625 380 590 L 505 590 C 520 650 522 700 508 745 C 498 790 492 850 494 905 L 500 975 L 450 975 L 432 870 C 425 920 405 950 372 975 Z', COAT));
  await path('M 505 605 C 522 660 524 705 508 748 C 496 790 488 830 470 860 C 468 820 448 800 452 775 C 432 770 438 745 428 735 C 455 715 470 660 468 615 Z', CREAM);
  await line('M 300 972 C 262 915 285 835 352 812', '#5d585c', 5);
  await path('M 462 862 C 470 900 470 935 468 955 C 482 955 500 962 502 978 L 446 978 C 446 930 444 895 462 862 Z', '#38343a');
  await path('M 418 885 C 428 915 428 940 426 957 C 440 957 456 964 458 978 L 404 978 C 402 940 404 905 418 885 Z', '#48434a');
  await path('M 292 955 C 320 940 362 950 374 978 L 288 978 Z', '#38343a');
  // ears, then the head over them
  coat.push(await path('M 360 525 C 350 470 356 420 372 390 C 400 415 425 455 436 500 Z', COAT));
  await path('M 372 390 C 362 410 356 428 355 446 C 370 440 384 438 398 440 C 390 420 382 404 372 390 Z', '#2d2a30');
  coat.push(await path('M 455 500 C 470 455 495 420 525 398 C 535 440 535 500 522 540 Z', COAT));
  await path('M 525 398 C 508 410 496 424 486 440 C 502 440 516 444 530 452 C 531 432 529 414 525 398 Z', '#2d2a30');
  await path('M 470 500 C 484 472 500 452 515 440 C 520 468 518 498 510 522 Z', CREAM);
  await path('M 376 500 C 374 478 374 458 378 440 C 395 458 408 478 416 500 Z', CREAM);
  coat.push(await path('M 350 560 C 348 505 392 470 448 472 C 505 474 540 510 556 545 C 585 570 620 582 652 592 C 640 612 610 625 575 630 C 540 660 492 668 450 658 C 395 650 352 620 350 560 Z', COAT));
  await path('M 352 578 C 380 590 420 590 452 582 C 500 570 545 578 652 592 C 640 612 610 625 575 630 C 540 660 492 668 450 658 C 402 650 366 626 352 578 Z', CREAM);
  await path('M 632 580 C 648 576 662 584 660 595 C 656 606 642 608 632 601 C 626 594 626 585 632 580 Z', '#2a1816');
  await path('M 496 534 C 508 520 530 522 540 536 C 528 546 508 548 496 534 Z', '#2a1816');
  await disc(522, 531, 3.6, 3.6, '#fff7e6');
  await line('M 488 524 C 505 510 528 510 546 524', '#5d585c', 4.5);
  await line('M 576 612 C 592 616 610 612 624 604', '#5d585c', 3);
  for (const d of ['M 590 600 L 668 618', 'M 586 606 L 655 642']) await line(d, CREAM, 1.6);

  await layer('words');
  await run('text.create', { x: 405, y: 1300, text: 'FOX HILL', font: 'Source Sans 3', style: 'Bold', size: 138, color: '#f6ead6', justify: 'center' });
  await run('text.create', { x: 405, y: 1358, text: 'LOOK AT THE FOX TWICE', font: 'Source Sans 3', style: 'Semibold', size: 34, color: '#f4b860', justify: 'center' });
  await rect(345, 1388, 120, 5, '#f4b860');

  console.log(JSON.stringify(await call('document.inspect', { depth: 0 })).slice(0, 600));
  const show = async (names) => { for (const [n, l] of Object.entries(layers)) await run('layer.setProps', { id: l, visible: names.includes(n) }); };
  const save = async (name) => {
    const out = await run('document.export', { format: 'png', artboard: 0, width: 1620, background: 'transparent' });
    if (!out.dataBase64) throw new Error(`no picture: ${JSON.stringify(out).slice(0, 300)}`);
    fs.writeFileSync(`${dir}/${name}.png`, Buffer.from(out.dataBase64, 'base64'));
  };
  for (const name of Object.keys(layers)) { await show([name]); await save(name); }
  await show(['night', 'hills', 'fox', 'words']);
  await run('select.none');
  await run('view.fitAll');
  await run('window.panel', { panel: 'layers' });
  await page.setViewportSize({ width: 1100, height: 1100 });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: `${dir}/ui.png` });
  await browser.close();
})();
