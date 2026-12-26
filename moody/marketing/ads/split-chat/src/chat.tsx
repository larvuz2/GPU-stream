/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The chat panel: the studio's own conversation parts over a config's conversation.
 *
 * The person's bubble is `Conversation.tsx`'s `UserMessage`, an agent entry its `AgentRow` around
 * `Prose`, and a card is `ui/UiCard.tsx` itself, given the config's card as the `ui` event the
 * control plane would send and its value at the time as the card's `draft`. The card holds that
 * draft in state of its own, so it is keyed by its value and drawn anew when the value moves.
 * The agent's mark is the studio's face, drawn from the motion library at the ad's time rather
 * than by its own animation loop. The composer and the lock line have no export, so their markup
 * and classes are repeated here.
 *
 * The list stands on the panel's foot and an entry grows into it, which scrolls what is above it
 * up as the studio's following view does, with no scroll position to keep between frames.
 * @module
 */
import { useLayoutEffect, useRef, type CSSProperties, type ReactNode } from 'react';
import { ArrowUp, Lock, Plus } from 'lucide-react';
import { ANIMATION, drawPoints, FACE_VIEW, facePoints } from '../../../../web/src/lib/moody.ts';
import { AgentRow, UserMessage } from '../../../../web/src/studio/Conversation.tsx';
import { Prose } from '../../../../web/src/studio/Prose.tsx';
import { UiCard } from '../../../../web/src/studio/ui/UiCard.tsx';
import { PartView } from './parts.tsx';
import type { UiData } from '../../../../web/src/lib/api.ts';
import type { AdConfig, CardSpec, ChatItem } from '../config.ts';
import { clamp, easeOut, progress, spring } from './math.ts';
import type { Media } from './media.ts';
import { cardValue, composerAt, type ItemOf, type Panel } from './state.ts';

/** How long an entry takes to grow into the conversation. */
const ENTER = 0.32;
/** How many words of an agent's answer arrive together, and how often. */
const CHUNK = { words: 2, seconds: 0.09 };

/** Props of {@link Face}. */
interface FaceProps {
  /** Seconds since the entry appeared. */
  age: number;
  /** The expression held, or `undefined` for blinking. */
  mood: 'angry' | 'surprised' | undefined;
}

/** Renders the agent's mark: the wordmark's eyes, blinking, or holding an expression under their brows. */
function Face({ age, mood }: FaceProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    if (canvas.current !== null) {
      // An expression is held at its fullest rather than played through to rest.
      const points = mood === undefined ? facePoints(ANIMATION.blinkAndWink, Math.max(0, age) % 6) : facePoints(ANIMATION[mood], Math.min(mood === 'angry' ? 2 : 1.5, 0.9 + age * 2));
      drawPoints(canvas.current, points, FACE_VIEW);
    }
  });
  return (
    <span className="agent-mark">
      <canvas ref={canvas} className="ad-face block text-white" />
    </span>
  );
}

/** The `ui` event a card of the config stands for. */
function uiData(id: string, card: CardSpec, media: Media): UiData {
  const spec =
    card.kind === 'pick'
      ? { type: 'pick', id: card.input, columns: 3, options: card.tiles.map(({ value, label, image }) => ({ value, label, image })) }
      : {
          type: 'stack',
          children: [
            { type: 'slider', id: card.input, label: card.label, min: 0, max: 100, value: card.start },
            { type: 'row', children: card.ends.map((end) => ({ type: 'text', tone: 'muted', text: end })) },
          ],
        };
  const files = card.kind === 'pick' ? card.tiles.map((tile) => ({ name: tile.image, kind: 'image' as const, url: media.key(tile.image) })) : [];
  return { ui_id: id, kind: 'components', title: card.title, submit: card.button, waits: false, spec, media: files };
}

/** Props of {@link Card}. */
interface CardProps {
  /** The card. */
  item: ItemOf<'card'>;
  /** The time. */
  t: number;
  /** The ad's media. */
  media: Media;
}

/** Renders a card at a time. */
function Card({ item, t, media }: CardProps) {
  const value = cardValue(item, t);
  const locked = item.lockAt !== undefined && t >= item.lockAt;
  const draft = value === null ? {} : { [item.card.input]: value };
  return (
    <div data-ad-card={item.id} className={`ad-card ad-card-${item.card.kind}`}>
      <UiCard
        key={`${String(value)} ${String(locked)}`}
        ui={uiData(item.id, item.card, media)}
        draft={draft}
        locked={locked ? { value: draft } : null}
        live
        onSubmit={() => undefined}
      />
    </div>
  );
}

/** How far a card newer than \`item\` is in: what still peeks above that card is only noise. */
function covered(ad: AdConfig, item: ItemOf<'card'>, t: number): number {
  const newer = ad.chat.find((other) => other.kind === 'card' && other.at > item.at && t >= other.at);
  return newer === undefined ? 0 : easeOut(progress(t, newer.at, ENTER));
}

/** Props of {@link Entering}. */
interface EnteringProps {
  /** How far the entry is in, 0 to 1. */
  p: number;
  /** How far a newer card has taken its place, which fades what is left of it above. */
  fade: number;
  /** Whether it comes up whole from below, as a card does, rather than opening where it stands. */
  rise: boolean;
  /** The entry, a list item. */
  children: ReactNode;
}

/** Renders an entry at the height it has grown to. */
function Entering({ p, fade, rise, children }: EnteringProps) {
  return (
    <div className="ad-entering" data-rise={rise ? true : undefined} style={{ gridTemplateRows: `${String(p)}fr`, opacity: p * (1 - fade) }}>
      <ol className="ad-entry">{children}</ol>
    </div>
  );
}

/** Props of {@link Item}. */
interface ItemProps {
  /** The ad. */
  ad: AdConfig;
  /** The entry. */
  item: ChatItem;
  /** The time. */
  t: number;
  /** The ad's media. */
  media: Media;
}

/** Renders one entry of the conversation, grown to where it is at the time. */
function Item({ ad, item, t, media }: ItemProps) {
  const age = t - item.at;
  const words = item.kind === 'agent' ? item.text.split(' ') : [];
  return (
    <Entering p={item.fresh === true ? 1 : easeOut(progress(t, item.at, ENTER))} fade={item.kind === 'card' ? covered(ad, item, t) : 0} rise={item.kind === 'card'}>
      {item.kind === 'part' ? (
        <li>
          <PartView item={item} t={t} media={media} />
        </li>
      ) : item.kind === 'user' ? (
        <UserMessage text={item.text} queue={null} attachments={[]} assets={null} onOpen={() => undefined} />
      ) : item.kind === 'lock' ? (
        <li>
          <div className="lock-line">
            <Lock className="size-3.5 flex-none text-lime" aria-hidden="true" />
            <span className="min-w-0 truncate">{item.text}</span>
          </div>
        </li>
      ) : item.kind === 'card' ? (
        <li>
          <Card item={item} t={t} media={media} />
        </li>
      ) : item.alone === undefined ? (
        <AgentRow first mark={<Face age={age} mood={item.face} />}>
          <Prose text={words.slice(0, CHUNK.words * (1 + Math.floor(age / CHUNK.seconds))).join(' ')} streaming={age < (words.length / CHUNK.words) * CHUNK.seconds} />
        </AgentRow>
      ) : (
        <li className={item.alone.finding === true ? 'ad-alone ad-finding' : 'ad-alone'} style={{ transform: `scale(${String(0.55 + 0.45 * spring(age, 20, 0.5))})` }}>
          <Face age={age} mood={item.face} />
          <Prose text={item.text} />
        </li>
      )}
    </Entering>
  );
}

/** Props of {@link Stack}. */
interface StackProps {
  /** The ad. */
  ad: AdConfig;
  /** The entries it holds. */
  items: readonly ChatItem[];
  /** The time. */
  t: number;
  /** Where the panel is. */
  panel: Panel;
  /** The ad's media. */
  media: Media;
  /** How it is moved while it takes another's place. */
  style?: CSSProperties | undefined;
}

/** Renders a run of the conversation: its list, and the entry that stands alone where one does. */
function Stack({ ad, items, t, panel, media, style }: StackProps) {
  // The entry that stands alone, once what came before it has started to leave.
  const alone = items.find((item) => item.kind === 'agent' && item.alone !== undefined && t >= item.alone.clearFrom);
  const cut = alone === undefined ? Infinity : alone.at;
  const left = alone?.kind === 'agent' && alone.alone !== undefined ? easeOut(progress(t, alone.alone.clearFrom, 0.3)) : 0;
  return (
    <>
      <div className="ad-conversation" style={style}>
        <div className="ad-list" style={{ transform: `translateY(${String(-left * panel.height)}px)`, opacity: 1 - left }}>
          {items.filter((item) => item.at < cut).map((item) => <Item key={item.at} ad={ad} item={item} t={t} media={media} />)}
        </div>
      </div>
      {alone === undefined ? null : (
        <div className="ad-moment" style={style}>
          {items.filter((item) => item.at >= cut).map((item) => <Item key={item.at} ad={ad} item={item} t={t} media={media} />)}
        </div>
      )}
    </>
  );
}

/** Props of {@link ChatPanel}. */
interface ChatPanelProps {
  /** The ad. */
  ad: AdConfig;
  /** The time. */
  t: number;
  /** Where the panel is. */
  panel: Panel;
  /** The camera's offset. */
  shake: { x: number; y: number };
  /** The ad's media. */
  media: Media;
}

/** Renders the panel: the note, the conversation, and the composer. */
export function ChatPanel({ ad, t, panel, shake, media }: ChatPanelProps) {
  const composer = composerAt(ad, t);
  const style = {
    height: panel.height,
    transform: `translate(${String(shake.x * 0.6)}px, ${String(shake.y * 0.6)}px)`,
    visibility: panel.gone ? ('hidden' as const) : ('visible' as const),
    // Going dark, its light goes first and the black panel it leaves fades from the black film last.
    ...(panel.light < 1 ? { filter: `brightness(${String(panel.light ** 2)})`, opacity: clamp(panel.light * 3) } : {}),
  };
  // A fresh entry takes the panel to itself, so nothing above it is ever cut in half; what it replaces fades
  // out over it as it rises in.
  const taken = ad.chat.filter((item) => item.fresh === true && t >= item.at);
  const fresh = taken.at(-1);
  const crossed = fresh === undefined ? 1 : progress(t, fresh.at, ENTER);
  // The old one is gone by a little past half way, so two texts are never read through each other for long.
  const incoming = crossed < 1 ? { opacity: clamp((crossed - 0.1) / 0.6), transform: `translateY(${String((1 - easeOut(crossed)) * 16)}px)` } : undefined;
  const shown = ad.chat.filter((item) => t >= item.at && (fresh === undefined || item.at >= fresh.at));
  const before = taken.at(-2);
  const replaced = crossed < 1 && fresh !== undefined ? ad.chat.filter((item) => item.at < fresh.at && (before === undefined || item.at >= before.at)) : [];
  return (
    <section className="ad-panel" style={style}>
      <p className={ad.notes === undefined ? 'ad-note' : 'ad-note ad-note-strong'}>{[ad.note, ...(ad.notes ?? []).filter((note) => t >= note.from && t < note.until).map((note) => note.text)].join(' · ')}</p>
      {replaced.length === 0 ? null : (
        <div className="ad-outgoing" style={{ opacity: clamp(1 - crossed / 0.55) }}>
          <Stack ad={ad} items={replaced} t={t} panel={panel} media={media} />
        </div>
      )}
      <Stack ad={ad} items={shown} t={t} panel={panel} media={media} style={incoming} />
      <div className="ad-composer" style={{ gridTemplateRows: `${String(panel.composer)}fr`, opacity: panel.composer }}>
        <div className="ad-composer-clip">
          <div className="composer" data-focused={composer.typing ? true : undefined}>
            <div className="ad-field" data-empty={composer.text === '' ? true : undefined}>
              {composer.text === '' ? ad.placeholder : composer.text}
              {composer.typing ? <span className="ad-caret" style={{ opacity: Math.floor(t * 2.4) % 2 === 0 ? 1 : 0.15 }} /> : null}
            </div>
            <div className="flex items-center gap-2 px-2.5 pb-2.5">
              <button type="button" className="icon-btn" aria-label="Attach files">
                <Plus className="size-4" aria-hidden="true" />
              </button>
              <div className="ml-auto">
                <button type="button" className="send-btn" aria-label="Send" data-ad-send disabled={composer.text === ''}>
                  <ArrowUp className="size-4" aria-hidden="true" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
