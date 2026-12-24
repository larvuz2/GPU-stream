/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One card of a showcase: a picture or a clip in a rounded frame, its name over a dark foot, and
 * its length at the top.
 *
 * The picture is always in place, over the colors its frame is painted with where it has some, and
 * the clip plays over it while the stage says so (`stage.ts`): by itself while it is in view, first
 * of all while a mouse rests on the card or the keyboard is on it. Where clips do not start by
 * themselves, and on a screen with no mouse for one that is not playing, the card has a button that
 * plays it, as it has one that opens a file of the person's own larger.
 *
 * What pressing the card does is its showcase's: it picks the card, or else opens its file in the
 * viewer; a card with neither is not a button. A picked card wears a frame of lime and a check in
 * place of its length. A card of a palette shows its colors as a slim strip under its words.
 * @module
 */
import { useRef, useState } from 'react';
import { Check, Pause, Play } from 'lucide-react';
import { SilentClip } from '../../../components/SilentClip';
import { cx } from '../../../lib/cx';
import { clipLength } from '../../../lib/format';
import { isString } from '../../../lib/narrow';
import { VideoStill } from '../../VideoPlayer';
import { ExpandButton, Viewable } from '../../viewer/Viewable';
import { answerOf, type Piece } from './pieces';
import { RATIOS, type Shape } from './rows';
import { useStage } from './stage';

/** How a showcase's cards answer it. */
export interface Choice {
  /**
   * What was picked, as its card answers it (`answerOf`), or `null`; every card that answers so shows
   * as picked. A showcase whose tabs each hold a pick of their own gives all of them.
   */
  picked: string | ReadonlySet<string> | null;
  /** Whether the choice can no longer change, or cannot be made now. */
  disabled: boolean;
  /** Picks a card. */
  onPick: (piece: Piece) => void;
}

/** Props of {@link ShowcaseCard}. */
interface ShowcaseCardProps {
  /** What it shows. */
  piece: Piece;
  /** The shape its row frames it in, and how wide the row makes it, in pixels. */
  shape: Shape;
  width: number;
  /** Its place among the cards that arrive with it, which staggers their entrance. */
  order: number;
  /** Whether it is in view as a whole, so it may play and be reached. */
  live: boolean;
  /** How it answers the showcase, or `null` where the showcase only shows. */
  choice: Choice | null;
}

/** The most cards an entrance is staggered over, so a long page does not keep its last ones waiting. */
const STAGGERED = 9;

/**
 * Which of a picture's two copies a card loads, said as the browser chooses it by the screen's density.
 *
 * The picture covers its card, so one of another shape is drawn wider than the card is, and that width counts.
 *
 * @param piece The card's piece.
 * @param shape The shape it is framed in.
 * @param width The card's width in pixels.
 * @returns The picture's `srcSet` and `sizes`, or nothing for a picture with one copy.
 */
function copies({ poster, small }: Piece, shape: Shape, width: number): { srcSet?: string; sizes?: string } {
  if (poster === null || small === undefined) {
    return {};
  }
  const drawn = Math.ceil(Math.max(width, (width / RATIOS[shape]) * small.aspect));
  return {
    srcSet: `${small.src} ${String(small.width)}w, ${poster} ${String(small.whole)}w`,
    sizes: `${String(drawn)}px`,
  };
}

/**
 * Renders one card.
 *
 * @param props The component's props.
 * @returns The card, as an entry of its row.
 */
export function ShowcaseCard({ piece, shape, width, order, live, choice }: ShowcaseCardProps) {
  const card = useRef<HTMLLIElement>(null);
  const [missing, setMissing] = useState<string | null>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const clip = piece.clip === failed ? null : piece.clip;
  const { plays, auto, hold, refuse } = useStage(card, live && clip !== null);
  const chosen = choice?.picked ?? null;
  const picked = isString(chosen) ? chosen === answerOf(piece) : chosen?.has(answerOf(piece)) === true;

  const face = (
    <span className="sc-frame" style={{ '--sc-a': piece.tint?.[0], '--sc-b': piece.tint?.[1] }}>
      {piece.poster !== null && piece.poster !== missing ? (
        <img
          {...copies(piece, shape, width)}
          src={piece.poster}
          alt=""
          loading="lazy"
          decoding="async"
          draggable={false}
          onError={() => {
            setMissing(piece.poster);
          }}
        />
      ) : null}
      {piece.poster === null && piece.clip !== null ? <VideoStill src={piece.clip} /> : null}
      {plays && clip !== null ? (
        <SilentClip
          key={clip}
          src={clip}
          poster={piece.poster ?? undefined}
          drawnClassName="sc-drawn"
          onRefused={refuse}
          onFailed={() => {
            setFailed(clip);
          }}
        />
      ) : null}
      <span className="sc-words">
        <span className="sc-name">
          {piece.name}
          {piece.hint === undefined ? null : <span className="sr-only">, {piece.hint}</span>}
        </span>
        {piece.line === null ? null : (
          <span className="sc-line" data-sentence={piece.sentence === true ? '' : undefined}>
            {piece.line}
          </span>
        )}
        {piece.swatches === undefined ? null : (
          <span className="sc-swatches" aria-hidden="true">
            {piece.swatches.map((swatch) => (
              <span key={swatch.hex} style={{ flexGrow: swatch.share, background: swatch.hex }} />
            ))}
          </span>
        )}
      </span>
      {picked ? (
        <span className="sc-mark">
          <Check className="size-3.5" strokeWidth={3} aria-hidden="true" />
        </span>
      ) : piece.seconds === null ? null : (
        <span className="sc-length">{clipLength(piece.seconds)}</span>
      )}
    </span>
  );

  return (
    <li
      ref={card}
      className="sc-card group"
      data-picked={picked ? '' : undefined}
      style={{ '--sc-order': Math.min(order, STAGGERED) }}
      onPointerEnter={(event) => {
        if (auto && event.pointerType === 'mouse') {
          hold(true);
        }
      }}
      onPointerLeave={(event) => {
        if (auto && event.pointerType === 'mouse') {
          hold(false);
        }
      }}
      onFocus={(event) => {
        if (auto && event.target.matches('.sc-open:focus-visible')) {
          hold(true);
        }
      }}
      onBlur={(event) => {
        if (auto && event.target.matches('.sc-open')) {
          hold(false);
        }
      }}
    >
      {choice !== null ? (
        <button
          type="button"
          className="sc-open"
          aria-pressed={picked}
          disabled={choice.disabled}
          onClick={() => {
            choice.onPick(piece);
          }}
        >
          {face}
        </button>
      ) : piece.opens !== undefined ? (
        <Viewable items={piece.opens.items} index={piece.opens.index} label={`Open ${piece.name} larger`} className="sc-open">
          {face}
        </Viewable>
      ) : (
        face
      )}
      {choice !== null && piece.opens !== undefined ? (
        <ExpandButton items={piece.opens.items} index={piece.opens.index} className="top-1.5 left-1.5" />
      ) : null}
      {clip === null || !live || (auto && plays) ? null : (
        <button
          type="button"
          className={cx('sc-play', auto && 'sc-play-touch')}
          aria-pressed={plays}
          aria-label={`${plays ? 'Stop' : 'Play'} the clip of ${piece.name}`}
          onClick={() => {
            hold(!plays, true);
          }}
        >
          {plays ? (
            <Pause className="size-3.5 fill-current" aria-hidden="true" />
          ) : (
            <Play className="size-3.5 translate-x-px fill-current" aria-hidden="true" />
          )}
        </button>
      )}
    </li>
  );
}
