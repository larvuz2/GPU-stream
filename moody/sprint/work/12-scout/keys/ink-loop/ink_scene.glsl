// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Ink rising and folding in clear water: a density field drawn as lit pigment.
const float LOOP_SECONDS = 6.0;
float inkAt(vec2 p, float t);
vec3 draw(vec2 uv, float t) {
    float d = inkAt(uv, t), e = 0.012;
    vec2 g = vec2(inkAt(uv + vec2(e, 0), t) - d, inkAt(uv + vec2(0, e), t) - d) / e;
    float body = smoothstep(-0.16, 0.16, d);
    float lit = clamp(0.5 + 0.13 * dot(g, normalize(vec2(-0.6, 0.8))), 0.0, 1.0);
    vec3 paper = mix(vec3(0.90, 0.86, 0.78), vec3(0.78, 0.80, 0.80), 0.5 - 0.3 * uv.y);
    vec3 ink = mix(vec3(0.02, 0.05, 0.16), vec3(0.06, 0.36, 0.62), lit);
    ink = mix(ink, vec3(0.95, 0.22, 0.12), smoothstep(0.62, 0.95, lit) * 0.8);
    return mix(paper, ink, body);
}
float inkOf(vec2 p, float z) {
    vec2 q = p * 1.25 - vec2(0.0, 0.42 * z);
    vec2 w = vec2(gradientNoise(vec3(q, z * 0.35)), gradientNoise(vec3(q + 7.3, z * 0.35)));
    return fbm(vec3(q + 1.1 * w, z * 0.35), 5, 2.01, 0.5);
}
