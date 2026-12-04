/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent tab's optional block for the person's own Claude key.
 *
 * Without a key it says in one sentence what one does (Anthropic bills Claude's work to the person,
 * and their credits pay only for machines and what the agent generates) over a password field and
 * Save. With one it says it is connected and how the key ends, with Remove. The key goes to the
 * control plane, which checks it with Anthropic before keeping it sealed, and leaves this page at
 * once: the field is cleared as the request is sent, nothing keeps it after, and it is never
 * logged, put in the address, or stored in the browser. The field is a password field, so the key
 * is not shown over a shoulder, marked so password managers leave it alone: no saved password is
 * filled into it (`new-password`), and 1Password and LastPass skip it (`data-1p-ignore`,
 * `data-lpignore`). A refusal is shown in the control plane's
 * own words.
 * @module
 */
import { useId, useState, type SubmitEvent } from 'react';
import type { Me, OwnKey } from '../../lib/api';
import { ErrorNotice } from '../Notice';

/** Props of {@link OwnKeyBlock}. */
interface OwnKeyBlockProps {
  /** The account, or `null` until it has loaded. */
  me: Me | null;
  /** Checks and keeps a key; rejects with an `ApiError` the control plane words. */
  onSave: (key: string) => Promise<OwnKey>;
  /** Forgets the key. */
  onRemove: () => Promise<void>;
}

/**
 * Renders the block.
 *
 * @param props The component's props.
 * @returns The block's content.
 */
export function OwnKeyBlock({ me, onSave, onRemove }: OwnKeyBlockProps) {
  const fieldId = useId();
  const helpId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [filled, setFilled] = useState(false);
  const own = me?.own_key ?? null;

  /**
   * Sends the key in the field, and clears the field as it goes.
   *
   * @param event The form's submission.
   */
  async function save(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const field = event.currentTarget.elements.namedItem('key');
    if (!(field instanceof HTMLInputElement) || field.value.trim() === '') {
      return;
    }
    const key = field.value.trim();
    field.value = '';
    setFilled(false);
    setBusy(true);
    setError(null);
    try {
      await onSave(key);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  /** Forgets the key. */
  async function remove(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onRemove();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="max-w-lg">
      {me === null ? (
        <p className="text-sm text-muted">—</p>
      ) : own === null ? (
        <form
          onSubmit={(event) => {
            void save(event);
          }}
        >
          <p id={helpId} className="text-sm leading-relaxed text-muted">
            Claude’s work is then billed to you by Anthropic, and your credits here pay only for machines and what the
            agent makes.
          </p>
          <label htmlFor={fieldId} className="sr-only">
            Your Claude key
          </label>
          <div className="mt-3 flex flex-col gap-2 sm:flex-row">
            <input
              id={fieldId}
              name="key"
              type="password"
              className="field min-w-0 font-mono text-sm sm:flex-1"
              placeholder="sk-ant-…"
              autoComplete="new-password"
              data-1p-ignore
              data-lpignore="true"
              spellCheck={false}
              aria-describedby={helpId}
              disabled={busy}
              onChange={(event) => {
                setFilled(event.currentTarget.value.trim() !== '');
              }}
            />
            <button type="submit" className="btn btn-ghost btn-sm h-10" disabled={busy || !filled}>
              {busy ? 'Checking…' : 'Save'}
            </button>
          </div>
        </form>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="flex items-center gap-2 text-sm">
            <span className="size-2 flex-none bg-led" aria-hidden="true" />
            Connected, ending in <span className="font-mono">{own.hint}</span>
          </p>
          <button
            type="button"
            className="btn btn-quiet btn-sm"
            disabled={busy}
            onClick={() => {
              void remove();
            }}
          >
            {busy ? 'Removing…' : 'Remove'}
          </button>
        </div>
      )}
      {error === null ? null : (
        <div className="mt-3">
          <ErrorNotice error={error} />
        </div>
      )}
    </div>
  );
}
