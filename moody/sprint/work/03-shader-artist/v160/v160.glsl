// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V160: The girl who folded the map. A paper map lies on a table, 12 units long. The stretch from `FA` to
// `FB` can buckle without changing its length: its tangent angle is `A sin(2 pi s / L)`, so it rises into a
// wave that curls, returns to the table, and takes up `L (1 - J0(A))` of the distance between its ends, which
// is how far everything beyond it slides toward the girl. The sheet is a cylinder over that curve, so a ray
// meets it by intersecting a 2D polyline, and the print on it is a function of the arc length. People and
// animals are cut-outs drawn in screen space at the projection of where they stand.

const float FA = 3.9, FB = 9.7, FL = FB - FA, HALF = 2.6, LEN = 12.0, TAU = 6.28318;
const int SEG = 36;
const vec3 RIM = vec3(0.97, 0.94, 0.86), LINE = vec3(0.16, 0.08, 0.14);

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
/** Any triangle, signed. */
float sdTri3(vec2 p, vec2 a, vec2 b, vec2 c) {
    float d = min(min(limb(p, a, b, 0.0, 0.0), limb(p, b, c, 0.0, 0.0)), limb(p, c, a, 0.0, 0.0));
    vec3 side = vec3((b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x), (c.x - b.x) * (p.y - b.y) - (c.y - b.y) * (p.x - b.x),
        (a.x - c.x) * (p.y - c.y) - (a.y - c.y) * (p.x - c.x));
    return all(greaterThan(side, vec3(0.0))) || all(lessThan(side, vec3(0.0))) ? -d : d;
}
/** An isosceles triangle standing on `(0, 0)`, `w` wide on each side and `h` tall. */
float sdTri(vec2 p, float w, float h) {
    p.x = abs(p.x);
    return max(-p.y, (p.x * h + p.y * w - w * h) / length(vec2(w, h)));
}

// ---------------------------------------------------------------- the fold

/** How far the wave is bent, 0 to 2.25, and how tall it still stands, 1 until it flops down. */
vec2 fold(float t) {
    float a = 2.25 * pow(ease(11.0, 14.9, t), 1.15);
    // a first tug that only wrinkles
    a += 0.35 * ease(10.3, 10.7, t) * (1.0 - ease(10.8, 11.2, t));
    float k = 1.0 - ease(15.35, 15.95, t);
    // flat again: the pleat stands up once more and runs out
    float back = ease(24.3, 24.7, t);
    if (back > 0.0) { a = 2.25 * (1.0 - ease(24.6, 25.9, t)); k = back; }
    return vec2(a, k);
}
/** J0 by its series, good to 2.4. */
float j0(float a) {
    float q = 0.25 * a * a;
    return 1.0 - q + q * q / 4.0 - q * q * q / 36.0 + q * q * q * q / 576.0;
}
/** How far the country beyond the wave has come. */
float slid(float t) { return FL * (1.0 - j0(fold(t).x)); }
/** Whether the sheet lies pleated: the wave is down and the middle is hidden under the seam. */
bool pleated(float t) { return fold(t).y < 0.07 && fold(t).x > 0.5; }

/** Where the print at arc length `s` is: `(z, y)`, and in `z` of the result its tangent angle. */
vec3 place(float s, float t) {
    vec2 f = fold(t);
    float d = slid(t);
    if (pleated(t)) return vec3(s < FA + 0.5 * (FL - d) ? s : s - d, 0.0, 0.0);
    if (s <= FA) return vec3(s, 0.0, 0.0);
    if (s >= FB) return vec3(s - d, 0.0, 0.0);
    float ds = (s - FA) / 24.0;
    vec2 at = vec2(FA, 0.0);
    for (int i = 0; i < 24; i++) {
        float th = f.x * sin(TAU * (float(i) + 0.5) * ds / FL);
        at += ds * vec2(cos(th), sin(th));
    }
    return vec3(at.x, at.y * f.y, f.x * sin(TAU * (s - FA) / FL));
}

struct Hit { float t, s; vec3 n; };

/** One straight piece of the profile, from `p0` to `p1` in `(z, y)`, holding arc lengths `s0` to `s1`. */
void piece(vec2 o, vec2 d, vec2 p0, vec2 p1, float s0, float s1, inout Hit h) {
    vec2 e = p1 - p0, w = p0 - o;
    float den = d.x * e.y - d.y * e.x;
    if (abs(den) < 1e-6) return;
    float t = (w.x * e.y - w.y * e.x) / den, u = (w.x * d.y - w.y * d.x) / den;
    if (t < 0.0 || t >= h.t || u < -0.002 || u > 1.002) return;
    vec2 dir = normalize(e);
    h = Hit(t, mix(s0, s1, sat(u)), vec3(0.0, dir.x, -dir.y));
}

/** Where the ray meets the sheet; `h.t` stays 1e5 when it misses. */
Hit sheet(vec3 ro, vec3 rd, float t) {
    Hit h = Hit(1e5, 0.0, vec3(0, 1, 0));
    vec2 o = vec2(ro.z, ro.y), d = vec2(rd.z, rd.y);
    vec2 f = fold(t);
    float slide = slid(t);
    float flat_ = o.y / -d.y, z = o.x + d.x * flat_;
    if (pleated(t)) {
        float seam = FA + 0.5 * (FL - slide);
        float s = z < seam ? z : z + slide;
        if (s >= 0.0 && s <= LEN && abs(ro.x + rd.x * flat_) < HALF) h = Hit(flat_, s, vec3(0, 1, 0));
        return h;
    }
    piece(o, d, vec2(0.0, 0.0), vec2(FA, 0.0), 0.0, FA, h);
    piece(o, d, vec2(FB - slide, 0.0), vec2(LEN - slide, 0.0), FB, LEN, h);
    if (f.x < 0.002) piece(o, d, vec2(FA, 0.0), vec2(FB, 0.0), FA, FB, h);
    else {
        float ds = FL / float(SEG);
        vec2 at = vec2(FA, 0.0);
        for (int i = 0; i < SEG; i++) {
            float th = f.x * sin(TAU * (float(i) + 0.5) / float(SEG));
            vec2 to = at + ds * vec2(cos(th), sin(th));
            piece(o, d, vec2(at.x, at.y * f.y), vec2(to.x, to.y * f.y), FA + ds * float(i), FA + ds * float(i + 1), h);
            at = to;
        }
    }
    if (h.t < 1e4 && abs(ro.x + rd.x * h.t) > HALF) h.t = 1e5;
    return h;
}

// ---------------------------------------------------------------- the print

/** The map's print at `q = (x, s)`. */
vec3 print_(vec2 q, float t, float px) {
    float x = q.x, s = q.y;
    float wob = 0.22 * (noise(q * 1.7) - 0.5) + 0.07 * (noise(q * 7.0) - 0.5);
    float w = s + wob;
    float aa = max(px, 0.01);
    vec3 green = vec3(0.50, 0.68, 0.30), sand = vec3(0.94, 0.74, 0.40), sea = vec3(0.13, 0.42, 0.66);
    vec3 snow = vec3(0.87, 0.92, 0.98), meadow = vec3(0.66, 0.73, 0.38);
    vec3 c = green;
    // the field: furrows, and round trees seen from above
    c *= 0.93 + 0.10 * ease(-0.4, 0.4, sin(x * 11.0 + 2.5 * sin(s * 1.3))) * step(abs(x - 1.2), 1.0);
    vec2 cell = floor(q * 1.9), in_ = fract(q * 1.9) - 0.5 - 0.3 * (vec2(hash(cell), hash(cell + 7.1)) - 0.5);
    float tree = length(in_) - 0.17 - 0.08 * hash(cell + 3.0);
    if (hash(cell + 11.0) > 0.62 && abs(x) > 1.1) {
        c = mix(c, vec3(0.20, 0.33, 0.20), sat(0.5 - (length(in_ - vec2(0.08, -0.08)) - 0.2) / (aa * 3.0)));
        c = mix(c, vec3(0.30, 0.52, 0.22) + 0.10 * sat(0.5 - 3.0 * (in_.x - in_.y)), sat(0.5 - tree / (aa * 2.0)));
    }
    // the desert: dune strokes and a few cactus
    vec3 dune = sand * (0.95 + 0.09 * ease(0.6, 0.95, sin(s * 9.0 + 2.2 * sin(x * 2.1))));
    float cactus = 1e3;
    for (int i = 0; i < 4; i++) {
        vec2 at = i == 0 ? vec2(1.7, 3.9) : i == 1 ? vec2(-2.0, 4.6) : i == 2 ? vec2(0.6, 5.1) : vec2(2.1, 5.2);
        vec2 r = q - at;
        cactus = min(cactus, min(limb(r, vec2(0, -0.2), vec2(0, 0.22), 0.07, 0.07), min(limb(r, vec2(0, 0.0), vec2(0.17, 0.02), 0.045, 0.045), limb(r, vec2(0.17, 0.02), vec2(0.17, 0.16), 0.045, 0.045))));
    }
    dune = mix(dune, vec3(0.25, 0.45, 0.28), sat(0.5 - cactus / aa));
    c = mix(c, dune, sat((w - 3.0) / aa + 0.5));
    // the sea: rows of printed scallops that drift
    vec2 wq = vec2(x + 0.12 * sin(t * 1.3 + floor(s * 2.6)) + 0.25 * mod(floor(s * 2.6), 2.0), s * 2.6);
    vec2 wc = vec2(fract(wq.x * 2.0) - 0.5, fract(wq.y) - 0.45);
    vec3 water = mix(sea, vec3(0.08, 0.30, 0.55), ease(5.6, 7.0, s) * (1.0 - ease(7.0, 8.4, s)));
    water = mix(water, vec3(0.80, 0.90, 0.95), sat(0.5 - (abs(length(wc - vec2(0.0, 0.18)) - 0.34) - 0.035) / (aa * 2.0)) * step(wc.y, 0.0) * 0.85);
    // a printed ship and a whale
    vec2 b = q - vec2(1.35, 7.6);
    water = mix(water, vec3(0.45, 0.20, 0.14), sat(0.5 - max(sdEll(b, vec2(0.45, 0.24)), b.y) / aa));
    water = mix(water, RIM, sat(0.5 - min(sdTri(b - vec2(-0.02, 0.03), 0.02, 0.62), sdTri(b - vec2(0.18, 0.06), 0.17, 0.45)) / aa));
    vec2 wh = q - vec2(-1.4, 6.4);
    water = mix(water, vec3(0.20, 0.22, 0.40), sat(0.5 - min(sdEll(wh, vec2(0.55, 0.28)), limb(wh, vec2(0.45, 0.0), vec2(0.8, 0.2), 0.09, 0.03)) / aa));
    water = mix(water, RIM, sat(0.5 - (length(wh - vec2(-0.28, 0.04)) - 0.05) / aa));
    c = mix(c, vec3(0.90, 0.88, 0.76), sat((w - 5.45) / aa + 0.5));
    c = mix(c, water, sat((w - 5.6) / aa + 0.5));
    // the snow: blue hollows and little pines
    vec3 ice = snow - vec3(0.14, 0.10, 0.04) * ease(0.55, 0.8, noise(q * vec2(1.6, 3.0)));
    float fir = 1e3;
    for (int i = 0; i < 5; i++) {
        vec2 at = i == 0 ? vec2(-2.1, 8.9) : i == 1 ? vec2(-1.75, 9.2) : i == 2 ? vec2(1.9, 9.0) : i == 3 ? vec2(2.2, 10.0) : vec2(-2.0, 10.1);
        fir = min(fir, min(sdTri(q - at, 0.2, 0.4), sdTri(q - at - vec2(0, 0.18), 0.15, 0.34)));
    }
    ice = mix(ice, vec3(0.16, 0.36, 0.36), sat(0.5 - fir / aa));
    c = mix(c, vec3(0.90, 0.88, 0.76), sat((w - 8.35) / aa + 0.5));
    c = mix(c, ice, sat((w - 8.5) / aa + 0.5));
    // Grandma's meadow, with flowers
    vec2 fc = floor(q * 4.0), fi = fract(q * 4.0) - 0.5;
    vec3 gran = meadow;
    if (hash(fc) > 0.72) gran = mix(gran, hash(fc + 2.0) > 0.5 ? vec3(0.95, 0.55, 0.65) : vec3(0.98, 0.95, 0.75), sat(0.5 - (length(fi) - 0.16) / (aa * 4.0)));
    c = mix(c, gran, sat((w - 10.4) / aa + 0.5));
    // the way there, a red dotted line
    float road = abs(x - 0.45 * sin(s * 1.1 - 0.6));
    float dash = step(0.45, fract(s * 3.2));
    c = mix(c, vec3(0.78, 0.18, 0.14), sat(0.5 - (road - 0.04) / aa) * dash * step(0.9, s) * step(s, 11.0));
    // paper: grain, old creases, and a printed border with ticks
    c *= 0.94 + 0.10 * noise(q * 23.0) + 0.02 * noise(q * 70.0);
    float cr = min(abs(x), abs(mod(s + 1.5, 3.0) - 1.5));
    c += 0.07 * exp(-cr * cr / 0.0006) - 0.05 * exp(-pow(cr - 0.04, 2.0) / 0.001);
    float edge = min(HALF - abs(x), min(s, LEN - s));
    c = mix(c, RIM, sat(0.5 - (edge - 0.17) / aa));
    float tick = step(0.5, fract((abs(x) > HALF - 0.2 ? s : x) * 2.0));
    c = mix(c, mix(LINE, RIM, tick), sat(0.5 - (abs(edge - 0.11) - 0.035) / aa));
    return c;
}

// ---------------------------------------------------------------- cut-outs

float gPx, gU;
vec3 gC;
void paint(vec3 ink, float d) { gC = mix(gC, ink, sat(0.5 - d / gPx)); }
/** A shape of the cut-out: it joins the silhouette and gets a thin dark edge. */
void inked(vec3 ink, float d) { gU = min(gU, d); paint(mix(ink, LINE, 0.65), d - 0.012); paint(ink, d + 0.004); }
/** A shape lying on the cut-out, with no edge of its own. */
void flat_(vec3 ink, float d) { gU = min(gU, d); paint(ink, d); }

vec2 joint(vec2 a, vec2 b, float len, float s) {
    vec2 m = 0.5 * (a + b), d = b - a;
    float l = max(length(d), 1e-4);
    return m + s * vec2(-d.y, d.x) / l * sqrt(max(len * len - 0.25 * l * l, 0.0));
}

/** An eye at `p`: `open` 0 is shut and happy, `look` moves the iris. */
void eye(vec2 p, float open, vec2 look) {
    if (open < 0.25) { flat_(LINE, max(abs(length(p - vec2(0.0, -0.025)) - 0.045) - 0.009, -p.y + 0.0)); return; }
    float d = sdEll(p, vec2(0.042, 0.056 * open));
    inked(vec3(0.99, 0.97, 0.96), d);
    flat_(LINE, max(d, length(p - look * 0.02) - 0.028));
    flat_(vec3(1.0), length(p - look * 0.02 - vec2(-0.010, 0.012)) - 0.009);
}

struct Girl { float run, lean, crouch, open, mouth, cheek; vec2 handA, handB, footA, footB, look; };

/** The girl, about 1.9 tall, facing right. */
void girl(vec2 p, Girl g, float t) {
    if (abs(p.x) > 1.6 || p.y < -0.2 || p.y > 2.4) return;
    vec3 skin = vec3(0.96, 0.66, 0.48), hair = vec3(0.62, 0.24, 0.08), top = vec3(0.96, 0.78, 0.22), skirt = vec3(0.85, 0.16, 0.14);
    float bob = g.run * 0.06 * abs(sin(t * 11.0));
    vec2 hip = vec2(-0.25 * g.lean * 0.5, 0.66 - 0.30 * g.crouch + bob);
    vec2 chest = hip + vec2(-0.32 * g.lean, 0.40);
    vec2 head = chest + vec2(-0.14 * g.lean + 0.03, 0.44);
    vec2 sh = mix(hip, chest, 0.85);
    // far leg and arm
    vec2 k = joint(hip, g.footB, 0.36, 1.0);
    inked(skin * 0.82, min(limb(p, hip, k, 0.085, 0.062), limb(p, k, g.footB, 0.060, 0.048)));
    inked(vec3(0.20, 0.22, 0.45) * 0.8, sdEll(p - g.footB - vec2(0.05, 0.0), vec2(0.12, 0.07)));
    vec2 e = joint(sh, g.handB, 0.27, -1.0);
    inked(top * 0.75, min(limb(p, sh, e, 0.072, 0.055), limb(p, e, g.handB, 0.052, 0.04)));
    inked(skin * 0.82, length(p - g.handB) - 0.062);
    // pigtails swing late
    float sw = 0.05 * sin(t * 11.0 - 1.2) * g.run + 0.015 * sin(t * 2.3);
    inked(hair * 0.85, limb(p, head + vec2(-0.20, 0.14), head + vec2(-0.45 - 0.08 * g.run, 0.02 + sw * 2.0), 0.14, 0.09));
    inked(skirt, length(p - head - vec2(-0.30, 0.10)) - 0.045);
    k = joint(hip, g.footA, 0.36, 1.0);
    inked(skin, min(limb(p, hip, k, 0.092, 0.068), limb(p, k, g.footA, 0.066, 0.052)));
    inked(vec3(0.20, 0.22, 0.45), sdEll(p - g.footA - vec2(0.05, 0.0), vec2(0.13, 0.075)));
    // skirt, folds, and jersey
    vec2 down = normalize(hip - chest);
    vec2 r = p - hip, sr = vec2(r.x * -down.y + r.y * down.x, dot(r, down));
    float sk = max(abs(sr.x) - 0.15 - 0.55 * max(sr.y + 0.02, 0.0), abs(sr.y - 0.08) - 0.14);
    inked(skirt, sk - 0.02);
    flat_(skirt * 0.75, max(sk, abs(abs(sr.x + 0.01) - 0.08) - 0.012));
    inked(top, limb(p, hip + vec2(0.0, 0.03), chest, 0.155, 0.135));
    flat_(vec3(0.88, 0.45, 0.14), max(limb(p, hip + vec2(0.0, 0.03), chest, 0.14, 0.12), abs(mod(dot(r, down), 0.14) - 0.07) - 0.018));
    inked(skin, limb(p, chest, head, 0.065, 0.065));
    // head, three quarters
    vec2 q = p - head;
    inked(hair, sdEll(q - vec2(-0.05, 0.05), vec2(0.34, 0.33)));
    inked(skin, sdEll(q - vec2(0.03, -0.02), vec2(0.275, 0.27)));
    float fr = max(sdEll(q - vec2(-0.02, 0.05), vec2(0.31, 0.30)), -(q.y - 0.10 - 0.07 * q.x - 0.035 * sin(q.x * 22.0)));
    inked(hair, fr);
    inked(hair, limb(q, vec2(0.02, 0.28), vec2(0.20 + sw, 0.37), 0.05, 0.006));
    inked(skin * 0.95, length(q - vec2(-0.20, -0.05)) - 0.055);
    inked(hair, sdEll(q - vec2(-0.21, 0.02), vec2(0.07, 0.14)));
    eye(q - vec2(0.055, -0.005), g.open, g.look);
    eye(q - vec2(0.215, 0.0), g.open, g.look);
    flat_(LINE, limb(q, vec2(0.01, 0.085 - 0.03 * g.cheek), vec2(0.10, 0.082 + 0.01 * g.cheek), 0.012, 0.008));
    flat_(LINE, limb(q, vec2(0.18, 0.084 + 0.01 * g.cheek), vec2(0.26, 0.082 - 0.03 * g.cheek), 0.008, 0.011));
    flat_(skin * 0.8, limb(q, vec2(0.15, -0.035), vec2(0.165, -0.08), 0.012, 0.018));
    flat_(mix(skin, vec3(0.95, 0.25, 0.25), 0.45), min(sdEll(q - vec2(-0.02, -0.09), vec2(0.05, 0.032)), sdEll(q - vec2(0.26, -0.09), vec2(0.025, 0.028))));
    vec2 m = q - vec2(0.12, -0.14);
    if (g.cheek > 0.5) { inked(vec3(0.99), sdBox(m, vec2(0.065, 0.028), 0.012)); flat_(LINE, sdBox(m, vec2(0.065, 0.004), 0.002)); }
    else if (g.mouth > 0.15) inked(vec3(0.50, 0.08, 0.12), sdEll(m, vec2(0.05, 0.06 * g.mouth)));
    else flat_(LINE, max(abs(length(m - vec2(0.0, 0.05)) - 0.06) - 0.009, m.y - 0.012));
    // near arm, with a thumb
    e = joint(sh, g.handA, 0.27, -1.0);
    inked(top, min(limb(p, sh, e, 0.080, 0.062), limb(p, e, g.handA, 0.058, 0.044)));
    inked(skin, min(length(p - g.handA) - 0.068, limb(p, g.handA, g.handA + vec2(0.04, 0.07), 0.028, 0.022)));
}

/** Grandma, about 1.8 tall, facing left; `clock` lifts her alarm clock, `puff` blows, `joy` shuts her eyes. */
void gran(vec2 p, float clock, float worry, float puff, float joy, float hug, float t) {
    p.x = -p.x;
    if (abs(p.x) > 1.3 || p.y < -0.2 || p.y > 2.4) return;
    vec3 skin = vec3(0.93, 0.66, 0.53), wool = vec3(0.45, 0.24, 0.55), dress = vec3(0.16, 0.42, 0.45), white = vec3(0.90, 0.89, 0.92);
    float breathe = 0.008 * sin(t * 2.0), bend = 0.10 * puff;
    inked(LINE, min(sdEll(p - vec2(-0.14, 0.04), vec2(0.13, 0.07)), sdEll(p - vec2(0.18, 0.04), vec2(0.13, 0.07))));
    float sk = max(abs(p.x) - 0.40 + 0.28 * (p.y - 0.05), abs(p.y - 0.42) - 0.36);
    inked(dress, sk - 0.03);
    flat_(dress * 0.78, max(sk, abs(abs(p.x) - 0.14 + 0.08 * p.y) - 0.014));
    vec2 chest = vec2(bend * 1.2, 1.12 + breathe - bend * 0.3), head = chest + vec2(0.04 + bend, 0.40 - bend * 0.3);
    vec2 sh = chest + vec2(-0.02, -0.04);
    vec2 rest = vec2(0.20, 0.72);
    vec2 handB = mix(rest + vec2(-0.3, 0.0), vec2(0.55, 1.05), hug);
    inked(wool * 0.75, limb(p, sh, handB, 0.085, 0.052));
    inked(wool, limb(p, vec2(0.0, 0.74), chest, 0.27, 0.22));
    flat_(wool * 1.3, limb(p, vec2(0.07, 0.72), chest + vec2(0.07, -0.02), 0.012, 0.012));
    for (int i = 0; i < 3; i++) flat_(vec3(0.96, 0.80, 0.30), length(p - vec2(0.115, 0.82 + 0.14 * float(i))) - 0.022);
    inked(skin, limb(p, chest, head, 0.07, 0.07));
    vec2 q = p - head;
    inked(white, length(q - vec2(-0.25, 0.13)) - 0.13);
    inked(white, sdEll(q - vec2(-0.05, 0.03), vec2(0.28, 0.27)));
    inked(skin, sdEll(q - vec2(0.03, -0.03), vec2(0.23, 0.235)));
    inked(white, max(sdEll(q - vec2(-0.02, 0.03), vec2(0.26, 0.245)), -(q.y - 0.09 - 0.25 * q.x * q.x + 0.02 * sin(q.x * 25.0))));
    // the party hat
    vec2 h = q - vec2(-0.02, 0.22);
    h = mat2(0.97, 0.24, -0.24, 0.97) * h;
    float hat = sdTri(h, 0.16, 0.36);
    inked(vec3(0.95, 0.35, 0.55), hat);
    flat_(vec3(0.99, 0.85, 0.30), max(hat, abs(mod(h.y + 0.6 * h.x, 0.12) - 0.06) - 0.02));
    inked(vec3(0.99, 0.85, 0.30), length(h - vec2(0.0, 0.37)) - 0.05);
    float open = 1.0 - max(joy, puff);
    eye(q - vec2(0.045, -0.015), open * (0.9 - 0.2 * worry), vec2(0.6, -0.5 * clock));
    eye(q - vec2(0.170, -0.012), open * (0.9 - 0.2 * worry), vec2(0.6, -0.5 * clock));
    for (int i = 0; i < 2; i++) flat_(vec3(0.75, 0.55, 0.20), abs(length(q - vec2(0.045 + 0.125 * float(i), -0.015)) - 0.062) - 0.008);
    flat_(white * 0.75, limb(q, vec2(-0.01, 0.055 + 0.0 * worry), vec2(0.08, 0.065 + 0.04 * worry), 0.012, 0.010));
    flat_(white * 0.75, limb(q, vec2(0.14, 0.066 + 0.04 * worry), vec2(0.23, 0.055), 0.010, 0.012));
    flat_(mix(skin, vec3(0.9, 0.3, 0.3), 0.35), sdEll(q - vec2(0.0, -0.10), vec2(0.045, 0.03 + 0.012 * puff)));
    vec2 m = q - vec2(0.12, -0.13);
    if (puff > 0.3) inked(vec3(0.50, 0.10, 0.14), length(m - vec2(0.04, 0.0)) - 0.028);
    else if (joy > 0.5) inked(vec3(0.50, 0.10, 0.14), max(sdEll(m, vec2(0.06, 0.055)), m.y - 0.01));
    else flat_(LINE, max(abs(length(m - vec2(0.0, -0.06 * worry + 0.05 * (1.0 - worry))) - 0.05) - 0.008, (m.y - 0.012 * (1.0 - worry)) * (worry > 0.5 ? -1.0 : 1.0)));
    // near arm, and the clock in her hand
    vec2 hand = mix(mix(rest, vec2(0.48, 1.12), clock), vec2(0.60, 0.92), hug);
    vec2 el = joint(sh, hand, 0.27, -1.0);
    inked(wool, min(limb(p, sh, el, 0.095, 0.07), limb(p, el, hand, 0.068, 0.05)));
    if (clock > 0.05) {
        vec2 c = p - hand - vec2(0.03, 0.20);
        inked(vec3(0.90, 0.20, 0.16), min(length(c) - 0.19, min(length(c - vec2(-0.14, 0.16)) - 0.07, length(c - vec2(0.14, 0.16)) - 0.07)));
        inked(RIM, length(c) - 0.145);
        float a = -t * 2.6;
        flat_(LINE, min(limb(c, vec2(0), 0.11 * vec2(sin(0.15), cos(0.15)), 0.014, 0.008), limb(c, vec2(0), 0.12 * vec2(sin(-a), cos(a)), 0.009, 0.006)));
    }
    inked(skin, min(length(p - hand) - 0.070, limb(p, hand, hand + vec2(-0.02, 0.085), 0.028, 0.022)));
}

/** Grandma's cottage or, with `flags` 0, the girl's; `two` puts the pair and their cake in the window. */
void house(vec2 p, vec3 wall, vec3 roof, float flags, float two, float t) {
    if (abs(p.x) > 1.4 || p.y < -0.1 || p.y > 2.4) return;
    inked(wall, sdBox(p - vec2(0.0, 0.62), vec2(0.85, 0.62), 0.03));
    inked(roof * 0.8, sdBox(p - vec2(0.5, 1.72), vec2(0.11, 0.28), 0.02));
    float r = sdTri(p - vec2(0.0, 1.16), 1.08, 0.82);
    inked(roof, r);
    flat_(roof * 0.8, max(r, abs(mod(p.y, 0.16) - 0.08) - 0.012));
    inked(vec3(0.45, 0.22, 0.14), sdBox(p - vec2(-0.42, 0.40), vec2(0.21, 0.40), 0.08));
    flat_(vec3(0.99, 0.82, 0.35), length(p - vec2(-0.30, 0.40)) - 0.035);
    vec2 w = p - vec2(0.34, 0.66);
    if (two > 0.5) w = (p - vec2(0.22, 0.68)) / 1.5;
    inked(RIM, sdBox(w, vec2(0.34, 0.30), 0.05));
    float glass = sdBox(w, vec2(0.29, 0.25), 0.04);
    flat_(vec3(1.0, 0.80, 0.38), glass);
    if (two > 0.5) {
        // two heads over a sill, a cake between them, both chewing with their eyes shut
        float chew = 0.012 * sin(t * 9.0);
        vec2 a = w - vec2(-0.14, chew), g = w - vec2(0.14, -chew);
        flat_(vec3(0.62, 0.24, 0.08), max(glass, min(length(a - vec2(0.0, 0.02)) - 0.125, length(a - vec2(-0.12, 0.06)) - 0.05)));
        flat_(vec3(0.96, 0.66, 0.48), max(glass, length(a - vec2(0.015, -0.01)) - 0.098));
        flat_(vec3(0.62, 0.24, 0.08), max(glass, max(length(a - vec2(0.0, 0.02)) - 0.115, 0.055 - a.y)));
        flat_(vec3(0.90, 0.89, 0.92), max(glass, min(length(g - vec2(0.0, 0.02)) - 0.120, length(g - vec2(0.09, 0.11)) - 0.055)));
        flat_(vec3(0.93, 0.66, 0.53), max(glass, length(g - vec2(-0.015, -0.01)) - 0.095));
        flat_(vec3(0.95, 0.35, 0.55), sdTri(g - vec2(0.0, 0.09), 0.05, 0.12));
        flat_(vec3(0.75, 0.55, 0.20), max(glass, min(abs(length(g - vec2(-0.055, 0.0)) - 0.027), abs(length(g - vec2(0.020, 0.0)) - 0.027)) - 0.005));
        for (int i = 0; i < 2; i++) {
            vec2 q = i == 0 ? a - vec2(0.02, 0.0) : g + vec2(0.018, 0.0);
            flat_(LINE, max(min(abs(length(q - vec2(-0.035, -0.01)) - 0.018), abs(length(q - vec2(0.040, -0.01)) - 0.018)) - 0.005, -0.01 - q.y));
            flat_(LINE, max(abs(length(q - vec2(0.0, -0.030)) - 0.030) - 0.006, q.y + 0.045));
        }
        flat_(vec3(0.95, 0.55, 0.62), sdBox(w - vec2(0.0, -0.185), vec2(0.10, 0.06), 0.02));
        flat_(RIM, sdBox(w - vec2(0.0, -0.13), vec2(0.10, 0.02), 0.01));
    } else flat_(RIM * 0.9, max(glass, min(abs(w.x) - 0.016, abs(w.y) - 0.016)));
    inked(roof, sdBox(w - vec2(0.0, -0.31), vec2(0.37, 0.035), 0.01));
    if (flags > 0.5) {
        float sag = 1.32 - 0.16 * (1.0 - p.x * p.x / 0.8);
        flat_(LINE, max(abs(p.y - sag) - 0.008, abs(p.x) - 0.9));
        for (int i = 0; i < 7; i++) {
            float x = -0.75 + 0.25 * float(i);
            float y = 1.32 - 0.16 * (1.0 - x * x / 0.8);
            vec2 f = p - vec2(x + 0.015 * sin(t * 3.0 + float(i)), y);
            inked(0.55 + 0.45 * cos(TAU * (float(i) * 0.29 + vec3(0.0, 0.33, 0.67))), sdTri(vec2(f.x, -f.y), 0.085, 0.19));
        }
    }
}

/** A cake on a plate with three candles, the first `lit` of them burning. */
void cake(vec2 p, float lit, float out1, float out2, float out3, float t) {
    if (abs(p.x) > 0.8 || p.y < -0.2 || p.y > 1.8) return;
    inked(RIM, sdEll(p, vec2(0.46, 0.06)));
    inked(vec3(0.82, 0.52, 0.28), sdBox(p - vec2(0.0, 0.17), vec2(0.34, 0.16), 0.04));
    flat_(vec3(0.75, 0.14, 0.18), sdBox(p - vec2(0.0, 0.16), vec2(0.33, 0.022), 0.0));
    float drip = sdBox(p - vec2(0.0, 0.33), vec2(0.36, 0.05), 0.045);
    for (int i = 0; i < 5; i++) drip = min(drip, limb(p, vec2(-0.27 + 0.135 * float(i), 0.33), vec2(-0.27 + 0.135 * float(i), 0.27 - 0.05 * hash(vec2(i, 3))), 0.04, 0.032));
    inked(vec3(0.97, 0.55, 0.66), drip);
    for (int i = 0; i < 3; i++) {
        float x = -0.19 + 0.19 * float(i);
        float when = i == 0 ? out1 : i == 1 ? out2 : out3;
        float burn = 1.0 - step(when, t);
        inked(vec3(0.35, 0.65, 0.90), sdBox(p - vec2(x, 0.50), vec2(0.030, 0.13), 0.01));
        flat_(RIM, max(sdBox(p - vec2(x, 0.50), vec2(0.028, 0.125), 0.01), abs(mod(p.y + p.x, 0.09) - 0.045) - 0.012));
        flat_(LINE, sdBox(p - vec2(x, 0.65), vec2(0.007, 0.03), 0.0));
        vec2 f = p - vec2(x, 0.74);
        if (burn > 0.5) {
            float fl = sin(t * 17.0 + float(i) * 2.0);
            f.x -= 0.03 * fl * sat(f.y * 6.0 + 0.3) - 0.05 * sat(f.y * 6.0) * step(t, 3.2);
            gC += vec3(0.45, 0.25, 0.05) * exp(-dot(f, f) * 40.0);
            inked(vec3(1.0, 0.62, 0.10), limb(f, vec2(0.0, -0.035), vec2(0.0, 0.085 + 0.012 * fl), 0.055, 0.004));
            flat_(vec3(1.0, 0.95, 0.60), limb(f, vec2(0.0, -0.045), vec2(0.0, 0.015), 0.030, 0.010));
        } else {
            float age = t - when;
            if (age < 1.8) for (int j = 0; j < 4; j++) {
                float up = age * 0.45 + 0.09 * float(j);
                vec2 c = f - vec2(0.05 * sin(up * 9.0 + float(j)), up);
                gC = mix(gC, vec3(0.85, 0.85, 0.90), sat(0.5 - (length(c) - 0.035 - 0.04 * age) / (gPx * 3.0)) * sat(1.0 - age / 1.8));
                if (length(c) < 0.04 + 0.04 * age && age < 1.2) gU = min(gU, length(c) - 0.02);
            }
        }
    }
}

/** A dromedary facing right, about 1.7 tall; `neck` dips its head, `scarf` puts on the red scarf. */
void camel(vec2 p, float walk, float neck, float open, float scarf, float t) {
    if (abs(p.x) > 1.6 || p.y < -0.2 || p.y > 2.3) return;
    vec3 fur = vec3(0.77, 0.50, 0.24), far = fur * 0.75;
    for (int i = 0; i < 4; i++) {
        float near_ = i < 2 ? 0.0 : 1.0;
        float x = (i == 0 || i == 2) ? -0.55 : 0.22;
        float sw = 0.14 * sin(walk + float(i) * 2.2);
        vec2 hip = vec2(x + 0.08 * near_, 0.85), foot = vec2(x + 0.08 * near_ + sw, 0.06 + 0.06 * max(cos(walk + float(i) * 2.2), 0.0));
        vec2 k = joint(hip, foot, 0.42, x < 0.0 ? -1.0 : 1.0);
        inked(near_ > 0.5 ? fur : far, min(min(limb(p, hip, k, 0.11, 0.055), limb(p, k, foot, 0.052, 0.042)), sdEll(p - foot, vec2(0.085, 0.05))));
    }
    inked(fur, min(sdEll(p - vec2(-0.20, 0.98), vec2(0.60, 0.34)), sdEll(p - vec2(-0.28, 1.26), vec2(0.30, 0.34))));
    inked(far, limb(p, vec2(-0.76, 1.04), vec2(-0.93, 0.62 + 0.03 * sin(t * 3.0)), 0.035, 0.02));
    inked(LINE, sdEll(p - vec2(-0.94, 0.58 + 0.03 * sin(t * 3.0)), vec2(0.04, 0.08)));
    vec2 base = vec2(0.28, 0.98), mid = mix(vec2(0.66, 1.0), vec2(0.72, 0.92), neck), head = mix(vec2(0.78, 1.68), vec2(1.12, 0.98), neck);
    inked(fur, min(limb(p, base, mid, 0.23, 0.14), limb(p, mid, head, 0.14, 0.095)));
    if (scarf > 0.0) {
        vec2 a = mix(mid, head, 0.35);
        float band = limb(p, a - vec2(0.02, 0.11), a + vec2(0.02, 0.06), 0.165, 0.150);
        inked(vec3(0.85, 0.12, 0.12), band);
        inked(vec3(0.85, 0.12, 0.12), limb(p, a + vec2(0.08, -0.12), a + vec2(0.05 + 0.04 * sin(t * 4.0), -0.55), 0.07, 0.085));
        flat_(RIM, max(band, abs(mod(p.x + p.y, 0.12) - 0.06) - 0.018));
    }
    vec2 q = p - head;
    inked(far, limb(q, vec2(-0.06, 0.08), vec2(-0.17, 0.22), 0.05, 0.015));
    inked(fur, min(sdEll(q, vec2(0.17, 0.135)), limb(q, vec2(0.04, -0.03), vec2(0.30, -0.07), 0.11, 0.085)));
    inked(fur, limb(q, vec2(0.0, 0.10), vec2(-0.04, 0.24), 0.05, 0.015));
    eye(q - vec2(0.045, 0.035), open, vec2(0.6, -0.3));
    flat_(fur, max(sdEll(q - vec2(0.045, 0.035), vec2(0.05, 0.064)), -(q.y - 0.065)));
    flat_(LINE, min(sdEll(q - vec2(0.33, -0.045), vec2(0.016, 0.026)), limb(q, vec2(0.18, -0.12), vec2(0.36, -0.11), 0.008, 0.006)));
}

/** A penguin facing left, about 0.95 tall; `parasol` shades it, `walk` waddles. */
void penguin(vec2 p, float walk, float open, float up, float parasol, float t) {
    if (abs(p.x) > 1.2 || p.y < -0.2 || p.y > 2.2) return;
    if (parasol > 0.0) {
        inked(vec3(0.45, 0.28, 0.18), limb(p, vec2(0.27, 0.40), vec2(0.20, 1.42), 0.025, 0.025));
        vec2 c = p - vec2(0.18, 1.34);
        float d = max(sdEll(c, vec2(0.68, 0.42)), -c.y + 0.02 + 0.05 * abs(sin(c.x * 14.0)));
        inked(vec3(0.95, 0.35, 0.25), d);
        flat_(RIM, max(d, abs(mod(atan(c.x, c.y + 0.25) * 3.2, 2.0) - 1.0) - 0.45));
    }
    float wd = 0.09 * sin(walk);
    p.x -= wd * sat(p.y * 1.5);
    inked(vec3(0.98, 0.60, 0.10), min(sdEll(p - vec2(-0.17, 0.04 + max(wd, 0.0) * 0.6), vec2(0.13, 0.05)), sdEll(p - vec2(0.09, 0.04 + max(-wd, 0.0) * 0.6), vec2(0.13, 0.05))));
    vec3 coat = vec3(0.12, 0.13, 0.22);
    inked(coat, min(sdEll(p - vec2(0.0, 0.40), vec2(0.30, 0.39)), sdEll(p - vec2(-0.02, 0.72), vec2(0.23, 0.22))));
    flat_(vec3(0.97, 0.96, 0.92), min(sdEll(p - vec2(-0.08, 0.37), vec2(0.19, 0.31)), sdEll(p - vec2(-0.09, 0.69), vec2(0.14, 0.14))));
    float flap = 0.04 * sin(t * 5.0) * (1.0 - parasol);
    inked(coat, limb(p, vec2(0.16, 0.56), vec2(0.34 + 0.0 * up, 0.26 + flap + 0.14 * parasol), 0.085, 0.03));
    vec2 q = p - vec2(-0.08, 0.76);
    q = mat2(cos(0.35 * up), -sin(0.35 * up), sin(0.35 * up), cos(0.35 * up)) * q;
    inked(vec3(0.98, 0.60, 0.10), limb(q, vec2(-0.12, -0.02), vec2(-0.34, -0.05), 0.065, 0.008));
    eye(q - vec2(-0.075, 0.055), open, vec2(-0.6, 0.3));
    eye(q - vec2(0.045, 0.060), open, vec2(-0.6, 0.3));
}

// ---------------------------------------------------------------- who is where

/** `(x, s)` of the girl. */
vec2 girlAt(float t) {
    vec2 p = vec2(-0.15 + 0.08 * sin(t), mix(1.0, 2.75, sat(t / 3.2) * (2.0 - sat(t / 3.2))));
    p = mix(p, vec2(0.0, 3.55), ease(8.2, 8.9, t));
    // heels dug in, she gives ground as the paper comes
    p.y -= 0.9 * ease(10.9, 14.8, t);
    // one step, over the seam, to the door: by then her coordinate is past the hidden middle
    float step_ = ease(16.3, 17.3, t);
    if (step_ > 0.0) p = mix(p, vec2(-0.45, 5.0 + 5.3), step_);
    return p;
}
/** Where a coordinate on the far side stands, while the girl steps across. */
vec3 girlPlace(float t) {
    float step_ = ease(16.3, 17.3, t);
    if (step_ > 0.0 && t < 24.3) return vec3(mix(2.65, 5.0, step_), 0.25 * sin(3.14159 * step_), 0.0);
    if (t >= 24.3 && t < 26.0) return place(girlAt(t).y, t);
    return place(girlAt(t).y, t);
}
/** Camel and penguin: `(x, z)` while the sheet is pleated, meeting at the seam and then crossing it. */
vec2 camelAt(float t) {
    float cross_ = ease(22.6, 24.2, t);
    return vec2(mix(-2.0, -1.6, cross_), mix(3.75, 4.75, cross_) + 0.0);
}
vec2 penguinAt(float t) {
    float cross_ = ease(22.6, 24.2, t);
    float away = mix(-2.3, -1.9, ease(14.0, 15.6, t));
    float come = ease(19.9, 21.0, t);
    return vec2(mix(mix(away, -0.1, come), -0.3, cross_) + 0.5 * sin(3.14159 * cross_), mix(4.3, 3.55, cross_));
}

struct Cam { vec3 at; float dist, yaw, pitch; };
Cam key(float x, float y, float z, float d, float yaw, float pitch) { return Cam(vec3(x, y, z), d, yaw, pitch); }
Cam blend(Cam a, Cam b, float u) { return Cam(mix(a.at, b.at, u), mix(a.dist, b.dist, u), mix(a.yaw, b.yaw, u), mix(a.pitch, b.pitch, u)); }

/** The camera: it holds a picture, drifts a little, and moves between them with ease. */
Cam camera(float t) {
    Cam c = key(-0.1, 1.95, girlAt(min(t, 3.4)).y + 0.6, 8.6 - 0.1 * t, 0.0, 0.50);
    c = blend(c, key(0.0, 0.3, 6.4, 20.0 - 0.12 * (t - 5.0), 0.0, 0.86), ease(3.9, 5.6, t));
    c = blend(c, key(0.55, 1.05, 11.0, 6.3 - 0.15 * (t - 7.0), 0.10, 0.34), ease(6.9, 7.6, t));
    c = blend(c, key(0.0, 1.05, 3.55, 6.4 - 0.2 * (t - 9.0), -0.62, 0.30), step(8.9, t));
    c = blend(c, key(0.0, 0.8, 4.35, 13.4 - 0.25 * (t - 12.0), -0.98, 0.36), ease(10.9, 12.0, t));
    c = blend(c, key(0.0, 0.7, 4.7, 10.6, -0.12, 0.56), ease(15.1, 16.3, t));
    c = blend(c, key(0.35, 1.15, 5.2, 6.0 - 0.15 * (t - 18.0), 0.06, 0.36), ease(17.3, 18.1, t));
    c = blend(c, key(-0.75, 0.9, 4.75, 9.3 - 0.15 * (t - 20.0), 0.0, 0.47), ease(20.7, 21.3, t));
    c = blend(c, key(-0.1, 0.0, 6.3, 18.6 - 0.2 * (t - 26.0), 0.0, 0.86), ease(24.1, 25.6, t));
    // under the last line, down to the far end, where two eat cake
    c = blend(c, key(0.25, 0.75, 10.5, 8.4 - 0.25 * (t - 28.0), 0.0, 0.42), ease(26.9, 28.6, t));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    Cam cm = camera(t);
    const float FOC = 1.6;
    vec3 fwd = vec3(sin(cm.yaw) * cos(cm.pitch), -sin(cm.pitch), cos(cm.yaw) * cos(cm.pitch));
    vec3 rgt = vec3(cos(cm.yaw), 0.0, -sin(cm.yaw)), up = cross(fwd, rgt);
    vec3 ro = cm.at - fwd * cm.dist;
    vec3 rd = normalize(fwd * FOC + rgt * uv.x + up * uv.y);
    float pix = 1.0 / (iResolution.y * FOC);

    // the table
    float tt = (ro.y + 0.05) / max(-rd.y, 0.02);
    vec2 wd = (ro + rd * tt).xz;
    float grain = noise(vec2(wd.x * 7.0 + 1.5 * noise(wd * 0.6), wd.y * 0.35));
    vec3 col = vec3(0.17, 0.09, 0.07) * (0.75 + 0.5 * grain) * (0.85 + 0.15 * noise(wd * vec2(30.0, 2.0)));
    col *= 1.0 - 0.35 * step(fract(wd.x * 0.55 + 0.3), 0.012);

    Hit h = sheet(ro, rd, t);
    vec2 bend = fold(t);
    float d = slid(t);
    // the sheet's shadow on the wood
    {
        float zz = wd.y, x = wd.x - 0.18;
        float inside = min(HALF - abs(x), min(zz + 0.15, LEN - d - zz));
        col *= 1.0 - 0.45 * ease(-0.35, 0.1, inside);
    }
    float hitY = 0.0, hitDepth = 1e5;
    if (h.t < 1e4) {
        vec3 wp = ro + rd * h.t;
        hitY = wp.y;
        hitDepth = dot(wp - ro, fwd);
        vec2 q = vec2(wp.x, h.s);
        float px = pix * h.t / max(abs(dot(h.n, rd)), 0.25);
        vec3 ink = print_(q, t, px);
        vec3 n = h.n;
        bool under = dot(n, rd) > 0.0;
        if (under) {
            n = -n;
            ink = vec3(0.86, 0.80, 0.66) * (0.93 + 0.1 * noise(q * 30.0));
        }
        vec3 L = normalize(vec3(-0.45, 0.75, -0.35));
        float dif = max(dot(n, L), 0.0);
        ink *= vec3(0.50, 0.46, 0.66) + vec3(0.78, 0.66, 0.46) * dif;
        ink += 0.10 * pow(max(dot(reflect(-L, n), -rd), 0.0), 12.0);
        if (pleated(t)) {
            float seam = FA + 0.5 * (FL - d), e = wp.z - seam;
            // the desert's edge lies on the snow's
            ink *= 1.0 - 0.45 * exp(-e * e / 0.004) * step(0.0, e) ;
            ink += 0.18 * exp(-pow(e + 0.03, 2.0) / 0.0008);
        } else if (t > 24.3) {
            float e = min(abs(h.s - (FA + 0.5 * (FL - 5.31))), abs(h.s - (FB - 0.5 * (FL - 5.31))));
            ink *= 1.0 - 0.22 * exp(-e * e / 0.003);
            ink += 0.10 * exp(-pow(e - 0.07, 2.0) / 0.002);
        } else {
            // the wave shades the paper under its curl
            float zc = FA + 0.5 * FL * j0(bend.x);
            float near_ = exp(-pow((wp.z - zc) / (0.3 + 0.5 * bend.x), 2.0)) * sat(bend.x - 0.3) * bend.y;
            if (wp.y < 0.05) ink *= 1.0 - 0.35 * near_;
        }
        col = ink;
    }

    // contact shadows, then the cut-outs from far to near
    vec3 gAt = girlPlace(t);
    vec2 gxs = girlAt(t);
    float round_ = ease(19.15, 19.7, t) * (1.0 - step(24.3, t));
    gxs.x = mix(gxs.x, 0.17, round_);
    gAt.x += 0.3 * round_;
    gAt.y += 0.12 * abs(sin(3.14159 * 2.0 * round_));
    float granS = 10.75;
    vec3 base[8];
    float scale_[8];
    base[0] = vec3(gxs.x, gAt.y, gAt.x);
    vec3 pl = place(granS, t);
    base[1] = vec3(0.90, pl.y, pl.x);
    pl = place(11.55, t);
    base[2] = vec3(t < 26.0 ? 1.45 : 1.0, pl.y, pl.x);
    pl = place(0.45, t);
    base[3] = vec3(-1.55, pl.y, pl.x);
    // camel and penguin keep to their print until the sheet folds, and take the other side home
    float cs = camelAt(t).y, ps = penguinAt(t).y;
    float seam = FA + 0.5 * (FL - d), home = ease(24.3, 25.9, t);
    float csheet = t < 15.0 ? 3.75 : (t > 24.3 ? mix(cs + 5.31, 9.15, home) : (cs <= seam ? cs : cs + d));
    float psheet = t < 15.0 ? 9.75 : (t > 24.3 ? ps : (ps <= seam ? ps : ps + d));
    pl = place(csheet, t);
    base[4] = vec3(t > 24.3 ? mix(camelAt(t).x, -0.95, home) : camelAt(t).x, pl.y, pl.x);
    pl = place(psheet, t);
    base[5] = vec3(penguinAt(t).x, pl.y, pl.x);
    // the cake: on her head, put down, carried, and on the table by Grandma
    vec3 cakeAt = base[0] + up * (1.90 + 0.18 * ease(3.9, 4.8, t) + 0.06 * abs(sin(t * 11.0)) * (1.0 - ease(3.0, 3.4, t))) + vec3(0.04, 0.0, 0.0);
    float down_ = step(8.9, t);
    pl = place(3.3, t);
    cakeAt = mix(cakeAt, vec3(-1.05, pl.y + 0.06, pl.x), down_);
    cakeAt = mix(cakeAt, base[0] + vec3(0.62, 0.78, -0.02), ease(15.8, 16.3, t));
    cakeAt = mix(cakeAt, vec3(0.30, 0.56, base[1].z - 0.12), ease(17.3, 17.9, t));
    // the table is pushed aside as she comes round it
    cakeAt.x -= 0.85 * ease(19.15, 19.6, t) * step(t, 24.3);
    base[6] = cakeAt;
    scale_[0] = scale_[1] = scale_[4] = scale_[5] = 1.0;
    scale_[2] = 1.05; scale_[3] = 0.75; scale_[6] = t < 9.0 ? 0.9 : 0.85;

    if (h.t < 1e4 && hitY < 0.12) {
        vec2 wp = vec2(ro.x + rd.x * h.t, ro.z + rd.z * h.t);
        for (int i = 0; i < 6; i++) {
            vec2 r = wp - base[i].xz - vec2(0.12, -0.05);
            vec2 size = i == 2 || i == 3 ? vec2(1.0, 0.35) * scale_[i] : i == 4 ? vec2(0.8, 0.28) : vec2(0.45, 0.2);
            col *= mix(vec3(1.0), vec3(0.50, 0.45, 0.68), (1.0 - ease(0.5, 1.2, length(r / size))) * step(base[i].y, 0.3));
        }
        // the table the cake ends on
        if (t > 17.3) col *= 1.0 - 0.3 * (1.0 - ease(0.3, 0.8, length((wp - vec2(base[6].x, base[1].z)) / vec2(0.8, 0.4))));
    }

    float depth[8];
    for (int i = 0; i < 7; i++) depth[i] = dot(base[i] - ro, fwd);
    depth[2] += 0.4;
    depth[6] -= t < 19.15 ? 0.45 : -0.4;
    // the little table
    bool done[8] = bool[8](false, false, false, false, false, false, false, false);
    float stepk = ease(16.3, 17.3, t);
    for (int n = 0; n < 7; n++) {
        int id = -1;
        float far_ = -1e9;
        for (int i = 0; i < 7; i++) if (!done[i] && depth[i] > far_) { far_ = depth[i]; id = i; }
        done[id] = true;
        vec3 rel = base[id] - ro;
        float dz = dot(rel, fwd);
        if (dz < 0.5) continue;
        // the raised wave hides what is behind it
        if (hitY > 0.15 && hitDepth < depth[id] - 0.35) continue;
        vec2 foot = FOC * vec2(dot(rel, rgt), dot(rel, up)) / dz;
        float ppu = FOC / dz * scale_[id];
        vec2 p = (uv - foot) / ppu;
        gPx = 1.3 / (iResolution.y * ppu);
        gU = 1e3;
        gC = RIM;
        if (id == 0 && t < 24.6) {
            float run = 1.0 - ease(2.9, 3.4, t);
            run = max(run, sin(3.14159 * stepk) * 0.8);
            float pull = ease(10.0, 10.4, t) * (1.0 - ease(15.6, 16.1, t));
            float crouch = sin(3.14159 * ease(8.9, 10.2, t)) * 0.9;
            float heave = pull * (0.75 + 0.25 * sin(t * 5.5) * ease(10.4, 11.0, t));
            Girl g;
            g.run = run;
            g.lean = heave;
            g.crouch = max(crouch, 0.35 * pull);
            g.cheek = pull * step(10.4, t) * step(t, 15.1);
            float blink = step(0.955, fract(t * 0.29));
            g.open = (1.0 - blink) * (1.0 - g.cheek * 0.45);
            float gasp = ease(3.5, 3.8, t) * (1.0 - ease(4.6, 5.0, t)) + ease(19.1, 19.25, t) * (1.0 - ease(19.4, 19.6, t));
            g.mouth = max(gasp, run * 0.5);
            g.look = vec2(0.7, t > 3.4 && t < 4.6 ? 0.9 : 0.1);
            float ph = t * 11.0;
            g.footA = vec2(0.10 + 0.30 * sin(ph) * run, 0.07 + 0.22 * max(cos(ph), 0.0) * run);
            g.footB = vec2(-0.10 - 0.30 * sin(ph) * run, 0.07 + 0.22 * max(-cos(ph), 0.0) * run);
            g.footA = mix(g.footA, vec2(0.48, 0.07), pull);
            g.footB = mix(g.footB, vec2(0.18, 0.07), pull);
            // hands: steadying the cake, hanging, gripping the fold, holding the cake out
            vec2 onHead = vec2(0.30, 1.98), onHead2 = vec2(-0.28, 1.98);
            vec2 hang = vec2(0.30, 0.66), hang2 = vec2(-0.22, 0.68);
            float held = 1.0 - step(8.9, t);
            g.handA = mix(hang, vec2(0.30 + 0.22 * sin(ph) * run, 0.80), held);
            g.handB = mix(hang2, onHead2, held);
            vec2 grip = vec2(0.66 - 0.16 * heave, 0.80);
            g.handA = mix(g.handA, grip, pull);
            g.handB = mix(g.handB, grip + vec2(0.04, 0.10), pull);
            float carry = ease(15.8, 16.3, t) * (1.0 - ease(17.4, 17.9, t));
            g.handA = mix(g.handA, vec2(0.55, 0.76), carry);
            g.handB = mix(g.handB, vec2(0.72, 0.78), carry);
            float hug = ease(19.55, 19.95, t) * (1.0 - ease(24.0, 24.4, t));
            g.handA = mix(g.handA, vec2(0.66, 1.00), hug);
            g.lean -= 0.2 * hug;
            g.open *= 1.0 - hug;
            girl(p, g, t);
            // Grandma's arm comes round her back, its hand on her far side
            if (hug > 0.5) {
                inked(vec3(0.45, 0.24, 0.55), limb(p, vec2(0.34, 0.80), vec2(-0.08, 0.84), 0.085, 0.060));
                inked(vec3(0.93, 0.66, 0.53), min(length(p - vec2(-0.14, 0.85)) - 0.070, limb(p, vec2(-0.14, 0.85), vec2(-0.12, 0.93), 0.028, 0.022)));
            }
            // the paper she has hold of, pinched up between her fists
            if (pull > 0.5) {
                // the paper lifts off the ground to her fists, a pinched peak with a lit and a shaded side
                vec2 foot = vec2(1.00, 0.0), far_ = vec2(1.75, 0.02);
                inked(vec3(0.97, 0.79, 0.44), sdTri3(p, grip, foot, far_));
                flat_(vec3(0.80, 0.57, 0.28), sdTri3(p, grip, foot, mix(foot, far_, 0.4)));
                inked(vec3(0.96, 0.66, 0.48), length(p - grip) - 0.06);
                // dust where her heels plough
                for (int i = 0; i < 4; i++) {
                    float a = fract(t * 1.6 + 0.25 * float(i));
                    if (t > 10.9 && t < 14.8) inked(RIM, length(p - vec2(0.62 + 0.5 * a, 0.08 + 0.18 * a * float(i % 3))) - 0.06 * (1.0 - a));
                }
            }
        } else if (id == 1) {
            float clock = ease(6.6, 7.3, t) * (1.0 - ease(14.8, 15.6, t));
            float worry = ease(3.6, 4.2, t) * (1.0 - ease(15.6, 16.2, t));
            float puff = ease(18.7, 18.95, t) * (1.0 - ease(19.3, 19.5, t));
            float joy = ease(19.45, 19.7, t) * (1.0 - ease(24.0, 24.4, t)) + ease(16.9, 17.2, t) * (1.0 - ease(18.3, 18.6, t));
            float hug = ease(19.5, 19.9, t) * (1.0 - ease(24.0, 24.4, t));
            if (t < 24.6) gran(p, clock, worry, puff, joy, hug, t);
        } else if (id == 0) {
            gU = 1e3;
        } else if (id == 2) house(p, vec3(0.95, 0.83, 0.70), vec3(0.74, 0.20, 0.22), 1.0, step(24.6, t), t);
        else if (id == 3) house(p, vec3(0.70, 0.82, 0.86), vec3(0.25, 0.30, 0.55), 0.0, 0.0, t);
        else if (id == 4) {
            float walk = (ease(16.0, 16.8, t) - 1.0) * 7.0 + 14.0 * ease(22.6, 24.2, t) + 12.0 * ease(24.3, 25.9, t);
            float meet = ease(20.7, 21.4, t) * (1.0 - ease(22.3, 22.7, t));
            float blink = step(0.5, t) * (step(21.9, t) * step(t, 22.1) + step(0.96, fract(t * 0.23)));
            camel(p, walk, meet, 1.0 - min(blink, 1.0), step(24.6, t), t);
        } else if (id == 5) {
            float walk = 26.0 * (ease(19.9, 21.0, t) + ease(22.6, 24.2, t));
            float meet = ease(20.9, 21.5, t) * (1.0 - ease(22.3, 22.7, t));
            float blink = step(21.55, t) * step(t, 21.7) + step(0.96, fract(t * 0.19 + 0.4));
            penguin(p, walk, 1.0 - min(blink, 1.0), meet, ease(24.5, 25.0, t), t);
        } else {
            if (t > 17.9 && t < 24.6) {
                inked(vec3(0.48, 0.26, 0.16), min(sdBox(p - vec2(0.0, -0.33), vec2(0.05, 0.30), 0.01), sdBox(p - vec2(0.0, -0.60), vec2(0.25, 0.045), 0.02)));
                inked(vec3(0.62, 0.36, 0.20), sdBox(p - vec2(0.0, -0.10), vec2(0.58, 0.055), 0.02));
            }
            if (t < 24.6) cake(p, 3.0, 3.6, 12.6, 19.05, t);
        }
        // the cream rim of a cut-out
        float a = sat(0.5 - (gU - 0.035) / gPx);
        col = mix(col, gC, a);
    }

    // the breath to the last candle
    if (t > 18.95 && t < 19.3) {
        vec3 rel = base[6] + vec3(0.19, 0.7, 0.0) - ro;
        vec2 c = uv - FOC * vec2(dot(rel, rgt), dot(rel, up)) / dot(rel, fwd);
        for (int i = 0; i < 3; i++) {
            float off = 0.014 * float(i - 1);
            float dd = max(abs(c.y - off - 0.01 * sin(c.x * 60.0)) - 0.0022, abs(c.x - 0.045 + (t - 19.0) * 0.12) - 0.035);
            col = mix(col, vec3(0.95, 0.96, 1.0), sat(0.5 - dd * iResolution.y) * 0.8);
        }
    }
    // lamp light from the upper left, and a soft frame
    col *= 1.06 - 0.45 * dot(uv * vec2(1.0, 0.7), uv * vec2(1.0, 0.7)) + 0.05 * (uv.y - uv.x);
    col += (hash(fragCoord + fract(t) * 91.0) - 0.5) / 160.0;
    fragColor = vec4(col, 1.0);
}
