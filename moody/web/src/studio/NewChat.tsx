/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A new conversation before its project exists: what "New project" opens, at once and with no
 * dialog.
 *
 * It is the page's own beginning state, not an answer of the agent's: a title ("What are we
 * building?") over the kinds of work the catalog offers (`catalog.shortcuts`, the same list as the
 * sidebar's Create), and the message box under them with the cursor in it. Picking a kind is
 * optional. A kind the catalog offers starts that kind's opening (`Studio.tsx`, `startKind`): the
 * project is made of it, and a discipline that asks its kind opens on the card that asks; whatever
 * was typed waits in the message box. A kind not offered yet says "Soon", and shows what to expect
 * of it where the catalog has a preview (`ComingDialog.tsx`), as the sidebar does.
 *
 * A person with a session left unfinished is first offered to go on with it (`unfinished`), and one
 * with no session yet is offered the catalog's ready starts (`Starts.tsx`): each sends its message
 * at once, or takes the file it works on first.
 *
 * Writing a first message without a kind is as good a start: the project is made with no name and
 * no discipline, the message is sent, and the control plane names the project and finds its kind
 * from the words beside the agent's first turn (`moody/control/naming.py`). Files attached before
 * anything is sent (with the plus, by pasting, or by dropping them on the page) make the project
 * too, and wait there as the message's attachments with what was typed. Nothing is made until one
 * of these, so pressing "New project" and leaving leaves no empty project behind.
 *
 * Under the kinds, where the account has any (`me.ideas`), are up to three ideas of what to make
 * next, each with the sessions it grows out of. Pressing one puts its message in the message box,
 * focused, for the person to change or send; nothing is sent by itself. Words the person had typed
 * stay, with the idea's after them; another idea's, left as they were, are replaced.
 *
 * The cards and ideas are part of this page and go with it: once the conversation begins, the project's own
 * conversation takes its place. Everything is a button in the page's order, so the keyboard reaches
 * every card from the message box with Shift+Tab, and the grid closes to two columns on a phone.
 * @module
 */
import { useId, useState, type DragEvent } from 'react';
import { ShortcutIcon } from '../components/DisciplineIcon';
import type { Idea, Project } from '../lib/api';
import { catalog, shortcutDiscipline, type Shortcut } from '../lib/catalog';
import { askFor } from '../lib/starts';
import { ComingDialog } from './ComingDialog';
import { Composer } from './Composer';
import { ErrorNotice } from './Notice';
import { ContinueWork, Starts } from './Starts';
import type { Attaching } from './useAttachments';
import { SidebarButton } from './Workspace';

/** Props of {@link NewChat}. */
interface NewChatProps {
  /** What the message box starts with: a link's prompt, or nothing. */
  initialText: string;
  /** Why nothing can be started now, or `null` when it can. */
  blocked: string | null;
  /** Opens the sidebar's drawer, on a narrow screen; `null` on a wide one. */
  onOpenSidebar: (() => void) | null;
  /** Makes the project and sends its first message. Rejects with an `ApiError`. */
  onSend: (text: string) => Promise<void>;
  /** Makes the project of a kind, with what was typed waiting in its message box. Rejects with an `ApiError`. */
  onKind: (shortcut: Shortcut, text: string) => Promise<void>;
  /** Makes the project with files to attach and what was typed. Rejects with an `ApiError`. */
  onAttach: (files: File[], text: string) => Promise<void>;
  /** What the person might love to make next; the first three show. */
  ideas: readonly Idea[];
  /** The person's sessions, which name the ones an idea grows out of. */
  sessions: readonly { id: string; name: string }[];
  /** The session left unfinished, or `null`. */
  left: Project | null;
  /** Goes on with it. */
  onContinue: (project: Project) => void;
}

/** The most ideas shown. */
const IDEAS_SHOWN = 3;

/** Names in a sentence: "A", "A and B", "A, B, and C". */
const NAMES = new Intl.ListFormat('en-US');

/**
 * Renders the new conversation.
 *
 * @param props The component's props.
 * @returns The center pane.
 */
export function NewChat({ initialText, blocked, onOpenSidebar, onSend, onKind, onAttach, ideas, sessions, left, onContinue }: NewChatProps) {
  const titleId = useId();
  const ideasId = useId();
  const [text, setText] = useState(initialText);
  // How many times an idea was pressed, which the message box takes the focus on.
  const [filled, setFilled] = useState(0);
  const [starting, setStarting] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [coming, setComing] = useState<Shortcut | null>(null);
  const [dropping, setDropping] = useState(false);
  const idle = blocked === null && starting === null;

  /**
   * Starts the project one way, keeping the page as it is with the reason where that fails.
   *
   * @param key What started it: a kind's identifier, or `files`.
   * @param start The way.
   */
  async function begin(key: string, start: () => Promise<void>): Promise<void> {
    setStarting(key);
    setError(null);
    try {
      await start();
    } catch (failure) {
      setError(failure);
      setStarting(null);
    }
  }

  /**
   * Puts an idea's message in the message box.
   *
   * @param ask The message.
   */
  function take(ask: string): void {
    setText((typed) => (typed.trim() === '' || ideas.some((idea) => idea.ask === typed) ? ask : `${typed.trimEnd()}\n\n${ask}`));
    setFilled((count) => count + 1);
  }

  /**
   * Makes a project of files, with words beside them for the person to send.
   *
   * @param files The files.
   * @param words What was typed, or what the files ask for.
   */
  function startFiles(files: File[], words: string): void {
    void begin('files', () => onAttach(files, words));
  }

  // Files are taken by making the project, whose own message box then holds them.
  const attaching: Attaching = {
    items: [],
    add: (files) => {
      const taken = Array.from(files);
      if (taken.length > 0 && idle) {
        startFiles(taken, text === '' ? askFor(taken, catalog.starts) : text);
      }
    },
    remove: () => undefined,
    clear: () => undefined,
    uploading: false,
    failed: false,
    ids: [],
  };

  /**
   * Takes files dragged over the page, while a project can be made.
   *
   * @param event The drag.
   * @returns Whether the drag carries files the page takes.
   */
  function takesFiles(event: DragEvent<HTMLElement>): boolean {
    if (!idle || !event.dataTransfer.types.includes('Files')) {
      return false;
    }
    event.preventDefault();
    event.dataTransfer.dropEffect = 'copy';
    return true;
  }

  return (
    <main
      className="studio-center"
      aria-labelledby={titleId}
      onDragEnter={(event) => {
        setDropping(takesFiles(event));
      }}
      onDragOver={(event) => {
        setDropping(takesFiles(event));
      }}
      onDragLeave={(event) => {
        if (!(event.relatedTarget instanceof Node && event.currentTarget.contains(event.relatedTarget))) {
          setDropping(false);
        }
      }}
      onDrop={(event) => {
        if (takesFiles(event)) {
          attaching.add(Array.from(event.dataTransfer.files));
        }
        setDropping(false);
      }}
    >
      {dropping ? (
        <div className="drop-files" aria-hidden="true">
          <p>Drop to attach to your message</p>
        </div>
      ) : null}
      {onOpenSidebar === null ? null : (
        <div className="flex min-h-14 flex-none items-center px-4 py-2">
          <SidebarButton onOpen={onOpenSidebar} />
        </div>
      )}
      <div className="thin-scroll min-h-0 flex-1 overflow-y-auto">
        <div className="mx-auto flex min-h-full w-full max-w-[46rem] flex-col justify-center px-4 py-10 sm:px-6">
          <h1 id={titleId} className="display text-center text-[1.75rem] sm:text-4xl">
            What are we building?
          </h1>
          {left === null ? null : (
            <div className="mt-6">
              <ContinueWork project={left} onContinue={onContinue} />
            </div>
          )}
          {sessions.length > 0 ? null : (
            <div className="mt-7">
              <Starts
                starts={catalog.starts}
                disabled={!idle}
                onAsk={(ask) => {
                  void begin('start', () => onSend(ask));
                }}
                onFiles={(files, ask) => {
                  startFiles(files, text === '' ? ask : text);
                }}
              />
            </div>
          )}
          <ul className="new-kinds mt-7" aria-label="Kinds of work">
            {catalog.shortcuts.map((shortcut) => (
              <li key={shortcut.id}>
                <KindCard
                  shortcut={shortcut}
                  disabled={!idle}
                  busy={starting === shortcut.id}
                  onStart={() => {
                    void begin(shortcut.id, () => onKind(shortcut, text));
                  }}
                  onPreview={() => {
                    setComing(shortcut);
                  }}
                />
              </li>
            ))}
          </ul>
          {ideas.length === 0 ? null : (
            <section className="new-ideas" aria-labelledby={ideasId}>
              <h2 id={ideasId} className="section-label">
                Ideas for you
              </h2>
              <ul>
                {ideas.slice(0, IDEAS_SHOWN).map((idea, index) => {
                  const from = idea.from.flatMap((id) => {
                    const name = sessions.find((session) => session.id === id)?.name ?? '';
                    return name === '' ? [] : [name];
                  });
                  return (
                    <li key={index}>
                      <button
                        type="button"
                        className="new-idea"
                        onClick={() => {
                          take(idea.ask);
                        }}
                      >
                        <span className="new-idea-label">{idea.label}</span>
                        {from.length === 0 ? null : <span className="new-idea-from">From {NAMES.format(from)}</span>}
                      </button>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}
          {error === null ? null : (
            <div className="mt-5">
              <ErrorNotice error={error} />
            </div>
          )}
        </div>
      </div>
      <Composer
        value={text}
        onChange={setText}
        running={false}
        blocked={blocked}
        agree={null}
        onSend={(words) => onSend(words)}
        onStop={() => Promise.resolve()}
        attachments={attaching}
        subagents={0}
        onSubagents={() => undefined}
        autoFocus
        filled={filled}
        placeholder="Describe what you want to make"
        // Every project's agent has the blood skill, and no project is read here to ask
        blood
      />
      <ComingDialog
        shortcut={coming}
        onClose={() => {
          setComing(null);
        }}
      />
    </main>
  );
}

/** Props of {@link KindCard}. */
interface KindCardProps {
  /** The kind, as the catalog's shortcut names it. */
  shortcut: Shortcut;
  /** Whether nothing can be started now. */
  disabled: boolean;
  /** Whether this kind's project is being made. */
  busy: boolean;
  /** Starts a project of the kind. */
  onStart: () => void;
  /** Shows what to expect of a kind that is not offered yet. */
  onPreview: () => void;
}

/**
 * Renders one kind: a button that starts it, one that previews a kind still to come, or, for one
 * with nothing to preview, its name marked "Soon".
 *
 * @param props The component's props.
 * @returns The card.
 */
function KindCard({ shortcut, disabled, busy, onStart, onPreview }: KindCardProps) {
  const soon = shortcutDiscipline(shortcut) === undefined;
  const content = (
    <>
      <ShortcutIcon shortcut={shortcut} className="size-6 text-muted" />
      <span className="flex min-w-0 flex-1 flex-col leading-tight">
        <span className="truncate">{shortcut.label}</span>
        {soon ? <span className="text-[0.6875rem] text-faint">Soon</span> : null}
      </span>
      {busy ? <span className="spinner size-3.5" aria-hidden="true" /> : null}
    </>
  );
  if (soon && (shortcut.preview ?? []).length === 0) {
    return (
      <span className="new-kind" data-soon="true">
        {content}
      </span>
    );
  }
  return (
    <button
      type="button"
      className="new-kind"
      data-soon={soon ? true : undefined}
      aria-busy={busy}
      aria-label={soon ? `${shortcut.label}: soon` : undefined}
      disabled={!soon && disabled}
      onClick={soon ? onPreview : onStart}
    >
      {content}
    </button>
  );
}
