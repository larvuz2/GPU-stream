// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Has the real VectorCraft, run in its browser page from the studio's dev server, draw V111's four discs, each with a
// quarter cut out, export one disc alone, and photograph its window: the cuts facing each other, and the same in
// outline view.
//
//   node draw.ts <output folder> <address of `npm run dev` in moody/web>
//
// The page is 1080x1920 points, so a disc's center and radius here are the film's own (`stage.html`).
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site] = process.argv.slice(2);
const R = 170, INK = '#221d35', PAPER = '#efe6d2';

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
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
  await run('file.new', { name: 'square-nobody-drew', width: 1080, height: 1920, units: 'Points' });
  const back = (await run('shape.rectangle', { x: 0, y: 0, width: 1080, height: 1920 })).id;
  await run('paint.setFill', { ids: [back], color: PAPER });
  await run('paint.setStroke', { ids: [back], none: true });

  // A disc about (x, y) whose missing quarter lies toward (sx, sy), each of them -1 or 1
  const bitten = async (x, y, sx, sy) => {
    const k = 0.5522847 * R;
    const at = (u, v) => `${x + u * sx} ${y + v * sy}`;
    const d = `M ${at(0, 0)} L ${at(R, 0)} C ${at(R, -k)} ${at(k, -R)} ${at(0, -R)} C ${at(-k, -R)} ${at(-R, -k)} ${at(-R, 0)} `
      + `C ${at(-R, k)} ${at(-k, R)} ${at(0, R)} Z`;
    const id = (await run('path.create', { d })).id;
    await run('paint.setFill', { ids: [id], color: INK });
    await run('paint.setStroke', { ids: [id], none: true });
    return id;
  };
  await bitten(260, 620, 1, 1);
  await bitten(820, 620, -1, 1);
  await bitten(260, 1180, 1, -1);
  await bitten(820, 1180, -1, -1);

  const save = async (name, params) => {
    const out = await run('document.export', { format: 'png', artboard: 0, ...params });
    if (!out.dataBase64) throw new Error(`no picture: ${JSON.stringify(out).slice(0, 300)}`);
    fs.writeFileSync(`${dir}/${name}.png`, Buffer.from(out.dataBase64, 'base64'));
  };
  await save('art', { width: 1080 });
  await run('select.none');
  await run('view.fitAll');
  await page.setViewportSize({ width: 1100, height: 1100 });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: `${dir}/ui.png` });
  // The proof shows the four discs alone: the paper is taken out, and the app's own view setting hides the page's edge.
  await run('select.set', { ids: [back] });
  await run('edit.clear');
  await run('select.none');
  await run('view.outline');
  await run('view.artboards');
  await page.setViewportSize({ width: 1100, height: 800 });
  await page.waitForTimeout(1000);
  await run('view.setZoom', { zoom: 31, center: [540, 900] });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: `${dir}/outline.png` });
  await browser.close();
})();
