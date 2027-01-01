/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What makes a page that left the stage run by itself (`packedPage` in `stagePage.ts`): a classic
 * script behind the music kit, ahead of the page's own.
 *
 * On the stage the Score Room is the page's clock. Outside there is none, so this starts the page's
 * scene once it opens, on the sound the file carries where it carries one (which a browser starts
 * on the first click), and has a click on the page stop and start it. A renderer calls
 * `window.seek(second)` for each frame instead: the scene then draws from the second alone, and the
 * promise settles when the picture is whole. `window.seconds` is how long the piece runs. The sound
 * is a WAV in base64 in a script element of no script's kind, which costs the page nothing to hold.
 * @module
 */
import type * as kit from '../../soundmap/index';

declare global {
  interface Window {
    SoundMap?: typeof kit;
    /** Draws the page at a second. */
    seek?: (second: number) => Promise<void>;
    /** How long the piece runs. */
    seconds?: number;
  }
}

/** The sound the file carries, or `undefined`. */
function carried(): Blob | undefined {
  const text = document.getElementById('soundmap-sound')?.textContent ?? '';
  return text === '' ? undefined : new Blob([Uint8Array.from(atob(text), (character) => character.charCodeAt(0))], { type: 'audio/wav' });
}

const { SoundMap } = window;
if (SoundMap !== undefined) {
  const { open } = SoundMap;
  SoundMap.open = async (options) => {
    const audio = options?.audio ?? carried();
    const scene = await open({ ...options, ...(audio === undefined ? {} : { audio }) });
    // The kit starts a sound the browser held back on the press itself; the click after it is not a second one.
    let held = false;
    window.addEventListener(
      'pointerdown',
      () => {
        held = scene.waiting;
      },
      true,
    );
    window.seconds = scene.seconds;
    window.seek = async (second) => {
      scene.pause();
      scene.draw(second);
      await scene.settled();
    };
    document.addEventListener('click', (event) => {
      if (held || (event.target instanceof Element && event.target.closest('a, button, input, select, textarea') !== null)) {
        return;
      }
      if (scene.playing) {
        scene.pause();
      } else {
        void scene.play();
      }
    });
    // Once the page has had its turn to name its knobs and to ask for its first frame.
    setTimeout(() => void scene.play());
    return scene;
  };
}
