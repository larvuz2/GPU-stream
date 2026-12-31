/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * An interactive card: what the agent shows when the answer is something to see, play with, and
 * lock in (the `ui` event of `moody/STUDIO.md`).
 *
 * The card is the intelligence's, so its frame is the conversation's lavender one (`.ai-card`),
 * and the one lime thing in it is the person's: the lock-in button. A card is one of two kinds
 * under the same frame. A `components` card is a tree of the catalog's components
 * (`moody/ui.json`), drawn here by the table of renderers (`registry.ts`) over one piece of state,
 * `{id: value}`, which every input writes and every picture, text, and condition reads
 * (`context.ts`). An `html` card is a document of the agent's own, run in a sandboxed frame
 * (`HtmlCard.tsx`).
 *
 * A card has three states, and says which it is in, in a small label above its title:
 *
 * - **Open and live**: the controls change the card, and the lock-in button sends its state to
 *   `onSubmit`. A required choice not yet made holds the button and names what is missing. Once
 *   anything differs from how the card opened, the foot offers the way back to that.
 * - **Open but not live**: the controls still work, so the card can be explored, but it cannot be
 *   answered now (the agent is working, or the conversation moved past it), and it says so.
 * - **Locked**: the controls show what was locked in and take no change, and the card lists it.
 *
 * A card that asks nothing (`asksAnything`), such as a delivery shown beside the voices and
 * pictures made for it, is none of these: it is there to look at and play, so it is drawn as plain
 * content, with no frame, state, header, or foot, its title a caption under it, and it never
 * counts down. A card of many choices (a look, pick, or gallery) shows its first ones and "More"
 * where it would be taller than about 60% of the screen (`TallFold.tsx`).
 *
 * A card that names a game's templates (`unreal_templates`) is drawn as the one instant pick it
 * reads as (`unrealTemplates.ts`), and keeps its own kind on the frame for the stylesheet.
 *
 * An input may set an answer that carries the files the person is attaching to their next message
 * (`attachments`, the composer's own): a style of their own on a style picker is their line, sent
 * with the picture they attached, so the picture reaches the agent as any attachment does.
 *
 * An input may hold the card open while it is at work (`Card.hold`): a file on its way to the
 * library is not yet the input's value, so until it is in the card says so in place of locking
 * in an answer without it.
 *
 * A card may be `instant`: it has one input, a single choice, and no lock-in button. Its choices
 * are buttons, and pressing one sends the card's state at once. Until the log shows it locked,
 * the card holds the choice and takes no second one; while it cannot be answered, its choices
 * cannot be pressed.
 *
 * A card that carries `decide_seconds`, has one thing to choose besides free text, and is the newest thing asked counts down to how it opened,
 * in a line directly above its lock-in button that names what it will send and offers to wait (`Countdown.tsx`), and at zero locks in the card's
 * starting state, as pressing the button on the untouched card would. A pointer down, a key, or the
 * focus moving anywhere in the card stops it for good, and so does typing in the composer.
 *
 * The state lives here, not in the event: the page's event log is append-only and polled, and a
 * card's data may arrive again with fresh signed addresses, which must not reset what the person
 * set. The tree is keyed by each node's place in it, so a card re-read keeps its controls. What
 * the person changed on a card not yet locked in is also kept in this browser (`remember`), so a
 * reload finds a recording already in the library in its slot instead of an empty one.
 * @module
 */
import { useCallback, useEffect, useId, useMemo, useState } from 'react';
import { isRecord } from '../../lib/narrow';
import { Countdown, type DecideClock } from '../Countdown';
import { picksLook } from '../decide';
import { readPreference, writePreference } from '../hooks';
import { asksAnything, changed, inputNames, inputsOf, missing, startState, summarize, wordsOf } from './answer';
import type { Attaching } from '../useAttachments';
import { CardContext, type Card, type UploadFile } from './context';
import { useSending } from './hooks';
import { HtmlCard } from './HtmlCard';
import { LockBar } from './LockBar';
import { NodeView } from './NodeView';
import { TallFold } from './TallFold';
import type { Playing } from './oneSound';
import { instantOf, readTree, walk, type UiData, type UiMedia } from './tree';
import { cardOf } from './unrealTemplates';
import './ui.css';

/**
 * The components whose cards of many choices fold where they are too tall (`TallFold.tsx`); a
 * look, style, or showcase card is cut by the showcase itself (`fold` in `showcase/rows.ts`).
 */
const TALL_TYPES: ReadonlySet<string> = new Set(['gallery', 'pick']);

/** Props of {@link UiCard}. */
export interface UiCardProps {
  /** The `ui` event's data. */
  ui: UiData;
  /** What the person locked in, `null` while the card is open. */
  locked: { value: unknown } | null;
  /** Whether the card can be answered now. */
  live: boolean;
  /**
   * Locks the card in with its value.
   *
   * @param value The card's value.
   * @param attached Whether the message that locks it carries the files the person is attaching
   *   to it (`attachments`), as a style of their own does its picture.
   */
  onSubmit: (value: unknown, attached?: boolean) => void;
  /**
   * What the person had already changed on a `components` card, by input id, where whoever draws
   * the card kept it: the card shows these in place of the values it opens with, and still knows
   * how it opened. The gallery shows a card in the middle of a decision with it.
   */
  draft?: Record<string, unknown>;
  /**
   * What the person's changes to an open `components` card are kept under in this browser until
   * it is locked in, so a reload finds a recording or a choice where they left it rather than the
   * card as it opened; absent where the page keeps nothing.
   */
  remember?: string;
  /**
   * Takes a file the person gave a card's `upload` input into the project's library. A page that
   * passes none cannot take files, and such an input says so.
   */
  onUpload?: UploadFile;
  /**
   * The files the person is attaching to their next message, which an input may add to and send
   * with its answer (a style of their own, its picture). A page that passes none offers no file there.
   */
  attachments?: Attaching;
  /**
   * What the conversation says of counting down to the card's default, for a card with
   * `decide_seconds`; a page that passes none never counts (the gallery).
   */
  decide?: DecideClock;
}

/**
 * Renders an interactive card.
 *
 * @param props The component's props.
 * @returns The card.
 */
export function UiCard({ ui: given, remember, locked, live, onSubmit, draft, onUpload, attachments, decide }: UiCardProps) {
  const ui = cardOf(given);
  const title = useId();
  const [touches, setTouches] = useState(0);
  const asks = asksAnything(ui);
  const state = locked !== null ? 'Locked in' : !asks ? null : live ? 'Your call' : 'On hold';
  /** Counts an action of the person's inside the card, which stops its count for good. */
  const touch = (): void => {
    if (decide !== undefined) {
      setTouches((count) => count + 1);
    }
  };
  // A card that asks nothing is content: its media and words, with no frame, header, or state.
  const show = !asks && locked === null;
  const heading = (
    <h3 id={title} className="ui-card-title">
      {ui.title}
    </h3>
  );
  return (
    <section
      className={show ? 'ui-card ui-show' : 'ai-card ui-card'}
      onPointerDownCapture={touch}
      onKeyDownCapture={touch}
      onFocusCapture={touch}
      aria-labelledby={title}
      data-kind={given.kind}
      data-locked={locked !== null}
      data-ui={ui.ui_id}
    >
      {show ? null : (
        <header className="ui-card-head">
          {state === null ? null : <p className="ai-label">{state}</p>}
          {heading}
        </header>
      )}
      {ui.kind === 'html' ? (
        <HtmlCard ui={ui} locked={locked} live={live} onSubmit={onSubmit} />
      ) : (
        <ComponentsCard
          ui={ui}
          locked={locked}
          live={live}
          onSubmit={onSubmit}
          draft={draft}
          remember={remember}
          onUpload={onUpload}
          attachments={attachments}
          decide={decide === undefined ? undefined : { ...decide, touches: decide.touches + touches }}
        />
      )}
      {show ? heading : null}
    </section>
  );
}

/**
 * Renders a card made of the catalog's components, over the state its inputs share.
 *
 * @param props The component's props.
 * @returns The components and the lock-in bar.
 */
function ComponentsCard({ ui, remember, locked, live, onSubmit, draft, onUpload, attachments, decide }: UiCardProps) {
  const uid = useId();
  const root = useMemo(() => readTree(ui.spec), [ui.spec]);
  const inputs = useMemo(() => (root === null ? new Map<string, never>() : inputsOf(root)), [root]);
  const names = useMemo(() => (root === null ? new Map<string, string>() : inputNames(root)), [root]);
  const start = useMemo(() => startState(inputs), [inputs]);
  const kept = remember === undefined ? null : `card.${remember}`;
  const [changes, setChanges] = useState<Record<string, unknown>>(
    () => draft ?? (kept === null ? undefined : readPreference(kept, isRecord)) ?? {},
  );
  // What is changed and not yet sent outlives a reload; a card locked in, or put back as it opened, keeps nothing.
  useEffect(() => {
    if (kept !== null) {
      writePreference(kept, locked === null && Object.keys(changes).length > 0 ? changes : undefined);
    }
  }, [kept, changes, locked]);
  const files = useMemo(() => new Map(ui.media.map((file): [string, UiMedia] => [file.name, file])), [ui.media]);
  const [sounds] = useState(() => new Set<Playing>());
  const [holds, setHolds] = useState<Readonly<Record<string, string>>>({});
  const [sending, send] = useSending();
  // Whether the answer as last set carries the files being attached to the next message.
  const [carries, setCarries] = useState(false);
  // One function for the card's life, so an input can release its hold as it leaves the card.
  const hold = useCallback((key: string, why: string | null) => {
    setHolds((current) => {
      if (why === null && !(key in current)) {
        return current;
      }
      const rest = Object.fromEntries(Object.entries(current).filter(([held]) => held !== key));
      return why === null ? rest : { ...rest, [key]: why };
    });
  }, []);

  const frozen = locked !== null;
  // Only a card of one input can lock on a choice: there is nothing else to set first.
  const instant = instantOf(ui) && inputs.size === 1;
  const state = useMemo(
    () => ({ ...start, ...(locked === null ? changes : isRecord(locked.value) ? locked.value : {}) }),
    [start, changes, locked],
  );
  const card = useMemo(
    (): Card => ({
      state,
      set: (id, value, attached = false) => {
        if (frozen || (instant && (!live || sending))) {
          return;
        }
        setChanges((current) => ({ ...current, [id]: value }));
        setCarries(attached);
        if (instant) {
          send();
          onSubmit({ ...state, [id]: value }, attached);
        }
      },
      media: (name) => (typeof name === 'string' ? (files.get(name) ?? null) : null),
      // An instant card that cannot be answered, or whose choice is on its way, takes no press.
      frozen: frozen || (instant && (!live || sending)),
      locked: frozen,
      instant,
      upload: onUpload ?? null,
      attachments: attachments ?? null,
      hold,
      sounds,
      title: ui.title,
      words: (id) => {
        const node = inputs.get(id);
        return node === undefined ? '' : wordsOf(node, state[id]);
      },
      names,
      uid,
    }),
    [state, frozen, instant, live, sending, send, onSubmit, onUpload, attachments, hold, sounds, ui.title, files, inputs, names, uid],
  );

  if (root === null) {
    return <p className="ui-text-muted">This card cannot be shown here.</p>;
  }
  const unchosen = missing(root, inputs, state);
  // A card with no input asks nothing, so it has no button to press and nothing to count down to.
  const button = instant || inputs.size === 0 ? null : ui.submit;
  // The card goes ahead on how it opened only where that is an answer its button would send.
  // Only a simple card, with one thing to choose besides free text, goes ahead on its own.
  const choices = [...inputs].filter(([, node]) => node.type !== 'field');
  const ready =
    !frozen && button !== null && choices.length === 1 && missing(root, inputs, start) === null && !picksLook(walk(root).map((node) => node.type));
  const going = summarize(root, inputs, start)
    .filter((line) => choices.some(([id]) => id === line.id))
    .map((line) => line.words)
    .join(', ');
  return (
    <CardContext value={card}>
      <div className="ui-body">
        {walk(root).some((node) => TALL_TYPES.has(node.type)) ? (
          <TallFold>
            <NodeView node={root} />
          </TallFold>
        ) : (
          <NodeView node={root} />
        )}
      </div>
      <LockBar
        label={button}
        instant={instant ? (sending ? 'sending' : 'open') : undefined}
        locked={frozen}
        live={live}
        blocked={unchosen === null ? (Object.values(holds)[0] ?? null) : `Still to choose: ${unchosen}`}
        summary={frozen ? summarize(root, inputs, state) : []}
        changed={!frozen && !instant && changed(inputs, state, start)}
        onDefault={() => {
          setChanges({});
          setCarries(false);
        }}
        onLock={() => {
          onSubmit(state, carries);
        }}
        countdown={
          decide === undefined ? null : (
            <Countdown
              seconds={ui.decide_seconds ?? null}
              what={going === '' ? 'the choice shown' : going}
              clock={{ ...decide, armed: decide.armed && live && ready && !sending && Object.keys(holds).length === 0 }}
              onDecide={() => {
                send();
                onSubmit(start);
              }}
            />
          )
        }
      />
    </CardContext>
  );
}
