// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V147, "The man and the stone": our own flat gouache painter. Usage: stone FRAME, writes one 1080x1920 RGB frame at
// 30 fps. A man pushes a round stone up a hill and it always rolls down again; the village below has been grinding
// its flour with it. World units are screen pixels of the widest view; `CX`, `CY`, `Z` are the camera. The poses of
// the three pushes are written in the slope's own frame (`on`), so the man stays against the stone at any height.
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


static float T = 0, CX = 540, CY = 960, Z = 1;
static V S(V p) { return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }
static const C INK{.19f, .13f, .2f};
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
    float r = edge * min(2.6f, Z) / 2;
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

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd5302c), TEAL = rgb(0x2f7c86), SKIN = rgb(0xe9a47c),
               HAIR = rgb(0x3b2630), STRAW = rgb(0xc99a62), SAGE = rgb(0x8fae5e), STONE = rgb(0x8f8286), FLOUR = rgb(0xf6efe2), WOOD = rgb(0x8a5636),
               WHEAT = rgb(0xe8b64c), BREAD = rgb(0xc9772f), VIOLET = rgb(0x4a3a6a);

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
    for (int i = -1; i <= 1; i++) line(p + n * (i * 9.f * s), p + u * ((24.f - std::abs(i) * 4) * s) + n * (i * 11.f * s), 6.5f * s, 6 * s, skin, 2);
    line(p - n * (9 * s), p + u * (6 * s) - n * (24 * s), 7 * s, 6 * s, skin, 2);
    oval(p + u * (4 * s), 16 * s, 14 * s, skin, 0, 1, std::atan2(u.y, u.x));
}

// The hill: the slope runs from FOOT to CREST at 45 degrees; `on(a, h)` is `a` up the slope and `h` out of it.
static const V FOOT{170, 1420}, CREST{730, 860}, UP{.7071f, -.7071f}, OUT{-.7071f, -.7071f};
constexpr float LONG = 792, R = 150, PED = 940;
static V on(float a, float h) { return FOOT + UP * a + OUT * h; }

enum Face { CALM, EFFORT, AGOG, CHEW, BLISS };
// The man's head: `c` its middle, `tilt` the turn, `side` the way the nose points, `look` the pupils.
static void head(V c, float tilt, float side, Face f, V look, float white) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * side) + w * y; };
    for (int i = 0; i < 9; i++) oval(P(-44 + 7 * std::cos(i * 2.4f) - 2 + i * 8.6f * (i < 6), -34 - 14 * std::sin(i * .62f) + (i > 5) * (i - 5) * 22), 22, 22, HAIR, 2.5f);
    oval(c, 47, 50, mix(SKIN, FLOUR, white * .25f), 3.5f, 1, tilt);
    for (int i = 0; i < 6; i++) oval(P(-34 + i * 7.f, -40 - 6 * std::sin(i * .8f)), 17, 16, HAIR);
    poly({P(-30, 16), P(-6, 28), P(24, 24), P(46, 14), P(44, 42), P(22, 62), P(-8, 60), P(-28, 42)}, HAIR, 3);  // beard
    oval(P(-30, 4), 11, 15, SKIN, 2.5f);
    bool blink = std::fmod(T + .6f, 2.7f) < .11f;
    for (float x : {2.f, 33.f}) {
        V e = P(x, -8);
        if (f == EFFORT) line(P(x - 10, -12), P(x + 8, -6), 4, 4, INK);
        else if (f == BLISS || blink) bend(P(x - 10, -8), P(x, -15), P(x + 10, -8), 3.2f, INK);
        else {
            float r = f == AGOG ? 14.f : 10.f;
            oval(e, r, r * 1.1f, WHITE, 2.2f);
            oval(e + look * (f == AGOG ? 4.f : 4.5f), 5.5f, 6, INK);
            oval(e + look * 4.f + V{-2, -2.5f}, 2, 2, WHITE);
        }
        float lift = f == AGOG ? -16.f : f == EFFORT ? 3.f : 0.f;
        line(P(x - 13, -24 + lift + (f == EFFORT ? -4 : 0)), P(x + 12, -26 + lift + (f == EFFORT ? 5 : 0)), 5, 4, HAIR);
    }
    oval(P(26, 8), 17, 15, mix(SKIN, RED, .28f), 3);
    oval(P(-4, 14), 11, 8, RED, 0, .22f);
    float chew = f == CHEW ? std::fabs(std::sin(T * 9)) : 0;
    if (f == EFFORT) { poly({P(2, 30), P(36, 28), P(33, 40), P(6, 42)}, WHITE, 3); line(P(4, 36), P(34, 34), 1.5f, 1.5f, INK); }
    else if (f == AGOG) oval(P(22, 37), 9, 12, rgb(0x5a1c24), 2.5f);
    else if (f == CHEW) { oval(P(2, 28), 17 + 4 * chew, 16, SKIN, 2.5f); oval(P(26, 34), 8, 3 + 6 * chew, rgb(0x5a1c24), 2); }
    else bend(P(8, 30), P(23, 40), P(38, 28), 4, rgb(0x8a3a30));
}

struct Pose {
    V hip, chest, head, lh, rh, lf, rf;
    float tilt = 0, side = 1;
    Face face = CALM;
    V look{1, 0};
    float kl = 1, kr = 1, el = 1, er = -1;  // the sides the knees and elbows bow to
    bool under = false, point = false;     // both arms behind the head; the left hand points
};
static void leg(V hip, V foot, float s, V toe, C skin) {
    V k = joint(hip, foot, 62, s);
    line(hip, k, 25, 18, TEAL, 3);
    line(k, foot, 18, 11, skin, 3);
    line(foot, foot + toe, 13, 9, rgb(0x6a3c24), 2.5f);
}
static void arm(V sh, V to, float s, C skin, bool point = false) {
    V e = joint(sh, to, 68, s);
    line(sh, e, 22, 15, TEAL, 3);
    line(e, to, 15, 10, skin, 3);
    if (!point) return hand(to, e, skin, 1.05f);
    // level, with a thumb and curled fingers: one finger standing upright reads as an insult
    float way = to.x >= e.x ? 1.f : -1.f;
    line(to, to + V{46 * way, -4}, 7.5f, 6, skin, 2.5f);
    line(to + V{-4 * way, -10}, to + V{16 * way, -20}, 6.5f, 5.5f, skin, 2.5f);
    oval(to + V{0, 2}, 17, 15, skin, 2.5f);
    for (int i = 0; i < 3; i++) oval(to + V{(12.f - i * 3) * way, 8.f + i * 6}, 7, 5, skin, 2);
}
// The man, about three heads tall. `white` is how much flour he carries on his hands.
static void man(const Pose &p, float white, bool ribbon) {
    C skin = mix(SKIN, FLOUR, white * .75f);
    V d = p.chest - p.hip;
    float l = max(1.f, len(d));
    V n{-d.y / l, d.x / l};
    V toe{34 * p.side, 6};
    leg(p.hip + n * 14, p.lf, p.kl, toe, mix(skin, VIOLET, .25f));
    arm(p.chest + n * 24, p.lh, p.el, mix(skin, VIOLET, .18f), p.point);
    leg(p.hip - n * 14, p.rf, p.kr, toe, SKIN);
    V m = mix(p.hip, p.chest, .5f);
    poly({p.hip + n * 44 - d * .12f, m + n * 37, p.chest + n * 44, p.chest + d * (14 / l), p.chest - n * 44, m - n * 37, p.hip - n * 44 - d * .12f, p.hip - d * .18f}, TEAL, 3.5f);
    line(p.hip + n * 39 + d * .1f, p.hip - n * 39 + d * .1f, 6, 6, rgb(0xc99a52), 2);
    line(p.chest, mix(p.chest, p.head, .6f), 17, 16, SKIN, 2.5f);
    if (p.under) arm(p.chest - n * 24, p.rh, p.er, skin);
    head(p.head, p.tilt, p.side, p.face, p.look, white * .5f);
    if (ribbon) {  // a loop round his neck with a rosette on the chest
        V neck = mix(p.chest, p.head, .25f), low = mix(p.chest, p.hip, .28f);
        float sway = std::sin(T * 4) * 3;
        bend(neck + n * 24, mix(neck, low, .6f) + n * 26, low, 6, RED);
        bend(neck - n * 24, mix(neck, low, .6f) - n * 26, low, 6, RED);
        line(low, low + V{-13 + sway, 42}, 8, 5, RED, 2);
        line(low, low + V{15 + sway, 40}, 8, 5, RED, 2);
        oval(low, 15, 15, RED, 2.5f);
        oval(low, 6, 6, rgb(0xffd166), 1.5f);
    }
    if (!p.under) arm(p.chest - n * 24, p.rh, p.er, skin);
}

// The stone at `c`, turned `rot`, `w` of the way to flour white.
static void stone(V c, float rot, float w, float r = R) {
    std::vector<V> v;
    for (int i = 0; i < 40; i++) v.push_back(c + unit(rot + 2 * PI * i / 40) * (r * (.975f + .05f * hash(float(i % 40), 4))));
    C body = mix(STONE, FLOUR, w * .85f);
    poly(v, body, 5);
    oval(c + V{-22, 30} * (r / R), r * .72f, r * .62f, mix(body, VIOLET, .28f), 0, .55f);
    oval(c + V{38, -44} * (r / R), r * .46f, r * .36f, mix(body, rgb(0xffe6b0), .55f), 0, .7f, -.7f);
    for (int i = 0; i < 11; i++) {
        V q = c + unit(rot + i * 2.29f) * (r * (.25f + .6f * hash(float(i), 1)));
        oval(q, r * (.03f + .06f * hash(float(i), 2)), r * (.025f + .04f * hash(float(i), 3)), mix(body, i % 3 ? VIOLET : FLOUR, .35f), 0, 1, rot + i);
    }
    V q = c + unit(rot + 1) * (r * .9f), s = c + unit(rot + 1.35f) * (r * .45f), t = c + unit(rot + 1.9f) * (r * .38f);
    line(q, s, 3, 3, mix(body, INK, .55f));
    line(s, t, 3, 1, mix(body, INK, .55f));
}

static void cloud(V c, float s) {
    for (int i = 0; i < 5; i++) oval(c + V{(i - 2) * 46.f, -std::sin((i + .5f) * PI / 5) * 26} * s, 48 * s, 34 * s, mix(CREAM, WHITE, .4f), 0, .85f);
}
static void puff(V c, float since, float s = 1) {
    if (since < 0 || since > 1.1f) return;
    float g = smooth(0, .5f, since), a = 1 - smooth(.45f, 1.1f, since);
    for (int i = 0; i < 9; i++) {
        V d = unit(-PI * (i + .5f + .8f * (hash(float(i), 41) - .5f)) / 9);
        float far = .55f + .65f * hash(float(i), 42), big = .6f + .8f * hash(float(i), 43);
        oval(c + V{d.x * 150 * g * far, d.y * 120 * g * far - 30 * since} * s, (24 + 26 * g) * big * s, (20 + 22 * g) * big * s, FLOUR, 0, a * .9f);
    }
}
static void ear(V base, float ang, float s) {
    V tip = base + unit(ang) * (60 * s);
    line(base, tip, 2.6f * s, 2.6f * s, rgb(0xb8862c));
    for (int i = 0; i < 4; i++)
        for (float k : {-1.f, 1.f}) oval(tip + unit(ang) * (i * 9 * s) + unit(ang + k * 1.57f) * (6 * s), 9 * s, 4.6f * s, WHEAT, 1.5f, 1, ang + k * .45f);
    oval(tip + unit(ang) * (38 * s), 9 * s, 4.6f * s, WHEAT, 1.5f, 1, ang);
}

// The baker, feet at `f`: `look` lifts the eyes and face to the hill, `give` holds out a loaf.
static void baker(V f, float s, float look, float run, float give, bool tray, float joy = 0) {
    auto P = [&](float x, float y) { return f + V{x, y} * s; };
    float step = std::sin(run * 14) * (run > 0);
    oval(f, 62 * s, 12 * s, INK, 0, .2f);
    for (float k : {-1.f, 1.f}) line(P(k * 18, -70), P(k * 24 + step * k * 26, -4), 16 * s, 11 * s, rgb(0x5a4a68), 3);
    poly({P(-50, -190), P(50, -190), P(58, -62), P(-58, -62)}, rgb(0xb96a48), 3.5f);
    poly({P(-30, -168), P(30, -168), P(42, -48), P(-42, -48)}, CREAM, 3);
    V c = P(0, -232 - 6 * look);
    oval(c, 46 * s, 46 * s, SKIN, 3.5f);
    for (int i = -1; i <= 1; i++) oval(c + V{i * 27.f, -66.f - (i == 0) * 12} * s, 26 * s, 27 * s, WHITE, 3);
    box(c.x - 34 * s, c.y - 54 * s, c.x + 34 * s, c.y - 34 * s, WHITE, 3);
    V eyes{8 * look, -9 * look};
    for (float k : {-1.f, 1.f}) {
        if (joy > .5f) {  // eyes shut with laughing, brows up
            bend(c + V{k * 17 - 11, -6} * s, c + V{k * 17, -22} * s, c + V{k * 17 + 11, -6} * s, 3.5f * s, INK);
            line(c + V{k * 28, -30} * s, c + V{k * 8, -33} * s, 3.5f * s, 3.5f * s, HAIR);
            oval(c + V{k * 29, 12} * s, 10 * s, 7 * s, RED, 0, .35f);
            continue;
        }
        oval(c + (V{k * 17, -8} + eyes * .4f) * s, 10 * s, (10 + 3 * look) * s, WHITE, 2);
        oval(c + (V{k * 17, -8} + eyes) * s, 4.5f * s, 5 * s, INK);
        line(c + V{k * 28, -24 - 12 * look + (k < 0 ? 2.f : 0)} * s, c + V{k * 7, -26 - 18 * look} * s, 3.5f * s, 3.5f * s, HAIR);
    }
    oval(c + V{0, 10} * s, 12 * s, 11 * s, FLOUR, 2.5f);  // the white nose
    if (joy > .5f) {
        poly({c + V{-24, 22} * s, c + V{24, 22} * s, c + V{15, 39} * s, c + V{0, 44} * s, c + V{-15, 39} * s}, rgb(0x5a1c24), 3);
        box(c.x - 15 * s, c.y + 22 * s, c.x + 15 * s, c.y + 28 * s, WHITE, 0);
    } else if (look > .5f) oval(c + V{0, 31} * s, 8 * s, 10 * s, rgb(0x5a1c24), 2);
    else bend(c + V{-16, 27} * s, c + V{0, 36} * s, c + V{16, 27} * s, 3.5f * s, rgb(0x8a3a30));
    V lh = P(tray ? -72 : -66 - step * 24, tray ? -138 : -100), rh = P(tray ? 72 : 66 + step * 24, tray ? -138 : -100);
    if (give > 0) rh = mix(rh, P(120, -150), give), lh = mix(lh, P(70, -120), give);
    for (float k : {-1.f, 1.f}) {
        if (k > 0 && give < 0) continue;  // the caller draws that arm, waving
        V h = k < 0 ? lh : rh, sh = P(k * 44, -178);
        V e = joint(sh, h, 46 * s, -k);
        line(sh, e, 17 * s, 13 * s, rgb(0xb96a48), 3);
        line(e, h, 12 * s, 9 * s, SKIN, 3);
        hand(h, e, SKIN, .8f * s);
    }
    if (tray) box(f.x - 96 * s, f.y - 140 * s, f.x + 96 * s, f.y - 122 * s, WOOD, 3);
}
static void loaf(V c, float s) {
    oval(c, 92 * s, 56 * s, BREAD, 4);
    oval(c + V{6, -16} * s, 72 * s, 30 * s, mix(BREAD, rgb(0xffd58a), .5f), 0, .9f);
    for (int i = -1; i <= 1; i++) line(c + V{i * 38.f - 12, -6} * s, c + V{i * 38.f + 14, -40} * s, 8 * s, 3 * s, CREAM, 1.5f);
}
static void ribbonOn(V c, float w, float h) {  // a band round a thing `w` by `h` with a bow on top
    bend(c + V{-w, 0}, c + V{0, h}, c + V{w, 0}, 8, RED);
    V top = c + V{0, h * .5f};
    for (float k : {-1.f, 1.f}) {
        oval(top + V{k * 27, -8}, 29, 15, RED, 3, 1, k * .4f);
        line(top, top + V{k * 24, 46 + 4 * std::sin(T * 5 + k)}, 8, 5, RED, 2);
    }
    oval(top, 12, 12, RED, 2.5f);
}

static void backdrop() {
    for (int y = 0; y < H; y++) {
        float t = y / float(H);
        C c = mix(rgb(0x6fa6cf), rgb(0xffd9a0), smooth(.05f, .62f, t));
        std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, c);
    }
    float z = Z, cx = CX, cy = CY;  // the sky and the far hills follow the camera only a little
    Z = 1 + (z - 1) * .2f, CX = 540 + (cx - 540) * .2f, CY = 960 + (cy - 960) * .2f;
    for (int i = 4; i > 0; i--) oval({930, 330}, 60 + i * 34.f, 60 + i * 34.f, rgb(0xfff0c0), 0, .13f);
    oval({930, 330}, 66, 66, rgb(0xfff4d0));
    cloud({float(std::fmod(180 + T * 16, 1400.0)) - 150, 560}, 1.1f);
    cloud({float(std::fmod(820 + T * 9, 1400.0)) - 150, 250}, .75f);
    poly({{-300, 1060}, {120, 880}, {420, 1010}, {760, 900}, {1400, 1080}, {1400, 2300}, {-300, 2300}}, rgb(0xa7a6c4), 0);
    poly({{-300, 1180}, {200, 1080}, {560, 1220}, {1000, 1090}, {1400, 1180}, {1400, 2300}, {-300, 2300}}, rgb(0x93a98c), 0);
    Z = z, CX = cx, CY = cy;
}

// The hill, the bakery and its wheel, the basin, and the pedestal. `smoke` is how lively the chimney is.
static void land(float smoke) {
    poly({{-300, 1480}, {150, 1480}, on(0, 0), on(330, 0), on(LONG, 0), {790, 852}, {1400, 866}, {1400, 2300}, {-300, 2300}}, SAGE, 5);
    poly({on(60, -26), on(LONG - 30, -26), {820, 904}, {1400, 920}, {1400, 1180}, {780, 1100}}, mix(SAGE, rgb(0xd8c06a), .35f), 0, .7f);
    poly({{340, 1700}, {700, 1350}, {1400, 1300}, {1400, 2300}, {340, 2300}}, mix(SAGE, VIOLET, .25f), 0, .8f);
    for (float a = 30; a < LONG; a += 44) oval(on(a + 14 * hash(a), -12 - 8 * hash(a, 2)), 15, 7, mix(SAGE, rgb(0xb09060), .7f), 0, .9f, -.78f);
    for (int i = 0; i < 90; i++) {
        V g{hash(float(i), 5) * 1300 - 100, 1000 + hash(float(i), 6) * 900};
        float sx = g.x < 730 ? 1590 - g.x : 870;
        if (g.y < sx + 80) continue;
        float sw = std::sin(T * 2 + i) * 4;
        for (int k = -1; k <= 1; k++) line(g, g + V{k * 9 + sw, -20.f + 5 * std::abs(k)}, 3, 1, mix(SAGE, rgb(0x3f5a38), .6f));
        if (i % 7 == 0) oval(g + V{sw, -26}, 7, 7, i % 14 ? CREAM : rgb(0xffd166), 2);
    }
    // the bakery under the hill, its chimney, and two cottages farther off
    for (V h : {V{930, 1560}, V{1040, 1680}}) {
        box(h.x - 56, h.y - 66, h.x + 56, h.y, mix(CREAM, VIOLET, .18f), 3);
        poly({{h.x - 74, h.y - 62}, {h.x, h.y - 128}, {h.x + 74, h.y - 62}}, rgb(0xb5604c), 3);
        box(h.x - 14, h.y - 42, h.x + 14, h.y, WOOD, 3);
    }
    box(590, 1530, 820, 1720, CREAM, 4);
    box(738, 1400, 786, 1490, rgb(0xa8604a), 4);
    poly({{560, 1540}, {705, 1420}, {850, 1540}}, rgb(0xb5604c), 4);
    box(670, 1610, 736, 1720, WOOD, 4);
    box(612, 1576, 656, 1624, rgb(0x57708c), 3);
    box(760, 1576, 800, 1624, rgb(0x57708c), 3);
    for (int i = 0; i < 6; i++) {
        float t = std::fmod(T * .35f + i / 6.f, 1.f);
        oval({762 + 90 * t + 16 * std::sin(t * 7 + i), 1392 - 230 * t}, 16 + 30 * t, 14 + 26 * t, WHITE, 0, .75f * (1 - t) * smoke);
    }
    // the pedestal
    float py = 860;
    box(PED - 78, py - 24, PED + 78, py, mix(CREAM, VIOLET, .22f), 4);
    box(PED - 52, py - 92, PED + 52, py - 24, CREAM, 4);
    box(PED - 52, py - 92, PED - 20, py - 24, mix(CREAM, VIOLET, .3f), 0, .8f);
    for (float x : {-8.f, 14.f, 36.f}) line({PED + x, py - 80}, {PED + x, py - 34}, 3, 3, mix(CREAM, VIOLET, .35f));
    box(PED - 82, py - 116, PED + 82, py - 90, CREAM, 4);
}
// The basin's far rim and hollow; `ears` of wheat stand in it.
static void basinBack(int ears) {
    oval({165, 1412}, 160, 42, mix(STONE, FLOUR, .4f), 4);
    oval({165, 1416}, 134, 29, mix(STONE, INK, .4f), 3);
    for (int i = 0; i < ears; i++) {
        float x = 55 + 220 * (i + .5f) / ears + 14 * hash(float(i), 9);
        ear({x, 1428}, -PI / 2 + (hash(float(i), 11) - .5f) * 1.1f, .85f);
    }
}
static void basinFront() {
    std::vector<V> v;
    for (int i = 0; i <= 14; i++) v.push_back({165 + 160 * std::cos(PI - PI * i / 14), 1412 + 42 * std::sin(PI * i / 14)});
    v.push_back({288, 1520}), v.push_back({42, 1520});
    poly(v, mix(STONE, CREAM, .25f), 4);
    for (float x : {80.f, 140.f, 205.f, 260.f}) line({x, 1466}, {x + 6, 1508}, 3, 3, mix(STONE, INK, .25f));
}
static void shade(float a, float w) { oval(on(a, 4), w, 20, VIOLET, 0, .4f, -.785f); }

static float at_(float a, float b) { return clamp01((T - a) / (b - a)); }
static float track(const std::vector<std::pair<float, float>> &k) {
    if (T <= k[0].first) return k[0].second;
    for (size_t i = 1; i < k.size(); i++)
        if (T < k[i].first) return mix(k[i - 1].second, k[i].second, smooth(k[i - 1].first, k[i].first, T));
    return k.back().second;
}
// The stone's middle when it is `a` up the slope; below the slope it settles into the basin.
static V rolled(float a) { return a >= 0 ? on(a, R) : mix(on(0, R), V{165, 1292}, clamp01(-a / 110)); }
static void cam(V c, float z) { CX = c.x, CY = c.y, Z = z; }
// He sits against the foot of the pedestal; `down` turns his head to the valley.
static Pose sitting(Face f, float down) {
    Pose p{{760, 836}, {748, 764}, {750 - 12 * down, 702 + 10 * down}, {790, 815}, {724, 846}, {852, 854}, {826, 860}};
    p.face = f, p.side = down > .5f ? -1.f : 1.f, p.look = down > .5f ? V{-.5f, .8f} : V{1, -.2f};
    p.tilt = -.2f * down, p.kl = p.kr = -1, p.el = 1, p.er = -1;
    return p;
}
static Pose standing(float x, float side, Face f) {
    Pose p{{x, 746}, {x + side * 6, 672}, {x + side * 14, 612}, {x + side * 66, 728}, {x - side * 52, 730}, {x - 24, 854}, {x + 26, 854}};
    p.side = side, p.face = f, p.look = {side, .1f};
    p.kl = p.kr = -side, p.el = side, p.er = -side;
    return p;
}
// Pushing up the slope behind the stone at `a`: 0 with the cheek, 1 with the back, 2 with the soles.
static Pose pushing(int how, float a, float go) {
    float s = std::sin(go * 9), c = std::cos(go * 9);
    auto F = [&](float da, float h) { return on(a + da, h); };
    Pose p;
    if (how == 0) {
        p = {F(-300, 92), F(-238, 148), F(-180, 190), F(-150, 108), F(-154, 140), F(-378 + 26 * s, max(0.f, 22 * c)), F(-318 - 26 * s, max(0.f, -22 * c))};
        p.face = EFFORT, p.side = 1, p.tilt = .25f, p.kl = p.kr = -1, p.el = 1, p.er = 1, p.under = true;
    } else if (how == 1) {
        p = {F(-226, 78), F(-200, 140), F(-198, 208), F(-150, 92), F(-142, 230), F(-326 + 22 * s, max(0.f, 20 * c)), F(-276 - 22 * s, max(0.f, -20 * c))};
        p.face = EFFORT, p.side = -1, p.tilt = .1f, p.look = {-1, 0}, p.kl = p.kr = 1, p.el = -1, p.er = -1, p.under = true;
    } else {
        float k = 24 * s;
        p = {F(-262, 50), F(-334, 50), F(-394, 100), F(-452, 16), F(-300, 2), F(-166 + k, 84 + k), F(-150 - k, 172 - k)};
        p.face = EFFORT, p.side = 1, p.tilt = -.12f, p.look = {1, 0}, p.kl = p.kr = -1, p.el = -1, p.er = 1, p.under = true;
    }
    return p;
}

static void wheatFly(float since) {
    if (since < 0) return;
    for (int i = 0; i < 26; i++) {
        float t = std::fmod(since + hash(float(i), 21) * .7f, 1.f);
        float side = i % 2 ? 1.f : -1.f;
        V v{side * (90 + 260 * hash(float(i), 22)), -250 - 420 * hash(float(i), 23)};
        V p = V{165 + side * 120, 1405} + v * t + V{0, 820 * t * t};
        if (i % 3 == 0) ear(p, t * 9 + i, .55f);
        else oval(p, 9, 5.5f, WHEAT, 1.5f, 1, t * 12 + i);
    }
}
// Flour out of the lip of the basin into a tub, `since` seconds after the stone came in.
static void flour(float since) {
    float fill = smooth(.15f, 1.9f, since);
    V tub{352, 1540};
    if (since > .12f) {
        bend({296, 1430}, {352, 1420}, {356, mix(1530.f, 1476.f, fill)}, 24 + 4 * std::sin(T * 31), FLOUR);
        for (int i = 0; i < 14; i++) {
            float t = std::fmod(T * 2.3f + i / 14.f, 1.f);
            oval({346 + 26 * hash(float(i), 31), 1425 + 90 * t}, 5, 6, WHITE);
        }
    }
    oval(tub + V{0, -46 - 44 * fill}, 56 * fill, 34 * fill, FLOUR, 3);
    poly({tub + V{-66, -52}, tub + V{66, -52}, tub + V{52, 4}, tub + V{-52, 4}}, WOOD, 4);
    line(tub + V{-60, -26}, tub + V{60, -26}, 5, 5, rgb(0x55606a));
}

// A fall seen from the crest, over his shoulder: the stone shrinks into the valley, a thud, a puff of white, somebody
// who runs. `u` is how far through the shot; `scratch` is the second time, when he scratches his head.
static void fromTop(float u, float white, bool scratch) {
    cam({540, 960}, 1);
    backdrop();
    float thud = u - .55f, quake = thud > 0 ? std::sin(thud * 90) * 9 * std::exp(-thud * 9) : 0;
    CY = 960 + quake;
    poly({{-20, 940}, {300, 900}, {700, 950}, {1100, 900}, {1100, 1940}, {-20, 1940}}, mix(SAGE, rgb(0xcfd9b0), .35f), 3);
    poly({{-20, 1080}, {420, 1010}, {640, 1120}, {200, 1240}, {-20, 1200}}, mix(SAGE, rgb(0xe8c86a), .45f), 0);
    poly({{620, 1000}, {1100, 960}, {1100, 1200}, {760, 1150}}, mix(SAGE, VIOLET, .18f), 0);
    for (V h : {V{220, 1030}, V{760, 1055}, V{860, 1000}, V{150, 1120}}) {
        box(h.x - 26, h.y - 30, h.x + 26, h.y, CREAM, 2);
        poly({{h.x - 36, h.y - 28}, {h.x, h.y - 60}, {h.x + 36, h.y - 28}}, rgb(0xb5604c), 2);
    }
    oval({490, 1132}, 74, 26, mix(STONE, CREAM, .2f), 3);
    oval({490, 1126}, 56, 15, mix(STONE, INK, .4f), 2);
    float t = clamp01(u / .55f), go = t * t * .45f + t * .55f;
    V c = mix(V{800, 1500}, V{490, 1100}, go) + V{0, -std::fabs(std::sin(go * 9.4f)) * 90 * (1 - go)};
    float rad = mix(150.f, 46.f, go);
    for (int i = 1; i < 5; i++) {
        V d = mix(V{800, 1500}, V{490, 1100}, clamp01(go - i * .11f));
        oval(d + V{0, rad * .7f}, rad * .16f, rad * .1f, CREAM, 0, .6f * (1 - go * .5f));
    }
    stone(c, go * 9, white, rad);
    if (thud > 0) {
        for (int i = 0; i < 8; i++) {
            float g = smooth(0, .2f, thud);
            V d = unit(-PI * (i + .5f) / 8);
            oval(V{490, 1112} + V{d.x * 135, d.y * 130} * g, 34 + 24 * hash(float(i), 51), 28 + 18 * hash(float(i), 52), FLOUR, 0, .95f - thud);
        }
        V f{mix(575.f, 790.f, clamp01(thud / .45f)), 1180 - std::fabs(std::sin(thud * 40)) * 10};
        float k = std::sin(thud * 40) * 14;
        for (float d : {-1.f, 1.f}) line(f + V{0, -24}, f + V{d * k, 0}, 6, 5, rgb(0x5a4a68), 1.5f);
        poly({f + V{-17, -62}, f + V{13, -64}, f + V{18, -22}, f + V{-14, -20}}, WHITE, 2);
        oval(f + V{-6, -76}, 14, 14, SKIN, 2);
        line(f + V{8, -54}, f + V{34, -74 + k}, 5, 4, SKIN, 1.5f);
    }
    CY = 960;
    // the crest he stands on, and his back
    poly({{-20, 1560}, {300, 1520}, {560, 1640}, {860, 1760}, {1100, 1790}, {1100, 1940}, {-20, 1940}}, SAGE, 5);
    float sag = smooth(.55f, .8f, u) * 22;
    V neck{265, 1330 + sag};
    C skin = mix(SKIN, FLOUR, white * .75f);
    for (float k : {-1.f, 1.f}) line(neck + V{k * 62, 330}, V{265 + k * 100, 1880}, 56, 42, mix(SKIN, VIOLET, .25f), 4);
    poly({neck + V{-150, 40}, neck + V{-60, 6}, neck + V{70, 6}, neck + V{158, 42}, neck + V{112, 370}, neck + V{-108, 370}}, TEAL, 5);
    line(neck + V{-108, 300}, neck + V{112, 300}, 14, 14, rgb(0xc99a52), 3);
    bool up = scratch && thud > 0;
    for (float k : {-1.f, 1.f}) {
        V sh = neck + V{k * 138, 56};
        bool head = up && k > 0;
        V el = head ? neck + V{250, -10} : neck + V{k * 215, 190};
        V to = head ? neck + V{128 + 14 * std::sin(u * 60), -128} : neck + V{k * 112, 285};
        line(sh, el, 44, 32, TEAL, 4);
        line(el, to, 31, 20, skin, 4);
        hand(to, el, skin, 2);
    }
    V head = neck + V{0, -105};
    for (float k : {-1.f, 1.f}) oval(head + V{k * 112, 6}, 26, 34, SKIN, 4);
    oval(head, 116, 122, HAIR, 5);
    for (int i = 0; i < 13; i++) oval(head + unit(PI * .08f + i * PI * .07f) * 108, 36, 36, HAIR, 0);
    for (int i = 0; i < 7; i++) bend(head + V{-80.f + i * 26, -60}, head + V{-96.f + i * 30, 10}, head + V{-84.f + i * 28, 70}, 4, mix(HAIR, STRAW, .3f));
    bend(neck + V{-70, 24}, neck + V{0, 62}, neck + V{70, 24}, 9, RED);
}

// `u` runs 0 to 1 over a second and a half.
static void decide(float u, float white) {
    T = 21.45f + u * .6f;  // clouds and blinks go on
    cam({mix(1055.f, 1025.f, u), 640}, mix(2.55f, 2.75f, smooth(0, 1, u)));
    backdrop();
    land(0);
    stone({940, 594}, LONG / R + 1.4f, white);
    float pull = smooth(.76f, .96f, u), sigh = smooth(.56f, .7f, u);
    if (pull < 1) ribbonOn({940 + pull * 70, 640 + pull * 70}, 146 * (1 - pull * .8f), 56 * (1 - pull * .7f));
    Pose p = standing(1090, -1, CALM);
    p.chest.y += 14 * sigh, p.head.y += 24 * sigh, p.head.x -= 8;
    p.tilt = -.22f * sigh;
    if (u < .24f) p.look = {-.55f, .85f}, p.head.y += 8;  // down at the empty basin
    else if (u < .56f) p.look = {-1, .15f};               // across to the ribbon
    else if (u < .76f) p.face = BLISS;                    // the breath out
    else p.look = {-.9f, .4f};
    float rest = smooth(.3f, .48f, u), take = smooth(.66f, .76f, u);
    V bow = V{962, 668} + V{pull * 96, pull * 66};
    p.lh = mix(mix(p.lh, V{1005, 590}, rest), bow, take), p.el = 1;
    man(p, white, true);
    if (pull > 0) bend({962 + 70 * pull, 660 + 60 * pull}, {990 + 60 * pull, 730 + 70 * pull}, p.lh, 7, RED);
    for (int i = 0; i < 4 && u > .56f && u < .8f; i++) {
        float f = (u - .56f) / .24f;
        oval(p.head + V{-60 - 70 * f - i * 14, 30.f + i * 5}, 8 + 9 * f, 6 + 6 * f, WHITE, 0, .7f * (1 - f));
    }
}

static void film() {
    backdrop();
    float white = track({{8, 0}, {9.2f, .25f}, {12.6f, .34f}, {13.6f, .62f}, {16.4f, .72f}, {21.5f, .9f}});
    if (T < 2.8f) {  // he buffs his pedestal while the stone runs off down the hill behind him
        cam({mix(730.f, 690.f, at(0, 2.8f)), 830}, mix(1.42f, 1.24f, at(0, 2.2f)));
        land(1);
        basinBack(0);
        basinFront();
        float a = mix(660.f, -40.f, clamp01(T / 2.75f) * clamp01(T / 2.75f) * .7f + T / 2.75f * .3f);
        float hop = std::fabs(std::sin(T * 5.2f)) * 34;
        shade(a, 130);
        stone(rolled(a) + OUT * hop, a / R, 0);
        for (int i = 1; i < 4; i++) oval(on(a + i * 90, 14), 20.f - i * 3, 14, rgb(0xe8d0a0), 0, .6f);  // dust
        float up = at(1.75f, 2.2f), rub = std::sin(T * 11) * 30 * (1 - up);
        Pose p = standing(830, 1, BLISS);
        p.hip = mix(V{828, 766}, p.hip, up), p.chest = mix(V{858, 704}, V{840, 672}, up), p.head = mix(V{874, 648}, V{848, 612}, up);
        p.tilt = mix(.35f + rub * .002f, -.1f, up);
        p.lh = mix(V{906 + rub, 736}, V{880, 692}, up), p.rh = mix(V{782, 760}, V{806, 708}, up);
        if (T > 2.25f) p.face = CALM;
        man(p, 0, true);
        for (int i = 0; i < 3; i++) {  // the shine he has raised
            float f = std::fmod(T * 1.6f + i / 3.f, 1.f), r = 22 * std::sin(PI * f);
            V c{900.f + i * 46, 722.f - i * 12};
            line(c + V{-r, 0}, c + V{r, 0}, 1, 1, WHITE, 0);
            line(c + V{0, -r}, c + V{0, r}, 1, 1, WHITE, 0);
            oval(c, r * .28f, r * .28f, WHITE);
        }
    } else if (T < 4.4f) {  // down it goes; the sack left in the basin goes flat
        cam({500, 1110}, mix(1.08f, 1.16f, at(2.8f, 4.4f)));
        land(1);
        float a = track({{2.8f, 120}, {3.15f, -110}});
        float turn = T > 3.15f ? std::sin((T - 3.15f) * 9) * (1 - at(3.9f, 4.4f)) : 0;
        basinBack(0);
        stone(rolled(a) + V{turn * 26, 0}, a / R + turn * .8f, 0);
        basinFront();
        puff({250, 1420}, T - 3.15f, .75f);
        float x = track({{2.8f, 700}, {4.4f, 330}});
        Pose p;
        float s = std::sin(T * 14);
        V f = on(x, 0);
        p = {f + V{0, -88}, f + V{-8, -160}, f + V{-16, -220}, f + V{-70, -130 + 30 * s}, f + V{52, -130 - 30 * s}, f + V{-30 + 30 * s, 24 - 30 * s - max(0.f, 24 * s)}, f + V{26 - 30 * s, -32 + 30 * s - max(0.f, -24 * s)}};
        p.side = -1, p.face = CALM, p.look = {-1, .5f}, p.kl = p.kr = 1, p.el = -1, p.er = 1;
        man(p, 0, true);
    } else if (T < 8.0f) {  // round one: the cheek
        float a = track({{4.4f, 390}, {5.4f, 520}, {5.75f, 490}, {7.05f, 752}, {7.3f, 758}});
        if (T > 7.3f) a = mix(758.f, 150.f, clamp01((T - 7.3f) / .65f) * clamp01((T - 7.3f) / .65f));
        float drop = at(7.3f, 7.48f);
        V look = on(track({{4.4f, 250}, {7.0f, 560}, {7.3f, 540}, {8.0f, 470}}), 120);
        cam(look, 1.62f);
        land(1);
        float go = T;
        float shake = std::sin(T * 47) * 2.5f;
        Pose p = pushing(0, T > 7.3f ? 758 : a + shake, go);
        if (drop > 0) {
            Pose q = pushing(2, 790, 0);
            auto down = [&](V v, V w) { return mix(v, w, drop); };
            p.hip = down(p.hip, on(530, 6)), p.chest = down(p.chest, on(455, 4)), p.head = down(p.head, on(385, 22));
            p.lh = down(p.lh, on(360, 4)), p.rh = down(p.rh, on(440, 0)), p.lf = down(p.lf, on(640, 10)), p.rf = down(p.rf, on(655, 34));
            p.tilt = mix(p.tilt, q.tilt, drop), p.face = drop > .6f ? BLISS : AGOG;
        }
        oval(on(455, -8), 130 * drop, 22 * drop, mix(SAGE, VIOLET, .6f), 0, 1, -.785f);
        shade(a, 130);
        float over = T > 7.3f ? 125 * std::exp(-std::pow((a - 480) / 230, 4)) : 0;
        if (T > 7.48f) man(p, 0, true);
        stone(on(a + (T < 7.3f ? shake : 0), R + over), a / R, 0);
        if (T <= 7.48f) man(p, 0, true);
    } else if (T < 9.2f) {
        fromTop(at_(8.0f, 9.2f), white, false);
    } else if (T < 12.6f) {  // round two: the back
        float a = track({{9.2f, 290}, {10.2f, 450}, {10.55f, 425}, {11.7f, 730}, {12.0f, 750}});
        if (T > 12.05f) a = mix(750.f, 230.f, clamp01((T - 12.05f) / .55f) * clamp01((T - 12.05f) / .55f));
        cam(on(track({{9.2f, 170}, {11.7f, 600}, {12.6f, 590}}), 150), track({{9.2f, 1.55f}, {11.0f, 1.7f}, {12.0f, 1.5f}}));
        land(1);
        float shake = std::sin(T * 47) * 2.5f, reach = at(11.35f, 11.75f);
        Pose p = pushing(1, T > 12.05f ? 750 : a + shake, T);
        if (reach > 0) {  // one hand off the stone, toward the pedestal; that is what loses it
            V to = V{940, 744} - p.chest;
            p.rh = mix(p.rh, p.chest + to * (138 / len(to)), reach), p.er = 1, p.under = false;
            p.face = AGOG, p.side = 1, p.look = {1, -.1f};
        }
        shade(a, 130);
        stone(on(a + (T < 12 ? shake : 0), R), a / R, white);
        man(p, white, true);
    } else if (T < 13.6f) {
        fromTop(at_(12.6f, 13.6f), white, true);
    } else if (T < 16.4f) {  // round three: the soles
        float a = track({{13.6f, 500}, {14.35f, 640}, {14.8f, 540}, {15.05f, 535}, {15.5f, 650}, {16.4f, LONG}});
        float body = track({{13.6f, 500}, {14.35f, 640}, {14.8f, 612}, {15.05f, 608}, {15.5f, 650}, {16.4f, LONG}});
        float shake = std::sin(T * 47) * 2.5f;
        cam(on(mix(320.f, LONG - 180, at(13.8f, 16.4f)), 130), mix(1.55f, 1.42f, at(13.6f, 16.4f)));  // the camera holds through the slip
        land(1);
        shade(a, 130);
        stone(on(a + shake, R), a / R, white);
        Pose p = pushing(2, body, T * .9f);
        V slid = UP * (a + shake - body);
        p.lf = p.lf + slid, p.rf = p.rf + slid;
        float buckle = at(14.45f, 14.8f) * (1 - at(15.1f, 15.45f));
        if (buckle > .5f) p.face = AGOG;
        for (V h : {p.lh, p.rh})
            for (int i = -2; i <= 2; i++) line(h + OUT * -14, h + OUT * (26.f - 4 * std::abs(i)) + UP * (i * 11.f), 4, 1, mix(SAGE, rgb(0x3f5a38), .7f));
        man(p, white, true);
        for (int i = 0; i < 3; i++) {  // sweat
            float f = std::fmod(T * 1.7f + i / 3.f, 1.f);
            oval(p.head + V{-20.f - 60 * f - i * 8, -50 - 40 * std::sin(PI * f) + 90 * f * f}, 6, 9, rgb(0x9fd8f0), 2, 1 - f, -.6f);
        }
    } else if (T < 18.8f) {  // it stays
        cam({mix(700.f, 800.f, at(17.2f, 17.9f)), mix(720.f, 690.f, at(17.2f, 17.9f))}, mix(1.4f, 1.62f, at(17.2f, 18.6f)));
        land(1 - at(18.0f, 18.8f));
        float u = at(16.4f, 17.1f);
        V from = on(LONG, R), rest{940, 594};
        V c = mix(from, rest, u) + V{0, -190 * std::sin(PI * u)};
        float wob = T > 17.1f ? std::sin((T - 17.1f) * 14) * std::exp(-(T - 17.1f) * 4) : 0;
        c.x += wob * 30;
        stone(c, LONG / R + u * 1.4f + wob * .15f, white);
        puff({940, 744}, T - 17.1f, .7f);
        float tie = at(17.6f, 17.95f);
        if (tie > 0) ribbonOn({c.x, c.y + 46}, 146 * tie, 56);
        if (T < 18.2f) {
            float up = at(17.15f, 17.55f), x = mix(440.f, 730.f, up);
            Pose p = standing(x, 1, T < 17.3f ? AGOG : CALM);
            V low{0, max(0.f, 730 - x)};  // the slope drops under him left of the crest
            for (V *q : {&p.hip, &p.chest, &p.head, &p.lh, &p.rh, &p.lf, &p.rf}) *q = *q + low;
            p.lf.y += 24 * (x < 730), p.rf.y -= 24 * (x < 730);
            float toss = at(16.4f, 16.55f) * (1 - at(17.0f, 17.2f));
            p.lh = mix(p.lh, p.chest + V{120, -60}, toss), p.rh = mix(p.rh, p.chest + V{95, -90}, toss), p.under = toss > .5f;
            float reach = at(17.5f, 17.65f) * (1 - at(17.95f, 18.2f));
            p.lh = mix(p.lh, {830, 664}, reach), p.rh = mix(p.rh, {812, 700}, reach);
            man(p, white, T < 17.6f);
        } else man(sitting(BLISS, 0), white, false);
    } else if (T < 19.8f) {  // quiet; no smoke; a bell
        cam({560, 1060}, mix(1.1f, 1.04f, at(18.8f, 19.8f)));
        land(0);
        basinBack(4);
        basinFront();
        baker({380, 1600}, .72f, at(19.2f, 19.5f), 0, 0, true);
        stone({940, 594}, LONG / R + 1.4f, white);
        ribbonOn({940, 640}, 146, 56);
        float down = at(19.3f, 19.55f);
        man(sitting(down > .5f ? AGOG : BLISS, down), white, false);
        float ring = T > 19.0f ? std::sin((T - 19) * 28) * std::exp(-(T - 19) * 3) : 0;
        V bell{545, 1560};
        line({592, 1540}, bell + V{0, -30}, 6, 6, WOOD, 3);
        V d = unit(PI / 2 + ring * .7f);
        poly({bell + V{-14, -26}, bell + V{14, -26}, bell + d * 30 + V{30, 0}, bell + d * 30 + V{-30, 0}}, rgb(0xe8b23a), 4);
        if (T > 19.0f && T < 19.7f)
            for (int i = 0; i < 5; i++) line(bell + unit(-.2f - i * .55f) * 52, bell + unit(-.2f - i * .55f) * 82, 5, 3, CREAM, 2);
    } else if (T < 21.4f) {  // the baker, the empty tray, the whole ears
        cam({300, 1390}, mix(2.0f, 2.25f, at(19.8f, 21.4f)));
        land(0);
        basinBack(6);
        basinFront();
        baker({405, 1548}, .95f, 1, 0, 0, true);
        for (int i = 0; i < 2; i++) {
            V c{200.f + i * 80, 1620.f - i * 10};
            oval(c + V{0, 40}, 36, 46, i ? TEAL : rgb(0x7a5a90), 3);
            oval(c, 27, 27, SKIN, 3);
            oval(c + V{0, -18}, 30, 15, i ? HAIR : rgb(0xb8743a), 2);
            for (float k : {-1.f, 1.f}) { oval(c + V{k * 9, -3}, 6, 7, WHITE, 1.5f); oval(c + V{k * 9 + 2, -6}, 3, 3.4f, INK); }
            oval(c + V{0, 13}, 5, 6, rgb(0x5a1c24), 1.5f);
            for (float k : {-1.f, 1.f}) { line(c + V{k * 30, 46}, c + V{k * 26, 14}, 9, 7, SKIN, 2); hand(c + V{k * 26, 14}, c + V{k * 30, 46}, SKIN, .55f); }
        }
    } else if (T < 22.7f) {  // the stone, the ribbon, the baker: one finger
        cam({1025, 670}, mix(1.5f, 1.65f, at(21.4f, 22.7f)));
        land(0);
        float go = at(22.3f, 22.7f);
        V c{940 - go * go * 360, 594 + go * go * 190};
        stone(c, LONG / R + 1.4f - go * 1.4f, white);
        Pose p = standing(1220, -1, T < 22.0f ? CALM : BLISS);
        if (T < 21.75f) p.look = {-.6f, .7f}, p.head.x -= 26, p.face = AGOG;
        float poke = at(21.95f, 22.3f);
        p.lh = mix(p.lh, {1138, 648}, poke), p.point = poke > .5f;
        man(p, white, true);
    } else if (T < 24.7f) {  // what it has been doing all along
        float since = T - 23.0f;
        float quake = since > 0 ? std::sin(T * 55) * 7 * std::exp(-since * 2.5f) : 0;
        cam({282 + quake, 1360 + quake}, mix(2.0f, 2.25f, at(22.7f, 24.7f)));
        land(at(23.6f, 24.6f));
        float a = track({{22.7f, 160}, {23.0f, -110}});
        float turn = since > 0 ? std::sin(since * 8.5f) : 0;
        basinBack(since > 0 ? 3 : 9);
        baker({452, 1560 - at(23.5f, 23.8f) * std::fabs(std::sin(T * 11)) * 34}, .82f, T < 23.3f ? 1 : 0, 0, at(23.5f, 23.8f) * .8f, false, at(23.25f, 23.35f));  // he jumps for joy
        stone(rolled(a) + V{turn * 26, std::fabs(turn) * 8}, a / R + turn * 1.1f, .95f);
        for (int i = 0; i < 4 && since > 0; i++)
            for (float side : {-1.f, 1.f}) {
                float press = clamp01(.55f + .45f * side * turn + since * .25f - i * .12f);
                ear({165 + side * (62.f + i * 17), 1444}, -PI / 2 + side * mix(.25f, 1.45f, press), 1.05f - i * .06f);
            }
        basinFront();
        flour(since);
        wheatFly(since < 1.4f ? since : -1);
        puff({170, 1426}, since, 1.05f);
        puff({250, 1440}, since - .55f, .7f);
    } else if (T < 26.2f) {  // the baker climbs up with a loaf; he sets it where the stone stood
        cam({840, 700}, mix(1.6f, 1.75f, at(24.7f, 26.2f)));
        land(1);
        float come = at(24.7f, 25.05f), take = at(25.05f, 25.35f), set = at(25.4f, 25.75f), tie = at(25.75f, 26.05f);
        V f{mix(570.f, 655.f, come), mix(1010.f, 900.f, come)};
        baker(f, .92f, 0, 0, come * (1 - at(25.45f, 25.8f)), false, at(25.3f, 25.4f));
        Pose p = standing(mix(808.f, 790.f, set), set > .2f ? 1.f : -1.f, BLISS);
        V gift = mix(f + V{100, -108}, V{p.chest.x - 62, p.chest.y + 34}, take);
        V c = mix(gift, V{940, 690}, set) + V{0, -90 * std::sin(PI * set)};
        float hold = take * (1 - at(26.05f, 26.2f));
        p.lh = mix(p.lh, c + V{-66, 30}, hold), p.rh = mix(p.rh, c + V{60, 34}, hold);
        man(p, .9f, tie <= 0);
        loaf(c, mix(.8f, 1.1f, set));
        if (tie > 0) ribbonOn({c.x, c.y + 4}, 100 * tie, 40);
        if (hold > .6f) hand(p.lh, p.chest, mix(SKIN, FLOUR, .7f), 1.05f), hand(p.rh, p.chest, mix(SKIN, FLOUR, .7f), 1.05f);
    } else {  // the loaf, and the valley at work
        float out = smooth(27.4f, 28.7f, T);
        cam(mix(V{mix(850.f, 830.f, at(26.2f, 27.4f)), 720}, V{562, 925}, out), mix(mix(1.9f, 1.75f, at(26.2f, 27.4f)), 1.05f, out));
        land(1);
        float turn = std::sin((T - 23) * 4);
        basinBack(5);
        stone(rolled(-110) + V{turn * 24, 0}, turn * 1.0f - .7f, .95f);
        basinFront();
        flour(9);
        puff({200, 1426}, std::fmod(T, 1.57f), .7f);
        baker({455, 1590 - std::fabs(std::sin(T * 7)) * 14}, .8f, 0, 0, -1, false, 1);
        V hello{548, 1412 + 0 * T}, sh{490, 1450};
        hello.x += std::sin(T * 9) * 26;
        line(sh, mix(sh, hello, .5f) + V{18, 6}, 13, 10, rgb(0xb96a48), 3);
        line(mix(sh, hello, .5f) + V{18, 6}, hello, 9, 7, SKIN, 3);
        hand(hello, sh, SKIN, .75f);
        loaf({940, 690}, 1.1f);
        ribbonOn({940, 694}, 100, 40);
        Pose p = sitting(CHEW, 0);
        float bite = std::pow(max(0.f, std::sin(T * 2.6f)), 3.f);
        p.lh = mix(V{830, 770}, V{800, 712}, bite), p.er = -1, p.el = 1;
        p.head.y += std::sin(T * 9) * 2;
        p.rf.y -= std::fabs(std::sin(T * 3)) * 16;
        man(p, .9f, false);
        V b = p.lh + V{12, -14};
        poly({b + V{-30, 2}, b + V{-24, -20}, b + V{-4, -30}, b + V{18, -24}, b + V{14, -8}, b + V{22, 2}, b + V{12, 14}, b + V{-16, 18}}, BREAD, 3.5f);
        poly({b + V{4, -24}, b + V{18, -24}, b + V{14, -8}, b + V{22, 2}, b + V{12, 14}, b + V{2, -4}}, CREAM, 2);
    }
}

// (film second, scene second), straight lines between; the scenes are written in their own seconds. The choice has no
// scene second: it sits between the baker's alarm and the flick.
static const float CHOICE = 18.8f;
static const float CLOCK[][2] = {{0, 0}, {2.6f, 2.8f}, {3.8f, 4.4f}, {7.0f, 8.0f}, {7.9f, 9.2f}, {10.9f, 12.6f}, {11.7f, 13.6f},
    {14.1f, 16.4f}, {16.5f, 18.8f}, {17.4f, 19.8f}, {18.8f, 21.4f}, {20.3f, 21.4f}, {21.4f, 22.7f}, {23.3f, 24.7f},
    {24.9f, 26.2f}, {30.0f, 31.3f}};

int main(int argc, char **argv) {
    float t = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    std::fill(img.begin(), img.end(), INK);
    if (t >= CHOICE && t < CHOICE + 1.5f) decide((t - CHOICE) / 1.5f, .9f);
    else {
        int i = 0;
        while (i + 2 < int(std::size(CLOCK)) && t >= CLOCK[i + 1][0]) i++;
        T = mix(CLOCK[i][1], CLOCK[i + 1][1], (t - CLOCK[i][0]) / (CLOCK[i + 1][0] - CLOCK[i][0]));
        film();
    }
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
