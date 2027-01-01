/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The sound map kit: everything a web page needs to have its picture follow sound, in one file with
 * no dependency (`soundmap.mjs`, and `soundmap.js`, which puts the same on the window as `SoundMap`).
 *
 * ```html
 * <script src="soundmap.js"></script>
 * <script>
 *   SoundMap.open({ audio: 'track.mp3' }).then((sm) => {
 *     sm.bind(document.body, 'style.--glow', { from: 'bass', low: 0.5, high: 0.9, release: 0.2 });
 *     addEventListener('click', () => sm.play());
 *   });
 * </script>
 * ```
 *
 * Where to read on: the format (`control.ts`), what is measured (`analyzer.ts`, and live, `ear.ts`),
 * the mapping object (`mapper.ts`), opening a sound (`open.ts`), the scene a page draws from
 * (`scene.ts`), and each library's recipe (`adapters.ts`). A second file, `soundmap-maps.js`, adds
 * what a page seldom needs whole (`maps/index.ts`): the ready-made looks, the shader snippets, and a
 * function for each of the 78 ways a sound tool is a picture tool.
 * @module
 */
export { audioTexture, bands, bars, followLottie, followTimeline, followVideo, liveUniforms, numbers, setUniforms, soundPixels } from './adapters';
export { analyze, analyzeInTurns, analyzeStem, beatsOf, channelsOf } from './analyzer';
export { calmHits, calmMapping } from './calm';
export { Control, CONTROL_FORMAT, encodeChannel, levelOfRms, openControl, readControl, rmsOfLevel } from './control';
export { Ear, elementNode, microphone, outputLatency } from './ear';
export { curveOf, evaluate, Mapper, readerOf, readMapping } from './mapper';
export { open } from './open';
export { Scene } from './scene';
