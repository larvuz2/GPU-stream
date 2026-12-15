/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The control plane's admin routes: their types, the guards that check their answers, and the client.
 *
 * The routes (`GET /v1/admin/overview`, `users`, `turns`, `sessions`, and `pricing`, documented in
 * `moody/control/admin.py` and the contract in `moody/STUDIO.md`) take no user's token but the
 * deployment's admin password, sent in a header of its own, `X-Moody-Admin`, and only to the
 * control plane's address ({@link createAdminClient}): never in an address, a cookie, or a log.
 * Each report answers for a period of whole UTC days ({@link PERIODS}). Two routes change
 * anything: `PUT /v1/admin/pricing/{item}`, which sets one priced item's margin
 * ({@link AdminClient.setMargin}), and `POST /v1/admin/users/{id}/credits`, which grants an
 * account credits by hand ({@link AdminClient.grantCredits}), once per reference the page makes
 * for the attempt; `GET /v1/admin/users/{id}/grants` lists those grants. A refusal leaves here as
 * an {@link AdminError} with its status: 401 for a missing or wrong password, 429 for a client
 * locked out after too many wrong ones, and 404 where the deployment set no password, which is
 * how the routes are switched off; a write's own refusals (400 out of bounds, 404 for an item the
 * control plane does not price or an account it does not have) carry their own words. A body is
 * `unknown` until a guard has checked it.
 *
 * {@link AdminClient} is what the page is written against; {@link createAdminClient} is its HTTP
 * implementation and the demo (`demo.ts`) its in-memory one.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from '../lib/narrow';

/** The periods a report covers, in whole UTC days, today's included. */
export const PERIODS = [1, 7, 30, 90] as const;

/** One period a report covers. */
export type Period = (typeof PERIODS)[number];

/** The period the page opens on, as the control plane's own default. */
export const DEFAULT_PERIOD: Period = 7;

/** How a turn of the agent ended, or that it has not. */
export const OUTCOMES = ['answered', 'error', 'stopped', 'limit', 'running'] as const;

/** One way a turn ended. */
export type Outcome = (typeof OUTCOMES)[number];

/** The header the admin password travels in. */
const PASSWORD_HEADER = 'X-Moody-Admin';

/** How long one report may take; a period of 90 days reads every event of those days. */
const REQUEST_TIMEOUT_MS = 60_000;

/** What a grant to an id that is no account's is refused with, as the control plane words it. */
export const NO_ACCOUNT = 'No such account.';

/** The most turns the page asks for, which is the control plane's own ceiling. */
export const TURN_ROWS = 1000;

/** A user as a row names them. */
export interface Person {
  /** The account's id. */
  id: string;
  /** The address it signs in with. */
  email: string;
  /** What the person is called, or empty where they said nothing. */
  name: string;
}

/** A project as a row names it. */
export interface ProjectRef {
  /** The project's id. */
  id: string;
  /** Its name. */
  name: string;
  /** The catalog's discipline it is of. */
  discipline: string;
  /** Its format within that discipline, or empty. */
  format: string;
}

/** The figures at the top of the page, for a period. */
export interface Overview {
  /** The period, in days. */
  days: number;
  /** When the period began, the first of its UTC days. */
  since: string;
  /** When the figures were read. */
  generated_at: string;
  /** Accounts: all of them, those made in the period, and those that began a turn in the last 1, 7, and 30 days. */
  users: { total: number; new: number; active_1d: number; active_7d: number; active_30d: number };
  /** Projects: all of them, those made in the period, and all of them by discipline. */
  projects: { total: number; new: number; by_discipline: { discipline: string; projects: number }[] };
  /** The period's turns, how each ended, the errors among them, and the limits they reached. */
  turns: {
    total: number;
    outcomes: Partial<Record<Outcome, number>>;
    errors: number;
    limits: { budget: number; steps: number };
  };
  /** What the period's turns cost: the model and generations, per turn, by loop, and by model. */
  spend: {
    model_usd: number;
    generation_usd: number;
    generations: number;
    turn_average_usd: number;
    turn_median_usd: number;
    by_loop: { loop: string; usd: number; turns: number }[];
    by_model: { model: string; usd: number; turns: number }[];
  };
  /** The tokens the period's turns read and wrote. */
  tokens: { input: number; output: number };
  /** The period's engines, their minutes, the credits charged for them, a credit's price, and how they divide. */
  engines: {
    sessions: number;
    minutes: number;
    credits: number;
    credit_usd: number;
    by_app: { app: string; sessions: number }[];
    by_tier: { tier: string; sessions: number }[];
  };
  /** Each UTC day of the period: its turns, the users who began one, and what they cost. */
  daily: DailyFigures[];
}

/** One UTC day of the overview's series. */
export interface DailyFigures {
  /** The day, `YYYY-MM-DD`. */
  day: string;
  /** Turns begun that day. */
  turns: number;
  /** Users who began a turn that day. */
  active_users: number;
  /** What that day's turns cost, model and generations together. */
  spend_usd: number;
}

/** One account, with its use of the period. */
export interface UserRow extends Person {
  /** When it signed up. */
  signed_up: string;
  /** The latest turn, project change, or engine it was seen in, or `null` for none. */
  last_active: string | null;
  /** The credits it has left. */
  credits: number;
  /** Whether the invite list names it. */
  invited: boolean;
  /** Its projects, all of them. */
  projects: number;
  /** Its turns in the period. */
  turns: number;
  /** The tokens its turns read. */
  input_tokens: number;
  /** The tokens its turns wrote. */
  output_tokens: number;
  /** What the model cost for its turns. */
  model_usd: number;
  /** What its generations cost. */
  generation_usd: number;
  /** Its turns' tool calls. */
  tool_calls: number;
  /** Its engines in the period, the browser's included. */
  engine_sessions: number;
  /** Their minutes. */
  engine_minutes: number;
  /** The credits charged for its engines in the period. */
  engine_credits: number;
  /** The loop of its latest turn of the last 30 days, or `null`. */
  loop: string | null;
  /** The model of that turn, or `null`. */
  model: string | null;
}

/** A tool and how often a turn called it. */
export interface ToolCount {
  /** The tool's name, as Moody names it. */
  tool: string;
  /** Its calls. */
  calls: number;
}

/** An outside service a turn used, and how often. */
export interface ConnectorUse {
  /** The connector's id: `fal`, `github`, `web`, `engine`, or `engine:<app>`. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** Its calls; none where an engine's calls could not be told apart by app. */
  calls: number;
}

/** A subagent of a turn, as its last card left it. */
export interface SubagentRef {
  /** Its title. */
  name: string;
  /** Where it ended: `completed`, `failed`, `stopped`, or `working`. */
  state: string;
}

/** One turn of the agent: what the operator calls a session, and what it was for. */
export interface TurnRow {
  /** The turn's id. */
  id: string;
  /** When it began. */
  started_at: string;
  /** Whose it was. */
  user: Person;
  /** Its project, or `null` for one since deleted. */
  project: ProjectRef | null;
  /** The first words of the message that began it. */
  message: string;
  /** The loop it ran on, or `null` before it reported. */
  loop: string | null;
  /** The model that answered, or `null` before it reported. */
  model: string | null;
  /** How long it took, in seconds, or `null` while it runs. */
  seconds: number | null;
  /** The tokens it read: its context. */
  input_tokens: number;
  /** The tokens it wrote. */
  output_tokens: number;
  /** What the model cost. */
  model_usd: number;
  /** What its generations cost, where their results said. */
  generation_usd: number;
  /** Both together. */
  cost_usd: number;
  /** Its tool calls. */
  tool_calls: number;
  /** Each tool it called, most called first. */
  tools: ToolCount[];
  /** Its subagents. */
  subagents: SubagentRef[];
  /** Its generations. */
  generations: number;
  /** The outside services it used, most called first. */
  connectors: ConnectorUse[];
  /** How it ended. */
  outcome: Outcome;
  /** The error it ended on, or `null`. */
  error: string | null;
}

/** A page of the turns table. */
export interface TurnsPage {
  /** How many turns the period had, before the limit. */
  total: number;
  /** The newest of them, up to the limit. */
  turns: TurnRow[];
}

/** One engine of the period: a session on a machine, or an app in a person's browser tab. */
export interface SessionRow {
  /** The session's id, or `browser-<event>` for a run in the browser. */
  id: string;
  /** Whose it was. */
  user: Person;
  /** Its project, or `null` where it had none. */
  project: ProjectRef | null;
  /** The app it ran. */
  app: string;
  /** The machine tier, or `browser`. */
  tier: string;
  /** Where it stands: a session's status, or the browser's `ready`, `closed`, or `failed`. */
  status: string;
  /** When it was asked for. */
  created_at: string;
  /** When it started, or `null`. */
  started_at: string | null;
  /** When it ended, or `null`. */
  ended_at: string | null;
  /** The minutes it ran, or `null` where no end was recorded in the browser. */
  minutes: number | null;
  /** The credits it was charged. */
  credits: number;
  /** Why it ended, where that was recorded. */
  end_reason: string | null;
}

/** One priced item: its margin, the catalog's default, and what it was charged in the period. */
export interface PricingItem {
  /** The item's id, also the ledger reason of its charges: `agent`, `images`, `compute`, and so on. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** One line on what it covers. */
  about: string;
  /** The margin charged on its cost from now on, in percent of the cost. */
  percent: number;
  /** The catalog's margin for it, which applies where the operator set none. */
  default: number;
  /** Its charges in the period: the ledger's rows of its reason. */
  charges: number;
  /** What those charges cost Moody, in US dollars. */
  cost_usd: number;
  /** The credits they took, positive and possibly fractional. */
  credits: number;
  /** Those credits in US dollars. */
  revenue_usd: number;
}

/** One machine tier, priced at the live machines margin. */
export interface PricingTier {
  /** The tier's id. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** What an hour of it costs Moody, in US dollars. */
  cost_usd_hour: number;
  /** What an hour of it is charged, in whole credits. */
  hour_credits: number;
  /** Those credits in US dollars. */
  usd_hour: number;
}

/** One plan, and how many accounts are on it now. */
export interface PricingPlan {
  /** The plan's id. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** Its price a month, in US dollars. */
  usd: number;
  /** The credits a month its price buys, which its weekly allowance is worked out from. */
  credits: number;
  /** The credits its allowance gives each week (`billing.week_credits`). */
  week_credits: number;
  /** Accounts on it now. */
  subscribers: number;
}

/** One top-up pack. */
export interface PricingPack {
  /** The pack's id. */
  id: string;
  /** Its price, in US dollars. */
  usd: number;
  /** The credits it grants. */
  credits: number;
}

/** The credits granted in the period, by why they were granted. */
export interface Granted {
  /** By plans' paid invoices. */
  plan: number;
  /** By top-ups. */
  purchase: number;
  /** As starting credits. */
  signup: number;
}

/** The pricing section's figures, for a period. */
export interface Pricing {
  /** The period, in days. */
  days: number;
  /** What one credit is worth, in US dollars. */
  credit_usd: number;
  /** The priced items, in the catalog's order. */
  items: PricingItem[];
  /** The machine tiers. */
  tiers: PricingTier[];
  /** The plans. */
  plans: PricingPlan[];
  /** The top-up packs. */
  packs: PricingPack[];
  /** The credits granted in the period. */
  granted: Granted;
}

/** What a margin's change answers with: the item, its margin now, and its default. */
export interface MarginSaved {
  /** The item's id. */
  id: string;
  /** Its margin now, in percent. */
  percent: number;
  /** The catalog's margin for it. */
  default: number;
}

/** Credits granted to an account by hand, as the ledger recorded them. */
export interface CreditGrant {
  /** How many credits. */
  credits: number;
  /** When they were granted. */
  at: string;
}

/** What a grant answers with: the account's balance after it, the grant as recorded, and all its grants. */
export interface GrantMade {
  /** The account's credits after the grant. */
  balance: number;
  /** The grant; the first one recorded, where the attempt's reference had been sent before. */
  grant: CreditGrant;
  /** The account's grants, newest first. */
  grants: CreditGrant[];
}

/** What the page reads, whoever answers it: the control plane, or the demo. */
export interface AdminClient {
  /**
   * Reads the figures at the top of the page; also how a password is first checked.
   *
   * @throws AdminError For a refusal or no answer.
   */
  overview(days: Period): Promise<Overview>;
  /**
   * Reads the users table.
   *
   * @throws AdminError For a refusal or no answer.
   */
  users(days: Period): Promise<UserRow[]>;
  /**
   * Reads the turns table, of one user's where `user` names one.
   *
   * @throws AdminError For a refusal or no answer.
   */
  turns(days: Period, user: string | null): Promise<TurnsPage>;
  /**
   * Reads the engine sessions table.
   *
   * @throws AdminError For a refusal or no answer.
   */
  sessions(days: Period): Promise<SessionRow[]>;
  /**
   * Reads the pricing section: each item's margin and what it was charged, the tiers, and the plans.
   *
   * @throws AdminError For a refusal or no answer.
   */
  pricing(days: Period): Promise<Pricing>;
  /**
   * Sets one priced item's margin, which applies to what is charged from then on.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  setMargin(item: string, percent: number): Promise<MarginSaved>;
  /**
   * Grants an account credits by hand, once per `reference`, which the page makes for the attempt.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  grantCredits(user: string, credits: number, reference: string): Promise<GrantMade>;
  /**
   * Reads the credits granted to an account by hand, newest first.
   *
   * @throws AdminError For a refusal or no answer.
   */
  grants(user: string): Promise<CreditGrant[]>;
}

/** A refused or failed admin request. */
export class AdminError extends Error {
  /** The HTTP status, or 0 when no answer arrived. */
  readonly status: number;

  /**
   * @param status The HTTP status of the failure, or 0 for none.
   * @param message What the page tells the operator.
   */
  constructor(status: number, message: string) {
    super(message);
    this.name = 'AdminError';
    this.status = status;
  }
}

const isNullableString = nullable(isString);
const isNullableNumber = nullable(isNumber);

/**
 * Builds a guard for a value that is one of a fixed list.
 *
 * @param values The values allowed.
 * @returns The guard.
 */
function oneOf<T extends string>(values: readonly T[]): Guard<T> {
  return (value: unknown): value is T => values.some((allowed) => allowed === value);
}

/**
 * Builds a guard for an object whose every value passes a guard: a count by name.
 *
 * @param guard The guard for one value.
 * @returns The guard.
 */
function recordOf<T>(guard: Guard<T>): Guard<Record<string, T>> {
  return (value: unknown): value is Record<string, T> => isRecord(value) && Object.values(value).every(guard);
}

/** Checks a value into a {@link Person}. */
const isPerson: Guard<Person> = (value): value is Person =>
  isRecord(value) && isString(value.id) && isString(value.email) && isString(value.name);

/** Checks a value into a {@link ProjectRef}. */
const isProjectRef: Guard<ProjectRef> = (value): value is ProjectRef =>
  isRecord(value) && isString(value.id) && isString(value.name) && isString(value.discipline) && isString(value.format);

/** Checks a value into a {@link DailyFigures}. */
const isDaily: Guard<DailyFigures> = (value): value is DailyFigures =>
  isRecord(value) &&
  isString(value.day) &&
  isNumber(value.turns) &&
  isNumber(value.active_users) &&
  isNumber(value.spend_usd);

/**
 * Checks a value into a row of a breakdown: a name under `key` and a number under each of `numbers`.
 *
 * @param key The field that names the row.
 * @param numbers The fields that count it.
 * @returns The guard.
 */
function isBreakdown<T>(key: string, ...numbers: string[]): Guard<T> {
  return (value: unknown): value is T =>
    isRecord(value) && isString(value[key]) && numbers.every((name) => isNumber(value[name]));
}

/** Checks a value into an {@link Overview}. */
const isOverview: Guard<Overview> = (value): value is Overview => {
  if (!isRecord(value) || !isNumber(value.days) || !isString(value.since) || !isString(value.generated_at)) {
    return false;
  }
  const { users, projects, turns, spend, tokens, engines } = value;
  return (
    isRecord(users) &&
    ['total', 'new', 'active_1d', 'active_7d', 'active_30d'].every((name) => isNumber(users[name])) &&
    isRecord(projects) &&
    isNumber(projects.total) &&
    isNumber(projects.new) &&
    arrayOf(isBreakdown('discipline', 'projects'))(projects.by_discipline) &&
    isRecord(turns) &&
    isNumber(turns.total) &&
    recordOf(isNumber)(turns.outcomes) &&
    isNumber(turns.errors) &&
    isRecord(turns.limits) &&
    isNumber(turns.limits.budget) &&
    isNumber(turns.limits.steps) &&
    isRecord(spend) &&
    ['model_usd', 'generation_usd', 'generations', 'turn_average_usd', 'turn_median_usd'].every((name) =>
      isNumber(spend[name]),
    ) &&
    arrayOf(isBreakdown('loop', 'usd', 'turns'))(spend.by_loop) &&
    arrayOf(isBreakdown('model', 'usd', 'turns'))(spend.by_model) &&
    isRecord(tokens) &&
    isNumber(tokens.input) &&
    isNumber(tokens.output) &&
    isRecord(engines) &&
    ['sessions', 'minutes', 'credits', 'credit_usd'].every((name) => isNumber(engines[name])) &&
    arrayOf(isBreakdown('app', 'sessions'))(engines.by_app) &&
    arrayOf(isBreakdown('tier', 'sessions'))(engines.by_tier) &&
    arrayOf(isDaily)(value.daily)
  );
};

/** Checks a value into a {@link UserRow}. */
const isUserRow: Guard<UserRow> = (value): value is UserRow =>
  isPerson(value) &&
  isRecord(value) &&
  isString(value.signed_up) &&
  isNullableString(value.last_active) &&
  isBoolean(value.invited) &&
  [
    'credits',
    'projects',
    'turns',
    'input_tokens',
    'output_tokens',
    'model_usd',
    'generation_usd',
    'tool_calls',
    'engine_sessions',
    'engine_minutes',
    'engine_credits',
  ].every((name) => isNumber(value[name])) &&
  isNullableString(value.loop) &&
  isNullableString(value.model);

/** Checks a value into a {@link TurnRow}. */
const isTurnRow: Guard<TurnRow> = (value): value is TurnRow =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.started_at) &&
  isPerson(value.user) &&
  nullable(isProjectRef)(value.project) &&
  isString(value.message) &&
  isNullableString(value.loop) &&
  isNullableString(value.model) &&
  isNullableNumber(value.seconds) &&
  ['input_tokens', 'output_tokens', 'model_usd', 'generation_usd', 'cost_usd', 'tool_calls', 'generations'].every(
    (name) => isNumber(value[name]),
  ) &&
  arrayOf(isBreakdown<ToolCount>('tool', 'calls'))(value.tools) &&
  arrayOf(
    (connector: unknown): connector is ConnectorUse =>
      isRecord(connector) && isString(connector.id) && isString(connector.name) && isNumber(connector.calls),
  )(value.connectors) &&
  arrayOf((agent: unknown): agent is SubagentRef => isRecord(agent) && isString(agent.name) && isString(agent.state))(
    value.subagents,
  ) &&
  oneOf(OUTCOMES)(value.outcome) &&
  isNullableString(value.error);

/** Checks a value into a {@link SessionRow}. */
const isSessionRow: Guard<SessionRow> = (value): value is SessionRow =>
  isRecord(value) &&
  isString(value.id) &&
  isPerson(value.user) &&
  nullable(isProjectRef)(value.project) &&
  isString(value.app) &&
  isString(value.tier) &&
  isString(value.status) &&
  isString(value.created_at) &&
  isNullableString(value.started_at) &&
  isNullableString(value.ended_at) &&
  isNullableNumber(value.minutes) &&
  isNumber(value.credits) &&
  isNullableString(value.end_reason);

/** Checks a value into a {@link PricingItem}. */
const isPricingItem: Guard<PricingItem> = (value): value is PricingItem =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.about) &&
  ['percent', 'default', 'charges', 'cost_usd', 'credits', 'revenue_usd'].every((name) => isNumber(value[name]));

/** Checks a value into a {@link PricingTier}. */
const isPricingTier: Guard<PricingTier> = (value): value is PricingTier =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isNumber(value.cost_usd_hour) &&
  isNumber(value.hour_credits) &&
  isNumber(value.usd_hour);

/** Checks a value into a {@link PricingPlan}. */
const isPricingPlan: Guard<PricingPlan> = (value): value is PricingPlan =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isNumber(value.usd) &&
  isNumber(value.credits) &&
  isNumber(value.week_credits) &&
  isNumber(value.subscribers);

/** Checks a value into a {@link PricingPack}. */
const isPricingPack: Guard<PricingPack> = (value): value is PricingPack =>
  isRecord(value) && isString(value.id) && isNumber(value.usd) && isNumber(value.credits);

/** Checks a value into a {@link Pricing}. */
const isPricing: Guard<Pricing> = (value): value is Pricing =>
  isRecord(value) &&
  isNumber(value.days) &&
  isNumber(value.credit_usd) &&
  arrayOf(isPricingItem)(value.items) &&
  arrayOf(isPricingTier)(value.tiers) &&
  arrayOf(isPricingPlan)(value.plans) &&
  arrayOf(isPricingPack)(value.packs) &&
  isRecord(value.granted) &&
  isNumber(value.granted.plan) &&
  isNumber(value.granted.purchase) &&
  isNumber(value.granted.signup);

/** Checks a value into a {@link MarginSaved}. */
const isMarginSaved: Guard<MarginSaved> = (value): value is MarginSaved =>
  isRecord(value) && isString(value.id) && isNumber(value.percent) && isNumber(value.default);

/** Checks a value into a {@link CreditGrant}. */
const isCreditGrant: Guard<CreditGrant> = (value): value is CreditGrant =>
  isRecord(value) && isNumber(value.credits) && isString(value.at);

/** Checks a value into a {@link GrantMade}. */
const isGrantMade: Guard<GrantMade> = (value): value is GrantMade =>
  isRecord(value) && isNumber(value.balance) && isCreditGrant(value.grant) && arrayOf(isCreditGrant)(value.grants);

/**
 * Words a refusal for the operator: the control plane's own where it gave some, else what the
 * status means here.
 *
 * @param status The HTTP status.
 * @param payload The parsed body, if any.
 * @param missing What a 404 means for this request, where it is not the routes being switched off.
 * @returns The message.
 */
function refusal(status: number, payload: unknown, missing?: string): string {
  if (status === 404 && missing !== undefined) {
    return missing;
  }
  if (status === 404) {
    return 'The admin pages are switched off on this control plane. Set MOODY_ADMIN_PASSWORD in its Modal Secret and redeploy it.';
  }
  if (isRecord(payload) && isString(payload.error)) {
    return payload.error;
  }
  if (isRecord(payload) && isString(payload.detail)) {
    return payload.detail;
  }
  return `The control plane answered with status ${status}.`;
}

/**
 * Builds the HTTP client of the admin routes for one password.
 *
 * The password is sent in its header to the control plane alone, on every request, with no
 * cookie and no referrer, and the browser is told to keep none of the answers.
 *
 * @param baseUrl The control plane's address, with no trailing slash.
 * @param password The admin password the operator typed.
 * @returns The client.
 */
export function createAdminClient(baseUrl: string, password: string): AdminClient {
  /**
   * Asks one admin route and checks its answer.
   *
   * @param route The route's path after `/v1/admin/`.
   * @param params Its query.
   * @param guard The answer's shape.
   * @param change For a write, its method, its JSON body, and what a 404 means for it; a read has none.
   * @param change.method The write's method.
   * @param change.body The JSON body.
   * @param change.missing What a 404 means for it.
   * @returns The answer.
   * @throws AdminError For a refusal, no answer, or an answer of the wrong shape.
   */
  async function ask<T>(
    route: string,
    params: Record<string, string>,
    guard: Guard<T>,
    change?: { method: 'PUT' | 'POST'; body: unknown; missing: string },
  ): Promise<T> {
    const query = new URLSearchParams(params).toString();
    let response: Response;
    try {
      response = await fetch(`${baseUrl}/v1/admin/${route}${query === '' ? '' : `?${query}`}`, {
        method: change === undefined ? 'GET' : change.method,
        headers: {
          Accept: 'application/json',
          [PASSWORD_HEADER]: password,
          ...(change === undefined ? {} : { 'Content-Type': 'application/json' }),
        },
        body: change === undefined ? undefined : JSON.stringify(change.body),
        cache: 'no-store',
        credentials: 'omit',
        referrerPolicy: 'no-referrer',
        signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
      });
    } catch {
      throw new AdminError(0, 'Could not reach the control plane. Check the connection and try again.');
    }
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      throw new AdminError(response.status, refusal(response.status, payload, change?.missing));
    }
    if (!guard(payload)) {
      throw new AdminError(response.status, 'The control plane answered in a shape this page does not read.');
    }
    return payload;
  }

  return {
    overview: (days) => ask('overview', { days: String(days) }, isOverview),
    users: async (days) =>
      (
        await ask(
          'users',
          { days: String(days) },
          (value: unknown): value is { users: UserRow[] } => isRecord(value) && arrayOf(isUserRow)(value.users),
        )
      ).users,
    turns: (days, user) =>
      ask(
        'turns',
        { days: String(days), limit: String(TURN_ROWS), ...(user === null ? {} : { user }) },
        (value: unknown): value is TurnsPage =>
          isRecord(value) && isNumber(value.total) && arrayOf(isTurnRow)(value.turns),
      ),
    sessions: async (days) =>
      (
        await ask(
          'sessions',
          { days: String(days) },
          (value: unknown): value is { sessions: SessionRow[] } =>
            isRecord(value) && arrayOf(isSessionRow)(value.sessions),
        )
      ).sessions,
    pricing: (days) => ask('pricing', { days: String(days) }, isPricing),
    setMargin: (item, percent) =>
      ask(`pricing/${encodeURIComponent(item)}`, {}, isMarginSaved, {
        method: 'PUT',
        body: { percent },
        missing: `The control plane has no priced item called “${item}”.`,
      }),
    grantCredits: (user, credits, reference) =>
      ask(`users/${encodeURIComponent(user)}/credits`, {}, isGrantMade, {
        method: 'POST',
        body: { credits, reference },
        missing: NO_ACCOUNT,
      }),
    grants: async (user) =>
      (
        await ask(
          `users/${encodeURIComponent(user)}/grants`,
          {},
          (value: unknown): value is { grants: CreditGrant[] } => isRecord(value) && arrayOf(isCreditGrant)(value.grants),
        )
      ).grants,
  };
}
