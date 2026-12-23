/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `away` scenes: the film after the person chose how it opens, ending on the message the
 * agent left once they had gone (an `away` event, `AwayMessage.tsx`): where the work stood, the two
 * frames it tried, next steps, and what the work was charged. `away` is the small piece of work,
 * with three steps; `away-crew` a larger one, with a note on the cut and the first shot's take card
 * (`demoTake.ts`) as well, and two steps.
 *
 * The frames are the demo's own artwork, kept in the film's library as the control plane keeps
 * what the agent makes, since the event names them by their entries.
 * @module
 */
import type { Asset, AwayData, Media } from '../lib/api';
import { asset, SECOND, still, type Scheduled } from './demoKit';
import { firstShotCard } from './demoTake';

/** The scene of the small piece of work. */
const AWAY_SCENE = 'away';
/** The scene of the larger one. */
const CREW_SCENE = 'away-crew';

/** The two frames the agent tried, each with its entry. */
const FRAMES: readonly { id: string; tag: string; name: string; description: string; media: Media }[] = [
  {
    id: 'a-opening-flats',
    tag: '@opening-flats',
    name: 'Opening, the flats',
    description: 'The first half of the wide opening: the violet flats at dusk.',
    media: still('discipline-experiences.webp', 'opening-flats.png'),
  },
  {
    id: 'a-opening-city',
    tag: '@opening-city',
    name: 'Opening, the city',
    description: 'The second half of the wide opening: Spire City graded to the same dusk.',
    media: { kind: 'image', url: '/media/preview-shot-graded.webp', name: 'opening-city.png' },
  },
];

/**
 * The library entries the scene adds to the film.
 *
 * @param scene The demo's scene, or `null` for none.
 * @param at When they were made.
 * @returns The two frames in an `away` scene, else none.
 */
export function awayAssets(scene: string | null, at: number): Asset[] {
  return scene === AWAY_SCENE || scene === CREW_SCENE
    ? FRAMES.map(({ media, ...entry }) => asset({ ...entry, section: 'Cuts', media: [media] }, at))
    : [];
}

/** The frames as an `away` event names them. */
const PICTURES = FRAMES.map((frame) => ({ asset_id: frame.id, tag: frame.tag, name: frame.name }));

/** What each scene's message carries. */
const MESSAGES: Readonly<Record<string, AwayData>> = {
  [AWAY_SCENE]: {
    text: 'We left off on the wide opening, so I tried your cut from the flats into the city, with @spire-city graded to the same dusk. The sky now carries across, but the cut still lands hard: the flats are all open air and the city is packed. I would soften that before anything else.',
    pictures: PICTURES,
    notes: [],
    take: null,
    options: [
      { label: 'Hold the flats longer and push in toward the peaks', note: 'The eye is already moving when the city arrives.' },
      { label: 'Add a shot between them, the city small on the horizon', note: 'Bridges the two, but the opening gets slower.' },
      { label: 'Keep the picture and try a first pass of sound', note: 'Wind on the flats that turns into the hum of the city.' },
    ],
    credits: 42,
  },
  [CREW_SCENE]: {
    text: 'We left off on the wide opening, so I took it a step further: the cut into the city, and a first take of what follows, @mara at the door of @glasshouse. Both frames sit in one dusk now, but the jump from open flats to a packed city is still hard. The take is written and not made yet, so change any beat you like.',
    pictures: PICTURES,
    notes: [
      {
        title: 'Why the cut lands hard',
        text: 'The flats have one horizon and two small figures. The city has dozens of verticals and no single place to look.\n\n- Hold the flats until the figures have walked a third of the frame.\n- Open the city on the tall spire alone, then let the fog uncover the rest.',
      },
    ],
    take: 'away-take',
    options: [
      { label: 'Open the city on the tall spire alone', note: 'One thing to look at as the flats end.' },
      { label: 'Cut from the city straight to Mara at the door', note: 'Faster, though the glasshouse arrives without warning.' },
    ],
    credits: 310,
  },
};

/**
 * The end of the film's log in an `away` scene: the person's choice and the agent's answer, then
 * the message it left, which belongs to no turn, and its take card where it has one.
 *
 * @param scene The demo's scene, or `null` for none.
 * @param library The film's library, whose entries the take card references.
 * @param at When the person wrote.
 * @returns The events with their times; none in any other scene.
 */
export function awayTurn(scene: string | null, library: readonly Asset[], at: number): Scheduled[] {
  const data = scene === null || !Object.hasOwn(MESSAGES, scene) ? undefined : MESSAGES[scene];
  if (data === undefined) {
    return [];
  }
  const turn = 'turn-opening';
  const left = at + 60 * SECOND;
  const events: Scheduled[] = [
    { at, event: { turn_id: turn, kind: 'user_message', data: { text: 'Wide on the violet flats at dusk, then cut to the city.' } } },
    {
      at: at + 4 * SECOND,
      event: {
        turn_id: turn,
        kind: 'text',
        data: { text: 'Good, the wide one it is. The flats come first and the city answers them.' },
      },
    },
    { at: at + 5 * SECOND, event: { turn_id: turn, kind: 'turn_end', data: {} } },
    { at: left, event: { turn_id: null, kind: 'away', data } },
  ];
  if (data.take !== null) {
    events.push({ at: left, event: { turn_id: null, kind: 'ui', data: firstShotCard(data.take, library) } });
  }
  return events;
}
