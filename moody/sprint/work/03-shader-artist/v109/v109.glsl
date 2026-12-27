// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V109: the spoon that hangs you upside down. Lengths are centimeters. The spoon's bowl is part of a ball of
// radius R with its vertex at the origin, opening toward +z; the face is painted on the plane of the eye, and
// the nose and the finger are solids in front of it. Every picture in the metal is a ray reflected off that ball.

const float R = 5.6;
const vec2 HALF = vec2(2.15, 2.95);

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdSeg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / dot(ba, ba)));
}
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }

// ---------------------------------------------------------------- the child, on the plane of the eye

float blink(float t) {
    float b = 0.0;
    float times[9] = float[9](0.75, 3.1, 5.9, 9.2, 13.4, 15.9, 21.0, 25.3, 28.4);
    for (int i = 0; i < 9; i++) b = max(b, 1.0 - sat(abs(t - times[i]) / 0.11));
    return b;
}

float surprise(float t) {
    return max(max(ease(3.9, 4.3, t) - ease(6.6, 7.0, t), ease(12.9, 13.2, t) - ease(15.6, 16.0, t)), ease(23.9, 24.3, t) * 0.6);
}

/** The child's face around the eye at the origin, over what is in `c`. Widths are centimeters. */
void face(inout vec3 c, vec2 p, float soft, float t) {
    float s = surprise(t);
    // sweater and neck
    paint(c, vec3(0.62, 0.07, 0.05) * (0.85 + 0.15 * sin(p.x * 5.0)), sdEll(p - vec2(0.0, -17.5), vec2(12.0, 6.5)), soft);
    paint(c, vec3(0.62, 0.30, 0.18), sdSeg(p, vec2(0.0, -8.0), vec2(0.0, -12.5)) - 2.4, soft);
    // hair behind, ears
    vec3 hair = vec3(0.16, 0.055, 0.02) * (0.8 + 0.5 * noise(vec2(p.x * 2.2, p.y * 0.5)));
    // two bunches with red ties, which no beard has: upside down the head still reads as a child's
    for (float side = -1.0; side < 2.0; side += 2.0) {
        float swing = 0.25 * sin(t * 2.3 + side);
        paint(c, hair, sdEll(p - vec2(side * (10.6 + swing), 2.2), vec2(2.5, 3.3)), soft);
        paint(c, vec3(0.75, 0.04, 0.04), sdEll(p - vec2(side * 9.0, 3.8), vec2(0.9, 1.3)), soft);
    }
    paint(c, hair, sdEll(p - vec2(0.0, 1.0), vec2(8.8, 9.5)), soft);
    for (float side = -1.0; side < 2.0; side += 2.0) {
        paint(c, vec3(0.78, 0.36, 0.24), sdEll(p - vec2(side * 8.1, -1.6), vec2(1.6, 2.2)), soft);
        paint(c, vec3(0.56, 0.19, 0.13), sdEll(p - vec2(side * 8.3, -1.6), vec2(0.8, 1.3)), soft);
    }
    // head
    float head = sdEll(p - vec2(0.0, -1.2), vec2(7.9, 9.3));
    vec3 skin = vec3(0.86, 0.47, 0.31);
    skin = mix(skin, vec3(0.62, 0.22, 0.16), ease(-2.2, 0.0, head) * sat(0.4 + p.x * 0.12));
    skin *= 1.0 + 0.12 * sat(-p.x / 8.0 + p.y / 14.0);
    for (float side = -1.0; side < 2.0; side += 2.0)
        skin = mix(skin, vec3(0.86, 0.22, 0.17), 0.55 * exp(-dot(p - vec2(side * 4.6, -3.4), p - vec2(side * 4.6, -3.4)) / 2.6));
    vec2 cell = floor(p * 2.3);
    float freckle = length(fract(p * 2.3) - 0.5 - 0.25 * (vec2(hash(cell), hash(cell + 7.0)) - 0.5));
    float where = exp(-pow((p.y + 2.6) / 1.1, 2.0)) * exp(-pow(p.x / 5.5, 4.0));
    if (hash(cell + 3.0) < where * 0.75) skin = mix(skin, vec3(0.42, 0.14, 0.06), sat(1.0 - freckle / 0.24));
    paint(c, skin, head, soft);
    // fringe and one tuft
    float fringe = max(sdEll(p - vec2(0.0, -0.8), vec2(8.2, 9.6)), (5.3 + 0.28 * p.x - 0.045 * p.x * p.x + 0.35 * abs(sin(p.x * 1.3))) - p.y);
    paint(c, hair * 1.2, fringe, soft);
    float sway = 0.35 * sin(t * 2.3);
    paint(c, hair * 1.2, min(sdSeg(p, vec2(0.4, 9.6), vec2(1.8 + sway, 12.2)) - 0.55, sdSeg(p, vec2(1.8 + sway, 12.2), vec2(3.6 + sway, 11.8)) - 0.28), soft);
    // eyes
    float shut = blink(t);
    vec2 look = vec2(0.28 * sin(t * 0.9), 0.2 * sin(t * 1.3 + 1.0));
    look.y += -0.35 * (ease(8.4, 9.0, t) - ease(15.8, 16.2, t));
    for (float side = -1.0; side < 2.0; side += 2.0) {
        vec2 q = p - vec2(side * 3.1, 0.2);
        float white = sdEll(q, vec2(1.75, (1.25 + 0.3 * s) * (1.0 - 0.92 * shut)));
        paint(c, vec3(0.5, 0.16, 0.1), white - 0.22, soft);
        paint(c, vec3(0.93, 0.91, 0.87), white, soft);
        float iris = max(length(q - look) - 0.9, white);
        paint(c, vec3(0.05, 0.20, 0.22), iris, soft);
        paint(c, vec3(0.008), max(length(q - look) - 0.48, white), soft);
        paint(c, vec3(1.0), max(length(q - look - vec2(-0.3, 0.34)) - 0.23, white), soft);
        paint(c, vec3(0.12, 0.04, 0.02), max(abs(white) - 0.17, -q.y - 0.1), soft);
        float raise = 2.05 + 0.8 * s;
        paint(c, hair * 0.8, sdSeg(q, vec2(-1.5, raise - 0.35 * step(side, 0.0)), vec2(0.1, raise + 0.25)) - 0.19, soft);
        paint(c, hair * 0.8, sdSeg(q, vec2(0.1, raise + 0.25), vec2(1.5, raise - 0.35 * step(0.0, side))) - 0.16, soft);
    }
    // mouth: a grin that opens in surprise
    vec2 m = p - vec2(0.0, -5.9);
    float grin = max(sdEll(m, vec2(2.9, 1.7)), m.y - 0.12 * m.x * m.x + 0.1);
    float oh = sdEll(m + vec2(0.0, 0.5), vec2(1.3, 1.6));
    float mouth = mix(grin, oh, sat(s));
    paint(c, vec3(0.55, 0.08, 0.07), mouth - 0.3, soft);
    paint(c, vec3(0.10, 0.005, 0.01), mouth, soft);
    paint(c, vec3(0.9, 0.86, 0.78), max(mouth, max(-m.y - 0.55 + 0.6 * s, abs(m.x) - 2.0)), soft);
    paint(c, vec3(0.75, 0.18, 0.16), max(mouth, sdEll(m + vec2(0.0, 1.7), vec2(1.6, 0.9))), soft);
}

/** The kitchen behind the child, seen along `d` from the metal. */
vec3 room(vec3 d) {
    vec2 a = vec2(atan(d.x, d.z), asin(clamp(d.y, -1.0, 1.0)));
    vec3 c = mix(vec3(0.20, 0.09, 0.05), vec3(0.55, 0.34, 0.18), ease(-0.5, 0.9, a.y));
    vec2 w = a - vec2(-0.85, 0.42);
    float window = max(abs(w.x) - 0.34, abs(w.y) - 0.42);
    c += vec3(1.0, 0.8, 0.5) * 0.35 * exp(-max(window, 0.0) * 5.0);
    vec3 glass = mix(vec3(1.5, 1.35, 1.1), vec3(0.75, 1.05, 1.5), ease(-0.3, 0.4, w.y));
    paint(c, glass, window, 0.03);
    paint(c, vec3(0.20, 0.09, 0.04), max(min(abs(w.x), abs(w.y - 0.02)) - 0.022, window), 0.02);
    vec2 l = a - vec2(1.05, 0.62);
    c += vec3(1.0, 0.55, 0.2) * 0.9 * exp(-dot(l, l) * 14.0);
    paint(c, vec3(0.04, 0.12, 0.13), max(abs(a.x - 0.95) - 0.25, abs(a.y + 0.35) - 0.5), 0.05);
    paint(c, vec3(0.10, 0.045, 0.025), a.y + 0.78, 0.05);
    return c;
}

// ---------------------------------------------------------------- the solids: nose and finger

float capsule(vec3 p, vec3 a, vec3 b, float ra, float rb) {
    vec3 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }

vec3 gTip;      // the fingertip
float gEye;     // the distance of the eye and face from the metal
float gFinger;  // 1 while the finger is in the picture

float nose(vec3 p) {
    vec3 q = p - vec3(0.0, 0.0, gEye);
    // a thin bridge and a ball for its end, blended widely: one tapered capsule would crease where it stops
    float d = capsule(q, vec3(0.0, -0.6, 0.1), vec3(0.0, -2.7, -2.1), 0.55, 1.0);
    d = smin(d, length(q - vec3(0.0, -3.1, -2.6)) - 1.55, 1.1);
    d = smin(d, length(q - vec3(-1.35, -3.6, -1.4)) - 0.95, 0.5);
    d = smin(d, length(q - vec3(1.35, -3.6, -1.4)) - 0.95, 0.5);
    return d;
}
float finger(vec3 p) {
    // nearly level with the metal, so that the whole of it is inside the turning distance at once
    vec3 a = gTip, b = a + vec3(1.6, -0.6, 0.08), c = b + vec3(2.1, -0.8, 0.2), e = c + vec3(5.0, -2.2, 1.6);
    float d = capsule(p, a, b, 0.46, 0.58);
    d = smin(d, capsule(p, b, c, 0.62, 0.70), 0.12);
    d = smin(d, capsule(p, c, e, 0.74, 1.05), 0.2);
    return d;
}

/** Marches the solids along a ray: the distance, or -1, and in `which` 1 for the finger, 2 for the nose. */
float march(vec3 ro, vec3 rd, float far, bool withNose, out float which, out float edge) {
    float s = 0.0;
    which = 0.0;
    edge = 1e3;
    for (int i = 0; i < 70; i++) {
        vec3 p = ro + rd * s;
        float f = gFinger > 0.5 ? finger(p) : 1e3;
        float n = withNose ? nose(p) : 1e3;
        float d = min(f, n);
        edge = min(edge, d);
        if (d < 0.004) { which = f < n ? 1.0 : 2.0; return s; }
        s += d * 0.9;
        if (s > far) break;
    }
    return -1.0;
}

vec3 solidColor(vec3 p, vec3 rd, float which) {
    vec2 e = vec2(0.01, 0.0);
    vec3 n = which < 1.5
        ? normalize(vec3(finger(p + e.xyy) - finger(p - e.xyy), finger(p + e.yxy) - finger(p - e.yxy), finger(p + e.yyx) - finger(p - e.yyx)))
        : normalize(vec3(nose(p + e.xyy) - nose(p - e.xyy), nose(p + e.yxy) - nose(p - e.yxy), nose(p + e.yyx) - nose(p - e.yyx)));
    vec3 skin = vec3(0.86, 0.45, 0.30);
    // the window lights whichever side of a solid the ray sees: the metal shows the far side of the finger and nose
    vec3 sun = normalize(vec3(-0.6, 0.55, rd.z < 0.0 ? 0.55 : -0.7));
    float key = sat(dot(n, sun));
    float wrap = sat(dot(n, sun) * 0.5 + 0.5);
    if (which < 1.5) {
        vec3 q = p - gTip;
        // creases at the joints, fine ridges on the pad, and a nail on the side that faces the eye
        // `q` turned so that the finger runs down its own y axis
        q.xy = vec2(q.x * 0.351 + q.y * 0.936, -q.x * 0.936 + q.y * 0.351);
        float joint = min(abs(q.y + 1.75 - 0.15 * q.x), abs(q.y + 4.0 - 0.2 * q.x));
        skin *= 1.0 - 0.32 * exp(-joint * joint / 0.006);
        // the print is on the pad, the side the metal sees
        skin *= 1.0 - (rd.z > 0.0 ? 0.08 : 0.03) * (1.0 + sin(length(vec2(q.x * 1.3, q.y + 0.35)) * 44.0 + 2.0 * noise(q.xy * 5.0))) * ease(-1.4, -0.4, q.y);
        float nail = sdEll(vec2(q.x, q.y + 0.42), vec2(0.33, 0.52));
        float onFront = ease(0.1, 0.35, n.z);
        skin = mix(skin, vec3(0.93, 0.50, 0.47), sat(0.5 - nail / 0.04) * onFront);
        skin = mix(skin, vec3(0.96, 0.82, 0.76), sat(0.5 - max(nail, -sdEll(vec2(q.x, q.y + 0.66), vec2(0.5, 0.62))) / 0.04) * onFront);
        skin *= 1.0 - 0.3 * exp(-pow(nail / 0.035, 2.0)) * onFront;
    } else {
        skin = mix(skin, vec3(0.86, 0.26, 0.19), sat((-p.y - 2.2) * 0.45));
    }
    vec3 c = skin * (vec3(0.22, 0.28, 0.34) + vec3(1.0, 0.9, 0.78) * (0.55 * key + 0.35 * wrap));
    c += vec3(0.5, 0.08, 0.03) * exp(-pow((dot(n, sun) - 0.05) / 0.25, 2.0)) * 0.4;
    float gloss = pow(sat(dot(reflect(rd, n), sun)), 24.0);
    // a darker turn at the outline, so that a finger in the metal parts from the face behind it
    c *= 0.68 + 0.32 * ease(0.0, 0.55, abs(dot(n, rd)));
    return c + gloss * 0.18 + pow(1.0 - sat(dot(-rd, n)), 3.0) * vec3(0.10, 0.16, 0.22);
}

/** What a ray that leaves the metal meets: the finger, the nose, the face, or the kitchen. */
vec3 beyond(vec3 ro, vec3 rd, float soft, float t) {
    float which, edge;
    float far = rd.z > 0.02 ? (gEye + 1.0 - ro.z) / rd.z : 30.0;
    float s = march(ro, rd, min(far, 40.0), true, which, edge);
    if (s > 0.0) return solidColor(ro + rd * s, rd, which);
    vec3 c = room(rd);
    if (rd.z > 0.02) {
        float k = (gEye - ro.z) / rd.z;
        vec2 p = ro.xy + rd.xy * k;
        face(c, p, soft * k / gEye * 1.0, t);
    }
    return c;
}

// ---------------------------------------------------------------- the spoon on the table

vec3 cloth(vec2 p) {
    vec2 w = vec2(p.x + 0.05 * sin(p.y * 3.0), p.y);
    float weave = 0.5 + 0.25 * sin(w.x * 38.0) * sin(w.y * 38.0) + 0.4 * noise(w * 9.0);
    vec3 c = vec3(0.012, 0.085, 0.095) * (0.55 + weave);
    float stripe = min(abs(p.x - 2.55), abs(p.x + 2.6));
    c = mix(c, vec3(0.45, 0.33, 0.18) * (0.6 + weave * 0.6), sat(1.0 - (stripe - 0.09) * 40.0));
    c *= 1.25 - 0.35 * sat(length(p - vec2(-3.0, 4.0)) / 9.0);
    return c;
}

/**
 * The spoon seen from the eye at `dist` from the metal, `dome` when its back is toward the eye. `turn` squeezes
 * it sideways as it turns over.
 */
vec3 spoonView(vec2 uv, float t, float dist, bool dome, float wide, float squeeze) {
    gEye = dist;
    // the picture plane at the metal is `wide` centimeters across
    vec2 p = uv * wide;
    p += vec2(0.04 * sin(t * 1.1), 0.05 * sin(t * 0.8));
    float soft = wide / iResolution.x * 1.5;
    float ry = 1.0;
    vec2 h = HALF * vec2(1.0, ry);
    // an egg: a little wider at the top
    vec2 e = vec2(p.x / (1.0 + 0.045 * p.y / h.y), p.y);
    float bowl = sdEll(e, h);
    float handle = sdSeg(p, vec2(0.0, -2.6), vec2(0.0, -8.0)) - (0.34 + 0.55 * ease(-3.2, -6.5, p.y));
    float spoon = smin(bowl, handle, 0.5);
    vec3 c = cloth(p);
    p.x /= squeeze;
    soft /= squeeze;
    float shadow = min(sdEll(p - vec2(0.35, -0.3), h), sdSeg(p, vec2(0.35, -2.8), vec2(0.6, -8.0)) - 0.7);
    c *= 1.0 - 0.6 * ease(0.7, -0.3, shadow);
    // metal
    vec3 steel = vec3(0.55, 0.57, 0.60);
    float bar = sat(1.0 - abs(p.x + 0.12) / 0.14);
    vec3 metal = steel * (0.35 + 0.4 * sat(0.5 - p.x) + 0.9 * bar);
    metal = mix(metal, steel * 0.9, ease(-0.25, 0.0, spoon));
    paint(c, metal, spoon, soft);
    vec3 ro = vec3(0.0, 0.0, dist);
    vec3 rd = normalize(vec3(p, 0.0) - ro);
    float which = 0.0, edge = 1e3;
    float direct = march(ro, rd, dist + 8.0, false, which, edge);
    if (bowl < soft) {
        // the ball the bowl is cut from: concave toward the eye, or domed
        float cz = dome ? -R : R;
        vec3 centre = vec3(0.0, 0.0, cz);
        vec3 oc = ro - centre;
        float b = dot(oc, rd), k = dot(oc, oc) - R * R, disc = b * b - k;
        if (disc > 0.0) {
            float s = dome ? -b - sqrt(disc) : -b + sqrt(disc);
            vec3 hit = ro + rd * s;
            vec3 n = normalize(centre - hit) * (dome ? -1.0 : 1.0);
            // a long bowl is flatter along the spoon than across it, which the eye reads as a spoon
            vec3 r = reflect(rd, n);
            vec3 seen = beyond(hit + n * 0.002, r, soft, t) * vec3(0.90, 0.93, 0.95);
            float brushed = noise(vec2(p.x * 40.0, p.y * 3.0));
            seen *= 0.96 + 0.06 * brushed;
            float rim = ease(-0.2, -0.02, bowl);
            seen = mix(seen, steel * (0.35 + 1.1 * sat(0.5 + 0.5 * dot(normalize(p), normalize(vec2(-0.7, 0.7))))), rim);
            seen += vec3(0.8, 0.9, 1.0) * 0.5 * exp(-pow((bowl + 0.14) / 0.035, 2.0)) * sat(-p.x / h.x + p.y / h.y);
            paint(c, seen, bowl, soft);
        }
    }
    if (gFinger > 0.5) {
        // the finger itself, before the spoon, and its shadow on what is behind
        if (direct > 0.0) c = solidColor(ro + rd * direct, rd, 1.0);
        else {
            float w2;
            float ed;
            march(vec3(p, 0.02), normalize(vec3(-0.5, 0.5, 0.6)), 9.0, false, w2, ed);
            c *= 1.0 - 0.25 * ease(0.35, 0.0, ed) * ease(0.0, 0.3, spoon);
            // shade close round the real finger parts it from the one in the metal, which is the same color
            c *= 1.0 - 0.34 * ease(0.34, 0.0, edge);
            c = mix(c, vec3(0.20, 0.07, 0.05), sat(1.0 - edge / (soft * 0.8)) * 0.7);
        }
    }
    return c;
}

// ---------------------------------------------------------------- seen from the side

float line(vec2 p, vec2 a, vec2 b, float w) { return sdSeg(p, a, b) - w; }

/** A lit ray from `a` toward `b`, drawn up to the fraction `k` of the way, with beads that run along it. */
void ray(inout vec3 c, vec2 p, vec2 a, vec2 b, vec3 ink, float k, float t, float px) {
    if (k <= 0.0) return;
    vec2 e = mix(a, b, sat(k));
    float d = sdSeg(p, a, e);
    c += ink * 0.22 * exp(-d * 14.0 / 1.0);
    paint(c, ink, d - 0.055, px);
    vec2 dir = normalize(b - a);
    float along = dot(p - a, dir);
    float bead = abs(fract(along / 1.3 - t * 0.9) - 0.5) * 1.3;
    paint(c, vec3(1.3), max(length(vec2(bead, d)) - 0.085, d - 0.085), px);
}

/**
 * The same ball, cut through: rays from the brow and the chin travel level to the metal, are turned by the
 * ball, and cross in front of it.
 */
vec3 sideView(vec2 uv, float t) {
    float wide = 9.4;
    vec2 p = uv * wide + vec2(-0.15, -0.55);
    float px = wide / iResolution.x * 1.5;
    vec3 c = mix(vec3(0.006, 0.030, 0.042), vec3(0.020, 0.075, 0.085), sat(0.5 + uv.y * 0.6));
    c += vec3(0.20, 0.10, 0.03) * exp(-dot(p - vec2(-5.0, 7.0), p - vec2(-5.0, 7.0)) / 22.0);
    // the kitchen window behind, so that the diagram stands in a room
    vec2 w = p - vec2(-2.3, 6.0);
    float window = max(abs(w.x) - 1.5, abs(w.y) - 1.55);
    c += vec3(0.10, 0.07, 0.03) * exp(-max(window, 0.0) * 1.6);
    paint(c, mix(vec3(0.42, 0.34, 0.20), vec3(0.20, 0.34, 0.46), ease(-1.4, 1.4, w.y)), window, px);
    paint(c, vec3(0.05, 0.03, 0.02), max(min(abs(w.x), abs(w.y)) - 0.09, window), px);
    paint(c, vec3(0.05, 0.03, 0.02), abs(window) - 0.11, px);
    // the spoon from the side: the vertex at x = 3.9, the bowl opening to the left
    float big = 7.0;
    vec2 v = vec2(3.9, 0.0), ctr = v - vec2(big, 0.0);
    float arc = max(abs(length(p - ctr) - big - 0.17) - 0.17, abs(p.y) - 4.3);
    arc = max(arc, -(p.x - ctr.x));
    float stem = line(p, vec2(3.05, -4.2), vec2(4.3, -11.0), 0.24);
    float steelD = smin(arc, stem, 0.35);
    paint(c, vec3(0.55, 0.58, 0.62) * (0.55 + 0.6 * sat(0.5 + p.y * 0.12) + 0.5 * exp(-pow((length(p - ctr) - big - 0.06) / 0.06, 2.0))), steelD, px);
    // the face that looks in, in profile
    vec2 f = (p - vec2(-3.3, 0.0)) / 1.12;
    float skull = sdEll(f - vec2(-0.55, 0.15), vec2(1.55, 2.35));
    float profile = smin(skull, line(f, vec2(0.75, 0.25), vec2(1.3, -0.5), 0.24), 0.25);
    vec3 skin = vec3(0.82, 0.43, 0.28) * (0.85 + 0.25 * sat(f.x + 0.5));
    paint(c, vec3(0.62, 0.07, 0.05), sdEll(f - vec2(-0.8, -3.9), vec2(2.0, 1.5)), px);
    paint(c, skin * 0.75, line(f, vec2(-0.55, -1.9), vec2(-0.65, -2.9), 0.55), px);
    paint(c, skin, profile, px);
    paint(c, vec3(0.16, 0.055, 0.02), max(sdEll(f - vec2(-0.7, 0.5), vec2(1.8, 2.3)), -sdEll(f - vec2(1.0, -0.65), vec2(1.55, 2.0))), px);
    paint(c, vec3(0.16, 0.055, 0.02), sdEll(f - vec2(-1.15, 0.2), vec2(0.75, 0.95)), px);
    paint(c, vec3(0.75, 0.04, 0.04), sdEll(f - vec2(-0.75, 0.75), vec2(0.28, 0.36)), px);
    paint(c, vec3(0.92), sdEll(f - vec2(0.55, 0.35), vec2(0.27, 0.22 * (1.0 - blink(t)))), px);
    paint(c, vec3(0.01), length(f - vec2(0.66, 0.35)) - 0.13 * (1.0 - blink(t)), px);
    paint(c, vec3(0.16, 0.055, 0.02), line(f, vec2(0.2, 0.8), vec2(0.85, 0.85), 0.09), px);
    paint(c, vec3(0.35, 0.02, 0.03), line(f, vec2(0.45, -1.15), vec2(0.95, -1.0), 0.09), px);
    // two rays, turned by the ball itself
    vec3 warm = vec3(1.0, 0.55, 0.10), cool = vec3(0.15, 0.85, 1.0);
    float grow = sat((t - 16.55) / 1.0), turn = sat((t - 17.55) / 1.5);
    vec2 cross_ = vec2(0.0);
    for (int i = 0; i < 2; i++) {
        float y = i == 0 ? 2.5 : -2.5;
        vec2 from = vec2(-2.05, y);
        vec2 hit = vec2(ctr.x + sqrt(big * big - y * y), y);
        vec2 n = normalize(ctr - hit);
        vec2 d = reflect(vec2(1.0, 0.0), n);
        vec2 to = hit + d * (4.6 / -d.x);
        cross_ = hit + d * (hit.y / -d.y);
        ray(c, p, from, hit, i == 0 ? warm : cool, grow, t, px);
        ray(c, p, hit, to, i == 0 ? warm : cool, turn, t, px);
        paint(c, i == 0 ? warm : cool, length(p - from) - 0.2, px);
    }
    float found = ease(18.5, 18.9, t);
    if (found > 0.0) {
        float pulse = 0.5 + 0.5 * sin(t * 5.0);
        c += vec3(1.0, 0.95, 0.8) * found * 0.5 * exp(-length(p - cross_) * 3.0);
        paint(c, vec3(1.4), abs(length(p - cross_) - 0.34 - 0.12 * pulse) - 0.05 + (1.0 - found), px);
    }
    // the two places to stand: an arrow that keeps its order before the crossing and loses it beyond
    float beyondK = ease(20.1, 20.6, t), beforeK = ease(21.8, 22.3, t);
    for (int i = 0; i < 2; i++) {
        float k = i == 0 ? beyondK : beforeK;
        if (k <= 0.0) continue;
        float x = i == 0 ? cross_.x - 1.75 : cross_.x + 1.6;
        // heights of the two rays at x, on their way out of the bowl
        float ya = 2.5, yb;
        vec2 hit = vec2(ctr.x + sqrt(big * big - ya * ya), ya);
        vec2 d = reflect(vec2(1.0, 0.0), normalize(ctr - hit));
        yb = hit.y + d.y * (x - hit.x) / d.x;
        float tail = -yb, head = yb;
        // the warm end is the head of the little figure: below the cool end beyond the crossing
        float top = head, bottom = tail;
        float dir = sign(top - bottom);
        float stemD = line(p, vec2(x, bottom), vec2(x, top - dir * 0.3), 0.11 * k);
        paint(c, vec3(1.2), stemD - 0.06, px);
        paint(c, vec3(0.06), stemD, px);
        paint(c, vec3(1.3), length(p - vec2(x, top)) - 0.40 * k, px);
        paint(c, warm, length(p - vec2(x, top)) - 0.32 * k, px);
        paint(c, cool, length(p - vec2(x, bottom)) - 0.22 * k, px);
        for (float side = -1.0; side < 2.0; side += 2.0)
            paint(c, vec3(1.2), line(p, vec2(x, mix(bottom, top, 0.55)), vec2(x + side * 0.42, mix(bottom, top, 0.82)), 0.06 * k), px);
    }
    return c;
}

// ---------------------------------------------------------------- the film

/** How near the fingertip is to the metal, in centimeters. */
float near(float t) {
    float z = mix(11.0, 6.2, ease(9.6, 11.0, t));
    z = mix(z, 2.8, ease(11.3, 12.5, t));
    z = mix(z, 1.45, ease(12.6, 13.4, t));
    z += 0.1 * sin(t * 3.0) * ease(13.4, 14.0, t);
    z = mix(z, 7.5, ease(14.4, 15.9, t));
    // for the invitation it comes back, and goes, and comes
    if (t > 23.0) z = mix(1.5, 6.4, 0.5 - 0.5 * cos(max(t - 24.6, 0.0) * 1.45));
    return z;
}

vec3 picture(vec2 uv, float t) {
    bool side = t >= 16.25 && t < 23.6;
    if (side) return sideView(uv, t);
    // the turn over and back: the spoon goes edge on, changes face, and opens again
    float over = 3.75, back = 7.35;
    bool dome = t >= over && t < back;
    float edgeOn = max(1.0 - sat(abs(t - over) / 0.28), 1.0 - sat(abs(t - back) / 0.28));
    float squeeze = 1.0 - 0.9 * edgeOn * edgeOn;
    gFinger = (t > 8.9 && t < 16.3) || t >= 23.6 ? 1.0 : 0.0;
    float up = t < 23.0 ? ease(8.9, 9.9, t) : 1.0;
    // low while it is far, so that its upside-down picture shows above it; then past the middle, so that the
    // upright one stands out above the finger itself, where it waggles the same way the finger does
    float past = t < 23.0 ? ease(11.5, 12.8, t) - ease(14.6, 15.7, t) : 1.0 - ease(24.8, 25.8, t) + ease(26.9, 27.9, t);
    vec2 tip = mix(vec2(-0.2, -0.75), vec2(-0.35, 1.05), past);
    tip.x += 0.22 * sin((t - 13.4) * 7.0) * ease(13.4, 13.7, t) * (1.0 - ease(14.4, 14.7, t));
    gTip = vec3(mix(vec2(7.0, -2.6), tip, up) + vec2(0.03 * sin(t * 2.1), 0.0), near(t));
    float dist = dome ? mix(7.6, 4.9, ease(4.0, 6.4, t)) : 22.0;
    // the camera comes a little closer as the film goes, never still
    float wide = 5.6 * (1.0 - 0.035 * sat(t / 3.5)) * (dome ? 1.0 : 1.0 - 0.03 * sin(t * 0.55));
    vec3 c = spoonView(uv + vec2(0.0, -0.085), t, dist, dome, wide, squeeze);
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float t = iTime;
    vec3 c = picture(uv, t);
    // the side view comes and goes through a flash of the metal
    float flash = max(1.0 - sat(abs(t - 16.25) / 0.22), 1.0 - sat(abs(t - 23.6) / 0.22));
    c = mix(c, vec3(1.1, 1.12, 1.15), flash * flash);
    c *= 1.0 - 0.28 * dot(uv * vec2(0.8, 0.55), uv * vec2(0.8, 0.55));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.18) / (1.0 + c * 0.32);
    c = pow(sat(1.0) * c, vec3(1.0 / 2.2));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
