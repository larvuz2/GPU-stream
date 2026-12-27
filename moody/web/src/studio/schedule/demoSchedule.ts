/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's scheduled tasks: the film gets a TikTok post due in two hours, clips cut every Monday,
 * and a paused weekly reading, with four runs behind them (posted, made a file, needs you, missed).
 * Every action works on this fixture: run now writes the run's turn into the project's log, which
 * finishes a few seconds later, and each change writes a `schedule` event, as the control plane does.
 * `?demo=schedule-empty` has none, and `?demo=schedule-ask` and `?demo=schedule-series` have none until
 * the person says yes to the card their last turn waits on: one repeating task in the first, and a
 * series of eight posts, each made to run once, in the second. The times are kept in the browser's time zone, so what is said of
 * them reads naturally wherever the demo is looked at.
 * @module
 */
import {
  ApiError,
  type Asset,
  type Repeats,
  type Run,
  type RunPage,
  type Schedule,
  type ScheduleData,
  type Social,
  type Task,
  type TaskAsked,
  type TaskFields,
  type TaskSocial,
  type WeekDay,
} from '../../lib/api';
import { DAY, HOUR, MINUTE, SECOND, type Scheduled, type Script } from '../demoKit';
import { isWeekdays, nextAfter, ownZone, repeatWords } from './when';

/** How long a run takes in the demo, in milliseconds. */
const RUN_MS = 6 * SECOND;
/** How many tasks may be active at once. */
const MOST = 20;

/** What the fixture reads and writes of the demo around it. */
export interface DemoScheduleSurroundings {
  /** A project's name. */
  projectName: (projectId: string) => string;
  /** A project's socials. */
  socials: (projectId: string) => readonly Social[];
  /** A project's library. */
  assets: (projectId: string) => readonly Asset[];
  /**
   * Puts events into a project's past, ahead of its latest request, before the log is read. Their
   * order is kept and their times are given there.
   */
  seed: (projectId: string, events: Scheduled[]) => void;
  /** Writes events into a project's log, those of the past at once and the rest at their times. */
  write: (projectId: string, events: Scheduled[]) => void;
}

/** The demo's schedule, as the client's routes answer. */
export interface DemoSchedule {
  list: (projectId: string | null) => Schedule;
  runs: (taskId: string, before?: string) => RunPage;
  create: (projectId: string, fields: TaskFields) => Task;
  update: (taskId: string, changes: TaskFields) => Task;
  run: (taskId: string) => Task;
  remove: (taskId: string) => void;
  /** The turn that asks to activate a task or a series, in the scenes that show its card, or `null`. */
  asking: Script | null;
}

/** @returns The rule in the control plane's words. */
function repeatsText(repeats: Repeats | null): string | null {
  if (repeats === null) {
    return null;
  }
  if (repeats.every === 'week' && !isWeekdays(repeats.days)) {
    const words = repeatWords(repeats).replace(/^every /, '');
    return words.replace(/day(?= |,)/g, 'days');
  }
  const words = repeatWords(repeats);
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** @returns A social as a task names it. */
function taskSocial(social: Social): TaskSocial {
  return {
    id: social.id,
    network: social.network,
    name: social.name,
    handle: social.handle ?? null,
    url: social.url,
    needs_reconnect: social.needs_reconnect ?? false,
  };
}

/**
 * Builds the fixture.
 *
 * @param scene The demo's scene.
 * @param opened When the demo opened, in milliseconds.
 * @param around The demo around it.
 * @returns The routes.
 */
export function demoSchedule(scene: string | null, opened: number, around: DemoScheduleSurroundings): DemoSchedule {
  const zone = ownZone();
  const project = 'demo-film';
  let tasks: Task[] = [];
  let runs: Run[] = [];
  let made = 0;
  /** When each run under way finishes, by run. */
  const finishing = new Map<string, number>();

  const stamp = (at: number): string => new Date(at).toISOString();
  /** The latest moment before the demo opened that the clocks showed a time, on a day of the week where one is named. */
  const before = (at: string, day?: WeekDay): number => {
    const rule: Repeats = day === undefined ? { every: 'day', at } : { every: 'week', days: [day], at };
    const week = nextAfter(rule, zone, opened - (day === undefined ? DAY : 7 * DAY));
    return week ?? opened - DAY;
  };

  const nextOf = (repeats: Repeats, now: number): number =>
    nextAfter(repeats, zone, now) ?? now + (repeats.every === 'hour' ? repeats.interval * HOUR : DAY);

  /** The project's socials that a task may post to. */
  const chosen = (projectId: string, ids: readonly string[]): TaskSocial[] =>
    around.socials(projectId).filter((social) => ids.includes(social.id)).map(taskSocial);

  /** @returns A run of a task that is over. */
  const run = (task: Task, at: number, change: Partial<Run>): Run => {
    made += 1;
    return {
      id: `demo-run-${String(made)}`,
      task_id: task.id,
      task_title: task.title,
      project_id: task.project_id,
      project_name: task.project_name,
      due_at: stamp(at),
      status: 'done',
      started_at: stamp(at),
      finished_at: stamp(at + 2 * MINUTE),
      turn_id: `demo-scheduled-${String(made)}`,
      said: null,
      reason: null,
      links: [],
      credits: null,
      ...change,
    };
  };

  const task = (id: string, title: string, instructions: string, change: Partial<Task>): Task => ({
    id,
    project_id: project,
    project_name: around.projectName(project),
    title,
    instructions,
    status: 'active',
    paused_reason: null,
    repeats: null,
    repeats_text: null,
    timezone: zone,
    next_run_at: null,
    may_post: [],
    may_make_video: false,
    made_by: 'agent',
    created_at: stamp(opened - 9 * DAY),
    running: false,
    last_run: null,
    ...change,
  });

  /** A change of the tasks as the log says it. */
  const event = (
    at: number,
    action: ScheduleData['action'],
    one: Task,
    ran: Run | null = null,
    turnId: string | null = ran?.turn_id ?? null,
  ): Scheduled => ({
    at,
    event: {
      turn_id: turnId,
      kind: 'schedule',
      data: {
        action,
        task: {
          id: one.id,
          title: one.title,
          status: one.status,
          next_run_at: one.next_run_at,
          repeats_text: one.repeats_text,
          timezone: one.timezone,
        },
        run: ran === null ? null : { id: ran.id, status: ran.status },
      },
    },
  });

  /** A run's turn as the log holds it: its opening message and what the agent said. */
  const turn = (one: Task, ran: Run, at: number, said: string, over: number): Scheduled[] => {
    const turnId = ran.turn_id ?? ran.id;
    return [
      {
        at,
        event: {
          turn_id: turnId,
          kind: 'user_message',
          data: {
            text: one.instructions,
            scheduled: {
              task_id: one.id,
              run_id: ran.id,
              title: one.title,
              due_at: ran.due_at,
              timezone: one.timezone,
              may_post: one.may_post.map((social) => social.id),
              may_make_video: one.may_make_video,
            },
          },
        },
      },
      { at: at + over, event: { turn_id: turnId, kind: 'text', data: { text: said } } },
      { at: at + over, event: { turn_id: turnId, kind: 'turn_end', data: {} } },
    ];
  };

  if (!scene || scene === 'schedule' || scene === 'schedule-new') {
    const socials = around.socials(project);
    const tiktok = socials.find((social) => social.network === 'tiktok');
    const may = tiktok === undefined ? [] : [taskSocial(tiktok)];
    const file =
      around.assets(project).find((asset) => asset.media.at(-1)?.kind === 'video') ??
      around.assets(project).find((asset) => asset.media.at(-1)?.kind === 'image');
    const teaser = task('demo-task-teaser', 'Post the teaser', 'Post the teaser to TikTok with a short caption. Keep @pip in the first frame.', {
      next_run_at: stamp(opened + 2 * HOUR + 2 * MINUTE),
      may_post: may,
      made_by: 'agent',
    });
    const mondays: Repeats = { every: 'week', days: ['mon'], at: '09:00' };
    const clips = task('demo-task-clips', 'Monday clips', 'Cut three short clips from last week’s renders of @pip and keep them in the library.', {
      repeats: mondays,
      repeats_text: repeatsText(mondays),
      next_run_at: stamp(nextOf(mondays, opened)),
      made_by: 'person',
    });
    const fridays: Repeats = { every: 'week', days: ['fri'], at: '17:00' };
    const numbers = task('demo-task-numbers', 'Weekly numbers', 'Read how last week’s posts did and say which one to repeat.', {
      repeats: fridays,
      repeats_text: repeatsText(fridays),
      status: 'paused',
      paused_reason: 'person',
    });
    const still = task('demo-task-still', 'Post the first still', 'Post the first still to TikTok with a one-line caption.', {
      status: 'done',
      may_post: may,
    });
    const posted = run(still, before('18:00'), {
      said: 'Posted the still to TikTok with the caption “The lamps wake first.”',
      credits: 3.2,
      links:
        typeof tiktok?.url === 'string'
          ? [{ kind: 'post', label: 'See the post', url: `${tiktok.url}/video/7458`, network: 'tiktok' }]
          : [],
    });
    const cut = run(clips, before('09:00', 'mon'), {
      said: 'Cut three clips and kept them in the library.',
      credits: 14.6,
      links:
        file === undefined
          ? []
          : [{ kind: 'asset', label: file.media.at(-1)?.name ?? file.name, asset_id: file.id, tag: file.tag }],
    });
    const stuck = run(numbers, before('17:00', 'fri'), {
      status: 'needs_you',
      said: 'I could not read last week’s views. Connect YouTube and I will try again.',
      credits: 0.8,
      reason: 'YouTube is not connected in this project.',
    });
    const missed = run(clips, before('09:00', 'mon') - 7 * DAY, {
      status: 'missed',
      turn_id: null,
      started_at: null,
      finished_at: null,
      reason: 'The project was busy for more than 6 hours, so this time was skipped.',
    });
    runs = [posted, cut, stuck, missed];
    tasks = [
      teaser,
      { ...clips, last_run: cut },
      { ...numbers, last_run: stuck },
      { ...still, last_run: posted },
    ];
    around.seed(project, [
      // The runs' turns in the order they were due, as a log holds them.
      ...[
        { one: numbers, ran: stuck },
        { one: clips, ran: cut },
        { one: still, ran: posted },
      ]
        .sort((a, b) => Date.parse(a.ran.due_at) - Date.parse(b.ran.due_at))
        .flatMap(({ one, ran }) => turn(one, ran, opened, ran.said ?? '', 0)),
      {
        at: opened,
        event: { turn_id: 'demo-ask-teaser', kind: 'user_message', data: { text: 'Post the teaser on TikTok in two hours.' } },
      },
      event(opened, 'created', teaser),
      {
        at: opened,
        event: {
          turn_id: 'demo-ask-teaser',
          kind: 'text',
          data: { text: 'Done. I’ll post it in two hours and leave the link here.' },
        },
      },
      { at: opened, event: { turn_id: 'demo-ask-teaser', kind: 'turn_end', data: {} } },
    ]);
  }

  /**
   * A turn that waits on a card, whose tasks are made once the person says yes.
   *
   * @param turnId The turn.
   * @param request What the person asked for.
   * @param title The approval's title.
   * @param asked What the card asks about.
   * @param toMake The tasks a yes makes.
   * @param said What the agent says after a yes.
   * @returns The script.
   */
  const waiting = (turnId: string, request: string, title: string, asked: TaskAsked, toMake: Task[], said: string): Script => {
    const says = (at: number, text: string): Scheduled => ({ at, event: { turn_id: turnId, kind: 'text', data: { text } } });
    return {
      events: [{ at: opened, event: { turn_id: turnId, kind: 'user_message', data: { text: request } } }],
      pause: {
        turn: turnId,
        at: opened + SECOND,
        approval: {
          approval_id: `${turnId}-approval`,
          tool: 'schedule',
          title,
          detail: asked.summary,
          always: false,
          task: asked,
        },
        resume: (decision, start) => {
          const end: Scheduled = { at: start + 2 * SECOND, event: { turn_id: turnId, kind: 'turn_end', data: {} } };
          if (decision === 'deny') {
            return { events: [says(start + SECOND, 'Nothing was set up. Tell me if you want it another way.'), end] };
          }
          tasks = [...tasks, ...toMake];
          return { events: [...toMake.map((one) => event(start, 'created', one, null, turnId)), says(start + SECOND, said), end] };
        },
      },
    };
  };

  /** @returns The turn that waits on the card of a repeating task. */
  const askingTurn = (): Script => {
    const often: Repeats = { every: 'hour', interval: 4 };
    const clips = task(
      'demo-task-queue',
      'New clips for the queue',
      'Read notes/queue.json and list every finished clip in the library that is not in it yet. ' +
        'Skip drafts and anything tagged @wip. Add each new one at the end with its name and length, and write the file back.\n\n' +
        'Post nothing. End with one line that says how many were added, or that there was nothing new.',
      { repeats: often, repeats_text: repeatsText(often), next_run_at: stamp(nextOf(often, opened)), created_at: stamp(opened) },
    );
    return waiting(
      'demo-ask-clips',
      'Keep my posting queue full. Look for new clips a few times a day.',
      `Scheduling a task: ${clips.title}`,
      {
        action: 'create',
        title: clips.title,
        summary: 'I look for new clips in your library and add them to your posting queue. I never post them myself.',
        repeats_text: clips.repeats_text,
        next_run_at: clips.next_run_at,
        timezone: clips.timezone,
        may_post: [],
        may_make_video: false,
        instructions: clips.instructions,
      },
      [clips],
      'It is on. I will tell you here when I add something.',
    );
  };

  /** @returns The turn that waits on the one card of eight posts, one an hour at a different minute each. */
  const seriesTurn = (): Script => {
    const may = around.socials(project).map(taskSocial);
    const hour = Math.ceil(opened / HOUR) * HOUR;
    const posts: readonly [string, number][] = [
      ['Lantern walk', 23],
      ['Paper boats', 51],
      ['The last tram home', 7],
      ['Rooftop garden at dawn, and the cat that would not move', 38],
      ['Snow on the harbor', 14],
      ['The clockmaker’s desk', 46],
      ['Kite over the dunes', 2],
      ['Night market', 29],
    ];
    const series = posts.map(([name, minute], index) =>
      task(
        `demo-task-series-${String(index + 1)}`,
        name,
        `Post the clip “${name}” to TikTok and X with a one-line caption, and leave both links here.`,
        { may_post: may, next_run_at: stamp(hour + index * HOUR + minute * MINUTE), created_at: stamp(opened) },
      ),
    );
    const runs = series.map((one) => ({ title: one.title, next_run_at: one.next_run_at ?? stamp(hour), instructions: one.instructions }));
    return waiting(
      'demo-ask-series',
      'Post my eight new clips, one an hour, at a different minute each time.',
      `Scheduling ${String(series.length)} tasks`,
      {
        action: 'create',
        title: 'Eight new clips',
        summary: 'I post your eight new clips to TikTok and X, one an hour, each at a different minute.',
        repeats_text: null,
        next_run_at: runs[0]?.next_run_at ?? null,
        timezone: zone,
        may_post: may,
        may_make_video: false,
        instructions: '',
        runs,
      },
      series,
      'All eight are on. I will leave each link here as it goes out.',
    );
  };

  /** Ends the runs whose time has come. */
  const settle = (): void => {
    const now = Date.now();
    for (const [id, at] of finishing) {
      if (at > now) {
        continue;
      }
      finishing.delete(id);
      runs = runs.map((one) => (one.id === id ? { ...one, status: 'done', finished_at: stamp(at), said: 'Done. It is all in the library.' } : one));
      tasks = tasks.map((one) => {
        const ran = runs.find((candidate) => candidate.id === id);
        if (ran?.task_id !== one.id) {
          return one;
        }
        const over = one.repeats === null ? { status: 'done' as const, next_run_at: null } : {};
        return { ...one, ...over, running: false, last_run: ran };
      });
    }
  };

  const find = (id: string): Task => {
    settle();
    const found = tasks.find((one) => one.id === id);
    if (found === undefined) {
      throw new ApiError(404, 'No such task.');
    }
    return found;
  };

  const put = (next: Task): Task => {
    tasks = tasks.map((one) => (one.id === next.id ? next : one));
    return next;
  };

  const order: Readonly<Record<Task['status'], number>> = { active: 0, paused: 1, done: 2 };
  const newestFirst = (list: readonly Run[]): Run[] => [...list].sort((a, b) => Date.parse(b.due_at) - Date.parse(a.due_at));

  /** Checks what a task would be, and works out when it runs. */
  const applied = (one: Task, fields: TaskFields, now: number): Task => {
    const instructions = fields.instructions ?? one.instructions;
    if (instructions.trim() === '') {
      throw new ApiError(400, 'instructions is what the task should do.');
    }
    const repeats = fields.repeats === undefined ? one.repeats : fields.repeats;
    let next = one.next_run_at;
    if (fields.run_at !== undefined) {
      if (Date.parse(fields.run_at) <= now) {
        throw new ApiError(400, 'run_at is in the past.');
      }
      next = fields.run_at;
    } else if (fields.repeats !== undefined && repeats !== null) {
      next = stamp(nextOf(repeats, now));
    }
    return {
      ...one,
      title: fields.title ?? one.title,
      instructions,
      repeats,
      repeats_text: repeatsText(repeats),
      next_run_at: next,
      may_post: fields.may_post === undefined ? one.may_post : chosen(one.project_id, fields.may_post),
      may_make_video: fields.may_make_video ?? one.may_make_video,
      status: fields.status ?? (one.status === 'done' && fields.run_at !== undefined ? 'active' : one.status),
      paused_reason: fields.status === 'paused' ? 'person' : fields.status === 'active' ? null : one.paused_reason,
    };
  };

  const activeCount = (): number => tasks.filter((one) => one.status === 'active').length;

  return {
    asking: scene === 'schedule-ask' ? askingTurn() : scene === 'schedule-series' ? seriesTurn() : null,
    list: (projectId) => {
      settle();
      const mine = tasks.filter((one) => projectId === null || one.project_id === projectId);
      return {
        tasks: [...mine].sort(
          (a, b) =>
            order[a.status] - order[b.status] || Date.parse(a.next_run_at ?? '9999') - Date.parse(b.next_run_at ?? '9999'),
        ),
        runs: newestFirst(runs.filter((one) => projectId === null || one.project_id === projectId)).slice(0, 30),
        active: activeCount(),
        most: MOST,
      };
    },
    runs: (taskId, before) => {
      find(taskId);
      const earlier = (one: Run): boolean => before === undefined || (one.started_at ?? one.due_at) < before;
      const all = newestFirst(runs.filter((one) => one.task_id === taskId && earlier(one)));
      return { runs: all.slice(0, 30), more: all.length > 30 };
    },
    create: (projectId, fields) => {
      if (activeCount() >= MOST) {
        throw new ApiError(409, `You have ${String(MOST)} active tasks, the most there can be.`);
      }
      made += 1;
      const words = (fields.instructions ?? '').trim().replace(/[.!?].*$/s, '');
      const blank = task(`demo-task-new-${String(made)}`, words.slice(0, 80) || 'New task', '', {
        project_id: projectId,
        project_name: around.projectName(projectId),
        made_by: 'person',
        created_at: stamp(Date.now()),
      });
      const next = applied(blank, fields, Date.now());
      tasks = [...tasks, next];
      around.write(projectId, [event(Date.now(), 'created', next)]);
      return next;
    },
    update: (taskId, changes) => {
      const before = find(taskId);
      const resumed = changes.status === 'active';
      const next = applied(
        before,
        resumed && before.repeats !== null ? { ...changes, repeats: before.repeats } : changes,
        Date.now(),
      );
      put(next);
      const action = changes.status === 'paused' ? 'paused' : resumed ? 'resumed' : 'changed';
      around.write(next.project_id, [event(Date.now(), action, next)]);
      return next;
    },
    run: (taskId) => {
      const one = find(taskId);
      if (one.running) {
        return one;
      }
      const now = Date.now();
      const ran = run(one, now, { status: 'running', finished_at: null });
      runs = [...runs, ran];
      finishing.set(ran.id, now + RUN_MS);
      // A one-off is used up by this run, so no time of its own is left.
      const left = one.repeats === null ? null : one.next_run_at;
      const next = put({ ...one, next_run_at: left, running: true, last_run: ran });
      const done = { ...ran, status: 'done' as const };
      around.write(next.project_id, [
        ...turn(next, ran, now, 'Done. It is all in the library.', RUN_MS),
        event(now, 'started', next, ran),
        event(now + RUN_MS, 'finished', { ...next, running: false }, done),
      ]);
      return next;
    },
    remove: (taskId) => {
      const one = find(taskId);
      tasks = tasks.filter((other) => other.id !== taskId);
      runs = runs.filter((other) => other.task_id !== taskId);
      around.write(one.project_id, [event(Date.now(), 'removed', one)]);
    },
  };
}
