// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V128, "It came back": our own flat print painter. Usage: sea FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// The ending has two causes, and both are on screen all along: the tide is one line of time (`tide`), higher in every
// shot, and every bottle that comes back is one entry of `ARRIVE`, stacked in `slot` and never removed, so that the
// heap only grows and the raft is that same heap, each bottle moving from its place in the heap to its place in the
// raft. The bare stick that becomes the mast stands in the sand from the first frame.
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
static const V HEEL{575, 1390};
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


static const C INK = rgb(0x1d2440), WHITE = rgb(0xffffff), CREAM = rgb(0xf6ecd2), SKIN = rgb(0xe3a071), HAIR = rgb(0x5a3424),
               SAND = rgb(0xe3b565), SANDD = rgb(0xc08a48), DEEP = rgb(0x1f4a78), MID = rgb(0x2b6f95), SHOAL = rgb(0x45a0a8),
               FOAM = rgb(0xeef6ea), JADE = rgb(0x8fd6b4), RED = rgb(0xd8452e), TROUSER = rgb(0x46617a), WOOD = rgb(0x7a4a2c),
               PALM = rgb(0x2f7a4b), PALML = rgb(0x52a259);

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

// ---- the plan ----------------------------------------------------------------------------------------------------

constexpr float GY = 1360, T_LIFT = 21.2f, T_RAFT = 23.5f, T_PICK = 5.1f;
// The one bottle with the strip of his shirt: its size wherever it is, and the place at his heel where it first lands.
constexpr float RAGS = 1.45f;

// When each throw leaves his hand. The first flies at the viewer; the later ones fly to the horizon.
static const float THROW[] = {.45f, 6.5f, 9.3f, 10.7f, 11.9f, 12.9f, 15.6f};
// When each returning bottle reaches the heap, the first at his heel.
static const float ARRIVE[] = {3.7f, 8.3f, 9.9f, 10.8f, 11.5f, 12.1f, 12.7f, 13.2f, 13.6f, 14.0f, 14.5f, 15.1f, 17.3f,
    17.7f, 17.85f, 18.0f, 18.1f, 18.2f, 18.3f, 18.4f, 18.5f, 18.6f, 18.7f, 18.8f, 18.9f, 19.0f, 19.1f, 19.2f, 19.3f,
    19.5f, 19.8f, 20.2f, 20.6f};
constexpr int BOTTLES = int(sizeof ARRIVE / sizeof *ARRIVE);

static float tide() { return key({{0, {0, 1530}}, {6, {0, 1490}}, {14, {0, 1440}}, {20, {0, 1400}}, {23, {0, 1330}}}).y; }
static float evening() { return at(12, 18.5f) - at(22.5f, 25); }
static float dawn() { return at(22.5f, 25.5f); }

static C shade(C c) { return mix(mix(c, rgb(0x7a2f5a), evening() * .25f), rgb(0xf08a86), dawn() * .13f); }

// ---- bottles -----------------------------------------------------------------------------------------------------

static void stripes(const std::vector<V> &q, int n) {  // bands across a four-cornered piece of the striped cloth
    poly(q, CREAM, 0);
    for (int i = 0; i < n; i += 2) {
        float u = i / float(n), w = (i + 1) / float(n);
        poly({mix(q[0], q[3], u), mix(q[1], q[2], u), mix(q[1], q[2], w), mix(q[0], q[3], w)}, RED, 0);
    }
    poly(q, RED, 2.5f, 0);
    for (size_t i = 0, j = 3; i < 4; j = i++) line(q[i], q[j], 1.6f, 1.6f, INK);
}

// A corked bottle of length about 100 `s`, its neck pointing along `a`, the letter rolled inside.
static void bottle(V p, float a, float s, bool rag = false) {
    V u = unit(a), w{-u.y, u.x};
    auto P = [&](float x, float y) { return p + u * (x * s) + w * (y * s); };
    poly({P(-46, -18), P(-38, -24), P(14, -24), P(30, -10), P(50, -9), P(50, 9), P(30, 10), P(14, 24), P(-38, 24), P(-46, 18)}, shade(JADE), 3.5f);
    poly({P(-30, -11), P(10, -13), P(12, 9), P(-28, 12)}, shade(CREAM), 2);
    line(P(-10, -12), P(-8, 11), 2.4f * s, 2.4f * s, RED);
    line(P(-34, -17), P(8, -18), 3.2f * s, 1.5f * s, WHITE);
    poly({P(50, -8), P(62, -7), P(62, 7), P(50, 8)}, shade(SANDD), 2.5f);
    if (rag) {
        float f = std::sin(T * 11) * 8;
        stripes({P(38, -10), P(48, -10), P(30 + f, -52), P(12 + f, -46)}, 5);
        oval(P(43, 0), 7 * s, 13 * s, RED, 2);
    }
}

// Place `i` of the heap, beside the palm. The places are a pyramid filled from its middle outward and upward, so that
// it reads as a mound from the third bottle on.
static V slot(int i) {
    static const std::vector<V> places = [] {
        std::vector<V> v;
        for (int r = 0; r < 7; r++)
            for (int k = 0; k < 9 - r; k++)
                v.push_back({732 + (k - (8 - r) / 2.f) * 52 + (hash(float(k), float(r)) - .5f) * 14, GY + 18 - r * 40.f});
        auto cost = [](V p) { return std::fabs(p.x - 732) * .75f + (GY + 18 - p.y); };
        std::stable_sort(v.begin(), v.end(), [&](V a, V b) { return cost(a) < cost(b); });
        return v;
    }();
    return places[i];
}
static V raftslot(int i) {
    int r = i % 3, c = i / 3;
    return {150 + c * 78 + r * 24.f, 1352 + r * 36.f + std::sin(T * 2.4f + c * .55f) * 8};
}

static void heap(int layer) {  // layer 0: behind him, 1: the front of the raft
    for (int i = 0; i < BOTTLES; i++) {
        if (i == 0 && T >= T_PICK) continue;  // he picks it up, and it is the next one he throws
        int place = max(0, i - 1);
        bool front = i % 3 > 0;
        float spread = ease((T - T_LIFT - .4f - (i % 7) * .09f) / 1.5f);
        bool before_him = spread > .5f ? front : T >= 19.0f && spread <= 0 && slot(place).y > GY - 25;  // sat among them
        if ((i == 0 || before_him ? 1 : 0) != layer) continue;
        float t = ARRIVE[i];
        V to = i == 0 ? HEEL : slot(place);
        float u = clamp01((T - (t - .8f)) / .8f);
        if (T < t - .8f) continue;
        V from{i % 4 == 0 ? 120.f : 1000.f + (i % 3) * 60, tide() + 190};
        if (i == 0) from = {230, tide() + 190};
        if (i == 12) from = {i ? 640.f : 0, 200};  // the big one comes down out of the sky
        V p = mix(from, to, u * (2 - u));
        p.y -= std::sin(u * PI) * (i == 12 ? 0 : 110);
        float lie = (hash(float(i), 7) - .5f) * .8f + (i % 2 ? PI : 0);
        float a = u < 1 ? lie + (1 - u) * 7 : lie;
        if (i == 0 && u >= 1) a = PI + .1f;
        float bounce = pulse(t, .25f) * 16;
        p.y -= bounce;
        if (i == 12) {  // off his head and onto the heap
            float d = clamp01((T - 17.3f) / .6f);
            p = d <= 0 ? mix(V{560, 120}, V{425, 868}, clamp01((T - 16.8f) / .5f)) : mix(V{425, 868}, to, d) + V{0, -std::sin(d * PI) * 170};
            if (T < 16.8f) continue;
            a = d < 1 ? (T - 16.8f) * 9 : lie;
        }
        p = mix(p, raftslot(place), spread);
        a = mix(a, std::sin(T * 2 + i) * .1f + (i % 2 ? PI : 0), spread);
        bottle(p, a, i < 2 ? RAGS : .98f, i < 2);
    }
}

// ---- the world ---------------------------------------------------------------------------------------------------

static void sky() {
    float e = evening(), d = dawn();
    for (int y = 0; y < H; y++) {
        float v = clamp01((y - 150.f) / 660);
        C c = mix(rgb(0x3f7fae), rgb(0xf2e6c4), std::pow(v, 1.2f));
        c = mix(c, mix(rgb(0x3a2a5c), rgb(0xef7a4a), std::pow(v, 1.3f)), e);
        c = mix(c, mix(rgb(0x6b6aa8), rgb(0xffd9a0), v), d);
        for (int x = 0; x < W; x++) img[y * W + x] = c;
    }
}

static float HZ = 790;  // the horizon

static void cloud(float x, float y, float s) {
    x = std::fmod(x - T * 14 * s + 2600, 1800) - 360;
    C c = shade(CREAM);
    for (int i = 0; i < 4; i++) oval({x + i * 70 * s, y - (i == 1 ? 30 : i == 2 ? 18 : 0) * s}, 62 * s, 36 * s, c);
    line({x - 90 * s, y + 24 * s}, {x + 290 * s, y + 24 * s}, 14 * s, 14 * s, c);
}

// A row of water from `y` downward, its crests carved in foam and curling over.
static void water(float y, float amp, float wl, float speed, C c, float foam, float phase) {
    std::vector<V> v;
    auto top = [&](float x) { float u = (x + T * speed) / wl + phase; float s = std::sin(u * 2 * PI); return y - amp * (s + .35f * std::sin(u * 4 * PI + 1)); };
    for (int x = -240; x <= 1320; x += 20) v.push_back({float(x), top(float(x))});
    v.push_back({1320, 2100}), v.push_back({-240, 2100});
    poly(v, shade(c), 0);
    for (int x = -240; x < 1320; x += 20) line({float(x), top(float(x))}, {x + 20.f, top(x + 20.f)}, foam, foam, shade(FOAM));
    float off = std::fmod(T * speed, wl);
    for (float x = -wl * 2 - off - phase * wl + wl * .25f; x < 1320; x += wl) {
        float yy = top(x);
        bend({x - amp * 1.6f, yy + 4}, {x + amp * .2f, yy - amp * 1.1f}, {x + amp * .9f, yy + amp * .5f}, foam * 1.7f, shade(FOAM));
        for (int k = 1; k <= 2; k++)  // carved lines in the water under each crest
            bend({x - amp * 2, yy + 30.f * k}, {x, yy + 30.f * k - amp * .7f}, {x + amp * 2, yy + 30.f * k + 4}, foam * .55f, shade(mix(c, FOAM, .45f)));
    }
}

static void splash(V p, float t0, float s) {
    float u = (T - t0) / .7f;
    if (u < 0 || u > 1) return;
    for (int i = 0; i < 11; i++) {
        float a = -PI * (.1f + .8f * i / 10), r = (60 + 150 * u) * s * (i % 2 ? 1 : .65f);
        V q = p + V{std::cos(a) * r, std::sin(a) * r * 1.4f + u * u * 190 * s};
        oval(q, 19 * s * (1 - u * .7f), 19 * s * (1 - u * .7f), FOAM, 2);
    }
    oval(p, 140 * s * u, 30 * s * u, FOAM, 0, (1 - u) * .8f);
}

static void palm(V base, float s) {
    V top = base + V{46 * s, -760 * s};
    V m = base + V{110 * s, -350 * s};
    V p = base;
    for (int i = 1; i <= 11; i++) {
        float t = i / 11.f;
        V q = mix(mix(base, m, t), mix(m, top, t), t);
        line(p, q, (38 - i * 1.6f) * s, (34 - i * 1.6f) * s, shade(WOOD), 3);
        p = q;
    }
    static const float an[] = {-2.95f, -2.35f, -1.7f, -.9f, -.25f, 2.75f, .55f};
    for (int i = 0; i < 7; i++) {
        float sway = std::sin(T * 1.7f + i) * .06f, a = an[i] + sway, l = (300 + (i % 3) * 40) * s;
        V end = top + unit(a) * l + V{0, (90 + std::fabs(std::cos(a)) * 60) * s};
        V mid = top + unit(a) * (l * .62f) + V{0, -70 * s};
        std::vector<V> up, down;
        for (int k = 0; k <= 10; k++) {
            float t = k / 10.f, wid = std::sin(t * PI) * 58 * s * (k % 2 ? 1.f : .62f);
            V q = mix(mix(top, mid, t), mix(mid, end, t), t);
            up.push_back(q + V{0, -wid * .35f}), down.push_back(q + V{0, wid});
        }
        for (int k = 10; k >= 0; k--) up.push_back(down[k]);
        poly(up, shade(i % 2 ? PALM : PALML), 3);
        bend(top, mid, end, 6 * s, shade(rgb(0x1f5a37)));
    }
    for (int i = -1; i <= 1; i++) oval(top + V{i * 34 * s, 30 * s}, 26 * s, 28 * s, shade(HAIR), 3);
}

static void island(float dx, float s) {
    auto P = [&](float x, float y) { return V{540 + (x - 540) * s + dx, HZ + (y - HZ) * s}; };
    std::vector<V> v;
    for (int i = 0; i <= 30; i++) { float a = PI + PI * i / 30; v.push_back(P(540 + std::cos(a) * 570, 1590 + std::sin(a) * 292)); }
    poly(v, shade(SAND), 4);
    for (int i = 0; i < 46; i++) {
        V q = P(80 + hash(float(i), 1) * 920, 1350 + hash(float(i), 2) * 190);
        oval(q, (4 + hash(float(i), 3) * 7) * s, 3.5f * s, shade(SANDD));
    }
    palm(P(945, 1400), s);
}

// ---- him ---------------------------------------------------------------------------------------------------------

struct Man { V foot{470, GY}; float face = 1, lean = 0, sit = 0, mouth = 0, brow = 0, raise = 0, turn = .2f, shut = 0, tilt = 0; V look{.6f, 0}, back{-90, 160}, front{100, 160}; bool shirt = true; float walk = 0;
    float crouch = 0;
    int hold = 0;  // the bottle in his hand: 0 none, 1 the front hand, 2 the back one, behind his body
    bool rag = false, mast = false;
    float grip = -1.2f, size = 1.2f; };

static V hips(const Man &m) { return {m.foot.x - 6 * m.face, m.foot.y - 158 + 92 * m.sit + m.crouch - std::fabs(std::sin(m.walk)) * 14}; }
static V shoulders(const Man &m) { V h = hips(m); return {h.x + m.lean * 95, h.y - 160 + std::fabs(m.lean) * 20 + std::sin(T * 2.2f) * 3}; }
constexpr float ARM = 98;
// Where the hand really is: a target beyond the arm's length is brought back to it.
static V reach(V shoulder, V to) {
    V d = to - shoulder;
    float l = max(1.f, len(d));
    return l > 2 * ARM - 4 ? shoulder + d * ((2 * ARM - 4) / l) : to;
}
// The middle of the bottle in his hand.
static V held(const Man &m) {
    V sh = shoulders(m);
    V h = m.hold == 2 ? reach(sh + V{-55, 28}, sh + m.back) : reach(sh + V{55, 28}, sh + m.front);
    return h + unit(m.grip) * (16 * m.size);
}

static void head(V c, float r, const Man &m) {
    float tilt = m.tilt + m.lean * .25f * m.face, turn = m.turn * m.face;
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    float sway = std::sin(T * 2.6f) * .05f;
    std::vector<V> locks;  // wild hair behind
    for (int i = 0; i <= 18; i++) { float a = PI * .85f + PI * 1.3f * i / 18, k = i % 2 ? 1.5f : 1.16f; locks.push_back(P(std::cos(a) * k + sway - turn * .5f, std::sin(a) * k * 1.05f)); }
    poly(locks, shade(HAIR), 3);
    oval(P(0, 0), r, r * 1.08f, shade(SKIN), 3.5f, 1, tilt);
    oval(P(-.95f * m.face + turn * .5f, .08f), r * .18f, r * .25f, shade(SKIN), 2.5f);
    std::vector<V> beard;  // stubble along the jaw
    for (int i = 0; i <= 12; i++) { float a = PI * .06f + PI * .88f * i / 12; beard.push_back(P(std::cos(a) * 1.0f, std::sin(a) * 1.09f)); }
    beard.push_back(P(-.55f + turn, .55f)), beard.push_back(P(turn, .9f)), beard.push_back(P(.55f + turn, .55f));
    std::reverse(beard.end() - 3, beard.end());
    poly(beard, mix(shade(SKIN), HAIR, .42f), 0);
    poly({P(-1.02f, -.2f), P(-.9f, -.85f), P(-.35f, -1.2f), P(-.2f + sway, -1.48f), P(.12f, -1.17f), P(.55f + sway, -1.4f), P(.6f, -1.0f),
          P(1.04f, -.66f), P(.98f, -.2f), P(.68f + turn * .3f, -.62f), P(.15f + turn, -.55f), P(-.2f + turn, -.74f), P(-.75f, -.5f)}, shade(HAIR), 3);
    bool blink = std::fmod(T + .7f, 2.9f) < .11f;
    for (float s : {-1.f, 1.f}) {
        V e = P(s * .36f + turn, -.02f);
        if (m.shut > .5f || blink) bend(e + u * (-.21f * r), e - w * (.16f * r), e + u * (.21f * r), r * .06f, INK);
        else {
            oval(e, r * .22f, r * (.23f + .05f * m.raise), WHITE, 2);
            oval(e + m.look * (r * .09f), r * .115f, r * .125f, INK);
            oval(e + m.look * (r * .09f) + V{-r * .04f, -r * .05f}, r * .037f, r * .037f, WHITE);
        }
        V b = P(s * .36f + turn, -.37f - m.raise * .17f);
        line(b - u * (.22f * r) + w * (s * m.brow * r), b + u * (.22f * r) - w * (s * m.brow * r), r * .085f, r * .07f, shade(HAIR));
    }
    bend(P(turn * 1.2f, .02f), P(turn * 2.1f, .33f), P(turn * 1.05f, .39f), r * .075f, mix(shade(SKIN), rgb(0x8c3b33), .45f));
    if (m.mouth > .05f) {
        oval(P(turn, .68f), r * .24f, r * .26f * m.mouth, rgb(0x6e2126), 3, 1, tilt);
        if (m.mouth > .4f) oval(P(turn, .68f - .17f * m.mouth), r * .16f, r * .05f, WHITE);
    } else if (m.mouth < -.05f) bend(P(turn - .27f, .74f), P(turn, .56f), P(turn + .27f, .74f), r * .07f, INK);
    else bend(P(turn - .3f, .62f), P(turn, .88f), P(turn + .3f, .62f), r * .07f, INK);
}

static void hand(V p, float an, float r) {
    V u = unit(an), w{-u.y, u.x};
    if (w.y > 0) w = w * -1;  // the thumb on the upper side
    line(p, p + u * (r * .35f) + w * (r * 1.05f), r * .34f, r * .26f, shade(SKIN), 2.5f);
    oval(p + u * (r * .5f), r * .95f, r * .7f, shade(SKIN), 2.5f, 1, an);
    for (int i = -1; i <= 1; i += 2) line(p + u * (r * .7f) + w * (i * r * .22f), p + u * (r * 1.3f) + w * (i * r * .22f), 1.3f, 1.3f, INK, 0, .6f);
}
static void arm(V s, V to, float side, bool shirt) {
    V d = to - s;
    float a = ARM;
    to = reach(s, to), d = to - s;
    float l = max(1.f, len(d));
    V n{-d.y / l, d.x / l};
    // the elbow bulges outward and down, away from his face, and passes smoothly through straight
    float out = std::max(-1.f, std::min(1.f, 4 * dot(n, V{side * .82f, .57f})));
    V e = s + d * .5f + n * (out * std::sqrt(max(0.f, a * a - l * l / 4)));
    line(s, e, 29, 22, shade(SKIN), 3);
    line(e, to, 21, 15, shade(SKIN), 3);
    if (shirt) {  // a short sleeve, cut along the upper arm
        V along = (e - s) * (1 / max(1.f, len(e - s))), across{-along.y, along.x}, cuff = mix(s, e, .58f);
        stripes({s + across * 31 - along * 6, s - across * 31 - along * 6, cuff - across * 27, cuff + across * 27}, 5);
    }
    V f = to - e;
    hand(to, std::atan2(f.y, f.x), 23);
}

static void stick(V grip);
static void man(const Man &m) {
    float s = m.sit;
    V hip = hips(m), sh = shoulders(m);
    auto leg = [&](float k) {
        float step = std::sin(m.walk + (k > 0 ? PI : 0)) * (m.walk != 0);
        V foot{m.foot.x + k * 54 + step * 50, m.foot.y - 8 - max(0.f, step) * 30};
        foot = mix(foot, V{hip.x + k * 72, hip.y + 58}, s);  // sat down: heels drawn in, a knee up on each side
        V knee = mix((hip + foot) * .5f + V{k * (10 + m.crouch * .45f) + 8 * m.face, 0}, V{hip.x + k * 108, hip.y - 66}, s);
        line(knee, foot, 24, 16, shade(SKIN), 3);
        oval(foot + V{18 * m.face, 4}, 36, 16, shade(SKIN), 3);
        line(hip + V{k * 26, 0}, knee, 40, 31, shade(TROUSER), 3);
        line(mix(hip, knee, .9f) + V{-25, 8}, mix(hip, knee, .9f) + V{25, 8}, 8, 8, shade(mix(TROUSER, CREAM, .35f)), 2.5f);
    };
    leg(-1), leg(1);
    V sb = sh + V{-55, 28}, sf = sh + V{55, 28};
    if (m.hold == 2) bottle(held(m), m.grip, m.size, m.rag);
    arm(sb, sh + m.back, -1, m.shirt);
    std::vector<V> torso{{sh.x - 76, sh.y + 8}, {sh.x - 34, sh.y - 18}, {sh.x + 34, sh.y - 18}, {sh.x + 76, sh.y + 8}, {hip.x + 62, hip.y + 26}, {hip.x - 62, hip.y + 26}};
    if (m.shirt) {
        for (int i = 0; i < 7; i++) {
            float a = i / 7.f, b = (i + 1) / 7.f;
            V l0 = mix(V{sh.x - 76, sh.y + 8}, V{hip.x - 62, hip.y + 8}, a), r0 = mix(V{sh.x + 76, sh.y + 8}, V{hip.x + 62, hip.y + 8}, a);
            V l1 = mix(V{sh.x - 76, sh.y + 8}, V{hip.x - 62, hip.y + 8}, b), r1 = mix(V{sh.x + 76, sh.y + 8}, V{hip.x + 62, hip.y + 8}, b);
            poly({l0, r0, r1, l1}, shade(i % 2 ? CREAM : RED), 0);
        }
        poly({torso[0], torso[1], torso[2], torso[3], {hip.x + 62, hip.y + 8}, {hip.x - 62, hip.y + 8}}, RED, 3.5f, 0);
        V o[] = {torso[0], torso[1], torso[2], torso[3], {hip.x + 62, hip.y + 8}, {hip.x + 26, hip.y + 2}, {hip.x + 8, hip.y - 34}, {hip.x - 8, hip.y + 8}, {hip.x - 62, hip.y + 8}};
        for (int i = 0, j = 8; i < 9; j = i++) line(o[i], o[j], 2.2f, 2.2f, INK);
        poly({{hip.x + 26, hip.y + 8}, {hip.x + 8, hip.y - 34}, {hip.x - 8, hip.y + 10}}, shade(SKIN), 2);  // where the strip was torn off
    } else poly(torso, shade(SKIN), 3.5f);
    poly({{hip.x - 62, hip.y + 6}, {hip.x + 62, hip.y + 6}, {hip.x + 58, hip.y + 36}, {hip.x - 58, hip.y + 36}}, shade(TROUSER), 3);
    V hc = sh + V{m.lean * 40, -102};
    line(sh + V{0, -20}, hc + V{0, 50}, 24, 27, shade(SKIN));
    head(hc, 80, m);
    if (m.hold == 1) bottle(held(m), m.grip, m.size, m.rag);
    if (m.mast) stick(reach(sf, sh + m.front));
    arm(sf, sh + m.front, 1, m.shirt);
}

// What he does, shot by shot: hands are places seen from the shoulders.
static Man pose() {
    Man m;
    m.foot = key({{0, {430, GY}}, {3, {430, GY}}, {5.4f, {410, GY}}, {6.0f, {260, GY}}, {6.5f, {430, GY}}, {8.6f, {430, GY}}, {9.2f, {410, GY}}});
    m.walk = T > 5.5f && T < 6.45f ? T * 17 : 0;
    // the first throw, at us
    m.front = key({{0, {140, -110}}, {.25f, {150, -145}}, {.45f, {165, -70}}, {.7f, {165, 50}}, {1.3f, {130, 90}}, {2.2f, {40, 60}}, {3.0f, {100, 160}},
                   {5.2f, {100, 160}}, {5.8f, {110, -110}}, {6.35f, {125, -165}}, {6.6f, {180, -20}}, {7.2f, {60, 80}}});
    m.back = key({{0, {-150, 30}}, {.5f, {-170, 90}}, {2.2f, {-40, 60}}, {3.0f, {-90, 160}}, {5.8f, {-160, -20}}, {6.6f, {-180, 60}}, {7.2f, {-60, 80}}});
    m.lean = key({{0, {-.2f, 0}}, {.25f, {-.3f, 0}}, {.55f, {.45f, 0}}, {1.6f, {.15f, 0}}, {2.4f, {0, 0}}, {6.35f, {-.35f, 0}}, {6.65f, {.5f, 0}}, {7.4f, {0, 0}}}).x;
    m.mouth = key({{0, {.7f, 0}}, {1.4f, {0, 0}}}).x;
    m.brow = .08f;
    if (T < THROW[0]) m.hold = 1, m.rag = true, m.size = RAGS * 1.15f, m.grip = -1.25f + .5f * at(.25f, .45f);
    if (T > 1.9f && T < 3.7f) m.shut = 1, m.tilt = -.08f;  // well pleased, hands clapped clean
    if (T > 2.3f && T < 3.3f) { float c = std::fabs(std::sin((T - 2.3f) * 12)) * 30; m.front = {20 + c, 70}, m.back = {-20 - c, 70}; }
    if (T >= 3.7f && T < 5.4f) m.tilt = .2f, m.look = {.2f, 1}, m.raise = 1, m.mouth = .35f, m.brow = -.05f, m.turn = .12f;
    if (T >= 5.4f && T < 6.6f) m.brow = -.16f, m.mouth = .6f;
    float stoop = at(4.6f, T_PICK) - at(T_PICK + .05f, 5.5f);
    if (stoop > 0) {  // down to the one at his heel
        m.crouch = 120 * stoop, m.lean += .6f * stoop;
        m.front = mix(m.front, HEEL - shoulders(m), stoop);
    }
    if (T >= T_PICK && T < THROW[1]) m.hold = 1, m.rag = true, m.size = RAGS, m.grip = mix(PI + .1f, 4.98f, at(T_PICK, 5.8f)) + 1.1f * at(6.35f, 6.5f);
    if (T >= 7.2f && T < 8.4f) m.shut = 1, m.front = {-70, 70}, m.back = {70, 80}, m.tilt = -.1f;
    if (T >= 8.4f && T < 9.0f) m.look = {.8f, .8f}, m.raise = 1, m.mouth = .25f, m.turn = .32f;
    if (T >= 9.0f && T < 13.8f) {  // one throw after another, each quicker, his back to the heap
        float last = 9.3f;
        for (int i = 2; i < 6; i++) if (T >= THROW[i] - .5f) last = THROW[i];
        float u = T - last;
        V rest{-5, 110}, up{-120, -165}, out{-190, 25};  // he throws away from the heap, with the arm on that side
        if (u > -.62f && u < 0) m.hold = 2, m.size = 1.2f, m.grip = -1.57f - .5f * at(last - .12f, last);
        m.back = u < -.12f ? mix(rest, up, ease((u + .5f) / .38f)) : u < .14f ? mix(up, out, ease((u + .12f) / .26f)) : mix(out, rest, ease((u - .14f) / .4f));
        m.front = {150, 40};
        m.lean = u < -.12f ? .3f * ease((u + .5f) / .38f) : .3f - .8f * ease((u + .12f) / .26f) + .5f * ease((u - .2f) / .5f);
        m.face = -1, m.turn = .24f, m.look = {-.8f, 0}, m.brow = -.18f, m.mouth = u > -.1f && u < .3f ? .8f : -.5f;
    }
    if (T >= 13.8f && T < 15.6f) {  // round and round
        float a = (T - 13.8f) * (T - 13.8f) * 3.4f + .4f;
        float out = at(13.8f, 14.1f);
        m.front = mix(V{150, 40}, V{std::cos(a) * 185, std::sin(a) * 90 - 10}, out), m.back = mix(V{-5, 110}, m.front + V{-30, 25}, out);
        if (T < THROW[6]) m.hold = T < 14.0f ? 2 : 1, m.size = 1.2f, m.grip = T < 14.0f ? -1.57f : a;
        m.lean = -std::cos(a) * .3f, m.face = std::cos(a) > 0 ? 1.f : -1.f, m.brow = -.2f, m.mouth = .9f, m.look = {std::cos(a), 0};
    }
    if (T >= 15.6f && T < 17.3f) {  // gone for good: he shades his eyes and watches it go up
        m.front = key({{15.6f, {90, -185}}, {16.0f, {108, -130}}}), m.back = {-95, 90};
        m.look = {.2f, -1}, m.tilt = -.16f, m.raise = .6f, m.lean = -.15f, m.turn = .14f;
    }
    if (T >= 17.3f) {
        float hit = pulse(17.3f, .7f);
        m.shut = T < 18.0f, m.mouth = -.8f, m.brow = .14f, m.tilt = .25f * hit, m.foot.y += 14 * hit;
        m.front = {92, -150}, m.back = {-92, -150};
        if (T >= 18.0f) m.front = {70, 120}, m.back = {-70, 120}, m.look = {.7f, .3f}, m.turn = .3f, m.brow = .05f, m.mouth = -.3f;
    }
    float climb = at(18.5f, 19.4f);
    if (T >= 18.5f) {  // onto the heap, chin in hands
        V seat{735, 1362};
        m.foot = mix(V{410, GY}, seat, climb) + V{0, -std::sin(climb * PI) * 160};
        m.sit = climb, m.face = -1, m.turn = .1f;
        m.front = mix(V{70, 120}, V{-42, 0}, climb), m.back = mix(V{-70, 120}, V{28, 4}, climb);
        m.lean = -.18f * climb, m.tilt = -.14f * climb, m.mouth = -.7f, m.brow = .16f, m.look = {-.3f, .8f}, m.shut = 0;
    }
    if (T >= 19.8f) m.look = {-.9f, .9f}, m.raise = at(19.8f, 20.1f), m.brow = 0, m.mouth = .3f, m.tilt = .05f;
    if (T >= T_LIFT) {  // it floats; he walks to the old stick, pulls it out, carries it to the middle and sets it down
        V deck{0, std::sin(T * 2.4f + 4) * 8};
        m.foot = key({{T_LIFT, {735, 1362}}, {21.85f, {240, 1345}}, {22.2f, {240, 1345}}, {22.8f, {645, 1345}}, {23.1f, {645, 1345}}, {T_RAFT, {772, 1345}}}) + deck;
        m.walk = (T > 21.4f && T < 21.85f) || (T > 22.2f && T < 22.8f) ? T * 14 : 0;
        m.sit = 1 - at(21.2f, 21.55f), m.face = T < 22.2f ? -1.f : 1.f, m.lean = 0, m.tilt = 0, m.mouth = .5f, m.raise = 1;
        m.look = {-.8f, .2f}, m.turn = T < 22.2f ? .25f : .1f;
        m.back = {-110, 40};
        m.front = mix(V{-42, 0}, V{-90, 80}, at(21.6f, 21.95f));
        m.front = mix(m.front, V{-90, 20}, at(22.0f, 22.2f) - at(22.8f, 23.0f));
        m.mast = T >= 22.0f && T < 23.0f;
        m.shirt = T < 23.05f;
        if (T >= 23.0f) m.front = key({{23.0f, {-90, 80}}, {23.2f, {40, -180}}, {23.5f, {-150, 40}}});
    }
    if (T >= T_RAFT) {  // under way
        m.foot = {772, 1345 + std::sin(T * 2.4f + 4) * 8}, m.face = 1, m.turn = .12f;
        float wave = at(24.0f, 24.6f);
        m.front = mix(V{-90, 120}, V{150 + std::sin(T * 7) * 36, -150}, wave), m.back = {-175, -20};
        m.mouth = .65f, m.raise = .5f, m.brow = 0, m.look = {.3f, .1f}, m.lean = std::sin(T * 2.4f) * .05f;
        if (T > 26.6f) m.shut = std::fmod(T, 3.f) < 1.2f, m.mouth = 0;
    }
    return m;
}

// The bare stick that becomes the mast, `grip` being his hand while he has it.
static void stick(V grip) {
    float u = at(22.8f, 23.0f);
    V foot{150, GY + 30};
    float a = -.09f;
    if (T >= 22.0f) {
        V carried{grip.x, grip.y + mix(270, 200, at(22.0f, 22.25f))};
        foot = mix(carried, V{560, 1360 + std::sin(T * 2.4f + 2) * 7}, u);
        a = mix(-.09f, .02f, at(22.0f, 22.4f));
    }
    V top = foot + unit(a - PI / 2) * 520;
    line(foot, top, 14, 10, shade(WOOD), 3);
    float up = at(23.05f, 23.75f);
    if (up > 0) {
        float yard = mix(.35f, .97f, up), f = std::sin(T * 3.1f) * 14;
        V tl = mix(foot, top, yard) + V{-200 * up - 20, 0}, tr = mix(foot, top, yard) + V{200 * up + 20, 0};
        line(tl, tr, 9, 9, shade(WOOD), 2.5f);
        V br = tr + V{-20 + 60 * up + f, 330 * up + 30}, bl = tl + V{20 + 60 * up + f, 340 * up + 30};
        stripes({tl, tr, br, bl}, 9);
        for (float s : {-1.f, 1.f}) {  // its sleeves
            V o = s < 0 ? tl : tr;
            stripes({o + V{0, 6}, o + V{s * 70 * up, 26 + f * .4f}, o + V{s * 58 * up, 86}, o + V{0, 92}}, 4);
        }
    }
}

static Man pose();

// Where the bottle of throw `i` leaves his hand: his pose a moment before it, asked for it.
static V release(int i) {
    float now = T;
    T = THROW[i] - .005f;
    V p = held(pose());
    T = now;
    return p;
}

static void flying() {  // the throws, going
    for (int i = 0; i < 7; i++) {
        float u = T - THROW[i];
        if (u < 0) continue;
        if (i == 0) {
            float d = u / 1.3f;
            if (d > 1) continue;
            V p = mix(mix(release(0), V{520, 560}, d), mix(V{520, 560}, V{250, 1680}, d), d);
            bottle(p, -.75f + u * 5.2f, RAGS * 1.15f + 3.1f * std::sin(min(1.f, d * 1.15f) * PI), true);
        } else if (i == 6) {
            float d = u / .9f;
            if (d <= 1) bottle(mix(release(i), V{600, -60}, d), u * 14, 1.2f - .7f * d, false);
        } else {
            float d = u / (i == 1 ? 1.2f : .8f);
            V to{i == 1 ? 860.f : 40.f + i * 55, HZ + 40};
            if (d <= 1) bottle(mix(release(i), to, d) + V{0, -std::sin(d * PI) * (i == 1 ? 420 : 300)}, u * (i == 1 ? 9 : -11) - 1.5f, (i == 1 ? RAGS : 1.2f) * (1 - .8f * d), i == 1);
        }
    }
}

static void frame() {
    Man m = pose();
    V cam = key({{0, {540, 1050}}, {2.0f, {520, 1070}}, {3.4f, {500, 1150}}, {4.0f, {480, 1180}}, {5.3f, {490, 1160}}, {6.0f, {540, 1000}},
                 {8.6f, {560, 1010}}, {13.6f, {560, 1010}}, {14.4f, {480, 1050}}, {15.6f, {500, 1000}}, {16.6f, {520, 920}},
                 {17.3f, {520, 1040}}, {18.6f, {590, 1080}}, {20.0f, {700, 1100}}, {21.0f, {690, 1120}}, {21.8f, {430, 1080}}, {22.2f, {440, 1060}}, {23.0f, {540, 1040}}, {28, {540, 1020}}});
    float zoom = key({{0, {1.12f, 0}}, {2.0f, {1.1f, 0}}, {3.6f, {1.45f, 0}}, {5.3f, {1.4f, 0}}, {6.0f, {1.02f, 0}}, {9.0f, {1.04f, 0}},
                      {13.6f, {1.12f, 0}}, {14.4f, {1.2f, 0}}, {16.6f, {1.02f, 0}}, {17.3f, {1.22f, 0}}, {20.0f, {1.38f, 0}},
                      {21.0f, {1.3f, 0}}, {21.8f, {1.1f, 0}}, {23.2f, {1.04f, 0}}, {28.8f, {1.0f, 0}}}).x * key({{0, {1.16f, 0}}, {16.4f, {1.16f, 0}}, {16.8f, {1.02f, 0}}, {17.4f, {1.12f, 0}}, {21, {1.1f, 0}}, {23.2f, {1.08f, 0}}}).x;
    if (T >= THROW[4] - .65f && T < THROW[4] + .4f) cam = {400, 1010}, zoom = 1.75f;  // one throw of the flurry from close
    CX = cam.x, CY = cam.y, Z = zoom;
    sky();
    float sy = key({{0, {0, 330}}, {18, {0, 690}}, {22, {0, 900}}, {23, {0, 1060}}, {24, {0, 1060}}, {28.8f, {0, 660}}}).y;
    float sx = T < 23.5f ? 190 : 850;
    C sun = shade(mix(mix(rgb(0xfff1b0), rgb(0xe8532f), evening()), rgb(0xffc857), dawn()));
    float sr = mix(62.f, 120.f, max(evening(), dawn()));
    oval({sx, sy}, sr * 1.7f, sr * 1.7f, sun, 0, .18f);
    oval({sx, sy}, sr, sr, sun);
    cloud(200, 470, .9f), cloud(900, 620, .6f), cloud(1500, 370, 1.1f);
    water(HZ, 6, 150, 18, DEEP, 3, 0);
    for (int i = 0; i < 12; i++) {  // the sun on the water
        float y = HZ + 20 + i * 24, l = 28 + i * 9 + std::sin(T * 3 + i * 2) * 16;
        line({sx - l + std::sin(T * 2 + i) * 18, y}, {sx + l, y}, 5, 3, sun, 0, .75f * (1 - smooth(840, 960, sy)));
    }
    water(HZ + 190, 11, 230, -34, MID, 4, .3f);
    float away = at(23.7f, 27.8f);
    island(-away * 470, 1 - away * .72f);
    for (int i = 1; i < 6; i++) splash({i == 1 ? 860.f : 40.f + i * 55, HZ + 40}, THROW[i] + (i == 1 ? 1.2f : .8f), .5f);
    if (away > 0) water(HZ + (1440 - HZ) * (1 - away * .72f), 8, 210, 30, MID, 3, .45f);
    // the sea over the sand, behind the raft
    float ty = tide();
    water(ty + 6 - 40 * at(21, 23), 12, 300, 52, SHOAL, 5, .1f);
    if (T < 22.0f || T >= 23.0f) stick({});
    heap(0);
    man(m);
    heap(1);
    splash({250, 1600}, THROW[0] + 1.3f, 1.4f);
    splash({425, 868}, 17.3f, .35f);
    water(key({{0, {0, 1610}}, {14, {0, 1560}}, {20, {0, 1520}}, {23, {0, 1490}}}).y, 26, 380, 90, MID, 7, .6f);
    water(key({{0, {0, 1760}}, {23, {0, 1650}}}).y, 30, 470, 130, DEEP, 8, .15f);
    flying();
    if (T > 17.3f && T < 18.3f)  // stars round his head
        for (int i = 0; i < 4; i++) {
            float a = T * 7 + i * PI / 2;
            oval({m.foot.x + std::cos(a) * 140, m.foot.y - 520 + std::sin(a) * 34}, 15, 15, rgb(0xffe17a), 3);
        }
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        // paper grain and the uneven ink of a hand print, fixed to the sheet
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .045f + std::sin(x * .021f + std::sin(y * .013f) * 3) * std::sin(y * .017f) * .018f;
        out[3 * i] = (unsigned char)(clamp01(img[i].r + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(img[i].g + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(img[i].b + g) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
