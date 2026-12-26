// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
#include "tunnel_scene.glsl"
const int SHUTTER_SAMPLES = 12;
const float SHUTTER = 0.5 / 30.0;
void mainImage(out vec4 o, in vec2 fc) {
    vec2 uv = (2.0 * fc - iResolution.xy) / iResolution.x;
    float j = interleavedGradientNoise(fc, iFrame);
    vec3 col = vec3(0.0);
    for (int i = 0; i < SHUTTER_SAMPLES; i++) {
        col += scene(uv, iTime + SHUTTER * ((float(i) + j) / float(SHUTTER_SAMPLES) - 0.5));
    }
    o = vec4(linearToSrgb(tonemapAgX(col / float(SHUTTER_SAMPLES) * 1.4)) + ditherTPDF(fc, iFrame), 1.0);
}
