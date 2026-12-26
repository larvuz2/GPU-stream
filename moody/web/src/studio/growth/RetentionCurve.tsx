/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A post's retention curve: the share still watching by second, the share at 3 seconds marked, and the
 * second where the most of those still watching left drawn in the error color with its label.
 *
 * It is pure of its props. It is drawn at the pixel size given, so its words never scale, and
 * `progress` draws the line that far across, with the marks appearing as the line passes them.
 * @module
 */
import type { CurvePoint, Drop } from '../../lib/growth';
import { curveShape, dropText, partText, secondText } from './figures';
import './growth.css';

/** Props of {@link RetentionCurve}. */
export interface RetentionCurveProps {
  /** The share still watching by second, in order. */
  curve: readonly CurvePoint[];
  /** The video's length in seconds, or `null` to end at the curve's last point. */
  seconds?: number | null;
  /** The share still watching at 3 seconds, or `null`. */
  opening?: number | null;
  /** Where the most left, or `null`. */
  drop?: Drop | null;
  /** The drawing's width in pixels. */
  width: number;
  /** Its height in pixels. */
  height: number;
  /** How far across the line is drawn, 0 to 1; 1 where omitted. */
  progress?: number;
}

/** The shares the grid marks. */
const GRID = [0, 0.5, 1] as const;

/**
 * Renders the curve.
 *
 * @param props The component's props.
 * @returns The drawing.
 */
export function RetentionCurve({ curve, seconds, opening = null, drop = null, width, height, progress = 1 }: RetentionCurveProps) {
  const shape = curveShape(curve, { width, height, length: seconds }, progress);
  const { x, y, left, right, top, bottom, points } = shape;
  const line = points.map(([second, share], index) => `${index === 0 ? 'M' : 'L'}${x(second)} ${y(share)}`).join(' ');
  const last = points.at(-1);
  const first = points[0];
  const reached = last?.[0] ?? 0;
  const area = first === undefined || last === undefined ? '' : `${line} L${x(last[0])} ${bottom} L${x(first[0])} ${bottom} Z`;
  const dropped = drop !== null && reached >= drop.second ? drop : null;
  const before = dropped === null ? undefined : curve.find(([second]) => second === dropped.second - 1);
  const after = dropped === null ? undefined : curve.find(([second]) => second === dropped.second);
  const step = Math.max(1, Math.ceil((shape.seconds - shape.start) / Math.max(2, Math.floor((right - left) / 56))));
  const firstTick = Math.ceil(shape.start / step) * step;
  const ticks = Array.from({ length: Math.floor((shape.seconds - firstTick) / step) + 1 }, (_, index) => firstTick + index * step);
  const said = [
    'Share still watching by second.',
    opening === null ? null : `${partText(opening)} at 3 seconds.`,
    drop === null ? null : `${dropText(drop)}.`,
    last === undefined ? null : `${partText(last[1])} at ${secondText(Math.round(last[0]))}.`,
  ].filter((part) => part !== null);
  const flip = dropped !== null && x(dropped.second) > (left + right) / 2;
  return (
    <svg className="curve" width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label={said.join(' ')}>
      {GRID.map((share) => (
        <g key={share}>
          <line className="curve-grid" x1={left} x2={right} y1={y(share)} y2={y(share)} />
          <text className="curve-axis" x={left - 7} y={y(share) + 3.5} textAnchor="end">
            {partText(share)}
          </text>
        </g>
      ))}
      {ticks.map((second) => (
        <text key={second} className="curve-axis" x={x(second)} y={height - 6} textAnchor="middle">
          {secondText(second)}
        </text>
      ))}
      <path className="curve-area" d={area} />
      <path className="curve-line" d={line} />
      {opening === null || reached < 3 || shape.seconds < 3 ? null : (
        <g>
          <circle className="curve-dot" cx={x(3)} cy={y(opening)} r="3.5" />
          {drop?.second === 3 ? null : (
            <text className="curve-note" x={x(3) + 7} y={y(opening) - 8}>
              {partText(opening)} at 3 s
            </text>
          )}
        </g>
      )}
      {dropped === null ? null : (
        <g>
          <line className="curve-mark" x1={x(dropped.second)} x2={x(dropped.second)} y1={top - 6} y2={bottom} />
          {before === undefined || after === undefined ? null : (
            <>
              <path className="curve-fall" d={`M${x(before[0])} ${y(before[1])} L${x(after[0])} ${y(after[1])}`} />
              <circle className="curve-fall-dot" cx={x(after[0])} cy={y(after[1])} r="4" />
            </>
          )}
          <text className="curve-drop" x={x(dropped.second) + (flip ? -7 : 7)} y={top + 2} textAnchor={flip ? 'end' : 'start'}>
            {partText(dropped.lost)} leave at {secondText(dropped.second)}
          </text>
        </g>
      )}
    </svg>
  );
}
