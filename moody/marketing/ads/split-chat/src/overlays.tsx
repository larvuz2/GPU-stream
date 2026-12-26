/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What lies over the film and the panel: the hook line, the labels, the captions, the cursor, and
 * the end card.
 * @module
 */
import logo from '../../../../web/public/logos/moody-white.svg?url';
import { FRAME, type AdConfig, type Label, type Word } from '../config.ts';
import { groupsOf } from './captions.ts';
import type { Hand } from './cursor.ts';
import { clamp, noise, progress, reach, spring } from './math.ts';
import { panelAt } from './state.ts';

/** Props of the layers that need only the ad and the time. */
interface TimedProps {
  /** The ad. */
  ad: AdConfig;
  /** The time. */
  t: number;
}

/** Renders the hook line, which drops in on the first frames and leaves by fading. */
export function Hook({ ad, t }: TimedProps) {
  if (t >= ad.hook.until) {
    return null;
  }
  // The first frame is the thumbnail, so the line is already there in it.
  const enter = 0.82 + 0.18 * spring(t + 0.04, 18, 0.55);
  return (
    <div className="ad-hook" style={{ opacity: clamp((ad.hook.until - t) / 0.2), transform: `scale(${String(enter)})` }}>
      <p>{ad.hook.text}</p>
    </div>
  );
}

/** A point `p` of the way from one to another. */
function between(a: readonly [number, number], b: readonly [number, number], p: number): [number, number] {
  return [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p];
}

/** The lines of a label, drawn as far as `p`. */
function lines(label: Label, p: number) {
  const under = label.y + (label.sub === undefined ? 30 : 48);
  const parts = [];
  if (label.leader !== undefined) {
    const [x, y] = between([label.x, under], label.leader, p);
    parts.push(<line key="leader" x1={label.x} y1={under} x2={x} y2={y} />);
    parts.push(<circle key="dot" cx={label.leader[0]} cy={label.leader[1]} r={3 * clamp((p - 0.85) / 0.15)} />);
  }
  if (label.span !== undefined) {
    const [from, to] = label.span;
    const middle = between(from, to, 0.5);
    const a = between(middle, from, p);
    const b = between(middle, to, p);
    const length = Math.hypot(to[0] - from[0], to[1] - from[1]) || 1;
    const [dx, dy] = [(-(to[1] - from[1]) / length) * 7, ((to[0] - from[0]) / length) * 7];
    parts.push(<line key="span" x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} />);
    for (const [index, [x, y]] of [a, b].entries()) {
      parts.push(<line key={index} x1={x - dx} y1={y - dy} x2={x + dx} y2={y + dy} />);
    }
  }
  return parts;
}

/** Renders the labels of the time, each fading in as its lines draw on. */
export function Labels({ ad, t }: TimedProps) {
  return (ad.labels ?? [])
    .filter((label) => t >= label.from && t < label.until)
    .map((label) => {
      const p = reach(progress(t, label.from, 0.5));
      const shown = clamp((t - label.from) / 0.22) * clamp((label.until - t) / 0.22);
      return (
        <div key={label.text} className="ad-label" data-quiet={label.quiet === true ? true : undefined} data-title={label.title === true ? true : undefined} style={{ opacity: shown }}>
          <svg className="ad-layer" viewBox={`0 0 ${String(FRAME.width)} ${String(FRAME.height)}`} aria-hidden="true">
            {lines(label, p)}
          </svg>
          <div style={{ left: label.x, top: label.y + (1 - p) * 7 }}>
            <p>{label.text}</p>
            {label.sub === undefined ? null : <p className="ad-label-sub">{label.sub}</p>}
          </div>
        </div>
      );
    });
}

/** Props of {@link Captions}. */
interface CaptionsProps extends TimedProps {
  /** The spoken words. */
  words: readonly Word[];
}

/** Renders the captions above the panel, or lower once it is gone. */
export function Captions({ ad, t, words }: CaptionsProps) {
  // The end card's own text carries what is said over it, and a blackout takes the last word with it.
  if (t >= ad.end.at || (ad.blackout !== undefined && t >= ad.blackout[0] && t < ad.blackout[1])) {
    return null;
  }
  const group = groupsOf(words).find((one) => t >= one.from && t < one.to);
  if (group === undefined) {
    return null;
  }
  const panel = panelAt(ad, t);
  const shout = ad.shouts.some(([from, to]) => group.from >= from && group.from < to);
  // As the panel leaves, the captions glide from its edge to their place on the open film.
  const free = ad.exit === null ? 0 : progress(t, ad.exit.at, ad.exit.duration);
  const low = FRAME.height * 0.66;
  // A swallow sweeps up through the middle of the frame, so the captions drop clear under it at once.
  const swallowing = ad.exit?.kind === 'swallow' && t >= ad.exit.at && t < ad.exit.at + ad.exit.duration;
  const center = swallowing ? FRAME.height * 0.765 : (panel.top - 36) * (1 - free) + low * free;
  const pop = 0.7 + 0.3 * spring(t - group.from + 0.02, 24, 0.55);
  const jolt = shout ? clamp(1 - (t - group.from) / 0.7) * 5 + 1.5 : 0;
  const x = (noise(t * 40, 2) - 0.5) * 2 * jolt;
  const y = (noise(t * 37, 7) - 0.5) * 2 * jolt;
  return (
    <div className="ad-captions" style={{ top: center }}>
      <p data-shout={shout ? true : undefined} style={{ transform: `translate(${String(x)}px, ${String(y)}px) scale(${String(pop)})` }}>
        {group.words.map((word, index) => {
          const said = t >= word.start && t < (group.words[index + 1]?.start ?? group.to);
          return (
            <span key={index} data-said={said ? true : undefined}>
              {word.text}{' '}
            </span>
          );
        })}
      </p>
    </div>
  );
}

/** Props of {@link Cursor}. */
interface CursorProps {
  /** The hand. */
  hand: Hand;
}

/** Renders an arrow cursor with its press and ripple. */
export function Cursor({ hand }: CursorProps) {
  const press = hand.pressed === null ? 1 : 1 - 0.16 * clamp(hand.pressed / 0.06);
  return (
    <>
      {hand.ripple === null ? null : (
        <span
          className="ad-ripple"
          style={{
            left: hand.ripple.x,
            top: hand.ripple.y,
            opacity: 1 - hand.ripple.age / 0.45,
            transform: `translate(-50%, -50%) scale(${String(0.25 + (hand.ripple.age / 0.45) * 1.1)})`,
          }}
        />
      )}
      <svg className="ad-cursor" style={{ left: hand.x - 4, top: hand.y - 3, transform: `scale(${String(press)})` }} viewBox="0 0 20 28" width="22" height="31" aria-hidden="true">
        <path d="M2 1.5v21.2l5.1-4.7 3.2 7.6 4-1.7-3.2-7.4h7.1z" fill="#0a0a0a" stroke="#fff" strokeWidth="1.8" strokeLinejoin="round" />
      </svg>
    </>
  );
}

/** Renders the end card's words; its embers are drawn on the layer above its ground. */
export function EndCard({ ad, t }: TimedProps) {
  const rise = (delay: number): { opacity: number; transform: string } => {
    const p = spring(t - ad.end.at - delay, 14, 0.6);
    return { opacity: clamp(p * 1.4), transform: `translateY(${String((1 - p) * 34)}px) scale(${String(0.85 + 0.15 * p)})` };
  };
  const dip = ad.end.pressAt === undefined ? 0 : Math.sin(Math.PI * clamp((t - ad.end.pressAt) / 0.3));
  const pulse = ad.end.pulseAt === undefined ? 0 : Math.sin(Math.PI * clamp((t - ad.end.pulseAt) / 0.4));
  const breathe = 1 + Math.sin(Math.max(0, t - ad.end.addressAt - 0.5) * 4.2) * 0.022 - 0.08 * dip + 0.14 * pulse;
  return (
    <div className={ad.end.over === true ? 'ad-end ad-end-over' : ad.end.film === undefined ? 'ad-end' : 'ad-end ad-end-film'}>
      <img src={logo} alt="Moody" className="ad-logo" style={rise(ad.end.film === undefined && ad.end.over !== true ? 0.12 : 0.03)} />
      {ad.end.above === '' ? null : (
        <p className="ad-above" style={rise(ad.end.addressAt - ad.end.at)}>
          {ad.end.above}
        </p>
      )}
      <div style={rise(ad.end.addressAt - ad.end.at + 0.08)}>
        <p className="ad-address" style={{ transform: `scale(${String(breathe)})` }}>
          {ad.end.address}
        </p>
      </div>
      <p className="ad-below" style={rise(ad.end.belowAt - ad.end.at)}>
        {ad.end.below}
      </p>
    </div>
  );
}
