/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent view: everything the agent has, how it decides, and the operator's settings for it.
 *
 * Its tabs (`AgentBehavior.tsx`, `AgentLists.tsx`, and `AgentTry.tsx`) change one draft, held here, which nothing
 * reads but the page and its trials until it is saved. A bar at the foot of the page then says what differs and
 * saves it, from the next turn on. A save names the version the draft was made from, so one made over another
 * page's is refused and says so, and the draft stays. Every version is kept: the history puts one back by
 * making it the draft, which is saved as a new version.
 * @module
 */
import { useEffect, useRef, useState, type KeyboardEvent } from 'react';
import { cx } from '../lib/cx';
import { shortDateTime } from '../lib/format';
import { AdminError, type AdminClient, type Period } from './api';
import { Behavior, HowItDecides } from './AgentBehavior';
import { HelpersList, SkillsList, ToolsList, WaysList } from './AgentLists';
import { TryIt } from './AgentTry';
import { AGENT_TABS, changesBetween, searchesTools, type AgentTab, type Change, type Controls, type PastVersion, type Workings } from './workings';

/** What each tab is called. */
const TAB_NAMES: Record<AgentTab, string> = {
  decides: 'How it decides',
  skills: 'Skills',
  tools: 'Tools',
  helpers: 'Subagents',
  ways: 'Ways of making',
  behavior: 'Behavior',
  try: 'Try a request',
  history: 'History',
};

/** The period uses are counted over. */
const USED_OVER: Period = 30;

/** The most characters of a version's note. */
const NOTE_MOST = 200;

/** Props of {@link AgentSection}. */
interface AgentSectionProps {
  /** Reads and writes the settings. */
  client: AdminClient;
  /** Closes the page on a refused password. */
  onPasswordRefused: (error: unknown) => void;
}

/** Props of {@link SaveBar}. */
interface SaveBarProps {
  /** What differs from the settings in use. */
  changes: Change[];
  /** Whether a save is under way. */
  saving: boolean;
  /** Why the last save was refused, or `null`. */
  problem: string | null;
  /** Whether the database can keep settings. */
  ready: boolean;
  /** Saves the draft with a note. */
  onSave: (note: string) => void;
  /** Drops the draft. */
  onDiscard: () => void;
}

/**
 * Renders what is not saved yet and what saves it.
 *
 * @param props The component's props.
 * @returns The bar.
 */
function SaveBar({ changes, saving, problem, ready, onSave, onDiscard }: SaveBarProps) {
  const [note, setNote] = useState('');
  return (
    <form
      className="admin-savebar"
      aria-label="Unsaved changes"
      onSubmit={(event) => {
        event.preventDefault();
        onSave(note);
      }}
    >
      <details>
        <summary>{changes.length === 1 ? '1 change not saved' : `${String(changes.length)} changes not saved`}</summary>
        <p className="admin-form-hint">Saving changes the agent for everyone.</p>
        <ul className="admin-form-facts">
          {changes.map((change) => (
            <li key={change.key}>{change.text}</li>
          ))}
        </ul>
      </details>
      <input
        type="text"
        className="field admin-form-input"
        aria-label="What you changed and why"
        placeholder="What you changed and why (optional)"
        maxLength={NOTE_MOST}
        value={note}
        onChange={(event) => {
          setNote(event.target.value);
        }}
      />
      <button type="button" className="btn btn-quiet btn-sm" disabled={saving} onClick={onDiscard}>
        Discard
      </button>
      <button type="submit" className="btn btn-primary btn-sm" disabled={saving || !ready}>
        {saving ? 'Saving…' : 'Save and use'}
      </button>
      <p className="admin-form-refused" role="alert">
        {problem}
      </p>
    </form>
  );
}

/** Props of {@link History}. */
interface HistoryProps {
  /** Reads the versions. */
  client: AdminClient;
  /** What the agent has, and the version in use. */
  workings: Workings;
  /** Makes a version's settings the draft. */
  onTake: (controls: Controls) => void;
  /** Says what went wrong, or closes the page on a refused password. */
  wordsOf: (error: unknown) => string;
}

/**
 * Renders the saved versions, newest first, each with what it changed from the one before, and the settings the
 * deployment ships last.
 *
 * @param props The component's props.
 * @returns The list.
 */
function History({ client, workings, onTake, wordsOf }: HistoryProps) {
  const [versions, setVersions] = useState<PastVersion[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const inUse = workings.version?.id ?? null;
  const say = useRef(wordsOf);
  useEffect(() => {
    say.current = wordsOf;
  }, [wordsOf]);
  useEffect(() => {
    let current = true;
    client.agentHistory().then(
      (read) => {
        if (current) {
          setVersions(read);
          setProblem(null);
        }
      },
      (error: unknown) => {
        if (current) {
          setProblem(say.current(error));
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, inUse]);
  if (versions === null) {
    return <p className="admin-empty">{problem ?? 'Reading the versions…'}</p>;
  }
  const shipped = { id: null, note: 'As shipped', created_at: null, controls: {} };
  const listed = [...versions, shipped];
  return (
    <section className="admin-card" aria-label="History">
      <p className="admin-note">Every save is kept. “Use again” brings one back as unsaved changes, so you can look before you save.</p>
      <ul>
        {listed.map((version, index) => {
          const changes = changesBetween(listed[index + 1]?.controls ?? {}, version.controls, workings);
          return (
            <li key={version.id ?? 'shipped'} className="admin-dial">
              <div className="min-w-0">
                <p className="admin-form-label">
                  {version.note || 'No note'}
                  {version.id === inUse && <span className="admin-sub"> · in use</span>}
                </p>
                <p className="admin-form-hint">
                  {version.created_at === null ? 'What the deployment starts with, with nothing set.' : shortDateTime(version.created_at)}
                </p>
                {version.id !== null && (
                  <ul className="admin-form-facts">
                    {changes.map((change) => (
                      <li key={change.key}>{change.text}</li>
                    ))}
                  </ul>
                )}
              </div>
              {version.id !== inUse && (
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => {
                    onTake(version.controls);
                  }}
                >
                  Use again
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/**
 * Renders the Agent view.
 *
 * @param props The component's props.
 * @returns The view.
 */
export function AgentSection({ client, onPasswordRefused }: AgentSectionProps) {
  const [workings, setWorkings] = useState<Workings | null>(null);
  const [draft, setDraft] = useState<Controls>({});
  const [tab, setTab] = useState<AgentTab>('decides');
  const [problem, setProblem] = useState<string | null>(null);
  const [refused, setRefused] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const tabs = useRef<Partial<Record<AgentTab, HTMLButtonElement | null>>>({});

  /**
   * Words a refusal, closing the page first where it was the password's.
   *
   * @param error What a request rejected with.
   * @returns What to show.
   */
  const wordsOf = (error: unknown): string => {
    if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
      onPasswordRefused(error);
    }
    return error instanceof Error ? error.message : 'The control plane did not answer.';
  };

  useEffect(() => {
    let current = true;
    client.agent(USED_OVER).then(
      (read) => {
        if (current) {
          setWorkings(read);
          setDraft(read.controls);
        }
      },
      (error: unknown) => {
        if (!current) {
          return;
        }
        if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
          onPasswordRefused(error);
        } else {
          setProblem(error instanceof Error ? error.message : 'The agent could not be read.');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, onPasswordRefused]);

  const changes = workings === null ? [] : changesBetween(workings.controls, draft, workings);
  const unsaved = changes.length > 0;

  useEffect(() => {
    if (!unsaved) {
      return undefined;
    }
    /**
     * Has the browser ask before a page with unsaved changes is left.
     *
     * @param event The page being left.
     */
    const ask = (event: BeforeUnloadEvent): void => {
      event.preventDefault();
    };
    window.addEventListener('beforeunload', ask);
    return () => {
      window.removeEventListener('beforeunload', ask);
    };
  }, [unsaved]);

  if (workings === null) {
    return <p className="admin-empty">{problem ?? 'Reading the agent…'}</p>;
  }

  /**
   * Takes changed settings.
   *
   * @param next The settings.
   */
  const change = (next: Controls): void => {
    setDraft(next);
    setSaved(false);
    setRefused(null);
  };

  /**
   * Puts the draft in use.
   *
   * @param note What the operator says of it.
   */
  const save = (note: string): void => {
    setSaving(true);
    setRefused(null);
    client
      .saveAgent(draft, note, workings.version?.id ?? null)
      .then(
        (stored) => {
          setWorkings({ ...workings, ...stored });
          setDraft(stored.controls);
          setSaved(true);
        },
        (error: unknown) => {
          setRefused(`Not saved: ${wordsOf(error)}`);
        },
      )
      .finally(() => {
        setSaving(false);
      });
  };

  /**
   * Moves between tabs with the arrow keys, as a tab list does.
   *
   * @param event The key pressed on a tab.
   */
  const stepTabs = (event: KeyboardEvent<HTMLButtonElement>): void => {
    const offset = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (offset === 0) {
      return;
    }
    event.preventDefault();
    const next = AGENT_TABS[(AGENT_TABS.indexOf(tab) + offset + AGENT_TABS.length) % AGENT_TABS.length] ?? 'decides';
    setTab(next);
    tabs.current[next]?.focus();
  };

  const lists = { workings, draft, onChange: change };
  return (
    <>
      <div className="admin-toolbar">
        <div className="segmented" role="tablist" aria-label="Agent">
          {AGENT_TABS.map((name) => (
            <button
              key={name}
              ref={(element) => {
                tabs.current[name] = element;
              }}
              id={`agent-tab-${name}`}
              type="button"
              role="tab"
              className={cx('segment', tab === name && 'bg-white/10 text-fg')}
              aria-selected={tab === name}
              aria-controls="agent-panel"
              tabIndex={tab === name ? 0 : -1}
              onClick={() => {
                setTab(name);
              }}
              onKeyDown={stepTabs}
            >
              {TAB_NAMES[name]}
            </button>
          ))}
        </div>
        <p className="admin-sub" aria-live="polite">
          {saved
            ? 'Saved. In use within half a minute.'
            : workings.version === null
              ? 'Running as shipped'
              : `Your settings of ${shortDateTime(workings.version.created_at)} are in use`}
        </p>
      </div>
      {!workings.ready && (
        <p className="admin-problem" role="alert">
          Settings cannot be saved yet: the database is missing the agent_controls migration. You can still change things here
          and try a request on them.
        </p>
      )}
      <div id="agent-panel" role="tabpanel" aria-labelledby={`agent-tab-${tab}`} className="admin-agent-panel">
        {tab === 'decides' && <HowItDecides workings={workings} draft={draft} onShow={setTab} />}
        {tab === 'skills' && <SkillsList {...lists} />}
        {tab === 'tools' && <ToolsList {...lists} onDemand={searchesTools(workings, draft)} />}
        {tab === 'helpers' && <HelpersList {...lists} />}
        {tab === 'ways' && <WaysList {...lists} />}
        {tab === 'behavior' && <Behavior {...lists} />}
        {tab === 'try' && <TryIt client={client} workings={workings} draft={draft} unsaved={unsaved} wordsOf={wordsOf} />}
        {tab === 'history' && <History client={client} workings={workings} onTake={change} wordsOf={wordsOf} />}
      </div>
      {unsaved && (
        <SaveBar
          changes={changes}
          saving={saving}
          problem={refused}
          ready={workings.ready}
          onSave={save}
          onDiscard={() => {
            change(workings.controls);
          }}
        />
      )}
    </>
  );
}
