/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * `window.scoreRoomApp`: the program as the Moody page around it reaches it (`contract.ts`).
 *
 * The build aliases the program's `@/agent/webmcp` to this module, so where the program opens its
 * doors to outside agents it opens this one instead, and hands it the live page: the same host every
 * command acts on. Commands go through the program's own runner, so they are checked, undone, and
 * shown like the person's own.
 *
 * Session files and renders run one at a time, since each takes the file the program writes.
 * The timeline is watched a few times a second, and the piece as it changes: a press of play or a
 * jump of the playhead has no event to follow.
 * @module
 */
import type { AgentHost } from '@/agent/host';
import { agentGuide } from '@/agent/guide';
import { runTool } from '@/agent/run';
import type { ToolOutcome } from '@/agent/tool';
import { AGENT_TOOLS } from '@/agent/tools';
import { audioExtension } from '@/audio/audio-file';
import { renderBounce } from '@/audio/bounce';
import { pieceSecOf } from '@/audio/loop-brace';
import { LOOP_LENGTH_SEC } from '@/pages/live/timeline-model';
import { sessionFileName } from '@/pages/live/session-file';

import type { ScoreRoomApp, ScoreRoomClock, ScoreRoomFile, ScoreRoomGate, ScoreRoomReply, ScoreRoomStem, ScoreRoomTool } from './contract';
import { collecting, offerSession, savedSession, setFileHandler } from './files';
import { addLocalFiles } from './local-folders-tap';
import { notOffered, offered, roomGuide, withoutElsewhere } from './words';

/** How often the timeline is looked at, in milliseconds. */
const WATCH_MS = 250;

/** How far, in seconds, a playing playhead may stray from where the clock puts it before it was moved. */
const JUMP_SEC = 0.35;

/** How long a sound taken in may take to show among the local sounds. */
const ADD_MS = 10_000;

/** How long a render waits for the piece's sounds to be read. */
const LOAD_MS = 60_000;

/** How long a sound rendered by itself may ring after its last stroke, in seconds. */
const STEM_TAIL_SEC = 6;

/** The most sounds one read of the list answers with. */
const LIST_PAGE = 200;

/** The build's version, which the build writes in from the catalog's. */
declare const __SCORE_ROOM_VERSION__: string;

/** An answer object of the program's, or `null` for anything else. */
function record(value: unknown): Record<string, unknown> | null {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    ? Object.fromEntries(Object.entries(value))
    : null;
}

/** A command's arguments with the choices the Score Room has no part in refused. */
function refusal(name: string, args: unknown): string | null {
  const given = record(args);
  if (!offered(name)) {
    return notOffered(name);
  }
  if (name === 'export_audio' && given?.format !== undefined && given.format !== 'wav') {
    return 'The Score Room exports WAV files only.';
  }
  if (name === 'show_visuals' && given?.screen !== undefined) {
    return 'The Score Room has no second window for the picture.';
  }
  return null;
}

/** An answer without what speaks of the desktop app, its updates, and the other copies of the program. */
function ours(name: string, result: unknown): unknown {
  const answer = record(result);
  if (answer === null) {
    return result;
  }
  delete answer.desktopApp;
  delete answer.appUpdate;
  delete answer.station;
  if (name === 'find_tools' && Array.isArray(answer.tools)) {
    answer.tools = answer.tools.filter((tool: unknown) => offered(String(record(tool)?.name)));
  }
  if (name === 'find_tools' && Array.isArray(answer.areas)) {
    answer.areas = answer.areas.map((area: unknown) => {
      const listed = record(area);
      const tools = listed?.tools;
      return Array.isArray(tools)
        ? { ...listed, tools: tools.filter((line: unknown) => offered(String(line).split(':')[0] ?? '')) }
        : area;
    });
  }
  if (name === 'export_audio') {
    delete answer.where;
  }
  return answer;
}

/** The commands as the Score Room lists them. */
function listTools(): ScoreRoomTool[] {
  return AGENT_TOOLS.filter((tool) => offered(tool.name)).map((tool) => {
    let input: unknown = tool.input;
    if (tool.name === 'export_audio') {
      const properties = { ...tool.input.properties, format: { type: 'string', enum: ['wav'], description: 'The file to write.' } };
      input = { ...tool.input, properties };
    }
    return {
      name: tool.name,
      title: tool.title,
      description: withoutElsewhere(tool.description),
      area: tool.area,
      readOnly: tool.readOnly === true,
      input,
    };
  });
}

/** How long a WAV file runs, read from its header; 0 for bytes that are not one. */
function wavSeconds(bytes: Uint8Array): number {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let perSecond = 0;
  for (let at = 12; at + 8 <= bytes.byteLength; ) {
    const id = String.fromCharCode(...bytes.subarray(at, at + 4));
    const size = view.getUint32(at + 4, true);
    if (id === 'fmt ') {
      perSecond = view.getUint32(at + 16, true);
    } else if (id === 'data') {
      return perSecond > 0 ? size / perSecond : 0;
    }
    at += 8 + size + (size % 2);
  }
  return 0;
}

/** Waits until a condition holds, looking again after each look of the program's. */
async function until<T>(look: () => Promise<T | null>, ms: number, what: string): Promise<T> {
  const end = performance.now() + ms;
  for (;;) {
    const found = await look();
    if (found !== null) {
      return found;
    }
    if (performance.now() > end) {
      throw new Error(what);
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
}

/**
 * Runs an export once the piece's sounds are there: the program refuses one while a sound just
 * painted, taken in, or opened is still being read.
 */
async function loaded<T>(work: () => Promise<T>): Promise<T> {
  const end = performance.now() + LOAD_MS;
  for (;;) {
    try {
      return await work();
    } catch (error) {
      if (!(error instanceof Error && error.message.includes('still loading')) || performance.now() > end) {
        throw error;
      }
      await new Promise((resolve) => setTimeout(resolve, 250));
    }
  }
}

/** Builds the app over the live page. */
function scoreRoomApp(live: () => AgentHost): ScoreRoomApp {
  /** The gate of each engine, which the page may start again. */
  const gates = new WeakMap<object, ScoreRoomGate>();
  let turn: Promise<unknown> = Promise.resolve();
  /** Runs what takes the program's next file after what was asked before it. */
  const inTurn = <T>(work: () => Promise<T>): Promise<T> => {
    const done = turn.then(work, work);
    turn = done.catch(() => undefined);
    return done;
  };

  const run = async (name: string, args: unknown): Promise<ScoreRoomReply> => {
    const refused = refusal(name, args);
    if (refused !== null) {
      return { ok: false, error: refused };
    }
    if (name === 'get_guide') {
      return { ok: true, result: roomGuide(agentGuide()) };
    }
    const outcome: ToolOutcome = await runTool(live(), name, args, 'script');
    return outcome.ok ? { ok: true, result: ours(name, outcome.result) } : { ok: false, error: outcome.error };
  };

  const must = async (name: string, args: unknown): Promise<unknown> => {
    const reply = await run(name, args);
    if (!reply.ok) {
      throw new Error(reply.error);
    }
    return reply.result;
  };

  const clock = (): ScoreRoomClock => {
    const state = live().state();
    return { playing: state.transport === 'playing', positionSec: state.playheadSec, lengthSec: LOOP_LENGTH_SEC };
  };

  const revision = (): string => {
    const host = live();
    const made = host.made.snapshot;
    return `${host.arrangement.piece}.${host.arrangement.changeMark}.${made.sounds.length}`;
  };

  /** The local sounds by id, as the list has them, read a page of the list at a time. */
  const localSounds = async (): Promise<Map<number, string>> => {
    const found = new Map<number, string>();
    for (let offset = 0; ; offset += LIST_PAGE) {
      const result = record(await must('list_sounds', { source: 'local', limit: LIST_PAGE, offset }));
      const sounds = result?.sounds;
      const page: unknown[] = Array.isArray(sounds) ? sounds : [];
      for (const entry of page) {
        const sound = record(entry);
        const id = sound?.soundId;
        if (typeof id === 'number') {
          found.set(id, String(sound?.name));
        }
      }
      if (page.length < LIST_PAGE) {
        return found;
      }
    }
  };

  return {
    version: __SCORE_ROOM_VERSION__,
    async call(name, args) {
      try {
        return await run(name, args);
      } catch (error) {
        return { ok: false, error: error instanceof Error ? error.message : String(error) };
      }
    },
    tools: listTools,
    guide: () => roomGuide(agentGuide()),
    clock,
    audio() {
      const { status } = live().state().audio;
      return status === 'remote' ? 'failed' : status;
    },
    revision,
    piece: () => live().arrangement.piece,
    edit: () => live().arrangement.editMark,
    onChange(listener) {
      let seen = revision();
      let last = clock();
      let at = performance.now();
      let stroked = live().state().startSec;
      const look = (): void => {
        const next = clock();
        const now = performance.now();
        const piece = revision();
        const expected = last.positionSec + (last.playing ? (now - at) / 1000 : 0);
        const placed = live().state().startSec;
        const wrapped = next.playing && Math.abs(next.positionSec - (expected % next.lengthSec)) < JUMP_SEC;
        const moved = !wrapped && Math.abs(next.positionSec - expected) > JUMP_SEC;
        const changed = piece !== seen || next.playing !== last.playing || moved || placed !== stroked;
        seen = piece;
        last = next;
        at = now;
        stroked = placed;
        if (changed) {
          listener();
        }
      };
      const timer = window.setInterval(look, WATCH_MS);
      return () => {
        window.clearInterval(timer);
      };
    },
    newSession: () =>
      inTurn(async () => {
        live().newSession();
        await live().settle();
        await must('set_start', { plain: true });
      }),
    openSession: (file) =>
      inTurn(async () => {
        offerSession(file);
        const opened = await live().openSessionFile();
        if (opened === null) {
          throw new Error('The session file was not opened.');
        }
        await live().settle();
      }),
    saveSession: (name) =>
      inTurn(async () => {
        const file = await savedSession(() => live().saveSessionFile(true));
        if (file === null) {
          throw new Error('The session file was not written.');
        }
        return { name: sessionFileName(name.replace(/\.ambient$/i, '')), bytes: file.bytes };
      }),
    async addSound({ name, bytes }: ScoreRoomFile) {
      const extension = audioExtension(name);
      if (extension === null) {
        throw new Error(`${name} is not a sound file: give a WAV, MP3, OGG, FLAC, or M4A file.`);
      }
      const engine = live().engine();
      if (engine === null) {
        throw new Error('The audio engine did not start.');
      }
      let seconds: number;
      try {
        seconds = (await engine.context.decodeAudioData(bytes.slice().buffer)).duration;
      } catch {
        throw new Error(`${name} could not be read as a sound.`);
      }
      return inTurn(async () => {
        const before = await localSounds();
        addLocalFiles([new File([bytes], name)]);
        const soundId = await until(
          async () => [...(await localSounds())].find(([id]) => !before.has(id))?.[0] ?? null,
          ADD_MS,
          `${name} is already among the sounds, or was not taken in.`,
        );
        return { soundId, name, seconds };
      });
    },
    render: (name) =>
      inTurn(async () => {
        const { answer, files } = await collecting(() =>
          loaded(() => must('export_audio', { format: 'wav', shape: 'one-shot', passes: 1 })),
        );
        const result = record(answer);
        const wav = files.find((file) => file.name.toLowerCase().endsWith('.wav'));
        if (wav === undefined) {
          throw new Error('The render wrote no file.');
        }
        const loudness = result?.loudnessLufs;
        const peak = result?.truePeakDb;
        return {
          name: `${name.replace(/\.wav$/i, '')}.wav`,
          bytes: wav.bytes,
          seconds: wavSeconds(wav.bytes),
          loudnessLufs: typeof loudness === 'number' ? loudness : null,
          truePeakDb: typeof peak === 'number' ? peak : null,
        };
      }),
    renderSounds: (soundIds) =>
      inTurn(async () => {
        const engine = live().engine();
        if (engine === null) {
          throw new Error('The audio engine did not start.');
        }
        const painted = new Set(live().arrangement.strokes.filter((stroke) => !stroke.muted).map((stroke) => stroke.sampleId));
        const stems = await Promise.all(
          soundIds
            .filter((id) => painted.has(id))
            .map(async (soundId): Promise<ScoreRoomStem | null> => {
              const rendered = await loaded(() => renderBounce(engine, { channelOf: soundId, passes: 1, tailSec: STEM_TAIL_SEC })).catch((error: unknown) => {
                // A sound that is muted, or that no stroke of this pass plays, has nothing to render.
                if (error instanceof Error && error.message.startsWith('Nothing to export')) {
                  return null;
                }
                throw error;
              });
              return rendered === null ? null : { soundId, rate: rendered.audio.sampleRate, channels: [...rendered.audio.channels] };
            }),
        );
        return stems.filter((stem) => stem !== null);
      }),
    audioContext: () => live().engine()?.context ?? null,
    tap(soundId, node) {
      const engine = live().engine();
      if (engine === null) {
        return null;
      }
      if (soundId !== null) {
        return engine.channelStrip(soundId)?.strip.tap(node) ?? null;
      }
      const { master } = engine.engine;
      master.addTap(node);
      return () => {
        master.removeTap(node);
      };
    },
    gate() {
      const engine = live().engine();
      if (engine === null) {
        return null;
      }
      const made = gates.get(engine);
      if (made !== undefined) {
        return made;
      }
      const { master } = engine.engine;
      const node = engine.context.createGain();
      node.connect(master.router.output);
      master.playInto(node);
      let last: number | null = null;
      const gate: ScoreRoomGate = {
        node,
        beganAt() {
          if (live().state().transport !== 'playing') {
            last = null;
          } else if (!engine.betweenLoops) {
            const now = engine.context.currentTime;
            last = now - pieceSecOf(engine.placeAt(now).positionSec) + engine.masterLatencySec();
          }
          return last;
        },
      };
      gates.set(engine, gate);
      return gate;
    },
    onFiles: setFileHandler,
  };
}

/**
 * Puts the app on the window once the page has drawn and its engine is there or has failed.
 *
 * Stands where the program's `exposeTools` stood, with its signature.
 *
 * @param host The live page, or `null` before it has drawn.
 * @returns What takes the app off the window again.
 */
export function exposeTools(host: () => AgentHost | null): () => void {
  let app: ScoreRoomApp | null = null;
  const live = (): AgentHost => {
    const current = host();
    if (current === null) {
      throw new Error('The Score Room has closed.');
    }
    return current;
  };
  const publish = window.setInterval(() => {
    if (host()?.state().audio.status === 'starting' || host() === null) {
      return;
    }
    window.clearInterval(publish);
    app = scoreRoomApp(live);
    window.scoreRoomApp = app;
  }, 50);
  return () => {
    window.clearInterval(publish);
    if (app !== null && window.scoreRoomApp === app) {
      delete window.scoreRoomApp;
    }
  };
}
