// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V08, "How deep the ocean goes": a descent from the surface to the Challenger Deep, then a pull back
// that holds the whole column to scale and stands Mount Everest in it. Depths are true: the camera
// moves one pixel a meter while it descends. Animals and the wreck are drawn large, not to scale.
// Positions are pixels of the 1080x1920 frame, y down; `make.py` puts the words on top.

#include "table.glsl"

const float FLOOR = 10935.0;
const float EVEREST = 8849.0;
const float CHART_TOP = 420.0;
const float CHART_FLOOR = 1310.0;
const float PULL = 22.7;
const float NEAR = 2.0; // frame pixels a meter during the descent

float pscale;   // pixels of the frame per pixel of the shader's render
float zoomed;   // 0 while descending, 1 when the whole column is in view
float ppm;      // frame pixels a meter
float floorY;   // screen y of the deepest floor

float screenY(float meters) { return floorY + (meters - FLOOR) * ppm; }
float depthOf(float y) { return FLOOR + (y - floorY) / ppm; }

float sdCircle(vec2 p, float r) { return length(p) - r; }
float sdOval(vec2 p, vec2 r) {
    float k0 = length(p / r), k1 = length(p / (r * r));
    return k0 * (k0 - 1.0) / max(k1, 1e-4);
}
float sdStroke(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}
float blend(float a, float b, float k) {
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
}
float cover(float d, float soft) { return 1.0 - smoothstep(-soft, soft, d); }

float grain(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float rough(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { s += a * grain(p); p = p * 2.03 + 11.3; a *= 0.5; }
    return s;
}

// The water at a depth: sunlit teal, then blue, then nothing.
vec3 water(float m) {
    vec3 c = mix(vec3(0.10, 0.62, 0.72), vec3(0.015, 0.20, 0.42), smoothstep(0.0, 90.0, m));
    c = mix(c, vec3(0.009, 0.050, 0.130), smoothstep(60.0, 200.0, m));
    c = mix(c, vec3(0.008, 0.030, 0.085), smoothstep(900.0, 2200.0, m));
    return mix(c, vec3(0.004, 0.010, 0.030), smoothstep(3000.0, 8000.0, m));
}

// Marine snow in three layers, drawn out along the fall.
vec3 snow(vec2 p, float cam, float speed) {
    vec3 sum = vec3(0.0);
    for (int i = 0; i < 3; i++) {
        float fi = float(i), par = 0.45 + 0.4 * fi, cell = 90.0 + 55.0 * fi;
        vec2 q = vec2(p.x + 14.0 * sin(iTime * 0.5 + p.y * 0.004 + fi * 2.0), p.y + cam * par);
        float stretch = 1.0 + min(speed * par / 30.0 * 0.11, 9.0);
        vec2 g = vec2(q.x / cell, q.y / (cell * stretch));
        vec2 id = floor(g) + fi * 37.0;
        vec2 at = 0.2 + 0.6 * hash22(id);
        vec2 d = (fract(g) - at) * vec2(cell, cell * stretch);
        d.y /= stretch;
        float r = 1.1 + 2.6 * hash12(id + 3.1) * (0.5 + 0.3 * fi);
        sum += vec3(0.55, 0.75, 0.95) * cover(length(d) - r, 1.2 + fi) * (0.20 + 0.14 * fi) / sqrt(stretch) * (1.0 + min(speed / 1500.0, 1.8));
    }
    return sum;
}

// A glow fades to nothing before the box its drawing is skipped outside of.
float inBox(vec2 q, vec2 half_) { return 1.0 - smoothstep(0.55, 1.0, length(q / half_)); }

void paint(inout vec3 col, vec3 c, float a) { col = mix(col, c, clamp(a, 0.0, 1.0)); }

void jelly(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 420.0 || q.y < -330.0 || q.y > 620.0) return;
    float beat = sin(iTime * 2.6);
    vec2 r = vec2(230.0 - 18.0 * beat, 205.0 + 20.0 * beat);
    float skirt = 40.0 + 9.0 * sin(q.x * 0.075 + iTime * 2.0);
    float bell = max(sdOval(q, r), q.y - skirt);
    col += vec3(0.55, 0.20, 0.65) * 0.55 * exp(-max(bell, 0.0) / 75.0) * inBox(q, vec2(420.0, 320.0));
    for (int i = 0; i < 9; i++) {
        float fi = float(i), x0 = (fi - 4.0) * 44.0, len = 330.0 + 180.0 * hash12(vec2(fi, 7.0));
        float u = clamp((q.y - 30.0) / len, 0.0, 1.0);
        float x = x0 * (1.0 + 0.35 * u) + sin(u * 8.0 - iTime * 2.6 + fi * 1.7) * 30.0 * u;
        float d = abs(q.x - x) - mix(7.0, 1.0, u);
        float a = cover(d, soft + 1.0) * step(30.0, q.y) * (1.0 - smoothstep(0.7, 1.0, u)) * step(q.y, 30.0 + len);
        paint(col, vec3(1.0, 0.55, 0.85), a * 0.85);
    }
    float inside = clamp(-bell / 120.0, 0.0, 1.0);
    vec3 skin = mix(vec3(1.0, 0.80, 0.95), vec3(0.52, 0.18, 0.62), smoothstep(0.0, 0.55, inside));
    skin += vec3(0.35, 0.25, 0.3) * pow(abs(sin(atan(q.x, -q.y + 130.0) * 11.0)), 8.0) * inside;
    paint(col, skin, cover(bell, soft) * (0.92 - 0.3 * inside));
    float heart = sdOval(q - vec2(0.0, -65.0), vec2(82.0, 56.0) * (1.0 + 0.08 * beat));
    col += vec3(1.0, 0.45, 0.35) * 0.55 * cover(heart, 26.0);
}

void angler(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 560.0 || abs(q.y) > 480.0) return;
    q.y += 10.0 * sin(iTime * 1.6);
    vec2 bulb = vec2(285.0 + 16.0 * sin(iTime * 2.1), -205.0 + 12.0 * cos(iTime * 1.7));
    float flick = 0.9 + 0.1 * sin(iTime * 7.0);

    float body = sdOval(q - vec2(-20.0, 30.0), vec2(235.0, 195.0));
    float wag = 26.0 * sin(iTime * 3.2);
    float tail = blend(sdStroke(q, vec2(-200.0, 30.0), vec2(-320.0, 30.0 + wag * 0.5), 80.0, 36.0),
        max(sdOval(q - vec2(-355.0, 30.0 + wag), vec2(80.0, 118.0)), -sdCircle(q - vec2(-455.0, 30.0 + wag), 62.0)), 24.0);
    body = blend(body, tail, 30.0);
    body = blend(body, sdStroke(q, vec2(-60.0, -140.0), vec2(-175.0, -225.0), 34.0, 6.0), 22.0);
    // The mouth: a wedge cut out of the front, opening and closing a little.
    float gape = 0.40 + 0.04 * sin(iTime * 1.3);
    vec2 m = q - vec2(-10.0, 75.0);
    float ang = atan(m.y, max(m.x, 1e-3));
    float wedge = max((abs(ang - 0.02) - gape) * length(m), -m.x);
    float solid = max(body, -wedge);
    float near = 1.0 - smoothstep(40.0, 520.0, length(q - bulb));
    vec3 skin = vec3(0.045, 0.030, 0.050) + vec3(0.75, 0.55, 0.40) * pow(near, 2.0) * (0.45 + 0.75 * rough(q * 0.045)) * flick;
    skin += vec3(0.05, 0.22, 0.34) * smoothstep(-24.0, 0.0, solid);
    paint(col, vec3(0.07, 0.0, 0.01), cover(max(body, wedge), soft));
    paint(col, skin, cover(solid, soft));
    // Teeth along both jaws.
    for (int i = 0; i < 16; i++) {
        float side = i < 8 ? -1.0 : 1.0, k = float(i % 8);
        float a = 0.02 + side * gape, rad = 60.0 + k * 24.0 + (side > 0.0 ? 11.0 : 0.0);
        vec2 root = vec2(-10.0, 75.0) + rad * vec2(cos(a), sin(a));
        if (sdOval(root - vec2(-20.0, 30.0), vec2(235.0, 195.0)) > -6.0) continue;
        float len = 30.0 + 36.0 * hash12(vec2(float(i), 2.0));
        vec2 tip = root + len * vec2(sin(a) * side + 0.15, -cos(a) * side);
        paint(col, vec3(0.90, 0.92, 0.80), cover(sdStroke(q, root, tip, 7.5, 0.6), soft) * 0.95);
    }
    vec2 eye = q - vec2(50.0, -62.0);
    paint(col, vec3(0.65, 0.80, 0.70), cover(sdCircle(eye, 27.0), soft));
    paint(col, vec3(0.0), cover(sdCircle(eye - vec2(7.0, 0.0), 15.0), soft));
    paint(col, vec3(1.0), cover(sdCircle(eye - vec2(13.0, -8.0), 5.0), soft));
    // The stalk and its lamp.
    vec2 prev = vec2(30.0, -150.0);
    for (int i = 1; i <= 8; i++) {
        float u = float(i) / 8.0;
        vec2 next = mix(mix(vec2(30.0, -150.0), vec2(130.0, -390.0), u), mix(vec2(130.0, -390.0), bulb, u), u);
        paint(col, vec3(0.42, 0.34, 0.32), cover(sdStroke(q, prev, next, 6.0, 5.0), soft));
        prev = next;
    }
    float d = length(q - bulb);
    col += vec3(0.35, 0.95, 0.85) * flick * (0.85 * exp(-d / 55.0) + 0.20 * exp(-d / 190.0)) * inBox(q - bulb, vec2(270.0));
    paint(col, vec3(0.92, 1.0, 0.96), cover(d - 24.0, soft + 4.0));
}

void whale(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 560.0 || abs(q.y) > 330.0) return;
    q.y += 8.0 * sin(iTime * 1.2);
    float back = smoothstep(-60.0, 460.0, q.x);
    q.y -= back * back * 55.0 * sin(iTime * 2.4 - q.x * 0.006);
    // Head left: a square forehead over a thin low jaw.
    float head = sdStroke(q, vec2(-350.0, -20.0), vec2(-110.0, -5.0), 108.0, 140.0);
    float body = blend(head, sdStroke(q, vec2(-110.0, -5.0), vec2(150.0, 15.0), 140.0, 92.0), 40.0);
    body = blend(body, sdStroke(q, vec2(140.0, 15.0), vec2(385.0, 20.0), 92.0, 19.0), 40.0);
    float fluke = blend(sdStroke(q, vec2(378.0, 20.0), vec2(485.0, -80.0), 28.0, 4.0), sdStroke(q, vec2(378.0, 20.0), vec2(485.0, 110.0), 28.0, 4.0), 26.0);
    body = blend(body, fluke, 18.0);
    float jaw = sdStroke(q, vec2(-340.0, 110.0), vec2(-160.0, 128.0), 13.0, 25.0);
    float fin = sdStroke(q, vec2(-110.0, 105.0), vec2(-35.0, 210.0), 32.0, 9.0);
    float all = min(blend(body, fin, 14.0), jaw);
    col += vec3(0.02, 0.10, 0.18) * exp(-max(all, 0.0) / 50.0) * inBox(q, vec2(560.0, 320.0));
    float lit = smoothstep(150.0, -150.0, q.y);
    float wrinkle = rough(vec2(q.x * 0.014, q.y * 0.075));
    vec3 skin = mix(vec3(0.030, 0.055, 0.095), vec3(0.17, 0.27, 0.36), lit) * (0.80 + 0.45 * wrinkle);
    skin += vec3(0.30, 0.62, 0.78) * smoothstep(-22.0, -2.0, all) * (0.25 + 0.75 * step(q.y, 0.0));
    paint(col, skin, cover(all, soft));
    paint(col, vec3(0.01, 0.02, 0.04), cover(sdStroke(q, vec2(-372.0, 76.0), vec2(-175.0, 92.0), 4.0, 3.0), soft));
    vec2 eye = q - vec2(-148.0, 62.0);
    paint(col, vec3(0.5, 0.65, 0.75), cover(sdCircle(eye, 13.0), soft));
    paint(col, vec3(0.0), cover(sdCircle(eye, 7.0), soft));
}

// A dumbo octopus: a soft dome, two ear fins that row, and a webbed skirt of arms.
void dumbo(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 440.0 || abs(q.y) > 420.0) return;
    q.y += 16.0 * sin(iTime * 2.2);
    float flap = sin(iTime * 4.4), pulse = sin(iTime * 2.2);
    float ears = 1e4;
    for (int i = 0; i < 2; i++) {
        float side = i == 0 ? -1.0 : 1.0;
        vec2 root = vec2(side * 130.0, -120.0), tip = vec2(side * 290.0, -190.0 - 70.0 * flap);
        ears = min(ears, sdStroke(q, root, tip, 24.0, 58.0));
    }
    float head = sdOval(q - vec2(0.0, -80.0), vec2(180.0 - 8.0 * pulse, 170.0 + 8.0 * pulse));
    float u = clamp((q.y + 40.0) / 250.0, 0.0, 1.0);
    float wide = mix(165.0, 235.0 + 30.0 * pulse, u * u);
    float hem = 175.0 + 48.0 * abs(sin(q.x / max(wide, 1.0) * 9.4));
    float skirt = max(abs(q.x) - wide, max(-40.0 - q.y, q.y - hem));
    float all = blend(head, skirt, 40.0);
    col += vec3(0.45, 0.20, 0.10) * 0.5 * exp(-max(min(all, ears), 0.0) / 70.0) * inBox(q, vec2(440.0, 400.0));
    paint(col, vec3(0.90, 0.42, 0.26), cover(ears, soft) * 0.95);
    vec3 skin = mix(vec3(1.0, 0.62, 0.40), vec3(0.66, 0.22, 0.20), smoothstep(-200.0, 180.0, q.y));
    skin *= 0.85 + 0.3 * rough(q * 0.03);
    skin += vec3(0.30, 0.18, 0.10) * smoothstep(-20.0, -2.0, all);
    skin *= 1.0 - 0.22 * step(30.0, q.y) * pow(abs(cos(q.x / max(wide, 1.0) * 9.4)), 12.0);
    paint(col, skin, cover(all, soft));
    for (int i = 0; i < 2; i++) {
        vec2 eye = q - vec2(i == 0 ? -82.0 : 82.0, -55.0);
        paint(col, vec3(0.05, 0.02, 0.04), cover(sdCircle(eye, 34.0), soft));
        paint(col, vec3(1.0), cover(sdCircle(eye - vec2(9.0, -10.0), 10.0), soft));
    }
}

// The wreck's bow from the side, pointing left, sunk a little into its mud.
void wreck(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 620.0 || q.y < -520.0 || q.y > 340.0) return;
    // A searchlight from above.
    float beam = abs(q.x + 60.0 - (q.y + 520.0) * 0.10) - (50.0 + (q.y + 520.0) * 0.55);
    col += vec3(0.10, 0.22, 0.26) * cover(beam, 90.0) * smoothstep(-520.0, -200.0, q.y) * (1.0 - smoothstep(60.0, 240.0, q.y));
    float tilt = 0.055;
    vec2 p = vec2(q.x, q.y - q.x * tilt);
    float deck = -30.0 - 26.0 * smoothstep(-250.0, -430.0, p.x);
    float stem = -470.0 + (p.y + 60.0) * 0.22;
    float hull = max(max(deck - p.y, p.y - 190.0), max(stem - p.x, p.x - 440.0 + 45.0 * grain(vec2(p.y * 0.04, 3.0))));
    float upper = max(max(-135.0 + 30.0 * grain(vec2(p.x * 0.05, 1.0)) - p.y, p.y - deck), max(60.0 - p.x, p.x - 410.0));
    float mast = sdStroke(p, vec2(-170.0, -30.0), vec2(-20.0, -270.0), 9.0, 5.0);
    float all = min(min(hull, upper), mast);
    float rust = rough(vec2(p.x * 0.035, p.y * 0.012));
    float light = cover(beam, 160.0) * (1.0 - smoothstep(-60.0, 210.0, p.y));
    vec3 steel = mix(vec3(0.07, 0.045, 0.035), vec3(0.42, 0.19, 0.09), smoothstep(0.30, 0.68, rust)) * (0.55 + 0.9 * light);
    steel += vec3(0.20, 0.34, 0.36) * smoothstep(-9.0, -1.0, all) * step(p.y, deck + 12.0);
    steel = mix(steel, steel * 0.45, cover(abs(p.y - 62.0) - 5.0, 2.0));
    paint(col, steel, cover(all, soft));
    for (int row = 0; row < 3; row++) {
        float y = row == 0 ? 20.0 : row == 1 ? 100.0 : -88.0;
        float step_ = row == 2 ? 48.0 : 42.0;
        float x = (floor(p.x / step_) + 0.5) * step_;
        float in_ = row == 2 ? step(75.0, x) * step(x, 390.0) : step(-420.0 + 40.0 * float(row), x) * step(x, 390.0);
        paint(col, vec3(0.005, 0.01, 0.015), cover(length(p - vec2(x, y)) - 9.0, soft) * in_);
    }
    // The rail along the bow, its posts, and the rust that hangs from the hull.
    float rail = max(abs(p.y - (deck - 34.0)) - 3.0, max(-468.0 - p.x, p.x - 40.0));
    float post = max(abs(mod(p.x, 30.0) - 15.0) - 2.5, max(deck - 34.0 - p.y, p.y - deck));
    post = max(post, max(-468.0 - p.x, p.x - 40.0));
    paint(col, vec3(0.34, 0.30, 0.24) * (0.6 + 0.8 * light), cover(min(rail, post), soft));
    float hang = 14.0 + 40.0 * pow(grain(vec2(p.x * 0.09, 5.0)), 2.0);
    float drip = step(deck, p.y) * (1.0 - smoothstep(0.0, hang, p.y - deck)) * step(0.55, grain(vec2(p.x * 0.3, 9.0)));
    paint(col, vec3(0.55, 0.30, 0.12) * (0.4 + light), drip * cover(all, soft));
    float mud = 150.0 + 24.0 * rough(vec2(q.x * 0.012, 4.0)) + q.x * q.x * 0.00018 - q.y + q.x * 0.02;
    paint(col, vec3(0.10, 0.11, 0.12) * (0.45 + 0.8 * rough(q * 0.03)), cover(mud, soft) * (1.0 - smoothstep(150.0, 330.0, q.y)) * (1.0 - smoothstep(470.0, 610.0, abs(q.x))));
}

void snailfish(inout vec3 col, vec2 q, float soft) {
    if (abs(q.x) > 560.0 || abs(q.y) > 320.0) return;
    q.y += 14.0 * sin(iTime * 1.4);
    float back = smoothstep(-140.0, 420.0, q.x);
    q.y -= back * 52.0 * sin(q.x * 0.013 - iTime * 4.0);
    float head = sdOval(q - vec2(-200.0, 0.0), vec2(170.0, 128.0));
    float body = blend(head, sdStroke(q, vec2(-120.0, 10.0), vec2(420.0, 10.0), 100.0, 6.0), 70.0);
    float fin = blend(sdStroke(q, vec2(-90.0, 0.0), vec2(420.0, 10.0), 140.0, 8.0), body, 30.0);
    float pec = sdStroke(q, vec2(-120.0, 60.0), vec2(-10.0, 150.0 + 14.0 * sin(iTime * 3.0)), 20.0, 46.0);
    col += vec3(0.10, 0.14, 0.22) * exp(-max(body, 0.0) / 90.0) * inBox(q, vec2(560.0, 300.0));
    paint(col, vec3(0.62, 0.55, 0.68), cover(fin, soft + 2.0) * (0.28 + 0.14 * step(0.5, fract(q.x * 0.045))));
    float inside = clamp(-body / 90.0, 0.0, 1.0);
    vec3 skin = mix(vec3(1.0, 0.82, 0.82), vec3(0.72, 0.43, 0.50), inside) * (0.90 + 0.2 * rough(q * 0.03));
    paint(col, skin, cover(body, soft) * 0.93);
    paint(col, vec3(0.55, 0.22, 0.30), cover(sdOval(q - vec2(-140.0, 40.0), vec2(72.0, 46.0)), 30.0) * 0.6);
    paint(col, vec3(1.0, 0.85, 0.86), cover(pec, soft + 2.0) * 0.6);
    vec2 eye = q - vec2(-285.0, -38.0);
    paint(col, vec3(0.03, 0.02, 0.05), cover(sdCircle(eye, 20.0), soft));
    paint(col, vec3(1.0), cover(sdCircle(eye - vec2(-5.0, -6.0), 5.0), soft));
    paint(col, vec3(0.45, 0.16, 0.24), cover(sdStroke(q, vec2(-366.0, 34.0), vec2(-305.0, 50.0), 4.5, 3.0), soft));
}

// An amphipod, curled a little, rowing with its legs; it faces left.
void amphipod(inout vec3 col, vec2 q, float phase, float soft) {
    if (abs(q.x) > 150.0 || abs(q.y) > 120.0) return;
    float body = 1e4;
    for (int i = 0; i < 7; i++) {
        float u = float(i) / 6.0;
        vec2 c = vec2(-70.0 + 140.0 * u, -34.0 * sin(u * 2.7) + 14.0 * u * u);
        float r = 14.0 + 17.0 * sin(u * 2.6 + 0.35);
        body = min(body, sdOval(q - c, vec2(r * 0.80, r)));
        float kick = sin(iTime * 9.0 + phase - u * 4.0) * 13.0;
        float leg = sdStroke(q, c + vec2(0.0, r * 0.6), c + vec2(10.0 + kick, r + 30.0), 3.5, 1.5);
        paint(col, vec3(0.80, 0.62, 0.52), cover(leg, soft));
    }
    float feeler = min(sdStroke(q, vec2(-72.0, -8.0), vec2(-128.0, -40.0 + 8.0 * sin(iTime * 4.0 + phase)), 2.5, 1.2),
        sdStroke(q, vec2(-72.0, 2.0), vec2(-122.0, 12.0), 2.5, 1.2));
    paint(col, vec3(0.90, 0.72, 0.60), cover(feeler, soft));
    vec3 shell = vec3(0.96, 0.74, 0.60) * (0.75 + 0.5 * smoothstep(-20.0, -2.0, body));
    paint(col, shell, cover(body, soft) * 0.95);
    paint(col, vec3(0.45, 0.08, 0.06), cover(sdCircle(q - vec2(-70.0, -6.0), 6.0), soft));
}

// Everest from sea level to summit, standing on the floor; `grown` raises it out of the mud.
void mountain(inout vec3 col, vec2 p, float grown, float soft) {
    if (grown <= 0.0) return;
    float tall = EVEREST * ppm * grown, x = (p.x - 690.0) / 330.0, base = floorY;
    float ridge = (rough(vec2(p.x * 0.016, 2.0)) - 0.5) * 0.30 * smoothstep(0.0, 0.25, abs(x));
    float h = pow(max(1.0 - abs(x), 0.0), 1.15) * 0.78 + 0.22 * max(1.0 - abs(x) * 4.0, 0.0) + ridge * max(1.0 - abs(x), 0.0);
    float d = max(base - h * tall - p.y, p.y - base);
    if (abs(x) >= 1.0) return;
    float up = (base - p.y) / max(tall, 1.0);
    vec3 rock = mix(vec3(0.11, 0.13, 0.18), vec3(0.34, 0.37, 0.45), rough(vec2(p.x * 0.05 + p.y * 0.03, p.y * 0.012)));
    rock *= x < 0.0 ? 1.25 : 0.75;
    float cap = smoothstep(0.66, 0.74, up + 0.20 * (rough(vec2(p.x * 0.07, p.y * 0.01)) - 0.5));
    rock = mix(rock, x < 0.0 ? vec3(0.92, 0.95, 1.0) : vec3(0.55, 0.66, 0.85), cap);
    paint(col, rock, cover(d, soft));
}

float ramp(float a, float b, float x) { return smoothstep(a, b, x); }

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    pscale = 1080.0 / iResolution.x;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * pscale;
    float t = iTime, soft = 1.3 * pscale;
    float cam = depthAt(t);
    float speed = (depthAt(t + 0.02) - depthAt(t - 0.02)) / 0.04;
    zoomed = ramp(PULL, PULL + 2.4, t);
    float chart = (CHART_FLOOR - CHART_TOP) / FLOOR;
    ppm = exp(mix(log(NEAR), log(chart), zoomed));
    // The floor eases from where the descent left it to the foot of the chart.
    floorY = mix(880.0 + (FLOOR - cam) * NEAR, CHART_FLOOR, zoomed);

    float m = depthOf(p.y);
    vec3 col = water(max(m, 0.0));
    // Sunlight in shafts under the surface.
    float sx = (p.x - 700.0 + m * 0.32) * 0.011;
    float shafts = pow(grain(vec2(sx + t * 0.18, 1.0)) * grain(vec2(sx * 2.3 - t * 0.27, 7.0)), 1.6);
    col += vec3(0.45, 0.85, 0.80) * shafts * (1.0 - smoothstep(20.0, 195.0, m)) * smoothstep(0.0, 25.0, m) * 1.3 * (1.0 - zoomed);
    // In the chart the light fades over its true depth, so the sunlit part is a thin line.
    col = mix(col, mix(col, vec3(0.03, 0.16, 0.30), exp(-max(m, 0.0) / 2200.0)), zoomed);

    col += snow(p, cam * NEAR, speed * NEAR) * (1.0 - zoomed) * smoothstep(20.0, 80.0, m);

    // A ruler at the left edge: a mark every 100 m, a long one every 1000 m, smeared when they pass fast.
    float smear = clamp(speed * NEAR / 30.0 * 0.5, 1.5, 22.0);
    float near100 = abs(fract(m / 100.0 + 0.5) - 0.5) * 100.0 * ppm;
    float near1000 = abs(fract(m / 1000.0 + 0.5) - 0.5) * 1000.0 * ppm;
    float ruler = cover(near100 - smear, soft) * step(p.x, 48.0) * sqrt(1.5 / smear);
    ruler = max(ruler, cover(near1000 - smear - 1.0, soft) * step(p.x, 90.0) * sqrt(2.5 / (smear + 1.0)));
    col = mix(col, vec3(0.55, 0.80, 0.92), ruler * 0.6 * step(1.0, m) * (1.0 - ramp(0.0, 0.25, zoomed)));

    float wave = 9.0 * sin(p.x * 0.017 + t * 2.3) + 6.0 * sin(p.x * 0.041 - t * 3.1);
    float surf = screenY(0.0) + wave * (1.0 - 0.8 * zoomed);
    vec3 sky = mix(vec3(1.0, 0.80, 0.55), vec3(0.20, 0.36, 0.66), ramp(0.0, 620.0, surf - p.y));
    sky += vec3(1.0, 0.85, 0.6) * exp(-length(p - vec2(830.0, surf - 190.0)) / 60.0);
    // In the chart the sky darkens above a thin glow, so the words written on it can be read.
    sky = mix(sky, vec3(0.055, 0.115, 0.27), zoomed * ramp(6.0, 45.0, surf - p.y));
    paint(col, sky, cover(p.y - surf, soft));
    col += vec3(0.7, 0.95, 1.0) * exp(-abs(p.y - surf) / 6.0) * 0.8;

    // Each subject rides at its depth; in the chart it shrinks and steps aside for the mountain.
    float size = exp(log(0.23) * zoomed);
    float side = ramp(0.0, 1.0, zoomed);
    vec2 at;
    at = vec2(mix(540.0 + 25.0 * sin(t * 0.7), 185.0, side), screenY(300.0));
    vec3 clear = col;
    jelly(col, (p - at) / size, soft / size);
    col = mix(col, clear, ramp(0.0, 0.35, zoomed)); // the chart leaves the jellyfish out
    // The anglerfish and the whale end small and side by side enough not to touch.
    float small = exp(log(0.16) * zoomed);
    at = vec2(mix(520.0, 260.0, side), screenY(1000.0));
    angler(col, (p - at) / small, soft / small);
    at = vec2(mix(550.0 - 18.0 * (cam - 2000.0) / 10.0 * 0.35, 170.0, side), screenY(2000.0));
    whale(col, (p - at) / small, soft / small);
    at = vec2(mix(545.0, 230.0, side), screenY(3800.0));
    wreck(col, (p - at) / (size * 1.12), soft / (size * 1.12));
    at = vec2(mix(540.0 + 60.0 * sin(t * 0.9), 190.0, side), screenY(6000.0));
    dumbo(col, (p - at) / size, soft / size);
    at = vec2(mix(560.0, 210.0, side), screenY(8336.0));
    snailfish(col, (p - at) / size, soft / size);

    float mud = floorY + (rough(vec2(p.x * 0.010, 8.0)) - 0.5) * 60.0 * (1.0 - zoomed) - p.y;
    float lamp = exp(-length((p - vec2(540.0, floorY)) * vec2(1.0, 2.2)) / 420.0);
    vec3 bed = vec3(0.20, 0.17, 0.14) * (0.35 + 0.9 * rough(p * vec2(0.012, 0.04))) * (0.25 + 1.4 * lamp);
    paint(col, bed, cover(mud, soft));
    col += vec3(0.2, 0.4, 0.45) * exp(-abs(mud) / 3.0) * 0.5;

    // Amphipods over the deepest floor.
    for (int i = 0; i < 6; i++) {
        float fi = float(i), far = 0.75 + 0.7 * hash12(vec2(fi, 31.0));
        float x = 200.0 + 156.0 * fi + 130.0 * sin(t * 0.55 + fi * 2.4) - 18.0 * (t - 21.5);
        float high = 70.0 + 92.0 * mod(fi * 5.0, 6.0) + 26.0 * sin(t * 1.7 + fi * 2.0);
        float shrink = exp(log(0.16) * zoomed);
        vec2 where_ = vec2(x, floorY - high * shrink);
        amphipod(col, (p - where_) / (far * shrink), fi * 2.3, soft / (far * shrink));
    }

    mountain(col, p, ramp(23.8, 25.6, t), soft);
    paint(col, bed, cover(mud, soft));

    vec2 v = p / vec2(1080.0, 1920.0) - 0.5;
    col *= 1.0 - 0.28 * dot(v, v) * 2.0;
    col += (hash12(fragCoord + fract(t) * 17.0) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
