/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A track's parts, a row each: its name, its waveform, and what the person can do with it.
 *
 * The rows are there from the moment the parts are opened, and can be set before the parts have
 * loaded: what was set is how they start.
 * @module
 */
import { RotateCcw } from 'lucide-react';
import { gainsOf } from './mix';
import type { Stem } from './parts';
import type { TrackPlayer, TrackState } from './player';
import { PartWave } from './Waveform';

/** Props of {@link PartRows}. */
interface PartRowsProps {
  /** The element's id, which the button that opens the parts names. */
  id: string;
  /** The parts. */
  stems: readonly Stem[];
  /** What plays them. */
  player: TrackPlayer;
  /** Where the player stands. */
  state: TrackState;
  /** Loads the parts again after one could not be opened. */
  onRetry: () => void;
}

/**
 * Renders the parts and, while they load or where one could not be opened, a line that says so.
 *
 * @param props The component's props.
 * @returns The rows.
 */
export function PartRows({ id, stems, player, state, onRetry }: PartRowsProps) {
  const { parts, levels } = state;
  const gains = gainsOf(levels);
  return (
    <div id={id} className="track-parts" role="group" aria-label="Parts">
      <div className="track-parts-line">
        <p className="ui-text-muted" role="status">
          {parts.phase === 'loading'
            ? `Loading the parts, ${parts.done} of ${stems.length}. The mix plays until they are here.`
            : parts.phase === 'failed'
              ? `${parts.part} could not be opened, so the parts cannot play. The mix still does.`
              : 'Changes here are for listening. The files stay as they are.'}
        </p>
        {parts.phase === 'failed' ? (
          <button type="button" className="btn btn-ghost btn-sm" onClick={onRetry}>
            Try again
          </button>
        ) : player.changed() ? (
          <button
            type="button"
            className="track-reset"
            onClick={() => {
              player.reset();
            }}
          >
            <RotateCcw className="size-3.5" aria-hidden="true" />
            Reset
          </button>
        ) : null}
      </div>
      <ul className="track-part-list" data-loading={parts.phase === 'loading' ? 'true' : undefined}>
        {stems.map(({ name }, part) => {
          const level = levels[part];
          if (level === undefined) {
            return null;
          }
          const failed = parts.phase === 'failed';
          return (
            <li
              key={name}
              className="track-part"
              data-silent={failed || gains[part] === 0 ? 'true' : undefined}
            >
              <span className="track-part-name">{name}</span>
              <PartWave peaks={parts.phase === 'ready' ? (parts.peaks[part] ?? null) : null} />
              <button
                type="button"
                className="track-switch"
                aria-pressed={level.muted}
                aria-label={`Mute ${name}`}
                disabled={failed}
                onClick={() => {
                  player.setLevel(part, { muted: !level.muted });
                }}
              >
                Mute
              </button>
              <button
                type="button"
                className="track-switch"
                aria-pressed={level.solo}
                aria-label={`Solo ${name}`}
                disabled={failed}
                onClick={() => {
                  player.setLevel(part, { solo: !level.solo });
                }}
              >
                Solo
              </button>
              <input
                type="range"
                className="ui-range track-volume"
                min={0}
                max={100}
                value={level.volume}
                disabled={failed}
                aria-label={`${name} volume`}
                aria-valuetext={`${level.volume} percent`}
                style={{ '--ui-to': `${level.volume}%` }}
                onChange={(event) => {
                  player.setLevel(part, { volume: event.target.valueAsNumber });
                }}
              />
            </li>
          );
        })}
      </ul>
    </div>
  );
}
