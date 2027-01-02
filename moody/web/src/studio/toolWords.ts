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
 * start"); those whose name is jargon to the person are worded in {@link TOOL_WORDS}. A step's
 * line is different: the control plane titles it in plain words already, and only a title that
 * names plumbing (a channel's method, a tool's own name) is replaced ({@link stepWords}).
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

/**
 * Tools whose derived title names a method or another tool, worded for a step's line instead.
 * `{app}` is the engine's app where the title starts with it.
 */
const STEP_WORDS: Readonly<Record<string, string>> = {
  filmcraft: 'Working in {app}',
  engine_call: 'Working in {app}',
  unreal_mcp: 'Working in the Unreal Editor',
  treg_tool: 'Looking up a tool',
  treg_call: 'Looking up data',
};

/** A channel title the control plane derives: the app, then the command it ran. */
const COMMAND_TITLE = /^([^:]{1,40}): [a-z][A-Za-z0-9]*(?:[._][A-Za-z0-9]+)*(?: \S.*)?$/;

/** A bare tool name, such as `apollo_people_search`. */
const TOOL_NAME = /^[a-z][a-z0-9]*(?:_+[a-z0-9]+)+$/;

/**
 * The words of one step's line, never a tool or command name.
 *
 * A title the agent or the control plane wrote in words is kept, with what it says about the step.
 * A channel call titled with its command, and the tools of {@link STEP_WORDS} that name another
 * tool, are worded from the map; a title that is only a tool's name reads "Working".
 *
 * @param tool The tool's name.
 * @param title The step's title as the control plane gave it.
 * @returns Plain words.
 */
export function stepWords(tool: string, title: string): string {
  const said = title.trim();
  const command = tool === 'filmcraft' || tool === 'engine_call' ? COMMAND_TITLE.exec(said) : null;
  const named = tool === 'treg_tool' || tool === 'treg_call' ? /^(?:Reading|Calling) \S+$/.test(said) : false;
  const asked = tool === 'unreal_mcp' && said.startsWith('Asking the Unreal Editor:');
  if (command !== null || named || asked) {
    return (STEP_WORDS[tool] ?? 'Working').replace('{app}', command?.[1] ?? 'the engine');
  }
  return said === '' || said === tool || TOOL_NAME.test(said) ? 'Working' : said;
}
