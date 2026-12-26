// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// A flight down a neon tunnel that surges on a beat every half second.
const float BPM_STEP = 0.5;
float travel(float t) {
    float b = floor(t / BPM_STEP), f = fract(t / BPM_STEP);
    return 3.2 * (b + 1.0 - pow(1.0 - f, 3.0)) + 2.0 * t;
}
vec3 scene(vec2 uv, float t) {
    uv += 0.13 * vec2(sin(t * 1.3), cos(t * 1.1));
    float r = max(length(uv), 0.015);
    float ang = atan(uv.y, uv.x) + 0.35 * sin(t * 0.9) + 0.25 / r * 0.25;
    float z = 0.55 / r + travel(t);
    float lane = ang / 6.28318 * 14.0;
    float id = floor(lane), ring = floor(z);
    vec2 q = vec2(fract(lane) - 0.5, fract(z) - 0.5);
    float h = hash12(vec2(mod(id, 14.0), ring));
    float w = 0.55 / (r * r) / iResolution.y * 2.0;
    float bar = smoothstep(0.10 + 0.03 / r * 0.05, 0.05, abs(q.x)) * smoothstep(0.36 + w, 0.36 - w * 0.5, abs(q.y));
    float glow = exp(-14.0 * abs(q.x)) * smoothstep(0.5, 0.2, abs(q.y));
    vec3 c = mix(vec3(0.02, 0.75, 1.0), vec3(1.0, 0.06, 0.45), step(0.55, h));
    c = mix(c, vec3(1.0, 0.7, 0.15), step(0.9, h));
    float on = step(0.35, h);
    float fog = smoothstep(0.02, 0.45, r);
    float pulse = exp(-5.0 * fract(t / BPM_STEP));
    vec3 col = c * on * (bar * 1.3 + glow * 0.3) * fog;
    col += vec3(0.5, 0.25, 1.0) * exp(-9.0 * r) * (0.6 + 2.0 * pulse);
    return col + vec3(0.006, 0.004, 0.015);
}
