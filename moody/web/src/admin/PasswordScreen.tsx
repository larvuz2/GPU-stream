/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The admin page's first screen: the password, and why the last one did not open it.
 *
 * The field is a form's, so a password manager fills it, but the form never submits itself: the
 * handler takes the value and stops the browser's own submission before anything else, and the
 * form posts rather than gets in any case, so the password is never put in an address. What the
 * control plane said of a refusal is shown as it said it: a wrong password, a client locked out for
 * guessing, or admin routes switched off.
 * @module
 */
import { LockKeyhole } from 'lucide-react';
import { useState, type SubmitEvent } from 'react';
import { BrandMark } from '../components/Brand';
import { brand } from '../lib/catalog';

/** Props of {@link PasswordScreen}. */
interface PasswordScreenProps {
  /** Tries a password. */
  onSubmit: (password: string) => void;
  /** Whether a password is being tried. */
  busy: boolean;
  /** Why the last password did not open the page, or `null`. */
  error: string | null;
  /** Why no password can be tried at all, such as a build with no control plane, or `null`. */
  unavailable: string | null;
  /** A line under the field, such as the demo's password. */
  hint?: string;
}

/**
 * Renders the password screen.
 *
 * @param props The component's props.
 * @returns The screen.
 */
export function PasswordScreen({ onSubmit, busy, error, unavailable, hint }: PasswordScreenProps) {
  const [password, setPassword] = useState('');

  /**
   * Tries the password typed, without letting the browser submit the form.
   *
   * @param event The form's submission.
   */
  const submit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (password !== '' && !busy && unavailable === null) {
      onSubmit(password);
    }
  };

  return (
    <main className="grid min-h-dvh place-items-center px-4 py-12">
      <form className="admin-lock" method="post" onSubmit={submit} noValidate>
        <BrandMark className="h-6 text-fg" />
        <span className="icon-tile mt-7 size-12">
          <LockKeyhole className="size-5" aria-hidden="true" />
        </span>
        <h1 className="display mt-4 text-2xl">{brand} admin</h1>
        <p className="mt-2 text-sm text-muted">Read-only figures for the operator. Enter the admin password.</p>
        <label className="mt-6 block w-full text-left text-sm font-semibold" htmlFor="admin-password">
          Password
        </label>
        <input
          id="admin-password"
          className="field mt-2"
          type="password"
          name="password"
          autoComplete="current-password"
          autoFocus
          value={password}
          aria-invalid={error !== null}
          aria-describedby={error !== null ? 'admin-password-error' : hint !== undefined ? 'admin-password-hint' : undefined}
          disabled={unavailable !== null}
          onChange={(event) => {
            setPassword(event.target.value);
          }}
        />
        {hint !== undefined && (
          <p id="admin-password-hint" className="mt-2 w-full text-left text-xs text-muted">
            {hint}
          </p>
        )}
        {(error ?? unavailable) !== null && (
          <p id="admin-password-error" className="admin-lock-error" role="alert">
            {error ?? unavailable}
          </p>
        )}
        <button
          type="submit"
          className="btn btn-primary mt-5 w-full"
          disabled={busy || password === '' || unavailable !== null}
        >
          {busy ? 'Checking…' : 'Open'}
        </button>
      </form>
    </main>
  );
}
