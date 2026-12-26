/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The demo's lists of video and image models, which the Models tab of Settings offers: the featured
 * ones and a share of the rest, by their real names, as `GET /v1/media/models` answers them. The
 * ids stand in for the control plane's and are never shown.
 * @module
 */
import type { MediaModel, MediaModels } from '../lib/api';

/** A model as a row below writes it: its id, its name, its lab, and its note where it has one. */
type Row = readonly [id: string, name: string, by: string, note?: string];

/** The videos' featured models, in the order they are shown. */
const FEATURED_VIDEO: readonly Row[] = [
  ['kling-draft', 'Kling 4.5 draft', 'Kuaishou', 'Quick drafts, finished in 1080p'],
  ['kling', 'Kling 4.5', 'Kuaishou', '1080p'],
  ['happy-wan', 'Happy Wan', 'Alibaba'],
  ['bytedance/seedance-2.6/text-to-video', 'Seedance 2.6', 'ByteDance'],
  ['standard', 'Seedance 2.5', 'ByteDance'],
  ['fast', 'Seedance 2.5 Flash', 'ByteDance'],
  ['long', 'Muse Video 2', 'Meta'],
  ['minimax/h3-max/text-to-video', 'H3 Max', 'MiniMax'],
  ['veo3.1', 'Veo 3.1', 'Google'],
  ['blackforestlabs/flux-3.1/text-to-video', 'Flux 3.1', 'Black Forest Labs'],
];

/** The other videos, newest first. */
const MORE_VIDEO: readonly Row[] = [
  ['bytedance/seedance-2.6/flash/text-to-video', 'Seedance 2.6 Flash', 'ByteDance'],
  ['pixverse/v7/text-to-video', 'PixVerse 7', 'PixVerse'],
  ['blackforestlabs/flux-3.1/fast/text-to-video', 'Flux 3.1 Fast', 'Black Forest Labs'],
  ['alibaba/happy-wan/prime/text-to-video', 'Happy Wan Prime', 'Alibaba'],
  ['sand-ai/magi-2/text-to-video', 'Magi 2', 'Sand AI'],
  ['google/gemini-omni-flash/v1.2/text-to-video', 'Gemini Omni Flash 1.2', 'Google'],
  ['pixverse/v6/max/text-to-video', 'PixVerse 6 Max', 'PixVerse', 'Takes one picture'],
  ['heygen/heygen-video/text-to-video', 'HeyGen Video', 'HeyGen'],
  ['kling/v4/text-to-video', 'Kling 4', 'Kuaishou', 'Takes one picture'],
  ['blackforestlabs/flux-3-max/text-to-video', 'Flux 3 Max', 'Black Forest Labs', 'Takes one picture'],
  ['minimax/h3-max-turbo/text-to-video', 'H3 Max Turbo', 'MiniMax'],
  ['vidu/q4/reference-to-video', 'Vidu Q4', 'Shengshu'],
  ['xai/grok-imagine-video/v1.5/lite/text-to-video', 'Grok Imagine Video 1.5 Lite', 'xAI', 'Takes one picture'],
  ['kling/v4/flash/text-to-video', 'Kling 4 Flash', 'Kuaishou', 'Takes one picture'],
  ['bytedance/seedance-2.0/us/text-to-video', 'Seedance 2.0', 'ByteDance'],
  ['google/gemini-omni-flash/v1.1/text-to-video', 'Gemini Omni Flash 1.1', 'Google'],
  ['alibaba/wan-3.0-prime/text-to-video', 'Wan 3.0 Prime', 'Alibaba', 'Takes one picture'],
  ['lightricks/ltx-2.5/text-to-video/pro', 'LTX 2.5 Pro', 'Lightricks', 'Takes one picture'],
  ['lightricks/ltx-2.5/text-to-video/fast', 'LTX 2.5 Fast', 'Lightricks', 'Takes one picture'],
  ['blackforestlabs/flux-3/text-to-video/draft', 'Flux 3 Draft', 'Black Forest Labs', 'Takes one picture'],
  ['alibaba/wan-3.0/text-to-video', 'Wan 3.0', 'Alibaba', 'Takes one picture'],
  ['minimax/h3/text-to-video', 'H3', 'MiniMax'],
  ['xai/grok-imagine-video/v1.5/text-to-video', 'Grok Imagine Video 1.5', 'xAI'],
  ['blackforestlabs/flux-3/text-to-video', 'Flux 3', 'Black Forest Labs', 'Takes one picture'],
  ['google/gemini-omni-flash', 'Gemini Omni Flash', 'Google'],
  ['bytedance/seedance-2.0/mini/text-to-video', 'Seedance 2.0 Mini', 'ByteDance'],
  ['alibaba/happy-horse/v1.1/text-to-video', 'Happy Horse 1.1', 'Alibaba'],
  ['kling-video/v3/turbo/standard/text-to-video', 'Kling 3 Turbo Standard', 'Kuaishou', 'Takes one picture'],
  ['kling-video/v3/turbo/pro/text-to-video', 'Kling 3 Turbo Pro', 'Kuaishou', 'Takes one picture'],
  ['luma/agent/ray/v3.2/text-to-video', 'Luma Ray 3.2', 'Luma', 'Takes one picture'],
  ['veo3.1/lite', 'Veo 3.1 Lite', 'Google', 'Takes one picture'],
  ['veo3.1/fast', 'Veo 3.1 Fast', 'Google'],
  ['veo3', 'Veo 3', 'Google', 'Takes one picture'],
];

/** The pictures' featured models, in the order they are shown. */
const FEATURED_IMAGE: readonly Row[] = [
  ['nano-banana-2', 'Nano Banana 2', 'Google'],
  ['best', 'Nano Banana Pro', 'Google'],
  ['storyboard', 'Nano Banana 3', 'Google'],
  ['quick', 'Muse Image 2', 'Meta'],
  ['openai/gpt-image-2.6/sunburst/text-to-image', 'GPT Image 2.6 Sunburst', 'OpenAI'],
  ['google/nano-banana-lite', 'Nano Banana Lite', 'Google'],
  ['ideogram/v4.6', 'Ideogram 4.6', 'Ideogram'],
  ['blackforestlabs/flux-3.1/text-to-image', 'Flux 3.1', 'Black Forest Labs'],
];

/** The other image models, newest first. */
const MORE_IMAGE: readonly Row[] = [
  ['blackforestlabs/flux-3.1/fast/text-to-image', 'Flux 3.1 Fast', 'Black Forest Labs'],
  ['speridlabs/iris-z/small/text-to-image', 'Iris Z Small', ''],
  ['speridlabs/iris-z/text-to-image', 'Iris Z', ''],
  ['bytedance/seedream/v5.5/text-to-image', 'Seedream 5.5', 'ByteDance'],
  ['bytedance/seedream/v5/pro/text-to-image', 'Seedream 5 Pro', 'ByteDance'],
  ['recraft/v4.1/flash/v2/text-to-image', 'Recraft 4.1 Flash 2', 'Recraft', 'Words only'],
  ['microsoft/mai-image-2.7/flash/text-to-image', 'MAI Image 2.7 Flash', 'Microsoft'],
  ['microsoft/mai-image-2.7/text-to-image', 'MAI Image 2.7', 'Microsoft'],
  ['kling/v4/text-to-image', 'Kling Image 4', 'Kuaishou'],
  ['minimax/h3-image/highspeed/text-to-image', 'H3 Image Highspeed', 'MiniMax'],
  ['minimax/h3-image/text-to-image', 'H3 Image', 'MiniMax'],
  ['openai/gpt-image-2.6/flare/text-to-image', 'GPT Image 2.6 Flare', 'OpenAI'],
  ['bria/fibo-2/generate', 'Fibo 2', 'Bria', 'Words only'],
  ['moss-image', 'MOSS Image', '', 'Words only'],
  ['krea/v3/text-to-image', 'Krea 3', 'Krea'],
  ['blackforestlabs/flux-3/klein/text-to-image', 'Flux 3 Klein', 'Black Forest Labs'],
  ['google/nano-banana-2.1', 'Nano Banana 2.1', 'Google'],
  ['blackforestlabs/flux-3/text-to-image', 'Flux 3', 'Black Forest Labs'],
  ['ideogram/v4.5', 'Ideogram 4.5', 'Ideogram'],
  ['bytedance/seedream/v5/flash/text-to-image', 'Seedream 5 Flash', 'ByteDance'],
  ['recraft/v4.1/flash/text-to-image', 'Recraft 4.1 Flash', 'Recraft', 'Words only'],
  ['openai/gpt-image-2.5/sunburst/text-to-image', 'GPT Image 2.5 Sunburst', 'OpenAI'],
  ['openai/gpt-image-2.5/flare/text-to-image', 'GPT Image 2.5 Flare', 'OpenAI'],
  ['meta/muse-image/text-to-image', 'Muse Image', 'Meta'],
  ['bria/fibo-gen-1.5/text-to-image', 'Fibo Gen 1.5', 'Bria', 'Words only'],
  ['xai/grok-imagine-image/v2.0/text-to-image', 'Grok Imagine Image 2.0', 'xAI'],
  ['alibaba/qwen-image-3/text-to-image', 'Qwen Image 3', 'Alibaba'],
  ['bytedance/seedream/v5/lite/text-to-image', 'Seedream 5 Lite', 'ByteDance'],
  ['ideogram/v4/instant', 'Ideogram 4 Instant', 'Ideogram', 'Words only'],
  ['ideogram/v4/fast', 'Ideogram 4 Fast', 'Ideogram', 'Words only'],
  ['krea-2/turbo', 'Krea 2 Turbo', 'Krea', 'Words only'],
];

/**
 * The models of the rows, as the control plane answers them.
 *
 * @param rows The rows.
 * @param featured Whether they are shown first.
 * @returns The models.
 */
function models(rows: readonly Row[], featured: boolean): MediaModel[] {
  return rows.map(([id, name, by, note = '']) => ({ id, name, by, note, featured }));
}

/** What the demo offers videos and pictures to be made with. */
export const DEMO_MEDIA_MODELS: MediaModels = {
  video: { default: 'kling-draft', models: [...models(FEATURED_VIDEO, true), ...models(MORE_VIDEO, false)] },
  image: { default: 'nano-banana-2', models: [...models(FEATURED_IMAGE, true), ...models(MORE_IMAGE, false)] },
};
