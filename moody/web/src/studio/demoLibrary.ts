/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `library` scene: a short film part way through, whose library is filed as a real
 * film's was before its entries carried a status, so the Library panel's reading of it
 * (`libraryView.ts`) can be seen on the shape it was made for.
 *
 * The art direction section holds four style options and the style chosen, kept as `@style` from
 * option C; one option is marked chosen in the older words (`selected`), two rejected, one
 * unmarked. The cast holds Edda's sheet with no status, the three candidate looks she was chosen
 * from (one chosen, two rejected), and six expressions, each an entry of its own tagged after her
 * (`@edda-joy`) with nothing joining them to her but the tag, as an agent filed them before
 * `variant_of`; and Tomas, a character nobody has chosen a face for yet. Two places are approved by
 * the older flag, and the voices, the storyboard, a take, its cut, and the script as a PDF fill the
 * other sections. The take's cut names what it was made from, which is how the sheet, the look,
 * and the places read as in use.
 *
 * The expressions are drawn here as pictures of their own, a watercolor face in each mood, so the
 * six read apart in the character's dialog.
 * @module
 */
import type { Asset, Media, Project } from '../lib/api';
import { asset, MINUTE, still } from './demoKit';

/** The scene's project. */
export const LIBRARY_PROJECT = 'demo-library';

/** The scene that opens on it. */
export const LIBRARY_SCENE = 'library';

/** The moods the expressions are drawn in: a brow, a mouth, and a cheek's warmth each. */
const MOODS = [
  { tag: 'joy', name: 'Joy', brow: 'M34 40 q8 -5 16 0 M70 40 q8 -5 16 0', mouth: 'M44 82 q16 16 32 0', cheek: 0.55 },
  { tag: 'anger', name: 'Anger', brow: 'M34 36 l16 6 M86 36 l-16 6', mouth: 'M46 88 q14 -8 28 0', cheek: 0.3 },
  { tag: 'fear', name: 'Fear', brow: 'M34 38 q8 -8 16 -2 M70 36 q8 -6 16 2', mouth: 'M52 84 a8 9 0 1 0 16 0 a8 9 0 1 0 -16 0', cheek: 0.1 },
  { tag: 'grief', name: 'Grief', brow: 'M34 34 l16 6 M86 34 l-16 6', mouth: 'M46 90 q14 -10 28 0', cheek: 0.2 },
  { tag: 'doubt', name: 'Doubt', brow: 'M34 40 l16 -2 M70 34 q8 0 16 6', mouth: 'M46 86 l28 -4', cheek: 0.25 },
  { tag: 'calm', name: 'Calm', brow: 'M34 40 q8 -2 16 0 M70 40 q8 -2 16 0', mouth: 'M48 84 q12 5 24 0', cheek: 0.35 },
] as const;

/**
 * A watercolor face in one mood, as a picture the page can draw with no file.
 *
 * @param mood The mood.
 * @returns The picture's address.
 */
function face(mood: (typeof MOODS)[number]): string {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120">
<rect width="120" height="120" fill="#24303a"/>
<path d="M20 120 q40 -34 80 0z" fill="#2f4a5e"/>
<ellipse cx="60" cy="62" rx="32" ry="38" fill="#e7c9ae"/>
<path d="M28 52 q4 -34 32 -36 q30 2 32 36 q-6 -20 -32 -22 q-26 2 -32 22z" fill="#8d8a86"/>
<circle cx="42" cy="72" r="7" fill="#d9826f" opacity="${String(mood.cheek)}"/>
<circle cx="78" cy="72" r="7" fill="#d9826f" opacity="${String(mood.cheek)}"/>
<circle cx="42" cy="52" r="3.2" fill="#2b2b2b"/><circle cx="78" cy="52" r="3.2" fill="#2b2b2b"/>
<path d="${mood.brow}" stroke="#55504a" stroke-width="3" fill="none" stroke-linecap="round"/>
<path d="${mood.mouth}" stroke="#7b3b34" stroke-width="3" fill="none" stroke-linecap="round"/>
</svg>`;
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}

/**
 * A style option's poster as a picture of the library.
 *
 * @param file Its file under `public/media/styles/posters`.
 * @param name The name it is shown under.
 * @returns The file.
 */
const poster = (file: string, name: string): Media => ({ kind: 'image', url: `/media/styles/posters/${file}`, name });

/**
 * The scene's project.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function libraryProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: LIBRARY_PROJECT,
    name: 'The Keeper',
    discipline: 'media',
    format: 'Film & TV',
    pinned: false,
    created_at: new Date(now - 90 * MINUTE).toISOString(),
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: ['Art direction', 'Characters', 'Locations', 'Voices', 'Storyboard', 'Shots', 'Cuts', 'Attachments'],
    plan: [],
    permissions: {},
  };
}

/**
 * The scene's library, oldest first.
 *
 * @param now The time the demo opens at.
 * @returns Its entries.
 */
export function libraryAssets(now: number): Asset[] {
  let minute = 90;
  const at = (): number => {
    minute -= 1;
    return now - minute * MINUTE;
  };
  const entry = (fields: Parameters<typeof asset>[0]): Asset => asset(fields, at());
  const option = (letter: string, file: string, medium: string, status: string | null): Asset =>
    entry({
      id: `demo-library-style-${letter}`,
      section: 'Art direction',
      name: `Style option ${letter.toUpperCase()}, ${medium}`,
      tag: `@style-${letter}`,
      description: medium,
      media: [poster(file, `style-${letter}.webp`)],
      metadata: status === null ? {} : { status },
    });
  return [
    entry({
      id: 'demo-library-script',
      section: 'Attachments',
      name: 'The Keeper, script.pdf',
      tag: '@the-keeper-script',
      description: null,
      media: [{ kind: 'file', url: '/media/preview-lead-sheet.pdf', thumb_url: '/media/preview-lead-sheet.webp', name: 'The Keeper, script.pdf' }],
    }),
    option('a', 'cf-117.webp', 'live action', 'rejected'),
    option('b', 'cf-147.webp', '3D animation', 'rejected'),
    option('c', 'cf-155.webp', 'hand-drawn watercolor', 'selected'),
    option('d', 'cf-165.webp', 'stop-motion', null),
    entry({
      id: 'demo-library-style',
      section: 'Art direction',
      name: 'Style, chosen',
      tag: '@style',
      description: 'Hand-drawn 2D animation: ink outlines, flat watercolor washes, slate blue against warm amber lamplight.',
      media: [poster('cf-155.webp', 'style.webp')],
      metadata: { source: '@style-c', approved: true },
    }),
    ...(['a', 'b', 'c'] as const).map((letter) =>
      entry({
        id: `demo-library-edda-look-${letter}`,
        section: 'Characters',
        name: `Edda, look ${letter.toUpperCase()}`,
        tag: `@edda-look-${letter}`,
        description: null,
        media: [still(letter === 'b' ? 'character-iris.webp' : letter === 'a' ? 'character-mara.webp' : 'character-theo.webp', `edda-look-${letter}.webp`)],
        metadata: { status: letter === 'b' ? 'selected' : 'rejected' },
      }),
    ),
    entry({
      id: 'demo-library-edda',
      section: 'Characters',
      name: 'Edda, the keeper',
      tag: '@edda',
      description: 'Edda, 61, the lighthouse keeper: wiry, weathered, short gray hair, a patched navy sweater; few words, dry.',
      media: [still('character-iris.webp', 'edda-sheet.webp')],
      metadata: { voice: '@edda-voice', approved: false },
    }),
    ...MOODS.map((mood) =>
      entry({
        id: `demo-library-edda-${mood.tag}`,
        section: 'Characters',
        name: `Edda, ${mood.name.toLowerCase()}`,
        tag: `@edda-${mood.tag}`,
        description: null,
        media: [{ kind: 'image', url: face(mood), name: `edda-${mood.tag}.svg` }],
      }),
    ),
    entry({
      id: 'demo-library-tomas',
      section: 'Characters',
      name: 'Tomas, the boatman',
      tag: '@tomas',
      description: 'Tomas, about 45: broad, yellow oilskins; loud and kind.',
      media: [],
    }),
    entry({
      id: 'demo-library-lamp-room',
      section: 'Locations',
      name: 'Lamp room, night',
      tag: '@lamp-room-night',
      description: 'The lamp the only warm light in a blue dark.',
      media: [{ kind: 'image', url: '/media/concept-tower.webp', name: 'lamp-room-night.webp' }],
      metadata: { approved: true, time_of_day: 'night' },
    }),
    entry({
      id: 'demo-library-jetty',
      section: 'Locations',
      name: 'Jetty, dawn',
      tag: '@jetty-dawn',
      description: 'Gray and wide, the sea all around.',
      media: [{ kind: 'image', url: '/media/concept-court.webp', name: 'jetty-dawn.webp' }],
      metadata: { approved: true, time_of_day: 'dawn' },
    }),
    entry({
      id: 'demo-library-voice',
      section: 'Voices',
      name: 'Edda, voice',
      tag: '@edda-voice',
      description: 'Low, dry, unhurried.',
      media: [{ kind: 'audio', url: '/media/preview-theme.m4a', name: 'edda-voice.m4a' }],
    }),
    entry({
      id: 'demo-library-board',
      section: 'Storyboard',
      name: '01, the storm',
      tag: '@p1-c01-board',
      description: null,
      media: [{ kind: 'image', url: '/media/preview-boards-poster.webp', name: 'p1-c01-board.webp' }],
      metadata: { approved: true },
    }),
    entry({
      id: 'demo-library-take',
      section: 'Shots',
      name: '01, the storm, take 1',
      tag: '@p1-c01',
      description: null,
      media: [{ kind: 'video', url: '/media/preview-cut.mp4', thumb_url: '/media/preview-cut-poster.webp', name: 'p1-c01.mp4' }],
    }),
    entry({
      id: 'demo-library-cut',
      section: 'Cuts',
      name: 'The Keeper, opening',
      tag: '@keeper-opening',
      description: null,
      media: [{ kind: 'video', url: '/media/preview-cut.mp4', thumb_url: '/media/preview-cut-poster.webp', name: 'keeper-opening.mp4' }],
      metadata: {
        source: '@p1-c01',
        references: ['@edda', '@edda-look-b', '@lamp-room-night', '@jetty-dawn', '@p1-c01-board', '@edda-voice'],
      },
    }),
  ];
}
