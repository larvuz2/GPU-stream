// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// Balls racing past a chasing camera: a raymarched scene to time a shutter on.
const int SHUTTER_SAMPLES = 1;
const float SHUTTER = 0.5 / 30.0;
float mapT(vec3 p, float t) {
    float d = p.y + 0.5;
    p.z += 9.0 * t;
    vec2 id = floor(p.xz / 2.0);
    p.xz = mod(p.xz, 2.0) - 1.0;
    p.y -= 0.35 * abs(sin(6.0 * t + id.x * 2.0 + id.y));
    return min(d, length(p) - 0.5);
}
vec3 scene(vec2 uv, float t) {
    vec3 ro = vec3(0.0, 1.6, 0.0), rd = normalize(vec3(uv.x, uv.y - 0.35, -1.5));
    float s = 0.0;
    for (int i = 0; i < 80; i++) { float d = mapT(ro + rd * s, t) * 0.8; s += d; if (d < 0.001 || s > 30.0) break; }
    if (s > 30.0) return vec3(0.02, 0.03, 0.08);
    vec3 p = ro + rd * s; vec2 e = vec2(0.002, 0.0);
    vec3 n = normalize(vec3(mapT(p + e.xyy, t) - mapT(p - e.xyy, t), mapT(p + e.yxy, t) - mapT(p - e.yxy, t), mapT(p + e.yyx, t) - mapT(p - e.yyx, t)));
    vec3 l = normalize(vec3(0.5, 0.8, 0.3)); float sh = 1.0, u = 0.03;
    for (int i = 0; i < 24; i++) { float d = mapT(p + l * u, t); sh = min(sh, 10.0 * d / u); u += max(d, 0.03); if (sh < 0.01) break; }
    vec3 c = p.y < -0.49 ? vec3(0.12, 0.14, 0.2) : vec3(0.9, 0.25, 0.08);
    return c * (0.15 + 2.2 * max(dot(n, l), 0.0) * clamp(sh, 0.0, 1.0)) * exp(-0.06 * s);
}
void mainImage(out vec4 o, in vec2 fc) {
    vec2 uv = (2.0 * fc - iResolution.xy) / iResolution.x;
    float j = interleavedGradientNoise(fc, iFrame);
    vec3 col = vec3(0.0);
    for (int i = 0; i < SHUTTER_SAMPLES; i++) col += scene(uv, iTime + SHUTTER * ((float(i) + (SHUTTER_SAMPLES > 1 ? j : 0.5)) / float(SHUTTER_SAMPLES) - 0.5));
    o = vec4(linearToSrgb(tonemapAgX(col / float(SHUTTER_SAMPLES))) + ditherTPDF(fc, iFrame), 1.0);
}
