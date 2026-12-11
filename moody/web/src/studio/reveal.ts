/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's answer revealed as it is written: what each snapshot adds is typed out word by word
 * until the next one arrives, so the answer grows as writing rather than in jumps.
 *
 * The control plane writes a growing answer as snapshots a few times a second, each the whole of
 * it so far (`transcript.ts` folds them). Between two, {@link useReveal} reveals the words the
 * newer one added over {@link REVEAL_MS}, about the time between snapshots, so the reveal never
 * runs more than one snapshot behind and the next takes over where it stands. Only growth is
 * revealed: an answer is shown whole as it mounts (a conversation loading shows its history at
 * once), the moment its block is whole, when its text changes other than by growing, and always
 * where the person asks for reduced motion.
 *
 * The cut between what is shown and what is not falls where the Markdown renderer can draw what
 * precedes it as it will stand ({@link safeCut}): at the end of a word, so a tag or a fence is
 * never drawn half written, and past the closing mark of a code span, bold, strikethrough, or link
 * already written, and at the end of a table's row, so their marks never flash as plain text
 * before the words they wrap. A mark whose close has not been written yet is left as the snapshot
 * has it, as it would be without the reveal.
 * @module
 */
import { useEffect, useRef, useState } from 'react';
import { useMediaQuery } from './hooks';

/** How long the words a snapshot adds take to appear: about the time between two snapshots. */
export const REVEAL_MS = 240;

/** The pairs of marks inline Markdown wraps words in, other than links. */
const PAIRS = ['`', '**', '~~'] as const;

/**
 * Where the word that `at` falls in ends.
 *
 * @param text The text.
 * @param at A position in it.
 * @returns The position of the first whitespace at or after `at`, or the text's end.
 */
function wordEnd(text: string, at: number): number {
  const rest = text.slice(at).search(/\s/);
  return rest === -1 ? text.length : at + rest;
}

/**
 * Where a cut of a text may fall at or after a position, so that what precedes it renders as it
 * will once the text is whole.
 *
 * @param text The text as the latest snapshot has it.
 * @param at Where the reveal has come to.
 * @returns The cut, never before `at` and never past the text's end.
 */
export function safeCut(text: string, at: number): number {
  let cut = wordEnd(text, at);
  // A fence still open is code, whose marks mean nothing.
  const fences = text.slice(0, cut).match(/^\s*(```|~~~)/gm)?.length ?? 0;
  if (fences % 2 === 1) {
    return cut;
  }
  for (let moved = true; moved && cut < text.length; ) {
    moved = false;
    const start = text.lastIndexOf('\n\n', cut - 1) + 1;
    const end = text.indexOf('\n\n', cut);
    const paragraph = text.slice(0, end === -1 ? text.length : end);
    const before = text.slice(start, cut);
    const line = before.slice(before.lastIndexOf('\n') + 1);
    let next = cut;
    if (line.trimStart().startsWith('|')) {
      const close = paragraph.indexOf('\n', cut);
      next = close === -1 ? paragraph.length : close;
    }
    for (const mark of PAIRS) {
      const outside = mark === '`' ? before : before.replace(/`[^`]*`/g, '');
      if (outside.split(mark).length % 2 === 0) {
        const close = paragraph.indexOf(mark, cut);
        if (close !== -1) {
          next = Math.max(next, wordEnd(text, close + mark.length));
        }
      }
    }
    const open = before.lastIndexOf('[');
    if (open !== -1) {
      const link = /^\[[^\]\n]*\]\([^)\s]*\)/.exec(text.slice(start + open));
      if (link !== null && start + open + link[0].length > cut) {
        next = Math.max(next, wordEnd(text, start + open + link[0].length));
      }
    }
    if (next > cut) {
      cut = Math.min(next, text.length);
      moved = true;
    }
  }
  return cut;
}

/**
 * The part of an answer to show now, revealing what each snapshot adds over {@link REVEAL_MS}.
 *
 * @param text The answer as the latest snapshot has it.
 * @param streaming Whether it is still being written.
 * @returns The text to render: a prefix of `text` while words are being revealed, else `text`.
 */
export function useReveal(text: string, streaming: boolean): string {
  const still = useMediaQuery('(prefers-reduced-motion: reduce)');
  const live = streaming && !still;
  const [shown, setShown] = useState(text);
  // Shown at once: a whole block, a text that changed other than by growing, or no reveal at all.
  if (shown !== text && (!live || !text.startsWith(shown))) {
    setShown(text);
  }
  // What is on screen, which a new snapshot's reveal starts from.
  const onScreen = useRef(text);
  useEffect(() => {
    onScreen.current = live ? shown : text;
  });
  useEffect(() => {
    const from = onScreen.current.length;
    if (!live || from >= text.length || !text.startsWith(onScreen.current)) {
      return;
    }
    const began = performance.now();
    let frame = 0;
    /**
     * Reveals as much as the time since the snapshot arrived has come to.
     *
     * @param now The frame's time.
     */
    const step = (now: number): void => {
      const reached = from + Math.ceil((text.length - from) * Math.min(1, (now - began) / REVEAL_MS));
      const cut = safeCut(text, reached);
      setShown(text.slice(0, cut));
      if (cut < text.length) {
        frame = window.requestAnimationFrame(step);
      }
    };
    frame = window.requestAnimationFrame(step);
    return () => {
      window.cancelAnimationFrame(frame);
    };
  }, [text, live]);
  return live ? shown : text;
}
