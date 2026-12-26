/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The dashboard's form for the growth plan: the goal, what decides it and its target, the networks, the
 * lanes, the week's limits, who makes and posts, and notes.
 *
 * What the person changes is held apart from the plan as read, so the plan read again meanwhile never
 * takes their words away, and a form nobody touched follows it. The control plane decides what a plan
 * may be, and its sentence shows beside the button; only a figure that is not a number is caught here,
 * since it could not be sent. Turning `auto` on is said in one sentence over the button before it is
 * pressed.
 * @module
 */
import { useId, useState, type SyntheticEvent } from 'react';
import { Plus, X } from 'lucide-react';
import {
  GROWTH_METRICS,
  isGrowthMetric,
  MAX_LANES,
  MAX_POSTS_PER_WEEK,
  type GrowthPlan,
  type GrowthPlanFields,
  type LaneFields,
} from '../../lib/growth';
import { brand } from '../../lib/catalog';
import { ErrorNotice } from '../Notice';
import { METRIC_NAMES, networkName } from './figures';
import { autoSentence, draftOf, fieldsOf, type PlanDraft } from './planDraft';

/** Props of {@link GrowthPlanForm}. */
interface GrowthPlanFormProps {
  /** The plan, or `null` where none is set. */
  plan: GrowthPlan | null;
  /** The networks with a connected account. */
  connected: readonly string[];
  /** Whether `auto` is open to the account. */
  autoOpen: boolean;
  /** Saves the plan. Rejects with an `ApiError`. */
  onSave: (plan: GrowthPlanFields) => Promise<void>;
}

/**
 * Renders the form.
 *
 * @param props The component's props.
 * @returns The form.
 */
export function GrowthPlanForm({ plan, connected, autoOpen, onSave }: GrowthPlanFormProps) {
  const id = useId();
  const [changed, setChanged] = useState<PlanDraft | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [notNumber, setNotNumber] = useState<'target' | 'posts' | 'credits' | null>(null);
  const [saved, setSaved] = useState(false);
  const draft = changed ?? draftOf(plan, connected);
  const networks = [...new Set([...connected, ...draft.networks])];
  const held = plan?.mode ?? 'ask';
  const mode = draft.mode ?? held;
  const turningOn = mode === 'auto' && held !== 'auto';

  /**
   * Takes a change of the form.
   *
   * @param fields The fields that changed.
   */
  function change(fields: Partial<PlanDraft>): void {
    setChanged({ ...draft, ...fields });
    setSaved(false);
    setNotNumber(null);
  }

  /**
   * Changes one lane.
   *
   * @param index The lane.
   * @param fields What changed.
   */
  function changeLane(index: number, fields: Partial<LaneFields>): void {
    change({ lanes: draft.lanes.map((lane, at) => (at === index ? { ...lane, ...fields } : lane)) });
  }

  /** Saves the plan, keeping the form as written where it is refused. */
  async function save(): Promise<void> {
    const fields = fieldsOf(draft);
    setError(null);
    if ('notNumber' in fields) {
      setNotNumber(fields.notNumber);
      return;
    }
    setBusy(true);
    try {
      await onSave(fields);
      setChanged(null);
      setSaved(true);
    } catch (failure) {
      setError(failure);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form
      noValidate
      className="plan-form"
      aria-label="Growth plan"
      onSubmit={(event: SyntheticEvent) => {
        event.preventDefault();
        void save();
      }}
    >
      <div>
        <label htmlFor={`${id}-objective`}>Your goal, in your own words</label>
        <textarea
          id={`${id}-objective`}
          className="field plan-area"
          rows={2}
          value={draft.objective}
          placeholder="More people visiting the profile from each story"
          onChange={(event) => {
            change({ objective: event.target.value });
          }}
        />
      </div>
      <div className="growth-pair">
        <div>
          <label htmlFor={`${id}-metric`}>Judged by</label>
          <select
            id={`${id}-metric`}
            className="field"
            value={draft.metric}
            onChange={(event) => {
              if (isGrowthMetric(event.target.value)) {
                change({ metric: event.target.value });
              }
            }}
          >
            {GROWTH_METRICS.map((metric) => (
              <option key={metric} value={metric}>
                {METRIC_NAMES[metric]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor={`${id}-target`}>Target over 28 days (optional)</label>
          <input
            id={`${id}-target`}
            className="field"
            inputMode="numeric"
            value={draft.target}
            aria-invalid={notNumber === 'target'}
            onChange={(event) => {
              change({ target: event.target.value });
            }}
          />
        </div>
      </div>
      <fieldset>
        <legend>Posts to</legend>
        {networks.length === 0 ? (
          <p className="text-sm text-muted">No social is connected. Connect one under Socials.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {networks.map((network) => (
              <label key={network} className="growth-check">
                <input
                  type="checkbox"
                  checked={draft.networks.includes(network)}
                  onChange={(event) => {
                    change({
                      networks: event.target.checked
                        ? [...draft.networks, network]
                        : draft.networks.filter((one) => one !== network),
                    });
                  }}
                />
                {networkName(network)}
                {connected.includes(network) ? null : <span className="text-faint">not connected</span>}
              </label>
            ))}
          </div>
        )}
      </fieldset>
      <fieldset>
        <legend>Lanes: the kinds of video, up to {MAX_LANES}</legend>
        <ul className="grid gap-2">
          {draft.lanes.map((lane, index) => (
            <li key={index} className="growth-lane">
              <input
                className="field"
                aria-label={`Lane ${index + 1} name`}
                placeholder="Micro suspense"
                value={lane.name}
                onChange={(event) => {
                  changeLane(index, { name: event.target.value });
                }}
              />
              <input
                className="field"
                aria-label={`Lane ${index + 1} note`}
                placeholder="What it is (optional)"
                value={lane.note}
                onChange={(event) => {
                  changeLane(index, { note: event.target.value });
                }}
              />
              <button
                type="button"
                className="icon-btn"
                aria-label={`Remove lane ${index + 1}`}
                title="Remove"
                disabled={draft.lanes.length === 1}
                onClick={() => {
                  change({ lanes: draft.lanes.filter((_, at) => at !== index) });
                }}
              >
                <X aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
        {draft.lanes.length >= MAX_LANES ? null : (
          <button
            type="button"
            className="btn btn-quiet btn-sm mt-2"
            onClick={() => {
              change({ lanes: [...draft.lanes, { name: '', note: '' }] });
            }}
          >
            <Plus className="size-3.5" aria-hidden="true" />
            Add a lane
          </button>
        )}
      </fieldset>
      <div className="growth-pair">
        <div>
          <label htmlFor={`${id}-posts`}>Posts a week (1 to {MAX_POSTS_PER_WEEK})</label>
          <input
            id={`${id}-posts`}
            className="field"
            inputMode="numeric"
            value={draft.posts}
            aria-invalid={notNumber === 'posts'}
            onChange={(event) => {
              change({ posts: event.target.value });
            }}
          />
        </div>
        <div>
          <label htmlFor={`${id}-credits`}>Credits a week, at most</label>
          <input
            id={`${id}-credits`}
            className="field"
            inputMode="numeric"
            value={draft.credits}
            aria-invalid={notNumber === 'credits'}
            onChange={(event) => {
              change({ credits: event.target.value });
            }}
          />
        </div>
      </div>
      <fieldset>
        <legend>Who makes and posts</legend>
        <div className="growth-modes">
          <label className="growth-mode">
            <input
              type="radio"
              name={`${id}-mode`}
              checked={mode === 'ask'}
              onChange={() => {
                change({ mode: held === 'ask' ? null : 'ask' });
              }}
            />
            <span>
              <strong>Ask me each time</strong>
              <span>
                {brand} reads the numbers by itself and starts nothing. You approve each video on its take card and each post
                on its post card.
              </span>
            </span>
          </label>
          <label className="growth-mode" data-closed={!autoOpen}>
            <input
              type="radio"
              name={`${id}-mode`}
              checked={mode === 'auto'}
              disabled={!autoOpen && mode !== 'auto'}
              aria-describedby={autoOpen ? undefined : `${id}-closed`}
              onChange={() => {
                change({ mode: held === 'auto' ? null : 'auto' });
              }}
            />
            <span>
              <strong>{brand} makes and posts on its own, within these limits</strong>
              <span>
                {brand} also starts reviews by itself, and makes and posts without asking, only on the networks above. It never
                touches paid ads: every ad change still asks.
              </span>
              {autoOpen ? null : (
                <span id={`${id}-closed`} className="text-warn">
                  Not open to your account yet: it is limited to the team’s accounts for now.
                </span>
              )}
            </span>
          </label>
        </div>
      </fieldset>
      <div>
        <label htmlFor={`${id}-notes`}>What to avoid or prefer</label>
        <textarea
          id={`${id}-notes`}
          className="field plan-area"
          rows={2}
          value={draft.notes}
          onChange={(event) => {
            change({ notes: event.target.value });
          }}
        />
      </div>
      {mode === 'auto' ? (
        <p className="growth-consent">{autoSentence(draft)} Pause stops it before its next video or post.</p>
      ) : null}
      <div className="flex flex-wrap items-center gap-3">
        <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
          {turningOn ? 'Save and turn it on' : 'Save the plan'}
        </button>
        <span role="status" className="text-xs text-muted">
          {saved ? 'Saved.' : notNumber === null ? '' : `The ${notNumber} must be a number.`}
        </span>
      </div>
      {error === null ? null : <ErrorNotice error={error} />}
    </form>
  );
}
