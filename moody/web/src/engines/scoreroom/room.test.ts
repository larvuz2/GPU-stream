/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of the room’s commands, saving, and delivery (`room.ts`, `bridge.ts`), against a stand-in program and film, which run under Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { studioMessage } from '../../lib/engineHost';
import { isNumber, isRecord } from '../../lib/narrow';
import { studioApi } from './bridge';
import type { ScoreRoomApp, ScoreRoomFile } from './contract';
import { MOODS } from './moodBook';
import { fitFor, Room, type Outside, type Screening } from './room';
import { Silences } from './silence';
import { stamped, stampOf } from './stamp';
import { cutWav, readSample, shaped, wavShape } from './wav';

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

/** An empty archive, which the stand-in saves as its project. */
const archive = new Uint8Array(22);
new DataView(archive.buffer).setUint32(0, 0x06054b50, true);

/**
 * A second of 16-bit silence at 1000 frames a second.
 *
 * @returns The WAV.
 */
function wav(): Uint8Array<ArrayBuffer> {
  const header = new Uint8Array(46);
  const view = new DataView(header.buffer);
  header.set(new TextEncoder().encode('RIFF'), 0);
  header.set(new TextEncoder().encode('WAVEfmt '), 8);
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 1000, true);
  view.setUint16(34, 16, true);
  header.set(new TextEncoder().encode('data'), 36);
  view.setUint32(40, 2, true);
  return cutWav(header, 1);
}

const transport = { positionSec: 0, loop: true, bpm: 120, bars: 16, playing: false, markers: [] as { positionSec: number; name: string }[] };
let strokes = 0;
let revision = 1;
const calls: string[] = [];
let lastStrokes: unknown[] = [];
let soundNames: string[] = [];
const library = new Map<number, string>();
const length = (): number => (transport.bars * 240) / transport.bpm;

/** Which piece is open, and the edit that is undone next. */
let piece = 0;
let edit = 0;
/** What the program hands on a file it made, and the sound it renders. */
let handFiles: (files: ScoreRoomFile[]) => void = () => undefined;
let sounding = (): Uint8Array<ArrayBuffer> => wav();

/** How many strokes the next project opened has. */
let opensWith = 0;

const app: ScoreRoomApp = {
  version: '1.0.0',
  call: (name, args) => {
    calls.push(name);
    const given = isRecord(args) ? args : {};
    const value = (key: string): number => (isNumber(given[key]) ? given[key] : 0);
    if (name === 'set_tempo') {
      transport.bpm = value('bpm');
    } else if (name === 'set_length') {
      transport.bars = value('bars');
    } else if (name === 'set_loop') {
      transport.loop = given.enabled === true;
    } else if (name === 'remove_marker') {
      transport.markers = [];
    } else if (name === 'set_marker') {
      transport.markers.push({ positionSec: value('positionSec'), name: String(given.name) });
    } else if (name === 'add_strokes') {
      const painted: unknown[] = Array.isArray(given.strokes) ? given.strokes : [];
      // As the program refuses it: against the length it has, not the one its state tells.
      const times = painted.flatMap((stroke) => (isRecord(stroke) ? [stroke.startSec, stroke.durationSec] : [])).filter(isNumber);
      const past = times.find((sec) => sec > length() + 1e-9);
      if (past !== undefined) {
        return Promise.resolve({ ok: false, error: `${past} is past the end of the loop.` });
      }
      strokes = painted.length;
      lastStrokes = painted.map((stroke, index) => (isRecord(stroke) ? { ...stroke, strokeId: `s${index}` } : stroke));
      revision += 1;
    } else if (name === 'create_sound') {
      const soundId = 2_000_000_000 + calls.length;
      library.set(soundId, String(given.name));
      return Promise.resolve({ ok: true, result: { soundId } });
    } else if (name === 'get_sound') {
      const soundId = isNumber(given.soundId) ? given.soundId : 0;
      const held = library.get(soundId);
      return Promise.resolve(
        held === undefined ? { ok: false, error: 'No such sound.' } : { ok: true, result: { name: held, strokes: 0 } },
      );
    } else if (name === 'list_strokes') {
      return Promise.resolve({ ok: true, result: { strokes: lastStrokes } });
    } else if (name === 'update_strokes') {
      const updates: unknown[] = Array.isArray(given.updates) ? given.updates : [];
      lastStrokes = lastStrokes.map((stroke) => {
        const update = updates.find((one) => isRecord(one) && isRecord(stroke) && one.strokeId === stroke.strokeId);
        return isRecord(stroke) && isRecord(update) ? { ...stroke, ...update } : stroke;
      });
      revision += 1;
    } else if (name === 'delete_sound') {
      library.delete(isNumber(given.soundId) ? given.soundId : 0);
    } else if (name === 'undo') {
      edit -= 1;
      revision += 1;
      return Promise.resolve({ ok: true, result: { undone: 1, strokes } });
    } else if (name === 'new_session') {
      piece += 1;
      strokes = 0;
      revision += 1;
    } else if (name === 'fails') {
      return Promise.resolve({ ok: false, error: 'No such thing.' });
    }
    return Promise.resolve({
      ok: true,
      // The program's state tells the length to four decimals, up as often as down.
      result: { transport: { ...transport, loopLengthSec: Number(length().toFixed(4)) }, timeline: { strokes, sounds: soundNames.map((name) => ({ name })) } },
    });
  },
  tools: () => [{ name: 'get_state', title: 'State', description: '', area: 'session', readOnly: true, input: {} }],
  guide: () => 'The program’s guide.',
  clock: () => ({ playing: transport.playing, positionSec: transport.positionSec, lengthSec: length() }),
  audio: () => 'live',
  revision: () => String(revision),
  onChange: () => () => undefined,
  piece: () => piece,
  edit: () => edit,
  newSession: () => {
    piece += 1;
    strokes = 0;
    revision += 1;
    return Promise.resolve();
  },
  openSession: () => {
    piece += 1;
    strokes = opensWith;
    revision += 1;
    return Promise.resolve();
  },
  saveSession: (name) => Promise.resolve({ name, bytes: new Uint8Array(archive) }),
  addSound: (file) => Promise.resolve({ soundId: 1, name: file.name, seconds: 2 }),
  render: (name) => Promise.resolve({ name, bytes: sounding(), seconds: 1, loudnessLufs: -20, truePeakDb: -3 }),
  renderSounds: () => Promise.resolve([]),
  audioContext: () => null,
  gate: () => null,
  tap: () => null,
  onFiles: (listener) => {
    handFiles = listener;
  },
};

let level = 0;
let shown = false;
/** How long the next film is. */
let filmSec = 24;
const screening: Screening = {
  load: () => {
    shown = true;
    return Promise.resolve({ seconds: filmSec, width: 1080, height: 1920 });
  },
  clear: () => {
    shown = false;
  },
  setLevel: (to) => {
    level = to;
  },
  frame: () => Promise.resolve({ png: new Uint8Array([1]), width: 1, height: 1 }),
  cuts: () => cutting(),
};

/** What the next search of a film's scenes answers. */
let cutting = (): Promise<number[]> => Promise.resolve([]);

const posted: Record<string, unknown>[] = [];
const outside: Outside = {
  hosted: true,
  post: (message) => {
    posted.push(message);
  },
  download: () => undefined,
  picture: () => Promise.resolve({ pngBase64: '', width: 1, height: 1 }),
  memory: {
    read: () => remembered,
    write: (text) => {
      remembered = text;
    },
  },
};
let remembered: string | null = null;
const last = (type: string): Record<string, unknown> | undefined => posted.findLast((message) => message.type === type);

for (const [seconds, bpm] of [[24, 120], [24.733, 96], [7.5, 70], [600, 120], [1.2, 120]] as const) {
  const found = fitFor(seconds, bpm, 4, 256);
  check(Math.abs(found.lengthSec - seconds) < 0.001 + seconds * 0.0001, `a piece fits a film of ${seconds} s`);
  check(found.bpm >= 40 && found.bpm <= 240 && Number.isInteger(found.bars), 'with a tempo and bars the program has');
}
check(fitFor(24, 120, 4, 256).bpm === 120, 'keeping the tempo where it can');

const room = new Room(app, screening, outside);
await room.start();
const api = studioApi(room, '1.0.0');
check(api.info().app === 'scoreroom' && api.info().backend === 'webaudio', 'the interface says what it is');
check(level === 0.6, 'the film’s sound starts at 60%');

globalThis.fetch = () => Promise.resolve(new Response(new Blob(['film'], { type: 'video/mp4' })));
const imported = await api.importUrl('https://example.test/a', 'cut.mp4');
check(imported.paths[0] === '/files/cut.mp4' && imported.errors.length === 0 && shown, 'an imported video is the film');
check(api.files().some((file) => file.path === '/files/cut.mp4' && file.size === 4), 'and is in the file table');
check(Math.abs(length() - 24) < 0.01 && !transport.loop, 'an empty piece is fitted to it, and its loop turned off');
check(last('scoreroom:dirty')?.dirty === true && (await api.docInspect()).dirty, 'which is a change to save');

for (const body of ['one', 'two']) {
  globalThis.fetch = () => Promise.resolve(new Response(new Blob([body])));
  const page = await api.importUrl('https://example.test/p', 'orbit.html');
  const replaced = page.items[0]?.replaced === true;
  check(page.paths[0] === '/files/orbit.html' && new TextDecoder().decode(await api.readFile('/files/orbit.html')) === body && replaced === (body === 'two'), 'a page brought in again takes the place of the one before, and says so');
  const picture = await api.importUrl('https://example.test/p', 'a.png');
  check(body === 'one' ? picture.items[0]?.renamed === undefined : picture.paths[0] === '/files/a-2.png' && String(picture.items[0]?.renamed).includes('/files/a-2.png'), 'another picture of the same name says what it is called');
}

const saved = await api.request('engine.execute', { command: 'file.saveAs', params: { path: '/projects/My film.ambient' } });
check(isRecord(saved) && saved.path === '/projects/My film.ambient', 'Save As saves under the path’s name');
const handed = last('scoreroom:save');
check(handed?.name === 'My film.ambient' && handed.saveAs === true && handed.bytes instanceof ArrayBuffer, 'and hands the studio the project');
check(handed?.bytes instanceof ArrayBuffer && stampOf(new Uint8Array(handed.bytes))?.film === 'cut.mp4', 'which names its film');
check(last('scoreroom:dirty')?.dirty === false && (await api.docInspect()).path === '/projects/My film.ambient', 'and leaves nothing unsaved');
revision += 1;
check((await api.docInspect()).dirty, 'a change the program has not told of yet counts as one');
revision -= 1;
check(!(await api.docInspect()).dirty, 'and none once it is undone');

await api.request('film.sound', { level: 0.2 });
check(level === 0.2 && last('scoreroom:dirty')?.dirty === true, 'the film’s level alone is a change to save');
await api.request('film.scenes', { scenes: [{ atSec: 30, name: 'late' }, { atSec: 8, name: 'The sea' }] });
const info = await api.request('film.info');
check(isRecord(info) && JSON.stringify(info.markers) === '[{"atSec":8,"name":"The sea"}]', 'scenes past the piece are left out');

const rendered = await api.request('score.render', {});
check(isRecord(rendered) && rendered.path === '/exports/Score for cut.wav' && rendered.seconds === 24, 'a score is as long as the film');
check(wavShape(await api.readFile('/exports/Score for cut.wav')).frames === 24_000, 'to the frame');

await room.deliver();
check(room.view().delivery.state === 'failed' && room.view().delivery.words.includes('Paint some music first'), 'nothing painted, nothing to add');
strokes = 1;
revision += 1;
const delivering = room.deliver();
while (last('scoreroom:deliver') === undefined) {
  await new Promise((resolve) => setTimeout(resolve, 5));
}
const delivery = studioMessage('scoreroom', { type: 'scoreroom:delivered', name: 'Score for cut.wav', tag: '@score', error: null });
const asked = last('scoreroom:deliver');
check(asked?.under === 'cut.mp4' && asked.seconds === 24, 'Add to film hands the studio the sound and the film’s name');
check(room.view().delivery.state === 'adding', 'and says it is adding');
check(delivery !== null, 'the studio’s answer is read');
if (delivery !== null) {
  room.hear(delivery);
}
await delivering;
check(room.view().delivery.words.includes('laying it under your film'), 'then says what Moody does');

// Reopened: the media first, then the project, whose note names the film and its level.
const reopened = new Room(app, screening, outside);
await reopened.start();
await reopened.open('cut.mp4', new TextEncoder().encode('film'));
await reopened.open('My film.ambient', stamped(archive, { film: 'cut.mp4', level: 0.35 }));
check(reopened.view().film?.name === 'cut.mp4' && level === 0.35 && !reopened.view().dirty, 'a reopened project has its film and level, saved');
const without = new Room(app, screening, outside);
await without.start();
await without.open('My film.ambient', stamped(archive, { film: 'gone.mp4', level: 0.35 }));
check(without.view().film === null && without.view().notice !== null, 'a film that is gone does not keep the piece from opening');
await without.save();
const kept = last('scoreroom:save')?.bytes;
check(kept instanceof ArrayBuffer && stampOf(new Uint8Array(kept))?.film === 'gone.mp4', 'and is not forgotten by a save');

let message = '';
await api.request('fails').catch((failure: unknown) => {
  message = failure instanceof Error ? failure.message : '';
});
check(message === 'No such thing.', 'a command refused rejects with the program’s words');
const listed = await api.request('engine.commands', { area: 'file' });
check(isRecord(listed) && JSON.stringify(listed.commands).includes('file.saveAs'), 'Save and Save As are listed');
check(String(await api.request('engine.guide')).includes('The program’s guide.'), 'the guide has the program’s own');

// What a save says it uses: the film, and the files of the sounds painted.
const using = new Room(app, screening, outside);
await using.start();
await using.open('old.mp4', new TextEncoder().encode('old'));
await using.open('ping.wav', new TextEncoder().encode('ping'));
await using.open('unused.wav', new TextEncoder().encode('unused'));
await using.open('new.mp4', new TextEncoder().encode('newer'));
soundNames = ['ping.wav', 'A made sound'];
await using.save();
check(JSON.stringify(last('scoreroom:save')?.uses) === '["new.mp4","ping.wav"]', 'a save names the film and the sounds painted');
soundNames = [];
check(last('scoreroom:save')?.saveAs === true, 'and that it is the project’s document from then on, also where it never had a name');

// What a saved piece uses and the library does not have is said, and asked for until it has it.
const keeper = new Room(app, screening, outside);
let usesPage = true;
const lent = keeper.add((hands) => ({ name: 'page', commands: [], answer: () => Promise.resolve(null), uses: () => (usesPage ? ['Creation.html'] : []), lend: () => hands })).lend();
await keeper.start();
lent.put('/files/Creation.html', new Blob(['<p>one</p>']));
lent.offer('Creation.html');
const adds = (): number => posted.filter((one) => one.type === 'scoreroom:add' && one.name === 'Creation.html').length;
/** Has the studio answer what it was asked to keep. */
const keepAnswer = (name: string, error: string | null): void => {
  const said = studioMessage('scoreroom', { type: 'scoreroom:brought', added: true, tag: null, name, error });
  if (said !== null) {
    keeper.hear(said);
  }
};
check(adds() === 0, 'a page is asked to be kept once a saved piece uses it');
const first = keeper.save();
while (adds() === 0) {
  await new Promise((resolve) => setTimeout(resolve, 5));
}
keepAnswer('Creation.html', 'The library is full.');
const lacking = await first;
check(JSON.stringify(lacking.notKept) === '[{"file":"Creation.html","why":"The library is full."}]' && keeper.view().notice?.includes('Creation.html') === true, `a save says what the library did not take: ${JSON.stringify(lacking)}`);
const slow = await keeper.request('file.save');
check(adds() === 2 && JSON.stringify(slow).includes('on its way'), `the next save asks again, and waits no longer than a moment: ${JSON.stringify(slow)}`);
await keeper.save();
check(adds() === 2, 'what is on its way is not asked for twice');
keepAnswer('Creation.html', null);
check((await keeper.save()).notKept === undefined && adds() === 2, 'what the studio has is not asked for again');
usesPage = false;
lent.offer('Creation.html');
check((await keeper.save()).notKept === undefined && adds() === 2, 'nor is a page the piece does not use');
await keeper.addFromDevice(new File(['film'], 'mine.mp4', { type: 'video/mp4' }));
keepAnswer('mine.mp4', 'The library is full.');
await Promise.all([keeper.save(), new Promise((resolve) => setTimeout(resolve, 5))]);
check(posted.filter((one) => one.type === 'scoreroom:add' && one.name === 'mine.mp4').length === 2, 'a film from the person’s computer is asked for again too');
keeper.clearFilm().catch(() => undefined);

// Moods.
strokes = 0;
const painter = new Room(app, screening, outside);
await painter.start();
await painter.importUrl('https://example.test/a', 'film.mp4');
const painted = await painter.request('mood.paint', { mood: 'wonder', scenes: [{ atSec: 5, name: 'Door' }] });
check(isRecord(painted) && Array.isArray(painted.sounds) && painted.sounds.length >= 3 && painted.strokes === lastStrokes.length, 'a mood answers its sounds and strokes');
check(isRecord(painted) && isNumber(painted.seconds) && Math.abs(painted.seconds - 24) < 0.01, 'over the whole film');
const ends = lastStrokes.map((stroke) => (isRecord(stroke) && isNumber(stroke.startSec) && isNumber(stroke.durationSec) ? stroke.startSec + stroke.durationSec : 0));
check(Math.abs(Math.max(...ends) - 24) < 0.01, 'its last strokes end with the film');
check(lastStrokes.some((stroke) => isRecord(stroke) && stroke.startSec === 5), 'its first turn takes the scene given');
check(transport.markers.length === 1 && painter.view().undo && painter.view().painted, 'the scene is marked, and the painting can be undone');
const short: string[] = [];
for (const seconds of [6.04, 15.015, 24, 29.97, 30.03, 45.064333, 59.96, 61.5, 89.99, 121.3]) {
  filmSec = seconds;
  await painter.importUrl('https://example.test/a', `film ${seconds}.mp4`);
  for (const mood of MOODS) {
    await painter.request('mood.paint', { mood: mood.id, replace: true, scenes: [] }).catch((failure: unknown) => {
      short.push(`${mood.id} on ${seconds} s: ${failure instanceof Error ? failure.message : ''}`);
    });
  }
}
check(short.length === 0, `every mood paints on a film of any length: ${short.join('; ')}`);
filmSec = 24;
await painter.importUrl('https://example.test/a', 'film.mp4');
await painter.request('mood.paint', { mood: 'wonder', replace: true });
let refused = '';
await painter.request('mood.paint', { mood: 'grief' }).catch((failure: unknown) => {
  refused = failure instanceof Error ? failure.message : '';
});
check(refused.includes('replace: true') && strokes === lastStrokes.length, 'something painted is not painted over unasked');
await painter.request('mood.paint', { mood: 'grief', replace: true });
opensWith = 9;
await painter.undo();
check(strokes === 9 && !painter.view().undo, 'undo opens the piece as it stood');
opensWith = 0;

const ran = await painter.request('engine.run', { steps: [{ call: 'create_sound', args: { name: 'a' }, as: 'a' }, { call: 'add_strokes', args: { strokes: [{ soundId: '$a' }] } }] });
check(isRecord(ran) && ran.done === 2 && isRecord(lastStrokes[0]) && isNumber(lastStrokes[0].soundId), 'engine.run puts kept ids where they are named');
let stopped = '';
await painter.request('engine.run', { steps: [{ call: 'film.stop' }, { call: 'fails' }, { call: 'film.stop' }] }).catch((failure: unknown) => {
  stopped = failure instanceof Error ? failure.message : '';
});
check(stopped === 'Step 2 of 3 (fails) failed: No such thing. The 1 before it was done.', 'and stops at the first failure, saying which and why');

// The sounds a mood made go when another is painted over it, but not one changed since.
library.clear();
remembered = null;
strokes = 0;
const tidy = new Room(app, screening, outside);
await tidy.start();
await tidy.request('mood.paint', { mood: 'wonder' });
const [changed = 0, ...untouched] = [...library.keys()];
library.set(changed, 'Mine now');
await tidy.request('mood.paint', { mood: 'grief', replace: true });
check(library.has(changed) && untouched.every((soundId) => !library.has(soundId)), 'the last mood’s untouched sounds are forgotten');
check(JSON.stringify(remembered).includes(String([...library.keys()].at(-1))), 'and the new ones are remembered');

// The film's scenes are found and marked, and a mood uses them.
const settled = (): Promise<void> => new Promise((resolve) => setTimeout(resolve, 30));
transport.markers = [];
strokes = 0;
cutting = () => Promise.resolve([5, 11, 17]);
const looking = new Room(app, screening, outside);
await looking.start();
await looking.importUrl('https://example.test/a', 'film.mp4');
await settled();
check(looking.view().markers.map((marker) => marker.name).join() === 'Scene 1,Scene 2,Scene 3,Scene 4', 'a film put on is marked');
check(looking.view().finding === 'Found 4 scenes', 'and the page says how many');
cutting = () => Promise.resolve([9]);
await looking.importUrl('https://example.test/a', 'other.mp4');
await settled();
check(looking.view().markers.length === 2, 'another film’s scenes take the place of those found before');
await looking.scenes([{ atSec: 2, name: 'Mine' }]);
await looking.importUrl('https://example.test/a', 'third.mp4');
await settled();
check(looking.view().markers.map((marker) => marker.name).join() === 'Mine', 'but not of markers someone placed');

transport.markers = [];
let answer: (cuts: number[]) => void = () => undefined;
cutting = () =>
  new Promise((resolve) => {
    answer = resolve;
  });
await looking.importUrl('https://example.test/a', 'fourth.mp4');
const waiting = looking.request('mood.paint', { mood: 'wonder', replace: true });
await settled();
answer([6.5, 13, 19]);
await waiting;
await settled();
check(looking.view().markers.length === 4 && lastStrokes.some((stroke) => isRecord(stroke) && stroke.startSec === 6.5), 'a mood pressed meanwhile waits for the scenes');
const told = await looking.request('film.scenes.find');
check(isRecord(told) && Array.isArray(told.scenes) && told.scenes.length === 4, 'film.scenes.find answers them');

// A mood pressed before the scenes are found does not wait for them; it is fitted to them later.
const startsAt = (atSec: number): boolean => lastStrokes.some((stroke) => isRecord(stroke) && stroke.startSec === atSec);

/**
 * Paints wonder over a film whose search is still running.
 *
 * @param name The film's name, a new one for each search.
 * @returns The room, and how long the painting took.
 */
async function early(name: string): Promise<{ room: Room; tookMs: number }> {
  cutting = () =>
    new Promise((resolve) => {
      answer = resolve;
    });
  transport.markers = [];
  transport.playing = false;
  strokes = 0;
  const hurried = new Room(app, screening, outside);
  await hurried.start();
  await hurried.importUrl('https://example.test/a', name);
  const from = performance.now();
  await hurried.paint('wonder', null, true);
  return { room: hurried, tookMs: performance.now() - from };
}

const idle = await early('idle.mp4');
check(idle.tookMs >= 1900 && idle.tookMs < 3000 && strokes > 0 && !startsAt(6.5), 'a press waits 2 s, then paints on the mood’s own turns');
answer([6.5, 13, 19]);
await settled();
check(startsAt(6.5) && !idle.room.view().offer, 'with nothing playing it is fitted to the scenes when they are found');
check(idle.room.view().finding === 'Found 4 scenes' && idle.room.view().undo, 'and says so, undo still standing');
opensWith = 3;
await idle.room.undo();
check(strokes === 3, 'undo goes to the piece before the mood');
opensWith = 0;

const playing = await early('playing.mp4');
transport.playing = true;
const heard = JSON.stringify(lastStrokes);
answer([6.5, 13, 19]);
await settled();
check(JSON.stringify(lastStrokes) === heard && playing.room.view().offer, 'what is playing is not changed, only offered');
check(playing.room.view().finding === 'Found 4 scenes' && playing.room.view().markers.length === 4, 'with the scenes marked and counted');
await playing.room.fitScenes();
check(startsAt(6.5) && !playing.room.view().offer && playing.room.view().undo, 'the press fits it, and undo still goes past the unfitted piece');
transport.playing = false;

const edited = await early('edited.mp4');
revision += 1;
const mine = JSON.stringify(lastStrokes);
answer([6.5, 13, 19]);
await settled();
check(JSON.stringify(lastStrokes) === mine && edited.room.view().offer && !edited.room.view().undo, 'a piece changed by hand is left alone, the fit offered');
await edited.room.fitScenes();
check(startsAt(6.5) && !edited.room.view().undo, 'and fitted on a press, with no undo over the change');

cutting = () =>
  new Promise((resolve) => {
    setTimeout(() => {
      resolve([6.5, 13, 19]);
    }, 2500);
  });
transport.markers = [];
strokes = 0;
const patient = new Room(app, screening, outside);
await patient.start();
await patient.importUrl('https://example.test/a', 'agent.mp4');
await patient.request('mood.paint', { mood: 'wonder' });
check(startsAt(6.5) && !patient.view().offer, 'the agent’s call waits for the scenes, and answers with the music fitted');

// A silence belongs to the piece it was set in.
transport.markers = [];
strokes = 0;
cutting = () => Promise.resolve([]);
const quiet = new Room(app, screening, outside);
const silences = quiet.add((hands) => new Silences(hands, { hold: () => undefined }));
await quiet.start();
await quiet.request('mood.paint', { mood: 'wonder' });
const hush = { fromSec: 4, toSec: 5, resume: true };
await quiet.request('silence.add', hush);
await quiet.request('mood.paint', { mood: 'grief', replace: true });
check(silences.all().length === 0, 'a fresh piece begins without the silences of the one before');
await quiet.undo();
check(silences.all().length === 1, 'and undo brings them back with that one');
await quiet.request('new_session');
check(silences.all().length === 0, 'the program’s own new session begins without them too');
strokes = 4;
await quiet.request('silence.add', hush);
piece += 1;
strokes = 0;
await quiet.request('film.info');
check(silences.all().length === 0, 'and so does its New button');

// Undo takes back the silence where that was the last change, and no work before it.
edit = 7;
await quiet.request('silence.add', hush);
const back = await quiet.request('undo');
check(edit === 7 && silences.all().length === 0 && isRecord(back) && back.undone === 1, 'undo takes back the silence, and not the edit before it');
await quiet.request('redo');
check(silences.all().length === 1, 'redo sets it again');
const two = await quiet.request('undo', { steps: 2 });
check(edit === 6 && silences.all().length === 0 && isRecord(two) && two.undone === 2, 'two steps are the silence and the edit');

// A part of commands alone is made once one of them is asked for.
let made = 0;
quiet.addLate(['echo.'], () => {
  made += 1;
  return Promise.resolve({ name: 'echo', commands: [{ name: 'echo.say', title: 'Say', description: '', area: 'page', readOnly: true, input: {} }], answer: (method) => Promise.resolve({ method }) });
});
await quiet.request('film.info');
check(made === 0, 'nothing of it is loaded before');
const said = await quiet.request('echo.say');
const named = await quiet.request('engine.commands', { query: 'echo' });
check(isRecord(said) && said.method === 'echo.say' && made === 1 && JSON.stringify(named).includes('echo.say'), 'then it answers, and is listed among the commands');

// One that does not load takes none of the others with it.
let reached = false;
quiet.addLate(['far.'], () =>
  reached
    ? Promise.resolve({ name: 'far', commands: [{ name: 'far.go', title: 'Go', description: '', area: 'page', readOnly: true, input: {} }], answer: () => Promise.resolve(null) })
    : Promise.reject(new Error('no connection')),
);
const some = JSON.stringify(await quiet.request('engine.commands'));
check(some.includes('silence.add') && some.includes('echo.say') && some.includes('"notLoaded":[{"id":"far.*","why":"It could not be loaded: no connection.'), 'what loaded is listed, and what did not is named');
const both = JSON.stringify(await quiet.request('engine.describe', { names: ['silence.add', 'film.info', 'far.go'] }));
check(both.includes('Hold a silence') && both.includes('"notLoaded":[{"id":"far.go"'), 'the others are described all the same');
reached = true;
check(!JSON.stringify(await quiet.request('engine.describe', { names: ['far.go'] })).includes('notLoaded'), 'and the next asking tries it again');

// An export of the piece holds them; a take, or a channel's settings, is another file.
await quiet.request('silence.add', { fromSec: 0.2, toSec: 0.6, resume: true });
/** A steady sound, as loud as 16 bits go but for a third of a dB. */
const steady = (seconds: number): Uint8Array<ArrayBuffer> => {
  const bytes = cutWav(wav(), seconds);
  const view = new DataView(bytes.buffer);
  for (let at = wavShape(bytes).dataAt; at < bytes.length; at += 2) {
    view.setInt16(at, 31500, true);
  }
  return bytes;
};
const levelAt = (bytes: Uint8Array<ArrayBuffer>, atSec: number): number => readSample(new DataView(bytes.buffer, bytes.byteOffset), wavShape(bytes).dataAt + Math.round(atSec * 1000) * 2, 2);
handFiles([{ name: 'take.wav', bytes: steady(1) }, { name: 'piece.wav', bytes: steady(1), piece: { passes: 1, shape: 'one-shot' } }]);
check(levelAt(await quiet.readFile('/exports/take.wav'), 0.4) === 31500, 'a take is left as it was recorded');
check(levelAt(await quiet.readFile('/exports/piece.wav'), 0.4) === 0, 'an export is silent where the piece is');

// What is measured and turned down is what is written.
sounding = () => shaped(steady(32), (atSec) => (atSec > 0.3 && atSec < 0.5 ? 1 : 0.1));
const soft = await quiet.request('score.render', {});
check(isRecord(soft) && isNumber(soft.truePeakDb) && soft.truePeakDb < -18 && soft.turnedDownDb === 0, `a peak that a silence takes away turns nothing down: ${JSON.stringify(soft)}`);
await quiet.request('silence.remove');
const held = await quiet.request('score.render', {});
check(isRecord(held) && isNumber(held.truePeakDb) && Math.abs(held.truePeakDb + 1.5) < 0.11 && isNumber(held.turnedDownDb) && held.turnedDownDb > 1, `one that is written does, and the answer says how far: ${JSON.stringify(held)}`);

// A piece saved before there was a most for its peak sounds as it did.
const notes = { strange: { deep: [1, 2] } };
await quiet.open('Old.ambient', stamped(archive, { film: null, level: 1, parts: notes }));
const old = await quiet.request('score.render', {});
check(isRecord(old) && old.turnedDownDb === 0 && isNumber(old.truePeakDb) && old.truePeakDb > -1, `an earlier piece is rendered as it is mixed: ${JSON.stringify(old)}`);
const asks = await quiet.request('score.render', { truePeakDb: -3 });
check(isRecord(asks) && isNumber(asks.truePeakDb) && Math.abs(asks.truePeakDb + 3) < 0.11, 'and held where that is asked');
await quiet.save();
const again = last('scoreroom:save')?.bytes;
const stamp = again instanceof ArrayBuffer ? stampOf(new Uint8Array(again)) : null;
check(stamp !== null && stamp.truePeak === undefined && JSON.stringify(stamp.parts) === JSON.stringify(notes), 'a save changes neither that, nor what a part this page does not have keeps');
await quiet.request('mood.paint', { mood: 'wonder', replace: true });
await quiet.save();
const fresh = last('scoreroom:save')?.bytes;
check(fresh instanceof ArrayBuffer && stampOf(new Uint8Array(fresh))?.truePeak === -1.5, 'a piece begun here says what it is held to');
