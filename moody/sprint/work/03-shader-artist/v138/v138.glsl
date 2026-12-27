// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V138: Again! A girl loses the last of the sun behind the sea and gets it back by going higher. One number
// drives it: an eye at height h sees `1.76 sqrt(h)` minutes of arc below level, and the sun's upper edge
// drops `RATE` minutes in each second of film. The sliver drawn on the horizon is what the girl's eye has left,
// and everything above the height `shade(t)`, lighthouse and people alike, still has the sun. The horizon is
// seen through a longer lens than the beach, so the sliver is large. People are lengths in meters.

const float RATE = 0.19, T0 = 0.8, SIT = 0.3, TIER = 1.55;
const float HOR = 0.10;
const vec3 LINE = vec3(0.10, 0.04, 0.12), GOLD = vec3(1.0, 0.80, 0.30);

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
/** A limb from `a` to `b`, `r1` thick at one end and `r2` at the other. */
float limb(vec2 p, vec2 a, vec2 b, float r1, float r2) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(r1, r2, h);
}

/** The height up to which the sea's edge has put everything in shadow. */
float shade(float t) { float a = 1.76 * sqrt(SIT) + RATE * (t - T0); return a * a / 3.0976; }
/** When each pair of shoulders, or row of them, gets under her: 0 before, 1 standing. */
float tier(int i, float t) {
    float at = i == 1 ? 10.0 : i == 2 ? 14.2 : i == 3 ? 17.5 : i == 4 ? 20.0 : 23.1;
    return ease(at, at + 0.8, t);
}
/** How high the father's feet are. */
float lifted(float t) {
    float y = 0.0;
    for (int i = 1; i <= 5; i++) y += TIER * tier(i, t);
    return y;
}
/** The height of her eyes, in meters. */
float eyes(float t) { return mix(SIT, 2.2, ease(1.9, 2.9, t)) + lifted(t); }
/** What is left of the sun for her, in minutes of arc. */
float sliver(float t) { return max(1.76 * sqrt(eyes(t)) - 1.76 * sqrt(shade(t)), 0.0); }

float gPx, gLit;
vec3 gC;
/** A color in the dusk, or in the last gold where the pixel is above the shadow's edge. */
vec3 tone(vec3 ink) { return mix(ink * vec3(0.62, 0.48, 0.74), ink * vec3(1.12, 0.93, 0.66) + vec3(0.13, 0.07, 0.0), gLit); }
void paint(vec3 ink, float d) { gC = mix(gC, ink, sat(0.5 - d / gPx)); }
void inked(vec3 ink, float d) { paint(LINE, d - 0.016); paint(tone(ink), d); }

/** Where the middle joint sits between `a` and `b`, two bones of length `len` each, bent to the side `s`. */
vec2 joint(vec2 a, vec2 b, float len, float s) {
    vec2 m = 0.5 * (a + b), d = b - a;
    float l = max(length(d), 1e-4);
    return m + s * vec2(-d.y, d.x) / l * sqrt(max(len * len - 0.25 * l * l, 0.0));
}

struct Body { vec2 hip, chest, head, handL, handR, footL, footR; float size; vec3 top, legs, hair; float who; };

/** Somebody in profile or three quarters, facing `face`; `shut` closes the eye and `yell` opens the mouth. */
void person(vec2 p, Body b, float face, float shut, float yell) {
    float s = b.size;
    vec2 mid = (b.hip + b.head) * 0.5;
    if (abs(p.x - mid.x) > 1.3 || abs(p.y - mid.y) > 1.7) return;
    vec3 skin = vec3(0.93, 0.62, 0.46);
    vec2 sh = mix(b.hip, b.chest, 0.92);
    // far limbs first
    vec2 k = joint(b.hip, b.footL, 0.42 * s, face);
    inked(b.legs * 0.8, min(limb(p, b.hip, k, 0.085 * s, 0.062 * s), limb(p, k, b.footL, 0.062 * s, 0.045 * s)));
    inked(skin * 0.85, sdEll(p - b.footL - vec2(0.05 * face, 0.0) * s, vec2(0.085, 0.045) * s));
    vec2 e = joint(sh, b.handL, 0.30 * s, -face);
    inked(b.top * 0.8, min(limb(p, sh, e, 0.065 * s, 0.05 * s), limb(p, e, b.handL, 0.05 * s, 0.036 * s)));
    inked(skin * 0.85, length(p - b.handL) - 0.052 * s);
    k = joint(b.hip, b.footR, 0.42 * s, face);
    inked(b.legs, min(limb(p, b.hip, k, 0.092 * s, 0.068 * s), limb(p, k, b.footR, 0.068 * s, 0.048 * s)));
    inked(skin, sdEll(p - b.footR - vec2(0.05 * face, 0.0) * s, vec2(0.09, 0.048) * s));
    inked(b.top, limb(p, b.hip, b.chest, (b.who == 1.0 || b.who == 2.0 ? 0.18 : 0.12) * s, 0.14 * s));
    inked(skin, limb(p, b.chest, b.head, 0.05 * s, 0.05 * s));
    // the head
    vec2 q = (p - b.head) / s;
    q.x *= face;
    if (b.who == 2.0) inked(b.hair, length(q - vec2(-0.10, 0.13)) - 0.075 * 1.0);
    if (b.who == 1.0) {
        inked(b.hair, sdEll(q - vec2(-0.13, 0.12), vec2(0.075, 0.09)));
        inked(b.hair, sdEll(q - vec2(0.04, 0.19), vec2(0.075, 0.075)));
    }
    float headD = min(sdEll(q, vec2(0.15, 0.16)), limb(q, vec2(0.10, -0.005), vec2(0.185, -0.025), 0.035, 0.028)) * s;
    inked(skin, headD);
    inked(b.hair, max(sdEll(q - vec2(-0.02, 0.02), vec2(0.168, 0.172)), -sdEll(q - vec2(0.08, -0.06), vec2(0.17, 0.165))) * s);
    vec2 ey = q - vec2(0.072, 0.012);
    if (shut > 0.5) paint(LINE, max(abs(length(ey - vec2(0.0, 0.02)) - 0.030) - 0.008, ey.y) * s);
    else {
        paint(vec3(0.96, 0.93, 0.95), sdEll(ey, vec2(0.028, 0.034)) * s);
        paint(LINE, (length(ey - vec2(0.010, 0.0)) - 0.019) * s);
        paint(vec3(1.0), (length(ey - vec2(0.018, 0.010)) - 0.006) * s);
    }
    paint(LINE, limb(q, vec2(0.035, 0.066 + 0.02 * yell), vec2(0.11, 0.070 + 0.02 * yell), 0.009, 0.007) * s);
    if (yell > 0.3) inked(vec3(0.45, 0.06, 0.10), sdEll(q - vec2(0.088, -0.078), vec2(0.040, 0.050) * yell) * s);
    else paint(LINE, max(abs(length(q - vec2(0.085, -0.050)) - 0.035) - 0.007, q.y + 0.072) * s);
    paint(mix(gC, vec3(0.9, 0.2, 0.2), 0.35), sdEll(q - vec2(0.035, -0.048), vec2(0.03, 0.02)) * s);
    // the near arm, over everything
    e = joint(sh, b.handR, 0.30 * s, -face);
    inked(b.top, min(limb(p, sh, e, 0.072 * s, 0.055 * s), limb(p, e, b.handR, 0.052 * s, 0.038 * s)));
    inked(skin, min(length(p - b.handR) - 0.058 * s, limb(p, b.handR, b.handR + vec2(0.04 * face, 0.055) * s, 0.022 * s, 0.018 * s)));
}

/** Somebody standing with their feet at `at`, hands up to hold whoever is on their shoulders. */
Body standing(vec2 at, float size, vec3 top, vec3 legs, vec3 hair, float who, float up, float run) {
    float st = 0.22 * sin(run);
    Body b;
    b.size = size; b.top = top; b.legs = legs; b.hair = hair; b.who = who;
    b.footL = at + vec2(-0.13 - st, 0.05 + 0.08 * max(sin(run), 0.0));
    b.footR = at + vec2(0.13 + st, 0.05 + 0.08 * max(-sin(run), 0.0));
    b.hip = at + vec2(0.0, 0.80 * size);
    b.chest = at + vec2(0.02, 1.28 * size);
    b.head = at + vec2(0.04, 1.58 * size);
    b.handL = at + mix(vec2(-0.18 - st, 0.78), vec2(-0.36, 1.56), up) * size;
    b.handR = at + mix(vec2(0.22 + st, 0.78), vec2(0.40, 1.55), up) * size;
    return b;
}

/** A fist that shoots up and trembles there. */
float fist(float t, float at, float until) { return ease(at, at + 0.18, t) * (1.0 - ease(until, until + 0.4, t)); }

/** The father, and the girl: sitting on the sand, lifted, riding. */
void family(vec2 p, float t) {
    float y = lifted(t);
    float come = ease(1.1, 1.8, t), lift = ease(1.9, 2.9, t);
    float x = mix(-1.0, -0.05, come);
    Body f = standing(vec2(x, y), 1.0, vec3(0.10, 0.55, 0.58), vec3(0.24, 0.22, 0.40), vec3(0.20, 0.10, 0.08), 0.0, lift, come * 12.56);
    float crouch = 0.45 * ease(1.55, 1.9, t) * (1.0 - lift);
    f.hip.y -= crouch; f.chest.y -= crouch; f.head.y -= crouch;
    f.handL = mix(f.handL, vec2(0.0, 0.35), crouch * 2.0);
    f.handR = mix(f.handR, vec2(0.30, 0.35), crouch * 2.0);
    float blink = step(0.95, fract(t * 0.31));
    f.handR = mix(f.handR, vec2(x + 0.24, y + 1.24), lift);
    f.handL = mix(f.handL, vec2(x + 0.08, y + 1.22), lift);
    person(p, f, 1.0, blink, 0.0);
    // the girl
    float cry = max(max(fist(t, 0.95, 1.9), fist(t, 9.55, 10.1)), max(fist(t, 13.75, 14.3), fist(t, 17.1, 17.6)));
    float seen = step(0.01, sliver(t)) * ease(3.0, 3.3, t);
    Body g;
    g.size = 0.68; g.top = vec3(0.92, 0.16, 0.14); g.legs = vec3(0.93, 0.62, 0.46); g.hair = vec3(0.16, 0.07, 0.05); g.who = 1.0;
    vec2 sit = vec2(0.22, 0.14), ride = vec2(x - 0.04, y + 1.62);
    vec2 h = mix(sit, ride, lift) + vec2(-0.35, 0.0) * sin(3.14159 * lift) + vec2(0.0, 0.012 * sin(t * 2.2));
    g.hip = h;
    g.chest = h + vec2(-0.02, 0.33);
    g.head = h + vec2(0.01, 0.60);
    g.footL = mix(vec2(0.62, 0.06), h + vec2(0.20, -0.42), lift);
    g.footR = mix(vec2(0.70, 0.07), h + vec2(0.29 + 0.05 * sin(t * 7.0) * seen, -0.40), lift);
    g.handL = h + mix(vec2(-0.25, 0.02), vec2(0.17, 0.42), lift);
    g.handR = mix(h + vec2(0.24, 0.12), h + vec2(0.30 + 0.015 * sin(t * 30.0), 0.98), cry);
    // a clap with the grandmother, and then both ask once more
    float clap = ease(25.2, 25.5, t) * (1.0 - ease(26.2, 26.6, t));
    float more = fist(t, 27.3, 99.0);
    g.handR = mix(g.handR, vec2(0.30, y + 2.24), clap);
    g.handR = mix(g.handR, h + vec2(0.30 + 0.015 * sin(t * 30.0), 0.98), more);
    person(p, g, 1.0, blink * (1.0 - cry), max(cry, max(more, 0.6 * clap)));
}

/** The grandmother on her chair, then up on a man's shoulders beside the girl, and at last higher than that. */
void granny(vec2 p, float t) {
    float y = lifted(t);
    float up = ease(20.0, 20.7, t);
    float yell = fist(t, 22.6, 24.0);
    float hoist = ease(23.0, 23.4, t);
    vec3 plum = vec3(0.50, 0.20, 0.52);
    if (up > 0.0) {
        Body m = standing(vec2(0.78 + 2.0 * (1.0 - up), y), 0.98, vec3(0.90, 0.50, 0.12), vec3(0.20, 0.25, 0.35), vec3(0.45, 0.20, 0.08), 0.0, 1.0, up * 18.0);
        m.handR = vec2(m.footR.x - 0.36, y + 1.24);
        m.handL = vec2(m.footR.x - 0.20, y + 1.22);
        m.handR = mix(m.handR, m.footR + vec2(0.0, 2.0), hoist);
        m.handL = mix(m.handL, m.footL + vec2(0.0, 2.0), hoist);
        person(p, m, -1.0, step(0.93, fract(t * 0.37 + 0.4)), 0.0);
    } else {
        paint(LINE, min(limb(p, vec2(0.70, 0.0), vec2(1.20, 0.75), 0.05, 0.05), limb(p, vec2(1.20, 0.0), vec2(0.70, 0.45), 0.05, 0.05)) );
    }
    Body g;
    g.size = 0.90; g.top = plum; g.legs = vec3(0.35, 0.30, 0.45); g.hair = vec3(0.94, 0.92, 0.90); g.who = 2.0;
    vec2 h = mix(vec2(0.95, 0.45), vec2(0.78 + 2.0 * (1.0 - up), y + 1.62 + 0.55 * hoist), up);
    g.hip = h;
    g.chest = h + vec2(0.04, 0.42);
    g.head = h + vec2(0.0, 0.72);
    g.footL = h + vec2(-0.36, -0.40);
    g.footR = h + vec2(-0.27, -0.42);
    g.handL = h + vec2(-0.26, 0.20 + 0.02 * sin(t * 8.0));
    g.handR = mix(h + vec2(-0.30, 0.18 - 0.02 * sin(t * 8.0)), h + vec2(-0.34 - 0.015 * sin(t * 30.0), 1.20), yell);
    float clap = ease(25.2, 25.5, t) * (1.0 - ease(26.2, 26.6, t));
    float more = fist(t, 27.5, 99.0);
    g.handR = mix(g.handR, vec2(0.36, y + 2.26), clap);
    g.handR = mix(g.handR, h + vec2(-0.34 - 0.015 * sin(t * 30.0), 1.20), more);
    person(p, g, -1.0, up < 0.5 ? 1.0 : step(0.93, fract(t * 0.29)), max(yell, max(more, 0.6 * clap)));
}

/** The rows that get in under them, each running in from both sides. */
void rows(vec2 p, float t) {
    for (int i = 1; i <= 5; i++) {
        float here = tier(i, t);
        if (here <= 0.0) continue;
        float y = 0.0;
        for (int j = i + 1; j <= 5; j++) y += TIER * tier(j, t);
        y += TIER * (here - 1.0) * 0.15;
        if (abs(p.y - y - 1.0) > 1.4) continue;
        int n = i == 1 ? 3 : i < 4 ? 4 : 5;
        for (int m = 0; m < n; m++) {
            float fm = float(m), fi = float(i);
            float x = (fm - 0.5 * float(n - 1)) * 0.74 + 0.30;
            float from = x < 0.3 ? -3.2 - fm * 0.3 : 3.2 + fm * 0.3;
            float h = hash(vec2(fi, fm));
            vec3 top = 0.55 + 0.42 * cos(6.283 * (h + vec3(0.0, 0.33, 0.67)));
            vec3 hair = mix(vec3(0.12, 0.06, 0.05), vec3(0.85, 0.55, 0.2), step(0.7, hash(vec2(fm, fi))));
            Body b = standing(vec2(mix(from, x, here), y), 0.96, top, vec3(0.22, 0.20, 0.34), hair, 0.0, here, (1.0 - here) * 22.0 + 0.0);
            person(p, b, x < 0.3 ? 1.0 : -1.0, step(0.9, fract(t * 0.23 + h)), 0.0);
            if (i == 2 && m == 0) {
                // the tuba, which came along
                vec2 q = p - b.chest - vec2(-0.20, -0.1);
                inked(vec3(1.0, 0.72, 0.15), abs(length(q) - 0.24) - 0.055);
                inked(vec3(1.0, 0.72, 0.15), limb(q, vec2(-0.20, 0.10), vec2(-0.38, 0.55), 0.06, 0.07));
                inked(vec3(0.55, 0.30, 0.05), sdEll(q - vec2(-0.41, 0.60), vec2(0.21, 0.09)));
            }
        }
    }
}

/** The camera: meters to picture widths, and where the sand's zero is. */
void camera(float t, out float cx, out float s, out float ground) {
    float y = lifted(t);
    s = mix(mix(0.54, 0.44, ease(1.3, 2.3, t)), 0.33, ease(2.6, 3.8, t));
    ground = -0.545;
    // near her for the first fist
    float near = 1.0 - ease(1.2, 2.3, t);
    cx = mix(0.02, -0.19, near);
    // wider as the tower grows, then close to its top for the grandmother, and wide once more
    float wide = min(s, 0.93 / (y + 3.35));
    float close = ease(21.6, 22.3, t);
    s = mix(wide, 0.28, close) + 0.24 * near;
    ground = mix(ground, -0.22 - (y + 1.9) * 0.28, close);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.3 / iResolution.x;
    float left = sliver(t);
    float glow = sat(left * 0.7);
    // the sky, and the sun: a disc 16 minutes in radius, of which only the last sliver is above the sea
    float up = uv.y - HOR;
    vec3 c = mix(vec3(1.0, 0.52, 0.28), vec3(0.78, 0.30, 0.42), ease(0.0, 0.25, up));
    c = mix(c, vec3(0.24, 0.13, 0.38), ease(0.2, 0.75, up));
    float cloud = ease(0.55, 0.8, noise(vec2(uv.x * 2.5 + t * 0.015, uv.y * 14.0)) * 0.75 + 0.25 * noise(uv * 18.0));
    c = mix(c, vec3(1.0, 0.56, 0.42), cloud * ease(0.1, 0.25, up) * (1.0 - ease(0.45, 0.7, up)) * 0.6);
    const float K = 0.058;
    vec2 sun = vec2(0.20, HOR + (left - 16.0) * K);
    float d = length(uv - sun) - 16.0 * K;
    if (up > 0.0 && left > 0.0) {
        c += vec3(1.0, 0.65, 0.25) * exp(-max(d, 0.0) * 18.0) * (0.35 + 0.5 * glow) * exp(-abs(uv.x - sun.x) * 3.0);
        c = mix(c, vec3(1.0, 0.97, 0.74), sat(0.5 - d / px));
    }
    // the flat calm sea, and the gold road on it
    if (up <= 0.0) {
        c = mix(vec3(0.52, 0.27, 0.40), vec3(0.06, 0.15, 0.28), ease(0.0, 0.18, -up));
        float rip = ease(0.55, 0.75, noise(vec2(uv.x * 14.0 + t * 0.4, up * 190.0)));
        c += vec3(0.10, 0.07, 0.10) * rip;
        float road = exp(-pow((uv.x - sun.x) / (0.16 - up * 0.25), 2.0));
        c += GOLD * road * glow * (0.20 + 0.9 * ease(0.5, 0.8, noise(vec2(uv.x * 30.0 - t * 0.9, up * 240.0 + t)))) * exp(up * 5.0);
    }
    c = mix(c, vec3(0.20, 0.07, 0.20), sat(1.0 - abs(up) / 0.0025));

    float cx, s, ground;
    camera(t, cx, s, ground);
    vec2 p = (uv - vec2(cx, ground)) / s;
    gPx = px / s;
    float edge = shade(t);
    gLit = ease(edge - 0.02 / s * 0.3, edge + 0.02 / s * 0.3, p.y);
    // the sand
    float shore = -0.20 + 0.012 * sin(uv.x * 9.0);
    shore = min(shore, ground + 0.20);
    if (uv.y < shore) {
        c = mix(vec3(0.46, 0.27, 0.40), vec3(0.24, 0.13, 0.28), sat((shore - uv.y) * 2.5));
        c *= 0.93 + 0.14 * noise(uv * vec2(160.0, 300.0));
        c += vec3(0.08, 0.04, 0.02) * ease(0.6, 0.9, noise(uv * vec2(14.0, 60.0)));
    }
    c = mix(c, vec3(0.95, 0.72, 0.62), sat(1.0 - abs(uv.y - shore - 0.003 * sin(uv.x * 40.0 + t * 2.0)) / 0.004) * 0.7);
    gC = c;

    // the lighthouse, 14 meters of it: gold above the shadow's edge, and its door locked
    vec2 l = vec2((uv.x + 0.405) / s, p.y);
    float wd = mix(1.0, 0.55, sat(l.y / 13.0)) * min(1.0, 0.085 / s);
    float body = max(abs(l.x) - wd, max(-l.y, l.y - 12.0));
    paint(LINE, body - 0.03);
    paint(tone(mod(l.y, 3.0) < 1.5 ? vec3(0.94, 0.90, 0.86) : vec3(0.80, 0.16, 0.14)) * (1.0 - 0.3 * sat(-l.x / wd)), body);
    inked(vec3(0.24, 0.18, 0.30), sdBox(l - vec2(0.0, 12.15), vec2(wd * 1.25, 0.15), 0.03));
    inked(vec3(1.0, 0.82, 0.40), sdBox(l - vec2(0.0, 12.8), vec2(wd * 0.75, 0.5), 0.05));
    inked(vec3(0.80, 0.16, 0.14), max(sdEll(l - vec2(0.0, 13.3), vec2(wd * 0.95, 0.7)), 13.3 - l.y));
    float dw = min(0.42, wd * 0.6);
    inked(vec3(0.38, 0.22, 0.16), sdBox(l - vec2(0.0, 0.85), vec2(dw, 0.85), 0.15));
    inked(vec3(1.0, 0.78, 0.25), length(l - vec2(dw * 0.4, 0.85)) - 0.08);
    // the edge of the shadow, across the tower
    paint(vec3(1.0, 0.93, 0.55), max(abs(l.y - edge) - 0.035, abs(l.x) - wd));

    // night comes on, and the lamp begins to turn
    float lit = ease(26.2, 26.8, t);
    if (lit > 0.0) {
        vec2 r = l - vec2(0.0, 12.8);
        float turn = 0.55 * sin((t - 26.2) * 1.9) - 0.45;
        float off = abs(atan(r.y, r.x) - turn);
        gC += vec3(1.0, 0.85, 0.45) * lit * (0.45 * exp(-off * off * 90.0) * exp(-length(r) * 0.07) + 0.7 * exp(-length(r) * 1.6));
    }

    // people still on their way, far down the beach
    for (int i = 0; i < 4; i++) {
        float fi = float(i);
        float x = 0.62 - fract(fi * 0.27 + t * 0.022) * 0.55 - 0.02 * fi;
        vec2 q = (uv - vec2(x, shore - 0.035 - 0.018 * fi)) / 0.075;
        float save = gPx; gPx = px / 0.075;
        float wl = gLit; gLit = 0.0;
        if (abs(q.x) < 1.0 && q.y > -0.2 && q.y < 2.2) {
            Body b = standing(vec2(0.0), 1.0, vec3(0.5, 0.2 + 0.15 * fi, 0.6), vec3(0.2, 0.18, 0.3), vec3(0.1, 0.05, 0.05), 0.0, 0.0, t * 11.0 + fi);
            person(q, b, -1.0, 0.0, 0.0);
        }
        gPx = save; gLit = wl;
    }

    // somebody tries the lighthouse's door, rattles it, and comes back
    float go = ease(4.4, 5.8, t), back = ease(7.3, 8.6, t);
    if (go > 0.0 && tier(1, t) < 0.6) {
        float door = -0.425 / s + 0.55;
        float x = mix(mix(4.0, door, go), 0.75, back) + 0.06 * sin(t * 28.0) * step(5.8, t) * step(t, 7.2);
        Body b = standing(vec2(x, 0.0), 0.95, vec3(0.95, 0.85, 0.25), vec3(0.25, 0.3, 0.5), vec3(0.6, 0.3, 0.1), 0.0, 0.0, (go + back) * 19.0);
        if (go >= 1.0 && back <= 0.0) { b.handR = b.chest + vec2(-0.45, -0.25); b.handL = b.chest + vec2(-0.42, -0.35); }
        person(p, b, back > 0.0 ? 1.0 : -1.0, 0.0, 0.0);
    }

    // shadows on the sand, then the people
    gC *= 1.0 - 0.4 * sat(1.0 - sdEll(p - vec2(0.2, 0.0), vec2(1.2 + 1.3 * tier(1, t), 0.10)) / 0.08);
    rows(p, t);
    family(p, t);
    granny(p, t);
    c = gC;
    c *= 1.0 - 0.22 * dot(uv * vec2(0.9, 0.35), uv * vec2(0.9, 0.35));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
