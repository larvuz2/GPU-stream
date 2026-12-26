// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
#include "tunnel_scene.glsl"
void mainImage(out vec4 o, in vec2 fc) {
    vec2 uv = (2.0 * fc - iResolution.xy) / iResolution.x;
    o = vec4(linearToSrgb(tonemapAgX(scene(uv, iTime) * 1.4)) + ditherTPDF(fc, iFrame), 1.0);
}
