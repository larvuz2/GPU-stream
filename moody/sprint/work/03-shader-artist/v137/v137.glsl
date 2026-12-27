// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V137: the tip in the empty cup. A waiter sees nothing in a cup; water is poured in, and a coin that never moved
// comes into sight. The view from the waiter's eye is traced: a cylinder of inner radius 3.5 and height 7
// (centimeters), a coin on its bottom against the side farthest from the eye, and a flat water surface where each
// ray bends by Snell's law. The eye is 44 degrees above the near rim, so with no water the rim hides the whole
// bottom, and at a level of about 0.8 the coin starts to show. The camera stands still in both shots from that
// eye. The cut from the side uses the same numbers and finds the bent ray by bisection (Fermat). The people and
// the café are painted with distance functions.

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
float sdTaper(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(ra, rb, h);
}
void paint(inout vec3 c, vec3 ink, float d, float px) { c = mix(c, ink, sat(0.5 - d / px)); }
const vec3 LINE = vec3(0.12, 0.06, 0.08);
void inked(inout vec3 c, vec3 ink, float d, float px) {
    paint(c, LINE, d - 0.0045, px);
    paint(c, ink, d, px);
}

const vec3 BRASS = vec3(0.98, 0.72, 0.20), CUP = vec3(0.96, 0.92, 0.84), GREEN = vec3(0.10, 0.42, 0.34);
const vec3 SKIN_W = vec3(0.93, 0.66, 0.50), SKIN_G = vec3(0.78, 0.50, 0.36);
const float R = 3.5, H = 7.0, RO = 3.85;
const vec3 COIN = vec3(2.25, 0.3, 0.0);
const float COIN_R = 1.25, INDEX = 1.333;

// ---------------------------------------------------------------- the café

/** Where the awning's edge hangs; each shot sets it inside its own frame. */
float awning = 0.665;

vec3 wall(vec2 p, float t) {
    vec3 c = mix(vec3(0.70, 0.27, 0.18), vec3(0.93, 0.52, 0.30), sat(0.55 - p.x * 0.8 + 0.2 * p.y));
    c *= 0.93 + 0.14 * noise(p * 11.0) * noise(p * 3.0);
    // the window, its shutters, and the morning through it
    vec2 w = p - vec2(-0.30, 0.36);
    inked(c, vec3(0.95, 0.89, 0.78), sdBox(w, vec2(0.135, 0.175), 0.02), 0.002);
    vec3 sky = mix(vec3(1.0, 0.90, 0.66), vec3(0.45, 0.72, 0.92), sat(w.y * 3.0 + 0.4));
    sky = mix(sky, vec3(0.28, 0.50, 0.30), sat(0.5 - (w.y + 0.07 - 0.04 * noise(vec2(p.x * 22.0 + 0.6 * sin(t), 1.0))) / 0.004));
    paint(c, sky, sdBox(w, vec2(0.11, 0.15), 0.01), 0.002);
    paint(c, vec3(0.95, 0.89, 0.78), max(min(abs(w.x), abs(w.y - 0.02)) - 0.006, sdBox(w, vec2(0.11, 0.15), 0.01)), 0.002);
    vec2 s = vec2(abs(w.x) - 0.175, w.y);
    float sh = sdBox(s, vec2(0.033, 0.175), 0.008);
    inked(c, GREEN * (0.75 + 0.25 * step(0.35, fract(s.y * 30.0))), sh, 0.002);
    // a shelf of cups, hanging pots
    vec2 h = p - vec2(0.31, 0.42);
    inked(c, vec3(0.36, 0.18, 0.10), sdBox(h, vec2(0.17, 0.010), 0.004), 0.002);
    for (float k = -1.0; k < 2.0; k++) {
        vec2 q = h - vec2(k * 0.10, 0.045);
        inked(c, k == 0.0 ? GREEN : CUP * 0.92, max(sdEll(q, vec2(0.034, 0.042)), q.y - 0.022), 0.002);
    }
    float scallop = awning - 0.028 * abs(sin((p.x + 0.004 * sin(t * 2.0 + p.x * 9.0)) * 31.4));
    vec3 stripe = step(0.5, fract(p.x * 5.0)) > 0.5 ? vec3(0.96, 0.92, 0.82) : GREEN;
    inked(c, stripe, scallop - p.y, 0.002);
    c *= 1.0 - 0.22 * sat(length(p - vec2(0.1, 0.0)) - 0.35);
    return c;
}

/** An eye with a lid: `look` moves the pupil, `shut` closes it, `wide` opens it. */
void eye(inout vec3 c, vec2 e, vec2 look, float shut, float wide, float px) {
    float r = 0.022 * (1.0 + 0.35 * wide);
    if (shut > 0.6) {
        paint(c, LINE, max(abs(length(e - vec2(0.0, -0.014)) - 0.022) - 0.0035, -e.y + 0.000), px);
        return;
    }
    float d = sdEll(e, vec2(r, r * 1.1));
    inked(c, vec3(0.98, 0.96, 0.92), d, px);
    vec2 pu = e - look * r * 0.55;
    paint(c, vec3(0.18, 0.09, 0.05), max(length(pu) - 0.011, d), px);
    paint(c, vec3(1.0), length(pu - vec2(-0.004, 0.005)) - 0.0035, px);
    paint(c, LINE, max(d, r * 1.1 * (1.0 - 2.0 * shut) - e.y) - 0.001, px);
}
float blink(float t, float seed) { return step(0.96, fract(t * 0.31 + seed)); }

/**
 * The waiter's head, centered at the origin, about 0.3 high. `smile` from -1 to 1, `brow` raises the brows,
 * `wide` opens the eyes, `gape` the mouth.
 */
void waiterHead(inout vec3 c, vec2 p, float px, float t, vec2 look, float smile, float brow, float wide, float gape) {
    if (abs(p.x) > 0.19 || abs(p.y) > 0.24) return;
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, SKIN_W * 0.94, sdEll(p - vec2(k * 0.105, -0.01), vec2(0.027, 0.040)), px);
    float face = min(sdEll(p - vec2(0.0, 0.020), vec2(0.102, 0.115)), sdEll(p - vec2(0.0, -0.045), vec2(0.078, 0.108)));
    inked(c, SKIN_W * (1.0 - 0.18 * ease(0.02, 0.10, p.x)), face, px);
    // black hair, parted, one strand loose
    float hair = max(sdEll(p - vec2(0.0, 0.045), vec2(0.114, 0.115)), -sdEll(p - vec2(0.025, -0.022), vec2(0.118, 0.112)));
    inked(c, vec3(0.11, 0.08, 0.10), hair, px);
    paint(c, vec3(0.35, 0.28, 0.36), max(hair + 0.01, abs(p.x + 0.045 + (p.y - 0.12) * 0.5) - 0.006), px);
    paint(c, LINE, sdSeg(p, vec2(-0.045, 0.130), vec2(-0.012 + 0.006 * sin(t * 3.0), 0.098)) - 0.003, px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = p - vec2(k * 0.042, 0.012);
        eye(c, e, look, blink(t, 0.0), wide, px);
        float lift = 0.040 + 0.020 * brow + 0.006 * wide;
        paint(c, LINE, sdSeg(e, vec2(-0.024, lift - 0.006 * brow * k), vec2(0.024, lift + 0.006 * brow * k)) - 0.0065, px);
    }
    inked(c, SKIN_W * 0.93, sdTaper(p, vec2(-0.002, 0.005), vec2(0.004, -0.045), 0.008, 0.019), px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 m = p - vec2(k * 0.034, -0.078);
        float d = sdEll(rot(k * (0.12 + 0.3 * smile)) * m, vec2(0.036, 0.009));
        paint(c, vec3(0.11, 0.08, 0.10), min(d, sdSeg(m, vec2(k * 0.028, 0.0), vec2(k * 0.046, 0.016 + 0.008 * smile)) - 0.0035), px);
    }
    vec2 m = p - vec2(0.0, -0.110);
    if (gape > 0.05) inked(c, vec3(0.34, 0.05, 0.07), sdEll(m, vec2(0.022, 0.026 * gape)), px);
    else paint(c, LINE, sdSeg(vec2(m.x, m.y - smile * 14.0 * m.x * m.x + smile * 0.006), vec2(-0.030, 0.0), vec2(0.030, 0.0)) - 0.0045, px);
    paint(c, mix(c, vec3(0.90, 0.30, 0.22), 0.35), sdEll(vec2(abs(p.x) - 0.070, p.y + 0.038), vec2(0.018, 0.012)), 0.03);
}

/** The old woman's head: silver bun, round glasses, green earrings; `sly` half shuts one eye. */
void guestHead(inout vec3 c, vec2 p, float px, float t, vec2 look, float smile, float sly) {
    if (abs(p.x) > 0.19 || abs(p.y) > 0.24) return;
    const vec3 SILVER = vec3(0.86, 0.86, 0.90);
    inked(c, SILVER, sdEll(p - vec2(0.020, 0.135), vec2(0.060, 0.048)), px);
    paint(c, SILVER * 0.7, abs(length(p - vec2(0.020, 0.135)) - 0.028) - 0.003, px);
    inked(c, SILVER, sdEll(p - vec2(0.0, 0.015), vec2(0.128, 0.118)), px);
    float swing = 0.008 * sin(t * 3.3);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        inked(c, SKIN_G, sdEll(p - vec2(k * 0.110, -0.012), vec2(0.022, 0.032)), px);
        inked(c, vec3(0.20, 0.75, 0.55), length(p - vec2(k * 0.113 + swing, -0.060)) - 0.015, px);
    }
    inked(c, SKIN_G * (1.0 - 0.15 * ease(0.03, 0.11, p.x)), sdEll(p - vec2(0.0, -0.015), vec2(0.100, 0.110)), px);
    inked(c, SILVER, max(sdEll(p - vec2(-0.03, 0.090), vec2(0.105, 0.050)), -sdEll(p - vec2(0.01, 0.050), vec2(0.10, 0.045))), px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = p - vec2(k * 0.042, -0.004);
        eye(c, e, look, max(blink(t, 0.4), k > 0.0 ? sly : 0.0), 0.0, px);
        paint(c, vec3(0.55, 0.36, 0.14), abs(length(e) - 0.032) - 0.0035, px);
        paint(c, SILVER * 0.75, sdSeg(e, vec2(-0.022, 0.040 + 0.008 * max(k, 0.0) * sly), vec2(0.022, 0.043 + 0.012 * max(k, 0.0) * sly)) - 0.0055, px);
    }
    paint(c, vec3(0.55, 0.36, 0.14), sdSeg(p, vec2(-0.010, -0.002), vec2(0.010, -0.002)) - 0.003, px);
    inked(c, SKIN_G * 0.92, sdEll(p - vec2(0.0, -0.045), vec2(0.017, 0.021)), px);
    vec2 m = p - vec2(0.0, -0.082);
    paint(c, vec3(0.45, 0.08, 0.10), sdSeg(vec2(m.x, m.y - smile * 12.0 * m.x * m.x + smile * 0.008), vec2(-0.034, 0.0), vec2(0.034, 0.0)) - 0.0058, px);
    paint(c, mix(c, vec3(0.85, 0.20, 0.18), 0.35), sdEll(vec2(abs(p.x) - 0.064, p.y + 0.048), vec2(0.019, 0.012)), 0.03);
    paint(c, SKIN_G * 0.72, sdSeg(vec2(abs(p.x), p.y), vec2(0.070, -0.004), vec2(0.084, 0.006)) - 0.002, px);
}

/** A sleeve from shoulder over elbow to wrist, then a hand with its thumb toward `grip`. */
void arm(inout vec3 c, vec2 p, vec2 sh, vec2 el, vec2 wr, vec3 sleeve, float px) {
    inked(c, sleeve, min(sdTaper(p, sh, el, 0.052, 0.040), sdTaper(p, el, wr, 0.040, 0.028)), px);
}
void hand(inout vec3 c, vec2 p, vec2 at, float turn, float side, vec3 skin, float px) {
    vec2 q = rot(turn) * (p - at);
    q.x *= side;
    float d = sdEll(q, vec2(0.034, 0.040));
    d = min(d, sdTaper(q, vec2(0.008, 0.022), vec2(0.032, 0.044), 0.016, 0.012));
    for (float i = 0.0; i < 4.0; i++) {
        float y = 0.027 - 0.019 * i;
        d = min(d, sdTaper(q, vec2(-0.012, y), vec2(-0.050, y - 0.006), 0.0115, 0.0095));
    }
    inked(c, skin, d, px);
    for (float i = 0.0; i < 3.0; i++) paint(c, LINE, max(sdSeg(q, vec2(-0.052, 0.0135 - 0.019 * i), vec2(-0.020, 0.018 - 0.019 * i)) - 0.0018, d), px);
}

/** An open hand held out palm up, its fingers spread toward `side`: the sign for a tip. */
void openHand(inout vec3 c, vec2 p, vec2 at, float side, vec3 skin, float px) {
    vec2 q = (p - at) * vec2(side, 1.0);
    float d = sdEll(q, vec2(0.040, 0.030));
    for (float i = 0.0; i < 4.0; i++) {
        vec2 root = vec2(0.022, 0.018 - 0.014 * i);
        d = min(d, sdTaper(q, root, root + vec2(0.055 - 0.004 * abs(i - 1.0), 0.020 - 0.014 * i), 0.0095, 0.0085));
    }
    d = min(d, sdTaper(q, vec2(-0.008, 0.016), vec2(0.008, 0.066), 0.015, 0.010));
    inked(c, skin, d, px);
    paint(c, skin * 0.78, sdEll(q - vec2(0.004, -0.002), vec2(0.022, 0.012)), px);
}

/** A cup seen from the side and tipped by `tip` radians toward the viewer's right: its empty inside shows. */
void smallCup(inout vec3 c, vec2 p, float tip, float open, float px) {
    vec2 q = rot(tip) * p;
    float body = max(sdEll(q - vec2(0.0, 0.045), vec2(0.074, 0.115)), q.y - 0.045);
    inked(c, CUP * (1.0 - 0.2 * ease(0.0, 0.07, q.x)), min(body, abs(length(q - vec2(0.076, 0.005)) - 0.032) - 0.010), px);
    paint(c, vec3(0.75, 0.20, 0.14), max(body, abs(q.y - 0.012) - 0.007), px);
    float mouth = sdEll(q - vec2(0.0, 0.045), vec2(0.074, 0.008 + 0.040 * open));
    inked(c, CUP, mouth, px);
    paint(c, vec3(0.55, 0.45, 0.42), sdEll(q - vec2(0.0, 0.044), vec2(0.062, 0.004 + 0.032 * open)), px);
    paint(c, vec3(0.80, 0.70, 0.62), max(sdEll(q - vec2(0.0, 0.044), vec2(0.062, 0.004 + 0.032 * open)), sdEll(q - vec2(0.0, 0.056), vec2(0.070, 0.004 + 0.030 * open))), px);
}

void waiterBody(inout vec3 c, vec2 p, float px) {
    // p from the neck: white shirt, black waistcoat, red bow tie
    float torso = max(sdTaper(p, vec2(0.0, -0.11), vec2(0.0, -0.62), 0.135, 0.125), p.y + 0.015);
    inked(c, vec3(0.97, 0.95, 0.90), torso, px);
    inked(c, vec3(0.13, 0.12, 0.18), max(torso, -(abs(p.x) - 0.012 - max(p.y + 0.30, 0.0) * 0.32)), px);
    for (float i = 0.0; i < 3.0; i++) paint(c, BRASS, length(p - vec2(0.022, -0.34 - 0.055 * i)) - 0.008, px);
    inked(c, SKIN_W * 0.9, sdBox(p - vec2(0.0, 0.015), vec2(0.028, 0.035), 0.012), px);
    float apron = max(abs(p.x) - 0.118 - 0.10 * max(-p.y - 0.30, 0.0), p.y + 0.295);
    apron = max(apron, -p.y - 0.70);
    inked(c, vec3(0.55, 0.09, 0.14), apron, px);
    paint(c, vec3(0.97, 0.93, 0.84), max(abs(p.y + 0.318) - 0.011, apron), px);
    paint(c, LINE, max(abs(sdBox(p - vec2(0.0, -0.400), vec2(0.055, 0.030), 0.008)) - 0.0025, apron), px);
    float bow = max(abs(p.y + 0.030) - 0.006 - abs(p.x) * 0.42, abs(p.x) - 0.052);
    inked(c, vec3(0.80, 0.08, 0.08), min(bow, length(p - vec2(0.0, -0.030)) - 0.012), px);
}

void table(inout vec3 c, vec2 p, float top, float px) {
    float d = p.y - top;
    vec3 wood = vec3(0.40, 0.19, 0.09) * (0.85 + 0.3 * noise(vec2(p.x * 3.0, p.y * 70.0)));
    wood *= 1.0 - 0.35 * sat((top - p.y) * 1.5);
    inked(c, wood, d, px);
    paint(c, vec3(0.75, 0.45, 0.22), abs(d + 0.010) - 0.005, px);
}

// ---------------------------------------------------------------- the first shot

vec3 meeting(vec2 p, float px, float t) {
    vec3 c = wall(p, t);
    // the old woman, across the table on the right
    float glee = ease(2.5, 3.0, t);
    vec2 g = p - vec2(0.245, -0.07 + 0.004 * sin(t * 2.2));
    float body = max(sdEll(g - vec2(0.0, -0.27), vec2(0.165, 0.245)), -0.6 - g.y);
    inked(c, GREEN, body, px);
    paint(c, GREEN * 0.6, max(body, abs(g.x + 0.02 * sin(g.y * 20.0)) - 0.004), px);
    inked(c, vec3(0.97, 0.92, 0.80), max(body, length(g - vec2(0.0, -0.04)) - 0.075), px);
    inked(c, SKIN_G * 0.9, sdBox(g - vec2(0.0, -0.035), vec2(0.030, 0.040), 0.015), px);
    guestHead(c, rot(-0.10 * glee) * (g - vec2(0.0, 0.085)), px, t, vec2(-0.9, -0.2), 0.3 + 0.7 * glee, ease(2.9, 3.05, t));

    // the waiter leans over his cup, then turns his eyes to her
    float peer = 1.0 - ease(1.25, 1.75, t);
    float turn = ease(1.6, 2.0, t);
    // a second café table behind them
    vec2 far = p - vec2(0.085, 0.035);
    inked(c, vec3(0.24, 0.16, 0.14), sdSeg(far, vec2(-0.035, -0.22), vec2(-0.035, 0.0)) - 0.008, px);
    inked(c, vec3(0.96, 0.92, 0.82), sdEll(far - vec2(-0.035, 0.0), vec2(0.080, 0.018)), px);
    inked(c, CUP, sdBox(far - vec2(-0.045, 0.040), vec2(0.022, 0.022), 0.008), px);

    vec2 w = p - vec2(-0.165 + 0.055 * peer, 0.205 - 0.085 * peer - 0.012 * sin(t * 5.0) * peer);
    waiterBody(c, rot(0.12 * peer) * w, px);
    waiterHead(c, rot(0.30 * peer - 0.05) * (w - vec2(0.022 * peer, 0.125)), px, t,
               mix(vec2(0.6, -1.0), vec2(1.0, -0.15), turn), mix(0.7, -0.9, turn),
               mix(0.8, -0.5, turn), 0.4 * peer, 0.0);
    table(c, p, -0.405, px);
    // the empty cup stays where it is, on its saucer
    vec2 cup = vec2(0.035, -0.350);
    inked(c, vec3(0.90, 0.87, 0.80), sdEll(p - cup - vec2(0.0, -0.062), vec2(0.125, 0.028)), px);
    smallCup(c, (p - cup) / 1.2, 0.0, 1.0, px / 1.2);
    // a round tray held at his side, and the other hand out, flat, for the tip
    vec2 h1 = vec2(-0.285, -0.175);
    inked(c, vec3(0.74, 0.77, 0.84), length(p - h1 - vec2(-0.015, -0.055)) - 0.095, px);
    paint(c, vec3(0.90, 0.92, 0.97), length(p - h1 - vec2(-0.015, -0.055)) - 0.068, px);
    arm(c, p, vec2(-0.255, 0.085) + vec2(0.04, 0.0) * peer, vec2(-0.345, -0.065), h1 - vec2(0.012, -0.030), vec3(0.97, 0.95, 0.90), px);
    hand(c, p, h1, 1.2, -1.0, SKIN_W, px);
    float bob = 0.022 * sin(t * 9.0);
    vec2 h2 = vec2(0.045 + 0.5 * bob, -0.130 + bob);
    arm(c, p, vec2(-0.075, 0.095) + vec2(0.04, -0.03) * peer, vec2(-0.075, -0.155), h2 + vec2(-0.048, -0.002), vec3(0.97, 0.95, 0.90), px);
    openHand(c, p, h2, 1.0, SKIN_W, px);
    // her saucer and jug of water
    vec2 j = p - vec2(0.30, -0.335) - vec2(-0.02, 0.05) * glee;
    float jug = max(sdEll(j, vec2(0.075, 0.095)), j.y - 0.065);
    inked(c, mix(c, vec3(0.75, 0.90, 0.95), 0.6), min(jug, abs(length(j - vec2(0.080, 0.0)) - 0.040) - 0.010), px);
    paint(c, vec3(0.35, 0.68, 0.85), max(jug + 0.012, j.y - 0.025 - 0.004 * sin(t * 7.0 + p.x * 40.0)), px);
    paint(c, vec3(1.0), sdSeg(j, vec2(-0.045, -0.04), vec2(-0.045, 0.045)) - 0.006, px);
    hand(c, p, j + p - p + vec2(0.395, -0.335) + vec2(-0.02, 0.05) * glee, 0.0, 1.0, SKIN_G, px);
    return c;
}

// ---------------------------------------------------------------- from the waiter's eye

const vec3 EYE = vec3(-35.87, 38.26, 0.0), AIM = vec3(0.0, 4.2, 0.0);
const float FOCUS = 4.35, LIFT = -0.135;

vec3 rayDir(vec2 uv) {
    vec3 f = normalize(AIM - EYE), r = vec3(0.0, 0.0, 1.0), u = cross(r, f);
    return normalize(f * FOCUS + r * uv.x + u * (uv.y - LIFT));
}
/** Where a point of the cup's space falls on the screen. */
vec2 onScreen(vec3 q) {
    vec3 f = normalize(AIM - EYE), r = vec3(0.0, 0.0, 1.0), u = cross(r, f);
    vec3 d = q - EYE;
    return vec2(dot(d, r), dot(d, u)) * FOCUS / dot(d, f) + vec2(0.0, LIFT);
}

vec3 coinColor(vec2 q, float t) {
    float r = length(q) / COIN_R;
    vec3 c = BRASS * (0.85 + 0.25 * sat(0.5 - q.x * 0.3 - q.y * 0.3));
    c = mix(c, BRASS * 0.55, ease(0.05, 0.0, abs(r - 0.78)));
    float ang = atan(q.y, q.x);
    vec2 u = q / COIN_R;
    float one = min(sdSeg(u, vec2(-0.45, 0.03), vec2(0.48, 0.03)), sdSeg(u, vec2(0.48, 0.03), vec2(0.18, -0.24))) - 0.085;
    one = min(one, sdSeg(u, vec2(-0.47, -0.20), vec2(-0.47, 0.26)) - 0.060);
    c = mix(c, BRASS * 0.38, ease(0.03, -0.02, one));
    c += vec3(0.9, 0.8, 0.5) * pow(sat(cos(ang - 2.2 - t * 0.6)), 30.0) * step(r, 1.0) * 0.55;
    return mix(c, BRASS * 0.35, ease(0.90, 0.97, r));
}

/** What a ray from inside the cup meets: the coin, the glazed bottom, or the wall. `d.y` is negative. */
vec3 inside(vec3 o, vec3 d, float t) {
    float bx = dot(d.xz, d.xz), bh = dot(o.xz, d.xz);
    float tw = (-bh + sqrt(max(bh * bh - bx * (dot(o.xz, o.xz) - R * R), 0.0))) / bx;
    float tc = (COIN.y - o.y) / d.y;
    vec2 q = (o + d * tc).xz - COIN.xz;
    if (tc > 0.0 && tc < tw && length(q) < COIN_R) return coinColor(q, t);
    float tb = -o.y / d.y;
    if (tb < tw) {
        vec3 h = o + d * tb;
        vec3 c = CUP * (0.93 - 0.30 * ease(2.0, 3.5, length(h.xz)));
        c *= 1.0 - 0.35 * sat(1.0 - (length(h.xz - COIN.xz - vec2(0.18, 0.12)) - COIN_R) / 0.35);
        c = mix(c, c * 0.8, ease(0.05, 0.0, abs(length(h.xz) - 2.6)));
        return c;
    }
    vec3 h = o + d * tw;
    vec2 n = -h.xz / R;
    float light = 0.62 + 0.38 * sat(dot(n, normalize(vec2(0.3, 0.8))));
    vec3 c = CUP * light * (0.70 + 0.30 * sat(h.y / H));
    c += 0.18 * pow(sat(dot(n, normalize(vec2(-0.75, 0.65)))), 24.0);
    return c;
}

/** One ray of the still view, with the water `level` deep and `ripple` shaking its surface. */
vec4 traceCup(vec2 uv, float level, float ripple, float t) {
    vec3 d = rayDir(uv), o = EYE;
    float a = dot(d.xz, d.xz), b = dot(o.xz, d.xz);
    // the rim, a flat ring at the top
    float tr = (H - o.y) / d.y;
    vec3 top = o + d * tr;
    float r = length(top.xz);
    if (r <= RO && r >= R) {
        vec3 c = CUP * (1.04 - 0.14 * abs((r - 0.5 * (R + RO)) / (RO - R)) * 2.0);
        c = mix(c, vec3(0.75, 0.20, 0.14), ease(0.09, 0.05, abs(r - 3.79)));
        c += 0.3 * pow(sat(dot(normalize(top.xz), vec2(0.5, -0.86))), 12.0);
        return vec4(c, 1.0);
    }
    if (r < R) {
        float tl = (level - o.y) / d.y;
        vec3 s = o + d * tl;
        float bb = b + tl * a;
        // the ray meets the surface only if it has not already met the inner wall above the water
        if (level > 0.05 && length(s.xz) < R) {
            vec2 wob = vec2(noise(s.xz * 1.1 + vec2(t * 5.0, 0.0)), noise(s.zx * 1.1 - vec2(0.0, t * 4.3))) - 0.5;
            vec3 n = normalize(vec3(wob.x * ripple, 1.0, wob.y * ripple));
            vec3 bent = refract(d, n, 1.0 / INDEX);
            vec3 c = inside(s, bent, t) * vec3(0.86, 0.97, 1.0);
            vec3 mirror = reflect(d, n);
            float sheen = sat(1.0 - length(mirror.xz - vec2(0.45, -0.45)) * 3.0);
            c = mix(c, vec3(0.80, 0.92, 1.0), 0.05 + 0.35 * sheen);
            c += vec3(0.5) * ease(0.14, 0.0, abs(length(s.xz) - R + 0.12));
            return vec4(c, 1.0);
        }
        return vec4(inside(top, d, t), 1.0);
    }
    // the outer side
    float disc = b * b - a * (dot(o.xz, o.xz) - RO * RO);
    if (disc > 0.0) {
        float to = (-b - sqrt(disc)) / a;
        vec3 h = o + d * to;
        if (h.y >= 0.0 && h.y <= H) {
            vec2 n = h.xz / RO;
            vec3 c = CUP * (0.55 + 0.45 * sat(dot(n, normalize(vec2(-0.6, -0.8)))));
            c = mix(c, vec3(0.75, 0.20, 0.14) * (0.6 + 0.4 * sat(-n.y - n.x + 0.3)), ease(0.06, 0.0, abs(h.y - 5.6) - 0.28));
            c += 0.35 * pow(sat(dot(n, normalize(vec2(-0.55, -0.83)))), 40.0);
            return vec4(c * (0.82 + 0.18 * sat(h.y / 2.0)), 1.0);
        }
    }
    return vec4(0.0);
}

/** Whether a ray meets the near side of the cup first, which hides whatever reaches down inside. */
bool nearWall(vec2 uv) {
    vec4 hit = traceCup(uv, 0.0, 0.0, 0.0);
    vec3 d = rayDir(uv);
    vec3 top = EYE + d * ((H - EYE.y) / d.y);
    float r = length(top.xz);
    return hit.a > 0.5 && ((r > R && r <= RO && top.x < 0.0) || r > RO);
}

/** How deep the water is in the two shots from the eye. */
float levelAt(float t) {
    if (t < 17.0) return 6.55 * ease(4.3, 10.0, t) * step(3.4, t);
    return 6.55 * (1.0 - ease(17.7, 20.0, t));
}

/** A glass jug that pours: `lip` is where the water leaves it. */
void jugPouring(inout vec3 c, vec2 p, vec2 lip, float side, float px) {
    vec2 q = rot(-0.75) * ((p - lip) * vec2(side, 1.0)) - vec2(0.085, -0.035);
    float jug = max(sdEll(q, vec2(0.085, 0.105)), q.y - 0.072);
    float spout = sdTaper(q, vec2(-0.05, 0.05), vec2(-0.084, 0.072), 0.022, 0.006);
    inked(c, mix(c, vec3(0.78, 0.92, 0.97), 0.65), min(min(jug, spout), abs(length(q - vec2(0.09, 0.0)) - 0.045) - 0.011), px);
    paint(c, vec3(0.38, 0.70, 0.88), max(jug + 0.012, (rot(0.75) * q).y - 0.015), px);
    paint(c, vec3(1.0), sdSeg(q, vec2(-0.050, -0.045), vec2(-0.050, 0.040)) - 0.006, px);
}

/** The bulb baster: a glass tube with a red rubber bulb, its tip at `tip`; `full` of water. */
void baster(inout vec3 c, vec2 p, vec2 tip, float full, float squeeze, float side, float px) {
    vec2 q = rot(0.55) * ((p - tip) * vec2(side, 1.0));
    float tube = sdTaper(q, vec2(0.0, 0.0), vec2(0.0, 0.25), 0.008, 0.022);
    inked(c, mix(c, vec3(0.85, 0.94, 0.98), 0.6), tube, px);
    paint(c, vec3(0.35, 0.68, 0.88), max(tube + 0.005, q.y - 0.24 * full), px);
    inked(c, vec3(0.80, 0.14, 0.12), sdEll(q - vec2(0.0, 0.295), vec2(0.048 - 0.018 * squeeze, 0.060)), px);
    paint(c, vec3(1.0, 0.6, 0.55), sdEll(q - vec2(-0.015, 0.310), vec2(0.008, 0.022)), px);
}

vec3 fromEye(vec2 p, float px, float t) {
    bool away = t >= 17.0;
    float level = levelAt(t);
    float pouring = away ? 0.0 : ease(4.1, 4.35, t) * (1.0 - ease(9.7, 10.0, t));
    float ripple = away ? 0.03 * ease(17.7, 18.0, t) * (1.0 - ease(20.0, 20.4, t)) : 0.13 * pouring + 0.07 * exp(-max(t - 10.0, 0.0) * 1.6) * step(10.0, t);

    vec3 c = wall(p, t);
    // the old woman across the table, her elbows out of the way of the cup
    vec2 g = p - vec2(0.02, 0.385 + 0.004 * sin(t * 2.0));
    float body = sdEll(g - vec2(0.0, -0.26), vec2(0.20, 0.235));
    inked(c, GREEN, body, px);
    inked(c, vec3(0.97, 0.92, 0.80), max(body, length(g - vec2(0.0, -0.035)) - 0.085), px);
    float watch = ease(8.0, 8.5, t);
    guestHead(c, rot(0.08 * sin(t * 0.9)) * (g - vec2(0.0, 0.07)) / 1.05, px, t, vec2(0.0, -0.9 + 0.8 * watch), 0.5 + 0.5 * watch,
              ease(10.3, 10.5, t) * (1.0 - ease(11.4, 11.6, t)));
    table(c, p, 0.115, px);
    // saucer
    vec2 base = onScreen(vec3(0.0));
    float saucer = sdEll(p - base - vec2(0.0, -0.005), vec2(0.47, 0.265));
    c *= 1.0 - 0.45 * sat(1.0 - sdEll(p - base - vec2(0.040, -0.040), vec2(0.47, 0.265)) / 0.06) * step(0.0, saucer);
    inked(c, CUP * 0.92, saucer, px);
    paint(c, vec3(0.75, 0.20, 0.14), abs(sdEll(p - base - vec2(0.0, -0.005), vec2(0.43, 0.238))) - 0.005, px);
    paint(c, CUP * 0.80, sdEll(p - base - vec2(0.02, -0.01), vec2(0.30, 0.17)), 0.05);
    vec2 ear = onScreen(vec3(0.0, 4.3, RO));
    inked(c, CUP * 0.88, abs(sdEll(p - ear - vec2(0.035, 0.0), vec2(0.078, 0.095))) - 0.022, px);

    float wide = onScreen(vec3(0.0, H, RO)).x + 0.02;
    if (abs(p.x) < wide && p.y > base.y - 0.30 && p.y < onScreen(vec3(RO, H, 0.0)).y + 0.02) {
        vec3 sum = vec3(0.0);
        for (float k = 0.0; k < 4.0; k++) {
            vec2 off = (vec2(mod(k, 2.0), floor(k / 2.0)) - 0.5) * px * 0.45;
            vec4 hit = traceCup(p + off, level, ripple, t);
            sum += mix(c, hit.rgb, hit.a);
        }
        c = sum * 0.25;
    }

    if (!away) {
        float come = ease(3.5, 4.1, t), go = ease(10.0, 10.7, t);
        vec2 lip = mix(vec2(-0.75, 0.55), vec2(-0.080, 0.215), come) + vec2(-0.55, 0.20) * go;
        if (pouring > 0.01) {
            vec2 hit = onScreen(vec3(-0.6, level + 0.1, -0.9));
            float u = sat((lip.y - p.y) / max(lip.y - hit.y, 0.01));
            float x = mix(lip.x, hit.x, sqrt(u)) + 0.004 * sin(p.y * 90.0 + t * 40.0);
            vec3 dry = c;
            float stream = max(abs(p.x - x) - 0.011 * pouring * (1.0 - 0.35 * u), max(p.y - lip.y, hit.y - p.y));
            paint(c, mix(c, vec3(0.55, 0.82, 0.97), 0.85), stream, px);
            paint(c, vec3(1.0), max(stream, abs(p.x - x + 0.004) - 0.002), px);
            for (float i = 0.0; i < 6.0; i++) {
                float a = fract(t * 3.0 + i * 0.37);
                vec2 drop = hit + vec2((hash(vec2(i, floor(t * 3.0))) - 0.5) * 0.12 * a, 0.10 * a * (1.0 - a));
                paint(c, vec3(0.90, 0.97, 1.0), length(p - drop) - 0.005 * (1.0 - a), px);
            }
            if (p.y < lip.y - 0.06 && nearWall(p)) c = dry;
        }
        if (t < 10.7) {
            vec2 hold = lip + (rot(0.75) * vec2(0.215, -0.035)) * vec2(-1.0, 1.0);
            arm(c, p, vec2(-0.17, 0.27), hold + vec2(-0.12, -0.05), hold + vec2(-0.04, -0.01), GREEN, px);
            jugPouring(c, p, lip, -1.0, px);
            hand(c, p, hold, -0.2, -1.0, SKIN_G, px);
        }
    } else {
        float come = ease(17.0, 17.6, t), go = ease(20.0, 20.5, t);
        // from the left, over the rim: nothing may stand between the eye and the coin
        vec2 tip = onScreen(vec3(-0.6, max(level - 0.5, 1.0), -2.4));
        tip = mix(vec2(-0.62, 0.30), tip, come * (1.0 - go));
        vec3 before = c;
        baster(c, p, tip, ease(17.7, 20.0, t), ease(17.4, 17.6, t) * (1.0 - ease(17.7, 20.0, t)), -1.0, px);
        vec2 hold = tip + (rot(-0.55) * vec2(-0.045, 0.285)) * vec2(-1.0, 1.0);
        arm(c, p, vec2(-0.66, 0.16), hold + vec2(-0.14, 0.0), hold + vec2(-0.045, 0.0), GREEN, px);
        hand(c, p, hold, -0.3, -1.0, SKIN_G, px);
        if (come * (1.0 - go) > 0.95 && p.y < hold.y - 0.07 && nearWall(p)) c = before;
    }
    return c;
}

// ---------------------------------------------------------------- the cut from the side

/** Centimeters of the cup to the screen, in the cut. */
vec2 cut(vec2 q) { return q * vec2(0.0455) + vec2(0.035, -0.320); }

/** Where on the surface the ray from the coin to the eye bends: the path of least time. */
float bendAt(vec2 from, vec2 to, float level) {
    float lo = -R, hi = R;
    for (int i = 0; i < 24; i++) {
        float m = 0.5 * (lo + hi);
        vec2 s = vec2(m, level);
        float slope = INDEX * normalize(s - from).x + normalize(s - to).x;
        if (slope > 0.0) hi = m; else lo = m;
    }
    return 0.5 * (lo + hi);
}

vec3 sideCut(vec2 p, float px, float t) {
    vec3 c = wall(p * 0.8 + vec2(0.0, 0.05), t) * 0.55 + vec3(0.02, 0.03, 0.08);
    float level = 6.55 * ease(13.1, 14.3, t);
    float wet = step(0.05, level);
    float k = 0.0455;
    vec2 eyeAt = vec2(-8.7, 7.0 + 5.2 * 0.966);
    waiterBody(c, (p - cut(eyeAt) - vec2(-0.050, -0.130)) / 0.95, px);
    table(c, p, cut(vec2(0.0, -0.35)).y, px);
    // the cup, cut open
    vec2 q = (p - cut(vec2(0.0))) / k;
    float water = max(abs(q.x) - R, max(-q.y, q.y - level - 0.05 * sin(q.x * 3.0 + t * 3.0)));
    c = mix(c, vec3(0.30, 0.66, 0.85), 0.55 * sat(0.5 - water * k / px) * wet);
    paint(c, vec3(0.75, 0.93, 1.0), (abs(q.y - level - 0.05 * sin(q.x * 3.0 + t * 3.0)) - 0.09) * k + max(abs(q.x) - R, 0.0) + (1.0 - wet), px);
    float walls = min(sdBox(vec2(abs(q.x) - 0.5 * (R + RO), q.y - 0.5 * (H - 0.35)), vec2(0.5 * (RO - R), 0.5 * (H + 0.35)), 0.15),
                      sdBox(q - vec2(0.0, -0.175), vec2(RO, 0.175), 0.1));
    inked(c, CUP, walls * k, px);
    // the coin, lying still
    inked(c, BRASS, sdBox(q - vec2(COIN.x, 0.17), vec2(COIN_R, 0.17), 0.07) * k, px);
    paint(c, vec3(1.0, 0.92, 0.6), sdBox(q - vec2(COIN.x, 0.27), vec2(COIN_R - 0.2, 0.04), 0.03) * k, px);

    // the waiter's eye, up and to the left, with his brow and his mustache
    vec2 e = p - cut(eyeAt);
    waiterHead(c, (e - vec2(-0.040, -0.010)) / 0.95, px, t, vec2(0.9, -0.9), 0.1, 0.6, 0.4, 0.0);
    vec2 seeFrom = cut(eyeAt) + vec2(0.012, -0.004);
    vec2 to = (seeFrom - cut(vec2(0.0))) / k;
    vec2 from = vec2(COIN.x, 0.35);

    // first the straight line, which ends in the wall
    float grow = ease(12.0, 13.0, t);
    vec2 dir = to - from;
    float hitT = (-R - from.x) / dir.x;
    vec2 hit = from + dir * hitT;
    vec2 end = from + dir * hitT * grow;
    float along = dot(p - cut(from), normalize(dir));
    paint(c, vec3(1.0, 0.35, 0.25), max(sdSeg(p, cut(from), cut(end)) - 0.0045, abs(fract(along * 28.0) - 0.5) / 28.0 - 0.011), px);
    float cross_ = ease(12.9, 13.1, t);
    vec2 x = p - cut(hit);
    inked(c, vec3(1.0, 0.25, 0.18), max(min(abs(x.x - x.y), abs(x.x + x.y)) * 0.707 - 0.008, length(x) - 0.038 * cross_) , px);

    // then the bent one, which clears the rim
    float xs = bendAt(from, to, level);
    vec2 s = vec2(xs, level);
    float g1 = ease(14.3, 14.9, t), g2 = ease(14.9, 15.5, t);
    vec2 a = cut(from), b = cut(s), d = seeFrom;
    float ray = sdSeg(p, a, mix(a, b, g1));
    if (g2 > 0.0) ray = min(ray, sdSeg(p, b, mix(b, d, g2)));
    if (g1 > 0.0) {
        paint(c, vec3(1.0, 0.95, 0.45) * 0.5, ray - 0.011, 0.012);
        paint(c, vec3(1.0, 0.95, 0.55), ray - 0.0045, px);
        // light on its way
        float l1 = length(b - a), l2 = length(d - b);
        for (float i = 0.0; i < 4.0; i++) {
            float u = fract(t * 0.55 + i * 0.25) * (l1 + l2);
            vec2 at = u < l1 ? mix(a, b, u / l1) : mix(b, d, (u - l1) / l2);
            if ((u < l1 * g1) || (u > l1 && u < l1 + l2 * g2)) paint(c, vec3(1.0), length(p - at) - 0.011, px);
        }
        paint(c, vec3(1.0), length(p - b) - 0.013 * ease(14.8, 15.0, t), px);
    }
    // the eye looks straight back along the last piece: there the coin seems to be
    float ghost = ease(15.7, 16.4, t);
    if (ghost > 0.0) {
        vec2 back = normalize(s - to);
        vec2 seen = s + back * length(from - s) * 0.80;
        float al = dot(p - b, normalize(b - d));
        paint(c, vec3(1.0, 0.95, 0.55), max(sdSeg(p, b, mix(b, cut(seen), ghost)) - 0.003, abs(fract(al * 30.0) - 0.5) / 30.0 - 0.009), px);
        vec2 v = (p - cut(seen)) / k;
        float coin = sdBox(v, vec2(COIN_R, 0.22), 0.1) * k;
        c = mix(c, BRASS, 0.45 * sat(0.5 - coin / px) * ghost);
        paint(c, vec3(1.0, 0.95, 0.6), abs(coin) - 0.003 + (1.0 - ghost), px);
    }
    return c;
}

// ---------------------------------------------------------------- the flowerpot and the other cups

vec3 flowerpot(vec2 p, float px, float t) {
    vec3 c = wall(p, t);
    vec2 her = p;
    // her body, down behind the table
    vec2 lap = her - vec2(0.33, 0.37);
    float body = sdEll(lap - vec2(0.02, -0.40), vec2(0.15, 0.31));
    inked(c, GREEN, body, px);
    inked(c, vec3(0.97, 0.92, 0.80), max(body, length(lap - vec2(0.0, -0.10)) - 0.07), px);
    table(c, p, -0.33, px);
    p.x += 0.08;
    float drink = ease(21.0, 21.7, t);
    // the flower lifts its head as the water reaches it
    vec2 base = vec2(0.02, -0.12), head = mix(vec2(0.19, 0.01), vec2(0.04, 0.22), drink * (1.0 + 0.15 * sin(drink * 3.14159)));
    vec2 knee = mix(vec2(0.07, 0.07), vec2(-0.005, 0.07), drink);
    inked(c, GREEN * 1.2, min(sdSeg(p, base, knee), sdSeg(p, knee, head)) - 0.011, px);
    inked(c, GREEN * 1.35, sdEll(rot(mix(-0.5, 0.45, drink)) * (p - vec2(-0.075, -0.05)), vec2(0.085, 0.028)), px);
    inked(c, GREEN * 1.1, sdEll(rot(mix(0.6, -0.35, drink)) * (p - vec2(0.105, -0.07)), vec2(0.085, 0.028)), px);
    vec2 h = p - head;
    float ang = atan(h.y, h.x) + 0.2 * sin(t * 1.5);
    inked(c, vec3(1.0, 0.62, 0.70), length(h) - 0.075 - 0.022 * cos(7.0 * ang) * (0.5 + 0.5 * drink), px);
    inked(c, BRASS, length(h) - 0.034, px);
    float pot = max(sdBox(p - vec2(0.02, -0.23), vec2(0.115 + (p.y + 0.23) * 0.22, 0.105), 0.015), -1.0);
    inked(c, vec3(0.80, 0.36, 0.18) * (1.0 - 0.25 * ease(0.02, 0.12, p.x)), pot, px);
    inked(c, vec3(0.86, 0.42, 0.22), sdBox(p - vec2(0.02, -0.122), vec2(0.152, 0.022), 0.01), px);
    paint(c, vec3(0.22, 0.12, 0.08), sdEll(p - vec2(0.02, -0.103), vec2(0.125, 0.010)), px);
    float squirt = ease(20.6, 20.75, t) * (1.0 - ease(21.5, 21.7, t));
    vec2 tip = vec2(-0.085, 0.085);
    if (squirt > 0.0) {
        float u = sat((p.x - tip.x) / 0.095);
        float y = tip.y - 0.015 * u - 0.175 * u * u;
        paint(c, vec3(0.60, 0.86, 1.0), max(abs(p.y - y) * 0.6 - 0.007 * squirt, max(tip.x - p.x, p.x - tip.x - 0.095)), px);
    }
    // her shoulders behind the table, and the head above them
    vec2 g = her - vec2(0.33, 0.37);
    baster(c, p, tip, 1.0 - ease(20.6, 21.6, t), squirt, -1.0, px);
    vec2 hold = tip + (rot(-0.55) * vec2(-0.045, 0.285)) * vec2(-1.0, 1.0);
    arm(c, p, vec2(-0.55, 0.12), hold + vec2(-0.14, -0.06), hold + vec2(-0.045, 0.0), GREEN, px);
    hand(c, p, hold, -0.3, -1.0, SKIN_G, px);
    guestHead(c, g, px, t, vec2(-0.9, -0.6), 0.9, ease(21.8, 22.0, t));
    return c;
}

/** How far along the row of cups he is, in cups: he steps, pours, looks, and steps on. */
float station(float t) { return ease(23.2, 23.55, t) + ease(24.6, 25.0, t); }

vec3 rounds(vec2 p, float px, float t) {
    vec3 c = wall(p, t);
    float s = station(t);
    bool pot = t > 24.6;
    float local = t < 23.2 ? t - 22.0 : t < 24.6 ? t - 23.4 : t - 25.0;
    float pour = ease(0.05, 0.2, local) * (1.0 - ease(0.55, 0.7, local));
    float peer = ease(0.55, 0.8, local) * (1.0 - ease(1.05, 1.2, local) * (1.0 - step(24.6, t)));
    const float STEP = 0.40;
    float cross_eye = ease(27.85, 28.1, t);
    float dive = ease(25.9, 26.35, t);
    float tiptoe = pot ? ease(25.0, 25.5, t) : 0.0;
    float at = -0.17;
    // at the pot he goes up on his toes, then right down over its rim
    vec2 w = p - vec2(at + 0.02 * peer + 0.07 * tiptoe + 0.23 * dive, 0.20 - 0.14 * peer * (1.0 - tiptoe) + 0.06 * tiptoe - 0.29 * dive + 0.008 * sin(t * 6.0) + 0.05 * cross_eye);
    waiterBody(c, rot(0.10 * peer + 0.15 * dive) * w, px);
    waiterHead(c, rot(0.25 * peer * (1.0 - cross_eye) + 0.12 * dive) * (w - vec2(0.035 * peer * (1.0 - dive), 0.125)), px, t,
               mix(vec2(0.9, -0.9), vec2(0.0, -0.1), cross_eye), mix(0.6, 1.0, peer), 0.8, 0.7 * peer, 0.0);
    table(c, p, -0.335, px);
    // the row: three cups, then the soup pot, sliding past as he moves along
    float x0 = 0.11;
    for (float i = 0.0; i < 2.0; i++) {
        vec2 at_ = vec2(x0 + (i - s) * STEP, -0.245);
        smallCup(c, (p - at_) / 1.25, 0.0, 0.8, px / 1.25);
        float had = i < s - 0.5 || (i == floor(s + 0.01) && local > 0.3) ? 1.0 : 0.0;
        paint(c, vec3(0.38, 0.70, 0.88), max(sdEll(p - at_ - vec2(0.0, 0.056), vec2(0.072, 0.032)), -had + 0.5), px);
    }
    vec2 lip = vec2(x0 - 0.02, -0.04 + 0.11 * tiptoe + (pot ? 0.04 : 0.0));
    lip += vec2(0.55, 0.0) * dive;
    lip.y -= 0.04 * pour;
    if (pour > 0.1) {
        float x = lip.x + 0.01 * sin(p.y * 60.0 + t * 30.0);
        float stream = max(abs(p.x - x) - 0.009 * pour, max(p.y - lip.y, -0.20 - p.y + (pot ? -0.09 : 0.0)));
        if (!pot || p.y > -0.11) paint(c, vec3(0.60, 0.86, 1.0), stream, px);
    }
    vec2 hold = lip + rot(0.75) * vec2(0.215, -0.035);
    vec2 potAt = vec2(x0 + (2.0 - s) * STEP + 0.05, -0.19);
    // what he hopes to find, over his head
    float hope = ease(22.4, 22.7, t) * (1.0 - ease(27.2, 27.4, t));
    vec2 dream = p - vec2(0.215 + 0.06 * dive, 0.470 - 0.050 * dive + 0.008 * sin(t * 2.5));
    for (float i = 0.0; i < 2.0 && hope > 0.01; i++) inked(c, vec3(1.0), length(dream - vec2(-0.125 + 0.035 * i, -0.095 + 0.030 * i)) - (0.010 + 0.007 * i) * hope, px);
    if (hope > 0.01) inked(c, vec3(1.0), sdEll(dream, vec2(0.092, 0.070) * hope), px);
    if (hope > 0.5) {
        inked(c, BRASS, length(dream) - 0.043, px);
        paint(c, BRASS * 0.40, min(sdSeg(dream, vec2(0.004, -0.022), vec2(0.004, 0.022)), sdSeg(dream, vec2(0.004, 0.022), vec2(-0.012, 0.008))) - 0.006, px);
    }
    vec2 right = p - w + vec2(0.11, -0.05), left = p - w + vec2(-0.11, -0.05);
    // at the pot both hands leave their work and take it by its handles
    hold = mix(hold, potAt + vec2(0.21, 0.02), dive);
    // and then one hand stays out, open, behind him
    float ask = ease(26.55, 26.95, t);
    vec2 rest = mix(mix(vec2(-0.20, -0.29), potAt + vec2(-0.21, 0.02), dive), vec2(-0.135, -0.085), ask);
    arm(c, p, right, mix(right, hold, 0.55) + vec2(0.07, -0.10), hold + vec2(0.035, 0.0), vec3(0.97, 0.95, 0.90), px);
    jugPouring(c, p, lip, 1.0, px);
    arm(c, p, left, mix(rest + vec2(-0.14, 0.13), mix(left, rest, 0.5) + vec2(-0.08, -0.04), dive), rest + vec2(-0.035, 0.01), vec3(0.97, 0.95, 0.90), px);
    vec2 v = p - potAt;
    float belly = max(sdEll(v, vec2(0.19, 0.17)), v.y - 0.075);
    belly = max(belly, -v.y - 0.145);
    inked(c, vec3(0.55, 0.60, 0.68) * (0.8 + 0.4 * ease(0.05, -0.12, v.x)), belly, px);
    inked(c, vec3(0.70, 0.74, 0.82), sdBox(v - vec2(0.0, 0.080), vec2(0.20, 0.014), 0.012), px);
    paint(c, vec3(1.0), sdSeg(v, vec2(-0.13, -0.08), vec2(-0.14, 0.035)) - 0.008, px);
    inked(c, vec3(0.55, 0.60, 0.68), abs(length(vec2(abs(v.x) - 0.195, v.y - 0.02)) - 0.028) - 0.008, px);

    hand(c, p, hold, 0.2, 1.0, SKIN_W, px);
    if (ask < 0.5) hand(c, p, rest, 0.4, -1.0, SKIN_W, px);
    else openHand(c, p, rest, -1.0, SKIN_W, px);
    // she comes, and lays the coin in it
    float come = ease(26.7, 27.3, t);
    if (come > 0.0) {
        vec2 g = p - vec2(mix(-0.75, -0.305, come), 0.175);
        float body = sdEll(g - vec2(-0.02, -0.36), vec2(0.14, 0.28));
        vec3 behind = c;
        inked(c, GREEN, body, px);
        inked(c, vec3(0.97, 0.92, 0.80), max(body, length(g - vec2(0.0, -0.095)) - 0.07), px);
        if (p.y < -0.335) c = behind;
        guestHead(c, g, px, t, vec2(0.9, -0.5), 1.0, ease(28.1, 28.3, t));
        float lay = ease(27.3, 27.75, t), back = ease(27.9, 28.3, t);
        vec2 coin = mix(vec2(-0.215, 0.085), rest + vec2(-0.004, 0.006), lay) + vec2(mix(-0.45, 0.0, come), 0.0);
        vec2 fingers = mix(coin + vec2(-0.045, 0.030), vec2(-0.300, -0.015), back);
        arm(c, p, g + p - g + vec2(mix(-0.80, -0.365, come), 0.060), fingers + vec2(-0.12, -0.02), fingers + vec2(-0.035, 0.0), GREEN, px);
        inked(c, BRASS, length(p - coin) - 0.033, px);
        paint(c, BRASS * 0.40, min(sdSeg(p - coin, vec2(0.003, -0.017), vec2(0.003, 0.017)), sdSeg(p - coin, vec2(0.003, 0.017), vec2(-0.009, 0.006))) - 0.005, px);
        hand(c, p, fingers, 0.5, -1.0, SKIN_G, px);
        float shine = ease(27.75, 27.85, t) * (1.0 - ease(28.2, 28.5, t));
        for (float i = 0.0; i < 6.0; i++) {
            vec2 ray = vec2(cos(i * 1.047), sin(i * 1.047));
            paint(c, vec3(1.0, 0.93, 0.45), sdSeg(p - rest, ray * 0.060, ray * (0.060 + 0.035 * shine)) - 0.005 * shine, px);
        }
    }
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.3 / iResolution.x;
    vec3 c;
    if (t < 3.4) {
        float z = 1.0 + 0.03 * ease(0.0, 3.4, t);
        awning = 0.515;
        c = meeting(p / (1.30 * z) + vec2(0.012, -0.14), px / (1.30 * z), t);
    } else if (t < 11.4 || (t >= 17.0 && t < 20.5)) {
        c = fromEye(p, px, t);
    } else if (t < 17.0) {
        float z = 1.22 + 0.05 * ease(11.4, 17.0, t);
        c = sideCut((p - vec2(0.0, 0.03)) / z + vec2(-0.150, -0.055), px / z, t);
    } else if (t < 22.0) {
        c = flowerpot(p / 1.2, px / 1.2, t);
    } else {
        c = rounds(p / 1.18 - vec2(0.0, 0.07), px / 1.18, t);
    }
    c *= 1.0 - 0.14 * dot(p * vec2(1.0, 0.55), p * vec2(1.0, 0.55));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
