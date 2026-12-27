// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V169, "Two globes". She shakes a snow globe with a little man in it, and 1.5 s later it snows on her. Each world
// is drawn in its own units with the ground at `y = 0`, and both take the pose of one clock (`poseAt`), so what
// one does the other does. Inside a globe the other one is drawn at a smaller scale, and inside that one a third,
// without another globe. The one move without a cut draws his world with hers inside the globe he holds, at
// `INNER` of his size, and shrinks the camera's scale by a constant factor per second.

const vec3 LINE = vec3(0.13, 0.09, 0.17), SKIN = vec3(0.98, 0.76, 0.61), SNOW = vec3(0.93, 0.95, 1.0);
const vec3 SHADE = vec3(0.62, 0.66, 0.90), RED = vec3(0.86, 0.19, 0.17), BLUE = vec3(0.13, 0.40, 0.80);
const vec3 HAIR = vec3(0.24, 0.11, 0.09), AMBER = vec3(1.0, 0.74, 0.32);
const float INNER = 0.12, R = 6.0;
const vec2 MID = vec2(0.0, 3.6);
/** The other one's size inside a globe seen from outside, and the point of its world at the globe's center. */
const float SMALL = 0.22;
const vec2 HEART = vec2(0.4, 2.9);
/** When each shake happens; its snow falls `DELAY` seconds later. */
const vec4 SHAKES = vec4(0.3, 4.3, 6.2, 7.4);
const float DELAY = 1.5;

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float x) { return smoothstep(a, b, x); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453); }
float limb(vec2 p, vec2 a, vec2 b, float r) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / dot(ba, ba))) - r;
}
float taper(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
float ellipse(vec2 p, vec2 r) { return (length(p / r) - 1.0) * min(r.x, r.y); }
float box(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }
void fill(inout vec3 c, vec3 col, float d, float px) { c = mix(c, col, sat(0.5 - d / px)); }
/** A filled shape with a dark edge. */
void ink(inout vec3 c, vec3 col, float d, float px) {
    fill(c, LINE, d - 0.028, px);
    fill(c, col, d + 0.006, px);
}

struct Pose {
    vec2 hand;   // where the globe is, or the cup
    float bury;  // height of the drift around the person
    float angry, wide, open, smile, shake;
    vec2 look;
    float cup;
};

/** How hard the globe is being shaken at `t`. */
float shaking(float t) {
    float s = 0.0;
    for (int i = 0; i < 4; i++) {
        float a = t - SHAKES[i];
        s += ease(0.0, 0.15, a) * (1.0 - ease(0.7, 1.0, a));
    }
    return min(s, 1.0);
}

/** How many of the shakes' snow has arrived, a fraction while it falls. */
float arrived(float t, int i) { return ease(0.0, 0.9, t - SHAKES[i] - DELAY); }

Pose poseAt(float t) {
    Pose q;
    q.bury = 0.55 * arrived(t, 0) + 0.48 * arrived(t, 1) + 0.42 * arrived(t, 2) + 0.48 * arrived(t, 3);
    q.shake = shaking(t);
    float lift = ease(9.5, 10.5, t) * (1.0 - ease(16.3, 17.5, t));
    float rest = ease(16.3, 17.5, t);
    vec2 held = vec2(1.15, 1.75 + max(q.bury - 0.9, 0.0) * 0.8);
    // up first and then over, so that the globe goes past the face and not across it
    q.hand = vec2(mix(held.x, 0.05, lift * lift * lift), mix(held.y, 4.7, pow(lift, 0.6)));
    // wound back a little before the throw that never comes
    q.hand.x -= 0.25 * ease(10.6, 11.6, t) * (1.0 - ease(14.6, 15.4, t));
    q.hand = mix(q.hand, vec2(1.5, q.bury + 0.68), rest);
    q.hand += q.shake * vec2(0.13 * sin(t * 31.0), 0.17 * sin(t * 39.0 + 1.0));
    q.angry = ease(3.2, 4.2, t) * (1.0 - ease(14.6, 15.2, t));
    q.wide = max(ease(1.8, 2.0, t) * (1.0 - ease(3.0, 3.4, t)), ease(14.7, 15.1, t) * (1.0 - ease(16.6, 17.2, t)));
    q.open = 0.8 * q.wide + 0.7 * ease(9.8, 10.4, t) * (1.0 - ease(14.6, 15.2, t));
    q.smile = ease(17.3, 18.3, t) - 0.7 * q.angry + 0.3 * (1.0 - ease(1.6, 2.0, t));
    q.look = vec2(0.8, -0.2);
    q.look = mix(q.look, vec2(0.0, 1.0), ease(1.85, 2.0, t) * (1.0 - ease(3.0, 3.2, t)));
    q.look = mix(q.look, vec2(0.6, 0.9), lift);
    q.cup = step(22.9, t);
    if (q.cup > 0.5) {
        q.hand = vec2(0.95, q.bury + 0.42 + 0.5 * ease(23.4, 24.2, t) + 0.05 * sin(t * 2.2));
        q.smile = 1.0;
        q.open = 0.45 * ease(23.6, 24.2, t);
        q.look = vec2(0.5, 0.7 * ease(23.6, 24.4, t));
    }
    return q;
}

/** A mitten with its thumb up, `dir` pointing from the wrist to the fingers. */
void mitten(inout vec3 c, vec2 p, vec2 at, vec2 dir, vec3 col, float px) {
    vec2 n = vec2(-dir.y, dir.x) * (dir.x < 0.0 ? -1.0 : 1.0);
    ink(c, col * 0.75, limb(p, at + n * 0.08, at + dir * 0.1 + n * 0.23, 0.07), px);
    ink(c, col * 0.75, limb(p, at - dir * 0.02, at + dir * 0.13, 0.145), px);
}

void arm(inout vec3 c, vec2 p, vec2 s, vec2 h, vec3 col, float bend, float px) {
    vec2 d = h - s;
    float len = max(length(d), 0.01);
    vec2 elbow = s + d * 0.5 + vec2(d.y, -d.x) / len * bend * sqrt(max(1.0 - len * len / 6.5, 0.02));
    ink(c, col, min(taper(p, s, elbow, 0.19, 0.15), taper(p, elbow, h, 0.15, 0.12)), px);
    vec2 dir = normalize(h - elbow);
    fill(c, col * 0.6, limb(p, h - dir * 0.14, h - dir * 0.08, 0.12), px);
    mitten(c, p, h, dir, col, px);
}

/** How far the globe is up over the head, from 0 to 1; the arms then pass outside the head. */
float raised(Pose q) { return ease(2.6, 4.4, q.hand.y) * (1.0 - q.cup); }

/** Both arms of one person to what it holds; `shade` darkens the far one. */
void arms(inout vec3 c, vec2 p, Pose q, vec3 coat, int i, float px) {
    float up = raised(q);
    vec2 grip = q.cup > 0.5 ? vec2(-0.28, -0.1) : mix(vec2(-0.55, -0.45), vec2(-0.72, -0.5), up);
    if (i == 0) arm(c, p, mix(vec2(-0.3, 2.0), vec2(-0.5, 1.95), up), q.hand + grip, coat * 0.85, mix(0.5, -0.6, up), px);
    else arm(c, p, mix(vec2(0.34, 1.95), vec2(0.52, 1.95), up), q.hand + grip * vec2(-0.7 - 0.3 * up, 1.0), coat, mix(-0.35, 0.6, up), px);
}

/** A mug, steaming. */
void mug(inout vec3 c, vec2 p, vec3 col, float t, float px) {
    ink(c, col, abs(length(p - vec2(0.24, 0.02)) - 0.13) - 0.035, px);
    ink(c, col, box(p, vec2(0.2, 0.23)) - 0.03, px);
    fill(c, vec3(0.45, 0.22, 0.14), ellipse(p - vec2(0.0, 0.24), vec2(0.2, 0.05)), px);
    for (int i = 0; i < 2; i++) {
        float y = p.y - 0.34;
        float x = p.x - 0.09 * float(i * 2 - 1) - 0.06 * sin(y * 9.0 - t * 3.0 + float(i) * 2.0);
        c = mix(c, vec3(1.0), 0.6 * sat(1.0 - abs(x) / 0.035) * ease(0.0, 0.12, y) * (1.0 - ease(0.3, 0.65, y)));
    }
}

/**
 * One of the two, without arms: feet at the origin, about 3.5 high, turned a little to the right. `her` picks the
 * hair and coat, or the cap and coat.
 */
void body(inout vec3 c, vec2 p, bool her, Pose q, float t, float px) {
    vec3 coat = her ? RED : BLUE;
    float breath = 0.015 * sin(t * 2.6);
    // hair behind the head, ending in loose points
    if (her) {
        float sway = 0.06 * sin(t * 1.7);
        float d = min(taper(p, vec2(-0.2, 2.95), vec2(-0.55 + sway, 1.75), 0.45, 0.2), taper(p, vec2(-0.45, 2.3), vec2(-0.95 + sway, 1.9), 0.2, 0.01));
        d = min(d, taper(p, vec2(-0.4, 2.1), vec2(-0.5 + sway, 1.35), 0.18, 0.01));
        d = min(d, taper(p, vec2(0.0, 2.9), vec2(0.3 + sway * 0.5, 2.0), 0.4, 0.04));
        ink(c, HAIR, d, px);
    }
    ink(c, LINE * 1.6, min(taper(p, vec2(-0.25, 1.1), vec2(-0.34, 0.15), 0.19, 0.13), taper(p, vec2(0.2, 1.1), vec2(0.27, 0.15), 0.19, 0.13)), px);
    ink(c, coat * 0.45, min(limb(p, vec2(-0.38, 0.11), vec2(-0.18, 0.11), 0.12), limb(p, vec2(0.23, 0.11), vec2(0.48, 0.11), 0.12)), px);
    // coat, wider at the hem, lit from the window on the left
    float y = sat((p.y - 0.9) / 1.35);
    float torso = max(abs(p.x - 0.03 * (1.0 - y)) - mix(0.66, 0.38, y), abs(p.y - 1.5 - breath) - 0.64) - 0.1;
    ink(c, coat, torso, px);
    fill(c, coat * 0.72, max(torso + 0.02, -(p.x - 0.18 - 0.12 * (1.0 - y))), px);
    fill(c, coat * 0.55, limb(p, vec2(0.13, 2.05), vec2(0.2, 0.95), 0.012), px);
    for (int i = 0; i < 3; i++) ink(c, vec3(0.95, 0.85, 0.6), length(p - vec2(0.27, 1.85 - 0.3 * float(i))) - 0.04, px);
    vec2 h = p - vec2(0.02, 2.75 + breath);
    ink(c, SKIN * 0.88, limb(h, vec2(0.0, -0.45), vec2(0.0, -0.6), 0.15), px);
    ink(c, coat * 0.62, limb(p, vec2(-0.3, 2.17), vec2(0.34, 2.15), 0.11), px);
    ink(c, SKIN, length(h + vec2(0.45, 0.06)) - 0.13, px);
    float head = min(length(h * vec2(1.0, 0.97)) - 0.55, ellipse(h - vec2(0.1, -0.18), vec2(0.44, 0.4)));
    ink(c, SKIN, head, px);
    fill(c, SKIN * vec3(0.93, 0.80, 0.78), max(head + 0.02, length(h - vec2(-0.2, 0.2)) - 0.66) * -1.0 > 0.0 ? 1.0 : max(head + 0.02, 0.66 - length(h - vec2(0.2, 0.12))), px);
    fill(c, vec3(0.96, 0.52, 0.48), ellipse(h - vec2(-0.12, -0.17), vec2(0.13, 0.08)), 0.09);
    fill(c, vec3(0.96, 0.52, 0.48), ellipse(h - vec2(0.44, -0.17), vec2(0.09, 0.08)), 0.09);
    // blink on a cycle of its own, and not while surprised
    float blink = 1.0 - (1.0 - q.wide) * sat(1.0 - abs(fract(t * 0.31 + (her ? 0.0 : 0.02)) - 0.5) * 40.0);
    for (int i = 0; i < 2; i++) {
        float side = float(i);
        // wide eyes sit higher, clear of the nose
        vec2 e = h - vec2(0.04 + 0.32 * side, 0.02 + 0.055 * q.wide);
        vec2 er = vec2(0.105 - 0.012 * side, (0.12 + 0.045 * q.wide) * blink + 0.012);
        float eye = ellipse(e, er);
        ink(c, vec3(1.0), eye, px);
        vec2 iris = e - q.look * vec2(0.04, 0.045);
        fill(c, LINE, max(length(iris) - (0.072 - 0.012 * q.wide), eye), px);
        fill(c, vec3(1.0), max(length(iris - vec2(-0.02, 0.025)) - 0.022, eye), px);
        fill(c, LINE, max(abs(ellipse(e, er + 0.012)) - 0.018, -e.y + er.y * 0.3), px);
        // brows: the inner ends drop in anger and rise in surprise
        float inner = side < 0.5 ? 1.0 : -1.0;
        vec2 b = h - vec2(0.04 + 0.32 * side, 0.21 + 0.07 * q.wide);
        fill(c, HAIR, limb(b, vec2(inner * 0.1, -0.075 * q.angry + 0.02 * q.wide), vec2(-inner * 0.1, 0.035 * q.angry), 0.026), px);
    }
    ink(c, SKIN * vec3(1.0, 0.93, 0.9), ellipse(h - vec2(0.3, -0.14), vec2(0.09, 0.07)), px);
    vec2 m = h - vec2(0.2, -0.33);
    float mouth = max(abs(m.y - q.smile * (m.x * m.x * 3.2 - 0.03)) - 0.02, abs(m.x) - 0.13);
    if (q.open > 0.1) mouth = ellipse(m, vec2(0.085, 0.11 * q.open));
    fill(c, vec3(0.45, 0.10, 0.14), mouth, px);
    if (her) {
        // bangs with a parting, and two strands that move late
        float bangs = max(length(h - vec2(-0.03, 0.05)) - 0.61, 0.25 + 0.08 * q.wide + 0.09 * sin(h.x * 9.0 + 1.0) - 0.22 * h.x - h.y);
        bangs = min(bangs, taper(h, vec2(-0.45, 0.3), vec2(-0.47, -0.25), 0.14, 0.02));
        ink(c, HAIR, bangs, px);
        fill(c, HAIR * 2.0, max(abs(length(h - vec2(0.0, -0.05)) - 0.55) - 0.012, max(0.3 - h.y, h.x - 0.1)), px);
        float sway = 0.04 * sin(t * 3.0) + q.shake * 0.05 * sin(t * 20.0);
        fill(c, HAIR, taper(h, vec2(0.38, 0.38), vec2(0.6 + sway, -0.08), 0.035, 0.004), px);
        fill(c, HAIR, taper(h, vec2(-0.1, 0.6), vec2(0.2 + sway, 0.82), 0.03, 0.003), px);
        vec2 knot = h - vec2(-0.38, 0.5);
        ink(c, RED, min(ellipse(knot - vec2(-0.13, 0.06), vec2(0.14, 0.1)), ellipse(knot - vec2(0.12, 0.09), vec2(0.13, 0.095))), px);
        ink(c, RED * 0.75, length(knot - vec2(0.0, 0.04)) - 0.06, px);
    } else {
        ink(c, vec3(0.55, 0.33, 0.17), min(taper(h, vec2(-0.42, 0.25), vec2(-0.45, -0.12), 0.13, 0.03), taper(h, vec2(0.2, 0.35), vec2(0.5, 0.2), 0.1, 0.01)), px);
        float cap = max(length(h - vec2(-0.02, 0.1)) - 0.6, 0.31 + 0.05 * h.x - h.y);
        ink(c, BLUE, cap, px);
        ink(c, BLUE * 0.65, limb(h, vec2(-0.5, 0.34), vec2(0.46, 0.39), 0.085), px);
        ink(c, BLUE * 0.65, taper(h, vec2(0.4, 0.37), vec2(0.82, 0.31), 0.07, 0.035), px);
        vec2 bob = h - vec2(-0.12 + 0.03 * sin(t * 4.0), 0.76);
        ink(c, BLUE * 1.25, length(bob) - 0.16 - 0.018 * sin(atan(bob.y, bob.x) * 11.0), px);
    }
}

/** The height of the drift at `x`, a mound around the person at the origin. */
float drift(float x, float bury) {
    float hump = exp(-x * x / 5.5);
    return 0.12 + 0.07 * sin(x * 1.9 + 0.6) + bury * (hump * 0.85 + 0.15) + 0.05 * sin(x * 4.3) * sat(bury);
}

void snowfall(inout vec3 c, vec2 p, float t, float amount, float wild, float px) {
    for (int k = 0; k < 3; k++) {
        float fk = float(k);
        vec2 s = p * (1.1 + 0.55 * fk);
        s.x += 0.28 * sin(t * 1.3 + s.y * 0.8 + fk * 2.0) + wild * 0.9 * sin(t * 6.0 + s.y * 2.0);
        s.y += t * (0.8 + 0.25 * fk) + fk * 7.3;
        vec2 cell = floor(s), f = fract(s) - 0.5;
        float h = hash(cell + fk * 17.0);
        if (h > amount) continue;
        vec2 o = vec2(hash(cell + 1.7), hash(cell + 3.1)) - 0.5;
        float r = 0.05 + 0.05 * hash(cell + 5.0);
        fill(c, SNOW, length(f - o * 0.6) - r, max(px * (1.1 + 0.55 * fk), 0.02 * fk));
    }
}

/** The snow of one shake, coming down on the person in a heap. */
void dump(inout vec3 c, vec2 p, float t, float px) {
    for (int i = 0; i < 4; i++) {
        float a = t - SHAKES[i] - DELAY;
        if (a < -0.25 || a > 1.3) continue;
        for (int j = 0; j < 46; j++) {
            vec2 h = vec2(hash(vec2(float(j), float(i))), hash(vec2(float(i) + 9.0, float(j))));
            float fall = a + 0.25 - h.y * 0.55;
            vec2 at = vec2((h.x - 0.5) * 3.0, 7.0 + h.y - fall * fall * 11.0 - fall * 3.0);
            if (at.y < 0.2 || fall < 0.0) continue;
            fill(c, SNOW, length((p - at) * vec2(1.0, 0.75)) - 0.07 - 0.13 * h.x * h.y, px);
        }
    }
}

/** How thickly it snows over the person: the shakes that have arrived and not yet worn off. */
float weather(float t) {
    float s = 0.0;
    for (int i = 0; i < 4; i++) s += arrived(t, i) * (0.3 + 0.1 * float(i));
    return (0.04 + min(s, 0.85)) * (1.0 - 0.95 * ease(17.4, 18.2, t));
}

/** Everything behind the person: the sky, the hills, the house with smoke, the fir, and the fence. */
vec3 scenery(vec2 p, bool her, float t, float px) {
    vec3 c = mix(vec3(0.93, 0.66, 0.62), vec3(0.40, 0.47, 0.76), ease(0.3, 4.0, p.y));
    c = mix(c, vec3(0.13, 0.17, 0.40), ease(3.5, 9.5, p.y));
    for (int i = 0; i < 2; i++) {
        float fi = float(i);
        float top = 2.2 - 0.9 * fi + 0.35 * sin(p.x * (0.7 + 0.4 * fi) + 2.0 * fi + (her ? 0.0 : 1.5));
        fill(c, mix(vec3(0.46, 0.47, 0.72), vec3(0.56, 0.58, 0.83), fi), p.y - top, px);
    }
    for (int i = 0; i < 5; i++) {
        vec2 w = p - vec2(float(i) * 1.7 - 3.1, 1.55 + 0.35 * sin(float(i) * 4.0));
        fill(c, vec3(0.30, 0.30, 0.54), min(box(w, vec2(0.22, 0.14)), max(abs(w.x) * 0.7 + w.y - 0.34, 0.12 - w.y)), px);
        fill(c, AMBER, box(w - vec2(0.04, -0.01), vec2(0.045, 0.05)), px);
    }
    vec2 o = p - vec2(-2.15, 0.0);
    vec3 roof = her ? RED * 0.72 : BLUE * 0.7;
    ink(c, vec3(0.45, 0.33, 0.40), box(o - vec2(-0.62, 3.6), vec2(0.17, 0.45)), px);
    for (int i = 0; i < 4; i++) {
        float a = fract(t * 0.17 + float(i) * 0.25);
        vec2 puff = o - vec2(-0.62 + a * 0.6 + 0.1 * sin(a * 9.0), 4.15 + a * 1.9);
        c = mix(c, vec3(0.85, 0.82, 0.92), 0.55 * (1.0 - a) * sat(1.0 - length(puff) / (0.12 + 0.3 * a)));
    }
    ink(c, vec3(0.66, 0.50, 0.52), box(o - vec2(0.0, 1.45), vec2(1.15, 1.45)), px);
    for (int i = 1; i < 7; i++) fill(c, vec3(0.54, 0.39, 0.45), box(o - vec2(0.0, 0.4 * float(i)), vec2(1.12, 0.012)), px);
    float eaves = max(abs(o.x) * 0.72 + o.y - 3.95, 2.72 - o.y);
    ink(c, roof, eaves, px);
    ink(c, SNOW, max(eaves, -(abs(o.x) * 0.72 + o.y - 3.65 - 0.07 * sin(o.x * 9.0))), px);
    vec2 w = o - vec2(0.3, 1.75);
    float flicker = 1.0 + 0.04 * sin(t * 7.0) * sin(t * 3.1);
    c += AMBER * 0.22 * flicker * exp(-dot(w, w) * 1.6);
    ink(c, AMBER * flicker, box(w, vec2(0.42, 0.45)), px);
    fill(c, vec3(0.45, 0.25, 0.22), min(box(w, vec2(0.025, 0.45)), box(w, vec2(0.42, 0.025))), px);
    // his window shows her red roof
    if (!her) fill(c, RED * 0.8, max(abs(w.x + 0.2) * 0.8 + w.y - 0.3, 0.06 - w.y), px);
    ink(c, SNOW, box(w + vec2(0.0, 0.5), vec2(0.5, 0.05)) - 0.02, px);
    vec2 f = p - vec2(2.55, 0.0);
    float sway = 0.03 * sin(t * 0.9) * f.y / 3.0;
    ink(c, vec3(0.30, 0.20, 0.22), box(f - vec2(0.0, 0.3), vec2(0.1, 0.35)), px);
    for (int i = 0; i < 4; i++) {
        float y = f.y - 0.55 - 0.55 * float(i), half_ = 0.9 - 0.17 * float(i);
        float d = max(abs(f.x - sway * float(i)) - half_ * (1.0 - y / 0.95), max(-y - 0.05 * sin(f.x * 13.0), y - 0.95));
        ink(c, vec3(0.16, 0.36, 0.38) * (1.0 - 0.06 * float(i)), d, px);
        fill(c, SNOW, max(d + 0.03, 0.42 - y + 0.08 * sin(f.x * 11.0)), px);
    }
    for (int i = 0; i < 9; i++) {
        vec2 s = p - vec2(-0.9 + 0.62 * float(i), 0.55);
        s.x += s.y * (i == 6 ? 0.45 : 0.04 * sin(float(i) * 7.0));
        if (i > 0 && i < 4) continue;
        ink(c, vec3(0.45, 0.30, 0.30), box(s, vec2(0.055, 0.42 + 0.05 * sin(float(i) * 3.0))), px);
        fill(c, SNOW, ellipse(s - vec2(0.0, 0.47 + 0.05 * sin(float(i) * 3.0)), vec2(0.1, 0.07)), px);
    }
    return c;
}

/** The base and the glass of a globe over whatever was drawn inside it. */
void glass(inout vec3 c, vec2 d, float r, float px) {
    float l = length(d);
    c = mix(c, vec3(0.75, 0.85, 1.0), 0.22 * ease(0.72, 1.0, l / r) * step(l, r));
    fill(c, LINE, abs(l - r) - 0.022 * max(r, 0.6), px);
    float a = atan(d.y, d.x);
    fill(c, vec3(1.0), max(abs(l - r * 0.86) - r * 0.022, abs(a - 2.45) - 0.42), px);
    fill(c, vec3(1.0), length(d - r * 0.86 * vec2(cos(1.72), sin(1.72))) - r * 0.028, px);
}

void stand(inout vec3 c, vec2 d, float r, vec3 col, float px) {
    float y = -d.y - r * 0.9;
    ink(c, col * 0.55, max(abs(d.x) - r * (0.62 + 0.5 * y / r), abs(y - r * 0.13) - r * 0.16), px);
    fill(c, vec3(0.95, 0.8, 0.45), max(abs(d.x) - r * (0.6 + 0.5 * y / r), abs(y - r * 0.04) - r * 0.018), px);
}

/**
 * The smallest world, seen through a small globe: the person of `her`, buried as deep, holding up what the other
 * holds, with a dot of the other color in it and no world of its own.
 */
vec3 tiny(vec2 p, bool her, Pose q, float t, float px) {
    // a plain sky, so that the little one stands out
    vec3 c = mix(vec3(0.93, 0.72, 0.70), vec3(0.22, 0.28, 0.58), ease(0.5, 6.0, p.y));
    body(c, p, her, q, t, px);
    fill(c, SNOW, p.y - drift(p.x, q.bury), px);
    if (q.cup > 0.5) {
        mug(c, (p - q.hand) / 1.3, her ? RED : BLUE, t, px);
    } else {
        vec2 d = p - q.hand;
        stand(c, d, 0.62, her ? BLUE : RED, px);
        fill(c, vec3(0.45, 0.56, 0.85), length(d) - 0.62, px);
        vec3 other = her ? BLUE : RED;
        fill(c, other, taper(d, vec2(0.0, -0.3), vec2(0.0, -0.02), 0.2, 0.13), px);
        fill(c, SKIN, length(d - vec2(0.0, 0.17)) - 0.15, px);
        fill(c, her ? BLUE : HAIR, max(length(d - vec2(0.0, 0.2)) - 0.18, 0.2 - d.y), px);
        fill(c, SNOW, max(length(d) - 0.6, d.y + 0.25), px);
        glass(c, d, 0.62, px);
    }
    vec3 coat = her ? RED : BLUE;
    float low = drift(p.x, q.bury) - p.y - 0.04;
    vec3 under = c;
    arms(c, p, q, coat, 0, px);
    arms(c, p, q, coat, 1, px);
    c = mix(c, under, sat(0.5 - (-low) / px));
    snowfall(c, p, t, weather(t), 0.0, px);
    return c;
}

/**
 * A whole world: `her` or his, with the other one in the globe in its hands. `deeper` is false inside a globe,
 * where the globe's content is the smallest world.
 */
void world(inout vec3 c, vec2 p, bool her, Pose q, float t, float px) {
    c = scenery(p, her, t, px);
    body(c, p, her, q, t, px);
    // contact shadow of the person on the ground
    if (q.bury < 0.3) c = mix(c, SHADE * 0.7, 0.5 * sat(1.0 - length((p - vec2(0.05, 0.1)) * vec2(1.0, 5.0)) / 0.9));
    float top = drift(p.x, q.bury);
    vec3 snow = mix(SNOW, SHADE, sat((top - p.y) * 0.4 + 0.12 * sin(p.x * 2.7 + p.y * 4.0)));
    snow = mix(snow, SHADE * 0.9, 0.6 * sat(1.0 - length((p - vec2(0.15, top - 0.18)) * vec2(0.9, 3.0))) * step(0.3, q.bury));
    fill(c, LINE, p.y - top - 0.025, px);
    fill(c, snow, p.y - top, px);
    vec3 coat = her ? RED : BLUE;
    vec3 under = c;
    if (q.cup > 0.5) mug(c, (p - q.hand) / 1.3, coat, t, px / 1.3);
    else {
        vec2 d = p - q.hand;
        stand(c, d, 0.72, her ? BLUE : RED, px);
    }
    // the arms come up out of the drift
    vec3 held = c;
    arms(c, p, q, coat, 0, px);
    c = mix(c, held, sat(0.5 - (p.y - top + 0.03) / px));
    if (q.cup < 0.5) {
        vec2 d = p - q.hand;
        if (length(d) < 0.73) {
            vec3 inside = tiny(d / SMALL + HEART, !her, q, t, px / SMALL);
            // the little one is tossed about while the globe is shaken
            if (q.shake > 0.0) snowfall(inside, d / SMALL, t * 4.0, q.shake * 0.8, q.shake, px / SMALL);
            fill(c, inside, length(d) - 0.72, px);
        }
        glass(c, d, 0.72, px);
    } else {
        // her globe rests in the snow beside her, with him and his cup
        vec2 d = p - vec2(2.0, q.bury + 0.55);
        stand(c, d, 0.6, BLUE, px);
        if (length(d) < 0.61) fill(c, tiny(d / 0.18 + HEART, !her, q, t, px / 0.18), length(d) - 0.6, px);
        glass(c, d, 0.6, px);
    }
    vec3 before = c;
    arms(c, p, q, coat, 1, px);
    c = mix(c, before, sat(0.5 - (p.y - top + 0.03) / px));
    // the drift closes around the arms
    fill(c, snow, max(limb(p, vec2(-0.55, top - 0.04), vec2(-0.2, top - 0.02), 0.07), -q.bury + 0.75), px);
    dump(c, p, t, px);
    snowfall(c, p, t, weather(t), 0.0, px);
}

/** The opening: the globe in close-up, her face behind it and bent in its glass. */
vec3 opening(vec2 uv, float t, float px) {
    Pose q = poseAt(t);
    float shake = q.shake;
    vec2 g = vec2(-0.02, -0.12) + shake * vec2(0.03 * sin(t * 31.0), 0.035 * sin(t * 39.0));
    float r = 0.40;
    vec2 d = uv - g;
    bool inGlass = length(d) < r;
    // her face, large; the glass shows it magnified and bowed
    vec2 b = inGlass ? d * (0.62 + 0.25 * dot(d, d) / (r * r)) + g + vec2(0.05, 0.05) : uv;
    vec2 face = b * 2.6 + vec2(0.0, 2.55);
    vec3 c = scenery(b * 4.0 + vec2(0.3, 3.2), true, t, px * 4.0);
    q.look = vec2(0.0, -0.7);
    q.smile = 0.7;
    q.shake = 0.0;
    body(c, face, true, q, t, px * 2.6);
    if (inGlass) {
        c = mix(c, vec3(0.45, 0.58, 0.95), 0.18);
        vec2 s = d / r;
        float sp = px / r;
        float lean = 0.08 * shake * sin(t * 17.0);
        ink(c, vec3(0.34, 0.22, 0.20), box(s - vec2(0.27 + lean * (s.y + 0.6), -0.32), vec2(0.05, 0.3)), sp);
        for (int i = 0; i < 3; i++) {
            vec2 f = s - vec2(0.27 + lean * (1.0 + float(i) * 0.5), -0.22 + 0.23 * float(i));
            float tri = max(abs(f.x) - (0.34 - 0.07 * float(i)) * (1.0 - f.y / 0.34), max(-f.y, f.y - 0.34));
            ink(c, vec3(0.16, 0.42, 0.38), tri, sp);
            fill(c, SNOW, max(tri + 0.02, 0.17 - f.y), sp);
        }
        // the little man, hugging the trunk, his feet off the ground while the globe shakes
        vec2 m = s - vec2(-0.08, -0.62 + 0.18 * shake);
        float tip = 0.55 * shake * (0.7 + 0.3 * sin(t * 13.0));
        m = mat2(cos(tip), sin(tip), -sin(tip), cos(tip)) * m;
        Pose his = q;
        his.wide = 1.0;
        his.open = 0.9;
        his.look = vec2(-0.2, 0.6);
        vec2 mp = m / 0.2;
        body(c, mp, false, his, t, sp / 0.2);
        arm(c, mp, vec2(-0.3, 2.0), vec2(1.9 - lean, 2.0), BLUE * 0.85, 0.2, sp / 0.2);
        arm(c, mp, vec2(0.34, 1.9), vec2(1.95 - lean, 1.55), BLUE, -0.15, sp / 0.2);
        fill(c, mix(SNOW, SHADE, sat(-s.y - 0.7)), s.y + 0.66 - 0.04 * sin(s.x * 7.0), sp);
        snowfall(c, s * 5.0, t * (1.0 + 2.0 * shake), 0.2 + 0.6 * shake, shake, sp * 5.0);
    }
    stand(c, d, r, RED, px);
    glass(c, d, r, px);
    mitten(c, uv * 3.4, (g + vec2(-0.36, -0.42)) * 3.4, normalize(vec2(1.0, 0.25)), RED, px * 3.4);
    mitten(c, uv * 3.4, (g + vec2(0.36, -0.42)) * 3.4, normalize(vec2(-1.0, 0.25)), RED, px * 3.4);
    snowfall(c, uv * 6.0, t, 0.12, 0.0, px * 6.0);
    return c;
}

/** Her garden through a camera centered at `center`, `w` units wide; the last shot adds the hand in the sky. */
vec3 garden(vec2 uv, vec2 center, float w, float t) {
    float px = w / iResolution.x * 1.2;
    vec2 p = center + uv * w;
    vec3 c;
    Pose q = poseAt(t);
    world(c, p, true, q, t, px);
    if (t > 23.0) {
        // the very large cup above her roof, in the same color and shape as his
        float in_ = ease(23.2, 24.6, t);
        vec2 at = vec2(-0.2, mix(9.0, 5.55, in_) + 0.07 * sin(t * 1.4));
        vec2 k = (p - at) / 2.3;
        vec3 big = c;
        mug(big, k, BLUE, t * 0.5, px / 2.3);
        arm(big, k, vec2(-2.4, 0.9), vec2(-0.3, -0.08), BLUE, 0.25, px / 2.3);
        c = mix(c, big, 0.93);
    }
    return c;
}

/** The one move: his world, with hers in the globe he is setting down, from inside hers out to him. */
vec3 pull(vec2 uv, float t) {
    float u = ease(18.7, 22.0, t);
    Pose q = poseAt(t);
    float herWidth = 5.4;
    float w = herWidth * INNER * pow(5.3 / (herWidth * INNER), u);
    vec2 cHer = vec2(0.45, 3.0);
    vec2 a = q.hand + (cHer - MID) * INNER, b = vec2(0.6, q.bury + 0.9);
    vec2 center = mix(a, b, (w - herWidth * INNER) / (5.3 - herWidth * INNER));
    float px = w / iResolution.x * 1.2;
    vec2 p = center + uv * w;
    vec3 c;
    vec2 d = p - q.hand;
    float l = length(d);
    if (l < R * INNER - 0.02) {
        world(c, d / INNER + MID, true, q, t, px / INNER);
        if (u > 0.0) glass(c, d, R * INNER, px);
        return c;
    }
    c = scenery(p, false, t, px);
    body(c, p, false, q, t, px);
    float top = drift(p.x, q.bury);
    vec3 snow = mix(SNOW, SHADE, sat((top - p.y) * 0.4 + 0.12 * sin(p.x * 2.7 + p.y * 4.0)));
    fill(c, LINE, p.y - top - 0.025, px);
    fill(c, snow, p.y - top, px);
    stand(c, d, R * INNER, BLUE, px);
    if (l < R * INNER + 0.05) {
        vec3 inside;
        world(inside, d / INNER + MID, true, q, t, px / INNER);
        fill(c, inside, l - R * INNER, px);
    }
    glass(c, d, R * INNER, px);
    vec3 before = c;
    arms(c, p, q, BLUE, 0, px);
    arms(c, p, q, BLUE, 1, px);
    c = mix(c, before, sat(0.5 - (p.y - top + 0.03) / px));
    snowfall(c, p, t, weather(t), 0.0, px);
    return c;
}

void mainImage(out vec4 color, in vec2 frag) {
    float t = iTime;
    vec2 uv = (frag - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.3 / iResolution.x;
    vec3 c;
    if (t < 1.75) {
        c = opening(uv * (1.0 - 0.04 * t), t, px);
    } else if (t < 4.1) {
        c = garden(uv, vec2(0.25, 2.75), 6.0 - 0.12 * (t - 1.75), t);
    } else if (t < 9.3) {
        float k = ease(4.1, 9.3, t);
        c = garden(uv, mix(vec2(0.45, 2.7), vec2(0.45, 2.8), k), mix(4.7, 4.3, k), t);
    } else if (t < 12.0) {
        c = garden(uv, vec2(mix(0.35, 0.1, ease(9.5, 10.5, t)), mix(2.8, 3.45, ease(9.5, 10.5, t))), 4.6 - 0.1 * (t - 9.3), t);
    } else if (t < 14.75) {
        // close on the lifted globe, then closer
        vec2 g = poseAt(t).hand;
        float k = ease(12.2, 13.6, t);
        c = garden(uv, g + vec2(0.0, mix(-0.25, 0.02, k)), mix(3.0, 1.75, k), t);
    } else if (t < 16.3) {
        c = garden(uv, vec2(0.25, 2.8), 2.5 - 0.08 * (t - 14.75), t);
    } else if (t < 18.7) {
        c = garden(uv, mix(vec2(0.45, 2.9), vec2(0.45, 3.0), ease(16.3, 18.7, t)), mix(4.8, 5.4, ease(16.3, 18.7, t)), t);
    } else if (t < 22.95) {
        c = pull(uv, t);
    } else {
        float k = ease(23.0, 30.0, t);
        c = garden(uv, mix(vec2(0.65, 3.2), vec2(0.65, 3.3), k), mix(5.1, 4.8, k), t);
    }
    vec2 v = frag / iResolution.xy - 0.5;
    c *= 1.0 - 0.18 * dot(v, v);
    color = vec4(c + (hash(frag) - 0.5) / 255.0, 1.0);
}
