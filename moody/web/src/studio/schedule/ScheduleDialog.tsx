/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Scheduled tasks in full, over the studio: a modal dialog with one quiet column.
 *
 * The list has this project's tasks, or every project's, in three sections: what is next, what is
 * paused, and the recent runs by day. A press on a task shows its own page in the same dialog
 * (`TaskPage.tsx`), with an arrow back; "New" and "Edit" show the form (`ScheduleForm.tsx`). A new
 * task is made in the open project, and one left unsaved is there again the next time "New" is
 * pressed, until it is saved or canceled or another project is opened.
 * @module
 */
import { useEffect, useId, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { ArrowLeft, Plus, X } from 'lucide-react';
import type { ControlPlane, Run, Social, Task } from '../../lib/api';
import { brand } from '../../lib/catalog';
import { cx } from '../../lib/cx';
import { useNow } from '../hooks';
import { ErrorNotice } from '../Notice';
import { RunLinks, TaskMark, type OpenFile } from './parts';
import { STATUS_WORDS, networkName } from './words';
import { ScheduleForm } from './ScheduleForm';
import type { Form } from './form';
import type { ScheduleView } from './SchedulePanel';
import { TaskPage } from './TaskPage';
import { useSchedule, type Scheduled } from './useSchedule';
import { dayWords, clock, ownZone, wallAt, whenWords } from './when';

/** Which tasks the list shows. */
type Scope = 'project' | 'all';

/** Props of {@link ScheduleDialog}. */
export interface ScheduleDialogProps {
  /** What it shows, or `null` while it is closed. */
  view: ScheduleView | null;
  /** Shows something else, or closes it for `null`. */
  onView: (view: ScheduleView | null) => void;
  /** The control plane. */
  client: ControlPlane | null;
  /** The open project. */
  project: { id: string; name: string };
  /** The project's own tasks. */
  own: Scheduled;
  /** The open project's socials. */
  socials: readonly Social[];
  /** The library's tags, which become links in a task's instructions. */
  tags: ReadonlySet<string>;
  /** Opens the library entry a tag names. */
  onTag: (tag: string) => void;
  /** Opens a file a run made. */
  onFile: OpenFile;
  /** Shows the turn a run was, in its project's conversation. */
  onOpenInChat: (run: Run) => void;
  /** Opens another project. */
  onOpenProject: (projectId: string) => void;
  /** Changes when the project's log says its tasks did. */
  mark: string;
  /** Called after an action on any project's task went through. */
  onChanged: () => void;
}

/**
 * Renders the dialog, its content mounted only while it is open.
 *
 * @param props The component's props.
 * @returns The dialog.
 */
export function ScheduleDialog(props: ScheduleDialogProps) {
  const { view, onView } = props;
  const ref = useRef<HTMLDialogElement>(null);
  const [draft, setDraft] = useState<Form | null>(null);
  const titleId = useId();
  const open = view !== null;
  useEffect(() => {
    const dialog = ref.current;
    if (dialog === null) {
      return;
    }
    if (open && !dialog.open) {
      dialog.showModal();
      document.getElementById(titleId)?.focus();
    } else if (!open && dialog.open) {
      dialog.close();
    }
  }, [open, titleId]);
  return createPortal(
    <dialog
      ref={ref}
      className="sched-dialog"
      aria-labelledby={titleId}
      onClose={() => {
        onView(null);
      }}
    >
      {view === null ? null : <DialogBody {...props} view={view} titleId={titleId} draft={draft} onDraft={setDraft} />}
    </dialog>,
    document.body,
  );
}

/** Props of {@link DialogBody}. */
interface DialogBodyProps extends ScheduleDialogProps {
  /** What it shows. */
  view: ScheduleView;
  /** The identifier the title takes. */
  titleId: string;
  /** The new task left unsaved, or `null`. */
  draft: Form | null;
  /** Keeps it, or drops it for `null`. */
  onDraft: (draft: Form | null) => void;
}

/**
 * Renders the bar and the view under it.
 *
 * @param props The component's props.
 * @returns The content.
 */
function DialogBody(props: DialogBodyProps) {
  const { view, onView, titleId, draft, onDraft, client, project, own, mark, onChanged } = props;
  const [scope, setScope] = useState<Scope>('project');
  const all = useSchedule(client, null, scope === 'all', mark, () => {
    void own.reload();
    onChanged();
  });
  const source = scope === 'all' ? all : own;
  const tasks = source.schedule?.tasks ?? [];
  const id = view.view === 'task' || view.view === 'edit' ? view.id : null;
  const task = id === null ? null : (tasks.find((one) => one.id === id) ?? null);
  const full = source.schedule !== null && source.schedule.active >= source.schedule.most;
  const back = (): void => {
    onView(view.view === 'edit' ? { view: 'task', id: view.id } : { view: 'list' });
  };
  return (
    <>
      <header className="sched-bar">
        <div className="sched-bar-start">
          {view.view === 'list' ? null : (
            <button type="button" className="icon-btn" aria-label="Back" title="Back" onClick={back}>
              <ArrowLeft aria-hidden="true" />
            </button>
          )}
          <h2 id={titleId} tabIndex={-1} className="sched-heading">
            Scheduled
          </h2>
        </div>
        {view.view === 'list' ? (
          <div className="sched-tabs" role="group" aria-label="Which tasks">
            {(['project', 'all'] as const).map((one) => (
              <button
                key={one}
                type="button"
                className="sched-tab"
                aria-pressed={scope === one}
                onClick={() => {
                  setScope(one);
                }}
              >
                {one === 'project' ? 'This project' : 'All projects'}
              </button>
            ))}
          </div>
        ) : null}
        <div className="sched-bar-end">
          {view.view === 'new' || view.view === 'edit' ? null : (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                onView({ view: 'new' });
              }}
            >
              <Plus className="size-3.5" aria-hidden="true" />
              New
            </button>
          )}
          <button
            type="button"
            className="icon-btn"
            aria-label="Close"
            title="Close"
            onClick={() => {
              onView(null);
            }}
          >
            <X aria-hidden="true" />
          </button>
        </div>
      </header>
      <div className="sched-scroll thin-scroll">
        <div className="sched-page">
          {source.error === null ? null : <ErrorNotice error={source.error} />}
          {view.view === 'list' ? (
            <TaskList {...props} source={source} scope={scope} />
          ) : view.view === 'new' ? (
            <ScheduleForm
              key="new"
              task={null}
              project={project}
              scheduled={own}
              client={client}
              socials={props.socials}
              draft={draft}
              onDraft={onDraft}
              full={full}
              onSaved={(saved) => {
                onDraft(null);
                setScope('project');
                onView({ view: 'task', id: saved.id });
              }}
              onCancel={() => {
                onDraft(null);
                back();
              }}
            />
          ) : task === null ? (
            <p className="sched-empty">{source.schedule === null ? 'Reading…' : 'This task is not here any more.'}</p>
          ) : view.view === 'edit' ? (
            <ScheduleForm
              key={task.id}
              task={task}
              project={project}
              scheduled={source}
              client={client}
              socials={props.socials}
              full={false}
              onSaved={back}
              onCancel={back}
            />
          ) : (
            <TaskPage {...props} key={task.id} task={task} scheduled={source} />
          )}
        </div>
      </div>
    </>
  );
}

/** Props of {@link TaskList}. */
interface TaskListProps extends DialogBodyProps {
  /** The tasks shown, and the actions over them. */
  source: Scheduled;
  /** Which tasks. */
  scope: Scope;
}

/**
 * Renders the list: next, paused, and the recent runs by day.
 *
 * @param props The component's props.
 * @returns The sections.
 */
function TaskList({ source, scope, project, onView, onFile, onOpenProject, onOpenInChat }: TaskListProps) {
  const now = useNow(true, 30_000);
  const zone = ownZone();
  const { schedule } = source;
  if (schedule === null) {
    return source.error === null ? <p className="sched-empty">Reading…</p> : null;
  }
  const next = schedule.tasks.filter((task) => task.status === 'active');
  const paused = schedule.tasks.filter((task) => task.status === 'paused');
  const days = new Map<string, Run[]>();
  for (const run of schedule.runs) {
    const day = dayWords(Date.parse(run.due_at), now, zone);
    days.set(day, [...(days.get(day) ?? []), run]);
  }
  const rows = (tasks: Task[]) => (
    <ul className="sched-list">
      {tasks.map((task) => (
        <TaskRow
          key={task.id}
          task={task}
          now={now}
          zone={zone}
          project={scope === 'all' ? { open: onOpenProject, here: project.id } : null}
          onOpen={() => {
            onView({ view: 'task', id: task.id });
          }}
        />
      ))}
    </ul>
  );
  if (next.length === 0 && paused.length === 0 && days.size === 0) {
    return (
      <p className="sched-empty">
        Nothing scheduled. Ask {brand} in the chat to do something later, or press New.
      </p>
    );
  }
  return (
    <>
      {next.length === 0 ? null : (
        <section aria-label="Next">
          <h3 className="sched-section">Next</h3>
          {rows(next)}
        </section>
      )}
      {paused.length === 0 ? null : (
        <section aria-label="Paused">
          <h3 className="sched-section">Paused</h3>
          {rows(paused)}
        </section>
      )}
      {days.size === 0 ? null : (
        <section aria-label="Recent">
          <h3 className="sched-section">Recent</h3>
          {[...days].map(([day, runs]) => (
            <div key={day}>
              <h4 className="sched-day">{day}</h4>
              <ul className="sched-list">
                {runs.map((run) => (
                  <li key={run.id} className="sched-item">
                    <div className="sched-item-main">
                      <button
                        type="button"
                        className="sched-item-title"
                        onClick={() => {
                          onView({ view: 'task', id: run.task_id });
                        }}
                      >
                        {run.task_title}
                      </button>
                      <p className="sched-item-line">
                        <span data-status={run.status}>{STATUS_WORDS[run.status]}</span>
                        {scope === 'all' ? <span>{run.project_name}</span> : null}
                      </p>
                      {run.said === null ? null : <p className="sched-said truncate">{run.said}</p>}
                      <p className="sched-item-extra">
                        <RunLinks run={run} onFile={onFile} />
                        {run.turn_id === null || run.status !== 'needs_you' ? null : (
                          <button
                            type="button"
                            className="sched-link"
                            onClick={() => {
                              onOpenInChat(run);
                            }}
                          >
                            Open in chat
                          </button>
                        )}
                      </p>
                    </div>
                    <span className="sched-item-when">{clock(wallAt(Date.parse(run.due_at), zone))}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}
    </>
  );
}

/** Props of {@link TaskRow}. */
interface TaskRowProps {
  /** The task. */
  task: Task;
  /** The moment it is now. */
  now: number;
  /** The viewer's time zone. */
  zone: string;
  /** Where every project is listed: how to open one, and the one open. */
  project: { open: (id: string) => void; here: string } | null;
  /** Opens the task. */
  onOpen: () => void;
}

/**
 * Renders a task's row: its title, a gray line of how it repeats, its project, and where it posts,
 * and at the end when it runs next. The whole row is the title's press; the project is its own link
 * above it.
 *
 * @param props The component's props.
 * @returns The list item.
 */
function TaskRow({ task, now, zone, project, onOpen }: TaskRowProps) {
  const posts = [...new Set(task.may_post.map((social) => networkName(social.network)))];
  const when = task.running
    ? 'running'
    : task.status === 'paused'
      ? 'paused'
      : task.next_run_at === null
        ? ''
        : whenWords(Date.parse(task.next_run_at), now, zone, true);
  return (
    <li className="sched-item sched-item-press">
      <span className="sched-item-mark">
        <TaskMark task={task} />
      </span>
      <div className="sched-item-main">
        <button type="button" className={cx('sched-item-title', 'sched-stretch')} onClick={onOpen}>
          {task.title}
        </button>
        <p className="sched-item-line">
          <span>{task.repeats_text ?? 'Once'}</span>
          {project === null ? null : task.project_id === project.here ? (
            <span>{task.project_name}</span>
          ) : (
            <button
              type="button"
              className="sched-project"
              onClick={() => {
                project.open(task.project_id);
              }}
            >
              {task.project_name}
            </button>
          )}
          {posts.length === 0 ? null : <span>{posts.join(', ')}</span>}
        </p>
      </div>
      <span className="sched-item-when">
        {task.running ? <span className="dot dot-busy dot-live" aria-hidden="true" /> : null}
        {when}
      </span>
    </li>
  );
}
