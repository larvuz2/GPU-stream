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
 * | `audio`, `live: true` | what is heard, with `stems` played beside it, unheard by people | `audio` |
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
 *
 * What is made here for a scene, {@link Scene.close} takes down again: the player and its file, the
 * microphone, and the audio context. What the page gave stays the page's, and so does a context an
 * element of the page was tapped through, since the element can play through no other.
 * @module
 */
import { analyzeInTurns, beatsOf, channelsOf, type Samples } from './analyzer';
import { bufferClock, contextClock, elementClock, silentClock, together, type Clock } from './clock';
import { Control, CONTROL_FORMAT, CONTROL_RATE, openControl, type ControlTrack, type Cue, type Tempo } from './control';
import { contextOfElement, Ear, elementNode, microphone, outputLatency } from './ear';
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
 * @param sources What is to play in it.
 * @param end Closes one that is made here, unless an element of the page is to play through it.
 * @returns The page's context, that of its output, the one an element already plays through, or a
 *   fresh one.
 */
function contextOf({ context, output }: OpenOptions, sources: readonly unknown[], end: AbortSignal): AudioContext {
  const given = context ?? (output?.context instanceof AudioContext ? output.context : undefined) ?? sources.map(contextOfElement).find((one) => one !== undefined);
  if (given !== undefined) {
    return given;
  }
  const made = new AudioContext();
  if (!sources.some((source) => source instanceof HTMLMediaElement)) {
    end.addEventListener('abort', () => void made.close());
  }
  return made;
}

/**
 * Makes an element that plays a sound.
 *
 * @param source The sound.
 * @param loop Whether it starts over at its end.
 * @param end Lets go of an element that is made here, and of its file.
 * @returns The element: the one given, or a fresh one.
 */
function elementOf(source: string | Blob | HTMLMediaElement, loop: boolean, end: AbortSignal): HTMLMediaElement {
  if (source instanceof HTMLMediaElement) {
    return source;
  }
  const element = new Audio();
  element.crossOrigin = 'anonymous';
  element.preload = 'auto';
  element.loop = loop;
  element.src = typeof source === 'string' ? source : URL.createObjectURL(source);
  end.addEventListener('abort', () => {
    if (typeof source !== 'string') {
      URL.revokeObjectURL(element.src);
    }
    element.removeAttribute('src');
    element.load();
  });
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
 * @param end Stops listening.
 * @returns `hear`, called once a frame, and `wave`, which writes the newest samples.
 */
function listen(context: AudioContext, mix: AudioNode, stems: Readonly<Record<string, AudioNode>>, stream: Stream, clock: Clock, known: boolean, end: AbortSignal): { hear: () => void; wave: (into: Float32Array) => void } {
  const ear = new Ear(context, mix, { pulse: !known });
  const beside = Object.entries(stems).map(([name, node]) => ({ name, ear: new Ear(context, node, { light: true, spectrum: 0, pulse: false }) }));
  end.addEventListener('abort', () => {
    for (const one of [ear, ...beside.map((stem) => stem.ear)]) {
      one.close();
    }
  });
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
 * Waits until an element knows how long its sound is. One that failed before says so no more, and
 * one whose every `<source>` failed never does of itself, so both are looked for.
 *
 * @param element The element.
 * @returns The element.
 * @throws {Error} Where it cannot be played.
 */
async function ready(element: HTMLMediaElement): Promise<HTMLMediaElement> {
  const settled = new AbortController();
  const { signal } = settled;
  try {
    await new Promise<void>((resolve, reject) => {
      // A turn later: an element that was just given its address has no source yet either.
      const look = (): void => {
        setTimeout(() => {
          if (element.error !== null || (element.readyState < 1 && element.networkState === element.NETWORK_NO_SOURCE)) {
            reject(new Error(`The sound ${(element.currentSrc || element.src).slice(0, 200)} cannot be played: ${(element.error?.message ?? '') === '' ? 'there is none the browser can read' : element.error?.message}.`));
          }
        });
      };
      const known = (): void => {
        resolve();
      };
      element.addEventListener('loadedmetadata', known, { signal });
      element.addEventListener('error', look, { signal, capture: true });
      if (element.readyState >= 1) {
        resolve();
        return;
      }
      look();
      if (element.preload === 'none') {
        element.load();
      }
    });
  } finally {
    settled.abort();
  }
  return element;
}

/**
 * The node a live sound is heard at, and the clock it is followed by.
 *
 * @param context The context.
 * @param source The sound.
 * @param loop Whether it starts over at its end.
 * @param output Where it goes, or `null` where nobody is to hear it.
 * @param end Takes down what is made here.
 * @returns Both.
 */
async function nodeOf(context: AudioContext, source: SoundSource | AudioNode, loop: boolean, output: AudioNode | null, end: AbortSignal): Promise<{ node: AudioNode; clock: Clock }> {
  if (source instanceof AudioNode) {
    return { node: source, clock: contextClock(context) };
  }
  if (source instanceof AudioBuffer) {
    const gain = new GainNode(context);
    if (output !== null) {
      gain.connect(output);
    }
    end.addEventListener('abort', () => {
      gain.disconnect();
    });
    return { node: gain, clock: bufferClock(context, source, gain, loop) };
  }
  const element = await ready(elementOf(source, loop, end));
  return { node: elementNode(context, element, output), clock: elementClock(element, context) };
}

/**
 * Opens a sound that is heard as it comes.
 *
 * @param source The sound, a node, or `'mic'` for the microphone.
 * @param options What the page gave.
 * @param end Ends the scene, and takes down what is made for it.
 * @returns The scene.
 */
async function openLive(source: SoundSource | AudioNode, options: OpenOptions, end: AbortController): Promise<Scene> {
  const { signal } = end;
  const given = Object.entries(options.stems ?? {});
  const own = source instanceof AudioNode && source.context instanceof AudioContext ? source.context : undefined;
  const context = own ?? contextOf(options, [source, ...given.map(([, stem]) => stem)], signal);
  const loop = options.loop ?? false;
  const mix = source === 'mic' ? { node: await microphone(context, signal), clock: contextClock(context) } : await nodeOf(context, source, loop, options.output ?? context.destination, signal);
  const beside = await Promise.all(given.map(async ([name, stem]) => ({ name, ...(await nodeOf(context, stem, loop, null, signal)) })));
  const { clock, align } = together(mix.clock, beside.map((stem) => stem.clock).filter((one) => one.shared !== true));
  const stems = Object.fromEntries(beside.map((stem) => [stem.name, stem.node]));
  const stream = new Stream();
  stream.tempo = tempoOf(options.tempo ?? null);
  stream.named = cuesOf(options.cues ?? []);
  const { hear, wave } = listen(context, mix.node, stems, stream, clock, options.tempo !== undefined, signal);
  const heard = (): void => {
    align();
    hear();
  };
  return new Scene({ clock, control: null, stream, samples: null, sampleRate: context.sampleRate, hear: heard, wave, options, end });
}

/**
 * Opens a sound for a picture.
 *
 * @param options What there is of the sound.
 * @returns The scene, standing at 0 until it is played or drawn.
 * @throws {Error} Saying which part could not be fetched, decoded, or read.
 */
export async function open(options: OpenOptions = {}): Promise<Scene> {
  const end = new AbortController();
  try {
    return await opened(options, end);
  } catch (error) {
    end.abort();
    throw error;
  }
}

/**
 * Opens a sound for a picture, in the order the module's table has it.
 *
 * @param options What there is of the sound.
 * @param end Ends the scene, and takes down what is made for it.
 * @returns The scene.
 */
async function opened(options: OpenOptions, end: AbortController): Promise<Scene> {
  const inside = typeof document === 'undefined' ? null : document.getElementById('soundmap-audio');
  const audio = options.audio ?? (inside instanceof HTMLMediaElement ? inside : undefined);
  const live = options.live ?? false;
  if (live !== false && live !== 'parent') {
    const source = live === true ? audio : live;
    if (source === undefined) {
      throw new Error("live: true hears the page's audio: give audio, or live: 'mic', or a node.");
    }
    return openLive(source, options, end);
  }
  const carried = options.control ?? embedded('soundmap-control');
  let samples: Float32Array[] | null = null;
  let control: Control | null = null;
  let sampleRate = DECODE_RATE;
  const read = async (sound: SoundSource): Promise<AudioBuffer> => {
    const decoded = await decode(sound);
    samples = channelsOf(decoded);
    ({ sampleRate } = decoded);
    return decoded;
  };
  if (carried !== null) {
    control = told(await loadControl(carried), options);
    if (options.wave === true && audio !== undefined) {
      await read(audio);
    }
  } else if (audio !== undefined) {
    const { cues } = options;
    control = told(new Control(await analyzed(await read(audio), options)), cues === undefined ? {} : { cues });
  } else if (options.tempo !== undefined || options.cues !== undefined) {
    control = told(new Control({ format: CONTROL_FORMAT, title: '', seconds: 0, rate: CONTROL_RATE, tempo: null, beats: [], channels: {}, events: {}, cues: [] }), options);
  }
  const length = control?.track.seconds ?? 0;
  const loop = options.loop ?? false;
  let clock = silentClock(length > 0 ? length : Infinity, loop);
  if (audio instanceof AudioBuffer) {
    const context = contextOf(options, [], end.signal);
    clock = bufferClock(context, audio, options.output ?? context.destination, loop);
  } else if (audio !== undefined) {
    const element = await ready(elementOf(audio, loop, end.signal));
    const context = options.output === undefined ? (contextOfElement(element) ?? null) : contextOf(options, [element], end.signal);
    if (context !== null) {
      elementNode(context, element, options.output);
    }
    clock = elementClock(element, context);
  }
  const scene = new Scene({ clock, control, stream: live === 'parent' ? new Stream() : null, samples, sampleRate, hear: null, options, end });
  if (live === 'parent') {
    await scene.meetHost();
  }
  return scene;
}
