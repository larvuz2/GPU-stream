/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent view's lists: the skills, the tools, the subagents, and the ways of making, each with what the
 * operator may set of it.
 *
 * A skill's rank follows its slider as it moves, while the list keeps the order it was opened with until the
 * change is saved, so a row does not leave from under the pointer.
 * @module
 */
import { Search } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { Item, Pick, Reset, Slider, Tag, Words } from './AgentControls';
import { byPriority, found, offeredTo, withEntry, type Controls, type Entry, type Part, type Workings } from './workings';

/** Props every list of the view takes. */
export interface ListProps {
  /** What the agent has. */
  workings: Workings;
  /** The settings as they are being changed. */
  draft: Controls;
  /** Takes the changed settings. */
  onChange: (draft: Controls) => void;
}

/** What {@link useList} keeps for a list. */
interface ListState {
  /** What was typed in its filter. */
  query: string;
  /** The filter, with what stands beside it. */
  toolbar: (beside?: ReactNode) => ReactNode;
  /** Whether an entry is open. */
  isOpen: (name: string) => boolean;
  /** Opens or closes an entry. */
  toggle: (name: string) => void;
}

/**
 * Keeps a list's filter and which of its entries are open.
 *
 * @param what What the list holds, for its filter's name.
 * @returns The state and the filter to draw.
 */
function useList(what: string): ListState {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState<ReadonlySet<string>>(new Set());
  return {
    query,
    toolbar: (beside) => (
      <div className="admin-toolbar">
        <label className="admin-search">
          <Search className="size-4 text-muted" aria-hidden="true" />
          <span className="sr-only">Filter the {what}</span>
          <input
            type="search"
            className="field"
            placeholder={`Filter the ${what}`}
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
            }}
          />
        </label>
        {beside}
      </div>
    ),
    isOpen: (name) => open.has(name),
    toggle: (name) => {
      setOpen((was) => (was.has(name) ? new Set([...was].filter((one) => one !== name)) : new Set([...was, name])));
    },
  };
}

/**
 * Makes what reads and changes the entries of one part of the settings.
 *
 * @param props The list's props.
 * @param part The part.
 * @returns What an entry holds, and how it is changed; no change puts all of it back as shipped.
 */
function entries({ draft, onChange }: ListProps, part: Part) {
  return {
    entryOf: (name: string): Entry => draft[part]?.[name] ?? {},
    set: (name: string, change: Entry): void => {
      onChange(withEntry(draft, part, name, change));
    },
    reset: (name: string): void => {
      onChange(withEntry({ ...draft, [part]: { ...draft[part], [name]: {} } }, part, name, {}));
    },
  };
}

/**
 * Words how often something was used in the period.
 *
 * @param uses How many times.
 * @param days The period.
 * @returns Such as `12 uses in 30 days`.
 */
function usesText(uses: number, days: number): string {
  return `${uses === 0 ? 'Not used' : `${uses.toLocaleString('en-US')} ${uses === 1 ? 'use' : 'uses'}`} in ${String(days)} days`;
}

/**
 * Renders the filter that leaves what one kind of project is offered.
 *
 * @param props The component's props.
 * @param props.workings What the agent has.
 * @param props.value The kind, or empty for all.
 * @param props.onChange Takes the kind chosen.
 * @returns The dropdown.
 */
function KindOfProject({ workings, value, onChange }: { workings: Workings; value: string; onChange: (id: string) => void }) {
  return (
    <Pick
      label="Offered to"
      shown
      value={value}
      choices={[
        { value: '', label: 'Every kind of project' },
        ...workings.disciplines.map(({ id, name }) => ({ value: id, label: name })),
      ]}
      onChange={onChange}
    />
  );
}

/**
 * Renders the skills in the order they are offered, each with its priority.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function SkillsList(props: ListProps) {
  const { workings, draft } = props;
  const { bounds, disciplines, used } = workings;
  const list = useList('skills');
  const [kind, setKind] = useState('');
  const { entryOf, set, reset } = entries(props, 'skills');
  const kinds = (name: string, shipped: string[]): string[] => entryOf(name).disciplines ?? shipped;
  const offered = byPriority(workings.skills, workings.controls, bounds.priority).filter((skill) =>
    offeredTo(kinds(skill.name, skill.disciplines), kind, bounds.every_discipline),
  );
  const ranked = byPriority(offered, draft, bounds.priority).filter((skill) => entryOf(skill.name).on !== false);
  const shown = offered.filter((skill) => found(list.query, skill.name, entryOf(skill.name).when ?? skill.description));
  return (
    <section className="admin-card admin-tables" aria-label="Skills">
      <p className="admin-note">
        The model opens a skill by reading its “when to use it”; nothing in code picks one. Priority decides the order it
        reads them in, and tells it which to prefer above {bounds.priority} and which to leave for last below it.
      </p>
      {list.toolbar(<KindOfProject workings={workings} value={kind} onChange={setKind} />)}
      {shown.length === 0 && <p className="admin-empty">No skill matches.</p>}
      <ul>
        {shown.map((skill) => {
          const entry = entryOf(skill.name);
          const at = ranked.indexOf(skill);
          const every = kinds(skill.name, skill.disciplines).includes(bounds.every_discipline);
          return (
            <Item
              key={skill.name}
              name={skill.name}
              line={entry.when ?? skill.description}
              tags={
                <>
                  <Tag lit={(entry.priority ?? bounds.priority) > bounds.priority}>{at < 0 ? 'Off' : `#${String(at + 1)}`}</Tag>
                  {skill.source !== '' && <Tag>From outside</Tag>}
                </>
              }
              on={entry.on ?? true}
              onSwitch={(on) => {
                set(skill.name, { on: on ? undefined : false });
              }}
              control={
                <Slider
                  label={`Priority of ${skill.name}`}
                  value={entry.priority ?? bounds.priority}
                  least={0}
                  most={bounds.priority_most}
                  step={5}
                  onChange={(priority) => {
                    set(skill.name, { priority: priority === bounds.priority ? undefined : priority });
                  }}
                />
              }
              open={list.isOpen(skill.name)}
              onToggle={() => {
                list.toggle(skill.name);
              }}
            >
              <Words
                label="When to use it"
                hint="The model picks by these words. Say what it is for and what it is not for."
                value={entry.when ?? skill.description}
                most={bounds.when}
                rows={5}
                onChange={(when) => {
                  set(skill.name, { when: when === skill.description || when === '' ? undefined : when });
                }}
              />
              <fieldset className="admin-form-field">
                <legend className="admin-form-label">Offered to</legend>
                <div className="admin-form-checks">
                  {disciplines.map(({ id, name }) => {
                    const now = kinds(skill.name, skill.disciplines);
                    const all = every ? disciplines.map((one) => one.id) : now;
                    return (
                      <label key={id} className="admin-form-check">
                        <input
                          type="checkbox"
                          checked={all.includes(id)}
                          disabled={all.length === 1 && all.includes(id)}
                          onChange={(event) => {
                            const next = disciplines
                              .map((one) => one.id)
                              .filter((one) => (one === id ? event.target.checked : all.includes(one)));
                            const kept = next.length === disciplines.length ? [bounds.every_discipline] : next.toSorted();
                            set(skill.name, { disciplines: kept.join() === skill.disciplines.join() ? undefined : kept });
                          }}
                        />
                        {name}
                      </label>
                    );
                  })}
                </div>
              </fieldset>
              <p className="admin-form-hint">
                About {skill.tokens.toLocaleString('en-US')} tokens once opened. {usesText(skill.uses, used.days)}.
                {skill.source !== '' && ` Taken from ${skill.source}.`}
              </p>
              <Reset
                of={skill.name}
                changed={Object.keys(entry).length > 0}
                onReset={() => {
                  reset(skill.name);
                }}
              />
            </Item>
          );
        })}
      </ul>
    </section>
  );
}

/** How the tools may be ordered. */
const TOOL_ORDERS = [
  { value: 'shipped', label: 'As the model sees them' },
  { value: 'tokens', label: 'Largest first' },
  { value: 'uses', label: 'Most used first' },
];

/**
 * Renders the tools, each with how it reaches the model and whether the person approves it.
 *
 * @param props The component's props.
 * @param props.onDemand Whether the tools that are not always carried are searched for.
 * @returns The list.
 */
export function ToolsList({ onDemand, ...props }: ListProps & { onDemand: boolean }) {
  const { workings } = props;
  const list = useList('tools');
  const [order, setOrder] = useState('shipped');
  const { entryOf, set, reset } = entries(props, 'tools');
  const shown = workings.tools
    .filter((tool) => found(list.query, tool.name, tool.activity, tool.description))
    .toSorted((one, other) => (order === 'tokens' ? other.tokens - one.tokens : order === 'uses' ? other.uses - one.uses : 0));
  return (
    <section className="admin-card admin-tables" aria-label="Tools">
      <p className="admin-note">
        {onDemand
          ? 'The model is shown the “always” tools in full and the names of the rest, which it searches when it needs one.'
          : 'Every tool goes with every request. “Always” and “when searched” take effect once “How tools are given” is set to On demand, under Behavior.'}
      </p>
      {list.toolbar(<Pick label="Order" shown value={order} choices={TOOL_ORDERS} onChange={setOrder} />)}
      {shown.length === 0 && <p className="admin-empty">No tool matches.</p>}
      <ul>
        {shown.map((tool) => {
          const entry = entryOf(tool.name);
          const shipped = tool.core ? 'always' : 'searched';
          return (
            <Item
              key={tool.name}
              name={tool.name}
              line={tool.description}
              tags={
                <>
                  <Tag>{tool.tokens.toLocaleString('en-US')} tokens</Tag>
                  {tool.approval && <Tag>Always asks</Tag>}
                  {entry.ask === true && <Tag lit>Asks</Tag>}
                </>
              }
              on={entry.on ?? true}
              onSwitch={(on) => {
                set(tool.name, { on: on ? undefined : false });
              }}
              control={
                <Pick
                  label={`When ${tool.name} is shown to the model`}
                  value={entry.loading ?? shipped}
                  choices={[
                    { value: 'always', label: 'Always' },
                    { value: 'searched', label: 'When searched' },
                  ]}
                  onChange={(loading) => {
                    set(tool.name, { loading: loading === shipped ? undefined : loading });
                  }}
                />
              }
              open={list.isOpen(tool.name)}
              onToggle={() => {
                list.toggle(tool.name);
              }}
            >
              <p className="admin-said">{tool.description}</p>
              <Words
                label="Your note"
                hint="Added under the description, so the model knows when to reach for it and when not to."
                value={entry.note ?? ''}
                most={workings.bounds.note}
                onChange={(note) => {
                  set(tool.name, { note: note === '' ? undefined : note });
                }}
              />
              {tool.askable ? (
                <label className="admin-form-check">
                  <input
                    type="checkbox"
                    checked={entry.ask ?? false}
                    onChange={(event) => {
                      set(tool.name, { ask: event.target.checked ? true : undefined });
                    }}
                  />
                  The person approves each call
                </label>
              ) : (
                <p className="admin-form-hint">
                  {tool.approval
                    ? 'The person always approves this one. That is a safety limit and cannot be switched off here.'
                    : 'This one never asks: it only reads, or it is how the agent talks to the person.'}
                </p>
              )}
              <p className="admin-form-hint">
                {tool.activity}. {usesText(tool.uses, workings.used.days)}.
              </p>
              <Reset
                of={tool.name}
                changed={Object.keys(entry).length > 0}
                onReset={() => {
                  reset(tool.name);
                }}
              />
            </Item>
          );
        })}
      </ul>
    </section>
  );
}

/** What each model tier is called, where its own name would not say it. */
const TIER_NAMES: Record<string, string> = { inherit: 'Same as the agent' };

/**
 * Renders the subagents, each with its model.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function HelpersList(props: ListProps) {
  const { workings } = props;
  const { bounds, used } = workings;
  const list = useList('subagents');
  const [kind, setKind] = useState('');
  const { entryOf, set, reset } = entries(props, 'agents');
  const shown = workings.agents
    .filter((one) => offeredTo(one.disciplines, kind, bounds.every_discipline))
    .filter((one) => found(list.query, one.name, one.title, one.description));
  return (
    <section className="admin-card admin-tables" aria-label="Subagents">
      <p className="admin-note">
        The agent hands one a piece of work when its description fits. Each has its own tools and answers only to the agent.
      </p>
      {list.toolbar(<KindOfProject workings={workings} value={kind} onChange={setKind} />)}
      {shown.length === 0 && <p className="admin-empty">No subagent matches.</p>}
      <ul>
        {shown.map((one) => {
          const entry = entryOf(one.name);
          return (
            <Item
              key={one.name}
              name={one.title}
              line={one.description}
              tags={one.engine && <Tag>Drives an engine</Tag>}
              on={entry.on ?? true}
              onSwitch={(on) => {
                set(one.name, { on: on ? undefined : false });
              }}
              control={
                <Pick
                  label={`Model of ${one.title}`}
                  value={entry.model ?? one.model}
                  choices={bounds.tiers.map((tier) => ({ value: tier, label: TIER_NAMES[tier] ?? tier }))}
                  onChange={(model) => {
                    set(one.name, { model: model === one.model ? undefined : model });
                  }}
                />
              }
              open={list.isOpen(one.name)}
              onToggle={() => {
                list.toggle(one.name);
              }}
            >
              <p className="admin-said">{one.description}</p>
              <p className="admin-form-hint">Tools: {one.tools.join(', ') || 'none'}.</p>
              {one.skills.length > 0 && <p className="admin-form-hint">Skills: {one.skills.join(', ')}.</p>}
              <p className="admin-form-hint">{usesText(one.uses, used.days)}.</p>
              <Reset
                of={one.title}
                changed={Object.keys(entry).length > 0}
                onReset={() => {
                  reset(one.name);
                }}
              />
            </Item>
          );
        })}
      </ul>
    </section>
  );
}

/**
 * Renders the ways of making, each with the weight its score is multiplied by.
 *
 * @param props The component's props.
 * @returns The list.
 */
export function WaysList(props: ListProps) {
  const { workings } = props;
  const { bounds } = workings;
  const list = useList('ways');
  const groups = [...new Set(workings.approaches.map((way) => way.group))];
  const [group, setGroup] = useState('');
  const { entryOf, set, reset } = entries(props, 'approaches');
  const shown = workings.approaches
    .filter((way) => group === '' || way.group === group)
    .filter((way) => found(list.query, way.name, way.what, way.good_for, way.skill));
  return (
    <section className="admin-card admin-tables" aria-label="Ways of making">
      <p className="admin-note">
        Code scores these against the person’s words when the agent asks for a route. The weight multiplies that score: 2
        doubles it, 0.5 halves it. The agent sees the best match and the runners-up, and still chooses.
      </p>
      {list.toolbar(
        <Pick
          label="Kind"
          shown
          value={group}
          choices={[{ value: '', label: 'All' }, ...groups.map((name) => ({ value: name, label: name }))]}
          onChange={setGroup}
        />,
      )}
      {shown.length === 0 && <p className="admin-empty">No way matches.</p>}
      <ul>
        {shown.map((way) => {
          const entry = entryOf(way.id);
          return (
            <Item
              key={way.id}
              name={way.name}
              line={way.what}
              tags={<Tag>{way.group}</Tag>}
              on={entry.on ?? true}
              onSwitch={(on) => {
                set(way.id, { on: on ? undefined : false });
              }}
              control={
                <Slider
                  label={`Weight of ${way.name}`}
                  value={entry.weight ?? bounds.weight}
                  least={0}
                  most={bounds.weight_most}
                  step={0.1}
                  unit="×"
                  onChange={(weight) => {
                    set(way.id, { weight: weight === bounds.weight ? undefined : weight });
                  }}
                />
              }
              open={list.isOpen(way.id)}
              onToggle={() => {
                list.toggle(way.id);
              }}
            >
              <p className="admin-said">Good for: {way.good_for}</p>
              <p className="admin-form-hint">
                From the {way.skill} skill. Models: {way.models.join(', ') || 'none of its own'}.
              </p>
              <Reset
                of={way.name}
                changed={Object.keys(entry).length > 0}
                onReset={() => {
                  reset(way.id);
                }}
              />
            </Item>
          );
        })}
      </ul>
    </section>
  );
}
