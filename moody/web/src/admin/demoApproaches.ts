/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's Video and cinema list: a few ways of the control plane's, enough to see the view with no
 * server. The whole list is `moody/control/approaches.json`, which only the control plane serves.
 * @module
 */
import type { ApproachList } from './api';

/** The sample the demo client answers with. */
export const DEMO_APPROACHES: ApproachList = {
  groups: ['cinema', 'animation', 'edit and social', 'music'],
  approaches: [
    {
      id: 'draft-to-film',
      name: 'Block it in 3D, then shoot it',
      group: 'cinema',
      what: 'A film whose camera and staging are settled in a plain 3D draft before anything is generated.',
      good_for: 'Scenes where the camera move and who stands where matter.',
      asks: ['Show me the camera move before you film it', 'I want to control the camera'],
      steps: ['Build the scene in plain shapes.', 'Render the draft and agree on it.', 'Generate from the draft.'],
      skill: 'previs-film',
      tools: ['scene_look', 'generate_video'],
      commands: [],
      models: ['bytedance/seedance-2.5/reference-to-video'],
      source: {
        creator: 'LABS',
        title: 'OPUS 5.6 + Three js = FILMES ULTRARREALISTAS… (passo a passo)',
        url: 'https://www.youtube.com/watch?v=8DVWyRjdcXA',
        channel: 'https://www.youtube.com/@canal-labs',
        published: '2026-12-23',
        language: 'Portuguese',
        length_seconds: 729,
      },
      added: '2026-12-24',
      status: 'live',
    },
    {
      id: 'code-film',
      name: 'A film written as a program',
      group: 'animation',
      what: 'A 3D film drawn frame by frame by code.',
      good_for: 'Stylized worlds that must stay the same from shot to shot.',
      asks: ['Make an animated film with code'],
      steps: ['Write the scenes.', 'Render and watch them.'],
      skill: 'code-film',
      tools: ['run_command'],
      commands: [],
      models: [],
      source: {
        creator: 'petergpt and contributors',
        title: 'C++ 3D Styles',
        url: 'https://github.com/petergpt/cpp-3d-styles',
        note: 'MIT',
      },
      added: '2026-12-13',
      status: 'live',
    },
    {
      id: 'vertical-clips',
      name: 'Clips from a long video',
      group: 'edit and social',
      what: 'Upright clips cut from a long recording.',
      good_for: 'Talks, podcasts, and streams.',
      asks: ['Cut my talk into clips'],
      steps: ['Read what is said.', 'Choose the moments.', 'Cut and caption them.'],
      skill: 'cutroom',
      tools: ['run_command'],
      commands: ['cutroom clips'],
      models: [],
      source: { creator: 'Moody' },
      added: '2026-12-09',
      status: 'live',
    },
    {
      id: 'vibe-sampling',
      name: 'A beat from samples',
      group: 'music',
      what: 'A beat chopped and arranged from records and sounds.',
      good_for: 'Boom bap, lo-fi, and other sample music.',
      asks: ['Make me a beat', 'Sample a soul record'],
      steps: ['Find or make the source sound.', 'Chop it.', 'Program the drums and mix.'],
      skill: 'beat-sampling',
      tools: ['generate_audio', 'run_command'],
      commands: ['cutroom chop'],
      models: ['loop'],
      source: {
        creator: 'Nobody & The Computer',
        title: 'Claude Code Makes Beats Now: Vibe Sampling with AI (No DAW)',
        url: 'https://www.youtube.com/watch?v=6a_1vLkNc7g',
        channel: 'https://www.youtube.com/@nobodyandthecomputer',
        published: '2026-12-16',
        language: 'English',
        length_seconds: 1138,
      },
      added: '2026-12-24',
      status: 'live',
    },
  ],
  models: {
    video: [
      {
        name: 'cinema',
        title: 'Seedance 2.5',
        endpoints: ['bytedance/seedance-2.5/text-to-video'],
        seconds: [4, 30],
        resolutions: ['480p', '720p', '1080p'],
        sound: true,
        references: true,
      },
    ],
    image: [
      {
        name: 'realism',
        title: null,
        endpoints: ['fal-ai/nano-banana-pro'],
        seconds: null,
        resolutions: ['1K', '2K', '4K'],
        sound: false,
        references: true,
      },
    ],
    audio: [
      {
        name: 'music',
        title: null,
        endpoints: ['fal-ai/elevenlabs/music'],
        seconds: [3, 600],
        resolutions: [],
        sound: true,
        references: 0,
      },
    ],
  },
};
