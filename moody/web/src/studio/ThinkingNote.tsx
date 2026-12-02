/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's reasoning, as a quiet note the person can unfold (`thinking` in `moody/STUDIO.md`).
 *
 * It is not the answer and must not read as one: a single small line, folded, that is the
 * lavender sparkle and the thought's own words, with no label, since the words say it is a
 * thought. While the note is still being written the line follows its latest words
 * ({@link noteTail}), so the person sees the reasoning move without it taking the page; once
 * whole, it shows how the thought begins ({@link noteHead}). Unfolded, it is the whole note, small
 * and muted, beside a lavender rule.
 * @module
 */
import { ChevronRight, Sparkle } from 'lucide-react';
import { noteHead, noteTail } from './present';
import { Prose } from './Prose';

/** Props of {@link ThinkingNote}. */
interface ThinkingNoteProps {
  /** The reasoning, in the Markdown subset. */
  text: string;
  /** Whether it is still being written. */
  streaming: boolean;
}

/**
 * Renders a note of the agent's reasoning.
 *
 * @param props The component's props.
 * @returns The note, folded.
 */
export function ThinkingNote({ text, streaming }: ThinkingNoteProps) {
  return (
    <details className="thinking-note" data-streaming={streaming ? true : undefined}>
      <summary>
        <Sparkle className="thinking-mark" aria-hidden="true" />
        <span className="sr-only">Reasoning: </span>
        <span className="thinking-preview">{streaming ? noteTail(text) : noteHead(text)}</span>
        <ChevronRight className="tool-chevron size-3.5 flex-none" aria-hidden="true" />
      </summary>
      <div className="thinking-body">
        <Prose text={text} />
      </div>
    </details>
  );
}
