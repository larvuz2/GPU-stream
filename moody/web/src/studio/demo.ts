/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The studio's demo: a control plane made of fixtures, for seeing the studio without an account
 * or a backend.
 *
 * `/app/?demo` renders the studio against {@link createDemoControlPlane} instead of the HTTP
 * client. This module is a chunk of its own, fetched only when that flag is present. It holds no
 * credentials and sends no request: every answer is computed in memory, so the demo cannot reach
 * an account's data, and it replaces the signed-in path rather than opening a way around it.
 *
 * The sample is a short animated film part way through the film workflow (`moody/STUDIO.md`): a
 * script written, a bible of characters, environments, and props with reference images, FilmCraft
 * open, and the agent asking how the film should open. On the way it generated a sound for Cog, two
 * test shots, and a larger ember peaks painting, and the files of those calls and of the props open
 * the settings they were made with behind their pencil (`demoMadeWith.ts`), and it
 * kept the animatic in the library, so the library holds pictures, sounds, and a video, and it
 * published a page, the shot tally, which a message asking for the page updates as it happens; it cut
 * that animatic in a dozen FilmCraft commands between two notes of its reasoning, one of them
 * refused by a locked track, looking at the timeline twice on the way (screenshots, previews that
 * are steps), which the conversation folds into a line per stretch with the screenshots in a row.
 * Partway through the cut the person asked for a shorter title: the message waited in the turn and
 * was read after the next command, and the stretches stand on either side of it. Time moves as it would: a message
 * sent here starts a turn whose events arrive over a few seconds, under the studio's own polling,
 * and one sent while a turn runs is queued in it and read at the turn's next step, or at once,
 * cutting the turn's script short (`queue`); an engine started here queues, starts, and runs. The
 * images are the site's own artwork.
 *
 * Every question the demo's agents ask names the answer they would give (`recommended`), as the
 * agent on Anthropic's loop does.
 *
 * The film's agent shows its work before it asks: five previews of every kind a card takes (the
 * boards cut together, a file, a frame, a before and after pair of a grade, and a six-second
 * animatic), two more than a turn keeps in view, so the earliest are folded. The boards cut and
 * the animatic are versions of the piece (`version`), so the Latest module plays the animatic and
 * lists the boards cut before it. A third project, Lighthouse theme, is a score in SoundCraft
 * whose agent plays the person the first eight bars as a preview, a version too. The clips, the
 * graded frame, and the eight bars are made for the demo: the clips and the frame from the site's
 * own artwork with ffmpeg, the bars synthesized with it, and each clip's picture drawn from its
 * opening frame with it too (`public/media/preview-*`). A clip whose event carries no picture finds
 * it by its address (`pictureLink`), as a player does in a project.
 *
 * Beside the film is a game, Ember Ridge, part way through a studio's onboarding (`moody/UNREAL.md`):
 * the agent started an Unreal engine and put its Desktop on the screen, the developer cloned the
 * game there, and the agent found it and reported what it is, which the engine's card in the
 * Environment panel lists too. Asking to open it, from the agent's question or the card, opens it
 * in the editor and switches the screen to the Unreal view, the other of the engine's two
 * pictures. The demo's Epic connection is linked, the GitHub account whose Epic account the
 * editor runs on.
 *
 * A turn is a script (`demoKit.ts`), played by {@link createDemoControlPlane}'s `play`: its events
 * are written as their times come, and a turn that asks before a tool waits on its approval until
 * the person answers it, then plays the rest. An answer of "always" is kept in the project's
 * permissions, so the same tool runs without asking from then on, until the person revokes it.
 * Each project also has an environment: the connectors, subagents, and skills its agent works
 * with. Every reading of a log returns its files under addresses of that reading (`?read=`), as
 * the control plane signs them afresh each time, so a page that reads the log again gets other
 * addresses for the same files.
 *
 * A project made here without a format opens on the card that asks its kind, and the agent then
 * opens that kind with cards of its own, up to a first version of the piece (`demoOpenings.ts`).
 * One made without a name is named from its first message a moment after it is sent, as the
 * control plane's naming model would ({@link cannedNaming}), and one made without a discipline is
 * given one then too.
 * A project whose kind is a Three.js game has the game on its Screen from the start, played in the
 * same frame as anywhere (`gameEngine.ts`), with the figure every game starts with: the demo builds
 * no character, so its game has none.
 *
 * The scene parameter (`?demo=<scene>`) picks a state: the film by default, `offline` for a
 * server with no integrations configured, `empty` for an account with no projects, `legacy` for a
 * control plane from before the studio, which answers its routes with 404, `no-epic` for an
 * Epic connection whose GitHub account is not linked to Epic, where opening the game in Unreal
 * answers with the steps that link it while the catalog offers Unreal on the person's own license
 * ({@link unrealOnOwnLicense}), `movie` for a new film that starts from its first
 * message with no engine, which plays the agent thinking, asking, delegating to subagents, and
 * asking before it starts one (`demoMovie.ts`), `limit` for that film further on, on an
 * account that set its spend for a turn low, where a long job has stopped at it, `guest` and
 * `guest-refused` for an account just made by a visitor who wrote a first prompt before signing in
 * (`demoGuest.ts`), which has no projects until the sign-in claims the first reply into one,
 * `no-plan` for the film with a turn whose video step waited on a plan, `still-there` for the film's machine unused long enough that it stops in
 * under two minutes, and `time-limit` for one near the longest a machine runs at a stretch, both
 * of which the Screen says in a line of its own; `working` for the film with a third turn under
 * way, which shows how the conversation follows the agent's work as it happens; and `streaming` for
 * the film with an answer written a few seconds after the page opens, and to every message sent
 * there, as the control plane writes one: a snapshot a few words in, then four a second
 * (`streamedTurn`); `x-post` is that film with an answer that links to the post it put on X, on a
 * line of its own, and, to every message sent there, one that links to it inside a sentence
 * ({@link X_POST_ID}). `export`, `exports`, and `exports-many` are the film with a last turn that
 * kept files to take away, one, three, and six of them the person asked for, `export` with two
 * more the agent kept on its own (`demoExport.ts`), `away` the film ending on the message the agent
 * left while the person was away, and `away-crew` one with a note and a take card too (`demoAway.ts`), and `shapes` the film
 * with a last turn that cut the teaser as a vertical, a wide, a square, and an ultra-wide video
 * (`demoShapes.ts`), `take` the film with a last turn that showed its first shot as a take card
 * before making it, `take-sequence` the cold open's three shots on one card, `take-answered`
 * the first shot's card answered and made, `take-acted` that shot as a long acted take, whose
 * card offers a fast first version, and `take-packed` a packed story in one take of ten shots written
 * in full (`demoTake.ts`), and `viewer` the film with a last turn that shows every kind of file the
 * media viewer opens, a board on a card as a session in production showed one, a gallery card, a
 * video, and a PDF (`demoViewer.ts`), and `work` a project for each thing the Screen shows of where
 * one was left (`demoWork.ts`). Every account but `legacy`'s reports its week's allowance, as the control plane
 * does, and `usage` is the film on Plus at the share of it its `usage` parameter picks, or with no
 * plan (`demoUsage.ts`). `decide` is the film
 * with a third turn under way too: a teaser whose video's usual length is known, three subagents at
 * work beside it, and a question at its end that goes ahead on its recommendation after a minute
 * unless the person acts first, then a card that does the same, playing the teaser as cut above its
 * choices. `sessions` gives
 * the film weeks of earlier turns, thousands of events, so it opens at its end and fills in behind
 * (each page before the end answers slowly, and every third poll fails as a dropped request does),
 * beside a game whose agent waits on the person and a score with a finished turn they have not seen.
 * `slow` is the film on an account whose payments take a few seconds to reach it after a checkout
 * (`demoBilling.ts`). `web-live`, `web-updating`, `web-publishing`, `web-failed`, and
 * `web-first-failed` open the Unreal game's Share and its board's Play card on a live link, that
 * link with an update under way, its first publish under way, a live link whose update failed, and
 * a first publish that failed; otherwise it has nothing published, and a publish goes live in
 * seconds, or is refused as the control plane refuses one while its machine is off.
 *
 * Unreal Engine starts on its catalog default, Builder, which has no GPU: its engine's picture is
 * the board, so the Screen opens on Game, the level's overview and the models' previews the agent
 * made (drawn with the overview drawer of `addons/modal/unreal` and rendered with three.js), with
 * Desktop beside it. `unreal-board` opens there, `unreal-handover` with Open Unreal Editor under way
 * (its steps advance on the clock), `unreal-handover-failed` after one that failed, and
 * `unreal-editor` on the editor's stream on Studio, after a hand-over that finished. Open and Close
 * Unreal Editor hand over as the control plane does, refusing what it refuses, in about half a
 * minute; an Unreal engine started on a GPU size streams the editor.
 * `webhook-only` is the film on a server without a Discord application, which connects Discord by
 * a pasted webhook alone. `sign-in-unfinished` is the film where nobody finishes a hosted network's
 * sign-in page, so a return from one connects nothing, and `reconnect` the film with an Instagram
 * account its network stopped taking posts from. `unreal-templates` opens on a new Unreal game whose
 * agent offers its six templates on one card, a press from a game to play (`demoOpenings.ts`), and
 * `own-voice` opens on a narrated explainer whose agent asks who narrates it, "Use your own voice"
 * first, which leads to a card of three paragraphs to read aloud, each slot recording on the
 * microphone or taking a file (`demoOwnVoice.ts`).
 * `style-picker` on a new short video whose agent offers a few art styles, lights, and colors on a
 * `look_picker` card, with the rest of them and a style of the person's own a press away.
 * `timeline` opens on a movie of thirty shots stitched from four chunks, upright, with its
 * timeline on the Screen and the place on it carried by every message (`demoTimeline.ts`);
 * `timeline-16x9` and `timeline-21x9` are the same movie wide, and `timeline-time` the upright one
 * with a later turn that ran out of its time; `versions` opens on that short
 * video with two versions of its first clip on the Screen over their tracks.
 * `library` opens on a short film whose library was filed before its entries carried a status
 * (`demoLibrary.ts`): style options beside the style chosen, a character's sheet beside her looks and
 * six expressions each an entry of its own, two places, a storyboard, a take, its cut, and the
 * script as a PDF, for the Library panel's Project view to read. `catalog` opens on a new Three.js
 * game with an empty library and a ready-made shelf of two dozen pieces in three packs, drawn in
 * code (`demoShelf.ts`), which the library offers only on a site built with the shelf switched on
 * (`readyMadeShelf` in `lib/env.ts`); every other scene's shelf is empty, so it offers none. A piece added there goes to the library alone: the demo's game has no world to place it in.
 * The account's secrets are kept as names alone (`demoSecrets.ts`). Its memory, the notes,
 * preferences, and skills Moody keeps across projects, is a few weeks' worth (`demoMemory.ts`),
 * none in `empty`, and on a database without it yet in `memory-unmigrated`; every project uses it.
 * `memory` is the film with a turn whose agent saved, updated, and forgot notes, each a chip in the
 * chat whose Undo changes the account's memory, and proposed a skill, and a turn that read a web
 * page, so it proposes a note and a change to one for the person to accept or dismiss.
 *
 * Every project starts with no socials, and the server connects Discord both ways but offline and
 * in `legacy`. A social is its project's, as the control plane keeps it: another project lists
 * none of it and reaches none of it by its identifier, and it goes with its project. A pasted
 * webhook is checked as the control plane checks one, short of asking Discord: an address that is
 * not a Discord webhook's is refused, and so is a webhook connected in the project already or one
 * past {@link MAX_SOCIALS} there; it is named after Discord's first webhook where the person named
 * none. Discord's own page cannot be shown without Discord, so the demo goes straight back to the
 * page as Discord's callback would, and a return that names a social
 * (`?demo&project=&social=connected&social_id=`) opens with that social connected through Discord's
 * page in the project the address names, named after the server picked there. Instagram, TikTok,
 * YouTube, and X go the same way: their sign-in page is not the demo's to show either, so connecting
 * one comes straight back with `?social=returned&network=`, and the first sync of the project the
 * address names then finds the club's account on that network connected there (or, for one that
 * needed a reconnect, taking posts again), as the control plane's sync would after a sign-in.
 * `socials-elsewhere` is the film with none of its own while the commercial and the game have the
 * club's channels and its Instagram account, one channel in both, its connect dialog open as the
 * page opens (`main.tsx`): the dialog offers each once, newest first, adds a channel at once, and
 * sends the Instagram account to its sign-in page, as the control plane does.
 *
 * Scheduled tasks are on: the film has three, four runs, and their lines in the conversation
 * (`schedule/demoSchedule.ts`). `?demo=schedule` opens them in full, `?demo=schedule-new` the form of
 * a new one, and `?demo=schedule-empty` has none.
 *
 * Ad accounts are off, as on a server without the ads service, in every scene but those whose name
 * starts with `ads`, where the server connects Meta Ads and Google Ads through Pipeboard and ads are
 * for the account: `ads` is
 * the film with the club's Meta Ads account and a Google Ads account that needs a new sign-in, and
 * `ads-connect` the film with none, its connect dialog open on Meta Ads' step as the page opens
 * (`main.tsx`). The ads service's page is not the demo's to show either, so connecting a platform
 * opens the demo again in the tab the page would have, come back with `?ads=returned&platform=`,
 * while the tab it was opened from waits; the next sync of that platform in either finds the club's
 * account on it (or, for one that needed a reconnect, reachable again). `ads-unfinished` is
 * `ads-connect` with a sign-in that is never finished, so every sync finds nothing new, and
 * `ads-refused` with an ads service that does not answer a page's first sync, and does after. A
 * project's ad accounts are its own and go with it, as its socials do. The scenes with an ads plan and
 * figures (`ads-plan`, `ads-unread`, and others) are `ads/demoAds.ts`'s. Growth is `growth/demoGrowth.ts`'s:
 * in its scenes (`growth`, `growth-auto`, and others) the film has a TikTok and an Instagram account.
 *
 * A running engine's clock is the control plane's: it stops {@link MACHINE_IDLE} after its last
 * use, which `keepEngine` makes now, and restarts at {@link MACHINE_LIMIT}. Reading the clock is
 * not use, as on the control plane; the demo's machines are used last as the page opens, so a
 * demo left open long enough says so too.
 *
 * The account has the limits of a turn as settings ({@link DEFAULT_LIMITS}, {@link MAX_LIMITS}),
 * which `updateMe` changes and refuses as the control plane does, and which the film's long job
 * keeps to. It also has a name and the catalog's settings, each on its default until changed:
 * `updateMe` trims the name to its length, refuses a setting or a value the catalog does not
 * offer in the control plane's words, and changes nothing where it refuses anything.
 *
 * A file attached to a message becomes an entry of the library under Attachments, as the control
 * plane keeps one (`attach` in `moody/control/service.py`): tagged after its name and unique in the
 * project, and refused where it is empty or over the library's limit. Its upload takes time as one
 * over the network would, reporting how far it has come, so the composer's chips can be seen on
 * their way; a message names only entries of its own project's library.
 *
 * A project links up to {@link MAX_REPOS} of the GitHub account's repositories, as the control plane
 * keeps them: a repository already linked, in any letter case, changes nothing, one past the limit
 * is refused, and unlinking takes one, or every one where none is named. The first is the main one,
 * and the branch an Unreal engine clones goes with it.
 *
 * The agent runs on either of the catalog's loops and on the models of both its providers
 * ({@link demoModels}): Anthropic's, which either loop runs, and a few of OpenRouter's, as its
 * public list describes them, which only Moody's loop runs. Every turn's cost line names the loop
 * and the model it ran on, chosen from the account's settings as the control plane chooses them:
 * a loop or a model the deployment does not offer, or a model the loop does not run, gives way to
 * the default.
 *
 * The account has agreed to Epic's license for Unreal Engine, so an Unreal game publishes and is
 * shared as for most accounts; `?demo=unreal-license` is an account that has not, whose publishes
 * and links are refused as the control plane refuses them ({@link UNREAL_LICENSE_NEEDED}) until
 * the studio's dialog records the agreement. Unreal starts either way.
 * @module
 */
import {
  ALWAYS,
  ApiError,
  DESKTOP_STREAM,
  GAME_STREAM,
  HANDOVER_STATES,
  HOSTED_NETWORKS,
  MAX_REPOS,
  MAX_SOCIALS,
  NETWORK_ERROR,
  SOCIAL_NAME_LIMIT,
  MAX_AD_ACCOUNTS,
  type AdAccount,
  type AdPlatform,
  type AgentData,
  type AgentModel,
  type AgentModels,
  type ApiKey,
  type Asset,
  type Connector,
  type ControlPlane,
  type EngineClock,
  type EngineStream,
  type Environment,
  type EpicStatus,
  type GitHubRepo,
  type GitHubStatus,
  type Health,
  type MoodyGroup,
  type Limits,
  type Media,
  type Me,
  type PlanItem,
  type PreviewItem,
  type Project,
  type Session,
  type SettingValue,
  type SkillInfo,
  type HostedNetwork,
  type Social,
  type SocialOffer,
  type SocialsAdded,
  type SocialWay,
  type MessagePriority,
  type SentMessage,
  type StudioEvent,
  type EventPage,
  type TurnId,
  type TurnLimits,
  type UiData,
  type UnrealEditorAnswer,
  type UnrealHandover,
  type UnrealLicense,
  type UnrealProject,
  UNREAL_STREAM,
  type WebBuild,
  type WebRead,
  UNREAL_LICENSE_NEEDED,
} from '../lib/api';
import type { GrowthOverview } from '../lib/growth';
import {
  AGENT_LOOP_SETTING,
  AGENT_MODEL_SETTING,
  brand,
  catalog,
  defaultSections,
  defaultTier,
  featuredModel,
  findApp,
  findDiscipline,
  findSocialNetwork,
  findTier,
  isOwnLicense,
  mediaKind,
} from '../lib/catalog';
import { creditCount, tagText, usd } from '../lib/format';
import { appImage } from '../lib/media';
import { TIMELINE_PROJECT, TIMELINE_SCENES, timelineOpening, timelineProject, timelineReply, timelineTimedOut } from './demoTimeline';
import { AD_ACCOUNTS, demoAds } from './ads/demoAds';
import { demoGrowth, growthAssets, GROWTH_PROJECT, isGrowthScene } from './growth/demoGrowth';
import { demoSchedule } from './schedule/demoSchedule';
import { DEMO_MEDIA_MODELS } from './demoMediaModels';
import {
  asset,
  DAY,
  HOUR,
  MACHINE_LIMIT,
  MINUTE,
  SECOND,
  snapshot,
  still,
  type EventBody,
  type Pause,
  type Scheduled,
  type Script,
  type Simulation,
} from './demoKit';
import { demoBilling, demoRate, demoRates, demoTurnCredits } from './demoBilling';
import { demoMemory, MEMORY_SCENE, memoryTurns } from './demoMemory';
import { demoSecrets } from './demoSecrets';
import { DEMO_MADE_WITH_IDS, demoMadeWith } from './demoMadeWith';
import { OWN_VOICE_PROJECT, ownVoiceOpening, ownVoiceProject, ownVoiceTurn } from './demoOwnVoice';
import { awayAssets, awayTurn } from './demoAway';
import { exportedAssets, exportTurn } from './demoExport';
import { demoTakePreview, isTakeScene, takeLibrary, takeOpening, takeReply } from './demoTake';
import { SHAPES_SCENE, shapesTurn } from './demoShapes';
import { VIEWER_SCENE, viewerAssets, viewerTurn } from './demoViewer';
import { WORK_SCENE, workLibraries, workLogs, workProjects } from './demoWork';
import { demoUsage, USAGE_NAME, USAGE_SCENE, usageLoading, weekPercent } from './demoUsage';
import {
  STYLE_START_PROJECT,
  styleStartOpening,
  versionsOpening,
  styleStartProject,
  UNREAL_START_PROJECT,
  asksWorld,
  chosenKind,
  kindCard,
  openingTurn,
  unrealStartOpening,
  unrealStartProject,
  worldTurn,
} from './demoOpenings';
import type { SocialReturn } from './SocialsPanel';
import {
  FILM_DISCIPLINES,
  MOVIE_AGENTS,
  MOVIE_PROJECT,
  movieOpening,
  movieProject,
  movieSoFar,
  movieTurn,
} from './demoMovie';
import { claimDemoGuestReply } from './demoGuest';
import { demoShelfItem, demoShelfPage, EMPTY_SHELF, shelfProject } from './demoShelf';
import { LIBRARY_PROJECT, LIBRARY_SCENE, libraryAssets, libraryProject } from './demoLibrary';
import { normalizeTag } from './present';
import { STOPPED_SUMMARY } from './transcript';

/** The address the demo's account is shown under. */
export const DEMO_EMAIL = 'you@example.com';

/** What a turn may spend and take on the demo's deployment, for an account that set neither. */
const DEFAULT_LIMITS: TurnLimits = { turn_budget_usd: 15, turn_limit: 200 };

/** The demo deployment's ceilings, which no account sets a limit above. */
const MAX_LIMITS: TurnLimits = { turn_budget_usd: 100, turn_limit: 1000 };

/** How long a machine runs unused before it stops, as the control plane's machines do. */
const MACHINE_IDLE = 10 * MINUTE;

/** The longest name the control plane keeps. */
const NAME_LIMIT = 80;

/** The spend for a turn the account of the `limit` scene set itself, low enough for a long job to reach. */
const LOW_BUDGET_USD = 1;

/** The status a refusal of the demo carries: a feature it does not have. */
const NOT_CONFIGURED = 503;

/** The GitHub login the demo is connected as. */
const LOGIN = 'moody-demo';

/** The loop of the Claude Agent SDK, which runs Anthropic's models alone. */
const SDK_LOOP = 'claude_sdk';

/** What OpenRouter's list says of one of its models, but for what the demo's control plane adds. */
type Listed = Omit<AgentModel, 'provider' | 'loops' | 'featured'>;

/**
 * Describes one of OpenRouter's models as its public list does.
 *
 * @param id Its identifier.
 * @param label Its name.
 * @param context How many tokens it reads at once.
 * @param input What a million tokens read cost, in US dollars.
 * @param output What a million tokens written cost.
 * @param can What it can do.
 * @returns The model.
 */
function listed(id: string, label: string, context: number, input: number, output: number, can: string[]): Listed {
  return { id, label, context, price: { input, output }, can };
}

/** What most of the demo's OpenRouter models can do: call tools, read pictures, and reason. */
const SEES = ['tools', 'images', 'thinking'];

/** What the others that read pictures can do: that, and call several tools at once. */
const SEES_PARALLEL = ['tools', 'parallel_tools', 'images', 'thinking'];

/** Of OpenRouter's models, those the demo offers: the catalog's featured ones and a few more. */
const OPENROUTER_MODELS: readonly Listed[] = [
  listed('openai/gpt-6.2-astra', 'OpenAI: GPT-6.2 Astra', 1_050_000, 8, 40, SEES),
  listed('google/gemini-4-carbon', 'Google: Gemini 4 Carbon', 1_048_576, 2, 10, SEES),
  listed('x-ai/grok-4.7', 'SpaceXSI: Grok 4.7', 500_000, 2, 6, SEES),
  listed('qwen/qwen4-max', 'Qwen: Qwen4 Max', 1_000_000, 1.425, 4.275, SEES),
  listed('moonshotai/kimi-k3.1-pro', 'MoonshotAI: Kimi K3.1 Pro', 1_048_576, 0.2403, 8.4023, SEES_PARALLEL),
  listed('z-ai/glm-5.3', 'Z.ai: GLM 5.3', 1_048_576, 0.0699, 1.4, ['tools', 'parallel_tools', 'thinking']),
  listed('deepseek/deepseek-v4.1-flash-1017', 'DeepSeek: DeepSeek V4.1 Flash 1017', 1_048_576, 0.15, 0.6, SEES_PARALLEL),
  listed('mistralai/mistral-large-4-0', 'Mistral: Mistral Large 4', 1_048_576, 0.7, 2.1, SEES),
  listed('deepseek/deepseek-v4.1-flash', 'DeepSeek: DeepSeek V4.1 Flash', 1_048_576, 0.051, 0.567, SEES_PARALLEL),
  listed('google/gemini-3.8-flash', 'Google: Gemini 3.8 Flash', 1_048_576, 0.825, 4.125, SEES),
  listed('openai/gpt-5.6-luna', 'OpenAI: GPT-5.6 Luna', 1_050_000, 0.2, 1.2, SEES),
  listed('qwen/qwen3.8-flash', 'Qwen: Qwen3.8 Flash', 1_000_000, 0.15, 0.47, SEES),
  listed('z-ai/glm-5.3-flash', 'Z.ai: GLM 5.3 Flash', 1_048_576, 0.15, 0.5, SEES_PARALLEL),
  listed('mistralai/mistral-small-2603', 'Mistral: Mistral Small 4', 262_144, 0.15, 0.6, SEES),
  listed('moonshotai/kimi-k3', 'MoonshotAI: Kimi K3', 1_048_576, 0.192, 16, SEES),
  listed('x-ai/grok-4.3', 'SpaceXSI: Grok 4.3', 1_000_000, 1.25, 2.5, SEES),
  listed('openai/gpt-5.4-mini', 'OpenAI: GPT-5.4 Mini', 400_000, 0.75, 4.5, SEES),
  listed('qwen/qwen3.6-35b-a3b', 'Qwen: Qwen3.6 35B A3B', 262_144, 0.1, 0.89, SEES),
];

/**
 * The models the demo's agent can run on, in the order the control plane gives them: the
 * catalog's featured models in its order, then the rest by name. Anthropic's run on every loop,
 * OpenRouter's on every loop but the SDK's.
 *
 * @returns The models.
 */
function demoModels(): AgentModel[] {
  const loops = catalog.agent.loops.map((loop) => loop.value);
  const anthropic = catalog.agent.models.flatMap((entry): AgentModel[] =>
    entry.provider === 'anthropic' && entry.label !== undefined && entry.context !== undefined && entry.price !== undefined
      ? [
          {
            id: entry.id,
            provider: entry.provider,
            label: entry.label,
            context: entry.context,
            price: { input: entry.price.input, output: entry.price.output },
            can: entry.can ?? [],
            loops,
            featured: true,
          },
        ]
      : [],
  );
  const openrouter = OPENROUTER_MODELS.map(
    (model): AgentModel => ({
      ...model,
      provider: 'openrouter',
      loops: loops.filter((loop) => loop !== SDK_LOOP),
      featured: featuredModel(model.id) !== undefined,
    }),
  );
  const every = [...anthropic, ...openrouter];
  const featured = catalog.agent.models.flatMap((entry) => every.filter((model) => model.id === entry.id));
  const rest = openrouter.filter((model) => !model.featured).sort((a, b) => a.label.localeCompare(b.label));
  return [...featured, ...rest];
}

/**
 * What the demo's agent can run on: both loops, the catalog's default model, and {@link demoModels}.
 *
 * @returns The offer, as `GET /v1/agent/models` answers it.
 */
function demoAgentModels(): AgentModels {
  const loopDefault = catalog.settings.find((setting) => setting.id === AGENT_LOOP_SETTING)?.default;
  return {
    loops: catalog.agent.loops.map(({ value, label, help }) => ({ value, label, help })),
    default_loop: typeof loopDefault === 'string' ? loopDefault : SDK_LOOP,
    default_model: catalog.agent.default_model,
    models: demoModels(),
  };
}

/** An avatar drawn inline, so the demo fetches nothing. */
const AVATAR = `data:image/svg+xml,${encodeURIComponent(
  "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' fill='#191919'/><text x='32' y='41' font-family='system-ui,sans-serif' font-size='26' font-weight='700' text-anchor='middle' fill='#ffffff'>M</text></svg>",
)}`;

const PIP = still('character-theo.webp', 'pip-reference.webp');
const MARA = still('character-mara.webp', 'mara-reference.webp');
const GLASSHOUSE = still('discipline-architecture.webp', 'glasshouse.webp');
const SPIRE = still('discipline-media.webp', 'spire-city.webp');
const PEAKS: Media = { ...still('discipline-experiences.webp', 'ember-peaks-concept.webp'), made_with: DEMO_MADE_WITH_IDS.upscale };
const BEACON: Media = { ...still('discipline-art.webp', 'beacon.webp'), made_with: DEMO_MADE_WITH_IDS.props };
const RUNNERS: Media = { ...still('discipline-fashion.webp', 'runners.webp'), made_with: DEMO_MADE_WITH_IDS.props };

/** Cog's voice, a sound the film's agent generated: the card gallery's bell. */
const CHIME: Media = {
  kind: 'audio',
  url: '/media/card-sfx-bell.m4a',
  name: 'cog-chime.m4a',
  made_with: DEMO_MADE_WITH_IDS.chime,
};

/**
 * The small picture of each of the demo's clips, by its path: each one's opening frame, drawn with
 * ffmpeg from the clip itself, as the control plane draws a stored video's (`thumbs.py`).
 */
const DEMO_POSTERS: Readonly<Record<string, string>> = {
  '/media/preview-cut.mp4': '/media/preview-cut-poster.webp',
  '/media/preview-boards.mp4': '/media/preview-boards-poster.webp',
};

/** The opening's animatic, which the film's agent kept in the library once it had shown it. */
const ANIMATIC: Media = {
  kind: 'video',
  url: '/media/preview-cut.mp4',
  thumb_url: '/media/preview-cut-poster.webp',
  name: 'opening-animatic-v1.mp4',
};

/**
 * What an engine of an app streams in the demo: an Unreal engine on a machine with a GPU, its
 * Desktop and its Unreal view. One on a machine without streams its desktop alone, and the page
 * draws its Game view.
 *
 * The demo has no stream to serve, so each picture's address is the art it is drawn with.
 *
 * @param app The catalog app.
 * @param tier The tier it runs on.
 * @returns The streams, or `undefined` for an engine that streams its desktop alone.
 */
function demoStreams(app: string, tier: string): EngineStream[] | undefined {
  const art = (id: string): string => new URL(appImage(id), window.location.origin).href;
  return app === 'unreal' && findTier(tier)?.gpu != null
    ? [
        { name: DESKTOP_STREAM, url: art('blender') },
        { name: UNREAL_STREAM, url: art('unreal') },
      ]
    : undefined;
}

/**
 * What an engine of an app shows in the demo: an Unreal engine's editor stream on a machine with a
 * GPU, and its Game view on one without.
 *
 * @param app The catalog app.
 * @param tier The tier it runs on.
 * @returns The picture, or `undefined` for an app other than Unreal Engine.
 */
function demoPicture(app: string, tier: string): Session['picture'] {
  if (app !== 'unreal') {
    return undefined;
  }
  return findTier(tier)?.gpu == null ? 'board' : 'stream';
}

/** The tier the demo game's Unreal engine builds on, with no GPU: the catalog's default for Unreal. */
const GAME_TIER = 'builder';

/** The tier the demo game's Unreal Editor runs on in the `unreal-editor` scene. */
const EDITOR_TIER = 't4';

/**
 * The scenes that open on the demo game further on, its project opened on its Unreal engine and
 * the level and its assets drawn on the Game view.
 */
const GAME_OPENED_SCENES = new Set([
  'unreal-board',
  'unreal-handover',
  'unreal-handover-failed',
  'unreal-editor',
  'web-live',
  'web-updating',
  'web-publishing',
  'web-failed',
  'web-first-failed',
]);

/** How long each step of a hand-over to or from the Unreal Editor takes in the demo, where it takes a minute or two. */
const HANDOVER_STEPS: Readonly<Record<'stopping' | 'starting' | 'opening' | 'done', number>> = {
  stopping: 4 * SECOND,
  starting: 9 * SECOND,
  opening: 16 * SECOND,
  done: 24 * SECOND,
};

/** A hand-over the demo plays out: the project's row as it stands, and the engine it starts. */
interface DemoHandover {
  /** The hand-over as last written. */
  value: UnrealHandover;
  /** The engine it starts, put among the engines once it starts. */
  target: Simulation;
}

/** The demo game's engine. */
const GAME_ENGINE = 'demo-engine-2';

/** How long a publish of an Unreal project for the browser takes in the demo, where it takes minutes on a machine. */
const WEB_PUBLISH_TIME = 20 * SECOND;

/** The identifier of every link the demo makes for an Unreal project, which plays nothing anywhere. */
const DEMO_WEB_SHARE = 'demoEmberRidgeLink0001';

/** An Unreal project's link for the browser, as the demo keeps it. */
interface DemoWeb {
  /** The link's identifier, or `null` while it is not shared. */
  share: string | null;
  /** Its publish for the browser, or `null` before the first one. */
  build: WebBuild | null;
  /** When the publish under way goes live, in milliseconds since the epoch, or `null` for none under way. */
  due: number | null;
}

/**
 * Names a publish after when it went live, as the machine does: `YYYYMMDD-HHMMSS` in UTC.
 *
 * @param at The moment, in milliseconds since the epoch.
 * @returns The name.
 */
function webBuildId(at: number): string {
  return new Date(at).toISOString().slice(0, 19).replace(/[-:]/g, '').replace('T', '-');
}

/**
 * The demo game's link for the browser as a scene opens on it: nothing published, but for
 * `web-live` (a live link), `web-updating` (that link with an update under way), `web-publishing`
 * (the first publish under way), `web-failed` (a live link whose update failed), and
 * `web-first-failed` (a first publish that failed, with no link yet).
 *
 * @param scene The demo's scene.
 * @param opened When the page opened, in milliseconds since the epoch.
 * @returns The link, or `null` for nothing published.
 */
function demoWeb(scene: string | null, opened: number): DemoWeb | null {
  const at = opened - 42 * MINUTE;
  const live: WebBuild = {
    state: 'live',
    id: webBuildId(at),
    at: new Date(at).toISOString(),
    started: new Date(at - 4 * MINUTE).toISOString(),
    error: null,
  };
  const since = new Date(opened - 3 * MINUTE).toISOString();
  const due = opened + WEB_PUBLISH_TIME;
  switch (scene) {
    case 'web-live':
      return { share: DEMO_WEB_SHARE, build: live, due: null };
    case 'web-updating':
      return { share: DEMO_WEB_SHARE, build: { ...live, state: 'building', started: since }, due };
    case 'web-publishing':
      return { share: null, build: { state: 'building', id: null, at: null, started: since, error: null }, due };
    case 'web-first-failed':
      return {
        share: null,
        build: {
          state: 'failed',
          id: null,
          at: null,
          started: since,
          error: 'The game did not finish packaging for the browser: a material failed to compile. Ask the agent to fix it, then try again.',
        },
        due: null,
      };
    case 'web-failed':
      return {
        share: DEMO_WEB_SHARE,
        build: {
          ...live,
          state: 'failed',
          started: since,
          error: 'The project has errors that stop it from opening. Ask the agent to fix them, then try again.',
        },
        due: null,
      };
    default:
      return null;
  }
}

/** The Unreal project the demo game's engine finds once the developer has cloned the game. */
const EMBER_RIDGE: UnrealProject = {
  path: '/home/ubuntu/workspace/projects/demo-game/ember-ridge/EmberRidge.uproject',
  name: 'EmberRidge',
  engine_association: '5.9',
  version: 'same',
  opens: 'Saved with Unreal Engine 5.9, this engine’s version: it opens as it is.',
  cpp_modules: ['EmberRidge'],
  plugins: ['CommonUI', 'EnhancedInput', 'GameplayAbilities', 'ModelingToolsEditorMode'],
  plugins_to_check: [],
  lfs: true,
  size_bytes: 3_180_000_000,
};

/**
 * The demo game's plan, before and after the game opens in Unreal.
 *
 * @param opened Whether it is open.
 * @returns The plan.
 */
function gamePlan(opened: boolean): PlanItem[] {
  return [
    { id: 'g1', title: 'Start Unreal Engine', status: 'done' },
    { id: 'g2', title: 'Clone Ember Ridge from GitHub in the Desktop view', status: 'done' },
    { id: 'g3', title: 'Open it in Unreal', status: opened ? 'done' : 'active' },
    {
      id: 'g4',
      title: 'Block out the ridge path, then publish a first build to play',
      status: opened ? 'active' : 'pending',
    },
  ];
}

/** The film's plan as the demo opens. */
function filmPlan(stage: 'opening' | 'answered'): PlanItem[] {
  return [
    { id: 'p1', title: 'Write the script', status: 'done' },
    { id: 'p2', title: 'Build the bible: characters, environments, props', status: 'done' },
    { id: 'p3', title: 'Approve the reference images', status: stage === 'opening' ? 'active' : 'done' },
    { id: 'p4', title: 'Shot list for scene 1', status: stage === 'opening' ? 'pending' : 'active' },
    { id: 'p5', title: 'Generate the shots with Kling 4.5', status: 'pending' },
    { id: 'p6', title: 'Cut, color, and mix in FilmCraft', status: 'pending' },
    { id: 'p7', title: 'Poster in PhotoCraft (coming next)', status: 'blocked' },
  ];
}

/**
 * The film's library.
 *
 * @param now The time the demo opens at.
 * @returns The assets, by section in order.
 */
function filmLibrary(now: number): Asset[] {
  const made = now - 40 * MINUTE;
  return [
    asset(
      {
        id: 'a-pip',
        section: 'Characters',
        name: 'Pip',
        tag: '@pip',
        description:
          'Twelve, an inventor with more ideas than sleep. Brass goggles pushed up, sleeves rolled, a burn on one thumb he is proud of.',
        metadata: {
          age: 12,
          voice: 'Bright, quick, interrupts himself',
          palette: 'Copper, ochre, teal',
          first_seen: 'Scene 1',
        },
        media: [PIP],
      },
      made,
    ),
    asset(
      {
        id: 'a-mara',
        section: 'Characters',
        name: 'Mara',
        tag: '@mara',
        description:
          'A courier of the violet flats, late forties and sun-creased. She has crossed the flats more times than anyone alive, and says so.',
        metadata: { age: 48, role: 'Guide', palette: 'Dust violet, bone', first_seen: 'Scene 2' },
        media: [MARA],
      },
      made,
    ),
    asset(
      {
        id: 'a-cog',
        section: 'Characters',
        name: 'Cog',
        tag: '@cog',
        description: 'Pip’s pocket robot, built from a music box. Speaks only in chimes. Reference to come.',
        media: [],
      },
      made,
    ),
    asset(
      {
        id: 'a-glasshouse',
        section: 'Environments',
        name: 'The glasshouse',
        tag: '@glasshouse',
        description: 'Grandmother Ada’s glasshouse on the sea cliff, the last place that still grows light.',
        metadata: { time_of_day: 'Blue hour', scenes: '3' },
        media: [GLASSHOUSE],
      },
      made,
    ),
    asset(
      {
        id: 'a-spire',
        section: 'Environments',
        name: 'Spire City',
        tag: '@spire-city',
        description: 'A vertical city lit from a single beacon line. When it fails, the fog comes in from below.',
        metadata: { time_of_day: 'Dusk', scenes: '1' },
        media: [SPIRE],
      },
      made,
    ),
    asset(
      {
        id: 'a-peaks',
        section: 'Environments',
        name: 'The ember peaks',
        tag: '@ember-peaks',
        description: 'Concept painting of the ridge Pip and Mara cross at sunset, the flats behind them.',
        metadata: { time_of_day: 'Sunset', scenes: '2' },
        media: [PEAKS],
      },
      made,
    ),
    asset(
      {
        id: 'a-beacon',
        section: 'Props',
        name: 'The beacon',
        tag: '@beacon',
        description:
          'A heart-shaped lattice around a core of living light. Warm to the touch; it dims when Pip is afraid.',
        media: [BEACON],
      },
      made,
    ),
    asset(
      {
        id: 'a-runners',
        section: 'Props',
        name: 'Pip’s runners',
        tag: '@runners',
        description: 'Patched, a size too big, laced with copper wire.',
        media: [RUNNERS],
      },
      made,
    ),
    asset(
      {
        id: 'a-cog-chime',
        section: 'Sound',
        name: 'Cog’s chime',
        tag: '@cog-chime',
        description: 'A small bell struck twice, a little out of tune: how Cog says yes.',
        media: [CHIME],
      },
      made,
    ),
    asset(
      {
        id: 'a-cog-theme',
        section: 'Sound',
        name: 'Cog’s theme',
        tag: '@cog-theme',
        description: 'The lead sheet of the eight bars Cog hums, chords over the melody.',
        media: [
          {
            kind: 'file',
            url: '/media/preview-lead-sheet.pdf',
            thumb_url: '/media/preview-lead-sheet.webp',
            name: 'cog-theme-lead-sheet.pdf',
          },
        ],
      },
      made,
    ),
    asset(
      {
        id: 'a-harbor',
        section: 'Sound',
        name: 'Harbor at dusk',
        tag: '@harbor',
        description: 'Gulls, rigging, and a far bell under Spire City’s lights going out.',
        media: [{ kind: 'audio', url: '/media/card-cue-harbor.m4a', name: 'harbor-at-dusk.m4a' }],
      },
      made,
    ),
    asset(
      {
        id: 'a-knock',
        section: 'Sound',
        name: 'Workshop door',
        tag: '@door-knock',
        description: 'Three knocks on Pip’s workshop door, the night Mara arrives.',
        media: [{ kind: 'audio', url: '/media/card-sfx-knock.m4a', name: 'workshop-door.m4a' }],
      },
      made,
    ),
    asset(
      {
        id: 'a-animatic',
        section: 'Cuts',
        name: 'Animatic v1',
        tag: '@animatic-v1',
        description: 'The wide opening: Spire City at dusk, then the violet flats. Six seconds, no sound yet.',
        media: [ANIMATIC],
      },
      now - 2 * MINUTE,
    ),
  ];
}

/**
 * The film's conversation up to the agent's question.
 *
 * @param now The time the demo opens at.
 * @param library The film's library, which the events add.
 * @param engine The FilmCraft engine the agent opened.
 * @returns The events, in order, with their times.
 */
function filmEvents(now: number, library: Asset[], engine: Session): Scheduled[] {
  const byTag = (tag: string): Asset[] => library.filter((entry) => entry.tag === tag);
  const turn1 = now - 46 * MINUTE;
  const turn2 = now - 12 * MINUTE;
  const events: EventBody[] = [];
  const times: number[] = [];
  let clock = turn1;
  const add = (event: EventBody, step = 20 * SECOND): void => {
    clock += step;
    events.push(event);
    times.push(clock);
  };
  const t1 = 'turn-1';
  const t2 = 'turn-2';

  add({
    turn_id: t1,
    kind: 'user_message',
    data: {
      text: 'Let’s make a three-minute animated short. A kid inventor, Pip, has to carry a glowing beacon across the violet flats to his grandmother’s glasshouse before the last light in Spire City goes out. Warm, hand-made feel.',
    },
  });
  add({
    turn_id: t1,
    kind: 'text',
    data: {
      text:
        'Love this. Here is the shape I would give it.\n\n' +
        '**Logline.** A twelve-year-old inventor races a dying beacon across a violet desert to relight his grandmother’s glasshouse, and the city that depends on it.\n\n' +
        '1. **Spire City, dusk.** The lights fail block by block; Pip finds the beacon cold in his workshop.\n' +
        '2. **The violet flats.** Mara, a courier, agrees to guide him, for a price.\n' +
        '3. **The glasshouse.** The beacon takes, and the city answers.\n\n' +
        'I will draft the script first, then build the bible so every shot stays consistent.',
    },
  });
  add({ turn_id: t1, kind: 'tool_start', data: { call_id: 'c1', tool: 'github_save', title: 'Draft the script' } });
  add(
    {
      turn_id: t1,
      kind: 'tool_end',
      data: { call_id: 'c1', ok: true, summary: 'script.fountain · 3 scenes · about 2 min 50 s' },
    },
    70 * SECOND,
  );
  add({
    turn_id: t1,
    kind: 'plan',
    data: { items: filmPlan('opening').map((item) => (item.id === 'p3' ? { ...item, status: 'pending' } : item)) },
  });
  add({
    turn_id: t1,
    kind: 'text',
    data: {
      text: 'The script is in the project folder. Now the bible: I am writing up @pip, @mara, and the places, and generating a reference for each.',
    },
  });
  const generate = (call: string, title: string, tags: string[], summary: string): void => {
    add({ turn_id: t1, kind: 'tool_start', data: { call_id: call, tool: 'generate_image', title } });
    const assets = tags.flatMap(byTag);
    add(
      {
        turn_id: t1,
        kind: 'tool_end',
        data: { call_id: call, ok: true, summary, media: assets.flatMap((entry) => entry.media.slice(0, 1)) },
      },
      40 * SECOND,
    );
    for (const entry of assets) {
      add({ turn_id: t1, kind: 'library', data: { asset: entry } }, SECOND);
    }
  };
  add({
    turn_id: t1,
    kind: 'thinking',
    data: {
      text: 'Every shot hangs on the two leads, so they come first; the places and the props can share a call each since they are lit the same way.',
    },
  });
  generate('c2', 'Reference: @pip', ['@pip'], 'Two variations; kept the warmer one.');
  generate('c3', 'Reference: @mara', ['@mara'], 'Wide, so her silhouette reads against the door.');
  generate(
    'c4',
    'Environments: the glasshouse and Spire City',
    ['@glasshouse', '@spire-city'],
    'Blue hour and dusk, to match the script.',
  );
  generate('c5', 'Props: @beacon and @runners', ['@beacon', '@runners'], 'Hero props, lit as in scene 1.');
  add({
    turn_id: t1,
    kind: 'tool_start',
    data: { call_id: 'c5b', tool: 'generate_audio', title: 'Generating 1 sound' },
  });
  add(
    {
      turn_id: t1,
      kind: 'tool_end',
      data: {
        call_id: 'c5b',
        ok: true,
        summary: '1 sound saved to @cog-chime, about $0.02',
        // A generated file carries no name of its own, as the control plane's do not.
        media: [{ kind: 'audio', url: CHIME.url, made_with: DEMO_MADE_WITH_IDS.chime }],
      },
    },
    15 * SECOND,
  );
  for (const entry of byTag('@cog-chime')) {
    add({ turn_id: t1, kind: 'library', data: { asset: entry } }, SECOND);
  }
  const madeWith = (call: string, tool: string, title: string, summary: string, media: Media): void => {
    add({ turn_id: t1, kind: 'tool_start', data: { call_id: call, tool, title } });
    add({ turn_id: t1, kind: 'tool_end', data: { call_id: call, ok: true, summary, media: [media] } }, 30 * SECOND);
  };
  madeWith('c5c', 'generate_video', 'Test shot: @mara at the door', 'test-shot.mp4 · 15 s · 720 × 1280', {
    ...ANIMATIC,
    name: 'test-shot.mp4',
    made_with: DEMO_MADE_WITH_IDS.testShot,
  });
  madeWith('c5d', 'generate_video', 'Spire City: the lights fail', 'lights-fail.mp4 · 5 s · 854 × 480', {
    kind: 'video',
    url: '/media/preview-boards.mp4',
    thumb_url: '/media/preview-boards-poster.webp',
    name: 'lights-fail.mp4',
    made_with: DEMO_MADE_WITH_IDS.lightsFail,
  });
  madeWith('c5e', 'fal_run', 'Upscaling @ember-peaks', 'Twice the size, kept in @ember-peaks', PEAKS);
  add({ turn_id: t1, kind: 'plan', data: { items: filmPlan('opening') } });
  add({
    turn_id: t1,
    kind: 'text',
    data: {
      text: 'References are in the library under Characters, Environments, and Props, and @cog speaks in the chime under Sound. Have a look and tell me what to change.',
    },
  });
  add({ turn_id: t1, kind: 'turn_end', data: {} }, SECOND);

  clock = turn2;
  add({
    turn_id: t2,
    kind: 'user_message',
    data: { text: 'These are great. Mara should feel older, more weathered.' },
  });
  add({ turn_id: t2, kind: 'tool_start', data: { call_id: 'c6', tool: 'library_upsert', title: 'Update @mara' } });
  add(
    { turn_id: t2, kind: 'tool_end', data: { call_id: 'c6', ok: true, summary: 'Age and description updated.' } },
    6 * SECOND,
  );
  add({
    turn_id: t2,
    kind: 'text',
    data: {
      text: 'Done: @mara is late forties now, sun-creased, with a courier’s patience. I will regenerate her reference once we lock the opening, so its light matches shot 1.',
    },
  });
  add({ turn_id: t2, kind: 'tool_start', data: { call_id: 'c7', tool: 'engine_start', title: 'Open FilmCraft' } });
  add({ turn_id: t2, kind: 'engine', data: { engine } }, 30 * SECOND);
  add(
    {
      turn_id: t2,
      kind: 'tool_end',
      data: { call_id: 'c7', ok: true, summary: 'FilmCraft on Studio, the project folder mounted.' },
    },
    5 * SECOND,
  );
  add({
    turn_id: t2,
    kind: 'thinking',
    data: {
      text: 'FilmCraft is up with the project folder mounted. No shots exist yet, so the quickest thing to judge is an animatic: the two boards cut on their own for the order, then @spire-city and @ember-peaks three seconds each on a 640 × 360 sequence, with the title over the city.',
    },
  });
  /**
   * Runs one of FilmCraft's commands the way the agent's `filmcraft` tool does: its call, titled
   * by the command, and what the channel answered.
   *
   * @param call The call's identifier.
   * @param name The command `engine.execute` ran.
   * @param failure What FilmCraft refused the command with, for one it refused.
   */
  const command = (call: string, name: string, failure?: string): void => {
    add(
      { turn_id: t2, kind: 'tool_start', data: { call_id: call, tool: 'filmcraft', title: `FilmCraft: ${name}` } },
      3 * SECOND,
    );
    add(
      {
        turn_id: t2,
        kind: 'tool_end',
        data: { call_id: call, ok: failure === undefined, summary: failure ?? `FilmCraft: ${name} done` },
      },
      2 * SECOND,
    );
  };
  command('f1', 'file.import');
  command('f2', 'file.newSequence');
  command('f3', 'timeline.place');
  command('f4', 'timeline.place');
  command('f5', 'file.newSequence');
  command('f6', 'timeline.place');
  command('f7', 'timeline.place');
  command('f8', 'timeline.place', 'Track V2 is locked: unlock it with timeline.setTrack first.');
  command('f9', 'timeline.setTrack');
  // The person writes while the agent cuts: the message waits in the turn and is read after the next command.
  const note = events.length + 1;
  add(
    {
      turn_id: t2,
      kind: 'user_message',
      data: { text: 'Keep the title over the city short, two seconds at most.', queued: true, priority: 'next' },
    },
    SECOND,
  );
  command('f10', 'timeline.place');
  add({ turn_id: t2, kind: 'message_read', data: { event_id: note } }, SECOND);
  command('f11', 'sequence.inspect');
  /**
   * Looks at FilmCraft's screen the way the agent's screenshot tool does: its call, and the
   * picture as a preview that is a step, which the conversation draws small.
   *
   * @param call The call's identifier.
   * @param caption What the picture shows.
   * @param url The picture.
   */
  const look = (call: string, caption: string, url: string): void => {
    add({
      turn_id: t2,
      kind: 'tool_start',
      data: { call_id: call, tool: 'engine_screenshot', title: 'Looking at the timeline', activity: 'analyzing' },
    });
    add(
      {
        turn_id: t2,
        kind: 'preview',
        data: {
          engine_id: engine.id,
          caption,
          items: [{ kind: 'image', url, name: `${call}.png`, width: 1200, height: 675 }],
          compare: false,
          step: true,
        },
      },
      2 * SECOND,
    );
    add({ turn_id: t2, kind: 'tool_end', data: { call_id: call, ok: true, summary: 'Took a screenshot' } }, SECOND);
  };
  look('s1', 'The boards sequence, two clips on V1', '/media/engine-filmcraft.webp');
  look('s2', 'The animatic with the title over the city on V2', '/media/engine-cutroom.webp');
  command('f12', 'file.save');
  add({
    turn_id: t2,
    kind: 'thinking',
    data: {
      text: 'Both cuts hold: the boards play in order, and the animatic runs six seconds with the title over the city for its first two seconds, as asked, once V2 was unlocked. Show the boards first, then a frame of shot 2 and the dusk grade, so each step can be judged on its own.',
    },
  });
  add({
    turn_id: t2,
    kind: 'text',
    data: {
      text: 'FilmCraft is open on the project’s folder. The shots do not exist yet, so I cut a rough animatic of the opening from the references and tried the dusk grade on Spire City, to give you something to judge.',
    },
  });
  /** Shows work in progress the way the agent's `preview` tool does: its call, the card, its outcome. */
  const show = (
    call: string,
    summary: string,
    caption: string,
    items: PreviewItem[],
    { compare = false, version }: { compare?: boolean; version?: string } = {},
  ): void => {
    add({ turn_id: t2, kind: 'tool_start', data: { call_id: call, tool: 'preview', title: 'Preparing a preview' } });
    add(
      {
        turn_id: t2,
        kind: 'preview',
        data: { engine_id: engine.id, caption, items, compare, ...(version === undefined ? {} : { version }) },
      },
      3 * SECOND,
    );
    add({ turn_id: t2, kind: 'tool_end', data: { call_id: call, ok: true, summary } }, SECOND);
  };
  show(
    'c7b',
    'Showed 1 video: the boards cut together',
    'The boards cut together in black and white, three seconds each: no motion yet, only the order.',
    [{ kind: 'video', url: '/media/preview-boards.mp4', name: 'opening-boards.mp4', seconds: 6, width: 640, height: 360 }],
    { version: 'Boards cut' },
  );
  show(
    'c8',
    'Showed 1 file: the opening’s shot list',
    'The opening as a shot list: six shots, 24 seconds.',
    [{ kind: 'file', url: '/media/preview-shot-list.txt', name: 'opening-shot-list.txt' }],
    { version: 'Shot list' },
  );
  add({
    turn_id: t2,
    kind: 'tool_start',
    data: { call_id: 'c9', tool: 'filmcraft', title: 'FilmCraft: file.exportFrame' },
  });
  add(
    { turn_id: t2, kind: 'tool_end', data: { call_id: 'c9', ok: true, summary: 'FilmCraft: file.exportFrame done' } },
    2 * SECOND,
  );
  show(
    'c10',
    'Showed 1 image: shot 2',
    'Shot 2, the violet flats: the frame the animatic cuts to at 0:03.',
    [{ kind: 'image', url: '/media/discipline-experiences.webp', name: 'shot02-flats.png', width: 1200, height: 800 }],
    { version: 'Shot 2' },
  );
  show(
    'c11',
    'Showed 2 images as before and after: the dusk grade',
    'Shot 1, Spire City: the reference as generated, and with the dusk grade I would give the film. Drag to compare.',
    [
      { kind: 'image', url: SPIRE.url, name: 'shot01-reference.png', width: 1200, height: 800 },
      { kind: 'image', url: '/media/preview-shot-graded.webp', name: 'shot01-graded.png', width: 1200, height: 800 },
    ],
    { compare: true },
  );
  add({
    turn_id: t2,
    kind: 'tool_start',
    data: { call_id: 'c12', tool: 'filmcraft', title: 'FilmCraft: file.exportMedia' },
  });
  add(
    {
      turn_id: t2,
      kind: 'tool_end',
      data: { call_id: 'c12', ok: true, summary: 'previews/opening-animatic-v1.mp4 · 144 frames at 640 × 360' },
    },
    4 * SECOND,
  );
  show(
    'c13',
    'Showed 1 video: the opening animatic',
    'Animatic of the wide opening: Spire City at dusk, then the violet flats. Six seconds, low resolution, no sound yet.',
    [
      {
        kind: 'video',
        url: '/media/preview-cut.mp4',
        thumb_url: '/media/preview-cut-poster.webp',
        name: 'opening-animatic-v1.mp4',
        seconds: 6,
        width: 640,
        height: 360,
      },
    ],
    { version: 'Animatic v1' },
  );
  add({
    turn_id: t2,
    kind: 'tool_start',
    data: { call_id: 'c14', tool: 'library_keep', title: 'Keeping opening-animatic-v1.mp4 in the library' },
  });
  for (const entry of byTag('@animatic-v1')) {
    add({ turn_id: t2, kind: 'library', data: { asset: entry } }, 2 * SECOND);
  }
  add(
    {
      turn_id: t2,
      kind: 'tool_end',
      data: { call_id: 'c14', ok: true, summary: 'Kept opening-animatic-v1.mp4 in @animatic-v1 (Cuts), 101 KB' },
    },
    SECOND,
  );
  for (const event of shotTally(t2, 'c15', 1)) {
    add(event, 3 * SECOND);
  }
  add({
    turn_id: t2,
    kind: 'text',
    data: {
      text: 'That is the wide opening, kept in the library as @animatic-v1. The other two I can cut the same way once you have seen this one. One decision first:',
    },
  });
  add({
    turn_id: t2,
    kind: 'ask',
    data: {
      question: 'How should the film open?',
      options: [
        'Cold open on Pip in the workshop as the lights die',
        'Wide on the violet flats at dusk, then cut to the city',
        'Title card over the beacon’s last glow',
      ],
      recommended: 'Cold open on Pip in the workshop as the lights die',
    },
  });
  add({ turn_id: t2, kind: 'turn_end', data: {} }, SECOND);

  return events.map((event, index) => ({ event, at: times[index] ?? now }));
}

/**
 * The agent publishing the film's shot tally, a page of its own with a counter that runs (`public/media/demo-shot-tally-*.html`).
 *
 * The page shows Pip's reference through `moody-media://pip`, loads one style sheet from a host the
 * catalog lets a page load from, and counts shots with an inline script, so opening it shows each
 * part of what such a page may do.
 *
 * @param turn The turn that publishes it.
 * @param call The tool call's identifier.
 * @param version Which version of the page: the first, or the update a message asks for.
 * @returns The call's start, the page's event, and the call's end.
 */
function shotTally(turn: TurnId, call: string, version: 1 | 2): EventBody[] {
  const path = `/media/demo-shot-tally-${version}.html`;
  return [
    { turn_id: turn, kind: 'tool_start', data: { call_id: call, tool: 'artifact', title: 'Publishing Shot tally' } },
    {
      turn_id: turn,
      kind: 'artifact',
      data: {
        name: 'shot-tally',
        title: 'Shot tally',
        path: `pages/shot-tally-${version}.html`,
        url: path,
        media: [{ name: 'pip', kind: 'image', url: PIP.url }],
      },
    },
    {
      turn_id: turn,
      kind: 'tool_end',
      data: { call_id: call, ok: true, summary: version === 1 ? 'Published Shot tally' : 'Updated Shot tally' },
    },
  ];
}

/** How often the `streaming` scene's agent writes a snapshot of its answer, in seconds, as the control plane does. */
const SNAPSHOT_EVERY = 0.25;
/** How many words a second the `streaming` scene's agent writes. */
const WORDS_PER_SECOND = 32;
/** How many words the `streaming` scene's first snapshot holds: the control plane writes the first after a few. */
const FIRST_WORDS = 4;

/** The `streaming` scene's answer: plain words first, then the Markdown a reply carries. */
const STREAMED_ANSWER = `Here is how I would play the cold open, beat by beat, so you can see where each board lands before I cut it. The whole thing runs about forty seconds and stays close on @pip the entire time, with the city only ever behind him.

**The beats**, in order:

1. The lights of Violet Flats die block by block, and the hum of the city drops out with them.
2. Pip looks up from the workshop bench; the lamp is the only light left.
3. He pulls the \`beacon\` from its shelf, and the title card cuts in on the first spark.

| Beat | Length | Board |
| --- | --- | --- |
| Lights out | 12 s | Window |
| The bench | 16 s | Workshop |
| First spark | 12 s | Title card |

I kept ~~two~~ three seconds of silence before the spark, since that pause is what makes it land. Say the word and I will lay it on the timeline in [FilmCraft](https://example.com/filmcraft).`;

/**
 * The post the `x-post` scene's answers link to: a long-lived public post of Vercel's official
 * account, which X's embed draws, standing in for one the agent made through a social.
 */
const X_POST_ID = '1683920951807971329';

/** The `x-post` scene's first answer, whose link to the post is a line of its own. */
const X_POST_ANSWER = `Posted the teaser to X with the caption we settled on:

https://x.com/vercel/status/${X_POST_ID}?s=20

I will look at the replies in an hour and tell you which ones are worth answering. The same [link](https://x.com/vercel/status/${X_POST_ID}) works for sharing.`;

/** The `x-post` scene's answer to a message sent there, whose link to the post is inside a sentence. */
const X_POST_REPLY = `It is still up: the post (https://twitter.com/vercel/status/${X_POST_ID}) has its first replies, and none of them needs an answer yet.`;

/**
 * The `streaming` scene's answer, written as the control plane writes one: a snapshot of the block
 * a few words in, then one every {@link SNAPSHOT_EVERY} seconds as the agent writes on, each the
 * whole of the answer so far and `partial`, then the block whole, and the turn's end.
 *
 * @param turn The turn.
 * @param start When the turn starts.
 * @param asked The person's message that starts it, where the log does not have it yet.
 * @param answer The answer it writes.
 * @returns The events, with their times.
 */
function streamedTurn(turn: TurnId, start: number, asked?: string, answer = STREAMED_ANSWER): Scheduled[] {
  const words = answer.match(/\S+\s*/g) ?? [];
  const first = start + 1.2 * SECOND;
  const block = `${String(turn)}-answer`;
  const events: Scheduled[] =
    asked === undefined ? [] : [{ at: start, event: { turn_id: turn, kind: 'user_message', data: { text: asked } } }];
  let count = FIRST_WORDS;
  let at = first;
  for (; count < words.length; count += Math.round(WORDS_PER_SECOND * SNAPSHOT_EVERY), at += SNAPSHOT_EVERY * SECOND) {
    events.push({
      at,
      event: { turn_id: turn, kind: 'text', data: { text: words.slice(0, count).join('').trimEnd(), block, partial: true } },
    });
  }
  const seconds = (at - start) / SECOND;
  events.push(
    { at, event: { turn_id: turn, kind: 'text', data: { text: answer, block } } },
    {
      at: at + 0.2 * SECOND,
      event: {
        turn_id: turn,
        kind: 'usage',
        data: { input_tokens: 6310, output_tokens: 320, cost_usd: 0.04, seconds, agents: 0 },
      },
    },
    { at: at + 0.3 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  );
  return events;
}

/**
 * The film's last turn in the `broke` scene: the person asked for more, and the agent stopped
 * partway because the account's credits ran out, which its line says with the way on.
 *
 * @param at When the turn started.
 * @returns The events, with their times.
 */
function creditsRanOut(at: number): Scheduled[] {
  const turn = 'turn-broke';
  return [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Can you grade the cold open to match the dusk boards?' } } },
    {
      at: at + 4 * SECOND,
      event: { turn_id: turn, kind: 'text', data: { text: 'Matching the grade to the dusk boards, starting with the window shot.' } },
    },
    {
      at: at + 9 * SECOND,
      event: {
        turn_id: turn,
        kind: 'error',
        data: { message: 'Your credits ran out, so I stopped here.', limit: 'credits' },
      },
    },
    { at: at + 9 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * A turn of the film's whose video step needed a plan, for the `no-plan` scene: the step was
 * refused, the turn went on with what it could do, and the line that leads to the plans stands
 * where the step was.
 *
 * @param at When the person wrote.
 * @returns The events, with their times.
 */
function planNeeded(at: number): Scheduled[] {
  const turn = 'turn-plan';
  return [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Can you turn the boards into a 15-second teaser video?' } } },
    {
      at: at + 4 * SECOND,
      event: { turn_id: turn, kind: 'text', data: { text: 'The teaser video is the next step, and it is waiting on you.' } },
    },
    {
      at: at + 5 * SECOND,
      event: {
        turn_id: turn,
        kind: 'error',
        data: {
          message:
            "Cloud engines and video open with a plan or with credits added to your account; free sign-up credits don't cover them.",
          limit: 'plan',
        },
      },
    },
    {
      at: at + 9 * SECOND,
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'Meanwhile I lined up the four boards it opens on, in order, with a beat for each.' },
      },
    },
    { at: at + 9 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * The film's third turn, under way as the page opens, for the `working` scene: the person chose
 * the cold open, and the agent has cut part of it in FilmCraft, looked at the timeline, had one
 * command refused, and thinks and renders while the page watches, so the conversation shows its
 * live line, the steps it already took folded behind it, and a picture of the work under way.
 *
 * @param now When the page opened.
 * @param engine The film's FilmCraft engine.
 * @returns The events, with their times, some of them still to come.
 */
function filmWorking(now: number, engine: Session): Scheduled[] {
  const turn = 'turn-3';
  const at = (seconds: number): number => now + seconds * SECOND;
  const call = (id: string, seconds: number, title: string, ends: number, failure?: string): Scheduled[] => [
    { at: at(seconds), event: { turn_id: turn, kind: 'tool_start', data: { call_id: id, tool: 'filmcraft', title } } },
    {
      at: at(ends),
      event: {
        turn_id: turn,
        kind: 'tool_end',
        data: { call_id: id, ok: failure === undefined, summary: failure ?? `${title} done` },
      },
    },
  ];
  const think = (seconds: number, text: string): Scheduled => ({
    at: at(seconds),
    event: { turn_id: turn, kind: 'thinking', data: { text } },
  });
  // The turn writes its plan five times, the last two a few seconds after the page opens, so its
  // card is seen ticking steps off in place; scoring waits on an engine the project does not have.
  const plan = (seconds: number, done: number): Scheduled => ({
    at: at(seconds),
    event: {
      turn_id: turn,
      kind: 'plan',
      data: {
        items: [
          'Lay the three beats on the timeline',
          'Hold the window board to fill its slot',
          'Render the cold open',
          'Check the lamp’s light against the dusk grade',
          'Export a draft for you to watch',
        ]
          .map((title, index): PlanItem => ({
            id: `cold-${String(index)}`,
            title,
            status: index < done ? 'done' : index === done ? 'active' : 'pending',
          }))
          .concat({ id: 'cold-score', title: 'Score the cold open, once SoundCraft is added', status: 'blocked' }),
      },
    },
  });
  return [
    {
      at: at(-55),
      event: { turn_id: turn, kind: 'user_message', data: { text: 'Cold open on Pip in the workshop as the lights die' } },
    },
    {
      at: at(-52),
      event: { turn_id: turn, kind: 'text', data: { text: 'Good call. Cutting the cold open now, from the boards we have.' } },
    },
    think(-50, 'The workshop needs three beats: Pip at the bench, the lamp flickering, the street going dark through the window.'),
    plan(-49, 0),
    ...call('w1', -47, 'FilmCraft: file.newSequence', -45),
    ...call('w2', -43, 'FilmCraft: timeline.place', -41),
    {
      at: at(-39),
      event: {
        turn_id: turn,
        kind: 'tool_start',
        data: { call_id: 'w3', tool: 'engine_screenshot', title: 'Looking at the timeline', activity: 'analyzing' },
      },
    },
    {
      at: at(-37),
      event: {
        turn_id: turn,
        kind: 'preview',
        data: {
          engine_id: engine.id,
          caption: 'The cold open so far: the bench and the lamp on V1',
          items: [{ kind: 'image', url: '/media/engine-filmcraft.webp', name: 'cold-open-1.png', width: 1200, height: 675 }],
          compare: false,
          step: true,
        },
      },
    },
    { at: at(-36), event: { turn_id: turn, kind: 'tool_end', data: { call_id: 'w3', ok: true, summary: 'Took a screenshot' } } },
    ...call('w4', -33, 'FilmCraft: timeline.place', -31, 'The window board is 2 s, shorter than the 3 s slot.'),
    plan(-30, 1),
    think(-29, 'The window board is only two seconds. Holding its last frame for one more second keeps the beat without a new board.'),
    ...call('w5', -25, 'FilmCraft: clip.hold', -22),
    // Three subagents at work beside the cut, each on a job the agent named, one of them long.
    ...[
      { name: 'research', title: 'Research agent', task: 'Find how carbon-filament lamps glow', detail: 'Reading about carbon-filament lamps', seconds: 3905 },
      { name: 'character', title: 'Continuity agent', task: 'Check Pip looks the same across every workshop board', detail: 'Comparing Pip across the boards', seconds: 290 },
      { name: 'art-direction', title: 'Art direction agent', task: 'Match the dusk grade', detail: 'Matching the dusk grade', seconds: 8 },
    ].map(
      ({ name, title, task, detail, seconds }): Scheduled => ({
        at: at(-24),
        event: {
          turn_id: turn,
          kind: 'agent',
          data: { agent_id: `w-${name}`, group: 'w-help', name, title, task, state: 'working', activity: 'thinking', detail, seconds },
        },
      }),
    ),
    plan(-21, 2),
    ...call('w6', -20, 'Rendering the cold open at 640 × 360', 3),
    think(
      4,
      'The render holds: three beats in eight seconds, the street going dark on the last one. Next, a frame of the lamp to check the light falls off the way the dusk grade does.',
    ),
    plan(5, 3),
    ...call('w7', 9, 'Exporting a frame of the lamp to check the light', 11),
    plan(11.5, 4),
    ...call('w8', 12, 'Exporting a draft of the cold open at 1280 × 720', 600),
    { at: at(601), event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * How long a question or card with a recommendation gives the person before it goes ahead on it,
 * in seconds: the control plane's `DECIDE_SECONDS`.
 */
const DECIDE_SECONDS = 60;

/** The endings the teaser's question offers, the first of them the agent's recommendation. */
const TEASER_ENDINGS = ['Hold on the last lamp going out', 'Cut to the title over black', 'End on Pip’s face in the dark'];

/**
 * The film's third turn in the `decide` scene, under way as the page opens: the person asked for a
 * teaser, and the agent says what it is making, beat by beat, before the long job starts. The
 * video's usual length is known (`expected_seconds`), so its row reads its clock against it; three
 * subagents work beside it, so the tag over the composer counts them down as each finishes. The
 * turn ends on a question that goes ahead on its recommendation after {@link DECIDE_SECONDS} unless
 * the person acts first; going with it brings a card that does the same ({@link teaserMusic}).
 *
 * @param now When the page opened.
 * @returns The events, with their times, the second half of them still to come.
 */
function filmDeciding(now: number): Scheduled[] {
  const turn = 'turn-3';
  const at = (seconds: number): number => now + seconds * SECOND;
  const helper = (
    [name, title, task, activity]: readonly [string, string, string, string],
    state: AgentData['state'],
    detail: string,
    seconds?: number,
  ): EventBody => ({
    turn_id: turn,
    kind: 'agent',
    data: {
      agent_id: `d-${name}`,
      group: 'd-help',
      name,
      title,
      task,
      state,
      activity: state === 'working' ? activity : 'satisfied',
      detail,
      ...(seconds === undefined ? {} : { seconds }),
    },
  });
  const research = ['research', 'Research agent', 'Find a lamp hum and a low gong for the hook', 'searching'] as const;
  const continuity = ['character', 'Continuity agent', 'Check Pip matches his reference in every beat', 'analyzing'] as const;
  const grade = ['art-direction', 'Art direction agent', 'Match the teaser’s grade to the dusk frames', 'curious'] as const;
  return [
    {
      at: at(-500),
      event: { turn_id: turn, kind: 'user_message', data: { text: 'Make a fifteen-second teaser of the cold open' } },
    },
    {
      at: at(-497),
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text: [
            'Here is the teaser I am making, fifteen seconds:',
            '- **0–3 s, hook:** the lamp flickers over Pip’s hands at the bench',
            '- **3–9 s, build:** the street goes dark, window by window',
            '- **9–15 s, cliffhanger:** one lamp left, and it starts to dim',
            '',
            'A video like this usually takes about nine minutes. Meanwhile three helpers find the sound, check Pip’s continuity, and match the grade.',
          ].join('\n'),
        },
      },
    },
    {
      at: at(-490),
      event: {
        turn_id: turn,
        kind: 'tool_start',
        data: {
          call_id: 'd-video',
          tool: 'generate_video',
          title: 'Generating the teaser with Kling 4.5',
          activity: 'creating',
          expected_seconds: 510,
        },
      },
    },
    { at: at(-486), event: helper(research, 'working', 'Listening to lamp hums') },
    { at: at(-486), event: helper(continuity, 'working', 'Comparing Pip across the beats') },
    { at: at(-486), event: helper(grade, 'working', 'Matching the dusk grade') },
    { at: at(6), event: helper(research, 'completed', 'Found a lamp hum and a low gong', 492) },
    { at: at(12), event: helper(continuity, 'completed', 'Pip matches in all three beats', 498) },
    { at: at(18), event: helper(grade, 'completed', 'Graded to the dusk frames', 504) },
    {
      at: at(22),
      event: {
        turn_id: turn,
        kind: 'tool_end',
        data: {
          call_id: 'd-video',
          ok: true,
          summary: 'teaser.mp4 · 15 s · 1280 × 720',
          media: [{ ...ANIMATIC, name: 'teaser.mp4' }],
        },
      },
    },
    {
      at: at(23),
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text: 'The teaser is in. Pip matches his reference in every beat, the grade follows the dusk frames, and the hook has its lamp hum. One choice left before I cut the final:',
        },
      },
    },
    {
      at: at(25),
      event: {
        turn_id: turn,
        kind: 'ask',
        data: {
          question: 'How should the teaser end?',
          options: TEASER_ENDINGS,
          recommended: TEASER_ENDINGS[0],
          decide_seconds: DECIDE_SECONDS,
        },
      },
    },
    {
      at: at(25.3),
      event: {
        turn_id: turn,
        kind: 'usage',
        data: { input_tokens: 21400, output_tokens: 612, cost_usd: 0.14, seconds: 525, agents: 3 },
      },
    },
    { at: at(25.5), event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * The card the `decide` scene's agent asks the teaser's music with, over the teaser as cut: it
 * opens on its recommendation. Its video carries its picture, as a card's file does when the
 * control plane signs it.
 */
const TEASER_MUSIC_CARD: UiData = {
  ui_id: 'ui-teaser-music',
  title: 'Music for the teaser',
  kind: 'components',
  spec: {
    type: 'stack',
    children: [
      { type: 'video', src: 'teaser', caption: 'The teaser as cut, with no music yet' },
      {
        type: 'pick',
        id: 'music',
        label: 'Under the three beats',
        options: [
          { value: 'hum', label: 'The lamp hum alone', note: 'Quiet, close, and it dies with the light.' },
          { value: 'strings', label: 'Low strings', note: 'Builds to the last lamp.' },
          { value: 'silence', label: 'Silence, then the gong', note: 'Nothing until the cliffhanger.' },
        ],
        value: 'hum',
      },
      { type: 'field', id: 'note', label: 'Anything else?', placeholder: 'Louder at the end…', lines: 2 },
    ],
  },
  submit: 'Use this music',
  waits: true,
  media: [{ name: 'teaser', kind: 'video', url: '/media/preview-cut.mp4', thumb_url: '/media/preview-cut-poster.webp' }],
  decide_seconds: DECIDE_SECONDS,
};

/**
 * The `decide` scene's answer to how the teaser ends: the agent takes it and asks the music with a
 * card that opens on its recommendation and goes ahead on it after {@link DECIDE_SECONDS} too.
 *
 * @param turn The turn.
 * @param at When each event is written, by seconds into the turn.
 * @returns The turn's events.
 */
function teaserMusic(turn: TurnId, at: (seconds: number) => number): Scheduled[] {
  return [
    {
      at: at(1),
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'Ending on the last lamp. The music is the last thing to settle, and I would keep it to the lamp’s hum:' },
      },
    },
    { at: at(1.6), event: { turn_id: turn, kind: 'ui', data: TEASER_MUSIC_CARD } },
    {
      at: at(1.8),
      event: {
        turn_id: turn,
        kind: 'usage',
        data: { input_tokens: 8800, output_tokens: 120, cost_usd: 0.04, seconds: 1.8, agents: 0 },
      },
    },
    { at: at(2), event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * The game's conversation: the agent starting an Unreal engine and putting its Desktop on the
 * screen, the developer cloning the game there, and the agent reporting what it found.
 *
 * @param start When the first turn starts.
 * @param cloned When the developer says the game is cloned, which starts the second.
 * @param engine The Unreal engine the agent started.
 * @returns The events, in order, with their times.
 */
function gameEvents(start: number, cloned: number, engine: Session): Scheduled[] {
  const first = 'game-turn-1';
  const second = 'game-turn-2';
  const step = (seconds: number, event: EventBody): Scheduled => ({ at: start + seconds * SECOND, event });
  const later = (seconds: number, event: EventBody): Scheduled => ({ at: cloned + seconds * SECOND, event });
  return [
    step(0, {
      turn_id: first,
      kind: 'user_message',
      data: { text: 'Our game, Ember Ridge, is on GitHub. Let’s work on it in Unreal.' },
    }),
    step(3, {
      turn_id: first,
      kind: 'text',
      data: {
        text: `I’ll start Unreal Engine on a Builder machine, ${String(demoRate(GAME_TIER))} credits an hour. It builds and publishes the game and shows you pictures of it; the Unreal Editor itself is a step away whenever you want to watch. It comes up as a desktop with the GitHub client, Git LFS, Firefox, and Blender, so the game comes in first.`,
      },
    }),
    step(4, {
      turn_id: first,
      kind: 'tool_start',
      data: { call_id: 'g1', tool: 'engine_start', title: 'Starting Unreal Engine' },
    }),
    step(70, { turn_id: first, kind: 'engine', data: { engine } }),
    step(71, {
      turn_id: first,
      kind: 'tool_end',
      data: { call_id: 'g1', ok: true, summary: 'Unreal Engine is running' },
    }),
    step(72, {
      turn_id: first,
      kind: 'tool_start',
      data: { call_id: 'g2', tool: 'engine_show', title: 'Showing Desktop on the screen' },
    }),
    step(72.2, { turn_id: first, kind: 'screen', data: { engine_id: engine.id, stream: DESKTOP_STREAM } }),
    step(72.4, {
      turn_id: first,
      kind: 'tool_end',
      data: { call_id: 'g2', ok: true, summary: 'Desktop on the screen' },
    }),
    step(73, {
      turn_id: first,
      kind: 'text',
      data: {
        text: 'It’s up, and your screen shows its **Desktop**. Open the GitHub client there, sign in, and clone the game into the project’s folder under `projects/`, so the clone stays in your workspace. Git LFS comes along with it.',
      },
    }),
    step(74, { turn_id: first, kind: 'turn_end', data: {} }),
    later(0, { turn_id: second, kind: 'user_message', data: { text: 'Cloned it.' } }),
    later(2, {
      turn_id: second,
      kind: 'tool_start',
      data: { call_id: 'g3', tool: 'unreal_projects', title: 'Looking for Unreal projects in the engine' },
    }),
    later(3, {
      turn_id: second,
      kind: 'tool_end',
      data: { call_id: 'g3', ok: true, summary: 'EmberRidge (5.9, C++)' },
    }),
    later(5, {
      turn_id: second,
      kind: 'text',
      data: {
        text: 'Found it: **EmberRidge**, in `projects/demo-game/ember-ridge`.\n- **Unreal Engine 5.9**, this engine’s version, so it opens as it is.\n- **C++**: one module, `EmberRidge`, which compiles for Linux before the editor opens. The first build takes the longest.\n- **4 plugins**: Common UI, Enhanced Input, Gameplay Abilities, and Modeling Tools.\n- **Git LFS** for the assets, 3.2 GB in all.',
      },
    }),
    later(6, {
      turn_id: second,
      kind: 'ask',
      data: {
        question: 'Shall I open EmberRidge in Unreal?',
        options: ['Open it in Unreal', 'Not yet'],
        recommended: 'Open it in Unreal',
      },
    }),
    later(6.5, { turn_id: second, kind: 'turn_end', data: {} }),
  ];
}

/**
 * Whether the catalog offers Unreal Engine on the person's own license (status `byol`), the one
 * case where the Epic connection brings the editor; otherwise the editor comes installed.
 *
 * @returns `true` while Unreal's editor comes on the person's own Epic link.
 */
function unrealOnOwnLicense(): boolean {
  const unreal = findApp('unreal');
  return unreal !== undefined && isOwnLicense(unreal);
}

/**
 * The demo agent's answer to being asked to open the game in Unreal: the editor opening and the
 * screen switching to it, or, without the Epic link, the steps that bring the editor.
 *
 * @param turn The turn.
 * @param at When each event is written, by seconds into the turn.
 * @param epicLinked Whether the demo's Epic connection is linked to Epic.
 * @returns The turn's events.
 */
function openInUnreal(turn: TurnId, at: (seconds: number) => number, epicLinked: boolean): Scheduled[] {
  if (!epicLinked && unrealOnOwnLicense()) {
    const steps = (findApp('unreal')?.license?.steps ?? []).map((step, index) => `${index + 1}. ${step}`).join('\n');
    return [
      {
        at: at(1),
        event: {
          turn_id: turn,
          kind: 'tool_start',
          data: { call_id: `${turn}-u`, tool: 'unreal_open', title: 'Opening EmberRidge in Unreal' },
        },
      },
      {
        at: at(3),
        event: {
          turn_id: turn,
          kind: 'tool_end',
          data: { call_id: `${turn}-u`, ok: false, summary: 'The Unreal Editor needs the Epic link' },
        },
      },
      {
        at: at(4),
        event: {
          turn_id: turn,
          kind: 'text',
          data: {
            text: `The Unreal Editor runs on your own Epic account, and the GitHub account you connected for Epic isn’t linked to one yet. One step, in three parts:\n${steps}\n\nThen stop this Unreal engine and start it again: the start brings your own copy of the editor. The Desktop and your clone stay as they are.`,
          },
        },
      },
      { at: at(4.5), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ];
  }
  const call = `${turn}-u`;
  /**
   * A picture of the game the Game view shows, as the agent posts one.
   *
   * @param seconds When it is shown.
   * @param id The call's identifier.
   * @param board What it is on the Game view.
   * @param caption What it shows.
   * @param file Its file under the site's media, and the name the machine gave it.
   * @returns Its events.
   */
  const picture = (
    seconds: number,
    id: string,
    board: 'asset' | 'overview',
    caption: string,
    file: { media: string; name: string; width: number; height: number },
  ): Scheduled[] => [
    {
      at: at(seconds),
      event: {
        turn_id: turn,
        kind: 'tool_start',
        data: {
          call_id: id,
          tool: 'unreal_preview',
          title: board === 'overview' ? 'Drawing the level from above' : 'Picturing an asset',
        },
      },
    },
    {
      at: at(seconds + 1.6),
      event: {
        turn_id: turn,
        kind: 'preview',
        data: {
          engine_id: GAME_ENGINE,
          caption,
          items: [{ kind: 'image', url: `/media/${file.media}`, name: file.name, width: file.width, height: file.height }],
          compare: false,
          board,
        },
      },
    },
    {
      at: at(seconds + 1.8),
      event: { turn_id: turn, kind: 'tool_end', data: { call_id: id, ok: true, summary: caption } },
    },
  ];
  const asset = (seconds: number, id: string, caption: string, media: string): Scheduled[] =>
    picture(seconds, id, 'asset', caption, { media: `preview-ember-${media}.webp`, name: `${media}.png`, width: 640, height: 640 });
  return [
    { at: at(1), event: { turn_id: turn, kind: 'text', data: { text: 'Opening EmberRidge in Unreal Engine.' } } },
    {
      at: at(1.5),
      event: {
        turn_id: turn,
        kind: 'tool_start',
        data: { call_id: call, tool: 'unreal_open', title: 'Opening EmberRidge in Unreal' },
      },
    },
    {
      at: at(4),
      event: {
        turn_id: turn,
        kind: 'tool_end',
        data: { call_id: call, ok: true, summary: 'EmberRidge is open' },
      },
    },
    { at: at(4.2), event: { turn_id: turn, kind: 'screen', data: { engine_id: GAME_ENGINE, stream: GAME_STREAM } } },
    { at: at(4.4), event: { turn_id: turn, kind: 'plan', data: { items: gamePlan(true) } } },
    ...picture(5, `${turn}-p1`, 'overview', 'EmberRidge_Main from above: the trail, the rope bridge, and the watchtower', {
      media: 'preview-ember-overview.webp',
      name: 'emberridge-main.png',
      width: 1600,
      height: 1074,
    }),
    ...asset(7.2, `${turn}-p2`, 'Scout, the bot that walks the trail with the ranger', 'scout'),
    ...asset(9.2, `${turn}-p3`, 'The watchtower at the end of the ridge', 'watchtower'),
    ...asset(11.2, `${turn}-p4`, 'A trail lantern', 'lantern'),
    ...asset(13.2, `${turn}-p5`, 'Supply crate', 'crate'),
    {
      at: at(15.5),
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text: 'EmberRidge is open, and your screen is on the **Game** view: the level from above and the models in it. This machine builds without the editor’s picture, so these are what you see as I work. To watch and work in the Unreal Editor yourself, press **Open Unreal Editor** there; to play the game in a browser, publish it and press **Play**.',
        },
      },
    },
    { at: at(16), event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * The demo game further on, as the scenes that open there have it: the person asked to open the
 * game a few minutes ago, and the agent opened it and drew the level and its assets.
 *
 * @param at When the person asked.
 * @param epicLinked Whether the demo's Epic connection is linked to Epic.
 * @returns The turn's events.
 */
function gameOpened(at: number, epicLinked: boolean): Scheduled[] {
  const turn = 'game-turn-3';
  return [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Open it in Unreal' } } },
    ...openInUnreal(turn, (seconds) => at + seconds * SECOND, epicLinked),
  ];
}

/** The score's plan as the demo opens. */
function scorePlan(): PlanItem[] {
  return [
    { id: 's1', title: 'Agree the brief: tempo, key, instruments, length', status: 'done' },
    { id: 's2', title: 'Write the theme’s first eight bars on piano', status: 'done' },
    { id: 's3', title: 'Choose where the theme goes next', status: 'active' },
    { id: 's4', title: 'Arrange, mix, and master to -14 LUFS', status: 'pending' },
  ];
}

/**
 * The score's conversation: the agent writing the first eight bars of a theme in SoundCraft,
 * bouncing them, and showing the bounce as a preview the person can play before deciding.
 *
 * @param start When the conversation began.
 * @param engine The SoundCraft engine the agent opened.
 * @returns The events, in order, with their times.
 */
function scoreEvents(start: number, engine: Session): Scheduled[] {
  const turn = 'score-1';
  const step = (seconds: number, event: EventBody): Scheduled => ({ at: start + seconds * SECOND, event });
  const call = (seconds: number, id: string, tool: string, title: string, took: number, summary: string): Scheduled[] => [
    step(seconds, { turn_id: turn, kind: 'tool_start', data: { call_id: id, tool, title } }),
    step(seconds + took, { turn_id: turn, kind: 'tool_end', data: { call_id: id, ok: true, summary } }),
  ];
  return [
    step(0, {
      turn_id: turn,
      kind: 'user_message',
      data: {
        text:
          'A theme for a lighthouse keeper: slow, warm, a little lonely. About two minutes. Start with piano alone, ' +
          'and send me a lead sheet and notes for the strings.',
      },
    }),
    step(6, {
      turn_id: turn,
      kind: 'text',
      data: {
        text:
          'A slow theme in A minor at 72 BPM, in four-bar phrases, the melody leaving room at the end of each. ' +
          'I will write the first eight bars on piano in SoundCraft and play them to you before going further.',
      },
    }),
    step(8, { turn_id: turn, kind: 'plan', data: { items: scorePlan() } }),
    step(10, {
      turn_id: turn,
      kind: 'tool_start',
      data: { call_id: 'm1', tool: 'engine_start', title: 'Starting SoundCraft' },
    }),
    step(24, { turn_id: turn, kind: 'engine', data: { engine } }),
    step(25, {
      turn_id: turn,
      kind: 'tool_end',
      data: { call_id: 'm1', ok: true, summary: 'SoundCraft is running' },
    }),
    ...call(30, 'm2', 'engine_call', 'SoundCraft: midi.note_add', 38, 'Tempo 72, A minor, one piano track, 34 notes'),
    ...call(
      72,
      'm3',
      'engine_call',
      'SoundCraft: file.bounce_mix',
      2,
      'previews/theme-bars-1-8.wav · 10.2 s · -19.3 LUFS',
    ),
    step(76, {
      turn_id: turn,
      kind: 'tool_start',
      data: { call_id: 'm4', tool: 'preview', title: 'Preparing a preview' },
    }),
    step(79, {
      turn_id: turn,
      kind: 'preview',
      data: {
        engine_id: engine.id,
        caption: 'The theme’s first eight bars, piano alone: A minor, 72 BPM, nothing mixed yet.',
        items: [{ kind: 'audio', url: '/media/preview-theme.m4a', name: 'theme-bars-1-8.wav', seconds: 10.2 }],
        compare: false,
        version: 'First eight bars',
      },
    }),
    step(80, {
      turn_id: turn,
      kind: 'tool_end',
      data: { call_id: 'm4', ok: true, summary: 'Showed 1 audio: the theme’s first eight bars' },
    }),
    step(81, {
      turn_id: turn,
      kind: 'preview',
      data: {
        engine_id: engine.id,
        caption: 'The lead sheet of the eight bars, with the chords over the melody.',
        items: [
          {
            kind: 'file',
            url: '/media/preview-lead-sheet.pdf',
            thumb_url: '/media/preview-lead-sheet.webp',
            name: 'theme-lead-sheet.pdf',
          },
        ],
        compare: false,
        version: 'Lead sheet',
      },
    }),
    step(82, {
      turn_id: turn,
      kind: 'preview',
      data: {
        engine_id: engine.id,
        caption: 'Notes for the strings on the repeat.',
        items: [{ kind: 'file', url: '/media/preview-cue-notes.md', name: 'strings-notes.md' }],
        compare: false,
        version: 'Strings notes',
      },
    }),
    step(84, {
      turn_id: turn,
      kind: 'text',
      data: {
        text:
          'Play the eight bars above. They sit at -19.3 LUFS with peaks at -4.8 dBFS, so there is room for strings. ' +
          'The second phrase answers the first a third lower; tell me if it should rise instead.',
      },
    }),
    step(86, {
      turn_id: turn,
      kind: 'ask',
      data: {
        question: 'Where should the theme go next?',
        options: [
          'Repeat it with strings under the piano',
          'A second, brighter section in C major',
          'Keep it piano alone and let it breathe',
        ],
        recommended: 'Repeat it with strings under the piano',
      },
    }),
    step(87, { turn_id: turn, kind: 'turn_end', data: {} }),
  ];
}

/**
 * A tag as the control plane stores it (`normal_tag` in `moody/control/service.py`): `@` and its
 * name, lowercase, however it was typed.
 *
 * @param typed The tag as given, with its `@` or without, or `undefined` for none.
 * @returns The tag, or `null` for one that comes to nothing.
 */
function storedTag(typed: string | undefined): string | null {
  const name = normalizeTag(typed ?? '');
  return name === '' ? null : tagText(name);
}

/** The largest file the demo's library takes, as the control plane's (`MEDIA_LIMIT_BYTES`). */
const DEMO_MEDIA_LIMIT_BYTES = 200 * 1024 * 1024;

/** What Moody's own connector does in the demo, as a control plane with both of its services answers. */
const DEMO_MOODY: readonly MoodyGroup[] = [
  { id: 'search', name: 'Search and SEO', detail: 'Search results, keyword volume, rankings, and backlinks.', models: [] },
  {
    id: 'socials',
    name: 'Socials',
    detail: 'Profiles, posts, comments, and trends on TikTok, Instagram, YouTube, and X.',
    models: [],
  },
  { id: 'web', name: 'Web', detail: 'Opens and reads pages, even ones that need a browser.', models: [] },
  { id: 'people', name: 'People and companies', detail: 'A company’s facts, reviews, and the people behind it.', models: [] },
  {
    id: 'images',
    name: 'Images',
    detail: 'Pictures from words or from references.',
    models: ['Nano Banana 2', 'Nano Banana Pro', 'Muse Image 2', 'Nano Banana 3'],
  },
  {
    id: 'video',
    name: 'Video',
    detail: 'Shots from words, a picture, or references.',
    models: ['Kling 4.5', 'Seedance 2.5', 'Happy Wan'],
  },
  {
    id: 'sound',
    name: 'Voice, music, and sound',
    detail: 'Spoken lines, songs, and sound effects.',
    models: ['MiniMax Music 3', 'ElevenLabs Sound Effects v3', 'Gemini 3.8 Flash TTS'],
  },
  { id: '3d', name: '3D', detail: 'Models from words or a picture.', models: [] },
];

/** How fast an attachment uploads in the demo, in bytes a second, with a moment more for any file. */
const DEMO_UPLOAD_BYTES_PER_SECOND = 400_000;

/**
 * The tag of an attached file's entry, as the control plane gives one (`attachment_tag`): its name
 * without its ending, written as a tag, numbered from 2 where another entry has it.
 *
 * @param name The file's name.
 * @param taken The tags the library's entries have.
 * @returns The tag, with its `@`.
 */
function attachmentTag(name: string, taken: ReadonlySet<string>): string {
  const stem =
    name
      .replace(/\.[^./]*$/, '')
      .normalize('NFKD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .replace(/[^a-z0-9_-]+/g, '-')
      .replace(/^[-_]+|[-_]+$/g, '')
      .slice(0, 48) || 'attachment';
  let tag = `@${stem}`;
  for (let number = 2; taken.has(tag); number += 1) {
    tag = `@${stem.slice(0, 48 - String(number).length - 1)}-${String(number)}`;
  }
  return tag;
}

/**
 * A project's repositories as the control plane sends them: the list, and its first as the main one.
 *
 * @param repos The repositories, each `owner/name`, in order.
 * @returns The project's fields that hold them.
 */
function linkedTo(repos: string[]): Pick<Project, 'github_repo' | 'github_repos'> {
  return { github_repos: repos, github_repo: repos[0] ?? null };
}

/**
 * Whether two `owner/name` are the same repository, as GitHub compares them, without regard to case.
 *
 * @param one A repository.
 * @param other Another.
 * @returns Whether they are the same.
 */
function sameRepo(one: string, other: string): boolean {
  return one.toLowerCase() === other.toLowerCase();
}

/** The demo's projects, as the sidebar lists them. */
function demoProjects(now: number): Project[] {
  const project = (
    fields: Pick<Project, 'id' | 'name' | 'discipline' | 'format'> & Partial<Project>,
    age: number,
  ): Project => ({
    pinned: false,
    ...linkedTo([]),
    // A stand-in for the control plane's name, which it draws from the project's id
    agent_branch: `moody/peaceful-melies-${fields.id.slice(0, 8)}`,
    library_sections: [],
    plan: [],
    memory: true,
    created_at: new Date(now - age - 2 * DAY).toISOString(),
    updated_at: new Date(now - age).toISOString(),
    ...fields,
  });
  return [
    project(
      {
        id: 'demo-film',
        name: 'The Beacon',
        discipline: 'media',
        format: 'Film & TV',
        pinned: true,
        ...linkedTo([`${LOGIN}/the-beacon`]),
        library_sections: ['Characters', 'Environments', 'Props', 'Sound', 'Cuts'],
        plan: filmPlan('opening'),
      },
      4 * MINUTE,
    ),
    project(
      {
        id: 'demo-commercial',
        name: 'Northwind runner launch',
        discipline: 'media',
        format: 'Commercials',
        pinned: true,
        library_sections: ['Products', 'Shots'],
      },
      2 * DAY,
    ),
    project(
      {
        id: 'demo-game',
        name: 'Ember Ridge',
        discipline: 'games',
        format: 'Game',
        library_sections: ['Environments', 'Props'],
        plan: gamePlan(false),
        // Answered "always allow" in an earlier approval, so the Environment panel lists it
        permissions: { engine_start: ALWAYS },
      },
      6 * MINUTE,
    ),
    project(
      { id: 'demo-interior', name: 'Glasshouse retreat', discipline: 'architecture', format: 'Interior' },
      5 * HOUR,
    ),
    project({ id: 'demo-vertical', name: 'Spire City', discipline: 'media', format: 'Vertical Shows' }, DAY + 3 * HOUR),
    project({ id: 'demo-art', name: 'Ember peaks key art', discipline: 'art', format: 'Concept art' }, 3 * DAY),
    project(
      { id: 'demo-score', name: 'Lighthouse theme', discipline: 'music', format: 'Score', plan: scorePlan() },
      8 * MINUTE,
    ),
  ];
}

/**
 * Weeks of the film's earlier work, for the `sessions` scene: sixty turns of a few dozen lines
 * each, so its log is thousands of events long and opens at its end.
 *
 * @param from When the first was written.
 * @returns The events, a minute apart.
 */
function earlierTurns(from: number): Scheduled[] {
  const events: Scheduled[] = [];
  for (let turn = 0; turn < 60; turn += 1) {
    const turnId = `earlier-${turn}`;
    const at = (): number => from + events.length * MINUTE;
    events.push({ at: at(), event: { turn_id: turnId, kind: 'user_message', data: { text: `Revise shot ${turn + 1}.` } } });
    for (let line = 0; line < 38; line += 1) {
      events.push({
        at: at(),
        event: { turn_id: turnId, kind: 'text', data: { text: `Shot ${turn + 1}, pass ${line + 1}: timing tightened.` } },
      });
    }
    events.push({ at: at(), event: { turn_id: turnId, kind: 'turn_end', data: {} } });
  }
  return events;
}

/** The repositories the demo's GitHub account has. */
function demoRepos(now: number): GitHubRepo[] {
  return [
    {
      full_name: `${LOGIN}/the-beacon`,
      private: true,
      html_url: `https://github.com/${LOGIN}/the-beacon`,
      updated_at: new Date(now - 4 * MINUTE).toISOString(),
    },
    {
      full_name: `${LOGIN}/northwind-launch`,
      private: true,
      html_url: `https://github.com/${LOGIN}/northwind-launch`,
      updated_at: new Date(now - 2 * DAY).toISOString(),
    },
    {
      full_name: `${LOGIN}/portfolio`,
      private: false,
      html_url: `https://github.com/${LOGIN}/portfolio`,
      updated_at: new Date(now - 9 * DAY).toISOString(),
    },
    ...['beacon-score', 'beacon-unreal', 'brand-kit', 'shot-tools', 'sound-library', 'title-cards'].map((name, at) => ({
      full_name: `${LOGIN}/${name}`,
      private: true,
      html_url: `https://github.com/${LOGIN}/${name}`,
      updated_at: new Date(now - (at + 1) * HOUR).toISOString(),
    })),
  ];
}

/**
 * An event as one reading of the log returns it: each file it carries under an address of that
 * reading, the way the control plane signs a file afresh for each one.
 *
 * @param event The event as it was written.
 * @param read Which reading of the log this is.
 * @returns The event with that reading's addresses.
 */
function readAs(event: EventBody, read: number): EventBody {
  // A file the page made in memory (`blob:`, a recording or an upload) has no address to sign, and takes no query.
  const sign = <File extends { url: string }>(file: File): File =>
    file.url.startsWith('blob:') ? file : { ...file, url: `${file.url}${file.url.includes('?') ? '&' : '?'}read=${read}` };
  switch (event.kind) {
    case 'tool_end':
      return event.data.media === undefined ? event : { ...event, data: { ...event.data, media: event.data.media.map(sign) } };
    case 'preview':
      return { ...event, data: { ...event.data, items: event.data.items.map(sign) } };
    case 'ui':
      return { ...event, data: { ...event.data, media: event.data.media.map(sign) } };
    case 'artifact':
      return { ...event, data: { ...sign(event.data), media: event.data.media.map(sign) } };
    default:
      return event;
  }
}

/** The skill every project's agent reads in the demo. */
const STUDIO_SKILL: SkillInfo = {
  name: 'studio',
  description: 'How a production runs across engines, and how work moves between them as files.',
};

/** The skill a film's agent reads in the demo. */
const MOVIE_SKILL: SkillInfo = {
  name: 'movie',
  description: 'A film from idea to cut: the story, the cast, and the art style first, then shots, then the edit.',
};

/** What the skill of each engine that has one teaches, by the engine's app. */
const ENGINE_SKILLS: Readonly<Record<string, string | undefined>> = {
  filmcraft: 'Cutting, color, sound, titles, and export in FilmCraft.',
  photocraft: 'Layers, masks, retouching, and key art in PhotoCraft.',
  soundcraft: 'Writing, arranging, mixing, and mastering in SoundCraft.',
  lightcraft: 'Developing and grading photographs in LightCraft.',
  vectorcraft: 'Logos, identities, and patterns in VectorCraft.',
  cadcraft: 'Drafting buildings and products in CADCraft.',
  unreal: 'Opening, building, and working in Unreal projects.',
};

/**
 * Picks what the demo's agent says to a message, by what the message is.
 *
 * @param project The project.
 * @param text The person's message.
 * @param turn The turn it starts.
 * @param start When the turn starts.
 * @param epicLinked Whether the demo's Epic connection is linked to Epic.
 * @param history What was written in the project before this message.
 * @param limits The account's limits for a turn.
 * @returns The turn.
 */
function reply(
  project: Project,
  text: string,
  turn: TurnId,
  start: number,
  epicLinked: boolean,
  history: readonly Scheduled[],
  limits: TurnLimits,
): Script {
  const at = (seconds: number): number => start + seconds * SECOND;
  if (project.id === MOVIE_PROJECT) {
    return movieTurn(history, turn, start, limits);
  }
  if (asksWorld(project, text)) {
    return worldTurn(turn, start, history.filter((scheduled) => scheduled.event.kind === 'game').length + 1);
  }
  if (project.id === 'demo-game' && /\bopen\b.*\bunreal\b/i.test(text)) {
    return { events: openInUnreal(turn, at, epicLinked) };
  }
  if (project.id === 'demo-film' && /\b(page|tally)\b/i.test(text)) {
    const steps = shotTally(turn, `${turn}-page`, 2).map((event, index) => ({ at: at(1 + index * 0.6), event }));
    return {
      events: [
        ...steps,
        {
          at: at(2.6),
          event: {
            turn_id: turn,
            kind: 'text',
            data: { text: 'Updated the shot tally: scene 1 now counts the three shots of the cold open, beside Pip.' },
          },
        },
        {
          at: at(2.9),
          event: {
            turn_id: turn,
            kind: 'usage',
            data: { input_tokens: 9120, output_tokens: 840, cost_usd: 0.06, seconds: 2.9, agents: 0 },
          },
        },
        { at: at(3), event: { turn_id: turn, kind: 'turn_end', data: {} } },
      ],
    };
  }
  if (project.id === 'demo-film' && TEASER_ENDINGS.includes(text)) {
    return { events: teaserMusic(turn, at) };
  }
  const opening = /cold open|workshop|violet flats|title card/i.test(text) && project.id === 'demo-film';
  if (opening) {
    return { events: filmOpening(turn, at) };
  }
  return {
    events: [
      {
        at: at(1.5),
        event: {
          turn_id: turn,
          kind: 'text',
          data: {
            text: 'Got it. This is the demo, so nothing is generated here, but in a real project I would get to work now and check in with you before any decision that is yours.',
          },
        },
      },
      {
        at: at(1.9),
        event: {
          turn_id: turn,
          kind: 'usage',
          data: { input_tokens: 5240, output_tokens: 61, cost_usd: 0.03, seconds: 1.9, agents: 0 },
        },
      },
      { at: at(2), event: { turn_id: turn, kind: 'turn_end', data: {} } },
    ],
  };
}

/**
 * The film agent's answer to how the film should open: the shot list for scene 1.
 *
 * @param turn The turn.
 * @param at When each event is written, by seconds into the turn.
 * @returns The turn's events.
 */
function filmOpening(turn: TurnId, at: (seconds: number) => number): Scheduled[] {
  return [
    {
      at: at(1.2),
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text: 'Good call. Opening on @pip keeps us close to him from the first frame, and the lights dying behind him sets the clock running. Writing the shot list for scene 1 now.',
        },
      },
    },
    {
      at: at(2),
      event: {
        turn_id: turn,
        kind: 'tool_start',
        data: { call_id: `${turn}-a`, tool: 'github_save', title: 'Shot list for scene 1' },
      },
    },
    {
      at: at(4.5),
      event: {
        turn_id: turn,
        kind: 'tool_end',
        data: { call_id: `${turn}-a`, ok: true, summary: 'shots.md · 6 shots · 0:52' },
      },
    },
    { at: at(4.8), event: { turn_id: turn, kind: 'plan', data: { items: filmPlan('answered') } } },
    {
      at: at(5.6),
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text: '### Scene 1\n- **1A** Close on @pip’s hands at the bench, the workshop lamp flickering.\n- **1B** The window: Spire City’s towers going dark, block by block.\n- **1C** @beacon on the shelf, cold.\n\nShall I generate 1A to 1C with Kling 4.5, using the references in the library?',
        },
      },
    },
    {
      at: at(5.9),
      event: {
        turn_id: turn,
        kind: 'usage',
        data: { input_tokens: 18460, output_tokens: 412, cost_usd: 0.12, seconds: 5.9, agents: 0 },
      },
    },
    { at: at(6), event: { turn_id: turn, kind: 'turn_end', data: {} } },
  ];
}

/**
 * A Discord webhook's address, as the control plane takes one: on Discord's API under any of its
 * hosts, naming the webhook and its token. The first group is the webhook's identifier.
 */
const DISCORD_WEBHOOK = /^https:\/\/(?:(?:ptb|canary)\.)?discord(?:app)?\.com\/api(?:\/v\d+)?\/webhooks\/(\d+)\/[\w-]+\/?$/;

/**
 * Where a channel of the demo's Discord server opens, as the control plane gives it.
 *
 * @param channel A number told apart from every other channel's.
 * @returns The channel's page in Discord.
 */
function demoChannel(channel: number): string {
  return `https://discord.com/channels/1182736455012345678/11827364550${String(channel).padStart(8, '0')}`;
}

/** The name Discord gives the first webhook made in a channel, which the person can change there. */
const DISCORD_FIRST_WEBHOOK = 'Captain Hook';
/** The server the person picks on Discord's page in the demo, which names the social it makes. */
const DISCORD_SERVER = 'Short Film Club';

/** The account the person signs in to on each hosted network's page in the demo: its handle, and its page there. */
const HOSTED_ACCOUNTS: Readonly<Record<HostedNetwork, { handle: string; url: string }>> = {
  instagram: { handle: '@shortfilmclub', url: 'https://www.instagram.com/shortfilmclub/' },
  tiktok: { handle: '@shortfilmclub', url: 'https://www.tiktok.com/@shortfilmclub' },
  youtube: { handle: '@ShortFilmClub', url: 'https://www.youtube.com/@ShortFilmClub' },
  x: { handle: 'shortfilmclub', url: 'https://x.com/shortfilmclub' },
};

/**
 * The club's account on a hosted network, as the control plane's sync lists it once the person
 * signed in to it.
 *
 * @param network The network.
 * @param id The social's identifier.
 * @param connectedAt When it was connected, as an ISO 8601 timestamp.
 * @returns The social.
 */
function hostedAccount(network: HostedNetwork, id: string, connectedAt: string): Social {
  const { handle, url } = HOSTED_ACCOUNTS[network];
  return {
    id,
    network,
    name: DISCORD_SERVER,
    via: 'upload-post',
    server: null,
    handle,
    needs_reconnect: false,
    url,
    connected_at: connectedAt,
    last_posted_at: null,
  };
}

/**
 * Gives the commercial and the game of `socials-elsewhere` the club's socials, the film none: the
 * channel picked on Discord's page in both, a pasted devlog channel in the game, and the club's
 * Instagram account in the commercial.
 *
 * @param opened When the demo opened, in milliseconds.
 * @param webhooks The webhook each social posts through, by its identifier, which this fills.
 * @param socials Each project's socials, which this fills.
 */
function elsewhereSocials(opened: number, webhooks: Map<string, string>, socials: Map<string, Social[]>): void {
  const at = (days: number): string => new Date(opened - days * DAY).toISOString();
  /** The club's channel picked on Discord's page, as one project or the other connected it. */
  const renders = (id: string, days: number): Social => ({
    id,
    network: 'discord',
    name: '#renders',
    via: 'oauth',
    server: DISCORD_SERVER,
    url: demoChannel(2),
    connected_at: at(days),
    last_posted_at: null,
  });
  webhooks.set('demo-social-renders-ad', 'demo-webhook-renders');
  webhooks.set('demo-social-renders-game', 'demo-webhook-renders');
  webhooks.set('demo-social-devlog', 'demo-webhook-devlog');
  socials.set('demo-commercial', [
    hostedAccount('instagram', 'demo-social-instagram-ad', at(6)),
    renders('demo-social-renders-ad', 4),
  ]);
  socials.set('demo-game', [
    renders('demo-social-renders-game', 2),
    {
      id: 'demo-social-devlog',
      network: 'discord',
      name: '#devlog',
      via: 'webhook',
      server: null,
      url: demoChannel(3),
      connected_at: at(1),
      last_posted_at: null,
    },
  ]);
}

/**
 * The club's ad account on a platform, as the control plane's sync lists it once the person signed
 * in to it on the ads service's page.
 *
 * @param platform The platform.
 * @param id The ad account's identifier.
 * @param connectedAt When it was connected, as an ISO 8601 timestamp.
 * @returns The ad account.
 */
function clubAdAccount(platform: AdPlatform, id: string, connectedAt: string): AdAccount {
  return { id, platform, ...AD_ACCOUNTS[platform], via: 'pipeboard', needs_reconnect: false, connected_at: connectedAt };
}

/** How long after a first message the demo's naming arrives, about as long as the naming model takes. */
const NAMING_MS = 1800;

/**
 * What the demo's naming makes of a first message, in place of the naming model's answer: its
 * first words as the name, without a leading article, and the first discipline the words name,
 * Media where they name none.
 *
 * @param text The person's words.
 * @returns The name, the discipline's identifier, and the kind, or the empty string for none.
 */
function cannedNaming(text: string): { name: string; discipline: string; format: string } {
  const words = text.replace(/[^\p{L}\p{N}\s'-]/gu, ' ').split(/\s+/).filter((word) => word !== '');
  const first = /^(a|an|the)$/i.test(words[0] ?? '') ? words.slice(1) : words;
  const name = first
    .slice(0, 4)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(' ');
  const said = new Set(words.map((word) => word.toLowerCase()));
  const named = catalog.disciplines.find((discipline) => said.has(discipline.name.toLowerCase()));
  return { name, discipline: (named ?? catalog.disciplines[0])?.id ?? '', format: '' };
}

/**
 * The ends a Stop writes for a turn's calls still in flight, as the control plane closes them
 * (`Turn.close` in `moody/control/turn.py`): each failed with the stop's own summary, the agent's
 * and its subagents' alike.
 *
 * @param entries The project's log as written so far.
 * @param turn The turn the person stopped.
 * @param at When the Stop landed, in milliseconds since the epoch.
 * @returns A `tool_end` for each of the turn's calls that has none.
 */
function stoppedCalls(entries: readonly Scheduled[], turn: TurnId | null, at: number): Scheduled[] {
  const open = new Map<string, string | undefined>();
  for (const { event } of entries) {
    if (event.turn_id !== turn) {
      continue;
    }
    if (event.kind === 'tool_start') {
      open.set(event.data.call_id, event.agent_id);
    } else if (event.kind === 'tool_end') {
      open.delete(event.data.call_id);
    }
  }
  return [...open].map(([callId, agentId]) => ({
    at,
    event: {
      turn_id: turn,
      kind: 'tool_end',
      data: { call_id: callId, ok: false, summary: STOPPED_SUMMARY },
      ...(agentId === undefined ? {} : { agent_id: agentId }),
    },
  }));
}

/** Epic's license as the demo's control plane reports it: the version and the page the control plane names. */
const DEMO_UNREAL_LICENSE = { version: '2026-12-10', url: 'https://www.unrealengine.com/eula/unreal' } as const;

/**
 * Builds a control plane that answers from memory.
 *
 * @param scene The state to open in, as the page's `demo` parameter gave it.
 * @param discordReturn What the page's address says Discord's page or a hosted sign-in page came
 *   back with: a social Discord's names is connected as the demo opens, as Discord's callback would
 *   have connected it, and the network a hosted page's names has an account to find on the next sync.
 * @param discordProject The project the page's address names, which that social is connected in.
 * @returns The control plane.
 */
export function createDemoControlPlane(
  scene: string | null,
  discordReturn: SocialReturn = null,
  discordProject: string | null = null,
): ControlPlane {
  const opened = Date.now();
  const legacy = scene === 'legacy';
  const offline = scene === 'offline';
  const epicLinked = scene !== 'no-epic';
  const atLimit = scene === 'limit';
  const movie = scene === 'movie' || atLimit;
  // When the film's machine came up: long enough ago, in the `time-limit` scene, to be near its limit.
  const filmRunning = scene === 'time-limit' ? opened - MACHINE_LIMIT + 9 * MINUTE + 30 * SECOND : opened - 11 * MINUTE;
  const fresh = scene === 'empty' || scene === 'guest' || scene === 'guest-refused';
  const unrealStart = scene === 'unreal-templates';
  const styleStart = scene === 'style-picker' || scene === 'versions';
  const ownVoice = scene === 'own-voice';
  const shelf = scene === 'catalog';
  const filed = scene === LIBRARY_SCENE;
  // The shape of the movie a timeline scene opens on, or `null` in any other scene.
  const timelineShape = scene === null ? null : (TIMELINE_SCENES[scene] ?? null);
  let projects = fresh
    ? []
    : [
        ...(timelineShape === null ? [] : [timelineProject(opened)]),
        ...(movie ? [movieProject(opened)] : []),
        ...(unrealStart ? [unrealStartProject(opened)] : []),
        ...(styleStart ? [styleStartProject(opened)] : []),
        ...(ownVoice ? [ownVoiceProject(opened)] : []),
        ...(shelf ? [shelfProject(opened)] : []),
        ...(filed ? [libraryProject(opened)] : []),
        ...(scene === WORK_SCENE ? workProjects(opened) : []),
        ...demoProjects(opened),
      ];
  const exported = exportedAssets(scene, opened - 2 * MINUTE);
  const viewing = scene === VIEWER_SCENE ? viewerAssets(opened - 3 * MINUTE) : [];
  const withTakeStatuses = (library: Asset[]): Asset[] => (isTakeScene(scene) ? takeLibrary(library) : library);
  const libraries = new Map<string, Asset[]>([
    [
      'demo-film',
      withTakeStatuses([
        ...filmLibrary(opened),
        ...exported.aside,
        ...exported.asked,
        ...viewing,
        ...awayAssets(scene, opened - 2 * MINUTE),
      ]),
    ],
    ...(filed ? [[LIBRARY_PROJECT, libraryAssets(opened)] as const] : []),
    ...(scene === WORK_SCENE ? workLibraries(opened) : []),
  ]);
  const filmSimulation: Simulation = {
    id: 'demo-engine-1',
    project: 'demo-film',
    app: 'filmcraft',
    tier: 't4',
    phases: [
      { at: filmRunning - 40 * SECOND, status: 'queued' },
      { at: filmRunning - 30 * SECOND, status: 'starting' },
      { at: filmRunning, status: 'running' },
    ],
  };
  const gameStart = opened - 25 * MINUTE;
  const gameCloned = opened - 6 * MINUTE;
  // The game builds on Builder, but in `unreal-editor`, where the person opened the Unreal Editor.
  const gameTier = scene === 'unreal-editor' ? EDITOR_TIER : GAME_TIER;
  const gameSimulation: Simulation = {
    id: GAME_ENGINE,
    project: 'demo-game',
    app: 'unreal',
    tier: gameTier,
    phases: [
      { at: gameStart + 5 * SECOND, status: 'starting' },
      { at: gameStart + 70 * SECOND, status: 'running' },
    ],
    streams: demoStreams('unreal', gameTier),
    picture: demoPicture('unreal', gameTier),
  };
  const scoreStart = opened - 10 * MINUTE;
  const scoreSimulation: Simulation = {
    id: 'demo-engine-3',
    project: 'demo-score',
    app: 'soundcraft',
    tier: 'cpu',
    phases: [
      { at: scoreStart + 10 * SECOND, status: 'starting' },
      { at: scoreStart + 24 * SECOND, status: 'running' },
    ],
  };
  let simulations: Simulation[] = [filmSimulation, gameSimulation, scoreSimulation];
  /** When each engine was last used, by its identifier: as the page opens unless the scene says otherwise. */
  const lastUse = new Map<string, number>(
    scene === 'still-there' ? [[filmSimulation.id, opened - MACHINE_IDLE + MINUTE + 45 * SECOND]] : [],
  );
  /**
   * A running engine's clock, read as the control plane reads its machine's.
   *
   * @param projectId The engine's project.
   * @param engineId The engine.
   * @returns When it stops unused and when it restarts at its limit.
   * @throws ApiError 409 for an engine of the project that is not running, 404 for none.
   */
  const machineClock = (projectId: string, engineId: string): EngineClock => {
    const simulation = simulations.find((candidate) => candidate.id === engineId && candidate.project === projectId);
    if (simulation === undefined) {
      throw new ApiError(404, 'No such engine in this project.');
    }
    const engine = snapshot(simulation, Date.now());
    if (engine.status !== 'running') {
      throw new ApiError(409, `That engine is ${engine.status}, not running.`);
    }
    return {
      idle_stop_at: new Date((lastUse.get(engineId) ?? opened) + MACHINE_IDLE).toISOString(),
      limit_at: engine.limit_at ?? null,
    };
  };
  const logs = new Map<string, Scheduled[]>([
    ['demo-film', filmEvents(opened, libraries.get('demo-film') ?? [], snapshot(filmSimulation, opened - 11 * MINUTE))],
    ['demo-game', gameEvents(gameStart, gameCloned, snapshot(gameSimulation, gameStart + 70 * SECOND))],
    ['demo-score', scoreEvents(scoreStart, snapshot(scoreSimulation, scoreStart + 24 * SECOND))],
    ...(scene === WORK_SCENE ? workLogs(opened) : []),
  ]);
  if (scene !== null && GAME_OPENED_SCENES.has(scene)) {
    logs.get('demo-game')?.push(...gameOpened(opened - 4 * MINUTE, epicLinked));
  }
  /** The hand-over the demo game is in, or ended with, as a scene opens on it. */
  const openingHandover: UnrealHandover | null =
    scene === 'unreal-editor'
      ? {
          state: 'done',
          to: 'stream',
          from_engine_id: 'demo-engine-builder',
          engine_id: GAME_ENGINE,
          tier: EDITOR_TIER,
          started: new Date(opened - 2 * MINUTE).toISOString(),
          ended: new Date(opened - MINUTE).toISOString(),
          error: null,
        }
      : scene === 'unreal-handover-failed'
        ? {
            state: 'failed',
            to: 'stream',
            from_engine_id: GAME_ENGINE,
            engine_id: null,
            tier: EDITOR_TIER,
            started: new Date(opened - 2 * MINUTE).toISOString(),
            ended: new Date(opened - MINUTE).toISOString(),
            error: 'Unreal Engine did not stop in time. Your work is saved; try again in a minute.',
          }
        : null;
  if (openingHandover !== null) {
    projects = projects.map((project) =>
      project.id === 'demo-game' ? { ...project, unreal_handover: openingHandover } : project,
    );
    logs.get('demo-game')?.push({ at: opened - MINUTE, event: { turn_id: null, kind: 'unreal_handover', data: openingHandover } });
  }
  if (scene === 'unreal-editor') {
    logs.get('demo-game')?.push({
      at: opened - MINUTE + SECOND,
      event: { turn_id: null, kind: 'screen', data: { engine_id: GAME_ENGINE, stream: UNREAL_STREAM } },
    });
  }
  if (scene === 'working') {
    logs.get('demo-film')?.push(...filmWorking(opened, snapshot(filmSimulation, opened - 11 * MINUTE)));
  }
  if (scene === 'streaming') {
    logs.get('demo-film')?.push(...streamedTurn('turn-streamed', opened + 2 * SECOND, 'How would you play the cold open?'));
  }
  if (scene === 'x-post') {
    logs.get('demo-film')?.push(...streamedTurn('turn-posted', opened + 2 * SECOND, 'Post the teaser to X.', X_POST_ANSWER));
  }
  if (scene === SHAPES_SCENE) {
    logs.get('demo-film')?.push(...shapesTurn(filmSimulation.id, opened - 3 * MINUTE));
  }
  if (scene === VIEWER_SCENE) {
    logs.get('demo-film')?.push(...viewerTurn(opened - 3 * MINUTE));
  }
  logs.get('demo-film')?.push(...awayTurn(scene, libraries.get('demo-film') ?? [], opened - 3 * MINUTE));
  if (scene === 'broke') {
    logs.get('demo-film')?.push(...creditsRanOut(opened - 3 * MINUTE));
  }
  if (scene === 'no-plan') {
    logs.get('demo-film')?.push(...planNeeded(opened - 3 * MINUTE));
  }
  if (scene === 'decide') {
    logs.get('demo-film')?.push(...filmDeciding(opened));
  }
  if (exported.asked.length > 0) {
    logs.get('demo-film')?.push(...exportTurn(exported, opened - 3 * MINUTE));
  }
  if (isTakeScene(scene)) {
    logs.get('demo-film')?.push(...takeOpening(libraries.get('demo-film') ?? [], opened - 2 * MINUTE, scene));
  }
  if (scene === 'sessions') {
    logs.set('demo-film', [...earlierTurns(opened - 3 * DAY), ...log('demo-film')]);
    projects = projects.map((project) =>
      project.id === 'demo-game' || project.id === 'demo-score'
        ? { ...project, attention: project.id === 'demo-game' ? 'input' : 'done' }
        : project,
    );
  }
  /** The demo's GitHub account, connected. */
  const demoGitHub: GitHubStatus = { configured: true, connected: true, login: LOGIN, avatar_url: AVATAR };
  let github: GitHubStatus = offline
    ? { configured: false, connected: false, login: null, avatar_url: null }
    : demoGitHub;
  /** The demo's Epic connection, the same account, linked to Epic unless the scene says otherwise. */
  const demoEpic: EpicStatus = { configured: true, connected: true, login: LOGIN, linked: epicLinked, detail: null };
  let epic: EpicStatus = offline
    ? { configured: false, connected: false, login: null, linked: null, detail: null }
    : demoEpic;
  /** The ways the demo's server connects Discord: none offline or before the studio, and no Discord application in `webhook-only`. */
  const discordWays: SocialWay[] =
    offline || legacy ? [] : scene === 'webhook-only' ? ['webhook'] : ['webhook', 'oauth'];
  /** The webhook each connected social posts through, by the social's identifier, which the page never sees. */
  const webhooks = new Map<string, string>();
  /** Each project's socials, oldest first, by the project's identifier. */
  const socials = new Map<string, Social[]>();
  /** The hosted network the person signed in to as the page left, and the project it was for, until a sync of that project finds it. */
  let signedIn: { project: string; network: HostedNetwork } | null =
    discordReturn?.outcome === 'returned' && discordProject !== null && scene !== 'sign-in-unfinished'
      ? { project: discordProject, network: discordReturn.network }
      : null;
  /** Whether the demo's server connects the ad platforms: only in the scenes about them. */
  const adsOn = !offline && !legacy && (scene?.startsWith('ads') ?? false);
  /** Each project's ad accounts, oldest first, by the project's identifier. */
  const adAccounts = new Map<string, AdAccount[]>();
  /** The ad platform the person signed in to, and the project it was for, until a sync of that platform there finds it. */
  let adSignedIn: { project: string; platform: AdPlatform } | null =
    discordReturn?.outcome === 'ads' && discordProject !== null && adsOn && scene !== 'ads-unfinished'
      ? { project: discordProject, platform: discordReturn.platform }
      : null;
  /** Whether the ads service fails the next sync of a platform. */
  let adsRefuse = scene === 'ads-refused';
  if (scene === 'ads') {
    adAccounts.set('demo-film', [
      clubAdAccount('meta', 'demo-ad-meta-0', new Date(opened - 12 * DAY).toISOString()),
      { ...clubAdAccount('google', 'demo-ad-google-0', new Date(opened - 5 * DAY).toISOString()), needs_reconnect: true },
    ]);
  }
  const adsDesk = demoAds(scene, opened);
  const growthDesk = demoGrowth(scene, opened);
  if (isGrowthScene(scene)) {
    socials.set(GROWTH_PROJECT, [
      hostedAccount('tiktok', 'demo-social-tiktok-0', new Date(opened - 30 * DAY).toISOString()),
      hostedAccount('instagram', 'demo-social-instagram-0', new Date(opened - 30 * DAY).toISOString()),
    ]);
    if (scene !== 'growth-new' && scene !== 'growth-empty') {
      libraries.set(GROWTH_PROJECT, [...(libraries.get(GROWTH_PROJECT) ?? []), ...growthAssets(opened)]);
    }
  }
  if (adsDesk.connected) {
    adAccounts.set('demo-film', [
      clubAdAccount('meta', 'demo-ad-meta-0', new Date(opened - 12 * DAY).toISOString()),
      clubAdAccount('google', 'demo-ad-google-0', new Date(opened - 5 * DAY).toISOString()),
    ]);
  }
  /**
   * A project's growth, its connected networks being those its hosted socials are on.
   *
   * @param projectId The project.
   * @returns The overview.
   */
  function growthOf(projectId: string): GrowthOverview {
    const connected = (socials.get(projectId) ?? []).flatMap((social) =>
      HOSTED_NETWORKS.some((network) => network === social.network) ? [social.network] : [],
    );
    return growthDesk.overview(projectId, [...new Set(connected)]);
  }
  if (scene === 'reconnect') {
    socials.set('demo-film', [
      {
        ...hostedAccount('instagram', 'demo-social-instagram-0', new Date(opened - 9 * DAY).toISOString()),
        needs_reconnect: true,
      },
    ]);
  }
  if (scene === 'socials-elsewhere') {
    elsewhereSocials(opened, webhooks, socials);
  }
  if (discordReturn?.outcome === 'connected' && discordProject !== null) {
    webhooks.set(discordReturn.id, `${discordReturn.id}-webhook`);
    socials.set(discordProject, [
      {
        id: discordReturn.id,
        network: 'discord',
        name: DISCORD_SERVER,
        via: 'oauth',
        server: DISCORD_SERVER,
        url: demoChannel(1),
        connected_at: new Date(opened).toISOString(),
        last_posted_at: null,
      },
    ]);
  }
  let keys: ApiKey[] = [
    {
      id: 'demo-key-1',
      name: 'Claude on my laptop',
      prefix: 'moody_3f9aQ2',
      created_at: new Date(opened - 6 * DAY).toISOString(),
      last_used_at: new Date(opened - 2 * HOUR).toISOString(),
    },
  ];
  let counter = 100;
  let reads = 0;
  let polls = 0;
  /** What the account set of a turn's limits itself. */
  let own: Limits['own'] = { turn_budget_usd: atLimit ? LOW_BUDGET_USD : null, turn_limit: null };
  /**
   * The account's limits for a turn: what it set, and the deployment's default where it set nothing.
   *
   * @returns The limits, as the control plane reports them.
   */
  const limits = (): Limits => ({
    turn_budget_usd: own.turn_budget_usd ?? DEFAULT_LIMITS.turn_budget_usd,
    turn_limit: own.turn_limit ?? DEFAULT_LIMITS.turn_limit,
    own,
    default: DEFAULT_LIMITS,
    max: MAX_LIMITS,
  });
  /** The name the account gave itself, empty until it gives one. */
  let name = scene === USAGE_SCENE ? USAGE_NAME : '';
  // How much of the week's allowance the account has used, which the `usage` scene sets.
  const percentUsed = weekPercent(scene);
  /** The catalog's settings the account changed, by id. */
  let chosen: Record<string, SettingValue> = {};
  /**
   * The account, with its name, limits, and settings unless the control plane is one from before
   * the studio.
   *
   * @returns The account.
   */
  const money = demoBilling(scene);
  // How many times the offers were read, which the `offer-changed` scene answers its first read by.
  let offerReads = 0;
  const secrets = demoSecrets(scene);
  const memory = demoMemory(scene, opened);
  // Whether the account agreed to Epic's license, which only the `unreal-license` scene has yet to.
  let unrealAgreed = scene !== 'unreal-license';
  /**
   * Epic's license as the account stands with it.
   *
   * @returns The license.
   */
  const unrealLicense = (): UnrealLicense => ({
    version: DEMO_UNREAL_LICENSE.version,
    url: DEMO_UNREAL_LICENSE.url,
    accepted: unrealAgreed,
  });
  /**
   * Refuses a publish or a share of an Unreal game while the account has not agreed to Epic's license.
   *
   * @throws ApiError 409 before the agreement.
   */
  const refuseWithoutLicense = (): void => {
    if (!unrealAgreed) {
      throw new ApiError(409, UNREAL_LICENSE_NEEDED);
    }
  };
  const me = (): Me => ({
    id: 'demo-user',
    email: DEMO_EMAIL,
    credits: money.credits(),
    max_sessions: null,
    ...(legacy
      ? {}
      : {
          plan: money.plan(),
          perks: money.perks(),
          ads_open: adsOn,
          own_key: money.ownKey(),
          chatgpt: { offered: false, connected: false, email: null },
          name,
          limits: limits(),
          settings: Object.fromEntries(
            catalog.settings.map((setting) => [setting.id, chosen[setting.id] ?? setting.default]),
          ),
          unreal_license: unrealLicense(),
          usage: demoUsage(money.plan(), money.credits(), percentUsed, opened),
          ideas: memory.ideas(),
        }),
  });
  /** What the agent can run on here. */
  const agentOffer = demoAgentModels();

  /**
   * The loop and the model a turn starting now runs on, as the control plane chooses them: the
   * account's loop where the deployment offers it, else the default loop; the account's model
   * where it is offered and that loop runs it, else the default model.
   *
   * @returns The loop's value and the model's identifier, as a `usage` event names them.
   */
  function runsOn(): { loop: string; model: string } {
    const savedLoop = chosen[AGENT_LOOP_SETTING];
    const loop =
      typeof savedLoop === 'string' && agentOffer.loops.some((offered) => offered.value === savedLoop)
        ? savedLoop
        : agentOffer.default_loop;
    const savedModel = chosen[AGENT_MODEL_SETTING];
    const model = agentOffer.models.find((offered) => offered.id === savedModel && offered.loops.includes(loop));
    return { loop, model: model?.id ?? agentOffer.default_model };
  }

  /**
   * What a turn's cost line says it was charged: credits, or nothing on the person's own key.
   *
   * @param costUsd What the model's work cost, in US dollars.
   * @returns The fields a `usage` event carries for it.
   */
  function charged(costUsd: number): { credits: number } | { own_key: true } {
    return money.ownKey() === null ? { credits: demoTurnCredits(costUsd) } : { own_key: true };
  }

  if (!scene || scene.startsWith('schedule')) {
    socials.set('demo-film', [hostedAccount('tiktok', 'demo-social-tiktok-0', new Date(opened - 9 * DAY).toISOString())]);
  }
  const scheduleDesk = demoSchedule(scene, opened, {
    projectName: (projectId) => find(projectId).name,
    socials: (projectId) => socials.get(projectId) ?? [],
    assets: (projectId) => libraries.get(projectId) ?? [],
    seed: (projectId, events) => {
      // Before the latest request, so that what the agent asked at the end of it still waits.
      const entries = log(projectId);
      const latest = entries.findLastIndex((entry) => entry.event.kind === 'user_message');
      const from = (entries[latest]?.at ?? opened) - events.length * SECOND;
      entries.splice(
        latest === -1 ? entries.length : latest,
        0,
        ...events.map((entry, index) => ({ ...entry, at: from + index * SECOND })),
      );
    },
    write: (projectId, events) => {
      // Events of the past are only kept, those to come arrive at their times as a turn's do. An event
      // is numbered by where it stands in the log, so new ones go at its end, in the order of their times.
      const now = Date.now();
      log(projectId).push(...[...events].sort((a, b) => a.at - b.at));
      for (const entry of events) {
        if (entry.at > now) {
          window.setTimeout(() => {
            apply(projectId, entry);
          }, entry.at - now);
        }
      }
    },
  });

  const health: Health = {
    ok: true,
    schedule: !offline && !legacy,
    agent: !offline,
    github: !offline,
    epic: !offline,
    generation: !offline,
    billing: !offline,
    rates: demoRates(),
    tiers: catalog.tiers.slice(0, Math.max(1, catalog.tiers.length - 1)).map((tier) => tier.id),
    media_limit_bytes: DEMO_MEDIA_LIMIT_BYTES,
    guest: null,
    moody: offline ? [] : [...DEMO_MOODY],
    socials:
      discordWays.length === 0
        ? {}
        : { discord: discordWays, ...Object.fromEntries(HOSTED_NETWORKS.map((network) => [network, ['upload-post'] as const])) },
    ads: adsOn ? { meta: ['pipeboard'], google: ['pipeboard'] } : {},
  };

  /**
   * Refuses what spends credits once there are none, in the control plane's words, which name the
   * way on for the account.
   *
   * @throws ApiError With status 402 at a balance of nothing.
   */
  function refuseWhenSpent(): void {
    if (money.credits() <= 0) {
      throw new ApiError(
        402,
        `You are out of credits. ${money.plan() === null ? 'Choose a plan' : 'Top up'} to keep going.`,
      );
    }
  }

  /** Refuses a studio route the way a control plane from before the studio does. */
  const missing = (): Promise<never> => Promise.reject(new ApiError(404, 'Not Found'));

  /**
   * Lists one of the projects' socials.
   *
   * @param projectId The project's identifier.
   * @returns Its socials, oldest first.
   * @throws ApiError With status 404 for an unknown project.
   */
  function socialsOf(projectId: string): Social[] {
    find(projectId);
    return socials.get(projectId) ?? [];
  }

  /**
   * Finds one of a project's socials.
   *
   * @param projectId The project's identifier.
   * @param id The social's identifier.
   * @returns The social.
   * @throws ApiError With status 404 for an unknown project, or a social it does not have, as one of
   *   another project is.
   */
  function findSocial(projectId: string, id: string): Social {
    const social = socialsOf(projectId).find((candidate) => candidate.id === id);
    if (social === undefined) {
      throw new ApiError(404, 'No such social.');
    }
    return social;
  }

  /**
   * Keeps a social as it now is, in its place among its project's.
   *
   * @param projectId The project's identifier.
   * @param social The social.
   * @returns The same social.
   */
  function keepSocial(projectId: string, social: Social): Social {
    socials.set(
      projectId,
      socialsOf(projectId).map((candidate) => (candidate.id === social.id ? social : candidate)),
    );
    return social;
  }

  /**
   * What tells one channel or account apart from another, whichever project it is a social of: a
   * channel's webhook, or an account's network and handle.
   *
   * @param social The social.
   * @returns Its key.
   */
  function sameAs(social: Social): string {
    return social.network === 'discord'
      ? `discord:${webhooks.get(social.id) ?? social.id}`
      : `${social.network}:${social.handle ?? social.name}`;
  }

  /**
   * The socials of the other projects that a project has none like, each once, newest first, as
   * the control plane offers them: none that needs a reconnect, and an account of a hosted network
   * only where the project has none of that network.
   *
   * @param projectId The project's identifier.
   * @returns The offers.
   * @throws ApiError With status 404 for an unknown project.
   */
  function offersFor(projectId: string): SocialOffer[] {
    const here = socialsOf(projectId);
    const held = new Set(here.map(sameAs));
    const others = [...socials.entries()]
      .filter(([id]) => id !== projectId)
      .flatMap(([, list]) => list)
      .sort((one, two) => two.connected_at.localeCompare(one.connected_at));
    const offers: SocialOffer[] = [];
    for (const social of others) {
      const hosted = social.via === 'upload-post';
      if (
        held.has(sameAs(social)) ||
        social.needs_reconnect === true ||
        (hosted && here.some((one) => one.network === social.network))
      ) {
        continue;
      }
      held.add(sameAs(social));
      offers.push({
        id: social.id,
        network: social.network,
        name: social.name,
        via: social.via,
        server: social.server ?? null,
        handle: (social.handle ?? '').replace(/^@/, '') || null,
        way: hosted ? 'sign-in' : 'copy',
      });
    }
    return offers;
  }

  /**
   * Adds to a project channels of the other projects, all or none, as the control plane does.
   *
   * @param projectId The project's identifier.
   * @param ids The identifiers of the socials added, in the projects they were connected in.
   * @returns The project's socials, and the identifiers among them of those asked for.
   * @throws ApiError With status 404 for an identifier of no social, 409 for an account of a hosted
   *   network or past {@link MAX_SOCIALS}.
   */
  function addFromElsewhere(projectId: string, ids: readonly string[]): SocialsAdded {
    const every = [...socials.values()].flat();
    const sources = ids.map((id) => every.find((social) => social.id === id));
    const here = socialsOf(projectId);
    const held = new Set(here.map(sameAs));
    const copies: Social[] = [];
    for (const source of sources) {
      if (source === undefined) {
        throw new ApiError(404, 'No such social.');
      }
      if (held.has(sameAs(source))) {
        continue;
      }
      if (source.via === 'upload-post') {
        const title = findSocialNetwork(source.network)?.name ?? source.network;
        throw new ApiError(409, `${source.name} on ${title} signs in for each project. Connect it here with ${title}.`);
      }
      copies.push(source);
    }
    if (here.length + copies.length > MAX_SOCIALS) {
      throw new ApiError(409, `A project connects up to ${String(MAX_SOCIALS)} socials. Disconnect one first.`);
    }
    const now = new Date().toISOString();
    const made = copies.map((source): Social => {
      counter += 1;
      const id = `demo-social-${String(counter)}`;
      webhooks.set(id, webhooks.get(source.id) ?? source.id);
      return { ...source, id, connected_at: now, last_posted_at: null };
    });
    const list = [...here, ...made];
    socials.set(projectId, list);
    const keys = new Map(list.map((social) => [sameAs(social), social.id]));
    const added = sources.flatMap((source) => {
      const id = source === undefined ? undefined : keys.get(sameAs(source));
      return id === undefined ? [] : [id];
    });
    return { socials: list, added };
  }

  /**
   * Refuses a project that has {@link MAX_SOCIALS} socials already.
   *
   * @param projectId The project's identifier.
   * @throws ApiError With status 409 where it has.
   */
  function roomForSocial(projectId: string): void {
    if (socialsOf(projectId).length >= MAX_SOCIALS) {
      throw new ApiError(409, `A project connects up to ${String(MAX_SOCIALS)} socials. Disconnect one first.`);
    }
  }

  /**
   * Finds a project.
   *
   * @param id The project's identifier.
   * @returns The project.
   * @throws ApiError With status 404 for an unknown project.
   */
  function find(id: string): Project {
    const project = projects.find((candidate) => candidate.id === id);
    if (project === undefined) {
      throw new ApiError(404, 'No such project.');
    }
    return project;
  }

  /**
   * Changes a project and returns it.
   *
   * @param id The project's identifier.
   * @param changes The fields to change.
   * @returns The changed project.
   */
  function change(id: string, changes: Partial<Project>): Project {
    const next = { ...find(id), ...changes };
    projects = projects.map((project) => (project.id === id ? next : project));
    return next;
  }

  /**
   * Names an unnamed project from the person's words a moment later, beside the turn they start,
   * and gives it a discipline and kind where it has none, as the control plane's naming does.
   *
   * @param id The project's identifier.
   * @param text The person's words.
   */
  function nameSoon(id: string, text: string): void {
    if (text.trim() === '' || find(id).name !== catalog.untitled) {
      return;
    }
    window.setTimeout(() => {
      const project = projects.find((one) => one.id === id);
      if (project?.name !== catalog.untitled) {
        return;
      }
      const named = cannedNaming(text);
      const kindless = project.discipline === '';
      const discipline = findDiscipline(kindless ? named.discipline : project.discipline);
      change(id, {
        ...(named.name === '' ? {} : { name: named.name }),
        ...(kindless && discipline !== undefined
          ? {
              discipline: discipline.id,
              format: named.format,
              library_sections: defaultSections(discipline, named.format),
            }
          : {}),
      });
    }, NAMING_MS);
  }

  /**
   * Makes a project one of its discipline's kinds, as the message that locks the card asking its
   * kind does before the turn begins. A library still on the sections it started with takes the
   * kind's.
   *
   * @param id The project's identifier.
   * @param kind The kind chosen.
   * @returns The changed project.
   * @throws ApiError With status 400 for a kind the project's discipline does not offer.
   */
  function takeKind(id: string, kind: string): Project {
    const project = find(id);
    const discipline = findDiscipline(project.discipline);
    if (discipline?.formats.includes(kind) !== true) {
      throw new ApiError(400, `${discipline?.name ?? project.discipline} has no format '${kind}'.`);
    }
    const started = defaultSections(discipline, project.format);
    const untouched =
      project.library_sections.length === started.length &&
      project.library_sections.every((section, index) => section === started[index]);
    return change(id, {
      format: kind,
      ...(untouched ? { library_sections: defaultSections(discipline, kind) } : {}),
    });
  }

  /**
   * The log of a project, with every event's place in it.
   *
   * @param id The project's identifier.
   * @returns The events, numbered from one.
   */
  function log(id: string): Scheduled[] {
    const entries = logs.get(id);
    if (entries !== undefined) {
      return entries;
    }
    const fresh: Scheduled[] = [];
    logs.set(id, fresh);
    return fresh;
  }

  /**
   * Applies what an event written now describes, as the real agent's tools would: the plan and the
   * library's sections are the project's, and an asset is in its library.
   *
   * @param project The project.
   * @param scheduled The event.
   */
  function apply(project: string, scheduled: Scheduled): void {
    const { event } = scheduled;
    if (!log(project).includes(scheduled)) {
      // The turn was stopped before this event's time came.
      return;
    }
    if (event.kind === 'plan') {
      change(project, { plan: event.data.items });
    } else if (event.kind === 'library') {
      if ('asset' in event.data) {
        store(project, event.data.asset);
      } else {
        change(project, { library_sections: event.data.sections });
      }
    }
  }

  /** The turns waiting for the person's answer to an approval, by project. */
  const pauses = new Map<string, Pause>();

  /**
   * Writes an event into a project's log where its time puts it, among events still to come.
   *
   * @param projectId The project.
   * @param scheduled The event and its time, now or later.
   * @returns Its place in the log, which is its identifier.
   */
  function insert(projectId: string, scheduled: Scheduled): number {
    const entries = log(projectId);
    const later = entries.findIndex((other) => other.at > scheduled.at);
    const index = later < 0 ? entries.length : later;
    entries.splice(index, 0, scheduled);
    return index + 1;
  }

  /**
   * Queues a message under the running turn and has the agent read it where the real one would:
   * after the call in flight, or before the turn would end, or, sent to be read at once, now, the
   * rest of what the turn was going to do left undone for an answer to it. A turn waiting on an
   * approval reads it now and goes on waiting.
   *
   * @param projectId The project.
   * @param text The message.
   * @param priority How soon it is read.
   * @param now When it was sent.
   * @param attachments The library entries it attaches, by identifier.
   * @returns The turn it waits in.
   */
  function queue(
    projectId: string,
    text: string,
    priority: MessagePriority,
    now: number,
    attachments: readonly string[],
  ): SentMessage {
    const pause = pauses.get(projectId);
    const turn = log(projectId).find((scheduled) => scheduled.at > now)?.event.turn_id ?? pause?.turn ?? null;
    const ahead = (scheduled: Scheduled): boolean => scheduled.at > now && scheduled.event.turn_id === turn;
    if (priority === 'now') {
      logs.set(
        projectId,
        log(projectId).filter((scheduled) => !ahead(scheduled)),
      );
      if (pause !== undefined) {
        pauses.delete(projectId);
        insert(projectId, {
          at: now,
          event: {
            turn_id: pause.turn,
            kind: 'approval_result',
            data: { approval_id: pause.approval.approval_id, decision: 'expired' },
          },
        });
      }
    }
    const id = insert(projectId, {
      at: now,
      event: {
        turn_id: turn,
        kind: 'user_message',
        data: { text, queued: true, priority, ...(attachments.length === 0 ? {} : { attachments: [...attachments] }) },
      },
    });
    const files =
      attachments.length === 0 ? '' : attachments.length === 1 ? ' and the file' : ` and the ${String(attachments.length)} files`;
    const results = log(projectId).find((scheduled) => ahead(scheduled) && scheduled.event.kind === 'tool_end');
    const end = log(projectId).find((scheduled) => ahead(scheduled) && scheduled.event.kind === 'usage');
    const readAt =
      priority === 'now' || (results === undefined && end === undefined)
        ? now + 900
        : results !== undefined
          ? results.at + 300
          : Math.max(now + 900, (end?.at ?? now) - 900);
    insert(projectId, { at: readAt, event: { turn_id: turn, kind: 'message_read', data: { event_id: id } } });
    insert(projectId, {
      at: readAt + 600,
      event: {
        turn_id: turn,
        kind: 'text',
        data: {
          text:
            priority === 'now'
              ? `Stopping there, as you asked. This is the demo, so I change nothing here, but in a real project I would take it from your message${files}.`
              : `Got your note${files}. I will fold it in as I go.`,
        },
      },
    });
    if (priority === 'now' || (end === undefined && pause === undefined)) {
      insert(projectId, {
        at: readAt + 900,
        event: {
          turn_id: turn,
          kind: 'usage',
          data: {
            input_tokens: 2810,
            output_tokens: 38,
            cost_usd: 0.02,
            seconds: 1.4,
            agents: 0,
            ...runsOn(),
            ...charged(0.02),
          },
        },
      });
      insert(projectId, { at: readAt + 1000, event: { turn_id: turn, kind: 'turn_end', data: {} } });
    }
    return { turn_id: turn ?? '', queued: true };
  }

  /**
   * Sets a turn, or the rest of one, going: its events are written as their times come, its
   * engines start, and where it asks before a tool it waits there, unless the person always
   * allows that tool in this project, which goes on without asking.
   *
   * @param projectId The project.
   * @param script The turn.
   */
  function play(projectId: string, script: Script): void {
    const now = Date.now();
    const events = [...script.events];
    const engines = [...(script.engines ?? [])];
    let pause = script.pause;
    while (pause !== undefined && find(projectId).permissions?.[pause.approval.tool] === ALWAYS) {
      const rest = pause.resume(ALWAYS, pause.at);
      events.push(...rest.events);
      engines.push(...(rest.engines ?? []));
      pause = rest.pause;
    }
    if (pause !== undefined) {
      events.push({ at: pause.at, event: { turn_id: pause.turn, kind: 'approval', data: pause.approval } });
      pauses.set(projectId, pause);
    }
    simulations = [...simulations, ...engines];
    // A turn's cost line names what it ran on and what it was charged, as the control plane's does.
    const engine = runsOn();
    const written = events.map(
      (entry): Scheduled =>
        entry.event.kind === 'usage'
          ? {
              ...entry,
              event: {
                ...entry.event,
                data: { ...entry.event.data, ...engine, ...charged(entry.event.data.cost_usd) },
              },
            }
          : entry,
    );
    // The log numbers its events in the order they are written, so a turn goes in by time.
    written.sort((a, b) => a.at - b.at);
    log(projectId).push(...written);
    for (const entry of written) {
      window.setTimeout(
        () => {
          apply(projectId, entry);
        },
        Math.max(0, entry.at - now),
      );
    }
  }

  /**
   * What a project's agent works with in the demo: Moody's own tools, the web, the person's GitHub, Epic
   * for a discipline that uses Unreal Engine, and the discipline's subagents and skills.
   *
   * @param project The project.
   * @returns Its environment.
   */
  function environmentOf(project: Project): Environment {
    const engines = findDiscipline(project.discipline)?.engines ?? [];
    const connectors: Connector[] = [
      ...(offline
        ? []
        : [
            {
              id: 'moody',
              name: brand,
              kind: 'tools',
              state: 'connected',
              detail: 'Search, socials, and the web, and image, video, and sound models.',
            } satisfies Connector,
          ]),
      { id: 'web', name: 'Web search', kind: 'search', state: 'connected', detail: 'Searches and reads the web for references' },
      {
        id: 'github',
        name: 'GitHub',
        kind: 'repository',
        state: !github.configured ? 'off' : github.connected ? 'connected' : 'available',
        detail: !github.configured
          ? 'Not configured on this server'
          : github.connected
            ? `Connected as ${github.login ?? LOGIN}`
            : 'Connect it to keep the project’s documents in a repository',
      },
    ];
    if (engines.includes('unreal') && unrealOnOwnLicense()) {
      connectors.push({
        id: 'epic',
        name: 'Epic Games',
        kind: 'license',
        state: !epic.configured ? 'off' : epic.linked === true ? 'connected' : 'available',
        detail: epic.linked === true ? 'Your own Unreal Editor comes with an Unreal engine' : 'Link it for your own Unreal Editor',
      });
    }
    const film = FILM_DISCIPLINES.has(project.discipline);
    return {
      connectors,
      agents: film ? MOVIE_AGENTS : MOVIE_AGENTS.filter((agent) => agent.name === 'research'),
      skills: [
        STUDIO_SKILL,
        ...(film ? [MOVIE_SKILL] : []),
        ...engines.flatMap((engine) => {
          const description = ENGINE_SKILLS[engine];
          return description === undefined ? [] : [{ name: engine, description }];
        }),
      ],
    };
  }

  if (timelineShape !== null) {
    play(TIMELINE_PROJECT, timelineOpening(opened, timelineShape));
    if (scene === 'timeline-time') {
      play(TIMELINE_PROJECT, timelineTimedOut(opened));
    }
  }
  if (movie) {
    play(MOVIE_PROJECT, atLimit ? movieSoFar(opened, limits()) : movieOpening(opened));
  }
  if (unrealStart) {
    play(UNREAL_START_PROJECT, unrealStartOpening(opened));
  }
  if (styleStart) {
    play(STYLE_START_PROJECT, scene === 'versions' ? versionsOpening(opened) : styleStartOpening(opened));
  }
  if (ownVoice) {
    play(OWN_VOICE_PROJECT, ownVoiceOpening(opened));
  }
  if (scene === MEMORY_SCENE) {
    play('demo-film', memoryTurns(memory, opened));
  }

  /**
   * A media file's kind, by its type, as the control plane tells an upload's (`media_kind` in
   * `service.py`): a vendor's own format is a file whatever family its type is registered under,
   * so a DXF drawing, which a browser reports as `image/vnd.dxf`, is not shown as a picture.
   *
   * @param file The file.
   * @returns Its kind.
   */
  function kindOf(file: File): Media['kind'] {
    const [family, subtype = ''] = file.type.split('/');
    if (subtype.startsWith('vnd.')) {
      return 'file';
    }
    if (family === 'image' || family === 'video') {
      return family;
    }
    return family === 'audio' ? 'audio' : 'file';
  }

  /**
   * Finds an asset of a project.
   *
   * @param projectId The project.
   * @param assetId The asset.
   * @returns The asset.
   * @throws ApiError With status 404 for an unknown asset.
   */
  function findAsset(projectId: string, assetId: string): Asset {
    const found = libraries.get(projectId)?.find((entry) => entry.id === assetId);
    if (found === undefined) {
      throw new ApiError(404, 'No such asset.');
    }
    return found;
  }

  /**
   * The sound of a library entry, by its tag, as a sent card names the entry.
   *
   * @param projectId The project.
   * @param tag The entry's tag, with or without its `@`.
   * @returns Its last sound, or `null` for no such entry or one with no sound.
   */
  function soundOf(projectId: string, tag: string): Media | null {
    const bare = tag.replace(/^@/, '');
    const entry = (libraries.get(projectId) ?? []).find((candidate) => candidate.tag?.replace(/^@/, '') === bare);
    return entry?.media.findLast((media) => media.kind === 'audio') ?? null;
  }

  /**
   * Puts an asset in a project's library.
   *
   * @param projectId The project.
   * @param entry The asset.
   * @returns The asset.
   */
  function store(projectId: string, entry: Asset): Asset {
    const library = libraries.get(projectId) ?? [];
    libraries.set(
      projectId,
      library.some((other) => other.id === entry.id)
        ? library.map((other) => (other.id === entry.id ? entry : other))
        : [...library, entry],
    );
    return entry;
  }

  /**
   * A project's log as far as it is written now, as one reading returns it.
   *
   * @param projectId The project.
   * @returns Its events, numbered from one.
   */
  function written(projectId: string): StudioEvent[] {
    find(projectId);
    settleHandover(projectId);
    const now = Date.now();
    const events: StudioEvent[] = [];
    reads += 1;
    log(projectId).forEach((scheduled, index) => {
      if (scheduled.at <= now) {
        events.push({ ...readAs(scheduled.event, reads), id: index + 1, created_at: new Date(scheduled.at).toISOString() });
      }
    });
    return events;
  }

  /**
   * A page of a project's log, with whether a turn runs.
   *
   * @param projectId The project.
   * @param events The events of the page.
   * @returns The page.
   */
  function page(projectId: string, events: StudioEvent[]): EventPage {
    const now = Date.now();
    // Only a turn's events still to come make a turn run; a hand-over's are written as they happen.
    const running =
      pauses.has(projectId) || log(projectId).some((scheduled) => scheduled.at > now && scheduled.event.turn_id !== null);
    return { events, running, cursor: events.at(-1)?.id ?? null, first: events[0]?.id ?? null, more: false };
  }

  /** The hand-over each project is in, by project, until it is done. */
  const handovers = new Map<string, DemoHandover>();

  /**
   * Writes what a project's hand-over has come to since it was last read, as the control plane's
   * job writes each step: an `unreal_handover` event per step reached, the engine it leaves as it
   * ends and the one it starts as it starts (`engine` events), and, once done, the new engine's
   * picture on the screen (`screen`). Each is written as the log is read, so the log's order is the
   * order it was read in.
   *
   * @param projectId The project.
   */
  function settleHandover(projectId: string): void {
    const running = handovers.get(projectId);
    if (running === undefined) {
      return;
    }
    const now = Date.now();
    const started = Date.parse(running.value.started);
    const reached = HANDOVER_STATES.filter(
      (state) => state === 'saving' || (state !== 'failed' && now >= started + HANDOVER_STEPS[state]),
    );
    const from = HANDOVER_STATES.indexOf(running.value.state);
    let value = running.value;
    for (const state of reached.filter((one) => HANDOVER_STATES.indexOf(one) > from)) {
      value = {
        ...value,
        state,
        engine_id: state === 'starting' || state === 'opening' || state === 'done' ? running.target.id : null,
        ended: state === 'done' ? new Date(now).toISOString() : null,
      };
      if (state === 'starting') {
        simulations = [...simulations, running.target];
        const left = simulations.find((simulation) => simulation.id === value.from_engine_id);
        if (left !== undefined) {
          log(projectId).push({ at: now, event: { turn_id: null, kind: 'engine', data: { engine: snapshot(left, now) } } });
        }
        log(projectId).push({ at: now, event: { turn_id: null, kind: 'engine', data: { engine: snapshot(running.target, now) } } });
      }
      log(projectId).push({ at: now, event: { turn_id: null, kind: 'unreal_handover', data: value } });
      if (state === 'done') {
        log(projectId).push({
          at: now,
          event: {
            turn_id: null,
            kind: 'screen',
            data: { engine_id: running.target.id, stream: value.to === 'stream' ? UNREAL_STREAM : GAME_STREAM },
          },
        });
      }
    }
    change(projectId, { unreal_handover: value });
    if (value.state === 'done') {
      handovers.delete(projectId);
    } else {
      handovers.set(projectId, { ...running, value });
    }
  }

  /**
   * Starts a hand-over of a project's Unreal engine to another machine, as the control plane's
   * `/unreal/editor` routes do: the engine it leaves ends as the next starts, one at a time.
   *
   * @param projectId The project.
   * @param to What the engine it starts shows.
   * @param tier The tier it starts on.
   * @returns What the route answers.
   * @throws ApiError 409 where the project has no Unreal engine open, the editor is already where it
   *   would go, a hand-over or a publish is under way.
   */
  function handOver(projectId: string, to: 'stream' | 'board', tier: string): UnrealEditorAnswer {
    find(projectId);
    refuseWhenSpent();
    const now = Date.now();
    if (handovers.has(projectId)) {
      throw new ApiError(409, 'Unreal Engine is already switching machines for this project. Wait until it is done.');
    }
    const open = simulations.find(
      (simulation) =>
        simulation.project === projectId &&
        simulation.app === 'unreal' &&
        ['queued', 'starting', 'running'].includes(snapshot(simulation, now).status),
    );
    if (open === undefined) {
      if (to === 'board') {
        throw new ApiError(409, 'Unreal Engine is not open in this project, so there is no editor to close.');
      }
      counter += 1;
      const started: Simulation = {
        id: `demo-engine-${counter}`,
        project: projectId,
        app: 'unreal',
        tier,
        phases: [
          { at: now, status: 'queued' },
          { at: now + 4 * SECOND, status: 'starting' },
          { at: now + 12 * SECOND, status: 'running' },
        ],
        streams: demoStreams('unreal', tier),
        picture: demoPicture('unreal', tier),
      };
      simulations = [...simulations, started];
      return { handover: null, engine: snapshot(started, now) };
    }
    if (demoPicture('unreal', open.tier) === to) {
      throw new ApiError(409, to === 'stream' ? 'The Unreal Editor is open already.' : 'The Unreal Editor is closed already.');
    }
    if (readWeb(projectId).build?.state === 'building') {
      throw new ApiError(409, `A publish is under way; ${to === 'stream' ? 'open' : 'close'} the editor once it is live.`);
    }
    counter += 1;
    const started = now + HANDOVER_STEPS.starting;
    const target: Simulation = {
      id: `demo-engine-${counter}`,
      project: projectId,
      app: 'unreal',
      tier,
      phases: [
        { at: started, status: 'starting' },
        { at: now + HANDOVER_STEPS.opening, status: 'running' },
      ],
      streams: demoStreams('unreal', tier),
      picture: demoPicture('unreal', tier),
    };
    simulations = simulations.map((simulation) =>
      simulation === open
        ? { ...open, phases: [...open.phases, { at: started - SECOND, status: 'ended', reason: 'stopped' }] }
        : simulation,
    );
    const value: UnrealHandover = {
      state: 'saving',
      to,
      from_engine_id: open.id,
      engine_id: null,
      tier,
      started: new Date(now).toISOString(),
      ended: null,
      error: null,
    };
    handovers.set(projectId, { value, target });
    log(projectId).push({ at: now, event: { turn_id: null, kind: 'unreal_handover', data: value } });
    change(projectId, { unreal_handover: value });
    return { handover: value, engine: null };
  }

  /**
   * Each Unreal project's link for the browser, by project. A publish under way goes live when it
   * is due, {@link WEB_PUBLISH_TIME} after it started here, settled as the link is next read.
   */
  const webs = new Map<string, DemoWeb>();
  const openedWeb = demoWeb(scene, opened);
  if (openedWeb !== null) {
    webs.set('demo-game', openedWeb);
  }

  /**
   * Reads a project's link for the browser, as the control plane's route answers it.
   *
   * @param projectId The project.
   * @returns The link, its publish, and the clock.
   */
  function readWeb(projectId: string): WebRead {
    const now = Date.now();
    let web = webs.get(projectId) ?? { share: null, build: null, due: null };
    const { build, due } = web;
    if (build !== null && due !== null && now >= due) {
      web = {
        share: web.share ?? DEMO_WEB_SHARE,
        build: { ...build, state: 'live', id: webBuildId(now), at: new Date(now).toISOString(), error: null },
        due: null,
      };
      webs.set(projectId, web);
    }
    return { share: web.share, build: web.build, now: now / 1000 };
  }

  if (scene === 'unreal-handover') {
    // The person pressed Open Unreal Editor a few seconds before the page opened.
    handOver('demo-game', 'stream', EDITOR_TIER);
    const running = handovers.get('demo-game');
    if (running !== undefined) {
      const early = new Date(opened - 6 * SECOND).toISOString();
      handovers.set('demo-game', { ...running, value: { ...running.value, started: early } });
    }
  }

  /** The files apps in the person's tab stored with their projects, by project, app, and name. */
  const browserFiles = new Map<string, Blob>();
  /** Answers after a moment, as a request over the network would. */
  const soon = <T>(value: () => T, delay = 250): Promise<T> =>
    new Promise((resolve, reject) => {
      window.setTimeout(() => {
        if (!navigator.onLine) {
          // No answer comes while the browser is offline, as with the control plane's own client.
          reject(new ApiError(NETWORK_ERROR, 'Could not reach the control plane. Check your connection and try again.'));
          return;
        }
        try {
          resolve(value());
        } catch (failure) {
          reject(failure instanceof Error ? failure : new Error(String(failure)));
        }
      }, delay);
    });

  return {
    health: () => Promise.resolve(health),
    // The demo's account reads as asked, so the question of how it found the product never comes up.
    reportSource: () => Promise.resolve({ asked: true }),
    me: () => (usageLoading(scene) ? new Promise<Me>(() => undefined) : Promise.resolve(me())),
    acceptUnrealLicense: (version) =>
      legacy
        ? missing()
        : soon(() => {
            if (version !== DEMO_UNREAL_LICENSE.version) {
              throw new ApiError(409, 'Epic’s license has changed since this page was loaded. Reload it and read the current one.');
            }
            unrealAgreed = true;
            return unrealLicense();
          }),
    updateMe: (changes) =>
      legacy
        ? missing()
        : soon(() => {
            const budget = changes.turn_budget_usd;
            const steps = changes.turn_limit;
            for (const value of [budget, steps]) {
              if (typeof value === 'number' && !(value > 0)) {
                throw new ApiError(400, 'A limit is a positive number, or null for the default.');
              }
            }
            if (typeof budget === 'number' && budget > MAX_LIMITS.turn_budget_usd) {
              throw new ApiError(400, `A turn may spend at most ${usd(MAX_LIMITS.turn_budget_usd)} here.`);
            }
            if (typeof steps === 'number' && !Number.isInteger(steps)) {
              throw new ApiError(400, 'A turn’s steps are a whole number.');
            }
            if (typeof steps === 'number' && steps > MAX_LIMITS.turn_limit) {
              throw new ApiError(400, `A turn may take at most ${creditCount(MAX_LIMITS.turn_limit)} steps here.`);
            }
            for (const [id, value] of Object.entries(changes.settings ?? {})) {
              const setting = catalog.settings.find((candidate) => candidate.id === id);
              if (setting === undefined) {
                throw new ApiError(400, `There is no setting ${id}.`);
              }
              if (setting.kind === 'model') {
                if (value !== null && value !== '' && !agentOffer.models.some((model) => model.id === value)) {
                  throw new ApiError(400, `${id} is the id of a model GET /v1/agent/models lists, or null for its default.`);
                }
                continue;
              }
              if (setting.kind === 'media_model') {
                const offered = DEMO_MEDIA_MODELS[mediaKind(setting) ?? 'video'].models;
                if (value !== null && value !== '' && !offered.some((model) => model.id === value)) {
                  throw new ApiError(400, 'That model isn’t available any more. Pick another.');
                }
                continue;
              }
              const options = (setting.options ?? []).map((option) => option.value);
              const offered = setting.kind === 'toggle' ? typeof value === 'boolean' : options.some((option) => option === value);
              if (value !== null && !offered) {
                const wanted = setting.kind === 'toggle' ? 'true or false' : options.join(', ');
                throw new ApiError(400, `${id} is ${wanted}, or null for its default.`);
              }
            }
            own = {
              turn_budget_usd: budget === undefined ? own.turn_budget_usd : budget,
              turn_limit: steps === undefined ? own.turn_limit : steps,
            };
            if (changes.name !== undefined) {
              name = (changes.name ?? '').trim().replace(/\s+/g, ' ').slice(0, NAME_LIMIT);
            }
            chosen = Object.fromEntries(
              Object.entries({ ...chosen, ...changes.settings }).flatMap(([id, value]) =>
                value === null ? [] : [[id, value]],
              ),
            );
            return me();
          }),
    agentModels: () => (legacy ? missing() : soon(() => agentOffer)),
    mediaModels: () => (legacy ? missing() : soon(() => DEMO_MEDIA_MODELS)),
    sessionLink: () => Promise.reject(new ApiError(NOT_CONFIGURED, 'The demo has no stream to open.')),
    stopSession: (id) =>
      soon(() => {
        const simulation = simulations.find((candidate) => candidate.id === id);
        if (simulation === undefined) {
          throw new ApiError(404, 'No such engine.');
        }
        const now = Date.now();
        simulation.phases = [
          ...simulation.phases.filter((phase) => phase.at <= now),
          { at: now, status: 'ended', reason: 'user' },
        ];
        return snapshot(simulation, now);
      }),
    listApiKeys: () => Promise.resolve(keys),
    createApiKey: (name) =>
      soon(() => {
        counter += 1;
        const key: ApiKey = {
          id: `demo-key-${counter}`,
          name,
          prefix: 'moody_demo00',
          created_at: new Date().toISOString(),
          last_used_at: null,
        };
        keys = [key, ...keys];
        return { key, secret: 'moody_demo_sample_key_not_a_real_secret' };
      }),
    revokeApiKey: (id) =>
      soon(() => {
        keys = keys.filter((key) => key.id !== id);
      }),
    offers: () =>
      soon(() => {
        offerReads += 1;
        // The `offer-changed` scene's first read is a page's from before a version change.
        return money.offers({ stale: scene === 'offer-changed' && offerReads === 1 });
      }, 450),
    checkout: (order) => (offline ? Promise.reject(new ApiError(NOT_CONFIGURED, 'Payments are not switched on.')) : soon(() => money.checkout(order), 500)),
    changePlan: (plan, interval) => soon(() => money.change(plan, interval), 500),
    billingPortal: () =>
      soon(() => {
        if (money.plan() === null) {
          throw new ApiError(409, 'There is no plan to manage yet.');
        }
        return money.portal();
      }, 500),
    syncBilling: () =>
      soon(() => {
        money.sync();
        return me();
      }, 600),
    setAnthropicKey: (key) => soon(() => money.setKey(key), 700),
    removeAnthropicKey: () =>
      soon(() => {
        money.removeKey();
      }),
    // The demo's account is not offered a ChatGPT plan, so these routes answer as one without them.
    startChatGPTSignIn: missing,
    finishChatGPTSignIn: missing,
    disconnectChatGPT: missing,
    listSecrets: () => (legacy ? missing() : soon(() => secrets.list())),
    setSecret: (name, value) => soon(() => secrets.set(name, value), 400),
    removeSecret: (name) =>
      soon(() => {
        secrets.remove(name);
      }),
    memory: () => (legacy ? missing() : soon(() => memory.read(), 400)),
    setMemorySettings: (changes) => soon(() => memory.settings(changes), 350),
    addMemory: (kind, text, source) => soon(() => memory.add(kind, text, source), 350),
    changeMemory: (id, changes) => soon(() => memory.change(id, changes), 350),
    forgetMemory: (id) =>
      soon(() => {
        memory.forget(id);
      }),
    commentMemory: (id, comment) => soon(() => memory.comment(id, comment), 700),
    forgetAllMemories: () =>
      soon(() => {
        memory.forgetAll();
      }, 400),
    readSkill: (name) => soon(() => memory.skill(name)),
    saveSkill: (name, fields) => soon(() => memory.saveSkill(name, fields), 400),
    deleteSkill: (name) =>
      soon(() => {
        memory.deleteSkill(name);
      }),
    exportMemory: () => soon(() => memory.exported(), 400),

    listProjects: () => (legacy ? missing() : soon(() => projects, 350)),
    createProject: (fields) =>
      soon(() => {
        const claimed = fields.guest === undefined ? null : claimDemoGuestReply(fields.guest);
        if (claimed === 'writing') {
          throw new ApiError(409, 'That first reply is still being written.');
        }
        if (fields.guest !== undefined && claimed === null) {
          throw new ApiError(404, 'That first reply is no longer here.');
        }
        counter += 1;
        const now = new Date().toISOString();
        const discipline = fields.discipline === undefined ? undefined : findDiscipline(fields.discipline);
        const project: Project = {
          id: `demo-project-${counter}`,
          name: fields.name ?? catalog.untitled,
          discipline: fields.discipline ?? '',
          format: fields.format ?? '',
          pinned: false,
          created_at: now,
          updated_at: now,
          ...linkedTo(fields.github_repo === undefined ? [] : [fields.github_repo]),
          library_sections: discipline === undefined ? [] : defaultSections(discipline, fields.format ?? ''),
          plan: [],
          memory: true,
        };
        projects = [project, ...projects];
        if (claimed !== null) {
          // The visitor's prompt and the reply they were written, with no turn, then named from the prompt.
          log(project.id).push(
            { at: Date.now(), event: { turn_id: null, kind: 'user_message', data: { text: claimed.prompt } } },
            { at: Date.now(), event: { turn_id: null, kind: 'text', data: { text: claimed.reply } } },
          );
          nameSoon(project.id, claimed.prompt);
          return project;
        }
        // A project without a format opens on the card that asks its kind, written with no turn.
        const card =
          fields.format === undefined && discipline !== undefined ? kindCard(discipline, `${project.id}-kind`) : null;
        if (card !== null) {
          log(project.id).push({ at: Date.now(), event: { turn_id: null, kind: 'ui', data: card } });
        }
        return project;
      }, 500),
    getProject: (id) => (legacy ? missing() : soon(() => find(id))),
    markSeen: (id) => soon(() => change(id, { attention: null }), 150),
    updateProject: (id, changes) =>
      soon(() =>
        change(id, {
          ...changes,
          ...(changes.name === undefined ? {} : { updated_at: new Date().toISOString() }),
        }),
      ),
    deleteProject: (id) =>
      soon(() => {
        find(id);
        projects = projects.filter((project) => project.id !== id);
        for (const social of socials.get(id) ?? []) {
          webhooks.delete(social.id);
        }
        socials.delete(id);
        adAccounts.delete(id);
      }),
    listEngines: (projectId) =>
      legacy
        ? missing()
        : soon(() =>
            simulations
              .filter((simulation) => simulation.project === projectId)
              .map((simulation) => snapshot(simulation, Date.now())),
          ),
    startEngine: (projectId, request) =>
      soon(() => {
        find(projectId);
        refuseWhenSpent();
        const now = Date.now();
        const unrealOpen = simulations.find(
          (simulation) =>
            simulation.project === projectId &&
            simulation.app === 'unreal' &&
            ['queued', 'starting', 'running'].includes(snapshot(simulation, now).status),
        );
        if (request.app === 'unreal' && unrealOpen !== undefined) {
          const watch = demoPicture('unreal', unrealOpen.tier) === 'board' ? ' To watch it work, choose Open Unreal Editor.' : '';
          throw new ApiError(409, `This project’s Unreal Engine is open already: use that one, or stop it first.${watch}`);
        }
        counter += 1;
        const simulation: Simulation = {
          id: `demo-engine-${counter}`,
          project: projectId,
          app: request.app,
          tier: request.tier,
          phases: [
            { at: now, status: 'queued' },
            { at: now + 4 * SECOND, status: 'starting' },
            { at: now + 12 * SECOND, status: 'running' },
          ],
          streams: demoStreams(request.app, request.tier),
          picture: demoPicture(request.app, request.tier),
        };
        simulations = [...simulations, simulation];
        return snapshot(simulation, now);
      }, 700),
    unrealProjects: (projectId, engineId) =>
      legacy
        ? missing()
        : soon(() => {
            const simulation = simulations.find(
              (candidate) => candidate.id === engineId && candidate.project === projectId,
            );
            const now = Date.now();
            if (simulation?.app !== 'unreal' || snapshot(simulation, now).status !== 'running') {
              throw new ApiError(409, 'That engine is not a running Unreal engine.');
            }
            return engineId === GAME_ENGINE && now >= gameCloned ? [EMBER_RIDGE] : [];
          }, 300),
    engineClock: (projectId, engineId) =>
      legacy
        ? missing()
        : soon(() => machineClock(projectId, engineId), 150),
    keepEngine: (projectId, engineId) =>
      legacy
        ? missing()
        : soon(() => {
            machineClock(projectId, engineId);
            lastUse.set(engineId, Date.now());
            return machineClock(projectId, engineId);
          }, 400),
    listEvents: (projectId, after) => {
      if (legacy) {
        return missing();
      }
      polls += 1;
      if (scene === 'sessions' && polls % 3 === 0) {
        // A poll the browser dropped, which the page retries without a word.
        return Promise.reject(new TypeError('Failed to fetch'));
      }
      return soon(() => page(projectId, written(projectId).filter((event) => event.id > after)), 120);
    },
    listEventsBefore: (projectId, before) => {
      if (legacy) {
        return missing();
      }
      if (before !== null) {
        return soon(() => page(projectId, written(projectId).filter((event) => event.id < before).slice(-500)), 700);
      }
      return soon(() => {
        const events = written(projectId);
        const turn = events.slice(-200).find((event) => event.turn_id !== null)?.turn_id;
        const start = turn === undefined ? events.length - 200 : events.findIndex((event) => event.turn_id === turn);
        return page(projectId, events.slice(Math.max(0, Math.min(start, events.length - 200))));
      }, 120);
    },
    sendMessage: (projectId, text, ui, priority, attachments, screen) =>
      soon((): SentMessage => {
        find(projectId);
        const entries = log(projectId);
        const now = Date.now();
        const attached = [...new Set(attachments ?? [])];
        const own = new Set((libraries.get(projectId) ?? []).map((entry) => entry.id));
        if (attached.some((id) => !own.has(id))) {
          throw new ApiError(404, "An attachment is not an entry of this project's library.");
        }
        if (pauses.has(projectId) || entries.some((scheduled) => scheduled.at > now)) {
          if (ui !== undefined) {
            throw new ApiError(409, 'The agent is still working on this project. Wait for it, or stop it.');
          }
          return queue(projectId, text, priority ?? 'next', now, attached);
        }
        if (money.ownKey() === null) {
          refuseWhenSpent();
        }
        counter += 1;
        const turn = `turn-${counter}`;
        const message: Scheduled = {
          at: now,
          event: {
            turn_id: turn,
            kind: 'user_message',
            data: {
              text,
              ...(ui === undefined ? {} : { ui }),
              ...(attached.length === 0 ? {} : { attachments: attached }),
            },
          },
        };
        const locked = entries.find(({ event }) => event.kind === 'ui' && event.data.ui_id === ui?.ui_id)?.event;
        const answered = locked?.kind === 'ui' ? locked.data : null;
        const kind = answered === null ? null : chosenKind(answered, ui?.value);
        const project = kind === null ? find(projectId) : takeKind(projectId, kind);
        const answer =
          takeReply(answered, ui?.value, libraries.get(projectId) ?? [], turn, now) ??
          ownVoiceTurn(projectId, answered, ui?.value, text, turn, now, (tag) => soundOf(projectId, tag)) ??
          adsDesk.reply(projectId, text, turn, now) ??
          growthDesk.reply(projectId, text, turn, now) ??
          openingTurn(project, answered, ui?.value, text, turn, now) ??
          (projectId === TIMELINE_PROJECT ? timelineReply(turn, now, screen, timelineShape ?? '9:16', text, entries) : null) ??
          (scene === 'streaming' ? { events: streamedTurn(turn, now) } : null) ??
          (scene === 'x-post' ? { events: streamedTurn(turn, now, undefined, X_POST_REPLY) } : null) ??
          reply(project, text, turn, now, epicLinked, entries, limits());
        play(projectId, { ...answer, events: [message, ...answer.events] });
        change(projectId, { updated_at: new Date(now).toISOString() });
        nameSoon(projectId, text);
        return { turn_id: turn, queued: false };
      }),
    previewTake: (projectId, uiId, take) =>
      soon(() => {
        find(projectId);
        if (!log(projectId).some(({ event }) => event.kind === 'ui' && event.data.ui_id === uiId && event.data.kind === 'take')) {
          throw new ApiError(404, 'This project has no such take card.');
        }
        return demoTakePreview(take, libraries.get(projectId) ?? []);
      }),
    warmAgent: () => Promise.resolve(),
    stopTurn: (projectId) =>
      soon(() => {
        const now = Date.now();
        const entries = log(projectId).filter((scheduled) => scheduled.at <= now);
        const last = entries.at(-1);
        const pause = pauses.get(projectId);
        if (pause !== undefined && pause.at <= now) {
          entries.push({
            at: now,
            event: {
              turn_id: pause.turn,
              kind: 'approval_result',
              data: { approval_id: pause.approval.approval_id, decision: 'expired' },
            },
          });
        }
        pauses.delete(projectId);
        if (last !== undefined && last.event.kind !== 'turn_end') {
          const turn = last.event.turn_id;
          entries.push(...stoppedCalls(entries, turn, now));
          entries.push({ at: now, event: { turn_id: turn, kind: 'turn_end', data: {} } });
        }
        logs.set(projectId, entries);
      }),
    approve: (projectId, approvalId, decision) =>
      soon(() => {
        const project = find(projectId);
        const pause = pauses.get(projectId);
        const now = Date.now();
        if (pause?.approval.approval_id !== approvalId || pause.at > now) {
          return false;
        }
        pauses.delete(projectId);
        if (decision === ALWAYS) {
          change(projectId, { permissions: { ...project.permissions, [pause.approval.tool]: ALWAYS } });
        }
        const rest = pause.resume(decision, now);
        play(projectId, {
          ...rest,
          events: [
            { at: now, event: { turn_id: pause.turn, kind: 'approval_result', data: { approval_id: approvalId, decision } } },
            ...rest.events,
          ],
        });
        return true;
      }, 200),
    environment: (projectId) => (legacy ? missing() : soon(() => environmentOf(find(projectId)), 300)),
    getLibrary: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            const project = find(projectId);
            return { sections: project.library_sections, assets: libraries.get(projectId) ?? [] };
          }),
    // A demo address never expires, so the one held is as fresh as any.
    freshLink: (_projectId, url) => Promise.resolve(url),
    madeWith: (_projectId, id) => demoMadeWith(id),
    // A clip whose event carries no picture is found by its address, as the control plane finds the picture beside its file.
    pictureLink: (_projectId, url) => Promise.resolve(DEMO_POSTERS[new URL(url, window.location.href).pathname] ?? null),
    createAsset: (projectId, fields) =>
      soon(() => {
        const project = find(projectId);
        counter += 1;
        if (!project.library_sections.includes(fields.section)) {
          change(projectId, { library_sections: [...project.library_sections, fields.section] });
        }
        return store(
          projectId,
          asset(
            {
              id: `demo-asset-${counter}`,
              section: fields.section,
              name: fields.name,
              tag: storedTag(fields.tag),
              description: fields.description ?? null,
              media: [],
              ...(fields.metadata === undefined ? {} : { metadata: fields.metadata }),
            },
            Date.now(),
          ),
        );
      }),
    attach: (projectId, file, progress, signal) =>
      new Promise<Asset>((resolve, reject) => {
        find(projectId);
        if (file.size === 0) {
          reject(new ApiError(400, 'That file is empty.'));
          return;
        }
        if (file.size > DEMO_MEDIA_LIMIT_BYTES) {
          reject(new ApiError(413, `A library file can be up to ${String(DEMO_MEDIA_LIMIT_BYTES / 1024 / 1024)} MB.`));
          return;
        }
        const began = Date.now();
        const takes = 600 + (file.size / DEMO_UPLOAD_BYTES_PER_SECOND) * 1000;
        const timer = window.setInterval(() => {
          const fraction = Math.min(1, (Date.now() - began) / takes);
          progress?.(fraction);
          if (fraction < 1) {
            return;
          }
          window.clearInterval(timer);
          const project = find(projectId);
          if (!project.library_sections.includes('Attachments')) {
            change(projectId, { library_sections: [...project.library_sections, 'Attachments'] });
          }
          counter += 1;
          const taken = new Set((libraries.get(projectId) ?? []).flatMap((entry) => (entry.tag === null ? [] : [entry.tag])));
          const media: Media = { kind: kindOf(file), url: URL.createObjectURL(file), name: file.name, size: file.size };
          resolve(
            store(
              projectId,
              asset(
                {
                  id: `demo-asset-${String(counter)}`,
                  section: 'Attachments',
                  name: file.name,
                  tag: attachmentTag(file.name, taken),
                  description: null,
                  media: [media],
                },
                Date.now(),
              ),
            ),
          );
        }, 100);
        signal?.addEventListener(
          'abort',
          () => {
            window.clearInterval(timer);
            reject(new ApiError(NETWORK_ERROR, 'The upload was canceled.'));
          },
          { once: true },
        );
      }),
    uploadMedia: (projectId, assetId, file) =>
      soon(() => {
        const entry = findAsset(projectId, assetId);
        const media: Media = { kind: kindOf(file), url: URL.createObjectURL(file), name: file.name };
        const next: Asset = {
          ...entry,
          media: [...entry.media, media],
          thumbnail_url: entry.thumbnail_url ?? (media.kind === 'image' ? media.url : null),
          updated_at: new Date().toISOString(),
        };
        return store(projectId, next);
      }, 600),
    catalog: (query) => (legacy ? missing() : soon(() => (shelf ? demoShelfPage(query) : EMPTY_SHELF), 150)),
    // The demo's game has no world to change, so a piece is never placed: it goes to the library alone.
    addFromCatalog: (projectId, id) =>
      soon(() => {
        const project = find(projectId);
        const item = demoShelfItem(id);
        if (item === undefined) {
          throw new ApiError(404, 'That piece is no longer on the shelf.');
        }
        const entryId = `demo-ready-${id.replaceAll('/', '-')}`;
        const held = libraries.get(projectId)?.find((entry) => entry.id === entryId);
        if (held !== undefined) {
          return { entry: held, placed: null };
        }
        const section = project.library_sections[0] ?? 'Props';
        if (!project.library_sections.includes(section)) {
          change(projectId, { library_sections: [...project.library_sections, section] });
        }
        const entry = asset(
          {
            id: entryId,
            section,
            name: item.name,
            tag: storedTag(normalizeTag(item.name)),
            description: null,
            media: [{ kind: 'image', url: item.thumb, name: `${item.name}.svg` }],
            metadata: { pack: item.pack_name },
          },
          Date.now(),
        );
        return { entry: store(projectId, entry), placed: null };
      }, 500),
    setAssetStatus: (projectId, assetId, status) =>
      soon(() => {
        const entry = findAsset(projectId, assetId);
        return store(projectId, {
          ...entry,
          metadata: { ...entry.metadata, status },
          updated_at: new Date().toISOString(),
        });
      }, 250),
    deleteAsset: (projectId, assetId) =>
      soon(() => {
        findAsset(projectId, assetId);
        libraries.set(
          projectId,
          (libraries.get(projectId) ?? []).filter((entry) => entry.id !== assetId),
        );
      }),
    github: () => (legacy ? missing() : Promise.resolve(github)),
    connectGitHub: () =>
      soon(() => {
        github = demoGitHub;
        throw new ApiError(NOT_CONFIGURED, 'The demo connects without leaving the page: reload to see it connected.');
      }),
    installGitHub: () =>
      Promise.reject(new ApiError(NOT_CONFIGURED, 'The demo has no GitHub App to install: its repositories are all listed.')),
    githubRepos: () => soon(() => demoRepos(opened), 400),
    disconnectGitHub: () =>
      soon(() => {
        github = { ...github, connected: false, login: null, avatar_url: null };
      }),
    linkRepo: (projectId, link) =>
      soon(() => {
        const repos = find(projectId).github_repos;
        if (repos.some((repo) => sameRepo(repo, link.repo))) {
          return find(projectId);
        }
        if (repos.length >= MAX_REPOS) {
          throw new ApiError(409, `A project links at most ${String(MAX_REPOS)} repositories.`);
        }
        return change(projectId, {
          ...linkedTo([...repos, link.repo]),
          ...(repos.length === 0 ? { github_branch: link.branch ?? null } : {}),
        });
      }, 600),
    unlinkRepo: (projectId, unlinked) =>
      soon(() => {
        const repos = find(projectId).github_repos;
        const kept = unlinked === undefined ? [] : repos.filter((repo) => !sameRepo(repo, unlinked));
        // The branch an Unreal engine clones is the main repository's, so it goes with it
        return change(projectId, { ...linkedTo(kept), ...(kept[0] === repos[0] ? {} : { github_branch: null }) });
      }),
    epic: () => (legacy ? missing() : Promise.resolve(epic)),
    connectEpic: () =>
      soon(() => {
        epic = demoEpic;
        throw new ApiError(NOT_CONFIGURED, 'The demo connects without leaving the page: reload to see it connected.');
      }),
    disconnectEpic: () =>
      soon(() => {
        epic = { ...epic, connected: false, login: null, linked: null, detail: null };
      }),
    schedule: (projectId) => (legacy ? missing() : soon(() => scheduleDesk.list(projectId))),
    scheduleRuns: (taskId, before) => (legacy ? missing() : soon(() => scheduleDesk.runs(taskId, before))),
    createScheduled: (projectId, fields) => (legacy ? missing() : soon(() => scheduleDesk.create(projectId, fields))),
    updateScheduled: (taskId, changes) => (legacy ? missing() : soon(() => scheduleDesk.update(taskId, changes))),
    runScheduled: (taskId) => (legacy ? missing() : soon(() => scheduleDesk.run(taskId))),
    deleteScheduled: (taskId) =>
      legacy
        ? missing()
        : soon(() => {
            scheduleDesk.remove(taskId);
          }),
    socials: (projectId) => (legacy ? missing() : soon(() => socialsOf(projectId), 300)),
    connectDiscordWebhook: (projectId, url, given) =>
      legacy
        ? missing()
        : soon(() => {
            if (discordWays.length === 0) {
              throw new ApiError(NOT_CONFIGURED, 'Socials are not switched on yet.');
            }
            const webhook = DISCORD_WEBHOOK.exec(url.trim())?.[1];
            if (webhook === undefined) {
              throw new ApiError(
                400,
                'That is not a Discord webhook’s address. In Discord, open the channel’s settings, then Integrations, Webhooks, and Copy Webhook URL.',
              );
            }
            const name = (given ?? '').split(/\s+/).filter(Boolean).join(' ');
            if (name.length > SOCIAL_NAME_LIMIT) {
              throw new ApiError(400, `Name it in at most ${String(SOCIAL_NAME_LIMIT)} characters.`);
            }
            const same = socialsOf(projectId).find((social) => webhooks.get(social.id) === webhook);
            if (same !== undefined) {
              throw new ApiError(409, `This channel’s webhook is connected already, as ${same.name}.`);
            }
            roomForSocial(projectId);
            counter += 1;
            const social: Social = {
              id: `demo-social-${String(counter)}`,
              network: 'discord',
              name: name === '' ? DISCORD_FIRST_WEBHOOK : name,
              via: 'webhook',
              server: null,
              url: demoChannel(counter),
              connected_at: new Date().toISOString(),
              last_posted_at: null,
            };
            webhooks.set(social.id, webhook);
            socials.set(projectId, [...socialsOf(projectId), social]);
            return social;
          }, 700),
    connectDiscord: (projectId, returnTo) =>
      legacy
        ? missing()
        : soon(() => {
            if (!discordWays.includes('oauth')) {
              throw new ApiError(
                NOT_CONFIGURED,
                'Connecting through Discord’s page is not switched on here. Paste a webhook’s address instead.',
              );
            }
            roomForSocial(projectId);
            // Discord's page is not the demo's to show: the person comes straight back as its callback sends them.
            counter += 1;
            const back = new URL(returnTo);
            back.searchParams.set('social', 'connected');
            // Apart from a pasted one's, since the demo opens afresh on return and counts from the start again.
            back.searchParams.set('social_id', `demo-social-discord-${String(counter)}`);
            return back.href;
          }),
    connectHostedSocial: (projectId, network, returnTo) =>
      legacy
        ? missing()
        : soon(() => {
            if (discordWays.length === 0) {
              throw new ApiError(NOT_CONFIGURED, 'Socials are not switched on yet.');
            }
            roomForSocial(projectId);
            // The network's sign-in page is not the demo's to show: the person comes straight back as it sends them.
            const back = new URL(returnTo);
            back.searchParams.set('social', 'returned');
            back.searchParams.set('network', network);
            return back.href;
          }),
    syncSocials: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            const list = socialsOf(projectId);
            if (signedIn?.project !== projectId) {
              return list;
            }
            const { network } = signedIn;
            signedIn = null;
            if (list.some((social) => social.network === network)) {
              socials.set(
                projectId,
                list.map((social) => (social.network === network ? { ...social, needs_reconnect: false } : social)),
              );
            } else if (list.length < MAX_SOCIALS) {
              counter += 1;
              socials.set(projectId, [
                ...list,
                hostedAccount(network, `demo-social-${network}-${String(counter)}`, new Date().toISOString()),
              ]);
            }
            return socialsOf(projectId);
          }, 600),
    socialsElsewhere: (projectId) => (legacy ? missing() : soon(() => offersFor(projectId), 400)),
    addSocialsFromElsewhere: (projectId, ids) => (legacy ? missing() : soon(() => addFromElsewhere(projectId, ids), 500)),
    renameSocial: (projectId, id, given) =>
      soon(() => {
        const social = findSocial(projectId, id);
        const name = given.split(/\s+/).filter(Boolean).join(' ');
        if (name === '') {
          throw new ApiError(400, 'Give it a name.');
        }
        if (name.length > SOCIAL_NAME_LIMIT) {
          throw new ApiError(400, `Name it in at most ${String(SOCIAL_NAME_LIMIT)} characters.`);
        }
        return keepSocial(projectId, { ...social, name });
      }),
    testSocial: (projectId, id) =>
      soon(() => {
        const found = findSocial(projectId, id);
        if (found.network !== 'discord') {
          throw new ApiError(400, 'Only a Discord channel takes a test post.');
        }
        const social = keepSocial(projectId, { ...found, last_posted_at: new Date().toISOString() });
        counter += 1;
        return { social, url: social.url === null ? null : `${social.url}/11827364555${String(counter).padStart(8, '0')}` };
      }, 800),
    disconnectSocial: (projectId, id) =>
      soon(() => {
        findSocial(projectId, id);
        webhooks.delete(id);
        socials.set(
          projectId,
          socialsOf(projectId).filter((social) => social.id !== id),
        );
      }),
    ads: (projectId) => (legacy ? missing() : soon(() => adAccounts.get(projectId) ?? [], 300)),
    connectAd: (projectId, platform, returnTo) =>
      legacy
        ? missing()
        : soon(() => {
            if (!adsOn) {
              throw new ApiError(NOT_CONFIGURED, 'Ad accounts are not switched on for this server.');
            }
            if ((adAccounts.get(projectId) ?? []).length >= MAX_AD_ACCOUNTS) {
              throw new ApiError(409, `A project connects up to ${String(MAX_AD_ACCOUNTS)} ad accounts. Disconnect one first.`);
            }
            // The ads service's page is not the demo's to show: its tab opens on the demo, as if it had sent the person back.
            if (scene !== 'ads-unfinished') {
              adSignedIn = { project: projectId, platform };
            }
            const back = new URL(returnTo);
            back.searchParams.set('ads', 'returned');
            back.searchParams.set('platform', platform);
            return back.href;
          }),
    syncAds: (projectId, synced) =>
      legacy
        ? missing()
        : soon(() => {
            const list = adAccounts.get(projectId) ?? [];
            if (synced !== undefined && adsRefuse) {
              adsRefuse = false;
              throw new ApiError(502, 'Pipeboard did not answer. Try again in a moment.');
            }
            if (adSignedIn?.project !== projectId || adSignedIn.platform !== synced) {
              return list;
            }
            const { platform } = adSignedIn;
            adSignedIn = null;
            if (list.some((account) => account.platform === platform)) {
              adAccounts.set(
                projectId,
                list.map((account) => (account.platform === platform ? { ...account, needs_reconnect: false } : account)),
              );
            } else if (list.length < MAX_AD_ACCOUNTS) {
              counter += 1;
              adAccounts.set(projectId, [
                ...list,
                clubAdAccount(platform, `demo-ad-${platform}-${String(counter)}`, new Date().toISOString()),
              ]);
            }
            return adAccounts.get(projectId) ?? [];
          }, 600),
    disconnectAd: (projectId, id) =>
      soon(() => {
        const list = adAccounts.get(projectId) ?? [];
        if (!list.some((account) => account.id === id)) {
          throw new ApiError(404, 'No such ad account.');
        }
        adAccounts.set(
          projectId,
          list.filter((account) => account.id !== id),
        );
      }),
    adsPlan: (projectId) => (legacy ? missing() : soon(() => adsDesk.plan(projectId))),
    saveAdsPlan: (projectId, plan) => (legacy ? missing() : soon(() => adsDesk.save(projectId, plan))),
    adsOverview: (projectId) => (legacy ? missing() : soon(() => adsDesk.overview(projectId, adAccounts.get(projectId) ?? []))),
    adsDecisions: (projectId, before, limit) =>
      legacy ? missing() : soon(() => adsDesk.decisions(projectId, before, limit)),
    growth: (projectId) => (legacy ? missing() : soon(() => growthOf(projectId))),
    saveGrowthPlan: (projectId, plan) =>
      legacy
        ? missing()
        : soon(() => {
            growthDesk.save(projectId, plan);
            return growthOf(projectId);
          }),
    deleteGrowthPlan: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            growthDesk.remove(projectId);
          }),
    pauseGrowth: (projectId, paused) =>
      legacy
        ? missing()
        : soon(() => {
            growthDesk.pause(projectId, paused);
            return growthOf(projectId);
          }),
    refreshGrowth: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            growthDesk.refresh(projectId);
            return growthOf(projectId);
          }, 900),
    // An app in the person's tab is the real one in the demo too: only what it stores with the
    // project is kept here, in memory, and every request the demo's agent makes is this page's.
    browserState: () => soon(() => undefined, 50),
    browserClaim: () => soon(() => true, 50),
    browserResult: () => soon(() => undefined, 50),
    browserPutFile: (projectId, app, name, file) =>
      soon(() => {
        browserFiles.set(`${projectId}/${app}/${name}`, file);
      }, 100),
    browserReadFile: async (projectId, app, name) => {
      const file = browserFiles.get(`${projectId}/${app}/${name}`);
      return file === undefined ? null : file.arrayBuffer();
    },
    // A Three.js game plays in the demo as anywhere, with its stand-in figure: the demo makes no
    // character. Its read says nothing of a share link, so the Screen offers no Share: a link
    // the demo made would lead nowhere.
    // An Unreal project's link is the one exception: it is made by publishing the project, which
    // the demo plays out in a few seconds, so its states can be seen; the link plays nothing.
    getGame: () => soon(() => ({ game: null, now: Date.now() / 1000 }), 100),
    shareGame: (projectId) =>
      soon(() => {
        refuseWithoutLicense();
        const web = webs.get(projectId);
        if (web?.build?.id == null) {
          throw new ApiError(NOT_CONFIGURED, 'Sharing a game takes an account.');
        }
        webs.set(projectId, { ...web, share: DEMO_WEB_SHARE });
        return { share: DEMO_WEB_SHARE, url: new URL(`/play/${DEMO_WEB_SHARE}`, window.location.origin).href };
      }),
    stopSharingGame: (projectId) =>
      soon(() => {
        const web = webs.get(projectId);
        if (web !== undefined) {
          webs.set(projectId, { ...web, share: null });
        }
      }),
    getWeb: (projectId) => (legacy ? missing() : soon(() => readWeb(projectId), 200)),
    publishWeb: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            find(projectId);
            refuseWithoutLicense();
            const now = Date.now();
            const running = simulations.some(
              (simulation) =>
                simulation.project === projectId &&
                simulation.app === 'unreal' &&
                snapshot(simulation, now).status === 'running',
            );
            if (!running) {
              throw new ApiError(409, 'Start Unreal Engine to publish.');
            }
            const current = readWeb(projectId);
            if (current.build?.state !== 'building') {
              webs.set(projectId, {
                share: current.share,
                build: {
                  state: 'building',
                  id: current.build?.id ?? null,
                  at: current.build?.at ?? null,
                  started: new Date(now).toISOString(),
                  error: null,
                },
                due: now + WEB_PUBLISH_TIME,
              });
            }
            return readWeb(projectId);
          }, 400),
    openUnrealEditor: (projectId, tier) =>
      legacy ? missing() : soon(() => handOver(projectId, 'stream', tier ?? EDITOR_TIER), 500),
    closeUnrealEditor: (projectId) =>
      legacy
        ? missing()
        : soon(() => {
            const unreal = findApp('unreal');
            return handOver(projectId, 'board', (unreal === undefined ? undefined : defaultTier(unreal, null))?.id ?? GAME_TIER);
          }, 500),
  };
}
