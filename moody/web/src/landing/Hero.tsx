/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The landing page's hero: what Moody is in one line, what it runs on in another, the prompt box
 * that starts a project, and the orbit of studios around Moody's mark, over moving light.
 *
 * On a phone the orbit comes first, small, as a band above the headline, so the first screen
 * shows the mark, the headline, and the top of the prompt box together; from a laptop up it sits
 * beside the text. The box is compact here (`PromptBox`'s `compact`): one question, one row of
 * disciplines, and one button, for a visitor who arrives from an ad.
 *
 * The light is a shader over a CSS gradient (`HeroShader.tsx`), and the orbit is CSS
 * (`Orbit.tsx`), so the prerendered page is the finished hero before any script runs and the
 * prompt box is never waiting on a download. A mouse over the hero tilts the picture a few pixels
 * toward it: the hero keeps the pointer's offset from its center in two custom properties (`--px`,
 * `--py`, each from -1 to 1), which the orbit's layers and the shader read, written at most once a
 * frame and only for a mouse, never for touch, and left at rest under reduced motion.
 * @module
 */
import { useRef, type PointerEvent } from 'react';
import { brand, catalog } from '../lib/catalog';
import { creditCount } from '../lib/format';
import { HeroShader } from './HeroShader';
import { Orbit } from './Orbit';
import { PromptBox } from './PromptBox';

/**
 * Renders the hero section.
 *
 * @returns The section.
 */
export function Hero() {
  const pending = useRef(0);

  const onPointerMove = (event: PointerEvent<HTMLElement>): void => {
    if (event.pointerType !== 'mouse' || pending.current !== 0) {
      return;
    }
    const hero = event.currentTarget;
    const { clientX, clientY } = event;
    pending.current = requestAnimationFrame(() => {
      pending.current = 0;
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        return;
      }
      const box = hero.getBoundingClientRect();
      const x = ((clientX - box.left) / box.width) * 2 - 1;
      const y = ((clientY - box.top) / box.height) * 2 - 1;
      hero.style.setProperty('--px', x.toFixed(3));
      hero.style.setProperty('--py', y.toFixed(3));
    });
  };

  return (
    <section className="hero-v2" aria-labelledby="hero-title" onPointerMove={onPointerMove}>
      <div className="hero-sky" aria-hidden="true" />
      <HeroShader />
      <div className="hero-fade" aria-hidden="true" />
      <div className="shell relative grid grid-cols-[minmax(0,1fr)] items-center gap-x-12 gap-y-5 lg:gap-y-10 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)]">
        <div className="min-w-0">
          <p className="eyebrow animate-rise text-fg">
            <span className="dot dot-live" aria-hidden="true" />
            The creative agent
          </p>
          <h1
            id="hero-title"
            className="display mt-5 animate-rise text-[2.6rem] [animation-delay:60ms] sm:text-6xl lg:text-[3.25rem] xl:text-[3.9rem]"
          >
            <span className="block">Type what you want.</span>
            <span className="hero-gradient-text block">{brand} makes it.</span>
          </h1>
          <p className="lede mt-5 max-w-xl animate-rise text-[1.0625rem] text-soft [animation-delay:120ms] sm:text-lg">
            Films, images, music, 3D, and games. Limitless compute, and ready-made studios for Blender, Unreal
            Engine, AI video, and more. Nothing to install.
          </p>
          <div className="mt-8 animate-rise [animation-delay:180ms]">
            <PromptBox compact />
            <p className="mt-3 text-sm text-muted">
              Start free with {creditCount(catalog.signup_credits)} credits. No card needed.
            </p>
          </div>
        </div>
        <div className="orbit-stage order-first animate-rise [animation-delay:220ms] lg:order-none">
          <Orbit />
        </div>
      </div>
    </section>
  );
}
