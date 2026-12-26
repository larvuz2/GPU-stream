/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The form that makes a scheduled task or changes one (`form.ts` holds what it sends).
 *
 * What Moody should do, how often, then only the inputs that choice needs, the socials it may post
 * to, whether it may make video unasked, a sentence that says the choice back, and that a run spends
 * credits. Save stays disabled with the reason beside it. Every control is a native one or a switch, so the keyboard and
 * a screen reader reach it all. A new task keeps the browser's time zone and a changed one its own.
 * @module
 */
import { useEffect, useId, useState, type ReactNode } from 'react';
import { WEEK_DAYS, type ControlPlane, type Social, type Task, type TaskSocial, type WeekDay } from '../../lib/api';
import { brand } from '../../lib/catalog';
import { cx } from '../../lib/cx';
import { useNow } from '../hooks';
import { describeError } from '../messages';
import { SocialMark } from '../SocialMarks';
import { connected } from '../useAccount';
import { postsAs } from '../useSocials';
import {
  MAX_INSTRUCTIONS,
  MAX_TITLE,
  OFTEN,
  WHENS,
  blockedBy,
  changeBody,
  createBody,
  formOf,
  newForm,
  runAt,
  sentence,
  type Form,
  type Often,
  type When,
} from './form';
import { networkName } from './words';
import type { Scheduled } from './useSchedule';
import { ownZone, wallAt, zoneWords } from './when';

const OFTEN_WORDS: Readonly<Record<Often, string>> = {
  once: 'Once',
  hourly: 'Hourly',
  daily: 'Daily',
  weekdays: 'Weekdays',
  weekly: 'Weekly',
  monthly: 'Monthly',
};
const WHEN_WORDS: Readonly<Record<When, string>> = {
  hour: 'In 1 hour',
  tonight: 'Tonight',
  morning: 'Tomorrow morning',
  pick: 'Pick a time',
};
const DAY_LETTERS: Readonly<Record<WeekDay, string>> = {
  mon: 'Mon',
  tue: 'Tue',
  wed: 'Wed',
  thu: 'Thu',
  fri: 'Fri',
  sat: 'Sat',
  sun: 'Sun',
};

/** Props of {@link ScheduleForm}. */
interface ScheduleFormProps {
  /** The task changed, or `null` to make one. */
  task: Task | null;
  /** The open project, which a new task is made in. */
  project: { id: string; name: string };
  /** The actions. */
  scheduled: Scheduled;
  /** The control plane. */
  client: ControlPlane | null;
  /** The open project's socials. */
  socials: readonly Social[];
  /** What a form left unsaved held, which this one starts from. */
  draft?: Form | null;
  /** Called with what the form holds at each change. */
  onDraft?: (form: Form) => void;
  /** Whether the account has as many active tasks as it may. */
  full: boolean;
  /** Called once it is saved, with the task. */
  onSaved: (task: Task) => void;
  /** Leaves the form. */
  onCancel: () => void;
}

/**
 * The socials the task's project has connected, with those the task names that are no longer listed.
 *
 * @param client The control plane.
 * @param projectId The task's project.
 * @param open The open project.
 * @param here The open project's socials.
 * @param named The socials the task may post to.
 * @returns The socials to choose from.
 */
function useChoices(
  client: ControlPlane | null,
  projectId: string,
  open: string,
  here: readonly Social[],
  named: readonly TaskSocial[],
): readonly { id: string; network: string; name: string; handle?: string | null }[] {
  const [other, setOther] = useState<readonly Social[]>([]);
  useEffect(() => {
    if (projectId === open) {
      return;
    }
    let live = true;
    connected(client)
      .socials(projectId)
      .then((list) => {
        if (live) {
          setOther(list);
        }
      })
      .catch(() => {
        // The socials the task already names are still offered below.
      });
    return () => {
      live = false;
    };
  }, [client, projectId, open]);
  const list = projectId === open ? here : other;
  return [...list, ...named.filter((social) => !list.some((one) => one.id === social.id))];
}

/** Props of {@link Choice}. */
interface ChoiceProps {
  /** The radio or checkbox group's name. */
  name: string;
  /** Which kind. */
  type: 'radio' | 'checkbox';
  /** Whether it is chosen. */
  checked: boolean;
  /** Chooses it. */
  onChange: () => void;
  /** Its words. */
  children: ReactNode;
}

/**
 * Renders a chip that is a native radio button or checkbox.
 *
 * @param props The component's props.
 * @returns The label.
 */
function Choice({ name, type, checked, onChange, children }: ChoiceProps) {
  return (
    <label className="sched-chip">
      <input type={type} name={name} checked={checked} onChange={onChange} />
      <span>{children}</span>
    </label>
  );
}

/**
 * Renders the form.
 *
 * @param props The component's props.
 * @returns The form.
 */
export function ScheduleForm({
  task,
  project,
  scheduled,
  client,
  socials,
  draft,
  onDraft,
  full,
  onSaved,
  onCancel,
}: ScheduleFormProps) {
  const now = useNow(true, 30_000);
  const [form, setForm] = useState<Form>(
    () => draft ?? (task === null ? newForm(ownZone(), Date.now()) : formOf(task, Date.now())),
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ids = useId();
  const choices = useChoices(client, task?.project_id ?? project.id, project.id, socials, task?.may_post ?? []);
  const set = (change: Partial<Form>): void => {
    const next = { ...form, ...change };
    setForm(next);
    onDraft?.(next);
  };
  // A new task counts against the account's cap, a change of one does not.
  const blocked =
    blockedBy(form, now) ?? (full ? 'As many tasks as you may have are active. Pause or delete one first.' : null);
  const said = sentence(form, now);
  const today = wallAt(now, form.zone);
  const tonightPast = (runAt({ ...form, when: 'tonight' }, now) ?? 0) <= now;

  const save = async (): Promise<void> => {
    setSaving(true);
    setError(null);
    try {
      if (task === null) {
        onSaved(await scheduled.create(project.id, createBody(form, Date.now())));
      } else {
        const changes = changeBody(task, form, Date.now());
        onSaved(Object.keys(changes).length === 0 ? task : await scheduled.change(task, changes));
      }
    } catch (failure) {
      setError(describeError(failure));
    } finally {
      setSaving(false);
    }
  };

  const nameField = (
    <div>
      <label className="sched-label" htmlFor={`${ids}title`}>
        Name
      </label>
      <input
        id={`${ids}title`}
        className="field field-sm"
        value={form.title}
        maxLength={MAX_TITLE}
        placeholder={task === null ? 'Optional: the first words are used' : undefined}
        onChange={(event) => {
          set({ title: event.target.value });
        }}
      />
    </div>
  );

  return (
    <form
      className="sched-form"
      aria-label={task === null ? 'New task' : 'Edit task'}
      onSubmit={(event) => {
        event.preventDefault();
        if (blocked === null && !saving) {
          void save();
        }
      }}
    >
      {task === null ? null : nameField}
      <div>
        <label className="sched-label" htmlFor={`${ids}do`}>
          What should {brand} do?
        </label>
        <textarea
          id={`${ids}do`}
          className="field sched-area"
          rows={3}
          autoFocus
          value={form.instructions}
          maxLength={MAX_INSTRUCTIONS}
          placeholder="Post the teaser to TikTok with a short caption."
          onChange={(event) => {
            set({ instructions: event.target.value });
          }}
        />
      </div>
      {task === null ? nameField : null}
      <fieldset>
        <legend className="sched-label">Repeat</legend>
        <div className="sched-chips">
          {OFTEN.map((often) => (
            <Choice
              key={often}
              type="radio"
              name={`${ids}often`}
              checked={form.often === often}
              onChange={() => {
                set({ often });
              }}
            >
              {OFTEN_WORDS[often]}
            </Choice>
          ))}
        </div>
      </fieldset>
      <fieldset>
        <legend className="sched-label">When</legend>
        {form.often === 'once' ? (
          <div className="sched-chips">
            {WHENS.map((when) =>
              when === 'tonight' && tonightPast ? null : (
                <Choice
                  key={when}
                  type="radio"
                  name={`${ids}when`}
                  checked={form.when === when}
                  onChange={() => {
                    set({ when });
                  }}
                >
                  {WHEN_WORDS[when]}
                </Choice>
              ),
            )}
          </div>
        ) : null}
        <div className={cx('sched-inputs', form.often === 'once' && form.when !== 'pick' && 'hidden')}>
          {form.often === 'once' ? (
            <input
              type="date"
              className="field field-sm"
              aria-label="Date"
              value={form.date}
              min={`${String(today.year)}-${String(today.month).padStart(2, '0')}-${String(today.day).padStart(2, '0')}`}
              onChange={(event) => {
                set({ date: event.target.value });
              }}
            />
          ) : null}
          {form.often === 'hourly' ? (
            <label className="sched-inline">
              Every
              <input
                type="number"
                className="field field-sm sched-number"
                min={1}
                max={24}
                value={Number.isNaN(form.interval) ? '' : form.interval}
                onChange={(event) => {
                  set({ interval: event.target.valueAsNumber });
                }}
              />
              hours
            </label>
          ) : null}
          {form.often === 'weekly' ? (
            <div className="sched-chips" role="group" aria-label="Days">
              {WEEK_DAYS.map((day) => (
                <Choice
                  key={day}
                  type="checkbox"
                  name={`${ids}days`}
                  checked={form.days.includes(day)}
                  onChange={() => {
                    set({ days: form.days.includes(day) ? form.days.filter((one) => one !== day) : [...form.days, day] });
                  }}
                >
                  {DAY_LETTERS[day]}
                </Choice>
              ))}
            </div>
          ) : null}
          {form.often === 'monthly' ? (
            <label className="sched-inline">
              On day
              <input
                type="number"
                className="field field-sm sched-number"
                min={1}
                max={31}
                value={Number.isNaN(form.monthDay) ? '' : form.monthDay}
                onChange={(event) => {
                  set({ monthDay: event.target.valueAsNumber });
                }}
              />
            </label>
          ) : null}
          {form.often === 'hourly' ? null : (
            <label className="sched-inline">
              <span className={form.often === 'once' ? 'sr-only' : undefined}>At</span>
              <input
                type="time"
                className="field field-sm"
                value={form.time}
                onChange={(event) => {
                  set({ time: event.target.value });
                }}
              />
            </label>
          )}
        </div>
      </fieldset>
      <fieldset>
        <legend className="sched-label">May post to</legend>
        {choices.length > 0 && form.mayPost.length === 0 ? (
          <p className="sched-meta mb-2">Off, {brand} prepares the post and leaves it for you.</p>
        ) : null}
        {choices.length === 0 ? (
          <p className="sched-meta">No social is connected. Connect one under Socials to let a task post.</p>
        ) : (
          <ul className="sched-toggles">
            {choices.map((social) => {
              const on = form.mayPost.includes(social.id);
              const name = `${postsAs({ ...social, handle: social.handle ?? null })} on ${networkName(social.network)}`;
              return (
                <li key={social.id}>
                  <SocialMark network={social.network} name={networkName(social.network)} />
                  <span className="truncate">{name}</span>
                  <Switch
                    label={`May post to ${name}`}
                    on={on}
                    onToggle={() => {
                      set({ mayPost: on ? form.mayPost.filter((id) => id !== social.id) : [...form.mayPost, social.id] });
                    }}
                  />
                </li>
              );
            })}
          </ul>
        )}
      </fieldset>
      <ul className="sched-toggles">
        <li>
          <span>May make video without showing me first</span>
          <Switch
            label="May make video without showing me first"
            on={form.mayMakeVideo}
            onToggle={() => {
              set({ mayMakeVideo: !form.mayMakeVideo });
            }}
          />
        </li>
      </ul>
      <p className="sched-sentence" aria-live="polite">
        {said ?? `Times are in ${zoneWords(form.zone)}.`}
      </p>
      <p className="sched-meta">Each run spends credits, as a message in the chat does.</p>
      {error === null ? null : (
        <p className="text-sm text-bad" role="alert">
          {error}
        </p>
      )}
      <div className="sched-actions">
        <button type="submit" className="btn btn-primary btn-sm" disabled={blocked !== null || saving} aria-describedby={`${ids}why`}>
          {saving ? 'Saving…' : 'Save'}
        </button>
        <button type="button" className="btn btn-ghost btn-sm" onClick={onCancel}>
          Cancel
        </button>
        <span id={`${ids}why`} className="sched-meta">
          {blocked}
        </span>
      </div>
    </form>
  );
}

/** Props of {@link Switch}. */
interface SwitchProps {
  /** What it switches, for assistive technology. */
  label: string;
  /** Whether it is on. */
  on: boolean;
  /** Turns it on or off. */
  onToggle: () => void;
}

/**
 * Renders a switch.
 *
 * @param props The component's props.
 * @returns The switch.
 */
function Switch({ label, on, onToggle }: SwitchProps) {
  return (
    <button type="button" role="switch" aria-checked={on} aria-label={label} className="switch sched-switch" onClick={onToggle}>
      <span className="switch-knob" />
    </button>
  );
}
