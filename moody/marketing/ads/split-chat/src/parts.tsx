/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The panel's parts of a channel's conversation, each the studio's own component where it has one:
 * the lanes and the theory of `studio/growth`, the approval card as an ads tool's call shows it,
 * and the networks' marks. The goal, the posted count, and the sale are lines of the studio's card
 * styles. A part's progress and its answer are given by the time, so nothing animates by itself.
 * @module
 */
import type { CSSProperties } from 'react';
import { Check } from 'lucide-react';
import { ApprovalCard } from '../../../../web/src/studio/ApprovalCard.tsx';
import { LanesBar } from '../../../../web/src/studio/growth/LanesBar.tsx';
import { TheoryRow } from '../../../../web/src/studio/growth/TheoryRow.tsx';
import { SocialMark } from '../../../../web/src/studio/SocialMarks.tsx';
import { progress, reach } from './math.ts';
import type { ItemOf } from './state.ts';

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
}

/** Renders one part of the conversation at a time. */
export function PartView({ item, t }: PartViewProps) {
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
