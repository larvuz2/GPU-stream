/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Recording a sound on the device's microphone, for an `upload` input with `record`
 * (`components/Recorder.tsx`).
 *
 * The microphone is asked for only when the person presses Record, so the browser's own prompt
 * appears then and never before. It is asked with the browser's echo cancellation, noise
 * suppression, and gain control off: those reshape the voice, and a recording made to teach a
 * voice has to keep its timbre. The tracks are stopped as the recording stops, so the browser's
 * sign that the microphone is on lasts exactly as long as the recording.
 *
 * `MediaRecorder` records in the first of {@link FORMATS} the browser can make: AAC in MP4 where
 * there is one (Safari, and Chromium of late), else Opus. The file is named `.m4a` for MP4 and
 * `.ogg` for Opus, never `.webm`: the catalog reads `.webm` as a video (`media_kinds`), and the
 * name is what a kind falls back to where a type is missing. Its type stays the one the browser
 * recorded in, so the library files it as a sound and a player reads it as what it is.
 *
 * Whether the microphone can be had is one fact for the whole page ({@link microphone}): once it
 * is refused, missing, or never there (no `getUserMedia`, no `MediaRecorder`, a policy that keeps
 * it from the page), every slot of every card quietly becomes a place to attach a file, and none
 * asks again.
 * @module
 */
import { useSyncExternalStore } from 'react';

/** A format `MediaRecorder` may record in, and the ending its file is named with. */
interface Format {
  /** The type asked of `MediaRecorder`. */
  type: string;
  /** The ending of the file's name. */
  ending: '.m4a' | '.ogg';
}

/** The formats a recording may be made in, the best first. */
const FORMATS: readonly Format[] = [
  { type: 'audio/mp4;codecs=mp4a.40.2', ending: '.m4a' },
  { type: 'audio/mp4', ending: '.m4a' },
  { type: 'audio/ogg;codecs=opus', ending: '.ogg' },
  { type: 'audio/webm;codecs=opus', ending: '.ogg' },
  { type: 'audio/webm', ending: '.ogg' },
];

/** How a voice is recorded: as it is, with nothing of the browser's processing. */
const CONSTRAINTS: MediaStreamConstraints = {
  audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
};

/** How fast the recording is encoded, in bits a second: plenty for a voice. */
const BITS_PER_SECOND = 128_000;

/** Whether the page can record: `unknown` until the first press says otherwise, then `unavailable` for good. */
export type Microphone = 'unknown' | 'unavailable';

/**
 * Whether this browser has what recording needs at all.
 *
 * @returns `false` where there is no `getUserMedia` or no `MediaRecorder`.
 */
function supported(): boolean {
  return (
    typeof navigator !== 'undefined' &&
    // A page served without a secure context has no `mediaDevices`, whatever the types say.
    'mediaDevices' in navigator &&
    'getUserMedia' in navigator.mediaDevices &&
    typeof MediaRecorder !== 'undefined'
  );
}

let state: Microphone = supported() ? 'unknown' : 'unavailable';
const listeners = new Set<() => void>();

/** Marks the microphone as not to be had on this page, which every slot then shows. */
function unavailable(): void {
  state = 'unavailable';
  for (const listener of listeners) {
    listener();
  }
}

/**
 * Follows whether the page can record.
 *
 * @returns `unknown` while recording may work, `unavailable` once it cannot.
 */
export function useMicrophone(): Microphone {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    () => state,
    () => state,
  );
}

/**
 * The best format this browser records in.
 *
 * @returns The format, or `null` where it records in none of {@link FORMATS}.
 */
function bestFormat(): Format | null {
  return FORMATS.find((format) => MediaRecorder.isTypeSupported(format.type)) ?? null;
}

/** A recording under way. */
export interface Recording {
  /** How loud the microphone is now, from 0 to 1, for a meter. */
  level: () => number;
  /**
   * Ends the recording.
   *
   * @returns The file, or `null` where nothing was recorded.
   */
  stop: () => Promise<File | null>;
  /** Ends the recording and keeps nothing, as a slot that leaves the page does. */
  discard: () => void;
}

/**
 * Starts recording, asking for the microphone, which the first time shows the browser's prompt.
 *
 * Where the microphone is refused, missing, or cannot record, the whole page is told
 * ({@link useMicrophone}) and nothing starts.
 *
 * @param stem What the file is named, before its ending.
 * @returns The recording, or `null` where none could start.
 */
export async function startRecording(stem: string): Promise<Recording | null> {
  const format = supported() ? bestFormat() : null;
  if (format === null) {
    unavailable();
    return null;
  }
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia(CONSTRAINTS);
  } catch {
    // Refused, no microphone, or a policy that keeps it from the page: each leaves a file to attach.
    unavailable();
    return null;
  }
  let recorder: MediaRecorder;
  try {
    recorder = new MediaRecorder(stream, { mimeType: format.type, audioBitsPerSecond: BITS_PER_SECOND });
    recorder.start();
  } catch {
    stream.getTracks().forEach((track) => {
      track.stop();
    });
    unavailable();
    return null;
  }
  const chunks: Blob[] = [];
  recorder.addEventListener('dataavailable', (event) => {
    if (event.data.size > 0) {
      chunks.push(event.data);
    }
  });
  const meter = levelMeter(stream);
  const release = (): void => {
    stream.getTracks().forEach((track) => {
      track.stop();
    });
    meter.close();
  };
  const ended = new Promise<void>((resolve) => {
    recorder.addEventListener(
      'stop',
      () => {
        resolve();
      },
      { once: true },
    );
  });
  return {
    level: meter.level,
    stop: async () => {
      if (recorder.state !== 'inactive') {
        recorder.stop();
      }
      await ended;
      release();
      const type = (recorder.mimeType || format.type).split(';')[0] ?? 'audio/mp4';
      const blob = new Blob(chunks, { type });
      return blob.size === 0 ? null : new File([blob], `${stem}${format.ending}`, { type });
    },
    discard: () => {
      if (recorder.state !== 'inactive') {
        recorder.stop();
      }
      release();
    },
  };
}

/**
 * Measures how loud a stream is, for the meter beside the running time.
 *
 * @param stream The microphone's stream.
 * @returns What reads the level, from 0 to 1, and what ends the measuring; a level of 0 where
 *   the browser gives no way to measure it.
 */
function levelMeter(stream: MediaStream): { level: () => number; close: () => void } {
  try {
    const context = new AudioContext();
    // Made after the microphone's prompt, the context may start suspended, and would measure silence.
    void context.resume();
    const analyser = context.createAnalyser();
    analyser.fftSize = 512;
    context.createMediaStreamSource(stream).connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);
    return {
      level: () => {
        analyser.getByteTimeDomainData(samples);
        let sum = 0;
        for (const sample of samples) {
          const centered = (sample - 128) / 128;
          sum += centered * centered;
        }
        // Speech sits far below full scale, so the root mean square is lifted to fill the meter.
        return Math.min(1, Math.sqrt(sum / samples.length) * 4);
      },
      close: () => {
        void context.close();
      },
    };
  } catch {
    return { level: () => 0, close: () => undefined };
  }
}
