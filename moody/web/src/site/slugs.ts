/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Every content page's slug, by cluster: the one list a page's `related` links and the registry
 * are checked against, so a link to a page is a compile error until the slug exists here and a
 * build error until a page for it does.
 *
 * A slug is the search term it answers, hyphenated, at the root of the site. None may name a path
 * the site already serves (`app`, `play`, `page`, `cards`, `admin`, `engines`, `media`, `assets`, and the
 * legal pages' `terms` and `privacy`).
 * @module
 */

/** The slugs, grouped by the cluster whose content file holds their pages. */
export const SLUGS = [
  // hub: content/hubs.ts
  'creative-ai',
  'ai-creative-agent',
  'ai-creative-studio',
  'models',
  'pricing',
  'about',
  // generate: content/generate.ts
  'ai-image-generator',
  'ai-image-editor',
  'ai-photo-editor',
  'ai-art-generator',
  'ai-video-generator',
  'image-to-video',
  'text-to-video',
  'ai-music-generator',
  'ai-voice-generator',
  'ai-sound-effects-generator',
  // engines: content/engines.ts
  'blender-online',
  'blender-on-ipad',
  'blender-on-chromebook',
  'cloud-blender',
  'blender-render-farm',
  'blender-mcp',
  'blender-ai',
  'unreal-engine-online',
  'three-js-editor',
  'cloud-workstation',
  // film: content/film.ts
  'ai-film-maker',
  'ai-filmmaking',
  'ai-movie-maker',
  'ai-film-studio',
  'text-to-animation',
  'ai-storyboard-generator',
  'ai-script-writer',
  'ai-video-editor',
  'ai-vfx',
  'ai-commercial-maker',
  // games: content/games.ts
  'ai-game-maker',
  'make-a-game-with-ai',
  'ai-3d-model-generator',
  'pixel-art-generator',
  'ai-texture-generator',
  'ai-rigging',
  // design: content/design.ts
  'ai-cad',
  'text-to-cad',
  'ai-architecture-generator',
  'ai-interior-design',
  'ai-floor-plan-generator',
  'ai-product-photography',
  'ai-logo-generator',
  'ai-fashion-design',
  // compare: content/compare.ts
  'moody-vs-runway',
  'vagon-alternative',
  'ltx-studio-alternative',
] as const;

/** A content page's slug. */
export type Slug = (typeof SLUGS)[number];
