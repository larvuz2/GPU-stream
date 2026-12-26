// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Inside a lightning bolt: the branching channel, seen close, in a storm. Loops every LOOP s.

const float LOOP = 5.0;

// Distance to a jagged path x(y), the jags crawling on a circle in time so they loop.
float jag(float y, float seed, float amp, vec2 ring) {
    float x = 0.0, a = amp, f = 2.6;
    for (int i = 0; i < 5; i++) {
        x += a * gradientNoise(vec2(y * f + seed + ring.x * (1.0 + float(i) * 0.6), seed * 1.7 + ring.y * (1.0 + float(i) * 0.6)));
        a *= 0.5;
        f *= 2.15;
    }
    return x;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / W;
    float t = mod(iTime, LOOP);
    float w = 6.2831853 * t / LOOP;
    vec2 ring = vec2(cos(w), sin(w)) * 1.4;
    // the strokes: the channel flashes again and again
    float s = fract(t / 1.25);
    float flash = 1.0 + 1.6 * exp(-s * 9.0) + 0.8 * exp(-abs(s - 0.22) * 30.0);

    vec2 q = p;
    q.x += 0.015 * sin(w * 9.0) * exp(-s * 12.0);
    float cloud = fbm(vec3(q * vec2(2.2, 2.8) + vec2(0.0, ring.x * 0.25), ring.y * 0.35), 5, 2.05, 0.55);
    float cloud2 = fbm(vec3(q * 5.0 + 7.0, ring.x * 0.4), 4, 2.05, 0.55);
    vec3 col = mix(vec3(0.004, 0.012, 0.055), vec3(0.020, 0.060, 0.230), smoothstep(-0.35, 0.55, cloud + 0.4 * cloud2));

    float main = jag(p.y, 3.0, 0.26, ring) + 0.04;
    // the nearest of the path's points around this height, so the glow follows the jags
    float d = 1e3;
    for (int i = -4; i <= 4; i++) {
        float y = p.y + float(i) * 0.018;
        d = min(d, length(vec2(p.x - jag(y, 3.0, 0.26, ring) - 0.04, p.y - y)));
    }
    d = min(d, abs(p.x - main));
    float wide = 0.010 + 0.006 * gradientNoise(vec2(p.y * 7.0 - t * 4.0, 1.0)) + 0.004 * exp(-s * 8.0);
    float light = exp(-length(vec2(p.x - 0.04 - 0.26 * gradientNoise(vec2(p.y * 2.6 + 3.0 + ring.x, 5.1 + ring.y)), 0.0)) * 7.0);
    col += vec3(0.10, 0.05, 0.55) * light * (0.45 + 1.7 * smoothstep(-0.2, 0.6, cloud2)) * flash;
    col += vec3(0.42, 0.14, 1.0) * exp(-max(d - wide, 0.0) * 34.0) * 0.85 * flash;
    col += vec3(0.75, 0.55, 1.0) * exp(-max(d - wide, 0.0) * 160.0) * 1.3;
    col += vec3(1.0, 0.97, 1.0) * smoothstep(wide, wide * 0.35, d) * 3.0;
    // pulses of charge running down
    float run = fract(p.y * 1.3 + t * 1.6);
    col += vec3(0.8, 0.8, 1.0) * exp(-d * 55.0) * exp(-abs(run - 0.5) * 16.0) * 1.4;

    // branches leave the channel and thin away
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        vec3 h = hash32(vec2(fi, 4.0));
        float y0 = 0.86 - fi * 0.19 - 0.17 * h.x;
        float side = (i == 2 || i == 5) ? (mod(fi, 2.0) < 0.5 ? 1.0 : -1.0) : (mod(fi, 2.0) < 0.5 ? -1.0 : 1.0);
        float x0 = jag(y0, 3.0, 0.26, ring) + 0.04;
        float len = 0.22 + 0.34 * h.y;
        float u = clamp((p.x - x0) * side / len, 0.0, 1.0);
        float y = y0 - u * len * (0.45 + 0.7 * h.z) + jag(u * len * 2.2, 11.0 + fi, 0.13, ring) * u;
        float end = max((p.x - x0) * side - len, max(-(p.x - x0) * side, 0.0));
        float bd = length(vec2((p.y - y) * 0.7, end));
        float thick = (1.0 - u) * 0.0045 + 0.0006;
        float on = 0.45 + 0.55 * smoothstep(-0.2, 0.7, sin(w * 3.0 + fi * 2.4));
        col += vec3(0.45, 0.18, 1.0) * exp(-max(bd - thick, 0.0) * 75.0) * 0.55 * (1.0 - u * 0.7) * on * flash;
        col += vec3(0.95, 0.88, 1.0) * smoothstep(thick + 1.2 / W, thick * 0.3, bd) * (1.6 - u) * on;
    }
    // ions streaming past the eye
    for (int i = 0; i < 70; i++) {
        vec3 h = hash32(vec2(float(i), 21.0));
        float z = fract(h.z + t / LOOP * 2.0);
        vec2 dir = (h.xy - 0.5) * vec2(0.7, 1.2);
        vec2 at = dir / (1.15 - z) * 0.6;
        vec2 rel = p - at;
        vec2 ax = normalize(dir + 1e-4);
        float along = clamp(dot(rel, ax), -0.028 * z * z, 0.0);
        float pd = length(rel - ax * along);
        col += vec3(0.6, 0.55, 1.0) * exp(-pd * W * 0.55) * z * z * 1.3;
    }
    col = linearToSrgb(tonemapACES(col)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
