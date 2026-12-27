// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V148, "The one note": our own flat gouache painter. Usage: note FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// A cymbal player with one note and no bow tie, and a moth that ends up as both. One stage with everybody at a fixed
// place; each beat is a camera (`CX`, `CY`, `Z`) and the poses at the time `T`. World units are pixels of the widest view.
// `bowtie` is one outline for every collar in the orchestra and for the moth seen from the front, which the film shows
// only once it has landed.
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
static float len(V a) { return std::sqrt(a.x * a.x + a.y * a.y); }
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

static float T = 0, CX = 540, CY = 960, Z = 1, K = 1, HK = 1;
static V HA{}, HD{};
static V O{0, 0};
static V S(V p) { p = O + p * K; if (HK != 1) p = HD + (p - HA) * HK; return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }
static const C INK{.17f, .13f, .2f};

// Fills a polygon given in screen pixels, four scan lines to a pixel.
static void raw(const std::vector<V> &v, C paint, float a) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(0, int(lo.x - 2)), x1 = min(W - 1, int(hi.x + 2));
    int y0 = max(0, int(lo.y - 2)), y1 = min(H - 1, int(hi.y + 2));
    if (x1 < x0 || y1 < y0) return;
    std::vector<float> cut, cover(x1 - x0 + 1);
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
            if (cov > 0) img[y * W + x] = mix(img[y * W + x], paint, min(1.f, cov) * a);
        }
    }
}

// A painted shape: its color, then an ink edge `edge` units wide.
static void poly(const std::vector<V> &w, C c, float edge = 3, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    raw(v, c, a);
    if (edge <= 0) return;
    float r = edge * min(2.2f, Z * K) / 2;
    for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
        V d = v[i] - v[j];
        float l = len(d);
        if (l < .5f) continue;
        V n{-d.y / l * r, d.x / l * r}, e = d * (r / l);
        raw({v[j] + n - e, v[i] + n + e, v[i] - n + e, v[j] - n - e}, INK, .8f * a);
    }
}
static void box(float x0, float y0, float x1, float y1, C c, float edge = 3, float a = 1) { poly({{x0, y0}, {x1, y0}, {x1, y1}, {x0, y1}}, c, edge, a); }
static void oval(V c, float rx, float ry, C col, float edge = 0, float a = 1, float rot = 0) {
    std::vector<V> v;
    V u = unit(rot), w{-u.y, u.x};
    for (int i = 0; i < 30; i++) { V q = unit(2 * PI * i / 30); v.push_back(c + u * (q.x * rx) + w * (q.y * ry)); }
    poly(v, col, edge, a);
}
static void line(V a, V b, float ra, float rb, C c, float edge = 0, float al = 1) {
    V d = b - a;
    float an = std::atan2(d.y, d.x);
    std::vector<V> v;
    for (int i = 0; i <= 6; i++) v.push_back(b + unit(an - PI / 2 + PI * i / 6) * rb);
    for (int i = 0; i <= 6; i++) v.push_back(a + unit(an + PI / 2 + PI * i / 6) * ra);
    poly(v, c, edge, al);
}
static void bend(V a, V m, V b, float r, C c, float al = 1) {
    V p = a;
    for (int i = 1; i <= 8; i++) {
        float t = i / 8.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        line(p, q, r, r, c, 0, al);
        p = q;
    }
}

struct Key { float t; V p; };
// The value at the present time of a track of keys, eased between them.
static V key(const std::vector<Key> &k) {
    if (T <= k[0].t) return k[0].p;
    for (size_t i = 1; i < k.size(); i++)
        if (T < k[i].t) return mix(k[i - 1].p, k[i].p, smooth(k[i - 1].t, k[i].t, T));
    return k.back().p;
}
static float val(const std::vector<Key> &k) { return key(k).x; }
static float at(float a, float b) { return smooth(a, b, T); }
// The elbow or knee between `a` and `b` for a limb of two halves `l` long, bowing to the side `s`.
static V joint(V a, V b, float l, float s) {
    V d = b - a;
    float dist = max(1.f, len(d));
    float h = dist < 2 * l ? std::sqrt(l * l - dist * dist / 4) : 0;
    return mix(a, b, .5f) + V{-d.y / dist, d.x / dist} * (h * s);
}
static void hand(V p, V from, C skin) {
    V u = p - from;
    u = u * (1 / max(1.f, len(u)));
    V n{-u.y, u.x};
    for (int i = -1; i <= 1; i++) line(p + n * (i * 9.f), p + u * (27.f - std::abs(i) * 4) + n * (i * 12.f), 6, 6, skin, 2.5f);
    line(p - n * 8, p + u * 6 - n * 24, 7, 6, skin, 2.5f);
    oval(p + u * 6, 17, 15, skin, 0, 1, std::atan2(u.y, u.x));
}

static const C CREAM = rgb(0xfaf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd8322c), GOLD = rgb(0xeab544), GOLDL = rgb(0xffe69a),
               GOLDD = rgb(0x9a6a22), BLACK = rgb(0x1a1420), COAT = rgb(0x2b2a44), SKIN = rgb(0xf2b890), SKIN2 = rgb(0xa86a48),
               WOOD = rgb(0x8a4f30), WOODD = rgb(0x5a3224), WINE = rgb(0x8e2f44), WINED = rgb(0x5c1c34), PLUM = rgb(0x3b2a44),
               AMBER = rgb(0xffd98a), GINGER = rgb(0xc8641f), GRAY = rgb(0xe4e0e6);

static bool between(float a, float b) { return T >= a && T < b; }

// The one outline: two rounded wings and a knot. `open` narrows the wings as they beat.
static void bowtie(V p, float s, float open = 1) {
    for (float d : {-1.f, 1.f}) {
        auto P = [&](float x, float y) { return p + V{d * x * s * open, y * s}; };
        poly({P(4, -9), P(26, -22), P(48, -31), P(61, -27), P(66, -12), P(62, 0), P(66, 12), P(61, 27), P(48, 31), P(26, 22), P(4, 9)}, BLACK, 2.5f * min(1.f, s));
        bend(P(12, -4), P(32, -13), P(50, -18), 1.6f * s, rgb(0x4a3c5c));
        bend(P(12, 4), P(32, 13), P(50, 18), 1.6f * s, rgb(0x4a3c5c));
    }
    oval(p, 11 * s, 15 * s, rgb(0x2c2038), 2.5f * min(1.f, s));
}

// The moth from the side: `up` raises the near wing from shut along the back (0) to the top of a beat (1).
static void moth(V p, float s, float up, float face = 1, float rot = 0) {
    V u = unit(rot), w{-u.y, u.x};
    auto P = [&](float x, float y) { return p + (u * (x * face) + w * y) * s; };
    auto wing = [&](float lift, C c) {
        V tip = P(-62 - 2 * lift, -20 - 74 * lift), mid = P(-24 - 18 * lift, -52 - 42 * lift);
        poly({P(18, -14), P(10, -32 - 24 * lift), P(-6, -46 - 38 * lift), mid, P(-44 - 12 * lift, -48 - 62 * lift), tip, P(-74 + 3 * lift, -10 - 66 * lift),
              P(-76 + 8 * lift, -1 - 50 * lift), P(-68 + 8 * lift, 6 - 34 * lift), P(-52, 9 - 18 * lift), P(-22, 2 - 6 * lift)}, c, 2.5f * min(1.f, s));
        for (float k : {0.f, 1.f, 2.f}) bend(P(8, -14), P(-18, -30 - 26 * lift + k * 9), P(-56 + k * 4, -16 - 56 * lift + k * 9), 1.1f * s, rgb(0x7a6488));
    };
    wing(up * .8f, rgb(0x2a2034));
    for (float x : {-10.f, 4.f, 16.f}) line(P(x, 2), P(x + 5, 16), 2 * s, 1.5f * s, BLACK);
    oval(P(-2, -4), 26 * s, 11 * s, rgb(0x4a3550), 2 * min(1.f, s), 1, rot);
    oval(P(24, -9), 12 * s, 12 * s, rgb(0x5a4260), 2 * min(1.f, s));
    for (float k : {0.f, 1.f}) {  // feathered feelers
        V a = P(27, -18), m = P(34 + k * 14, -42), b = P(50 + k * 14, -48 + 3 * std::sin(T * 9 + k));
        bend(a, m, b, 2 * s, BLACK);
        for (int i = 2; i < 6; i++) { float t = i / 6.f; V q = mix(mix(a, m, t), mix(m, b, t), t); line(q, q + V{3 * s * face, -9 * s}, 1.2f * s, .8f * s, BLACK); }
    }
    oval(P(28, -11), 4.5f * s, 4.5f * s, GOLDL);
    wing(up, PLUM);
}

// A cymbal: `rx` small shows it nearly on edge. `side` is the way its hollow faces.
static void cymbal(V c, float rx, float ry, float side, float rot = 0) {
    V u = unit(rot);
    oval(c - u * (side * 8), rx, ry, GOLDD, 4, 1, rot);
    oval(c, rx, ry, GOLD, 3, 1, rot);
    for (float k : {.82f, .62f, .44f}) {
        std::vector<V> ring;
        for (int i = 0; i <= 30; i++) { V q = unit(2 * PI * i / 30); ring.push_back(c + u * (q.x * rx * k) + V{-u.y, u.x} * (q.y * ry * k)); }
        for (int i = 0; i < 30; i++) line(ring[i], ring[i + 1], 1.8f, 1.8f, GOLDD, 0, .7f);
    }
    oval(c + u * (side * rx * .08f), rx * .26f, ry * .24f, GOLDL, 2.5f, 1, rot);
    float g = -ry * .6f + std::fmod(T * ry * 1.4f, ry * 1.2f);
    oval(c + V{-u.y, u.x} * g, rx * .5f, ry * .07f, WHITE, 0, .65f, rot);
}

enum Who { HIM, COND, CELLO, HARP, FIDDLE };
enum Mood { PLAIN, SAD, OPEN, SHUT, SMILE, BLOW, GRIT };

struct Look { C skin, hair, coat; };
static Look looks(Who w) {
    return w == HIM ? Look{SKIN, GINGER, COAT} : w == COND ? Look{SKIN, GRAY, BLACK} : w == CELLO ? Look{SKIN2, BLACK, COAT}
         : w == HARP ? Look{SKIN, rgb(0x5a2c22), rgb(0x2f4a5c)} : Look{SKIN2, rgb(0x20141a), rgb(0x44304e)};
}

static void head(V c, Who who, V look, float tilt, Mood mood, float blush) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * x + w * y; };
    Look l = looks(who);
    C skin = mix(l.skin, rgb(0xe0503c), blush * .55f);
    if (who == HARP) { oval(P(0, -86), 38, 32, l.hair, 4); oval(P(0, -12), 84, 78, l.hair, 4); }
    if (who == COND) for (int i = 0; i < 13; i++) { float a = PI * (.86f + .107f * i); oval(P(std::cos(a) * 74, std::sin(a) * 66 - 4 + 3 * std::sin(T * 6 + i)), 30, 27, l.hair, 3); }
    for (float s : {-1.f, 1.f}) oval(P(s * 70, 8), 15, 21, skin, 3);
    oval(c, 70, 76, skin, 4, 1, tilt);
    if (who == HIM) {
        for (float s : {-1.f, 1.f}) for (int i = 0; i < 4; i++) oval(P(s * (62 - i * 3), -16 - i * 14.f), 17 - i, 15, l.hair, 2.5f);
        bend(P(-6, -74), P(-2, -112), P(22, -96), 4, l.hair);
        bend(P(8, -74), P(20, -100), P(36, -86), 3.5f, l.hair);
        oval(P(-24, -52), 16, 9, WHITE, 0, .45f);
    } else if (who == CELLO) {
        oval(P(-20, -48), 22, 12, WHITE, 0, .35f);
        for (float s : {-1.f, 1.f}) oval(P(s * 62, -12), 13, 24, l.hair, 3);
    } else if (who != COND)
        poly({P(-74, -4), P(-66, -54), P(-24, -82), P(32, -80), P(68, -52), P(76, -2), P(44, -34), P(8, -44), P(-30, -36), P(-52, -14)}, l.hair, 3);
    bool blink = std::fmod(T + int(who) * .9f, 2.9f) < .12f;
    bool wide = mood == OPEN || mood == BLOW;
    for (float s : {-1.f, 1.f}) {
        V e = P(s * 27, -8);
        if (mood == SHUT || blink) bend(e + V{-12, 2}, e + V{0, 10}, e + V{12, 2}, 3.5f, INK);
        else if (mood == SMILE) bend(e + V{-12, 5}, e + V{0, -11}, e + V{12, 5}, 4, INK);
        else {
            oval(e, 14, wide ? 18 : 14, WHITE, 2.5f);
            oval(e + look * 6, wide ? 5 : 7, wide ? 6 : 8, INK);
            oval(e + look * 6 + V{-2, -3}, 2.5f, 2.5f, WHITE);
        }
        float in = mood == SAD ? -14 : mood == GRIT ? 10 : wide ? -8 : 0, high = wide ? -48 : -34;
        bend(P(s * 42, -8 + high + 8), P(s * 27, -8 + high), P(s * 12, -8 + high + 8 + in), who == COND ? 6 : 4, who == COND ? rgb(0x8a8490) : mix(l.hair, INK, .3f));
        oval(P(s * 44, 24), 15, 10, RED, 0, .22f + blush * .4f);
    }
    oval(P(0, 14), who == HIM ? 19 : 12, who == HIM ? 16 : 14, mix(skin, rgb(0xd0603c), .28f), 3, 1, tilt);
    if (who == HIM) oval(P(-6, 9), 5, 4, WHITE, 0, .5f);
    C lip = rgb(0x7a2a30);
    if (mood == OPEN) oval(P(0, 50), 12, 17, rgb(0x5a1a22), 3);
    else if (mood == BLOW) oval(P(0, 48), 9, 9, rgb(0x5a1a22), 4);
    else if (mood == SMILE || mood == SHUT) { poly({P(-30, 38), P(30, 38), P(18, 56), P(0, 62), P(-18, 56)}, lip, 3.5f); line(P(-20, 42), P(20, 42), 4, 4, WHITE); }
    else if (mood == SAD) bend(P(-18, 54), P(0, 40), P(18, 54), 4, lip);
    else if (mood == GRIT) { box(c.x - 22, c.y + 40, c.x + 22, c.y + 54, WHITE, 3); line(P(-22, 47), P(22, 47), 2, 2, INK); }
    else bend(P(-16, 46), P(0, 54), P(16, 46), 4, lip);
}

struct Pose {
    V hip, neck, lhand, rhand;
    V lfoot{-55, 235}, rfoot{65, 235};  // from the hip
    float tilt = 0;
    V look{0, 0};
    Mood mood = PLAIN;
    float blush = 0, lbow = -1, rbow = 1;
    bool tie = true, sat = false;
};

// A figure about 560 units from feet to crown, drawn at `O` scaled `K`. `held` draws what goes between body and arms.
static void person(const Pose &q, Who who) {
    Look l = looks(who);
    V up = q.neck - q.hip;
    up = up * (1 / max(1.f, len(up)));
    V side{-up.y, up.x};
    float tall = len(q.neck - q.hip);
    auto B = [&](float along, float across) { return q.hip + up * along + side * across; };
    for (int s : {-1, 1}) {
        V top = B(6, s * 30.f), foot = q.hip + (s < 0 ? q.lfoot : q.rfoot);
        V knee = q.sat ? mix(top, foot, .5f) + V{s * 60.f, -40} : mix(top, foot, .5f) + V{s * 8.f, 0};
        line(top, knee, 28, 22, mix(l.coat, INK, .25f), 3.5f);
        line(knee, foot, 22, 15, mix(l.coat, INK, .25f), 3.5f);
        oval(foot + V{s * 16.f, 8}, 34, 15, BLACK, 3);
    }
    poly({B(0, -56), B(-92, -74), B(-30, -16), B(-92, 74), B(0, 56)}, l.coat, 3.5f);  // tails
    line(q.neck - up * 10, q.neck + up * 40, 24, 22, l.skin, 3);
    poly({B(tall + 4, -34), B(tall + 4, 34), B(tall - 34, 74), B(tall * .42f, 56), B(-10, 62), B(-10, -62), B(tall * .42f, -56), B(tall - 34, -74)}, l.coat, 4);
    poly({B(tall + 2, -32), B(tall + 2, 32), B(tall * .45f, 0)}, CREAM, 2.5f);
    for (float a : {.55f, .7f}) oval(B(tall * a, 0), 4, 4, mix(CREAM, INK, .5f));
    for (float s : {-1.f, 1.f}) {
        poly({B(tall + 14, s * 7), B(tall + 24, s * 40), B(tall - 10, s * 32)}, WHITE, 3);
        bend(B(tall - 6, s * 38), B(tall * .72f, s * 40), B(tall * .42f, s * 6), 4, mix(l.coat, WHITE, .22f));
    }
    if (q.tie) bowtie(B(tall - 2, 0), .7f);
    head(q.neck + up * 96, who, q.look, q.tilt, q.mood, q.blush);
    for (int s : {-1, 1}) {
        V sh = B(tall - 26, s * 58.f), h = s < 0 ? q.lhand : q.rhand;
        V el = joint(sh, h, 100, s < 0 ? q.lbow : q.rbow);
        line(sh, el, 27, 20, l.coat, 3.5f);
        V cuff = mix(el, h, .82f);
        line(el, cuff, 20, 15, l.coat, 3.5f);
        line(cuff, h, 12, 11, l.skin, 3);
        line(mix(el, h, .76f), cuff, 15, 15, WHITE, 2.5f);
        hand(h, el, l.skin);
    }
}

// Where everybody is: the feet line is 235 units times the scale below the hip.
static const V HIMAT{560, 930}, CONDAT{175, 1330}, HARPAT{165, 850}, FIDAT{925, 900}, CELAT{850, 1390};
constexpr float HK_ = 1, CK = .9f, BK = .68f, LK = .82f;

// His neck, in the world, and the bow tie's place on it.
static float bowDrop = 0;
static V collar() { return HIMAT + V{0, -168 + bowDrop}; }

static void stage() {
    box(-600, -600, 1700, 2600, WINED, 0);
    for (int i = -4; i < 14; i++) {  // curtain folds
        float x = i * 150.f;
        poly({{x, -600}, {x + 70, -600}, {x + 84 + 8 * std::sin(T * .9f + i), 760}, {x - 6, 760}}, WINE, 0);
        line({x + 30, -600}, {x + 34, 760}, 9, 9, mix(WINE, AMBER, .18f), 0);
    }
    for (int i = 0; i < 17; i++) {  // organ pipes over the curtain
        float x = 250 + i * 37.f, top = 230 + std::fabs(i - 8) * 24.f;
        line({x, top}, {x, 560}, 13, 13, i % 2 ? GOLDD : mix(GOLDD, GOLD, .5f), 2);
        oval({x, 520}, 6, 12, BLACK);
    }
    box(200, 556, 880, 600, WOOD, 4);
    box(-600, 760, 1700, 2600, WOOD, 0);
    for (int i = 0; i < 22; i++) {
        float y = 760 + i * i * 3.4f + i * 22.f;
        line({-600, y}, {1700, y}, 2, 2, WOODD, 0);
        for (int k = 0; k < 4; k++) { float x = hash(float(i), float(k)) * 1500 - 200; line({x, y}, {x, y + 26 + i * 6.f}, 2, 2, WOODD, 0); }
    }
    oval({560, 1165}, 250, 55, BLACK, 0, .35f);
    box(330, 1172, 800, 1232, WOODD, 4);
    poly({{330, 1172}, {370, 1140}, {770, 1140}, {800, 1172}}, mix(WOOD, AMBER, .25f), 4);
}

static void ray() {
    for (float k : {1.f, .65f, .35f})
        poly({{760 - 50 * k, -600}, {760 + 80 * k, -600}, {590 + 250 * k, 1165}, {520 - 250 * k, 1165}}, AMBER, 0, .07f);
    for (int i = 0; i < 34; i++) {
        float y = std::fmod(hash(float(i), 1) * 1500 - T * (8 + hash(float(i), 2) * 16) + 3000, 1500.f) - 300;
        float x = mix(760.f, 560.f, clamp01((y + 600) / 1765)) + (hash(float(i), 3) - .5f) * 300 + std::sin(T + i) * 12;
        oval({x, y}, 3.5f, 3.5f, CREAM, 0, .55f);
    }
}

static void stand(V p, float lamp) {
    line(p + V{0, 20}, p + V{0, 190}, 6, 6, BLACK);
    for (float s : {-40.f, 0.f, 40.f}) line(p + V{0, 180}, p + V{s, 214}, 6, 5, BLACK);
    poly({p + V{-66, -40}, p + V{58, -52}, p + V{70, 26}, p + V{-54, 40}}, CREAM, 4);
    for (int i = 0; i < 4; i++) line(p + V{-48, -22 + i * 15.f}, p + V{52, -33 + i * 15.f}, 1.5f, 1.5f, mix(CREAM, INK, .5f));
    if (lamp > 0) { line(p + V{40, -48}, p + V{74, -86}, 4, 4, GOLDD); oval(p + V{68, -88}, 34, 18, GOLD, 3, 1, .5f); }
}

static float beat() { return std::sin(T * 2 * PI * (T < 12 ? 1.5f : 2.2f)); }
static float loud() { return T < 17.0f ? .35f + .65f * at(9.8f, 14.6f) : T < 21.6f ? 0 : 1; }

static void harpist() {
    O = HARPAT, K = BK;
    poly({{60, -250}, {230, -170}, {195, 250}, {165, 250}}, GOLD, 4);
    poly({{60, -250}, {96, -262}, {150, -225}, {236, -192}, {230, -168}, {140, -200}}, GOLDL, 4);
    for (int i = 0; i < 9; i++) line({75 + i * 16.f, -236 + i * 9.f}, {165 + i * 3.f + 3 * loud() * std::sin(T * 40 + i), 230 - i * 8.f}, 1.4f, 1.4f, CREAM);
    box(-90, 40, 60, 66, WOODD, 4);
    for (float x : {-70.f, 40.f}) line({x, 66}, {x, 250}, 9, 8, WOODD, 3);
    Pose q;
    q.hip = {-20, 20}, q.neck = {-8 + 12 * loud() * beat(), -140};
    q.lhand = {80 + 24 * loud() * beat(), -90}, q.rhand = {128, -20 - 40 * loud() * beat()};
    q.sat = true, q.lfoot = {-30, 215}, q.rfoot = {70, 215};
    q.mood = loud() > .7f ? SHUT : PLAIN, q.tilt = .1f * beat() * loud();
    if (between(14.2f, 21.6f)) q.mood = OPEN, q.look = {1, 0}, q.lhand = {-80, -50}, q.rhand = {70, -50};
    if (T >= 21.6f) q.mood = SMILE, q.lhand = {-20 - 30 * std::fabs(beat()), -90}, q.rhand = {20 + 30 * std::fabs(beat()), -90}, q.lbow = 1, q.rbow = -1;
    person(q, HARP);
}

static void fiddler() {
    O = FIDAT, K = BK;
    float b = std::sin(T * (6 + 10 * loud())) * loud();
    Pose q;
    q.hip = {0, 20}, q.neck = {-12 - 14 * loud() * beat(), -140}, q.tilt = -.25f;
    bool play = T < 14.2f;
    q.lhand = play ? V{-130, -135} : V{-90, -70};
    q.rhand = play ? V{-10 + 60 * b, -95 - 20 * b} : V{80, -60};
    q.mood = play && loud() > .7f ? GRIT : PLAIN;
    if (between(14.2f, 21.6f)) q.mood = OPEN, q.look = {-1, 0};
    if (T >= 21.6f) q.mood = SMILE, q.lhand = {-24 - 30 * std::fabs(beat()), -90}, q.rhand = {24 + 30 * std::fabs(beat()), -90}, q.lbow = 1;
    q.rbow = -1;
    person(q, FIDDLE);
    if (T < 21.6f) {
        V n = q.lhand;
        line(n, n + V{96, -2}, 8, 8, WOODD, 3);
        oval(n + V{106, -6}, 46, 28, rgb(0xb8602a), 4, 1, -.1f);
        line(q.rhand + V{10, 6}, q.rhand + V{-110, -46}, 3.5f, 3.5f, CREAM, 2);
    }
}

static void cellist() {
    O = CELAT, K = LK;
    float b = std::sin(T * (5 + 8 * loud())) * loud();
    box(-40, 20, 110, 48, WOODD, 4);
    for (float x : {-20.f, 90.f}) line({x, 48}, {x, 230}, 10, 9, WOODD, 3);
    Pose q;
    q.hip = {20, 0}, q.neck = {44 + 10 * loud() * beat(), -155}, q.tilt = .12f;
    q.lhand = {-105, -150}, q.rhand = {-10 + 75 * b, 10};
    q.sat = true, q.lfoot = {-110, 215}, q.rfoot = {80, 215};
    q.mood = loud() > .7f ? GRIT : SHUT;
    if (between(14.2f, 21.6f)) q.mood = OPEN, q.look = {-1, -.6f}, q.rhand = {40, 10};
    if (T >= 21.6f) q.mood = SMILE, q.rhand = {70, -60 + 50 * beat()};
    person(q, CELLO);
    line({-105, -235}, {-80, -80}, 12, 14, WOODD, 3);
    oval({-105, -240}, 18, 18, WOODD, 3);
    oval({-70, -20}, 62, 70, rgb(0xa8522a), 4);
    oval({-58, 90}, 86, 94, rgb(0xa8522a), 4);
    line({-90, -170}, {-52, 130}, 3, 3, CREAM);
    line({-58, 180}, {-52, 225}, 5, 4, GOLDD);
    line(q.rhand, q.rhand + V{-190, -30}, 4, 4, CREAM, 2);
    hand(q.rhand, q.rhand + V{60, -50}, SKIN2);
}

static void conductor() {
    O = {}, K = 1;
    box(60, 1525, 300, 1600, WOODD, 4);
    box(50, 1505, 310, 1532, WINE, 4);
    O = CONDAT, K = CK;
    float a = beat(), l = loud();
    Pose q;
    q.hip = {0, -20}, q.neck = {16 + 14 * a * l, -195 - 6 * l * std::fabs(a)};
    q.lhand = {-110 - 30 * l * a, -190 - 80 * l * std::fabs(a)}, q.rhand = {150 + 20 * a, -230 - 100 * l * a};
    q.look = {1, -.4f}, q.mood = l > .8f ? OPEN : PLAIN;
    if (T < 2.0f) q.rhand = between(.45f, 1.55f) ? V{40, -60} : V{150, -250}, q.mood = T > .6f ? GRIT : PLAIN;  // the near arm is the big one
    if (between(10.45f, 11.25f)) q.rhand = {200, -90}, q.mood = GRIT;
    if (between(14.2f, 20.2f)) q.lhand = {-140, -320}, q.rhand = {150, -340 + (T < 17 ? 8 * std::sin(T * 34) : 0)}, q.mood = SHUT;
    if (between(20.2f, 20.9f)) q.lhand = mix(V{-140, -320}, V{-60, -80}, at(20.2f, 20.9f)), q.rhand = mix(V{150, -340}, V{80, -80}, at(20.2f, 20.9f)), q.mood = SMILE;
    if (between(20.9f, 21.9f)) {  // the bow to him: that was it
        float b = std::sin(PI * at(20.9f, 21.9f));
        q.neck = q.neck + V{80 * b, 60 * b}, q.tilt = .45f * b, q.lhand = {-30, -110}, q.rhand = q.neck + V{20, 90}, q.mood = SMILE;
    }
    if (T >= 21.9f) q.lhand = {6 - 30 * std::fabs(beat()), -110}, q.rhand = {46 + 30 * std::fabs(beat()), -110}, q.lbow = 1, q.rbow = -1, q.mood = SMILE;
    if (T >= 27.4f) q.tie = false;
    if (T >= 27.9f) q.mood = OPEN, q.look = T < 28.6f ? V{.6f, -1} : V{1, -.1f}, q.lhand = q.neck + V{-40, 80}, q.rhand = q.neck + V{170, 40}, q.lbow = 1, q.rbow = 1;
    person(q, COND);
    if (T < 14.2f) line(q.rhand, q.rhand + V{90, -50 - 20 * a}, 4, 2.5f, CREAM, 2);
    O = {}, K = 1;
    if (T >= 27.4f) {  // and the conductor's own tie has somewhere to be
        float f = at(27.5f, 29.0f);
        V from = CONDAT + (q.neck + V{0, 2}) * CK, over{540, 930}, palm = CONDAT + q.rhand * CK + V{8, -36};
        V p = mix(mix(from, over, f), mix(over, palm, f), f);
        float beating = 1 - at(28.9f, 29.2f);
        float open = 1 - beating * .55f * std::fabs(std::sin((T - 27.4f) * 11));
        bowtie(p, .8f, open);
    }
}

// Him: each wait a pose of its own, the cymbals wherever his hands are.
static void himself() {
    O = HIMAT, K = HK_;
    Pose q;
    q.hip = {0, 0}, q.neck = {0, -170}, q.tie = false;
    float cl = 0, rx = 46, ry = 118;  // where the cymbals are: 0 held, 1 put down
    V lh{-170, -40}, rh{170, -40};
    if (T < 2.0f) {
        float a = at(0, .65f), back = at(1.15f, 1.9f);
        float gap = mix(mix(262.f, 96.f, a * a), 150.f, back);
        lh = {-gap, mix(-130.f, 20.f, back)}, rh = {gap, mix(-130.f, 20.f, back)};
        q.mood = T < .7f ? SHUT : OPEN, q.blush = at(.8f, 1.5f), q.look = {T < .7f ? 0.f : -1.f, T > 1.5f ? .8f : .2f};
        q.neck = {0, -170 + 26 * back}, ry = 122, rx = 54;
    } else if (T < 4.9f) {  // the bare collar: he feels for it, and pulls the jacket shut
        cl = 1;
        float a = at(3.65f, 4.0f), b = at(4.35f, 4.7f);
        lh = mix(mix(V{-120, 20}, V{-18, -150}, a), V{-6, -118}, b);
        rh = mix(mix(V{120, 20}, V{24, -150 + 9 * std::sin(T * 11)}, a), V{6, -122}, b);
        q.lbow = 1, q.rbow = -1;
        q.mood = SAD, q.tilt = .12f * std::sin(T * 2.4f), q.look = {T < 4.0f ? -.9f : .2f, T < 4.0f ? .2f : 1};
    } else if (T < 7.4f) {  // counting on his fingers
        cl = 1;
        int n = int((T - 4.9f) * 3.2f);
        float tap = std::fmod((T - 4.9f) * 3.2f, 1.f) < .5f ? 0.f : 1.f;
        lh = {-160, -150}, rh = {-104.f + 34 * tap, -172.f + 18 * (n % 4)};
        q.rbow = -1;
        q.tilt = -.18f + .05f * (n % 2), q.look = {-.4f, -.9f}, q.neck = {-12, -170}, q.lfoot = {-55, 235}, q.rfoot = {40, 235};
    } else if (T < 9.8f) {  // breathing on one and polishing it
        rx = 108, ry = 112;
        lh = {-76, -60};
        float rub = at(8.2f, 8.5f);
        rh = mix(V{120, -10}, V{-60 + 46 * std::cos(T * 13), -70 + 40 * std::sin(T * 13)}, rub);
        q.neck = {-34, -148}, q.tilt = -.2f, q.mood = rub > .5f ? SMILE : BLOW, q.look = {-1, .7f};
    } else if (T < 11.4f) {  // up far too early, and pushed down again
        float up = at(10.0f, 10.3f), down = at(10.65f, 11.0f);
        float s = up * (1 - down);
        lh = mix(V{-150, 40}, V{-190, -300}, s), rh = mix(V{150, 40}, V{190, -300}, s);
        q.hip = {0, -34 * s + 30 * down}, q.neck = q.hip + V{14 * down, -170 + 26 * down};
        q.mood = down > .4f ? SAD : OPEN, q.blush = down, q.look = {-1, .3f * down};
    } else if (T < 14.2f) {  // nearly there: rocking with the music, eyes on the baton
        float a = at(11.6f, 14.2f);
        lh = {-130 - 80 * a, -60 - 100 * a}, rh = {130 + 80 * a, -60 - 100 * a};
        q.neck = {10 * beat(), -170 - 8 * a}, q.mood = GRIT, q.look = {-1, .2f}, q.tilt = .06f * beat();
    } else if (T < 16.45f) {  // arms out
        float a = at(14.2f, 14.6f);
        lh = mix(V{-210, -160}, V{-262, -190}, a), rh = mix(V{210, -160}, V{262, -190}, a);
        q.mood = T < 15.6f ? GRIT : OPEN, q.neck = {0, -185}, q.look = {T < 15.5f ? 0.f : -1.f, T < 15.5f ? 0.f : .1f};
        ry = 140, rx = 58, q.lfoot = {-90, 235}, q.rfoot = {90, 235};
    } else if (T < 19.4f) {  // the rush, and a finger's width
        float a = at(16.6f, 16.95f);
        float gap = mix(262.f, 75.f, a * a) + (T > 16.95f && T < 17.4f ? 2 * std::sin(T * 60) : 0);
        lh = {-gap, -72}, rh = {gap, -72};
        ry = 112, rx = mix(58.f, 22.f, a), q.neck = {0, -175}, q.mood = a < 1 ? GRIT : OPEN, q.lfoot = {-90, 235}, q.rfoot = {90, 235};
        q.look = {a < 1 ? 0.f : -.7f + .3f * at(18.2f, 18.5f), a < 1 ? 0.f : .2f}, q.blush = .5f * at(17.4f, 19.0f);
    } else if (T < 21.6f) {  // letting the moth go
        float a = at(19.4f, 20.6f);
        lh = mix(V{-75, -72}, V{-160, -10}, a), rh = mix(V{75, -72}, V{160, -10}, a);
        ry = 112, rx = mix(22.f, 56.f, a), q.look = {.4f * a, -1 + at(20.9f, 21.2f) * 1.2f}, q.mood = T < 20.6f ? OPEN : SMILE, q.tilt = .12f * a;
    } else {  // the bow, and then what is on his collar
        cl = 1;
        float b = std::sin(PI * at(21.8f, 23.0f)), look = at(23.7f, 24.1f);
        q.neck = {0, -170 + 62 * b}, lh = {-130, -10 + 30 * b}, rh = {130, -10 + 30 * b};
        q.mood = T < 23.5f ? SHUT : SMILE, q.look = {0, look * (1 - at(24.8f, 25.2f))};
        q.tilt = .08f * std::sin(T * 2.2f);
        if (T >= 25.4f) lh = {-150, -80 - 24 * std::sin(T * 3)}, rh = {44, -96};
    }
    q.lhand = lh, q.rhand = rh;
    bowDrop = q.neck.y + 170;
    person(q, HIM);
    if (cl < .5f) {
        cymbal(q.lhand + V{rx * .35f, 0}, rx, ry, 1, T < 7.4f || T >= 9.8f ? 0 : -.2f);
        cymbal(q.rhand - V{rx * .35f, 0}, rx, ry, -1);
        hand(q.lhand - V{14, 0}, q.lhand - V{80, -30}, SKIN);
        if (!between(7.4f, 9.8f)) hand(q.rhand + V{14, 0}, q.rhand + V{80, 30}, SKIN);
        else { oval(q.rhand, 34, 24, WHITE, 3, 1, T * 4); hand(q.rhand + V{14, -8}, q.rhand + V{80, 30}, SKIN); }
    }
    if (between(17.85f, 19.2f)) {  // one drop, all the way down
        float f = at(17.85f, 19.2f);
        V d = q.neck + V{58 - 8 * f, -140 + 92 * f};
        poly({d + V{0, -20}, d + V{9, -2}, d + V{-9, -2}}, rgb(0xbfe6f4), 0);
        oval(d, 10, 11, rgb(0xbfe6f4), 2.5f);
    }
    O = {}, K = 1;
    if (cl > .5f && T < 21.6f) { cymbal({372, 1096}, 40, 66, 1, -.3f); cymbal({748, 1096}, 40, 66, -1, .3f); }
}

// The front row, from behind, with the hat.
static void lady() {
    float grab = at(14.3f, 14.6f) * (1 - at(21.4f, 21.8f)), clap = at(21.7f, 22.0f);
    V p{660, 1770 - 16 * clap * std::fabs(beat())};
    oval(p + V{0, 250}, 230, 190, rgb(0x2f6a70), 4);
    oval(p, 96, 100, rgb(0x6a3424), 4);
    oval(p + V{0, -58}, 190, 46, rgb(0xd8486a), 4, 1, .05f * grab);
    oval(p + V{0, -92}, 92, 58, rgb(0xd8486a), 4);
    line(p + V{-86, -76}, p + V{86, -74}, 12, 12, CREAM, 3);
    for (int i = 0; i < 3; i++) bend(p + V{60, -100}, p + V{110 + i * 30.f, -200 + i * 16.f}, p + V{150 + i * 34.f, -170 + i * 40.f + 6 * std::sin(T * 3 + i)}, 9, CREAM);
    for (float s : {-1.f, 1.f}) {
        V h = mix(p + V{s * 190, 330}, p + V{s * 176, -52}, grab);
        if (clap > 0) h = p + V{150 + s * (16 + 26 * std::fabs(beat())), 40};
        bend(p + V{s * 170, 220}, p + V{s * 290, 130}, h, 30, rgb(0x2f6a70));
        hand(h, p + V{s * 250, 120}, SKIN);
    }
}

// Where the moth is in the wide world: perched with shut wings, or on its way between perches.
static void theMoth() {
    O = {}, K = 1;
    V harp = HARPAT + V{96, -268} * BK, bald = CELAT + V{52, -346} * LK, lamp{818, 915};
    auto fly = [&](V a, V b, float t0, float t1, float s, float lift) {
        float f = at(t0, t1);
        V p = mix(a, b, f) + V{0, -lift * std::sin(PI * f) + 16 * std::sin(T * 23)};
        moth(p, s, .5f + .5f * std::sin(T * 34), b.x >= a.x ? 1.f : -1.f);
    };
    if (between(16.45f, 19.2f)) {  // the ray finds it, so that it reads against the dark coat
        float a = at(16.6f, 16.95f);
        V p = HIMAT + V{83 - mix(262.f, 75.f, a * a), -100};
        oval(p, 58, 48, AMBER, 0, .3f);
        oval(p, 42, 34, AMBER, 0, .4f);
    }
    if (between(16.45f, 19.2f))  // rides the left one's inner side, so that its feelers meet the other rim
        moth(HIMAT + V{83 - mix(262.f, 75.f, at(16.6f, 16.95f) * at(16.6f, 16.95f)), -100}, .74f, between(17.3f, 17.55f) || between(18.4f, 18.6f) ? .45f : .03f);
    if (T < 6.0f) moth(harp, .8f, .04f * (1 + std::sin(T * 3)));
    else if (T < 7.4f) fly(harp, bald, 6.0f, 7.4f, .85f, 520);
    else if (T < 9.8f) moth(bald, .75f, between(8.6f, 8.9f) ? .5f : .03f, -1);
    else if (T < 10.8f) fly(bald, lamp, 9.8f, 10.8f, .75f, 130);
    else if (T < 12.6f) moth(lamp, .75f, .04f, -1);
    else if (T < 15.0f) fly(lamp, {318, 640}, 12.6f, 15.0f, .9f, 190);
}

// The moth after its moment: up the ray, down again, and at last seen from the front.
static void mothAfter() {
    O = {}, K = 1;
    if (between(19.2f, 23.2f)) {
        V a = HIMAT + V{8, -100}, top{700, 300}, land = collar();
        V p = T < 21.2f ? mix(mix(a, V{420, 380}, at(19.2f, 21.2f)), mix(V{420, 380}, top, at(19.2f, 21.2f)), at(19.2f, 21.2f))
                        : mix(mix(top, V{900, land.y + 30}, at(21.6f, 23.2f)), mix(V{900, land.y + 30}, land + V{0, 8}, at(21.6f, 23.2f)), at(21.6f, 23.2f));
        float near = at(22.3f, 23.0f);  // small and low-winged at the collar, clear of the face
        moth(p + V{18 * std::sin(T * 7), 14 * std::sin(T * 19)} * (1 - near), mix(mix(.74f, .95f, at(19.2f, 19.8f)), .55f, near), (.5f + .5f * std::sin(T * 30)) * (1 - .8f * near), T < 21.2f ? 1.f : -1.f);
    }
    if (T >= 23.2f) {
        float pulse = T < 24.4f ? .72f + .28f * std::fabs(std::cos((T - 23.2f) * 7 * (1 - at(23.9f, 24.4f)))) : 1 - .12f * std::pow(std::max(0.f, std::sin(T * 2.6f)), 8.f);
        float s = .92f;
        V c = collar();
        bowtie(c, s, pulse);
        for (float d : {-1.f, 1.f}) bend(c + V{d * 4, -12}, c + V{d * 10, -30}, c + V{d * 24, -34 + 3 * std::sin(T * 5 + d)}, 1.8f, BLACK);
    }
}

static void everyone() {
    stage();
    ray();
    harpist();
    fiddler();
    O = {}, K = 1;
    himself();
    stand({760, 1000}, 1);
    cellist();
    conductor();
    O = {}, K = 1;
    theMoth();
    mothAfter();
    lady();
    if (between(.45f, 1.55f)) {  // the flat hand: not yet
        O = {}, K = 1;
        float a = at(.45f, .68f) * (1 - at(1.3f, 1.55f));
        V w = mix(V{60, 1900}, V{330, 1290}, a) + V{0, -16 * std::sin(PI * at(.68f, .95f))};
        line(w + V{-260, 420}, w + V{-30, 70}, 92, 60, BLACK, 4);
        line(w + V{-40, 90}, w + V{-10, 30}, 58, 54, WHITE, 4);
        for (int i = 0; i < 4; i++) line(w + V{-30.f + 34 * i, -40}, w + V{-44.f + 46 * i, -176 + 18.f * std::fabs(i - 1.3f)}, 19, 17, SKIN, 3.5f);
        line(w + V{40, 20}, w + V{132, -56}, 24, 18, SKIN, 3.5f);
        oval(w + V{20, -18}, 70, 66, SKIN, 3.5f);
        bend(w + V{-20, -36}, w + V{18, 6}, w + V{66, -8}, 3, mix(SKIN, INK, .35f));
    }
    if (T >= 21.6f) for (int i = 0; i < 46; i++) {  // flowers for a silence
        float t = T - 21.7f - hash(float(i), 7) * 6;
        if (t < 0 || t > 3) continue;
        V p{hash(float(i), 8) * 1100 - 20, 1900 - 900 * t + 330 * t * t - hash(float(i), 9) * 200};
        if (std::fabs(p.x - 560) < 210 && p.y < 1400) p.x += p.x < 560 ? -240 : 240;
        if (std::fabs(p.x - 175) < 150 && p.y < 1500) p.x += 260;
        line(p, p + V{14, 50}, 4, 3, rgb(0x4f7a3a));
        for (int k = 0; k < 5; k++) oval(p + unit(k * 1.257f + t * 3) * 14, 13, 13, i % 3 ? RED : CREAM, 2);
        oval(p, 8, 8, GOLD);
    }
}

// His sheet of music, close: page after page of nothing, and then the one note.
static void sheet(float t, bool fromStart) {
    O = {}, K = 1;
    box(-100, -100, 1200, 2100, WOODD, 0);
    oval({540, 980}, 760, 900, AMBER, 0, .12f);
    auto page = [&](float dx, bool noted) {
        box(120 + dx, 430, 940 + dx, 1500, CREAM, 6);
        for (int s = 0; s < 4; s++) {
            float y = 600 + s * 230.f;
            for (int i = 0; i < 5; i++) line({180 + dx, y + i * 24.f}, {880 + dx, y + i * 24.f}, 2.5f, 2.5f, mix(CREAM, INK, .6f));
            if (!noted || s != 1) box(470 + dx, y + 24, 590 + dx, y + 46, INK, 0);  // a whole bar's rest
        }
        if (noted) {
            V c{540 + dx, 878};
            oval(c, 74, 54, BLACK, 0, 1, -.35f);
            line(c + V{66, -18}, c + V{66, -250}, 12, 12, BLACK);
            float grow = fromStart ? at(2.9f, 3.25f) : at(13.4f, 13.6f);
            for (int i = 0; i < int(56 * grow); i++) {
                auto R = [&](int k) { float a = -2 + k * .13f; return c + V{std::cos(a) * (170 + k * .5f), -40 + std::sin(a) * (200 - k * .4f)}; };
                line(R(i), R(i + 1), 13, 13, RED);
            }
        }
    };
    float f = fromStart ? t * 4.2f : t * 6.5f;
    int n = min(3, int(f));
    float turn = smooth(.45f, 1, f - n);
    if (n < 3) page(0, n == 2);
    else page(0, true);
    if (n < 3) page(-1000 * turn, false);
    V tip = fromStart ? V{860 - 20 * std::sin(T * 3), 1440}
                      : mix(V{860, 1440}, V{700, 1010}, at(13.1f, 13.55f));  // frozen at the ring's edge
    line({1160, 1940}, tip + V{90, 120}, 100, 70, COAT, 4);
    line(tip + V{100, 130}, tip + V{30, 40}, 58, 50, SKIN, 3);
    Z = 3.4f, CX = 540 - (tip.x - 540) / Z + (tip.x - 540), CY = 960 - (tip.y - 960) / Z + (tip.y - 960);
    hand(tip, tip + V{60, 80}, SKIN);
    CX = 540, CY = 960, Z = 1;
}

// Close on the left cymbal: the moth, warm and small, folds its wings.
static void nest() {
    O = {}, K = 1;
    box(-100, -100, 1200, 2100, WINED, 0);
    oval({560, 900}, 620, 760, AMBER, 0, .14f);
    float push = at(15.0f, 16.6f);
    cymbal({540, 1050}, 420 + 20 * push, 640 + 30 * push, 1);
    float land = at(15.0f, 15.5f);
    V p = mix(V{800, 500}, V{520, 1010}, land) + V{0, 10 * (1 - land) * std::sin(T * 25)};
    oval(p + V{0, 62}, 170 * land, 30, GOLDD, 0, .7f);
    moth(p, 4.2f, land < 1 ? .5f + .5f * std::sin(T * 30) : 1 - at(15.5f, 15.95f), 1);
    if (T > 15.95f) oval(p + V{118, -46}, 9, 9, WHITE, 0, .9f);
}

static void frame() {
    float x = 540, y = 960, z = 1;
    auto cam = [&](float t0, float t1, V a, float za, V b, float zb) {
        float f = at(t0, t1);
        x = mix(a.x, b.x, f), y = mix(a.y, b.y, f), z = mix(za, zb, f);
    };
    if (T < 2.0f) cam(.6f, 1.8f, {540, 760}, 1.75f, {430, 960}, 1.22f);
    else if (T < 3.35f) { sheet(T - 2.0f, true); return; }
    else if (T < 4.9f) cam(3.9f, 4.4f, {560, 800}, 2.2f, {540, 900}, 1.08f);
    else if (T < 7.4f) cam(5.9f, 6.5f, {550, 800}, 1.8f, {520, 800}, 1.12f);
    else if (T < 9.8f) cam(7.4f, 9.8f, {560, 900}, 1.45f, {600, 920}, 1.3f);
    else if (T < 11.4f) cam(10.4f, 10.9f, {520, 860}, 1.25f, {450, 940}, 1.12f);
    else if (T < 11.9f) cam(11.4f, 11.9f, {200, 800}, 2.3f, {200, 790}, 2.5f);
    else if (T < 12.4f) cam(11.9f, 12.4f, {840, 1260}, 2.1f, {840, 1250}, 2.3f);
    else if (T < 12.9f) cam(12.4f, 12.9f, {900, 830}, 2.4f, {900, 820}, 2.6f);
    else if (T < 14.2f) { sheet(T - 12.9f, false); return; }
    else if (T < 15.0f) cam(14.2f, 15.0f, {540, 980}, 1.0f, {540, 940}, 1.08f);
    else if (T < 15.95f) { nest(); return; }
    else if (T < 16.45f) cam(15.95f, 16.45f, {560, 668}, 4.6f, {556, 666}, 5.1f);
    else if (T < 16.75f) cam(16.45f, 16.75f, {560, 800}, 1.5f, {560, 800}, 1.65f);
    else if (T < 17.85f) cam(16.9f, 17.85f, {560, 850}, 5.6f, {562, 848}, 6.2f);
    else if (T < 19.2f) cam(17.85f, 19.2f, {560, 720}, 2.9f, {560, 700}, 3.4f);
    else if (T < 20.2f) cam(19.2f, 20.2f, {500, 760}, 1.2f, {530, 620}, 1.15f);
    else if (T < 21.6f) cam(20.2f, 21.6f, {230, 1100}, 1.95f, {260, 1100}, 1.85f);
    else if (T < 23.4f) cam(21.6f, 23.4f, {540, 970}, 1.0f, {550, 860}, 1.3f);
    else if (T < 25.4f) cam(23.4f, 24.6f, {560, 780}, 2.0f, {560, 790}, 3.0f);
    else if (T < 27.3f) cam(25.4f, 27.3f, {470, 950}, 1.22f, {440, 950}, 1.18f);
    else cam(27.4f, 29.8f, {390, 900}, 1.3f, {375, 890}, 1.42f);
    CX = x, CY = y, Z = z;
    everyone();
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        C c = img[i];
        float light = 1.09f - .3f * smooth(300, 1400, len(V{x, y} - V{540, 800}));
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .05f;
        out[3 * i] = (unsigned char)(clamp01(c.r * light + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(c.g * light + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(c.b * light + g * .8f) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
