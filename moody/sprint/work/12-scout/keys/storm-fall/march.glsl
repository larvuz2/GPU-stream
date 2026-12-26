// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The same fall with the noise marched as one volume, in steps that grow with the distance.

const vec2 AXIS = vec2(540.0, 820.0);

float ramp(float a, float b, float x) { return smoothstep(a, b, x); }

// How far down the camera is, in layer units.
float depthKey(float t) {
    float d = mix(0.0, 3.2, clamp((t - 11.0) / 4.0, 0.0, 1.0));
    d += 5.3 * clamp((t - 15.0) / 3.6, 0.0, 1.0);
    d += 6.0 * ramp(18.6, 24.0, t) + 3.4 * clamp((t - 23.0) / 7.0, 0.0, 1.0);
    return d;
}

const int OCTAVES = 6;
// Each step is `GROW` times as far from the camera as the last: what is near is cut finely, where the eye sees it.
const float NEAR = 0.22;
const float REACH = 6.0;
const float GROW = 1.135;

// The cloud at a depth: how much there is of it, and its color. `s` is the place on the plane, already turned.
float cloud(vec2 s, float z, float r, float foot, int octaves) {
    float kind = z + 0.5 * sin(s.x * 1.3) * cos(s.y * 1.7);
    float decks = 0.5 + 0.5 * cos((kind - 0.9) * 2.6);
    float deep = ramp(8.0, 9.2, z);
    float a = 2.2 * log(r + 0.2);
    vec2 arm = mat2(cos(a), sin(a), -sin(a), cos(a)) * s / (r + 0.25);
    vec3 p = mix(vec3(s * vec2(1.5, 2.1), z * 1.5), vec3(arm * 2.3, r * 2.4 + z * 1.1), deep) * 1.25;
    float n = fbmVolumeLod(p, octaves, foot);
    float bank = n + 0.24 * decks - 0.20;
    float wall = n * 1.4 + 0.55 * ramp(0.35, 2.6, r) - 0.32;
    return ramp(0.0, 0.22, mix(bank, wall, deep));
}

vec3 fall(vec2 px, float t) {
    float depth = depthKey(t);
    vec2 uv = (px - AXIS) / 540.0;
    float far = length(uv);
    vec3 haze = mix(vec3(0.60, 0.42, 0.28), vec3(0.17, 0.09, 0.07), ramp(2.0, 6.0, depth));
    haze = mix(haze, vec3(0.045, 0.015, 0.016), ramp(8.0, 12.0, depth));
    vec3 sum = vec3(0.0);
    float through = 1.0;
    float jitter = hash12(floor(gl_FragCoord.xy));
    float rel = NEAR * (1.0 + (GROW - 1.0) * 0.35 * jitter) / GROW;
    for (int i = 0; i < 27; i++) {
        rel *= GROW;
        float z = depth + rel;
        if (z < 0.6 || rel > REACH) continue;
        vec2 w = uv * rel * 1.15;
        float r = length(w);
        float turn = 0.16 * t + 0.35 * z + 1.5 / (r + 0.7);
        vec2 s = vec2(cos(turn) * w.x + sin(turn) * w.y, cos(turn) * w.y - sin(turn) * w.x);
        float foot = rel * 0.008;
        float thick = cloud(s, z, r, foot, OCTAVES);
        if (thick <= 0.003) continue;
        // Light comes down the open middle: what has less cloud toward it and above is lit.
        float over = cloud(s * (1.0 - 0.22 / (r + 0.3)), z - 0.30, r, 0.1, 2);
        float lit = clamp(0.62 + 0.95 * (thick - over), 0.0, 1.0);
        vec3 tint = mix(vec3(0.95, 0.88, 0.74), vec3(0.70, 0.40, 0.19), ramp(3.2, 4.0, z));
        tint = mix(tint, vec3(0.34, 0.39, 0.50), ramp(5.6, 6.4, z));
        float deep = ramp(8.0, 9.2, z);
        tint = mix(tint, mix(vec3(0.62, 0.19, 0.08), vec3(0.90, 0.46, 0.18), 0.5 + 0.5 * sin(z * 2.3)), deep);
        vec3 c = tint * mix(0.30, 1.30, lit);
        c *= mix(1.0, 0.34 + 2.1 * exp(-r * 0.95), deep);
        c += deep * vec3(1.0, 0.62, 0.30) * pow(ramp(0.6, 1.0, lit), 2.0) * exp(-r * 0.7) * 0.7;
        c = mix(c, haze, ramp(1.0, 5.6, rel) * 0.85);
        float alpha = 1.0 - exp(-thick * 7.0 * rel * (GROW - 1.0) * ramp(0.2, 0.7, rel) * (1.0 - ramp(4.6, 6.0, rel)));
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
