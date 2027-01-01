/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * What a page seldom needs whole, as a second file beside the kit (`soundmap-maps.js`): the
 * ready-made looks ({@link LOOKS}), shader snippets ({@link glsl}), and {@link maps}, a function for
 * each of the 78 ways a sound tool is a picture tool, which `mappings.json` tells in words.
 *
 * The functions work on plain numbers and lists, so they run on samples, on pixels, or on a value a
 * page draws from; they are for working a number out, for a small picture, or for a test. A whole
 * film is for the shader snippets, and a whole mix for the audio graph.
 * @module
 */
import * as automation from './automation';
import * as delay from './delay';
import * as dynamics from './dynamics';
import * as editing from './editing';
import * as filters from './filters';
import * as gain from './gain';
import * as measurement from './measurement';
import * as mixing from './mixing';
import * as oscillators from './oscillators';
import * as performance from './performance';
import * as picture from './picture';
import * as routing from './routing';
import * as sampling from './sampling';
import * as spectrum from './spectrum';

export { lookOf, LOOKS } from '../presets';
export { glsl, shader } from './glsl';

/** Every function of every family, by its name. */
export const maps = {
  ...picture,
  ...sampling,
  ...oscillators,
  ...filters,
  ...spectrum,
  ...gain,
  ...mixing,
  ...dynamics,
  ...editing,
  ...delay,
  ...automation,
  ...performance,
  ...routing,
  ...measurement,
};
