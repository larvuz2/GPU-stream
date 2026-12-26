// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V92: a cat at a window. One pane of glass adds two pictures: the street, and the room given back by the
// glass. Each is painted as it looks alone, and their weights are the two brightnesses, so the lamp and the
// sun alone decide which one is seen. The two bars are those same two numbers, in true proportion.
// Positions are pixels of the 1080x1920 frame with y down. Everything is a function of iTime.

#define ON_AT 0.45
#define NOON_FROM 7.0
#define NOON_AT 9.4
#define SET_FROM 12.9
#define SET_TO 15.9
#define OFF_AT 18.75

float T;
float lamp;  // 0 to 1
float sun;   // 0 dusk, 1 noon

float n1(float x) { float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(hash12(vec2(i, 7.0)), hash12(vec2(i + 1.0, 7.0)), f); }
float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
vec3 col(int hex) { return srgbToLinear(vec3(float((hex >> 16) & 255), float((hex >> 8) & 255), float(hex & 255)) / 255.0); }
float cover(float d) { return 1.0 - smoothstep(-1.2, 1.2, d); }
void paint(inout vec3 c, vec3 k, float d) { c = mix(c, k, cover(d)); }
float box(vec2 p, vec2 c, vec2 h, float r) { vec2 q = abs(p - c) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float disc(vec2 p, vec2 c, float r) { return length(p - c) - r; }
float oval(vec2 p, vec2 c, vec2 r) { vec2 q = (p - c) / r; float k = length(q); return (k - 1.0) * min(r.x, r.y); }
float cap(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}
float tri(vec2 p, vec2 a, vec2 b, vec2 c) {
    vec2 e0 = b - a, e1 = c - b, e2 = a - c, v0 = p - a, v1 = p - b, v2 = p - c;
    vec2 q0 = v0 - e0 * clamp(dot(v0, e0) / dot(e0, e0), 0.0, 1.0);
    vec2 q1 = v1 - e1 * clamp(dot(v1, e1) / dot(e1, e1), 0.0, 1.0);
    vec2 q2 = v2 - e2 * clamp(dot(v2, e2) / dot(e2, e2), 0.0, 1.0);
    float s = sign(e0.x * e2.y - e0.y * e2.x);
    vec2 d = min(min(vec2(dot(q0, q0), s * (v0.x * e0.y - v0.y * e0.x)), vec2(dot(q1, q1), s * (v1.x * e1.y - v1.y * e1.x))), vec2(dot(q2, q2), s * (v2.x * e2.y - v2.y * e2.x)));
    return -sqrt(d.x) * sign(d.y);
}
float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
float fur(vec2 p, float amp) { return (n2(p * 0.11) - 0.5) * amp + (n2(p * 0.29) - 0.5) * amp * 0.6; }
float ease(float a, float b) { return smoothstep(a, b, T); }

// ---- outside ---------------------------------------------------------------

// Small lights bloom at night only.
vec3 glow(vec2 p, vec2 c, float r, vec3 k) { float d = length(p - c); return k * (exp(-d * d / (r * r)) + 0.18 * exp(-d / (r * 3.5))); }

vec3 street(vec2 p) {
    float day = sun, night = 1.0 - sun;
    float warm = 4.0 * sun * (1.0 - sun);
    float h = clamp((p.y - 310.0) / 560.0, 0.0, 1.0);
    vec3 nsky = mix(col(0x101a48), col(0x3a4a86), h);
    nsky = mix(nsky, col(0xd9806a), smoothstep(0.55, 1.05, h));
    vec3 dsky = mix(col(0x4c9fe6), col(0xcfeaff), h);
    vec3 c = mix(nsky, dsky, day);
    c = mix(c, col(0xf2a35e), warm * h * 0.6);
    // clouds
    float cl = n2(vec2(p.x * 0.006 - T * 0.06, p.y * 0.022)) * 0.65 + n2(vec2(p.x * 0.017 - T * 0.1, p.y * 0.05)) * 0.35;
    c = mix(c, mix(col(0x6b5a8a), col(0xffffff), day), smoothstep(0.56, 0.8, cl) * (1.0 - h) * 0.85);
    // stars
    vec2 cell = floor(p / 46.0);
    vec2 at = (cell + vec2(hash12(cell), hash12(cell + 9.0))) * 46.0;
    if (hash12(cell + 3.0) > 0.72 && p.y < 640.0) c += night * glow(p, at, 2.2, col(0xdde6ff)) * (0.4 + 0.4 * sin(T * 3.0 + 9.0 * hash12(cell))) * (1.0 - h);
    // the sun, going down behind the roofs
    vec2 sc = vec2(600.0 - 190.0 * (1.0 - sun), 900.0 - 480.0 * sun);
    c += sun * col(0xfff0c0) * (cover(disc(p, sc, 46.0)) + 0.5 * exp(-length(p - sc) / 110.0));
    // far roofs
    float far = 790.0 - 70.0 * step(0.5, hash12(vec2(floor(p.x / 74.0), 1.0))) - 40.0 * hash12(vec2(floor(p.x / 74.0), 2.0));
    paint(c, mix(col(0x242a55), col(0x8fb0cc), day), far - p.y);
    // the houses across the street
    float lights = 1.0 - smoothstep(0.15, 0.6, sun);
    vec3 glows = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        float x0 = 70.0 + 255.0 * float(i), w = 245.0;
        float top = 800.0 + 55.0 * hash12(vec2(float(i), 4.0)) - (i == 2 ? 90.0 : 0.0);
        vec3 wall = i == 0 ? col(0xb4604a) : i == 1 ? col(0xd8b878) : i == 2 ? col(0x6f8f9a) : col(0xa87890);
        vec3 nwall = wall * col(0x4a5490);
        float house = box(p, vec2(x0 + w * 0.5, top + 300.0), vec2(w * 0.5 - 3.0, 300.0), 2.0);
        float roof = tri(p, vec2(x0 - 6.0, top + 4.0), vec2(x0 + w * 0.5, top - 80.0), vec2(x0 + w + 6.0, top + 4.0));
        paint(c, mix(nwall, wall, day) * (0.82 + 0.18 * n2(p * 0.05)), house);
        paint(c, mix(col(0x1c1c3a), col(0x6b4038), day), roof);
        paint(c, mix(col(0x1c1c3a), col(0x6b4038), day), box(p, vec2(x0 + w * 0.76, top - 62.0), vec2(14.0, 30.0), 2.0));
        for (int f = 0; f < 2; f++) for (int k = 0; k < 2; k++) {
            vec2 wc = vec2(x0 + 68.0 + 108.0 * float(k), top + 62.0 + 108.0 * float(f));
            float lit = step(0.28, hash12(vec2(float(i * 4 + k), float(f) + 11.0)));
            if (i == 2 && f == 0 && k == 0) lit = 1.0;
            float d = box(p, wc, vec2(30.0, 38.0), 4.0);
            paint(c, mix(col(0xe8e0cc) * col(0x555a80), col(0xf2ead8), day), box(p, wc, vec2(36.0, 44.0), 5.0));
            vec3 pane = mix(mix(col(0x14183a), col(0xffc466) * 1.25, lit * lights), col(0x5a87a8) + 0.3 * smoothstep(0.0, 30.0, p.x - wc.x - (p.y - wc.y)), day);
            paint(c, pane, d);
            glows += lights * lit * col(0xff9a3c) * 0.16 * exp(-max(d, 0.0) / 24.0) * step(0.0, d);
        }
    }
    // the neighbor's cat, in the third house
    {
        vec2 wc = vec2(70.0 + 510.0 + 68.0, 800.0 + 55.0 * hash12(vec2(2.0, 4.0)) - 90.0 + 62.0);
        float turn = ease(19.8, 20.5);
        vec2 hd = wc + vec2(mix(8.0, 0.0, turn), -2.0);
        float d = min(oval(p, wc + vec2(0.0, 30.0), vec2(20.0, 22.0)), disc(p, hd, 15.0));
        d = min(d, tri(p, hd + vec2(-15, -5), hd + vec2(-11, -26), hd + vec2(-1, -12)));
        d = min(d, tri(p, hd + vec2(15, -5), hd + vec2(11, -26), hd + vec2(1, -12)));
        d = min(d, cap(p, wc + vec2(16.0, 36.0), wc + vec2(30.0 + 4.0 * sin(T * 2.3), 8.0), 5.0, 3.0));
        d = max(d, box(p, wc, vec2(30.0, 38.0), 4.0));
        paint(c, mix(col(0x1a0e1c), col(0x2a3a50), day), d);
        float open = step(0.12, abs(fract(T * 0.29 + 0.4) - 0.5));
        for (float s = -1.0; s < 2.0; s += 2.0) c += turn * night * open * glow(p, hd + vec2(s * 6.0, -1.0), 2.6, col(0xd6ff6a) * 1.3);
    }
    // the street
    paint(c, mix(col(0x1b1f3d), col(0x8d8a88), day), 1150.0 - p.y);
    paint(c, mix(col(0x32345a), col(0xc4bfb4), day), box(p, vec2(540, 1158), vec2(560, 9), 2.0));
    paint(c, mix(col(0x141730), col(0x6f6d70), day), 1195.0 - p.y);
    paint(c, mix(col(0x6a6a80), col(0xf2eee0), day), box(vec2(mod(p.x, 150.0), p.y), vec2(75, 1292), vec2(42, 5), 2.0));
    // wet lamplight on the road
    for (int i = 0; i < 2; i++) {
        float x = i == 0 ? 180.0 : 800.0;
        float dx = p.x - x - 9.0 * n1(p.y * 0.09 + T);
        if (p.y > 1165.0) c += lights * col(0xffb050) * 0.2 * exp(-dx * dx / 900.0) * (0.5 + 0.5 * n1(p.y * 0.11 - T * 0.8));
        paint(c, mix(col(0x0c0e22), col(0x44484c), day), cap(p, vec2(x, 1160), vec2(x, 850), 7.0, 5.0));
        paint(c, mix(col(0x0c0e22), col(0x44484c), day), cap(p, vec2(x, 852), vec2(x + 34.0, 842), 5.0, 5.0));
        paint(c, mix(col(0xfff0c0) * 1.3, col(0xd0d4d8), day), oval(p, vec2(x + 36.0, 852), vec2(16, 12)));
        glows += lights * glow(p, vec2(x + 36.0, 854), 24.0, col(0xffb54a) * 0.8);
    }
    // a string of small bulbs across the street, and far windows
    {
        float u = (p.x - 100.0) / 880.0;
        float y = 1005.0 + 62.0 * sin(3.14159 * fract(u * 2.0));
        paint(c, mix(col(0x10122a), col(0x55504a), day), abs(p.y - y) - 1.2);
        float i = floor((p.x - 100.0) / 44.0);
        vec2 at = vec2(100.0 + (i + 0.5) * 44.0, 0.0);
        at.y = 1014.0 + 62.0 * sin(3.14159 * fract((at.x - 100.0) / 880.0 * 2.0));
        int n = int(mod(i, 3.0));
        vec3 bulb = n == 0 ? col(0xffd27a) : n == 1 ? col(0xff8a6a) : col(0x8ad8ff);
        paint(c, mix(bulb * 1.2, bulb * 0.6, day), disc(p, at, 6.0));
        glows += lights * glow(p, at, 8.0, bulb * 0.55) * (0.8 + 0.2 * sin(T * 4.0 + i * 1.7));
        vec2 q = floor(p / vec2(19.0, 17.0));
        if (p.y > 725.0 && p.y < 790.0 && hash12(q + 40.0) > 0.86) glows += lights * col(0xffc070) * 0.5 * cover(box(p, (q + 0.5) * vec2(19.0, 17.0), vec2(3.0, 3.5), 1.0));
    }
    // a walker with a dog
    {
        float x = -120.0 + mod(T * 34.0 + 330.0, 1300.0);
        float y = 1180.0, sw = sin(T * 6.0);
        vec3 k = mix(col(0x090a18), col(0x2b3550), day);
        float d = cap(p, vec2(x, y - 92.0), vec2(x, y - 45.0), 17.0, 15.0);
        d = min(d, disc(p, vec2(x + 3.0, y - 120.0), 15.0));
        d = min(d, cap(p, vec2(x, y - 45.0), vec2(x + 18.0 * sw, y), 8.0, 5.0));
        d = min(d, cap(p, vec2(x, y - 45.0), vec2(x - 18.0 * sw, y), 8.0, 5.0));
        vec2 g = vec2(x + 70.0, y - 20.0);
        d = min(d, cap(p, g - vec2(18, 0), g + vec2(14, 0), 12.0, 13.0));
        d = min(d, disc(p, g + vec2(26, -14), 10.0));
        d = min(d, cap(p, g - vec2(18, 0), g + vec2(-18.0 + 6.0 * sw, 22), 4.0, 3.0));
        d = min(d, cap(p, g + vec2(12, 0), g + vec2(12.0 - 6.0 * sw, 22), 4.0, 3.0));
        d = min(d, cap(p, g - vec2(26, 4), g + vec2(-40, -22.0 + 4.0 * sw), 4.0, 2.0));
        d = min(d, cap(p, vec2(x + 10.0, y - 70.0), g + vec2(20, -10), 1.5, 1.5));
        paint(c, k, d);
    }
    // a car passing
    {
        float x = 1400.0 - mod(T * 190.0 + 240.0, 1900.0), y = 1300.0;
        vec3 k = mix(col(0x2a1430), col(0xd8433a), day);
        float d = smin(box(p, vec2(x, y), vec2(98, 27), 22.0), box(p, vec2(x + 12.0, y - 36.0), vec2(52, 24), 20.0), 12.0);
        paint(c, k, d);
        paint(c, mix(col(0x39406a), col(0xbfe0f0), day), box(p, vec2(x + 12.0, y - 38.0), vec2(40, 15), 9.0));
        for (float s = -58.0; s < 60.0; s += 116.0) { paint(c, col(0x07070c), disc(p, vec2(x + s, y + 28.0), 20.0)); paint(c, col(0x8a8c90) * (0.3 + day), disc(p, vec2(x + s, y + 28.0), 8.0)); }
        glows += lights * (glow(p, vec2(x - 96.0, y - 2.0), 14.0, col(0xfff2c8)) + glow(p, vec2(x + 97.0, y - 4.0), 9.0, col(0xff3020)));
        if (p.x < x - 90.0) glows += lights * col(0xfff2c8) * 0.16 * exp(-abs(p.y - y - 22.0 - (x - p.x) * 0.08) / 16.0) * exp(-(x - 90.0 - p.x) / 150.0);
    }
    return c + glows;
}

// ---- the cat ---------------------------------------------------------------

// How far the two cats lean toward each other.
float lean() { return ease(2.3, 3.4) * (1.0 - 0.7 * ease(5.6, 7.0)) + 0.25 * ease(19.9, 20.6); }
float perk() { return ease(ON_AT + 0.05, ON_AT + 0.3) * (1.0 - 0.5 * ease(8.0, 9.0)) + ease(OFF_AT + 0.4, OFF_AT + 0.7); }

float ears(vec2 p, vec2 h, float s) {
    float up = perk(), flick = smoothstep(0.93, 1.0, n1(T * 2.1));
    float d = tri(p, h + s * vec2(-112, -30), h + s * vec2(-104.0 - 8.0 * flick, -168.0 - 20.0 * up), h + s * vec2(-22, -98));
    return min(d, tri(p, h + s * vec2(112, -30), h + s * vec2(104, -168.0 - 20.0 * up), h + s * vec2(22, -98))) - 6.0;
}

// The cat on the sill, seen from behind, lit from the right by the lamp.
void backCat(inout vec3 c, vec2 p) {
    float l = lean(), br = sin(T * 2.4);
    vec2 h = vec2(385.0 + 62.0 * l, 1040.0 - 14.0 * l + 2.0 * br);
    float d = oval(p, vec2(378, 1282), vec2(150.0 + 3.0 * br, 118));
    d = smin(d, oval(p, vec2(385.0 + 24.0 * l, 1175), vec2(94.0 + 3.0 * br, 112)), 70.0);
    d = smin(d, oval(p, h, vec2(108, 94)), 40.0);
    d = smin(d, ears(p, h, 1.0), 12.0);
    float sw = sin(T * 1.7) + 0.5 * sin(T * 4.1) * ease(OFF_AT + 0.4, OFF_AT + 1.0);
    vec2 a = vec2(470, 1350), b = vec2(590, 1384), e = vec2(668.0 + 14.0 * sw, 1350.0 - 24.0 * sw), f = vec2(672.0 + 34.0 * sw, 1290.0 - 30.0 * sw);
    d = min(d, cap(p, a, b, 36.0, 28.0)); d = smin(d, cap(p, b, e, 28.0, 23.0), 10.0); d = smin(d, cap(p, e, f, 23.0, 14.0), 10.0);
    d += fur(p, 9.0);
    if (d > 2.0) return;
    float stripe = smoothstep(0.55, 0.75, sin((p.y + 26.0 * cos((p.x - h.x) * 0.022) + 14.0 * n2(p * 0.03)) * 0.1));
    vec3 coat = mix(col(0xd9742c), col(0x8f3d17), stripe * (1.0 - smoothstep(70.0, 110.0, abs(p.x - 385.0))));
    coat *= 0.82 + 0.36 * n2(p * vec2(0.22, 0.09));
    vec3 room = col(0xffbe7a) * 0.62, dusk = mix(col(0x6a70b0) * 0.75, vec3(0.62, 0.68, 0.75), sun);
    float side = smoothstep(-120.0, 190.0, p.x - 385.0);
    vec3 k = coat * (mix(dusk * 0.55, dusk * 0.55 + room * (0.25 + 0.95 * side), lamp));
    // rim: the sky at dusk, the lamp at night
    float rim = smoothstep(-20.0, -1.0, d);
    k += rim * mix(mix(col(0x8a9cff) * 0.25, col(0xfff0d0) * 0.5, sun), col(0xffc070) * 0.75 * (0.25 + side), lamp * (1.0 - 0.5 * sun));
    paint(c, k, d);
    float in1 = tri(p, h + vec2(-92, -66), h + vec2(-97, -140), h + vec2(-48, -96));
    float in2 = tri(p, h + vec2(92, -66), h + vec2(97, -140), h + vec2(48, -96));
    paint(c, coat * col(0x6a3040) * (0.4 + lamp), min(in1, in2));
}

// The same cat as the glass shows it: from the front, mirrored in its motion.
void frontCat(inout vec3 c, vec2 p) {
    float l = lean(), br = sin(T * 2.4);
    vec2 h = vec2(722.0 - 70.0 * l, 930.0 + 6.0 * l + 2.0 * br);
    float s = 1.08;
    float body = oval(p, vec2(742.0 - 28.0 * l, 1150), vec2(132.0 + 3.0 * br, 170));
    body = smin(body, oval(p, vec2(742, 1290), vec2(158, 110)), 50.0) + fur(p, 9.0);
    vec3 coat = col(0xf08a38) * (0.85 + 0.3 * n2(p * vec2(0.2, 0.09)));
    float side = smoothstep(-130.0, 130.0, p.x - h.x);
    vec3 shade = coat * (0.5 + 0.65 * side);
    paint(c, shade * 0.85, body);
    paint(c, col(0xffe8c8) * (0.55 + 0.4 * side), max(oval(p, vec2(728.0 - 36.0 * l, 1150), vec2(72, 140)) + fur(p, 14.0), body + 6.0));
    for (float x = -46.0; x < 50.0; x += 92.0) {
        float paw = cap(p, vec2(735.0 + x, 1200), vec2(735.0 + x, 1340), 30.0, 34.0);
        paint(c, col(0x8a3c14), paw - 3.0);
        paint(c, mix(shade, col(0xffe8c8) * 0.85, smoothstep(1275.0, 1300.0, p.y)), paw);
    }
    float d = smin(oval(p, h, vec2(118, 100) * s), ears(p, h, s), 12.0);
    d = smin(d, oval(p, h + vec2(0, 34), vec2(132, 58)), 24.0) + fur(p, 11.0);
    paint(c, col(0x6a2c10), d - 3.0);
    vec3 k = shade * (1.0 + 0.2 * smoothstep(60.0, -100.0, p.y - h.y));
    float stripes = max(min(min(cap(p, h + vec2(0, -96), h + vec2(0, -52), 7.0, 2.0), cap(p, h + vec2(-36, -90), h + vec2(-24, -54), 7.0, 2.0)), cap(p, h + vec2(36, -90), h + vec2(24, -54), 7.0, 2.0)), d);
    for (float x = -1.0; x < 2.0; x += 2.0) stripes = min(stripes, min(cap(p, h + vec2(x * 126.0, 12), h + vec2(x * 80.0, 22), 7.0, 2.0), cap(p, h + vec2(x * 122.0, 42), h + vec2(x * 80.0, 44), 6.0, 2.0)));
    k = mix(k, col(0x8f3d17) * (0.6 + 0.5 * side), cover(stripes));
    paint(c, k, d);
    paint(c, col(0xc8606a) * 0.8, min(tri(p, h + vec2(-96, -62) * s, h + vec2(-99, -142) * s, h + vec2(-46, -96) * s), tri(p, h + vec2(96, -62) * s, h + vec2(99, -142) * s, h + vec2(46, -96) * s)));
    paint(c, col(0xfff0d8) * (0.7 + 0.3 * side), min(oval(p, h + vec2(-27, 46), vec2(36, 29)), oval(p, h + vec2(27, 46), vec2(36, 29))) + fur(p, 5.0));
    // eyes
    float blink = max(exp(-pow((T - 3.55) * 11.0, 2.0)), max(exp(-pow((T - 5.2) * 11.0, 2.0)), exp(-pow((T - 16.4) * 11.0, 2.0))));
    float look = -7.0 * ease(1.0, 1.8);
    for (float x = -1.0; x < 2.0; x += 2.0) {
        vec2 e = h + vec2(x * 50.0, -8);
        float lid = 29.0 * (1.0 - blink) + 1.0;
        float eye = max(oval(p, e, vec2(31, 29)), abs(p.y - e.y) - lid);
        paint(c, col(0x4a1c08), eye - 5.0);
        paint(c, mix(col(0xffc81e), col(0xc9e23c), smoothstep(-20.0, 24.0, p.y - e.y)), eye);
        paint(c, col(0x0a0604), max(oval(p, e + vec2(look, 0), vec2(8.0 + 9.0 * perk() * (1.0 - ease(5.0, 6.0)), 26)), eye));
        paint(c, vec3(1.3), max(disc(p, e + vec2(look + 9.0, -10), 6.0), eye));
    }
    paint(c, col(0xd8606a), tri(p, h + vec2(-17, 26), h + vec2(17, 26), h + vec2(0, 45)) - 3.0);
    float mouth = min(cap(p, h + vec2(0, 46), h + vec2(0, 58), 2.2, 2.2), min(cap(p, h + vec2(0, 58), h + vec2(-18, 68), 2.2, 2.2), cap(p, h + vec2(0, 58), h + vec2(18, 68), 2.2, 2.2)));
    paint(c, col(0x5a2014), mouth);
    for (float x = -1.0; x < 2.0; x += 2.0) for (float j = 0.0; j < 3.0; j += 1.0) {
        float w = cap(p, h + vec2(x * 40.0, 42.0 + j * 9.0), h + vec2(x * 176.0, 20.0 + j * 27.0 + 3.0 * sin(T * 3.0 + j)), 2.0, 0.6);
        c = mix(c, vec3(1.0, 0.95, 0.85), 0.75 * cover(w));
    }
}

// ---- the room the glass gives back ----------------------------------------

vec3 lampShade(vec2 p, vec2 c, float s) {
    vec2 q = (p - c) / s;
    float t = clamp((q.y + 90.0) / 170.0, 0.0, 1.0), w = mix(78.0, 132.0, t);
    float d = max(abs(q.x) - w, abs(q.y + 5.0) - 85.0) * s;
    vec3 k = mix(col(0xffd9a0), col(0xf09a48), smoothstep(0.0, 1.0, abs(q.x) / w)) * (0.75 + 0.45 * t) * (0.95 + 0.05 * sin(q.x * 0.33));
    return mix(vec3(-1.0), k, step(d, 0.0));
}

vec3 reflected(vec2 p) {
    vec3 c = col(0x5a2e3a) * (0.55 + 0.55 * exp(-length(p - vec2(900, 640)) / 420.0));
    c *= 0.9 + 0.1 * step(0.5, fract(p.x / 70.0));
    // shelf with books and a plant
    for (int i = 0; i < 9; i++) {
        float x = 390.0 + 31.0 * float(i), hh = 46.0 + 26.0 * hash12(vec2(float(i), 2.0));
        vec3 k = i % 3 == 0 ? col(0x3f7a78) : i % 3 == 1 ? col(0xc8583c) : col(0xd8a850);
        paint(c, k * 0.8, box(p, vec2(x, 560.0 - hh), vec2(13, hh), 3.0));
    }
    paint(c, col(0x8a5230), box(p, vec2(540, 570), vec2(200, 11), 3.0));
    // a picture of a boat
    paint(c, col(0xd8a850) * 0.8, box(p, vec2(215, 620), vec2(92, 116), 4.0));
    paint(c, col(0x6fa0b0) * 0.7, box(p, vec2(215, 620), vec2(78, 102), 2.0));
    paint(c, col(0xf2e6d0), tri(p, vec2(220, 550), vec2(220, 650), vec2(262, 650)));
    paint(c, col(0xa84030), tri(p, vec2(165, 660), vec2(265, 660), vec2(235, 685)));
    // the lamp, again
    c += col(0xffb860) * 0.55 * exp(-length(p - vec2(880, 660)) / 130.0);
    paint(c, col(0x5a3418), cap(p, vec2(880, 720), vec2(880, 860), 9.0, 9.0));
    vec3 s = lampShade(p, vec2(880, 660), 0.85);
    if (s.x >= 0.0) c = s * 1.15;
    frontCat(c, p);
    return c;
}

// ---- the lamp, the hand, the frame -----------------------------------------

void foreground(inout vec3 c, vec2 p) {
    vec3 base = mix(col(0x232544), col(0x8a7478), sun);
    vec3 lit = col(0xc98a62);
    float fall = exp(-length((p - vec2(915, 1200)) * vec2(1.0, 1.2)) / 620.0);
    float wallv = 0.9 + 0.1 * step(0.5, fract(p.x / 90.0)) + 0.05 * n2(p * 0.04);
    vec3 wall = mix(base * 0.5, col(0x8a4a4e) * (0.25 + 1.15 * fall), lamp * (1.0 - 0.45 * sun)) + col(0x6a5458) * sun * 0.5;
    wall *= wallv;
    float glass = box(p, vec2(540, 840), vec2(440, 530), 6.0);
    c = mix(c, wall, cover(-glass));
    // frame
    float frame = box(p, vec2(540, 840), vec2(478, 568), 10.0);
    vec3 wood = mix(base * 0.95, lit * (0.3 + 0.9 * fall), lamp) * (0.9 + 0.2 * n2(p * vec2(0.02, 0.2))) + col(0x7a6a58) * sun * 0.4;
    paint(c, wood, max(frame, -glass));
    paint(c, wood * 0.45, abs(glass - 4.0) - 4.0);
    // sill
    paint(c, vec3(0.0), box(p, vec2(540, 1442), vec2(540, 26), 6.0) - 2.0);
    paint(c, wood * 1.25, box(p, vec2(540, 1390), vec2(524, 24), 6.0));
    paint(c, wood * 0.7, box(p, vec2(540, 1428), vec2(524, 18), 6.0));
    // the cat's shadow on the sill
    c *= 1.0 - 0.55 * exp(-pow(oval(p, vec2(360, 1390), vec2(190, 16)) / 14.0, 2.0)) * step(1366.0, p.y);
    // the curtain
    float cx = 92.0 + 34.0 * sin(p.y * 0.006 + 0.7) + 9.0 * sin(T * 1.1 + p.y * 0.008) * smoothstep(300.0, 1400.0, p.y);
    float fold = 0.65 + 0.35 * sin((p.x - cx * 0.6) * 0.11);
    paint(c, mix(col(0x2c2a5c), col(0x2f6a68) * (0.5 + fall), lamp) * fold + col(0x3a7a78) * sun * 0.3, max(p.x - cx, 250.0 - p.y) + 0.0);
    paint(c, wood * 0.6, cap(p, vec2(0, 252), vec2(1080, 252), 9.0, 9.0));
    backCat(c, p);
    // the lamp: its stand on the sill, its shade, its chain
    vec3 metal = mix(base * 0.4, col(0xa8702c), lamp);
    paint(c, metal, oval(p, vec2(930, 1378), vec2(68, 17)));
    paint(c, metal, cap(p, vec2(930, 1375), vec2(930, 1180), 11.0, 8.0));
    float pull = ease(ON_AT - 0.2, ON_AT) * (1.0 - ease(ON_AT + 0.05, ON_AT + 0.25)) + ease(OFF_AT - 0.25, OFF_AT) * (1.0 - ease(OFF_AT + 0.1, OFF_AT + 0.35));
    vec2 bead = vec2(866.0 + 3.0 * sin(T * 3.0) * ease(ON_AT, ON_AT + 0.5), 1282.0 + 30.0 * pull);
    paint(c, mix(col(0x777799), col(0xffe0a0), lamp), cap(p, vec2(866, 1178), bead, 2.5, 2.5));
    paint(c, mix(col(0x8888aa), col(0xffd070), lamp), disc(p, bead, 10.0));
    vec3 sh = lampShade(p, vec2(930, 1115), 1.0);
    if (sh.x >= 0.0) c = mix(base * 0.9 * (sh.r), sh * 1.2, lamp);
    c += lamp * (1.0 - 0.6 * sun) * col(0xffac50) * (0.3 * exp(-max(oval(p, vec2(930, 1130), vec2(120, 95)), 0.0) / 80.0)) * step(0.5, step(sh.x, 0.0) + 0.0);
    // the hand, in from the right for each pull
    float in1 = 1.0 - ease(ON_AT + 0.2, ON_AT + 0.8);
    float in2 = ease(OFF_AT - 1.0, OFF_AT - 0.3) * (1.0 - ease(OFF_AT + 0.45, OFF_AT + 1.2));
    float here = max(in1, in2);
    if (here > 0.001) {
        vec2 g = bead + vec2((1.0 - here) * 330.0, (1.0 - here) * 130.0);
        float palm = cap(p, g + vec2(62, 26), g + vec2(108, 46), 36.0, 40.0);
        float thumb = cap(p, g + vec2(6, 8), g + vec2(64, 46), 12.0, 20.0);
        float index = smin(cap(p, g + vec2(5, -10), g + vec2(38, -16), 11.0, 13.0), cap(p, g + vec2(38, -16), g + vec2(84, 14), 13.0, 19.0), 6.0);
        float rest = min(cap(p, g + vec2(34, 14), g + vec2(88, 28), 11.0, 16.0), cap(p, g + vec2(44, 36), g + vec2(92, 46), 10.0, 16.0));
        vec3 skin = mix(col(0x6a4a68), col(0xe2a076), lamp * 0.85 + 0.15 * in1);
        paint(c, skin * 0.7, rest);
        paint(c, skin, smin(smin(palm, thumb, 14.0), index, 10.0));
        paint(c, mix(col(0x243060), col(0x3f8a82), lamp * 0.8), cap(p, g + vec2(128, 58), g + vec2(420, 190), 46.0, 66.0));
    }
}

// The two bars: the street's light, and the glass's part of the room's light. One scale for both.
void mark(inout vec3 c, vec2 p, float outside, float back) {
    float show = ease(6.5, 7.0) * (1.0 - ease(20.0, 20.5));
    if (show <= 0.0) return;
    vec3 k = c;
    float base = 770.0, u = 2.8;
    float a = max(outside * u, 4.0), b = max(back * u, 3.0);
    // the panel is as tall as the taller bar
    float top = base - max(a, 12.0 * u) - 30.0;
    paint(k, k * 0.28, box(p, vec2(252, (top + 850.0) * 0.5), vec2(127, (850.0 - top) * 0.5), 30.0));
    paint(k, mix(col(0x8fa4ff), col(0xbfe4ff), sun), box(p, vec2(196, base - a * 0.5), vec2(38, a * 0.5), 2.0));
    paint(k, col(0xffb04a), box(p, vec2(312, base - b * 0.5), vec2(38, b * 0.5), 2.0));
    // the level the glass's part keeps while the lamp is on
    float level = base - 12.0 * u;
    paint(k, col(0xc6ff3d), max(box(p, vec2(254, level), vec2(112, 3.5), 1.0), -(abs(mod(p.x, 26.0) - 13.0) - 4.0)));
    c = mix(c, k, show);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    T = iTime;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    lamp = ease(ON_AT, ON_AT + 0.12) * (1.0 - ease(OFF_AT, OFF_AT + 0.12));
    sun = ease(NOON_FROM, NOON_AT) * (1.0 - ease(SET_FROM, SET_TO));
    // a slow push toward the glass, and a settle out for the last picture
    float z = 1.0 + 0.035 * ease(0.0, 6.0) - 0.035 * ease(18.0, 19.5);
    p = (p - vec2(540, 1000)) / z + vec2(540, 1000);
    // the last picture: toward the window across the street
    float near = smoothstep(19.8, 27.0, T);
    p = (p - vec2(590, 960)) / (1.0 + 0.3 * near) + vec2(590, 960);
    // Brightness, in units of the dusk street: noon is 150 of them, and the lit room given back is 12.
    float outside = mix(1.0, 150.0, sun * sun);
    float back = 12.0 * lamp;
    float share = back / (back + outside);
    vec3 c = street(p) * (1.0 - share);
    if (share > 0.001) c += reflected(p) * share;
    // two faint streaks say there is a pane
    float streak = exp(-pow((p.x + p.y * 0.55 - 1000.0) / 40.0, 2.0)) + 0.6 * exp(-pow((p.x + p.y * 0.55 - 1100.0) / 12.0, 2.0));
    c += streak * mix(0.012, 0.05, sun);
    // "the glass has not changed": a shine crosses the whole pane
    float sweep = mix(150.0, 1950.0, ease(4.8, 6.4));
    float shine = exp(-pow((p.x + p.y * 0.55 - sweep) / 55.0, 2.0)) + 0.7 * exp(-pow((p.x + p.y * 0.55 - sweep + 130.0) / 16.0, 2.0));
    c += shine * 0.2 * ease(4.8, 5.0) * (1.0 - ease(6.2, 6.4));
    foreground(c, p);
    mark(c, p, outside, back);
    // at noon: the second cat is still there, ringed
    float ring = ease(11.0, 11.4) * (1.0 - ease(12.9, 13.4));
    vec2 q = p - vec2(722, 935);
    float dash = step(0.38, fract(atan(q.y, q.x) * 26.0 / 6.28318 - T * 0.8));
    c = mix(c, col(0xc6ff3d), ring * dash * cover(abs(length(q) - 182.0) - 4.5));
    c *= 1.0 - 0.28 * pow(length((p - vec2(540, 900)) / vec2(900, 1300)), 2.0);
    c = c / (1.0 + pow(max(c - 0.8, 0.0), vec3(1.0)) * 0.5);
    vec3 o = linearToSrgb(clamp(c, 0.0, 1.0));
    fragColor = vec4(o + (hash12(fragCoord + fract(iTime)) - 0.5) / 255.0, 1.0);
}
