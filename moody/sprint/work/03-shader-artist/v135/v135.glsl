// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V135: step back, and you will see your shoes. Two pictures of one moment: above, what the man sees in the
// glass; below, the street from the side. Both come from one flat mirror. An eye at height EYE and a glass whose
// lower edge is at `glassLow` meet, on the man himself, the heights from 2 * glassLow - EYE up, at any distance,
// so the upper picture is that stretch of him at a fixed size, and only what is behind him changes. In the side
// view the ray turns at the point of the glass halfway between his eye and what it sees. Whoever the glass shows
// behind him stands behind him from the side too, at the same moment. Once the shoes are out, the side view grows
// to fill the picture, so that his face is large when he sees them. Lengths are meters.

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
mat2 rot(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float sdSeg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / max(dot(ba, ba), 1e-6)));
}
void paint(inout vec3 c, vec3 ink, float d, float px) { c = mix(c, ink, sat(0.5 - d / px)); }

const vec3 LINE = vec3(0.09, 0.05, 0.07);
/** An inked shape: its color inside, a line of constant width round it. */
void inked(inout vec3 c, vec3 ink, float d, float px) {
    paint(c, LINE, d - 0.012, px);
    paint(c, ink, d, px);
}

const float EYE = 1.68, TALL = 0.56;
const vec3 SKIN = vec3(0.95, 0.66, 0.50), NAVY = vec3(0.13, 0.19, 0.38), RED = vec3(0.86, 0.10, 0.09);

/** The height of the glass's lower edge: on its nail, then carried down to a stool. */
float glassLow(float t) { return mix(1.34, 0.60, ease(17.0, 19.6, t)); }
/** How far he stands from the glass: six steps back, with a look after each. */
float away(float t) {
    float d = 0.85;
    for (int i = 0; i < 6; i++) {
        float at = 2.4 + 1.45 * float(i);
        d += 0.63 * ease(at, at + 0.65, t);
    }
    return d;
}
float walking(float t) {
    float w = 0.0;
    for (int i = 0; i < 6; i++) {
        float at = 2.4 + 1.45 * float(i);
        w += ease(at, at + 0.1, t) * (1.0 - ease(at + 0.55, at + 0.65, t));
    }
    return w;
}

/** A slipper with a rabbit's face, and a yellow rubber boot: what he went out in. */
void shoes(inout vec3 c, vec2 p, float px, float t, float droop) {
    vec2 b = p - vec2(0.13, 0.0);
    float boot = min(sdBox(b - vec2(-0.01, 0.22), vec2(0.075, 0.20), 0.035), sdEll(b - vec2(0.05, 0.065), vec2(0.13, 0.065)));
    boot = max(boot, -b.y);
    inked(c, vec3(1.0, 0.80, 0.08), boot, px);
    inked(c, vec3(0.30, 0.26, 0.10), max(boot, b.y - 0.028), px);
    paint(c, vec3(1.0, 0.95, 0.6), sdSeg(b, vec2(-0.045, 0.14), vec2(-0.045, 0.36)) - 0.010, px);
    inked(c, vec3(0.86, 0.62, 0.02), sdBox(b - vec2(-0.01, 0.41), vec2(0.085, 0.022), 0.012), px);

    vec2 s = p - vec2(-0.14, 0.0);
    // the ears wag, fall with his face, and spring up again at her poke
    float wag = 0.16 * sin(t * 5.0) * ease(20.0, 20.3, t) * (1.0 - droop) + 0.5 * sin((t - 23.0) * 16.0) * exp(-max(t - 23.0, 0.0) * 2.5) * step(23.0, t);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = rot(k * mix(0.30, 1.85, droop) + wag) * (s - vec2(k * 0.05, 0.13));
        inked(c, vec3(1.0, 0.56, 0.68), sdEll(e - vec2(0.0, 0.085), vec2(0.034, 0.105)), px);
        paint(c, vec3(1.0, 0.82, 0.86), sdEll(e - vec2(0.0, 0.085), vec2(0.015, 0.075)), px);
    }
    inked(c, vec3(1.0, 0.56, 0.68), max(sdEll(s - vec2(0.0, 0.075), vec2(0.135, 0.095)), -s.y), px);
    for (float k = -1.0; k < 2.0; k += 2.0) paint(c, LINE, length(s - vec2(k * 0.045, 0.095)) - 0.015, px);
    paint(c, RED, sdEll(s - vec2(0.0, 0.062), vec2(0.022, 0.015)), px);
    paint(c, LINE, min(sdSeg(s, vec2(-0.03, 0.045), vec2(-0.10, 0.058)), sdSeg(s, vec2(0.03, 0.045), vec2(0.10, 0.058))) - 0.004, px);
}

/** How far his face has fallen: he sees his shoes, until her poke springs everything up again. */
float fallen(float t) { return ease(21.1, 21.5, t) * (1.0 - ease(23.0, 23.15, t)); }

/** Him, facing us, `p` in meters from the floor under him; `turn` swings his features aside for the side view. */
void man(inout vec3 c, vec2 p, float px, float t, float turn) {
    if (abs(p.x) > 0.6 || p.y > 2.2 || p.y < -0.05) return;
    float breathe = 0.006 * sin(t * 2.4);
    // legs: trousers that stop short of what is on his feet
    for (float k = -1.0; k < 2.0; k += 2.0) {
        float leg = sdBox(p - vec2(k * 0.095, 0.66), vec2(0.078, 0.38), 0.03);
        inked(c, vec3(0.30, 0.30, 0.36), leg, px);
        paint(c, vec3(0.45, 0.45, 0.52), max(leg, abs(fract(p.x * 18.0) - 0.5) / 18.0 - 0.004), px);
        inked(c, vec3(0.95, 0.95, 0.92), sdBox(p - vec2(k * 0.095, 0.24), vec2(0.048, 0.07), 0.02), px);
    }
    float tap = 0.025 * max(sin(t * 6.0), 0.0) * ease(20.6, 20.8, t);
    float low = fallen(t), joy = ease(24.3, 24.7, t);
    shoes(c, p - vec2(0.0, p.x < 0.0 ? tap * step(24.3, t) : 0.0), px, t, low);
    p.y -= breathe;
    float wide = mix(0.19, 0.27, sat((p.y - 1.02) / 0.34));
    float coat = max(sdBox(p - vec2(0.0, 1.25), vec2(wide, 0.24), 0.09), 1.03 - p.y);
    // arms akimbo, thumbs hooked in his belt
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 sh = vec2(k * 0.23, 1.40), el = vec2(k * 0.37, 1.22), hand = vec2(k * 0.22, 1.09);
        inked(c, NAVY * 0.85, min(sdSeg(p, sh, el), sdSeg(p, el, hand)) - 0.055, px);
    }
    inked(c, NAVY, coat, px);
    float vee = max(abs(p.x) - (p.y - 1.14) * 0.34, p.y - 1.50);
    paint(c, vec3(0.97, 0.96, 0.92), vee, px);
    float tie = min(sdBox(p - vec2(0.0, 1.475), vec2(0.028, 0.022), 0.01),
                    max(abs(p.x) - 0.020 - 0.022 * sat((1.45 - p.y) * 4.0), max(p.y - 1.455, 1.11 - p.y + abs(p.x))));
    inked(c, RED, tie, px);
    paint(c, vec3(1.0, 0.85, 0.3), min(length(p - vec2(0.055, 1.17)) - 0.014, length(p - vec2(0.055, 1.11)) - 0.014), px);
    inked(c, vec3(0.45, 0.22, 0.08), sdBox(p - vec2(0.0, 1.045), vec2(0.20, 0.032), 0.01), px);
    inked(c, vec3(1.0, 0.82, 0.22), sdBox(p - vec2(0.0, 1.045), vec2(0.045, 0.030), 0.008), px);
    paint(c, vec3(0.45, 0.22, 0.08), sdBox(p - vec2(0.0, 1.045), vec2(0.024, 0.012), 0.004), px);
    // the hands over the belt: a mitt, and the thumb tucked behind the leather
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 h = vec2((p.x - k * 0.20) * k, p.y - 1.075 - 0.006 * max(sin(t * 8.0 + k), 0.0) * (1.0 - step(2.4, t)));
        inked(c, SKIN, min(sdEll(rot(-0.5) * h, vec2(0.052, 0.040)), sdSeg(h, vec2(-0.02, -0.01), vec2(-0.06, -0.035)) - 0.018), px);
        paint(c, LINE, min(sdSeg(h, vec2(-0.030, -0.028), vec2(0.006, -0.012)), sdSeg(h, vec2(-0.012, -0.042), vec2(0.022, -0.022))) - 0.004, px);
    }

    // the head: tipped to admire, then craned to look down
    float peer = max(ease(3.2, 3.8, t) * (1.0 - ease(19.8, 20.2, t)), ease(20.7, 21.1, t) * (1.0 - joy));
    vec2 q = p - vec2(turn * 0.02, 1.68 - 0.035 * peer);
    q = rot(0.07 * sin(t * 2.0) * (1.0 - peer)) * q;
    inked(c, SKIN, sdBox(p - vec2(0.0, 1.53), vec2(0.055, 0.04), 0.02), px);
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, SKIN, sdEll(q - vec2(k * 0.155, -0.01), vec2(0.032, 0.045)), px);
    inked(c, SKIN, sdEll(q, vec2(0.155, 0.165)), px);
    q.x -= turn * 0.05;
    float smug = (1.0 - ease(2.6, 2.9, t)) * ease(0.7, 0.9, t);
    float wonder = ease(9.0, 9.6, t) * (1.0 - ease(17.6, 18.0, t));
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = q - vec2(k * 0.062, 0.015);
        if (smug > 0.5 || joy > 0.5) paint(c, LINE, max(abs(length(e + vec2(0.0, 0.012)) - 0.030) - 0.007, -e.y), px);
        else {
            inked(c, vec3(1.0), sdEll(e, vec2(0.031, 0.034) * (1.0 + 0.3 * low)), px);
            paint(c, LINE, length(e - vec2(turn * 0.012, -0.018 * peer)) - mix(0.016, 0.012, low), px);
        }
        float lift = 0.022 * wonder * (k > 0.0 ? 1.0 : 0.3) + 0.045 * low + 0.02 * joy;
        paint(c, LINE, sdSeg(e, vec2(-0.030, 0.052 + lift), vec2(0.030, 0.052 + lift + 0.008 * k * peer)) - 0.010, px);
    }
    float twitch = 0.008 * sin(t * 7.0) * step(0.6, noise(vec2(t * 1.3, 2.0)));
    float tilt = mix(0.35, 1.15, low) - 0.6 * joy, sag = -0.072 - 0.022 * low + twitch;
    inked(c, vec3(0.36, 0.18, 0.08), min(sdEll(rot(-tilt) * (q - vec2(-0.052, sag)), vec2(0.068, 0.027)),
                                        sdEll(rot(tilt) * (q - vec2(0.052, sag)), vec2(0.068, 0.027))), px);
    inked(c, vec3(0.92, 0.52, 0.40), sdEll(q - vec2(0.0, -0.038), vec2(0.035, 0.038)), px);
    if (low > 0.5) inked(c, vec3(0.30, 0.04, 0.05), sdEll(q - vec2(0.0, -0.122), vec2(0.026, 0.030)), px);
    else if (joy > 0.5) inked(c, vec3(0.30, 0.04, 0.05), max(sdEll(q - vec2(0.0, -0.100), vec2(0.060, 0.045)), q.y + 0.100), px);
    else paint(c, LINE, max(abs(length(q - vec2(0.0, -0.085)) - 0.042) - 0.006, q.y + 0.112), px);
    paint(c, mix(c, vec3(0.95, 0.25, 0.2), 0.4), sdEll(vec2(abs(q.x) - 0.11, q.y + 0.045), vec2(0.028, 0.018)), 0.04);
    q.x += turn * 0.05;
    // bowler, which jumps off his brow at what he sees
    q.y -= 0.065 * low;
    inked(c, vec3(0.12, 0.10, 0.13), max(sdEll(q - vec2(0.0, 0.150), vec2(0.145, 0.150)), 0.14 - q.y), px);
    paint(c, RED, sdBox(q - vec2(0.0, 0.170), vec2(0.136, 0.022), 0.004), px);
    inked(c, vec3(0.12, 0.10, 0.13), sdBox(q - vec2(0.0, 0.138), vec2(0.21, 0.018), 0.018), px);
}

/** Somebody passing, who cannot help looking down at his feet. `kind` 0 the baker, 1 the tuba, 2 a lady. */
void passer(inout vec3 c, vec2 p, float px, float t, float kind, float side) {
    if (abs(p.x) > 0.7 || p.y > 2.3 || p.y < 0.0) return;
    vec3 coat = kind < 0.5 ? vec3(0.96, 0.95, 0.90) : kind < 1.5 ? vec3(0.78, 0.12, 0.14) : vec3(0.16, 0.56, 0.42);
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, vec3(0.25, 0.20, 0.22), sdBox(p - vec2(k * 0.09, 0.42), vec2(0.06, 0.42), 0.02), px);
    inked(c, coat, sdBox(p - vec2(0.0, 1.12), vec2(0.22, 0.34), 0.13), px);
    float look = ease(0.0, 1.0, sat(sin(t * 0.8 + kind * 2.0) * 2.0 + 1.4));
    vec2 q = rot(side * 0.34 * look) * (p - vec2(side * 0.07 * look, 1.60));
    inked(c, SKIN * (kind == 2.0 ? 0.72 : 1.0), sdEll(q, vec2(0.13, 0.14)), px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = q - vec2(k * 0.050 + side * 0.022, 0.005);
        inked(c, vec3(1.0), sdEll(e, vec2(0.028, 0.033)), px);
        paint(c, LINE, length(e - vec2(side * 0.010, -0.018 * look)) - 0.014, px);
        paint(c, LINE, sdSeg(e, vec2(-0.025, 0.055), vec2(0.025, 0.055)) - 0.008, px);
    }
    inked(c, vec3(0.30, 0.04, 0.05), sdEll(q - vec2(side * 0.02, -0.072), vec2(0.022, 0.012 + 0.018 * look)), px);
    if (kind < 0.5) {
        inked(c, vec3(1.0), min(sdEll(q - vec2(0.0, 0.20), vec2(0.13, 0.085)), sdBox(q - vec2(0.0, 0.13), vec2(0.09, 0.04), 0.01)), px);
        inked(c, vec3(0.88, 0.58, 0.20), sdEll(rot(0.3) * (p - vec2(-side * 0.02, 1.08)), vec2(0.27, 0.075)), px);
        for (float k = -1.0; k < 2.0; k++) paint(c, vec3(0.98, 0.80, 0.45), sdSeg(rot(0.3) * (p - vec2(-side * 0.02, 1.08)), vec2(k * 0.10 - 0.02, -0.03), vec2(k * 0.10 + 0.02, 0.03)) - 0.010, px);
    } else if (kind < 1.5) {
        inked(c, vec3(0.10, 0.10, 0.20), sdBox(q - vec2(0.0, 0.14), vec2(0.12, 0.05), 0.02), px);
        vec2 b = p - vec2(-side * 0.08, 1.12);
        inked(c, vec3(1.0, 0.76, 0.18), abs(length(b) - 0.17) - 0.040, px);
        inked(c, vec3(1.0, 0.76, 0.18), sdSeg(b, vec2(0.0, 0.17), vec2(-side * 0.16, 0.34)) - 0.040, px);
        inked(c, vec3(0.45, 0.28, 0.05), sdEll(rot(-side * 0.7) * (b - vec2(-side * 0.21, 0.40)), vec2(0.13, 0.05)), px);
    } else {
        inked(c, vec3(0.90, 0.45, 0.10), max(sdEll(q - vec2(0.0, 0.07), vec2(0.17, 0.14)), 0.06 - q.y), px);
        inked(c, vec3(0.90, 0.45, 0.10), sdBox(q - vec2(0.0, 0.072), vec2(0.23, 0.018), 0.018), px);
    }
}

vec3 sky(vec2 p, float t) {
    vec3 c = mix(vec3(0.78, 0.91, 1.0), vec3(0.36, 0.66, 0.95), sat(p.y * 0.4));
    float cl = smoothstep(0.55, 0.75, noise(vec2(p.x * 1.6 + t * 0.07, p.y * 4.0)) * 0.7 + noise(p * 9.0) * 0.3);
    return mix(c, vec3(1.0), cl * 0.8);
}

/** A house front with its windows, standing on the ground, `x` its middle. */
void house(inout vec3 c, vec2 p, float px, float x, float w, float h, vec3 ink) {
    vec2 q = p - vec2(x, 0.0);
    if (abs(q.x) > w + 0.2 || q.y > h + 0.6) return;
    inked(c, vec3(0.55, 0.18, 0.14), max(abs(q.x) * 0.55 + (q.y - h) - 0.35, h - q.y - 0.02), px);
    inked(c, ink, sdBox(q - vec2(0.0, h * 0.5), vec2(w, h * 0.5), 0.01), px);
    vec2 g = vec2(abs(q.x) - w * 0.48, mod(q.y - 0.35, 0.8) - 0.35);
    if (q.y < h - 0.2 && q.y > 0.35) inked(c, vec3(0.55, 0.78, 0.92), sdBox(g, vec2(0.14, 0.20), 0.03), px);
}

/** The child who takes the mirror down, in meters from the ground under her. */
void child(inout vec3 c, vec2 p, float px, float t, vec2 hand, float walk, float crouch) {
    if (abs(p.x) > 1.0 || p.y > 1.8 || p.y < -0.05) return;
    for (float k = -1.0; k < 2.0; k += 2.0) {
        float step_ = 0.10 * sin(t * 9.0) * k * walk;
        float swing = 0.03 * sin(t * 2.7 + k) * (1.0 - walk);
        vec2 knee = vec2(k * (0.07 + 0.45 * crouch), mix(0.24, 0.30, crouch)), foot = vec2(k * 0.07 + step_ + swing, 0.04);
        vec2 hip = vec2(k * 0.06, 0.45 - crouch);
        knee = mix(mix(hip, foot, 0.5), knee, step(0.01, crouch));
        inked(c, SKIN, min(sdSeg(p, hip, knee), sdSeg(p, knee, foot)) - 0.035, px);
    }
    vec2 ground = p;
    p.y += crouch;
    hand.y += crouch;
    inked(c, vec3(1.0, 0.76, 0.10), max(sdBox(p - vec2(0.0, 0.62), vec2(0.10 + 0.12 * sat((0.85 - p.y) * 2.0), 0.24), 0.05), 0.38 - p.y), px);
    vec2 q = p - vec2(0.0, 1.02);
    inked(c, vec3(0.20, 0.09, 0.04), sdEll(q - vec2(0.06, 0.20), vec2(0.075, 0.075)), px);
    inked(c, SKIN, sdEll(q, vec2(0.155, 0.155)), px);
    inked(c, vec3(0.20, 0.09, 0.04), max(sdEll(q - vec2(0.02, 0.02), vec2(0.17, 0.17)), -sdEll(q - vec2(-0.05, -0.07), vec2(0.17, 0.16))), px);
    for (float k = -1.0; k < 2.0; k += 2.0) paint(c, LINE, length(q - vec2(k * 0.05 - 0.04, -0.005)) - 0.020, px);
    paint(c, LINE, max(abs(length(q - vec2(-0.04, -0.035)) - 0.04) - 0.008, q.y + 0.06), px);
    inked(c, SKIN, min(sdSeg(p, vec2(-0.08, 0.80), hand) - 0.030, length(p - hand) - 0.045), px);
}

/**
 * What the glass shows: him from `2 * glassLow - EYE` up, and behind him the hall, the door, and then the
 * street, all reflected. `p` is in meters on the man's own plane.
 */
vec3 glass(vec2 p, float px, float t) {
    float d = away(t);
    float out_ = ease(1.7, 2.9, d);
    // the street behind him, smaller the farther he has come
    vec3 c = sky(p, t);
    float k = 1.0 + 0.10 * d;
    vec2 w = vec2(p.x * k, (p.y - 1.0) * k + 1.0);
    house(c, w, px * k, -0.62, 0.34, 1.75, vec3(0.93, 0.62, 0.38));
    house(c, w, px * k, 0.10, 0.36, 1.45, vec3(0.96, 0.82, 0.48));
    house(c, w, px * k, 0.82, 0.34, 1.88, vec3(0.62, 0.72, 0.58));
    if (w.y < 0.02) c = vec3(0.62, 0.55, 0.50) * (0.92 + 0.12 * noise(w * vec2(9.0, 30.0)));
    float baker = ease(5.2, 6.2, t), tuba = ease(8.0, 9.0, t), lady = ease(10.6, 11.6, t);
    float n = 1.0 + 0.03 * d;
    passer(c, (p - vec2(mix(-1.2, -0.42, baker), 0.14)) * n, px * n, t, 0.0, 1.0);
    passer(c, (p - vec2(mix(1.3, 0.43, tuba), 0.12)) * n, px * n, t, 1.0, -1.0);
    passer(c, (p - vec2(mix(-1.4, -0.56, lady), 0.02)) * n, px * n, t, 2.0, 1.0);
    // the hall, and its door, which closes in round him as he goes through it
    if (out_ < 1.0) {
        float open = mix(0.34, 0.62, ease(0.9, 2.3, d)) + 1.3 * out_;
        float top = mix(2.03, 2.30, ease(0.9, 2.3, d)) + 1.2 * out_;
        float door = sdBox(p - vec2(0.0, top - 2.0), vec2(open, 2.0), 0.02);
        vec3 wall = vec3(0.98, 0.83, 0.50) * (0.94 + 0.08 * step(0.5, fract(p.x * 7.0)));
        vec2 f = p - vec2(-0.43, 1.78);
        inked(wall, vec3(0.45, 0.62, 0.55), sdBox(f, vec2(0.09, 0.12), 0.01), px);
        inked(wall, vec3(0.95, 0.60, 0.55), length(f) - 0.04, px);
        if (p.y < 0.0) wall = vec3(0.55, 0.32, 0.18) * (0.85 + 0.2 * step(0.5, fract(p.x * 4.0 + floor(p.y * 9.0) * 0.37)));
        paint(wall, LINE, abs(door) - 0.05, px);
        paint(wall, vec3(0.50, 0.28, 0.14), abs(door) - 0.035, px);
        c = mix(c, wall, sat(0.5 + door / px));
    }
    if (p.y < 0.0) c = vec3(0.66, 0.58, 0.50) * (0.9 + 0.14 * noise(p * vec2(11.0, 40.0)));
    paint(c, c * 0.6, sdEll(p, vec2(0.30, 0.04)), 0.03);
    man(c, p - vec2(0.0, 0.025 * abs(sin(t * 10.0)) * walking(t)), px, t, 0.0);
    // the glass itself: two slanting lights
    float shine = smoothstep(0.02, 0.0, abs(fract((p.x + p.y * 0.55) * 0.9) - 0.30) - 0.035);
    return c + 0.07 * shine;
}

/** How far the side view has grown to fill the picture. */
float grown(float t) { return ease(20.3, 21.0, t); }

/** The side view: the mirror at the left, he so many meters from it, a hedge, the street behind him, and the child. */
void street(inout vec3 c, vec2 uv, float pxs, float t) {
    float big = grown(t);
    float d = away(t);
    float b = glassLow(t);
    float M = mix(0.158, 0.490, big);
    float screen = mix(-0.43 + d * 0.158, 0.08, big);
    vec2 p = (uv - vec2(screen - d * M, mix(-0.555, -0.470, big))) / M;
    float px = pxs / M;
    c = sky(p * 0.5, t);
    for (float k = 0.0; k < 6.0; k++) house(c, p * 1.5, px * 1.5, 0.3 + 1.7 * k, 0.6, 1.5 + 0.8 * hash(vec2(k, 3.0)),
        mix(vec3(0.93, 0.66, 0.46), vec3(0.70, 0.76, 0.66), hash(vec2(k, 9.0))));
    if (p.y < 0.0) c = vec3(0.70, 0.62, 0.52) * (0.92 + 0.12 * noise(p * vec2(3.0, 20.0)));
    // whoever turns up in the glass comes out of the street behind him at that moment, and follows
    for (float k = 2.0; k > -0.5; k -= 1.0) {
        float at = k < 0.5 ? 5.2 : k < 1.5 ? 8.0 : 10.6;
        float come = ease(at, at + 1.0, t);
        if (come <= 0.0) continue;
        float size = mix(0.3, 0.92 - 0.03 * k, come);
        vec2 where = vec2(d + 0.40 + 0.34 * k + 0.12 * k * big, mix(0.75, 0.04 + 0.05 * k, come));
        passer(c, (p - where) / size, px / size, t, k, -1.0);
    }
    float bob = 0.04 * abs(sin(t * 10.0)) * walking(t);
    paint(c, c * 0.65, sdEll(p - vec2(d, 0.0), vec2(0.34, 0.045)), 0.02);
    man(c, p - vec2(d, bob), px, t, -0.7 * (1.0 - big));
    // the hedge, which has his lower half to itself until we step past it
    float leaf = 0.05 * noise(p * 9.0) + 0.025 * noise(p * 23.0);
    float hedge = max(p.y - mix(0.93, -0.2, big) - leaf, 0.52 - p.x);
    inked(c, mix(vec3(0.16, 0.42, 0.16), vec3(0.36, 0.64, 0.22), smoothstep(0.45, 0.75, noise(p * 14.0))), hedge, px);
    // the mirror on its post, and the stool that waits for it
    inked(c, vec3(0.55, 0.34, 0.18), sdBox(p - vec2(-0.14, 1.05), vec2(0.05, 1.05), 0.01), px);
    inked(c, vec3(0.30, 0.55, 0.80), sdBox(p - vec2(-0.02, 0.56), vec2(0.20, 0.035), 0.01), px);
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, vec3(0.30, 0.55, 0.80), sdSeg(p, vec2(-0.02 + k * 0.13, 0.53), vec2(-0.02 + k * 0.18, 0.02)) - 0.028, px);
    float carry = ease(16.6, 17.0, t);
    vec2 mc = vec2(0.02 + 0.06 * sin(3.14159 * ease(17.0, 19.6, t)), b + 0.5 * TALL);
    inked(c, vec3(0.62, 0.38, 0.14), sdBox(p - mc, vec2(0.055, 0.5 * TALL + 0.03), 0.02), px);
    paint(c, vec3(0.75, 0.92, 1.0), sdBox(p - mc - vec2(0.022, 0.0), vec2(0.022, 0.5 * TALL), 0.008), px);
    // the child: sitting out the wait, to the mirror, then after him to crouch by the rabbit and poke its ear
    float go = ease(15.0, 16.6, t), back = ease(19.8, 20.8, t);
    float x = mix(mix(1.75, 0.40, go), d - 0.62, ease(19.8, 22.3, t));
    float walk = step(0.01, go) * step(go, 0.99) + step(19.8, t) * step(t, 22.3);
    float crouch = 0.30 * ease(22.3, 22.7, t);
    float poke = ease(22.7, 23.0, t) * (1.0 - 0.6 * ease(23.3, 23.7, t));
    poke = max(poke, ease(25.6, 25.9, t) * (0.7 + 0.3 * sin(t * 9.0)));
    float giggle = 0.02 * abs(sin(t * 11.0)) * ease(24.5, 24.7, t);
    vec2 hand = mix(vec2(-0.20, 0.55), vec2(mc.x + 0.05 - x, mc.y - 0.12), carry * (1.0 - back));
    hand = mix(hand, mix(vec2(0.14, 0.42), vec2(0.38, 0.27), poke), ease(21.8, 22.4, t));
    child(c, p - vec2(x, giggle), px, t, hand, walk, crouch);
    // the two lines: eye to glass, glass to what it shows, true to scale
    float show = ease(10.4, 11.0, t) * (1.0 - ease(16.2, 16.7, t)) + ease(19.6, 19.9, t) * (1.0 - ease(20.3, 20.6, t));
    if (show > 0.0) {
        float low = ease(19.6, 19.9, t);
        vec2 eye = vec2(d - 0.05, EYE);
        float target = mix(2.0 * b - EYE, 0.12, low);
        vec2 turn = vec2(mc.x + 0.05, 0.5 * (EYE + target));
        vec2 end = vec2(d - 0.05, target);
        float drawn = max(ease(10.4, 11.8, t) * 2.0, 2.0 * low);
        float l = sdSeg(p, eye, mix(eye, turn, sat(drawn)));
        if (drawn > 1.0) l = min(l, sdSeg(p, turn, mix(turn, end, sat(drawn - 1.0))));
        c = mix(c, LINE, sat(0.5 - (l - 0.040) / px) * show);
        c = mix(c, vec3(1.0, 0.92, 0.15), sat(0.5 - (l - 0.022) / px) * show);
        c = mix(c, vec3(1.0, 0.92, 0.15), sat(0.5 - (length(p - turn) - 0.075) / px) * show);
    }
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.3 / iResolution.x;
    // the wall the big glass hangs on
    vec3 c = vec3(0.90, 0.38, 0.27) * (0.93 + 0.07 * step(0.5, fract(uv.x * 14.0)));
    c *= 1.0 - 0.25 * dot(uv * vec2(0.9, 0.4), uv * vec2(0.9, 0.4));
    const vec2 MID = vec2(0.0, 0.250), HALF = vec2(0.375, 0.405);
    vec2 q = uv - MID;
    paint(c, LINE, sdSeg(uv, vec2(0.0, 0.740), vec2(-0.16, 0.665)) - 0.004, px);
    paint(c, LINE, sdSeg(uv, vec2(0.0, 0.740), vec2(0.16, 0.665)) - 0.004, px);
    paint(c, vec3(0.85, 0.85, 0.90), length(uv - vec2(0.0, 0.740)) - 0.012, px);
    float outer = sdBox(q, HALF + 0.030, 0.035);
    c *= 1.0 - 0.3 * sat(1.0 - sdBox(q - vec2(0.012, -0.016), HALF + 0.030, 0.035) / 0.015) * step(0.0, outer);
    paint(c, LINE, outer - 0.005, px);
    paint(c, vec3(0.70, 0.43, 0.15) * (0.9 + 0.2 * noise(vec2(uv.x * 6.0, uv.y * 90.0))), outer, px);
    paint(c, vec3(1.0, 0.76, 0.32), abs(sdBox(q, HALF + 0.015, 0.02)) - 0.004, px);
    float inner = sdBox(q, HALF, 0.008);
    paint(c, LINE, inner - 0.005, px);
    if (inner < px) {
        float scale = 1.08 / (2.0 * HALF.x);
        vec2 p = vec2(q.x, q.y + HALF.y) * scale + vec2(0.0, 2.0 * glassLow(t) - EYE);
        paint(c, glass(p, px * scale, t), inner, px);
    }
    // the side view, in its own frame
    float big = grown(t);
    float box = sdBox(uv - vec2(0.0, mix(-0.385, 0.075, big)), vec2(0.47, mix(0.195, 0.660, big)), 0.025);
    paint(c, LINE, box - 0.007, px);
    if (box < px) {
        vec3 s = c;
        street(s, uv, px, t);
        paint(c, s, box, px);
    }
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
