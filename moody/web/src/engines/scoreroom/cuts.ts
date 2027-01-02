/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Where a film's cuts are, from very small pictures of it.
 *
 * Two parts. {@link findCuts} is the rule, with no element in it: a coarse run of small frames
 * gives the places where the picture changed much for this film, and each is closed in on by
 * halving, reading the frame in the middle, until it lies within one frame. It is a cut where the
 * change across that one frame is large and much larger than across the frames either side of it,
 * which a pan or a splash is not, or, in the dark, where a shot that stands still gives way at once
 * to more than the motion that follows, and where the picture a little later is still another one, which
 * a flash is not (the coarse frames either side of the change show that). A fade has no such frame.
 * The difference of two frames is the mean of what their pixels differ by and what their color
 * histograms differ by. Two night shots differ by a few levels of 255 whatever they show, so two
 * dark frames are compared by the square roots of their levels, which spreads the shadows out, and a
 * third of the change is asked of them.
 *
 * {@link filmCuts} reads the frames, from videos of its own on the film's address, never the one
 * being watched. The coarse run plays the film muted and fast, taking the frames as they are
 * shown (`requestVideoFrameCallback`), several times quicker than seeking to each; a film too long
 * for that, or a browser that hands over no frames, is sampled by seeking. The halving seeks, on
 * {@link LANES} videos at once, since most of a seek is waiting for one decoder.
 * @module
 */

/** A small picture of the film. */
export interface Frame {
  /** The time it shows at. */
  atSec: number;
  /** Its pixels, four bytes each: red, green, blue, and one not read. */
  pixels: Uint8Array | Uint8ClampedArray;
  /** The picture's own time, where the reader knows it: the start of the frame showing at {@link atSec}. */
  shownSec?: number;
}

/** Reads the frame showing at a time. */
export type ReadFrame = (atSec: number) => Promise<Frame>;

/** The length of the shortest frame looked for. */
const FRAME_SEC = 1 / 24;
/** The closest two scenes may start. */
const SCENE_LEAST_SEC = 1;
/** The most scenes a film is given. */
export const SCENES_MOST = 24;
/** The least a picture changes over a cut. */
const CUT_LEAST = 0.1;
/** The least change between coarse frames that is looked into, and how far above the film's usual one. */
const CANDIDATE_LEAST = 0.08;
const CANDIDATE_OVER = 1.5;
/** How much larger than the change either side of it a cut's change is. */
const ABRUPT = 2.5;
/** How much larger it is in the dark where one side of it stands still: than that side's, and than the other's. */
const STILL = 8;
const ONSET = 1.1;
/** The most places looked into. */
const CANDIDATES_MOST = 60;

/** A frame is dark whose levels are under this on average, a tenth of full light. */
const DARK = 25;
/** The share of the change asked of two dark frames: a cut to another few lines of light is one. */
const DARK_SHARE = 1 / 3;
/** The least levels some pixel of a dark frame changes by over a cut: a fade's last frames go by fewer, however much lifting them makes of it. */
const DARK_STEP = 6;
/** Added to a level before its root is taken, which keeps black and the level over it close, where a fade ends. */
const TOE = 1;
/** The level each level of a dark frame is compared as. */
const LIFTED = Uint8Array.from({ length: 256 }, (_, level) => Math.round(255 * (Math.sqrt((level + TOE) / 255) - Math.sqrt(TOE / 255))));
const PLAIN = Uint8Array.from({ length: 256 }, (_, level) => level);

/** The side of the small pictures. */
const SIDE = 32;
/** Videos seeking at once. */
export const LANES = 3;
/** How much faster than itself a film is played through, and the most a browser will. */
const RATE = 8;
const RATE_MOST = 16;
/** The longest the playing through may take before the film is sampled by seeking instead. */
const PLAY_MOST_SEC = 20;
/** The coarse step where frames are sought, and the most frames sought for it. */
const STEP_SEC = 0.25;
const SEEKS_MOST = 150;
/** How long no frame may come while playing before the seeking takes over. */
const STALLED_MS = 3000;

/** Whether two frames are dark. */
function areDark(...frames: readonly [Frame['pixels'], Frame['pixels']]): boolean {
  return frames.every((pixels) => {
    let sum = 0;
    for (let index = 0; index < pixels.length; index += 4) {
      sum += (pixels[index] ?? 0) + (pixels[index + 1] ?? 0) + (pixels[index + 2] ?? 0);
    }
    return sum < DARK * 3 * (pixels.length / 4);
  });
}

/**
 * How much two frames differ, 0 (the same) to 1.
 *
 * @param one A frame's pixels.
 * @param other The other's, as many.
 * @param dark Whether their shadows are lifted first: where both are dark, unless it is said.
 * @returns The mean of the pixel difference and the histogram difference.
 */
export function difference(one: Frame['pixels'], other: Frame['pixels'], dark = areDark(one, other)): number {
  const levels = dark ? LIFTED : PLAIN;
  const bins = new Int32Array(3 * 16);
  let pixels = 0;
  let sum = 0;
  for (let index = 0; index < one.length; index += 4) {
    for (let color = 0; color < 3; color += 1) {
      const a = levels[one[index + color] ?? 0] ?? 0;
      const b = levels[other[index + color] ?? 0] ?? 0;
      sum += Math.abs(a - b);
      bins[color * 16 + (a >> 4)] = (bins[color * 16 + (a >> 4)] ?? 0) + 1;
      bins[color * 16 + (b >> 4)] = (bins[color * 16 + (b >> 4)] ?? 0) - 1;
    }
    pixels += 1;
  }
  const moved = bins.reduce((total, count) => total + Math.abs(count), 0);
  return (sum / (pixels * 3 * 255) + moved / (pixels * 3 * 2)) / 2;
}

/** How much two frames change, as a share of what is asked of a change `least` large. */
function changed(one: Frame, other: Frame, least: number): number {
  const dark = areDark(one.pixels, other.pixels);
  return difference(one.pixels, other.pixels, dark) / (least * (dark ? DARK_SHARE : 1));
}

/**
 * Closes in on the largest change between two frames, and says whether it is a cut.
 *
 * @param from The earlier frame.
 * @param to The later.
 * @param around The frames before `from` and after `to`.
 * @param read Reads a frame.
 * @returns The time of the first frame of the new shot and how large the change is, or `null` for no cut.
 */
async function closeIn(from: Frame, to: Frame, around: readonly [Frame, Frame], read: ReadFrame): Promise<{ atSec: number; size: number } | null> {
  let low = from;
  let high: Frame = to;
  // A cut's two sides differ however close in: what has stopped differing was gradual.
  while (high.atSec - low.atSec > FRAME_SEC * 1.001 && changed(low, high, CUT_LEAST) >= 1) {
    const atSec = (low.atSec + high.atSec) / 2;
    const middle = { ...(await read(atSec)), atSec };
    if (difference(low.pixels, middle.pixels) >= difference(middle.pixels, high.pixels)) {
      high = middle;
    } else {
      low = middle;
    }
  }
  if (changed(low, high, CUT_LEAST) < 1 || high.atSec - low.atSec > FRAME_SEC * 1.001) {
    return null;
  }
  const dark = areDark(low.pixels, high.pixels);
  if (dark && !low.pixels.some((level, index) => index % 4 < 3 && Math.abs(level - (high.pixels[index] ?? 0)) >= DARK_STEP)) {
    return null;
  }
  const size = difference(low.pixels, high.pixels, dark);
  const before = difference((await read(Math.max(0, low.atSec - 2 * FRAME_SEC))).pixels, low.pixels, dark);
  const after = difference(high.pixels, (await read(high.atSec + 2 * FRAME_SEC)).pixels, dark);
  const [still, moving] = before < after ? [before, after] : [after, before];
  if (size < ABRUPT * moving && (!dark || size < STILL * still || size < ONSET * moving)) {
    return null;
  }
  return changed(around[0], around[1], CUT_LEAST) < 1 ? null : { atSec: high.shownSec ?? high.atSec, size };
}

/**
 * Says where the cuts are.
 *
 * @param coarse Frames through the film in order, about a quarter second apart.
 * @param durationSec The film's length.
 * @param read Reads the frame at any time; asked for up to {@link LANES} at once.
 * @returns The times the new shots start, in order: none within a second of another or of either end, and at
 *   most one fewer than {@link SCENES_MOST}, the largest changes kept.
 */
export async function findCuts(coarse: readonly Frame[], durationSec: number, read: ReadFrame): Promise<number[]> {
  const changes = coarse.slice(1).map((to, index) => {
    const from = coarse[index] ?? to;
    const around: [Frame, Frame] = [coarse[index - 1] ?? from, coarse[index + 2] ?? to];
    return { from, to, around, size: changed(from, to, CANDIDATE_LEAST) };
  });
  const usual = [...changes].sort((one, other) => one.size - other.size)[Math.floor(changes.length / 2)]?.size ?? 0;
  const least = Math.max(1, usual * CANDIDATE_OVER);
  const waiting = changes
    .filter((change) => change.size >= least)
    .sort((one, other) => other.size - one.size)
    .slice(0, CANDIDATES_MOST);
  const found: { atSec: number; size: number }[] = [];
  const lane = async (): Promise<void> => {
    for (let next = waiting.shift(); next !== undefined; next = waiting.shift()) {
      const cut = await closeIn(next.from, next.to, next.around, read);
      if (cut !== null) {
        found.push(cut);
      }
    }
  };
  await Promise.all(Array.from({ length: LANES }, lane));
  const kept: number[] = [];
  for (const { atSec } of found.sort((one, other) => other.size - one.size || one.atSec - other.atSec)) {
    const apart = kept.every((other) => Math.abs(other - atSec) >= SCENE_LEAST_SEC);
    if (kept.length < SCENES_MOST - 1 && apart && atSec >= SCENE_LEAST_SEC && atSec <= durationSec - SCENE_LEAST_SEC) {
      kept.push(atSec);
    }
  }
  return kept.sort((one, other) => one - other);
}

/**
 * Waits for one of a video's events.
 *
 * @param video The element.
 * @param name The event.
 * @param signal Gives up.
 * @returns A promise of the event, rejected on the element's error or the signal.
 */
function event(video: HTMLVideoElement, name: string, signal: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    const settle = (ok: boolean): void => {
      video.removeEventListener(name, done);
      video.removeEventListener('error', failed);
      signal.removeEventListener('abort', failed);
      if (ok) {
        resolve();
      } else {
        reject(new Error('The film could not be read.'));
      }
    };
    const done = (): void => {
      settle(true);
    };
    const failed = (): void => {
      settle(false);
    };
    video.addEventListener(name, done);
    video.addEventListener('error', failed);
    signal.addEventListener('abort', failed);
    if (signal.aborted) {
      failed();
    }
  });
}

/**
 * A video and canvas of the search's own.
 *
 * @param address The film's address.
 * @param signal Gives up.
 * @returns The video, ready, and what reads the picture it shows.
 */
async function reader(address: string, signal: AbortSignal): Promise<{ video: HTMLVideoElement; take: (toldSec: number) => Frame }> {
  const video = document.createElement('video');
  video.muted = true;
  video.preload = 'auto';
  const canvas = document.createElement('canvas');
  canvas.width = SIDE;
  canvas.height = SIDE;
  const context = canvas.getContext('2d', { willReadFrequently: true });
  if (context === null) {
    throw new Error('The film could not be read.');
  }
  const loaded = event(video, 'loadeddata', signal);
  video.src = address;
  await loaded;
  return {
    video,
    take: (toldSec) => {
      // A playing video has moved on by the time it is drawn, more than a frame at speed; a
      // `VideoFrame` of it keeps the picture and its time together.
      const held = 'VideoFrame' in window ? new VideoFrame(video) : null;
      context.drawImage(held ?? video, 0, 0, SIDE, SIDE);
      const atSec = held === null ? toldSec : held.timestamp / 1e6;
      held?.close();
      return { atSec, pixels: context.getImageData(0, 0, SIDE, SIDE).data };
    },
  };
}

/**
 * Plays a film through and takes each frame shown.
 *
 * @param source The reader, at the film's start.
 * @param rate How fast.
 * @param signal Gives up.
 * @returns The frames, or `null` where they stopped coming before the end.
 */
function playThrough(source: Awaited<ReturnType<typeof reader>>, rate: number, signal: AbortSignal): Promise<Frame[] | null> {
  const { video, take } = source;
  return new Promise((resolve) => {
    const frames: Frame[] = [take(0)];
    let last = performance.now();
    let handle = 0;
    const end = (whole: boolean): void => {
      window.clearInterval(watch);
      video.cancelVideoFrameCallback(handle);
      video.removeEventListener('ended', ended);
      video.pause();
      resolve(whole ? frames : null);
    };
    const ended = (): void => {
      end(true);
    };
    const shown = (_now: number, told: VideoFrameCallbackMetadata): void => {
      last = performance.now();
      frames.push(take(told.mediaTime));
      handle = video.requestVideoFrameCallback(shown);
    };
    const watch = window.setInterval(() => {
      if (signal.aborted || performance.now() - last > STALLED_MS) {
        end(false);
      }
    }, 200);
    video.addEventListener('ended', ended);
    handle = video.requestVideoFrameCallback(shown);
    video.playbackRate = rate;
    video.play().catch(() => {
      end(false);
    });
  });
}

/**
 * Finds a film's cuts, and lets go of everything it took to do so.
 *
 * @param address The film's address.
 * @param durationSec The film's length, as its player read it.
 * @param signal Gives up, as when the film is changed.
 * @returns The times the new shots start.
 * @throws Error where the film cannot be read, or the signal gives up.
 */
export async function filmCuts(address: string, durationSec: number, signal: AbortSignal): Promise<number[]> {
  const readers: Awaited<ReturnType<typeof reader>>[] = [];
  try {
    for (let lane = 0; lane < LANES; lane += 1) {
      readers.push(await reader(address, signal));
    }
    const idle = [...readers];
    const read: ReadFrame = async (atSec) => {
      const source = idle.pop();
      if (source === undefined) {
        throw new Error('More frames were asked at once than there are videos.');
      }
      try {
        const sought = event(source.video, 'seeked', signal);
        // The very end has no frame of its own.
        source.video.currentTime = Math.min(atSec, Math.max(0, durationSec - 0.05));
        await sought;
        const shown = source.take(atSec);
        return { atSec, pixels: shown.pixels, shownSec: shown.atSec };
      } finally {
        idle.push(source);
      }
    };
    const first = readers[0];
    const rate = durationSec / RATE <= PLAY_MOST_SEC ? RATE : RATE_MOST;
    let coarse: Frame[] | null = null;
    if (first !== undefined && 'requestVideoFrameCallback' in first.video && durationSec / rate <= PLAY_MOST_SEC) {
      coarse = await playThrough(first, rate, signal);
    }
    if (coarse === null) {
      const step = Math.max(STEP_SEC, durationSec / SEEKS_MOST);
      coarse = [];
      for (let atSec = 0; atSec < durationSec; atSec += step) {
        coarse.push(await read(atSec));
      }
    }
    signal.throwIfAborted();
    return await findCuts(coarse, durationSec, read);
  } finally {
    for (const { video } of readers) {
      video.removeAttribute('src');
      video.load();
    }
  }
}
