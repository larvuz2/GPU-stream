// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V125: the rubber band that runs a fever. A drawing of a heat picture: nothing is lit, every surface is a
// flat distance-function shape whose one number is its temperature, and the color comes from that number.
// The band's temperature is computed from its stretch and the time: a quick pull adds warmth that leaks to
// the room, and a release takes some away. Where it touches the lip it leaves its temperature behind.
// The screen is one unit wide.

float sat(float x) { return clamp(x, 0.0, 1.0); }
float ease(float a, float b, float t) { return smoothstep(a, b, t); }
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float sdEll(vec2 p, vec2 r) { float k = length(p / r); return (k - 1.0) * min(r.x, r.y); }
float limb(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a;
    float h = sat(dot(pa, ba) / dot(ba, ba));
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = sat(0.5 + 0.5 * (b - a) / k); return mix(b, a, h) - k * h * (1.0 - h); }

const float ROOM = 0.30;
const float PULL1 = 0.25, GO1 = 9.3, PULL2 = 14.6, GO2 = 18.5, PULL3 = 25.0, GO3 = 27.3;

/** The false color of a heat picture, from ink blue through violet and orange to white. */
vec3 heat(float x) {
    x = sat(x);
    vec3 c = mix(vec3(0.010, 0.020, 0.14), vec3(0.02, 0.16, 0.55), ease(0.0, 0.14, x));
    c = mix(c, vec3(0.24, 0.07, 0.42), ease(0.14, 0.31, x));
    c = mix(c, vec3(0.74, 0.11, 0.40), ease(0.31, 0.53, x));
    c = mix(c, vec3(0.98, 0.40, 0.07), ease(0.53, 0.69, x));
    c = mix(c, vec3(1.0, 0.80, 0.08), ease(0.69, 0.84, x));
    return mix(c, vec3(1.0, 0.98, 0.86), ease(0.84, 1.0, x));
}

float pulled(float at, float t) { return ease(at, at + 0.4, t); }

/** The band's temperature: each quick pull warms it, each release cools it, and both leak to the room. */
float bandHeat(float t) {
    float x = ROOM;
    x += 0.58 * pulled(PULL1, t) * exp(-max(t - PULL1 - 0.4, 0.0) / 3.6);
    x += 0.55 * pulled(PULL2, t) * exp(-max(t - PULL2 - 0.4, 0.0) / 2.4);
    x -= 0.28 * ease(GO1, GO1 + 0.3, t) * exp(-max(t - GO1 - 0.3, 0.0) / 4.0);
    x -= 0.28 * ease(GO2, GO2 + 0.3, t) * exp(-max(t - GO2 - 0.3, 0.0) / 4.0);
    // once more behind the last words
    x += 0.55 * pulled(PULL3, t) * exp(-max(t - PULL3 - 0.4, 0.0) / 3.0);
    x -= 0.45 * ease(GO3, GO3 + 0.3, t);
    return x;
}

/** How long it is: 0 slack, 1 stretched, with the twang after a release. */
float stretch(float t) {
    float s = ease(PULL1, PULL1 + 0.4, t) - ease(GO1, GO1 + 0.18, t);
    s += ease(PULL2, PULL2 + 0.35, t) - ease(GO2, GO2 + 0.18, t);
    s += 0.14 * sin((t - GO1) * 34.0) * exp(-max(t - GO1, 0.0) * 5.0) * step(GO1, t);
    s += 0.14 * sin((t - GO2) * 34.0) * exp(-max(t - GO2, 0.0) * 5.0) * step(GO2, t);
    s += ease(PULL3, PULL3 + 0.35, t) - ease(GO3, GO3 + 0.18, t);
    s += 0.14 * sin((t - GO3) * 34.0) * exp(-max(t - GO3, 0.0) * 5.0) * step(GO3, t);
    return s;
}

/** How far up the hands have brought it: 0 at the chest, 1 against the upper lip. */
float raised(float t) {
    float a = ease(13.0, 13.6, t) * (1.0 - ease(14.0, 14.5, t));
    float b = ease(15.2, 15.7, t) * (1.0 - ease(16.9, 17.4, t));
    float c = ease(19.3, 19.8, t) * (1.0 - ease(21.2, 21.8, t));
    return a + b + c;
}

/** What the lip keeps of each touch. */
vec2 print_(float t) {
    float warm = ease(15.65, 15.8, t) * exp(-max(t - 16.9, 0.0) / 1.6);
    float cold = ease(19.75, 19.9, t) * exp(-max(t - 21.2, 0.0) / 3.5);
    return vec2(warm, cold);
}

vec3 camera(float t) {
    vec3 c = vec3(0.0, -0.12, 1.22);
    c = mix(c, vec3(0.0, -0.08, 1.0), ease(2.4, 3.4, t));
    c = mix(c, vec3(0.0, -0.17, 1.22), ease(5.0, 8.6, t));
    c = mix(c, vec3(0.0, -0.30, 1.45), ease(8.6, 9.3, t));
    c = mix(c, vec3(0.0, -0.08, 1.05), ease(11.8, 12.8, t));
    c = mix(c, vec3(0.0, -0.01, 1.55), ease(15.2, 15.9, t));
    c = mix(c, vec3(0.0, -0.08, 1.05), ease(17.0, 17.6, t));
    c = mix(c, vec3(0.0, -0.01, 1.55), ease(19.3, 20.0, t));
    c = mix(c, vec3(0.0, 0.06, 0.92), ease(21.4, 22.4, t));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 sc = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    vec3 cam = camera(t);
    vec2 uv = sc / cam.z + cam.xy;
    float px = 1.4 / (iResolution.x * cam.z);
    float tb = bandHeat(t), s = stretch(t), up = raised(t);
    vec2 pr = print_(t);
    float warmth = pulled(PULL1, t) * exp(-max(t - 3.0, 0.0) / 2.0) + pr.x * (1.0 - ease(17.0, 18.0, t));
    float chill = ease(GO1, GO1 + 0.3, t) * (1.0 - ease(11.6, 12.4, t)) + pr.y * (1.0 - ease(21.6, 22.3, t));
    float surprise = ease(0.5, 0.75, t) * (1.0 - ease(5.0, 5.8, t)) + ease(25.2, 25.45, t) * (1.0 - ease(27.0, 27.3, t));

    float T = ROOM - 0.035 + 0.05 * noise(uv * 3.0 + vec2(t * 0.05, 0.0)) - 0.04 * sat(uv.y);
    vec3 line = vec3(0.04, 0.0, 0.09);
    float ink = 0.0;
#define SHAPE(temp, dist) { float d_ = dist; float in_ = sat(0.5 - d_ / px); float edge_ = sat(1.0 - abs(d_) / 0.006); T = mix(T, (temp) - 0.07 * sat(1.0 + d_ / 0.05), in_); ink = mix(ink, 0.0, in_); ink = max(ink, edge_ * 0.75); }

    // ---- the somebody: a big head, a big upper lip, a tuft, and a sweater
    float shiver = chill * 0.006 * sin(t * 55.0);
    vec2 h = uv - vec2(shiver, 0.085 + 0.005 * sin(t * 2.1));
    SHAPE(0.43, sdEll(uv - vec2(0.0, -0.72), vec2(0.43, 0.42)));
    SHAPE(0.54, limb(uv, vec2(0.0, -0.20), vec2(0.0, -0.36), 0.085, 0.10));
    SHAPE(0.54, min(length(vec2(abs(h.x) - 0.275, h.y - 0.01)) - 0.062, sdEll(h, vec2(0.275, 0.305))));
    float tuft = limb(h, vec2(-0.02, 0.27), vec2(0.05, 0.385 + 0.035 * surprise), 0.055, 0.008);
    tuft = min(tuft, limb(h, vec2(-0.09, 0.27), vec2(-0.085, 0.36), 0.05, 0.008));
    float hair = smin(max(sdEll(h - vec2(0.0, 0.045), vec2(0.29, 0.28)), -sdEll(h - vec2(0.02, -0.025), vec2(0.30, 0.27))), tuft, 0.03);
    SHAPE(0.37, hair);
    // eyes: they look down at what the hands do
    float blink = max(sat(1.0 - abs(t - 6.3) / 0.1), sat(1.0 - abs(t - 12.3) / 0.1));
    blink = max(blink, sat(1.0 - abs(t - 24.0) / 0.1));
    vec2 e = vec2(abs(h.x) - 0.095, h.y - 0.085);
    float open = (1.0 - blink) * (1.0 + 0.25 * surprise);
    float white = sdEll(e, vec2(0.062, max(0.062 * open, 0.006)));
    SHAPE(0.95, white);
    // out at the viewer while it waits, and again at the end, but down at the last pull
    float out_ = ease(6.4, 6.6, t) * (1.0 - ease(7.9, 8.1, t)) + ease(22.3, 22.8, t) * (1.0 - ease(24.8, 25.0, t)) + ease(27.6, 27.9, t);
    vec2 gaze = vec2(0.0, -0.028) * (1.0 - out_);
    float pupil = max(length(vec2(h.x - sign(h.x) * 0.095, h.y - 0.085) - gaze) - 0.026 + 0.006 * surprise, white);
    SHAPE(0.02, pupil);
    // brows jump at the warmth and knit at the cold
    float lift = 0.045 * surprise + 0.02 * warmth;
    SHAPE(0.33, limb(e, vec2(-0.052, 0.090 + lift + 0.022 * chill), vec2(0.052, 0.092 + lift - 0.018 * chill), 0.014, 0.011));
    SHAPE(0.47, sdEll(h - vec2(0.0, -0.005), vec2(0.050, 0.043)));
    // one mouth, close under the nose: the upper lip is only the soft strip between them, with no rim
    float yawn = ease(6.9, 7.3, t) * (1.0 - ease(7.9, 8.3, t));
    float o = max(max(surprise, chill), yawn);
    float grin = sat(warmth + ease(22.4, 22.9, t));
    vec2 m = h - vec2(0.0, -0.152);
    float smile = max(sdEll(m - vec2(0.0, 0.012), vec2(0.105, 0.055)), -sdEll(m - vec2(0.0, 0.052), vec2(0.15, 0.062)));
    float mouth = mix(limb(m, vec2(-0.075, 0.0), vec2(0.075, 0.004), 0.010, 0.010), smile, sat(grin));
    mouth = mix(mouth, sdEll(m - vec2(0.0, -0.010), vec2(0.043, 0.036 + 0.022 * yawn)), sat(o));
    SHAPE(0.22, mouth);
    // cheeks
    T += 0.07 * exp(-dot(vec2(abs(h.x) - 0.17, h.y + 0.06), vec2(abs(h.x) - 0.17, h.y + 0.06)) * 320.0);
    // what the touch left on the lip
    float lipMark = sat(0.5 - sdEll(h - vec2(0.0, -0.090), vec2(0.105, 0.028)) / 0.034);
    T = mix(T, 0.86, lipMark * pr.x);
    T = mix(T, 0.11, lipMark * pr.y);

    // ---- the band and the hands
    float tremble = sat(s) * 0.0025 * sin(t * 47.0);
    float half_ = mix(0.105, 0.285, s);
    float rad = mix(0.062, 0.030, sat(s));
    // against the lip it is the upper strand that touches
    float mid = mix(-0.335, -0.010 - rad, up) + tremble + 0.004 * sin(t * 1.9);
    float thick = mix(0.026, 0.019, sat(s));
    vec2 b = uv - vec2(0.0, mid);
    float stad = length(vec2(max(abs(b.x) - half_, 0.0), b.y)) - rad;
    float band = abs(stad) - thick;
    // its warmth bleeds a little into the air around it
    T += (tb - ROOM) * 0.28 * exp(-max(band, 0.0) / 0.035);
    SHAPE(tb + 0.07, band);

    vec2 q = vec2(abs(b.x) - half_ - rad + 0.012, b.y);
    float arm = limb(q, vec2(0.155, -0.075), vec2(0.42, -0.36), 0.062, 0.085);
    float cuff = limb(q, vec2(0.25, -0.170), vec2(0.55, -0.50), 0.080, 0.11);
    float palm = sdEll(q - vec2(0.118, -0.035), vec2(0.088, 0.080));
    // two curled fingers under the pinch, then the finger and thumb that hold the band
    float curl = min(limb(q, vec2(0.115, -0.085), vec2(0.040, -0.098), 0.031, 0.027), limb(q, vec2(0.150, -0.110), vec2(0.085, -0.142), 0.030, 0.025));
    float index = min(limb(q, vec2(0.135, 0.030), vec2(0.066, 0.068), 0.040, 0.033), limb(q, vec2(0.066, 0.068), vec2(-0.004, 0.038), 0.033, 0.024));
    float thumb = min(limb(q, vec2(0.125, -0.050), vec2(0.060, -0.048), 0.042, 0.035), limb(q, vec2(0.060, -0.048), vec2(-0.002, -0.026), 0.035, 0.026));
    SHAPE(0.55, smin(arm, palm, 0.03));
    SHAPE(0.53, curl);
    SHAPE(0.56, index);
    SHAPE(0.57, thumb);
    SHAPE(0.40, cuff);

    vec3 c = heat(T + 0.012 * (noise(fragCoord * 0.35 + t * 7.0) - 0.5));
    c = mix(c, line, ink);
    // the heat camera's scale, with no numbers on it
    vec2 k = sc - vec2(-0.445, 0.175);
    float bar = max(abs(k.x) - 0.014, abs(k.y) - 0.13);
    float show = ease(1.0, 1.6, t) * (1.0 - ease(21.6, 22.2, t));
    float one = 1.3 / iResolution.x;
    c = mix(c, vec3(0.95), show * sat(0.5 - (bar - 0.005) / one));
    c = mix(c, heat(sat(k.y / 0.26 + 0.5)), show * sat(0.5 - bar / one));
    // where the band is on that scale
    float mark = max(abs(k.y - (sat(tb) - 0.5) * 0.26) - 0.007, abs(k.x - 0.033) - 0.014);
    c = mix(c, vec3(1.0), show * sat(0.5 - mark / one));
    c *= 1.0 - 0.22 * dot(sc * vec2(0.9, 0.55), sc * vec2(0.9, 0.55));
    fragColor = vec4(c, 1.0);
}
