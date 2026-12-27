// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Has the real LightCraft, run in its browser page from the studio's dev server, crop photo.png tight and open it
// again edge by edge: its own exports tight.png, down.png, left.png, right.png, and whole.png, and its window with
// the crop tool open as ui0.png to ui24.png while a mouse drags the upper edge to the top.
//
//   node crop.ts <folder holding photo.png> <address of `npm run dev` in moody/web>
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1100, height: 1100 } });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
    '<body style="margin:0"><script>window.got=[];addEventListener("message",e=>got.push(e.data))</script>' +
    '<iframe src="/engines/lightcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
  await page.goto(`${site}/__host`);
  await page.waitForFunction(() => got.some((m) => m.type === 'lightcraft:ready') && frames[0].lightcraft, null, { timeout: 60000 });
  const run = (id, params) => page.evaluate(async ([i, q]) => frames[0].lightcraft.command(i, JSON.stringify(q)), [id, params]);
  await page.evaluate((b64) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    frames[0].postMessage({ type: 'lightcraft:open', name: 'photo.png', bytes: bytes.buffer }, location.origin);
  }, fs.readFileSync(`${dir}/photo.png`).toString('base64'));
  for (let i = 0, name = ''; i < 60 && name !== 'photo.png'; i++) {
    await page.waitForTimeout(500);
    const photo = JSON.parse(await run('photo.inspect', {}));
    name = photo.file_name || photo.fileName;
  }
  const save = async (name) => {
    await run('app.export', { path: name, format: 'png', colorSpace: 'srgb', conflict: 'overwrite' });
    await page.waitForFunction((f) => got.some((m) => m.type === 'lightcraft:save' && m.name === f), name, { timeout: 30000 });
    const b64 = await page.evaluate((f) => {
      const u = new Uint8Array(got.splice(got.findIndex((m) => m.type === 'lightcraft:save' && m.name === f), 1)[0].bytes);
      let s = '';
      for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
      return btoa(s);
    }, name);
    fs.writeFileSync(`${dir}/${name}`, Buffer.from(b64, 'base64'));
  };
  const rects = { tight: [0.375, 0.37, 0.755, 0.78], down: [0.375, 0.37, 0.755, 0.887], left: [0.1, 0.37, 0.755, 0.887], right: [0.1, 0.37, 0.95, 0.887] };
  await save('whole.png');
  for (const [name, rect] of Object.entries(rects)) {
    await run('crop.set', { rect });
    await save(`${name}.png`);
  }
  await page.mouse.click(550, 550);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(1500);
  // LightCraft's key for the crop tool; in it the whole photo stands at 48 to 731 across and 219 to 731 down.
  // At a device scale above 1 the same drag only moves the crop box, so the window is pictured at 1.
  await page.keyboard.press('c');
  await page.waitForTimeout(3000);
  const x = 407, from = 409, to = 212;
  await page.mouse.move(x, from);
  await page.screenshot({ path: `${dir}/ui0.png` });
  await page.mouse.down();
  for (let i = 1; i <= 24; i++) {
    await page.mouse.move(x, from + (to - from) * (i / 24), { steps: 2 });
    await page.waitForTimeout(350);
    await page.screenshot({ path: `${dir}/ui${i}.png` });
  }
  await page.mouse.up();
  console.log(JSON.stringify(JSON.parse(await run('photo.inspect', {})).settings?.crop ?? null));
  await browser.close();
})();
