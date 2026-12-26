/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Renders an ad to a video, or times of it to a contact sheet.
 *
 * ```
 * node render.ts --media <folder> [--ad angrier] [--clips c] [--words w.json] [--keys k] [--audio a.wav]
 *   [--out file] [--from s] [--to s] [--scale 0.5] [--workers 4] [--still 1,2.5,9] [--serve 5300]
 * ```
 *
 * The media options default to the ad's own, relative to `--media`, and the sound is the ad's own
 * mix (`mix.ts`) unless `--audio` names a file. The page is built with the
 * studio's Vite, served with its media (`server.ts`), and drawn by several browser pages at once,
 * each frame a `window.seek` and a screenshot; the frames reach ffmpeg in order. `--serve` keeps
 * the server up to look at times in a browser (`/?ad=angrier&t=9.5`) instead of rendering.
 * @module
 */
import { spawn, execFile } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { parseArgs, promisify } from 'node:util';
import { playwright } from './browser.ts';
import { FRAME } from './config.ts';
import { loadAd } from './load.ts';
import { mix } from './mix.ts';
import { serve } from './server.ts';

const run = promisify(execFile);
const root = import.meta.dirname;

const { values: flags } = parseArgs({
  options: {
    ad: { type: 'string', default: 'angrier' },
    media: { type: 'string' },
    clips: { type: 'string' },
    words: { type: 'string' },
    keys: { type: 'string' },
    audio: { type: 'string' },
    out: { type: 'string' },
    from: { type: 'string' },
    to: { type: 'string' },
    scale: { type: 'string', default: '1' },
    workers: { type: 'string', default: '4' },
    still: { type: 'string' },
    serve: { type: 'string' },
  },
});

/** Renders what the command line asks for. */
async function main(): Promise<void> {
  if (flags.media === undefined) {
    throw new Error('--media <folder> is required.');
  }
  const media = path.resolve(flags.media);
  const { ad, words } = await loadAd(flags.ad, media, flags.words);
  const cache = path.join(media, '..', 'cache');
  const dist = path.join(cache, 'dist');
  const started = performance.now();
  await run(path.resolve(root, '../../../web/node_modules/.bin/vite'), ['build', '--config', path.join(root, 'vite.config.ts'), '--outDir', dist, '--emptyOutDir']);
  const { server, url } = await serve(
    ad,
    {
      dist,
      clips: path.resolve(media, flags.clips ?? ad.media.clips),
      keys: path.resolve(media, flags.keys ?? ad.media.keys),
      words,
      cache,
    },
    Number(flags.serve ?? 0),
  );
  if (flags.serve !== undefined) {
    console.log(`${url}/?ad=${flags.ad}&t=5`);
    return;
  }
  console.log(`Page built and media decoded in ${((performance.now() - started) / 1000).toFixed(1)} s`);

  const scale = Number(flags.scale);
  const stills = flags.still?.split(',').map(Number);
  const from = Number(flags.from ?? 0);
  const to = Number(flags.to ?? ad.duration);
  const times = stills ?? Array.from({ length: Math.round((to - from) * FRAME.fps) }, (_, index) => from + index / FRAME.fps);
  const out = path.resolve(flags.out ?? path.join(media, '..', 'out', `${ad.name}${stills === undefined ? '.mp4' : '.jpg'}`));
  await mkdir(path.dirname(out), { recursive: true });

  // A wall is WebGL, drawn by the CPU so that every machine draws the same frame.
  const graphics = ad.wall === undefined ? ['--disable-gpu'] : ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'];
  const browser = await playwright().chromium.launch({ args: ['--force-color-profile=srgb', '--font-render-hinting=none', '--disable-partial-raster', '--disable-checker-imaging', ...graphics] });
  const workers = Array.from({ length: Math.min(Number(flags.workers), times.length) }, async () => {
    const page = await browser.newPage({ viewport: { width: FRAME.width, height: FRAME.height }, deviceScaleFactor: FRAME.scale * scale });
    const failures: Error[] = [];
    page.on('pageerror', (error) => {
      failures.push(error);
    });
    await page.goto(`${url}/?ad=${flags.ad}`);
    await page.waitForSelector('body[data-ready]', { timeout: 30_000 }).catch(() => {
      throw failures[0] ?? new Error('The page did not become ready.');
    });
    // A swallow bends a picture of the panel, which only the browser's own screenshot gives faithfully.
    if ((await page.evaluate('window.pose()')) === true) {
      const panel = await page.screenshot({ type: 'png', scale: 'device' });
      await page.evaluate(`window.keep("data:image/png;base64,${panel.toString('base64')}")`);
    }
    return async (t: number): Promise<Buffer> => {
      await page.evaluate(`window.seek(${String(t)})`);
      const failure = failures[0];
      if (failure !== undefined) {
        throw failure;
      }
      return page.screenshot({ type: 'png', scale: 'device' });
    };
  });
  const shooters = await Promise.all(workers);

  let audio = flags.audio;
  if (audio === undefined && stills === undefined) {
    audio = path.join(path.dirname(out), `${ad.name}.wav`);
    await mix(ad, media, audio);
  }
  // A looping ad's last frames fade into its first, which is pictured before the run.
  let opening: string | null = null;
  if (stills === undefined && ad.loop !== undefined && from === 0 && to === ad.duration) {
    opening = path.join(cache, 'opening.png');
    const first = shooters[0];
    if (first !== undefined) {
      await writeFile(opening, await first(0));
    }
  }
  const even = 'scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p';
  const filters =
    opening === null
      ? ['-vf', even]
      : ['-filter_complex', `[1:v]format=rgba,fade=t=in:st=${String(to - (ad.loop ?? 0) - 1 / FRAME.fps)}:d=${String(ad.loop)}:alpha=1[first];[0:v][first]overlay=shortest=1:format=auto,${even}[video]`];
  const encoder =
    stills === undefined
      ? spawn(
          'ffmpeg',
          [
            ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FRAME.fps), '-i', '-'],
            opening === null ? [] : ['-loop', '1', '-framerate', String(FRAME.fps), '-t', String(to), '-i', opening],
            audio === undefined ? [] : ['-ss', String(from), '-i', audio],
            filters,
            opening === null ? [] : ['-map', '[video]', ...(audio === undefined ? [] : ['-map', '2:a'])],
            ['-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-profile:v', 'high'],
            ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'],
            audio === undefined ? [] : ['-c:a', 'aac', '-b:a', '192k'],
            ['-t', String(to - from), '-movflags', '+faststart', out],
          ].flat(),
          { stdio: ['pipe', 'inherit', 'inherit'] as const },
        )
      : null;
  const encoded = encoder === null ? null : once(encoder, 'exit');
  const sheet = path.join(cache, 'stills');
  if (stills !== undefined) {
    await rm(sheet, { recursive: true, force: true });
    await mkdir(sheet, { recursive: true });
  }

  const drawn = new Map<number, Buffer>();
  let next = 0;
  let written = 0;
  let writing = Promise.resolve();
  /** Writes every frame that is next in order. */
  const flush = async (): Promise<void> => {
    for (let frame = drawn.get(written); frame !== undefined; frame = drawn.get(written)) {
      drawn.delete(written);
      if (encoder === null) {
        await writeFile(path.join(sheet, `${String(written).padStart(3, '0')}.png`), frame);
      } else if (!encoder.stdin.write(frame)) {
        await once(encoder.stdin, 'drain');
      }
      written += 1;
    }
  };
  await Promise.all(
    shooters.map(async (shoot) => {
      while (next < times.length) {
        const index = next;
        next += 1;
        drawn.set(index, await shoot(times[index] ?? 0));
        writing = writing.then(flush);
        await writing;
      }
    }),
  );
  await writing;
  await browser.close();
  server.close();

  if (encoder === null) {
    const columns = Math.min(6, times.length);
    const rows = Math.ceil(times.length / columns);
    await run('ffmpeg', ['-v', 'error', '-y', '-framerate', '1', '-i', path.join(sheet, '%03d.png'), '-vf', `scale=432:768:flags=lanczos,tile=${String(columns)}x${String(rows)}:padding=8:color=0x666666`, '-frames:v', '1', '-q:v', '2', out]);
  } else {
    encoder.stdin.end();
    await encoded;
    if (encoder.exitCode !== 0) {
      throw new Error(`ffmpeg failed with ${String(encoder.exitCode)}.`);
    }
  }
  console.log(`${out}: ${String(times.length)} frames in ${((performance.now() - started) / 1000).toFixed(1)} s`);
}

await main();
