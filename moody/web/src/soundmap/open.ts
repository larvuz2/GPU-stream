/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Opens a sound for a picture: finds its numbers, a player, and a clock, and answers a
 * {@link Scene}.
 *
 * | Given | The picture follows | It sounds from |
 * |---|---|---|
 * | `control` | the track | nothing, on a silent clock |
 * | `control`, `audio` | the track | `audio` |
 * | `audio` | an analysis made here, of `audio` and `stems` | `audio` |
 * | `audio`, `live: true` | what is heard, with `stems` heard beside it | `audio` |
 * | `live: 'mic'` | the microphone | nothing |
 * | `live: node` | the node | wherever the page connected it |
 * | `live: 'parent'` | the page around, once it speaks; until then whatever else is given | that page |
 * | `tempo` | the beat alone | nothing |
 *
 * A page that carries its track in itself, in `<script type="application/json" id="soundmap-control">`,
 * is given it where it asks for no other, and one with an `<audio id="soundmap-audio">` plays that.
 *
 * An analysis here decodes the whole sound and takes about a second and a half for each minute of it,
 * spread over the page's turns. Where the picture is to be rendered, or opened twice, make the track
 * once and give it as `control`.
 * @module
 */
import { analyzeInTurns, beatsOf, channelsOf, type Samples } from './analyzer';
import { bufferClock, contextClock, elementClock, silentClock, type Clock } from './clock';
import { Control, CONTROL_FORMAT, CONTROL_RATE, openControl, type ControlTrack, type Cue, type Tempo } from './control';
import { Ear, elementNode, microphone, outputLatency } from './ear';
import { embedded, Scene, type SceneOptions } from './scene';
import { Stream } from './stream';

/** A sound a page may hand over. */
export type SoundSource = string | Blob | HTMLMediaElement | AudioBuffer;

/** What a scene is opened with. All of it may be left out. */
export interface OpenOptions extends SceneOptions {
  /** The sound: an address, a file, an element of the page, or a decoded buffer. */
  readonly audio?: SoundSource;
  /** Its control track: an address, or what was parsed from the file. */
  readonly control?: unknown;
  /** The sound's stems by name, analyzed beside it, or heard beside it where it is live. */
  readonly stems?: Readonly<Record<string, SoundSource | AudioNode>>;
  /** Named moments, as a list or as `{name: second}`, in place of the track's. */
  readonly cues?: readonly Cue[] | Readonly<Record<string, number>>;
  /** Heard as it comes: `true` for `audio` itself, `'mic'`, `'parent'` for the page around, or a node. */
  readonly live?: boolean | 'mic' | 'parent' | AudioNode;
  /** The pulse where it is known, in place of what is found: `{bpm, offset?, meter?}`, or `null` for none. */
  readonly tempo?: { readonly bpm: number; readonly offset?: number; readonly meter?: number } | null;
  /** The page's audio context, where it has one. */
  readonly context?: AudioContext;
  /** Where the sound goes in place of the speakers: the first node of the page's own effects, which lead on to them. What is heard live is the sound before it. */
  readonly output?: AudioNode;
  /** Whether `audio` is decoded beside its `control`, for a picture that draws the waveform. */
  readonly wave?: boolean;
  /** Whether the sound starts over at its end. */
  readonly loop?: boolean;
}

/**
 * The context a page's sound plays in.
 *
 * @param options What the page gave.
 * @returns Its context, that of its output, or a fresh one.
 */
function contextOf({ context, output }: OpenOptions): AudioContext {
  return context ?? (output?.context instanceof AudioContext ? output.context : new AudioContext());
}

/**
 * Makes an element that plays a sound.
 *
 * @param source The sound.
 * @param loop Whether it starts over at its end.
 * @returns The element: the one given, or a fresh one.
 */
function elementOf(source: string | Blob | HTMLMediaElement, loop: boolean): HTMLMediaElement {
  if (source instanceof HTMLMediaElement) {
    return source;
  }
  const element = new Audio();
  element.crossOrigin = 'anonymous';
  element.preload = 'auto';
  element.loop = loop;
  element.src = typeof source === 'string' ? source : URL.createObjectURL(source);
  return element;
}

/** The sample rate sounds are decoded at, whatever the speakers run at, so that every machine reads the same numbers. */
const DECODE_RATE = 48000;

/**
 * Fetches and decodes a sound. No page needs to have been clicked for that.
 *
 * @param source The sound.
 * @returns It, decoded.
 * @throws {Error} Where it cannot be fetched, or is not a sound the browser knows.
 */
async function decode(source: SoundSource): Promise<AudioBuffer> {
  if (source instanceof AudioBuffer) {
    return source;
  }
  const address = source instanceof HTMLMediaElement ? source.currentSrc || source.src : source;
  const answer = typeof address === 'string' ? await fetch(address) : new Response(address);
  if (!answer.ok) {
    throw new Error(`The sound ${typeof address === 'string' ? address : ''} answers ${answer.status}.`);
  }
  return new OfflineAudioContext(2, 1, DECODE_RATE).decodeAudioData(await answer.arrayBuffer());
}

/**
 * Reads a control track from wherever it is.
 *
 * @param given An address, or what was parsed.
 * @returns The track.
 * @throws {Error} Where it cannot be fetched or is not one.
 */
async function loadControl(given: unknown): Promise<Control> {
  if (given instanceof Control) {
    return given;
  }
  if (typeof given !== 'string') {
    return openControl(given);
  }
  const answer = await fetch(given);
  if (!answer.ok) {
    throw new Error(`The control track ${given} answers ${answer.status}.`);
  }
  return openControl(await answer.json());
}

/**
 * Whether cues were given as a list.
 *
 * @param cues The cues.
 * @returns Whether they are a list and not seconds by name.
 */
function isList(cues: readonly Cue[] | Readonly<Record<string, number>>): cues is readonly Cue[] {
  return Array.isArray(cues);
}

/**
 * Reads the cues a page gave.
 *
 * @param given A list, or seconds by name.
 * @returns The list, in order.
 */
function cuesOf(given: readonly Cue[] | Readonly<Record<string, number>>): Cue[] {
  const cues = isList(given) ? [...given] : Object.entries(given).map(([name, at]): Cue => ({ name, at }));
  return cues.sort((one, other) => one.at - other.at);
}

/**
 * Reads the pulse a page gave.
 *
 * @param given Its rate, and what else is known.
 * @returns The pulse, sure of itself; `null` for none.
 */
function tempoOf(given: NonNullable<OpenOptions['tempo']> | null): Tempo | null {
  return given === null ? null : { bpm: given.bpm, offset: given.offset ?? 0, meter: given.meter ?? 4, confidence: 1 };
}

/**
 * Puts what the page itself knows over what the track says.
 *
 * @param control The track.
 * @param options The page's cues and pulse.
 * @returns The track, or another with them in it.
 */
function told(control: Control, { cues, tempo }: OpenOptions): Control {
  if (cues === undefined && tempo === undefined) {
    return control;
  }
  const pulse = tempo === undefined ? {} : { tempo: tempoOf(tempo), beats: beatsOf(tempoOf(tempo), control.track.seconds) };
  return new Control({ ...control.track, ...(cues === undefined ? {} : { cues: cuesOf(cues) }), ...pulse });
}

/**
 * Listens to a mix and its stems, and keeps what is heard.
 *
 * @param context The context.
 * @param mix The mix's node.
 * @param stems The stems'.
 * @param stream Where it goes.
 * @param clock Says the moment that is heard at the speakers now.
 * @param known Whether the pulse is given, and need not be looked for.
 * @returns `hear`, called once a frame, and `wave`, which writes the newest samples.
 */
function listen(context: AudioContext, mix: AudioNode, stems: Readonly<Record<string, AudioNode>>, stream: Stream, clock: Clock, known: boolean): { hear: () => void; wave: (into: Float32Array) => void } {
  const ear = new Ear(context, mix, { pulse: !known });
  const beside = Object.entries(stems).map(([name, node]) => ({ name, ear: new Ear(context, node, { light: true, spectrum: 0, pulse: false }) }));
  const wave = (into: Float32Array): void => {
    const from = ear.left.length - into.length;
    for (let index = 0; index < into.length; index += 1) {
      into[index] = ((ear.left[from + index] ?? 0) + (ear.right[from + index] ?? 0)) / 2;
    }
  };
  const hear = (): void => {
    if (!clock.playing) {
      return;
    }
    // What passes through the context now reaches the speakers later, and is named by that moment.
    const at = clock.now() + outputLatency(context);
    const heard = ear.read(at);
    const parts = beside.map((one) => ({ name: one.name, heard: one.ear.read(at) }));
    if (!known) {
      stream.tempo = ear.tempo;
    }
    stream.push({
      at,
      channels: heard.channels,
      stems: Object.fromEntries(parts.map((part) => [part.name, part.heard.channels])),
      events: [{ before: '', heard }, ...parts.map((part) => ({ before: `${part.name}.`, heard: part.heard }))].flatMap((part) =>
        part.heard.events.map(([name, second, strength]) => ({ address: part.before + name, hit: [second, strength] as const })),
      ),
      spectrum: heard.spectrum,
    });
  };
  return { hear, wave };
}

/**
 * Analyzes a sound and its stems.
 *
 * @param sound The sound, decoded.
 * @param options What the page gave.
 * @returns The track.
 * @throws {Error} Where a stem is a node, which cannot be read ahead.
 */
async function analyzed(sound: AudioBuffer, options: OpenOptions): Promise<ControlTrack> {
  const stems: Record<string, readonly Samples[]> = {};
  for (const [name, stem] of Object.entries(options.stems ?? {})) {
    if (stem instanceof AudioNode) {
      throw new Error(`The stem ${name} is a node, which can only be heard as it comes: open with live: true.`);
    }
    stems[name] = channelsOf(await decode(stem));
  }
  return analyzeInTurns(channelsOf(sound), sound.sampleRate, {
    title: options.title ?? '',
    stems,
    ...(options.tempo === undefined ? {} : { tempo: tempoOf(options.tempo) }),
  });
}

/**
 * Waits until an element knows how long its sound is.
 *
 * @param element The element.
 * @returns The element.
 * @throws {Error} Where it cannot be played.
 */
async function ready(element: HTMLMediaElement): Promise<HTMLMediaElement> {
  if (element.readyState < 1) {
    await new Promise<void>((resolve, reject) => {
      element.addEventListener('loadedmetadata', () => {
        resolve();
      });
      element.addEventListener('error', () => {
        reject(new Error(`The sound ${element.src.slice(0, 200)} cannot be played: ${element.error?.message ?? 'no reason is given'}.`));
      });
      if (element.preload === 'none') {
        element.load();
      }
    });
  }
  return element;
}

/**
 * The node a live sound is heard at, and the clock it is followed by.
 *
 * @param context The context.
 * @param source The sound.
 * @param loop Whether it starts over at its end.
 * @param output Where it goes.
 * @returns Both.
 */
async function nodeOf(context: AudioContext, source: SoundSource | AudioNode, loop: boolean, output: AudioNode): Promise<{ node: AudioNode; clock: Clock }> {
  if (source instanceof AudioNode) {
    return { node: source, clock: contextClock(context) };
  }
  if (source instanceof AudioBuffer) {
    const gain = new GainNode(context);
    gain.connect(output);
    return { node: gain, clock: bufferClock(context, source, gain, loop) };
  }
  const element = await ready(elementOf(source, loop));
  return { node: elementNode(context, element, output), clock: elementClock(element, context) };
}

/**
 * Opens a sound that is heard as it comes.
 *
 * @param source The sound, a node, or `'mic'` for the microphone.
 * @param options What the page gave.
 * @returns The scene.
 */
async function openLive(source: SoundSource | AudioNode, options: OpenOptions): Promise<Scene> {
  const own = source instanceof AudioNode && source.context instanceof AudioContext ? source.context : undefined;
  const context = own ?? contextOf(options);
  const loop = options.loop ?? false;
  const output = options.output ?? context.destination;
  const { node, clock } = source === 'mic' ? { node: await microphone(context), clock: contextClock(context) } : await nodeOf(context, source, loop, output);
  const stems: Record<string, AudioNode> = {};
  for (const [name, stem] of Object.entries(options.stems ?? {})) {
    stems[name] = (await nodeOf(context, stem, loop, output)).node;
  }
  const stream = new Stream();
  stream.tempo = tempoOf(options.tempo ?? null);
  stream.named = cuesOf(options.cues ?? []);
  const heard = listen(context, node, stems, stream, clock, options.tempo !== undefined);
  return new Scene({ clock, control: null, stream, samples: null, sampleRate: context.sampleRate, ...heard, options });
}

/**
 * Opens a sound for a picture.
 *
 * @param options What there is of the sound.
 * @returns The scene, standing at 0 until it is played or drawn.
 * @throws {Error} Saying which part could not be fetched, decoded, or read.
 */
export async function open(options: OpenOptions = {}): Promise<Scene> {
  const inside = typeof document === 'undefined' ? null : document.getElementById('soundmap-audio');
  const audio = options.audio ?? (inside instanceof HTMLMediaElement ? inside : undefined);
  const live = options.live ?? false;
  if (live !== false && live !== 'parent') {
    const source = live === true ? audio : live;
    if (source === undefined) {
      throw new Error("live: true hears the page's audio: give audio, or live: 'mic', or a node.");
    }
    return openLive(source, options);
  }
  const carried = options.control ?? embedded('soundmap-control');
  let samples: Float32Array[] | null = null;
  let control: Control | null = null;
  if (carried !== null) {
    control = told(await loadControl(carried), options);
    samples = options.wave === true && audio !== undefined ? channelsOf(await decode(audio)) : null;
  } else if (audio !== undefined) {
    const sound = await decode(audio);
    samples = channelsOf(sound);
    const { cues } = options;
    control = told(new Control(await analyzed(sound, options)), cues === undefined ? {} : { cues });
  } else if (options.tempo !== undefined || options.cues !== undefined) {
    control = told(new Control({ format: CONTROL_FORMAT, title: '', seconds: 0, rate: CONTROL_RATE, tempo: null, beats: [], channels: {}, events: {}, cues: [] }), options);
  }
  const length = control?.track.seconds ?? 0;
  let clock = silentClock(length > 0 ? length : Infinity);
  if (audio instanceof AudioBuffer) {
    const context = contextOf(options);
    clock = bufferClock(context, audio, options.output ?? context.destination, options.loop ?? false);
  } else if (audio !== undefined) {
    const element = await ready(elementOf(audio, options.loop ?? false));
    const context = options.output === undefined ? null : contextOf(options);
    if (context !== null && options.output !== undefined) {
      elementNode(context, element, options.output);
    }
    clock = elementClock(element, context);
  }
  const scene = new Scene({ clock, control, stream: live === 'parent' ? new Stream() : null, samples, sampleRate: DECODE_RATE, hear: null, options });
  if (live === 'parent') {
    await scene.meetHost();
  }
  return scene;
}
