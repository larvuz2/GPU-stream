/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The control plane's admin routes: their types, the guards that check their answers, and the client.
 *
 * The routes (`GET /v1/admin/overview`, `users`, `turns`, `first-minutes`, `sessions`, `pricing`, and `models`, documented in
 * `moody/control/admin.py` and the contract in `moody/STUDIO.md`) take no user's token but the
 * deployment's admin password, sent in a header of its own, `X-Moody-Admin`, and only to the
 * control plane's address ({@link createAdminClient}): never in an address, a cookie, or a log.
 * Each report answers for a period of whole UTC days ({@link PERIODS}), `models` aside. Three routes change
 * anything: `PUT /v1/admin/pricing/{item}`, which sets one priced item's margin
 * ({@link AdminClient.setMargin}), `PUT /v1/admin/models/{role}`, which picks the default or
 * builder model ({@link AdminClient.setAgentModel}), and `POST /v1/admin/users/{id}/credits`, which grants an
 * account credits by hand ({@link AdminClient.grantCredits}), once per reference the page makes
 * for the attempt; `GET /v1/admin/users/{id}/grants` lists those grants. A refusal leaves here as
 * an {@link AdminError} with its status: 401 for a missing or wrong password, 429 for a client
 * locked out after too many wrong ones, and 404 where the deployment set no password, which is
 * how the routes are switched off; a write's own refusals (400 out of bounds, 404 for an item the
 * control plane does not price or an account it does not have) carry their own words. A body is
 * `unknown` until a guard has checked it.
 *
 * The pricing strategy's routes (`/v1/admin/offers`, `plans`, `promotions`, `perks`, and
 * `offers/settings` and `offers/stripe`) read and change what is on offer: plans and their
 * append-only versions, promotions, and perks. Each write is bounded where the control plane takes
 * it, which answers 400 or 409 with a sentence the page shows as it is; an offer priced under the
 * cost floor is a 409 whose sentence begins `Below cost` ({@link isBelowCost}) until it is sent
 * again with `accept_below_cost`, and every write is a 503 until the pricing migration is applied.
 * Their answers carry money in integer US cents and times in ISO 8601 UTC. A plan's credits are
 * its version's `week_credits`, whole credits a week on either interval, in what the routes return
 * and in what makes a version; a monthly figure, where the page compares one with a price, is
 * worked out from it (`monthCredits` in `lib/catalog.ts`).
 *
 * `GET /v1/admin/approaches` ({@link AdminClient.approaches}) is the list of every way Moody makes video
 * and music (`moody/control/approaches.py`), with where each comes from, and the models on offer. It has
 * no period and holds nothing of a user.
 *
 * `GET /v1/admin/agent` ({@link AdminClient.agent}) is everything the agent has and the operator's settings
 * for it (`workings.ts` holds their shapes); `PUT` puts a changed document in use as a new version, refused with 409
 * where another was saved since; `agent/history` lists the versions; and `agent/preview` and `agent/ask` try a
 * request on settings that need not be saved, the first with no model and the second with one paid request.
 *
 * {@link AdminClient} is what the page is written against; {@link createAdminClient} is its HTTP
 * implementation and the demo (`demo.ts`) its in-memory one.
 * @module
 */
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from '../lib/narrow';
import { isPromotionMoney } from '../lib/offers';
import {
  isFirstStep,
  isHistory,
  isPreview,
  isStoredControls,
  isWorkings,
  type Controls,
  type FirstStep,
  type PastVersion,
  type Preview,
  type StoredControls,
  type Workings,
} from './workings';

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
  /** What is refusing Moody's own account now, none where nothing is; left out by a server older than this page. */
  outages?: Outage[];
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

/** A service refusing Moody's account: fal (`generation`) or the agent's model (`model`). */
export interface Outage {
  /** What is refused. */
  service: 'generation' | 'model';
  /** The first refusal within the period since the service last did its work. */
  since: string;
  /** The latest refusal. */
  latest: string;
  /** How many refusals since then. */
  refusals: number;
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
  /**
   * How the account found the product, or `null` where nothing was recorded; absent from a control
   * plane that records none.
   */
  source?: UserSource | null;
  /**
   * What an account new in the period got from its first visit, or `null` for an older account and
   * one that never sent a message; absent from a control plane that does not say.
   */
  first?: FirstVisit | null;
  /**
   * `null` for an account that is paid for, else whether its free video was made; absent from a
   * control plane that does not tell them apart.
   */
  free?: { video_made: boolean } | null;
}

/** The accounts of the users table that are not paid for, summed. */
export interface Testers {
  /** How many there are. */
  accounts: number;
  /** How many made their free video. */
  videos_made: number;
  /** What their models and generations cost in the period, in dollars. */
  cost_usd: number;
}

/** What an account got from its first visit. */
export interface FirstVisit {
  /** Whether it showed or kept anything made. */
  made: boolean;
  /** Minutes from its first message to the first such thing, or `null` for none. */
  minutes: number | null;
  /** How its last turn ended, as a turn's outcome. */
  ended: string;
}

/**
 * How an account found the product: where its browser first arrived from, and its answer to the
 * studio's question. Each field is absent or `null` where it was not recorded.
 */
export interface UserSource {
  /** The host of the site that linked to the first page. */
  referrer?: string | null;
  /** The first page's `utm_source`. */
  utm_source?: string | null;
  /** The first page's `utm_medium`. */
  utm_medium?: string | null;
  /** The first page's `utm_campaign`. */
  utm_campaign?: string | null;
  /** The first page's `ref`. */
  ref?: string | null;
  /** The path of the first page. */
  landing?: string | null;
  /** The answer, by the catalog's `signup_sources` identifier. */
  answer?: string | null;
  /** What the person wrote with the answer that asks where. */
  detail?: string | null;
  /** Whether the person skipped the question. */
  skipped?: boolean | null;
}

/** How many accounts gave one answer, or skipped, or were never asked (`skipped`, `unasked`). */
export interface SourceCount {
  /** The answer's identifier, `skipped`, or `unasked`. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** The accounts. */
  count: number;
}

/** The users table, with the tally of how they found the product. */
export interface UsersPage {
  /** One row per account. */
  users: UserRow[];
  /** How many found it each way, most first; `null` from a control plane that records none. */
  sources: SourceCount[] | null;
  /** The accounts that are not paid for, summed; `null` from a control plane that does not tell them apart. */
  testers: Testers | null;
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
  /** The credits its allowance gives each week. */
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

/** A Claude model on offer, at its provider's price in US dollars per million tokens. */
export interface AgentModel {
  /** The model's id. */
  id: string;
  /** Its name. */
  label: string;
  /** What a million input tokens cost. */
  input: number;
  /** What a million output tokens cost. */
  output: number;
  /** Whether it was discovered since the catalog was written. */
  new: boolean;
}

/** What one of the roles runs on. */
export interface ModelRole {
  /** The model's id now, or `inherit` for the builder that follows the default. */
  model: string;
  /** The operator's pick, or empty where there is none on offer. */
  chosen: string;
  /** What the role runs on with no pick. */
  automatic: string;
}

/** A role a model is picked for: the default, the builder (the `balanced` tier), or an account that is not paid for. */
export type ModelRoleName = 'default' | 'balanced' | 'free';

/** The Claude models on offer, and what each role runs on. */
export interface AgentModels {
  /** The models, in the order the studio's picker shows them. */
  models: AgentModel[];
  /** The model of a turn whose person chose none. */
  default: ModelRole;
  /** The builder's model. */
  balanced: ModelRole;
  /** The model of an account that is not paid for; absent from a control plane that holds none to one. */
  free?: ModelRole;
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

/** A plan's billing intervals, monthly first. */
export const INTERVALS = ['month', 'year'] as const;

/** A plan's billing interval. */
export type BillingInterval = (typeof INTERVALS)[number];

/** Where a promotion or a perk stands against its window. */
export type OfferState = 'scheduled' | 'running' | 'ended';

/** What a perk's caps count: images, or seconds of video. */
export type PerkUnit = 'image' | 'second';

/** The 409 sentence of an offer priced under the cost floor begins with this. */
export const BELOW_COST = 'Below cost';

/** One version of a plan: its money and credits, which never change once it is in effect. */
export interface AdminPlanVersion {
  /** The version's number, from 1. */
  version: number;
  /** The monthly price, in cents: what monthly billing costs, and what the page crosses out against annual. */
  monthly_cents: number;
  /** The price of a year billed annually, in cents, or `null` where annual billing is not sold. */
  annual_cents: number | null;
  /** Whole credits a week, on either interval. */
  week_credits: number;
  /** When it takes over from the version before, for new subscribers. */
  effective_at: string;
  /** Its Stripe Price on each interval, once made. */
  stripe: { month: string | null; year: string | null };
  /** Accounts subscribed on it now. */
  subscribers: number;
}

/** A plan, its versions, and its subscribers. */
export interface AdminPlan {
  /** The plan's id, which its Stripe Product and its lookup keys carry. */
  id: string;
  /** Its display name. */
  name: string;
  /** Who it suits, in a line. */
  blurb: string;
  /** Whether it is the one offered first. */
  featured: boolean;
  /** Its place among the plans, smallest first. */
  sort: number;
  /** Whether it is offered to new subscribers. */
  on_sale: boolean;
  /** The version in effect now. */
  current_version: number;
  /** Every version, scheduled ones included. */
  versions: AdminPlanVersion[];
  /** Accounts on it now, by interval. */
  subscribers: { month: number; year: number };
}

/** A promotion: a percent off new subscriptions, or a promotional price on each plan, for a bounded window. */
export interface AdminPromotion {
  /** Its id. */
  id: string;
  /** The operator's name for it. */
  name: string;
  /** Its public name, on the banner and the cards. */
  headline: string;
  /** Its discount, in percent, or `null` where it sets prices. */
  percent_off: number | null;
  /**
   * Its promotional monthly price on each plan it covers, in cents by plan id, or `null` for a
   * percent off; exactly one of this and `percent_off` is set. A control plane that predates fixed
   * prices leaves it out, which means `null`.
   */
  prices?: Record<string, number> | null;
  /** The intervals it discounts. */
  intervals: BillingInterval[];
  /** The discounted months of monthly billing, where monthly is among its intervals; `null` otherwise. */
  months: number | null;
  /** The plans it covers, or `null` for every plan on sale. */
  plan_ids: string[] | null;
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
  /** The most checkouts it may discount, or `null` for no limit. */
  max_redemptions: number | null;
  /** When it starts. */
  starts_at: string;
  /** When it ends as set. */
  ends_at: string;
  /** When the operator ended it early, or `null`; it ends at the sooner of the two. */
  ended_at: string | null;
  /** Whether it was created below the cost floor on purpose. */
  accepted_below_cost: boolean;
  /** Where it stands now. */
  state: OfferState;
  /** Its Stripe coupons, by interval. */
  coupons: { interval: BillingInterval; id: string }[];
  /** Checkouts it discounted in the period. */
  redemptions: number;
  /** What it took off those checkouts' first invoices, in cents. */
  discount_cents: number;
}

/** A perk: a model free up to fair-use caps for some days, on chosen plans. */
export interface AdminPerk {
  /** Its id. */
  id: string;
  /** The operator's name for it. */
  name: string;
  /** Its public name. */
  headline: string;
  /** The cost study's model id. */
  model: string;
  /** The model's display name, frozen at creation. */
  model_label: string;
  /** The fal endpoints it covers, frozen at creation. */
  endpoints: string[];
  /** What its caps count. */
  unit: PerkUnit;
  /** The plans it is for. */
  plan_ids: string[];
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
  /** How many days an account's perk lasts from its first covered generation. */
  days: number;
  /** The fair-use cap a UTC day, in `unit`. */
  day_cap: number;
  /** The fair-use cap over an account's whole perk, in `unit`. */
  period_cap: number;
  /** When its claim window opens. */
  starts_at: string;
  /** When it closes as set. */
  ends_at: string;
  /** When the operator switched it off early, or `null`; claims made before still run their days. */
  ended_at: string | null;
  /** Where its claim window stands now. */
  state: OfferState;
  /** Accounts that claimed it in the period. */
  claims: number;
  /** Free generations in the period. */
  uses: number;
  /** The units they made, in `unit`. */
  units: number;
  /** What fal billed Moody for them, in US dollars. */
  cost_usd: number;
  /** The credits the accounts would have paid for them. */
  credits_waived: number;
  /** Accounts that reached a cap in the period. */
  capped_accounts: number;
}

/** A model of the cost study, which a perk and the showcase name. */
export interface AdminModel {
  /** Its id in the study. */
  id: string;
  /** Its display name. */
  name: string;
  /** What it makes. */
  category: 'image' | 'video';
  /** What its standard job counts. */
  unit: PerkUnit;
  /** What its standard job costs Moody, in US dollars. */
  standard_job_usd: number;
  /** The units its standard job makes. */
  standard_job_units: number;
  /** The fal endpoints it runs on. */
  endpoints: string[];
}

/** The showcase and the toggle the public page starts on. */
export interface OfferSettings {
  /** Cost-study model ids whose "about N" lines the plans show, in order. */
  showcase: string[];
  /** The interval the page's toggle starts on. */
  default_interval: BillingInterval;
}

/** A plan's price on one interval as the public page shows it: the part of it this page reads. */
export interface PreviewPrice {
  /** The interval. */
  interval: BillingInterval;
  /** Each invoice without promotion, in cents. */
  list_cents: number;
  /** The price shown large, per month, in cents. */
  display_per_month_cents: number;
  /** The crossed-out price per month, and which real price it is, or `null`. */
  compare_at: { cents: number; kind: 'monthly_price' | 'regular_price' } | null;
  /** The saving against `compare_at`, in whole percent. */
  saving_percent: number;
  /** Months the annual price saves; `null` on monthly. */
  months_free: number | null;
  /** The first invoice, in cents. */
  pay_now_cents: number;
  /** The promotion that applies, or `null`. */
  promotion: { id: string; headline: string; percent_off: number | null; months: number | null; ends_at: string } | null;
  /** The price once the promotion's discount ends, or `null`. */
  then: { cents: number; interval: BillingInterval; after: 'months' | 'first_year'; months: number | null } | null;
}

/** A plan as the public page offers it now: the part of it this page reads. */
export interface PreviewPlan {
  /** The plan's id. */
  id: string;
  /** Its display name. */
  name: string;
  /** The version a checkout buys. */
  version: number;
  /** Credits a week. */
  credits_per_week: number;
  /** Its price on each interval; `year` is `null` where it is not sold. */
  prices: { month: PreviewPrice; year: PreviewPrice | null };
  /** What a week's credits make with the showcase models. */
  examples: { model: string; label: string; unit: PerkUnit; about: number }[];
  /** The perks it qualifies for. */
  perks: string[];
}

/**
 * The public `GET /v1/offers` answer as it stands, anonymous: the part of it this page reads.
 *
 * The public page's own type is the studio's; the admin declares the fields it shows, and its
 * guard ignores the rest, so a field the public answer gains changes nothing here.
 */
export interface OffersPreview {
  /** The control plane's time. */
  now: string;
  /** Whether payments are switched on. */
  billing: boolean;
  /** The interval the toggle starts on. */
  default_interval: BillingInterval;
  /** The largest saving any plan shows on each interval, in whole percent. */
  max_saving_percent: Record<BillingInterval, number>;
  /** The banner, or `null` while no promotion runs. */
  banner: { promotion: string; headline: string; up_to_percent: number; ends_at: string } | null;
  /** The plans on sale, in order. */
  plans: PreviewPlan[];
  /** The perks whose window is open. */
  perks: { id: string; headline: string }[];
}

/** The pricing strategy: what is on offer, the period's report, and the public answer it makes. */
export interface AdminOffers {
  /** The period the report covers. */
  days: Period;
  /** The control plane's time. */
  now: string;
  /** Whether the pricing migration is applied; writes answer 503 until it is. */
  migrated: boolean;
  /** What one credit is worth, in US dollars. */
  credit_usd: number;
  /** What a credit costs Moody at the lowest margin, in US dollars: an offer under it needs accepting. */
  cost_floor_usd_per_credit: number;
  /** Every plan, on sale or not. */
  plans: AdminPlan[];
  /** Every promotion. */
  promotions: AdminPromotion[];
  /** Every perk. */
  perks: AdminPerk[];
  /** The showcase and the default toggle. */
  settings: OfferSettings;
  /** The cost study's models. */
  models: AdminModel[];
  /** The public answer as it stands now. */
  preview: OffersPreview;
}

/** One Stripe object a sync made or found, and how it went. */
export interface StripeSyncObject {
  /** What it is. */
  kind: 'product' | 'price' | 'coupon' | 'portal' | 'webhook';
  /** What Moody knows it by: a plan, a lookup key, or a promotion and interval. */
  key: string;
  /** Stripe's id, or `null` where it could not be made. */
  id: string | null;
  /** Whether it is in place. */
  ok: boolean;
  /** Why not, or `null`. */
  error: string | null;
}

/** A new plan and its first version, effective now. */
export interface NewPlan {
  /** Its id: a lowercase letter, then 1 to 23 lowercase letters, digits, or dashes. */
  id: string;
  /** Its display name, 1 to 40 characters. */
  name: string;
  /** Who it suits, up to 140 characters. */
  blurb: string;
  /** Whether it is the one offered first. */
  featured: boolean;
  /** Its place, 0 to 1000. */
  sort: number;
  /** The monthly price, in cents. */
  monthly_cents: number;
  /** The annual price, in cents, or `null` for none. */
  annual_cents: number | null;
  /** Whole credits a week, at least 1. */
  week_credits: number;
  /** Whether a price under the cost floor is meant. */
  accept_below_cost?: boolean;
}

/** A change to a plan's details or whether it is on sale; its money changes by a new version. */
export interface PlanEdit {
  /** Its display name. */
  name?: string;
  /** Its line. */
  blurb?: string;
  /** Whether it is offered first. */
  featured?: boolean;
  /** Its place. */
  sort?: number;
  /** Whether it is on sale. */
  on_sale?: boolean;
}

/** A new version of a plan. */
export interface NewVersion {
  /** The monthly price, in cents. */
  monthly_cents: number;
  /** The annual price, in cents, or `null` for none. */
  annual_cents: number | null;
  /** Whole credits a week, at least 1. */
  week_credits: number;
  /** When it takes over, within 90 days; absent for now. */
  effective_at?: string;
  /** Whether a price under the cost floor is meant. */
  accept_below_cost?: boolean;
}

/** An annual price for a version that has none. */
export interface AnnualPrice {
  /** The price of a year, in cents. */
  annual_cents: number;
  /** Whether a price under the cost floor is meant. */
  accept_below_cost?: boolean;
}

/**
 * A new promotion; its money fields never change once it is made.
 *
 * Its money is a percent off (`percent_off`) or a promotional price on each plan (`prices`), never
 * both: the field that is not set is left out of the body. A promotion that sets prices discounts
 * monthly billing only (`intervals` is `['month']` and `months` is set) on exactly the plans it
 * prices (`plan_ids` lists the keys of `prices`).
 */
export interface NewPromotion {
  /** The operator's name, 1 to 80 characters. */
  name: string;
  /** The public name, 1 to 40 characters. */
  headline: string;
  /** The discount, above 0 and at most 90 percent; absent where `prices` is set. */
  percent_off?: number;
  /**
   * The promotional monthly price of each plan, in whole cents by plan id: at least 100, under the
   * plan's monthly list price, and at most 90 percent off it; absent where `percent_off` is set.
   */
  prices?: Record<string, number>;
  /** The intervals it discounts. */
  intervals: BillingInterval[];
  /** Discounted months of monthly billing, 1 to 12, exactly where monthly is among the intervals. */
  months: number | null;
  /** The plans, or `null` for every plan on sale; a promotion that sets prices names its plans. */
  plan_ids: string[] | null;
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
  /** The most checkouts it may discount, or `null`. */
  max_redemptions: number | null;
  /** When it starts. */
  starts_at: string;
  /** When it ends, within 90 days of the start. */
  ends_at: string;
  /** Whether a price under the cost floor is meant. */
  accept_below_cost?: boolean;
}

/** A change to a promotion's or a perk's names or window. */
export interface WindowEdit {
  /** The operator's name. */
  name?: string;
  /** The public name. */
  headline?: string;
  /** A new start, only before it started. */
  starts_at?: string;
  /** A new end; once it started, only sooner. */
  ends_at?: string;
}

/** A new perk. */
export interface NewPerk {
  /** The operator's name, 1 to 80 characters. */
  name: string;
  /** The public name, 1 to 48 characters. */
  headline: string;
  /** The cost study's model id. */
  model: string;
  /** The plans it is for, at least one. */
  plan_ids: string[];
  /** Whether it is for new subscribers only. */
  new_subscribers_only: boolean;
  /** How many days an account's perk lasts, 1 to 90. */
  days: number;
  /** The fair-use cap a day. */
  day_cap: number;
  /** The fair-use cap over the perk. */
  period_cap: number;
  /** When its window opens. */
  starts_at: string;
  /** When it closes, within 90 days of the start. */
  ends_at: string;
}

/**
 * Sends one write of the pricing strategy through the page: a refused password closes the page,
 * and the strategy is read again whether the write went through or not.
 *
 * @param action The write, given the client.
 * @returns What the write answered.
 * @throws AdminError Where the control plane refused it or did not answer.
 */
export type OfferWrite = <T>(action: (client: AdminClient) => Promise<T>) => Promise<T>;

/**
 * Whether a refusal is the cost floor's, which the operator may accept and send again.
 *
 * @param error What a write rejected with.
 * @returns `true` for a 409 whose sentence begins {@link BELOW_COST}.
 */
export function isBelowCost(error: unknown): error is AdminError {
  return error instanceof AdminError && error.status === 409 && error.message.startsWith(BELOW_COST);
}

/** What a set of waits came to: how many had the thing, their median, and the share of all within each mark. */
export interface FirstWait {
  /** How many of the opened projects had it at all. */
  reached: number;
  /** The median of those that had it, in seconds; `null` where none did. */
  median_seconds: number | null;
  /** The share of all opened projects that had it within the first mark; `null` where none was opened. */
  within_minute: number | null;
  /** The share of all opened projects that had it within the second mark; `null` where none was opened. */
  within_three: number | null;
}

/** How long people waited for the first words and the first real thing of the projects they opened. */
export interface FirstMinutes {
  /** The period asked for; `0` is all time. */
  days: Period | 0;
  /** How many opened projects are counted. */
  projects: number;
  /** The two marks, in seconds. */
  marks: number[];
  /** The waits for the first words. */
  word: FirstWait;
  /** The waits for the first real thing. */
  thing: FirstWait;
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
   * Reads the users table, with the tally of how they found the product.
   *
   * @throws AdminError For a refusal or no answer.
   */
  users(days: Period): Promise<UsersPage>;
  /**
   * Reads the turns table, of one user's where `user` names one.
   *
   * @throws AdminError For a refusal or no answer.
   */
  turns(days: Period, user: string | null): Promise<TurnsPage>;
  /**
   * Reads how long people waited for the first words and the first real thing, over a period or all time (`0`).
   *
   * @throws AdminError For a refusal or no answer.
   */
  firstMinutes(days: Period | 0): Promise<FirstMinutes>;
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
   * Reads the Claude models on offer and what each role runs on.
   *
   * @throws AdminError For a refusal or no answer.
   */
  agentModels(): Promise<AgentModels>;
  /**
   * Picks a role's model, or with an empty id leaves it to the configuration.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  setAgentModel(role: ModelRoleName, model: string): Promise<AgentModels>;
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
  /**
   * Reads every way Moody makes video and music, and the models on offer.
   *
   * @throws AdminError For a refusal or no answer.
   */
  approaches(): Promise<ApproachList>;
  /**
   * Reads everything the agent has, with its uses over a period, and the settings in use.
   *
   * @throws AdminError For a refusal or no answer.
   */
  agent(days: Period): Promise<Workings>;
  /**
   * Puts settings in use, from the next turn on, as a new version made from version `after`.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason: 409 where another was saved since.
   */
  saveAgent(controls: Controls, note: string, after: number | null): Promise<StoredControls>;
  /**
   * Reads the saved versions, newest first.
   *
   * @throws AdminError For a refusal or no answer.
   */
  agentHistory(): Promise<PastVersion[]>;
  /**
   * Works out what code decides for a request under some settings, asking no model.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  previewAgent(tried: TriedRequest): Promise<Preview>;
  /**
   * Asks the model for its first step on a request under some settings, which costs one request and runs nothing.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  askAgent(tried: TriedRequest): Promise<FirstStep>;
  /**
   * Reads the pricing strategy: plans, promotions, perks, settings, the period's report, and the
   * public answer as it stands.
   *
   * @throws AdminError For a refusal or no answer.
   */
  offers(days: Period): Promise<AdminOffers>;
  /**
   * Makes a plan with its first version, effective now.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  createPlan(body: NewPlan): Promise<AdminPlan>;
  /**
   * Changes a plan's details, or puts it on sale or retires it.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  updatePlan(id: string, body: PlanEdit): Promise<AdminPlan>;
  /**
   * Adds a version to a plan, effective now or at a time within 90 days.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  createVersion(id: string, body: NewVersion): Promise<AdminPlan>;
  /**
   * Sets the annual price of a version that has none, once.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  setAnnual(id: string, version: number, body: AnnualPrice): Promise<AdminPlan>;
  /**
   * Deletes a version that is not in effect yet.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  deleteVersion(id: string, version: number): Promise<void>;
  /**
   * Makes a promotion.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  createPromotion(body: NewPromotion): Promise<AdminPromotion>;
  /**
   * Changes a promotion's names or window, within the window's rules.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  updatePromotion(id: string, body: WindowEdit): Promise<AdminPromotion>;
  /**
   * Ends a promotion now.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  endPromotion(id: string): Promise<AdminPromotion>;
  /**
   * Makes a perk.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  createPerk(body: NewPerk): Promise<AdminPerk>;
  /**
   * Changes a perk's names or window, within the window's rules.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  updatePerk(id: string, body: WindowEdit): Promise<AdminPerk>;
  /**
   * Switches a perk off: no new claims, while claims made run their days.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  endPerk(id: string): Promise<AdminPerk>;
  /**
   * Saves the showcase and the default toggle.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  saveOfferSettings(body: OfferSettings): Promise<OfferSettings>;
  /**
   * Makes or finds every Stripe object the offers need, and reports each.
   *
   * @throws AdminError For a refusal or no answer, with the control plane's reason.
   */
  syncStripe(): Promise<StripeSyncObject[]>;
}

/** Where a way of making comes from: Moody's own names its creator alone. */
export interface ApproachSource {
  /** Who it comes from. */
  creator: string;
  /** The tutorial's or project's title. */
  title?: string;
  /** Where it can be read or watched. */
  url?: string;
  /** The creator's channel. */
  channel?: string;
  /** The day it was published, `2026-12-16`. */
  published?: string;
  /** The language it is in. */
  language?: string;
  /** How long it runs. */
  length_seconds?: number;
  /** A license, or how Moody took it. */
  note?: string;
}

/** One way Moody makes video, film, animation, or music. */
export interface Approach {
  /** Its id. */
  id: string;
  /** Its name. */
  name: string;
  /** The group it is shown in, one of the list's `groups`. */
  group: string;
  /** What it makes, in a sentence. */
  what: string;
  /** What it suits. */
  good_for: string;
  /** What a person says to get it. */
  asks: string[];
  /** How it goes. */
  steps: string[];
  /** The skill the agent opens for it. */
  skill: string;
  /** The files of that skill that hold this way. */
  references?: string[];
  /** The agent's tools it uses. */
  tools: string[];
  /** The `cutroom` commands it runs. */
  commands: string[];
  /** The models it makes things with, by preset name or endpoint. */
  models: string[];
  /** Where it comes from. */
  source: ApproachSource;
  /** The day it was added. */
  added: string;
  /** A draft is listed here and never offered by the agent. */
  status: 'live' | 'draft';
}

/** One model the generation tools offer. */
export interface MediaModel {
  /** The name a call says. */
  name: string;
  /** The maker's name for it, or `null` where none is kept. */
  title: string | null;
  /** The endpoints it runs. */
  endpoints: string[];
  /** The shortest and longest it makes, or `null` where length is not chosen. */
  seconds: number[] | null;
  /** The resolutions it makes, empty where none is chosen. */
  resolutions: string[];
  /** Whether what it makes has sound. */
  sound: boolean;
  /** How many reference files it takes, or only whether it takes any. */
  references: number | boolean;
}

/** The kinds of model, in the order they are shown. */
export const MEDIA_KINDS = ['video', 'image', 'audio'] as const;

/** `GET /v1/admin/approaches`. */
export interface ApproachList {
  /** The groups, in the order they are shown. */
  groups: string[];
  /** Every way, drafts among them. */
  approaches: Approach[];
  /** The models on offer by what they make. */
  models: Record<(typeof MEDIA_KINDS)[number], MediaModel[]>;
}

/** A request tried on the agent: a person's words, the kind of project, and the settings to try them on. */
export interface TriedRequest {
  /** What a person would write. */
  text: string;
  /** The kind of project. */
  discipline: string;
  /** The settings, saved or not. */
  controls: Controls;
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

const isTexts = arrayOf(isString);
const isOptionalString = (value: unknown): boolean => value === undefined || isString(value);

/** Checks a value into an {@link ApproachSource}. */
const isApproachSource: Guard<ApproachSource> = (value): value is ApproachSource =>
  isRecord(value) &&
  isString(value.creator) &&
  ['title', 'url', 'channel', 'published', 'language', 'note'].every((name) => isOptionalString(value[name])) &&
  (value.length_seconds === undefined || isNumber(value.length_seconds));

/** Checks a value into an {@link Approach}. */
const isApproach: Guard<Approach> = (value): value is Approach =>
  isRecord(value) &&
  ['id', 'name', 'group', 'what', 'good_for', 'skill', 'added'].every((name) => isString(value[name])) &&
  ['asks', 'steps', 'tools', 'commands', 'models'].every((name) => isTexts(value[name])) &&
  (value.references === undefined || isTexts(value.references)) &&
  isApproachSource(value.source) &&
  (value.status === 'live' || value.status === 'draft');

/** Checks a value into a {@link MediaModel}. */
const isMediaModel: Guard<MediaModel> = (value): value is MediaModel =>
  isRecord(value) &&
  isString(value.name) &&
  nullable(isString)(value.title) &&
  isTexts(value.endpoints) &&
  nullable(arrayOf(isNumber))(value.seconds) &&
  isTexts(value.resolutions) &&
  isBoolean(value.sound) &&
  (isNumber(value.references) || isBoolean(value.references));

/** Checks a value into an {@link ApproachList}. */
export const isApproachList: Guard<ApproachList> = (value): value is ApproachList => {
  if (!isRecord(value) || !isTexts(value.groups) || !arrayOf(isApproach)(value.approaches)) {
    return false;
  }
  const { models } = value;
  return isRecord(models) && MEDIA_KINDS.every((kind) => arrayOf(isMediaModel)(models[kind]));
};

/** The text fields of a {@link UserSource}. */
const SOURCE_TEXTS = ['referrer', 'utm_source', 'utm_medium', 'utm_campaign', 'ref', 'landing', 'answer', 'detail'];

/** Checks a value into a {@link UserSource}, whose every field may be absent. */
const isUserSource: Guard<UserSource> = (value): value is UserSource =>
  isRecord(value) &&
  SOURCE_TEXTS.every((name) => value[name] === undefined || isNullableString(value[name])) &&
  (value.skipped === undefined || nullable(isBoolean)(value.skipped));

/** Checks a value into a {@link SourceCount}. */
const isSourceCount: Guard<SourceCount> = (value): value is SourceCount =>
  isRecord(value) && isString(value.id) && isString(value.name) && isNumber(value.count);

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

/** Checks a value into a {@link FirstVisit}. */
const isFirstVisit: Guard<FirstVisit> = (value): value is FirstVisit =>
  isRecord(value) && isBoolean(value.made) && isNullableNumber(value.minutes) && isString(value.ended);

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
  isNullableString(value.model) &&
  (value.source === undefined || nullable(isUserSource)(value.source)) &&
  (value.first === undefined || nullable(isFirstVisit)(value.first)) &&
  (value.free === undefined || nullable(isFreeUse)(value.free));

/** Checks a value into what a free account's row says of its video. */
const isFreeUse = (value: unknown): value is { video_made: boolean } => isRecord(value) && isBoolean(value.video_made);

/** Checks a value into {@link Testers}. */
const isTesters: Guard<Testers> = (value): value is Testers =>
  isRecord(value) && isNumber(value.accounts) && isNumber(value.videos_made) && isNumber(value.cost_usd);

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

/** Checks a value into an {@link AgentModel}. */
const isAgentModel = (value: unknown): value is AgentModel =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.label) &&
  isNumber(value.input) &&
  isNumber(value.output) &&
  isBoolean(value.new);

/** Checks a value into a {@link ModelRole}. */
const isModelRole = (value: unknown): value is ModelRole =>
  isRecord(value) && isString(value.model) && isString(value.chosen) && isString(value.automatic);

/** Checks a value into {@link AgentModels}. */
const isAgentModels: Guard<AgentModels> = (value): value is AgentModels =>
  isRecord(value) && arrayOf(isAgentModel)(value.models) && isModelRole(value.default) && isModelRole(value.balanced) &&
  (value.free === undefined || isModelRole(value.free));

/** Checks a value into a {@link CreditGrant}. */
const isCreditGrant: Guard<CreditGrant> = (value): value is CreditGrant =>
  isRecord(value) && isNumber(value.credits) && isString(value.at);

/** Checks a value into a {@link GrantMade}. */
const isGrantMade: Guard<GrantMade> = (value): value is GrantMade =>
  isRecord(value) && isNumber(value.balance) && isCreditGrant(value.grant) && arrayOf(isCreditGrant)(value.grants);

const isInterval = oneOf(INTERVALS);
const isState = oneOf<OfferState>(['scheduled', 'running', 'ended']);
const isUnit = oneOf<PerkUnit>(['image', 'second']);
const isStrings = arrayOf(isString);

/** Checks a value into an {@link AdminPlanVersion}. */
const isPlanVersion: Guard<AdminPlanVersion> = (value): value is AdminPlanVersion =>
  isRecord(value) &&
  isNumber(value.version) &&
  isNumber(value.monthly_cents) &&
  isNullableNumber(value.annual_cents) &&
  isNumber(value.week_credits) &&
  isString(value.effective_at) &&
  isRecord(value.stripe) &&
  isNullableString(value.stripe.month) &&
  isNullableString(value.stripe.year) &&
  isNumber(value.subscribers);

/** Checks a value into an {@link AdminPlan}. */
const isAdminPlan: Guard<AdminPlan> = (value): value is AdminPlan =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.blurb) &&
  isBoolean(value.featured) &&
  isNumber(value.sort) &&
  isBoolean(value.on_sale) &&
  isNumber(value.current_version) &&
  arrayOf(isPlanVersion)(value.versions) &&
  isRecord(value.subscribers) &&
  isNumber(value.subscribers.month) &&
  isNumber(value.subscribers.year);

/** Checks a value into an {@link AdminPromotion}. */
const isAdminPromotion: Guard<AdminPromotion> = (value): value is AdminPromotion =>
  isRecord(value) &&
  ['id', 'name', 'headline', 'starts_at', 'ends_at'].every((name) => isString(value[name])) &&
  isPromotionMoney(value) &&
  arrayOf(isInterval)(value.intervals) &&
  isNullableNumber(value.months) &&
  nullable(isStrings)(value.plan_ids) &&
  isBoolean(value.new_subscribers_only) &&
  isNullableNumber(value.max_redemptions) &&
  isNullableString(value.ended_at) &&
  isBoolean(value.accepted_below_cost) &&
  isState(value.state) &&
  arrayOf(
    (coupon: unknown): coupon is { interval: BillingInterval; id: string } =>
      isRecord(coupon) && isInterval(coupon.interval) && isString(coupon.id),
  )(value.coupons) &&
  isNumber(value.redemptions) &&
  isNumber(value.discount_cents);

/** Checks a value into an {@link AdminPerk}. */
const isAdminPerk: Guard<AdminPerk> = (value): value is AdminPerk =>
  isRecord(value) &&
  ['id', 'name', 'headline', 'model', 'model_label', 'starts_at', 'ends_at'].every((name) => isString(value[name])) &&
  isStrings(value.endpoints) &&
  isUnit(value.unit) &&
  isStrings(value.plan_ids) &&
  isBoolean(value.new_subscribers_only) &&
  isNullableString(value.ended_at) &&
  isState(value.state) &&
  ['days', 'day_cap', 'period_cap', 'claims', 'uses', 'units', 'cost_usd', 'credits_waived', 'capped_accounts'].every(
    (name) => isNumber(value[name]),
  );

/** Checks a value into an {@link AdminModel}. */
const isAdminModel: Guard<AdminModel> = (value): value is AdminModel =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  oneOf(['image', 'video'] as const)(value.category) &&
  isUnit(value.unit) &&
  isNumber(value.standard_job_usd) &&
  isNumber(value.standard_job_units) &&
  isStrings(value.endpoints);

/** Checks a value into {@link OfferSettings}. */
const isOfferSettings: Guard<OfferSettings> = (value): value is OfferSettings =>
  isRecord(value) && isStrings(value.showcase) && isInterval(value.default_interval);

/** Checks a value into a {@link PreviewPrice}. */
const isPreviewPrice: Guard<PreviewPrice> = (value): value is PreviewPrice => {
  if (!isRecord(value)) {
    return false;
  }
  const { compare_at: compare, promotion, then } = value;
  return (
    isInterval(value.interval) &&
    ['list_cents', 'display_per_month_cents', 'saving_percent', 'pay_now_cents'].every((name) => isNumber(value[name])) &&
    isNullableNumber(value.months_free) &&
    (compare === null ||
      (isRecord(compare) && isNumber(compare.cents) && oneOf(['monthly_price', 'regular_price'] as const)(compare.kind))) &&
    (promotion === null ||
      (isRecord(promotion) &&
        isString(promotion.id) &&
        isString(promotion.headline) &&
        isNullableNumber(promotion.percent_off) &&
        isNullableNumber(promotion.months) &&
        isString(promotion.ends_at))) &&
    (then === null ||
      (isRecord(then) &&
        isNumber(then.cents) &&
        isInterval(then.interval) &&
        oneOf(['months', 'first_year'] as const)(then.after) &&
        isNullableNumber(then.months)))
  );
};

/** Checks a value into a {@link PreviewPlan}. */
const isPreviewPlan: Guard<PreviewPlan> = (value): value is PreviewPlan =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isNumber(value.version) &&
  isNumber(value.credits_per_week) &&
  isRecord(value.prices) &&
  isPreviewPrice(value.prices.month) &&
  nullable(isPreviewPrice)(value.prices.year) &&
  arrayOf(
    (example: unknown): example is PreviewPlan['examples'][number] =>
      isRecord(example) &&
      isString(example.model) &&
      isString(example.label) &&
      isUnit(example.unit) &&
      isNumber(example.about),
  )(value.examples) &&
  isStrings(value.perks);

/** Checks a value into an {@link OffersPreview}. */
const isOffersPreview: Guard<OffersPreview> = (value): value is OffersPreview => {
  if (!isRecord(value)) {
    return false;
  }
  const { banner, max_saving_percent: saving } = value;
  return (
    isString(value.now) &&
    isBoolean(value.billing) &&
    isInterval(value.default_interval) &&
    isRecord(saving) &&
    isNumber(saving.month) &&
    isNumber(saving.year) &&
    (banner === null ||
      (isRecord(banner) &&
        isString(banner.promotion) &&
        isString(banner.headline) &&
        isNumber(banner.up_to_percent) &&
        isString(banner.ends_at))) &&
    arrayOf(isPreviewPlan)(value.plans) &&
    arrayOf(
      (perk: unknown): perk is { id: string; headline: string } =>
        isRecord(perk) && isString(perk.id) && isString(perk.headline),
    )(value.perks)
  );
};

/** Checks a value into a {@link Period}. */
const isPeriod = (value: unknown): value is Period => PERIODS.some((days) => days === value);

/** Checks a value into {@link AdminOffers}. */
const isAdminOffers: Guard<AdminOffers> = (value): value is AdminOffers =>
  isRecord(value) &&
  isPeriod(value.days) &&
  isString(value.now) &&
  isBoolean(value.migrated) &&
  isNumber(value.credit_usd) &&
  isNumber(value.cost_floor_usd_per_credit) &&
  arrayOf(isAdminPlan)(value.plans) &&
  arrayOf(isAdminPromotion)(value.promotions) &&
  arrayOf(isAdminPerk)(value.perks) &&
  isOfferSettings(value.settings) &&
  arrayOf(isAdminModel)(value.models) &&
  isOffersPreview(value.preview);

/** Checks a value into a {@link StripeSyncObject}. */
const isSyncObject: Guard<StripeSyncObject> = (value): value is StripeSyncObject =>
  isRecord(value) &&
  oneOf(['product', 'price', 'coupon', 'portal', 'webhook'] as const)(value.kind) &&
  isString(value.key) &&
  isNullableString(value.id) &&
  isBoolean(value.ok) &&
  isNullableString(value.error);

/** Checks the answer of a write that answers no body, a 204, which reads as `null`. */
const isNoBody = (value: unknown): value is null => value === null;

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

/** Checks a value into a {@link FirstWait}. */
const isFirstWait: Guard<FirstWait> = (value): value is FirstWait =>
  isRecord(value) &&
  isNumber(value.reached) &&
  ['median_seconds', 'within_minute', 'within_three'].every((name) => value[name] === null || isNumber(value[name]));

/** Checks a value into {@link FirstMinutes}. */
const isFirstMinutes: Guard<FirstMinutes> = (value): value is FirstMinutes =>
  isRecord(value) &&
  isNumber(value.days) &&
  isNumber(value.projects) &&
  arrayOf(isNumber)(value.marks) &&
  isFirstWait(value.word) &&
  isFirstWait(value.thing);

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
   * @param change.body The JSON body, or `undefined` for none.
   * @param change.missing What a 404 means for it.
   * @param readMissing For a read, what a 404 means where it is not the routes being switched off.
   * @returns The answer.
   * @throws AdminError For a refusal, no answer, or an answer of the wrong shape.
   */
  async function ask<T>(
    route: string,
    params: Record<string, string>,
    guard: Guard<T>,
    change?: { method: 'PUT' | 'POST' | 'PATCH' | 'DELETE'; body: unknown; missing: string },
    readMissing?: string,
  ): Promise<T> {
    const query = new URLSearchParams(params).toString();
    let response: Response;
    try {
      response = await fetch(`${baseUrl}/v1/admin/${route}${query === '' ? '' : `?${query}`}`, {
        method: change === undefined ? 'GET' : change.method,
        headers: {
          Accept: 'application/json',
          [PASSWORD_HEADER]: password,
          ...(change?.body === undefined ? {} : { 'Content-Type': 'application/json' }),
        },
        body: change?.body === undefined ? undefined : JSON.stringify(change.body),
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
      throw new AdminError(response.status, refusal(response.status, payload, change?.missing ?? readMissing));
    }
    if (!guard(payload)) {
      throw new AdminError(response.status, 'The control plane answered in a shape this page does not read.');
    }
    return payload;
  }

  return {
    overview: (days) => ask('overview', { days: String(days) }, isOverview),
    users: async (days) => {
      const page = await ask(
        'users',
        { days: String(days) },
        (value: unknown): value is { users: UserRow[]; sources?: SourceCount[]; testers?: Testers } =>
          isRecord(value) &&
          arrayOf(isUserRow)(value.users) &&
          (value.sources === undefined || arrayOf(isSourceCount)(value.sources)) &&
          (value.testers === undefined || isTesters(value.testers)),
      );
      return { users: page.users, sources: page.sources ?? null, testers: page.testers ?? null };
    },
    turns: (days, user) =>
      ask(
        'turns',
        { days: String(days), limit: String(TURN_ROWS), ...(user === null ? {} : { user }) },
        (value: unknown): value is TurnsPage =>
          isRecord(value) && isNumber(value.total) && arrayOf(isTurnRow)(value.turns),
      ),
    firstMinutes: (days) => ask('first-minutes', { days: String(days) }, isFirstMinutes),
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
    agentModels: () => ask('models', {}, isAgentModels),
    setAgentModel: (role, model) =>
      ask(`models/${role}`, {}, isAgentModels, {
        method: 'PUT',
        body: { model },
        missing: 'The control plane picks no model for that role.',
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
    approaches: () => ask('approaches', {}, isApproachList, undefined, NO_APPROACHES),
    agent: (days) => ask('agent', { days: String(days) }, isWorkings, undefined, NO_AGENT),
    saveAgent: (controls, note, after) => ask('agent', {}, isStoredControls, write('PUT', { controls, note, after }, NO_AGENT)),
    agentHistory: async () => (await ask('agent/history', {}, isHistory, undefined, NO_AGENT)).versions,
    previewAgent: (tried) => ask('agent/preview', {}, isPreview, write('POST', tried, NO_AGENT)),
    askAgent: (tried) => ask('agent/ask', {}, isFirstStep, write('POST', tried, NO_AGENT)),
    offers: (days) => ask('offers', { days: String(days) }, isAdminOffers, undefined, NO_OFFER_ROUTES),
    createPlan: (body) => ask('plans', {}, isAdminPlan, write('POST', body, NO_OFFER_ROUTES)),
    updatePlan: (id, body) => ask(`plans/${encodeURIComponent(id)}`, {}, isAdminPlan, write('PATCH', body, NO_PLAN)),
    createVersion: (id, body) =>
      ask(`plans/${encodeURIComponent(id)}/versions`, {}, isAdminPlan, write('POST', body, NO_PLAN)),
    setAnnual: (id, version, body) =>
      ask(
        `plans/${encodeURIComponent(id)}/versions/${String(version)}/annual`,
        {},
        isAdminPlan,
        write('PUT', body, NO_VERSION),
      ),
    deleteVersion: async (id, version) => {
      await ask(
        `plans/${encodeURIComponent(id)}/versions/${String(version)}`,
        {},
        isNoBody,
        write('DELETE', undefined, NO_VERSION),
      );
    },
    createPromotion: (body) => ask('promotions', {}, isAdminPromotion, write('POST', body, NO_OFFER_ROUTES)),
    updatePromotion: (id, body) =>
      ask(`promotions/${encodeURIComponent(id)}`, {}, isAdminPromotion, write('PATCH', body, NO_PROMOTION)),
    endPromotion: (id) =>
      ask(`promotions/${encodeURIComponent(id)}/end`, {}, isAdminPromotion, write('POST', undefined, NO_PROMOTION)),
    createPerk: (body) => ask('perks', {}, isAdminPerk, write('POST', body, NO_OFFER_ROUTES)),
    updatePerk: (id, body) => ask(`perks/${encodeURIComponent(id)}`, {}, isAdminPerk, write('PATCH', body, NO_PERK)),
    endPerk: (id) => ask(`perks/${encodeURIComponent(id)}/end`, {}, isAdminPerk, write('POST', undefined, NO_PERK)),
    saveOfferSettings: (body) =>
      ask('offers/settings', {}, isOfferSettings, write('PUT', body, NO_OFFER_ROUTES)),
    syncStripe: async () =>
      (
        await ask(
          'offers/stripe',
          {},
          (value: unknown): value is { objects: StripeSyncObject[] } =>
            isRecord(value) && arrayOf(isSyncObject)(value.objects),
          write('POST', undefined, NO_OFFER_ROUTES),
        )
      ).objects,
  };
}

/** What a 404 of the pricing strategy's routes means: a control plane deployed before them. */
const NO_OFFER_ROUTES =
  'This control plane has no pricing strategy routes yet. Deploy the control plane with the pricing change.';
/** What a 404 of the approaches' route means: a control plane deployed before it. */
const NO_APPROACHES = 'This control plane has no list of ways yet. Deploy the control plane with that change.';
/** What a 404 of the agent's routes means: a control plane deployed before them. */
const NO_AGENT = 'This control plane has no agent settings yet. Deploy the control plane with that change.';
/** What a 404 of a plan's route means. */
const NO_PLAN = 'The control plane has no such plan.';
/** What a 404 of a version's route means. */
const NO_VERSION = 'The control plane has no such version of that plan.';
/** What a 404 of a promotion's route means. */
const NO_PROMOTION = 'The control plane has no such promotion.';
/** What a 404 of a perk's route means. */
const NO_PERK = 'The control plane has no such perk.';

/**
 * Describes a write for `ask`.
 *
 * @param method Its method.
 * @param body Its JSON body, or `undefined` for none.
 * @param missing What a 404 means for it.
 * @returns The write.
 */
function write(
  method: 'PUT' | 'POST' | 'PATCH' | 'DELETE',
  body: unknown,
  missing: string,
): { method: 'PUT' | 'POST' | 'PATCH' | 'DELETE'; body: unknown; missing: string } {
  return { method, body, missing };
}
