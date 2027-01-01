/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * Checks of how the film follows the music (`sync.ts`), which run under Node with no page (`npm test -- scoreroom`). A failure throws.
 * @module
 */
import { DRIFT_SEEK_SEC, endOfFilm, follow, learnLead, RATE_LIMIT, type Film } from './sync';

/**
 * Fails unless a condition holds.
 *
 * @param condition The condition.
 * @param message What failed.
 * @throws Error Where the condition does not hold.
 */
function check(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

const film = (over: Partial<Film>): Film => ({ timeSec: 5, durationSec: 24, paused: false, seeking: false, ...over });
const playing = { playing: true, positionSec: 5 };

check(follow(playing, film({}), false).rate === 1, 'in step, the film plays at its own rate');
check(follow(playing, film({ timeSec: 5.015 }), false).rate === 1, 'a drift under the threshold is left alone');
const ahead = follow(playing, film({ timeSec: 5.05 }), false);
check(ahead.rate < 1 && ahead.seekSec === null && ahead.correcting, 'a film ahead is slowed');
check(follow(playing, film({ timeSec: 4.95 }), false).rate > 1, 'a film behind is hastened');
check(follow(playing, film({ timeSec: 5.01 }), true).rate < 1, 'a correction runs on past the threshold that started it');
check(!follow(playing, film({ timeSec: 5.004 }), true).correcting, 'and stops once the two are together');
check(follow(playing, film({ timeSec: 4.9 }), false).rate <= 1 + RATE_LIMIT + 1e-9, 'the rate has a limit');
const far = follow(playing, film({ timeSec: 5 + DRIFT_SEEK_SEC + 0.01 }), false, 0.1);
check(far.seekSec !== null && Math.abs(far.seekSec - 5.1) < 1e-9 && far.rate === 1, 'a large drift is sought, ahead by the lead');
check(follow(playing, film({ paused: true }), false).seekSec === null, 'a paused film already in place only starts');
check(follow(playing, film({ timeSec: 9, seeking: true }), false).seekSec === null, 'a film seeking is left to arrive');

const stopped = { playing: false, positionSec: 12 };
const scrub = follow(stopped, film({ paused: true }), false);
check(scrub.seekSec === 12 && !scrub.run, 'stopped, the film stands where the playhead is');
check(follow(stopped, film({ paused: true, timeSec: 12.005 }), false).seekSec === null, 'within a frame it is left');
const past = follow({ playing: true, positionSec: 30 }, film({ timeSec: 24, paused: true }), false);
check(!past.run && past.seekSec === null, 'past its end the film holds its last frame');

check(learnLead(0.1, -0.05) > 0.14, 'a film behind after a seek is aimed further ahead next time');
check(learnLead(0.1, 0.5) === 0, 'and never behind');

check(endOfFilm({ playing: true, positionSec: 24 }, 24, false), 'at the film’s end the music stops');
check(!endOfFilm({ playing: true, positionSec: 24 }, 24, true), 'unless it loops');
check(!endOfFilm({ playing: true, positionSec: 10 }, 24, false) && !endOfFilm({ playing: true, positionSec: 30 }, null, false), 'and not before, nor with no end');
