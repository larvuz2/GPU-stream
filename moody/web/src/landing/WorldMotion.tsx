/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A transparent animation layer registered to the panorama underneath it. The poster is also
 * the texture atlas, so the first paint, reduced motion, and the live scene share one request.
 * Only the visible scene advances. The outgoing scene keeps its last frame for the crossfade.
 * @module
 */
import { useEffect, useRef } from 'react';
import { frontier, islands, reef, type Paint } from './worlds';
import type { WORLDS } from './media';

const animations = { frontier, islands, reef };

/** Playback state and the artwork whose coordinate system this canvas uses. */
interface MotionProps {
  world: keyof typeof WORLDS;
  active: boolean;
  paused: boolean;
}

/** Runs at up to 30 frames per second, excluding time spent paused or off screen. */
export function WorldMotion({ world, active, paused }: MotionProps) {
  const ref = useRef<HTMLCanvasElement>(null);
  const elapsed = useRef(0);

  useEffect(() => {
    const canvas = ref.current;
    const image = canvas?.previousElementSibling;
    if (!canvas || !(image instanceof HTMLImageElement)) return;

    if (!active) {
      const release = window.setTimeout(() => {
        canvas.width = 0;
        elapsed.current = 0;
      }, 750);
      return () => { window.clearTimeout(release); };
    }
    if (paused) return;

    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    let paint: Paint | undefined;
    let visible = false;
    let frame = 0;
    let last = 0;

    const draw = (now: number) => {
      if (!paint) return;
      const delta = last === 0 ? 0 : now - last;
      if (last === 0 || delta >= 1000 / 30 - 1) {
        elapsed.current += Math.min(delta, 100) / 1000;
        last = now;
        paint(elapsed.current);
      }
      frame = requestAnimationFrame(draw);
    };

    const sync = () => {
      cancelAnimationFrame(frame);
      last = 0;
      if (document.hidden || !visible || reduced.matches || !image.complete || !image.naturalWidth) return;
      if (!paint) {
        const ctx = canvas.getContext('2d');
        if (!ctx) return;
        const scale = Math.min(1, canvas.clientWidth * window.devicePixelRatio / image.naturalWidth);
        canvas.width = Math.round(image.naturalWidth * scale);
        canvas.height = Math.round(image.naturalHeight * scale);
        ctx.scale(canvas.width / image.naturalWidth, canvas.height / image.naturalHeight);
        paint = animations[world](ctx, image);
      }
      frame = requestAnimationFrame(draw);
    };

    const observer = new IntersectionObserver((entries) => {
      visible = entries.some((entry) => entry.isIntersecting);
      sync();
    });
    observer.observe(canvas);
    image.addEventListener('load', sync);
    reduced.addEventListener('change', sync);
    document.addEventListener('visibilitychange', sync);
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      image.removeEventListener('load', sync);
      reduced.removeEventListener('change', sync);
      document.removeEventListener('visibilitychange', sync);
    };
  }, [world, active, paused]);

  return <canvas ref={ref} className="world-motion" width={0} height={0} />;
}
