/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of account memory's wire guards, the requests its undo sends, and the order the Memory
 * tab shows it in (`memory.ts`), which run under Node with no page.
 *
 * They hold what a plausible change could break unseen: `GET /v1/memory` in the design's full
 * shape passes, bare or wrapped, and so does the demo's answer after a trip through JSON, while one
 * without its limits does not; a note of a kind this page does not know is refused on its own,
 * leaving the rest; a `memory` event of each action reads, one of an unknown kind or action is
 * skipped, and so is one of a shape the design does not give; learned notes group by topic apart
 * from the rest, and their event reads, each note undone by forgetting it; a proposal of a note, of a change to
 * one, and of a skill reads, and one missing what accepting it needs is skipped; accepting each
 * sends the ordinary request the Memory tab would, and reads back as the change it made, which
 * undoes as the agent's own, one the account already held (`existing`) settles with no undo,
 * and one refused says why in plain words; a comment on a note reads back as the change it made; what a
 * line stands for survives the browser's storage, and a value of no meaning leaves the event; a control plane from before
 * memory (a 404 on `/v1/memory`, a project without `memory`) is told apart, not failed; undoing each
 * action sends exactly the request that puts the note back, through the HTTP client, and a skill
 * saved sends none; notes group in the order of their kinds, newest first; and characters count as
 * the database counts them. The package has no test runner, so the file runs as a bundle:
 *
 * ```sh
 * node_modules/.bin/rolldown src/lib/memory.test.ts --file /tmp/memory-test.mjs --platform node
 * node /tmp/memory-test.mjs
 * ```
 *
 * A failure throws, so the run exits with an error.
 * @module
 */
import { demoMemory, memoryTurns } from '../studio/demoMemory';
import { describeMemoryFailure } from '../studio/messages';
import { buildTranscript } from '../studio/transcript';
import { ApiError, createControlPlane, isMissing, isProjectReport, parseEvent } from './api';
import {
  acceptProposal,
  applyUndo,
  characters,
  groupMemories,
  isMemory,
  learnedChange,
  learnedTopics,
  isProposal,
  isSkill,
  lineWords,
  noteChange,
  sortSkills,
  toAccountMemory,
  toKept,
  toMemoryChange,
  toMemoryEvent,
  undoOf,
  type Memory,
  type MemoryChange,
  type MemoryProposal,
  type MemoryWrites,
} from './memory';
import { isRecord } from './narrow';

/** The checks that ran, by name. */
const passed: string[] = [];

/**
 * Runs one check.
 *
 * @param name What it holds, as a sentence.
 * @param body The check; it throws where the behavior does not hold.
 */
async function check(name: string, body: () => void | Promise<void>): Promise<void> {
  await body();
  passed.push(name);
}

/**
 * Fails a check unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function expect(condition: boolean, message: string): asserts condition {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * Sends a value through JSON, as the wire does, and reads it back as `unknown`.
 *
 * @param value The value.
 * @returns What a page would parse.
 */
function wire(value: unknown): unknown {
  return JSON.parse(JSON.stringify(value));
}

/** A note as the design's `Memory` gives it. */
const NOTE = {
  id: 'm-1',
  kind: 'preference',
  text: 'Titles are set in lowercase.',
  origin: 'agent',
  project: { id: 'p-1', name: 'The Beacon' },
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-02T10:00:00Z',
};

/** `GET /v1/memory` as the design gives it. */
const FULL = {
  on: true,
  preferences: 'Keep answers short.',
  memories: [NOTE, { ...NOTE, id: 'm-2', kind: 'fact', origin: 'person', project: null }],
  skills: [{ name: 'trailer-cut', description: 'How I cut trailers.', enabled: true, origin: 'person', updated_at: '2026-12-01T10:00:00Z' }],
  limits: {
    memories: 200,
    memory_characters: 500,
    preferences_characters: 4000,
    skills: 30,
    skill_description_characters: 300,
    skill_body_characters: 20000,
  },
  migrated: true,
};

/** One request the HTTP client sent. */
interface Sent {
  /** Its method. */
  method: string;
  /** Its path under the base address. */
  path: string;
  /** Its JSON body, parsed, or `null` for none. */
  body: unknown;
}

/**
 * Builds the HTTP client over a stand-in for `fetch` that records each request and answers it.
 *
 * @param answer Answers a request with a status and a body.
 * @returns The client and what it sent.
 */
function recorded(answer: (sent: Sent) => { status: number; body: unknown }): {
  plane: ReturnType<typeof createControlPlane>;
  sent: Sent[];
} {
  const sent: Sent[] = [];
  globalThis.fetch = (input: string | URL | Request, init?: RequestInit): Promise<Response> => {
    const address = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
    const request: Sent = {
      method: init?.method ?? 'GET',
      path: address.replace('https://control.test', ''),
      body: typeof init?.body === 'string' ? JSON.parse(init.body) : null,
    };
    sent.push(request);
    const { status, body } = answer(request);
    return Promise.resolve(
      status === 204
        ? new Response(null, { status })
        : new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
    );
  };
  return { plane: createControlPlane('https://control.test', () => Promise.resolve('token')), sent };
}

await check('the design’s full answer to GET /v1/memory passes the guard, bare or wrapped', () => {
  const memory = toAccountMemory(wire(FULL));
  expect(memory !== null, 'the full answer reads');
  expect(memory.memories.length === 2 && memory.skills.length === 1, 'every note and skill reads');
  expect(memory.limits.memory_characters === 500, 'the limits are the answer’s');
  expect(toAccountMemory(wire({ memory: FULL })) !== null, 'a wrapped answer reads too');
});

await check('an answer without its limits is no answer', () => {
  expect(toAccountMemory(wire({ ...FULL, limits: undefined })) === null, 'an answer without limits is refused');
  expect(toAccountMemory(wire({ ...FULL, limits: { ...FULL.limits, skills: '30' } })) === null, 'a limit not a number is refused');
});

await check('a note of a kind this page does not know is refused, and leaves the rest', () => {
  expect(isMemory(wire(NOTE)), 'a known kind passes');
  expect(!isMemory(wire({ ...NOTE, kind: 'mood' })), 'an unknown kind is refused');
  expect(!isMemory(wire({ ...NOTE, origin: 'robot' })), 'an unknown origin is refused');
  const memory = toAccountMemory(wire({ ...FULL, memories: [NOTE, { ...NOTE, id: 'm-3', kind: 'mood' }] }));
  expect(memory?.memories.length === 1, 'the note of an unknown kind alone is left out');
});

await check('a control plane that does not say whether it is migrated reads as migrated', () => {
  expect(toAccountMemory(wire({ ...FULL, migrated: undefined }))?.migrated === true, 'absent reads as true');
  expect(toAccountMemory(wire({ ...FULL, migrated: false }))?.migrated === false, 'false reads as false');
});

await check('a memory event of each action reads, with what undo needs', () => {
  const saved = toMemoryEvent(wire({ action: 'saved', id: 'm-1', kind: 'fact', text: 'Runs a studio.' }));
  expect(saved?.action === 'saved', 'saved reads');
  const updated = toMemoryEvent(
    wire({ action: 'updated', id: 'm-1', kind: 'fact', text: 'B', previous: { kind: 'preference', text: 'A' } }),
  );
  expect(updated?.action === 'updated' && updated.previous?.text === 'A', 'updated keeps previous');
  const forgot = toMemoryEvent(wire({ action: 'forgot', id: 'm-1', kind: 'fact', text: 'A', previous: { kind: 'fact', text: 'A' } }));
  expect(forgot?.action === 'forgot' && forgot.previous !== undefined, 'forgot keeps previous');
  const skill = toMemoryEvent(wire({ action: 'skill_saved', name: 'trailer-cut', description: 'How I cut trailers.' }));
  expect(skill?.action === 'skill_saved', 'skill_saved reads');
});

await check('a memory event of an unknown kind, action, or shape is skipped', () => {
  expect(toMemoryEvent(wire({ action: 'saved', id: 'm-1', kind: 'mood', text: 'x' })) === null, 'unknown kind');
  expect(toMemoryEvent(wire({ action: 'merged', id: 'm-1', kind: 'fact', text: 'x' })) === null, 'unknown action');
  expect(toMemoryEvent(wire({ action: 'saved', kind: 'fact', text: 'x' })) === null, 'no id');
  expect(toMemoryEvent(wire({ action: 'skill_saved', name: 'x' })) === null, 'a skill without its description');
  const odd = toMemoryEvent(wire({ action: 'updated', id: 'm-1', kind: 'fact', text: 'x', previous: { kind: 'mood', text: 'y' } }));
  expect(odd?.action === 'updated' && odd.previous === undefined, 'a previous of an unknown kind is dropped, not the event');
  const event = parseEvent(wire({ id: 9, turn_id: 't', created_at: '2026-12-01T10:00:00Z', kind: 'memory', data: { action: 'saved' } }));
  expect(event === null, 'the log skips it');
});

await check('the log reads memory events and proposals, and approvals carry none', () => {
  const envelope = { id: 1, turn_id: 't', created_at: '2026-12-01T10:00:00Z' };
  const event = parseEvent(wire({ ...envelope, kind: 'memory', data: { action: 'saved', id: 'm', kind: 'fact', text: 'x' } }));
  expect(event?.kind === 'memory', 'a memory event reads');
  const fresh = toMemoryEvent(wire({ action: 'proposed', kind: 'fact', text: 'Teal and amber.' }));
  expect(fresh?.action === 'proposed' && fresh.id === undefined && isProposal(fresh), 'a new note proposed reads');
  const change = toMemoryEvent(
    wire({ action: 'proposed', id: 'm-1', kind: 'fact', text: 'B', previous: { kind: 'fact', text: 'A' } }),
  );
  expect(change?.action === 'proposed' && change.id === 'm-1' && change.previous?.text === 'A', 'a change proposed reads');
  const skill = toMemoryEvent(
    wire({ action: 'skill_proposed', name: 'title-cards', description: 'd', body: '# b', replaces: true }),
  );
  expect(skill?.action === 'skill_proposed' && skill.body === '# b' && skill.replaces, 'a skill proposed reads');
  expect(toMemoryEvent(wire({ action: 'proposed', kind: 'mood', text: 'x' })) === null, 'a note of an unknown kind is skipped');
  expect(toMemoryEvent(wire({ action: 'proposed', id: 7, kind: 'fact', text: 'x' })) === null, 'an id of another shape is skipped');
  expect(
    toMemoryEvent(wire({ action: 'proposed', id: 'm', kind: 'fact', text: 'x', previous: { text: 'y' } })) === null,
    'a change whose previous is of another shape is skipped',
  );
  expect(
    toMemoryEvent(wire({ action: 'skill_proposed', name: 'x', description: 'd', body: 'b' })) === null,
    'a skill without replaces is skipped',
  );
  const approval = { approval_id: 'a', tool: 'web_fetch', title: 'Read a page?', detail: '' };
  const asked = parseEvent(wire({ ...envelope, kind: 'approval', data: { ...approval, memory: { kind: 'fact', text: 'x' } } }));
  expect(asked !== null, 'an approval with a field of memory still reads');
  const [card] = buildTranscript([asked]);
  expect(card?.type === 'approval' && !('memory' in card) && !('skill' in card), 'its card carries nothing of memory');
});

await check('accepting each proposal sends the ordinary request, and reads back as the change it made', async () => {
  const answer = (sent: Sent): { status: number; body: unknown } => {
    const fields = isRecord(sent.body) ? sent.body : {};
    if (sent.method === 'PUT') {
      return {
        status: 200,
        body: { skill: { name: 'title-cards', enabled: true, origin: 'agent', updated_at: NOTE.updated_at, ...fields } },
      };
    }
    return sent.method === 'DELETE'
      ? { status: 204, body: null }
      : { status: 200, body: { ...NOTE, id: 'm-9', ...fields, origin: 'agent' } };
  };
  const cases: { proposal: MemoryProposal; method: string; path: string; body: unknown; change: MemoryChange }[] = [
    {
      proposal: { action: 'proposed', kind: 'fact', text: 'Teal.' },
      method: 'POST',
      path: '/v1/memory/items',
      body: { kind: 'fact', text: 'Teal.', origin: 'agent', project_id: 'p 1' },
      change: { action: 'saved', id: 'm-9', kind: 'fact', text: 'Teal.' },
    },
    {
      proposal: { action: 'proposed', id: 'm 1', kind: 'fact', text: 'B', previous: { kind: 'preference', text: 'A' } },
      method: 'PATCH',
      path: '/v1/memory/items/m%201',
      body: { kind: 'fact', text: 'B' },
      change: { action: 'updated', id: 'm-9', kind: 'fact', text: 'B', previous: { kind: 'preference', text: 'A' } },
    },
    {
      proposal: { action: 'skill_proposed', name: 'title-cards', description: 'd', body: '# b', replaces: false },
      method: 'PUT',
      path: '/v1/memory/skills/title-cards',
      body: { description: 'd', body: '# b', origin: 'agent' },
      change: { action: 'skill_saved', name: 'title-cards', description: 'd' },
    },
  ];
  for (const { proposal, method, path, body, change } of cases) {
    const { plane, sent } = recorded(answer);
    const made = await acceptProposal(plane, proposal, 'p 1');
    expect(sent.length === 1, `${proposal.action} sends one request`);
    const [request] = sent;
    expect(request?.method === method && request.path === path, `${method} ${path} is sent`);
    expect(JSON.stringify(request.body) === JSON.stringify(body), `${method} sends ${JSON.stringify(body)}`);
    expect(JSON.stringify(made) === JSON.stringify(change), `${method} reads back as ${change.action}`);
  }
  const { plane, sent } = recorded(answer);
  const saved = await acceptProposal(plane, { action: 'proposed', kind: 'fact', text: 'Teal.' }, 'p');
  const undo = undoOf(saved);
  expect(undo !== null, 'an accepted note can be undone');
  await applyUndo(plane, undo);
  expect(sent[1]?.method === 'DELETE' && sent[1].path === '/v1/memory/items/m-9', 'its undo forgets the note it added');
});

await check('a note proposed that the account already holds settles with no undo', async () => {
  const { plane, sent } = recorded(() => ({ status: 200, body: { ...NOTE, id: 'mine', text: 'Teal.', origin: 'person', existing: true } }));
  const made = await acceptProposal(plane, { action: 'proposed', kind: 'fact', text: 'Teal.' }, 'p');
  expect(made.action === 'already' && made.id === 'mine', 'it reads as already there');
  expect(undoOf(made) === null, 'it has no undo, so the person’s own note is never forgotten');
  expect(sent.length === 1 && sent[0]?.method === 'POST', 'only the add was sent');
  expect(toKept(JSON.stringify(made))?.action === 'already', 'that it was already there is kept');
  expect(toMemoryEvent(wire({ action: 'already', id: 'm', kind: 'fact', text: 'x' })) === null, 'the log never says it');
  const fresh = await acceptProposal(
    recorded(() => ({ status: 200, body: { ...NOTE, id: 'new', existing: false } })).plane,
    { action: 'proposed', kind: 'fact', text: 'x' },
    'p',
  );
  expect(fresh.action === 'saved', 'existing false is a note saved');
});

await check('a note reads with existing, and without it from an older control plane', () => {
  expect(isMemory(wire({ ...NOTE, existing: true })), 'existing true passes');
  expect(isMemory(wire({ ...NOTE, existing: false })), 'existing false passes');
  expect(isMemory(wire(NOTE)), 'a note without it passes');
  expect(!isMemory(wire({ ...NOTE, existing: 'yes' })), 'existing of another shape does not');
  const memory = demoMemory(null, Date.parse('2026-12-16T12:00:00Z'));
  const first = memory.add('fact', 'Teal and amber.');
  const again = memory.add('fact', 'Teal and amber.');
  expect(first.existing === undefined && again.existing === true && again.id === first.id, 'the demo answers a repeat as existing');
  expect(memory.read().memories.filter((note) => note.text === 'Teal and amber.').length === 1, 'and keeps one');
});

await check('a proposal that cannot be accepted says why in plain words', () => {
  const fresh: MemoryProposal = { action: 'proposed', kind: 'fact', text: 'x' };
  const change: MemoryProposal = { action: 'proposed', id: 'm', kind: 'fact', text: 'x' };
  const skill: MemoryProposal = { action: 'skill_proposed', name: 'studio', description: 'd', body: 'b', replaces: false };
  expect(describeMemoryFailure(new ApiError(409, 'cap'), fresh).startsWith('Your memory is full'), 'a full memory');
  expect(describeMemoryFailure(new ApiError(404, 'gone'), change).startsWith('That note is no longer'), 'a note gone');
  expect(describeMemoryFailure(new ApiError(503, 'x'), skill).startsWith('Memory is not set up'), 'a server not migrated');
  expect(describeMemoryFailure(new ApiError(409, 'x'), skill).startsWith('This skill cannot be saved'), 'a skill refused');
  expect(describeMemoryFailure(new ApiError(400, 'That looks like a key.'), fresh) === 'That looks like a key.', 'a refusal in its own words');
});

await check('what a line stands for reads back from the browser, and anything else leaves the event', () => {
  const change: MemoryChange = { action: 'updated', id: 'm', kind: 'fact', text: 'x', previous: { kind: 'fact', text: 'y' } };
  expect(JSON.stringify(toKept(JSON.stringify(change))) === JSON.stringify(change), 'a change is kept whole');
  const proposal = JSON.stringify({ action: 'proposed', kind: 'fact', text: 'x' });
  expect([null, '{', 'dismissed', proposal].every((kept) => toKept(kept) === null), 'a value that is no change');
});

await check('a comment on a note reads back as the change it made, which undoes as one', async () => {
  const previous = { kind: 'preference', text: 'Red titles.' };
  const change = { action: 'updated', id: 'm 1', kind: 'preference', text: 'Red titles in trailers.', previous };
  const { plane, sent } = recorded((request) => ({ status: 200, body: request.method === 'POST' ? change : NOTE }));
  const made = await plane.commentMemory('m 1', 'only for trailers');
  expect(sent[0]?.method === 'POST' && sent[0].path === '/v1/memory/items/m%201/comment', 'it is sent to the note');
  expect(JSON.stringify(sent[0].body) === JSON.stringify({ comment: 'only for trailers' }), 'with the words alone');
  expect(JSON.stringify(made) === JSON.stringify(change), 'the change reads');
  const undo = undoOf(made);
  expect(undo !== null, 'it can be undone');
  await applyUndo(plane, undo);
  expect(sent[1]?.method === 'PATCH' && JSON.stringify(sent[1].body) === JSON.stringify(previous), 'back to what it was');
  const failed = await recorded(() => ({ status: 200, body: { ok: true } })).plane.commentMemory('m', 'x').then(
    () => null,
    (error: unknown) => error,
  );
  expect(failed instanceof ApiError && failed.status === 502, 'an answer of another shape is refused');
});

await check('a control plane from before memory is told apart, not failed', async () => {
  const project = {
    id: 'p',
    name: 'p',
    discipline: 'media',
    pinned: false,
    created_at: '2026-12-01T10:00:00Z',
    updated_at: '2026-12-01T10:00:00Z',
    github_repo: null,
    library_sections: [],
    plan: [],
  };
  expect(isProjectReport(wire(project)), 'a project without memory passes');
  expect(isProjectReport(wire({ ...project, memory: false })), 'a project with memory passes');
  expect(!isProjectReport(wire({ ...project, memory: 'off' })), 'a project whose memory is not a boolean does not');
  const { plane } = recorded(() => ({ status: 404, body: { detail: 'Not Found' } }));
  const failure = await plane.memory().then(
    () => null,
    (error: unknown) => error,
  );
  expect(isMissing(failure), 'a 404 on GET /v1/memory reads as a route not served');
});

await check('undoing each action sends the request that puts the note back', async () => {
  const answer = (sent: Sent): { status: number; body: unknown } =>
    sent.method === 'DELETE'
      ? { status: 204, body: null }
      : { status: 200, body: { ...NOTE, ...(isRecord(sent.body) ? sent.body : {}), origin: 'person' } };
  const cases: { event: MemoryChange; method: string; path: string; body: unknown }[] = [
    { event: { action: 'saved', id: 'm 1', kind: 'fact', text: 'x' }, method: 'DELETE', path: '/v1/memory/items/m%201', body: null },
    {
      event: { action: 'updated', id: 'm-1', kind: 'fact', text: 'B', previous: { kind: 'preference', text: 'A' } },
      method: 'PATCH',
      path: '/v1/memory/items/m-1',
      body: { kind: 'preference', text: 'A' },
    },
    {
      event: { action: 'forgot', id: 'm-1', kind: 'reference', text: 'A', previous: { kind: 'reference', text: 'A' } },
      method: 'POST',
      path: '/v1/memory/items',
      body: { kind: 'reference', text: 'A' },
    },
  ];
  for (const { event, method, path, body } of cases) {
    const { plane, sent } = recorded(answer);
    const undo = undoOf(event);
    expect(undo !== null, `${event.action} can be undone`);
    await applyUndo(plane, undo);
    expect(sent.length === 1, `${event.action} sends one request`);
    const [request] = sent;
    expect(request?.method === method && request.path === path, `${event.action} sends ${method} ${path}`);
    expect(JSON.stringify(request.body) === JSON.stringify(body), `${event.action} sends ${JSON.stringify(body)}`);
  }
  expect(undoOf({ action: 'skill_saved', name: 'x', description: 'y' }) === null, 'a skill saved has no undo');
  expect(undoOf({ action: 'updated', id: 'm', kind: 'fact', text: 'x' }) === null, 'an update without previous has none');
});

await check('a line says little, and its detail what is kept and what is not, undone or not', () => {
  const note = { kind: 'fact', text: 'B' } as const;
  const previous = { kind: 'preference', text: 'A' } as const;
  const saved: MemoryChange = { action: 'saved', id: 'm', ...note };
  const updated: MemoryChange = { action: 'updated', id: 'm', ...note, previous };
  const forgot: MemoryChange = { action: 'forgot', id: 'm', ...previous, previous };
  expect(new Set([saved, updated, forgot].map((change) => lineWords(change, false))).size === 1, 'every change reads alike');
  expect(lineWords(saved, true) !== lineWords(saved, false), 'one undone says so');
  const sides = (change: Parameters<typeof noteChange>[0], undone: boolean): string => {
    const { now, before } = noteChange(change, undone);
    return `${now?.text ?? '-'} ${before?.text ?? '-'}`;
  };
  expect(sides(saved, false) === 'B -' && sides(saved, true) === '- B', 'a note saved, then undone');
  expect(sides(updated, false) === 'B A' && sides(updated, true) === 'A B', 'a note changed, then changed back');
  expect(sides(forgot, false) === '- A' && sides(forgot, true) === 'A -', 'a note forgotten, then kept again');
});

await check('notes group in the order of their kinds, newest first, without empty groups', () => {
  const note = (id: string, kind: Memory['kind'], updated: string): Memory => ({
    id,
    kind,
    text: id,
    origin: 'agent',
    project: null,
    created_at: updated,
    updated_at: updated,
  });
  const groups = groupMemories([
    note('r', 'reference', '2026-12-05T00:00:00Z'),
    note('p-old', 'preference', '2026-12-01T00:00:00Z'),
    note('p-new', 'preference', '2026-12-03T00:00:00Z'),
    note('c', 'correction', '2026-12-02T00:00:00Z'),
  ]);
  expect(groups.map((group) => group.kind).join() === 'preference,correction,reference', 'kinds in order, empty ones left out');
  expect(groups[0]?.memories.map((memory) => memory.id).join() === 'p-new,p-old', 'newest first');
  const skills = sortSkills([
    { name: 'b', description: '', enabled: true, origin: 'person', updated_at: '' },
    { name: 'a', description: '', enabled: false, origin: 'agent', updated_at: '' },
  ]);
  expect(skills.map((skill) => skill.name).join() === 'a,b', 'skills by name');
});

await check('a learned note reads with its topic and sessions, and an answer without them reads too', () => {
  const learned = { ...NOTE, origin: 'learned', project: null, topic: 'light', sessions: [{ id: 'p-1', name: 'Harbor' }] };
  expect(isMemory(wire(learned)), 'a learned note passes');
  expect(isMemory(wire(NOTE)), 'a note without topic or sessions passes');
  expect(!isMemory(wire({ ...learned, sessions: [{ id: 'p-1' }] })), 'a session without its name is refused');
});

await check('learned notes group by topic in any case, the fullest first and those without one last, apart from the rest', () => {
  const note = (id: string, topic: string, updated: string, origin: Memory['origin'] = 'learned'): Memory => ({
    id,
    kind: 'fact',
    text: id,
    origin,
    topic,
    project: null,
    created_at: updated,
    updated_at: updated,
  });
  const notes = [
    note('loose', '', '2026-12-09T00:00:00Z'),
    note('sound', 'sound', '2026-12-08T00:00:00Z'),
    note('light-old', 'Light', '2026-12-01T00:00:00Z'),
    note('light-new', 'light', '2026-12-02T00:00:00Z'),
    note('typed', '', '2026-12-03T00:00:00Z', 'person'),
  ];
  const topics = learnedTopics(notes);
  expect(topics.map((group) => group.topic).join() === 'light,sound,', 'the fullest first, no topic last');
  expect(topics[0]?.memories.map((memory) => memory.id).join() === 'light-new,light-old', 'newest first');
  const kept = groupMemories(notes).flatMap((group) => group.memories.map((memory) => memory.id));
  expect(kept.join() === 'typed', 'the kinds hold no learned note');
});

await check('a learning event reads, its notes undone by forgetting, and one with no note it can read is skipped', () => {
  const data = toMemoryEvent(
    wire({ action: 'learned', notes: [{ id: 'm-1', text: 'Likes dusk.', new: true }, { topic: 'x' }] }),
  );
  expect(data?.action === 'learned' && data.notes.length === 1, 'the readable note alone');
  const [first] = data.notes;
  expect(first !== undefined, 'the note is there');
  expect(first.topic === '', 'a missing topic is empty');
  expect(undoOf(learnedChange(first))?.type === 'forget', 'undo forgets it');
  expect(lineWords(data, false) === 'Memory updated', 'the line reads as any change');
  expect(toMemoryChange(wire(data)) === null, 'it is no single change');
  expect(toMemoryEvent(wire({ action: 'learned', notes: [] })) === null, 'no notes, no line');
});

await check('characters count as the database counts them, an emoji as one', () => {
  expect(characters('lowercase 🎬') === 11, 'an emoji is one character');
});

await check('the demo’s memory passes the guard after a trip through JSON, and refuses as the control plane does', () => {
  const now = Date.parse('2026-12-16T12:00:00Z');
  for (const scene of [null, 'empty', 'memory-unmigrated']) {
    const memory = demoMemory(scene, now);
    expect(toAccountMemory(wire(memory.read())) !== null, `the ${String(scene)} scene passes`);
  }
  const memory = demoMemory(null, now);
  expect(isSkill(wire(memory.skill('trailer-cut'))), 'a skill passes');
  const refused = (body: () => unknown): number | null => {
    try {
      body();
      return null;
    } catch (failure) {
      return isRecord(failure) && typeof failure.status === 'number' ? failure.status : -1;
    }
  };
  expect(refused(() => memory.add('fact', 'my key is sk-live1234567890abcdefgh')) === 400, 'a secret is refused');
  expect(refused(() => memory.add('fact', 'x'.repeat(501))) === 400, 'a note past its limit is refused');
  expect(refused(() => memory.saveSkill('studio', { description: 'd', body: 'b' })) === 409, 'a deployed name is refused');
  expect(refused(() => memory.saveSkill('Bad Name', { description: 'd', body: 'b' })) === 400, 'a bad name is refused');
  expect(refused(() => demoMemory('memory-unmigrated', now).add('fact', 'x')) === 503, 'an unmigrated write is refused');
});

await check('every event of the demo’s memory scene reads as the log reads it, and its proposals can be accepted', async () => {
  const now = Date.parse('2026-12-16T12:00:00Z');
  const memory = demoMemory('memory', now);
  const script = memoryTurns(memory, now);
  expect(script.pause === undefined, 'no turn waits on the person');
  const events = script.events.map((scheduled, index) => {
    const event = parseEvent(wire({ ...scheduled.event, id: index + 1, created_at: new Date(scheduled.at).toISOString() }));
    expect(event !== null, `event ${String(index + 1)} (${scheduled.event.kind}) reads`);
    return event;
  });
  const data = events.flatMap((event) => (event.kind === 'memory' ? [event.data] : []));
  const actions = new Set<string>(data.map((item) => item.action));
  expect(
    ['saved', 'updated', 'forgot', 'skill_proposed', 'learned'].every((action) => actions.has(action)),
    'one event of each kind',
  );
  const items = buildTranscript(events);
  expect(items.filter((item) => item.type === 'memory').length === 6, 'each is an item of the conversation');
  expect(!items.some((item) => item.type === 'approval'), 'nothing asks through an approval');
  const writes: MemoryWrites = {
    addMemory: (kind, text, source) => Promise.resolve(memory.add(kind, text, source)),
    changeMemory: (id, changes) => Promise.resolve(memory.change(id, changes)),
    forgetMemory: (id) => {
      memory.forget(id);
      return Promise.resolve();
    },
    commentMemory: (id, comment) => Promise.resolve(memory.comment(id, comment)),
    saveSkill: (name, fields) => Promise.resolve(memory.saveSkill(name, fields)),
  };
  for (const proposal of data.filter(isProposal)) {
    await acceptProposal(writes, proposal, 'demo-film');
  }
  const after = memory.read();
  expect(after.skills.find((skill) => skill.name === 'title-cards')?.origin === 'agent', 'the skill is the agent’s');
  const [first] = data;
  expect(first?.action === 'saved', 'the scene opens on a note saved');
  const corrected = await writes.commentMemory(first.id, 'only on posters');
  expect(corrected.action === 'updated' && corrected.text.includes('only on posters'), 'a comment corrects a note');
  expect((await writes.commentMemory(first.id, 'that was a joke')).action === 'forgot', 'or forgets it');
});

console.log(`${String(passed.length)} checks passed:\n${passed.map((name) => `  - ${name}`).join('\n')}`);
