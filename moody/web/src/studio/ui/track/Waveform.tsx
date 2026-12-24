/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A track's waveforms: the mix's, which is the seek bar and carries the markers, and a part's.
 *
 * A waveform is drawn at the width it is shown, twice over: once in the quiet color and once lit,
 * the lit one cut off at the place the track has reached. That place is a custom property of the
 * whole track (`--track-played`), so every waveform follows one number and none is drawn again as
 * the piece plays.
 * @module
 */
import { useMemo } from 'react';
import { useWidth } from '../hooks';
import { clock, drawWave } from '../wave';
import { placeMarkers, stepOf, type Marker } from './mix';

/** Props of {@link Bars}. */
interface BarsProps {
  /** The peaks, or `null` until they are read, when the line is flat. */
  peaks: readonly number[] | null;
  /** How wide the waveform is, in CSS pixels. */
  width: number;
}

/**
 * Renders the bars of a waveform, the played ones lit.
 *
 * @param props The component's props.
 * @returns The drawing, which assistive technology skips.
 */
function Bars({ peaks, width }: BarsProps) {
  const drawing = useMemo(() => drawWave(peaks, width), [peaks, width]);
  return (
    <svg viewBox={`0 0 ${drawing.width} 100`} preserveAspectRatio="none" aria-hidden="true">
      <path className="track-bars" d={drawing.path} />
      <path className="track-bars track-bars-played" d={drawing.path} />
    </svg>
  );
}

/** Props of {@link PartWave}. */
interface PartWaveProps {
  /** The part's peaks, or `null` until it is loaded. */
  peaks: readonly number[] | null;
}

/**
 * Renders one part's small waveform.
 *
 * @param props The component's props.
 * @returns The waveform.
 */
export function PartWave({ peaks }: PartWaveProps) {
  const [frame, width] = useWidth<HTMLDivElement>();
  return (
    <div ref={frame} className="track-part-wave">
      <Bars peaks={peaks} width={width} />
    </div>
  );
}

/** Props of {@link SeekWave}. */
interface SeekWaveProps {
  /** The piece's title, which names the seek bar. */
  title: string;
  /** The mix's peaks, or `null` until they are read. */
  peaks: readonly number[] | null;
  /** The named moments. */
  markers: readonly Marker[];
  /** Where the track is, in seconds. */
  time: number;
  /** How long it is, in seconds; 0 until it is known. */
  length: number;
  /** Moves the track to a place, in seconds. */
  onSeek: (to: number) => void;
}

/**
 * Renders the mix's waveform with the seek bar over it and the markers under it.
 *
 * The seek bar is a native range input. Its own step is too fine to move by with a key, so the
 * arrow keys move by seconds instead ({@link stepOf}); Home, End, and the page keys do what the
 * browser has them do.
 *
 * @param props The component's props.
 * @returns The waveform.
 */
export function SeekWave({ title, peaks, markers, time, length, onSeek }: SeekWaveProps) {
  const [frame, width] = useWidth<HTMLDivElement>();
  const placed = useMemo(() => placeMarkers(markers, length, width), [markers, length, width]);
  const rows = placed.reduce((most, marker) => Math.max(most, marker.row + 1), 0);
  return (
    <div ref={frame} className="track-wave" style={{ '--track-rows': rows }}>
      <div className="track-wave-frame">
        <Bars peaks={peaks} width={width} />
        <span className="track-head-line" aria-hidden="true" />
        <input
          type="range"
          className="ui-seek"
          min={0}
          max={length > 0 ? length : 1}
          step={0.05}
          value={time}
          disabled={length <= 0}
          aria-label={`Position in ${title}`}
          aria-valuetext={`${clock(time)} of ${clock(length)}`}
          onChange={(event) => {
            onSeek(event.target.valueAsNumber);
          }}
          onKeyDown={(event) => {
            const way = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[event.key];
            if (way !== undefined) {
              event.preventDefault();
              onSeek(Math.min(length, Math.max(0, time + way * stepOf(length))));
            }
          }}
        />
      </div>
      {placed.map((marker) => (
        <span
          key={`line-${marker.at}`}
          className="track-mark-line"
          style={{ left: `${marker.share * 100}%`, '--track-row': marker.row }}
          aria-hidden="true"
        />
      ))}
      {placed.map((marker) => (
        <button
          key={marker.at}
          type="button"
          className="track-mark"
          style={{ left: marker.left, width: marker.width, '--track-row': marker.row }}
          title={clock(marker.at)}
          aria-label={`${marker.name}, go to ${clock(marker.at)}`}
          onClick={() => {
            onSeek(marker.at);
          }}
        >
          {marker.name}
        </button>
      ))}
    </div>
  );
}
