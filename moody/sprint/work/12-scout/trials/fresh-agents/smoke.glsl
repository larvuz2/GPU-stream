// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

const float LOOP_SECONDS = 6.0;
const float FIELD_MEAN = 0.0;
float density(vec2 p, float t) {
    vec2 q = p * vec2(1.25, 0.85) - vec2(0.0, 0.36 * t);
    vec2 bend = vec2(gradientNoise(vec3(q, t * 0.2)), gradientNoise(vec3(q + 7.3, t * 0.2)));
    return fbm(vec3(q + 1.1 * bend, t * 0.2), 5, 2.01, 0.5);
}
float loopedDensity(vec2 p, float time) {
    float t = mod(time, LOOP_SECONDS);
    float k = smoothstep(0.0, 1.0, t / LOOP_SECONDS);
    float now = density(p, t) - FIELD_MEAN, before = density(p, t - LOOP_SECONDS) - FIELD_MEAN;
    return FIELD_MEAN + ((1.0 - k) * now + k * before) / sqrt((1.0 - k) * (1.0 - k) + k * k);
}
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y * 1.6;
    float d = loopedDensity(uv, iTime);
    float left = loopedDensity(uv + vec2(-0.09, 0.03), iTime);
    float thick = smoothstep(-0.22, 0.45, d);
    float lit = clamp(0.45 + 1.6 * (d - left), 0.0, 1.0) * mix(1.15, 0.55, fragCoord.x / iResolution.x);
    vec3 color = thick * thick * mix(vec3(0.03, 0.006, 0.09), vec3(0.42, 0.16, 0.85), lit);
    fragColor = vec4(linearToSrgb(color) + ditherTPDF(fragCoord, iFrame), 1.0);
}
