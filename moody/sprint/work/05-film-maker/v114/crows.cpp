// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V114, "What the crows built": our own cut-paper painter. Usage: crows FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// Everything is placed in world units (y downward) under one camera, so that the last shots are one climb from the field
// into the tree above it. Every shape casts a paper shadow, and the shirt's check is painted in the frame of whatever
// piece of cloth carries it, which is what lets a torn strip be known again in a nest.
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

static const C INK = rgb(0x231b2c), WHITE = rgb(0xffffff), CREAM = rgb(0xf8ecd0), STRAW = rgb(0xf0c24e), STRAWD = rgb(0xc08a2c),
               CROW = rgb(0x2b2745), WING = rgb(0x3d376a), BEAK = rgb(0x8f8aa0), SACK = rgb(0xd9b889), HAT = rgb(0x6b4430),
               RED = rgb(0xd93a2b), MUSTARD = rgb(0xf2b02c), TEAL = rgb(0x1fb6a8), WOOD = rgb(0x8a5a3a), BARK = rgb(0x4e3440),
               TWIG = rgb(0x8d6748);

// The shirt's check, in cloth coordinates.
static C shirt(float u, float v) {
    auto f = [](float x) { float m = x / 96; return m - std::floor(m); };
    float a = f(u), b = f(v);
    C c = RED;
    if (a < .42f) c = mix(c, MUSTARD, .62f);
    if (b < .42f) c = mix(c, MUSTARD, .62f);
    if (std::fabs(a - .72f) < .055f || std::fabs(b - .72f) < .055f) c = TEAL;
    return c;
}

// Fills a polygon given in screen pixels; `soft` blurs its edge.
template <class P> static void raw(const std::vector<V> &v, P paint, float a, float soft) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(W - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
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
    (void)soft;
}
// A piece of paper: its shadow, then itself, with a little grain that stays with the piece.
template <class P> static void piece(const std::vector<V> &w, P paint, float lift = 1, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    if (lift > 0)
        for (int i = 1; i <= 3; i++) {
            std::vector<V> s;
            for (V q : v) s.push_back(q + V{4.f * i, 6.f * i} * (lift * Z));
            raw(s, [](V) { return INK; }, .09f * a, 0);
        }
    V o = v[0];
    raw(v, [&](V p) {
        C c = paint(V{(p.x - 540) / Z + CX, (p.y - 960) / Z + CY});
        float g = (hash(std::floor((p.x - o.x) / 3), std::floor((p.y - o.y) / 3)) - .5f) * .035f;
        return C{c.r + g, c.g + g, c.b + g};
    }, a, 0);
}
static void poly(const std::vector<V> &v, C c, float lift = 1, float a = 1) { piece(v, [=](V) { return c; }, lift, a); }
static std::vector<V> ring(V c, float rx, float ry, float rot = 0, int n = 36) {
    std::vector<V> v;
    V u = unit(rot), w{-u.y, u.x};
    for (int i = 0; i < n; i++) { V q = unit(2 * PI * i / n); v.push_back(c + u * (q.x * rx) + w * (q.y * ry)); }
    return v;
}
static void oval(V c, float rx, float ry, C col, float lift = 0, float a = 1, float rot = 0) { poly(ring(c, rx, ry, rot), col, lift, a); }
static void glow(V c, float r, C col, float a) {
    for (int i = 6; i >= 1; i--) oval(c, r * i / 6, r * i / 6, col, 0, a / 4);
}
static void line(V a, V b, float ra, float rb, C c, float lift = 0, float al = 1) {
    V d = b - a;
    float an = std::atan2(d.y, d.x);
    std::vector<V> v;
    for (int i = 0; i <= 6; i++) v.push_back(b + unit(an - PI / 2 + PI * i / 6) * rb);
    for (int i = 0; i <= 6; i++) v.push_back(a + unit(an + PI / 2 + PI * i / 6) * ra);
    poly(v, c, lift, al);
}
static void bend(V a, V m, V b, float r, C c) {
    V p = a;
    for (int i = 1; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        line(p, q, r * (1 - .075f * (i - 1)), r * (1 - .075f * i), c);  // to a thin end, never a sawn one
        p = q;
    }
}

// ---- time -------------------------------------------------------------------------------------------------------

constexpr float DOWN1 = 2.3f, DOWN2 = 3.9f, COLD = 5.2f, LAND = 6.0f, HOP = 7.3f, PULL = 8.2f, OFFER = 9.4f, DAYS = 12.6f,
                SPRING = 16.2f, CLIMB = 18.3f;

static float cold() { return smooth(COLD, COLD + 1.2f, T) * (1 - smooth(SPRING - .3f, SPRING + .3f, T)); }
static float spring() { return smooth(SPRING - .3f, SPRING + .3f, T); }

// ---- crows ------------------------------------------------------------------------------------------------------

// A crow with its feet at `p`; `flap` below -1.5 folds the wings, else it is their angle; `face` is 1 or -1.
static void crow(V p, float k, float flap, float face, bool white = false, float tip = 0, float a = 1) {
    auto at = [&](float x, float y) {
        V q{x * face, y};
        V u = unit(tip * face);
        return p + V{q.x * u.x - q.y * u.y, q.x * u.y + q.y * u.x} * k;
    };
    bool folded = flap < -1.5f;
    auto wing = [&](float side, C col) {
        float s = std::sin(flap) * side;
        poly({at(-18, -52), at(14, -54), at(-10 - 30 * side, -54 - 78 * std::sin(flap)), at(-62 - 20 * side, -54 - 62 * std::sin(flap) + 8 * s),
              at(-44, -46)}, col, 0, a);
    };
    if (!folded) wing(-.6f, WING);
    if (folded) line(at(-6, -26), at(-8, 0), 4 * k, 3 * k, INK, 0, a), line(at(14, -26), at(16, 0), 4 * k, 3 * k, INK, 0, a);
    poly({at(-34, -52), at(-92, -34), at(-86, -20), at(-28, -30)}, CROW, folded ? .5f : 0, a);
    poly(ring(at(0, -44), 46 * k, 30 * k, -.2f * face), CROW, folded ? .7f : 0, a);
    oval(at(34, -72), 25 * k, 24 * k, CROW, 0, a);
    poly({at(52, -82), at(92, -68), at(52, -62)}, BEAK, 0, a);
    oval(at(40, -76), 8 * k, 8 * k, WHITE, 0, a);
    oval(at(42, -76), 4.5f * k, 4.5f * k, INK, 0, a);
    if (folded) poly({at(20, -58), at(-30, -62), at(-72, -34), at(-20, -26), at(14, -34)}, WING, .5f, a);
    else wing(1, WING);
    if (white) poly({at(-20, -50), at(-62, -38), at(-24, -36)}, CREAM, 0, a);
}

// ---- him --------------------------------------------------------------------------------------------------------

struct Him {
    float left = 0, right = 0;   // how far each arm hangs below level, radians
    float reach = 0, thin = 0, turn = 0, smile = .4f, brow = 0, lids = 0, lean = 0;
    V look{0, 0};
    bool hat = true, button = true, strip = true;
};

static const V POLE{540, 960};

static void tuft(V p, float an, float k, int n, float seed) {
    for (int i = 0; i < n; i++) {
        float a = an + (hash(i, seed) - .5f) * 1.5f + std::sin(T * 3 + i + seed) * .05f;
        float r = k * (60 + 55 * hash(i, seed + 1));
        line(p + unit(a + PI / 2) * ((hash(i, seed + 2) - .5f) * 24), p + unit(a) * r, 5.5f, 2, i % 3 ? STRAW : STRAWD);
    }
}

static void sleeve(const Him &h, float side, V sh, float hang) {
    V u{side * std::cos(hang), std::sin(hang)}, n{-u.y, u.x};
    if (n.y < 0) n = n * -1;
    float r0 = 68 - 26 * h.thin, r1 = 54 - 32 * h.thin, L = 250;
    V end = sh + u * L;
    tuft(end - u * 10, std::atan2(u.y, u.x), 1 - .45f * h.thin, int(14 - 10 * h.thin), 3 + side);
    std::vector<V> v{sh - n * r0, sh + u * (L * .5f) - n * (r1 + 8), end - n * r1, end + n * r1, sh + u * (L * .5f) + n * (r1 + 18 * (1 - h.thin)), sh + n * r0};
    if (side < 0 && !h.strip)  // torn: the lower edge is gone
        v = {sh - n * r0, end - n * r1, end + n * (r1 * .2f), sh + u * 170 - n * 4, sh + u * 130 + n * (r1 * .7f), sh + u * 90 + n * 2, sh + n * r0};
    piece(v, [=](V p) { V q = p - sh; return mix(shirt(dot(q, u) + 30, dot(q, n)), INK, .05f); }, .8f);
    line(end - n * r1, end + n * r1, 8, 8, HAT);
}

static void body(const Him &h) {
    float top = 930, sway = std::sin(T * 1.4f) * 6 + h.lean;
    line({540, 700}, {540, 1640}, 22, 24, WOOD, 1);
    float wide = 165 - 95 * h.thin;
    V sl{540 - wide + 22 + sway, top}, sr{540 + wide - 22 + sway, top};
    // straw under the hem, and the two legs of the trousers
    tuft({540 - wide * .5f + sway, 1262}, PI / 2 + .25f, 1.1f - .5f * h.thin, int(16 - 11 * h.thin), 11);
    tuft({540 + wide * .5f + sway, 1262}, PI / 2 - .25f, 1.1f - .5f * h.thin, int(16 - 11 * h.thin), 12);
    for (float s : {-1.f, 1.f})
        poly({{540 + s * 6, 1190}, {540 + s * (wide - 14), 1190}, {540 + s * (wide + 14 - 40 * h.thin), 1400 - 70 * h.thin}, {540 + s * 40, 1420 - 70 * h.thin}}, rgb(0x3f5678), .8f);
    sleeve(h, -1, sl, h.left);
    sleeve(h, 1, sr, h.right);
    piece({{540 - wide * .62f + sway, 866}, {540 + wide * .62f + sway, 866}, {540 + wide + sway, 915}, {540 + wide * .84f + sway, 1030},
           {540 + wide + sway * .4f, 1215}, {540 + 40 + sway * .4f, 1240}, {540 - wide + sway * .4f, 1212}, {540 - wide * .84f + sway, 1030}, {540 - wide + sway, 915}},
          [=](V p) { return shirt(p.x - 540 - sway, p.y - 866); }, 1);
    line({540 + sway, 880}, {540 + sway * .5f, 1225}, 4, 4, INK, 0, .4f);
    for (int i = 0; i < 3; i++) {
        if (i == 1 && !h.button) { line({548 + sway, 1040}, {590 + sway, 1062}, 3, 3, STRAW); continue; }
        V b{540 + sway, 945.f + i * 100};
        float r = i == 1 ? 30 : 15;
        oval(b, r, r, i == 1 ? MUSTARD : CREAM, .5f);
        for (float s : {-1.f, 1.f}) oval(b + V{s * r * .32f, 0}, r * .15f, r * .15f, INK);
    }
    line({540 - wide * .9f + sway * .5f, 1188}, {540 + wide * .9f + sway * .5f, 1194}, 12, 12, HAT, .4f);
    // neck straw and the sack head
    V c{540 + sway * 1.5f + h.turn * 20, 735 + 40 * h.thin};
    tuft({c.x, c.y + 118}, PI / 2, 1, int(12 - 6 * h.thin), 21);
    poly(ring(c, 150 - 18 * h.thin, 140, 0), SACK, 1.2f);
    line({c.x - 70, c.y + 122}, {c.x + 70, c.y + 122}, 11, 11, HAT);
    poly({{c.x + 60, c.y + 80}, {c.x + 120, c.y + 40}, {c.x + 128, c.y + 92}, {c.x + 84, c.y + 112}}, rgb(0xc4a070), 0);
    float tx = h.turn * 30;
    V d = h.look.x == 0 ? V{0, 0} : h.look - c;
    d = d * (1 / max(1.f, len(d)));
    float blink = std::fmod(T + .7f, 3.1f) < .12f || h.lids > .8f ? 1.f : h.lids;
    for (float s : {-1.f, 1.f}) {
        V e{c.x + s * 54 + tx, c.y - 8};
        oval(e, 36, 36, WHITE, .3f);
        oval(e + V{d.x * 13, d.y * 13}, 18, 18, INK);
        oval(e + V{d.x * 13 - 6, d.y * 13 - 7}, 6, 6, WHITE);
        if (blink > .03f) {
            float y = -37 + 74 * blink;
            std::vector<V> lid;
            float a0 = std::asin(std::max(-1.f, std::min(1.f, y / 38)));
            for (int i = 0; i <= 16; i++) lid.push_back(e + unit(PI - a0 + (PI + 2 * a0) * i / 16) * 38);
            float half = std::sqrt(max(0.f, 38 * 38 - y * y)), sag = 32 * (1 - blink);
            std::vector<V> edge;  // from the right corner to the left one, arched over the eye
            for (int i = 1; i < 12; i++) edge.push_back(e + V{half - 2 * half * i / 12, y - sag * std::sin(PI * i / 12)});
            lid.insert(lid.end(), edge.begin(), edge.end());
            poly(lid, mix(SACK, HAT, .18f), 0);
            if (blink > .8f) bend({e.x - 30, e.y}, {e.x, e.y + 26}, {e.x + 30, e.y}, 5, INK);
            else {
                V last = e + V{half, y};
                for (V q : edge) line(last, q, 4, 4, INK), last = q;
                line(last, e + V{-half, y}, 4, 4, INK);
            }
        }
        line({e.x - s * 30, e.y - 54 - h.brow * 16}, {e.x + s * 30, e.y - 54 + h.brow * 4}, 6, 5, HAT);
        oval({e.x + s * 30, e.y + 52}, 24, 15, RED, 0, .25f);
    }
    bend({c.x - 46 + tx, c.y + 62 - 8 * h.smile}, {c.x + tx, c.y + 62 + 40 * h.smile}, {c.x + 46 + tx, c.y + 62 - 8 * h.smile}, 4, INK);
    for (int i = -2; i <= 2; i++) {
        float u = i / 5.f + .5f, y = mix(mix(c.y + 62 - 8 * h.smile, c.y + 62 + 40 * h.smile, u), mix(c.y + 62 + 40 * h.smile, c.y + 62 - 8 * h.smile, u), u);
        line({c.x + tx + i * 18.f, y - 9}, {c.x + tx + i * 18.f, y + 9}, 2.5f, 2.5f, INK);
    }
}

// His hat, its brim's middle at `p`.
static void hat(V p, float k, float rot) {
    V u = unit(rot), w{-u.y, u.x};
    auto at = [&](float x, float y) { return p + u * (x * k) + w * (y * k); };
    poly({at(-112, 0), at(-92, -120), at(-20, -150), at(80, -128), at(112, 0)}, HAT, 1);
    piece({at(-108, -30), at(106, -34), at(112, 2), at(-112, 2)}, [=](V q) { V d = q - p; return shirt(dot(d, u) / k, dot(d, w) / k + 40); }, 0);
    poly(ring(at(0, 6), 196 * k, 30 * k, rot), rgb(0x7d5238), .8f);
}

// ---- the field --------------------------------------------------------------------------------------------------

static void sky(float high) {
    float c = cold(), s = spring();
    C top = mix(mix(rgb(0xf29a62), rgb(0x46538c), c), rgb(0x5fb4e6), s);
    C low = mix(mix(rgb(0xffdca0), rgb(0xb7c4e0), c), rgb(0xfdeec4), s);
    for (int y = 0; y < H; y++) {
        C col = mix(top, low, clamp01((y - 100 + high * 300) / 1150.f));
        for (int x = 0; x < W; x++) img[y * W + x] = col;
    }
}

static void field() {
    float c = cold(), s = spring();
    float cx = CX, cy = CY, z = Z;
    glow({180, 560}, 260, mix(rgb(0xfff0c0), rgb(0xdfe8ff), c), .5f);
    oval({180, 560}, 76, 76, mix(rgb(0xfff2c8), rgb(0xe8eeff), c), .6f);
    for (int i = 0; i < 4; i++) {
        V p{std::fmod(hash(i, 5) * 1400 + T * (10 + 6 * i), 1500.f) - 200, 330 + 130 * hash(i, 6) + i * 60};
        for (int j = -1; j <= 1; j++) oval(p + V{j * 62.f, j ? 14.f : -10.f}, 68, 36, mix(CREAM, rgb(0xc9d2ee), c), 0, .85f);
    }
    auto hill = [&](float y, float amp, float seed, C col) {
        std::vector<V> v{{1300, 2300}, {-220, 2300}};
        for (int i = 0; i <= 30; i++) { float x = -220 + i * 50.7f; v.push_back({x, y + amp * std::sin(x * .006f + seed) + amp * .4f * std::sin(x * .017f + seed * 3)}); }
        poly(v, col, 1.4f);
    };
    hill(1150, 70, 1, mix(mix(rgb(0x9a6b7c), rgb(0x6f7ba6), c), rgb(0x7fb06a), s));
    hill(1245, 45, 4, mix(mix(rgb(0x8d5a48), rgb(0x8b93b6), c), rgb(0x6da04e), s));
    hill(1350, 24, 2, mix(mix(rgb(0x75452f), rgb(0xa9b2cf), c), rgb(0x86b84e), s));
    for (int i = -6; i <= 6; i++)  // furrows running to the horizon
        line({540 + i * 46.f, 1372}, {540 + i * 250.f, 2250}, 3, 24, mix(mix(rgb(0x5a3324), rgb(0x7f89ae), c), rgb(0x5e9440), s), .3f);
    for (int i = 0; i < 70; i++) {  // stubble, frost, or flowers
        V p{-60 + 1200 * hash(i, 31), 1390 + 520 * hash(i, 32)};
        if (s > .5f) {
            oval(p, 11, 11, hash(i, 33) > .5f ? CREAM : MUSTARD, .4f);
            line(p, p + V{0, 26}, 3, 3, rgb(0x4f7c34));
        } else {
            line(p, p + V{(hash(i, 33) - .5f) * 22, -30}, 4, 1.5f, mix(STRAWD, rgb(0xeef2ff), c));
            if (c > .5f && std::sin(T * 4 + i * 2.3f) > .9f)
                for (int j = 0; j < 3; j++) line(p + V{0, -34} - unit(j * PI / 3 + PI / 2) * 10, p + V{0, -34} + unit(j * PI / 3 + PI / 2) * 10, 1.8f, 1.8f, WHITE);
        }
    }
    CX = cx, CY = cy, Z = z;
}

// Fifty crows going off the field, seen from the first frame already in the air.
static void burst() {
    if (T > COLD) return;
    for (int i = 0; i < 50; i++) {
        float t = T + .28f + .15f * hash(i, 40);
        V from{120 + 840 * hash(i, 41), 1330 + 420 * hash(i, 42)};
        V dirn{(from.x - 540) * 1.1f + (hash(i, 43) - .5f) * 300, -520 - 520 * hash(i, 44)};
        V p = from + dirn * (t * (.8f + .4f * hash(i, 45)));
        // each time his arms spring up, those still in sight are thrown further
        for (float at : {DOWN1 + .65f, DOWN2 + .65f})
            if (T > at) p = p + dirn * ((T - at) * .5f);
        if (p.y < -150 || p.x < -150 || p.x > 1230) continue;
        crow(p, .55f + .5f * hash(i, 46), std::sin(T * (17 + 6 * hash(i, 47)) + i), dirn.x > 0 ? 1.f : -1.f);
    }
}

// Each time his arms come down, one crow dares to come back, and the spring of an arm throws it off again.
static void daring() {
    for (float at : {DOWN1, DOWN2}) {
        float x = T - at, side = at == DOWN1 ? 1.f : -1.f;
        if (x < -.35f || x > 1.7f) continue;
        V near{540 + side * 330, 850}, out{540 + side * 760, 420};
        if (x < .72f) crow(mix(out, near, smooth(-.35f, .6f, x)), 1.35f, std::sin(T * 20), -side);
        else {
            float y = x - .72f;
            crow(near + V{side * 520 * y, -900 * y + 260 * y * y}, 1.35f, std::sin(T * 34), side, false, -y * 7);
            for (int i = 0; i < 6; i++)  // the feathers it leaves
                oval(near + V{(hash(i, 80) - .5f) * 260 * min(1.f, y * 4), 260 * y * y + (hash(i, 81) - .6f) * 120 + 60 * y}, 26, 8, CROW, .4f, 1 - smooth(.5f, 1, y), y * 5 + i);
        }
    }
}

// ---- the days ---------------------------------------------------------------------------------------------------

static Him act() {
    Him h;
    h.look = {0, 0};
    // twice he eases his arms down, and they spring up again
    for (float at : {DOWN1, DOWN2}) {
        float x = T - at;
        if (x > 0 && x < .65f) h.left = h.right = .9f * smooth(0, .55f, x), h.brow = .5f;
        else if (x >= .65f && x < 1.6f) {
            float y = x - .65f;
            h.left = h.right = .9f * std::exp(-y * 7) * std::cos(y * 24);
            h.brow = 1 - y, h.smile = -.5f;
        }
    }
    if (T < 1.4f) h.smile = .9f - .8f * smooth(.4f, 1.3f, T), h.brow = smooth(.4f, 1.3f, T);
    if (T >= COLD && T < DAYS) {
        h.smile = -.3f, h.brow = .6f, h.lids = .3f;
        if (T > LAND) h.turn = -smooth(LAND, LAND + .5f, T), h.lids = 0, h.look = {250, 1420}, h.smile = 0;
        if (T > HOP) h.look = {250, 930};
        if (T > PULL) h.look = {150, 920}, h.smile = .1f, h.brow = 1;
        float o = smooth(OFFER, OFFER + .9f, T);
        if (o > 0) {
            h.turn = mix(-1, .5f, o), h.look = {800, 940}, h.brow = .3f, h.smile = .1f + .9f * o;
            h.right = -.24f * o;
            h.reach = o;
            h.lean = 14 * o;
            if (T > OFFER + 1.4f) h.look = {915, 760};
            if (T > OFFER + 2.35f) h.lids = 1, h.look = {0, 0};  // shut, over the smile
        }
    }
    if (T >= DAYS) {
        int day = T < DAYS + .75f ? 0 : min(4, 1 + int((T - DAYS - .75f) / .85f));  // one step as each crow leaves
        h.thin = day / 4.f;
        h.smile = 1;
        h.lids = day >= 3 ? 1.f : 0;  // wide awake, until at the last visit he dozes off over his smile
        int visit = max(0, min(3, int((T - DAYS - .2f) / .85f)));
        float to = visit & 1 ? 1.f : -1.f, from = visit ? -to : .5f;
        h.turn = mix(from, to * .5f, smooth(DAYS + .2f + visit * .85f, DAYS + .5f + visit * .85f, T));
        h.look = {540 + to * 330, 860};
        h.left = h.right = .045f * day - .05f;
        h.button = day < 1, h.strip = day < 3, h.hat = T < DAYS + 2.55f;
    }
    return h;
}

// The pole when nothing of him is left on it: the crossbar has slipped its knot at one end and hangs down along it, so
// that nothing upright and crossed stands on the hill, and a green shoot comes up at the foot.
static void bare() {
    line({540, 800}, {540, 1640}, 22, 24, WOOD, 1);
    float swing = std::sin(T * 1.7f) * .025f;
    V knot{552, 900}, end = knot + unit(PI / 2 - .13f + swing) * 470;
    line(knot - unit(PI / 2 - .13f + swing) * 30, end, 17, 17, WOOD, 1);
    line({516, 884}, {578, 918}, 7, 7, STRAWD);
    line({516, 918}, {578, 886}, 7, 7, STRAWD);
    bend(knot, {628, 930}, {622 + std::sin(T * 2) * 10, 1045}, 5, STRAW);
    bend(knot + V{-22, 6}, {462, 960}, {470 + std::sin(T * 2.6f) * 14, 1080}, 6, RED);
    V foot{500, 1630};
    float nod = std::sin(T * 2.2f) * 6;
    bend(foot, foot + V{-4, -60}, foot + V{nod, -112}, 9, rgb(0x3f7a2c));
    for (float s : {-1.f, 1.f}) oval(foot + V{nod + s * 30, -112}, 34, 16, rgb(0x6fc04a), .5f, 1, s * -.45f);
}

// ---- the tree ---------------------------------------------------------------------------------------------------

static void leaves(V c, float r, int seed) {
    if (spring() < .5f) return;
    for (int i = 0; i < 26; i++) {
        float a = 2 * PI * hash(i, seed), d = r * std::sqrt(hash(i, seed + 1));
        V p = c + V{std::cos(a) * d * 1.3f, std::sin(a) * d * .8f};
        oval(p, 40, 24, i % 3 ? rgb(0x5f9c46) : rgb(0x86bb52), .6f, 1, hash(i, seed + 2) * 3 + std::sin(T * 2 + i) * .08f);
        if (i % 6 == 0) oval(p + V{20, 10}, 17, 17, rgb(0xffd9df), .4f);
    }
}

static void tree() {
    line({1150, 1420}, {1060, 200}, 100, 74, BARK, 1.5f);
    line({1060, 200}, {980, -1500}, 74, 40, BARK, 1.5f);
    bend({1060, 260}, {720, 120}, {120, 20}, 34, BARK);
    bend({1040, -200}, {700, -330}, {180, -560}, 30, BARK);
    bend({1000, -760}, {760, -900}, {60, -1040}, 34, BARK);
    bend({420, -15}, {330, -90}, {180, -150}, 12, BARK);
    bend({600, -400}, {640, -520}, {760, -590}, 12, BARK);
    bend({1080, 520}, {760, 360}, {330, 330}, 24, BARK);
    leaves({90, -30}, 150, 3), leaves({840, -420}, 190, 9), leaves({100, -620}, 160, 15), leaves({960, -1240}, 230, 21),
        leaves({60, -1150}, 170, 27), leaves({760, 30}, 150, 33), leaves({920, 520}, 150, 39), leaves({330, 320}, 150, 45), leaves({640, 230}, 110, 51), leaves({560, -270}, 90, 57);
}

// A nest's back half, then `inside`, then its front, so that things sit in it.
template <class F> static void nest(V c, float k, int seed, F inside) {
    oval(c, 190 * k, 66 * k, rgb(0x5d4230), 1);
    auto twigs = [&](float from, float to, int n, int sd) {
        for (int i = 0; i < n; i++) {
            float a = mix(from, to, hash(i, sd)), r = .82f + .3f * hash(i, sd + 1);
            V p = c + V{std::cos(a) * 190 * r, std::sin(a) * 74 * r + max(0.f, std::sin(a)) * 46 * hash(i, sd + 2)} * k;
            V d = unit(a + PI / 2 + (hash(i, sd + 3) - .5f) * .8f) * (78 * k);
            line(p - d, p + d, 6 * k, 3 * k, i % 7 == 0 ? STRAW : i % 3 ? TWIG : rgb(0x6c4a33), .25f);
        }
    };
    twigs(PI, 2 * PI, 46, seed);
    inside();
    std::vector<V> bowl;
    for (int i = 0; i <= 18; i++) bowl.push_back(c + V{std::cos(PI * i / 18) * 196, std::sin(PI * i / 18) * 126 + 6} * k);
    poly(bowl, rgb(0x7a573c), 1);
    twigs(0, PI, 90, seed + 7);
}

static void chick(V c, float k, float phase, float arms = 0, float foot = 0) {
    float open = max(0.f, std::sin(T * 7 + phase));
    float bob = std::sin(T * 5 + phase) * 7;
    c.y += bob;
    oval(c + V{0, 40} * k, 58 * k, 62 * k, CROW, .6f);
    if (arms > 0)  // its wings held out straight and level, as he held his
        for (float s : {-1.f, 1.f}) {  // up on its legs, to its full height
            V hip = c + V{s * 20, 90} * k;
            line(hip, {c.x + s * 30 * k, max(hip.y, foot)}, 9 * k, 8 * k, rgb(0xd9921e), .5f);
        }
    if (arms > 0) oval(c + V{0, 40 + 16 * arms} * k, 56 * k, (62 + 14 * arms) * k, CROW, .6f);
    if (arms > 0)
        for (float s : {-1.f, 1.f}) {
            V a = c + V{s * 34, 42} * k, b = a + V{s * 108 * arms, -6 + 4 * std::sin(T * 9)} * k;
            poly({a + V{0, -20} * k, b + V{0, -15} * k, b + V{s * 22, -7} * k, b + V{s * 4, 2} * k, b + V{s * 24, 12} * k, b + V{0, 17} * k, a + V{0, 26} * k}, WING, .6f);
        }
    oval(c, 50 * k, 46 * k, WING);
    for (int i = -1; i <= 1; i++) line(c + V{i * 9.f, -40} * k, c + V{i * 20.f, -68} * k, 4 * k, 1.5f * k, WING);
    for (float s : {-1.f, 1.f}) {
        oval(c + V{s * 23, -10} * k, 15 * k, 15 * k, WHITE);
        oval(c + V{s * 21, -9} * k, 8.5f * k, 8.5f * k, INK);
        oval(c + V{s * 21 - 3, -13} * k, 3 * k, 3 * k, WHITE);
    }
    poly({c + V{-20, 12} * k, c + V{0, 2 - 24 * open} * k, c + V{20, 12} * k}, MUSTARD, .3f);
    if (open > .1f) poly({c + V{-16, 13} * k, c + V{0, 14 - 6 * open} * k, c + V{16, 13} * k, c + V{0, 18 + 20 * open} * k}, RED, 0);
    poly({c + V{-19, 14} * k, c + V{19, 14} * k, c + V{0, 20 + 30 * open} * k}, rgb(0xd9921e), .3f);
}

static const V N1{320, -130}, N2{690, -560}, N3{500, -1070};

static void nests() {
    nest(N1, 1, 100, [] {  // straw, and his big button
        for (int i = 0; i < 26; i++) line(N1 + V{-150 + 300 * hash(i, 50), -34 * hash(i, 51)}, N1 + V{-150 + 300 * hash(i, 52), 20 - 70 * hash(i, 53)}, 5, 2, STRAW);
        V b = N1 + V{-5, -28};
        oval(b, 72, 72, MUSTARD, 1);
        oval(b, 54, 54, rgb(0xffc647), 0);
        for (float s : {-1.f, 1.f}) oval(b + V{s * 23, 0}, 11, 11, INK);
        glow(b + V{-28, -32}, 24 * max(0.f, std::sin(T * 4)), WHITE, .9f);
        for (float s : {-1.f, 1.f}) oval(N1 + V{s * 112, -14}, 34, 46, rgb(0x9fd6cf), .7f, 1, s * .3f);  // two eggs
    });
    nest(N2, 1, 200, [] {  // the strip of his shirt
        auto cloth = [](V p) { return shirt(p.x - N2.x, p.y - N2.y); };
        piece({N2 + V{-170, -40}, N2 + V{-60, -74}, N2 + V{70, -52}, N2 + V{168, -80}, N2 + V{150, 30}, N2 + V{-150, 34}}, cloth, 1);
    });
    V hang{std::sin(T * 2.3f) * 14, 0};
    piece({N2 + V{100, 0}, N2 + V{176, -10}, N2 + V{196, 110} + hang * .5f, N2 + V{214, 230} + hang, N2 + V{186, 205} + hang, N2 + V{150, 250} + hang, N2 + V{134, 120} + hang * .5f},
          [](V p) { return shirt(p.x - N2.x, p.y - N2.y); }, 1);
    // the hat, upside down, is the third nest
    V h = N3;
    auto crown = [&](float x, float y) { return h + V{x, y}; };
    poly(ring(crown(0, 0), 320, 66), rgb(0x7d5238), 1);
    poly(ring(crown(0, 4), 190, 38), rgb(0x2e1d18), 0);
    for (int i = 0; i < 24; i++) line(crown(-170 + 340 * hash(i, 60), 8), crown(-190 + 380 * hash(i, 61), -46 * hash(i, 62)), 6, 2, STRAW);
    for (int i = 0; i < 20; i++) {
        float x = -180 + 360 * hash(i, 63);
        line(crown(x, 0), crown(x * 1.35f + (hash(i, 64) - .5f) * 70, -50 - 90 * hash(i, 65)), 6, 2, i % 3 ? STRAW : STRAWD);
    }
    float x = T - 26.6f;  // the middle one stands up and does what he did
    float arms = x < 0 ? 0 : 1 - std::exp(-x * 7) * std::cos(x * 17);
    chick(crown(2, -92 - 175 * arms), 1.35f, 2.0f, arms, crown(0, -40).y);
    chick(crown(-118, -62), 1.2f, 0);
    chick(crown(122, -56), 1.15f, 4.1f);
    std::vector<V> cup;
    for (int i = 0; i <= 10; i++) cup.push_back(crown(-190 + 38.f * i, 36 * std::sin(PI * i / 10.f)));
    cup.push_back(crown(160, 200)), cup.push_back(crown(90, 262)), cup.push_back(crown(-70, 268)), cup.push_back(crown(-165, 205));
    poly(cup, HAT, 1);
    piece({crown(-186, 46), crown(-90, 74), crown(0, 80), crown(90, 74), crown(186, 46), crown(176, 118), crown(90, 146), crown(0, 152), crown(-90, 146), crown(-178, 118)},
          [](V p) { return shirt(p.x - N3.x, p.y - N3.y); }, 0);
    std::vector<V> brim;
    for (int i = 0; i <= 18; i++) brim.push_back(crown(std::cos(PI * i / 18) * 320, std::sin(PI * i / 18) * 66));
    for (int i = 18; i >= 0; i--) brim.push_back(crown(std::cos(PI * i / 18) * 190, std::sin(PI * i / 18) * 38 + 4));
    poly(brim, rgb(0x8d5f42), .6f);
}

// ---- the film ---------------------------------------------------------------------------------------------------

struct Key { float t, x, y, z; };

static void camera() {
    // held keys: the camera eases from one to the next, and a repeated time is a cut
    static const Key keys[] = {
        {0, 540, 960, 1.10f}, {1.6f, 540, 990, 1.0f}, {5.2f, 540, 985, 1.04f}, {5.2f, 470, 1060, 1.12f}, {7.3f, 450, 1040, 1.18f},
        {8.2f, 330, 940, 1.65f}, {9.3f, 340, 935, 1.7f}, {10.4f, 680, 890, 1.42f}, {12.6f, 665, 890, 1.52f}, {12.6f, 540, 1000, 1.02f},
        {16.2f, 540, 990, 1.1f}, {16.2f, 540, 1010, .96f}, {18.3f, 540, 960, 1.0f}, {19.5f, 340, -150, 1.9f}, {20.6f, 350, -155, 1.98f},
        {21.4f, 700, -500, 1.8f}, {22.5f, 705, -495, 1.88f}, {23.6f, 500, -1300, 1.42f}, {29.6f, 500, -1340, 1.56f},
    };
    constexpr int n = sizeof keys / sizeof *keys;
    int i = 0;
    while (i + 2 < n && T >= keys[i + 1].t) i++;
    Key a = keys[i], b = keys[i + 1];
    float u = smooth(a.t, b.t, T);
    CX = mix(a.x, b.x, u), CY = mix(a.y, b.y, u), Z = mix(a.z, b.z, u);
}

// The crow that takes the first straw, with a white feather so that she is known again.
static void first_crow(const Him &h) {
    if (T < LAND - .5f || T >= DAYS) return;
    V ground{250, 1430}, arm{262, 892}, next{915, 820};
    if (T < LAND) {
        float u = smooth(LAND - .5f, LAND, T);
        crow(mix(V{-140, 900}, ground, u), 1.25f, std::sin(T * 19), 1, true);
    } else if (T < HOP) {
        float peck = std::max(0.f, std::sin((T - LAND) * 9)) * (T > LAND + .5f ? .3f : 0);
        crow(ground, 1.25f, -2, 1, true, peck);
    } else if (T < HOP + .55f) {
        float u = smooth(HOP, HOP + .55f, T);
        crow(mix(ground, arm, u) + V{0, -130 * std::sin(u * PI)}, 1.25f, std::sin(T * 19), u < .7f ? 1.f : -1.f, true);
    } else if (T < OFFER + 1.4f) {
        float dip = smooth(PULL - .5f, PULL - .1f, T), up = smooth(PULL + .1f, PULL + .6f, T);
        V p = arm + V{34 * up, 0};
        float tip = .52f * dip * (1 - up);
        crow(p, 1.25f, T > PULL && T < PULL + .5f ? std::sin(T * 24) * .5f : -2, -1, true, tip);
        // the beak's end, turned as the crow turns it; the straw leaves the cuff in it
        V mouth = p + V{-88 * std::cos(tip) - 68 * std::sin(tip), 88 * std::sin(tip) - 68 * std::cos(tip)} * 1.25f;
        if (dip >= 1) {
            float free = smooth(PULL + .35f, PULL + .65f, T);
            V root = mix(V{186, 938}, mouth + V{-118, 46}, free);
            line(root, mouth + V{34, -13}, 9, 5, STRAW, .6f);
        }
    } else {
        float u = smooth(OFFER + 1.4f, OFFER + 2.3f, T);
        V p = mix(arm, next, u) + V{0, -430 * std::sin(u * PI)};
        crow(p, 1.25f, u < 1 ? std::sin(T * 19) : -2, u < 1 ? 1.f : -1.f, true);
        if (u >= 1) {
            float tug = smooth(OFFER + 2.6f, OFFER + 3.0f, T);
            V m = p + V{-112, -82};
            line(mix(V{925, 885}, m + V{-30, 8}, tug), mix(V{1010, 870}, m + V{80, -14}, tug), 6, 4, STRAW, .4f);
        }
    }
    (void)h;
}

// Many days: they come and go, each leaving with a piece of him.
static void visitors() {
    if (T < DAYS || T >= SPRING) return;
    for (int i = 0; i < 4; i++) {
        float x = (T - DAYS - i * .85f) / 1.5f;
        if (x < 0 || x > 1) continue;
        float side = i & 1 ? 1.f : -1.f;
        V perch{540 + side * 205, 885}, out{540 + side * 750, 260};
        V p = x < .4f ? mix(out + V{0, 150}, perch, smooth(0, .4f, x)) : x < .55f ? perch : mix(perch, V{540 + side * 800, 150}, smooth(.55f, 1, x));
        float face = x < .5f ? -side : side;
        crow(p, 1.3f, x > .4f && x < .55f ? -2 : std::sin(T * 19 + i), face, i == 0);
        if (x > .5f) {
            V m = p + V{face * 118, -88};
            if (i == 0) oval(m, 30, 30, MUSTARD, .5f), oval(m + V{-9, 0}, 4, 4, INK), oval(m + V{9, 0}, 4, 4, INK);
            else if (i == 1) line(m, m + V{-face * 60, 70}, 5, 3, STRAW), line(m, m + V{-face * 20, 90}, 5, 3, STRAWD);
            else if (i == 2) piece({m, m + V{26, 6}, m + V{-face * 20 + 20, 150}, m + V{-face * 40 - 12, 128}}, [=](V q) { return shirt(q.x - m.x, q.y - m.y); }, .5f);
        }
    }
    // the last takes the hat, two of them between it
    float x = smooth(DAYS + 2.55f, DAYS + 3.6f, T);
    if (T >= DAYS + 2.55f) {
        V p = mix(V{540, 640}, V{700, -80}, x);
        hat(p, 1, -.25f * x);
        crow(p + V{-150, -110}, 1.1f, std::sin(T * 19), 1);
        crow(p + V{160, -120}, 1.1f, std::sin(T * 19 + 2), -1);
    }
}

static void frame() {
    camera();
    Him h = act();
    float high = smooth(CLIMB, CLIMB + 2, T);
    sky(high);
    field();
    tree();
    if (T < SPRING) {
        body(h);
        if (h.hat) hat({540 + std::sin(T * 1.4f) * 9 + h.lean * 1.5f + h.turn * 20, 638 + 40 * h.thin}, 1, -.09f + .05f * h.turn);
    } else bare();
    burst();
    daring();
    first_crow(h);
    visitors();
    nests();
    if (T > 23.4f) {  // their mother comes home to them with something to eat
        float u = smooth(23.4f, 24.6f, T);
        V p = mix(V{1100, -1500}, V{805, -1100}, u);
        float tip = u < 1 ? 0 : .12f + .12f * std::sin(T * 3) + .3f * std::sin(clamp01((T - 25.4f) / .8f) * PI);
        crow(p, 1.5f, u < 1 ? std::sin(T * 18) : -2, -1, true, tip);
        if (T < 25.8f) {  // a worm, until one of them has it
            V m = p + V{-86 * std::cos(tip) - 68 * std::sin(tip), 86 * std::sin(tip) - 68 * std::cos(tip)} * 1.5f;
            float w = std::sin(T * 13) * 14;
            bend(m, m + V{-16 + w, 34}, m + V{-2 - w, 66}, 9, rgb(0xe8838c));
        }
    }
    // frost in the air, then petals
    float c = cold(), s = spring();
    CX = 540, CY = 960, Z = 1;
    for (int i = 0; i < 40; i++) {
        V p{std::fmod(hash(i, 70) * 1080 + T * (14 + 30 * hash(i, 71)), 1080.f), std::fmod(hash(i, 72) * 1920 + T * (20 + 50 * s), 1920.f)};
        if (s > .5f && i < 22) oval(p + V{std::sin(T * 2 + i) * 30, 0}, 13, 8, rgb(0xffdbe4), .4f, .95f, T * 2 + i);
        else if (c > .5f) oval(p, 3, 3, WHITE, 0, .7f * std::max(0.f, std::sin(T * 3 + i)));
    }
}

int main(int, char **argv) {
    int number = std::atoi(argv[1]);
    T = number / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .3f * (vx * vx + vy * vy);
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
