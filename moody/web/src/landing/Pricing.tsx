/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The landing page's pricing: three monthly plans side by side, three facts under them (the free
 * start, top-ups on a plan, and an own Claude key), and what credits pay for.
 *
 * Every figure comes from the catalog: each plan's price and monthly credits, the starting credits,
 * and the top-up packs. The cards share one list of what a plan includes, so they differ only in
 * price and credits and read side by side at a glance; the featured plan is told apart by a
 * gradient border (`.plan-featured` in `landing.css`), a small label, and the
 * page's one lit button. No machine or model is priced
 * here: those prices are live on the server and this page has none, so the section says what
 * credits pay for and never how long they last. Every plan's button ("Get started", named for its
 * plan) leads to the prompt box that starts a project, since everyone starts free, as the heading
 * and the facts say, and chooses a plan once the starting credits run out.
 * @module
 */
import { ArrowRight, Bot, Check, Gift, KeyRound, MonitorPlay, Plus, Sparkles, type LucideIcon } from 'lucide-react';
import { catalog, IDLE_SHUTDOWN_MINUTES, type Plan } from '../lib/catalog';
import { cx } from '../lib/cx';
import { creditCount, usd } from '../lib/format';
import { SectionHeading } from './SectionHeading';
import { choiceFormat, CREATE_HASH } from './studio';

/** What every plan includes, the same on each card. */
const INCLUDED = [
  'One balance for everything',
  'Unused credits carry over',
  'Top up any time',
  'Change or cancel any time',
] as const;

/** The top-ups, written as one phrase such as "1,000 for $10, 2,500 for $25, or 10,000 for $100". */
const TOP_UPS = choiceFormat.format(catalog.credit_packs.map((pack) => `${creditCount(pack.credits)} for ${usd(pack.usd)}`));

/** One short fact or one thing credits pay for: an icon, a title, and a sentence. */
interface Note {
  /** The icon beside it. */
  icon: LucideIcon;
  /** Its title. */
  title: string;
  /** The sentence under the title. */
  body: string;
}

/** The three facts under the plans. */
const FACTS: readonly Note[] = [
  {
    icon: Gift,
    title: 'Start free',
    body: `${creditCount(catalog.signup_credits)} credits for your first pictures. No card needed.`,
  },
  {
    icon: Plus,
    title: 'Top up any time',
    body: `On a plan, add credits whenever you like: ${TOP_UPS}. Your monthly fee stays the same.`,
  },
  {
    icon: KeyRound,
    title: 'Bring your own Claude key',
    body: 'Add your Anthropic key in Settings and Anthropic bills you for Claude. Credits pay for the rest.',
  },
];

/** What a balance of credits pays for. */
const SPENDS: readonly Note[] = [
  {
    icon: Bot,
    title: 'The agent',
    body: 'Its planning, writing, and every step it takes on your project.',
  },
  {
    icon: Sparkles,
    title: 'What it generates',
    body: 'Images, video, and sound.',
  },
  {
    icon: MonitorPlay,
    title: 'Machines, by the hour',
    body: `The cloud machines engines run on, only while they run. After ${IDLE_SHUTDOWN_MINUTES} idle minutes they stop.`,
  },
];

/**
 * Renders the pricing section.
 *
 * @returns The section.
 */
export function Pricing() {
  return (
    <section id="pricing" className="section" aria-labelledby="pricing-title">
      <div className="shell">
        <SectionHeading
          id="pricing-title"
          eyebrow="Pricing"
          title="Start free. Pick a plan when you need more."
          lede={`Every account starts with ${creditCount(catalog.signup_credits)} free credits for its first pictures. Engines and video come with a monthly plan, which adds credits each month. One balance pays for everything.`}
        />

        <ul className="mt-12 grid gap-5 md:grid-cols-3">
          {catalog.plans.map((plan) => (
            <li key={plan.id} className="flex">
              <PlanCard plan={plan} />
            </li>
          ))}
        </ul>

        <ul className="glass mt-5 grid divide-line max-md:divide-y md:grid-cols-3 md:divide-x">
          {FACTS.map((fact) => (
            <li key={fact.title} className="p-6">
              <NoteBody note={fact} />
            </li>
          ))}
        </ul>

        <h3 className="eyebrow mt-14">What credits pay for</h3>
        <ul className="mt-6 grid gap-x-8 gap-y-6 md:grid-cols-3">
          {SPENDS.map((spend) => (
            <li key={spend.title}>
              <NoteBody note={spend} />
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

/** Props of {@link PlanCard}. */
interface PlanCardProps {
  /** The plan the card shows. */
  plan: Plan;
}

/**
 * Renders one plan: its name, price a month, credits a month, blurb, what every plan includes, and
 * its button.
 *
 * The featured plan carries a small label, a brighter border, and the lit button; the others a
 * quiet one, so the row has one primary action.
 *
 * @param props The component's props.
 * @returns The card.
 */
function PlanCard({ plan }: PlanCardProps) {
  const featured = plan.featured === true;
  const titleId = `plan-${plan.id}`;
  return (
    <article
      aria-labelledby={titleId}
      className={cx('glass glass-hover flex w-full flex-col p-7', featured && 'plan-featured')}
    >
      <div className="flex min-h-7 items-center justify-between gap-3">
        <h3 id={titleId} className="text-lg font-semibold tracking-tight">
          {plan.name}
        </h3>
        {featured ? <span className="pill text-muted">Recommended</span> : null}
      </div>
      <p className="mt-6 flex items-baseline gap-1.5">
        <span className="display text-[2.75rem]">{usd(plan.usd)}</span>
        <span className="text-sm text-muted">a month</span>
      </p>
      <p className="mt-1.5 text-sm font-medium">{creditCount(plan.credits)} credits a month</p>
      <p className="lede mt-4 text-sm">{plan.blurb}</p>
      <a
        href={CREATE_HASH}
        className={cx('btn mt-6 w-full', featured ? 'btn-primary' : 'btn-ghost')}
        aria-label={`Get started with ${plan.name}`}
      >
        Get started
        <ArrowRight className="size-4" aria-hidden="true" />
      </a>
      <ul className="mt-6 grid flex-1 content-start gap-2.5 border-t border-line pt-6 text-sm text-soft">
        {INCLUDED.map((line) => (
          <li key={line} className="flex gap-2.5">
            <Check className="mt-0.5 size-4 flex-none text-fg" aria-hidden="true" />
            {line}
          </li>
        ))}
      </ul>
    </article>
  );
}

/** Props of {@link NoteBody}. */
interface NoteBodyProps {
  /** The fact or spend it shows. */
  note: Note;
}

/**
 * Renders a short note: its icon, its title, and its sentence.
 *
 * @param props The component's props.
 * @returns The note's content.
 */
function NoteBody({ note: { icon: Icon, title, body } }: NoteBodyProps) {
  return (
    <div className="flex gap-4">
      <span className="icon-tile size-10">
        <Icon className="size-[1.125rem]" aria-hidden="true" />
      </span>
      <span>
        <span className="block font-semibold tracking-tight">{title}</span>
        <span className="lede mt-1 block text-sm">{body}</span>
      </span>
    </div>
  );
}
