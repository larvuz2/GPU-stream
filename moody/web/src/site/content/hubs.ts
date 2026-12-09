/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The hubs: creative AI, the AI creative agent and studio, the models, pricing, and what Moody is.
 *
 * Every price, credit count, plan, pack, tier, region, app list, and language model named here is
 * read from the catalog when the module loads, so the pages say what the product charges and runs
 * today and change with it. The generation models and their limits (clip lengths, references,
 * voices) are the control plane's (`moody/control/generation.py`), which the site cannot import, so
 * they are written out and kept to what that module's presets say.
 * @module
 */
import {
  catalog,
  featuredModel,
  findProvider,
  IDLE_SHUTDOWN_MINUTES,
  liveApps,
  namedRegions,
  type CatalogApp,
  type FeaturedModel,
  type Plan,
  type Tier,
} from '../../lib/catalog';
import { contextText, creditCount, usd } from '../../lib/format';
import type { ContentPage } from '../types';

/** Joins names into prose: "A, B, and C". */
const allOf = new Intl.ListFormat('en-US', { type: 'conjunction' });

/** Joins choices into prose: "A, B, or C". */
const oneOf = new Intl.ListFormat('en-US', { type: 'disjunction' });

/** Credits a new account starts with. */
const SIGNUP = creditCount(catalog.signup_credits);

/** What one credit is worth, such as `$0.01`. */
const CREDIT_VALUE = usd(catalog.credit_usd);

/** Credits one dollar buys at the base rate. */
const CREDITS_PER_DOLLAR = creditCount(Math.round(1 / catalog.credit_usd));

/** The cheapest plan's price a month. */
const FROM_PRICE = usd(Math.min(...catalog.plans.map((plan) => plan.usd)));

/** The plans in one phrase: "Lite at $20 a month for 2,000 credits, …, and …". */
const PLANS = allOf.format(
  catalog.plans.map((plan) => `${plan.name} at ${usd(plan.usd)} a month for ${creditCount(plan.credits)} credits`),
);

/** The top-ups in one phrase: "1,000 credits for $10, …, or …". */
const PACKS = oneOf.format(catalog.credit_packs.map((pack) => `${creditCount(pack.credits)} credits for ${usd(pack.usd)}`));

/** Whether every pack sells credits at the base rate, so the page can say so. */
const PACKS_AT_BASE_RATE = catalog.credit_packs.every(
  (pack) => Math.round(pack.credits * catalog.credit_usd * 100) === Math.round(pack.usd * 100),
);

/** The apps anyone can work in today, by name. */
const LIVE_APPS = allOf.format(liveApps.map((app) => app.name));

/** The names of the live apps that also run inside the person's own tab, with no machine. */
const TAB_APP_NAMES: readonly string[] = liveApps.filter((app) => app.browser !== undefined).map((app) => app.name);

/** Those apps in one phrase: "FilmCraft, …, and CADCraft". */
const TAB_APPS = allOf.format(TAB_APP_NAMES);

/** The live apps whose source is an open repository on GitHub, as the catalog links each app's source. */
const OPEN_SOURCE_APPS = allOf.format(
  liveApps.filter((app) => app.source.startsWith('https://github.com/')).map((app) => app.name),
);

/** The apps open to the team's accounts only (Nuke), each with its person's own license. */
const TEAM_APPS: readonly CatalogApp[] = catalog.apps.filter((app) => app.status === 'team');

/** The GPUs the tiers offer: "NVIDIA T4, L4, and A10". */
const GPUS = `NVIDIA ${allOf.format(catalog.tiers.flatMap((tier) => (tier.gpu === null ? [] : [tier.gpu])))}`;

/** The regions a person can pick, beside the automatic choice. */
const REGIONS = allOf.format(namedRegions.map((region) => region.name));

/** The disciplines, lower case, in the catalog's order. */
const DISCIPLINES = allOf.format(catalog.disciplines.map((discipline) => discipline.name.toLowerCase()));

/** The sidebar's Create shortcuts that start a project today. */
const SHORTCUTS = allOf.format(
  catalog.shortcuts.filter((shortcut) => shortcut.status === 'available').map((shortcut) => shortcut.label),
);

/**
 * A featured model's name as a sentence reads it: a label that names its maker first
 * ("OpenAI: GPT-6.2 Astra") becomes the model and then its maker ("GPT-6.2 Astra (OpenAI)").
 *
 * @param model The catalog's featured model.
 * @returns The name.
 */
function modelName(model: FeaturedModel): string {
  const label = model.label ?? model.id;
  const split = label.indexOf(': ');
  return split === -1 ? label : `${label.slice(split + 2)} (${label.slice(0, split)})`;
}

/**
 * A model's name by its identifier, as {@link modelName} writes it.
 *
 * @param id The model's identifier.
 * @returns The name, or the identifier for a model the catalog does not feature.
 */
function namedModel(id: string): string {
  const model = featuredModel(id);
  return model === undefined ? id : modelName(model);
}

/**
 * How much a model reads at once, as its maker names it.
 *
 * @param model The catalog's featured model, if it features one.
 * @returns Text such as `1M`, or an empty string where the catalog does not say.
 */
function contextOf(model: FeaturedModel | undefined): string {
  return model?.context === undefined ? '' : contextText(model.context);
}

/** The featured Claude models. */
const CLAUDE: readonly FeaturedModel[] = catalog.agent.models.filter((model) => model.provider === 'anthropic');

/** The featured Claude models, by name. */
const CLAUDE_MODELS = allOf.format(CLAUDE.map(modelName));

/** The names of the featured Claude models other than the default. */
const OTHER_CLAUDE: readonly string[] = CLAUDE.filter((model) => model.id !== catalog.agent.default_model).map(modelName);

/** Those models as choices: "A, B, or C". */
const OTHER_CLAUDE_MODELS = oneOf.format(OTHER_CLAUDE);

/** The featured models of other labs, served through OpenRouter. */
const OTHER_MODELS: readonly FeaturedModel[] = catalog.agent.models.filter((model) => model.provider !== 'anthropic');

/** The model a turn runs on where nobody chose one. */
const DEFAULT_MODEL = namedModel(catalog.agent.default_model);

/** How much the default model reads at once, such as `1M`, or an empty string where the catalog does not say. */
const DEFAULT_CONTEXT = contextOf(featuredModel(catalog.agent.default_model));

/** The Claude models a subagent of each tier runs on. */
const CLAUDE_TIERS: Readonly<Record<string, string>> = findProvider('anthropic')?.tiers ?? {};

/** The Claude model a balanced subagent runs on. */
const BALANCED_MODEL = namedModel(CLAUDE_TIERS.balanced ?? '');

/** The Claude model a light subagent runs on. */
const LIGHT_MODEL = namedModel(CLAUDE_TIERS.light ?? '');

/**
 * A tier's hardware in a phrase, such as "an NVIDIA T4 with 16 GB of video memory, 4 vCPUs, and 16 GB of RAM".
 *
 * @param tier The tier.
 * @returns The phrase.
 */
function hardware(tier: Tier): string {
  const gpu = tier.gpu === null ? 'no GPU (software rendering)' : `an NVIDIA ${tier.gpu} with ${tier.vram_gb} GB of video memory`;
  return allOf.format([gpu, `${tier.cpu} vCPUs`, `${tier.memory_gb} GB of RAM`]);
}

/**
 * What a tier suits: its catalog line after the first sentence, which names the hardware already
 * said by {@link hardware}.
 *
 * @param tier The tier.
 * @returns The line.
 */
function tierUse(tier: Tier): string {
  const rest = tier.blurb.replace(/^[^.]*\.\s*/, '');
  return rest === '' ? tier.blurb : rest;
}

/** The tiers in one phrase, short: "Starter (software rendering), Studio (NVIDIA T4, 16 GB of video memory), …". */
const TIERS = allOf.format(
  catalog.tiers.map(
    (tier) => `${tier.name} (${tier.gpu === null ? 'software rendering' : `NVIDIA ${tier.gpu}, ${tier.vram_gb} GB of video memory`})`,
  ),
);

/**
 * A plan as one line of the pricing page: its price, its credits, what it gives beyond its price
 * at the base rate where it gives more, and who it suits.
 *
 * @param plan The plan.
 * @returns The line.
 */
function planLine(plan: Plan): string {
  const bonus = Math.round(((plan.credits * catalog.credit_usd) / plan.usd - 1) * 100);
  const extra = bonus > 0 ? `, ${bonus}% more than ${usd(plan.usd)} buys at the base rate` : '';
  const mark = plan.featured === true ? ' (the recommended plan)' : '';
  return `${plan.name}${mark}: ${usd(plan.usd)} a month for ${creditCount(plan.credits)} credits${extra}. ${plan.blurb}`;
}

/**
 * An app as one line of the about page: its name, its version where it has one, and its catalog tagline.
 *
 * @param app The app.
 * @returns The line.
 */
function appLine(app: CatalogApp): string {
  return `${app.name}${app.version === '' ? '' : ` ${app.version}`}: ${app.tagline}`;
}

/** The cluster's pages, in the order its hub and the footer list them. */
export const hubPages: readonly ContentPage[] = [
  {
    slug: 'creative-ai',
    cluster: 'hub',
    keyword: 'creative ai',
    title: 'Creative AI That Works in Real Creative Apps | Moody AI',
    description:
      'Creative AI that makes the whole piece: an agent plans your project, generates images, video, and music, and works in Blender, Unreal Engine, and more.',
    eyebrow: 'Creative AI',
    h1: 'Creative AI that makes the work in real creative software',
    lede: 'Creative AI is artificial intelligence that helps people make films, images, music, 3D worlds, games, and designs. Moody is a creative AI studio built around one agent: you describe what you want, and it plans the project with you, generates the images, video, music, and voices it needs, and opens real creative apps such as Blender, Unreal Engine, and FilmCraft on a cloud machine to build the work with you, asking at every decision that is yours.',
    start: {
      discipline: 'media',
      placeholder: 'A two-minute film about a lighthouse keeper who finds a radio that talks back',
      examples: [
        'A 90-second animated short about a fox who runs a night bakery, in a warm storybook style',
        'A 30-second ad for my ceramic mug shop from the product photos I attached, with a calm voice-over',
        'A music video for my song, with a singer who looks the same in every shot',
        'A vertical series of five one-minute episodes about two roommates who run a food truck',
      ],
    },
    apps: ['filmcraft', 'blender', 'unreal', 'cutroom', 'photocraft', 'soundcraft', 'threejs', 'cadcraft', 'vectorcraft', 'lightcraft', 'hyperframes', 'nuke'],
    sections: [
      {
        heading: 'What creative AI means today',
        paragraphs: [
          'Creative AI covers two kinds of tools. Generators turn a prompt into a picture, a clip, a song, or a voice. Agents go further: they take a brief, break it into steps, use software to carry each step out, look at the result, and decide what comes next. Most people meet generators first, and they are useful: a generated image is the fastest way to see an idea.',
          'A finished piece usually needs more than a generated clip. A film needs a script, a cast that looks the same in every shot, a cut, a mix, and a grade. A building needs a plan at real size before it needs a render. A game needs a character that walks, a world to walk in, and rules. That work happens in creative software, in files that can be opened, changed, and handed to someone else.',
          'Moody’s view is that creative AI should do both: generate where generation is the quickest route, and work in the real apps where the piece has to be built, so that you end with a finished work and the project files behind it rather than a folder of loose outputs.',
        ],
      },
      {
        heading: 'Moody’s approach: an agent inside the creative apps',
        paragraphs: [
          `Moody is an [AI creative studio](/ai-creative-studio/) with one [AI creative agent](/ai-creative-agent/) at its center. The apps it works in are real creative software: ${LIVE_APPS}. Most run on a cloud machine and stream to your browser tab; ${TAB_APPS} can also run inside the tab itself, with no machine at all. The agent drives each app through the commands its own interface runs, so what it does is what you could do by hand, and you can take the mouse and keyboard whenever you like.`,
          'Every app in a project opens the same project folder, so a cut made in FilmCraft, a poster made in PhotoCraft, and a scene blocked in Blender read and write the same files. The agent moves work between apps as files, shows you work in progress as previews in the conversation, and keeps what matters in the project’s library: the characters, places, props, and versions the rest of the work is built from.',
          'Generation sits beside the apps rather than in place of them. The agent generates reference images of your characters and locations, video shots from those references, songs, sound effects, and spoken lines, then brings them into the app where the piece is assembled. The [models page](/models/) lists every model it uses and what each one is for.',
        ],
      },
      {
        heading: 'Creative AI tools for every discipline',
        paragraphs: [
          `A Moody project starts in one of ${catalog.disciplines.length} disciplines, and each comes with the apps its work needs. These are the kinds of work you can do today, with the pages that go deeper into each:`,
        ],
        bullets: [
          'Film and video: write or bring a script, build the cast, generate shots, and cut them in the Cut Room or FilmCraft with music and voice. See the [AI film maker](/ai-film-maker/), the [AI video generator](/ai-video-generator/), and the [AI video editor](/ai-video-editor/). Nuke is there for VFX compositing on team accounts only, with each person’s own Foundry license.',
          'Images and art: reference sheets, concept art, illustration, key art, and stills, generated and then retouched in PhotoCraft. See the [AI image generator](/ai-image-generator/) and the [AI art generator](/ai-art-generator/).',
          'Music and sound: songs with lyrics or instrumentals, sound effects, and voices, arranged in SoundCraft, a digital audio workstation. See the [AI music generator](/ai-music-generator/) and the [AI voice generator](/ai-voice-generator/).',
          '3D: modeling, lighting, animation, and rendering in Blender, which the agent drives by Python script in the window you watch. See [Blender online](/blender-online/), and [Blender MCP](/blender-mcp/) for driving Moody’s Blender from an agent of your own.',
          'Games: a Three.js game that plays in your tab with your own character, or Unreal Engine on a GPU machine with your Epic account. See the [AI game maker](/ai-game-maker/) and the [AI 3D model generator](/ai-3d-model-generator/).',
          'Architecture and CAD: a brief, the idea as pictures, plans drawn at real size in CADCraft, then a model, light, and renders in Blender. See [AI CAD](/ai-cad/) and the [AI architecture generator](/ai-architecture-generator/).',
          'Design and photography: logos and identities in VectorCraft, posters and packaging in PhotoCraft, and photo development in LightCraft. See the [AI logo generator](/ai-logo-generator/) and [AI product photography](/ai-product-photography/).',
        ],
      },
      {
        heading: 'How you stay in control of the creative work',
        paragraphs: [
          'The agent proposes; you decide. At every choice that is yours, such as the story, the cast, the look, the ending, or the cut, it stops and asks, usually with options you can pick or answer in your own words. Its plan sits in the conversation as a checklist, and it changes the plan when you change your mind.',
          'Spending waits for you too. Before the agent generates a video, runs another model on fal, calls an outside data tool, or starts a cloud machine, it shows an approval with what will run, and for a generation its price in credits. You allow it once, always for this project, or not at all. Opening or merging a pull request and posting to your Discord channel ask the same way.',
          'You can watch every app it works in on the Screen panel, take the controls, send a note while it works, which it reads as it goes, or stop the turn. The files stay in the project: download them, keep each version, or connect GitHub so the agent commits the script, the library, and the shot list to a repository you own, on a branch of its own.',
        ],
      },
      {
        heading: 'What creative AI costs in Moody',
        paragraphs: [
          `Moody runs on credits, and every new account starts with ${SIGNUP} free credits and no card. One credit is worth ${CREDIT_VALUE}. The same balance pays for the agent’s work, for what it generates, and for cloud machines by the minute while they run. A machine with no activity for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down, so a forgotten tab does not keep spending, and apps that run inside your tab use no machine time.`,
          `When the starting credits run out, a monthly plan adds credits each month: ${PLANS}. Unused credits carry over, and on a plan you can top up at any time. The [Moody pricing](/pricing/) page has every figure, and the models page explains how a generation is charged.`,
        ],
      },
      {
        heading: 'What creative AI can and cannot do yet',
        paragraphs: [
          'Generation takes time and varies by model: seconds for an image, minutes for a video. A generated video is a shot, not a film. Moody’s default video model makes clips of 4 to 14 seconds, up to 30 on its fast variant, so a longer piece is many shots planned, generated, and cut together, which is the work the agent organizes for you.',
          'Models do not always follow a prompt, and a face can drift from one shot to the next. Moody reduces that with reference images: each character, place, and prop in the library has pictures you approved, and every shot is generated from them. You still review the results, and each new video take waits for your approval.',
          'Some software comes with license terms of its own. Unreal Engine needs a GPU machine and your own Epic account, which is free to make. Nuke is open to team accounts only, and each person signs in with their own Foundry license. Moody is not affiliated with Epic Games, Foundry, or the Blender Foundation.',
        ],
      },
      {
        heading: 'AI for creatives: who Moody is for',
        paragraphs: ['Moody suits people who want a finished piece and the files behind it, not only a clip:'],
        bullets: [
          'Filmmakers and video creators who want to go from a script to a cut with a consistent cast, and keep the edit.',
          'Solo creators and small teams making commercials, social video, music videos, and explainers without a full crew.',
          '3D artists, architects, and product designers who want Blender, CADCraft, or Unreal Engine on a GPU from any computer, with an agent that writes the scripts.',
          'Game makers who want a playable prototype in the browser today, or an Unreal Engine project on a cloud GPU.',
          'Musicians and podcasters who want songs, scores, and voices they can arrange in a real audio workstation.',
          'Anyone without a powerful computer: the apps run and render in the cloud, and your device plays the stream in a current Chrome, Edge, Firefox, or Safari.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe what you want to make',
        body: 'Type it in a sentence, attach a script or references if you have them, and pick a discipline. The agent asks what it needs to know before it makes anything.',
      },
      {
        title: 'Agree on the plan and the library',
        body: 'It writes the plan with you, then fills the library with characters, places, and props, each with reference images you approve.',
      },
      {
        title: 'Let it generate and build',
        body: 'It generates shots, music, and voices, and opens the apps the work needs on a cloud machine or in your tab, showing previews as it goes.',
      },
      {
        title: 'Decide, export, and keep the files',
        body: 'You make the calls on the cut, the look, and the ending, then export the piece and keep every file of the project.',
      },
    ],
    faq: [
      {
        question: 'Is there a free creative AI tool?',
        answer: `Moody is free to start: every account gets ${SIGNUP} credits with no card, so you can try the agent on a real project. After that it is paid in credits, through a monthly plan from ${FROM_PRICE} a month. Apps that run inside your browser tab, such as ${TAB_APPS}, use no machine time, though the agent’s work and its generations still use credits.`,
      },
      {
        question: 'Can creative AI make a whole film?',
        answer:
          'It can make every part of one with you. In Moody the agent writes a script with you or works from yours, builds a consistent cast from reference images, generates each shot, and cuts the shots in the Cut Room or FilmCraft with music, voice, and sound. You decide the story, the takes, and the cut. The [AI filmmaking](/ai-filmmaking/) page walks through the whole workflow.',
      },
      {
        question: 'What is the difference between creative AI and generative AI?',
        answer:
          'Generative AI is the part that makes new media from a prompt: images, video, music, and speech. Creative AI is broader: it includes generation, and also AI that plans a project and works in creative software. Moody uses both, generation for references, shots, and sound, and the agent for building, editing, and finishing the piece.',
      },
      {
        question: 'Will creative AI replace artists?',
        answer:
          'Moody is built on the opposite assumption: the person directs and the agent does the legwork. It asks at every decision that is yours and works in the same tools artists use, so the result is files a person can open, change, and finish by hand.',
      },
      {
        question: 'Do I need a powerful computer for creative AI?',
        answer: `No. The apps run and render on cloud machines, from a tier with no GPU to ${GPUS} GPUs, and your browser plays the stream. A current Chrome, Edge, Firefox, or Safari on a computer that plays video comfortably is enough, which is also how [Blender runs on a Chromebook](/blender-on-chromebook/).`,
      },
      {
        question: 'Where do my files go?',
        answer:
          'Into the project. Every app in a project opens the same project folder, the library keeps your characters, references, and versions, and you can download any file. Connect GitHub and the agent also commits the project’s documents to a branch of its own in your repository.',
      },
    ],
    related: [
      'ai-creative-agent',
      'ai-creative-studio',
      'models',
      'pricing',
      'ai-film-maker',
      'blender-online',
      'ai-game-maker',
      'ai-image-generator',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-creative-agent',
    cluster: 'hub',
    keyword: 'ai creative agent',
    title: 'AI Creative Agent: Plans, Generates, and Builds | Moody AI',
    description:
      'Moody’s AI creative agent plans your project, generates media, works in Blender, FilmCraft, and Unreal Engine on cloud GPUs, and asks before it spends.',
    eyebrow: 'Creative agent',
    h1: 'An AI creative agent that plans, generates, and builds in real apps',
    lede: 'An AI creative agent is an AI that takes a creative brief and carries it out step by step: it plans, uses tools, makes the work, checks it, and asks you at the decisions that are yours. Moody’s creative agent does that across a whole project, generating images, video, music, and voices, and opening apps such as Blender, FilmCraft, and Unreal Engine on cloud GPUs to build the piece with you.',
    start: {
      discipline: 'media',
      format: 'Commercials',
      placeholder: 'A 30-second commercial for my coffee roastery, made from the photos I attached',
      examples: [
        'A 20-second ad for my running shoes: three shots, upbeat music, and a vertical cut for social',
        'Turn my product photos into a 15-second spot with a narrator who sounds warm and unhurried',
        'Write three concepts for a neighborhood bakery commercial, then make the one I pick',
        'A 30-second ad and a 6-second bumper from the same shots, with captions burned in',
      ],
    },
    apps: ['blender', 'filmcraft', 'cutroom', 'unreal', 'photocraft', 'soundcraft', 'threejs', 'cadcraft', 'hyperframes'],
    sections: [
      {
        heading: 'What is an AI creative agent?',
        paragraphs: [
          'A chatbot answers; an agent acts. An AI creative agent works toward a finished piece: it reads your brief, writes a plan, chooses a tool for each step, runs it, looks at what came out, and decides what to do next. It is closer to a production assistant who can also operate the software than to a prompt box.',
          'People look for the same idea as an AI creative assistant, an AI creative director, or an AI agent for creatives. The useful test is what it can touch. An agent that only writes prompts for you leaves the making to you; one that can start creative software, change a file, and hand it to the next app can carry a project to the end. Moody’s agent is the second kind, and it is the center of the [creative AI](/creative-ai/) studio Moody is built around.',
        ],
      },
      {
        heading: 'What Moody’s creative agent does',
        paragraphs: ['In a Moody project, the agent:'],
        bullets: [
          'Plans the work as a checklist in the conversation, and keeps it current as you change your mind.',
          'Builds the project’s library: characters, places, props, products, or whatever sections the work needs, each with a tag such as @mara, a description, and reference images you approve.',
          'Generates images, video shots, songs and instrumentals, sound effects, and spoken lines on fal, from the library’s references, so a character looks the same from shot to shot. The [AI models](/models/) page names each one.',
          'Opens creative apps for the project, on a cloud machine or in your browser tab, and drives them: Blender by Python script in the window you watch, FilmCraft, PhotoCraft, SoundCraft, and CADCraft through their command channels, the same commands their interfaces run, and Unreal Engine through Epic’s own Unreal MCP tools. See [Blender AI](/blender-ai/) and [Unreal Engine online](/unreal-engine-online/).',
          'Moves work between apps as files in the project folder they share, and shows you work in progress as previews in the conversation: a frame, a draft cut, a render, a mix.',
          'Researches facts and visual references on the web, with their sources, and reads live data such as a creator’s profile, a trend, or a keyword’s volume through outside tools when the work needs it.',
          'Saves the project’s documents to a branch of its own in a GitHub repository you link, and opens a pull request when you ask.',
          'Posts finished work to a Discord channel you connected for your account, if you set one up, once you approve the post.',
        ],
      },
      {
        heading: 'An agent with a crew: skills and subagents',
        paragraphs: [
          'Skills carry the craft. Each is a written guide the agent opens when the work calls for it: how to drive Blender, the Cut Room, FilmCraft, PhotoCraft, SoundCraft, CADCraft, VectorCraft, LightCraft, HyperFrames, and Unreal Engine; how a film, a motion graphics piece, an architecture project, or a game runs from the first question to the export; and how to tell a story so people keep watching.',
          'Big jobs go to subagents that work in parallel while the main agent keeps talking with you. Each has one job and reports back:',
        ],
        bullets: [
          'Story pitches concepts and writes loglines, outlines, scripts, and voice-overs. A story you bring stays yours; it suggests how to tell it, never what happens. See the [AI script writer](/ai-script-writer/).',
          'Art direction proposes two or three visual directions, each with a name, a style line, and a style frame.',
          'Character design and production design make the candidates and the reference sheets for characters, places, props, products, and logos.',
          'Animation generates animation tests and the takes of each scene’s shots from the approved shot list. For planning those shots, see the [AI storyboard generator](/ai-storyboard-generator/).',
          'Sound makes versions of a song, takes of an effect, or one line in several voices for you to compare by ear, and never imitates a real person’s voice.',
          'Research finds facts and references with their sources, review checks work against its brief before money is spent on it, and the librarian keeps the library in order.',
        ],
      },
      {
        heading: 'Which AI models the creative agent runs on',
        paragraphs: [
          `The agent thinks with a large language model, and you choose which in Settings. Unless you pick another, it runs on ${DEFAULT_MODEL}. Beside it, Settings offers ${allOf.format(OTHER_CLAUDE)} from Anthropic, and models from other labs through OpenRouter, led by ${allOf.format(OTHER_MODELS.map(modelName))}, then the rest of OpenRouter’s models that can use tools.`,
          `Two engines can run the agent’s turns. Claude Code, Anthropic’s agent runtime, runs it on Claude models only. Moody’s own engine runs it on any of the models above. On Claude, subagents run on a model matched to their job: research and sound on ${BALANCED_MODEL}, the librarian on ${LIGHT_MODEL}, and the rest on the agent’s own model.`,
          'If you have an Anthropic API key, add it in Settings: every Claude request of your turns then runs on your key, Anthropic bills you for it, and those turns use no credits. Machines, generation, and outside tools still use your credits.',
        ],
      },
      {
        heading: 'Agent settings: engine, model, and limits',
        paragraphs: [
          'The Agent tab of Settings in the [AI creative studio](/ai-creative-studio/) holds the engine and the model, and a change reaches the next turn. Switching engines starts a fresh session on the other engine with a recap of what was said, so the project’s conversation carries on.',
          'Two limits keep a turn in bounds: what one turn may spend on the model, and how many steps it may take. Both are settings of your account, and a turn that reaches one ends and says which limit stopped it, so you can raise it or carry on in the next message.',
          'Video editing has settings of its own: whether a video edited by code is written as HTML and animation for HyperFrames to render or cut in the Cut Room, and whether the agent keeps a version after every change, with what you asked for and what changed, so you can play and compare versions with no app running.',
        ],
      },
      {
        heading: 'What the agent will not do without asking',
        paragraphs: [
          'Creative calls are yours: the agent asks them as questions, with options to pick, often marking the one it recommends, and room for your own answer, and it ends its turn to wait rather than guess. Some steps spend your credits or act in your name, so it asks before those too. Each shows an approval in the conversation, and you answer once, always for this project, or no. An approval you leave unanswered expires, and the agent ends its turn and asks again.',
          'Image and sound generation run without an approval and report what each call cost. These steps ask first every time, unless you answered always for one of them in this project:',
        ],
        bullets: [
          'Generating a video, with the model, its price, and an estimate in credits.',
          'Running any other model on fal, such as a 3D model from a picture, an upscale, or lip sync.',
          'Starting an app on a cloud machine, which costs credits by the minute while it runs. Opening one in your tab costs nothing and does not ask.',
          'Calling an outside tool or service for data, such as social profiles or search results.',
          'Opening or merging a pull request on GitHub. It never writes to your default branch, and merges only when you say so and every check has passed.',
          'Posting to your Discord channel, which everyone in it sees in your name.',
        ],
      },
      {
        heading: 'Use Moody from your own agent over MCP',
        paragraphs: [
          'Moody is also a tool for other agents. Its MCP endpoint lets Claude or any other MCP client list Moody’s apps, start a session and wait until it streams, hand you a link to watch it, run Python in the session’s live Blender, take a screenshot of the result, and stop the session, all on your account with an API key you make in the studio.',
          'It is the same Blender on the same cloud machines, so the scene your own agent builds is one you can open and watch, and it reopens in your next session after you stop one. The [Blender MCP](/blender-mcp/) page has the setup.',
        ],
      },
    ],
    steps: [
      {
        title: 'Tell the agent what you want',
        body: 'Describe the piece, attach a script, photos, or references, and say which decisions you want to make yourself.',
      },
      {
        title: 'Approve the plan and the look',
        body: 'The agent writes the plan, proposes visual directions, and builds the library; you pick and approve.',
      },
      {
        title: 'Let it work, and watch',
        body: 'It generates, opens apps, and shows previews. Approvals appear before anything costly, and you can step in at any time.',
      },
      {
        title: 'Review and finish',
        body: 'You choose takes and give notes, which it turns into changes, then you export the piece and keep the files.',
      },
    ],
    faq: [
      {
        question: 'What is the best AI creative agent?',
        answer:
          'It depends on what you need finished. If you want one clip from a prompt, a generator is enough. If you want a project carried from brief to files, look for an agent that plans, works in real creative software, keeps your characters and assets consistent, and asks before it spends. That is what Moody’s agent is built to do, and you can try it with the free starting credits.',
      },
      {
        question: 'Can I choose which AI model the agent uses?',
        answer: `Yes. In Settings you pick the engine and the model: ${DEFAULT_MODEL} unless you change it, ${OTHER_CLAUDE_MODELS}, or, on Moody’s own engine, models from other labs such as ${allOf.format(OTHER_MODELS.slice(0, 3).map(modelName))}. The change applies from the next turn.`,
      },
      {
        question: 'Does the agent spend credits without asking?',
        answer:
          'It asks before the costly steps: video generation, other fal models, outside tools, and starting a cloud machine, unless you allowed one always for the project. Its own thinking and its image and sound generations use credits as they happen and report what they cost, and you can cap what one turn may spend on the model.',
      },
      {
        question: 'Can I take over from the agent?',
        answer:
          'Yes. Every app the agent opens streams to the Screen panel, and you can take the mouse and keyboard whenever you like. You can also send a message while it works, which it reads as it goes, or stop the turn.',
      },
      {
        question: 'Can the agent post to social media?',
        answer:
          'Today it posts to a Discord channel you connect once for your account, with text and files from the project, after you approve each post or allow posting always for a project. It posts nowhere you have not connected.',
      },
      {
        question: 'Is Moody’s agent just a chatbot?',
        answer:
          'No. A chatbot writes answers; Moody’s agent runs tools. It generates media, starts and drives creative apps, moves files between them, and keeps a project’s plan and library. A language model such as Claude does the reasoning, and Moody supplies the apps, the tools, the machines, and the project around it.',
      },
    ],
    related: [
      'creative-ai',
      'ai-creative-studio',
      'models',
      'pricing',
      'blender-mcp',
      'ai-film-maker',
      'ai-video-editor',
      'ai-game-maker',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-creative-studio',
    cluster: 'hub',
    keyword: 'ai creative studio',
    title: 'AI Creative Studio: Projects, Apps, Cloud GPUs | Moody AI',
    description: `Moody is an AI creative studio in your browser: projects in ${catalog.disciplines.length} disciplines, a library of every file, and creative apps on cloud GPUs that an agent works in.`,
    eyebrow: 'Creative studio',
    h1: 'An AI creative studio where your projects, files, and apps live',
    lede: 'An AI creative studio is a workspace where a person and an AI agent make creative work together, with the projects, the files, and the software in one place. Moody’s studio runs in your browser: each project has its conversation with the agent, a library of characters, references, and versions, and creative apps that start on cloud GPUs or in your tab, all reading the same project folder.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A short film about two sisters who reopen their grandmother’s cinema',
      examples: [
        'A five-minute drama set on a night train, with three characters and one location',
        'A pilot episode for an animated series about a robot who works at a flower shop',
        'A short documentary-style film about a beekeeper, built around the interview audio I attached',
        'A sci-fi short with a cast I can bring back for a sequel',
      ],
    },
    apps: ['filmcraft', 'blender', 'unreal', 'nuke', 'photocraft', 'soundcraft', 'cadcraft', 'vectorcraft', 'lightcraft', 'cutroom'],
    sections: [
      {
        heading: 'Inside the AI creative studio',
        paragraphs: [
          'Moody’s studio is where its [creative AI](/creative-ai/) works, laid out like an agent’s workspace and built for creative work. On the left are your projects, pinned and recent, with search, a Create list for starting something new, and your account and balance. In the middle is the project’s conversation: your messages, the agent’s steps, its plan as a checklist, its questions offered as choices, and images, video, and sound inline, each one a click from a download. On the right are the panels the project needs, each folded away until it does:',
        ],
        bullets: [
          'Screen: the live stream of an app the agent or you are working in. Click it and it becomes the largest area, with the conversation below.',
          'Latest: the newest version of the piece, to play, open full screen, or download, with the versions before it.',
          'Environment: the apps running for the project, with start and stop, and the GitHub and Epic connections.',
          'Library: the project’s characters, environments, props, products, or whatever sections the work has.',
          'Socials: the places the agent can post your work, such as a Discord channel.',
        ],
      },
      {
        heading: 'Projects in every creative discipline',
        paragraphs: [
          `A project belongs to one of ${catalog.disciplines.length} disciplines: ${DISCIPLINES}. Each has its formats, so a media project is a film or TV piece, a commercial, a music video, a vertical show, social video, or education, and a games project is a Three.js game, an Unreal Engine game, a world, or game assets.`,
          'A project started without a format opens on a card that asks which kind it is, and the agent opens the conversation the way that kind of work starts: a film asks for a script to bring or to write together, and a building starts from the brief. The Create list starts the common ones in one click: ' +
            `${SHORTCUTS}.`,
        ],
      },
      {
        heading: 'The library: characters, references, and every file',
        paragraphs: [
          'The library is the project’s memory. Its sections are the project’s own: a film has characters, environments, and props; a commercial has products and shots; the agent adds sections as the work needs them. Each entry has a tag the agent and your prompts call it by, a description, and its media, newest first, including the reference images you approved. Generated shots are made from those references, which is what keeps a character the same from one shot to the next.',
          'Files you attach to a message, such as a script, a PDF, photos, or a logo, become library entries too, and the agent can read a document’s pages or look at a picture before it uses one. What an app exports can be kept in the library, which is how a file reaches any other app, including one running in your tab. You can download anything the project holds.',
        ],
      },
      {
        heading: 'Creative apps on cloud GPUs and in your tab',
        paragraphs: [
          `The apps are real creative software: ${LIVE_APPS}. Most run on a cloud machine and stream to your tab, so nothing is installed and your computer only plays the picture. Machines come in ${catalog.tiers.length} tiers: ${TIERS}. You can pick the region a machine runs in, ${oneOf.format(namedRegions.map((region) => region.name))}, or leave it on automatic. The Environment panel shows each tier’s rate in credits an hour and how long your balance lasts on it.`,
          'Each app has a page of its own: [Blender online](/blender-online/), [Unreal Engine online](/unreal-engine-online/), [Nuke online](/nuke-online/), and the [Three.js editor](/three-js-editor/).',
          `${TAB_APPS} also run inside your tab, with no machine and no machine credits, and a games project’s Three.js game plays there from the moment the project opens. What a tab cannot do, such as FilmCraft’s H.264 export or work that goes on while you are away, moves to a cloud machine with the project.`,
          `Every app of a project opens the same project folder. An app with no activity for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down, saving into that folder, and the next machine of that app in the project reopens the work. Unreal Engine runs on a GPU tier with your own Epic account. Nuke is open to team accounts only, with each person’s own Foundry license.`,
        ],
      },
      {
        heading: 'Collaboration and teams',
        paragraphs: [
          'A Moody project belongs to the account that made it; projects are not shared between accounts inside the studio. Teams work together through the places their work already lives.',
          'Link a project to a GitHub repository, new or existing, and the agent reads it and saves the script, the library, and the shot list to a branch of its own, named for that project. Teammates who link their own projects to the same repository each get their own branch, nothing the agent does touches the default branch, and its work reaches the team as a pull request you ask for and merge once every check has passed. An Unreal Engine machine of a linked project starts with a clone of the repository.',
          'Connect a Discord channel and the agent can post renders, cuts, and stills there for the team to see, after you approve each post. For VFX compositing, Nuke is open to team accounts only, and each person signs in with their own Foundry license inside the session.',
        ],
      },
      {
        heading: 'What the studio costs',
        paragraphs: [
          `Opening the studio and keeping projects costs nothing, and every account starts with ${SIGNUP} credits and no card. Credits pay for the agent, for generation, and for cloud machines by the minute; apps in your tab use no machine time. Plans start at ${FROM_PRICE} a month, and the [Moody pricing](/pricing/) page lists every plan and top-up.`,
          'You do not have to use the agent to use the studio: you can start an app from the Environment panel and work in it yourself on a cloud GPU. If that is all you need, the [cloud workstation](/cloud-workstation/) page covers it, and the [AI film studio](/ai-film-studio/) page shows the studio set up for a film. The [AI creative agent](/ai-creative-agent/) page explains what the agent does once you hand it the work.',
        ],
      },
    ],
    steps: [
      {
        title: 'Start a project',
        body: 'Pick a discipline or a Create shortcut and describe the piece, attaching anything you already have.',
      },
      {
        title: 'Build the library',
        body: 'The agent fills the library with references you approve: characters, places, products, and sounds.',
      },
      {
        title: 'Open the apps',
        body: 'The agent starts the apps the work needs on a cloud machine or in your tab; you watch on the Screen panel and take over when you like.',
      },
      {
        title: 'Keep the versions',
        body: 'Each new version appears in Latest to play, compare, and download, and a linked repository keeps the project’s documents.',
      },
    ],
    faq: [
      {
        question: 'Do I have to install anything to use an AI creative studio?',
        answer:
          'Not with Moody. It runs in a current Chrome, Edge, Firefox, or Safari. The apps run on cloud machines or inside the tab, so there is nothing to install and no GPU needed on your side.',
      },
      {
        question: 'Can my team work in the same project?',
        answer:
          'Not in the same Moody project: a project belongs to one account. Teams share work through a linked GitHub repository, where each person’s project gets its own branch and work merges by pull request, and through a Discord channel the agent posts to.',
      },
      {
        question: 'Which GPUs does the studio use?',
        answer: `Machines come in ${catalog.tiers.length} tiers: ${TIERS}. The studio shows each tier’s rate in credits an hour before you start one, and a running machine is charged by the minute.`,
      },
      {
        question: 'What happens to my work when a machine stops?',
        answer:
          'Each app saves into the project folder as its machine stops, unless the machine crashed, and the next machine of that app in the project reopens the work. The library, the conversation, and the versions stay with the project.',
      },
      {
        question: 'Can I use the studio without the agent?',
        answer:
          'Yes. Start an app from the Environment panel and work in it yourself: on a cloud machine you pay only for its minutes, and in your tab nothing at all. The agent is there when you want to hand it a job.',
      },
    ],
    related: [
      'creative-ai',
      'ai-creative-agent',
      'pricing',
      'about',
      'cloud-workstation',
      'ai-film-studio',
      'blender-online',
      'nuke-online',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'models',
    cluster: 'hub',
    keyword: 'video generation models',
    title: 'Video Generation Models and Every AI Model | Moody AI',
    description:
      'The AI models Moody uses: Seedance 2.5 for video, Nano Banana Pro and Seedream 5.5 for images, music, voice, and sound models, the agent’s LLMs, and costs.',
    eyebrow: 'AI models',
    h1: 'Video generation models and every AI model Moody uses',
    lede: `Moody generates video with ByteDance’s Seedance 2.5, images with Google’s Nano Banana Pro and ByteDance’s Seedream 5.5, music with MiniMax Music 3, sound effects with ElevenLabs Sound Effects v3, and speech with Google’s Gemini 3.8 Flash TTS, all through fal, where the agent can also run any other model in fal’s catalog. The agent itself thinks with a language model you choose, ${DEFAULT_MODEL} unless you pick another.`,
    start: {
      discipline: 'media',
      format: 'Social Media',
      placeholder: 'An 8-second 1080p shot of a paper boat sailing down a rainy street at dusk',
      examples: [
        'An 8-second 1080p shot of a paper boat sailing down a rainy street at dusk',
        'Four takes of a 12-second product shot of my headphones turning slowly on a marble stand',
        'A 20-second clip of a skateboarder at sunrise, vertical 9:16, on the fast model',
        'A one-minute lo-fi instrumental and a soft rain sound effect to go under it',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'soundcraft', 'photocraft', 'hyperframes'],
    sections: [
      {
        heading: 'Video generation models',
        paragraphs: [
          'Video is made one shot at a time from the project’s library. Each character, place, or prop you approved can be a reference: the agent writes its tag into the prompt, and the model receives the references in order, so the same face and the same room carry from shot to shot. A shot can be 21:9, 16:9, 4:3, 1:1, 3:4, or 9:16, and the agent picks one of three presets of ByteDance’s Seedance 2.5 for it:',
        ],
        bullets: [
          'Standard: Seedance 2.5 reference-to-video, the default, at 480p, 720p, or 1080p, in clips of 4 to 14 seconds, guided by up to 30 references.',
          'Fast: Seedance 2.5 Flash, quicker and cheaper, at 480p or 720p, in clips of up to 30 seconds.',
          'Draft: Seedance 2.5’s own 480p preview, for checking a shot’s motion and framing before paying for the full one.',
        ],
      },
      {
        heading: 'Image generation models',
        paragraphs: [
          'Images start most projects: reference sheets, locations, style frames, and key art. From the library they go into PhotoCraft for layers and retouching, VectorCraft for vector work, or Blender as references for a model. The [AI image generator](/ai-image-generator/) page shows that workflow, and the [AI image editor](/ai-image-editor/) page covers changing an image you already have.',
          'Two presets cover them, each making one to four images per call in any of ten aspect ratios from 21:9 to 9:16, or an automatic one, saved as PNG files:',
        ],
        bullets: [
          'Best: Google’s Nano Banana Pro, the default, from a prompt alone or guided by up to 14 reference images, at 2K.',
          'Cheap: ByteDance’s Seedream 5.5, guided by up to 10 reference images, for drafts and many variations.',
        ],
      },
      {
        heading: 'Music, sound effects, and voice models',
        paragraphs: [
          'Sound has a model for each thing it makes, and each call can make up to four takes to compare by ear. The results play in the conversation, and they are arranged in SoundCraft, a digital audio workstation, or laid under a cut in the Cut Room or FilmCraft.',
        ],
        bullets: [
          'Music: MiniMax Music 3 makes a song from a description and lyrics marked with verse and chorus tags, or an instrumental, up to five minutes long. See the [AI music generator](/ai-music-generator/).',
          'Sound effects: ElevenLabs Sound Effects v3 makes an effect from a description, from half a second to 30 seconds long. See the [AI sound effects generator](/ai-sound-effects-generator/).',
          'Speech: Google’s Gemini 3.8 Flash TTS reads your words in one of thirty voices, with a line of direction for tone, pace, and accent that is not spoken. See the [AI voice generator](/ai-voice-generator/).',
        ],
      },
      {
        heading: 'Any model on fal, and models beyond it',
        paragraphs: [
          'The presets are a starting point, not a limit. The [fal](https://fal.ai) catalog holds over a thousand model endpoints and changes every week, so Moody reads it live: the agent searches it, reads an endpoint’s inputs from its schema, and runs it, with your prompt, references, length, and resolution placed in the fields that take them. An input the schema refuses is caught before anything is spent, and an endpoint fal no longer runs is refused with the closest ones that it does.',
          'Beyond images, video, and sound, the agent can run any other fal endpoint: a 3D model from words or pictures, an upscale, a background removed, or lip sync. Generation models that fal does not carry can be reached through treg, a catalog of outside tools Moody connects. Each of those calls waits for your approval, which names what will run and its price.',
        ],
      },
      {
        heading: 'Language models the agent runs on',
        paragraphs: [
          `The agent’s reasoning runs on a large language model you choose in Settings. Moody features ${CLAUDE_MODELS} from Anthropic, with ${DEFAULT_MODEL} as the default${DEFAULT_CONTEXT === '' ? '' : `; it reads up to ${DEFAULT_CONTEXT} tokens at once`}. From other labs it features ${allOf.format(OTHER_MODELS.map(modelName))}, served through OpenRouter beside the rest of OpenRouter’s models that can use tools.`,
          'Claude models run on either of the agent’s engines, Claude Code or Moody’s own; the other labs’ models run on Moody’s own. The [AI creative agent](/ai-creative-agent/) page explains the engines, the subagents, and the settings that go with them.',
        ],
      },
      {
        heading: 'How credits are charged for AI models',
        paragraphs: [
          `Every model call is charged in credits at what it cost Moody plus a margin, with one credit worth ${CREDIT_VALUE}. For generation, fal prices each model per unit, such as an image, a second of video or of sound, or a thousand characters spoken, and the charge is that price times the units fal billed for the call. Before a video or any other call that waits for approval, you see the model, its price, and an estimate in credits; after every generation, the agent reports what it cost. A model fal gives no price for is not run.`,
          'For the agent’s thinking, a turn is charged for the tokens its model read and wrote, at the provider’s price plus a margin, and Settings shows what each model costs per million tokens. You can cap what one turn may spend on the model. With your own Anthropic key in Settings, Claude turns are billed to you by Anthropic and use no credits. The [pricing page](/pricing/) covers plans and top-ups.',
        ],
      },
    ],
    steps: [
      {
        title: 'Ask for what you want made',
        body: 'Describe the shot, the image, the song, or the line; the agent picks the model and the settings, or uses the one you name.',
      },
      {
        title: 'Approve the cost',
        body: 'Video and other approval steps show the model and an estimate in credits before anything runs.',
      },
      {
        title: 'Compare and keep',
        body: 'Results play in the conversation, and the ones you keep go into the library for the next shot or app.',
      },
    ],
    faq: [
      {
        question: 'What is the best video generation model?',
        answer:
          'It depends on the shot. Moody defaults to Seedance 2.5 because it takes up to 30 references, so a shot can be made from the same character sheets and locations as the shots around it, and it offers 1080p, a fast variant, and a cheap draft. If another model suits a shot better, the agent can run any video model in fal’s catalog by its name.',
      },
      {
        question: 'How long can an AI-generated video be?',
        answer:
          'A single Seedance 2.5 clip runs 4 to 14 seconds, or up to 30 on the fast variant. Longer pieces are made the way films are: many shots planned from a shot list, generated, and cut together, with music and voices laid under them. See [text to video](/text-to-video/) and [image to video](/image-to-video/).',
      },
      {
        question: 'Can I use an AI model that is not on this list?',
        answer:
          'Yes. Name any active image, video, or audio endpoint in fal’s catalog and the agent runs it with your prompt and references, or ask it to search the catalog for one. Other kinds of models, such as 3D, upscaling, and lip sync, run the same way after your approval.',
      },
      {
        question: 'Are the AI models free to use?',
        answer: `Every model call uses credits, charged at the model’s price. A new account starts with ${SIGNUP} free credits, which you can spend on any of them, and plans start at ${FROM_PRICE} a month.`,
      },
      {
        question: 'Which language model does the agent use?',
        answer: `${DEFAULT_MODEL}, unless you choose another in Settings. You can switch to ${OTHER_CLAUDE_MODELS}, or to a model from another lab on Moody’s own engine, and the change applies from the next turn.`,
      },
    ],
    related: [
      'creative-ai',
      'ai-creative-agent',
      'pricing',
      'about',
      'ai-video-generator',
      'ai-image-generator',
      'ai-music-generator',
      'ai-voice-generator',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'pricing',
    cluster: 'hub',
    keyword: 'moody pricing',
    title: 'Moody Pricing: AI Creative Studio Plans and Credits',
    description: `Moody pricing: ${SIGNUP} free credits to start, then plans from ${FROM_PRICE} a month. One credit balance pays for the AI agent, generation, and cloud GPU time.`,
    eyebrow: 'Pricing',
    h1: 'Moody pricing: plans, credits, and what they pay for',
    lede: `Moody is priced in credits: every account starts with ${SIGNUP} free credits and no card, one credit is worth ${CREDIT_VALUE}, and when the starting credits run out a monthly plan adds more, from ${FROM_PRICE} a month. One balance pays for the agent, for the images, video, and sound it generates, and for cloud machines by the minute.`,
    start: {
      discipline: 'design',
      format: 'Poster',
      placeholder: 'A poster for my band’s first show at a small club',
      examples: [
        'A poster for a jazz night at a rooftop bar, in a 1960s screen-print style',
        'A poster for my bakery’s grand opening, using the logo I attached',
        'Three gig poster options for my band, so I can pick one',
      ],
    },
    apps: ['blender', 'filmcraft', 'unreal', 'nuke', 'photocraft', 'soundcraft', 'cutroom', 'cadcraft'],
    sections: [
      {
        heading: 'Moody plans and prices',
        paragraphs: [
          'Each plan is a monthly subscription that adds credits to your balance every month, to spend on anything Moody’s [creative AI](/creative-ai/) does for you. Every plan includes the same things: one balance for everything, unused credits that carry over, top-ups at any time, and changing or canceling at any time. Moving to a bigger plan takes effect at once, with the difference prorated; moving to a smaller one takes effect at the end of the period. A canceled plan ends, and the credits on your balance stay.',
        ],
        bullets: catalog.plans.map(planLine),
      },
      {
        heading: 'Credit packs and top-ups',
        paragraphs: [
          `On a plan you can add credits whenever you like, without changing your monthly fee: ${PACKS}.${PACKS_AT_BASE_RATE ? ` Every pack is priced at the base rate of ${CREDITS_PER_DOLLAR} credits a dollar.` : ''} Packs are sold only to accounts with an active plan, and a pack’s credits arrive once its payment succeeds. Plans and packs are paid through Stripe.`,
        ],
      },
      {
        heading: 'What a credit is worth and what it pays for',
        paragraphs: [
          `One credit is ${CREDIT_VALUE}, so a dollar buys ${CREDITS_PER_DOLLAR} credits at the base rate. Credits are kept to a thousandth, so a small charge is exact. Each thing below is charged at what it costs Moody plus a margin. Model and machine prices change, so this page names none: the studio shows a machine’s rate in credits an hour, an approval shows a video’s estimate before it runs, and every result says what it cost.`,
        ],
        bullets: [
          'The agent: its planning, writing, and every step it takes, charged for the tokens its model reads and writes. With your own Anthropic key, Anthropic bills you for Claude instead. The [AI creative agent](/ai-creative-agent/) page explains what it does.',
          'What it generates: images, video, music, sound effects, and speech, at the price fal bills for each call. The [AI models](/models/) page explains how.',
          'Machines: the cloud machines apps run on, by the minute while they run, including the machine the agent runs its own commands on for your project.',
          'Outside tools: data and services the agent calls for you, such as social profiles or search results, after your approval.',
        ],
      },
      {
        heading: 'Cloud GPU pricing: machine time by tier',
        paragraphs: [
          `Apps that need a machine run on one of ${catalog.tiers.length} tiers. Each tier has a price in whole credits an hour, its cost plus a margin, shown in the studio before you start a machine, and a running machine is charged a sixtieth of it each minute. To start one, your balance has to cover a minute of every machine you have open, the new one included. A machine with no activity for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down, and when your credits run out, running machines stop and save their work into the project. You can run as many machines at once as your credits cover.`,
          'For rendering, see the [Blender render farm](/blender-render-farm/) page; for a GPU desktop without the agent, see the [cloud workstation](/cloud-workstation/) page. The tiers, cheapest first:',
        ],
        bullets: catalog.tiers.map((tier) => `${tier.name}: ${hardware(tier)}. ${tierUse(tier)}`),
      },
      {
        heading: 'What is free in Moody',
        paragraphs: [
          'Running the agent, the models, and the machines costs money, so Moody is paid after the starting credits. Some of it costs nothing:',
        ],
        bullets: [
          `${SIGNUP} credits when you sign up, with no card.`,
          `Apps in your browser tab use no machine time: ${allOf.format([...TAB_APP_NAMES, 'the Three.js game'])}. The agent’s work in them still uses credits.`,
          'Keeping projects, their libraries, and their versions uses no credits.',
          'With your own Anthropic key, Claude turns use no credits; Anthropic bills you for them.',
          'The Epic account Unreal Engine needs is free to make, on Epic’s own page.',
        ],
      },
      {
        heading: 'Nuke and team accounts',
        paragraphs: [
          `${TEAM_APPS.length === 0 ? 'Nuke' : allOf.format(TEAM_APPS.map((app) => app.name))}, Foundry’s node-based compositing app, is open to team accounts only, and each person signs in with their own Foundry license inside the session. Foundry licenses Nuke per person, and offering it beyond the team needs Foundry’s agreement, so for now other accounts cannot start it. On a team account, its machine time is charged in credits like any other app’s, and the Foundry license is between you and Foundry. Moody is not affiliated with Foundry. See [Nuke online](/nuke-online/).`,
        ],
      },
    ],
    steps: [
      { title: 'Sign up', body: `Start with ${SIGNUP} free credits and no card.` },
      {
        title: 'Make something',
        body: 'Describe a project; approvals show prices before the costly steps, and each result shows what it cost.',
      },
      { title: 'Choose a plan', body: 'When the starting credits run out, pick the plan that fits how much you make each month.' },
      { title: 'Top up as needed', body: 'On a plan, add a credit pack whenever a month runs short.' },
    ],
    faq: [
      {
        question: 'Is Moody free?',
        answer: `Moody is free to start: a new account gets ${SIGNUP} credits with no card. After that it is paid, through a monthly plan from ${FROM_PRICE} a month, because the agent, the models, and the cloud machines all cost money to run.`,
      },
      {
        question: 'Do unused credits roll over?',
        answer:
          'Yes. Unused credits carry over from month to month, and if you cancel, the credits already on your balance stay.',
      },
      {
        question: 'Can I buy credits without a subscription?',
        answer: `No. Credit packs are sold only to accounts with an active plan. Beyond the ${SIGNUP} starting credits, a plan is the way to add credits.`,
      },
      {
        question: 'How much does an AI video cost in Moody?',
        answer:
          'It depends on the model, the length, and the resolution: fal prices video by the second or by tokens, and Moody charges that plus a margin. The approval before each video shows the model and an estimate in credits, so you know before it runs. A 480p draft costs less than a full 1080p shot of the same length. The [AI video generator](/ai-video-generator/) page covers making the shots.',
      },
      {
        question: 'What happens when I run out of credits?',
        answer:
          'Running machines stop and save their work into the project, and new paid steps are refused until you top up or your plan renews. Your projects, library, and files stay.',
      },
      {
        question: 'Is GPU time included in a plan?',
        answer:
          'Plans add credits, and GPU time is paid from them by the minute at the tier’s rate, so your credits go to whatever mix of machines, generation, and agent work your projects need.',
      },
    ],
    related: [
      'creative-ai',
      'models',
      'ai-creative-studio',
      'about',
      'cloud-workstation',
      'blender-render-farm',
      'ai-video-generator',
      'vagon-alternative',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'about',
    cluster: 'hub',
    keyword: 'what is moody ai',
    title: 'What Is Moody AI? The AI Creative Studio, Explained',
    description:
      'What Moody AI is, in plain words: an AI creative studio whose agent makes films, images, music, 3D, and games in real apps. Its apps, models, prices, and start.',
    eyebrow: 'About Moody',
    h1: 'What is Moody AI?',
    lede: 'Moody, also called Moody AI, is an AI creative studio that runs in the browser at moody.tools. You describe what you want to make, and Moody’s agent plans it with you, generates the images, video, music, and voices it needs, and builds the work in real creative software, such as Blender, Unreal Engine, and FilmCraft, running on cloud GPUs or in your tab.',
    start: {
      discipline: 'animation',
      format: 'Short',
      placeholder: 'A one-minute animated short about a cat who learns to fly a kite',
      examples: [
        'A one-minute animated short about a cat who learns to fly a kite',
        'A looping 3D scene of a tiny island with a lighthouse, for my channel’s intro',
        'A two-minute cartoon for kids about brushing teeth, with a song they can sing along to',
      ],
    },
    apps: ['filmcraft', 'blender', 'unreal', 'cutroom', 'photocraft', 'soundcraft', 'threejs', 'cadcraft', 'vectorcraft', 'lightcraft', 'hyperframes', 'nuke'],
    sections: [
      {
        heading: 'Moody in one paragraph',
        paragraphs: [
          'Moody is a creative studio built around an AI agent. A project starts from a sentence, a script, or references. The agent writes a plan, builds a library of the project’s characters, places, and props with reference images the person approves, generates shots, music, and speech through fal, and opens creative apps on cloud machines that stream to the browser, working in them through their own commands while the person watches and decides. Every app of a project shares one project folder, the person can take the controls at any time, and the files stay with the project.',
          'It is made for people who want a finished creative piece and the files behind it: filmmakers, video and social creators, 3D artists, game makers, architects, designers, photographers, and musicians. Nothing is installed: Moody runs in a current Chrome, Edge, Firefox, or Safari, and the heavy work happens on cloud machines.',
        ],
      },
      {
        heading: 'What Moody AI does',
        paragraphs: ['Moody covers the work of a small production studio. The [creative AI](/creative-ai/) page explains the approach; these pages go into each kind of work:'],
        bullets: [
          'Films, commercials, music videos, and social video: script, cast, shots, edit, music, and voice. See the [AI film maker](/ai-film-maker/).',
          'Images and art: reference sheets, concept art, key art, posters, and retouching. See the [AI image generator](/ai-image-generator/).',
          'Music and sound: songs, instrumentals, sound effects, and voices, arranged in an audio workstation. See the [AI music generator](/ai-music-generator/).',
          '3D: modeling, lighting, animation, and rendering in Blender on a cloud GPU. See [Blender online](/blender-online/).',
          'Games: a playable Three.js game in the browser, or an Unreal Engine project that can be published to the web as a link anyone can play. See the [AI game maker](/ai-game-maker/).',
          'Architecture and product design: plans in CADCraft, models and renders in Blender. See [AI CAD](/ai-cad/).',
          'Design and photography: logos and identities, packaging, posters, and photo development. See the [AI logo generator](/ai-logo-generator/).',
        ],
      },
      {
        heading: 'The apps Moody runs',
        paragraphs: [
          `These are the apps Moody runs today: ${liveApps.length} open to every account, and ${allOf.format(TEAM_APPS.map((app) => app.name))} to team accounts only. ${TAB_APPS} can also run inside the browser tab with no machine, and the Three.js game always plays there; the rest run on cloud machines and stream to the tab. ${OPEN_SOURCE_APPS} are open-source software. Blender, Unreal Engine, Three.js, Nuke, and HyperFrames are made by others and named here as what they are; Moody is not affiliated with their makers.`,
        ],
        bullets: [
          ...liveApps.map(appLine),
          ...TEAM_APPS.map((app) => `${appLine(app)} Open to team accounts only.`),
        ],
      },
      {
        heading: 'Generation and language models',
        paragraphs: [
          'Generation runs on fal. Video: ByteDance Seedance 2.5 in standard, fast, and draft presets, 480p to 1080p, clips of 4 to 14 seconds or up to 30 on fast, guided by up to 30 references. Images: Google Nano Banana Pro, with up to 14 reference images, and ByteDance Seedream 5.5, with up to 10. Music: MiniMax Music 3, songs or instrumentals up to five minutes. Sound effects: ElevenLabs Sound Effects v3, half a second to 30 seconds. Speech: Google Gemini 3.8 Flash TTS, thirty voices with direction for the delivery. The agent can also run any other endpoint in fal’s catalog. The [models page](/models/) has the detail.',
          `The agent runs on a language model the person chooses: ${DEFAULT_MODEL} by default, another Claude model from Anthropic (${OTHER_CLAUDE_MODELS}), or a model from another lab through OpenRouter, such as ${allOf.format(OTHER_MODELS.slice(0, 3).map(modelName))}.`,
        ],
      },
      {
        heading: 'Moody AI pricing in brief',
        paragraphs: [
          `Every account starts with ${SIGNUP} free credits and no card. One credit is worth ${CREDIT_VALUE}. Monthly plans: ${PLANS}. On a plan, a credit pack adds ${PACKS}. Credits pay for the agent, for generation, and for cloud machines by the minute, and a machine stops after ${IDLE_SHUTDOWN_MINUTES} minutes without activity. Unused credits carry over. The [pricing page](/pricing/) has the rest.`,
        ],
      },
      {
        heading: 'Moody AI at a glance',
        paragraphs: ['The facts most often asked about Moody, in one list:'],
        bullets: [
          'Name: Moody, also written Moody AI. Website: moody.tools.',
          'What it is: an [AI creative studio](/ai-creative-studio/) with an [AI creative agent](/ai-creative-agent/) that works in real creative apps.',
          `Disciplines: ${catalog.disciplines.length}, namely ${DISCIPLINES}.`,
          'Where it runs: in a web browser; the apps run on cloud machines or inside the tab.',
          `Cloud machines: ${catalog.tiers.length} tiers, from software rendering to ${GPUS} GPUs, in ${REGIONS}.`,
          'Connections: GitHub for a project’s repository, Discord for posting work, an Epic account for Unreal Engine, and an MCP endpoint for outside agents.',
          `Price: free to start with ${SIGNUP} credits; plans from ${FROM_PRICE} a month.`,
        ],
      },
    ],
    steps: [
      { title: 'Open moody.tools', body: 'Sign up and get the starting credits; no card is needed.' },
      {
        title: 'Describe your first project',
        body: 'Type what you want to make in the prompt box, or pick a discipline, and attach anything you already have.',
      },
      {
        title: 'Work with the agent',
        body: 'Answer its questions, approve the plan and the references, and watch the apps it opens.',
      },
      {
        title: 'Export and keep it',
        body: 'Download the result and its files, or link GitHub to keep the project in a repository.',
      },
    ],
    faq: [
      {
        question: 'Is Moody AI free?',
        answer: `It is free to start, with ${SIGNUP} credits for a new account and no card. Continued use is paid in credits, through a monthly plan.`,
      },
      {
        question: 'Is Moody a video generator?',
        answer:
          'It includes one, and it is more than that. Moody generates video, images, music, and speech, and its agent also works in creative apps such as Blender, FilmCraft, and Unreal Engine, so a project ends as a finished piece with its files, not only as clips.',
      },
      {
        question: 'What does Moody run on?',
        answer: `Your browser. The creative apps run on cloud machines, from a tier with no GPU to ${GPUS} GPUs, and stream to your tab, or run inside the tab itself for some apps. Nothing is installed on your computer.`,
      },
      {
        question: 'Does Moody have an API?',
        answer:
          'Moody has an MCP endpoint, which lets Claude or another MCP client start sessions of Moody’s apps, run Python in a session’s Blender, and take screenshots, with an API key you make in the studio. See [Blender MCP](/blender-mcp/).',
      },
      {
        question: 'How does Moody compare with other AI video tools?',
        answer:
          'Many AI video tools are built around generating clips. Moody generates clips too, and adds an agent that plans the project and finishes it in creative apps, with a library that keeps characters consistent. The [Moody vs. Runway](/moody-vs-runway/) and [LTX Studio alternative](/ltx-studio-alternative/) pages compare them in detail.',
      },
    ],
    related: [
      'creative-ai',
      'ai-creative-agent',
      'ai-creative-studio',
      'models',
      'pricing',
      'ai-film-maker',
      'blender-online',
      'ai-game-maker',
    ],
    updated: '2026-12-09',
  },
];
