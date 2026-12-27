// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Has the real VectorCraft put five steps between a circle and a square with Blend, and exports before and after.
// After the seat 06 script src/king/draw.ts.
//
//   node blend.ts <output folder> <address of moody/web's dev server>
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1000, height: 1000 } });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
    '<iframe src="/engines/vectorcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
  await page.goto(`${site}/__host`);
  await page.waitForFunction(() => frames[0].vectorcraft, null, { timeout: 60000 });
  const ask = async (method, params) => JSON.parse(await page.evaluate(async ([m, q]) => {
    const v = await frames[0].vectorcraft.request(m, q);
    return typeof v === 'string' ? v : JSON.stringify(v ?? null);
  }, [method, params]));
  const run = (command, params = {}) => ask('engine.execute', { command, params });
  await run('file.new', { name: 'two', width: 1400, height: 500, units: 'Points' });
  // The circle's four points lie where the square has its corners; at its top, bottom, and sides the steps come out crooked.
  const [r, q] = [70, 70 * Math.SQRT1_2];
  const c = q * 0.5523;
  const round = await run('path.create', { d: `M ${150 - q} ${250 - q} C ${150 - q + c} ${250 - q - c} ${150 + q - c} ${250 - q - c} ${150 + q} ${250 - q} C ${150 + q + c} ${250 - q + c} ${150 + q + c} ${250 + q - c} ${150 + q} ${250 + q} C ${150 + q - c} ${250 + q + c} ${150 - q + c} ${250 + q + c} ${150 - q} ${250 + q} C ${150 - q - c} ${250 + q - c} ${150 - q - c} ${250 - q + c} ${150 - q} ${250 - q} Z` });
  const square = await run('path.create', { d: `M ${1250 - r} ${250 - r} L ${1250 + r} ${250 - r} L ${1250 + r} ${250 + r} L ${1250 - r} ${250 + r} Z` });
  for (const [id, color] of [[round.id, '#e8503a'], [square.id, '#3a6fd0']]) {
    await run('paint.setFill', { ids: [id], color });
    await run('paint.setStroke', { ids: [id], none: true });
  }
  const save = async (name) => {
    const out = await run('document.export', { format: 'png', artboard: 0, width: 1400 });
    fs.writeFileSync(`${dir}/${name}.png`, Buffer.from(out.dataBase64, 'base64'));
  };
  await save('two');
  console.log(JSON.stringify(await run('object.blend.make', { ids: [round.id, square.id], steps: 5 })).slice(0, 400));
  await save('seven');
  await run('view.fitAll');
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${dir}/window.png` });
  await browser.close();
})();
