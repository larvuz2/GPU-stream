/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The one order of everything done to the piece, for undo and redo: the program's edits, which it
 * keeps and steps through itself, and the changes the page makes beside them (a silence).
 *
 * The program names the edit its undo takes back next, and a later edit has a higher number
 * ({@link ScoreRoomApp.edit}). So the page notes for each change of its own which edit stood then,
 * and where the two meet is read off that number, whoever undid or edited meanwhile. What was taken
 * back is given up by the next thing done, as in any history: the program gives up its own edits only
 * when it is edited again, so after a change of the page's own its redo is held at the edit that
 * stood then.
 * @module
 */

/** A change the page made beside the program's edits. */
export interface Change {
  /** Takes it back; gives what the answer says of it. */
  back(): Record<string, unknown>;
  /** Makes it again. */
  again(): Record<string, unknown>;
}

/** A change, and where it stands among the program's edits. */
interface Noted extends Change {
  /** The edit that stood before it. */
  from: number;
  /** The edit that stood after it: another where an edit of the program's is one step with it. */
  to: number;
}

/** The history. */
export class History {
  /** The changes made, and those taken back, the latest last. */
  private past: Noted[] = [];
  private future: Noted[] = [];
  /** The latest edit seen, and the one the program's redo goes no further than. */
  private latest: number;
  private ceiling = Infinity;
  private readonly edit: () => number;
  private readonly tool: (way: 'undo' | 'redo') => Promise<Record<string, unknown>>;

  /**
   * @param edit Names the edit the program's undo takes back next.
   * @param tool Has the program take back or redo one edit; rejects with its words where there is none.
   */
  constructor(edit: () => number, tool: (way: 'undo' | 'redo') => Promise<Record<string, unknown>>) {
    this.edit = edit;
    this.tool = tool;
    this.latest = edit();
  }

  /** Forgets everything, where another piece took the field. */
  clear(): void {
    this.past = [];
    this.future = [];
    this.latest = this.edit();
    this.ceiling = Infinity;
  }

  /** Sees whether the program was edited; asked after all that may have edited it, ahead of any undo of it. */
  look(): void {
    const edit = this.edit();
    if (edit > this.latest) {
      this.latest = edit;
      this.future = [];
      this.ceiling = Infinity;
    }
  }

  /**
   * Notes a change just made.
   *
   * @param change How it is taken back and made again.
   * @param from The edit that stood before it, where it edited the program too, which is then one step with it.
   */
  note(change: Change, from?: number): void {
    this.look();
    const to = this.edit();
    this.future = [];
    if (from === undefined || from === to) {
      this.ceiling = to;
    }
    this.past.push({ back: () => change.back(), again: () => change.again(), from: from ?? to, to });
  }

  /**
   * Takes back the last thing done where that was a change of the page's own.
   *
   * @returns What its answer says, or `null` where it was an edit of the program's.
   */
  async undoOwn(): Promise<Record<string, unknown> | null> {
    this.look();
    const last = this.past.at(-1);
    if (last === undefined || this.edit() > last.to) {
      return null;
    }
    if (last.from !== last.to && this.edit() === last.to) {
      await this.tool('undo');
    }
    this.past.pop();
    this.future.push(last);
    return last.back();
  }

  /**
   * Takes back the last thing done.
   *
   * @returns What the answer says.
   * @throws Error with the program's words where there is nothing.
   */
  async undo(): Promise<Record<string, unknown>> {
    return (await this.undoOwn()) ?? this.tool('undo');
  }

  /**
   * Does again what was taken back last.
   *
   * @returns What the answer says.
   * @throws Error where there is nothing, in the program's words or its like.
   */
  async redo(): Promise<Record<string, unknown>> {
    this.look();
    const next = this.future.at(-1);
    if (next === undefined || this.edit() < next.from) {
      if (this.edit() >= this.ceiling) {
        throw new Error('There is nothing to redo.');
      }
      return this.tool('redo');
    }
    if (this.edit() < next.to) {
      const said = await this.tool('redo');
      if (this.edit() !== next.to) {
        // The program's redo held something else: what was taken back with it is no longer next.
        this.future = [];
        return said;
      }
    }
    this.future.pop();
    this.past.push(next);
    return next.again();
  }
}
