// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V154: a sea made of two combs. A theater's cloth sea rips, and two combs before a lamp make a new one. The
// waves are computed, never drawn: each comb is a row of soft teeth, the light is the product of the two rows,
// and the second comb is turned by a small angle, so level bands appear a tooth's pitch divided by the angle
// apart. Moving that comb by one tooth moves the sea by one whole wave. On the backcloth the product is mostly
// its own local mean, a soft shadow, so the teeth stay faint and nothing flickers. People and theater are
// painted with distance functions.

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

const float TAU = 6.2831853, PITCH = 0.030;
const vec3 SKIN = vec3(0.94, 0.68, 0.52), WOOD = vec3(0.58, 0.36, 0.20), VELVET = vec3(0.62, 0.08, 0.12);

// ---------------------------------------------------------------- the combs

/** One row of teeth across `u`: 1 in a gap, 0 behind a tooth, soft at the edges. */
float teeth(float u) { return 0.5 + 0.5 * clamp(cos(TAU * u / PITCH) * 1.6, -1.0, 1.0); }
/** The angle between the two combs: they are crossed less late in the film, and the waves grow. */
float crossing(float t) { return mix(0.175, 0.088, ease(14.2, 16.8, t)); }
/** How far the second comb has slid. */
float slid(float t) { return -PITCH * 0.34 * t; }
/** The second comb's coordinate across its teeth, turned about a point in the middle of the sea. */
float turned(vec2 p, float t) {
    vec2 q = p - vec2(0.0, 0.08);
    float a = crossing(t);
    return q.x * cos(a) - q.y * sin(a) + slid(t);
}
/** The phase of the wave at `p`: 0 on a light crest. */
float swell(vec2 p, float t) { return TAU * (p.x - turned(p, t)) / PITCH; }

/** The light on the backcloth behind `combs` combs: soft, with the teeth only faintly in it. */
float shadowLight(vec2 p, int combs, float t) {
    if (combs == 1) return mix(0.5, teeth(p.x * 0.4), 0.85);
    float soft = 0.27 + 0.21 * cos(swell(p, t));
    return mix(soft, teeth(p.x) * teeth(turned(p, t)), 0.07);
}

// ---------------------------------------------------------------- people

/** An eye with a pupil that looks, a lid that blinks, and a catch light. */
void eye(inout vec3 c, vec2 e, float r, vec2 look, float shut, float px) {
    if (shut > 0.5) { paint(c, LINE, max(abs(length(e - vec2(0, -r * 0.6)) - r) - 0.0028, -e.y), px); return; }
    float d = length(e) - r;
    inked(c, vec3(0.98, 0.96, 0.92), d, px);
    vec2 q = e - look * r * 0.45;
    paint(c, vec3(0.16, 0.08, 0.05), max(length(q) - r * 0.55, d), px);
    paint(c, vec3(1.0), length(q - vec2(-0.3, 0.3) * r) - r * 0.18, px);
}
float blink(float t, float seed) { return step(0.955, fract(t * 0.29 + seed)); }

/** A hand: a palm, a thumb, and the creases between three fingers, pointing along `dir`. */
void hand(inout vec3 c, vec2 p, vec2 at, vec2 dir, float px) {
    vec2 d = normalize(dir), n = vec2(-d.y, d.x);
    vec2 q = vec2(dot(p - at, d), dot(p - at, n));
    float palm = min(sdEll(q - vec2(0.012, 0.0), vec2(0.032, 0.025)), sdTaper(q, vec2(-0.004, 0.012), vec2(0.022, 0.022), 0.011, 0.008));
    inked(c, SKIN, palm, px);
    for (float k = -0.5; k < 1.0; k += 1.0)
        paint(c, LINE, sdSeg(q, vec2(0.020, k * 0.016), vec2(0.043, k * 0.018)) - 0.0016, px);
}

/** An arm from the shoulder over the elbow to a hand, in a sleeve of `ink`. */
void arm(inout vec3 c, vec2 p, vec2 a, vec2 e, vec2 h, vec3 ink, float px) {
    float d = min(sdTaper(p, a, e, 0.040, 0.029), sdTaper(p, e, h, 0.029, 0.021));
    inked(c, ink, d, px);
    hand(c, p, h, h - e, px);
}

/** A leg with a knee, and a foot in a shoe or a sock that points along `toe`. */
void leg(inout vec3 c, vec2 p, vec2 hip, vec2 knee, vec2 foot, float toe, vec3 cloth, vec3 shoe, float px) {
    inked(c, cloth, min(sdTaper(p, hip, knee, 0.045, 0.034), sdTaper(p, knee, foot, 0.034, 0.022)), px);
    inked(c, shoe, sdTaper(p, foot + vec2(0.0, -0.008), foot + vec2(toe * 0.055, -0.018), 0.024, 0.019), px);
}

/**
 * A head at the origin, about 0.17 high. `hair`: 0 a wild orange mop, 1 bald with one hair, 2 captain's cap and
 * white beard, 3 silver bun, 4 a boy's fringe, 5 a mustache and black hair, 6 a wide hat.
 * `mood` from -1 (worried) to 1 (glad).
 */
void head(inout vec3 c, vec2 p, int hair, vec2 look, float mood, float gape, vec3 skin, float t, float px) {
    if (abs(p.x) > 0.17 || abs(p.y) > 0.19) return;
    float seed = float(hair) * 0.37;
    if (hair == 0) {
        float mop = length(p - vec2(0.0, 0.030)) - 0.088 - 0.022 * abs(sin(atan(p.y - 0.03, p.x) * 6.0 + 0.4 * sin(t * 7.0)));
        inked(c, vec3(0.93, 0.42, 0.10), mop, px);
    }
    if (hair == 3) inked(c, vec3(0.84, 0.84, 0.90), length(p - vec2(0.02, 0.095)) - 0.038, px);
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, skin * 0.93, sdEll(p - vec2(k * 0.072, -0.008), vec2(0.018, 0.026)), px);
    float face = min(sdEll(p - vec2(0.0, 0.008), vec2(0.072, 0.080)), sdEll(p - vec2(0.0, -0.030), vec2(0.056, 0.060)));
    inked(c, skin * (1.0 - 0.16 * ease(0.01, 0.07, p.x)), face, px);
    if (hair == 0) inked(c, vec3(0.93, 0.42, 0.10), max(face, 0.050 - p.y + 0.02 * abs(sin(p.x * 90.0))), px);
    if (hair == 1) {
        paint(c, vec3(1.0, 0.93, 0.85), sdEll(p - vec2(-0.025, 0.062), vec2(0.020, 0.009)), 0.012);
        for (float k = -1.0; k < 2.0; k += 2.0) inked(c, vec3(0.45, 0.42, 0.42), sdEll(p - vec2(k * 0.070, 0.022), vec2(0.014, 0.027)), px);
        float x = p.y - 0.085;
        paint(c, LINE, max(abs(p.x - 0.018 * sin(x * 70.0 + sin(t * 4.0) * 0.6)) - 0.0026, abs(x - 0.030) - 0.033), px);
    }
    if (hair == 3 || hair == 5) {
        float cap = max(sdEll(p - vec2(0.0, 0.020), vec2(0.082, 0.082)), -sdEll(p - vec2(0.012, -0.022), vec2(0.083, 0.078)));
        inked(c, hair == 3 ? vec3(0.84, 0.84, 0.90) : vec3(0.12, 0.08, 0.10), cap, px);
    }
    if (hair == 4) inked(c, vec3(0.30, 0.16, 0.08), max(sdEll(p - vec2(0.0, 0.026), vec2(0.082, 0.078)), 0.040 - p.y - 0.018 * sin(p.x * 120.0) + p.x * 0.2), px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 e = p - vec2(k * 0.029, 0.006);
        eye(c, e, 0.017, look, blink(t, seed), px);
        float worried = max(-mood, 0.0);
        paint(c, LINE, sdSeg(e, vec2(-0.017, 0.029 + 0.010 * worried * k), vec2(0.017, 0.029 - 0.010 * worried * k)) - 0.0045, px);
    }
    inked(c, skin * 0.9, sdTaper(p, vec2(0.0, -0.008), vec2(0.003, -0.030), 0.006, 0.013), px);
    vec2 m = p - vec2(0.0, -0.060);
    if (hair == 2) {
        float beard = max(sdEll(p - vec2(0.0, -0.062), vec2(0.070, 0.062)), p.y + 0.034);
        inked(c, vec3(0.95, 0.94, 0.90), beard - 0.006 * abs(sin(p.x * 150.0)), px);
    }
    if (gape > 0.05) inked(c, vec3(0.34, 0.05, 0.07), sdEll(m, vec2(0.016, 0.018 * gape)), px);
    else paint(c, LINE, sdSeg(vec2(m.x, m.y - mood * 16.0 * m.x * m.x + mood * 0.004), vec2(-0.020, 0.0), vec2(0.020, 0.0)) - 0.0036, px);
    if (hair == 5 || hair == 2) for (float k = -1.0; k < 2.0; k += 2.0)
        inked(c, hair == 2 ? vec3(0.95, 0.94, 0.90) : vec3(0.12, 0.08, 0.10), sdTaper(p, vec2(k * 0.004, -0.042), vec2(k * 0.040, -0.050), 0.011, 0.003), px);
    if (hair == 2) {
        float crown = sdEll(p - vec2(0.0, 0.080), vec2(0.084, 0.038));
        inked(c, vec3(0.96, 0.95, 0.92), crown, px);
        inked(c, vec3(0.08, 0.12, 0.28), sdBox(p - vec2(0.0, 0.058), vec2(0.078, 0.014), 0.008), px);
        paint(c, vec3(0.95, 0.75, 0.20), length(p - vec2(0.0, 0.064)) - 0.011, px);
    }
    if (hair == 6) {
        inked(c, vec3(0.16, 0.45, 0.40), sdEll(p - vec2(0.0, 0.090), vec2(0.070, 0.045)), px);
        inked(c, vec3(0.16, 0.45, 0.40), sdEll(p - vec2(0.0, 0.066), vec2(0.130, 0.020)), px);
        inked(c, vec3(0.90, 0.30, 0.35), length(p - vec2(0.050, 0.085)) - 0.020, px);
    }
}

/** A comb of `teethCount` teeth, its back at the top, centered at the origin. */
void comb(inout vec3 c, vec2 p, float wide, float tall, vec3 ink, float px) {
    float back = sdBox(p - vec2(0.0, tall * 0.42), vec2(wide, tall * 0.14), tall * 0.1);
    float x = mod(p.x, wide / 6.0) - wide / 12.0;
    float tooth = max(sdBox(vec2(x, p.y - tall * 0.02), vec2(wide / 24.0, tall * 0.46), wide / 26.0), abs(p.x) - wide);
    inked(c, ink, min(back, tooth), px);
}

// ---------------------------------------------------------------- the stage

/** The ship and its captain, riding on the wave the combs make (or resting, with `ride` 0). */
void ship(inout vec3 c, vec2 p, float t, float ride, float green, float px) {
    float grow = 1.0 + 0.9 * ease(14.2, 16.8, t);
    float ph = swell(vec2(0.04, 0.06), t);
    vec2 at = vec2(0.04, 0.055) + vec2(0.0, 0.028 * grow * cos(ph)) * ride;
    vec2 q = rot((0.10 + 0.16 * ease(14.2, 15.2, t)) * sin(ph) * ride) * (p - at);
    inked(c, WOOD * 0.8, sdBox(q - vec2(-0.075, 0.180), vec2(0.008, 0.180), 0.004), px);
    float sail = max(sdEll(q - vec2(-0.075, 0.245), vec2(0.115, 0.100)), q.x + 0.075 - 0.018 * sin(q.y * 25.0 + t * 2.0) - 0.09);
    inked(c, vec3(0.95, 0.90, 0.78), max(sail, -(q.x + 0.155)), px);
    inked(c, VELVET, sdTaper(q, vec2(-0.075, 0.362), vec2(-0.015, 0.350 + 0.008 * sin(t * 6.0)), 0.018, 0.002), px);
    // the captain and the wheel
    vec3 coat = vec3(0.10, 0.18, 0.40);
    inked(c, coat, sdTaper(q, vec2(0.075, 0.045), vec2(0.075, 0.130), 0.062, 0.045), px);
    head(c, q - vec2(0.075, 0.225), 2, vec2(sin(t * 1.3), -0.2), green > 0.3 ? -0.9 : 0.1, 0.0,
         mix(SKIN, vec3(0.55, 0.78, 0.36), green), t, px);
    vec2 w = q - vec2(0.135, 0.090);
    float turn = 0.5 * sin(t * 2.2);
    vec2 r = rot(turn) * w;
    float spokes = min(sdSeg(r, vec2(-0.062, 0), vec2(0.062, 0)), min(sdSeg(r, vec2(-0.031, 0.054), vec2(0.031, -0.054)), sdSeg(r, vec2(0.031, 0.054), vec2(-0.031, -0.054)))) - 0.005;
    inked(c, WOOD, min(spokes, abs(length(w) - 0.044) - 0.007), px);
    arm(c, q, vec2(0.045, 0.140), vec2(0.060, 0.070), vec2(0.108, 0.105 + 0.015 * sin(turn * 2.0)), coat, px);
    float hull = max(sdEll(q - vec2(0.0, 0.045), vec2(0.205, 0.140)), q.y - 0.045 - 0.6 * q.x * q.x);
    inked(c, WOOD * (0.85 + 0.15 * step(0.12, fract(q.y * 34.0))), hull, px);
    inked(c, vec3(0.95, 0.80, 0.30), max(hull, abs(q.y - 0.028 - 0.6 * q.x * q.x) - 0.007), px);
    for (float k = -1.0; k < 2.0; k++) inked(c, vec3(0.18, 0.10, 0.08), length(q - vec2(k * 0.08, -0.025)) - 0.015, px);
}

/** The painted sky, the backcloth with the sea, the boards, and the curtains. */
vec3 theater(vec2 p, float t, int sea, float px) {
    vec3 c = mix(vec3(0.99, 0.74, 0.46), vec3(0.34, 0.42, 0.70), sat((p.y - 0.30) * 2.4));
    paint(c, vec3(1.0, 0.90, 0.55), length(p - vec2(0.24, 0.47)) - 0.060, px);
    for (float k = 0.0; k < 3.0; k++) {
        vec2 q = p - vec2(-0.26 + 0.25 * k + 0.012 * sin(t * 0.8 + k), 0.52 - 0.07 * mod(k, 2.0));
        float cloud = min(sdEll(q, vec2(0.075, 0.028)), min(sdEll(q - vec2(0.03, 0.022), vec2(0.038, 0.030)), sdEll(q + vec2(0.045, -0.012), vec2(0.032, 0.022))));
        inked(c, vec3(0.99, 0.91, 0.84), cloud, px);
    }
    if (p.y < 0.365) {
        // the backcloth that takes the lamp's light
        vec3 cloth = vec3(0.86, 0.80, 0.68) * (0.95 + 0.08 * noise(p * vec2(9.0, 60.0)));
        if (sea > 0) {
            float l = shadowLight(p, sea, t);
            cloth = sea == 1 ? mix(vec3(0.20, 0.24, 0.42), vec3(0.88, 0.85, 0.74), l)
                             : mix(vec3(0.04, 0.12, 0.30), vec3(0.30, 0.68, 0.78), sat(l * 1.9));
            if (sea == 2) {
                float crest = cos(swell(p + vec2(0.0, 0.004 * sin(p.x * 70.0 + t)), t));
                cloth = mix(cloth, vec3(0.80, 0.93, 0.95), 0.65 * ease(0.90, 1.0, crest + 0.05 * noise(p * 60.0)));
            }
        }
        paint(c, cloth, p.y - 0.36, px);
        paint(c, LINE, abs(p.y - 0.362) - 0.004, px);
    }
    // the boards of the stage, dry
    if (p.y < -0.17) {
        float row = floor((p.y + 0.17) * 26.0);
        c = WOOD * (0.78 + 0.30 * hash(vec2(row, floor((p.x + 0.37 * row) * 3.0))) * 0.8 + 0.1 * noise(p * vec2(30, 140)));
        c *= 1.0 - 0.7 * sat(0.5 - abs(fract((p.y + 0.17) * 26.0) - 0.5) * 9.0) * 0.5;
        paint(c, LINE, abs(p.y + 0.17) - 0.004, px);
    }
    return c;
}

/** The red curtains and the valance, in front of the stage. */
void curtains(inout vec3 c, vec2 p, float t, float px) {
    float fold = sin(p.x * 80.0 + 2.0 * sin(p.y * 3.0));
    float side = 0.455 + 0.035 * sin(p.y * 4.0 + 1.0) * sign(p.x) + 0.003 * sin(t + p.y * 9.0) - abs(p.x);
    inked(c, VELVET * (0.75 + 0.3 * fold), side, px);
    float top = 0.700 - 0.035 * abs(sin(p.x * 14.0)) - p.y;
    inked(c, VELVET * (0.70 + 0.3 * fold), top, px);
    paint(c, vec3(0.95, 0.72, 0.25), abs(top) - 0.006, px);
}

/** The stagehand: blue overalls, a striped shirt, wild hair; `a` and `b` are the two hands. */
void stagehand(inout vec3 c, vec2 p, vec2 at, vec2 a, vec2 b, vec2 look, float mood, float gape, float t, float px) {
    vec2 q = p - at;
    if (q.y > 0.62 || abs(q.x) > 0.45) return;
    vec3 blue = vec3(0.16, 0.36, 0.62);
    leg(c, q, vec2(-0.035, 0.170), vec2(-0.060, 0.090), vec2(-0.070, 0.010), -1.0, blue, vec3(0.20, 0.10, 0.08), px);
    leg(c, q, vec2(0.035, 0.170), vec2(0.070, 0.095), vec2(0.060, 0.010), 1.0, blue, vec3(0.20, 0.10, 0.08), px);
    float body = sdTaper(q, vec2(0.0, 0.185), vec2(0.0, 0.295), 0.072, 0.064);
    inked(c, mix(vec3(0.95, 0.90, 0.80), VELVET * 1.2, step(0.5, fract(q.y * 28.0))), body, px);
    inked(c, blue, max(body, q.y - 0.235 - step(abs(q.x), 0.035) * 0.055), px);
    head(c, q - vec2(0.0, 0.425), 0, look, mood, gape, SKIN, t, px);
    vec3 sleeve = vec3(0.90, 0.82, 0.70);
    arm(c, q, vec2(-0.055, 0.310), mix(vec2(-0.055, 0.310), a - at, 0.5) + vec2(-0.050, -0.045), a - at, sleeve, px);
    arm(c, q, vec2(0.055, 0.310), mix(vec2(0.055, 0.310), b - at, 0.5) + vec2(0.050, -0.045), b - at, sleeve, px);
}

/** The director: short, round, bald but for one hair, a brown suit and a bow tie. */
void director(inout vec3 c, vec2 p, vec2 at, vec2 a, vec2 b, vec2 look, float mood, float gape, float t, float px) {
    vec2 q = p - at;
    if (q.y > 0.55 || abs(q.x) > 0.45) return;
    vec3 tweed = vec3(0.45, 0.28, 0.18);
    leg(c, q, vec2(-0.030, 0.100), vec2(-0.045, 0.060), vec2(-0.045, 0.010), -1.0, tweed * 0.8, LINE, px);
    leg(c, q, vec2(0.030, 0.100), vec2(0.045, 0.060), vec2(0.045, 0.010), 1.0, tweed * 0.8, LINE, px);
    float body = sdEll(q - vec2(0.0, 0.165), vec2(0.096, 0.105));
    inked(c, tweed, body, px);
    paint(c, vec3(0.95, 0.92, 0.85), max(body + 0.004, abs(q.x) - 0.45 * (q.y - 0.14)), px);
    inked(c, tweed * 0.6, sdBox(q - vec2(0.045, 0.170), vec2(0.024, 0.004), 0.002), px);
    head(c, q - vec2(0.0, 0.330), 1, look, mood, gape, SKIN, t, px);
    for (float k = -1.0; k < 2.0; k += 2.0) inked(c, VELVET, sdTaper(q, vec2(0.0, 0.253), vec2(k * 0.034, 0.253), 0.004, 0.017), px);
    arm(c, q, vec2(-0.070, 0.215), mix(vec2(-0.07, 0.215), a - at, 0.5) + vec2(-0.040, -0.040), a - at, tweed, px);
    arm(c, q, vec2(0.070, 0.215), mix(vec2(0.07, 0.215), b - at, 0.5) + vec2(0.040, -0.040), b - at, tweed, px);
}

/** The lamp on its stand, its glow toward the backcloth. */
void lamp(inout vec3 c, vec2 p, vec2 at, float on, float px) {
    vec2 q = p - at;
    c += vec3(0.55, 0.40, 0.16) * on * exp(-length(q) * 11.0);
    inked(c, vec3(0.20, 0.18, 0.20), sdBox(q + vec2(0.0, 0.085), vec2(0.008, 0.060), 0.004), px);
    inked(c, vec3(0.20, 0.18, 0.20), sdEll(q + vec2(0.0, 0.145), vec2(0.050, 0.014)), px);
    inked(c, mix(vec3(0.5, 0.45, 0.35), vec3(1.0, 0.94, 0.65), on), length(q) - 0.036, px);
}

/** The backs of heads in the dark house, bobbing a little. */
void house(inout vec3 c, vec2 p, float t, float px) {
    paint(c, vec3(0.10, 0.04, 0.09), p.y + 0.575, px);
    for (float k = 0.0; k < 5.0; k++) {
        vec2 q = p - vec2(-0.44 + 0.22 * k, -0.64 - 0.02 * mod(k, 2.0) + 0.006 * sin(t * 2.0 + k * 2.0));
        float d = min(length(q) - 0.062, sdEll(q + vec2(0.0, 0.105), vec2(0.105, 0.075)));
        if (k == 1.0) d = min(d, length(q - vec2(0.0, 0.070)) - 0.030);
        if (k == 3.0) d = min(d, sdEll(q - vec2(0.0, 0.040), vec2(0.100, 0.018)));
        paint(c, vec3(0.20, 0.09, 0.13), d, px);
        paint(c, vec3(0.55, 0.30, 0.28), max(d, -(d + 0.008)) + step(q.y, 0.0), px);
    }
    for (float k = 0.0; k < 2.0; k++) paint(c, VELVET * 0.45, sdBox(p - vec2(0.0, -0.80 - 0.09 * k), vec2(0.6, 0.035), 0.03), px);
}

/** The whole stage, seen from the house. */
vec3 wide(vec2 p, float t, float px) {
    // what the backcloth shows, and the cloth sea before it tears
    int sea = t < 3.55 ? 0 : (t < 9.0 ? 1 : 2);
    vec3 c = theater(p, t, sea, px);
    float tear = ease(0.75, 1.45, t);
    float speed = t < 0.75 ? 13.0 : 0.0;
    ship(c, p, t, sea == 2 ? 1.0 : 0.0, ease(14.8, 16.4, t), px);
    if (sea == 1) {
        float inside = sat(0.5 - max(-0.17 - p.y, p.y - 0.36) / px);
        c *= mix(vec3(1.0), mix(vec3(0.30, 0.30, 0.48), vec3(1.08), teeth(p.x * 0.4)), inside * ease(3.55, 3.8, t));
    }
    if (t < 3.0) {
        // the cloth: two halves that part along a jagged line and drop
        float jag = -0.005 + 0.030 * (abs(fract(p.x * 11.0) - 0.5) - 0.25) + 0.012 * noise(vec2(p.x * 60.0, 1.0));
        float gone = ease(1.5, 2.7, t);
        for (float half_ = -1.0; half_ < 2.0; half_ += 2.0) {
            float open = 0.085 * tear * sat(1.0 - p.x * p.x * 3.5);
            float y = p.y - half_ * open + gone * (half_ < 0.0 ? 0.30 : 0.42);
            float wave = 0.020 * sin(p.x * 26.0 + half_ + min(t, 0.75) * speed) * (1.0 - 0.7 * tear);
            float edge = half_ > 0.0 ? max(jag - y, y - 0.115 - wave) : max(y - jag, -0.175 - y);
            vec3 cloth = vec3(0.10, 0.34, 0.60) * (0.9 + 0.2 * noise(p * 40.0));
            cloth = mix(cloth, vec3(0.85, 0.93, 0.96), sat(1.0 - abs(fract((y - wave) * 14.0) - 0.5) * 9.0) * 0.8);
            if (gone < 0.99) {
                inked(c, cloth, edge, px);
                paint(c, vec3(0.92, 0.95, 0.96), max(edge, abs(y - jag) - 0.006), px * 1.5);
            }
        }
    }
    // the stagehand: cranks, gasps, grabs his hair, and holds the comb before the lamp
    float crank = t * 13.0;
    vec2 wheel = vec2(-0.215, -0.085);
    vec2 turnAt = wheel + 0.045 * vec2(cos(min(t, 1.3) * 13.0), sin(min(t, 1.3) * 13.0));
    float grab = ease(1.9, 2.4, t) * (1.0 - ease(2.85, 3.35, t)), hold = ease(2.85, 3.5, t);
    vec2 b = mix(turnAt, vec2(-0.21, 0.19), grab);
    vec2 a = mix(vec2(-0.36, -0.09), vec2(-0.37, 0.20), ease(1.3, 1.7, t) * (1.0 - hold));
    vec2 held = vec2(-0.155, -0.075) + vec2(0.0, 0.004 * sin(t * 2.3));
    b = mix(b, held + vec2(-0.075, 0.035), hold);
    float shake = t > 9.0 ? 0.004 * sin(t * 2.1) : 0.0;
    lamp(c, p, vec2(-0.085, -0.125), ease(3.3, 3.6, t), px);
    stagehand(c, p, vec2(-0.30, -0.33), a + vec2(shake, 0), b, vec2(0.7, t < 2.0 ? -0.2 : 0.4),
              t < 9.0 ? -0.8 : 0.9, ease(0.8, 1.0, t) * (1.0 - ease(2.2, 2.5, t)), t, px);
    if (t < 1.8) {
        inked(c, WOOD * 0.6, sdBox(p - wheel + vec2(0, 0.075), vec2(0.012, 0.075), 0.004), px);
        inked(c, WOOD * 0.9, abs(length(p - wheel) - 0.045) - 0.010, px);
    }
    if (t < 1.8) { inked(c, VELVET, sdSeg(p, wheel, turnAt) - 0.008, px); hand(c, p, turnAt, vec2(1.0, 0.3), px); }
    // the comb, from his hair to the lamp
    if (t > 2.15) {
        vec2 at = mix(b + vec2(0.035, 0.02), held, hold);
        // long teeth, since a pocket comb gives one broad patch and no rows; both are held up before the lamp
        vec2 up = vec2(0.045, 0.030) * hold;
        comb(c, rot(-0.5 * (1.0 - hold) - crossing(t) * 2.2 * ease(9.0, 9.1, t)) * (p - at - up), 0.100, 0.200, vec3(0.12, 0.09, 0.12), px);
        if (t > 9.0) comb(c, rot(crossing(t) * 2.2) * (p - at - up - vec2(0.062 + shake, -0.030)), 0.100, 0.200, vec3(0.62, 0.14, 0.14), px);
        if (hold > 0.99) hand(c, p, held + up + vec2(-0.100, 0.060), vec2(1.0, 0.2), px);
    }
    float startled = t > 0.8 && t < 9.0 ? 1.0 : 0.0;
    // the director has a pose for each turn: alarm at the rip, applause at the new sea, fright as it grows
    vec2 la = vec2(0.215, -0.165 + 0.05 * startled * ease(0.8, 1.2, t)), ra = vec2(0.355, -0.170);
    float clap = ease(11.6, 11.9, t) * (1.0 - ease(14.3, 14.7, t)), fright = ease(14.7, 15.3, t);
    float apart = 0.010 + 0.028 * abs(sin(t * 8.0));
    la = mix(mix(la, vec2(0.29 - apart, -0.125), clap), vec2(0.180, 0.015), fright);
    ra = mix(mix(ra, vec2(0.29 + apart, -0.125), clap), vec2(0.400, 0.015), fright);
    director(c, p, vec2(0.29, -0.34), la, ra, vec2(-0.8, 0.3), t < 9.0 || fright > 0.5 ? -0.6 : 0.8,
             max(startled * ease(0.8, 1.0, t) * (1.0 - ease(2.4, 2.8, t)), 0.8 * fright), t, px);
    curtains(c, p, t, px);
    house(c, p, t, px);
    if (t > 0.75 && t < 1.7) c += vec3(0.20) * exp(-(t - 0.75) * 5.0) * sat(1.0 - abs(p.y - 0.0) * 4.0);
    return c;
}

// ---------------------------------------------------------------- the two close shots

/** The director gives up his comb, slowly, and the stagehand takes it. */
vec3 gift(vec2 p, float t, float px) {
    float u = t - 5.9;
    vec3 c = mix(vec3(0.20, 0.10, 0.20), vec3(0.45, 0.20, 0.22), sat(0.7 - p.y)) * (0.92 + 0.1 * sin(p.x * 55.0 + 2.0 * sin(p.y * 3.0)));
    c += vec3(0.25, 0.16, 0.06) * exp(-length(p - vec2(-0.35, -0.2)) * 3.0);
    float out_ = ease(0.55, 1.15, u), give = ease(1.55, 2.2, u);
    vec2 pocket = vec2(0.205, -0.170), shown = vec2(0.085, -0.135), taken = vec2(-0.170, -0.080);
    vec2 at = mix(mix(pocket, shown, out_), taken, give);
    // drawn at twice the size of the wide shot
    vec2 z = p * 0.5;
    director(c, z, vec2(0.105, -0.290), mix(vec2(0.11, -0.14), at * 0.5 + vec2(0.028, -0.012), ease(0.1, 0.5, u)), vec2(0.195, -0.160),
             vec2(-0.7, -0.2 + 0.3 * give), -0.9, 0.5 * ease(1.6, 2.0, u), t, px * 0.5);
    stagehand(c, z, vec2(-0.135, -0.370), vec2(-0.215, -0.170), mix(vec2(-0.13, -0.16), at * 0.5 + vec2(-0.026, -0.008), ease(1.0, 1.5, u)),
              vec2(0.8, -0.3), 0.7 * give - 0.2, 0.0, t, px * 0.5);
    comb(c, rot(0.12 - 0.25 * give) * (p - at), 0.130, 0.300, vec3(0.62, 0.16, 0.16), px);
    if (out_ > 0.0) hand(c, z, (at + vec2(0.11, -0.01)) * 0.5, vec2(-1.0, 0.15), px * 0.5);
    return c;
}

/** The two combs held against the lamp's wall: the second slides over the first, and the bars turn into swell. */
vec3 closeCombs(vec2 p, float t, float px) {
    float u = t - 8.6;
    vec3 c = mix(vec3(1.0, 0.95, 0.78), vec3(0.62, 0.42, 0.28), sat(length(p - vec2(0.0, 0.05)) * 0.95));
    float come = 1.0 - ease(0.15, 1.3, u);
    c = mix(c, vec3(1.0, 0.98, 0.86), 0.8 * sat(1.0 - sdBox(p - vec2(0.0, 0.08), vec2(0.34, 0.27), 0.1) / 0.14));
    // the same pair of combs, twice as large as on the backcloth, so each tooth can be seen
    const float P = 0.034;
    float a = 0.150;
    vec2 q = p - vec2(0.0, 0.08);
    float inA = sat(0.5 - sdBox(q, vec2(0.40, 0.30), 0.02) / px);
    vec2 q2 = q - vec2(0.75 * come, -0.035);
    q2 = rot(a * 0.0) * q2;
    float inB = sat(0.5 - sdBox(q2, vec2(0.40, 0.30), 0.02) / px);
    float toothA = 1.0 - (0.5 + 0.5 * clamp((cos(TAU * q.x / P) - 0.30) * 2.2, -1.0, 1.0));
    float u2 = q2.x * cos(a) - q2.y * sin(a) - P * 0.30 * t;
    float toothB = 1.0 - (0.5 + 0.5 * clamp((cos(TAU * u2 / P) - 0.30) * 2.2, -1.0, 1.0));
    c = mix(c, vec3(0.16, 0.13, 0.28), 0.84 * toothA * inA);
    c = mix(c, vec3(0.20, 0.12, 0.25), 0.84 * toothB * inB);
    // their backs, and the two hands that hold them
    inked(c, vec3(0.14, 0.10, 0.15), sdBox(q - vec2(0.0, 0.325), vec2(0.41, 0.045), 0.03), px);
    inked(c, vec3(0.55, 0.13, 0.16), sdBox(rot(a) * q2 - vec2(0.0, -0.325), vec2(0.41, 0.045), 0.03), px);
    vec2 h = (q - vec2(-0.40, 0.325)) / 3.0;
    inked(c, vec3(0.90, 0.82, 0.70), sdTaper(p, vec2(-0.66, 0.34), vec2(-0.45, 0.40), 0.085, 0.060), px);
    hand(c, h, vec2(-0.008, 0.0), vec2(1.0, 0.0), px / 3.0);
    vec2 at2 = rot(-a) * vec2(0.40, -0.325) + vec2(0.75 * come, 0.045);
    inked(c, vec3(0.45, 0.28, 0.18), sdTaper(p, at2 + vec2(0.30, -0.10), at2 + vec2(0.05, -0.02), 0.085, 0.060), px);
    hand(c, (p - at2) / 3.0, vec2(0.006, 0.0), vec2(-1.0, 0.1), px / 3.0);
    // the two watch from below, lit by the lamp
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 f = (p - vec2(k * 0.19, -0.56 + 0.008 * sin(t * 2.0 + k))) / 2.0;
        if (k < 0.0) inked(c, vec3(0.16, 0.36, 0.62), sdEll(f - vec2(0.0, -0.160), vec2(0.100, 0.090)), px / 2.0);
        else inked(c, vec3(0.45, 0.28, 0.18), sdEll(f - vec2(0.0, -0.160), vec2(0.105, 0.090)), px / 2.0);
        head(c, f, k < 0.0 ? 0 : 1, vec2(-k * 0.4, 0.8), u > 1.5 ? 1.0 : -0.2, ease(1.5, 1.8, u) * (1.0 - ease(2.4, 2.8, u)), SKIN, t, px / 2.0);
    }
    return c;
}

// ---------------------------------------------------------------- the front row

/** A shoe seen from the side at `s`, its toe toward `k`. */
void shoe(inout vec3 c, vec2 q, vec2 s, float k, float px) {
    vec2 w = vec2((q.x - s.x) * k, q.y - s.y);
    float upper = min(sdEll(w - vec2(0.022, -0.006), vec2(0.034, 0.022)), sdBox(w - vec2(-0.012, 0.006), vec2(0.020, 0.028), 0.014));
    upper = max(upper, -(length(w - vec2(-0.010, 0.038)) - 0.017));
    inked(c, vec3(0.44, 0.22, 0.10), upper, px);
    inked(c, vec3(0.93, 0.76, 0.50), sdBox(w - vec2(0.012, -0.027), vec2(0.046, 0.006), 0.004), px);
    for (float i = 0.0; i < 3.0; i++)
        paint(c, vec3(1.0, 0.95, 0.85), sdSeg(w, vec2(-0.002 + 0.012 * i, 0.016 - 0.005 * i), vec2(0.008 + 0.012 * i, -0.002 - 0.005 * i)) - 0.0022, px);
    for (float i = -1.0; i < 2.0; i += 2.0)
        paint(c, vec3(1.0, 0.95, 0.85), abs(length(w - vec2(0.000 + 0.010 * i, 0.028)) - 0.009) - 0.0022, px);
}

/**
 * One of the front row on a velvet seat. `up` draws the knees to the chin and the feet onto the seat;
 * `toe` lets one stockinged foot down to feel the boards.
 */
void sitter(inout vec3 c, vec2 p, int hair, vec3 dress, vec3 sock, vec2 look, float up, float toe, float mood, bool dropped, float t, float px) {
    if (abs(p.x) > 0.26) return;
    float seat = sdBox(p - vec2(0.0, 0.02), vec2(0.108, 0.200), 0.07);
    inked(c, VELVET * 0.8, seat, px);
    float startle = up * (1.0 - up) * 0.12;
    vec2 q = p - vec2(0.0, startle);
    inked(c, dress, sdTaper(q, vec2(0.0, -0.095), vec2(0.0, 0.085), 0.078, 0.060), px);
    head(c, q - vec2(0.0, 0.215), hair, look, mood, up * (1.0 - ease(0.8, 1.0, up)), SKIN * (hair == 4 ? 0.82 : 1.0), t, px);
    inked(c, VELVET, sdBox(p - vec2(0.0, -0.160), vec2(0.115, 0.038), 0.022), px);
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 hip = vec2(k * 0.035, -0.120);
        vec2 knee = mix(vec2(k * 0.058, -0.205), vec2(k * 0.070, -0.010), up);
        vec2 foot = mix(vec2(k * 0.052, -0.405), vec2(k * 0.052, -0.128), up);
        if (k > 0.0 && toe > 0.0) { knee = mix(knee, vec2(0.085, -0.170), toe); foot = mix(foot, vec2(0.075, -0.405), toe); }
        leg(c, p, hip, knee, foot, k, dress * 0.75, sock, px);
        if (hair == 3 || hair == 5) for (float s = 0.0; s < 2.0; s++)
            paint(c, vec3(0.95), max(sdTaper(p, foot + vec2(0, -0.008), foot + vec2(k * 0.055, -0.018), 0.022, 0.017), abs(p.x - foot.x - k * (0.012 + 0.022 * s)) - 0.005), px);
    }
    // both hands: in the lap, or holding the shoes up out of the wet
    for (float k = -1.0; k < 2.0; k += 2.0) {
        vec2 h = mix(vec2(k * 0.030, -0.095), vec2(k * 0.118, 0.070), up);
        arm(c, q, vec2(k * 0.055, 0.075), mix(vec2(k * 0.100, -0.020), vec2(k * 0.135, -0.040), up), h, dress, px);
        if (up > 0.6 && toe <= 0.0) {
            if (!(k > 0.0 && dropped)) shoe(c, q, h + vec2(k * 0.006, 0.040), k, px);
        }
    }
}

/** The front row from the stage; `dry` is the end, under the house lights. */
vec3 row(vec2 p, float t, bool dry, bool standing, float px) {
    vec3 c = mix(vec3(0.16, 0.06, 0.12), vec3(0.34, 0.12, 0.16), sat(0.5 - p.y)) * (0.92 + 0.08 * sin(p.x * 50.0));
    if (dry) c = mix(vec3(0.62, 0.30, 0.24), vec3(0.85, 0.52, 0.32), sat(p.y));
    for (float k = 0.0; k < 2.0 && !dry; k++) {
        vec2 q = vec2(mod(p.x + 0.11 * k, 0.22) - 0.11, p.y - 0.40 - 0.17 * k);
        paint(c, mix(c, vec3(0.08, 0.03, 0.07), 0.8), min(length(q) - 0.045, sdEll(q + vec2(0.0, 0.075), vec2(0.078, 0.052))), px);
    }
    // the boards in front of the seats
    if (p.y < -0.30) {
        float r = floor(p.y * 24.0);
        c = WOOD * (0.80 + 0.25 * hash(vec2(r, floor((p.x + 0.41 * r) * 3.0))) + 0.1 * noise(p * vec2(30, 140)));
        paint(c, LINE, abs(p.y + 0.30) - 0.004, px);
    }
    float u = t - 17.6;
    for (int i = 0; i < 4; i++) {
        float k = float(i);
        int hair = i == 0 ? 3 : i == 1 ? 5 : i == 2 ? 4 : 6;
        vec3 dress = i == 0 ? vec3(0.18, 0.46, 0.36) : i == 1 ? vec3(0.22, 0.28, 0.52) : i == 2 ? vec3(0.92, 0.66, 0.16) : vec3(0.55, 0.24, 0.50);
        vec3 sock = i == 1 ? vec3(0.24, 0.62, 0.70) : i == 2 ? vec3(0.85, 0.20, 0.22) : vec3(0.92, 0.88, 0.80);
        vec2 at = vec2(-0.330 + 0.220 * k, i == 1 || i == 3 ? 0.075 : -0.015);
        float up = dry ? 1.0 : ease(0.25 + 0.28 * k, 0.60 + 0.28 * k, u);
        // the man with the mustache tries the floor, twice
        float toe = 0.0;
        if (dry && i == 1) toe = ease(21.5, 22.3, t) * (1.0 - ease(22.7, 23.1, t)) + ease(23.7, 24.6, t);
        vec2 look = dry ? vec2(i == 1 ? 0.3 : (1.5 - k) * 0.5, t > 26.7 ? 0.0 : -0.8) : vec2(sin(t * 1.7 + k) * 0.4, mix(0.2, -0.8, up));
        float mood = dry ? (t > 25.0 ? 0.8 : -0.4) : -up;
        // the hat lady lets a shoe fall at the end: it knocks on dry boards
        bool dropped = dry && i == 3 && t > 26.2;
        sitter(c, p - at, hair, dress, sock, look, up, toe, mood, dropped, t + k * 0.2, px);
    }
    if (!dry) {
        // the stage's blue waves play over them
        float l = 0.5 + 0.5 * cos(swell(vec2(p.x, p.y), t));
        c *= mix(vec3(0.55, 0.70, 1.0), vec3(0.95, 1.12, 1.25), l);
        if (p.y < -0.30) {
            c = mix(c, mix(vec3(0.05, 0.14, 0.34), vec3(0.36, 0.70, 0.82), l * l), 0.72);
            float ripple = abs(fract(p.y * 17.0 + 0.25 * sin(p.x * 17.0 + t * 2.0) + t * 0.4) - 0.5);
            c = mix(c, vec3(0.75, 0.92, 0.95), 0.35 * sat(1.0 - ripple * 9.0) * step(0.3, noise(p * vec2(7.0, 17.0))));
        }
    } else if (standing) {
        // the director has his comb back, and combs his one hair
        vec2 z = (p - vec2(0.285, -0.520)) / 1.25 + vec2(0.0, -0.200);
        float stroke = 0.5 + 0.5 * sin(t * 4.2);
        vec2 h = vec2(0.060, 0.262 - 0.035 * stroke);
        director(c, z, vec2(0.0, -0.200), vec2(-0.085, 0.000), h, vec2(-0.6, -0.2), 0.9, 0.0, t, px / 1.25);
        comb(c, rot(-0.5) * (z - h - vec2(-0.040, 0.000)), 0.060, 0.120, vec3(0.62, 0.16, 0.16), px / 1.25);
    }
    if (dry && t > 26.2) {
        float u = t - 26.2;
        float y = max(0.185 - 2.6 * u * u, -0.400 + 0.05 * abs(sin(max(u - 0.48, 0.0) * 12.0)) * exp(-max(u - 0.48, 0.0) * 5.0));
        shoe(c, p, vec2(0.455 - 0.03 * sat(u * 2.0), y), -1.0, px);
    }
    if (standing || !dry) curtains(c, p, t, px);
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.0 / iResolution.x;
    vec3 c;
    if (t < 5.9) {
        float z = 1.0 + 0.05 * ease(3.3, 5.9, t);
        float jolt = 0.008 * sin(t * 60.0) * step(0.75, t) * exp(-max(t - 0.75, 0.0) * 5.0);
        c = wide((p - vec2(0.0, -0.05)) / z + vec2(jolt, -0.05), t, px / z);
    } else if (t < 8.6) {
        float z = 1.0 + 0.04 * ease(5.9, 8.6, t);
        c = gift(p / z, t, px / z);
    } else if (t < 11.6) {
        float z = 1.0 + 0.05 * ease(10.0, 11.6, t);
        c = closeCombs(p / z, t, px / z);
    } else if (t < 17.6) {
        float z = 1.02 + 0.12 * ease(14.0, 17.6, t);
        c = wide((p - vec2(0.0, 0.06)) / z + vec2(0.0, 0.06), t, px / z);
    } else if (t < 20.8) {
        float z = 1.0 + 0.06 * ease(17.6, 20.8, t);
        c = row(p / z, t, false, false, px / z);
    } else if (t < 23.3 || t >= 26.1) {
        float z = 1.02 + 0.07 * ease(20.8, 23.3, t);
        c = row((p - vec2(0.0, -0.05)) / z + vec2(0.0, -0.05), t, true, true, px / z);
    } else {
        // close: the director and his one hair, the row small behind him
        c = row((p - vec2(-0.06, 0.08)) / 0.74, t, true, false, px / 0.74);
        float k = 1.55 + 0.10 * ease(23.3, 26.1, t);
        vec2 z = (p - vec2(0.17, -0.40)) / k + vec2(0.0, -0.200);
        float stroke = 0.5 + 0.5 * sin(t * 4.2);
        vec2 h = vec2(0.085, 0.265 - 0.035 * stroke);
        director(c, z, vec2(0.0, -0.200), vec2(-0.085, 0.000), h, vec2(0.6 * sin(t * 1.4), 0.2), 0.9, 0.0, t, px / k);
        comb(c, rot(-0.5) * (z - h - vec2(-0.050, 0.000)), 0.060, 0.120, vec3(0.62, 0.16, 0.16), px / k);
        curtains(c, p, t, px);
    }
    c *= 1.0 - 0.28 * pow(length(p * vec2(1.3, 0.75)), 2.6);
    c += (hash(fragCoord) - 0.5) / 255.0;
    fragColor = vec4(c, 1.0);
}
