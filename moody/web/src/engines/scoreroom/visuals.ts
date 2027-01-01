/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the page adds to the program's own visuals, for an agent that cannot see the screen.
 *
 * Ambient Town draws pictures that follow the music: about 240 styles in 2,400 presets, which its
 * own commands find, place, and show (`list_visual_presets`, `add_visual`, `update_visual`,
 * `set_visual_look`, `show_visuals`). The program draws them on one canvas while they are on
 * screen, and has no way to picture or film them. This part has three commands for that: a list of
 * styles by what they suit, a picture of the canvas, and a film of it.
 *
 * The film is a recording: the music plays once through the stretch asked for, and the canvas and
 * the sound that reaches the loudspeakers are recorded as they come (`MediaRecorder`). It takes as
 * long as the stretch and has the frames this machine drew, at the size the canvas has on screen;
 * for every frame at its exact second, a page on the stage and its exported track are the way.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { command, object, seconds } from './commands';
import type { ScoreRoomApp, ScoreRoomTool } from './contract';
import type { Hands, Part } from './part';

/** One purpose, and the styles that serve it. */
export interface Suited {
  id: string;
  /** What it is for. */
  purpose: string;
  /** What each style shows, by its id. */
  styles: Readonly<Record<string, string>>;
}

/** Styles by what they suit, each told as it was seen drawn without a preset. */
export const SUITED: readonly Suited[] = [
  {
    id: 'calm',
    purpose: 'A bed under a voice, ambient, a waiting page',
    styles: {
      'soft-lights': 'blurred lights behind dark glass',
      'slow-lumen': 'ribbons of pale light turning in the dark',
      'colour-field': 'a soft beam of color',
      'white-fog': 'a bare tree and a hut in snow fog',
      clouds: 'evening clouds and a low sun',
      'breath-pane': 'drops running down a misted window',
    },
  },
  {
    id: 'wonder',
    purpose: 'Space, scale, a reveal',
    styles: {
      'black-hole': 'a black hole with its disc',
      star: 'one burning star',
      'banded-planet': 'a banded gas giant up close',
      'ring-rubble': 'rocks in a planet’s ring',
      'star-wheel': 'a turning galaxy',
      'storm-eye': 'a hurricane seen from orbit',
    },
  },
  {
    id: 'night',
    purpose: 'Night, city, technology, a launch',
    styles: {
      'night-city': 'towers with lit windows along a street',
      'grid-land': 'a neon grid and a striped sun',
      'light-tunnel': 'an eight-sided tunnel of light',
      'dot-wall': 'a wall of lamps in perspective',
      'dot-tunnel': 'a spiral tunnel of beads',
      'dot-globe': 'a globe of lights',
    },
  },
  {
    id: 'nature',
    purpose: 'Landscape, documentary, travel',
    styles: {
      meadow: 'tall grass at sundown',
      hills: 'blue ridges at dusk',
      canopy: 'sun through leaves',
      snowfall: 'snow in a lamplit lane',
      'glowing-shore': 'glowing surf at night',
      flock: 'birds over a savanna at sunset',
    },
  },
  {
    id: 'luxury',
    purpose: 'Product, fashion, craft',
    styles: {
      silk: 'heavy folds of cloth',
      'gold-on-black': 'golden reeds on black lacquer',
      'moon-jar': 'a white jar in window light',
      agate: 'a cut agate on paper',
      candlelight: 'a bowl by candlelight',
      'haze-beams': 'daylight falling into an empty gallery',
    },
  },
  {
    id: 'play',
    purpose: 'Children, games, warmth',
    styles: {
      'toy-railway': 'a toy train round a hill',
      'small-world': 'a tiny round planet with trees',
      marble: 'a glass marble in the sun',
      'balloon-morning': 'hot-air balloons over mist',
      'cut-paper': 'cut-paper leaves in bright squares',
      'domino-run': 'dominoes in a spiral',
    },
  },
  {
    id: 'hand',
    purpose: 'Handmade, art film, a letter',
    styles: {
      'floated-ink': 'ink rings on paper',
      'thick-paint': 'a field in thick paint',
      'wood-print': 'a bay as a woodblock print',
      'long-scroll': 'a painted scroll unrolled',
      'brushed-sand': 'a heron drawn in sand',
      'paper-screen': 'bamboo shadows on a paper screen',
    },
  },
  {
    id: 'rhythm',
    purpose: 'A clear beat, pattern, dance',
    styles: {
      moire: 'overlapping rings of dots',
      ripples: 'a floor of dots that ripples',
      'flip-discs': 'a flip-disc board in a station hall',
      'hundred-compasses': 'a hundred compass needles',
      'shrinking-tiles': 'tiles that shrink to the edge',
      'oil-slide': 'a liquid-light slide',
    },
  },
  {
    id: 'dark',
    purpose: 'Tension, depth, weather',
    styles: {
      'lit-cloud': 'a dim nebula',
      'night-sea': 'a black sea under the moon',
      'far-storm': 'a thunderhead far off at night',
      'drowned-columns': 'a flooded hall of columns',
      'burnt-gate': 'film burning in the gate',
      'smoke-streams': 'streamlines around stones',
    },
  },
];

/** The canvas the program draws its visuals on, full first and small after. */
const CANVASES = ['canvas[aria-label="The picture of the visuals, filling the window"]', 'canvas[aria-label^="The picture of the visuals"]'];
/** The longest film, in seconds: a command is given 110 s in all. */
const LONGEST = 90;
/** How long the program is given to draw a moment it was moved to, in milliseconds. */
const DRAWN_MS = 700;
/** How a film may be written, the best this browser has first. */
const KINDS = ['video/mp4;codecs=avc1.640028,mp4a.40.2', 'video/webm;codecs=vp9,opus', 'video/webm'];
/** Bits a second of the picture. */
const PICTURE_RATE = 12_000_000;
/** Frames a second asked of the canvas. */
const FPS = 30;

/** The commands. */
const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'visuals.suited',
    'Visual styles by what they suit',
    'The program’s visuals are pictures it draws from the music by itself, for a piece with no page of its own on the stage. This names styles by purpose; list_visual_presets {query} finds a look among all 2,400 by words of what it shows. Then: add_visual {kind, preset}, show_visuals {full: true}, visuals.look, and visuals.film.',
    true,
    object({ purpose: { type: 'string', enum: SUITED.map((one) => one.id) } }),
  ),
  command(
    'visuals.look',
    'A picture of the visuals',
    'Writes what the program’s visuals show at a time to /frames/visuals-<seconds>.png, as they are on screen: show_visuals {full: true} first. Without atSec, the picture as it is now.',
    false,
    object({ atSec: seconds }),
  ),
  command(
    'visuals.film',
    'Film the visuals',
    `Plays a stretch of the piece once and records the program’s visuals with its sound to /exports/<name>.mp4 or .webm, which takes as long as the stretch (at most ${LONGEST} s a call) and needs the page on screen; show_visuals {full: true} first. It is a recording of the screen’s canvas: its size, and the frames this machine drew, whose count a second is in the answer.`,
    false,
    object({ name: { type: 'string' }, fromSec: seconds, toSec: seconds }),
  ),
];

/** Waits. */
const pause = (milliseconds: number): Promise<void> =>
  new Promise((resolve) => {
    setTimeout(resolve, milliseconds);
  });

/** The page's part for the program's visuals. */
export class Visuals implements Part {
  readonly name = 'visuals';
  readonly commands = COMMANDS;
  private readonly hands: Hands;
  private readonly app: ScoreRoomApp;
  private readonly document: () => Document | null;

  /**
   * @param hands What the room lends it.
   * @param app The program.
   * @param document The program's own document.
   */
  constructor(hands: Hands, app: ScoreRoomApp, document: () => Document | null) {
    this.hands = hands;
    this.app = app;
    this.document = document;
  }

  /** The canvas the visuals are drawn on now. */
  private async canvas(): Promise<HTMLCanvasElement> {
    const visuals = await this.hands.tool('get_visuals');
    if (isRecord(visuals) && Array.isArray(visuals.visuals) && visuals.visuals.length === 0) {
      throw new Error('The piece has no visuals yet. visuals.suited names styles; add_visual adds one.');
    }
    const document = this.document();
    const found = CANVASES.map((selector) => document?.querySelector<HTMLCanvasElement>(selector)).find((one) => one !== null && one !== undefined && one.width > 1);
    if (found === undefined || found === null) {
      throw new Error('The visuals are not on screen. show_visuals {full: true} shows them over the program.');
    }
    return found;
  }

  private async look(params: Record<string, unknown>): Promise<unknown> {
    const canvas = await this.canvas();
    if (isNumber(params.atSec)) {
      await this.hands.tool('seek', { positionSec: params.atSec });
      await pause(DRAWN_MS);
    }
    const file = await new Promise<Blob | null>((resolve) => {
      canvas.toBlob(resolve, 'image/png');
    });
    if (file === null) {
      throw new Error('The picture could not be written.');
    }
    const atSec = this.app.clock().positionSec;
    const path = `/frames/visuals-${atSec.toFixed(2)}.png`;
    this.hands.put(path, file);
    return { path, width: canvas.width, height: canvas.height, atSec };
  }

  private async film(params: Record<string, unknown>): Promise<unknown> {
    const canvas = await this.canvas();
    const context = this.app.audioContext();
    if (context?.state !== 'running') {
      throw new Error('The sound is not on yet: the person has to press something on the page once.');
    }
    const end = this.hands.piece().pieceSec;
    const fromSec = isNumber(params.fromSec) ? Math.min(Math.max(0, params.fromSec), end) : 0;
    const toSec = Math.min(isNumber(params.toSec) ? params.toSec : Math.min(end, fromSec + LONGEST), end);
    if (toSec - fromSec < 0.5 || toSec - fromSec > LONGEST) {
      throw new Error(`A film is half a second to ${LONGEST} s long, within the piece's ${end.toFixed(1)} s.`);
    }
    const type = KINDS.find((kind) => MediaRecorder.isTypeSupported(kind));
    if (type === undefined) {
      throw new Error('This browser records no video.');
    }
    await this.hands.tool('set_transport', { state: 'paused' });
    await this.hands.tool('seek', { positionSec: fromSec });
    await pause(DRAWN_MS);
    const sound = context.createMediaStreamDestination();
    const untap = this.app.tap(null, sound);
    const picture = canvas.captureStream(FPS);
    const recorder = new MediaRecorder(new MediaStream([...picture.getVideoTracks(), ...sound.stream.getAudioTracks()]), { mimeType: type, videoBitsPerSecond: PICTURE_RATE, audioBitsPerSecond: 256_000 });
    const parts: Blob[] = [];
    recorder.addEventListener('dataavailable', (event) => {
      parts.push(event.data);
    });
    const stopped = new Promise<void>((resolve) => {
      recorder.addEventListener('stop', () => {
        resolve();
      });
    });
    let frames = 0;
    let last = fromSec;
    try {
      recorder.start(1000);
      await this.hands.tool('set_transport', { state: 'playing', from: 'here' });
      for (;;) {
        await new Promise((resolve) => {
          requestAnimationFrame(resolve);
        });
        frames += 1;
        const { positionSec, playing } = this.app.clock();
        // The piece plays round: a place before the last one is its start again.
        if (positionSec >= toSec || positionSec < last - 0.25 || (!playing && positionSec > fromSec)) {
          break;
        }
        last = positionSec;
      }
    } finally {
      recorder.stop();
      await stopped;
      await this.hands.tool('set_transport', { state: 'paused' });
      untap?.();
      for (const track of [...picture.getTracks(), ...sound.stream.getTracks()]) {
        track.stop();
      }
    }
    const name = (isString(params.name) ? params.name : `${this.hands.scoreName()} visuals`).replace(/^.*\//, '').replace(/\.(mp4|webm)$/i, '').trim() || 'Visuals';
    const plain = type.split(';')[0] ?? type;
    const path = `/exports/${name}.${plain === 'video/mp4' ? 'mp4' : 'webm'}`;
    const file = new Blob(parts, { type: plain });
    this.hands.put(path, file);
    return { path, bytes: file.size, fromSec, toSec, width: canvas.width, height: canvas.height, drawnPerSecond: Math.round((frames / (toSec - fromSec)) * 10) / 10 };
  }

  answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    switch (method) {
      case 'visuals.suited':
        return Promise.resolve({ suited: SUITED.filter((one) => params.purpose === undefined || one.id === params.purpose) });
      case 'visuals.look':
        return this.look(params);
      case 'visuals.film':
        return this.hands.serial(() => this.film(params));
      default:
        return Promise.reject(new Error(`There is no command ${method}.`));
    }
  }
}
