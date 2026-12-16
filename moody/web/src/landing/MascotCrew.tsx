/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/** The group portrait on the landing page. All the Moodys share one clock. */
import { useEffect, useRef, useState } from 'react';
import { Hand, Pause, Play } from 'lucide-react';
import { mountCrew } from './crew';
import './crew.css';

export function MascotCrew() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const crew = useRef<ReturnType<typeof mountCrew>>(null);
  const [paused, setPaused] = useState(false);

  useEffect(() => {
    const element = canvas.current;
    if (!element) return;
    const portrait = mountCrew(element);
    crew.current = portrait;
    return () => {
      portrait?.destroy();
      crew.current = null;
    };
  }, []);

  return (
    <section className="moody-crew" id="moodys" aria-labelledby="moodys-title">
      <div className="crew-intro">
        <h2 className="display" id="moodys-title">Meet the Moodys</h2>
        <p>Your creative crew, waiting for your cue.</p>
        <button
          className="crew-wave"
          type="button"
          onClick={() => {
            setPaused(false);
            crew.current?.wave();
          }}
        >
          <Hand size={18} aria-hidden="true" />
          <span className="crew-wave-label">Start a wave</span>
          <span className="crew-pose-label">Strike a pose</span>
        </button>
      </div>
      <canvas
        ref={canvas}
        role="img"
        aria-label="A crowd of colorful pixel mascots with Moody’s expressive eyes, jumping and waving under the stars."
      />
      <button
        className="crew-pause"
        type="button"
        aria-label={paused ? 'Play mascot animation' : 'Pause mascot animation'}
        onClick={() => {
          crew.current?.pause(!paused);
          setPaused(!paused);
        }}
      >
        {paused ? <Play size={15} aria-hidden="true" /> : <Pause size={15} aria-hidden="true" />}
      </button>
    </section>
  );
}
