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
import { clearAround, drawBurn, drawBurnEmbers, drawDrift, drawInfall } from './fire.ts';
import { progress } from './math.ts';
import { Media } from './media.ts';
import { Captions, Cursor, EndCard, Hook, Labels } from './overlays.tsx';
import { panelAt, shakeAt } from './state.ts';
import { drawSwallow, textureOf, type Texture } from './swallow.ts';
import { Wall } from './wall.ts';

declare global {
  interface Window {
    /** Draws the frame at a time; resolves once it is painted. */
    seek: (t: number) => Promise<void>;
    /**
     * Draws the panel alone, as it is when a swallow takes it, and resolves with whether there is one
     * to take: the renderer then pictures the page and hands the picture to {@link Window.keep}.
     */
    pose: () => Promise<boolean>;
    /** Keeps the panel's picture, given as a data address. */
    keep: (picture: string) => Promise<void>;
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
      {ad.wall === undefined ? null : <canvas id="wall" className="ad-layer" />}
      <canvas id="film" className="ad-layer" />
      <canvas id="embers" className="ad-layer" />
      {ended ? null : <ChatPanel ad={ad} t={t} panel={panelAt(ad, t)} shake={shakeAt(ad, t)} media={media} />}
      <canvas id="exit" className="ad-layer" />
      <div className={ad.end.over === true ? 'ad-dim' : ad.end.film === undefined ? 'ad-ground' : 'ad-shade'} style={{ opacity: progress(t, ad.end.film === undefined && ad.end.over !== true ? ad.end.at - 0.12 : ad.end.at, 0.3) }} />
      <canvas id="sparks" className="ad-layer" />
      {ended ? <EndCard ad={ad} t={t} /> : null}
      <Hook ad={ad} t={t} />
      <Labels ad={ad} t={t} />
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
  let wall: Wall | null = null;
  const painted = (): Promise<unknown> => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  let texture: Texture | null = null;

  window.pose = async () => {
    const leaving = ad.exit;
    if (leaving?.kind !== 'swallow') {
      return false;
    }
    const t = leaving.at - 1 / FRAME.fps;
    flushSync(() => {
      root.render(<ChatPanel key="pose" ad={ad} t={t} panel={panelAt(ad, t)} shake={{ x: 0, y: 0 }} media={media} />);
    });
    await Promise.all([...document.images].map((image) => image.decode()));
    await painted();
    return true;
  };
  window.keep = async (picture) => {
    const image = new Image();
    image.src = picture;
    await image.decode();
    texture = textureOf(image);
  };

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
    if (ad.wall === undefined) {
      await drawFilm(film, ad, media, t);
    } else {
      const canvas = document.getElementById('wall');
      if (!(canvas instanceof HTMLCanvasElement)) {
        throw new Error('No wall layer.');
      }
      wall ??= new Wall(canvas, ad.wall, media);
      // The film layer over the wall carries what is drawn in screen space: the curve and the filmstrip.
      await wall.draw(film, t);
      // The first knock of the fixed film jolts the whole frame, three frames long.
      const since = Math.round((t - ad.wall.snap) * FRAME.fps);
      host.style.translate = since >= 0 && since < 3 ? `${String([2.4, -2.4, 1.2][since])}px ${String([-1.6, 1.6, -0.8][since])}px` : 'none';
    }
    const { blackout } = ad;
    if (blackout !== undefined && t >= blackout[0] && t < blackout[1]) {
      film.fillStyle = '#000';
      film.fillRect(0, 0, FRAME.width, FRAME.height);
    }
    const embers = layer('embers');
    for (const effect of ad.embers) {
      const since = t - effect.at;
      if (since >= 0 && since < effect.duration) {
        if (effect.toward === undefined) {
          drawDrift(embers, effect.amount, since, effect.duration - since, t);
        } else {
          drawInfall(embers, effect.amount, effect.toward, since, effect.duration - since, t);
        }
      }
    }
    const exit = layer('exit');
    // The layer above the end card's ground and below its text, which the exit's sparks and the card's embers share.
    const sparks = layer('sparks');
    const panel = panelAt(ad, t);
    const leaving = ad.exit;
    if (leaving !== null && t >= leaving.at && t < ad.end.at) {
      if (leaving.kind === 'swallow') {
        drawSwallow(exit, sparks, texture, panelAt(ad, leaving.at).top, leaving, t);
      } else if (leaving.kind === 'burn') {
        if (!panel.gone) {
          drawBurn(exit, film.canvas, panel.top, progress(t, leaving.at, leaving.duration), t);
        }
        drawBurnEmbers(sparks, panel.top, leaving.at, leaving.duration, t);
      }
    }
    if (t >= ad.end.at) {
      drawDrift(sparks, ad.end.embers ?? 70, t - ad.end.at, 99, t);
    }
    const left = leaving !== null && t >= leaving.at - 0.05;
    // The hand goes with the panel, and returns where a key is set on the end card.
    const returns = ad.cursor.find((key) => key.at >= ad.end.at);
    const back = returns !== undefined && t >= returns.at - (returns.move ?? 0);
    const hand = left && !back ? null : handAt(ad, t);
    // The hover moves what it marks, so the hand is marked first and drawn over the result.
    markUnder(hand);
    draw(hand);
    const text = [...document.querySelectorAll('.ad-captions span, .ad-hook p, .ad-label p, .ad-end img, .ad-end p')].map((element) => element.getBoundingClientRect());
    clearAround(embers, text);
    clearAround(sparks, text);
    await painted();
  };

  const still = parameters.get('t');
  await window.seek(still === null ? 0 : Number(still));
  document.body.dataset.ready = 'true';
}

await boot();
