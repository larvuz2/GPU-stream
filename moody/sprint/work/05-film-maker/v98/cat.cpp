// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V98, "A cat with nothing to hold": our own painter. Usage: cat FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// Bodies are balls and capsules placed in three dimensions, projected without perspective (the chair scene from
// above), sorted by depth, and filled from 2D distance functions with a lit and a shaded rim. The cat's two halves
// each have their own roll about the spine, so what turns on screen is what the words say turns. The roll of each
// half and the chair's angle are one table each, which the dials and the floor ring read too.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f, DEG = PI / 180;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
struct P { float x, y, z; P operator+(P o) const { return {x + o.x, y + o.y, z + o.z}; }
    P operator-(P o) const { return {x - o.x, y - o.y, z - o.z}; } P operator*(float k) const { return {x * k, y * k, z * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static P mix(P a, P b, float t) { return a + (b - a) * t; }
static float hash(float x, float y) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }

static std::vector<C> img(W * H);
static float T = 0;

// Fills where `d` is negative inside `lo`..`hi` (screen pixels); `edge` sizes the rims, `soft` blurs, `a` is opacity.
template <class F> static void fill(F d, V lo, V hi, C col, float a = 1, float edge = 0, float soft = 0) {
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(W - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
    const V sun{-.61f, -.79f};
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            V p{x + .5f, y + .5f};
            float v = d(p);
            float cov = soft > 0 ? 1 - smooth(-soft, soft, v) : clamp01(.5f - v);
            if (cov <= 0) continue;
            C c = col;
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
static void oval(V c, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    if (rx < .5f || ry < .5f) return;
    fill([=](V p) { V q = p - c; return (len({q.x / rx, q.y / ry}) - 1) * min(rx, ry); }, c - V{rx, ry}, c + V{rx, ry}, col, a, edge, soft);
}
static void disc(V c, float r, C col, float a = 1, float edge = 0, float soft = 0) { oval(c, r, r, col, a, edge, soft); }
static void limb(V a, V b, float ra, float rb, C col, float edge = 0, float al = 1) {
    float r = max(ra, rb);
    V ab = b - a;
    float l2 = max(1e-4f, dot(ab, ab));
    fill([=](V p) { float h = clamp01(dot(p - a, ab) / l2); return len(p - a - ab * h) - mix(ra, rb, h); },
         {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, col, al, edge);
}
static void box(V lo, V hi, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    V c = (lo + hi) * .5f, h = (hi - lo) * .5f;
    fill([=](V p) { V q{std::fabs(p.x - c.x) - h.x + r, std::fabs(p.y - c.y) - h.y + r};
                    return len({max(q.x, 0.f), max(q.y, 0.f)}) + min(max(q.x, q.y), 0.f) - r; }, lo, hi, col, a, edge, soft);
}
static void tri(V a, V b, V c, C col, float edge = 0) {
    V v[3] = {a, b, c};
    fill([&](V p) {
        float d = 1e18f, s = 1;
        for (int i = 0, j = 2; i < 3; j = i++) {
            V e = v[j] - v[i], w = p - v[i], q = w - e * clamp01(dot(w, e) / max(1e-4f, dot(e, e)));
            d = min(d, dot(q, q));
            bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
            if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
        }
        return s * std::sqrt(d) - 3;
    }, {min({a.x, b.x, c.x}) - 3, min({a.y, b.y, c.y}) - 3}, {max({a.x, b.x, c.x}) + 3, max({a.y, b.y, c.y}) + 3}, col, 1, edge);
}

// The depth-sorted scene.
struct Item { float z; std::function<void()> draw; };
static std::vector<Item> items;
struct View { V at; float scale, pitch, turn;
    V s(P p) const { P q = spin(p); return {at.x + q.x * scale, at.y + (q.y * std::cos(pitch) + q.z * std::sin(pitch)) * scale}; }
    float d(P p) const { P q = spin(p); return q.z * std::cos(pitch) - q.y * std::sin(pitch); }
    P spin(P p) const { return {p.x * std::cos(turn) + p.z * std::sin(turn), p.y, -p.x * std::sin(turn) + p.z * std::cos(turn)}; } };
static void cap(const View &v, P a, P b, float ra, float rb, C col, float edge = 9, float bias = 0) {
    V sa = v.s(a), sb = v.s(b);
    float k = v.scale;
    items.push_back({(v.d(a) + v.d(b)) / 2 + bias, [=] { limb(sa, sb, ra * k, rb * k, col, edge * k); }});
}
static void ball(const View &v, P a, float r, C col, float edge = 9, float bias = 0) { cap(v, a, a, r, r, col, edge, bias); }
static void flush() {
    std::stable_sort(items.begin(), items.end(), [](const Item &a, const Item &b) { return a.z < b.z; });
    for (auto &i : items) i.draw();
    items.clear();
}

// Keyframes of (time, value), eased between.
struct K { float t, v; };
static float track(std::initializer_list<K> k, float t) {
    const K *prev = k.begin();
    if (t <= prev->t) return prev->v;
    for (const K *it = k.begin() + 1; it != k.end(); ++it) {
        if (t <= it->t) return mix(prev->v, it->v, smooth(prev->t, it->t, t));
        prev = it;
    }
    return prev->v;
}

// Roll of each half in degrees: 180 is paws up, 360 paws down.
static float roll_front(float t) { return track({{4.1f, 180}, {7.6f, 300}, {8.8f, 300}, {9.8f, 270}, {9.9f, 270}, {10.5f, 390}, {11.2f, 360}}, t); }
static float roll_back(float t) { return track({{4.1f, 180}, {7.6f, 150}, {8.8f, 150}, {9.8f, 270}, {10.5f, 240}, {11.2f, 360}}, t); }
// How far the paws are pulled in, 0 out to 1 in.
static float tuck_front(float t) { return track({{3.4f, .25f}, {4.1f, 1}, {8.5f, 1}, {8.9f, 0}, {9.8f, 0}, {10.0f, 1}, {10.55f, 0}}, t); }
static float tuck_back(float t) { return track({{3.4f, .25f}, {4.1f, 0}, {8.5f, 0}, {8.9f, 1}, {9.8f, 1}, {10.0f, 0}, {10.55f, 1}, {11.2f, 0}}, t); }

static const C FUR = rgb(0x55607e), FUR2 = rgb(0x3d4562), CREAM = rgb(0xf6ead5), PINK = rgb(0xe89a9a),
               ORANGE = rgb(0xff8a2a), SKY = rgb(0x45c8f0), INK = rgb(0x1d1526), HONEY = rgb(0xc98a4b);

struct Cat {
    float front = 360, back = 360, tf = 0, tb = 0, bend = 0, step = -1, head = 0, look = 0, open = 1, bands = 0, kick = 0;
};

// The head, drawn facing us and turned in the picture by `ang`; `look` moves the pupils.
static void head(V c, float k, float ang, float look, float open) {
    float cs = std::cos(ang), sn = std::sin(ang);
    auto at = [=](float x, float y) { return c + V{x * cs - y * sn, x * sn + y * cs} * k; };
    for (int s = -1; s <= 1; s += 2) {
        tri(at(s * 70.f, -18), at(s * 58.f, -104), at(s * 14.f, -62), FUR, 6 * k);
        tri(at(s * 58.f, -34), at(s * 53.f, -82), at(s * 28.f, -56), PINK);
    }
    disc(c, 74 * k, FUR, 1, 14 * k);
    for (int i = -1; i <= 1; i++) limb(at(i * 17.f, -68), at(i * 12.f, -46), 5 * k, 2 * k, FUR2);
    disc(at(-17, 30), 25 * k, CREAM); disc(at(17, 30), 25 * k, CREAM); disc(at(0, 45), 22 * k, CREAM);
    float blink = std::fmod(T + .4f, 2.9f) < .12f ? .12f : 1;
    for (int s = -1; s <= 1; s += 2) {
        V e = at(s * 30.f, -8);
        if (open * blink > .5f) {  // a shut eye is fur and one line, with no dark socket behind it
            disc(e, 23 * k, INK);
            disc(e, 20 * k, rgb(0xffc43d));
            disc(e + V{look * 7 * k, 1}, 11 * k, INK);
            disc(e + V{(look * 7 - 5) * k, -6 * k}, 4.5f * k, rgb(0xffffff));
        } else
            limb(at(s * 52.f, -8), at(s * 9.f, -8), 4 * k, 4 * k, INK);
    }
    tri(at(-10, 16), at(10, 16), at(0, 27), PINK);
    limb(at(0, 27), at(0, 36), 2.2f * k, 2.2f * k, INK);
    limb(at(0, 36), at(-13, 44), 2.2f * k, 2 * k, INK); limb(at(0, 36), at(13, 44), 2.2f * k, 2 * k, INK);
    for (int s = -1; s <= 1; s += 2)
        for (int i = -1; i <= 1; i++)
            limb(at(s * 30.f, 30 + i * 7.f), at(s * 112.f, 24 + i * 22.f + std::sin(T * 3 + i) * 3), 2 * k, .8f * k, CREAM, 0, .85f);
}

// The whole cat in side view, head to the right, its middle at `v.at`.
static void cat(const View &v, const Cat &c) {
    auto rollat = [&](float s) { return mix(c.back, c.front, smooth(-.45f, .45f, s)) * DEG; };
    auto belly = [](float a) { return P{0, std::cos(a), std::sin(a)}; };
    auto side = [](float a) { return P{0, -std::sin(a), std::cos(a)}; };
    auto spine = [&](float s) { return P{s * 160, 0, 0} + belly(rollat(s)) * (c.bend * (s * s - .45f) * 80); };
    auto rad = [](float s) { return 70 - 12 * std::cos(s * PI * .5f) * (s < .3f ? 1 : .4f); };
    for (int i = 0; i < 12; i++) {
        float s0 = -1 + i / 6.f, s1 = -1 + (i + 1) / 6.f, sm = (s0 + s1) / 2;
        cap(v, spine(s0), spine(s1), rad(s0), rad(s1), FUR, 12);
        // the cream belly is the part of a 130 degree strip that faces us, so it turns without popping
        float a = rollat(sm), lo = 0, hi = 0;
        for (int k = -2; k <= 2; k++) {
            float l = max(0.f, a + (k * 360 - 65) * DEG), h = min(PI, a + (k * 360 + 65) * DEG);
            if (h > l) lo = l, hi = h;
        }
        if (i > 0 && i < 11 && hi > lo) {
            float mid = (std::cos(lo) + std::cos(hi)) / 2, half = (std::cos(lo) - std::cos(hi)) / 2;
            cap(v, spine(s0) + P{0, mid * rad(s0), 0}, spine(s1) + P{0, mid * rad(s1), 0}, half * rad(s0), half * rad(s1), CREAM, 6, 3);
        }
    }
    for (int i = 0; i < 4; i++) {
        bool fr = i < 2;
        float sgn = i % 2 ? 1.f : -1.f, s = fr ? .78f : -.8f, a = rollat(s), tuck = fr ? c.tf : c.tb;
        P hip = spine(s) + side(a) * (sgn * 44) + belly(a) * 24;
        float swing = c.step >= 0 ? std::sin(c.step + (i == 1 || i == 2 ? PI : 0)) : 0;
        float L = mix(116, 44, tuck), lean = (fr ? 1 : -1) * mix(22, -24, tuck) * (c.step >= 0 ? .3f : 1) + swing * 36;
        P paw = hip + belly(a) * (L - max(0.f, c.step >= 0 ? std::cos(c.step + (i == 1 || i == 2 ? PI : 0)) : 0) * 20) + P{lean + c.kick * 52 * std::sin(T * 13 + i * 1.9f), c.kick * 24 * std::cos(T * 13 + i * 1.9f), 0};
        P knee = mix(hip, paw, .5f) + P{fr ? -10.f : mix(-34, 30, tuck), 0, 0};
        C col = mix(FUR, FUR2, smooth(0, .6f, -sgn * side(a).z));
        cap(v, hip, knee, fr ? 30 : 40, 20, col, 8);
        cap(v, knee, paw, 20, 17, col, 7);
        ball(v, paw + P{8, 0, 0}, 23, CREAM, 8, 2);
    }
    P prev = spine(-1) + belly(rollat(-1)) * -20;
    for (int i = 1; i <= 12; i++) {
        float u = i / 12.f, a = rollat(-1);
        P q = spine(-1) + P{-u * 150 + 40 * u * u, -u * u * 130 + std::sin(T * 2.6f + u * 3) * 16 * u, 0} + belly(a) * -20;
        cap(v, prev, q, 24 - u * 8, 23 - u * 8, i > 10 ? CREAM : FUR, 7, -1);
        prev = q;
    }
    if (c.bands > 0)
        for (int b = 0; b < 2; b++) {
            float s = b ? -.42f : .42f, a = rollat(s), r = rad(s) + 6;
            C col = b ? SKY : ORANGE;
            auto ring = [&](float q) { return spine(s) + belly(a + q) * r; };
            for (int i = 0; i < 24; i++) {
                float q0 = i / 24.f * 2 * PI, q1 = (i + 1) / 24.f * 2 * PI;
                if (v.d(ring((q0 + q1) / 2)) > v.d(spine(s)) - 12) cap(v, ring(q0), ring(q1), 14 * c.bands, 14 * c.bands, col, 4, 30);
            }
            ball(v, spine(s) + belly(a) * (r + 14), 25 * c.bands, col, 8, 34);  // the bead on the belly side
        }
    P hp = spine(1) + P{74, 0, 0} + belly(rollat(1)) * -30;
    V sh = v.s(hp);
    float ang = (c.front - 360) * DEG + c.head, k = v.scale, look = c.look, open = c.open;
    items.push_back({v.d(hp) + 90, [=] { head(sh, k, ang, look, open); }});
    flush();
}

static void gradient(C top, C bottom) {
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) img[y * W + x] = mix(top, bottom, y / float(H));
}

constexpr float DROP = 1500, FLOOR = 1450;  // the floor's screen height once the camera has stopped

static void room(float cam, float t) {
    gradient(rgb(0xc9838a), rgb(0xa9607a));
    for (int i = 0; i < 9; i++) box({i * 135.f + 30, 0}, {i * 135.f + 78, 1920}, 0, rgb(0xd5949a), .55f);
    for (int j = 0; j < 30; j++)
        for (int i = 0; i < 9; i++) {
            float y = j * 170.f + (i % 2) * 85 - cam;
            if (y > -30 && y < 1950) { disc({i * 135.f + 54, y}, 9, rgb(0xf1c2b6), .7f); disc({i * 135.f + 54, y + 20}, 5, rgb(0xf1c2b6), .7f); }
        }
    auto Y = [=](float w) { return w - cam; };
    // the window with its light, then pictures, a clock, and a plant, at the heights the fall passes
    box({60, Y(620)}, {330, Y(1060)}, 130, rgb(0x7a4560), 1, 12);
    box({82, Y(642)}, {308, Y(1038)}, 110, rgb(0xffe2a6));
    limb({195, Y(642)}, {195, Y(1038)}, 9, 9, rgb(0x7a4560));
    limb({82, Y(850)}, {308, Y(850)}, 9, 9, rgb(0x7a4560));
    disc({195, Y(840)}, 330, rgb(0xffd58a), .28f, 0, 260);
    box({760, Y(1240)}, {970, Y(1520)}, 12, rgb(0x6d3b4f), 1, 12);
    box({780, Y(1260)}, {950, Y(1500)}, 6, rgb(0xf6e2c4));
    disc({865, Y(1360)}, 48, rgb(0xe8a04b)); tri({780, Y(1500)}, {850, Y(1400)}, {950, Y(1500)}, rgb(0x7d8f6a));
    disc({190, Y(1800)}, 112, rgb(0x6d3b4f), 1, 14); disc({190, Y(1800)}, 90, rgb(0xfff2da));
    limb({190, Y(1800)}, {190, Y(1738)}, 8, 6, INK); limb({190, Y(1800)}, {232, Y(1815)}, 8, 6, INK);
    // the shelf they left
    box({-30, Y(430)}, {420, Y(472)}, 10, rgb(0x8a5638), 1, 10);
    tri({90, Y(470)}, {90, Y(560)}, {180, Y(470)}, rgb(0x6f432f));
    box({70, Y(300)}, {112, Y(430)}, 6, rgb(0x6f8f8a), 1, 8); box({118, Y(325)}, {156, Y(430)}, 6, rgb(0xd9a441), 1, 8);
    float fy = Y(FLOOR + DROP);
    if (fy < 1920) {
        box({-20, fy - 80}, {1100, fy - 56}, 4, rgb(0x6d3b4f));
        box({-20, fy - 56}, {1100, 1940}, 0, HONEY);
        for (int i = 0; i < 9; i++) limb({540 + (i - 4) * 120.f, fy - 56}, {540 + (i - 4) * 250.f, 1920}, 3, 4, rgb(0x9a6234), 0, .7f);
        oval({520, fy + 60}, 420, 80, rgb(0x7a4d78), .9f); oval({520, fy + 60}, 340, 58, rgb(0xdcb3a0), .5f);
    }
    for (int i = 0; i < 46; i++) {
        float x = hash(i, 1) * 1080 + std::sin(t * .7f + i) * 20, y = std::fmod(hash(i, 2) * 1920 - cam * .6f - t * 9 + 40000, 1920.f);
        disc({x, y}, 2 + hash(i, 3) * 3, rgb(0xfff0cf), .5f, 0, 2);
    }
}

static void vase_body(V c, float ang) {
    float cs = std::cos(ang), sn = std::sin(ang);
    auto at = [=](float x, float y) { return c + V{x * cs - y * sn, x * sn + y * cs}; };
    limb(at(0, 10), at(0, 36), 70, 70, rgb(0x5aa58c), 14);
    limb(at(0, 0), at(0, -82), 46, 24, rgb(0x5aa58c), 10);
    limb(at(-34, -92), at(34, -92), 12, 12, rgb(0x6fc0a3), 5);
    limb(at(-64, 22), at(64, 22), 9, 9, rgb(0xf3d27a));
    V stem = at(6, -90), bloom = at(30, -168);
    limb(stem, bloom, 5, 4, rgb(0x4f7a3f));
    for (int i = 0; i < 6; i++) disc(bloom + V{std::cos(i + ang) * 24, std::sin(i + ang) * 24}, 17, rgb(0xfff2e0), 1, 4);
    disc(bloom, 15, rgb(0xf0b23a), 1, 4);
}

constexpr float LAND = 11.4f;

// The fall and what follows it.
static void fall(float t) {
    float cam = DROP * (t < 8.7f ? t / LAND * .93f : track({{8.7f, 8.7f / LAND * .93f}, {LAND, 1}}, t));
    room(cam, t);
    float floor_y = FLOOR + DROP - cam;
    // the vase
    float vy = t < LAND - .25f ? mix(560, 1365, smooth(7, LAND - .25f, t)) + std::sin(t * 1.3f) * 14 * (1 - smooth(9, 11, t)) : 1365;
    if (t < LAND - .25f)
        vase_body({945, vy}, PI * .92f + t * .13f);
    else {
        float u = t - LAND + .25f;
        for (int i = 0; i < 11; i++) {
            float dx = (hash(i, 7) - .5f) * 330 * min(1.f, u * 3), hop = max(0.f, std::sin(min(u * 4, PI))) * 90 * hash(i, 8);
            V p{930 + dx, FLOOR + 6 + hash(i, 9) * 60 - hop};
            float a = hash(i, 4) * 6 + min(u, .6f) * 8 * (hash(i, 5) - .5f);
            tri(p + V{std::cos(a) * 44, std::sin(a) * 24}, p + V{std::cos(a + 2.3f) * 36, std::sin(a + 2.3f) * 30},
                p + V{std::cos(a + 4.1f) * 30, std::sin(a + 4.1f) * 22}, rgb(0x5aa58c), 6);
        }
        float s = smooth(0, .5f, u);
        limb({890, FLOOR + 40}, {890 + 120 * s, FLOOR + 44}, 5, 4, rgb(0x4f7a3f));
        disc({890 + 130 * s, FLOOR + 44}, 20, rgb(0xfff2e0), 1, 5); disc({890 + 130 * s, FLOOR + 44}, 9, rgb(0xf0b23a));
    }
    Cat c;
    c.front = roll_front(t); c.back = roll_back(t); c.tf = tuck_front(t); c.tb = tuck_back(t);
    // before the trick: it paddles and rocks, and ends up as upside down as it began
    c.kick = 1 - smooth(1.7f, 2.4f, t);
    c.front += 22 * c.kick * std::sin(t * 6.5f); c.back += 22 * c.kick * std::sin(t * 6.5f);
    c.head = .25f * c.kick * std::sin(t * 4.2f);
    c.bend = track({{3, .25f}, {4, 1}, {10.4f, 1}, {11.3f, .1f}}, t);
    c.bands = smooth(2.5f, 3.1f, t) * (1 - smooth(11.7f, 12.1f, t));
    c.look = track({{0, 1}, {.9f, 1}, {1.2f, -.2f}, {3, 0}, {11.5f, 0}, {12.3f, 0}, {13, .8f}}, t);
    c.open = t > 12.45f && t < 12.75f ? 0 : 1;
    float cy = track({{0, 850}, {5, 880}, {10.2f, 895}, {LAND, FLOOR - 186}}, t);
    float squash = t > LAND ? std::sin(min((t - LAND) * 7, PI)) * 46 : 0;
    float x = 470;
    if (t > 12.75f) { float u = t - 12.75f; x += u * u * 700 + u * 180; c.step = u * 10; }
    cy += squash;
    if (t > LAND - .6f) oval({x + 20, floor_y + 6}, 240, 30, INK, .28f * smooth(LAND - .6f, LAND, t), 0, 14);
    View v{{x, cy}, 1.3f, 0, 0};
    cat(v, c);
}

// The chair's angle in degrees: each round the swing with arms out gains 40 and the return close to the body loses 12.
static float chair_turn(float t) {
    return track({{17.9f, 0}, {19.2f, 40}, {20.5f, 40}, {21.5f, 28}, {22.0f, 28}, {22.5f, 68}, {22.65f, 68}, {22.95f, 56},
                  {23.25f, 56}, {23.75f, 96}, {23.9f, 96}, {24.3f, 84}, {24.9f, 84}, {25.6f, 124}, {26.0f, 124}, {26.4f, 112},
                  {26.8f, 112}, {27.5f, 152}, {27.9f, 152}, {28.3f, 140}, {28.7f, 140}, {29.4f, 180}}, t);
}

// Where the hands are: azimuth in degrees (positive to the picture's right of the body's front) and reach.
static void arms(float t, float &az, float &reach) {
    az = track({{15.8f, 0}, {16.9f, 90}, {17.9f, 90}, {19.2f, -90}, {20.5f, -90}, {21.5f, 90}, {22.0f, 90}, {22.5f, -90}, {22.65f, -90},
                {22.95f, 90}, {23.25f, 90}, {23.75f, -90}, {23.9f, -90}, {24.3f, 90}, {24.9f, 90}, {25.6f, -90}, {26.0f, -90},
                {26.4f, 90}, {26.8f, 90}, {27.5f, -90}, {27.9f, -90}, {28.3f, 90}, {28.7f, 90}, {29.4f, -90}}, t);
    reach = track({{15.8f, 90}, {16.9f, 265}, {19.3f, 265}, {20.2f, 95}, {21.5f, 95}, {22.0f, 265}, {22.5f, 265}, {22.65f, 100},
                   {22.95f, 100}, {23.25f, 265}, {23.75f, 265}, {23.9f, 100}, {24.3f, 100}, {24.9f, 265}, {25.6f, 265},
                   {25.9f, 100}, {26.3f, 100}, {26.8f, 265}, {27.5f, 265}, {27.8f, 100}, {28.2f, 100}, {28.7f, 265}}, t);
}

static void floor_dir(const View &v, float a, float r0, float r1, C col, float w) {
    limb(v.s({std::sin(a) * r0, 215, std::cos(a) * r0}), v.s({std::sin(a) * r1, 215, std::cos(a) * r1}), w, w, col);
}

static void chair(float t) {
    constexpr float FACE = -50 * DEG;  // where the chair starts, so that it faces us while the rounds add up
    gradient(rgb(0x9d5877), rgb(0xb87780));
    box({0, 560}, {1080, 1920}, 0, HONEY);
    for (int i = -6; i <= 6; i++) limb({540 + i * 150.f, 560}, {540 + i * 260.f, 1920}, 3, 4, rgb(0x9a6234), 0, .7f);
    box({0, 540}, {1080, 562}, 3, rgb(0x6d3b4f));
    box({720, 80}, {990, 440}, 130, rgb(0x7a4560), 1, 12); box({742, 102}, {968, 418}, 110, rgb(0xffe2a6));
    limb({855, 102}, {855, 418}, 9, 9, rgb(0x7a4560)); limb({742, 260}, {968, 260}, 9, 9, rgb(0x7a4560));
    disc({855, 260}, 330, rgb(0xffd58a), .25f, 0, 260);
    box({90, 200}, {330, 420}, 12, rgb(0x6d3b4f), 1, 12); box({112, 222}, {308, 398}, 6, rgb(0xf6e2c4));
    disc({210, 320}, 56, FUR); tri({168, 290}, {170, 240}, {205, 272}, FUR); tri({252, 290}, {250, 240}, {215, 272}, FUR);

    const float turn = chair_turn(t) * DEG;
    View floor{{540, 950}, 1.45f, .72f, 0}, v = floor;
    v.turn = FACE + turn;
    V mid = floor.s({0, 215, 0});
    oval(mid, 330 * 1.45f, 330 * 1.45f * std::sin(.72f), rgb(0x7a4d78), .85f);
    oval(mid, 250, 165, INK, .25f, 0, 40);
    // the mark: where it began, how far it has come, and a tick a round
    for (float a = 0; a < turn - .02f; a += .045f) floor_dir(floor, FACE + a, 290, 325, ORANGE, 8);
    floor_dir(floor, FACE, 230, 350, CREAM, 9);
    const float ticks[3] = {28, 56, 84}, when[3] = {21.5f, 22.95f, 24.3f};
    for (int i = 0; i < 3; i++)
        if (t > when[i]) floor_dir(floor, FACE + ticks[i] * DEG, 325, 366, CREAM, 6);
    floor_dir(floor, FACE + turn, 225, 340, ORANGE, 12);

    // the cat behind the chair, clear of the floor mark, shaking its head
    Cat c;
    c.tf = .35f; c.tb = .35f;
    c.head = std::sin((t - 23.8f) * 13) * .32f * smooth(23.8f, 24.0f, t) * (1 - smooth(24.9f, 25.2f, t));
    c.look = t < 23.7f ? .9f : track({{23.7f, .1f}, {25.4f, .1f}, {25.8f, .9f}}, t);
    c.head += -.2f * smooth(25.4f, 25.9f, t) * (1 - .6f * std::sin((t - 25.9f) * 2.6f) * smooth(25.9f, 26.4f, t));
    c.open = t > 23.9f && t < 24.9f ? 0 : 1;
    float in = smooth(13.4f, 15.6f, t), x = mix(-330, 140, in);
    if (in < 1) c.step = in * 17;
    oval({x + 16, 884}, 150, 22, INK, .28f, 0, 12);
    View cv{{x, 790}, .7f, 0, 0};
    cat(cv, c);

    for (int i = 0; i < 5; i++) {  // the foot stays on the floor
        float a = i * 2 * PI / 5 + .3f;
        P end{std::sin(a) * 135, 190, std::cos(a) * 135};
        cap(floor, {0, 170, 0}, end, 17, 12, rgb(0x46414f), 6);
        ball(floor, end + P{0, 16, 0}, 17, INK, 5);
    }
    cap(floor, {0, 170, 0}, {0, 70, 0}, 20, 20, rgb(0x8c8a99), 7);
    for (int i = -2; i <= 2; i++) cap(v, {i * 34.f, 52, -68}, {i * 34.f, 52, 68}, 26, 26, rgb(0x3f6f8c), 6, -40);
    cap(v, {0, 50, -88}, {0, -60, -116}, 14, 14, rgb(0x46414f), 6);
    for (int i = -1; i <= 1; i++) cap(v, {i * 45.f, -50, -118}, {i * 45.f, -150, -118}, 34, 34, rgb(0x3f6f8c), 8);

    const C SKIN = rgb(0xd8956a), TOP = rgb(0xf0b23a), JEAN = rgb(0x45598c), HAIR = rgb(0x3a2032);
    for (int s = -1; s <= 1; s += 2) {
        cap(v, {s * 36.f, 8, 0}, {s * 48.f, 10, 135}, 36, 28, JEAN, 9);
        float up = smooth(14.5f, 15.3f, t) + .35f * std::sin(min(PI, max(0.f, (t - 13.9f - (s > 0 ? .25f : 0)) * 6)));
        P ankle{s * 48.f, 128 - 62 * up, 150 + 58 * up};
        cap(v, {s * 48.f, 10, 135}, ankle, 27, 20, JEAN, 9);
        cap(v, ankle + P{0, 12, -2}, ankle + P{0, 18 - 36 * up, 38}, 22, 20, CREAM, 7);
    }
    cap(v, {0, 2, -10}, {0, -68, -6}, 66, 56, TOP, 14);
    cap(v, {0, -68, -6}, {0, -150, 0}, 58, 72, TOP, 14);
    cap(v, {-52, -150, 0}, {52, -150, 0}, 38, 38, TOP, 10);
    cap(v, {0, -178, 4}, {0, -215, 8}, 22, 20, SKIN, 6);
    float az, reach;
    arms(t, az, reach);
    for (int s = -1; s <= 1; s += 2) {
        P sh{s * 82.f, -150, 0};
        float a = (az + s * 14.f * (reach > 150 ? 1 : .2f)) * DEG;
        P hand{std::sin(a) * reach + s * 24.f, -138, std::cos(a) * reach};
        P elbow = mix(sh, hand, .5f) + P{s * (265 - reach) * .28f, 26 + (265 - reach) * .2f, 0};
        cap(v, sh, elbow, 31, 24, TOP, 9);
        cap(v, elbow, hand, 24, 18, TOP, 8);
        ball(v, hand, 21, SKIN, 7, 4);
        cap(v, hand + P{-s * 18.f, -4, 12}, hand + P{s * 5.f, -7, 24}, 10, 8, SKIN, 5, 14);  // the thumb, across the fist
    }
    ball(v, {0, -275, 8}, 72, SKIN, 14, 1);
    ball(v, {0, -298, -16}, 76, HAIR, 14);
    ball(v, {0, -352, -42}, 36, HAIR, 10);
    for (int i = -2; i <= 2; i++) ball(v, {i * 24.f, -335 + std::fabs(float(i)) * 9, 40}, 25, HAIR, 6, 3);
    for (int s = -1; s <= 1; s += 2) {
        P e{s * 27.f, -275, 80};
        ball(v, {s * 72.f, -268, 0}, 16, SKIN, 6, 2);
        if (v.spin(e).z - v.spin({0, -275, 8}).z > 30) {
            float blink = std::fmod(T, 3.3f) < .12f ? .2f : 1;
            V q = v.s(e);
            float lift = t > 24.3f ? 6 : 0;
            items.push_back({v.d(e) + 60, [=] {
                if (blink < 1)  // shut: one lid line, as the cat's
                    limb(q + V{-12, 1}, q + V{12, 1}, 3, 3, INK);
                else {
                    oval(q, 12, 13, rgb(0xfff8ee));
                    disc(q + V{1, 1}, 8, INK); disc(q + V{-2, -3}, 3, rgb(0xffffff));
                }
                limb(q + V{-17, -25 - lift}, q + V{16, -28 - lift}, 4, 4, HAIR);
            }});
        }
    }
    P mouth{0, -225, 72};
    if (v.spin(mouth).z - v.spin({0, -275, 8}).z > 30) {
        V q = v.s(mouth), l = v.s({-17, -231, 70}), r = v.s({17, -231, 70});  // the corners turn with the head
        items.push_back({v.d(mouth) + 60, [=] { limb(l, q, 4, 4, INK); limb(q, r, 4, 4, INK); }});
    }
    ball(v, {0, -259, 84}, 10, SKIN, 5, 58);  // the nose, which shows the way the face points
    flush();

}

// The two dials: how far each half has turned since it was upside down.
static void dials(float t) {
    float a = smooth(3.6f, 4.1f, t) * (1 - smooth(10.9f, 11.3f, t));
    if (a <= 0) return;
    for (int b = 0; b < 2; b++) {
        V c{b ? 300.f : 700.f, 1360};
        C col = b ? SKY : ORANGE;
        float turned = ((b ? roll_back(t) : roll_front(t)) - 180) * DEG;
        disc(c, 118, INK, .75f * a);
        for (float q = 0; q < std::fabs(turned); q += .03f) {
            float s = turned < 0 ? -q : q;
            disc(c + V{std::sin(s) * 82, -std::cos(s) * 82}, 17, col, a);
        }
        limb(c + V{0, -108}, c + V{0, -56}, 5, 5, CREAM, 0, a);
        limb(c, c + V{std::sin(turned) * 100, -std::cos(turned) * 100}, 12, 7, col, 0, a);
        disc(c, 18, CREAM, a);
    }
}

int main(int, char **argv) {
    int frame = std::atoi(argv[1]);
    T = frame / 30.f;
    if (T < 13.6f) {
        fall(T);
        dials(T);
    } else
        chair(T);
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .3f * (vx * vx + vy * vy);
            float g = (hash(x + frame * 13.f, y) - .5f) * .015f;
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v + g) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
