// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
#include "ink_scene.glsl"
// gradientNoise and its fbm are centered on zero; a field with a mean has it taken out before the mix and put back.
float inkAt(vec2 p, float t) {
    float k = smoothstep(0.0, 1.0, t / LOOP_SECONDS);
    return ((1.0 - k) * inkOf(p, t) + k * inkOf(p, t - LOOP_SECONDS)) / sqrt((1.0 - k) * (1.0 - k) + k * k);
}
void mainImage(out vec4 o, in vec2 fc) {
    vec2 uv = (2.0 * fc - iResolution.xy) / iResolution.x;
    o = vec4(linearToSrgb(draw(uv, mod(iTime, LOOP_SECONDS))) + ditherTPDF(fc, iFrame), 1.0);
}
