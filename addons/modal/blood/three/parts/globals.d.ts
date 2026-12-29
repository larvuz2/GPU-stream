/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */

/** What the build writes into a three page's window. */
interface Window {
    /** The files of `assets/`, in base64, in the one-page build. */
    __moodyAssets?: Record<string, string>;
    /** The addresses `scene.json` names under `media`. */
    __moodyMedia?: Record<string, string>;
}
