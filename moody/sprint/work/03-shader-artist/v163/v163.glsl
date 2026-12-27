// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V163: The wall that kept the secret. A round stone hall (a cylinder of radius `R`, ray-cast, open above
// `WALL`) and four people drawn with 2D distance functions at the projection of where they stand. The small
// lights are sound: each is one ray launched at a small angle `a` from the wall's tangent, which in a circle
// reflects into equal chords of length `2 R sin a`, each turning it by `2 a`, so its place after `d` meters is
// closed form. The fan of angles stays near the wall, and none of it crosses the middle. Their speed is slowed
// about sixtyfold to be seen.

const float R = 5.0, WALL = 5.6, PI = 3.14159265, TAU = 6.2831853;
const vec3 INK = vec3(0.13, 0.08, 0.10), GOLD = vec3(1.0, 0.72, 0.25);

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
float fbm(vec2 p) { return 0.55 * noise(p) + 0.3 * noise(p * 2.1 + 7.3) + 0.15 * noise(p * 4.7 + 2.9); }

// ---------------------------------------------------------------- the hall

struct Cam { vec3 ro, fw, rt, up; float f; };
Cam look(vec3 ro, vec3 at, float f) {
    vec3 fw = normalize(at - ro), rt = normalize(cross(fw, vec3(0, 1, 0)));
    return Cam(ro, fw, rt, cross(rt, fw), f);
}
/** Screen place of a point, `y` down in a 1080x1920 frame, and in `z` the pixels one meter spans there. */
vec3 proj(Cam c, vec3 x) {
    vec3 v = x - c.ro;
    float z = max(dot(v, c.fw), 0.05);
    return vec3(540.0 + c.f * dot(v, c.rt) / z, 960.0 - c.f * dot(v, c.up) / z, c.f / z);
}

/** The floor and the wall, by day (`eve` 0) or in the evening (`eve` 1). */
vec3 hall(Cam c, vec2 P, float eve) {
    vec3 rd = normalize(c.fw * c.f + c.rt * (P.x - 540.0) + c.up * (960.0 - P.y));
    vec3 ro = c.ro;
    float tf = rd.y < -0.001 ? -ro.y / rd.y : 1e5;
    vec3 fp = ro + rd * tf;
    float A = dot(rd.xz, rd.xz), B = dot(ro.xz, rd.xz), C = dot(ro.xz, ro.xz) - R * R;
    float tw = (-B + sqrt(max(B * B - A * C, 0.0))) / max(A, 1e-5);
    vec3 wp = ro + rd * tw;
    bool floorHit = tf < 1e4 && length(fp.xz) < R;
    vec3 warm = mix(vec3(1.0, 0.95, 0.83), vec3(1.0, 0.58, 0.30), eve);
    vec3 shade = mix(vec3(0.55, 0.55, 0.66), vec3(0.20, 0.22, 0.42), eve);
    vec3 col;
    if (floorHit) {
        float r = length(fp.xz), a = atan(fp.z, fp.x);
        float ring = floor(r / 0.8);
        float n = ring < 1.0 ? 6.0 : 6.0 + 8.0 * ring;
        float u = a / TAU * n + 0.5 * mod(ring, 2.0);
        vec2 id = vec2(floor(u), ring);
        float gap = min(abs(fract(r / 0.8 + 0.5) - 0.5) * 0.8, abs(fract(u + 0.5) - 0.5) * TAU * max(r, 0.3) / n);
        col = mix(vec3(0.70, 0.62, 0.52), vec3(0.55, 0.50, 0.46), hash(id)) * (0.82 + 0.32 * fbm(fp.xz * 2.3));
        col = mix(col * 0.55, col, ease(0.008, 0.028 + 0.002 * tf, gap));
        // the light of three windows lies on the floor
        float patchy = 0.0;
        for (int i = 0; i < 3; i++) {
            float wa = -PI * 0.5 + float(i - 1) * PI / 3.0;
            vec2 dir = vec2(cos(wa), sin(wa)), q = fp.xz - dir * mix(2.9, 1.6, eve);
            vec2 l = vec2(dot(q, vec2(-dir.y, dir.x)), dot(q, dir));
            patchy += (1.0 - ease(0.30, 0.55, abs(l.x))) * (1.0 - ease(0.9, 1.4, abs(l.y))) * step(0.06, abs(l.x));
        }
        col *= mix(shade + 0.28, warm * 1.35, sat(patchy) * 0.8);
        col *= 1.0 - 0.38 * ease(R - 0.8, R, r);
    } else if (wp.y > 0.0 && wp.y < WALL && tw > 0.0) {
        float a = atan(wp.z, wp.x), along = a * R, y = wp.y;
        float row = floor(y / 0.52);
        float u = along / 1.15 + 0.5 * mod(row, 2.0);
        float gap = min(abs(fract(y / 0.52 + 0.5) - 0.5) * 0.52, abs(fract(u + 0.5) - 0.5) * 1.15);
        vec2 id = vec2(floor(u), row);
        col = mix(vec3(0.80, 0.70, 0.55), vec3(0.66, 0.58, 0.50), hash(id)) * (0.8 + 0.34 * fbm(vec2(along, y) * 3.0));
        col = mix(col * 0.6, col, ease(0.006, 0.026 + 0.0015 * tw, gap));
        col *= 0.96 + 0.08 * ease(0.0, 0.05, fract(y / 0.52) * 0.52);
        // arched windows, one every sixty degrees
        float wu = (fract(a / (PI / 3.0)) - 0.5) * (PI / 3.0) * R;
        vec2 w = vec2(wu, y - 3.2);
        float arch = w.y > 0.7 ? length(vec2(w.x, w.y - 0.7)) - 0.55 : max(abs(w.x) - 0.55, -w.y - 0.7);
        col *= 1.0 - 0.3 * (1.0 - ease(0.0, 0.3, arch));
        col = mix(col, vec3(0.86, 0.78, 0.64), 1.0 - ease(0.10, 0.12, arch));
        vec3 sky = mix(mix(vec3(0.95, 0.93, 0.80), vec3(0.55, 0.76, 0.95), sat(w.y * 0.6 + 0.4)),
                       mix(vec3(1.0, 0.55, 0.25), vec3(0.28, 0.20, 0.45), sat(w.y * 0.6 + 0.4)), eve);
        sky *= 0.95 + 0.1 * noise(w * 3.0);
        float bars = min(abs(w.x), abs(fract(w.y / 0.55) - 0.5) * 0.55);
        sky = mix(INK, sky, ease(0.018, 0.035, bars));
        float inWin = 1.0 - ease(-0.01, 0.01, arch);
        col = mix(col * mix(shade + 0.30, warm * 0.9 + 0.1, ease(0.0, 4.5, y) * (1.0 - 0.4 * eve)), sky, inWin);
        // a ledge to sit on, a band, and the rim of the wall
        col *= 1.0 - 0.35 * (1.0 - ease(0.0, 0.25, y));
        col = mix(col, vec3(0.45, 0.36, 0.32) * (shade + 0.4), 1.0 - ease(0.04, 0.06, abs(y - 2.15)));
        col = mix(col, vec3(0.92, 0.84, 0.70) * (shade + 0.3), ease(WALL - 0.3, WALL - 0.28, y));
    } else {
        col = mix(vec3(0.11, 0.07, 0.10), vec3(0.05, 0.04, 0.09), eve) * (0.8 + 0.4 * noise(P * 0.01));
    }
    return col;
}

// ---------------------------------------------------------------- the lights

/** `count` rays of one whisper from the wall angle `phi`, going `way` (1 or -1), `d` meters on. */
void whisper(inout vec3 col, Cam c, vec2 P, float phi, float way, float d, float height, float strength, float size, float spread) {
    if (d <= 0.0 || strength <= 0.0) return;
    for (int i = 0; i < 34; i++) {
        float k = float(i);
        float a = 0.06 + 0.40 * fract(k * 0.618034);
        float chord = 2.0 * R * sin(a);
        float own = d - spread * fract(k * 0.3819);
        for (int j = 0; j < 4; j++) {
            float m = own - 0.16 * float(j);
            if (m < 0.0) break;
            float n = floor(m / chord), f = m / chord - n;
            float a0 = phi + way * 2.0 * a * n, a1 = a0 + way * 2.0 * a;
            vec2 xz = 0.96 * R * mix(vec2(cos(a0), sin(a0)), vec2(cos(a1), sin(a1)), f);
            float hop = height + 0.45 * (hash(vec2(k, 3.0)) - 0.5) + 0.07 * sin(m * 5.0 + k);
            vec3 s = proj(c, vec3(xz.x, hop, xz.y));
            if (dot(vec3(xz.x, hop, xz.y) - c.ro, c.fw) < 0.3) continue;
            float rad = max(s.z * 0.028 * size * (1.0 - 0.18 * float(j)), 3.0);
            float q = length(P - s.xy) / rad;
            float fade = strength * (1.0 - 0.24 * float(j));
            col = mix(col, vec3(1.0, 0.93, 0.66), fade * (1.0 - ease(0.7, 1.15, q)));
            col += GOLD * fade * 0.16 * exp(-q * q * 0.12);
        }
    }
}

// ---------------------------------------------------------------- people

struct Pose {
    vec2 handL, handR;
    vec2 look;
    float turn, tilt, lean, lid, mouth, smile, brow;
    vec3 elbowL, elbowR; // where an elbow is held, and in `z` how far it overrides the bent arm's own
};
Pose stand(float h) {
    return Pose(vec2(-0.2, 0.42) * h, vec2(0.2, 0.42) * h, vec2(0), 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, vec3(0), vec3(0));
}

float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float limb(vec2 p, vec2 a, vec2 b, float r1, float r2) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(r1, r2, h);
}
/** A trapezoid from `y0`, `w0` wide each side, to `y1`, `w1` wide, its corners rounded. */
float gown(vec2 p, float y0, float y1, float w0, float w1, float round_) {
    float h = sat((p.y - y0) / (y1 - y0));
    float side = abs(p.x) - mix(w0, w1, pow(h, 0.8));
    return max(side, max(y0 - p.y, p.y - y1)) - round_;
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

/** Lays a shape over `col` with an inked edge; `aa` is one pixel in the shape's own units. */
void paint(inout vec3 col, float d, vec3 fill, float aa, float ink) {
    col = mix(col, INK, 0.85 * (1.0 - ease(ink - aa, ink + aa, d)));
    col = mix(col, fill, 1.0 - ease(-aa, aa, d));
}
/** An arm bent at an elbow that hangs out and down, the hand with a thumb. */
void arm(inout vec3 col, vec2 q, vec2 sh, vec2 hand, float len, float side, vec3 cloth, vec3 skin, float w, float aa, vec3 held) {
    vec2 v = hand - sh;
    float dist = clamp(length(v), 0.001, len * 0.995);
    hand = sh + v / max(length(v), 0.001) * dist;
    float bend = sqrt(max(len * len * 0.25 - dist * dist * 0.25, 0.0));
    vec2 nrm = normalize(vec2(-v.y, v.x));
    if (nrm.x * side < 0.0) nrm = -nrm;
    vec2 el = mix(sh + (hand - sh) * 0.5 + nrm * bend * 0.8, held.xy, held.z);
    float d = min(limb(q, sh, el, w, w * 0.82), limb(q, el, hand, w * 0.82, w * 0.62));
    paint(col, d, cloth * (0.9 + 0.2 * ease(-w, w, q.x - mix(sh.x, hand.x, 0.5))), aa, aa * 1.6);
    vec2 dir = normalize(hand - el);
    float fist = limb(q, hand + dir * w * 0.3, hand + dir * w * 1.1, w * 0.68, w * 0.5);
    float thumb = limb(q, hand + dir * w * 0.45, hand + dir * w * 0.9 + vec2(-side, 0.55) * w * 0.72, w * 0.26, w * 0.2);
    paint(col, min(fist, thumb), skin, aa, aa * 1.6);
}

/**
 * One person, feet at the screen point `foot`, `s` pixels to the meter. `kind`: 0 Aunt Rosa, 1 Ben, 2 Pia, 3 the
 * sweeper. `eve` turns the colors to lamplight.
 */
void person(inout vec3 col, vec2 P, vec2 foot, float s, int kind, Pose z, float eve) {
    vec2 q = vec2(P.x - foot.x, foot.y - P.y) / s;
    float h = kind == 0 ? 3.3 : kind == 3 ? 1.85 : 1.45;
    if (abs(q.x) > h * 0.75 || q.y < -0.2 || q.y > h * 1.3) return;
    float aa = 0.8 / s;
    vec3 tint = mix(vec3(1.0), vec3(0.98, 0.76, 0.68), eve);
    vec3 cloth = (kind == 0 ? vec3(0.36, 0.15, 0.33) : kind == 1 ? vec3(0.09, 0.50, 0.52) : kind == 2 ? vec3(0.88, 0.56, 0.12) : vec3(0.38, 0.42, 0.24)) * tint;
    vec3 skin = (kind == 2 ? vec3(0.62, 0.40, 0.27) : kind == 0 ? vec3(0.94, 0.75, 0.62) : kind == 3 ? vec3(0.86, 0.64, 0.50) : vec3(0.97, 0.76, 0.60)) * tint;
    vec3 hair = (kind == 0 ? vec3(0.70, 0.68, 0.72) : kind == 1 ? vec3(0.62, 0.24, 0.10) : kind == 2 ? vec3(0.10, 0.07, 0.11) : vec3(0.92, 0.90, 0.86)) * tint;
    float head = kind == 0 ? 0.135 * h : kind == 3 ? 0.14 * h : 0.19 * h;
    float shoulder = kind == 0 ? 0.135 * h : 0.14 * h;

    // the shadow on the floor
    col *= 1.0 - 0.4 * (1.0 - ease(0.6, 1.2, length(q / vec2(h * 0.27, h * 0.045))));

    vec2 hip = vec2(0, h * (kind == 0 ? 0.42 : 0.30));
    vec2 b = rot(z.lean) * (q - hip) + hip;
    // legs and shoes
    for (int i = -1; i <= 1; i += 2) {
        float side = float(i);
        float leg = limb(q, vec2(side * 0.06 * h, hip.y), vec2(side * 0.07 * h, 0.04 * h), 0.035 * h, 0.028 * h);
        paint(col, leg, (kind == 0 ? vec3(0.17, 0.10, 0.18) : vec3(0.25, 0.22, 0.30)) * tint, aa, aa * 1.6);
        paint(col, sdEll(q - vec2(side * 0.09 * h, 0.028 * h), vec2(0.07, 0.032) * h), vec3(0.20, 0.11, 0.09), aa, aa * 1.6);
    }
    float top = h - head * 1.95;
    // body
    float body = kind == 0 ? gown(b, 0.07 * h, top, 0.21 * h, shoulder * 0.72, 0.035 * h)
               : kind == 2 ? gown(b, 0.17 * h, top, 0.19 * h, shoulder * 0.62, 0.03 * h)
               : gown(b, 0.24 * h, top, 0.12 * h, shoulder * 0.68, 0.05 * h);
    vec3 dress = cloth * (0.82 + 0.3 * ease(-0.2 * h, 0.15 * h, b.x + 0.03 * h * sin(b.y / h * 23.0)));
    if (kind == 0) dress *= 1.0 - 0.18 * ease(0.6, 0.95, abs(sin(b.x / h * 38.0))) * (1.0 - ease(0.3 * h, 0.55 * h, b.y));
    if (kind == 1) dress = mix(dress, vec3(0.93, 0.88, 0.74) * tint, step(abs(fract(b.y / h * 9.0) - 0.5), 0.13));
    paint(col, body, dress, aa, aa * 2.0);
    if (kind == 0) paint(col, sdEll(b - vec2(0, top - 0.015 * h), vec2(0.09, 0.028) * h), vec3(0.93, 0.89, 0.80) * tint, aa, aa * 1.6);
    if (kind == 3) paint(col, limb(b, vec2(0, top), vec2(0.01 * h, 0.32 * h), 0.004 * h, 0.004 * h), INK, aa, 0.0);

    // neck and head
    vec2 neck = vec2(0, top);
    vec2 hc = vec2(z.turn * head * 0.12, top + head * 0.93);
    paint(col, limb(b, neck - vec2(0, 0.02 * h), hc, head * 0.26, head * 0.26), skin * 0.86, aa, aa * 1.4);
    vec2 p = rot(z.tilt) * (b - hc) / head;
    float a = aa / head;
    // hair behind
    if (kind == 0) paint(col, sdEll(p - vec2(-0.15 * z.turn, 0.92), vec2(0.52, 0.46)) * head, hair * (0.85 + 0.3 * noise(p * vec2(20.0, 5.0))), aa, aa * 1.6);
    if (kind == 2)
        for (int i = -1; i <= 1; i += 2) {
            float side = float(i);
            for (int j = 0; j < 4; j++) {
                float fj = float(j);
                vec2 at = vec2(side * (0.88 + 0.09 * fj) - 0.1 * z.turn, -0.15 - 0.33 * fj);
                paint(col, sdEll(p - at, vec2(0.23, 0.22) * (1.0 - 0.1 * fj)) * head, hair, aa, aa * 1.6);
            }
            paint(col, sdEll(p - vec2(side * 1.22 - 0.1 * z.turn, -1.43), vec2(0.17, 0.11)) * head, vec3(0.86, 0.20, 0.20) * tint, aa, aa * 1.4);
        }
    for (int i = -1; i <= 1; i += 2) {
        float side = float(i);
        paint(col, sdEll(p - vec2(side * 0.84 - 0.12 * z.turn, -0.08), vec2(0.16, 0.22)) * head, skin * 0.93, aa, aa * 1.4);
    }
    vec2 pf = p;
    pf.x *= 1.0 + 0.16 * ease(-0.1, -0.9, pf.y) * (kind == 0 ? 1.6 : 0.4);
    float face = sdEll(pf, kind == 0 ? vec2(0.80, 1.02) : vec2(0.90, 0.92));
    vec3 fc = skin * (0.9 + 0.14 * ease(-0.6, 0.7, p.x + 0.4 * p.y));
    for (int i = -1; i <= 1; i += 2)
        fc = mix(fc, fc * vec3(1.08, 0.72, 0.70), 0.7 * (1.0 - ease(0.05, 0.32, length(p - vec2(float(i) * 0.52 + 0.14 * z.turn, -0.3 + 0.05 * z.smile)))));
    paint(col, face * head, fc, aa, aa * 2.0);
    // eyes, lids, and brows
    for (int i = -1; i <= 1; i += 2) {
        float side = float(i);
        vec2 e = p - vec2(side * 0.33 + 0.2 * z.turn, 0.02);
        vec2 size = vec2(0.19, 0.22);
        float open_ = max(z.lid, 0.0);
        float eye = max(sdEll(e, size), abs(e.y) - size.y * open_);
        if (open_ > 0.12) {
            paint(col, eye * head, vec3(0.98, 0.96, 0.92) * tint, aa, aa * 1.5);
            vec2 ir = e - z.look * vec2(0.07, 0.08);
            col = mix(col, vec3(0.20, 0.10, 0.08), 1.0 - ease(-a, a, max(length(ir) - 0.115, eye)));
            col = mix(col, vec3(1.0), 1.0 - ease(-a, a, max(length(ir - vec2(0.04, 0.045)) - 0.035, eye)));
        } else {
            float lidline = abs(e.y + (z.smile > 0.4 ? 3.2 : -1.2) * e.x * e.x - (z.smile > 0.4 ? 0.04 : -0.02)) - 0.028;
            col = mix(col, INK, 1.0 - ease(-a, a, max(lidline, abs(e.x) - 0.17)));
        }
        float by = 0.32 - 0.12 * max(z.brow, 0.0) - 0.14 * max(-z.brow, 0.0) * -1.0;
        vec2 ba = vec2(side * 0.14, by - 0.06 * z.brow), bb = vec2(side * 0.53, by + 0.07 * z.brow);
        float brow = limb(p - vec2(0.2 * z.turn, 0), ba, bb, 0.045, 0.028);
        col = mix(col, kind == 3 ? hair * 0.85 : hair * 0.55, 1.0 - ease(-a, a, brow));
    }
    // mouth
    vec2 m = p - vec2(0.2 * z.turn, -0.52);
    m.y -= z.smile * 1.3 * m.x * m.x - 0.03 * z.smile;
    if (z.mouth > 0.05) {
        float o = sdEll(m, vec2(0.11 + 0.14 * max(z.smile, 0.0), 0.03 + 0.17 * z.mouth));
        paint(col, o * head, vec3(0.38, 0.08, 0.10), aa, aa * 1.5);
        col = mix(col, vec3(0.90, 0.42, 0.42) * tint, 1.0 - ease(-a, a, max(o + 0.02, sdEll(m - vec2(0, -0.14 * z.mouth), vec2(0.14, 0.09)))));
    } else {
        col = mix(col, vec3(0.45, 0.14, 0.14), 1.0 - ease(-a, a, max(abs(m.y) - 0.028, abs(m.x) - 0.17 - 0.06 * z.smile)));
    }
    // nose
    vec2 n = p - vec2(0.3 * z.turn, -0.16);
    float side = z.turn < 0.0 ? -1.0 : 1.0;
    float nose = kind == 0 ? limb(n, vec2(0, 0.18), vec2(side * 0.14, -0.14), 0.05, 0.11) : sdEll(n, vec2(0.11, 0.09));
    paint(col, nose * head, skin * vec3(1.02, 0.90, 0.86), aa, aa * 1.1);
    // hair in front, and what each one wears
    if (kind == 0) {
        float cap = max(sdEll(p - vec2(0, 0.06), vec2(0.88, 1.07)), -sdEll(p - vec2(0.2 * z.turn, -0.40), vec2(0.92, 1.12)));
        paint(col, cap * head, hair * (0.82 + 0.36 * noise(vec2(p.x * 16.0 + p.y * 4.0, p.y * 3.0))), aa, aa * 1.5);
        for (int i = -1; i <= 1; i += 2) {
            vec2 g = p - vec2(float(i) * 0.34 + 0.21 * z.turn, -0.05);
            col = mix(col, vec3(0.30, 0.20, 0.12), 1.0 - ease(-a, a, abs(length(g) - 0.27) - 0.022));
        }
        col = mix(col, vec3(0.30, 0.20, 0.12), 1.0 - ease(-a, a, limb(p - vec2(0.21 * z.turn, -0.05), vec2(-0.08, 0.04), vec2(0.08, 0.04), 0.02, 0.02)));
    } else if (kind == 1) {
        float cap = max(sdEll(p - vec2(0, 0.14), vec2(1.02, 0.98)), 0.36 - p.y + 0.16 * abs(fract(p.x * 2.3 + 0.2) - 0.5) - 0.34 * p.x * p.x);
        cap = min(cap, limb(p, vec2(0.05, 1.0), vec2(0.42, 1.34), 0.17, 0.03));
        paint(col, cap * head, hair * (0.85 + 0.3 * noise(vec2(p.x * 9.0 - p.y * 5.0, p.y * 3.0))), aa, aa * 1.6);
    } else if (kind == 2) {
        float cap = max(sdEll(p - vec2(0, 0.1), vec2(0.99, 0.95)), 0.42 - p.y - 0.42 * p.x * p.x + 0.03 * sin(p.x * 14.0));
        paint(col, cap * head, hair, aa, aa * 1.6);
    } else {
        float cap = max(sdEll(p - vec2(0, 0.42), vec2(0.98, 0.72)), 0.50 - p.y);
        cap = min(cap, sdEll(p - vec2(0.62 * side, 0.52), vec2(0.55, 0.13)));
        paint(col, cap * head, vec3(0.40, 0.28, 0.22) * tint, aa, aa * 1.6);
        for (int i = -1; i <= 1; i += 2) {
            float k = float(i);
            paint(col, limb(m, vec2(k * 0.04, 0.14), vec2(k * 0.46, -0.02), 0.13, 0.04) * head, hair, aa, aa * 1.2);
        }
    }
    float reach = h * (kind == 0 ? 0.45 : 0.40);
    arm(col, b, vec2(-shoulder * 0.78, top - 0.05 * h), z.handL, reach, -1.0, cloth, skin, h * (kind == 0 ? 0.036 : 0.042), aa, z.elbowL);
    arm(col, b, vec2(shoulder * 0.78, top - 0.05 * h), z.handR, reach, 1.0, cloth, skin, h * (kind == 0 ? 0.036 : 0.042), aa, z.elbowR);
}

/** A broom from the grip `a` to the floor at `b`, in screen pixels. */
void broom(inout vec3 col, vec2 P, vec2 a, vec2 b, float s) {
    vec2 dir = normalize(b - a), nrm = vec2(-dir.y, dir.x);
    paint(col, limb(P, a - dir * 0.12 * s, b, 0.022 * s, 0.022 * s), vec3(0.55, 0.34, 0.17), 1.0, 2.0);
    vec2 l = vec2(dot(P - b, nrm), dot(P - b, dir));
    float w = (0.09 + 0.45 * max(l.y / s, 0.0)) * s;
    float d = max(abs(l.x) - w, max(-l.y, l.y - 0.3 * s - 0.04 * s * sin(l.x / s * 90.0)));
    vec3 straw = vec3(0.86, 0.66, 0.24) * (0.75 + 0.4 * step(0.45, fract(l.x / w * 4.0)));
    paint(col, d, straw, 1.0, 2.0);
    paint(col, max(abs(l.x) - w - 0.01 * s, abs(l.y - 0.03 * s) - 0.03 * s), vec3(0.55, 0.14, 0.12), 1.0, 2.0);
}

/** An open hand laid flat, its wrist at the screen point `at`, the fingers up and a little to `side`. */
void palm(inout vec3 col, vec2 P, vec2 at, float s, float side, vec3 skin) {
    vec2 q = vec2(P.x - at.x, at.y - P.y) / s;
    float d = sdEll(q - vec2(0.0, 0.07), vec2(0.085, 0.095));
    for (int i = 0; i < 4; i++) {
        float k = float(i) - 1.5;
        d = min(d, limb(q, vec2(k * 0.042, 0.11), vec2(k * 0.062 + side * 0.02, 0.25 - 0.014 * k * k), 0.022, 0.019));
    }
    d = min(d, limb(q, vec2(-side * 0.06, 0.05), vec2(-side * 0.15, 0.13), 0.028, 0.021));
    paint(col, d, skin, 1.0 / s, 1.6 / s);
}

/** A clenched hand at the screen point `at`, knuckles up, `s` pixels to the meter, `squeeze` closing it tighter. */
void fist(inout vec3 col, vec2 P, vec2 at, float s, float squeeze, vec3 skin) {
    vec2 q = vec2(P.x - at.x, at.y - P.y) / (s * (1.0 - 0.12 * squeeze));
    float d = sdEll(q, vec2(0.17, 0.15));
    for (int i = 0; i < 4; i++)
        d = min(d, sdEll(q - vec2(-0.12 + 0.08 * float(i), 0.12), vec2(0.055, 0.07)));
    paint(col, d, skin, 1.0 / s, 2.0 / s);
    for (int i = 0; i < 3; i++)
        col = mix(col, INK, 0.8 * (1.0 - ease(0.006, 0.014, limb(q, vec2(-0.08 + 0.08 * float(i), 0.17), vec2(-0.08 + 0.08 * float(i), 0.05), 0.0, 0.0))));
    paint(col, limb(q, vec2(0.13, -0.05), vec2(-0.08, 0.0), 0.055, 0.045), skin * 0.95, 1.0 / s, 1.6 / s);
}

/** Where a hand given in a leaning body's own terms stands, the body turned about its hip at height `hip`. */
vec2 leaned(vec2 hand, float lean, float hip) { return vec2(0.0, hip) + rot(-lean) * (hand - vec2(0.0, hip)); }

float blink(float t, float at) { return 1.0 - (1.0 - ease(0.02, 0.09, abs(t - at))); }

// ---------------------------------------------------------------- the shots

/** A person standing at `at` on the floor. */
void put(inout vec3 col, vec2 P, Cam c, vec3 at, float grow, int kind, Pose z, float eve) {
    vec3 s = proj(c, at);
    person(col, P, s.xy, s.z * grow, kind, z, eve);
}

vec3 scene(vec2 P, float t) {
    vec3 col;
    if (t < 3.9) {
        // the tower of an aunt and her one finger
        float k = ease(0.0, 3.9, t);
        Cam c = look(vec3(0.0, 1.5, 4.9), vec3(0.0, 2.05 + 0.1 * k, 0.0), 1650.0 + 90.0 * k);
        col = hall(c, P, 0.0);
        Pose o = stand(1.85);
        float sweep = sin(t * 4.0) * (1.0 - ease(1.3, 1.5, t));
        o.lean = 0.18; o.handL = vec2(0.02 + 0.12 * sweep, 1.05); o.handR = vec2(0.2 + 0.12 * sweep, 0.8);
        o.look = vec2(-1, 0) * ease(1.3, 1.5, t); o.turn = -0.6 * ease(1.3, 1.5, t); o.lid = blink(t, 2.6);
        vec3 os = proj(c, vec3(2.0, 0, -3.2));
        person(col, P, os.xy, os.z, 3, o, 0.0);
        broom(col, P, os.xy + vec2(0.05 + 0.12 * sweep, -1.0) * os.z, os.xy + vec2(-0.35 + 0.35 * sweep, -0.3) * os.z, os.z);
        float up = ease(0.7, 1.15, t);
        Pose a = stand(3.3);
        a.handR = mix(a.handR, vec2(0.86, 2.66) + vec2(0, 0.06 * sin(t * 13.0) * ease(1.2, 1.3, t) * (1.0 - ease(1.9, 2.1, t))), up);
        a.handL = vec2(-0.34, 1.7);
        a.brow = 0.9; a.look = vec2(mix(0.8, -0.8, ease(2.0, 2.3, t)), -0.8); a.turn = mix(0.25, -0.3, ease(2.0, 2.4, t));
        a.lid = 0.8 * blink(t, 2.9); a.tilt = 0.05 * sin(t * 1.3); a.mouth = 0.45 * ease(1.1, 1.25, t) * (1.0 - ease(2.1, 2.3, t));
        put(col, P, c, vec3(0, 0, 0), 1.0, 0, a, 0.0);
        {
            vec3 f = proj(c, vec3(0));
            vec2 q = vec2(P.x - f.x, f.y - P.y) / f.z - a.handR;
            paint(col, limb(q, vec2(0.02, 0.04), vec2(0.03, 0.04 + 0.34 * up), 0.055, 0.045), vec3(0.94, 0.75, 0.62), 1.0 / f.z, 2.0 / f.z);
        }
        Pose ben = stand(1.45);
        ben.look = vec2(0.9, 0.7); ben.turn = 0.4; ben.brow = -0.6; ben.lid = blink(t, 1.7); ben.tilt = 0.05 * sin(t * 2.2);
        ben.handL = vec2(-0.06, 0.62); ben.handR = vec2(0.08, 0.62);
        put(col, P, c, vec3(-0.95 , 0, 1.4), 1.0, 1, ben, 0.0);
        Pose pia = stand(1.45);
        pia.look = vec2(-0.9, 0.7); pia.turn = -0.4; pia.brow = -0.5; pia.lid = blink(t, 0.8); pia.tilt = -0.04;
        put(col, P, c, vec3(1.0, 0, 1.3), 1.0, 2, pia, 0.0);
    } else if (t < 7.8) {
        // straight across: she is in the way, and catches it
        float u = t - 3.9;
        Cam c = look(vec3(0.0, 6.6, 10.4 - 0.25 * u), vec3(0.0, 1.8, 0.0), 1740.0 + 18.0 * u);
        col = hall(c, P, 0.0);
        float caught = ease(1.15, 1.35, u);
        Pose pia = stand(1.45);
        pia.look = vec2(-1, 0); pia.turn = -0.5; pia.brow = -0.7; pia.tilt = -0.15 * ease(1.6, 2.0, u); pia.lid = blink(u, 3.0);
        put(col, P, c, vec3(2.5, 0, 0.5), 1.4, 2, pia, 0.0);
        Pose ben = stand(1.45);
        float call = ease(0.05, 0.3, u) * (1.0 - ease(1.3, 1.6, u));
        ben.handL = mix(ben.handL, vec2(-0.13, 0.83), call); ben.handR = mix(ben.handR, vec2(0.13, 0.83), call);
        ben.mouth = 0.9 * call; ben.look = vec2(0.9, 0.2 + 0.6 * caught); ben.turn = 0.4;
        ben.brow = mix(0.0, -1.0, caught); ben.lean = 0.1 * call - 0.12 * ease(1.4, 1.7, u); ben.lid = blink(u, 2.2);
        // he gives up on straight, and turns to the stone
        float away = ease(2.8, 3.3, u);
        ben.turn = mix(ben.turn, -0.9, away); ben.look = mix(ben.look, vec2(-1.0, 0.0), away); ben.lean -= 0.15 * away;
        ben.handL = mix(ben.handL, vec2(-0.45, 0.95), away);

        // her hand snatches, shows what it holds, crushes it, and sinks
        float snatch = ease(0.95, 1.25, u), show = ease(1.45, 1.8, u), squeeze = ease(2.05, 2.35, u), sink = ease(2.75, 3.3, u);
        Pose a = stand(3.3);
        a.turn = -0.7 * ease(0.8, 1.05, u); a.look = vec2(-1.0, mix(0.2, -0.1, show)); a.brow = caught; a.lid = 0.85 - 0.3 * squeeze * (1.0 - sink);
        a.mouth = 0.55 * caught * (1.0 - ease(1.9, 2.1, u));
        vec2 hand = mix(vec2(-0.45, 1.55), vec2(-1.08, 2.72), snatch);
        hand = mix(hand, vec2(-0.9, 2.55), show);
        hand += vec2(0.035 * sin(u * 70.0), 0.02 * cos(u * 57.0)) * squeeze * (1.0 - ease(2.4, 2.55, u));
        a.handL = mix(hand, vec2(-0.55, 1.6), sink);
        a.elbowL = vec3(mix(vec2(-0.86, 1.98), vec2(-0.7, 1.82), sink), snatch);
        a.lean = 0.07 * caught * (1.0 - ease(2.4, 3.0, u));
        put(col, P, c, vec3(0, 0, 0), 1.0, 0, a, 0.0);
        put(col, P, c, vec3(-2.5, 0, 0.5), 1.4, 1, ben, 0.0);

        // the call itself, a straight bundle from his mouth to her face, as bright as the whisper later
        vec3 rs = proj(c, vec3(0));
        vec2 held = rs.xy + leaned(a.handL, a.lean, 1.386) * rs.z * vec2(1, -1);
        vec3 bs = proj(c, vec3(-2.5, 0, 0.5));
        vec2 mouth = bs.xy + vec2(0.3, -1.45) * bs.z;
        vec2 aim = rs.xy + leaned(vec2(-1.08, 2.72), a.lean, 1.386) * rs.z * vec2(1, -1);
        float out_ = 1.0 - squeeze;
        for (int i = 0; i < 26; i++) {
            float k = float(i);
            float go = sat((u - 0.2 - 0.022 * k) / 0.62);
            if (go <= 0.0 || out_ <= 0.0) continue;
            float inside = ease(1.2, 1.4, u);
            vec2 jit = (vec2(hash(vec2(k, 5.0)), hash(vec2(k, 9.0))) - 0.5) * vec2(60.0, 130.0);
            vec2 at = go < 1.0 ? mix(mouth, aim, go) + jit * (0.3 + sin(go * PI)) - vec2(0, 60.0 * sin(go * PI))
                              : mix(aim + jit * 0.9, held + jit * 0.3, inside);
            float d = length(P - at) / (rs.z * mix(0.072, 0.052, inside));
            col = mix(col, vec3(1.0, 0.93, 0.66), (1.0 - ease(0.7, 1.15, d)) * out_);
            col += GOLD * 0.14 * out_ * exp(-d * d * 0.12);
        }
        if (snatch > 0.5) {
            fist(col, P, held, rs.z * 1.25, squeeze, vec3(0.94, 0.75, 0.62) * mix(1.0, 0.94, sink));
            // light leaks between her fingers until she has crushed it
            float leak = ease(1.2, 1.35, u) * out_;
            col += GOLD * 0.55 * leak * exp(-dot(P - held, P - held) / (rs.z * rs.z * 0.16)) * (0.85 + 0.15 * sin(u * 30.0));
            for (int i = 0; i < 7; i++) {
                float wa = 0.4 + float(i) * 0.9;
                vec2 dir = vec2(cos(wa), -sin(wa)) * rs.z;
                col = mix(col, vec3(1.0, 0.93, 0.66), leak * (1.0 - ease(3.0, 5.0, limb(P, held + dir * 0.27, held + dir * (0.40 + 0.05 * sin(u * 22.0 + float(i))), 0.0, 0.0))));
            }
            // and a little smoke when it is out
            for (int i = 0; i < 4; i++) {
                float k = float(i), age = sat((u - 2.3 - 0.11 * k) / 0.75);
                if (age <= 0.0 || age >= 1.0) continue;
                vec2 at = held + vec2(0.12 * sin(k * 2.6 + age * 3.0), -0.2 - 0.85 * age) * rs.z;
                float d = length(P - at) / (rs.z * (0.07 + 0.11 * age));
                col = mix(col, vec3(0.62, 0.58, 0.64), 0.8 * (1.0 - age) * (1.0 - ease(0.75, 1.1, d)));
            }
        }
    } else if (t < 11.8) {
        // his cheek nearly on the stone
        float u = t - 7.8;
        float k = ease(0.0, 4.0, u);
        Cam c = look(vec3(-1.75 + 0.1 * k, 1.3, -1.95), vec3(-4.2 + 0.1 * k, 1.08, -3.65 - 0.15 * k), 1300.0 - 180.0 * k);
        col = hall(c, P, 0.0);
        float phi = -2.44;
        whisper(col, c, P, phi + 0.05, 1.0, (u - 1.15) * 1.7, 1.2, 1.0, 1.4, 3.0);
        vec3 at = vec3(R * 0.93 * cos(phi - 0.05), 0.0, R * 0.93 * sin(phi - 0.05));
        float turnTo = ease(0.25, 0.85, u);
        Pose ben = stand(1.45);
        ben.turn = mix(-0.8, 0.85, turnTo); ben.look = vec2(mix(-1.0, 0.8, turnTo), 0.0);
        if (u > 2.6) ben.look = vec2(mix(0.8, -1.0, ease(2.6, 2.8, u)), 0.0);
        ben.tilt = 0.2 * ease(0.7, 1.2, u); ben.lean = 0.22 * ease(0.7, 1.2, u);
        ben.handR = mix(ben.handR, vec2(0.55, 0.9), turnTo);
        ben.handL = mix(ben.handL, vec2(-0.26, 0.6), ease(0.8, 1.2, u));
        ben.mouth = u > 1.2 && u < 2.9 ? 0.15 + 0.2 * abs(sin(u * 11.0)) : 0.0;
        ben.smile = ease(3.0, 3.4, u); ben.brow = mix(-0.6, 0.5, ease(0.9, 1.2, u)) * (1.0 - ease(2.9, 3.2, u));
        ben.lid = 0.9 * blink(u, 3.5);
        put(col, P, c, at, 1.0, 1, ben, 0.0);
        vec3 bs = proj(c, at);
        if (turnTo > 0.9) palm(col, P, bs.xy + leaned(ben.handR, ben.lean, 0.435) * bs.z * vec2(1, -1), bs.z * 0.75, 1.0, vec3(0.97, 0.76, 0.60));
    } else if (t < 14.8) {
        // from above: the lights go round, past everybody
        float u = t - 11.8;
        Cam c = look(vec3(0.0, 17.5, 6.0 - 0.5 * u), vec3(0.0, 0.0, 0.0), 1520.0);
        col = hall(c, P, 0.0);
        col *= 0.78;
        Pose ben = stand(1.45); ben.turn = -0.6; ben.smile = 0.5; ben.look = vec2(-1, 0);
        Pose pia = stand(1.45); pia.turn = 0.4; pia.look = vec2(1, 0.3); pia.tilt = -0.15 * ease(1.8, 2.3, u);
        pia.smile = ease(2.4, 2.8, u); pia.mouth = 0.6 * ease(2.5, 2.8, u); pia.lid = 1.0 - 0.9 * ease(2.6, 2.8, u);
        Pose a = stand(3.3);
        a.turn = 0.8 * sin(u * 2.6); a.look = vec2(sin(u * 2.6 + 0.5), 0.0); a.brow = 0.5; a.tilt = 0.12 * sin(u * 2.6);
        a.handL = vec2(-0.5, 1.9); a.handR = vec2(0.5, 1.9);
        Pose o = stand(1.85); o.look = vec2(0, 1); o.lean = 0.1;
        float feels = ease(1.25, 1.55, u);
        o.tilt = -0.32 * feels; o.smile = feels; o.lid = 1.0 - feels;
        vec3 os = proj(c, vec3(1.2, 0, -3.4));
        person(col, P, os.xy, os.z * 1.3, 3, o, 0.0);
        put(col, P, c, vec3(0, 0, 0.4), 0.8, 0, a, 0.0);
        put(col, P, c, vec3(-4.3, 0, 0.1), 1.45, 1, ben, 0.0);
        put(col, P, c, vec3(4.3, 0, 0.1), 1.45, 2, pia, 0.0);
        whisper(col, c, P, PI, 1.0, 2.2 + u * 5.6, 1.1, 1.0, 1.9, 7.0);
    } else if (t < 17.0) {
        // she hears it, and laughs
        float u = t - 14.8;
        Cam c = look(vec3(0.8, 1.5, 0.9), vec3(4.6, 1.2, 1.6), 1250.0 + 60.0 * u);
        col = hall(c, P, 0.0);
        Pose a = stand(3.3);
        a.turn = 0.8 * ease(0.7, 1.2, u); a.look = vec2(1, -0.4); a.brow = 0.9; a.handL = vec2(-0.45, 1.8); a.handR = vec2(0.45, 1.8);
        a.lid = 0.8;
        whisper(col, c, P, -0.9, 1.0, 1.0 + u * 4.0, 1.9, 1.0, 1.3, 2.5);
        person(col, P, vec2(200, 1420), 260.0, 0, a, 0.0);
        float hear = ease(0.25, 0.55, u), laugh = ease(0.9, 1.15, u);
        Pose pia = stand(1.45);
        pia.turn = mix(-0.2, 0.55, hear) - 0.6 * ease(1.5, 1.8, u); pia.tilt = mix(0.18, -0.16, hear) + 0.03 * sin(u * 24.0) * laugh;
        pia.look = vec2(mix(0.0, 1.0, hear) - 1.6 * ease(1.5, 1.8, u), 0.0);
        pia.handR = mix(pia.handR, vec2(0.4, 1.08), hear);
        pia.handL = mix(pia.handL, vec2(-0.03, 0.66), laugh);
        pia.smile = laugh; pia.mouth = 0.85 * laugh * (0.85 + 0.15 * sin(u * 24.0)); pia.lid = 1.0 - ease(1.0, 1.1, u);
        pia.brow = -0.8 * hear;
        person(col, P, vec2(690.0, 1830.0 + 8.0 * sin(u * 24.0) * laugh), 800.0, 2, pia, 0.0);
    } else if (t < 21.2) {
        // evening: she lays her hand on the wall
        float u = t - 17.0;
        float k = ease(0.0, 4.2, u);
        Cam c = look(vec3(-1.3, 1.7, -0.9 - 0.3 * k), vec3(1.2, 1.7, -4.8), 1300.0);
        col = hall(c, P, 1.0);
        whisper(col, c, P, -1.05, -1.0, (u - 2.9) * 2.8, 1.5, 1.0, 1.2, 2.5);
        float rise = ease(0.3, 1.05, u), lay = ease(1.45, 2.0, u);
        Pose a = stand(3.3);
        a.turn = mix(-0.3, 0.75, ease(0.1, 0.7, u)); a.look = vec2(0.9, mix(0.4, -0.1, ease(1.8, 2.1, u)));
        a.handR = mix(mix(vec2(0.5, 1.45), vec2(0.86, 2.08), rise), vec2(1.0, 2.3), lay);
        a.elbowR = vec3(mix(mix(vec2(0.56, 1.82), vec2(0.66, 1.72), rise), vec2(0.72, 1.76), lay), 1.0);
        a.handL = mix(vec2(-0.3, 1.5), vec2(-0.02, 2.0), ease(0.9, 1.7, u));
        a.lean = -0.07 * lay; a.tilt = -0.1 * rise; a.brow = -0.8;
        a.lid = (1.0 - ease(1.6, 1.8, u) + ease(2.2, 2.4, u)) * 0.95;
        a.mouth = u > 2.25 && u < 3.1 ? 0.2 + 0.25 * abs(sin(u * 9.0)) : 0.0;
        a.smile = 0.15;
        // the hand's shadow on the stone
        col *= 1.0 - (0.15 * rise + 0.2 * lay) * (1.0 - ease(60.0, 170.0, length((P - vec2(930, 1280)) * vec2(1.0, 0.8))));
        person(col, P, vec2(470, 2320), 440.0, 0, a, 1.0);
        if (rise > 0.3) palm(col, P, vec2(470, 2320) + leaned(a.handR, a.lean, 1.386) * 440.0 * vec2(1, -1), 440.0 * (0.3 + 0.7 * ease(0.3, 0.85, rise)), 1.0, vec3(0.92, 0.57, 0.42));
    } else if (t < 23.0) {
        // far off, an old man with his ear on the stone
        float u = t - 21.2;
        Cam c = look(vec3(1.0, 1.55, -0.6), vec3(-2.2, 1.45, 4.4), 1350.0 + 80.0 * u);
        col = hall(c, P, 1.0);
        whisper(col, c, P, 1.35, 1.0, 0.4 + u * 3.0, 1.45, 1.0 - ease(0.9, 1.3, u), 1.3, 2.5);
        whisper(col, c, P, 2.1, -1.0, (u - 1.0) * 3.4, 1.45, 1.0, 1.3, 2.5);
        Pose o = stand(1.85);
        float warm = ease(0.2, 0.7, u);
        o.turn = 0.7 - 0.9 * ease(1.4, 1.8, u); o.tilt = 0.3 - 0.1 * warm; o.lean = 0.13; o.look = vec2(-0.6, 0.0);
        o.lid = 1.0 - ease(0.0, 0.15, u) + ease(0.55, 0.75, u); o.lid = min(o.lid, 1.0) * (1.0 - 0.3 * warm);
        o.smile = 0.4 + 0.6 * warm; o.brow = -0.8;
        o.mouth = u > 0.55 && u < 1.45 ? 0.2 + 0.3 * abs(sin(u * 9.0)) : 0.0;
        o.handL = vec2(-0.42, 1.02); o.handR = vec2(0.5, 1.15);
        vec2 foot = vec2(560, 2020);
        // the pier of the wall he listens at
        {
            float row = floor(P.y / 170.0);
            float gap = min(abs(fract(P.y / 170.0 + 0.5) - 0.5) * 170.0, abs(P.x - 900.0 - 70.0 * mod(row, 2.0)));
            vec3 stone = mix(vec3(0.52, 0.34, 0.27), vec3(0.42, 0.30, 0.28), hash(vec2(row, step(900.0 + 70.0 * mod(row, 2.0), P.x))));
            stone *= (0.8 + 0.34 * fbm(P * 0.012)) * mix(0.6, 1.0, ease(2.0, 6.0, gap));
            float edge = 790.0 + 5.0 * noise(vec2(P.y * 0.03, 1.0));
            col *= 1.0 - 0.35 * ease(edge - 70.0, edge, P.x) * step(P.x, edge);
            col = mix(col, stone, ease(edge - 1.0, edge + 1.0, P.x));
            col = mix(col, vec3(1.0, 0.62, 0.35), 0.55 * (1.0 - ease(5.0, 12.0, abs(P.x - edge - 9.0))));
            col *= 1.0 - 0.4 * (1.0 - ease(60.0, 200.0, length((P - vec2(810, 1000)) * vec2(1.6, 0.8))));
        }
        person(col, P, foot, 700.0, 3, o, 1.0);
        palm(col, P, foot + leaned(o.handR, o.lean, 0.555) * 700.0 * vec2(1, -1), 700.0, 1.0, vec3(0.84, 0.49, 0.34));
        broom(col, P, foot + vec2(-0.4, -1.12) * 700.0, foot + vec2(-0.58, -0.4) * 700.0, 700.0);
    } else if (t < 25.2) {
        // her face, held
        float u = t - 23.0;
        Cam c = look(vec3(-1.3, 1.7, -1.6), vec3(1.2, 1.7, -4.8), 1500.0 + 40.0 * u);
        col = hall(c, P, 1.0);
        col = mix(col, vec3(0.25, 0.14, 0.24), 0.25);
        whisper(col, c, P, -0.4, -1.0, 2.0 + u * 2.2, 1.9, 1.0 - 0.5 * ease(1.0, 2.0, u), 0.8, 2.5);
        float got = ease(0.25, 0.55, u), soft = ease(0.8, 1.35, u);
        Pose a = stand(3.3);
        a.turn = mix(0.5, -0.1, ease(0.7, 1.3, u)); a.look = mix(vec2(0.8, 0.0), vec2(-0.2, 0.5), soft);
        a.brow = -1.0; a.lid = 1.0 - 0.06 * soft - 0.75 * (1.0 - ease(0.03, 0.12, abs(u - 1.6)));
        a.mouth = 0.35 * got * (1.0 - soft); a.smile = soft; a.tilt = -0.1 + 0.17 * soft;
        a.handR = vec2(0.45, 1.55); a.handL = mix(vec2(-0.3, 1.6), vec2(-0.02, 2.06), ease(0.4, 1.0, u));
        vec2 foot = vec2(520, 3220);
        person(col, P, foot, 800.0, 0, a, 1.0);
        // one tear catches the low sun
        float fall = ease(1.45, 2.2, u);
        vec2 tp = P - vec2(520.0 - 0.36 * 356.4 + 40.0 * (1.0 - soft), 3220.0 - 2.82 * 800.0 + 70.0 + 130.0 * fall);
        float tear = limb(tp * vec2(1, -1), vec2(0, 16), vec2(0), 2.0, 11.0);
        paint(col, mix(100.0, tear, step(1.4, u)), vec3(0.85, 0.93, 1.0), 1.0, 1.5);
    } else {
        // and now the children are the ones in the middle
        float u = t - 25.2;
        Cam c = look(vec3(0.0, 8.2 - 0.12 * u, 11.2 - 0.2 * u), vec3(0.0, 0.75, 0.0), 1700.0);
        col = hall(c, P, 1.0);
        // below the floor's near edge, the top of the wall we look over
        vec3 rd = normalize(c.fw * c.f + c.rt * (P.x - 540.0) + c.up * (960.0 - P.y));
        if (rd.y < -0.001) {
            vec2 fp = (c.ro - rd * (c.ro.y / rd.y)).xz;
            float r = length(fp);
            if (r >= R && fp.y > 0.0) {
                float n = atan(fp.y, fp.x) * R / 1.1;
                col = mix(vec3(0.42, 0.29, 0.25), vec3(0.34, 0.25, 0.25), hash(vec2(floor(n), 7.0))) * (0.8 + 0.34 * fbm(fp * 3.0));
                col *= mix(0.55, 1.0, ease(0.0, 0.03, abs(fract(n + 0.5) - 0.5)));
                col = mix(vec3(0.95, 0.62, 0.40), col, ease(R + 0.06, R + 0.12, r));
            }
        }
        float shrug = ease(1.3, 1.6, u) * (1.0 - ease(2.5, 2.8, u)) + ease(3.6, 3.9, u);
        Pose o = stand(1.85);
        o.turn = -0.3; o.smile = 1.0; o.mouth = 0.3 * abs(sin(u * 6.0 + 2.0)); o.lid = 0.0; o.tilt = -0.2; o.lean = 0.08;
        o.handR = vec2(0.45, 1.05); o.handL = vec2(-0.45, 1.05);
        vec3 os = proj(c, vec3(2.5, 0, -3.8));
        broom(col, P, os.xy + vec2(0.55, -1.25) * os.z * 1.35, os.xy + vec2(0.75, -0.15) * os.z * 1.35, os.z * 1.35);
        person(col, P, os.xy, os.z * 1.35, 3, o, 1.0);
        Pose ben = stand(1.45);
        ben.turn = 0.7 * sin(u * 2.0); ben.look = vec2(sin(u * 2.0), 0.2); ben.brow = -0.7;
        ben.handL = mix(ben.handL, vec2(-0.42, 0.95), shrug); ben.handR = mix(vec2(0.27, 1.12), vec2(0.42, 0.95), shrug);
        ben.tilt = 0.14; ben.mouth = 0.3 * shrug;
        put(col, P, c, vec3(0.15, 0, -0.2), 1.45, 1, ben, 1.0);
        Pose pia = stand(1.45);
        pia.turn = -0.7 * sin(u * 2.3 + 1.0); pia.look = vec2(-sin(u * 2.3 + 1.0), 0.2); pia.brow = -0.7;
        pia.handL = mix(vec2(-0.27, 1.12), vec2(-0.42, 0.95), shrug); pia.handR = mix(pia.handR, vec2(0.42, 0.95), shrug);
        pia.tilt = -0.14;
        put(col, P, c, vec3(1.75, 0, -0.2), 1.45, 2, pia, 1.0);
        whisper(col, c, P, -2.95, 1.0, u * 4.2, 1.25, 1.0, 1.3, 6.0);
        whisper(col, c, P, -0.19, -1.0, (u - 1.8) * 4.2, 1.25, 1.0, 1.3, 6.0);
        // she laughs, one hand at the wall and one on her heart
        float laugh = abs(sin(u * 7.0));
        Pose a = stand(3.3);
        a.turn = 0.3 + 0.1 * sin(u * 1.3); a.smile = 1.0; a.mouth = 0.45 + 0.35 * laugh; a.lid = 0.0; a.tilt = 0.14 + 0.03 * sin(u * 7.0); a.brow = -0.6;
        a.handL = vec2(-0.05, 1.72 + 0.03 * laugh); a.elbowL = vec3(-0.72, 1.66, 1.0);
        a.handR = vec2(0.1, 1.98 + 0.03 * laugh); a.elbowR = vec3(0.68, 1.68, 1.0);
        put(col, P, c, vec3(-1.75, 0.03 * laugh, 2.9), 1.2, 0, a, 1.0);
    }
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float k = 1080.0 / iResolution.x;
    vec2 P = vec2(fragCoord.x, iResolution.y - fragCoord.y) * k;
    vec3 col = scene(P, iTime);
    vec2 v = (P - vec2(540, 960)) / vec2(1080, 1920);
    col *= 1.0 - 0.35 * dot(v, v) * 1.6;
    col += (hash(fragCoord + fract(iTime) * 91.0) - 0.5) / 90.0;
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
