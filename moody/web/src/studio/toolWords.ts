/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * A tool of the agent named in words for the person, wherever the studio names one by itself
 * rather than through the step's own title: an approval card, and the tools the person always
 * allows.
 *
 * Most names read well enough with their separators made spaces (`engine_start` is "Engine
 * start"); those whose name is jargon to the person are worded in {@link TOOL_WORDS}.
 * @module
 */

/** Tools whose name says little to the person, in plain words. */
const TOOL_WORDS: Readonly<Record<string, string>> = {
  game_character: 'Make a 3D character',
  game_prop: 'Make a 3D object',
  social_post: 'Post to your socials',
  ads: 'Change your ads',
  brand_kit: 'Read your brand from your website',
  memory_save: 'Remember something about you',
  memory_forget: 'Forget a memory',
  memory_list: 'Read your memory',
  sessions_list: 'Look through your projects',
  session_read: 'Open another project',
  session_look: 'Look at another project’s pictures',
  session_bring: 'Bring from another project',
  schedule: 'Change your scheduled tasks',
  skill_save: 'Save a skill',
};

/**
 * A tool's name in words.
 *
 * @param tool The tool's name.
 * @returns Its words from {@link TOOL_WORDS}, else the name with its separators as spaces and its
 *   first letter raised.
 */
export function toolTitle(tool: string): string {
  const worded = TOOL_WORDS[tool];
  if (worded !== undefined) {
    return worded;
  }
  const words = tool.replaceAll(/[_-]+/g, ' ').trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}
