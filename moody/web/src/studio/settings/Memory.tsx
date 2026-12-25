/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Memory tab of Settings: what Moody keeps about the person across all their projects, and
 * every way to see, change, or forget it.
 *
 * It reads the whole of the account's memory each time it opens (`GET /v1/memory`), and shows, top
 * to bottom: the switch that pauses memory everywhere; the preferences, one text the person writes,
 * with a counter and Save; what Moody learned from the person's sessions, the notes under the topic
 * of each, which read as sentences and show the sessions they came from with the same Edit and minus
 * on hover or focus (always, where there is no hover), and which become the person's, and move down,
 * once rewritten; the other notes, grouped by kind, each with its text, who wrote it ("Moody
 * noticed" or "You added"), the project it came from, and its date, edited in place (Enter saves,
 * Escape cancels and gives the focus back to Edit) or forgotten at once, with a form that adds one
 * (a text the account already holds, which the control plane answers as `existing`, is said to be
 * there and takes no second row)
 * and "Forget every memory" behind a question; the skills, each with the switch that offers it to
 * the agent and a dialog that shows and edits it, where a new one is written and one is deleted;
 * and Export, which downloads all of it as one JSON file. Every bound is the response's `limits`,
 * never a constant here, and the counters count as the database does (`characters`).
 *
 * Until the memory arrives the tab shows its outline; a read that fails says so with a way to try
 * again. A control plane from before memory (404) or one whose database does not hold it yet
 * (`migrated` false) gets a sentence saying memory is not available, and nothing else. Where the
 * account has nothing yet, each part says in plain words what goes there: what Moody remembers by
 * itself, that every save shows in the chat where it can be undone or corrected, that once a project
 * has read something from outside only the person's own words are kept, and that secrets never are.
 * Beside the notes, and in the question before forgetting them all, one sentence says what the tab
 * cannot reach: a project that already read a note keeps it in its conversation until that
 * conversation is summarized.
 *
 * What the control plane refuses (a text past its limit, one that looks like a secret, the
 * account's limit reached) is said in its own words under the part that asked.
 * @module
 */
import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent, type RefObject, type SubmitEvent } from 'react';
import { Check, CircleAlert, Download, Minus, Pencil, Plus, Trash2 } from 'lucide-react';
import { Dialog } from '../../components/Dialog';
import { isMissing, type ControlPlane } from '../../lib/api';
import { cx } from '../../lib/cx';
import { shortDate } from '../../lib/format';
import {
  characters,
  groupMemories,
  KIND_NAMES,
  learnedTopics,
  MEMORY_KINDS,
  SKILL_NAME,
  SKILL_NAME_RULE,
  sortSkills,
  withMemory,
  type AccountMemory,
  type Memory,
  type MemoryKind,
  type MemoryLimits,
  type Skill,
  type SkillSummary,
} from '../../lib/memory';
import { describeError } from '../messages';
import { Notice } from '../Notice';
import { Block, TabHeading } from './parts';

/** The requests the tab makes, which the control plane answers. */
export type MemoryPlane = Pick<
  ControlPlane,
  | 'memory'
  | 'setMemorySettings'
  | 'addMemory'
  | 'changeMemory'
  | 'forgetMemory'
  | 'forgetAllMemories'
  | 'readSkill'
  | 'saveSkill'
  | 'deleteSkill'
  | 'exportMemory'
>;

/** Props of {@link MemoryTab}. */
interface MemoryTabProps {
  /** What answers the tab's requests. */
  plane: MemoryPlane;
}

/** Where the tab stands with its read. */
type Loaded =
  | { state: 'loading' }
  | { state: 'ready'; memory: AccountMemory }
  | { state: 'unavailable'; migrated: boolean }
  | { state: 'failed'; error: unknown };

/**
 * Renders the Memory tab.
 *
 * @param props The component's props.
 * @returns The tab's content.
 */
export function MemoryTab({ plane }: MemoryTabProps) {
  const [loaded, setLoaded] = useState<Loaded>({ state: 'loading' });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let current = true;
    plane
      .memory()
      .then((memory) => {
        if (current) {
          setLoaded(memory.migrated ? { state: 'ready', memory } : { state: 'unavailable', migrated: false });
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setLoaded(isMissing(failure) ? { state: 'unavailable', migrated: true } : { state: 'failed', error: failure });
        }
      });
    return () => {
      current = false;
    };
  }, [plane, attempt]);

  /**
   * Changes the memory the tab shows, as a request answered.
   *
   * @param change Makes the new memory from the old.
   */
  const update = useCallback((change: (memory: AccountMemory) => AccountMemory): void => {
    setLoaded((previous) => (previous.state === 'ready' ? { state: 'ready', memory: change(previous.memory) } : previous));
  }, []);

  const heading = (
    <TabHeading title="Memory">
      What Moody keeps about you across all your projects: how you like to work, notes it picks up as it goes, and
      skills it can reuse. Every save shows in the chat, where you can undo it.
    </TabHeading>
  );

  switch (loaded.state) {
    case 'loading':
      return (
        <>
          {heading}
          <Block>
            <div className="h-40 animate-pulse rounded-xl bg-white/[0.04]" aria-label="Loading your memory" />
          </Block>
        </>
      );
    case 'failed':
      return (
        <>
          {heading}
          <Block>
            <Notice
              tone="bad"
              title="Your memory could not be read."
              action={
                <button
                  type="button"
                  className="btn btn-ghost btn-sm mt-3"
                  onClick={() => {
                    setLoaded({ state: 'loading' });
                    setAttempt((count) => count + 1);
                  }}
                >
                  Try again
                </button>
              }
            >
              {describeError(loaded.error)}
            </Notice>
          </Block>
        </>
      );
    case 'unavailable':
      return (
        <>
          {heading}
          <Block>
            <Notice tone="info" title="Memory is not available yet.">
              {loaded.migrated
                ? 'This server does not offer memory yet. Your projects work as they always have.'
                : 'This server has memory, but it is not set up yet. Your projects work as they always have.'}
            </Notice>
          </Block>
        </>
      );
    case 'ready':
      return (
        <>
          {heading}
          <MemoryContent memory={loaded.memory} plane={plane} onUpdate={update} />
        </>
      );
  }
}

/** Props of {@link MemoryContent}. */
interface MemoryContentProps {
  /** The account's memory. */
  memory: AccountMemory;
  /** What answers the tab's requests. */
  plane: MemoryPlane;
  /** Changes the memory shown, once a request is answered. */
  onUpdate: (change: (memory: AccountMemory) => AccountMemory) => void;
}

/**
 * Renders the account's memory, part by part.
 *
 * @param props The component's props.
 * @returns The tab's blocks.
 */
function MemoryContent({ memory, plane, onUpdate }: MemoryContentProps) {
  const { limits } = memory;
  // A learned note the person just rewrote, whose row among their own takes the focus its old one held.
  const [moved, setMoved] = useState<string | null>(null);
  const addField = useRef<HTMLTextAreaElement>(null);
  const learned = useRef<HTMLDivElement>(null);

  /**
   * Changes a note and shows it as the control plane answers it.
   *
   * @param note The note.
   * @param kind Its new kind.
   * @param text Its new text.
   */
  async function change(note: Memory, kind: MemoryKind, text: string): Promise<void> {
    const changed = await plane.changeMemory(note.id, { kind, text });
    setMoved(note.origin === 'learned' && changed.origin !== 'learned' ? changed.id : null);
    onUpdate((previous) => ({ ...previous, memories: withMemory(previous.memories, changed) }));
  }

  /**
   * Forgets a note and takes it out of the list, with the focus kept in the part it was in.
   *
   * @param note The note.
   */
  async function forget(note: Memory): Promise<void> {
    await plane.forgetMemory(note.id);
    onUpdate((previous) => ({ ...previous, memories: previous.memories.filter((other) => other.id !== note.id) }));
    if (note.origin === 'learned') {
      learned.current?.focus({ preventScroll: true });
    } else {
      addField.current?.focus();
    }
  }

  return (
    <>
      <Block>
        <MasterSwitch
          on={memory.on}
          onChange={async (on) => {
            const settings = await plane.setMemorySettings({ on });
            onUpdate((previous) => ({ ...previous, on: settings.on }));
          }}
        />
      </Block>
      <Block label="Preferences">
        <PreferencesForm
          preferences={memory.preferences}
          limit={limits.preferences_characters}
          onSave={async (preferences) => {
            const settings = await plane.setMemorySettings({ preferences });
            onUpdate((previous) => ({ ...previous, preferences: settings.preferences }));
          }}
        />
      </Block>
      <Block label="What Moody knows about you">
        <div ref={learned} tabIndex={-1} className="outline-none">
          <LearnedList memories={memory.memories} limit={limits.memory_characters} onChange={change} onForget={forget} />
        </div>
      </Block>
      <Block label={`Memories · ${memory.memories.filter((note) => note.origin !== 'learned').length} of ${limits.memories}`}>
        <MemoriesList
          memories={memory.memories}
          limits={limits}
          plane={plane}
          onUpdate={onUpdate}
          addField={addField}
          moved={moved}
          onChange={change}
          onForget={forget}
        />
      </Block>
      <Block label={`Skills · ${memory.skills.length} of ${limits.skills}`}>
        <SkillsList skills={memory.skills} limits={limits} plane={plane} onUpdate={onUpdate} />
      </Block>
      <Block label="Your data">
        <ExportButton plane={plane} />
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
 * Renders the quiet line under a part that says what went wrong.
 *
 * @param props The component's props.
 * @returns The line.
 */
function RowNote({ error }: RowNoteProps) {
  return (
    <p className="secrets-note px-0" role="alert">
      <CircleAlert aria-hidden="true" />
      {typeof error === 'string' ? error : describeError(error)}
    </p>
  );
}

/** Props of {@link Counter}. */
interface CounterProps {
  /** The `id` the field it counts names it by. */
  id: string;
  /** The characters used. */
  used: number;
  /** The most there may be. */
  limit: number;
}

/**
 * Renders how many characters a field holds of how many it may.
 *
 * @param props The component's props.
 * @returns The count.
 */
function Counter({ id, used, limit }: CounterProps) {
  return (
    <span id={id} className={cx('text-xs tabular-nums', used > limit ? 'text-bad' : 'text-faint')}>
      {used.toLocaleString('en-US')} / {limit.toLocaleString('en-US')}
    </span>
  );
}

/** Props of {@link MasterSwitch}. */
interface MasterSwitchProps {
  /** Whether memory is on. */
  on: boolean;
  /** Turns it on or off. */
  onChange: (on: boolean) => Promise<void>;
}

/**
 * Renders the switch that turns memory on or off for every project.
 *
 * @param props The component's props.
 * @returns The switch, its label, and what it does.
 */
function MasterSwitch({ on, onChange }: MasterSwitchProps) {
  const labelId = useId();
  const helpId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Flips the switch and says why where it could not. */
  async function flip(): Promise<void> {
    if (busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onChange(!on);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="flex items-start gap-4">
        <div className="min-w-0 flex-1">
          <p id={labelId} className="text-sm font-medium">
            Use memory
          </p>
          <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
            {on
              ? 'Moody reads what is here in every project that uses memory, and saves new notes as it learns about you. ' +
                'Once a project has read something from outside (a page, a file, a service), it keeps only what ' +
                'you wrote yourself.'
              : 'Paused: Moody neither learns about you nor opens your other projects, and reads and saves no memory. ' +
                'Nothing here is deleted.'}
          </p>
        </div>
        <button
          type="button"
          role="switch"
          className="switch"
          aria-checked={on}
          aria-labelledby={labelId}
          aria-describedby={helpId}
          aria-busy={busy}
          onClick={() => {
            void flip();
          }}
        >
          <span className="switch-knob" aria-hidden="true" />
        </button>
      </div>
      {error === null ? null : <RowNote error={error} />}
    </>
  );
}

/** Props of {@link PreferencesForm}. */
interface PreferencesFormProps {
  /** The preferences the control plane holds. */
  preferences: string;
  /** The most characters they take. */
  limit: number;
  /** Saves them. */
  onSave: (preferences: string) => Promise<void>;
}

/**
 * Renders the preferences, their counter, and Save.
 *
 * @param props The component's props.
 * @returns The form.
 */
function PreferencesForm({ preferences, limit, onSave }: PreferencesFormProps) {
  const fieldId = useId();
  const helpId = useId();
  const countId = useId();
  // What the person typed since the preferences were last read; `null` while the field shows those held.
  const [typed, setTyped] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const shown = typed ?? preferences;
  const used = characters(shown);
  const unchanged = shown === preferences;

  /**
   * Saves the preferences.
   *
   * @param event The form's submission.
   */
  async function submit(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (unchanged || busy) {
      return;
    }
    if (used > limit) {
      setError(`Your preferences take at most ${limit.toLocaleString('en-US')} characters.`);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onSave(shown);
      setTyped(null);
      setSaved(true);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={(event) => {
        void submit(event);
      }}
    >
      <label htmlFor={fieldId} className="text-sm font-medium">
        How Moody should work with you
      </label>
      <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
        In your own words, read in every project: how you like answers, what to ask before, what to always do.
      </p>
      <textarea
        id={fieldId}
        className="field memory-text mt-2.5"
        rows={5}
        placeholder={'Keep answers short.\nAsk before anything that costs more than 20 credits.'}
        aria-describedby={`${helpId} ${countId}`}
        aria-invalid={used > limit}
        value={shown}
        onChange={(event) => {
          setTyped(event.target.value);
          setSaved(false);
          setError(null);
        }}
      />
      <div className="mt-2 flex items-center justify-between gap-3">
        <p className="flex items-center gap-1.5 text-xs text-faint" role="status">
          {saved && unchanged ? (
            <>
              <Check className="size-3.5 text-ok" aria-hidden="true" />
              Saved.
            </>
          ) : null}
        </p>
        <span className="flex items-center gap-3">
          <Counter id={countId} used={used} limit={limit} />
          <button type="submit" className="btn btn-primary btn-sm" disabled={busy || unchanged}>
            {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
            Save
          </button>
        </span>
      </div>
      {error === null ? null : <RowNote error={error} />}
    </form>
  );
}

/** What a list of notes asks for one of them. */
interface NoteActions {
  /** Changes its kind and text. */
  onChange: (note: Memory, kind: MemoryKind, text: string) => Promise<void>;
  /** Forgets it. */
  onForget: (note: Memory) => Promise<void>;
}

/** Props of {@link LearnedList}. */
interface LearnedListProps extends NoteActions {
  /** Every note; the learned ones are shown. */
  memories: Memory[];
  /** The most characters a note takes. */
  limit: number;
}

/**
 * Renders what Moody learned from the person's sessions, under the topic of each note.
 *
 * @param props The component's props.
 * @returns The list, or what will show there.
 */
function LearnedList({ memories, limit, onChange, onForget }: LearnedListProps) {
  const topics = learnedTopics(memories);
  if (topics.length === 0) {
    return (
      <div className="memory-empty">
        <p>Moody learns how you like to work as you make things. What it learns shows up here.</p>
      </div>
    );
  }
  return (
    <>
      <p className="mb-4 text-sm leading-relaxed text-muted">Learned from your projects. Change or remove anything.</p>
      {topics.map(({ topic, memories: held }) => (
        <section key={topic} className="memory-group" aria-label={topic === '' ? 'Other things' : topic}>
          {topic === '' ? null : <h5 className="memory-group-heading memory-topic">{topic}</h5>}
          <ul>
            {held.map((memory) => (
              <MemoryRow
                key={memory.id}
                memory={memory}
                limit={limit}
                onChange={(kind, text) => onChange(memory, kind, text)}
                onForget={() => onForget(memory)}
              />
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}

/** Props of {@link MemoriesList}. */
interface MemoriesListProps extends NoteActions {
  /** Takes the field that adds a note, which the tab focuses after one of these is forgotten. */
  addField: RefObject<HTMLTextAreaElement | null>;
  /** The note that has just come here from the learned ones, or `null`. */
  moved: string | null;
  /** The notes. */
  memories: Memory[];
  /** The bounds they keep to. */
  limits: MemoryLimits;
  /** What answers the tab's requests. */
  plane: MemoryPlane;
  /** Changes the memory shown. */
  onUpdate: (change: (memory: AccountMemory) => AccountMemory) => void;
}

/**
 * Renders the notes that were not learned by kind, the form that adds one, and the way to forget
 * every note, learned ones included.
 *
 * @param props The component's props.
 * @returns The list.
 */
function MemoriesList({ memories, limits, plane, onUpdate, addField, moved, onChange, onForget }: MemoriesListProps) {
  const groups = groupMemories(memories);
  const [asking, setAsking] = useState(false);

  return (
    <>
      {groups.length === 0 ? (
        <div className="memory-empty">
          <p>
            Moody keeps short notes here as it learns how you work: a preference, a fact about you or your brand, a
            correction, a decision that holds across projects.
          </p>
          <p>
            Every note it saves shows in the chat, where you can undo or correct it. Once a project has read something from
            outside (a page, a file, a service), it keeps only what you wrote yourself, and secrets are never kept.
          </p>
        </div>
      ) : (
        groups.map((group) => (
          <section key={group.kind} className="memory-group" aria-label={group.heading}>
            <h5 className="memory-group-heading">{group.heading}</h5>
            <ul className="memory-list">
              {group.memories.map((memory) => (
                <MemoryRow
                  key={memory.id}
                  memory={memory}
                  limit={limits.memory_characters}
                  takeFocus={memory.id === moved}
                  onChange={(kind, text) => onChange(memory, kind, text)}
                  onForget={() => onForget(memory)}
                />
              ))}
            </ul>
          </section>
        ))
      )}
      <AddMemory
        field={addField}
        limit={limits.memory_characters}
        full={memories.length >= limits.memories}
        most={limits.memories}
        onAdd={async (kind, text) => {
          const { existing, ...added } = await plane.addMemory(kind, text);
          onUpdate((previous) => ({ ...previous, memories: withMemory(previous.memories, added) }));
          return existing === true;
        }}
      />
      {memories.length === 0 ? null : (
        <p className="mt-4 text-xs leading-relaxed text-faint">
          A project that already read a note keeps it in its conversation until that conversation is summarized, even
          after you change or forget it here.
        </p>
      )}
      {memories.length === 0 ? null : (
        <button
          type="button"
          className="btn btn-quiet btn-sm mt-2 text-bad"
          onClick={() => {
            setAsking(true);
          }}
        >
          <Trash2 className="size-4" aria-hidden="true" />
          Forget every memory
        </button>
      )}
      <ForgetAllDialog
        open={asking}
        count={memories.length}
        onClose={() => {
          setAsking(false);
        }}
        onForget={async () => {
          await plane.forgetAllMemories();
          onUpdate((previous) => ({ ...previous, memories: [] }));
        }}
      />
    </>
  );
}

/** Who wrote a note, as its row says. */
const ORIGIN_WORDS: Readonly<Record<Memory['origin'], string>> = {
  agent: 'Moody noticed',
  person: 'You added',
  learned: 'Moody learned',
};

/** Props of {@link MemoryRow}. */
interface MemoryRowProps {
  /** The note. */
  memory: Memory;
  /** The most characters a note takes. */
  limit: number;
  /** Changes its kind and text. */
  onChange: (kind: MemoryKind, text: string) => Promise<void>;
  /** Forgets it. */
  onForget: () => Promise<void>;
  /** Whether its Edit takes the focus as the row appears. */
  takeFocus?: boolean;
}

/**
 * Renders one note: its text, where it came from, Edit, and the minus that forgets it; while it is
 * edited, its kind and text with Cancel and Save. A learned note names the sessions it came from
 * instead of its author and date, and shows them and its controls only while it is pointed at or
 * holds the focus, where the device can point.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function MemoryRow({ memory, limit, onChange, onForget, takeFocus = false }: MemoryRowProps) {
  const learned = memory.origin === 'learned';
  const [editing, setEditing] = useState(false);
  const [kind, setKind] = useState<MemoryKind>(memory.kind);
  const [text, setText] = useState(memory.text);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const editButton = useRef<HTMLButtonElement>(null);
  const textField = useRef<HTMLTextAreaElement>(null);
  const refocusEdit = useRef(false);
  const countId = useId();
  const used = characters(text.trim());

  useEffect(() => {
    if (takeFocus) {
      editButton.current?.focus();
    }
  }, [takeFocus]);

  useEffect(() => {
    if (editing) {
      textField.current?.focus();
    } else if (refocusEdit.current) {
      refocusEdit.current = false;
      editButton.current?.focus();
    }
  }, [editing]);

  /** Leaves the edit as the note was, and gives the focus back to Edit. */
  function cancel(): void {
    refocusEdit.current = true;
    setEditing(false);
    setError(null);
  }

  /**
   * Cancels on Escape without closing Settings, and saves on Enter without Shift.
   *
   * @param event The key press in the form.
   */
  function onKeyDown(event: KeyboardEvent<HTMLFormElement>): void {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      cancel();
    } else if (event.key === 'Enter' && !event.shiftKey && event.target instanceof HTMLTextAreaElement) {
      event.preventDefault();
      event.currentTarget.requestSubmit();
    }
  }

  /**
   * Saves the change.
   *
   * @param event The form's submission.
   */
  async function save(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (busy) {
      return;
    }
    const trimmed = text.trim();
    if (trimmed === '' || used > limit) {
      setError(`A memory takes 1 to ${limit} characters.`);
      return;
    }
    if (trimmed === memory.text && kind === memory.kind) {
      cancel();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onChange(kind, trimmed);
      refocusEdit.current = true;
      setEditing(false);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  /** Forgets the note; the row goes with it on success. */
  async function forget(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onForget();
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  if (editing) {
    return (
      <li className="memory-row">
        <form
          className="min-w-0 flex-1"
          aria-label="Edit memory"
          onKeyDown={onKeyDown}
          onSubmit={(event) => {
            void save(event);
          }}
        >
          <div className="flex flex-wrap gap-2">
            <select
              className="field field-sm w-auto"
              aria-label="Kind"
              value={kind}
              disabled={busy}
              onChange={(event) => {
                const chosen = MEMORY_KINDS.find((candidate) => candidate === event.target.value);
                if (chosen !== undefined) {
                  setKind(chosen);
                }
              }}
            >
              {MEMORY_KINDS.map((candidate) => (
                <option key={candidate} value={candidate}>
                  {KIND_NAMES[candidate]}
                </option>
              ))}
            </select>
          </div>
          <textarea
            ref={textField}
            className="field memory-text memory-text-sm mt-2"
            rows={2}
            aria-label="Memory"
            aria-describedby={countId}
            aria-invalid={used > limit}
            value={text}
            readOnly={busy}
            onChange={(event) => {
              setText(event.target.value);
              setError(null);
            }}
          />
          <div className="mt-2 flex items-center justify-end gap-2">
            <Counter id={countId} used={used} limit={limit} />
            <button type="button" className="btn btn-quiet btn-sm" disabled={busy} onClick={cancel}>
              Cancel
            </button>
            <button type="submit" className="btn btn-ghost btn-sm" disabled={busy || used === 0}>
              {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
              Save
            </button>
          </div>
          {error === null ? null : <RowNote error={error} />}
        </form>
      </li>
    );
  }

  const sessions = memory.sessions ?? [];

  return (
    <li className={cx('memory-row', learned && 'memory-row-learned')}>
      <div className="min-w-0 flex-1">
        <p className="memory-row-text">{memory.text}</p>
        {learned ? (
          <p className="memory-row-meta">
            {sessions.length === 0 ? '\u00a0' : `From ${sessions.map((session) => session.name).join(', ')}`}
          </p>
        ) : (
          <p className="memory-row-meta">
            {ORIGIN_WORDS[memory.origin]}
            {memory.project === null ? null : (
              <>
                {' · '}
                <span className="text-muted">{memory.project.name}</span>
              </>
            )}
            {' · '}
            <time dateTime={memory.updated_at}>{shortDate(memory.updated_at)}</time>
          </p>
        )}
        {error === null ? null : <RowNote error={error} />}
      </div>
      <span className="memory-row-actions">
        <button
          ref={editButton}
          type="button"
          className="secrets-inline"
          aria-label={`Edit: ${memory.text}`}
          disabled={busy}
          onClick={() => {
            setKind(memory.kind);
            setText(memory.text);
            setEditing(true);
          }}
        >
          <Pencil className="size-3.5" aria-hidden="true" />
        </button>
        <button
          type="button"
          className="secrets-remove"
          aria-label={`Forget: ${memory.text}`}
          disabled={busy}
          onClick={() => {
            void forget();
          }}
        >
          <Minus aria-hidden="true" />
        </button>
      </span>
    </li>
  );
}

/** Props of {@link AddMemory}. */
interface AddMemoryProps {
  /** Takes the text field, which the tab focuses after a note is forgotten. */
  field: RefObject<HTMLTextAreaElement | null>;
  /** The most characters a note takes. */
  limit: number;
  /** Whether the account holds as many notes as it may. */
  full: boolean;
  /** How many that is. */
  most: number;
  /**
   * Adds a note; resolves to whether the account already held its text, in which case the control
   * plane added nothing and answered with the note it had.
   */
  onAdd: (kind: MemoryKind, text: string) => Promise<boolean>;
}

/**
 * Renders the form that adds a note: its kind, its text, and Add.
 *
 * @param props The component's props.
 * @returns The form.
 */
function AddMemory({ field, limit, full, most, onAdd }: AddMemoryProps) {
  const [kind, setKind] = useState<MemoryKind>('fact');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [already, setAlready] = useState(false);
  const countId = useId();
  const used = characters(text.trim());

  /**
   * Adds the note.
   *
   * @param event The form's submission.
   */
  async function add(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (busy || used === 0) {
      return;
    }
    if (used > limit) {
      setError(`A memory takes at most ${limit} characters.`);
      return;
    }
    setBusy(true);
    setError(null);
    setAlready(false);
    try {
      setAlready(await onAdd(kind, text.trim()));
      setText('');
      field.current?.focus();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      className="memory-add"
      aria-label="Add a memory"
      onSubmit={(event) => {
        void add(event);
      }}
    >
      <div className="flex flex-wrap items-start gap-2">
        <select
          className="field field-sm w-auto"
          aria-label="Kind of the new memory"
          value={kind}
          disabled={busy}
          onChange={(event) => {
            const chosen = MEMORY_KINDS.find((candidate) => candidate === event.target.value);
            if (chosen !== undefined) {
              setKind(chosen);
            }
          }}
        >
          {MEMORY_KINDS.map((candidate) => (
            <option key={candidate} value={candidate}>
              {KIND_NAMES[candidate]}
            </option>
          ))}
        </select>
        <textarea
          ref={field}
          className="field memory-text memory-text-sm min-w-48 flex-1"
          rows={1}
          aria-label="New memory"
          aria-describedby={countId}
          aria-invalid={used > limit}
          placeholder="Something Moody should know about you"
          value={text}
          readOnly={busy}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }}
          onChange={(event) => {
            setText(event.target.value);
            setError(null);
            setAlready(false);
          }}
        />
        <button type="submit" className="btn btn-ghost btn-sm h-9" disabled={busy || used === 0 || full}>
          {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : <Plus className="size-4" aria-hidden="true" />}
          Add
        </button>
      </div>
      <div className="mt-1.5 flex justify-end">
        <Counter id={countId} used={used} limit={limit} />
      </div>
      {full ? <RowNote error={`You have ${most} memories, as many as an account keeps. Edit or forget one first.`} /> : null}
      {error === null ? null : <RowNote error={error} />}
      {already ? (
        <p className="mt-1 text-sm text-muted" role="status">
          That note is already in your memory, so nothing was added.
        </p>
      ) : null}
    </form>
  );
}

/** Props of {@link ForgetAllDialog}. */
interface ForgetAllDialogProps {
  /** Whether it is open. */
  open: boolean;
  /** How many notes would go. */
  count: number;
  /** Closes it. */
  onClose: () => void;
  /** Forgets every note. */
  onForget: () => Promise<void>;
}

/**
 * Renders the question before every note is forgotten.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function ForgetAllDialog({ open, count, onClose, onForget }: ForgetAllDialogProps) {
  const titleId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Forgets every note and closes, or says why it could not. */
  async function confirm(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      await onForget();
      onClose();
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} labelledBy={titleId} focusTitle>
      <h2 id={titleId} tabIndex={-1} className="pr-10 text-xl font-semibold tracking-tight">
        Forget every memory?
      </h2>
      <p className="lede mt-2 text-sm">
        Moody forgets all {count === 1 ? 'one note' : `${count} notes`} it keeps about you, in every project. Your
        preferences and skills stay. This cannot be undone. A project that already read a note keeps it in its
        conversation until that conversation is summarized.
      </p>
      {error === null ? null : <RowNote error={error} />}
      <div className="mt-6 flex justify-end gap-2">
        <button type="button" className="btn btn-quiet btn-sm" onClick={onClose}>
          Keep them
        </button>
        <button
          type="button"
          className="btn btn-danger btn-sm"
          disabled={busy}
          onClick={() => {
            void confirm();
          }}
        >
          {busy ? <span className="spinner" aria-hidden="true" /> : <Trash2 className="size-4" aria-hidden="true" />}
          Forget everything
        </button>
      </div>
    </Dialog>
  );
}

/** Props of {@link SkillsList}. */
interface SkillsListProps {
  /** The skills. */
  skills: SkillSummary[];
  /** The bounds they keep to. */
  limits: MemoryLimits;
  /** What answers the tab's requests. */
  plane: MemoryPlane;
  /** Changes the memory shown. */
  onUpdate: (change: (memory: AccountMemory) => AccountMemory) => void;
}

/** Which skill the editor is open on: a new one, or one by its name. */
type Editing = { name: string | null } | null;

/**
 * Renders the skills, each with its switch and Open, and New skill.
 *
 * @param props The component's props.
 * @returns The list.
 */
function SkillsList({ skills, limits, plane, onUpdate }: SkillsListProps) {
  const [editing, setEditing] = useState<Editing>(null);
  const sorted = sortSkills(skills);
  const full = skills.length >= limits.skills;

  /**
   * Puts a skill into the list in place of one of its name.
   *
   * @param kept The skill.
   */
  function keep(kept: Skill): void {
    const summary: SkillSummary = {
      name: kept.name,
      description: kept.description,
      enabled: kept.enabled,
      origin: kept.origin,
      updated_at: kept.updated_at,
    };
    onUpdate((previous) => ({
      ...previous,
      skills: sortSkills([...previous.skills.filter((skill) => skill.name !== kept.name), summary]),
    }));
  }

  return (
    <>
      {sorted.length === 0 ? (
        <div className="memory-empty">
          <p>
            A skill is a way of working you want Moody to follow every time: how you cut a trailer, how you name files,
            the checks before something ships. Write one here, or keep one Moody suggests in the chat.
          </p>
        </div>
      ) : (
        <ul className="memory-list">
          {sorted.map((skill) => (
            <SkillRow
              key={skill.name}
              skill={skill}
              onOpen={() => {
                setEditing({ name: skill.name });
              }}
              onEnable={async (enabled) => {
                const whole = await plane.readSkill(skill.name);
                keep(await plane.saveSkill(skill.name, { description: whole.description, body: whole.body, enabled }));
              }}
            />
          ))}
        </ul>
      )}
      <button
        type="button"
        className="btn btn-ghost btn-sm mt-4"
        disabled={full}
        onClick={() => {
          setEditing({ name: null });
        }}
      >
        <Plus className="size-4" aria-hidden="true" />
        New skill
      </button>
      {full ? <RowNote error={`You have ${limits.skills} skills, as many as an account keeps. Delete one first.`} /> : null}
      <SkillEditor
        editing={editing}
        limits={limits}
        plane={plane}
        taken={skills.map((skill) => skill.name)}
        onClose={() => {
          setEditing(null);
        }}
        onSaved={keep}
        onDeleted={(name) => {
          onUpdate((previous) => ({ ...previous, skills: previous.skills.filter((skill) => skill.name !== name) }));
        }}
      />
    </>
  );
}

/** Props of {@link SkillRow}. */
interface SkillRowProps {
  /** The skill. */
  skill: SkillSummary;
  /** Opens it in the editor. */
  onOpen: () => void;
  /** Offers it to the agent, or stops. */
  onEnable: (enabled: boolean) => Promise<void>;
}

/**
 * Renders one skill: its name, description, and origin, its switch, and Open.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function SkillRow({ skill, onOpen, onEnable }: SkillRowProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Flips the skill's switch, and says why where it could not. */
  async function flip(): Promise<void> {
    if (busy) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onEnable(!skill.enabled);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="memory-row">
      <div className="min-w-0 flex-1">
        <p className="mono text-sm text-fg">{skill.name}</p>
        <p className="mt-0.5 text-sm leading-relaxed text-muted">{skill.description}</p>
        <p className="memory-row-meta">
          {skill.origin === 'agent' ? 'Suggested by Moody' : 'Written by you'} ·{' '}
          <time dateTime={skill.updated_at}>{shortDate(skill.updated_at)}</time>
        </p>
        {error === null ? null : <RowNote error={error} />}
      </div>
      <span className="memory-row-actions">
        <button type="button" className="secrets-inline" aria-label={`Open ${skill.name}`} onClick={onOpen}>
          Open
        </button>
        <button
          type="button"
          role="switch"
          className="switch"
          aria-checked={skill.enabled}
          aria-label={`Offer ${skill.name} to Moody`}
          aria-busy={busy}
          onClick={() => {
            void flip();
          }}
        >
          <span className="switch-knob" aria-hidden="true" />
        </button>
      </span>
    </li>
  );
}

/** Props of {@link SkillEditor}. */
interface SkillEditorProps {
  /** The skill open, or `null` while the editor is closed. */
  editing: Editing;
  /** The bounds a skill keeps to. */
  limits: MemoryLimits;
  /** What answers the tab's requests. */
  plane: MemoryPlane;
  /** The names of the account's skills, which a new one may not take. */
  taken: readonly string[];
  /** Closes the editor. */
  onClose: () => void;
  /** Called with a skill once saved. */
  onSaved: (skill: Skill) => void;
  /** Called with a skill's name once deleted. */
  onDeleted: (name: string) => void;
}

/**
 * Renders the dialog that shows a skill and edits it, or writes a new one.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
function SkillEditor({ editing, ...rest }: SkillEditorProps) {
  const titleId = useId();
  return (
    <Dialog open={editing !== null} onClose={rest.onClose} labelledBy={titleId} wide>
      {editing === null ? null : <SkillForm key={editing.name ?? ''} name={editing.name} titleId={titleId} {...rest} />}
    </Dialog>
  );
}

/** Props of {@link SkillForm}. */
interface SkillFormProps extends Omit<SkillEditorProps, 'editing'> {
  /** The skill's name, or `null` for a new one. */
  name: string | null;
  /** The `id` the dialog is titled by. */
  titleId: string;
}

/**
 * Renders a skill's fields, read from the control plane for one that exists, with Save and, for
 * one that exists, Delete behind a second press.
 *
 * @param props The component's props.
 * @returns The form.
 */
function SkillForm({ name, titleId, limits, plane, taken, onClose, onSaved, onDeleted }: SkillFormProps) {
  const fresh = name === null;
  const nameId = useId();
  const nameHelpId = useId();
  const descriptionId = useId();
  const descriptionCountId = useId();
  const bodyId = useId();
  const bodyCountId = useId();
  const [loaded, setLoaded] = useState<Skill | null>(null);
  const [newName, setNewName] = useState('');
  const [description, setDescription] = useState('');
  const [body, setBody] = useState('');
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    if (name === null) {
      return;
    }
    let current = true;
    plane
      .readSkill(name)
      .then((skill) => {
        if (current) {
          setLoaded(skill);
          setDescription(skill.description);
          setBody(skill.body);
        }
      })
      .catch((failure: unknown) => {
        if (current) {
          setError(failure);
        }
      });
    return () => {
      current = false;
    };
  }, [plane, name]);

  const descriptionUsed = characters(description);
  const bodyUsed = characters(body);
  const ready = fresh || loaded !== null;

  /**
   * Checks the skill and saves it.
   *
   * @param event The form's submission.
   */
  async function save(event: SubmitEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    if (busy || !ready) {
      return;
    }
    const saving = name ?? newName;
    if (fresh && !SKILL_NAME.test(saving)) {
      setError(SKILL_NAME_RULE);
      return;
    }
    if (fresh && taken.includes(saving)) {
      setError(`You already have a skill named ${saving}. Open it to change it, or choose another name.`);
      return;
    }
    if (description.trim() === '' || descriptionUsed > limits.skill_description_characters) {
      setError(`A description takes 1 to ${limits.skill_description_characters} characters.`);
      return;
    }
    if (body.trim() === '' || bodyUsed > limits.skill_body_characters) {
      setError(`A skill takes 1 to ${limits.skill_body_characters.toLocaleString('en-US')} characters.`);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      onSaved(await plane.saveSkill(saving, { description: description.trim(), body }));
      onClose();
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  /** Deletes the skill once its second press confirms it. */
  async function remove(): Promise<void> {
    if (name === null) {
      return;
    }
    if (!deleting) {
      setDeleting(true);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await plane.deleteSkill(name);
      onDeleted(name);
      onClose();
    } catch (failure) {
      setError(failure);
      setBusy(false);
    }
  }

  return (
    <form
      onSubmit={(event) => {
        void save(event);
      }}
    >
      <h2 id={titleId} className="pr-10 text-xl font-semibold tracking-tight">
        {fresh ? 'New skill' : <span className="mono">{name}</span>}
      </h2>
      <p className="lede mt-1.5 text-sm">
        A way of working Moody follows when the description fits what it is doing, in every project that uses memory.
      </p>
      {fresh ? (
        <div className="mt-5">
          <label htmlFor={nameId} className="text-sm font-medium">
            Name
          </label>
          <input
            id={nameId}
            className="field field-sm mono mt-1.5"
            autoComplete="off"
            spellCheck={false}
            maxLength={40}
            placeholder="trailer-cut"
            aria-describedby={nameHelpId}
            aria-invalid={newName !== '' && !SKILL_NAME.test(newName)}
            value={newName}
            onChange={(event) => {
              setNewName(event.target.value.toLowerCase().replaceAll(' ', '-'));
              setError(null);
            }}
          />
          <p id={nameHelpId} className="mt-1.5 text-xs leading-relaxed text-faint">
            {SKILL_NAME_RULE}
          </p>
        </div>
      ) : null}
      <div className="mt-5">
        <div className="flex items-baseline justify-between gap-3">
          <label htmlFor={descriptionId} className="text-sm font-medium">
            When to use it
          </label>
          <Counter id={descriptionCountId} used={descriptionUsed} limit={limits.skill_description_characters} />
        </div>
        <textarea
          id={descriptionId}
          className="field memory-text memory-text-sm mt-1.5"
          rows={2}
          placeholder="How I cut a teaser from a finished animatic."
          aria-describedby={descriptionCountId}
          aria-invalid={descriptionUsed > limits.skill_description_characters}
          disabled={!ready}
          value={description}
          onChange={(event) => {
            setDescription(event.target.value);
            setError(null);
          }}
        />
      </div>
      <div className="mt-5">
        <div className="flex items-baseline justify-between gap-3">
          <label htmlFor={bodyId} className="text-sm font-medium">
            Instructions
          </label>
          <Counter id={bodyCountId} used={bodyUsed} limit={limits.skill_body_characters} />
        </div>
        <textarea
          id={bodyId}
          className="field memory-text memory-code mt-1.5"
          rows={12}
          spellCheck={false}
          placeholder={'# Trailer cut\n\n1. Start from the newest animatic.\n2. Keep it under 45 seconds.'}
          aria-describedby={bodyCountId}
          aria-invalid={bodyUsed > limits.skill_body_characters}
          disabled={!ready}
          value={body}
          onChange={(event) => {
            setBody(event.target.value);
            setError(null);
          }}
        />
      </div>
      {error === null ? null : <RowNote error={error} />}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-2">
        {fresh ? (
          <span />
        ) : (
          <button
            type="button"
            className={cx('btn btn-sm', deleting ? 'btn-danger' : 'btn-quiet text-bad')}
            disabled={busy || !ready}
            onClick={() => {
              void remove();
            }}
          >
            <Trash2 className="size-4" aria-hidden="true" />
            {deleting ? 'Delete for good' : 'Delete'}
          </button>
        )}
        <span className="flex gap-2">
          <button type="button" className="btn btn-quiet btn-sm" onClick={onClose}>
            Cancel
          </button>
          <button type="submit" className="btn btn-primary btn-sm" disabled={busy || !ready}>
            {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
            Save skill
          </button>
        </span>
      </div>
    </form>
  );
}

/** Props of {@link ExportButton}. */
interface ExportButtonProps {
  /** What answers the tab's requests. */
  plane: MemoryPlane;
}

/**
 * Renders Export, which downloads everything the account's memory holds as one JSON file.
 *
 * @param props The component's props.
 * @returns The button and what it says.
 */
function ExportButton({ plane }: ExportButtonProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  /** Reads the export and hands it to the browser as a download. */
  async function download(): Promise<void> {
    setBusy(true);
    setError(null);
    try {
      const exported = await plane.exportMemory();
      const file = new Blob([JSON.stringify(exported, null, 2)], { type: 'application/json' });
      const address = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.href = address;
      link.download = `moody-memory-${exported.exported_at.slice(0, 10)}.json`;
      link.click();
      URL.revokeObjectURL(address);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <button
        type="button"
        className="btn btn-ghost btn-sm"
        disabled={busy}
        onClick={() => {
          void download();
        }}
      >
        {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : <Download className="size-4" aria-hidden="true" />}
        Export as JSON
      </button>
      <p className="mt-2 text-xs leading-relaxed text-faint">
        One file with your preferences, every memory, and every skill.
      </p>
      {error === null ? null : <RowNote error={error} />}
    </>
  );
}
