/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/**
 * The script of a `blood` scene's page: the host, given the wire's driver.
 * @module
 */

import { blood } from './blood.ts';
import { start } from './shell.ts';

void start(blood);
