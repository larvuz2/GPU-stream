/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio for a visitor who typed a prompt on the site before signing in, and the handover of
 * what they were written once they have.
 *
 * {@link GuestStudio} is the studio's own frame, with no account behind it: the sidebar empty but
 * for the way to sign in, the conversation with their prompt shown as sent, and the agent's first
 * reply as the control plane writes it (`lib/guest.ts`), after a bot check (`lib/turnstile.ts`)
 * that runs as the page opens. Until the first words arrive, Moody's eyes think where the reply
 * will be. {@link DIALOG_AFTER_TEXT_MS} after they do, or once a sketch of their idea has been
 * drawn and seen ({@link dialogDelay}), the sign-in dialog comes up over the conversation, low on
 * the screen and a sheet on a phone, so the prompt and the reply's first lines stay readable above
 * it while the rest goes on growing under a fade. It holds the sketch and asks for a free account,
 * which goes on from that sketch and that reply. Closing it unlocks nothing: the reply stays faded
 * after its first lines and a quiet bar in the composer's place opens the dialog again. While it is
 * open the rest of the page is inert, so the growing text is not read out behind it.
 *
 * Where the control plane writes no reply (it does not offer them, the prompt is longer than it
 * takes, the check did not pass, a cap was reached, the reply failed), the eyes keep thinking and
 * the dialog comes up {@link DIALOG_WITHOUT_REPLY_MS} after the page opens; nothing stands in for
 * the agent's words. The real first turn then runs once they have signed in.
 *
 * What was typed, with the reply's key once there is one, is kept in this browser for the length
 * of a sign-in (`deeplink.ts`) and carried by the sign-in's return address, so a return from
 * Google or an emailed link finds it, on this device or another. A sign-in that completes on the
 * page, as a password one does, hands the draft straight on.
 *
 * A visitor who chose a style in the style library and wrote nothing yet (`styles/catalog.ts`, a
 * link with `style` and no prompt) is first asked what the video is about, in Moody's words, with
 * the style shown (`StyleQuestion.tsx`, which the signed-in studio asks with too), and answers in a
 * message box ({@link GuestAnswer}). That answer is then their prompt, sent with the style, and
 * everything above follows from it: the reply, then the sign-in. The question is the page's own, written before any request, so nothing
 * is asked of the control plane, and no dialog comes up, until the visitor has answered.
 *
 * {@link GuestHandover} is the signed-in studio's center while that reply becomes a project: it
 * shows the prompt and the reply, whole, while the project that claims them is made, waits for a
 * reply still being written before claiming it, and where the reply is gone (expired, failed,
 * claimed already) has the prompt sent as the new project's first message instead, so nothing the
 * visitor typed is lost.
 * @module
 */
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode, type SubmitEvent } from 'react';
import { ArrowUp, LogIn, Plus } from 'lucide-react';
import { AuthDialog, type AuthMode } from '../components/AuthDialog';
import { DisciplineIcon } from '../components/DisciplineIcon';
import { MoodyLogo } from '../components/Moody';
import { ApiError, type GuestReplyKey, type Project } from '../lib/api';
import { brand, catalog } from '../lib/catalog';
import type { GuestService } from '../lib/guest';
import type { Sketch, SketchState } from '../lib/sketch';
import { ActivityLine, AgentRow, UserMessage } from './Conversation';
import { keepDraft, returnAddress, SEND_FIRST, type GuestStart, type ProjectDraft } from './deeplink';
import { useMediaQuery } from './hooks';
import { disciplineName } from './present';
import { Prose } from './Prose';
import { SketchFigure } from './Sketch';
import { StyleOpening } from './StyleQuestion';
import { useChosenStyle } from './useChosenStyle';
import { SidebarButton } from './Workspace';

/** How long after the reply's first words the sign-in dialog comes up. */
const DIALOG_AFTER_TEXT_MS = 1500;

/** How long after a sketch is ready the dialog comes up: its lines and colors are drawn in about two seconds, then seen. */
const DIALOG_AFTER_SKETCH_MS = 4000;

/** The longest the dialog waits for a sketch that is still being drawn. */
const DIALOG_WHILE_DRAWING_MS = 8000;

/** How long after the page opens the dialog comes up where no reply is being written. */
const DIALOG_WITHOUT_REPLY_MS = 3000;

/** How often a reply whose stream was lost is read again until it is whole. */
const READ_AGAIN_MS = 400;

/** How many characters of a faded reply a screen reader is given: about its first lines. */
const OPENING_CHARACTERS = 280;

/** The media query under which the studio's sidebar is a drawer. */
const NARROW = '(max-width: 1023.98px)';

/** What signing in goes on with beside a whole reply: the free glimpse of the idea in motion, where the catalog gives one. */
const GLIMPSE = catalog.free.clips > 0 ? 'see your idea move' : 'keep going';

/** What the free credits of a new account start with. */
const FREE_START =
  catalog.free.clips > 0 ? 'their first pictures and a short glimpse of the idea in motion' : 'their first pictures';

/** What the agent's thinking looks like while nothing is written yet. */
const THINKING = { activity: 'thinking', detail: null } as const;

/**
 * Waits a while.
 *
 * @param ms How long.
 * @returns A promise that resolves then.
 */
function pause(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

/**
 * The first lines of a reply, for a screen reader while the rest is faded.
 *
 * @param reply The reply so far.
 * @returns Its opening, cut at a word, with an ellipsis where it goes on.
 */
function openingOf(reply: string): string {
  const flat = reply.replace(/[*_#`>]/g, '').replace(/\s+/g, ' ').trim();
  if (flat.length <= OPENING_CHARACTERS) {
    return flat;
  }
  const cut = flat.slice(0, OPENING_CHARACTERS);
  return `${cut.slice(0, Math.max(cut.lastIndexOf(' '), 1))}…`;
}

/**
 * How long the sign-in dialog waits once the reply has its first words, so that it does not cover a sketch
 * the visitor has not seen.
 *
 * @param drawn How far along the reply's sketch is, or `undefined` for none.
 * @returns The wait in milliseconds, counted again from each change.
 */
function dialogDelay(drawn: SketchState | undefined): number {
  if (drawn === 'drawing') {
    return DIALOG_WHILE_DRAWING_MS;
  }
  return drawn === 'ready' ? DIALOG_AFTER_SKETCH_MS : DIALOG_AFTER_TEXT_MS;
}

/** A visitor's sketch as the page shows it: as it stands, and when the page was first told of it. */
interface Shown {
  /** The sketch. */
  sketch: Sketch;
  /** When the page was first told of it, as an ISO 8601 timestamp. */
  at: string;
}

/**
 * What the page shows after being told of a sketch.
 *
 * @param shown What it shows now.
 * @param next The sketch told of, or `undefined` for none, which changes nothing.
 * @returns The newest state, keeping when the sketch was first told of.
 */
function shownSketch(shown: Shown | null, next: Sketch | undefined): Shown | null {
  if (next === undefined) {
    return shown;
  }
  return { sketch: next, at: shown?.sketch.id === next.id ? shown.at : new Date().toISOString() };
}

/** Props of {@link GuestConversation}. */
interface GuestConversationProps {
  /** The reply's sketch and when the page was first told of it, or `null` for none. */
  sketch: Shown | null;
  /** What Moody says before the visitor's prompt, or `null` for nothing: the question a chosen style opens on. */
  opening: ReactNode;
  /** The visitor's prompt, or `null` where this device does not have it. */
  prompt: string | null;
  /** The reply so far, or `null` before its first words. */
  reply: string | null;
  /** Whether the reply is still being written. */
  writing: boolean;
  /** Whether the reply shows only its first lines, the rest faded. */
  masked: boolean;
  /** Whether Moody's eyes think where the reply will be. */
  thinking: boolean;
}

/**
 * Renders the prompt and the reply as the studio's conversation renders a message and the agent's
 * words.
 *
 * @param props The component's props.
 * @returns The conversation's scrolling region.
 */
function GuestConversation({ opening, prompt, sketch, reply, writing, masked, thinking }: GuestConversationProps) {
  return (
    <div className="relative min-h-0 flex-1">
      <div className="conversation thin-scroll h-full overflow-y-auto">
        <div className="mx-auto w-full max-w-[46rem] px-4 pt-6 pb-8 sm:px-6">
          <ol className="grid grid-cols-1 gap-y-3" aria-label="Conversation">
            {opening === null ? null : <AgentRow first>{opening}</AgentRow>}
            {prompt === null ? null : (
              <UserMessage
                text={prompt}
                queue={null}
                attachments={[]}
                assets={null}
                onOpen={() => undefined}
              />
            )}
            {sketch === null ? null : (
              <SketchFigure key={sketch.sketch.id} sketch={sketch.sketch} at={sketch.at} place="chat">
                {(frame) => <li className="mt-2 pl-10">{frame}</li>}
              </SketchFigure>
            )}
            {reply === null || reply.trim() === '' ? null : (
              <AgentRow first>
                {masked ? (
                  <>
                    <div className="guest-masked" aria-hidden="true">
                      <Prose text={reply} streaming={writing} />
                    </div>
                    <p className="sr-only">{openingOf(reply)}</p>
                  </>
                ) : (
                  <Prose text={reply} streaming={writing} />
                )}
              </AgentRow>
            )}
            {thinking ? <ActivityLine activity={THINKING} /> : null}
          </ol>
        </div>
      </div>
    </div>
  );
}

/** Props of {@link GuestHead}. */
interface GuestHeadProps {
  /** The discipline the prompt was written in, or the empty string for none. */
  discipline: string;
  /** Opens the sidebar's drawer on a narrow screen, or `null` where there is none. */
  onOpenSidebar: (() => void) | null;
}

/**
 * Renders the conversation's header as a new project's: its kind where the prompt names one.
 *
 * @param props The component's props.
 * @returns The header.
 */
function GuestHead({ discipline, onOpenSidebar }: GuestHeadProps) {
  return (
    <header className="studio-head flex min-h-14 flex-none items-center gap-3 border-b border-[var(--studio-line)] px-4 py-2 sm:px-5">
      {onOpenSidebar === null ? null : <SidebarButton onOpen={onOpenSidebar} />}
      <span className="icon-tile size-8 rounded-lg">
        <DisciplineIcon id={discipline} className="size-6" />
      </span>
      <div className="min-w-0 flex-1">
        <p className="truncate text-[0.9375rem] leading-tight font-semibold tracking-tight">New project</p>
        <p className="truncate text-xs text-muted">{discipline === '' ? brand : disciplineName(discipline)}</p>
      </div>
    </header>
  );
}

/** Props of {@link GuestAnswer}. */
interface GuestAnswerProps {
  /**
   * Called with the visitor's answer once they send it.
   *
   * @param text What they wrote, trimmed and not empty.
   */
  onSend: (text: string) => void;
}

/**
 * Renders the message box a visitor answers the style's question in, as the studio's composer
 * looks: Enter sends and Shift+Enter breaks the line. It takes the focus as it appears.
 *
 * @param props The component's props.
 * @returns The form.
 */
function GuestAnswer({ onSend }: GuestAnswerProps) {
  const [text, setText] = useState('');
  const fieldId = useId();
  const field = useRef<HTMLTextAreaElement>(null);
  const answer = text.trim();

  useEffect(() => {
    field.current?.focus({ preventScroll: true });
  }, []);

  const send = (): void => {
    if (answer !== '') {
      onSend(answer);
    }
  };
  const onSubmit = (event: SubmitEvent<HTMLFormElement>): void => {
    event.preventDefault();
    send();
  };
  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      send();
    }
  };

  return (
    <form
      className="mx-auto w-full max-w-[46rem] px-4 pb-[max(1rem,env(safe-area-inset-bottom))] sm:px-6"
      onSubmit={onSubmit}
    >
      <div className="composer">
        <label htmlFor={fieldId} className="sr-only">
          What is your video about?
        </label>
        <textarea
          ref={field}
          id={fieldId}
          rows={2}
          value={text}
          placeholder="Your idea, story, or script"
          onChange={(event) => {
            setText(event.target.value);
          }}
          onKeyDown={onKeyDown}
        />
        <div className="flex items-center gap-2 px-2.5 pb-2.5">
          <p className="hidden pl-1.5 text-[0.6875rem] text-faint sm:block">
            <kbd className="font-sans">Enter</kbd> to send · <kbd className="font-sans">Shift</kbd>+
            <kbd className="font-sans">Enter</kbd> for a new line
          </p>
          <button type="submit" className="send-btn ml-auto" aria-label="Send" title="Send" disabled={answer === ''}>
            <ArrowUp className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </form>
  );
}

/** Props of {@link GuestStudio}. */
interface GuestStudioProps {
  /** What the visitor typed, and the reply's key where one was already asked for. */
  draft: ProjectDraft;
  /** The control plane's guest routes, or `null` where none is connected. */
  service: GuestService | null;
  /** Whether this is the demo, whose sign-in completes at once and keeps nothing in the browser. */
  demo: boolean;
  /**
   * Called once a sign-in completes on the page.
   *
   * @param draft What the visitor typed, with the reply's key or the word to send it.
   */
  onSignedIn: (draft: ProjectDraft) => void;
}

/**
 * Renders the studio for a signed-out visitor who has just written a first prompt.
 *
 * @param props The component's props.
 * @returns The page.
 */
export function GuestStudio({ draft: linked, service, demo, onSignedIn }: GuestStudioProps) {
  // The answer to the style's question, which stands for the prompt a style-only link did not carry.
  const [answer, setAnswer] = useState<string | null>(null);
  const draft = useMemo<ProjectDraft>(() => (answer === null ? linked : { ...linked, prompt: answer }), [linked, answer]);
  const asking =
    linked.style !== undefined && linked.guest === undefined && (linked.prompt ?? '').trim() === '' && answer === null;
  const chosen = useChosenStyle(linked.style);
  const prompt = draft.prompt ?? null;
  const narrow = useMediaQuery(NARROW);
  const [reply, setReply] = useState<string | null>(null);
  const [writing, setWriting] = useState(false);
  // The reply's sketch, and when this page was first told of it.
  const [sketch, setSketch] = useState<Shown | null>(null);
  // Where the visitor carries on from once signed in: the reply's key, or that none was written.
  const [start, setStart] = useState<GuestStart | undefined>(draft.guest);
  const [dialog, setDialog] = useState<'waiting' | 'open' | 'closed'>('waiting');
  const [mode, setMode] = useState<AuthMode>('sign-up');
  const [drawerOpen, setDrawerOpen] = useState(false);
  const barButton = useRef<HTMLButtonElement>(null);
  const alive = useRef(true);
  const started = useRef(false);
  const written = reply !== null && reply.trim() !== '';
  const refused = start === SEND_FIRST;

  // A style's question waits for an answer, so the style is kept for a sign-in or a reload meanwhile.
  useEffect(() => {
    if (asking && !demo) {
      keepDraft(linked);
    }
  }, [asking, demo, linked]);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  // The reply is asked for once, as the page opens or the style's question is answered, or read where a reload left one asked for.
  useEffect(() => {
    if (asking || started.current) {
      return;
    }
    started.current = true;
    /**
     * Keeps what the visitor carries on from, for a sign-in that leaves the page.
     *
     * @param next The reply's key, or that none was written.
     */
    /** Whether the page is still open, read afresh after each wait. */
    const isAlive = (): boolean => alive.current;
    const carry = (next: GuestStart): void => {
      if (!demo) {
        keepDraft({ ...draft, guest: next });
      }
      if (alive.current) {
        setStart(next);
      }
    };
    /**
     * Reads a reply until it is whole, for one whose stream was lost or that was asked for earlier.
     *
     * @param key The reply's key.
     * @param from The service that reads it.
     */
    const follow = async (key: GuestReplyKey, from: GuestService): Promise<void> => {
      for (let misses = 0; misses < 5 && alive.current; ) {
        try {
          const read = await from.read(key);
          if (read === null || read.failed) {
            carry(SEND_FIRST);
            setWriting(false);
            return;
          }
          if (isAlive()) {
            setReply(read.reply);
            setWriting(!read.done);
            setSketch((shown) => shownSketch(shown, read.sketch));
          }
          if (read.done) {
            return;
          }
        } catch {
          misses += 1;
        }
        await pause(READ_AGAIN_MS);
      }
    };
    const ask = async (): Promise<void> => {
      if (!demo) {
        keepDraft(draft);
      }
      if (draft.guest !== undefined && draft.guest !== SEND_FIRST && service !== null) {
        await follow(draft.guest, service);
        return;
      }
      if (draft.guest !== undefined || prompt === null || service === null) {
        carry(SEND_FIRST);
        return;
      }
      const offer = await service.offer();
      if (offer === null || !offer.open || prompt.trim().length > offer.prompt_characters) {
        carry(SEND_FIRST);
        return;
      }
      const captcha = await service.token(offer);
      if (captcha === null) {
        carry(SEND_FIRST);
        return;
      }
      const asked: { key: GuestReplyKey | null } = { key: null };
      try {
        const ended = await service.stream(
          {
            prompt: prompt.trim(),
            discipline: draft.discipline ?? '',
            format: draft.format ?? '',
            ...(draft.style === undefined ? {} : { style: draft.style }),
            captcha,
          },
          {
            onStart: (given) => {
              asked.key = given;
              carry(given);
              if (alive.current) {
                setWriting(true);
              }
            },
            onWords: (text) => {
              if (alive.current) {
                setReply(text);
              }
            },
            onSketch: (next) => {
              if (alive.current) {
                setSketch((shown) => shownSketch(shown, next));
              }
            },
            onWritten: (end) => {
              if (end === 'failed') {
                carry(SEND_FIRST);
              }
              if (alive.current) {
                setWriting(false);
              }
            },
          },
        );
        if (ended === 'lost' && asked.key !== null) {
          await follow(asked.key, service);
        }
      } catch (failure) {
        if (failure instanceof ApiError && asked.key === null) {
          // Refused, or never reached: the visitor signs in first and the prompt is their first message.
          carry(SEND_FIRST);
        }
      }
    };
    void ask();
  }, [asking, draft, prompt, service, demo]);

  // The dialog comes up once the reply's first words, and the sketch where one is drawn, have been seen, or a while
  // after opening where none is written.
  const drawn = sketch?.sketch.state;
  useEffect(() => {
    if (dialog !== 'waiting' || (!written && !refused)) {
      return;
    }
    const timer = window.setTimeout(
      () => {
        setDialog('open');
      },
      written ? dialogDelay(drawn) : DIALOG_WITHOUT_REPLY_MS,
    );
    return () => {
      window.clearTimeout(timer);
    };
  }, [dialog, written, refused, drawn]);

  useEffect(() => {
    if (dialog === 'closed') {
      barButton.current?.focus();
    }
  }, [dialog]);

  const openDialog = (form: AuthMode): void => {
    setMode(form);
    setDrawerOpen(false);
    setDialog('open');
  };
  const carried: ProjectDraft = { ...draft, guest: start ?? SEND_FIRST };
  const discipline = draft.discipline ?? '';
  const url = drawn === 'ready' ? sketch?.sketch.url : undefined;
  const picture = url === undefined ? null : { url, caption: sketch?.sketch.caption ?? '' };

  return (
    <div className="studio" data-side="open" data-pane="collapsed">
      <nav
        className="studio-side"
        aria-label="Projects"
        data-drawer={narrow ? (drawerOpen ? 'open' : 'closed') : undefined}
      >
        <div className="flex items-center gap-2 px-4 pt-4 pb-3">
          <a href="/" aria-label={`${brand} home`} className="flex items-center gap-2.5 rounded-lg">
            <MoodyLogo className="h-9" />
            <span
              className={
                demo
                  ? 'mono rounded-sm border border-line-strong bg-ink-700 px-1.5 py-0.5 text-[0.625rem] font-semibold tracking-wider text-fg uppercase'
                  : 'mono rounded-sm border border-line px-1.5 py-0.5 text-[0.625rem] font-semibold tracking-wider text-faint uppercase'
              }
            >
              {demo ? 'Demo' : 'Studio'}
            </span>
          </a>
        </div>
        <div className="px-3">
          <button
            type="button"
            className="btn btn-ghost btn-sm w-full justify-start rounded-xl"
            onClick={() => {
              openDialog('sign-up');
            }}
          >
            <Plus className="size-4 text-fg" aria-hidden="true" />
            New project
          </button>
        </div>
        <p className="px-5 pt-6 text-sm text-faint">Your projects are kept here once you sign in.</p>
        <div className="mt-auto border-t border-line p-3">
          <button
            type="button"
            className="btn btn-primary btn-sm w-full"
            onClick={() => {
              openDialog('sign-in');
            }}
          >
            <LogIn className="size-4" aria-hidden="true" />
            Sign in
          </button>
        </div>
      </nav>
      {narrow && drawerOpen ? (
        <button
          type="button"
          className="studio-scrim"
          aria-label="Close the sidebar"
          onClick={() => {
            setDrawerOpen(false);
          }}
        />
      ) : null}

      <main className="studio-center" aria-label="New project" inert={narrow && drawerOpen}>
        <GuestHead
          discipline={discipline}
          onOpenSidebar={
            narrow
              ? () => {
                  setDrawerOpen(true);
                }
              : null
          }
        />
        <GuestConversation
          opening={
            linked.style === undefined || chosen === undefined ? null : <StyleOpening style={chosen} />
          }
          prompt={prompt}
          sketch={sketch}
          reply={reply}
          writing={writing}
          masked={dialog !== 'waiting'}
          thinking={asking ? chosen === undefined : !written}
        />
        {asking ? (
          chosen === undefined ? null : <GuestAnswer onSend={setAnswer} />
        ) : (
          <div className="guest-bar">
            <div className="guest-bar-inner">
              <p className="text-sm text-muted">
                {picture !== null
                  ? `Create a free account and ${brand} picks up from your sketch.`
                  : written
                    ? `Create a free account to read the whole reply and ${GLIMPSE}.`
                    : `Create a free account and ${brand} starts on this.`}
              </p>
              <button
                ref={barButton}
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => {
                  openDialog('sign-up');
                }}
              >
                Create account
              </button>
            </div>
          </div>
        )}
      </main>

      <AuthDialog
        mode={dialog === 'open' ? mode : null}
        onClose={() => {
          setDialog('closed');
        }}
        onModeChange={setMode}
        guest={{
          title: mode === 'sign-in' ? 'Sign in to keep going' : 'Create your free account',
          lede: `${
            picture !== null
              ? `${brand} picks up from your sketch.`
              : written
                ? 'Your project is waiting.'
                : `${brand} is ready to start on this.`
          } New accounts get free credits for ${FREE_START}.`,
          picture,
          returnTo: demo ? window.location.href : returnAddress(carried),
          onSignedIn: () => {
            onSignedIn(carried);
          },
          demo,
        }}
      />
    </div>
  );
}

/** Props of {@link GuestHandover}. */
interface GuestHandoverProps {
  /** The visitor's prompt, or `null` where this device does not have it. */
  prompt: string | null;
  /** The reply's key. */
  replyKey: GuestReplyKey;
  /** The control plane's guest routes, which the reply is read from while it is claimed. */
  service: GuestService | null;
  /** Whether the claim may start: the project list is read, so the project made joins it. */
  ready: boolean;
  /**
   * Makes the project that claims the reply. Rejects with an `ApiError`: 409 while the reply is
   * still being written, 404 once it is gone.
   */
  claim: (key: GuestReplyKey) => Promise<Project>;
  /**
   * Called with the project made, its first two messages the prompt and the reply.
   *
   * @param project The project.
   */
  onClaimed: (project: Project) => void;
  /** Called where the reply is gone: the prompt is to be sent as a new project's first message. */
  onGone: () => void;
  /** Opens the sidebar's drawer on a narrow screen, or `null` on a wide one. */
  onOpenSidebar: (() => void) | null;
}

/**
 * Renders the signed-in studio's center while a reply written before the sign-in becomes a
 * project, and makes that project.
 *
 * @param props The component's props.
 * @returns The center.
 */
export function GuestHandover({ prompt, replyKey, service, ready, claim, onClaimed, onGone, onOpenSidebar }: GuestHandoverProps) {
  const [reply, setReply] = useState<string | null>(null);
  const [writing, setWriting] = useState(false);
  const [sketch, setSketch] = useState<Shown | null>(null);
  const started = useRef(false);
  const alive = useRef(true);
  const statusId = useId();

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  useEffect(() => {
    if (!ready || started.current) {
      return;
    }
    started.current = true;
    /**
     * Reads the reply until it is whole, showing it as it grows.
     *
     * @returns Whether it is whole; `false` where it failed or is gone.
     */
    const awaitWhole = async (): Promise<boolean> => {
      for (let misses = 0; misses < 5; ) {
        try {
          const read = service === null ? null : await service.read(replyKey);
          if (read === null || read.failed) {
            return false;
          }
          if (alive.current) {
            setReply(read.reply);
            setWriting(!read.done);
            setSketch((shown) => shownSketch(shown, read.sketch));
          }
          if (read.done) {
            return true;
          }
        } catch {
          misses += 1;
        }
        await pause(READ_AGAIN_MS);
      }
      return false;
    };
    const run = async (): Promise<void> => {
      // Shown while the project is made; a reply still being written grows here until it is whole.
      void service
        ?.read(replyKey)
        .then((read) => {
          if (read !== null && alive.current) {
            setReply((shown) => shown ?? read.reply);
            setSketch((shown) => shownSketch(shown, read.sketch));
          }
        })
        .catch(() => undefined);
      for (let tries = 0; tries < 4; tries += 1) {
        try {
          onClaimed(await claim(replyKey));
          return;
        } catch (failure) {
          if (failure instanceof ApiError && failure.status === 409) {
            if (!(await awaitWhole())) {
              onGone();
              return;
            }
          } else if (failure instanceof ApiError && failure.status === 404) {
            onGone();
            return;
          } else {
            await pause(1000);
          }
        }
      }
      onGone();
    };
    void run();
  }, [ready, service, replyKey, claim, onClaimed, onGone]);

  return (
    <main className="studio-center" aria-label="New project" aria-describedby={statusId}>
      <GuestHead discipline="" onOpenSidebar={onOpenSidebar} />
      <p id={statusId} className="sr-only" role="status">
        Signed in. Your project is being made with {brand}&rsquo;s reply.
      </p>
      <GuestConversation opening={null} prompt={prompt} sketch={sketch} reply={reply} writing={writing} masked={false} thinking={reply === null} />
    </main>
  );
}
