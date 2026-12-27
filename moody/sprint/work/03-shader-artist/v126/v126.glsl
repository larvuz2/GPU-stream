// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V126: the lamp that looked up. A street drawn by casting one ray per point onto a road and two rows of
// house fronts, with five lamps and one woman standing in it as flat figures at their own depths. The haze
// is the true sum of the lamps' light: the integral of 1/d^2 along each ray, per lamp, times how far that
// lamp's lid is open. The stars are only divided by that haze and by the town's open lamps, so they come out
// by themselves as the lids close. Lengths are meters; the screen is one unit wide.

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) {
    float a = 0.5, s = 0.0;
    for (int i = 0; i < 4; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return s;
}
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float sdSeg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / dot(ba, ba)));
}
float limb(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }
mat2 rot(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }

const vec2 VP = vec2(0.05, -0.20);
const float F = 1.1, EYE = 1.6, WALL = 2.5;
const vec3 SODIUM = vec3(1.0, 0.47, 0.11);
const vec3 LINE = vec3(0.012, 0.008, 0.016);

// ---------------------------------------------------------------- the times

const float AGAIN = 4.3, DARK = 16.35, CLOSE = 18.0;
// she steps over her sill, then the door shuts behind her
const float OPENS = 13.0, ENTERS = 13.25, SHUTS = 14.05;

/** The film's own clock. `iTime` runs ahead of the story's times: the first blink is given two seconds more,
 *  and the walk up the street hands them back, so that everything from 11 s on keeps its time. */
float real_;
float story(float T) {
    if (T < 4.8) return T * 2.8 / 4.8;
    if (T < 9.0) return T - 2.0;
    if (T < 11.0) return 7.0 + (T - 9.0) * 2.0;
    return T;
}

/** The first blink, on the film's clock: the lid sinks, holds while the eye finds its star from under it,
 *  lifts a crack so the star drowns, shuts, and opens again when somebody has stumbled. */
float firstBlink(float T) {
    float o = mix(1.0, 0.36, ease(2.0, 3.1, T));
    o = mix(o, 0.62, ease(3.75, 4.15, T));
    o = mix(o, 0.0, ease(4.6, 5.05, T));
    return mix(o, 1.0, ease(AGAIN + 2.0, AGAIN + 2.12, T));
}

/** How far lamp `i` has its eye open. The first is the one with the wish. */
float open_(int i, float t) {
    if (i == 0) {
        float last = ease(CLOSE, CLOSE + 1.5, t);
        return firstBlink(real_) * (1.0 - last);
    }
    float at = i == 1 ? 20.3 : (i == 2 ? 21.2 : (i == 3 ? 21.8 : 22.3));
    return 1.0 - ease(at, at + 0.7, t);
}

/** Where lamp `i` has its head: across, up, away. */
vec3 lampAt(int i) {
    if (i == 0) return vec3(-0.62, 4.0, 4.2);
    if (i == 1) return vec3(1.55, 4.0, 8.0);
    if (i == 2) return vec3(-1.45, 4.0, 12.5);
    if (i == 3) return vec3(1.45, 4.0, 19.0);
    return vec3(-1.35, 4.0, 29.0);
}
vec2 screen(vec3 p) { return VP + vec2(p.x, p.y - EYE) * F / p.z; }

/** Where she is: x across, y away, z how far along her walk. */
vec3 woman(float t) {
    float z = 3.9;
    // she comes, stumbles in the dark, and goes on up the street to her door
    z = mix(3.3, 4.4, sat(t / 3.0));
    z += 0.14 * ease(AGAIN + 0.1, AGAIN + 0.7, t);
    z = mix(z, 9.35, ease(6.0, 12.5, t));
    float x = mix(-0.05, 0.45, sat(t / 6.0)) + 0.14 * ease(AGAIN + 0.1, AGAIN + 0.7, t);
    x = mix(x, 1.80, ease(9.3, 12.5, t));
    // over the sill and away down her hall
    float in_ = ease(ENTERS, SHUTS, t);
    x = mix(x, 1.98, in_);
    z = mix(z, 12.6, in_);
    return vec3(x, z, z);
}

// ---------------------------------------------------------------- light

vec3 lightAt(vec3 p, float t) {
    float sum = 0.0;
    for (int i = 0; i < 5; i++) {
        vec3 d = p - lampAt(i);
        float fall = 9.0 / (4.0 + dot(d, d));
        // the hood throws it downward
        sum += (i == 0 ? 1.8 : 1.0) * open_(i, t) * fall * fall * smoothstep(-0.2, 0.7, -d.y / length(d));
    }
    return SODIUM * sum * 2.3;
}

/** The haze along a ray from the eye out to `far`: every lamp's share, by the closed integral of 1/d^2. */
float haze(vec3 rd, float far, float t) {
    vec3 ro = vec3(0.0, EYE, 0.0);
    float sum = 0.0;
    for (int i = 0; i < 5; i++) {
        vec3 l = lampAt(i) + vec3(0.0, 0.35, 0.0) - ro;
        float b = dot(l, rd);
        float h = sqrt(max(dot(l, l) - b * b, 0.0) + 0.45);
        sum += open_(i, t) * (atan((far - b) / h) + atan(b / h)) / h;
    }
    return sum;
}

float town(float t) {
    float s = 0.0;
    for (int i = 0; i < 5; i++) s += open_(i, t);
    return s / 5.0;
}

// ---------------------------------------------------------------- sky

vec3 stars(vec2 uv, float t, float dim) {
    vec3 c = vec3(0.0);
    for (int k = 0; k < 3; k++) {
        float sc = k == 0 ? 11.0 : (k == 1 ? 27.0 : 60.0);
        vec2 g = uv * sc + float(k) * 7.3;
        vec2 id = floor(g);
        float h = hash(id);
        if (h < 0.55) continue;
        vec2 f = fract(g) - 0.5 - (vec2(hash(id + 3.1), hash(id + 9.7)) - 0.5) * 0.7;
        float tw = 0.8 + 0.2 * sin(t * (2.0 + 5.0 * h) + h * 40.0);
        float r = length(f) / sc;
        float big = k == 0 ? 1.0 : (k == 1 ? 0.55 : 0.3);
        float s = exp(-r * r / (0.0000025 * big * big * 2.0 + 0.0000008)) + big * 0.25 * exp(-r / (0.006 * big));
        // the faint ones need a darker sky
        float need = k == 0 ? 0.0 : (k == 1 ? 0.25 : 0.55);
        c += mix(vec3(0.7, 0.8, 1.0), vec3(1.0, 0.9, 0.75), hash(id + 1.7)) * s * tw * big * 1.7 * sat((dim - need) / (1.0 - need));
    }
    vec2 m = rot(-1.05) * (uv - vec2(0.05, 0.38));
    float band = exp(-m.y * m.y * 38.0);
    float clouds = fbm(m * vec2(5.0, 9.0) + 2.0);
    float lane = smoothstep(0.35, 0.7, fbm(m * vec2(7.0, 16.0) + 9.0)) * exp(-m.y * m.y * 300.0);
    float milk = band * (0.25 + 1.3 * clouds * clouds) * (1.0 - 0.75 * lane);
    float deep = sat((dim - 0.45) * 1.8);
    c += vec3(0.20, 0.22, 0.38) * milk * deep;
    c += vec3(0.9, 0.9, 1.0) * step(0.985, hash(floor(uv * 260.0))) * band * 0.8 * deep;
    // the one that comes first
    vec2 q = uv - vec2(0.24, 0.47);
    float tw = 1.0 + 0.25 * sin(t * 7.0);
    float one = exp(-dot(q, q) / 0.000030) * 2.0 + exp(-length(q) / 0.016) * 0.35;
    one += (exp(-abs(q.x) / 0.022) * exp(-q.y * q.y / 0.0000030) + exp(-abs(q.y) / 0.022) * exp(-q.x * q.x / 0.0000030)) * 0.7;
    c += vec3(0.85, 0.92, 1.0) * one * tw * sat(dim * 5.0);
    return c;
}

// ---------------------------------------------------------------- the street

/** The road and the two rows of fronts; `far` returns the distance along the ray. */
vec4 street(vec2 uv, vec3 rd, float soft, float t, out float far) {
    vec2 q = uv - VP;
    far = 80.0;
    float zWall = abs(q.x) > 1e-4 ? WALL * F / abs(q.x) : 1e4;
    float zRoad = q.y < -1e-4 ? -EYE * F / q.y : 1e4;
    if (zRoad < zWall && zRoad < 60.0) {
        vec3 p = vec3(q.x * zRoad / F, 0.0, zRoad);
        far = length(p - vec3(0.0, EYE, 0.0));
        float px = soft * zRoad / F;
        vec2 g = vec2(p.x * 3.4 + 0.5 * floor(p.z * 3.4), p.z * 3.4);
        vec2 f = fract(g) - 0.5;
        float stone = sdBox(f, vec2(0.43), 0.2);
        float h = hash(floor(g));
        float fade = sat(1.0 - zRoad / 22.0);
        vec3 base = vec3(0.055, 0.050, 0.070) * (1.0 + 0.6 * (h - 0.5) * fade);
        base *= mix(1.0, 0.45 + 0.55 * sat(0.5 - stone / (px * 7.0 + 0.04)), fade);
        // a pavement along each side
        if (abs(p.x) > 1.75) base = vec3(0.075, 0.066, 0.080) * (1.0 - 0.3 * fade * step(0.46, abs(fract(p.z * 1.1) - 0.5)));
        if (abs(abs(p.x) - 1.75) < 0.06) base = vec3(0.14, 0.12, 0.13);
        vec3 c = base * (vec3(0.45, 0.55, 0.9) * 0.55 + lightAt(p, t));
        // puddles hold the sky
        float pud = smoothstep(0.62, 0.70, fbm(p.xz * vec2(1.1, 0.8) + 4.0)) * step(abs(p.x), 1.6);
        c = mix(c, vec3(0.012, 0.018, 0.05) + SODIUM * 0.10 * town(t) + stars(vec2(uv.x, 2.0 * VP.y - uv.y), t, 1.0 - town(t)) * 0.5, pud * 0.65);
        return vec4(c, 1.0);
    }
    if (zWall > 60.0) return vec4(0.0);
    float side = sign(q.x);
    float z = zWall;
    float y = EYE + q.y * z / F;
    float cell = z / 3.6 + (side > 0.0 ? 0.35 : 0.0);
    float id = floor(cell), along = fract(cell);
    float h = hash(vec2(id, side));
    float top = 4.3 + 2.4 * h + (side < 0.0 ? 0.5 : 0.0);
    // gables and chimneys
    float roof = top + (h > 0.45 ? 1.0 * (1.0 - abs(along - 0.5) * 2.0) : 0.12);
    float chimney = step(abs(along - 0.22), 0.05) * 0.8;
    float px = soft * z / F;
    float over = y - max(roof, top + chimney);
    if (over > px) return vec4(0.0);
    vec3 p = vec3(side * WALL, y, z);
    far = length(p - vec3(0.0, EYE, 0.0));
    vec3 paintc = h < 0.33 ? vec3(0.17, 0.085, 0.10) : (h < 0.66 ? vec3(0.07, 0.12, 0.15) : vec3(0.15, 0.12, 0.085));
    paintc *= 0.85 + 0.3 * noise(vec2(z * 3.0, y * 5.0));
    if (y > top) paintc = vec3(0.045, 0.04, 0.065) * (1.0 + 0.5 * step(0.4, fract(y * 6.0)));
    vec3 lit = vec3(0.45, 0.55, 0.9) * 0.45 + lightAt(p - vec3(side * 0.2, 0.0, 0.0), t);
    vec3 c = paintc * lit;
    float edge = min(along, 1.0 - along) * 3.6;
    c = mix(c, LINE, sat(1.0 - (edge - 0.05) / px));
    c = mix(c, paintc * lit * 1.8, sat(0.5 - (abs(y - top) - 0.09) / px));
    // two floors of windows, and a door
    vec2 w = vec2((fract(along * 2.0) - 0.5) * 1.8, y);
    for (int floor_ = 0; floor_ < 2; floor_++) {
        vec2 wq = w - vec2(0.0, 2.15 + 1.55 * float(floor_));
        float hole = sdBox(wq, vec2(0.34, 0.47), 0.03);
        if (y < top - 0.2) {
            paint(c, vec3(0.20, 0.17, 0.17) * lit, hole - 0.10, px);
            paint(c, vec3(0.008, 0.012, 0.03) + vec3(0.03, 0.04, 0.09) * sat(wq.y + 0.3), hole, px);
            paint(c, vec3(0.13, 0.10, 0.11) * lit, max(min(abs(wq.x), abs(wq.y)) - 0.022, hole), px);
            paint(c, vec3(0.22, 0.18, 0.18) * lit, sdBox(wq + vec2(0.0, 0.54), vec2(0.44, 0.05), 0.01), px);
        }
    }
    vec2 dq = vec2((along - 0.75) * 3.6, y - 0.6);
    float door = sdBox(dq, vec2(0.42, 0.85), 0.05);
    paint(c, vec3(0.20, 0.16, 0.16) * lit, door - 0.09, px);
    paint(c, vec3(0.03, 0.10, 0.09) * lit, door, px);
    return vec4(c, sat(0.5 - over / px));
}

/** Her house, a gable turned to the street at its own depth, in meters; `p` is from the foot of its door. */
vec4 home(vec2 p, float soft, float t, out float hall) {
    float wall = max(abs(p.x) - 0.80, max(p.y - 4.1, -p.y));
    float gable = max(dot(vec2(abs(p.x), p.y - 5.2), normalize(vec2(1.1, 0.95))), 4.05 - p.y);
    float chim = sdBox(p - vec2(0.48, 4.95), vec2(0.13, 0.35), 0.02);
    float all_ = min(min(wall, gable), chim);
    float a = sat(0.5 - (all_ - 0.03) / soft);
    vec3 c = LINE;
    vec3 lit = vec3(0.45, 0.55, 0.9) * 0.55 + lightAt(vec3(1.85 + p.x, p.y, 9.0), t);
    vec3 brick = vec3(0.19, 0.075, 0.075) * (0.85 + 0.3 * hash(floor(vec2(p.x * 4.0 + 0.5 * floor(p.y * 8.0), p.y * 8.0))));
    paint(c, vec3(0.09, 0.055, 0.055) * lit, chim, soft);
    paint(c, brick * lit, min(wall, gable), soft);
    paint(c, vec3(0.05, 0.045, 0.075) * lit, max(gable, -(gable + 0.16)), soft);
    // the door, which opens on a warm hall for her
    float door = sdBox(p - vec2(0.0, 0.95), vec2(0.45, 0.95), 0.06);
    paint(c, vec3(0.24, 0.18, 0.17) * lit, door - 0.08, soft);
    paint(c, vec3(0.03, 0.10, 0.09) * lit, door, soft);
    paint(c, vec3(0.5, 0.32, 0.08) * lit, length(p - vec2(0.30, 0.95)) - 0.045, soft);
    paint(c, vec3(0.25, 0.20, 0.20) * lit, sdBox(p - vec2(0.0, 0.03), vec2(0.62, 0.05), 0.02), soft);
    hall = sat(0.5 - door / soft);
    // her window
    vec2 w = p - vec2(0.0, 2.95);
    float hole = sdBox(w, vec2(0.44, 0.50), 0.04);
    paint(c, vec3(0.26, 0.21, 0.19) * lit, hole - 0.11, soft);
    float glow = ease(14.5, 14.65, t) * (1.0 - ease(DARK, DARK + 0.12, t));
    vec3 pane = vec3(0.008, 0.012, 0.030) + vec3(0.03, 0.04, 0.09) * sat(w.y + 0.3 - w.x * 0.5);
    vec3 room = vec3(2.1, 1.25, 0.40) * (0.75 + 0.35 * sat(0.5 + w.y)) * (1.0 - 0.3 * sat(length(w - vec2(0.2, 0.2))));
    // her shadow on the blind: head, bun, shoulders, and a hand that draws the curtain
    vec2 h = w - vec2(0.03 - 0.10 * ease(15.3, 16.0, t), -0.06);
    float she = min(sdEll(h, vec2(0.13, 0.15)), length(h - vec2(0.13, 0.11)) - 0.075);
    she = min(she, sdBox(h - vec2(0.0, -0.38), vec2(0.21, 0.20), 0.13));
    paint(room, vec3(0.32, 0.12, 0.06), she, soft);
    float drawnTo = mix(0.50, -0.48, ease(15.25, 16.1, t));
    float curtain = drawnTo - w.x + 0.02 * sin(w.y * 17.0) * (1.0 - ease(15.9, 16.1, t));
    float folds = 0.8 + 0.3 * sin((w.x - drawnTo) * 55.0);
    paint(room, vec3(0.9, 0.18, 0.07) * folds, curtain, soft);
    pane = mix(pane, room, glow);
    // drawn, it stays: red cloth in the dark once her light is out
    paint(pane, vec3(0.052, 0.012, 0.016) * folds * (lit * 0.6 + 0.4), curtain, soft);
    pane = mix(pane, room, glow * sat(0.5 - curtain / soft));
    paint(c, pane, hole, soft);
    paint(c, vec3(0.16, 0.12, 0.11) * lit, max(min(abs(w.x), abs(w.y - 0.16)) - 0.022, hole), soft);
    paint(c, vec3(0.28, 0.22, 0.22) * lit, sdBox(w + vec2(0.0, 0.59), vec2(0.56, 0.05), 0.01), soft);
    return vec4(c, a);
}

/** How far her door stands open. */
float doorOpen(float t) { return ease(OPENS, OPENS + 0.35, t) * (1.0 - ease(SHUTS, SHUTS + 0.3, t)); }

/** The lit hall behind the door, in the door's own meters: a floor running back, a runner, and a coat on a peg. */
vec3 hallway(vec2 p, float soft) {
    vec3 c = vec3(1.9, 1.10, 0.38) * (0.65 + 0.45 * sat(p.y / 1.9));
    paint(c, vec3(1.15, 0.60, 0.20), sdBox(p - vec2(0.0, 1.05), vec2(0.20, 0.68), 0.02), soft);
    paint(c, vec3(0.50, 0.20, 0.07), p.y - 0.36 + 0.5 * max(abs(p.x) - 0.2, 0.0), soft);
    paint(c, vec3(0.55, 0.05, 0.03), abs(p.x - 0.04) - 0.24 + p.y * 0.34 + step(0.36, p.y) * 9.0, soft);
    // a framed picture of one star
    vec2 q = p - vec2(0.29, 1.38);
    paint(c, vec3(0.35, 0.13, 0.03), sdBox(q, vec2(0.11, 0.14), 0.01), soft);
    paint(c, vec3(0.03, 0.05, 0.14), sdBox(q, vec2(0.08, 0.11), 0.005), soft);
    paint(c, vec3(1.6, 1.5, 1.1), min(sdEll(q, vec2(0.052, 0.010)), sdEll(q, vec2(0.010, 0.052))), soft);
    return c;
}

/** The leaf of the door, hinged on its left and swung inward: it narrows to its edge as it opens. */
void leaf(inout vec3 c, vec2 p, float soft, float open, vec3 lit) {
    float wide = mix(0.90, 0.13, open);
    float slope = open * 0.16 * sat((p.x + 0.45) / wide);
    float y = (p.y - 0.95 * slope) / (1.0 - slope);
    float d = sdBox(vec2(p.x + 0.45 - wide * 0.5, y - 0.95), vec2(wide * 0.5, 0.95), min(0.06, wide * 0.4));
    paint(c, LINE, d - 0.018, soft);
    paint(c, vec3(0.03, 0.10, 0.09) * lit + vec3(0.10, 0.07, 0.02) * open, d, soft);
    float u = (p.x + 0.45) / wide;
    paint(c, vec3(0.018, 0.065, 0.06) * lit, max(d + 0.06, min(abs(y - 1.0) - 0.025, abs(u - 0.5) * wide - 0.015)), soft);
    paint(c, vec3(0.6, 0.40, 0.10) * lit + vec3(0.25, 0.16, 0.04) * open, length(vec2(p.x + 0.45 - wide * 0.83, (y - 0.95))) - 0.045, soft);
}

// ---------------------------------------------------------------- the lamps

/** A lamp as a flat figure at its depth, in meters from its head's resting place. */
vec4 lamp(int i, vec2 p, float soft, float t) {
    vec3 at = lampAt(i);
    float o = open_(i, t);
    // the post stands a little to the side toward its wall, and the neck reaches over
    float s = at.x < 0.0 ? -1.0 : 1.0;
    if (i == 0) s = -1.0;
    float look = 0.0, stretch = 0.0, sorry = 0.0;
    if (i == 0) {
        // craning, the blink, the start when she stumbles, the long watch up the street, and the last gaze up
        stretch = 0.10 * sin(real_ * 2.6) * (1.0 - ease(1.8, 2.1, real_)) + 0.22 * ease(0.0, 1.8, real_) * (1.0 - ease(AGAIN, AGAIN + 0.25, t));
        sorry = ease(AGAIN + 0.1, AGAIN + 0.5, t) * (1.0 - ease(6.3, 7.0, t));
        look = 1.0 - ease(AGAIN, AGAIN + 0.2, t) + ease(16.9, 17.8, t);
    } else {
        look = ease(20.0 + 0.5 * float(i), 20.5 + 0.5 * float(i), t);
    }
    vec2 head = vec2(0.02 * sin(t * 1.1 + float(i)), stretch + 0.015 * sin(t * 1.7 + float(i) * 2.0));
    // lean out toward her as she goes
    if (i == 0) head += vec2(0.28, -0.10) * ease(7.0, 9.0, t) * (1.0 - ease(16.8, 17.8, t));
    // the first seconds: it cranes this way and that, hunting for a gap in its own haze
    float hunt = i == 0 ? 1.0 - ease(1.8, 2.2, real_) : 0.0;
    head += hunt * vec2(0.11 * sin(real_ * 3.3), 0.17 * sin(real_ * 4.4));
    vec2 base = vec2(s * 0.72, -0.55);
    vec3 c = vec3(0.0);
    float a = 0.0;
    vec3 iron = vec3(0.012, 0.022, 0.034);
    vec3 rim = iron + SODIUM * 0.13 * town(t) + vec3(0.045, 0.075, 0.15);
    // the head tips back to look up; the crook holds it by the knob on its roof
    float ang = s * look * 0.55 + 0.04 * sin(t * 1.3 + float(i)) + 0.22 * hunt * sin(real_ * 4.4);
    vec2 knob = head + rot(-ang) * vec2(0.0, 0.50);
    float d = sdBox(p - vec2(base.x, -2.35), vec2(0.060, 1.80), 0.03);
    d = min(d, sdBox(p - vec2(base.x, -3.75), vec2(0.15, 0.30), 0.06));
    d = min(d, sdEll(p - base, vec2(0.12, 0.07)));
    d = min(d, sdEll(p - vec2(base.x, -2.1), vec2(0.10, 0.05)));
    vec2 b1 = vec2(base.x, knob.y + 0.55), b2 = vec2(knob.x + s * 0.02, knob.y + 0.45);
    vec2 prev = base;
    for (int k = 1; k <= 18; k++) {
        float u = float(k) / 18.0, v = 1.0 - u;
        vec2 next = base * v * v * v + b1 * 3.0 * v * v * u + b2 * 3.0 * v * u * u + knob * u * u * u;
        d = min(d, limb(p, prev, next, 0.056 - 0.026 * u, 0.056 - 0.026 * (u + 0.056)));
        prev = next;
    }
    float e = sat(0.5 - (d - 0.020) / soft);
    c = mix(c, LINE, e);
    paint(c, mix(iron, rim, sat(0.5 - s * (p.x - base.x) * 9.0)), d, soft);
    a = max(a, e);

    vec2 q = rot(ang) * (p - head);
    // glass, wider at the top than the foot
    float wideAt = 0.25 + 0.20 * q.y;
    float glass = max(abs(q.x) - wideAt, abs(q.y - 0.02) - 0.26);
    float roof = max(sdEll(q - vec2(0.0, 0.27), vec2(0.40, 0.17)), 0.27 - q.y);
    float brim = sdBox(q - vec2(0.0, 0.28), vec2(0.40, 0.028), 0.025);
    float cap = min(sdBox(q - vec2(0.0, 0.445), vec2(0.075, 0.03), 0.015), length(q - vec2(0.0, 0.50)) - 0.040);
    float foot = min(sdBox(q - vec2(0.0, -0.27), vec2(0.21, 0.035), 0.025), sdEll(q - vec2(0.0, -0.33), vec2(0.07, 0.05)));
    float all_ = min(min(glass, roof), min(min(brim, cap), foot));
    e = sat(0.5 - (all_ - 0.026) / soft);
    c = mix(c, LINE, e);
    a = max(a, e);
    vec3 enamel = mix(vec3(0.020, 0.075, 0.080), vec3(0.26, 0.030, 0.028), sorry);
    float shade = sat(0.55 + dot(q, vec2(-0.9, 1.2)));
    paint(c, enamel * (0.35 + 1.7 * shade * shade) + rim * 0.3 * shade, min(roof, cap), soft);
    vec3 brass = vec3(0.40, 0.24, 0.06) * (0.45 + town(t) * 0.7) + vec3(0.02, 0.03, 0.06);
    paint(c, brass, min(brim, foot), soft);
    float warm = 1.0 - 0.55 * sat(length(q - vec2(0.0, 0.02)) * 2.4);
    vec3 pane = mix(vec3(0.030, 0.055, 0.105) + 0.05 * sat(q.y - q.x), mix(vec3(0.85, 0.34, 0.06), vec3(1.5, 0.95, 0.40), warm), o);
    paint(c, pane, glass, soft);
    // the bars of the lantern, at its corners
    paint(c, brass * 0.6, max(abs(abs(q.x) - wideAt + 0.022) - 0.016, glass), soft);
    // one eye in the glass, and its lid
    vec2 ev = q - vec2(0.0, 0.015);
    float white = sdEll(ev, vec2(0.170, 0.162));
    paint(c, LINE, white - 0.022, soft);
    vec2 gaze = vec2(-s * 0.02, -0.045);
    gaze = mix(gaze, vec2(-s * 0.012, 0.064), sat(look));
    if (i == 0) {
        vec2 her = vec2(0.062, -0.050);
        gaze = mix(gaze, her, ease(6.0, 7.0, t) * (1.0 - ease(16.8, 17.4, t)));
        gaze = mix(gaze, vec2(-0.072, -0.030), sorry);
    }
    gaze += hunt * vec2(0.062 * sin(real_ * 5.0), 0.010 * sin(real_ * 9.0));
    // under its own lid it looks across at the one star
    if (i == 0) gaze = mix(gaze, vec2(0.062, -0.028), ease(2.5, 3.0, real_) * (1.0 - ease(5.0, 5.2, real_)));
    paint(c, vec3(1.45, 1.35, 1.10) * (0.45 + 0.55 * o) * (1.0 - 0.28 * sat(length(ev) * 4.0)) * (0.75 + 0.25 * sat(0.6 - ev.y * 5.0)), white, soft);
    paint(c, vec3(0.50, 0.14, 0.015), max(length(ev - gaze) - 0.084, white), soft);
    paint(c, LINE, max(length(ev - gaze) - 0.052, white), soft);
    paint(c, vec3(1.8), max(length(ev - gaze - vec2(-0.028, 0.032)) - 0.022, white), soft);
    float shut = 1.0 - o;
    // at the end it peeks at what it did
    if (i == 0) shut -= ease(24.6, 25.0, t) * 0.34;
    float lidY = mix(0.21, -0.17, sat(shut)) - 1.6 * ev.x * ev.x * sat(shut) * (1.0 - sorry) - 0.30 * sorry * s * ev.x + 0.035 * sorry;
    vec3 lidInk = enamel * (1.1 + 1.6 * shade) + vec3(0.025, 0.035, 0.06);
    float lid = max(white - 0.012, lidY - ev.y);
    paint(c, lidInk, lid, soft);
    paint(c, LINE, max(abs(ev.y - lidY) - 0.013, white - 0.012), soft);
    // blush
    if (sorry > 0.01) paint(c, mix(c, vec3(0.95, 0.10, 0.07), 0.7 * sorry), sdEll(vec2(abs(q.x) - 0.17, q.y + 0.17), vec2(0.070, 0.038)), soft + 0.06);
    return vec4(c, a);
}

// ---------------------------------------------------------------- the woman

/** Her figure in meters from the ground between her feet; 1.7 tall. */
vec4 her(vec2 p, float soft, float t, vec3 light) {
    float walking = ease(0.0, 0.3, t) * (1.0 - ease(AGAIN - 0.9, AGAIN - 0.7, t)) + ease(6.0, 6.4, t) * (1.0 - ease(12.1, 12.5, t));
    // a step to catch herself as the light comes back, and the steps indoors
    walking += ease(AGAIN, AGAIN + 0.15, t) * (1.0 - ease(AGAIN + 0.55, AGAIN + 0.75, t));
    walking += ease(ENTERS, ENTERS + 0.15, t) * (1.0 - ease(SHUTS, SHUTS + 0.1, t));
    float trip = ease(3.35, 3.75, t) * (1.0 - ease(AGAIN, AGAIN + 0.55, t));
    float step_ = real_ * 6.4;
    float bob = 0.025 * abs(sin(step_)) * walking;
    float turned = ease(5.0, 5.3, t) * (1.0 - ease(6.0, 6.3, t)) + ease(12.45, 12.65, t) * (1.0 - ease(13.1, 13.25, t));
    p.y -= bob;
    // she pitches forward about her toes
    p = rot(0.50 * trip) * (p - vec2(0.15, 0.0)) + vec2(0.15, 0.0);
    float face = turned > 0.5 ? -1.0 : 1.0;
    vec3 c = vec3(0.0);
    float a = 0.0;
    vec3 coat = vec3(0.045, 0.22, 0.24), scarf = vec3(0.60, 0.030, 0.025), skin = vec3(0.62, 0.30, 0.18), hair = vec3(0.055, 0.024, 0.018);
    vec3 tint = vec3(0.30, 0.36, 0.60) * 0.9 + light * 0.75;
#define PART(ink, dist) { float dd = dist; float e = sat(0.5 - (dd - 0.016) / soft); c = mix(c, LINE, e); paint(c, (ink) * tint * (1.0 + 0.5 * sat((p.y - 0.8) * 0.6 - face * p.x)), dd, soft); a = max(a, e); }
    float sw = sin(step_) * walking;
    vec2 hip = vec2(0.0, 0.66);
    // legs and boots
    for (float k = -1.0; k < 2.0; k += 2.0) {
        float ang = 0.42 * sw * k - 0.55 * trip * (k > 0.0 ? 1.0 : -0.4);
        vec2 knee = hip + vec2(sin(ang), -cos(ang)) * 0.32 + vec2(k * 0.035, 0.0);
        float a2 = ang - 0.55 * max(0.0, -sw * k) - 0.2 * trip;
        vec2 foot = knee + vec2(sin(a2), -cos(a2)) * 0.31;
        PART(vec3(0.10, 0.07, 0.09), min(limb(p, hip, knee, 0.060, 0.045), limb(p, knee, foot, 0.045, 0.035)));
        PART(vec3(0.14, 0.055, 0.03), limb(p, foot, foot + vec2(face * 0.09, -0.008), 0.048, 0.040));
    }
    // the far arm, thrown up when she trips
    float armB = mix(-0.35 * sw, -1.9, trip);
    vec2 sh = vec2(0.0, 1.27);
    vec2 el = sh + vec2(sin(armB - 0.15), -cos(armB - 0.15)) * 0.27;
    vec2 hand = el + vec2(sin(armB + 0.3 * face), -cos(armB + 0.3 * face)) * 0.24;
    PART(coat * 0.65, min(limb(p, sh, el, 0.060, 0.045), limb(p, el, hand, 0.045, 0.035)));
    PART(skin * 0.8, length(p - hand) - 0.038);
    // the coat: narrow shoulders, a flared hem that swings
    float u = sat((1.32 - p.y) / 0.82);
    float wide = 0.11 + 0.15 * u * u;
    float coatd = max(abs(p.x - 0.03 * sw * u * u) - wide, max(p.y - 1.30, 0.50 - p.y - 0.02 * sin(p.x * 30.0 + step_))) - 0.02;
    PART(coat * (1.0 - 0.35 * smoothstep(0.5, 0.9, sin((p.x - 0.03 * sw * u) / wide * 5.0)) * u), coatd);
    PART(vec3(0.55, 0.42, 0.16), length(p - vec2(face * 0.06, 1.02)) - 0.018);
    PART(vec3(0.55, 0.42, 0.16), length(p - vec2(face * 0.065, 0.86)) - 0.018);
    // head: hair with a bun behind, one profile, an eye and a brow
    vec2 h = vec2(face * 0.015, 1.50);
    vec2 q = p - h;
    q.x *= face;
    q = rot(-0.30 * turned * step(12.0, t) + 0.10 * trip) * q;
    PART(skin, limb(p, vec2(0.0, 1.28), h - vec2(0.0, 0.08), 0.042, 0.040));
    PART(hair, length(q - vec2(-0.135, 0.085)) - 0.072);
    PART(skin, min(sdEll(q, vec2(0.125, 0.145)), limb(q, vec2(0.11, 0.005), vec2(0.148, -0.025), 0.026, 0.018)));
    // hair over the crown and the back of the head, the face cut out of it in a round line
    float hr = max(sdEll(q - vec2(-0.014, 0.020), vec2(0.150, 0.160)), -sdEll(q - vec2(0.100, -0.060), vec2(0.140, 0.140)));
    PART(hair, hr);
    PART(skin, sdEll(q - vec2(-0.040, -0.015), vec2(0.022, 0.032)));
    paint(c, vec3(0.9, 0.6, 0.15) * tint, length(q - vec2(-0.040, -0.058)) - 0.010, soft);
    float blink = max(1.0 - sat(abs(t - 1.4) / 0.1), 1.0 - sat(abs(t - 9.0) / 0.1));
    if (blink > 0.5) paint(c, LINE, sdSeg(q, vec2(0.050, 0.000), vec2(0.095, 0.0)) - 0.008, soft);
    else {
        paint(c, vec3(0.9, 0.85, 0.78) * min(tint, vec3(1.0)), sdEll(q - vec2(0.072, 0.0), vec2(0.026, 0.022 + 0.012 * trip)), soft);
        paint(c, LINE, length(q - vec2(0.080, 0.000 + 0.006 * step(12.0, t))) - 0.013, soft);
    }
    paint(c, LINE, sdSeg(q, vec2(0.045, 0.040 + 0.02 * trip), vec2(0.105, 0.036 + 0.045 * trip)) - 0.0075, soft);
    paint(c, vec3(0.25, 0.02, 0.02), mix(sdSeg(q, vec2(0.070, -0.070), vec2(0.102, -0.064 + 0.010 * step(12.0, t))) - 0.008, sdEll(q - vec2(0.085, -0.072), vec2(0.018, 0.026)), trip), soft);
    paint(c, vec3(0.75, 0.16, 0.10) * min(tint, vec3(1.0)), sdEll(q - vec2(0.038, -0.045), vec2(0.028, 0.018)), soft + 0.03);
    // scarf round the neck, its end flying
    PART(scarf, limb(p, vec2(-0.075, 1.335), vec2(0.075, 1.325), 0.050, 0.050));
    vec2 end = vec2(-face * (0.27 + 0.04 * sin(t * 4.0)) - 0.1 * trip, 1.17 + 0.04 * sin(t * 5.3) * walking + 0.28 * trip);
    PART(scarf, limb(p, vec2(-face * 0.07, 1.31), end, 0.038, 0.052));
    // the near arm with her bag; at the door it lifts to wave
    float wave = ease(12.55, 12.72, t) * (1.0 - ease(13.02, 13.18, t));
    float armA = mix(mix(0.30 * sw + 0.08, 1.05, trip), -2.8 + 0.22 * sin(t * 16.0), wave);
    el = sh + vec2(sin(armA * 0.85), -cos(armA * 0.85)) * 0.27;
    hand = el + vec2(sin(armA + 0.15), -cos(armA + 0.15)) * 0.25;
    if (wave < 0.5) {
        vec2 bag = hand + vec2(0.0, -0.17) + vec2(0.04 * sw, 0.0);
        PART(vec3(0.42, 0.22, 0.05), abs(length((p - bag - vec2(0.0, 0.09)) * vec2(1.0, 0.9)) - 0.075) - 0.010);
        PART(vec3(0.42, 0.22, 0.05), sdBox(p - bag, vec2(0.12, 0.095), 0.045));
    }
    PART(coat * 1.15, min(limb(p, sh, el, 0.066, 0.050), limb(p, el, hand, 0.050, 0.040)));
    PART(skin, min(length(p - hand) - 0.042, limb(p, hand, hand + vec2(face * 0.035, 0.035), 0.018, 0.014)));
#undef PART
    return vec4(c, a);
}

// ---------------------------------------------------------------- the film

/** The framing: xy the point of the wide picture at the middle of the screen, z the enlargement. */
vec3 camera(float t) {
    vec2 h0 = screen(lampAt(0));
    vec3 near = vec3(h0 + vec2(0.030, -0.030), 2.45);
    vec3 wide = vec3(0.0, 0.11, 1.0);
    vec3 c = near;
    c.z += 0.10 * t / 3.0 * step(t, 4.0);
    // down to her as she trips, and back up to its shame
    c = mix(c, vec3(0.20, -0.13, 1.80), ease(3.12, 3.5, t));
    c = mix(c, vec3(h0 + vec2(0.04, -0.05), 2.35), ease(4.9, 5.5, t));
    c = mix(c, vec3(0.04, -0.02, 1.25), ease(6.2, 7.4, t));
    c = mix(c, vec3(0.19, -0.06, 2.3), ease(10.0, 11.8, t));
    c = mix(c, vec3(screen(vec3(1.75, 1.35, 9.5)), 3.9), ease(11.8, 13.0, t));
    vec2 win = screen(vec3(1.85, 2.6, 9.5));
    c = mix(c, vec3(win + vec2(-0.01, 0.0), 3.3), ease(14.2, 14.9, t));
    c = mix(c, vec3(h0 + vec2(0.06, -0.02), 2.3), ease(16.5, 17.7, t));
    // the last picture is tilted up, so the words stand on free sky over the lamp
    c = mix(c, vec3(0.0, 0.325, 1.0), ease(19.7, 22.4, t));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    real_ = iTime;
    float t = story(iTime);
    vec2 screenUv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    vec3 cam = camera(t);
    vec2 uv = screenUv / cam.z + cam.xy;
    float soft = 1.3 / (iResolution.x * cam.z);
    vec3 rd = normalize(vec3((uv - VP) / F, 1.0));
    float lights = town(t);
    float thick = haze(rd, 60.0, t);
    float dim = sat(1.0 - lights * 1.1) * sat(1.0 - thick * 0.75);
    // the first blink: only its own lid is down, and the air over it clears
    float blinked = (1.0 - ease(0.38, 0.60, open_(0, t))) * (1.0 - step(AGAIN + 0.2, t)) + (1.0 - open_(0, t)) * step(CLOSE, t);
    dim = max(dim, blinked * 0.22);

    vec3 c = mix(vec3(0.010, 0.022, 0.070), vec3(0.004, 0.008, 0.032), sat(uv.y));
    c += vec3(0.035, 0.028, 0.050) * exp(-max(uv.y - VP.y, 0.0) * 7.0);
    // stars are drawn on the sky at a fixed size on the screen, so a close view does not swell them
    c += stars(screenUv * 0.55 + cam.xy * 0.45 + screenUv * 0.45 / cam.z + vec2(0.0, 0.0), t, dim);
    // a meteor, at the end
    float m = sat((t - 25.6) / 0.7);
    if (m > 0.0 && m < 1.0) {
        vec2 a = mix(vec2(-0.32, 0.40), vec2(0.16, 0.20), m);
        vec2 b = a - vec2(0.12, -0.05);
        vec2 pa = screenUv - b, ba = a - b;
        float h = sat(dot(pa, ba) / dot(ba, ba));
        c += vec3(1.0, 0.95, 0.85) * exp(-length(pa - ba * h) / 0.0022) * h * h * sin(3.14159 * m) * 2.0;
    }

    float far;
    vec4 s = street(uv, rd, soft, t, far);
    c = mix(c, s.rgb, s.a);
    float depth = s.a > 0.5 ? far : 60.0;

    // the haze lies over the sky and the fronts; what stands nearer takes less of it, below
    float air = haze(rd, depth, t);
    float drift = 0.85 + 0.3 * fbm(uv * 4.0 + vec2(t * 0.05, -t * 0.02));
    vec3 fog = vec3(0.30, 0.105, 0.035) * (1.18 - 0.55 * sat((uv.y - VP.y) * 1.2));
    c = mix(c, fog, sat((1.0 - exp(-air * 0.55)) * 0.60 * drift));

    // with its lid down the street under it goes dark, which is why she trips
    float dark = (1.0 - open_(0, t)) * step(t, AGAIN + 0.2) * sat((VP.y + 0.25 - uv.y) * 2.5);
    c *= 1.0 - 0.45 * dark;

    // lamps and her, farthest first
    vec3 w = woman(t);
    // once past her door she is seen only through the doorway
    bool indoors = t > ENTERS && w.y > 9.5;
    bool drawn = false;
    bool housed = false;
    for (int i = 4; i >= -1; i--) {
        float z = i >= 0 ? lampAt(i).z : 0.0;
        // her house goes in between the lamps, behind her
        if (!housed && 9.5 > z) {
            housed = true;
            float hs = F / 9.5;
            vec2 hp = (uv - screen(vec3(1.85, 0.0, 9.5))) / hs;
            if (abs(hp.x) < 1.1 && hp.y > -0.1 && hp.y < 5.6) {
                float hall;
                vec4 h = home(hp, soft / hs, t, hall);
                float open = doorOpen(t);
                if (hall > 0.0 && open > 0.0) {
                    vec3 inside = hallway(hp, soft / hs);
                    if (indoors) {
                        float scale = F / w.y;
                        vec4 f = her((uv - screen(vec3(w.x, 0.0, w.y))) / scale, soft / scale, t, vec3(1.5, 0.9, 0.45));
                        inside = mix(inside, f.rgb, f.a);
                    }
                    leaf(inside, hp, soft / hs, open, vec3(0.45, 0.55, 0.9) * 0.55 + lightAt(vec3(1.85, 1.0, 9.0), t));
                    h.rgb = mix(h.rgb, inside, hall);
                }
                c = mix(c, mix(h.rgb, fog, (1.0 - exp(-haze(rd, 9.5, t) * 0.55)) * 0.28), h.a);
                // the warmth of the hall spills onto the step
                c += vec3(0.30, 0.16, 0.04) * open * exp(-dot(hp * vec2(1.6, 3.0), hp * vec2(1.6, 3.0)));
            }
        }
        if (!drawn && !indoors && w.y > z) {
            drawn = true;
            vec2 foot = screen(vec3(w.x, 0.0, w.y));
            float scale = F / w.y;
            vec2 p = (uv - foot) / scale;
            if (abs(p.x) < 1.5 && p.y > -0.2 && p.y < 2.1 && t < SHUTS) {
                float sh = sdEll(p * vec2(1.0, 1.0), vec2(0.34, 0.06));
                c *= 1.0 - 0.6 * sat(1.0 - sh / 0.06);
                vec4 h = her(p, soft / scale, t, lightAt(vec3(w.x, 1.2, w.y - 0.3), t));
                c = mix(c, h.rgb, h.a);
            }
        }
        if (i < 0) break;
        vec3 at = lampAt(i);
        float scale = F / at.z;
        vec2 p = (uv - screen(at)) / scale;
        if (abs(p.x) < 1.5 && p.y < 1.5 && p.y > -4.2) {
            vec4 l = lamp(i, p, soft / scale, t);
            float between = 1.0 - exp(-haze(rd, at.z, t) * 0.55);
            c = mix(c, mix(l.rgb, fog, between * 0.28), l.a);
        }
    }

    for (int i = 0; i < 5; i++) {
        vec3 at = lampAt(i);
        float scale = F / at.z;
        vec2 p = (uv - screen(at)) / scale;
        vec2 q = p - vec2(0.0, -0.10);
        // the first lamp's glow draws in as its lid comes down, and swells as it lifts
        float o = open_(i, t);
        float reach = i == 0 && t < AGAIN + 0.2 ? 0.25 + 0.75 * o * o : 1.0;
        float more = i == 0 && t < AGAIN + 0.2 ? 1.8 : 1.0;
        c += SODIUM * o * more * (0.11 * exp(-dot(q, q) * 4.0 / reach) + 0.035 * exp(-length(q) * 1.8 / reach));
    }
    c *= 1.0 - 0.25 * dot(screenUv * vec2(0.9, 0.55), screenUv * vec2(0.9, 0.55));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.2) / (1.0 + c * 0.45);
    c = pow(c, vec3(1.0 / 2.2));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
