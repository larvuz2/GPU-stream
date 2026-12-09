/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Secrets tab of Settings: the account's named values, which the agent reads by name in every
 * project, for whatever service the studio has no connection to.
 *
 * Two columns, Key and Value, one row a secret: its name, its value as dots with Edit inside the
 * field's right edge, and a round minus at the end that removes it at once, as the person's own
 * Claude key is removed; adding it again is the way back. The last row adds one: a name, a value,
 * and Save, which also replaces the value of a name already kept. The secrets are read each time
 * the tab opens, since its content mounts afresh then, and until they arrive the tab shows the
 * add row alone.
 *
 * A value goes to the control plane and leaves this page at once: its field is a password field
 * the component never holds in state, cleared as the request is sent, and the value is never
 * logged, put in the address, or stored in the browser. The control plane never returns one, so a
 * kept value is never shown again: Edit opens an empty field that replaces it, Enter saves it, and
 * Escape or Cancel leaves the value as it was, keeping Settings open. The fields are marked so
 * password managers leave them alone (`new-password`, `data-1p-ignore`, `data-lpignore`).
 *
 * A name is uppercased as it is typed and checked against `SECRET_NAME` before it is sent, so a
 * name the control plane would refuse is said at once, in `SECRET_NAME_RULE`'s words. What the
 * control plane refuses (a name it keeps for itself, one secret too many) is said in its own words
 * in a quiet line under the row that asked.
 * @module
 */
import { useEffect, useId, useRef, useState, type KeyboardEvent, type RefObject, type SubmitEvent } from 'react';
import { CircleAlert, Minus } from 'lucide-react';
import { SECRET_NAME, SECRET_NAME_RULE, SECRET_VALUE_BYTES, type Secret } from '../../lib/api';
import { shortDate } from '../../lib/format';
import { describeError } from '../messages';
import { Block, TabHeading } from './parts';

/** Props of {@link SecretsTab}. */
interface SecretsTabProps {
  /** Lists the account's secrets, sorted by name. */
  onList: () => Promise<Secret[]>;
  /** Keeps a secret or replaces one's value; rejects with an `ApiError` the control plane words. */
  onSet: (name: string, value: string) => Promise<Secret>;
  /** Forgets a secret. */
  onRemove: (name: string) => Promise<void>;
}

/** What the password fields of the tab are marked with, so nothing fills or keeps them. */
const VALUE_FIELD = {
  type: 'password',
  autoComplete: 'new-password',
  spellCheck: false,
  'data-1p-ignore': true,
  'data-lpignore': 'true',
} as const;

/**
 * Says what is wrong with a value before it is sent, as the control plane would.
 *
 * @param value The value typed.
 * @returns What is wrong, or `null` for a value the control plane takes.
 */
function valueProblem(value: string): string | null {
  return new TextEncoder().encode(value).length > SECRET_VALUE_BYTES
    ? `A value takes at most ${SECRET_VALUE_BYTES} bytes.`
    : null;
}

/**
 * Puts a secret into a list sorted by name, in place of one of the same name.
 *
 * @param secrets The list.
 * @param kept The secret.
 * @returns The new list.
 */
function withSecret(secrets: readonly Secret[], kept: Secret): Secret[] {
  return [...secrets.filter((secret) => secret.name !== kept.name), kept].sort((a, b) =>
    a.name < b.name ? -1 : a.name > b.name ? 1 : 0,
  );
}

/**
 * Renders the Secrets tab.
 *
 * @param props The component's props.
 * @returns The tab's content.
 */
export function SecretsTab({ onList, onSet, onRemove }: SecretsTabProps) {
  const [secrets, setSecrets] = useState<Secret[] | null>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const newKey = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let current = true;
    onList()
      .then((listed) => {
        if (current) {
          setSecrets(listed);
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setLoadError(failure);
        }
      });
    return () => {
      current = false;
    };
  }, [onList]);

  /**
   * Keeps a secret and puts it in the list.
   *
   * @param name Its name.
   * @param value Its value.
   */
  async function set(name: string, value: string): Promise<void> {
    const kept = await onSet(name, value);
    setSecrets((previous) => withSecret(previous ?? [], kept));
  }

  /**
   * Forgets a secret, drops it from the list, and gives the focus to the add row.
   *
   * @param name Its name.
   */
  async function remove(name: string): Promise<void> {
    await onRemove(name);
    setSecrets((previous) => previous?.filter((secret) => secret.name !== name) ?? null);
    newKey.current?.focus();
  }

  return (
    <>
      <TabHeading title="Secrets">
        Keys and tokens for services the studio has no connection to. The agent can use each one by its name in every
        project. Values are stored encrypted and never shown again.
      </TabHeading>
      <Block>
        <div className="secrets-row secrets-head" aria-hidden="true">
          <span>Key</span>
          <span>Value</span>
        </div>
        {secrets === null || secrets.length === 0 ? null : (
          <ul className="secrets-list">
            {secrets.map((secret) => (
              <SecretRow key={secret.name} secret={secret} onSet={set} onRemove={remove} />
            ))}
          </ul>
        )}
        <NewSecret ready={secrets !== null} keyField={newKey} onSet={set} />
        {loadError === null ? null : <RowNote error={loadError} />}
      </Block>
    </>
  );
}

/** Props of {@link RowNote}. */
interface RowNoteProps {
  /** What a request rejected with, or the words of a check made here. */
  error: unknown;
}

/**
 * Renders the quiet line under a row that says what went wrong.
 *
 * @param props The component's props.
 * @returns The line.
 */
function RowNote({ error }: RowNoteProps) {
  return (
    <p className="secrets-note" role="alert">
      <CircleAlert aria-hidden="true" />
      {typeof error === 'string' ? error : describeError(error)}
    </p>
  );
}

/** Props of {@link NewSecret}. */
interface NewSecretProps {
  /** Whether the secrets have been read, before which Save waits. */
  ready: boolean;
  /** Takes the name field, which the tab focuses after a removal. */
  keyField: RefObject<HTMLInputElement | null>;
  /** Keeps a secret. */
  onSet: (name: string, value: string) => Promise<void>;
}

/**
 * Renders the row that adds a secret: a name, a value, and Save.
 *
 * @param props The component's props.
 * @returns The row.
 */
function NewSecret({ ready, keyField, onSet }: NewSecretProps) {
  const [name, setName] = useState('');
  const [filled, setFilled] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const valueField = useRef<HTMLInputElement>(null);

  /**
   * Checks the row, sends it, and clears the value as it goes.
   *
   * @param event The form's submission.
   */
  async function save(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const field = valueField.current;
    if (field === null || !ready || busy) {
      return;
    }
    if (!SECRET_NAME.test(name)) {
      setError(SECRET_NAME_RULE);
      keyField.current?.focus();
      return;
    }
    const value = field.value;
    if (value === '') {
      field.focus();
      return;
    }
    const problem = valueProblem(value);
    if (problem !== null) {
      setError(problem);
      return;
    }
    field.value = '';
    setFilled(false);
    setBusy(true);
    setError(null);
    try {
      await onSet(name, value);
      setName('');
      keyField.current?.focus();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="secrets-add"
      aria-label="Add a secret"
      onSubmit={(event) => {
        void save(event);
      }}
    >
      <div className="secrets-row">
        <span className="secrets-cell">
          <input
            ref={keyField}
            className="secrets-input secrets-name"
            aria-label="Key of a new secret"
            placeholder="KEY_NAME"
            autoComplete="off"
            autoCapitalize="characters"
            spellCheck={false}
            maxLength={64}
            value={name}
            readOnly={busy}
            onChange={(event) => {
              setName(event.target.value.toUpperCase());
              setError(null);
            }}
          />
        </span>
        <span className="secrets-cell">
          <input
            ref={valueField}
            {...VALUE_FIELD}
            className="secrets-input"
            aria-label={name === '' ? 'Value of a new secret' : `Value of ${name}`}
            placeholder="Value"
            disabled={busy}
            onChange={(event) => {
              setFilled(event.currentTarget.value !== '');
              setError(null);
            }}
          />
        </span>
        <button type="submit" className="btn btn-ghost btn-sm secrets-save" disabled={!ready || busy || name === '' || !filled}>
          Save
        </button>
      </div>
      {error === null ? null : <RowNote error={error} />}
    </form>
  );
}

/** Props of {@link SecretRow}. */
interface SecretRowProps {
  /** The secret the row shows. */
  secret: Secret;
  /** Replaces its value. */
  onSet: (name: string, value: string) => Promise<void>;
  /** Forgets it. */
  onRemove: (name: string) => Promise<void>;
}

/**
 * Renders one secret: its name, its value hidden with Edit, and the minus that removes it; while
 * it is edited, an empty field for the new value with Cancel, and Save.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function SecretRow({ secret, onSet, onRemove }: SecretRowProps) {
  const { name } = secret;
  const formId = useId();
  const [editing, setEditing] = useState(false);
  const [filled, setFilled] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const editButton = useRef<HTMLButtonElement>(null);
  const valueField = useRef<HTMLInputElement>(null);
  const refocusEdit = useRef(false);

  useEffect(() => {
    if (editing) {
      valueField.current?.focus();
    } else if (refocusEdit.current) {
      refocusEdit.current = false;
      editButton.current?.focus();
    }
  }, [editing]);

  /** Leaves the edit with the value as it was, and gives the focus back to Edit. */
  function cancel(): void {
    refocusEdit.current = true;
    setEditing(false);
    setFilled(false);
    setError(null);
  }

  /**
   * Cancels the edit on Escape, without closing Settings around it.
   *
   * @param event The key press in the value field or on Cancel.
   */
  function onKeyDown(event: KeyboardEvent<HTMLFormElement>): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      cancel();
    }
  }

  /**
   * Sends the new value, and clears the field as it goes.
   *
   * @param event The form's submission.
   */
  async function save(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    const field = valueField.current;
    if (field === null || field.value === '' || busy) {
      return;
    }
    const value = field.value;
    const problem = valueProblem(value);
    if (problem !== null) {
      setError(problem);
      return;
    }
    field.value = '';
    setFilled(false);
    setBusy(true);
    setError(null);
    try {
      await onSet(name, value);
      refocusEdit.current = true;
      setEditing(false);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  /** Forgets the secret; the row goes with it on success. */
  async function remove(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onRemove(name);
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <li>
      <div className="secrets-row">
        <span className="secrets-cell secrets-name" title={`${name} · set ${shortDate(secret.updated_at)}`}>
          <span className="truncate">{name}</span>
        </span>
        {editing ? (
          <form
            id={formId}
            className="secrets-cell"
            aria-label={`New value for ${name}`}
            onKeyDown={onKeyDown}
            onSubmit={(event) => {
              void save(event);
            }}
          >
            <input
              ref={valueField}
              {...VALUE_FIELD}
              className="secrets-input"
              aria-label={`New value for ${name}`}
              placeholder="New value"
              disabled={busy}
              onChange={(event) => {
                setFilled(event.currentTarget.value !== '');
                setError(null);
              }}
            />
            <button type="button" className="secrets-inline" disabled={busy} onClick={cancel}>
              Cancel
            </button>
          </form>
        ) : (
          <span className="secrets-cell">
            <span className="secrets-dots" aria-hidden="true">
              ••••••••••••
            </span>
            <span className="sr-only">Hidden</span>
            <button
              ref={editButton}
              type="button"
              className="secrets-inline"
              aria-label={`Edit ${name}`}
              disabled={busy}
              onClick={() => {
                setEditing(true);
              }}
            >
              Edit
            </button>
          </span>
        )}
        {editing ? (
          <button type="submit" form={formId} className="btn btn-ghost btn-sm secrets-save" disabled={busy || !filled}>
            Save
          </button>
        ) : (
          <button
            type="button"
            className="secrets-remove"
            aria-label={`Remove ${name}`}
            disabled={busy}
            onClick={() => {
              void remove();
            }}
          >
            <Minus aria-hidden="true" />
          </button>
        )}
      </div>
      {error === null ? null : <RowNote error={error} />}
    </li>
  );
}
