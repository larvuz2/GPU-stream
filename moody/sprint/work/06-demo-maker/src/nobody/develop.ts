// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Has the real LightCraft, run in its browser page from the studio's dev server, develop photo.png into each state
// of states.json, and writes its own full-size JPEG export of each as <folder>/s<n>.jpg.
//
//   node develop.ts <folder holding photo.png and states.json> <address of `npm run dev` in moody/web> [command...]
//
// Each `command` is run before ui.png is taken, as `section.light section.color` folds one panel section and opens
// the next.
//
// It ends by writing ui.png, LightCraft's own window holding the last state.
// A state is a set of `develop.set` values; a control it does not name stays where the state before left it.
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site, ...commands] = process.argv.slice(2);
(async () => {
  const states = JSON.parse(fs.readFileSync(`${dir}/states.json`, 'utf8'));
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1.5 });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
    '<script>window.got=[];addEventListener("message",e=>got.push(e.data))</script>' +
    '<iframe src="/engines/lightcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
  await page.goto(`${site}/__host`);
  await page.waitForFunction(() => got.some((m) => m.type === 'lightcraft:ready') && frames[0].lightcraft, null, { timeout: 60000 });
  const run = (id, params) => page.evaluate(async ([i, q]) => frames[0].lightcraft.command(i, JSON.stringify(q)), [id, params]);
  await page.evaluate((b64) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    frames[0].postMessage({ type: 'lightcraft:open', name: 'photo.png', bytes: bytes.buffer }, location.origin);
  }, fs.readFileSync(`${dir}/photo.png`).toString('base64'));
  let photo = {};
  for (let i = 0; i < 40 && photo.file_name !== 'photo.png' && photo.fileName !== 'photo.png'; i++) {
    await page.waitForTimeout(500);
    photo = JSON.parse(await run('photo.inspect', {}));
  }
  for (const [n, values] of states.entries()) {
    await run('develop.set', { values });
    const name = `s${n}.jpg`;
    await run('app.export', { path: name, format: 'jpeg', colorSpace: 'srgb', quality: 92, conflict: 'overwrite' });
    await page.waitForFunction((f) => got.some((m) => m.type === 'lightcraft:save' && m.name === f), name, { timeout: 30000 });
    const b64 = await page.evaluate((f) => {
      const at = got.findIndex((m) => m.type === 'lightcraft:save' && m.name === f);
      const [{ bytes }] = got.splice(at, 1);
      let s = '';
      const u = new Uint8Array(bytes);
      for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768));
      return btoa(s);
    }, name);
    fs.writeFileSync(`${dir}/${name}`, Buffer.from(b64, 'base64'));
    if (n % 25 === 0) console.log(`${n + 1}/${states.length}`);
  }
  // LightCraft's own window with the last state in it, its first-start tour skipped, for the shot that shows the tab
  await page.setViewportSize({ width: 1100, height: 1100 });
  await page.waitForTimeout(1500);
  await page.mouse.click(550, 550);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(2500);
  for (const command of commands) await run(command, {});
  await page.waitForTimeout(2500);
  await page.screenshot({ path: `${dir}/ui.png` });
  await browser.close();
})();
