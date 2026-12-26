/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What the demo film's model calls were sent: the records its generated files open behind their
 * pencil (`MadeWith.tsx`), as the control plane answers them (`GET /v1/projects/{pid}/made-with/{id}`).
 *
 * One record of each shape the view lays out: a reference-to-video call with two pictures and a
 * sound named all through a long prompt in sections, an image-to-video call with a first and a
 * last frame, a picture made from two reference pictures, a sound with no references, and a call
 * of the generic model tool whose odd inputs fill "More", among them an outside address, data
 * written inline, and a reference whose file is gone. Every word of them is made for the demo, and
 * the pictures and sounds are the site's own (`public/media`).
 * @module
 */
import { ApiError, type MadeWith } from '../lib/api';

/** The identifiers the demo's generated files carry (`made_with` on their media). */
export const DEMO_MADE_WITH_IDS = {
  testShot: 'mw-test-shot',
  lightsFail: 'mw-lights-fail',
  props: 'mw-props',
  chime: 'mw-chime',
  upscale: 'mw-upscale',
} as const;

/** The test shot's prompt as the model received it: in sections, naming each reference several times. */
const TEST_SHOT_SENT = [
  '[Shot 1 — the knock]',
  'Night, a cluttered inventor’s workshop. Image 1 stands in the open doorway, dust on her long coat, lit from behind by a violet desert under a low moon. Audio 1 plays low under the scene: gulls, rigging, a far bell.',
  '',
  '[Shot 2 — the bargain]',
  'Close on Image 2 at his bench, brass goggles pushed up. He looks from the glowing beacon to Image 1 and back. Image 1 does not smile.',
  '',
  '[Shot 3 — the deal]',
  'Wide. Image 1 steps in; the door swings shut behind her and Audio 1 drops out, leaving only the hum of the beacon. Image 2 holds out his hand. Hold four seconds.',
  '',
  '[Style]',
  'Painterly 3D animation, soft volumetric light, warm interior against cool exterior, shallow depth of field. Keep the faces of Image 1 and Image 2 exactly as in their references.',
].join('\n');

/** The test shot: Mara and Pip at the workshop door, from two pictures and a sound. */
const TEST_SHOT: MadeWith = {
  tool: 'generate_video',
  call: 'reference-to-video',
  endpoint: 'bytedance/seedance-2.5/reference-to-video',
  model: 'Seedance 2.5',
  preset: 'standard',
  // The agent wrote tags; the control plane named them as the model takes them and said who is who.
  prompt: TEST_SHOT_SENT.replaceAll('Image 1', '@mara').replaceAll('Image 2', '@pip').replaceAll('Audio 1', '@harbor'),
  sent_prompt: `${TEST_SHOT_SENT}\n\nImage 1 is Mara. Image 2 is Pip. Audio 1 is Harbor at dusk.`,
  references: [
    {
      role: 'reference',
      label: 'Image 1',
      kind: 'image',
      field: 'image_urls',
      source: 'library',
      tag: '@mara',
      name: 'Mara',
      url: '/media/character-mara.webp',
      thumb_url: '/media/thumbs/character-mara.jpg',
    },
    {
      role: 'reference',
      label: 'Image 2',
      kind: 'image',
      field: 'image_urls',
      source: 'library',
      tag: '@pip',
      name: 'Pip',
      url: '/media/character-theo.webp',
      thumb_url: '/media/thumbs/character-theo.jpg',
    },
    {
      role: 'reference',
      label: 'Audio 1',
      kind: 'audio',
      field: 'audio_urls',
      source: 'library',
      tag: '@harbor',
      name: 'Harbor at dusk',
      seconds: 5,
      url: '/media/card-cue-harbor.m4a',
    },
  ],
  frames: {},
  settings: { aspect_ratio: '9:16', resolution: '720p', duration: 15, audio: true },
  other: [
    ['camera_fixed', 'false'],
    ['negative_prompt', '"text, watermark, extra fingers"'],
  ],
  seed_out: 4471,
  cut: false,
};

/** Spire City's lights failing, from its reference to the graded frame. */
const LIGHTS_FAIL: MadeWith = {
  tool: 'generate_video',
  call: 'image-to-video',
  endpoint: 'kling/v4.5-preview/image-to-video',
  model: 'Kling 4.5 draft',
  preset: 'kling-draft',
  prompt:
    'The beacon line along the spires fails block by block, top to bottom; fog rises from below as each block goes dark. The camera cranes down slowly. End on the last lit window.',
  references: [
    {
      role: 'first_frame',
      label: 'First frame',
      kind: 'image',
      field: 'start_image_url',
      source: 'library',
      tag: '@spire-city',
      name: 'Spire City',
      url: '/media/discipline-media.webp',
      thumb_url: '/media/thumbs/discipline-media.jpg',
    },
    {
      role: 'last_frame',
      label: 'Last frame',
      kind: 'image',
      field: 'end_image_url',
      source: 'library',
      tag: '@spire-graded',
      name: 'Spire City, graded',
      url: '/media/preview-shot-graded.webp',
      thumb_url: '/media/preview-shot-graded.webp',
    },
  ],
  frames: { first: 0, last: 1 },
  settings: { aspect_ratio: '16:9', resolution: '480p', duration: 5 },
  other: [],
  seed_out: 90211,
  cut: false,
};

/** The props sheet, drawn at Pip's scale in Spire City's light. */
const PROPS: MadeWith = {
  tool: 'generate_image',
  call: 'image-to-image',
  endpoint: 'fal-ai/nano-banana-2/edit',
  model: 'Nano Banana 2',
  preset: 'nano-banana-2',
  prompt:
    'Hero props for the film: the beacon, a heart-shaped lattice around living light, and Pip’s patched runners laced with copper wire. Scale them to @pip’s hands and light them as @spire-city at dusk.',
  sent_prompt:
    'Hero props for the film: the beacon, a heart-shaped lattice around living light, and Pip’s patched runners laced with copper wire. Scale them to Image 1’s hands and light them as Image 2 at dusk.\n\nImage 1 is Pip. Image 2 is Spire City.',
  references: [
    {
      role: 'reference',
      label: 'Image 1',
      kind: 'image',
      field: 'image_urls',
      source: 'library',
      tag: '@pip',
      name: 'Pip',
      url: '/media/character-theo.webp',
      thumb_url: '/media/thumbs/character-theo.jpg',
    },
    {
      role: 'reference',
      label: 'Image 2',
      kind: 'image',
      field: 'image_urls',
      source: 'library',
      tag: '@spire-city',
      name: 'Spire City',
      url: '/media/discipline-media.webp',
      thumb_url: '/media/thumbs/discipline-media.jpg',
    },
  ],
  frames: {},
  settings: { aspect_ratio: '3:2', resolution: '2K', count: 2 },
  other: [['output_format', '"png"']],
  seed_out: 31337,
  cut: false,
};

/** Cog's chime, a sound from words alone. */
const CHIME: MadeWith = {
  tool: 'generate_audio',
  call: 'text-to-audio',
  endpoint: 'fal-ai/elevenlabs/sound-effects/v3',
  model: 'ElevenLabs Sound Effects v3',
  prompt: 'A small brass bell struck twice, the second strike a little flat. Dry room, no reverb tail.',
  references: [],
  frames: {},
  settings: { duration: 2 },
  other: [
    ['prompt_influence', '0.6'],
    ['loop', 'false'],
  ],
  cut: false,
};

/** The ember peaks painting made larger by the generic model tool, with inputs of every odd kind. */
const UPSCALE: MadeWith = {
  tool: 'fal_run',
  call: 'other',
  endpoint: 'fal-ai/clarity-upscaler',
  model: 'Clarity Upscaler',
  prompt: 'painterly ridge at sunset, crisp brush texture, no new details',
  references: [
    {
      role: 'input',
      label: 'image_url',
      kind: 'image',
      field: 'image_url',
      source: 'library',
      tag: '@ember-peaks',
      name: 'The ember peaks',
      url: '/media/discipline-experiences.webp',
      thumb_url: '/media/thumbs/discipline-experiences.jpg',
    },
    { role: 'mask', label: 'mask_url', kind: 'image', field: 'mask_url', source: 'machine', name: 'masks/sky.png', gone: true },
    {
      role: 'input',
      label: 'style_reference_url',
      kind: 'url',
      field: 'style_reference_url',
      source: 'url',
      host: 'images.example.org',
      name: 'ridge-palette.jpg',
    },
    { role: 'input', label: 'color_lut', kind: 'inline', field: 'color_lut', bytes: 2048 },
  ],
  frames: {},
  settings: { seed: 20261214 },
  other: [
    ['upscale_factor', '2'],
    ['creativity', '0.35'],
    ['resemblance', '0.6'],
    ['guidance_scale', '4'],
    ['num_inference_steps', '18'],
    ['scheduler', '"DPM++ 3M SDE Karras"'],
    ['tiles', '{"width":1024,"height":1024,"overlap":64}'],
    ['enable_safety_checker', 'false'],
    ['negative_prompt', '"blurry, oversharpened, halo, banding, jpeg artifacts, text, signature, watermark, frame, border, extra limbs, …"'],
  ],
  cut: true,
};

/** Every record, by its identifier. */
const RECORDS: Readonly<Record<string, MadeWith>> = {
  [DEMO_MADE_WITH_IDS.testShot]: TEST_SHOT,
  [DEMO_MADE_WITH_IDS.lightsFail]: LIGHTS_FAIL,
  [DEMO_MADE_WITH_IDS.props]: PROPS,
  [DEMO_MADE_WITH_IDS.chime]: CHIME,
  [DEMO_MADE_WITH_IDS.upscale]: UPSCALE,
};

/**
 * Answers the demo's reading of a record, after the moment a reading takes.
 *
 * @param id The record's identifier.
 * @returns The record.
 * @throws ApiError With status 404 for an identifier the demo has no record of, as the control plane answers.
 */
export function demoMadeWith(id: string): Promise<MadeWith> {
  const record = RECORDS[id];
  return new Promise((resolve, reject) => {
    window.setTimeout(() => {
      if (record === undefined) {
        reject(new ApiError(404, 'Not found'));
      } else {
        resolve(record);
      }
    }, 250);
  });
}
