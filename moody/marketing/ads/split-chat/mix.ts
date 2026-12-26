/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ad's sound, built into one 48 kHz stereo WAV with ffmpeg: `node mix.ts --media <folder>
 * [--ad angrier] [--out mix.wav]`.
 *
 * The voice is high-passed and lightly compressed, with no reverb, since a take brings its own room.
 * The music is ducked about 8 dB under it by a sidechain compressor keyed on the voice, with a quick
 * attack and a gentle release, and silent wherever no stretch of it is set; the effects, placed and
 * panned, are ducked less. The whole is brought to -14 LUFS integrated through a limiter run at four
 * times the sample rate, which holds the true peak under -1 dBTP; the gain is found by measuring,
 * since the limiter takes some of it back.
 *
 * A file the config names that is not there is left out and said so.
 * @module
 */
import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, rm } from 'node:fs/promises';
import path from 'node:path';
import { parseArgs, promisify } from 'node:util';
import type { AdConfig, Sound, SoundEffect } from './config.ts';

const run = promisify(execFile);

/** The mix's sample rate. */
const RATE = 48_000;
/** The loudness the mix is mastered to, and the ceiling of its peaks before the limiter's own margin. */
const TARGET = { lufs: -14, ceiling: -2.1 };

/** A source's chain after its input: its cut from the file, what it does to it, then where it lands. */
function chain(sound: Sound, steps: readonly string[]): string {
  const from = sound.in ?? 0;
  const length = sound.until === undefined ? undefined : sound.until - sound.at;
  const fade = sound.fadeOut ?? 0.05;
  return [
    `aresample=${String(RATE)}`,
    'aformat=sample_fmts=fltp:channel_layouts=stereo',
    ...steps,
    `atrim=start=${String(from)}${length === undefined ? '' : `:duration=${String(length)}`}`,
    'asetpts=PTS-STARTPTS',
    ...(sound.fadeIn === undefined ? [] : [`afade=t=in:d=${String(sound.fadeIn)}`]),
    ...(length === undefined ? [] : [`afade=t=out:st=${String(Math.max(0, length - fade))}:d=${String(fade)}`]),
    `volume=${String(sound.gain ?? 0)}dB`,
    `adelay=${String(Math.round(sound.at * 1000))}:all=1`,
  ].join(',');
}

/** An effect's own steps: its rate and its pan. */
function effectSteps(effect: SoundEffect): string[] {
  const rate = effect.rate ?? 1;
  const pan = effect.pan ?? 0;
  return [
    ...(rate === 1 ? [] : [`asetrate=${String(Math.round(RATE * rate))}`, `aresample=${String(RATE)}`]),
    ...(pan === 0 ? [] : [`pan=stereo|c0=${String(Math.min(1, 1 - pan))}*c0|c1=${String(Math.min(1, 1 + pan))}*c1`]),
  ];
}

/** The integrated loudness and the true peak of a file. */
async function measure(file: string): Promise<{ lufs: number; peak: number }> {
  const { stderr } = await run('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-']);
  const lufs = Number(/I:\s+(-?[\d.]+) LUFS/.exec(stderr)?.[1]);
  const peak = Number(/Peak:\s+(-?[\d.]+) dBFS/.exec(stderr)?.[1]);
  if (!Number.isFinite(lufs) || !Number.isFinite(peak)) {
    throw new Error(`No loudness measured for ${file}.`);
  }
  return { lufs, peak };
}

/** Mixes the ad's sound from the files under `media` into `out`, and prints what it measures. */
export async function mix(ad: AdConfig, media: string, out: string): Promise<void> {
  const inputs: string[] = [];
  const graph: string[] = [];
  /** Adds the sounds of one bus, and names its sum. */
  const bus = <T extends Sound>(name: string, sounds: readonly T[], steps: (sound: T) => readonly string[]): string => {
    const labels = sounds.flatMap((sound) => {
      const file = path.resolve(media, sound.file);
      if (!existsSync(file)) {
        console.warn(`Left out of the mix, not found: ${sound.file}`);
        return [];
      }
      const index = inputs.push(file) - 1;
      graph.push(`[${String(index)}:a]${chain(sound, steps(sound))}[s${String(index)}]`);
      return [`[s${String(index)}]`];
    });
    const whole = `apad,atrim=duration=${String(ad.duration)}`;
    graph.push(
      labels.length === 0
        ? `anullsrc=r=${String(RATE)}:cl=stereo,atrim=duration=${String(ad.duration)}[${name}]`
        : `${labels.join('')}amix=inputs=${String(labels.length)}:normalize=0:duration=longest,${whole}[${name}]`,
    );
    return `[${name}]`;
  };
  const voice = bus('voice', ad.sound.voice, () => []);
  const effects = bus('effects', ad.sound.effects, effectSteps);
  const music = bus('music', ad.sound.music, () => []);
  // The voice is levelled as one track, so the pieces of the take and the tone under their joint are treated alike.
  graph.push(`${voice}highpass=f=75,acompressor=threshold=0.125:ratio=2:attack=12:release=220:makeup=1.4,asplit=3[spoken][key][effectkey]`);
  graph.push(`${music}[key]sidechaincompress=threshold=0.025:ratio=2:attack=8:release=380[ducked]`);
  // The effects give way too, less, so that no word is buried under one.
  graph.push(`${effects}[effectkey]sidechaincompress=threshold=0.05:ratio=1.8:attack=8:release=250[under]`);
  graph.push(`[spoken][under][ducked]amix=inputs=3:normalize=0,atrim=duration=${String(ad.duration)}[mixed]`);

  await mkdir(path.dirname(out), { recursive: true });
  const premix = `${out}.premix.wav`;
  await run('ffmpeg', ['-v', 'error', '-y', ...inputs.flatMap((file) => ['-i', file]), '-filter_complex', graph.join(';'), '-map', '[mixed]', '-c:a', 'pcm_f32le', premix]);

  let gain = TARGET.lufs - (await measure(premix)).lufs;
  let result = { lufs: 0, peak: 0 };
  for (let attempt = 0; attempt < 5; attempt += 1) {
    const limit = String(10 ** ((ad.sound.ceiling ?? TARGET.ceiling) / 20));
    const master = `volume=${String(gain)}dB,aresample=${String(RATE * 4)},alimiter=limit=${limit}:attack=4:release=80:level=false,aresample=${String(RATE)}`;
    await run('ffmpeg', ['-v', 'error', '-y', '-i', premix, '-af', master, '-c:a', 'pcm_s16le', out]);
    result = await measure(out);
    if (Math.abs(TARGET.lufs - result.lufs) < 0.15) {
      break;
    }
    gain += TARGET.lufs - result.lufs;
  }
  await rm(premix);
  console.log(`${out}: ${result.lufs.toFixed(1)} LUFS integrated, ${result.peak.toFixed(1)} dBTP true peak`);
}

if (process.argv[1] === import.meta.filename) {
  const { values } = parseArgs({ options: { ad: { type: 'string', default: 'angrier' }, media: { type: 'string' }, out: { type: 'string' } } });
  if (values.media === undefined) {
    throw new Error('--media <folder> is required.');
  }
  const media = path.resolve(values.media);
  const { loadAd } = await import('./load.ts');
  const { ad } = await loadAd(values.ad, media);
  await mix(ad, media, path.resolve(values.out ?? path.join(media, '..', 'out', `${ad.name}.wav`)));
}
