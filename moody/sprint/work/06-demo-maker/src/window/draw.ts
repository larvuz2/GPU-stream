// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Draws the pictures of V91 from stage.html: `node draw.ts <folder>` writes face.mp4, soup.mp4, chair.mp4, and
// dog.mp4 at 30 fps; `node draw.ts <folder> still` writes one picture of each instead.
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const [dir, mode] = process.argv.slice(2);
const SECONDS = { face: 6, soup: 4, chair: 4, dog: 4 };

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto(`file://${__dirname}/stage.html`);
  for (const [name, seconds] of Object.entries(SECONDS)) {
    const shot = async (t) => Buffer.from(await page.evaluate(([n, at]) => window.frame(n, at), [name, t]), 'base64');
    if (mode === 'still') {
      fs.writeFileSync(`${dir}/${name}.jpg`, await shot(0.6));
      continue;
    }
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264',
      '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', `${dir}/${name}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < seconds * 30; i++) {
      if (!ff.stdin.write(await shot(i / 30))) await new Promise((done) => ff.stdin.once('drain', done));
    }
    ff.stdin.end();
    await new Promise((done) => ff.on('close', done));
    console.log(name);
  }
  await browser.close();
})();
