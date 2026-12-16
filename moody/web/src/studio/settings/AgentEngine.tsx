/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The agent's engine and model, as the Agent tab of Settings offers them.
 *
 * Both are the catalog's settings (`agent_loop`, `agent_model`), saved as the others are, but what
 * they offer is the control plane's: the loops the deployment allows and the models of the
 * providers it has a key for (`AgentChoices`, read from `GET /v1/agent/models`).
 *
 * The engine is the loop a turn runs on: Claude Code, the Claude Agent SDK's, or Moody's own. Only
 * the loops the control plane returns are offered, each with its own line of help, so a
 * deployment that switched one off shows the other alone; a saved engine it no longer allows is
 * said to be, with the one turns run on instead.
 *
 * The model is chosen from a list under a search box: "Default", the deployment's own model,
 * first (kept as the empty string, so the account follows the deployment where its default moves),
 * then the models the catalog features, then the rest by provider. Each row names the model and
 * its provider, what a million tokens cost read and written, and how many tokens it reads at once.
 * Only the models the chosen engine runs are offered (Claude Code runs Anthropic's alone), and the
 * models of the person's ChatGPT plan where one is connected: those are a group of their own
 * whatever the engine, each saying it is included in the plan where the others say what they
 * cost, and choosing one the engine does not run saves Moody's engine with it in one change
 * (`modelChoice` in `chatgptPlan.ts`). While the model saved is one of the plan's and runs, a line
 * over the list says the plan is in use and links to ChatGPT's usage settings. A saved
 * model the engine does not run, or that the control plane no longer offers, is never rewritten
 * here, since the person may switch the engine back and the control plane already gives such a
 * turn the default: a notice beside the list says which model the turns use instead. A search
 * that also matches models of another engine says how many, and which engine runs them.
 *
 * The list is a listbox. The Tab key reaches it once, on the model chosen; the arrow keys, Home,
 * and End move between the models, Enter or Space chooses one, and a letter typed goes back to
 * the search box, as Up does from the first row. The arrows move the focus and never the choice,
 * since a choice is saved the moment it is made.
 * @module
 */
import { useId, useRef, useState, type KeyboardEvent } from 'react';
import { Check, Search } from 'lucide-react';
import type { AgentLoopOption, AgentModel, AgentModels, SettingValue } from '../../lib/api';
import { AGENT_LOOP_SETTING, catalog } from '../../lib/catalog';
import { contextText, tokenPrice } from '../../lib/format';
import {
  isPlanModel,
  listedModels,
  MANAGE_USAGE_URL,
  modelChoice,
  PLAN_GROUP_LABEL,
  PLAN_PRICE_TEXT,
  PLAN_PROVIDER_LABEL,
} from '../chatgptPlan';
import { describeError } from '../messages';
import { Notice } from '../Notice';
import { loopName, modelName, providerName } from '../present';
import type { ControlProps } from './CatalogSettings';

/** The value of the model setting that leaves the choice to the deployment. */
const DEFAULT_MODEL = '';

/**
 * The loop a turn runs on: the one saved, where the control plane allows it, else its default.
 *
 * @param saved The engine setting's value.
 * @param offer What the control plane offers.
 * @returns The loop's value.
 */
function loopInUse(saved: SettingValue | undefined, offer: AgentModels): string {
  return typeof saved === 'string' && offer.loops.some((loop) => loop.value === saved) ? saved : offer.default_loop;
}

/** Props of {@link SettingHead}. */
interface SettingHeadProps {
  /** The setting's label. */
  label: string;
  /** Its line of help. */
  help: string;
  /** The `id` the label is given. */
  labelId: string;
  /** The `id` the help is given. */
  helpId: string;
}

/**
 * Renders a setting's label and line of help.
 *
 * @param props The component's props.
 * @returns The two lines.
 */
function SettingHead({ label, help, labelId, helpId }: SettingHeadProps) {
  return (
    <>
      <p id={labelId} className="text-sm font-medium">
        {label}
      </p>
      <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
        {help}
      </p>
    </>
  );
}

/**
 * Renders the choice of the agent's engine: its label and help, and a card per loop the control
 * plane offers, each with its own line of help.
 *
 * Until the control plane has answered, the cards are a placeholder of their size; where it did
 * not answer, the catalog's loops are offered and the control plane refuses one it does not allow.
 *
 * @param props The component's props.
 * @returns The setting.
 */
export function EngineControl({ setting, value, busy, onChange, agent }: ControlProps) {
  const helpId = useId();
  const optionId = useId();
  const offer = agent?.offer ?? null;
  const loops: readonly AgentLoopOption[] = offer?.loops ?? catalog.agent.loops;
  const saved = typeof value === 'string' ? value : '';
  // Where the deployment does not allow the loop saved, the one turns run on instead.
  const instead = offer === null || loops.some((loop) => loop.value === saved) ? null : offer.default_loop;
  return (
    <fieldset aria-describedby={helpId} aria-busy={busy}>
      <legend className="text-sm font-medium">{setting.label}</legend>
      <p id={helpId} className="mt-1 text-sm leading-relaxed text-muted">
        {setting.help}
      </p>
      {instead === null ? null : (
        <div className="mt-3">
          <Notice tone="warn">
            {loopName(saved, offer)} is not offered here, so your turns run on {loopName(instead, offer)}.
          </Notice>
        </div>
      )}
      {agent?.availability === 'loading' ? (
        <div className="mt-3 h-20 animate-pulse rounded-xl bg-white/[0.04]" aria-label="Loading the engines" />
      ) : (
        <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
          {loops.map((loop, index) => (
            <label key={loop.value} className="choice items-start gap-3 p-3.5">
              <input
                type="radio"
                className="sr-only"
                name={setting.id}
                value={loop.value}
                checked={saved === loop.value}
                aria-labelledby={`${optionId}-${index}-name`}
                aria-describedby={`${optionId}-${index}-help`}
                onChange={() => {
                  if (!busy) {
                    onChange(loop.value);
                  }
                }}
              />
              <span className="choice-mark mt-0.5" aria-hidden="true" />
              <span className="min-w-0">
                <span id={`${optionId}-${index}-name`} className="block text-sm font-medium">
                  {loop.label}
                </span>
                <span id={`${optionId}-${index}-help`} className="mt-1 block text-xs leading-relaxed text-muted">
                  {loop.help}
                </span>
              </span>
            </label>
          ))}
        </div>
      )}
    </fieldset>
  );
}

/**
 * Renders the choice of the agent's model: its label and help, and the list to choose from once
 * the control plane has said what it offers.
 *
 * @param props The component's props.
 * @returns The setting, or nothing where no control plane is connected.
 */
export function ModelControl({ setting, value, busy, onChangeSettings, shown, agent }: ControlProps) {
  const labelId = useId();
  const helpId = useId();
  if (agent === null || agent.availability === 'offline') {
    return null;
  }
  const head = <SettingHead label={setting.label} help={setting.help} labelId={labelId} helpId={helpId} />;
  if (agent.offer === null || agent.availability === 'loading') {
    return (
      <div>
        {head}
        {agent.availability === 'missing' ? (
          <p className="mt-3 text-sm text-faint">This control plane offers no choice of model yet.</p>
        ) : agent.availability === 'failed' ? (
          <div className="mt-3">
            <Notice
              tone="bad"
              action={
                <button type="button" className="btn btn-ghost btn-sm" onClick={agent.reload}>
                  Try again
                </button>
              }
            >
              {describeError(agent.error)}
            </Notice>
          </div>
        ) : (
          <div className="mt-3 h-64 animate-pulse rounded-xl bg-white/[0.04]" aria-label="Loading the models" />
        )}
      </div>
    );
  }
  return (
    <div>
      {head}
      <ModelPicker
        labelId={labelId}
        helpId={helpId}
        value={typeof value === 'string' ? value : DEFAULT_MODEL}
        busy={busy}
        offer={agent.offer}
        loop={loopInUse(shown[AGENT_LOOP_SETTING], agent.offer)}
        onChange={onChangeSettings}
      />
    </div>
  );
}

/** A part of the list: the featured models, or the rest of one provider's. */
interface ModelGroup {
  /** The group's key, which its heading's id is made from. */
  key: string;
  /** Its heading. */
  label: string;
  /** Its models, in the control plane's order. */
  models: AgentModel[];
}

/**
 * Sorts the models into the list's groups: the featured first, then the person's ChatGPT plan's,
 * then the rest by provider, each in the order the control plane gives them.
 *
 * @param models The models to show.
 * @returns The groups that hold any.
 */
function groupsOf(models: readonly AgentModel[]): ModelGroup[] {
  const featured: ModelGroup = { key: 'featured', label: 'Featured', models: [] };
  const plan: ModelGroup = { key: 'chatgpt-plan', label: PLAN_GROUP_LABEL, models: [] };
  const byProvider = new Map<string, ModelGroup>();
  for (const model of models) {
    if (isPlanModel(model)) {
      plan.models.push(model);
      continue;
    }
    if (model.featured) {
      featured.models.push(model);
      continue;
    }
    const group = byProvider.get(model.provider) ?? {
      key: `provider-${model.provider}`,
      label: providerName(model.provider),
      models: [],
    };
    group.models.push(model);
    byProvider.set(model.provider, group);
  }
  return [featured, plan, ...byProvider.values()].filter((group) => group.models.length > 0);
}

/**
 * Who a row says serves a model: ChatGPT for a model of the person's plan, else the provider.
 *
 * @param model The model.
 * @returns The name.
 */
function providerOf(model: AgentModel): string {
  return isPlanModel(model) ? PLAN_PROVIDER_LABEL : providerName(model.provider);
}

/**
 * Whether a text holds every word searched for.
 *
 * @param text What is searched, such as a model's name, identifier, and provider.
 * @param words The words, lowercase.
 * @returns `true` where it holds them all, and for no words at all.
 */
function holds(text: string, words: readonly string[]): boolean {
  const haystack = text.toLowerCase();
  return words.every((word) => haystack.includes(word));
}

/**
 * The text a model is found by: its name, its identifier, and its provider.
 *
 * @param model The model.
 * @returns The text.
 */
function searchText(model: AgentModel): string {
  return `${model.label} ${model.id} ${providerOf(model)}${isPlanModel(model) ? ` ${PLAN_GROUP_LABEL}` : ''}`;
}

/**
 * Says who serves a model, what it costs, and how much it reads, for a screen reader, as the
 * row's columns show it; a model of the person's ChatGPT plan says it is included in the plan.
 *
 * @param model The model.
 * @returns A phrase such as `Anthropic, $4.00 in and $20.00 out per million tokens, 1M context`.
 */
function figuresText(model: AgentModel): string {
  const { input, output } = model.price;
  const prices = isPlanModel(model)
    ? PLAN_PRICE_TEXT
    : `${tokenPrice(input)} in and ${tokenPrice(output)} out per million tokens`;
  return `${providerOf(model)}, ${prices}, ${contextText(model.context)} context`;
}

/** Props of {@link ModelPicker}. */
interface ModelPickerProps {
  /** The `id` of the setting's label, which names the list. */
  labelId: string;
  /** The `id` of the setting's help, which describes it. */
  helpId: string;
  /** The model saved, by its identifier, or the empty string for the default. */
  value: string;
  /** Whether a change is being saved. */
  busy: boolean;
  /** What the control plane offers. */
  offer: AgentModels;
  /** The loop a turn runs on, whose models are the ones offered with the ChatGPT plan's. */
  loop: string;
  /** Saves another model, with the engine that runs it where the one chosen does not. */
  onChange: (values: Readonly<Record<string, SettingValue>>) => void;
}

/**
 * Renders the search box, the notice of a saved model the engine does not run, the line that says
 * the person's ChatGPT plan is in use, and the list.
 *
 * @param props The component's props.
 * @returns The picker.
 */
function ModelPicker({ labelId, helpId, value, busy, offer, loop, onChange }: ModelPickerProps) {
  const [query, setQuery] = useState('');
  // The row that holds the list's stop for the Tab key, once the person has moved in it.
  const [focused, setFocused] = useState<string | null>(null);
  const search = useRef<HTMLInputElement>(null);
  const rows = useRef(new Map<string, HTMLDivElement>());
  const groupId = useId();

  const words = query.trim().toLowerCase().split(/\s+/).filter((word) => word !== '');
  const runs = offer.models.filter((model) => model.loops.includes(loop));
  const listed = listedModels(offer, loop);
  const onPlan = runs.some((model) => model.id === value && isPlanModel(model));
  const fallback = offer.models.find((model) => model.id === offer.default_model);
  const defaultLabel = offer.default_model === '' ? 'Default' : `Default (${modelName(offer.default_model, offer)})`;
  const defaultShown = holds(`default ${defaultLabel} ${fallback === undefined ? '' : searchText(fallback)}`, words);
  const groups = groupsOf(listed.filter((model) => holds(searchText(model), words)));
  const options = [
    ...(defaultShown ? [DEFAULT_MODEL] : []),
    ...groups.flatMap((group) => group.models.map((model) => model.id)),
  ];
  const stop =
    focused !== null && options.includes(focused) ? focused : options.includes(value) ? value : options[0];
  // What the search also finds among the models another engine runs, and the engine that runs them.
  const elsewhere =
    words.length === 0
      ? []
      : offer.models.filter((model) => !listed.includes(model) && holds(searchText(model), words));
  const elsewhereLoop = offer.loops.find((other) => elsewhere.some((model) => model.loops.includes(other.value)));
  const more =
    elsewhereLoop === undefined
      ? ''
      : ` ${elsewhere.length} more ${elsewhere.length === 1 ? 'model matches' : 'models match'} on the ${elsewhereLoop.label} engine.`;
  const matching = options.length;

  /**
   * Saves a model, with the engine that runs it where the one chosen does not, unless it is the one
   * saved and runs already, or a change is still being saved.
   *
   * @param id The model, or the empty string for the default.
   */
  function choose(id: string): void {
    const settings = modelChoice(offer, loop, id);
    if (!busy && (id !== value || Object.keys(settings).length > 1)) {
      onChange(settings);
    }
  }

  /**
   * Moves the focus to a row of the list.
   *
   * @param id The row's model.
   */
  function focusRow(id: string): void {
    setFocused(id);
    rows.current.get(id)?.focus();
  }

  /**
   * Moves through the list from the keyboard, and chooses the row with the focus.
   *
   * @param event The key press.
   */
  function onListKey(event: KeyboardEvent<HTMLDivElement>): void {
    const index = stop === undefined ? -1 : options.indexOf(stop);
    const moves: Readonly<Record<string, number>> = {
      ArrowDown: Math.min(options.length - 1, index + 1),
      ArrowUp: index - 1,
      Home: 0,
      End: options.length - 1,
    };
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      if (stop !== undefined) {
        choose(stop);
      }
      return;
    }
    if (Object.hasOwn(moves, event.key)) {
      event.preventDefault();
      const to = options[moves[event.key] ?? -1];
      if (to === undefined) {
        search.current?.focus();
      } else {
        focusRow(to);
      }
      return;
    }
    // A letter typed in the list is meant for the search, which takes it as the focus moves there.
    if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
      search.current?.focus();
    }
  }

  /**
   * Keeps a row's element, by its model, for the keys that move the focus to it.
   *
   * @param id The row's model.
   * @param node The row, or `null` once it is gone.
   */
  function keep(id: string, node: HTMLDivElement | null): void {
    if (node === null) {
      rows.current.delete(id);
    } else {
      rows.current.set(id, node);
    }
  }

  /**
   * Renders one row of the list.
   *
   * @param id The row's model, or the empty string for the default.
   * @param label What the row calls it.
   * @param model The model whose figures the row shows, or `undefined` for none described.
   * @returns The row.
   */
  const row = (id: string, label: string, model: AgentModel | undefined) => (
    <ModelRow
      key={id}
      id={id}
      label={label}
      model={model}
      chosen={id === value}
      stop={id === stop}
      busy={busy}
      onNode={keep}
      onFocus={setFocused}
      onChoose={(chosen) => {
        setFocused(chosen);
        choose(chosen);
      }}
    />
  );

  return (
    <>
      <SavedNote value={value} offer={offer} loop={loop} runs={runs} />
      {onPlan ? (
        <p className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
          <span className="flex items-center gap-2">
            <span className="size-2 flex-none bg-led" aria-hidden="true" />
            Using ChatGPT plan
          </span>
          <a className="link" href={MANAGE_USAGE_URL} target="_blank" rel="noopener noreferrer">
            Manage usage
          </a>
        </p>
      ) : null}
      <div className="relative mt-3">
        <Search
          className="pointer-events-none absolute top-1/2 left-3 size-3.5 -translate-y-1/2 text-faint"
          aria-hidden="true"
        />
        <input
          ref={search}
          type="search"
          className="field field-sm pl-8"
          placeholder="Search models"
          aria-label="Search models"
          autoComplete="off"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
          }}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown' && stop !== undefined) {
              event.preventDefault();
              focusRow(stop);
            }
          }}
        />
      </div>
      <div className="model-list thin-scroll mt-2">
        <div className="model-head" aria-hidden="true">
          <span />
          <span>Model</span>
          <span className="text-right">Input</span>
          <span className="text-right">Output</span>
          <span className="text-right">Context</span>
        </div>
        <div
          role="listbox"
          aria-labelledby={labelId}
          aria-describedby={helpId}
          aria-busy={busy}
          className="pb-1.5"
          onKeyDown={onListKey}
        >
          {defaultShown ? row(DEFAULT_MODEL, defaultLabel, fallback) : null}
          {groups.map((group) => (
            <div key={group.key} role="group" aria-labelledby={`${groupId}-${group.key}`}>
              <div id={`${groupId}-${group.key}`} role="presentation" className="model-group">
                {group.label}
              </div>
              {group.models.map((model) => row(model.id, model.label, model))}
            </div>
          ))}
        </div>
        {matching === 0 ? (
          <p className="px-3.5 pt-3 pb-3 text-sm text-faint">No model matches “{query.trim()}”.</p>
        ) : null}
      </div>
      <p className="mt-2 text-xs leading-relaxed text-faint">
        Prices are per million tokens read (input) and written (output).
        {more}
      </p>
      <p className="sr-only" role="status">
        {words.length === 0 ? '' : `${matching} ${matching === 1 ? 'model matches' : 'models match'}`}
      </p>
    </>
  );
}

/** Props of {@link ModelRow}. */
interface ModelRowProps {
  /** The row's model, or the empty string for the default. */
  id: string;
  /** What the row calls it. */
  label: string;
  /** The model whose figures the row shows, or `undefined` for none described. */
  model: AgentModel | undefined;
  /** Whether it is the model saved. */
  chosen: boolean;
  /** Whether it is the list's stop for the Tab key. */
  stop: boolean;
  /** Whether a change is being saved. */
  busy: boolean;
  /** Keeps the row's element, or lets it go with `null`. */
  onNode: (id: string, node: HTMLDivElement | null) => void;
  /** Says the row has the focus. */
  onFocus: (id: string) => void;
  /** Chooses the row's model. */
  onChoose: (id: string) => void;
}

/**
 * Renders one model of the list: a mark while it is the one saved (a spinner while it is being
 * saved), its name and provider, and its prices and window in the list's columns; a model of the
 * person's ChatGPT plan says across the price columns that it is included in the plan.
 *
 * @param props The component's props.
 * @returns The option.
 */
function ModelRow({ id, label, model, chosen, stop, busy, onNode, onFocus, onChoose }: ModelRowProps) {
  const mark = busy ? <span className="spinner size-3" /> : <Check />;
  return (
    <div
      ref={(node) => {
        onNode(id, node);
      }}
      role="option"
      className="model-row"
      aria-selected={chosen}
      aria-disabled={busy}
      aria-label={model === undefined ? label : `${label}, ${figuresText(model)}`}
      tabIndex={stop ? 0 : -1}
      onFocus={() => {
        onFocus(id);
      }}
      onClick={() => {
        onChoose(id);
      }}
    >
      <span className="model-mark" aria-hidden="true">
        {chosen ? mark : null}
      </span>
      <span className="model-name" aria-hidden="true">
        <span className="model-label">{label}</span>
        {model === undefined ? null : <span className="model-provider">{providerOf(model)}</span>}
      </span>
      {model === undefined ? null : isPlanModel(model) ? (
        <>
          <span className="model-included" aria-hidden="true">
            {PLAN_PRICE_TEXT}
          </span>
          <span className="model-context" aria-hidden="true">
            {contextText(model.context)}
          </span>
        </>
      ) : (
        <>
          <span className="model-cost" aria-hidden="true">
            <span className="model-in">
              {tokenPrice(model.price.input)}
              <span className="model-unit"> in</span>
            </span>
            <span className="model-out">
              {tokenPrice(model.price.output)}
              <span className="model-unit"> out</span>
            </span>
          </span>
          <span className="model-context" aria-hidden="true">
            {contextText(model.context)}
          </span>
        </>
      )}
    </div>
  );
}

/** Props of {@link SavedNote}. */
interface SavedNoteProps {
  /** The model saved, or the empty string for the default. */
  value: string;
  /** What the control plane offers. */
  offer: AgentModels;
  /** The loop a turn runs on. */
  loop: string;
  /** The models that loop runs. */
  runs: readonly AgentModel[];
}

/**
 * Renders what becomes of a saved model a turn will not run on: one the engine chosen does not
 * run, or one the control plane no longer offers.
 *
 * @param props The component's props.
 * @returns The notice, or nothing for a model turns run on as saved.
 */
function SavedNote({ value, offer, loop, runs }: SavedNoteProps) {
  if (value === DEFAULT_MODEL) {
    return null;
  }
  const saved = offer.models.find((model) => model.id === value);
  const instead = offer.default_model === '' ? 'the default' : `${modelName(offer.default_model, offer)}, the default`;
  let text: string | null = null;
  if (saved === undefined) {
    text = `${modelName(value, offer)} is not offered here now, so your turns use ${instead}.`;
  } else if (!saved.loops.includes(loop)) {
    const providers = [...new Set(runs.map((model) => model.provider))];
    const only = providers.length === 1 ? providers[0] : undefined;
    const engine = loopName(loop, offer);
    const home = offer.loops.find((candidate) => saved.loops.includes(candidate.value));
    const runsOn = home === undefined ? '' : `, which runs on ${home.label}`;
    text =
      only === undefined
        ? `${engine} does not run ${saved.label}${runsOn}, so your turns use ${instead}.`
        : `${engine} runs ${providerName(only)} models only, so your turns use ${instead}, in place of ${saved.label}${runsOn}.`;
  }
  return text === null ? null : (
    <div className="mt-3">
      <Notice tone="warn">{text}</Notice>
    </div>
  );
}
