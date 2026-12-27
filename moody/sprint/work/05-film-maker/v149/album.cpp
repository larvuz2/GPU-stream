// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V149, "Who took this picture?": our own flat gouache painter. Usage: album FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// A child leafs through a family album on a porch. Every photo carries, along its lower edge, the shadow of whoever
// took it. World units are screen pixels at rest; `O` and `K` place a drawing, `CX`, `CY`, `Z` are the camera, and
// `CL`..`CB` clip in screen pixels so a photo stays inside its frame.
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
static int CL = 0, CT = 0, CR = W - 1, CB = H - 1;

static float T = 0, CX = 540, CY = 960, Z = 1, K = 1, HK = 1;
static V HA{870, 900}, HD{870, 900};
static V O{0, 0};
static float SX = 1, HINGE = 0;
static V S(V p) { p = O + p * K; p.x = HINGE + (p.x - HINGE) * SX; if (HK != 1) p = HD + (p - HA) * HK; return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }
static const C INK{.17f, .13f, .2f};

// Fills a polygon given in screen pixels, four scan lines to a pixel.
static void raw(const std::vector<V> &v, C paint, float a) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(CL, int(lo.x - 2)), x1 = min(CR, int(hi.x + 2));
    int y0 = max(CT, int(lo.y - 2)), y1 = min(CB, int(hi.y + 2));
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

static const C CREAM = rgb(0xfaf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd8322e), MUST = rgb(0xf2b632), PLUM = rgb(0x6e4a78),
               SKIN = rgb(0xf0b48c), HAIR = rgb(0x3a2430), GRAY = rgb(0xd3ced6), STRAW = rgb(0xe8c070), WOOD = rgb(0x8a5636),
               TEAL = rgb(0x2f7f86), PAGE = rgb(0xf3e6c8), LEAF = rgb(0x5d8f52), DOG = rgb(0xc0844a);

// The elbow or knee between `a` and `b` for a limb of two halves `l` long, bowing to the side `s`.
static V joint(V a, V b, float l, float s) {
    V d = b - a;
    float dist = max(1.f, len(d));
    float h = dist < 2 * l ? std::sqrt(l * l - dist * dist / 4) : 0;
    return mix(a, b, .5f) + V{-d.y / dist, d.x / dist} * (h * s);
}

static void hand(V p, V from, C skin, float s = 1) {
    V u = p - from;
    u = u * (1 / max(1.f, len(u)));
    V n{-u.y, u.x};
    for (int i = -1; i <= 1; i++) line(p + n * (i * 11.f * s), p + u * ((34.f - std::abs(i) * 5) * s) + n * (i * 14.f * s), 7.5f * s, 7 * s, skin, 2.5f);
    line(p - n * (10 * s), p + u * (8 * s) - n * (30 * s), 9 * s, 7 * s, skin, 2.5f);
    oval(p + u * (7 * s), 21 * s, 18 * s, skin, 0, 1, std::atan2(u.y, u.x));
}

enum Mouth { SMILE, O_OPEN, FLAT, GRIN };

// A face of half width 100 around `c`, sized by `r`; `who` 0 grandmother, 1 child.
static void face(V c, float r, int who, V look, float tilt, Mouth mouth, float brow = 0) {
    float s = r / 100;
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * s) + w * (y * s); };
    if (who == 0) {
        oval(P(-86, -34), 44 * s, 44 * s, GRAY, 4);
        oval(P(92, -30), 40 * s, 40 * s, GRAY, 4);
    } else
        poly({P(-112, -20), P(-90, -92), P(-20, -122), P(64, -108), P(112, -40), P(116, 66), P(76, 70), P(-76, 70), P(-116, 66)}, HAIR, 4);
    for (float k : {-1.f, 1.f}) oval(P(k * 96, 12), 18 * s, 24 * s, SKIN, 3);
    oval(c, 100 * s, 104 * s, SKIN, 4, 1, tilt);
    if (who == 0) poly({P(-100, -12), P(-86, -74), P(-30, -106), P(40, -104), P(90, -70), P(102, -10), P(64, -52), P(10, -66), P(-24, -50), P(-70, -46)}, GRAY, 3);
    else poly({P(-104, -6), P(-92, -74), P(-30, -110), P(46, -106), P(96, -66), P(106, -4), P(76, -46), P(46, -34), P(20, -54), P(-14, -36), P(-44, -52), P(-76, -30)}, HAIR, 3);
    bool blink = std::fmod(T + who * 1.3f, 2.9f) < .12f;
    for (float k : {-1.f, 1.f}) {
        V e = P(k * 38, -2);
        if (blink || (who == 0 && mouth == GRIN)) bend(e + V{-17 * s, 3 * s}, e + V{0, -14 * s}, e + V{17 * s, 3 * s}, 4.5f * s, INK);
        else {
            oval(e, 19 * s, 21 * s, WHITE, 2.5f);
            oval(e + look * (7 * s), 11 * s, 12 * s, INK);
            oval(e + look * (7 * s) + V{-3 * s, -5 * s}, 4.5f * s, 4.5f * s, WHITE);
        }
        bend(P(k * 62, -32), P(k * 40, -48 - brow * 18), P(k * 16, -34 - brow * 8), 4.5f * s, who == 0 ? rgb(0x8a8290) : HAIR);
        oval(P(k * 62, 34), 19 * s, 12 * s, RED, 0, .25f);
        if (who == 0) {
            bend(P(k * 68, -6), P(k * 76, -2), P(k * 84, -12), 2 * s, rgb(0x9a5a4a));
            for (int i = 0; i < 20; i++) line(e + unit(i * PI / 10) * (31 * s), e + unit((i + 1) * PI / 10) * (31 * s), 2.6f * s, 2.6f * s, rgb(0x5a3a2a));
        }
    }
    if (who == 0) bend(P(-8, -6), P(0, -12), P(8, -6), 3 * s, rgb(0x5a3a2a));
    bend(P(-4, 10), P(14, 30), P(-6, 33), 4 * s, mix(SKIN, INK, .4f));
    if (mouth == O_OPEN) oval(P(0, 62), 16 * s, 20 * s, rgb(0x6a2028), 3);
    else if (mouth == GRIN) poly({P(-34, 52), P(34, 52), P(20, 76), P(0, 82), P(-20, 76)}, rgb(0x6a2028), 3);
    else if (mouth == FLAT) line(P(-18, 62), P(18, 60), 4 * s, 4 * s, rgb(0x8a3030));
    else bend(P(-28, 56), P(0, 76), P(28, 56), 5 * s, rgb(0x8a3030));
}

// A straw hat with a red band; `p` is the middle of the brim, `w` half its width.
static void hat(V p, float w, float rot = 0) {
    float s = w / 150;
    V u = unit(rot), v{-u.y, u.x};
    auto P = [&](float x, float y) { return p + u * (x * s) + v * (y * s); };
    oval(p, 150 * s, 34 * s, STRAW, 4, 1, rot);
    poly({P(-70, -4), P(-66, -52), P(-40, -78), P(0, -86), P(40, -78), P(66, -52), P(70, -4), P(30, 10), P(-30, 10)}, STRAW, 4);
    poly({P(-69, -30), P(-30, -18), P(30, -18), P(69, -30), P(70, -4), P(30, 12), P(-30, 12), P(-70, -4)}, RED, 2.5f);
    for (int i = -4; i <= 4; i++) line(P(i * 30.f - 8, 18), P(i * 30.f + 8, 22), 2 * s, 2 * s, mix(STRAW, INK, .3f));
}

// The camera in grandmother's hand, `s` its size.
static void camera(V p, float s) {
    poly({p + V{-60, -38} * s, p + V{60, -38} * s, p + V{60, 40} * s, p + V{-60, 40} * s}, rgb(0x4a3a38), 4);
    box(p.x - 60 * s, p.y - 52 * s, p.x + 60 * s, p.y - 36 * s, rgb(0xc8c0b8), 3);
    box(p.x + 20 * s, p.y - 66 * s, p.x + 46 * s, p.y - 50 * s, rgb(0xc8c0b8), 3);
    oval(p + V{-6, 4} * s, 30 * s, 30 * s, rgb(0xc8c0b8), 3);
    oval(p + V{-6, 4} * s, 19 * s, 19 * s, rgb(0x22303c), 2);
    oval(p + V{-13, -3} * s, 6 * s, 6 * s, WHITE);
}

// The wave both the shadow and grandmother make.
static float wave(float t) { return -PI / 2 + .55f * std::sin(2 * PI * 1.1f * t); }

// The photographer's shadow on the lower edge of a photo, in photo units; `lift` raises the right arm into a wave.
static void shadow(C ground, float lift, float ang) {
    C d{ground.r * .46f, ground.g * .44f, ground.b * .6f};
    auto O1 = [&](V c, float rx, float ry) { oval(c, rx, ry, d); };
    poly({{372, 1012}, {392, 905}, {440, 862}, {560, 862}, {608, 905}, {628, 1012}}, d, 0);
    O1({500, 835}, 60, 62);
    O1({500, 800}, 160, 34);
    O1({500, 772}, 74, 58);
    line({415, 900}, {258, 900}, 34, 27, d);
    line({258, 900}, {418, 808}, 27, 21, d);
    O1({420, 808}, 30, 27);
    V el = mix(V{742, 900}, V{716, 868}, lift);
    V h = mix(V{582, 808}, el + unit(ang) * 165, lift);
    O1(mix(V{580, 808}, h, lift), 30, 27);
    line({585, 900}, el, 34, 26, d);
    line(el, h, 26, 19, d);
    if (lift > .5f) {
        V n = unit(ang + PI / 2);
        O1(h + unit(ang) * 14, 30, 30);
        for (int i = -2; i <= 2; i++) line(h + n * (i * 8.f), h + unit(ang + i * .28f) * 66, 9, 8, d);
    }
}

// One of the family as they stand in a photo, feet at `f`, height `h`: 0 mother, 1 uncle, 2 dog, 3 the child.
static void relative(V f, float h, int who, float jump = 0) {
    float s = h / 300;
    f.y -= jump;
    auto P = [&](float x, float y) { return f + V{x * s, y * s}; };
    oval(P(0, jump / s), 80 * s, 16 * s, INK, 0, .18f);
    if (who == 2) {
        for (float x : {-55.f, -20.f, 35.f, 65.f}) line(P(x, -60), P(x, -4), 14 * s, 11 * s, DOG, 3);
        oval(P(0, -80), 90 * s, 46 * s, DOG, 3.5f);
        line(P(-80, -100), P(-116, -160), 11 * s, 6 * s, DOG, 3);
        oval(P(62, -160), 60 * s, 54 * s, DOG, 3.5f);
        for (float k : {-1.f, 1.f}) oval(P(62 + k * 62, -150), 24 * s, 60 * s, mix(DOG, INK, .35f), 3, 1, -k * .5f);
        oval(P(66, -138), 30 * s, 22 * s, CREAM, 2.5f);
        oval(P(68, -150), 11 * s, 9 * s, INK);
        for (float k : {-1.f, 1.f}) oval(P(62 + k * 22, -180), 7 * s, 9 * s, INK);
        poly({P(56, -124), P(78, -124), P(70, -98)}, RED, 2);
        return;
    }
    float tall = who == 3 ? .72f : 1;
    C cloth = who == 0 ? rgb(0x4a78c0) : who == 1 ? rgb(0x4f8a56) : MUST;
    for (float k : {-1.f, 1.f}) line(P(k * 22, -110 * tall), P(k * 30, -6), 16 * s, 12 * s, who == 0 ? SKIN : rgb(0x3c4260), 3);
    for (float k : {-1.f, 1.f}) line(P(k * 34, -6), P(k * 50, -4), 11 * s, 11 * s, rgb(0x3a2a30), 2);
    for (float k : {-1.f, 1.f}) line(P(k * 46, -200 * tall), P(k * (who == 1 ? 92 : 80), -120 * tall), 17 * s, 11 * s, cloth, 3);
    if (who == 0) poly({P(-40, -222), P(40, -222), P(72, -80), P(-72, -80)}, cloth, 3.5f);
    else poly({P(-50, -222 * tall), P(50, -222 * tall), P(44, -100 * tall), P(-44, -100 * tall)}, cloth, 3.5f);
    V c = P(0, -222 * tall - 62);
    if (who == 0)
        for (float k : {-1.f, 1.f})
            for (int i = 0; i < 4; i++) oval(c + V{k * (70.f + i * 9), 10.f + i * 30} * s, 19 * s, 21 * s, rgb(0x8a3a28), 3);
    oval(c, 68 * s, 70 * s, SKIN, 3.5f);
    if (who == 1) poly({c + V{-68, -10} * s, c + V{-52, -52} * s, c + V{-20, -68} * s, c + V{24, -68} * s, c + V{56, -48} * s, c + V{68, -10} * s, c + V{40, -40} * s, c + V{-40, -40} * s}, rgb(0x5a3020), 3);
    else poly({c + V{-70, 0} * s, c + V{-54, -54} * s, c + V{0, -76} * s, c + V{54, -54} * s, c + V{70, 0} * s, c + V{30, -36} * s, c + V{-30, -36} * s}, who == 0 ? rgb(0x8a3a28) : HAIR, 3);
    for (float k : {-1.f, 1.f}) { oval(c + V{k * 24, -8} * s, 9 * s, 11 * s, INK); oval(c + V{k * 21, -12} * s, 3 * s, 3 * s, WHITE); }
    if (who == 1) {
        oval(c + V{0, 8} * s, 13 * s, 11 * s, mix(SKIN, RED, .25f), 2);
        for (float k : {-1.f, 1.f}) line(c + V{0, 28} * s, c + V{k * 66, 14} * s, 17 * s, 4 * s, rgb(0x4a2618), 2);
    } else {
        bend(c + V{-30, 22} * s, c + V{0, 56} * s, c + V{30, 22} * s, 5 * s, rgb(0x8a3030));
        if (who == 3) box(c.x - 8 * s, c.y + 32 * s, c.x + 8 * s, c.y + 44 * s, INK, 0);
    }
}

// A photo in its frame: `x`,`y` its top left in world units, `k` its scale over 1000 by 1000 photo units. `kind` is
// 0 wedding, 1 beach, 2 first day of school, 3 portrait of relative `who`; `seed` moves people about for the flip.
static void photo(float x, float y, float k, int kind, int who, int seed, float lift, float ang, float since = 9) {
    box(x - 22 * k - 6, y - 22 * k - 6, x + 1000 * k + 22 * k + 6, y + 1000 * k + 22 * k + 6, WHITE, 3);
    V o0 = O;
    float k0 = K;
    V a = S({x, y}), b = S({x + 1000 * k, y + 1000 * k});
    int l = CL, t = CT, r = CR, bt = CB;
    CL = max(CL, int(a.x)), CT = max(CT, int(a.y)), CR = min(CR, int(b.x)), CB = min(CB, int(b.y));
    O = o0 + V{x, y} * k0, K = k0 * k;
    C sky = kind == 1 ? rgb(0x9fd4e8) : kind == 2 ? rgb(0xf2d9b0) : rgb(0xbfe2dc);
    C ground = kind == 1 ? rgb(0xf0d396) : kind == 2 ? rgb(0xc9b4a4) : rgb(0x9cc466);
    box(-5, -5, 1005, 1005, sky, 0);
    if (kind == 1) {
        box(-5, 300, 1005, 440, rgb(0x2f93a8), 0);
        for (int i = 0; i < 9; i++) line({i * 130.f - 30, 340.f + 40 * (i % 3)}, {i * 130.f + 40, 340.f + 40 * (i % 3)}, 5, 5, WHITE);
    } else if (kind == 2) {
        box(120, 90, 880, 440, rgb(0xc25c48), 4);
        poly({{90, 100}, {500, -40}, {910, 100}}, rgb(0x7a3a3a), 4);
        box(420, 210, 580, 440, rgb(0x5a3a30), 4);
        for (float wx : {180.f, 300.f, 640.f, 760.f}) box(wx, 170, wx + 70, 280, rgb(0xbfe2ea), 4);
        oval({500, 130}, 46, 46, CREAM, 4);
    } else
        for (int i = 0; i < 9; i++) oval({i * 135.f - 20, 390 - 40 * hash(float(i), 2)}, 110, 100 + 50 * hash(float(i), 3), mix(LEAF, sky, .15f + .2f * (i % 2)));
    box(-5, 420, 1005, 1005, ground, 0);
    // every other shadow falls away from the camera
    for (int i = 0; i < 46; i++) {
        V g{hash(float(i), 7) * 1000, 450 + hash(float(i), 8) * 540};
        if (kind == 1) oval(g, 6, 4, mix(ground, INK, .18f));
        else if (kind == 0 || kind == 3) line(g, g + V{4, -18}, 4, 1.5f, mix(ground, LEAF, .7f));
        else line(g, g + V{34, 0}, 2.5f, 2.5f, mix(ground, INK, .16f));
    }
    auto jx = [&](int i) { return seed ? (hash(float(seed), float(i)) - .5f) * 170 : 0.f; };
    auto jy = [&](int i) { return seed ? hash(float(seed), i + 9.f) * 90 : 0.f; };
    if (kind == 3) {
        relative({500 + jx(0) * .3f, who == 2 ? 725.f : 770}, who == 2 ? 820.f : 620.f, who);
    } else if (kind == 4) {  // the lawn with nothing between the two
        relative({190, 660}, 330, 0);
        relative({815, 660}, 340, 1);
    } else if (kind == 0) {
        relative({210 + jx(0), 660}, 330, 0, jy(0));
        relative({800 + jx(1), 660}, 340, 1, jy(1));
        float fall = seed ? 0 : smooth(.35f, 1.15f, since);
        box(415, 560, 585, 590, CREAM, 3);
        box(490, 590, 510, 670, CREAM, 3);
        V base{500 + fall * 90, 560 + fall * fall * 60};
        float rot = fall * 1.25f;
        V u = unit(rot), v{-u.y, u.x};
        for (int i = 0; i < 3; i++) {
            float hw = 92.f - i * 24, y0 = -i * 56.f;
            poly({base + u * -hw + v * y0, base + u * hw + v * y0, base + u * hw + v * (y0 - 52), base + u * -hw + v * (y0 - 52)}, i % 2 ? rgb(0xf6b8c0) : CREAM, 3.5f);
        }
        oval(base + v * -184, 16, 16, RED, 3);
    } else if (kind == 1) {
        relative({250 + jx(0), 640}, 310, 1, jy(0));
        float run = seed ? jx(2) : smooth(0, 1.6f, since) * 150 - 70;
        V f{640 + run, 640};
        relative(f, 270, 2, seed ? jy(2) : std::fabs(std::sin(since * 9)) * 30);
        oval(f + V{92, -110}, 36, 36, RED, 3.5f);
        bend(f + V{62, -122}, f + V{92, -96}, f + V{124, -120}, 4, WHITE);
    } else {
        relative({330 + jx(0), 660}, 320, 0, jy(0));
        relative({640 + jx(1), 660}, 400, 3, jy(1));
        box(700 + jx(1), 500 - jy(1), 770 + jx(1), 590 - jy(1), TEAL, 3.5f);
    }
    shadow(ground, lift, ang);
    O = o0, K = k0;
    CL = l, CT = t, CR = r, CB = bt;
    for (float cx : {0.f, 1.f})
        for (float cy : {0.f, 1.f}) {
            float pop = 1 + .5f * max(0.f, 1 - std::fabs(T - .12f - .06f * (cx + 2 * cy)) / .12f);
            V p{x + cx * 1000 * k, y + cy * 1000 * k};
            float sx = cx ? -1.f : 1.f, sy = cy ? -1.f : 1.f, q = 90 * k * pop + 8;
            poly({p + V{-12 * sx, -12 * sy}, p + V{sx * q, -12 * sy}, p + V{-12 * sx, sy * q}}, rgb(0x3f2e3a), 2);
        }
}

// The child's pointing hand, its fingertip at `tip`, the arm leaving toward the lower right.
static void pointer(V tip, float s = 1) {
    auto P = [&](float x, float y) { return tip + V{x * s, y * s}; };
    line(P(170, 370), P(520, 900), 100 * s, 130 * s, MUST, 4);
    line(P(130, 280), P(190, 400), 70 * s, 82 * s, SKIN, 3.5f);
    oval(P(125, 250), 95 * s, 88 * s, SKIN, 3.5f, 1, .6f);
    for (int i = 0; i < 3; i++) oval(P(126 + i * 34.f, 190 + i * 34.f), 34 * s, 50 * s, SKIN, 3.5f, 1, .75f);
    line(P(80, 250), P(0, 0), 46 * s, 30 * s, SKIN, 3.5f);
    line(P(72, 310), P(20, 222), 34 * s, 26 * s, SKIN, 3.5f);
    oval(P(3, 3), 15 * s, 20 * s, mix(SKIN, WHITE, .35f), 2, 1, -.35f);
}

static void page(float x0, float y0, float x1, float y1) {
    box(x0 - 34, y0 - 34, x1 + 34, y1 + 34, rgb(0x7a3f46), 4);
    for (int i = 3; i >= 0; i--) box(x0 + i * 7, y0 + i * 7, x1 + i * 7, y1 + i * 7, mix(PAGE, WOOD, i * .08f), 2);
    for (int i = 0; i < 200; i++) oval({x0 + hash(float(i), 11) * (x1 - x0), y0 + hash(float(i), 12) * (y1 - y0)}, 3, 3, mix(PAGE, WOOD, .3f));
}

// The cloth on the child's lap behind the album.
static void lap() {
    box(-200, -200, 1280, 2120, rgb(0x3f6a74), 0);
    for (int i = -3; i < 22; i++) {
        line({-200, i * 130.f}, {1280, i * 130.f + 250}, 16, 16, rgb(0x376069));
        line({i * 130.f, -200}, {i * 130.f - 370, 2120}, 9, 9, rgb(0x4a7a80));
    }
}

struct Sitter { V head; V lhand, rhand; V look; Mouth mouth; float tilt, brow; V lel{}, rel{}; };  // an elbow left at zero is reached for

// An arm or a leg as one shape: the two halves are inked first and filled again over the seam at the middle joint.
static void limb(V a, V m, V b, float ra, float rm, float rb, C c) {
    line(a, m, ra, rm, c, 4);
    line(m, b, rm, rb, c, 4);
    line(a, m, ra - 3, rm - 3, c);
    line(m, b, rm - 3, rb - 3, c);
}

// The porch by low sun: the house wall, a window, a vine, the bench, the two sitters, and the open album.
static void porch(const Sitter &g, const Sitter &c, bool album, bool held, V cam) {
    box(-200, -200, 1280, 2120, rgb(0xe9a876), 0);
    for (int i = 0; i < 17; i++) line({-200, i * 92.f}, {1280, i * 92.f}, 4, 4, rgb(0xc98460));
    box(110, 250, 470, 660, rgb(0x7a4a48), 5);
    box(135, 275, 445, 635, rgb(0x2f4a62), 3);
    poly({{135, 275}, {270, 275}, {200, 450}, {135, 520}}, rgb(0xf6d890), 3);
    line({290, 275}, {290, 635}, 8, 8, rgb(0x7a4a48));
    line({135, 450}, {445, 450}, 8, 8, rgb(0x7a4a48));
    for (int i = 0; i < 26; i++) {
        float sway = std::sin(T * 1.6f + i) * 8;
        V p{1010 - 120 * hash(float(i), 20) + sway, i * 44.f + 60};
        oval(p, 40, 24, mix(LEAF, rgb(0xd8c050), hash(float(i), 21) * .5f), 3, 1, hash(float(i), 22) * 3);
        if (i % 7 == 3) oval(p + V{-30, 20}, 20, 20, RED, 3);
    }
    box(-200, 1560, 1280, 2120, WOOD, 0);
    for (int i = 0; i < 8; i++) line({i * 210.f - 200, 1560}, {i * 290.f - 500, 2100}, 4, 4, mix(WOOD, INK, .35f));
    for (float y : {1010.f, 1120.f}) box(60, y, 1030, y + 70, mix(WOOD, CREAM, .2f), 4);
    box(40, 1290, 1050, 1372, mix(WOOD, CREAM, .25f), 4);
    for (float x : {90.f, 990.f}) line({x, 1372}, {x, 1700}, 24, 24, mix(WOOD, INK, .2f), 4);
    auto body = [&](const Sitter &q, int who) {
        float s = who == 0 ? 1.12f : .92f;
        C cloth = who == 0 ? PLUM : MUST;
        V h = q.head, neck = h + V{0, 108 * s}, hip{h.x + (who == 0 ? 14.f : -6.f), who == 0 ? 1180.f : 1230.f};
        C leg = who == 0 ? rgb(0x55405c) : rgb(0x3c4a70);
        line(h + V{0, 70 * s}, neck + V{0, 30}, 34 * s, 40 * s, SKIN, 3);
        poly({neck + V{-60 * s, 0}, neck + V{60 * s, 0}, neck + V{128 * s, 56 * s}, hip + V{104 * s, 0}, hip + V{-104 * s, 0}, neck + V{-128 * s, 56 * s}}, cloth, 4);
        if (who == 0) {
            poly({neck + V{-44, 0}, neck + V{0, 110}, neck + V{44, 0}}, CREAM, 3);
            for (int i = 0; i < 3; i++) oval(neck + V{0, 140.f + i * 55}, 10, 10, CREAM, 2);
        } else
            for (int i = 0; i < 3; i++) line(neck + V{-108 * s, 66.f + i * 52}, neck + V{108 * s, 66.f + i * 52}, 7, 7, CREAM);
        float knee_y = who == 0 ? 1390.f : 1420.f;
        for (float k : {-1.f, 1.f}) {  // shins and shoes
            V knee{hip.x + k * 108 * s, knee_y}, foot{hip.x + k * 98 * s, who == 0 ? 1690.f : 1650.f};
            line(knee, foot, 40 * s, 27 * s, who == 0 ? leg : SKIN, 4);
            oval(foot + V{k * 12, 16}, 52 * s, 28 * s, rgb(0x4a2a30), 3.5f);
        }
        // the lap, seen from above and foreshortened: light on top, dark where it turns under
        C top = who == 0 ? mix(PLUM, CREAM, .16f) : mix(leg, CREAM, .14f);
        poly({hip + V{-108 * s, -14}, hip + V{108 * s, -14}, {hip.x + 188 * s, knee_y - 30}, {hip.x + 176 * s, knee_y + 44}, {hip.x + 40 * s, knee_y + 52}, {hip.x, knee_y + 8}, {hip.x - 40 * s, knee_y + 52}, {hip.x - 176 * s, knee_y + 44}, {hip.x - 188 * s, knee_y - 30}}, top, 4);
        for (float k : {-1.f, 1.f}) {
            V knee{hip.x + k * 108 * s, knee_y};
            oval(knee, 72 * s, 52 * s, mix(top, CREAM, .12f), 3.5f);
            oval(knee + V{0, 30 * s}, 62 * s, 20 * s, mix(top, INK, .3f));
            bend(hip + V{k * 30 * s, 10}, {hip.x + k * 70 * s, (hip.y + knee_y) / 2}, knee + V{-k * 50 * s, -20}, 3.5f, mix(top, INK, .4f));
        }
        for (float k : {-1.f, 1.f}) {
            V sh = neck + V{k * 104 * s, 62 * s}, hd = k < 0 ? q.lhand : q.rhand;
            V own = k < 0 ? q.lel : q.rel;
            V el = own.x != 0 ? own : joint(sh, hd, 150 * s, -k);
            limb(sh, el, hd, 42 * s, 32 * s, 22 * s, cloth);
            hand(hd, el, SKIN, 1.35f * s);
        }
        face(h, 108 * s, who, q.look, q.tilt, q.mouth, q.brow);
        if (who == 0) hat(h + V{0, -98}, 165, q.tilt - .05f);
    };
    body(g, 0);
    body(c, 1);
    if (held) {  // the strap goes from her shoulder to the camera in her hand
        bend(g.head + V{-70, 180}, cam + V{-110, 90}, cam + V{-64, -20}, 8, RED);
        bend(g.head + V{80, 180}, cam + V{130, 60}, cam + V{64, -20}, 8, RED);
    }
    camera(cam, 1.05f);
    if (held) hand(cam + V{34, 46}, cam + V{110, 120}, SKIN, 1.4f);
    if (album) {
        float x = c.head.x - 225;
        poly({{x + 22, 1330}, {x + 428, 1330}, {x + 460, 1545}, {x - 10, 1545}}, rgb(0x7a3f46), 4);
        box(x + 30, 1342, x + 222, 1532, PAGE, 3);
        box(x + 228, 1342, x + 420, 1532, PAGE, 3);
        float o = T;
        T = 9;
        photo(x + 48, 1360, .155f, 0, 0, 0, 0, 0);
        photo(x + 247, 1360, .155f, 1, 0, 0, 0, 0);
        T = o;
    }
}

// Pages gone since the flip began: slow enough to count at first, then eight a second.
static float pages() {
    float u = max(0.f, T - 19.8f);
    return u < 2.2f ? 1.6f * u + 1.4545f * u * u : 10.56f + 8 * (u - 2.2f);
}

// The arm on page `k`: it lets go of the camera over the first three pages and then waves, seven pages a stroke.
static float page_lift(int k) { return clamp01(k / 3.f); }
static float page_angle(int k) { return -PI / 2 + .55f * std::sin(2 * PI * (k - 3) / 7.f); }

static void leaf(float x, float y, float k, int n) {
    static const int KINDS[] = {0, 1, 2, 4, 1, 0, 2};
    photo(x, y, k, KINDS[n % 7], 0, n + 3, page_lift(n), page_angle(n));
}

// The flip book, its spine at the left: the top page lifts off the stack at the right, narrows toward the spine as it
// turns over, and uncovers the next, while the stack under the thumb grows thinner.
static void flip(float x, float y, float k) {
    float n = pages();
    int page = int(n);
    float f = n - page, turn = smooth(.45f, 1.f, f);
    float w = 1000 * k, right = x + w + 22 * k;
    int left = max(2, int(22 - page * .75f));
    for (int i = left; i > 0; i--)
        box(x, y - 14 * k, right + i * 7 * k + 8, y + 1014 * k, mix(PAGE, WOOD, i % 2 ? .28f : .02f), 1.5f);
    leaf(x, y, k, page + (turn > 0 ? 1 : 0));
    if (turn <= 0) return;
    float a = turn * PI / 2, wide = std::cos(a);
    if (wide > .04f) {
        HINGE = x - 22 * k, SX = wide;
        leaf(x, y, k, page);
        SX = 1;
    }
    // the free edge, curling up: the back of the page and the shadow it throws
    float e = x - 22 * k + (w + 44 * k) * wide, bow = std::sin(a) * 120 * k, top = y - 22 * k, bot = y + 1022 * k;
    poly({{e + bow, top - 40 * k}, {e + bow + 70 * k, top}, {e + bow + 70 * k, bot}, {e + bow, bot + 40 * k}, {e + 2 * bow, y + 500 * k}}, INK, 0, .2f);
    std::vector<V> curl;
    for (int i = 0; i <= 8; i++) curl.push_back({e + bow * std::sin(PI * i / 8), mix(top, bot, i / 8.f) - std::sin(a) * 40 * k * (1 - i / 4.f)});
    for (int i = 8; i >= 0; i--) curl.push_back({e - 8 * k + bow * .25f * std::sin(PI * i / 8), mix(top, bot, i / 8.f)});
    poly(curl, mix(PAGE, WHITE, .5f), 3);
}

static void film() {
    CX = 540, CY = 960, Z = 1;
    if (T < 3.4f) {  // the finger drums through the first page
        Z = 1.07f + .04f * at(0, 3.4f), CY = 990;
        lap();
        page(60, 470, 1010, 1520);
        static const float PX[] = {110, 570, 110, 570}, PY[] = {520, 520, 1030, 1030};
        static const int WHO[] = {0, 1, 2, 0};
        for (int i = 0; i < 4; i++) photo(PX[i], PY[i], .42f, 3, WHO[i], i == 3 ? 5 : 0, 0, 0);
        static const float TAP[] = {.3f, .95f, 1.6f, 2.25f};
        auto spot = [&](int i) { return V{PX[i] + 230, PY[i] + (i == 2 ? 190.f : 215.f)}; };
        V tip{470, 850};
        for (int i = 0; i < 4; i++) tip = mix(tip, spot(i), at(TAP[i] - .25f, TAP[i]));
        float up = 0;
        for (int i = 0; i < 4; i++) up += std::sin(PI * clamp01((T - TAP[i] + .25f) / .25f));
        for (int i = 0; i < 4; i++) {
            float d = T - TAP[i];
            if (d > 0 && d < .3f)
                for (int j = 0; j < 8; j++) line(spot(i) + unit(j * PI / 4) * (60 + d * 200), spot(i) + unit(j * PI / 4) * (100 + d * 200), 9, 3, RED);
        }
        // at the end it stops in the air, above the page
        tip = mix(tip, {700, 1330}, at(2.75f, 3.2f));
        pointer(tip + V{0, -70 * up}, .8f);
    } else if (T < 6.4f) {
        Z = 1.02f + .08f * at(3.4f, 6.4f), CY = 1010;
        float ask = at(3.7f, 4.1f), back = at(4.6f, 5.0f), lift = at(5.2f, 5.8f);
        V point = key({{3.4f, {560, 1420}}, {3.7f, {560, 1420}}, {4.1f, {620, 1050}}, {4.6f, {620, 1050}}, {5.0f, {560, 1420}}});
        V cam = mix(V{800, 1300}, V{900, 900}, lift);
        float shrug = std::sin(PI * clamp01((T - 4.9f) / .7f)) * 50;
        Sitter g{{760, 700 - shrug * .2f}, {650, 1270 - shrug * 3}, mix(V{880, 1300}, cam + V{34, 46}, lift), {-.8f, .5f}, T > 5 ? SMILE : FLAT, -.04f - .08f * back, shrug / 50};
        Sitter c{{340, 880}, {120, 1420}, point, mix(V{-.2f, .9f}, V{.9f, -.3f}, ask * (1 - back) + lift), ask > .5f && T < 5 ? O_OPEN : FLAT, .1f * ask, ask};
        porch(g, c, true, T > 5.2f, cam);
    } else if (T < 12.0f) {  // three spreads, each with its own joke
        int n = T < 8.4f ? 0 : T < 10.2f ? 1 : 2;
        float t0 = n == 0 ? 6.4f : n == 1 ? 8.4f : 10.2f;
        Z = 1.0f + .035f * at(t0, t0 + 1.8f);
        lap();
        page(30, 440, 1050, 1530);
        float in = (1 - at(t0, t0 + .18f)) * 900;
        photo(40 + in, 485, 1.0f, n, 0, 0, 0, 0, T - t0);
    } else if (T >= 14.0f && T < 14.8f) {  // from the page up to the hat on her head
        float up = at(14.15f, 14.4f);
        Z = 1.65f + .12f * at(14.0f, 14.8f), CX = 585, CY = 840;
        Sitter g{{760, 700}, {650, 1270}, {880, 1290}, mix(V{-.3f, .5f}, V{-.9f, .4f}, at(14.5f, 14.7f)), SMILE, -.05f * up, .2f};
        Sitter c{{390, 880}, {170, 1420}, {610, 1420}, mix(V{.1f, .9f}, V{.95f, -.55f}, up), up > .6f ? O_OPEN : FLAT, .12f * up, up};
        porch(g, c, true, false, {800, 1300});
    } else if (T < 14.0f) {  // the crumb
        float push = at(13.5f, 13.95f);
        Z = 1 + .75f * push, CX = 540, CY = mix(960, 1290, push);
        lap();
        page(30, 440, 1050, 1530);
        photo(40, 485, 1.0f, 2, 0, 0, 0, 0, 0);
        float fall = clamp01((T - 12.1f) / .4f), wipe = at(13.0f, 13.5f);
        V crumb{540 + wipe * 560, 200 + fall * fall * 1060 - std::sin(PI * clamp01((T - 12.5f) / .25f)) * 60 + wipe * 120};
        oval(crumb, 44, 34, rgb(0xc8822e), 4, 1, wipe * 9);
        for (int i = 0; i < 4; i++) oval(crumb + unit(i * 1.7f + wipe * 9) * 18, 8, 7, rgb(0x4a2618));
        V tip = key({{12.0f, {900, 1900}}, {12.6f, {900, 1800}}, {13.0f, {430, 1280}}, {13.5f, {880, 1330}}, {14.0f, {860, 1500}}, {14.8f, {850, 1500}}});
        pointer(tip, .7f);
    } else if (T < 16.2f) {  // back a page, and back again: the same hat
        int n = T < 15.5f ? 0 : 1;
        float since = T - 14.8f - n * .7f;
        Z = 1.6f, CY = 1270;
        lap();
        page(30, 440, 1050, 1530);
        photo(40, 485, 1.0f, n == 0 ? 1 : 0, 0, 0, 0, 0, 2);
        float turn = 1 - smooth(0, .28f, since);
        if (turn > 0) {
            float x = 1080 - turn * 1180;
            poly({{x, 400}, {x + 260 * turn + 40, 520}, {x + 200 * turn + 40, 1600}, {x, 1540}}, mix(PAGE, WHITE, .4f), 4);
        }
    } else if (T < 18.2f) {  // the real hat, held right above the shadow's
        Z = mix(1.6f, 1.5f, at(16.2f, 18.2f)), CY = 1210;
        lap();
        page(30, 440, 1050, 1530);
        photo(40, 485, 1.0f, 4, 0, 0, 0, 0, 2);
        float in = smooth(16.25f, 16.85f, T);
        V p = mix(V{1300, 800}, V{540, 1085}, in) + V{0, std::sin(T * 5) * 7 * in};
        line(p + V{200, 60}, p + V{640, 250}, 56, 90, PLUM, 4);
        hat(p, 160);
        hand(p + V{134, 26}, p + V{250, 90}, SKIN, 1.6f);
        float drop = at(17.1f, 17.5f);  // two dotted lines join brim to brim
        for (float s : {-160.f, 160.f})
            for (int i = 0; i < 6; i++) oval({540 + s, mix(1125.f, 1285.f, (i + .5f) / 6)}, 7 * drop, 7 * drop, RED);
    } else if (T < 19.8f) {  // the child reaches for the camera; she points at the album
        Z = 1.1f, CY = 1010;
        float reach = at(18.2f, 18.6f), no = at(18.7f, 19.0f), point = at(19.0f, 19.35f);
        float shake = T > 18.65f && T < 19.6f ? std::sin((T - 18.65f) * 13) * .14f : 0;
        V cam{830 + 40 * no, 1150 - 40 * no};
        Sitter g{{750 + shake * 90, 700}, mix(V{660, 1270}, V{520, 1280}, point), cam + V{34, 46}, mix(V{-.8f, .4f}, V{-.6f, .8f}, point), SMILE, shake, .2f};
        Sitter c{{340, 880}, {140, 1400}, mix(V{560, 1400}, V{690, 1130}, reach * (1 - at(19.1f, 19.6f))), mix(V{.9f, .1f}, V{.1f, .9f}, at(19.3f, 19.6f)), T < 19 ? SMILE : FLAT, -.08f * reach, 0};
        porch(g, c, true, true, cam);
    } else if (T < 23.7f) {  // the pages run from under the thumb
        lap();
        page(30, 440, 1050, 1530);
        flip(40, 485, .94f);
        float f = pages() - int(pages());
        float give = std::sin(PI * clamp01((f - .3f) / .5f)) * 34;
        V tip{945 + give, 1330};
        // the pages still to come, bent back by the thumb and fewer each time one escapes
        for (int i = max(2, 12 - int(pages() * .42f)); i >= 0; i--) {
            V a{985.f + i * 7, 480.f + i * 6}, m{1100.f + i * 8 + give * .4f, 920}, b{960.f + i * 9 + give, 1318.f + i * 5};
            bend(a, m, b, 6, INK);
            bend(a, m, b, 4, mix(PAGE, WHITE, i % 2 ? .1f : .7f));
        }
        line({1320, 1850}, {1130, 1600}, 120, 90, MUST, 4);
        line({1130, 1600}, tip + V{40, 60}, 76, 56, SKIN, 4);
        oval(tip, 46, 78, SKIN, 4, 1, -.65f);
        oval(tip + V{-20, -38}, 22, 30, mix(SKIN, WHITE, .35f), 2.5f, 1, -.65f);
    } else {  // she waves with it
        int k = int(pages());
        float arm = page_angle(k);
        Sitter g{{760, 740}, {690, 1270}, {0, 0}, {-.3f, .6f}, GRIN, .04f * std::sin(T * 2 * PI * 1.1f), .3f};
        Sitter c{{380, 860}, {150, 1340}, {650, 1340}, T > 24.6f && T < 27.5f ? V{.9f, -.3f} : V{.2f, .9f}, T > 24.6f ? GRIN : O_OPEN, .06f, 1};
        c.lel = {170, 1140}, c.rel = {600, 1140};
        V sh = g.head + V{104 * 1.12f, 190}, el = sh + V{150, -10};
        g.rel = el, g.rhand = el + unit(arm) * 170;
        float join = at(27.2f, 27.7f);  // and then the child does it too
        V csh = c.head + V{-104 * .92f, 157}, cel = csh + V{-90, -40};
        c.lhand = mix(c.lhand, cel + unit(arm - .15f) * 125, join);
        c.lel = mix(c.lel, cel, join);
        porch(g, c, false, false, {830, 1300});
        box(150, 1105, 650, 1575, rgb(0x7a3f46), 4);
        flip(182, 1125, .43f);
        if (join < .1f) {
            line(c.lel, c.lhand, 29, 22, MUST, 4);
            hand(c.lhand, c.lel, SKIN, 1.5f);
        }
        line(c.rel, c.rhand, 29, 22, MUST, 4);
        hand(c.rhand, c.rel, SKIN, 1.5f);
    }
}

int main(int argc, char **argv) {
    T = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    std::fill(img.begin(), img.end(), INK);
    film();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            // paper grain and a warm falloff toward the corners
            float g = (hash(float(x / 3), float(y / 3)) - .5f) * .035f;
            float dx = (x - 540) / 1100.f, dy = (y - 900) / 1500.f, v = 1 - .35f * (dx * dx + dy * dy);
            out[(y * W + x) * 3] = (unsigned char)(clamp01(c.r * v + g) * 255);
            out[(y * W + x) * 3 + 1] = (unsigned char)(clamp01(c.g * v * .99f + g) * 255);
            out[(y * W + x) * 3 + 2] = (unsigned char)(clamp01(c.b * v * .97f + g) * 255);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
