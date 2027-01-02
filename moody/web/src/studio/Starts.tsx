/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The ready starts of a new or empty project (`catalog.json`, `starts`), and the one press that goes
 * on with the work the person left.
 * @module
 */
import { useRef } from 'react';
import { ArrowRight, History, Play, Upload } from 'lucide-react';
import type { Project } from '../lib/api';
import type { Start } from '../lib/catalog';

/** Props of {@link Starts}. */
interface StartsProps {
  /** The starts, as the catalog lists them. */
  starts: readonly Start[];
  /** Whether nothing can be sent now. */
  disabled: boolean;
  /** Sends a start that needs no file. */
  onAsk: (ask: string) => void;
  /** Takes the files chosen for a start, with its words to send beside them. */
  onFiles: (files: File[], ask: string) => void;
}

/**
 * Renders the starts as large buttons. One that works on a file asks for it first, and says that it
 * may be dropped on the page instead.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function Starts({ starts, disabled, onAsk, onFiles }: StartsProps) {
  return (
    <ul className="starts">
      {starts.map((start) => (
        <li key={start.label}>
          <StartButton start={start} disabled={disabled} onAsk={onAsk} onFiles={onFiles} />
        </li>
      ))}
    </ul>
  );
}

/** What a start that takes any file of a kind asks for, by its accept value. */
const KIND_WORDS: Record<string, string> = { 'image/*': 'a picture', 'audio/*': 'a song or a sound' };

/**
 * Names the file a start takes.
 *
 * @param accept The start's accept value: a kind such as `image/*`, or extensions.
 * @returns The words after "Choose or drop".
 */
function fileWords(accept: string): string {
  return KIND_WORDS[accept] ?? `a ${accept.split(',').join(', ')} file`;
}

/** Props of {@link StartButton}. */
interface StartButtonProps extends Omit<StartsProps, 'starts'> {
  /** The start. */
  start: Start;
}

/**
 * Renders one start.
 *
 * @param props The component's props.
 * @returns The button, with its file input where it takes a file.
 */
function StartButton({ start, disabled, onAsk, onFiles }: StartButtonProps) {
  const picker = useRef<HTMLInputElement>(null);
  const { accept, ask, label } = start;
  const takes = accept !== undefined;
  const Icon = takes ? Upload : Play;
  return (
    <>
      <button
        type="button"
        className="start"
        data-file={takes ? true : undefined}
        disabled={disabled}
        onClick={() => {
          if (takes) {
            picker.current?.click();
          } else {
            onAsk(ask);
          }
        }}
      >
        <Icon className="size-4 flex-none text-lavender" aria-hidden="true" />
        <span className="min-w-0 flex-1">
          <span className="block">{label}</span>
          {takes ? (
            <span className="start-hint">
              Choose or drop {fileWords(accept)}
            </span>
          ) : null}
        </span>
        <ArrowRight className="size-4 flex-none text-faint" aria-hidden="true" />
      </button>
      {takes ? (
        <input
          ref={picker}
          type="file"
          accept={accept}
          multiple
          hidden
          tabIndex={-1}
          onChange={(event) => {
            const files = Array.from(event.target.files ?? []);
            event.target.value = '';
            if (files.length > 0) {
              onFiles(files, ask);
            }
          }}
        />
      ) : null}
    </>
  );
}

/** Props of {@link ContinueWork}. */
interface ContinueWorkProps {
  /** The session left unfinished. */
  project: Project;
  /** Opens it and goes on. */
  onContinue: (project: Project) => void;
}

/**
 * Renders the one press that goes on with a session left unfinished.
 *
 * @param props The component's props.
 * @returns The button.
 */
export function ContinueWork({ project, onContinue }: ContinueWorkProps) {
  return (
    <button
      type="button"
      className="start start-continue"
      onClick={() => {
        onContinue(project);
      }}
    >
      <History className="size-4 flex-none text-lavender" aria-hidden="true" />
      <span className="min-w-0 flex-1 truncate">Continue: {project.name}</span>
      <ArrowRight className="size-4 flex-none text-faint" aria-hidden="true" />
    </button>
  );
}
