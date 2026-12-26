// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V93: a child on a roof, one light that trembles and one that stands still, and why. The star's light is one
// thread and the planet's is a bundle from across its disk; each thread is thrown about by its own noise on
// the way through the air, and an eye is lit by the share of threads that land on it. So the steadiness of
// the planet is computed, not painted. Positions are pixels of the 1080x1920 frame with y down.

#define TILT_UP 4.9
#define PLANET_AT 11.0
#define TO_PATHS 16.1
#define TO_ROOF 19.3

float T;

float n1(float x, float seed) {
    float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(hash12(vec2(i, seed)), hash12(vec2(i + 1.0, seed)), f) - 0.5;
}
float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
vec3 col(int hex) { return srgbToLinear(vec3(float((hex >> 16) & 255), float((hex >> 8) & 255), float(hex & 255)) / 255.0); }
float cover(float d) { return 1.0 - smoothstep(-1.2, 1.2, d); }
void paint(inout vec3 c, vec3 k, float d) { c = mix(c, k, cover(d)); }
float disc(vec2 p, vec2 c, float r) { return length(p - c) - r; }
float box(vec2 p, vec2 c, vec2 h, float r) { vec2 q = abs(p - c) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float oval(vec2 p, vec2 c, vec2 r) { vec2 q = (p - c) / r; return (length(q) - 1.0) * min(r.x, r.y); }
float cap(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}
float ease(float a, float b) { return smoothstep(a, b, T); }
vec3 lime() { return col(0xc6ff3d); }

vec3 sky(vec2 p) {
    float h = clamp(p.y / 1600.0, 0.0, 1.0);
    vec3 c = mix(col(0x070b24), col(0x17225a), h);
    c = mix(c, col(0x4a3a78), smoothstep(0.55, 1.0, h));
    c += col(0x2a3570) * 0.25 * n2(p * 0.004) * n2(p * 0.011 + 3.0);
    for (int k = 0; k < 2; k++) {
        float s = k == 0 ? 54.0 : 97.0;
        vec2 cell = floor(p / s);
        vec2 at = (cell + 0.15 + 0.7 * vec2(hash12(cell + float(k)), hash12(cell + 9.0))) * s;
        if (hash12(cell + 3.0 + float(k)) > 0.66) {
            float tw = 0.65 + 0.35 * n1(T * 5.0 + 30.0 * hash12(cell), 2.0) * 2.0;
            c += col(0xcfd8ff) * tw * exp(-dot(p - at, p - at) / (k == 0 ? 3.0 : 8.0)) * 0.7;
        }
    }
    return c;
}

// A big light seen by eye: a core, a halo, and four soft rays.
vec3 lamp(vec2 p, vec2 c, float r, vec3 k, float spin) {
    vec2 q = p - c;
    float d = length(q);
    q = mat2(cos(spin), sin(spin), -sin(spin), cos(spin)) * q;
    float rays = exp(-abs(q.x) / 3.0) * exp(-abs(q.y) / (r * 3.6)) + exp(-abs(q.y) / 3.0) * exp(-abs(q.x) / (r * 3.6));
    return k * (1.6 * cover(d - r) + 0.8 * exp(-max(d - r, 0.0) / (r * 0.55)) + 0.12 * exp(-d / (r * 4.0)) + 0.55 * rays)
         + vec3(0.6) * exp(-d * d / (r * r * 0.35));
}

// The star as it looks: it jumps, swells, and changes color.
vec3 trembling(vec2 p, vec2 c, float r, float amount) {
    vec2 j = vec2(n1(T * 11.0, 3.0), n1(T * 13.0, 4.0)) * 26.0 * amount;
    float b = 1.0 + 1.3 * n1(T * 9.0, 5.0) * amount;
    vec3 k = mix(col(0x9ec4ff), n1(T * 7.0, 6.0) > 0.0 ? col(0xffd2c0) : col(0x8ffff0), clamp(abs(n1(T * 7.0, 6.0)) * 2.6 * amount, 0.0, 1.0));
    return lamp(p, c + j, r * (0.55 + 0.45 * b), k * max(b, 0.25), 0.1 * n1(T * 6.0, 8.0));
}
vec3 steady(vec2 p, vec2 c, float r) { return lamp(p, c, r, col(0xffd9a0), 0.0); }

// ---- the roof ---------------------------------------------------------------

void limb(inout vec3 c, vec2 p, vec2 a, vec2 b, float ra, float rb, vec3 k) {
    float d = cap(p, a, b, ra, rb);
    paint(c, k, d);
    // the planet rims what faces up and right
    float e = cap(p + vec2(-5.0, 6.0), a, b, ra, rb);
    c += col(0xffc890) * 0.22 * cover(d) * (1.0 - cover(e));
}

// The phone in the child's hand: it lights the face, is typed on, and then shows the two lights as a film.
void phone(inout vec3 c, vec2 p, vec2 at, float size, vec2 face) {
    vec2 q = mat2(0.97, -0.24, 0.24, 0.97) * (p - at) / size;
    c += col(0x8fc8ff) * 0.16 * size * exp(-length(p - mix(at, face, 0.6) - vec2(30, 10)) / 60.0);
    paint(c, col(0x10101c), box(q, vec2(0), vec2(48, 80), 12.0) * size);
    float film = ease(26.4, 26.9);
    vec3 screen = col(0x9fd0ff);
    // lines of a message, typed one after another
    for (int i = 0; i < 3; i++) {
        float typed = ease(25.0 + 0.4 * float(i), 25.4 + 0.4 * float(i));
        paint(screen, col(0x27406a), box(q, vec2(-32.0 + 30.0 * typed, -44.0 + 22.0 * float(i)), vec2(30.0 * typed, 5.0), 4.0) + 100.0 * (1.0 - step(0.01, typed)));
    }
    vec3 movie = mix(col(0x0b1236), col(0x3a2c6a), clamp((q.y + 70.0) / 140.0, 0.0, 1.0));
    movie += col(0xbcd6ff) * (1.0 + n1(T * 9.0, 60.0)) * exp(-dot(q - vec2(-13, -34), q - vec2(-13, -34)) / 30.0);
    movie += col(0xffd9a0) * 1.4 * exp(-dot(q - vec2(17, -48), q - vec2(17, -48)) / 36.0);
    paint(movie, col(0x6a4a7a), 30.0 - q.y);
    paint(movie, col(0xc98a22), cap(q, vec2(-10, 30), vec2(-6, 14), 9.0, 7.0));
    paint(movie, col(0xc22f34), disc(q, vec2(-4, 4), 9.0));
    screen = mix(screen, movie, film);
    paint(c, screen, box(q, vec2(0), vec2(41, 72), 7.0) * size);
}

// The child on the ridge: `point` lifts the arm, `at` is where it points.
void child(inout vec3 c, vec2 p, vec2 at, float point) {
    float breathe = 3.0 * sin(T * 1.7);
    vec3 jumper = col(0xc98a22), trousers = col(0x2c3566), skin = col(0xc98468), boot = col(0x6a2430);
    vec2 hip = vec2(300, 1350), chest = vec2(325, 1225.0 + breathe), neck = vec2(338, 1170.0 + breathe);
    // far leg, then body, then near leg
    limb(c, p, hip + vec2(20, -8), vec2(432, 1256), 36.0, 28.0, trousers * 0.7);
    limb(c, p, vec2(432, 1256), vec2(486, 1358), 28.0, 20.0, trousers * 0.7);
    limb(c, p, vec2(486, 1362), vec2(528, 1366), 22.0, 19.0, boot * 0.7);
    // the arm it leans on
    limb(c, p, chest + vec2(-34, -8), vec2(236, 1296), 28.0, 20.0, jumper * 0.65);
    limb(c, p, vec2(236, 1296), vec2(222, 1372), 20.0, 14.0, jumper * 0.65);
    paint(c, skin * 0.7, oval(p, vec2(218, 1382), vec2(20, 13)));
    limb(c, p, hip, chest, 58.0, 52.0, jumper);
    for (int i = 0; i < 3; i++) paint(c, jumper * 1.35, cap(p, hip + vec2(-30, -34.0 - 34.0 * float(i)), hip + vec2(52, -18.0 - 34.0 * float(i)), 5.0, 5.0) + 100.0 * (1.0 - cover(cap(p, hip, chest, 56.0, 50.0))));
    limb(c, p, hip + vec2(6, 4), vec2(404, 1270), 40.0, 30.0, trousers);
    limb(c, p, vec2(404, 1270), vec2(440, 1378), 30.0, 21.0, trousers);
    limb(c, p, vec2(440, 1384), vec2(490, 1390), 24.0, 20.0, boot);
    limb(c, p, chest + vec2(8, -36), neck, 22.0, 20.0, skin * 0.85);
    // the head, tipped back toward the sky
    vec2 head = vec2(352, 1092.0 + breathe);
    paint(c, col(0x2a1620), oval(p, head + vec2(-26, 14), vec2(80, 84)));
    float face = smin(disc(p, head + vec2(10, 2), 74.0), oval(p, head + vec2(54, 16), vec2(34, 30)), 14.0);
    face = smin(face, oval(p, head + vec2(82, -10), vec2(13, 10)), 7.0);
    paint(c, skin, face);
    c += col(0xffc890) * 0.3 * cover(face) * (1.0 - cover(disc(p, head + vec2(-4, 16), 82.0)));
    c = mix(c, col(0xd06a60), 0.35 * cover(face) * exp(-dot(p - head - vec2(40, 30), p - head - vec2(40, 30)) / 380.0));
    float blink = 1.0 - 0.9 * smoothstep(0.06, 0.0, abs(fract(T / 3.1 + 0.3) - 0.5));
    vec2 eye = head + vec2(42, -6);
    // the eye drops to the phone when it comes out
    float hold = ease(24.3, 25.1);
    vec2 look = mix(vec2(5, -4), vec2(6, 4), hold);
    paint(c, col(0xfff4ea), oval(p, eye, vec2(14, 14.0 * blink)));
    paint(c, col(0x23131a), disc(p, eye + look, 8.0) + 100.0 * (1.0 - cover(oval(p, eye, vec2(14, 14.0 * blink)))));
    paint(c, vec3(1.0), disc(p, eye + look + vec2(3, -3), 2.8) + 100.0 * (1.0 - blink));
    // the film comes back on the phone, and the child smiles
    float glad = ease(26.7, 27.2);
    paint(c, col(0x3a1c20), cap(p, eye + vec2(-14, -20.0 - 7.0 * glad), eye + vec2(14, -28.0 - 3.0 * glad), 3.5, 2.5));
    paint(c, col(0x7a2c34), cap(p, head + vec2(46, 40), head + vec2(66, 33), 4.0, 3.0) + 20.0 * glad);
    if (glad > 0.0) {
        float grin = max(disc(p, head + vec2(54, 30), 17.0 * glad), head.y + 33.0 - p.y);
        paint(c, col(0x7a2c34), grin);
        paint(c, col(0xfff4ea), max(grin + 2.0, p.y - head.y - 38.0));
    }
    paint(c, skin * 0.9, oval(p, head + vec2(-12, 10), vec2(15, 20)));
    // hair and the red cap with its pompom
    paint(c, col(0x3a1e22), smin(oval(p, head + vec2(-40, -8), vec2(48, 66)), cap(p, head + vec2(-30, -44), head + vec2(36, -52), 20.0, 8.0), 12.0));
    vec2 q = p - head - vec2(-8, -46);
    q = mat2(0.95, 0.3, -0.3, 0.95) * q;
    float hat = max(oval(q, vec2(0), vec2(80, 66)), q.y - 6.0);
    paint(c, col(0xc22f34) * (0.85 + 0.3 * step(0.5, fract(q.x / 17.0))), hat);
    paint(c, col(0x8e1f2a), box(q, vec2(0, 6), vec2(82, 13), 10.0));
    float wob = 4.0 * sin(T * 2.2);
    paint(c, col(0xf2e6d0), disc(q, vec2(-22.0 + wob, -74), 24.0) + (n2(p * 0.2) - 0.5) * 8.0);
    // the arm that points, with a thumb and a forefinger
    vec2 sh = chest + vec2(26, -22);
    vec2 up = normalize(at - sh);
    vec2 dir = normalize(mix(vec2(0.55, 0.83), up + vec2(0.3, 0.0), point));
    vec2 elbow = sh + normalize(mix(vec2(0.35, 0.94), up + vec2(1.1, 0.75), point)) * 96.0;
    elbow = sh + normalize(mix(elbow - sh, vec2(0.35, 0.94), hold)) * 96.0;
    dir = normalize(mix(dir, vec2(0.95, -0.42), hold));
    vec2 wrist = elbow + dir * 98.0;
    limb(c, p, sh, elbow, 30.0, 23.0, jumper);
    limb(c, p, elbow, wrist, 23.0, 16.0, jumper);
    limb(c, p, wrist, wrist + dir * 22.0, 17.0, 16.0, skin);
    limb(c, p, wrist + dir * 24.0, wrist + dir * (34.0 + 30.0 * point), 8.0, 6.0, skin);
    limb(c, p, wrist + dir * 10.0, wrist + dir * 18.0 + vec2(-dir.y, dir.x) * -24.0, 8.0, 6.0, skin);
    if (hold > 0.0) phone(c, p, wrist + vec2(34, -40), smoothstep(0.0, 0.6, hold), head);
}

const vec2 STAR = vec2(490, 570);
const vec2 PLANET = vec2(840, 440);

vec3 roof(vec2 p) {
    vec3 c = sky(p);
    float late = ease(TO_ROOF - 0.1, TO_ROOF);
    // at the start the two are big; later they keep the same places
    c += trembling(p, STAR, 25.0, 1.0);
    c += steady(p, PLANET, 27.0);
    // far roofs with a few windows
    float x = floor(p.x / 130.0);
    float top = 1330.0 - 90.0 * hash12(vec2(x, 1.0));
    float peak = top - 55.0 * max(0.0, 1.0 - abs(fract(p.x / 130.0) - 0.5) * 2.0) * step(0.4, hash12(vec2(x, 2.0)));
    paint(c, col(0x1a1c44), peak - p.y);
    vec2 w = vec2(fract(p.x / 65.0) * 65.0 - 32.0, fract((p.y - 14.0) / 80.0) * 80.0 - 40.0);
    if (p.y > top + 20.0 && hash12(floor(vec2(p.x / 65.0, (p.y - 14.0) / 80.0))) > 0.78) paint(c, col(0xd99a4a) * 0.8, box(w, vec2(0), vec2(11, 17), 3.0));
    // the chimney and its smoke
    for (int i = 0; i < 6; i++) {
        float a = fract(float(i) / 6.0 + T * 0.13);
        vec2 at = vec2(880.0 - 150.0 * a + 26.0 * n1(a * 4.0 + float(i), 9.0), 1225.0 - 250.0 * a);
        c = mix(c, col(0x8a86b8), 0.22 * (1.0 - a) * smoothstep(0.0, 0.15, a) * smoothstep(20.0 + 55.0 * a, 0.0, disc(p, at, 14.0 + 40.0 * a)));
    }
    paint(c, col(0x5a2e3c) * (0.8 + 0.3 * step(0.12, fract(p.y / 26.0))), box(p, vec2(880, 1330), vec2(46, 100), 4.0));
    paint(c, col(0x2a1a30), box(p, vec2(880, 1232), vec2(58, 12), 3.0));
    // the near roof: ridge, rows of tiles, one lit window in a gable
    float ridge = 1382.0 + 0.02 * (p.x - 540.0);
    vec2 tile = vec2(p.x / 74.0 + 0.5 * floor((p.y - ridge) / 62.0), (p.y - ridge) / 62.0);
    float lip = length((fract(tile) - vec2(0.5, 0.25)) * vec2(74, 62)) - 44.0;
    vec3 slate = col(0x35265c) * (0.75 + 0.35 * hash12(floor(tile))) * (lip < 0.0 ? 1.15 : 0.8);
    paint(c, slate, ridge - p.y);
    paint(c, col(0x6a4a7a), box(p, vec2(540, ridge + 4.0), vec2(600, 11), 8.0));
    vec2 g = p - vec2(800, 1660);
    paint(c, col(0x241640), max(abs(g.x) * 0.8 + g.y * -1.0 - 210.0, abs(g.y - 20.0) - 190.0));
    c += col(0xffa850) * 0.14 * exp(-length(g - vec2(0, 30)) / 130.0);
    paint(c, col(0xffc070) * (0.85 + 0.1 * n2(p * 0.02)), box(g, vec2(0, 20), vec2(66, 82), 60.0));
    paint(c, col(0x3a2030), min(box(g, vec2(0, 20), vec2(5, 84), 1.0), box(g, vec2(0, 30), vec2(68, 5), 1.0)));
    // where the child points: the two lights at first, the planet later
    float toPlanet = ease(2.9, 3.4) * (1.0 - ease(3.9, 4.4));
    vec2 at = late > 0.5 ? PLANET : mix(STAR + vec2(40, 0), PLANET, toPlanet);
    float point = late > 0.5 ? ease(19.8, 20.6) * (1.0 - ease(24.6, 25.4)) : ease(1.4, 2.1);
    const vec2 seat = vec2(300, 1385);
    child(c, (p - seat) / 1.3 + seat, (at - seat) / 1.3 + seat, point);
    // the marks: a ring on the one that holds still
    float ring = ease(21.0, 21.5) * (1.0 - ease(25.0, 25.6));
    vec2 q = p - PLANET;
    float turn = atan(q.y, q.x) / 6.28318 + 0.5;
    float drawn = step(turn, ease(21.0, 21.9));
    c = mix(c, lime(), ring * drawn * cover(abs(length(q) - 112.0) - 6.0));
    return c;
}

// ---- the air ----------------------------------------------------------------

const float SRC = 400.0, AIR_TOP = 560.0, AIR_LOW = 990.0, EYE = 1110.0;

// How far a thread has been thrown sideways at height y.
float thrown(float y, float t, float seed, float amp) {
    float w = smoothstep(AIR_TOP, AIR_LOW, y);
    float flow = y * 0.011 - t * 2.6;
    return w * amp * (n1(flow, seed) * 1.7 + n1(flow * 2.3, seed + 11.0) * 0.7);
}
float threadX(float y, float t, float from, float to, float seed, float amp) {
    return mix(from, to, clamp((y - SRC) / (EYE - SRC), 0.0, 1.0)) + thrown(y, t, seed, amp);
}
float starLit(float t) { return smoothstep(52.0, 22.0, abs(thrown(EYE, t, 21.0, 170.0))); }
float planetLit(float t) {
    float s = 0.0;
    for (int i = 0; i < 17; i++) s += smoothstep(80.0, 30.0, abs(thrown(EYE, t, 40.0 + float(i) * 3.0, 130.0)));
    return s / 17.0 * 1.35;
}

void air(inout vec3 c, vec2 p) {
    float in_ = smoothstep(AIR_TOP - 40.0, AIR_TOP + 40.0, p.y) * (1.0 - smoothstep(AIR_LOW - 30.0, AIR_LOW + 40.0, p.y));
    c = mix(c, col(0x1d3f7a), 0.4 * in_);
    for (int i = 0; i < 26; i++) {
        float f = float(i);
        float x = mod(hash12(vec2(f, 1.0)) * 1300.0 + T * (30.0 + 50.0 * hash12(vec2(f, 2.0))), 1300.0) - 110.0;
        vec2 at = vec2(x, mix(AIR_TOP + 30.0, AIR_LOW - 20.0, fract(f * 0.618)));
        vec2 r = vec2(70.0 + 60.0 * hash12(vec2(f, 3.0)), 22.0 + 14.0 * hash12(vec2(f, 4.0)));
        float d = oval(p, at + vec2(0, 6.0 * sin(T * 2.0 + f)), r);
        c += col(0x5f9ce8) * (0.07 * cover(d) + 0.3 * exp(-abs(d) / 3.0) * smoothstep(0.2, -0.8, (p.y - at.y) / r.y));
    }
}

void thread(inout vec3 c, vec2 p, float from, float to, float seed, float amp, vec3 k, float width, float grown) {
    float head = mix(SRC, EYE, grown);
    if (p.y < SRC || p.y > head) return;
    float x = threadX(p.y, T, from, to, seed, amp);
    float slope = (threadX(p.y + 3.0, T, from, to, seed, amp) - x) / 3.0;
    float d = abs(p.x - x) / sqrt(1.0 + slope * slope);
    float run = 0.75 + 0.25 * sin((p.y - T * 700.0) * 0.06);
    c += k * run * (cover(d - width) + 0.35 * exp(-d / (width * 3.0))) * (1.0 - smoothstep(EYE - 40.0, EYE, p.y));
}

// An eye that waits for the light, as bright as `lit`.
void eye(inout vec3 c, vec2 p, vec2 at, float lit, vec3 k) {
    vec2 q = p - at;
    float open = 1.0 - 0.9 * smoothstep(0.05, 0.0, abs(fract(T / 3.7 + 0.1) - 0.5));
    float lids = max(length(q - vec2(0, 68)) - 118.0, length(q + vec2(0, 68)) - 118.0);
    lids = max(lids, abs(q.y) - 50.0 * open);
    paint(c, col(0xc98468), oval(p, at, vec2(128, 84)));
    paint(c, col(0xf4e8e4), lids);
    float iris = disc(q, vec2(0, -4), 40.0) + 100.0 * (1.0 - cover(lids));
    paint(c, col(0x4a7a8a), iris);
    paint(c, col(0x14101c), disc(q, vec2(0, -4), 21.0) + 100.0 * (1.0 - cover(lids)));
    paint(c, vec3(0.15) + k * 1.5 * lit, disc(q, vec2(9, -14), 5.0 + 9.0 * lit) + 100.0 * (1.0 - cover(lids)));
    paint(c, col(0x3a1c20), abs(lids) - 4.0 + 100.0 * step(8.0, q.y));
    c += k * lit * lit * 0.5 * exp(-length(q) / 75.0);
}

// The brightness of the last two seconds, newest at the right.
void trace(inout vec3 c, vec2 p, float cx, bool isStar, vec3 k) {
    vec2 q = p - vec2(cx, 1294);
    paint(c, col(0x0a0d22), box(q, vec2(0), vec2(175, 52), 14.0));
    if (abs(q.x) > 160.0 || abs(q.y) > 50.0) return;
    float best = 1e4;
    float prev = 0.0;
    for (int i = 0; i <= 12; i++) {
        float x = floor((q.x + 160.0) / 6.0) * 6.0 - 160.0 + 6.0 * float(i - 6);
        float t = T - (160.0 - x) / 160.0;
        float v = isStar ? starLit(t) : planetLit(t);
        float y = 34.0 - 68.0 * clamp(v, 0.0, 1.0);
        if (i > 0 && x <= 160.0) best = min(best, cap(q, vec2(x - 6.0, prev), vec2(x, y), 0.0, 0.0));
        prev = y;
    }
    c = mix(c, k, cover(best - 4.0));
}

vec3 cutaway(vec2 p) {
    vec3 c = sky(p + vec2(0, 300));
    air(c, p);
    float both = ease(PLANET_AT, PLANET_AT + 0.6);
    float grown = ease(7.4, 9.0);
    float starAt = mix(540.0, 290.0, ease(PLANET_AT - 0.3, PLANET_AT + 0.4));
    vec3 blue = col(0xbcd6ff), warm = col(0xffd090);
    // the star: a point
    float lit = starLit(T) * step(0.999, grown);
    c += lamp(p, vec2(starAt, SRC), 7.0, blue * 0.9, 0.0);
    float point = ease(6.3, 6.8) * (1.0 - ease(8.6, 9.0));
    c = mix(c, lime(), point * cover(abs(disc(p, vec2(starAt, SRC), 46.0 + 5.0 * sin(T * 6.0))) - 5.0));
    thread(c, p, starAt, starAt, 21.0, 170.0, blue, 6.0, grown);
    eye(c, p, vec2(starAt, EYE + 46.0), lit, blue);
    vec3 before = c;
    trace(c, p, starAt, true, blue);
    c = mix(before, c, ease(9.0, 9.5));
    if (both > 0.0) {
        vec3 d = c;
        float show = ease(PLANET_AT + 0.4, PLANET_AT + 2.0);
        // the disk, seen close: a small world with bands
        vec2 q = p - vec2(790, SRC - 6.0);
        d += warm * 0.5 * exp(-max(length(q) - 84.0, 0.0) / 24.0);
        vec3 ball = col(0xe8b878) * (0.75 + 0.35 * n2(vec2(q.x * 0.01, q.y * 0.09)));
        paint(d, ball * (0.35 + 0.75 * clamp(1.0 - length(q - vec2(-26, -30)) / 140.0, 0.0, 1.0)), length(q) - 82.0);
        float chosen = ease(14.0, 14.3) * (1.0 - ease(15.9, 16.1));
        for (int i = 0; i < 17; i++) {
            float from = 790.0 + (float(i) - 8.0) * 9.0;
            float seed = 40.0 + float(i) * 3.0;
            float mine = i == 4 ? chosen : 0.0;
            thread(d, p, from, 790.0, seed, 130.0, mix(warm * 0.33, lime() * 1.3, mine), mix(2.2, 6.0, mine), show);
        }
        eye(d, p, vec2(790, EYE + 46.0), planetLit(T) * step(0.999, show), warm);
        vec3 under = d;
        trace(d, p, 790.0, false, warm);
        d = mix(under, d, ease(PLANET_AT + 2.0, PLANET_AT + 2.5));
        c = mix(c, d, both);
    }
    return c;
}

// ---- low and high ------------------------------------------------------------

vec3 paths(vec2 p) {
    vec3 c = sky(p + vec2(300, 0));
    vec2 earth = vec2(300, 4300);
    float ground = length(p - earth) - 3000.0;
    float shell = ground - 330.0;
    c = mix(c, col(0x2c5ea8), 0.45 * cover(shell) * (0.6 + 0.4 * n2(p * vec2(0.008, 0.02) + vec2(-T * 0.7, 0))));
    c = mix(c, col(0x8fc4ff), 0.5 * exp(-abs(shell) / 3.0));
    paint(c, col(0x1c1a3c), ground);
    c += col(0x6a5a9a) * 0.4 * exp(-abs(ground) / 5.0);
    vec2 me = vec2(232, 1188);
    vec2 high = vec2(250, 430), low = vec2(890, 800);
    for (int k = 0; k < 2; k++) {
        vec2 from = k == 0 ? high : low;
        vec2 ba = from - me;
        float h = clamp(dot(p - me, ba) / dot(ba, ba), 0.0, 1.0);
        float side = dot(p - me, normalize(vec2(-ba.y, ba.x)));
        float along = h * length(ba);
        bool inAir = length(me + ba * h - earth) < 3330.0;
        float shake = inAir ? n1(along * 0.03 - T * 9.0, 30.0 + float(k)) * (k == 0 ? 14.0 : 44.0) * smoothstep(0.0, 80.0, along) : 0.0;
        float d = abs(side - shake);
        float end = step(0.001, h) * step(h, 0.999);
        float show = step(1.0 - h, ease(k == 0 ? 17.6 : 16.6, k == 0 ? 18.1 : 17.4));
        vec3 kk = inAir ? lime() : col(0xbcd6ff) * 0.6;
        c = mix(c, kk, show * end * cover(d - (inAir ? 7.0 : 3.0)));
    }
    c += lamp(p, high, 14.0, col(0xbcd6ff) * (1.0 + 0.5 * n1(T * 9.0, 50.0)), 0.0);
    c += trembling(p, low, 17.0, 1.25);
    // the viewer's small self on the ground
    p = (p - vec2(222, 1300)) / 1.6 + vec2(222, 1300);
    paint(c, col(0xc98a22), cap(p, vec2(216, 1300), vec2(222, 1262), 24.0, 18.0));
    paint(c, col(0xc98468), disc(p, vec2(228, 1232), 22.0));
    paint(c, col(0xc22f34), max(disc(p, vec2(226, 1225), 25.0), p.y - 1224.0));
    paint(c, col(0xf2e6d0), disc(p, vec2(220, 1197), 9.0));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    T = iTime;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    // the view tilts up into the air, slides over to the two paths, and comes back down to the roof
    float up = ease(TILT_UP, TILT_UP + 1.1);
    float over = ease(TO_PATHS, TO_PATHS + 0.6);
    float back = ease(TO_ROOF, TO_ROOF + 0.9);
    // Each move slides one scene over the next, feathered so that no edge shows between their skies.
    vec3 c = vec3(0.0);
    if (T < TILT_UP + 1.1) {
        float y = p.y - up * 2260.0;
        float w = smoothstep(-340.0, 0.0, y);
        if (w > 0.0) c += w * roof(vec2(p.x, y));
        if (w < 1.0) c += (1.0 - w) * cutaway(vec2(p.x, y + 2260.0));
    } else if (T < TO_ROOF) {
        float x = p.x + over * 1500.0;
        float w = smoothstep(1080.0, 1500.0, x);
        if (w < 1.0) c += (1.0 - w) * cutaway(vec2(x, p.y));
        if (w > 0.0) c += w * paths(vec2(x - 1500.0, p.y));
    } else {
        // a slow push in on the last pictures
        float z = 1.0 + 0.07 * ease(20.5, 30.0);
        float x = p.x + back * 1500.0;
        float w = smoothstep(1080.0, 1500.0, x);
        if (w < 1.0) c += (1.0 - w) * paths(vec2(x, p.y));
        if (w > 0.0) c += w * roof((vec2(x - 1500.0, p.y) - vec2(540, 900)) / z + vec2(540, 900));
    }
    c *= 1.0 - 0.25 * pow(length((p - vec2(540, 900)) / vec2(900, 1300)), 2.0);
    c = c / (1.0 + max(c - 0.8, vec3(0.0)) * 0.6);
    vec3 o = linearToSrgb(clamp(c, 0.0, 1.0));
    fragColor = vec4(o + (hash12(fragCoord + fract(iTime)) - 0.5) / 255.0, 1.0);
}
