/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent view's trial of a request: what code decides for it under the settings on the page, saved or not,
 * and, when asked, what the model does first.
 *
 * The first costs nothing. The second is one request to the model at the deployment's expense, so it is made
 * only on a click and its cost is said before and after; none of what the model calls is run.
 * @module
 */
import { FlaskConical, Sparkles } from 'lucide-react';
import { useState } from 'react';
import { usd } from '../lib/format';
import type { AdminClient } from './api';
import { Pick, Tag } from './AgentControls';
import type { Controls, FirstStep, Preview, Workings } from './workings';

/** What was answered for a request, with the settings it was answered under. */
interface Answer<T> {
  /** The words, the kind of project, and the settings. */
  of: string;
  /** What came back. */
  value: T;
}

/** Props of {@link TryIt}. */
interface TryItProps {
  /** Asks the control plane. */
  client: AdminClient;
  /** What the agent has. */
  workings: Workings;
  /** The settings to try, saved or not. */
  draft: Controls;
  /** Whether they differ from those in use. */
  unsaved: boolean;
  /** Says what went wrong, or closes the page on a refused password. */
  wordsOf: (error: unknown) => string;
}

/**
 * Renders the ways a request was scored against.
 *
 * @param props The component's props.
 * @param props.preview What code decided.
 * @returns The scores.
 */
function Scores({ preview }: { preview: Preview }) {
  const most = Math.max(preview.fits, ...preview.ways.map((way) => way.score));
  return (
    <section className="admin-card" aria-label="Ways of making, scored">
      <h2 className="admin-ways-title">Ways of making, scored</h2>
      <p className="admin-note">
        {preview.picked === null
          ? `None reaches ${String(preview.fits)} points, so the model chooses alone.`
          : `The best is suggested where it reaches ${String(preview.fits)} points. This applies when the agent asks for a route.`}
      </p>
      {preview.ways.length === 0 ? (
        <p className="admin-empty">No way shares a word with this request.</p>
      ) : (
        <ol className="admin-scores">
          {preview.ways.map((way) => (
            <li key={way.id}>
              <span className="admin-way-name">
                {way.name}
                {way.id === preview.picked && <Tag lit>Suggested</Tag>}
              </span>
              <span className="admin-score">
                <span className="admin-score-bar" aria-hidden="true">
                  <span style={{ width: `${String(Math.round((way.score / most) * 100))}%` }} />
                </span>
                <span className="admin-score-number">
                  {way.score.toFixed(1)}
                  {way.weight !== 1 && <span className="admin-sub">{` (${way.base.toFixed(1)} × ${String(way.weight)})`}</span>}
                </span>
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

/**
 * Renders a trial of a request.
 *
 * @param props The component's props.
 * @returns The form and its answers.
 */
export function TryIt({ client, workings, draft, unsaved, wordsOf }: TryItProps) {
  const [text, setText] = useState('Make a cinematic film about a chess player');
  const [discipline, setDiscipline] = useState(workings.disciplines.find(({ id }) => id === 'media')?.id ?? workings.disciplines[0]?.id ?? '');
  const [preview, setPreview] = useState<Answer<Preview> | null>(null);
  const [step, setStep] = useState<Answer<FirstStep> | null>(null);
  const [busy, setBusy] = useState<'preview' | 'ask' | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const tried = { text, discipline, controls: draft };
  const asked = JSON.stringify(tried);

  /**
   * Works out what code decides.
   */
  const see = (): void => {
    setBusy('preview');
    setProblem(null);
    client
      .previewAgent(tried)
      .then(
        (value) => {
          setPreview({ of: asked, value });
        },
        (error: unknown) => {
          setProblem(wordsOf(error));
        },
      )
      .finally(() => {
        setBusy(null);
      });
  };

  /**
   * Asks the model for its first step.
   */
  const ask = (): void => {
    setBusy('ask');
    setProblem(null);
    client
      .askAgent(tried)
      .then(
        (value) => {
          setStep({ of: asked, value });
        },
        (error: unknown) => {
          setProblem(wordsOf(error));
        },
      )
      .finally(() => {
        setBusy(null);
      });
  };

  const decided = preview?.value;
  return (
    <>
      <section className="admin-card admin-form" aria-label="Try a request">
        <label className="admin-form-field">
          <span className="admin-form-label">What a person would write</span>
          <textarea
            className="field admin-words"
            rows={3}
            maxLength={4000}
            value={text}
            onChange={(event) => {
              setText(event.target.value);
            }}
          />
        </label>
        <div className="admin-form-row">
          <Pick
            label="Kind of project"
            shown
            value={discipline}
            choices={workings.disciplines.map(({ id, name }) => ({ value: id, label: name }))}
            onChange={setDiscipline}
          />
          <button type="button" className="btn btn-primary btn-sm" disabled={busy !== null || text.trim() === ''} onClick={see}>
            <FlaskConical className="size-4" aria-hidden="true" />
            {busy === 'preview' ? 'Working it out…' : 'See what it decides'}
          </button>
        </div>
        <p className="admin-form-hint">
          Free, and nothing runs. {unsaved ? 'It uses your unsaved changes.' : 'It uses the settings in use.'}
        </p>
        <p className="admin-form-refused" role="alert">
          {problem}
        </p>
      </section>
      {decided !== undefined && preview !== null && (
        <>
          {preview.of !== asked && <p className="admin-note">You changed something since. See again for the new answer.</p>}
          <Scores preview={decided} />
          <section className="admin-card admin-tables" aria-label="What the model is given">
            <h2 className="admin-ways-title">What the model is given</h2>
            <p className="admin-note">
              About {(decided.tokens.prompt + decided.tokens.tools).toLocaleString('en-US')} tokens before the person’s words:{' '}
              {decided.tokens.prompt.toLocaleString('en-US')} of instructions and {decided.tokens.tools.toLocaleString('en-US')} of tools.
            </p>
            <details>
              <summary>{decided.skills.length} skills, in order</summary>
              <p className="admin-said">{decided.skills.map((skill) => skill.name).join(', ')}</p>
            </details>
            <details>
              <summary>
                {decided.carried.length} tools in full{decided.searched.length > 0 && `, ${String(decided.searched.length)} to search for`}
              </summary>
              <p className="admin-said">{decided.carried.join(', ')}</p>
              {decided.searched.length > 0 && <p className="admin-said">To search for: {decided.searched.join(', ')}</p>}
            </details>
            <details>
              <summary>{decided.agents.length} subagents</summary>
              <p className="admin-said">{decided.agents.join(', ')}</p>
            </details>
            <details>
              <summary>The whole prompt</summary>
              <pre className="admin-prompt">{decided.prompt}</pre>
            </details>
          </section>
          <section className="admin-card admin-tables" aria-label="The model’s first step">
            <h2 className="admin-ways-title">The model’s first step</h2>
            <div className="admin-form-row">
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                disabled={busy !== null || text.trim() === '' || decided.asks === null}
                onClick={ask}
              >
                <Sparkles className="size-4" aria-hidden="true" />
                {busy === 'ask' ? 'Asking…' : 'Ask the model'}
              </button>
              <p className="admin-form-hint">
                {decided.asks === null
                  ? 'No model is set up to ask.'
                  : `One paid request to ${decided.asks.model}, from about ${usd(decided.asks.usd)}. It shows what it would do and runs none of it.`}
              </p>
            </div>
            {step !== null && (
              <div className="admin-form-preview" aria-live="polite">
                {step.of !== asked && <p className="admin-form-hint">This was for other words or settings.</p>}
                {step.value.calls.map((call, index) => (
                  <div key={`${call.tool}:${String(index)}`}>
                    <p className="admin-way-name">
                      {call.tool}
                      <Tag lit>Called</Tag>
                    </p>
                    <pre className="admin-prompt">{JSON.stringify(call.arguments, null, 2)}</pre>
                  </div>
                ))}
                {step.value.words !== '' && <p className="admin-said">{step.value.words}</p>}
                <p className="admin-form-hint">
                  {step.value.model}, {step.value.tokens.input.toLocaleString('en-US')} tokens read and{' '}
                  {step.value.tokens.output.toLocaleString('en-US')} written, {usd(step.value.cost_usd)}.
                </p>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
