/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Signing one of the open project's files' addresses afresh, which `FileLinks` (`FileLink.tsx`)
 * offers what is drawn inside an open project: a link the person follows signs its address as it
 * is followed, a view that reads a file itself signs it with {@link useFreshAddress}, a video or
 * a sound plays from an address kept live by {@link useLiveSource}, and a video's picture before it
 * plays is kept live the same way, or looked up by the video's address where the page holds no
 * picture of it ({@link usePoster}).
 *
 * An address the control plane signs carries the moment it lapses, in the `exp` claim of the token
 * Storage signs into it ({@link lapsesAt}), and the page keeps the addresses of the reading that
 * gave them while the project stays open. A media element given one that has lapsed fails to load,
 * which the views that show it notice; but one that loaded its first frame and length while the
 * address was good, and is played after it lapsed, plays what it had and then waits for the rest
 * for good: the browser retries the refused address without ever reporting an error. So a player
 * reads the moment from the address rather than waiting for a failure: it signs an address that
 * lapses within {@link RENEW_AHEAD_MS} afresh before handing it to the element, again as the pointer
 * or keyboard focus reaches a paused one (so the press that follows plays at once, rather than
 * after the signing and the fresh address's first read), and when a play starts or stops for data
 * on one, going on from where it was once the fresh address has loaded. A play pressed on an element that had read nothing yet fails on the lapsed address
 * before the fresh one comes, so a player takes no failure for one while it renews
 * (`LiveSource.renewing`). An address that carries no such token (the page's own, a `blob:` one,
 * one outside an open project) is played as it is.
 *
 * A player that a press opens is started by {@link playAsItOpens}.
 * @module
 */
import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import { isFullAddress } from '../lib/api';
import { isNumber, isRecord } from '../lib/narrow';

/** Signs an address to one of the open project's files afresh; `null` outside an open project. */
export const MintContext = createContext<((url: string) => Promise<string>) | null>(null);

/**
 * How long before an address lapses a player signs it afresh rather than play from it: a play
 * begun inside this margin would read the end of its file after the address lapsed.
 */
const RENEW_AHEAD_MS = 5 * 60_000;

/**
 * Gives a way to sign one of the open project's files' addresses afresh, for a view that reads the file.
 *
 * @returns A function that resolves to an address signed now, or to the address held where none
 *   can be signed: one the page holds itself, one outside an open project, or one the control plane
 *   would not sign again, which then fails where it is read.
 */
export function useFreshAddress(): (url: string) => Promise<string> {
  const mint = useContext(MintContext);
  return useCallback(
    (url: string) => (mint === null || !isFullAddress(url) ? Promise.resolve(url) : mint(url).catch(() => url)),
    [mint],
  );
}

/**
 * Reads when a signed address lapses, from the `exp` claim of the token Storage signs into it.
 *
 * @param url The address.
 * @returns The moment it lapses, in milliseconds since the epoch, or `null` for an address that
 *   carries no such token.
 */
export function lapsesAt(url: string): number | null {
  let token: string | null;
  try {
    token = new URL(url).searchParams.get('token');
  } catch {
    return null;
  }
  const payload = token?.split('.')[1];
  if (payload === undefined) {
    return null;
  }
  try {
    const claims: unknown = JSON.parse(atob(payload.replace(/-/g, '+').replace(/_/g, '/')));
    return isRecord(claims) && isNumber(claims.exp) ? claims.exp * 1000 : null;
  } catch {
    return null;
  }
}

/**
 * Says whether an address lapses within {@link RENEW_AHEAD_MS} of now.
 *
 * @param url The address.
 * @returns Whether it has lapsed or is about to; never for one that names no moment.
 */
function lapsesSoon(url: string): boolean {
  const at = lapsesAt(url);
  return at !== null && at - Date.now() < RENEW_AHEAD_MS;
}

/** Where a renewal of a player's address stands: being signed, or signed and loading, from where the play was. */
type Renewal = 'signing' | { at: number; playing: boolean };

/** What {@link useLiveSource} gives a media element. */
export interface LiveSource {
  /** The address to give the element: none until the held one was checked, then it or one signed in its place. */
  src: string | undefined;
  /**
   * Called from the element's `play` and `waiting`: where its address is about to lapse, signs it
   * afresh and gives the element the fresh one, which then goes on from where it was. Meanwhile it
   * plays what it has, which is the same picture it would show waiting.
   */
  renewIfLapsing: (element: HTMLMediaElement) => void;
  /**
   * Called as the pointer or keyboard focus reaches the player: renews a paused element's address
   * about to lapse, so the press that follows plays at once. A playing one is left to `waiting`, so
   * nothing it plays is cut to renew it early.
   */
  warm: (element: HTMLMediaElement | null) => void;
  /**
   * Called from the element's `loadedmetadata`: takes a renewed element back to where it was, and
   * goes on playing where it was playing.
   *
   * @returns The resumed play, or `null` where none was resumed.
   */
  resume: (element: HTMLMediaElement) => Promise<void> | null;
  /**
   * Whether the element's address is being renewed, so a player keeps showing it as it was and
   * takes no failure of the lapsed address for one of the file.
   */
  renewing: () => boolean;
  /**
   * Called from the element's `ended`: loads the file again from its start, as it was before it
   * first played, so the element shows its poster rather than its last frame. An address about to
   * lapse is signed afresh first, and giving the element that one loads it the same way.
   */
  rewind: (element: HTMLMediaElement) => void;
}

/**
 * Starts a video or a sound that a press opened, as the element that plays it is handed over.
 *
 * It asks to play at once, inside the press, which a browser that plays sound only on a press
 * counts. An element given its address only once that is checked ({@link useLiveSource}) has no
 * file yet, and the load that follows drops that play, so it is asked once more when the file's
 * metadata has loaded, unless the element has left the page by then, where nothing would show it or
 * stop its sound. A browser that refuses leaves it paused, its play button showing. It is one
 * function for every caller, so a player handed it as its `onPlayer` is not started again by a render.
 *
 * @param player The element, or `null` as it goes.
 */
export function playAsItOpens(player: HTMLMediaElement | null): void {
  if (player === null) {
    return;
  }
  const play = (): void => {
    player.play().catch(() => undefined);
  };
  if (player.currentSrc === '') {
    player.addEventListener(
      'loadedmetadata',
      () => {
        if (player.isConnected) {
          play();
        }
      },
      { once: true },
    );
  }
  play();
}

/**
 * Keeps the address a video or a sound plays from live while it is shown.
 *
 * @param held The address the caller holds, or none while it holds it back.
 * @returns The address to give the element and the handlers that renew it.
 */
export function useLiveSource(held: string | undefined): LiveSource {
  const sign = useFreshAddress();
  const [checked, setChecked] = useState<{ held: string; address: string } | null>(null);
  const renewal = useRef<Renewal | null>(null);
  const src = held !== undefined && checked?.held === held ? checked.address : undefined;

  /** Resolves to the address itself while it stays good, and to one signed now, with its media fragment, otherwise. */
  const live = useCallback(
    (url: string): Promise<string> => {
      if (!lapsesSoon(url)) {
        return Promise.resolve(url);
      }
      const [address = url, fragment] = url.split('#');
      return sign(address).then((fresh) => (fragment === undefined ? fresh : `${fresh}#${fragment}`));
    },
    [sign],
  );

  useEffect(() => {
    if (held === undefined) {
      return;
    }
    let current = true;
    void live(held).then((address) => {
      if (current) {
        setChecked({ held, address });
      }
    });
    return () => {
      current = false;
    };
  }, [held, live]);

  const renewIfLapsing = useCallback(
    (element: HTMLMediaElement): void => {
      if (held === undefined || src === undefined || renewal.current !== null || !lapsesSoon(src)) {
        return;
      }
      renewal.current = 'signing';
      void live(src).then((address) => {
        if (address === src) {
          // No fresh address came: the held one is read again, so a failure of it is reported this time.
          renewal.current = null;
          element.load();
          return;
        }
        renewal.current = { at: element.currentTime, playing: !element.paused };
        setChecked({ held, address });
      });
    },
    [held, src, live],
  );

  const warm = useCallback(
    (element: HTMLMediaElement | null): void => {
      if (element?.paused) {
        renewIfLapsing(element);
      }
    },
    [renewIfLapsing],
  );

  const resume = useCallback((element: HTMLMediaElement): Promise<void> | null => {
    const was = renewal.current;
    if (was === null || was === 'signing') {
      return null;
    }
    renewal.current = null;
    element.currentTime = was.at;
    return was.playing ? element.play() : null;
  }, []);

  const renewing = useCallback((): boolean => renewal.current !== null, []);

  const rewind = useCallback(
    (element: HTMLMediaElement): void => {
      if (held === undefined || src === undefined || renewal.current !== null) {
        return;
      }
      void live(src).then((address) => {
        if (address === src) {
          element.load();
        } else {
          setChecked({ held, address });
        }
      });
    },
    [held, src, live],
  );

  return { src, renewIfLapsing, warm, resume, renewing, rewind };
}

/**
 * Looks up the small picture of one of the open project's files by its address; `null` outside an
 * open project. It resolves to the picture's address signed now, or to `null` where the file has
 * none or the address names no file of the project.
 */
export const PictureContext = createContext<((url: string) => Promise<string | null>) | null>(null);

/**
 * Gives the picture a video shows before it plays, kept live as its address is.
 *
 * A caller that holds the file's small picture (`thumb_url`) passes it, and it is signed afresh
 * where it is about to lapse ({@link useLiveSource}), so a card scrolled to hours after it was
 * read still shows it. A caller that holds the file's address alone, such as a video the agent
 * named in a reply, has it looked up by that address ({@link PictureContext}), once per file
 * while the project is open.
 *
 * @param src The video's address, or none while the caller holds it back.
 * @param poster The picture the caller holds, where it holds one.
 * @returns The picture's address, or none while there is none, or none yet.
 */
export function usePoster(src: string | undefined, poster: string | undefined): string | undefined {
  const lookUp = useContext(PictureContext);
  const [found, setFound] = useState<{ src: string; picture: string | undefined } | null>(null);

  useEffect(() => {
    if (poster !== undefined || src === undefined || lookUp === null) {
      return;
    }
    let current = true;
    void lookUp(src.split('#')[0] ?? src)
      .catch(() => null)
      .then((picture) => {
        if (current) {
          setFound({ src, picture: picture ?? undefined });
        }
      });
    return () => {
      current = false;
    };
  }, [poster, src, lookUp]);

  const held = poster ?? (found !== null && found.src === src ? found.picture : undefined);
  return useLiveSource(held).src;
}
