// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V110, "The sea in the mug": our own flat print painter. Usage: sea FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// The fact the film holds: the sea in a hollow thing is the room's own noise, some pitches made louder. So the noises
// of the kitchen are creatures that walk into the mug (`inside`), where the hum and the street swell and the footsteps
// stay small, and in a room with no noise there is nothing to swell.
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

struct K { float t; V p; };
// The value at the present time of a track of keys, eased between them.
static V key(const std::vector<K> &k) {
    if (T <= k[0].t) return k[0].p;
    for (size_t i = 1; i < k.size(); i++)
        if (T < k[i].t) return mix(k[i - 1].p, k[i].p, ease((T - k[i - 1].t) / (k[i].t - k[i - 1].t)));
    return k.back().p;
}

static const C CREAM = rgb(0xf6ecd2), WHITE = rgb(0xffffff), WALL = rgb(0xdca84e), SEA = rgb(0x1f8a8c), SEAD = rgb(0x14586e),
               SKY = rgb(0x9fd3e6), WOOD = rgb(0x8a5434), WOODD = rgb(0x5d3726), CORAL = rgb(0xef7f68), RED = rgb(0xd23c34),
               GREEN = rgb(0x3f8a5c), BLUE = rgb(0x4d6fb0), HUM = rgb(0x8a6fd0), BOOT = rgb(0x6a4f45);
constexpr float FLOOR = 1640;

// The sea, seen where the wall has parted: sky, a low sun, rows of waves that roll at their own paces, and two gulls.
static void sea() {
    poly({{-200, -200}, {1280, -200}, {1280, 900}, {-200, 900}}, SKY, 0);
    oval({800, 640}, 80, 80, rgb(0xfff0a8), 3);
    for (int i = 0; i < 3; i++) {
        float x = std::fmod(T * 22 + i * 430.f, 1500.f) - 200, y = 420 + i * 90.f;
        for (int k = 0; k < 3; k++) oval({x + k * 48, y - (k == 1) * 22.f}, 50, 30, CREAM);
    }
    for (int i = 0; i < 2; i++) {
        V g{300.f + i * 260 + std::sin(T + i) * 60, 600.f + i * 70 + std::sin(T * 2 + i) * 14};
        float f = std::sin(T * 7 + i * 2) * 16;
        bend(g + V{-44, -f}, g + V{-20, -18}, g, 7, CREAM);
        bend(g + V{44, -f}, g + V{20, -18}, g, 7, CREAM);
    }
    for (int row = 0; row < 7; row++) {
        float y = 820 + row * row * 16 + row * 40.f, amp = 14 + row * 6.f, l = 170 + row * 45.f;
        float shift = T * (40 + row * 22) * (row % 2 ? 1 : -1);
        std::vector<V> v;
        for (float x = -200; x <= 1280; x += 18) {
            float u = std::fmod((x + shift) / l + 100, 1.f);
            v.push_back({x, y - amp * std::pow(std::sin(u * PI), 3.f)});
        }
        v.push_back({1280, 2100}), v.push_back({-200, 2100});
        poly(v, mix(SEA, SEAD, row / 6.f), 3);
        for (float x = std::fmod(-shift, l) - l + l * .5f; x < 1300; x += l) bend({x - 36, y - amp + 12}, {x, y - amp - 8}, {x + 36, y - amp + 10}, 6, CREAM);
    }
}

// The kitchen's wall in two halves that part by `open`, with a shelf, a window and the fridge, and the floor.
static void kitchen(float open, float snow) {
    float gap = open * 640;
    for (float s : {-1.f, 1.f}) {
        float in = 540 + s * gap, out = s < 0 ? -300 : 1380;
        std::vector<V> v{{out, -200}, {in, -200}};
        for (int k = 0; k <= 20; k++) v.push_back({in + (open > 0 ? (k % 2 ? 22.f : -8.f) * s : 0), -200 + k * 92.f});
        v.push_back({out, 1640});
        poly(v, WALL, open > 0 ? 5 : 0);
        for (int i = 0; i < 6; i++)
            for (int k = 0; k < 11; k++) {
                float x = 540 + s * (gap + 70 + i * 120.f);
                oval({x, k * 150.f + (i & 1) * 75.f}, 11, 11, mix(WALL, CREAM, .35f));
            }
    }
    float l = -gap, r = gap;
    // window on the left half, fridge on the right half: they leave with their wall
    poly({{70 + l, 520}, {400 + l, 520}, {400 + l, 900}, {70 + l, 900}}, mix(SKY, rgb(0x34406e), snow), 0);
    if (snow > 0)
        for (int i = 0; i < 46; i++) {
            float x = 80 + std::fmod(hash(float(i), 1) * 310 + std::sin(T + i) * 10, 310.f), y = 525 + std::fmod(hash(float(i), 2) * 370 + T * (30 + i % 5 * 8), 370.f);
            oval({x + l, y}, 5, 5, WHITE, 0, snow);
        }
    for (float x : {70.f, 235.f, 400.f}) line({x + l, 520}, {x + l, 900}, 12, 12, CREAM, 3);
    for (float y : {520.f, 900.f}) line({55 + l, y}, {415 + l, y}, 14, 14, CREAM, 3);
    poly({{830 + r, 640}, {1130 + r, 640}, {1130 + r, FLOOR}, {830 + r, FLOOR}}, rgb(0xcfe0dc), 5);
    line({830 + r, 960}, {1130 + r, 960}, 5, 5, INK);
    line({868 + r, 760}, {868 + r, 900}, 11, 11, BLUE, 3);
    line({868 + r, 1020}, {868 + r, 1200}, 11, 11, BLUE, 3);
    poly({{-300, FLOOR}, {1380, FLOOR}, {1380, 2200}, {-300, 2200}}, rgb(0xa8764c), 4);
    for (int i = 1; i < 6; i++) line({-300, FLOOR + i * i * 11.f}, {1380, FLOOR + i * i * 11.f}, 3, 3, WOODD);
    oval({540, 1730}, 520, 110, rgb(0xb8565a), 4);
}

// A short arm from shoulder `s` to the hand at `to`, the elbow hanging low on `side`.
static void arm(V s, V to, float side, C sleeve, C skin) {
    V e = mix(s, to, .5f) + V{side * 70, 70};
    line(s, e, 40, 32, sleeve, 3.5f);
    line(e, to, 32, 24, sleeve, 3.5f);
    V d = to - e;
    float an = std::atan2(d.y, d.x);
    V u = unit(an);
    V w{-u.y, u.x};
    if (w.y > 0) w = w * -1;
    line(to + u * 8, to + u * 20 + w * 27, 12, 11, skin, 3);  // the thumb, tucked behind the palm
    oval(to + u * 16, 32, 25, skin, 3, 1, an);
    for (float k : {-8.f, 7.f}) line(to + u * 32 + w * k, to + u * 46 + w * k, 1.4f, 1.4f, INK, 0, .6f);
}

// A child's head at `c`. `girl` has two round puffs of hair and her brother a ginger tuft. `shut` closes the eyes,
// `look` moves the irises, `open` the mouth.
static void head(V c, float r, bool girl, float tilt, float shut, V look, float open) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    C skin = girl ? rgb(0xb9744e) : rgb(0xf0b592), hair = girl ? rgb(0x2b2033) : rgb(0xc8602c);
    float sway = std::sin(T * 2.3f + girl) * .03f;
    if (girl)
        for (float s : {-1.f, 1.f}) {
            oval(P(s * .9f + sway, -.82f), r * .55f, r * .52f, hair, 4);
            oval(P(s * .66f, -.62f), r * .12f, r * .2f, CORAL, 2.5f, 1, s * .8f);
        }
    for (float s : {-1.f, 1.f}) oval(P(s * .98f, .14f), r * .18f, r * .24f, skin, 3);
    oval(P(0, 0), r, r * 1.02f, skin, 4, 1, tilt);
    std::vector<V> cap;
    for (int i = 0; i <= 16; i++) { float a = PI + PI * i / 16; cap.push_back(P(std::cos(a) * 1.03f, std::sin(a) * 1.06f - .02f)); }
    for (int i = 8; i >= 0; i--) cap.push_back(P(-1 + i * .25f, -.45f + (i % 2 ? .16f : -.02f) * (girl ? .5f : 1)));
    poly(cap, hair, 4);
    if (!girl)
        for (int i = -1; i <= 1; i++) bend(P(i * .18f, -.95f), P(i * .3f + sway * 3, -1.4f), P(i * .55f + .2f + sway * 4, -1.3f), r * .1f, hair);
    bool blink = std::fmod(T + girl * 1.3f, 3.3f) < .12f;
    for (float s : {-1.f, 1.f}) {
        V e = P(s * .38f, .06f);
        if (shut > .5f || blink) bend(e - u * (r * .17f), e + w * (r * .14f), e + u * (r * .17f), r * .06f, INK);
        else {
            oval(e, r * .19f, r * .22f, WHITE, 2.5f);
            oval(e + look * (r * .08f), r * .12f, r * .13f, INK);
            oval(e + look * (r * .08f) + V{-r * .04f, -r * .05f}, r * .04f, r * .04f, WHITE);
        }
        bend(P(s * .55f, -.24f), P(s * .38f, -.34f - .06f * open), P(s * .2f, -.27f), r * .045f, hair);
        oval(P(s * .62f, .42f), r * .17f, r * .1f, RED, 0, .25f);
    }
    bend(P(-.07f, .3f), P(0, .38f), P(.08f, .31f), r * .035f, WOODD);
    if (open > .15f) oval(P(0, .62f), r * .17f, r * (.08f + .14f * open), rgb(0x7a2a2e), 3);
    else bend(P(-.22f, .56f), P(0, .72f), P(.22f, .56f), r * .055f, INK);
}

// Legs, a jumper or striped shirt, and the neck's foot at `n`, sat on nothing but their own two feet.
static void body(V n, float h, bool girl) {
    for (float s : {-1.f, 1.f}) {
        V hip = n + V{s * 46, h - 20}, foot{n.x + s * 70, FLOOR + 40};
        line(hip, foot, 40, 27, girl ? rgb(0x39446e) : rgb(0x5b7a4a), 3.5f);
        oval(foot + V{s * 14, 8}, 46, 22, girl ? RED : WOODD, 3.5f);
    }
    C c = girl ? GREEN : CREAM;
    poly({n + V{-44, -8}, n + V{-98, 30}, n + V{-88, h}, n + V{88, h}, n + V{98, 30}, n + V{44, -8}}, c, 4);
    if (!girl)
        for (int i = 1; i < 6; i++) line(n + V{-88, i * h / 6}, n + V{88, i * h / 6}, 10, 10, BLUE);
    else bend(n + V{-40, 0}, n + V{0, 34}, n + V{40, 0}, 9, CREAM);
}

// The shell, its lip against the ear at its right and its spire pointing out.
static void shell(V p, float s) {
    auto P = [&](float x, float y) { return p + V{-x * s, y * s}; };
    std::vector<V> v;
    for (int i = 0; i <= 40; i++) {
        float a = i / 40.f * 2 * PI, k = 1 + .09f * std::sin(a * 9);
        v.push_back(P(std::cos(a) * 96 * k, std::sin(a) * 84 * k));
    }
    poly({P(60, -50), P(180, -20), P(60, 55)}, CORAL, 4);
    poly(v, CORAL, 4);
    for (int i = 0; i < 3; i++) bend(P(2 + i * 24, -68), P(36 + i * 24, 0), P(2 + i * 22, 68), 6, CREAM);
    oval(P(-42, 0), 40 * s, 62 * s, rgb(0xf9c7b0), 4);
    oval(P(-32, 6), 18 * s, 36 * s, rgb(0xa8453f));
}

// A mug at `p`, its mouth turned to the side `side` so that it sits against an ear.
static void mug(V p, float s, float side) {
    bend(p + V{side * 40 * s, -52 * s}, p + V{side * 140 * s, 0}, p + V{side * 40 * s, 52 * s}, 20 * s, RED);
    poly({p + V{-side * 82 * s, -86 * s}, p + V{side * 70 * s, -76 * s}, p + V{side * 92 * s, 0}, p + V{side * 70 * s, 76 * s}, p + V{-side * 82 * s, 86 * s}}, RED, 4);
    oval(p + V{-side * 82 * s, 0}, 30 * s, 86 * s, CREAM, 4);
    oval(p + V{-side * 82 * s, 0}, 18 * s, 70 * s, WOODD, 2);
    oval(p + V{side * 10 * s, 6 * s}, 24 * s, 24 * s, CREAM, 3);
}

// A wave leaping out of a hollow at `p` and curling over toward `way` (-1 left, 1 right), grown by `k`.
static void splash(V p, float way, float k, float t) {
    if (k <= 0.02f) return;
    float breathe = std::sin(t * 6) * 9;
    auto P = [&](float x, float y) { return p + V{x * way * k, y * k}; };
    std::vector<V> v{P(-45, 0), P(-78, -100), P(-62, -200), P(-10, -268 - breathe), P(70, -292 - breathe), P(150, -270), P(196 + breathe, -214), P(192, -156),
                     P(166, -184), P(128, -204), P(84, -196), P(50, -158), P(36, -100), P(52, 0)};
    poly(v, SEA, 4);
    bend(P(-30, -20), P(-60, -200), P(70, -250 - breathe), 9 * k, CREAM);
    bend(P(10, -20), P(-14, -170), P(80, -224), 6 * k, CREAM);
    for (int i = 3; i <= 7; i++) oval(v[i], (22 + 6 * (i % 2)) * k, (20 + 6 * (i % 2)) * k, CREAM, 3);
    for (int i = 0; i < 10; i++) {
        float a = std::fmod(t * 1.3f + hash(float(i), 3), 1.f), r = 13 * (1 - a) * k + 3;
        oval(P(180 + a * (60 + hash(float(i), 4) * 110), -230 - 90 * a * (1 - a) * 4 * hash(float(i), 6) + 160 * a * a), r, r, CREAM, 2.5f);
    }
}

// The three noises, each a small creature that walks: 0 the fridge's hum, 1 the street, 2 somebody's steps.
static void noise(int kind, V p, float s) {
    float step = std::sin(T * 11 + kind * 2);
    if (kind == 2) {
        for (float d : {-1.f, 1.f}) {
            V f = p + V{d * 34 * s, (d * step > 0 ? -d * step * 26 : 0) * s};
            poly({f + V{-24 * s, -62 * s}, f + V{16 * s, -62 * s}, f + V{20 * s, -16 * s}, f + V{52 * s, -6 * s}, f + V{52 * s, 20 * s}, f + V{-24 * s, 20 * s}}, BOOT, 4);
        }
        oval(p + V{-30 * s, -90 * s}, 15 * s, 17 * s, WHITE, 3), oval(p + V{6 * s, -90 * s}, 15 * s, 17 * s, WHITE, 3);
        oval(p + V{-26 * s, -89 * s}, 7 * s, 8 * s, INK), oval(p + V{10 * s, -89 * s}, 7 * s, 8 * s, INK);
        return;
    }
    for (float d : {-1.f, 1.f}) line(p + V{d * 30 * s, 20 * s}, p + V{d * (38 + step * d * 18) * s, 66 * s}, 9 * s, 9 * s, INK);
    V c = p + V{0, -18 * s - std::fabs(step) * 9 * s};
    if (kind == 0) {
        std::vector<V> v;
        for (int i = 0; i < 48; i++) { float a = i / 48.f * 2 * PI, k = 68 + 9 * std::sin(a * 12 + T * 16); v.push_back(c + unit(a) * (k * s)); }
        poly(v, HUM, 4);
    } else {
        poly({c + V{-84 * s, 28 * s}, c + V{-82 * s, -12 * s}, c + V{-46 * s, -20 * s}, c + V{-24 * s, -62 * s}, c + V{40 * s, -62 * s}, c + V{62 * s, -20 * s}, c + V{88 * s, -10 * s}, c + V{88 * s, 28 * s}}, BLUE, 4);
        for (float d : {-1.f, 1.f}) oval(c + V{d * 50 * s, 30 * s}, 22 * s, 22 * s, INK);
    }
    for (float d : {-1.f, 1.f}) {
        oval(c + V{d * 22 * s, -20 * s}, 16 * s, 19 * s, WHITE, 3);
        oval(c + V{d * 22 * s + 4 * s, -19 * s}, 8 * s, 9 * s, INK);
    }
    bend(c + V{-18 * s, 8 * s}, c + V{0, 24 * s}, c + V{18 * s, 8 * s}, 5 * s, INK);
}

// Both children side by side, the shell and the mug held to their outer ears. `has` says whether he has the mug yet,
// `shut` closes their eyes, `open` their mouths.
static void children(float has, float shut, float open, V look) {
    V a{385, 1180 + std::sin(T * 2.1f) * 4}, b{785, 1290 + std::sin(T * 2.4f + 1) * 4};
    float lean = std::sin(T * 1.6f) * .03f;
    body(a, 270, true);
    body(b, 200, false);
    V ha = a + V{0, -170}, hb = b + V{0, -140};
    head(ha, 150, true, -.09f + lean, shut, look, open);
    head(hb, 128, false, .1f * has - lean, shut * has, has < .5f ? V{-1, -.3f} : look, open);
    V sh = ha + V{-222, 30};
    shell(sh, .9f);
    arm(a + V{-80, 40}, sh + V{-10, 76}, -1, GREEN, rgb(0xb9744e));
    arm(a + V{80, 40}, a + V{96, 240}, 1, GREEN, rgb(0xb9744e));
    V m = mix(b + V{70, 190}, hb + V{172, 20}, has);
    mug(m, .9f, 1);
    arm(b + V{80, 40}, m + V{0, 66}, 1, CREAM, rgb(0xf0b592));
    arm(b + V{-80, 40}, b + V{-92, 180}, -1, CREAM, rgb(0xf0b592));
}

// The mug cut open, large: the three noises walk in at the top; the hum and the street swell and come out huge, the
// steps stay small at the bottom.
static void inside() {
    float t = T - 10.6f;
    poly({{-300, -300}, {1380, -300}, {1380, 2200}, {-300, 2200}}, rgb(0x2b3563), 0);
    for (int i = 0; i < 40; i++) oval({hash(float(i), 7) * 1080, std::fmod(hash(float(i), 8) * 1900 - T * 20 + 3800, 1900.f)}, 7, 7, rgb(0x4a5690));
    // where each noise lives: the fridge, the window on the street, the door with somebody behind it
    poly({{40, 540}, {240, 540}, {240, 900}, {40, 900}}, rgb(0xcfe0dc), 5);
    line({40, 660}, {240, 660}, 5, 5, INK);
    line({206, 580}, {206, 630}, 9, 9, BLUE, 3);
    line({206, 700}, {206, 790}, 9, 9, BLUE, 3);
    poly({{390, 450}, {690, 450}, {690, 710}, {390, 710}}, rgb(0x9fd3e6), 5);
    poly({{390, 630}, {690, 630}, {690, 710}, {390, 710}}, rgb(0x55586a), 0);
    for (int i = 0; i < 3; i++) line({410.f + i * 100, 670}, {460.f + i * 100, 670}, 5, 5, CREAM);
    for (float x : {390.f, 540.f, 690.f}) line({x, 380}, {x, 640}, 9, 9, CREAM, 3);
    for (float y : {380.f, 640.f}) line({380, y}, {700, y}, 10, 10, CREAM, 3);
    poly({{850, 520}, {1050, 520}, {1050, 900}, {850, 900}}, WOOD, 5);
    poly({{850, 520}, {920, 550}, {920, 885}, {850, 900}}, rgb(0xffe2a0), 4);
    oval({1010, 720}, 14, 14, CREAM, 3);
    bend({850, 1020}, {1140, 1160}, {850, 1420}, 44, RED);
    poly({{220, 900}, {860, 900}, {836, 1540}, {790, 1600}, {290, 1600}, {244, 1540}}, RED, 6);
    poly({{282, 900}, {798, 900}, {778, 1510}, {750, 1540}, {330, 1540}, {302, 1510}}, rgb(0x5a2f3c), 4);
    oval({540, 900}, 320, 54, CREAM, 5);
    oval({540, 900}, 262, 38, rgb(0x5a2f3c), 3);
    // ripples of the hollow, strongest while it swells
    float ring = smooth(2.6f, 3.6f, t);
    for (int i = 0; i < 3; i++) {
        float a = std::fmod(t * .8f + i / 3.f, 1.f);
        bend({330 - a * 60, 900 - a * 500}, {540, 780 - a * 620}, {750 + a * 60, 900 - a * 500}, 9 * (1 - a) + 2, mix(rgb(0x2b3563), CREAM, ring * (1 - a)));
    }
    for (int k : {2, 0, 1}) {
        float start = k * .9f, walk = smooth(start, start + 1.3f, t), drop = smooth(start + 1.3f, start + 1.9f, t);
        V rest = k == 0 ? V{420, 1330} : k == 1 ? V{660, 1350} : V{540, 1480};
        V home = k == 0 ? V{140, 770} : k == 1 ? V{540, 630} : V{920, 800};
        V p = mix(home, V{k == 2 ? 720.f : k == 1 ? 540.f : 340.f, 830}, walk);
        p = mix(p, rest, drop) + V{0, -std::sin(drop * PI) * 170};
        float grow = k == 2 ? 0 : smooth(3.6f + k * .2f, 4.6f + k * .2f, t);
        V out = k == 0 ? V{300, 690} : V{760, 610};
        p = mix(p, out, grow) + V{0, std::sin(T * 3 + k) * 12 * grow};
        noise(k, p, mix(1.15f, k == 2 ? .7f : 2.6f, k == 2 ? drop : grow));
    }
}

static void frame() {
    V cam = key({{0, {285, 915}}, {1.1f, {330, 950}}, {3.0f, {540, 1010}}, {30, {540, 1010}}});
    float zoom = key({{0, {1.55f, 0}}, {1.1f, {1.45f, 0}}, {3.0f, {1.0f, 0}}, {19.0f, {1.0f, 0}}, {22.0f, {1.08f, 0}}, {24, {1.0f, 0}}, {30, {1.06f, 0}}}).x;
    CX = cam.x, CY = cam.y, Z = zoom;
    if (T >= 10.6f && T < 18.4f) {
        CX = 540, CY = 820, Z = key({{10.6f, {1.0f, 0}}, {18.4f, {1.07f, 0}}}).x;
        inside();
        return;
    }
    float open = at(1.3f, 2.9f) - at(8.3f, 9.6f) + at(23.2f, 25.4f);
    float snow = at(20.1f, 20.7f) - at(22.0f, 22.6f);
    if (open > 0) sea();
    kitchen(clamp01(open), clamp01(snow));
    float has = at(4.3f, 5.3f);
    float shut = T > 6.5f && T < 8.2f ? 1.f : T > 2.9f && T < 4.2f ? 1.f : 0.f;
    float mouth = T < 1.6f ? .8f : T > 8.2f && T < 10.6f ? .5f : 0.f;
    V look = T < 1.3f ? V{-1, .1f} : T > 8.2f && T < 10.6f ? V{1, -.2f} : T > 21 && T < 22 ? V{1, .6f} : V{0, 0};
    children(has, shut, mouth, look);
    // the two hollows give off the sea while there is noise to feed them
    float loud = 1 - clamp01(snow) * 1;
    float first = key({{0, {.75f, 0}}, {.55f, {1.35f, 0}}, {1.2f, {1.0f, 0}}, {2.9f, {.62f, 0}}, {30, {.62f, 0}}}).x;
    splash({165, 952}, -1, first * loud * (T > 18.4f ? .75f : 1), T);
    if (has > .9f) splash({955, 1085}, 1, .5f * at(5.3f, 6.0f) * loud, T + .4f);
    // the noises of the room, about on the floor before the hush and after it
    if (T >= 18.4f && loud > 0)
        for (int k = 0; k < 3; k++) {
            float come = at(22.4f + k * .25f, 23.6f + k * .25f);
            V p = T < 22 ? V{k == 0 ? 950.f : k == 1 ? 130.f : 540.f, 1720} : V{mix(k == 1 ? 1300.f : -200.f, 180.f + k * 340, come), 1730.f - (k == 2) * 20};
            noise(k, p, k == 2 ? .9f : 1.05f);
        }
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    float hush = smooth(20.1f, 20.7f, T) * (1 - smooth(22.f, 22.6f, T));
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        C c = img[i];
        c = mix(c, C{c.r * .62f, c.g * .68f, c.b * .9f}, hush);
        float light = 1.08f - .16f * smooth(100, 1700, len(V{x, y} - V{260, 600}));
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .045f;
        out[3 * i] = (unsigned char)(clamp01(c.r * light + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(c.g * light + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(c.b * light + g) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
