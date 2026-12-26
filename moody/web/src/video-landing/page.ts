/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the AI video maker page says: its address and head, the seven example videos, the example
 * prompts, the steps, and the questions, in one place the page, its head, and the sitemap read.
 *
 * The page is where ads about making short videos land, so it promises only what the motion skill
 * does (`moody/skills/motion`): a typed idea becomes a narrated vertical video, drawn in one of
 * seven styles or in a look the visitor describes, with the script, the voice, and the plan shown
 * for a yes before anything is drawn. A prompt starts a new project in the Animation discipline
 * with the Motion graphics format, which is the project the skill opens in. One of the seven styles
 * chosen in the prompt box travels inside the prompt, in words the visitor can read before sending
 * ({@link composePrompt}); a style of the style library (`StyleExplorer.tsx`) travels beside it, as
 * the address's `style` (`studio/deeplink.ts`).
 *
 * Every fact here is the product's: the starting credits and plan prices are the catalog's, the
 * lengths are the files', and the examples' topics and their sources are listed where the videos
 * were made. Nothing claims views, results, ratings, or customers.
 * @module
 */
import { brand, catalog } from '../lib/catalog';
import { creditCount, usd } from '../lib/format';
import { FREE_COVER } from '../site/content/free';

/** The page's slug, at the root of the site. */
export const VIDEO_SLUG = 'ai-video-maker';

/** The page's path, as every link to it is written. */
export const VIDEO_PATH = `/${VIDEO_SLUG}/`;

/** The search term the page answers, as a link to it shows it. */
export const VIDEO_LABEL = 'AI video maker';

/** The page's document title, at most 60 characters. */
export const VIDEO_TITLE = `AI Video Maker: Type an Idea, Get a Video With Voice | ${brand}`;

/** The page's meta description, at most 160 characters. */
export const VIDEO_DESCRIPTION = `Type an idea, and ${brand} writes, voices, and animates a short vertical video. Start from seven styles or describe your own. Free to start, no card needed.`;

/** When the page's copy last changed, for the sitemap and its structured data. */
export const VIDEO_UPDATED = '2026-12-09';

/** When the example videos were made, for their structured data. */
export const EXAMPLES_MADE = '2026-12-07';

/** The discipline a new video project starts in. */
export const VIDEO_DISCIPLINE = 'animation';

/** The discipline's format whose first reply opens the motion skill. */
export const VIDEO_FORMAT = 'Motion graphics';

/** Where the example videos and their posters are served. */
const MEDIA = '/media/motion';

/** One of the seven starting styles. */
export interface VideoStyle {
  /** The style's identifier, as the motion skill names it. */
  id: string;
  /** Its name. */
  name: string;
  /** What it looks like, in a few words. */
  look: string;
}

/** The seven starting styles, in the order the examples show them. */
export const STYLES: readonly VideoStyle[] = [
  { id: 'theater', name: 'Paper Theater', look: 'cut-paper puppets on a little stage' },
  { id: 'shadow', name: 'Shadow Play', look: 'silhouettes against a glowing sky' },
  { id: 'map', name: 'Map Story', look: 'an old paper map with routes that draw themselves' },
  { id: 'board', name: 'Evidence Board', look: 'photos, notes, and red string on a corkboard' },
  { id: 'sketch', name: 'Whiteboard Sketch', look: 'a hand drawing on a whiteboard' },
  { id: 'chart', name: 'Chart Story', look: 'bars and numbers that build as they are said' },
  { id: 'words', name: 'Bold Words', look: 'big words landing one by one' },
];

/**
 * Finds a style by its identifier.
 *
 * @param id The identifier.
 * @returns The style, or `undefined` for an identifier no style has.
 */
export function findStyle(id: string): VideoStyle | undefined {
  return STYLES.find((style) => style.id === id);
}

/** One of the example videos. */
export interface ExampleVideo {
  /** The file's name, without its extension, under `public/media/motion/`. */
  file: string;
  /** Its style's identifier ({@link STYLES}). */
  style: string;
  /** What it is about, in a few words. */
  topic: string;
  /** What happens in it, for a reader who cannot see it. */
  description: string;
  /** Its length in seconds. */
  seconds: number;
  /** A color drawn from its picture, which tints its card. */
  tint: string;
}

/** The seven example videos, one per style. */
export const EXAMPLES: readonly ExampleVideo[] = [
  {
    file: 'theater-cat-mayor',
    style: 'theater',
    topic: 'Stubbs, the cat who was mayor',
    description:
      'Paper puppets act out the story of Stubbs, a cat who was the honorary mayor of Talkeetna, Alaska, for about twenty years and kept to the town\'s general store.',
    seconds: 16.7,
    tint: '#d9a441',
  },
  {
    file: 'shadow-hachiko',
    style: 'shadow',
    topic: 'Hachikō, the dog who waited',
    description:
      'A dog in silhouette waits at a lamp-lit station under the moon. The voice tells how Hachikō met his owner at Shibuya Station every evening, and kept coming back for years after his owner died, until 1935.',
    seconds: 18.8,
    tint: '#6f86c9',
  },
  {
    file: 'map-around-the-world',
    style: 'map',
    topic: 'The first trip around the world',
    description:
      'On an old paper map, a red route traces the voyage that left Spain in 1519 with five ships, and the one ship, the Victoria, that came home in 1522, three years later.',
    seconds: 17.0,
    tint: '#c9503c',
  },
  {
    file: 'board-mary-celeste',
    style: 'board',
    topic: 'The ship found with no one aboard',
    description:
      'Clippings, notes, and red string on a corkboard lay out the mystery of the Mary Celeste, found adrift in 1872 with six months of food aboard, her lifeboat missing, and all ten people gone.',
    seconds: 17.1,
    tint: '#c8894a',
  },
  {
    file: 'sketch-blue-sky',
    style: 'sketch',
    topic: 'Why the sky is blue',
    description:
      'A hand draws on a whiteboard to explain why the sky is blue: air scatters blue light much more than red, and at sunset the light crosses more air, so the red is what is left.',
    seconds: 17.4,
    tint: '#3d7be0',
  },
  {
    file: 'chart-deadliest-animal',
    style: 'chart',
    topic: 'The animal that kills the most people',
    description:
      'Bars build on the words as the voice compares sharks, which killed 12 people in 2025, with snakes and with mosquitoes, whose malaria killed about 610,000 people in 2024. The sources are shown on screen.',
    seconds: 15.4,
    tint: '#2bb673',
  },
  {
    file: 'words-half-of-you',
    style: 'words',
    topic: 'How much of you is bacteria',
    description:
      'Big white and pink words land on a dark screen, one phrase at a time: by cell count, about half of your body is not you, but bacteria, about 38 trillion of them.',
    seconds: 15.3,
    tint: '#ff4f8b',
  },
];

/** The example the hero's phone plays, muted and looping. */
export const HERO_EXAMPLE: ExampleVideo = EXAMPLES[0] ?? {
  file: 'theater-cat-mayor',
  style: 'theater',
  topic: '',
  description: '',
  seconds: 0,
  tint: '#d9a441',
};

/**
 * The address of an example's video.
 *
 * @param example The example.
 * @returns Its path under the site.
 */
export function videoSrc(example: ExampleVideo): string {
  return `${MEDIA}/${example.file}.mp4`;
}

/**
 * The address of an example's poster.
 *
 * @param example The example.
 * @returns Its path under the site.
 */
export function posterSrc(example: ExampleVideo): string {
  return `${MEDIA}/${example.file}-poster.webp`;
}

/**
 * A length in seconds as a clock reads it.
 *
 * @param seconds The length.
 * @returns The length as `m:ss`, rounded to the second.
 */
export function clock(seconds: number): string {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
}

/** Ideas the hero offers as chips, each a whole prompt. */
export const IDEAS: readonly string[] = [
  'Why do cats purr?',
  'The story of the first pizza',
  'How a volcano erupts',
  'Three wild facts about octopuses',
];

/** A look a visitor can describe in words, shown beside a picture of it. */
export interface CustomLook {
  /** The prompt the chip fills the box with. */
  prompt: string;
  /** The short name under its picture. */
  label: string;
  /** The picture, under `public/media/landing/`. */
  image: string;
}

/** Looks beyond the seven styles, described in words. */
export const CUSTOM_LOOKS: readonly CustomLook[] = [
  {
    label: 'Soft watercolor',
    prompt: 'A bedtime story about the moon, painted in soft watercolor, like a picture book.',
    image: 'art-watercolor',
  },
  {
    label: 'Clay figures',
    prompt: 'How bees make honey, with bright clay figures and a cheerful voice.',
    image: 'art-clay',
  },
  {
    label: 'Black-and-white noir',
    prompt: 'A one-minute mystery in black-and-white noir, rain on the windows, one red umbrella.',
    image: 'art-noir',
  },
];

/**
 * The prompt a new project carries: the visitor's words, with the style they chose named after
 * them, so what the agent reads is what the box showed.
 *
 * @param idea What the visitor typed.
 * @param styleId The chosen style's identifier, or an empty string for a look of their own.
 * @returns The prompt, or an empty string where there is neither an idea nor a style, which the
 *   app then asks for.
 */
export function composePrompt(idea: string, styleId: string): string {
  const text = idea.trim();
  const style = findStyle(styleId);
  if (style === undefined) {
    return text;
  }
  return text === '' ? `A short video in the ${style.name} style.` : `${text}\n\nStyle: ${style.name}.`;
}

/** One step of how it works. */
export interface Step {
  /** The step, in a few words. */
  title: string;
  /** What happens in it. */
  body: string;
}

/** How a video is made, in three steps. */
export const STEPS: readonly Step[] = [
  {
    title: 'Type your idea',
    body: 'One line is enough: a fact, a story, a how-to, or a script you already have.',
  },
  {
    title: `${brand} makes it`,
    body: 'It writes the script, gives it a voice, and animates every scene to the words. You say yes at each step.',
  },
  {
    title: 'Ask for changes',
    body: 'Say what to change in plain words: a line, the voice, the look. You get a new version to watch.',
  },
];

/** Something a visitor can make. */
export interface Use {
  /** The kind of video. */
  title: string;
  /** An example of it, in a few words. */
  body: string;
}

/** What people make, in a few words each. */
export const USES: readonly Use[] = [
  { title: 'Explainers', body: 'How things work, step by step.' },
  { title: 'Stories', body: 'Fables, legends, and true tales.' },
  { title: 'Fun facts', body: 'Numbers and surprises that stick.' },
  { title: 'History', body: 'Voyages, mysteries, and big days.' },
  { title: 'Product videos', body: 'What it does, in under a minute.' },
  { title: 'School topics', body: 'A lesson your class will remember.' },
];

/** A question the page answers. */
export interface Question {
  /** The question, as a visitor would ask it. */
  question: string;
  /** The answer. */
  answer: string;
}

/** The price of the cheapest monthly plan, or `null` where the catalog lists none. */
const lowestPlan = catalog.plans.reduce<number | null>((low, plan) => (low === null || plan.usd < low ? plan.usd : low), null);

/** The questions, answered from the product. */
export const QUESTIONS: readonly Question[] = [
  {
    question: 'How much does it cost?',
    answer: `Every new account starts with ${creditCount(catalog.signup_credits)} free credits, and no card is needed. ${FREE_COVER} Longer videos come with a plan${
      lowestPlan === null ? '' : `, from ${usd(lowestPlan)} a month`
    }. A video’s card shows its price before it is made, and a voice’s result says what it cost.`,
  },
  {
    question: 'How long can a video be?',
    answer:
      'As long as your story needs. There is no set limit. The examples on this page run 15 to 19 seconds.',
  },
  {
    question: 'What voices can I use?',
    answer: `${brand} plays you three voices reading your first line, and you pick one. You can also use a recording of your own voice.`,
  },
  {
    question: 'What size are the videos?',
    answer:
      'Vertical, 1080 by 1920, made for phone screens. Ask for a wide video, 1920 by 1080, if you need one. You download it as an MP4 file.',
  },
  {
    question: 'Can I change the video?',
    answer:
      'Yes. You approve the script and the plan before anything is drawn, and after that you can ask for any change in plain words.',
  },
  {
    question: 'Are the facts checked?',
    answer:
      'Yes. Every date, number, and place is checked before it is said, and a chart shows its source on screen.',
  },
  {
    question: 'Does it post the video for me?',
    answer: `No. ${brand} gives you the video file and the words to post with it. You post it where you like.`,
  },
];
