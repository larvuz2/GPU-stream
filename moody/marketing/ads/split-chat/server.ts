/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ad page's server: the built page, the clips' frames, the card pictures, and a manifest of
 * the media (`src/media.ts` reads it).
 *
 * Each clip is decoded once into JPEG frames at the ad's frame rate and size, kept in a cache
 * folder keyed by the source file's size and time, so a replaced clip is decoded again. JPEG is read
 * by browsers with the BT.601 matrix, so the frames are converted to it from whatever the clip
 * says it is in, BT.709 where it says nothing.
 *
 * Every address is looked up in a table the server filled itself; none is joined into a path.
 * @module
 */
import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rename, rm, stat } from 'node:fs/promises';
import { createServer, type Server } from 'node:http';
import path from 'node:path';
import { promisify } from 'node:util';
import { FRAME, shotsOf, type AdConfig, type Shot } from './config.ts';

const run = promisify(execFile);

/** Where the media is read from and kept. */
export interface Folders {
  /** The built page. */
  dist: string;
  /** The clips. */
  clips: string;
  /** The card pictures. */
  keys: string;
  /** The voice's word times. */
  words: string;
  /** Where decoded frames are kept. */
  cache: string;
}

/** The content types served, by extension. */
const TYPES: Readonly<Record<string, string>> = {
  '.css': 'text/css',
  '.html': 'text/html; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webp': 'image/webp',
  '.woff2': 'font/woff2',
};

/** The extensions a picture may have. */
const PICTURES = ['.png', '.jpg', '.jpeg', '.webp'];

/** The first file of a folder that carries a name under any of the extensions. */
function find(folder: string, name: string, extensions: readonly string[]): string {
  const file = extensions.map((extension) => path.join(folder, name + extension)).find((one) => existsSync(one));
  if (file === undefined) {
    throw new Error(`No ${name} (${extensions.join(', ')}) in ${folder}.`);
  }
  return file;
}

/** Decodes a clip into the cache, and answers where its frames are and how many there are. */
async function framesOf(source: string, cache: string, scale: number = FRAME.scale): Promise<{ folder: string; count: number }> {
  const made = await stat(source);
  const folder = path.join(cache, `${path.basename(source, path.extname(source))}-${String(made.size)}-${String(Math.round(made.mtimeMs))}-${String(scale)}`);
  if (!existsSync(folder)) {
    const probe = await run('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_space', '-of', 'csv=p=0', source]);
    const matrix = /bt470bg|smpte170m/.test(probe.stdout) ? 'bt601' : 'bt709';
    const width = String(FRAME.width * scale);
    const height = String(FRAME.height * scale);
    const filter = `fps=${String(FRAME.fps)},scale=${width}:${height}:force_original_aspect_ratio=increase:flags=lanczos:in_color_matrix=${matrix}:out_color_matrix=bt601:out_range=pc,crop=${width}:${height},format=yuvj420p`;
    const partial = `${folder}.partial`;
    await rm(partial, { recursive: true, force: true });
    await mkdir(partial, { recursive: true });
    await run('ffmpeg', ['-v', 'error', '-i', source, '-vf', filter, '-q:v', '2', path.join(partial, '%04d.jpg')]);
    await rename(partial, folder);
  }
  return { folder, count: (await readdir(folder)).length };
}

/** A square cut out of a picture, made once per picture and cut. */
async function tileOf(source: string, crop: { x: number; y: number; width: number }, cache: string): Promise<string> {
  const made = await stat(source);
  const file = path.join(cache, `tile-${path.basename(source, path.extname(source))}-${String(Math.round(made.mtimeMs))}-${String(crop.x)}-${String(crop.y)}-${String(crop.width)}.jpg`);
  if (!existsSync(file)) {
    const side = `iw*${String(crop.width)}`;
    const filter = `crop=w=${side}:h=${side}:x=iw*${String(crop.x)}-out_w/2:y=ih*${String(crop.y)}-out_h/2,scale=480:480:flags=lanczos`;
    await mkdir(cache, { recursive: true });
    await run('ffmpeg', ['-v', 'error', '-y', '-i', source, '-vf', filter, '-q:v', '2', file]);
  }
  return file;
}

/** A still picture as a clip frame, at the frame's size. */
async function stillOf(source: string, cache: string): Promise<string> {
  const made = await stat(source);
  const file = path.join(cache, `still-${path.basename(source, path.extname(source))}-${String(Math.round(made.mtimeMs))}.jpg`);
  if (!existsSync(file)) {
    const size = `${String(FRAME.width * FRAME.scale)}:${String(FRAME.height * FRAME.scale)}`;
    await mkdir(cache, { recursive: true });
    await run('ffmpeg', ['-v', 'error', '-y', '-i', source, '-vf', `scale=${size}:force_original_aspect_ratio=increase:flags=lanczos,crop=${size}`, '-q:v', '2', file]);
  }
  return file;
}

/** The pictures a clip is shown with, one per frame: the clip's own, or the shot's stills until it is made. */
async function clipFrames(shot: Shot, folders: Folders): Promise<string[]> {
  const extensions = ['.mp4', '.mov', '.webm'];
  if (shot.stills === undefined || extensions.some((extension) => existsSync(path.join(folders.clips, shot.clip + extension)))) {
    const { folder, count } = await framesOf(find(folders.clips, shot.clip, extensions), folders.cache);
    return Array.from({ length: count }, (_, frame) => path.join(folder, `${String(frame + 1).padStart(4, '0')}.jpg`));
  }
  console.log(`${shot.clip}: no clip yet, showing ${shot.stills.map(([name]) => name).join(', ')}`);
  const pictures = await Promise.all(
    shot.stills.map(async ([name, seconds]) => {
      const still = await stillOf(find(folders.keys, name, PICTURES), folders.cache);
      return Array.from({ length: Math.round(seconds * FRAME.fps) }, () => still);
    }),
  );
  return pictures.flat();
}

/** Reads every file under the built page into a table of addresses. */
async function pageFiles(dist: string): Promise<Map<string, string>> {
  const files = new Map<string, string>();
  for (const entry of await readdir(dist, { recursive: true, withFileTypes: true })) {
    if (entry.isFile()) {
      const file = path.join(entry.parentPath, entry.name);
      files.set(`/${path.relative(dist, file).split(path.sep).join('/')}`, file);
    }
  }
  return files;
}

/** Decodes the ad's media and serves it beside the built page on a free port, or `port`. */
export async function serve(ad: AdConfig, folders: Folders, port = 0): Promise<{ server: Server; url: string }> {
  /** What each screen's candidates resolved to, kept so that a file arriving meanwhile changes nothing. */
  const resolved = new Map<string, string>();
  /** The first of a screen's candidate clips that is there. */
  const clipName = (list: readonly string[]): string => {
    const known = resolved.get(list.join(' '));
    if (known !== undefined) {
      return known;
    }
    const media = path.dirname(folders.clips);
    const name = list.find((one) => ['.mp4', '.mov', '.webm'].some((extension) => existsSync(path.join(media, one + extension))));
    if (name === undefined) {
      throw new Error(`None of ${list.join(', ')} is in ${media}.`);
    }
    resolved.set(list.join(' '), name);
    return name;
  };
  const files = await pageFiles(folders.dist);
  // One per clip, the first that shows it, which lists its stills.
  const shots = [...new Map([...shotsOf(ad)].reverse().map((shot) => [shot.clip, shot])).values()];
  const clips: Record<string, number> = {};
  // Three decoders at a time leaves the machine usable and is as fast as more.
  for (let at = 0; at < shots.length; at += 3) {
    await Promise.all(
      shots.slice(at, at + 3).map(async (shot) => {
        const frames = await clipFrames(shot, folders);
        clips[shot.clip] = frames.length;
        for (const [index, file] of frames.entries()) {
          files.set(`/m/clip/${encodeURIComponent(shot.clip)}/${String(index + 1).padStart(4, '0')}.jpg`, file);
        }
      }),
    );
  }
  // A wall's screens are small, all but the hero's, so their frames are decoded at half the size.
  const wall = ad.wall;
  if (wall !== undefined) {
    const media = path.dirname(folders.clips);
    const hero = [...(wall.tiles[wall.hero]?.clips ?? []), ...wall.cutClips, ...wall.wallClips];
    for (const list of [...wall.tiles.map((tile) => tile.clips), wall.cutClips, wall.wallClips, ...wall.pool]) {
      const name = clipName(list);
      if (clips[name] !== undefined) {
        continue;
      }
      const source = find(media, name, ['.mp4', '.mov', '.webm']);
      const { folder, count } = await framesOf(source, folders.cache, list.some((one) => hero.includes(one)) ? FRAME.scale : FRAME.scale / 2);
      clips[name] = count;
      for (let frame = 1; frame <= count; frame += 1) {
        const file = `${String(frame).padStart(4, '0')}.jpg`;
        files.set(`/m/clip/${encodeURIComponent(name)}/${file}`, path.join(folder, file));
      }
    }
  }
  for (const item of ad.chat) {
    if (item.kind === 'card' && item.card.kind === 'pick') {
      for (const tile of item.card.tiles) {
        files.set(`/m/key/${encodeURIComponent(tile.image)}`, await tileOf(find(folders.keys, tile.image, PICTURES), tile.crop ?? item.card.crop, folders.cache));
      }
    }
  }
  for (const item of ad.chat) {
    if (item.kind === 'part' && item.part.type === 'season') {
      for (const image of [...item.part.episodes.map((episode) => episode.image), ...item.part.later.flatMap((season) => season.images)]) {
        files.set(`/m/still/${encodeURIComponent(image)}`, await stillOf(find(folders.keys, image, PICTURES), folders.cache));
      }
    }
  }
  const names = wall === undefined ? {} : Object.fromEntries([...wall.tiles.map((tile) => tile.clips), wall.cutClips, wall.wallClips, ...wall.pool].map((list) => [list.join(' '), clipName(list)]));
  const manifest = JSON.stringify({ clips, names, words: JSON.parse(await readFile(folders.words, 'utf8')) as unknown });
  const server = createServer((request, response) => {
    const address = new URL(request.url ?? '/', 'http://localhost').pathname;
    if (address === '/m/manifest.json') {
      response.writeHead(200, { 'Content-Type': 'application/json' }).end(manifest);
      return;
    }
    const file = files.get(address === '/' ? '/index.html' : address);
    if (file === undefined) {
      response.writeHead(404).end();
      return;
    }
    readFile(file).then(
      (body) => {
        response.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] ?? 'application/octet-stream' }).end(body);
      },
      () => {
        response.writeHead(500).end();
      },
    );
  });
  await new Promise<void>((resolve) => server.listen(port, '127.0.0.1', resolve));
  const address = server.address();
  return { server, url: `http://127.0.0.1:${String(typeof address === 'object' && address !== null ? address.port : port)}` };
}
