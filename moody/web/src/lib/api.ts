/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The control plane's HTTP API: its types, the guards that check its responses, and the client.
 *
 * Every request but the health check and the reads of what a link shares ({@link readPlayedGame}, the
 * play page's one request, and {@link readSharedPage}, the public page's, each made by whoever holds
 * the link) carries the signed-in user's Supabase access token as a
 * bearer token, and all of them speak JSON but a media upload, which is multipart. A file attached to
 * a message is uploaded the same way, through `XMLHttpRequest` rather than `fetch`, since only it
 * reports how much of a body has been sent ({@link ControlPlane.attach}). A failure
 * arrives as `{ "error": string }` or `{ "detail": string }` under a 4xx or 5xx status and leaves
 * here as an {@link ApiError} carrying that status, which is what the studio words its messages
 * from (402 out of credits, 404 a route this control plane does not serve yet, 409 a limit or a
 * turn already running, 503 a feature not configured). A body is `unknown` until a guard has
 * checked it, so a response of the wrong shape is an error here and never a broken render later.
 *
 * The studio's routes and shapes are the contract in `moody/STUDIO.md`: projects, their engines
 * (sessions with a `project_id`), the agent's event log, the library and the ready-made shelf it
 * takes free pieces from ({@link ControlPlane.catalog}), GitHub, Epic, and the socials
 * each project's agent posts to, which belong to the project they were connected in. The event log is
 * read in pages after a cursor; an event whose kind or data this page does not know is skipped,
 * but still moves the cursor past it, so a newer control plane adds kinds without stalling an
 * older page.
 *
 * The agent runs on Anthropic's loop (the contract's "the agent on Anthropic's loop") or on
 * Moody's own, whichever the person chose of those the deployment allows
 * ({@link ControlPlane.agentModels}); both add to the log what a person watches it do: its
 * reasoning (`thinking`), an answer that grows while it is written (`text` with a `block`), a card
 * per subagent (`agent`), a question before something costly (`approval`, answered through
 * {@link ControlPlane.approve}), an interactive card (`ui`, whose `spec` stays `unknown` here: the
 * card that renders it narrows it), and what the turn cost (`usage`), with the loop it ran on and
 * the model that answered. An event of a subagent names it (`agent_id`), on the event or in its
 * data; both are read into {@link EventEnvelope.agent_id}.
 *
 * Money is credits. A balance is kept to a thousandth of a credit (`Me.credits` may read `499.731`),
 * which pages show whole and rounded down. An account has at most one plan (`Me.plan`), billed
 * monthly or annually, which gives a weekly allowance spent before the balance (`Me.usage`), and
 * paying for one, a change of plan, or a top-up happens on pages hosted elsewhere: a billing call
 * returns that page's address, the browser goes there, and it comes back to the studio with
 * `?billing=` in the address, where {@link ControlPlane.syncBilling} settles what was paid without
 * waiting for the payment provider to call back. A person may bring their own Anthropic key
 * (`Me.own_key`, of which only the last four characters ever come back); a turn that ran on it says
 * so in its `usage` and costs no credits. Where the control plane offers it (`Me.chatgpt`), a person
 * may also connect their ChatGPT plan: OpenAI's sign-in sends the browser back to an address on the
 * person's own computer, which they paste here ({@link ControlPlane.finishChatGPTSignIn}); the
 * plan's models then join the agent's offer (provider `chatgpt`, identifiers `chatgpt:<slug>`), and
 * a turn that ran on one says so in its `usage` the way a turn on their own key does. The account's secrets ({@link Secret}) are named values the
 * agent reads in every project; only their names come back, and a value is sent once, in a request
 * body, never in an address. The account's memory (`memory.ts`) is read and written under
 * `/v1/memory`; a control plane from before it answers those routes with 404, and one whose database
 * does not hold memory yet answers its read with `migrated: false` and every write with 503, which
 * the Memory tab reads as memory not being available. A project from either has no `memory` field,
 * so its menu offers no memory switch. Each change the agent makes to the memory, or proposes
 * making, is a `memory` event in the log.
 *
 * {@link ControlPlane} is the interface the studio is written against; {@link createControlPlane}
 * is its HTTP implementation and the studio's demo (`studio/demo.ts`) its in-memory one.
 * @module
 */
import type { Arrival } from './arrival';
import { cleanedRecord } from './citations';
import { readSketch, type Sketch } from './sketch';
import {
  isAdsDecisionPage,
  isAdsOverview,
  isAdsPlan,
  type AdsDecisionPage,
  type AdsOverview,
  type AdsPlan,
  type AdsPlanFields,
} from './adsDepartment';
import { arrayOf, isBoolean, isNumber, isRecord, isString, nullable, type Guard } from './narrow';
import {
  isMemory,
  isMemoryExport,
  isMemorySettings,
  isSkill,
  toAccountMemory,
  toMemoryChange,
  toMemoryEvent,
  unwrapped,
  type AccountMemory,
  type Memory,
  type MemoryChange,
  type MemoryChanges,
  type MemoryEventData,
  type MemoryExport,
  type MemoryKind,
  type MemorySource,
  type MemorySettings,
  type Skill,
  type SkillFields,
} from './memory';
import { isBillingInterval, isOffers, type BillingInterval, type Offers, type PlanOrder } from './offers';

/** The states a session passes through, in order; `ended` and `failed` are final. */
const SESSION_STATUSES = ['queued', 'starting', 'running', 'ended', 'failed'] as const;

/** One state of a session. */
export type SessionStatus = (typeof SESSION_STATUSES)[number];

/**
 * One picture of an engine that streams more than its desktop: an Unreal engine's `Desktop` and
 * `Unreal` (the editor's own stream).
 *
 * The control plane mints each link for the listing that reports it, so it is fresh when the page
 * loads it; a later load asks for another ({@link ControlPlane.sessionLink} with the stream's name).
 */
export interface EngineStream {
  /** What the stream shows, as the Screen panel names it: `Desktop` or `Unreal`. */
  name: string;
  /** A link that opens it, minted for the listing. */
  url: string;
}

/** The name of the picture a session's own link opens, which every engine has. */
export const DESKTOP_STREAM = 'Desktop';

/** The name of an Unreal engine's editor stream, on a machine whose {@link Session.picture} is `stream`. */
export const UNREAL_STREAM = 'Unreal';

/**
 * The name of the view the page draws for an Unreal engine whose {@link Session.picture} is
 * `board`: the game's pictures and its play link, in place of an editor stream it does not have.
 * The agent puts it on screen by this name (a `screen` event) as it puts a stream.
 */
export const GAME_STREAM = 'Game';

/**
 * What an Unreal engine shows the person: `stream` for one on a machine with a GPU, which streams
 * the Unreal Editor, and `board` for one on a machine without, which builds the game with no
 * editor picture and has the page draw its pictures instead.
 */
const ENGINE_PICTURES = ['stream', 'board'] as const;

/** One way an Unreal engine shows the person its work. */
export type EnginePicture = (typeof ENGINE_PICTURES)[number];

/** How an engine of this version opens an Unreal project, by the version it was saved with. */
const UNREAL_VERSIONS = ['same', 'older', 'newer', 'source', 'unknown'] as const;

/** An Unreal project found in a running Unreal engine's workspace, such as a game cloned there. */
export interface UnrealProject {
  /** The `.uproject` file's path in the machine. */
  path: string;
  /** The project's name. */
  name: string;
  /** The engine version it was saved with (`EngineAssociation`), or empty for none named. */
  engine_association: string;
  /** Its version against the engine's: the same, older, newer, a source build's, or not named. */
  version: (typeof UNREAL_VERSIONS)[number];
  /** How the engine opens it, in a sentence. */
  opens: string;
  /** Its C++ modules; none for a project of Blueprints only. */
  cpp_modules: string[];
  /** The plugins it switches on. */
  plugins: string[];
  /** The ones of them that may not come along: binaries only in the repository, or from the marketplace and not in it. */
  plugins_to_check: string[];
  /** Whether its repository keeps files in Git LFS, the machine's word for that, or `null` when unknown. */
  lfs: boolean | string | null;
  /** Its size on disk, or `null` when unknown. */
  size_bytes: number | null;
}

/** Where a clone an engine makes as it starts is: still running, finished, or failed. */
const CLONE_STATES = ['cloning', 'done', 'failed'] as const;

/**
 * The clone of the project's repository a running Unreal engine made as it started, as its machine
 * reports it.
 */
export interface EngineClone {
  /** Whether it is still running, finished, or failed. */
  state: (typeof CLONE_STATES)[number];
  /** The folder it clones into, in the machine: the project's folder and the repository's name. */
  path: string;
  /** The machine's word on it: how far it has come, or why it failed. */
  detail: string;
}

/** A workstation session, as the control plane reports it; a project's engine is one. */
export interface Session {
  /** The session's identifier. */
  id: string;
  /** The catalog app it runs. */
  app: string;
  /** The catalog tier it runs on. */
  tier: string;
  /** The catalog region it was asked for. */
  region: string;
  /** Where the session is in its life. */
  status: SessionStatus;
  /** When it was requested, as an ISO 8601 timestamp. */
  created_at: string;
  /** When its workstation came up, or `null` before that. */
  started_at: string | null;
  /** When it stopped, or `null` while it has not. */
  ended_at: string | null;
  /** Why it stopped, or `null` while it has not or when no reason was recorded. */
  end_reason: string | null;
  /** Credits it has cost so far. */
  credits_used: number;
  /** Its place in line while queued, or `null` otherwise. */
  queue_position: number | null;
  /** The project it is an engine of, absent or `null` for a session started outside one. */
  project_id?: string | null;
  /**
   * The pictures a running engine streams, its desktop among them, absent for an engine that
   * streams its desktop alone and in the event log, which never carries links.
   */
  streams?: EngineStream[];
  /**
   * The clone of the project's repository a running Unreal engine made as it started, absent where
   * it made none or its machine does not say, and in the event log.
   */
  clone?: EngineClone;
  /**
   * When a running engine reaches the longest a machine runs at a stretch, and restarts with its
   * work kept, as an ISO 8601 timestamp; absent or `null` for one that is not running.
   */
  limit_at?: string | null;
  /**
   * What an Unreal engine shows the person, from its tier: the editor's stream, or the board the
   * page draws ({@link EnginePicture}). Absent for every other app, and from a control plane that
   * runs Unreal on GPU machines alone, whose engines stream.
   */
  picture?: EnginePicture;
}

/**
 * When a running engine stops or restarts on its own, as its machine says
 * ({@link ControlPlane.engineClock}): what the Screen warns of. Reading it is not use of the
 * machine, so it never keeps one running.
 */
export interface EngineClock {
  /**
   * When it stops for want of use if nothing uses it before then, or `null` where that is
   * unknown or it never does.
   */
  idle_stop_at: string | null;
  /** When it restarts at the longest a machine runs at a stretch, or `null` where that is unknown. */
  limit_at: string | null;
}

/** An API key an agent authenticates with; the secret itself is only ever returned at creation. */
export interface ApiKey {
  /** The key's identifier. */
  id: string;
  /** The name its owner gave it. */
  name: string;
  /** The leading characters of the secret, enough to tell keys apart. */
  prefix: string;
  /** When it was created, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it last authenticated a request, or `null` if it never has. */
  last_used_at: string | null;
}

/** The states a plan is reported in: paid up, on trial, or with its last payment refused. */
const PLAN_STATUSES_OF_ACCOUNT = ['active', 'trialing', 'past_due'] as const;

/** Where an account's plan stands. */
type AccountPlanStatus = (typeof PLAN_STATUSES_OF_ACCOUNT)[number];

/** The plan an account is on. */
export interface AccountPlan {
  /** The plan, by the catalog's identifier. */
  id: string;
  /** Paid up (`active`), on trial (`trialing`), or with its last payment refused (`past_due`). */
  status: AccountPlanStatus;
  /** When it renews, or ends where {@link AccountPlan.ends} says it will, as an ISO 8601 timestamp; `null` where unknown. */
  renews_at: string | null;
  /** Whether it ends at `renews_at` instead of renewing. */
  ends: boolean;
  /** Whether it is billed monthly or annually; absent from a control plane before annual plans, which bills monthly. */
  interval?: BillingInterval;
  /** The offer version the subscription's price belongs to; absent from a control plane before versions. */
  version?: number;
  /** Credits its allowance gives each week, those of its version; absent from a control plane before weekly allowances. */
  credits_per_week?: number;
  /** A change the payment provider has scheduled for the period's end, or `null` for none. */
  change?: PlanChange | null;
}

/** A change of plan scheduled for the end of the period. */
export interface PlanChange {
  /** The plan it changes to. */
  plan: string;
  /** The interval it changes to. */
  interval: BillingInterval;
  /** When it takes effect, as an ISO 8601 timestamp. */
  at: string;
}

/** A perk the account has claimed, or may claim on its plan, with its use against the fair-use caps. */
export interface AccountPerk {
  /** The perk's id. */
  id: string;
  /** Its public name, such as "Nano Banana 3 Unlimited". */
  headline: string;
  /** The model's display name. */
  model_label: string;
  /** The unit of the caps. */
  unit: 'image' | 'second';
  /** Whether the account's claim has started (its first covered generation). */
  claimed: boolean;
  /** When the claim ends, or when the window to claim it closes for an unclaimed one. */
  ends_at: string;
  /** Units used today (UTC). */
  used_today: number;
  /** The fair-use cap a UTC day. */
  day_cap: number;
  /** Units used over the claim. */
  used_period: number;
  /** The fair-use cap over the whole claim. */
  period_cap: number;
}

/** The person's own Anthropic key, as the control plane admits to it: only its ending. */
export interface OwnKey {
  /** The key's last four characters. */
  hint: string;
}

/** The person's ChatGPT plan, as the control plane admits to it. */
export interface ChatGPTPlan {
  /** Whether this account may connect a plan here at all. */
  offered: boolean;
  /** Whether a plan is connected. */
  connected: boolean;
  /** The ChatGPT account connected, by its email address, where known. */
  email: string | null;
}

/** The provider of the models a connected ChatGPT plan adds to the agent's offer. */
export const CHATGPT_PROVIDER = 'chatgpt';

/** What the identifier of every model of a connected ChatGPT plan starts with. */
export const CHATGPT_MODEL_PREFIX = `${CHATGPT_PROVIDER}:`;

/**
 * Epic's license for Unreal Engine, as the account stands with it: the version the control plane
 * asks agreement to, where Epic publishes it, and whether this account agreed to that version.
 */
export interface UnrealLicense {
  /** The version of Epic's license, which an agreement names. */
  version: string;
  /** Epic's page with the license. */
  url: string;
  /** Whether the account agreed to this version. */
  accepted: boolean;
}

/** What the free sign-up credits open to an account that is not paid for. */
export interface FreeAccount {
  /** The free videos still to make. */
  clips_left: number;
  /** The whole minutes of each app's machine still open, by app. */
  engine_minutes: Record<string, number>;
  /** Whether its address is at a throwaway mail domain, so it was granted no credits. */
  throwaway_mail: boolean;
}

/** The signed-in account. */
export interface Me {
  /** The account's identifier. */
  id: string;
  /** The account's email address. */
  email: string;
  /** The credit balance, to a thousandth of a credit; shown whole, rounded down. */
  credits: number;
  /**
   * What is open to an account that is not paid for, or `null` for one that is; absent from a
   * control plane that holds none to anything.
   */
  free?: FreeAccount | null;
  /** The plan, or `null` without one; absent from a control plane without plans. */
  plan?: AccountPlan | null;
  /** The perks the account has claimed or its plan qualifies for; absent from a control plane without perks. */
  perks?: AccountPerk[];
  /**
   * Whether ads are for this account, which a deployment may keep to its own team; absent from a
   * control plane that does not say, which reads as not.
   */
  ads_open?: boolean;
  /**
   * Whether cloud engines and video are open to the account: it has a plan, or credits bought or
   * granted; absent from a control plane that does not say.
   */
  engines_open?: boolean;
  /** The person's own Anthropic key, or `null` without one; absent from a control plane that takes none. */
  own_key?: OwnKey | null;
  /** The person's ChatGPT plan; absent from a control plane that offers none. */
  chatgpt?: ChatGPTPlan;
  /** How many machines an operator capped the account at; `null` for none, where its credits alone bound them. */
  max_sessions: number | null;
  /** What a turn of the account's may spend and take; absent from a control plane without such limits. */
  limits?: Limits;
  /** The name the person gave themselves, empty where they gave none; absent from a control plane without names. */
  name?: string | null;
  /**
   * Every setting of the catalog with the value that applies, the person's own or its default;
   * absent from a control plane without settings.
   */
  settings?: Record<string, SettingValue>;
  /**
   * Epic's license for Unreal Engine and whether the person agreed to it; absent from a control
   * plane that asks for no agreement, where nothing is asked.
   */
  unreal_license?: UnrealLicense;
  /** How much of the week's allowance is used and what credits are left beside it; absent from a control plane without weekly allowances. */
  usage?: AccountUsage;
  /**
   * Whether the person has been asked how they found the product; absent from a control plane that
   * keeps no answer, which reads as asked, so nothing is asked that could not be kept.
   */
  source?: AccountSource;
  /**
   * What the person might love to make next, at most three; empty where memory is off, and absent
   * from a control plane that offers none.
   */
  ideas?: Idea[];
}

/** One idea for a new session, drawn from the person's own. */
export interface Idea {
  /** The idea, in a few words. */
  label: string;
  /** The message that would begin it, which fills the message box. */
  ask: string;
  /** The identifiers of the sessions it grows out of. */
  from: string[];
}

/** Where the account stands with the question of how the person found the product. */
export interface AccountSource {
  /** Whether it has an answer or a skip, so is not asked again. */
  asked: boolean;
}

/**
 * What the studio reports of how a person found the product (`POST /v1/me/source`). Every field is
 * optional; the control plane keeps the first arrival and the first answer or skip, and ignores
 * later ones.
 */
export interface SourceReport {
  /** How the browser first arrived (`lib/arrival.ts`). */
  arrival?: Arrival;
  /** The answer picked, by the catalog's `signup_sources` identifier. */
  answer?: string;
  /** What the person wrote with the answer that asks where. */
  detail?: string;
  /** Whether the person chose not to answer. */
  skipped?: true;
}

/** The plan an account's weekly allowance comes from, by the name it is shown under. */
export interface UsagePlan {
  /** The plan, by the catalog's identifier. */
  id: string;
  /** The plan's name as shown. */
  name: string;
}

/** The week's allowance: what is used of it, and the week it is for. */
export interface UsageWeek {
  /** The credits used this week. */
  used: number;
  /** The credits the week allows. */
  limit: number;
  /** How much of the allowance is used, a whole number from 0 to 100. */
  percent: number;
  /** When the week started, as an ISO 8601 timestamp. */
  starts_at: string;
  /** When the allowance resets, as an ISO 8601 timestamp. */
  resets_at: string;
}

/**
 * How an account stands with its plan's weekly allowance, and the extra credits it spends once
 * that allowance is gone.
 */
export interface AccountUsage {
  /** The plan, or `null` without one that is paid up. */
  plan: UsagePlan | null;
  /** This week's allowance, or `null` without a plan that is paid up. */
  week: UsageWeek | null;
  /** The credits beyond the allowance, which equal {@link Me.credits}. */
  extra: { credits: number };
}

/** What a setting of the catalog holds: on or off for a toggle, one of its options' values for a choice. */
export type SettingValue = boolean | string;

/** The limits a turn has, by what reaching one is called: its spend on the model, and its steps. */
const TURN_LIMITS = ['budget', 'steps'] as const;

/** One limit of a turn. */
export type TurnLimit = (typeof TURN_LIMITS)[number];

/** The two limits of a turn, as numbers. */
export interface TurnLimits {
  /** What one turn may spend on the model, in US dollars. */
  turn_budget_usd: number;
  /** How many steps one turn may take. */
  turn_limit: number;
}

/**
 * What a turn of the person's may spend on the model and how many steps it may take: the numbers
 * that apply, what the person set themselves, the deployment's defaults, and its ceilings.
 */
export interface Limits extends TurnLimits {
  /** What the person set themselves; `null` for a limit left on the deployment's default. */
  own: { [Limit in keyof TurnLimits]: number | null };
  /** The deployment's defaults, which apply where the person set nothing. */
  default: TurnLimits;
  /** The deployment's ceilings, which no account sets a limit above. */
  max: TurnLimits;
}

/** The limits to change; one left out stays as it is, and `null` puts one back on the default. */
export type LimitChanges = { [Limit in keyof TurnLimits]?: number | null };

/**
 * What of the account to change. Anything left out stays as it is; a change refused in any part
 * changes nothing.
 */
export interface AccountChanges extends LimitChanges {
  /** The person's name, at most eighty characters; `null` clears it. */
  name?: string | null;
  /** The catalog's settings to change, by id; `null` puts one back on its default. */
  settings?: Record<string, SettingValue | null>;
}

/**
 * What the control plane says about itself, to anyone who asks.
 *
 * Each integration is `true` or `false` as the control plane reports it, or `null` from one that
 * does not report it (a control plane from before the studio), which the studio treats as unknown
 * rather than as off.
 */
export interface Health {
  /** Whether the control plane is up. */
  ok: boolean;
  /** Whether the agent can run: a model key is configured. */
  agent: boolean | null;
  /** Whether GitHub can be connected: a GitHub App is configured. */
  github: boolean | null;
  /** Whether Epic can be connected: the OAuth App that pulls the person's own Unreal Editor is configured. */
  epic: boolean | null;
  /** Whether images and videos can be generated: a generation key is configured. */
  generation: boolean | null;
  /** Whether it can sell credits. */
  billing: boolean | null;
  /** Whether it runs scheduled tasks; `null` from a control plane that does not say, which shows none. */
  schedule: boolean | null;
  /**
   * What each machine costs an hour, in whole credits by tier identifier, at the margin that
   * applies now; `null` from a control plane that does not report it.
   */
  rates: Record<string, number> | null;
  /**
   * The identifiers of the tiers that can be started right now, or `null` from a control plane
   * that does not report them, which means every tier can.
   */
  tiers: string[] | null;
  /** The largest file the library takes, in bytes, or `null` from a control plane that does not say. */
  media_limit_bytes: number | null;
  /**
   * The ways each social network can be connected here, by the catalog's network identifier, such as
   * `{ discord: ['webhook', 'oauth'], instagram: ['upload-post'] }`; a network with no ways, or
   * none named, is not offered here. It is empty where the control plane cannot keep a social's
   * credential, and from one that does not report it, which has no socials either.
   */
  socials: Readonly<Record<string, readonly SocialWay[]>>;
  /**
   * The ways each ad platform can be connected here, by the catalog's platform identifier, such as
   * `{ meta: ['pipeboard'], google: ['pipeboard'] }`; a platform with no ways, or none named, is not
   * offered here. It is empty where the control plane has no ads service configured, and from one
   * that does not report it, which has no ad accounts either. They are the deployment's ways;
   * {@link Me.ads_open} says whether they are for the account.
   */
  ads: Readonly<Record<string, readonly AdWay[]>>;
  /** Whether a signed-out visitor's first prompt gets a reply before they sign in, or `null` where it is not reported. */
  guest: GuestOffer | null;
  /**
   * What Moody's own connector does here, in groups, or empty where it is not listed and from a
   * control plane that does not report it.
   */
  moody: MoodyGroup[];
}

/**
 * One group of what Moody's own connector does, as the control plane reports it
 * (`service.moody_capabilities`): a kind of data it reads, or a kind of thing its models make.
 */
export interface MoodyGroup {
  /** The group's identifier, such as `socials` or `video`. */
  id: string;
  /** Its name, such as "Socials". */
  name: string;
  /** What it does, in a line. */
  detail: string;
  /** Its top models by their makers' names, best first, or empty for a group of data. */
  models: string[];
}

/** What the control plane offers a signed-out visitor who writes a first prompt (`lib/guest.ts`). */
export interface GuestOffer {
  /** Whether it writes them a first reply at all. */
  open: boolean;
  /** The Cloudflare Turnstile site key the visitor is checked with, or the empty string for none. */
  turnstile_site_key: string;
  /** The longest prompt it replies to, in characters after trimming. */
  prompt_characters: number;
}

/**
 * What a checkout sells: a plan's offer as the page showed it ({@link PlanOrder}: the plan, the
 * interval, the version, and the promotion), or a top-up for an account that has one.
 */
export type CheckoutOrder = PlanOrder | { pack: string };

/** What a change of plan answers. */
export interface PlanChangeAnswer {
  /** The page to send the browser to. */
  url: string;
  /** Whether a change was already scheduled, in which case `url` is the page that manages the plan, where it can be seen and canceled. */
  scheduled: boolean;
}

/** What a session is launched with: identifiers from the catalog. */
export interface LaunchRequest {
  /** The app to run. */
  app: string;
  /** The tier to run it on. */
  tier: string;
  /** The region to run it in. */
  region: string;
}

/** A key just created, with the one copy of its secret. */
export interface CreatedKey {
  /** The key's record. */
  key: ApiKey;
  /** The secret, which the control plane does not return again. */
  secret: string;
}

/**
 * A secret of the account, which the agent finds by its name in every project; its value is kept
 * sealed and never returned.
 */
export interface Secret {
  /** The name the agent reads it by, such as `OPENWEATHER_API_KEY`. */
  name: string;
  /** When its value was last set, as an ISO 8601 timestamp. */
  updated_at: string;
}

/**
 * What a secret's name may be: an uppercase letter, then up to 63 uppercase letters, digits, and
 * underscores. The control plane refuses any other with 422.
 */
export const SECRET_NAME = /^[A-Z][A-Z0-9_]{0,63}$/;

/** {@link SECRET_NAME} in words, as a form says it before the control plane is asked. */
export const SECRET_NAME_RULE =
  'A name starts with a letter and has only letters, digits, and underscores, up to 64 in all.';

/** The most bytes a secret's value may take, in UTF-8; it takes at least one. */
export const SECRET_VALUE_BYTES = 8192;

/** The most secrets an account may keep; the control plane refuses one more with 409. */
export const SECRETS_PER_ACCOUNT = 50;

/** The states of a step of the agent's plan. */
const PLAN_STATUSES = ['pending', 'active', 'done', 'blocked'] as const;

/** One state of a plan step. */
export type PlanStatus = (typeof PLAN_STATUSES)[number];

/** A step of the agent's plan for a project. */
export interface PlanItem {
  /** The step's identifier. */
  id: string;
  /** What the step is, in a few words. */
  title: string;
  /** Where the step stands. */
  status: PlanStatus;
}

/** A creative project: the conversation, engines, plan, and library the studio shows. */
export interface Project {
  /** The project's identifier. */
  id: string;
  /** The name its owner gave it, or the one inferred from its first message, `catalog.untitled` until then. */
  name: string;
  /**
   * The catalog discipline it belongs to, or the empty string for a project made from a first
   * message whose discipline is not known yet.
   */
  discipline: string;
  /**
   * The kind of work within the discipline, such as `Film & TV`, or the empty string for a project
   * that has not been given one yet: one that opened on the card that asks.
   */
  format: string;
  /** Whether it is pinned to the top of the sidebar. */
  pinned: boolean;
  /** When it was created, as an ISO 8601 timestamp. */
  created_at: string;
  /** When anything of it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
  /** Its main repository, the first of {@link Project.github_repos}, or `null`. */
  github_repo: string | null;
  /**
   * The GitHub repositories it is linked to, each `owner/name`, in order, at most {@link MAX_REPOS}.
   * The first is the main one: a machine clones it, and the agent's GitHub tools act on it unless
   * told otherwise.
   */
  github_repos: string[];
  /**
   * The branch of it an Unreal engine clones, or `null` (or absent, from an older control plane)
   * for the repository's default branch.
   */
  github_branch?: string | null;
  /**
   * The branch its agent works on in the linked repository, `moody/<adjective>-<name>-<id>`, named from
   * the project's id (absent from an older control plane).
   */
  agent_branch?: string;
  /** The library's sections, in the order they are shown; the project's own, never a fixed list. */
  library_sections: string[];
  /** The agent's plan. */
  plan: PlanItem[];
  /**
   * The identifier of the style it was started in from the style library (`styles/catalog.ts`),
   * such as `cf-503`; absent or empty for none, or from a control plane that does not return it.
   */
  style?: string;
  /**
   * What the person no longer wants to be asked about, by tool name: `always` for a tool the agent
   * may run in this project without an approval. Absent from a control plane that asks for none.
   */
  permissions?: Record<string, string>;
  /**
   * What the session asks of its person: `input` while the agent waits for them (a question, a card
   * that waits, an approval), `done` once a turn ended with something they have not seen, `null`
   * when nothing (or absent, from an older control plane). Looking at the session clears it
   * ({@link ControlPlane.markSeen}).
   */
  attention?: Attention | null;
  /**
   * The newest hand-over of the project's Unreal engine between a machine without the editor's
   * picture and one with it ({@link UnrealHandover}), or `null` (or absent, from an older control
   * plane) for none.
   */
  unreal_handover?: UnrealHandover | null;
  /**
   * The brand kit the agent read from the person's website ({@link BrandKit}), or `null` (or absent,
   * from an older control plane) for none.
   */
  brand?: BrandKit | null;
  /**
   * Whether the agent uses the account's memory in this project (on unless the person turned it
   * off); absent from a control plane without memory.
   */
  memory?: boolean;
}

/** One color of a {@link BrandKit}'s palette. */
export interface BrandColor {
  /** The color, as `#rrggbb` or `#rrggbbaa`. */
  hex: string;
  /** The provider's name for it, or the empty string. */
  name: string;
  /** What the site uses it for, where its style guide says: `accent`, `background`, or `text`. */
  role?: string;
  /** Where it was seen: `logo` or `site`. */
  source?: string;
}

/** A font of a {@link BrandKit}: its family, and its weight where given. */
export interface BrandFont {
  /** The family's name, such as `Inter`. */
  family: string;
  /** Its weight, such as `700`. */
  weight?: number;
}

/** One file of a {@link BrandKit}, kept in its library entry. */
export interface BrandFile {
  /** Its name in the kit's library entry, such as `logo-light.svg`. */
  file: string;
  /** Where `engine_import` puts it in the project's folder, such as `library/brand/01-logo-light.svg`. */
  imported_as?: string;
  /** `logo` or `icon`; absent for a backdrop. */
  kind?: string;
  /** `light` or `dark`, or the empty string where the provider did not say. */
  mode?: string;
  /** Its width in pixels, or `null` where not known. */
  width: number | null;
  /** Its height in pixels, or `null` where not known. */
  height: number | null;
}

/**
 * A brand's public identity read from its website (`projects.brand`, `brand_kit`): its name,
 * palette, fonts, and the logos and backdrops kept in the library entry `tag`.
 */
export interface BrandKit {
  /** The website's bare hostname, such as `acme.com`. */
  domain: string;
  /** The brand's name. */
  title: string;
  /** The library entry holding its files, or `null` where none were kept. */
  tag: string | null;
  /** Its palette. */
  colors: BrandColor[];
  /** The fonts of its headings and body, where its site says. */
  fonts: { headings?: BrandFont; body?: BrandFont };
  /** `light` or `dark`, or the empty string where not known. */
  mode: string;
  /** Its logos and icons. */
  logos: BrandFile[];
  /** Its backdrops. */
  backdrops: BrandFile[];
  /** When it was read, as an ISO 8601 timestamp. */
  fetched_at: string;
}

/**
 * Where a hand-over of an Unreal project between machines stands, in the order it passes through:
 * the work saved on the machine it leaves, that machine stopped, the other started, and the project
 * opened there; `done` and `failed` are final.
 */
export const HANDOVER_STATES = ['saving', 'stopping', 'starting', 'opening', 'done', 'failed'] as const;

/** One state of a hand-over. */
export type HandoverState = (typeof HANDOVER_STATES)[number];

/**
 * A hand-over of a project's Unreal engine to another machine (`projects.unreal_handover`): to one
 * with a GPU that streams the Unreal Editor (Open Unreal Editor), or back to the default machine,
 * which builds without its picture (Close Unreal Editor). The project's one Unreal engine is
 * stopped before the next starts, so one machine at a time writes its files.
 */
export interface UnrealHandover {
  /** Where it stands. */
  state: HandoverState;
  /** What the engine it starts shows: the editor's stream, or the board. */
  to: EnginePicture;
  /** The engine it leaves. */
  from_engine_id: string;
  /** The engine it started, or `null` before it has. */
  engine_id: string | null;
  /** The tier it starts on. */
  tier: string;
  /** When it started, as an ISO 8601 timestamp; it names the hand-over. */
  started: string;
  /** When it ended, done or failed, as an ISO 8601 timestamp, or `null` while it runs. */
  ended: string | null;
  /** Why it failed, in a sentence a person can act on, or `null`. */
  error: string | null;
}

/** What the control plane answers a request to open or close the Unreal Editor with. */
export interface UnrealEditorAnswer {
  /** The hand-over it started, or `null` where no Unreal engine was open and one simply started. */
  handover: UnrealHandover | null;
  /** The engine that started directly, or `null` where a hand-over starts it later. */
  engine: Session | null;
}

/** What a session asks of its person: an answer, or a look at what a turn finished. */
export type Attention = (typeof ATTENTIONS)[number];

/** Every {@link Attention}. */
const ATTENTIONS = ['input', 'done'] as const;

/** The answer kept for a tool the person always allows. */
export const ALWAYS = 'always';

/**
 * What a project is created with. Every field may be left out: a project made without a name is
 * called `catalog.untitled` until its first message names it, and one made without a discipline
 * has none (the empty string) until that message is read for it too.
 */
export interface NewProject {
  /** Its name. */
  name?: string;
  /** The catalog discipline. */
  discipline?: string;
  /**
   * The kind of work within the discipline. Left out, in a discipline that asks its kind, the
   * project opens on the card that asks.
   */
  format?: string;
  /** The repository it starts linked to, as `owner/name`: a project imported from GitHub. */
  github_repo?: string;
  /**
   * The identifier of the style it starts in, chosen in the style library (`styles/catalog.ts`),
   * such as `cf-503`: the agent's first turn reads it and makes the video in that style.
   */
  style?: string;
  /**
   * The first reply a visitor was written before signing in (`lib/guest.ts`), which the project
   * starts with: their prompt and that reply become its first two messages, and its kind is the
   * one they were sent with where none is given here.
   */
  guest?: GuestReplyKey;
}

/** What reads or claims the first reply a signed-out visitor was written: its identifier and its secret. */
export interface GuestReplyKey {
  /** The reply's identifier. */
  id: string;
  /** The secret only the visitor's browser holds. */
  secret: string;
}

/** The fields of a project that can be changed; each is left as it is when absent. */
export interface ProjectChanges {
  /** A new name. */
  name?: string;
  /** Pins or unpins it. */
  pinned?: boolean;
  /** The library's sections, in their new order. */
  library_sections?: string[];
  /** Every tool the person always allows; one left out is asked about again. */
  permissions?: Record<string, typeof ALWAYS>;
  /** Whether the agent uses the account's memory in the project. */
  memory?: boolean;
}

/** The kinds of media a library asset or a tool's result carries. */
export const MEDIA_KINDS = ['image', 'video', 'audio', 'file'] as const;

/** One kind of media. */
export type MediaKind = (typeof MEDIA_KINDS)[number];

/** A media file: a library asset's reference, or what a tool produced. */
export interface Media {
  /** What kind of file it is, which decides how it is shown. */
  kind: MediaKind;
  /**
   * Where it is served from; a signed address that expires, which a link the person follows has
   * signed again ({@link ControlPlane.freshLink}).
   */
  url: string;
  /** Its file name, where one was given. */
  name?: string;
  /** Its size in bytes, where the library recorded it. */
  size?: number;
  /**
   * A small picture of it, a signed address that expires: a picture scaled down, a frame from the
   * start of a video, or a document's first page. Absent where the control plane made none.
   */
  thumb_url?: string;
  /**
   * The record of the model call that made it, which {@link ControlPlane.madeWith} reads: what was
   * sent to the model, for the settings view beside its download. Absent, or `null`, for a file no
   * recorded call made.
   */
  made_with?: string | null;
}

/**
 * Whether an address is a full `http` or `https` one, as the control plane signs, rather than one
 * the page itself serves or holds (a relative, `blob:`, or `data:` address).
 *
 * @param url The address.
 * @returns Whether it starts with `http://` or `https://`.
 */
export function isFullAddress(url: string): boolean {
  return /^https?:\/\//i.test(url);
}

/**
 * A file's address without its signature: the part that names the same file from one reading of
 * the log to the next.
 *
 * The control plane signs every file of an event as the log is read, so two readings give one file
 * two addresses that differ in their query alone; what comes before the query is the file's path in
 * storage, which the control plane reads back from a link the same way (`signed_path` in
 * `moody/control/service.py`). An address with no query (one the page serves itself) is its own.
 *
 * @param url The address.
 * @returns The address up to its query or fragment.
 */
export function fileAddress(url: string): string {
  return url.split(/[?#]/, 1)[0] ?? url;
}

/**
 * The address that hands a media file to the person as a file to keep.
 *
 * A link's own `download` attribute saves only a file of the page's origin, which a signed
 * address is not. The storage that signs the address serves the file as an attachment where the
 * address carries `download`, under the name given there or under the file's own. An address
 * that is not a full one (a file the page itself serves or holds) is returned as it is, and the
 * link's attribute does the rest.
 *
 * @param media The file.
 * @returns Its address, asking to be saved under `media.name` where it has one.
 */
export function downloadAddress(media: Media): string {
  if (!isFullAddress(media.url)) {
    return media.url;
  }
  return `${media.url}${media.url.includes('?') ? '&' : '?'}download=${encodeURIComponent(media.name ?? '')}`;
}

/** A value of a model call's setting or other input as the page shows it. */
export type MadeWithValue = string | number | boolean;

/**
 * One file or address a model call was sent, in the order it was sent ({@link MadeWith}).
 *
 * The record keeps identities, never addresses: the control plane signs the file and its picture
 * as it answers, and a file that is gone since carries `gone` instead.
 */
export interface MadeWithReference {
  /**
   * What the call used it as: `reference` (one of a list of references), `first_frame`,
   * `last_frame`, `source`, `mask`, or `input` (any other file field), or a role this page does
   * not know, which it shows as a reference.
   */
  role: string;
  /** The name the model was given for it (`Image 1`, `Audio 1`), a frame's name, or the input's field. */
  label: string;
  /** What it is: `image`, `video`, `audio`, a file, an outside address (`url`), or data written inline (`inline`). */
  kind: string;
  /** The input field it was sent in, where known. */
  field?: string;
  /** Where it came from: `library`, `machine`, or `url`. */
  source?: string;
  /** The library tag it was named by, such as `@mara`, for a library entry. */
  tag?: string;
  /** Its name: the entry's, the machine file's path, or an outside address's file name. */
  name?: string;
  /** How long it plays, in seconds, for sound and video. */
  seconds?: number;
  /** The host of an outside address, which is shown as text and never followed. */
  host?: string;
  /** The size of data written inline, in bytes. */
  bytes?: number;
  /** Its small picture, signed now. */
  thumb_url?: string;
  /** The file itself, signed now, to enlarge or play inside the view and never to open. */
  url?: string;
  /** Whether the file is gone since the call. */
  gone?: boolean;
}

/**
 * What was sent to the model for one call: the answer of {@link ControlPlane.madeWith}.
 *
 * It is read by {@link readMadeWith}, which keeps what it can read and passes over the rest, so a
 * field this page does not know, or one it cannot read, never hides what it can.
 */
export interface MadeWith {
  /** The agent's tool that made the call, such as `generate_video`. */
  tool?: string;
  /** The kind of call, such as `image-to-video` or `reference-to-video`. */
  call?: string;
  /** The model's endpoint. */
  endpoint?: string;
  /** The model's name, such as "Seedance 2.5". */
  model?: string;
  /** The tool's model choice, where it was one of its presets. */
  preset?: string;
  /** The prompt as the agent wrote it. */
  prompt?: string;
  /** The prompt as the model received it, where it differs: tags replaced by the names the model was given. */
  sent_prompt?: string;
  /** Every file and address sent, in order. */
  references: MadeWithReference[];
  /** Which references are the first and the last frame, by index, where the call has frame slots. */
  frames: { first?: number; last?: number };
  /** The common settings, where sent: `aspect_ratio`, `resolution`, `duration`, `audio`, `count`, `seed`, and others. */
  settings: Record<string, MadeWithValue>;
  /** The remaining inputs, each a name and its value written as JSON. */
  other: [string, string][];
  /** The seed the model answered with, where it did. */
  seed_out?: number;
  /** Whether a long input was shortened to keep the record small. */
  cut: boolean;
}

/** An entry of a project's library: a character, an environment, a prop, a product, a shot. */
export interface Asset {
  /** The asset's identifier. */
  id: string;
  /** The library section it belongs to. */
  section: string;
  /** Its display name. */
  name: string;
  /**
   * The tag prompts name it by, as the control plane stores it, `@` and a lowercase name (`@mara`), or
   * `null` for one without a tag. The page writes it with `tagText` and compares it with `normalizeTag`.
   */
  tag: string | null;
  /** What it is, in prose, or `null`. */
  description: string | null;
  /** Free-form details the agent or the person recorded, or `null`. */
  metadata: Record<string, unknown> | null;
  /** When it was created, as an ISO 8601 timestamp. */
  created_at: string;
  /** When it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
  /** Its reference media, in order. */
  media: Media[];
  /** The image that stands for it in a grid, or `null` while it has none. */
  thumbnail_url: string | null;
}

/**
 * The statuses an entry's metadata carries under `status`, as the control plane stores them
 * (`moody/control/approval.py`): `approved` the project is built from it, `proposed` an option
 * still open, `rejected` an option not chosen. An entry without one says nothing either way, and
 * the library reads it (`libraryView.ts`).
 */
export const ASSET_STATUSES = ['approved', 'proposed', 'rejected'] as const;

/** One of {@link ASSET_STATUSES}. */
export type AssetStatus = (typeof ASSET_STATUSES)[number];

/**
 * The status an entry's metadata records, where it records one of {@link ASSET_STATUSES}.
 *
 * @param asset The entry.
 * @returns The status, or `null` for none, or for a word that is none of them.
 */
export function assetStatus(asset: Asset): AssetStatus | null {
  const status = asset.metadata?.status;
  return ASSET_STATUSES.find((known) => known === status) ?? null;
}

/**
 * Whether an entry holds the look fixed for a scene or for the film (`RECORD` in `moody/control/looks.py`).
 *
 * Its files are what the pictures of the scene are matched to, a frame of Moody's own library among
 * them, and not something the project made.
 *
 * @param asset The entry.
 * @returns Whether it does.
 */
export function holdsLook(asset: Asset): boolean {
  return isRecord(asset.metadata?.look);
}

/** What an asset is created with. */
export interface NewAsset {
  /** The section it goes in; a new name makes a new section. */
  section: string;
  /** Its name. */
  name: string;
  /** Its tag, with or without the `@`: the control plane stores it with one. */
  tag?: string;
  /** What it is. */
  description?: string;
  /** Free-form details. */
  metadata?: Record<string, unknown>;
}

/** A project's library: its sections and every asset in them. */
export interface Library {
  /** The sections, in the order they are shown. */
  sections: string[];
  /** The assets, each naming its section. */
  assets: Asset[];
}

/**
 * What the ready-made shelf is asked for ({@link ControlPlane.catalog}); every field may be left out.
 *
 * The shelf is the control plane's catalog of free pieces (`GET /v1/catalog`), not the product
 * catalog of apps and plans in `lib/catalog.ts`.
 */
export interface ReadyMadeQuery {
  /** Words to search names, tags, and pack names for; empty lists the shelf by pack, then name. */
  q?: string;
  /** Only pieces of this kind, such as `model`. */
  kind?: string;
  /** Only pieces of this pack, by its identifier. */
  pack?: string;
  /** How many pieces to answer, at most {@link READY_MADE_PAGE_LIMIT}. */
  limit?: number;
  /** How many of the matching pieces to skip, for the next page. */
  offset?: number;
}

/** The most pieces one read of the shelf answers. */
export const READY_MADE_PAGE_LIMIT = 60;

/** A piece on the ready-made shelf. */
export interface ReadyMadeItem {
  /** Its identifier, stable across publishes: lowercase segments joined by `/`. */
  id: string;
  /** What it is, such as `model`; the shelf holds models first and other kinds later. */
  kind: string;
  /** Its name, made from its file's. */
  name: string;
  /** The identifier of its pack. */
  pack: string;
  /** Its pack's name. */
  pack_name: string;
  /** Who made the pack, by the source's identifier. */
  source: string;
  /** Lowercase words it is found by. */
  tags: string[];
  /** Its picture, a public address. */
  thumb: string;
  /** Its file, a public address the page never links to: adding copies it into the project. */
  file: string;
  /** How many triangles its model has. */
  triangles: number;
  /** Its bounding box in its own units, as x, y, and z, y up. */
  size: number[];
}

/** A pack of the ready-made shelf, as its chips name it. */
export interface ReadyMadePack {
  /** Its identifier. */
  id: string;
  /** Its name. */
  name: string;
  /** Who made it, by the source's identifier. */
  source: string;
  /** The word for what it holds, such as `city`. */
  theme: string;
  /** How many pieces it holds. */
  count: number;
}

/** One read of the ready-made shelf. */
export interface ReadyMadePage {
  /** The pieces of this page, in the shelf's order. */
  items: ReadyMadeItem[];
  /** How many pieces match in all, across pages. */
  total: number;
  /** Every pack of the shelf, whatever the query: none while nothing is published. */
  packs: ReadyMadePack[];
}

/** What adding a piece of the shelf to a project answers. */
export interface ReadyMadeAdded {
  /** The library entry that holds it, as the library's routes give entries; the same one for the same piece. */
  entry: Asset;
  /** The identifier of the thing it became in a Three.js game's world, or `null` where it was not placed. */
  placed: string | null;
}

/** The identifier of an agent turn, as the control plane mints it. */
export type TurnId = string | number;

/** What every event carries, whatever its kind. */
interface EventEnvelope {
  /** The event's place in the project's log; the cursor a page is read after. */
  id: number;
  /** The turn it belongs to, or `null` for one outside a turn. */
  turn_id: TurnId | null;
  /** When it was written, as an ISO 8601 timestamp. */
  created_at: string;
  /** The subagent it belongs to, absent for an event of the agent itself. */
  agent_id?: string;
}

/** What an interactive card was locked in with: the card, and its state as the person left it. */
export interface UiLock {
  /** The card's identifier, as its `ui` event names it. */
  ui_id: string;
  /** The card's state, as JSON; its shape is the card's own. */
  value: unknown;
}

/**
 * How soon a message sent while a turn runs is read: at the agent's next step, or at once, cutting
 * short what it is writing (`turn.PRIORITIES` in `moody/control/turn.py`).
 */
export const MESSAGE_PRIORITIES = ['next', 'now'] as const;

/** How soon a message sent while a turn runs is read. */
export type MessagePriority = (typeof MESSAGE_PRIORITIES)[number];

/** The states of a scheduled task; `done` is a one-off whose time has passed. */
export const TASK_STATUSES = ['active', 'paused', 'done'] as const;

/** Where a scheduled task stands. */
export type TaskStatus = (typeof TASK_STATUSES)[number];

/** Why a scheduled task is paused. */
export const PAUSE_REASONS = ['person', 'agent', 'failing', 'unseen'] as const;

/** Why a scheduled task is paused. */
export type PauseReason = (typeof PAUSE_REASONS)[number];

/** The days of a week, Monday first, as a weekly task names them. */
export const WEEK_DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'] as const;

/** A day of the week. */
export type WeekDay = (typeof WEEK_DAYS)[number];

/** How a scheduled task repeats. Every `at` is a wall clock time, `HH:MM`, in the task's time zone. */
export type Repeats = (
  | { every: 'hour'; interval: number }
  | { every: 'day'; at: string }
  | { every: 'week'; days: WeekDay[]; at: string }
  /** A day the month lacks is its last. */
  | { every: 'month'; day: number; at: string }
) & {
  /** Each run starts at a random minute within this many after its slot, 1 to 59; absent for one that starts on it. */
  vary_minutes?: number;
};

/** A social a task may post to without asking. */
export interface TaskSocial {
  /** The social's identifier. */
  id: string;
  /** Its network, by the catalog's identifier. */
  network: string;
  /** Its name. */
  name: string;
  /** The account it posts as, or `null`. */
  handle: string | null;
  /** Its page on the network, or `null`. */
  url: string | null;
  /** Whether it has to be connected again before it takes a post. */
  needs_reconnect: boolean;
}

/** What a run made: a post on a network, or a file in the library. */
export type RunLink =
  | { kind: 'post'; label: string; url: string; network: string }
  | { kind: 'asset'; label: string; asset_id: string; tag: string | null };

/** What became of a time a task was due. */
export const RUN_STATUSES = ['running', 'done', 'needs_you', 'failed', 'missed'] as const;

/** What became of a run. */
export type RunStatus = (typeof RUN_STATUSES)[number];

/** One time a task was due. */
export interface Run {
  /** The run. */
  id: string;
  /** The task it ran. */
  task_id: string;
  /** The task's title. */
  task_title: string;
  /** The project. */
  project_id: string;
  /** The project's name. */
  project_name: string;
  /** When it was due, as an ISO 8601 timestamp. */
  due_at: string;
  /** What became of it. */
  status: RunStatus;
  /** When its turn began, or `null`. */
  started_at: string | null;
  /** When its turn ended, or `null`. */
  finished_at: string | null;
  /** The turn of the project's conversation that ran it, or `null` where none did. */
  turn_id: string | null;
  /** The first words of the agent's last message, or `null`. */
  said: string | null;
  /** Why it did not finish, a sentence for the person, or `null`. */
  reason: string | null;
  /** What it made. */
  links: RunLink[];
  /** The credits it cost, or `null`. */
  credits: number | null;
}

/** What to do, and when. */
export interface Task {
  /** The task. */
  id: string;
  /** The project it runs in. */
  project_id: string;
  /** The project's name. */
  project_name: string;
  /** Its short title. */
  title: string;
  /** What the turn is told. */
  instructions: string;
  /** Where it stands. */
  status: TaskStatus;
  /** Why it is paused, or `null`. */
  paused_reason: PauseReason | null;
  /** How it repeats, or `null` for a one-off. */
  repeats: Repeats | null;
  /** The repeats in words, or `null`. */
  repeats_text: string | null;
  /** The IANA time zone its wall clock times are in. */
  timezone: string;
  /** When it runs next, or `null`. */
  next_run_at: string | null;
  /** The socials a run may post to without asking. */
  may_post: TaskSocial[];
  /** Whether a run may generate video with no take approved first. */
  may_make_video: boolean;
  /** Who made it. */
  made_by: 'agent' | 'person';
  /** When it was made, as an ISO 8601 timestamp. */
  created_at: string;
  /** Whether a run of it is under way. */
  running: boolean;
  /** Its newest run, or `null`. */
  last_run: Run | null;
}

/** The scheduled tasks of an account, or of one project, and the newest runs. */
export interface Schedule {
  /** The tasks: by next run, then paused, then done. */
  tasks: Task[];
  /** The newest runs. */
  runs: Run[];
  /** How many tasks of the account are active. */
  active: number;
  /** How many may be. */
  most: number;
}

/** A page of one task's runs, newest first. */
export interface RunPage {
  /** The runs. */
  runs: Run[];
  /** Whether older ones follow. */
  more: boolean;
}

/** What a task is made or changed with. A change names only the fields it changes. */
export interface TaskFields {
  /** Its title; the control plane names it where left out. */
  title?: string;
  /** What the turn is told. */
  instructions?: string;
  /** When a one-off runs, as an ISO 8601 timestamp; `repeats` is `null` or absent then. */
  run_at?: string;
  /** How it repeats, `null` to make it a one-off. */
  repeats?: Repeats | null;
  /** The IANA time zone of its wall clock times. */
  timezone?: string;
  /** The socials it may post to without asking, by identifier. */
  may_post?: string[];
  /** Whether it may make video without a take approved first. */
  may_make_video?: boolean;
  /** Pauses or resumes it. */
  status?: 'active' | 'paused';
}

/** The scheduled task a message was opened by, in the data of its `user_message`. */
export interface ScheduledData {
  /** The task. */
  task_id: string;
  /** The run. */
  run_id: string;
  /** The task's title. */
  title: string;
  /** When it was due. */
  due_at: string;
  /** The task's time zone. */
  timezone?: string;
  /** The socials it may post to, by identifier. */
  may_post: string[];
  /** Whether it may make video unasked. */
  may_make_video: boolean;
}

/** What a `schedule` event reports. */
export const SCHEDULE_ACTIONS = ['created', 'changed', 'paused', 'resumed', 'removed', 'started', 'finished'] as const;

/** A change of a project's scheduled tasks. */
export interface ScheduleData {
  /** What happened. */
  action: (typeof SCHEDULE_ACTIONS)[number];
  /** The task as it then stood. */
  task: {
    id: string;
    title: string;
    status: TaskStatus;
    next_run_at: string | null;
    repeats_text: string | null;
    timezone: string;
  };
  /** The run it concerns, or `null`. */
  run: { id: string; status: RunStatus } | null;
}

/** A message the person sent. */
export interface UserMessageData {
  /** The message. */
  text: string;
  /** The interactive card it locks in, for a message sent by a card's lock-in button. */
  ui?: UiLock;
  /** Whether it was sent while a turn ran, and waits in that turn until the agent reads it (`message_read`). */
  queued?: boolean;
  /** How soon a queued message is to be read. */
  priority?: MessagePriority;
  /**
   * The queued messages an earlier turn never read, for the message that opens the turn they start:
   * their words, run together, are this message's, so it is the same words a second time.
   */
  messages?: number[];
  /** The library entries it attaches, by identifier, in the order they were attached. */
  attachments?: string[];
  /**
   * The repository just linked to the project, for the studio's note that opens the turn in which the
   * agent says what it is: its text is the note to the agent, not the person's words.
   */
  linked?: string;
  /**
   * The scheduled task whose run opened the turn: the text is the task's instructions, not words the
   * person typed.
   */
  scheduled?: ScheduledData;
}

/** That the agent was handed a message the person queued. */
export interface MessageReadData {
  /** The queued message's event. */
  event_id: number;
}

/** What the control plane answered a message with: the turn it went to, and whether it waits in it. */
export interface SentMessage {
  /** The turn: one the message started, or the one running, under which it was queued. */
  turn_id: TurnId;
  /** Whether it was queued under a turn that was running. */
  queued: boolean;
}

/** A piece of the agent's reply or of its reasoning, in order. */
export interface TextData {
  /** The text, in a small subset of Markdown. */
  text: string;
  /**
   * The block of the answer this is. A later event of the same kind with the same block replaces
   * this one, which is how a block appears while it is written.
   */
  block?: string;
  /**
   * On a passing `thinking` event, what the turn is doing: `writing` a long input of a call, its
   * size in `text`, or `running` a command whose last line of output is `text`.
   */
  now?: 'writing' | 'running';
  /** The call a `running` line is of. */
  call_id?: string;
  /** Whether the block is still being written. */
  partial?: boolean;
}

/** The agent started calling a tool. */
export interface ToolStartData {
  /** The call's identifier, which the call's end names too. */
  call_id: string;
  /** The tool's name. */
  tool: string;
  /** What the call does, in words for the person. */
  title: string;
  /**
   * What the tool looks like while it runs, one of the catalog's `activities`; absent from a
   * control plane that does not say.
   */
  activity?: string;
  /**
   * How long the call usually takes, in seconds, where the control plane holds a measured pace for
   * it (a video on a preset it timed); absent where nobody can honestly say.
   */
  expected_seconds?: number;
}

/** A tool call finished. */
export interface ToolEndData {
  /** The call's identifier. */
  call_id: string;
  /** Whether it succeeded. */
  ok: boolean;
  /** What it came to, in a line, or `null`. */
  summary: string | null;
  /** The images, videos, or files it produced. */
  media?: Media[];
}

/** The agent asks the person to decide. */
export interface AskData {
  /** The question. */
  question: string;
  /** The answers offered, each sent as the person's message when chosen. */
  options: string[];
  /**
   * The answer the agent would give, one of `options`; absent from a log written before the
   * agent recommended.
   */
  recommended?: string;
  /**
   * How long the person has, in seconds from the event's time, before the page answers with
   * `recommended` for them; absent where the question waits for them however long it takes (no
   * recommendation, or a decision about something others see).
   */
  decide_seconds?: number;
}

/** The agent's plan changed. */
export interface PlanData {
  /** The whole plan, as it now stands. */
  items: PlanItem[];
}

/** The library changed: an asset was added or changed, or the agent set its sections. */
export type LibraryData =
  | {
      /** The asset, as it now stands. */
      asset: Asset;
      /** Whether the person asked for the file it holds; absent for one the agent kept on its own. */
      asked?: true;
    }
  | {
      /** The library's sections, in the order they are shown. */
      sections: string[];
      /** The project's new kind, where the agent changed it, which the page reads the project again on. */
      format?: string;
    };

/** An engine of the project was started or changed state. */
export interface EngineData {
  /** The engine, as it now stands. */
  engine: Session;
}

/** The agent put an engine, in one of its pictures, on the person's screen. */
export interface ScreenData {
  /** The engine. */
  engine_id: string;
  /** The picture's name, such as `Desktop` or `Unreal`. */
  stream: string;
}

/** The tier of an engine that runs in the person's own tab, on their own computer, with no machine. */
export const BROWSER_TIER = 'browser';

/** What that tier is called where the catalog's tiers are named. */
export const BROWSER_TIER_NAME = 'This tab';

/**
 * The identifier of the engine an app is when it runs in the person's tab.
 *
 * A project has at most one such engine of an app, so the app names it, and the agent and the
 * page mean the same engine by it.
 *
 * @param app The app's identifier.
 * @returns The engine's.
 */
export function browserEngineId(app: string): string {
  return `${BROWSER_TIER}:${app}`;
}

/**
 * Whether an engine runs in the person's tab rather than on a machine.
 *
 * @param engine The engine.
 * @returns Whether its tier is the browser's.
 */
export function inBrowser(engine: Pick<Session, 'tier'>): boolean {
  return engine.tier === BROWSER_TIER;
}

/** What the agent may ask of an app in the person's tab. */
const BROWSER_OPS = ['open', 'close', 'call', 'screenshot', 'read', 'import'] as const;

/** One thing the agent may ask of an app in the person's tab. */
export type BrowserOp = (typeof BROWSER_OPS)[number];

/** A file of the library the agent wants brought into an app in the person's tab. */
export interface BrowserImport {
  /** The name to give it in the app. */
  name: string;
  /** The tag of the library entry it is the newest file of. */
  tag: string;
  /** Where it is served from; a signed address that expires. */
  url: string;
}

/**
 * The agent asks something of an app in the person's tab. The page that has the app answers it
 * through the control plane (`browserClaim`, `browserResult`), since the agent runs on a server
 * and the app only here.
 */
export interface BrowserRequest {
  /** The request's identifier, which its claim and its result name. */
  request: string;
  /** The app. */
  app: string;
  /**
   * What is asked: `open` and `close` the app, `call` a method of its command interface,
   * `screenshot` its picture, `read` a file of its own file table, `import` library files into it.
   */
  op: BrowserOp;
  /** The method to call, for `call`. */
  method?: string;
  /** The method's parameters, for `call`. */
  params?: Record<string, unknown>;
  /** The file's path in the app's file table, for `read`. */
  path?: string;
  /** The files to bring in, for `import`. */
  files?: BrowserImport[];
}

/** What the page answers a {@link BrowserRequest} with. */
export interface BrowserResult {
  /** Whether what was asked was done. */
  ok: boolean;
  /** What it came to, for one that was. */
  result?: unknown;
  /** Why not, in words the agent can act on, for one that was not. */
  error?: string;
  /** The names of the files the page stored for this answer (`browserPutFile`). */
  files?: string[];
}

/** What a page says of an app in the person's tab: that it runs, was closed, or could not start. */
export type BrowserState = 'ready' | 'closed' | 'failed';

/** Where a game's character build stands: its picture while the model is made (or after it failed), then the model. */
const GAME_STAGES = ['image', 'model'] as const;

/** One stage of a game's character. */
export type GameStage = (typeof GAME_STAGES)[number];

/**
 * A file a game's world or scripts name, as the control plane links it: like a
 * {@link GameFileLink}, but `url` is `null` for a file that is gone (deleted from the library,
 * or outside the project's own folder), which the game plays without and reports.
 */
export interface GameFileEntry {
  /** The name the world and the scripts know it by. */
  name: string;
  /** Where it is served from, a signed address that expires; `null` for a file that is gone. */
  url: string | null;
}

/** A file of a game's character, as the control plane links it. */
export interface GameFileLink {
  /** The file's name, whose extension says what it is. */
  name: string;
  /** Where it is served from; a signed address that expires, read anew from the game's route. */
  url: string;
}

/** A Three.js game's character, as its manifest holds it. */
export interface GameCharacterData {
  /** The character's name. */
  name: string;
  /** Whether the game has its picture alone (`image`) or its model too (`model`). */
  stage: GameStage;
  /** Its picture, which the game shows cut out until the model arrives. */
  image: GameFileLink | null;
  /** Its model (`.glb`), once built. */
  model: GameFileLink | null;
  /** Degrees to turn the model about its upright axis so that it faces forward. */
  facing: number;
  /** When the build started, in the control plane's epoch seconds. */
  started: number;
  /** When it ended, with the model or with a failure, or `null` while it runs. */
  finished: number | null;
  /** Why the model could not be made, in a sentence for the person, or `null`. */
  failed: string | null;
}

/**
 * A Three.js game's world as its manifest holds it: the look settings that differ from their
 * defaults and the whole list of things, base pieces included.
 *
 * Both stay unchecked beyond their shape here: the game checks every setting and thing against the
 * tables of `moody/game.json` and names what it could not draw, so a field this page does not know
 * never stops a game from loading.
 */
export interface GameWorldData {
  /** Look settings by name. */
  look: Record<string, unknown>;
  /** Every thing in the world, each with an `id` and a `shape`. */
  things: Record<string, unknown>[];
  /** The play settings the game sets, such as its action; left out sets none. */
  play?: Record<string, unknown>;
}

/** A script of a game: its name and the file of the manifest's `files` its code is in. */
export interface GameScriptRef {
  /** The script's name, unique in the game. */
  name: string;
  /** The name of the file of `files` that holds its code. */
  file: string;
}

/**
 * A Three.js game's state, which the control plane stores and the studio's game applies: its
 * character, the tuning knobs that differ from their defaults (`moody/game.json`), its world, its
 * scripts, and the files those name. Every change raises `rev`, and the page applies the highest it
 * has seen, from the game's route or its `game` events alike.
 */
export interface GameManifest {
  /** The revision, one higher with every change. */
  rev: number;
  /** The character, or `null` before the first one is built. */
  character: GameCharacterData | null;
  /** The knobs that differ from their defaults, by name. */
  tuning: Record<string, number>;
  /** The world, or `null` for the base world with the default look. */
  world: GameWorldData | null;
  /** The scripts the game runs, in order. */
  scripts: GameScriptRef[];
  /** Every file the world and the scripts name, each by a name unique in the manifest. */
  files: GameFileEntry[];
}

/** What the game's route answers: the manifest with its links freshly signed, and the control plane's clock. */
export interface GameRead {
  /** The manifest, or `null` for a project with no game, or a game with nothing applied yet. */
  game: GameManifest | null;
  /** The control plane's time as it answered, in epoch seconds. */
  now: number;
  /**
   * The game's share link's identifier, `null` while it is not shared, or `undefined` from a control
   * plane that offers no sharing (the demo's).
   */
  share?: string | null;
}

/** A game's share link, as making one answers. */
export interface GameShare {
  /** The link's identifier, the last part of its address. */
  share: string;
  /** The link as the control plane words it. */
  url: string;
}

/** Who may open a published page: its public link's identifier and address, both `null` while it is private. */
export interface PageShare {
  /** The link's identifier, the last part of its address. */
  share: string | null;
  /** The link as the control plane words it. */
  url: string | null;
}

/** What a public page's link answers anyone who opens it: the page as it was last published. */
export interface SharedPage {
  /** What the page is, as it was published. */
  title: string;
  /** The page's file, signed for this reading. */
  url: string;
  /** The library files the page shows, each signed; the page names each `moody-media://<name>`. */
  media: UiMedia[];
}

/** What a share link of a Three.js game answers anyone who opens it: the game's name and its manifest, links signed. */
export interface PlayedGame {
  /** Tells it from a {@link PlayedWeb}. */
  kind: 'game';
  /** The game's name. */
  name: string;
  /** The game as it is now. */
  game: GameManifest;
  /** The control plane's time as it answered, in epoch seconds. */
  now: number;
}

/** What a share link of an Unreal project answers anyone who opens it: its name and where its page is. */
export interface PlayedWeb {
  /** Tells it from a {@link PlayedGame}. */
  kind: 'web';
  /** The project's name. */
  name: string;
  /** The `https:` address of the page that plays it, or `null` until a publish of it is live. */
  web: string | null;
  /** The control plane's time as it answered, in epoch seconds. */
  now: number;
}

/** Where a publish of an Unreal project for the browser stands: under way, done, or stopped by an error. */
export const WEB_BUILD_STATES = ['building', 'live', 'failed'] as const;

/** One state of a publish for the browser. */
export type WebBuildState = (typeof WEB_BUILD_STATES)[number];

/**
 * An Unreal project's publish for the browser, as the control plane keeps it (`projects.web_build`).
 *
 * While a new publish is under way or after one failed, `id` still names the last one that went
 * live, and the link keeps playing that one.
 */
export interface WebBuild {
  /** Where the newest publish stands. */
  state: WebBuildState;
  /** The publish the link plays now, or `null` before the first one is live. */
  id: string | null;
  /** When the publish the link plays went live, as an ISO 8601 timestamp, or `null`. */
  at: string | null;
  /** When the publish under way, or the last one tried, started, as an ISO 8601 timestamp, or `null`. */
  started: string | null;
  /** Why the newest publish failed, in a sentence a person can act on, or `null`. */
  error: string | null;
}

/** What an Unreal project's link route answers (`GET /v1/projects/{id}/web`). */
export interface WebRead {
  /** The share link's identifier, or `null` while the project is not shared. */
  share: string | null;
  /** Its publish for the browser, or `null` before the first one was started. */
  build: WebBuild | null;
  /** The control plane's time as it answered, in epoch seconds. */
  now: number;
}

/** What a change of a version's edit may be: the lanes of its timeline, and a cut, which removes time. */
export const EDIT_KINDS = ['text', 'captions', 'graphics', 'video', 'voice', 'music', 'sfx', 'cut'] as const;

/** One kind of change. */
export type EditKind = (typeof EDIT_KINDS)[number];

/** What a change is where it is not an edit of what was there. */
const EDIT_TYPES = ['added', 'retimed'] as const;

/** One change a version of a video made, as the tool that keeps the versions recorded it. */
export interface EditChange {
  /** What changed, in the person's words. */
  text: string;
  /** What kind of thing it is; left out for a change that has none. */
  kind?: EditKind;
  /** Where it starts in the version's own video, in seconds; left out, with `to`, for a change to the whole video. */
  from?: number;
  /** Where it ends, in seconds. */
  to?: number;
  /** How much time a cut removed, in seconds. */
  removed?: number;
  /** The file that makes it, from the project's folder. */
  src?: string;
  /** Whether it was added or moved in time, where it is neither left out. */
  type?: (typeof EDIT_TYPES)[number];
}

/**
 * The edit a version of a video is, read from the project's history when the agent showed the
 * version (`moody/control/edits.py`): what the page draws as the version's tracks.
 */
export interface VersionEdit {
  /** What the version is, in a line. */
  message: string;
  /** What the person asked for since the version before, word for word. */
  prompts: string[];
  /** What changed, in the order recorded. */
  changes: EditChange[];
  /** When it was saved, as an ISO 8601 time. */
  saved_at?: string;
  /**
   * Its sound as bars: the loudest moment of each of as many equal stretches of the file, from 0,
   * silence, to 100, full scale. Left out for a file with no sound.
   */
  sound?: number[];
}

/** One file of a preview: a {@link Media} with what is known of its length and its size on screen. */
export interface PreviewItem extends Media {
  /** Its file name in the project's folder. */
  name: string;
  /** How long it plays, in seconds, for sound and video. */
  seconds?: number;
  /** Its width in pixels, for a picture or a video. */
  width?: number;
  /** Its height in pixels, for a picture or a video. */
  height?: number;
  /** The edit it is the render of, for the file of a version whose history holds one. */
  edit?: VersionEdit;
  /** The movie it is the render of, shot by shot, for the render of a movie's edit ({@link readTimeline}). */
  timeline?: MovieTimeline;
}

/** One take of a shot: the shot as first made, or as made again. */
export interface MovieTake {
  /** Its number among the shot's takes, from 0 for the first. */
  k: number;
  /** What was asked for it, such as "redo: she smiles"; empty for none. */
  note: string;
}

/** One shot of a movie, at its place in the movie's frames. */
export interface MovieShot {
  /** Its identifier, which a message names it by. */
  id: string;
  /** Its number in the movie, from 1. */
  n: number;
  /** Its short name, such as `s07`; empty for none. */
  label: string;
  /** The generated chunk it was cut from, or `null` where none is named. */
  chunk: string | null;
  /** Its first frame in the movie. */
  start: number;
  /** How many frames it runs; more than 0. */
  frames: number;
  /** How many frames it dissolves in from the shot before; 0 for a cut. */
  dissolve: number;
  /** The words over it; empty for none. */
  text: string;
  /** A note on it; empty for none. */
  note: string;
  /** Its takes, the first made first. */
  takes: MovieTake[];
  /** The take in the movie, by its `k`. */
  active: number;
}

/** A stretch of sound on one of a movie's lanes. */
export interface MovieSound {
  /** The lane it is on, such as `dialogue`, `effects`, or `music`. */
  lane: string;
  /** Its first frame in the movie. */
  start: number;
  /** How many frames it runs. */
  frames: number;
  /** The shot it belongs to, or `null` for a sound under the whole movie or many shots. */
  shot: string | null;
  /** Its level, 1 as recorded. */
  volume: number;
  /**
   * The bars of its own sound (its stem or music file over just its frames), from 0 to 100, at the
   * density of {@link MovieTimeline.sound}; `null` where none were sent, and it is drawn from the mix.
   */
  bars: number[] | null;
}

/** How a lane of a movie's sound is mixed. */
export interface MovieMix {
  /** Its level, 1 as recorded. */
  volume: number;
  /** Whether it is silenced. */
  muted: boolean;
}

/**
 * A movie's edit as the render it comes with was made from it: its shots in order on the
 * movie's frames, the sound under them by lane, and how each lane is mixed. The page draws it on
 * the Screen as the movie's timeline (`MovieScreen.tsx`).
 */
export interface MovieTimeline {
  /** The edit's name, which a message points into it by. */
  edit: string;
  /** How many frames the movie shows a second; more than 0. */
  fps: number;
  /** Its width over its height, or `null` where neither its shape nor its size is given. */
  aspect: number | null;
  /** How long it runs, in seconds; more than 0. */
  seconds: number;
  /** How many frames it runs. */
  frames: number;
  /** Whether the render is of the edit as it stands, rather than of one before its latest change. */
  current: boolean;
  /** Its shots, in the order they play. */
  shots: MovieShot[];
  /** Its sound, lane by lane. */
  audio: MovieSound[];
  /** How each lane of sound is mixed, by lane. */
  lanes: Readonly<Record<string, MovieMix>>;
  /** The bars of the file's sound, from 0 to 100, as a version's `edit.sound`; `null` where none were sent. */
  sound: number[] | null;
}

/**
 * Where in a movie on the Screen the person is as they send a message, for the agent to read
 * "this shot" and "here" by: the edit, the time of the playhead, and the shot under it or chosen.
 */
export interface ScreenPointer {
  /** The edit's name ({@link MovieTimeline.edit}). */
  timeline: string;
  /** The playhead's time, in seconds, to a tenth. */
  at: number;
  /** The shot's identifier, or `null` where no shot is there. */
  shot: string | null;
}

/** The agent showed work in progress: files an engine wrote, or its screen. */
export interface PreviewData {
  /** The engine the files came from. */
  engine_id: string;
  /** What the preview shows, in the agent's words. */
  caption: string;
  /** The files, in the order to show them; one whose file is gone is left out. */
  items: PreviewItem[];
  /** Whether two items are a before and after pair, the one before first. */
  compare: boolean;
  /**
   * A short label, such as "Rough cut" or "v3", for a preview that shows a version of the piece
   * itself rather than a step on the way to it.
   */
  version?: string;
  /** Whether it is a look at the work under way, such as a screenshot, rather than a result to judge. */
  step?: boolean;
  /**
   * What the Game view of an Unreal engine without the editor's picture shows it as: an asset
   * rendered on its own, or the open level from above. Absent for a preview of anything else.
   */
  board?: BoardPicture;
}

/** What a preview is on an Unreal engine's Game view: an asset on its own, or the level from above. */
const BOARD_PICTURES = ['asset', 'overview'] as const;

/** One kind of picture of the Game view. */
export type BoardPicture = (typeof BOARD_PICTURES)[number];

/**
 * What a turn can stop at, or a step of it be refused for: one of the person's limits, a balance
 * that ran out or whose rest is kept for a free account's video (`video`, `VIDEO_KEPT` in the same file as `time`), a step that needs a plan (a cloud engine, a video), which the turn goes on past, a
 * publish or share of an Unreal game before the person agreed to Epic's license (`unreal_license`),
 * the time a turn may run (`time`, `TIME_REACHED` in `moody/control/turn.py`), which no setting moves,
 * or the usage limit of the person's ChatGPT plan (`chatgpt_plan`), which ChatGPT's settings manage.
 */
const STOP_LIMITS = [...TURN_LIMITS, 'credits', 'video', 'plan', 'unreal_license', 'time', 'chatgpt_plan'] as const;

/** What a turn stopped at. */
export type StopLimit = (typeof STOP_LIMITS)[number];

/** Something went wrong in the turn. */
export interface ErrorData {
  /** What went wrong, for the person. */
  message: string;
  /**
   * What the turn stopped at, or a step of it was refused for: a limit of the person's, credits, a
   * plan, Epic's license, its time, or their ChatGPT plan's usage limit.
   */
  limit?: StopLimit;
  /** What the stopped turn leaves; absent from a control plane that tells none. */
  progress?: StopProgress;
}

/** What a turn that stopped at a limit leaves: what it kept, and the plan's steps done and left. */
export interface StopProgress {
  /** The names of what it kept in the library. */
  files: string[];
  /** The titles of the plan's steps that are done. */
  done: string[];
  /** The titles of the plan's steps that are not. */
  left: string[];
}

/** Where a subagent stands; `completed`, `failed`, and `stopped` are final. */
const AGENT_STATES = ['working', 'completed', 'failed', 'stopped'] as const;

/** One state of a subagent. */
export type AgentState = (typeof AGENT_STATES)[number];

/**
 * A subagent's card. Every event carries the whole card, and the latest one for an `agent_id` is
 * its state.
 */
export interface AgentData {
  /** The subagent's identifier, which its own events carry as their `agent_id`. */
  agent_id: string;
  /** What the subagents one step started together share: they are shown as one block. */
  group: string;
  /** The definition it runs, such as `research`. */
  name: string;
  /** What the page calls it, such as "Research agent". */
  title: string;
  /** The job it was handed, in a line. */
  task: string;
  /** Where it stands. */
  state: AgentState;
  /** What it is doing, one of the catalog's `activities`. */
  activity: string;
  /** What it is doing now, in a line. */
  detail: string;
  /** How long it has worked, in seconds, where the control plane says. */
  seconds?: number;
  /** The tokens it has used, where the control plane says. */
  tokens?: number;
}

/** What the agent asks to do with a scheduled task. */
export const TASK_ASKS = ['create', 'update', 'resume', 'run_now'] as const;

/** One thing the agent asks to do with a scheduled task. */
export type TaskAsk = (typeof TASK_ASKS)[number];

/** One run of a series of tasks that each run once. */
export interface SeriesRun {
  /** Its task's name in the person's list. */
  title: string;
  /** When it runs, as an ISO 8601 timestamp. */
  next_run_at: string;
  /** What it is told. */
  instructions: string;
}

/** The scheduled task an approval asks about, as it would be saved; or a series of them, in `runs`. */
export interface TaskAsked {
  /** What would be done with it. */
  action: TaskAsk;
  /** Its name in the person's list. */
  title: string;
  /** What it does, in a sentence or two the agent wrote for the person. */
  summary: string;
  /** Its rhythm in words, or `null` for one that runs once. */
  repeats_text: string | null;
  /** When it runs next, as an ISO 8601 timestamp, or `null` for a run right away and for one that stays paused. */
  next_run_at: string | null;
  /** The IANA time zone its rhythm is in. */
  timezone: string;
  /** The socials it posts to without asking. */
  may_post: TaskSocial[];
  /** Whether it makes video without showing a take first. */
  may_make_video: boolean;
  /** What each run is told, or `''` for a series, whose runs each hold their own. */
  instructions: string;
  /**
   * The tasks of a series saved by one answer, in order of time, each running once. `title` is then
   * the series' name, which may be `''`, and `next_run_at` the first run's. Absent for a single task.
   */
  runs?: SeriesRun[];
  /** Whether each run starts at a random minute after its slot, which `next_run_at` then holds. */
  varies?: boolean;
}

/** The agent waits for the person before a tool that costs or changes something. */
export interface ApprovalData {
  /** The approval's identifier, which the answer and its result name. */
  approval_id: string;
  /** The tool that waits. */
  tool: string;
  /** What it would do, in words for the person. */
  title: string;
  /** What that costs or changes, in a sentence or two. */
  detail: string;
  /** False for a tool that asks every time, whose card offers no lasting answer; absent for every other. */
  always?: boolean;
  /** The task, where the tool is `schedule`; absent for every other, and in logs that hold none. */
  task?: TaskAsked;
}

/** What a person answers an approval with: this once, for good in this project, or not now. */
const APPROVAL_DECISIONS = ['once', 'always', 'deny'] as const;

/** One answer to an approval. */
export type ApprovalDecision = (typeof APPROVAL_DECISIONS)[number];

/** How an approval ended: with one of the person's answers, or unanswered when its turn did. */
const APPROVAL_OUTCOMES = [...APPROVAL_DECISIONS, 'expired'] as const;

/** One way an approval ended. */
export type ApprovalOutcome = (typeof APPROVAL_OUTCOMES)[number];

/** An approval ended. */
export interface ApprovalResultData {
  /** The approval. */
  approval_id: string;
  /** How it ended. */
  decision: ApprovalOutcome;
}

/**
 * How an interactive card is built: from the page's own components, as a document of its own, as
 * the choice of an Unreal game's template, whose tiles the page draws from the entries it carries,
 * or as the takes of a video before it is made (`take`), which the page draws as their editor.
 */
const UI_KINDS = ['components', 'html', 'unreal_templates', 'take'] as const;

/** A library entry a take names, and what it is to the take. */
export interface TakeReference {
  /** Its library tag, such as `@mara`, as the take's words write it. */
  tag: string;
  /** What it is to the take: `character`, `place`, `style`, `frame`, `prop`, `voice`, or `other`. */
  role: string;
  /** What the model takes from it and ignores, such as "Facial features only."; empty for its role alone. */
  note?: string;
  /** The entry's name, as the card shows it; absent on a take the page sends back. */
  name?: string;
  /** The library section it is kept in; absent on a take the page sends back. */
  section?: string | null;
  /** The entry's library status where it has one (`AssetStatus`), as the card was shown; absent on a take the page sends back. */
  status?: AssetStatus | null;
}

/** A stretch of a take's time and what happens in it. */
export interface TakeBeat {
  /** Where it starts, in seconds from the take's start. */
  start: number;
  /** Where it ends. */
  end: number;
  /** What the camera does: the shot's size, lens, angle, and move. */
  camera: string;
  /** The composition: what is in the foreground, middle, and background, and where; absent reads as empty. */
  frame?: string;
  /** Who, where, what they do, and how they act it. */
  action: string;
  /** The light and everything that moves by itself; absent reads as empty. */
  world?: string;
  /** What is heard. */
  sound: string;
}

/**
 * A take as the person edits it and the answer sends it back (`takes.Take.as_data` in
 * `moody/control/takes.py`): everything the prompt and the price are made from.
 */
export interface TakeFields {
  /** Its identifier, which `generate_video`'s `take` names. */
  take_id: string;
  /** Its name, such as "The knock". */
  title: string;
  /** The model it is made on: the id of a preset, such as `kling-draft`, or of a model of the list. */
  model: string;
  /** How long it runs, in whole seconds. */
  duration_seconds: number;
  /** Its frame, such as `9:16`. */
  aspect_ratio: string;
  /** Its resolution, such as `720p`. */
  resolution: string;
  /** Whether it is made with sound, or `null` for the model's own default. */
  audio: boolean | null;
  /** What it names of the library. */
  references: TakeReference[];
  /** Its beats, from 0 to its length with no gap or overlap. */
  beats: TakeBeat[];
  /** Its standing paragraphs, by key: `look`, `staging`, `lighting`, `camera`, `acting`, `continuity`, `music`, and `avoid`; a key left out reads as empty. */
  standing: Record<string, string>;
}

/** A model a take card offers, with what it makes. */
export interface TakeModel {
  /** What the take's `model` names. */
  id: string;
  /** Its name on the card. */
  label: string;
  /** The shortest and the longest take it makes, in seconds. */
  seconds: number[];
  /** The only lengths it makes, in seconds and sorted; absent or empty for any whole second between {@link TakeModel.seconds}. */
  lengths?: number[];
  /** The resolutions it makes; empty for a model with no choice of one. */
  resolutions: string[];
  /** The resolution it makes where none is asked for, or `""` for a model with none. */
  resolution?: string;
  /** The frames it takes; absent or empty for any. */
  shapes?: string[];
  /** The most pictures it takes as references. */
  pictures?: number;
  /** The most clips it takes as references. */
  clips?: number;
  /** The most sounds it takes as references. */
  sounds?: number;
  /** Whether it can make a video with no sound. */
  silent?: boolean;
  /** The longest prompt it takes, in characters; absent where none is stated. The control plane refuses a longer take. */
  prompt_characters?: number;
}

/**
 * The fast first version offered beside a take that is long to make, as `takes.fast_first` in
 * `moody/control/takes.py` works it out.
 */
export interface FastFirst {
  /** The model it is made on, one of the take's {@link ShownTake.models}. */
  model: string;
  /** How many takes it is made in, at the same time. */
  takes: number;
  /** How many minutes it is expected to take. */
  expected_minutes: number;
  /** Whether the take itself can be switched to it; else the agent writes it. */
  switch: boolean;
}

/** A take as its card shows it: its fields, with what it makes and costs as the agent wrote it. */
export interface ShownTake extends TakeFields {
  /** What it makes, in plain words: "A 10-second video on Seedance 2.5, 9:16 at 720p". */
  headline: string;
  /** Its model's name. */
  model_label: string;
  /** The models it may be switched to. */
  models: TakeModel[];
  /** The exact prompt it would be sent as. */
  prompt: string;
  /** The way of writing a prompt its model takes: `timed` or `paragraph`. */
  family: string;
  /** Its price in credits. */
  credits: number;
  /** How many minutes it is expected to take, or absent where its model's pace was not measured. */
  expected_minutes?: number;
  /** The fast first version offered beside it, or absent where it is not long to make. */
  fast?: FastFirst;
}

/** A standing paragraph of a take card: its key, its label, and the house's words for it. */
export interface TakeStanding {
  /** Its key in {@link TakeFields.standing}. */
  key: string;
  /** Its heading, such as "Look and quality". */
  label: string;
  /** What "Reset this section" puts back. */
  default: string;
}

/**
 * A take as the person is editing it, assembled and priced by the control plane
 * ({@link ControlPlane.previewTake}): either what it makes and costs, or what is wrong with it.
 */
export interface TakePreview {
  /** What keeps it from being made, such as a gap in its timeline; the rest is absent with it. */
  problem?: string;
  /** The exact prompt it would be sent as. */
  prompt?: string;
  /** The way of writing a prompt its model takes. */
  family?: string;
  /** What it makes, in plain words. */
  headline?: string;
  /** Its model's name. */
  model_label?: string;
  /** Its price in credits. */
  credits?: number;
  /** How many minutes it is expected to take, or absent where its model's pace was not measured. */
  expected_minutes?: number;
  /** The fast first version offered beside it, or absent where it is not long to make. */
  fast?: FastFirst;
}

/**
 * One of the Unreal templates a card of kind `unreal_templates` offers: an entry of the template
 * registry (`addons/modal/unreal/templates.json`) cut to what the person reads and what is sent back.
 */
export interface UnrealTemplate {
  /** What the answer names: `third-person`, `top-down`, `racing`, `shooter`, `platformer`, or `side-scroller`. */
  id: string;
  /** Its name on the tile. */
  name: string;
  /** What it plays like, in a line. */
  line: string;
}

/** A file an interactive card shows. */
export interface UiMedia {
  /** The name the card's content refers to it by. */
  name: string;
  /** What it is: a {@link MediaKind}, or a kind only cards show, such as `model` for a 3D model. */
  kind: string;
  /** Its address, signed for the reading of the log that returned it. */
  url: string;
  /**
   * Its small picture, signed with it: of a video, its opening frame, which its player shows before
   * it plays. Absent where the control plane has made none yet.
   */
  thumb_url?: string;
}

/** The look a take card shows in one row (`look_row` in `agent.py`). */
export interface TakeLook {
  /** The art style's id in the style library, or empty for a look in words or a picture. */
  id: string;
  /** What the look is called: the style's name, the person's own line, or what it is like. */
  name: string;
  /** Where it came from: `words`, `saved`, `own`, `reference`, or `recommended`. */
  source: string;
  /** The library entry it is taken from, where it is a picture's. */
  tag?: string;
  /** What the style is shown on. */
  scene?: "person" | "place";
}

/**
 * An interactive card the agent put in the conversation, such as a slider over a picture or a
 * form, which the person locks in to send its state back as their next message.
 */
export interface UiData {
  /** The card's identifier, which the message that locks it in names. */
  ui_id: string;
  /** What the card is, as its heading. */
  title: string;
  /** How it is built. */
  kind: (typeof UI_KINDS)[number];
  /** A tree of the components `moody/ui.json` defines, for a card of kind `components`. */
  spec?: unknown;
  /** A document the page runs in a sandboxed frame, for a card of kind `html`. */
  html?: string;
  /** The templates to choose among, in the registry's order, for a card of kind `unreal_templates`. */
  templates?: UnrealTemplate[];
  /** The takes to approve, for a card of kind `take`: one video, or the shots of one sequence. */
  takes?: ShownTake[];
  /** The standing paragraphs every take of a `take` card has, in the order the card shows them. */
  standing?: TakeStanding[];
  /** What a reference may be to a take, for a card of kind `take`. */
  roles?: string[];
  /** The frames a take may be made in, for a card of kind `take`. */
  aspects?: string[];
  /** The look the takes are written in, for a card of kind `take`, where one is settled. */
  look?: TakeLook;
  /** The height it asks for, in CSS pixels. */
  height?: number;
  /** The lock-in button's label, or `null` for a card with nothing to send back. */
  submit: string | null;
  /** Whether choosing locks the card, with no button: a card whose one input is a single choice. */
  instant?: boolean;
  /**
   * What of the project the card's answer sets: `format`, on the card that asks a new project's
   * kind, whose locking message gives the project its format before the turn begins.
   */
  sets?: string;
  /** Whether the agent's turn ended to wait for the card. */
  waits: boolean;
  /** The files the card shows, each signed for the reading of the log that returned it. */
  media: UiMedia[];
  /**
   * How long the person has, in seconds from the event's time, before the page locks the card in
   * as it opened; present only on a card whose untouched state is a valid answer.
   */
  decide_seconds?: number;
}

/**
 * A page the agent published for the project, which the person opens beside the conversation.
 * A later event with the same `name` is a new version of the same page.
 */
export interface ArtifactData {
  /** The page's identifier within the project: lowercase letters, digits, and hyphens. */
  name: string;
  /** What the page is, on its card and in the viewer's header. */
  title: string;
  /** The page's file in the project's storage. */
  path: string;
  /** The page's file, signed for the reading of the log that returned it. */
  url: string;
  /** The library entry's tag, where the page is one. */
  tag?: string;
  /** The library files the page shows, each signed as a card's are; the page names each `moody-media://<name>`. */
  media: UiMedia[];
}

/** What a turn cost, written once as it ends. */
export interface UsageData {
  /** The tokens the model read. */
  input_tokens: number;
  /** The tokens the model wrote. */
  output_tokens: number;
  /** What the model's work cost, in US dollars. */
  cost_usd: number;
  /** How long the turn took, in seconds. */
  seconds: number;
  /** How many subagents it ran. */
  agents: number;
  /**
   * The loop the turn ran on, by the value of its setting (`claude_sdk`, `moody`); absent from a
   * log written before the agent had a choice of loops.
   */
  loop?: string | null;
  /** The model that answered, by its identifier; absent where `loop` is. */
  model?: string | null;
  /**
   * Whether it ran on what the person brought, which bills them directly and costs no credits: their
   * ChatGPT plan where `model` starts with {@link CHATGPT_MODEL_PREFIX}, else their own Anthropic key.
   */
  own_key?: boolean;
  /**
   * The credits the model's work was charged; absent from a turn on the person's own key, and from
   * a log written before turns were charged in credits.
   */
  credits?: number;
}

/** A picture the agent made while the person was away, by its library entry. */
export interface AwayPicture {
  /** The library entry that holds it. */
  asset_id: string;
  /** The entry's tag. */
  tag: string;
  /** The entry's name. */
  name: string;
}

/** A next step the agent offers after a piece of work of its own. */
export interface AwayOption {
  /** The step, which is sent as the person's message when chosen. */
  label: string;
  /** What it would come to, in a line. */
  note: string;
}

/** A piece of writing the agent did while the person was away, such as an analysis. */
export interface AwayNote {
  /** What it is, in a line. */
  title: string;
  /** The writing, as Markdown. */
  text: string;
}

/** The message the agent leaves after a piece of work it did while the person was away. */
export interface AwayData {
  /** What it says, as Markdown. */
  text: string;
  /** What it tried, at most {@link AWAY_PICTURES_AT_MOST}. */
  pictures: AwayPicture[];
  /** What it wrote, at most {@link AWAY_NOTES_AT_MOST}. */
  notes: AwayNote[];
  /** The `ui_id` of a take card written right after the event, which the message shows, or `null`. */
  take: string | null;
  /** The next steps, ranked, the agent's pick first; one to {@link AWAY_OPTIONS_AT_MOST}. */
  options: AwayOption[];
  /** The credits the work was charged, absent where the event does not say. */
  credits?: number;
}

/** The most pictures an `away` message shows. */
const AWAY_PICTURES_AT_MOST = 4;
/** The most pieces of writing an `away` message holds. */
const AWAY_NOTES_AT_MOST = 3;
/** The most next steps an `away` message offers. */
const AWAY_OPTIONS_AT_MOST = 3;

/** An event of a project's log, one of the kinds `moody/STUDIO.md` names. */
export type StudioEvent = EventEnvelope &
  (
    | { kind: 'user_message'; data: UserMessageData }
    | { kind: 'message_read'; data: MessageReadData }
    | { kind: 'text'; data: TextData }
    | { kind: 'thinking'; data: TextData }
    | { kind: 'agent'; data: AgentData }
    | { kind: 'approval'; data: ApprovalData }
    | { kind: 'approval_result'; data: ApprovalResultData }
    | { kind: 'ui'; data: UiData }
    | { kind: 'artifact'; data: ArtifactData }
    | { kind: 'usage'; data: UsageData }
    | { kind: 'tool_start'; data: ToolStartData }
    | { kind: 'tool_end'; data: ToolEndData }
    | { kind: 'ask'; data: AskData }
    | { kind: 'plan'; data: PlanData }
    | { kind: 'library'; data: LibraryData }
    | { kind: 'engine'; data: EngineData }
    | { kind: 'screen'; data: ScreenData }
    | { kind: 'preview'; data: PreviewData }
    | { kind: 'unreal_handover'; data: UnrealHandover }
    | { kind: 'browser_request'; data: BrowserRequest }
    | { kind: 'game'; data: GameManifest }
    | { kind: 'memory'; data: MemoryEventData }
    | { kind: 'sketch'; data: Sketch }
    | { kind: 'away'; data: AwayData }
    | { kind: 'schedule'; data: ScheduleData }
    | { kind: 'turn_end'; data: Record<string, unknown> }
    | { kind: 'error'; data: ErrorData }
  );

/** One page of a project's event log. */
export interface EventPage {
  /** The events this page understands, in order. */
  events: StudioEvent[];
  /** Whether a turn is running. */
  running: boolean;
  /** The highest event identifier the page held, understood or not, or `null` for an empty page. */
  cursor: number | null;
  /** The lowest event identifier the page held, understood or not, or `null` for an empty page. */
  first: number | null;
  /**
   * Whether the log goes on past this page: the control plane says so of a full page read after
   * a cursor. `false` where it does not say, as a control plane from before it did.
   */
  more: boolean;
}

/** The person's GitHub connection, through the control plane's GitHub App. */
export interface GitHubStatus {
  /** Whether the control plane has a GitHub App to connect with. */
  configured: boolean;
  /** Whether the person has connected their account. */
  connected: boolean;
  /** Their GitHub login, once connected. */
  login: string | null;
  /** Their GitHub avatar, once connected. */
  avatar_url: string | null;
}

/**
 * The person's Epic connection: the GitHub account their Epic account is linked to, connected
 * through an OAuth App that only reads packages, which their own copy of the Unreal Editor is
 * pulled with.
 */
export interface EpicStatus {
  /** Whether the control plane has that OAuth App to connect with. */
  configured: boolean;
  /** Whether the person has connected it. */
  connected: boolean;
  /** The GitHub login connected for it, once connected. */
  login: string | null;
  /**
   * Whether Epic's registry lets that account pull the editor: linked, not linked, or `null` while
   * unknown (not connected, a token GitHub no longer takes, or the registry not answering).
   */
  linked: boolean | null;
  /** Why the link is unknown, where it is unknown though connected. */
  detail: string | null;
}

/** A repository the person can link a project to: one of the GitHub App's installations they reach. */
export interface GitHubRepo {
  /** `owner/name`. */
  full_name: string;
  /** Whether only invited people can see it. */
  private: boolean;
  /** Its page on GitHub. */
  html_url: string;
  /** When it last changed, as an ISO 8601 timestamp. */
  updated_at: string;
}

/**
 * How a project is linked to a repository: its `owner/name`, and the branch an Unreal engine clones
 * where not its default. The GitHub App makes no repositories: a new one is made on GitHub.
 */
export interface RepoLink {
  /** The repository, as `owner/name`. */
  repo: string;
  /** The branch an Unreal engine clones, where not the default. */
  branch?: string;
}

/** The most repositories a project links. */
export const MAX_REPOS = 8;

/**
 * The ways a social network can be connected: by a webhook the person made and pasted, through
 * the network's own page, where they pick the place and the network makes the webhook, or through
 * the hosted sign-in page of the posting service the control plane uses for the networks in
 * {@link HOSTED_NETWORKS}, where the person signs in to the network and comes back.
 */
const SOCIAL_WAYS = ['webhook', 'oauth', 'upload-post'] as const;

/** One way a social network can be connected. */
export type SocialWay = (typeof SOCIAL_WAYS)[number];

/**
 * The networks connected through a hosted sign-in page (`upload-post`): the person signs in to the
 * network there and comes back to the address they left from with `?social=returned&network=`,
 * after which the page asks the control plane to read what they connected
 * ({@link ControlPlane.syncSocials}). Their accounts post as the person's own, and none takes the
 * test post Discord's channels do.
 */
export const HOSTED_NETWORKS = ['instagram', 'tiktok', 'youtube', 'x'] as const;

/** A network connected through a hosted sign-in page. */
export type HostedNetwork = (typeof HOSTED_NETWORKS)[number];

/**
 * Checks a value into a {@link HostedNetwork}.
 *
 * @param value The value, such as a social's network or a return's `network` parameter.
 * @returns Whether it names one of {@link HOSTED_NETWORKS}.
 */
export function isHostedNetwork(value: unknown): value is HostedNetwork {
  return oneOf(HOSTED_NETWORKS)(value);
}

/**
 * A place a project's agent posts to, such as one Discord channel or one Instagram account.
 *
 * It belongs to the one project it was connected in: that project lists it and its agent posts to
 * it, and every other project has its own, none until one is connected there. Its credential never
 * leaves the control plane: the page sees what the social is called and where it opens.
 */
export interface Social {
  /** Its identifier. */
  id: string;
  /** Its network, by the catalog's identifier (`socials` in `catalog.json`), such as `discord`. */
  network: string;
  /** The person's name for it, else its server's name, else the webhook's name in Discord, else the account's handle. */
  name: string;
  /** How it was connected. */
  via: SocialWay;
  /**
   * The server its channel is in, where Discord's page named it; `null` for a pasted webhook and an
   * account of a {@link HostedNetwork}, and absent from a control plane that did not read it yet.
   */
  server?: string | null;
  /**
   * The account it posts as on a {@link HostedNetwork}, as the network shows it (with or without
   * its `@`); `null` for a Discord channel or an account whose handle is not known, and absent from
   * a control plane from before those networks.
   */
  handle?: string | null;
  /**
   * Whether the network no longer takes posts from it until the person signs in again (a hosted
   * network's sign-in expired or was revoked); absent, as `false`, from an older control plane.
   */
  needs_reconnect?: boolean;
  /** The page that opens the channel or the account on its network, or `null` where that is not known. */
  url: string | null;
  /** When it was connected, as an ISO 8601 timestamp. */
  connected_at: string;
  /** When an agent last posted to it, as an ISO 8601 timestamp, or `null` before the first post. */
  last_posted_at: string | null;
}

/** What a test post came to. */
export interface SocialTest {
  /** The social, as it stands after the post. */
  social: Social;
  /** The test message's page in Discord, or `null` where Discord did not say the channel's server. */
  url: string | null;
}

/**
 * How a social of another project of the person's is added to this one: copied as it is (a Discord
 * channel), or signed in to again on the network's page for this project (an account of a
 * {@link HostedNetwork}, whose sign-in is its own project's).
 */
const OFFER_WAYS = ['copy', 'sign-in'] as const;

/** How a {@link SocialOffer} is added. */
export type OfferWay = (typeof OFFER_WAYS)[number];

/**
 * A social the person connected in another of their projects, offered to one that has none like it.
 *
 * It carries what a project's own list shows of a social, never its credential or where it opens.
 */
export interface SocialOffer {
  /** The social's identifier in the project it was connected in, by which it is added. */
  id: string;
  /** Its network, by the catalog's identifier, such as `discord`. */
  network: string;
  /** The person's name for it there. */
  name: string;
  /** How it was connected there. */
  via: SocialWay;
  /** The server its channel is in, where Discord's page named it, else `null`. */
  server: string | null;
  /** The account's handle on a {@link HostedNetwork}, without its `@`, else `null`. */
  handle: string | null;
  /** How it is added here. */
  way: OfferWay;
}

/** A project's socials once some of the person's other projects' were added to it. */
export interface SocialsAdded {
  /** The project's socials, oldest first. */
  socials: Social[];
  /** The identifiers in this project of those added, or of those it had already. */
  added: string[];
}

/** The most socials a project connects. */
export const MAX_SOCIALS = 20;

/** The longest name a social takes, in characters. */
export const SOCIAL_NAME_LIMIT = 80;

/**
 * The ad platforms a project's agent can read and manage campaigns on, by the catalog's identifier
 * (`ads` in `catalog.json`). Each is connected through the hosted page of the ads service the
 * control plane uses (Pipeboard, {@link AdWay}) in a tab of its own, after which the page asks the
 * control plane to read what they connected ({@link ControlPlane.syncAds}).
 */
export const AD_PLATFORMS = ['meta', 'google'] as const;

/** One ad platform. */
export type AdPlatform = (typeof AD_PLATFORMS)[number];

/**
 * Checks a value into an {@link AdPlatform}.
 *
 * @param value The value, such as an ad account's platform or a return's `platform` parameter.
 * @returns Whether it names one of {@link AD_PLATFORMS}.
 */
export function isAdPlatform(value: unknown): value is AdPlatform {
  return oneOf(AD_PLATFORMS)(value);
}

/** The ways an ad platform can be connected: through Pipeboard's hosted sign-in page. */
const AD_WAYS = ['pipeboard'] as const;

/** One way an ad platform can be connected. */
export type AdWay = (typeof AD_WAYS)[number];

/**
 * An ad account a project's agent reads and manages campaigns on, such as one Meta ad account or
 * one Google Ads customer.
 *
 * It belongs to the one project it was connected in, apart from that project's socials: the agent
 * never posts to it, and its sign-in never leaves the ads service. Spend on it is billed by the
 * platform to the person's own account there.
 */
export interface AdAccount {
  /** Its identifier. */
  id: string;
  /** Its platform. */
  platform: AdPlatform;
  /** The account's identifier on its platform, such as `act_1234` on Meta or a Google Ads customer id. */
  external_id: string;
  /** Its name on the platform, or the empty string where the platform names none. */
  name: string;
  /** The currency its figures are in, as an ISO 4217 code, or the empty string where it is not known. */
  currency: string;
  /** How it was connected. */
  via: AdWay;
  /** Whether the platform no longer lets the ads service reach it until the person signs in again. */
  needs_reconnect: boolean;
  /** When it was connected, as an ISO 8601 timestamp. */
  connected_at: string;
}

/** The most ad accounts a project connects. */
export const MAX_AD_ACCOUNTS = 20;

/** What a connector is for. */
const CONNECTOR_KINDS = ['generation', 'repository', 'search', 'tools', 'license', 'mcp'] as const;

/** One kind of connector. */
export type ConnectorKind = (typeof CONNECTOR_KINDS)[number];

/** Whether the agent can use a connector: it can, it could once the person connects it, or it is off here. */
const CONNECTOR_STATES = ['connected', 'available', 'off'] as const;

/** One state of a connector. */
export type ConnectorState = (typeof CONNECTOR_STATES)[number];

/** A service the project's agent can use, or could once the person connects it. */
export interface Connector {
  /** The connector's identifier. */
  id: string;
  /** Its name, such as "GitHub". */
  name: string;
  /** What it is for. */
  kind: ConnectorKind;
  /** Whether the agent can use it. */
  state: ConnectorState;
  /** What it gives the agent, or what connecting it takes, in a line. */
  detail: string;
}

/** A subagent this project's agent can hand work to. */
export interface AgentInfo {
  /** Its identifier, which an `agent` event's `name` carries. */
  name: string;
  /** What the page calls it, such as "Research agent". */
  title: string;
  /** When the agent hands work to it. */
  description: string;
}

/** A skill this project's agent reads when the work calls for it. */
export interface SkillInfo {
  /** Its name. */
  name: string;
  /** What it teaches, in a sentence or two. */
  description: string;
}

/** What a project's agent works with, beside its engines and its repository. */
export interface Environment {
  /** The services it can use, or could. */
  connectors: Connector[];
  /** The subagents it can hand work to. */
  agents: AgentInfo[];
  /** The skills it reads. */
  skills: SkillInfo[];
}

/** A loop the person may run the agent on, as the control plane offers it. */
export interface AgentLoopOption {
  /** The value the `agent_loop` setting keeps. */
  value: string;
  /** What the page calls it, such as "Claude Code". */
  label: string;
  /** One line on what running on it means. */
  help: string;
}

/** A model the person may run the agent on, as the control plane offers it. */
export interface AgentModel {
  /** The model as its provider names it, such as `claude-sonnet-5-5` or `deepseek/deepseek-v4.1-flash`. */
  id: string;
  /** Who serves it, by the catalog's provider identifier. */
  provider: string;
  /** What the page calls it. */
  label: string;
  /** How many tokens it reads at once. */
  context: number;
  /** What it costs, in US dollars per million tokens read and written. */
  price: { input: number; output: number };
  /** What it can do, in the control plane's words (`tools`, `images`, `thinking`, and the rest). */
  can: string[];
  /** The loops that run it, by the values of the `agent_loop` setting. */
  loops: string[];
  /** Whether the catalog features it, which Settings offers first. */
  featured: boolean;
  /** Whether it opens with a plan or added credits, so the account cannot choose it now. */
  locked?: boolean;
}

/**
 * What the person may run the agent on: the loops the deployment allows, and the models of the
 * providers it has a key for, featured first, then the rest by provider and name.
 */
export interface AgentModels {
  /** The loops, in the order they are offered. */
  loops: AgentLoopOption[];
  /** The loop a turn runs on where the person's choice is not allowed. */
  default_loop: string;
  /** The model a turn runs on where the person names none, or none that fits its loop. */
  default_model: string;
  /** The models. */
  models: AgentModel[];
  /** The line that says what opens the locked models, or `""` where none is locked. */
  locked_note?: string;
}

/** One model a video or a picture can be made with, as Settings lists it. */
export interface MediaModel {
  /** What the account's setting keeps: a preset's name, or the model's id at the control plane. */
  id: string;
  /** What the page calls it. */
  name: string;
  /** The lab that makes it, or `""` where not known. */
  by: string;
  /** A few words on what sets it apart, mostly `""`. */
  note: string;
  /** Whether it is among the ones shown first. */
  featured: boolean;
}

/** The models that make one kind of media. */
export interface MediaList {
  /** The id of the model used while the person has chosen none. */
  default: string;
  /** The models, the featured first, then the rest, newest first. */
  models: MediaModel[];
}

/** The models that make videos and those that make pictures. */
export interface MediaModels {
  /** For videos. */
  video: MediaList;
  /** For pictures. */
  image: MediaList;
}

/**
 * The operations the studio performs, whatever answers them.
 *
 * Each rejects with an {@link ApiError}.
 */
export interface ControlPlane {
  /** Reads what the control plane can do right now; the one call that needs no sign-in. */
  health(): Promise<Health>;
  /** Reads the signed-in account. */
  me(): Promise<Me>;
  /**
   * Changes the person's name, the limits of their turns, and their settings, and returns the
   * account; rejects with status 400 for a limit that is not positive or is over the deployment's
   * ceiling, and for a setting or a value the catalog does not offer.
   */
  updateMe(changes: AccountChanges): Promise<Me>;
  /**
   * Reads the loops and models the person may run the agent on; rejects with status 404 from a
   * control plane that offers no choice of them.
   */
  agentModels(): Promise<AgentModels>;
  /**
   * Reads the models videos and pictures can be made with; rejects with status 404 from a control
   * plane that offers no choice of them.
   */
  mediaModels(): Promise<MediaModels>;
  /** Mints a fresh link that opens a running session's desktop, or the picture `stream` names. */
  sessionLink(id: string, stream?: string): Promise<string>;
  /** Stops a session. */
  stopSession(id: string): Promise<Session>;
  /** Lists the account's API keys. */
  listApiKeys(): Promise<ApiKey[]>;
  /** Creates an API key and returns its secret once. */
  createApiKey(name: string): Promise<CreatedKey>;
  /** Revokes an API key. */
  revokeApiKey(id: string): Promise<void>;
  /**
   * Reads what is on offer, as the public pricing page reads it, with the account's fields: its
   * plan marked, when a switch would take effect, and whether a promotion is open to it.
   */
  offers(): Promise<Offers>;
  /**
   * Starts a checkout for a plan or a top-up and returns the page to send the browser to; rejects
   * with 409 for a plan on an account that has one, or a top-up on one that has none, 412 where the
   * offer the page showed (its version or its promotion) is no longer the one on sale, and 503
   * where payments are not switched on.
   */
  checkout(order: CheckoutOrder): Promise<string>;
  /**
   * Returns the page that confirms a change to another plan or interval, or, where a change is
   * already scheduled, the page that manages the plan; rejects with 409 without a plan.
   */
  changePlan(plan: string, interval: BillingInterval): Promise<PlanChangeAnswer>;
  /** Returns the page where the person manages their plan: payment method, invoices, canceling. */
  billingPortal(): Promise<string>;
  /**
   * Settles what was just paid, the checkout `sessionId` names where it is given, and returns the
   * account as it stands after; safe to call again.
   */
  syncBilling(sessionId?: string): Promise<Me>;
  /**
   * Records that the person agreed to the version of Epic's license for Unreal Engine their page
   * showed, and returns the license as the account now stands with it; rejects with 409 where that
   * version is no longer the current one.
   */
  acceptUnrealLicense(version: string): Promise<UnrealLicense>;
  /**
   * Reports how the person found the product and returns where the account stands with the
   * question; rejects with status 404 from a control plane that keeps no answer.
   */
  reportSource(report: SourceReport): Promise<AccountSource>;
  /**
   * Checks the person's Anthropic key and keeps it sealed; rejects with 400 where Anthropic
   * refuses it. The key is never returned, only its ending.
   */
  setAnthropicKey(key: string): Promise<OwnKey>;
  /** Forgets the person's Anthropic key. */
  removeAnthropicKey(): Promise<void>;
  /**
   * Starts connecting the person's ChatGPT plan and returns OpenAI's sign-in page, to open in a new
   * tab; rejects with 403 or 404 where the account may not connect one.
   */
  startChatGPTSignIn(): Promise<string>;
  /**
   * Finishes connecting the person's ChatGPT plan from the address OpenAI sent the browser back to,
   * as the person pasted it, and returns the plan as the account now stands with it; rejects with
   * 400 for an address that is not that answer or is too old, 409 where the plan was not allowed
   * for this app, 429 after too many tries, and 502 where OpenAI could not be reached.
   */
  finishChatGPTSignIn(address: string): Promise<ChatGPTPlan>;
  /** Disconnects the person's ChatGPT plan. */
  disconnectChatGPT(): Promise<void>;
  /** Lists the account's secrets by name, without their values. */
  listSecrets(): Promise<Secret[]>;
  /**
   * Keeps a secret, or replaces the value of one by that name; rejects with 422 for a name outside
   * {@link SECRET_NAME} or a value outside 1 to {@link SECRET_VALUE_BYTES} bytes, and with 409 for a
   * name the control plane keeps for itself or a secret past {@link SECRETS_PER_ACCOUNT}.
   */
  setSecret(name: string, value: string): Promise<Secret>;
  /** Forgets a secret. */
  removeSecret(name: string): Promise<void>;
  /**
   * Reads the account's memory: its switch, preferences, notes, skills, and limits; rejects with
   * 404 from a control plane without memory.
   */
  memory(): Promise<AccountMemory>;
  /**
   * Turns memory on or off for the account, or changes its preferences, and returns both; rejects
   * with 400 for preferences past their limit or that look like a secret, and 503 where the
   * control plane's database does not hold memory yet.
   */
  setMemorySettings(changes: Partial<MemorySettings>): Promise<MemorySettings>;
  /**
   * Adds a note: the person's, or, with `source`, one the agent proposed in a project and the person
   * accepted; rejects with 400 for a text out of bounds or that looks like a secret, and 409 at the
   * account's limit of notes.
   */
  addMemory(kind: MemoryKind, text: string, source?: MemorySource): Promise<Memory>;
  /** Changes a note's kind or text; rejects as {@link ControlPlane.addMemory} does, and 404 for one gone. */
  changeMemory(id: string, changes: MemoryChanges): Promise<Memory>;
  /** Forgets a note. */
  forgetMemory(id: string): Promise<void>;
  /**
   * Corrects a note by what the person says of it, in their words, and returns the change that made:
   * the note rewritten or forgotten, with it as it was; rejects with 402 out of credits, 404 for a
   * note gone, and 502 where the comment could not be applied.
   */
  commentMemory(id: string, comment: string): Promise<MemoryChange>;
  /** Forgets every note; the preferences and skills stay. */
  forgetAllMemories(): Promise<void>;
  /** Reads a skill, body and all; rejects with 404 for none of that name. */
  readSkill(name: string): Promise<Skill>;
  /**
   * Saves a skill under its name, in place of one of that name; rejects with 400 for a name or a
   * field out of bounds, and 409 at the account's limit of skills or for a name a deployed skill has.
   */
  saveSkill(name: string, fields: SkillFields): Promise<Skill>;
  /** Deletes a skill. */
  deleteSkill(name: string): Promise<void>;
  /** Reads everything the account's memory holds, for the person to download. */
  exportMemory(): Promise<MemoryExport>;
  /** Lists the account's projects, most recently updated first. */
  listProjects(): Promise<Project[]>;
  /** Creates a project. */
  createProject(project: NewProject): Promise<Project>;
  /** Reads one project. */
  getProject(id: string): Promise<Project>;
  /**
   * Clears what a project asks of its person, once they look at it, and returns it so. It tells the
   * control plane the browser's time zone, by which work done while they are away is timed.
   */
  markSeen(id: string): Promise<Project>;
  /** Changes a project's name, pin, library sections, permissions, or use of the account's memory. */
  updateProject(id: string, changes: ProjectChanges): Promise<Project>;
  /** Deletes a project. */
  deleteProject(id: string): Promise<void>;
  /** Lists a project's engines. */
  listEngines(projectId: string): Promise<Session[]>;
  /** Starts an engine in a project; the call can take around ten seconds. */
  startEngine(projectId: string, request: LaunchRequest): Promise<Session>;
  /** Lists the Unreal projects in a running Unreal engine's workspace. */
  unrealProjects(projectId: string, engineId: string): Promise<UnrealProject[]>;
  /**
   * Reads when a running engine stops for want of use, or restarts at the longest a machine runs.
   * It mints no link and is not use of the machine, so it can be read on an interval.
   */
  engineClock(projectId: string, engineId: string): Promise<EngineClock>;
  /** Counts as use of a running engine, so its idle stop starts over, and reads its clock again. */
  keepEngine(projectId: string, engineId: string): Promise<EngineClock>;
  /** Reads a project's events after a cursor, and whether a turn is running. */
  listEvents(projectId: string, after: number): Promise<EventPage>;
  /**
   * Reads the end of a project's log, from where the oldest turn in it started, or with `before`
   * the page of events before that one, which is empty once the log's start is reached; and
   * whether a turn is running.
   */
  listEventsBefore(projectId: string, before: number | null): Promise<EventPage>;
  /**
   * Sends the person's message, which starts a turn, or, while one runs, is queued under it to be
   * read as `priority` says. With `ui`, the message locks in an interactive card with its state,
   * which is refused with 409 while a turn runs; with `attachments`, it attaches those entries of
   * the library, which {@link ControlPlane.attach} made of the person's files, queued or not; with
   * `screen`, it says where in the movie on the Screen the person is as they send it.
   */
  sendMessage(
    projectId: string,
    text: string,
    ui?: UiLock,
    priority?: MessagePriority,
    attachments?: readonly string[],
    screen?: ScreenPointer,
  ): Promise<SentMessage>;
  /**
   * Assembles and prices a take of a take card as the person is editing it, writing nothing and
   * spending nothing (`POST /v1/projects/{id}/takes/preview`).
   *
   * @param projectId The project.
   * @param uiId The take card the take is on.
   * @param take The take as it stands on the card.
   * @returns The exact prompt and the price, or what keeps the take from being made.
   */
  previewTake(projectId: string, uiId: string, take: TakeFields): Promise<TakePreview>;
  /**
   * Keeps a file the person attaches to a message as a library entry of its own, under Attachments.
   *
   * @param projectId The project.
   * @param file The file.
   * @param progress Told how much of the file has been sent, from 0 to 1, as it goes.
   * @param signal Cancels the upload; the call then rejects and no entry is made.
   * @returns The entry the file became.
   */
  attach(projectId: string, file: File, progress?: (fraction: number) => void, signal?: AbortSignal): Promise<Asset>;
  /** Stops the running turn. */
  stopTurn(projectId: string): Promise<void>;
  /**
   * Has the agent's worker start ahead of a message, so the message waits on no worker starting.
   * The control plane starts one at most once a minute per person, so calling it often is harmless.
   */
  warmAgent(projectId: string): Promise<void>;
  /**
   * Answers an approval the running turn waits on.
   *
   * @returns Whether the answer was recorded; `false` for an approval that had already ended.
   */
  approve(projectId: string, approvalId: string, decision: ApprovalDecision): Promise<boolean>;
  /** Reads what a project's agent works with: its connectors, subagents, and skills. */
  environment(projectId: string): Promise<Environment>;
  /** Reads a project's library. */
  getLibrary(projectId: string): Promise<Library>;
  /**
   * Signs an address to one of a project's files afresh, for a link the person follows: the
   * addresses a reading of the log or the library returned expire, and one held since may have.
   *
   * @param projectId The project.
   * @param url The address the page holds for the file.
   * @returns An address to the same file, signed now.
   * @throws ApiError With status 404 when the address names no file of the project, or the file is gone.
   */
  freshLink(projectId: string, url: string): Promise<string>;
  /**
   * Signs the small picture of one of a project's files, named by an address the page holds alone,
   * such as one the agent wrote in a reply: a video shown by it then has its opening frame to show
   * before it plays.
   *
   * @param projectId The project.
   * @param url The address the page holds for the file.
   * @returns An address to its picture, signed now, or `null` where it has none.
   * @throws ApiError With status 404 when the address names no file of the project.
   */
  pictureLink(projectId: string, url: string): Promise<string | null>;
  /**
   * Reads what was sent to the model for the call that made one of a project's files: its
   * references, signed now, its prompt, and its settings.
   *
   * @param projectId The project.
   * @param id The file's {@link Media.made_with}.
   * @returns The record, read leniently ({@link readMadeWith}).
   * @throws ApiError With status 404 when the project holds no such record.
   */
  madeWith(projectId: string, id: string): Promise<MadeWith>;
  /** Adds an asset to a project's library. */
  createAsset(projectId: string, asset: NewAsset): Promise<Asset>;
  /** Uploads a media file to an asset. */
  uploadMedia(projectId: string, assetId: string, file: File): Promise<Asset>;
  /** Deletes an asset. */
  deleteAsset(projectId: string, assetId: string): Promise<void>;
  /**
   * Sets whether a project is built from an asset (`PATCH .../library/{aid}` with `status`), which
   * the control plane writes into its metadata.
   *
   * @param projectId The project.
   * @param assetId The asset.
   * @param status Its status.
   * @returns The asset as it now is.
   */
  setAssetStatus(projectId: string, assetId: string, status: AssetStatus): Promise<Asset>;
  /**
   * Reads a page of the ready-made shelf: free pieces anyone may add to a project.
   *
   * @param query What to search for, and which page.
   * @returns The page, with every pack; no pieces and no packs while nothing is published.
   */
  catalog(query: ReadyMadeQuery): Promise<ReadyMadePage>;
  /**
   * Adds a piece of the ready-made shelf to a project's library, as one entry of its picture and
   * its file; adding the same piece again answers the same entry. It costs nothing.
   *
   * @param projectId The project.
   * @param id The piece.
   * @param place Whether to also put it in the world of a Three.js game, near the start.
   * @returns The entry, and the thing it became in the game where it was placed.
   * @throws ApiError With status 404 for a piece the shelf lacks or a project not the person's.
   */
  addFromCatalog(projectId: string, id: string, place: boolean): Promise<ReadyMadeAdded>;
  /** Reads the person's GitHub connection. */
  github(): Promise<GitHubStatus>;
  /** Starts connecting GitHub and returns GitHub's authorization page, which returns to `returnTo`. */
  connectGitHub(returnTo: string): Promise<string>;
  /**
   * Returns the GitHub App's installation page, where the person installs it on an account or
   * organization, or asks its owners to, returning to `returnTo`.
   */
  installGitHub(returnTo: string): Promise<string>;
  /** Lists the repositories of the GitHub App's installations the person reaches. */
  githubRepos(): Promise<GitHubRepo[]>;
  /** Disconnects GitHub. */
  disconnectGitHub(): Promise<void>;
  /**
   * Adds a repository to a project's, last; one already linked changes nothing, and the control
   * plane refuses one past {@link MAX_REPOS}.
   */
  linkRepo(projectId: string, link: RepoLink): Promise<Project>;
  /** Unlinks one repository from a project, `owner/name`, or every one where none is named. */
  unlinkRepo(projectId: string, repo?: string): Promise<Project>;
  /** Reads the person's Epic connection, and whether Epic's registry lets it pull the editor. */
  epic(): Promise<EpicStatus>;
  /** Starts connecting Epic and returns GitHub's authorization page, which returns to `returnTo`. */
  connectEpic(returnTo: string): Promise<string>;
  /** Disconnects Epic. */
  disconnectEpic(): Promise<void>;
  /** Lists a project's socials, oldest first. Every route of a project's socials rejects with 404 for a project not the person's. */
  socials(projectId: string): Promise<Social[]>;
  /**
   * Connects in a project the Discord channel of a webhook the person made, under `name` where they
   * gave one, else the webhook's own. Rejects with 400 for an address that is not a Discord
   * webhook's, 404 where Discord does not know it, 409 where it is connected in the project already
   * or the project has {@link MAX_SOCIALS}, 502 where Discord did not answer, and 503 where socials
   * are off.
   */
  connectDiscordWebhook(projectId: string, url: string, name?: string): Promise<Social>;
  /**
   * Returns Discord's page where the person picks a server and a channel for a project, which comes
   * back to `returnTo` with `?social=connected&social_id=` and the new social's identifier, or
   * `?social=failed`. Rejects with 409 where the project has {@link MAX_SOCIALS}, and 503 where the
   * control plane has no Discord application.
   */
  connectDiscord(projectId: string, returnTo: string): Promise<string>;
  /**
   * Returns the hosted sign-in page that connects in a project an account of a
   * {@link HostedNetwork}, which comes back to `returnTo` with `?social=returned&network=` and the
   * network, whatever the person did there. Rejects with 409 where the deployment has no room for
   * another connection or the project has {@link MAX_SOCIALS}, and 503 where the network is not
   * configured.
   */
  connectHostedSocial(projectId: string, network: HostedNetwork, returnTo: string): Promise<string>;
  /**
   * Reads again from the hosted networks the accounts connected in a project, adding those signed
   * in to since, marking those that need signing in again, and answers the project's socials,
   * oldest first, as {@link ControlPlane.socials} does.
   */
  syncSocials(projectId: string): Promise<Social[]>;
  /**
   * Lists the socials the person connected in their other projects that a project has none like,
   * each once, newest first; none that cannot work there.
   */
  socialsElsewhere(projectId: string): Promise<SocialOffer[]>;
  /**
   * Adds to a project Discord channels the person connected in their other projects, by the
   * identifiers {@link ControlPlane.socialsElsewhere} listed them by, all of them or none. One the
   * project has already is answered as added. Rejects with 404 for an identifier that is none of the
   * person's socials, and 409 for an account of a {@link HostedNetwork}, which is signed in to for
   * each project, or past {@link MAX_SOCIALS}.
   */
  addSocialsFromElsewhere(projectId: string, ids: readonly string[]): Promise<SocialsAdded>;
  /**
   * Renames one of a project's socials; rejects with 400 for an empty name or one over
   * {@link SOCIAL_NAME_LIMIT} characters, and 404 for a social of another project.
   */
  renameSocial(projectId: string, id: string, name: string): Promise<Social>;
  /**
   * Posts one line to one of a project's Discord socials saying it is connected. Rejects with 400
   * for an account of a {@link HostedNetwork}, which takes no test post, 404 for a social of another
   * project, 409 where Discord no longer takes its webhook (deleted in the
   * channel), and 502 where Discord did not answer.
   */
  testSocial(projectId: string, id: string): Promise<SocialTest>;
  /**
   * Disconnects one of a project's socials, deleting on Discord a webhook that Discord's page made
   * for it. Rejects with 404 for a social of another project.
   */
  disconnectSocial(projectId: string, id: string): Promise<void>;
  /**
   * Lists a project's ad accounts, oldest first. Every route of a project's ad accounts rejects
   * with 404 for a project not the person's.
   */
  ads(projectId: string): Promise<AdAccount[]>;
  /**
   * Returns the ads service's hosted page that connects in a project the person's accounts on an
   * {@link AdPlatform}. The ads service is asked to come back to `returnTo` with
   * `?ads=returned&platform=` and the platform, and may not. Rejects with 409 where the project has
   * {@link MAX_AD_ACCOUNTS}, and 503 where the ads service is not configured or ads are not for the account.
   */
  connectAd(projectId: string, platform: AdPlatform, returnTo: string): Promise<string>;
  /**
   * Reads again from the ads service the ad accounts connected in a project, adding those signed in
   * to since, dropping those gone, and marking those that need signing in again, and answers the
   * project's ad accounts, oldest first, as {@link ControlPlane.ads} does.
   *
   * @param platform The platform the person just connected, which alone is asked and whose forgotten
   *   accounts come back; without one, the platforms the project has accounts of are asked.
   */
  syncAds(projectId: string, platform?: AdPlatform): Promise<AdAccount[]>;
  /**
   * Forgets one of a project's ad accounts, until its platform is connected again. Rejects with 404
   * for an ad account of another project.
   */
  disconnectAd(projectId: string, id: string): Promise<void>;
  /** Reads a project's ads plan, or `null` where none is set. */
  adsPlan(projectId: string): Promise<AdsPlan | null>;
  /** Sets a project's ads plan. Rejects with 400 and a sentence naming the field out of range. */
  saveAdsPlan(projectId: string, plan: AdsPlanFields): Promise<AdsPlan>;
  /** Reads a project's ads at a glance: the plan, the figures last read, and the newest decisions. */
  adsOverview(projectId: string): Promise<AdsOverview>;
  /**
   * Reads the scheduled tasks and newest runs of one project, or of the whole account for `null`.
   * Rejects with status 404 from a control plane from before them, and 503 where the database is not
   * ready for them.
   */
  schedule(projectId: string | null): Promise<Schedule>;
  /** Reads a task's runs, newest first and 30 at a time, those due before `before` where it is given. */
  scheduleRuns(taskId: string, before?: string): Promise<RunPage>;
  /** Makes a task in a project; rejects with 400 naming what is wrong, and 409 at the cap. */
  createScheduled(projectId: string, fields: TaskFields): Promise<Task>;
  /** Changes a task, or pauses or resumes it. */
  updateScheduled(taskId: string, changes: TaskFields): Promise<Task>;
  /** Makes a task due now. */
  runScheduled(taskId: string): Promise<Task>;
  /** Removes a task and its runs. */
  deleteScheduled(taskId: string): Promise<void>;
  /** Reads at most `limit` (up to 50) of a project's ads decisions, newest first, those older than the one named `before`. */
  adsDecisions(projectId: string, before: string | undefined, limit: number): Promise<AdsDecisionPage>;
  /** Tells the control plane, and through it the agent, what became of an app in the person's tab. */
  browserState(projectId: string, app: string, state: BrowserState, error?: string): Promise<void>;
  /**
   * Takes one of the agent's requests for this page to answer, so that two pages on one project
   * never both carry it out.
   *
   * @returns Whether the request is this page's: `false` once another page took it.
   */
  browserClaim(projectId: string, request: string, client: string): Promise<boolean>;
  /** Answers a request this page took. */
  browserResult(projectId: string, request: string, client: string, result: BrowserResult): Promise<void>;
  /**
   * Stores a file of an app in the person's tab with the project, in place of one of that name.
   *
   * @param signal Ends the upload, in place of the limit an upload has otherwise.
   */
  browserPutFile(projectId: string, app: string, name: string, file: Blob, signal?: AbortSignal): Promise<void>;
  /**
   * Reads a file stored with `browserPutFile`.
   *
   * @returns The file, or `null` where no file of that name is stored.
   */
  browserReadFile(projectId: string, app: string, name: string): Promise<ArrayBuffer | null>;
  /** Reads a project's Three.js game: its manifest, with links signed anew, and the control plane's clock. */
  getGame(projectId: string): Promise<GameRead>;
  /**
   * Makes a link that plays the project's game for anyone, or answers the one there is. An Unreal
   * project's link plays its newest publish for the browser.
   */
  shareGame(projectId: string): Promise<GameShare>;
  /** Stops the project's link, a game's or an Unreal project's, which then plays nothing; sharing again makes a new one. */
  stopSharingGame(projectId: string): Promise<void>;
  /** Reads whether a published page of the project is private or public, by the page's name. */
  readPageShare(projectId: string, name: string): Promise<PageShare>;
  /** Makes a link that opens the page for anyone, or answers the one there is. */
  sharePage(projectId: string, name: string): Promise<PageShare>;
  /** Makes the page private again, which ends its link; sharing it again makes a new one. */
  stopSharingPage(projectId: string, name: string): Promise<void>;
  /** Reads where an Unreal project's publish for the browser and its link stand. */
  getWeb(projectId: string): Promise<WebRead>;
  /**
   * Starts publishing an Unreal project for the browser, on its running machine, and answers as
   * {@link ControlPlane.getWeb} does; one already under way is left to run.
   *
   * @throws ApiError 409 with a sentence to show where the machine is not running.
   */
  publishWeb(projectId: string): Promise<WebRead>;
  /**
   * Opens the Unreal Editor for an Unreal project: hands its engine over from the machine without
   * the editor's picture to one with a GPU, saving first, or starts one there where none is open.
   *
   * @param tier The tier with a GPU to open it on; the control plane's first where left out.
   * @throws ApiError 409 with a sentence to show (a hand-over or a publish under way, the editor
   *   open already), 400 for a tier with no GPU, 402 for want of credits.
   */
  openUnrealEditor(projectId: string, tier?: string): Promise<UnrealEditorAnswer>;
  /**
   * Closes the Unreal Editor: hands the project's engine back to the default machine, which builds
   * without the editor's picture, saving first.
   *
   * @throws ApiError 409 with a sentence to show where the editor is not open or a hand-over is under way.
   */
  closeUnrealEditor(projectId: string): Promise<UnrealEditorAnswer>;
}

/** The status an {@link ApiError} carries when no response arrived at all. */
export const NETWORK_ERROR = 0;

/** The status of a route the control plane does not serve, or of a record it does not have. */
export const NOT_FOUND = 404;

/** The status of a request the account lacks the credits for. */
export const PAYMENT_REQUIRED = 402;

/** The status of a request refused for coming too often, as reading too many share links at once from one address. */
export const TOO_MANY_REQUESTS = 429;

/** The status of a card locked in while a turn is still running. */
export const TURN_RUNNING = 409;

/**
 * What the control plane refuses a publish or a share of an Unreal game with, as a 409, while the
 * person has not agreed to the current version of Epic's license.
 */
export const UNREAL_LICENSE_NEEDED = 'Publishing an Unreal game opens once you agree to Epic’s license.';

/**
 * Whether a request was refused for want of the person's agreement to Epic's license. The
 * control plane's sentence is compared with either apostrophe, as it may write a plain one.
 *
 * @param failure What the request rejected with.
 * @returns `true` for a 409 that says so.
 */
export function needsUnrealLicense(failure: unknown): boolean {
  return (
    failure instanceof ApiError &&
    failure.status === 409 &&
    failure.message.replaceAll('’', "'") === UNREAL_LICENSE_NEEDED.replaceAll('’', "'")
  );
}

/** A failed control plane request. */
export class ApiError extends Error {
  /** The HTTP status, or {@link NETWORK_ERROR} when the request never got an answer. */
  readonly status: number;

  /**
   * @param status The HTTP status of the failure.
   * @param message The control plane's own explanation, or one worded here.
   */
  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

/**
 * Whether a request failed because the control plane does not serve the route yet, as a control
 * plane from before the studio answers every one of the studio's routes.
 *
 * @param error What the request rejected with.
 * @returns `true` for a 404.
 */
export function isMissing(error: unknown): boolean {
  return error instanceof ApiError && error.status === NOT_FOUND;
}

/**
 * Whether a session still holds, or waits for, a workstation.
 *
 * @param session The session.
 * @returns `true` while it is queued, starting, or running.
 */
export function isActive(session: Session): boolean {
  return session.status === 'queued' || session.status === 'starting' || session.status === 'running';
}

/**
 * Builds a guard for one of a fixed set of strings.
 *
 * @param values The strings the guard accepts.
 * @returns The guard.
 */
function oneOf<T extends string>(values: readonly T[]): Guard<T> {
  return (value: unknown): value is T => values.some((candidate) => candidate === value);
}

/**
 * Checks a value into a web address.
 *
 * The browser is sent to, and shows media from, the links the control plane returns, so one that
 * is not `http` or `https` (a `javascript:` URL, say) is refused here rather than followed.
 */
const isWebUrl: Guard<string> = (value): value is string => {
  if (!isString(value) || !URL.canParse(value)) {
    return false;
  }
  const { protocol } = new URL(value);
  return protocol === 'https:' || protocol === 'http:';
};

/**
 * Widens a guard to accept a field that is absent as well.
 *
 * @param guard The guard for the field's type.
 * @returns A guard for that type or `undefined`.
 */
function optional<T>(guard: Guard<T>): Guard<T | undefined> {
  return (value: unknown): value is T | undefined => value === undefined || guard(value);
}

const isNullableString = nullable(isString);
const isNullableNumber = nullable(isNumber);
const isNullableBoolean = nullable(isBoolean);
const isStrings = arrayOf(isString);
const isNullableStrings = nullable(isStrings);

/** Checks a value into an {@link EngineStream}. */
const isEngineStream: Guard<EngineStream> = (value): value is EngineStream =>
  isRecord(value) && isString(value.name) && isWebUrl(value.url);

/** Checks a value into an {@link EngineClone}. */
const isEngineClone: Guard<EngineClone> = (value): value is EngineClone =>
  isRecord(value) && oneOf(CLONE_STATES)(value.state) && isString(value.path) && isString(value.detail);

/** Checks a value into a {@link Session}. */
const isSession: Guard<Session> = (value): value is Session =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.app) &&
  isString(value.tier) &&
  isString(value.region) &&
  oneOf(SESSION_STATUSES)(value.status) &&
  isString(value.created_at) &&
  isNullableString(value.started_at) &&
  isNullableString(value.ended_at) &&
  isNullableString(value.end_reason) &&
  isNumber(value.credits_used) &&
  isNullableNumber(value.queue_position) &&
  optional(isNullableString)(value.project_id) &&
  optional(arrayOf(isEngineStream))(value.streams) &&
  optional(isEngineClone)(value.clone) &&
  optional(isNullableString)(value.limit_at) &&
  optional(oneOf(ENGINE_PICTURES))(value.picture);

/** Checks a value into an {@link UnrealHandover}. */
const isUnrealHandover: Guard<UnrealHandover> = (value): value is UnrealHandover =>
  isRecord(value) &&
  oneOf(HANDOVER_STATES)(value.state) &&
  oneOf(ENGINE_PICTURES)(value.to) &&
  isString(value.from_engine_id) &&
  isNullableString(value.engine_id) &&
  isString(value.tier) &&
  isString(value.started) &&
  isNullableString(value.ended) &&
  isNullableString(value.error);

/** Checks a value into an {@link UnrealEditorAnswer}. */
const isUnrealEditorAnswer: Guard<UnrealEditorAnswer> = (value): value is UnrealEditorAnswer =>
  isRecord(value) && nullable(isUnrealHandover)(value.handover) && nullable(isSession)(value.engine);

/** Checks a value into an {@link EngineClock}. */
const isEngineClock: Guard<EngineClock> = (value): value is EngineClock =>
  isRecord(value) && isNullableString(value.idle_stop_at) && isNullableString(value.limit_at);

/** Checks a value into an {@link UnrealProject}. */
const isUnrealProject: Guard<UnrealProject> = (value): value is UnrealProject =>
  isRecord(value) &&
  isString(value.path) &&
  isString(value.name) &&
  isString(value.engine_association) &&
  oneOf(UNREAL_VERSIONS)(value.version) &&
  isString(value.opens) &&
  isStrings(value.cpp_modules) &&
  isStrings(value.plugins) &&
  isStrings(value.plugins_to_check) &&
  (value.lfs === null || isBoolean(value.lfs) || isString(value.lfs)) &&
  isNullableNumber(value.size_bytes);

/** Checks a value into a {@link ScreenData}. */
const isScreen: Guard<ScreenData> = (value): value is ScreenData =>
  isRecord(value) && isString(value.engine_id) && isString(value.stream);

/** Checks a value into a {@link BrowserImport}. */
const isBrowserImport: Guard<BrowserImport> = (value): value is BrowserImport =>
  isRecord(value) && isString(value.name) && isString(value.tag) && isWebUrl(value.url);

/** Checks a value into a {@link BrowserRequest}. */
const isBrowserRequest: Guard<BrowserRequest> = (value): value is BrowserRequest =>
  isRecord(value) &&
  isString(value.request) &&
  isString(value.app) &&
  oneOf(BROWSER_OPS)(value.op) &&
  optional(isString)(value.method) &&
  optional(isRecord)(value.params) &&
  optional(isString)(value.path) &&
  optional(arrayOf(isBrowserImport))(value.files);

/** Checks a value into a {@link GameFileLink}. */
const isGameFileLink: Guard<GameFileLink> = (value): value is GameFileLink =>
  isRecord(value) && isString(value.name) && isWebUrl(value.url);

/** Checks a value into a {@link GameFileEntry}: a file of the world or the scripts, linked or gone. */
const isGameFileEntry: Guard<GameFileEntry> = (value): value is GameFileEntry =>
  isRecord(value) && isString(value.name) && (value.url === null || isWebUrl(value.url));

/** A game's character as it is sent, before a facing that is absent is read as none. */
type GameCharacterReport = Omit<GameCharacterData, 'facing'> & { facing?: number };

/** Checks a value into a {@link GameCharacterReport}. */
const isGameCharacter: Guard<GameCharacterReport> = (value): value is GameCharacterReport =>
  isRecord(value) &&
  isString(value.name) &&
  oneOf(GAME_STAGES)(value.stage) &&
  nullable(isGameFileLink)(value.image) &&
  nullable(isGameFileLink)(value.model) &&
  optional(isNumber)(value.facing) &&
  isNumber(value.started) &&
  isNullableNumber(value.finished) &&
  isNullableString(value.failed);

/** Checks a value into a {@link GameWorldData}. */
const isGameWorld: Guard<GameWorldData> = (value): value is GameWorldData =>
  isRecord(value) && isRecord(value.look) && arrayOf(isRecord)(value.things);

/** Checks a value into a {@link GameScriptRef}. */
const isGameScriptRef: Guard<GameScriptRef> = (value): value is GameScriptRef =>
  isRecord(value) && isString(value.name) && isString(value.file);

/**
 * A game's manifest as it is sent, before what is absent is read as empty: no knobs, the base
 * world, no scripts, and no files, as a manifest saved before those existed, and an older revision
 * of the log, are sent.
 */
type GameReport = Omit<GameManifest, 'character' | 'tuning' | 'world' | 'scripts' | 'files'> & {
  character: GameCharacterReport | null;
  tuning?: Record<string, number>;
  world?: GameWorldData | null;
  scripts?: GameScriptRef[];
  files?: GameFileEntry[];
};

/** Checks a value into tuning knobs: names mapped to numbers. */
const isKnobs: Guard<Record<string, number>> = (value): value is Record<string, number> =>
  isRecord(value) && Object.values(value).every(isNumber);

/** Checks a value into a {@link GameReport}. */
const isGameReport: Guard<GameReport> = (value): value is GameReport =>
  isRecord(value) &&
  isNumber(value.rev) &&
  nullable(isGameCharacter)(value.character) &&
  optional(isKnobs)(value.tuning) &&
  optional(nullable(isGameWorld))(value.world) &&
  optional(arrayOf(isGameScriptRef))(value.scripts) &&
  optional(arrayOf(isGameFileEntry))(value.files);

/**
 * Reads a game's manifest as it is sent.
 *
 * @param report The manifest as sent.
 * @returns The manifest, with what it left out read as empty and a character turned by nothing
 *   where it named no facing.
 */
function toGame(report: GameReport): GameManifest {
  const { character } = report;
  return {
    rev: report.rev,
    character: character === null ? null : { ...character, facing: character.facing ?? 0 },
    tuning: report.tuning ?? {},
    world: report.world ?? null,
    scripts: report.scripts ?? [],
    files: report.files ?? [],
  };
}

/** Checks a value into the game route's answer, its manifest still as sent. */
const isGameAnswer: Guard<{ game: GameReport | null; now: number; share?: string | null }> = (
  value,
): value is { game: GameReport | null; now: number; share?: string | null } =>
  isRecord(value) && nullable(isGameReport)(value.game) && isNumber(value.now) && optional(isNullableString)(value.share);

/** Checks a value into a {@link GameShare}. */
const isGameShare: Guard<GameShare> = (value): value is GameShare =>
  isRecord(value) && isString(value.share) && isWebUrl(value.url);

/**
 * Whether a value is a public page's link: an identifier a link may carry, and its address.
 *
 * @param value The value.
 * @returns Whether the page is shown as public by it.
 */
function isPageLink(value: unknown): value is { share: string; url: string } {
  return isRecord(value) && isString(value.share) && isShareId(value.share) && isWebUrl(value.url);
}

/** Checks a value into a {@link PageShare}, public with both its halves or private with neither. */
const isPageShare: Guard<PageShare> = (value): value is PageShare =>
  isPageLink(value) || (isRecord(value) && value.share === null && value.url === null);

/** Checks a value into a {@link SharedPage}. */
const isSharedPage: Guard<SharedPage> = (value): value is SharedPage =>
  isRecord(value) && isString(value.title) && isWebUrl(value.url) && arrayOf(isUiMedia)(value.media);

/** What a share link answers, a Three.js game's manifest still as sent: `game` is `null` for an Unreal project. */
interface PlayAnswer {
  name: string;
  game: GameReport | null;
  web?: string | null;
  now: number;
}

/** Checks a value into a {@link PlayAnswer}. */
const isPlayAnswer: Guard<PlayAnswer> = (value): value is PlayAnswer =>
  isRecord(value) &&
  isString(value.name) &&
  nullable(isGameReport)(value.game) &&
  optional(isNullableString)(value.web) &&
  isNumber(value.now);

/**
 * Whether a string is an `https:` address, the only kind the play page sends its visitor on to.
 *
 * @param value The candidate.
 * @returns Whether it parses as an address under `https:`.
 */
function isHttpsUrl(value: string): boolean {
  return URL.canParse(value) && new URL(value).protocol === 'https:';
}

/** An Unreal project's publish for the browser as it is sent: what it may leave out is read as `null`. */
interface WebBuildReport {
  state: WebBuildState;
  id: string | null;
  at?: string | null;
  started?: string | null;
  error?: string | null;
}

/** Checks a value into a {@link WebBuildReport}. */
const isWebBuildReport: Guard<WebBuildReport> = (value): value is WebBuildReport =>
  isRecord(value) &&
  oneOf(WEB_BUILD_STATES)(value.state) &&
  isNullableString(value.id) &&
  optional(isNullableString)(value.at) &&
  optional(isNullableString)(value.started) &&
  optional(isNullableString)(value.error);

/** Checks a value into the link route's answer, its publish still as sent. */
const isWebAnswer: Guard<{ share: string | null; build: WebBuildReport | null; now: number }> = (
  value,
): value is { share: string | null; build: WebBuildReport | null; now: number } =>
  isRecord(value) && isNullableString(value.share) && nullable(isWebBuildReport)(value.build) && isNumber(value.now);

/**
 * Reads the link route's answer.
 *
 * @param body The response's body.
 * @returns The answer, with what a publish left out read as `null`.
 * @throws ApiError Where the body is not the route's answer.
 */
function toWebRead(body: unknown): WebRead {
  const { share, build, now } = expect(body, isWebAnswer);
  return {
    share,
    build:
      build === null
        ? null
        : { state: build.state, id: build.id, at: build.at ?? null, started: build.started ?? null, error: build.error ?? null },
    now,
  };
}

/** What a share link's identifier may be: what the control plane mints, and nothing a path could be bent by. */
const SHARE_ID = /^[A-Za-z0-9_-]{8,128}$/;

/**
 * Whether a string can be a share link's identifier, a game's or a public page's.
 *
 * @param share The candidate, as the page's address gives it.
 * @returns Whether it has the identifier's shape.
 */
export function isShareId(share: string): boolean {
  return SHARE_ID.test(share);
}

/**
 * Reads what a link shares, as anyone who opens it does: with no sign-in, writing nothing.
 *
 * The public reads stand apart from {@link createControlPlane}, whose every route but the health
 * check is signed, so that the pages a link opens carry none of the studio's client or its sign-in.
 *
 * @param address The route's address.
 * @param guard Checks the route's answer.
 * @returns The answer, or `null` for a link that is unknown or no longer shared (a 404).
 * @throws ApiError Where the control plane could not be reached or answered with anything else:
 *   {@link TOO_MANY_REQUESTS} where this address read too many links in a short while, which is not
 *   a dead link.
 */
async function readPublic<T>(address: string, guard: Guard<T>): Promise<T | null> {
  let response: Response;
  try {
    response = await fetch(address, {
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(NETWORK_ERROR, UNREACHABLE);
  }
  if (response.status === NOT_FOUND) {
    return null;
  }
  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, refusalText(payload) ?? `The request failed with status ${response.status}.`);
  }
  return expect(payload, guard);
}

/**
 * Reads a shared game through its link's route (`GET /v1/play/{share}`, {@link readPublic}).
 *
 * @param baseUrl The control plane's base URL.
 * @param share The link's identifier.
 * @returns The game, or `null` for a link that is unknown or no longer shared. A game never
 *   changed comes as a manifest at revision 0, which plays the base world. An Unreal project comes
 *   as the address of its page, which only an `https:` address is taken as, and `null` while
 *   none is live.
 * @throws ApiError As {@link readPublic} does.
 */
export async function readPlayedGame(baseUrl: string, share: string): Promise<PlayedGame | PlayedWeb | null> {
  if (!isShareId(share)) {
    return null;
  }
  const answer = await readPublic(`${baseUrl}/v1/play/${encodeURIComponent(share)}`, isPlayAnswer);
  if (answer === null) {
    return null;
  }
  if (answer.game !== null) {
    return { kind: 'game', name: answer.name, game: toGame(answer.game), now: answer.now };
  }
  const web = answer.web ?? null;
  return { kind: 'web', name: answer.name, web: web !== null && isHttpsUrl(web) ? web : null, now: answer.now };
}

/**
 * Reads a public page through its link's route (`GET /v1/page/{share}`, {@link readPublic}).
 *
 * @param baseUrl The control plane's base URL.
 * @param share The link's identifier.
 * @returns The page as it was last published, or `null` for a link that is unknown or no longer
 *   shared.
 * @throws ApiError As {@link readPublic} does.
 */
export async function readSharedPage(baseUrl: string, share: string): Promise<SharedPage | null> {
  return isShareId(share) ? readPublic(`${baseUrl}/v1/page/${encodeURIComponent(share)}`, isSharedPage) : null;
}

/** Checks a value into an {@link ApiKey}. */
const isApiKey: Guard<ApiKey> = (value): value is ApiKey =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.prefix) &&
  isString(value.created_at) &&
  isNullableString(value.last_used_at);

/** Checks a value into a {@link Secret}. */
const isSecret: Guard<Secret> = (value): value is Secret =>
  isRecord(value) && isString(value.name) && isString(value.updated_at);

/** Checks a value into the credits an hour of each tier. */
const isRates: Guard<Record<string, number>> = (value): value is Record<string, number> =>
  isRecord(value) && Object.values(value).every(isNumber);

/**
 * The health report as it is sent: only `ok` is certain, the rest depend on the control plane's
 * age. A field that is absent or `null` is not reported, so a {@link Health} is a report too, as
 * the studio keeps one between visits (`studio/lastKnown.ts`).
 */
interface HealthReport {
  /** Whether the control plane is up. */
  ok: boolean;
  /** Whether the agent can run. */
  agent?: boolean | null;
  /** Whether GitHub can be connected. */
  github?: boolean | null;
  /** Whether Epic can be connected. */
  epic?: boolean | null;
  /** Whether media can be generated. */
  generation?: boolean | null;
  /** Whether it can sell credits. */
  billing?: boolean | null;
  /** Whether it runs scheduled tasks. */
  schedule?: boolean | null;
  /** The largest file the library takes, in bytes. */
  media_limit_bytes?: number | null;
  /** The identifiers of the tiers that can be started right now. */
  tiers?: string[] | null;
  /** Credits an hour by tier. */
  rates?: Record<string, number> | null;
  /** The ways each social network can be connected, by network, ways this page does not know among them. */
  socials?: Record<string, unknown[]> | null;
  /** The ways each ad platform can be connected, by platform, ways this page does not know among them. */
  ads?: Record<string, unknown[]> | null;
  /** What a signed-out visitor's first prompt is offered. */
  guest?: GuestOffer | null;
  /** What Moody's own connector does, groups of a shape this page does not know among them. */
  moody?: unknown[] | null;
}

/** Checks a value into a list of anything yet. */
const isList: Guard<unknown[]> = (value): value is unknown[] => Array.isArray(value);

/** Checks a value into a {@link MoodyGroup}. */
const isMoodyGroup: Guard<MoodyGroup> = (value): value is MoodyGroup =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.detail) &&
  Array.isArray(value.models) &&
  value.models.every(isString);

/** Checks a value into a {@link GuestOffer}. */
const isGuestOffer: Guard<GuestOffer> = (value): value is GuestOffer =>
  isRecord(value) && isBoolean(value.open) && isString(value.turnstile_site_key) && isNumber(value.prompt_characters);

/** Checks a value into the ways each social network or ad platform can be connected, each a list of anything yet. */
const isSocialOffer: Guard<Record<string, unknown[]>> = (value): value is Record<string, unknown[]> =>
  isRecord(value) && Object.values(value).every((ways) => Array.isArray(ways));

/** Checks a value into a {@link HealthReport}. */
export const isHealthReport: Guard<HealthReport> = (value): value is HealthReport =>
  isRecord(value) &&
  isBoolean(value.ok) &&
  optional(isNullableBoolean)(value.agent) &&
  optional(isNullableBoolean)(value.github) &&
  optional(isNullableBoolean)(value.epic) &&
  optional(isNullableBoolean)(value.generation) &&
  optional(isNullableBoolean)(value.billing) &&
  optional(isNullableBoolean)(value.schedule) &&
  optional(isNullableStrings)(value.tiers) &&
  optional(nullable(isRates))(value.rates) &&
  optional(isNullableNumber)(value.media_limit_bytes) &&
  optional(nullable(isSocialOffer))(value.socials) &&
  optional(nullable(isSocialOffer))(value.ads) &&
  optional(nullable(isGuestOffer))(value.guest) &&
  optional(nullable(isList))(value.moody);

/**
 * Reads a health report, a field it does not report as unknown, and a social network's or an ad
 * platform's ways as none where it reports none.
 *
 * A way of connecting a network or a platform this page does not know is left out, so a newer
 * control plane adds one without the page offering what it cannot do.
 *
 * @param report The report.
 * @returns The control plane's health.
 */
export function toHealth(report: HealthReport): Health {
  return {
    ok: report.ok,
    agent: report.agent ?? null,
    github: report.github ?? null,
    epic: report.epic ?? null,
    generation: report.generation ?? null,
    billing: report.billing ?? null,
    schedule: report.schedule ?? null,
    tiers: report.tiers ?? null,
    rates: report.rates ?? null,
    media_limit_bytes: report.media_limit_bytes ?? null,
    socials: Object.fromEntries(
      Object.entries(report.socials ?? {}).map(([network, ways]) => [network, ways.filter(oneOf(SOCIAL_WAYS))]),
    ),
    ads: Object.fromEntries(
      Object.entries(report.ads ?? {}).map(([platform, ways]) => [platform, ways.filter(oneOf(AD_WAYS))]),
    ),
    guest: report.guest ?? null,
    moody: (report.moody ?? []).filter(isMoodyGroup),
  };
}

/** Checks a value into a {@link TurnLimits}. */
const isTurnLimits: Guard<TurnLimits> = (value): value is TurnLimits =>
  isRecord(value) && isNumber(value.turn_budget_usd) && isNumber(value.turn_limit);

/** Checks a value into a {@link Limits}. */
const isLimits: Guard<Limits> = (value): value is Limits =>
  isRecord(value) &&
  isNumber(value.turn_budget_usd) &&
  isNumber(value.turn_limit) &&
  isRecord(value.own) &&
  isNullableNumber(value.own.turn_budget_usd) &&
  isNullableNumber(value.own.turn_limit) &&
  isTurnLimits(value.default) &&
  isTurnLimits(value.max);

/** Checks a value into the settings of an account, each a switch's state or a choice's value. */
const isSettingValues: Guard<Record<string, SettingValue>> = (value): value is Record<string, SettingValue> =>
  isRecord(value) && Object.values(value).every((held) => isBoolean(held) || isString(held));

/** Checks a value into a {@link PlanChange}. */
const isPlanChange: Guard<PlanChange> = (value): value is PlanChange =>
  isRecord(value) && isString(value.plan) && isBillingInterval(value.interval) && isString(value.at);

/** Checks a value into an {@link AccountPlan}. */
const isAccountPlan: Guard<AccountPlan> = (value): value is AccountPlan =>
  isRecord(value) &&
  isString(value.id) &&
  oneOf(PLAN_STATUSES_OF_ACCOUNT)(value.status) &&
  isNullableString(value.renews_at) &&
  isBoolean(value.ends) &&
  optional(isBillingInterval)(value.interval) &&
  optional(isNumber)(value.version) &&
  optional(isNumber)(value.credits_per_week) &&
  optional(nullable(isPlanChange))(value.change);

/** Checks a value into an {@link AccountPerk}. */
const isAccountPerk: Guard<AccountPerk> = (value): value is AccountPerk =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.headline) &&
  isString(value.model_label) &&
  oneOf(['image', 'second'] as const)(value.unit) &&
  isBoolean(value.claimed) &&
  isString(value.ends_at) &&
  isNumber(value.used_today) &&
  isNumber(value.day_cap) &&
  isNumber(value.used_period) &&
  isNumber(value.period_cap);

/** Checks a value into a {@link PlanChangeAnswer}. */
const isPlanChangeAnswer: Guard<PlanChangeAnswer> = (value): value is PlanChangeAnswer =>
  isRecord(value) && isWebUrl(value.url) && isBoolean(value.scheduled);

/** Checks a value into an {@link OwnKey}. */
const isOwnKey: Guard<OwnKey> = (value): value is OwnKey => isRecord(value) && isString(value.hint);

/** Checks a value into a {@link ChatGPTPlan}. */
const isChatGPTPlan: Guard<ChatGPTPlan> = (value): value is ChatGPTPlan =>
  isRecord(value) && isBoolean(value.offered) && isBoolean(value.connected) && isNullableString(value.email);

/** Checks a value into an {@link UnrealLicense}. */
const isUnrealLicense: Guard<UnrealLicense> = (value): value is UnrealLicense =>
  isRecord(value) && isString(value.version) && isWebUrl(value.url) && isBoolean(value.accepted);

/** Checks a value into a {@link UsagePlan}. */
const isUsagePlan: Guard<UsagePlan> = (value): value is UsagePlan =>
  isRecord(value) && isString(value.id) && isString(value.name);

/**
 * Checks a value into a {@link UsageWeek}, whose two times must parse. The percent is only checked
 * to be a number: what shows it keeps it within 0 to 100, so a rounding past either end on the
 * control plane costs nothing but that.
 */
const isUsageWeek: Guard<UsageWeek> = (value): value is UsageWeek =>
  isRecord(value) &&
  isNumber(value.used) &&
  isNumber(value.limit) &&
  isNumber(value.percent) &&
  isString(value.starts_at) &&
  isString(value.resets_at) &&
  !Number.isNaN(Date.parse(value.starts_at)) &&
  !Number.isNaN(Date.parse(value.resets_at));

/** Checks a value into an {@link AccountUsage}. */
const isAccountUsage: Guard<AccountUsage> = (value): value is AccountUsage =>
  isRecord(value) &&
  nullable(isUsagePlan)(value.plan) &&
  nullable(isUsageWeek)(value.week) &&
  isRecord(value.extra) &&
  isNumber(value.extra.credits);

/** Checks a value into an {@link AccountSource}. */
const isAccountSource: Guard<AccountSource> = (value): value is AccountSource =>
  isRecord(value) && isBoolean(value.asked);

/** Checks a value into an {@link Idea}. */
const isIdea: Guard<Idea> = (value): value is Idea =>
  isRecord(value) && isString(value.label) && isString(value.ask) && arrayOf(isString)(value.from);

/** Checks a value into a {@link FreeAccount}. */
const isFreeAccount = (value: unknown): value is FreeAccount =>
  isRecord(value) &&
  isNumber(value.clips_left) &&
  isRecord(value.engine_minutes) &&
  Object.values(value.engine_minutes).every(isNumber) &&
  isBoolean(value.throwaway_mail);

/** Checks a value into a {@link Me}. */
export const isMe: Guard<Me> = (value): value is Me =>
  isRecord(value) &&
  optional(nullable(isFreeAccount))(value.free) &&
  optional(isUnrealLicense)(value.unreal_license) &&
  optional(isAccountUsage)(value.usage) &&
  optional(isAccountSource)(value.source) &&
  optional(arrayOf(isIdea))(value.ideas) &&
  isString(value.id) &&
  isString(value.email) &&
  isNumber(value.credits) &&
  optional(nullable(isAccountPlan))(value.plan) &&
  optional(arrayOf(isAccountPerk))(value.perks) &&
  optional(isBoolean)(value.ads_open) &&
  optional(isBoolean)(value.engines_open) &&
  optional(nullable(isOwnKey))(value.own_key) &&
  optional(isChatGPTPlan)(value.chatgpt) &&
  isNullableNumber(value.max_sessions) &&
  optional(isLimits)(value.limits) &&
  optional(isNullableString)(value.name) &&
  optional(isSettingValues)(value.settings);

/** Checks a value into a {@link StopProgress}. */
const isStopProgress: Guard<StopProgress> = (value): value is StopProgress =>
  isRecord(value) && isStrings(value.files) && isStrings(value.done) && isStrings(value.left);

/** Checks a value into a {@link PlanItem}. */
const isPlanItem: Guard<PlanItem> = (value): value is PlanItem =>
  isRecord(value) && isString(value.id) && isString(value.title) && oneOf(PLAN_STATUSES)(value.status);

const isPlan = arrayOf(isPlanItem);

/** Checks a value into a project's kept answers: a word per tool name. */
const isAnswers: Guard<Record<string, string>> = (value): value is Record<string, string> =>
  isRecord(value) && Object.values(value).every(isString);

/**
 * A project as it is sent, before a format that is absent or `null` is read as none, and before a
 * list of repositories that is absent, from a control plane that links one, is read from that one.
 */
type ProjectReport = Omit<Project, 'format' | 'github_repos' | 'brand'> & {
  format?: string | null;
  github_repos?: string[];
  brand?: unknown;
};

/**
 * Reads a project as it is sent.
 *
 * @param report The project as sent.
 * @returns The project, its format the empty string where it has none yet, its repositories listed,
 *   and its brand kit read as {@link toBrandKit} reads it.
 */
export function toProject(report: ProjectReport): Project {
  return {
    ...report,
    format: report.format ?? '',
    github_repos: report.github_repos ?? (report.github_repo === null ? [] : [report.github_repo]),
    brand: toBrandKit(report.brand),
  };
}

/** Checks a value into a {@link BrandColor}. */
const isBrandColor: Guard<BrandColor> = (value): value is BrandColor =>
  isRecord(value) &&
  isString(value.hex) &&
  isString(value.name) &&
  optional(isString)(value.role) &&
  optional(isString)(value.source);

/** Checks a value into a {@link BrandFont}. */
const isBrandFont: Guard<BrandFont> = (value): value is BrandFont =>
  isRecord(value) && isString(value.family) && optional(isNumber)(value.weight);

/** Checks a value into a {@link BrandFile}. */
const isBrandFile: Guard<BrandFile> = (value): value is BrandFile =>
  isRecord(value) &&
  isString(value.file) &&
  optional(isString)(value.imported_as) &&
  optional(isString)(value.kind) &&
  optional(isString)(value.mode) &&
  nullable(isNumber)(value.width) &&
  nullable(isNumber)(value.height);

/**
 * Reads a project's brand kit tolerantly: a kit without its domain and title is none, and of the
 * rest, what is not of its shape is left out (a color, a font, or a file each on its own), so a
 * kit a newer control plane writes differently still shows what this page can read of it.
 *
 * @param value The kit as sent.
 * @returns The kit, or `null` for none.
 */
export function toBrandKit(value: unknown): BrandKit | null {
  if (!isRecord(value) || !isString(value.domain) || !isString(value.title)) {
    return null;
  }
  const listed = <T>(items: unknown, guard: Guard<T>): T[] => (Array.isArray(items) ? items.filter(guard) : []);
  const fonts = isRecord(value.fonts) ? value.fonts : {};
  return {
    domain: value.domain,
    title: value.title,
    tag: isString(value.tag) ? value.tag : null,
    colors: listed(value.colors, isBrandColor),
    fonts: {
      ...(isBrandFont(fonts.headings) ? { headings: fonts.headings } : {}),
      ...(isBrandFont(fonts.body) ? { body: fonts.body } : {}),
    },
    mode: isString(value.mode) ? value.mode : '',
    logos: listed(value.logos, isBrandFile),
    backdrops: listed(value.backdrops, isBrandFile),
    fetched_at: isString(value.fetched_at) ? value.fetched_at : '',
  };
}

/** Checks a value into a {@link ProjectReport}, which a {@link Project} is too. */
export const isProjectReport: Guard<ProjectReport> = (value): value is ProjectReport =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.discipline) &&
  optional(isNullableString)(value.format) &&
  isBoolean(value.pinned) &&
  isString(value.created_at) &&
  isString(value.updated_at) &&
  isNullableString(value.github_repo) &&
  optional(isStrings)(value.github_repos) &&
  optional(isNullableString)(value.github_branch) &&
  optional(isString)(value.agent_branch) &&
  isStrings(value.library_sections) &&
  isPlan(value.plan) &&
  optional(isAnswers)(value.permissions) &&
  optional(nullable(oneOf(ATTENTIONS)))(value.attention) &&
  optional(nullable(isUnrealHandover))(value.unreal_handover) &&
  optional(isBoolean)(value.memory);

/** Checks a file's {@link Media.made_with}: absent, `null`, or the record's identifier. */
const isMadeWithId = optional(nullable(isString));

/**
 * Reads a field that is a string, or nothing.
 *
 * @param value The field sent.
 * @returns The string, or `undefined` for anything else.
 */
function stringOf(value: unknown): string | undefined {
  return isString(value) ? value : undefined;
}

/**
 * Reads a field that is a finite number, or nothing.
 *
 * @param value The field sent.
 * @returns The number, or `undefined` for anything else.
 */
function numberOf(value: unknown): number | undefined {
  return isNumber(value) ? value : undefined;
}

/**
 * Reads one file or address a model call was sent, leniently.
 *
 * A reference is shown whatever else it lacks, so one without a label or a kind takes `Input`
 * and `file`. An address it carries is kept only where it is a web one, as every address the page
 * shows from the control plane is.
 *
 * @param value The reference sent.
 * @returns The reference, or `null` for one that is not an object.
 */
function readMadeWithReference(value: unknown): MadeWithReference | null {
  if (!isRecord(value)) {
    return null;
  }
  const reference: MadeWithReference = {
    role: stringOf(value.role) ?? 'reference',
    label: stringOf(value.label) ?? stringOf(value.field) ?? 'Input',
    kind: stringOf(value.kind) ?? 'file',
  };
  for (const key of ['field', 'source', 'tag', 'name', 'host'] as const) {
    const text = stringOf(value[key]);
    if (text !== undefined) {
      reference[key] = text;
    }
  }
  for (const key of ['seconds', 'bytes'] as const) {
    const number = numberOf(value[key]);
    if (number !== undefined) {
      reference[key] = number;
    }
  }
  for (const key of ['thumb_url', 'url'] as const) {
    if (isWebUrl(value[key])) {
      reference[key] = value[key];
    }
  }
  if (value.gone === true) {
    reference.gone = true;
  }
  return reference;
}

/**
 * Reads what was sent to the model for one call, leniently.
 *
 * The record is only ever looked at, so the view shows what it can: a field it does not know is
 * passed over, a reference, setting, or input it cannot read is left out, a frame index that names
 * no reference is dropped, and a body that is no record at all reads as an empty one. A setting
 * whose value is not a string, a number, or a boolean is shown as its JSON among the other inputs.
 *
 * @param value The body sent.
 * @returns The record.
 */
export function readMadeWith(value: unknown): MadeWith {
  const body = isRecord(value) ? value : {};
  const references = Array.isArray(body.references)
    ? body.references.map(readMadeWithReference).filter((reference) => reference !== null)
    : [];
  const frames: MadeWith['frames'] = {};
  if (isRecord(body.frames)) {
    for (const key of ['first', 'last'] as const) {
      const index = body.frames[key];
      if (isNumber(index) && Number.isInteger(index) && index >= 0 && index < references.length) {
        frames[key] = index;
      }
    }
  }
  const settings: Record<string, MadeWithValue> = {};
  const other: [string, string][] = [];
  if (isRecord(body.settings)) {
    for (const [name, setting] of Object.entries(body.settings)) {
      if (isString(setting) || isNumber(setting) || isBoolean(setting)) {
        settings[name] = setting;
      } else if (setting !== undefined && setting !== null) {
        other.push([name, JSON.stringify(setting)]);
      }
    }
  }
  if (Array.isArray(body.other)) {
    for (const pair of body.other) {
      if (Array.isArray(pair) && isString(pair[0])) {
        other.push([pair[0], isString(pair[1]) ? pair[1] : JSON.stringify(pair[1] ?? null)]);
      }
    }
  }
  const record: MadeWith = { references, frames, settings, other, cut: body.cut === true };
  for (const key of ['tool', 'call', 'endpoint', 'model', 'preset', 'prompt', 'sent_prompt'] as const) {
    const text = stringOf(body[key]);
    if (text !== undefined) {
      record[key] = text;
    }
  }
  const seed = numberOf(body.seed_out);
  if (seed !== undefined) {
    record.seed_out = seed;
  }
  return record;
}

/** Checks a value into a {@link Media}. */
const isMedia: Guard<Media> = (value): value is Media =>
  isRecord(value) &&
  oneOf(MEDIA_KINDS)(value.kind) &&
  isWebUrl(value.url) &&
  optional(isString)(value.name) &&
  optional(isNumber)(value.size) &&
  optional(isWebUrl)(value.thumb_url) &&
  isMadeWithId(value.made_with);

const isMediaList = arrayOf(isMedia);

/** Checks a value into an {@link EditChange}. */
const isEditChange: Guard<EditChange> = (value): value is EditChange =>
  isRecord(value) &&
  isString(value.text) &&
  optional(oneOf(EDIT_KINDS))(value.kind) &&
  optional(isNumber)(value.from) &&
  optional(isNumber)(value.to) &&
  optional(isNumber)(value.removed) &&
  optional(isString)(value.src) &&
  optional(oneOf(EDIT_TYPES))(value.type);

/** Checks a value into a {@link VersionEdit}. */
const isVersionEdit: Guard<VersionEdit> = (value): value is VersionEdit =>
  isRecord(value) &&
  isString(value.message) &&
  isStrings(value.prompts) &&
  arrayOf(isEditChange)(value.changes) &&
  optional(isString)(value.saved_at) &&
  optional(arrayOf(isNumber))(value.sound);

/**
 * Reads a movie's frames a second as the control plane writes them: a number, or text such as
 * `24`, `23.976`, or `24000/1001`.
 *
 * @param value The value sent.
 * @returns The frames a second, or `null` for anything that is not more than 0.
 */
function readFps(value: unknown): number | null {
  let fps = isNumber(value) ? value : NaN;
  if (isString(value)) {
    const [over, under = '1'] = value.split('/');
    fps = Number(over) / Number(under);
  }
  return Number.isFinite(fps) && fps > 0 ? fps : null;
}

/**
 * Reads a movie's shape: its `aspect` as text such as `9:16`, else its `size` in pixels.
 *
 * @param aspect The `aspect` sent.
 * @param size The `size` sent.
 * @returns Its width over its height, or `null` where neither reads as one.
 */
function readAspect(aspect: unknown, size: unknown): number | null {
  const sides: readonly unknown[] = isString(aspect) ? aspect.split(':').map(Number) : Array.isArray(size) ? size : [];
  const [width, height] = sides;
  return isNumber(width) && isNumber(height) && width > 0 && height > 0 ? width / height : null;
}

/**
 * Reads one take of a shot.
 *
 * @param value The take sent.
 * @returns The take, or `null` for one without its number.
 */
function readTake(value: unknown): MovieTake | null {
  return isRecord(value) && isNumber(value.k) ? { k: value.k, note: isString(value.note) ? value.note : '' } : null;
}

/**
 * Reads one shot of a movie.
 *
 * @param value The shot sent.
 * @param index Its place in the movie, which numbers it where it carries no number.
 * @returns The shot, or `null` for one without its identifier, its first frame, or a length.
 */
function readShot(value: unknown, index: number): MovieShot | null {
  if (!isRecord(value) || !isString(value.id) || !isNumber(value.start) || !isNumber(value.frames) || value.frames <= 0) {
    return null;
  }
  return {
    id: value.id,
    n: isNumber(value.n) ? value.n : index + 1,
    label: isString(value.label) ? value.label : '',
    chunk: isString(value.chunk) ? value.chunk : null,
    start: value.start,
    frames: value.frames,
    dissolve: isNumber(value.dissolve) && value.dissolve > 0 ? value.dissolve : 0,
    text: isString(value.text) ? value.text : '',
    note: isString(value.note) ? value.note : '',
    takes: Array.isArray(value.takes)
      ? value.takes.map(readTake).filter((take): take is MovieTake => take !== null)
      : [],
    active: isNumber(value.active) ? value.active : 0,
  };
}

/**
 * Reads one stretch of a movie's sound, with its own bars where they read ({@link readBars}).
 *
 * @param value The stretch sent.
 * @returns The stretch, or `null` for one without its lane, its first frame, or a length.
 */
function readSound(value: unknown): MovieSound | null {
  if (!isRecord(value) || !isString(value.lane) || !isNumber(value.start) || !isNumber(value.frames) || value.frames <= 0) {
    return null;
  }
  return {
    lane: value.lane,
    start: value.start,
    frames: value.frames,
    shot: isString(value.shot) ? value.shot : null,
    volume: isNumber(value.volume) ? value.volume : 1,
    bars: readBars(value.bars),
  };
}

/**
 * Reads the bars of a stretch of sound: a list of levels from 0 to 100.
 *
 * @param value The bars sent.
 * @returns The bars, or `null` for none, an empty list, or one with a level out of range.
 */
function readBars(value: unknown): number[] | null {
  return arrayOf(isNumber)(value) && value.length > 0 && value.every((level) => level >= 0 && level <= 100) ? value : null;
}

/**
 * Reads how each lane of a movie's sound is mixed, leaving out a lane sent in a shape it does not know.
 *
 * @param value The lanes sent.
 * @returns The mix of each lane, by lane.
 */
function readMix(value: unknown): Record<string, MovieMix> {
  const mix: Record<string, MovieMix> = {};
  if (isRecord(value)) {
    for (const [lane, one] of Object.entries(value)) {
      if (isRecord(one)) {
        mix[lane] = { volume: isNumber(one.volume) ? one.volume : 1, muted: one.muted === true };
      }
    }
  }
  return mix;
}

/**
 * Reads the timeline a movie's render carries (`timeline` on its file), leniently.
 *
 * The timeline is drawn on the Screen and never needed to show the render itself, so a field it
 * does not know is passed over, a stretch of sound it cannot read is left out, and anything that
 * would misplace the movie's shots (a shot it cannot read, frames a second that are none, a schema
 * other than the first) makes it no timeline at all: the render still plays as any file does,
 * with nothing drawn under it.
 *
 * @param value The timeline sent.
 * @returns The timeline, or `null` where there is none to draw.
 */
export function readTimeline(value: unknown): MovieTimeline | null {
  if (!isRecord(value) || (value.schema !== undefined && value.schema !== 1) || !isString(value.edit)) {
    return null;
  }
  const fps = readFps(value.fps);
  if (fps === null || !Array.isArray(value.shots)) {
    return null;
  }
  const shots = value.shots.map(readShot);
  if (!shots.every((shot): shot is MovieShot => shot !== null)) {
    return null;
  }
  const end = Math.max(0, ...shots.map((shot) => shot.start + shot.frames));
  const frames = isNumber(value.frames) && value.frames > 0 ? value.frames : end;
  const seconds = isNumber(value.seconds) && value.seconds > 0 ? value.seconds : frames / fps;
  if (seconds <= 0) {
    return null;
  }
  return {
    edit: value.edit,
    fps,
    aspect: readAspect(value.aspect, value.size),
    seconds,
    frames,
    current: value.current !== false,
    shots: [...shots].sort((a, b) => a.start - b.start),
    audio: Array.isArray(value.audio)
      ? value.audio.map(readSound).filter((sound): sound is MovieSound => sound !== null)
      : [],
    lanes: readMix(value.lanes),
    sound: arrayOf(isNumber)(value.sound) ? value.sound : null,
  };
}

/** A {@link PreviewItem} as it is sent, before its timeline is read. */
type PreviewItemReport = Omit<PreviewItem, 'timeline'> & { timeline?: unknown };

/** A {@link PreviewData} as it is sent, before its files' timelines are read. */
type PreviewReport = Omit<PreviewData, 'items'> & { items: PreviewItemReport[] };

/** Checks a value into a {@link PreviewItemReport}; its timeline is read apart, by {@link readTimeline}. */
const isPreviewItem: Guard<PreviewItemReport> = (value): value is PreviewItemReport =>
  isRecord(value) &&
  oneOf(MEDIA_KINDS)(value.kind) &&
  isWebUrl(value.url) &&
  isString(value.name) &&
  optional(isNumber)(value.seconds) &&
  optional(isNumber)(value.width) &&
  optional(isNumber)(value.height) &&
  optional(isVersionEdit)(value.edit) &&
  isMadeWithId(value.made_with);

/** Checks a value into a {@link PreviewReport}. */
const isPreview: Guard<PreviewReport> = (value): value is PreviewReport =>
  isRecord(value) &&
  isString(value.engine_id) &&
  isString(value.caption) &&
  arrayOf(isPreviewItem)(value.items) &&
  isBoolean(value.compare) &&
  optional(isString)(value.version) &&
  optional(isBoolean)(value.step) &&
  optional(oneOf(BOARD_PICTURES))(value.board);

/**
 * Reads a preview as it is sent: each file's timeline read, and left out where it is none.
 *
 * @param report The preview as sent.
 * @returns The preview.
 */
function toPreview(report: PreviewReport): PreviewData {
  return {
    ...report,
    items: report.items.map(({ timeline, ...item }) => {
      const read = timeline === undefined ? null : readTimeline(timeline);
      return read === null ? item : { ...item, timeline: read };
    }),
  };
}

/** Checks a value into an {@link Asset}. */
const isAsset: Guard<Asset> = (value): value is Asset =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.section) &&
  isString(value.name) &&
  isNullableString(value.tag) &&
  isNullableString(value.description) &&
  (value.metadata === null || isRecord(value.metadata)) &&
  isString(value.created_at) &&
  isString(value.updated_at) &&
  isMediaList(value.media) &&
  nullable(isWebUrl)(value.thumbnail_url);

/** Checks a value into a {@link Library}. */
export const isLibrary: Guard<Library> = (value): value is Library =>
  isRecord(value) && isStrings(value.sections) && arrayOf(isAsset)(value.assets);

/** Checks a value into a {@link ReadyMadeItem}; its picture must be a web address, as any shown here is. */
const isReadyMadeItem: Guard<ReadyMadeItem> = (value): value is ReadyMadeItem =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.kind) &&
  isString(value.name) &&
  isString(value.pack) &&
  isString(value.pack_name) &&
  isString(value.source) &&
  isStrings(value.tags) &&
  isWebUrl(value.thumb) &&
  isWebUrl(value.file) &&
  isNumber(value.triangles) &&
  arrayOf(isNumber)(value.size);

/** Checks a value into a {@link ReadyMadePack}. */
const isReadyMadePack: Guard<ReadyMadePack> = (value): value is ReadyMadePack =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.source) &&
  isString(value.theme) &&
  isNumber(value.count);

/** Checks a value into a {@link ReadyMadePage}. */
const isReadyMadePage: Guard<ReadyMadePage> = (value): value is ReadyMadePage =>
  isRecord(value) &&
  arrayOf(isReadyMadeItem)(value.items) &&
  isNumber(value.total) &&
  arrayOf(isReadyMadePack)(value.packs);

/** Checks a value into a {@link ReadyMadeAdded}. */
const isReadyMadeAdded: Guard<ReadyMadeAdded> = (value): value is ReadyMadeAdded =>
  isRecord(value) && isAsset(value.entry) && isNullableString(value.placed);

/**
 * Writes a read of the ready-made shelf as the query of its address, leaving out what is not asked.
 *
 * @param query The read.
 * @returns The query, with its leading `?`, or an empty string for none.
 */
function readyMadeSearch(query: ReadyMadeQuery): string {
  const search = new URLSearchParams();
  const fields: [string, string | number | undefined][] = [
    ['q', query.q?.trim()],
    ['kind', query.kind],
    ['pack', query.pack],
    ['limit', query.limit],
    ['offset', query.offset],
  ];
  for (const [key, value] of fields) {
    if (value !== undefined && value !== '') {
      search.set(key, String(value));
    }
  }
  const text = search.toString();
  return text === '' ? '' : `?${text}`;
}

/** Checks a value into a {@link TurnId}. */
const isTurnId: Guard<TurnId> = (value): value is TurnId => isString(value) || isNumber(value);

/** Checks a value into an {@link EventEnvelope} with its kind and data still unchecked. */
const isEnvelope: Guard<EventEnvelope & { kind: string; data: Record<string, unknown> }> = (
  value,
): value is EventEnvelope & { kind: string; data: Record<string, unknown> } =>
  isRecord(value) &&
  isNumber(value.id) &&
  nullable(isTurnId)(value.turn_id) &&
  isString(value.created_at) &&
  optional(isString)(value.agent_id) &&
  isString(value.kind) &&
  isRecord(value.data);

/** Checks a value into a {@link UiLock}; its `value` is whatever the card kept, and is left unchecked. */
const isUiLock: Guard<UiLock> = (value): value is UiLock => isRecord(value) && isString(value.ui_id);

/** Checks a value into a {@link ScheduledData}. */
const isScheduled: Guard<ScheduledData> = (value): value is ScheduledData =>
  isRecord(value) &&
  isString(value.task_id) &&
  isString(value.run_id) &&
  isString(value.title) &&
  isString(value.due_at) &&
  optional(isString)(value.timezone) &&
  isStrings(value.may_post) &&
  isBoolean(value.may_make_video);

/** Checks a value into a {@link ScheduleData}. */
const isScheduleData: Guard<ScheduleData> = (value): value is ScheduleData =>
  isRecord(value) &&
  oneOf(SCHEDULE_ACTIONS)(value.action) &&
  isRecord(value.task) &&
  isString(value.task.id) &&
  isString(value.task.title) &&
  oneOf(TASK_STATUSES)(value.task.status) &&
  isNullableString(value.task.next_run_at) &&
  isNullableString(value.task.repeats_text) &&
  isString(value.task.timezone) &&
  (value.run === null ||
    (isRecord(value.run) && isString(value.run.id) && oneOf(RUN_STATUSES)(value.run.status)));

/** Checks a value into a {@link Repeats}. */
const isRepeats: Guard<Repeats> = (value): value is Repeats => {
  if (!isRecord(value) || !optional(isNumber)(value.vary_minutes)) {
    return false;
  }
  switch (value.every) {
    case 'hour':
      return isNumber(value.interval);
    case 'day':
      return isString(value.at);
    case 'week':
      return isString(value.at) && arrayOf(oneOf(WEEK_DAYS))(value.days);
    case 'month':
      return isString(value.at) && isNumber(value.day);
    default:
      return false;
  }
};

/** Checks a value into a {@link TaskSocial}. */
const isTaskSocial: Guard<TaskSocial> = (value): value is TaskSocial =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.network) &&
  isString(value.name) &&
  isNullableString(value.handle) &&
  (value.url === null || isWebUrl(value.url)) &&
  isBoolean(value.needs_reconnect);

/** Checks a value into a {@link RunLink}; a post's address must be a web address, since it is opened. */
const isRunLink: Guard<RunLink> = (value): value is RunLink =>
  isRecord(value) &&
  isString(value.label) &&
  (value.kind === 'post'
    ? isWebUrl(value.url) && isString(value.network)
    : value.kind === 'asset' && isString(value.asset_id) && isNullableString(value.tag));

/** Checks a value into a {@link Run} whose links are still unchecked. */
const isRunShape: Guard<Omit<Run, 'links'> & { links: unknown[] }> = (
  value,
): value is Omit<Run, 'links'> & { links: unknown[] } =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.task_id) &&
  isString(value.task_title) &&
  isString(value.project_id) &&
  isString(value.project_name) &&
  isString(value.due_at) &&
  oneOf(RUN_STATUSES)(value.status) &&
  isNullableString(value.started_at) &&
  isNullableString(value.finished_at) &&
  isNullableString(value.turn_id) &&
  isNullableString(value.said) &&
  isNullableString(value.reason) &&
  Array.isArray(value.links) &&
  isNullableNumber(value.credits);

/**
 * Reads a run, leaving out a link of a kind this page does not know.
 *
 * @param value The run as it was sent.
 * @returns The run.
 * @throws ApiError With status 502 when it is not a run.
 */
function toRun(value: unknown): Run {
  const run = expect(value, isRunShape);
  return { ...run, links: run.links.filter(isRunLink) };
}

/** Checks a value into a {@link Task} whose last run is still unchecked. */
const isTaskShape: Guard<Omit<Task, 'last_run'> & { last_run: unknown }> = (
  value,
): value is Omit<Task, 'last_run'> & { last_run: unknown } =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.project_id) &&
  isString(value.project_name) &&
  isString(value.title) &&
  isString(value.instructions) &&
  oneOf(TASK_STATUSES)(value.status) &&
  nullable(oneOf(PAUSE_REASONS))(value.paused_reason) &&
  nullable(isRepeats)(value.repeats) &&
  isNullableString(value.repeats_text) &&
  isString(value.timezone) &&
  isNullableString(value.next_run_at) &&
  arrayOf(isTaskSocial)(value.may_post) &&
  isBoolean(value.may_make_video) &&
  (value.made_by === 'agent' || value.made_by === 'person') &&
  isString(value.created_at) &&
  isBoolean(value.running);

/**
 * Reads a scheduled task.
 *
 * @param value The task as it was sent.
 * @returns The task.
 * @throws ApiError With status 502 when it is not a task.
 */
function toTask(value: unknown): Task {
  const task = expect(value, isTaskShape);
  return { ...task, last_run: task.last_run === null ? null : toRun(task.last_run) };
}

/**
 * Reads the answer of a schedule's list.
 *
 * @param body The response body.
 * @returns The schedule.
 * @throws ApiError With status 502 when it is not one.
 */
function parseSchedule(body: unknown): Schedule {
  return {
    tasks: field(body, 'tasks', isList).map(toTask),
    runs: field(body, 'runs', isList).map(toRun),
    active: field(body, 'active', isNumber),
    most: field(body, 'most', isNumber),
  };
}

/** Checks a value into a {@link UserMessageData}. */
const isUserMessage: Guard<UserMessageData> = (value): value is UserMessageData =>
  isRecord(value) &&
  isString(value.text) &&
  optional(isUiLock)(value.ui) &&
  optional(isBoolean)(value.queued) &&
  optional(oneOf(MESSAGE_PRIORITIES))(value.priority) &&
  optional(arrayOf(isNumber))(value.messages) &&
  optional(isStrings)(value.attachments) &&
  optional(isString)(value.linked) &&
  optional(isScheduled)(value.scheduled);

/** Checks a value into a {@link MessageReadData}. */
const isMessageRead: Guard<MessageReadData> = (value): value is MessageReadData =>
  isRecord(value) && isNumber(value.event_id);

/** Checks a value into a {@link SentMessage}. */
const isSentMessage: Guard<SentMessage> = (value): value is SentMessage =>
  isRecord(value) && isTurnId(value.turn_id) && isBoolean(value.queued);

/** Checks a value into the data of a piece of the agent's reply or reasoning. */
const isTextData: Guard<TextData> = (value): value is TextData =>
  isRecord(value) && isString(value.text) && optional(isString)(value.block) && optional(isBoolean)(value.partial) &&
  (value.now === undefined || value.now === 'writing' || value.now === 'running') && optional(isString)(value.call_id);

/** Checks a value into a {@link ToolStartData}. */
const isToolStart: Guard<ToolStartData> = (value): value is ToolStartData =>
  isRecord(value) &&
  isString(value.call_id) &&
  isString(value.tool) &&
  isString(value.title) &&
  optional(isString)(value.activity) &&
  optional(isNumber)(value.expected_seconds);

/** Checks a value into an {@link AgentData}. */
const isAgent: Guard<AgentData> = (value): value is AgentData =>
  isRecord(value) &&
  isString(value.agent_id) &&
  isString(value.group) &&
  isString(value.name) &&
  isString(value.title) &&
  isString(value.task) &&
  oneOf(AGENT_STATES)(value.state) &&
  isString(value.activity) &&
  isString(value.detail) &&
  optional(isNumber)(value.seconds) &&
  optional(isNumber)(value.tokens);

/** Checks a value into a {@link SeriesRun}. */
const isSeriesRun: Guard<SeriesRun> = (value): value is SeriesRun =>
  isRecord(value) && isString(value.title) && isString(value.next_run_at) && isString(value.instructions);

/** Checks a value into a {@link TaskAsked}. */
const isTaskAsked: Guard<TaskAsked> = (value): value is TaskAsked =>
  isRecord(value) &&
  oneOf(TASK_ASKS)(value.action) &&
  isString(value.title) &&
  isString(value.summary) &&
  isNullableString(value.repeats_text) &&
  isNullableString(value.next_run_at) &&
  isString(value.timezone) &&
  arrayOf(isTaskSocial)(value.may_post) &&
  isBoolean(value.may_make_video) &&
  isString(value.instructions) &&
  optional(arrayOf(isSeriesRun))(value.runs) &&
  optional(isBoolean)(value.varies);

/** Checks a value into an {@link ApprovalData}. */
const isApproval: Guard<ApprovalData> = (value): value is ApprovalData =>
  isRecord(value) &&
  isString(value.approval_id) &&
  isString(value.tool) &&
  isString(value.title) &&
  isString(value.detail) &&
  optional(isBoolean)(value.always) &&
  optional(isTaskAsked)(value.task);

/** Checks a value into an {@link ApprovalResultData}. */
const isApprovalResult: Guard<ApprovalResultData> = (value): value is ApprovalResultData =>
  isRecord(value) && isString(value.approval_id) && oneOf(APPROVAL_OUTCOMES)(value.decision);

/** Checks a value into an {@link UnrealTemplate}. */
const isUnrealTemplate: Guard<UnrealTemplate> = (value): value is UnrealTemplate =>
  isRecord(value) && isString(value.id) && isString(value.name) && isString(value.line);

/** Checks a value into a {@link TakeReference}. */
const isTakeReference: Guard<TakeReference> = (value): value is TakeReference =>
  isRecord(value) &&
  isString(value.tag) &&
  isString(value.role) &&
  optional(isString)(value.note) &&
  optional(isString)(value.name) &&
  optional(isNullableString)(value.section) &&
  (value.status === undefined || value.status === null || oneOf(ASSET_STATUSES)(value.status));

/** Checks a value into a {@link TakeBeat}. */
const isTakeBeat: Guard<TakeBeat> = (value): value is TakeBeat =>
  isRecord(value) &&
  isNumber(value.start) &&
  isNumber(value.end) &&
  isString(value.action) &&
  isString(value.camera) &&
  optional(isString)(value.frame) &&
  optional(isString)(value.world) &&
  isString(value.sound);

/** Checks a value into a {@link TakeModel}; a card may lack everything past the resolutions. */
const isTakeModel: Guard<TakeModel> = (value): value is TakeModel =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.label) &&
  arrayOf(isNumber)(value.seconds) &&
  optional(arrayOf(isNumber))(value.lengths) &&
  isStrings(value.resolutions) &&
  optional(isString)(value.resolution) &&
  optional(isStrings)(value.shapes) &&
  optional(isNumber)(value.pictures) &&
  optional(isNumber)(value.clips) &&
  optional(isNumber)(value.sounds) &&
  optional(isBoolean)(value.silent) &&
  optional(isNumber)(value.prompt_characters);

/** Checks a value into a record of words by key, as a take's standing paragraphs are. */
const isWordsByKey: Guard<Record<string, string>> = (value): value is Record<string, string> =>
  isRecord(value) && Object.values(value).every(isString);

/** Checks a value into a {@link FastFirst}. */
const isFastFirst: Guard<FastFirst> = (value): value is FastFirst =>
  isRecord(value) && isString(value.model) && isNumber(value.takes) && isNumber(value.expected_minutes) && isBoolean(value.switch);

/** Checks a value into a {@link ShownTake}. */
const isShownTake: Guard<ShownTake> = (value): value is ShownTake =>
  isRecord(value) &&
  isString(value.take_id) &&
  isString(value.title) &&
  isString(value.model) &&
  isNumber(value.duration_seconds) &&
  isString(value.aspect_ratio) &&
  isString(value.resolution) &&
  isNullableBoolean(value.audio) &&
  arrayOf(isTakeReference)(value.references) &&
  arrayOf(isTakeBeat)(value.beats) &&
  isWordsByKey(value.standing) &&
  isString(value.headline) &&
  isString(value.model_label) &&
  arrayOf(isTakeModel)(value.models) &&
  isString(value.prompt) &&
  isString(value.family) &&
  isNumber(value.credits) &&
  optional(isNumber)(value.expected_minutes) &&
  optional(isFastFirst)(value.fast);

/** Checks a value into a {@link TakeStanding}. */
const isTakeStanding: Guard<TakeStanding> = (value): value is TakeStanding =>
  isRecord(value) && isString(value.key) && isString(value.label) && isString(value.default);

/** Checks a value into a {@link TakePreview}. */
const isTakePreview: Guard<TakePreview> = (value): value is TakePreview =>
  isRecord(value) &&
  optional(isString)(value.problem) &&
  optional(isString)(value.prompt) &&
  optional(isString)(value.family) &&
  optional(isString)(value.headline) &&
  optional(isString)(value.model_label) &&
  optional(isNumber)(value.credits) &&
  optional(isNumber)(value.expected_minutes) &&
  optional(isFastFirst)(value.fast);

/** Checks a value into a {@link UiMedia}. */
const isUiMedia: Guard<UiMedia> = (value): value is UiMedia =>
  isRecord(value) &&
  isString(value.kind) &&
  isWebUrl(value.url) &&
  isString(value.name) &&
  optional(isWebUrl)(value.thumb_url);

/**
 * Reads a card's file as ordinary media, where its kind is one the rest of the page shows.
 *
 * @param file The card's file.
 * @returns The file as media, or `null` for a kind only cards show, such as a 3D model.
 */
export function cardMedia(file: UiMedia): Media | null {
  if (!oneOf(MEDIA_KINDS)(file.kind)) {
    return null;
  }
  const media: Media = { kind: file.kind, url: file.url, name: file.name };
  return file.thumb_url === undefined ? media : { ...media, thumb_url: file.thumb_url };
}

/** Checks a value into a {@link UiData}; its `spec` is left for the card to check. */
const isUi: Guard<UiData> = (value): value is UiData =>
  isRecord(value) &&
  isString(value.ui_id) &&
  isString(value.title) &&
  oneOf(UI_KINDS)(value.kind) &&
  optional(isString)(value.html) &&
  optional(arrayOf(isUnrealTemplate))(value.templates) &&
  optional(arrayOf(isShownTake))(value.takes) &&
  optional(arrayOf(isTakeStanding))(value.standing) &&
  optional(isStrings)(value.roles) &&
  optional(isStrings)(value.aspects) &&
  optional(isNumber)(value.height) &&
  isNullableString(value.submit) &&
  optional(isBoolean)(value.instant) &&
  optional(isString)(value.sets) &&
  isBoolean(value.waits) &&
  arrayOf(isUiMedia)(value.media) &&
  optional(isNumber)(value.decide_seconds);

/** Checks a value into an {@link ArtifactData}. */
const isArtifact: Guard<ArtifactData> = (value): value is ArtifactData =>
  isRecord(value) &&
  isString(value.name) &&
  isString(value.title) &&
  isString(value.path) &&
  isWebUrl(value.url) &&
  optional(isString)(value.tag) &&
  arrayOf(isUiMedia)(value.media);

/** Checks a value into a {@link UsageData}. */
const isUsage: Guard<UsageData> = (value): value is UsageData =>
  isRecord(value) &&
  isNumber(value.input_tokens) &&
  isNumber(value.output_tokens) &&
  isNumber(value.cost_usd) &&
  isNumber(value.seconds) &&
  isNumber(value.agents) &&
  optional(isNullableString)(value.loop) &&
  optional(isNullableString)(value.model) &&
  optional(isBoolean)(value.own_key) &&
  optional(isNumber)(value.credits);

/** Checks a value into a {@link ToolEndData}. */
const isToolEnd: Guard<ToolEndData> = (value): value is ToolEndData =>
  isRecord(value) &&
  isString(value.call_id) &&
  isBoolean(value.ok) &&
  isNullableString(value.summary) &&
  optional(isMediaList)(value.media);

/** Checks a value into an {@link AskData}. */
const isAsk: Guard<AskData> = (value): value is AskData =>
  isRecord(value) && isString(value.question) && isStrings(value.options) &&
  optional(isString)(value.recommended) &&
  optional(isNumber)(value.decide_seconds);

/** Checks a value into an {@link AwayPicture}. */
const isAwayPicture: Guard<AwayPicture> = (value): value is AwayPicture =>
  isRecord(value) && isString(value.asset_id) && isString(value.tag) && isString(value.name);

/** Checks a value into an {@link AwayOption}. */
const isAwayOption: Guard<AwayOption> = (value): value is AwayOption =>
  isRecord(value) && isString(value.label) && value.label.trim() !== '' && isString(value.note);

/** Checks a value into an {@link AwayNote}. */
const isAwayNote: Guard<AwayNote> = (value): value is AwayNote =>
  isRecord(value) && isString(value.title) && value.title.trim() !== '' && isString(value.text);

/**
 * Reads an `away` event's data.
 *
 * A charge that is missing or is no amount leaves the message without one, and a take that is no
 * identifier without a card, since the message is worth showing all the same.
 *
 * @param data The data as it was sent.
 * @returns The message, or `null` for one with no words, more pictures or notes than it shows, a
 *   picture or note of the wrong shape, or no option or too many.
 */
function toAway(data: Record<string, unknown>): AwayData | null {
  const { text, pictures, options, credits, take } = data;
  const notes = data.notes ?? [];
  if (
    !isString(text) ||
    text.trim() === '' ||
    !arrayOf(isAwayPicture)(pictures) ||
    pictures.length > AWAY_PICTURES_AT_MOST ||
    !arrayOf(isAwayNote)(notes) ||
    notes.length > AWAY_NOTES_AT_MOST ||
    !arrayOf(isAwayOption)(options) ||
    options.length === 0 ||
    options.length > AWAY_OPTIONS_AT_MOST
  ) {
    return null;
  }
  return {
    text,
    pictures,
    notes,
    take: isString(take) ? take : null,
    options,
    ...(isNumber(credits) && credits >= 0 ? { credits } : {}),
  };
}

/**
 * Reads one event of a page, by the kind it names.
 *
 * @param value The event as it was sent.
 * @returns The event, typed, or `null` for one of a kind this page does not know or whose data is
 *   not of its kind's shape.
 */
export function parseEvent(value: unknown): StudioEvent | null {
  if (!isEnvelope(value)) {
    return null;
  }
  // What a model wrote is read without its source marks; what the person wrote is read as typed.
  const data = value.kind === 'user_message' ? value.data : cleanedRecord(value.data);
  // A subagent is named on the event or in its data; an `agent` event's own data names its card.
  const agentId = value.agent_id ?? (value.kind !== 'agent' && isString(data.agent_id) ? data.agent_id : undefined);
  const envelope: EventEnvelope = {
    id: value.id,
    turn_id: value.turn_id,
    created_at: value.created_at,
    ...(agentId === undefined ? {} : { agent_id: agentId }),
  };
  switch (value.kind) {
    case 'user_message':
      return isUserMessage(data) ? { ...envelope, kind: 'user_message', data } : null;
    case 'message_read':
      return isMessageRead(data) ? { ...envelope, kind: 'message_read', data } : null;
    case 'text':
      return isTextData(data) ? { ...envelope, kind: 'text', data } : null;
    case 'thinking':
      return isTextData(data) ? { ...envelope, kind: 'thinking', data } : null;
    case 'agent':
      return isAgent(data) ? { ...envelope, kind: 'agent', data } : null;
    case 'approval':
      return isApproval(data) ? { ...envelope, kind: 'approval', data } : null;
    case 'approval_result':
      return isApprovalResult(data) ? { ...envelope, kind: 'approval_result', data } : null;
    case 'ui':
      return isUi(data) ? { ...envelope, kind: 'ui', data } : null;
    case 'artifact':
      return isArtifact(data) ? { ...envelope, kind: 'artifact', data } : null;
    case 'usage':
      return isUsage(data) ? { ...envelope, kind: 'usage', data } : null;
    case 'tool_start':
      return isToolStart(data) ? { ...envelope, kind: 'tool_start', data } : null;
    case 'tool_end':
      return isToolEnd(data) ? { ...envelope, kind: 'tool_end', data } : null;
    case 'ask':
      return isAsk(data) ? { ...envelope, kind: 'ask', data } : null;
    case 'plan':
      return isPlan(data.items) ? { ...envelope, kind: 'plan', data: { items: data.items } } : null;
    case 'library':
      if (isAsset(data.asset)) {
        const { asset } = data;
        return { ...envelope, kind: 'library', data: data.asked === true ? { asset, asked: true } : { asset } };
      }
      return isStrings(data.sections)
        ? {
            ...envelope,
            kind: 'library',
            data: isString(data.format) ? { sections: data.sections, format: data.format } : { sections: data.sections },
          }
        : null;
    case 'engine':
      return isSession(data.engine) ? { ...envelope, kind: 'engine', data: { engine: data.engine } } : null;
    case 'screen':
      return isScreen(data) ? { ...envelope, kind: 'screen', data } : null;
    case 'preview':
      return isPreview(data) ? { ...envelope, kind: 'preview', data: toPreview(data) } : null;
    case 'unreal_handover':
      return isUnrealHandover(data) ? { ...envelope, kind: 'unreal_handover', data } : null;
    case 'browser_request':
      return isBrowserRequest(data) ? { ...envelope, kind: 'browser_request', data } : null;
    case 'game':
      return isGameReport(data) ? { ...envelope, kind: 'game', data: toGame(data) } : null;
    case 'memory': {
      const memory = toMemoryEvent(data);
      return memory === null ? null : { ...envelope, kind: 'memory', data: memory };
    }
    case 'away': {
      const away = toAway(data);
      return away === null ? null : { ...envelope, kind: 'away', data: away };
    }
    case 'sketch': {
      const sketch = readSketch(data);
      return sketch === null ? null : { ...envelope, kind: 'sketch', data: sketch };
    }
    case 'schedule':
      return isScheduleData(data) ? { ...envelope, kind: 'schedule', data } : null;
    case 'turn_end':
      return { ...envelope, kind: 'turn_end', data };
    case 'error':
      if (!isString(data.message)) {
        return null;
      }
      // A limit this page does not know still reads as the error it is.
      return {
        ...envelope,
        kind: 'error',
        data: {
          message: data.message,
          ...(oneOf(STOP_LIMITS)(data.limit) ? { limit: data.limit } : {}),
          ...(isStopProgress(data.progress) ? { progress: data.progress } : {}),
        },
      };
    default:
      return null;
  }
}

/**
 * Reads a page of the event log.
 *
 * @param body The response body.
 * @returns The page.
 * @throws ApiError With status 502 when the body is not a page of events.
 */
function parseEventPage(body: unknown): EventPage {
  if (!isRecord(body) || !Array.isArray(body.events) || !isBoolean(body.running)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  const events: StudioEvent[] = [];
  let cursor: number | null = null;
  let first: number | null = null;
  for (const raw of body.events) {
    if (isRecord(raw) && isNumber(raw.id)) {
      cursor = Math.max(cursor ?? raw.id, raw.id);
      first = Math.min(first ?? raw.id, raw.id);
    }
    const event = parseEvent(raw);
    if (event !== null) {
      events.push(event);
    }
  }
  return { events, running: body.running, cursor, first, more: body.more === true };
}

/** The GitHub status as it is sent, before an absent login or avatar is read as `null`. */
interface GitHubReport {
  /** Whether a GitHub App is configured. */
  configured: boolean;
  /** Whether the person has connected. */
  connected: boolean;
  /** Their login. */
  login?: string | null;
  /** Their avatar. */
  avatar_url?: string | null;
}

/** Checks a value into a {@link GitHubReport}. */
const isGitHubReport: Guard<GitHubReport> = (value): value is GitHubReport =>
  isRecord(value) &&
  isBoolean(value.configured) &&
  isBoolean(value.connected) &&
  optional(isNullableString)(value.login) &&
  optional(nullable(isWebUrl))(value.avatar_url);

/** The Epic status as it is sent, before an absent login or detail is read as `null`. */
interface EpicReport {
  /** Whether the Epic OAuth App is configured. */
  configured: boolean;
  /** Whether the person has connected. */
  connected: boolean;
  /** The GitHub login connected for Epic. */
  login?: string | null;
  /** Whether Epic's registry lets it pull the editor. */
  linked: boolean | null;
  /** Why that is unknown. */
  detail?: string | null;
}

/** Checks a value into an {@link EpicReport}. */
const isEpicReport: Guard<EpicReport> = (value): value is EpicReport =>
  isRecord(value) &&
  isBoolean(value.configured) &&
  isBoolean(value.connected) &&
  optional(isNullableString)(value.login) &&
  isNullableBoolean(value.linked) &&
  optional(isNullableString)(value.detail);

/** Checks a value into a {@link GitHubRepo}. */
const isGitHubRepo: Guard<GitHubRepo> = (value): value is GitHubRepo =>
  isRecord(value) &&
  isString(value.full_name) &&
  isBoolean(value.private) &&
  isWebUrl(value.html_url) &&
  isString(value.updated_at);

/** Checks a value into a {@link Social}. */
const isSocial: Guard<Social> = (value): value is Social =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.network) &&
  isString(value.name) &&
  oneOf(SOCIAL_WAYS)(value.via) &&
  optional(isNullableString)(value.server) &&
  optional(isNullableString)(value.handle) &&
  optional(isBoolean)(value.needs_reconnect) &&
  nullable(isWebUrl)(value.url) &&
  isString(value.connected_at) &&
  isNullableString(value.last_posted_at);

/** Checks a value into a {@link SocialTest}. */
const isSocialTest: Guard<SocialTest> = (value): value is SocialTest =>
  isRecord(value) && isSocial(value.social) && nullable(isWebUrl)(value.url);

/** Checks a value into a {@link SocialOffer}. */
const isElsewhereSocial: Guard<SocialOffer> = (value): value is SocialOffer =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.network) &&
  isString(value.name) &&
  oneOf(SOCIAL_WAYS)(value.via) &&
  isNullableString(value.server) &&
  isNullableString(value.handle) &&
  oneOf(OFFER_WAYS)(value.way);

/**
 * Reads the socials of the person's other projects that a project is offered.
 *
 * One added a way this page does not know is left out, as {@link parseSocials} leaves one out.
 *
 * @param body The response body.
 * @returns The offers, newest first.
 * @throws ApiError With status 502 when the body is not a list of them.
 */
function parseSocialOffers(body: unknown): SocialOffer[] {
  if (!isRecord(body) || !Array.isArray(body.socials)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return body.socials.filter(isElsewhereSocial);
}

/**
 * Reads what adding socials of the person's other projects came to.
 *
 * @param body The response body.
 * @returns The project's socials, and the identifiers of those added.
 * @throws ApiError With status 502 when the body is not that.
 */
function parseSocialsAdded(body: unknown): SocialsAdded {
  const socials = parseSocials(body);
  return { socials, added: field(body, 'added', isStrings) };
}

/**
 * Reads a project's socials.
 *
 * A social connected a way this page does not know is left out, as a connector of an unknown kind
 * is, so a newer control plane adds one without emptying the panel of an older page.
 *
 * @param body The response body.
 * @returns The socials, oldest first.
 * @throws ApiError With status 502 when the body is not a list of socials.
 */
function parseSocials(body: unknown): Social[] {
  if (!isRecord(body) || !Array.isArray(body.socials)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return body.socials.filter(isSocial);
}

/** Checks a value into an {@link AdAccount}. */
const isAdAccount: Guard<AdAccount> = (value): value is AdAccount =>
  isRecord(value) &&
  isString(value.id) &&
  isAdPlatform(value.platform) &&
  isString(value.external_id) &&
  isString(value.name) &&
  isString(value.currency) &&
  oneOf(AD_WAYS)(value.via) &&
  isBoolean(value.needs_reconnect) &&
  isString(value.connected_at);

/**
 * Reads a project's ad accounts.
 *
 * An account on a platform, or connected a way, this page does not know is left out, so a newer
 * control plane adds one without emptying the group of an older page.
 *
 * @param body The response body.
 * @returns The ad accounts, oldest first.
 * @throws ApiError With status 502 when the body is not a list of ad accounts.
 */
function parseAds(body: unknown): AdAccount[] {
  if (!isRecord(body) || !Array.isArray(body.ads)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return body.ads.filter(isAdAccount);
}

/** Checks a value into a {@link Connector}. */
const isConnector: Guard<Connector> = (value): value is Connector =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  oneOf(CONNECTOR_KINDS)(value.kind) &&
  oneOf(CONNECTOR_STATES)(value.state) &&
  isString(value.detail);

/** Checks a value into an {@link AgentInfo}. */
const isAgentInfo: Guard<AgentInfo> = (value): value is AgentInfo =>
  isRecord(value) && isString(value.name) && isString(value.title) && isString(value.description);

/** Checks a value into a {@link SkillInfo}. */
const isSkillInfo: Guard<SkillInfo> = (value): value is SkillInfo =>
  isRecord(value) && isString(value.name) && isString(value.description);

/**
 * Reads a project's environment.
 *
 * A connector of a kind or a state this page does not know is left out, as an event of an unknown
 * kind is, so a newer control plane adds one without emptying the panel of an older page.
 *
 * @param body The response body.
 * @returns The environment.
 * @throws ApiError With status 502 when the body is not an environment.
 */
function parseEnvironment(body: unknown): Environment {
  if (!isRecord(body) || !Array.isArray(body.connectors)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return {
    connectors: body.connectors.filter(isConnector),
    agents: field(body, 'agents', arrayOf(isAgentInfo)),
    skills: field(body, 'skills', arrayOf(isSkillInfo)),
  };
}

/** Checks a value into an {@link AgentLoopOption}. */
const isAgentLoopOption: Guard<AgentLoopOption> = (value): value is AgentLoopOption =>
  isRecord(value) && isString(value.value) && isString(value.label) && isString(value.help);

/** Checks a value into an {@link AgentModel}. */
const isAgentModel: Guard<AgentModel> = (value): value is AgentModel =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.provider) &&
  isString(value.label) &&
  isNumber(value.context) &&
  isRecord(value.price) &&
  isNumber(value.price.input) &&
  isNumber(value.price.output) &&
  isStrings(value.can) &&
  isStrings(value.loops) &&
  isBoolean(value.featured);

/**
 * Reads what the person may run the agent on.
 *
 * A loop or a model of a shape this page does not know is left out, as a connector is, so one
 * odd entry of a provider's live list never empties the choice; the price is kept to what the
 * page shows, read and written.
 *
 * @param body The response body.
 * @returns The loops and the models.
 * @throws ApiError With status 502 when the body is not such an answer.
 */
export function parseAgentModels(body: unknown): AgentModels {
  if (
    !isRecord(body) ||
    !Array.isArray(body.loops) ||
    !isString(body.default_loop) ||
    !isString(body.default_model) ||
    !Array.isArray(body.models)
  ) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return {
    loops: body.loops.filter(isAgentLoopOption).map(({ value, label, help }) => ({ value, label, help })),
    default_loop: body.default_loop,
    default_model: body.default_model,
    models: body.models.filter(isAgentModel).map((model) => ({
      id: model.id,
      provider: model.provider,
      label: model.label,
      context: model.context,
      price: { input: model.price.input, output: model.price.output },
      can: model.can,
      loops: model.loops,
      featured: model.featured,
      locked: model.locked === true,
    })),
    locked_note: isString(body.locked_note) ? body.locked_note : '',
  };
}

/** Checks a value into a {@link MediaModel}. */
const isMediaModel: Guard<MediaModel> = (value): value is MediaModel =>
  isRecord(value) &&
  isString(value.id) &&
  isString(value.name) &&
  isString(value.by) &&
  isString(value.note) &&
  isBoolean(value.featured);

/**
 * Reads the models of one kind of media; a model of a shape this page does not know is left out.
 *
 * @param value The list as sent.
 * @returns The list.
 * @throws ApiError With status 502 when the value is not a list of models.
 */
function parseMediaList(value: unknown): MediaList {
  if (!isRecord(value) || !isString(value.default) || !Array.isArray(value.models)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return {
    default: value.default,
    models: value.models.filter(isMediaModel).map(({ id, name, by, note, featured }) => ({ id, name, by, note, featured })),
  };
}

/**
 * Reads the models videos and pictures can be made with.
 *
 * @param body The response body.
 * @returns The two lists.
 * @throws ApiError With status 502 when the body is not such an answer.
 */
export function parseMediaModels(body: unknown): MediaModels {
  if (!isRecord(body)) {
    throw new ApiError(502, 'The control plane sent a response this page does not understand.');
  }
  return { video: parseMediaList(body.video), image: parseMediaList(body.image) };
}

/**
 * Checks a whole response body into a type.
 *
 * @param body The parsed body.
 * @param guard The guard for the expected type.
 * @returns The body, typed.
 * @throws ApiError With status 502 when the body is not of that type.
 */
function expect<T>(body: unknown, guard: Guard<T>): T {
  if (guard(body)) {
    return body;
  }
  throw new ApiError(502, 'The control plane sent a response this page does not understand.');
}

/**
 * Reads one field of a response body.
 *
 * @param body The parsed body.
 * @param key The field's name.
 * @param guard The guard for the field's type.
 * @returns The field, typed.
 * @throws ApiError With status 502 when the body lacks the field or it is of another type.
 */
function field<T>(body: unknown, key: string, guard: Guard<T>): T {
  return expect(isRecord(body) ? body[key] : undefined, guard);
}

/**
 * Reads the control plane's explanation of a refusal.
 *
 * The existing routes say it as `error`, the studio's as `detail`, which is also what the web
 * framework answers a route it does not serve with; a `detail` that is not a string (a list of
 * validation failures) is left for the status to word.
 *
 * @param payload The parsed body of the refusal.
 * @returns The explanation, or `null` when the body has none.
 */
function refusalText(payload: unknown): string | null {
  if (!isRecord(payload)) {
    return null;
  }
  if (isString(payload.error)) {
    return payload.error;
  }
  return isString(payload.detail) ? payload.detail : null;
}

/** How long a request may take; a launch alone can take ten seconds. */
const REQUEST_TIMEOUT_MS = 45_000;

/** What a request that got no answer says, and one whose sign-in could not be read for want of one. */
const UNREACHABLE = 'Could not reach the control plane. Check your connection and try again.';

/** How long an upload may take, which a large video on a slow link needs. */
const UPLOAD_TIMEOUT_MS = 10 * 60_000;

/**
 * Builds the HTTP client of the control plane.
 *
 * @param baseUrl The API's base URL, with no trailing slash.
 * @param accessToken Returns the user's current Supabase access token, or `null` when signed out,
 *   and rejects where the sign-in cannot be read now, as when the auth server cannot be reached to
 *   refresh it. It is called on every request, so a token Supabase refreshed is the one sent.
 * @returns The client.
 */
export function createControlPlane(baseUrl: string, accessToken: () => Promise<string | null>): ControlPlane {
  /**
   * Reads the token a request is signed with.
   *
   * A sign-in that cannot be read now fails the request as one that got no answer, which the
   * studio retries and says nothing of until the connection counts as lost; only a sign-in that is
   * gone fails it as expired, which asks the person to sign in again.
   *
   * @returns The token.
   * @throws ApiError For a user who is no longer signed in, or a sign-in that cannot be read now.
   */
  async function signedToken(): Promise<string> {
    let token: string | null;
    try {
      token = await accessToken();
    } catch {
      throw new ApiError(NETWORK_ERROR, UNREACHABLE);
    }
    if (token === null) {
      throw new ApiError(401, 'Your sign-in has expired. Sign in again to continue.');
    }
    return token;
  }

  /**
   * Sends one request and returns its parsed body.
   *
   * @param method The HTTP method.
   * @param path The path under the base URL.
   * @param body The JSON body, a form for a multipart upload, or a file sent as it is, when the
   *   request has one.
   * @param authenticated Whether the request carries the user's token; only the health check
   *   does not.
   * @param signal Ends the request, in place of the time limit it has otherwise.
   * @returns The parsed response body, or `null` for an empty one.
   * @throws ApiError For a response outside the 2xx range, a request that got no response, a
   *   user who is no longer signed in, or a sign-in that cannot be read now.
   */
  async function request(method: string, path: string, body?: unknown, authenticated = true, signal?: AbortSignal): Promise<unknown> {
    const token = authenticated ? await signedToken() : null;
    const form = body instanceof FormData ? body : null;
    const file = body instanceof Blob ? body : null;
    let response: Response;
    try {
      response = await fetch(`${baseUrl}${path}`, {
        method,
        headers: {
          Accept: 'application/json',
          ...(token === null ? {} : { Authorization: `Bearer ${token}` }),
          // A form sets its own multipart type, boundary included; a file is sent under its own.
          ...(body === undefined || form !== null
            ? {}
            : { 'Content-Type': file === null ? 'application/json' : file.type || 'application/octet-stream' }),
        },
        body: form ?? file ?? (body === undefined ? null : JSON.stringify(body)),
        signal: signal ?? AbortSignal.timeout(form === null && file === null ? REQUEST_TIMEOUT_MS : UPLOAD_TIMEOUT_MS),
      });
    } catch {
      throw new ApiError(NETWORK_ERROR, UNREACHABLE);
    }
    const payload: unknown = response.status === 204 ? null : await response.json().catch(() => null);
    if (!response.ok) {
      throw new ApiError(
        response.status,
        refusalText(payload) ??
          (response.status === PAYMENT_REQUIRED
            ? 'You are out of credits.'
            : `The request failed with status ${response.status}.`),
      );
    }
    return payload;
  }

  /**
   * Sends a form whose upload the caller follows, and returns the parsed body.
   *
   * `fetch` says nothing of a body on its way, so this is `XMLHttpRequest`'s one use: its upload
   * reports the bytes sent, which the composer draws as each attachment's progress. Otherwise it
   * is {@link request}: the same token, the same time limit as any upload, and the same errors.
   *
   * @param path The path under the base URL.
   * @param form The form.
   * @param progress Told how much of the body has been sent, from 0 to 1.
   * @param signal Aborts the upload.
   * @returns The parsed response body.
   * @throws ApiError For a response outside the 2xx range, an upload aborted or cut off, a user
   *   who is no longer signed in, or a sign-in that cannot be read now.
   */
  async function upload(
    path: string,
    form: FormData,
    progress?: (fraction: number) => void,
    signal?: AbortSignal,
  ): Promise<unknown> {
    const token = await signedToken();
    const sent = await new Promise<XMLHttpRequest>((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open('POST', `${baseUrl}${path}`);
      xhr.setRequestHeader('Accept', 'application/json');
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);
      xhr.timeout = UPLOAD_TIMEOUT_MS;
      xhr.upload.addEventListener('progress', (event) => {
        if (event.lengthComputable && event.total > 0) {
          progress?.(event.loaded / event.total);
        }
      });
      xhr.addEventListener('load', () => {
        resolve(xhr);
      });
      const failed = (): void => {
        reject(new ApiError(NETWORK_ERROR, 'The upload was cut off. Check your connection and try again.'));
      };
      xhr.addEventListener('error', failed);
      xhr.addEventListener('timeout', failed);
      xhr.addEventListener('abort', () => {
        reject(new ApiError(NETWORK_ERROR, 'The upload was canceled.'));
      });
      if (signal?.aborted === true) {
        xhr.abort();
        return;
      }
      signal?.addEventListener(
        'abort',
        () => {
          xhr.abort();
        },
        { once: true },
      );
      xhr.send(form);
    });
    let payload: unknown;
    try {
      payload = sent.responseText === '' ? null : (JSON.parse(sent.responseText) as unknown);
    } catch {
      payload = null;
    }
    if (sent.status < 200 || sent.status >= 300) {
      throw new ApiError(sent.status, refusalText(payload) ?? `The upload failed with status ${sent.status}.`);
    }
    return payload;
  }

  /**
   * Builds the path of a project's route.
   *
   * @param projectId The project.
   * @param rest What follows the project's own path, with its leading slash.
   * @returns The path.
   */
  const projectPath = (projectId: string, rest = ''): string => `/v1/projects/${encodeURIComponent(projectId)}${rest}`;
  const memoryItemPath = (id: string): string => `/v1/memory/items/${encodeURIComponent(id)}`;
  const skillPath = (name: string): string => `/v1/memory/skills/${encodeURIComponent(name)}`;

  /**
   * Builds the path of the route that says who may open a published page.
   *
   * @param projectId The project.
   * @param name The page's name.
   * @returns The path.
   */
  const pageSharePath = (projectId: string, name: string): string =>
    projectPath(projectId, `/pages/${encodeURIComponent(name)}/share`);

  /**
   * Builds the path of a route of an app in the person's tab.
   *
   * @param projectId The project.
   * @param rest What follows `/browser`, with its leading slash.
   * @returns The path.
   */
  const browserPath = (projectId: string, rest: string): string => projectPath(projectId, `/browser${rest}`);

  /**
   * Builds the path of a file stored with the project for an app in the person's tab.
   *
   * @param projectId The project.
   * @param app The app.
   * @param name The file's name.
   * @returns The path.
   */
  const browserFilePath = (projectId: string, app: string, name: string): string =>
    browserPath(projectId, `/${encodeURIComponent(app)}/files/${encodeURIComponent(name)}`);

  /**
   * Builds the path of an asset's route.
   *
   * @param projectId The project.
   * @param assetId The asset.
   * @param rest What follows the asset's own path, with its leading slash.
   * @returns The path.
   */
  const assetPath = (projectId: string, assetId: string, rest = ''): string =>
    projectPath(projectId, `/library/${encodeURIComponent(assetId)}${rest}`);

  /**
   * Builds the path of a route of a project's socials.
   *
   * @param projectId The project.
   * @param rest What follows the project's socials' path, with its leading slash.
   * @returns The path.
   */
  const socialsPath = (projectId: string, rest = ''): string => projectPath(projectId, `/socials${rest}`);

  /**
   * Builds the path of one of a project's socials' route.
   *
   * @param projectId The project.
   * @param id The social.
   * @param rest What follows the social's own path, with its leading slash.
   * @returns The path.
   */
  const socialPath = (projectId: string, id: string, rest = ''): string =>
    socialsPath(projectId, `/${encodeURIComponent(id)}${rest}`);

  /**
   * Builds the path of a route of a project's ad accounts.
   *
   * @param projectId The project.
   * @param rest What follows the project's ad accounts' path, with its leading slash.
   * @returns The path.
   */
  const adsPath = (projectId: string, rest = ''): string => projectPath(projectId, `/ads${rest}`);

  return {
    health: async () => toHealth(expect(await request('GET', '/v1/health', undefined, false), isHealthReport)),
    me: async () => expect(await request('GET', '/v1/me'), isMe),
    updateMe: async (changes) => expect(await request('PATCH', '/v1/me', changes), isMe),
    agentModels: async () => parseAgentModels(await request('GET', '/v1/agent/models')),
    mediaModels: async () => parseMediaModels(await request('GET', '/v1/media/models')),
    sessionLink: async (id, stream) =>
      field(
        await request(
          'POST',
          `/v1/sessions/${encodeURIComponent(id)}/link`,
          stream === undefined ? undefined : { stream },
        ),
        'url',
        isWebUrl,
      ),
    stopSession: async (id) =>
      field(await request('DELETE', `/v1/sessions/${encodeURIComponent(id)}`), 'session', isSession),
    listApiKeys: async () => field(await request('GET', '/v1/api-keys'), 'keys', arrayOf(isApiKey)),
    createApiKey: async (name) => {
      const body = await request('POST', '/v1/api-keys', { name });
      return { key: field(body, 'key', isApiKey), secret: field(body, 'secret', isString) };
    },
    revokeApiKey: async (id) => {
      await request('DELETE', `/v1/api-keys/${encodeURIComponent(id)}`);
    },
    offers: async () => expect(await request('GET', '/v1/offers'), isOffers),
    checkout: async (order) => field(await request('POST', '/v1/billing/checkout', order), 'url', isWebUrl),
    changePlan: async (plan, interval) =>
      expect(await request('POST', '/v1/billing/change', { plan, interval }), isPlanChangeAnswer),
    billingPortal: async () => field(await request('POST', '/v1/billing/portal'), 'url', isWebUrl),
    syncBilling: async (sessionId) =>
      expect(
        await request('POST', '/v1/billing/sync', sessionId === undefined ? {} : { session_id: sessionId }),
        isMe,
      ),
    acceptUnrealLicense: async (version) =>
      expect(await request('POST', '/v1/me/licenses/unreal', { version }), isUnrealLicense),
    reportSource: async (report) => field(await request('POST', '/v1/me/source', report), 'source', isAccountSource),
    setAnthropicKey: async (key) =>
      field(await request('PUT', '/v1/me/anthropic-key', { key }), 'own_key', isOwnKey),
    removeAnthropicKey: async () => {
      await request('DELETE', '/v1/me/anthropic-key');
    },
    startChatGPTSignIn: async () => field(await request('POST', '/v1/me/chatgpt/sign-in'), 'url', isWebUrl),
    finishChatGPTSignIn: async (address) =>
      field(await request('POST', '/v1/me/chatgpt/callback', { url: address }), 'chatgpt', isChatGPTPlan),
    disconnectChatGPT: async () => {
      await request('DELETE', '/v1/me/chatgpt');
    },
    listSecrets: async () => field(await request('GET', '/v1/secrets'), 'secrets', arrayOf(isSecret)),
    setSecret: async (name, value) =>
      field(await request('PUT', `/v1/secrets/${encodeURIComponent(name)}`, { value }), 'secret', isSecret),
    removeSecret: async (name) => {
      await request('DELETE', `/v1/secrets/${encodeURIComponent(name)}`);
    },
    memory: async () => {
      const memory = toAccountMemory(await request('GET', '/v1/memory'));
      if (memory === null) {
        throw new ApiError(502, 'The control plane sent a response this page does not understand.');
      }
      return memory;
    },
    setMemorySettings: async (changes) =>
      expect(unwrapped(await request('PUT', '/v1/memory/settings', changes), 'settings'), isMemorySettings),
    addMemory: async (kind, text, source) =>
      expect(unwrapped(await request('POST', '/v1/memory/items', { kind, text, ...source }), 'memory'), isMemory),
    changeMemory: async (id, changes) =>
      expect(unwrapped(await request('PATCH', memoryItemPath(id), changes), 'memory'), isMemory),
    forgetMemory: async (id) => {
      await request('DELETE', memoryItemPath(id));
    },
    commentMemory: async (id, comment) => {
      const change = toMemoryChange(await request('POST', `${memoryItemPath(id)}/comment`, { comment }));
      if (change === null) {
        throw new ApiError(502, 'The control plane sent a response this page does not understand.');
      }
      return change;
    },
    forgetAllMemories: async () => {
      await request('DELETE', '/v1/memory/items');
    },
    readSkill: async (name) => expect(unwrapped(await request('GET', skillPath(name)), 'skill'), isSkill),
    saveSkill: async (name, fields) =>
      expect(unwrapped(await request('PUT', skillPath(name), fields), 'skill'), isSkill),
    deleteSkill: async (name) => {
      await request('DELETE', skillPath(name));
    },
    exportMemory: async () => expect(await request('GET', '/v1/memory/export'), isMemoryExport),
    listProjects: async () =>
      field(await request('GET', '/v1/projects'), 'projects', arrayOf(isProjectReport)).map(toProject),
    createProject: async (project) =>
      toProject(field(await request('POST', '/v1/projects', project), 'project', isProjectReport)),
    getProject: async (id) => toProject(field(await request('GET', projectPath(id)), 'project', isProjectReport)),
    markSeen: async (id) => {
      const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
      const body = timezone ? { timezone } : undefined;
      return toProject(field(await request('POST', projectPath(id, '/seen'), body), 'project', isProjectReport));
    },
    updateProject: async (id, changes) =>
      toProject(field(await request('PATCH', projectPath(id), changes), 'project', isProjectReport)),
    deleteProject: async (id) => {
      await request('DELETE', projectPath(id));
    },
    listEngines: async (projectId) =>
      field(await request('GET', projectPath(projectId, '/engines')), 'engines', arrayOf(isSession)),
    startEngine: async (projectId, launch) =>
      field(await request('POST', projectPath(projectId, '/engines'), launch), 'engine', isSession),
    unrealProjects: async (projectId, engineId) =>
      field(
        await request('GET', projectPath(projectId, `/engines/${encodeURIComponent(engineId)}/unreal-projects`)),
        'projects',
        arrayOf(isUnrealProject),
      ),
    engineClock: async (projectId, engineId) =>
      field(
        await request('GET', projectPath(projectId, `/engines/${encodeURIComponent(engineId)}/clock`)),
        'clock',
        isEngineClock,
      ),
    keepEngine: async (projectId, engineId) =>
      field(
        await request('POST', projectPath(projectId, `/engines/${encodeURIComponent(engineId)}/keep`)),
        'clock',
        isEngineClock,
      ),
    listEvents: async (projectId, after) =>
      parseEventPage(await request('GET', projectPath(projectId, `/events?after=${after}`))),
    listEventsBefore: async (projectId, before) =>
      parseEventPage(
        await request('GET', projectPath(projectId, before === null ? '/events?tail=true' : `/events?before=${before}`)),
      ),
    sendMessage: async (projectId, text, ui, priority, attachments, screen) =>
      expect(
        await request('POST', projectPath(projectId, '/messages'), {
          text,
          ...(ui === undefined ? {} : { ui }),
          ...(priority === undefined ? {} : { priority }),
          ...(attachments === undefined || attachments.length === 0 ? {} : { attachments }),
          ...(screen === undefined ? {} : { screen }),
        }),
        isSentMessage,
      ),
    previewTake: async (projectId, uiId, take) =>
      expect(await request('POST', projectPath(projectId, '/takes/preview'), { ui_id: uiId, take }), isTakePreview),
    attach: async (projectId, file, progress, signal) => {
      const form = new FormData();
      form.append('file', file, file.name);
      return field(await upload(projectPath(projectId, '/attachments'), form, progress, signal), 'asset', isAsset);
    },
    stopTurn: async (projectId) => {
      await request('POST', projectPath(projectId, '/stop'));
    },
    warmAgent: async (projectId) => {
      await request('POST', projectPath(projectId, '/warm'));
    },
    approve: async (projectId, approvalId, decision) =>
      field(
        await request('POST', projectPath(projectId, `/approvals/${encodeURIComponent(approvalId)}`), { decision }),
        'recorded',
        isBoolean,
      ),
    environment: async (projectId) => parseEnvironment(await request('GET', projectPath(projectId, '/environment'))),
    getLibrary: async (projectId) => expect(await request('GET', projectPath(projectId, '/library')), isLibrary),
    freshLink: async (projectId, url) =>
      field(await request('POST', projectPath(projectId, '/links'), { url }), 'url', isWebUrl),
    pictureLink: async (projectId, url) =>
      field(await request('POST', projectPath(projectId, '/links/picture'), { url }), 'url', nullable(isWebUrl)),
    madeWith: async (projectId, id) =>
      readMadeWith(await request('GET', projectPath(projectId, `/made-with/${encodeURIComponent(id)}`))),
    createAsset: async (projectId, asset) =>
      field(await request('POST', projectPath(projectId, '/library'), asset), 'asset', isAsset),
    uploadMedia: async (projectId, assetId, file) => {
      const form = new FormData();
      form.append('file', file, file.name);
      return field(await request('POST', assetPath(projectId, assetId, '/media'), form), 'asset', isAsset);
    },
    deleteAsset: async (projectId, assetId) => {
      await request('DELETE', assetPath(projectId, assetId));
    },
    setAssetStatus: async (projectId, assetId, status) =>
      field(await request('PATCH', assetPath(projectId, assetId), { status }), 'asset', isAsset),
    catalog: async (query) => expect(await request('GET', `/v1/catalog${readyMadeSearch(query)}`), isReadyMadePage),
    addFromCatalog: async (projectId, id, place) =>
      expect(await request('POST', projectPath(projectId, '/catalog'), { id, place }), isReadyMadeAdded),
    github: async () => {
      const report = expect(await request('GET', '/v1/github'), isGitHubReport);
      return {
        configured: report.configured,
        connected: report.connected,
        login: report.login ?? null,
        avatar_url: report.avatar_url ?? null,
      };
    },
    connectGitHub: async (returnTo) =>
      field(await request('POST', '/v1/github/connect', { return_to: returnTo }), 'url', isWebUrl),
    installGitHub: async (returnTo) =>
      field(await request('POST', '/v1/github/install', { return_to: returnTo }), 'url', isWebUrl),
    githubRepos: async () => field(await request('GET', '/v1/github/repos'), 'repos', arrayOf(isGitHubRepo)),
    disconnectGitHub: async () => {
      await request('DELETE', '/v1/github');
    },
    linkRepo: async (projectId, link) =>
      toProject(field(await request('POST', projectPath(projectId, '/github'), link), 'project', isProjectReport)),
    unlinkRepo: async (projectId, repo) =>
      toProject(
        field(
          await request(
            'DELETE',
            projectPath(projectId, repo === undefined ? '/github' : `/github?repo=${encodeURIComponent(repo)}`),
          ),
          'project',
          isProjectReport,
        ),
      ),
    epic: async () => {
      const report = expect(await request('GET', '/v1/epic'), isEpicReport);
      return {
        configured: report.configured,
        connected: report.connected,
        login: report.login ?? null,
        linked: report.linked,
        detail: report.detail ?? null,
      };
    },
    connectEpic: async (returnTo) =>
      field(await request('POST', '/v1/epic/connect', { return_to: returnTo }), 'url', isWebUrl),
    disconnectEpic: async () => {
      await request('DELETE', '/v1/epic');
    },
    socials: async (projectId) => parseSocials(await request('GET', socialsPath(projectId))),
    connectDiscordWebhook: async (projectId, url, name) =>
      field(
        await request('POST', socialsPath(projectId, '/discord/webhook'), name === undefined ? { url } : { url, name }),
        'social',
        isSocial,
      ),
    connectDiscord: async (projectId, returnTo) =>
      field(
        await request('POST', socialsPath(projectId, '/discord/connect'), { return_to: returnTo }),
        'url',
        isWebUrl,
      ),
    connectHostedSocial: async (projectId, network, returnTo) =>
      field(
        await request('POST', socialsPath(projectId, `/${network}/connect`), { return_to: returnTo }),
        'url',
        isWebUrl,
      ),
    syncSocials: async (projectId) => parseSocials(await request('POST', socialsPath(projectId, '/sync'))),
    socialsElsewhere: async (projectId) => parseSocialOffers(await request('GET', socialsPath(projectId, '/elsewhere'))),
    addSocialsFromElsewhere: async (projectId, ids) =>
      parseSocialsAdded(await request('POST', socialsPath(projectId, '/elsewhere'), { ids })),
    renameSocial: async (projectId, id, name) =>
      field(await request('PATCH', socialPath(projectId, id), { name }), 'social', isSocial),
    testSocial: async (projectId, id) => {
      const answer = expect(await request('POST', socialPath(projectId, id, '/test')), isSocialTest);
      return { social: answer.social, url: answer.url };
    },
    disconnectSocial: async (projectId, id) => {
      await request('DELETE', socialPath(projectId, id));
    },
    ads: async (projectId) => parseAds(await request('GET', adsPath(projectId))),
    connectAd: async (projectId, platform, returnTo) =>
      field(await request('POST', adsPath(projectId, `/${platform}/connect`), { return_to: returnTo }), 'url', isWebUrl),
    syncAds: async (projectId, platform) =>
      parseAds(await request('POST', adsPath(projectId, '/sync'), platform === undefined ? undefined : { platform })),
    disconnectAd: async (projectId, id) => {
      await request('DELETE', adsPath(projectId, `/${encodeURIComponent(id)}`));
    },
    adsPlan: async (projectId) => field(await request('GET', adsPath(projectId, '/plan')), 'plan', nullable(isAdsPlan)),
    saveAdsPlan: async (projectId, plan) => field(await request('PUT', adsPath(projectId, '/plan'), plan), 'plan', isAdsPlan),
    adsOverview: async (projectId) => expect(await request('GET', adsPath(projectId, '/overview')), isAdsOverview),
    adsDecisions: async (projectId, before, limit) => {
      const query = new URLSearchParams({ ...(before === undefined ? {} : { before }), limit: String(limit) });
      return expect(await request('GET', adsPath(projectId, `/decisions?${query.toString()}`)), isAdsDecisionPage);
    },
    schedule: async (projectId) => {
      const query = projectId === null ? '' : `?${new URLSearchParams({ project: projectId }).toString()}`;
      return parseSchedule(await request('GET', `/v1/schedule${query}`));
    },
    scheduleRuns: async (taskId, before) => {
      const query = before === undefined ? '' : `?${new URLSearchParams({ before }).toString()}`;
      const body = await request('GET', `/v1/schedule/${encodeURIComponent(taskId)}/runs${query}`);
      return { runs: field(body, 'runs', isList).map(toRun), more: field(body, 'more', isBoolean) };
    },
    createScheduled: async (projectId, fields) => toTask(await request('POST', projectPath(projectId, '/schedule'), fields)),
    updateScheduled: async (taskId, changes) =>
      toTask(await request('PATCH', `/v1/schedule/${encodeURIComponent(taskId)}`, changes)),
    runScheduled: async (taskId) => toTask(await request('POST', `/v1/schedule/${encodeURIComponent(taskId)}/run`)),
    deleteScheduled: async (taskId) => {
      await request('DELETE', `/v1/schedule/${encodeURIComponent(taskId)}`);
    },
    browserState: async (projectId, app, state, error) => {
      await request(
        'POST',
        browserPath(projectId, '/state'),
        error === undefined ? { app, state } : { app, state, error },
      );
    },
    browserClaim: async (projectId, id, client) =>
      field(
        await request('POST', browserPath(projectId, `/requests/${encodeURIComponent(id)}/claim`), { client }),
        'claimed',
        isBoolean,
      ),
    browserResult: async (projectId, id, client, result) => {
      await request('POST', browserPath(projectId, `/requests/${encodeURIComponent(id)}/result`), {
        client,
        ...result,
      });
    },
    browserPutFile: async (projectId, app, name, file, signal) => {
      await request('PUT', browserFilePath(projectId, app, name), file, true, signal);
    },
    browserReadFile: async (projectId, app, name) => {
      let url: string;
      try {
        url = field(await request('GET', browserFilePath(projectId, app, name)), 'url', isWebUrl);
      } catch (failure) {
        if (isMissing(failure)) {
          return null;
        }
        throw failure;
      }
      // The address is signed, so it is read as it is, with no sign-in of this page's.
      const response = await fetch(url, { signal: AbortSignal.timeout(UPLOAD_TIMEOUT_MS) }).catch(() => null);
      if (response?.ok !== true) {
        throw new ApiError(response?.status ?? NETWORK_ERROR, `Could not read ${name} from the project’s storage.`);
      }
      return response.arrayBuffer();
    },
    getGame: async (projectId) => {
      const answer = expect(await request('GET', projectPath(projectId, '/game')), isGameAnswer);
      return {
        game: answer.game === null ? null : toGame(answer.game),
        now: answer.now,
        ...(answer.share === undefined ? {} : { share: answer.share }),
      };
    },
    shareGame: async (projectId) => expect(await request('POST', projectPath(projectId, '/game/share')), isGameShare),
    stopSharingGame: async (projectId) => {
      await request('DELETE', projectPath(projectId, '/game/share'));
    },
    readPageShare: async (projectId, name) => expect(await request('GET', pageSharePath(projectId, name)), isPageShare),
    sharePage: async (projectId, name) => expect(await request('POST', pageSharePath(projectId, name)), isPageLink),
    stopSharingPage: async (projectId, name) => {
      await request('DELETE', pageSharePath(projectId, name));
    },
    getWeb: async (projectId) => toWebRead(await request('GET', projectPath(projectId, '/web'))),
    publishWeb: async (projectId) => toWebRead(await request('POST', projectPath(projectId, '/web/publish'))),
    openUnrealEditor: async (projectId, tier) =>
      expect(
        await request('POST', projectPath(projectId, '/unreal/editor'), tier === undefined ? {} : { tier }),
        isUnrealEditorAnswer,
      ),
    closeUnrealEditor: async (projectId) =>
      expect(await request('DELETE', projectPath(projectId, '/unreal/editor')), isUnrealEditorAnswer),
  };
}
