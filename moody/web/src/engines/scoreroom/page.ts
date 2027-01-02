/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The page of the Score Room (`engines/scoreroom/index.html`): it loads the program into its
 * frame, draws the film strip from the room's state (`room.ts`), carries the person's presses to
 * it, keeps the film with the music on every frame drawn (`screen.ts`, `sync.ts`), and speaks
 * with the studio page that frames it (`lib/engineHost.ts`).
 *
 * Framed with `?host=parent` it answers only its parent, on the site's own origin; opened alone
 * it saves and exports by download and picks films from the computer.
 *
 * **What the strip shows** follows what there is (`body[data-layout]`): with no film and nothing
 * painted, the invitation alone (`invite`); with no film otherwise, one row (`row`); with a film,
 * the film beside its controls (`film`). While nothing is painted the last two offer the moods,
 * which paint a whole piece and play it; a painted piece keeps them behind "Change mood".
 *
 * Space plays and stops wherever the focus is, except in a field text is typed in and in the
 * film picker; in the program's frame the program's own Space does the same, which the film
 * follows.
 *
 * **The stage** (`stage.ts`) shows a web creation over the film, or in its place, and is told of the
 * music on every frame drawn; "Moving picture" opens the panel that chooses one and maps the music
 * to it (`mapping.ts`). A page the piece was saved with that was not opened is offered beside what the
 * room says.
 *
 * **The silences** (`silence.ts`) are drawn on the bar, and "Silences" lists them, each with what takes
 * it away.
 *
 * **What is loaded when.** The page's own look and the piece come first. What a moving picture needs
 * (`picturing.ts`) is loaded beside the program, which takes longer; the sounds, the moods, the
 * measuring of loudness, the search for a film's scenes, and the picture of the page, each at its first use.
 *
 * **The frame's height** picks the layout (`page.css`). Under 600 px the controls are one row,
 * what does not fit in it going into "More"; under 300 px only film, play, time, and scenes stay
 * above the music, and the program is put in focus mode with its hand tools below the edge
 * (`programView.ts`).
 * @module
 */
import '@fontsource-variable/inter';
import { ENGINE_NOTICE, studioMessage, type Choice } from '../../lib/engineHost';
import { studioApi } from './bridge';
import type { ScoreRoomApp, ScoreRoomStem } from './contract';
import type { MappingPanel } from './mapping';
import { allMoods, type Mood } from './moods';
import { Offering } from './offering';
import { APP, NOTHING_PAINTED, Room, wordsOf, type Marker, type Outside, type RoomView } from './room';
import { ProgramView } from './programView';
import { Projector } from './screen';
import { Gates, Silences } from './silence';
import type { Stage } from './stage';
import { endOfFilm } from './sync';

/** How long the program is given to load. */
const LOAD_MS = 90_000;
/** How often the frame is looked at for the program. */
const POLL_MS = 100;
/** How often the silences are held to where the music is. */
const GATES_MS = 50;
/** How far an arrow key moves through the film, in seconds. */
const ARROW_SEC = 1;
/** The strip's least height, and the share of the window it may take. */
const STRIP_LEAST = 150;
const STRIP_MOST = 0.7;
/** How far an arrow key moves the split, in pixels. */
const SPLIT_STEP = 24;

/**
 * An element of the page's, checked to be what it is taken for.
 *
 * @param id Its id.
 * @param kind Its class.
 * @returns It.
 * @throws Error where the page has none such.
 */
function byId<T extends HTMLElement>(id: string, kind: new () => T): T {
  const found = document.getElementById(id);
  if (!(found instanceof kind)) {
    throw new Error(`The page has no ${id}.`);
  }
  return found;
}

/**
 * A time as a person reads it.
 *
 * @param seconds Seconds.
 * @returns Minutes and seconds.
 */
function clockText(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds + 0.05));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

const params = new URLSearchParams(location.search);
const version = params.get('v') ?? '';
const hosted = window.parent !== window && params.get('host') === 'parent';

const video = byId('film', HTMLVideoElement);
const program = byId('program', HTMLIFrameElement);
const playButton = byId('play', HTMLButtonElement);
const playWords = byId('play-words', HTMLElement);
const time = byId('time', HTMLElement);
const mute = byId('mute', HTMLButtonElement);
const level = byId('level', HTMLInputElement);
const bar = byId('bar', HTMLElement);
const played = byId('played', HTMLElement);
const ticks = byId('ticks', HTMLElement);
const markerButton = byId('marker', HTMLButtonElement);
const fitButton = byId('fit', HTMLButtonElement);
const deliverButton = byId('deliver', HTMLButtonElement);
const changeButton = byId('change', HTMLButtonElement);
const foldButton = byId('fold', HTMLButtonElement);
const status = byId('status', HTMLElement);
const noFilm = byId('nofilm', HTMLElement);
const strip = byId('strip', HTMLElement);
const split = byId('split', HTMLElement);
const picker = byId('picker', HTMLDialogElement);
const choices = byId('choices', HTMLUListElement);
const pickerWords = byId('picker-words', HTMLElement);
const fileInput = byId('file', HTMLInputElement);
const loading = byId('loading', HTMLElement);
const undoButton = byId('undo', HTMLButtonElement);
const remoodButton = byId('remood', HTMLButtonElement);
const moods = byId('moods', HTMLElement);
const moodRow = byId('mood-row', HTMLUListElement);
const ask = byId('ask', HTMLDialogElement);
const controls = byId('controls', HTMLElement);
const moreRow = byId('more', HTMLElement);
const moreButton = byId('morebtn', HTMLButtonElement);
const moreMenu = byId('moremenu', HTMLElement);
const say = byId('say', HTMLElement);
const fitScenesButton = byId('fitscenes', HTMLButtonElement);
const pictureButton = byId('picture', HTMLButtonElement);
const showPictureButton = byId('showpicture', HTMLButtonElement);
const silencesButton = byId('silences', HTMLButtonElement);
const silenceBox = byId('silence-box', HTMLDialogElement);
const silenceList = byId('silence-list', HTMLUListElement);
const heldBar = byId('held', HTMLElement);
const mapping = byId('mapping', HTMLElement);
const transport = moreRow.parentElement ?? controls;

const projector = new Projector(video);

/**
 * Waits until the frame's program has put its interface on its window.
 *
 * @returns The program.
 * @throws Error where it does not in time.
 */
function programInFrame(): Promise<ScoreRoomApp> {
  return new Promise((resolve, reject) => {
    const started = Date.now();
    const timer = window.setInterval(() => {
      const app = program.contentWindow?.scoreRoomApp;
      if (app !== undefined) {
        window.clearInterval(timer);
        resolve(app);
      } else if (Date.now() - started > LOAD_MS) {
        window.clearInterval(timer);
        reject(new Error('The music program did not load in time.'));
      }
    }, POLL_MS);
  });
}

/**
 * A text this browser keeps for the page. A browser that keeps nothing for a page throws, and the
 * text is then not kept.
 *
 * @param name Which.
 * @returns Its reading and writing.
 */
function kept(name: string): Outside['memory'] {
  const key = `${APP}:${name}`;
  return {
    read: () => {
      try {
        return localStorage.getItem(key);
      } catch {
        return null;
      }
    },
    write: (text) => {
      try {
        localStorage.setItem(key, text);
      } catch {
        // As above.
      }
    },
  };
}

const outside: Outside = {
  hosted,
  post: (message, transfer = []) => {
    if (hosted) {
      window.parent.postMessage(message, location.origin, transfer);
    }
  },
  download: (name, bytes) => {
    const address = URL.createObjectURL(new Blob([bytes]));
    const link = document.createElement('a');
    link.href = address;
    link.download = name;
    link.click();
    window.setTimeout(() => {
      URL.revokeObjectURL(address);
    }, 60_000);
  },
  picture: async () => (await import('./shot')).pictureOfPage(program),
  memory: kept('mood-sounds'),
};

/**
 * Runs what a press asked, saying why where it cannot.
 *
 * @param room The room.
 * @param work What.
 */
function press(room: Room, work: () => Promise<unknown>): void {
  projector.unhush();
  work().then(
    () => {
      room.say(null);
    },
    (failure: unknown) => {
      room.say(wordsOf(failure));
    },
  );
}

/**
 * The length the bar stands for: the film's, else the piece's.
 *
 * @param room The room.
 * @returns Seconds, never zero.
 */
function barSec(room: Room): number {
  const { film, pieceSec } = room.view();
  return film?.seconds ?? (pieceSec > 0 ? pieceSec : 1);
}

/**
 * Draws the scene markers on the bar, each name kept within the room before the next.
 *
 * @param room The room.
 * @param markers The markers.
 */
function drawTicks(room: Room, markers: readonly Marker[]): void {
  const whole = barSec(room);
  const shown = markers.filter((marker) => marker.atSec <= whole + 0.01).sort((one, other) => one.atSec - other.atSec);
  ticks.replaceChildren(
    ...shown.map((marker, index) => {
      const tick = document.createElement('button');
      tick.type = 'button';
      tick.className = 'tick';
      const at = Math.min(1, marker.atSec / whole);
      const until = Math.min(1, (shown[index + 1]?.atSec ?? whole) / whole);
      tick.style.left = `${at * 100}%`;
      tick.style.width = `${Math.max(0, until - at) * 100}%`;
      tick.title = `${marker.name}, ${clockText(marker.atSec)}. Go there.`;
      tick.setAttribute('aria-label', `Go to ${marker.name} at ${clockText(marker.atSec)}`);
      const name = document.createElement('span');
      // The word of "Scene 10" is apart, so that `numberTicks` can drop it.
      const [, word, number] = /^(Scene )(\d+)$/.exec(marker.name) ?? [];
      if (word !== undefined && number !== undefined) {
        const lead = document.createElement('i');
        lead.textContent = word;
        name.className = 'numbered';
        name.append(lead, number);
      } else {
        name.textContent = marker.name;
      }
      tick.append(name);
      tick.addEventListener('pointerdown', (event) => {
        event.stopPropagation();
      });
      tick.addEventListener('click', () => {
        press(room, () => room.seek(marker.atSec));
      });
      return tick;
    }),
  );
  numberTicks();
}

/**
 * Keeps the automatic scene names alike: where any "Scene N" does not fit, all of them are bare
 * numbers. A name someone typed stays, and ends in an ellipsis if it must.
 */
function numberTicks(): void {
  delete ticks.dataset.bare;
  if ([...ticks.querySelectorAll('.numbered')].some((name) => name.scrollWidth > name.clientWidth)) {
    ticks.dataset.bare = '';
  }
}

/** What the silences were last drawn from, so that the list keeps its focus while nothing of it changes. */
let drawnSilences = '';

/**
 * Draws the silences on the bar and in their list.
 *
 * @param room The room.
 * @param silences What holds them.
 */
function drawSilences(room: Room, silences: Silences): void {
  const all = silences.all();
  const whole = barSec(room);
  const now = JSON.stringify([all, whole]);
  if (now === drawnSilences) {
    return;
  }
  drawnSilences = now;
  silencesButton.hidden = all.length === 0;
  silencesButton.textContent = all.length === 1 ? '1 silence' : `${all.length} silences`;
  heldBar.replaceChildren(
    ...all
      .filter(({ fromSec }) => fromSec < whole)
      .map(({ fromSec, toSec }) => {
        const part = document.createElement('i');
        part.style.left = `${(fromSec / whole) * 100}%`;
        part.style.width = `${((Math.min(toSec, whole) - fromSec) / whole) * 100}%`;
        return part;
      }),
  );
  const at = [...silenceList.querySelectorAll('button')].findIndex((button) => button === document.activeElement);
  silenceList.replaceChildren(
    ...all.map(({ fromSec, toSec }) => {
      const item = document.createElement('li');
      const when = `${fromSec.toFixed(2)} s to ${toSec.toFixed(2)} s`;
      const words = document.createElement('span');
      words.textContent = when;
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Remove';
      remove.setAttribute('aria-label', `Remove the silence from ${when}`);
      remove.addEventListener('click', () => {
        press(room, () => silences.answer('silence.remove', { atSec: (fromSec + toSec) / 2 }));
      });
      item.append(words, remove);
      return item;
    }),
  );
  if (all.length === 0) {
    silenceBox.close();
  } else if (at !== -1) {
    // The one pressed is gone, and the next stands in its place.
    silenceList.querySelectorAll('button')[Math.min(at, all.length - 1)]?.focus();
  }
}

/** A frame too short for the whole page, and one so short it only glances at film and music. */
const short = matchMedia('(max-height: 600px)');
const glance = matchMedia('(max-height: 300px)');

/** The quiet buttons in their order, and the order they leave a full row in. */
const quietButtons = [...moreRow.children];
const LEAVE_FIRST = ['change', 'marker', 'silences', 'picture', 'fit', 'remood', 'undo'];

/**
 * In a short frame, puts the status in the row of controls and moves what does not fit there into
 * the "More" menu, so that the row never wraps. In a tall one everything is put back.
 */
function arrangeRow(): void {
  const focused = document.activeElement;
  moreRow.append(...quietButtons);
  moreButton.hidden = true;
  if (short.matches) {
    transport.insertBefore(say, moreRow);
    const cramped = (): boolean => transport.scrollWidth > transport.clientWidth + 1 || status.scrollWidth > status.clientWidth;
    for (const id of glance.matches ? [] : LEAVE_FIRST) {
      const button = byId(id, HTMLButtonElement);
      if (!cramped()) {
        break;
      }
      if (!button.hidden) {
        moreButton.hidden = false;
        moreMenu.prepend(button);
      }
    }
  } else {
    controls.append(say);
  }
  say.hidden = !short.matches && status.textContent === '' && fitScenesButton.hidden && showPictureButton.hidden;
  if (focused instanceof HTMLElement && focused !== document.activeElement) {
    focused.focus();
  }
}

/** Whether the person has started without a film, which puts the invitation away. */
let dismissed = false;
/** Whether "Change mood" has the moods open. */
let choosingMood = false;

/**
 * What the button that hands over the finished sound reads.
 *
 * @param view The room.
 * @returns Its words.
 */
function deliverWords(view: RoomView): string {
  if (view.delivery.state === 'adding') {
    return hosted ? 'Adding…' : 'Making it…';
  }
  if (view.delivery.state === 'failed') {
    return 'Try again';
  }
  return !hosted ? 'Download the music' : view.film === null ? 'Add to project' : 'Add to film';
}

/** Above this share of the height, a film or a picture is taken to stand upright. */
const TALL = 1.2;
/** The shape a picture on the stage has where no film gives it one. */
const STAGE_ASPECT = 16 / 9;

/**
 * Draws the room's state.
 *
 * @param room The room.
 * @param stage What shows a web creation.
 * @param silences What holds the music silent.
 */
function draw(room: Room, stage: Stage, silences: Silences): void {
  const view = room.view();
  const { film, painted, painting } = view;
  const staged = stage.view() !== null;
  const layout = film !== null || staged ? 'film' : painted || dismissed || painting !== null || view.bringing !== null ? 'row' : 'invite';
  document.body.dataset.layout = layout;
  const aspect = film !== null ? film.width / film.height : staged ? STAGE_ASPECT : null;
  document.body.dataset.shape = aspect === null || aspect < TALL ? 'tall' : 'wide';
  if (aspect !== null) {
    document.body.style.setProperty('--aspect', String(aspect));
  }
  video.hidden = film === null;
  noFilm.hidden = layout !== 'invite';
  changeButton.textContent = film === null ? 'Choose a film' : 'Change film';
  level.value = String(Math.round(view.level * 100));
  mute.dataset.off = String(view.level === 0);
  mute.setAttribute('aria-pressed', String(view.level === 0));
  const unfit = film !== null && painted && view.pieceSec > 0 && Math.abs(view.pieceSec - film.seconds) > 0.05;
  fitButton.hidden = !unfit;
  const words = deliverWords(view);
  deliverButton.textContent = words;
  deliverButton.disabled = !painted || view.delivery.state === 'adding' || painting !== null;
  deliverButton.title = !painted ? NOTHING_PAINTED : !hosted ? 'Save the finished music to your computer' : film === null ? 'Keep the finished music in your project' : 'Put the finished music under your film';
  if (painted) {
    deliverButton.removeAttribute('aria-label');
  } else {
    deliverButton.setAttribute('aria-label', `${words}: ${NOTHING_PAINTED}`);
  }
  choosingMood &&= painted;
  moods.hidden = layout === 'invite' || painting !== null || (painted && !choosingMood);
  if (!moods.hidden) {
    offerMoods(room);
  }
  remoodButton.hidden = !painted || painting !== null;
  remoodButton.setAttribute('aria-expanded', String(choosingMood));
  byId('moods-title', HTMLElement).textContent = painted ? 'Paint it again in another mood' : 'Pick a mood to start';
  undoButton.hidden = !view.undo || painting !== null;
  status.textContent = painting ?? (view.bringing !== null ? `Bringing in ${view.bringing}…` : (view.notice ?? view.finding ?? view.delivery.words));
  status.dataset.bad = String(painting === null && (view.notice !== null || view.delivery.state === 'failed'));
  status.dataset.busy = String(painting !== null);
  fitScenesButton.hidden = !view.offer || painting !== null;
  const waiting = stage.unshown();
  showPictureButton.hidden = waiting?.why == null || painting !== null;
  showPictureButton.title = waiting === null ? '' : `Open ${waiting.title}, the picture this piece was saved with`;
  bar.setAttribute('aria-valuemax', String(Math.round(barSec(room))));
  drawTicks(room, view.markers);
  drawSilences(room, silences);
  arrangeRow();
}

/**
 * Asks before a mood paints over what the person painted.
 *
 * @param mood The mood.
 * @returns Whether to go ahead.
 */
function mayReplace(mood: Mood): Promise<boolean> {
  byId('ask-words', HTMLElement).textContent = `Replace what you painted with ${mood.name}? You can undo it.`;
  ask.returnValue = '';
  ask.showModal();
  return new Promise((resolve) => {
    ask.addEventListener(
      'close',
      () => {
        resolve(ask.returnValue === 'replace');
      },
      { once: true },
    );
  });
}

/**
 * Paints a mood and plays it with the film from the start.
 *
 * @param room The room.
 * @param mood The mood.
 */
async function pickMood(room: Room, mood: Mood): Promise<void> {
  const view = room.view();
  if (view.painting !== null) {
    return;
  }
  // A piece a mood left and nobody touched is nobody's work to ask about.
  if (view.painted && !view.undo && !(await mayReplace(mood))) {
    return;
  }
  projector.unhush();
  choosingMood = false;
  room.say(null);
  try {
    await room.wake();
    await room.pause();
    await room.paint(mood.id, null, true);
    await room.seek(0);
    await room.play();
  } catch (failure) {
    room.say(`${mood.name} could not be painted: ${wordsOf(failure)}`);
  }
}

/** What puts the moods in their row, once there is a room to paint them in. */
let moodOffering: Offering<readonly Mood[]> | null = null;

/**
 * Puts the moods in their row, the first time it is shown, or a button there that tries again.
 *
 * @param room The room.
 */
function offerMoods(room: Room): void {
  let said: string | null = null;
  moodOffering ??= new Offering(
    allMoods,
    (all) => {
      if (said !== null && room.view().notice === said) {
        room.say(null);
      }
      fillMoods(room, all);
    },
    (failure) => {
      said = `The moods could not be loaded: ${wordsOf(failure)}`;
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = 'Try again';
      button.addEventListener('click', () => {
        moodOffering?.again();
      });
      item.append(button);
      moodRow.replaceChildren(item);
      room.say(said);
    },
  );
  moodOffering.offer();
}

/** Draws the moods, each a button that paints it. */
function fillMoods(room: Room, all: readonly Mood[]): void {
  moodRow.replaceChildren(
    ...all.map((mood) => {
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.title = mood.line;
      const name = document.createElement('span');
      name.textContent = mood.name;
      const line = document.createElement('span');
      line.className = 'line';
      line.textContent = mood.line;
      button.append(name, line);
      button.addEventListener('click', () => {
        void pickMood(room, mood);
      });
      item.append(button);
      return item;
    }),
  );
}

/** What was last written of the time, so the page changes only when it does. */
let written = '';

/**
 * Keeps film, picture, and music together and the time on screen, once for each frame drawn.
 *
 * @param room The room.
 * @param stage The stage.
 * @param panel Its panel.
 */
function tick(room: Room, stage: Stage, panel: MappingPanel): void {
  const clock = room.clock();
  const view = room.view();
  const film = view.film;
  projector.keep({ playing: clock.playing, positionSec: clock.positionSec });
  stage.frame(clock, performance.now());
  if (!mapping.hidden) {
    panel.meters();
  }
  if (endOfFilm(clock, room.stopAt ?? film?.seconds ?? null, room.stopAt === null && view.loop)) {
    void room.pause().catch(() => {
      // Tried again on the next frame.
    });
  }
  const whole = barSec(room);
  const at = Math.min(clock.positionSec, whole);
  const text = `${clock.playing}|${clockText(at)}|${clockText(whole)}|${(at / whole).toFixed(4)}`;
  if (text !== written) {
    written = text;
    playButton.dataset.playing = String(clock.playing);
    playWords.textContent = clock.playing ? 'Pause' : 'Play';
    time.textContent = `${clockText(at)} / ${clockText(whole)}`;
    played.style.width = `${(at / whole) * 100}%`;
    bar.setAttribute('aria-valuenow', String(Math.round(at)));
    bar.setAttribute('aria-valuetext', `${clockText(at)} of ${clockText(whole)}`);
  }
  window.requestAnimationFrame(() => {
    tick(room, stage, panel);
  });
}

/**
 * How long a video runs and what it looks like, read from its own start.
 *
 * @param choice The library's file.
 * @param card The card to fill in.
 * @param length Where the length is written.
 */
function preview(choice: Choice, card: HTMLElement, length: HTMLElement): void {
  const picture = document.createElement(choice.picture === null ? 'video' : 'img');
  const probe = picture instanceof HTMLVideoElement ? picture : document.createElement('video');
  probe.preload = 'metadata';
  probe.muted = true;
  probe.addEventListener('loadedmetadata', () => {
    if (Number.isFinite(probe.duration)) {
      length.textContent = clockText(probe.duration);
    }
  });
  if (picture instanceof HTMLImageElement) {
    picture.src = choice.picture ?? '';
    picture.alt = '';
    probe.src = choice.url;
  } else {
    // A moment in, since the first frame of many a film is black.
    picture.src = `${choice.url}#t=0.5`;
  }
  card.prepend(picture);
}

/**
 * Fills the picker with the project's videos.
 *
 * @param room The room.
 */
async function openPicker(room: Room): Promise<void> {
  picker.showModal();
  choices.replaceChildren();
  pickerWords.textContent = hosted ? 'Looking in your project…' : '';
  try {
    const found = await room.choices();
    pickerWords.textContent = found.length === 0 && hosted ? 'Your project has no videos yet. You can use one from this device.' : '';
    choices.replaceChildren(
      ...found.map((choice) => {
        const item = document.createElement('li');
        const card = document.createElement('button');
        card.type = 'button';
        card.title = `Use ${choice.title}`;
        const name = document.createElement('span');
        name.className = 'name';
        name.textContent = choice.title;
        const length = document.createElement('span');
        length.className = 'length';
        card.append(name, length);
        preview(choice, card, length);
        card.addEventListener('click', () => {
          picker.close();
          void room.bring(choice);
        });
        item.append(card);
        return item;
      }),
    );
  } catch (failure) {
    pickerWords.textContent = `Your videos could not be read: ${wordsOf(failure)}`;
  }
}

/** Lets the person drag, or arrow, the edge between film and music. */
function splitting(): void {
  const set = (height: number): void => {
    const most = window.innerHeight * STRIP_MOST;
    const taken = Math.round(Math.min(most, Math.max(STRIP_LEAST, height)));
    document.body.style.setProperty('--strip', `${taken}px`);
    split.setAttribute('aria-valuenow', String(taken));
  };
  split.addEventListener('pointerdown', (event) => {
    event.preventDefault();
    split.setPointerCapture(event.pointerId);
    delete document.body.dataset.folded;
  });
  split.addEventListener('pointermove', (event) => {
    if (split.hasPointerCapture(event.pointerId)) {
      set(event.clientY);
    }
  });
  split.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault();
      set(strip.getBoundingClientRect().height + (event.key === 'ArrowUp' ? -SPLIT_STEP : SPLIT_STEP));
    }
  });
}

/**
 * Opens the panel of the stage, or closes it.
 *
 * @param panel The panel.
 * @param open Which.
 */
function openMapping(panel: MappingPanel, open: boolean): void {
  const held = mapping.contains(document.activeElement);
  mapping.hidden = !open;
  pictureButton.setAttribute('aria-expanded', String(open));
  if (open) {
    panel.draw();
    panel.focus();
  } else if (held) {
    (pictureButton.checkVisibility() ? pictureButton : moreButton).focus();
  }
}

/**
 * Wires the page's controls to the room.
 *
 * @param room The room.
 * @param stage The stage.
 * @param panel Its panel.
 * @param silences What holds the music silent.
 */
function wire(room: Room, stage: Stage, panel: MappingPanel, silences: Silences): void {
  pictureButton.addEventListener('click', () => {
    openMapping(panel, mapping.hidden !== false);
  });
  mapping.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      openMapping(panel, false);
    }
  });
  playButton.addEventListener('click', () => {
    press(room, () => room.toggle());
  });
  video.addEventListener('click', () => {
    press(room, () => room.toggle());
  });
  level.addEventListener('input', () => {
    projector.unhush();
    room.setLevel(Number(level.value) / 100);
  });
  let before = 0.6;
  mute.addEventListener('click', () => {
    projector.unhush();
    const now = room.view().level;
    if (now > 0) {
      before = now;
    }
    room.setLevel(now > 0 ? 0 : before);
  });
  markerButton.addEventListener('click', () => {
    press(room, () => room.addMarker());
  });
  fitButton.addEventListener('click', () => {
    press(room, () => room.fit());
  });
  deliverButton.addEventListener('click', () => {
    room.say(null);
    void room.deliver();
  });
  for (const opener of [changeButton, byId('choose', HTMLButtonElement)]) {
    opener.addEventListener('click', () => {
      void openPicker(room);
    });
  }
  byId('without', HTMLButtonElement).addEventListener('click', () => {
    dismissed = true;
    draw(room, stage, silences);
  });
  remoodButton.addEventListener('click', () => {
    choosingMood = !choosingMood;
    draw(room, stage, silences);
  });
  fitScenesButton.addEventListener('click', () => {
    press(room, () => room.fitScenes());
  });
  showPictureButton.addEventListener('click', () => {
    press(room, () => stage.resume());
  });
  silencesButton.addEventListener('click', () => {
    silenceBox.showModal();
  });
  byId('silence-close', HTMLButtonElement).addEventListener('click', () => {
    silenceBox.close();
  });
  moreMenu.addEventListener('click', () => {
    moreMenu.hidePopover();
  });
  moreMenu.addEventListener('toggle', () => {
    const box = moreButton.getBoundingClientRect();
    moreMenu.style.top = `${box.bottom + 4}px`;
    moreMenu.style.right = `${document.documentElement.clientWidth - box.right}px`;
  });
  undoButton.addEventListener('click', () => {
    press(room, async () => {
      await room.pause();
      await room.undo();
    });
  });
  byId('picker-close', HTMLButtonElement).addEventListener('click', () => {
    picker.close();
  });
  byId('device', HTMLButtonElement).addEventListener('click', () => {
    fileInput.click();
  });
  fileInput.addEventListener('change', () => {
    const file = fileInput.files?.[0];
    fileInput.value = '';
    if (file !== undefined) {
      picker.close();
      void room.addFromDevice(file);
    }
  });
  foldButton.addEventListener('click', () => {
    fold(document.body.dataset.folded === undefined);
  });

  // One seek at a time while the bar is dragged, to the last place asked.
  let wanted: number | null = null;
  let seeking = false;
  const seekTo = (atSec: number): void => {
    wanted = atSec;
    if (seeking) {
      return;
    }
    seeking = true;
    void (async (): Promise<void> => {
      try {
        while (wanted !== null) {
          const at: number = wanted;
          wanted = null;
          await room.seek(at);
        }
        room.say(null);
      } catch (failure) {
        room.say(wordsOf(failure));
      } finally {
        seeking = false;
      }
    })();
  };
  const under = (event: PointerEvent): number => {
    const box = bar.getBoundingClientRect();
    return (Math.min(1, Math.max(0, (event.clientX - box.left) / box.width))) * barSec(room);
  };
  bar.addEventListener('pointerdown', (event) => {
    projector.unhush();
    bar.setPointerCapture(event.pointerId);
    seekTo(under(event));
  });
  bar.addEventListener('pointermove', (event) => {
    if (bar.hasPointerCapture(event.pointerId)) {
      seekTo(under(event));
    }
  });
  bar.addEventListener('keydown', (event) => {
    const now = room.clock().positionSec;
    const to = { ArrowLeft: now - ARROW_SEC, ArrowRight: now + ARROW_SEC, Home: 0, End: barSec(room) }[event.key];
    if (to !== undefined) {
      event.preventDefault();
      seekTo(Math.min(barSec(room), Math.max(0, to)));
    }
  });

  const asking = (): boolean => picker.open || ask.open || silenceBox.open;
  const typing = (target: EventTarget | null): boolean =>
    target instanceof HTMLTextAreaElement ||
    target instanceof HTMLSelectElement ||
    (target instanceof HTMLElement && target.isContentEditable) ||
    (target instanceof HTMLInputElement && !['range', 'button', 'checkbox', 'file'].includes(target.type));
  window.addEventListener('keydown', (event) => {
    if (event.code === 'Space' && !asking() && !typing(event.target) && !event.ctrlKey && !event.metaKey && !event.altKey) {
      event.preventDefault();
      if (!event.repeat) {
        press(room, () => room.toggle());
      }
    }
  });
  // A button would be pressed again as Space is let go.
  window.addEventListener('keyup', (event) => {
    if (event.code === 'Space' && !asking() && !typing(event.target)) {
      event.preventDefault();
    }
  });
  splitting();
}

/**
 * Folds the film to one row, or unfolds it.
 *
 * @param folded Which.
 */
function fold(folded: boolean): void {
  if (folded) {
    document.body.dataset.folded = '';
  } else {
    delete document.body.dataset.folded;
  }
  const words = folded ? 'Show the film' : 'Fold the film away';
  foldButton.setAttribute('aria-expanded', String(!folded));
  foldButton.setAttribute('aria-label', words);
  foldButton.title = words;
}

/**
 * Says that the page could not be brought up, here and to the studio.
 *
 * @param error Why.
 */
function failed(error: string): void {
  loading.textContent = `The Score Room could not start in this browser.\n${error}`;
  loading.dataset.failed = 'true';
  outside.post({ type: `${APP}:failed`, error });
}

/** Loads the program, builds the room, and says the page is ready. */
async function start(): Promise<void> {
  program.src = `app/index.html${version === '' ? '' : `?v=${encodeURIComponent(version)}`}`;
  const [app, picturing] = await Promise.all([programInFrame(), import('./picturing')]);
  const room = new Room(app, projector, outside);
  const gates = new Gates(app);
  const silences = room.add((hands) => new Silences(hands, gates));
  setInterval(() => {
    gates.keep();
  }, GATES_MS);
  const apart = async (soundIds: readonly number[]): Promise<ScoreRoomStem[]> => silences.within(await app.renderSounds(soundIds));
  const tracks = room.add((hands) => new picturing.Tracks(hands, apart, picturing.analyzeApart));
  const onStage = new picturing.OnStage(() => localStorage, 'locks' in navigator ? navigator.locks : undefined);
  const stage = room.add((hands) => new picturing.Stage(hands, tracks, new picturing.Easel(byId('easel', HTMLElement)), new picturing.Ears(app, gates), picturing.TEMPLATES, picturing.loadScripts, onStage));
  // A tab that can say it is left, or put behind another, was not stopped by the picture on its stage.
  window.addEventListener('pagehide', () => {
    onStage.behind();
  });
  const follow = (): void => {
    if (document.visibilityState === 'hidden') {
      onStage.behind();
    } else {
      onStage.returned();
    }
  };
  document.addEventListener('visibilitychange', follow);
  follow();
  room.addLate(['sound.', 'chain.'], async (hands) => new (await import('./shelf')).Shelf(hands));
  room.addLate(['score.levels'], async (hands) => new (await import('./levels')).Levels(hands, apart));
  room.addLate(['visuals.'], async (hands) => new (await import('./visuals')).Visuals(hands, app, () => program.contentDocument));
  const panel = new picturing.MappingPanel(mapping, stage, {
    act: (work) => {
      press(room, () => Promise.resolve().then(work));
    },
    close: () => {
      openMapping(panel, false);
    },
    enlarge: () => {
      press(room, () => byId('stage', HTMLElement).requestFullscreen());
    },
  });
  await room.start();
  window.addEventListener('message', (event: MessageEvent<unknown>) => {
    if (!hosted || event.source !== window.parent || event.origin !== location.origin) {
      return;
    }
    const message = studioMessage(APP, event.data);
    if (message !== null) {
      room.hear(message);
    }
  });
  room.subscribe(() => {
    draw(room, stage, silences);
    if (!mapping.hidden) {
      panel.draw();
    }
  });
  wire(room, stage, panel, silences);
  const resized = (): void => {
    arrangeRow();
    numberTicks();
    void programView.fit(glance.matches ? 'glance' : short.matches ? 'short' : 'tall');
  };
  const programView = new ProgramView(app, kept('program-view'));
  window.addEventListener('resize', resized);
  // The row also gets crowded by words that change between draws, as Play becoming Pause does.
  new ResizeObserver(arrangeRow).observe(status);
  draw(room, stage, silences);
  resized();
  tick(room, stage, panel);
  loading.hidden = true;
  // A program that loads itself anew holds nothing of the piece, and the page cannot go on with it.
  program.addEventListener('load', () => {
    const why = 'The music program started over.';
    byId('stopped-why', HTMLElement).textContent = why;
    byId('stopped', HTMLElement).hidden = false;
    outside.post({ type: ENGINE_NOTICE, app: APP, state: 'stopped', error: why });
  });
  window.scoreroom = studioApi(room, app.version);
  outside.post({ type: `${APP}:ready`, appVersion: app.version });
}

byId('stopped-reload', HTMLButtonElement).addEventListener('click', () => {
  location.reload();
});
start().catch((failure: unknown) => {
  failed(wordsOf(failure));
});
