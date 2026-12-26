// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
#include "ink_scene.glsl"
float inkAt(vec2 p, float t) { return inkOf(p, t); }
void mainImage(out vec4 o, in vec2 fc) {
    vec2 uv = (2.0 * fc - iResolution.xy) / iResolution.x;
    float t = mod(iTime, LOOP_SECONDS);
    vec3 col = draw(uv, t);
    float k = smoothstep(LOOP_SECONDS - 1.0, LOOP_SECONDS, t);
    if (k > 0.0) col = mix(col, draw(uv, t - LOOP_SECONDS), k);
    o = vec4(linearToSrgb(col) + ditherTPDF(fc, iFrame), 1.0);
}
