// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V96: a lighthouse keeper counts from flash to thunder, and the view flies out to the strike to follow the
// sound home. The ring covers 3000 m in the 9 s between the two, so the count and the distance prove each
// other. Positions are pixels of the 1080x1920 frame with y down; in the sea view x comes from meters.

#define F1 0.15
#define T1 9.15
#define F2 19.1
#define T2 22.1
#define OUT_AT 1.45
#define BACK_AT 8.55
#define PPM 0.9

float T;

float n1(float x, float seed) {
    float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(hash12(vec2(i, seed)), hash12(vec2(i + 1.0, seed)), f) - 0.5;
}
float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { return 0.55 * n2(p) + 0.3 * n2(p * 2.1 + 7.0) + 0.15 * n2(p * 4.3 + 3.0); }
vec3 col(int hex) { return srgbToLinear(vec3(float((hex >> 16) & 255), float((hex >> 8) & 255), float(hex & 255)) / 255.0); }
float cover(float d) { return 1.0 - smoothstep(-1.2, 1.2, d); }
void paint(inout vec3 c, vec3 k, float d) { c = mix(c, k, cover(d)); }
float disc(vec2 p, vec2 c, float r) { return length(p - c) - r; }
float box(vec2 p, vec2 c, vec2 h, float r) { vec2 q = abs(p - c) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float oval(vec2 p, vec2 c, vec2 r) { vec2 q = (p - c) / r; return (length(q) - 1.0) * min(r.x, r.y); }
float cap(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
vec2 turn(vec2 p, vec2 c, float a) { return c + mat2(cos(a), -sin(a), sin(a), cos(a)) * (p - c); }
// A damped shake that starts at `at`.
float jolt(float at, float rate, float damp) { float r = T - at; return r < 0.0 ? 0.0 : exp(-damp * r) * sin(rate * r); }
float flash(float at) { float r = T - at; return r < 0.0 ? 0.0 : exp(-5.0 * r) * (0.75 + 0.25 * cos(38.0 * r)); }

// A bolt from `a` down to `b`: a jagged main channel and two branches.
float bolt(vec2 p, vec2 a, vec2 b, float seed) {
    float h = clamp((p.y - a.y) / (b.y - a.y), 0.0, 1.0);
    float x = mix(a.x, b.x, h) + (n1(h * 7.0, seed) * 90.0 + n1(h * 23.0, seed + 1.0) * 34.0) * sin(3.14159 * min(h * 0.92 + 0.04, 1.0));
    float d = max(abs(p.x - x) - mix(4.5, 1.8, h), max(a.y - p.y, p.y - b.y));
    for (int i = 0; i < 2; i++) {
        float h0 = i == 0 ? 0.3 : 0.55, side = i == 0 ? -1.0 : 1.0;
        float x0 = mix(a.x, b.x, h0) + (n1(h0 * 7.0, seed) * 90.0 + n1(h0 * 23.0, seed + 1.0) * 34.0) * sin(3.14159 * (h0 * 0.92 + 0.04));
        float u = clamp((h - h0) / 0.22, 0.0, 1.0);
        float bx = x0 + side * u * 150.0 + n1(h * 31.0, seed + 5.0 + float(i)) * 40.0 * u;
        float e = max(abs(p.x - bx) - 2.2 * (1.0 - u), max(a.y + h0 * (b.y - a.y) - p.y, p.y - a.y - (h0 + 0.22) * (b.y - a.y)));
        d = min(d, e);
    }
    return d;
}

vec3 stormSky(vec2 p, float horizon, float drift, float lit, vec2 at) {
    float h = clamp(p.y / horizon, 0.0, 1.0);
    vec3 c = mix(col(0x0a1026), col(0x24466a), h * h);
    float cl = fbm(vec2((p.x + drift) * 0.0042, p.y * 0.0085 - T * 0.05));
    float body = smoothstep(0.34, 0.72, cl + 0.25 * (1.0 - h) - 0.1);
    c = mix(c, mix(col(0x171436), col(0x3d3566), cl), body);
    float near = exp(-length((p - at) * vec2(1.0, 1.7)) / 330.0);
    c += col(0xa9c4ff) * lit * (0.12 + 0.95 * near + 0.9 * near * body * smoothstep(0.45, 0.8, cl));
    return c;
}

// Water below `horizon`: swell bands that grow toward the eye, with the bolt's column mirrored in them.
vec3 water(vec2 p, float horizon, float drift, float lit, float shine) {
    float d = p.y - horizon;
    float k = 90.0 / (d + 45.0);
    float w = fbm(vec2((p.x + drift) * 0.012 * (0.35 + k), log(d + 20.0) * 9.0 - T * 1.1));
    vec3 c = mix(col(0x1d4560), col(0x061420), smoothstep(0.0, 560.0, d));
    c = mix(c, col(0x3a6c86), smoothstep(0.58, 0.82, w) * 0.75);
    c = mix(c, col(0x040c16), smoothstep(0.46, 0.22, w) * 0.6);
    float glit = exp(-abs(p.x - shine + (w - 0.5) * 240.0) / 45.0) * smoothstep(0.45, 0.8, w);
    c += col(0xbcd4ff) * lit * (glit * 1.4 + 0.08);
    return c;
}

vec3 rain(vec2 p, float strength) {
    vec3 c = vec3(0);
    for (int i = 0; i < 2; i++) {
        float s = i == 0 ? 1.0 : 1.7;
        vec2 q = vec2(p.x + p.y * 0.22, p.y - T * 1500.0 * s) / s;
        vec2 cell = floor(q / vec2(34.0, 190.0));
        vec2 f = fract(q / vec2(34.0, 190.0));
        float r = hash12(cell + float(i) * 17.0);
        float line = exp(-abs(f.x - 0.15 - 0.7 * r) * 34.0 / 1.3) * smoothstep(0.0, 0.3, f.y) * smoothstep(0.62, 0.35, f.y);
        c += col(0x7f9ec4) * line * step(0.45, hash12(cell + 3.0)) * strength * (0.5 + 0.3 * float(i));
    }
    return c;
}

// The front of the sound: a bright edge with two fainter ones behind it.
float ringGlow(float d, float lead) {
    float back = d * lead;
    return exp(-d * d / 60.0) + 0.45 * exp(-(back + 34.0) * (back + 34.0) / 40.0) + 0.22 * exp(-(back + 66.0) * (back + 66.0) / 36.0) + 0.16 * exp(-abs(d) / 36.0);
}

// ---- the sea view -----------------------------------------------------------

float soundAt() { return 3000.0 * (1.0 - clamp((T - F1) / (T1 - F1), 0.0, 1.0)); }
float camAt() { return mix(2760.0, soundAt(), smoothstep(1.9, 3.1, T)); }
float screenX(float meters) { return 540.0 + (meters - camAt()) * PPM; }

void buoy(inout vec3 c, vec2 p, float x) {
    float hit = F1 + 3.0;
    float a = 0.09 * sin(T * 1.9) + 0.42 * jolt(hit, 14.0, 1.6);
    vec2 foot = vec2(x, 1190.0 + 10.0 * sin(T * 2.3));
    vec2 q = turn(p, foot, -a) - foot;
    paint(c, col(0x8c1f2c), box(q, vec2(0, -30), vec2(78, 40), 26.0));
    float lattice = min(cap(q, vec2(-52, -66), vec2(-20, -250), 9.0, 7.0), cap(q, vec2(52, -66), vec2(20, -250), 9.0, 7.0));
    lattice = min(lattice, min(cap(q, vec2(-42, -120), vec2(30, -200), 6.0, 6.0), cap(q, vec2(-36, -160), vec2(36, -160), 6.0, 6.0)));
    paint(c, col(0xc7303c), lattice);
    vec2 bell = vec2(0, -148) + vec2(26.0 * jolt(hit, 26.0, 1.4), 0.0);
    paint(c, col(0xc9a24e), smin(disc(q, bell, 24.0), box(q, bell + vec2(0, 20), vec2(34, 9), 6.0), 10.0));
    paint(c, col(0xc7303c), box(q, vec2(0, -262), vec2(30, 14), 6.0));
    c += col(0xffd27a) * (cover(disc(q, vec2(0, -292), 15.0)) + 0.35 * exp(-length(q - vec2(0, -292)) / 45.0)) * (0.65 + 0.35 * step(0.0, sin(T * 3.0)));
    float wl = p.y - 1190.0 - 12.0 * sin(p.x * 0.03 + T * 3.0);
    c = mix(c, col(0x0b2334), cover(-wl) * cover(abs(p.x - x) - 110.0) * 0.92);
    c += col(0x8fb6c8) * 0.35 * exp(-abs(wl) / 3.0) * cover(abs(p.x - x) - 105.0);
}

void boat(inout vec3 c, vec2 p, float x) {
    float hit = F1 + 6.0;
    float a = 0.05 * sin(T * 1.6 + 1.0) + 0.17 * jolt(hit, 9.0, 1.4);
    vec2 foot = vec2(x, 1185.0 + 12.0 * sin(T * 2.0));
    vec2 q = turn(p, foot, -a) - foot;
    paint(c, col(0x2b1c2c), cap(q, vec2(70, -130), vec2(70, -420), 8.0, 5.0));
    paint(c, col(0xd9d2c4), box(q, vec2(-40, -122), vec2(86, 68), 14.0));
    paint(c, col(0x7a2630), box(q, vec2(-40, -196), vec2(100, 16), 8.0));
    float pane = box(q, vec2(-42, -126), vec2(46, 34), 9.0);
    paint(c, col(0xffbe63), pane);
    // the fisher at the pane looks up as the sound passes
    float up = smoothstep(hit, hit + 0.25, T) * 9.0;
    float head = min(disc(q, vec2(-44, -122.0 - up), 21.0), oval(q, vec2(-44, -84.0 - up), vec2(36, 24)));
    paint(c, col(0x3a2030), max(head, pane));
    paint(c, col(0x3a2030), max(box(q, vec2(-42, -126), vec2(3, 36), 1.0), pane));
    float hull = max(max(-q.y - 62.0, q.y - 52.0), abs(q.x) - 200.0 + max(q.y, 0.0) * 1.1);
    paint(c, col(0x23485e), hull);
    paint(c, col(0xe6dcc6), max(hull, q.y + 44.0));
    vec2 lampAt = vec2(70, -250) + 60.0 * vec2(sin(0.5 * sin(T * 2.2) + 1.1 * jolt(hit, 8.0, 1.0)), cos(0.5 * sin(T * 2.2)) - 1.0) + vec2(34, 0);
    paint(c, col(0x2b1c2c), cap(q, vec2(70, -296), lampAt - vec2(0, 14), 3.0, 3.0));
    c += col(0xffc86a) * (cover(disc(q, lampAt, 16.0)) + 0.4 * exp(-length(q - lampAt) / 55.0));
    float wl = p.y - 1215.0 - 10.0 * sin(p.x * 0.028 + T * 3.0);
    c = mix(c, col(0x0b2334), cover(-wl) * cover(abs(p.x - x) - 230.0) * 0.9);
    c += col(0x8fb6c8) * 0.35 * exp(-abs(wl) / 3.0) * cover(abs(p.x - x) - 215.0);
}

// The gull, about its middle: `wake` 0 has the head tucked and the eye shut, 1 has the head up and the wings out.
void bird(inout vec3 c, vec2 q, float wake, float flap) {
    float leg = min(cap(q, vec2(-18, 30), vec2(-20, 66), 5.0, 4.0), cap(q, vec2(24, 30), vec2(22, 66), 5.0, 4.0));
    paint(c, col(0xe08a3c), leg);
    vec2 wingTip = mix(vec2(70, -4), vec2(96, -130.0 - 90.0 * flap), wake);
    paint(c, col(0x8d99b0), cap(q, vec2(-4, -20), mix(vec2(-60, 0), vec2(-112, -118.0 - 80.0 * flap), wake), 24.0, 4.0));
    float body = smin(oval(q, vec2(0, 0), vec2(70, 46)), cap(q, vec2(30, 4), vec2(112, 20), 24.0, 5.0), 18.0);
    paint(c, col(0xe8e6ee), body);
    vec2 head = mix(vec2(-14, -36), vec2(-58, -86), wake);
    paint(c, col(0xf3f1f6), smin(disc(q, head, 33.0), cap(q, vec2(-36, -10), head, 26.0, 24.0), 14.0));
    paint(c, col(0x8d99b0), cap(q, vec2(-4, -6), wingTip, 27.0, 4.0));
    paint(c, col(0x23232f), disc(q, wingTip, 6.0));
    vec2 beak = head + mix(vec2(16, 16), vec2(-30, 4), wake);
    paint(c, col(0xf0b13c), cap(q, head + mix(vec2(10, 6), vec2(-26, 0), wake), beak + mix(vec2(16, 8), vec2(-30, 6), wake), 9.0, 2.5));
    vec2 eye = head + mix(vec2(4, -4), vec2(-10, -7), wake);
    if (wake < 0.5) paint(c, col(0x22202c), max(abs(disc(q, eye - vec2(0, 5), 9.0)) - 2.2, eye.y - q.y));
    else {
        paint(c, col(0x15131c), disc(q, eye, 9.0));
        paint(c, vec3(1), disc(q, eye + vec2(-3, -3), 3.0));
    }
}

// A gull asleep on a rock: the head is tucked until the sound reaches it, then up, wings out, and a hop.
void gull(inout vec3 c, vec2 p, float x) {
    float hit = F1 + 9.0 * (1.0 - 330.0 / 3000.0);
    float r = max(T - hit, 0.0);
    float wake = smoothstep(0.0, 0.1, r);
    float hop = 150.0 * max(sin(min(r * 4.2, 3.14159)), 0.0);
    float rock = smin(oval(p, vec2(x, 1230), vec2(190, 105)), oval(p, vec2(x - 90.0, 1250), vec2(130, 90)), 40.0) + 16.0 * n2(p * 0.03);
    paint(c, mix(col(0x2a2740), col(0x14131f), smoothstep(1150.0, 1300.0, p.y)), rock);
    float flap = sin(r * 24.0) * 0.5 * wake * exp(-r);
    bird(c, p - vec2(x, 1068.0 - hop), wake, flap);
}

void lighthouse(inout vec3 c, vec2 p, float x) {
    float rock = smin(oval(p, vec2(x - 120.0, 1300), vec2(330, 210)), oval(p, vec2(x + 90.0, 1330), vec2(170, 120)), 60.0) + 24.0 * n2(p * 0.024);
    paint(c, mix(col(0x2c2842), col(0x100f1a), smoothstep(1120.0, 1400.0, p.y)), rock);
    float h = clamp((1110.0 - p.y) / 520.0, 0.0, 1.0);
    float tower = max(abs(p.x - x + 60.0) - mix(108.0, 70.0, h), max(p.y - 1130.0, 590.0 - p.y));
    float side = clamp((p.x - x + 60.0) / 100.0, -1.0, 1.0);
    vec3 wall = mix(col(0xd9d3c6), col(0x8c2a36), step(0.5, fract((p.y - 590.0) / 190.0 + 0.1 * (side * side))));
    paint(c, wall * (0.45 + 0.5 * smoothstep(-1.0, 1.0, side)), tower);
    paint(c, col(0x1a1826), box(p, vec2(x - 60.0, 585), vec2(96, 12), 5.0));
    float pane = box(p, vec2(x - 60.0, 522), vec2(62, 52), 8.0);
    float shake = 6.0 * jolt(T1, 60.0, 3.0);
    paint(c, col(0xffc46a), pane);
    paint(c, col(0x3a2030), max(min(disc(p, vec2(x - 66.0 + shake, 540), 20.0), oval(p, vec2(x - 66.0 + shake, 574), vec2(34, 24))), pane));
    paint(c, col(0x8c2a36), max(disc(p, vec2(x - 60.0, 470), 74.0), p.y - 470.0));
    paint(c, col(0x1a1826), cap(p, vec2(x - 60.0, 400), vec2(x - 60.0, 360), 5.0, 2.0));
    c += col(0xffc46a) * 0.3 * exp(-length(p - vec2(x - 60.0, 522)) / 110.0);
}

vec3 seaView(vec2 screen) {
    vec2 p = (screen - vec2(540.0, 1190.0)) / 1.32 + vec2(540.0, 1100.0);
    float horizon = 1000.0;
    float cam = camAt();
    float sx = screenX(3000.0);
    float lit = flash(F1) * 0.8 + 0.22 * exp(-max(T - F1, 0.0) * 0.5);
    vec3 c = p.y < horizon ? stormSky(p, horizon, cam * 0.25, lit, vec2(sx, 640)) : water(p, horizon, cam * PPM, lit, sx);
    if (p.y < horizon + 4.0) {
        // far headland, slow behind everything
        float hill = horizon - 26.0 - 46.0 * fbm(vec2((p.x + cam * 0.3) * 0.006, 3.0));
        c = mix(c, col(0x10182e), cover(hill - p.y) * cover(p.y - horizon));
    }
    float glow = max(flash(F1) * 1.6, 0.32 * (0.8 + 0.2 * n1(T * 20.0, 2.0)));
    float d = bolt(p, vec2(sx + 40.0, 250), vec2(sx, 1085), 4.0);
    c += col(0xdce8ff) * (cover(d) + 0.5 * exp(-max(d, 0.0) / 16.0)) * glow;
    c += col(0xbcd4ff) * exp(-length((p - vec2(sx, 1085)) * vec2(1.0, 3.5)) / 70.0) * (0.35 + glow);
    float R = (3000.0 - soundAt()) * PPM;
    vec2 q = p - vec2(sx, 1085);
    float arc = p.y < 1085.0 ? length(q) - R : length(q * vec2(1.0, 3.2)) - R;
    float show = smoothstep(2.1, 2.5, T) * (p.y < 1085.0 ? 1.0 : 0.6) * smoothstep(380.0, 560.0, p.y);
    c += col(0x9fe8ff) * ringGlow(arc, -1.0) * show;
    // behind the front the air is stirred
    c += col(0x3f7f9f) * 0.12 * cover(arc) * smoothstep(-220.0, 0.0, arc) * show;
    float bx = screenX(2000.0), tx = screenX(1000.0), gx = screenX(330.0), lx = screenX(0.0);
    if (abs(bx - p.x) < 260.0) buoy(c, (p - vec2(bx, 1190.0)) / 1.25 + vec2(bx, 1190.0), bx);
    if (abs(tx - p.x) < 360.0) boat(c, (p - vec2(tx, 1200.0)) / 1.2 + vec2(tx, 1200.0), tx);
    if (abs(gx - p.x) < 330.0) gull(c, (p - vec2(gx, 1140.0)) / 1.3 + vec2(gx, 1140.0), gx);
    if (p.x - lx < 420.0) lighthouse(c, p, lx);
    // near swell, in front of everything that floats
    float crest = 1420.0 + 34.0 * sin((p.x + cam * 1.5) * 0.011 + T * 1.4) + 18.0 * sin((p.x + cam * 1.5) * 0.027 - T * 2.0);
    c = mix(c, mix(col(0x0a1d2e), col(0x03080f), smoothstep(1420.0, 1800.0, p.y)), cover(crest - p.y));
    c += col(0x6c98b4) * 0.3 * exp(-abs(p.y - crest) / 4.0);
    return c;
}

// ---- the room ---------------------------------------------------------------

float windowShape(vec2 p) {
    return min(box(p, vec2(560, 860), vec2(470, 420), 24.0), max(oval(p, vec2(560, 450), vec2(470, 230)), p.y - 450.0));
}

vec3 outside(vec2 p) {
    float horizon = 930.0;
    bool second = T > F2 - 0.05;
    float at = second ? F2 : F1;
    vec2 base = second ? vec2(790, 1040) : vec2(800, 952);
    float lit = flash(at) + 0.1;
    vec3 c = p.y < horizon ? stormSky(p, horizon, 0.0, lit, vec2(base.x, 560)) : water(p, horizon, T * 26.0, lit, base.x);
    float glow = flash(at) * 1.8 + (second ? 0.0 : 0.3 * step(F1, T) * exp(-max(T - F1, 0.0) * 1.4));
    float d = bolt(p, vec2(base.x + (second ? -30.0 : 40.0), 250), base, second ? 11.0 : 4.0);
    if (second) d -= 3.0 * cover(d - 3.0);
    c += col(0xdce8ff) * (cover(d) + 0.55 * exp(-max(d, 0.0) / (second ? 30.0 : 16.0))) * glow;
    // the sound on its way to the window: a ring on the air that grows toward the room
    float u = second ? (T - F2) / (T2 - F2) : smoothstep(0.0, 1.0, (T - (BACK_AT - 0.25)) / (T1 - BACK_AT + 0.25)) * step(BACK_AT - 0.25, T);
    // the ring goes on past the window and out of the picture
    if (!second) u += max(T - T1, 0.0);
    if (u > 0.01 && u < 1.3) {
        float R = 30.0 + 900.0 * u * u * 0.75 + 900.0 * u * 0.25;
        float arc = length((p - base) * vec2(1.0, 1.12)) - R;
        c += col(0x9fe8ff) * ringGlow(arc, -1.0) * (0.55 + 0.45 * min(u, 1.0)) * (1.0 - smoothstep(1.0, 1.3, u));
    }
    c += rain(p, 0.9);
    // the gull of the rock flies to the sill to get in out of the storm, and jumps again at the second clap
    float come = smoothstep(16.2, 17.5, T);
    if (come > 0.0) {
        float fly = 1.0 - smoothstep(17.3, 17.7, T);
        float startle = max(sin(clamp((T - T2) * 4.5, 0.0, 3.14159)), 0.0);
        float knock = max(jolt(18.0, 22.0, 5.0), 0.0) + max(jolt(18.5, 22.0, 5.0), 0.0);
        vec2 at = mix(vec2(1150.0, 760.0), vec2(815.0, 1196.0), come) - vec2(0.0, 90.0 * startle + 120.0 * sin(3.14159 * come) * fly);
        vec2 g = (p - at - vec2(-22.0 * knock, 0.0)) / 1.15;
        bird(c, g, max(fly, max(startle, 0.85)), fly * sin(T * 26.0) + 0.6 * startle);
    }
    return c;
}

// An eye three-quarter to the sea: white, iris, catch light, and the lid that blinks.
void eye(inout vec3 c, vec2 p, vec2 at, float size, vec2 look, float lid, float wide) {
    vec2 r = vec2(22, 15.0 + 7.0 * wide) * size;
    float ball = oval(p, at, r);
    paint(c, col(0xeadfd8), ball);
    vec2 iris = at + look * vec2(9, 5) * size;
    paint(c, col(0x2f6f88), max(disc(p, iris, 11.0 * size), ball));
    paint(c, col(0x101018), max(disc(p, iris, 6.0 * size), ball));
    paint(c, vec3(0.9), disc(p, iris + vec2(-4, -4) * size, 3.2 * size));
    float edge = at.y - r.y + 2.0 * r.y * lid + 4.0 * size * ((p.x - at.x) / r.x) * ((p.x - at.x) / r.x);
    paint(c, col(0xb9745a), max(ball - 1.0, p.y - edge));
    paint(c, col(0x4a2420), max(abs(p.y - edge) - 2.6, ball - 2.0));
}

void keeper(inout vec3 c, vec2 p, float light) {
    float boom = max(jolt(T1, 9.0, 3.2), 0.0) * step(T, T2) + max(jolt(T2, 9.0, 3.2), 0.0) * 1.2;
    float breath = 4.0 * sin(T * 1.9);
    vec2 up = vec2(0.0, breath - 42.0 * boom);
    float seen = max(max(flash(F1), flash(F2)), 0.0);
    // jersey
    vec2 b = p - up * 0.4;
    float torso = smin(oval(b, vec2(300, 1640), vec2(270, 390)), oval(b, vec2(280, 1430), vec2(230, 150)), 90.0);
    vec3 wool = col(0x1f3156) * (0.8 + 0.35 * smoothstep(100.0, 520.0, b.x));
    wool *= 0.9 + 0.1 * smoothstep(-0.2, 0.2, sin(b.x * 0.11 + 6.0 * n2(b * 0.01)));
    paint(c, wool, torso);
    c += col(0x88a8e0) * (0.14 + seen) * cover(torso) * (1.0 - cover(smin(oval(b + vec2(-12, 10), vec2(300, 1640), vec2(270, 390)), oval(b + vec2(-12, 10), vec2(280, 1430), vec2(230, 150)), 90.0)));
    // head, a little turned to the window
    float nod = 0.05 * smoothstep(1.0, 1.4, T) - 0.05 * smoothstep(9.3, 9.8, T) + 0.05 * smoothstep(F2, F2 + 0.3, T) - 0.04 * boom;
    vec2 h = turn(p - up, vec2(330, 1200), -nod);
    paint(c, col(0x8c4a3c), cap(h, vec2(300, 1180), vec2(312, 1310), 76.0, 92.0));
    paint(c, col(0x17264a), box(h, vec2(308, 1318), vec2(118, 38), 34.0));
    float ear = oval(h, vec2(188, 1076), vec2(30, 42));
    float face = smin(oval(h, vec2(330, 1060), vec2(152, 170)), oval(h, vec2(368, 1120), vec2(128, 118)), 40.0);
    vec3 skin = mix(col(0x9a5244), col(0xe0a07c), smoothstep(200.0, 450.0, h.x));
    skin = mix(skin, col(0xc25a48), 0.45 * exp(-length(h - vec2(402, 1102)) / 34.0));
    paint(c, skin, face);
    paint(c, col(0xbd7560), ear);
    paint(c, col(0x8c4038), abs(disc(h, vec2(192, 1078), 15.0)) - 3.5 + 20.0 * step(196.0, h.x));
    // eyes: they widen at each flash and at each clap
    float wide = clamp(seen * 1.4 + 1.6 * boom, 0.0, 1.0);
    float blink = max(exp(-pow((T - 1.25) / 0.07, 2.0)), max(exp(-pow(fract((T + 1.3) / 3.7) * 3.7 - 0.1, 2.0) / 0.005), 0.0));
    vec2 look = vec2(0.85, -0.2);
    if (T > F2 + 0.8 && T < T2) look = vec2(T > F2 + 1.9 ? 0.9 : 0.15 + 0.7 * step(F2 + 1.35, T), -0.5 + 0.3 * sin(T * 3.0));
    if (T > 25.0) look = mix(vec2(0.6, -0.2), vec2(0.5, 0.75), smoothstep(25.0, 25.4, T)) - vec2(0.4, 0.75) * smoothstep(27.9, 28.3, T);
    float lid = clamp(0.2 + blink - 0.3 * wide, 0.0, 1.0);
    eye(c, h, vec2(340, 1054), 1.0, look, lid, wide);
    eye(c, h, vec2(436, 1052), 0.82, look, lid, wide);
    float raise = 24.0 * wide + 8.0 * smoothstep(19.6, 20.2, T) * (1.0 - smoothstep(T2 + 1.0, T2 + 1.5, T));
    paint(c, col(0xf1eee8), min(cap(h, vec2(304, 1024.0 - raise * 0.7), vec2(372, 1012.0 - raise), 10.0, 15.0), cap(h, vec2(418, 1012.0 - raise), vec2(462, 1026.0 - raise * 0.6), 13.0, 8.0)));
    // beard, mouth, moustache, nose
    float open = clamp(1.3 * boom + 0.5 * seen + 0.3 * smoothstep(9.3, 9.6, T) * (1.0 - smoothstep(10.2, 10.6, T)), 0.0, 1.0);
    float smile = smoothstep(23.0, 23.4, T);
    float beard = smin(oval(h, vec2(346, 1205.0 + 12.0 * open), vec2(150, 118)), cap(h, vec2(208, 1100), vec2(280, 1200), 24.0, 56.0), 34.0);
    beard = smin(beard, cap(h, vec2(474, 1130), vec2(428, 1206), 16.0, 50.0), 30.0);
    beard += 9.0 * (n2(vec2(h.x * 0.07, h.y * 0.025)) - 0.5) * smoothstep(1150.0, 1230.0, h.y);
    vec3 hair = mix(col(0xa9acbe), col(0xf4f1ea), smoothstep(230.0, 440.0, h.x) * (0.6 + 0.4 * n2(vec2(h.x * 0.09 + h.y * 0.03, h.y * 0.02))));
    paint(c, hair, beard);
    paint(c, col(0x3a1620), oval(h, vec2(398, 1166.0 + 6.0 * open), vec2(34, 4.0 + 24.0 * open)));
    vec2 m = vec2(0, -10.0 * smile);
    paint(c, col(0xfbf8f2), smin(cap(h, vec2(392, 1140), vec2(318, 1170) + m, 24.0, 8.0), cap(h, vec2(398, 1140), vec2(470, 1164) + m, 24.0, 7.0), 10.0));
    float nose = smin(cap(h, vec2(398, 1052), vec2(434, 1104), 13.0, 22.0), disc(h, vec2(434, 1108), 32.0), 16.0);
    paint(c, mix(col(0xd58c6c), col(0xd4705c), smoothstep(1080.0, 1120.0, h.y)), max(nose, 1050.0 - h.y));
    paint(c, col(0x8c4038), max(abs(disc(h, vec2(434, 1108), 32.0)) - 2.0, max(1120.0 - h.y, h.x - 450.0)));
    c += vec3(0.25) * exp(-length(h - vec2(446, 1094)) / 9.0);
    // knit cap with a turned edge
    vec2 k = h - vec2(0.0, -16.0 * boom);
    float crown = max(smin(oval(k, vec2(316, 956), vec2(168, 128)), disc(k, vec2(228, 884), 60.0), 60.0), k.y - 968.0);
    paint(c, col(0xc03038) * (0.7 + 0.45 * smoothstep(180.0, 440.0, k.x)), crown);
    vec2 pom = vec2(178.0 + 14.0 * jolt(T1 + 0.08, 16.0, 2.0) + 16.0 * jolt(T2 + 0.08, 16.0, 2.0), 846.0 + 3.0 * sin(T * 2.3));
    paint(c, col(0xd8434a), disc(k, pom, 40.0) + 8.0 * n2(k * 0.09));
    float band = box(turn(k, vec2(320, 972), 0.05), vec2(320, 972), vec2(172, 34), 30.0);
    paint(c, col(0x9a2230) * (0.75 + 0.4 * smoothstep(180.0, 460.0, k.x)) * (0.85 + 0.3 * step(0.0, sin(k.x * 0.22))), band);
    paint(c, hair, max(cap(k, vec2(196, 1010), vec2(206, 1066), 18.0, 8.0), -ear + 3.0));
    c += col(0xffb060) * 0.1 * light * cover(face) * smoothstep(350.0, 480.0, h.x);
    c += col(0x9fc0ff) * 0.55 * seen * cover(min(face, beard)) * smoothstep(300.0, 480.0, h.x);
}

// A broad hand round the mug: a palm, three curled fingers, and the thumb over the handle side.
void mugAndHand(inout vec3 c, vec2 p, float jump) {
    vec2 m = vec2(700.0, 1400.0 - jump);
    float body = box(p, m, vec2(76, 88), 22.0);
    paint(c, col(0x6a5a50), abs(disc(p, m + vec2(88, 4), 40.0)) - 13.0);
    paint(c, mix(col(0x9c8c7c), col(0xf0dcc0), smoothstep(-70.0, 70.0, p.x - m.x)), body);
    paint(c, col(0x2f6f88), max(body, abs(p.y - m.y - 34.0) - 14.0));
    paint(c, col(0x2a150e), oval(p, m - vec2(0, 86), vec2(66, 16)));
    for (int i = 0; i < 4; i++) {
        float x = m.x + 64.0 + 22.0 * float(i) + 30.0 * step(T, -1.0);
        float t = T * 0.7 + float(i) * 0.31;
        vec2 s = m + vec2(-40.0 + 26.0 * float(i) + 22.0 * sin(t * 3.0 + float(i)), -110.0 - 130.0 * fract(t));
        c += col(0xc8c0d0) * 0.07 * exp(-length((p - s) * vec2(1.6, 0.8)) / 20.0) * sin(3.14159 * fract(t)) + vec3(0.0) * x;
    }
    if (jump > 6.0) for (int i = 0; i < 5; i++) {
        vec2 drop = m + vec2(-48.0 + 24.0 * float(i), -100.0 - jump * (0.8 + 0.5 * hash12(vec2(i, 4))));
        paint(c, col(0x6a3a24), disc(p, drop, 7.0));
    }
}

void arm(inout vec3 c, vec2 p, float jump) {
    vec2 hand = vec2(618.0, 1426.0 - jump);
    float sleeve = smin(cap(p, vec2(170, 1470), vec2(300, 1700), 90.0, 76.0), cap(p, vec2(300, 1700), hand + vec2(-70, 30), 76.0, 46.0), 30.0);
    paint(c, col(0x263b66) * (0.8 + 0.3 * smoothstep(100.0, 600.0, p.x)), sleeve);
    paint(c, col(0x17264a), cap(p, hand + vec2(-88, 40), hand + vec2(-56, 24), 52.0, 48.0));
    float palm = cap(p, hand + vec2(-40, 16), hand + vec2(16, 0), 44.0, 40.0);
    for (int i = 0; i < 3; i++) palm = min(palm, cap(p, hand + vec2(14, -20 + 30 * i), hand + vec2(74, -16 + 28 * i), 17.0, 14.0));
    vec3 skin = mix(col(0xb06850), col(0xe2a27c), smoothstep(-40.0, 70.0, p.x - hand.x));
    paint(c, skin, palm);
    for (int i = 0; i < 2; i++) paint(c, col(0x8c4a3c), cap(p, hand + vec2(20, -5 + 30 * i), hand + vec2(78, -2 + 28 * i), 1.8, 1.8));
    paint(c, skin * 1.08, cap(p, hand + vec2(-34, -24), hand + vec2(18, -52), 22.0, 15.0));
}

// The keeper's phone, raised for the invitation; its screen plays the storm back as a film.
void phone(inout vec3 c, vec2 p) {
    float rise = smoothstep(24.7, 25.4, T);
    if (rise <= 0.0) return;
    vec2 at = mix(vec2(720, 2200), vec2(700, 1190), rise);
    vec2 q = turn(p, at, -0.07) - at;
    c += col(0x8fc8ff) * 0.2 * rise * exp(-length(p - vec2(520, 1120)) / 120.0);
    paint(c, col(0x10101a), box(q, vec2(0), vec2(172, 290), 38.0));
    float screen = box(q, vec2(0), vec2(154, 268), 24.0);
    float film = smoothstep(27.0, 27.4, T);
    vec3 s = col(0x17233c);
    // three lines being typed
    for (int i = 0; i < 3; i++) {
        float w = 230.0 * clamp((T - 25.5 - 0.45 * float(i)) / 0.45, 0.0, 1.0) * (i == 2 ? 0.6 : 1.0);
        float y = -90.0 + 62.0 * float(i);
        if (w > 1.0) paint(s, col(0xb8d4ff), box(q, vec2(-116.0 + w * 0.5, y), vec2(w * 0.5, 13), 12.0));
    }
    float u = fract((T - 27.0) / 1.6);
    vec3 v = mix(col(0x0c1430), col(0x2a4c74), smoothstep(-260.0, 40.0, q.y));
    v = q.y > 50.0 ? mix(col(0x1d4560), col(0x061420), (q.y - 50.0) / 200.0) : v;
    float d = bolt(q * 2.4 + vec2(0, 0), vec2(150, -600), vec2(100, 140), 4.0) / 2.4;
    v += col(0xdce8ff) * (cover(d) + 0.5 * exp(-max(d, 0.0) / 7.0)) * exp(-u * 2.0);
    v += col(0x9fe8ff) * ringGlow((length(q - vec2(42, 58)) - 290.0 * u) * 2.0, -1.0) * step(q.y, 70.0);
    float tower = max(abs(q.x + 88.0) - mix(20.0, 34.0, clamp((q.y - 20.0) / 120.0, 0.0, 1.0)), max(20.0 - q.y, q.y - 150.0));
    paint(v, col(0xd9d3c6), tower);
    paint(v, col(0xffc46a), box(q, vec2(-88, 2), vec2(18, 17), 4.0));
    paint(v, col(0x8c2a36), max(disc(q, vec2(-88, -14), 26.0), q.y + 14.0));
    paint(v, col(0x14131f), oval(q, vec2(-88, 170), vec2(110, 44)));
    s = mix(s, v, film);
    paint(c, s, screen);
    // the hand that holds it: fingers round the far edge, thumb on the near side, all low on the phone
    vec3 skin = col(0xd8976f);
    paint(c, skin * 0.82, smin(cap(p, at + vec2(166, 196), at + vec2(176, 300), 34.0, 54.0), cap(p, at + vec2(176, 300), at + vec2(250, 520), 58.0, 70.0), 30.0));
    for (int i = 0; i < 3; i++) {
        float y = 196.0 + 40.0 * float(i);
        paint(c, skin * 0.62, cap(p, at + vec2(186, y), at + vec2(146, y - 6.0), 23.0, 21.0));
        paint(c, skin * 0.95, cap(p, at + vec2(187, y - 1.0), at + vec2(147, y - 7.0), 20.0, 18.0));
    }
    paint(c, skin * 1.05, smin(cap(p, at + vec2(166, 340), at + vec2(100, 266), 36.0, 21.0), disc(p, at + vec2(172, 342), 44.0), 24.0));
    vec2 elbow = at + vec2(20, 650);
    paint(c, col(0x263b66) * 0.92, smin(cap(p, vec2(170, 1500), elbow, 92.0, 78.0), cap(p, elbow, at + vec2(236, 470), 78.0, 70.0), 24.0));
    paint(c, col(0x17264a), cap(p, at + vec2(230, 458), at + vec2(246, 494), 78.0, 82.0));
}

vec3 room(vec2 p) {
    float clap = jolt(T1, 34.0, 2.6) + 1.3 * jolt(T2, 34.0, 2.4);
    vec2 s = p + vec2(16.0 * clap, 9.0 * clap * cos(T * 61.0));
    float flame = 0.9 + 0.2 * n1(T * 11.0, 9.0);
    float seen = flash(F1) + flash(F2);
    // planked wall
    vec3 c = mix(col(0x2a1c30), col(0x140e1e), smoothstep(200.0, 1900.0, s.y));
    c *= 0.85 + 0.15 * smoothstep(0.02, 0.1, abs(fract(s.x / 128.0) - 0.5)) + 0.18 * (n2(vec2(s.x * 0.09, s.y * 0.007)) - 0.5);
    c += col(0xffa050) * 0.16 * flame * exp(-length(s - vec2(960, 1180)) / 320.0);
    float w = windowShape(s);
    paint(c, col(0x3a2418), w - 46.0);
    paint(c, col(0x6a4428), w - 26.0);
    if (w < 2.0) {
        vec3 o = outside(s + vec2(0, 0));
        // two leaves of glass with drops, and the bars between
        float drop = smoothstep(0.82, 0.95, n2(vec2(s.x * 0.07, (s.y - 40.0 * T * hash12(vec2(floor(s.x / 46.0), 2.0))) * 0.05)));
        o += col(0x8fb0d8) * drop * 0.16;
        float bar = min(abs(s.x - 560.0) - 13.0, abs(s.y - 640.0) - 10.0);
        o = mix(o, col(0x4c3020), cover(bar));
        paint(c, o, w);
    }
    float sill = box(s, vec2(560, 1306), vec2(530, 30), 10.0);
    paint(c, col(0x74482a), sill);
    c += col(0xbcd4ff) * seen * 0.55 * exp(-max(w, 0.0) / 190.0) * step(0.0, w);
    // oil lamp hanging at the right, swinging after each clap
    float swing = 0.04 * sin(T * 1.7) + 0.3 * (jolt(T1, 7.0, 1.1) + jolt(T2, 7.0, 1.1));
    vec2 l = turn(s, vec2(975, 300), -swing * 0.5);
    paint(c, col(0x14101a), cap(l, vec2(975, -40), vec2(975, 1100), 4.0, 4.0));
    paint(c, col(0x6a4a28), min(box(l, vec2(975, 1104), vec2(46, 14), 6.0), box(l, vec2(975, 1236), vec2(58, 18), 8.0)));
    paint(c, col(0xc07830), oval(l, vec2(975, 1170), vec2(48, 56)));
    c += col(0xffd080) * flame * (cover(oval(l, vec2(975, 1172.0 - 4.0 * flame), vec2(15, 30))) + 0.45 * exp(-length(l - vec2(975, 1170)) / 70.0));
    // table
    float jump = 70.0 * max(jolt(T1, 11.0, 3.0), 0.0) + 85.0 * max(jolt(T2, 11.0, 3.0), 0.0);
    float table = 1492.0 - s.y;
    vec3 wood = mix(col(0x6e4228), col(0x1c100c), smoothstep(1492.0, 1900.0, s.y));
    wood *= 0.8 + 0.4 * fbm(vec2(s.x * 0.008, s.y * 0.06));
    wood += col(0xffa050) * 0.16 * flame * exp(-length((s - vec2(930, 1500)) * vec2(1.0, 2.5)) / 260.0);
    keeper(c, s, flame);
    paint(c, wood, table);
    paint(c, col(0x9a6438), abs(s.y - 1494.0) - 4.0);
    c = mix(c, c * 0.45, exp(-length((s - vec2(700, 1496)) * vec2(1.0, 4.0)) / 50.0) * 0.8);
    mugAndHand(c, s, jump);
    // the hand leaves the mug as the other picture of it comes up with the phone
    arm(c, s - vec2(0.0, 800.0 * smoothstep(24.5, 25.2, T)), jump);
    phone(c, s);
    // the clap passes through the room
    for (int i = 0; i < 2; i++) {
        float at = i == 0 ? T1 : T2;
        float r = T - at;
        if (r >= 0.0 && r < 0.9) {
            float arc = length(p - (i == 0 ? vec2(800, 950) : vec2(790, 1040))) - 500.0 - 2300.0 * r;
            c += col(0x9fe8ff) * ringGlow(arc * 0.6, -1.0) * (1.0 - r / 0.9) * 0.8;
        }
    }
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    T = iTime;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    // the view flies out to the strike and comes home with the sound, one picture sliding over the other
    float out_ = smoothstep(OUT_AT, OUT_AT + 0.75, T) - smoothstep(BACK_AT, BACK_AT + 0.45, T);
    float edge = mix(1430.0, -350.0, out_);
    float side = smoothstep(edge - 170.0, edge + 170.0, p.x);
    vec3 c = vec3(0);
    // while the sums are said the view leans in on the keeper, and springs back for the second flash
    float lean = 1.0 + 0.11 * (smoothstep(9.8, 18.9, T) - smoothstep(18.9, 19.3, T));
    vec2 near = (p - vec2(430.0, 1150.0)) / lean + vec2(430.0, 1150.0);
    if (side < 0.999) c += room(near + vec2(out_ * 620.0, 0.0)) * (1.0 - side);
    if (side > 0.001) c += (seaView(p - vec2((1.0 - out_) * 420.0, 0.0)) + rain(p, 0.55)) * side;
    float first = flash(F1);
    c += col(0xdce8ff) * (first * first * 0.85 + pow(flash(F2), 2.0) * 0.75);
    c *= 1.0 - 0.18 * dot((p - vec2(540, 960)) / 1500.0, (p - vec2(540, 960)) / 1500.0) * 2.0;
    c = c / (1.0 + 0.18 * c);
    fragColor = vec4(linearToSrgb(c * 1.12), 1.0);
}
