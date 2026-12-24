/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The play page a share link opens (`/play/<id>`): the shared game filling the window, for anyone,
 * with no account.
 *
 * The page reads the game once, as it loads, from the one route of the control plane that serves a
 * project's content to anyone (`GET /v1/play/{share}`, `readPlayedGame`), and writes nothing
 * anywhere. It plays it in the same frame and through the same host as the studio's Screen
 * (`games/host.ts`), so the game plays here exactly as its maker sees it, with the same keys on a
 * desktop and the same touch controls on a phone, which the game draws itself. It carries none of
 * the studio and no sign-in: no framework, only the host and this page, drawn with the DOM the HTML
 * already holds. The page is named after the game, and a small credit in the top left corner, where
 * the game draws nothing of its own, links to the site. A link that is unknown or no longer shared
 * says so, a read refused for coming too often says to wait a minute (the link is not dead), and a
 * game that could not be read or reached offers to try again. A game never changed plays the base
 * world from its revision 0.
 *
 * A link to an Unreal project leads on to the page that plays it, on the site that serves the
 * project's publish for the browser (`location.replace`, so the back button skips this page): that
 * page has to be the top-level one, which a frame here could never be. Only an `https:` address is
 * followed, and a project with nothing published yet says so, over Epic's credits for Unreal
 * Engine with the game named in them; the page the link leads on to carries the same credits,
 * added by the play site that serves it (`moody/control/playsite.py`). The policy below governs what
 * this page loads and frames, not where it navigates, so the move needs nothing of it.
 *
 * The page frames the control plane's origin alone and connects to nothing but the site, the
 * control plane, and the storage the game's files are signed at: its own policy, filled in at
 * build time (`play/index.html`, `vite.config.ts`), narrows the site's, so a game whose script
 * navigates its frame elsewhere is refused there, and the host starts it again without that
 * script.
 * @module
 */
import './play.css';
import { ApiError, readPlayedGame, TOO_MANY_REQUESTS, type GameManifest, type PlayedGame, type PlayedWeb } from '../lib/api';
import { apiUrl, gameFrameUrl } from '../lib/env';
import { GameHost } from '../games/host';
import { shareOf } from '../games/hostLink';
import { unrealCopyright, unrealTrademark } from '../lib/unreal';

/** What a link that plays nothing says. */
const GONE = 'This game is no longer shared.';

/** What a link to an Unreal project with nothing published yet says. */
const UNPUBLISHED = 'This game is not published yet.';

/** What a page refused for reading too many links at once says. */
const BUSY = 'Too many games were opened from here at once. Try again in a minute.';

/** What a game that could not be read says. */
const UNREAD = 'The game could not be loaded.';

/** What the HTML holds for the script to fill: every element is in `play/index.html`. */
interface PageParts {
  /** Where the game's frame goes. */
  root: HTMLElement;
  /** The credit over the game. */
  corner: HTMLElement;
  /** The game's name in it. */
  name: HTMLElement;
  /** What stands in the game's place when there is none to play. */
  message: HTMLElement;
  /** Its sentence. */
  words: HTMLElement;
  /** Its one action. */
  action: HTMLButtonElement;
  /** Epic's credits, under a game made with Unreal Engine. */
  credit: HTMLElement;
}

/**
 * Finds the parts of the page.
 *
 * @returns The parts, or `null` where the HTML lacks one.
 */
function findParts(): PageParts | null {
  const root = document.getElementById('play');
  const corner = root?.querySelector<HTMLElement>('.play-corner');
  const name = root?.querySelector<HTMLElement>('.play-name');
  const message = root?.querySelector<HTMLElement>('.play-message');
  const words = root?.querySelector<HTMLElement>('.play-words');
  const action = root?.querySelector<HTMLButtonElement>('.play-action');
  const credit = root?.querySelector<HTMLElement>('.play-credit');
  return root && corner && name && message && words && action && credit
    ? { root, corner, name, message, words, action, credit }
    : null;
}

/**
 * Says something in the game's place, with one action or none.
 *
 * @param parts The page's parts.
 * @param words What to say.
 * @param action The action's label and what it does, or `null` for none.
 * @param note Whether it is a note over a game that plays on, kept small in a corner, rather than
 *   what stands in the place of a game that does not.
 */
function say(
  parts: PageParts,
  words: string,
  action: { label: string; run: () => void } | null,
  note = false,
): void {
  parts.message.dataset.note = String(note);
  parts.words.textContent = words;
  parts.action.hidden = action === null;
  parts.action.textContent = action?.label ?? '';
  parts.action.onclick = action === null ? null : action.run;
  parts.message.hidden = false;
}

/**
 * Reads the game the page's address names and plays it.
 *
 * @param parts The page's parts.
 */
async function open(parts: PageParts): Promise<void> {
  parts.message.hidden = true;
  const share = shareOf(window.location.pathname);
  if (share === null || apiUrl === null || gameFrameUrl === null) {
    document.title = GONE;
    say(parts, GONE, null);
    return;
  }
  const base = apiUrl;
  let played: PlayedGame | PlayedWeb | null;
  try {
    played = await readPlayedGame(base, share);
  } catch (failure) {
    // Too many links read from one address in a short while: the link is fine, the visitor waits.
    if (failure instanceof ApiError && failure.status === TOO_MANY_REQUESTS) {
      say(parts, BUSY, {
        label: 'Try again',
        run: () => {
          void open(parts);
        },
      });
      return;
    }
    say(parts, UNREAD, {
      label: 'Try again',
      run: () => {
        void open(parts);
      },
    });
    return;
  }
  if (played === null) {
    document.title = GONE;
    say(parts, GONE, null);
    return;
  }
  if (played.kind === 'web') {
    if (played.web !== null) {
      window.location.replace(played.web);
      return;
    }
    document.title = played.name;
    say(parts, UNPUBLISHED, null);
    creditUnreal(parts, played);
    return;
  }
  document.title = played.name;
  parts.name.textContent = played.name;
  parts.corner.hidden = false;
  play(parts, gameFrameUrl, played, share, async () => {
    const read = await readPlayedGame(base, share).catch(() => null);
    return read?.kind === 'game' ? read.game : null;
  });
}

/**
 * Shows Epic's credits for a game made with Unreal Engine, naming the game: an Unreal project is
 * the one a share link answers with the address of its page (`kind: 'web'`). The year is the
 * control plane's, from its answer.
 *
 * @param parts The page's parts.
 * @param played The Unreal project as its link answered.
 */
function creditUnreal(parts: PageParts, played: PlayedWeb): void {
  const trademark = document.createElement('span');
  trademark.textContent = unrealTrademark(played.name);
  const copyright = document.createElement('span');
  copyright.textContent = unrealCopyright(new Date(played.now * 1000).getUTCFullYear());
  parts.credit.replaceChildren(trademark, document.createElement('br'), copyright);
  parts.credit.hidden = false;
}

/**
 * Plays a game in a frame filling the page.
 *
 * @param parts The page's parts.
 * @param frameUrl The address of the game's frame.
 * @param played The game and its name.
 * @param share The link's identifier, which the scripts held out for stopping the game are kept under.
 * @param refresh Reads the game anew, for links signed afresh.
 */
function play(
  parts: PageParts,
  frameUrl: string,
  played: PlayedGame,
  share: string,
  refresh: () => Promise<GameManifest | null>,
): void {
  // A visitor on a phone plays by touch; one with a keyboard plays at once, without a click first.
  const keyboard = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  const host = new GameHost({
    refresh,
    memory: `moody.play.${share}`,
    onlyFrame: true,
    onReady: () => {
      if (keyboard) {
        host.focus();
      }
    },
  });
  let drawn = -1;
  const draw = (): void => {
    const snapshot = host.snapshot();
    const wanted = snapshot.drawn ? snapshot.frame : -1;
    if (wanted !== drawn) {
      drawn = wanted;
      parts.root.querySelector('iframe')?.remove();
      if (wanted === -1) {
        host.attach(null);
      } else {
        const frame = document.createElement('iframe');
        frame.className = 'play-frame';
        frame.src = frameUrl;
        frame.title = played.name;
        frame.sandbox.add('allow-scripts', 'allow-pointer-lock');
        frame.allow = 'gamepad; midi';
        parts.root.prepend(frame);
        host.attach(frame);
      }
    }
    if (snapshot.phase === 'failed') {
      say(
        parts,
        snapshot.error ?? UNREAD,
        snapshot.stale
          ? {
              label: 'Reload',
              run: () => {
                window.location.reload();
              },
            }
          : {
              label: 'Try again',
              run: () => {
                host.reload();
              },
            },
      );
    } else if (snapshot.missing !== null) {
      say(parts, 'A file of the game could not be downloaded.', {
        label: 'Try again',
        run: () => {
          parts.message.hidden = true;
          host.retry();
        },
      }, true);
    } else {
      parts.message.hidden = true;
    }
  };
  host.subscribe(draw);
  host.connect();
  draw();
  host.setShown(true);
  host.show(played.game);
}

const parts = findParts();
if (parts !== null) {
  void open(parts);
}
