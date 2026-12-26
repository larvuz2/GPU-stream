/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The Agent view's account of how a request becomes work, and the settings of a whole turn: its dials, the
 * rules code holds the agent to, and the operator's own words.
 * @module
 */
import type { ReactNode } from 'react';
import { Pick as Dropdown, Reset, Slider, Tag, Toggle, Words } from './AgentControls';
import type { ListProps } from './AgentLists';
import { carriedTokens, searchesTools, withHouseRules, withValue, type AgentTab, type Dial, type DialValue } from './workings';

/** What decides a step: code, the model, or the person. */
type Decider = 'Code' | 'The model' | 'The person';

/** One step from a request to work. */
interface Step {
  /** Who decides it. */
  who: Decider;
  /** What happens. */
  title: string;
  /** How. */
  text: ReactNode;
  /** Where it is set. */
  tab: AgentTab;
  /** What the way there is called. */
  link: string;
}

/**
 * Renders how the agent decides, step by step, with the figures of the settings as they are being changed.
 *
 * @param props The component's props.
 * @param props.workings What the agent has.
 * @param props.draft The settings.
 * @param props.onShow Turns the view to a tab.
 * @returns The steps.
 */
export function HowItDecides({ workings, draft, onShow }: Pick<ListProps, 'workings' | 'draft'> & { onShow: (tab: AgentTab) => void }) {
  const { tools, skills, agents, approaches, rules } = workings;
  const on = (part: 'tools' | 'skills' | 'agents' | 'approaches', name: string): boolean => draft[part]?.[name]?.on !== false;
  const onDemand = searchesTools(workings, draft);
  const live = {
    tools: tools.filter((tool) => on('tools', tool.name)).length,
    skills: skills.filter((skill) => on('skills', skill.name)).length,
    agents: agents.filter((one) => on('agents', one.name)).length,
    ways: approaches.filter((way) => on('approaches', way.id)).length,
    rules: rules.filter((rule) => draft.rules?.[rule.id] !== false).length,
  };
  const size = Math.round(carriedTokens(tools, draft, onDemand) / 100) / 10;
  const asking = tools.filter((tool) => tool.approval || draft.tools?.[tool.name]?.ask === true).length;
  const fits = draft.dials?.fits ?? workings.dials.find((dial) => dial.id === 'fits')?.shipped ?? 0;
  const steps: Step[] = [
    {
      who: 'Code',
      title: 'The kind of project narrows the list',
      text: `Of ${String(live.skills)} skills and ${String(live.agents)} subagents, a project is only told of those offered to its kind.`,
      tab: 'skills',
      link: 'Skills',
    },
    {
      who: 'The model',
      title: 'It opens a skill, or none',
      text: 'It reads each skill’s “when to use it” and opens the one that fits. Your priorities set the order and say which to prefer. This is the choice that shapes the work most.',
      tab: 'skills',
      link: 'Skills',
    },
    {
      who: 'The model',
      title: 'It picks a tool for each step',
      text: onDemand
        ? `It holds about ${size.toLocaleString('en-US')}k tokens of tools and searches the rest of its ${String(live.tools)} by what it needs done.`
        : `All ${String(live.tools)} tools are in front of it at every step, about ${size.toLocaleString('en-US')}k tokens. On demand, it would search for the ones it needs.`,
      tab: 'tools',
      link: 'Tools',
    },
    {
      who: 'Code',
      title: 'For video and music, it scores the ways of making',
      text: `The person’s words are scored against ${String(live.ways)} ways. The best is suggested from ${String(fits)} points up, with the runners-up; below that the model chooses alone.`,
      tab: 'ways',
      link: 'Ways of making',
    },
    {
      who: 'Code',
      title: 'Rules can send a step back',
      text: `${String(live.rules)} of ${String(rules.length)} rules are on. A step that breaks one is refused with the reason, and the model tries another way.`,
      tab: 'behavior',
      link: 'Behavior',
    },
    {
      who: 'The person',
      title: 'They approve what reaches outside or that you marked',
      text: `${String(asking)} tools wait for a yes. A question with a recommended answer goes on by itself after the time you set.`,
      tab: 'tools',
      link: 'Tools',
    },
  ];
  return (
    <>
      <dl className="admin-has">
        {(
          [
            ['Skills', live.skills, skills.length, 'skills'],
            ['Tools', live.tools, tools.length, 'tools'],
            ['Subagents', live.agents, agents.length, 'helpers'],
            ['Ways of making', live.ways, approaches.length, 'ways'],
            ['Rules', live.rules, rules.length, 'behavior'],
          ] as const
        ).map(([label, count, all, tab]) => (
          <div key={label} className="admin-card">
            <dt>
              <button
                type="button"
                className="link"
                onClick={() => {
                  onShow(tab);
                }}
              >
                {label}
              </button>
            </dt>
            <dd>
              {count}
              {count !== all && <span className="admin-sub"> of {all} on</span>}
            </dd>
          </div>
        ))}
      </dl>
      <section className="admin-card" aria-labelledby="agent-steps">
        <h2 id="agent-steps" className="admin-ways-title">
          From a message to work
        </h2>
        <ol className="admin-steps">
          {steps.map((step) => (
            <li key={step.title}>
              <div className="admin-way-name">
                {step.title}
                <Tag lit={step.who === 'The model'}>{step.who}</Tag>
              </div>
              <p className="admin-way-what">{step.text}</p>
              <button
                type="button"
                className="link admin-step-link"
                onClick={() => {
                  onShow(step.tab);
                }}
              >
                Set it in {step.link}
              </button>
            </li>
          ))}
        </ol>
      </section>
      <section className="admin-card" aria-labelledby="agent-order">
        <h2 id="agent-order" className="admin-ways-title">
          What outranks what
        </h2>
        <ol className="admin-form-facts admin-order">
          <li>Safety limits: spending, approvals for what reaches outside, and what an account may do. Not set here.</li>
          <li>Rules that are on. They stop a step whatever the model wants.</li>
          <li>Your house rules, which the model is told to follow over the rest of its instructions.</li>
          <li>What the person asks for, and the settings of their project.</li>
          <li>The skill it opened.</li>
          <li>Skill priorities, way weights, and tool notes, which lean the model’s choice and never force it.</li>
        </ol>
      </section>
    </>
  );
}

/**
 * Renders one dial by its kind.
 *
 * @param props The component's props.
 * @param props.dial The dial.
 * @param props.value What it is set to, or `undefined` as shipped.
 * @param props.onChange Takes a value, or `undefined` for the shipped one.
 * @returns The row.
 */
function DialRow({ dial, value, onChange }: { dial: Dial; value: DialValue | undefined; onChange: (value: DialValue | undefined) => void }) {
  const now = value ?? dial.shipped;
  const take = (next: DialValue): void => {
    onChange(next === dial.shipped ? undefined : next);
  };
  const named = (one: DialValue): string =>
    typeof one === 'boolean'
      ? one
        ? 'on'
        : 'off'
      : typeof one === 'number'
        ? `${one.toLocaleString('en-US')} ${dial.unit}`
        : (dial.choices.find((choice) => choice.value === one)?.label ?? one);
  return (
    <li className="admin-dial">
      <div className="min-w-0">
        <p className="admin-form-label">{dial.label}</p>
        <p className="admin-form-hint">
          {dial.help} Ships as {named(dial.shipped)}.
        </p>
      </div>
      <div className="admin-dial-control">
        {typeof now === 'number' ? (
          <Slider label={dial.label} value={now} least={dial.least} most={dial.most} step={dial.step} unit={dial.unit} onChange={take} />
        ) : typeof now === 'boolean' ? (
          <Toggle label={dial.label} on={now} onChange={take} />
        ) : (
          <Dropdown label={dial.label} value={now} choices={dial.choices} onChange={take} />
        )}
        <Reset
          of={dial.label}
          changed={value !== undefined}
          onReset={() => {
            onChange(undefined);
          }}
        />
      </div>
    </li>
  );
}

/**
 * Renders the dials under their headings, the rules, and the house rules.
 *
 * @param props The component's props.
 * @returns The sections.
 */
export function Behavior({ workings, draft, onChange }: ListProps) {
  const groups = [...new Set(workings.dials.map((dial) => dial.group))];
  return (
    <>
      <section className="admin-card" aria-label="House rules">
        <Words
          label="House rules"
          hint="Your own instructions, for every project. They close the agent’s prompt, which tells it to put them over the rest."
          placeholder="Such as: For a cinematic video, always offer two looks before the first shot."
          value={draft.house_rules ?? ''}
          most={workings.bounds.house_rules}
          rows={5}
          onChange={(text) => {
            onChange(withHouseRules(draft, text));
          }}
        />
      </section>
      {groups.map((group) => (
        <section key={group} className="admin-card" aria-label={group}>
          <h2 className="admin-ways-title">{group}</h2>
          <ul>
            {workings.dials
              .filter((dial) => dial.group === group)
              .map((dial) => (
                <DialRow
                  key={dial.id}
                  dial={dial}
                  value={draft.dials?.[dial.id]}
                  onChange={(value) => {
                    onChange(withValue(draft, 'dials', dial.id, value));
                  }}
                />
              ))}
          </ul>
        </section>
      ))}
      <section className="admin-card" aria-label="Rules">
        <h2 className="admin-ways-title">Rules</h2>
        <p className="admin-note">Code holds the agent to these. Switch one off to leave that judgment to the model.</p>
        <ul>
          {workings.rules.map((rule) => {
            const on = draft.rules?.[rule.id] !== false;
            return (
              <li key={rule.id} className="admin-dial">
                <div className="min-w-0">
                  <p className="admin-form-label">{rule.label}</p>
                  <p className="admin-form-hint">{on ? rule.help : `Off. ${rule.off}`}</p>
                </div>
                <div className="admin-dial-control">
                  <Toggle
                    label={rule.label}
                    on={on}
                    onChange={(next) => {
                      onChange(withValue(draft, 'rules', rule.id, next));
                    }}
                  />
                </div>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
