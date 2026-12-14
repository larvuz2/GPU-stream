/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The prompt box, every page's main way in: what a person wants to create, the discipline it
 * belongs to, and its format, sent to the app as a new project.
 *
 * On the landing page the disciplines and their formats are the catalog's, the first discipline
 * and its first format chosen to begin with. A content page starts the box in its own discipline
 * and format (`start`, `site/types.ts`): the discipline is fixed, its formats stay offered, the
 * field shows the page's placeholder, and the page's example prompts are chips that fill the field.
 * Both groups are native radio groups drawn as chips, so the arrow keys move through them and a
 * screen reader announces each as a choice of one. Submitting opens the project's address
 * (`newProjectUrl` in `studio.ts`), the studio, where the prompt shows as sent at once: a
 * signed-in visitor's starts a new project, and a signed-out one's is answered before the sign-in
 * asks for an account (`studio/GuestStudio.tsx`). The form also names that address as its action,
 * with fields named as its parameters, so it opens the same project before the page's script has
 * run. As in a chat composer, Enter sends and Shift+Enter breaks the line. The field taking the
 * focus wakes the control plane (`wakeControlPlane`), so the reply does not wait on it starting.
 *
 * The box tells the page's wordmark what it feels (`lib/mood.ts`): surprised when the field takes
 * the focus, happy when the pointer reaches the button that sends.
 *
 * The hero offers the catalog in a picker and can load a complete example from its scene.
 * A visitor's own text can be restored after trying one or more examples.
 *
 * The navigation's call to action links to `#create`: the box answers that fragment by taking the
 * focus and clearing it, so the same link works again the next time it is followed.
 * @module
 */
import { useEffect, useId, useImperativeHandle, useRef, type Ref, useState, type KeyboardEvent, type SubmitEvent } from 'react';
import { ArrowRight, ChevronDown, Dices, Undo2 } from 'lucide-react';
import { catalog, findDiscipline, isAvailable, type Discipline } from '../lib/catalog';
import { DisciplineIcon } from '../components/DisciplineIcon';
import { midSentence } from '../lib/format';
import { replaceHash, useHash } from '../lib/hash';
import { wakeControlPlane } from '../lib/wake';
import { express } from '../lib/mood';
import { ANIMATION } from '../lib/moody';
import { DASHBOARD_PATH } from '../lib/supabase';
import type { PageStart } from '../site/types';
import { CREATE_HASH, enginesOf, listFormat, newProjectUrl } from './studio';

/**
 * The line under the chips: where the chosen discipline's work happens today.
 *
 * @param discipline The chosen discipline.
 * @returns The sentence.
 */
function readiness(discipline: Discipline): string {
  const live = enginesOf(discipline).filter(isAvailable);
  return live.length === 0
    ? `${discipline.name} engines are on the way. The agent can already plan the project with you.`
    : `The agent opens ${listFormat.format(live.map((app) => app.name))} on a cloud GPU and works in it with you.`;
}

/** A complete project brief, including the fields the studio needs to open it. */
interface Brief {
  discipline: string;
  format: string;
  prompt: string;
}

/** Lets the surrounding scene suggest a project without submitting it. */
export interface PromptHandle {
  fill: (brief: Brief) => void;
  /** Follow scene changes only while the composer is empty. */
  suggestFormat: (brief: Brief) => void;
}

/** Props of {@link PromptBox}. */
interface PromptBoxProps {
  /** Where a content page starts the box; the landing page's box offers every discipline when left out. */
  start?: PageStart;
  /** The hero's action for trying another idea in the current scene. */
  onInspire?: () => void;
  /** The handle the scene's pins use. */
  ref?: Ref<PromptHandle>;
}

/**
 * Renders the prompt box with its format choices, and either the discipline choices or the page's
 * example prompts.
 *
 * @param props The component's props.
 * @returns The form.
 */
export function PromptBox({ start, onInspire, ref }: PromptBoxProps) {
  const compact = onInspire !== undefined;
  const [original, setOriginal] = useState<Brief | null>(null);
  const first = (start === undefined ? undefined : findDiscipline(start.discipline)) ?? catalog.disciplines[0];
  const [disciplineId, setDisciplineId] = useState(first?.id ?? '');
  const discipline = findDiscipline(disciplineId) ?? first;
  const [format, setFormat] = useState(start?.format ?? first?.formats[0] ?? '');
  const [prompt, setPrompt] = useState('');
  const field = useRef<HTMLTextAreaElement>(null);
  const hash = useHash();
  const labelId = useId();
  const hintId = useId();

  useEffect(() => {
    if (hash === CREATE_HASH) {
      // The link has already scrolled the box into view; the focus must not scroll it again.
      field.current?.focus({ preventScroll: true });
      replaceHash('');
    }
  }, [hash]);

  const load = (brief: Brief): void => {
    setDisciplineId(brief.discipline);
    setFormat(brief.format);
    setPrompt(brief.prompt);
    field.current?.focus();
  };

  useImperativeHandle(ref, () => ({
    fill(brief) {
      if (prompt !== '' && original === null) {
        setOriginal({ discipline: disciplineId, format, prompt });
      }
      load(brief);
    },
    suggestFormat(brief) {
      if (prompt === '') {
        setDisciplineId(brief.discipline);
        setFormat(brief.format);
      }
    },
  }));

  if (discipline === undefined) {
    return null;
  }

  const choose = (next: Discipline): void => {
    setDisciplineId(next.id);
    setFormat(next.formats[0] ?? '');
  };

  const onSubmit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    window.location.assign(newProjectUrl({ discipline: discipline.id, format, prompt }));
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  };

  const placeholder =
    start?.placeholder ?? (format === '' ? 'Describe it in a sentence or two…' : `Describe your ${midSentence(format)}…`);

  return (
    <form id="create" className="w-full" action={DASHBOARD_PATH} method="get" onSubmit={onSubmit} aria-labelledby={labelId}>
      <div className="prompt-box">
        <label id={labelId} htmlFor={`${labelId}-field`} className={compact ? 'sr-only' : 'block px-5 pt-4 text-sm font-semibold text-fg'}>
          What do you want to create?
        </label>
        <textarea
          ref={field}
          id={`${labelId}-field`}
          name="prompt"
          rows={3}
          value={prompt}
          placeholder={compact ? 'What do you want to create?' : placeholder}
          aria-describedby={compact ? undefined : hintId}
          className="prompt-field"
          onChange={(event) => {
            setPrompt(event.target.value);
            setOriginal(null);
          }}
          onKeyDown={onKeyDown}
          onFocus={() => {
            express(ANIMATION.surprised);
            wakeControlPlane();
          }}
        />
        <div
          className={compact ? 'world-actions' : 'flex flex-col gap-3 border-t border-line px-3 py-3 sm:flex-row sm:items-center sm:justify-between'}
        >
          {compact ? (
            <>
              <input type="hidden" name="format" value={format} />
              <label className="world-format">
                <DisciplineIcon id={discipline.id} className="size-3" />
                <span>{format}</span>
                <ChevronDown size={14} aria-hidden="true" />
                <select
                  aria-label="Project format"
                  value={discipline.id + '/' + format}
                  onChange={(event) => {
                    const option = event.target.selectedOptions[0];
                    const id = option?.dataset.discipline;
                    const next = option?.text;
                    if (id !== undefined && next !== undefined) {
                      setDisciplineId(id);
                      setFormat(next);
                    }
                  }}
                >
                  {catalog.disciplines.map((category) => (
                    <optgroup key={category.id} label={category.name}>
                      {category.formats.map((option) => (
                        <option key={option} data-discipline={category.id} value={category.id + '/' + option}>
                          {option}
                        </option>
                      ))}
                    </optgroup>
                  ))}
                </select>
              </label>
              <button type="button" className="world-inspire" aria-label="Inspire me" onClick={onInspire}>
                <Dices size={18} aria-hidden="true" /><span>Inspire me</span>
              </button>
              {original !== null && (
                <button
                  type="button"
                  className="world-undo"
                  aria-label="Restore my prompt"
                  title="Restore my prompt"
                  onClick={() => {
                    load(original);
                    setOriginal(null);
                  }}
                >
                  <Undo2 size={17} aria-hidden="true" />
                </button>
              )}
            </>
          ) : (
            <fieldset className="flex min-w-0 flex-wrap gap-1.5">
              <legend className="sr-only">Format</legend>
              {discipline.formats.map((option) => (
                <label key={option} className="chip chip-sm">
                  <input
                    type="radio"
                    name="format"
                    value={option}
                    className="sr-only"
                    checked={option === format}
                    onChange={() => {
                      setFormat(option);
                    }}
                  />
                  {option}
                </label>
              ))}
            </fieldset>
          )}
          <button
            type="submit"
            className="btn btn-primary flex-none"
            onPointerEnter={() => {
              express(ANIMATION.happy);
            }}
          >
            Start creating
            <ArrowRight className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>

      {compact ? (
        <input type="hidden" name="discipline" value={discipline.id} />
      ) : start === undefined ? (
        <fieldset className="mt-4 min-w-0">
          <legend className="sr-only">Discipline</legend>
          <div className="chip-row">
            {catalog.disciplines.map((option) => (
              <label key={option.id} className="chip">
                <input
                  type="radio"
                  name="discipline"
                  value={option.id}
                  className="sr-only"
                  checked={option.id === discipline.id}
                  onChange={() => {
                    choose(option);
                  }}
                />
                <DisciplineIcon id={option.id} className="size-3" />
                {option.name}
              </label>
            ))}
          </div>
        </fieldset>
      ) : (
        <Examples
          discipline={discipline}
          examples={start.examples}
          onPick={(example) => {
            setPrompt(example);
            field.current?.focus();
          }}
        />
      )}
      {compact ? null : (
        <p id={hintId} className="mt-3 text-sm text-muted" aria-live="polite">
          {readiness(discipline)}
        </p>
      )}
    </form>
  );
}

/** Props of {@link Examples}. */
interface ExamplesProps {
  /** The page's discipline, which the form sends as a field of its own since it offers no choice of it. */
  discipline: Discipline;
  /** The example prompts. */
  examples: readonly string[];
  /**
   * Called with the example a visitor picks.
   *
   * @param example The prompt.
   */
  onPick: (example: string) => void;
}

/**
 * Renders a content page's example prompts as chips that fill the field, and the discipline the
 * form sends.
 *
 * @param props The component's props.
 * @returns The examples.
 */
function Examples({ discipline, examples, onPick }: ExamplesProps) {
  const titleId = useId();
  return (
    <div className="mt-4 min-w-0">
      <input type="hidden" name="discipline" value={discipline.id} />
      {examples.length === 0 ? null : (
        <>
          <p id={titleId} className="flex items-center gap-2 text-sm text-muted">
            <DisciplineIcon id={discipline.id} className="size-3 text-fg" />
            Try an example
          </p>
          <ul aria-labelledby={titleId} className="mt-2.5 flex flex-wrap gap-2">
            {examples.map((example) => (
              <li key={example} className="min-w-0">
                <button
                  type="button"
                  className="chip h-auto min-h-9 py-1.5 text-left whitespace-normal"
                  onClick={() => {
                    onPick(example);
                  }}
                >
                  {example}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
