// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The fall through the storm as V02 of the Shader artist draws it from second 13: flat layers in perspective.

const vec2 AXIS = vec2(540.0, 820.0);

float ramp(float a, float b, float x) { return smoothstep(a, b, x); }

// How far down the camera is, in layer units.
float depthKey(float t) {
    float d = mix(0.0, 3.2, clamp((t - 11.0) / 4.0, 0.0, 1.0));
    d += 5.3 * clamp((t - 15.0) / 3.6, 0.0, 1.0);
    d += 6.0 * ramp(18.6, 24.0, t) + 3.4 * clamp((t - 23.0) / 7.0, 0.0, 1.0);
    return d;
}

const int LAYERS = 26;

vec3 fall(vec2 px, float t) {
    float depth = depthKey(t);
    vec2 uv = (px - AXIS) / 540.0;
    float far = length(uv);
    vec3 haze = mix(vec3(0.60, 0.42, 0.28), vec3(0.17, 0.09, 0.07), ramp(2.0, 6.0, depth));
    haze = mix(haze, vec3(0.045, 0.015, 0.016), ramp(8.0, 12.0, depth));
    vec3 sum = vec3(0.0);
    float through = 1.0;
    for (int i = 0; i < LAYERS; i++) {
        float z = 0.9 + 0.72 * float(i);
        float rel = z - depth;
        if (rel < 0.06 || rel > 6.0) continue;
        float kind = z < 3.6 ? 0.0 : z < 6.0 ? 1.0 : z < 8.6 ? 2.0 : 3.0;
        vec2 w = uv * rel * 1.15;
        float r = length(w);
        float turn = 0.16 * t + 0.9 * float(i) + 1.5 / (r + 0.7);
        vec2 s = vec2(cos(turn) * w.x + sin(turn) * w.y, cos(turn) * w.y - sin(turn) * w.x);
        float foot = rel * 0.0032;
        vec3 p;
        float cover;
        if (kind < 2.5) {
            p = vec3(s * vec2(1.5, 2.1), float(i) * 3.1);
            float warp = fbm(p * 0.9 + 11.0, 3, 2.0, 0.55);
            p.xy += warp * 1.1;
            float n = fbmVolumeLod(p * 1.4, 7, foot * 3.0);
            cover = ramp(-0.06, 0.34, n + (kind > 1.5 ? 0.13 : 0.0) - 0.34 * exp(-far * far * 5.0));
        } else {
            // Walls of the storm: spiral arms around an open middle.
            float a = atan(s.y, s.x);
            vec2 ring = vec2(cos(a + 2.2 * log(r + 0.2)), sin(a + 2.2 * log(r + 0.2)));
            float n = fbmVolumeLod(vec3(ring * 2.3, r * 2.4 + float(i) * 5.3), 6, foot * 7.0);
            p = vec3(ring * 2.3, r * 2.4 + float(i) * 5.3);
            cover = ramp(-0.10, 0.28, n * 1.5 + 0.55 * ramp(0.35, 2.6, r) - 0.30);
        }
        if (cover <= 0.003) continue;
        float lit = fbm(p * 2.7 + 5.0, 4, 2.0, 0.55) - fbm(p * 2.7 + 5.0 + vec3(0.18 * normalize(s + 1e-4), 0.0), 4, 2.0, 0.55);
        vec3 tint = kind < 0.5 ? vec3(0.95, 0.88, 0.74) : kind < 1.5 ? vec3(0.70, 0.40, 0.19) : kind < 2.5 ? vec3(0.34, 0.39, 0.50) : mix(vec3(0.62, 0.19, 0.08), vec3(0.90, 0.46, 0.18), hash11(float(i)) * 0.7);
        float shade = clamp(0.85 + (kind > 2.5 ? 3.4 : 1.9) * lit, 0.2, 1.9);
        vec3 c = tint * shade;
        if (kind > 2.5) c *= 0.34 + 2.1 * exp(-r * 0.95) + 0.55 * ramp(0.1, 0.5, cover * (1.0 - cover) * 2.0);
        if (kind > 2.5) c += vec3(1.0, 0.62, 0.30) * pow(ramp(0.0, 0.45, lit), 2.0) * exp(-r * 0.7) * 0.7;
        c = mix(c, haze, ramp(1.0, 5.6, rel) * 0.85);
        float alpha = cover * ramp(0.06, 0.55, rel) * (1.0 - ramp(4.6, 6.0, rel)) * (kind < 0.5 ? 0.9 : 0.95);
        sum += through * alpha * c;
        through *= 1.0 - alpha;
        if (through < 0.02) break;
    }
    float a = atan(uv.y, uv.x) + 3.0 * log(far + 0.08) - 0.35 * t;
    float swirl = fbm(vec3(cos(a) * 2.4, sin(a) * 2.4, far * 6.0 - t * 0.5), 5, 2.0, 0.55);
    vec3 back = mix(haze, vec3(0.42, 0.14, 0.07), ramp(1.0, 0.0, far * 1.4) * (1.0 - ramp(3.0, 7.0, depth)));
    back *= 1.0 + 0.5 * swirl;
    back += vec3(0.95, 0.42, 0.12) * ramp(8.0, 13.0, depth) * exp(-far * far * 6.0) * clamp(0.75 + 1.7 * swirl, 0.0, 1.8);
    back += vec3(0.30, 0.36, 0.45) * (1.0 - ramp(1.0, 5.0, depth)) * exp(-far * far * 2.0) * 0.3;
    return srgbToLinear(clamp(sum + through * back, 0.0, 1.0));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime + 13.0;
    float k = 1920.0 / iResolution.y;
    vec2 px = vec2(fragCoord.x * k, 1920.0 - fragCoord.y * k);
    vec3 col = fall(px, t);
    vec2 v = (px - vec2(540.0, 900.0)) / vec2(900.0, 1400.0);
    col *= 1.0 - 0.45 * dot(v, v);
    col = col * 1.08 / (1.0 + 0.10 * col);
    col = linearToSrgb(clamp(col, 0.0, 1.0));
    col += (hash12(fragCoord + fract(t)) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
