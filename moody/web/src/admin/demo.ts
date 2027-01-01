/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The admin page's demo (`/admin/?demo`): an {@link AdminClient} over made-up figures, so the page
 * can be looked at, and checked, with no control plane.
 *
 * Ninety days of use by a small team of made-up people (addresses at `example.com`) are drawn once
 * from a seeded generator, so every load shows the same figures, placed back from the moment the
 * page loaded. Each turn follows one of a few recipes of what the studio's agent does (boarding a
 * scene with generated images, cutting in FilmCraft, writing a song, researching on the web,
 * modeling in Blender, saving to GitHub), which fixes its tools, its connectors, and its
 * generations together, and the overview and the users table are counted from those turns and
 * engines as the control plane counts them, so the tiles, the charts, and the tables agree. How
 * each person found the product is invented too ({@link SOURCE_OF}), and the tally above the users
 * table is counted from it.
 *
 * Pricing is the catalog's, as the control plane's is: the priced items and their default margins,
 * the machines' costs, the plans, the top-ups, and the credits a new account starts with are read
 * from `catalog.json`. Each charge of the ninety days was made at the default margins
 * ({@link MARGIN_ITEMS}), so the pricing
 * section's cost, credits, and earnings are counted from the same turns and engines. A margin the
 * page sets is kept for the visit (`margins`) and prices the machines from then on, while
 * what was already charged stays as it was, which is what a change does live. Credits granted by
 * hand are kept for the visit too: they add to the person's balance and are listed with the
 * moment they were granted.
 *
 * The pricing strategy (plans and their versions, promotions, perks, the showcase, and the Stripe
 * sync) is `demoOffers.ts`'s, kept for the visit and refused by the control plane's bounds; its
 * cost floor follows the margins set here.
 *
 * The password is {@link DEMO_PASSWORD}. Any other is refused as the control plane refuses one,
 * and the fifth wrong one in a row locks the demo out for a minute, so the page's refusals can be
 * seen too.
 * @module
 */
import { catalog } from '../lib/catalog';
import {
  AdminError,
  NO_ACCOUNT,
  type AdminClient,
  type FirstMinutes,
  type AgentModel,
  type AgentModels,
  type ConnectorUse,
  type CreditGrant,
  type DailyFigures,
  type GrantMade,
  type MarginSaved,
  type ModelRoleName,
  type Outcome,
  type Overview,
  type Period,
  type Pricing,
  type PricingItem,
  type PricingPack,
  type PricingPlan,
  type PricingTier,
  type SessionRow,
  type SourceCount,
  type ToolCount,
  type TurnRow,
  type UserRow,
  type UserSource,
  type UsersPage,
} from './api';
import { DEMO_APPROACHES } from './demoApproaches';
import { askDemoAgent, demoAgent, demoVersions, previewDemoAgent, saveDemoAgent } from './demoWorkings';
import { createOffersDemo, type OffersDemo } from './demoOffers';

/** The demo's password. */
export const DEMO_PASSWORD = 'demo';

/** How long the demo takes to answer, so the page's reading state shows. */
const LATENCY_MS = 250;

/** Wrong passwords in a row before the demo locks out, and for how long, as the control plane does. */
const LOCKOUT_FAILURES = 5;
const LOCKOUT_MS = 60_000;

/** The moment the demo's figures are placed back from. */
const NOW = Date.now();

/** A day, in milliseconds. */
const DAY_MS = 86_400_000;

/**
 * A generator of numbers from 0 to 1 that gives the same ones for the same seed (mulberry32).
 *
 * @param seed The seed.
 * @returns The generator.
 */
function seeded(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4_294_967_296;
  };
}

const random = seeded(20261129);

/**
 * Picks one of a list.
 *
 * @param items The list, which is not empty.
 * @returns One of its items.
 */
function pick<T>(items: readonly T[]): T {
  const item = items[Math.floor(random() * items.length)];
  if (item === undefined) {
    throw new Error('pick needs a list with items');
  }
  return item;
}

/**
 * A number between two, drawn evenly.
 *
 * @param low The least.
 * @param high The most.
 * @returns The number.
 */
function between(low: number, high: number): number {
  return low + random() * (high - low);
}

/** A made-up person of the demo, with how much they use the studio. */
interface DemoPerson {
  /** Their id. */
  id: string;
  /** Their name, or empty. */
  name: string;
  /** Their address. */
  email: string;
  /** How many days ago they signed up. */
  joined: number;
  /** How often they work, from 0 to 1. */
  pace: number;
  /** The credits they have left. */
  credits: number;
  /** Whether the invite list names them. */
  invited: boolean;
}

/** What one kind of turn does: what it is asked, its tools, its connectors, and what it generates. */
interface Recipe {
  /** The disciplines whose projects ask for it. */
  disciplines: string[];
  /** What the person asks, one of these. */
  messages: string[];
  /** Its tools and their calls. */
  tools: ToolCount[];
  /** The outside services it uses. */
  connectors: ConnectorUse[];
  /** Its generations and what each costs. */
  generations: { count: number; usd: number };
  /** The subagent it hands work to, if any. */
  subagent?: string;
  /** The engine it runs, if any: its app and tier. */
  engine?: { app: string; tier: string };
}

const RECIPES: Recipe[] = [
  {
    disciplines: ['media', 'animation'],
    messages: [
      'Board the opening scene: Mara climbs the lighthouse stairs at dusk, six shots, wide to close.',
      'Make a character sheet for the keeper: front, side, and back, in the watercolor style of the bible.',
      'Redo shot four with the lamp lit and the storm closer.',
    ],
    tools: [
      { tool: 'generate_image', calls: 6 },
      { tool: 'library_upsert', calls: 6 },
      { tool: 'update_plan', calls: 1 },
    ],
    connectors: [{ id: 'fal', name: 'fal', calls: 6 }],
    generations: { count: 6, usd: 0.15 },
  },
  {
    disciplines: ['media'],
    messages: [
      'Cut the three beach takes into a 30 second teaser over the new score.',
      'Tighten the cold open and add the title card at 0:12.',
    ],
    tools: [
      { tool: 'engine_call', calls: 9 },
      { tool: 'engine_files', calls: 2 },
      { tool: 'engine_start', calls: 1 },
      { tool: 'preview', calls: 1 },
      { tool: 'library_keep', calls: 1 },
    ],
    connectors: [{ id: 'engine:filmcraft', name: 'FilmCraft', calls: 14 }],
    generations: { count: 0, usd: 0 },
    engine: { app: 'filmcraft', tier: 'browser' },
  },
  {
    disciplines: ['music'],
    messages: [
      'Write a chorus for the night drive song and make two takes, female lead, 96 BPM.',
      'Make an instrumental bed for the trailer: slow strings under a storm.',
    ],
    tools: [
      { tool: 'generate_audio', calls: 2 },
      { tool: 'library_upsert', calls: 1 },
    ],
    connectors: [{ id: 'fal', name: 'fal', calls: 2 }],
    generations: { count: 2, usd: 0.09 },
  },
  {
    disciplines: ['media', 'design', 'games', 'architecture', 'music', 'art'],
    messages: [
      'Find three reference films for the lighting and say what each does with practicals.',
      'Research how coastal lighthouses were built in the 1890s and add the notes to the library.',
      'What do the best tabletop game boxes put on the back? Collect five examples.',
    ],
    tools: [
      { tool: 'web_search', calls: 4 },
      { tool: 'web_fetch', calls: 3 },
      { tool: 'library_upsert', calls: 1 },
    ],
    connectors: [{ id: 'web', name: 'The web', calls: 7 }],
    generations: { count: 0, usd: 0 },
    subagent: 'Research agent',
  },
  {
    disciplines: ['games', 'architecture', 'art'],
    messages: [
      'Model a low-poly lantern for the dock and export it as glTF.',
      'Block out the harbor level at 1:100 and render a top view.',
    ],
    tools: [
      { tool: 'engine_exec', calls: 6 },
      { tool: 'engine_screenshot', calls: 3 },
      { tool: 'engine_start', calls: 1 },
      { tool: 'library_keep', calls: 1 },
    ],
    connectors: [{ id: 'engine:blender', name: 'Blender', calls: 11 }],
    generations: { count: 0, usd: 0 },
    engine: { app: 'blender', tier: 'cpu' },
  },
  {
    disciplines: ['games'],
    messages: ['Save the dialogue script to the repository and give me the pull request link.'],
    tools: [
      { tool: 'github_read', calls: 3 },
      { tool: 'github_save', calls: 2 },
    ],
    connectors: [{ id: 'github', name: 'GitHub', calls: 5 }],
    generations: { count: 0, usd: 0 },
  },
  {
    disciplines: ['media', 'design', 'art', 'music'],
    messages: ['What palette should the poster use?', 'Which of these two endings works better for the short?'],
    tools: [{ tool: 'ask_user', calls: 1 }],
    connectors: [],
    generations: { count: 0, usd: 0 },
  },
  {
    disciplines: ['media', 'animation'],
    messages: ['Make an 8 second shot of the waves breaking at night from the storyboard frame.'],
    tools: [
      { tool: 'generate_video', calls: 1 },
      { tool: 'library_look', calls: 1 },
    ],
    connectors: [{ id: 'fal', name: 'fal', calls: 1 }],
    generations: { count: 1, usd: 2.84 },
  },
];

/** The loops and models the demo's turns run on, with how much more than the base price each costs. */
const AGENTS = [
  { loop: 'claude_sdk', model: 'claude-opus-5-5', price: 1 },
  { loop: 'claude_sdk', model: 'claude-opus-5-5', price: 1 },
  { loop: 'claude_sdk', model: 'claude-opus-5-5', price: 1 },
  { loop: 'claude_sdk', model: 'claude-fable-5-2', price: 1.6 },
  { loop: 'moody', model: 'openai/gpt-6.2-astra', price: 0.7 },
  { loop: 'moody', model: 'google/gemini-4-carbon', price: 0.5 },
] as const;

const PEOPLE: DemoPerson[] = [
  ['Ines Okafor', 'ines'],
  ['', 'theo.lambert'],
  ['Priya Raman', 'priya'],
  ['Jonas Weber', 'jonas.w'],
  ['Mara Lindqvist', 'mara'],
  ['', 'studio.north'],
  ['Kenji Sato', 'kenji'],
  ['Lucía Ferrer', 'lucia'],
  ['Sam Ortiz', 'sam'],
  ['', 'quinn.r'],
  ['Ada Mensah', 'ada'],
  ['Felix Novak', 'felix'],
  ['Rosa Bianchi', 'rosa'],
  ['', 'night.owl.games'],
].map(([name = '', handle = ''], index) => ({
  id: `00000000-0000-4000-8000-${String(index + 1).padStart(12, '0')}`,
  name,
  email: `${handle}@example.com`,
  joined: index < 3 ? Math.floor(between(1, 6)) : Math.floor(between(8, 140)),
  pace: index < 5 ? between(0.5, 1) : between(0.05, 0.5),
  credits: Math.round(between(0, 900)),
  invited: index % 4 !== 3,
}));

const PROJECT_NAMES: Record<string, string[]> = {
  media: ['The Keeper', 'Tide Lines', 'Harbor Lights'],
  music: ['Night Drive', 'Salt EP'],
  art: ['Sketchbook', 'Coastal studies'],
  design: ['Festival poster', 'Rebrand'],
  games: ['Lantern Bay', 'Dockside'],
  architecture: ['Pier pavilion'],
  animation: ['Gull', 'Short loop'],
};

/** The demo's projects, each its person's. */
const PROJECTS = PEOPLE.flatMap((person, index) =>
  Array.from({ length: 1 + (index % 3) }, (_, place) => {
    const discipline = pick(Object.keys(PROJECT_NAMES));
    return {
      id: `10000000-0000-4000-8000-${String(index * 10 + place).padStart(12, '0')}`,
      user: person,
      name: pick(PROJECT_NAMES[discipline] ?? ['Untitled project']),
      discipline,
      format: discipline === 'media' ? 'Film & TV' : '',
      made: Math.max(0, person.joined - Math.floor(between(0, 10))),
    };
  }),
);

/** The priced items, in the catalog's order, with their default margins. */
const MARGIN_ITEMS: readonly Pick<PricingItem, 'id' | 'name' | 'about' | 'default'>[] = catalog.margins.map(
  ({ id, name, about, percent }) => ({ id, name, about, default: percent }),
);

/** The margins the page set in this visit, by item; an item missing here is at its default. */
const margins = new Map<string, number>();

/**
 * An item's margin now: the one the page set, else its default.
 *
 * @param id The item's id.
 * @returns The margin, in percent.
 */
function marginOf(id: string): number {
  return margins.get(id) ?? MARGIN_ITEMS.find((item) => item.id === id)?.default ?? 0;
}

/** The machine tiers and what an hour of each costs Moody. */
const TIERS: readonly Pick<PricingTier, 'id' | 'name' | 'cost_usd_hour'>[] = catalog.tiers.map(
  ({ id, name, cost_usd_hour }) => ({ id, name, cost_usd_hour }),
);

/**
 * What an hour of a tier costs Moody.
 *
 * @param id The tier's id, or `browser`.
 * @returns The cost in US dollars, nothing for the browser.
 */
function hourCostOf(id: string): number {
  return TIERS.find((tier) => tier.id === id)?.cost_usd_hour ?? 0;
}

/**
 * What a tier's hour is charged at a machines margin: its cost plus the margin, in whole credits.
 *
 * @param cost The tier's cost an hour, in US dollars.
 * @param percent The machines margin.
 * @returns Credits an hour.
 */
function hourCredits(cost: number, percent: number): number {
  return Math.round((cost * (1 + percent / 100)) / catalog.credit_usd);
}

/**
 * The credits a charge takes: its cost plus a margin, to a thousandth of a credit.
 *
 * @param cost What it cost Moody, in US dollars.
 * @param percent The margin.
 * @returns The credits.
 */
function creditsFor(cost: number, percent: number): number {
  return Math.round(((cost * (1 + percent / 100)) / catalog.credit_usd) * 1000) / 1000;
}

/** What a web search or fetch costs Moody, the connectors' only paid calls in the demo. */
const WEB_CALL_USD = 0.005;

/** Every turn of the demo's ninety days, newest first, with its own user's id. */
const TURNS: TurnRow[] = [];
/** Every engine of the demo's ninety days, newest first. */
const ENGINES: SessionRow[] = [];

for (let day = 89; day >= 0; day -= 1) {
  // Use grows over the quarter, quieter at weekends
  const weekday = new Date(NOW - day * DAY_MS).getUTCDay();
  const busy = (1 + (90 - day) / 30) * (weekday === 0 || weekday === 6 ? 0.55 : 1);
  for (const person of PEOPLE) {
    const count = Math.floor(random() * person.pace * busy * 2.2);
    for (let place = 0; place < count && person.joined >= day; place += 1) {
      const owned = PROJECTS.filter((project) => project.user === person && project.made >= day);
      const project = owned.length > 0 ? pick(owned) : null;
      const recipes = RECIPES.filter((recipe) => project === null || recipe.disciplines.includes(project.discipline));
      const recipe = pick(recipes.length > 0 ? recipes : RECIPES);
      const agent = pick(AGENTS);
      const started = NOW - day * DAY_MS - Math.floor(between(0, day === 0 ? 10 : 23) * 3_600_000);
      const roll = random();
      const live = day === 0 && started > NOW - 600_000;
      const outcome: Outcome = live ? 'running' : roll < 0.04 ? 'error' : roll < 0.08 ? 'limit' : roll < 0.11 ? 'stopped' : 'answered';
      const inputTokens = Math.round(between(18_000, 420_000));
      const outputTokens = Math.round(between(1_500, 26_000));
      const modelUsd = outcome === 'running' ? 0 : ((inputTokens * 2.4e-6 + outputTokens * 15e-6) * agent.price);
      const generations = outcome === 'answered' ? recipe.generations.count : 0;
      const generationUsd = generations * recipe.generations.usd;
      const user = { id: person.id, email: person.email, name: person.name };
      TURNS.push({
        id: `20000000-0000-4000-8000-${String(TURNS.length).padStart(12, '0')}`,
        started_at: new Date(started).toISOString(),
        user,
        project: project === null ? null : { id: project.id, name: project.name, discipline: project.discipline, format: project.format },
        message: pick(recipe.messages),
        loop: outcome === 'running' ? null : agent.loop,
        model: outcome === 'running' ? null : agent.model,
        seconds: outcome === 'running' ? null : Math.round(between(15, 540) * 10) / 10,
        input_tokens: outcome === 'running' ? 0 : inputTokens,
        output_tokens: outcome === 'running' ? 0 : outputTokens,
        model_usd: modelUsd,
        generation_usd: generationUsd,
        cost_usd: modelUsd + generationUsd,
        tool_calls: recipe.tools.reduce((sum, tool) => sum + tool.calls, 0),
        tools: recipe.tools,
        subagents: recipe.subagent === undefined ? [] : [{ name: recipe.subagent, state: 'completed' }],
        generations,
        connectors: recipe.connectors,
        outcome,
        error:
          outcome === 'error'
            ? 'The model is busy right now. Try again in a minute.'
            : outcome === 'limit'
              ? 'This turn reached your spending limit of $15 and stopped. You can change the limit in your settings.'
              : null,
      });
      if (recipe.engine !== undefined) {
        const minutes = Math.round(between(4, 70) * 10) / 10;
        const hourCost = hourCostOf(recipe.engine.tier);
        const browser = recipe.engine.tier === 'browser';
        const open = day === 0 && started > NOW - 3_600_000;
        ENGINES.push({
          id: browser ? `browser-${String(ENGINES.length)}` : `30000000-0000-4000-8000-${String(ENGINES.length).padStart(12, '0')}`,
          user,
          project: project === null ? null : { id: project.id, name: project.name, discipline: project.discipline, format: project.format },
          app: recipe.engine.app,
          tier: recipe.engine.tier,
          status: open ? (browser ? 'ready' : 'running') : browser ? 'closed' : 'ended',
          created_at: new Date(started + 20_000).toISOString(),
          started_at: new Date(started + 45_000).toISOString(),
          ended_at: open ? null : new Date(started + 45_000 + minutes * 60_000).toISOString(),
          minutes: open && browser ? null : minutes,
          credits: browser ? 0 : creditsFor((minutes * hourCost) / 60, marginOf('compute')),
          end_reason: open || browser ? null : pick(['idle', 'stopped', 'idle', 'out of credits']),
        });
      }
    }
  }
}
TURNS.sort((a, b) => Date.parse(b.started_at) - Date.parse(a.started_at));
ENGINES.sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at));

/**
 * The first moment of a period: midnight UTC of its first day.
 *
 * @param days The period.
 * @returns Milliseconds since the epoch.
 */
function periodStart(days: Period): number {
  const today = new Date(NOW);
  return Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate()) - (days - 1) * DAY_MS;
}

/**
 * Counts names, largest first.
 *
 * @param names The names, one per thing counted.
 * @returns Each name with its count.
 */
function tally(names: string[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const name of names) {
    counts.set(name, (counts.get(name) ?? 0) + 1);
  }
  return [...counts.entries()].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}

/**
 * Counts the overview of a period from the demo's turns and engines, as the control plane does.
 *
 * @param days The period.
 * @returns The overview.
 */
function overviewOf(days: Period): Overview {
  const since = periodStart(days);
  const turns = TURNS.filter((turn) => Date.parse(turn.started_at) >= since);
  const engines = ENGINES.filter((run) => Date.parse(run.created_at) >= since);
  const reported = turns.filter((turn) => turn.outcome !== 'running');
  const costs = reported.map((turn) => turn.cost_usd).sort((a, b) => a - b);
  const latest = new Map<string, number>();
  for (const turn of TURNS) {
    latest.set(turn.user.id, Math.max(latest.get(turn.user.id) ?? 0, Date.parse(turn.started_at)));
  }
  const activeIn = (window: number): number => [...latest.values()].filter((when) => when >= NOW - window * DAY_MS).length;
  const spendBy = (key: 'loop' | 'model'): { name: string; usd: number; turns: number }[] => {
    const rows = new Map<string, { usd: number; turns: number }>();
    for (const turn of reported) {
      const row = rows.get(turn[key] ?? 'unknown') ?? { usd: 0, turns: 0 };
      rows.set(turn[key] ?? 'unknown', { usd: row.usd + turn.model_usd, turns: row.turns + 1 });
    }
    return [...rows.entries()].map(([name, row]) => ({ name, ...row })).sort((a, b) => b.usd - a.usd);
  };
  const outcomes: Partial<Record<Outcome, number>> = {};
  for (const turn of turns) {
    outcomes[turn.outcome] = (outcomes[turn.outcome] ?? 0) + 1;
  }
  const daily: DailyFigures[] = Array.from({ length: days }, (_, offset) => {
    const start = since + offset * DAY_MS;
    const that = turns.filter((turn) => Date.parse(turn.started_at) >= start && Date.parse(turn.started_at) < start + DAY_MS);
    return {
      day: new Date(start).toISOString().slice(0, 10),
      turns: that.length,
      active_users: new Set(that.map((turn) => turn.user.id)).size,
      spend_usd: that.reduce((sum, turn) => sum + turn.cost_usd, 0),
    };
  });
  const middle = Math.floor(costs.length / 2);
  return {
    days,
    since: new Date(since).toISOString(),
    generated_at: new Date(NOW).toISOString(),
    outages: [],
    users: {
      total: PEOPLE.length,
      new: PEOPLE.filter((person) => NOW - person.joined * DAY_MS >= since).length,
      active_1d: activeIn(1),
      active_7d: activeIn(7),
      active_30d: activeIn(30),
    },
    projects: {
      total: PROJECTS.length,
      new: PROJECTS.filter((project) => NOW - project.made * DAY_MS >= since).length,
      by_discipline: tally(PROJECTS.map((project) => project.discipline)).map(([discipline, projects]) => ({ discipline, projects })),
    },
    turns: {
      total: turns.length,
      outcomes,
      errors: outcomes.error ?? 0,
      limits: { budget: outcomes.limit ?? 0, steps: 0 },
    },
    spend: {
      model_usd: turns.reduce((sum, turn) => sum + turn.model_usd, 0),
      generation_usd: turns.reduce((sum, turn) => sum + turn.generation_usd, 0),
      generations: turns.reduce((sum, turn) => sum + turn.generations, 0),
      turn_average_usd: costs.length === 0 ? 0 : costs.reduce((sum, cost) => sum + cost, 0) / costs.length,
      turn_median_usd:
        costs.length === 0
          ? 0
          : costs.length % 2 === 1
            ? (costs[middle] ?? 0)
            : ((costs[middle - 1] ?? 0) + (costs[middle] ?? 0)) / 2,
      by_loop: spendBy('loop').map(({ name, usd, turns: count }) => ({ loop: name, usd, turns: count })),
      by_model: spendBy('model').map(({ name, usd, turns: count }) => ({ model: name, usd, turns: count })),
    },
    tokens: {
      input: turns.reduce((sum, turn) => sum + turn.input_tokens, 0),
      output: turns.reduce((sum, turn) => sum + turn.output_tokens, 0),
    },
    engines: {
      sessions: engines.length,
      minutes: engines.reduce((sum, run) => sum + (run.minutes ?? 0), 0),
      credits: engines.reduce((sum, run) => sum + run.credits, 0),
      credit_usd: catalog.credit_usd,
      by_app: tally(engines.map((run) => run.app)).map(([app, sessions]) => ({ app, sessions })),
      by_tier: tally(engines.map((run) => run.tier)).map(([tier, sessions]) => ({ tier, sessions })),
    },
    daily,
  };
}

/**
 * How each demo person found the product, by their place in {@link PEOPLE}: invented answers,
 * sites, and campaigns, with some skipped and some never asked.
 */
const SOURCE_OF: readonly (UserSource | null)[] = [
  { answer: 'friend', referrer: null, utm_source: null, landing: '/' },
  { answer: 'youtube', referrer: 'www.youtube.com', utm_source: null, landing: '/ai-video-maker/' },
  { answer: 'x', referrer: 't.co', utm_source: 'x', utm_campaign: 'launch', landing: '/' },
  { skipped: true, referrer: 'www.google.com', landing: '/pricing/' },
  { answer: 'search', referrer: 'www.google.com', landing: '/' },
  { answer: 'other', detail: 'A podcast about indie games', referrer: null, landing: '/' },
  { answer: 'community', referrer: 'www.reddit.com', landing: '/' },
  null,
  { answer: 'assistant', referrer: 'chatgpt.com', utm_source: 'chatgpt.com', landing: '/' },
  { skipped: true },
  { answer: 'friend', ref: 'ines', landing: '/app/' },
  null,
  { answer: 'instagram_tiktok', referrer: 'l.instagram.com', utm_source: 'instagram', landing: '/' },
  { answer: 'youtube', referrer: 'www.youtube.com', landing: '/' },
];

/** What the tally calls each way of finding the product that is not an answer of the catalog's. */
const SOURCE_NAMES: Readonly<Record<string, string>> = { skipped: 'Skipped', unasked: 'Not asked' };

/**
 * Tallies how the users found the product, most first, as the control plane does.
 *
 * @param rows The users table.
 * @returns One count per way.
 */
function sourcesOf(rows: readonly UserRow[]): SourceCount[] {
  const counts = new Map<string, number>();
  for (const row of rows) {
    const id = row.source?.answer ?? (row.source?.skipped === true ? 'skipped' : 'unasked');
    counts.set(id, (counts.get(id) ?? 0) + 1);
  }
  return [...counts]
    .map(([id, count]) => ({
      id,
      name: catalog.signup_sources.find((option) => option.id === id)?.name ?? SOURCE_NAMES[id] ?? id,
      count,
    }))
    .sort((a, b) => b.count - a.count);
}

/**
 * Counts the users table of a period from the demo's people, turns, and engines.
 *
 * @param days The period.
 * @returns One row per person.
 */
function usersOf(days: Period): UserRow[] {
  const since = periodStart(days);
  return PEOPLE.map((person, index) => {
    const theirs = TURNS.filter((turn) => turn.user.id === person.id);
    const inPeriod = theirs.filter((turn) => Date.parse(turn.started_at) >= since);
    const engines = ENGINES.filter((run) => run.user.id === person.id && Date.parse(run.created_at) >= since);
    const lastAgent = theirs.find((turn) => turn.loop !== null && Date.parse(turn.started_at) >= NOW - 30 * DAY_MS);
    return {
      id: person.id,
      email: person.email,
      name: person.name,
      signed_up: new Date(NOW - person.joined * DAY_MS).toISOString(),
      first:
        person.joined < days
          ? { made: theirs.length > 0, minutes: theirs.length > 0 ? 3 : null, ended: theirs[0]?.outcome ?? 'answered' }
          : null,
      last_active: theirs[0]?.started_at ?? null,
      credits: person.credits,
      invited: person.invited,
      projects: PROJECTS.filter((project) => project.user === person).length,
      turns: inPeriod.length,
      input_tokens: inPeriod.reduce((sum, turn) => sum + turn.input_tokens, 0),
      output_tokens: inPeriod.reduce((sum, turn) => sum + turn.output_tokens, 0),
      model_usd: inPeriod.reduce((sum, turn) => sum + turn.model_usd, 0),
      generation_usd: inPeriod.reduce((sum, turn) => sum + turn.generation_usd, 0),
      tool_calls: inPeriod.reduce((sum, turn) => sum + turn.tool_calls, 0),
      engine_sessions: engines.length,
      engine_minutes: engines.reduce((sum, run) => sum + (run.minutes ?? 0), 0),
      engine_credits: engines.reduce((sum, run) => sum + run.credits, 0),
      loop: lastAgent?.loop ?? null,
      model: lastAgent?.model ?? null,
      source: SOURCE_OF[index] ?? null,
    };
  });
}

/** The plans, as the control plane lists them. */
const PLANS: readonly Omit<PricingPlan, 'subscribers'>[] = catalog.plans.map(({ id, name, usd, week_credits }) => ({
  id,
  name,
  usd,
  week_credits,
}));

/** The top-up packs. */
const PACKS: readonly PricingPack[] = catalog.credit_packs.map(({ id, usd, credits }) => ({ id, usd, credits }));

/** The plan each demo person is on, by their place in {@link PEOPLE}, or `null` for none. */
const PLAN_OF: readonly (string | null)[] = ['plus', 'lite', 'ultra', 'lite', 'plus', null, 'lite', null, null, null, 'lite', null, 'plus', null];

/** The top-ups bought, each how many days ago and its pack. */
const TOP_UPS: readonly { ago: number; pack: string }[] = [
  { ago: 1, pack: 'pack-25' },
  { ago: 4, pack: 'pack-10' },
  { ago: 12, pack: 'pack-100' },
  { ago: 26, pack: 'pack-25' },
  { ago: 47, pack: 'pack-10' },
  { ago: 71, pack: 'pack-25' },
];

/**
 * Whether something that happened some days ago falls in a period.
 *
 * @param ago How many days ago it happened.
 * @param days The period.
 * @returns `true` where it is in the period.
 */
function inPeriod(ago: number, days: Period): boolean {
  return NOW - ago * DAY_MS >= periodStart(days);
}

/**
 * Counts the pricing section of a period from the demo's turns, engines, plans, and top-ups.
 *
 * What each item was charged is counted at its default margin, the one in force when the demo's
 * charges were made; the margin shown is the one in force now.
 *
 * @param days The period.
 * @returns The pricing figures.
 */
function pricingOf(days: Period): Pricing {
  const since = periodStart(days);
  const turns = TURNS.filter((turn) => turn.outcome !== 'running' && Date.parse(turn.started_at) >= since);
  const engines = ENGINES.filter((run) => run.tier !== 'browser' && Date.parse(run.created_at) >= since);
  const generated = (tool: string): { charges: number; cost: number[] } => {
    const made = turns.filter((turn) => turn.generation_usd > 0 && turn.tools.some((used) => used.tool === tool));
    return { charges: made.reduce((sum, turn) => sum + turn.generations, 0), cost: made.map((turn) => turn.generation_usd) };
  };
  const webCalls = turns.map((turn) => turn.connectors.find((used) => used.id === 'web')?.calls ?? 0).filter((calls) => calls > 0);
  const charged: Record<string, { charges: number; cost: number[] }> = {
    agent: { charges: turns.length, cost: turns.map((turn) => turn.model_usd) },
    images: generated('generate_image'),
    videos: generated('generate_video'),
    sound: generated('generate_audio'),
    connectors: { charges: webCalls.reduce((sum, calls) => sum + calls, 0), cost: webCalls.map((calls) => calls * WEB_CALL_USD) },
  };
  const items = MARGIN_ITEMS.map((item): PricingItem => {
    const compute = item.id === 'compute';
    const costs = compute
      ? engines.map((run) => ((run.minutes ?? 0) * hourCostOf(run.tier)) / 60)
      : (charged[item.id]?.cost ?? []);
    const credits = compute
      ? engines.reduce((sum, run) => sum + run.credits, 0)
      : costs.reduce((sum, cost) => sum + creditsFor(cost, item.default), 0);
    return {
      ...item,
      percent: marginOf(item.id),
      charges: compute ? engines.reduce((sum, run) => sum + Math.ceil(run.minutes ?? 0), 0) : (charged[item.id]?.charges ?? 0),
      cost_usd: costs.reduce((sum, cost) => sum + cost, 0),
      credits,
      revenue_usd: credits * catalog.credit_usd,
    };
  });
  const computeMargin = marginOf('compute');
  return {
    days,
    credit_usd: catalog.credit_usd,
    items,
    tiers: TIERS.map((tier) => {
      const credits = hourCredits(tier.cost_usd_hour, computeMargin);
      return { ...tier, hour_credits: credits, usd_hour: credits * catalog.credit_usd };
    }),
    plans: PLANS.map((plan) => ({ ...plan, subscribers: PLAN_OF.filter((id) => id === plan.id).length })),
    packs: [...PACKS],
    granted: {
      // A plan gives a weekly allowance and adds nothing to a balance, as the control plane grants none for it.
      plan: 0,
      purchase: TOP_UPS.filter((top) => inPeriod(top.ago, days)).reduce(
        (sum, top) => sum + (PACKS.find((pack) => pack.id === top.pack)?.credits ?? 0),
        0,
      ),
      signup: PEOPLE.filter((person) => inPeriod(person.joined, days)).length * catalog.signup_credits,
    },
  };
}

/**
 * Sets an item's margin for the visit, refusing as the control plane refuses.
 *
 * @param id The item's id.
 * @param percent The margin.
 * @returns The item's id, its margin now, and its default.
 * @throws AdminError 404 for an item the demo does not price, 400 for a margin outside 0 to 100.
 */
function setMarginOf(id: string, percent: number): MarginSaved {
  const item = MARGIN_ITEMS.find((candidate) => candidate.id === id);
  if (item === undefined) {
    throw new AdminError(404, `The control plane has no priced item called “${id}”.`);
  }
  if (!Number.isFinite(percent) || percent < 0 || percent > 100) {
    throw new AdminError(400, 'A margin is from 0 to 100 percent.');
  }
  margins.set(id, Math.round(percent * 100) / 100);
  return { id, percent: marginOf(id), default: item.default };
}

/** The credits granted by hand this visit, by the reference of the attempt, and whose they are. */
const granted = new Map<string, { user: string; grant: CreditGrant }>();

/**
 * Lists a person's grants of the visit, newest first.
 *
 * @param user The person's id.
 * @returns The grants.
 */
function grantsOf(user: string): CreditGrant[] {
  return [...granted.values()]
    .filter((entry) => entry.user === user)
    .map((entry) => entry.grant)
    .reverse();
}

/**
 * Grants a person credits for the visit, once per reference, refusing as the control plane refuses.
 *
 * @param user The person's id.
 * @param credits The credits.
 * @param reference The attempt's reference.
 * @returns Their balance after it, the grant as first recorded, and their grants.
 * @throws AdminError 400 for credits that are not a whole number from 1 to 100,000, 404 for no such person.
 */
function grantOf(user: string, credits: number, reference: string): GrantMade {
  if (!Number.isInteger(credits) || credits < 1 || credits > 100_000) {
    throw new AdminError(400, 'Credits are a whole number from 1 to 100,000.');
  }
  const person = PEOPLE.find((candidate) => candidate.id === user);
  if (person === undefined) {
    throw new AdminError(404, NO_ACCOUNT);
  }
  let entry = granted.get(reference);
  if (entry === undefined) {
    entry = { user, grant: { credits, at: new Date().toISOString() } };
    granted.set(reference, entry);
    person.credits += credits;
  }
  return { balance: person.credits, grant: entry.grant, grants: grantsOf(user) };
}

/** The pricing strategy, kept for the visit. */
const OFFERS: OffersDemo = createOffersDemo({
  now: NOW,
  creditUsd: catalog.credit_usd,
  marginOf,
  items: MARGIN_ITEMS.map((item) => item.id),
  periodStart,
});

/** The demo's count of wrong passwords in a row, and until when it is locked out. */
const guesses = { wrong: 0, lockedUntil: 0 };

/** The demo's models on offer, the newest one as a discovered model is shown. */
const DEMO_MODELS: AgentModel[] = [
  { id: 'claude-fable-5-2', label: 'Claude Fable 5.2', input: 8, output: 40, new: false },
  { id: 'claude-opus-5-7', label: 'Claude Opus 5.7', input: 4, output: 20, new: true },
  { id: 'claude-opus-5-6', label: 'Claude Opus 5.6', input: 4, output: 20, new: false },
  { id: 'claude-sonnet-5-6', label: 'Claude Sonnet 5.6', input: 2, output: 10, new: false },
  { id: 'claude-haiku-5-5', label: 'Claude Haiku 5.5', input: 0.1, output: 0.5, new: false },
];

/** What the demo's operator picked, by role. */
const modelChoices = new Map<ModelRoleName, string>();

/**
 * Answers the demo's models with the picks in force.
 *
 * @returns The models and what each role runs on.
 */
function demoModels(): AgentModels {
  const role = (name: ModelRoleName, automatic: string) => ({
    model: modelChoices.get(name) ?? automatic,
    chosen: modelChoices.get(name) ?? '',
    automatic,
  });
  return {
    models: DEMO_MODELS,
    default: role('default', 'claude-opus-5-6'),
    balanced: role('balanced', 'claude-sonnet-5-6'),
    free: role('free', 'claude-sonnet-5-6'),
  };
}

/**
 * Answers after the demo's latency.
 *
 * @param answer What to answer.
 * @returns The answer, a moment later.
 */
function later<T>(answer: () => T): Promise<T> {
  return new Promise((resolve, reject) => {
    window.setTimeout(() => {
      try {
        resolve(answer());
      } catch (error) {
        reject(error instanceof Error ? error : new Error(String(error)));
      }
    }, LATENCY_MS);
  });
}

/**
 * Made-up waits for the first words and the first real thing.
 *
 * @param days The period, or `0` for all time.
 * @returns The figures.
 */
function firstMinutesOf(days: Period | 0): FirstMinutes {
  const projects = days === 0 ? 640 : days * 6;
  return {
    days,
    projects,
    marks: [60, 180],
    word: { reached: projects, median_seconds: 6, within_minute: 0.97, within_three: 1 },
    thing: { reached: Math.round(projects * 0.9), median_seconds: 74, within_minute: 0.41, within_three: 0.78 },
  };
}

/**
 * Builds the demo's client for one password: one that answers where it is {@link DEMO_PASSWORD}
 * and refuses as the control plane refuses otherwise.
 *
 * @param password The password typed.
 * @returns The client.
 */
export function createDemoClient(password: string): AdminClient {
  /**
   * Checks the password as the control plane's gate does.
   *
   * @throws AdminError 401 for a wrong password, 429 while locked out.
   */
  const check = (): void => {
    const now = Date.now();
    if (guesses.lockedUntil > now) {
      throw new AdminError(429, `Too many wrong passwords. Try again in ${String(Math.ceil((guesses.lockedUntil - now) / 1000))} seconds.`);
    }
    if (password === DEMO_PASSWORD) {
      guesses.wrong = 0;
      return;
    }
    guesses.wrong += 1;
    if (guesses.wrong >= LOCKOUT_FAILURES) {
      guesses.wrong = 0;
      guesses.lockedUntil = now + LOCKOUT_MS;
      throw new AdminError(429, `Too many wrong passwords. Try again in ${String(LOCKOUT_MS / 1000)} seconds.`);
    }
    throw new AdminError(401, 'That password is not right.');
  };

  /**
   * Answers a route after the demo's latency, once the password is checked.
   *
   * @param answer What the route answers.
   * @returns The answer, a moment later.
   */
  const answered = <T,>(answer: () => T): Promise<T> =>
    later(() => {
      check();
      return answer();
    });

  return {
    overview: (days) =>
      later(() => {
        check();
        return overviewOf(days);
      }),
    users: (days) =>
      later((): UsersPage => {
        check();
        const users = usersOf(days);
        return { users, sources: sourcesOf(users), testers: null };
      }),
    turns: (days, user) =>
      later(() => {
        check();
        const since = periodStart(days);
        const turns = TURNS.filter((turn) => Date.parse(turn.started_at) >= since && (user === null || turn.user.id === user));
        return { total: turns.length, turns };
      }),
    firstMinutes: (days) =>
      later(() => {
        check();
        return firstMinutesOf(days);
      }),
    sessions: (days) =>
      later(() => {
        check();
        return ENGINES.filter((run) => Date.parse(run.created_at) >= periodStart(days));
      }),
    pricing: (days) =>
      later(() => {
        check();
        return pricingOf(days);
      }),
    setMargin: (item, percent) =>
      later(() => {
        check();
        return setMarginOf(item, percent);
      }),
    agentModels: () =>
      later(() => {
        check();
        return demoModels();
      }),
    setAgentModel: (role, model) =>
      later(() => {
        check();
        if (model === '') {
          modelChoices.delete(role);
        } else {
          modelChoices.set(role, model);
        }
        return demoModels();
      }),
    grantCredits: (user, credits, reference) =>
      later(() => {
        check();
        return grantOf(user, credits, reference);
      }),
    approaches: () => answered(() => DEMO_APPROACHES),
    agent: () => answered(demoAgent),
    saveAgent: (controls, note, after) => answered(() => saveDemoAgent(controls, note, after)),
    agentHistory: () => answered(demoVersions),
    previewAgent: (tried) => answered(() => previewDemoAgent(tried)),
    askAgent: (tried) => answered(() => askDemoAgent(tried)),
    grants: (user) =>
      later(() => {
        check();
        return grantsOf(user);
      }),
    offers: (days) => answered(() => OFFERS.offers(days)),
    createPlan: (body) => answered(() => OFFERS.createPlan(body)),
    updatePlan: (id, body) => answered(() => OFFERS.updatePlan(id, body)),
    createVersion: (id, body) => answered(() => OFFERS.createVersion(id, body)),
    setAnnual: (id, version, body) => answered(() => OFFERS.setAnnual(id, version, body)),
    deleteVersion: async (id, version) => {
      await answered(() => {
        OFFERS.deleteVersion(id, version);
        return null;
      });
    },
    createPromotion: (body) => answered(() => OFFERS.createPromotion(body)),
    updatePromotion: (id, body) => answered(() => OFFERS.updatePromotion(id, body)),
    endPromotion: (id) => answered(() => OFFERS.endPromotion(id)),
    createPerk: (body) => answered(() => OFFERS.createPerk(body)),
    updatePerk: (id, body) => answered(() => OFFERS.updatePerk(id, body)),
    endPerk: (id) => answered(() => OFFERS.endPerk(id)),
    saveOfferSettings: (body) => answered(() => OFFERS.saveOfferSettings(body)),
    syncStripe: () => answered(() => OFFERS.syncStripe()),
  };
}
