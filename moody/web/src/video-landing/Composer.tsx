/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The AI video maker page's prompt box: the visitor's idea and a style, sent to the app as a new
 * video project.
 *
 * The page shows it twice, in the hero and at the end, over one idea and one style the page holds,
 * so a card's "Make one like this" or a chip changes both and the visitor never loses what they
 * typed. Submitting opens the project's address (`newProjectUrl` in `landing/studio.ts`) in the
 * Animation discipline with the Motion graphics format, its prompt the idea with the chosen style
 * named after it (`composePrompt` in `page.ts`), where the studio shows it sent at once and, for a
 * visitor not signed in yet, answers it before asking for an account (`studio/GuestStudio.tsx`).
 * Without a script the form still opens a project, with the idea alone: it names that address as
 * its action and its fields as its parameters.
 *
 * As in a chat composer, Enter sends and Shift+Enter breaks the line, and the wordmark reacts to the
 * field taking the focus and the pointer reaching the button (`lib/mood.ts`); the focus also wakes
 * the control plane (`wakeControlPlane`).
 * @module
 */
import { useId, type KeyboardEvent, type Ref, type SubmitEvent } from 'react';
import { ArrowRight } from 'lucide-react';
import { wakeControlPlane } from '../lib/wake';
import { express } from '../lib/mood';
import { ANIMATION } from '../lib/moody';
import { DASHBOARD_PATH } from '../lib/supabase';
import { newProjectUrl } from '../landing/studio';
import { composePrompt, findStyle, STYLES, VIDEO_DISCIPLINE, VIDEO_FORMAT } from './page';

/** Props of {@link Composer}. */
interface ComposerProps {
  /** The form's `id`; the hero's is `create`, which every "Start creating" link points at. */
  id: string;
  /** The idea, as typed. */
  idea: string;
  /** The chosen style's identifier, or an empty string for a look of the visitor's own. */
  styleId: string;
  /**
   * Called as the idea is typed.
   *
   * @param idea The new text.
   */
  onIdea: (idea: string) => void;
  /**
   * Called when a style is chosen.
   *
   * @param styleId The style's identifier, or an empty string.
   */
  onStyle: (styleId: string) => void;
  /** The text field, for the page to focus. */
  fieldRef?: Ref<HTMLTextAreaElement>;
  /** The words on the button. */
  action: string;
}

/**
 * Renders the prompt box with its style choice and its button.
 *
 * @param props The component's props.
 * @returns The form.
 */
export function Composer({ id, idea, styleId, onIdea, onStyle, fieldRef, action }: ComposerProps) {
  const labelId = useId();
  const style = findStyle(styleId);

  const onSubmit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    window.location.assign(
      newProjectUrl({ discipline: VIDEO_DISCIPLINE, format: VIDEO_FORMAT, prompt: composePrompt(idea, styleId) }),
    );
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  };

  return (
    <form id={id} className="w-full" action={DASHBOARD_PATH} method="get" onSubmit={onSubmit} aria-labelledby={labelId}>
      <input type="hidden" name="discipline" value={VIDEO_DISCIPLINE} />
      <input type="hidden" name="format" value={VIDEO_FORMAT} />
      <div className="prompt-box vl-composer">
        <label id={labelId} htmlFor={`${labelId}-field`} className="block px-5 pt-4 text-sm font-semibold text-fg">
          What is your video about?
        </label>
        <textarea
          ref={fieldRef}
          id={`${labelId}-field`}
          name="prompt"
          rows={2}
          value={idea}
          placeholder={style === undefined ? 'Type your idea, story, or script…' : `Your idea for a ${style.name} video…`}
          className="prompt-field vl-field"
          onChange={(event) => {
            onIdea(event.target.value);
          }}
          onKeyDown={onKeyDown}
          onFocus={() => {
            express(ANIMATION.surprised);
            wakeControlPlane();
          }}
        />
        <div className="flex items-center gap-2 border-t border-line px-3 py-3">
          <label className="vl-select-wrap">
            <span className="sr-only">Style</span>
            <select
              className="vl-select"
              value={styleId}
              onChange={(event) => {
                onStyle(event.target.value);
              }}
            >
              <option value="">Any style</option>
              {STYLES.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
          </label>
          <button
            type="submit"
            className="btn btn-primary ml-auto flex-none"
            onPointerEnter={() => {
              express(ANIMATION.happy);
            }}
          >
            {action}
            <ArrowRight className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </form>
  );
}
