// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V141, "Two chairs": our own flat gouache painter. Usage: chairs FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// A square under calm water. She crosses it by standing on one chair and setting the other ahead, to somebody who has
// none. World units are pixels of the widest view; `O` and `K` place and size a figure, `CX`, `CY`, `Z` are the camera.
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
static V HA{870, 900}, HD{870, 900};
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

static const C CREAM = rgb(0xfaf0d8), WHITE = rgb(0xffffff), PEACH = rgb(0xeaa57c), ROSE = rgb(0xd98a78), OCHRE = rgb(0xe3b45c),
               SKY = rgb(0xbfe0e2), SEA = rgb(0x2f8f90), SEAD = rgb(0x1f6670), RED = rgb(0xd63a32), BLUE = rgb(0x2458c8),
               MUST = rgb(0xf2b632), SKIN = rgb(0xf0b48c), SKIN2 = rgb(0xa86a48), HAIR = rgb(0x2a1c24), GRAY = rgb(0xc9c6cc),
               WOOD = rgb(0x8a5636), GREEN = rgb(0x5d8f52), ROOM = rgb(0x6b3f4a);

constexpr float WATER = 1470;

// The elbow or knee between `a` and `b` for a limb of two halves `l` long, bowing to the side `s`.
static V joint(V a, V b, float l, float s) {
    V d = b - a;
    float dist = max(1.f, len(d));
    float h = dist < 2 * l ? std::sqrt(l * l - dist * dist / 4) : 0;
    return mix(a, b, .5f) + V{-d.y / dist, d.x / dist} * (h * s);
}

enum Who { HER, HIM, OLD };
enum Mood { GLAD, OPEN, SHUT };

// One figure's whole pose. `hip` and `neck` set the line of the body; hands and feet are reached for.
struct Pose {
    V hip, neck, lhand, rhand, lfoot, rfoot;
    float tilt = 0;
    float rbow = 1;  // -1 drops the near elbow, so a hand comes to the mouth from below
    V look{0, 0};
    Mood mood = GLAD;
    bool sat = false;  // knees and elbows are then as given, not reached for
    V lknee{}, rknee{}, lel{}, rel{};
};

static void hand(V p, V from, C skin) {
    V u = p - from;
    u = u * (1 / max(1.f, len(u)));
    V n{-u.y, u.x};
    for (int i = -1; i <= 1; i++) line(p + n * (i * 9.f), p + u * (27.f - std::abs(i) * 4) + n * (i * 12.f), 6, 6, skin, 2.5f);
    line(p - n * 8, p + u * 6 - n * 24, 7, 6, skin, 2.5f);
    oval(p + u * 6, 17, 15, skin, 0, 1, std::atan2(u.y, u.x));
}

static void head(V c, Who who, V look, float tilt, Mood mood) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * x + w * y; };
    C skin = who == HIM ? SKIN2 : SKIN;
    if (who == HER) poly({P(-88, -20), P(-70, -80), P(0, -98), P(72, -78), P(92, -10), P(86, 62), P(52, 56), P(-52, 56), P(-92, 66)}, HAIR, 4);
    if (who == OLD) oval(P(0, -88), 40, 34, GRAY, 4);
    for (float s : {-1.f, 1.f}) oval(P(s * 68, 8), 13, 18, skin, 3);
    oval(c, 70, 76, skin, 4, 1, tilt);
    if (who == HER) {
        poly({P(-76, -8), P(-66, -60), P(-20, -84), P(34, -82), P(70, -52), P(78, -6), P(40, -36), P(0, -46), P(-30, -38), P(-52, -20)}, HAIR, 3);
        bend(P(20, -82), P(54, -112), P(70, -92), 3, HAIR);
    } else if (who == HIM) {
        for (int i = 0; i < 9; i++) { float a = PI * (1.02f + .12f * i); oval(P(std::cos(a) * 66, std::sin(a) * 68), 27, 25, HAIR, 3); }
        poly({P(-64, 16), P(-34, 36), P(0, 28), P(34, 36), P(64, 16), P(56, 64), P(22, 90), P(-22, 90), P(-56, 64)}, HAIR, 3);
    } else
        poly({P(-72, -4), P(-62, -56), P(-16, -80), P(40, -76), P(72, -36), P(72, 0), P(40, -42), P(-8, -44), P(-44, -34)}, GRAY, 3);
    bool blink = std::fmod(T + int(who) * .9f, 3.1f) < .12f;
    for (float s : {-1.f, 1.f}) {
        V e = P(s * 27, -4);
        if (mood == SHUT || blink) bend(e + V{-11, 2}, e + V{0, -9}, e + V{11, 2}, 3.5f, INK);
        else {
            oval(e, 13, mood == OPEN ? 17 : 14, WHITE, 2.5f);
            oval(e + look * 5, 7, 8, INK);
            oval(e + look * 5 + V{-2, -3}, 3, 3, WHITE);
        }
        bend(P(s * 40, -26), P(s * 27, mood == OPEN ? -46 : -34), P(s * 13, -28), 3.5f, who == OLD ? rgb(0x77707c) : HAIR);
        oval(P(s * 44, 22), 13, 9, RED, 0, .28f);
        if (who == OLD) { bend(e + V{-19, 0}, e + V{-18, 22}, e + V{0, 20}, 2.5f, INK); bend(e + V{0, 20}, e + V{18, 22}, e + V{19, 0}, 2.5f, INK); bend(e + V{-19, 0}, e + V{0, -24}, e + V{19, 0}, 2.5f, INK); }
    }
    bend(P(-4, 4), P(8, 20), P(-6, 22), 3, mix(skin, INK, .4f));
    C lip = who == HIM ? rgb(0xf0b48c) : rgb(0x8a3030);
    if (mood == OPEN) oval(P(0, 46), 13, 17, rgb(0x6a2028), 3);
    else if (mood == SHUT) bend(P(-22, 40), P(0, 66), P(22, 40), 4.5f, lip);
    else bend(P(-18, 43), P(0, 56), P(18, 43), 4, lip);
}

// Draws a figure about 620 units tall from feet to crown.
static void person(const Pose &q, Who who) {
    C skin = who == HIM ? SKIN2 : SKIN, cloth = who == HER ? MUST : who == HIM ? rgb(0x4f7fb0) : rgb(0x7a5a8c);
    V up = q.neck - q.hip;
    up = up * (1 / max(1.f, len(up)));
    V side{-up.y, up.x};
    auto B = [&](float along, float across) { return q.hip + up * along + side * across; };
    float tall = len(q.neck - q.hip);
    for (int s : {-1, 1}) {  // legs
        V top = B(0, s * 26.f), foot = s < 0 ? q.lfoot : q.rfoot;
        V knee = q.sat ? (s < 0 ? q.lknee : q.rknee) : joint(top, foot, 100, s * -1.f);
        line(top, knee, 27, 21, who == HER ? skin : rgb(0x39405c), 3.5f);
        line(knee, foot, 21, 15, who == HER ? skin : rgb(0x39405c), 3.5f);
        oval(foot + V{s * 14.f, 6}, 32, 15, who == HER ? skin : rgb(0x3a2a30), 3);
    }
    auto arm = [&](int s) {
        V sh = B(tall - 26, s * 50.f), h = s < 0 ? q.lhand : q.rhand;
        V el = q.sat ? (s < 0 ? q.lel : q.rel) : joint(sh, h, 100, s > 0 ? q.rbow : -1.f);
        line(sh, el, 24, 18, cloth, 3.5f);
        line(el, h, 17, 12, skin, 3.5f);
        hand(h, el, skin);
    };
    arm(-1);
    line(q.neck, q.neck + up * 30, 20, 19, skin, 3);
    float belly = who == HIM ? 26 : 0;
    if (who == HER) poly({B(tall, -34), B(tall, 34), B(tall - 30, 62), B(tall * .45f, 44), B(-38, 92), B(-48, 30), B(-40, -92), B(tall * .45f, -44), B(tall - 30, -62)}, cloth, 4);
    else poly({B(tall, -36), B(tall, 36), B(tall - 30, 68), B(tall * .4f, 62 + belly), B(-22, 58), B(-22, -58), B(tall * .4f, -62 - belly), B(tall - 30, -68)}, cloth, 4);
    if (who == HIM) {
        poly({B(tall * .72f, -36), B(tall * .72f, 36), B(-30, 56), B(-30, -56)}, CREAM, 3);
        for (float x : {-30.f, 0.f, 30.f}) line(B(tall * .66f, x), B(-22, x * 1.4f), 5, 5, RED);
    }
    if (who == HER) for (int i = 0; i < 7; i++) oval(B(hash(float(i), 4) * tall * .7f - 10, (hash(float(i), 5) - .5f) * 90), 6, 6, CREAM);
    bend(B(tall - 4, -34), B(tall - 34, 0), B(tall - 4, 34), 4, mix(cloth, INK, .5f));
    head(q.neck + up * 92, who, q.look, q.tilt, q.mood);
    arm(1);
}

// A kitchen chair whose seat's middle is at `p`, turned by `rot`; `face` mirrors the back.
static void chair(V p, C c, float rot, float face = 1, float legs = 1) {
    V u = unit(rot), w{-u.y, u.x};
    auto P = [&](float x, float y) { return p + u * (x * face) + w * y; };
    C dark = mix(c, INK, .32f);
    for (float x : {-74.f, 100.f}) line(P(x + 14, -4), P(x + 24, 180 * legs), 12, 10, dark, 3.5f);
    for (float x : {-105.f, 68.f}) line(P(x, 16), P(x - 8, 205 * legs), 14, 11, c, 3.5f);
    line(P(-112, 110 * legs), P(64, 110 * legs), 7, 7, dark, 3);
    for (float x : {-105.f, -12.f}) line(P(x, 6), P(x - 16, -214), 13, 11, c, 3.5f);
    line(P(-124, -205), P(-26, -205), 17, 17, c, 3.5f);
    line(P(-118, -130), P(-20, -130), 9, 9, c, 3);
    poly({P(-112, 0), P(-70, -30), P(114, -30), P(78, 6)}, mix(c, WHITE, .22f), 3.5f);
    poly({P(-112, 0), P(78, 6), P(114, -30), P(114, -4), P(78, 34), P(-112, 26)}, c, 3.5f);
}

static void goose(V p, float flap, float bite) {
    oval(p + V{0, -56}, 92, 58, WHITE, 4);
    poly({p + V{-70, -80}, p + V{-136, -104}, p + V{-80, -40}}, WHITE, 4);
    poly({p + V{-55, -78}, p + V{30, -76}, p + V{-20, -36 - 90 * flap}, p + V{-78, -42 - 70 * flap}}, rgb(0xdfe2e8), 3.5f);
    V top = p + V{74 + 30 * bite, -190 + 20 * bite};
    bend(p + V{50, -70}, p + V{110, -110}, top, 22, INK);
    bend(p + V{50, -70}, p + V{110, -110}, top, 18, WHITE);
    oval(top + V{6, -4}, 36, 27, WHITE, 3.5f);
    poly({top + V{32, -16}, top + V{92, 4}, top + V{32, 12}}, rgb(0xf08a2a), 3);
    oval(top + V{14, -10}, 6, 7, INK);
    for (float s : {-30.f, 24.f}) line(p + V{s, -4}, p + V{s + 4, 14}, 8, 8, rgb(0xf08a2a), 2.5f);
}

static void bun(V p) { oval(p, 36, 26, rgb(0xc8822e), 3.5f); bend(p + V{-22, -6}, p + V{0, -26}, p + V{22, -6}, 4, rgb(0xf0c070)); }

static void duck(V p, float s) {
    oval(p, 40 * s, 24 * s, OCHRE, 3);
    oval(p + V{30 * s, -28 * s}, 18 * s, 16 * s, OCHRE, 3);
    poly({p + V{44 * s, -32 * s}, p + V{66 * s, -24 * s}, p + V{44 * s, -20 * s}}, rgb(0xe86a2a), 2);
    oval(p + V{34 * s, -32 * s}, 4 * s, 4 * s, INK);
}

// A house front from `x0` to `x1` with one window `wx`, `wy` across and down; returns nothing, the room is left open.
static void house(float x0, float x1, float roof, C wall, float wx, float wy) {
    box(x0, roof, x1, 2400, wall, 5);
    poly({{x0 - 40, roof}, {(x0 + x1) / 2, roof - 170}, {x1 + 40, roof}}, rgb(0xa94f3e), 5);
    for (int i = 0; i < 16; i++) box(x0 + 20 + hash(float(i), x0) * (x1 - x0 - 90), roof + 30 + hash(float(i), 2) * 900, x0 + 68 + hash(float(i), x0) * (x1 - x0 - 90), roof + 46 + hash(float(i), 2) * 900, mix(wall, WHITE, .2f), 0);
    box(wx - 150, wy - 190, wx + 150, wy + 150, ROOM, 6);
}
// The window's frame, sill, shutters, and the wall beneath, drawn over whoever is inside.
static void sill(float wx, float wy, C wall) {
    box(wx - 150, wy + 150, wx + 150, wy + 330, wall, 0);
    box(wx - 176, wy + 142, wx + 176, wy + 176, CREAM, 4);
    box(wx - 164, wy - 204, wx + 164, wy - 184, CREAM, 4);
    for (float s : {-1.f, 1.f}) {
        box(wx + s * 154 - 8, wy - 190, wx + s * 154 + 8, wy + 148, CREAM, 3);
        box(wx + s * 162, wy - 186, wx + s * 236, wy + 140, SEA, 4);
        for (int i = 0; i < 7; i++) line({wx + s * 174, wy - 160 + i * 45.f}, {wx + s * 224, wy - 160 + i * 45.f}, 5, 5, SEAD);
    }
}

// Somebody standing in a window, small, with a plate. `drop` lets them down to sit: 1 is on the floor, legs up.
static void diner(float wx, float wy, Who who, float drop, int seat, bool seated) {
    O = {wx, wy - 40 + drop * 150}, K = .52f;
    float chew = std::sin(T * 7) * 5;
    Pose q;
    q.hip = {0, 170}, q.neck = {-drop * 60, -40 + drop * 40};
    q.lhand = drop > .5f && !seated ? V{-190, -150} : V{-70, 70};
    q.rhand = drop > .5f && !seated ? V{170, -170} : V{44, -12 + chew};
    q.lfoot = drop > .5f && !seated ? V{60, -110} : V{-60, 380};
    q.rfoot = drop > .5f && !seated ? V{190, -40} : V{60, 380};
    q.mood = drop > .5f && !seated ? OPEN : seated ? SHUT : GLAD;
    q.tilt = -drop * .3f + std::sin(T * 2) * .03f;
    q.rbow = drop > .5f && !seated ? 1 : -1;
    person(q, who);
    if (drop > .5f && !seated) {  // the lunch goes up as he goes down
        oval({-40, -250}, 62, 16, CREAM, 3.5f, 1, -.5f);
        bun({40, -310});
    }
    if (drop < .5f || seated) {
        oval(q.lhand + V{26, -8}, 62, 16, CREAM, 3.5f);
        bun(q.lhand + V{30, -30});
        line(q.rhand, q.rhand + V{6, -54}, 6, 6, GRAY, 2.5f);
    }
    if (seat == 1) poly({{-96, 180}, {96, 180}, {70, 320}, {-70, 320}}, GRAY, 4);
    if (seat == 2) for (int i = 0; i < 4; i++) box(-80 + i * 6.f, 196 + i * 30.f, 74 - i * 4.f, 224 + i * 30.f, i % 2 ? GREEN : RED, 3.5f);
    if (seat == 3) { oval({0, 240}, 84, 66, GREEN, 4); for (float x : {-40.f, 0.f, 40.f}) bend({x, 178}, {x * 1.6f, 240}, {x, 302}, 6, rgb(0x2f5c30)); }
    O = {0, 0}, K = 1;
}

static void sky() {
    box(-600, -600, 2600, 2600, SKY, 0);
    oval({130, 330}, 150, 150, rgb(0xfff0c0), 0, .5f);
    oval({130, 330}, 92, 92, rgb(0xfff6d8), 0);
    for (int i = 0; i < 4; i++) {
        float x = std::fmod(i * 420.f + T * 14, 1700.f) - 260, y = 270 + hash(float(i)) * 240;
        for (int k = 0; k < 4; k++) oval({x + k * 56, y - (k % 3 != 0) * 26}, 62, 38, WHITE, 0, .85f);
    }
    for (int i = 0; i < 9; i++) {  // the far side of the square
        float x = i * 190.f - 340, h = 260 + hash(float(i), 3) * 200;
        C c = mix(i % 3 == 0 ? PEACH : i % 3 == 1 ? CREAM : ROSE, SKY, .45f);
        box(x, 1130 - h, x + 180, 1300, c, 0);
        poly({{x - 8, 1130 - h}, {x + 90, 1050 - h}, {x + 188, 1130 - h}}, mix(rgb(0xa94f3e), SKY, .45f), 0);
        for (int k = 0; k < 6; k++) box(x + 30 + (k % 2) * 84, 1180 - h + (k / 2) * 92, x + 66 + (k % 2) * 84, 1232 - h + (k / 2) * 92, mix(SEAD, SKY, .4f), 0);
    }
}

// The water, drawn over whatever stands in it: what is below shows through green, with moving light on it.
static void water(float level, float wave = -4000) {
    std::vector<V> v;
    for (int i = 0; i <= 80; i++) {
        float x = -600 + i * 40.f;
        float crest = std::exp(-std::pow((x - wave) / 150.f, 2.f)) * 230;
        v.push_back({x, level + std::sin(x * .021f + T * 2.2f) * 7 - crest});
    }
    v.push_back({2600, 2600}), v.push_back({-600, 2600});
    poly(v, SEA, 0, .78f);
    for (int i = 0; i < 80; i++) bend(v[i], mix(v[i], v[i + 1], .5f), v[i + 1], 4, CREAM, .8f);
    for (int i = 0; i < 70; i++) {
        float y = level + 30 + std::pow(hash(float(i), 11), 1.3f) * 560, x = hash(float(i), 12) * 1700 - 300 + std::sin(T * 1.3f + i) * 30;
        line({x, y}, {x + 30 + hash(float(i), 13) * 90, y}, 4, 4, i % 3 ? SEAD : rgb(0x8fd0c8), 0, .75f);
    }
    if (wave > -3000) for (int i = 0; i < 16; i++) oval({wave - 130 + i * 18.f, level - 220 * std::exp(-std::pow((i * 18.f - 130) / 150.f, 2.f)) - hash(float(i)) * 40}, 14, 12, WHITE, 0, .9f);
}

// What has floated out of his house.
static void flotsam(float level) {
    float b = std::sin(T * 2) * 8;
    V lamp{900 - T * 16, level + 250 + b};
    line(lamp, lamp + V{90, -30}, 9, 9, WOOD, 3);
    poly({lamp + V{74, -70}, lamp + V{130, -50}, lamp + V{120, 20}, lamp + V{40, -20}}, rgb(0xf3d9a0), 4);
    V drawer{180 + T * 9, level + 360 - b};
    box(drawer.x - 80, drawer.y - 46, drawer.x + 80, drawer.y + 20, WOOD, 4);
    oval(drawer + V{0, -14}, 10, 10, OCHRE, 3);
    V cushion{760 - T * 12, level + 420 + b * .6f};
    oval(cushion, 86, 34, rgb(0x9a4a78), 4, 1, -.1f);
    oval(cushion, 8, 8, CREAM);
}

static void splash(V p, float since, float s = 1) {
    if (since < 0 || since > .8f) return;
    for (int i = 0; i < 22; i++) {
        float a = -PI * (.08f + .84f * hash(float(i), 21)), v = (380 + 420 * hash(float(i), 22)) * s;
        V q = p + V{std::cos(a) * v * since, std::sin(a) * v * since + 900 * since * since};
        if (q.y < p.y + 20) oval(q, 6 * s * (1 - since), 15 * s * (1 - since), rgb(0xe4faf6), 0, .9f, a + PI / 2 + v * since * .004f);
    }
    oval(p, (60 + since * 340) * s, (14 + since * 60) * s, CREAM, 0, .5f * (1 - since / .8f));
}

static constexpr float SEAT = 1380;  // the height of a seat standing on the bottom of the square

// Her, standing with feet at `f`, the body leaning `lean` and crouched by `low`.
static Pose standing(V f, float lean, float low) {
    Pose q;
    q.hip = f + V{lean * .4f, -204 + low};
    q.neck = q.hip + V{lean, -172 + std::fabs(lean) * .25f};
    q.lfoot = f + V{-38, -14}, q.rfoot = f + V{38, -14};
    q.lhand = q.neck + V{-110, 140}, q.rhand = q.neck + V{110, 140};
    return q;
}

// The street with his window, small, and her crossing toward it.
static void crossing() {
    sky();
    HK = T < 8.6f ? 1 : T < 12.2f ? 1.3f : T < 15.2f ? 1.55f : 1.8f;
    HD = T < 8.6f ? V{855, 900} : T < 12.2f ? V{845, 900} : T < 15.2f ? V{830, 880} : V{790, 910};
    house(690, 1180, 640, PEACH, 870, 900);
    float drop = 0;
    int seat = 0;
    if (T < 8.6f) seat = 1, drop = .42f + .05f * std::sin(T * 3);
    else if (T < 12.2f) seat = 2, drop = .4f + .25f * at(10.4f, 10.7f);
    else if (T < 15.2f) seat = 3, drop = .35f + .1f * std::sin(T * 11);
    diner(870, 900, HIM, drop, seat, seat != 0);
    sill(870, 900, PEACH);
    HK = 1;
}

static void leapfrog() {
    // 5.4 to 8.6: stand on one, fetch the other from behind, put it in front
    crossing();
    float t = T - 5.4f;
    int n = int(t / 1.6f);
    float p = t / 1.6f - n;
    float x0 = 150 + n * 190;
    C on = n % 2 ? BLUE : RED, other = n % 2 ? RED : BLUE;
    float swing = smooth(.1f, .55f, p), go = smooth(.62f, .95f, p);
    V rear{x0 - 190, SEAT}, mid{x0, SEAT}, ahead{x0 + 190, SEAT};
    V moved = mix(rear, ahead, swing) + V{0, -430 * std::sin(PI * swing)};
    chair(mid, on, 0);
    chair(moved, other, -.5f * std::sin(PI * swing));
    V f = mix(mid + V{0, -16}, ahead + V{0, -16}, go) + V{0, -90 * std::sin(PI * go)};
    Pose q = standing(f, go > 0 ? 26 : -46 + 110 * swing, 60 * (1 - std::sin(PI * swing)) * (1 - go));
    if (go <= 0 && swing < 1) q.rhand = moved + V{-40, -200}, q.lhand = swing < .45f ? moved + V{-110, -200} : q.neck + V{-140, 30};
    else q.lhand = q.neck + V{-170, 10 - 60 * go}, q.rhand = q.neck + V{170, 30 - 60 * go};
    q.look = {swing < .4f ? -1.f : 1.f, .5f};
    person(q, HER);
    water(WATER);
    flotsam(WATER);
    duck({620 + T * 8, 1680}, 1);
    splash({ahead.x, WATER}, p * 1.6f - .9f, .6f);
}

static void first() {
    // 0 to 3.4: the red chair hits the water, she drops onto it, sets the blue one ahead, and steps across
    sky();
    house(690, 1180, 640, PEACH, 870, 900);
    diner(870, 900, HIM, .02f * std::sin(T * 3), 0, false);
    sill(870, 900, PEACH);
    float land = smooth(0, .55f, T);
    V red{400, mix(1290, SEAT, smooth(-.2f, .2f, T))};
    float put = at(1.3f, 2.1f), step = at(2.3f, 2.9f), back = at(2.95f, 3.4f);
    V blue = mix(V{245, 1010}, V{700, SEAT}, put) + V{0, -240 * std::sin(PI * put)};
    chair(red + V{-back * 30, -back * 330}, RED, -.6f * back);
    if (put >= 1) chair(blue, BLUE, 0);
    V f = V{red.x, mix(1010, SEAT - 16, land * land)};
    f = mix(f, V{700, SEAT - 16}, step) + V{0, -130 * std::sin(PI * step)};
    float low = 80 * smooth(.45f, .65f, T) * (1 - smooth(.7f, 1.2f, T)) + 80 * at(1.95f, 2.2f) * (1 - step) + 50 * back;
    Pose q = standing(f, 50 * at(1.3f, 1.9f) * (1 - step) - 80 * back, low);
    if (T < .9f) q.lfoot = f + V{-80, -70 * (1 - land)}, q.rfoot = f + V{70, -120 * (1 - land) - 14};
    q.rhand = put < 1 ? blue + V{-70, -200} : q.neck + V{150, 40};
    q.lhand = q.neck + V{-170, mix(-140, 90, land)};
    if (back > 0) q.lhand = mix(q.neck + V{-170, 90}, red + V{-back * 30 - 40, -back * 330 - 200}, smooth(0, .5f, back));
    q.mood = T < .9f ? OPEN : GLAD;
    q.look = {back > 0 ? -1.f : .7f, T < .9f ? 1.f : .4f};
    person(q, HER);
    if (put < 1) chair(blue, BLUE, mix(.5f, 0, put));
    water(WATER);
    splash({400, WATER}, T + .1f, 1.5f);
    splash({700, WATER}, T - 2.1f, .9f);
    flotsam(WATER);
    duck({180 + T * 20, 1690}, 1.1f);
}

static void his_window() {
    // 3.4 to 5.4: he goes to sit where no chair is
    sky();
    house(690, 1180, 640, PEACH, 870, 900);
    diner(870, 900, HIM, at(4.15f, 4.4f) * .8f - .08f * std::sin(PI * at(3.6f, 4.1f)), 0, false);
    sill(870, 900, PEACH);
    if (T > 4.4f) for (int i = 0; i < 3; i++) { V d = unit(-2.3f + i * .7f); line(V{870, 960} + d * 110, V{870, 960} + d * 150, 6, 2, CREAM); }
    water(WATER);
    flotsam(WATER);
}

static void the_goose() {
    // 8.6 to 12.2: a goose takes the free chair, and wants paying
    crossing();
    float come = at(8.6f, 9.4f), pay = at(10.0f, 10.8f), off = at(11.2f, 12.0f);
    V red{320, SEAT}, blue{660, SEAT};
    chair(red, RED, 0), chair(blue, BLUE, 0, -1);
    Pose q = standing(red + V{0, -16}, 40 * pay * (1 - off), 70 * pay * (1 - off));
    V offer = q.neck + V{190, 40};
    q.rhand = mix(q.neck + V{120, 130}, offer, pay * (1 - off));
    q.lhand = T < 10.0f ? q.neck + V{-70, 150} : q.neck + V{-170, 60};
    if (come >= 1 && T < 10.0f) q.lhand = q.neck + V{-60, 40}, q.rhand = q.neck + V{70, 20};
    q.look = {1, .4f};
    q.mood = T > 9.2f && T < 10.0f ? OPEN : T > 11.2f ? SHUT : GLAD;
    person(q, HER);
    V g = mix(V{1180, 1180}, blue + V{20, -30}, come) + V{off * 420, -70 * std::sin(PI * come) - 200 * off};
    goose(g, (come < 1 || off > 0) ? std::fabs(std::sin(T * 16)) : 0, pay * (1 - off));
    if (pay > 0) bun(off > 0 ? g + V{170, -188} : q.rhand + V{30, -6});
    water(WATER);
    flotsam(WATER);
}

static void deep() {
    // 12.2 to 15.2: the bottom drops away, so chair on chair
    crossing();
    float level = mix(WATER, 1420, at(12.2f, 12.8f)), sway = std::sin(T * 4.5f) * at(13.0f, 13.6f) * .1f;
    float stack = at(12.3f, 13.0f);
    V low{420, 1480};
    chair(low, BLUE, 0);
    V top = mix(V{200, 1150}, low + V{sway * 200, -232}, stack);
    chair(top, RED, sway);
    float climb = at(13.0f, 13.6f);
    V f = mix(low + V{20, -20}, top + V{0, -18}, climb) + V{sway * 40, -80 * std::sin(PI * climb)};
    Pose q = standing(f, sway * 520, 50 * (1 - climb));
    q.lhand = stack < 1 ? top + V{-90, -200} : q.neck + V{-210, -20 + sway * 500};
    q.rhand = stack < 1 ? top + V{20, -200} : q.neck + V{210, -20 - sway * 500};
    q.lfoot = f + V{-50, -14}, q.rfoot = f + V{50 + 60 * climb * std::fabs(sway) * 8, -14 - 90 * climb * std::fabs(sway) * 5};
    q.mood = climb >= 1 ? OPEN : GLAD;
    q.look = {0, 1};
    person(q, HER);
    water(level);
    flotsam(level);
    duck({760 - (T - 12) * 30, 1700}, 1.3f);
}

static void the_wave() {
    // 15.2 to 17.4: a wave, and she holds on to both
    crossing();
    float x = -350 + (T - 15.2f) * 780;
    float hit = std::exp(-std::pow((x - 430) / 260.f, 2.f));
    V red{330, SEAT - 60 * hit}, blue{560, SEAT - 90 * hit};
    chair(red, RED, -.22f * hit), chair(blue, BLUE, .18f * hit, -1);
    Pose q = standing(red + V{10, -16}, 70, 100);
    q.lhand = red + V{-85, -200}, q.rhand = blue + V{-20, -16};
    q.mood = hit > .5f ? SHUT : OPEN;
    q.look = {-1, 0};
    q.tilt = .15f;
    person(q, HER);
    water(WATER, x);
    duck({x, WATER - 250}, 1.3f);
}

static void table(V p, float s = 1) {
    for (float x : {-110.f, 110.f}) line(p + V{x * s, 0}, p + V{x * s * 1.1f, 210 * s}, 13 * s, 11 * s, WOOD, 3.5f);
    box(p.x - 150 * s, p.y - 22 * s, p.x + 150 * s, p.y + 14 * s, rgb(0xb8794a), 4);
}

// The room behind the wide window: wall, window, shelf, and floor.
static void room() {
    box(-600, -600, 2600, 2600, ROOM, 0);
    for (int i = -3; i < 16; i++) box(i * 130.f, 200, i * 130.f + 44, 1600, rgb(0x744552), 0);
    box(150, 700, 520, 1070, SKY, 7);
    box(322, 700, 346, 1070, CREAM, 3), box(150, 870, 520, 894, CREAM, 3);
    for (int i = 0; i < 3; i++) box(660 + i * 90.f, 830 - i * 16.f, 730 + i * 90.f, 910, i == 1 ? GREEN : OCHRE, 4);
    box(630, 910, 960, 934, WOOD, 4);
    box(-600, 1560, 2600, 2600, WOOD, 5);
    for (int i = 0; i < 9; i++) line({i * 260.f - 600, 1560}, {i * 330.f - 900, 2100}, 4, 4, INK, 0, .4f);
}

// Somebody going from standing at `from` to sitting on the chair at `seat`, facing `way` (1 is rightward). `sit` runs
// 0 to 1: hips onto the seat, back to the back, thighs level, shins down, feet on the floor, forearms toward the table.
static Pose sitter(float from, V seat, float way, float sit) {
    Pose q = standing({from, 1570}, 0, 0);
    V hip = seat + V{-way * 40, -34}, knee = seat + V{way * 80, -28}, foot{seat.x + way * 92, 1556};
    float sink = 14 * smooth(.75f, 1, sit);
    q.hip = mix(q.hip, hip + V{0, sink}, sit);
    q.neck = q.hip + V{-way * 12 * sit, -172};
    q.lknee = mix(joint(q.hip, q.lfoot, 100, 1), knee + V{-way * 10, -6}, sit);
    q.rknee = mix(joint(q.hip, q.rfoot, 100, -1), knee, sit);
    q.lfoot = mix(q.lfoot, foot + V{-way * 26, -4}, sit), q.rfoot = mix(q.rfoot, foot, sit);
    q.lel = q.neck + V{-way * 30, 108}, q.rel = q.neck + V{way * 24, 116};
    q.lhand = mix(q.neck + V{-90, 150}, q.lel + V{way * 88, 8}, sit);
    q.rhand = mix(q.neck + V{90, 150}, q.rel + V{way * 90, 14}, sit);
    q.sat = true;
    return q;
}

// Inside and close: she turns the chairs round, wipes one with her sleeve, and only then he sits.
static void arrive() {
    room();
    float turn = at(17.5f, 18.2f), wipe = at(18.2f, 18.4f) * (1 - at(18.8f, 19.0f)), sit = at(19.0f, 19.6f), hers = at(19.3f, 19.9f);
    float bite = at(20.9f, 21.3f);
    V lc{250, 1426}, rc{830, 1426};
    V tb{540, 1350};
    table(tb);
    for (float s : {-1.f, 1.f}) oval(tb + V{s * 84, -30}, 58, 14, CREAM, 3.5f);
    bun(tb + V{-84, -52});
    if (bite <= 0) bun(tb + V{84, -52});
    chair(lc + V{0, -150 * std::sin(PI * turn)}, RED, turn * 2 * PI, 1, .63f);
    chair(rc + V{0, -110 * std::sin(PI * turn)}, BLUE, -turn * 2 * PI, -1, .63f);
    Pose h = sitter(930, rc, -1, sit);
    h.look = {-1, T < 19.0f ? .6f : 0}, h.mood = bite >= 1 ? SHUT : wipe > 0 ? OPEN : GLAD;
    if (bite > 0) {  // the first bite, the hand coming up from below
        h.rhand = mix(h.rhand, h.neck + V{-44, -52 + std::sin(T * 14) * 5}, bite);
        h.rel = mix(h.rel, h.neck + V{-90, 50}, bite);
    }
    Pose g = sitter(mix(470, 250, at(19.0f, 19.3f)), lc, 1, hers);
    if (hers <= 0) {  // still on her feet: carrying, then wiping his seat
        g = standing({mix(470, 640, wipe), 1570}, 70 * wipe, 40 * wipe);
        g.rhand = mix(g.neck + V{100, 120}, V{rc.x - 30 + std::sin(T * 18) * 55, rc.y - 26}, wipe);
        if (turn < 1) g.lhand = lc + V{60, -150 - 150 * std::sin(PI * turn)}, g.rhand = g.neck + V{150, -20};
        else g.lhand = g.neck + V{-80, 130};
    }
    g.look = {1, wipe}, g.mood = bite >= 1 ? SHUT : GLAD;
    person(h, HIM);
    person(g, HER);
    if (bite > 0) bun(h.rhand + V{-22, -4});
    for (int i = 0; i < 9 && T < 19.3f; i++) {  // drops off the wet chairs
        float p = std::fmod(T * 1.4f + hash(float(i)), 1.f);
        V from = i % 2 ? lc : rc;
        oval(from + V{-90 + hash(float(i), 2) * 180, 30 + p * 100}, 5, 9, rgb(0xbfeee8), 0, 1 - p);
    }
}

// The idea, seen being had: a look out at the neighbor, a look at each other, a look down at the table, and up it goes.
static void idea() {
    room();
    float lift = at(23.65f, 23.9f);
    V lc{250, 1426}, rc{830, 1426};
    chair(lc, RED, 0, 1, .63f);
    chair(rc, BLUE, 0, -1, .63f);
    Pose g = standing({300, 1570}, 24 * lift, 20 * (1 - lift)), h = standing({780, 1570}, -24 * lift, 20 * (1 - lift));
    V tb{540, 1350 - 90 * lift};
    float grab = at(23.55f, 23.68f);
    g.lhand = mix(g.neck + V{-100, 130}, tb + V{-170, 10}, grab), g.rhand = mix(g.neck + V{100, 130}, tb + V{-130, 24}, grab);
    h.lhand = mix(h.neck + V{-100, 130}, tb + V{130, 24}, grab), h.rhand = mix(h.neck + V{100, 130}, tb + V{170, 10}, grab);
    V gl = T < 23.25f ? V{1.3f, -.4f} : T < 23.5f ? V{1.2f, 0} : V{.8f, 1.2f};
    V hl = T < 23.25f ? V{1.3f, -.4f} : T < 23.5f ? V{-1.2f, 0} : V{-.8f, 1.2f};
    g.look = gl, h.look = hl;
    g.tilt = T < 23.5f ? 0 : .12f, h.tilt = T < 23.5f ? 0 : -.12f;
    g.mood = h.mood = T >= 23.65f ? OPEN : GLAD;
    person(h, HIM);
    person(g, HER);
    table(tb);
    if (lift < .5f) for (float s : {-1.f, 1.f}) oval(tb + V{s * 84, -30}, 58, 14, CREAM, 3.5f);
}

static void next_door() {
    // 21.5 to 23.6: the window next door, and somebody else who eats standing up
    sky();
    house(-120, 500, 560, PEACH, 200, 900);
    diner(132, 900, HER, .2f, 0, true);
    diner(274, 900, HIM, .2f, 0, true);
    box(110, 952, 296, 970, rgb(0xb8794a), 3);
    sill(200, 900, PEACH);
    house(560, 1180, 640, ROSE, 840, 900);
    diner(840, 900, OLD, 0, 0, false);
    sill(840, 900, ROSE);
    water(WATER);
    flotsam(WATER);
    duck({200 + T * 20, 1640}, 1.2f);
}

static void set_out() {
    // 23.6 on: two people and three things to stand on, on the way there
    sky();
    house(700, 1240, 620, ROSE, 940, 880);
    diner(940, 880 - 14 * std::fabs(std::sin(T * 9)) * at(28.0f, 28.3f), OLD, 0, 0, false);
    sill(940, 880, ROSE);
    float a = at(24.2f, 25.2f), b = at(26.0f, 26.6f), c = at(27.0f, 28.0f);
    V red{150, SEAT}, blue{450, SEAT};
    V tb = mix(V{300, 850}, V{770, 1370}, a) + V{0, -160 * std::sin(PI * a)};
    V rm = mix(red, V{990, SEAT}, c) + V{0, -560 * std::sin(PI * c)};
    V bm = blue;
    chair(rm, RED, -.5f * std::sin(PI * c));
    chair(bm, BLUE, 0, -1);
    V hf = mix(red + V{0, -16}, blue + V{0, -16}, b) + V{0, -90 * std::sin(PI * b)};
    V gf = mix(blue + V{0, -16}, V{tb.x - 30, 1348}, b) + V{0, -90 * std::sin(PI * b)};
    Pose h = standing(hf, 30, 30 * a * (1 - b));
    Pose g = standing(gf, a < 1 ? 40 : 10, 20);
    if (a < 1) {  // passing the table forward, over their heads
        h.lhand = a < .5f ? tb + V{-120, 20} : h.neck + V{-90, 130}, h.rhand = a < .5f ? tb + V{-40, 20} : h.neck + V{110, 60};
        g.lhand = tb + V{40, 20}, g.rhand = tb + V{120, 20};
    } else {
        g.lhand = g.neck + V{-150, 40}, g.rhand = g.neck + V{150, -110 + std::sin(T * 8) * 40};
        h.lhand = c > 0 && c < 1 ? rm + V{-40, -200} : h.neck + V{-90, 130};
        h.rhand = c > 0 && c < 1 ? rm + V{30, -200} : h.neck + V{120, 40};
        if (c >= 1) h.rhand = h.neck + V{150 + std::sin(T * 7) * 34, -130};  // calling to the window
    }
    h.look = {1, .2f}, g.look = {1, -.2f};
    g.mood = a >= 1 ? GLAD : OPEN;
    if (b < 1) { table(tb); person(h, HIM); person(g, HER); }
    else { table(tb); person(h, HIM); person(g, HER); }
    water(WATER);
    splash({770, WATER}, T - 25.2f, .9f);
    duck({250 - (T - 23) * 12, 1700}, 1.1f);
    flotsam(WATER);
}

static void frame() {
    V cam{540, 960};
    float zoom = 1;
    if (T < 3.4f) cam = key({{0, {500, 1110}}, {1.2f, {510, 1110}}, {3.4f, {550, 1090}}}), zoom = val({{0, {1.14f, 0}}, {1.4f, {1.1f, 0}}, {3.4f, {1.05f, 0}}});
    else if (T < 5.4f) cam = {870, 920}, zoom = val({{3.4f, {2.3f, 0}}, {5.4f, {2.55f, 0}}});
    else if (T < 8.6f) cam = key({{5.4f, {520, 1060}}, {8.6f, {600, 1060}}}), zoom = 1.04f;
    else if (T < 12.2f) cam = {600, 1080}, zoom = val({{8.6f, {1.06f, 0}}, {12.2f, {1.16f, 0}}});
    else if (T < 15.2f) cam = key({{12.2f, {570, 1070}}, {13.6f, {560, 1010}}}), zoom = val({{12.2f, {1.04f, 0}}, {15.2f, {1.12f, 0}}});
    else if (T < 17.4f) cam = {540, 1090}, zoom = 1.06f;
    else if (T < 21.8f) cam = {540, 1270}, zoom = val({{17.4f, {1.08f, 0}}, {19.6f, {1.14f, 0}}, {21.8f, {1.22f, 0}}});
    else if (T < 23.0f) cam = key({{21.8f, {330, 1050}}, {22.05f, {350, 1050}}, {22.6f, {750, 1000}}, {23.0f, {770, 990}}}), zoom = val({{21.8f, {1.2f, 0}}, {23.0f, {1.4f, 0}}});
    else if (T < 23.9f) cam = {540, 1240}, zoom = 1.12f;
    else cam = key({{23.9f, {530, 1040}}, {27, {600, 1040}}, {30, {640, 1040}}}), zoom = val({{23.9f, {1.0f, 0}}, {30, {1.06f, 0}}});
    CX = cam.x, CY = cam.y, Z = zoom;
    if (T < 3.4f) first();
    else if (T < 5.4f) his_window();
    else if (T < 8.6f) leapfrog();
    else if (T < 12.2f) the_goose();
    else if (T < 15.2f) deep();
    else if (T < 17.4f) the_wave();
    else if (T < 21.8f) arrive();
    else if (T < 23.0f) next_door();
    else if (T < 23.9f) idea();
    else set_out();
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        C c = img[i];
        float light = 1.07f - .15f * smooth(100, 1800, len(V{x, y} - V{200, 400}));
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .05f;
        out[3 * i] = (unsigned char)(clamp01(c.r * light + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(c.g * light + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(c.b * light + g) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
