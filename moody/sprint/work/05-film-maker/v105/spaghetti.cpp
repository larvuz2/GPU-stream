// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V105, "Try to break it in two": our own painter. Usage: spaghetti FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// Everything is placed in design pixels (y downward) under one camera. A stick is a curve integrated from its
// curvature along its length, so the slow motion shows the cause as Audoly and Neukirch describe it (2005): at
// the first crack the two new ends spring back, the curvature of each half overshoots, and a bend that runs from
// the free end toward the hand adds to what is left there until the stick breaks again. The shape is staged, not
// simulated. A broken piece is its part of that curve, thrown as a rigid body.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <tuple>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f, DEG = PI / 180;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float hash(float x, float y) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }

static std::vector<C> img(W * H);
static float T = 0;

// Fills where `d` is negative inside `lo`..`hi` (screen pixels) with `paint`; `edge` sizes the rims, `soft` blurs.
template <class F, class G> static void fill_with(F d, G paint, V lo, V hi, float a, float edge, float soft) {
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(W - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
    const V sun{-.61f, -.79f};
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            V p{x + .5f, y + .5f};
            float v = d(p);
            float cov = soft > 0 ? 1 - smooth(-soft, soft, v) : clamp01(.5f - v);
            if (cov <= 0) continue;
            C c = paint(p);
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
template <class F> static void fill(F d, V lo, V hi, C col, float a = 1, float edge = 0, float soft = 0) {
    fill_with(d, [=](V) { return col; }, lo, hi, a, edge, soft);
}

// Screen-space shapes.
static void s_oval(V c, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    if (rx < .5f || ry < .5f) return;
    fill([=](V p) { V q = p - c; return (len({q.x / rx, q.y / ry}) - 1) * min(rx, ry); }, c - V{rx, ry}, c + V{rx, ry}, col, a, edge, soft);
}
static auto capsule_d(V a, V b, float ra, float rb) {
    V ab = b - a;
    float l2 = max(1e-4f, dot(ab, ab));
    return [=](V p) { float h = clamp01(dot(p - a, ab) / l2); return len(p - a - ab * h) - mix(ra, rb, h); };
}
static void s_limb(V a, V b, float ra, float rb, C col, float al = 1, float edge = 0) {
    float r = max(ra, rb);
    fill(capsule_d(a, b, ra, rb), {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, col, al, edge);
}
static void s_poly(const std::vector<V> &v, C col, float a = 1, float edge = 0) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V p) {
        float d = 1e18f, s = 1;
        for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
            V e = v[j] - v[i], w = p - v[i], q = w - e * clamp01(dot(w, e) / max(1e-4f, dot(e, e)));
            d = min(d, dot(q, q));
            bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
            if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
        }
        return s * std::sqrt(d) - .7f;
    }, lo, hi, col, a, edge);
}

// The camera: the design point at the middle of the picture and its scale; designs are drawn for a still 1080x1920.
static float CX = 540, CY = 960, Z = 1;
static V S(float x, float y) { return {540 + (x - CX) * Z, 960 + (y - CY) * Z}; }
// World-space shapes, sizes in centimeters.
static void oval(float x, float y, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    s_oval(S(x, y), rx * Z, ry * Z, col, a, edge * Z, soft * Z);
}
static void disc(float x, float y, float r, C col, float a = 1, float edge = 0, float soft = 0) { oval(x, y, r, r, col, a, edge, soft); }
static void limb(float x0, float y0, float x1, float y1, float r0, float r1, C col, float edge = 0, float a = 1) {
    s_limb(S(x0, y0), S(x1, y1), r0 * Z, r1 * Z, col, a, edge * Z);
}
static void box(float x0, float y0, float x1, float y1, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    V lo = S(x0, y0), hi = S(x1, y1), c = (lo + hi) * .5f, h = (hi - lo) * .5f;
    float rr = r * Z;
    fill([=](V p) { V q{std::fabs(p.x - c.x) - h.x + rr, std::fabs(p.y - c.y) - h.y + rr};
                    return len({max(q.x, 0.f), max(q.y, 0.f)}) + min(max(q.x, q.y), 0.f) - rr; }, lo, hi, col, a, edge * Z, soft * Z);
}
static void poly(std::initializer_list<V> w, C col, float a = 1, float edge = 0) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q.x, q.y));
    s_poly(v, col, a, edge * Z);
}

static const C INK = rgb(0x241a30), CREAM = rgb(0xfbefd8), WHEAT = rgb(0xffd23f), RED = rgb(0xe0533a), SKIN = rgb(0xf0b48c),
               BLUSH = rgb(0xe07f68), HAIR = rgb(0x4a2a22), COAT = rgb(0xf6f1ea), APRON = rgb(0x2b3a6b), COPPER = rgb(0xc9713f),
               WOOD = rgb(0x9b5a36), WHITE = rgb(0xffffff), STEEL = rgb(0xaab4c4);

static void dsc(float x, float y, float r, C c, float a = 1, float edge = 0, float soft = 0) { disc(x, y, r, c, a, edge, soft); }
static void seg(V a, V b, float ra, float rb, C c, float edge = 0, float al = 1) { limb(a.x, a.y, b.x, b.y, ra, rb, c, edge, al); }
// A stroke along a bent path, shaded as one shape so that its joints do not show.
static void curve(V a, V m, V b, float r, C c, float edge = 0) {
    std::vector<V> p;
    for (int i = 0; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        p.push_back(S(q.x, q.y));
    }
    float sr = r * Z;
    V lo = p[0], hi = p[0];
    for (V q : p) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V x) {
        float d = 1e9f;
        for (size_t i = 1; i < p.size(); i++) d = min(d, capsule_d(p[i - 1], p[i], sr, sr)(x));
        return d;
    }, lo - V{sr, sr}, hi + V{sr, sr}, c, 1, edge * Z);
}
static float ease_out(float x) { x = clamp01(x); return 1 - (1 - x) * (1 - x); }
static float pop(float t, float at) { float x = t - at; return x < 0 ? 0 : 1 + std::exp(-x * 9) * std::sin(x * 22) * .5f - std::exp(-x * 14); }

// ---- the stick --------------------------------------------------------------------------------------------------

constexpr float LEN = 760, HALF = 380, HY = 1190, RAD = 10;
struct Curve { std::vector<V> p; std::vector<float> heat; };

// The left half from the hand (u = 0) to the middle (u = HALF), with `k` the curvature at `u`, the hand at the origin.
template <class K> static Curve half(float angle, K k) {
    Curve c;
    V p{0, 0};
    float th = -angle, du = 4;
    for (float u = 0; u <= HALF + .1f; u += du) {
        float bend = k(u);
        c.p.push_back(p);
        c.heat.push_back(std::fabs(bend));
        th += bend * du;
        p = p + V{std::cos(th), std::sin(th)} * du;
    }
    return c;
}
// A whole stick bent evenly: `angle` is the slope at each hand. It is returned hand to hand.
static Curve arch(float angle, float y = HY) {
    float k = angle / HALF;
    Curve l = half(angle, [=](float) { return k; }), all;
    float shift = 540 - l.p.back().x;
    for (size_t i = 0; i < l.p.size(); i++) all.p.push_back(l.p[i] + V{shift, y}), all.heat.push_back(l.heat[i] * HALF);
    for (size_t i = l.p.size() - 1; i-- > 0;) all.p.push_back({1080 - l.p[i].x - shift, l.p[i].y + y}), all.heat.push_back(l.heat[i] * HALF);
    return all;
}
static C stick_color(float heat) {  // heat is curvature times HALF: 0.7 as bent by hand, 3 where it breaks
    C c = mix(WHEAT, rgb(0xff8a1f), smooth(.8f, 1.7f, heat));
    return mix(c, rgb(0xf0261a), smooth(1.7f, 2.9f, heat));
}
static void draw_line(const std::vector<V> &p, const std::vector<float> &heat, float r = RAD, float a = 1) {
    for (size_t i = 1; i < p.size(); i++) seg(p[i - 1] + V{6, 10}, p[i] + V{6, 10}, r, r, INK, 0, .18f * a);
    for (size_t i = 1; i < p.size(); i++) seg(p[i - 1], p[i], r, r, stick_color(heat.empty() ? 0 : heat[i]), 0, a);
    for (size_t i = 1; i < p.size(); i++) seg(p[i - 1] + V{-2, -3}, p[i] + V{-2, -3}, r * .28f, r * .28f, rgb(0xfff3c0), 0, .8f * a);
}
static void draw_curve(const Curve &c) { draw_line(c.p, c.heat); }

// The part of a stick from index `i0` to `i1`, thrown: `tau` seconds after it broke loose with speed `v` and spin `w`.
static void piece(const Curve &c, int i0, int i1, float tau, V v, float w, float g, float floor_y, int digit = 0, float badge = 0);
static void digit(V c, int n, float s);
static void piece(const Curve &c, int i0, int i1, float tau, V v, float w, float g, float floor_y, int number, float badge) {
    V mid{0, 0};
    for (int i = i0; i <= i1; i++) mid = mid + c.p[i];
    mid = mid * (1.f / (i1 - i0 + 1));
    float hit = (-v.y + std::sqrt(max(0.f, v.y * v.y + 2 * g * max(0.f, floor_y - mid.y)))) / g;
    float t = min(tau, hit);
    V at{mid.x + v.x * t, mid.y + v.y * t + .5f * g * t * t};
    V d = c.p[i1] - c.p[i0];
    float lie = std::atan2(d.y, d.x), turn = w * t;
    if (tau > hit - .12f) {  // it comes to lie flat
        float flat = std::round((lie + turn) / PI) * PI - lie;
        turn = mix(turn, flat, smooth(hit - .12f, hit + .12f, tau));
    }
    float cs = std::cos(turn), sn = std::sin(turn), straighten = smooth(0, .35f, tau);
    std::vector<V> out;
    for (int i = i0; i <= i1; i++) {
        V q = c.p[i] - mid;
        V line = d * ((i - i0) / float(max(1, i1 - i0)) - .5f);
        q = mix(q, line, straighten);  // a free piece springs straight
        out.push_back(at + V{q.x * cs - q.y * sn, q.x * sn + q.y * cs});
    }
    draw_line(out, {});
    if (number && badge > 0) digit(at + V{0, -74}, number, badge);
}
static void digit(V c, int n, float s) {
    if (s <= 0) return;
    dsc(c.x, c.y, 46 * s, INK, .35f);
    dsc(c.x, c.y - 4, 44 * s, CREAM, 1, 3);
    auto q = [&](float x, float y) { return c + V{x, y - 4} * s; };
    auto l = [&](float a, float b, float d, float e) { seg(q(a, b), q(d, e), 6 * s, 6 * s, INK); };
    if (n == 1) l(-8, -13, 3, -23), l(3, -23, 3, 23);
    if (n == 2) curve(q(-13, -12), q(-6, -30), q(10, -20), 6 * s, INK), curve(q(10, -20), q(20, -8), q(-13, 22), 6 * s, INK), l(-13, 22, 15, 22);
    if (n == 3) curve(q(-12, -18), q(22, -34), q(-1, -1), 6 * s, INK), curve(q(-1, -1), q(28, 8), q(-14, 21), 6 * s, INK);
    if (n == 4) l(7, -23, -15, 9), l(-15, 9, 16, 9), l(7, -23, 7, 23);
}
static void burst(V c, float tau) {  // the snap: short strokes flying out of the break
    if (tau < 0 || tau > .5f) return;
    for (int i = 0; i < 9; i++) {
        float a = i * 2 * PI / 9 + .35f, r = 34 + 260 * ease_out(tau * 2);
        V d{std::cos(a), std::sin(a)};
        seg(c + d * r, c + d * (r + 46 * (1 - tau * 2)), 7 * (1 - tau * 2), 1, CREAM);
    }
}

// ---- the cook ---------------------------------------------------------------------------------------------------

struct Face { V look{540, 1190}; float brow = 0, lid = .25f, mouth = 0, smile = .3f, tongue = 0, tilt = 0; };

static void eye(V c, const Face &f, float side) {
    float blink = std::fmod(T + .9f, 2.9f) < .12f ? 1.f : f.lid;
    oval(c.x, c.y, 29, 31, WHITE, 1, 2);
    V d = f.look - c;
    d = d * (1 / max(1.f, len(d)));
    V p = c + V{d.x * 11, d.y * 12};
    dsc(p.x, p.y, 15, rgb(0x3a2418));
    dsc(p.x, p.y, 8, INK);
    dsc(p.x - 5, p.y - 6, 4.5f, WHITE);
    // the upper lid: skin that comes down over the eye
    if (blink > .02f) {
        float edge = c.y - 31 + 62 * blink;
        fill([=](V s) {
            V q{CX + (s.x - 540) / Z, CY + (s.y - 960) / Z};
            V e{(q.x - c.x) / 31, (q.y - c.y) / 33};
            return max((len(e) - 1) * 31, q.y - edge - (q.x - c.x) * (q.x - c.x) * .006f) * Z;
        }, S(c.x - 33, c.y - 35), S(c.x + 33, c.y + 35), mix(SKIN, BLUSH, .25f));
        if (blink > .55f) curve({c.x - 28, edge}, {c.x, edge + 9}, {c.x + 28, edge}, 3.5f, HAIR);
        else curve({c.x - 28, edge + 3}, {c.x, edge - 4}, {c.x + 28, edge + 3}, 3, HAIR);
    }
    float raise = f.brow * 16, knit = f.brow < 0 ? -f.brow * 22 : 0;
    curve({c.x + side * 34, c.y - 45 - raise}, {c.x + side * 4, c.y - 62 - raise}, {c.x - side * 30, c.y - 46 - raise + knit}, 9, HAIR, 2);
}

// Head and shoulders about (540, 790); `dy` leans the whole figure.
static void cook(const Face &f, float dy, float splinter, float splinter_at) {
    float keepy = CY;
    CY -= dy;
    // shoulders, jacket, apron
    seg({430, 1060}, {650, 1060}, 105, 105, COAT, 6);
    box(352, 1070, 728, 1560, 90, COAT, 1, 5);
    poly({{450, 1150}, {630, 1150}, {668, 1560}, {412, 1560}}, APRON, 1, 4);
    seg({462, 1155}, {480, 960}, 9, 9, APRON, 1);
    seg({618, 1155}, {600, 960}, 9, 9, APRON, 1);
    for (int i = 0; i < 3; i++) dsc(410, 1085 + i * 62, 11, rgb(0x6d6a7a), 1, 2), dsc(670, 1085 + i * 62, 11, rgb(0x6d6a7a), 1, 2);
    seg({540, 900}, {540, 975}, 56, 66, SKIN, 3);
    poly({{478, 955}, {602, 955}, {540, 1052}}, RED, 1, 3);
    seg({482, 955}, {598, 955}, 17, 17, RED, 3);
    // head, turned a little about the neck
    float tx = f.tilt * 40;
    V h{540 + tx, 790};
    for (float s : {-1.f, 1.f}) {
        oval(h.x + s * 148, h.y + 12, 28, 40, SKIN, 1, 4);
        curve({h.x + s * 146, h.y - 8}, {h.x + s * 164, h.y + 10}, {h.x + s * 146, h.y + 30}, 4, BLUSH);
        for (int i = 0; i < 4; i++) dsc(h.x + s * (134 - i * 3), h.y - 62 + i * 19, 22 - i * 2.5f, HAIR, 1, 3);
    }
    oval(h.x, h.y, 144, 156, SKIN, 1, 9);
    for (float s : {-1.f, 1.f}) oval(h.x + s * 92, h.y + 46, 36, 24, BLUSH, .55f, 0, 12);
    float fx = tx * .45f;  // the face turns further than the skull
    eye({h.x - 54 + fx, h.y - 20}, f, -1);
    eye({h.x + 54 + fx, h.y - 20}, f, 1);
    // mouth under the mustache
    V m{h.x + fx, h.y + 99};
    if (f.mouth > .1f) {
        oval(m.x, m.y + 6, 30, 8 + 27 * f.mouth, rgb(0x6a2434), 1, 2);
        oval(m.x, m.y + 8 + 17 * f.mouth, 18, 7 * f.mouth, BLUSH);
    } else {
        curve({m.x - 38, m.y + 6 - f.smile * 14}, {m.x, m.y + 6 + f.smile * 24}, {m.x + 38, m.y + 6 - f.smile * 14}, 5.5f, rgb(0x7a2e36));
        if (f.tongue > 0) seg({m.x + 14, m.y + 10}, {m.x + 34 + 10 * f.tongue, m.y + 16 + 6 * f.tongue}, 13 * f.tongue, 15 * f.tongue, rgb(0xee7f8e), 2);
    }
    for (float s : {-1.f, 1.f}) {
        curve({m.x + s * 4, m.y - 30}, {m.x + s * 52, m.y - 2}, {m.x + s * 98, m.y - 30 - f.brow * 8 - f.smile * 6}, 15, HAIR, 4);
        dsc(m.x + s * 26, m.y - 24, 21, HAIR, 1, 4);
    }
    oval(h.x + fx * 1.3f, h.y + 36, 35, 42, mix(SKIN, BLUSH, .35f), 1, 6);
    dsc(h.x + fx * 1.3f - 10, h.y + 22, 9, WHITE, .35f, 0, 6);
    // the tall hat
    float sway = std::sin(T * 1.9f) * 3 + tx * .2f;
    for (auto [x, y, r] : {std::tuple<float, float, float>{-92, -236, 74}, {92, -238, 72}, {0, -266, 96}, {-38, -212, 76}, {46, -208, 76}})
        dsc(h.x + x + sway, h.y + y, r, COAT, 1, 7);
    box(h.x - 128, h.y - 200, h.x + 128, h.y - 116, 18, COAT, 1, 5);
    for (int i = -2; i <= 2; i++) seg({h.x + i * 44.f, h.y - 188}, {h.x + i * 46.f + sway * .5f, h.y - 140}, 2.5f, 2.5f, rgb(0xc9c3d6));
    if (splinter > 0) {  // the splinter in the hat, quivering
        float q = std::sin((T - splinter_at) * 38) * std::exp(-(T - splinter_at) * 2.2f) * .3f;
        V root{h.x + 76 + sway, h.y - 262};
        V tip = root + V{std::cos(-.75f + q), std::sin(-.75f + q)} * 118;
        seg(root, tip, 9, 8, WHEAT, 0);
        seg(root + V{-1, -3}, tip + V{-1, -3}, 2.5f, 2, rgb(0xfff3c0));
    }
    CY = keepy;
}

// A fist round the end of the stick at `p`, with its arm from the shoulder. `side` is -1 for the left.
static void arm(V p, float side, float dy) {
    V shoulder{540 + side * 168, 1085 + dy};
    V elbow{540 + side * 372 + (p.x - (540 + side * 350)) * .4f, mix(shoulder.y, p.y, .5f) + 190};
    V wrist = p + V{side * 40, 46};
    seg(shoulder, elbow, 62, 48, COAT, 6);
    seg(elbow, mix(elbow, wrist, .78f), 48, 38, COAT, 5);
    seg(mix(elbow, wrist, .74f), mix(elbow, wrist, .82f), 45, 43, rgb(0xd9d3e4), 3);
    seg(mix(elbow, wrist, .8f), wrist, 32, 28, SKIN, 3);
}
static void fist(V p, float side) {
    // the palm behind the stick, the four fingers curled over it, the thumb laid along the front
    seg(p + V{side * 40, 40}, p + V{side * 6, 14}, 34, 40, mix(SKIN, BLUSH, .15f), 4);
    for (int i = 0; i < 4; i++) {
        float x = p.x - side * 34 + side * i * 24;
        seg({x, p.y - 27 + i * 2.f}, {x + side * 4, p.y + 24}, 13.5f, 13, SKIN, 3);
        curve({x - 6, p.y - 6}, {x, p.y - 2}, {x + 7, p.y - 6}, 1.8f, BLUSH);
    }
    curve(p + V{side * 46, 42}, p + V{side * 8, 56}, p + V{-side * 26, 36}, 16, SKIN, 4);
    oval(p.x - side * 30, p.y + 34, 9, 6, rgb(0xf8d0bc));
}

// ---- the places -------------------------------------------------------------------------------------------------

static void wall(C low, C high, C tile_a, C tile_b) {
    for (int y = 0; y < H; y++) {
        C c = mix(low, high, clamp01(y / 1500.f));
        for (int x = 0; x < W; x++) img[y * W + x] = c;
    }
    for (int j = -2; j < 16; j++)
        for (int i = -2; i < 9; i++) {
            float x = i * 176 + (j & 1) * 88, y = j * 118;
            box(x + 5, y + 5, x + 171, y + 113, 16, mix(tile_a, tile_b, hash(i, j)), .85f);
            seg({x + 22, y + 18}, {x + 70, y + 18}, 3, 3, WHITE, 0, .12f);
        }
}
static void pan(float x, float y, float r, float sw) {
    V hook{x, y - r - 120}, c{x + sw, y};
    seg(hook, c + V{0, -r}, 11, 14, COPPER, 3);
    dsc(hook.x, hook.y, 14, rgb(0x7a4a34), 1, 2);
    dsc(c.x, c.y, r, COPPER, 1, 8);
    dsc(c.x, c.y, r * .7f, rgb(0xa9542f), 1, 5);
    seg(c + V{-r * .45f, -r * .2f}, c + V{-r * .15f, -r * .48f}, 6, 3, rgb(0xffd8a8), 0, .8f);
}
static void kitchen() {
    wall(rgb(0x3a2a52), rgb(0x5a3a5e), rgb(0x4d3a6a), rgb(0x5d4677));
    float sw = std::sin(T * 1.1f) * 5;
    dsc(540 + sw, 560, 330, rgb(0xffb35c), .34f, 0, 260);
    pan(150, 600, 82, std::sin(T * 1.4f) * 4);
    pan(78, 830, 54, std::sin(T * 1.7f + 2) * 4);
    // a shelf: a jar of spaghetti, a jar of tomatoes, a pot of basil
    box(770, 770, 1090, 796, 8, WOOD, 1, 4);
    box(798, 610, 884, 770, 22, rgb(0x8fb6c9), .5f, 4);
    for (int i = 0; i < 9; i++) seg({812 + i * 7.6f, 760}, {806 + i * 8.6f, 570 + 26 * hash(i, 5)}, 3.4f, 3.4f, WHEAT);
    box(808, 700, 874, 742, 8, CREAM, 1, 2);
    box(906, 668, 984, 770, 22, rgb(0xb83b3f), 1, 5);
    box(902, 650, 988, 674, 8, CREAM, 1, 3);
    poly({{1000, 718}, {1062, 718}, {1052, 770}, {1010, 770}}, COPPER, 1, 4);
    for (int i = 0; i < 11; i++)
        oval(1031 + (hash(i, 1) - .5f) * 74 + std::sin(T * 1.6f + i) * 3, 696 - hash(i, 2) * 46, 19, 13, mix(rgb(0x3d8a55), rgb(0x6fb36a), hash(i, 3)), 1, 3);
    // the lamp
    seg({540, -40}, {540 + sw, 356}, 3, 3, INK);
}
static void counter() {
    box(-40, 1420, 1120, 1472, 14, rgb(0xc07d4a), 1, 5);
    box(-40, 1470, 1120, 1960, 4, rgb(0x7c4634), 1);
    for (int i = 0; i < 4; i++) box(30 + i * 265, 1520, 265 + i * 265, 1900, 24, rgb(0x8d5240), 1, 8), dsc(148 + i * 265, 1570, 14, rgb(0xe8c48a), 1, 3);
    for (int i = 0; i < 14; i++) seg({i * 83.f + 10, 1438 + 20 * hash(i, 8)}, {i * 83.f + 70, 1436 + 20 * hash(i, 8)}, 2, 2, rgb(0xa5653e));
}
static void steam(float x, float y, float s) {
    for (int k = 0; k < 3; k++)
        for (int i = 0; i < 12; i++) {
            float yy = y - i * 17 * s, xx = x + (k - 1) * 34 * s + std::sin(i * .55f - T * 2.6f + k * 2) * 16 * s * (i / 12.f);
            dsc(xx, yy, (7 + i * 1.3f) * s, CREAM, .2f * (1 - i / 12.f), 0, 8);
        }
}
static void pot() {
    box(916, 1300, 1074, 1420, 22, STEEL, 1, 7);
    box(904, 1288, 1086, 1312, 10, rgb(0x8c96aa), 1, 3);
    seg({916, 1340}, {880, 1340}, 12, 12, rgb(0x8c96aa), 3);
    steam(992, 1270, 1);
}

// ---- the film ---------------------------------------------------------------------------------------------------

constexpr float SNAP2 = 3.4f, SNAP3 = 4.95f, SLOW = 7.0f, CRACK = 8.75f, CRACK2 = 14.1f, LAB = 15.25f, DINNER = 19.1f,
                SNAP4 = 20.5f, DARE = 21.6f, COUNTER = 1412;

// The three tries that have already broken lie on the counter.
static void leftovers(float t) {
    if (t > 6.9f && t < LAB)
        for (int i = 0; i < 6; i++) {
            float x = 70 + i * 168 + 40 * hash(i, 4), y = 1408 + 10 * hash(i, 6), l = 70 + 80 * hash(i, 7);
            draw_line({{x, y + 18 * hash(i, 2)}, {x + l, y + 60 * (hash(i, 9) - .5f)}}, {}, 8);
        }
}

// The pieces of one even break at index cuts, thrown apart.
static void thrown(const Curve &c, float tau, std::initializer_list<int> cuts, float speed, float g, float badge_from, bool badges, float floor_y = COUNTER) {
    std::vector<int> at{0};
    for (int x : cuts) at.push_back(x);
    at.push_back(int(c.p.size()) - 1);
    int n = int(at.size()) - 1;
    for (int i = 0; i < n; i++) {
        float side = (i - (n - 1) * .5f) / ((n - 1) * .5f);
        V v{side * 70 * speed + 15, -(330 + 60 * hash(i, n)) * speed};
        if (std::fabs(side) < .4f) v = {side * 70 * speed + 40, -130 * speed};  // the middle one drops clear of the face
        float w = (side * 1.7f + (i & 1 ? 1.1f : -.5f)) * speed;
        piece(c, at[i] + (i ? 4 : 0), at[i + 1] - (i < n - 1 ? 3 : 0), tau, v, w, g, floor_y + (floor_y != COUNTER && i == 1 ? 66 : 0), badges ? i + 1 : 0, pop(T, badge_from + i * .2f));
    }
    for (int x : cuts) burst(c.p[x], tau);
}

struct Bent { Curve c; V hl, hr; };
static Bent bent(float angle, float y = HY) {
    Curve c = arch(angle, y);
    return {c, c.p.front(), c.p.back()};
}
static void hands(V l, V r, float dy) {
    arm(l, -1, dy), arm(r, 1, dy);
}

// ---- tries one to three -----------------------------------------------------------------------------------------

static void tries(float t) {
    kitchen();
    Face f;
    float dy = std::sin(t * 2.2f) * 5;
    V hl{192, HY}, hr{888, HY};
    bool whole = false;
    float angle = 0, slide = 0;
    Curve gone = arch(.72f);
    if (t < 2.15f) {  // the hook: it is already flying
        float k = smooth(0, .25f, t + .15f);
        hl = {192 - 40 * k, HY + 20 * k}, hr = {888 + 40 * k, HY + 20 * k};
        f.look = {540 + 60 * std::sin(t * 3), 640}, f.brow = 1, f.lid = 0, f.mouth = .9f - .5f * smooth(1.3f, 1.9f, t);
        f.lid = .4f * smooth(1.5f, 2, t);
        dy -= 26 * std::exp(-t * 4);
    } else if (t < SNAP2) {  // gently, tongue out
        slide = 1 - ease_out((t - 2.15f) / .35f);
        whole = true, angle = .72f * smooth(2.55f, SNAP2, t);
        f.look = {540, HY}, f.tongue = smooth(2.3f, 2.6f, t), f.smile = .5f, f.brow = .3f, f.lid = .42f, f.tilt = -.6f * smooth(2.2f, 2.8f, t);
    } else if (t < 4.3f) {
        float u = t - SNAP2;
        f.look = u < .5f ? V{660, 500} : V{720, 640};
        f.brow = 1, f.lid = 0, f.mouth = .5f, f.tilt = .4f;
        dy -= 18 * std::exp(-u * 5);
    } else if (t < SNAP3) {  // the stern look
        slide = 1 - ease_out((t - 4.3f) / .2f);
        whole = true, angle = .72f * smooth(4.45f, SNAP3, t);
        f.look = {540, HY}, f.brow = -1, f.lid = .45f, f.smile = -.7f, dy += 34 * smooth(4.3f, 4.6f, t);
    } else {
        float u = t - SNAP3, give = smooth(5.6f, 6.1f, t);
        f.look = give > .5f ? V{420, 560} : V{620, 700};
        f.brow = mix(1, -.2f, give), f.lid = mix(0.f, .2f, give), f.mouth = .55f * (1 - give), f.smile = -.8f, f.tilt = -.5f * give;
        dy += 14 * give - 18 * std::exp(-u * 5);
    }
    if (whole) {
        Bent b = bent(angle);
        for (V &q : b.c.p) q.y += 170 * slide;
        hl = {b.hl.x, b.hl.y + 170 * slide}, hr = {b.hr.x, b.hr.y + 170 * slide};
        cook(f, dy, t > SNAP2 + .45f, SNAP2 + .45f);
        counter(), pot(), leftovers(t);
        hands(hl, hr, dy);
        draw_curve(b.c);
    } else {
        cook(f, dy, t > SNAP2 + .45f, SNAP2 + .45f);
        counter(), pot(), leftovers(t);
        hands(hl, hr, dy);
    }
    fist(hl, -1), fist(hr, 1);
    if (t < 2.15f) thrown(gone, t + .2f, {66, 128}, t < 1.7f ? .95f : .95f, 470, .55f, true);
    if (t >= SNAP2 && t < 4.3f) {
        thrown(gone, t - SNAP2, {60, 124}, .8f, 1500, SNAP2 + .25f, true);
        float u = (t - SNAP2) / .45f;  // the fourth piece flies into the hat
        if (u < 1) {
            V a{540, HY - 130}, b{616, 530}, q = mix(mix(a, V{800, 480}, u), mix(V{800, 480}, b, u), u);
            seg(q, q + V{std::cos(u * 14), std::sin(u * 14)} * 60, 9, 8, WHEAT);
        } else digit({800, 420}, 4, pop(t, SNAP2 + .6f));
    }
    if (t >= SNAP3 && t < SLOW) thrown(gone, t - SNAP3, {70, 134}, .85f, 1300, SNAP3 + .25f, true);
}

// ---- slow motion ------------------------------------------------------------------------------------------------

// The curvature of one half, `tau` seconds after the first crack. `strong` is how much the running bend adds.
static Curve after_crack(float tau, float angle, float strong, float &peak_u, float &peak) {
    float k0 = angle / HALF;
    // The ends hang free while the voice names them, then spring as it says so: the clock of the slow motion is the script.
    float run = smooth(2.5f, 5.3f, tau), uc = mix(HALF - 20, 150, run);
    float spring = .42f * smooth(0, .35f, tau) + .58f * smooth(1.45f, 2.05f, tau), back = smooth(2.1f, 2.8f, tau);
    Curve c = half(angle, [&](float u) {
        float free = smooth(-90, 90, u - (HALF - 420 * spring));  // the release runs in from the free end
        float k = k0 * (1 - free * (1.9f - .9f * back) * spring);
        float behind = smooth(uc, uc + 90, u);
        k += behind * std::sin((u - uc) * .034f) * k0 * 1.1f * run * std::exp(-(u - uc) / 120);
        float z = (u - uc) / 46;
        return k + k0 * strong * smooth(2.4f, 5.0f, tau) * std::exp(-z * z) + k0 * 1.4f * smooth(2.3f, 3, tau) * std::exp(-z * z);
    });
    peak_u = uc, peak = smooth(2.4f, 3, tau);
    return c;
}
static std::vector<V> placed(const Curve &c, float hx, bool mirror) {
    std::vector<V> out;
    for (V q : c.p) out.push_back({mirror ? 1080 - (hx + q.x) : hx + q.x, HY + q.y});
    return out;
}

static void slowmo(float t) {
    kitchen();
    float angle = .72f * smooth(7.45f, CRACK - .1f, t), tau = t - CRACK;
    Curve whole = arch(angle);
    float hx = whole.p.front().x;
    float peak_u = 0, peak = 0, other_u = 0, other = 0;
    Curve l, r;
    if (tau >= 0) l = after_crack(tau, angle, 3.0f, other_u, other), r = after_crack(tau, angle, 5.6f, peak_u, peak);
    Face f;
    f.lid = .2f, f.brow = tau < 0 ? -.3f : .7f, f.mouth = tau < 0 ? 0 : .45f, f.smile = 0;
    f.look = {540, HY};
    if (tau > 2.4f) f.look = placed(r, hx, true)[int(peak_u / 4)];
    if (t > CRACK2) f.look = {900, 700}, f.brow = 1, f.lid = 0, f.mouth = .8f;
    float slide = 1 - ease_out((t - SLOW) / .4f);
    V hl{hx, HY + 170 * slide}, hr{1080 - hx, HY + 170 * slide};
    cook(f, std::sin(t * 2) * 4, 1, SNAP2 + .45f);
    counter(), leftovers(t);
    // a dark veil so that the stick is what is seen
    float veil = .42f * smooth(SLOW, SLOW + .6f, t) * (1 - smooth(14.7f, 15.2f, t));
    hands(hl, hr, 0);
    for (C &o : img) o = mix(o, rgb(0x150d28), veil);
    if (tau < 0) {
        for (V &q : whole.p) q.y += 170 * slide;
        draw_curve(whole);
    } else {
        std::vector<V> lp = placed(l, hx, false), rp = placed(r, hx, true);
        std::vector<float> lh, rh;
        for (float k : l.heat) lh.push_back(k * HALF);
        for (float k : r.heat) rh.push_back(k * HALF);
        // the shake: a ring that rides the sharpest place of the running bend
        for (int side = 0; side < 2; side++) {
            float u = side ? peak_u : other_u, p = side ? peak : other;
            if (p <= 0 || (side && t >= CRACK2)) continue;
            V c = (side ? rp : lp)[int(u / 4)];
            float grow = smooth(2.5f, 5.3f, tau), r0 = 46 + 8 * std::sin(T * 14) + 16 * grow;
            C col = mix(CREAM, rgb(0xff5a3a), grow);
            for (float a = 0; a < 2 * PI; a += .05f) dsc(c.x + std::cos(a) * r0, c.y + std::sin(a) * r0, 4.5f, col, p * (side ? 1 : .55f));
            for (int i = 1; i <= 3; i++)  // and the way it has come
                dsc(mix(c.x, side ? 540 : 540, i * .22f), c.y - r0 - 22, 7.f - i, col, p * (side ? .8f : .4f) * (1 - i * .25f));
        }
        int gap = int(7 * smooth(0, .12f, tau));  // the break is drawn open: the ends hang apart, not point to point
        float fresh = smooth(.1f, .3f, tau) * (1 - smooth(1.3f, 1.6f, tau));  // marks on the two new ends
        for (V end : {lp[lp.size() - 1 - gap], rp[rp.size() - 1 - gap]}) {
            float r0 = 25 + 4 * std::sin(T * 11);
            for (float a = 0; fresh > 0 && a < 2 * PI; a += .1f) dsc(end.x + std::cos(a) * r0, end.y + std::sin(a) * r0, 3.5f, CREAM, fresh);
        }
        draw_line({lp.begin(), lp.end() - gap}, {lh.begin(), lh.end() - gap});
        if (t < CRACK2) draw_line({rp.begin(), rp.end() - gap}, {rh.begin(), rh.end() - gap});
        else {
            int cut = int(150 / 4);
            draw_line({rp.begin(), rp.begin() + cut}, {rh.begin(), rh.begin() + cut});
            Curve loose{rp, rh};
            piece(loose, cut + 4, int(rp.size()) - 1, t - CRACK2, {-190, -430}, -4.2f, 900, COUNTER);
            burst(rp[cut], t - CRACK2);
        }
        burst(whole.p[whole.p.size() / 2], tau);
    }
    fist(hl, -1), fist(hr, 1);
    if (t >= CRACK2) {
        digit({270, 1300}, 1, pop(t, CRACK2 + .15f));
        digit({540, 1320}, 2, pop(t, CRACK2 + .3f));
        digit({810, 1300}, 3, pop(t, CRACK2 + .45f));
    }
}

// ---- the lab ----------------------------------------------------------------------------------------------------

static void lab(float t) {
    wall(rgb(0x1d5866), rgb(0x2f7c86), rgb(0x3b8a92), rgb(0x4a9aa0));
    dsc(540, 520, 420, rgb(0xd6fff2), .3f, 0, 340);
    box(270, 250 - 400, 810, 300 - 250, 14, STEEL);
    float u = t - LAB, snap = 3.05f;
    // the bench
    box(-40, 1420, 1120, 1480, 14, STEEL, 1, 6);
    box(-40, 1478, 1120, 1960, 4, rgb(0x46566e), 1);
    // the machine: a squat box with one round eye, two arms and two clamps
    float bob = std::sin(t * 9) * 3 * (u > .5f && u < 2.6f);
    V head{540, 790 + bob};
    seg({540, 990}, {540, 1100}, 36, 36, rgb(0x6b7688), 5);
    box(380, 1330, 700, 1426, 30, rgb(0x8f9bb0), 1, 8);
    box(470, 1040, 610, 1350, 40, rgb(0xaab4c4), 1, 8);
    box(head.x - 190, head.y - 150, head.x + 190, head.y + 170, 90, rgb(0xdfe5ee), 1, 14);
    seg({head.x, head.y - 150}, {head.x, head.y - 230}, 9, 9, STEEL, 2);
    dsc(head.x, head.y - 244, 24 + 4 * std::sin(t * 8), u > snap ? rgb(0x66e08a) : rgb(0xffa43a), 1, 5);
    dsc(head.x, head.y - 20, 104, rgb(0x55617a), 1, 8);
    if (u < snap + .5f) {
        dsc(head.x, head.y - 20, 78, rgb(0x0f2438), 1, 4);
        V d{std::sin(t * 1.3f) * 8, 24.f};
        dsc(head.x + d.x, head.y - 20 + d.y, 34, rgb(0x6fe8d8));
        dsc(head.x + d.x, head.y - 20 + d.y, 16, INK);
        dsc(head.x + d.x - 12, head.y - 32 + d.y, 9, WHITE);
    } else {
        dsc(head.x, head.y - 20, 78, rgb(0x0f2438), 1, 4);
        curve({head.x - 46, head.y}, {head.x, head.y - 76}, {head.x + 46, head.y}, 13, rgb(0x6fe8d8));
    }
    for (int i = 0; i < 5; i++) dsc(head.x - 64 + i * 32, head.y + 128, 10, i < int(u * 2.2f) ? rgb(0x66e08a) : rgb(0x8a93a6), 1, 2);
    float twist = smooth(.45f, 1.7f, u), bend = .72f * smooth(1.85f, snap, u);
    Curve c = arch(bend, 1170);
    V hl = c.p.front(), hr = c.p.back();
    for (float s : {-1.f, 1.f}) {
        V p = s < 0 ? hl : hr, sh{head.x + s * 188, head.y + 60}, el{540 + s * 420, 1010};
        seg(sh, el, 30, 26, rgb(0xaab4c4), 5);
        seg(el, p + V{s * 46, -8}, 26, 22, rgb(0xaab4c4), 5);
        dsc(el.x, el.y, 34, rgb(0x6b7688), 1, 6), dsc(sh.x, sh.y, 38, rgb(0x6b7688), 1, 6);
    }
    auto stripes = [&](const std::vector<V> &p, int i0, int i1) {  // a painted line that winds as the stick is twisted
        for (int i = i0; i < i1; i++) {
            float ph = i * .055f + twist * i * .34f;
            if (std::cos(ph) < .1f) continue;
            V d = p[i + 1] - p[i];
            d = d * (1 / max(1.f, len(d)));
            V n{-d.y, d.x};
            dsc(p[i].x + n.x * std::sin(ph) * 9, p[i].y + n.y * std::sin(ph) * 9, 4.2f, rgb(0x8a3b1f));
        }
    };
    if (u < snap) {
        draw_curve(c), stripes(c.p, 0, int(c.p.size()) - 1);
    } else {
        float w = u - snap, a = .72f * std::exp(-w * 6) * std::cos(w * 22);
        Curve l = half(a, [=](float) { return a / HALF; });
        std::vector<V> lp, rp;
        float part = ease_out(w * 3), droop = .2f * part + .08f * std::exp(-w * 3) * std::sin(w * 24);
        for (size_t i = 0; i + 22 < l.p.size(); i++) {
            V q = l.p[i];
            V d{q.x * std::cos(droop) - q.y * std::sin(droop), q.x * std::sin(droop) + q.y * std::cos(droop)};
            lp.push_back(hl + d);
            rp.push_back({1080 - (hl.x + d.x), hl.y + d.y});
        }
        draw_line(lp, {}), draw_line(rp, {}), stripes(lp, 0, int(lp.size()) - 1), stripes(rp, 0, int(rp.size()) - 1);
        burst({540, c.p[c.p.size() / 2].y}, w);
        digit({390, 1075}, 1, pop(u, snap + .12f));
        digit({690, 1075}, 2, pop(u, snap + .3f));
    }
    {  // our cook, who never got two, peeks in from the corner
        float kx = CX, ky = CY, kz = Z, rise = ease_out((u - .5f) / .6f);
        V at{210, 1960 - 390 * rise - (u > snap ? 14 * std::sin((u - snap) * 14) * std::exp(-(u - snap) * 4) : 0)};
        Z = .66f, CX = 540 - (at.x - 540) / Z, CY = 790 - (at.y - 960) / Z;
        Face f;
        f.look = {900, u > snap ? 700.f : 560.f}, f.brow = u > snap ? 1 : -.4f, f.lid = u > snap ? 0 : .42f;
        f.mouth = u > snap ? .8f : 0, f.smile = -.5f, f.tilt = .4f;
        cook(f, 0, 1, SNAP2 + .45f);
        CX = kx, CY = ky, Z = kz;
    }
    for (float s : {-1.f, 1.f}) {  // the clamps, with the dial of twist on the left one
        V p = s < 0 ? hl : hr;
        box(p.x - 46 + s * 18, p.y - 58, p.x + 46 + s * 18, p.y - 14, 14, rgb(0x6b7688), 1, 5);
        box(p.x - 46 + s * 18, p.y + 14, p.x + 46 + s * 18, p.y + 58, 14, rgb(0x6b7688), 1, 5);
        dsc(p.x + s * 30, p.y - 36, 10, STEEL, 1, 2);
    }
    if (u > .4f && u < 2.1f) {  // an arrow that turns: the twist
        V o{hl.x + 20, hl.y - 8};
        float a0 = u * 5;
        for (float a = 0; a < 4.6f; a += .06f) dsc(o.x + std::cos(a0 + a) * 40, o.y + std::sin(a0 + a) * 92, 7, CREAM);
        V tip{o.x + std::cos(a0 + 4.6f) * 40, o.y + std::sin(a0 + 4.6f) * 92};
        V d{-std::sin(a0 + 4.6f) * 40, std::cos(a0 + 4.6f) * 92};
        d = d * (1 / len(d));
        V n{-d.y, d.x};
        poly({tip + d * 34, tip + n * 22, tip - n * 22}, CREAM);
    }
}

// ---- dinner -----------------------------------------------------------------------------------------------------

static void table() {
    box(-40, 1372, 1120, 1960, 20, CREAM, 1, 8);
    for (int i = 0; i < 8; i++) box(i * 160 - 20.f, 1380, i * 160 + 60.f, 1940, 0, RED, .55f);
    for (int j = 0; j < 4; j++) box(-40, 1420 + j * 140.f, 1120, 1480 + j * 140.f, 0, RED, .35f);
    oval(540, 1496, 270, 72, rgb(0xf7f3ea), 1, 10);
    oval(540, 1486, 200, 48, rgb(0xe6dfd2), 1, 4);
    for (int i = 0; i < 46; i++) {
        float x = 540 + (hash(i, 11) - .5f) * 300, y = 1476 - (hash(i, 12)) * 46 * (1 - std::fabs(x - 540) / 200);
        curve({x - 60, y + 8}, {x + (hash(i, 13) - .5f) * 90, y - 40}, {x + 58, y + 10}, 5, mix(WHEAT, rgb(0xe8a32c), hash(i, 14)), 0);
    }
    for (auto [x, y, r] : {std::tuple<float, float, float>{500, 1430, 44}, {566, 1422, 36}, {536, 1452, 38}}) dsc(x, y, r, rgb(0xc9372c), 1, 6);
    oval(548, 1404, 24, 11, rgb(0x4f9a52), 1, 3);
    steam(540, 1380, .8f);
    // a candle
    box(128, 1290, 182, 1470, 12, rgb(0xf2e6c8), 1, 6);
    oval(155, 1470, 62, 20, COPPER, 1, 5);
    float fl = std::sin(T * 11) * 4 + std::sin(T * 17) * 2;
    dsc(155, 1240, 110, rgb(0xffb340), .25f, 0, 90);
    seg({155, 1270}, {155 + fl, 1214}, 19, 3, rgb(0xffa02a), 0);
    seg({155, 1270}, {155 + fl * .5f, 1244}, 10, 3, rgb(0xfff2b0), 0);
    // a glass of water
    box(900, 1310, 990, 1466, 16, rgb(0xbfe6f2), .45f, 5);
    box(906, 1370, 984, 1458, 12, rgb(0x7fc4e0), .5f);
}

static void dinner(float t) {
    kitchen();
    Face f;
    float dy = std::sin(t * 2.2f) * 5;
    Curve gone = arch(.72f);
    float dare = smooth(DARE, DARE + .5f, t);
    if (t < SNAP4) {
        float slide = 1 - ease_out((t - DINNER) / .4f), angle = .72f * smooth(19.55f, SNAP4, t);
        Bent b = bent(angle);
        for (V &q : b.c.p) q.y += 170 * slide;
        V hl{b.hl.x, b.hl.y + 170 * slide}, hr{b.hr.x, b.hr.y + 170 * slide};
        f.look = {540, HY}, f.brow = .2f, f.smile = .4f, f.lid = .35f, f.tongue = smooth(19.7f, 20.1f, t);
        cook(f, dy, 1, SNAP2 + .45f);
        table();
        hands(hl, hr, dy), draw_curve(b.c), fist(hl, -1), fist(hr, 1);
        return;
    }
    float u = t - SNAP4;
    // surprised, then amused, then the dare: one brow up, eyes on us
    float amused = smooth(.5f, .9f, u);
    f.look = dare > .5f ? V{540, 1400} : V{540, 700};
    if (dare > .5f) f.look = {540, 800};
    f.brow = mix(1, .3f, amused), f.lid = mix(0.f, .3f, amused), f.mouth = .6f * (1 - amused), f.smile = .9f * amused;
    f.tilt = .35f * std::sin((t - DARE) * 1.3f) * dare;
    dy -= 18 * std::exp(-u * 5);
    if (dare > 0) dy += std::sin((t - DARE) * 4.2f) * 7;
    cook(f, dy, 1, SNAP2 + .45f);
    table();
    V hl{152 + 190 * dare, HY + 20 + 150 * dare}, hr{928, HY + 20};
    // the dare: a whole new stick held up in the right hand
    hr = mix(V{928, 1210}, V{808, 1095 + std::sin(t * 2.4f) * 12}, dare);
    arm(hl, -1, dy), arm(hr, 1, dy);
    if (dare > 0) {
        float lean = -.2f + std::sin(t * 2.4f) * .06f;
        V d{std::sin(lean), -std::cos(lean)};
        std::vector<V> s;
        for (int i = 0; i <= 20; i++) s.push_back(hr + d * (-70 + 480 * ease_out(dare) * i / 20.f));
        draw_line(s, {});
    }
    fist(hl, -1), fist(hr, 1);
    thrown(gone, u, {66, 130}, .72f, 1100, SNAP4 + .2f, t < DARE - .1f, 1590);  // in front of the plate, where all three show
}

static void camera(float t) {
    CX = 540, CY = 855, Z = 1.15f;
    if (t < 2.15f) Z = 1.2f - .05f * smooth(0, 1.6f, t);
    else if (t < SLOW) Z = 1.15f + .025f * smooth(2.15f, SLOW, t);
    else if (t < LAB) {  // closer to the stick for the slow motion
        float k = smooth(SLOW, SLOW + 1.2f, t) * (1 - smooth(14.5f, 15.2f, t));
        Z = 1.15f + .1f * k + .03f * smooth(9, 14, t) * k, CY = 855 + 75 * k;
    } else if (t < DINNER) Z = 1.08f + .07f * smooth(LAB, DINNER, t), CY = 1010;
    else {  // step back at the end, so that the words have the top
        float k = smooth(DARE - .2f, DARE + .6f, t);
        Z = mix(1.15f, .9f, k) * (1 + .025f * smooth(22, 27.2f, t)), CY = mix(855.f, 735.f, k);
    }
}

static void frame(float t) {
    camera(t);
    if (t < SLOW) tries(t);
    else if (t < LAB) slowmo(t);
    else if (t < DINNER) lab(t);
    else dinner(t);
}

int main(int, char **argv) {
    int number = std::atoi(argv[1]);
    T = number / 30.f;
    frame(T);
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .32f * (vx * vx + vy * vy);
            float g = (hash(x + number * 13.f, y) - .5f) * .015f;
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v + g) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
