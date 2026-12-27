// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V112: the puddle that runs away. Road lengths are meters, the eye H above the road. The air over the road
// has an index that falls toward the tar as exp(-y / HOT), for which a ray's path is known exactly: a ray that
// comes down more gently than the critical slope turns back up as 2 HOT ln cosh and leaves for the sky, a
// steeper one reaches the road. Everything seen under the horizon is looked up along that path, so the water,
// the upside-down van, and the distance it keeps are the path's doing. Heights of the layer are exaggerated.

const float H = 1.4;
const float HOT = 0.05;
const float CRIT = 0.215;
const float FOCAL = 1.7;
const float HORIZON = 0.075;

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
/** A limb from `a` to `b` whose radius goes from `ra` to `rb`. */
float limb(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }

// ---------------------------------------------------------------- where the camel is

/** Seconds of standstill gathered by `t` while the speed eases out over `a` to `b`. */
float idled(float a, float b, float t) {
    float k = sat((t - a) / (b - a));
    return (b - a) * (k * k * k - 0.5 * k * k * k * k) + max(t - b, 0.0);
}
/** Meters ridden by `t`: a steady pace, a stop beside the dry duck, then on and much faster. */
float ridden(float t) {
    return 4.0 * (t - idled(2.6, 3.4, t) + idled(4.7, 5.3, t)) + 4.5 * 0.5 * (t - 6.4 + sqrt((t - 6.4) * (t - 6.4) + 0.4));
}
/** How far ahead the van is. It drives as fast as the camel rides, then stops and is caught. */
float vanAhead(float t) { return mix(24.0, 9.6, ease(24.2, 27.2, t)); }

// ---------------------------------------------------------------- the desert road

vec3 sky(float x, float el) {
    vec3 c = mix(vec3(0.72, 0.66, 0.52), vec3(0.16, 0.45, 0.78), ease(0.0, 0.16, el));
    c = mix(c, vec3(0.02, 0.16, 0.55), ease(0.14, 0.55, el));
    vec2 sun = vec2(x - 0.30, el - 0.40);
    c += vec3(1.0, 0.8, 0.45) * (0.45 * exp(-dot(sun, sun) * 90.0));
    paint(c, vec3(1.6, 1.4, 0.9), length(sun) - 0.028, 0.003);
    vec2 q = vec2(x * 7.0 + iTime * 0.05, el * 26.0);
    float cloud = noise(q) * 0.6 + noise(q * 2.3) * 0.4;
    c = mix(c, vec3(1.05, 1.0, 0.95), ease(0.56, 0.80, cloud) * ease(0.05, 0.12, el) * ease(0.36, 0.2, el));
    // mesas, two depths
    for (int i = 0; i < 2; i++) {
        float f = float(i);
        float n = noise(vec2(x * (7.0 + 5.0 * f) + 3.0 * f, 0.5));
        float top = (0.012 + 0.012 * f) + 0.075 * ease(0.45, 0.62, n) * (1.0 - 0.45 * f) + 0.004 * noise(vec2(x * 90.0, f));
        float strata = 0.9 + 0.1 * sin(el * 900.0);
        paint(c, (i == 0 ? vec3(0.34, 0.23, 0.33) : vec3(0.42, 0.17, 0.12)) * strata, el - top, 0.002);
    }
    return c;
}

/** The ground at `X` across and `z` of the world, `far` away. */
vec3 ground(float X, float z, float far) {
    float soft = far * 0.0016 + 0.01;
    float grain = noise(vec2(X * 9.0, z * 9.0)) * sat(12.0 / far);
    vec3 c = vec3(0.62, 0.34, 0.13) * (0.85 + 0.25 * noise(vec2(X * 0.6, z * 0.25)) + 0.15 * grain);
    paint(c, vec3(0.42, 0.20, 0.07), length(fract(vec2(X, z) * 0.7) - 0.5) - 0.11 * step(0.82, hash(floor(vec2(X, z) * 0.7))), soft);
    float road = abs(X) - 4.0;
    vec3 tar = vec3(0.045, 0.032, 0.045) * (0.8 + 0.5 * grain + 0.25 * noise(vec2(X * 1.3, z * 0.12)));
    tar *= 1.0 - 0.25 * exp(-pow((abs(abs(X) - 2.0) - 0.8) / 0.25, 2.0));
    paint(c, tar, road, soft);
    paint(c, vec3(0.72, 0.68, 0.55), abs(abs(X) - 3.6) - 0.09, soft);
    float dash = max(abs(X) - 0.1, abs(fract(z / 6.0) - 0.5) * 6.0 - 1.4);
    paint(c, vec3(0.90, 0.58, 0.06), dash, soft);
    return c;
}

/** The ice-cream van from behind, standing on the road at its own origin, over `c`. */
void van(inout vec3 c, vec2 p, float soft) {
    for (float side = -1.0; side < 2.0; side += 2.0) paint(c, vec3(0.012), sdBox(p - vec2(side * 1.0, 0.28), vec2(0.27, 0.34), 0.1), soft);
    paint(c, vec3(0.93, 0.86, 0.70), sdBox(p - vec2(0.0, 1.42), vec2(1.45, 1.08), 0.28), soft);
    paint(c, vec3(0.06, 0.38, 0.40), max(sdBox(p - vec2(0.0, 1.42), vec2(1.45, 1.08), 0.28), p.y - 1.05), soft);
    // striped awning and the serving window
    paint(c, vec3(0.05, 0.10, 0.16), sdBox(p - vec2(0.0, 1.66), vec2(0.95, 0.40), 0.08), soft);
    float awn = sdBox(p - vec2(0.0, 2.14), vec2(1.3, 0.18), 0.04);
    awn = max(awn, -(length(vec2(fract(p.x / 0.42 + 0.5) - 0.5, (p.y - 1.94) / 0.42)) * 0.42 - 0.13));
    paint(c, mix(vec3(0.80, 0.04, 0.05), vec3(0.95, 0.90, 0.80), step(0.5, fract(p.x / 0.84))), awn, soft);
    for (float side = -1.0; side < 2.0; side += 2.0) paint(c, vec3(1.0, 0.25, 0.03), sdEll(p - vec2(side * 1.12, 0.72), vec2(0.17, 0.13)), soft);
    paint(c, vec3(0.9), sdBox(p - vec2(0.0, 0.66), vec2(0.45, 0.14), 0.04), soft);
    // the cone on the roof, which says which way is up
    float t = (p.y - 2.42) / 0.75;
    float cone = max(abs(p.x) - 0.42 * sat(t), max(2.42 - p.y, p.y - 3.17));
    vec3 wafer = vec3(0.75, 0.36, 0.08) * (0.8 + 0.3 * step(0.5, fract((p.x + p.y) * 4.0)) * step(0.5, fract((p.x - p.y) * 4.0)));
    paint(c, wafer, cone, soft);
    paint(c, vec3(0.95, 0.35, 0.45), smin(length(p - vec2(0.0, 3.36)) - 0.44, length(p - vec2(0.22, 3.12)) - 0.2, 0.2), soft);
    paint(c, vec3(0.75, 0.01, 0.03), length(p - vec2(0.05, 3.88)) - 0.16, soft);
}

/** A roadside post with a red band, or a cactus, at its own origin. */
void roadside(inout vec3 c, vec2 p, float soft, float kind) {
    if (kind < 0.6) {
        paint(c, vec3(0.10, 0.05, 0.03), sdBox(p - vec2(0.0, 0.7), vec2(0.11, 0.7), 0.04), soft);
        paint(c, vec3(0.9, 0.85, 0.75), sdBox(p - vec2(0.0, 1.22), vec2(0.13, 0.16), 0.02), soft);
        return;
    }
    float d = limb(p, vec2(0.0, 0.0), vec2(0.0, 2.6), 0.28, 0.25);
    d = min(d, min(limb(p, vec2(0.0, 1.1), vec2(-0.7, 1.2), 0.17, 0.17), limb(p, vec2(-0.7, 1.2), vec2(-0.72, 2.0), 0.17, 0.16)));
    d = min(d, min(limb(p, vec2(0.0, 1.5), vec2(0.65, 1.55), 0.16, 0.16), limb(p, vec2(0.65, 1.55), vec2(0.66, 2.35), 0.16, 0.15)));
    vec3 green = vec3(0.04, 0.19, 0.09) * (0.8 + 0.5 * step(0.5, fract(p.x * 6.0)) + 0.5 * sat(p.x * 1.5));
    paint(c, green, d, soft);
}

/**
 * A rubber duck as tall as a child, facing left, at its own origin on the road. It stands where the water
 * seems to be, so from afar it floats with its picture under it, and close by it stands on dry tar.
 */
void duck(inout vec3 c, vec2 p, float soft) {
    float body = smin(sdEll(p - vec2(0.06, 0.30), vec2(0.50, 0.30)), limb(p, vec2(0.30, 0.36), vec2(0.60, 0.56), 0.17, 0.02), 0.12);
    body = max(body, 0.02 - p.y);
    float skull = length(p - vec2(-0.20, 0.74)) - 0.27;
    float d = smin(body, skull, 0.05);
    paint(c, vec3(0.06, 0.02, 0.015), d - 0.035, soft);
    float lit = sat(0.45 + dot(p - vec2(0.0, 0.45), vec2(0.6, 0.9)));
    paint(c, mix(vec3(0.85, 0.38, 0.01), vec3(1.5, 1.05, 0.04), lit), d, soft);
    paint(c, vec3(0.80, 0.40, 0.01), abs(sdEll(p - vec2(0.14, 0.32), vec2(0.22, 0.13))) - 0.018 + step(0.34, p.y), soft);
    float bill = smin(sdEll(p - vec2(-0.48, 0.70), vec2(0.17, 0.065)), sdEll(p - vec2(-0.45, 0.62), vec2(0.12, 0.045)), 0.02);
    paint(c, vec3(0.06, 0.02, 0.015), bill - 0.03, soft);
    paint(c, vec3(0.95, 0.16, 0.01), bill, soft);
    paint(c, vec3(0.015), length(p - vec2(-0.27, 0.82)) - 0.05, soft);
    paint(c, vec3(1.3), length(p - vec2(-0.29, 0.84)) - 0.018, soft);
}

/** The height at which the ray of a pixel passes `z` meters ahead, straight or bent. */
float heightAt(float z, float s, bool bent, float turn_z, float turn_y, float far_s) {
    if (!bent) return s * z + H;
    float u = abs(z - turn_z) * far_s / (2.0 * HOT);
    return turn_y + 2.0 * HOT * (u + log(1.0 + exp(-2.0 * u)) - 0.693147);
}

/** What the eye at `H` sees through the pixel at `uv`. */
vec3 road(vec2 uv, float t) {
    float s = (uv.y - HORIZON) / FOCAL;  // height gained per meter ahead
    float sx = uv.x / FOCAL;
    float gone = ridden(t);
    float ground_z = 1e4, turn_z = 1e4, turn_y = 0.0, far_s = 0.0;
    bool bent = false;
    if (s < 0.0) {
        far_s = sqrt(s * s + CRIT * CRIT * exp(-H / HOT));
        float a = max(H / (2.0 * HOT) + log(far_s / CRIT), 0.0);
        float zt = (a + log(1.0 + sqrt(max(1.0 - exp(-2.0 * a), 0.0)))) * 2.0 * HOT / far_s;
        // the hot air boils, so the water's near edge shivers
        float boil = noise(vec2(sx * zt * 2.0, zt * 0.55 - t * 3.0)) - 0.5 + 0.6 * (noise(vec2(sx * zt * 5.0 + t, zt * 1.7)) - 0.5);
        float crit = CRIT * (1.0 + 0.16 * boil) * ease(4.3, 3.2, abs(sx * zt));
        if (far_s < crit) {
            bent = true;
            turn_z = zt;
            turn_y = -2.0 * HOT * log(far_s / CRIT);
        } else {
            ground_z = H / -s;
        }
    }
    vec3 c;
    float out_s = bent ? far_s : s;
    if (ground_z < 1e4) {
        c = ground(sx * ground_z, ground_z + gone, ground_z);
        c = mix(c, vec3(0.70, 0.55, 0.40), sat((ground_z - 30.0) / 260.0));
    } else {
        c = sky(sx + 0.001 * sin(uv.y * 300.0 + t * 8.0) * exp(-abs(uv.y - HORIZON) * 30.0), out_s);
    }
    // what stands on the road, far to near, each met at the height the path has there
    float D = vanAhead(t);
    for (int i = 0; i < 13; i++) {
        bool isVan = i == 12;
        float z, X, kind = 0.0;
        if (isVan) {
            z = D;
            X = mix(1.9, 1.45, ease(24.2, 27.2, t)) + 0.12 * sin(t * 1.7) * (1.0 - ease(24.2, 25.0, t));
        } else {
            float slot = float(11 - i);
            float wrapped = mod(slot * 8.0 - gone, 96.0);
            z = wrapped + 3.0;
            float id = mod(slot + 12.0 * floor((gone - slot * 8.0) / 96.0 + 1.0), 997.0);
            kind = hash(vec2(id, 3.0));
            X = (mod(slot, 2.0) < 0.5 ? -1.0 : 1.0) * (kind < 0.6 ? 4.7 : 6.5 + 4.0 * hash(vec2(id, 5.0)));
        }
        if (z > ground_z) continue;
        float y = heightAt(z, s, bent, turn_z, turn_y, far_s);
        vec2 p = vec2(sx * z - X, y + (isVan ? 0.02 * sin(t * 19.0) * (1.0 - ease(25.0, 26.0, t)) : 0.0));
        if (abs(p.x) > 2.0 || p.y > 4.4 || p.y < -0.4) continue;
        float soft = z / (FOCAL * iResolution.x) * 1.4;
        if (p.y < 0.5) c *= 1.0 - 0.45 * exp(-dot(p * vec2(0.8, 4.0), p * vec2(0.8, 4.0)));
        if (isVan) van(c, p, soft);
        else roadside(c, p, soft, kind);
    }
    float z = 16.8 - gone;
    if (t < 9.0 && z > 1.5 && z < ground_z) {
        vec2 p = vec2(sx * z - mix(0.85, 2.8, ease(5.2, 15.0, z)), heightAt(z, s, bent, turn_z, turn_y, far_s)) / 0.76;
        if (abs(p.x) < 0.8 && p.y < 1.2 && p.y > -0.2) {
            if (p.y < 0.3) c *= 1.0 - 0.5 * exp(-dot(p * vec2(2.0, 9.0), p * vec2(2.0, 9.0)));
            duck(c, p, z / (FOCAL * iResolution.x) * 1.8);
        }
    }
    return c;
}

// ---------------------------------------------------------------- the camel

const vec3 HIDE = vec3(0.60, 0.29, 0.09);
const vec3 HIDE_DARK = vec3(0.30, 0.12, 0.045);
const vec3 LINE = vec3(0.06, 0.02, 0.015);

/** Lays a part of the camel: a dark edge, then the hide, lit from the upper right with a rim of sun. */
void part(inout vec3 c, vec3 ink, float d, float soft, vec2 p, vec2 centre) {
    paint(c, LINE, d - 0.006, soft);
    float lit = sat(0.55 + 2.6 * dot(p - centre, vec2(0.7, 0.55)));
    vec3 col = ink * mix(vec3(0.55, 0.48, 0.70), vec3(1.18, 1.10, 0.92), lit);
    col += vec3(0.5, 0.28, 0.08) * ease(-0.016, -0.002, d) * ease(0.45, 0.8, lit);
    col *= 0.93 + 0.14 * noise(p * vec2(260.0, 130.0));
    paint(c, col, d, soft);
}

float gTongue = 1.0;  // 0 keeps the tongue in

/**
 * The head in profile, looking right, its eye near `o`. `pant` moves the jaw and tongue, `shut` closes the
 * lids, and `lick` turns the tongue up to the ice cream.
 */
void head(inout vec3 c, vec2 q, float soft, float t, float pant, float shut, float lick) {
    // ears, a little late behind the head
    float flick = 0.012 * sin(t * 4.3 - 1.0);
    part(c, HIDE_DARK, limb(q, vec2(-0.045, 0.045), vec2(-0.085 + flick, 0.11), 0.022, 0.006), soft, q, vec2(-0.06, 0.08));
    // tongue behind the lips: hangs and flaps as the camel pants
    float flap = sin(t * 9.0);
    vec2 a = vec2(0.135, -0.062);
    vec2 b = a + mix(vec2(0.035, -0.055 - 0.012 * pant), vec2(0.07, -0.015), lick);
    vec2 d = b + mix(vec2(-0.012 + 0.02 * flap, -0.065), vec2(0.045, 0.035 + 0.01 * flap), lick);
    float tongue = smin(limb(q, a, b, 0.022, 0.028), limb(q, b, d, 0.028, 0.024), 0.02);
    tongue += 1.0 - gTongue;
    paint(c, LINE, tongue - 0.006, soft);
    paint(c, vec3(0.80, 0.14, 0.20) + 0.2 * exp(-pow((q.x - b.x) / 0.02, 2.0)), tongue, soft);
    paint(c, vec3(0.45, 0.03, 0.08), max(sdSeg(q, a, b) - 0.003, tongue + 0.008), soft);
    // jaw
    float jaw = limb(q, vec2(0.0, -0.05), vec2(0.135, -0.082 - 0.012 * pant), 0.04, 0.026);
    part(c, HIDE, jaw, soft, q, vec2(0.05, -0.04));
    // skull and the long soft muzzle
    float skull = smin(sdEll(q - vec2(-0.01, 0.0), vec2(0.085, 0.072)), limb(q, vec2(0.02, -0.005), vec2(0.155, -0.028), 0.055, 0.046), 0.035);
    skull = smin(skull, length(q - vec2(0.168, -0.035)) - 0.045, 0.02);
    part(c, HIDE, skull, soft, q, vec2(0.02, 0.0));
    paint(c, vec3(0.80, 0.52, 0.28), max(length(q - vec2(0.17, -0.035)) - 0.052, skull + 0.004), 0.03);
    // split lip, nostril, mouth
    paint(c, LINE, sdSeg(q, vec2(0.19, -0.04), vec2(0.196, -0.072)) - 0.003, soft);
    paint(c, LINE, sdSeg(q, vec2(0.19, -0.043), vec2(0.075, -0.058)) - 0.003, soft);
    paint(c, LINE, limb(q, vec2(0.168, -0.004), vec2(0.188, -0.018), 0.008, 0.003), soft);
    // eye with a heavy lid and long lashes
    vec2 e = q - vec2(0.022, 0.018);
    float white = sdEll(e, vec2(0.031, 0.027));
    paint(c, LINE, white - 0.005, soft);
    paint(c, vec3(0.92, 0.88, 0.80), white, soft);
    paint(c, vec3(0.015), max(length(e - vec2(0.009, -0.004)) - 0.018, white), soft);
    paint(c, vec3(1.3), max(length(e - vec2(0.003, 0.003)) - 0.006, white), soft);
    float lid = 0.017 - 0.048 * shut;
    paint(c, HIDE * 0.95, max(white - 0.004, lid - e.y), soft);
    paint(c, LINE, max(abs(e.y - lid) - 0.004, white - 0.006), soft);
    for (int i = 0; i < 3; i++) {
        float x = -0.008 + 0.017 * float(i);
        paint(c, LINE, limb(e, vec2(x, lid + 0.002), vec2(x + 0.02, lid + 0.018), 0.004, 0.001), soft);
    }
    if (shut > 0.85) {
        paint(c, HIDE, white - 0.009, soft);
        paint(c, LINE, max(abs(length(e - vec2(0.0, -0.022)) - 0.032) - 0.0045, 0.0 - e.y), soft);
        paint(c, LINE, limb(e, vec2(0.029, -0.004), vec2(0.046, 0.004), 0.0045, 0.001), soft);
    }
    paint(c, HIDE_DARK, sdSeg(e, vec2(-0.03, 0.044), vec2(0.022, 0.05)) - 0.006, soft);
    // near ear
    part(c, HIDE, limb(q, vec2(-0.06, 0.035), vec2(-0.118 + flick, 0.082), 0.027, 0.008), soft, q, vec2(-0.08, 0.06));
    paint(c, vec3(0.60, 0.20, 0.14), limb(q, vec2(-0.069, 0.042), vec2(-0.106 + flick, 0.072), 0.011, 0.003), soft);
    // a cycling cap, teal, pushed back
    vec2 k = q - vec2(-0.012, 0.064);
    float cap = max(sdEll(k, vec2(0.058, 0.044)), -k.y);
    paint(c, LINE, min(cap, limb(k, vec2(0.035, 0.004), vec2(0.098, -0.002), 0.009, 0.006)) - 0.005, soft);
    paint(c, vec3(0.02, 0.36, 0.38), min(cap, limb(k, vec2(0.035, 0.004), vec2(0.098, -0.002), 0.009, 0.006)), soft);
    paint(c, vec3(0.9, 0.85, 0.7), max(abs(k.x + 0.008) - 0.008, cap + 0.004), soft);
}

/** The camel on its bicycle from behind, over `c`; `p` is in picture widths from the saddle. */
void camel(inout vec3 c, vec2 p, float soft, float t, float phase, float shut, float lick) {
    float bob = 0.008 * sin(phase * 2.0);
    float sway = 0.014 * sin(phase);
    // shadow on the road
    c *= 1.0 - 0.55 * exp(-dot((p - vec2(-0.08, -0.50)) * vec2(3.6, 16.0), (p - vec2(-0.08, -0.50)) * vec2(3.6, 16.0)));
    // handlebar, ahead of the camel
    paint(c, LINE, sdSeg(p, vec2(-0.19, -0.055), vec2(0.19, -0.055)) - 0.014, soft);
    for (float side = -1.0; side < 2.0; side += 2.0) paint(c, vec3(0.75, 0.03, 0.03), sdSeg(p, vec2(side * 0.16, -0.055), vec2(side * 0.205, -0.055)) - 0.019, soft);
    // legs: two thick joints and a two-toed foot, one leg down while the other is up
    for (float side = -1.0; side < 2.0; side += 2.0) {
        float turn = sin(phase + (side > 0.0 ? 3.14159 : 0.0));
        vec2 hip = vec2(side * 0.085, -0.07 + bob);
        vec2 foot = vec2(side * 0.095, -0.365 + 0.075 * turn);
        vec2 knee = vec2(side * (0.185 + 0.035 * turn), -0.19 + 0.06 * turn);
        paint(c, LINE, sdSeg(p, vec2(0.0, -0.365), foot) - 0.013, soft);
        part(c, HIDE, limb(p, hip, knee, 0.066, 0.033), soft, p, knee);
        part(c, HIDE, limb(p, knee, foot, 0.033, 0.019), soft, p, knee);
        part(c, HIDE_DARK, length(p - knee) - 0.031, soft, p, knee);
        float pad = smin(sdEll(p - foot - vec2(-0.02, 0.0), vec2(0.028, 0.022)), sdEll(p - foot - vec2(0.02, 0.0), vec2(0.028, 0.022)), 0.008);
        part(c, HIDE_DARK, pad, soft, p, foot);
        paint(c, LINE, max(abs(p.x - foot.x) - 0.002, pad), soft);
        paint(c, LINE, sdBox(p - foot - vec2(0.0, -0.026), vec2(0.048, 0.009), 0.004), soft);
    }
    // the rear wheel, seen nearly edge on, and the spinning grooves of its tire
    float tire = sdBox(p - vec2(0.0, -0.39), vec2(0.028, 0.125), 0.028);
    paint(c, vec3(0.012), tire, soft);
    paint(c, vec3(0.11), max(tire + 0.008, abs(fract(p.y * 34.0 + phase * 1.6) - 0.5) / 34.0 - 0.004), soft);
    paint(c, vec3(0.55, 0.58, 0.62), sdSeg(p, vec2(-0.036, -0.38), vec2(0.036, -0.38)) - 0.006, soft);
    for (float side = -1.0; side < 2.0; side += 2.0) paint(c, vec3(0.75, 0.03, 0.03), sdSeg(p, vec2(side * 0.034, -0.38), vec2(side * 0.012, -0.16)) - 0.006, soft);
    paint(c, vec3(0.75, 0.03, 0.03), max(abs(sdEll(p - vec2(0.0, -0.33), vec2(0.045, 0.085))) - 0.007, -0.30 - p.y), soft);
    vec2 b = p - vec2(sway, bob);
    // hump and rump
    float hump = smin(sdEll(b - vec2(0.0, 0.075), vec2(0.095, 0.125)), sdEll(b - vec2(0.0, -0.055), vec2(0.142, 0.115)), 0.06);
    hump += 0.004 * sin(atan(b.x, b.y - 0.07) * 34.0) * ease(0.1, 0.19, b.y);
    part(c, HIDE, hump, soft, b, vec2(0.0, 0.02));
    paint(c, HIDE_DARK, max(sdEll(b - vec2(0.0, 0.19), vec2(0.05, 0.035)), hump), 0.02);
    // saddle cloth with a fringe: the one red
    float cloth = max(sdEll(b - vec2(0.0, -0.01), vec2(0.15, 0.095)), -sdEll(b - vec2(0.0, -0.115), vec2(0.13, 0.085)));
    paint(c, LINE, cloth - 0.005, soft);
    vec3 weave = vec3(0.70, 0.035, 0.04);
    weave = mix(weave, vec3(0.90, 0.62, 0.08), step(abs(fract(length((b - vec2(0.0, -0.115)) * vec2(0.7, 1.0)) * 26.0) - 0.5), 0.14));
    paint(c, weave * (0.75 + 0.5 * sat(0.5 + b.x * 4.0)), cloth, soft);
    for (int i = -3; i <= 3; i++) {
        float x = float(i) * 0.042;
        float y = -0.01 - 0.095 * sqrt(max(1.0 - x * x / 0.0225, 0.0)) * 0.3 - 0.02;
        paint(c, vec3(0.90, 0.62, 0.08), limb(b, vec2(x, y), vec2(x + 0.008 * sin(t * 7.0 + float(i)), y - 0.035), 0.006, 0.003), soft);
    }
    // a thin tail flung up over the rump in one curve, ending in one dark tassel; it beats with the pedals
    float wag = sin(phase - 1.2);
    vec2 root = vec2(0.122, -0.040), bend = vec2(0.262, -0.050 + 0.012 * wag), tip = vec2(0.250 + 0.028 * wag, 0.085 + 0.012 * wag);
    float tail = 1e4;
    vec2 last = root;
    for (int i = 1; i <= 8; i++) {
        float k = float(i) / 8.0;
        vec2 next = mix(mix(root, bend, k), mix(bend, tip, k), k);
        tail = min(tail, limb(b, last, next, 0.015 - 0.009 * (k - 0.125), 0.015 - 0.009 * k));
        last = next;
    }
    part(c, HIDE, tail, soft, b, bend);
    vec2 along = normalize(tip - bend + vec2(0.04 * wag, 0.0)), belly = tip + 0.030 * along;
    float tassel = smin(limb(b, tip, belly, 0.006, 0.024), limb(b, belly, tip + 0.092 * along, 0.024, 0.001), 0.008);
    paint(c, LINE, tassel - 0.005, soft);
    float hair = step(0.6, noise(vec2(dot(b - tip, vec2(along.y, -along.x)) * 260.0, dot(b - tip, along) * 30.0)));
    paint(c, HIDE_DARK * (0.45 + 0.4 * hair), tassel, soft);
    // neck: from the shoulders out to the side and up, the head turned to look ahead and to the right
    vec2 h = vec2(-0.135 + 0.012 * sin(phase - 0.8), 0.335 + 0.012 * sin(phase * 2.0 - 0.9) + 0.006 * sin(t * 6.0));
    vec2 n0 = vec2(-0.07, 0.04) + vec2(sway, bob), n1 = vec2(-0.215, 0.13), n2 = h + vec2(-0.05, -0.03);
    float neck = smin(limb(p, n0, n1, 0.056, 0.038), limb(p, n1, n2, 0.038, 0.036), 0.04);
    part(c, HIDE, neck, soft, p, n1);
    paint(c, HIDE_DARK, max(neck - 0.002, -limb(p, n0 + vec2(0.016, 0.0), n1 + vec2(0.022, 0.0), 0.056, 0.04)), 0.012);
    head(c, (p - h) / 1.22, soft / 1.22, t, 0.5 + 0.5 * sin(t * 9.0), shut, lick);
    // drops of sweat thrown off backward, until the ice cream
    for (int i = 0; i < 3; i++) {
        float k = fract(t * 1.3 + float(i) * 0.33);
        vec2 at = h + vec2(-0.09 - 0.11 * k - 0.02 * float(i), 0.09 + 0.09 * k - 0.16 * k * k);
        float drop = limb(p, at, at + vec2(0.014, 0.004), 0.012, 0.002);
        paint(c, vec3(0.75, 0.90, 1.1), drop + 0.012 * (k + ease(25.5, 26.5, t)), soft);
    }
}

// ---------------------------------------------------------------- seen from the side

/** A lit line from `a` to `b`, drawn as far as `k` of the way. */
void ray(inout vec3 c, vec2 p, vec2 a, vec2 b, vec3 ink, float k, float px) {
    if (k <= 0.0) return;
    float d = sdSeg(p, a, mix(a, b, sat(k)));
    c += ink * 0.25 * exp(-d * 90.0);
    paint(c, LINE, d - 0.012, px);
    paint(c, ink, d - 0.007, px);
}

/**
 * The road cut along its length: the camel's eye, the thin hot air on the tar, and one ray of sky on the same
 * ln cosh path, its height and slope exaggerated to be seen.
 */
vec3 side(vec2 uv, float t) {
    float blink = max(1.0 - sat(abs(t - 15.1) / 0.12), 1.0 - sat(abs(t - 20.2) / 0.12));
    float px = 1.4 / iResolution.x;
    vec2 p = uv;
    float roll = 0.05 - 0.05 * cos(max(t - 21.6, 0.0) * 2.0);  // the camel rides on, then back to look again
    float g = -0.315;
    gTongue = 0.0;
    vec3 c = mix(vec3(0.70, 0.66, 0.52), vec3(0.16, 0.45, 0.78), ease(-0.05, 0.3, p.y));
    c = mix(c, vec3(0.02, 0.14, 0.50), ease(0.25, 0.85, p.y));
    float scroll = ridden(t) * 0.06;
    float mesa = g + 0.095 + 0.09 * ease(0.45, 0.62, noise(vec2((p.x + scroll * 0.2) * 5.0, 2.0)));
    paint(c, vec3(0.40, 0.20, 0.22), p.y - mesa, px);
    // the hot layer: pale, boiling, and its air far apart
    float hot = exp(-max(p.y - g, 0.0) / 0.12);
    float wob = noise(vec2((p.x + scroll) * 18.0, p.y * 30.0 - t * 3.0));
    c = mix(c, vec3(1.0, 0.55, 0.25), hot * (0.45 + 0.45 * wob) * ease(14.0, 15.0, t));
    for (int i = 0; i < 2; i++) {
        vec2 cell = vec2(0.036, 0.036);
        vec2 q = p + vec2(scroll * 0.3 + float(i) * 0.018, float(i) * 0.018);
        vec2 id = floor(q / cell);
        vec2 at = (id + 0.5) * cell + 0.007 * vec2(sin(t * 3.0 + id.x * 7.0 + id.y), cos(t * 3.4 + id.y * 5.0));
        float height = (id.y + 0.5) * cell.y - float(i) * 0.018 - g;
        float keep = step(hash(id + float(i) * 13.0), 0.06 + 0.8 * ease(0.01, 0.34, height));
        float show = keep * step(0.0, height) * ease(0.54, 0.34, height) * ease(13.4, 14.2, t);
        paint(c, vec3(1.25), length(q - at) - 0.0045 * show + (1.0 - show) * 0.02, px);
    }
    // the road
    float grit = noise(p * 140.0 + vec2(scroll * 140.0, 0.0));
    paint(c, vec3(0.62, 0.34, 0.13) * (0.75 + 0.5 * grit * grit + 0.2 * noise(p * 9.0)), p.y - g, px);
    paint(c, vec3(0.045, 0.032, 0.045) * (0.8 + 0.5 * noise(vec2((p.x + scroll) * 90.0, p.y * 90.0))), max(p.y - g, g - 0.075 - p.y), px);
    paint(c, vec3(0.90, 0.58, 0.06), max(abs(p.y - g + 0.028) - 0.006, abs(fract((p.x + scroll) * 4.0) - 0.5) / 4.0 - 0.06), px);
    // the camel's head and long neck, its body beyond the edge of the picture
    vec2 eye = vec2(-0.205 + roll, 0.27 + 0.004 * sin(t * 6.0));
    vec2 h = eye - vec2(0.022, 0.018) * 1.7;
    vec2 dip = h + vec2(-0.15, -0.23), shoulder = h + vec2(-0.36, -0.42);
    float neck = smin(limb(p, h + vec2(-0.07, -0.03), dip, 0.064, 0.062), limb(p, dip, shoulder, 0.062, 0.14), 0.07);
    part(c, HIDE, neck, px, p, dip);
    paint(c, HIDE_DARK, max(neck + 0.004, -smin(limb(p, h + vec2(-0.05, -0.02), dip + vec2(0.030, 0.012), 0.064, 0.062), limb(p, dip + vec2(0.030, 0.012), shoulder + vec2(0.036, 0.018), 0.062, 0.14), 0.07)), 0.012);
    head(c, (p - h) / 1.7, px / 1.7, t, 0.0, blink, 0.0);
    // the sun, whose light it is, by way of the sky
    paint(c, vec3(1.6, 1.35, 0.8), length(p - vec2(0.33, 0.56)) - 0.05, px);
    c += vec3(1.0, 0.75, 0.35) * 0.3 * exp(-length(p - vec2(0.33, 0.56)) * 9.0);
    // one ray of sky: down at a low slant, round the bottom, up into the eye
    float slope = 1.15, soft_k = 0.07;
    vec2 pupil = eye + vec2(0.014, -0.006);
    // the path's straight reach lies soft_k ln 2 under its two asymptotes, which the turn has to make up
    float turn = pupil.x + (pupil.y - g - 0.012 + soft_k * 0.693147) / slope;
    float k = ease(16.6, 19.0, t);
    vec3 blue = vec3(0.30, 0.80, 1.4);
    if (k > 0.0) {
        float from = 0.52, to = mix(from, pupil.x, k);
        float x = clamp(p.x, to, from);
        float u = (x - turn) * slope / soft_k;
        float y = g + 0.012 + soft_k * (abs(u) + log(1.0 + exp(-2.0 * abs(u))) - 0.693147);
        float grad = slope * tanh(u);
        float d = max(abs(p.y - y) / sqrt(1.0 + grad * grad), max(to - p.x, p.x - from));
        c += blue * 0.25 * exp(-abs(d) * 90.0);
        paint(c, LINE, d - 0.013, px);
        paint(c, blue, d - 0.008, px);
        // the light itself, running toward the eye
        float bead = abs(fract((p.x + t * 0.18) * 9.0) - 0.5) / 9.0;
        paint(c, vec3(1.4), max(length(vec2(bead, d)) - 0.008, d - 0.008), px);
        // the light arrives in the eye
        float here = ease(18.9, 19.1, t);
        c += blue * here * 0.5 * exp(-length(p - pupil) * 55.0);
        paint(c, vec3(1.5), length(p - pupil) - 0.009 * here + (1.0 - here), px);
    }
    // where the eye takes it to come from: straight on, into the road, so sky lies on the tar
    float think = ease(19.0, 19.8, t);
    if (think > 0.0) {
        vec2 end = vec2(turn - 0.01, g);
        float along = dot(p - pupil, normalize(end - pupil));
        float dash = max(sdSeg(p, mix(pupil, end, 0.35), mix(pupil, end, 0.35 + 0.65 * think)) - 0.004, abs(fract(along * 22.0 - t) - 0.5) / 22.0 - 0.013);
        paint(c, vec3(1.3), dash, px);
        float wet = max(sdEll(p - vec2(turn + 0.10, g - 0.008), vec2(0.23 * think, 0.026)), p.y - g);
        paint(c, vec3(0.20, 0.55, 0.95) + 0.5 * step(0.62, noise(vec2((p.x + scroll) * 60.0, t * 2.0))), wet, px);
    }
    // a steep look meets the tar itself
    float steep = ease(20.8, 21.5, t);
    if (steep > 0.0) {
        vec2 hit = vec2(pupil.x + (pupil.y - g) / 2.6, g);
        ray(c, p, mix(pupil, hit, 0.04), hit, vec3(1.0, 0.62, 0.08), steep, px);
        float at = sat((t - 21.4) * 3.0);
        for (float a = -1.0; a < 2.0; a += 2.0) paint(c, vec3(1.0, 0.62, 0.08), sdSeg(p - hit - vec2(0.0, 0.002), vec2(-0.028, -0.028 * a), vec2(0.028, 0.028 * a)) - 0.008 * at + (1.0 - at) * 0.1, px);
    }
    return c;
}

// ---------------------------------------------------------------- the film

/** The cone handed out to the camel once it has arrived. */
void cone(inout vec3 c, vec2 p, float soft) {
    vec2 q = p;
    float wafer = max(abs(q.x) - 0.06 * sat((q.y + 0.17) / 0.17), max(-0.17 - q.y, q.y));
    paint(c, LINE, wafer - 0.006, soft);
    paint(c, vec3(0.75, 0.36, 0.08) * (0.75 + 0.35 * step(0.5, fract((q.x + q.y) * 34.0)) * step(0.5, fract((q.x - q.y) * 34.0))), wafer, soft);
    float scoop = smin(length(q - vec2(0.0, 0.035)) - 0.068, length(q - vec2(0.035, 0.0)) - 0.03, 0.025);
    paint(c, LINE, scoop - 0.006, soft);
    paint(c, vec3(0.95, 0.35, 0.45) * (0.75 + 0.5 * sat(0.5 + (q.x + q.y) * 6.0)), scoop, soft);
    paint(c, LINE, length(q - vec2(0.008, 0.115)) - 0.03, soft);
    paint(c, vec3(0.75, 0.01, 0.03), length(q - vec2(0.008, 0.115)) - 0.024, soft);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float t = iTime;
    float soft = 1.5 / iResolution.x;
    bool cut = t >= 13.0 && t < 24.0;
    vec3 c;
    if (cut) {
        c = side(uv, t);
    } else {
        // a push in on the van and its picture while they are spoken of
        // a push in on the van and its picture while they are spoken of; the camel draws aside and stays out of it
        float close = ease(9.4, 10.6, t) - ease(12.3, 13.0, t);
        float z = 1.0 + 0.45 * close;
        vec2 v = (uv - vec2(0.0, -0.02)) / z + vec2(0.0, -0.02) + vec2(0.085, 0.0) * close;
        c = road(v, t);
        float phase = ridden(min(t, 27.2)) * 2.1;
        float happy = ease(27.2, 27.6, t);
        float shut = max(happy, max(1.0 - sat(abs(t - 1.6) / 0.12), 1.0 - sat(abs(t - 8.1) / 0.12)));
        // it rides left of the middle, and leaves the right of the road to the water and the van
        vec2 at = mix(vec2(-0.135 + 0.03 * sin(t * 0.7), -0.10), vec2(-0.245, -0.24), close);
        float size = mix(1.12 - 0.05 * ease(0.0, 3.0, t), 0.88, close);
        float fast = ease(6.3, 6.9, t) * (1.0 - close) * step(t, 13.0);
        at.x += 0.045 * fast * sin(t * 5.0);
        for (int i = 0; i < 9; i++) {
            float k = fract(t * 1.7 + float(i) * 0.111);
            float side = mod(float(i), 2.0) * 2.0 - 1.0;
            vec2 puff = at + vec2(side * (0.04 + 0.30 * k), -0.54 + 0.07 * k + 0.02 * hash(vec2(float(i), 1.0)));
            float d = length(uv - puff) - 0.018 - 0.05 * k + 0.02 * noise(uv * 40.0 + float(i));
            c = mix(c, vec3(0.75, 0.50, 0.28), sat(0.5 - d / 0.02) * (1.0 - k) * fast);
        }
        camel(c, (uv - at) / size, soft / size, t, phase, shut, ease(26.9, 27.4, t));
        float give = ease(25.6, 26.8, t);
        if (give > 0.0) {
            vec2 spot = at + size * vec2(-0.135 + 1.22 * 0.25, 0.335 - 1.22 * 0.10);
            vec2 held = mix(spot + vec2(0.6, -0.25), spot, give);
            // the ice-cream seller's arm, from off the picture
            vec2 wrist = held + vec2(0.035, -0.17), elbow = held + vec2(0.40, -0.26);
            float sleeve = limb(uv, wrist + vec2(0.05, -0.015), elbow, 0.032, 0.05);
            paint(c, LINE, sleeve - 0.006, soft);
            paint(c, vec3(0.92, 0.88, 0.80) * (0.85 + 0.15 * step(0.5, fract(uv.x * 30.0))), sleeve, soft);
            cone(c, (uv - held) / 1.15, soft);
            float hand = smin(length(uv - held - vec2(0.012, -0.16)) - 0.034, limb(uv, held + vec2(0.0, -0.14), held + vec2(-0.04, -0.13), 0.015, 0.012), 0.012);
            hand = smin(hand, limb(uv, held + vec2(0.01, -0.165), wrist + vec2(0.06, -0.015), 0.028, 0.026), 0.012);
            paint(c, LINE, hand - 0.006, soft);
            paint(c, vec3(0.55, 0.24, 0.13), hand, soft);
        }
    }
    float flash = max(1.0 - sat(abs(t - 13.0) / 0.2), 1.0 - sat(abs(t - 24.0) / 0.2));
    c = mix(c, vec3(1.2, 1.1, 0.9), flash * flash);
    c *= 1.0 - 0.22 * dot(uv * vec2(0.8, 0.5), uv * vec2(0.8, 0.5));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.18) / (1.0 + c * 0.32);
    c = pow(c, vec3(1.0 / 2.2));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
