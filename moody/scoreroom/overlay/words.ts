/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the Score Room offers of the program's commands, and what it says of them.
 *
 * The program has commands for accounts, publishing, SoundCloud, its desktop app, and its copies on
 * other devices, none of which there is in a page of Moody's. They are left out of the list and
 * refused by name, and the sentences of the guide and of the other commands that speak of them are
 * taken out. The program's name itself is changed as it is built (`vite.config.ts`).
 * @module
 */

/** The commands that need an account, a server, the desktop app, or a file dialog. */
const NOT_HERE: ReadonlySet<string> = new Set([
  'set_outside_agent',
  'set_agent_key',
  'set_agent_model',
  'set_app_update',
  'ask_app_permission',
  'list_saved_sessions',
  'save_session',
  'open_session',
  'delete_saved_session',
  'sync_session',
  'settle_newer_save',
  'save_session_file',
  'open_session_file',
  'set_account_name',
  'invite_person',
  'share_session',
  'copy_shared_session',
  'get_stations',
  'set_station',
  'set_link',
  'get_plugins',
  'scan_plugins',
  'stop_plugin_scan',
  'set_plugin_buffer',
  'open_device_window',
  'set_watched_folder',
  'get_soundcloud',
  'set_soundcloud',
  'upload_to_soundcloud',
  'get_published',
  'set_published',
  'unpublish_piece',
  'get_kept_exports',
  'set_keep_exports',
  'save_kept_export',
  'delete_kept_export',
  'walk_catch',
  'take_catch',
]);

/** A sentence that speaks of something the Score Room does not have. */
const ELSEWHERE =
  /SoundCloud|\baccounts?\b|signed[ -]in|sign in|desktop app|Mac app|the Mac\b|ambient\.town|control mode|\bstations?\b(?! on)|VST3|Audio Unit|Ableton|\bPublish|\bpublish|\b[Mm][Pp]3s?\b|outside the app|agent window|bridge|plug-in/;

/** Whether the Score Room offers a command. */
export function offered(name: string): boolean {
  return !NOT_HERE.has(name);
}

/** The one sentence a command that is not offered is refused with. */
export function notOffered(name: string): string {
  return `The Score Room does not have ${name}: it needs something this page has no part in.`;
}

/** Whether a text speaks of something the Score Room does not have. */
export function speaksOfElsewhere(text: string): boolean {
  return ELSEWHERE.test(text);
}

/**
 * A text without the sentences that speak of what there is not here.
 *
 * @param text The text, of one paragraph.
 * @returns What is left of it.
 */
export function withoutElsewhere(text: string): string {
  return text
    .split(/(?<=[.!?])\s+(?=[A-Z"'(])/)
    .filter((sentence) => !speaksOfElsewhere(sentence))
    .join(' ');
}

/**
 * The program's guide as the Score Room gives it.
 *
 * Paragraphs stay paragraphs and lists stay lists; the lines that name the commands by area lose
 * the names that are not offered; and the advice written for a window of the program's own agent,
 * which there is not here, gives way to the Score Room's.
 *
 * @param guide The program's own guide.
 * @returns The Score Room's.
 */
export function roomGuide(guide: string): string {
  const lines = guide.split('\n').flatMap((line): string[] => {
    if (line.startsWith('- A session is all of the field')) {
      return [
        '- A piece is all of the field with its instrument, effects, key and chords. The Moody project keeps it: save it with file.save. new_session starts an empty one and no undo brings the old one back, so ask the person first.',
      ];
    }
    if (line.startsWith('- Things only the person can do')) {
      return ["- Things only the person can do: answer the browser's microphone and MIDI prompts, press on the page once so sound may play, and pick files from their disk."];
    }
    if (/^- (In the desktop app|An agent outside the app)/.test(line)) {
      return [];
    }
    if (line.startsWith('Tools. There is one for everything')) {
      return [
        'Commands. There is one for everything the person can do in the Score Room, and each does one thing; combine them. find_tools looks commands up and answers with what each takes.',
      ];
    }
    const byArea = /^([A-Z][^:]{2,40}): ((?:[a-z_]+ \([^)]*\)(?:, )?)+)$/.exec(line);
    if (byArea !== null) {
      const kept = [...(byArea[2] ?? '').matchAll(/([a-z_]+) \([^)]*\)/g)].filter((match) => offered(match[1] ?? ''));
      return [`${byArea[1]}: ${kept.map((match) => match[0]).join(', ')}`];
    }
    const kept = withoutElsewhere(line);
    return kept === '' && line !== '' ? [] : [kept];
  });
  return lines.join('\n').replace(/Every tool, by area/g, 'Every command, by area');
}
