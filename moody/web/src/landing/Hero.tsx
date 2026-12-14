/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * One scene can be the starting point for several kinds of work. Its pins load a brief into
 * the same composer as a visitor's own idea, leaving the final wording and submission to them.
 * The first landscape and form are included in the prerendered page.
 * @module
 */
import { lazy, Suspense, useRef, useState, useSyncExternalStore, type PointerEvent } from 'react';
import { Box, Clapperboard, Gamepad2, Image, Music2, Pause, PenTool, Play, type LucideIcon } from 'lucide-react';
import { catalog } from '../lib/catalog';
import { creditCount } from '../lib/format';
import { WorldMotion } from './WorldMotion';
import { WORLDS } from './media';
import { Picture } from './Picture';
import { PromptBox, type PromptHandle } from './PromptBox';

const StudioStage = lazy(() => import('./StudioStage'));

/** The preview is opt-in for a single page load. Hydrate the prerendered landscape first. */
function subscribePreview() {
  return () => undefined;
}

/** A project suggested by one detail in a scene. */
interface Idea {
  label: string;
  icon: LucideIcon;
  discipline: string;
  format: string;
  prompt: string;
}

/** The scene's main project and two other ways to use its subjects. */
interface World {
  name: string;
  key: keyof typeof WORLDS;
  ideas: [Idea, Idea, Idea];
}

const FRONTIER: World = {
  name: 'Sci-fi film',
  key: 'frontier',
  ideas: [
    {
      label: 'Film', icon: Clapperboard, discipline: 'media', format: 'Film & TV',
      prompt: 'Make a sci-fi short about an astronaut who arrives at an empty outpost and hears her own voice on the radio.',
    },
    {
      label: '3D model', icon: Box, discipline: 'art', format: '3D object',
      prompt: 'Model a weathered cargo ship in Blender with twin amber thrusters and a patchwork metal hull.',
    },
    {
      label: 'Game world', icon: Gamepad2, discipline: 'games', format: 'World',
      prompt: 'Build an explorable mountain research station above a waterfall. Hide a secret entrance behind the falls.',
    },
  ],
};

const SCENES: World[] = [
  FRONTIER,
  {
    name: '3D game',
    key: 'islands',
    ideas: [
      {
        label: 'Game', icon: Gamepad2, discipline: 'games', format: 'Three.js game',
        prompt: 'Build a 3D platformer where a fox jumps between floating islands to catch the last balloon home.',
      },
      {
        label: 'Concept art', icon: Image, discipline: 'art', format: 'Concept art',
        prompt: 'Paint a tiny village of windmills on floating islands at dusk, with warm windows and candy-colored clouds.',
      },
      {
        label: 'Soundtrack', icon: Music2, discipline: 'music', format: 'Score',
        prompt: 'Compose a playful looping game theme for a fox exploring a sky village, with pizzicato strings and soft bells.',
      },
    ],
  },
  {
    name: 'Animation',
    key: 'reef',
    ideas: [
      {
        label: 'Animation', icon: Clapperboard, discipline: 'animation', format: 'Short',
        prompt: 'Animate a tiny diver meeting a glowing whale in a deep blue ocean, in a hand-painted anime style.',
      },
      {
        label: 'Illustration', icon: PenTool, discipline: 'art', format: 'Illustration',
        prompt: 'Illustrate a giant humpback whale with constellations of blue light along its back above a coral garden.',
      },
      {
        label: 'Soundtrack', icon: Music2, discipline: 'music', format: 'Score',
        prompt: 'Create an underwater score that builds from muffled heartbeats to a soaring cello melody as a whale appears.',
      },
    ],
  },
];

const PORTFOLIO_IDEAS = SCENES.flatMap((world) => world.ideas);

/** Renders the interactive scene, its project composer, and the scene selector. */
export function Hero() {
  const studio = useSyncExternalStore(
    subscribePreview,
    () => new URLSearchParams(window.location.search).get('hero') === 'studio',
    () => false,
  );
  const [scene, setScene] = useState(FRONTIER);
  const [paused, setPaused] = useState(false);
  const composer = useRef<PromptHandle>(null);
  const nextIdea = useRef(0);

  const move = (event: PointerEvent<HTMLElement>): void => {
    if (paused || event.pointerType !== 'mouse' || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return;
    }
    const hero = event.currentTarget;
    const box = hero.getBoundingClientRect();
    hero.style.setProperty('--px', String(2 * (event.clientX - box.left) / box.width - 1));
    hero.style.setProperty('--py', String(2 * (event.clientY - box.top) / box.height - 1));
  };

  const inspire = (): void => {
    const ideas = studio ? PORTFOLIO_IDEAS : scene.ideas;
    const idea = ideas[nextIdea.current];
    if (idea !== undefined) {
      composer.current?.fill(idea);
    }
    nextIdea.current = (nextIdea.current + 1) % ideas.length;
  };

  return (
    <section
      className={studio ? 'world-hero studio-hero' : 'world-hero'}
      aria-labelledby="hero-title"
      onPointerMove={move}
      onPointerLeave={({ currentTarget }) => {
        currentTarget.style.removeProperty('--px');
        currentTarget.style.removeProperty('--py');
      }}
    >
      <div className="world-copy">
        <h1 id="hero-title">Your creative <em>agent</em></h1>
        <p className="world-lede">Describe a film, game, song, or 3D world. Moody builds it with you.</p>
        <PromptBox ref={composer} onInspire={inspire} />
        <p className="world-credits">Start free with {creditCount(catalog.signup_credits)} credits. No card needed.</p>
      </div>
      {studio ? (
        <Suspense fallback={null}>
          <StudioStage paused={paused} />
        </Suspense>
      ) : (
        <>
          <div className="world-stage" aria-hidden="true">
            {SCENES.map((world) => (
              <div key={world.name} className="world-image" data-active={scene === world}>
                <Picture file={WORLDS[world.key]} alt="" priority={world === FRONTIER} />
                <WorldMotion world={world.key} active={scene === world} paused={paused} />
              </div>
            ))}
          </div>
          <div className="world-pins" role="group" aria-label="Try a prompt from this scene">
            {scene.ideas.map((idea) => (
              <button
                key={idea.label}
                type="button"
                className="world-pin"
                aria-label={`Try a prompt for ${idea.label.toLowerCase()}`}
                onClick={() => composer.current?.fill(idea)}
              >
                <span className="world-point" />
                <span className="world-caption"><idea.icon size={15} aria-hidden="true" />{idea.label}</span>
              </button>
            ))}
          </div>
          <div className="world-switch" role="group" aria-label="Change the scene">
            {SCENES.map((world) => (
              <button
                key={world.name}
                type="button"
                aria-pressed={scene === world}
                onClick={() => {
                  setScene(world);
                  composer.current?.suggestFormat(world.ideas[0]);
                  nextIdea.current = 0;
                }}
              >
                <Picture file={WORLDS[world.key]} alt="" />
                {world.name}
              </button>
            ))}
          </div>
        </>
      )}
      <button
        type="button"
        className="world-playback"
        aria-label={paused ? 'Play scene' : 'Pause scene'}
        onClick={() => { setPaused(!paused); }}
      >
        {paused ? <Play size={16} aria-hidden="true" /> : <Pause size={16} aria-hidden="true" />}
      </button>
    </section>
  );
}
