/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's `own-voice` scene: a narrated explainer whose agent offers to narrate it in the
 * person's own voice (`moody/STUDIO.md`, the agent's `voice_clone`).
 *
 * The scene opens on the agent's one question about the narrator, "Use your own voice" first and
 * three stock voices after it, the first of those recommended, as the agent asks it. Picking the
 * own voice shows the reading card: three short paragraphs about an invented topic (the lantern
 * ferries of Port Ellery, a town of no map), each with a slot that records right there or takes a
 * sound file (`upload` with `record`), and one Send. Recording is real: the browser's microphone,
 * its prompt on the first press, and the file kept in the project's library as any card's upload
 * is; where there is no microphone the slots take files instead. Once sent, the agent learns the
 * voice and narrates the opening line with it.
 *
 * The demo clones nothing and calls no service, so the narration it plays is the person's own
 * first reading back, standing in for a line spoken in their voice; a stock voice picked instead
 * is answered in a line.
 * @module
 */
import type { Media, Project, TurnId, UiData } from '../lib/api';
import { SECOND, type Scheduled, type Script } from './demoKit';

/** The project the `own-voice` scene opens on. */
export const OWN_VOICE_PROJECT = 'demo-own-voice';

/** The first answer of the narrator question, which leads to the reading card. */
const OWN = 'Use your own voice';

/** The stock voices offered after it, each in a few plain words; the first is recommended. */
const STOCK = ['Calm and warm', 'Bright and quick', 'Low and steady'] as const;

/** The reading card's step, the last part of its identifier. */
const READING = 'reading';

/** The three paragraphs to read and each one's heading: calm, then excited, then warm and asking. */
const PARAGRAPHS: readonly { id: string; label: string; text: string }[] = [
  {
    id: 'para_1',
    label: 'Calm',
    text:
      'Port Ellery has run its lantern ferries since the spring of 1887. Each evening at 6:40, eleven boats leave ' +
      'the Quay of Saint Ottoline and cross the bay in a slow line, about two and a half kilometers in all. The ' +
      'lamps are filled by hand, one boat at a time, and the crossing takes twenty-two minutes on a still night.',
  },
  {
    id: 'para_2',
    label: 'Excited',
    text:
      'And then the lamps come on! One, then three, then all eleven. The whole bay turns gold. Children wave from ' +
      'the pier. Gulls wheel overhead. You can smell salt, woodsmoke, and warm bread from the market stalls. It is ' +
      'loud, it is bright, and it is over far too soon. Everyone cheers anyway!',
  },
  {
    id: 'para_3',
    label: 'Warm',
    text:
      'Have you ever wondered who lights the very first lamp? For forty years it was old Mrs. Hallow... and, as ' +
      'she liked to tell it, she never once missed a night. When people asked her why she kept going, she would ' +
      'only smile and say, "Somebody has to start the evening." Isn\'t that a lovely way to think about it?',
  },
];

/**
 * The project of the `own-voice` scene, made a moment before the page opens.
 *
 * @param now The time the demo opens at.
 * @returns The project.
 */
export function ownVoiceProject(now: number): Project {
  const time = new Date(now).toISOString();
  return {
    id: OWN_VOICE_PROJECT,
    name: 'Lantern ferries',
    discipline: 'media',
    format: 'Social Media',
    pinned: false,
    created_at: time,
    updated_at: time,
    github_repo: null,
    github_repos: [],
    library_sections: [],
    plan: [],
    permissions: {},
  };
}

/**
 * Writes events one after another, each a moment after the last.
 *
 * @param start When the first may be written.
 * @returns The events written so far, and what adds one after a pause of so many seconds.
 */
function timeline(start: number): { events: Scheduled[]; add: (event: Scheduled['event'], after?: number) => void } {
  const events: Scheduled[] = [];
  let seconds = 0;
  return {
    events,
    add: (event, after = 0.6) => {
      seconds += after;
      events.push({ at: start + seconds * SECOND, event });
    },
  };
}

/**
 * The scene as it opens: the person asks for a narrated explainer, the agent writes its script
 * and asks who narrates it.
 *
 * @param now The time the demo opens at.
 * @returns The turn, already played.
 */
export function ownVoiceOpening(now: number): Script {
  const turn = 'voice-1';
  const { events, add } = timeline(now - 20 * SECOND);
  add({
    turn_id: turn,
    kind: 'user_message',
    data: { text: 'A one-minute explainer on the lantern ferries of Port Ellery, with a narrator.' },
  });
  add({ turn_id: turn, kind: 'tool_start', data: { call_id: `${turn}-script`, tool: 'write', title: 'Writing the script' } });
  add({ turn_id: turn, kind: 'tool_end', data: { call_id: `${turn}-script`, ok: true, summary: 'Script, about a minute' } }, 2);
  add({ turn_id: turn, kind: 'text', data: { text: 'The script is ready: about a minute, in four short parts. One thing before I voice it.' } });
  add({
    turn_id: turn,
    kind: 'ask',
    data: { question: 'Who should narrate it?', options: [OWN, ...STOCK], recommended: STOCK[0] },
  });
  add({ turn_id: turn, kind: 'turn_end', data: {} }, 0.2);
  return { events };
}

/** The reading card, as the agent shows it: the three paragraphs, each with a slot that records, and one Send. */
const READING_SPEC = {
  type: 'stack',
  children: [
    { type: 'text', tone: 'muted', text: 'Press Record and read each one in your own way. Mistakes are fine.' },
    ...PARAGRAPHS.map((paragraph, index) => ({
      type: 'stack',
      label: paragraph.label,
      children: [
        { type: 'text', text: paragraph.text },
        {
          type: 'upload',
          id: paragraph.id,
          accept: 'audio',
          record: true,
          section: 'Voices',
          ...(index === 0 ? { required: true } : {}),
        },
      ],
    })),
  ],
};

/**
 * Reads the library tags a sent reading card carries, in the paragraphs' order.
 *
 * @param value What the card was locked with: each slot's `{tag, name, kind}`, or `null`.
 * @returns The tags given.
 */
function tagsOf(value: unknown): string[] {
  if (typeof value !== 'object' || value === null) {
    return [];
  }
  const held: Record<string, unknown> = { ...value };
  return PARAGRAPHS.flatMap(({ id }) => {
    const slot = held[id];
    if (typeof slot !== 'object' || slot === null || !('tag' in slot) || typeof slot.tag !== 'string') {
      return [];
    }
    return [slot.tag];
  });
}

/**
 * The demo agent's turn in the `own-voice` project: the reading card after the own voice is
 * picked, the voice learned and a line narrated after the card is sent, or a line for a stock
 * voice.
 *
 * @param projectId The project the message was sent in.
 * @param answered The card the message locked, or `null` for a message that locked none.
 * @param value What the card was locked with.
 * @param text The message's words.
 * @param turn The turn the message starts.
 * @param start When the turn starts.
 * @param soundOf Where a library entry's sound plays from, by its tag, or `null` for none.
 * @returns The turn, or `null` for a message this scene does not answer.
 */
export function ownVoiceTurn(
  projectId: string,
  answered: UiData | null,
  value: unknown,
  text: string,
  turn: TurnId,
  start: number,
  soundOf: (tag: string) => Media | null,
): Script | null {
  if (projectId !== OWN_VOICE_PROJECT) {
    return null;
  }
  const { events, add } = timeline(start);
  if (answered === null && text === OWN) {
    add({ turn_id: turn, kind: 'text', data: { text: 'Read these three aloud, and I learn your voice from them. About a minute in all.' } }, 1.2);
    add({
      turn_id: turn,
      kind: 'ui',
      data: {
        ui_id: `${OWN_VOICE_PROJECT}:${turn}:${READING}`,
        title: 'Read these aloud',
        kind: 'components',
        spec: READING_SPEC,
        submit: 'Send',
        waits: true,
        media: [],
      },
    });
  } else if (answered === null && STOCK.some((voice) => voice === text)) {
    add({ turn_id: turn, kind: 'text', data: { text: `${text} it is. I voice the script next.` } }, 1.2);
  } else if (answered?.ui_id.endsWith(`:${READING}`) === true) {
    const first = tagsOf(value)[0];
    const clip = first === undefined ? null : soundOf(first);
    add({ turn_id: turn, kind: 'tool_start', data: { call_id: `${turn}-clone`, tool: 'voice_clone', title: 'Learning your voice' } }, 1);
    add({ turn_id: turn, kind: 'tool_end', data: { call_id: `${turn}-clone`, ok: true, summary: 'Learned your voice' } }, 4);
    add({ turn_id: turn, kind: 'tool_start', data: { call_id: `${turn}-line`, tool: 'generate_audio', title: 'Generating speech' } });
    add(
      {
        turn_id: turn,
        kind: 'tool_end',
        data: {
          call_id: `${turn}-line`,
          ok: true,
          summary: 'Generated 1 spoken line',
          ...(clip === null ? {} : { media: [{ ...clip, name: 'opening-line.m4a' }] }),
        },
      },
      3,
    );
    add({
      turn_id: turn,
      kind: 'text',
      data: { text: 'Your voice is ready. Here is the opening line in it, and it narrates the rest of the video too.' },
    });
  } else {
    return null;
  }
  add({ turn_id: turn, kind: 'turn_end', data: {} }, 0.2);
  return { events };
}
