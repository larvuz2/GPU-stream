// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V133: the plug of the sea. A beach seen from the land: sky above a horizon, and below it a ground plane
// found by one division per point, so sea and sand meet at a real distance. One number, how far the Moon has
// gone round, places the Moon and the water's edge: a quarter round from high water to low, and as much back.
// Figures are flat painted shapes standing on the ground at their own depths, their limbs bent by two-bone
// reach to the places their hands and feet take. Lengths are meters; the screen is one unit wide.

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
float fbm(vec2 p) {
    float a = 0.5, s = 0.0;
    for (int i = 0; i < 4; i++) { s += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return s;
}
mat2 rot(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float sdSeg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / max(dot(ba, ba), 1e-6)));
}
float limb(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(ra, rb, h);
}
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }
/** The joint between `a` and `b` of two bones of length `len` each, bent to the side `s`. */
vec2 joint(vec2 a, vec2 b, float len, float s) {
    vec2 d = b - a;
    float l = max(length(d), 1e-4);
    float h = sqrt(max(len * len - 0.25 * l * l, 0.0));
    return a + 0.5 * d + s * h * vec2(-d.y, d.x) / l;
}

const vec2 VP = vec2(0.0, 0.06);
const float F = 1.1, EYE = 1.55;
/** Where the plug sits: x across, z away. */
const vec2 PLUG = vec2(0.12, 3.7);
// high water stops a step on the sea's side of the plug
const float NEAR = 4.45;
const vec3 LINE = vec3(0.055, 0.025, 0.045);

const float POP = 3.0, BACK = 9.3, SAT = 10.5, SLEEP = 18.6;
/** The grandfather comes down at dusk, and gets up once she sleeps. */
const float DUSK = 10.9, RISE = 19.2, WRAP = 20.6;
/** The framing of this frame, which the Moon is placed against. */
vec3 gCam;

/** How far the Moon has gone since the pull, as a turn: 0 high water, pi/2 low, pi high again. */
float round_(float t) {
    float a = 1.5708 * ease(4.1, 7.1, t);
    a += 1.5708 * sat((t - 11.0) / 10.0);
    return a;
}
/** The distance of the water's edge; its line on the screen travels evenly between high and low water. */
float edge(float t) {
    float out_ = 0.5 - 0.5 * cos(2.0 * min(round_(t), 3.14159));
    float near_ = EYE * F / NEAR;
    return EYE * F / mix(near_, 0.015, out_);
}
vec2 screen(vec3 p) { return VP + vec2(p.x, p.y - EYE) * F / p.z; }
/**
 * Where the Moon stands on the screen: left at high water, past the middle at low, far right at high water again.
 * It is placed against the frame, not the beach, so that no framing carries it into the strip the app covers,
 * and it is lifted only as far as a close view's horizon needs.
 */
vec2 moonAt(float t) {
    float a = round_(t) / 1.5708;
    float x = a < 1.0 ? mix(-0.32, 0.01, a) : mix(0.01, 0.27, a - 1.0);
    float y = 0.375 + 0.035 * sin(1.5708 * a);
    return vec2(x, max(y, (VP.y - gCam.y) * gCam.z + 0.085));
}
/** 0 gold afternoon, 1 sunset, 2 night. */
float hour(float t) { return ease(10.0, 14.0, t) + ease(14.5, 18.0, t); }
vec3 bySun(float t, vec3 day, vec3 dusk, vec3 night) {
    float h = hour(t);
    return h < 1.0 ? mix(day, dusk, h) : mix(dusk, night, h - 1.0);
}
/** The light that falls on things standing on the sand. */
vec3 tint(float t) { return bySun(t, vec3(1.08, 0.98, 0.86), vec3(1.0, 0.64, 0.55), vec3(0.66, 0.80, 1.12)); }

vec3 sky(vec2 uv, float t) {
    float h = sat((uv.y - VP.y) / 0.75);
    vec3 low = bySun(t, vec3(1.0, 0.66, 0.38), vec3(1.0, 0.33, 0.18), vec3(0.045, 0.095, 0.21));
    vec3 high = bySun(t, vec3(0.20, 0.45, 0.72), vec3(0.16, 0.12, 0.38), vec3(0.008, 0.014, 0.055));
    vec3 c = mix(low, high, pow(h, 0.65));
    // long flat clouds, lit from under
    float cl = smoothstep(0.52, 0.78, fbm(vec2(uv.x * 3.0 + t * 0.012, uv.y * 17.0))) * smoothstep(0.02, 0.10, uv.y - VP.y) * (1.0 - smoothstep(0.20, 0.42, uv.y - VP.y));
    c = mix(c, bySun(t, vec3(1.0, 0.86, 0.72), vec3(1.0, 0.52, 0.36), vec3(0.07, 0.10, 0.20)), cl * 0.75);
    // stars at night
    vec2 g = uv * 34.0;
    vec2 f = fract(g) - 0.5 - 0.6 * (vec2(hash(floor(g) + 3.0), hash(floor(g) + 7.0)) - 0.5);
    c += step(0.72, hash(floor(g))) * exp(-dot(f, f) * 130.0) * sat(hour(t) - 1.2) * h * (0.7 + 0.3 * sin(t * 3.0 + hash(floor(g)) * 30.0));
    return c;
}

/** The Moon a few days before full, its lit side to the right; `uv` and `soft` are in screen units. */
void moon(inout vec3 c, vec2 uv, float soft, float t) {
    vec2 q = uv - moonAt(t);
    float night = sat(hour(t) - 0.8);
    float r = 0.060;
    c += mix(vec3(0.35, 0.25, 0.12), vec3(0.55, 0.65, 0.95) * 1.2, night) * (0.22 * exp(-length(q) / 0.085));
    float disc = length(q) - r;
    float dark = sdEll(q - vec2(-0.035, 0.005), vec2(0.052, 0.069));
    float lit = max(disc, -dark);
    vec3 ink = mix(vec3(1.08, 1.03, 0.90), vec3(1.14, 1.10, 0.95), night);
    ink *= 0.90 + 0.16 * fbm(q * 70.0);
    paint(c, mix(c, ink, 0.35), disc, soft);
    paint(c, ink, lit, soft);
}

/** A boat at its place: it floats while the water is beyond the edge, and lies over on the sand when not. */
void boat(inout vec3 c, vec2 uv, float soft, float t, vec3 at, float lean, vec3 ink) {
    float wet = ease(-0.6, 0.6, at.z - edge(t));
    float s = F / at.z;
    float bob = wet * 0.06 * sin(t * 2.1 + at.x * 3.0);
    vec2 p = (uv - screen(vec3(at.x, bob, at.z))) / s;
    if (abs(p.x) > 2.0 || p.y > 3.0 || p.y < -0.5) return;
    float px = soft / s;
    float sh = sdEll(p - vec2(0.15, 0.0), vec2(1.15, 0.12));
    c *= 1.0 - 0.35 * sat(1.0 - sh / 0.1) * (1.0 - wet * 0.5);
    p = rot(-mix(lean, 0.04 * sin(t * 1.6 + at.x), wet)) * (p - vec2(0.0, 0.05)) + vec2(0.0, 0.05);
    float hull = max(sdEll(p - vec2(0.0, 0.42), vec2(1.05, 0.44)), p.y - 0.42);
    paint(c, LINE, hull - 0.03, px);
    paint(c, ink * tint(t), hull, px);
    paint(c, vec3(0.92, 0.88, 0.78) * tint(t), max(hull, abs(p.y - 0.33) - 0.045), px);
    paint(c, LINE, sdSeg(p, vec2(0.0, 0.40), vec2(0.0, 2.3)) - 0.028, px);
    float sail = max(max(-p.x + 0.07, 0.62 - p.y), dot(p - vec2(0.07, 2.2), normalize(vec2(1.5, 0.75))));
    paint(c, LINE, sail - 0.025, px);
    paint(c, vec3(0.88, 0.82, 0.70) * tint(t), sail, px);
}

/** Sea and sand under the horizon. */
vec3 ground(vec2 uv, float soft, float t) {
    float z = EYE * F / max(VP.y - uv.y, 0.0015);
    float x = uv.x * z / F;
    float ze = edge(t) + (noise(vec2(x * 1.7, t * 0.7)) - 0.5) * 0.35 + 0.10 * sin(t * 1.9 + x * 2.0);
    float px = soft * z / F;
    float hz = sat(z / 60.0);
    // sand, ribbed by the water, dark and glossy where it has lately been covered
    float rib = sin(z * 11.0 + 3.0 * fbm(vec2(x * 1.3, z * 0.9)) * 3.0);
    float fade = sat(1.0 - z / 16.0);
    vec3 sand = vec3(0.78, 0.53, 0.29) * (1.0 + 0.09 * rib * fade + 0.14 * (fbm(vec2(x * 6.0, z * 6.0)) - 0.5) * fade);
    float wet = ease(NEAR - 0.45, NEAR - 0.1, z);
    sand = mix(sand, sand * vec3(0.55, 0.52, 0.55), wet) * tint(t);
    // wet sand holds the sky
    vec3 mirror = sky(vec2(uv.x, 2.0 * VP.y - uv.y + 0.004 * rib), t);
    float pool = smoothstep(0.54, 0.62, fbm(vec2(x * 0.9, z * 0.55) + 3.0));
    sand = mix(sand, mirror, wet * (0.18 + 0.55 * pool));
    // small things on the dry sand
    vec2 g = vec2(x, z) * 5.0;
    vec2 f = fract(g) - 0.5;
    if (hash(floor(g)) > 0.93 && z < 9.0) sand = mix(sand, vec3(0.95, 0.85, 0.72) * tint(t), sat(0.5 - (length(f * vec2(1.0, 1.4)) - 0.13) / (px * 5.0)));
    // water
    vec3 sea = mix(bySun(t, vec3(0.02, 0.40, 0.45), vec3(0.14, 0.17, 0.33), vec3(0.012, 0.055, 0.12)), mirror, 0.25 + 0.55 * hz);
    float wave = noise(vec2(x * 2.2 + t * 0.5, z * 3.5 - t * 0.9)) + noise(vec2(x * 5.0 - t * 0.7, z * 8.0));
    sea *= 0.82 + 0.20 * wave;
    float deep = sat((z - ze) / 1.6);
    // shallow water lets the sand through
    sea = mix(mix(sand, sea, 0.45), sea, deep);
    // the drain: rings of foam wound into the hole
    vec2 d = vec2(x, z) - PLUG;
    float r = length(d);
    float drain = ease(POP, POP + 0.3, t) * (1.0 - ease(5.8, 6.8, t));
    if (drain > 0.0) {
        float a = atan(d.y, d.x + 1e-5);
        float arm = smoothstep(0.45, 0.95, sin(a * 3.0 - 7.0 * log(r + 0.08) + t * 11.0));
        sea = mix(sea, vec3(0.92, 0.95, 0.93) * tint(t), arm * drain * sat(1.0 - r / 1.7) * sat(r * 4.0 - 0.6));
    }
    float cover = sat(0.5 + (z - ze) / max(px * 3.0, 0.04));
    // the first water stays round the hole until it has run down it
    float left = drain * sat((1.3 * ease(POP, POP + 0.4, t) * (1.0 - ease(5.2, 6.6, t)) - r) * 3.0);
    cover = max(cover, left);
    vec3 c = mix(sand, sea, cover);
    float foam = exp(-abs(z - ze) / (0.035 + px)) * (0.55 + 0.6 * noise(vec2(x * 14.0, t * 2.0)));
    c = mix(c, vec3(0.97, 0.96, 0.90) * tint(t), sat(foam));
    // the Moon's road on the water and on the wet sand
    float mx = moonAt(t).x / gCam.z + gCam.x;
    float road = exp(-abs(uv.x - mx) / (0.025 + 0.22 * (VP.y - uv.y)));
    float glint = smoothstep(0.55, 0.85, noise(vec2(x * 7.0, z * 9.0 - t * 2.4)) * 0.6 + noise(vec2(uv.x * 90.0, uv.y * 420.0 + t * 3.0)) * 0.5);
    c += vec3(0.80, 0.86, 1.0) * road * glint * sat(hour(t) - 0.7) * max(cover, wet * 0.3) * 0.95;
    return mix(c, sky(vec2(uv.x, VP.y), t), sat((z - 30.0) / 500.0));
}

// ---------------------------------------------------------------- figures

#define PART(ink, dist) { float dd = dist; float e = sat(0.5 - (dd - 0.014) / soft); c = mix(c, LINE, e); paint(c, (ink) * lit * (1.06 - 0.22 * sat(p.x * 0.8 + 0.3)), dd, soft); a = max(a, e); }

/** A bead chain from `a` to `b` that sags by `sag`. */
void chain(inout vec4 fig, vec2 p, float soft, vec2 a, vec2 b, float sag, vec3 lit) {
    float best = 1e3;
    for (int i = 0; i <= 16; i++) {
        float u = float(i) / 16.0;
        vec2 at = mix(a, b, u) - vec2(0.0, sag * 4.0 * u * (1.0 - u));
        at.y = max(at.y, 0.015);
        best = min(best, length(p - at) - 0.019);
    }
    float e = sat(0.5 - (best - 0.009) / soft);
    fig.rgb = mix(fig.rgb, LINE, e);
    paint(fig.rgb, vec3(0.88, 0.90, 0.92) * lit, best, soft);
    fig.a = max(fig.a, e);
}

/** The plug lying in its hole: a wide rubber disc with a pale rim and a ring on top. */
void stopper(inout vec4 fig, vec2 p, float soft, float ring, vec3 lit) {
    float side = max(sdEll(p - vec2(0.0, 0.03), vec2(0.33, 0.095)), -1.0);
    float top = sdEll(p - vec2(0.0, 0.085), vec2(0.33, 0.095));
    float body = min(min(side, top), max(abs(p.x) - 0.33, abs(p.y - 0.057) - 0.028));
    float e = sat(0.5 - (body - 0.016) / soft);
    fig.rgb = mix(fig.rgb, LINE, e);
    fig.a = max(fig.a, e);
    paint(fig.rgb, vec3(0.07, 0.07, 0.10) * lit, body, soft);
    paint(fig.rgb, vec3(0.62, 0.66, 0.72) * lit, top, soft);
    paint(fig.rgb, vec3(0.13, 0.14, 0.19) * lit, sdEll(p - vec2(0.0, 0.088), vec2(0.265, 0.070)), soft);
    paint(fig.rgb, vec3(0.90, 0.92, 0.95) * lit, abs(sdEll(p - vec2(0.0, 0.10), vec2(0.075, 0.030))) - 0.014 * ring, soft);
}

/** The plug held up, seen from below: round, the rubber rim, the ribs, and the ring. */
void stopperUp(inout vec4 fig, vec2 p, float soft, vec3 lit) {
    float r = length(p);
    float e = sat(0.5 - (r - 0.31) / soft);
    fig.rgb = mix(fig.rgb, LINE, e);
    fig.a = max(fig.a, e);
    paint(fig.rgb, vec3(0.62, 0.66, 0.72) * lit, r - 0.292, soft);
    paint(fig.rgb, vec3(0.09, 0.09, 0.13) * lit, r - 0.238, soft);
    paint(fig.rgb, vec3(0.22, 0.23, 0.30) * lit, abs(r - 0.17) - 0.014, soft);
    paint(fig.rgb, vec3(0.45, 0.50, 0.62) * lit, max(abs(r - 0.205) - 0.012, -p.y + p.x - 0.04), soft);
    paint(fig.rgb, vec3(0.90, 0.92, 0.95) * lit, abs(r - 0.070) - 0.020, soft);
}

struct Pose { vec2 hip, chest, head, handA, handB, footA, footB; };
Pose blend(Pose a, Pose b, float k) {
    return Pose(mix(a.hip, b.hip, k), mix(a.chest, b.chest, k), mix(a.head, b.head, k), mix(a.handA, b.handA, k),
                mix(a.handB, b.handB, k), mix(a.footA, b.footA, k), mix(a.footB, b.footB, k));
}

/** Where her joints are, in meters from the plug. */
Pose girl(float t) {
    Pose tug = Pose(vec2(-0.66, 0.36), vec2(-0.74, 0.62), vec2(-0.77, 0.95), vec2(-0.40, 0.52), vec2(-0.43, 0.45), vec2(-0.34, 0.03), vec2(-0.56, 0.03));
    // she throws her weight back, twice
    float heave = 0.5 * ease(0.5, 1.0, t) * (1.0 - ease(1.3, 1.6, t)) + ease(2.0, 2.85, t);
    tug.head += vec2(-0.13, -0.05) * heave;
    tug.chest += vec2(-0.09, -0.04) * heave;
    tug.hip += vec2(-0.06, -0.04) * heave;
    Pose held = Pose(vec2(-0.55, 0.57), vec2(-0.52, 0.87), vec2(-0.50, 1.22), vec2(-0.14, 1.06), vec2(-0.20, 0.80), vec2(-0.42, 0.03), vec2(-0.68, 0.03));
    Pose shove = Pose(vec2(-0.46, 0.34), vec2(-0.28, 0.56), vec2(-0.20, 0.86), vec2(-0.02, 0.22), vec2(-0.10, 0.20), vec2(-0.36, 0.03), vec2(-0.62, 0.03));
    Pose seat = Pose(vec2(-0.04, 0.20), vec2(-0.08, 0.49), vec2(-0.07, 0.82), vec2(0.20, 0.45), vec2(0.15, 0.40), vec2(0.46, 0.04), vec2(0.34, 0.03));
    Pose doze = Pose(vec2(-0.04, 0.20), vec2(0.00, 0.46), vec2(0.12, 0.72), vec2(0.36, 0.34), vec2(0.30, 0.31), vec2(0.46, 0.04), vec2(0.34, 0.03));
    // flung back as it comes free
    Pose flung = held;
    flung.head += vec2(-0.22, -0.14); flung.chest += vec2(-0.16, -0.09); flung.handA += vec2(-0.25, 0.28);
    Pose p = blend(tug, flung, ease(POP, POP + 0.18, t));
    p = blend(p, held, ease(POP + 0.3, POP + 0.8, t));
    p = blend(p, shove, ease(BACK, BACK + 0.45, t));
    p = blend(p, seat, ease(SAT - 0.45, SAT, t));
    p = blend(p, doze, ease(SLEEP, SLEEP + 1.2, t));
    // bites
    float bite = 0.0;
    for (float k = 0.0; k < 3.0; k++) bite += ease(12.0 + k * 1.4, 12.3 + k * 1.4, t) * (1.0 - ease(12.6 + k * 1.4, 12.9 + k * 1.4, t));
    p.handA += vec2(-0.13, 0.15) * bite;
    p.handB += vec2(-0.12, 0.15) * bite;
    p.head += vec2(0.02, -0.03) * bite;
    float tired = ease(17.1, 17.6, t) * (1.0 - ease(18.1, 18.6, t));
    p.handA = mix(p.handA, p.head + vec2(0.13, -0.14), tired);
    p.head += vec2(-0.03, 0.03) * tired;
    // breathing
    float br = 0.008 * sin(t * 2.6);
    p.chest.y += br; p.head.y += br * 1.5;
    return p;
}

vec4 her(vec2 p, float soft, float t, vec3 lit) {
    Pose j = girl(t);
    vec3 c = vec3(0.0);
    float a = 0.0;
    vec3 skin = vec3(0.86, 0.52, 0.34), suit = vec3(0.86, 0.08, 0.06), hair = vec3(0.11, 0.045, 0.03);
    // the far leg and arm
    for (int side = 1; side >= 0; side--) {
        vec2 foot = side == 1 ? j.footB : j.footA;
        vec2 hand = side == 1 ? j.handB : j.handA;
        float dim = side == 1 ? 0.72 : 1.0;
        vec2 hip = j.hip + vec2(side == 1 ? -0.05 : 0.05, -0.02);
        vec2 knee = joint(hip, foot, 0.29, 1.0);
        vec2 sh = j.chest + vec2(side == 1 ? -0.07 : 0.06, 0.05);
        vec2 elbow = joint(sh, hand, 0.22, -1.0);
        if (side == 1) {
            PART(skin * dim, min(limb(p, hip, knee, 0.075, 0.052), limb(p, knee, foot, 0.052, 0.036)));
            PART(skin * dim, limb(p, foot, foot + vec2(0.10, -0.005), 0.042, 0.034));
            PART(skin * dim, min(limb(p, sh, elbow, 0.048, 0.038), min(limb(p, elbow, hand, 0.038, 0.030), length(p - hand) - 0.045)));
        } else {
            // the suit, then the near limbs over it
            PART(suit, min(limb(p, j.hip, j.chest + vec2(0.0, 0.04), 0.135, 0.105), sdEll(p - j.hip, vec2(0.15, 0.12))));
            paint(c, vec3(0.97, 0.86, 0.62) * lit, max(limb(p, j.hip, j.chest + vec2(0.0, 0.04), 0.135, 0.105), abs(dot(p - mix(j.hip, j.chest, 0.55), normalize(j.chest - j.hip))) - 0.028), soft);
            PART(skin, min(limb(p, hip, knee, 0.078, 0.052), limb(p, knee, foot, 0.052, 0.036)));
            PART(skin, limb(p, foot, foot + vec2(0.11, -0.005), 0.044, 0.036));
        }
    }
    // head, turned three quarters to the right
    vec2 q = p - j.head;
    float nod = 0.0;
    // she looks out after her sea, then down at the plug under her
    nod += 0.12 * ease(5.6, 6.2, t) * (1.0 - ease(8.3, 8.8, t)) - 0.20 * ease(8.6, 9.0, t) * (1.0 - ease(10.4, 11.0, t));
    nod += 0.10 * ease(6.9, 7.0, t) * (1.0 - ease(7.5, 7.6, t)) - 0.07 * ease(7.6, 7.7, t) * (1.0 - ease(8.3, 8.4, t));
    nod -= 0.45 * ease(SLEEP, SLEEP + 1.2, t);
    q = rot(-nod) * q;
    // once, over her shoulder, at the sea coming back: the head turns round and back
    float back = ease(15.6, 15.8, t) * (1.0 - ease(16.7, 16.9, t));
    float face = 1.0 - 2.0 * back;
    q.x /= (face < 0.0 ? -1.0 : 1.0) * max(abs(face), 0.75);
    PART(skin, limb(p, j.chest + vec2(0.0, 0.06), j.head - vec2(0.0, 0.10), 0.052, 0.050));
    float swing = 0.025 * sin(t * 3.1);
    PART(hair, min(sdEll(q - vec2(-0.205, 0.075 + swing), vec2(0.085, 0.075)), sdEll(q - vec2(0.02, 0.225 - swing * 0.5), vec2(0.082, 0.070))));
    PART(skin, sdEll(q, vec2(0.165, 0.170)));
    PART(hair, max(sdEll(q - vec2(-0.02, 0.018), vec2(0.188, 0.188)), -sdEll(q - vec2(0.085, -0.075), vec2(0.180, 0.172))));
    PART(skin, sdEll(q - vec2(-0.075, -0.030), vec2(0.028, 0.038)));
    paint(c, vec3(1.0, 0.75, 0.15) * lit, min(length(q - vec2(-0.172, 0.052)), length(q - vec2(-0.012, 0.175))) - 0.026, soft);
    float fright = ease(5.6, 6.0, t) * (1.0 - ease(SAT, SAT + 0.8, t));
    float shut = ease(SLEEP + 0.2, SLEEP + 0.9, t);
    shut = max(shut, ease(1.9, 2.1, t) * (1.0 - ease(POP, POP + 0.1, t)));
    shut = max(shut, 1.0 - sat(abs(t - 13.6) / 0.12));
    // did anybody see that: a look one way, then the other
    float peek = -ease(6.9, 7.0, t) * (1.0 - ease(7.5, 7.6, t)) + ease(7.6, 7.7, t) * (1.0 - ease(8.3, 8.4, t));
    // and, when the day is done, a yawn
    float yawn = ease(17.1, 17.6, t) * (1.0 - ease(18.1, 18.6, t));
    shut = max(shut, step(0.5, yawn));
    for (float k = 0.0; k < 2.0; k++) {
        vec2 eye = q - vec2(k < 0.5 ? 0.035 : 0.128, -0.008);
        if (shut > 0.5) paint(c, LINE, max(abs(length(eye - vec2(0.0, 0.025)) - 0.032) - 0.008, eye.y - 0.008), soft);
        else {
            paint(c, LINE, sdEll(eye, vec2(0.030, 0.036 + 0.008 * fright)) - 0.006, soft);
            paint(c, vec3(1.0, 0.98, 0.92) * min(lit, vec3(1.0)), sdEll(eye, vec2(0.030, 0.036 + 0.008 * fright)), soft);
            paint(c, LINE, length(eye - vec2(0.008 * (1.0 - abs(peek)) + 0.015 * peek, -0.004)) - 0.019, soft);
            paint(c, vec3(1.0), length(eye - vec2(0.001 + 0.014 * peek, 0.007)) - 0.0065, soft);
        }
        float lift = 0.030 * fright;
        paint(c, LINE, sdSeg(eye, vec2(-0.028, 0.058 + lift * (k < 0.5 ? 0.3 : 1.0)), vec2(0.028, 0.058 + lift * (k < 0.5 ? 1.0 : 0.3))) - 0.008, soft);
    }
    paint(c, skin * lit * 0.8, length(q - vec2(0.105, -0.050)) - 0.017, soft);
    float grit = ease(0.4, 0.6, t) * (1.0 - ease(POP, POP + 0.05, t));
    float open = max(ease(POP, POP + 0.1, t) * (1.0 - ease(4.0, 4.4, t)), ease(5.8, 6.1, t) * (1.0 - ease(8.8, 9.2, t)));
    if (yawn > 0.05) paint(c, vec3(0.30, 0.02, 0.03), sdEll(q - vec2(0.080, -0.103), vec2(0.022 + 0.018 * yawn, 0.012 + 0.040 * yawn)), soft);
    else if (open > 0.5) paint(c, vec3(0.30, 0.02, 0.03), sdEll(q - vec2(0.080, -0.100), vec2(0.030, 0.038)), soft);
    else if (grit > 0.5) {
        float m = sdBox(q - vec2(0.080, -0.098), vec2(0.045, 0.020), 0.012);
        paint(c, LINE, m - 0.009, soft);
        paint(c, vec3(0.97, 0.93, 0.86) * min(lit, vec3(1.0)), max(m, -abs(q.y + 0.098) + 0.004), soft);
    } else {
        // a small smile after the pull, a flat line while she guards
        float curve = mix(3.5, -1.0, fright) * (1.0 - shut * 0.6);
        vec2 m = q - vec2(0.080, -0.095);
        paint(c, LINE, max(abs(m.y - curve * m.x * m.x) - 0.008, abs(m.x) - 0.038), soft);
    }
    paint(c, mix(c, vec3(0.95, 0.20, 0.15) * lit, 0.45), sdEll(q - vec2(0.000, -0.072), vec2(0.035, 0.022)), soft + 0.035);
    // the near arm, over everything
    vec2 sh = j.chest + vec2(0.04, 0.04);
    vec2 elbow = joint(sh, j.handA, 0.22, -1.0);
    PART(skin, min(limb(p, sh, elbow, 0.052, 0.040), limb(p, elbow, j.handA, 0.040, 0.032)));
    PART(skin, min(length(p - j.handA) - 0.050, limb(p, j.handA, j.handA + vec2(0.045, 0.030), 0.022, 0.017)));
    // the sandwich, smaller by each bite
    float held = ease(11.2, 11.6, t) * (1.0 - ease(16.4, 16.6, t));
    if (held > 0.5) {
        float eaten = ease(12.3, 12.5, t) + ease(13.7, 13.9, t) + ease(15.1, 15.3, t);
        vec2 s = rot(0.25) * (p - j.handA - vec2(0.02, 0.055));
        float tri = max(max(-s.y - 0.055, dot(vec2(abs(s.x), s.y), normalize(vec2(1.0, 0.8))) - 0.075), -(length(s - vec2(-0.05, 0.09)) - 0.045 * eaten));
        if (eaten < 2.9) {
            PART(vec3(0.98, 0.78, 0.42), tri);
            paint(c, vec3(0.30, 0.55, 0.14) * lit, max(tri, abs(s.y + 0.010) - 0.014), soft);
        }
    }
    return vec4(c, a);
}

/** The grandfather and his blanket, in meters from the sand under him; `p.x` grows toward her. */
vec4 elder(vec2 p, float soft, float t, vec3 lit) {
    vec3 c = vec3(0.0);
    float a = 0.0;
    float walk = (1.0 - ease(12.3, 12.6, t)) + ease(RISE + 0.3, RISE + 0.5, t) * (1.0 - ease(20.0, 20.3, t));
    float sit = ease(12.4, 13.2, t) * (1.0 - ease(RISE, RISE + 0.6, t));
    float bend = ease(20.1, 20.6, t) * (1.0 - ease(20.9, 21.3, t));
    float down = ease(21.2, 21.6, t) * (1.0 - ease(22.1, 22.5, t));
    float up = ease(22.2, 22.8, t);
    float st = sin(t * 6.0) * walk;
    vec2 hip = mix(vec2(0.0, 0.72), vec2(-0.04, 0.20), sit);
    vec2 chest = hip + vec2(0.08 + 0.30 * bend, 0.46 - 0.15 * bend);
    float busy = sit * sin(t * 2.3);
    vec2 head = chest + vec2(0.10 + 0.14 * bend - 0.04 * up, 0.28 - 0.10 * bend - 0.015 * busy);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 foot = mix(vec2(0.20 * st * k + 0.07 * k, 0.04), vec2(0.45 + 0.07 * k, 0.05), sit);
        vec2 knee = joint(hip, foot, 0.36, 1.0);
        PART(vec3(0.16, 0.20, 0.32), min(limb(p, hip, knee, 0.095, 0.070), limb(p, knee, foot, 0.070, 0.052)));
        PART(vec3(0.20, 0.09, 0.05), limb(p, foot, foot + vec2(0.13, 0.0), 0.055, 0.045));
    }
    PART(vec3(0.82, 0.52, 0.09), limb(p, hip, chest, 0.175, 0.185));
    paint(c, LINE, max(abs(p.x - mix(hip.x, chest.x, sat((p.y - hip.y) / 0.46)) - 0.10) - 0.008, abs(p.y - hip.y - 0.23) - 0.22), soft);
    vec2 q = rot(-(0.62 * up - 0.48 * down - 0.12 * bend)) * (p - head);
    vec3 skin = vec3(0.80, 0.50, 0.36), white = vec3(0.90, 0.90, 0.92);
    PART(skin, limb(p, chest + vec2(0.04, 0.08), head - vec2(0.02, 0.09), 0.055, 0.052));
    PART(skin, sdEll(q, vec2(0.140, 0.165)));
    PART(white, max(sdEll(q - vec2(-0.03, -0.005), vec2(0.158, 0.165)), -sdEll(q - vec2(0.055, 0.03), vec2(0.165, 0.175))));
    PART(skin, sdEll(q - vec2(-0.060, -0.015), vec2(0.030, 0.042)));
    PART(skin, limb(q, vec2(0.130, -0.002), vec2(0.172, -0.032), 0.020, 0.028));
    // the smile is all he says: the eye creases shut, the brow lifts, the cheek rises
    float smile = ease(22.8, 23.2, t);
    vec2 eye = q - vec2(0.055, 0.022);
    if (smile < 0.5) {
        paint(c, white * min(lit, vec3(1.0)) * 1.2, sdEll(eye, vec2(0.030, 0.026)), soft);
        paint(c, LINE, length(eye - vec2(0.010, 0.0)) - 0.016, soft);
    } else paint(c, LINE, max(abs(length(eye + vec2(0.0, 0.024)) - 0.040) - 0.011, -eye.y - 0.006), soft);
    vec2 brow = q - vec2(0.0, 0.016 * smile);
    paint(c, white * lit, min(sdSeg(brow, vec2(0.012, 0.072), vec2(0.060, 0.092)), sdSeg(brow, vec2(0.060, 0.092), vec2(0.108, 0.078))) - 0.013, soft);
    PART(white, min(limb(q, vec2(0.125, -0.062), vec2(0.055, -0.080 + 0.012 * smile), 0.022, 0.010), limb(q, vec2(0.125, -0.062), vec2(0.180, -0.076 + 0.012 * smile), 0.022, 0.010)));
    vec2 m = q - vec2(0.078, -0.122);
    paint(c, LINE, max(abs(m.y - 9.0 * m.x * m.x * smile) - 0.009, abs(m.x) - 0.048), soft);
    paint(c, mix(c, vec3(1.0, 0.18, 0.14) * lit, 0.4 + 0.35 * smile), sdEll(q - vec2(0.045, -0.040 + 0.012 * smile), vec2(0.040, 0.026)), soft + 0.03);
    // the blanket in his lap, then over his arm, until it is round her
    vec2 sh = chest + vec2(0.02, 0.05);
    vec2 hand = mix(vec2(0.42, 0.85), vec2(0.34, 0.40 + 0.07 * sin(t * 2.3)), sit);
    hand = mix(hand, vec2(0.82, 0.62), bend);
    hand = mix(hand, vec2(0.16, 0.66), ease(20.9, 21.3, t));
    vec2 elbow = joint(sh, hand, 0.29, -1.0);
    PART(vec3(0.72, 0.43, 0.07), min(limb(p, sh, elbow, 0.078, 0.058), limb(p, elbow, hand, 0.058, 0.044)));
    if (t < WRAP + 0.05) {
        vec2 b = p - hand - mix(vec2(0.03, -0.11), vec2(0.04, -0.09), sit);
        float d = sdBox(b, mix(vec2(0.14, 0.17), vec2(0.22, 0.11 + 0.03 * sin(t * 2.3)), sit), 0.07);
        PART(vec3(0.13, 0.40, 0.24), d);
        paint(c, vec3(0.90, 0.80, 0.50) * lit, max(d, min(abs(b.x - 0.02), abs(b.y + 0.03)) - 0.014), soft);
    }
    PART(skin, length(p - hand) - 0.055);
    return vec4(c, a);
}

/** The blanket once it is round her shoulders, falling behind her to the plug. */
void wrap(inout vec4 fig, vec2 p, float soft, float t, vec3 lit) {
    float on = ease(WRAP - 0.15, WRAP + 0.15, t);
    if (on <= 0.0) return;
    Pose j = girl(t);
    vec2 top = j.chest + vec2(-0.02, 0.13);
    vec2 low = vec2(j.hip.x - 0.06, 0.13);
    float d = limb(p, top, low, 0.11, 0.23);
    d = max(d, 0.09 - p.y);
    float e = sat(0.5 - (d - 0.014) / soft);
    vec3 ink = vec3(0.13, 0.40, 0.24);
    float check = max(1.0 - sat(abs(fract(p.x * 7.0 + p.y * 1.5) - 0.5) * 9.0 - 0.6), 1.0 - sat(abs(fract(p.y * 7.0 - p.x * 1.5) - 0.5) * 9.0 - 0.6));
    ink = mix(ink, vec3(0.90, 0.80, 0.50), check * 0.8);
    // over her back, behind the head and the arms
    float front = sat((p.x - mix(j.hip.x, j.chest.x, sat((p.y - 0.2) * 3.0)) - 0.045) / 0.02);
    float face = sat(0.5 - (length(p - j.head) - 0.20) / soft);
    float k = on * (1.0 - front) * (1.0 - face);
    fig.rgb = mix(fig.rgb, LINE, e * k);
    fig.rgb = mix(fig.rgb, ink * lit, sat(0.5 - d / soft) * k);
    fig.a = max(fig.a, e * k);
}

/** A crab that walks sideways past her feet, stops, looks, and goes on. */
void crab(inout vec3 c, vec2 uv, float soft, float t) {
    if (t < 13.0 || t > 19.5) return;
    float go = ease(13.0, 15.2, t) * 0.55 + ease(16.4, 19.5, t) * 0.45;
    vec3 at = vec3(mix(1.45, -1.5, go), 0.0, 3.05);
    float s = F / at.z;
    vec2 p = (uv - screen(at)) / s;
    if (abs(p.x) > 0.4 || p.y > 0.4 || p.y < -0.1) return;
    float px = soft / s;
    float run = ease(13.0, 13.3, t) * (1.0 - ease(15.0, 15.2, t)) + ease(16.4, 16.6, t);
    vec3 ink = vec3(0.90, 0.30, 0.08) * tint(t);
    float d = sdEll(p - vec2(0.0, 0.085), vec2(0.13, 0.075));
    for (float k = -1.0; k < 2.0; k += 2.0) {
        for (float i = 0.0; i < 3.0; i++) {
            float w = 0.025 * sin(t * 16.0 + i * 2.0 + k) * run;
            vec2 hip = vec2(k * (0.07 + 0.02 * i), 0.07);
            vec2 knee = vec2(k * (0.17 + 0.035 * i) + w, 0.11 - 0.015 * i);
            d = min(d, min(sdSeg(p, hip, knee), sdSeg(p, knee, vec2(k * (0.20 + 0.045 * i) + w, 0.01))) - 0.012);
        }
        vec2 claw = vec2(k * 0.15, 0.19 + 0.02 * sin(t * 4.0 + k));
        d = min(d, min(sdSeg(p, vec2(k * 0.09, 0.11), claw) - 0.016, max(length(p - claw) - 0.048, -sdSeg(p, claw, claw + vec2(k * 0.02, 0.07)) + 0.012)));
        d = min(d, sdSeg(p, vec2(k * 0.035, 0.12), vec2(k * 0.045, 0.21)) - 0.011);
    }
    paint(c, LINE, d - 0.014, px);
    paint(c, ink, d, px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        paint(c, vec3(0.97), length(p - vec2(k * 0.045, 0.22)) - 0.026, px);
        paint(c, LINE, length(p - vec2(k * 0.045 + 0.008, 0.224)) - 0.013, px);
    }
}

/** A fish left behind, flapping on the bare sand. */
void fish(inout vec3 c, vec2 uv, float soft, float t) {
    float grown = ease(4.55, 5.8, edge(t));
    if (t > 11.0 || grown <= 0.0) return;
    // it flaps off down the sand, out of the picture, while she settles
    vec3 at = vec3(0.90 + 2.0 * ease(9.3, 11.0, t), 0.0, 4.6);
    float s = F / at.z * 1.6 * grown;
    float flap = max(sin(t * 5.2), 0.0);
    vec2 p = (uv - screen(at)) / s - vec2(0.0, 0.09 + 0.10 * flap * flap);
    if (abs(p.x) > 0.5 || abs(p.y) > 0.5) return;
    float px = soft / s;
    p = rot(0.45 * sin(t * 10.4) * sat(flap * 3.0)) * p;
    float body = sdEll(p, vec2(0.17, 0.085));
    vec2 q = p - vec2(-0.20, 0.0);
    float tail = max(abs(q.y) + q.x * 0.8 - 0.035, abs(q.x) - 0.065);
    float d = min(body, tail);
    paint(c, LINE, d - 0.014, px);
    paint(c, vec3(0.62, 0.74, 0.82) * tint(t), d, px);
    paint(c, vec3(0.20, 0.36, 0.55) * tint(t), max(body, -p.y + 0.015), px);
    paint(c, vec3(0.97), length(p - vec2(0.09, 0.02)) - 0.028, px);
    paint(c, LINE, length(p - vec2(0.097, 0.022)) - 0.014, px);
}

/** The plug, the chain, and her. */
void cast_(inout vec3 c, vec2 uv, float soft, float t) {
    float s = F / PLUG.y;
    vec2 p = (uv - screen(vec3(PLUG.x, 0.0, PLUG.y))) / s;
    float px = soft / s;
    if (p.x < -1.7 || p.x > 1.2 || p.y < -0.4 || p.y > 2.2) return;
    vec3 lit = tint(t);
    Pose j = girl(t);
    float sitting = ease(SAT - 0.3, SAT, t);
    // her shadow swings round as the hours go
    float turn = mix(-0.9, 0.9, sat((t - 10.5) / 9.0));
    vec2 sq = vec2(p.x - mix(j.hip.x, j.footA.x, 0.4) - turn * 0.45 * sitting, p.y + 0.02);
    c *= 1.0 - 0.38 * sat(1.0 - sdEll(sq, vec2(0.45 + 0.3 * abs(turn) * sitting, 0.085)) / 0.07);
    // the hole, while the plug is out
    float out_ = step(POP, t) * (1.0 - step(BACK + 0.5, t));
    if (out_ > 0.5) {
        paint(c, vec3(0.62, 0.66, 0.72) * lit, sdEll(p - vec2(0.0, 0.02), vec2(0.30, 0.090)), px);
        paint(c, vec3(0.015, 0.01, 0.03), sdEll(p - vec2(0.0, 0.015), vec2(0.245, 0.070)), px);
    }
    vec4 f = vec4(c, 0.0);
    vec2 up = mix(j.handA, vec2(0.14, 1.02), 1.0) + vec2(0.0, 0.02 * sin(t * 5.0));
    // it flies out of the hole on its chain, is shown, and is pushed home
    float fly = ease(POP, POP + 0.35, t);
    float home_ = ease(BACK, BACK + 0.5, t);
    vec2 at = mix(vec2(0.0, 0.08), up, fly);
    at.y += 0.45 * sin(3.14159 * fly);
    at = mix(at, vec2(0.0, 0.08), home_);
    bool lying = t < POP || home_ >= 1.0;
    if (lying) stopper(f, p, px, 1.0, lit);
    vec4 g = her(p, px, t, lit);
    wrap(g, p, px, t, lit);
    f.rgb = mix(f.rgb, g.rgb, g.a);
    if (!lying) stopperUp(f, p - at, px, lit);
    // the chain: taut while she tugs, slack after
    float taut = ease(0.3, 0.8, t);
    if (t < POP) chain(f, p, px, vec2(0.0, 0.11), j.handA, 0.12 * (1.0 - taut) + 0.008, lit);
    else if (!lying) {
        chain(f, p, px, at + vec2(0.0, -0.07), j.handB + vec2(0.0, 0.02), 0.16, lit);
        chain(f, p, px, j.handB, j.handB + vec2(0.04 + 0.02 * sin(t * 4.0), -0.36), 0.0, lit);
    } else chain(f, p, px, vec2(0.30, 0.07), vec2(0.78 , 0.03), 0.06, lit);
    c = f.rgb;
}

/** The framing: xy the point of the wide picture at the middle of the screen, z the enlargement. */
vec3 camera(float t) {
    vec2 a = screen(vec3(PLUG.x, 0.0, PLUG.y));
    float s = F / PLUG.y;
    // first the whole sea and the Moon over it, then in on the tug
    vec3 c = vec3(a.x - 0.09, -0.125, 1.62);
    c = mix(c, vec3(a + vec2(-0.40, 0.62) * s, 2.2), ease(0.9, 2.3, t));
    c = mix(c, vec3(a + vec2(-0.22, 0.86) * s, 2.3), ease(POP, POP + 0.4, t));
    c = mix(c, vec3(0.0, -0.06, 1.45), ease(3.7, 4.4, t));
    c = mix(c, vec3(a + vec2(-0.20, 0.55) * s, 1.85), ease(8.8, 9.6, t));
    c = mix(c, vec3(-0.02, -0.08, 1.50), ease(10.6, 11.6, t));
    c = mix(c, vec3(-0.01, -0.10, 1.48), ease(18.0, 20.0, t));
    c = mix(c, vec3(-0.01, -0.115, 1.52), ease(21.0, 23.5, t));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 screenUv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    vec3 cam = camera(t);
    gCam = cam;
    vec2 uv = screenUv / cam.z + cam.xy;
    float soft = 1.3 / (iResolution.x * cam.z);
    vec3 c;
    if (uv.y > VP.y) {
        c = sky(uv, t);
        moon(c, screenUv, 1.3 / iResolution.x, t);
        // a headland with a house whose window lights at night
        float land = uv.y - VP.y + 0.009 - 0.055 * exp(-pow((uv.x + 0.46) / 0.19, 2.0)) - 0.008 * fbm(vec2(uv.x * 30.0, 1.0));
        if (uv.x < -0.15) {
            paint(c, bySun(t, vec3(0.20, 0.27, 0.30), vec3(0.16, 0.08, 0.20), vec3(0.012, 0.018, 0.04)), land, soft);
            paint(c, vec3(1.3, 0.85, 0.35) * sat(hour(t) - 0.9), sdBox(uv - vec2(-0.36, VP.y + 0.036), vec2(0.004, 0.005), 0.001), soft);
        }
    } else c = ground(uv, soft, t);
    boat(c, uv, soft, t, vec3(-2.55, 0.0, 8.0), -0.30, vec3(0.12, 0.30, 0.55));
    boat(c, uv, soft, t, vec3(3.0, 0.0, 13.0), 0.34, vec3(0.72, 0.16, 0.09));
    fish(c, uv, soft, t);
    cast_(c, uv, soft, t);
    crab(c, uv, soft, t);
    if (t > DUSK) {
        // he comes down the beach from the left, sits on the dry sand, and later steps to her
        float x = mix(-2.0, -0.86, ease(DUSK, 12.5, t));
        x = mix(x, -0.68, ease(RISE + 0.4, 20.2, t));
        vec3 at = vec3(x, 0.0, 3.62);
        float s = F / at.z;
        vec2 p = (uv - screen(at)) / s;
        if (abs(p.x) < 1.2 && p.y > -0.2 && p.y < 2.0) {
            c *= 1.0 - 0.35 * sat(1.0 - sdEll(p - vec2(0.05, 0.0), vec2(0.36, 0.07)) / 0.06);
            vec4 e = elder(p, soft / s, t, tint(t) + vec3(0.05, 0.05, 0.03));
            c = mix(c, e.rgb, e.a);
        }
    }
    c *= 1.0 - 0.28 * dot(screenUv * vec2(0.85, 0.5), screenUv * vec2(0.85, 0.5));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.12) / (1.0 + c * 0.14);
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
