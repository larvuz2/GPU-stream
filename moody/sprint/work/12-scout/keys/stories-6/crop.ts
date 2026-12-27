// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Has the real LightCraft crop photo.png tight and open it again edge by edge, and takes the crop tool's window.
// After the seat 06 script src/nobody/develop.ts.
//
//   node crop.ts <folder holding photo.png> <address of moody/web's dev server> <files | window | drag>
const { chromium } = require('playwright');
const fs = require('fs');
const [dir, site, what] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1100, height: 1100 } });
  await page.route('**/__host', (route) => route.fulfill({ contentType: 'text/html', body:
    '<body style="margin:0"><script>window.got=[];addEventListener("message",e=>got.push(e.data))</script>' +
    '<iframe src="/engines/lightcraft/index.html?host=parent" style="width:100%;height:100vh;border:0"></iframe>' }));
  await page.goto(`${site}/__host`);
  await page.waitForFunction(() => got.some((m) => m.type === 'lightcraft:ready') && frames[0].lightcraft, null, { timeout: 60000 });
  const run = (id, params) => page.evaluate(async ([i, q]) => {
    try { return await frames[0].lightcraft.command(i, JSON.stringify(q)); } catch (e) { return `ERR ${e}`; }
  }, [id, params]);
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
  const rects = { tight: [.375, .37, .755, .78], down: [.375, .37, .755, .95], left: [.1, .37, .755, .95], right: [.1, .37, .95, .95] };
  if (what === 'files') {
    await save('whole.png');
    for (const [name, rect] of Object.entries(rects)) {
      await run('crop.set', { rect });
      await save(`${name}.png`);
    }
    await run('crop.reset', {});
    await save('reset.png');
    await browser.close();
    return;
  }
  await run('crop.set', { rect: what === 'drag' ? rects.right : rects.tight });
  await page.mouse.click(550, 550);
  await page.keyboard.press('Escape');
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${dir}/ui-tight.png` });
  // the crop tool's icon, in a window of 1100 x 1100
  await page.mouse.click(1077, 170);
  await page.waitForTimeout(1500);
  await page.screenshot({ path: `${dir}/ui-crop.png` });
  if (what === 'drag') {
    // the photo stands at 48 to 732 across and 220 to 732 down, so the middle of the upper edge is here
    const [x, y] = [48 + 684 * 0.525, 220 + 512 * 0.37];
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x, 212, { steps: 20 });
    await page.mouse.up();
    await page.waitForTimeout(1000);
    await page.screenshot({ path: `${dir}/ui-dragged.png` });
    console.log(JSON.stringify(JSON.parse(await run('photo.inspect', {})).settings?.crop ?? null));
  }
  await browser.close();
})();
