// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V129, "The wall": our own cut-paper painter. Usage: wall FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// The house on the left and the wall on the right are one list of brick places, offset by `DX`: a brick taken from the
// house, top row first, is set on the wall, bottom row first. So the wall ends in his house's own shape without
// anybody drawing it twice, and the house loses in plain sight exactly what the wall gains. His window moves across
// when the house comes down to it, and his door last of all. The armchair and the standing lamp are painted behind
// the house from the first frame, and only the bricks hide them.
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

static const C INK = rgb(0x2a2035), WHITE = rgb(0xffffff), CREAM = rgb(0xfbf0d9), SKIN = rgb(0xeaab84), HAIR = rgb(0x4a2f2a),
               BRICK = rgb(0x2f62c9), BRICKL = rgb(0x4a82e0), TILE = rgb(0x6d3f55), DOOR = rgb(0xf5b921), LEAF = rgb(0xd9481f),
               SHIRT = rgb(0xf3e6cc), TROUSER = rgb(0x6b5445), STRAP = rgb(0x8c3f34), WOOD = rgb(0x8a5a36), CHAIR = rgb(0x3f8f6a);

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
// A piece of paper: its shadow, then itself, with a little grain that stays with the piece.
template <class P> static void piece(const std::vector<V> &w, P paint, float lift = 1, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    if (lift > 0)
        for (int i = 1; i <= 3; i++) {
            std::vector<V> s;
            for (V q : v) s.push_back(q + V{4.f * i, 6.f * i} * (lift * Z));
            raw(s, [](V) { return INK; }, .09f * a);
        }
    V o = v[0];
    raw(v, [&](V p) {
        C c = paint(V{(p.x - 540) / Z + CX, (p.y - 960) / Z + CY});
        float g = (hash(std::floor((p.x - o.x) / 3), std::floor((p.y - o.y) / 3)) - .5f) * .035f;
        return C{c.r + g, c.g + g, c.b + g};
    }, a);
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

static float ease(float t) { t = clamp01(t); return t * t * (3 - 2 * t); }
static float at(float a, float b) { return ease((T - a) / (b - a)); }
static float spring(float x, float k = 7, float f = 17) { return x <= 0 ? 0 : 1 - std::exp(-x * k) * std::cos(x * f); }
static void rect(float x0, float y0, float x1, float y1, C c, float lift = 0, float a = 1) { poly({{x0, y0}, {x1, y0}, {x1, y1}, {x0, y1}}, c, lift, a); }

constexpr float GY = 1450, BW = 112, BH = 52, HX = 42, DX = 548;
constexpr float DOOR0 = 154, DOOR1 = 294, DOORH = 4 * BH;
constexpr float T_GAP = 15.3f, T_DOOR = 16.9f, T_SET = 18.5f, T_TURN = 19.6f, T_KNOCK = 22.4f, T_OPEN = 22.9f, T_HEAD = 25.0f;

// ---- the bricks -------------------------------------------------------------------------------------------------

struct Brick { float x, y, w; int row; };

// Every brick place of the house, bottom row first: twelve rows of four, then a gable of three, two, and one.
static std::vector<Brick> places() {
    std::vector<Brick> v;
    for (int r = 0; r < 15; r++) {
        int n = r < 12 ? 4 : 15 - r;
        for (int i = 0; i < n; i++) v.push_back({(4 - n) * BW / 2 + i * BW, GY - (r + 1) * BH, BW, r});
    }
    return v;
}
static const std::vector<Brick> B = places();
static const int N = int(B.size());

// When the brick with this number (in the order taken) lands on the wall.
static float landing(int k) {
    static const float t[][2] = {{0, 5.3f}, {3, 7.0f}, {14, 9.6f}, {30, 12.4f}, {46, 14.4f}, {53, 15.3f}};
    for (int i = 1; i < 6; i++)
        if (k <= t[i][0]) return mix(t[i - 1][1], t[i][1], (k - t[i - 1][0]) / (t[i][0] - t[i - 1][0]));
    return 15.3f;
}
static float flight(int k) { return k < 4 ? .8f : .7f; }

// One brick, cut to leave the doorway open where it crosses it.
static void brick(float x, float y, float w, int k, bool doorway, float ox) {
    C c = mix(BRICK, BRICKL, hash(float(k), 3) * .8f);
    auto part = [&](float a, float b) {
        if (b - a < 3) return;
        rect(a, y, b, y + BH, rgb(0x1f3f86));  // mortar, so that nothing behind shows through a joint
        rect(a + 2, y + 2, b - 2, y + BH - 2, c, .35f);
        line({a + 9, y + 11}, {b - 9, y + 11}, 2.5f, 2.5f, WHITE, 0, .28f);
    };
    if (doorway) part(x, min(x + w, ox + DOOR0)), part(max(x, ox + DOOR1), x + w);
    else part(x, x + w);
}

static void door(float x, float open) {  // `x` is its left edge; it stands on the ground
    float w = (DOOR1 - DOOR0) * (1 - .82f * open);
    rect(x - 10, GY - DOORH - 10, x, GY, CREAM, .5f);
    rect(x + 140, GY - DOORH - 10, x + 150, GY, CREAM, .5f);
    rect(x - 10, GY - DOORH - 12, x + 150, GY - DOORH + 2, CREAM, .5f);
    rect(x, GY - DOORH, x + w, GY, DOOR, .5f);
    if (open < .5f) {
        for (float y : {GY - 190, GY - 92}) rect(x + 22, y, x + w - 22, y + 70, rgb(0xe0a310), 0);
        oval({x + w - 18, GY - 100}, 9, 9, INK, .3f);
    }
}

// His window: a warm room, a striped curtain, a little lamp on the sill. `lit` is how much the evening shows it.
static void window(V p, float lit) {
    rect(p.x - 100, p.y - 82, p.x + 100, p.y + 82, CREAM, .8f);
    rect(p.x - 86, p.y - 68, p.x + 86, p.y + 68, mix(rgb(0x7fa7b8), rgb(0xffd36b), lit));
    for (int i = 0; i < 4; i++) {
        float x = p.x - 86 + i * 22, sway = std::sin(T * 1.8f + i * .5f) * 4;
        poly({{x, p.y - 68}, {x + 22, p.y - 68}, {x + 14 + sway - i * 3, p.y + 56}, {x - 6 + sway, p.y + 62}}, i % 2 ? CREAM : rgb(0xe2546a), .15f);
    }
    line({p.x + 44, p.y + 66}, {p.x + 44, p.y + 30}, 5, 4, INK);
    poly({{p.x + 20, p.y + 34}, {p.x + 68, p.y + 34}, {p.x + 56, p.y}, {p.x + 32, p.y}}, rgb(0xfff0b0), .3f);
    rect(p.x - 2, p.y - 68, p.x + 4, p.y + 68, CREAM, 0);
    rect(p.x - 108, p.y + 76, p.x + 108, p.y + 92, WOOD, .5f);
}

// ---- leaves ------------------------------------------------------------------------------------------------------

static void leaf(V p, float r, float a) {
    V u = unit(a), w{-u.y, u.x};
    poly({p - u * r, p - u * (r * .3f) - w * (r * .62f), p + u * (r * .35f) - w * (r * .4f), p + u * r,
          p + u * (r * .35f) + w * (r * .46f), p - u * (r * .35f) + w * (r * .58f)}, LEAF, .7f);
    line(p - u * (r * 1.35f), p + u * (r * .55f), 2.6f, 1.2f, rgb(0x8d2a12));
}
// A leaf from the tree to a place: it rides an arc that tops at `high`, rocking, and lies where it lands.
static void sail(float t0, float dur, V from, V to, float high, float r = 30) {
    float t = (T - t0) / dur;
    if (t < 0) return;
    float u = clamp01(t);
    V p = mix(from, to, u);
    p.y -= std::sin(u * PI) * high;
    p.x += std::sin(u * 11) * 22 * (1 - u);
    leaf(p, r, t < 1 ? std::sin(u * 13) * .9f : .25f);
}

// ---- people ------------------------------------------------------------------------------------------------------

// A head with a turned face: `turn` slides the features left or right, `twitch` screws up one eye.
static void head(V c, float r, float turn, float tilt, float shut, float twitch, float mouth, V look, bool woman, float frown = .1f, float raise = 0) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    C hair = woman ? rgb(0xb9b0c4) : HAIR;
    if (woman) oval(P(-turn * .2f, -1.05f), r * .5f, r * .46f, hair, .5f);
    oval(P(0, 0), r, r * 1.08f, SKIN, 1, 1, tilt);
    oval(P(-turn * 2.9f - .02f, .1f), r * .17f, r * .23f, SKIN, .2f);
    std::vector<V> cap;
    for (int i = 0; i <= 14; i++) { float a = PI + PI * i / 14; cap.push_back(P(std::cos(a) * 1.08f, std::sin(a) * 1.15f - .06f)); }
    if (woman) cap.push_back(P(.8f, -.4f)), cap.push_back(P(turn, -.66f)), cap.push_back(P(-.8f, -.4f));
    else cap.push_back(P(.86f + turn * .3f, -.55f)), cap.push_back(P(.2f + turn, -.72f)), cap.push_back(P(-.3f, -.6f)), cap.push_back(P(-.92f, .02f));
    poly(cap, hair, .3f);
    for (float s : {-1.f, 1.f}) {
        V e = P(s * .36f + turn, .0f);
        float sq = s > 0 ? twitch : 0;
        if (shut > .5f) bend(e + u * (-.2f * r), e - w * (.2f * r), e + u * (.2f * r), r * .065f, INK);
        else {
            oval(e, r * .2f, r * .21f * (1 - .75f * sq), WHITE);
            oval(e + look * (r * .08f), r * .11f, r * .12f * (1 - .7f * sq), INK);
            oval(e + look * (r * .08f) + V{-r * .04f, -r * .05f}, r * .035f, r * .035f, WHITE);
        }
        float f = woman ? -.06f : frown * (1 - shut);
        V b = P(s * .36f + turn, -.34f - raise * .16f + sq * .1f);
        line(b - u * (.2f * r) + w * ((s > 0 ? f : -f) * r), b + u * (.2f * r) + w * ((s > 0 ? -f : f) * r), r * .075f, r * .065f, woman ? rgb(0x8d839c) : HAIR);
        oval(P(s * .56f + turn * .6f, .38f), r * .2f, r * .12f, rgb(0xe0604e), 0, .32f);
    }
    bend(P(turn * 1.2f, .05f), P(turn * 2.1f, .34f), P(turn * 1.1f, .38f), r * .07f, rgb(0xc77f5f));
    if (!woman) bend(P(turn - .34f, .6f), P(turn, .46f), P(turn + .34f, .6f), r * .13f, HAIR);
    if (mouth > 0) oval(P(turn, .76f), r * .18f, r * .15f * mouth, rgb(0x7c2b2b), 0, 1, tilt);
    else if (woman || shut > .5f) bend(P(turn - .26f, .66f), P(turn, .9f), P(turn + .26f, .66f), r * .065f, rgb(0x8c3b33));
    else line(P(turn - .2f, .77f), P(turn + .2f, .77f), r * .05f, r * .05f, rgb(0x8c3b33));
}

static void hand(V p, float an, float r) {
    V u = unit(an), w{-u.y, u.x};
    if (w.y < 0) w = w * -1;  // the thumb always on the upper side
    line(p - w * (r * .2f), p + u * (r * .5f) - w * (r * 1.05f), r * .32f, r * .24f, SKIN, .2f);
    oval(p + u * (r * .45f), r * .95f, r * .66f, SKIN, .4f, 1, an);
    for (int i = -1; i <= 1; i += 2) line(p + u * (r * .7f) + w * (i * r * .2f), p + u * (r * 1.3f) + w * (i * r * .2f), 1.5f, 1.5f, rgb(0xb8705a));
}
// Shoulder to wrist, the elbow found so that both halves keep their length; `side` picks which way it points.
static void arm(V s, V to, float side, C sleeve) {
    V d = to - s;
    float l = max(1.f, len(d)), a = 92;
    if (l > 2 * a - 4) to = s + d * ((2 * a - 4) / l), d = to - s, l = 2 * a - 4;
    V n{-d.y / l, d.x / l};
    V e = s + d * .5f + n * (side * std::sqrt(max(0.f, a * a - l * l / 4)));
    line(s, e, 27, 21, sleeve, .5f);
    line(e, to, 19, 14, SKIN, .4f);
    V f = to - e;
    hand(to, std::atan2(f.y, f.x), 21);
}

struct Man { float x = 540, face = 1, lean = 0, sit = 0, shut = 0, twitch = 0, mouth = 0, tilt = 0; V look{.6f, 0}, back{}, front{}; bool free = true; float walk = 0, brow = .1f, raise = 0, turn = .2f; V reach{}; float reaching = 0; };

// Him: three and a half heads tall, braces over a cream shirt. `back` and `front` are where his hands are when busy.
static void man(const Man &m) {
    float s = m.sit, bob = std::fabs(std::sin(m.walk)) * 10;
    V hip{m.x - 8 * m.face, GY - 150 + 58 * s - bob};
    V sh{hip.x + m.lean * 80, hip.y - 150 + std::fabs(m.lean) * 14 + std::sin(T * 2.2f) * 2};
    for (float k : {-1.f, 1.f}) {
        float step = std::sin(m.walk + (k > 0 ? PI : 0)) * (m.walk != 0);
        V foot{m.x + k * 42 + step * 42 + 70 * s * m.face, GY - 8 - max(0.f, step) * 22};
        V knee = mix((hip + foot) * .5f + V{k * 8 + 10 * m.face, 0}, V{hip.x + 92 * m.face + k * 14, hip.y + 4}, s);
        line(hip + V{k * 24, 0}, knee, 34, 26, TROUSER, .5f);
        line(knee, foot, 26, 19, TROUSER, .4f);
        oval(foot + V{16 * m.face, 2}, 40, 19, INK, .5f);
    }
    V rest{sh.x - 100 * m.face, sh.y + 164};
    V restf{sh.x + 96 * m.face, sh.y + 164};
    arm(sh + V{-52 * m.face, 22}, m.free ? mix(rest, hip + V{-30, -10}, s) : m.back, -m.face, rgb(0xddceb2));
    poly({{sh.x - 70, sh.y + 4}, {sh.x - 30, sh.y - 18}, {sh.x + 30, sh.y - 18}, {sh.x + 70, sh.y + 4}, {hip.x + 58, hip.y + 24}, {hip.x - 58, hip.y + 24}}, SHIRT, 1);
    for (float k : {-1.f, 1.f}) line(sh + V{k * 34, -8}, hip + V{k * 32, 4}, 9, 9, STRAP);
    rect(hip.x - 58, hip.y + 4, hip.x + 58, hip.y + 26, TROUSER, .2f);
    V hc = sh + V{m.lean * 34, -100};
    line(sh + V{0, -26}, hc + V{0, 50}, 24, 26, SKIN);
    head(hc, 76, m.turn * m.face, m.tilt + m.lean * .25f, m.shut, m.twitch, m.mouth, m.look, false, m.brow, m.raise);
    arm(sh + V{52 * m.face, 22}, m.free ? mix(mix(restf, V{hip.x + 90 * m.face, hip.y - 6}, s), m.reach, m.reaching) : m.front, m.face, SHIRT);
}

// The neighbor: round, a gray bun, a lilac cardigan. `p` is the middle of her shoulders.
static void neighbor(V p, float wave, bool pears) {
    poly({{p.x - 72, p.y}, {p.x - 34, p.y - 22}, {p.x + 34, p.y - 22}, {p.x + 72, p.y}, {p.x + 80, GY}, {p.x - 80, GY}}, rgb(0x9d7bc4), 1);
    line(p + V{0, -20}, p + V{0, 160}, 5, 5, CREAM);
    head(p + V{0, -90}, 66, -.14f, std::sin(T * 2) * .05f - .08f, 0, 0, 0, {-.8f, .2f}, true);
    if (wave > 0) arm(p + V{58, 18}, p + V{106 + std::sin(T * 9) * 30, -96 + 60 * (1 - wave)}, 1, rgb(0x8a68b0));
    if (pears) {
        V b = p + V{-58, 150};
        for (int i = 0; i < 4; i++) {
            V q = b + V{-48 + i * 33.f, -34 - (i % 2) * 16.f};
            oval(q + V{0, 8}, 23, 23, rgb(0xc9d23c), .5f);
            oval(q + V{0, -14}, 14, 18, rgb(0xd9df52), .2f);
            line(q + V{0, -30}, q + V{5, -44}, 3.5f, 3, WOOD);
        }
        poly({{b.x - 84, b.y - 22}, {b.x + 84, b.y - 22}, {b.x + 60, b.y + 46}, {b.x - 60, b.y + 46}}, rgb(0xc08a45), 1);
        for (float y : {-2.f, 20.f}) line(b + V{-72, y}, b + V{72, y}, 4, 4, WOOD);
        arm(p + V{-62, 18}, b + V{-66, -10}, -1, rgb(0x8a68b0));
        arm(p + V{52, 18}, b + V{76, -12}, -1, rgb(0x8a68b0));
    }
}

// ---- the world ---------------------------------------------------------------------------------------------------

static float evening() { return .15f * at(2, 9) + .35f * at(9, 17) + .5f * at(18, 23); }

static void sky() {
    float e = evening();
    for (int y = 0; y < H; y++) {
        float v = clamp01((y - 200.f) / 1200);
        C day = mix(rgb(0x8fd0ea), rgb(0xfdeccb), v), dusk = mix(rgb(0x35306b), rgb(0xf7a17a), std::pow(v, 1.4f));
        C c = mix(day, dusk, e);
        for (int x = 0; x < W; x++) {
            float g = (hash(float(x / 3), float(y / 3)) - .5f) * .03f;
            img[y * W + x] = {c.r + g, c.g + g, c.b + g};
        }
    }
    for (int i = 0; i < 3; i++) {
        float x = std::fmod(150 + i * 430 + T * (9 + i * 3), 1400.f) - 160, y = 420 + i * 95 - (i == 1) * 210;
        C c = mix(CREAM, rgb(0xd5a6c4), e);
        oval({x, y}, 92, 34, c, .5f, .9f), oval({x + 40, y - 22}, 56, 38, c, 0, .9f), oval({x - 46, y - 8}, 44, 28, c, 0, .9f);
    }
    for (int i = 0; i < 24; i++) oval({hash(float(i), 1) * 1080, 260 + hash(float(i), 2) * 460}, 3, 3, CREAM, 0, at(20, 24) * (.4f + .6f * std::fabs(std::sin(T * 2 + i))));
    poly({{-100, 1260}, {140, 1170}, {420, 1230}, {700, 1140}, {960, 1220}, {1180, 1180}, {1180, GY}, {-100, GY}}, mix(rgb(0x9ec4a8), rgb(0x6d5c8c), e), .6f);
    poly({{-100, 1330}, {260, 1275}, {600, 1340}, {880, 1280}, {1180, 1320}, {1180, GY}, {-100, GY}}, mix(rgb(0x6fa883), rgb(0x52497a), e), .6f);
}

static void tree() {
    line({968, 1400}, {952, 820}, 42, 26, WOOD, 1);
    bend({958, 1000}, {900, 880}, {816, 800}, 17, WOOD);
    bend({952, 920}, {1010, 820}, {1050, 690}, 15, WOOD);
    static const float c[][3] = {{820, 760, 120}, {960, 640, 170}, {1070, 780, 130}, {900, 540, 100}, {1040, 540, 90}, {790, 620, 95}, {940, 800, 110}};
    for (int i = 0; i < 7; i++) {
        float sway = std::sin(T * 1.3f + i) * 6;
        oval({c[i][0] + sway, c[i][1]}, c[i][2], c[i][2] * .86f, mix(rgb(0xc0521f), rgb(0xe2782c), hash(float(i), 7)), 1);
    }
    for (int i = 0; i < 70; i++) {
        int k = i % 7;
        V p{c[k][0] + (hash(float(i), 11) - .5f) * c[k][2] * 1.7f + std::sin(T * 1.3f + k) * 6, c[k][1] + (hash(float(i), 12) - .5f) * c[k][2] * 1.4f};
        oval(p, 17, 9, mix(rgb(0xf29b34), LEAF, hash(float(i), 13)), .25f, 1, hash(float(i), 14) * 6);
    }
}

static void fence() {
    for (float y : {1296.f, 1390.f}) rect(520, y, 1130, y + 18, rgb(0xd9c9a8), .4f);
    for (float x = 538; x < 1120; x += 66) poly({{x, 1262}, {x + 19, 1236}, {x + 38, 1262}, {x + 38, 1446}, {x, 1446}}, CREAM, .6f);
}

static void lawn() {
    float e = evening();
    rect(-100, GY - 6, 1180, 2100, mix(rgb(0x63b04a), rgb(0x3d6a57), e), .5f);
    for (int i = -8; i < 9; i++)  // mown stripes, running away from us
        poly({{540 + i * 116.f, GY - 6}, {540 + i * 116.f + 58, GY - 6}, {540 + (i + .5f) * 330.f, 2100}, {540 + i * 330.f, 2100}}, mix(rgb(0x72c056), rgb(0x477a60), e), 0);
    for (int i = 0; i < 9; i++) line({-60, 1482 + i * i * 7.f}, {1140, 1482 + i * i * 7.f}, 1.5f, 1.5f, rgb(0x3f8a38), 0, .35f);
}

static void chair() {  // out of doors only when the house is gone
    V c{178, GY};
    rect(58, GY - 14, 470, GY + 16, rgb(0xb5485a), .3f);
    for (float x : {100.f, 248.f}) line({x, GY - 40}, {x + (x < 170 ? -14 : 14), GY}, 10, 8, WOOD);
    poly({{92, GY - 250}, {130, GY - 290}, {196, GY - 282}, {210, GY - 90}, {96, GY - 80}}, CHAIR, 1);
    poly({{86, GY - 110}, {272, GY - 104}, {266, GY - 36}, {90, GY - 36}}, rgb(0x4aa57a), .8f);
    line({240, GY - 120}, {280, GY - 112}, 24, 24, CHAIR, .5f);
    line({326, GY - 6}, {326, GY - 300}, 7, 6, INK, .5f);
    oval({326, GY - 4}, 46, 10, INK);
    poly({{274, GY - 290}, {378, GY - 290}, {354, GY - 364}, {298, GY - 364}}, rgb(0xfff0b0), 1);
    glow({326, GY - 300}, 190, rgb(0xffd36b), .35f * at(19, 23));
}

static void roofline(float x0, float y, float w, float drop) {  // tiles lying over a gable's edges
    for (float s : {-1.f, 1.f}) {
        V top{x0 + w / 2, y - 20}, low{x0 + w / 2 + s * (w / 2 + 30), y + drop};
        line(top, low, 17, 17, TILE, .8f);
        for (int i = 1; i < 8; i++) oval(mix(top, low, i / 8.f) + V{0, 8}, 19, 15, mix(TILE, rgb(0x8d5670), i % 2), .2f);
    }
}

// The house, then the wall, then whatever is in the air between them.
static void buildings() {
    int taken = 0, set = 0;
    for (int k = 0; k < N; k++) taken += T >= landing(k) - flight(k), set += T >= landing(k);
    bool windowGone = T >= landing(30) - .7f;
    // what is left of the house: the places not yet taken, which are the lowest
    for (int i = 0; i < N - taken; i++) brick(HX + B[i].x, B[i].y, B[i].w, i, B[i].row < 4, HX);
    if (taken == 0) rect(HX + 330, GY - 15 * BH + 20, HX + 392, GY - 13 * BH, rgb(0x8d5670), .5f);
    if (!windowGone) {
        window({HX + 224, GY - 8.5f * BH}, evening());
    }
    if (T < T_DOOR) door(HX + DOOR0, 0);
    // the wall, capped with his roof tiles
    int rows = 0;
    for (int i = 0; i < set; i++) rows = max(rows, B[i].row + 1);
    for (int i = 0; i < set; i++) brick(HX + DX + B[i].x, B[i].y, B[i].w, i, B[i].row < 4, HX + DX);
    if (set > 0 && T >= 5.3f) {
        float top = GY - rows * BH;
        if (rows <= 12) {
            rect(HX + DX - 16, top - 26, HX + DX + 4 * BW + 16, top + 2, TILE, .8f);
            for (float x = HX + DX; x < HX + DX + 4 * BW; x += 44) oval({x + 12, top}, 24, 14, rgb(0x8d5670), .2f);
        } else {  // and stands up into a roof again when the gable is reached
            float g = at(landing(48) - .2f, 15.3f);
            roofline(HX + DX - 6, mix(GY - 12 * BH - 8, GY - 15 * BH, g), 4 * BW + 12, 190 * g);
        }
    }
    // the roof comes off first and flattens into the wall's coping on the way
    float off = at(4.4f, 5.3f);
    if (off < 1) {
        V p = mix(V{HX - 6, GY - 15 * BH}, V{HX + DX - 6, GY - BH - 8}, off);
        p.y -= std::sin(off * PI) * 220;
        roofline(p.x, p.y, 4 * BW + 12, 190 * (1 - off));
    }
    float up = at(landing(30) - .7f, landing(30) + .3f);
    if (windowGone) {
        V from{HX + 224, GY - 8.5f * BH}, to{HX + DX + 224, GY - 8.5f * BH}, p = mix(from, to, up);
        p.y -= std::sin(up * PI) * 150;
        window(p, evening());
    }
    if (evening() > .5f && up >= 1) glow({HX + DX + 224, GY - 8.5f * BH}, 210, rgb(0xffd36b), .3f * at(18, 23));
}

// Bricks on the way: from their place in the house to his back hand, and from his front hand to the wall.
static void flying(V back, V front) {
    for (int k = 0; k < N; k++) {
        float t = (T - (landing(k) - flight(k))) / flight(k);
        if (t < 0 || t >= 1) continue;
        const Brick &from = B[N - 1 - k], &to = B[k];
        V a{HX + from.x + BW / 2, from.y + BH / 2}, b{HX + DX + to.x + BW / 2, to.y + BH / 2}, p;
        if (t < .45f) p = mix(a, back, ease(t / .45f)), p.y -= std::sin(t / .45f * PI) * 90;
        else if (t < .55f) p = mix(back, front, (t - .45f) * 10), p.y -= std::sin((t - .45f) * 10 * PI) * 60;
        else p = mix(front, b, ease((t - .55f) / .45f)), p.y -= std::sin((t - .55f) / .45f * PI) * 60;
        rect(p.x - BW / 2 + 2, p.y - BH / 2 + 2, p.x + BW / 2 - 2, p.y + BH / 2 - 2, mix(BRICK, BRICKL, hash(float(k), 3) * .8f), 1);
    }
}

// ---- what he does -------------------------------------------------------------------------------------------------

static Man acting() {
    Man m;
    m.x = 536;
    V back{426, 1180}, front{646, 1180};
    if (T < 1.0f) m.look = {.7f, .9f}, m.lean = .1f, m.tilt = .1f;
    else if (T < 2.6f) {  // the leaf is at his feet: one eye goes
        m.look = {.7f, .9f}, m.lean = .12f + .18f * at(1.4f, 2.0f), m.tilt = .14f;
        m.twitch = (T > 1.15f) ? std::pow(std::fabs(std::sin((T - 1.15f) * 11)), 2.f) : 0;
    } else if (T < 4.4f) m.look = {.8f, -.7f}, m.lean = -.06f, m.tilt = -.12f;
    else if (T < 15.4f) {  // he builds, eyes forward; never once behind him
        float speed = T < 7 ? 1.25f : T < 12 ? 3.2f : 4.2f, c = std::sin((T - 4.4f) * speed * PI);
        m.free = false;
        m.back = back + V{-18 + c * 16, c * 46};
        m.front = front + V{24 + c * 30, -c * 46};
        m.lean = .08f * c;
        m.look = {.8f, -.5f * at(6, 12)};
        m.tilt = -.1f * at(9, 13);
    } else if (T < 16.4f) {  // one slips through the doorway
        m.look = {.9f, .8f}, m.lean = .12f * at(15.6f, 16.0f);
        m.twitch = std::pow(std::fabs(std::sin((T - 15.4f) * 11)), 2.f);
    } else if (T < T_DOOR) {  // fetching the door, still looking ahead
        float u = at(16.4f, T_DOOR);
        m.x = mix(536, 372, u), m.walk = (T - 16.4f) * 13, m.look = {.9f, .3f};
    } else if (T < T_SET) {
        float u = at(T_DOOR, T_SET);
        m.x = mix(372, 690, u), m.walk = (T - T_DOOR) * 12, m.free = false, m.look = {.9f, 0};
    } else if (T < T_TURN) {  // two claps of the hands, pleased
        m.x = 640 - 100 * at(19.0f, 19.6f);
        float c = std::fabs(std::sin((T - T_SET) * 10));
        m.free = false, m.back = {m.x + 6 - c * 26, 1190}, m.front = {m.x + 34 + c * 26, 1190};
        m.shut = 1, m.tilt = -.08f;
        if (T > 19.3f) m.walk = (T - 19.3f) * 11, m.free = true, m.face = -1, m.look = {-.8f, 0}, m.shut = 0;
    } else if (T < T_TURN + 2.0f) {  // home
        float u = at(T_TURN, T_TURN + .9f);
        m.x = mix(540, 470, u), m.face = -1, m.look = {-1, .1f}, m.turn = .34f;
        float o = at(T_TURN + .7f, T_TURN + 1.0f);
        m.brow = mix(0, -.08f, o), m.raise = o;
        if (u < 1) m.walk = (T - T_TURN) * 9;
        m.mouth = at(T_TURN + .7f, T_TURN + 1.0f) * .9f;
        if (T > T_TURN + 1.3f && T < T_TURN + 1.45f) m.shut = 1;
    } else if (T < T_KNOCK) {  // and there it is
        float u = at(T_TURN + 2.0f, T_TURN + 2.5f);
        m.face = 1, m.x = 470, m.look = {1, -.3f}, m.tilt = -.1f * u, m.turn = .3f;
        m.brow = -.09f, m.raise = 1, m.mouth = .7f * (1 - at(T_TURN + 3.0f, T_TURN + 3.4f));
    } else {
        float u = at(T_KNOCK + .2f, T_KNOCK + 1.0f);
        m.x = mix(470, 400, u), m.face = 1, m.look = {1, -.1f}, m.turn = .28f;
        m.brow = -.06f, m.raise = 1 - .7f * at(T_OPEN + 1.0f, T_OPEN + 1.6f);
        // a pear, taken from the basket and kept
        float take = at(26.0f, 26.6f), keep = at(26.8f, 27.3f);
        m.reaching = take, m.reach = mix(V{578, 1286}, V{536, 1212}, keep);
        m.mouth = .6f * (1 - at(T_OPEN + .5f, T_OPEN + .9f));
        if (T > T_HEAD) m.look = {.2f, -1}, m.tilt = -.06f;
        if (T > T_HEAD + .9f) m.shut = 1, m.mouth = 0, m.tilt = .09f * std::sin((T - T_HEAD) * 5);
    }
    return m;
}

struct Key { float t, x, y, z; };

static void camera() {
    static const Key k[] = {{0, 610, 1190, 2.0f}, {1.9f, 596, 1184, 2.08f}, {3.6f, 540, 960, 1.0f}, {8.6f, 540, 960, 1.0f}, {10.0f, 690, 940, 1.32f},
                            {11.4f, 690, 900, 1.3f}, {12.4f, 540, 960, 1.0f}, {15.0f, 540, 960, 1.02f}, {15.7f, 720, 1270, 1.75f}, {16.4f, 700, 1270, 1.7f},
                            {17.2f, 540, 980, 1.05f}, {19.9f, 540, 960, 1.0f}, {20.9f, 350, 1190, 1.62f}, {21.6f, 345, 1188, 1.68f}, {22.4f, 540, 960, 1.0f}, {24.0f, 565, 1100, 1.12f}, {28.8f, 570, 1100, 1.17f}};
    int i = 1;
    while (i < int(sizeof k / sizeof k[0]) - 1 && T > k[i].t) i++;
    float u = ease((T - k[i - 1].t) / (k[i].t - k[i - 1].t));
    CX = mix(k[i - 1].x, k[i].x, u), CY = mix(k[i - 1].y, k[i].y, u), Z = mix(k[i - 1].z, k[i].z, u);
    CY += std::sin(T * .8f) * 3;
}

static void frame() {
    camera();
    sky();
    tree();
    fence();
    float wave = at(2.6f, 3.0f) * (1 - at(5.6f, 6.1f));
    if (T < 8) neighbor({830, 1270 + 430 * (1 - at(2.3f, 2.9f) + at(6.6f, 7.6f))}, wave, false);
    for (float x : {736.f, 802.f, 868.f}) poly({{x, 1334}, {x + 19, 1308}, {x + 38, 1334}, {x + 38, 1446}, {x, 1446}}, CREAM, .6f);
    lawn();
    chair();
    if (T > 9.9f && T < 13.4f) {  // one more try, over the top; the wall rises in front of her
        V p{962, 1180 + 240 * (1 - spring(T - 9.9f, 6, 9))};
        neighbor(p, 0, false);
        V h = p + V{-86 + std::sin(T * 7) * 16, -112};
        arm(p + V{-56, 16}, h, -1, rgb(0x8a68b0));
        oval(h + V{0, -22}, 23, 23, rgb(0xc9d23c), .5f), oval(h + V{0, -44}, 14, 18, rgb(0xd9df52), .2f);
        line(h + V{0, -60}, h + V{5, -74}, 3.5f, 3, WOOD);
    }
    buildings();
    if (T >= T_OPEN) {  // the door opens from the other side
        float o = at(T_OPEN, T_OPEN + .5f);
        rect(HX + DX + DOOR0, GY - DOORH, HX + DX + DOOR1, GY, rgb(0xf7b98a), 0);
        oval({HX + DX + 224, GY - 90}, 70, 90, rgb(0xd9702c), 0, .8f);
        float come = at(T_OPEN + .3f, T_OPEN + 1.1f);
        door(HX + DX + DOOR0, o);
        if (come > 0) neighbor({mix(HX + DX + 232, 700, come), 1262}, 0, true);
    } else if (T >= T_SET) {
        float knock = T > T_KNOCK && std::fmod(T - T_KNOCK, .22f) < .1f ? 5.f : 0;
        door(HX + DX + DOOR0 + knock, 0);
    }
    Man m = acting();
    if (T >= T_DOOR && T < T_SET) {  // carried across in his arms
        float u = at(T_DOOR, T_SET);
        float x = mix(HX + DOOR0, HX + DX + DOOR0, u), lift = std::sin(u * PI) * 46;
        m.x = x + 10;
        m.back = {x + 2, GY - 150 - lift}, m.front = {x + 138, GY - 166 - lift};
        m.back = {x - 4, GY - 120 - lift}, m.front = {x + 144, GY - 130 - lift};
    }
    if (T > T_KNOCK && T < T_OPEN + .4f)
        for (int i = 0; i < 3; i++) {
            V p{HX + DX + DOOR0 - 34, GY - 180 + i * 48.f};
            float a = PI + (i - 1) * .5f, r = std::fmod((T - T_KNOCK) * 2.4f, 1.f);
            line(p + unit(a) * (r * 30), p + unit(a) * (r * 30 + 36), 6, 3, WHITE, .3f);
        }
    man(m);
    if (T >= T_DOOR && T < T_SET) {
        float u = at(T_DOOR, T_SET), x = mix(HX + DOOR0, HX + DX + DOOR0, u), lift = 30 + std::sin(u * PI) * 46;
        rect(x, GY - DOORH - lift, x + 140, GY - lift, DOOR, 1.4f);
        for (float y : {GY - 190, GY - 92}) rect(x + 22, y - lift, x + 118, y + 70 - lift, rgb(0xe0a310), 0);
        oval({x + 122, GY - 100 - lift}, 9, 9, INK, .3f);
        hand({x + 2, GY - 120 - lift}, 0, 21), hand({x + 138, GY - 136 - lift}, PI, 21);
    }
    if (T > 26.6f) {  // the pear goes where his hand goes
        V q = m.reach + V{8, -16};
        oval(q + V{0, 8}, 23, 23, rgb(0xc9d23c), .5f), oval(q + V{0, -14}, 14, 18, rgb(0xd9df52), .2f);
        line(q + V{0, -30}, q + V{5, -44}, 3.5f, 3, WOOD);
    }
    // the bricks pass through his hands, in front of him
    if (T > 4.4f && T < 15.4f) flying(m.back, m.front);
    // leaves: the first, then each a little lower over a higher wall, then one through the doorway
    sail(0.0f, 1.05f, {700, 1060}, {704, 1442}, 40, 36);
    sail(6.0f, 1.7f, {860, 760}, {468, 1470}, 330);
    sail(8.3f, 1.6f, {900, 640}, {300, 1506}, 300);
    sail(9.9f, 1.7f, {930, 560}, {716, 1496}, 300);
    sail(11.6f, 1.6f, {900, 520}, {392, 1520}, 270);
    if (T > 13.2f && T < 15.0f) {  // this one hits the top and drops back
        float u = clamp01((T - 13.2f) / 1.6f);
        leaf({1140 - 90 * std::sin(u * PI * .9f), 560 + 900 * u * u}, 30, u * 9);
    }
    if (T > 15.0f) {  // blown through the doorway, straight at him, and down
        float u = at(15.0f, 15.7f), d = at(15.7f, 16.5f);
        V p = mix(mix(V{814, 1340}, V{648, 1210}, u), V{672, 1470}, d);
        p.x += std::sin(d * 9) * 30 * (1 - d);
        leaf(p, mix(mix(16.f, 84.f, u), 44.f, d), u < 1 ? u * 7 : .25f + std::sin(d * 8) * (1 - d));
    }
    for (int i = 0; i < 5; i++) {
        float t = std::fmod(T * .16f + i * .21f, 1.f);
        leaf({1150 - 130 * t + std::sin(t * 17 + i) * 30, 700 + i * 60 + 620 * t}, 17, t * 12 + i);
    }
    if (T > T_HEAD - 1.4f) {  // and one more, for his head
        float u = clamp01((T - (T_HEAD - 1.4f)) / 1.4f);
        V to{m.x + 24, 974}, p = mix({700, 420}, to, u);
        p.x += std::sin(u * 12) * 40 * (1 - u);
        leaf(p, 34, u < 1 ? std::sin(u * 14) : .2f);
    }
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        out[3 * i] = (unsigned char)(clamp01(img[i].r) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(img[i].g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(img[i].b) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
