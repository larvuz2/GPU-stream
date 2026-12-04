/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The dialog that grants an account credits by hand (`POST /v1/admin/users/{id}/credits`), opened
 * from the account's row of the users table and titled with its address.
 *
 * It holds one field, the credits, applied on Enter or with Apply; Escape, Cancel, or a click
 * outside closes it, and focus goes back to the row's action, as the platform's dialog
 * (`components/Dialog.tsx`) does. Each attempt carries a reference the page makes for it, kept
 * until the attempt succeeds or the amount is edited, so Apply pressed again after a request that
 * got no answer cannot grant twice. One line beneath the field says what the grant did or the
 * control plane's reason for refusing it, and beneath that are the account's grants, newest first,
 * with when each was made: the record the ledger keeps of them. They are read when the dialog
 * opens and come back with every grant.
 * @module
 */
import { useEffect, useId, useRef, useState, type SubmitEvent } from 'react';
import { Dialog } from '../components/Dialog';
import { creditCount, shortDateTime } from '../lib/format';
import type { CreditGrant, GrantMade, UserRow } from './api';

/** A whole number of credits as it may be typed, thousands separators included. */
const WHOLE = /^\d[\d,]*$/;

/** Props of {@link GrantDialog}. */
interface GrantDialogProps {
  /** The account credits are granted to, or `null` while the dialog is closed. */
  account: UserRow | null;
  /** Closes the dialog. */
  onClose: () => void;
  /** Grants the credits; rejects with what the control plane said. */
  onGrant: (user: string, credits: number, reference: string) => Promise<GrantMade>;
  /** Reads the account's grants; rejects with what the control plane said. */
  onReadGrants: (user: string) => Promise<CreditGrant[]>;
}

/**
 * Renders the grant dialog.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function GrantDialog({ account, onClose, onGrant, onReadGrants }: GrantDialogProps) {
  const titleId = useId();
  return (
    <Dialog open={account !== null} onClose={onClose} labelledBy={titleId}>
      {account !== null && (
        <GrantForm account={account} titleId={titleId} onClose={onClose} onGrant={onGrant} onReadGrants={onReadGrants} />
      )}
    </Dialog>
  );
}

/** Props of {@link GrantForm}. */
interface GrantFormProps extends Omit<GrantDialogProps, 'account'> {
  /** The account credits are granted to. */
  account: UserRow;
  /** The `id` the dialog is titled by. */
  titleId: string;
}

/**
 * Renders the dialog's title, field, buttons, outcome, and the account's grants.
 *
 * @param props The component's props.
 * @returns The form.
 */
function GrantForm({ account, titleId, onClose, onGrant, onReadGrants }: GrantFormProps) {
  const fieldId = useId();
  const noteId = useId();
  const [draft, setDraft] = useState('');
  const [note, setNote] = useState<string | null>(null);
  const [grants, setGrants] = useState<CreditGrant[] | null>(null);
  const [busy, setBusy] = useState(false);
  const applying = useRef(false);
  const reference = useRef(crypto.randomUUID());

  useEffect(() => {
    let current = true;
    onReadGrants(account.id).then(
      (read) => {
        if (current) {
          setGrants(read);
        }
      },
      (error: unknown) => {
        if (current) {
          setNote(error instanceof Error ? error.message : 'The grants could not be read.');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [account.id, onReadGrants]);

  /**
   * Applies what was typed, once per attempt, and says how it went.
   *
   * @param event The form's submission.
   */
  const apply = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    if (applying.current) {
      return;
    }
    const typed = draft.trim();
    if (!WHOLE.test(typed)) {
      setNote('Credits are a whole number.');
      return;
    }
    applying.current = true;
    setBusy(true);
    onGrant(account.id, Number(typed.replaceAll(',', '')), reference.current)
      .then(
        (made) => {
          reference.current = crypto.randomUUID();
          setDraft('');
          setGrants(made.grants);
          setNote(`Added ${creditCount(made.grant.credits)} credits. Balance ${creditCount(made.balance)}.`);
        },
        (error: unknown) => {
          setNote(error instanceof Error ? error.message : 'The control plane did not answer.');
        },
      )
      .finally(() => {
        applying.current = false;
        setBusy(false);
      });
  };

  return (
    <div className="admin-grant">
      <h2 id={titleId} className="admin-grant-title">
        {account.email}
      </h2>
      <p className="admin-note">{`Balance ${creditCount(account.credits)} credits.`}</p>
      <form className="admin-grant-form" onSubmit={apply} noValidate>
        <label htmlFor={fieldId} className="admin-grant-label">
          Credits
        </label>
        <input
          id={fieldId}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          className="field admin-grant-input"
          value={draft}
          readOnly={busy}
          aria-describedby={noteId}
          onChange={(event) => {
            setDraft(event.target.value);
            reference.current = crypto.randomUUID();
          }}
        />
        <div className="admin-grant-actions">
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary btn-sm" aria-disabled={busy}>
            Apply
          </button>
        </div>
      </form>
      <p id={noteId} className="admin-grant-note" aria-live="polite">
        {note}
      </p>
      {grants !== null && (
        <div>
          <h3 className="admin-breakdown-title">Added manually</h3>
          {grants.length === 0 ? (
            <p className="admin-note">None yet.</p>
          ) : (
            <ul className="admin-counts admin-grant-list">
              {grants.map((grant) => (
                <li key={grant.at}>
                  <span>{shortDateTime(grant.at)}</span>
                  <span>{`${creditCount(grant.credits)} credits`}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
