/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Games and 3D: games made with an agent, 3D models, pixel art, textures, and rigs.
 *
 * Every figure that is a product fact is read where the product keeps it, so a page cannot drift
 * from what the studio does: credits and plans from the catalog, an app's version from its catalog
 * entry, and a Three.js game's limits and its character's clips from `moody/game.json`, the table
 * the game's program and the control plane read too.
 * @module
 */
import game from '../../../../game.json';
import { brand, catalog, findApp, type Plan } from '../../lib/catalog';
import { creditCount, usd } from '../../lib/format';
import type { ContentPage } from '../types';

/** Joins a list the way a sentence does, with the serial comma: `idle, walk, run, and jump`. */
const listFormat = new Intl.ListFormat('en-US', { type: 'conjunction' });

/** The credits a new account starts with, as a phrase: `500 free credits`. */
const FREE_CREDITS = `${creditCount(catalog.signup_credits)} free credits`;

/** The monthly plan that costs least, which the pricing answers name as where plans start. */
const FIRST_PLAN = catalog.plans.reduce<Plan | undefined>(
  (least, plan) => (least === undefined || plan.usd < least.usd ? plan : least),
  undefined,
);

/** Where the monthly plans start, as a clause that ends a sentence: `plans start at $20 a month for 2,000 credits`. */
const PLANS_FROM =
  FIRST_PLAN === undefined
    ? 'a monthly plan adds more'
    : `plans start at ${usd(FIRST_PLAN.usd)} a month for ${creditCount(FIRST_PLAN.credits)} credits`;

/** Joins a list of alternatives the way a sentence does: `T4, L4, or A10`. */
const choiceFormat = new Intl.ListFormat('en-US', { type: 'disjunction' });

/** The GPUs a machine can carry, as a choice: `T4, L4, or A10`. */
const GPUS = choiceFormat.format(catalog.tiers.flatMap((tier) => (tier.gpu === null ? [] : [tier.gpu])));

/** The clips a Three.js game's character is built with, as a list: `idle, walk, run, and jump`. */
const CLIPS = listFormat.format(game.character.input.animations);

/** The most things a Three.js game's world holds. */
const THINGS = game.world.limits.things;

/** The most lights a Three.js game's world holds. */
const LIGHTS = game.world.limits.lights;

/** The most scripts a Three.js game runs. */
const SCRIPTS = game.scripts.limits.count;

/** The largest a Three.js game's script may be, in kilobytes. */
const SCRIPT_KB = game.scripts.limits.bytes / 1024;

/**
 * An app's name with the version the catalog lists, as a sentence names it.
 *
 * @param id The app's catalog id.
 * @returns Text such as `Blender 5.2 LTS`, or the bare name where the catalog gives no version.
 * @throws An `Error` where the catalog no longer lists the app, so a page cannot name one it dropped.
 */
function versioned(id: string): string {
  const app = findApp(id);
  if (app === undefined) {
    throw new Error(`The games pages name the app ${id}, which the catalog does not list.`);
  }
  return app.version === '' ? app.name : `${app.name} ${app.version}`;
}

/** The cluster's pages, in the order its hub and the footer list them. */
export const gamePages: readonly ContentPage[] = [
  {
    slug: 'ai-game-maker',
    cluster: 'games',
    keyword: 'ai game maker',
    title: `AI Game Maker: Make a Playable Browser Game | ${brand} AI`,
    description: `Describe a game and ${brand}’s agent builds it with you: a Three.js game that plays in your browser at once, with your own 3D character and a link to share.`,
    eyebrow: 'AI game maker',
    h1: 'AI game maker: describe a game, then play it in your browser',
    lede: `${brand} is an AI game maker: you describe a game, and its agent builds it with you as a Three.js game that plays in your browser from the first minute, with your own 3D character walking, running, and jumping through a world whose look, rules, and sound change as you ask. Bigger games run in Unreal Engine on a cloud GPU, with the same agent at work.`,
    start: {
      discipline: 'games',
      format: 'Three.js game',
      placeholder: 'A fox in a red scarf collecting acorns in a foggy pine forest',
      examples: [
        'Make me a game where I play as a tin robot collecting glowing batteries on floating platforms',
        'A neon city at night where my cat Biscuit races to a rooftop goal before a timer runs out',
        'A beach at sunset with a lighthouse, a raft that moves between islands, and a score for every shell',
        'Turn this drawing of my daughter’s dragon into the hero and give it a castle courtyard to explore',
      ],
    },
    apps: ['threejs', 'unreal', 'blender'],
    sections: [
      {
        heading: 'An AI game generator that starts playable',
        paragraphs: [
          'A Games project of the kind Three.js game is a game from the moment it exists: a stand-in figure in a small world of stairs, a ramp, stepping stones, and walls, already running on the Screen panel and already playable. Everything you ask for after that changes this one game, in place, while you keep playing it. The agent never hands you a file to run somewhere else.',
          `The game runs in your browser tab on [Three.js](https://threejs.org), the open-source 3D library for the web (${brand} is not affiliated with its authors), so it needs no download, no install, and no cloud machine of its own. You play with W A S D or the arrow keys, Space to jump, and Shift to dash; with a gamepad’s sticks and buttons; or by touch, where a joystick appears under your left thumb and two buttons jump and dash. The [Three.js editor](/three-js-editor/) page shows the app itself, and [${brand}’s creative studio](/creative-ai/) the rest of what the agent makes.`,
        ],
      },
      {
        heading: 'Play as your own character',
        paragraphs: [
          'The game opens by asking who you want to play as. Name or describe the character (“a fox in a red scarf”, “a tin robot”, “my dog Biscuit”) or upload a picture of them. The agent first draws one clean picture to the rules a 3D build needs: one character, the whole body from head to feet, seen from the front, in a relaxed A-pose with the arms away from the body, on a plain light background, holding nothing. A photo or a busy drawing is redrawn that way, with yours kept as the reference.',
          `Then it builds the character in 3D from that picture: a model with its own skeleton and ${CLIPS} clips, which the game swaps in for the picture when it is ready, usually within a few minutes. You approve the build first, on a card that shows its price in credits. While it builds, the picture stands in the world and you can already run around with it. How the skeleton gets there is on the [AI rigging](/ai-rigging/) page.`,
        ],
      },
      {
        heading: 'What this AI game creator can change',
        paragraphs: ['Ask in plain words, and the agent turns each request into a change you see in the running game:'],
        bullets: [
          'The look: sky, horizon, fog, sunlight and where it comes from, the floor, its grid, and a glow for neon, so “make it a rainy night” is one change.',
          `Things in the world: blocks, ramps, spheres, columns, cones, rings, lights, and standing pictures, up to ${THINGS} things and ${LIGHTS} lights, each with its color, metal, roughness, and opacity, and a spin or a bob if you like.`,
          'Models from a picture: a statue, a car, or a creature, built in 3D from one generated image and placed where you say, priced on its card before it runs.',
          `Rules: coins and a score, a moving platform, a switch that opens a gate, an enemy, a goal, written as up to ${SCRIPTS} small scripts that run inside the game.`,
          'Sound: music and effects from audio files you generate, and short tones for pickups and switches.',
          'The feel: walking and running speed, acceleration, braking, jump height, gravity, control in the air, the dash, the character’s height, and where the camera sits.',
        ],
      },
      {
        heading: 'Share your game with a link',
        paragraphs: [
          'When you want someone else to play, press Share at the top of the Screen. It makes a link anyone can open and play without an account, on a desktop with keys or a gamepad, or on a phone with the same touch controls you have. The link plays the game as it stands when it is opened, so later changes reach it too; stopping sharing turns it off, and sharing again makes a new link.',
          'Each person who opens the link plays on their own: a game here has one player, and playing together online is not there yet.',
        ],
      },
      {
        heading: 'Bigger games: an AI game builder in Unreal Engine',
        paragraphs: [
          `For a larger game, pick the kind Unreal Engine game. It runs ${versioned('unreal')} on a cloud machine with an NVIDIA GPU, streamed to your tab, starting from one of Unreal’s templates (Third Person, First Person, Top Down, Vehicle, or Blank) or from your team’s game on GitHub. You sign in to your own Epic account on the machine, or make a free one there; ${brand} is not affiliated with Epic Games. Blender runs beside the editor on the same machine.`,
          'The agent works in the open editor through Epic’s Unreal MCP tools, which reach actors, materials, Blueprints, Sequencer, Niagara, and more, and shows its work with turntables, flythroughs, and playtests. When you ask for a link, it publishes the project for the browser, so anyone can play it with no machine running. The machine is billed by the minute while it runs; the [Unreal Engine online](/unreal-engine-online/) page covers how it starts.',
        ],
      },
      {
        heading: 'The limits of an AI game maker today',
        paragraphs: ['What to expect before you start, so nothing surprises you later:'],
        bullets: [
          'One player per game, and no online multiplayer yet.',
          `A Three.js game is a third-person 3D game made of shapes, models, pictures, and scripts, within ${THINGS} things, ${LIGHTS} lights, and ${SCRIPTS} scripts of up to ${SCRIPT_KB} KB each.`,
          'A character is only as good as its picture: a build can fail, which keeps the picture in the game, or come back without its skeleton, so the figure slides instead of walking. The agent says which happened and offers a cleaner picture.',
          'A project’s kind is set when it starts: a Three.js game does not turn into an Unreal project later.',
        ],
      },
    ],
    steps: [
      { title: 'Start a Three.js game', body: 'Type your idea in the prompt box, or start a Games project and pick Three.js game. It is playable on the Screen at once.' },
      { title: 'Say who you play as', body: 'Describe your character or upload a picture. The agent draws a clean version and asks you to approve the 3D build at its price.' },
      { title: 'Ask for the world and rules', body: 'Name the place, the mood, and what there is to do. Each change lands in the running game, and the agent says what you will find.' },
      { title: 'Tune the feel', body: 'Say how it should feel to play, such as faster, floatier, or with the camera closer, and play again.' },
      { title: 'Share the link', body: 'Press Share at the top of the Screen and send the link. Anyone can play it in a browser without signing in.' },
    ],
    faq: [
      {
        question: 'Is there a free AI game maker?',
        answer: `${brand} starts every new account with ${FREE_CREDITS} and no card. The Three.js game runs in your browser, so the game itself needs no cloud machine; credits pay for the agent’s work, the pictures it generates, and each 3D build, which you approve with its price first. When the starting credits run out, ${PLANS_FROM}.`,
      },
      {
        question: 'Do I need to know how to code?',
        answer: 'No. You describe what you want and the agent writes whatever the game needs, including the small JavaScript scripts behind scores, platforms, and goals. If a script fails, the game switches it off, names it, and keeps running, and the agent fixes the line and writes it again.',
      },
      {
        question: 'Can AI make a whole game by itself?',
        answer: 'It can make a small, complete game: your character, a world, things to collect, a goal, enemies, and sound, playable and shareable. You still decide what the game is and whether it is fun, and the agent asks you at each step that is yours. A large game with many levels and systems is a longer project, best done in Unreal Engine, step by step.',
      },
      {
        question: 'Can I play it on a phone or an iPad?',
        answer: 'Yes. The game draws its own touch controls: a joystick where your left thumb lands, a drag on the right half to turn the camera, and buttons to jump and dash. Shared links play the same way on a phone, and the studio itself works in a current version of Chrome, Edge, Firefox, or Safari.',
      },
      {
        question: 'Should I make my game in Three.js or Unreal Engine?',
        answer: 'Pick Three.js for a game that plays at once in a browser and shares as a link, with no machine of its own to rent while you work on it. Pick Unreal Engine for bigger worlds, Unreal’s templates and tools, or a team’s existing project, on a cloud GPU billed by the minute. The [guide to making a game with AI](/make-a-game-with-ai/) walks through the Three.js path step by step.',
      },
      {
        question: 'Can I bring my own art or 3D models?',
        answer: 'Yes. Attach pictures or GLB models to a message, and each is kept in the project’s library: a picture can guide the character or stand in the world, and a GLB can be placed as a thing. A model made in Blender reaches the game the same way, kept in the library from Blender’s export, as the [AI 3D model generator](/ai-3d-model-generator/) page explains.',
      },
    ],
    related: [
      'make-a-game-with-ai',
      'ai-3d-model-generator',
      'ai-rigging',
      'pixel-art-generator',
      'three-js-editor',
      'unreal-engine-online',
      'blender-mcp',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'make-a-game-with-ai',
    cluster: 'games',
    keyword: 'make a game with ai',
    title: `Make a Game with AI, Step by Step, No Code | ${brand} AI`,
    description: `How to make a game with AI in ${brand}: start a Three.js game, describe your character, ask for the world and rules, and share a link. No code needed.`,
    eyebrow: 'How to',
    h1: 'How to make a game with AI, step by step, without writing code',
    lede: `To make a game with AI in ${brand}, start a Three.js game, tell the agent who your character is, and ask for the world and rules you want in plain words. The agent draws the character, builds it in 3D, writes the game’s scripts, and changes the game in your browser while you play it; you approve anything that costs credits, and you share the result with a link.`,
    start: {
      discipline: 'games',
      format: 'Three.js game',
      placeholder: 'I want to play as a frog knight hopping across lily pads to a castle',
      examples: [
        'A snowy mountain where my penguin slides down ramps and collects fish before the timer ends',
        'Here is a drawing of my character: make her explore a desert temple with moving platforms',
        'A cozy village at sunset where I deliver letters to five glowing mailboxes',
        'A space station with low gravity, neon lights, and a point for every star I catch',
      ],
    },
    apps: ['threejs'],
    sections: [
      {
        heading: 'What you need to make a game with AI',
        paragraphs: [
          `A computer, tablet, or phone with a current version of Chrome, Edge, Firefox, or Safari, and an account; new accounts start with ${FREE_CREDITS} and no card. There is nothing to install, no game engine to learn, and no graphics card to own: the game runs in your browser tab, and the pictures and 3D builds are made in the cloud.`,
          'An idea helps, and it can be small: a character, a place, and one thing to do there. A picture of the character is optional, whether a photo, a drawing, or a quick sketch.',
        ],
      },
      {
        heading: 'Who does what: you and the AI',
        paragraphs: ['Making a game here is a conversation in which you direct and the agent builds. The split holds at every step:'],
        bullets: [
          'You decide who the character is, what the world looks like, what there is to do, how it should feel, and when it is done.',
          'You approve every step that spends credits on a build, such as the character’s 3D model or a model of a prop, on a card that shows the price before anything runs.',
          'The agent makes the clean character picture, starts the 3D build, sets the world’s look, places things, writes the scripts for rules and sound, tunes the numbers, and checks its work against a picture of the game.',
          'You play: the game is on your screen the whole time, so you judge each change by playing it and say what to change next.',
        ],
      },
      {
        heading: 'Step 1: start a Three.js game project',
        paragraphs: [
          'Choose Games and then the kind Three.js game, or type your idea into the prompt box on this page, which opens that kind for you. The project opens with the game already running: a stand-in figure in a small world of stairs, a ramp, stepping stones, and walls. Try it right away with W A S D or the arrow keys, Space to jump, and Shift to dash, or with a gamepad or touch.',
          'The agent opens with one question, “Who is your character?”, with a box to name or describe them and a button to upload a picture.',
        ],
      },
      {
        heading: 'Step 2: describe your character, or upload a picture',
        paragraphs: [
          'Write a few words (“a tin robot on one wheel”, “a frog knight with a leaf cape”) or add a picture. The agent turns either into one clean picture, because the 3D model is made from everything in it:',
          `Then it asks you to approve the build, with its price. What comes back is your character as a 3D model with a skeleton and ${CLIPS} clips, and it replaces the picture in the game on its own, usually within a few minutes. Until then the picture stands in for it, hopping as you move, so you never wait to play.`,
        ],
        bullets: [
          'One character, since a second figure would become part of the first.',
          'The whole body, head to feet, since what is cut off is guessed and the feet carry the walk.',
          'Seen from the front, in a relaxed A-pose with the arms away from the body, so the skeleton can find each limb.',
          'A plain, light background and empty hands, since a sword or a bag would fuse to the hand.',
        ],
      },
      {
        heading: 'Step 3: build the world and the rules in plain words',
        paragraphs: ['Every request becomes one change to the running game. A few things you might type, and what the agent does with each:'],
        bullets: [
          '“Make it a neon city at night”: the sky darkens, colors and lights change, and the glow turns on, all in one change.',
          '“Put a disco ball over the start”: a mirrored sphere that spins, made of shapes, so it needs no generation and appears at once.',
          '“Add a statue of my cat next to the stairs”: a picture of it, then a 3D model built from that picture and placed there, once you approve its price.',
          '“Coins to collect and a score”: a short script that places the coins, counts them, and shows the score at the top of the screen.',
          '“A platform that moves between the two towers”: a script that moves it and carries you along when you stand on it.',
          `“Add some music”: a track from the [AI music generator](/ai-music-generator/), looped in the game by a script, and pickups that play a [generated sound effect](/ai-sound-effects-generator/).`,
        ],
      },
      {
        heading: 'Step 4: tune how the game feels',
        paragraphs: [
          'Describe the feel and the agent sets the numbers behind it: “jump higher and run faster”, “less floaty”, “stop sliding when I let go”, “bring the camera closer”. It changes only what you asked for, among walking and running speed, acceleration, braking, jump height, gravity, control in the air, the dash and its cooldown, the character’s height and facing, and the camera’s distance and height. Play again, and keep going until it feels right.',
        ],
      },
      {
        heading: 'Step 5: share the game, then keep improving it',
        paragraphs: [
          'Press Share at the top of the Screen for a link anyone can play in a browser, without an account and on a phone too. Changes you make later reach whoever opens the link next, and you can stop sharing at any time.',
          `To go further, stand a [pixel-art sign or creature](/pixel-art-generator/) in the world, place a [model made in Blender](/ai-3d-model-generator/), or read how the [AI game maker](/ai-game-maker/) handles bigger games in Unreal Engine. Games are one of the things [${brand}’s creative studio](/creative-ai/) makes.`,
        ],
      },
    ],
    steps: [
      { title: 'Start the project', body: 'Pick Games, then Three.js game. The game is playable at once.' },
      { title: 'Name your character', body: 'Describe them or upload a picture, then approve the 3D build at its price.' },
      { title: 'Ask for changes', body: 'Say what the world, the rules, and the sound should be, one request at a time.' },
      { title: 'Play and tune', body: 'Play each change, and describe how it should feel when it does not feel right yet.' },
      { title: 'Share', body: 'Press Share and send the link to anyone.' },
    ],
    faq: [
      {
        question: 'Can I make a game with AI for free?',
        answer: `New accounts start with ${FREE_CREDITS} and no card. The game runs in your browser, so the game itself needs no machine rented while you work on it; credits pay for the agent’s turns, the pictures it generates, and the 3D builds you approve. With your own Anthropic key in Settings, Anthropic bills you for the agent’s Claude model instead. After the starting credits, ${PLANS_FROM}.`,
      },
      {
        question: 'How long does it take to make a game with AI?',
        answer: 'The game is playable the moment the project opens. Changes to the world, the rules, and the feel appear as soon as the agent makes them, and a character’s 3D build usually takes a few minutes. Most of the time goes to playing and deciding what to change next.',
      },
      {
        question: 'Do I need to know a game engine or a programming language?',
        answer: 'No. You never open an editor or read code: you say what you want, the agent makes the change, and you see it in the game. The scripts it writes are there to read if you are curious, and it explains them in plain words when you ask.',
      },
      {
        question: 'Can I use my own drawing or photo as the main character?',
        answer: 'Yes. Upload it when the game asks who your character is. The agent redraws it as one clean, full-body picture in an A-pose on a plain background, with yours as the reference, because that is the picture a 3D build works from; your original stays in the library.',
      },
      {
        question: 'Can I make a multiplayer game?',
        answer: 'Not yet. A Three.js game has one player, and everyone who opens your shared link plays their own run of it. Levels, enemies, and goals are all possible within that one-player game.',
      },
      {
        question: 'What if the AI gets something wrong?',
        answer: 'Say what is wrong in your own words and it changes it again. A build that fails leaves the picture in the game and can be tried again, a script that breaks is switched off and named while the rest keeps running, and “put it back” returns the world or any setting to how it started.',
      },
    ],
    related: [
      'ai-game-maker',
      'ai-3d-model-generator',
      'pixel-art-generator',
      'ai-texture-generator',
      'three-js-editor',
      'ai-music-generator',
      'ai-sound-effects-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-3d-model-generator',
    cluster: 'games',
    keyword: 'ai 3d model generator',
    title: `AI 3D Model Generator: Text and Image to 3D | ${brand} AI`,
    description: `Generate 3D models from text or images: ${brand}’s agent builds them in Blender or runs image-to-3D models, then exports GLB, FBX, OBJ, STL, or USD.`,
    eyebrow: 'AI 3D models',
    h1: 'AI 3D model generator: from words or pictures to a model you can open in Blender',
    lede: `${brand} generates 3D models in two ways: its agent builds the model in ${versioned('blender')} on a cloud machine by writing Python, at real size and from your words and reference pictures, or it runs a text-to-3D or image-to-3D model from fal’s catalog with your approval and finishes the result in Blender. Either way you keep the .blend and get files to use elsewhere, such as GLB, FBX, OBJ, STL, or USD.`,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'A low-poly wooden treasure chest, 60 cm wide, as a GLB for my web game',
      examples: [
        'Turn this photo of my grandmother’s teapot into a 3D model I can print 15 cm tall',
        'A sci-fi cargo crate, 1 by 1 by 1.2 meters, with panel lines and baked textures, as an FBX for Unreal',
        'A mushroom house for a cozy game, from this sketch, with a front and a side view first',
        'A chess knight 6 cm tall, checked for my resin printer, as an STL',
      ],
    },
    apps: ['blender', 'threejs', 'unreal'],
    sections: [
      {
        heading: 'Two ways to generate a 3D model with AI',
        paragraphs: ['The two routes suit different things, and the agent recommends one with a reason before it starts:'],
        bullets: [
          'Modeled in Blender: objects whose sizes matter and whose geometry should stay clean and editable, such as furniture, products, buildings, props, vehicles, and game pieces. Every part is made from coordinates in meters, so changing a number and running the script again changes the model.',
          'Generated by a 3D model: organic shapes that are hard to build from parts, such as creatures, statues, and stylized characters, made from one picture or a few views and then checked and finished in Blender.',
        ],
      },
      {
        heading: 'Text to 3D: describe it, see it, then build it',
        paragraphs: [
          'Start with words: “a weathered wooden treasure chest with iron bands, 60 cm wide”. The agent usually makes pictures of it first with image generation, because a picture is quick to change and settles the design before any 3D work. Once you pick one, the model is built from it, by script in Blender or with a 3D model that works from the picture.',
          'fal’s catalog holds text-to-3D and image-to-3D models from several makers and gains new ones every week, so the agent searches it for the job rather than picking from memory, reads the model’s inputs and price, and asks you to approve the run on a card with that price. You can also name a model you want, and the agent finds and runs that one.',
        ],
      },
      {
        heading: 'Image to 3D: a photo or a drawing as the source',
        paragraphs: [
          'Upload a photo, a drawing, or a product shot, or pick a generated image from the project’s library. An image-to-3D model reads the shape from the picture and invents what it cannot see, so the picture decides the result: one object, whole, seen from the front or three-quarters, on a plain light background. A busy photo is usually redrawn that way first, with yours as the reference, and where you have several views of one object, a multi-view model can use them all.',
          'Pictures also guide modeling by hand in Blender: a front or side view stands in the viewport as a reference to build over, and a photo with one known measurement in it sets the scale. The agent never takes a size from a picture that has no known length in it.',
          `In a [Three.js game](/ai-game-maker/), image to 3D is a single request: “a statue of my cat by the stairs” becomes a picture, then a model built from it and placed in the world, with the picture standing in until the model arrives.`,
        ],
      },
      {
        heading: 'Modeled in Blender by an agent you can watch',
        paragraphs: [
          `The agent drives ${versioned('blender')} by writing Python scripts and running them in the Blender window streamed to your browser, so you watch each object appear and can take the mouse at any time. One unit is one meter, every script prints the sizes it made, and the agent reads those numbers before it shows you a picture. Form and light are judged first on a plain gray clay model; materials go on once you approve the shape.`,
          `It asks before it assumes a size you did not give, before saving over your work, and before any export someone will print or build from. Previews are small, quick renders called glimpses; a full render runs only on your yes, with its minutes said first. The [Blender AI](/blender-ai/) page covers this way of working, and with your own Claude or another MCP client you can drive the same Blender through [Blender MCP](/blender-mcp/).`,
        ],
      },
      {
        heading: 'Files you get: GLB, FBX, OBJ, STL, and USD',
        paragraphs: [
          'Every model stays in the project’s folder as a .blend, and the agent writes the format the destination needs, asking first which engine, viewer, or printer it is for:',
          `Procedural materials made of Blender’s nodes do not travel in any of these files; baked into pictures on a UV map, they do, as the [AI texture generator](/ai-texture-generator/) page explains. A finished GLB can also turn in a 3D viewer right in the conversation. Blender’s files stay in the project folder, and a model made from a picture is kept in the library beside the picture it came from.`,
        ],
        bullets: [
          'GLB or glTF for the web, 3D viewers, and a Three.js game, with size, base color, and baked textures inside.',
          'FBX for game engines such as Unity and Unreal Engine, armatures and animation included.',
          'OBJ, PLY, and USD or USDZ for other 3D tools.',
          'STL in millimeters for a 3D printer.',
        ],
      },
      {
        heading: 'Image to STL: a model ready for 3D printing',
        paragraphs: [
          'For a print, the agent asks for the model’s real size, the process (a filament printer wants walls of about 0.8 mm or more, resin about 0.5 mm), and your printer’s bed. Its print check reports the size in millimeters, the volume, the triangle count, open and non-manifold edges, faces with no area, separate shells, and inward-facing normals, and calls the model printable only when those are clean. A mesh from an image-to-3D model, or an STL you bring, can be repaired into one closed solid and checked again. Wall thickness and overhangs are not measured by the check, so the agent tells you what it modeled.',
        ],
      },
      {
        heading: 'Limits of AI 3D generation here',
        paragraphs: [`What ${brand}’s 3D work does not do yet, so you can plan around it:`],
        bullets: [
          'No asset library: Blender comes with no ready-made people, trees, cars, or furniture, so those are modeled, generated, or brought in by you.',
          'The agent does not sculpt with brushes or paint by hand, which needs a hand on the window; you can take over Blender for that.',
          'A generated mesh can be dense, uneven, or wrong where the picture showed nothing, so the agent checks it in Blender before calling it done.',
          `Rigging and animation are their own step: see [AI rigging](/ai-rigging/), and [${brand}’s creative studio](/creative-ai/) for everything else the agent makes.`,
        ],
      },
    ],
    steps: [
      { title: 'Describe or upload', body: 'Say what the object is, how big it is, and what it is for, or add a photo or a drawing.' },
      { title: 'Agree on the design', body: 'Pick from pictures of it, and agree whether it is modeled in Blender or generated from a picture.' },
      { title: 'Build and check', body: 'The agent builds it, reads its sizes back, and shows you a clay glimpse, then the materials.' },
      { title: 'Export', body: 'Name the destination, and the agent writes the GLB, FBX, STL, or other file and keeps the .blend.' },
    ],
    faq: [
      {
        question: 'Is there a free AI 3D model generator?',
        answer: `New accounts start with ${FREE_CREDITS} and no card. A Blender machine is billed by the minute it runs, at its tier’s rate, and a text-to-3D or image-to-3D run is priced by its model, shown on a card before you approve it. When the starting credits run out, ${PLANS_FROM}.`,
      },
      {
        question: 'Can AI turn a photo into a 3D model?',
        answer: 'Yes, with an image-to-3D model run from fal’s catalog. It sees only what the photo shows, so the back and hidden sides are inferred: a clean, whole view on a plain background works best, and several views of the same object work better. The agent then checks the result in Blender and sets its real scale before export.',
      },
      {
        question: 'What is the difference between text to 3D and image to 3D?',
        answer: 'Text to 3D starts from a description; image to 3D starts from a picture. Here a description usually becomes a picture first, which you approve, because a picture is quicker to change than a model and gives the 3D step one clear thing to match.',
      },
      {
        question: 'Can I edit the model after it is generated?',
        answer: 'Yes. The .blend stays in your project and opens on the next machine, and you can ask the agent for changes or take the mouse yourself. Models built by script are the easiest to change: a size is a number in the script, run again.',
      },
      {
        question: 'Are the models game-ready?',
        answer: 'They can be. The agent can unwrap UVs, bake materials into textures, make lighter levels of detail, and bake a detailed copy’s surface into a normal map for a low-poly model, then export FBX or GLB at real scale. Tell it which engine the asset is for, since that decides the format and the scale.',
      },
      {
        question: 'Do I need a powerful computer for 3D?',
        answer: `No. Blender runs on a cloud machine and streams to your browser, so your device only plays the stream. Full renders run on a machine with an NVIDIA GPU (${GPUS}) when a job needs one.`,
      },
    ],
    related: [
      'ai-rigging',
      'ai-texture-generator',
      'ai-game-maker',
      'blender-ai',
      'blender-mcp',
      'blender-online',
      'ai-image-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'pixel-art-generator',
    cluster: 'games',
    keyword: 'pixel art generator',
    title: `Pixel Art Generator: Sprites and Game Art | ${brand} AI`,
    description: `Generate pixel art sprites, tiles, and icons from a prompt and your references, then clean them to a true grid and palette with ${brand}’s agent and PhotoCraft.`,
    eyebrow: 'Pixel art',
    h1: 'Pixel art generator for sprites, tiles, and game art',
    lede: `${brand} makes pixel art in two passes: image generation draws the sprite, tile, icon, or scene from your prompt and reference pictures, and its agent then makes the picture pixel-true, scaled down to a real grid, held to a palette, cut out to transparency, and touched up pixel by pixel in PhotoCraft. The result is a PNG for any engine, or a picture standing in the world of a ${brand} Three.js game.`,
    start: {
      discipline: 'art',
      format: 'Illustration',
      placeholder: 'A 32 by 32 pixel knight sprite, side view, 16 colors, dark outline',
      examples: [
        'A top-down 16 by 16 grass, dirt, and stone tileset in a warm 12-color palette',
        'Four poses of this character as 48 by 48 sprites, matching the reference I uploaded',
        'An isometric pixel-art bakery with a striped awning, for a cozy farming game',
        'Turn this photo of my cat into a 64 by 64 pixel-art portrait with a dark outline',
      ],
    },
    apps: ['photocraft', 'threejs'],
    sections: [
      {
        heading: 'How the AI pixel art generator works',
        paragraphs: [
          'Describe what you want and how it should look: the subject, the view (side-on, top-down, or isometric), the size of the grid (16 by 16, 32 by 32, 64 by 64), the number of colors, and whether it has an outline. The pictures come from Google’s Nano Banana Pro, guided by up to 14 reference images, or ByteDance’s Seedream 5.5, guided by up to 10; any other image model in fal’s catalog can be run when you name it. A picture takes seconds, and you pick from the results.',
          `References keep a style and a character steady. A sprite or a palette you already have goes into the project’s library under a tag, and every later prompt names it, so a new pose or a new enemy is drawn in the same hand. The [AI image generator](/ai-image-generator/) page covers the image models in more depth.`,
        ],
      },
      {
        heading: 'From a generated picture to true pixel art',
        paragraphs: [
          'An image model paints pixel art rather than placing pixels. Its result is a large picture, around two thousand pixels on the long side, whose “pixels” are drawn blocks that drift off a grid, with soft edges and more shades than the style allows. So the second pass matters. The agent’s workspace has Python with Pillow, NumPy, and OpenCV, which it can use to:',
        ],
        bullets: [
          'Scale the picture down to the grid you asked for, one color per cell, so every edge stays hard.',
          'Hold it to a palette: a number of colors, or the exact colors you give as codes.',
          'Scale it back up by whole numbers (4×, 8×) for a crisp preview or a store page.',
          'Cut a sheet of poses into frames of equal size, or lay frames out on a sheet.',
        ],
      },
      {
        heading: 'Pixel-level cleanup in PhotoCraft',
        paragraphs: [
          'For the last pixels, the agent opens PhotoCraft, a layered image editor that runs on a cloud machine in your tab and is billed by the minute while it runs. There it can:',
          'You can take the controls in PhotoCraft at any moment and fix a pixel yourself. The same editor retouches photos and composites, as the [AI image editor](/ai-image-editor/) page shows.',
        ],
        bullets: [
          'Remove the background in one step, leaving the sprite on transparency.',
          'Select every pixel of one exact color and fill it with a color from your palette.',
          'Paint single pixels with a small, hard brush to fix a stray shade or close an outline.',
          'Crop to the sprite, set the canvas to an exact size, and export a PNG that keeps its transparency.',
        ],
      },
      {
        heading: 'Sprites, sprite sheets, and tiles',
        paragraphs: [
          'A character is drawn first as one reference image you approve, then each pose or view is generated with that reference, so the outfit, colors, and proportions carry over. Frames of an animation, such as a walk cycle, are the hardest part: generated frames do not line up the way hand-drawn ones do, so expect to pick, regenerate, and fix frames by hand, and keep cycles short.',
          `For tiles, ask for a tileable surface (grass, stone, water, bricks) seen straight on. A generated tile is not guaranteed to meet itself at the edges, so the agent repeats it to check and shows you the result; one that shows a seam is generated again or fixed by hand. The [AI texture generator](/ai-texture-generator/) covers tileable surfaces for 3D.`,
        ],
      },
      {
        heading: 'Pixel art in a Three.js game',
        paragraphs: [
          `A ${brand} [Three.js game](/ai-game-maker/) is a 3D game, and pixel art goes into it as pictures: a sign, a tree, a ghost, or a shopkeeper stands in the world as a cutout that always turns to face the camera, the way sprites stood in early 3D games. The game cuts a plain background away by itself and draws the picture smoothly, so a sprite enlarged by whole numbers first keeps its hard pixels best.`,
          'Your main character works differently: the game builds a 3D model from the character’s picture, so a pixel-art hero becomes a 3D figure made from that picture, with the picture standing in only while it builds. Floors and blocks in the game are colored shapes rather than tiled images, so tilesets are for the engine you use elsewhere.',
        ],
      },
      {
        heading: 'Exporting pixel art for your game engine',
        paragraphs: [
          `Sprites leave as PNG files with transparency, at their true size and, if you want, enlarged copies; sheets come with their frame size and count, so an engine can slice them. Tell the agent which engine the art is for, such as Unity, Unreal Engine, or a web game, and the size it draws at, and it sizes and names the files to match. Everything stays in the project’s library, where each picture keeps its tag for the next prompt, inside [${brand}’s creative studio](/creative-ai/).`,
        ],
      },
    ],
    steps: [
      { title: 'Set the style', body: 'Name the subject, the view, the grid size, and the palette, and add any reference art.' },
      { title: 'Generate and pick', body: 'Choose among the generated pictures, or ask for another round with notes.' },
      { title: 'Make it pixel-true', body: 'The agent scales the picture to the grid and holds it to the palette.' },
      { title: 'Clean and cut out', body: 'Stray pixels and the background are fixed in PhotoCraft.' },
      { title: 'Export or place', body: 'Download the PNGs, or stand them in the world of your Three.js game.' },
    ],
    faq: [
      {
        question: 'Is there a free pixel art generator?',
        answer: `New accounts start with ${FREE_CREDITS} and no card. Each generated picture is priced as it runs, and the machines the cleanup uses are billed by the minute while they run. When the starting credits run out, ${PLANS_FROM}.`,
      },
      {
        question: 'Can AI make sprite sheets?',
        answer: 'It can draw poses and frames guided by your character’s reference, and the agent can lay them out on a sheet of equal cells. Keeping frames consistent is the weak point of image models, so a walk cycle usually needs some frames redrawn or touched up by hand.',
      },
      {
        question: 'Can I turn a photo into pixel art?',
        answer: 'Yes. Your photo goes in as a reference, an image model redraws it in the pixel style you describe, and the agent snaps the result to a grid and a palette. Faces and fine detail simplify a lot at 32 by 32, so a larger grid keeps more of a likeness.',
      },
      {
        question: 'What size is the pixel art?',
        answer: 'Whatever grid you ask for. The generated picture is large, and the agent reduces it to the true size, such as 16 by 16 for an icon or 64 by 64 for a character, and gives you enlarged copies as well.',
      },
      {
        question: 'Can I make a 2D pixel-art game?',
        answer: `The game ${brand} builds in your browser is a third-person 3D game, where pixel art stands in the world as pictures. For a 2D game, the sprites and tiles made here leave as PNG files for the 2D engine you use. The guide to [making a game with AI](/make-a-game-with-ai/) shows what the browser game can do.`,
      },
      {
        question: 'Can the agent match my existing art style?',
        answer: 'Add a few pieces of your art to the library, and they guide every prompt as references. Giving the exact palette as color codes keeps the colors identical after the cleanup pass.',
      },
    ],
    related: [
      'ai-texture-generator',
      'ai-game-maker',
      'make-a-game-with-ai',
      'ai-image-generator',
      'ai-image-editor',
      'ai-art-generator',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-texture-generator',
    cluster: 'games',
    keyword: 'ai texture generator',
    title: `AI Texture Generator: Textures and PBR Materials | ${brand} AI`,
    description: `Make textures and PBR materials with AI: generated surface images and Blender shader nodes, baked to color, roughness, and normal maps for GLB or FBX.`,
    eyebrow: 'AI textures',
    h1: 'AI texture generator for seamless textures and PBR materials',
    lede: `${brand} makes textures in two ways: image generation paints a surface picture from your prompt and references, which its agent lays on a model at a real size in meters, and the agent builds procedural materials from Blender’s shader nodes, which have no edge where a seam could show. For use outside Blender, it bakes either one into color, roughness, and normal maps on the model’s UV map and exports them in a GLB or FBX.`,
    start: {
      discipline: 'art',
      format: '3D object',
      placeholder: 'A tileable mossy cobblestone texture, 1 meter square, with color, roughness, and normal maps',
      examples: [
        'Weathered oak floorboards, 14 cm wide, as a material on this room and baked for Unreal',
        'A seamless sci-fi metal panel texture with bolts and scratches for a 2 by 2 meter wall',
        'Bake the look of my high-poly rock onto a low-poly version and export it as a GLB',
        'Match the fabric in this photo and put it on the armchair I uploaded',
      ],
    },
    apps: ['blender', 'photocraft', 'unreal'],
    sections: [
      {
        heading: 'Seamless texture images from a prompt',
        paragraphs: [
          'Describe the surface the way a material library would: “mossy cobblestone, seen straight down, flat even light, no shadows, no perspective, tileable”. Straight-on and evenly lit matters, because a texture that carries its own shadows and vanishing lines looks wrong on every face it covers. A photo of the real surface, a swatch, or your concept art can go in as a reference for the image model to match.',
          'An image model does not guarantee a tile: the left edge of a picture may not meet the right. So the agent lays the picture across a surface at the size you state (a 40 cm paving stone, a 2 m stretch of bark) and shows you a quick render of it repeating, where a seam would show; a picture that does not tile is generated again.',
        ],
      },
      {
        heading: 'Procedural materials built from shader nodes',
        paragraphs: [
          `In ${versioned('blender')}, the agent writes materials as node trees by script: a Principled BSDF fed by noise, brick, and wave textures, scaled in meters, so a board is 14 cm wide because the script says so. The pattern is computed from the surface’s position in space rather than read from a picture, so it has no seam to hide and no resolution to run out of, and every value stays a number you can ask to change.`,
          'The agent starts from measured recipes and tells you the numbers it used:',
        ],
        bullets: [
          'Plaster at roughness 0.85, with a fine noise as a 1 mm bump that shows only in grazing light.',
          'Concrete at 0.7, with soft clouds in the color and small pits as a 2 mm bump.',
          'Wood boards at 0.45, with grain stretched along each board and joints of 2 mm.',
          'Anodized metal, glass, woven fabric, glazed ceramic, and semi-gloss paint, each with its own settings.',
        ],
      },
      {
        heading: 'From material to PBR texture maps',
        paragraphs: [
          'Node materials render in Blender but do not leave it: a GLB or an FBX carries plain values. To take a material to a game engine or the web, the agent first gives the model a clean UV map (a smart projection for hard parts, an angle-based unwrap along seams for organic shapes), checks that no two faces share the same texels, and then bakes the look into pictures at the size you choose, such as 1024 or 2048 pixels:',
          'The exported GLB carries all three inside one file, as its base color, metal-roughness, and normal textures. The agent reads the bake’s numbers to catch the two failures that give no error: parts of a map that were never written, and normals facing away from the surface.',
        ],
        bullets: [
          'Base color: the surface’s own color, without light.',
          'Roughness: how glossy or matte each point is.',
          'Normal: the small bumps and grooves, which can also be baked from a detailed high-poly copy onto a light low-poly model.',
        ],
      },
      {
        heading: 'Retouching texture images in PhotoCraft',
        paragraphs: [
          `A texture picture can be finished in PhotoCraft before it goes on a model: color and contrast set with adjustment layers that stay editable, a stray object or a repeat that draws the eye removed with the healing brush, the clone stamp, or content-aware fill, and the file exported as PNG, JPEG, or TIFF at the size the engine wants. The same editor cleans [pixel art](/pixel-art-generator/) down to single pixels.`,
        ],
      },
      {
        heading: 'Textures and materials in Unreal Engine',
        paragraphs: [
          `For a game in Unreal Engine, the agent can inspect and edit materials in the open editor through Epic’s Unreal MCP tools, and models with their baked textures come over from the Blender that runs beside the editor on the same cloud machine, in one shared project folder. See [Unreal Engine online](/unreal-engine-online/) for how that machine starts and runs.`,
        ],
      },
      {
        heading: 'What this texture generator does not do',
        paragraphs: [`Where ${brand}’s texture work stops today:`],
        bullets: [
          'It does not paint on a model by hand: brush painting needs a hand on the window, so the agent works with nodes, bakes, and pictures, and Blender is there for you to paint in yourself.',
          'No material or texture packs are installed; every surface is generated, built from nodes, or brought in by you.',
          'A generated texture is a picture, not a measured scan, so its color and scale are judged by eye in a render rather than taken as physical data.',
          `Pictures over 4096 pixels slow renders down, and the agent’s health check flags them. The [AI 3D model generator](/ai-3d-model-generator/) and [${brand}’s creative studio](/creative-ai/) pages cover the models these textures go on.`,
        ],
      },
    ],
    steps: [
      { title: 'Describe the surface', body: 'Say what it is, its real size, and where it goes, with a reference photo if you have one.' },
      { title: 'Generate or build', body: 'The agent generates a texture picture, builds a node material, or both, and shows you the options.' },
      { title: 'See it on a model', body: 'It goes on a surface or your model in Blender at real scale, shown in a quick render.' },
      { title: 'Bake and export', body: 'Color, roughness, and normal maps are baked on the UV map and exported in a GLB or FBX.' },
    ],
    faq: [
      {
        question: 'Is there a free AI texture generator?',
        answer: `New accounts start with ${FREE_CREDITS} and no card. A generated picture is priced as it runs, and Blender’s machine is billed by the minute it runs. When the starting credits run out, ${PLANS_FROM}.`,
      },
      {
        question: 'Are AI-generated textures seamless?',
        answer: 'Procedural ones are, since they are computed from the surface rather than repeated. A generated picture may or may not tile; the agent checks it repeated across a surface and makes it again when a seam shows.',
      },
      {
        question: 'Can it make normal, roughness, and color maps?',
        answer: 'Yes, by baking in Blender: from a material built of nodes or pictures, or from a detailed copy of the model onto a simpler one. The maps are PNG files, and the GLB export carries them inside.',
      },
      {
        question: 'What resolution are the textures?',
        answer: 'Baked maps are the size you choose; 1024 or 2048 pixels square suits most game assets. A generated picture is around two thousand pixels on its long side, and the agent can enlarge one with an upscale model from fal’s catalog when you need more.',
      },
      {
        question: 'Can I use these textures in Unity or Unreal Engine?',
        answer: 'Yes. The model goes out as FBX for a game engine or GLB for the web, with its maps beside it or inside it; tell the agent the engine so it sets the scale and the format to match.',
      },
      {
        question: 'What is the difference between a texture and a material?',
        answer: 'A texture is a picture or a pattern; a material is the whole description of a surface, its color, roughness, metalness, bumps, and transparency, and it can use several textures. Game engines usually take a material as a set of PBR textures, which is what baking produces.',
      },
    ],
    related: [
      'ai-3d-model-generator',
      'pixel-art-generator',
      'ai-rigging',
      'blender-ai',
      'ai-image-generator',
      'unreal-engine-online',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
  {
    slug: 'ai-rigging',
    cluster: 'games',
    keyword: 'ai rigging',
    title: `AI Rigging: Rig 3D Characters in Blender | ${brand} AI`,
    description: `AI rigging in ${brand}: a game character built with its skeleton and ${CLIPS} clips, or an agent that rigs and skins models in Blender.`,
    eyebrow: 'AI rigging',
    h1: 'AI rigging: skeletons, skin weights, and clips for 3D characters',
    lede: `${brand} rigs 3D characters in two ways: a Three.js game’s character is built from one picture into a model that arrives with its own skeleton and ${CLIPS} clips, and for any other model its agent writes Python that builds the armature, weights the skin, and sets up IK in Blender, then checks by numbers that the mesh follows the bones. You judge how it bends, and automatic weights are a starting point, not a finished rig.`,
    start: {
      discipline: 'games',
      format: 'Game assets',
      placeholder: 'Rig my knight character for Unity, with idle and walk clips, as an FBX',
      examples: [
        'Build a rigged 3D character from this drawing of a fox, arms out, for my web game',
        'Give each of the spider’s eight legs a two-bone IK rig and key a walk loop',
        'Make a blink and a smile as shape keys on my character’s head and export a GLB',
        'Rig the robot I uploaded so its arm picks up the box at frame 20',
      ],
    },
    apps: ['blender', 'threejs', 'unreal'],
    sections: [
      {
        heading: 'Auto rigging a game character from one picture',
        paragraphs: [
          'In a Three.js game, the character you describe or upload is drawn as one clean picture and built into a rigged, animated model by an image-to-3D service in a single step, which you approve with its price. The game plays its clips as you move: standing idle, walking at a light push of the stick, running, and jumping.',
          `The picture decides whether the rig works. The skeleton is fitted to the limbs the build can tell apart, so the arms must be held away from the body in a relaxed A-pose; arms against the sides fuse to the body and cannot swing. Anything held in a hand fuses to it, and feet that are cut off are guessed. When a model comes back without its skeleton, the game shows a figure that slides instead of walking, and the agent says so and offers a cleaner picture. The guide to [making a game with AI](/make-a-game-with-ai/) covers the rest of that game.`,
        ],
      },
      {
        heading: 'Rigging in Blender with Python',
        paragraphs: [
          'For a model that is not a game character, or one that needs more control, the agent rigs in Blender by writing scripts that run in the window you watch. It can:',
          'After each step it reads the result back as numbers rather than trusting a picture: which vertex groups exist, where the skin’s lowest point sits as the foot lifts, and how far a limb falls short of its IK target. A target out of reach is missed without a warning, so that distance is how a bad pose gets caught.',
        ],
        bullets: [
          'Build an armature bone by bone from points on the model, with control bones that carry no weight.',
          'Bind the mesh with automatic weights, which adds the armature to it and spreads each bone’s influence.',
          'Set up IK chains with pole targets that decide which way a knee or an elbow points.',
          'Add constraints, such as Child Of to let a hand pick up a cup at a chosen frame.',
          'Add shape keys for what bones cannot do, such as a blink or a smile, and drivers that tie values together.',
          'Bake constraints into plain keyframes before export, and reuse one action across several objects in the NLA.',
        ],
      },
      {
        heading: 'Rigging models made with image to 3D',
        paragraphs: [
          `In a Games project of the kind Game assets, a character goes from a picture to a 3D model through an image-to-3D model in fal’s catalog and is finished in Blender. Some models in that catalog return a mesh that is already rigged, and the agent can search for one and run it with your approval at its listed price; otherwise the Blender rig above is the next step. Either way, a generated mesh needs checking where it bends, since its surface was not laid out with joints in mind. The [AI 3D model generator](/ai-3d-model-generator/) page covers how those models are made.`,
        ],
      },
      {
        heading: 'Exporting a rig: FBX, GLB, and USD',
        paragraphs: ['Each format keeps a different part of a rig, so the agent picks the export by where the character is going:'],
        bullets: [
          'FBX for game engines, written without the extra leaf bones Blender adds by default, carrying the armature, skin, shape keys, and action.',
          'GLB for the web and three.js, with armature, skin, shape keys, and clips; a GLB rig opens in its rest pose with its clip in a muted track, which the agent plays when it brings one back in.',
          'USD with animation turned on in the export, since by default it writes only the current frame.',
          'OBJ and Alembic carry no armature, so they suit motion nobody will edit again.',
        ],
      },
      {
        heading: 'Characters and Control Rig in Unreal Engine',
        paragraphs: [
          `On a cloud machine with ${versioned('unreal')}, the agent reaches Control Rig, Sequencer, and the rest of the editor through Epic’s Unreal MCP tools, and its own tools lay a skeletal mesh’s animations side by side on one sheet and film a character with a camera move. Rigged models come over as FBX from the Blender that runs beside the editor. [Unreal Engine online](/unreal-engine-online/) covers that machine.`,
        ],
      },
      {
        heading: 'What AI rigging here does not promise',
        paragraphs: ['Rigging is where automatic tools most often need a person’s eye, so here is where the agent stops:'],
        bullets: [
          'No face rig recipe: the agent has no tested method for a full facial rig, says so before trying one, and works in small steps it checks.',
          'No hand-acted performance: it keys loops, steps, and camera moves, but acting a character frame by frame is not one of its recipes.',
          'Automatic weights are a start: shoulders, hips, and hands often need their weights adjusted, which you can paint yourself in the Blender window or ask the agent to change by script.',
          `The [Blender AI](/blender-ai/) page covers the rest of the agent’s Blender work, and [${brand}’s creative studio](/creative-ai/) everything else it makes.`,
        ],
      },
    ],
    steps: [
      { title: 'Bring the model', body: 'Start from a game character’s picture, a generated model, a model you upload, or one built in Blender.' },
      { title: 'Place the skeleton', body: 'The agent builds the armature from points on the model and shows it to you.' },
      { title: 'Weight and test', body: 'It binds the skin, poses the rig, and checks by numbers that the mesh follows.' },
      { title: 'Export', body: 'Name the engine, and the agent writes FBX or GLB and confirms what the file kept.' },
    ],
    faq: [
      {
        question: 'Can AI rig a character automatically?',
        answer: 'Yes, in two places. A Three.js game’s character comes back from its build with a skeleton and its clips already in it, and the agent can bind any other mesh in Blender with automatic weights in one step. Both are automatic starts; how well the result bends depends on the model and still needs your eye.',
      },
      {
        question: 'Is AI rigging free?',
        answer: `New accounts start with ${FREE_CREDITS} and no card. A game character’s build is priced on its card before it runs, and rigging in Blender runs on a machine billed by the minute. When the starting credits run out, ${PLANS_FROM}.`,
      },
      {
        question: 'Which file format should I use for a rigged character?',
        answer: 'FBX for Unity, Unreal Engine, and most game engines; GLB for the web and three.js. Tell the agent where the character is going, and it sets the export options that keep the armature and the animation.',
      },
      {
        question: 'Can it animate my character too?',
        answer: `A game character arrives with ${CLIPS} clips. In Blender the agent keys loops, steps, and moves on a rig, bakes IK into keys, and reuses actions; acting out a full performance by hand is not one of its recipes, and it says so.`,
      },
      {
        question: 'Can I fix the rig myself?',
        answer: 'Yes. Blender runs in your browser as an ordinary Blender window: take the mouse to paint weights, move bones, or pose the rig, save, and the agent continues from the saved file.',
      },
      {
        question: 'Do I need to install Blender?',
        answer: `No. ${versioned('blender')} runs on a cloud machine and streams to your browser tab. With your own AI agent, you can also drive that Blender over [Blender MCP](/blender-mcp/).`,
      },
    ],
    related: [
      'ai-3d-model-generator',
      'ai-game-maker',
      'ai-texture-generator',
      'blender-ai',
      'blender-mcp',
      'text-to-animation',
      'unreal-engine-online',
      'creative-ai',
    ],
    updated: '2026-12-09',
  },
];
