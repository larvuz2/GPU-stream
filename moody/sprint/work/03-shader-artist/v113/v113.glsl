// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V113: the Sun, a hundred times on the ground. A bear in the shade cannot brush a spot of light off its
// sleeve. Every spot is computed as what it is: the gap between the leaves (a triangle of circumradius a)
// spread by the disk of the Sun (radius R, growing with the gap's height), point-reflected as a pinhole
// image is. While a is the larger, the Sun is sampled and the gap tested; otherwise the gap is sampled and
// the Sun tested, so neither breaks into dots. A Moon disk cut from the Sun disk therefore bites every
// spot at once, on the opposite side.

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
float limb(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }
void paint(inout vec3 c, vec3 ink, float d, float soft) { c = mix(c, ink, sat(0.5 - d / soft)); }
mat2 turn(float a) { return mat2(cos(a), sin(a), -sin(a), cos(a)); }

// ---------------------------------------------------------------- the Sun and a gap

/** Where the Moon's middle stands, in Sun radii: far off, then biting from the upper right. */
vec2 moonAt(float t) {
    return normalize(vec2(0.8, 0.6)) * (mix(2.5, 0.92, ease(17.2, 20.4, t)) - 0.34 * sat((t - 20.4) / 9.6));
}
/** Signed distance to what is left of the Sun, a unit disk less the Moon. */
float sunShape(vec2 q) { return max(length(q) - 1.0, 1.03 - length(q - moonAt(iTime))); }
/** A triangle pointing up, of circumradius 1. */
float tri(vec2 p) {
    const float k = 1.7320508;
    p.x = abs(p.x) - 0.8660254;
    p.y = p.y + 0.5;
    if (p.x + k * p.y > 0.0) p = vec2(p.x - k * p.y, -k * p.x - p.y) / 2.0;
    p.x -= clamp(p.x, -1.7320508, 0.0);
    return -length(p) * sign(p.y);
}

/** The light at `d` from a spot's middle: the share of Sun and gap that see each other there, 0 to 1. */
float spot(vec2 d, float R, float a, int n) {
    if (length(d) > R + a * 1.1) return 0.0;
    float sum = 0.0;
    float spread = 1.5 / sqrt(float(n));
    for (int i = 0; i < n; i++) {
        float r = sqrt((float(i) + 0.5) / float(n));
        float th = float(i) * 2.3999632;
        vec2 disk = r * vec2(cos(th), sin(th));
        if (a > R) {
            // over the Sun's disk: is the gap there?
            float seen = step(sunShape(disk), 0.0);
            float soft = max(R * spread, a * 0.02);
            sum += seen * sat(0.5 - tri((d + R * disk) / a) * a / soft);
        } else {
            // over the gap: is the Sun there? three folds of the square root spiral fill the triangle
            float u = sqrt(fract((float(i) + 0.5) * 0.7548777)), v = fract((float(i) + 0.5) * 0.5698403);
            vec2 g = (1.0 - u) * vec2(0.0, 1.0) + u * (1.0 - v) * vec2(-0.866, -0.5) + u * v * vec2(0.866, -0.5);
            float soft = max(a * spread * 0.8, R * 0.05);
            sum += sat(0.5 - sunShape(-(d - g * a) / R) * R / soft);
        }
    }
    return sum / float(n);
}

/** Every spot under the crown at `w`: one in most cells, each from a gap of its own height, stirred by wind. */
float dapple(vec2 w, float t) {
    const float cell = 0.23;
    vec2 id = floor(w / cell);
    float light = 0.0;
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 k = id + vec2(i, j);
            float h = hash(k);
            if (h < 0.22 || (abs(k.x) < 1.5 && abs(k.y + 0.5) < 0.9)) continue;
            vec2 at = (k + 0.5 + 0.5 * (vec2(hash(k + 3.1), hash(k + 7.7)) - 0.5)) * cell;
            at += 0.008 * vec2(sin(t * 1.3 + h * 40.0), sin(t * 1.7 + h * 70.0));
            light += spot(w - at, 0.040 + 0.040 * hash(k + 1.3), 0.010, 12) * (0.75 + 0.25 * h);
        }
    }
    return sat(light);
}

// ---------------------------------------------------------------- the bear and the blanket

const vec3 LINE = vec3(0.05, 0.02, 0.015);
const vec3 FUR = vec3(0.38, 0.17, 0.065);
const vec3 SWEATER = vec3(0.06, 0.30, 0.33);

/** Lays a soft part with a dark edge, rounded by light from the upper left. */
void part(inout vec3 c, vec3 ink, float d, float soft, vec2 p, vec2 centre) {
    paint(c, LINE, d - 0.007, soft);
    float lit = sat(0.55 + 2.2 * dot(p - centre, vec2(-0.6, 0.75)));
    paint(c, ink * mix(0.75, 1.2, lit) * (0.93 + 0.14 * noise(p * 190.0)), d, soft);
}

/** A forepaw seen from above, its back up: a round mitten whose three toes end at the far side from `from`. */
void paw(inout vec3 c, vec2 p, vec2 at, float angle, float soft) {
    vec2 q = turn(-angle) * (p - at);
    float d = sdEll(q, vec2(0.082, 0.064));
    for (int i = -1; i <= 1; i++) d = smin(d, length(q - vec2(0.066 - 0.012 * abs(float(i)), 0.038 * float(i))) - 0.026, 0.012);
    part(c, FUR, d, soft, q, vec2(0.0));
    for (int i = 0; i < 2; i++) paint(c, LINE, sdSeg(q, vec2(0.065, -0.019 + 0.038 * float(i)), vec2(0.093, -0.019 + 0.038 * float(i))) - 0.0035, soft);
}

/** The brushing paw's sweep: 0 at rest, 1 across the spot. */
float wipe(float t) {
    float w = 0.0;
    if (t < 3.6) w = 0.5 - 0.5 * cos(sat((t - 0.0) / 3.4) * 6.2831853 * 2.0);
    return w;
}

/** The bear lying on the blanket, seen from above; its sleeve lies across the middle. */
void bear(inout vec3 c, vec2 w, float soft, float t) {
    // body and trousers, away to the upper left
    part(c, vec3(0.45, 0.26, 0.05), limb(w, vec2(-0.36, 0.0), vec2(-0.52, -0.55), 0.14, 0.09), soft, w, vec2(-0.45, -0.3));
    float body = limb(w, vec2(-0.30, 0.24), vec2(-0.38, 0.02), 0.15, 0.17);
    part(c, SWEATER, body, soft, w, vec2(-0.33, 0.14));
    paint(c, vec3(0.85, 0.55, 0.08), max(abs(fract((w.y + 0.25 * w.x) * 11.0) - 0.5) / 11.0 - 0.012, body + 0.012), soft);
    // head, looking down at its own sleeve
    vec2 h = vec2(-0.20, 0.43);
    for (float side = -1.0; side < 2.0; side += 2.0) {
        vec2 ear = h + turn(-0.5) * vec2(side * 0.13, 0.11);
        part(c, FUR, length(w - ear) - 0.058, soft, w, ear);
        paint(c, vec3(0.55, 0.24, 0.16), length(w - ear) - 0.028, soft);
    }
    part(c, FUR, sdEll(w - h, vec2(0.165, 0.150)), soft, w, h);
    vec2 q = turn(0.6) * (w - h);  // the face tips toward the sleeve, lower right
    float muzzle = sdEll(q - vec2(0.0, -0.065), vec2(0.082, 0.062));
    part(c, vec3(0.72, 0.46, 0.22), muzzle, soft, q, vec2(0.0, -0.06));
    paint(c, LINE, sdEll(q - vec2(0.0, -0.047), vec2(0.035, 0.022)), soft);
    paint(c, vec3(0.9), length(q - vec2(-0.012, -0.040)) - 0.006, soft);
    float glad = ease(27.6, 28.0, t);
    float open = ease(19.0, 19.5, t) * (1.0 - glad);
    paint(c, LINE, sdSeg(q, vec2(0.0, -0.069), vec2(0.0, -0.090)) - 0.0035, soft);
    paint(c, LINE, max(abs(length(q - vec2(0.0, -0.078)) - 0.030) - 0.0038, q.y + 0.092), soft);
    float blink = max(max(1.0 - sat(abs(t - 2.4) / 0.11), 1.0 - sat(abs(t - 8.2) / 0.11)), glad);
    for (float side = -1.0; side < 2.0; side += 2.0) {
        vec2 e = q - vec2(side * 0.062, 0.022);
        float white = sdEll(e, vec2(0.028, 0.031 + 0.008 * open));
        if (blink > 0.5) {
            paint(c, LINE, max(abs(length(e - vec2(0.0, -0.018)) - 0.028) - 0.005, -e.y - 0.004), soft);
        } else {
        paint(c, LINE, white - 0.006, soft);
        paint(c, vec3(0.95, 0.92, 0.85), white, soft);
        paint(c, LINE, max(length(e - vec2(0.004, -0.012)) - 0.017, white), soft);
        paint(c, vec3(1.2), max(length(e - vec2(-0.002, -0.006)) - 0.005, white), soft);
        }
        float lift = 0.014 * open + 0.008 * ease(3.0, 3.4, t) * side;
        paint(c, LINE, sdSeg(e, vec2(-0.022, 0.050 + lift + 0.005 * side), vec2(0.022, 0.050 + lift - 0.005 * side)) - 0.005, soft);
    }
    // the arm that holds the spot: sleeve across the middle, cuff, paw
    float sleeve = smin(limb(w, vec2(-0.29, 0.19), vec2(-0.14, -0.07), 0.095, 0.085), limb(w, vec2(-0.14, -0.07), vec2(0.17, -0.10), 0.085, 0.072), 0.05);
    part(c, SWEATER, sleeve, soft, w, vec2(0.0, -0.10));
    paint(c, vec3(0.85, 0.55, 0.08), max(abs(w.x - 0.135) - 0.014, sleeve + 0.004), soft);
    paw(c, w, vec2(0.245, -0.11), -0.15, soft);
    // the other arm, which brushes from below
    float k = wipe(t);
    vec2 shoulder = vec2(-0.40, 0.0);
    vec2 hand = mix(vec2(-0.09, -0.28), vec2(0.075, -0.062), k);
    vec2 elbow = mix(vec2(-0.30, -0.22), vec2(-0.20, -0.25), k);
    float arm = smin(limb(w, shoulder, elbow, 0.078, 0.066), limb(w, elbow, hand, 0.066, 0.050), 0.04);
    part(c, SWEATER, arm, soft, w, elbow);
    paw(c, w, hand, atan(hand.y - elbow.y, hand.x - elbow.x), soft);
}

/** The picnic from above: grass, a checked blanket, the bear, an acorn or two, all lit by the spots. */
vec3 picnic(vec2 w, float soft, float t) {
    vec3 c = vec3(0.10, 0.24, 0.03) * (0.7 + 0.5 * noise(w * 14.0) + 0.3 * noise(w * vec2(90.0, 40.0)));
    vec2 b = turn(0.16) * (w - vec2(-0.05, -0.02));
    vec2 q = abs(b) - vec2(0.55, 0.72);
    float blanket = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
    paint(c, LINE, blanket - 0.012, soft);
    float check = step(0.5, fract(b.x * 4.0)) + step(0.5, fract(b.y * 4.0));
    paint(c, mix(vec3(0.82, 0.70, 0.52), vec3(0.62, 0.10, 0.07), 0.5 * check) * (0.92 + 0.16 * noise(b * 160.0)), blanket, soft);
    for (int i = 0; i < 9; i++) {
        float f = float(i);
        vec2 at = vec2(hash(vec2(f, 1.0)) - 0.5, hash(vec2(f, 2.0)) - 0.5) * vec2(1.9, 2.8);
        if (length(at - vec2(-0.2, 0.0)) < 0.65) continue;
        vec2 l = turn(f * 2.4 + 0.15 * sin(t + f)) * (w - at);
        float blade = max(length(l - vec2(0.0, 0.045)), length(l + vec2(0.0, 0.045))) - 0.075;
        paint(c, vec3(0.30, 0.34, 0.03) * (0.8 + 0.5 * sat(0.5 + l.y * 30.0)), blade, soft);
        paint(c, vec3(0.14, 0.18, 0.01), sdSeg(l, vec2(-0.08, 0.0), vec2(0.045, 0.0)) - 0.0018, soft);
    }
    c *= 1.0 - 0.45 * exp(-pow(max(limb(w, vec2(-0.25, 0.38), vec2(-0.45, -0.45), 0.13, 0.11), 0.0) / 0.04, 2.0));
    bear(c, w, soft, t);
    return c;
}

/** The light of the scene on a surface color at `w`: cool shade, warm spots, dimmer as the Moon covers more. */
vec3 lit(vec3 c, vec2 w, float t) {
    // the spot on the sleeve: the one the story is about
    float main_ = spot(w - vec2(0.015, -0.085) - 0.004 * vec2(sin(t * 1.3), sin(t * 1.7)), 0.066, 0.011, 24);
    float s = sat(dapple(w, t) + main_);
    float left = 1.0 - 0.35 * ease(17.2, 20.2, t);
    float leaves = noise(w * 4.0 + vec2(0.06 * sin(t * 0.9), 0.0));
    vec3 shade = c * vec3(0.34, 0.45, 0.62) * (0.85 + 0.3 * leaves) * (0.6 + 0.4 * left);
    vec3 sunny = c * vec3(2.3, 2.0, 1.35) + vec3(0.46, 0.33, 0.08);
    return mix(shade, sunny, s * (0.65 + 0.35 * left));
}

// ---------------------------------------------------------------- up the beam

/**
 * The beam seen from the side above, and under it the sheet seen face on: a triangular gap high up, a white
 * sheet that is carried down from it, and on the sheet what arrives there.
 */
vec3 beam(vec2 uv, float t, float soft) {
    float far = ease(10.0, 13.6, t);
    vec3 c = mix(vec3(0.16, 0.42, 0.70), vec3(0.55, 0.70, 0.62), ease(0.9, -0.2, uv.y)) * 0.9;
    // the crown: a band of leaves with one three-cornered gap
    vec2 gap = vec2(-0.02, 0.56);
    float crown = abs(uv.y - gap.y) - 0.20 - 0.05 * noise(vec2(uv.x * 14.0 + 0.7 * sin(t * 1.4), 0.0));
    float hole = tri((uv - gap) / 0.095) * 0.095;
    vec2 lp = uv * 17.0 + 0.35 * vec2(sin(t * 2.1 + uv.y * 9.0), cos(t * 1.7 + uv.x * 11.0));
    vec3 leaf = vec3(0.04, 0.17, 0.03) * (0.6 + 0.9 * noise(lp) + 0.6 * step(0.55, noise(lp * 2.3 + 4.0)));
    paint(c, LINE, max(crown - 0.008, -hole - 0.008), soft);
    paint(c, leaf, max(crown, -hole), soft);
    paint(c, vec3(1.3, 1.1, 0.5), abs(hole) - 0.006, soft);
    // the beam widens on its way down to the sheet
    float y = mix(0.34, 0.085, far);
    float k = sat((gap.y - uv.y) / (gap.y - y));
    float half_ = mix(0.07, 0.17, far) * k + 0.07 * (1.0 - k);
    float inside = max(abs(uv.x - gap.x) - half_, max(uv.y - gap.y, y - uv.y));
    c += vec3(1.0, 0.82, 0.35) * 0.45 * sat(0.5 - inside / 0.01);
    float sway = 0.012 * sin(t * 2.6);
    y += 0.008 * sin(t * 3.3);
    float sheet = max(abs(uv.x - gap.x - sway) - 0.22, abs(uv.y - y) - 0.012);
    paint(c, LINE, sheet - 0.007, soft);
    paint(c, vec3(0.95, 0.93, 0.85), sheet, soft);
    paw(c, uv, vec2(gap.x - 0.25 + sway, y - 0.005), 0.1, soft);
    paw(c, uv, vec2(gap.x + 0.25 + sway, y - 0.005), 3.04, soft);
    // the sheet face on, linked to it
    vec2 m = vec2(0.0, -0.19);
    for (float side = -1.0; side < 2.0; side += 2.0)
        paint(c, vec3(1.2), sdSeg(uv, vec2(gap.x + side * 0.20, y - 0.02), vec2(side * 0.25, -0.03)) - 0.002, soft);
    vec2 q = abs(uv - m) - vec2(0.25, 0.165);
    float card = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - 0.03;
    paint(c, LINE, card - 0.012, soft);
    paint(c, vec3(0.20, 0.23, 0.30), card, soft);
    if (card < 0.0) {
        float R = mix(0.008, 0.155, far), a = mix(0.105, 0.024, far);
        float s = spot(uv - m, R, a, 96);
        c = mix(c, vec3(1.35, 1.18, 0.62), s);
    }
    return c;
}

// ---------------------------------------------------------------- the film

/** The Sun itself, drawn small as a diagram: the one thing nobody in the film looks at. */
void sunCard(inout vec3 c, vec2 p, float soft, float t) {
    float show = ease(17.0, 17.6, t) * (1.0 - ease(23.7, 24.2, t));
    if (show <= 0.0) return;
    vec2 q = p / show;
    float ring = length(q) - 0.135;
    paint(c, LINE, ring - 0.012, soft);
    paint(c, vec3(0.03, 0.10, 0.28), ring, soft);
    paint(c, vec3(1.7, 1.35, 0.35), sunShape(q / 0.085) * 0.085, soft);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    float t = iTime;
    float soft = 1.5 / iResolution.x;
    vec3 c;
    if (t >= 9.6 && t < 16.4) {
        c = beam(uv, t, soft);
    } else {
        // close on the sleeve, then back to see them all; close again for the invitation
        float wide = ease(3.4, 5.6, t) - ease(23.8, 25.6, t);
        // a slow creep nearer while each wide view holds
        float creep = sat((t - 5.6) / 4.0) * step(t, 9.6) + sat((t - 19.0) / 5.0) * step(16.4, t);
        float zoom = mix(0.70, 1.36 - 0.14 * creep, wide);
        vec2 w = uv * zoom + mix(vec2(-0.05, 0.06), vec2(-0.02, 0.05), wide);
        c = lit(picnic(w, soft * zoom, t), w, t);
        sunCard(c, uv - vec2(0.24, 0.52), soft, t);
    }
    float flash = max(1.0 - sat(abs(t - 9.6) / 0.2), 1.0 - sat(abs(t - 16.4) / 0.2));
    c = mix(c, vec3(1.2, 1.1, 0.8), flash * flash);
    c *= 1.0 - 0.2 * dot(uv * vec2(0.8, 0.5), uv * vec2(0.8, 0.5));
    c = max(c, 0.0);
    c = c * (1.0 + c * 0.15) / (1.0 + c * 0.28);
    c = pow(c, vec3(1.0 / 2.2));
    fragColor = vec4(c + (hash(fragCoord + t) - 0.5) / 255.0, 1.0);
}
