/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The program's words on screen that speak of what the Score Room does not have, and what they say
 * instead.
 *
 * They are replaced as the program is built (`vite.config.ts`) rather than patched: they are help
 * texts, and a pin that rewords one fails the build here with the sentence to look at.
 * @module
 */

/** For each source file under `app/frontend`, pairs of what it says and what is said instead. */
export const SAID: Readonly<Record<string, readonly (readonly [string, string])[]>> = {
  'pages/live/index.tsx': [
    ['rest under it: saving, Link, ', 'rest under it: saving, '],
    [
      "export and publish, the computer keyboard, the mapping modes, the info view, the agent${macApp ? ', the settings and the way to the Mac app' : ' and the settings'}",
      'export, the computer keyboard, the mapping modes, the info view and the settings',
    ],
    ['Keep, the markers, the pass, Link and the key.', 'Keep, the markers, the pass and the key.'],
    ['the agent and Export, which publishes too.', 'and Export.'],
    ['Notes about the audio, exports and uploads show', 'Notes about the audio and exports show'],
  ],
  'pages/live/export-panel.tsx': [
    ['a WAV, an MP3 or both, as a one shot', 'a WAV, as a one shot'],
    ["${publish === undefined ? '' : ', and Publish, at its top, sends one on'}", ''],
  ],
  'pages/live/settings-menu.tsx': [
    [
      'the audio devices and buffer, the agent, the list of keyboard shortcuts, Clear field and Sign out.',
      'the audio devices and buffer, the list of keyboard shortcuts and Clear field.',
    ],
    [
      'The list of keyboard shortcuts, where the Mac app is downloaded, and clearing the field.',
      'The list of keyboard shortcuts, the credits, and clearing the field.',
    ],
  ],
  'pages/live/sample-browser.tsx': [
    ['the ones the agent made, from New sound or its own pane, and', "the ones Moody’s agent made, and"],
  ],
};
