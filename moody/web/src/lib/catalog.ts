/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The product catalog, the one source of every app, tier, region, price, and the brand name.
 *
 * The plans are the exception: they are on sale at run time (the control plane's offers), so the
 * catalog's plans are the build's snapshot of them where the build could read one, and
 * `catalog.json`'s seed otherwise ({@link catalog}).
 *
 * `catalog.json` sits beside this package and the control plane reads the same file, so nothing
 * here or in a component repeats a value from it: a plan's or a pack's price is the catalog's, and
 * the brand is `catalog.brand`. A machine's price in credits is not in the file: it is the tier's
 * cost under the margin the control plane applies now, which its health reports as credits an hour
 * by tier (`Health.rates`), so every page that names it reads it from there and shows a dash until
 * it has. The compiler checks the file
 * against {@link Catalog} at the import, so a change of its shape fails the build instead of
 * rendering a hole.
 * @module
 */
import raw from '../../../catalog.json';
import { isOffers } from './offers';

/**
 * The license a person brings for an app of status `byol`, and how they link it.
 *
 * The control plane reads the same entry: where the person asks for the part of the app on this
 * license before it is linked, the agent gives these steps.
 */
export interface AppLicense {
  /** What the license is, as a badge names it, such as "Your Epic account". */
  label: string;
  /** The maker's page on linking it. */
  url: string;
  /** The steps that link it, in order, each a sentence. */
  steps: string[];
}

/** An app a session can run. */
export interface CatalogApp {
  /** The identifier the control plane takes, and the stem of the app's art and logo files. */
  id: string;
  /** The app's display name. */
  name: string;
  /** The version offered, or an empty string while none is. */
  version: string;
  /**
   * `available` for an app anyone can launch, `team` for one only the team's accounts can (an app whose
   * license is the user's own, such as Nuke), `byol` for one anyone can launch whose licensed part
   * comes once they have linked their own license for it ({@link CatalogApp.license}: Unreal
   * Engine's editor), `next` for the one being built now, `soon` for the rest.
   */
  status: string;
  /** One sentence on what the app is for. */
  tagline: string;
  /** The CSS color the app's card is tinted with. */
  accent: string;
  /** The disciplines the app serves, by {@link Discipline} identifier. */
  disciplines: string[];
  /** Where the app comes from: its open-source repository or its maker's page. */
  source: string;
  /** The license a person brings, for an app of status `byol`. */
  license?: AppLicense;
  /**
   * The least system memory, in gigabytes, a tier needs for the app to start on it (Unreal Engine
   * builds and packages games in 16); any tier where left out.
   */
  min_memory_gb?: number;
  /**
   * The tier the app starts on unless the person picks another, by {@link Tier} identifier (Unreal
   * Engine's is a machine with no GPU, which builds without the editor's picture); where left out,
   * or where that tier is not open, the first open tier with a GPU.
   */
  default_tier?: string;
  /**
   * The app's build for the browser, for one that can run in the person's own tab with no machine:
   * the release it is taken from and the hash of that release's archive, which the site's build
   * fetches by (`scripts/engines.ts`).
   */
  browser?: BrowserBuild;
  /** The archive of recordings the app's page loads from beside the program, as it needs them (`scripts/engines.ts`). */
  bank?: BankBuild;
  /**
   * `false` for an app that runs in the person's browser and on no machine, which its entry's
   * {@link CatalogApp.browser} then builds: it is offered no machine, price, or image
   * ({@link runsOnMachine}). Left out for every other app.
   */
  machine?: boolean;
  /**
   * Where in the person's tab the app runs, for one that is not a fetched build: `game` for a game
   * the site ships itself, which plays in the game frame (`studio/gameEngine.ts`) and is never
   * started, since a project whose kind names it ({@link Kind.app}) has it from the start.
   */
  tab?: string;
}

/** The pin of an app's recordings. */
export interface BankBuild {
  /** The archive's own version. */
  version: string;
  /** The SHA-256 of the archive, in hexadecimal. */
  sha256: string;
}

/** The pin of an app's build for the browser. */
export interface BrowserBuild {
  /** The release's version. */
  version: string;
  /** The SHA-256 of the release's archive of the build, in hexadecimal. */
  sha256: string;
  /**
   * The ending of the app's own project file (`fcproj`), which a project's first save in the tab is
   * named with: the app's Save As writes the format its name ends in, and nothing the running app
   * says names its own format. Left out for an app with no Save (LightCraft keeps its library in
   * the browser's storage) and for one whose own Save names an untitled project itself.
   */
  project?: string;
}

/** What a discipline's opening card says of one of its formats, the project's kind. */
export interface Kind {
  /** What the kind is, in a line. */
  note: string;
  /** Its icon, by name in the catalog's {@link Catalog.icons}. */
  icon: string;
  /** The library's first sections for a project of the kind, where they differ from the discipline's. */
  sections?: string[];
  /** The app a project of the kind shows on its Screen from the start, by {@link CatalogApp} identifier. */
  app?: string;
}

/**
 * A top-level creative discipline: what a person makes, independent of the software that makes it.
 *
 * A project belongs to one, and its engines are the apps an agent reaches for there.
 */
export interface Discipline {
  /** The identifier a project carries. */
  id: string;
  /** The display name. */
  name: string;
  /** The kinds of work it covers, shown small under the name and offered when a project starts. */
  formats: string[];
  /** One sentence on what is made there. */
  blurb: string;
  /** The apps it uses, by {@link CatalogApp} identifier, the first the main one. */
  engines: string[];
  /**
   * What a project of the discipline is asked first when it starts without a format: the title of
   * the card that asks its kind. A discipline without one asks nothing.
   */
  opening?: string;
  /**
   * What that card says of each format, by the format's name. A name another discipline's kinds
   * use reads as `undefined` here, which is how the catalog's file types them together.
   */
  kinds?: Record<string, Kind | undefined>;
  /** The agent's skill that opens a project of each kind with a card of its own. */
  opening_skill?: string;
  /** The library's first sections for a project of the discipline. */
  sections?: string[];
  /**
   * What an empty project of the discipline offers to start from, by format, with `""` for every
   * format that has none of its own; the catalog's own where left out ({@link startsFor}).
   */
  starts?: Record<string, Start[] | undefined>;
}

/** One ready thing an empty project offers: pressing it asks for something that shows a result soon. */
export interface Start {
  /** What the button says. */
  label: string;
  /** The message it sends, or puts beside the file it asks for. */
  ask: string;
  /**
   * The files it works on, as a file input's `accept` (`.py,.blend,.glb`, `image/*`): pressing it
   * asks for one first. Left out for a start that needs none.
   */
  accept?: string;
}

/** One card of what a shortcut will offer: a tool that may come, and what it is for. */
export interface ShortcutPreview {
  /** The tool's name. */
  name: string;
  /** What it is for, in a line. */
  line: string;
  /** Where it stands, in a word: "Soon" for one being prepared, "Exploring" for one still looked into. */
  tag: string;
  /** The card's picture, by its file under the site's media. */
  image: string;
}

/**
 * A shortcut into a new project: a kind of work by its everyday name, which the studio's sidebar
 * lists under Create.
 *
 * One that is `available` names the discipline its project belongs to and, where its name means
 * one, the format; one that names no format leaves that choice to the person. One that is `soon`
 * is announced with nothing behind it yet and starts nothing; what it shows instead is its
 * `preview`, where it has one.
 */
export interface Shortcut {
  /** The identifier, which also picks the icon of a shortcut that has one of its own. */
  id: string;
  /** What the sidebar calls it, such as "Video". */
  label: string;
  /** `available` for one a project starts from today, `soon` for one that is only announced. */
  status: string;
  /** The discipline its project belongs to, by {@link Discipline} identifier. */
  discipline?: string;
  /** The format its project starts with, for a shortcut whose name means one. */
  format?: string;
  /** What to expect of one that is not available yet, as cards. */
  preview?: ShortcutPreview[];
}

/** One of the finer creative categories, each under a {@link Discipline}. */
export interface Category {
  /** The identifier. */
  id: string;
  /** The display name. */
  name: string;
  /** The discipline it belongs to. */
  discipline: string;
  /** What is made there, as a phrase. */
  creations: string;
  /** The apps it uses, by {@link CatalogApp} identifier. */
  engines: string[];
}

/** An answer to how a person found the product. */
export interface SignupSource {
  /** The identifier the control plane keeps. */
  id: string;
  /** The answer as shown. */
  name: string;
}

/** The identifier of the answer that is written in rather than picked. */
export const OTHER_SOURCE = 'other';

/**
 * Something an agent is doing, as the page shows it: the pixel eyes play the expression of the
 * same identifier (`lib/moodyEyes.ts`) beside this label.
 *
 * The control plane reads the same list: a tool's definition and a subagent's card name one of
 * these identifiers.
 */
export interface Activity {
  /** The identifier an event carries, and the name of the eyes' expression. */
  id: string;
  /** What the page calls it, such as "Searching". */
  label: string;
}

/** A size of workstation. */
export interface Tier {
  /** The identifier the control plane takes. */
  id: string;
  /** The tier's display name. */
  name: string;
  /** The GPU model, or `null` for a tier that renders in software. */
  gpu: string | null;
  /** Video memory, in gigabytes. */
  vram_gb: number;
  /** Virtual CPU cores. */
  cpu: number;
  /** System memory, in gigabytes. */
  memory_gb: number;
  /**
   * What the machine costs Moody an hour, in US dollars. A person is never shown it: their price
   * is the control plane's live rate ({@link minutesOn}).
   */
  cost_usd_hour: number;
  /** One line on what the tier suits. */
  blurb: string;
}

/** A place a session can run. */
export interface Region {
  /** The identifier the control plane takes. */
  id: string;
  /** The region's display name. */
  name: string;
}

/** A bundle of credits sold at once. */
export interface CreditPack {
  /** The identifier the checkout takes. */
  id: string;
  /** Credits the pack adds to the balance. */
  credits: number;
  /** The pack's price, in US dollars. */
  usd: number;
}

/**
 * A plan: paid by the month, giving a weekly allowance of credits that resets each week and does
 * not carry over. Top-ups are extra credits, spent once the week's allowance is.
 */
export interface Plan {
  /** The identifier the checkout takes, and the account's `plan.id`. */
  id: string;
  /** The plan's display name. */
  name: string;
  /** Its price a month, in US dollars. */
  usd: number;
  /**
   * The credits its allowance gives each week, on either interval: the one figure a plan's credits
   * are set by, as the plan version's `week_credits` is on the control plane. Where a monthly
   * figure is needed, it is worked out from this one ({@link monthCredits}).
   */
  week_credits: number;
  /** Who it suits, in a line. */
  blurb: string;
  /** Whether it is the one offered first, quietly marked. */
  featured?: boolean;
}

/**
 * Something Moody charges for at its cost plus a margin: the agent's work, generated media, outside
 * tools, or machines. The control plane applies the margin that applies now, which an operator may
 * have changed; the catalog holds the default.
 */
export interface MarginItem {
  /** The identifier a charge names its item by. */
  id: string;
  /** What it is called. */
  name: string;
  /** What it covers, in a line. */
  about: string;
  /** The default margin, in percent of the cost. */
  percent: number;
}

/**
 * A network a person's agents can post to, as the Socials panel offers it.
 *
 * Which ways a deployment can connect it are the control plane's to say (`Health.socials`); the
 * catalog says only which networks there are, in the order they are offered, and which are open yet.
 */
export interface SocialNetwork {
  /** The identifier a social names its network by, and its mark's (`studio/SocialMarks.tsx`). */
  id: string;
  /** The network's name. */
  name: string;
  /** `available` for a network that can be connected, `soon` for one that is only announced. */
  status: string;
}

/**
 * An ad platform a project's agent can read and manage campaigns on, as the Socials panel's Ads
 * group offers it.
 *
 * Which ways a deployment can connect it, and for whom, are the control plane's to say (`Health.ads`,
 * `Me.ads_open`); the catalog says only which platforms there are, in the order they are offered, and
 * which are open yet.
 */
export interface AdPlatformEntry {
  /** The identifier an ad account names its platform by, and its mark's (`studio/SocialMarks.tsx`). */
  id: string;
  /** The platform's name, such as "Meta Ads". */
  name: string;
  /** `available` for a platform that can be connected, `soon` for one that is only announced. */
  status: string;
}

/** One of the values a setting of kind `choice` offers. */
export interface SettingOption {
  /** The value the control plane keeps. */
  value: string;
  /** What the page calls it. */
  label: string;
}

/**
 * A setting of the person's account: a plain switch, a choice, or a model.
 *
 * The control plane reads the same entries: it keeps what a person changed and refuses an id or a
 * value they do not offer, so a new setting is an entry here and the code that reads it.
 */
export interface Setting {
  /** The identifier its value is kept under. */
  id: string;
  /** The tab of Settings it sits on, by the tab's name as shown. */
  tab: string;
  /** What the setting is, as its control is labeled. */
  label: string;
  /** One line on what it changes. */
  help: string;
  /**
   * `toggle` for a switch, on or off; `choice` for one of {@link Setting.options}; `model` for a
   * model the agent runs on, by its identifier, or the empty string for the deployment's default;
   * or `media_model` for the model videos or pictures are made with, or the empty string for
   * Moody's choice. The models of the last two are the control plane's, not the catalog's, since
   * they depend on what the deployment can reach (`GET /v1/agent/models`, `GET /v1/media/models`).
   */
  kind: string;
  /** What a `media_model` setting's model makes, `video` or `image` ({@link mediaKind}). */
  makes?: string;
  /** What a `choice` offers. */
  options?: SettingOption[];
  /** The value that applies until the person changes it. */
  default: boolean | string;
  /**
   * For a setting that chooses between engines: the app each value stands for, a toggle's under
   * `on` and `off` and a choice's under its options' values ({@link settingApp}).
   */
  apps?: Record<string, string>;
  /**
   * The skill each of its values asks the agent to follow, where the setting changes how the
   * agent works, listed as `apps` is. The control plane tells the agent; the page only shows the
   * setting.
   */
  skills?: Record<string, string>;
}

/**
 * What a `media_model` setting's model makes, as the list of the models on offer names it.
 *
 * @param setting The setting.
 * @returns `video` or `image`, or `undefined` where the catalog says neither.
 */
export function mediaKind(setting: Setting): 'video' | 'image' | undefined {
  return setting.makes === 'video' || setting.makes === 'image' ? setting.makes : undefined;
}

/** A loop the agent can run on: the Claude Agent SDK's, or Moody's own. */
export interface AgentLoop {
  /** The value the setting that chooses it keeps ({@link AGENT_LOOP_SETTING}). */
  value: string;
  /** What the page calls it, such as "Claude Code". */
  label: string;
  /** One line on what running on it means. */
  help: string;
}

/** What a model costs, in US dollars per million tokens. */
export interface ModelPrice {
  /** A million tokens read. */
  input: number;
  /** A million tokens written. */
  output: number;
  /** A million tokens read from the cache, for a model that caches. */
  cache_read?: number;
  /** A million tokens written to the cache. */
  cache_write?: number;
}

/** Who serves models: its key, its address, and the model a subagent of each tier runs on. */
export interface AgentProvider {
  /** The identifier a model names its provider by. */
  id: string;
  /** What the page calls it, such as "Anthropic". */
  label: string;
  /**
   * The model a subagent runs on, by its tier (`balanced`, `light`): an identifier, or `inherit`
   * for the model of the agent that started it.
   */
  tiers: Record<string, string>;
  /** The provider's API, for one the control plane reaches at an address of its own. */
  base_url?: string;
  /** Where the provider lists its models, for one whose list is read live. */
  models_url?: string;
}

/**
 * A model the catalog features, which Settings offers first.
 *
 * A model of a provider whose models are listed here alone (Anthropic) is described in full; one
 * of a provider whose list is read live (OpenRouter) names only its identifier and provider, and
 * the control plane takes the rest from that list.
 */
export interface FeaturedModel {
  /** The model as its provider names it, such as `claude-sonnet-5-5`. */
  id: string;
  /** Its provider, by {@link AgentProvider} identifier. */
  provider: string;
  /** What the page calls it, such as "Claude Sonnet 5.5". */
  label?: string;
  /** How many tokens it reads at once. */
  context?: number;
  /** How many tokens it writes in one answer. */
  max_output?: number;
  /** What it costs. */
  price?: ModelPrice;
  /** What it can do, such as `tools` or `images`. */
  can?: string[];
  /** The reasoning efforts it accepts, highest first. */
  efforts?: string[];
}

/** What the agent can run on: its loops, its providers, and the models the catalog features. */
export interface AgentCatalog {
  /** The model a turn runs on where the deployment and the person name none. */
  default_model: string;
  /** The loops, in the order Settings offers them. */
  loops: AgentLoop[];
  /** The providers. */
  providers: AgentProvider[];
  /** The featured models, in the order Settings offers them. */
  models: FeaturedModel[];
}

/**
 * What the free sign-up credits open beyond the agent's own work and pictures (`free.py` in the
 * control plane holds them to it).
 */
export interface FreeTaste {
  /** How many videos with sound. */
  clips: number;
  /** The longest one, in seconds. */
  clip_seconds: number;
  /** The resolution they are made at. */
  clip_resolution: string;
  /** Minutes of each app's live machine, by app. */
  engine_minutes: Record<string, number | undefined>;
}

/** The shape of `catalog.json`. */
export interface Catalog {
  /** The product's name. */
  brand: string;
  /**
   * The name a project has until one is inferred from the person's first message: the control
   * plane gives it to a project made without a name, and the sidebar shows it meanwhile.
   */
  untitled: string;
  /** What one credit is worth, in US dollars. */
  credit_usd: number;
  /** Credits a new account starts with. */
  signup_credits: number;
  /** What the free sign-up credits open. */
  free: FreeTaste;
  /**
   * The answers a new account is offered to "How did you find" the product, in the order they are
   * shown (`studio/SourceQuestion.tsx`); the one of id {@link OTHER_SOURCE} asks where.
   */
  signup_sources: SignupSource[];
  /** What an agent can be shown doing, each an expression of the pixel eyes. */
  activities: Activity[];
  /** The twelve top-level disciplines, in the order they are shown. */
  disciplines: Discipline[];
  /** What an empty project offers to start from, in a discipline that names no starts of its own. */
  starts: Start[];
  /** The shortcuts into a new project, in the order the sidebar lists them. */
  shortcuts: Shortcut[];
  /** The finer categories, each under a discipline. */
  categories: Category[];
  /** Every app, offered or announced. */
  apps: CatalogApp[];
  /** Every tier, cheapest first. */
  tiers: Tier[];
  /** The settings of a person's account, each a switch, a choice, or a model, in the order they are shown. */
  settings: Setting[];
  /** What the agent can run on. */
  agent: AgentCatalog;
  /** Every region, the automatic choice among them. */
  regions: Region[];
  /** Every top-up, smallest first; sold only to an account with a plan. */
  credit_packs: CreditPack[];
  /** The plans, smallest first, each with its weekly allowance. */
  plans: Plan[];
  /** What is charged at cost plus a margin, with each default margin. */
  margins: MarginItem[];
  /** The networks the Socials panel offers, in the order it offers them. */
  socials: SocialNetwork[];
  /** The ad platforms the Socials panel's Ads group offers, in the order it offers them; none where the catalog lists none. */
  ads?: AdPlatformEntry[];
  /**
   * Pixel icons by name, each twelve rows of twelve cells written as `0` and `1`. A discipline's
   * kinds name theirs here, and the control plane puts the rows on the card that asks the kind.
   */
  icons: Record<string, string[]>;
}

/**
 * Reads the build's snapshot of the offers, `offers.snapshot.json` beside this module, which
 * `scripts/offers.ts` writes from the control plane's `GET /v1/offers` before the site is built and
 * which git ignores.
 *
 * A glob rather than an import, so a checkout that never ran the script still builds. Vite replaces
 * the call with the file's contents at build time; a bundle Vite did not make (the checks that run
 * under Node, such as `format.test.ts`) has no `import.meta.glob`, so the call throws there and the
 * catalog keeps `catalog.json`'s plans.
 *
 * @returns The snapshot's contents by path: one entry, or none where the build had no snapshot.
 */
function readSnapshots(): Record<string, unknown> {
  try {
    return import.meta.glob<unknown>('./offers.snapshot.json', { eager: true, import: 'default' });
  } catch {
    return {};
  }
}

/**
 * The plans on sale as the build's snapshot of the offers lists them: each at its monthly list
 * price and its credits a week, the facts the prerendered pages state in prose. A promotion is time
 * limited and never written into a page, so the snapshot's are left out, and so is the annual price,
 * which the pricing page shows once the live offers have arrived.
 *
 * @returns The plans, or `null` where the build has no snapshot or it is not the offers' shape.
 */
function snapshotPlans(): Plan[] | null {
  const snapshot = Object.values(readSnapshots())[0];
  if (!isOffers(snapshot) || snapshot.plans.length === 0) {
    return null;
  }
  return snapshot.plans.map((plan) => ({
    id: plan.id,
    name: plan.name,
    usd: plan.prices.month.list_cents / 100,
    week_credits: plan.credits_per_week,
    blurb: plan.blurb,
    ...(plan.featured ? { featured: true } : {}),
  }));
}

/**
 * The catalog: `catalog.json`, whose plans are replaced by the build's snapshot of the plans on sale
 * where the build had one ({@link snapshotPlans}), so every page that quotes a plan's price quotes
 * the one the control plane sold when the site was built.
 */
export const catalog: Catalog = { ...raw, plans: snapshotPlans() ?? raw.plans };

/** The product's name. */
export const brand: string = catalog.brand;

/** The region that leaves the placement to the control plane, the launch form's default. */
export const AUTO_REGION = 'auto';

/** The setting that chooses the loop the agent runs on, one of the catalog's {@link AgentCatalog.loops}. */
export const AGENT_LOOP_SETTING = 'agent_loop';

/** The setting that chooses the model the agent runs on, of kind `model`. */
export const AGENT_MODEL_SETTING = 'agent_model';

/**
 * Looks a loop of the agent up by the value its setting keeps.
 *
 * @param value The loop's value, as a setting or a `usage` event names it.
 * @returns The loop, or `undefined` for one the catalog does not list.
 */
export function findLoop(value: string): AgentLoop | undefined {
  return catalog.agent.loops.find((loop) => loop.value === value);
}

/**
 * Looks a featured model up by its identifier.
 *
 * @param id The model's identifier.
 * @returns The catalog's entry, or `undefined` for a model the catalog does not feature.
 */
export function featuredModel(id: string): FeaturedModel | undefined {
  return catalog.agent.models.find((model) => model.id === id);
}

/**
 * Looks a provider of models up by its identifier.
 *
 * @param id The provider's identifier, as a model names it.
 * @returns The provider, or `undefined` for one the catalog does not list.
 */
export function findProvider(id: string): AgentProvider | undefined {
  return catalog.agent.providers.find((provider) => provider.id === id);
}

/**
 * Minutes without activity after which a session shuts itself down.
 *
 * The control plane enforces it; the pages only say so, and all of them say it from here.
 */
export const IDLE_SHUTDOWN_MINUTES = 10;

/**
 * Whether an app can be launched today.
 *
 * @param app The catalog app.
 * @returns `true` for an available app, `false` for one that is only announced.
 */
export function isAvailable(app: CatalogApp): boolean {
  return app.status === 'available';
}

/**
 * The app a value of a setting stands for.
 *
 * @param setting The catalog's setting.
 * @param value One of its values.
 * @returns The app's identifier, or `undefined` where the setting chooses between no apps or names
 *   none for the value.
 */
export function settingApp(setting: Setting, value: boolean | string): string | undefined {
  const key = setting.kind === 'toggle' ? (value === true ? 'on' : 'off') : String(value);
  return setting.apps !== undefined && Object.hasOwn(setting.apps, key) ? setting.apps[key] : undefined;
}

/**
 * Whether an app has a part on a license the person brings, which comes once they have linked it.
 *
 * @param app The catalog app.
 * @returns `true` for an app of status `byol`.
 */
export function isOwnLicense(app: CatalogApp): boolean {
  return app.status === 'byol';
}

/**
 * What an app of status `byol` is labeled with: the license the person brings.
 *
 * @param app The catalog app.
 * @returns The license's label, such as "Your Epic account", or a phrase for an app whose entry names none.
 */
export function ownLicenseLabel(app: CatalogApp): string {
  return app.license?.label ?? 'Your own license';
}

/**
 * Whether an app can run on a machine: every app but one whose entry says `machine` is `false`,
 * which runs in the person's browser alone.
 *
 * @param app The app.
 * @returns `false` for an app that runs on no machine.
 */
export function runsOnMachine(app: CatalogApp): boolean {
  return app.machine !== false;
}

/** The apps a session can run today, in catalog order. */
export const liveApps: CatalogApp[] = catalog.apps.filter(isAvailable);

/** The apps announced but not offered yet, in catalog order. */
export const upcomingApps: CatalogApp[] = catalog.apps.filter((app) => !isAvailable(app));

/** The regions a user can name, without the automatic choice. */
export const namedRegions: Region[] = catalog.regions.filter((region) => region.id !== AUTO_REGION);

/**
 * Looks a plan up by the identifier an account carries.
 *
 * @param id The plan's identifier.
 * @returns The plan, or `undefined` for one the catalog no longer lists.
 */
export function findPlan(id: string): Plan | undefined {
  return catalog.plans.find((plan) => plan.id === id);
}

/** Weeks in a year, over months in a year: what turns a weekly figure into a month's. */
const WEEKS_A_MONTH = 52 / 12;

/**
 * What a plan's weekly allowance comes to over a month, as the control plane reckons it where it
 * needs a monthly figure: its credits a week times 52 over 12. Nothing adds credits by the month,
 * so this is a comparison with a price a month and never shown as credits a plan gives.
 *
 * @param plan The plan.
 * @returns Credits, not rounded.
 */
export function monthCredits(plan: Pick<Plan, 'week_credits'>): number {
  return plan.week_credits * WEEKS_A_MONTH;
}

/**
 * How long a balance lasts on a machine at its live rate.
 *
 * @param credits The balance, which may be fractional.
 * @param hourCredits What the machine costs an hour, in credits, as the control plane's health reports it.
 * @returns Whole minutes of machine time; none for a balance at or below zero or a rate that is not positive.
 */
export function minutesOn(credits: number, hourCredits: number): number {
  return credits > 0 && hourCredits > 0 ? Math.floor((credits * 60) / hourCredits) : 0;
}

/**
 * Looks an app up by the identifier a session carries.
 *
 * @param id The app identifier.
 * @returns The app, or `undefined` for one the catalog no longer lists.
 */
export function findApp(id: string): CatalogApp | undefined {
  return catalog.apps.find((app) => app.id === id);
}

/**
 * Looks a social network up by its identifier.
 *
 * @param id The network's identifier, as a social names it.
 * @returns The network, or `undefined` for one the catalog does not list.
 */
export function findSocialNetwork(id: string): SocialNetwork | undefined {
  return catalog.socials.find((network) => network.id === id);
}

/** The ad platforms the Socials panel's Ads group offers, in the catalog's order. */
export const adPlatforms: readonly AdPlatformEntry[] = catalog.ads ?? [];

/**
 * Looks an ad platform up by its identifier.
 *
 * @param id The platform's identifier, as an ad account names it.
 * @returns The platform, or `undefined` for one the catalog does not list.
 */
export function findAdPlatform(id: string): AdPlatformEntry | undefined {
  return adPlatforms.find((platform) => platform.id === id);
}

/**
 * Whether a tier can run an app: one with at least the memory the app needs, with a GPU or not.
 *
 * @param tier The tier.
 * @param app The app.
 * @returns `true` where the app can start on the tier.
 */
export function tierFits(tier: Tier, app: CatalogApp): boolean {
  return tier.memory_gb >= (app.min_memory_gb ?? 0);
}

/**
 * The tier the Unreal Editor opens on: the cheapest open tier with a GPU that fits the app, as the
 * control plane picks it when none is named (`editor_tiers()`). The studio names it in the request
 * too, so the price its confirmation states is the price of the machine that starts.
 *
 * @param app The app, Unreal Engine.
 * @param open The tiers the control plane lists as open, or `null` where it lists none (all are).
 * @returns The tier, or `undefined` where no tier with a GPU is open.
 */
export function editorTier(app: CatalogApp, open: readonly string[] | null): Tier | undefined {
  return catalog.tiers
    .filter((tier) => tier.gpu !== null && tierFits(tier, app) && (open === null || open.includes(tier.id)))
    .sort((a, b) => a.cost_usd_hour - b.cost_usd_hour)[0];
}

/**
 * The tier an app goes back to when the Unreal Editor closes, and starts on by default: the
 * catalog's {@link CatalogApp.default_tier} where it is open and fits.
 *
 * @param app The app.
 * @param open The tiers the control plane lists as open, or `null` where it lists none (all are).
 * @returns The tier, or `undefined` where the app names none or it is not open.
 */
export function defaultTier(app: CatalogApp, open: readonly string[] | null): Tier | undefined {
  const tier = app.default_tier === undefined ? undefined : findTier(app.default_tier);
  return tier !== undefined && tierFits(tier, app) && (open === null || open.includes(tier.id)) ? tier : undefined;
}

/**
 * What the page calls an activity.
 *
 * @param id The activity's identifier, as an event names it.
 * @returns Its catalog label, or `undefined` for one the catalog does not list.
 */
export function activityLabel(id: string): string | undefined {
  return catalog.activities.find((activity) => activity.id === id)?.label;
}

/**
 * Looks a discipline up by the identifier a project carries.
 *
 * @param id The discipline identifier.
 * @returns The discipline, or `undefined` for one the catalog no longer lists.
 */
export function findDiscipline(id: string): Discipline | undefined {
  return catalog.disciplines.find((discipline) => discipline.id === id);
}

/**
 * What an empty project offers to start from: its format's ready starts, else its discipline's,
 * else the catalog's own.
 *
 * @param disciplineId The project's discipline.
 * @param format The project's format, or `""`.
 * @returns The starts.
 */
export function startsFor(disciplineId: string, format: string): Start[] {
  const starts = findDiscipline(disciplineId)?.starts;
  return starts?.[format] ?? starts?.[''] ?? catalog.starts;
}

/**
 * Whether a project of a discipline is asked its kind when it starts without a format.
 *
 * @param discipline The discipline.
 * @returns `true` for one the catalog gives an opening question and formats to answer it with.
 */
export function asksKind(discipline: Discipline): boolean {
  return discipline.opening !== undefined && discipline.formats.length > 0;
}

/** The value of {@link CatalogApp.tab} that marks an app as a game played in the game frame. */
const GAME_TAB = 'game';

/**
 * Whether an app is a game the site plays in the game frame, rather than one a machine or a
 * fetched build runs.
 *
 * @param app The app.
 * @returns `true` for an app whose `tab` is {@link GAME_TAB}.
 */
export function isGameApp(app: CatalogApp): boolean {
  return app.tab === GAME_TAB;
}

/**
 * The game a project shows on its Screen: the app its kind names, where that app is played in the
 * game frame.
 *
 * The kind is read from the catalog alone (`kinds[format].app`), so a project whose stored
 * format the catalog no longer lists, or whose kind names no app or another sort of app, has
 * none.
 *
 * @param project The project's discipline and format.
 * @returns The app, or `undefined` for a project with no game.
 */
export function projectGame(project: { discipline: string; format: string }): CatalogApp | undefined {
  const kinds = findDiscipline(project.discipline)?.kinds ?? {};
  const id = Object.hasOwn(kinds, project.format) ? kinds[project.format]?.app : undefined;
  const app = id === undefined ? undefined : findApp(id);
  return app !== undefined && isGameApp(app) ? app : undefined;
}

/**
 * The game app a project made its browser game with before it became one of its discipline's cloud
 * kinds (`project_kind`): the first its discipline plays in the game frame. Whether it made one is
 * the log's to say.
 *
 * @param project The project's discipline and format.
 * @returns The app, or `undefined` where the kind is a game's own, is unknown, or has no such sibling.
 */
export function formerGame(project: { discipline: string; format: string }): CatalogApp | undefined {
  const discipline = findDiscipline(project.discipline);
  if (discipline === undefined || !discipline.formats.includes(project.format) || projectGame(project) !== undefined) {
    return undefined;
  }
  return discipline.formats
    .map((format) => projectGame({ discipline: project.discipline, format }))
    .find((app) => app !== undefined);
}

/**
 * The library sections a project of a discipline and a kind starts with: the kind's own where it
 * has any (a commercial's products and shots), else the discipline's.
 *
 * @param discipline The discipline.
 * @param format The project's format, empty for one whose kind is not chosen yet.
 * @returns The sections, in order.
 */
export function defaultSections(discipline: Discipline, format: string): string[] {
  const kinds = discipline.kinds ?? {};
  const kind = Object.hasOwn(kinds, format) ? kinds[format] : undefined;
  return kind?.sections ?? discipline.sections ?? [];
}

/**
 * The discipline a shortcut starts a project in.
 *
 * @param shortcut The shortcut.
 * @returns The discipline, or `undefined` for a shortcut that starts nothing: one that is not
 *   `available`, or whose discipline the catalog does not list.
 */
export function shortcutDiscipline(shortcut: Shortcut): Discipline | undefined {
  return shortcut.status === 'available' && shortcut.discipline !== undefined
    ? findDiscipline(shortcut.discipline)
    : undefined;
}

/**
 * Looks a tier up by the identifier a session carries.
 *
 * @param id The tier identifier.
 * @returns The tier, or `undefined` for one the catalog no longer lists.
 */
export function findTier(id: string): Tier | undefined {
  return catalog.tiers.find((tier) => tier.id === id);
}

/**
 * Looks a region up by the identifier a session carries.
 *
 * @param id The region identifier.
 * @returns The region, or `undefined` for one the catalog no longer lists.
 */
export function findRegion(id: string): Region | undefined {
  return catalog.regions.find((region) => region.id === id);
}

/**
 * A tier's hardware in a few words, such as `NVIDIA T4 · 16 GB VRAM`.
 *
 * @param tier The tier.
 * @returns The GPU and its memory, or a phrase for a tier without one.
 */
export function gpuLabel(tier: Tier): string {
  return tier.gpu === null ? 'Software rendering' : `NVIDIA ${tier.gpu} · ${tier.vram_gb} GB VRAM`;
}
