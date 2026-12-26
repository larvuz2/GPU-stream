// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V94, "Why a key has teeth": a pin tumbler lock cut open, painted from signed distances, our own renderer.
// Usage: lock FRAME, writes one 1080x1920 RGB frame at 30 fps to stdout.
//
// The geometry is the lock's own. A key pin rests on the key, so its top (the split) sits `LONG[i]` above the
// key's edge there; the right key is cut to `LINE + LONG[i]` under each pin, which puts every split on the line
// where the plug meets the housing. Any other height leaves a pin across that line. The painting primitives are
// V82's: every shape is a distance function filled with antialiasing and a lit and a shaded rim.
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

constexpr float LINE = 1000, REST = 1330, CEIL = 440, DRIVER = 170, BLADE = 1390;
static const float PX[5] = {270, 405, 540, 675, 810};
static const float LONG[5] = {220, 140, 260, 170, 120};
static const float WRONG[5] = {1130, 1250, 1090, 1270, 1200};
static const float FIRST[5] = {1200, 1110, 1220, 1140, 1260};
static const C GOLD = rgb(0xe6b75c), BRASS = rgb(0xb4863f), STEEL = rgb(0x2b4a55), PLUM = rgb(0x2a1c33),
               RED = rgb(0xc8553f), LIGHT = rgb(0xfff0a8), KEY = rgb(0xaebccb), DARK = rgb(0x171020);

static float right(int i) { return LINE + LONG[i]; }

// The key's edge at `u`, measured along the blade: the teeth under the pins, V cuts between, a slope to the tip.
static float edge_at(const float *t, float u) {
    V p[16];
    int n = 0;
    p[n++] = {-60, 1250};
    p[n++] = {140, 1250};
    for (int i = 0; i < 5; i++) {
        p[n++] = {PX[i] - 26, t[i]};
        p[n++] = {PX[i] + 26, t[i]};
    }
    p[n++] = {870, 1270};
    p[n++] = {960, 1370};
    if (u <= p[0].x) return p[0].y;
    for (int i = 1; i < n; i++)
        if (u <= p[i].x) return mix(p[i - 1].y, p[i].y, (u - p[i - 1].x) / (p[i].x - p[i - 1].x));
    return 2000;
}

static const float *teeth = nullptr;  // the key in the lock now, or none
static float slide = 0;               // how far left of seated it is

static float bottom(int i) {
    if (!teeth) return REST;
    float best = REST;
    for (int k = -2; k <= 2; k++)
        best = min(best, edge_at(teeth, PX[i] + k * 13 - slide) + std::fabs(float(k)) * 5);
    return best;
}

static void key_shape(float dx, const float *t) {
    std::vector<V> v;
    for (float u = -60; u <= 960; u += 8) v.push_back({u + dx, edge_at(t, u) + 2});
    v.push_back({962 + dx, BLADE - 8});
    v.push_back({930 + dx, BLADE});
    v.push_back({-60 + dx, BLADE});
    poly(v, KEY, 1, 14);
    box({dx - 40, 1326}, {dx + 920, 1340}, 6, mix(KEY, DARK, .35f));
    // the collar and the bow
    box({dx - 90, 1205}, {dx - 40, 1425}, 14, mix(KEY, DARK, .15f), 1, 10);
    V bow{dx - 250, 1320};
    fill([=](V p) { V q = p - bow; return max(len({q.x / 1.12f, q.y}) - 180, 62 - len(q)); }, bow - V{210, 190}, bow + V{210, 190}, KEY, 1, 20);
    fill([=](V p) { V q = p - bow; return std::fabs(len(q) - 120) - 5; }, bow - V{130, 130}, bow + V{130, 130}, mix(KEY, DARK, .3f));
    for (int k = 0; k < 3; k++)  // glints
        limb({dx + 120 + k * 260.f, 1362}, {dx + 250 + k * 260.f, 1362}, 3, 3, rgb(0xeaf3ff), 0, .6f);
}

static void spring(float x, float top, float bot) {
    int turns = 8;
    float h = (bot - top) / turns;
    for (int i = 0; i < turns; i++) {
        limb({x - 30, top + h * i}, {x + 30, top + h * (i + .5f)}, 6, 6, rgb(0x8fa3ad), 4);
        limb({x + 30, top + h * (i + .5f)}, {x - 30, top + h * (i + 1)}, 5, 5, rgb(0x5d727e), 3);
    }
}

// An upper pin, a little guard: a red barrel with a brass cap, two eyes that look at `look`, brows that carry `mood`
// (-1 cross, 0 watchful, 1 pleased).
static void guard(int i, float split, float open, V look, float mood) {
    float x = PX[i], top = split - DRIVER;
    float breathe = std::sin(T * 2.2f + i * 1.7f) * 2;
    box({x - 46, top}, {x + 46, split - 3}, 24, RED, 1, 13);
    box({x - 50, split - 34}, {x + 50, split - 3}, 10, BRASS, 1, 7);
    box({x - 52, top - 6}, {x + 52, top + 30}, 14, GOLD, 1, 8);
    disc({x, top - 8}, 11, GOLD, 1, 5);
    float blink = std::fmod(T + i * .73f, 3.1f) < .12f ? .12f : 1;
    float lid = open * blink;
    for (int s = -1; s <= 1; s += 2) {
        V e{x + s * 19.f, top + 66 + breathe};
        oval(e, 15, max(2.f, 17 * lid), rgb(0xfff6e4), 1);
        if (lid > .3f) {
            V d = unit(look - e) * 6;
            disc(e + d, 8, DARK);
            disc(e + d + V{-3, -3}, 2.6f, rgb(0xffffff));
        }
        float in = mood < 0 ? -mood * 12 : 0, up = mood > 0 ? mood * 6 : 0;
        limb({e.x + s * 14, e.y - 25 - up}, {e.x - s * 12, e.y - 25 + in - up}, 4.5f, 4.5f, DARK, 0);
    }
    V m{x, top + 108 + breathe};
    curve({m.x - 17, m.y}, {m.x, m.y + mood * 18}, {m.x + 17, m.y}, 4, 4, DARK);
    if (mood > .5f)
        for (int s = -1; s <= 1; s += 2) oval({x + s * 33.f, top + 96}, 9, 6, rgb(0xff9a7a), .7f);
}

static void rivet(V p) { disc(p, 11, mix(STEEL, rgb(0x9fc0c4), .35f), 1, 6); }

static void flash(V p, float k) {  // k runs 0 to 1 after a split lands
    if (k <= 0 || k >= 1) return;
    disc(p, 30 + 70 * k, LIGHT, (1 - k) * .7f, 0, 50);
    for (int j = 0; j < 6; j++) {
        V d = dir(j * PI / 3 + .5f);
        limb(p + d * (50 + 60 * k), p + d * (70 + 90 * k), 5 * (1 - k), 1, LIGHT, 0, 1 - k);
    }
}

static void backdrop(C c) {
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            V p = world({x + .5f, y + .5f});
            float n = noise(p.x * .012f, p.y * .012f) * .6f + noise(p.x * .06f, p.y * .06f) * .4f;
            float lamp = std::exp(-len(p - V{40, 340}) / 900);
            img[y * W + x] = mix(mix(c, PLUM, .75f - lamp * .55f), rgb(0xffc36b), lamp * .16f + (n - .5f) * .12f);
        }
}

static void motes() {
    for (int i = 0; i < 70; i++) {
        V p{hash(i, 1) * 1300 - 110 + std::sin(T * .5f + i) * 30, std::fmod(hash(i, 2) * 1900 + T * (8 + 14 * hash(i, 3)), 1900.f)};
        disc(p, 2 + 3 * hash(i, 4), rgb(0xffe2ac), .25f + .25f * std::sin(T * 1.7f + i), 0, 3);
    }
}

// The distance from a pin's split to the line, as a red bracket that draws itself in as `k` goes from 0 to 1.
static void gap(float x, float split, float k) {
    if (k <= 0 || std::fabs(split - LINE) < 12) return;
    float to = mix(LINE, split, back(k)), side = x + 58;
    C red = rgb(0xff5a45);
    disc({side, to}, 34 * (1 - k) + 14, red, .45f, 0, 24);
    limb({side, LINE}, {side, to}, 6, 6, red, 0);
    limb({x - 40, to}, {side + 8, to}, 5, 5, red, 0);
    limb({side - 12, LINE}, {side + 12, LINE}, 5, 5, red, 0);
}

// The lock from the side. `lift` raises the guards off their pins, `held` marks splits that have landed.
static void cutaway(float open, V look, float mood, float lift, float glow, float shake, const float *since) {
    backdrop(STEEL);
    V jig{shake * std::sin(T * 90), 0};
    // the housing above the line and the plug below it
    box(V{120, 360} + jig, V{960, 1760} + jig, 70, STEEL, 1, 26);
    for (float x : {190.f, 890.f}) {  // the screws that hold the lock together
        disc({x, 1620}, 44, mix(STEEL, rgb(0x9fc0c4), .35f), 1, 14);
        limb({x - 24, 1604}, {x + 24, 1636}, 6, 6, DARK, 0);
    }
    for (int k = 0; k < 7; k++) rivet({150 + k * 130.f, 1722});
    box({330, 1545}, {750, 1665}, 20, BRASS, 1, 10);
    for (int k = 0; k < 3; k++) limb({372, 1575 + k * 30.f}, {708 - k * 60.f, 1575 + k * 30.f}, 4, 4, mix(BRASS, DARK, .4f), 0);
    box(V{-400, LINE} + jig, V{1000, 1450} + jig, 30, BRASS, 1, 22);
    for (int k = 0; k < 26; k++) {
        float y = LINE + 30 + hash(k, 5) * 390, x = -200 + hash(k, 6) * 1100;
        limb(V{x, y} + jig, V{x + 40 + 90 * hash(k, 7), y} + jig, 2, 1, mix(BRASS, rgb(0xffe4a0), hash(k, 8)), 0, .5f);
    }
    for (int k = 0; k < 7; k++) rivet({150 + k * 130.f, 388});
    for (int k = 0; k < 5; k++) { rivet({148, 470 + k * 115.f}); rivet({932, 470 + k * 115.f}); }
    box(V{-400, 1080} + jig, V{975, 1410} + jig, 16, DARK, 1, 0);
    for (int i = 0; i < 5; i++) {
        box({PX[i] - 56, CEIL - 12}, {PX[i] + 56, 1100}, 14, DARK);
        box({PX[i] - 56, CEIL - 34}, {PX[i] + 56, CEIL + 2}, 8, GOLD, 1, 7);
    }
    if (teeth) key_shape(slide, teeth);
    for (int i = 0; i < 5; i++) {
        float low = bottom(i), split = low - LONG[i], up = split - lift;
        spring(PX[i], CEIL, up - DRIVER - 14);
        // the lower pin, pointed where it rides on the key
        poly({{PX[i] - 46, split + 4}, {PX[i] + 46, split + 4}, {PX[i] + 46, low - 34}, {PX[i] + 8, low}, {PX[i] - 8, low}, {PX[i] - 46, low - 34}}, GOLD, 1, 14);
        limb({PX[i] - 24, split + 30}, {PX[i] - 24, low - 48}, 5, 5, rgb(0xfff1c4), 0, .55f);
        guard(i, up, open, look, mood);
    }
    // the line: where the plug meets the housing
    float pulse = .85f + .15f * std::sin(T * 4);
    box({105, LINE - 14}, {975, LINE + 14}, 14, LIGHT, (.22f + .3f * glow) * pulse, 0, 26 + 30 * glow);
    for (float x = 112; x < 968; x += 46) box({x, LINE - 3.5f - glow * 2}, {x + 28, LINE + 3.5f + glow * 2}, 3, LIGHT, pulse);
    for (int i = 0; i < 5; i++) {
        float shown = smooth(7.2f + i * .28f, 7.55f + i * .28f, T) * (1 - smooth(9.1f, 9.4f, T))
                    + smooth(11.3f + i * .1f, 11.55f + i * .1f, T) * (1 - smooth(12.9f, 13.1f, T));
        gap(PX[i], bottom(i) - LONG[i], min(shown, 1.f));
    }
    for (int i = 0; i < 5; i++)
        if (since[i] >= 0) flash({PX[i], LINE}, since[i] / .7f);
    // the lantern that lights the hall
    float flick = 1 + .08f * std::sin(T * 13) * std::sin(T * 7.3f);
    disc({52, 420}, 120 * flick, rgb(0xffc86a), .3f, 0, 110);
    limb({52, 250}, {52, 368}, 4, 4, DARK, 0);
    box({22, 368}, {82, 470}, 18, rgb(0xffd98a), 1, 8);
    box({16, 356}, {88, 376}, 8, DARK, 1, 4);
    box({16, 462}, {88, 482}, 8, DARK, 1, 4);
    disc({52, 420 + std::sin(T * 11) * 3}, 15 * flick, rgb(0xfffbe0), 1, 0, 8);
    motes();
}

// The lock seen end on: the plug rolls with its half of the pin, the guard stays in the housing, the bolt draws.
static void endview(float turn) {
    backdrop(STEEL);
    V o{480, 1090};
    float a = turn * 1.45f;
    auto rot = [&](V p) { return o + V{p.x * std::cos(a) - p.y * std::sin(a), p.x * std::sin(a) + p.y * std::cos(a)}; };
    box({90, 420}, {870, 1480}, 90, STEEL, 1, 30);
    for (int k = 0; k < 6; k++) { rivet({130, 500 + k * 185.f}); rivet({830, 500 + k * 185.f}); }
    box({360, 1430}, {905, 1540}, 16, DARK);
    float bolt = smooth(.25f, 1, turn) * 190;
    box({500 - bolt, 1448}, {925 - bolt, 1522}, 14, KEY, 1, 12);
    disc({560 - bolt, 1485}, 17, DARK, .7f);
    box({862, 1410}, {905, 1560}, 8, mix(STEEL, DARK, .3f), 1, 7);
    curve({o.x, o.y + 290}, {o.x - 10, 1400}, {560 - bolt, 1485}, 12, 12, GOLD, 4);
    disc(o, 318, DARK);
    box({o.x - 66, 470}, {o.x + 66, o.y - 270}, 16, DARK);
    disc(o, 300, BRASS, 1, 30);
    fill([=](V p) { return std::fabs(len(p - o) - 250) - 3; }, o - V{256, 256}, o + V{256, 256}, mix(BRASS, DARK, .35f));
    auto quad = [&](float x0, float y0, float x1, float y1, C c, float rim) {
        poly({rot({x0, y0}), rot({x1, y0}), rot({x1, y1}), rot({x0, y1})}, c, 1, rim);
    };
    quad(-56, -302, 56, -40, DARK, 0);
    quad(-44, -296, 44, -90, GOLD, 12);  // the lower pin goes round with the plug
    quad(-30, -92, 30, 215, DARK, 0);
    quad(-17, -88, 17, 196, KEY, 9);
    // the key's bow, seen edge on in front
    V grip = rot({0, 110});
    limb(rot({0, -20}), rot({0, 240}), 34, 34, mix(KEY, DARK, .1f), 14);
    disc(grip, 22, DARK, .5f);
    // above the line: spring and guard, which never turn
    float top = o.y - 300 - DRIVER;
    spring(o.x, 490, top - 14);
    {
        float x = o.x, split = o.y - 300;
        box({x - 46, top}, {x + 46, split - 3}, 24, RED, 1, 13);
        box({x - 52, top - 6}, {x + 52, top + 30}, 14, GOLD, 1, 8);
        for (int s = -1; s <= 1; s += 2) {
            V e{x + s * 19.f, top + 66};
            oval(e, 15, 17, rgb(0xfff6e4));
            V d = unit(rot({0, -270}) - e) * 6;
            disc(e + d, 8, DARK);
            disc(e + d + V{-3, -3}, 2.6f, rgb(0xffffff));
            limb({e.x + s * 14, e.y - 30}, {e.x - s * 12, e.y - 28}, 4.5f, 4.5f, DARK, 0);
        }
        curve({x - 17, top + 108}, {x, top + 108 + 20 * turn}, {x + 17, top + 108}, 4, 4, DARK);
    }
    fill([=](V p) { return std::fabs(len(p - o) - 309) - 6 - 3 * std::sin(T * 6); }, o - V{330, 330}, o + V{330, 330}, LIGHT, .9f);
    motes();
}

// A cat seen from behind: it waits on the step, looks round at us, then gets up and trots in, tail up.
// `look` turns its head, `rise` stands it up, and `go` (0 to 1) takes it over the sill and into the room.
static void cat(float look, float rise, float go) {
    C fur = rgb(0x2c2138), rim = rgb(0xffb469), pale = rgb(0x4a3a55);
    float far = 1 - .42f * go, bob = go > 0 && go < 1 ? std::fabs(std::sin(T * 11)) * 14 : 0;
    V seat = mix(V{420, 1660}, V{560, 1400}, go);
    auto at = [&](float x, float y) { return seat + V{x * far, (y - bob) * far}; };
    float breath = std::sin(T * 2.6f) * 3, lift = rise * 62;
    oval(at(0, 8), 118 * far, 20 * far, DARK, .45f, 0, 14);
    // the tail lies round the step while it sits, and stands up as it walks
    float sway = std::sin(T * (rise > .5f ? 5.f : 2.f)) * 26;
    V root = at(10, -40 - lift), mid = mix(at(150, -10), at(190, -90), rise), tip = mix(at(120 + sway, 20), at(112 + sway, -268), rise);
    curve(root, mid, tip, 27 * far, 17 * far, rim, 0);
    curve(root, mid, tip, 23 * far, 13 * far, fur, 0);
    for (int side = -1; side <= 1; side += 2) {  // hind legs, stepping in turn
        float step = go > 0 && go < 1 ? max(0.f, std::sin(T * 11 + (side > 0 ? PI : 0))) * 22 : 0;
        limb(at(side * 46.f, -46 - lift), at(side * 50.f, -8 - step), 30 * far, 17 * far, fur, 0);
        oval(at(side * 52.f, -4 - step), 24 * far, 13 * far, pale);
    }
    // rim of the room's light round hips, shoulders, and head
    V hips = at(0, -78 - lift), chest = at(0, -168 - lift + breath), head = at(look * -16, -262 - lift + breath);
    for (int pass = 0; pass < 2; pass++) {
        float grow = pass == 0 ? 6.f : 0.f;
        C c = pass == 0 ? rim : fur;
        oval(hips, (92 + grow) * far, (82 + grow) * far, c);
        limb(hips, chest, (78 + grow) * far, (50 + grow) * far, c, 0);
        disc(head, (64 + grow) * far, c);
        for (int side = -1; side <= 1; side += 2) {
            V base = head + V{side * 38.f, -34} * far;
            float flick = side > 0 && std::fmod(T, 2.3f) < .15f ? 9.f : 0.f;
            poly({base + V{-27 - grow, 8} * far, base + V{side * (16.f + flick), -54 - grow} * far, base + V{27 + grow, 8} * far}, c);
        }
    }
    limb(at(0, -30 - lift), at(0, -130 - lift), 3 * far, 1, pale, 0);
    if (look > .2f) {  // over its shoulder, two eyes
        float blink = std::fmod(T, 1.9f) < .13f ? .15f : 1;
        for (int side = -1; side <= 1; side += 2) {
            V e = head + V{side * 23.f - 12, 2} * far;
            oval(e, 14 * far * look, 15 * far * look * blink, rgb(0xffd65c));
            oval(e, 4 * far * look, 12 * far * look * blink, DARK);
            disc(e + V{-4, -5} * far, 2.5f * far * blink, rgb(0xffffff));
        }
        poly({head + V{-18, 24} * far, head + V{-6, 24} * far, head + V{-12, 32} * far}, rgb(0xe08a86), look);
    }
}

// The door from the porch, swinging open by `k` on a warm room.
static void doorway(float k) {
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            V p = world({x + .5f, y + .5f});
            float n = noise(p.x * .02f, p.y * .02f);
            img[y * W + x] = mix(mix(rgb(0x1c2147), rgb(0x3a3560), smooth(100, 1500, p.y)), rgb(0x0f1130), n * .25f);
        }
    for (int row = 0; row < 26; row++)
        for (int col = -1; col < 9; col++) {
            float x = col * 160 + (row % 2) * 80, y = 380 + row * 62;
            box({x + 4, y + 4}, {x + 156, y + 58}, 9, mix(rgb(0x6d4a63), rgb(0x8c5a62), hash(row, col)), 1, 6);
        }
    V lo{230, 560}, hi{850, 1500};
    auto arch = [=](float grow, C c, float rim) {
        V m{(lo.x + hi.x) / 2, lo.y + 200};
        float r = (hi.x - lo.x) / 2 + grow;
        fill([=](V p) { return p.y < m.y ? len(p - m) - r : max(std::fabs(p.x - m.x) - r, p.y - hi.y); },
             V{m.x - r, m.y - r}, V{m.x + r, hi.y}, c, 1, rim);
    };
    arch(46, rgb(0xc9a98a), 14);
    arch(0, rgb(0xffc877), 0);
    // the room
    disc({600, 820}, 240, rgb(0xffe9b0), .7f, 0, 180);
    box({230, 1300}, {850, 1500}, 0, rgb(0x9c5a3c));
    for (int i = 0; i < 7; i++) limb({230 + i * 110.f, 1300}, {150 + i * 140.f, 1500}, 2, 3, rgb(0x6e3b2c), 0);
    limb({600, 610}, {600 + std::sin(T * 1.4f) * 10, 730}, 3, 3, DARK, 0);
    V sh{600 + std::sin(T * 1.4f) * 12, 760};
    poly({sh + V{-30, -34}, sh + V{30, -34}, sh + V{74, 36}, sh + V{-74, 36}}, RED, 1, 10);
    disc(sh + V{0, 48}, 22, rgb(0xfffbe0), 1, 0, 10);
    box({470, 1150}, {790, 1182}, 8, rgb(0x6b3f33), 1, 8);
    for (float x : {500.f, 760.f}) limb({x, 1180}, {x, 1385}, 13, 10, rgb(0x6b3f33), 6);
    oval({640, 1095}, 76, 62, rgb(0x3f8f8a), 1, 16);
    curve({700, 1090}, {750, 1080}, {762, 1030}, 14, 8, rgb(0x3f8f8a), 7);
    curve({590, 1055}, {640, 975}, {692, 1055}, 8, 8, DARK);
    disc({640, 1032}, 12, GOLD, 1, 5);
    box({510, 1100}, {556, 1150}, 10, rgb(0xf3e4cf), 1, 8);
    for (int i = 0; i < 16; i++) {
        float u = std::fmod(i / 16.f + T * .28f, 1.f);
        disc({764 + std::sin(u * 7 - T * 2 + i) * 18 - u * 40, 1010 - u * 230}, 8 + 24 * u, rgb(0xfff8ee), (1 - u) * .55f, 0, 16);
    }
    // the door itself, hinged on the left
    float w = (hi.x - lo.x) * mix(1.f, .2f, k), lean = 60 * std::sin(k * PI * .5f);
    poly({lo + V{0, 120}, {lo.x + w, lo.y + 40 - lean}, {lo.x + w, hi.y + lean * .5f}, {lo.x, hi.y}}, rgb(0x2f6b68), 1, 16);
    for (int i = 1; i < 4; i++) limb({lo.x + w * i / 4, lo.y + 90}, {lo.x + w * i / 4, hi.y - 14}, 3, 3, rgb(0x1e4a4a), 0);
    V knob{lo.x + w * .82f, 1090};
    disc(knob, 34, GOLD, 1, 10);
    box(knob + V{-6, -8}, knob + V{6, 18}, 4, DARK);
    float swing = std::sin(T * 4.2f) * (.25f + .35f * k);
    V ring = knob + dir(swing) * 60;
    limb(knob + V{0, 14}, ring, 5, 5, KEY, 3);
    fill([=](V p) { return std::fabs(len(p - ring) - 26) - 5; }, ring - V{34, 34}, ring + V{34, 34}, GOLD);
    for (int i = -1; i <= 1; i += 2) {
        V tip = ring + dir(swing * 1.4f + i * .35f) * 110;
        limb(ring + dir(swing) * 24, tip, 7, 7, KEY, 4);
        for (int t = 0; t < 3; t++) disc(mix(ring, tip, .66f + t * .14f) + V{9.f, 0}, 7, KEY, 1, 3);
    }
    box({150, 1500}, {930, 1545}, 10, rgb(0xa79aa0), 1, 9);
    box({-100, 1545}, {1200, 2100}, 0, rgb(0x2a2440));
    poly({{235, 1545}, {845, 1545}, {1000, 1920}, {120, 1920}}, rgb(0xffc877), .28f * k, 0, 60);
    float look = smooth(23.2f, 23.6f, T) * (1 - smooth(24.7f, 24.95f, T)) + smooth(27.7f, 28.05f, T);
    cat(look, smooth(24.9f, 25.3f, T) * (1 - smooth(27.3f, 27.7f, T)), smooth(25.3f, 27.4f, T));
    // the porch lamp and its moths
    V lamp{150, 690};
    disc(lamp, 150, rgb(0xffd98a), .28f, 0, 130);
    box(lamp + V{-28, -40}, lamp + V{28, 40}, 14, rgb(0xffe6a8), 1, 7);
    box(lamp + V{-40, -58}, lamp + V{40, -36}, 6, DARK, 1, 4);
    for (int i = 0; i < 3; i++) {
        V m = lamp + V{std::sin(T * (2.6f + i) + i * 2) * (70 + i * 22), std::cos(T * (3.4f + i * .6f) + i) * (55 + i * 18)};
        float f = std::fabs(std::sin(T * 24 + i));
        for (int side = -1; side <= 1; side += 2)
            poly({m, m + V{side * 19.f, -4 - 11 * f}, m + V{side * 13.f, 7}}, rgb(0xd8bd92), .9f);
        oval(m, 3, 8, rgb(0x5a3f55));
    }
    for (int i = 0; i < 40; i++) disc({hash(i, 11) * 1080, hash(i, 12) * 330}, 2 + 2 * hash(i, 13), rgb(0xfff4d0), .4f + .4f * std::sin(T * 2 + i));
}

static float ease(float a, float b) { return smooth(a, b, T); }
static void cam(V c, float z) { camc = c; zoom = z; }

int main(int argc, char **argv) {
    T = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    float since[5] = {-1, -1, -1, -1, -1};
    if (T < 9.4f) {
        // the question, the guards, the split, and the line: a first key rides in and backs out
        teeth = FIRST;
        slide = T < 1.9f ? mix(-620, -120, smooth(-.2f, 1.9f, T)) : mix(-120, -1000, ease(1.9f, 2.6f));
        if (T >= 2.6f) teeth = nullptr;
        float split = ease(4.6f, 5.0f) * (1 - ease(5.9f, 6.3f));
        if (T < 2.0f) cam({mix(450, 530, T / 2), mix(1040, 950, T / 2)}, mix(1.2f, 1.12f, T / 2));
        else if (T < 4.5f) cam({540, mix(950, 940, ease(2, 4.5f))}, mix(1.12f, 1.17f, ease(2, 4.5f)));
        else if (T < 6.4f) cam({475, 1010}, mix(1.75f, 1.9f, ease(4.5f, 6.4f)));
        else cam({540, 940}, mix(1.19f, 1.13f, ease(6.4f, 9.4f)));
        float wake = T < 2.0f ? .45f + .55f * (std::fmod(T, 1.f) > .2f) : 1;
        V look = T < 2.6f ? V{PX[0] + slide + 500, 1300} : T < 6.4f ? V{540 + 300 * std::sin(T * 1.8f), 700} : V{540, LINE + 200};
        cutaway(wake, look, T < 2.0f ? -.4f : 0, split * 62, ease(6.6f, 7.4f) * (1 - ease(8.8f, 9.4f)), 0, since);
    } else if (T < 13.9f) {
        teeth = WRONG;
        slide = T < 12.9f ? mix(-900, 0, back(ease(9.4f, 11.3f)) > 1 ? 1 : ease(9.4f, 11.2f)) : mix(0, -1000, ease(12.9f, 13.9f));
        float shake = T > 12.15f && T < 12.9f ? 12 * (1 - (T - 12.15f) / .75f) : 0;
        cam({540, 950}, mix(1.12f, 1.17f, ease(9.4f, 12.9f)));
        cutaway(1, {PX[2] + slide, 1250}, -ease(10.8f, 11.4f), 0, shake > 0 ? .8f : 0, shake, since);
        if (shake > 0)
            for (int i = 0; i < 5; i++) {
                float split = bottom(i) - LONG[i];
                disc({PX[i], split < LINE ? LINE : split}, 40, rgb(0xff5a45), .55f * (shake / 12), 0, 30);
            }
    } else if (T < 19.1f) {
        teeth = nullptr;
        if (T >= 14.0f) {
            {
                static const float cut[5] = {right(0), right(1), right(2), right(3), right(4)};
                teeth = cut;
            }
            slide = mix(-900, 0, smooth(14.0f, 17.3f, T));
        }
        float zoomed = ease(17.6f, 18.3f);
        cam({540, mix(945, 975, zoomed)}, mix(mix(1.12f, 1.16f, ease(14, 17.3f)), 1.25f, zoomed));
        for (int i = 0; i < 5; i++) since[i] = T - (17.35f + i * .14f);
        float happy = ease(17.4f, 18.0f);
        cutaway(1, {PX[2] + slide * .6f, mix(1250, 700, happy)}, happy, 0, happy, T > 18.6f && T < 18.85f ? 5 : 0, since);
    } else if (T < 21.3f) {
        cam({mix(520, 500, ease(19.1f, 21.3f)), 930}, mix(1.2f, 1.3f, ease(19.1f, 21.3f)));
        endview(ease(19.45f, 20.7f));
    } else {
        cam({540, mix(1010, 960, ease(21.3f, 28.8f))}, mix(1.14f, 1.0f, ease(21.3f, 28.8f)));
        doorway(back(ease(21.55f, 22.7f)));
    }
    static unsigned char out[W * H * 3];
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float dx = (x - W / 2.f) / W, dy = (y - H / 2.f) / H;
            float shade = 1 - .55f * (dx * dx + dy * dy), grain = (hash(x + T * 7, y) - .5f) * .018f;
            unsigned char *o = out + (y * W + x) * 3;
            o[0] = (unsigned char)(clamp01(c.r * shade + grain) * 255);
            o[1] = (unsigned char)(clamp01(c.g * shade + grain) * 255);
            o[2] = (unsigned char)(clamp01(c.b * shade + grain) * 255);
        }
    std::fwrite(out, 1, sizeof out, stdout);
}
