// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V52, four notes on one string. The first four are single normal modes, y = sin(n pi s) cos(2 pi n F t);
// the last is an ideal pluck by d'Alembert's solution, y = (f(s + 2 F t) + f(s - 2 F t)) / 2, with f the
// odd, two-periodic extension of the plucked triangle. Time is slowed: mode n swings n times a slow F.
// Coordinates are pixels of a 1080x1920 frame, y down; the string stands from BOTTOM (s = 0) to TOP (s = 1).

#define PI 3.14159265359

const float TOP = 470.0;
const float BOTTOM = 1350.0;
const float MIDDLE = 515.0;
const float SWING = 335.0;
const float SLOW = 1.25;
const float PLUCK_SLOW = 0.55;
const float PLUCK_AT = 0.18;
const float NOTE = 4.0;
const float FREE = 16.0;

vec3 noteColor(float n) {
    if (n < 1.5) return vec3(1.0, 0.42, 0.06);
    if (n < 2.5) return vec3(1.0, 0.08, 0.36);
    if (n < 3.5) return vec3(0.03, 0.55, 1.0);
    if (n < 4.5) return vec3(0.34, 1.0, 0.07);
    return vec3(1.0, 0.72, 0.28);
}

float onsetOf(float n) {
    return NOTE * (n - 1.0);
}

float triangle(float u) {
    u = mod(u + 1.0, 2.0) - 1.0;
    float a = abs(u);
    float y = a < PLUCK_AT ? a / PLUCK_AT : (1.0 - a) / (1.0 - PLUCK_AT);
    return u < 0.0 ? -y : y;
}

// Offset in pixels of note n (5 is the free pluck) at height s and time t.
float noteShape(float n, float s, float t) {
    float age = max(t - onsetOf(n), 0.0);
    if (n > 4.5) {
        float shift = 2.0 * PLUCK_SLOW * age;
        return SWING * 1.08 * exp(-age / 9.0) * 0.5 * (triangle(s + shift) + triangle(s - shift));
    }
    return SWING * (1.04 - 0.05 * n) * exp(-age / 7.0) * sin(n * PI * s) * cos(2.0 * PI * SLOW * n * age);
}

float noteAt(float t) {
    return clamp(floor(t / NOTE) + 1.0, 1.0, 5.0);
}

float stringX(float s, float t) {
    float n = noteAt(t);
    float x = noteShape(n, s, t);
    if (n > 1.5) x = mix(noteShape(n - 1.0, s, t), x, smoothstep(0.0, 0.1, t - onsetOf(n)));
    return MIDDLE + x;
}

float glowLine(float d, float width) {
    return exp(-d * d / (width * width));
}

float harmonic(float n) {
    return 2.0 * sin(n * PI * PLUCK_AT) / (n * n * PI * PI * PLUCK_AT * (1.0 - PLUCK_AT));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = vec2(fragCoord.x / iResolution.x * 1080.0, (1.0 - fragCoord.y / iResolution.y) * 1920.0);
    float t = iTime;
    float n = noteAt(t);
    float age = t - onsetOf(n);
    float blend = n > 1.5 ? smoothstep(0.0, 0.25, age) : 1.0;
    vec3 tint = mix(noteColor(max(n - 1.0, 1.0)), noteColor(n), blend);
    float ring = exp(-age / 1.2);

    float s = (BOTTOM - p.y) / (BOTTOM - TOP);
    float along = clamp(s, 0.0, 1.0);
    vec2 toSpine = vec2(p.x - MIDDLE, p.y - clamp(p.y, TOP, BOTTOM));
    float spine = length(toSpine);

    // Air: a glow around the instrument, and the pressure waves each pluck sends out.
    vec3 col = vec3(0.002, 0.002, 0.007) + tint * 0.011 * exp(-spine / 420.0) * (1.0 + 1.6 * ring);
    float wave = spine - 130.0 * t;
    float crest = pow(0.5 + 0.5 * cos(2.0 * PI * wave / (190.0 / n)), 3.0);
    col += tint * crest * 0.014 * exp(-spine / 520.0) * smoothstep(60.0, 300.0, spine);
    col += tint * glowLine(spine - 900.0 * age, 26.0) * 0.09 * exp(-age / 0.7);

    // Dust drifting upward, lit by the string.
    for (int layer = 0; layer < 2; layer++) {
        float cell = layer == 0 ? 120.0 : 190.0;
        vec2 q = p + vec2(12.0 * sin(0.4 * t + p.y / 260.0 + float(layer)), t * (layer == 0 ? 22.0 : 38.0));
        vec2 id = floor(q / cell);
        vec2 r = hash22(id + 37.0 * float(layer));
        float d = length(q - (id + 0.25 + 0.5 * r) * cell);
        col += tint * glowLine(d, 3.0 + 2.5 * r.x) * 0.4 * r.y * exp(-spine / 380.0);
    }

    if (s >= 0.0 && s <= 1.0) {
        // The loops themselves: the space each mode sweeps.
        if (n < 4.5) {
            float reach = SWING * (1.04 - 0.05 * n) * exp(-age / 7.0) * abs(sin(n * PI * s)) * smoothstep(0.0, 0.2, age + step(n, 1.5));
            float off = abs(p.x - MIDDLE);
            float inside = 1.0 - smoothstep(reach - 2.0, reach + 2.0, off);
            col += tint * inside * (0.025 + 0.11 * pow(off / max(reach, 1.0), 4.0));
            col += tint * glowLine(off - reach, 3.0) * 0.32;
        } else {
            // The four smooth shapes hidden in the pluck, at their true shares.
            for (int k = 1; k <= 4; k++) {
                float m = float(k);
                float x = MIDDLE + SWING * 1.08 * exp(-age / 9.0) * harmonic(m) * sin(m * PI * s) * cos(2.0 * PI * PLUCK_SLOW * m * age);
                col += noteColor(m) * glowLine(p.x - x, 4.0) * 0.55 * smoothstep(0.2, 1.2, age);
            }
        }

        // The last instants of the swing, the older the fainter.
        float trail = n > 4.5 ? 0.2 : 0.13;
        vec3 fan = vec3(0.0);
        for (int k = 0; k < 26; k++) {
            float back = float(k) / 26.0;
            float then = t - trail * back;
            if (then < 0.0) then = -then;
            float x = stringX(along, then);
            float slope = (stringX(min(along + 0.004, 1.0), then) - stringX(max(along - 0.004, 0.0), then)) / ((min(along + 0.004, 1.0) - max(along - 0.004, 0.0)) * (BOTTOM - TOP));
            float d = abs(p.x - x) / sqrt(1.0 + slope * slope);
            float far = max(d, abs(p.x - x) - 25.0);
            float weight = (1.0 - back) * (1.0 - back);
            fan += mix(tint, tint.zxy, back * 0.55) * glowLine(d, 5.5) * weight;
            if (k == 0) {
                col += vec3(1.0, 0.95, 0.88) * glowLine(d, 3.6) * 1.5;
                col += tint * (glowLine(far, 16.0) * 0.55 + 0.15 * exp(-far / 55.0));
            }
        }
        col += fan * 0.23;
    }

    // Bridges.
    for (int k = 0; k < 2; k++) {
        float y = k == 0 ? TOP : BOTTOM;
        vec2 q = abs(p - vec2(MIDDLE, y)) - vec2(150.0, 7.0);
        float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 6.0;
        col = mix(col, vec3(0.55, 0.36, 0.16), 1.0 - smoothstep(-1.0, 1.0, d));
        col += vec3(0.5, 0.3, 0.1) * exp(-max(d, 0.0) / 18.0) * 0.18;
    }

    // Still points, and the ruler of equal parts on the left.
    if (n < 4.5) {
        float appear = smoothstep(0.0, 0.3, age + step(n, 1.5));
        for (int k = 0; k <= 4; k++) {
            if (float(k) > n + 0.5) break;
            float y = BOTTOM - (BOTTOM - TOP) * float(k) / n;
            if (k > 0 && float(k) < n - 0.5) {
                float d = length(p - vec2(MIDDLE, y));
                col = mix(col, vec3(1.0), (1.0 - smoothstep(12.0, 14.0, d)) * appear);
                col += tint * glowLine(d - 30.0 - 4.0 * sin(5.0 * t), 3.0) * 0.8 * appear;
            }
            vec2 tick = abs(p - vec2(122.0, y)) - vec2(22.0, 3.0);
            col += tint * (1.0 - smoothstep(-1.0, 1.0, max(tick.x, tick.y))) * 0.9 * appear;
        }
        float bar = max(abs(p.x - 108.0) - 2.5, max(TOP - p.y, p.y - BOTTOM));
        col += tint * (1.0 - smoothstep(-1.0, 1.0, bar)) * 0.6;
    }

    // The fingertip that shortens the loop, just before and after each new note.
    for (int k = 2; k <= 4; k++) {
        float m = float(k);
        float rel = t - onsetOf(m);
        float show = smoothstep(-0.9, -0.35, rel) * (1.0 - smoothstep(0.45, 0.9, rel));
        if (show <= 0.0) continue;
        float come = 1.0 - smoothstep(-0.9, -0.05, rel);
        // A finger reaching in from the left, its tip just short of the string.
        vec2 at = vec2(MIDDLE - 30.0 - 320.0 * come, BOTTOM - (BOTTOM - TOP) / m);
        vec2 q = p - at;
        vec2 arm = vec2(-430.0, 150.0);
        float h = clamp(dot(q, arm) / dot(arm, arm), 0.0, 1.0);
        float d = length(q - arm * h) - mix(27.0, 52.0, h);
        float skin = show * (1.0 - smoothstep(-1.5, 1.5, d));
        float shade = smoothstep(-34.0, 2.0, d);
        col = mix(col, mix(vec3(0.42, 0.19, 0.12), vec3(0.16, 0.05, 0.045), shade), skin);
        vec2 nail = mat2(0.944, 0.33, -0.33, 0.944) * (q - vec2(-20.0, -1.0));
        col = mix(col, vec3(0.66, 0.40, 0.33), skin * (1.0 - smoothstep(0.9, 1.05, length(nail / vec2(26.0, 14.0)))));
        col += noteColor(m) * glowLine(d, 7.0) * 0.45 * show;
    }

    // A spark where each pluck lands.
    float struck = n > 4.5 ? PLUCK_AT : 0.5 / n;
    vec2 q = p - vec2(stringX(struck, onsetOf(n) + 0.001), BOTTOM - (BOTTOM - TOP) * struck);
    float burst = exp(-age / 0.22) * step(0.0, age) * step(0.0, t);
    col += mix(tint, vec3(1.0), 0.6) * burst * (glowLine(length(q), 34.0) + 0.6 * glowLine(length(q) - 420.0 * age, 7.0));

    col = 1.0 - exp(-col * 1.35);
    fragColor = vec4(linearToSrgb(col) + ditherTPDF(fragCoord, 0) * 0.7, 1.0);
}
