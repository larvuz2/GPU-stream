/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The page a frame of an ad is rendered from.
 *
 * The page is the whole frame, and everything on it is a function of one number. `window.seek(t)`
 * draws the time `t` and resolves once the frame is painted: React renders the panel and the
 * overlays at once, the film's frames are decoded and drawn, and only then is the cursor placed,
 * since it aims at elements where they now are. No layer keeps a clock or a CSS animation, so
 * frames can be asked for in any order and in several pages at once.
 *
 * `?ad=` names the config under `ads/`, and `?t=` draws one time for a look in a browser.
 * @module
 */
import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import './ad.css';
import { FRAME, type AdConfig, type AdModule } from '../config.ts';
import { ChatPanel } from './chat.tsx';
import { handAt, markUnder, type Hand } from './cursor.ts';
import { drawFilm } from './film.ts';
import { clearAround, drawBurn, drawBurnEmbers, drawDrift } from './fire.ts';
import { progress } from './math.ts';
import { Media } from './media.ts';
import { Captions, Cursor, EndCard, Hook } from './overlays.tsx';
import { panelAt, shakeAt } from './state.ts';

declare global {
  interface Window {
    /** Draws the frame at a time; resolves once it is painted. */
    seek: (t: number) => Promise<void>;
  }
}

/** Props of {@link Stage}. */
interface StageProps {
  ad: AdConfig;
  media: Media;
  t: number;
  hand: Hand | null;
}

/** Renders the layers, bottom to top; the canvases are drawn after it. */
function Stage({ ad, media, t, hand }: StageProps) {
  const ended = t >= ad.end.at;
  return (
    <>
      <canvas id="film" className="ad-layer" />
      <canvas id="embers" className="ad-layer" />
      {ended ? null : <ChatPanel ad={ad} t={t} panel={panelAt(ad, t)} shake={shakeAt(ad, t)} media={media} />}
      <canvas id="burn" className="ad-layer" />
      <div className={ad.end.film === undefined ? 'ad-ground' : 'ad-shade'} style={{ opacity: progress(t, ad.end.film === undefined ? ad.end.at - 0.12 : ad.end.at, 0.3) }} />
      <canvas id="sparks" className="ad-layer" />
      {ended ? <EndCard ad={ad} t={t} /> : null}
      <Hook ad={ad} t={t} />
      <Captions ad={ad} t={t} words={ad.captions} />
      {hand === null ? null : <Cursor hand={hand} />}
    </>
  );
}

/** A layer's context, cleared, drawing in CSS pixels at the device's resolution. */
function layer(id: string): CanvasRenderingContext2D {
  const canvas = document.getElementById(id);
  const context = canvas instanceof HTMLCanvasElement ? canvas.getContext('2d') : null;
  if (!(canvas instanceof HTMLCanvasElement) || context === null) {
    throw new Error(`No layer ${id}.`);
  }
  const width = Math.round(FRAME.width * window.devicePixelRatio);
  if (canvas.width !== width) {
    canvas.width = width;
    canvas.height = Math.round(FRAME.height * window.devicePixelRatio);
  }
  context.setTransform(1, 0, 0, 1, 0, 0);
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.setTransform(window.devicePixelRatio, 0, 0, window.devicePixelRatio, 0, 0);
  context.imageSmoothingQuality = 'high';
  return context;
}

/** Loads the ad the address names, and answers `seek`. */
async function boot(): Promise<void> {
  const parameters = new URLSearchParams(window.location.search);
  const ads = import.meta.glob<AdModule>('../ads/*.ts');
  const load = ads[`../ads/${parameters.get('ad') ?? 'angrier'}.ts`];
  const host = document.getElementById('root');
  if (load === undefined || host === null) {
    throw new Error('No such ad.');
  }
  const media = await Media.load();
  const ad = (await load()).default(media.timings);
  await media.decode(ad.chat.flatMap((item) => (item.kind === 'card' && item.card.kind === 'pick' ? item.card.tiles.map((tile) => tile.image) : [])));
  await Promise.all(['400 16px', '600 16px', '800 34px'].map((font) => document.fonts.load(`${font} "Inter Variable"`)));
  const root = createRoot(host);

  window.seek = async (t) => {
    const draw = (hand: Hand | null): void => {
      flushSync(() => {
        root.render(<Stage ad={ad} media={media} t={t} hand={hand} />);
      });
    };
    draw(null);
    await Promise.all(
      [...document.images].map(async (image) => {
        image.loading = 'eager';
        await image.decode();
      }),
    );
    const film = layer('film');
    await drawFilm(film, ad, media, t);
    const embers = layer('embers');
    for (const effect of ad.embers) {
      const since = t - effect.at;
      if (since >= 0 && since < effect.duration) {
        drawDrift(embers, effect.amount, since, effect.duration - since, t);
      }
    }
    const burn = layer('burn');
    // The layer above the end card's ground and below its text, which the burn's sparks and the card's embers share.
    const sparks = layer('sparks');
    const panel = panelAt(ad, t);
    if (ad.burn !== null && t >= ad.burn.at && t < ad.end.at) {
      if (!panel.gone) {
        drawBurn(burn, film.canvas, panel.top, progress(t, ad.burn.at, ad.burn.duration), t);
      }
      drawBurnEmbers(sparks, panel.top, ad.burn.at, ad.burn.duration, t);
    }
    if (t >= ad.end.at) {
      drawDrift(sparks, 70, t - ad.end.at, 99, t);
    }
    const burning = ad.burn !== null && t >= ad.burn.at - 0.05;
    // The hand leaves as the panel burns, and returns where a key is set on the end card.
    const returns = ad.cursor.find((key) => key.at >= ad.end.at);
    const back = returns !== undefined && t >= returns.at - (returns.move ?? 0);
    const hand = burning && !back ? null : handAt(ad, t);
    // The hover moves what it marks, so the hand is marked first and drawn over the result.
    markUnder(hand);
    draw(hand);
    const text = [...document.querySelectorAll('.ad-captions span, .ad-hook p, .ad-end img, .ad-end p')].map((element) => element.getBoundingClientRect());
    clearAround(embers, text);
    clearAround(sparks, text);
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  };

  const still = parameters.get('t');
  await window.seek(still === null ? 0 : Number(still));
  document.body.dataset.ready = 'true';
}

await boot();
