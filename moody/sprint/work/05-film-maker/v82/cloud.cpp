// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V82, "The cloud that ran after a man": a picture book painted from signed distances, our own renderer.
// Usage: cloud FRAME, writes one 1080x1920 RGB frame at 30 fps to stdout.
//
// The world is flat and measured in pixels of the full frame; a camera (center and zoom) looks at it. Every shape
// is a distance function, filled with antialiasing, a warm inner edge toward the sun and a cool one away from it,
// so that flat color reads as painted volume. Shots are picked by time in `main`.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static V unit(V a) { float l = len(a); return l > 1e-5f ? a * (1 / l) : V{1, 0}; }
static V dir(float a) { return {std::sin(a), std::cos(a)}; }  // 0 points down, positive leans right
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float back(float x) { x = clamp01(x) - 1; return 1 + 2.7f * x * x * x + 1.7f * x * x; }  // ease with overshoot
static float hash(float x, float y) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }
static float noise(float x, float y) {
    float i = std::floor(x), j = std::floor(y), u = x - i, v = y - j;
    u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v);
    return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v);
}

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }

static std::vector<C> img(W * H);
static V camc{540, 960};
static float zoom = 1, T = 0;
static V clip0{-1e5f, -1e5f}, clip1{1e5f, 1e5f};  // world box that limits what is painted
static V scr(V p) { return {(p.x - camc.x) * zoom + W / 2.f, (p.y - camc.y) * zoom + H / 2.f}; }
static V world(V s) { return {(s.x - W / 2.f) / zoom + camc.x, (s.y - H / 2.f) / zoom + camc.y}; }

// Fills where `d` (in world units) is negative, inside the world box `lo`..`hi`. `edge` is the width of the lit and
// shaded rims (0 for flat), `soft` a blur width for shadows and glows, `a` the opacity.
template <class F> static void fill(F d, V lo, V hi, C col, float a = 1, float edge = 0, float soft = 0) {
    V s0 = scr(lo), s1 = scr(hi);
    V k0 = scr(clip0), k1 = scr(clip1);
    int x0 = max(0, int(s0.x - 2 - soft * zoom)), x1 = min(W - 1, int(s1.x + 2 + soft * zoom));
    int y0 = max(0, int(s0.y - 2 - soft * zoom)), y1 = min(H - 1, int(s1.y + 2 + soft * zoom));
    x0 = max(x0, int(max(0.f, k0.x))); y0 = max(y0, int(max(0.f, k0.y)));
    x1 = min(x1, int(min(float(W), k1.x))); y1 = min(y1, int(min(float(H), k1.y)));
    const V sun = unit({-1, -1.3f});
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            V p = world({x + .5f, y + .5f});
            float v = d(p);
            float cov = soft > 0 ? 1 - smooth(-soft, soft, v) : clamp01(.5f - v * zoom);
            if (cov <= 0) continue;
            C c = col;
            if (edge > 0) {
                float lit = clamp01(d(p + sun * edge) * zoom * .12f + .5f) * (d(p + sun * edge) > 0);
                float dark = clamp01(d(p - sun * edge * 1.8f) * zoom * .08f + .4f) * (d(p - sun * edge * 1.8f) > 0);
                c = mix(c, {min(1.f, c.r * 1.25f + .12f), min(1.f, c.g * 1.12f + .07f), c.b * 1.0f}, lit * .8f);
                c = mix(c, {c.r * .62f, c.g * .60f, c.b * .80f}, dark * .75f);
            }
            C &o = img[y * W + x];
            o = mix(o, c, cov * a);
        }
}
static void disc(V c, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    fill([=](V p) { return len(p - c) - r; }, c - V{r, r}, c + V{r, r}, col, a, edge, soft);
}
static void oval(V c, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    fill([=](V p) { V q = p - c; float k = len({q.x / rx, q.y / ry}); return (k - 1) * min(rx, ry); }, c - V{rx, ry}, c + V{rx, ry}, col, a, edge, soft);
}
static float segd(V p, V a, V b, float ra, float rb) {
    V ab = b - a; float h = clamp01(dot(p - a, ab) / max(1e-4f, dot(ab, ab)));
    return len(p - a - ab * h) - mix(ra, rb, h);
}
static void limb(V a, V b, float ra, float rb, C col, float edge = 6, float al = 1) {
    float r = max(ra, rb);
    fill([=](V p) { return segd(p, a, b, ra, rb); }, {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, col, al, edge);
}
static void curve(V a, V m, V b, float ra, float rb, C col, float edge = 0, float al = 1) {
    V prev = a;
    for (int i = 1; i <= 10; i++) {
        float t = i / 10.f; V q = mix(mix(a, m, t), mix(m, b, t), t);
        limb(prev, q, mix(ra, rb, (i - 1) / 10.f), mix(ra, rb, t), col, edge, al);
        prev = q;
    }
}
static void box(V lo, V hi, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    V c = (lo + hi) * .5f, h = (hi - lo) * .5f;
    fill([=](V p) { V q{std::fabs(p.x - c.x) - h.x + r, std::fabs(p.y - c.y) - h.y + r};
                    return len({max(q.x, 0.f), max(q.y, 0.f)}) + min(max(q.x, q.y), 0.f) - r; }, lo, hi, col, a, edge, soft);
}
static void poly(std::vector<V> v, C col, float a = 1, float edge = 0, float soft = 0) {
    V lo = v[0], hi = v[0];
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V p) {
        float d = 1e18f, s = 1;
        for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
            V e = v[j] - v[i], w = p - v[i], b = w - e * clamp01(dot(w, e) / dot(e, e));
            d = min(d, dot(b, b));
            bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
            if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
        }
        return s * std::sqrt(d);
    }, lo, hi, col, a, edge, soft);
}

static void sky(C top, C bottom) {
    for (int y = 0; y < H; y++) {
        C c = mix(top, bottom, smooth(0, H * .75f, y));
        for (int x = 0; x < W; x++) {
            float n = noise(x * .004f + T * .03f, y * .012f) * .6f + noise(x * .011f, y * .03f) * .4f;
            img[y * W + x] = mix(c, rgb(0xfff1dd), smooth(.55f, .85f, n) * .5f * (1 - y / float(H)));
        }
    }
}

// The thread of smoke: rises from `base`, leans with the wind, and thickens with `k` (0 to 1).
static void smoke(V base, float k, float height = 900) {
    for (int i = 0; i < 46; i++) {
        float u = std::fmod(i / 46.f + T * .09f, 1.f);
        V p = base + V{std::sin(u * 7 + i * .7f - T * 1.3f) * (10 + 55 * u) + u * u * 190, -u * height};
        float r = (8 + 66 * u) * (.45f + 1.0f * k) * (.8f + .4f * hash(i, 3));
        disc(p, r, mix(rgb(0x3b3346), rgb(0x8d7f92), u), (1 - u) * (.55f + .4f * k) * smooth(0, .06f, u), 0, r * .5f);
    }
}

static void window(V lo, V hi, C frame, bool lit = false) {
    box(lo - V{10, 10}, hi + V{10, 10}, 8, frame, 1, 4);
    box(lo, hi, 4, lit ? rgb(0xffd98a) : rgb(0x4d6b84));
    float w = hi.x - lo.x, sway = std::sin(T * 1.6f + lo.x) * w * .05f;
    poly({lo, {lo.x + w * .42f, lo.y}, {lo.x + w * .12f + sway, hi.y}, {lo.x, hi.y}}, rgb(0xf3e4cf), .9f);
    box({lo.x + w * .5f - 4, lo.y}, {lo.x + w * .5f + 4, hi.y}, 0, frame);
    box({lo.x - 20, hi.y + 6}, {hi.x + 20, hi.y + 24}, 6, frame, 1, 4);
}

// One row of houses standing on `ground`, seeded so that each street differs; `par` is how far back it is.
static void street(float ground, int seed, float par, float x0, float x1) {
    static const int walls[] = {0x5f9a93, 0xd98a6c, 0xe7c488, 0x8d7ea6, 0x7fa4b8, 0xc96a63};
    float shift = camc.x * par;
    float x = x0 - 400;
    for (int i = 0; x < x1 + 800; i++) {
        float w = 300 + 190 * hash(i, seed), h = (560 + 360 * hash(i, seed + 1)) * (1 - par * .45f);
        float a = x + shift, b = a + w - 10, top = ground - h;
        C wall = rgb(walls[(i * 5 + seed) % 6]), haze = rgb(0xf0cdb4);
        wall = mix(wall, haze, par * 1.1f);
        C roof = mix(rgb(i % 2 ? 0x8a4a55 : 0x4f5573), haze, par * 1.1f);
        float peak = 110 + 90 * hash(i, seed + 2);
        box({a + w * .66f, top - peak * .9f}, {a + w * .66f + 55, top + 10}, 4, mix(rgb(0xa8655a), haze, par), 1, 5);
        poly({{a - 28, top + 12}, {a + w * (.35f + .3f * hash(i, seed + 3)), top - peak}, {b + 28, top + 12}}, roof, 1, 9);
        box({a, top}, {b, ground}, 6, wall, 1, 10);
        for (float wy = top + 70; wy < ground - 330 * (1 - par); wy += 190)
            for (int k = 0; k < 2; k++) {
                float wx = a + w * (.14f + .46f * k);
                window({wx, wy}, {wx + w * .24f, wy + 110}, mix(rgb(0xf6e7d2), haze, par), hash(i + k, wy) > .8f);
            }
        if (par < .2f) {
            float dx = a + w * (.2f + .4f * hash(i, seed + 4));
            box({dx, ground - 260}, {dx + 120, ground}, 50, mix(rgb(0x6b5045), wall, .15f), 1, 7);
            disc({dx + 96, ground - 125}, 9, rgb(0xf4c95d), 1, 3);
            for (int k = 0; k < 40; k++)
                box({a + 20 + hash(k, i) * (w - 90), top + 30 + hash(i, k) * (h - 60)}, {a + 60 + hash(k, i) * (w - 90), top + 46 + hash(i, k) * (h - 60)}, 6, rgb(0x5a3f55), .1f);
        }
        x += w;
    }
}

static void cobbles(float ground, float x0, float x1) {
    box({x0, ground}, {x1, ground + 1400}, 0, rgb(0x8b7b8c));
    box({x0, ground}, {x1, ground + 26}, 0, rgb(0xc7b2ae), 1, 6);
    float y = ground + 44;
    for (int row = 0; row < 14; row++) {
        float h = 26 + row * 7, w = h * 2.3f;
        float start = std::floor(x0 / w) * w + (row % 2) * w * .5f;
        for (float x = start - w; x < x1; x += w) {
            float n = hash(std::floor(x / w), row);
            box({x + 4, y + 3}, {x + w - 4, y + h - 3}, h * .4f, mix(rgb(0x9c8a98), rgb(0xb69d97), n), 1, 4);
        }
        y += h;
    }
}

static void lamp(V foot) {
    limb(foot, foot - V{0, 700}, 16, 11, rgb(0x33334a), 5);
    box(foot + V{-40, -20}, foot + V{40, 10}, 10, rgb(0x33334a), 1, 5);
    disc(foot - V{0, 750}, 110, rgb(0xffdf9a), .28f, 0, 100);
    poly({foot + V{-38, -790}, foot + V{38, -790}, foot + V{24, -700}, foot + V{-24, -700}}, rgb(0xffe4a8), 1, 8);
    poly({foot + V{-52, -786}, foot + V{0, -835}, foot + V{52, -786}}, rgb(0x33334a), 1, 5);
}

static void barrel(V foot) {
    oval(foot, 190, 34, rgb(0x2c2440), .35f, 0, 26);
    fill([=](V p) { V q = p - (foot - V{0, 190}); float w = 150 - q.y * q.y * .0009f; return max(std::fabs(q.x) - w, std::fabs(q.y) - 190); },
         foot + V{-160, -385}, foot + V{160, 5}, rgb(0x9a6541), 1, 14);
    for (int i = -2; i <= 2; i++) limb(foot + V{i * 50.f, -375}, foot + V{i * 50.f, -8}, 3, 3, rgb(0x6d432f), 0);
    for (float y : {-320.f, -70.f}) box(foot + V{-148, y}, foot + V{148, y + 28}, 8, rgb(0x54536b), 1, 6);
    oval(foot - V{0, 380}, 118, 24, rgb(0x6d432f), 1, 6);
}

// ---------------------------------------------------------------------------------------------- the man
struct Man {
    V hip{0, 0};                                   // pelvis
    float lean = 0;                                // torso, positive forward to the right
    V footA{40, 250}, footB{-40, 250};             // ankles, from the hip
    V handA{70, -20}, handB{-70, -20};             // hands, from the neck
    float head = 0;                                // head tilt
    float turn = 1;                                // face looks right (1) or left (-1)
    float eyes = 0, brow = 0, open = 1, mouth = 0;  // pupil x (-1..1), brow lift, lid opening, mouth opening
    float wind = 0;                                // how far coat and scarf stream behind
};

// Two bones from `a` to `b`; `side` picks which way the joint bends.
static V joint(V a, V b, float l1, float l2, float side) {
    V d = b - a; float l = min(len(d), l1 + l2 - .1f); V u = unit(d);
    float x = (l * l + l1 * l1 - l2 * l2) / (2 * l), y = std::sqrt(max(0.f, l1 * l1 - x * x));
    return a + u * x + V{-u.y, u.x} * (y * side);
}

static const C SKIN = rgb(0xf0b693), COAT = rgb(0xe2a13a), PANTS = rgb(0x414a6e), SHOE = rgb(0x4a2f36), SCARF = rgb(0xd2362c), HAIR = rgb(0x4a2f2a);

static void leg(V hip, V ankle, float toe, C col) {
    V knee = joint(hip, ankle, 135, 135, -toe);
    limb(hip, knee, 40, 29, col);
    limb(knee, ankle, 29, 20, col);
    limb(ankle + V{-10 * toe, 8}, ankle + V{58 * toe, 14}, 24, 19, SHOE);
}
static void arm(V sh, V hand, float bend, C col) {
    V el = joint(sh, hand, 112, 105, bend);
    limb(sh, el, 33, 25, col);
    limb(el, hand, 25, 19, col);
    disc(hand, 27, SKIN, 1, 6);
    limb(hand + V{-15, -7}, hand + V{13, 2}, 11, 9, SKIN, 4);  // the thumb lies across the fist, never up
}

static void face(V c, const Man &m) {
    float f = m.turn;
    auto P = [&](float x, float y) { float s = std::sin(m.head), k = std::cos(m.head); return c + V{x * f * k - y * s, x * f * s + y * k}; };
    disc(P(-62, 6), 24, SKIN, 1, 6);                              // ear
    oval(c, 96, 108, SKIN, 1, 16);
    oval(P(44, 38), 30, 20, rgb(0xe9796a), .35f, 0, 16);          // cheek
    for (int i = 0; i < 2; i++) {
        V e = P(i ? 62 : -2, -18);
        float rx = i ? 19 : 23, ry = (i ? 24 : 28) * max(.08f, m.open);
        if (m.open < .3f) { curve(e + V{-rx, -2}, e + V{0, 14}, e + V{rx, -2}, 5, 5, HAIR); continue; }
        oval(e, rx + 4, ry + 4, rgb(0x8a5a55), .5f);
        oval(e, rx, ry, rgb(0xfffaf0));
        V pu = e + V{m.eyes * 9, 2};
        if (m.open > .3f) disc(pu, min(12.f, ry * .7f), rgb(0x2b1d2e)), disc(pu + V{-4, -5}, 4, rgb(0xffffff));
        curve(e + V{-rx - 2, -ry - 12 - m.brow * 26 + (i ? 0 : 6) * m.brow}, e + V{0, -ry - 26 - m.brow * 34}, e + V{rx + 2, -ry - 14 - m.brow * 20}, 8, 6, HAIR);
    }
    curve(P(40, 16), P(94, 36), P(52, 48), 11, 15, mix(SKIN, rgb(0xd9785f), .35f), 5);  // nose
    if (m.mouth > .15f) oval(P(40, 68), 20 + 8 * m.mouth, 8 + 24 * m.mouth, rgb(0x6b2c38), 1);
    else curve(P(18, 68), P(42, 70 + 8), P(66, 62), 5, 5, rgb(0x8a3f45));
    curve(P(8, 50), P(44, 36), P(86, 46), 11, 5, HAIR);             // moustache
    // hair and hat
    for (int i = 0; i < 6; i++) disc(P(-78 + i * 3, -46 + i * 17), 28 - i * 2, HAIR, 1, 6);
    oval(P(-4, -82), 118, 24, rgb(0x2f6d6a), 1, 7);
    poly({P(-76, -84), P(-62, -170), P(56, -176), P(72, -88)}, rgb(0x2f6d6a), 1, 14);
    poly({P(-74, -104), P(70, -108), P(72, -88), P(-76, -84)}, SCARF, 1, 4);
}

static void man(const Man &m) {
    V up = V{std::sin(m.lean), -std::cos(m.lean)};
    V neck = m.hip + up * 200;
    V side{-up.y, up.x};
    V shA = neck - up * 38 + side * 30, shB = neck - up * 38 - side * 30;
    C far = mix(COAT, rgb(0x6a4058), .35f), farP = mix(PANTS, rgb(0x241d3a), .4f);
    float toe = m.turn;
    arm(shB, neck + m.handB, m.turn, far);
    leg(m.hip + V{-18, 0}, m.hip + m.footB, toe, farP);
    // coat tail streaming behind
    float flap = std::sin(T * 17) * 22 * min(1.f, m.wind);
    V tail = m.hip + V{-(40 + 190 * m.wind) * toe, 90 - 120 * m.wind + flap};
    curve(m.hip + up * 60, m.hip + V{-60 * toe, 60}, tail, 56, 16, far, 8);
    leg(m.hip + V{18, 0}, m.hip + m.footA, toe, PANTS);
    limb(m.hip + up * 14, neck - up * 30, 74, 66, COAT, 18);
    poly({m.hip + side * 72 + up * 40, m.hip - side * 72 + up * 40, m.hip - side * 88 - up * 50, m.hip + side * 80 - up * 46}, COAT, 1, 12);
    for (int i = 0; i < 3; i++) disc(m.hip + up * (30 + 52.f * i) + side * (30.f * toe), 9, rgb(0x6d432f), 1, 3);
    limb(neck - up * 26, neck + up * 40, 32, 30, SKIN);
    V head = neck + up * 118 + V{14 * toe, 0};
    face(head, m);
    // scarf
    limb(neck + side * 46 + up * 6, neck - side * 46 + up * 6, 24, 24, SCARF, 8);
    curve(neck - V{30 * toe, 0}, neck + V{-130 * toe, -10 - flap}, neck + V{-(80 + 200 * m.wind) * toe, 90 - 110 * m.wind + flap}, 24, 12, SCARF, 6);
    arm(shA, neck + m.handA, m.turn, COAT);
}

// A runner at phase `ph` (cycles), feet on `ground`.
static Man runner(float x, float ground, float ph) {
    Man m;
    float a = ph * 2 * PI, bob = -std::fabs(std::sin(a)) * 46;
    m.hip = {x, ground - 250 + bob};
    m.lean = .30f;
    auto foot = [&](float b) { float c = std::cos(b), s = std::sin(b); return V{c * 165 + 20, min(250.f, 232 - max(0.f, -s) * 175) - bob}; };
    m.footA = foot(a); m.footB = foot(a + PI);
    m.handA = V{20 - std::cos(a) * 130, 120 - std::max(0.f, -std::cos(a)) * 90};
    m.handB = V{20 + std::cos(a) * 130, 120 - std::max(0.f, std::cos(a)) * 90};
    m.head = .06f; m.wind = 1;
    return m;
}

// ---------------------------------------------------------------------------------------------- the cloud
struct Cloud {
    V c{0, 0};
    float s = 1, sx = 1, sy = 1;   // size and squash
    V look{1, 0};                  // where the pupils point
    float open = 1, worry = 1;     // lids; brows tipped up with worry (1) or down with effort (-1)
    float soot = 0, rain = .3f;    // blackness, and how hard it drips
    float fall = 260;              // how far its drops fall
};

static void rain(V c, float wide, float fall, float amount, float r = 1) {
    int n = int(150 * amount);
    for (int i = 0; i < n; i++) {
        float u = std::fmod(hash(i, 9) + T * (1.5f + hash(i, 2) * .5f), 1.f);
        V p = c + V{(hash(i, 1) - .5f) * wide + u * 20, u * fall};
        limb(p, p + V{3, 22 + 16 * amount}, 2 * r, 6 * r, rgb(0x8fc4e6), 0, .85f * (1 - u * u * .5f));
    }
}

static void cloud(const Cloud &k) {
    float s = k.s;
    static const float B[][3] = {{-120, 20, 72}, {-55, -40, 96}, {50, -52, 104}, {125, 8, 76}, {60, 40, 84}, {-45, 42, 88}, {0, 0, 110}};
    auto d = [&](V p) {
        V q{(p.x - k.c.x) / (s * k.sx), (p.y - k.c.y) / (s * k.sy)};
        float v = len(q - V{-120, 20}) - 72;
        for (int i = 0; i < 7; i++) {
            float wob = std::sin(T * 4 + i * 1.9f) * 5;
            float e = len(q - V{B[i][0], B[i][1] + wob}) - B[i][2];
            float h = clamp01(.5f + .5f * (v - e) / 14);
            v = mix(v, e, h) - 14 * h * (1 - h);
        }
        return v * s * min(k.sx, k.sy);
    };
    if (k.rain > 0) rain(k.c + V{0, 90 * s * k.sy}, 300 * s, k.fall, k.rain, min(1.f, s + .2f));
    V r{220 * s * k.sx, 185 * s * k.sy};
    C body = mix(rgb(0x8ea3c4), rgb(0x2f2a38), k.soot);
    fill(d, k.c - r, k.c + r, rgb(0x4a5578), 1, 0);
    fill([&](V p) { return d(p) + 6 * s; }, k.c - r, k.c + r, body, 1, 30 * s);
    for (int i = -1; i <= 1; i += 2) {
        V e = k.c + V{i * 52.f * s * k.sx + 14 * k.look.x * s, -12 * s * k.sy};
        float rr = 36 * s, oh = rr * 1.15f * max(.07f, k.open);
        oval(e, rr, oh, rgb(0xfffaf0), 1, 4 * s);
        V pu = e + k.look * (13 * s);
        if (k.open > .3f) disc(pu, min(19 * s, oh * .7f), rgb(0x241d3a)), disc(pu + V{-6 * s, -7 * s}, 6.5f * s, rgb(0xffffff));
        float in = k.worry * 20 * s;
        curve(e + V{-i * 34 * s, -oh - 16 * s - in}, e + V{0, -oh - 30 * s}, e + V{i * 34 * s, -oh - 16 * s + in * .5f}, 9 * s, 7 * s, rgb(0x2c2846));
    }
    float o = k.worry > 0 ? 1 : .35f;
    oval(k.c + V{8 * k.look.x * s, 52 * s * k.sy}, 17 * s, 8 * s + 14 * s * o * (.6f + .4f * std::fabs(std::sin(T * 7))), rgb(0x3a2b4a));
    oval(k.c + V{-100 * s * k.sx, 36 * s}, 26 * s, 15 * s, rgb(0xe98a9a), .4f * (1 - k.soot), 0, 14 * s);
    oval(k.c + V{100 * s * k.sx, 36 * s}, 26 * s, 15 * s, rgb(0xe98a9a), .4f * (1 - k.soot), 0, 14 * s);
}

// ---------------------------------------------------------------------------------------------- his house
static void flame(V base, float h, float seed) {
    if (h < 8) return;
    for (int layer = 0; layer < 3; layer++) {
        float k = 1 - layer * .3f, w = h * .32f * k;
        float sway = std::sin(T * 11 + seed + layer) * h * .14f;
        V tip = base + V{sway, -h * k * (1 + .15f * std::sin(T * 17 + seed * 3))};
        curve(base - V{0, w * .7f}, base + V{-sway * .4f, -h * k * .6f}, tip, w, 3, rgb(layer == 0 ? 0xe4502f : layer == 1 ? 0xf7902f : 0xffd75a));
    }
}

// His house, centered on `at.x`, standing on `at.y`: the red door, the crooked chimney, his portrait in the window.
static void home(V at, float fire) {
    float x = at.x, g = at.y;
    disc({x, g - 1000}, 420, rgb(0xff9a3a), .35f * fire, 0, 380);
    poly({{x + 120, g - 1000}, {x + 130, g - 1190}, {x + 240, g - 1205}, {x + 222, g - 800}}, rgb(0xa8655a), 1, 12);
    box({x + 112, g - 1220}, {x + 258, g - 1184}, 8, rgb(0x7d4a47), 1, 6);
    for (int i = 0; i < 4; i++) flame({x - 250 + i * 110.f, g - 830 - (i == 1 || i == 2 ? 130.f : 30.f)}, 190 * fire * (.7f + .5f * hash(i, 4)), i * 2.1f);
    flame({x + 185, g - 1200}, 250 * fire, 9);
    poly({{x - 420, g - 730}, {x - 40, g - 1090}, {x + 420, g - 730}}, rgb(0x57507a), 1, 24);
    for (int row = 0; row < 6; row++)
        for (int i = -row; i <= row; i++) oval({x - 40 + i * 62.f + 6 * row, g - 1030 + row * 52.f}, 30, 14, rgb(0x6c628e), .8f, 4);
    for (int i = 0; i < 3; i++) flame({x - 190 + i * 170.f, g - 745 - 40.f * (i == 1)}, 170 * fire * (.6f + .6f * hash(i, 8)), i * 4.f);
    box({x - 360, g - 740}, {x + 360, g}, 12, rgb(0xf0d9b5), 1, 18);
    box({x - 385, g - 752}, {x + 385, g - 710}, 14, rgb(0x57507a), 1, 8);
    window({x - 270, g - 600}, {x - 40, g - 370}, rgb(0x2f6d6a), true);
    // the portrait: the same hat, moustache and scarf
    box({x - 215, g - 512}, {x - 95, g - 374}, 8, rgb(0x8a5a2f), 1, 6);
    box({x - 204, g - 501}, {x - 106, g - 385}, 4, rgb(0xfff1dd));
    oval({x - 155, g - 438}, 29, 33, SKIN, 1, 5);
    oval({x - 155, g - 464}, 40, 8, rgb(0x2f6d6a));
    poly({{x - 180, g - 465}, {x - 174, g - 492}, {x - 136, g - 492}, {x - 132, g - 465}}, rgb(0x2f6d6a));
    disc({x - 164, g - 444}, 4, rgb(0x2b1d2e)); disc({x - 143, g - 444}, 4, rgb(0x2b1d2e));
    curve({x - 176, g - 424}, {x - 153, g - 438}, {x - 130, g - 424}, 7, 3, HAIR);
    limb({x - 182, g - 402}, {x - 130, g - 402}, 13, 13, SCARF, 4);
    box({x + 60, g - 440}, {x + 260, g}, 90, rgb(0xd2362c), 1, 16);
    disc({x + 220, g - 210}, 16, rgb(0xf4c95d), 1, 5);
    window({x + 90, g - 660}, {x + 220, g - 540}, rgb(0x2f6d6a), fire > .2f);
    cobbles(g, x - 900, x + 900);
    for (int i = 0; i < 12; i++) {
        V p{x - 340 + hash(i, 6) * 250, g - 20};
        limb(p, p - V{0, 60 + 40 * hash(i, 7)}, 4, 3, rgb(0x4f7a52), 0);
        disc(p - V{0, 70 + 40 * hash(i, 7)}, 17, rgb(i % 2 ? 0xf2a7b0 : 0xf7d060), 1, 4);
    }
}

static void steam(V c, float wide, float amount) {
    for (int i = 0; i < 40; i++) {
        float u = std::fmod(hash(i, 12) + T * .45f, 1.f), r = 20 + 80 * u;
        disc(c + V{(hash(i, 13) - .5f) * wide + std::sin(u * 5 + i) * 40, -u * 420}, r, rgb(0xf6ece4), amount * (1 - u) * .7f * smooth(0, .15f, u), 0, r * .5f);
    }
}

// ---------------------------------------------------------------------------------------------- the shots
static float blink(float t) { return 1 - clamp01(1 - std::fabs(std::fmod(t + 1.3f, 2.7f) - .08f) / .08f); }

static const float G = 1500;  // the street's ground line

static void chase(float t) {  // 0 to 4.2
    float x = 560 + t * 620;
    camc = {x - 130, 1110}; zoom = 1.3f - .06f * smooth(0, 1.2f, t);
    sky(rgb(0x8fb6c9), rgb(0xf6d2ae));
    smoke({camc.x - 300, 860}, .14f);
    street(G - 90, 3, .55f, camc.x - 900, camc.x + 900);
    street(G, 1, .0f, camc.x - 900, camc.x + 900);
    cobbles(G, camc.x - 700, camc.x + 700);
    lamp({std::floor(camc.x / 900) * 900 + 1000, G + 60});
    Man m = runner(x, G, t * 1.75f);
    m.eyes = -1; m.turn = 1; m.brow = .8f; m.mouth = .55f + .2f * std::sin(t * 9); m.open = blink(t);
    float lunge = std::pow(max(0.f, std::sin(t * 3.4f - .6f)), 3);
    // one leap over a puddle, so that the run changes before it tires
    float jump = std::sin(PI * clamp01((t - 2.75f) / .75f));
    oval({560 + 3.12f * 620, G + 22}, 210, 30, rgb(0x6c86a8), .95f, 6);
    oval({520 + 3.12f * 620, G + 18}, 90, 9, rgb(0xcfe0ee), .8f);
    m.hip.y -= 200 * jump; m.lean += .16f * jump;
    m.footA = mix(m.footA, V{190, 170}, jump); m.footB = mix(m.footB, V{-180, 140}, jump);
    m.handA = mix(m.handA, V{150, -90}, jump); m.handB = mix(m.handB, V{-150, -40}, jump);
    man(m);
    Cloud k;
    k.c = {x - 330 + lunge * 190, G - 700 + std::sin(t * 6) * 26 - lunge * 40};
    k.s = .95f; k.sx = 1 + .16f * lunge; k.sy = 1 - .08f * lunge; k.look = unit({1, .25f}); k.rain = .25f + .35f * lunge; k.worry = 1; k.fall = 420; k.open = blink(t + 1);
    cloud(k);
}

static void hide(float t) {  // 4.2 to 8.2, local t from 0
    camc = {540, 1090}; zoom = 1.08f + .07f * smooth(0, 3.8f, t);
    sky(rgb(0x9fb7d0), rgb(0xf3c6a6));
    smoke({190, 760}, .3f);
    street(G - 90, 9, .45f, -360, 1440);
    street(G, 4, 0, -360, 1440);
    cobbles(G, -200, 1300);
    // the man crouches behind the barrel, watching the wrong way
    float in = back(t / .55f);
    Man m;
    m.turn = -1;
    m.hip = {mix(1250, 640, in), G - 165 + 6 * std::sin(t * 9)};
    m.lean = -.25f;
    m.footA = {-90, 165}; m.footB = {70, 165};
    m.handA = {-120, 90}; m.handB = {40, 110};
    float found = smooth(2.3f, 2.5f, t);
    m.eyes = mix(-std::cos(t * 3.2f) , .1f, found); m.head = .25f * found;
    m.brow = .3f + .7f * found; m.mouth = .1f + .8f * smooth(2.45f, 2.7f, t); m.open = found > 0 ? 1.15f : blink(t);
    // found out, he springs up and bolts the way he faces
    float go = smooth(3.0f, 3.25f, t), away = 1500 * std::pow(max(0.f, t - 3.05f), 1.6f);
    if (go > 0) {
        Man r = runner(0, G, t * 2.2f);
        auto flip = [](V v) { return V{-v.x, v.y}; };
        m.hip = mix(m.hip, V{640, r.hip.y}, go); m.hip.x -= away; m.lean = mix(m.lean, -r.lean, go);
        m.footA = mix(m.footA, flip(r.footA), go); m.footB = mix(m.footB, flip(r.footB), go);
        m.handA = mix(m.handA, flip(r.handA), go); m.handB = mix(m.handB, flip(r.handB), go);
        m.wind = go;
    }
    man(m);
    barrel({500, G + 60});
    Cloud k;
    float come = smooth(.7f, 1.9f, t);
    k.c = {mix(-260, 600, come), 640 + 120 * smooth(1.8f, 2.4f, t) + std::sin(t * 5) * 14};
    k.c.x -= 1100 * std::pow(max(0.f, t - 3.35f), 1.6f);
    k.s = .9f; k.look = unit(mix(mix(V{1, .2f}, V{.1f, 1}, smooth(1.8f, 2.2f, t)), V{-1, .2f}, smooth(3.1f, 3.3f, t))); k.rain = .1f + .2f * found; k.fall = 400; k.worry = 1; k.open = blink(t);
    cloud(k);
}

static void door(float t) {  // 8.2 to 11.6
    camc = {540, 960 - 250 * smooth(1.6f, 2.5f, t)}; zoom = 1.0f;
    sky(rgb(0x8aa7c6), rgb(0xf0c09c));
    smoke({120, 720}, .5f);
    street(G - 100, 14, .5f, -360, 1440);
    float g = G;
    poly({{760, 560}, {770, 340}, {880, 340}, {886, 620}}, rgb(0xa8655a), 1, 10);
    box({750, 310}, {900, 350}, 8, rgb(0x7d4a47), 1, 6);
    poly({{140, 690}, {540, 380}, {980, 690}}, rgb(0x8a4a55), 1, 20);
    box({200, 670}, {920, g}, 10, rgb(0x7fa4b8), 1, 16);
    window({260, 790}, {400, 940}, rgb(0xf6e7d2), true);
    window({730, 790}, {860, 940}, rgb(0xf6e7d2));
    box({420, 990}, {690, g}, 30, rgb(0xf6e7d2), 1, 8);
    box({440, 1010}, {670, g}, 20, rgb(0x3a2a3c));
    cobbles(g, -100, 1200);
    float shut = smooth(.62f, .76f, t);
    if (t < .76f) {
        Man m = runner(mix(60, 555, clamp01(t / .56f)), g, t * 1.9f);
        m.eyes = -1; m.mouth = .6f; m.brow = .8f;
        float in = smooth(.5f, .68f, t), k = 1 - .42f * in, z = zoom;
        V c = camc, at{555, g - 40};
        zoom = z * k;
        camc = at + (c - at) * (1 / k);
        if (in > 0) clip0 = mix(V{-400, 200}, V{440, 1010}, in), clip1 = mix(V{1500, 2000}, V{670, g}, in);
        man(m);
        camc = c; zoom = z; clip0 = {-1e5f, -1e5f}; clip1 = {1e5f, 1e5f};
    }
    float shake = std::sin(t * 70) * 14 * clamp01(1 - std::fabs(t - 1.0f) / .25f) + std::sin(t * 90) * 8 * clamp01(1 - std::fabs(t - .76f) / .12f);
    if (t > .6f) {
        float left = mix(670, 440, shut);
        box({left + shake, 1010}, {670 + shake, g}, 14, rgb(0x6b5045), 1, 12);
        if (shut > .9f) {
            for (float y : {1070.f, 1280.f}) box({475 + shake, y}, {635 + shake, y + 150}, 14, rgb(0x7d5f50), 1, 7);
            disc({632 + shake, 1262}, 14, rgb(0xf4c95d), 1, 4);
        }
    }
    Cloud k;
    float come = smooth(.35f, .98f, t), splat = clamp01(1 - std::fabs(t - 1.08f) / .18f), up = smooth(1.55f, 2.4f, t), dive = smooth(2.75f, 3.25f, t);
    V at{mix(-240, 545, come), 1140 + std::sin(t * 6) * 16 * (1 - come)};
    at = mix(at, {825, 130}, up);
    at = mix(at, {825, 360}, dive * dive);
    k.c = at; k.s = .9f * (1 - .5f * dive);
    k.sx = (1 + .5f * splat) * (1 - .55f * dive); k.sy = (1 - .45f * splat) * (1 + .7f * dive);
    k.look = t < 1.3f ? V{1, 0} : unit(mix(V{.7f, -1}, V{.1f, 1}, smooth(2.3f, 2.6f, t)));
    k.worry = t > 1.9f ? -1 : 1; k.open = t > 1.1f && t < 1.3f ? .08f : 1; k.rain = .2f;
    if (t < 3.2f) cloud(k);
    if (dive > 0) box({750, 310}, {900, 350}, 8, rgb(0x7d4a47), 1, 6), box({764, 350}, {884, 470}, 0, rgb(0xa8655a));
    float puff = smooth(3.1f, 3.4f, t);
    for (int i = 0; i < 14; i++)
        disc({825 + (hash(i, 5) - .5f) * 260 * puff, 320 - hash(i, 6) * 170 * puff}, 34 * (1 - .5f * puff) + 6, rgb(0x4a4152), puff * (1 - smooth(3.3f, 3.7f, t)), 0, 14);
}

static void indoors(float t) {  // 11.6 to 14.6
    float fl = smooth(1.9f, 2.6f, t);
    camc = {540, 1000 + 30 * smooth(0, 1, t)}; zoom = 1.04f + .06f * smooth(0, 3, t);
    box({-200, -200}, {1300, 2200}, 0, rgb(0x6f8f8a));
    for (int i = -2; i < 16; i++) box({i * 110.f, -200}, {i * 110.f + 46, G - 40}, 0, rgb(0x7d9d96), .7f);
    box({-200, G - 60}, {1300, 2200}, 0, rgb(0x8a5a44), 1, 10);
    for (int i = 0; i < 9; i++) box({-200, G + i * i * 9.f + i * 40}, {1300, G + i * i * 9.f + i * 40 + 5}, 0, rgb(0x5f3b33));
    // window, with the smoke far off
    box({380, 340}, {720, 760}, 18, rgb(0xf6e7d2), 1, 8);
    box({402, 362}, {698, 738}, 8, rgb(0xf3c6a6));
    for (int i = 0; i < 22; i++) {
        float u = std::fmod(i / 22.f + T * .1f, 1.f);
        disc({500 + u * u * 110 + std::sin(u * 7 - T) * 14, 690 - u * 290}, 8 + 30 * u, rgb(0x4a4152), (1 - u * .7f) * .85f, 0, 10);
    }
    poly({{402, 738}, {402, 660}, {470, 610}, {545, 668}, {620, 625}, {698, 680}, {698, 738}}, rgb(0x8d7ea6));
    box({544, 362}, {556, 738}, 0, rgb(0xf6e7d2));
    box({360, 750}, {740, 778}, 10, rgb(0xf6e7d2), 1, 6);
    // hearth
    box({40, 900}, {420, G}, 26, rgb(0xb5655a), 1, 16);
    box({10, 870}, {450, 935}, 14, rgb(0x7d4a47), 1, 8);
    box({110, 1080}, {350, G - 30}, 110, rgb(0x241a2a));
    for (int i = 0; i < 3; i++) limb({140, G - 50 - i * 14.f}, {320, G - 80 + i * 16.f}, 17, 17, rgb(0x5f3b33), 6);
    // the man against the door, then off it in fright
    box({760, 760}, {1080, G - 40}, 20, rgb(0x6b5045), 1, 12);
    Man m;
    float jump = std::sin(PI * clamp01((t - 1.05f) / .55f)) * 120, fright = smooth(1.0f, 1.2f, t);
    float sag = smooth(.1f, .9f, t) * (1 - fright);
    m.turn = -1;
    m.hip = {780 + 30 * fright, G - 235 + 30 * sag - jump};
    m.lean = .14f - .28f * fright;
    m.footA = {-70, 235 - 30 * sag}; m.footB = {40, 235 - 30 * sag};
    m.handA = mix(V{-30, 190}, V{-170, -60}, fright); m.handB = mix(V{40, 190}, V{100, -110}, fright);
    m.open = fright > .5f ? 1.2f : mix(blink(t), .1f, smooth(.25f, .5f, t) * (1 - smooth(.8f, 1, t)));
    m.mouth = fright > .5f ? .9f : .3f * sag; m.brow = fright; m.eyes = -fright;
    man(m);
    float out = back((t - 1.0f) / .6f);
    if (t > 1.0f) {
        Cloud k;
        k.c = {mix(230, 330, out) + 0, mix(1320, 880, out) + std::sin(t * 5) * 12};
        k.s = .25f + .62f * out; k.soot = 1 - .75f * fl; k.look = unit(mix(V{0, .3f}, V{1, .1f}, smooth(2.0f, 2.3f, t)));
        k.open = t > 1.65f && t < 2.2f ? (std::fmod(t * 5, 1.f) < .5f ? .1f : 1) : 1; k.rain = .15f + .4f * fl; k.fall = 340;
        cloud(k);
    }
    for (int i = 0; i < 34; i++) {
        float a = clamp01((t - 1.0f) / 1.1f);
        V p{230 + (hash(i, 21) - .35f) * 640 * std::sqrt(a), 1300 - hash(i, 22) * 420 * std::sqrt(a) + 320 * a * a};
        if (a > 0) disc(p, 12 + 50 * hash(i, 23) * (1 - a * .5f), rgb(0x2f2a38), (1 - a) * .9f, 0, 18);
    }
}

static void tug(float t) {  // 14.6 to 17.4: on the hill, hauled back by the coat
    camc = {540, 1150}; zoom = 1.22f + .08f * smooth(0, 2.8f, t);
    sky(rgb(0x87a8c4), rgb(0xf4bd96));
    smoke({160, 1010}, .95f, 1000);
    street(1290, 23, .72f, -500, 1500);
    street(1440, 31, .5f, -500, 1500);
    poly({{-200, 1480}, {200, 1420}, {560, 1470}, {1300, 1400}, {1300, 2200}, {-200, 2200}}, rgb(0x6f9a6c), 1, 20);
    for (int i = 0; i < 90; i++) {
        V p{hash(i, 31) * 1100, 1500 + hash(i, 32) * 500};
        curve(p, p + V{2, -24}, p + V{14 + 8 * std::sin(T * 2 + i), -42}, 4, 1, rgb(0x86b07a));
    }
    float turned = smooth(1.5f, 1.75f, t);
    float yank = std::pow(std::fabs(std::sin(t * 6)), 2) * (1 - turned);
    Man m;
    m.turn = t < 1.62f ? 1 : -1;
    m.hip = {740 - 30 * yank - 110 * smooth(0, 1.5f, t) * (1 - .0f), 1340 + 8 * std::sin(t * 7) * (1 - turned)};
    m.lean = mix(.34f - .2f * yank, -.06f, turned);
    m.footA = {80, 240}; m.footB = {-60, 240};
    m.handA = mix(V{60, 100}, V{-105, 30}, turned); m.handB = mix(V{-20, 130}, V{60, 180}, turned);
    m.eyes = t < 1.1f ? 1 : -1; m.head = .2f * (1 - turned);
    m.open = t < 1.1f ? .35f + .2f * blink(t) : 1.15f; m.mouth = .35f + .5f * turned; m.brow = turned; m.wind = .4f + .3f * yank;
    man(m);
    Cloud k;
    k.c = {420 - 40 * yank - 90 * smooth(0, 1.5f, t), 1300 + 30 * std::sin(t * 6)};
    k.s = .66f; k.sx = 1 + .25f * yank; k.sy = 1 - .12f * yank; k.look = unit(mix(V{1, -.4f}, V{-1, -.5f}, yank));
    k.worry = 1; k.rain = .12f; k.open = blink(t);
    // its arm, which lets go and draws back in
    V grip = mix(m.hip + V{-90, 40}, k.c + V{60, 0}, smooth(1.55f, 1.8f, t));
    if (t < 1.8f) curve(k.c + V{80, -10}, mix(k.c, grip, .6f) + V{0, -30}, grip, 26, 14, rgb(0x8ea3c4), 8);
    cloud(k);
}

static void eyes(float t) {  // 17.4 to 18.8: close on his face
    camc = {540, 960}; zoom = 1;
    sky(rgb(0x87a8c4), rgb(0xf4bd96));
    smoke({930, 1500}, 1, 1300);
    float k = smooth(0, 1.4f, t);
    camc = {0, -28 - 20 * k}; zoom = 4.1f + .9f * k;
    Man m;
    m.turn = -1; m.hip = {14, 318}; m.eyes = -1; m.open = 1.0f + .3f * back((t - .35f) / .4f); m.brow = .5f + .6f * back((t - .35f) / .4f); m.mouth = .3f + .5f * k;
    face({0, 0}, m);
    for (int i = 0; i < 2; i++) {
        V e{i ? -66.f : -14.f, -12};
        flame(e + V{-12, 10}, 15 * smooth(.3f, .8f, t), i * 3.f);
    }
    limb({-70, 122}, {80, 128}, 30, 30, SCARF, 8);
    box({-140, 150}, {140, 420}, 60, COAT, 1, 14);
}

static void reveal(float t) {  // 18.8 to 24.6: his house, and the cloud at work
    float t0 = t;
    float out = 1 - smooth(2.3f, 4.6f, t0);
    float pull = smooth(0, 2.2f, t0);
    camc = {540, mix(900, 960, pull)}; zoom = mix(1.28f, 1.0f, pull);
    float wet = smooth(1.5f, 2.4f, t0);
    sky(mix(rgb(0x6c5f8a), rgb(0x7d9fc0), 1 - out), mix(rgb(0xf09a70), rgb(0xf6d2ae), 1 - out));
    smoke({730, 330}, .9f * out + .02f, 800);
    street(1500, 40, .5f, -500, 1500);
    home({520, 1620}, out);
    Cloud k;
    float come = back(t0 / .9f), swell = back((t0 - .9f) / .6f), spent = smooth(4.2f, 5.4f, t0);
    k.c = {mix(-300, 540, come) + 40 * std::sin(t0 * 2.2f) * wet, 330 + std::sin(t0 * 4) * 12 + 80 * spent};
    k.s = (.8f + .9f * swell) * (1 - .65f * spent); k.look = unit({.1f, 1}); k.worry = t0 > .9f ? -1 : 1;
    k.open = t0 > .9f && t0 < 1.5f ? .1f : (spent > .5f ? .45f : 1); k.rain = 0;
    if (wet > 0) rain(k.c + V{0, 90 * k.s}, 640 * k.s + 100, 1100, 2.2f * wet * (1 - spent), 1.3f);
    cloud(k);
    steam({500, 760}, 620, smooth(2.0f, 2.8f, t0) * (1 - smooth(4.6f, 5.8f, t0)));
    float in = smooth(2.3f, 4.0f, t0), stop = smooth(3.4f, 4.1f, t0);
    if (t0 > 2.3f) {
        Man m = runner(mix(-320, 180, in), 1700, t0 * 1.9f), still;
        still.hip = {180, 1450}; still.footA = {60, 250}; still.footB = {-50, 250}; still.handA = {60, 30}; still.handB = {-50, 40};
        m.hip = mix(m.hip, still.hip, stop); m.footA = mix(m.footA, still.footA, stop); m.footB = mix(m.footB, still.footB, stop);
        m.handA = mix(m.handA, still.handA, stop); m.handB = mix(m.handB, still.handB, stop);
        m.lean = mix(m.lean, 0, stop); m.wind = 1 - stop;
        m.head = -.2f; m.eyes = .9f; m.mouth = .4f; m.brow = .7f;
        man(m);
    }
}

static void after(float t) {  // 24.6 to the end: he gives the cloud a drink
    camc = {540, 1050 - 30 * smooth(0, 5, t)}; zoom = 1.12f + .08f * smooth(0, 6, t);
    sky(rgb(0x8fbcd0), rgb(0xfadfb8));
    static const int bow[] = {0xe9766a, 0xf4b860, 0xf7e08a, 0x9fcf9a, 0x86b7da, 0xa997c9};
    for (int i = 0; i < 6; i++)
        fill([=](V p) { return std::fabs(len(p - V{540, 1250}) - (760 - i * 30)) - 15; }, {-300, 400}, {1400, 1250}, rgb(bow[i]), .55f * smooth(.2f, 1.6f, t));
    street(1330, 44, .6f, -500, 1500);
    home({-20, 1520}, 0);
    cobbles(1520, -500, 1500);
    steam({60, 640}, 300, .35f);
    // he pours until it is full again; then it floats over and nuzzles him
    float pour = smooth(.6f, 1.0f, t) * (1 - smooth(3.0f, 3.5f, t)), grow = smooth(1.0f, 3.0f, t), near = back((t - 3.5f) / .9f);
    float happy = smooth(4.1f, 4.4f, t);
    Man m;
    m.turn = -1; m.hip = {770, 1300 + 4 * std::sin(t * 2)};
    m.lean = -.1f * pour; m.footA = {-70, 245}; m.footB = {50, 245};
    V can = mix(mix(V{-120, 110}, V{-215, -60}, pour), V{60, 190}, smooth(3.1f, 3.7f, t));
    m.handA = can + V{34, -8}; m.handB = mix(V{50, 170}, can + V{96, 20}, pour);
    m.eyes = 1; m.head = -.08f - .12f * happy; m.open = mix(blink(t), .1f, happy); m.brow = .25f + .4f * happy; m.mouth = 0;
    man(m);
    V neck = m.hip + V{std::sin(m.lean), -std::cos(m.lean)} * 200;
    V c = neck + can;
    float tip = .55f * pour;
    auto P = [&](float x, float y) { float s = std::sin(-tip), k = std::cos(-tip); return c + V{x * k - y * s, x * s + y * k}; };
    curve(P(60, -20), P(30, -120), P(-40, -48), 11, 11, rgb(0x3f7f8a), 4);
    poly({P(-62, -48), P(62, -48), P(52, 66), P(-52, 66)}, rgb(0x5aa3ab), 1, 12);
    limb(P(-46, 30), P(-150, -28), 17, 11, rgb(0x5aa3ab), 5);
    oval(P(-154, -30), 16, 26, rgb(0x3f7f8a), 1, 5);
    Cloud k;
    float s = .34f + .5f * back(grow);
    k.c = {330 + 10 * std::sin(t * 1.7f), 1180 - 140 * grow + std::sin(t * 3) * 12};
    k.c = mix(k.c, V{495 + 14 * std::sin(t * 5) * happy, 975 + 8 * std::sin(t * 10) * happy}, near);
    k.s = s; k.look = unit({.8f, -.4f}); k.worry = 0; k.open = happy > .5f ? .08f : grow < .25f ? .4f : blink(t + .4f); k.rain = .22f * smooth(2.4f, 3.0f, t) * (1 + happy); k.fall = 1500 - k.c.y - 40;
    V mouth = P(-160, -30);
    if (pour > .9f)
        for (int i = 0; i < 26; i++) {
            float u = std::fmod(i / 26.f + t * 1.6f, 1.f);
            V p = mix(mix(mouth, mouth + V{-90, -10}, u), mix(mouth + V{-90, -10}, k.c + V{40, -90 * s}, u), u) + V{hash(i, 2) * 16 - 8, 0};
            limb(p, p + V{-4, 14}, 4, 7, rgb(0x8fc4e6), 0);
        }
    cloud(k);
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    T = std::atoi(argv[1]) / 30.f;
    if (T < 4.2f) chase(T);
    else if (T < 8.2f) hide(T - 4.2f);
    else if (T < 11.6f) door(T - 8.2f);
    else if (T < 14.6f) indoors(T - 11.6f);
    else if (T < 17.4f) tug(T - 14.6f);
    else if (T < 18.8f) eyes(T - 17.4f);
    else if (T < 23.8f) reveal(T - 18.8f);
    else after(T - 23.8f);
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            const C &c = img[y * W + x];
            // paper tooth and a soft vignette
            float tooth = (noise(x * .45f, y * .45f) - .5f) * .055f + (noise(x * .06f, y * .06f) - .5f) * .045f;
            float dx = (x - W * .5f) / W, dy = (y - H * .5f) / H, vig = 1 - .55f * (dx * dx + dy * dy);
            float v[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(v[i] * vig + tooth) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
