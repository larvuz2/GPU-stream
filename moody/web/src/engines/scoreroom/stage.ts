/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The stage: any web creation shown where the film shows, moved by the music as it plays
 * (`stage.*`).
 *
 * The creation is one HTML page, from the library, sent by the agent, or one of the site's own
 * (`stages/`). It runs in a frame with no origin, where it may load scripts, styles, and fonts of
 * the hosts the card catalog names and open no connection (`easel.ts`, `stagePage.ts`), and is spoken
 * with by the messages of `soundmap/link.ts` alone, each read as a stranger's. What it is given it can
 * still carry out, in the address of such a script and by what no policy reaches, so a stranger's page
 * is given no picture of the project.
 *
 * **What the page is told.** On every frame drawn, where the music stands and what is heard: the
 * mix, and each sound that something listens to ({@link Hearing}). The music is the program's and
 * its clock the one clock, so the page seeks, stops, and comes round with it. Strokes and notes
 * are told as events from what the program knows (`control.ts`) as the playhead passes them, so a
 * picture that moves on a `note` or a sound's `start` waits for no detector. While a control track
 * of the piece as it stands is at hand (`control.export` and `stage.look` make one), the page is
 * given that in place of what is heard, and what is seen is exactly what the finished film gets.
 *
 * **Mapping.** The page names its knobs (`SoundMap.expose`), each with its range and what moves it
 * by itself. What the person (`mapping.ts`) or the agent (`stage.map`) sets goes over that, knob by
 * knob, without a reload. It is saved with the piece, in the same note as the film (`stamp.ts`),
 * with the page's name and what it rests on; the page itself is a file of the library, as the film is.
 *
 * **A film under it.** The page is laid over the film, so one with no ground of its own is drawn
 * onto the film, and one with a ground hides it.
 *
 * **A page that could not be shown** stays with the piece as it was saved, whatever is saved
 * meanwhile, until another page is opened or it is taken off ({@link Stage.unshown}).
 *
 * **A page that never ends.** A browser that gives a frame no process of its own stops this whole page
 * while a script in the frame runs, and one that never ends would stop it again at every opening. So
 * the browser is told which page is being opened, and it is forgotten once this page's own timer comes
 * round after it. Where a piece opens and that note is still there for its page, the page is not
 * started, and is shown only when someone asks.
 * @module
 */
import { isNumber, isRecord, isString } from '../../lib/narrow';
import { openControl, type ControlTrack } from '../../soundmap/control';
import { HELLO_MS, posted, readPageMessage, type HostMessage, type Knob, type LinkEvent } from '../../soundmap/link';
import { readMapping, type Mapping } from '../../soundmap/mapper';
import { command, object, seconds } from './commands';
import type { ScoreRoomClock, ScoreRoomTool } from './contract';
import type { PieceFacts, Tracks } from './control';
import { Pacer } from './pace';
import type { Hands, Part } from './part';
import { besideNamed, cameraMessage, namedBeside, packedPage, stageDocument, withWords, wordsOfPage, type PageWords, type Scripts } from './stagePage';

/** The frame a page is shown in (`easel.ts`). */
export interface EaselPort {
  /** Shows a document in place of what was shown, and hands over what it says from then on. */
  show(document: string, title: string, hear: (data: unknown) => void): void;
  /** Tells it something. */
  say(message: unknown): void;
  /** Lays it out this many pixels wide, drawn no larger than before, or as wide as it is shown (`null`). */
  size(width: number | null): void;
  /** Lays a picture of the page, as a `data:` address, over a frame of the film, or over the dark where there is none. */
  join(page: string, film: Blob | null): Promise<Blob>;
  /** The host the frame is loaded from, or `null` where this page writes it. */
  readonly from: string | null;
  /** Takes it away. */
  clear(): void;
}

/** What is heard at a moment. */
export interface Heard {
  channels: Record<string, number>;
  stems: Record<string, Record<string, number>>;
  events: LinkEvent[];
  /** The mix's spectrum, while it is heard. */
  spectrum?: number[];
}

/** The ears on the program's sound (`hearing.ts`). */
export interface Hearing {
  /** Listens to the mix and to these sounds, and to no other. */
  follow(sounds: readonly { soundId: number; name: string }[]): void;
  /** What is heard now, the music standing at a second. */
  read(atSec: number): Heard;
  /** Stops listening. */
  rest(): void;
}

/** One of the site's own creations (`stages/`). */
export interface Template {
  id: string;
  name: string;
  /** What it is and suits, in a line. */
  line: string;
  /** Reads the page. */
  read(): Promise<string>;
}

/** A page the piece was saved with that is not on the stage. */
export interface Waiting {
  title: string;
  /** Why it is not, or `null` while it is being opened. */
  why: string | null;
}

/** A text this browser keeps. */
export interface Memory {
  read(): string | null;
  write(text: string): void;
}

/** What the stage is drawn from. */
export interface StageView {
  title: string;
  /** Why the page does not follow the music, or `null` where it does. */
  trouble: string | null;
  knobs: Record<string, Knob>;
  /** The page's words that may be set. */
  words: readonly PageWords[];
  /** What moves each knob. */
  bindings: Record<string, Mapping | null>;
  /** Where the page says its knobs stand. */
  meter: Record<string, number>;
  /** The sounds painted, by the names a mapping gives them. */
  sounds: string[];
}

/** What is saved of the stage with the piece. */
interface Saved {
  /** The template's id, or the page's file. */
  template?: string;
  page?: string;
  files: Record<string, string>;
  bindings: Record<string, Mapping | null>;
  values: Record<string, number>;
  /** What was written over the page's own words, by element. */
  words: Record<string, string>;
}

/** What is on the stage. */
interface Show extends Saved {
  title: string;
  html: string;
  /** The words of it that may be set, as they stand. */
  settable: readonly PageWords[];
  media: Record<string, string>;
  knobs: Record<string, Knob>;
  /** What the page is moved by of itself. */
  own: Record<string, Mapping>;
  /** Whether its frame opened and its scripts run. */
  ran: boolean;
  /** Whether it took the music's word. */
  driven: boolean;
  errors: string[];
}

/** How long the frame is given to open, and the page in it, once it runs, to say that it follows the music. */
const FRAME_MS = 20_000;
const READY_MS = 8000;
/** How long after a page's scripts began this page has to be running itself for the page to be taken as one that ends. */
const ALIVE_MS = 3000;
/** How long a page is given to be pictured. */
const SHOT_MS = 15_000;
/** How long a page is given to take in the moment and the size it is pictured at. */
const SETTLE_MS = 120;
/** How often a page is told where the music stands while it stands still, so that one that starts late hears it. */
const STILL_MS = 250;
/** How long a fixed step between two frames may be and still be the music running on. */
const STEP_SEC = 0.5;
/** The most of a page, and of the files written into it, in characters. */
const PAGE_LIMIT = 8_000_000;
const MEDIA_LIMIT = 32_000_000;
/** How many of a page's errors are kept. */
const ERRORS = 12;
/** The most sounds listened to apart at once. */
const APART = 8;
/** The sizes a picture may have. */
const SHOT_WIDTH = 1280;
const SHOT_MOST = 3840;
/** How many frames of a channel have to be heard before its range is told, and how many are kept. */
const RANGE_LEAST = 60;
const RANGE_MOST = 7200;
/** What a page's file is called. */
const PAGE_NAME = /\.html?$/i;

const mapping = {
  description:
    'What moves the knob, or null for nothing: {from, to: [a, b], low, high, attack, release, over, curve, blend}. from is a channel of the mix (level, sub, bass, low, mid, high, air, bright, noise, flux, width), one of a sound ("Wonder bed.level"), an event (onset, kick, snare, hat, start, note, or "Wonder bed.note"), beat, bar, time, lfo, or a marker of the piece: "until:<marker>" climbs from 0 to 1 over the `over` seconds (4) before it, "since:<marker>" over those after it and stays, "hit:<marker>" strikes at it and dies away by release, "cue:<marker>" is 0 before and 1 after.',
  anyOf: [{ type: 'object' }, { type: 'null' }],
};

/** The stage's commands. */
const COMMANDS: readonly ScoreRoomTool[] = [
  command('stage.templates', 'Creations for the stage', 'The creations the site has, each a page that follows the music: id, name, and what it suits. stage.open {template} shows one. With an id, also the page itself (html), to change and give back to stage.open {html}.', true, object({ id: { type: 'string' } })),
  command(
    'stage.open',
    'Show a web creation',
    'Shows an HTML page where the film shows, moved by the music as it plays, and laid over the film where there is one. Give template (an id of stage.templates), path (an .html file brought in with engine_import), tag (one of the library), or html (the page itself, to 8 MB, with a name). The page loads the kit with <script src="soundmap.js"></script> (put in by the stage, as is soundmap-maps.js, the looks and the mappings, where the page loads it), calls SoundMap.open({live: "parent"}), and names its knobs with expose(). files gives it the project’s pictures: {"picture": "/files/a.png"} stands for moody-media://picture in the page; a picture brought in with engine_import that the page names as a file beside it ("a.png") is found by itself. words sets the text of the page’s elements that allow it by data-stage-words="<label>" (the template words has one: {"words": "Two\nlines"}). It runs by itself with no way to the project, the library, or the person’s session, and loads from the script, style, and font hosts of a published page alone. It can still tell others what it is given, so give no pictures of the project to a page that somebody unknown wrote. A page sent as html is a file of its own: another page of that name stays as it is, and page in the answer says what this one is called. Answers the knobs, what moves each, the sounds a mapping can name, and the page’s errors.',
    false,
    object({
      template: { type: 'string' },
      path: { type: 'string' },
      tag: { type: 'string' },
      html: { type: 'string', maxLength: PAGE_LIMIT },
      name: { type: 'string' },
      files: { type: 'object', additionalProperties: { type: 'string' } },
      bindings: { type: 'object', additionalProperties: mapping },
      values: { type: 'object', additionalProperties: { type: 'number' } },
      words: { type: 'object', additionalProperties: { type: 'string' } },
    }),
  ),
  command(
    'stage.map',
    'Map the music to the picture',
    'Sets what moves the knobs of the page on the stage, without reloading it: bindings by knob, each a mapping or null for nothing; a knob not named keeps what it has. values sets where knobs rest. reset: true goes back to the page’s own first. Saved with the piece.',
    false,
    object({ bindings: { type: 'object', additionalProperties: mapping }, values: { type: 'object', additionalProperties: { type: 'number' } }, reset: { type: 'boolean' } }),
  ),
  command(
    'stage.look',
    'A picture of the stage',
    'Writes what the page on the stage shows at a time to /frames/stage-<seconds>.png, and answers where its knobs stand there (values), as the finished film would have it: from the piece’s control track, which is made first where the piece changed since the last one (made: true, about as long as a render). live: true takes it from the page as it is heard now, at once. The page is laid out at the width of the picture (1280 where not given) while it is taken. A page that is one canvas is pictured from the canvas; any other is copied element by element, without images and fonts of other hosts. The film’s frame is under it, so a page with no ground of its own is seen on the film.',
    true,
    object({ atSec: seconds, width: { type: 'number', minimum: 64, maximum: SHOT_MOST }, live: { type: 'boolean' } }),
  ),
  command('stage.info', 'About the stage', 'What is on the stage: the page, its knobs with their ranges, where each stands and what moves it, the sounds a mapping can name, and the page’s errors. waiting names a page the piece was saved with that is not shown, and why; it stays with the piece until another is opened or stage.close takes it off.', true, object({})),
  command(
    'stage.export',
    'Take the page away',
    'Writes the page on the stage as one HTML file that runs anywhere without this page, /exports/<name>.html: the kit, the piece’s control track, the mappings as they are set, and the files it shows are in it. It plays when it is opened, and a click stops and starts it; window.seek(second) draws one moment, for a renderer: moody-sound film PAGE.html OUT.mp4 --over FILM.mp4 --sound SCORE.wav films it on the workspace, over the film where it has no ground of its own. The film is not in the file. sound: true puts the finished WAV in too (about 9 MB for 30 s), which starts on the first click. Makes the control track first where the piece changed since the last one.',
    false,
    object({ name: { type: 'string' }, sound: { type: 'boolean' } }),
  ),
  command('stage.close', 'Clear the stage', 'Takes the page off the stage. The piece and the film stay.', false, object({})),
];

/** Waits, in the page and in a test alike. */
const pause = (milliseconds: number): Promise<void> =>
  new Promise((resolve) => {
    setTimeout(resolve, milliseconds);
  });

/**
 * Reads mappings by knob as a command or a saved piece gives them.
 *
 * @param value Them.
 * @returns Them, `null` for a knob nothing moves.
 * @throws Error naming the knob whose mapping is none.
 */
export function readBindings(value: unknown): Record<string, Mapping | null> {
  if (value === undefined) {
    return {};
  }
  if (!isRecord(value)) {
    throw new Error('bindings is an object: what moves each knob, by its name.');
  }
  return Object.fromEntries(
    Object.entries(value).map(([knob, one]): [string, Mapping | null] => {
      if (one === null) {
        return [knob, null];
      }
      try {
        return [knob, readMapping(one)];
      } catch (failure) {
        throw new Error(`The mapping of ${knob}: ${failure instanceof Error ? failure.message : String(failure)}`, { cause: failure });
      }
    }),
  );
}

/** Reads numbers by name, leaving out what is none. */
function readValues(value: unknown): Record<string, number> {
  return isRecord(value) ? Object.fromEntries(Object.entries(value).filter((entry): entry is [string, number] => isNumber(entry[1]))) : {};
}

/** Reads names by name, leaving out what is none. */
function readNames(value: unknown): Record<string, string> {
  return isRecord(value) ? Object.fromEntries(Object.entries(value).filter((entry): entry is [string, string] => isString(entry[1]))) : {};
}

/** Whether a mapping follows a marker of the piece, whose name may have a dot in it as a sound's address has. */
export const ofMarker = (address: string): boolean => /^(?:cue|until|since|hit):/.test(address);

/**
 * The sound an address names, where it names one of these.
 *
 * @param address A mapping's `from`.
 * @param sounds The sounds' names.
 * @returns Its name, or `null` for the mix and for what is no sound.
 */
export function soundOf(address: string, sounds: readonly string[]): string | null {
  const dot = address.lastIndexOf('.');
  const name = dot < 0 ? '' : address.slice(0, dot);
  return sounds.includes(name) ? name : null;
}

/**
 * The events the playhead passed between two frames, from what the program knows.
 *
 * @param facts The piece.
 * @param from Where it stood, which was told.
 * @param to Where it stands.
 * @returns Them, the mix's and each sound's own.
 */
export function passed(facts: PieceFacts, from: number, to: number): LinkEvent[] {
  return facts.sounds.flatMap((sound) =>
    Object.entries(sound.events).flatMap(([kind, hits]) =>
      hits
        .filter(([at]) => at > from && at <= to)
        .flatMap(([at, strength]): LinkEvent[] => [
          [null, kind, at, strength],
          [sound.name, kind, at, strength],
        ]),
    ),
  );
}

/** The name of a file of the table. */
const nameIn = (path: string): string => path.slice(path.lastIndexOf('/') + 1);

/** Bytes in base64. */
function base64(bytes: Uint8Array): string {
  let text = '';
  for (let at = 0; at < bytes.length; at += 0x8000) {
    text += String.fromCharCode(...bytes.subarray(at, at + 0x8000));
  }
  return btoa(text);
}

/** A file as a `data:` address, its kind told by its name. */
function addressOf(name: string, bytes: Uint8Array): string {
  const ending = name.slice(name.lastIndexOf('.') + 1).toLowerCase();
  const kinds: Record<string, string> = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp', gif: 'image/gif', avif: 'image/avif', svg: 'image/svg+xml', mp4: 'video/mp4', webm: 'video/webm' };
  const kind = kinds[ending];
  if (kind === undefined) {
    throw new Error(`${name} is not a picture or a video a page can show (${Object.keys(kinds).join(', ')}).`);
  }
  return `data:${kind};base64,${base64(bytes)}`;
}

/** The stage. */
export class Stage implements Part {
  readonly name = 'stage';
  readonly commands = COMMANDS;
  private show: Show | null = null;
  private meter: Record<string, number> = {};
  private facts: PieceFacts | null = null;
  private factsOfRevision = '';
  private track: ControlTrack | null = null;
  private at = -1;
  private toldAt = 0;
  private playing = false;
  private resent = false;
  /** Where the page is held while it is pictured, or `null`. */
  private heldAt: number | null = null;
  private shots = 0;
  private readonly waiting = new Map<number, (message: { png: string; width: number; height: number } | { error: string }) => void>();
  private pacer = new Pacer();
  private greeting: ReturnType<typeof setInterval> | undefined;
  private readonly heardOf = new Map<string, number[]>();
  /** Files of inline pages the studio has not been asked to keep. */
  private readonly unkept = new Set<string>();
  /** What the piece was saved with and is not on the stage, as it was written, and why. */
  private wanted: { entry: Record<string, unknown>; why: string | null } | null = null;
  private answering: ReturnType<typeof setTimeout> | undefined;

  private readonly hands: Hands;
  private readonly tracks: Tracks;
  private readonly easel: EaselPort;
  private readonly hearing: Hearing;
  private readonly templates: readonly Template[];
  private readonly scripts: () => Promise<Scripts>;
  private readonly memory: Memory;

  /**
   * @param hands What the room lends it.
   * @param tracks The piece's control tracks.
   * @param easel The frame.
   * @param hearing The ears.
   * @param templates The site's own creations.
   * @param scripts Reads what goes into every page.
   * @param memory Where the page being opened is noted.
   */
  constructor(hands: Hands, tracks: Tracks, easel: EaselPort, hearing: Hearing, templates: readonly Template[], scripts: () => Promise<Scripts>, memory: Memory) {
    this.hands = hands;
    this.tracks = tracks;
    this.easel = easel;
    this.hearing = hearing;
    this.templates = templates;
    this.scripts = scripts;
    this.memory = memory;
  }

  /** What the page draws of the stage, or `null` where nothing is on it. */
  view(): StageView | null {
    const { show } = this;
    return show === null
      ? null
      : { title: show.title, trouble: this.trouble(show), knobs: show.knobs, words: show.settable, bindings: this.bindings(show), meter: this.meter, sounds: this.sounds() };
  }

  /** The page the piece was saved with, where it is not on the stage, or `null`. */
  unshown(): Waiting | null {
    const { wanted } = this;
    return wanted === null ? null : { title: this.nameOf(wanted.entry), why: wanted.why };
  }

  /** What a person knows a saved page by. */
  private nameOf({ template, page }: Record<string, unknown>): string {
    return this.templates.find(({ id }) => id === template)?.name ?? (isString(page) ? page.replace(PAGE_NAME, '') : String(template));
  }

  /** The creations there are. */
  offered(): readonly Template[] {
    return this.templates;
  }

  private sounds(): string[] {
    return this.facts?.sounds.map((sound) => sound.name) ?? [];
  }

  private bindings(show: Show): Record<string, Mapping | null> {
    return { ...show.own, ...show.bindings };
  }

  /**
   * Where a knob rests while nothing moves it.
   *
   * @param name The knob.
   * @returns Its value.
   */
  restOf(name: string): number {
    return this.show?.values[name] ?? this.show?.knobs[name]?.value ?? 0;
  }

  /**
   * The quiet and the loud of a channel, to spread over a knob's range: from the finished track
   * where there is one, else from what was heard of it since the page came on.
   *
   * @param address The channel.
   * @returns The two, or `null` where too little is known.
   */
  range(address: string): [number, number] | null {
    const frames = this.track === null ? null : openControl(this.track).frames(address);
    const heard = frames ?? this.heardOf.get(address) ?? [];
    const sorted = Float32Array.from(heard).filter((value) => value > 0.01).sort();
    const low = sorted[Math.floor(sorted.length * 0.1)] ?? 0;
    const high = sorted[Math.floor(sorted.length * 0.97)] ?? 0;
    return sorted.length < RANGE_LEAST || high - low < 0.02 ? null : [Math.round(low * 1000) / 1000, Math.round(high * 1000) / 1000];
  }

  /** Keeps the last of what is heard of each channel, for {@link range}. */
  private remember(heard: Heard): void {
    const keep = (address: string, value: number): void => {
      const values = this.heardOf.get(address) ?? [];
      values.push(value);
      if (values.length > RANGE_MOST) {
        values.splice(0, RANGE_MOST / 2);
      }
      this.heardOf.set(address, values);
    };
    for (const [name, value] of Object.entries(heard.channels)) {
      keep(name, value);
    }
    for (const [stem, channels] of Object.entries(heard.stems)) {
      for (const [name, value] of Object.entries(channels)) {
        keep(`${stem}.${name}`, value);
      }
    }
  }

  /** Listens to the sounds something is moved by, where no finished track says what they do. */
  private listen(): void {
    const { show, facts } = this;
    if (show === null || this.track !== null) {
      this.hearing.rest();
      return;
    }
    const names = this.sounds();
    const wanted = new Set(
      Object.values(this.bindings(show)).flatMap((one) => (one === null ? [] : (soundOf(one.from, names) ?? []))),
    );
    this.hearing.follow((facts?.sounds ?? []).filter((sound) => wanted.has(sound.name)).slice(0, APART));
  }

  private say(message: HostMessage): void {
    this.easel.say(posted(message));
  }

  private greet(): void {
    const piece = this.hands.piece();
    this.say({
      kind: 'hello',
      title: this.hands.scoreName(),
      seconds: this.tracks.seconds(),
      tempo: this.facts?.tempo ?? null,
      cues: piece.markers.map((marker) => ({ at: marker.atSec, name: marker.name })),
      stems: this.sounds(),
      channels: Object.keys(this.hearing.read(Math.max(0, this.at)).channels),
    });
  }

  /** Reads the piece where it changed, and has the page told of it. */
  private follow(): void {
    const revision = this.hands.revision();
    if (revision === this.factsOfRevision) {
      return;
    }
    this.factsOfRevision = revision;
    this.useTrack();
    this.tracks.facts().then(
      (facts) => {
        if (this.factsOfRevision === revision && this.show !== null) {
          this.rename(this.show, this.facts, facts);
          this.facts = facts;
          this.useTrack();
          this.greet();
          this.listen();
          this.hands.changed();
        }
      },
      () => {
        // Read again once the piece changes.
      },
    );
  }

  /** Has what was moved by a sound go on with it under the name it has now. */
  private rename(show: Show, was: PieceFacts | null, now: PieceFacts): void {
    const names = was?.sounds.map(({ name }) => name) ?? [];
    const moved = Object.entries(this.bindings(show)).flatMap(([knob, one]): [string, Mapping][] => {
      const old = one === null ? null : soundOf(one.from, names);
      const id = was?.sounds.find(({ name }) => name === old)?.soundId;
      const name = now.sounds.find(({ soundId }) => soundId === id)?.name;
      return one === null || old === null || name === undefined || name === old ? [] : [[knob, { ...one, from: `${name}${one.from.slice(old.length)}` }]];
    });
    if (moved.length > 0) {
      const bindings = Object.fromEntries(moved);
      show.bindings = { ...show.bindings, ...bindings };
      this.say({ kind: 'map', bindings });
    }
  }

  /** The finished track, where there is one of the piece as it stands that has every sound something is moved by. */
  private serving(show: Show): ControlTrack | null {
    const track = this.tracks.current();
    const stems = this.facts === null ? [] : Object.keys(this.needed(show, this.facts));
    return track !== null && stems.every((name) => Object.keys(track.stems?.[name]?.channels ?? {}).length > 0) ? track : null;
  }

  /** Gives the page the finished track where there is one that serves it, or takes it back. */
  private useTrack(): void {
    const track = this.show === null ? null : this.serving(this.show);
    if (track !== this.track) {
      this.track = track;
      this.say({ kind: 'track', track });
      this.listen();
      this.resent = true;
    }
  }

  /**
   * Tells the page where the music stands, once for each frame drawn.
   *
   * @param clock The music.
   * @param now The time, in milliseconds.
   */
  frame(clock: ScoreRoomClock, now: number): void {
    if (this.show === null) {
      return;
    }
    this.follow();
    if (this.pacer.frame(clock.playing && this.heldAt === null, clock.positionSec, now)) {
      this.easel.say({ moodyPace: this.pacer.every });
    }
    const at = this.heldAt ?? clock.positionSec;
    const playing = clock.playing && this.heldAt === null;
    const still = at === this.at && playing === this.playing;
    if (still && !playing && !this.resent && now - this.toldAt < STILL_MS) {
      return;
    }
    const heard: Heard = this.track === null ? this.hearing.read(at) : { channels: {}, stems: {}, events: [] };
    const spectrum = heard.spectrum === undefined ? {} : { spectrum: heard.spectrum };
    if (playing) {
      this.remember(heard);
    }
    const ran = this.playing && playing && at > this.at && at - this.at < STEP_SEC;
    const exact = ran && this.facts !== null && this.track === null ? passed(this.facts, this.at, at) : [];
    this.say({ kind: 'frame', at, playing, channels: heard.channels, stems: heard.stems, events: [...heard.events, ...exact], ...spectrum });
    this.at = at;
    this.playing = playing;
    this.toldAt = now;
    this.resent = false;
  }

  /** Takes in what the page's window said. */
  private hear(show: Show, data: unknown): void {
    if (this.show !== show) {
      return;
    }
    const camera = cameraMessage(data);
    if (camera !== null) {
      if (camera.moodyStage === 'here') {
        if (!show.ran) {
          this.alive(ALIVE_MS);
        }
        show.ran = true;
        this.hands.changed();
      } else if (camera.moodyStage === 'error') {
        if (show.errors.length < ERRORS && !show.errors.includes(camera.error)) {
          show.errors.push(camera.error);
        }
      } else {
        this.waiting.get(camera.id)?.(camera);
        this.waiting.delete(camera.id);
      }
      return;
    }
    const message = readPageMessage(data);
    if (message?.kind === 'meter') {
      this.meter = message.values;
    } else if (message?.kind === 'ready') {
      const again = JSON.stringify([message.knobs, message.bindings]);
      if (show.driven && again === JSON.stringify([show.knobs, show.own])) {
        return;
      }
      show.driven = true;
      show.title = message.title || show.title;
      show.knobs = message.knobs;
      show.own = message.bindings;
      clearInterval(this.greeting);
      this.say({ kind: 'track', track: this.track });
      this.say({ kind: 'set', values: show.values });
      this.say({ kind: 'map', bindings: show.bindings });
      this.listen();
      this.resent = true;
      this.hands.changed();
    }
  }

  /** Forgets that a page is being opened once so much time passed in which this page ran too. */
  private alive(milliseconds: number): void {
    clearTimeout(this.answering);
    this.answering = setTimeout(() => {
      this.leave();
    }, milliseconds);
  }

  /** Forgets that a page is being opened, as this page goes on or is left. */
  leave(): void {
    clearTimeout(this.answering);
    if (this.memory.read() !== '') {
      this.memory.write('');
    }
  }

  /**
   * Puts a page on the stage.
   *
   * @param page Where it is from, its text, and what it is set to.
   * @param asked Whether someone asked for it now, rather than that the piece has it.
   * @throws Error where it was being opened when this page last stopped, and nobody asked.
   */
  private async put(page: Omit<Show, 'settable' | 'media' | 'knobs' | 'own' | 'ran' | 'driven' | 'errors'>, asked: boolean): Promise<Show> {
    if (page.html.length > PAGE_LIMIT) {
      throw new Error(`The page is too large for the stage: ${page.html.length} characters, of at most ${PAGE_LIMIT}.`);
    }
    const media: Record<string, string> = {};
    for (const [name, path] of Object.entries(page.files)) {
      media[name] = addressOf(path, await this.hands.read(path));
    }
    const files = { ...page.files };
    const beside: Record<string, string> = {};
    for (const [index, file] of namedBeside(page.html).entries()) {
      const bytes = await this.hands.read(`/files/${file}`).catch(() => null);
      if (bytes !== null) {
        const name = `beside-${index}`;
        beside[file] = name;
        files[name] = `/files/${file}`;
        media[name] = addressOf(file, bytes);
      }
    }
    const html = withWords(besideNamed(page.html, beside), page.words);
    if (Object.values(media).reduce((sum, one) => sum + one.length, 0) > MEDIA_LIMIT) {
      throw new Error('The files are too large to put into the page: 24 MB in all at most.');
    }
    const document = stageDocument(html, media, await this.scripts());
    const opening = page.template ?? page.page ?? '';
    if (!asked && this.memory.read() === opening) {
      throw new Error('the Score Room stopped while it was opened the last time, so it was not started by itself');
    }
    const show: Show = { ...page, html, settable: wordsOfPage(html), files, media, knobs: {}, own: {}, ran: false, driven: false, errors: [] };
    this.clear();
    this.wanted = null;
    this.show = show;
    this.facts = this.hands.piece().strokes === 0 ? null : await this.tracks.facts().catch(() => null);
    this.factsOfRevision = this.facts === null ? '' : this.hands.revision();
    this.track = this.serving(show);
    this.memory.write(opening);
    this.alive(FRAME_MS);
    this.easel.show(document, show.title, (data) => {
      this.hear(show, data);
    });
    this.listen();
    this.greeting = setInterval(() => {
      this.greet();
    }, HELLO_MS);
    this.hands.changed();
    return show;
  }

  private clear(): void {
    clearInterval(this.greeting);
    this.easel.clear();
    if (this.show !== null) {
      this.leave();
    }
    this.show = null;
    this.meter = {};
    this.heardOf.clear();
    this.pacer = new Pacer();
    this.track = null;
    this.at = -1;
    this.hearing.rest();
    for (const answer of this.waiting.values()) {
      answer({ error: 'The page was taken off the stage.' });
    }
    this.waiting.clear();
  }

  /** Takes the page off, and the one the piece was saved with. */
  close(): void {
    this.clear();
    this.wanted = null;
    this.hands.changed();
  }

  private needShow(): Show {
    if (this.show === null) {
      const waiting = this.unshown();
      throw new Error(`Nothing is on the stage. ${waiting === null ? 'stage.open shows a page; stage.templates names some.' : `${waiting.title}, which the piece was saved with, is not shown: ${waiting.why ?? 'it is being opened'}.`}`);
    }
    return this.show;
  }

  /** Why a page does not follow the music: its frame never opened, or it ran and does not ask to. */
  private trouble(show: Show): string | null {
    if (show.driven) {
      return null;
    }
    if (show.ran) {
      return 'The page runs and does not follow the music: it has to call SoundMap.open({live: "parent"}).';
    }
    const { from } = this.easel;
    return `The page did not open, and nothing of it has run, so the fault is not in the page: ${from === null ? 'its frame did not start' : `its frame is loaded from ${from}, which did not answer`}. Try stage.open again; stage.export does not need the frame.`;
  }

  /** The mappings that name a sound the piece does not have, which move nothing. */
  private unheard(show: Show): string[] {
    const sounds = this.sounds();
    return Object.entries(this.bindings(show)).flatMap(([knob, one]) =>
      one !== null && one.from.includes('.') && !ofMarker(one.from) && soundOf(one.from, sounds) === null ? [`${knob}: the piece has no sound for ${one.from}`] : [],
    );
  }

  /** What is told of the stage. */
  private told(show: Show): Record<string, unknown> {
    const unheard = this.unheard(show);
    const words = show.settable;
    const trouble = this.trouble(show);
    return {
      title: show.title,
      ...(show.template === undefined ? { page: show.page } : { template: show.template }),
      driven: show.driven,
      ...(trouble === null ? {} : { note: trouble }),
      knobs: Object.fromEntries(
        Object.entries(show.knobs).map(([name, knob]) => [name, { ...knob, ...(show.values[name] === undefined ? {} : { value: show.values[name] }), ...(this.meter[name] === undefined ? {} : { now: Math.round(this.meter[name] * 1000) / 1000 }) }]),
      ),
      ...(words.length === 0 ? {} : { words: Object.fromEntries(words.map(({ id, text }) => [id, text])) }),
      bindings: this.bindings(show),
      ...(unheard.length === 0 ? {} : { unheard }),
      sounds: this.sounds(),
      follows: this.track === null ? 'what is heard now' : 'the finished control track',
      ...(this.pacer.every === 1 ? {} : { pace: `The page is drawn on one in ${this.pacer.every} of the screen’s frames: this computer lost sound while it was drawn on more.` }),
      errors: show.errors,
    };
  }

  /** Waits until the page says that it follows the music. */
  private async ready(show: Show): Promise<void> {
    const until = async (done: () => boolean, milliseconds: number): Promise<void> => {
      const end = Date.now() + milliseconds;
      while (!done() && this.show === show && Date.now() < end) {
        await pause(50);
      }
    };
    await until(() => show.ran, FRAME_MS);
    await until(() => show.driven || !show.ran, READY_MS);
    // What the page breaks on in its first frames is told with it.
    await pause(200);
  }

  /**
   * Shows one of the site's creations, or a page.
   *
   * @param params As `stage.open` takes them.
   * @returns What is on the stage.
   */
  async open(params: Record<string, unknown>): Promise<Record<string, unknown>> {
    const show = await this.fetch(params, true);
    await this.ready(show);
    return this.told(show);
  }

  /** Shows the page the piece was saved with, where it is not shown, because someone asks for it. */
  async resume(): Promise<void> {
    if (this.wanted !== null) {
      await this.ready(await this.bringBack(this.wanted.entry, true));
    }
  }

  /** Shows a saved page as it was set. */
  private bringBack(entry: Record<string, unknown>, asked: boolean): Promise<Show> {
    const { template, page, files, bindings, values, words } = entry;
    const set = { files, bindings, values, words };
    return this.fetch(isString(template) ? { ...set, template } : { ...set, path: page }, asked);
  }

  private template(id: string): Template {
    const template = this.templates.find((one) => one.id === id);
    if (template === undefined) {
      throw new Error(`There is no template ${id}. There are: ${this.templates.map((one) => one.id).join(', ')}.`);
    }
    return template;
  }

  /** Finds the page that is asked for and puts it on the stage. */
  private async fetch(params: Record<string, unknown>, asked: boolean): Promise<Show> {
    const set = { files: readNames(params.files), bindings: readBindings(params.bindings), values: readValues(params.values), words: readNames(params.words) };
    if (isString(params.template)) {
      const template = this.template(params.template);
      return this.put({ ...set, template: template.id, title: template.name, html: await template.read() }, asked);
    }
    if (isString(params.html)) {
      const plain = (isString(params.name) ? params.name : 'Creation').replace(/^.*\//, '').replace(PAGE_NAME, '').trim() || 'Creation';
      const { path, fresh } = await this.hands.place(`${plain}.html`, new Blob([params.html], { type: 'text/html' }));
      const page = nameIn(path);
      if (fresh) {
        this.unkept.add(page);
      }
      return this.put({ ...set, page, title: plain, html: params.html }, asked);
    }
    const path = isString(params.path) ? params.path : isString(params.tag) ? await this.hands.bring(params.tag) : null;
    if (path === null) {
      throw new Error('stage.open needs a template, a path, a tag, or html.');
    }
    if (!PAGE_NAME.test(path)) {
      throw new Error(`${path} is not an HTML page.`);
    }
    const page = nameIn(path);
    return this.put({ ...set, page, title: page.replace(PAGE_NAME, ''), html: new TextDecoder().decode(await this.hands.read(path)) }, asked);
  }

  /**
   * Writes over words of the page on the stage, which opens it again as it was set.
   *
   * @param words The text, by element.
   */
  async write(words: Record<string, string>): Promise<void> {
    const show = this.needShow();
    await this.ready(await this.put({ ...show, words: { ...show.words, ...words } }, true));
  }

  /**
   * Sets what moves the knobs, and where they rest.
   *
   * @param bindings What moves each knob named.
   * @param values Where each knob named rests.
   * @param reset Whether to go back to the page's own first.
   */
  map(bindings: Record<string, Mapping | null>, values: Record<string, number> = {}, reset = false): void {
    const show = this.needShow();
    const names = Object.keys(show.knobs);
    const stranger = [...Object.keys(bindings), ...Object.keys(values)].find((name) => show.driven && !names.includes(name));
    if (stranger !== undefined) {
      throw new Error(`The page has no knob ${stranger}. It has: ${names.join(', ') || 'none'}.`);
    }
    const own = reset ? { ...Object.fromEntries(names.map((name) => [name, null])), ...show.own } : {};
    const rest = reset ? Object.fromEntries(Object.entries(show.knobs).map(([name, knob]) => [name, knob.value])) : {};
    show.bindings = { ...(reset ? {} : show.bindings), ...bindings };
    show.values = { ...(reset ? {} : show.values), ...values };
    this.say({ kind: 'set', values: { ...rest, ...values } });
    this.say({ kind: 'map', bindings: { ...own, ...bindings } });
    this.useTrack();
    this.listen();
    this.resent = true;
    this.hands.changed();
  }

  /** The sounds whose channels something on the stage is moved by, which a track has to have. */
  private needed(show: Show, facts: PieceFacts): Record<string, string[]> {
    const names = facts.sounds.map((sound) => sound.name);
    const channels = Object.values(this.bindings(show)).flatMap((one) => {
      const name = one === null ? null : soundOf(one.from, names);
      const known = one !== null && facts.sounds.some((sound) => sound.name === name && one.from.slice(sound.name.length + 1) in sound.events);
      return name === null || known ? [] : [name];
    });
    return Object.fromEntries([...new Set(channels)].map((name) => [name, [name]]));
  }

  /** A track that serves what is on the stage, and whether it had to be made. */
  private finished(show: Show): Promise<{ track: ControlTrack; made: boolean }> {
    return this.hands.serial(async () => {
      await this.hands.refresh();
      const made = await this.tracks.track(this.needed(show, await this.tracks.facts()));
      this.useTrack();
      return made;
    });
  }

  private async look(params: Record<string, unknown>): Promise<unknown> {
    const show = this.needShow();
    const live = params.live === true;
    if (!live && !isNumber(params.atSec)) {
      throw new Error('stage.look needs atSec, or live: true for the page as it is now.');
    }
    if (!show.ran) {
      throw new Error(this.trouble(show) ?? 'The page is not open.');
    }
    const atSec = Math.min(Math.max(isNumber(params.atSec) ? params.atSec : 0, 0), this.tracks.seconds());
    const width = Math.min(SHOT_MOST, Math.max(64, isNumber(params.width) ? Math.round(params.width) : SHOT_WIDTH));
    const made = live ? false : (await this.finished(show)).made;
    this.shots += 1;
    const id = this.shots;
    const answered = new Promise<{ png: string; width: number; height: number } | { error: string }>((resolve) => {
      this.waiting.set(id, resolve);
      setTimeout(() => {
        this.waiting.delete(id);
        resolve({ error: 'The page did not answer with a picture.' });
      }, SHOT_MS);
    });
    this.heldAt = live ? null : atSec;
    this.easel.size(width);
    this.easel.say({ moodyPace: 1 });
    this.resent = true;
    // Some frames of the room's own, so the page has the moment and its size before it is asked.
    await pause(SETTLE_MS);
    this.easel.say({ moodyShot: id, width });
    const shot = await answered;
    // Read here: the page tells where its knobs stand for the music again as soon as the moment is let go of.
    const [values, now] = [this.meter, this.at];
    this.easel.size(null);
    this.easel.say({ moodyPace: this.pacer.every });
    this.heldAt = null;
    this.resent = true;
    if ('error' in shot) {
      throw new Error(`The stage could not be pictured: ${shot.error}`);
    }
    const taken = live ? Math.max(0, now) : atSec;
    const film = await this.hands.still(taken);
    const path = `/frames/stage-${taken.toFixed(2)}.png`;
    this.hands.put(path, await this.easel.join(shot.png, film));
    return { path, width: shot.width, height: shot.height, made, film: film !== null, atSec: taken, values, errors: show.errors };
  }

  private async pack(params: Record<string, unknown>): Promise<unknown> {
    const show = this.needShow();
    const { track, made } = await this.finished(show);
    const name = (isString(params.name) ? params.name : show.title).replace(/^.*\//, '').replace(PAGE_NAME, '').trim() || 'Creation';
    const sound = params.sound === true ? base64((await this.hands.serial(() => this.hands.finished(null))).bytes) : null;
    const file = new Blob([packedPage(show.html, show.media, await this.scripts(), { track, bindings: this.bindings(show), values: show.values, sound })], { type: 'text/html' });
    const path = `/exports/${name}.html`;
    this.hands.put(path, file);
    return { path, bytes: file.size, seconds: track.seconds, made };
  }

  async answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    switch (method) {
      case 'stage.templates':
        return {
          templates: this.templates.map(({ id, name, line }) => ({ id, name, line })),
          ...(isString(params.id) ? { html: await this.template(params.id).read() } : {}),
        };
      case 'stage.open':
        return this.open(params);
      case 'stage.map':
        this.map(readBindings(params.bindings), readValues(params.values), params.reset === true);
        await pause(150);
        return this.told(this.needShow());
      case 'stage.look':
        return this.look(params);
      case 'stage.info':
        return this.show === null ? { title: null, ...(this.wanted === null ? {} : { waiting: this.unshown() }) } : this.told(this.show);
      case 'stage.export':
        return this.pack(params);
      case 'stage.close':
        this.close();
        return { title: null };
      default:
        throw new Error(`There is no command ${method}.`);
    }
  }

  saved(): Record<string, unknown> | undefined {
    const { show } = this;
    return show === null
      ? this.wanted?.entry
      : {
          ...(show.template === undefined ? { page: show.page ?? '' } : { template: show.template }),
          files: show.files,
          bindings: show.bindings,
          values: show.values,
          ...(Object.keys(show.words).length === 0 ? {} : { words: show.words }),
        };
  }

  async restore(saved: unknown): Promise<void> {
    this.clear();
    this.wanted = null;
    if (!isRecord(saved)) {
      return;
    }
    const wanted: { entry: Record<string, unknown>; why: string | null } = { entry: saved, why: null };
    this.wanted = wanted;
    try {
      await this.bringBack(saved, false);
    } catch (failure) {
      wanted.why = (failure instanceof Error ? failure.message : String(failure)).replace(/\.$/, '');
      throw failure;
    }
  }

  uses(): string[] {
    const { show } = this;
    if (show === null) {
      const { page, files } = this.wanted?.entry ?? {};
      return [...(isString(page) ? [page] : []), ...Object.values(readNames(files)).map(nameIn)];
    }
    for (const page of this.unkept) {
      if (page === show.page) {
        this.unkept.delete(page);
        this.hands.offer(page);
      }
    }
    return [...(show.page === undefined ? [] : [show.page]), ...Object.values(show.files).map(nameIn)];
  }
}
