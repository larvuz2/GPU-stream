/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The panel's parts of a channel's conversation, each the studio's own component where it has one:
 * the lanes and the theory of `studio/growth`, the approval card as an ads tool's call shows it,
 * and the networks' marks. The goal, the posted count, and the sale are lines of the studio's card
 * styles, as is a season's list of episodes, and a post's approval is the approval card with the
 * networks' marks beside its title. A part's progress and its answer are given by the time, so nothing animates by itself.
 * @module
 */
import type { CSSProperties } from 'react';
import { Check, Lock } from 'lucide-react';
import { ApprovalCard } from '../../../../web/src/studio/ApprovalCard.tsx';
import { LanesBar } from '../../../../web/src/studio/growth/LanesBar.tsx';
import { TheoryRow } from '../../../../web/src/studio/growth/TheoryRow.tsx';
import { SocialMark } from '../../../../web/src/studio/SocialMarks.tsx';
import { clamp, easeOut, progress, reach, spring } from './math.ts';
import type { Media } from './media.ts';
import type { ItemOf } from './state.ts';
import type { Part } from '../config.ts';

/** The approval's amount as the custom property the stylesheet draws it from. */
function amountStyle(amount: string): CSSProperties & { '--amount': string } {
  return { '--amount': JSON.stringify(amount) };
}

/** Props of {@link PartView}. */
interface PartViewProps {
  /** The entry. */
  item: ItemOf<'part'>;
  /** The time. */
  t: number;
  /** The ad's media. */
  media: Media;
}

/** Props of {@link Seasons}. */
interface SeasonsProps {
  part: Extract<Part, { type: 'season' }>;
  /** The time. */
  t: number;
  /** The ad's media. */
  media: Media;
}

/**
 * Renders a season's list, its card growing with each row, and the later seasons' cards stacked
 * over it, each leaving the titles of those under it in view.
 */
function Seasons({ part, t, media }: SeasonsProps) {
  const later = part.later.filter((season) => t >= season.at);
  /** How far the card at `index` of the stack is pushed back by those over it. */
  const pushed = (index: number): CSSProperties => {
    const back = part.later.slice(index).reduce((sum, season) => sum + easeOut(progress(t, season.at, 0.25)), 0);
    return { transform: `scale(${String(1 - 0.04 * back)})`, filter: `brightness(${String(1 - 0.22 * back)})` };
  };
  return (
    <div className="ad-seasons">
      <div className="ai-card ad-season rounded-2xl p-3" style={pushed(0)}>
        <p className="ad-season-title">{part.title}</p>
        <ol>
          {part.episodes.map((episode, index) => {
            const p = spring(t - episode.at, 22, 0.55);
            return t < episode.at ? null : (
              <li key={episode.title} data-state={episode.state} style={{ opacity: clamp(p * 2), transform: `scale(${String(1.25 - 0.25 * p)})` }}>
                <img src={media.still(episode.image)} alt="" />
                <span className="ad-season-number">{index + 1}</span>
                <span className="ad-season-name">{episode.title}</span>
                <span className="ad-season-state">
                  {episode.state === 'Ready' ? <Check className="size-3.5" aria-hidden="true" /> : null}
                  {episode.state === 'Locked' ? <Lock className="size-3.5" aria-hidden="true" /> : null}
                  {episode.state}
                </span>
              </li>
            );
          })}
        </ol>
      </div>
      {later.map((season, index) => {
        const p = spring(t - season.at, 20, 0.6);
        return (
          <div key={season.title} className="ai-card ad-season ad-season-later rounded-2xl p-3" style={{ top: 34 * (index + 1), ...pushed(index + 1), translate: `0 ${String((1 - p) * 120)}px`, opacity: clamp(p * 2) }}>
            <p className="ad-season-title">{season.title}</p>
            <div className="ad-season-thumbs">
              {season.images.map((image) => (
                <img key={image} src={media.still(image)} alt="" />
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

/** Renders one part of the conversation at a time. */
export function PartView({ item, t, media }: PartViewProps) {
  const part = item.part;
  switch (part.type) {
    case 'goal':
      return (
        <div data-ad-card={item.id} className="ad-card">
          <section className="ai-card rounded-2xl p-3">
            <p className="ai-label">{part.title}</p>
            <p className="mt-1 text-base font-semibold text-fg">{part.goal}</p>
            <ul className="mt-2 flex flex-wrap gap-1">
              {part.lanes.map((lane) => (
                <li key={lane} className="rounded-full border border-white/20 px-2.5 py-0.5 text-xs text-soft">
                  {lane}
                </li>
              ))}
            </ul>
            <div className="ui-lockbar mt-2.5">
              {t < part.press + 0.1 ? (
                <button type="button" className="btn btn-primary btn-sm">
                  {part.button}
                </button>
              ) : (
                <span className="flex items-center gap-1.5 text-sm text-ok">
                  <Check className="size-4" aria-hidden="true" /> Running
                </span>
              )}
            </div>
          </section>
        </div>
      );
    case 'posted':
      return (
        <div className="ai-card ad-posted flex items-center gap-3 rounded-2xl p-3">
          <p className="text-base font-semibold text-fg tabular-nums">{Math.round(part.count * progress(t, item.at, 0.7))} posted</p>
          <ul className="ml-auto flex items-center gap-3">
            {part.networks.map(([id, name]) => (
              <li key={id} className="flex items-center gap-1 text-xs text-muted">
                <SocialMark network={id} name={name} className="size-3.5" />
                {name}
              </li>
            ))}
          </ul>
        </div>
      );
    case 'theory':
      return (
        <div className="ai-card ad-theory rounded-2xl p-3">
          <TheoryRow
            theory={{ id: item.id, claim: part.claim, because: '', post_ids: [], second: null, test: part.test, status: t >= part.held ? 'held' : 'testing', with: 4, without: 16, ratio: 2.1, made_at: '', closed_at: null, note: '' }}
            progress={t >= part.held ? 0.75 + 0.25 * progress(t, part.held, 0.3) : 0.7 * progress(t, item.at, part.held - item.at)}
          />
        </div>
      );
    case 'lanes':
      return (
        <div
          className="ai-card ad-lanes rounded-2xl p-3"
          style={{ transform: `scale(${String(1 + 0.05 * Math.sin(Math.PI * progress(t, part.moves[1] + 0.2, 0.35)))})` }}
        >
          <LanesBar
            lanes={part.lanes.map((lane) => ({ name: lane.name, note: '', posts: lane.posts, judged: lane.posts, ratio: lane.ratio, share: lane.to, share_before: lane.from, enough: true }))}
            // Half the way on the first "more", the rest on the second, the figures counting up with the bar.
            progress={0.5 * reach(progress(t, part.moves[0], 0.35)) + 0.5 * reach(progress(t, part.moves[1], 0.3))}
          />
        </div>
      );
    case 'approval':
      return (
        // The amount stands between the card's title and its line, drawn by the stylesheet from this value.
        <div data-ad-card={item.id} className="ad-card ad-ads" style={amountStyle(part.amount)}>
          <ApprovalCard title={part.title} detail={part.detail} tool={part.tool} lasting={false} outcome={t >= part.allow + 0.35 ? 'once' : null} live onDecide={() => Promise.resolve()} />
        </div>
      );
    case 'season':
      return <Seasons part={part} t={t} media={media} />;
    case 'clear':
      return null;
    case 'post':
      return (
        <div data-ad-card={item.id} className="ad-card ad-post">
          <ApprovalCard title={part.title} detail={part.detail} tool={part.tool} lasting={false} outcome={t >= part.allow + 0.35 ? 'once' : null} live onDecide={() => Promise.resolve()} />
          <ul className="ad-post-marks">
            {part.networks.map(([id, name], index) => (
              // Each mark lights in turn once the post is allowed.
              <li key={id} data-lit={t >= part.allow + 0.2 + index * 0.18 ? true : undefined}>
                <SocialMark network={id} name={name} className="size-5" />
              </li>
            ))}
          </ul>
        </div>
      );
    case 'sale':
      return (
        <div className="ai-card ad-sale flex items-center gap-3 rounded-2xl p-4">
          <span className="ad-sale-dot" />
          <p className="text-3xl font-bold text-fg">{part.text}</p>
          <p className="ml-auto text-sm text-muted">{part.from}</p>
        </div>
      );
  }
}
