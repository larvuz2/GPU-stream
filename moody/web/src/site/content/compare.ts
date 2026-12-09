/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Comparisons: how Moody differs from other AI video and cloud workstation tools, stated from their own published pages.
 *
 * Every statement about another product is taken from that product's own public pages as they
 * read on the date in the copy, and links to the page it came from, so a reader can check it and a
 * change on their side is one link away. A competitor's price appears only with that date. Moody's
 * own figures (starting credits, plans, machine tiers, the idle shutdown) are read from the catalog
 * here, never typed, so the pages cannot drift from the product.
 * @module
 */
import { catalog, IDLE_SHUTDOWN_MINUTES } from '../../lib/catalog';
import { creditCount, price, usd } from '../../lib/format';
import type { ContentPage } from '../types';

/** A list joined as a sentence writes one, with the serial comma ("a, b, and c"). */
const LIST = new Intl.ListFormat('en-US', { type: 'conjunction' });

/** The credits a new account starts with ("500"). */
const STARTING_CREDITS = creditCount(catalog.signup_credits);

/** The monthly plans as a sentence's list ("Lite at $20 a month for 2,000 credits, ..."). */
const PLANS = LIST.format(
  catalog.plans.map((plan) => `${plan.name} at ${usd(plan.usd)} a month for ${creditCount(plan.credits)} credits`),
);

/** The machine tiers as a sentence's list ("Starter (CPU only), Studio (NVIDIA T4, 16 GB), ..."). */
const TIERS = LIST.format(
  catalog.tiers.map((tier) =>
    tier.gpu === null ? `${tier.name} (CPU only)` : `${tier.name} (NVIDIA ${tier.gpu}, ${tier.vram_gb} GB)`,
  ),
);

/** How many disciplines a project can start in. */
const DISCIPLINES = catalog.disciplines.length;

/** What one credit is worth ("$0.01"). */
const CREDIT_VALUE = price(catalog.credit_usd);

/** The day the competitors' pages were read for this copy, as the copy dates their facts. */
const READ_ON = 'December 9, 2026';

/** The cluster's pages, in the order its hub and the footer list them. */
export const comparePages: readonly ContentPage[] = [
  {
    slug: 'moody-vs-runway',
    cluster: 'compare',
    keyword: 'moody vs runway',
    title: 'Moody vs Runway: Agent Studio or AI Video Suite? | Moody AI',
    description:
      'Moody vs Runway, compared from each one’s own pages: an AI video suite of models and tools, or an agent that makes the work inside full creative apps.',
    eyebrow: 'Comparison',
    h1: 'Moody vs Runway: an AI video suite, or an agent in real creative apps',
    lede: '[Runway](https://runway.com/) is a cloud creative platform for generating and editing video, images, and audio with its own models and other labs’, with an agent, an API, and phone apps beside it. Moody is an AI creative studio where an agent plans a project with you and makes it inside full creative apps on a cloud GPU, such as Blender, Unreal Engine, and a film editor, generating images, video, music, and voices as it goes.',
    start: {
      discipline: 'media',
      placeholder: 'A 90-second short film about a lighthouse keeper who starts receiving letters from the sea',
      examples: [
        'A 30-second commercial for a ceramic pour-over coffee set, warm morning light, ending on the logo',
        'A two-minute animated short about a fox who runs a night bus through a snowy forest',
        'A music video for my synth-pop track: neon city at night, one dancer, slow push-ins',
        'A vertical show pilot in five one-minute episodes about roommates who run a ghost-tour business',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'blender', 'unreal', 'photocraft', 'soundcraft'],
    sections: [
      {
        heading: 'What Runway is built for',
        paragraphs: [
          'On [its homepage](https://runway.com/), Runway AI, Inc. describes Runway Creative as an all-in-one, cloud-based creative platform for generating and editing video, images, and audio in one workspace, for individuals and teams. The same page lists two more platforms on the same models: Runway Dev, an API platform for developers, and Runway Robotics. Runway also offers iPhone and Android apps, a ChatGPT plugin, and [an MCP server](https://runway.com/mcp) that brings Runway into Claude, ChatGPT, Cursor, and other agents.',
          'Runway makes its own models. Its homepage names Gen-4.5 for video generation, Aleph 2.0 for video modification, Ruby for SDR-to-HDR grading, and Act-Two for motion capture, and [its product page](https://runway.com/product) lists other labs’ models beside them, such as Seedance 2.5, Kling 3.0, and Nano Banana Pro. Its [AI video editor](https://runway.com/product/ai-video-editor) changes what is inside footage you already have, such as the backdrop, the lighting, or a product, in sequences of up to 30 seconds at 1080p.',
          'Runway has an agent too. [Its Agent page](https://runway.com/product/agent) presents it as a way to make marketing in one conversation, from a single ad to a full campaign of commercials, video ads, product videos, social posts, and image ads, with a plan you review before anything generates, and it says there is no editing software to learn.',
        ],
      },
      {
        heading: 'What Moody is built for',
        paragraphs: [
          'Moody is an AI creative studio. You describe what you want to make, and its agent plans it with you, builds a library of the characters, places, and props with reference images you approve, then opens real creative software on a cloud GPU and works there while you watch the stream in your browser tab. You can steer it in words or take the mouse and keyboard at any moment, and it asks you at every decision that is yours, such as the story, the cut, or the color.',
          `A project can be in any of Moody’s ${DISCIPLINES} disciplines, from film to games, architecture, music, and design, and all its apps open the same project folder, so a film cut in the editor can become a poster in PhotoCraft. [What Moody is](/creative-ai/) has the whole picture; its apps today are these:`,
        ],
        bullets: [
          'Blender, where the agent models, lights, animates, and renders by Python script in the window you watch.',
          'Unreal Engine, for real-time worlds, under your own Epic account.',
          'FilmCraft, a full non-linear editor for the cut, the grade, and the mix, and the Cut Room, where the agent assembles takes by command.',
          'PhotoCraft for stills, SoundCraft for music, and CADCraft, VectorCraft, and LightCraft for drawings, vectors, and photos.',
          'Nuke, for compositing, on the team plan with your own Foundry license.',
        ],
      },
      {
        heading: 'AI video, image, and audio models in each',
        paragraphs: [
          'The two overlap more than their names suggest. Moody’s agent generates video with ByteDance’s Seedance 2.5 from up to 30 reference images, in clips of 4 to 14 seconds (up to 30 on its fast model) at up to 1080p; images with Google’s Nano Banana Pro or ByteDance’s Seedream 5.5; music with MiniMax Music 3; sound effects with ElevenLabs; and voices with Google’s Gemini 3.8 Flash TTS. It can also call other endpoints in fal’s model catalog. The [models page](/models/) lists them.',
          'Runway’s [pricing page](https://runway.com/pricing) prices Gen-4.5, Aleph 2.0, Kling 4.0, Gen-4 Image, Nano Banana Pro, Lyria 3, and text to speech, among others. Both lists change, so if one model decides it for you, check each service’s current list.',
        ],
      },
      {
        heading: 'When Runway is the better choice',
        paragraphs: ['Choose Runway when one of these is the job:'],
        bullets: [
          'You want Runway’s own models, such as Gen-4.5, or Aleph 2.0 to change the lighting, the backdrop, or a product inside footage you already shot. Moody’s presets are other companies’ models.',
          'You edit in Premiere Pro, After Effects, or DaVinci Resolve and want generation on your own timeline: Runway’s free [plugin](https://runway.com/plugins) puts its models in a panel inside those apps.',
          'You want to create from a phone, with Runway’s iPhone and Android apps.',
          'You run paid social campaigns: Runway Ads, which [Runway’s homepage](https://runway.com/) says is on every paid plan, connects Meta, Google, and TikTok, generates variants of your top ads, and publishes the ones your team approves.',
          'You are building a product of your own on a media-generation API, which is what Runway Dev is for.',
        ],
      },
      {
        heading: 'When Moody is the better choice',
        paragraphs: ['Moody is made for work where the generated clip is one part of a larger piece:'],
        bullets: [
          'The work needs a full app and not only a clip: a Blender scene at real size, an Unreal Engine level, a 3D model exported as GLB, FBX, or USD, or a ProRes master from a non-linear editor.',
          'One project crosses disciplines, such as a [short film](/ai-film-maker/) with its score, its poster, and a playable world, and you want one agent and one folder for all of it.',
          'You want to be asked before money is spent: the agent says what a generation or a machine will cost before it runs it, asks once with the total for a batch, and keeps a running total against the budget you set.',
          'You want to work by hand as well: every app streams to your tab, and you can take the controls beside the agent.',
          'You want the files: with GitHub connected, the agent also commits the script, the library, and the shot list to the project’s own repository as it works.',
        ],
      },
      {
        heading: 'Pricing and free credits compared',
        paragraphs: [
          `Moody bills in credits, ${CREDIT_VALUE} each, from one balance that pays for the agent’s work, its generations, and the cloud machines its apps run on, by the minute while they run. A new account starts with ${STARTING_CREDITS} free credits and no card, and after that the monthly plans are ${PLANS}. Unused credits carry over, and on a plan you can top up at any time. An app idle for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down. [Moody’s pricing](/pricing/) has the details.`,
          `Runway also bills in credits. As listed on [its pricing page](https://runway.com/pricing) on ${READ_ON}, its Free plan gives 125 one-time credits, and its paid plans are Standard at $15 a month ($12 a month billed yearly) with 625 credits a month, Pro at $35 ($28) with 2,250, and Max at $95 ($76) with 9,500; Gen-4.5 uses 12 credits per second of video, and monthly credits roll over only on Max, for one month. The two services’ credits are different units, so compare what your project would use rather than the counts.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the piece',
        body: 'Type what you want to make in the prompt box, or paste a script or a brief you already have. Pick the kind of video, or let the agent ask.',
      },
      {
        title: 'Approve the plan and the library',
        body: 'The agent writes the plan with you and generates a reference image of each character, place, and prop for you to approve before any shot is made.',
      },
      {
        title: 'Watch the apps work',
        body: 'When the work needs an app, the agent names the machine and its price, and on your yes the app starts on a cloud GPU and streams to your tab, where you can steer or take over.',
      },
      {
        title: 'Decide and export',
        body: 'You make every call that is yours, from the takes to the final cut, then export the piece and keep every file of the project.',
      },
    ],
    faq: [
      {
        question: 'Is Moody a Runway alternative?',
        answer:
          'For some jobs. If you want to generate and edit clips with Runway’s own models, Runway is the direct route. If you want an agent to make a whole piece in full creative apps, from a film cut and graded in a non-linear editor to a Blender scene or an Unreal Engine world, Moody is built for that. The [AI video generator](/ai-video-generator/) page shows the generation side of Moody on its own.',
      },
      {
        question: 'Does Runway have an AI agent?',
        answer:
          'Yes. [Runway’s Agent page](https://runway.com/product/agent) describes an agent that plans and generates marketing, from a single ad to a campaign, choosing among models such as Gen-4.5, Aleph 2.0, Seedance 2.5, and Nano Banana Pro. Moody’s agent generates too, and it also opens and works in desktop creative software, such as Blender and a film editor, on a cloud GPU you can watch.',
      },
      {
        question: 'Is there a free plan for Moody or Runway?',
        answer: `Both let you start without paying. Moody gives every new account ${STARTING_CREDITS} free credits to start, with no card. Runway’s [pricing page](https://runway.com/pricing) listed a Free plan with 125 one-time credits on ${READ_ON}.`,
      },
      {
        question: 'Can I bring clips I made elsewhere into Moody?',
        answer:
          'Yes. You can attach footage, images, and other files to a message or add them in the project’s Library panel, and the agent can cut them in the Cut Room or FilmCraft beside what it generates. Check the terms of the tool that made a clip for how you may use it.',
      },
      {
        question: 'Is Moody affiliated with Runway?',
        answer: `No. Runway is a trademark of Runway AI, Inc., and Moody is not affiliated with it. Everything this page says about Runway comes from Runway’s own public pages, read on ${READ_ON}; check them for the current details.`,
      },
    ],
    related: ['ltx-studio-alternative', 'vagon-alternative', 'ai-video-generator', 'ai-film-maker', 'creative-ai', 'pricing'],
    updated: '2026-12-09',
  },
  {
    slug: 'vagon-alternative',
    cluster: 'compare',
    keyword: 'vagon alternative',
    title: 'Vagon Alternative for Blender and Creative Apps | Moody AI',
    description:
      'Looking for a Vagon alternative? Vagon rents you a Windows cloud computer; Moody gives you an agent that works in Blender and other apps on a cloud GPU.',
    eyebrow: 'Comparison',
    h1: 'A Vagon alternative for Blender and creative apps, with the agent built in',
    lede: '[Vagon](https://vagon.io/cloud-computer) rents you a Windows cloud computer with an NVIDIA GPU that you open in a browser and set up as you like. Moody is a different kind of cloud workstation: you describe the project, and its built-in agent opens Blender, Unreal Engine, or a film editor on a cloud GPU, streams it to your tab, and does the work with you, generating images, video, and sound as it goes.',
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'A mid-century lounge chair at real size, walnut and green wool, rendered on a studio backdrop',
      examples: [
        'Model a ceramic table lamp 45 cm tall with a linen shade and render three studio angles',
        'Build a low-poly treasure chest for a game and export it as GLB with baked textures',
        'Make a 10-second turntable of a sneaker on a white sweep with soft shadows',
        'Repair this STL of a phone stand so it prints cleanly and give me the fixed file',
      ],
    },
    apps: ['blender', 'unreal', 'nuke', 'filmcraft', 'photocraft', 'cadcraft'],
    sections: [
      {
        heading: 'What Vagon is: a cloud computer in your browser',
        paragraphs: [
          '[Vagon’s Cloud Computer page](https://vagon.io/cloud-computer) describes it as a Windows cloud computer with NVIDIA GPUs that you open in a browser and pay for by the minute. You choose apps to preinstall from [a library of 149](https://vagon.io/cloud-computer/features/preinstalled-apps), or install any other application yourself, as on your own PC, and you can switch to a more or less powerful machine while your files stay the same. Vagon says it runs in any modern browser, on iPads, tablets, and phones, and in desktop apps for macOS and Windows.',
          'Vagon, Inc. also offers, on [its homepage](https://vagon.io/), Teams workspaces whose computers a company manages in one place, Streams for publishing an app or a 3D experience, including Unreal Engine and Unity projects, to any browser, and Virtual, a virtual desktop platform for organizations.',
          'Vagon has an answer for AI agents as well. Its [AI agents page](https://vagon.io/ai-agents) describes running Claude Code, Codex, or OpenCode on the same computer as Blender, Premiere Pro, or Unreal Engine: you install the agent, register each app’s MCP server, and watch the desktop in your browser.',
        ],
      },
      {
        heading: 'What Moody is: an AI creative studio on cloud GPUs',
        paragraphs: [
          `Moody starts from the work, not the computer. You open a project in one of its ${DISCIPLINES} disciplines and describe what you want; the agent writes the plan with you, keeps a library of the project’s references, and starts the apps the job needs, each on a cloud machine that streams to your tab. You watch, steer in words, or take the mouse and keyboard. A [cloud workstation](/cloud-workstation/) in Moody is part of a project, not a desktop you maintain.`,
        ],
        bullets: [
          'Blender: the agent models, lights, animates, and renders by Python script in the window you watch, shows a quick glimpse before any full render, and exports STL, GLB, OBJ, FBX, or USD. More on [Blender online](/blender-online/).',
          'Unreal Engine: real-time worlds with Blender beside it, under your own Epic account, which you sign in to, or make, on the machine.',
          'Nuke: node-based compositing, on the team plan with your own Foundry license.',
          'FilmCraft and the Cut Room for editing, PhotoCraft for stills, SoundCraft for music, and CADCraft, VectorCraft, and LightCraft for drawings, vectors, and photos.',
          'Generation in the same conversation: images from Google’s Nano Banana Pro or ByteDance’s Seedream 5.5, video from ByteDance’s Seedance 2.5, music from MiniMax Music 3, sound effects from ElevenLabs, and voices from Google’s Gemini 3.8 Flash TTS.',
        ],
      },
      {
        heading: 'Cloud GPU machines and your files',
        paragraphs: [
          `Moody’s machines come in tiers: ${TIERS}. The agent picks the smallest that does the task, since editing, drafting, and audio need no GPU while renders and Unreal Engine do. Before an app starts, it tells you the tier, its price in credits a minute, and its estimate for the job, and the app starts when you approve.`,
          `Every app of a project opens the same project folder, so they work on the same files, and the project keeps them when the machines stop. A machine idle for ${IDLE_SHUTDOWN_MINUTES} minutes shuts itself down, so a forgotten tab does not run all night. FilmCraft, CADCraft, VectorCraft, and LightCraft can also run inside your browser tab with no cloud machine at all.`,
          'Vagon’s [pricing page](https://vagon.io/cloud-computer/pricing) lists more machine sizes, from CPU-only computers to NVIDIA T4 and A10G GPUs, up to four GPUs, 48 CPU cores, and 192 GB of memory in one computer, at Windows rates that vary by region.',
        ],
      },
      {
        heading: 'When Vagon is the better choice',
        paragraphs: ['Choose Vagon when you need one of these:'],
        bullets: [
          'Software Moody does not run, such as Premiere Pro, After Effects, SolidWorks, or Rhino, all named on Vagon’s pages: Vagon gives you a whole Windows computer, with apps it can preinstall and room to install anything else.',
          'A desktop of your own that keeps its setup, its tools, and its files from one session to the next.',
          'The largest machines, with four GPUs or dozens of CPU cores in one computer.',
          'Access from an iPad, a tablet, or a phone, all of which Vagon lists among the devices it runs on, or Vagon Streams to put your own Unreal Engine or Unity experience in visitors’ browsers.',
          'Your own coding agent, such as Claude Code or Codex, run as you configure it, with the MCP servers you choose, next to your apps.',
          'Computers for a team, managed with templates, permissions, and usage plans.',
        ],
      },
      {
        heading: 'When Moody is the better choice',
        paragraphs: ['Moody is built for the case where you would rather direct the work than set up the machine:'],
        bullets: [
          'You want the agent included and already connected: it drives Blender, the editors, and Unreal Engine, keeps a plan and a library, and asks you at each decision that is yours.',
          'The project needs generated material as well as apps: reference images, video shots, music, sound effects, and voices come from the same conversation and join the project’s library, where its apps can use them.',
          'You work across disciplines, so a film, its poster, its score, and a 3D set can live in one project.',
          'You want nothing to install or configure, with one credit balance for the agent, its generations, and the machines, and free credits to start.',
        ],
      },
      {
        heading: 'Pricing: a cloud PC by the minute, or credits',
        paragraphs: [
          `As listed on [Vagon’s pricing page](https://vagon.io/cloud-computer/pricing) on ${READ_ON}, a cloud computer starts with a $0.99 trial (one hour on the Planet performance, an NVIDIA T4, plus seven days of storage). After that it is billed by the minute, at Windows rates from $0.25 an hour for the smallest CPU-only machine and $0.99 an hour for Planet, and its disk is kept for a $7.99 monthly storage fee for 75 GB. Rates vary by region, and data sent out past 10 GB a month is charged.`,
          `Moody bills in credits, ${CREDIT_VALUE} each. A new account starts with ${STARTING_CREDITS} free credits and no card, and the monthly plans are ${PLANS}. One balance pays for the agent, what it generates, and the machines, which are charged by the minute while they run, and unused credits carry over. [Moody’s pricing](/pricing/) has the details.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Start a project',
        body: 'Describe the object, scene, or film you want, or attach a model, a drawing, or a reference image.',
      },
      {
        title: 'Agree on the plan',
        body: 'The agent proposes how it will build it, asks what it needs to know, such as the real size or the look, and says what will cost credits.',
      },
      {
        title: 'Let Blender open',
        body: 'On your approval Blender starts on a cloud machine and streams to your tab; the agent builds the scene by script and shows you a quick glimpse before any full render.',
      },
      {
        title: 'Review and export',
        body: 'Approve the full render or ask for changes, take the controls whenever you like, and download the files from the project.',
      },
    ],
    faq: [
      {
        question: 'Is Moody a Vagon alternative for Blender?',
        answer:
          'Yes, if what you want is Blender on a cloud GPU in a browser tab with an agent that works in it. Moody starts Blender for a project with nothing to install, and its agent drives it by script while you watch or take over. If you want a full Windows desktop where you install and run Blender among other apps yourself, Vagon offers that.',
      },
      {
        question: 'Can I install any app on Moody, like on a cloud PC?',
        answer:
          'No. Moody runs the apps in its catalog, prepared for its agent to drive: Blender, Unreal Engine, Nuke on the team plan with your own Foundry license, and Moody’s own editors and design apps. A general-purpose cloud PC such as Vagon’s lets you install other software.',
      },
      {
        question: 'Does Vagon include an AI agent?',
        answer:
          'Vagon provides the computer for one. Its [AI agents page](https://vagon.io/ai-agents) describes installing Claude Code, Codex, or OpenCode on your Vagon computer and connecting it to your apps through their MCP servers. In Moody the agent is part of the product: it is already connected to the apps, and it plans, generates, and asks you along the way. See [creative AI](/creative-ai/) for how it works.',
      },
      {
        question: 'Can I try Moody for free?',
        answer: `Yes, with free credits to start: a new account gets ${STARTING_CREDITS} credits and no card is needed. Apps that run in your own tab, such as FilmCraft and CADCraft, use no machine time at all.`,
      },
      {
        question: 'Can I connect my own Claude to Moody?',
        answer:
          'Yes. You can add your own Anthropic key in Settings, so Anthropic bills you for Claude and credits pay for the rest, and an API key made in Settings connects Claude to Moody’s MCP endpoint, where it can start sessions and run Python in the session’s Blender.',
      },
      {
        question: 'Is Moody affiliated with Vagon?',
        answer: `No. Vagon is a trademark of Vagon, Inc., and Moody is not affiliated with it. What this page says about Vagon comes from Vagon’s own public pages, read on ${READ_ON}; check them for the current details.`,
      },
    ],
    related: ['moody-vs-runway', 'ltx-studio-alternative', 'cloud-workstation', 'blender-online', 'creative-ai', 'pricing'],
    updated: '2026-12-09',
  },
  {
    slug: 'ltx-studio-alternative',
    cluster: 'compare',
    keyword: 'ltx studio alternative',
    title: 'LTX Studio Alternative for AI Film Production | Moody AI',
    description:
      'An LTX Studio alternative for AI film: an agent writes, designs, and generates the film with you, then cuts, grades, and mixes it in full editing apps.',
    eyebrow: 'Comparison',
    h1: 'An LTX Studio alternative that carries the film from script to final cut',
    lede: '[LTX Studio](https://ltx.io/studio) is a web-based AI video studio where you go from a script or a concept to storyboards, generated shots, and an edit in one workspace. Moody is an AI creative studio where an agent writes, designs, and generates the film with you, then cuts, colors, and mixes it in full editing software on a cloud GPU, beside any 3D, music, or design work the project needs.',
    start: {
      discipline: 'media',
      format: 'Film & TV',
      placeholder: 'A five-minute short about two sisters restoring their late father’s fishing boat',
      examples: [
        'Here is my script for a 10-page sci-fi short: break it down, design the cast, and storyboard it',
        'A three-minute noir about a jazz pianist who witnesses a theft between sets, black and white',
        'A trailer for my fantasy novel: a desert city, a girl who can hear sand, and a storm coming',
        'A one-minute animated short in a paper-cutout style about a lost umbrella finding its owner',
      ],
    },
    apps: ['cutroom', 'filmcraft', 'photocraft', 'soundcraft', 'blender'],
    sections: [
      {
        heading: 'What LTX Studio is built for',
        paragraphs: [
          '[LTX Studio’s page](https://ltx.io/studio) calls it an all-in-one creative studio for AI video production, built for creative teams, marketers, and filmmakers, under the line “Write it. Board it. Cut it.” You can start from a script, which it turns into scenes and storyboards, or from a concept, an image, or a video. It keeps characters, objects, and locations consistent as Elements, gives you camera, keyframe, and reference controls over each shot, and includes a dynamic storyboard, a timeline editor, and sound design. It runs in a desktop browser with nothing to download, and its FAQ says it is not available on mobile.',
          '[Its storyboard generator page](https://ltx.io/studio/platform/ai-storyboard-generator) adds that characters and objects are extracted from your script automatically, that a team’s edits update across the storyboard in real time, and that a storyboard exports as an animated MP4 or as a designed PDF pitch deck.',
          'LTX Studio comes from Lightricks, whose name is on [its terms of service](https://static.lightricks.com/legal/ltxstudio-terms-of-use.pdf). The [LTX homepage](https://ltx.io/) presents LTX’s video models as open-weight models you can run and fine-tune yourself, and [LTX Desktop](https://ltx.io/ltx-desktop) is a free, open-source editor that generates video locally on supported hardware.',
        ],
      },
      {
        heading: 'How Moody makes an AI film',
        paragraphs: [
          'Moody works as a production with you as the director. The agent first asks about the story, the main characters, and the art style, then the length, the audience, and the budget. It writes the logline, the beats, and the script with you, or takes in a script you bring, and proposes two or three visual directions as style frames before you settle on one.',
          'Then it builds the film’s library: every main character, place, prop, and logo as a tagged entry with a reference image you approve. Before any full shot it tests the look in motion, a few seconds of each main character and place at the lowest resolution, and asks whether it holds. The shot list follows the locked script, with each shot’s references, length, resolution, and cost, and the shots are generated with ByteDance’s Seedance 2.5 from those references, with sound effects, ambience, and lip-synced lines generated along with the picture.',
          'The edit happens in apps. The agent assembles the chosen takes in the Cut Room, shows you a short glimpse of each cut, changes it on your notes, and renders the full film on your yes. FilmCraft, a full non-linear editor, takes what needs a timeline: a grade, picture laid over picture, a mix on tracks, titles, and a ProRes master. Music comes from MiniMax Music 3 or a score made to the cut in SoundCraft, voices from Google’s Gemini 3.8 Flash TTS, and the poster from PhotoCraft. The [AI film maker](/ai-film-maker/) page follows the whole path.',
        ],
      },
      {
        heading: 'Storyboards, scripts, and shot lists',
        paragraphs: [
          'If the storyboard itself is the deliverable, LTX Studio is built around it, with an animated storyboard and a pitch deck to export for a client. In Moody the board is a working step on the way to the film: the agent breaks the script down, can lay the frames out for you to put in order, and keeps the shot list that the shots are then generated from. For boards on their own, see the [AI storyboard generator](/ai-storyboard-generator/) page.',
          'Each generated clip runs 4 to 14 seconds (up to 30 on the fast model) at 480p to 1080p, guided by up to 30 reference images, so a longer film is many shots cut together, which is why the library and the shot list come first.',
        ],
      },
      {
        heading: 'When LTX Studio is the better choice',
        paragraphs: ['Choose LTX Studio when one of these is the job:'],
        bullets: [
          'Your goal is a storyboard, an animatic, or a pitch deck for a team or a client to review, with exports made for that.',
          'Several people need to work in the same storyboard at once: LTX Studio describes real-time collaboration, and its [pricing page](https://ltx.io/studio/pricing) lists project collaborators by plan.',
          'You want LTX’s own video models, such as LTX-2.5, which its pricing page lists beside Veo 3.1, Kling 3.0 Pro, Seedance 2.0, Nano Banana Pro, and FLUX.2 Pro.',
          'You want to generate on your own hardware with no per-generation fee, which LTX Desktop does locally as open-source software.',
        ],
      },
      {
        heading: 'When Moody is the better choice',
        paragraphs: ['Moody suits a film that has to be finished, not only boarded:'],
        bullets: [
          'You want an agent to carry the whole film, from the first question to the final cut, and to ask you only the decisions that are yours.',
          'The film needs a finish in a full editor: a grade, a mix on tracks, titles and captions, or a ProRes master.',
          'The project reaches beyond video: a 3D set built in Blender, a world in Unreal Engine, a score, a poster, or a VFX comp in Nuke, on the team plan with your own Foundry license.',
          'You want to know the cost first: the shot list prices every shot, the agent asks once with the total before a batch, and it warns you as the spend nears your budget.',
        ],
      },
      {
        heading: 'Pricing and free plans',
        paragraphs: [
          `As listed on [LTX Studio’s pricing page](https://ltx.io/studio/pricing) on ${READ_ON}, its Free plan costs nothing and includes 800 one-time credits, its paid Lite, Standard, and Pro plans add credits each month, and Enterprise has custom billing and credit volumes. The page lists a personal-use license and a commercial-use license among its plan features, so check which plan your work needs.`,
          `Moody gives a new account ${STARTING_CREDITS} free credits with no card. Its monthly plans are ${PLANS}. One balance pays for the agent, every generation, and the machines apps run on by the minute, and unused credits carry over. Since the agent states a shot’s price before generating it, you can test at low resolution first and spend on full shots once the look holds. [Moody’s pricing](/pricing/) has the details.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the idea or the script',
        body: 'Start a Film & TV project and describe the story, or paste the script you have.',
      },
      {
        title: 'Settle the look and the cast',
        body: 'Pick a visual direction from the style frames, then approve a reference image for each character, place, and prop.',
      },
      {
        title: 'Lock the shot list',
        body: 'Review each shot’s references, length, resolution, and cost, see the look tested in motion, then generate the shots scene by scene and choose the takes.',
      },
      {
        title: 'Cut and finish',
        body: 'The agent assembles the cut in the Cut Room, changes it on your notes, finishes it in FilmCraft where it needs a grade or a mix, and renders the film on your yes.',
      },
    ],
    faq: [
      {
        question: 'Is there a free alternative to LTX Studio?',
        answer: `Moody starts you with free credits: a new account gets ${STARTING_CREDITS} credits with no card, and plans add credits each month after that. LTX Studio itself lists a free plan with 800 one-time credits, and [LTX Desktop](https://ltx.io/ltx-desktop) is free and open source if you have supported hardware to run it.`,
      },
      {
        question: 'Can Moody turn a script into a storyboard?',
        answer:
          'It turns a script into a breakdown, a library of approved reference images, and a shot list, and the agent can lay frames out for you to reorder before the shots are generated. If a designed pitch deck is the deliverable, LTX Studio’s storyboard tool exports one as a PDF.',
      },
      {
        question: 'Can AI make a whole film?',
        answer:
          'AI can write, design, generate, and cut a short film with you, but the choices that make it yours are still yours to make. In Moody the agent carries each stage and asks you at the story, the look, the takes, and the cut. Generated clips are short, so a longer film is many shots edited together; [AI filmmaking](/ai-filmmaking/) covers how that works.',
      },
      {
        question: 'Does Moody use LTX models?',
        answer:
          'Not among its presets. Moody’s agent generates video with ByteDance’s Seedance 2.5 and images with Google’s Nano Banana Pro or ByteDance’s Seedream 5.5, and it can call other endpoints in fal’s model catalog, which changes often, so ask the agent what it can reach for a given shot.',
      },
      {
        question: 'Is Moody affiliated with LTX or Lightricks?',
        answer: `No. LTX and LTX Studio are trademarks of Lightricks Ltd., and Moody is not affiliated with Lightricks. What this page says about LTX Studio comes from LTX’s own public pages, read on ${READ_ON}; check them for the current details.`,
      },
    ],
    related: [
      'moody-vs-runway',
      'vagon-alternative',
      'ai-storyboard-generator',
      'ai-film-maker',
      'ai-video-generator',
      'creative-ai',
      'pricing',
    ],
    updated: '2026-12-09',
  },
];
