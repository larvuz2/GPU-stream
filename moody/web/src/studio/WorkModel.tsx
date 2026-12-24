/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A 3D model on the Screen: a card's stage (`ui/components/ModelStage.tsx`), turning slowly until
 * the person takes hold of it, and still for a person who asked for less motion.
 *
 * It turns for as long as the project is open, beside the conversation, so it may not cost the page
 * its own frames: where the browser draws 3D without a graphics card, a turning model slows
 * everything on the page, and there it holds still after its first few frames ({@link useKeepsUp}).
 *
 * The stage and the 3D library it needs are a chunk of their own, fetched the first time a model is
 * shown. The box is dark until then.
 * @module
 */
import { lazy, Suspense, useEffect, useState } from 'react';
import type { Media } from '../lib/api';
import { useLiveSource } from './freshAddress';
import type { ModelView } from './ui/values';
import './ui/ui.css';

const ModelStage = lazy(() => import('./ui/components/ModelStage'));

/** Where a model is first seen from: a little to its side and above it, which shows its depth. */
const HOME: ModelView = { azimuth: 25, elevation: 12, zoom: 1 };

/** How long a frame may take before it counts as slow, in milliseconds. */
const SLOW_MS = 100;

/** How many slow frames in a row say that the browser cannot keep up; one alone may be anything on the page. */
const SLOW_FRAMES = 3;

/**
 * Follows whether the page keeps its pace while something on it moves.
 *
 * @param moving Whether it moves.
 * @returns Whether the page has kept up so far; once it has not, `false` from then on.
 */
function useKeepsUp(moving: boolean): boolean {
  const [keepsUp, setKeepsUp] = useState(true);
  const watching = moving && keepsUp;
  useEffect(() => {
    if (!watching) {
      return;
    }
    let slow = 0;
    let last = performance.now();
    let frame = requestAnimationFrame(function follow(now) {
      slow = now - last > SLOW_MS ? slow + 1 : 0;
      last = now;
      if (slow >= SLOW_FRAMES) {
        setKeepsUp(false);
      } else {
        frame = requestAnimationFrame(follow);
      }
    });
    return () => {
      cancelAnimationFrame(frame);
    };
  }, [watching]);
  return keepsUp;
}

/** Props of {@link WorkModel}. */
interface WorkModelProps {
  /** The model, a binary glTF. */
  media: Media;
  /** What it is called. */
  name: string;
  /** Whether it can be seen; one that cannot be holds still, which draws nothing. */
  live: boolean;
}

/**
 * Renders the model.
 *
 * @param props The component's props.
 * @returns The stage.
 */
export function WorkModel({ media, name, live }: WorkModelProps) {
  const { src } = useLiveSource(media.url);
  const [view, setView] = useState(HOME);
  const keepsUp = useKeepsUp(live);
  return (
    <Suspense fallback={null}>
      {src === undefined ? null : (
        <ModelStage
          url={src}
          name={name}
          view={view}
          home={HOME}
          finish="original"
          color={null}
          spin={live && keepsUp}
          frozen={false}
          onView={setView}
        />
      )}
    </Suspense>
  );
}
