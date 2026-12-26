// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// One shot, a lighthouse waking a harbor, drawn three ways. LOOK picks: 0 paper cutout, 1 ink print,
// 2 neon night. AD_AT is the ad time of the clip's frame 0, so the sea keeps its phase across looks.
// The world is in units of the frame's width, y up, and the lower half is left for the chat.

float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}
float fb(vec2 p) { return 0.55 * vn(p) + 0.3 * vn(p * 2.1) + 0.15 * vn(p * 4.3); }
float box(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }
float tri(vec2 p, float w, float h) { return max(-p.y, (abs(p.x) * h + p.y * w - w * h) / length(vec2(h, w))); }

const float HORIZON = 0.96;
const vec2 SUN = vec2(0.24, 1.2);
const vec2 LAMP = vec2(0.69, 1.405);

// Signed distances of the scene's layers.
float headland(vec2 p) {
    float top = 0.99 + 0.12 * smoothstep(0.42, 0.7, p.x) + 0.035 * (fb(p * 9.0) - 0.5);
    return max(p.y - top, max(0.47 - p.x + 0.55 * (1.07 - p.y) * 0.5, 0.86 - p.y));
}
float tower(vec2 p) {
    vec2 q = p - vec2(LAMP.x, 1.09);
    float w = mix(0.058, 0.035, clamp(q.y / 0.28, 0.0, 1.0));
    return max(abs(q.x) - w, abs(q.y - 0.14) - 0.14);
}
float lantern(vec2 p) { return box(p - LAMP, vec2(0.027, 0.028)); }
float roof(vec2 p) { return min(tri(p - LAMP - vec2(0, 0.028), 0.052, 0.045), box(p - LAMP + vec2(0, 0.032), vec2(0.048, 0.006))); }
float hills(vec2 p) { return p.y - (HORIZON + 0.015 + 0.09 * fb(vec2(p.x * 4.0, 3.0)) * smoothstep(0.75, 0.1, p.x)); }
float wave(vec2 p, float k, float t) {
    float y = HORIZON - 0.05 - 0.14 * k - 0.04 * k * k;
    return p.y - (y + (0.008 + 0.004 * k) * sin(p.x * (17.0 - k * 2.2) + t * (0.9 + 0.3 * k) + k * 2.0) + 0.006 * sin(p.x * 31.0 - t * 1.3 + k));
}
vec2 boatAt(float t) { return vec2(0.16 + 0.022 * t, HORIZON - 0.085 + 0.006 * sin(t * 2.1)); }
float hull(vec2 p) { return max(box(p, vec2(0.075, 0.018)), -(p.y + 0.02 - abs(p.x) * 0.0) ) + max(abs(p.x) - 0.075 - p.y * 1.4, 0.0); }
float sails(vec2 p) {
    float a = tri((p - vec2(0.006, 0.024)) * vec2(1, 1), 0.042, 0.135);
    return min(a, box(p - vec2(0.006, 0.09), vec2(0.0025, 0.075)));
}

float beamAt(vec2 p, float t) {
    vec2 d = p - LAMP;
    float a = atan(d.y, d.x);
    float sweep = 3.14159 + 0.28 * sin(t * 1.25);
    float da = abs(atan(sin(a - sweep), cos(a - sweep)));
    return smoothstep(0.13, 0.07, da) * smoothstep(0.95, 0.1, length(d));
}

// Coverage of a distance, anti-aliased over one pixel.
float cov(float d) { return clamp(0.5 - d * iResolution.x, 0.0, 1.0); }

// ---- 0: paper cutout: flat sheets, each casting a soft shadow on the ones behind.
void sheet(inout vec3 col, float d, float dShadow, vec3 ink) {
    col *= 1.0 - 0.35 * smoothstep(0.035, -0.01, dShadow);
    col = mix(col, ink, cov(d));
}
// Once the chat has left (the chosen clip alone sets PUSH_FROM early enough), the harbor wakes: the
// sun climbs, the sky turns to day, and gulls cross.
float gull(vec2 p, float flap) {
    p.x = abs(p.x);
    return abs(p.y - 0.022 * flap * sin(p.x * 60.0) - 0.006) - 0.0045 + max(p.x - 0.045, 0.0);
}
vec3 paper(vec2 p, float t) {
    float wake = smoothstep(PUSH_FROM, PUSH_FROM + 3.2, t);
    vec2 sunAt = SUN + vec2(0.0, 0.17 * wake);
    vec3 col = mix(mix(vec3(0.99, 0.72, 0.52), vec3(1.0, 0.86, 0.62), wake), mix(vec3(0.20, 0.24, 0.45), vec3(0.36, 0.66, 0.84), wake), smoothstep(HORIZON, 1.75, p.y));
    for (int i = 3; i > 0; i--) {
        float r = 0.075 + 0.055 * float(i) + 0.004 * sin(t * 1.7 + float(i));
        sheet(col, length(p - sunAt) - r, length(p - sunAt - vec2(-0.012, 0.012)) - r, mix(vec3(1.0, 0.83, 0.55), col, 0.28 * float(i)));
    }
    sheet(col, length(p - sunAt) - 0.075, length(p - sunAt - vec2(-0.012, 0.012)) - 0.075, vec3(1.0, 0.92, 0.72));
    for (int i = 0; i < 3; i++) {
        float fi = float(i);
        vec2 c = vec2(mod(0.15 + 0.43 * fi + t * (0.012 + 0.006 * fi), 1.4) - 0.2, 1.47 + 0.11 * h1(fi + 4.0));
        vec2 q = p - c;
        float d = min(min(length(q) - 0.05, length(q - vec2(0.065, -0.012)) - 0.037), min(length(q + vec2(0.062, 0.014)) - 0.035, box(q + vec2(0, 0.03), vec2(0.09, 0.018))));
        sheet(col, d, d - 0.016, vec3(0.98, 0.9, 0.84));
    }
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        float x = -0.25 - 0.13 * fi + 0.3 * max(t - PUSH_FROM, 0.0);
        vec2 q = p - vec2(x, 1.36 + 0.07 * h1(fi + 9.0) + 0.02 * sin(t * 2.0 + fi));
        float g = gull(q, 0.72 + 0.28 * sin(t * 9.0 + fi * 2.0));
        sheet(col, g, gull(q + vec2(0.01, -0.01), 0.72 + 0.28 * sin(t * 9.0 + fi * 2.0)), vec3(0.99, 0.96, 0.9));
    }
    sheet(col, hills(p), hills(p + vec2(0.012, -0.012)), vec3(0.42, 0.33, 0.52));
    col = mix(col, vec3(1.0, 0.9, 0.6), 0.45 * beamAt(p, t));
    if (p.y < HORIZON) col = vec3(0.24, 0.55, 0.62);
    sheet(col, headland(p), headland(p + vec2(0.016, -0.014)), vec3(0.17, 0.3, 0.33));
    sheet(col, tower(p), tower(p + vec2(0.016, -0.012)), vec3(0.97, 0.93, 0.85));
    col = mix(col, vec3(0.86, 0.26, 0.22), cov(tower(p)) * step(0.5, fract((p.y - 1.09) / 0.09)));
    sheet(col, lantern(p), lantern(p + vec2(0.012, -0.01)), vec3(1.0, 0.86, 0.4));
    sheet(col, roof(p), roof(p + vec2(0.012, -0.01)), vec3(0.6, 0.17, 0.18));
    vec3 seas[5] = vec3[5](vec3(0.2, 0.5, 0.6), vec3(0.14, 0.42, 0.55), vec3(0.1, 0.33, 0.49), vec3(0.08, 0.25, 0.42), vec3(0.06, 0.18, 0.34));
    for (int i = 0; i < 5; i++) {
        float k = float(i);
        if (i == 1) {
            vec2 q = p - boatAt(t);
            sheet(col, sails(q), sails(q + vec2(0.012, -0.01)), vec3(0.99, 0.95, 0.88));
            sheet(col, hull(q), hull(q + vec2(0.012, -0.01)), vec3(0.83, 0.3, 0.24));
        }
        sheet(col, wave(p, k, t), wave(p + vec2(0.0, -0.016), k, t), seas[i]);
        col = mix(col, vec3(0.93, 0.95, 0.9), 0.8 * cov(abs(wave(p, k, t) + 0.004) - 0.0022));
    }
    return col * (0.94 + 0.1 * vn(p * 420.0));
}

// ---- 1: ink print: two inks on cream, tone carried by the width of engraved lines.
vec3 inkPrint(vec2 p, float t) {
    vec3 cream = vec3(0.93, 0.88, 0.76), black = vec3(0.09, 0.08, 0.09), red = vec3(0.75, 0.18, 0.12);
    float wob = 0.012 * fb(p * 14.0);
    float tone = smoothstep(1.0, 1.8, p.y) * 0.85;
    float lines = (p.y + wob) * 88.0;
    vec2 s = p - SUN;
    float rays = atan(s.y, s.x) / 6.28318 * 46.0;
    tone = max(tone, 0.45 * step(0.5, fract(rays)) * smoothstep(0.5, 0.15, length(s)));
    tone *= 1.0 - beamAt(p, t);
    float kind = 0.0;
    if (hills(p) < 0.0) { tone = 0.7; lines = (p.x + p.y * 1.6 + wob) * 95.0; }
    if (p.y < HORIZON) { tone = 0.3; lines = (p.y + wob) * 100.0; }
    if (headland(p) < 0.0) { tone = 0.72; lines = (p.x - p.y * 1.3 + 2.0 * wob) * 75.0; }
    for (int i = 0; i < 5; i++) {
        float k = float(i), w = wave(p, k, t);
        if (w < 0.0) { tone = 0.34 + 0.11 * k + 0.25 * smoothstep(-0.07, 0.0, -0.07 - w); lines = (-w + 1.5 * wob) * (88.0 - 8.0 * k); }
        if (abs(w) < 0.004) { tone = 1.0; }
    }
    float d = abs(fract(lines) - 0.5) * 2.0;
    vec3 col = mix(cream, black, clamp((tone - d) * 5.0 + 0.5, 0.0, 1.0));
    col = mix(col, red, cov(length(s) - 0.085));
    vec2 b = p - boatAt(t);
    col = mix(col, black, cov(min(sails(b), hull(b)) - 0.008));
    col = mix(col, cream, cov(sails(b)));
    col = mix(col, red, cov(hull(b)));
    float all = min(min(tower(p), lantern(p)), roof(p));
    col = mix(col, black, cov(all - 0.008));
    col = mix(col, cream, cov(tower(p)));
    col = mix(col, black, cov(tower(p)) * step(0.8, fract((p.x - LAMP.x) * 60.0)) * step(LAMP.x, p.x));
    col = mix(col, red, cov(tower(p)) * step(0.5, fract((p.y - 1.09) / 0.09)));
    col = mix(col, cream, cov(lantern(p)));
    col = mix(col, red, cov(roof(p)));
    return col * (0.9 + 0.16 * vn(p * 300.0));
}

// ---- 2: neon night: dark fills, every edge a glowing tube.
vec3 tube(float d, vec3 c) { float a = abs(d); return c * (smoothstep(0.0045, 0.0015, a) * 1.2 + 0.0022 / (a + 0.008)); }
vec3 neon(vec2 p, float t) {
    vec3 col = mix(vec3(0.17, 0.02, 0.24), vec3(0.01, 0.01, 0.06), smoothstep(HORIZON, 1.55, p.y));
    col += step(0.9965, h2(floor(p * 190.0))) * step(HORIZON, p.y) * (0.5 + 0.5 * sin(t * 4.0 + p.x * 90.0));
    float sun = length(p - SUN) - 0.15;
    float slit = step(0.25, fract((p.y - t * 0.02) * 34.0)) + step(SUN.y, p.y);
    col = mix(col, mix(vec3(1.0, 0.1, 0.55), vec3(1.0, 0.8, 0.2), smoothstep(1.06, 1.34, p.y)), cov(sun) * min(slit, 1.0));
    col += vec3(1.0, 0.2, 0.5) * 0.004 / (max(sun, 0.0) + 0.02);
    col += vec3(0.3, 0.9, 1.0) * beamAt(p, t) * 0.4;
    if (hills(p) < 0.0) col = vec3(0.05, 0.01, 0.12);
    col += tube(hills(p), vec3(0.6, 0.15, 1.0)) * step(HORIZON - 0.01, p.y);
    if (p.y < HORIZON) col = vec3(0.02, 0.015, 0.09);
    if (headland(p) < 0.0) col = vec3(0.01, 0.01, 0.05);
    col += tube(headland(p), vec3(0.1, 0.9, 0.75)) * 0.8;
    if (min(tower(p), roof(p)) < 0.0) col = vec3(0.04, 0.02, 0.1);
    col += tube(tower(p), vec3(0.95, 0.95, 1.0)) + tube(roof(p), vec3(1.0, 0.15, 0.45));
    col += tube(tower(p), vec3(1.0, 0.15, 0.45)) * 0.0;
    col += vec3(1.0, 0.15, 0.45) * cov(tower(p)) * step(0.88, fract((p.y - 1.09) / 0.09));
    col = mix(col, vec3(1.0, 0.95, 0.6), cov(lantern(p)));
    col += vec3(1.0, 0.85, 0.4) * 0.006 / (length(p - LAMP) + 0.02);
    for (int i = 0; i < 5; i++) {
        float k = float(i);
        if (i == 1) {
            vec2 q = p - boatAt(t);
            if (min(sails(q), hull(q)) < 0.0) col = vec3(0.03, 0.02, 0.08);
            col += tube(sails(q), vec3(1.0, 0.8, 0.25)) + tube(hull(q), vec3(1.0, 0.25, 0.3));
        }
        float w = wave(p, k, t);
        if (w < 0.0) col = mix(vec3(0.02, 0.03, 0.14), vec3(0.01, 0.01, 0.05), k / 4.0);
        col += tube(w, mix(vec3(0.1, 0.85, 1.0), vec3(0.8, 0.2, 1.0), k / 4.0)) * 0.8;
    }
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime + AD_AT;
    vec2 p = fragCoord / iResolution.x + vec2(0.0, 0.05);
    // The picture creeps in on the tower.
    vec2 c = vec2(0.56, 1.2);
    p = c + (p - c) * (1.0 - 0.2 * smoothstep(PUSH_FROM, PUSH_FROM + 5.0, t));
    vec3 col = LOOK == 0 ? paper(p, t) : LOOK == 1 ? inkPrint(p, t) : neon(p, t);
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
