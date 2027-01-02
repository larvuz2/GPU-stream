/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's guest routes: a first reply written to a signed-out visitor, with no server.
 *
 * `/app/?demo=guest` opens the studio as a visitor who has just typed a prompt on the site
 * (`GuestStudio.tsx`) and answers it from here: the check passes at once, and the reply arrives a
 * few words at a time, as the control plane streams one. `?demo=guest-refused` is a deployment
 * that writes no first replies, so the visitor signs in before anything is written. The reply is
 * kept here, as the control plane keeps one for an hour, until the demo's sign-in claims it into
 * a new project ({@link claimDemoGuestReply}, which the demo's control plane calls). The text is
 * written for the demo's own prompt ({@link DEMO_GUEST_PROMPT}); a prompt given in the address gets
 * the same reply, as this is a demo and not the agent.
 * @module
 */
import type { GuestReplyKey } from '../lib/api';
import type { GuestReply, GuestService } from '../lib/guest';
import type { Sketch } from '../lib/sketch';
import { demoSketch } from './demoSketch';

/** The prompt the guest scenes open with where the address gives none. */
export const DEMO_GUEST_PROMPT = 'A short film about a lighthouse keeper who finds a radio that only plays at night';

/** The reply the demo writes, a few words at a time. */
const DEMO_GUEST_REPLY = [
  'Love this. A lighthouse is already a radio of sorts, sending one signal into the dark, so the keeper finding a second voice out there is a lovely mirror.',
  '',
  'Here is a direction to start from:',
  '',
  '- **Tone:** quiet and warm rather than eerie. The radio is company before it is a mystery.',
  '- **Look:** painterly 2D, sodium-orange lamp light against blue-black sea, long holds and slow pans.',
  '- **Shape:** about three minutes. Night one, static. Night two, a song. Night three, someone answers back.',
  '',
  'Two things would help me plan it:',
  '',
  '1. Who is on the other end of the radio: a ship, a memory, or someone in another lighthouse?',
  '2. Should it end bittersweet or hopeful?',
].join('\n');

/** How long each piece of the reply takes to arrive. */
const PIECE_MS = 70;

/** How many words each piece carries. */
const PIECE_WORDS = 3;

/** The demo's one reply key. */
const DEMO_KEY: GuestReplyKey = { id: 'demo-guest-reply', secret: 'demo-guest-secret' };

/** The reply as written so far, and the prompt it answers, until it is claimed. */
let kept: { prompt: string; reply: GuestReply } | null = null;

/**
 * Waits a while.
 *
 * @param ms How long.
 * @returns A promise that resolves then.
 */
function pause(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

/**
 * The guest routes of a scene.
 *
 * @param scene The demo's scene: `guest-refused` writes no first replies.
 * @returns The service.
 */
export function createDemoGuestService(scene: string | null): GuestService {
  return {
    offer: async () => {
      await pause(120);
      return { open: scene !== 'guest-refused', turnstile_site_key: 'demo', prompt_characters: 2000 };
    },
    token: async () => {
      await pause(250);
      return 'demo-token';
    },
    stream: async (asked, handlers) => {
      const reply: GuestReply = { reply: '', done: false, failed: false };
      kept = { prompt: asked.prompt, reply };
      handlers.onStart(DEMO_KEY);
      await pause(700);
      // Split so that each line break stays with the word after it.
      const words = DEMO_GUEST_REPLY.split(/(?=\s)/);
      handlers.onSketch(demoSketch('guest', 'drawing'));
      await pause(1800);
      for (let at = 0; at < words.length; at += PIECE_WORDS) {
        reply.reply += words.slice(at, at + PIECE_WORDS).join('');
        handlers.onWords(reply.reply);
        if (at === 24 * PIECE_WORDS) {
          reply.sketch = demoSketch('guest', 'ready');
          handlers.onSketch(reply.sketch);
        }
        await pause(PIECE_MS);
      }
      reply.done = true;
      handlers.onWritten('done');
      return 'done';
    },
    read: (key) =>
      Promise.resolve(key.id === DEMO_KEY.id && kept !== null ? { ...kept.reply } : null),
  };
}

/**
 * Claims the demo's reply into a project, once, as the control plane's claim does.
 *
 * @param key The reply's key.
 * @returns The prompt, the whole reply, and its sketch; `writing` while it is still being written; or `null`
 *   where it is not there (another key, or claimed already).
 */
export function claimDemoGuestReply(key: GuestReplyKey): { prompt: string; reply: string; sketch?: Sketch } | 'writing' | null {
  if (kept === null || key.id !== DEMO_KEY.id || key.secret !== DEMO_KEY.secret) {
    return null;
  }
  if (!kept.reply.done) {
    return 'writing';
  }
  const claimed = { prompt: kept.prompt, reply: kept.reply.reply, sketch: kept.reply.sketch };
  kept = null;
  return claimed;
}
