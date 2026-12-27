// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V117: the mirror does not swap left and right. Nothing is flipped as a picture. A ray leaves the camera,
// meets what stands before the glass (the sheet, a flat figure painted differently on its two faces, two
// arms), and if it reaches the glass its depth component changes sign and it looks again. The word is painted
// once, on one rectangle that turns in space: about the upright axis to face the glass, or about the level
// one, bottom over top. How it reads in the mirror follows from that alone. Lengths are meters.

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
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
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }

// ---------------------------------------------------------------- the times

const float CLEAR_ON = 8.0, CLEAR_OFF = 15.6, FLIP = 20.6, BAG = 23.6;
/** How far to his left of the camera's line he stands. */
const float MAN = -0.08;

/** How far the sheet is turned about the upright axis: 0 the ink faces him, 1 it faces the glass. */
float yaw(float t) {
    if (t < CLEAR_ON) return 1.0;
    return ease(17.2, 18.8, t) * (1.0 - ease(20.15, 20.8, t));
}
/** How far it is turned bottom over top. */
float pitch(float t) {
    // while he asks about up and down, he tips the card to see
    if (t < CLEAR_ON) return 0.17 * sin((t - 4.2) * 4.4) * ease(4.2, 4.6, t) * (1.0 - ease(6.4, 7.0, t));
    if (t < BAG) return ease(FLIP + 0.3, FLIP + 1.7, t);
    return ease(25.4, 26.3, t) * (1.0 - ease(27.2, 28.1, t));
}
/** 1 while the sheet is clear plastic. */
float clearness(float t) { return step(CLEAR_ON, t) * (1.0 - step(CLEAR_OFF, t)) + step(BAG, t); }

const vec2 HALF = vec2(0.31, 0.17);
vec3 sheetAt(float t) {
    float shake = 0.012 * sin(t * 38.0) * (ease(2.0, 2.2, t) - ease(2.8, 3.0, t));
    float lift = -0.5 * (1.0 - ease(CLEAR_ON, CLEAR_ON + 0.5, t)) * step(CLEAR_ON, t)
        - 0.3 * (1.0 - ease(CLEAR_OFF, CLEAR_OFF + 0.5, t)) * step(CLEAR_OFF, t);
    lift -= 0.10 * (1.0 - ease(0.0, 0.7, t));
    lift += 0.06 * clearness(t) - 0.3 * (1.0 - ease(BAG, BAG + 0.5, t)) * step(BAG, t);
    // each sheet leaves downward before the next comes up
    for (int i = 0; i < 3; i++) {
        float next = i == 0 ? CLEAR_ON : (i == 1 ? CLEAR_OFF : BAG);
        lift -= 0.7 * ease(next - 0.3, next, t) * (1.0 - step(next, t));
    }
    return vec3(0.35 + shake, 1.21 + 0.006 * sin(t * 1.9) + lift, 0.50);
}

// ---------------------------------------------------------------- the word

/** Distance to F, L, A, G, each in a box 0.12 wide and 0.2 tall, the word reading toward +x. */
float word(vec2 p) {
    float d = 9.0;
    vec2 q = p - vec2(-0.225, 0.0);
    d = min(d, sdSeg(q, vec2(-0.045, -0.085), vec2(-0.045, 0.085)));
    d = min(d, sdSeg(q, vec2(-0.045, 0.085), vec2(0.048, 0.085)));
    d = min(d, sdSeg(q, vec2(-0.045, 0.008), vec2(0.028, 0.008)));
    q = p - vec2(-0.075, 0.0);
    d = min(d, sdSeg(q, vec2(-0.042, -0.085), vec2(-0.042, 0.085)));
    d = min(d, sdSeg(q, vec2(-0.042, -0.085), vec2(0.046, -0.085)));
    q = p - vec2(0.075, 0.0);
    d = min(d, sdSeg(q, vec2(-0.052, -0.085), vec2(0.0, 0.085)));
    d = min(d, sdSeg(q, vec2(0.052, -0.085), vec2(0.0, 0.085)));
    d = min(d, sdSeg(q, vec2(-0.029, -0.022), vec2(0.029, -0.022)));
    q = p - vec2(0.228, 0.0);
    float a = atan(q.y, q.x + 1e-5);
    float arc = abs(length(q / vec2(0.052, 0.087)) - 1.0) * 0.052;
    if (a > -0.05 && a < 0.85) arc = min(length(q - vec2(0.052 * cos(0.85), 0.087 * sin(0.85))), length(q - vec2(0.052, 0.0)));
    d = min(d, arc);
    d = min(d, sdSeg(q, vec2(0.004, -0.002), vec2(0.052, -0.002)));
    return d - 0.0165;
}

// ---------------------------------------------------------------- the man

const vec3 LINE = vec3(0.035, 0.018, 0.014);
const vec3 SKIN = vec3(0.70, 0.34, 0.20);
const vec3 HAIR = vec3(0.16, 0.085, 0.045);
const vec3 ROBE = vec3(0.68, 0.36, 0.028);

/** Lays a part with a dark edge, warm-lit from the upper left and cool where it turns away. */
void part(inout vec3 c, inout float a, vec3 ink, float d, float soft, vec2 p, vec2 mid) {
    float edge = sat(0.5 - (d - 0.006) / soft);
    c = mix(c, LINE, edge);
    float lit = sat(0.58 + 2.4 * dot(p - mid, vec2(-0.6, 0.7)));
    paint(c, ink * mix(vec3(0.62, 0.62, 0.74), vec3(1.18, 1.12, 1.0), lit) * (0.95 + 0.1 * noise(p * 260.0)), d, soft);
    a = max(a, edge);
}

/** How he feels: x offended, y surprised, z sheepish, w delighted. */
vec4 mood(float t) {
    float off = ease(0.9, 1.3, t) * (1.0 - ease(CLEAR_ON, CLEAR_ON + 0.3, t));
    float sur = ease(10.6, 10.9, t) * (1.0 - ease(14.0, 14.4, t)) + ease(22.2, 22.4, t) * (1.0 - ease(23.2, 23.6, t));
    float shy = ease(18.6, 19.0, t) * (1.0 - ease(20.4, 20.8, t));
    float joy = ease(23.4, 23.9, t) + ease(14.2, 14.6, t) * (1.0 - ease(15.6, 15.9, t));
    return vec4(off, sur, shy, joy);
}

/** The figure's color and cover at `p` on its plane; `face` is the side turned to the glass. */
vec4 man(vec2 p, bool face, float soft, float t) {
    vec3 c = vec3(0.0);
    float a = 0.0;
    float breathe = 0.004 * sin(t * 2.1);
    // robe and shoulders
    float body = smin(limb(p, vec2(0.0, 1.20), vec2(0.0, 0.55), 0.15, 0.26), limb(p, vec2(-0.19, 1.19 + breathe), vec2(0.19, 1.19 + breathe), 0.085, 0.085), 0.09);
    part(c, a, ROBE, body, soft, p, vec2(0.0, 1.0));
    paint(c, ROBE * 0.55, max(abs(fract(p.x * 14.0) - 0.5) / 14.0 - 0.007, body + 0.012), soft);
    part(c, a, SKIN, limb(p, vec2(0.0, 1.29), vec2(0.0, 1.43), 0.062, 0.058), soft, p, vec2(0.0, 1.35));
    if (face) {
        float v = max(body + 0.012, abs(p.x) - (p.y - 1.08) * 0.5);
        paint(c, LINE, v - 0.022, soft);
        paint(c, vec3(0.75, 0.70, 0.60), v - 0.016, soft);
        paint(c, SKIN * 0.9, v + 0.02, soft);
    } else {
        part(c, a, ROBE * 0.8, max(limb(p, vec2(-0.085, 1.33), vec2(0.085, 1.33), 0.033, 0.033), -(p.y - 1.30)), soft, p, vec2(0.0, 1.33));
    }
    vec4 m = mood(t);
    float tilt = 0.06 * sin(t * 0.9) + 0.13 * m.z - 0.08 * m.x;
    vec2 h = vec2(0.0, 1.535 + breathe);
    vec2 q = mat2(cos(tilt), sin(tilt), -sin(tilt), cos(tilt)) * (p - h);
    for (float s = -1.0; s < 2.0; s += 2.0) {
        vec2 e = q - vec2(s * 0.155, -0.005);
        part(c, a, SKIN, sdEll(e, vec2(0.036, 0.052)), soft, e, vec2(0.0));
        paint(c, SKIN * 0.6, sdEll(e - vec2(s * 0.004, 0.0), vec2(0.014, 0.027)), soft);
    }
    part(c, a, SKIN, sdEll(q, vec2(0.150, 0.172)), soft, q, vec2(0.0));
    c += vec3(0.20, 0.17, 0.13) * exp(-dot(q - vec2(-0.05, 0.11), q - vec2(-0.05, 0.11)) * 900.0) * a;
    // tufts above the ears, and on the back a fringe round the crown
    for (float s = -1.0; s < 2.0; s += 2.0) {
        float tuft = smin(length(q - vec2(s * 0.142, 0.045)) - 0.036, length(q - vec2(s * 0.160, 0.082)) - 0.022, 0.02);
        tuft = smin(tuft, length(q - vec2(s * 0.130, 0.088)) - 0.018, 0.015);
        part(c, a, HAIR, tuft, soft, q, vec2(s * 0.14, 0.05));
    }
    if (!face) {
        float fringe = max(sdEll(q, vec2(0.153, 0.175)), q.y - 0.0 + 1.7 * q.x * q.x - 0.01 * sin(q.x * 190.0));
        part(c, a, HAIR, fringe, soft, q, vec2(0.0, -0.05));
        paint(c, HAIR * 0.5, max(sdSeg(q, vec2(0.0, 0.15), vec2(0.018, 0.215)) - 0.004, -1.0), soft);
    } else {
        float blink = max(max(1.0 - sat(abs(t - 0.55) / 0.11), 1.0 - sat(abs(t - 6.1) / 0.11)), 1.0 - sat(abs(t - 26.3) / 0.11));
        vec2 look = vec2(0.006, -0.008) * (1.0 - m.z) + vec2(-0.011, 0.0) * m.z;
        for (float s = -1.0; s < 2.0; s += 2.0) {
            vec2 e = q - vec2(s * 0.058, 0.030);
            float white = sdEll(e, vec2(0.032, 0.031 + 0.010 * m.y));
            float lid = 0.030 - 0.024 * m.x - 0.012 * m.z + 0.02 * m.y;
            if (blink > 0.5 || m.w > 0.6) {
                paint(c, LINE, max(abs(length(e - vec2(0.0, -0.016)) - 0.028) - 0.0055, -e.y - 0.004), soft);
            } else {
                paint(c, LINE, white - 0.006, soft);
                paint(c, vec3(0.90, 0.86, 0.78), white, soft);
                paint(c, LINE, max(length(e - look) - 0.015 + 0.003 * m.y, white), soft);
                paint(c, vec3(1.3), max(length(e - look - vec2(-0.005, 0.006)) - 0.005, white), soft);
                float cover = e.y - lid - s * e.x * 0.45 * m.x;
                paint(c, SKIN * 0.82, max(white - 0.001, -cover), soft);
                paint(c, LINE, max(abs(cover) - 0.0035, white - 0.004), soft);
            }
            float raise = 0.030 * m.y + 0.008 * m.w - 0.006 * m.x + (s > 0.0 ? 0.018 * ease(3.4, 3.8, t) * m.x : 0.0);
            float slant = 0.020 * m.x - 0.016 * m.z;
            paint(c, HAIR * 0.6, limb(e, vec2(-s * 0.030, 0.052 + raise - slant), vec2(s * 0.030, 0.054 + raise + slant), 0.011, 0.007), soft);
        }
        // the mouth, under the mustache
        float open = 0.024 * m.y + 0.010 * m.w;
        vec2 mo = q - vec2(0.0, -0.105);
        if (m.y > 0.4 || m.w > 0.4) {
            float o = m.w > 0.4 ? max(sdEll(mo - vec2(0.0, 0.012), vec2(0.048, 0.035)), mo.y - 0.006) : sdEll(mo, vec2(0.022, open));
            paint(c, LINE, o - 0.006, soft);
            paint(c, vec3(0.22, 0.02, 0.02), o, soft);
        } else {
            float bend = mix(0.016, -0.013, m.x);
            float line_ = abs(mo.y - bend * (mo.x * mo.x / 0.0016 - 0.5)) - 0.0045;
            paint(c, LINE, max(line_, abs(mo.x) - 0.036), soft);
        }
        float twitch = 0.006 * sin(t * 22.0) * m.x * (ease(1.6, 1.8, t) - ease(2.4, 2.6, t));
        float stache = 9.0;
        for (float s = -1.0; s < 2.0; s += 2.0) {
            vec2 tip = vec2(s * 0.125, -0.078 + 0.030 * m.w - 0.028 * m.x + twitch * s + 0.012 * m.y);
            stache = min(stache, smin(limb(q, vec2(s * 0.008, -0.062), vec2(s * 0.062, -0.082), 0.026, 0.024), limb(q, vec2(s * 0.062, -0.082), tip, 0.022, 0.005), 0.012));
        }
        part(c, a, HAIR, stache, soft, q, vec2(0.0, -0.075));
        vec2 n = q - vec2(0.0, -0.028);
        part(c, a, SKIN * vec3(1.1, 0.85, 0.82), sdEll(n, vec2(0.033, 0.038)), soft, n, vec2(0.0));
    }
    // one red pencil behind the ear on the +x side
    float pencil = sdSeg(q, vec2(0.128, -0.055), vec2(0.212, 0.108)) - 0.011;
    part(c, a, vec3(0.75, 0.035, 0.02), pencil, soft, q, vec2(0.17, 0.02));
    paint(c, vec3(0.80, 0.55, 0.30), sdSeg(q, vec2(0.214, 0.112), vec2(0.223, 0.129)) - 0.008 + 0.3 * max(dot(q - vec2(0.214, 0.112), vec2(0.46, 0.89)), 0.0), soft);
    return vec4(c, a);
}

// ---------------------------------------------------------------- arms and hands

/** Where a ray passes nearest a segment: x the distance left after the radius, y the ray's length there. */
vec2 capsule(vec3 ro, vec3 rd, vec3 a, vec3 b, float ra, float rb) {
    vec3 ba = b - a, oa = ro - a;
    float bard = dot(ba, rd), baoa = dot(ba, oa), baba = dot(ba, ba), rdoa = dot(rd, oa);
    float h = sat((baoa - bard * rdoa) / max(baba - bard * bard, 1e-5));
    float s = max(dot(a + ba * h - ro, rd), 0.0);
    return vec2(length(ro + rd * s - a - ba * h) - mix(ra, rb, h), s);
}

struct Hit { float t; vec4 col; };

/** One arm piece as a hit, shaded by how near its middle the ray passes. */
Hit tube(vec3 ro, vec3 rd, vec3 a, vec3 b, float ra, float rb, vec3 ink, float soft, float folds) {
    vec2 k = capsule(ro, rd, a, b, ra, rb);
    float cover = sat(0.5 - (k.x - 0.006) / soft);
    if (cover <= 0.0) return Hit(1e9, vec4(0.0));
    vec3 p = ro + rd * k.y;
    vec3 ba = b - a;
    vec3 n = p - a - ba * sat(dot(p - a, ba) / dot(ba, ba));
    float lit = sat(0.55 + dot(n, vec3(-0.6, 0.7, 0.2)) / max(ra, rb) * 0.7);
    // creases run round the sleeve, deepest toward the elbow
    float along = sat(dot(p - a, ba) / dot(ba, ba));
    float wave = sin(along * 34.0 + 5.0 * dot(n, vec3(1.0, 0.4, 1.0)) / max(ra, rb) + 2.0 * sin(along * 9.0));
    ink *= 1.0 - folds * (0.34 * smoothstep(0.55, 0.95, wave) - 0.12 * smoothstep(0.55, 0.95, -wave));
    vec3 c = mix(LINE, ink * mix(vec3(0.55, 0.56, 0.70), vec3(1.15, 1.1, 1.0), lit), sat(0.5 - k.x / soft));
    return Hit(k.y - ra, vec4(c, cover));
}

// ---------------------------------------------------------------- the room

/** The wall with the glass in it, at z = 0. */
vec3 frontWall(vec2 p, float soft) {
    vec2 g = p * vec2(6.5, 6.5);
    vec2 id = floor(g), f = fract(g) - 0.5;
    vec3 c = vec3(0.022, 0.135, 0.140) * (0.82 + 0.36 * hash(id));
    c += 0.035 * sat(f.y - f.x);
    c = mix(c, vec3(0.20, 0.22, 0.19), sat(0.5 + (max(abs(f.x), abs(f.y)) - 0.47) / (soft * 6.5)));
    return c;
}
/** The glass: an arched pane. */
float glass(vec2 p) {
    float box = sdBox(p - vec2(0.19, 1.34), vec2(0.60, 0.46), 0.03);
    float arch = max(sdEll(p - vec2(0.19, 1.79), vec2(0.60, 0.34)), 1.79 - p.y);
    return min(box, arch);
}
/** The wall behind him, seen only in the glass: a warm window, a towel on a hook, a plant. */
vec3 backWall(vec2 p, float soft, float t) {
    vec3 c = vec3(0.50, 0.30, 0.17) * (0.85 + 0.2 * noise(p * 5.0));
    paint(c, vec3(0.13, 0.065, 0.032) * (0.8 + 0.4 * noise(p * vec2(60.0, 4.0))), p.y - 1.02, soft);
    paint(c, vec3(0.24, 0.12, 0.06), abs(p.y - 1.02) - 0.015, soft);
    float win = sdBox(p - vec2(-0.62, 1.78), vec2(0.21, 0.27), 0.02);
    paint(c, LINE, win - 0.035, soft);
    paint(c, vec3(0.55, 0.40, 0.25), win - 0.025, soft);
    paint(c, mix(vec3(0.95, 0.55, 0.25), vec3(0.20, 0.30, 0.55), sat((p.y - 1.55) * 2.2)), win, soft);
    paint(c, vec3(0.55, 0.40, 0.25), max(min(abs(p.x + 0.62), abs(p.y - 1.78)) - 0.008, win), soft);
    float fold = 0.012 * sin(p.x * 70.0 + sin(p.y * 3.0));
    float towel = sdBox(p - vec2(0.62, 1.42), vec2(0.13 + fold, 0.30), 0.05);
    paint(c, LINE, towel - 0.008, soft);
    paint(c, vec3(0.72, 0.66, 0.52) * (0.85 + 8.0 * fold), towel, soft);
    paint(c, vec3(0.55, 0.05, 0.03), max(abs(p.y - 1.22) - 0.025, towel), soft);
    paint(c, vec3(0.75, 0.5, 0.15), length(p - vec2(0.62, 1.75)) - 0.022, soft);
    for (int i = 0; i < 9; i++) {
        float f = float(i);
        float a = -1.3 + f * 0.33 + 0.03 * sin(t * 1.2 + f);
        vec2 root = vec2(-1.15, 1.12), tip = root + vec2(sin(a), cos(a)) * (0.22 + 0.08 * hash(vec2(f, 3.0)));
        paint(c, vec3(0.035, 0.16, 0.045) * (0.8 + 0.7 * hash(vec2(f, 5.0))), limb(p, mix(root, tip, 0.45), tip, 0.038, 0.004), soft);
        paint(c, vec3(0.03, 0.12, 0.03), sdSeg(p, root, mix(root, tip, 0.6)) - 0.004, soft);
    }
    paint(c, vec3(0.45, 0.13, 0.05), limb(p, vec2(-1.15, 1.10), vec2(-1.15, 0.98), 0.075, 0.055), soft);
    return c * (1.0 - 0.35 * sat(length(p - vec2(-0.3, 1.7)) - 0.5));
}

// ---------------------------------------------------------------- what stands before the glass

/** Everything between the walls along a ray, farthest first; `bg` is the wall the ray ends on. */
vec3 stage(vec3 ro, vec3 rd, vec3 bg, float tEnd, float soft, float t) {
    Hit hits[20];
    int n = 0;
    // the sheet
    vec3 mid = sheetAt(t);
    float ya = yaw(t) * 3.14159265, pa = pitch(t) * 3.14159265;
    vec3 U = vec3(cos(ya), 0.0, -sin(ya));
    vec3 V = vec3(0.0, cos(pa), -sin(pa));
    vec3 N = cross(U, V);
    float facing = dot(rd, N);
    float st = dot(mid - ro, N) / (abs(facing) < 1e-4 ? 1e-4 : facing);
    if (st > 0.0 && st < tEnd) {
        vec3 p = ro + rd * st - mid;
        vec2 q = vec2(dot(p, U), dot(p, V));
        float s = soft * st / max(abs(facing), 0.15);
        float card = sdBox(q, HALF, 0.014);
        float ink = word(q / 0.94) * 0.94;
        bool inkSide = dot(N, -rd) > 0.0;
        float shade = 0.72 + 0.28 * abs(N.z) + 0.10 * sat(0.5 - q.x + q.y);
        float clear_ = clearness(t);
        vec3 c;
        float a;
        if (clear_ > 0.5) {
            float gloss = smoothstep(0.05, 0.0, abs(q.x + q.y * 0.7 + 0.19 - 0.04 * sin(t * 1.3))) + 0.5 * smoothstep(0.02, 0.0, abs(q.x + q.y * 0.7 + 0.09));
            c = vec3(0.50, 0.66, 0.72) + gloss;
            a = 0.12 + 0.35 * gloss;
            // the zip along the top
            float zip = sdBox(q - vec2(0.0, HALF.y - 0.022), vec2(HALF.x, 0.008), 0.004);
            c = mix(c, vec3(0.05, 0.22, 0.60), sat(0.5 - zip / s));
            a = max(a, sat(0.5 - zip / s));
            float rim = abs(card + 0.004) - 0.0035;
            a = max(a, 0.8 * sat(0.5 - rim / s));
            c = mix(c, vec3(0.62, 0.02, 0.015), sat(0.5 - ink / s));
            a = max(a, sat(0.5 - ink / s));
        } else {
            c = vec3(0.86, 0.79, 0.62) * shade * (0.96 + 0.08 * noise(q * 220.0));
            if (inkSide) c = mix(c, vec3(0.55, 0.018, 0.012), sat(0.5 - ink / s));
            else c *= 0.78;
            a = 1.0;
        }
        c = mix(c, LINE, sat(0.5 - (abs(card) - 0.004) / s));
        a *= sat(0.5 - (card - 0.004) / s);
        if (a > 0.0) hits[n++] = Hit(st, vec4(c, a));
    }
    // the man
    float mt = (0.82 - ro.z) / rd.z;
    if (mt > 0.0 && mt < tEnd) {
        vec3 p = ro + rd * mt;
        if (abs(p.x) < 0.5 && p.y < 1.8) {
            vec4 m = man(p.xy - vec2(MAN, 0.0), rd.z > 0.0, soft * mt, t);
            if (m.a > 0.0) hits[n++] = Hit(mt, m);
        }
    }
    // the arms, and a hand with a thumb at each side of the sheet
    float wide = max(abs(cos(ya)), 0.12) * HALF.x;
    for (float s = -1.0; s < 2.0; s += 2.0) {
        vec3 hand = mid + vec3(s * (wide + 0.034), -0.045, 0.012);
        vec3 shoulder = vec3(MAN + s * 0.21, 1.13, 0.85);
        vec3 elbow = s > 0.0 ? vec3(0.90, 0.40, 0.68) : vec3(-0.46, 0.76, 0.58);
        vec3 wrist = hand + vec3(s * 0.022, -0.062, 0.004);
        vec3 cuff = mix(elbow, wrist, 0.93);
        Hit h = tube(ro, rd, shoulder, elbow, 0.048, 0.046, ROBE, soft * 2.6, 0.7);
        if (h.t < tEnd) hits[n++] = h;
        h = tube(ro, rd, elbow, cuff, 0.058, 0.037, ROBE, soft * 2.6, 1.0);
        if (h.t < tEnd) hits[n++] = h;
        // the palm, drawn under the cuff that ends on it
        h = tube(ro, rd, wrist, hand + vec3(s * 0.006, -0.008, 0.0), 0.024, 0.031, SKIN, soft * 2.6, 0.0);
        if (h.t < tEnd) hits[n++] = h;
        h = tube(ro, rd, cuff, mix(elbow, wrist, 1.0), 0.042, 0.038, vec3(0.75, 0.66, 0.46), soft * 2.6, 0.0);
        if (h.col.a > 0.0) h.t -= 0.06;
        if (h.t < tEnd) hits[n++] = h;
        // three fingers hooked over the edge and the thumb below them
        for (int f = 0; f < 4; f++) {
            float up = f == 3 ? -0.040 : 0.040 - 0.026 * float(f);
            vec3 root = hand + vec3(s * 0.006, up - 0.004, 0.0);
            vec3 end = hand + vec3(-s * (f == 3 ? 0.052 : 0.046 - 0.004 * float(f)), up + (f == 3 ? 0.022 : 0.004), 0.0);
            Hit d = tube(ro, rd, root, end, f == 3 ? 0.019 : 0.0135, f == 3 ? 0.013 : 0.0115, SKIN, soft * 2.2, 0.0);
            // behind the sheet from the glass's side, over it from his
            if (d.col.a > 0.0) d.t = rd.z > 0.0 ? st + 0.002 : min(d.t, st - 0.001) - 0.001 * float(f);
            if (d.t < tEnd) hits[n++] = d;
        }
    }
    vec3 c = bg;
    for (int k = 0; k < 20; k++) {
        int best = -1;
        float far = -1e8;
        for (int i = 0; i < n; i++) if (hits[i].t > far && hits[i].t < 1e8) { far = hits[i].t; best = i; }
        if (best < 0) break;
        c = mix(c, hits[best].col.rgb, hits[best].col.a);
        hits[best].t = 1e9;
    }
    return c;
}

// ---------------------------------------------------------------- the film

/**
 * The framing at `t`: xy the point of the flat picture drawn in on, z the enlargement, w where on the screen
 * that point sits, above the middle. Wide, the point stays put; close, the two words fill the picture.
 */
vec4 camera(float t) {
    vec4 wide = vec4(0.0, 0.0, 1.0, 0.0);
    vec4 words = vec4(0.12, -0.11, 1.28, -0.18);
    vec4 turn = vec4(0.30, 0.14, 1.55, -0.07);
    vec4 c = wide;
    c.z += 0.04 * sat(t / 8.0) * step(t, 8.0);
    c = mix(c, vec4(0.34, 0.24, 1.13, 0.227), ease(2.8, 4.0, t) * (1.0 - ease(6.4, 7.6, t)));
    c = mix(c, words + vec4(0.0, 0.0, 0.05 * sat((t - 11.0) / 4.0), 0.0), ease(10.7, 11.5, t) * (1.0 - ease(14.9, 15.6, t)));
    c = mix(c, turn, ease(17.0, 17.8, t));
    c = mix(c, words + vec4(0.0, 0.0, -0.08, 0.0), ease(20.0, 20.7, t));
    return mix(c, wide, ease(23.2, 23.9, t));
}

vec3 film(vec2 uv, float t) {
    // a level camera over his shoulder, its lens shifted
    vec4 cam = camera(t);
    float k = 2.78 * cam.z;
    vec3 ro = vec3(0.88, 2.62, 3.20);
    vec2 v = (uv - vec2(cam.x * 0.946, cam.w)) * (2.94 / k) + cam.xy;
    vec3 rd = normalize(vec3((v - vec2(0.54, 1.19)) / 2.94, -1.0));
    float soft = 1.35 / (iResolution.x * k);
    float wt = -ro.z / rd.z;
    vec2 w = (ro + rd * wt).xy;
    float g = glass(w);
    vec3 bg = frontWall(w, soft * wt);
    bg *= 1.0 - 0.5 * exp(-max(g - 0.04, 0.0) * 16.0);
    paint(bg, LINE, g - 0.075, soft * wt);
    float ang = atan(w.y - 1.45, w.x - 0.19);
    vec3 brass = vec3(0.55, 0.33, 0.07) * (0.65 + 0.9 * pow(sat(0.5 + 0.5 * cos(ang - 2.2)), 3.0) + 0.25 * noise(w * 40.0));
    paint(bg, brass, g - 0.065, soft * wt);
    paint(bg, brass * 1.6, abs(g - 0.036) - 0.008, soft * wt);
    paint(bg, LINE, g - 0.010, soft * wt);
    if (g < 0.0) {
        // the glass: the same ray with its depth turned back
        vec3 o = ro + rd * wt;
        vec3 d = vec3(rd.xy, -rd.z);
        float bt = (3.0 - o.z) / d.z;
        vec3 seen = stage(o, d, backWall((o + d * bt).xy, soft * (wt + bt), t), bt, soft * (1.0 + wt / 2.0), t);
        vec3 inGlass = seen * vec3(0.90, 0.97, 0.95);
        float streak = smoothstep(0.10, 0.0, abs(w.x + 0.5 * w.y - 0.55 - 0.02 * sin(t * 0.7))) * 0.05;
        bg = mix(bg, inGlass + streak, sat(0.5 - g / (soft * wt)));
    }
    // the lamp over the glass
    vec2 lp = w - vec2(0.19, 2.24);
    bg += vec3(1.0, 0.65, 0.28) * 0.20 * exp(-dot(lp * vec2(1.5, 3.0), lp * vec2(1.5, 3.0))) * (1.0 + 0.03 * sin(t * 9.0));
    float bulb = sdSeg(lp, vec2(-0.15, 0.0), vec2(0.15, 0.0)) - 0.030;
    paint(bg, LINE, bulb - 0.010, soft * wt);
    paint(bg, vec3(1.5, 1.15, 0.65) * (1.0 - 6.0 * abs(lp.y)), bulb, soft * wt);
    for (float s = -1.0; s < 2.0; s += 2.0) paint(bg, brass * 1.3, sdBox(lp - vec2(s * 0.185, 0.0), vec2(0.03, 0.042), 0.012), soft * wt);
    paint(bg, brass, sdBox(lp - vec2(0.0, 0.055), vec2(0.20, 0.022), 0.012), soft * wt);
    // a shelf with a cup and two brushes, under the glass
    paint(bg, vec3(0.30, 0.17, 0.08), sdBox(w - vec2(0.55, 0.76), vec2(0.42, 0.022), 0.008), soft * wt);
    paint(bg, vec3(0.75, 0.72, 0.62) * (0.7 + 3.0 * (w.x - 0.78 > 0.0 ? 0.08 : 0.16)), sdBox(w - vec2(0.80, 0.85), vec2(0.045, 0.065), 0.02), soft * wt);
    vec3 c = stage(ro, rd, bg, wt, soft, t);
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    vec3 c = film(uv, iTime);
    c *= 1.0 - 0.22 * dot(uv * vec2(0.9, 0.55), uv * vec2(0.9, 0.55));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.15) / (1.0 + c * 0.28);
    c = pow(c, vec3(1.0 / 2.2));
    fragColor = vec4(c + (hash(fragCoord + iTime) - 0.5) / 255.0, 1.0);
}
