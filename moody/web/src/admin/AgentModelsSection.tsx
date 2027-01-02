/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent models section (`GET /v1/admin/models`, `PUT /v1/admin/models/{role}`): the model a
 * turn runs on where its person chose none, and the builder model, each picked from the Claude
 * models on offer with their prices.
 *
 * A pick is saved as it is made. "Automatic" leaves the choice to the control plane's
 * configuration and says which model that is. A model discovered since the catalog was written is
 * marked new, and one that is in neither role is announced with its price and a button that makes
 * it the default. Prices are the provider's per million tokens, before any margin.
 * @module
 */
import { Check } from 'lucide-react';
import { useEffect, useState } from 'react';
import { usd } from '../lib/format';
import { AdminError, type AdminClient, type AgentModel, type AgentModels, type ModelRole, type ModelRoleName } from './api';

/** The roles a model is picked for, with each one's label. */
const ROLES: readonly { name: ModelRoleName; label: string }[] = [
  { name: 'default', label: 'Default model' },
  { name: 'balanced', label: 'Builder model' },
  { name: 'free', label: 'Model for accounts that have not paid' },
];

/** Where the last save stands: none, saving, saved, or refused and why. */
type SaveState = { kind: 'idle' } | { kind: 'saving' } | { kind: 'saved' } | { kind: 'refused'; message: string };

/** Props of {@link AgentModelsSection}. */
export interface AgentModelsSectionProps {
  /** Reads and writes the models. */
  client: AdminClient;
  /** Changes when the page is to be read again. */
  readKey: string;
  /** Closes the page on a refused password. */
  onPasswordRefused: (error: unknown) => void;
}

/**
 * Words a model's price.
 *
 * @param model The model.
 * @returns Text such as `$4 in, $20 out`.
 */
function cost(model: AgentModel): string {
  return `${usd(model.input)} in, ${usd(model.output)} out`;
}

/**
 * Names what a role runs on with nothing picked.
 *
 * @param models The models on offer.
 * @param role The role.
 * @returns The model's label, or what the builder follows.
 */
function automatic(models: AgentModel[], role: ModelRole): string {
  if (role.automatic === 'inherit') {
    return 'Same as the default';
  }
  return models.find((model) => model.id === role.automatic)?.label ?? role.automatic;
}

/**
 * Renders the section.
 *
 * @param props The component's props.
 * @returns The section.
 */
export function AgentModelsSection({ client, readKey, onPasswordRefused }: AgentModelsSectionProps) {
  const [report, setReport] = useState<AgentModels | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [state, setState] = useState<SaveState>({ kind: 'idle' });

  useEffect(() => {
    let current = true;
    client.agentModels().then(
      (read) => {
        if (current) {
          setReport(read);
          setProblem(null);
        }
      },
      (error: unknown) => {
        if (!current) {
          return;
        }
        if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
          onPasswordRefused(error);
        } else {
          setProblem(error instanceof Error ? error.message : 'The models could not be read.');
        }
      },
    );
    return () => {
      current = false;
    };
  }, [client, readKey, onPasswordRefused]);

  /**
   * Saves a role's model and says how it went.
   *
   * @param role The role.
   * @param model The model's id, or empty for automatic.
   */
  const save = (role: ModelRoleName, model: string): void => {
    setState({ kind: 'saving' });
    client.setAgentModel(role, model).then(
      (saved) => {
        setReport(saved);
        setState({ kind: 'saved' });
      },
      (error: unknown) => {
        if (error instanceof AdminError && (error.status === 401 || error.status === 429)) {
          onPasswordRefused(error);
        }
        setState({
          kind: 'refused',
          message: `Not saved: ${error instanceof Error ? error.message : 'the control plane did not answer.'}`,
        });
      },
    );
  };

  const fresh = report?.models.filter(
    (model) => model.new && model.id !== report.default.model && model.id !== report.balanced.model,
  );

  return (
    <section className="admin-card admin-models" aria-labelledby="models-title">
      <div className="admin-pricing-head">
        <h2 id="models-title" className="admin-pricing-title">
          Agent models
        </h2>
        <p className="admin-note">
          For everyone who has not picked a model, from their next turn. Prices are per million tokens, before margin.
        </p>
      </div>
      {fresh?.map((model) => (
        <div key={model.id} className="admin-models-new">
          <p>{`${model.label} is available. ${cost(model)} per million tokens.`}</p>
          <button
            type="button"
            className="btn btn-quiet btn-sm"
            disabled={state.kind === 'saving'}
            onClick={() => {
              save('default', model.id);
            }}
          >
            Make default
          </button>
        </div>
      ))}
      {report === null ? (
        <p className="admin-pricing-pending">{problem ?? '—'}</p>
      ) : (
        <div className="admin-models-roles">
          {ROLES.map(({ name, label }) => {
            const role = report[name];
            return role === undefined ? null : (
            <label key={name} className="admin-form-row">
              <span className="admin-form-label">{label}</span>
              <select
                className="field admin-form-input"
                value={role.chosen}
                disabled={state.kind === 'saving'}
                onChange={(event) => {
                  save(name, event.target.value);
                }}
              >
                <option value="">{`Automatic (${automatic(report.models, role)})`}</option>
                {report.models.map((model) => (
                  <option key={model.id} value={model.id}>
                    {`${model.label}${model.new ? ' (New)' : ''} · ${cost(model)}`}
                  </option>
                ))}
              </select>
            </label>
            );
          })}
        </div>
      )}
      <div className="admin-margin-note" aria-live="polite">
        {state.kind === 'saving' && 'Saving…'}
        {state.kind === 'saved' && (
          <span className="admin-margin-saved">
            <Check className="size-3.5" aria-hidden="true" /> Saved
          </span>
        )}
        {state.kind === 'refused' && <span className="admin-margin-refused">{state.message}</span>}
      </div>
    </section>
  );
}
