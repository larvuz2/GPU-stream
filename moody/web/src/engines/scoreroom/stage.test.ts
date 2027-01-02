/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the stage (`stage.ts`) against a stand-in page, piece, and ears, which run under Node
 * with no browser (`npm test -- scoreroom/stage`). A failure throws.
 * @module
 */
import { isRecord } from '../../lib/narrow';
import { analyze } from '../../soundmap/analyzer';
import { posted, readHostMessage, type HostMessage } from '../../soundmap/link';
import { Tracks } from './control';
import type { Marks } from './onStage';
import type { Hands, PieceNow } from './part';
import { passed, readBindings, soundOf, Stage, type EaselPort, type Hearing } from './stage';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}


/** Whether a promise rejects with words that hold these. */
async function refuses(work: Promise<unknown>, words: string): Promise<boolean> {
  return work.then(
    () => false,
    (failure: unknown) => String(failure).includes(words),
  );
}

check(soundOf('Wonder bed.level', ['Wonder bed']) === 'Wonder bed' && soundOf('level', ['level']) === null, 'an address names a sound only ahead of its dot');
let named = '';
try {
  readBindings({ glow: { from: 'level', release: -1 } });
} catch (failure) {
  named = String(failure);
}
check(named.includes('glow'), 'a mapping that is none is refused by its knob');

/** The bell's name, which changes as a person renames it. */
let bell = 'Bell';
const files = new Map<string, Blob>();
const kept: string[] = [];
let revision = '1';
let changes = 0;
const piece: PieceNow = { bpm: 120, barBeats: 4, markers: [{ atSec: 1, name: 'Logo' }], pieceSec: 4, strokes: 2 };
const wav = new Uint8Array(44 + 8000 * 4 * 2);
{
  const view = new DataView(wav.buffer);
  const text = new TextEncoder();
  wav.set(text.encode('RIFF'), 0);
  wav.set(text.encode('WAVEfmt '), 8);
  for (const [at, value] of [[16, 16], [24, 8000], [28, 16000], [40, 64000]] as const) {
    view.setUint32(at, value, true);
  }
  for (const [at, value] of [[20, 1], [22, 1], [32, 2], [34, 16]] as const) {
    view.setUint16(at, value, true);
  }
  wav.set(text.encode('data'), 36);
}
const hands: Hands = {
  tool: (name) =>
    Promise.resolve(
      name === 'list_strokes'
        ? { strokes: [{ soundId: 1, startSec: 0, endSec: 2 }, { soundId: 2, startSec: 1, endSec: 3 }] }
        : name === 'get_sound'
          ? { soundId: 1, name: bell, durationSec: 1, recipe: { notes: [{ atSec: 0.5 }] } }
          : null,
    ),
  sound: () => Promise.reject(new Error('no sounds here')),
  serial: (work) => work(),
  refresh: () => Promise.resolve(),
  piece: () => piece,
  film: () => null,
  still: () => {
    // The music stands elsewhere than the moment pictured.
    speak(posted({ kind: 'meter', values: { glow: 0.9 } }));
    return Promise.resolve(new Blob(['film']));
  },
  revision: () => revision,
  edit: () => 0,
  note: () => undefined,
  read: (path) => {
    const file = files.get(path) ?? files.get(`/files/${path}`);
    return file === undefined ? Promise.reject(new Error(`No ${path}.`)) : file.arrayBuffer().then((bytes) => new Uint8Array(bytes));
  },
  put: (path, file) => {
    files.set(path, file);
  },
  // As the room places a file: the same one under its name once, another under a number.
  place: async (name, file) => {
    for (const path of [`/files/${name}`, `/files/${name.replace('.', '-2.')}`]) {
      const there = files.get(path);
      if (there === undefined || (await there.text()) === (await file.text())) {
        files.set(path, file);
        return { path, fresh: there === undefined };
      }
    }
    throw new Error(`no name is free for ${name}`);
  },
  finished: () => Promise.resolve({ path: '/exports/Tide.wav', bytes: wav, seconds: 4, loudnessLufs: -20, truePeakDb: -3, turnedDownDb: 0 }),
  scoreName: () => 'Tide',
  bring: (tag) => Promise.resolve(`/files/${tag}.html`),
  offer: (name) => {
    kept.push(name);
  },
  changed: () => {
    changes += 1;
  },
};

/** A stand-in page that has one knob, and answers as the kit does. */
const said: HostMessage[] = [];
let shown = '';
let speak: (data: unknown) => void = () => undefined;
let answers = true;
const easel: EaselPort = {
  show: (document, _title, hear) => {
    shown = document;
    speak = hear;
  },
  say: (message) => {
    const asked = isRecord(message) ? message : {};
    if ('moodyShot' in asked) {
      queueMicrotask(() => {
        speak({ moodyStage: 'shot', id: asked.moodyShot, png: 'data:image/png;base64,AAEC', width: 1280, height: 720 });
      });
      return;
    }
    const read = readHostMessage(message);
    if (read !== null) {
      said.push(read);
    }
    if (read?.kind === 'hello' && answers) {
      queueMicrotask(() => {
        speak({ moodyStage: 'here' });
        speak(posted({ kind: 'ready', title: 'Glow', knobs: { glow: { min: 0, max: 1, value: 0.2 } }, bindings: { glow: { from: 'level' } } }));
      });
    }
  },
  size: () => undefined,
  from: 'control.test',
  join: (_page, film) => Promise.resolve(new Blob([film === null ? 'alone' : 'joined'])),
  clear: () => {
    shown = '';
  },
};
let followed: string[] = [];
const hearing: Hearing = {
  follow: (sounds) => {
    followed = sounds.map((sound) => sound.name);
  },
  read: () => ({ channels: { level: 0.5 }, stems: {}, events: [[null, 'kick', 0.1, 1]] }),
  rest: () => {
    followed = [];
  },
};
const tracks = new Tracks(
  hands,
  (ids) => Promise.resolve(ids.map((soundId) => ({ soundId, rate: 8000, channels: [new Float32Array(8000)] }))),
  (channels, rate, options) => Promise.resolve(analyze(channels, rate, options)),
);
const template = { id: 'silk', name: 'Silk', line: 'Folds', read: () => Promise.resolve('<title>Silk</title><h1 id="words" data-stage-words="Words">Silk</h1>') };
/** The page marked as on the stage here, and one that stopped a tab. */
let marked: string | null = null;
let stopping = '';
const markOf = (): string | null => marked;
const marks: Marks = {
  hold: (html) => {
    marked = html;
    return Promise.resolve();
  },
  leave: () => {
    marked = null;
  },
  stopped: (html) => Promise.resolve(html === stopping),
};
const stage = new Stage(hands, tracks, easel, hearing, [template], () => Promise.resolve({ kit: 'KIT', maps: 'MAPS', camera: 'CAMERA', outside: 'OUTSIDE' }), marks);
/** What was said last of a kind. */
const last = <K extends HostMessage['kind']>(kind: K): Extract<HostMessage, { kind: K }> | undefined =>
  said.filter((message): message is Extract<HostMessage, { kind: K }> => message.kind === kind).at(-1);

check(await refuses(stage.answer('stage.map', {}), 'Nothing is on the stage'), 'there is nothing to map before a page is open');
check(await refuses(stage.answer('stage.open', { template: 'gone' }), 'There are: silk'), 'a template that is not there is refused with those that are');

const opened = await stage.answer('stage.open', { template: 'silk', bindings: { glow: { from: 'Bell.level' } } });
check(isRecord(opened) && opened.driven === true && shown.includes('KIT'), 'a page opens with the kit in it and says that it follows');
check(last('hello')?.cues[0]?.name === 'Logo' && last('hello')?.tempo?.bpm === 120, 'it is told the tempo and the cues');
check(followed.join() === 'Bell', 'the sound a knob is moved by is listened to, and no other');

stage.frame({ playing: true, positionSec: 0.45, lengthSec: 4 }, 0);
stage.frame({ playing: true, positionSec: 0.52, lengthSec: 4 }, 70);
const events = last('frame')?.events ?? [];
check(events.some(([sound, kind, at]) => sound === 'Bell' && kind === 'note' && at === 0.5) && events.some(([, kind]) => kind === 'kick'), 'a frame carries what was heard, and the notes passed at their exact second');
stage.frame({ playing: true, positionSec: 3.9, lengthSec: 4 }, 140);
check(last('frame')?.events.every(([, kind]) => kind === 'kick') === true, 'a jump tells no notes it skipped');
const before = said.length;
stage.frame({ playing: false, positionSec: 3.9, lengthSec: 4 }, 150);
stage.frame({ playing: false, positionSec: 3.9, lengthSec: 4 }, 160);
check(said.length === before + 1, 'a page is told once that the music stands still');

await stage.answer('stage.map', { bindings: { glow: null }, values: { glow: 0.7 } });
check(last('map')?.bindings.glow === null && last('set')?.values.glow === 0.7 && followed.length === 0, 'a mapping is replaced without the page being opened again');
check(await refuses(stage.answer('stage.map', { bindings: { size: null } }), 'It has: glow'), 'a knob the page has not is refused');

speak({ moodyStage: 'error', error: 'broke' });
speak(posted({ kind: 'meter', values: { glow: 0.3 } }));
const info = await stage.answer('stage.info', {});
check(isRecord(info) && JSON.stringify(info.errors) === '["broke"]' && stage.view()?.meter.glow === 0.3, 'what the page breaks on is told, and where its knobs stand');

const lost = await stage.answer('stage.map', { bindings: { glow: { from: 'Gong.level' } } });
check(isRecord(lost) && JSON.stringify(lost.unheard) === '["glow: the piece has no sound for Gong.level"]', 'a mapping to a sound that is not there is told');
await stage.answer('stage.map', { bindings: { glow: null } });

const looked = await stage.answer('stage.look', { atSec: 1.25 });
check(isRecord(looked) && looked.path === '/frames/stage-1.25.png' && looked.made === true && last('track')?.track?.title === 'Tide', 'a picture is taken from the finished track, which is made first');
check(isRecord(looked) && isRecord(looked.values) && looked.values.glow === 0.3, 'it answers where the knobs stood in it');
check((await files.get('/frames/stage-1.25.png')?.text()) === 'joined', 'the picture is in the file table, over the frame of the film');
await stage.answer('stage.export', { name: 'Glow.html' });
check((await files.get('/exports/Glow.html')?.text())?.includes('soundmap-control') === true, 'the page is taken away with its track');

await stage.write({ words: 'Satin' });
check(shown.includes('>Satin</h1>') && stage.view()?.words[0]?.text === 'Satin' && stage.view()?.bindings.glow === null, 'its words are written over, and it is moved as it was');
const note: unknown = JSON.parse(JSON.stringify(stage.saved()));
revision = '2';
await stage.restore(undefined);
check(stage.view() === null && shown === '', 'another piece opens with the stage clear');
await stage.restore(note);
check(stage.view()?.bindings.glow === null && shown.includes('>Satin</h1>'), 'a piece brings its page back with what was set');

await stage.answer('stage.open', { html: '<p>mine</p>', name: 'Mine' });
check(files.has('/files/Mine.html') && stage.uses().includes('Mine.html'), 'a page sent as text is a file the piece needs');
check(await refuses(stage.answer('stage.open', { path: '/files/Mine.png' }), 'not an HTML page'), 'a picture is no page');
check(kept.join() === 'Mine.html', 'and the library is asked to keep it');
const second = await stage.answer('stage.open', { html: '<p>mine, changed</p>', name: 'Mine' });
check(isRecord(second) && second.page === 'Mine-2.html' && (await files.get('/files/Mine.html')?.text()) === '<p>mine</p>', 'another page of the name gets one of its own, and the one there stays as it is');
check(stage.uses().join() === 'Mine-2.html' && kept.join() === 'Mine.html,Mine-2.html', 'and is kept beside it');
files.set('/files/Theirs.html', new Blob(['<p>theirs</p>']));
await stage.answer('stage.open', { html: '<p>theirs</p>', name: 'Theirs' });
check(stage.uses().join() === 'Theirs.html' && !kept.includes('Theirs.html'), 'a page that is there already is that page, and is not kept twice');

// What a piece was saved with and cannot be shown is not forgotten by a save.
const entry = { page: 'Later.html', files: { sky: '/files/sky.png' }, bindings: { glow: { from: 'Bell.level' } }, values: {}, depth: 2 };
check(await refuses(stage.restore(entry), 'Later.html'), 'a page that is gone for now says so');
check(stage.view() === null && stage.saved() === entry && stage.uses().join() === 'Later.html,sky.png', 'and is saved again as it was written, with the files it needs');
const gone = await stage.answer('stage.info', {});
check(isRecord(gone) && isRecord(gone.waiting) && gone.waiting.title === 'Later', 'stage.info says what is missing');
files.set('/files/Later.html', new Blob(['<p>later</p>']));
files.set('/files/sky.png', new Blob([new Uint8Array([1])]));
await stage.resume();
check(shown.includes('<p>later</p>') && stage.unshown() === null && stage.view()?.bindings.glow !== null, 'once it is there again it is shown as it was set');
files.delete('/files/Later.html');
check((await refuses(stage.restore(entry), 'Later.html')) && stage.unshown() !== null, 'gone once more');
await stage.answer('stage.close', {});
check(stage.saved() === undefined && stage.unshown() === null, 'and forgotten where someone takes it off');
await stage.restore(entry).catch(() => undefined);
await stage.answer('stage.open', { template: 'silk' });
check(stage.saved()?.template === 'silk' && stage.unshown() === null, 'or opens another');

// A page that stopped everything while it was on the stage is not started again by itself.
const silk = await template.read();
check(markOf() === silk, 'the page on the stage is marked');
await stage.restore(undefined);
check(markOf() === null, 'until the stage is clear');
stopping = silk;
check((await refuses(stage.restore({ template: 'silk' }), 'stopped while it was on the stage')) && stage.view() === null && shown === '', 'a page that stopped everything is not started');
check(stage.unshown()?.title === 'Silk' && stage.saved()?.template === 'silk' && markOf() === null, 'it stays with the piece');
await stage.resume();
check(stage.view()?.title === 'Glow' && stage.unshown() === null && markOf() === silk, 'and is shown where someone asks for it');
await new Promise((resolve) => setTimeout(resolve, 3100));
check(markOf() === silk, 'however long it is there, it stays marked: a page may begin to run without end at any time');
stopping = '';

// What a sound moves, it moves under any name.
await stage.answer('stage.map', { bindings: { glow: { from: 'Bell.level', low: 0.1 } } });
bell = 'Church bell';
revision = 'renamed';
stage.frame({ playing: false, positionSec: 0, lengthSec: 4 }, 1000);
await new Promise((resolve) => setTimeout(resolve, 20));
check(JSON.stringify(stage.view()?.bindings.glow) === '{"from":"Church bell.level","low":0.1}' && last('map')?.bindings.glow?.from === 'Church bell.level', `a mapping follows its sound to another name: ${JSON.stringify(stage.view()?.bindings.glow)}`);
bell = 'Bell';
revision = 'back';

files.set('/files/dot.png', new Blob([new Uint8Array([1])]));
await stage.answer('stage.open', { html: '<img src="dot.png"><img src="gone.png">', name: 'Dot' });
check(shown.includes('src="data:image/png;base64,AQ=="') && shown.includes('src="gone.png"') && stage.uses().includes('dot.png'), 'a picture the page names as lying beside it is found in the project');
answers = false;
await stage.restore({ template: 'silk' });
check(stage.view()?.trouble?.includes('control.test, which did not answer') === true, 'a frame that did not open is told as that, with the host it comes from');
check(await refuses(stage.answer('stage.look', { atSec: 1 }), 'control.test'), 'a page that did not open is not waited for to be pictured');
speak({ moodyStage: 'here' });
check(stage.view()?.trouble?.includes('SoundMap.open') === true, 'a page that runs and does not follow the music is told what to call');
speak(posted({ kind: 'meter', values: {} }));
await stage.answer('stage.close', {});
check(stage.view() === null && changes > 0, 'the stage is cleared');

const sound = { soundId: 1, name: 'Bell', strokes: 1, unknown: 0, events: { note: [[1, 0.5]] as [number, number][] } };
check(JSON.stringify(passed({ tempo: { bpm: 1, offset: 0, meter: 4, confidence: 1 }, bars: [], cues: [], sounds: [sound] }, 0.9, 1)) === '[[null,"note",1,0.5],["Bell","note",1,0.5]]', 'an event is told once, in the frame that reaches it');
