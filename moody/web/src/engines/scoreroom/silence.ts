/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Silences: stretches of the piece in which nothing is heard, whatever is painted there.
 *
 * A half second of nothing ahead of a hit makes the hit large, and the piece cannot give it by its
 * strokes alone: tails, echoes, and the master's room ring on past the last of them. So a silence
 * lies after all of it, as a gain on the finished sound:
 *
 * - in a render, over its samples ({@link Silences.finishing}), and over those of the sounds
 *   rendered one by one, which the control track is measured from;
 * - live, on the gain the program passes last on its way to the loudspeakers
 *   ({@link ScoreRoomApp.gate}), and on those the stage listens through ({@link Gates}), so that a
 *   picture rests with the sound.
 *
 * Both follow {@link gainAt}. What sounds is faded out from where the silence begins, and the gain
 * is back at the very second it ends, a few milliseconds of fade ahead of it, so that a hit there
 * keeps its front. What sounded before would come back with it, a long tail under a logo's hit, so the
 * strokes that reach across are ended there, unless they are to go on. The film's own sound is not
 * the piece's, and plays on.
 *
 * An export of the piece holds it in each of its passes ({@link gainOver}); a take, which is what was
 * played, is left as it was recorded.
 *
 * A silence belongs to its piece: an empty one begins with none, and undo takes back one that was the
 * last change, the strokes it ended with it. The program keeps the history of its own edits alone, so
 * each silence notes which of them was the last when it was made ({@link Hands.edit}).
 * @module
 */
import { isNumber, isRecord } from '../../lib/narrow';
import { command, object, seconds } from './commands';
import type { ScoreRoomApp, ScoreRoomPasses, ScoreRoomTool } from './contract';
import { paintedOf } from './painted';
import type { Finishing, Hands, Part } from './part';
import { shaped } from './wav';

/** A stretch of the piece nothing is heard in. */
export interface Silence {
  fromSec: number;
  toSec: number;
}

/** How long what sounds is faded out, and how long ahead of its end the gain comes back. */
export const CLOSE_SEC = 0.03;
export const OPEN_SEC = 0.003;
/** The shortest silence. */
const LEAST_SEC = 0.1;
/** The most there are. */
const MOST = 64;
/** How far the music may stray from where the gates were set for before they are set again. */
const STRAY_SEC = 0.002;

const COMMANDS: readonly ScoreRoomTool[] = [
  command(
    'silence.add',
    'Hold a silence',
    'Holds the whole score silent from one second to another, tails, echoes, and the master’s effects included, live and in every render: {"fromSec": 7.5, "toSec": 8} ahead of a hit at 8. What sounds fades out over the first 30 ms, and a sound that starts at toSec keeps its front. What sounded before does not go on after it: a stroke that would sound on past it is ended where the silence begins, and ended names those; only the last of the room’s reverb is left then, lower the longer the silence. resume: true leaves the strokes as they are, so that a bed goes on after the gap. The film’s own sound is not touched. One that meets another becomes one with it. undo takes it back where it was the last change, the strokes it ended with it. It belongs to this piece: new_session and mood.paint with replace: true begin without it. Answers all there are.',
    false,
    object({ fromSec: seconds, toSec: seconds, resume: { type: 'boolean', description: 'Whether what sounded before goes on after it; false where not given.' } }, ['fromSec', 'toSec']),
  ),
  command('silence.list', 'The silences', 'The silences there are, each fromSec and toSec.', true, object({})),
  command(
    'silence.remove',
    'Take a silence away',
    'Takes away the silence at a second, or all of them where none is given. Strokes it ended stay ended; undo right after silence.add brings them back.',
    false,
    object({ atSec: seconds }),
  ),
];

/**
 * What the sound is turned to at a second.
 *
 * @param silences The silences, none across another.
 * @param atSec The second.
 * @returns From 0 to 1.
 */
export function gainAt(silences: readonly Silence[], atSec: number): number {
  const held = silences.find(({ fromSec, toSec }) => atSec > fromSec && atSec < toSec);
  return held === undefined ? 1 : Math.max(0, 1 - (atSec - held.fromSec) / CLOSE_SEC, 1 - (held.toSec - atSec) / OPEN_SEC);
}

/**
 * What an export of the piece is turned to at a second: each pass holds the silences again, and where
 * the piece goes on into another pass, no silence reaches over into it.
 *
 * @param silences The silences.
 * @param atSec The second of the file.
 * @param pieceSec How long the piece is.
 * @param lies How it lies in the file.
 * @returns From 0 to 1.
 */
export function gainOver(silences: readonly Silence[], atSec: number, pieceSec: number, { passes, shape }: ScoreRoomPasses): number {
  // What rings on after a one shot's last pass is that pass's own; a fade-out goes on into the piece again.
  const last = shape === 'one-shot' ? passes - 1 : Infinity;
  const pass = Math.min(Math.floor(atSec / pieceSec + 1e-9), last);
  const within = pass === last ? silences : silences.map(({ fromSec, toSec }) => ({ fromSec, toSec: Math.min(toSec, pieceSec) }));
  return gainAt(within, atSec - pass * pieceSec);
}

/**
 * Puts a silence among others, those it meets made one with it.
 *
 * @param silences Them, in order.
 * @param one The silence.
 * @returns All, in order.
 */
export function joined(silences: readonly Silence[], one: Silence): Silence[] {
  const met = silences.filter(({ fromSec, toSec }) => fromSec <= one.toSec && toSec >= one.fromSec);
  const whole = { fromSec: Math.min(one.fromSec, ...met.map(({ fromSec }) => fromSec)), toSec: Math.max(one.toSec, ...met.map(({ toSec }) => toSec)) };
  return [...silences.filter((other) => !met.includes(other)), whole].sort((first, second) => first.fromSec - second.fromSec);
}

/** The gains that are heard through, set ahead of the music on the clock the sound runs on. */
export class Gates {
  private silences: readonly Silence[] = [];
  private readonly apart = new Set<GainNode>();
  /** What the gains are set for: where on the sound's clock the piece began, or `null` while it stands. */
  private set: { node: GainNode | null; beganAt: number | null } = { node: null, beganAt: null };
  private stale = false;
  private readonly app: Pick<ScoreRoomApp, 'gate'>;

  /** @param app The program. */
  constructor(app: Pick<ScoreRoomApp, 'gate'>) {
    this.app = app;
  }

  /** Takes the silences to hold from now on. */
  hold(silences: readonly Silence[]): void {
    this.silences = silences;
    this.stale = true;
    this.keep();
  }

  /**
   * Holds the silences on another gain too, one the stage listens through.
   *
   * @param node The gain.
   * @returns What lets it go.
   */
  follow(node: GainNode): () => void {
    this.apart.add(node);
    this.stale = true;
    return () => {
      this.apart.delete(node);
    };
  }

  /** Sets the gains where the music started, stopped, or was moved since; asked several times a second. */
  keep(): void {
    if (this.silences.length === 0 && !this.stale) {
      return;
    }
    const gate = this.app.gate();
    if (gate === null) {
      return;
    }
    const { node } = gate;
    const beganAt = gate.beganAt();
    const now = node.context.currentTime;
    const was = this.set;
    const same = was.node === node && (beganAt === null || was.beganAt === null ? beganAt === was.beganAt : Math.abs(beganAt - was.beganAt) < STRAY_SEC);
    if (same && !this.stale) {
      return;
    }
    this.stale = false;
    this.set = { node, beganAt };
    for (const { gain } of [node, ...this.apart]) {
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(beganAt === null ? 1 : gainAt(this.silences, now - beganAt), now);
      if (beganAt === null) {
        continue;
      }
      for (const { fromSec, toSec } of this.silences) {
        for (const [from, to] of [[fromSec, fromSec + CLOSE_SEC], [toSec - OPEN_SEC, toSec]] as const) {
          if (beganAt + to > now) {
            const start = Math.max(now, beganAt + from);
            gain.setValueAtTime(gainAt(this.silences, start - beganAt), start);
            gain.linearRampToValueAtTime(gainAt(this.silences, to), beganAt + to);
          }
        }
      }
    }
  }
}

/** A change of the silences. */
interface Change {
  before: readonly Silence[];
  after: readonly Silence[];
  /** Whether it ended strokes, which was the program's last edit then. */
  ended: boolean;
  /** The program's last edit when it was made. */
  edit: number;
}

/** The silences of the piece, as a part of the room. */
export class Silences implements Part {
  readonly name = 'silence';
  readonly commands = COMMANDS;
  private silences: readonly Silence[] = [];
  /** What the piece was saved with, as it was written, until the silences are changed. */
  private written: unknown;
  /** The changes made, and those taken back, the latest last. */
  private done: Change[] = [];
  private undone: Change[] = [];
  private readonly hands: Hands;
  private readonly gates: Pick<Gates, 'hold'>;

  /**
   * @param hands What the room lends.
   * @param gates The gains that are heard through.
   */
  constructor(hands: Hands, gates: Pick<Gates, 'hold'>) {
    this.hands = hands;
    this.gates = gates;
  }

  /** The silences there are, in order. */
  all(): readonly Silence[] {
    return this.silences;
  }

  private hold(silences: readonly Silence[], written?: unknown): void {
    this.silences = silences;
    this.written = written;
    this.gates.hold(silences);
    this.hands.changed();
  }

  /** Holds other silences, as a step that can be taken back. */
  private change(after: readonly Silence[], ended: boolean): void {
    this.done.push({ before: this.silences, after, ended, edit: this.hands.edit() });
    this.undone = [];
    this.hold(after);
  }

  async undo(): Promise<Record<string, unknown> | null> {
    const last = this.done.at(-1);
    const edit = this.hands.edit();
    // The program was edited after it, so that edit goes first.
    if (last === undefined || edit > last.edit) {
      return null;
    }
    if (last.ended && edit === last.edit) {
      await this.hands.tool('undo', {});
    }
    this.done.pop();
    this.undone.push(last);
    this.hold(last.before);
    return { silences: this.silences };
  }

  async redo(): Promise<Record<string, unknown> | null> {
    const next = this.undone.at(-1);
    if (next === undefined) {
      return null;
    }
    if (next.ended) {
      const answer = await this.hands.tool('redo', {}).catch(() => null);
      if (this.hands.edit() !== next.edit) {
        // Something else was done since, and what the program brought back is that.
        this.undone = [];
        return answer === null ? null : {};
      }
    } else if (this.hands.edit() !== next.edit) {
      return null;
    }
    this.undone.pop();
    this.done.push(next);
    this.hold(next.after);
    return { silences: this.silences };
  }

  begin(): void {
    this.done = [];
    this.undone = [];
    if (this.silences.length > 0 || this.written !== undefined) {
      this.hold([]);
    }
  }

  answer(method: string, params: Record<string, unknown>): Promise<unknown> {
    switch (method) {
      case 'silence.add':
        return this.hands.serial(() => this.add(params));
      case 'silence.remove': {
        const { atSec } = params;
        const kept = isNumber(atSec) ? this.silences.filter(({ fromSec, toSec }) => atSec < fromSec || atSec > toSec) : [];
        if (kept.length === this.silences.length && isNumber(atSec)) {
          throw new Error(`There is no silence at ${atSec} s.`);
        }
        if (kept.length < this.silences.length) {
          this.change(kept, false);
        }
        break;
      }
      case 'silence.list':
        break;
      default:
        throw new Error(`There is no command ${method}.`);
    }
    return Promise.resolve({ silences: this.silences });
  }

  private async add({ fromSec, toSec, resume }: Record<string, unknown>): Promise<unknown> {
    if (!isNumber(fromSec) || !isNumber(toSec) || fromSec < 0 || toSec - fromSec < LEAST_SEC - 1e-9) {
      throw new Error(`silence.add needs fromSec and toSec, at least ${LEAST_SEC} s apart.`);
    }
    const { pieceSec } = this.hands.piece();
    if (fromSec >= pieceSec) {
      throw new Error(`The piece ends at ${pieceSec.toFixed(2)} s, before that silence.`);
    }
    const all = joined(this.silences, { fromSec, toSec });
    if (all.length > MOST) {
      throw new Error(`There are ${MOST} silences already.`);
    }
    const ended = resume === true ? [] : await this.end(fromSec, toSec, pieceSec);
    this.change(all, ended.length > 0);
    return { silences: this.silences, ...(ended.length === 0 ? {} : { ended }) };
  }

  /**
   * Ends what sounds across a silence where that begins, its fade included.
   *
   * @returns The names of the sounds.
   */
  private async end(fromSec: number, toSec: number, pieceSec: number): Promise<string[]> {
    const cutSec = fromSec + CLOSE_SEC;
    const across = paintedOf(await this.hands.tool('list_strokes', {})).filter(({ startSec, endSec }) => startSec < fromSec - LEAST_SEC && endSec > toSec);
    if (across.length > 0) {
      await this.hands.tool('edit_span', { action: 'delete', fromSec: cutSec, toSec: pieceSec, strokeIds: across.map(({ strokeId }) => strokeId) });
      await this.hands.refresh();
    }
    return [...new Set(across.map(({ name }) => name))];
  }

  finishing(): Finishing | null {
    const { silences } = this;
    const { pieceSec } = this.hands.piece();
    return silences.length === 0
      ? null
      : { key: JSON.stringify(silences), over: (wav, lies) => shaped(wav, (atSec) => (lies === undefined ? gainAt(silences, atSec) : gainOver(silences, atSec, pieceSec, lies))) };
  }

  /**
   * Holds the silences in sounds rendered one by one.
   *
   * @param stems The sounds, each from the piece's start.
   * @returns Them, their samples turned down in place.
   */
  within<S extends { rate: number; channels: Float32Array[] }>(stems: S[]): S[] {
    for (const { rate, channels } of stems) {
      for (const { fromSec, toSec } of this.silences) {
        for (const channel of channels) {
          for (let frame = Math.ceil(fromSec * rate); frame < Math.min(channel.length, toSec * rate); frame += 1) {
            channel[frame] = (channel[frame] ?? 0) * gainAt(this.silences, frame / rate);
          }
        }
      }
    }
    return stems;
  }

  saved(): unknown {
    return this.written ?? (this.silences.length === 0 ? undefined : this.silences);
  }

  restore(saved: unknown): Promise<void> {
    const entries: unknown[] = Array.isArray(saved) ? saved : [];
    this.done = [];
    this.undone = [];
    this.hold(
      entries.reduce<Silence[]>(
        (all, one) => (isRecord(one) && isNumber(one.fromSec) && isNumber(one.toSec) && one.toSec > one.fromSec ? joined(all, { fromSec: one.fromSec, toSec: one.toSec }) : all),
        [],
      ),
      saved,
    );
    return Promise.resolve();
  }
}
