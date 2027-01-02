/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Screen of a project that has made nothing yet: that the agent is at work on the first of it,
 * or where that will show, with the two things there are to do on the Screen until then.
 *
 * It has the size and the ground of the work that takes its place, and while the project's log is
 * still being read it is that dark box alone, since what is there is not known yet. Where the
 * conversation holds a sketch (`Sketch.tsx`), the box shows it large in place of the loader, with
 * what the agent is doing under it, or the two things to do once no turn runs.
 * @module
 */
import { MonitorPlay } from 'lucide-react';
import { PixelLoader } from '../components/PixelLoader';
import type { Sketch } from '../lib/sketch';
import { SketchFigure } from './Sketch';

/** Props of {@link WorkWaiting}. */
interface WorkWaitingProps {
  /** Whether the project's log is still being read, so it may yet have work to show. */
  loading: boolean;
  /** What the agent is doing now, in a few words, or `null` while no turn runs. */
  activity: string | null;
  /** Puts the project's starter game on the Screen, or `null` for a project that has none. */
  onPlay: (() => void) | null;
  /** Goes to where an engine is started. */
  onStartEngine: () => void;
  /** The newest sketch of the conversation and when it was first written, or `null` for none. */
  sketch: { sketch: Sketch; at: string } | null;
}

/**
 * Renders the Screen before there is work to show.
 *
 * @param props The component's props.
 * @returns The placeholder.
 */
export function WorkWaiting({ loading, activity, onPlay, onStartEngine, sketch }: WorkWaitingProps) {
  const actions = (
    <div className="flex flex-wrap justify-center gap-2">
      {onPlay === null ? null : (
        <button type="button" className="btn btn-ghost btn-sm h-8 px-3 text-xs" onClick={onPlay}>
          Play the starter game
        </button>
      )}
      <button type="button" className="btn btn-ghost btn-sm h-8 px-3 text-xs" onClick={onStartEngine}>
        Start an engine
      </button>
    </div>
  );
  const plain = (
    <div className="absolute inset-0 grid place-items-center p-4 text-center">
      {activity === null ? (
        <div>
          <MonitorPlay className="mx-auto size-6 text-faint" aria-hidden="true" />
          <p className="mt-2 text-sm font-medium">Your work shows here as it is made</p>
          <div className="mt-3">{actions}</div>
        </div>
      ) : (
        <div className="min-w-0 max-w-full">
          <PixelLoader className="mx-auto bg-transparent" style="square-bloom" />
          <p className="mt-3 text-sm font-medium">Being made</p>
          <p className="mt-1 text-xs text-lavender">{activity}</p>
        </div>
      )}
    </div>
  );
  return (
    <div className="stream-box" aria-busy={loading}>
      {loading ? null : sketch === null ? (
        plain
      ) : (
        <SketchFigure key={sketch.sketch.id} sketch={sketch.sketch} at={sketch.at} place="screen" instead={plain}>
          {(frame) => (
            <div className="sketch-screen">
              {frame}
              {activity === null ? actions : <p className="truncate text-xs text-lavender">{activity}</p>}
            </div>
          )}
        </SketchFigure>
      )}
    </div>
  );
}
