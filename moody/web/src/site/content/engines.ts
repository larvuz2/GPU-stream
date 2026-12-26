/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The apps that run on a cloud GPU in a browser tab, and Blender driven by an AI agent.
 *
 * Every product figure on these pages is read from where the product keeps it: app versions,
 * machine sizes, regions, starting credits, plans, and top-ups from the catalog, the idle shutdown
 * from {@link IDLE_SHUTDOWN_MINUTES}, the MCP endpoint's tools from `lib/mcp.ts`, and a Three.js
 * game's shapes and limits from `moody/game.json`. A machine's price in credits an hour is not
 * among them: it is the control plane's live rate, which the studio shows before a machine starts,
 * so the pages say where to read it rather than a number that could drift from it.
 * @module
 */
import game from '../../../../game.json' with { type: 'json' };
import {
  brand,
  catalog,
  defaultTier,
  editorTier,
  findApp,
  IDLE_SHUTDOWN_MINUTES,
  liveApps,
  namedRegions,
  type CatalogApp,
  type Tier,
} from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import { MCP_TOOLS } from '../../lib/mcp';
import { unrealFork } from '../../lib/unreal';
import type { ContentPage } from '../types';

/** Joins names into prose with the serial comma: "A, B, and C". */
const and = new Intl.ListFormat('en-US', { type: 'conjunction' });

/** Joins choices into prose: "A, B, or C". */
const or = new Intl.ListFormat('en-US', { type: 'disjunction' });

/**
 * Looks up an app these pages are about.
 *
 * @param id The app's catalog identifier.
 * @returns The app.
 * @throws When the catalog no longer lists it, so a page cannot describe an app that is gone.
 */
function app(id: string): CatalogApp {
  const found = findApp(id);
  if (found === undefined) {
    throw new Error(`The catalog lists no app "${id}" for the engine pages.`);
  }
  return found;
}

/** Blender, as the catalog offers it. */
const BLENDER = app('blender');

/** Unreal Engine, as the catalog offers it. */
const UNREAL = app('unreal');

/** The size Unreal Engine builds on by default, without a GPU. */
const UNREAL_BUILDS = defaultTier(UNREAL, null);

/** The size the Unreal Editor opens on: the cheapest GPU size Unreal Engine fits. */
const UNREAL_EDITOR = editorTier(UNREAL, null);

/** The Three.js game, as the catalog offers it. */
const THREE = app('threejs');

/**
 * A machine size in a phrase, such as "Studio, an NVIDIA T4 with 16 GB of video memory, 4 CPU cores,
 * and 16 GB of memory".
 *
 * @param tier The size.
 * @returns The phrase.
 */
function machine(tier: Tier): string {
  return tier.gpu === null
    ? `${tier.name}, with no GPU, ${tier.cpu} CPU cores, and ${tier.memory_gb} GB of memory`
    : `${tier.name}, an NVIDIA ${tier.gpu} with ${tier.vram_gb} GB of video memory, ${tier.cpu} CPU cores, and ${tier.memory_gb} GB of memory`;
}

/**
 * A GPU size in a few words, such as "Studio (NVIDIA T4, 16 GB)".
 *
 * @param tier The size.
 * @returns The words, or the size's name alone for one without a GPU.
 */
function gpuSize(tier: Tier): string {
  return tier.gpu === null ? tier.name : `${tier.name} (NVIDIA ${tier.gpu}, ${tier.vram_gb} GB)`;
}

/** The machine sizes with a GPU, smallest first. */
const GPU_TIERS: readonly Tier[] = catalog.tiers.filter((tier) => tier.gpu !== null);

/** Every machine size in a sentence's list. */
const TIER_LIST = and.format(catalog.tiers.map(machine));

/** The GPU sizes, named with their GPU and video memory. */
const GPU_LIST = and.format(GPU_TIERS.map(gpuSize));

/** The names of the sizes without a GPU, which build and lay out but render on the processor. */
const CPU_NAMES = or.format(catalog.tiers.filter((tier) => tier.gpu === null).map((tier) => tier.name));

/** The most video memory any size has, in gigabytes. */
const MAX_VRAM = Math.max(...GPU_TIERS.map((tier) => tier.vram_gb));

/** The regions a person can pick, beside the automatic choice. */
const REGIONS = and.format(namedRegions.map((region) => region.name));

/** The same regions as a choice: "A, B, or C". */
const REGION_CHOICES = or.format(namedRegions.map((region) => region.name));

/** The credits a new account starts with, written as a number. */
const START_CREDITS = creditCount(catalog.signup_credits);

/** The price of the cheapest plan, which is the first to open a cloud machine. */
const FROM_PRICE = usd(catalog.plans[0]?.usd ?? 0);

/** The line under the prompt box of a page about running Blender: a visitor there wants a machine, not a picture. */
const BLENDER_START = `${START_CREDITS} free credits, no card. Starting Blender needs a plan.`;

/** What one credit is worth. */
const CREDIT_VALUE = usd(catalog.credit_usd);

/** What the starting credits are worth. */
const START_VALUE = usd(Math.round(catalog.signup_credits * catalog.credit_usd * 100) / 100);

/** The plans, as choices: "Lite, 462 credits a week for $20 a month, ...". */
const PLAN_LIST = or.format(
  catalog.plans.map((plan) => `${plan.name}, ${creditCount(plan.week_credits)} credits a week for ${usd(plan.usd)} a month`),
);

/** The top-ups a plan can add, as choices: "1,000 credits for $10, ...". */
const TOP_UPS = or.format(catalog.credit_packs.map((pack) => `${creditCount(pack.credits)} credits for ${usd(pack.usd)}`));

/** The live apps that run on a cloud machine, which excludes a game played in the page. */
const MACHINE_APPS = and.format(liveApps.filter((entry) => entry.tab === undefined).map((entry) => entry.name));

/** The live apps that also run in the person's own tab, with no machine and no credits. */
const TAB_APPS = and.format(liveApps.filter((entry) => entry.browser !== undefined).map((entry) => entry.name));

/** The shapes a Three.js game's world is built from. */
const GAME_SHAPES = or.format(Object.keys(game.world.shapes));

/** The motions a game character's build gives it. */
const GAME_MOTIONS = and.format(game.character.input.animations);

/** The cluster's pages, in the order its hub and the footer list them. */
export const enginePages: readonly ContentPage[] = [
  {
    slug: 'blender-online',
    cluster: 'engines',
    keyword: 'blender online',
    title: `Blender Online: Real Blender in Your Browser | ${brand} AI`,
    description:
      'Run the real Blender in a browser tab on a cloud machine, with a GPU when you need one: nothing to install, files that persist, and an AI agent beside you.',
    eyebrow: 'Blender online',
    h1: 'Blender online: the real Blender, in a browser tab',
    lede: `${brand} runs Blender ${BLENDER.version} on a cloud machine and streams its window into your browser, so you can model, light, animate, and render with nothing installed. You work in it with your own keyboard and mouse, an AI agent works in the same Blender when you ask it to, and every file stays in your project after the machine stops.`,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'Model a mid-century armchair at real size and render it on a white backdrop',
      examples: [
        'Model a walnut side table 55 cm tall with tapered legs and render it in soft studio light',
        'Open the apartment.blend I attached and give me a dusk view of the living room',
        'Make an eight-second turntable of a ceramic vase in warm light that I can post',
        'Turn my logo into a 3D badge and export it as a GLB for my website',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: 'Is there a way to use Blender online?',
        paragraphs: [
          `Blender is a desktop application, and most browser 3D editors that turn up when you search for it are other programs. ${brand} takes a different route: it runs the official Linux release of Blender, downloaded from [blender.org](${BLENDER.source}) and checked against the hash published there, on a machine in the cloud, and shows you that machine’s screen. What you click is Blender itself, with its own menus, shortcuts, and bundled add-ons.`,
          `${brand} is not affiliated with the Blender Foundation, and Blender stays free software. What you pay ${brand} for is the machine it runs on and the agent’s work, starting from [free credits](/pricing/).`,
        ],
      },
      {
        heading: 'How Blender in the browser works',
        paragraphs: [
          `When you start Blender in a project, ${brand} starts a cloud machine of the size you pick, opens Blender full screen on it, and streams the picture to the studio’s Screen panel over a WebSocket, using the open-source Selkies streaming stack. Your keys, clicks, and scrolls travel back the same way. The machine runs in ${REGIONS}, or wherever ${brand} places it when you leave the region on automatic.`,
          'On every size, Blender’s window is drawn in software; the GPU’s job is the render. Cycles renders on the GPU with OptiX or CUDA on the GPU sizes and on the processor otherwise, so the usual rhythm is to build and light on the smallest machine and move to a GPU size when the final renders are due. The sizes are:',
        ],
        bullets: catalog.tiers.map((tier) => `${machine(tier)}.`),
      },
      {
        heading: 'What you can make with Blender online',
        paragraphs: [
          `Everything the desktop release does, you can do with your own hands. If you would rather describe the result, the agent of ${brand}’s [creative AI studio](/creative-ai/) builds it by running Python inside the Blender you are watching, so each object, light, and camera appears in front of you as it is made. It stops to ask at every decision that is yours, and the page on [AI in Blender](/blender-ai/) covers how it works. Typical work:`,
        ],
        bullets: [
          'Models at their real size, from dimensions you give or a plan drawn in CADCraft.',
          'Sun and sky for a place, a date, and an hour, or a three-light studio.',
          'Cameras, shown together on one sheet so you pick the views that become final frames.',
          'Materials from recipes, or from pictures in the project’s library.',
          'Turntables, fly-arounds, keyed animation, and things that fall, drape, and flow.',
          'Files for printing, the web, and game engines: STL, GLB, OBJ, FBX, and USD.',
        ],
      },
      {
        heading: 'Saving, uploading, and downloading Blender files',
        paragraphs: [
          'Each project has a folder on storage that outlives every machine. Blender opens in it, saves and auto-saves there, and when a machine stops for any reason it quits Blender cleanly first, so the next start in the project reopens the scene it had, unsaved changes included. Every other app the project opens reads and writes the same folder.',
          'To bring work in, attach a .blend, a texture, or a reference to the conversation (up to 200 MB a file), or paste a Google Drive link shared as anyone with the link for something larger; the agent puts it in the project folder and opens it. To take work out, use the download icon beside any file the agent shows you. Connect GitHub and the agent also commits the project’s notes and decisions to a branch of its own.',
        ],
      },
      {
        heading: 'Is Blender online free? What it costs',
        paragraphs: [
          `Blender is free, and a new ${brand} account starts with ${START_CREDITS} free credits and no card, worth ${START_VALUE} at ${CREDIT_VALUE} a credit, for its first pictures; machines come with a [plan](/pricing/). A machine draws on credits by the minute while it runs, at its size’s rate: the menu that starts Blender shows each size’s credits an hour and about how long your balance lasts there, before anything starts. A GPU machine takes about two minutes to be ready, and nothing is billed until it runs.`,
          `A machine that sees no keyboard or pointer input and runs no command for ${IDLE_SHUTDOWN_MINUTES} minutes saves and stops itself, so a forgotten tab does not spend all night. After the starting credits, a plan gives more every week: ${PLAN_LIST}. The [pricing page](/pricing/) has the rest.`,
        ],
      },
      {
        heading: 'Limits of Blender in the cloud',
        paragraphs: ['A few things work differently from Blender on your own desk:'],
        bullets: [
          'Only the add-ons Blender ships with are installed, and Blender’s online access is off, so the Extensions platform is out of reach; an add-on or extension you have as files installs from a local folder.',
          'There is no asset library of people, plants, cars, or furniture; the agent uses plain stand-ins, procedural materials, and pictures you upload or generate.',
          'Blender has no importer here for DXF, DWG, STEP, IGES, or 3MF.',
          'Pen pressure does not reach Blender, and brush sculpting and texture painting are yours to do by hand: the agent does not sculpt with brushes.',
          'A machine runs at most eight hours at a stretch; then it saves, stops, and a fresh one starts on the same project.',
          'The picture is a video stream, so a distant region or an unsteady connection shows as lag: pick the region nearest you.',
        ],
      },
    ],
    steps: [
      {
        title: 'Start a 3D project',
        body: 'Open the studio, pick the 3D Object kind, and say what you want to make, or attach a .blend you already have.',
      },
      {
        title: 'Start Blender on a machine',
        body: `Choose ${CPU_NAMES} for building and layout, or a GPU size for Cycles renders. The studio shows the rate before it starts.`,
      },
      {
        title: 'Work in it, or describe the change',
        body: 'Use Blender directly in the Screen panel, or ask the agent and watch it build the scene by script.',
      },
      {
        title: 'Approve a glimpse, then render',
        body: 'Every picture is a small, quick glimpse first; the full render runs in the background only when you say yes.',
      },
      {
        title: 'Keep and download the result',
        body: 'Renders land in the project folder and the library, ready to download or hand to another app.',
      },
    ],
    faq: [
      {
        question: 'Can I use Blender online for free?',
        answer: `Blender itself is free. Running it on a ${brand} machine comes with a plan and uses credits; the ${START_CREDITS} free credits a new account gets make its first pictures. How long they last depends on the machine size, which the studio shows before you start one.`,
      },
      {
        question: 'Is Blender online the same as the desktop version?',
        answer: `Yes. It is the official Blender ${BLENDER.version} release for Linux, unmodified, with the add-ons it ships with. What differs is where it runs: your files live in the project folder on ${brand}’s storage rather than on your own disk.`,
      },
      {
        question: 'Do I need a powerful computer to use Blender in a browser?',
        answer:
          'No. The cloud machine does the modeling and the rendering; your computer plays a video stream and sends your input. A current Chrome, Edge, Firefox, or Safari is enough, and a steady connection matters more than your graphics card.',
      },
      {
        question: 'Can I open my own .blend files?',
        answer:
          'Yes. Attach the file to the conversation, or paste a Google Drive link, and the agent puts it in the project folder and opens it. Pack its textures into the file first, since paths that point at your own disk do not exist on the machine.',
      },
      {
        question: 'Does Blender online work on an iPad or a Chromebook?',
        answer:
          'Yes, in the browser. [Blender on iPad](/blender-on-ipad/) covers what touch and Apple Pencil can and cannot do, and [Blender on Chromebook](/blender-on-chromebook/) has keyboard and touchpad settings that help.',
      },
      {
        question: 'What happens to my work when I close the tab?',
        answer: `The machine runs until it has been idle for ${IDLE_SHUTDOWN_MINUTES} minutes, then saves and stops. Your scene, renders, and files stay in the project, and Blender reopens them at the next start. A render running in the background counts as activity, so it finishes with the tab closed.`,
      },
    ],
    related: [
      'blender-on-ipad',
      'blender-on-chromebook',
      'cloud-blender',
      'blender-render-farm',
      'blender-ai',
      'blender-mcp',
      'ai-3d-model-generator',
      'pricing',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'blender-on-ipad',
    cluster: 'engines',
    keyword: 'blender on ipad',
    title: `Blender on iPad: Run Desktop Blender in Safari | ${brand} AI`,
    description:
      'Run desktop Blender on an iPad, in Safari, from a cloud machine. What it costs, what touch and Apple Pencil can do, and what they cannot.',
    eyebrow: 'Blender on iPad',
    h1: 'Blender on iPad, through Safari and a cloud machine',
    lede: `Yes, you can use Blender on an iPad, but not as an installed app: here Blender runs on a cloud machine and streams to Safari. ${brand}’s cloud machines need a plan, from ${FROM_PRICE} a month; the ${START_CREDITS} free credits of a new account do not start one. A keyboard and a trackpad make modeling much easier, and an Apple Pencil works as a pointer, without pressure.`,
    startLine: BLENDER_START,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'Build a low-poly lighthouse on a rock and render it at sunset',
      examples: [
        'Build a low-poly lighthouse on a rocky island and render it at sunset',
        'Model a ring 18 mm across with a raised band and make it ready to 3D print',
        'Make a clay render of my sneaker sketch from three angles',
        'Set up a soft three-light studio around the product model I uploaded',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: 'Can you use Blender on an iPad?',
        paragraphs: [
          `Yes, through the browser. ${brand} installs nothing on the iPad: Blender ${BLENDER.version}, the desktop release, runs on a Linux machine in the cloud and appears in the studio’s Screen panel in Safari or another current iPad browser. The iPad’s own chip and battery do little more than play a video, so an older iPad shows the same Blender as the newest one, and a long render does not heat it up.`,
          `It is the same Blender described on [Blender online](/blender-online/), with the same files and machine sizes. What changes on a tablet is how you point, type, and fit the screen, which the next sections cover honestly.`,
        ],
      },
      {
        heading: 'Touch and Apple Pencil in Blender',
        paragraphs: [
          'The stream is carried by Selkies’ web client, which turns touch into a pointer: tap to click, drag to drag, a long press for a right click, and two fingers to scroll, which zooms Blender’s 3D view. From your first touch it also shows a bar of soft keys: held modifiers such as Control, Shift, and Alt, the keys an on-screen keyboard lacks, a trackpad mode that moves the pointer like a laptop’s pad, and a button that raises the iPad’s keyboard.',
          'An Apple Pencil works as a precise pointer: a touch of its tip clicks and a stroke drags, as a mouse with its left button held does. Its pressure and tilt do not reach Blender, though: a sculpt or paint stroke comes out at one strength, so pressure-driven sculpting is not what this setup is for.',
        ],
      },
      {
        heading: 'Keyboard and trackpad make it a workstation',
        paragraphs: [
          'Blender is built around shortcuts and a three-button mouse, so a keyboard with a trackpad, or a Bluetooth mouse, turns the iPad into a capable seat. Two of Blender’s own settings help where there is no middle button or number pad:',
        ],
        bullets: [
          'Preferences, Input, Emulate 3 Button Mouse: hold Alt and drag to orbit the view.',
          'Preferences, Input, Emulate Numpad: the number row switches to front, side, and top views.',
          'Blender keeps its preferences in your workspace, so both settings are still on at the next session.',
          'The navigation gizmo at the top right of the viewport can also be dragged with a finger to orbit.',
        ],
      },
      {
        heading: 'Let the agent do the fiddly parts',
        paragraphs: [
          `On a touchscreen the most precise input is often a sentence. Tell the agent “a shelf 80 cm wide with three boards, 2 cm thick” and it builds the shelf by script at those sizes, reads the measurements back, and shows you a small render to check. It asks before any size you did not give, before materials go on, and before every full render, so the iPad stays a place to decide and review rather than to drag vertices.`,
          `You can still take over at any moment and nudge something by hand. The [AI in Blender](/blender-ai/) page lists what the agent builds, and pictures it generates can serve as references or textures, as [AI 3D model generation](/ai-3d-model-generator/) explains.`,
        ],
      },
      {
        heading: 'The studio on an iPad screen',
        paragraphs: [
          'Below 1,024 pixels of width, which is most iPads held upright, the studio shows the conversation and the Screen panel one at a time, with a button in the project’s header to switch between them, and the stream takes your touches wherever it is shown. Turn the iPad sideways and they sit side by side, where a tap on the stream enters focus mode and puts the picture above the conversation.',
          'Files come from the iPad the usual way: attach a picture, a model, or a .blend from Files or Photos to the conversation, up to 200 MB a file, or paste a Google Drive link to something larger. Renders and exports come back with a download icon beside them.',
        ],
      },
      {
        heading: 'What Blender on iPad costs',
        paragraphs: [
          `There is no app to buy. Cloud machines come with a [plan](/pricing/) and spend its credits by the minute while they run; the studio shows each machine size’s rate before you start it. A machine with no input for ${IDLE_SHUTDOWN_MINUTES} minutes saves and stops, so locking the iPad does not leave one running all night, unless a render is still going, which finishes first. A plan’s credits come back every week.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Open the studio in Safari',
        body: 'Sign in on the iPad and start a 3D Object project, or describe the model in the prompt box.',
      },
      {
        title: 'Start Blender',
        body: 'The agent starts a cloud machine and Blender appears in the Screen panel, ready for touch, keyboard, or a sentence.',
      },
      {
        title: 'Set up your input',
        body: 'Turn on Emulate 3 Button Mouse and Emulate Numpad once, or switch the stream to trackpad mode.',
      },
      {
        title: 'Build, review, render',
        body: 'Model by hand or by request, approve a quick glimpse, and let the full render run on the cloud machine.',
      },
    ],
    faq: [
      {
        question: 'Do I need a computer at home?',
        answer: 'No. The machine Blender runs on is in the cloud, and the iPad only shows its picture and sends your input.',
      },
      {
        question: 'What happens if my Wi-Fi drops?',
        answer: `The picture stops and the cloud machine keeps running, so a render goes on; open the project again to return to it. A machine with no input for ${IDLE_SHUTDOWN_MINUTES} minutes saves and stops, once any render has finished.`,
      },
      {
        question: 'Do I need to install anything on my iPad?',
        answer:
          'No. Blender runs on the cloud machine, and the iPad uses Safari or another current browser to show it. There is nothing to download and nothing that needs an iPad with a particular chip.',
      },
      {
        question: 'Does Apple Pencil pressure work in Blender on iPad?',
        answer:
          'No. The Pencil works as an accurate pointer, but its pressure and tilt are not passed to Blender, so brush strokes have one strength. For modeling, layout, lighting, and rendering that makes no difference.',
      },
      {
        question: 'Can I sculpt in Blender on an iPad?',
        answer:
          'You can use the sculpt brushes with a finger or the Pencil as a pointer, without pressure. The agent does not sculpt with brushes, but it can shape a mesh by script with modifiers and displacement when you describe the form.',
      },
      {
        question: 'Which iPad do I need for Blender?',
        answer:
          'Any iPad that runs a current Safari. The cloud machine does the work, so a steady Wi-Fi connection matters more than the model, and a keyboard with a trackpad matters more than either for hands-on modeling.',
      },
      {
        question: 'Is Blender on iPad free?',
        answer: `Blender is free software. Running it on a ${brand} machine comes with a plan and uses credits by the minute.`,
      },
      {
        question: 'Can I render on an iPad?',
        answer:
          'Yes. Renders run on the cloud machine, on its GPU when you pick a GPU size, and the result arrives in the conversation. You can lock the iPad while it renders; the render keeps the machine running until it is done.',
      },
    ],
    related: [
      'blender-online',
      'blender-on-chromebook',
      'blender-ai',
      'cloud-blender',
      'blender-render-farm',
      'cloud-workstation',
      'ai-3d-model-generator',
      'pricing',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'blender-on-chromebook',
    cluster: 'engines',
    keyword: 'blender on chromebook',
    title: `Blender on a Chromebook: No Linux, No Install | ${brand} AI`,
    description:
      'Run desktop Blender in a Chrome tab on a cloud machine, with no Linux setup. What it costs, and the keyboard and touchpad settings that matter.',
    eyebrow: 'Blender on Chromebook',
    h1: 'Blender on Chromebook, in Chrome, with nothing to install',
    lede: `Yes, you can use Blender on a Chromebook without installing anything: Blender ${BLENDER.version} runs on a cloud machine and streams into a Chrome tab, so it does not depend on the Chromebook’s processor. ${brand}’s cloud machines need a plan, from ${FROM_PRICE} a month; the ${START_CREDITS} free credits of a new account do not start one.`,
    startLine: BLENDER_START,
    start: {
      discipline: 'animation',
      format: 'Short',
      placeholder: 'Animate a paper boat floating down a rainy street gutter, five seconds',
      examples: [
        'Animate a paper boat drifting down a rainy street gutter, five seconds',
        'Make a bouncing-ball animation with squash and stretch for my class',
        'Build a cozy desk scene with a lamp and render it as a wallpaper',
        'Drop a pile of wooden blocks onto a table and render the fall in slow motion',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: 'Can a Chromebook run Blender?',
        paragraphs: [
          'Installing Blender inside a Chromebook’s Linux environment works on some models, and how well depends on the model’s processor, memory, and graphics. A school or work Chromebook often has that environment turned off entirely.',
          `${brand} needs none of it. Blender runs on a Linux machine in the cloud and Chrome shows its window, so the same Blender opens on a budget Chromebook as on a workstation, and Cycles renders on that machine rather than on the laptop. It is the same setup as [Blender online](/blender-online/) on any computer.`,
        ],
      },
      {
        heading: 'Install it, or run it in the cloud?',
        paragraphs: [
          'If your Chromebook runs Blender well enough by itself, use that: it is free. The cloud is for when it cannot.',
        ],
        bullets: [
          'Blender in the Chromebook’s Linux environment: free. It needs a model that supports Linux and permission to turn it on, and its speed depends on the Chromebook.',
          'Blender on a cloud machine: a plan, whose credits the machine spends by the minute. It needs a steady connection, and its speed depends on the machine size you pick.',
        ],
      },
      {
        heading: 'Blender for Chromebook in a Chrome tab',
        paragraphs: [
          `You open the studio in Chrome, start a project, and start Blender on a machine size of your choice: ${TIER_LIST}. Blender opens full screen on that machine and its picture streams to the tab over a WebSocket, while your keys and touchpad travel back.`,
          `Pick the region nearest you, ${REGIONS}, to keep the picture responsive. A machine without a GPU is enough to model and lay out a scene. For final renders, Blender starts again on a GPU size, where the folder and the .blend are waiting; the agent saves first, then starts the larger machine.`,
        ],
      },
      {
        heading: 'Chromebook keyboard and touchpad tips for Blender',
        paragraphs: [
          'Blender expects a middle mouse button and a number pad, and Chromebooks have neither. Blender’s own preferences cover both, and they are kept in your workspace, so you set them once:',
        ],
        bullets: [
          'Emulate 3 Button Mouse (Preferences, Input): Alt with a touchpad drag orbits the view.',
          'Emulate Numpad: the number row switches between front, side, and top views.',
          'No Delete key: X deletes in Blender too, after asking.',
          'Two fingers on the touchpad scroll, which zooms the 3D view.',
          'For long sessions, a USB or Bluetooth mouse with a wheel makes navigation much quicker.',
          `On a Chromebook with a touchscreen, touch works as a pointer as well; [Blender on iPad](/blender-on-ipad/) explains what touch can do.`,
        ],
      },
      {
        heading: 'Rendering Blender scenes from a Chromebook',
        paragraphs: [
          `Rendering is where a Chromebook would struggle most and where the cloud helps most. The agent first shows a glimpse, the same frame small and quick, with an estimate of how many minutes the full render takes on that machine. On your yes, the full render runs as a background job on the cloud machine, with Cycles on the GPU on ${GPU_LIST}. Close the lid and it keeps going; the finished frames wait in the project folder.`,
          `Longer animations and how the machines compare are on [Blender render farm or cloud GPU](/blender-render-farm/).`,
        ],
      },
      {
        heading: 'Saving files from a Chromebook',
        paragraphs: [
          'Your files live in the project folder on storage that outlives the machine, not in the Chromebook’s small disk. Attach a .blend or a texture from Downloads to the conversation, or paste a Google Drive link shared as anyone with the link and the agent downloads it into the project, large files included. Anything the agent shows you has a download icon, and renders are kept in the project’s library.',
        ],
      },
      {
        heading: 'What Blender on a Chromebook costs',
        paragraphs: [
          `Machines come with a plan, and a machine spends credits by the minute while it runs, at the rate the studio shows for its size. A machine idle for ${IDLE_SHUTDOWN_MINUTES} minutes saves and stops. Plans start at ${usd(catalog.plans[0]?.usd ?? 0)} a month, on the [pricing page](/pricing/).`,
        ],
      },
    ],
    steps: [
      {
        title: 'Open the studio in Chrome',
        body: 'Sign in and start a project, an animation or a 3D object, with a sentence about what you want.',
      },
      {
        title: 'Start Blender in the cloud',
        body: 'Pick a machine size and a region; Blender opens in the Screen panel of the tab.',
      },
      {
        title: 'Set Blender up for a touchpad',
        body: 'Turn on Emulate 3 Button Mouse and Emulate Numpad once; they stay on in later sessions.',
      },
      {
        title: 'Build, then render on a GPU',
        body: 'Model by hand or with the agent, approve a glimpse, and let the full render run on a GPU machine.',
      },
    ],
    faq: [
      {
        question: 'Can you get Blender on a Chromebook?',
        answer:
          'Yes. With a cloud machine it is the full desktop Blender in a Chrome tab, with no Linux setup on the Chromebook. Installing it locally is possible on some models, but performance depends on the hardware.',
      },
      {
        question: 'Does Blender work on a school Chromebook?',
        answer: `Where the school’s administrator allows the ${brand} site, yes: nothing needs installing, which is usually what a managed Chromebook blocks. If the studio does not open, ask the administrator whether the site is allowed.`,
      },
      {
        question: 'Is Blender on Chromebook free?',
        answer: `Blender is free. Running it on a ${brand} cloud machine comes with a plan, which gives credits every week.`,
      },
      {
        question: 'Will a cheap Chromebook be fast enough?',
        answer:
          'Blender’s work happens on the cloud machine, so the Chromebook only needs to run a current Chrome and play video smoothly. The connection matters more: a steady one with the nearest region gives the most responsive picture.',
      },
      {
        question: 'Can I use Blender add-ons on a Chromebook?',
        answer:
          'The add-ons Blender ships with are all there. Blender’s online access is off on the machine, so the Extensions platform is not reachable; an add-on you have as a file can be installed from disk.',
      },
    ],
    related: [
      'blender-online',
      'blender-on-ipad',
      'blender-render-farm',
      'cloud-blender',
      'blender-ai',
      'cloud-workstation',
      'ai-game-maker',
      'pricing',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'cloud-blender',
    cluster: 'engines',
    keyword: 'cloud blender',
    title: `Cloud Blender: Blender on a Cloud GPU | ${brand} AI`,
    description:
      'Blender on a cloud machine you pick by GPU and region, with storage that outlives it, private session links, and billing by the minute only while it runs.',
    eyebrow: 'Cloud Blender',
    h1: 'Cloud Blender on a GPU machine, streamed to your browser',
    lede: `Cloud Blender in ${brand} is Blender ${BLENDER.version} running on a cloud machine you choose by GPU and region, streamed to a browser tab and billed by the minute only while it runs. Your projects stay on storage that outlives every machine, and an AI agent can work in the same Blender with you.`,
    start: {
      discipline: 'architecture',
      format: 'Building',
      placeholder: 'A two-story timber house, 9 by 12 meters, rendered at golden hour',
      examples: [
        'A two-story timber house, 9 by 12 meters, rendered from the street at golden hour',
        'Turn my floor plan into a white massing model with three camera views',
        'Render a fly-around of a pavilion with a curved roof, 10 seconds',
        'Light a kitchen interior for a sunny morning in March and give me four views',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: 'What cloud Blender means here',
        paragraphs: [
          `Running Blender in the cloud means the application runs on a remote machine and you see and control it over the network. ${brand} packages that into a project: you start Blender from the studio, it opens on its own machine in your project’s folder, and its window streams into the same page as the conversation with the agent. There is no remote-desktop client to install and no machine image to build or patch.`,
          `It is not Blender Studio’s training subscription, once called Blender Cloud, and it has nothing to do with making clouds in Blender. For the basics of using it from any browser, see [Blender online](/blender-online/).`,
        ],
      },
      {
        heading: 'Cloud GPU for Blender: the machine sizes',
        paragraphs: [
          `Every Blender machine runs the same release; the sizes differ in what they render on. The GPU sizes are ${GPU_LIST}, and Cycles uses the GPU on them by itself, with OptiX or CUDA. ${CPU_NAMES} has no GPU and renders on its processor, which is plenty for modeling, layout, and the agent’s quick previews.`,
          'Blender’s window itself is drawn in software on every size, so viewport speed in Material Preview or Rendered mode is not what a bigger GPU buys; Cycles renders are. A size is fixed when a machine starts, so moving up means saving, stopping, and starting again on the larger one, which a GPU machine takes about two minutes to do.',
        ],
      },
      {
        heading: 'Regions and the stream',
        paragraphs: [
          `A machine runs in ${REGIONS}, or wherever ${brand} places it when you leave the region on automatic. The picture comes to you over a WebSocket through the open-source Selkies streaming stack, and your input goes back the same way, so the nearer the region, the more immediate Blender feels: pick the region you are in rather than leaving it on automatic.`,
        ],
      },
      {
        heading: 'Storage that outlives the machine',
        paragraphs: [
          'A machine is temporary; your workspace is not. Each machine mounts only your own directory of the workspace and opens Blender in the project’s folder, where your .blend files, renders, scripts, and auto-saves live. Blender’s preferences, add-ons, and extensions are kept there too, so a setting you change once stays changed.',
          'When a machine stops, Blender quits first and keeps the scene it had open, and the next machine in the project reopens it. An account runs as many machines at once as its credits cover, in one project or several; machines of one project share its folder, and the agent carries files between two that run at the same time.',
        ],
      },
      {
        heading: 'Who can reach your cloud Blender session',
        paragraphs: [
          'A session answers only on a random path made for it, and its stream also needs the session’s own token, which travels in the part of the link a browser never sends to a server. The studio makes a fresh link each time it shows the stream, and only the studio’s own pages can frame it. A link opened elsewhere gives whoever holds it control of the session, so the studio keeps links to itself unless you open one in a new tab.',
        ],
      },
      {
        heading: 'Paying for cloud Blender by the minute',
        paragraphs: [
          `A running machine spends credits each minute at its size’s rate, which the studio shows in credits an hour before you start one, with about how long your balance lasts on it. A credit is worth ${CREDIT_VALUE}, and new accounts start with ${START_CREDITS} free credits. A machine stops itself after ${IDLE_SHUTDOWN_MINUTES} minutes without input or a running job, when your credits run out, or after eight hours at a stretch, when a fresh one takes its place on the same project. Plans and top-ups are on the [pricing page](/pricing/), and [the creative cloud workstation](/cloud-workstation/) page covers the other apps the same machines run.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Create a project',
        body: 'Start a project in the studio; its folder is where every machine of the project opens.',
      },
      {
        title: 'Pick a size and a region',
        body: `Start Blender on ${CPU_NAMES} to build, or a GPU size to render, in the region nearest you.`,
      },
      {
        title: 'Work in the stream',
        body: 'Use Blender in the Screen panel yourself, or let the agent build, light, and render by script.',
      },
      {
        title: 'Stop, or let it stop itself',
        body: `Stop the machine when you are done; one idle for ${IDLE_SHUTDOWN_MINUTES} minutes stops by itself, and the project waits for the next start.`,
      },
    ],
    faq: [
      {
        question: 'What is cloud Blender?',
        answer:
          'Blender running on a remote machine in a data center, which you use through a stream in your browser. Your computer sends input and shows the picture, and the remote machine does the modeling and rendering.',
      },
      {
        question: 'Is this the same as Blender Cloud?',
        answer: `No. Blender Cloud was the name of Blender’s own subscription for training and production files, now called Blender Studio. ${brand} runs the Blender application itself on cloud machines and is not affiliated with Blender.`,
      },
      {
        question: 'Which GPU does cloud Blender run on?',
        answer: `You choose: ${GPU_LIST}, or ${CPU_NAMES} with no GPU. Cycles uses the GPU by itself on a GPU size, and the agent tells you which device a render used.`,
      },
      {
        question: 'Can I leave a render running overnight?',
        answer:
          'Yes. A render runs as a background job that keeps the machine awake until it ends, tab open or not. One machine runs up to eight hours at a stretch, and an animation that stops picks up from the frames still missing when it runs again.',
      },
      {
        question: 'Are my files private?',
        answer:
          'Each machine mounts only your own directory of the workspace, and a session’s stream needs both its secret path and its token. Your projects are yours alone; nothing is shared unless you share a link or a file.',
      },
    ],
    related: [
      'blender-online',
      'blender-render-farm',
      'cloud-workstation',
      'blender-on-ipad',
      'blender-mcp',
      'ai-architecture-generator',
      'pricing',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'blender-render-farm',
    cluster: 'engines',
    keyword: 'blender render farm',
    title: `Blender Render Farm vs. a Cloud GPU Machine | ${brand} AI`,
    description:
      'Render Blender scenes on a cloud GPU you choose, with a preview and a time estimate before every full render. Not a distributed farm, and when one fits better.',
    eyebrow: 'Blender rendering',
    h1: `Blender render farm or a cloud GPU: how rendering works in ${brand}`,
    lede: `${brand} is not a distributed render farm: it renders your Blender scene with Cycles on one cloud machine with the GPU you choose, the same machine you build the scene on. Every render starts as a quick glimpse with an estimate of the full render’s minutes, and the full render runs only when you approve it.`,
    start: {
      discipline: 'animation',
      format: 'Short',
      placeholder: 'Render my scene.blend at 1080p, 128 samples, frames 1 to 120',
      examples: [
        'Render the shot in the scene.blend I attached at 1080p, frames 1 to 120',
        'Give me a glimpse of my interior, then the final render if it looks right',
        'Check my file for anything that would make it slow to render',
        'Render a 4K still of the product shot from the camera named Hero',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: `Is ${brand} a Blender render farm?`,
        paragraphs: [
          `No, and it is worth being clear about the difference. A render farm splits an animation across many machines, each rendering its own frames, and bills by the frame or by the node hour. ${brand} gives you one machine with one GPU, the size you pick, that runs [Blender ${BLENDER.version}](/blender-online/) with your project open: you build, preview, and render in the same place, and [the agent](/blender-ai/) can fix what a preview shows before any final frame is spent.`,
          'For a still, a turntable, a product shot, or a short clip, one GPU is often all it takes. For a long animation on a deadline, a farm’s many nodes are the better tool, and the section below says when.',
        ],
      },
      {
        heading: 'How a Blender cloud render runs',
        paragraphs: [
          'Renders come from a set of tools on the machine that read the saved file in a second, window-less Blender, so the Blender you are watching stays free. The order is always the same:',
        ],
        bullets: [
          'A health check names what would spoil the render or slow it: no camera, nothing lighting the scene, pictures missing from the machine, an unbaked simulation, heavy meshes, large pictures, and volumes.',
          'A glimpse renders the same frame at 640 pixels on its long side with at most 16 samples, denoised, and estimates how many minutes the full render takes on this machine.',
          'You see the glimpse in the conversation and decide; nothing large renders before your yes.',
          'The full render runs as a background job at the file’s own size and samples, up to 128 unless you ask for more, with Cycles on the GPU.',
          'Finished stills and frames go to the project’s renders folder and its library, with a download icon in the conversation.',
        ],
      },
      {
        heading: 'Choosing a cloud GPU for Cycles',
        paragraphs: [
          `The GPU sizes are ${GPU_LIST}; ${CPU_NAMES} renders on its processor instead. A sensible pattern is to build, light, and preview on the smallest machine, then move to a GPU size for final interiors and every full clip. Moving means saving, stopping, and starting the project again on the larger size, where the folder and the .blend are waiting; a GPU machine takes about two minutes to be ready.`,
          `The largest GPU here has ${MAX_VRAM} GB of video memory, which bounds the scene: geometry, textures, and volumes that need more than that will not fit on any size. The health check and a glimpse surface such problems before the long render does.`,
        ],
      },
      {
        heading: 'Rendering animations and long jobs',
        paragraphs: [
          'An animation renders frame by frame into its own folder. A render that stops, for any reason, picks up where it left off: run it again and only the missing frames render. After a change to part of a shot, the agent renders just that range. A simulation is baked before a full clip, so a restart does not simulate again.',
          'A background render counts as activity, so the machine keeps running with your tab closed until the job ends. One machine runs up to eight hours at a stretch; at that point it saves and stops, a fresh one starts on the same project, and the render can resume from the frames it already has.',
        ],
      },
      {
        heading: 'When a render farm is the better fit',
        paragraphs: ['Choose a dedicated Blender render farm when:'],
        bullets: [
          'You have hundreds or thousands of frames due soon: one GPU renders one frame at a time.',
          `A scene needs more than ${MAX_VRAM} GB of video memory.`,
          `You need a Blender version other than ${BLENDER.version}, or a render engine or add-on that Blender does not ship with.`,
          'You want per-frame pricing quoted before you upload.',
        ],
      },
      {
        heading: 'What a cloud render costs',
        paragraphs: [
          `A render costs the machine’s minutes, nothing per frame. The studio shows each size’s rate in credits an hour before a machine starts, and the glimpse gives the full render’s minutes, so you can work out the cost before saying yes. Credits are worth ${CREDIT_VALUE} each; new accounts start with ${START_CREDITS} free, and plans give more every week. Stop the machine once the frames are in the library. Details are on [pricing](/pricing/), and [cloud Blender](/cloud-blender/) covers the machines themselves.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Bring the scene',
        body: 'Attach a .blend with its textures packed in, or build the scene in the project with the agent.',
      },
      {
        title: 'Check and glimpse',
        body: 'The agent runs a health check and shows a glimpse with the full render’s estimated minutes.',
      },
      {
        title: 'Pick the machine',
        body: 'For the final render the project restarts on a GPU size with everything in place.',
      },
      {
        title: 'Render in the background',
        body: 'The full render runs as a job; close the tab if you like, and it resumes missing frames if it stops.',
      },
      {
        title: 'Collect the frames',
        body: 'Download the stills or frames, keep them in the library, or hand them to the video editor.',
      },
    ],
    faq: [
      {
        question: `Does ${brand} split a render across many GPUs?`,
        answer:
          'No. Each render runs on one machine with one GPU. That keeps preview and final on the same setup, but a long animation takes as long as one GPU needs for every frame in turn.',
      },
      {
        question: 'Can I upload a .blend and just render it?',
        answer:
          'Yes. Attach it to the conversation or paste a Google Drive link, and the agent opens it, runs the health check, and shows a glimpse before the full render. Pack external textures into the file first.',
      },
      {
        question: 'How long will my Blender render take?',
        answer:
          'The glimpse times a frame of the full render and estimates its minutes on the machine it ran on. Treat that as an estimate, and render on the machine size the estimate came from.',
      },
      {
        question: 'Which render engines can I use?',
        answer:
          'Cycles, on the GPU of a GPU size. EEVEE is drawn in software on these machines and leaves out bounced light, so the agent uses it only when you ask for it by name. Third-party render engines are not installed.',
      },
      {
        question: 'Is cloud rendering cheaper than a render farm?',
        answer:
          'It depends on the job. Here you pay machine minutes, including the time spent building and previewing, with no per-frame fee. For a few stills or a short clip that is often less; for thousands of frames, compare a farm’s quote with the glimpse’s estimate.',
      },
    ],
    related: [
      'cloud-blender',
      'blender-online',
      'blender-ai',
      'cloud-workstation',
      'blender-on-chromebook',
      'text-to-animation',
      'pricing',
    ],
    updated: '2026-12-25',
  },
  {
    slug: 'blender-mcp',
    cluster: 'engines',
    keyword: 'blender mcp',
    title: `Hosted Blender MCP Server, Nothing to Install | ${brand} AI`,
    description:
      'A hosted Blender MCP server: connect Claude or any MCP client with an API key and it starts Blender in the cloud, runs Python in it, and checks screenshots.',
    eyebrow: 'Blender MCP',
    h1: 'Blender MCP, with Blender already running in the cloud',
    lede: `${brand} is a hosted Blender MCP server: connect Claude Code or any MCP client with an API key, and the AI can start Blender ${BLENDER.version} on a cloud machine, run Python inside it, look at screenshots of the result, and stop the machine when it is done. You watch the same Blender in your browser. Starting a cloud machine needs a plan, from ${FROM_PRICE} a month; the ${START_CREDITS} free credits of a new account do not start one.`,
    startLine: BLENDER_START,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'Build a procedural bookshelf with Python and show me a screenshot',
      examples: [
        'Write a Blender script that builds a spiral staircase with 18 steps and show me the result',
        'Scatter 200 low-poly rocks on a plane with random scale and rotation',
        'Make a parametric picture frame I can resize by changing two numbers',
        'Set up a product scene with three lights and a camera, then render a preview',
      ],
    },
    apps: ['blender', 'unreal'],
    sections: [
      {
        heading: 'What is Blender MCP?',
        paragraphs: [
          'MCP, the [Model Context Protocol](https://modelcontextprotocol.io), is an open protocol that lets an AI application call tools another program offers. A server lists its tools with their inputs; a client such as Claude decides when to call them and reads what comes back.',
          'A Blender MCP server gives the model tools that act in Blender, above all one that runs Python with Blender’s own API, so the model can build meshes, set materials and lights, place cameras, render, and export, then look at the result and correct it.',
        ],
      },
      {
        heading: 'Local Blender MCP add-ons and a hosted server',
        paragraphs: [
          'The usual Blender MCP setup pairs an add-on inside your own Blender with a small server your AI client starts on your computer. The model’s code then runs in your Blender, on your hardware, and you install and update both pieces yourself.',
          `${brand}’s server is hosted. Blender runs on a ${brand} cloud machine, with a GPU when you pick one; the server is an address on ${brand}’s side, reached over streamable HTTP; and the AI gets a link you open to watch that Blender live. There is no add-on to install, no local Blender to keep running, and the model’s Python runs on the cloud machine, not on your computer.`,
        ],
      },
      {
        heading: 'Connect Claude to the Blender MCP server',
        paragraphs: [
          `Create an API key in the studio’s Settings, under API keys. Settings, Connections then shows the one-line command that adds ${brand}’s server to Claude Code with that key; any other MCP client connects to the same address, which ends in /mcp, with the key as a bearer token. The AI then has these tools:`,
        ],
        bullets: MCP_TOOLS.map((tool) => `${tool.name}: ${tool.summary}`),
      },
      {
        heading: 'A first session, in your own words',
        paragraphs: ['Once the client is connected, ask it for these, one at a time:'],
        bullets: [
          `“List the ${brand} apps and machine sizes.”`,
          '“Start a Blender session on the cheapest size that fits, and give me the link.”',
          '“Make a 2 m table with four legs, then take a screenshot.”',
          '“Stop the session.”',
        ],
      },
      {
        heading: 'Or skip the setup: the agent inside the studio',
        paragraphs: [
          `Inside a ${brand} project you need no MCP client at all. The project’s agent already drives Blender: it runs scripts in the Blender you are watching, reads back sizes and positions as numbers, renders quick glimpses and full renders with tools on the machine, and shows them in the conversation, asking you at each decision. That path is described on [AI in Blender](/blender-ai/).`,
          `For Unreal Engine, the agent goes through Epic’s own Unreal MCP in the running editor, covered on [Unreal Engine online](/unreal-engine-online/). Both sit inside ${brand}’s wider [creative AI studio](/creative-ai/).`,
        ],
      },
      {
        heading: 'What an AI can do in Blender over MCP',
        paragraphs: [
          'Code sent to run_blender_python runs as if from Blender’s 3D viewport, with bpy imported, so operators work as they do by hand. Whatever the script prints comes back to the model, and an error comes back as its traceback, which lets it fix its own mistakes. Good jobs for it: geometry from numbers, arrays and scatters, materials and node setups, lights and cameras, renders, and exports to GLB, FBX, OBJ, STL, or USD.',
          'Less suited: anything that needs a hand on the window, such as sculpting with brushes. The screenshot tool shows the model what Blender shows, which is how it checks a result it cannot read from numbers.',
        ],
      },
      {
        heading: 'Keys, links, and what persists',
        paragraphs: [
          `Each API key acts for your account and can be revoked in Settings at any time. A session’s link controls that session, so share it as you would a password. Sessions spend credits while they run, at the rate list_apps reports for each machine size; they stop themselves after ${IDLE_SHUTDOWN_MINUTES} idle minutes and restart after eight hours, and stop_session ends one sooner. Files in the workspace persist between sessions, and Blender reopens the scene it had. Plans are on [pricing](/pricing/).`,
        ],
      },
    ],
    steps: [
      {
        title: 'Create an API key',
        body: 'In the studio, open Settings, API keys, and create a key for your MCP client.',
      },
      {
        title: 'Add the server to your client',
        body: 'Paste the command from Settings, Connections into Claude Code, or give another client the address and the key.',
      },
      {
        title: 'Ask for a scene',
        body: 'The AI starts a Blender session, hands you its link, and builds the scene with Python while you watch.',
      },
      {
        title: 'Check and stop',
        body: 'It checks its work with screenshots, and stops the session when the job is done.',
      },
    ],
    faq: [
      {
        question: 'What is a Blender MCP server?',
        answer:
          'A program that offers Blender as tools over the Model Context Protocol, so an AI client can run code in Blender and see the result. Most run beside a Blender on your own computer; this one runs Blender on a cloud machine.',
      },
      {
        question: 'Do I need to install Blender or an add-on?',
        answer:
          'No. Blender runs on the cloud machine with the session, and the server is hosted, so your computer needs only the MCP client and a browser to watch.',
      },
      {
        question: 'Which AI clients can use it?',
        answer:
          'Claude Code, with the command the studio shows, and any MCP client that speaks streamable HTTP and can send an Authorization header with a bearer token.',
      },
      {
        question: 'Is Blender MCP free?',
        answer: `MCP is an open protocol and Blender is free. A ${brand} cloud machine is not: it needs a plan and spends credits by the minute. If you want it free, run a Blender MCP add-on beside a Blender on your own computer.`,
      },
      {
        question: 'Hosted or local: which Blender MCP server should I use?',
        answer:
          'Local, if you have a capable computer, want the model to work on the files there, and do not mind installing it. Hosted, if you want to install nothing, need a bigger machine than you own, or do not want a model’s code running on your computer.',
      },
      {
        question: 'Can it control the Blender on my own computer?',
        answer: `No. ${brand}’s tools act on Blender sessions in ${brand}’s cloud only, which is what keeps the model’s code off your machine.`,
      },
      {
        question: 'Can the AI see what it built?',
        answer:
          'Yes. The screenshot tool returns a picture of the session’s screen, and the model uses it to check the viewport after a script runs.',
      },
    ],
    related: ['blender-ai', 'blender-online', 'cloud-blender', 'blender-render-farm', 'unreal-engine-online', 'ai-creative-agent', 'ai-3d-model-generator', 'pricing'],
    updated: '2026-12-26',
  },
  {
    slug: 'blender-ai',
    cluster: 'engines',
    keyword: 'blender ai',
    title: `Blender AI: An Agent That Models and Renders | ${brand} AI`,
    description:
      'An AI agent that works in real Blender: models at real size by script, lights, animates, and renders, and uses generated images as references and textures.',
    eyebrow: 'Blender AI',
    h1: 'Blender AI: an agent that models, lights, and renders in Blender',
    lede: `${brand}’s agent is AI for Blender that works in Blender itself: it models at real size by running Python in the Blender you watch, lights and frames the scene, animates it, and renders, showing you a quick glimpse and asking before each decision that is yours. It runs in Blender on ${brand}’s cloud machines, so it is not an add-on for your own copy, and it needs a plan, from ${FROM_PRICE} a month, or bought credits. The ${START_CREDITS} free credits of a new account do not start Blender.`,
    startLine: BLENDER_START,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'Model a ceramic teapot, 18 cm tall, and render it on a linen tablecloth',
      examples: [
        'Model a ceramic teapot 18 cm tall and render it on a linen tablecloth in morning light',
        'Give my logo depth and make it spin for six seconds on a dark background',
        'Drape a cloth over a chair and render the fold close up',
        'Generate a marble texture and use it on the kitchen counter in my scene',
      ],
    },
    apps: ['blender'],
    sections: [
      {
        heading: 'What AI in Blender can do today',
        paragraphs: [
          `Most “Blender AI” tools are add-ons that answer questions or write a script for you to run. ${brand}’s agent is your modeler, lighter, animator, and photographer: it works in a real Blender ${BLENDER.version} on a cloud machine, streamed to your browser, and you direct. It proposes options with a recommendation, builds what you choose, checks it by numbers and pictures, and shows you each stage in the conversation.`,
          `By default it runs on Claude through Claude Code; Settings can switch it to ${brand}’s own loop on other models, and you can bring your own Anthropic key. It is part of ${brand}’s [creative AI studio](/creative-ai/), so the same project can go on to an edit, a poster, or a game.`,
        ],
      },
      {
        heading: 'AI modeling at real size',
        paragraphs: [
          'The agent builds from coordinates in meters rather than by eye: a table 75 cm high is 0.75 in the script, and every script prints back the sizes it made so they can be checked before anyone looks at a picture. A size the brief does not give, a ceiling height or a product’s width, is asked for, since an assumed size looks exactly like a real one.',
          'It works from dimensions you type, a plan drawn in CADCraft, a photograph, or a sketch, and without a drawing it asks for the three sizes that matter most. Form and light are approved on a gray clay model before any material goes on. For a quick model made from a single picture instead, see the [AI 3D model generator](/ai-3d-model-generator/).',
        ],
      },
      {
        heading: 'Blender scripting with AI',
        paragraphs: [
          'Every change is a Python script that runs inside Blender as if from its 3D viewport, so Blender’s operators work and you see the scene change as it runs. Scripts are kept in the project’s scripts folder and written to be run again: changing a number and running it replaces what it made rather than adding a copy, and each run is one undo step.',
          'The agent also handles what is tedious by hand: arrays and scatters, Geometry Nodes set up from code, UV maps and baked textures, a model checked and repaired for 3D printing, and exports to STL, GLB, OBJ, FBX, or USD for printers, websites, and game engines.',
        ],
      },
      {
        heading: 'AI lighting, animation, and rendering',
        paragraphs: [
          'For a place, the agent computes the sun for a date and an hour; for a product, it sets up a three-light studio. Cameras are shown together on one sheet, and moods, exposures, and white balances side by side in one render, so you choose by looking. Each picture is checked by numbers for exposure, clipped highlights, color cast, noise, and framing before you see it.',
          'It keys motion and camera moves, makes turntables and fly-arounds, and simulates things that fall, drape, squash, and pour, baking them before a full clip. Every picture starts as a glimpse that renders in seconds; the full Cycles render runs only when you say yes, with its minutes said first. Long renders are covered on [Blender render farm or cloud GPU](/blender-render-farm/).',
        ],
      },
      {
        heading: 'Generated images as references and textures',
        paragraphs: [
          'Images the agent generates, with Google’s Nano Banana 2 unless you choose another model, go into the project library, and from there into Blender:',
        ],
        bullets: [
          'As references: a mood, a material, or a design the model is built to match.',
          'As textures: a picture placed on a surface at a size in meters, such as paving or a tiled wall.',
          'In reverse: a finished render turned into a picture with people, planting, or a time of day added, while the design stays as rendered.',
          `For materials made from a prompt, see the [AI texture generator](/ai-texture-generator/).`,
        ],
      },
      {
        heading: 'What the AI leaves to you in Blender',
        paragraphs: [
          'The decisions stay yours: sizes, the light, the views, materials, and every full render, which the agent asks about first. Some work it does not do: sculpting and painting with brushes need a hand on the window, and it has no recipes for a character rig with a face or for animating a character by hand, which it says before trying. There is no library of people, trees, or furniture, so it uses quiet stand-ins and says so. Open the Screen and you can take over in Blender at any time.',
        ],
      },
    ],
    steps: [
      {
        title: 'Describe the object or scene',
        body: 'Say what it is for, pictures, a clip, or a file to print, and give the sizes that matter.',
      },
      {
        title: 'Choose among options',
        body: 'The agent proposes a few directions with its recommendation and builds the one you pick in clay.',
      },
      {
        title: 'Approve light and materials',
        body: 'It lights the scene, shows views side by side, and adds materials once the form is right.',
      },
      {
        title: 'Render and export',
        body: 'Approve a glimpse, get the full render, and take the model away as STL, GLB, FBX, OBJ, or USD.',
      },
    ],
    faq: [
      {
        question: 'Is there an AI that can use Blender?',
        answer: `Yes. ${brand}’s agent works inside a real Blender on a cloud machine, running Python scripts in the window you watch and checking the result with numbers and renders. You approve each decision and can take over by hand.`,
      },
      {
        question: 'Do I need a Blender AI add-on?',
        answer:
          'No. Nothing is installed in your Blender, and you do not need Blender on your computer at all. If you want your own AI client to drive Blender instead, [Blender MCP](/blender-mcp/) describes the hosted server.',
      },
      {
        question: 'Can AI make a 3D model in Blender from a picture?',
        answer:
          'Two ways. The agent can model it in Blender with the picture as a reference, at real size and editable, or generate a model from the picture with an image-to-3D model and bring it into Blender to light and render.',
      },
      {
        question: 'Which AI model drives Blender here?',
        answer: `Claude, through Claude Code, unless you choose otherwise in Settings, where ${brand}’s own loop runs models from Anthropic and OpenRouter. With your own Anthropic key, Anthropic bills you for Claude.`,
      },
      {
        question: 'How much does Blender AI cost?',
        answer: `Blender runs on a cloud machine, which needs a plan, from ${FROM_PRICE} a month, or bought credits. The agent’s work, any images, and the machine’s minutes are paid in credits.`,
      },
    ],
    related: [
      'blender-mcp',
      'blender-online',
      'blender-render-farm',
      'ai-3d-model-generator',
      'ai-texture-generator',
      'ai-creative-agent',
      'ai-image-generator',
      'pricing',
    ],
    updated: '2026-12-26',
  },
  {
    slug: 'unreal-engine-online',
    cluster: 'engines',
    keyword: 'unreal engine online',
    title: `Unreal Engine Online: The Editor in a Browser | ${brand} AI`,
    description:
      'Build an Unreal Engine game in a browser tab with an AI agent, your GitHub project, and Blender beside it, and open the editor on a cloud GPU when you want it.',
    eyebrow: 'Unreal Engine online',
    h1: 'Unreal Engine online: your game and its editor, in your browser',
    lede: `${brand} runs Unreal Engine ${UNREAL.version} on a cloud machine, with Blender installed beside it, so a Mac, a Chromebook, or a thin laptop can open a real Unreal project. ${brand}’s agent builds in it through Epic’s Unreal MCP and shows you the level from above and every model it brings in; when you want the editor itself, it opens on a cloud GPU and streams to your tab. ${unrealFork(brand)}`,
    start: {
      discipline: 'games',
      format: 'Unreal Engine game',
      placeholder: 'Start a third-person game in a misty forest with a cabin to find',
      examples: [
        'Start a third-person game in a misty pine forest with a cabin to find',
        'Open our team’s Unreal project from GitHub and tell me what is in it',
        'Make a flythrough of the main level and render it at 1080p',
        'Send my Blender rock model into Unreal and scatter it along the path',
      ],
    },
    apps: ['unreal', 'blender'],
    sections: [
      {
        heading: 'Can you run Unreal Engine in a browser?',
        paragraphs: [
          `Not on its own: the Unreal Editor is a desktop application, and drawing it needs a strong GPU. ${brand} runs Epic’s Linux engine on a cloud machine instead. While the agent builds, the machine needs no GPU, and the Screen panel shows the game: the newest map of the level from above, pictures of the models in it, and a Play button once the game is published. Open Unreal Editor moves the project to a machine with an NVIDIA GPU, which draws the editor off screen and streams its picture to your tab over WebRTC. Your device plays the stream and sends your input, so Unreal Engine on a Mac, an iPad, or a Chromebook becomes a matter of opening a page.`,
          `${brand} is not affiliated with Epic Games. Unreal Engine is Epic’s, under Epic’s license to you, which you agree to before you publish a game made with it; see [Epic’s Unreal Engine site](${UNREAL.source}) for its terms.`,
        ],
      },
      {
        heading: 'What the Unreal machine comes with',
        paragraphs: [
          `Unreal Engine builds on ${UNREAL_BUILDS === undefined ? CPU_NAMES : machine(UNREAL_BUILDS)}, and the Unreal Editor opens on a GPU size: ${GPU_LIST}. Opening it saves your work, moves the project to ${UNREAL_EDITOR?.name ?? 'the GPU size'}, and reopens it in the editor in a minute or two; Close Unreal Editor moves it back to building at the lower rate. The Screen panel has two views, which you switch between with a toggle (Alt+1 and Alt+2): Desktop, with the project’s files, Firefox, Blender with a Send to Unreal panel, and a GitHub client with Git LFS; and Game while the agent builds, or Unreal, the editor’s own stream, while the editor is open.`,
        ],
      },
      {
        heading: 'Bring your team’s Unreal project from GitHub',
        paragraphs: [
          'Link the project to your game’s repository and the machine clones it as it starts, with your own GitHub account; the clone stays in your workspace for the next start. The agent reports what it found, the engine version, C++ or Blueprints, plugins, and size, and opens it on your word. A project saved with an older engine opens on the agent’s own branch, so your team’s branches stay as they are; one from a newer engine is refused, since Unreal cannot open it.',
          'C++ modules and plugins with source compile for Linux on the machine. A plugin shipped only as Windows binaries is switched off on the agent’s branch and named. Without a repository, the agent starts you from a Third Person, First Person, Top Down, Vehicle, or Blank template.',
        ],
      },
      {
        heading: 'An AI agent in the Unreal Editor',
        paragraphs: [
          'The agent works in Unreal Engine through Epic’s Unreal MCP, whether or not the editor is open to you, which has over a hundred toolsets: actors, assets, levels, materials, meshes, Blueprints, Sequencer, Control Rig, Niagara, PCG, UI, the log, and more. It inspects with those, builds and renders sequences, and asks before it changes your team’s levels, settings, or assets. It shows the result with tools of its own on the machine: a catalog of the characters and props, turntables, a level flythrough, a 4K still, mood variants, a playtest, and a health report, each a quick glimpse before the full render.',
          `Models come from Blender on the same machine through Send to Unreal, which exports the selection and asks the editor to import it. For a quick browser game with no editor at all, see the [three.js game editor](/three-js-editor/) and [AI game maker](/ai-game-maker/).`,
        ],
      },
      {
        heading: 'Play your Unreal game in a browser',
        paragraphs: [
          'Ask the agent for a link and the running machine packages the project for the web, so anyone can play it in a browser with no machine running; the Share button in the Screen’s header holds the link and stops it. The first publish takes several minutes; after that, each turn of the agent that changed the project publishes it again, so the link always plays the project as it is.',
          'Epic’s web platform is Experimental, so the browser build leaves out Nanite, virtual shadow maps, and hardware ray tracing, and lights with a mobile renderer rather than Lumen. Chrome and Edge on a computer are the browsers it supports, Safari on a Mac works, and phones and tablets show a warning first.',
        ],
      },
      {
        heading: 'Unreal Engine online: time, cost, and limits',
        paragraphs: [
          `A machine takes about two minutes to be ready, Unreal Engine answers about a minute after it starts, and its shaders go on compiling for minutes after that. Unreal Engine saves everything and quits when the machine stops, whether after ${IDLE_SHUTDOWN_MINUTES} idle minutes, at your word, or at eight hours, and the next start reopens what was open.`,
          `Machines spend credits by the minute at the rate the studio shows before one starts; new accounts start with ${START_CREDITS} free credits, and the [pricing page](/pricing/) has the plans. The machine runs Linux, so Windows builds of your game are still packaged on your own computers.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Start a Games project',
        body: 'Pick the Unreal Engine game kind, and link your team’s repository if you have one.',
      },
      {
        title: 'Start Unreal Engine',
        body: 'The machine starts with Unreal Engine installed and clones your repository.',
      },
      {
        title: 'Open the project',
        body: 'The agent describes what it found and opens the project; the Screen shows the level from above and the models in it.',
      },
      {
        title: 'Build with the agent',
        body: 'Ask the agent, which works through Unreal MCP, shows glimpses, and asks before changing your team’s work; open the Unreal Editor on a GPU to work in it yourself.',
      },
      {
        title: 'Share a playable link',
        body: 'Publish to the web and send the link; it updates as the project changes.',
      },
    ],
    faq: [
      {
        question: 'Can I use Unreal Engine on a Mac or Chromebook?',
        answer:
          'Yes, through the browser. Unreal Engine runs on a Linux machine in the cloud; when you open the Unreal Editor, it moves to one with an NVIDIA GPU and your Mac or Chromebook shows its stream, so the computer’s own graphics do not limit it.',
      },
      {
        question: 'Do I need an Epic Games account?',
        answer:
          'No. Unreal starts without one. Signing in to Epic on the machine is only for your own Fab library. Before you publish a game, you agree to Epic’s license in the studio.',
      },
      {
        question: 'Can I open my existing Unreal project?',
        answer: `Yes, from GitHub. The machine clones the linked repository as it starts, and the agent opens the project. A project from an older engine than ${UNREAL.version} opens on the agent’s branch; one from a newer engine cannot be opened.`,
      },
      {
        question: 'Is Blender included with Unreal Engine here?',
        answer:
          'Yes. Every Unreal machine has Blender on its desktop with a Send to Unreal panel that exports the selection and imports it into the open editor.',
      },
      {
        question: 'Can other people play my Unreal game in a browser?',
        answer:
          'Yes. Publishing packages the project for the web and gives a link anyone can play with no account and no machine running, until you stop sharing.',
      },
    ],
    related: [
      'three-js-editor',
      'cloud-workstation',
      'blender-online',
      'blender-mcp',
      'ai-game-maker',
      'make-a-game-with-ai',
      'ai-3d-model-generator',
      'pricing',
    ],
    updated: '2026-12-11',
  },
  {
    slug: 'three-js-editor',
    cluster: 'engines',
    keyword: 'three.js editor',
    title: `Three.js Editor for Games, Driven by AI | ${brand} AI`,
    description:
      'A Three.js game that plays in your browser from the start, edited by an AI agent as you describe it: a character from a picture, a world, rules, and a link.',
    eyebrow: 'Three.js game',
    h1: 'A Three.js editor for games you change by describing them',
    lede: `${brand}’s Three.js app is a game that plays in your browser tab from the moment a Games project starts, and its editor is a conversation: you describe a character, a world, or a rule, and ${brand}’s agent changes the running game in place. It runs in your own browser with no cloud machine, and you can share it as a link anyone can play.`,
    start: {
      discipline: 'games',
      format: 'Three.js game',
      placeholder: 'Make me a fox in a red scarf and a snowy village to run around',
      examples: [
        'Make me a fox in a red scarf and a snowy village to run around in',
        'Turn the world into a neon city at night with a disco ball over the start',
        'Add twenty coins to collect, a score at the top, and a sound for each one',
        'Make the jump higher and floatier and put the camera a bit closer',
      ],
    },
    apps: ['threejs'],
    sections: [
      {
        heading: 'Three.js editor or a game you edit by describing it',
        paragraphs: [
          `If you are after the scene editor that ships with the library itself, that is the [three.js editor](https://threejs.org/editor/), a general tool for placing objects and exporting scenes. ${brand} offers a different way to edit with Three.js: a ready third-person game built on Three.js ${THREE.version}, where you walk, run, and jump as your own character, and every change is made by asking for it.`,
          `The game is running before you type anything, with a stand-in figure in a small world, playable with the keyboard, a gamepad, or touch. Each change you describe lands in that same running game, so you see it and play it at once. ${brand} is not affiliated with the three.js project.`,
        ],
      },
      {
        heading: 'Your character from one picture',
        paragraphs: [
          `Describe a character or bring a picture, and the agent makes one clean picture of it: the whole body, from the front, in a relaxed pose, on a plain background. That picture is built into a rigged 3D character with ${GAME_MOTIONS} motions. The build says what it cost, usually takes under three minutes, and while it runs the picture stands in the world so you can already play.`,
          `For models of objects rather than characters, the same route makes a prop from a picture in about a minute; the [AI 3D model generator](/ai-3d-model-generator/) covers it in depth.`,
        ],
      },
      {
        heading: 'Build the world: shapes, lights, and models',
        paragraphs: [
          `The world is made of things, each a ${GAME_SHAPES}, with a place, a size, a color, and settings such as glow or spin, up to ${game.world.limits.things} things and ${game.world.limits.lights} lights. The look, sky, light, fog, floor, and glow, changes in one step, so “make it a beach at sunset” restyles the world without touching your character. Shapes cost nothing and appear at once; a model built from a picture takes its build.`,
        ],
      },
      {
        heading: 'Rules and sound with scripts',
        paragraphs: [
          `What reacts or changes is a script: coins to collect and a score, a goal, a moving platform, an enemy, a sound when something happens. Scripts are plain JavaScript run inside the game with one object to work with, up to ${game.scripts.limits.count} of them. A script that fails is stopped and its line reported, the agent fixes it, and the rest of the game keeps running. You never have to read the code, but you can ask to see it.`,
        ],
      },
      {
        heading: 'Tune how it plays',
        paragraphs: [
          'Feel is a set of knobs the agent turns when you describe it: walk and run speed, acceleration and braking, jump height, gravity, control in the air, dash, the character’s height, and the camera’s distance and height. “Faster and floatier” changes exactly those knobs and nothing else, and you feel the difference on your next jump.',
        ],
      },
      {
        heading: 'Share a link anyone can play',
        paragraphs: [
          `The Share button at the top of the Screen makes a link anyone can play in a browser without signing in, and the same button stops it. The link always plays the newest version of the game, so a change you make after sharing reaches the people you sent it to; once stopped, it never plays again, and sharing again makes a new link. They play it as you do, with keys or a gamepad on a computer and touch on a phone or tablet. The game is one player for now. For something larger, with levels and a team’s repository, [Unreal Engine online](/unreal-engine-online/) runs the full editor; to start from an idea alone, see the [AI game maker](/ai-game-maker/).`,
        ],
      },
    ],
    steps: [
      {
        title: 'Start a Three.js game',
        body: 'Pick the Three.js game kind; the game is already playable with a stand-in figure.',
      },
      {
        title: 'Make your character',
        body: 'Describe it or bring a picture, and play while it turns into a 3D character.',
      },
      {
        title: 'Shape the world',
        body: 'Ask for a look, places, things, and models; each change appears in the running game.',
      },
      {
        title: 'Add rules and tune',
        body: 'Ask for coins, goals, or enemies, and adjust speed, jump, and camera by feel.',
      },
      {
        title: 'Share it',
        body: 'Press Share and send the link; stop sharing whenever you like.',
      },
    ],
    faq: [
      {
        question: 'Is there a free online three.js editor?',
        answer: `The three.js project hosts its own scene editor on its site. ${brand}’s is a game you edit by describing changes; the game, its world, its scripts, and its tuning need no machine and no generation, while the agent’s turns and any picture or model it builds use credits, each build with its cost said. A new account starts with ${START_CREDITS} free credits.`,
      },
      {
        question: 'Do I need to know JavaScript or three.js?',
        answer:
          'No. You describe what you want and the agent writes the world, the scripts, and the tuning. If you do know JavaScript, you can ask it to show or change a script directly.',
      },
      {
        question: 'Does the game run on a cloud machine?',
        answer:
          'No. It runs in your own browser tab, so it costs no machine time and starts at once. Only the character and model builds run elsewhere, each with its cost said.',
      },
      {
        question: 'Can I play it on a phone or tablet?',
        answer:
          'Yes. The game plays with touch as well as a keyboard or a gamepad, and a shared link opens in any current mobile browser.',
      },
      {
        question: 'What is three.js?',
        answer:
          'An open-source JavaScript library for drawing 3D graphics in web pages. It is what lets this game run in a browser tab without a plugin.',
      },
    ],
    related: ['unreal-engine-online', 'blender-ai', 'ai-game-maker', 'make-a-game-with-ai', 'ai-3d-model-generator', 'ai-rigging', 'pixel-art-generator'],
    updated: '2026-12-25',
  },
  {
    slug: 'cloud-workstation',
    cluster: 'engines',
    keyword: 'cloud workstation',
    title: `Cloud Workstation for 3D, Film, and Games | ${brand} AI`,
    description:
      'Creative apps on cloud workstations with NVIDIA GPUs, streamed to a browser tab: Blender, Unreal Engine, and more, with persistent storage and an AI agent.',
    eyebrow: 'Cloud workstation',
    h1: 'A creative cloud workstation in your browser',
    lede: `${brand}’s cloud workstations are machines in the cloud, with an NVIDIA GPU or without, that each run one creative app, such as Blender, Unreal Engine, or a video editor, and stream it to a browser tab. Your files live on storage that outlives every machine, you pay by the minute only while one runs, and an AI agent can work in the same app beside you.`,
    start: {
      discipline: 'architecture',
      format: 'Interior',
      placeholder: 'A Scandinavian living room, 5 by 7 meters, with morning light from the east',
      examples: [
        'A Scandinavian living room 5 by 7 meters with morning light from the east',
        'Turn my CAD floor plan into a 3D model and render three views',
        'Make a walkable Unreal scene of a small gallery with my paintings on the walls',
        'Render a slow camera move across a kitchen island at dusk',
      ],
    },
    apps: ['blender', 'unreal', 'filmcraft', 'cadcraft'],
    sections: [
      {
        heading: 'What a cloud workstation is, and what these are',
        paragraphs: [
          'A cloud workstation is a powerful computer in a data center that you use over the network: it does the computing, and your own device shows its screen and sends your input. General ones give you a whole desktop to install software on.',
          `${brand}’s are made for creative work. Each machine is started for one app, which opens in your project’s folder and streams into the studio, next to a conversation with an agent that can drive it. There is no remote-desktop client, no machine to configure, and nothing left running by accident. It is part of ${brand}’s [creative AI studio](/creative-ai/).`,
        ],
      },
      {
        heading: 'GPU and CPU machine sizes',
        paragraphs: [
          `You pick a size when an app starts. ${CPU_NAMES} has no GPU, for modeling, layout, editing, and building an Unreal Engine game; the GPU sizes render and open the Unreal Editor:`,
        ],
        bullets: catalog.tiers.map((tier) => `${machine(tier)}.`),
      },
      {
        heading: 'The apps that run on them',
        paragraphs: [
          `Today a machine can run ${MACHINE_APPS}. ${TAB_APPS} also run in your own browser tab with no machine and no credits, for work that needs neither a GPU nor a shell.`,
          `Every app of a project opens the same folder, so a Blender render becomes a FilmCraft edit or a PhotoCraft poster with no exporting between computers. Details per app: [cloud Blender](/cloud-blender/), [Unreal Engine online](/unreal-engine-online/), and the [three.js game editor](/three-js-editor/), which runs in your tab with no machine at all.`,
        ],
      },
      {
        heading: 'Storage that outlives the machine',
        paragraphs: [
          'Your workspace is a volume that persists; machines come and go. Each one mounts only your own directory of it, and every app keeps its work there as the machine stops: Blender its scene, and the Unreal Editor its project and level. The next machine reopens them as they were. Files come in as attachments up to 200 MB each or from Google Drive links of any size, and go out by download, through the library, or to a linked GitHub repository.',
        ],
      },
      {
        heading: 'Billing by the minute, stopping by itself',
        paragraphs: [
          `A running machine spends credits each minute at its size’s rate, which the studio shows in credits an hour, with about how long your balance lasts, before it starts. A GPU machine takes about two minutes to be ready and is not billed until it runs. A machine stops after ${IDLE_SHUTDOWN_MINUTES} minutes without input or a running job, when your credits run out, or after eight hours at a stretch; your account can run as many at once as its credits cover.`,
          `A credit is ${CREDIT_VALUE}. New accounts start with ${START_CREDITS} free credits; then a plan gives more every week, ${PLAN_LIST}, and on a plan you can top up ${TOP_UPS}, extra credits used after the week’s allowance. See [pricing](/pricing/).`,
        ],
      },
      {
        heading: 'How it differs from a general cloud desktop',
        paragraphs: [
          `The machines run Linux, one app each, so they are not a Windows desktop for any software you like: you cannot install a Windows-only program, and Windows builds of an Unreal game are still packaged on your own computers. In return, the apps are installed, updated, and set up for you, files land in one project folder, and each machine streams from the region you pick, ${REGION_CHOICES}, close to you.`,
        ],
      },
    ],
    steps: [
      {
        title: 'Start a project',
        body: 'Pick what you are making; the project gets a folder every app will open.',
      },
      {
        title: 'Start an app on a machine',
        body: 'Choose the app, the size, and the region; the studio shows the rate before it starts.',
      },
      {
        title: 'Work in the stream',
        body: 'Use the app in the Screen panel, or let the agent drive it while you watch and decide.',
      },
      {
        title: 'Hand off and stop',
        body: 'Move work to the next app through the shared folder, then stop the machine or let it stop itself.',
      },
    ],
    faq: [
      {
        question: 'What is a cloud workstation?',
        answer:
          'A high-end computer in a data center that you use remotely: it runs the software and does the rendering, and your device shows its screen. Here each one runs a creative app and streams it to a browser tab.',
      },
      {
        question: 'Which GPUs do the cloud workstations have?',
        answer: `${GPU_LIST}, or ${CPU_NAMES} with no GPU. You choose per machine, and can stop and restart a project on a larger size when the work calls for it.`,
      },
      {
        question: 'Can I install my own software?',
        answer:
          'Not arbitrary software: each machine runs its app, on Linux. Within an app you can add what it allows, such as a Blender add-on from a file, and the agent can install Python packages for the length of a session.',
      },
      {
        question: 'How much does a cloud workstation cost?',
        answer: `Credits by the minute while a machine runs, at the rate shown for its size before it starts; nothing while it is stopped. Machines come with a plan, from ${usd(catalog.plans[0]?.usd ?? 0)} a month.`,
      },
      {
        question: 'Do I need a fast computer for a cloud workstation?',
        answer:
          'No. Your computer plays a video stream in a current Chrome, Edge, Firefox, or Safari and sends your input. A steady connection to the nearest region matters more than the processor or graphics card.',
      },
    ],
    related: ['cloud-blender', 'unreal-engine-online', 'blender-render-farm', 'blender-online', 'three-js-editor', 'vagon-alternative', 'ai-creative-studio', 'pricing'],
    updated: '2026-12-09',
  },
];
