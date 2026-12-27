// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V90, "One minute to seven": our own painter. Usage: clock FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// Everything is placed in design pixels (y downward) under one camera. The alarm clock is drawn in its own frame of
// reference, carried by `Rig`, so that a jerk of its minute hand can lift, swing, and stretch the whole of it while
// its face, arms, and bells stay attached.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <tuple>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f, DEG = PI / 180;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float hash(float x, float y) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }

static std::vector<C> img(W * H);
static float T = 0;

// Fills where `d` is negative inside `lo`..`hi` (screen pixels) with `paint`; `edge` sizes the rims, `soft` blurs.
template <class F, class G> static void fill_with(F d, G paint, V lo, V hi, float a, float edge, float soft) {
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(W - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
    const V sun{-.61f, -.79f};
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            V p{x + .5f, y + .5f};
            float v = d(p);
            float cov = soft > 0 ? 1 - smooth(-soft, soft, v) : clamp01(.5f - v);
            if (cov <= 0) continue;
            C c = paint(p);
            if (edge > 0) {
                float lit = clamp01(d(p + sun * edge) * .12f);
                float dark = clamp01(d(p - sun * (edge * 1.8f)) * .08f);
                c = mix(c, {min(1.f, c.r * 1.2f + .13f), min(1.f, c.g * 1.12f + .08f), c.b * 1.04f}, lit * .7f);
                c = mix(c, {c.r * .66f, c.g * .60f, c.b * .78f}, dark * .75f);
            }
            C &o = img[y * W + x];
            o = mix(o, c, cov * a);
        }
}
template <class F> static void fill(F d, V lo, V hi, C col, float a = 1, float edge = 0, float soft = 0) {
    fill_with(d, [=](V) { return col; }, lo, hi, a, edge, soft);
}

// Screen-space shapes.
static void s_oval(V c, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    if (rx < .5f || ry < .5f) return;
    fill([=](V p) { V q = p - c; return (len({q.x / rx, q.y / ry}) - 1) * min(rx, ry); }, c - V{rx, ry}, c + V{rx, ry}, col, a, edge, soft);
}
static auto capsule_d(V a, V b, float ra, float rb) {
    V ab = b - a;
    float l2 = max(1e-4f, dot(ab, ab));
    return [=](V p) { float h = clamp01(dot(p - a, ab) / l2); return len(p - a - ab * h) - mix(ra, rb, h); };
}
static void s_limb(V a, V b, float ra, float rb, C col, float al = 1, float edge = 0) {
    float r = max(ra, rb);
    fill(capsule_d(a, b, ra, rb), {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, col, al, edge);
}
static void s_poly(const std::vector<V> &v, C col, float a = 1, float edge = 0) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V p) {
        float d = 1e18f, s = 1;
        for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
            V e = v[j] - v[i], w = p - v[i], q = w - e * clamp01(dot(w, e) / max(1e-4f, dot(e, e)));
            d = min(d, dot(q, q));
            bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
            if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
        }
        return s * std::sqrt(d) - .7f;
    }, lo, hi, col, a, edge);
}

// The camera: the design point at the middle of the picture and its scale; designs are drawn for a still 1080x1920.
static float CX = 540, CY = 960, Z = 1;
static V S(float x, float y) { return {540 + (x - CX) * Z, 960 + (y - CY) * Z}; }
// World-space shapes, sizes in centimeters.
static void oval(float x, float y, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    s_oval(S(x, y), rx * Z, ry * Z, col, a, edge * Z, soft * Z);
}
static void disc(float x, float y, float r, C col, float a = 1, float edge = 0, float soft = 0) { oval(x, y, r, r, col, a, edge, soft); }
static void limb(float x0, float y0, float x1, float y1, float r0, float r1, C col, float edge = 0, float a = 1) {
    s_limb(S(x0, y0), S(x1, y1), r0 * Z, r1 * Z, col, a, edge * Z);
}
static void box(float x0, float y0, float x1, float y1, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    V lo = S(x0, y0), hi = S(x1, y1), c = (lo + hi) * .5f, h = (hi - lo) * .5f;
    float rr = r * Z;
    fill([=](V p) { V q{std::fabs(p.x - c.x) - h.x + rr, std::fabs(p.y - c.y) - h.y + rr};
                    return len({max(q.x, 0.f), max(q.y, 0.f)}) + min(max(q.x, q.y), 0.f) - rr; }, lo, hi, col, a, edge * Z, soft * Z);
}
static void poly(std::initializer_list<V> w, C col, float a = 1, float edge = 0) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q.x, q.y));
    s_poly(v, col, a, edge * Z);
}

static void seg(V a, V b, float ra, float rb, C c, float edge = 0, float al = 1) { limb(a.x, a.y, b.x, b.y, ra, rb, c, edge, al); }
// A stroke along a bent path, shaded as one shape so that its joints do not show.
static void curve(V a, V m, V b, float r, C c, float edge = 0) {
    std::vector<V> p;
    for (int i = 0; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        p.push_back(S(q.x, q.y));
    }
    float sr = r * Z;
    V lo = p[0], hi = p[0];
    for (V q : p) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V x) {
        float d = 1e9f;
        for (size_t i = 1; i < p.size(); i++) d = min(d, capsule_d(p[i - 1], p[i], sr, sr)(x));
        return d;
    }, lo - V{sr, sr}, hi + V{sr, sr}, c, 1, edge * Z);
}
static float ease_out(float x) { x = clamp01(x); return 1 - (1 - x) * (1 - x); }
static float pop(float t, float at) { float x = t - at; return x < 0 ? 0 : 1 + std::exp(-x * 9) * std::sin(x * 22) * .5f - std::exp(-x * 14); }


static const C INK = rgb(0x241a30), CREAM = rgb(0xfbefd8), RED = rgb(0xe5402f), REDD = rgb(0xa9262c), BRASS = rgb(0xe8b44c),
               SKIN = rgb(0xf2b795), BLUSH = rgb(0xe47f6c), HAIR = rgb(0x4b2a35), MUSTARD = rgb(0xe0a038), LILAC = rgb(0x9a86c8),
               WHITE = rgb(0xffffff), WOOD = rgb(0x8a5040);

constexpr float J0 = .55f, J1 = 4.3f, J2 = 6.5f, J3 = 8.7f, SLIP = 10.7f, QUIET = 12.6f, EYE = 13.0f, POINT = 13.6f, LOOKCAL = 14.3f,
                BACK = 16.1f, NAP = 17.4f;

static float window_of(float t, float a, float b, float in = .2f, float out = .25f) {
    return smooth(a, a + in, t) * (1 - smooth(b - out, b, t));
}

// ---- lettering --------------------------------------------------------------------------------------------------

// A word in strokes, its middle at `c`, each letter `w` wide and `h` tall.
static void word(const char *s, V c, float w, float h, float r, C col, float a = 1) {
    int n = 0;
    while (s[n]) n++;
    float step = w * 1.32f + r * 1.3f, x = c.x - (step * (n - 1) + w) / 2;
    for (int i = 0; i < n; i++, x += step) {
        auto l = [&](float a0, float b0, float a1, float b1) { seg({x + a0 * w, c.y + (b0 - .5f) * h}, {x + a1 * w, c.y + (b1 - .5f) * h}, r, r, col, 0, a); };
        switch (s[i]) {
        case 'S': l(1, .08f, .7f, 0), l(.7f, 0, .25f, 0), l(.25f, 0, 0, .14f), l(0, .14f, 0, .36f), l(0, .36f, .25f, .5f), l(.25f, .5f, .75f, .5f),
                  l(.75f, .5f, 1, .64f), l(1, .64f, 1, .86f), l(1, .86f, .75f, 1), l(.75f, 1, .28f, 1), l(.28f, 1, 0, .92f); break;
        case 'U': l(0, 0, 0, .78f), l(0, .78f, .28f, 1), l(.28f, 1, .72f, 1), l(.72f, 1, 1, .78f), l(1, .78f, 1, 0); break;
        case 'N': l(0, 1, 0, 0), l(0, 0, 1, 1), l(1, 1, 1, 0); break;
        case 'D': l(0, 0, 0, 1), l(0, 0, .6f, 0), l(.6f, 0, 1, .28f), l(1, .28f, 1, .72f), l(1, .72f, .6f, 1), l(.6f, 1, 0, 1); break;
        case 'A': l(0, 1, .5f, 0), l(.5f, 0, 1, 1), l(.2f, .66f, .8f, .66f); break;
        case 'Y': l(0, 0, .5f, .5f), l(1, 0, .5f, .5f), l(.5f, .5f, .5f, 1); break;
        case 'R': l(0, 1, 0, 0), l(0, 0, .72f, 0), l(.72f, 0, 1, .16f), l(1, .16f, 1, .34f), l(1, .34f, .72f, .5f), l(.72f, .5f, 0, .5f), l(.4f, .5f, 1, 1); break;
        case 'I': l(.5f, 0, .5f, 1); break;
        case 'G': l(1, .14f, .72f, 0), l(.72f, 0, .28f, 0), l(.28f, 0, 0, .24f), l(0, .24f, 0, .76f), l(0, .76f, .28f, 1), l(.28f, 1, .72f, 1),
                  l(.72f, 1, 1, .82f), l(1, .82f, 1, .54f), l(1, .54f, .56f, .54f); break;
        case 'Z': l(0, 0, 1, 0), l(1, 0, 0, 1), l(0, 1, 1, 1); break;
        case '!': l(.5f, 0, .5f, .68f), l(.5f, .97f, .5f, 1); break;
        }
    }
}

// ---- the room ---------------------------------------------------------------------------------------------------

static const V CAL{828, 640};
constexpr float CALS = .56f;

static float sunrise(float t) { return smooth(0, 24, t); }

static void room(float t) {
    float day = sunrise(t);
    for (int y = 0; y < H; y++) {
        C c = mix(mix(rgb(0x232046), rgb(0x3a2f60), day), mix(rgb(0x3d3566), rgb(0x66487a), day), clamp01(y / 1400.f));
        for (int x = 0; x < W; x++) img[y * W + x] = c;
    }
    for (int i = -2; i < 16; i++) box(i * 96.f, -200, i * 96.f + 34, 1500, 0, rgb(0x8c74b8), .09f);
    for (int j = 0; j < 15; j++)
        for (int i = -1; i < 12; i++) {
            float x = i * 96 + 65 + (j & 1) * 6, y = 120 + j * 100 + 40 * hash(i, j);
            for (int k = 0; k < 5; k++) disc(x + std::cos(k * 1.2566f) * 8, y + std::sin(k * 1.2566f) * 8, 5, rgb(0xd8b8e0), .13f);
        }
    // window with the low sun
    box(52, 500, 440, 930, 20, rgb(0x5a3a4a), 1, 8);
    box(76, 524, 416, 906, 8, mix(rgb(0x6a5a9a), rgb(0x9fb8e8), day), 1);
    box(76, 700, 416, 906, 8, rgb(0xffa873), .75f, 0, 60);
    float sy = 880 - 120 * day;
    disc(250, sy, 110, rgb(0xffd9a0), .35f, 0, 70);
    disc(250, sy, 52, rgb(0xfff0c0), 1, 0, 3);
    poly({{76, 906}, {76, 850}, {150, 806}, {150, 860}, {216, 860}, {216, 830}, {262, 795}, {310, 838}, {416, 820}, {416, 906}}, rgb(0x46345e));
    seg({246, 524}, {246, 906}, 9, 9, rgb(0x5a3a4a));
    seg({76, 700}, {416, 700}, 9, 9, rgb(0x5a3a4a));
    box(36, 906, 456, 938, 8, rgb(0x7a4a52), 1, 5);
    float sw = std::sin(t * 1.3f) * 14;
    poly({{34, 478}, {130, 478}, {96 + sw * .4f, 700}, {128 + sw, 960}, {30, 970}}, rgb(0x2f8f88), 1, 6);
    poly({{362, 478}, {458, 478}, {466, 970}, {400 + sw, 955}, {404 + sw * .5f, 700}}, rgb(0x2f8f88), 1, 6);
    seg({20, 480}, {470, 480}, 10, 10, BRASS, 3);
}

static void calendar(float t) {
    float glow = .5f + .5f * smooth(LOOKCAL - .2f, LOOKCAL + .4f, t);
    disc(745, 690, 260, rgb(0xffc27a), .2f * glow + .06f, 0, 190);
    seg({745, 510}, {650, 562}, 3, 3, INK);
    seg({745, 510}, {840, 562}, 3, 3, INK);
    disc(745, 508, 11, BRASS, 1, 3);
    box(588, 562, 914, 862, 14, INK, .3f, 0, 8);
    box(578, 550, 912, 850, 14, rgb(0xfff6e0), 1, 4);
    box(578, 550, 912, 606, 14, rgb(0x4a3f74), 1, 3);
    for (int i = 0; i < 6; i++) disc(612 + i * 53, 566, 8, CREAM), seg({612 + i * 53.f, 566}, {612 + i * 53.f, 538}, 4, 4, rgb(0xb9b4cc));
    word("SUNDAY", {745, 678}, 34, 70, 6.2f, RED);
    // a sun that dozes under the word
    V c{745, 788};
    for (int i = 0; i < 9; i++) {
        float a = PI + i * PI / 8;
        seg(c + V{std::cos(a) * 42, std::sin(a) * 42}, c + V{std::cos(a) * 54, std::sin(a) * 54}, 4, 4, MUSTARD);
    }
    disc(c.x, c.y, 33, rgb(0xffcf5a), 1, 3);
    for (float s : {-1.f, 1.f}) curve({c.x + s * 6, c.y - 5}, {c.x + s * 13, c.y + 3}, {c.x + s * 20, c.y - 5}, 2.6f, INK);
    curve({c.x - 9, c.y + 13}, {c.x, c.y + 20}, {c.x + 9, c.y + 13}, 2.6f, INK);
}

static void sunbeam(float t) {
    float a = .06f + .08f * sunrise(t);
    poly({{80, 560}, {410, 540}, {1100, 1130}, {1100, 1440}, {740, 1420}, {80, 890}}, rgb(0xffc884), a * .8f);
    poly({{250, 600}, {400, 580}, {1100, 1200}, {1100, 1330}}, rgb(0xffe0a8), a * .7f);
    for (int i = 0; i < 26; i++) {
        float u = std::fmod(hash(i, 21) + t * (.012f + .02f * hash(i, 22)), 1.f);
        V p = mix(V{150, 640 + 220 * hash(i, 23)}, V{980, 1100 + 330 * hash(i, 24)}, u);
        disc(p.x, p.y + std::sin(t * 1.7f + i) * 9, 2.5f + 2 * hash(i, 25), rgb(0xffeec0), .5f * std::sin(u * PI));
    }
}

// ---- the girl ---------------------------------------------------------------------------------------------------

struct Sleep { float open = 0, smile = .5f, point = 0; V look{700, 1200}; };

static void girl(float t, const Sleep &s) {
    float br = std::sin(t * 2.0f) * 5;
    // headboard and pillow
    box(-40, 850, 560, 1300, 90, WOOD, 1, 9);
    box(-20, 892, 520, 1280, 70, rgb(0x734038), 1, 6);
    oval(270, 1070, 250, 112, rgb(0xeadfee), 1, 12);
    curve({80, 1090}, {200, 1140}, {330, 1124}, 4, rgb(0xc4b4d4));
    V h{292, 1020 + br * .4f};
    // hair spread on the pillow
    for (auto [x, y, r] : {std::tuple<float, float, float>{-96, -30, 68}, {-62, -86, 66}, {14, -108, 72}, {86, -72, 58}, {-122, 34, 52}, {-100, 82, 38}, {108, -16, 44}})
        disc(h.x + x, h.y + y, r, HAIR, 1, 6);
    curve({h.x - 120, h.y + 60}, {h.x - 210, h.y + 70}, {h.x - 214, h.y + 16}, 8, HAIR, 2);
    curve({h.x - 90, h.y - 110}, {h.x - 140, h.y - 160}, {h.x - 176, h.y - 118}, 6, HAIR, 2);
    seg({h.x + 40, h.y + 80}, {h.x + 70, h.y + 150}, 40, 46, mix(SKIN, BLUSH, .35f), 3);
    oval(h.x, h.y, 108, 114, SKIN, 1, 10);
    oval(h.x - 100, h.y + 14, 21, 29, SKIN, 1, 4);
    curve({h.x - 104, h.y + 4}, {h.x - 92, h.y + 14}, {h.x - 102, h.y + 28}, 3, BLUSH);
    // fringe
    curve({h.x - 98, h.y - 26}, {h.x - 62, h.y - 112}, {h.x + 26, h.y - 100}, 27, HAIR, 4);
    curve({h.x + 10, h.y - 104}, {h.x + 86, h.y - 92}, {h.x + 100, h.y - 30}, 19, HAIR, 4);
    for (float sd : {-1.f, 1.f}) oval(h.x + 12 + sd * 66, h.y + 42, 27, 17, BLUSH, .6f, 0, 10);
    for (int k = 0; k < 2; k++) {
        V e{h.x + 12 + (k ? 46.f : -36.f), h.y + 6 + k * 5.f};
        float open = k ? s.open : 0;
        if (open > .05f) {
            oval(e.x, e.y, 23, 20 * open + 2, WHITE, 1, 2);
            V d = s.look - e;
            d = d * (1 / max(1.f, len(d)));
            disc(e.x + d.x * 9, e.y + d.y * 8, min(12.f, 14 * open), rgb(0x3d5a78));
            disc(e.x + d.x * 9, e.y + d.y * 8, min(7.f, 9 * open), INK);
            disc(e.x + d.x * 9 - 4, e.y + d.y * 8 - 4, 3.5f * open, WHITE);
            curve({e.x - 27, e.y - 4 * open}, {e.x, e.y - 34 * open}, {e.x + 27, e.y - 4 * open}, 5, HAIR);
            curve({e.x - 26, e.y - 36 - 8 * open}, {e.x, e.y - 50 - 8 * open}, {e.x + 26, e.y - 40 - 4 * open}, 5, HAIR);
        } else {
            curve({e.x - 24, e.y}, {e.x, e.y + 19}, {e.x + 24, e.y}, 5, HAIR);
            for (int i = -1; i <= 1; i++) seg({e.x + i * 13.f, e.y + 10 - std::abs(i) * 3.f}, {e.x + i * 19.f, e.y + 20 - std::abs(i) * 3.f}, 2.5f, 1, HAIR);
            curve({e.x - 24, e.y - 34}, {e.x, e.y - 44}, {e.x + 24, e.y - 34}, 4.5f, HAIR);
        }
    }
    curve({h.x + 16, h.y + 24}, {h.x + 34, h.y + 44}, {h.x + 12, h.y + 48}, 3.5f, BLUSH);
    curve({h.x - 8, h.y + 72 - 6 * s.smile}, {h.x + 14, h.y + 72 + 14 * s.smile}, {h.x + 38, h.y + 70 - 6 * s.smile}, 4.5f, rgb(0x93404a));
}

static void quilt(float t) {
    float br = std::sin(t * 2.0f) * 6;
    s_poly({S(-60, 1150), S(90, 1128 + br * .5f), S(280, 1162 + br), S(450, 1120 + br), S(620, 1170 + br), S(830, 1230), S(1140, 1250), S(1140, 1990), S(-60, 1990)}, MUSTARD, 1, 14 * Z);
    for (int i = 0; i < 9; i++)
        for (int j = 0; j < 5; j++) {
            float x = i * 150 - 40 + j * 22, y = 1240 + j * 130 + std::sin(i * 1.3f) * 18;
            if ((i + j) % 2) box(x, y, x + 96, y + 86, 22, (i + j) % 4 == 1 ? rgb(0x2f8f88) : rgb(0xf4d9a8), .75f);
        }
    curve({-60, 1190}, {240, 1190 + br}, {470, 1160 + br}, 20, rgb(0xf4e4c8), 5);
    curve({470, 1160 + br}, {640, 1240}, {1140, 1286}, 20, rgb(0xf4e4c8), 5);
    curve({120, 1290}, {300, 1360}, {250, 1500}, 6, rgb(0xb87528));
    curve({720, 1300}, {900, 1360}, {1010, 1500}, 6, rgb(0xb87528));
}

// The arm that comes out of the quilt and points at the calendar.
static void pointing(float t, float p) {
    float br = std::sin(t * 2.0f) * 4;
    V sh{386, 1170 + br}, el = mix(V{420, 1220}, V{505, 985}, p), wr = mix(V{450, 1220}, V{612, 842}, p);
    if (p <= .02f) return;
    seg(sh, el, 40, 32, LILAC, 5);
    seg(el, wr, 32, 24, LILAC, 5);
    seg(mix(el, wr, .86f), wr, 28, 27, CREAM, 3);
    V d = V{748, 728} - wr;
    d = d * (1 / len(d));
    V n{-d.y, d.x};
    seg(wr, wr + d * 34, 22, 31, SKIN, 4);                         // palm
    seg(wr + d * 42 + n * (-13), wr + d * 112 + n * (-15), 12, 9, SKIN, 3);  // the one finger out
    for (int i = 0; i < 3; i++) {                                    // the others folded
        V k = wr + d * (52 - i * 7.f) + n * (4.f + i * 13);
        seg(k, k - d * 20, 11, 11, mix(SKIN, BLUSH, .12f), 3);
    }
    seg(wr + d * 16 - n * 27, wr + d * 46 + n * 3, 13, 10, SKIN, 3);  // thumb over them
}

// ---- the clock --------------------------------------------------------------------------------------------------

struct Rig {
    V at{668, 1178};
    float rot = 0;
    V operator()(float x, float y) const {  // local to design, turning about the feet
        float c = std::cos(rot), s = std::sin(rot);
        y -= 230;
        return at + V{x * c - y * s, x * s + y * c + 230};
    }
};
struct Clock {
    Rig r;
    float minute = -30, bend = 0, grip = 1, lids = .06f, brow = -.6f, mouth = 0, teeth = 1, sweat = 0, ring = 0, hush = 0, droop = 0, nap = 0, tuck = 0;
    V look{668, 900}, shift{0, 0};  // `shift` moves the body away from what its gloves hold
};

static V dir(float deg) { return {std::sin(deg * DEG), -std::cos(deg * DEG)}; }

static void glove(V p, V along, float side) {
    V n{-along.y * side, along.x * side};
    disc(p.x + n.x * 13, p.y + n.y * 13, 31, WHITE, 1, 6);
    for (int i = -1; i <= 1; i++) {  // fingers folded over what it holds
        V a = p + along * (i * 18.f) + n * 8, b = p + along * (i * 18.f) - n * 22;
        seg(a, b, 11.5f, 11, INK, 0, .55f);
        seg(a, b, 9.5f, 9, WHITE, 2);
    }
}

static void clockman(float t, const Clock &k) {
    Rig r = k.r;
    V base = r.at;
    r.at = r.at + k.shift;
    Rig still = k.r;
    auto d = [&](V p, float rad, C c, float edge = 0, float a = 1) { disc(p.x, p.y, rad, c, a, edge); };
    oval(base.x, 1434, 240 - min(100.f, max(0.f, 1178 - base.y)), 30, INK, .4f, 0, 14);
    // legs and feet
    for (float s : {-1.f, 1.f}) {
        V hip = r(s * 110, 195), foot = r(s * 160, 250);
        seg(hip, foot, 24, 20, REDD, 4);
        d(foot, 32, BRASS, 6);
    }
    // bells and hammer
    float shake = k.ring * std::sin(t * 95);
    V top = r(0, -225), ham = r(shake * 70, -305);
    seg(top, ham, 9, 9, rgb(0xb9a8b0), 2);
    d(ham, 26, BRASS, 6);
    for (float s : {-1.f, 1.f}) {
        float droop = k.droop * 26;
        V a = r(s * 150, -190), b = r(s * (170 + droop), -240 + droop + shake * 6 * s);
        seg(a, b, 12, 12, BRASS, 2);
        float tilt = s * (38 + k.droop * 30) * DEG + k.r.rot;
        V up{std::sin(tilt), -std::cos(tilt)}, side{-up.y, up.x};
        std::vector<V> dome;
        for (int i = 0; i <= 18; i++) {
            float an = PI * i / 18;
            V q = b + side * (std::cos(an) * 88) + up * (std::sin(an) * 76 - 8);
            dome.push_back(S(q.x, q.y));
        }
        s_poly(dome, BRASS, 1, 14 * Z);
        V lip0 = b + side * 92 - up * 8, lip1 = b - side * 92 - up * 8;
        seg(lip0, lip1, 10, 10, rgb(0xc8902f), 3);
        d(b + up * 76, 13, rgb(0xc8902f), 3);
    }
    V o = r(0, 0);
    d(o, 236, RED, 24);
    d(o, 196, REDD);
    d(o, 184, rgb(0xfff4dc), 0);
    d(r(0, 6), 168, rgb(0xfffaee));
    for (int i = 0; i < 12; i++) {
        V a = r(dir(i * 30).x * 158, dir(i * 30).y * 158), b = r(dir(i * 30).x * 172, dir(i * 30).y * 172);
        if (i) seg(a, b, i % 3 ? 4.f : 7.f, i % 3 ? 4.f : 7.f, INK);
    }
    // the twelve, where the hand must not arrive, and the way still left to it
    V tw = r(0, -148);
    d(tw, 27, RED, 0, .22f + .14f * std::sin(t * 9) * (k.minute < -1));
    seg(tw + V{-12, -13}, tw + V{-12, 13}, 4.5f, 4.5f, INK);
    curve(tw + V{0, -8}, tw + V{9, -20}, tw + V{14, -7}, 4.5f, INK);
    seg(tw + V{14, -7}, tw + V{0, 13}, 4.5f, 4.5f, INK);
    seg(tw + V{0, 13}, tw + V{16, 13}, 4.5f, 4.5f, INK);
    if (k.minute < -2 && !k.nap) {
        std::vector<V> w{S(o.x, o.y)};
        for (int i = 0; i <= 8; i++) {
            V q = dir(k.minute * (1 - i / 8.f));
            V p = r(q.x * 156, q.y * 156);
            w.push_back(S(p.x, p.y));
        }
        s_poly(w, RED, .28f);
    }
    // the hour hand, near seven
    V h = dir(207);
    seg(o, r(h.x * 92, h.y * 92), 14, 8, INK, 2);
    // the face
    float blink = std::fmod(t + .4f, 3.3f) < .11f ? 1.f : k.lids;
    for (float s : {-1.f, 1.f}) {
        V e = r(s * 98, -34);
        d(e, 47, INK);
        d(e, 43, WHITE);
        V dd = k.look - e;
        dd = dd * (1 / max(1.f, len(dd)));
        V p = e + V{dd.x * 17, dd.y * 17};
        d(p, 21, rgb(0x2a1c22));
        d(p + V{-7, -8}, 7, WHITE);
        if (blink > .03f) {
            float edge = e.y - 45 + 92 * blink;
            fill([=](V q) {
                V w{CX + (q.x - 540) / Z, CY + (q.y - 960) / Z};
                return max(len(w - e) - 47, w.y - edge) * Z;
            }, S(e.x - 49, e.y - 49), S(e.x + 49, e.y + 49), rgb(0xf0c9b4));
            float half = std::sqrt(max(0.f, 47 * 47.f - (edge - e.y) * (edge - e.y)));
            if (blink > .7f) curve({e.x - 40, e.y + 8}, {e.x, e.y + 34}, {e.x + 40, e.y + 8}, 6.5f, INK);
            else seg({e.x - half, edge}, {e.x + half, edge}, 4.5f, 4.5f, INK);
        }
        V in = r(s * 52, -102 - (k.brow > 0 ? k.brow * 14 : -k.brow * 18)), out = r(s * 142, -96 - (k.brow > 0 ? k.brow * 14 : k.brow * 8));
        seg(in, out, 10, 7, INK, 2);
        oval(r(s * 126, 36).x, r(s * 126, 36).y, 30, 18, RED, .32f, 0, 12);
    }
    V m = r(30, 112);
    if (k.teeth > .5f) {  // gritted
        box(m.x - 55, m.y - 20, m.x + 55, m.y + 22, 19, INK);
        box(m.x - 48, m.y - 14, m.x + 48, m.y + 16, 13, WHITE);
        seg(m + V{-47, 1}, m + V{47, 1}, 2.5f, 2.5f, INK);
        for (int i = -2; i <= 2; i++) seg(m + V{i * 18.f, -14}, m + V{i * 18.f, 16}, 2.5f, 2.5f, INK);
    } else if (k.mouth > .08f) {
        oval(m.x, m.y + 4, 34, 8 + 34 * k.mouth, rgb(0x5a1a2c), 1, 2);
        oval(m.x, m.y + 8 + 22 * k.mouth, 21, 9 * k.mouth, BLUSH);
    } else {
        float sm = k.nap > 0 ? 1.f : -.6f;
        curve({m.x - 36, m.y - 8 * sm}, {m.x, m.y + 16 * sm}, {m.x + 36, m.y - 8 * sm}, 6, INK);
    }
    // the minute hand, red as nothing else on the dial is, and drawn out long while he hangs on to it
    V u = dir(k.minute), nn{-u.y, u.x};
    float reach = 170 + 72 * k.grip;
    V c0 = o, ct = r(dir(k.minute).x * 110, dir(k.minute).y * 110);
    V tip = r(u.x * reach, u.y * reach), mid = ct - nn * (k.bend * 30);
    curve(c0 + V{7, 10}, mid + V{7, 10}, tip + V{7, 10}, 14, rgb(0xd8c8b0));
    curve(c0, mid, tip, 19, INK);
    curve(c0, mid, tip, 13, RED);
    V tu = tip - mid;
    tu = tu * (1 / max(1.f, len(tu)));
    V tn{-tu.y, tu.x};
    auto head = [&] {
        V q0 = tip + tu * 42, q1 = tip + tn * 30, q2 = tip - tn * 30;
        s_poly({S(q0.x, q0.y), S(q1.x, q1.y), S(q2.x, q2.y)}, INK);
        V p0 = tip + tu * 33, p1 = tip + tn * 19 + tu * 4, p2 = tip - tn * 19 + tu * 4;
        s_poly({S(p0.x, p0.y), S(p1.x, p1.y), S(p2.x, p2.y)}, RED);
    };
    head();
    if (k.grip > .9f && k.teeth > .5f)  // the way it is pushing: strokes behind it
        for (int i = 0; i < 3; i++) {
            float ph = std::fmod(t * 2.2f + i / 3.f, 1.f), rad = 196.f + i * 26;
            float a0 = k.minute - 24 + 8 * ph, a1 = a0 + 9;
            V p0 = r(dir(a0).x * rad, dir(a0).y * rad), p1 = r(dir(a1).x * rad, dir(a1).y * rad);
            seg(p0, p1, 3, 7, CREAM, 0, std::sin(ph * PI));
        }
    d(o, 19, BRASS, 4);
    // arms: rubber hoses from the sides to the hand, then to the bells once it has rung
    for (float s : {-1.f, 1.f}) {
        V sh = r(s * 222, 34);
        // the pinned place on the hand, in the frame the gloves stayed in
        V hq = still(u.x * (s < 0 ? 112.f : 180.f), u.y * (s < 0 ? 112.f : 180.f));
        V g = hq, el = r(s * 318, -30);
        el = mix(el, s < 0 ? r(-335, -190) : r(205, -385), k.grip);
        if (k.grip < 1) {  // slipped off: the arms fly wide
            float flail = std::sin(t * 23 + s) * 36 * k.ring;
            V wide = r(s * 335, -90 + flail);
            g = mix(wide, hq, k.grip);
        }
        if (k.hush > 0) {
            g = mix(g, r(s * 176, -262), k.hush);
            el = mix(el, r(s * 310, -110), k.hush);
        }
        if (k.nap > 0) {
            g = mix(g, r(s * 62, 190), k.nap);
            el = mix(el, r(s * 290, 150), k.nap);
        }
        curve(sh, el, g, 14, rgb(0x57406e), 5);
        d(sh, 24, BRASS, 4);
        V along = g - el;
        along = along * (1 / max(1.f, len(along)));
        if (k.tuck > 0) continue;  // the hands are on the blanket, drawn over it
        if (k.grip > .9f && k.hush < .1f) glove(g, u, s);
        else glove(g, V{-along.y, along.x}, 1);
    }
    if (k.grip > .9f) head();  // over the arm that passes it
    if (k.sweat > 0)
        for (int i = 0; i < 5; i++) {
            float ph = std::fmod(t * 1.6f + i * .37f, 1.f), s = i & 1 ? 1.f : -1.f;
            V p = r(s * (200 + 110 * ph), -110 + 30 * i - 60 * ph + 170 * ph * ph);
            float a = k.sweat * (1 - ph);
            s_limb(S(p.x, p.y), S(p.x - s * 16, p.y - 20), 13 * Z, 2 * Z, rgb(0xaee4ff), a);
        }
    if (k.tuck > 0) {  // a corner of the quilt pulled up over its feet
        float q = k.tuck, y = 1478 - 141 * q + std::sin(t * 2.0f) * 7 * q;
        auto at = [&](float x, float dy) { return V{base.x + x, y + dy * q}; };  // its folds open as it rises
        auto sc = [&](float x, float dy) { return S(at(x, dy).x, at(x, dy).y); };
        s_poly({S(base.x - 262, 1482), sc(-236, 62), sc(-170, 8), sc(-60, 20), sc(50, -10), sc(170, 16), sc(240, 58),
                S(base.x + 266, 1480), S(base.x + 170, 1466), S(base.x + 60, 1496), S(base.x - 80, 1468), S(base.x - 180, 1498)},
               rgb(0x2f8f88), 1, 12 * Z);
        curve(at(-236, 62), at(-180, -8), at(-60, 20), 13, CREAM, 3);
        curve(at(-60, 20), at(50, -34), at(170, 16), 13, CREAM, 3);
        curve(at(170, 16), at(226, 26), at(240, 58), 13, CREAM, 3);
        if (q > .6f)
            for (int i = 0; i < 4; i++) box(base.x - 180 + i * 108, y + 52 + (i & 1) * 30, base.x - 130 + i * 108, y + 94 + (i & 1) * 30, 14, rgb(0xf4d9a8), .7f * smooth(.6f, 1, q));
        for (float side : {-1.f, 1.f}) glove(at(side * 92, 16), {1, 0}, side);  // the two that pull it up
    }
}

static void table() {
    box(360, 1428, 1140, 1488, 16, rgb(0x9b5a3c), 1, 8);
    box(400, 1486, 1140, 1990, 8, rgb(0x6e3c30), 1, 4);
    box(450, 1542, 1060, 1712, 18, rgb(0x7f4636), 1, 7);
    disc(750, 1626, 22, BRASS, 1, 5);
}

// ---- the film ---------------------------------------------------------------------------------------------------

// One jerk of the minute hand: how far it has gone, from 0 to 1, with a kick past the end.
static float jerk(float t, float at) { float x = t - at; return x < 0 ? 0 : 1 - std::exp(-x * 14) * std::cos(x * 19); }

static Clock act(float t) {
    Clock k;
    float strain = t < SLIP ? .35f + .65f * smooth(0, SLIP, t) : 0;
    k.minute = -34 + 8 * jerk(t, J0) + 7 * jerk(t, J1) + 6 * jerk(t, J2) + 6 * jerk(t, J3) + std::sin(t * 31) * 1.3f * strain;
    k.bend = .3f + .5f * strain;
    k.sweat = strain;
    k.r.rot = std::sin(t * 29) * .014f * strain;
    k.look = {668, 1000};
    k.lids = .1f;
    // he glances over at her
    if (window_of(t, 2.3f, 4.0f) > .5f) k.look = {200, 1020}, k.brow = .5f, k.lids = .25f;
    if (t < J1) {  // the wrestle: the hand surges, and he hauls it back, his whole body with it
        float g = std::sin(t * 7.5f) * (1 - smooth(J1 - .5f, J1, t));
        k.minute += 6 * g;
        k.r.rot += .085f * g;
        k.r.at.x += 22 * g;
        k.r.at.y -= 26 * max(0.f, g);
    }
    float z = t - J0;  // before a word is out, the hand drags him after it
    if (z > 0 && z < 1.1f) {
        float up = std::sin(clamp01(z / .8f) * PI);
        k.r.at.y -= 80 * up;
        k.r.at.x += 46 * up;
        k.r.rot += .24f * up;
        k.lids = 0;
    }
    float a = t - J1;  // the next lifts him off his feet
    if (a > 0 && a < 1.3f) {
        float up = std::sin(clamp01(a / .75f) * PI);
        k.r.at.y -= 115 * up;
        k.r.rot += .2f * up;
        k.look = {700, 900}, k.lids = 0;
    }
    float b = t - J2;  // the second swings him round, feet in the air
    if (b > 0 && b < 1.7f) {
        float sw = smooth(0, .35f, b) * (1 - smooth(1.0f, 1.55f, b));
        k.r.rot -= .72f * sw;
        k.r.at.y -= 70 * sw;
        k.r.at.x += 20 * sw;
        k.lids = 0;
    }
    float c = t - J3;  // the third stretches his arms long
    if (c > 0 && t < SLIP) {
        float st = smooth(0, .3f, c);
        k.shift = {-118 * st, 74 * st};
        k.r.rot -= .12f * st;
        k.bend = 1.2f;
        k.lids = .55f * smooth(9.6f, 10.4f, t);
        k.sweat = 1;
    }
    if (t >= SLIP) {
        float w = t - SLIP;
        k.minute = -7 + 7 * jerk(t, SLIP) + 0;
        k.bend = .1f * std::exp(-w * 8);
        k.grip = 1 - ease_out(w / .18f);
        k.teeth = 0, k.sweat = 0;
        k.ring = window_of(t, SLIP + .06f, QUIET, .05f, .1f);
        k.mouth = .9f * k.ring;
        k.lids = 0, k.brow = 1;
        k.r.at.y -= k.ring * std::fabs(std::sin(t * 17)) * 46;
        k.r.rot = k.ring * std::sin(t * 41) * .085f;
        k.look = {668, 700};
        k.shift = V{-118, 74} * (1 - ease_out(w / .25f));
    }
    if (t >= QUIET) {
        k.hush = smooth(QUIET, QUIET + .25f, t) * (1 - smooth(BACK + .5f, BACK + 1.0f, t));
        k.mouth = 0, k.brow = .8f, k.lids = .12f;
        k.look = {300, 1020};
        k.grip = 0;
        k.r.at.y += 10;
    }
    if (t >= LOOKCAL + .5f) k.look = CAL, k.brow = .2f;
    if (t >= BACK + .5f) {
        float sag = smooth(BACK + .5f, BACK + 1.1f, t);
        k.droop = sag, k.brow = .7f, k.lids = .15f + .3f * sag;
    }
    if (t >= NAP) {
        float n = smooth(NAP, NAP + .9f, t);
        k.nap = smooth(BACK + 1.0f, NAP + .5f, t);
        k.lids = mix(.45f, 1.f, n);
        k.brow = .35f;
        k.tuck = ease_out((t - NAP - .7f) / .8f);
        k.r.rot = .085f * n + std::sin(t * 2.0f + 1) * .018f * n;
        k.r.at.y += 14 * n - std::sin(t * 2.0f + 1) * 7 * n;
        // it goes on past seven and nobody minds
        k.minute = 6 * std::floor(max(0.f, t - NAP) / 1.1f);
    } else if (t >= BACK + 1.0f) k.nap = smooth(BACK + 1.0f, NAP + .5f, t);
    return k;
}

static Sleep girl_at(float t) {
    Sleep s;
    if (t > J2 && t < J2 + .8f) s.smile = .9f;
    s.open = smooth(EYE, EYE + .3f, t) * (1 - smooth(BACK + .9f, BACK + 1.2f, t));
    if (t > SLIP && t < EYE) s.smile = -.5f;
    else if (t >= EYE && t < BACK) s.smile = -.15f;
    else if (t >= BACK) s.smile = 1;
    s.look = t > POINT + .2f && t < LOOKCAL + 1.2f ? CAL : V{668, 1200};
    s.point = smooth(POINT, POINT + .45f, t) * (1 - smooth(BACK + .3f, BACK + .8f, t));
    return s;
}

static void camera(float t) {
    CX = 540, CY = 915, Z = 1.07f;
    // open close on the clock, and drift out to the room as he glances at her
    float near = 1 - smooth(1.9f, 3.0f, t);
    Z += .11f * near, CY -= 12 * near, CX += 90 * near;
    if (t > J3) {
        float k = smooth(J3, SLIP, t) * (1 - smooth(QUIET - .1f, QUIET + .5f, t));
        Z += .1f * k, CY += 30 * k, CX += 50 * k;
    }
    float cal = smooth(LOOKCAL, LOOKCAL + .55f, t) * (1 - smooth(BACK - .1f, BACK + .6f, t));
    Z = mix(Z, 2.3f + .08f * smooth(LOOKCAL, BACK, t), cal), CX = mix(CX, 790.f, cal), CY = mix(CY, 700.f, cal);
    if (t > NAP) {
        float k = smooth(NAP, NAP + 1.6f, t);
        Z = mix(Z, 1.03f + .04f * smooth(19, 26, t), k), CY = mix(CY, 785.f, k);
    }
    if (t > SLIP && t < QUIET) {
        float q = std::exp(-(t - SLIP) * 1.6f) * 22 + 4;
        CX += std::sin(t * 71) * q, CY += std::sin(t * 89) * q;
    }
}

static void frame(float t) {
    camera(t);
    Clock k = act(t);
    Sleep s = girl_at(t);
    room(t);
    {  // drawn about its own middle at a size and a place of its own
        float kx = CX, ky = CY, kz = Z;
        Z *= CALS, CX = 745 + (kx - CAL.x) / CALS, CY = 690 + (ky - CAL.y) / CALS;
        calendar(t);
        box(578, 550, 914, 852, 14, rgb(0x241a48), .42f * (1 - smooth(POINT, LOOKCAL + .3f, t)));
        CX = kx, CY = ky, Z = kz;
    }
    girl(t, s);
    quilt(t);
    table();
    if (k.ring > 0) {  // the din, in rings from the bells
        for (float side : {-1.f, 1.f})
            for (int i = 0; i < 4; i++) {
                float ph = std::fmod((t - SLIP) * 2.4f + i * .25f, 1.f);
                V c{k.r.at.x + side * 190, k.r.at.y - 250};
                float rad = 100 + 300 * ph, mid = side < 0 ? PI + .55f : -.55f;
                for (float a = mid - .6f; a < mid + .6f; a += 9 / rad)
                    disc(c.x + std::cos(a) * rad, c.y + std::sin(a) * rad, 9 * (1 - ph) + 2, CREAM, k.ring * (1 - ph));
            }
    }
    clockman(t, k);
    pointing(t, s.point);
    sunbeam(t);
    if (t > NAP + 1) {
        // their sleep, hers and then his, and the smallest of rings on each of his snores
        for (int i = 0; i < 3; i++) {
            float ph = std::fmod((t - NAP) * .42f + i / 3.f, 1.f);
            float sz = 14 + 22 * ph;
            word("Z", {250 - 90 * ph + std::sin(ph * 8) * 16, 900 - 230 * ph}, sz, sz * 1.25f, 4 + 3 * ph, CREAM, std::sin(ph * PI));
        }
        float ph = std::fmod(t - NAP, PI);
        if (ph < .7f)
            for (int i = 0; i < 3; i++) {
                float a = -PI / 2 + (i - 1) * .5f, r0 = 40 + 90 * ph;
                V c{k.r.at.x + 20, k.r.at.y - 330};
                seg(c + V{std::cos(a) * r0, std::sin(a) * r0}, c + V{std::cos(a) * (r0 + 34), std::sin(a) * (r0 + 34)}, 6, 3, CREAM, 0, 1 - ph / .7f);
            }
    }
    if (t > SLIP && t < QUIET + .1f) {  // lettered on the screen itself, so that the calendar stays in view
        CX = 540, CY = 960, Z = 1;
        float p = pop(t, SLIP + .03f);
        V at{515 + std::sin(t * 60) * 8, 390 + std::sin(t * 47) * 7};
        word("RING!", at + V{0, 7}, 100 * p, 190 * p, 29 * p, INK);
        word("RING!", at, 100 * p, 190 * p, 19 * p, CREAM);
    }
}

int main(int, char **argv) {
    int number = std::atoi(argv[1]);
    T = number / 30.f;
    frame(T);
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .34f * (vx * vx + vy * vy);
            float g = (hash(x + number * 13.f, y) - .5f) * .015f;
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v + g) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
