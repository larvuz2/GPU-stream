// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V139: The captain and the ice. A side view half under water, with one rule: what is at the surface goes left
// with the wind, what is deep goes right. World units are screen widths at zoom 1 and the sea's level is zero;
// `camera` says what part of that world the frame shows. The last shot is a second composition in screen units,
// a fleet towed in a line toward the horizon, reached from the dark under the ice.

const vec3 LINE = vec3(0.07, 0.09, 0.18);
const float CUT = 21.5, TAUT = 16.4;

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
float fbm(vec2 p) { return 0.55 * noise(p) + 0.3 * noise(p * 2.1 + 3.7) + 0.15 * noise(p * 4.3 + 9.1); }
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float sdBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
/** A limb from `a` to `b`, `r1` thick at one end and `r2` at the other. */
float limb(vec2 p, vec2 a, vec2 b, float r1, float r2) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / max(dot(ba, ba), 1e-6));
    return length(pa - ba * h) - mix(r1, r2, h);
}
mat2 turn(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }

float gPx;
vec3 gC;
void paint(vec3 ink, float d) { gC = mix(gC, ink, sat(0.5 - d / gPx)); }
void inked(vec3 ink, float d) { paint(LINE, d - 0.0028); paint(ink, d); }

/** Where the elbow sits between shoulder and hand, both bones `len` long, bent to the side `s`. */
vec2 joint(vec2 a, vec2 b, float len, float s) {
    vec2 m = 0.5 * (a + b), d = b - a;
    float l = max(length(d), 1e-4);
    return m + s * vec2(-d.y, d.x) / l * sqrt(max(len * len - 0.25 * l * l, 0.0));
}

// ---------------------------------------------------------------- where things are

float iceX(float t) {
    if (t < 8.0) return -0.75 + 0.19 * (t - 2.6);
    float x = 0.276 + 0.07 * (min(t, TAUT) - 8.0);
    return x + 0.13 * max(t - TAUT, 0.0);
}
/** The ship goes backward, stops when the sail is up, and goes forward once the rope is taut. */
float shipX(float t) {
    float back = 0.20 - 0.062 * min(t, 4.0) - 0.024 * clamp(t - 4.0, 0.0, 6.0) - 0.012 * clamp(t - 10.0, 0.0, 3.0);
    float u = max(t - TAUT, 0.0);
    return back + 0.13 * (u - 0.5 * (1.0 - exp(-2.0 * u)));
}
float furl(float t) { return ease(11.3, 13.6, t); }
float wave(float x, float t) { return 0.006 * sin(x * 23.0 + t * 2.3) + 0.004 * sin(x * 41.0 + t * 3.1 + 1.7); }

/** Where the boot is: thrown off the deck, sinking to the left, turning, and leaving to the right. */
vec2 bootAt(float t) {
    vec2 a = vec2(shipX(6.3) - 0.10, 0.20);
    vec2 s = vec2(-0.30, 0.0);
    if (t < 7.0) {
        float u = sat((t - 6.3) / 0.7);
        return mix(a, s, u) + vec2(0.0, 0.14 * sin(3.14159 * u));
    }
    vec2 low = vec2(-0.50, -0.86);
    if (t < 8.7) {
        float u = (t - 7.0) / 1.7;
        return mix(s, low, u * (2.0 - u)) + vec2(0.015 * sin(t * 5.0), 0.0);
    }
    float u = max(t - 9.0, 0.0);
    vec2 go = low + vec2(0.20 * u * u / (u + 0.5), -0.10 * sat((t - 8.7) / 0.6) - 0.02 * u);
    return go;
}

// ---------------------------------------------------------------- the captain

/**
 * The captain, feet at the origin, facing right, about 0.2 tall. `mood` 0 proud, 1 shocked, 2 peering,
 * 3 stamping, 4 hauling, 5 throwing, 6 preening.
 */
void captain(vec2 p, int mood, float t, vec3 coat) {
    if (abs(p.x) > 0.25 || p.y < -0.03 || p.y > 0.33) return;
    vec3 skin = vec3(0.95, 0.66, 0.49);
    float lean = 0.0, chin = 0.0;
    vec2 hb = vec2(-0.052, 0.075), hf = vec2(0.055, 0.075);
    vec2 fb = vec2(-0.028, 0.008), ff = vec2(0.030, 0.008);
    float eyeX = 0.0, shut = step(0.95, fract(t * 0.37)), mouth = 0.0, brow = 0.0;
    if (mood == 0) { hf = vec2(0.030, 0.072); hb = vec2(-0.034, 0.072); chin = 0.006; shut = 1.0; }
    if (mood == 1) { hb = vec2(-0.085, 0.175); hf = vec2(0.085, 0.185); lean = -0.012; mouth = 1.0; brow = 1.0; shut = 0.0; }
    if (mood == 2) { hb = vec2(0.015, 0.078); hf = vec2(0.075, 0.086); lean = 0.018; eyeX = 1.0; mouth = 0.45; brow = 1.0; shut = 0.0; }
    if (mood == 3) {
        float s = abs(sin(t * 9.0));
        hb = vec2(-0.075, 0.14 + 0.02 * s); hf = vec2(0.075, 0.15 - 0.02 * s);
        ff = vec2(0.055, 0.03 + 0.04 * s); brow = -1.0; mouth = 0.6; shut = 0.0;
    }
    if (mood == 4) {
        float s = sin(t * 6.5);
        hf = vec2(0.035, 0.155 + 0.035 * s); hb = vec2(0.030, 0.155 - 0.035 * s);
        lean = -0.02 + 0.008 * s; shut = step(0.3, s); brow = -0.5;
        fb = vec2(-0.045, 0.008); ff = vec2(0.035, 0.008);
    }
    if (mood == 5) {
        float u = ease(14.35, 14.55, t);
        hf = mix(vec2(-0.085, 0.19), vec2(0.105, 0.17), u); hb = vec2(0.03, 0.09);
        lean = mix(-0.025, 0.028, u); mouth = u; shut = 0.0; fb = vec2(-0.045, 0.008); ff = vec2(0.045, 0.008);
    }
    if (mood == 6) { hf = vec2(0.032, 0.070); hb = vec2(-0.052, 0.070); chin = 0.012; lean = -0.010; shut = 1.0; }

    if (mood == 7) {
        float s = sin(t * 9.0);
        hb = vec2(-0.080, 0.185 + 0.012 * s); hf = vec2(0.082, 0.190 - 0.012 * s);
        ff = vec2(0.090, 0.066 + 0.006 * s); lean = -0.014; mouth = 1.0; brow = 1.0; shut = 0.0; eyeX = 1.0;
    }
    vec2 hip = vec2(lean * 0.3, 0.062);
    vec2 chest = vec2(lean, 0.118);
    vec2 head = vec2(lean * 1.4, 0.163 + chin * 0.4);
    // legs; the right boot is gone after the stamp, and a striped sock shows
    inked(vec3(0.16, 0.19, 0.33), limb(p, hip, fb + vec2(0.0, 0.012), 0.017, 0.013));
    inked(LINE, sdEll(p - fb - vec2(0.008, 0.0), vec2(0.022, 0.011)));
    inked(vec3(0.20, 0.23, 0.40), limb(p, hip, ff + vec2(0.0, 0.012), 0.018, 0.013));
    bool bare = t > 6.3;
    vec3 shoe = bare ? mix(vec3(0.95), vec3(0.88, 0.2, 0.18), step(0.5, fract(p.x * 120.0))) : LINE;
    inked(shoe, sdEll(p - ff - vec2(0.008, 0.0), vec2(0.022, 0.011)));
    // far arm
    vec2 sh = chest + vec2(-0.012, 0.008);
    vec2 e = joint(sh, hb, 0.038, -1.0);
    inked(coat * 0.7, min(limb(p, sh, e, 0.014, 0.012), limb(p, e, hb, 0.012, 0.010)));
    inked(skin * 0.85, length(p - hb) - 0.011);
    // coat with tails and gold
    float body = min(limb(p, hip + vec2(0.0, 0.004), chest, 0.034, 0.028), limb(p, hip, hip + vec2(-0.028, -0.022), 0.022, 0.006));
    inked(coat, body);
    for (int i = 0; i < 3; i++) paint(vec3(1.0, 0.80, 0.28), length(p - mix(hip, chest, 0.2 + 0.33 * float(i)) - vec2(0.016, 0.0)) - 0.0048);
    inked(vec3(1.0, 0.80, 0.28), sdEll(p - chest - vec2(-0.014, 0.020), vec2(0.020, 0.008)));
    // head
    vec2 q = p - head;
    inked(skin, sdEll(q, vec2(0.031, 0.033)));
    vec2 ey = q - vec2(0.012, 0.006);
    if (shut > 0.5) paint(LINE, max(abs(length(ey - vec2(0.0, 0.004)) - 0.0065) - 0.0018, ey.y));
    else {
        paint(vec3(1.0), length(ey) - 0.0075);
        paint(LINE, length(ey - vec2(0.002 + 0.002 * eyeX, -0.001 * eyeX)) - 0.0040);
        paint(vec3(1.0), length(ey - vec2(0.0035, 0.002)) - 0.0014);
    }
    paint(vec3(0.35, 0.20, 0.14), limb(q, vec2(0.002, 0.017 + 0.004 * brow), vec2(0.024, 0.017 - 0.002 * brow + 0.003 * abs(brow)), 0.0022, 0.0018));
    if (mouth > 0.2) inked(vec3(0.40, 0.07, 0.10), sdEll(q - vec2(0.016, -0.022), vec2(0.008, 0.009 * mouth)));
    // the nose and the moustache, the two things he is proudest of
    inked(skin * vec3(1.0, 0.86, 0.84), sdEll(q - vec2(0.032, -0.002), vec2(0.014, 0.012)));
    inked(vec3(0.42, 0.22, 0.12), min(limb(q, vec2(0.022, -0.012), vec2(0.048, -0.018 + 0.006 * chin / 0.012), 0.007, 0.002), limb(q, vec2(0.022, -0.012), vec2(-0.004, -0.020), 0.007, 0.002)));
    // the hat, too large, with a plume that the wind takes left
    vec2 h = q - vec2(-0.002, 0.030 + (mood == 1 ? 0.014 : 0.0));
    float flap = 0.004 * sin(t * 11.0);
    inked(vec3(0.94, 0.96, 1.0), limb(h, vec2(-0.008, 0.030), vec2(-0.072, 0.040 + flap), 0.012, 0.003));
    inked(vec3(0.13, 0.15, 0.29), min(sdEll(h - vec2(0.0, 0.010), vec2(0.028, 0.024)), limb(h, vec2(-0.050, 0.006), vec2(0.052, 0.006), 0.006, 0.006)));
    paint(vec3(1.0, 0.80, 0.28), sdEll(h - vec2(0.010, 0.014), vec2(0.008, 0.008)));
    // the line he hauls on, and the coil he winds up with
    vec3 hemp = vec3(0.90, 0.72, 0.42);
    if (mood == 5 && t < 14.45) inked(hemp, abs(length(p - hf - vec2(-0.004, -0.014)) - 0.022) - 0.0042);
    // near arm, over everything
    sh = chest + vec2(0.006, 0.006);
    e = joint(sh, hf, mood == 0 || mood == 6 ? 0.050 : 0.040, mood == 0 || mood == 6 ? 1.0 : -1.0);
    inked(coat, min(limb(p, sh, e, 0.016, 0.013), limb(p, e, hf, 0.013, 0.011)));
    inked(vec3(1.0, 0.80, 0.28), length(p - mix(e, hf, 0.82)) - 0.012);
    float hand = min(length(p - hf) - 0.012, limb(p, hf, hf + vec2(0.014, 0.001), 0.0058, 0.0048));
    if (mood == 1 || mood == 7) for (int i = 0; i < 4; i++) {
        // an open hand, fingers spread, so that it is read as alarm and nothing else
        float a = 0.5 + 0.55 * float(i);
        hand = min(hand, limb(p, hf, hf + 0.024 * vec2(cos(a), sin(a)), 0.0050, 0.0040));
    }
    inked(skin, hand);
}

// ---------------------------------------------------------------- the ship

/** A ship with its bow to the right; the waterline is at y 0. `f` is how far the sail is furled. */
void ship(vec2 p, float t, float f, int mood, vec3 hullInk, vec3 stripe, vec3 coat) {
    if (abs(p.x) > 0.75 || p.y > 1.02 || p.y < -0.16) return;
    float bob = 0.006 * sin(t * 2.1);
    p.y -= bob;
    vec3 wood = vec3(0.45, 0.27, 0.18);
    // mast, yards, stays
    paint(LINE, min(limb(p, vec2(0.05, 0.08), vec2(-0.21, 0.86), 0.0016, 0.0016), limb(p, vec2(0.40, 0.10), vec2(0.06, 0.86), 0.0016, 0.0016)));
    inked(wood, limb(p, vec2(0.06, 0.05), vec2(0.06, 0.90), 0.014, 0.008));
    // the flag streams left
    vec2 q = p - vec2(0.055, 0.875);
    float fl = max(max(q.x, -0.19 - q.x), abs(q.y - 0.014 * sin(q.x * 45.0 + t * 12.0) * sat(-q.x * 12.0)) - 0.030 * (1.0 + q.x * 3.6));
    inked(stripe, fl);
    // the sail, bellied to the left and cracking full in the first half second
    float full = 0.55 + 0.45 * ease(0.15, 0.4, t) + 0.09 * exp(-max(t - 0.4, 0.0) * 5.0) * sin((t - 0.4) * 28.0) * step(0.4, t);
    float y1 = 0.80, y0 = mix(0.27, 0.755, f);
    float u = sat((p.y - y0) / (y1 - y0));
    float belly = sin(3.14159 * (0.08 + 0.84 * u));
    float w = 0.44 * full * (1.0 - f) + 0.02;
    float left = 0.02 - w * belly - 0.004 * sin(p.y * 60.0 + t * 14.0) * (1.0 - f);
    float right = 0.085 - 0.10 * full * (1.0 - f) * sin(3.14159 * u);
    float sail = max(max(left - p.x, p.x - right), max(y0 - p.y, p.y - y1));
    float band = step(0.5, fract((p.y - y0) / (y1 - y0) * 3.5 + 0.12 * belly));
    vec3 cloth = mix(vec3(0.99, 0.95, 0.84), stripe, band * 0.85);
    float across = sat((p.x - left) / max(right - left, 0.01));
    cloth *= mix(0.72, 1.06, smoothstep(0.0, 0.45, across)) - 0.14 * smoothstep(0.6, 1.0, across);
    if (f > 0.9) {
        sail = limb(p, vec2(-0.12, 0.795), vec2(0.22, 0.795), 0.022, 0.022);
        cloth = vec3(0.95, 0.91, 0.80) * (0.8 + 0.2 * step(0.2, fract(p.x * 14.0)));
    }
    inked(cloth, sail);
    inked(wood, limb(p, vec2(-0.14, 0.81), vec2(0.24, 0.81), 0.010, 0.010));
    // the captain stands on the raised stern, at the left
    captain((p - vec2(-0.17, 0.115)) / 1.25, mood, t, coat);
    // the line he hauls on runs from the yard through his fists to the deck
    if (mood == 4) {
        vec2 grip = vec2(-0.128, 0.309 + 0.012 * sin(t * 6.5));
        inked(vec3(0.90, 0.72, 0.42), min(limb(p, vec2(-0.05, 0.805), grip, 0.0042, 0.0042), limb(p, grip, vec2(-0.155, 0.12), 0.0042, 0.0042)));
    }
    // hull
    float deck = p.y - (p.x < -0.09 ? 0.115 : 0.072 + 0.05 * ease(0.12, 0.32, p.x));
    float keel = -0.085 + 1.9 * pow(max(abs(p.x - 0.02) - 0.16, 0.0), 2.0) - p.y;
    float ends = max(-0.285 - p.x + 0.2 * max(-p.y, 0.0), p.x - 0.30 - 0.55 * max(p.y, 0.0));
    float hull = max(max(deck, keel), ends);
    inked(hullInk, hull);
    paint(vec3(1.0, 0.80, 0.30), max(hull + 0.006, abs(deck + 0.022) - 0.008));
    paint(hullInk * 0.62, max(hull + 0.006, abs(fract(p.y * 34.0) - 0.5) / 34.0 - 0.0018));
    for (int i = 0; i < 4; i++) {
        vec2 o = p - vec2(-0.13 + 0.11 * float(i), 0.018);
        inked(vec3(1.0, 0.86, 0.45), length(o) - 0.014);
    }
    inked(wood, limb(p, vec2(0.30, 0.11), vec2(0.43, 0.17), 0.009, 0.005));
    // stern rail in front of him
    inked(wood, min(limb(p, vec2(-0.285, 0.165), vec2(-0.09, 0.165), 0.006, 0.006), min(limb(p, vec2(-0.27, 0.11), vec2(-0.27, 0.165), 0.005, 0.005), limb(p, vec2(-0.10, 0.11), vec2(-0.10, 0.165), 0.005, 0.005))));
}

// ---------------------------------------------------------------- the penguin and the ice

/** Feet at the origin, about 0.13 tall. `back` turns its eyes and beak to the captain, `shy` blushes and hides. */
void penguin(vec2 p, float t, float back, float shy, float peep) {
    if (abs(p.x) > 0.12 || p.y < -0.02 || p.y > 0.17) return;
    float face = mix(1.0, -1.0, back);
    float lean = 0.006 * sin(t * 2.0);
    vec3 black = vec3(0.11, 0.13, 0.25);
    inked(vec3(1.0, 0.62, 0.12), min(sdEll(p - vec2(-0.018, 0.004), vec2(0.020, 0.008)), sdEll(p - vec2(0.022, 0.004), vec2(0.020, 0.008))));
    vec2 q = p - vec2(lean * sat(p.y * 10.0), 0.0);
    float body = min(sdEll(q - vec2(0.0, 0.052), vec2(0.040, 0.052)), sdEll(q - vec2(0.004 * face, 0.102), vec2(0.031, 0.030)));
    inked(black, body);
    paint(vec3(0.97, 0.98, 1.0), sdEll(q - vec2(0.008 * face, 0.047), vec2(0.028, 0.041)));
    vec2 h = q - vec2(0.004 * face, 0.102);
    h.x /= (face < 0.0 ? -1.0 : 1.0) * max(abs(face), 0.35);
    paint(vec3(0.97, 0.98, 1.0), sdEll(h - vec2(0.011, 0.000), vec2(0.018, 0.019)));
    vec2 ey = h - vec2(0.012, 0.005);
    paint(LINE, length(ey) - 0.0065);
    paint(vec3(1.0), length(ey - vec2(0.002, 0.002)) - 0.0022);
    // shut while the head is turned to us, so the jump from one side to the other is a blink
    float lid = max(max(shy * 0.55, step(0.93, fract(t * 0.43))), step(abs(face), 0.35));
    paint(black, max(length(ey) - 0.0075, 0.0065 - 0.013 * lid - ey.y));
    inked(vec3(1.0, 0.62, 0.12), limb(h, vec2(0.024, -0.004), vec2(0.050, -0.010 - 0.014 * shy), 0.008, 0.002));
    paint(mix(gC, vec3(0.98, 0.35, 0.40), 0.75 * shy), sdEll(h - vec2(0.010, -0.012), vec2(0.009, 0.006)));
    // flippers: at its sides, and one raised over the face when the whole fleet looks
    inked(black, limb(q, vec2(-0.034, 0.072), vec2(-0.052, 0.030), 0.010, 0.004));
    vec2 tip = mix(vec2(0.052, 0.030), vec2(0.002, 0.095), peep);
    inked(black, limb(q, vec2(0.034, 0.072), tip, 0.010, 0.006));
}

/** The part of the ice above the water, a small lump with a knob that will hold a rope. */
float lump(vec2 p) {
    float d = max(sdEll(p - vec2(0.0, -0.01), vec2(0.17, 0.075)), -p.y - 0.02);
    d = min(d, limb(p, vec2(-0.12, 0.0), vec2(-0.125, 0.092), 0.035, 0.018));
    return d + 0.008 * (noise(p * 38.0) - 0.5);
}
/** The mountain under it: how far inside or outside the keel `p` is. */
float deepIce(vec2 p) {
    if (p.y > 0.0) return 1.0;
    float y = -p.y;
    float w = 0.15 + 0.34 * ease(0.05, 0.9, y) - 0.06 * ease(1.3, 1.9, y) + 0.10 * ease(1.5, 2.2, y);
    w *= 1.0 - ease(2.25, 2.75, y);
    w += 0.09 * (fbm(vec2(y * 5.0, p.x < 0.0 ? 1.0 : 7.0)) - 0.5);
    return max(abs(p.x - 0.07 * sin(y * 2.3) - 0.10 * ease(0.2, 1.4, y)) - w, y - 2.7);
}

// ---------------------------------------------------------------- the boot

void boot(vec2 p, float t) {
    if (t < 6.3 || length(p) > 0.15) return;
    // its toe points where it is going: left while it sinks, and then round to the right
    float way = mix(-1.0, 1.0, ease(8.6, 9.4, t));
    float tumble = 0.22 * sin(t * 3.0) + 0.12 * (1.0 - ease(8.6, 9.4, t));
    p = turn(-tumble) * p;
    p.x /= (way < 0.0 ? -1.0 : 1.0) * max(abs(way), 0.35);
    float shaft = limb(p, vec2(-0.012, 0.045), vec2(-0.004, -0.010), 0.024, 0.022);
    float foot = limb(p, vec2(-0.004, -0.014), vec2(0.046, -0.022), 0.022, 0.018);
    inked(vec3(0.40, 0.20, 0.13), min(shaft, foot));
    inked(vec3(0.62, 0.34, 0.18), sdBox(p - vec2(-0.012, 0.052), vec2(0.029, 0.012), 0.006));
    inked(vec3(0.16, 0.09, 0.09), sdBox(p - vec2(0.016, -0.042), vec2(0.050, 0.007), 0.004));
    inked(vec3(1.0, 0.82, 0.3), sdBox(p - vec2(0.000, 0.005), vec2(0.012, 0.010), 0.002));
    paint(vec3(0.40, 0.20, 0.13), sdBox(p - vec2(0.000, 0.005), vec2(0.005, 0.004), 0.001));
}

// ---------------------------------------------------------------- sky and water

vec3 sky(vec2 p, float t, float h) {
    vec3 c = mix(vec3(0.80, 0.94, 1.0), vec3(0.26, 0.60, 0.95), sat(h * 1.2));
    c = mix(c, vec3(0.10, 0.36, 0.80), sat(h - 0.7));
    // clouds go left with the wind
    vec2 q = vec2(p.x + t * 0.07, h);
    float n = fbm(q * vec2(3.0, 6.5));
    float cl = ease(0.55, 0.68, n) * ease(0.04, 0.2, h);
    c = mix(c, mix(vec3(0.80, 0.86, 0.97), vec3(1.0, 0.99, 0.95), ease(0.6, 0.8, fbm(q * vec2(3.0, 6.5) + vec2(0.0, -0.25)))), cl);
    return c;
}

// ---------------------------------------------------------------- the camera

/** Center and zoom of the side view. */
vec3 camera(float t) {
    vec3 c = vec3(0.07, 0.45, 1.04);
    c = mix(c, vec3(-0.05, 0.44, 1.10), ease(0.4, 2.8, t));
    // close on the captain while the penguin goes by
    c = mix(c, vec3(shipX(t) - 0.04, 0.13, 1.85), ease(3.4, 4.3, t));
    c = mix(c, vec3(shipX(t) - 0.09, 0.14, 1.75), ease(5.9, 6.4, t));
    // down with the boot
    vec2 b = bootAt(min(t, 10.4));
    float dive = ease(6.7, 7.6, t) * (1.0 - ease(10.5, 11.5, t));
    c = mix(c, vec3(b.x + 0.19, b.y + 0.02, mix(1.25, 1.45, ease(7.6, 8.5, t)) - 0.15 * ease(9.6, 10.5, t)), dive);
    // up for the sail and the rope
    float up = ease(10.5, 11.5, t);
    c = mix(c, vec3(shipX(t) + 0.02, 0.34, 1.12), up);
    c = mix(c, vec3(shipX(t) - 0.08, 0.21, 1.80), ease(13.6, 14.1, t));
    c = mix(c, vec3((shipX(t) + iceX(t)) * 0.5 - 0.07, 0.20, 0.72), ease(14.6, 15.2, t));
    c = mix(c, vec3(shipX(t) - 0.02, 0.20, 1.55), ease(16.9, 17.5, t) * (1.0 - ease(18.3, 19.0, t)));
    // and down along the whole mountain
    c = mix(c, vec3(iceX(t) - 0.10, -0.55, 0.60), ease(18.5, 19.6, t));
    c = mix(c, vec3(iceX(t), -2.1, 0.75), ease(19.8, CUT, t));
    return c;
}

vec3 side(vec2 uv, float t, float px) {
    vec3 cam = camera(t);
    vec2 p = uv / cam.z + cam.xy;
    gPx = px / cam.z;
    float sx = shipX(t), ix = iceX(t);
    float surf = wave(p.x, t);
    gC = sky(uv * 0.8 + vec2(cam.x * 0.3, 0.0), t, p.y * 0.8);
    // the sun, high on the right
    float s = length(uv - vec2(0.33, 0.70)) - 0.045;
    gC += vec3(1.0, 0.85, 0.45) * exp(-max(s, 0.0) * 14.0) * 0.45 * step(surf, p.y);
    gC = mix(gC, vec3(1.0, 0.98, 0.86), sat(0.5 - s / px));
    // far sea, a band above the waterline that gives the picture its distance
    float far = 0.075 + 0.004 * sin(p.x * 17.0 - t * 1.4) - p.y;
    paint(mix(vec3(0.16, 0.48, 0.74), vec3(0.45, 0.76, 0.88), sat(1.0 - far * 18.0)), -far);
    paint(vec3(0.85, 0.96, 1.0), max(-far + 0.012, abs(fract(p.y * 55.0) - 0.5) / 55.0 - 0.0015) + 0.02 * step(noise(vec2(p.x * 22.0 + t * 1.6, floor(p.y * 55.0))), 0.68));
    // a barrel the ship passes whole
    vec2 behind = vec2(1.0);
    if (t < 3.34) {
        float along = mix(-0.34, 0.50, (t - 0.1) / 2.2);
        vec2 k = turn(0.14 * sin(t * 5.0)) * (p - vec2(sx + along, 0.028 + 0.008 * sin(t * 4.0)));
        behind = k;
    }
    int mood = t < 0.25 ? 0 : t < 1.7 ? 1 : t < 3.3 ? 4 : t < 3.6 ? 1 : t < 5.9 ? 2 : t < 7.2 ? 3 : t < 11.2 ? 2 : t < 13.8 ? 4 : t < 15.1 ? 5 : t < TAUT + 0.4 ? 2 : 6;
    ship(p - vec2(sx, 0.0), t, furl(t), mood, vec3(0.62, 0.30, 0.20), vec3(0.90, 0.24, 0.20), vec3(0.86, 0.14, 0.16));
    // a red buoy, fixed: the ship slides past it stern first
    vec2 b = p - vec2(-0.13, -0.006 + 0.008 * sin(t * 2.4));
    b = turn(-0.12 - 0.05 * sin(t * 2.4)) * b;
    if (abs(b.x) < 0.1) {
        inked(vec3(0.90, 0.20, 0.14), max(sdEll(b, vec2(0.040, 0.052)), -b.y - 0.03));
        inked(vec3(0.97), sdBox(b - vec2(0.0, 0.010), vec2(0.036, 0.008), 0.003));
        inked(LINE, limb(b, vec2(0.0, 0.05), vec2(0.0, 0.11), 0.005, 0.004));
        inked(vec3(1.0, 0.8, 0.2), length(b - vec2(0.0, 0.115)) - 0.013);
    }
    if (t < 3.34 && abs(behind.x) < 0.1) {
        inked(vec3(0.66, 0.40, 0.18), sdEll(behind, vec2(0.064, 0.054)) + 0.0);
        paint(LINE, max(sdEll(behind, vec2(0.064, 0.054)), min(abs(behind.x - 0.028), abs(behind.x + 0.028)) - 0.006));
    }
    // the ship's wake opens to the right, since it is going left, and to the left once it is towed
    if (t < 3.34) {
        // heaped up where the ship is pushing, which is its stern
        for (int i = 0; i < 7; i++) {
            float fi = float(i);
            float a = fract(t * 2.3 + hash(vec2(fi, 31.0)));
            vec2 o = vec2(sx - 0.285 - 0.05 * a * hash(vec2(fi, 8.0)) - 0.004 * fi, 0.004 + 0.075 * a * (1.0 - a) + 0.006 * sin(fi));
            inked(vec3(0.97, 1.0, 1.0), length(p - o) - 0.034 * (1.0 - 0.6 * a) * (1.0 - 0.07 * fi));
        }
    }
    float going = t < 3.34 ? 0.0 : t < 11.0 ? 1.0 : t > TAUT + 0.5 ? -1.0 : 0.0;
    if (going != 0.0) {
        float d = (p.x - sx - (going > 0.0 ? 0.30 : -0.28)) * going;
        if (d > 0.0 && d < 0.4) paint(vec3(0.95, 0.99, 1.0), abs(p.y - 0.008 - 0.012 * sin(d * 60.0 - t * 9.0) * d * 3.0) - 0.008 * (1.0 - d / 0.4));
    }

    // under the water: darker and bluer with depth
    float under = sat(0.5 - (p.y - surf) / gPx);
    if (under > 0.0) {
        float deep = max(-p.y, 0.0);
        vec3 w = mix(vec3(0.10, 0.62, 0.74), vec3(0.04, 0.30, 0.58), sat(deep * 1.8));
        w = mix(w, vec3(0.015, 0.09, 0.28), sat((deep - 0.5) * 0.9));
        w = mix(w, vec3(0.005, 0.025, 0.10), sat((deep - 1.5) * 0.7));
        // shafts of light, slanting from the sun
        float shaft = fbm(vec2((p.x + p.y * 0.35) * 9.0 + sin(t * 0.4), t * 0.25));
        w += vec3(0.10, 0.22, 0.22) * ease(0.55, 0.8, shaft) * exp(-deep * 2.2);
        // the hull still shows through near the top
        vec3 seen = mix(w, gC * vec3(0.45, 0.72, 0.85), sat(1.0 - deep * 11.0) * 0.75);
        gC = mix(gC, seen, under);
    }
    // the mountain of ice
    vec2 q = p - vec2(ix, 0.0);
    float d = deepIce(q);
    if (d < 0.08 && p.y < surf) {
        float deep = -p.y;
        vec3 ice = mix(vec3(0.56, 0.84, 0.95), vec3(0.14, 0.46, 0.80), sat(deep * 1.3));
        ice = mix(ice, vec3(0.05, 0.19, 0.52), sat((deep - 0.7) * 0.8));
        float facet = fbm(q * vec2(9.0, 5.5) + 2.0);
        ice *= 0.89 + 0.20 * ease(0.40, 0.66, facet) + 0.12 * ease(0.0, 0.08, d + 0.10) * step(q.x, 0.0);
        ice = mix(ice, vec3(0.85, 0.98, 1.0), sat(1.0 - abs(d + 0.008) / 0.008) * 0.55 * exp(-deep * 0.8));
        ice += vec3(0.08, 0.04, 0.02) * sat(-d * 6.0) * 0.0;
        gC += vec3(0.05, 0.14, 0.20) * exp(-max(d, 0.0) * 40.0) * step(0.0, d) * 0.8;
        paint(ice, d);
    }
    // specks: the upper water drifts left, the deep water right
    if (p.y < -0.04 && deepIce(p - vec2(ix, 0.0)) > 0.0) {
        float way = p.y > -0.55 ? 1.0 : -1.0;
        float speed = 0.07 * ease(0.0, 0.2, abs(p.y + 0.55));
        vec2 g = vec2((p.x + way * t * speed) * 16.0, p.y * 16.0);
        vec2 id = floor(g);
        if (hash(id) > 0.62) {
            vec2 o = fract(g) - 0.5 - 0.25 * (vec2(hash(id + 3.1), hash(id + 7.3)) - 0.5);
            float speck = length(o * vec2(0.45, 1.0)) - 0.035 - 0.03 * hash(id + 1.0);
            gC += vec3(0.35, 0.55, 0.60) * sat(0.5 - speck / (gPx * 16.0));
        }
    }
    // the boot, its splash, and its bubbles
    float big = 1.0 + 0.5 * ease(7.3, 8.3, t) * (1.0 - ease(10.6, 11.4, t));
    gPx /= big;
    boot((p - bootAt(t)) / big, t);
    gPx *= big;
    if (t > 7.0 && t < 8.0) {
        float a = t - 7.0;
        for (int i = 0; i < 9; i++) {
            float fi = float(i);
            vec2 o = vec2(-0.30, 0.0) + vec2((fi - 4.0) * 0.05 * a, (0.55 - 0.05 * abs(fi - 4.0)) * a - 1.1 * a * a);
            if (o.y > -0.01) inked(vec3(0.9, 0.98, 1.0), length(p - o) - 0.010 * (1.0 - a));
        }
    }
    if (t > 7.1 && t < 10.8) {
        for (int i = 0; i < 12; i++) {
            float fi = float(i);
            float born = 7.1 + 0.12 * fi;
            float a = t - born;
            if (a < 0.0 || a > 1.5) continue;
            vec2 o = bootAt(born) + vec2(0.03 * sin(fi * 2.4 + a * 6.0), 0.16 * a);
            float r = 0.005 + 0.007 * hash(vec2(fi, 2.0));
            if (o.y < -0.01) paint(vec3(0.75, 0.95, 1.0), abs(length(p - o) - r) - 0.0014);
        }
    }
    // the lump above the water, and who stands on it
    d = lump(q);
    if (p.y > surf - 0.012) {
        vec3 ice = mix(vec3(0.62, 0.82, 0.97), vec3(0.98, 1.0, 1.0), ease(-0.03, 0.05, q.y + 0.04 * q.x + 0.03 * noise(q * 24.0)));
        inked(ice, max(d, surf - 0.012 - p.y));
    }
    float back = ease(5.0, 5.3, t) * (1.0 - ease(6.2, 6.5, t)) + ease(15.6, 16.0, t) * (1.0 - ease(17.6, 18.0, t));
    float shy = max(ease(5.4, 5.9, t) * (1.0 - ease(7.0, 8.0, t)), ease(16.2, 16.8, t));
    penguin(p - vec2(ix + 0.03, 0.058), t, back, shy, 0.0);
    // the rope: thrown, caught on the knob, and drawn taut
    if (t > 14.4) {
        vec2 from = vec2(sx + 0.30, 0.11), knob = vec2(ix - 0.122, 0.072);
        float u = ease(14.45, 15.25, t);
        float sag = mix(0.02, mix(0.13, 0.012, ease(TAUT - 0.35, TAUT, t)), step(15.25, t));
        sag += 0.012 * exp(-max(t - TAUT, 0.0) * 4.0) * sin((t - TAUT) * 30.0) * step(TAUT, t);
        float d2 = 1.0;
        vec2 prev = from;
        for (int i = 1; i <= 14; i++) {
            float v = float(i) / 14.0 * u;
            vec2 at = mix(from, knob, v);
            at.y += (t < 15.25 ? 0.30 * sin(3.14159 * v) : -sag * sin(3.14159 * v));
            d2 = min(d2, limb(p, prev, at, 0.005, 0.005));
            prev = at;
        }
        inked(vec3(0.90, 0.72, 0.42), d2);
        if (u >= 1.0) inked(vec3(0.90, 0.72, 0.42), abs(sdEll(p - knob, vec2(0.028, 0.012))) - 0.005);
    }
    // spray off the wave tops, blown left
    for (int i = 0; i < 14; i++) {
        float fi = float(i);
        float a = fract(t * 0.8 + hash(vec2(fi, 5.0)));
        vec2 o = vec2(fract(hash(vec2(fi, 9.0)) - t * 0.11) * 1.8 - 0.9 + cam.x, 0.015 + 0.09 * a * (1.0 - a) * 3.0);
        paint(vec3(0.97, 1.0, 1.0), limb(p, o, o + vec2(0.022, -0.003), 0.0042 * (1.0 - a), 0.001));
    }
    // the bright line of the surface
    gC = mix(gC, vec3(0.90, 0.99, 1.0), sat(1.0 - abs(p.y - surf) / (0.0045 + gPx)) * 0.9);
    return gC;
}

// ---------------------------------------------------------------- the fleet

/** Screen place and size of the `k`th ship, the captain's being the first. */
vec3 berth(int k) {
    return k == 0 ? vec3(-0.10, -0.23, 0.55) : k == 1 ? vec3(-0.29, -0.055, 0.38) : k == 2 ? vec3(0.21, 0.015, 0.30)
        : k == 3 ? vec3(-0.07, 0.10, 0.22) : k == 4 ? vec3(0.23, 0.155, 0.17) : k == 5 ? vec3(-0.25, 0.19, 0.13)
        : k == 6 ? vec3(0.03, 0.225, 0.095) : vec3(-0.10, 0.246, 0.07);
}

vec3 fleet(vec2 uv, float t, float px) {
    float u = t - CUT;
    // out from the captain until the last ship is in, then a slow drift
    float z = mix(2.6, 1.0, ease(0.2, 2.7, u)) * (1.0 + 0.012 * max(u - 2.7, 0.0));
    vec2 anchor = mix(vec2(0.0, -0.17), vec2(0.0, -0.05), ease(0.2, 2.7, u));
    uv = (uv - anchor) / z + anchor;
    px /= z;
    const float HZ = 0.262;
    float up = uv.y - HZ;
    vec3 c;
    if (up > 0.0) c = sky(uv * 0.9, t, up * 1.4);
    else {
        float down = -up;
        c = mix(vec3(0.42, 0.78, 0.90), vec3(0.04, 0.34, 0.60), sat(down * 1.6));
        c = mix(c, vec3(0.02, 0.17, 0.40), sat((down - 0.6) * 1.4));
        float row = 1.0 / (down + 0.06);
        float rip = noise(vec2(uv.x * row * 4.0 + t * 0.9, row * 9.0 + t * 0.5));
        c += vec3(0.16, 0.24, 0.26) * ease(0.64, 0.82, rip);
        c *= 1.0 - 0.14 * ease(0.55, 0.75, noise(vec2(uv.x * row * 2.0 - 4.0, row * 5.0)));
    }
    float s = length(uv - vec2(0.34, 0.74)) - 0.045;
    c += vec3(1.0, 0.85, 0.45) * exp(-max(s, 0.0) * 14.0) * 0.45 * step(0.0, up);
    c = mix(c, vec3(1.0, 0.98, 0.86), sat(0.5 - s / px));
    gC = c;
    gPx = px;
    vec2 icy = vec2(0.12, -0.34) + vec2(0.0, 0.004 * sin(t * 2.0));
    for (int k = 7; k >= 0; k--) {
        vec3 at = berth(k);
        float sc = at.z;
        // the rope to the one ahead
        vec2 a = at.xy + vec2(0.30, 0.10) * sc;
        vec2 b = k == 0 ? icy + vec2(-0.20, 0.10) : berth(k - 1).xy + vec2(-0.27, 0.13) * berth(k - 1).z;
        float d = 1.0;
        vec2 prev = a;
        for (int i = 1; i <= 8; i++) {
            float v = float(i) / 8.0;
            vec2 q = mix(a, b, v);
            q.y -= 0.045 * sc * sin(3.14159 * v);
            d = min(d, limb(uv, prev, q, 0.0045 * sc + 0.0006, 0.0045 * sc + 0.0006));
            prev = q;
        }
        inked(vec3(0.95, 0.78, 0.45), d);
        vec3 hull = k == 0 ? vec3(0.62, 0.30, 0.20) : 0.46 + 0.30 * cos(6.283 * (hash(vec2(float(k), 3.0)) + vec3(0.0, 0.33, 0.67)));
        vec3 stripe = k == 0 ? vec3(0.90, 0.24, 0.20) : 0.55 + 0.42 * cos(6.283 * (hash(vec2(float(k), 7.0)) + vec3(0.0, 0.33, 0.67)));
        vec2 l = (uv - at.xy) / sc;
        // the sheets of far ships are thicker in their own units, so that they do not break up
        gPx = px / sc;
        float cheer = 23.9 + 0.45 * float(k);
        ship(l, t + 0.7 * float(k), 1.0, k == 0 && t > 27.7 ? 7 : (k == 1 || k == 2) && t > 27.7 ? 1 : t > cheer && t < cheer + 1.3 ? 1 : k == 0 ? 6 : (k % 2 == 1 ? 2 : 6), hull, stripe, k == 0 ? vec3(0.86, 0.14, 0.16) : 0.45 + 0.40 * cos(6.283 * (hash(vec2(float(k), 11.0)) + vec3(0.0, 0.33, 0.67))));
        gPx = px;
        // its foam and its shadow on the water
        gC = mix(gC, vec3(0.90, 0.98, 1.0), sat(0.5 - sdEll(uv - at.xy - vec2(0.0, -0.035 * sc), vec2(0.34, 0.016 + 0.004 * sin(t * 4.0 + float(k))) * sc) / px) * 0.85);
    }
    // the ice in front, its blue body under it, and the penguin
    vec2 q = (uv - icy) / 1.45;
    gPx = px / 1.45;
    paint(vec3(0.16, 0.56, 0.76), sdEll(q - vec2(0.02, -0.045), vec2(0.20, 0.055)) + 0.012 * (noise(q * 20.0) - 0.5));
    float d = lump(q);
    inked(mix(vec3(0.62, 0.82, 0.97), vec3(0.98, 1.0, 1.0), ease(-0.03, 0.05, q.y + 0.03 * noise(q * 24.0))), d);
    float back = ease(25.2, 25.6, t) * (1.0 - ease(27.2, 27.6, t));
    float peep = ease(25.8, 26.3, t) * (1.0 - ease(27.1, 27.5, t));
    penguin(q - vec2(0.03, 0.058), t, back, 1.0, peep);
    inked(vec3(0.95, 0.78, 0.45), abs(sdEll(q - vec2(-0.122, 0.072), vec2(0.028, 0.012))) - 0.005);
    gPx = px;
    // the lost boot comes up ahead of them all, where it has been going
    float rise = ease(27.5, 28.1, t);
    if (rise > 0.0) {
        vec2 at = vec2(0.22, -0.53) + vec2(0.012 * sin(t * 3.0), mix(-0.10, 0.0, rise) + 0.02 * sin(3.14159 * sat((t - 27.5) / 0.9)));
        vec2 l = (uv - at) / 1.5;
        gPx = px / 1.5;
        boot(l, t);
        gPx = px;
        gC = mix(gC, vec3(0.92, 0.99, 1.0), sat(0.5 - abs(sdEll(uv - at + vec2(0.0, 0.06), vec2(0.10 + 0.05 * fract(t), 0.014 + 0.006 * fract(t)))) / px + 0.003 / px) * rise);
    }
    return gC;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float px = 1.3 / iResolution.x;
    vec3 c = t < CUT ? side(uv, t, px) : fleet(uv, t, px);
    // through the dark of the deep from one composition to the other
    c = mix(c, vec3(0.01, 0.04, 0.14), 1.0 - ease(0.0, 0.22, abs(t - CUT)));
    c *= 1.0 - 0.16 * dot(uv * vec2(0.9, 0.35), uv * vec2(0.9, 0.35));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
