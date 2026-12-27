// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V146: Two porters and a sleeping hippo. Flat cut-outs from distance functions, in world units: the ground is
// `y = 0`, the plank's underside `TOP`, and the plank runs from about 0 to 5.5. `story` maps the film's clock to
// the times everything below is written in.
// The turns come from Coulomb friction:
// the porter farther from the balance point `C` carries less and slides until its distance from `C` is 0.65 of
// the other's, then the other one slides (`KEYS`). A porter's squash is the share of the load on their head.

const float TOP = 3.4, C = 2.3, TAU = 6.28318;
const vec3 LINE = vec3(0.17, 0.09, 0.14), SKIN = vec3(0.96, 0.68, 0.50), CREAM = vec3(0.98, 0.95, 0.87);
const vec3 RED = vec3(0.86, 0.22, 0.17), BLUE = vec3(0.12, 0.40, 0.74);

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(float x) { return fract(sin(x * 91.7) * 43758.5); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n = i.x + i.y * 57.0;
    return mix(mix(hash(n), hash(n + 1.0), f.x), mix(hash(n + 57.0), hash(n + 58.0), f.x), f.y);
}
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float limb(vec2 p, vec2 a, vec2 b, float r1, float r2) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(r1, r2, h);
}
mat2 rot(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }

float gPx;
vec3 gC;
void paint(vec3 ink, float d) { gC = mix(gC, ink, sat(0.5 - d / gPx)); }
/** A shape with a thin dark edge. */
float gLine = 0.022;
void inked(vec3 ink, float d) { paint(mix(ink, LINE, 0.7), d - gLine); paint(ink, d + 0.008); }
vec2 joint(vec2 a, vec2 b, float len, float s) {
    vec2 m = 0.5 * (a + b), d = b - a;
    float l = max(length(d), 1e-4);
    return m + s * vec2(-d.y, d.x) / l * sqrt(max(len * len - 0.25 * l * l, 0.0));
}

// ---------------------------------------------------------------- who is where

/** The story time shown at film second `t`: the pointing and the hippo's roll run faster, the broom slower. */
float story(float t) {
    if (t < 2.2) return t;
    if (t < 3.0) return 2.2 + (t - 2.2) * 2.25;
    if (t < 19.2) return t + 1.0;
    if (t < 20.7) return 20.2 + (t - 19.2) * 1.33333;
    if (t < 23.9) return 22.2 + (t - 20.7) * 0.8125;
    return t + 0.9;
}

/** One slide: when, until when, from where, to where. */
float slide(float x, float t, float a, float b, float to) { return mix(x, to, ease(a, b, t)); }
/** How far both step when the hippo rolls, and how far they march off at the end. */
float together(float t) { return -0.35 * ease(20.8, 21.5, t) + 1.15 * max(t - 24.8, 0.0) * ease(24.8, 25.8, t); }
/** Red stands under the hippo's end. */
float redX(float t) {
    float x = 0.2;
    x = slide(x, t, 11.7, 13.9, C - 0.88);
    x = slide(x, t, 16.2, 17.0, C - 0.64);
    return x + together(t);
}
/** Blue starts at the far, light end. */
float blueX(float t) {
    float x = 5.3;
    x = slide(x, t, 4.5, 10.6, C + 1.35);
    x = slide(x, t, 14.8, 15.8, C + 0.64);
    return x + together(t);
}
/** 1 while the porter pushes and cannot move. */
float redStuck(float t) { return ease(4.2, 4.5, t) * (1.0 - ease(10.8, 11.1, t)) + ease(14.6, 14.9, t) * (1.0 - ease(15.7, 16.0, t)); }
float blueStuck(float t) { return ease(11.5, 11.8, t) * (1.0 - ease(13.9, 14.2, t)) + ease(16.1, 16.3, t) * (1.0 - ease(16.9, 17.1, t)); }
float walking(float a, float b, float t) { return ease(a, a + 0.25, t) * (1.0 - ease(b - 0.25, b, t)); }
float redWalks(float t) { return walking(11.7, 13.9, t) + walking(16.2, 17.0, t) + walking(20.8, 21.5, t) + ease(24.8, 25.4, t); }
float blueWalks(float t) { return walking(4.5, 10.6, t) + walking(14.8, 15.8, t) + walking(20.8, 21.5, t) + ease(24.8, 25.4, t); }

// ---------------------------------------------------------------- the porters

struct Porter { float x, dir, load, stuck, walk, angry, point; vec3 coat; float who; };

void eye(vec2 p, vec2 look, float open, float r) {
    if (open < 0.2) { paint(LINE, max(abs(p.y) - 0.015, abs(p.x) - r)); return; }
    inked(vec3(1.0), sdEll(p, vec2(r, r * 1.15 * open)));
    paint(LINE, max(length(p - look * r * 0.4) - r * 0.55, sdEll(p, vec2(r, r * 1.15 * open))));
    paint(vec3(1.0), length(p - look * r * 0.4 - vec2(-0.02, 0.025)) - r * 0.18);
}

void porter(vec2 p, Porter g, float t) {
    float X = g.x;
    if (abs(p.x - X) > 2.4 || p.y > TOP + 0.4) return;
    // contact shadow
    gC *= 1.0 - 0.35 * sat(1.0 - sdEll(p - vec2(X, 0.0), vec2(1.0, 0.14)) * 6.0);
    // local coordinates: `+x` is where the porter wants to go
    vec2 q = vec2((p.x - X) * g.dir, p.y);
    float s = sat(g.load), st = g.stuck;
    float shake = st * 0.025 * sin(t * 47.0 + g.who);
    float phase = (g.x * g.dir) * 4.2;
    vec3 trouser = mix(g.coat, LINE, 0.55);
    // the head stays where the plank pins it; the body leans after what it wants
    float rx = 0.46 * (1.0 + 0.22 * s), ry = 0.50 * (1.0 - 0.24 * s);
    float capH = 0.26 * (1.0 - 0.55 * s);
    vec2 head = vec2(shake, TOP - capH - ry * 0.85);
    vec2 chest = vec2(head.x - 0.05 + 0.10 * st, head.y - ry - 0.12);
    vec2 hip = vec2(-0.12 - 0.05 * s - 0.30 * st + shake, 1.30 - 0.22 * s - 0.12 * st + 0.06 * abs(sin(phase)) * g.walk);
    vec2 foot[2];
    for (int i = 0; i < 2; i++) {
        float side = i == 0 ? -1.0 : 1.0;
        float a = phase + float(i) * 3.14159;
        vec2 stand = vec2(side * (0.28 + 0.14 * s), 0.11);
        vec2 stride = vec2(0.48 * sin(a), 0.11 + 0.28 * max(cos(a), 0.0));
        float b = t * 19.0 + float(i) * 3.14159;
        vec2 spin = vec2(-0.75 + 0.50 * sin(b), 0.30 + 0.24 * cos(b));
        foot[i] = mix(mix(stand, stride, sat(g.walk)), spin, st);
    }
    // dust from spinning feet
    if (st > 0.05) for (int i = 0; i < 6; i++) {
        float a = fract(t * 2.2 + float(i) / 6.0);
        vec2 c = vec2(-0.85 - 1.0 * a, 0.14 + 0.55 * a * hash(float(i)) + 0.05);
        gC = mix(gC, vec3(0.99, 0.90, 0.76), st * sat(1.3 - 1.3 * a) * sat(0.5 - (length(q - c) - 0.15 - 0.30 * a) / (gPx * 3.0)));
    }
    // far arm: pulls at the plank when stuck, else holds it steady
    vec2 sh = chest + vec2(0.0, -0.12);
    vec2 farHand = mix(vec2(-0.62, TOP + 0.04), vec2(0.62, TOP + 0.04), st);
    vec2 e = joint(sh, farHand, 0.66, 1.0 - 2.0 * st);
    inked(g.coat * 0.72, min(limb(q, sh, e, 0.17, 0.13), limb(q, e, farHand, 0.13, 0.10)));
    for (int i = 0; i < 2; i++) {
        vec2 k = joint(hip, foot[i], 0.66, 1.0);
        float shade = i == 0 ? 0.78 : 1.0;
        inked(trouser * shade, min(limb(q, hip, k, 0.22, 0.17), limb(q, k, foot[i], 0.17, 0.12)));
        inked(vec3(0.36, 0.22, 0.16) * shade, sdEll(q - foot[i] - vec2(0.12, -0.01), vec2(0.27, 0.13)));
    }
    inked(g.coat, limb(q, hip + vec2(0.0, 0.08), chest, 0.36, 0.40));
    paint(CREAM * 0.95, max(limb(q, hip + vec2(0.0, 0.08), chest, 0.33, 0.37), abs(q.y - mix(hip.y, chest.y, 0.45)) - 0.05));
    inked(vec3(0.42, 0.26, 0.16), max(limb(q, hip + vec2(0.0, 0.05), chest, 0.37, 0.41), abs(q.y - hip.y - 0.12) - 0.075));
    inked(SKIN * 0.9, limb(q, chest, head + vec2(0.0, -0.2), 0.17, 0.19));
    // head
    vec2 h = q - head;
    float flush_ = st * 0.55 + g.angry * 0.25;
    vec3 skin = mix(SKIN, vec3(0.93, 0.33, 0.26), flush_);
    inked(skin, sdEll(h, vec2(rx, ry)));
    vec3 hair = g.who < 0.5 ? vec3(0.66, 0.64, 0.66) : vec3(0.93, 0.55, 0.16);
    if (g.who > 0.5) inked(hair, max(sdEll(h - vec2(-0.06, 0.02), vec2(rx * 1.04, ry * 1.02)), max(h.x + 0.14 + 0.25 * h.y, -h.y - 0.12)));
    else paint(vec3(1.0, 0.86, 0.72), sdEll(h - vec2(-0.20, 0.22), vec2(0.11, 0.06)));
    inked(skin * 0.94, sdEll(h - vec2(-0.14, -0.06), vec2(0.09, 0.12)));
    // the porter's pad, a flat round cushion of sacking between head and plank
    float cy = ry * 0.85 + capH * 0.5;
    float pad = sdBox(h - vec2(-0.02, cy), vec2(rx * 0.86 + 0.08 * s, capH * 0.55 + 0.02), capH * 0.5);
    inked(CREAM * vec3(0.98, 0.94, 0.82), pad);
    paint(g.coat, max(pad, abs(h.y - cy) - 0.028));
    float blink = step(0.035, fract(t * 0.31 + g.who * 0.43 + 0.2));
    float open = mix(1.0, 0.0, step(0.5, st) * step(0.55, fract(t * 1.3))) * blink;
    vec2 look = vec2(0.8, -0.1);
    eye(h - vec2(0.10, 0.04), look, open, 0.085);
    eye(h - vec2(0.33, 0.04), look, open, 0.075);
    float frown = max(st, g.angry);
    paint(hair * 0.7, limb(h, vec2(0.00, 0.19 + 0.02 * frown), vec2(0.18, 0.19 - 0.07 * frown), 0.028, 0.024));
    paint(hair * 0.7, limb(h, vec2(0.27, 0.18 - 0.07 * frown), vec2(0.42, 0.18 + 0.02 * frown), 0.022, 0.026));
    inked(mix(skin, vec3(0.9, 0.4, 0.3), 0.3), sdEll(h - vec2(rx * 0.96, -0.09), vec2(0.13, 0.10)));
    // Red's gray beard
    if (g.who < 0.5) inked(hair, max(sdEll(h - vec2(0.07, -0.25), vec2(rx * 0.86, ry * 0.68)), h.y + 0.17 - 0.12 * h.x));
    vec2 m = h - vec2(0.24, -0.27 + 0.04 * s);
    if (st > 0.5) {
        inked(CREAM, sdBox(m, vec2(0.15, 0.07), 0.05));
        paint(LINE, max(sdBox(m, vec2(0.14, 0.06), 0.04), min(abs(m.y) - 0.008, abs(mod(m.x, 0.08) - 0.04) - 0.006)));
    } else if (g.angry > 0.5) inked(vec3(0.45, 0.08, 0.10), sdEll(m, vec2(0.10, 0.04 + 0.05 * abs(sin(t * 11.0 + g.who * 2.0)))));
    else paint(LINE, max(abs(length(m - vec2(0.0, -0.10)) - 0.11) - 0.016, max(0.05 - m.y, abs(m.x) - 0.11)));
    if (g.who > 0.5) for (int i = 0; i < 3; i++) paint(skin * 0.6, length(h - vec2(0.03 + 0.07 * float(i), -0.13 - 0.035 * float(i % 2))) - 0.017);
    // sweat
    if (st > 0.1) for (int i = 0; i < 2; i++) {
        float a = fract(t * 1.7 + float(i) * 0.5);
        vec2 c = head + vec2(-0.55 - 0.4 * a - 0.15 * float(i), 0.15 + 0.3 * a - a * a * 0.9);
        inked(vec3(0.62, 0.85, 0.97), limb(q, c, c + vec2(0.07, 0.07), 0.075 * st * (1.0 - a * 0.6), 0.01));
    }
    // near arm
    vec2 rest = vec2(0.14 + 0.42 * sin(phase) * sat(g.walk), 1.30 + 0.12 * s);
    vec2 pull = vec2(0.84, TOP + 0.04);
    vec2 aim = vec2(1.55, 2.55);
    // fists on the hips when angry
    rest = mix(rest, vec2(0.02, 1.55), g.angry * (1.0 - sat(g.walk)));
    vec2 hand = mix(mix(rest, pull, st), aim, g.point);
    e = joint(sh, hand, 0.55 + 0.19 * max(st, g.point), -1.0);
    inked(g.coat, min(limb(q, sh, e, 0.19, 0.14), limb(q, e, hand, 0.14, 0.11)));
    inked(skin, length(q - hand) - 0.135);
    inked(skin, limb(q, hand + vec2(-0.02, 0.09), hand + vec2(0.08, 0.10), 0.055, 0.05));
    paint(skin * 0.7, limb(q, hand + vec2(0.02, -0.01), hand + vec2(0.11, 0.0), 0.012, 0.012));
    if (g.point > 0.3) inked(skin, limb(q, hand, hand + vec2(0.30, 0.03), 0.065, 0.05));
}

// ---------------------------------------------------------------- the plank and the hippo

void plank(vec2 p, float x0, float bob) {
    vec2 q = p - vec2(x0 + 2.75, TOP + 0.19 + bob);
    float d = sdBox(q, vec2(2.9, 0.19), 0.06);
    vec3 wood = vec3(0.80, 0.55, 0.30) * (0.92 + 0.14 * noise(vec2(q.x * 0.7, q.y * 22.0)));
    inked(wood, d);
    paint(vec3(0.93, 0.72, 0.45), max(d, abs(q.y - 0.13) - 0.035));
    paint(wood * 0.6, max(d, min(length(q - vec2(-0.8, -0.02)) - 0.06, length(q - vec2(1.6, 0.01)) - 0.045)));
    paint(LINE, min(length(q - vec2(-2.72, 0.0)) - 0.035, length(q - vec2(2.72, 0.0)) - 0.035));
}

void hippoBody(vec2 q, float roll, float peek, float t);

/** The hippo asleep on the plank's near end; `roll` heaves it over and down, `peek` opens one eye. */
void hippo(vec2 p, float x0, float roll, float peek, float bob, float t) {
    vec2 q = (p - vec2(x0 + 1.75, TOP + 0.38 + bob)) / 1.16;
    float px = gPx;
    gPx /= 1.16;
    hippoBody(q, roll, peek, t);
    gPx = px;
}

void hippoBody(vec2 q, float roll, float peek, float t) {
    if (abs(q.x) > 3.2 || q.y < -1.0 || q.y > 3.8) return;
    float heave = sin(3.14159 * roll);
    q.y -= 0.28 * heave;
    q = rot(-0.16 * sin(TAU * roll)) * (q - vec2(0.0, 0.9)) + vec2(0.0, 0.9);
    float br = sin(t * 2.6);
    vec3 hide = vec3(0.66, 0.48, 0.62), dark = hide * 0.8, belly = vec3(0.86, 0.66, 0.70);
    // far legs and tail
    inked(dark, limb(q, vec2(-1.3, 0.8), vec2(-1.85, 0.95 + 0.3 * heave + 0.06 * br), 0.12, 0.05));
    inked(dark, limb(q, vec2(-0.3, 0.5), vec2(-0.2, 0.2), 0.3, 0.26));
    float body = sdEll(q - vec2(-0.30, 0.82 + 0.02 * br), vec2(1.42, 0.86 + 0.045 * br));
    inked(hide, body);
    paint(belly, max(body + 0.06, sdEll(q - vec2(-0.15, 0.25), vec2(1.05, 0.55))));
    // hind leg kicks up in the roll
    vec2 hf = vec2(-1.35 - 0.2 * heave, 0.22 + 0.9 * heave);
    inked(hide, limb(q, vec2(-1.0, 0.65), hf, 0.40, 0.27));
    for (int i = 0; i < 3; i++) inked(CREAM, sdEll(q - hf - vec2(-0.14 + 0.14 * float(i), -0.18), vec2(0.06, 0.05)));
    // head, chin on the plank
    vec2 h = q - vec2(1.05, 0.78 + 0.035 * br);
    float tw = 0.3 * sin(t * 9.0) * step(0.86, fract(t * 0.37));
    inked(dark, limb(h, vec2(-0.30, 0.45), vec2(-0.42, 0.78 + 0.1 * tw), 0.13, 0.10));
    float skull = sdEll(h - vec2(-0.05, 0.05), vec2(0.66, 0.60));
    float snout = sdEll(h - vec2(0.55, -0.30), vec2(0.72, 0.42 + 0.02 * br));
    inked(hide, min(skull, snout));
    paint(belly, max(snout + 0.07, h.y + 0.28));
    for (int i = 0; i < 2; i++) {
        vec2 n = h - vec2(0.72 + 0.34 * float(i), -0.02 - 0.05 * float(i));
        inked(hide, sdEll(n, vec2(0.16, 0.12)));
        paint(LINE, sdEll(n - vec2(0.01, 0.01), vec2(0.06, 0.045 + 0.012 * br)));
    }
    paint(LINE, max(abs(length(h - vec2(0.62, 0.12)) - 0.64) - 0.016, max(h.y + 0.34, abs(h.x - 0.62) - 0.45)));
    inked(CREAM, sdBox(h - vec2(0.92, -0.55), vec2(0.055, 0.075), 0.03));
    for (int i = 0; i < 2; i++) {
        vec2 c = h - vec2(0.02 + 0.40 * float(i), 0.20 - 0.02 * float(i));
        if (i == 1 && peek > 0.3) eye(c, vec2(0.6, -0.8), peek, 0.11);
        else paint(LINE, max(abs(length(c - vec2(0.0, 0.08)) - 0.13) - 0.022, c.y - 0.02));
    }
    inked(hide, limb(h, vec2(-0.05, 0.52), vec2(0.0, 0.84 - 0.1 * tw), 0.15, 0.11));
    paint(belly, limb(h, vec2(-0.04, 0.60), vec2(-0.01, 0.80 - 0.1 * tw), 0.06, 0.045));
    // the nightcap, its tail hanging behind with a bobble that swings
    vec3 lemon = vec3(1.0, 0.85, 0.22);
    float sw = 0.10 * sin(t * 2.6 - 1.2) + 0.5 * heave;
    vec2 a = vec2(-0.28, 0.58), b = vec2(-0.75, 0.98), c = vec2(-1.22 - 0.2 * sw, 0.42 + sw);
    float cap = min(limb(h, a, b, 0.30, 0.17), limb(h, b, c, 0.17, 0.06));
    inked(lemon, cap);
    paint(CREAM, max(cap, abs(mod(h.x - 0.6 * h.y, 0.26) - 0.13) - 0.05));
    inked(CREAM, length(h - c) - 0.15);
    // near fore leg, folded under the chin
    inked(hide, limb(q, vec2(0.45, 0.45), vec2(1.00, 0.17), 0.28, 0.19));
    for (int i = 0; i < 3; i++) inked(CREAM, sdEll(q - vec2(1.12, 0.04 + 0.11 * float(i)), vec2(0.05, 0.045)));
    // a snore bubble, growing and popping at the near nostril
    float cyc = fract(t * 0.42 + 0.35);
    vec2 n = h - vec2(1.10, -0.07);
    float r = 0.07 + 0.36 * ease(0.0, 0.85, cyc);
    if (roll <= 0.0 && peek < 0.3) {
        if (cyc < 0.86) {
            float d = length(n - vec2(r * 0.8, r * 0.3)) - r;
            gC = mix(gC, vec3(0.80, 0.93, 1.0), 0.55 * sat(0.5 - d / gPx));
            paint(CREAM, abs(d) - 0.014);
            paint(vec3(1.0), length(n - vec2(r * 0.55, r * 0.7)) - r * 0.16);
        } else for (int i = 0; i < 7; i++) {
            float an = TAU * float(i) / 7.0, u = (cyc - 0.86) / 0.14;
            vec2 d0 = vec2(cos(an), sin(an)), at = vec2(r * 0.8, r * 0.3);
            paint(CREAM, limb(n, at + d0 * (r + 0.2 * u), at + d0 * (r + 0.2 * u + 0.12 * (1.0 - u)), 0.022, 0.012));
        }
    }
}

// ---------------------------------------------------------------- the street

void street(vec2 p, vec2 cam, float t) {
    gC = mix(vec3(1.0, 0.80, 0.60), vec3(0.55, 0.70, 0.86), ease(1.0, 13.0, p.y));
    gC += vec3(0.30, 0.20, 0.05) * exp(-length(p - cam - vec2(-4.0, 5.0)) * 0.45);
    for (int i = 0; i < 5; i++) {
        vec2 c = p - vec2(mod(float(i) * 4.7 + t * (0.10 + 0.03 * float(i)), 22.0) - 6.0, 8.6 + 2.3 * hash(float(i) + 3.0));
        float d = min(min(length(c) - 0.55, length(c - vec2(0.6, -0.12)) - 0.4), length(c + vec2(0.6, 0.15)) - 0.36);
        paint(vec3(1.0, 0.93, 0.85), max(d, -c.y - 0.3));
    }
    // a bird crossing
    vec2 b = p - vec2(mod(t * 1.9 + 8.5, 24.0) - 5.0, 8.0 + 0.2 * sin(t * 3.0));
    float flap = 0.14 * sin(t * 12.0);
    paint(LINE, min(limb(b, vec2(0), vec2(-0.3, 0.08 + flap), 0.045, 0.01), limb(b, vec2(0), vec2(0.3, 0.08 + flap), 0.045, 0.01)));
    // houses, hazy with distance
    float cell = floor((p.x + 7.0) / 3.3);
    vec2 h = vec2(mod(p.x + 7.0, 3.3) - 1.65, p.y);
    float k = hash(cell + 20.0), tall = 3.6 + 2.2 * hash(cell + 5.0);
    vec3 wall = k < 0.33 ? vec3(0.83, 0.47, 0.36) : k < 0.66 ? vec3(0.55, 0.66, 0.55) : vec3(0.93, 0.74, 0.52);
    vec3 haze = vec3(0.98, 0.79, 0.64);
    float roof = max(abs(h.x) * 0.62 + (h.y - tall - 1.05), tall - h.y);
    paint(mix(vec3(0.50, 0.24, 0.24), haze, 0.32), roof);
    paint(mix(wall, haze, 0.30), sdBox(h - vec2(0.0, tall * 0.5), vec2(1.56, tall * 0.5), 0.02));
    for (int i = 0; i < 4; i++) {
        vec2 w = h - vec2(i % 2 == 0 ? -0.68 : 0.68, i < 2 ? tall - 0.85 : tall - 2.3);
        paint(mix(CREAM, haze, 0.3), sdBox(w, vec2(0.40, 0.50), 0.06));
        paint(mix(vec3(0.38, 0.36, 0.52), haze, 0.25), sdBox(w, vec2(0.31, 0.41), 0.04));
        paint(mix(CREAM, haze, 0.3), min(sdBox(w, vec2(0.035, 0.41), 0.0), sdBox(w, vec2(0.31, 0.03), 0.0)));
    }
    paint(mix(vec3(0.42, 0.25, 0.20), haze, 0.25), sdBox(h - vec2(0.0, 0.85), vec2(0.45, 0.85), 0.3));
    // the lamp post: the one thing that never moves or changes
    vec2 l = p - vec2(6.75, 0.0);
    inked(vec3(0.24, 0.30, 0.36), min(limb(l, vec2(0), vec2(0, 7.0), 0.11, 0.08), sdBox(l - vec2(0.0, 0.25), vec2(0.24, 0.25), 0.06)));
    inked(vec3(1.0, 0.88, 0.50), sdBox(l - vec2(0.0, 7.4), vec2(0.30, 0.40), 0.1));
    inked(vec3(0.24, 0.30, 0.36), sdBox(l - vec2(0.0, 7.88), vec2(0.45, 0.09), 0.05));
    // cobbles
    if (p.y < 0.05) {
        float depth = -p.y;
        float row = floor(sqrt(depth * 9.0));
        float u = p.x * (2.4 - 0.12 * row) + row * 0.5;
        vec2 c = vec2(fract(u) - 0.5, fract(sqrt(depth * 9.0)) - 0.5);
        vec3 stone = vec3(0.62, 0.48, 0.48) * (0.86 + 0.24 * hash(floor(u) + row * 31.0)) * (1.0 - 0.05 * row);
        gC = mix(vec3(0.40, 0.28, 0.32), stone, sat(0.5 - sdBox(c, vec2(0.45, 0.42), 0.3) * 12.0));
        paint(vec3(0.95, 0.80, 0.66), abs(p.y) - 0.07);
    }
}

// ---------------------------------------------------------------- the broom and two fingers

/** A hand from below with its first finger up, the tip at `(x, 0)`; `side` puts the thumb inward. */
void finger(vec2 p, float x, float side) {
    vec2 q = p - vec2(x, 0.0);
    q.x *= side;
    inked(side > 0.0 ? RED : BLUE, limb(q, vec2(-0.45, -3.0), vec2(-1.5, -12.0), 0.62, 0.85));
    inked(SKIN * 0.95, limb(q, vec2(-0.35, -2.1), vec2(-0.55, -3.3), 0.48, 0.55));
    inked(SKIN, sdBox(q - vec2(-0.30, -1.92), vec2(0.55, 0.62), 0.40));
    for (int i = 0; i < 3; i++) inked(SKIN * (1.0 - 0.04 * float(i)), limb(q, vec2(-0.25, -1.55 - 0.36 * float(i)), vec2(-0.90, -1.58 - 0.36 * float(i)), 0.20, 0.19));
    inked(SKIN, limb(q, vec2(0.0, -1.65), vec2(0.0, -0.25), 0.27, 0.21));
    inked(mix(SKIN, CREAM, 0.6), sdEll(q - vec2(0.04, -0.27), vec2(0.11, 0.15)));
    paint(SKIN * 0.72, limb(q, vec2(-0.14, -0.88), vec2(0.14, -0.90), 0.018, 0.018));
    inked(SKIN * 1.02, limb(q, vec2(0.02, -2.25), vec2(-0.55, -1.75), 0.25, 0.19));
}

void broomScene(vec2 p, float t) {
    gC = mix(vec3(0.36, 0.54, 0.52), vec3(0.56, 0.72, 0.66), ease(-7.0, 6.0, p.y));
    gC *= 0.96 + 0.06 * noise(p * 5.0);
    gC += vec3(0.20, 0.13, 0.04) * exp(-length(p - vec2(0.0, 3.0)) * 0.2);
    // the fingers take turns, as the porters did
    float right = 7.8, left = 2.15;
    right = slide(right, t, 22.35, 23.2, 4.05);
    left = slide(left, t, 23.25, 23.7, 2.70);
    right = slide(right, t, 23.75, 24.1, 3.72);
    left = slide(left, t, 24.15, 24.4, 2.95);
    float tip = 0.012 * sin(t * 13.0) * (1.0 - ease(24.3, 24.5, t));
    vec2 q = rot(tip) * (p - vec2(3.33, 0.0)) + vec2(3.33, 0.0);
    finger(p, left, 1.0);
    finger(p, right, -1.0);
    // the stick, and at its heavy end the head with its straw
    inked(vec3(0.82, 0.58, 0.30), limb(q, vec2(1.6, 0.20), vec2(10.0, 0.20), 0.20, 0.20));
    paint(vec3(0.95, 0.76, 0.48), limb(q, vec2(1.8, 0.28), vec2(9.9, 0.28), 0.04, 0.04));
    vec2 b = q - vec2(1.7, 0.20);
    float len = -b.x;
    float spread = 0.42 + 0.95 * sat(len / 2.6);
    float ragged = 2.55 + 0.28 * hash(floor(b.y / spread * 11.0));
    float straw = max(max(-len, len - ragged), abs(b.y) - spread);
    vec3 yellow = vec3(0.94, 0.72, 0.24) * (0.82 + 0.3 * hash(floor(b.y / spread * 17.0) + 2.0));
    inked(yellow, straw);
    paint(vec3(0.55, 0.38, 0.10), max(straw, abs(fract(b.y / spread * 6.0) - 0.5) - 0.06));
    inked(RED * 0.9, sdBox(b - vec2(-0.20, 0.0), vec2(0.30, 0.52), 0.12));
    paint(CREAM, min(sdBox(b - vec2(-0.10, 0.0), vec2(0.04, 0.50), 0.0), sdBox(b - vec2(-0.32, 0.0), vec2(0.04, 0.52), 0.0)));
}

// ---------------------------------------------------------------- the camera and the frame

/** `(center x, center y, width seen)`; cuts are hard, and each shot drifts. */
vec3 camera(float t) {
    vec3 wide = vec3(2.9, 4.6, 8.4);
    if (t < 3.9) return mix(vec3(1.45, 3.9, 4.7 + 0.3 * t), wide, ease(0.7, 1.7, t));
    if (t < 6.2) return wide;
    if (t < 8.4) return mix(vec3(0.6, 2.7, 5.0), vec3(0.5, 2.7, 4.4), (t - 6.2) / 2.2);
    if (t < 10.6) return wide;
    if (t < 11.6) return vec3(mix(vec2(2.2, 3.5), vec2(2.15, 3.5), t - 10.6), 7.0);
    if (t < 14.6) return mix(vec3(2.4, 3.4, 6.6), vec3(2.4, 3.4, 6.0), (t - 11.6) / 3.0);
    if (t < 17.1) return mix(vec3(2.4, 3.1, 5.4), vec3(2.35, 3.0, 4.6), (t - 14.6) / 2.5);
    if (t < 18.7) return vec3(2.3, 2.75, mix(3.5, 3.2, (t - 17.1) / 1.6));
    if (t < 24.8) return mix(wide, vec3(2.7, 4.55, 8.4), ease(18.7, 21.8, t));
    return vec3(2.7 + together(t) - together(24.8), 4.5, mix(8.6, 10.0, (t - 24.8) / 5.2));
}

void mainImage(out vec4 color, in vec2 frag) {
    float t = story(iTime);
    vec2 uv = (frag - 0.5 * iResolution.xy) / iResolution.x;
    if (t >= 22.2 && t < 24.8) {
        float w = mix(10.4, 8.6, ease(22.2, 24.8, t));
        vec2 p = vec2(mix(3.9, 3.0, ease(22.5, 24.5, t)), -0.9) + uv * w;
        gPx = w / iResolution.x * 1.3;
        broomScene(p, t);
    } else {
        vec3 cam = camera(t);
        vec2 p = cam.xy + uv * cam.z;
        gPx = cam.z / iResolution.x * 1.3;
        street(p, cam.xy, t);
        float xr = redX(t), xb = blueX(t);
        float moved = together(t);
        float hx = moved;
        // each one carries what the other's distance from the balance point leaves them
        float c = C + moved;
        float loadRed = sat((xb - c) / max(xb - xr, 0.1));
        float roll = sat((t - 20.2) / 1.1);
        float thump = 0.10 * sin(30.0 * t) * exp(-6.0 * max(t - 21.2, 0.0)) * step(21.2, t);
        float march = 0.05 * abs(sin(t * 5.0)) * ease(24.8, 25.4, t);
        float bob = march + thump;
        float point = ease(1.0, 1.35, t) * (1.0 - ease(3.5, 3.9, t));
        float angry = ease(13.0, 13.3, t) * (1.0 - ease(19.0, 19.3, t));
        float peek = ease(26.0, 26.2, t) * (1.0 - ease(27.6, 27.9, t));
        // the share of the load, overdrawn so that the heavier head is seen to be flatter
        float lr = mix(sat(0.5 + 2.0 * (loadRed - 0.5)), 0.55, ease(17.0, 17.4, t));
        porter(p, Porter(xr, 1.0, lr, redStuck(t), sat(redWalks(t)), angry, point, RED, 0.0), t);
        porter(p, Porter(xb, -1.0, 1.0 - lr, blueStuck(t), sat(blueWalks(t)), angry, point, BLUE, 1.0), t);
        hippo(p, hx, roll, peek, bob, t);
        plank(p, hx, bob);
        // the hippo's chin and leg rest over the plank's edge
        // hands that grip or steady the plank show their fingers over it
        for (int i = 0; i < 2; i++) {
            float x = i == 0 ? xr : xb, d = i == 0 ? 1.0 : -1.0;
            float st = i == 0 ? redStuck(t) : blueStuck(t);
            vec3 skin = mix(SKIN, vec3(0.93, 0.33, 0.26), st * 0.55);
            for (int j = 0; j < 2; j++) {
                float at = j == 0 ? mix(-0.62, 0.62, st) : 0.84;
                if (j == 1 && st < 0.5) continue;
                for (int f = 0; f < 3; f++) inked(skin, limb(p, vec2(x + d * at - 0.09 + 0.09 * float(f), TOP + 0.03 + bob), vec2(x + d * at - 0.09 + 0.09 * float(f), TOP + 0.20 + bob), 0.05, 0.042));
            }
        }
    }
    gC *= 1.0 - 0.16 * dot(uv, uv);
    color = vec4(gC, 1.0);
}
