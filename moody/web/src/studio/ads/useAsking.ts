/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * How the Ads panel and the dashboard ask Moody for something: the request goes into the chat as the
 * person's own message, by the path a typed one takes.
 *
 * Where it cannot go out now (a turn is running, whose agent may be waiting on an approval, or the
 * agent cannot be reached) or is refused as it is sent, it is put in the message box after whatever
 * is written there, with a line over the box saying why (`AskNote.tsx`), so the person sends it
 * when they are ready and nothing they asked is lost.
 * @module
 */
import { useCallback, useEffect, useState } from 'react';
import { brand } from '../../lib/catalog';
import type { DraftStore } from '../draft';
import { describeError } from '../messages';

/** What asking needs of the workspace. */
interface AskWay {
  /** Sends a message as the person. Rejects with an `ApiError`. */
  send: (text: string) => Promise<void>;
  /** Whether a turn is running. */
  running: boolean;
  /** Whether the agent can take a message at all. */
  canSend: boolean;
  /** What is written in the message box. */
  draft: DraftStore;
  /** Shows the conversation, where the request and its answer are. */
  onShow: () => void;
}

/** Asking, and the line over the message box. */
export interface Asking {
  /** Asks Moody for something, in the person's words. */
  ask: (text: string) => void;
  /** Why the request waits in the message box, or `null` where none does. */
  note: string | null;
}

/**
 * Sends requests to the chat, or leaves them in the message box.
 *
 * @param way What asking needs of the workspace.
 * @returns The way to ask, and the line to show.
 */
export function useAsking({ send, running, canSend, draft, onShow }: AskWay): Asking {
  const [note, setNote] = useState<string | null>(null);
  const ask = useCallback(
    (text: string): void => {
      /** Puts the request in the message box, saying why. */
      const hold = (why: string): void => {
        draft.write((written) => (written.trim() === '' ? text : `${written}\n\n${text}`));
        setNote(why);
      };
      onShow();
      if (running) {
        hold(`${brand} is still working, so your request is in the message box. Send it when you are ready.`);
      } else if (!canSend) {
        hold(`${brand} cannot take a message right now, so your request is in the message box.`);
      } else {
        setNote(null);
        send(text).catch((failure: unknown) => {
          hold(`Your request was not sent, so it is in the message box. ${describeError(failure)}`);
        });
      }
    },
    [send, running, canSend, draft, onShow],
  );
  // The line is about what waits in the box, so it goes once the box is empty.
  useEffect(() => {
    if (note === null) {
      return undefined;
    }
    return draft.subscribe(() => {
      if (draft.text() === '') {
        setNote(null);
      }
    });
  }, [note, draft]);
  return { ask, note };
}
