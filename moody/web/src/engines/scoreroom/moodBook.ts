/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The moods there are, read from their files; loaded at the first asking (`allMoods` of `moods.ts`).
 * @module
 */
import { readMoods, type Mood } from './moods';
import filmMoodData from './moods-film.json';
import moodData from './moods.json';

/** The moods. */
export const MOODS: readonly Mood[] = [...readMoods(moodData), ...readMoods(filmMoodData)];
