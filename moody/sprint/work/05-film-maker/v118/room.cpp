// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V118, "The plant that leaned the wrong way": our own flat print painter. Usage: room FRAME, writes one 1080x1920 RGB
// frame at 30 fps.
//
// The story rests on one rule, held by `plant`: the stem's lean always aims at the armchair (`SEAT_HEAD`), never merely
// away from the window, so that the viewer can read what it wants before anybody says. The armchair and the accordion
// are in every frame of the room. The pot turns in depth: `side` runs from -1 (toward the window) to 1 (toward the
// chair), and the mark painted on the pot travels round with it.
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
static V unit(float a) { return {std::cos(a), std::sin(a)}; }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float hash(float x, float y = 0) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }
static std::vector<C> img(W * H);

static float T = 0, CX = 540, CY = 960, Z = 1;
static V S(V p) { return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }
static const C INK{.13f, .12f, .2f};



// Fills a polygon given in screen pixels.
template <class P> static void raw(const std::vector<V> &v, P paint, float a) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(0, int(lo.x - 2)), x1 = min(W - 1, int(hi.x + 2));
    int y0 = max(0, int(lo.y - 2)), y1 = min(H - 1, int(hi.y + 2));
    std::vector<float> cut;
    // scanline coverage, four samples high, so that wide shapes cost their area and not their corners
    std::vector<float> cover(x1 >= x0 ? x1 - x0 + 1 : 0);
    for (int y = y0; y <= y1; y++) {
        std::fill(cover.begin(), cover.end(), 0.f);
        for (int s = 0; s < 4; s++) {
            float sy = y + (s + .5f) / 4;
            cut.clear();
            for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++)
                if ((v[i].y <= sy) != (v[j].y <= sy)) cut.push_back(v[i].x + (sy - v[i].y) / (v[j].y - v[i].y) * (v[j].x - v[i].x));
            std::sort(cut.begin(), cut.end());
            for (size_t k = 0; k + 1 < cut.size(); k += 2) {
                int from = max(x0, int(std::floor(cut[k]))), to = min(x1, int(std::floor(cut[k + 1])));
                for (int x = from; x <= to; x++) cover[x - x0] += .25f * clamp01(min(cut[k + 1], x + 1.f) - max(cut[k], float(x)));
            }
        }
        for (int x = x0; x <= x1; x++) {
            float cov = cover[x - x0];
            if (cov <= 0) continue;
            C &o = img[y * W + x];
            o = mix(o, paint(V{x + .5f, y + .5f}), min(1.f, cov) * a);
        }
    }
}

// A printed shape: its color, then a carved ink edge `edge` pixels wide.
static void poly(const std::vector<V> &w, C c, float edge = 3, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    raw(v, [=](V) { return c; }, a);
    if (edge <= 0) return;
    float r = edge * min(1.6f, Z) / 2;
    for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
        V d = v[i] - v[j];
        float l = len(d);
        if (l < .5f) continue;
        V n{-d.y / l * r, d.x / l * r}, e = d * (r / l);
        raw({v[j] + n - e, v[i] + n + e, v[i] - n + e, v[j] - n - e}, [](V) { return INK; }, .85f * a);
    }
}
static std::vector<V> ring(V c, float rx, float ry, float rot = 0, int n = 32) {
    std::vector<V> v;
    V u = unit(rot), w{-u.y, u.x};
    for (int i = 0; i < n; i++) { V q = unit(2 * PI * i / n); v.push_back(c + u * (q.x * rx) + w * (q.y * ry)); }
    return v;
}
static void oval(V c, float rx, float ry, C col, float edge = 0, float a = 1, float rot = 0) { poly(ring(c, rx, ry, rot), col, edge, a); }
static std::vector<V> capsule(V a, V b, float ra, float rb) {
    V d = b - a;
    float an = std::atan2(d.y, d.x);
    std::vector<V> v;
    for (int i = 0; i <= 6; i++) v.push_back(b + unit(an - PI / 2 + PI * i / 6) * rb);
    for (int i = 0; i <= 6; i++) v.push_back(a + unit(an + PI / 2 + PI * i / 6) * ra);
    return v;
}
static void line(V a, V b, float ra, float rb, C c, float edge = 0, float al = 1) { poly(capsule(a, b, ra, rb), c, edge, al); }
static void bend(V a, V m, V b, float r, C c) {
    V p = a;
    for (int i = 1; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        line(p, q, r * (1 - .07f * (i - 1)), r * (1 - .07f * i), c);
        p = q;
    }
}
static float ease(float t) { t = clamp01(t); return t * t * (3 - 2 * t); }
static float at(float a, float b) { return ease((T - a) / (b - a)); }
static float pulse(float a, float d) { float u = (T - a) / d; return u < 0 || u > 1 ? 0 : std::sin(u * PI); }

struct K { float t; V p; };
// The value at the present time of a track of keys, eased between them.
static V key(const std::vector<K> &k) {
    if (T <= k[0].t) return k[0].p;
    for (size_t i = 1; i < k.size(); i++)
        if (T < k[i].t) return mix(k[i - 1].p, k[i].p, ease((T - k[i - 1].t) / (k[i].t - k[i - 1].t)));
    return k.back().p;
}

// ---- colors and the plan -----------------------------------------------------------------------------------------

static const C WHITE = rgb(0xffffff), CREAM = rgb(0xf6ecd2), SKIN = rgb(0xe8ae86), HAIR = rgb(0xece8de), WALL = rgb(0x5f8f8a),
               WOOD = rgb(0x8a5434), WOODD = rgb(0x5d3726), CLAY = rgb(0xc9653e), CLAYD = rgb(0xa04a2c), LEAF = rgb(0x4f9a4c),
               LEAFL = rgb(0x86bd55), STEM = rgb(0x3f7040), MUSTARD = rgb(0xd79b2e), TROUSER = rgb(0x6a4f45), CHAIR = rgb(0x7a4a68),
               CHAIRL = rgb(0x935c7e), RED = rgb(0xd23c34);

constexpr float FLOOR = 1600;
static const V SILL_POT{455, 1345};   // the foot of the pot on its stand
static const V SHELF_POT{440, 1088};  // outside, on the shelf under the pane
static const V HOME_POT{545, 1610};   // beside the armchair, at the end
static const V SEAT_HEAD{862, 1085};  // where his head is when he sits and plays

constexpr float OUT_AT = 12.0f, EVENING = 15.6f, PRESS = 20.6f, IN_AT = 24.3f, HOME = 25.6f;

// Night, from 0 to 1: three short days and a long evening.
static float night() {
    float n = key({{0, {0, 0}}, {5.6f, {0, 0}}, {6.6f, {.75f, 0}}, {7.0f, {0, 0}}, {8.0f, {.75f, 0}}, {8.4f, {0, 0}},
                   {9.4f, {.75f, 0}}, {9.9f, {0, 0}}, {EVENING - .6f, {0, 0}}, {EVENING + .8f, {1, 0}}}).x;
    return n;
}

// ---- the plant ---------------------------------------------------------------------------------------------------

// A leaf from its foot `p` toward angle `a`, `l` long. `flat` turns it face on, as a leaf pressed against glass.
static void leaf(V p, float a, float l, float flat) {
    V u = unit(a), w{-u.y, u.x};
    float wide = l * mix(.27f, .36f, flat);
    std::vector<V> v;
    for (int i = 0; i <= 12; i++) { float t = i / 12.f; v.push_back(p + u * (l * t) + w * (wide * std::sin(PI * std::pow(t, .75f)))); }
    for (int i = 11; i >= 1; i--) { float t = i / 12.f; v.push_back(p + u * (l * t) - w * (wide * std::sin(PI * std::pow(t, .75f)))); }
    poly(v, mix(LEAF, LEAFL, flat * .7f + .15f * (a > -PI / 2)), 3.5f);
    line(p, p + u * (l * .82f), 2.6f, 1, mix(LEAFL, CREAM, .35f));
    if (flat > .3f)
        for (int k = 1; k <= 3; k++)
            for (float s : {-1.f, 1.f})
                line(p + u * (l * .2f * k), p + u * (l * (.2f * k + .16f)) + w * (s * wide * .7f), 1.6f, .8f, mix(LEAFL, CREAM, .35f), 0, flat);
}

// The stem and its leaves from the soil at `soil`, aiming at `aim`. `side` is the lean: 1 toward the aim, -1 its mirror.
static void plant(V soil, V aim, float side, float length, int leaves, float s, float flat) {
    static const V PANE[] = {{170, 930}, {175, 790}, {230, 660}, {330, 600}, {450, 615}, {555, 690}, {565, 830}, {470, 760},
                             {290, 770}, {500, 950}};
    static const float FAN[] = {2.9f, 3.5f, 4.0f, 4.6f, 5.0f, 5.6f, .3f, .7f, 3.9f, .9f};
    V c = soil + V{0, -length * .72f * s};
    V d = aim - c;
    d = d * (1 / len(d));
    d = {d.x * side, d.y};
    float droop = std::sin(T * 1.9f) * 5 * s;
    V tip = c + d * (length * .55f * s) + V{0, droop};
    auto along = [&](float t) { return mix(mix(soil, c, t), mix(c, tip, t), t); };
    V p = soil;
    for (int i = 1; i <= 16; i++) {
        V q = along(i / 16.f);
        line(p, q, (15 - i * .6f) * s, (14.4f - i * .6f) * s, STEM, 2.5f);
        p = q;
    }
    for (int i = 0; i < leaves; i++) {
        float t = .28f + .72f * (leaves > 1 ? i / float(leaves - 1) : 1);
        V q = along(t), tg = along(min(1.f, t + .04f)) - along(t - .04f);
        float a = std::atan2(tg.y, tg.x);
        float out = (i % 2 ? 1.f : -1.f) * (i == leaves - 1 ? .06f : .95f);
        float flutter = std::sin(T * 2.6f + i * 1.7f) * .07f;
        float big = (118 + (i % 3) * 22) * s * (i == leaves - 1 ? 1.05f : 1);
        float way = a + out + flutter;
        if (flat <= 0) { leaf(q, way, big, 0); continue; }
        float fan = std::remainder(FAN[i % 10] - way, 2 * PI) + way;
        V to = PANE[i % 10] - unit(FAN[i % 10]) * 55;
        V foot = mix(q, to, flat);
        bend(q, mix(q, foot, .5f) + V{0, -40 * flat}, foot, 4 * s, STEM);
        float size = mix(big, 138, flat);
        V heart = foot + unit(mix(way, fan, flat)) * (size * .45f);
        for (int k = 1; k <= 3; k++)  // the glass clouds round it
            oval(heart, size * (.5f + .05f * k), size * (.3f + .05f * k), WHITE, 0, .06f * flat, mix(way, fan, flat));
        leaf(foot, mix(way, fan, flat), size, flat);
    }
}

// A terracotta pot standing at `foot`, `s` its size, its painted mark turned by `side`.
static void pot(V foot, float s, float side) {
    auto P = [&](float x, float y) { return foot + V{x * s, y * s}; };
    poly({P(-78, -150), P(78, -150), P(58, 0), P(-58, 0)}, CLAY, 4);
    poly({P(-78, -150), P(-40, -150), P(-30, 0), P(-58, 0)}, CLAYD, 0);
    poly({P(-94, -178), P(94, -178), P(90, -142), P(-90, -142)}, CLAY, 4);
    oval(P(0, -176), 80 * s, 13 * s, WOODD, 2.5f);
    float x = -std::sin(side * 1.2f) * 46;
    oval(P(x, -82), 20 * s * (1 - std::fabs(x) / 130), 24 * s, CREAM, 2.5f);
    oval(P(x, -82), 8 * s * (1 - std::fabs(x) / 130), 9 * s, RED);
}

// ---- him ---------------------------------------------------------------------------------------------------------

static void hand(V p, float an, float r) {
    V u = unit(an), w{-u.y, u.x};
    if (w.y > 0) w = w * -1;
    line(p, p + u * (r * .35f) + w * (r * 1.05f), r * .34f, r * .26f, SKIN, 2.5f);
    oval(p + u * (r * .5f), r * .95f, r * .7f, SKIN, 2.5f, 1, an);
    for (int i = -1; i <= 1; i += 2) line(p + u * (r * .7f) + w * (i * r * .22f), p + u * (r * 1.3f) + w * (i * r * .22f), 1.3f, 1.3f, INK, 0, .6f);
}

// An arm in a cardigan sleeve from shoulder `s` to the hand at `to`, the elbow bulging toward `side`.
static void arm(V s, V to, float side) {
    constexpr float a = 130;
    V d = to - s;
    float l = max(1.f, len(d));
    if (l > 2 * a - 4) to = s + d * ((2 * a - 4) / l), d = to - s, l = 2 * a - 4;
    V n{-d.y / l, d.x / l};
    float out = max(-1.f, min(1.f, 4 * dot(n, V{side * .8f, .6f})));
    V e = s + d * .5f + n * (out * std::sqrt(max(0.f, a * a - l * l / 4)));
    V f = to - e;
    float an = std::atan2(f.y, f.x);
    line(s, e, 36, 29, MUSTARD, 3.5f);
    line(e, to - unit(an) * 14, 29, 22, MUSTARD, 3.5f);
    line(to - unit(an) * 24, to - unit(an) * 12, 24, 23, mix(MUSTARD, WOODD, .35f), 2.5f);
    hand(to, an, 27);
}

struct Face { float turn = 0, tilt = 0, shut = 0, brow = 0, mouth = .3f, glad = 0; V look{.6f, 0}; };

static void head(V c, float r, const Face &f) {
    V u = unit(f.tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    float t = f.turn;
    for (float s : {-1.f, 1.f}) {  // white tufts over the ears
        std::vector<V> tuft;
        for (int i = 0; i <= 8; i++) { float a = -.9f + 2.0f * i / 8, k = i % 2 ? 1.5f : 1.2f; tuft.push_back(P(s * std::cos(a) * k - t * .3f, std::sin(a) * k * .9f)); }
        tuft.push_back(P(s * .7f, .4f)), tuft.push_back(P(s * .7f, -.5f));
        poly(tuft, HAIR, 3);
    }
    oval(P(0, 0), r, r * 1.1f, SKIN, 3.5f, 1, f.tilt);
    for (float s : {-1.f, 1.f}) oval(P(s * 1.0f - t * .2f, .12f), r * .17f, r * .25f, SKIN, 2.5f);
    oval(P(-.3f + t * .3f, -.82f), r * .28f, r * .11f, WHITE, 0, .35f, -.3f);
    bool blink = std::fmod(T + .4f, 3.1f) < .12f;
    for (float s : {-1.f, 1.f}) {
        V e = P(s * .38f + t, -.06f);
        if (f.shut > .5f || blink) bend(e - u * (.17f * r), e + w * ((f.glad > .5f ? -.14f : .1f) * r), e + u * (.17f * r), r * .055f, INK);
        else {
            oval(e, r * .17f, r * .19f, WHITE, 2);
            oval(e + f.look * (r * .07f), r * .095f, r * .1f, INK);
            oval(e + f.look * (r * .07f) + V{-r * .03f, -r * .04f}, r * .03f, r * .03f, WHITE);
        }
        auto g = ring(e, r * .3f, r * .29f);  // round glasses
        for (size_t i = 0, j = g.size() - 1; i < g.size(); j = i++) line(g[j], g[i], r * .033f, r * .033f, WOODD);
        V b = P(s * .4f + t, -.5f);
        line(b - u * (.2f * r) + w * (s * f.brow * r), b + u * (.2f * r) - w * (s * f.brow * r), r * .1f, r * .075f, HAIR, 2);
    }
    bend(P(t - .09f, -.06f), P(t, -.15f), P(t + .09f, -.06f), r * .03f, WOODD);
    if (f.mouth < 0) bend(P(t - .2f, .78f), P(t, .62f), P(t + .2f, .78f), r * .06f, INK);
    else oval(P(t, .68f), r * .2f, r * (.04f + .12f * f.mouth), rgb(0x7a2a2e), 2.5f);
    oval(P(t * 1.25f, .24f), r * .2f, r * .23f, mix(SKIN, RED, .16f), 3);
    for (float s : {-1.f, 1.f}) {  // the moustache
        V m = P(t * 1.2f + s * .05f, .46f);
        bend(m, m + u * (s * .42f * r) - w * (.04f * r), m + u * (s * .66f * r) + w * ((.24f - .28f * f.glad) * r), r * .14f, HAIR);
    }
}

// The cardigan from the neck `n` down `h`, leaning by `lean` at the waist.
static void cardigan(V n, float h, float lean) {
    V b = n + V{-lean, h};
    std::vector<V> v{n + V{-52, -4}, n + V{-112, 34}, b + V{-102, 0}, b + V{102, 0}, n + V{112, 34}, n + V{52, -4}};
    poly(v, MUSTARD, 4);
    poly({n + V{-34, -6}, n + V{34, -6}, mix(n, b, .42f)}, CREAM, 3);
    line(mix(n, b, .42f), b, 3, 3, INK);
    for (int i = 0; i < 3; i++) oval(mix(n, b, .55f + i * .16f) + V{14, 0}, 8, 8, WOODD);
    for (float s : {-1.f, 1.f}) bend(n + V{s * 66, h * .68f}, n + V{s * 46, h * .72f}, n + V{s * 24, h * .7f}, 3, WOODD);
}

// Standing, his feet on the floor at `x`; `hands` are places in the room.
static void standing(float x, const Face &f, V left, V right, float walk, float stoop) {
    V hip{x, 1340 + stoop * .4f - std::fabs(std::sin(walk)) * 14};
    for (float s : {-1.f, 1.f}) {
        float step = walk == 0 ? 0 : std::sin(walk + (s > 0 ? PI : 0));
        V foot{x + s * 46 + step * 46, FLOOR - 14 - max(0.f, step) * 34};
        line(hip + V{s * 36, -10}, foot, 44, 30, TROUSER, 3.5f);
        oval(foot + V{s * 14, 8}, 46, 21, WOODD, 3);
    }
    V neck{x + stoop * .7f, 1010 + stoop + std::sin(T * 2) * 3 - std::fabs(std::sin(walk)) * 14};
    cardigan(neck, hip.y - neck.y + 20, neck.x - hip.x);
    head(neck + V{stoop * .3f, -90}, 82, f);
    arm(neck + V{-88, 46}, left, -1);
    arm(neck + V{88, 46}, right, 1);
}

// ---- the accordion and the armchair ------------------------------------------------------------------------------

// The accordion centered at `c`, its bellows open by `open`, 0 to 1.
static void accordion(V c, float open, float tilt) {
    float half = 34 + 56 * open;
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * x + w * y; };
    for (int i = 0; i < 8; i++) {
        float a = -half + i * half / 4, b = a + half / 4;
        poly({P(a, -72), P((a + b) / 2, -60), P(b, -72), P(b, 72), P((a + b) / 2, 60), P(a, 72)}, i % 2 ? rgb(0x4a2030) : rgb(0x6d2f42), 2.5f);
    }
    for (float s : {-1.f, 1.f}) {
        poly({P(s * half, -86), P(s * (half + 56), -80), P(s * (half + 56), 80), P(s * half, 86)}, RED, 4);
        line(P(s * (half + 12), -70), P(s * (half + 12), 70), 4, 4, CREAM);
    }
    for (int i = 0; i < 7; i++) poly({P(half + 24, -68 + i * 20), P(half + 52, -68 + i * 20), P(half + 52, -52 + i * 20), P(half + 24, -52 + i * 20)}, CREAM, 2);
    for (int i = 0; i < 5; i++) oval(P(-half - 30, -50 + i * 25), 6, 6, CREAM, 1.5f);
}

static void chair_back() {
    poly({{700, 1150}, {726, 1066}, {790, 1032}, {930, 1032}, {996, 1066}, {1022, 1150}, {1016, 1480}, {706, 1480}}, CHAIR, 4.5f);
    bend({752, 1090}, {860, 1050}, {970, 1090}, 5, CHAIRL);
    for (int i = 0; i < 3; i++) oval({800.f + i * 62, 1180}, 8, 8, rgb(0x55304a), 2);
}
static void chair_front() {
    poly({{690, 1400}, {1034, 1400}, {1034, 1550}, {690, 1550}}, CHAIR, 4.5f);
    line({692, 1400}, {1032, 1400}, 30, 30, CHAIRL, 4);
    for (float x : {684.f, 1040.f}) {
        poly({{x - 42, 1330}, {x + 42, 1330}, {x + 36, 1550}, {x - 36, 1550}}, CHAIR, 4);
        line({x - 26, 1326}, {x + 26, 1326}, 34, 34, CHAIRL, 4);
    }
    for (float x : {700.f, 1020.f}) line({x, 1550}, {x, FLOOR}, 17, 11, WOODD, 3);
}

// Sat in the armchair, the accordion on his knees.
static void seated(const Face &f, float open, float sway) {
    V neck{862 + sway, 1175 + std::sin(T * 2) * 2};
    cardigan(neck, 215, sway);
    for (float s : {-1.f, 1.f}) {
        V knee{862 + s * 92, 1420}, foot{862 + s * 96, FLOOR - 14};
        line({862 + s * 40, 1390}, knee, 50, 46, TROUSER, 3.5f);
        line(knee, foot, 40, 30, TROUSER, 3.5f);
        oval(foot + V{s * 14, 8}, 46, 21, WOODD, 3);
    }
    head(neck + V{sway * .5f, -90}, 82, f);
    V c = neck + V{0, 150};
    float tilt = sway * .004f;
    float half = 34 + 56 * open;
    arm(neck + V{-88, 46}, c + V{-half - 44, 6}, -1);
    accordion(c, open, tilt);
    arm(neck + V{88, 46}, c + V{half + 52, 12}, 1);
}

// A note that left the accordion at `t0` and did not come out right.
static void note(float t0, int i) {
    float u = (T - t0) / 1.7f;
    if (u < 0 || u > 1) return;
    V p{800 - 250 * u + std::sin(u * 9 + i * 2) * 40, 1190 - 340 * u + std::sin(u * 17 + i) * 26};
    C c = i % 3 == 0 ? RED : i % 3 == 1 ? CREAM : MUSTARD;
    float a = 1 - smooth(.7f, 1, u), tilt = std::sin(u * 11 + i) * .5f;
    V top = p + unit(tilt - PI / 2) * 56;
    oval(p, 18, 13, c, 2.5f, a, tilt - .4f);
    line(p + unit(tilt) * 16, top + unit(tilt) * 16, 4, 4, c, 1.5f, a);
    bend(top + unit(tilt) * 16, top + V{44, 6}, top + V{30, 34}, 6, mix(c, INK, .1f));
}

// ---- the room ----------------------------------------------------------------------------------------------------

constexpr float WX0 = 80, WX1 = 640, WY0 = 540, WY1 = 1150;

static void outside() {
    float n = night();
    poly({{WX0, WY0}, {WX1, WY0}, {WX1, WY1}, {WX0, WY1}}, mix(rgb(0x9fd3e6), rgb(0x2c2f66), n), 0);
    oval(mix(V{190, 650}, V{190, 760}, n), 52, 52, mix(rgb(0xfff0a8), rgb(0xf4f0e0), n));
    if (n > .5f) {
        oval({212, 744}, 44, 44, mix(rgb(0x9fd3e6), rgb(0x2c2f66), n));
        for (int i = 0; i < 24; i++) oval({WX0 + 30 + hash(float(i), 1) * 500, WY0 + 20 + hash(float(i), 2) * 300}, 3.5f, 3.5f, CREAM, 0, (n - .5f) * (1.4f + std::sin(T * 4 + i) * .6f));
    }
    for (int i = 0; i < 2; i++) {
        float x = WX0 + 120 + std::fmod(T * 16 + i * 290.f, 380.f), y = 640 + i * 90.f;
        C c = mix(CREAM, rgb(0x55598c), n);
        for (int k = 0; k < 3; k++) oval({x + k * 34, y - (k == 1) * 18.f}, 34, 24, c);
    }
    for (int i = 0; i < 6; i++) oval({WX0 + 50 + i * 96.f, 1040 + hash(float(i), 5) * 40}, 72, 86, mix(mix(rgb(0x6fae6a), rgb(0x8cbf6e), i % 2), rgb(0x1f3050), n * .8f), 3);
    poly({{WX0, 1080}, {WX1, 1080}, {WX1, WY1}, {WX0, WY1}}, mix(rgb(0x4f8a50), rgb(0x1b2a44), n * .8f), 0);
}

static std::vector<C> beyond;  // the frame as it is when only what is beyond the glass has been drawn over the wall

static void wall() {
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) img[y * W + x] = {0, 0, 0};
    poly({{-400, -400}, {1500, -400}, {1500, FLOOR - 70}, {-400, FLOOR - 70}}, WALL, 0);
    for (int i = -3; i < 14; i++) {  // papered wall
        line({i * 120.f + 20, -200}, {i * 120.f + 20, FLOOR - 70}, 5, 5, mix(WALL, CREAM, .09f));
        for (int k = 0; k < 12; k++) oval({i * 120.f + 80, k * 160.f + (i & 1) * 80.f}, 9, 9, mix(WALL, CREAM, .13f));
    }
    poly({{-400, FLOOR - 70}, {1500, FLOOR - 70}, {1500, 2300}, {-400, 2300}}, rgb(0xa8764c), 0);
    line({-400, FLOOR - 70}, {1500, FLOOR - 70}, 14, 14, WOODD, 3);
    for (int i = 0; i < 8; i++) line({-400, FLOOR + i * i * 9.f + i * 30}, {1500, FLOOR + i * i * 9.f + i * 30}, 2.5f, 2.5f, WOODD);
    oval({860, 1650}, 330, 90, rgb(0x8c3f4a), 4);
    oval({860, 1650}, 250, 64, rgb(0xb8565a), 0);
    // a little picture, hung crooked
    poly({{770, 660}, {950, 676}, {934, 856}, {754, 840}}, CREAM, 5);
    oval({850, 760}, 46, 58, rgb(0x6fa0a8), 2.5f);
}

static void window_frame() {
    C f = rgb(0xf0e3c2);
    for (float x : {WX0, (WX0 + WX1) / 2, WX1}) line({x, WY0}, {x, WY1}, x == (WX0 + WX1) / 2 ? 8 : 20, x == (WX0 + WX1) / 2 ? 8 : 20, f, 4);
    for (float y : {WY0, WY1}) line({WX0, y}, {WX1, y}, 20, 20, f, 4);
    poly({{WX0 - 40, WY1 + 10}, {WX1 + 40, WY1 + 10}, {WX1 + 24, WY1 + 52}, {WX0 - 24, WY1 + 52}}, f, 4);
    for (float s : {0.f, 1.f}) {  // curtains, breathing
        float x = s ? WX1 + 34 : WX0 - 34, d = s ? -1.f : 1.f, b = std::sin(T * 1.3f + s * 2) * 9;
        poly({{x - d * 46, WY0 - 44}, {x + d * 46, WY0 - 44}, {x + d * (26 + b), 840}, {x + d * (6 + b * .4f), 960}, {x + d * (40 + b), 1200}, {x - d * 46, 1200}}, rgb(0xc9584a), 3.5f);
    }
    line({WX0 - 90, WY0 - 50}, {WX1 + 90, WY0 - 50}, 9, 9, WOODD, 3);
}

static void stand() {
    for (float s : {-1.f, 1.f}) line({455 + s * 60, 1372}, {455 + s * 96, FLOOR}, 14, 10, WOODD, 3);
    poly({{340, 1345}, {570, 1345}, {560, 1378}, {350, 1378}}, WOOD, 4);
    line({390, 1490}, {520, 1490}, 9, 9, WOODD, 3);
}

static void lamp() {
    line({1066, 930}, {1066, FLOOR}, 8, 8, WOODD, 3);
    float n = night();
    if (n > 0)
        for (int i = 3; i > 0; i--) oval({1050, 930}, 60.f + i * 60, 50.f + i * 55, rgb(0xffcf7a), 0, n * .08f);
    poly({{1008, 880}, {1096, 880}, {1134, 968}, {970, 968}}, mix(rgb(0xd8b98a), rgb(0xffe2a0), n), 4);
}

// ---- the story ---------------------------------------------------------------------------------------------------

struct Where { float side, length; int leaves; };

// The lean and the growth: turned to the window each morning, back at the chair by evening, longer each time.
static Where growth() {
    float side = key({{0, {1, 0}}, {.25f, {1, 0}}, {1.7f, {-1, 0}}, {2.5f, {-1, 0}}, {3.9f, {1, 0}},
                      {5.3f, {1, 0}}, {5.8f, {-1, 0}}, {6.1f, {-1, 0}}, {6.7f, {1, 0}},
                      {7.0f, {1, 0}}, {7.4f, {-1, 0}}, {7.6f, {-1, 0}}, {8.2f, {1, 0}},
                      {8.4f, {1, 0}}, {8.8f, {-1, 0}}, {9.0f, {-1, 0}}, {9.7f, {1, 0}},
                      {OUT_AT, {1, 0}}, {OUT_AT + 1.4f, {.2f, 0}}, {EVENING, {.2f, 0}}, {PRESS, {1, 0}}}).x;
    float length = key({{0, {380, 0}}, {5.8f, {380, 0}}, {6.7f, {430, 0}}, {7.4f, {430, 0}}, {8.2f, {480, 0}},
                        {8.8f, {480, 0}}, {9.7f, {520, 0}}}).x;
    int leaves = T < 6.4f ? 4 : T < 7.9f ? 5 : T < 9.4f ? 6 : 7;
    return {side < 0 ? side * .2f : side, length, leaves};
}

static void frame() {
    V cam = key({{0, {540, 1085}}, {2.0f, {545, 1085}}, {3.6f, {550, 1100}}, {10.5f, {560, 1100}}, {12.5f, {500, 1060}},
                 {EVENING, {560, 1090}}, {18.2f, {620, 1100}}, {PRESS, {540, 1000}}, {23.6f, {540, 990}}, {HOME, {690, 1210}}, {30, {700, 1210}}});
    float zoom = key({{0, {1.21f, 0}}, {2.0f, {1.17f, 0}}, {3.6f, {1.07f, 0}}, {10.5f, {1.09f, 0}}, {12.5f, {1.14f, 0}},
                      {EVENING, {1.04f, 0}}, {18.2f, {1.12f, 0}}, {PRESS, {1.13f, 0}}, {23.6f, {1.2f, 0}}, {HOME, {1.22f, 0}}, {30, {1.3f, 0}}}).x;
    CX = cam.x, CY = cam.y, Z = zoom;
    Where g = growth();
    bool outdoors = T >= OUT_AT + 1.3f && T < IN_AT;
    float press = at(PRESS - .6f, PRESS + 1.6f);

    wall();
    outside();
    if (outdoors) {  // on the shelf beyond the pane
        line({300, SHELF_POT.y + 12}, {590, SHELF_POT.y + 12}, 12, 12, WOOD, 3);
        pot(SHELF_POT, .66f, g.side);
        plant(SHELF_POT + V{0, -112}, SEAT_HEAD, g.side, 520 + 40 * press, 7 + int(press * 3), .86f, press);
        if (press > .2f)  // breath of the glass where the leaves touch it
            for (int i = 0; i < 5; i++) line({420.f + i * 34, 700.f + i * 60}, {470.f + i * 34, 640.f + i * 60}, 5, 2, WHITE, 0, .16f * press);
    }
    beyond = img;
    window_frame();
    lamp();
    stand();
    chair_back();

    Face f;
    if (T < EVENING) {
        float walk = 0, x = 190, stoop = 40;
        V hl{360, 1262}, hr{545, 1262};
        bool holding = false;
        f.look = {.8f, .5f}, f.turn = .2f, f.tilt = .08f, f.mouth = .4f;
        float turning = at(.25f, 1.7f);
        hl = mix(V{372, 1232}, V{356, 1292}, turning), hr = mix(V{512, 1300}, V{546, 1232}, turning);
        if (T >= 1.9f) {  // pleased, he turns his back
            float u = at(1.9f, 2.5f);
            x = key({{1.9f, {190, 0}}, {2.2f, {190, 0}}, {3.6f, {205, 0}}}).x;
            walk = T > 2.2f && T < 3.6f ? T * 9 : 0;
            stoop = 40 * (1 - u);
            hl = mix(hl, V{x - 140, 1270}, u), hr = mix(hr, V{x + 130, 1270}, u);
            f.turn = -.34f * u + .2f * (1 - u), f.look = {-.9f, 0}, f.glad = u, f.shut = u, f.tilt = -.05f;
        }
        if (T >= 4.0f) {  // he looks round and finds it has swung back
            f.turn = .3f, f.look = {.9f, .3f}, f.glad = 0, f.shut = 0, f.brow = -.1f, f.mouth = .8f, f.tilt = .1f;
            x = 205;
            hl = {x - 105, 1250}, hr = {x + 115, 1240};
        }
        // three mornings: in, turn it, out
        for (float m : {5.4f, 7.05f, 8.45f})
            if (T >= m && T < m + .9f) {
                float u = at(m - .1f, m + .2f) - at(m + .55f, m + .9f);
                x = mix(205, 195, u), stoop = 40 * u;
                hl = mix(V{x - 105, 1250}, V{372, 1240}, u), hr = mix(V{x + 120, 1240}, V{530, 1270}, u);
                walk = 0, f.mouth = .1f, f.brow = .1f;
            }
        if (T >= 9.6f) f.brow = -.12f, f.mouth = -1, f.turn = .34f, f.look = {.9f, .1f}, f.tilt = .16f, x = 205, stoop = 0, hl = {x - 120, 1300}, hr = {x + 62, 1100};
        if (T >= 11.2f) {  // decided: he picks it up and takes it out
            float u = at(11.2f, 12.0f);
            x = mix(205, 195, u), stoop = 40 * u, f.brow = .12f, f.mouth = -.5f, f.turn = .2f, f.tilt = .05f, f.look = {.7f, .6f};
            hl = mix(V{x - 120, 1300}, SILL_POT + V{-80, -80}, u), hr = mix(V{x + 62, 1100}, SILL_POT + V{80, -80}, u);
            holding = T >= OUT_AT;
        }
        V carried = SILL_POT;
        if (holding) {
            float u = at(OUT_AT, OUT_AT + 1.3f);
            carried = mix(SILL_POT, SHELF_POT, u) + V{0, -std::sin(u * PI) * 70};
            x = 190, stoop = 40 * (1 - u);
            hl = carried + V{-80, -80}, hr = carried + V{80, -80};
        }
        if (T >= OUT_AT + 1.3f) {  // dusts off his hands
            float u = at(OUT_AT + 1.3f, OUT_AT + 1.8f), c = std::fabs(std::sin((T - OUT_AT) * 11)) * 26;
            x = 190, stoop = 0, f.mouth = .3f, f.brow = 0, f.glad = 1, f.shut = 1, f.turn = .25f;
            hl = mix(SHELF_POT + V{-60, -60}, V{x - 20 - c, 1220}, u), hr = mix(SHELF_POT + V{60, -60}, V{x + 30 + c, 1220}, u);
            if (T >= OUT_AT + 2.6f) {  // and goes across to his chair
                float v = at(OUT_AT + 2.6f, EVENING);
                x = mix(190, 700, v), walk = T * 9, hl = {x - 130, 1280}, hr = {x + 130, 1280}, f.turn = .3f, f.glad = 0, f.shut = 0, f.look = {.8f, 0};
            }
        }
        chair_front();
        accordion({880, 1356}, 0, -.06f);
        standing(x, f, hl, hr, walk, stoop);
        if (!outdoors) {
            V at_pot = holding ? carried : SILL_POT;
            float s = holding ? mix(1, .66f, at(OUT_AT, OUT_AT + 1.3f)) : 1;
            pot(at_pot, s, g.side);
            plant(at_pot + V{0, -176 * s}, SEAT_HEAD, g.side, g.length, g.leaves, mix(1, .86f, 1 - s > 0 ? (1 - s) / .34f : 0), 0);
        }
        if (T < 1.9f || holding || (T >= 5.4f && T < 9.4f && (T < 6.3f || (T > 7.0f && T < 7.95f) || (T > 8.4f && T < 9.35f)))) {  // his hands in front of the pot
            if (T < 1.9f) hand(hl, -.2f, 27), hand(hr, PI + .2f, 27);
            else hand(hl, 0, 27), hand(hr, PI, 27);
        }
    } else {
        // the evening: he plays, badly
        float playing = T < IN_AT - .3f ? 1.f : 0.f;
        float phase = T * 4.1f + std::sin(T * 2.3f) * 1.4f;
        float open = (.5f + .5f * std::sin(phase)) * at(16.2f, 16.8f);
        float sway = std::sin(T * 2.05f) * 16 * playing;
        f.glad = 1, f.shut = std::fmod(T, 2.6f) < 1.9f, f.mouth = .5f + .5f * std::sin(phase * 1.3f), f.tilt = std::sin(T * 2.05f) * .12f, f.turn = -.05f;
        f.brow = -.08f * open, f.look = {-.5f, 0};
        if (T >= PRESS + 1.0f) f.shut = 0, f.glad = 0, f.turn = -.34f, f.look = {-.9f, -.5f}, f.tilt = -.04f, f.mouth = .7f, f.brow = -.12f;
        if (T >= PRESS + 1.0f) open = mix(open, .25f, at(PRESS + 1.0f, PRESS + 1.5f)), sway *= 1 - at(PRESS + 1.0f, PRESS + 1.6f);
        chair_front();
        if (T < IN_AT - .3f) {
            seated(f, open, sway);
            for (int i = 0; i < 12; i++) note(16.5f + i * .42f, i);
        } else if (T < HOME) {  // up, and out for it
            accordion({880, 1356}, 0, -.06f);
            float u = at(IN_AT - .3f, HOME);
            float back = at(IN_AT + .2f, HOME);
            V carried{mix(SHELF_POT.x, HOME_POT.x, back), mix(SHELF_POT.y, HOME_POT.y, ease(back * 1.7f))};  // down off his face first
            float x = T < IN_AT + .2f ? mix(760, 230, at(IN_AT - .3f, IN_AT + .2f)) : mix(230, 400, back);
            f.glad = 1, f.shut = 0, f.mouth = .4f, f.turn = T < IN_AT + .2f ? -.3f : .3f, f.look = {T < IN_AT + .2f ? -.8f : .8f, .3f}, f.brow = 0;
            bool has = T >= IN_AT;
            float rise = 1 - at(IN_AT - .3f, IN_AT + .05f);
            standing(x, f, has ? carried + V{-78, -80} : V{x - 130, 1270}, has ? carried + V{78, -80} : V{x + 130, 1270}, T * 12, 30 * u + 190 * rise);
            if (has) {
                float s = mix(.66f, 1, back);
                pot(carried, s, 1);
                plant(carried + V{0, -176 * s}, SEAT_HEAD + V{0, 40}, 1, 400, 8, mix(.86f, .8f, back), 0);
                hand(carried + V{-80 * s, -80 * s}, 0, 27), hand(carried + V{80 * s, -80 * s}, PI, 27);
            }
        } else {  // beside him
            f.glad = 1, f.shut = 0, f.turn = -.3f, f.look = {-.8f, .2f}, f.tilt = -.1f, f.mouth = .5f, f.brow = -.05f;
            float open2 = .45f + .35f * std::sin((T - HOME) * 2.2f);
            if (std::fmod(T - HOME, 3.2f) > 1.6f) f.shut = 1;
            float sw = std::sin(T * 2.05f) * 10;
            seated(f, open2, sw);
            pot(HOME_POT, 1, 1);
            float nuzzle = at(HOME + .3f, HOME + 1.5f);
            plant(HOME_POT + V{0, -176}, mix(SEAT_HEAD + V{0, 40}, V{760 + sw, 1330}, nuzzle), 1, 370, 8, .78f, 0);
            bend({650, 1230}, {690, 1180}, {730, 1192}, 6, STEM);
            leaf({726, 1192}, mix(-1.1f, .1f, nuzzle) + std::sin(T * 2.05f) * .06f, 100, .2f);
            for (int i = 0; i < 6; i++) note(HOME + .4f + i * .7f, i);
        }
    }
}

// The evening and the night: how much of each light falls on a point of the frame.
static C lit(C c, float x, float y, bool open) {
    float n = night();
    V w{(x - 540) / Z + CX, (y - 960) / Z + CY};
    float sun = 1 - smooth(200, 1150, len(w - V{300, 850}));
    C day = {c.r * mix(.86f, 1.1f, sun), c.g * mix(.82f, 1.07f, sun), c.b * mix(.95f, .98f, sun)};
    float lamp = 1 - smooth(120, 760, len(w - V{960, 1120}));
    float pane = open && w.x > WX0 && w.x < WX1 && w.y > WY0 && w.y < WY1 ? 1.f : 0.f;
    float glow = max(lamp, pane * .7f);
    C dark = {c.r * mix(.42f, 1.08f, glow), c.g * mix(.4f, .95f, glow), c.b * mix(.66f, .82f, glow)};
    return mix(day, dark, n);
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        const C &o = img[i], &b = beyond[i];
        C c = lit(o, x, y, o.r == b.r && o.g == b.g && o.b == b.b);
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .045f + std::sin(x * .021f + std::sin(y * .013f) * 3) * std::sin(y * .017f) * .018f;
        out[3 * i] = (unsigned char)(clamp01(c.r + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(c.g + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(c.b + g) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
