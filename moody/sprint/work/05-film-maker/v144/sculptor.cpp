// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V144, "The sculptor who wanted a giant": our own flat gouache painter. Usage: sculptor FRAME, writes one 1080x1920
// RGB frame at 30 fps. The wind throws a sculptor's coat over his eyes at every blow, because its middle button is
// missing; each blind blow leaves him a smaller statue, down to the button. World units are screen pixels of the
// widest view; `CX`, `CY`, `Z` are the camera, `T` the film second.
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

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd5302c), SKIN = rgb(0xe39a72), GREY = rgb(0xc9c3c4),
               COAT = rgb(0x2f5470), WOOD = rgb(0x8a5636), IRON = rgb(0x6c6a78), MARBLE = rgb(0xf4f0ea), SHADE = rgb(0xa99fc4),
               SAND = rgb(0xd6a96f), WALL = rgb(0xc9785a), LEAF = rgb(0x6f8f4a), VIOLET = rgb(0x4a3a6a), CHALK = rgb(0xe8452f);

static float WIND = 0;  // how hard it blows, 0 to 1

// A closed smooth outline through the control points.
static std::vector<V> smoothed(const std::vector<V> &p) {
    std::vector<V> v;
    int n = int(p.size());
    for (int i = 0; i < n; i++) {
        V a = p[(i + n - 1) % n], b = p[i], c = p[(i + 1) % n], d = p[(i + 2) % n];
        for (int k = 0; k < 8; k++) {
            float t = k / 8.f, t2 = t * t, t3 = t2 * t;
            v.push_back((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t2 + (b * 3 - a - c * 3 + d) * t3) * .5f);
        }
    }
    return v;
}
static void blob(const std::vector<V> &p, C c, float edge = 3.5f, float a = 1) { poly(smoothed(p), c, edge, a); }
// Marble: the body, then its cool shadow as a smaller copy pushed down and to the left.
static void marble(const std::vector<V> &p, float edge = 4) {
    blob(p, MARBLE, edge);
    V mid{0, 0};
    for (V q : p) mid = mid + q;
    mid = mid * (1.f / p.size());
    std::vector<V> in;
    for (V q : p) in.push_back(mid + (q - mid) * .62f);
    V lo{1e9f, 0};
    for (V q : p) lo = {min(lo.x, q.x), max(lo.y, q.y)};
    for (V &q : in) q = mix(q, V{lo.x, lo.y}, .16f);
    blob(in, SHADE, 0, .42f);
}
static std::vector<V> moved(std::vector<V> p, V by, float rot, V about) {
    float c = std::cos(rot), s = std::sin(rot);
    for (V &q : p) { V d = q - about; q = about + by + V{d.x * c - d.y * s, d.x * s + d.y * c}; }
    return p;
}

static void button(V c, float r, bool shaded = true) {
    oval(c, r, r, MARBLE, 3.5f);
    if (shaded) oval(c + V{-r * .12f, r * .16f}, r * .7f, r * .7f, SHADE, 0, .45f);
    oval(c, r * .62f, r * .62f, MARBLE, 1.5f);
    for (float x : {-1.f, 1.f})
        for (float y : {-1.f, 1.f}) oval(c + V{x * r * .2f, y * r * .2f}, r * .11f, r * .11f, VIOLET);
}
// The two threads left where a button was.
static void stub(V c, float s) {
    for (int i = -1; i <= 1; i += 2) {
        V from = c + V{i * 2.5f, -3} * s;
        bend(from, from + V{i * 9.f + 7 * WIND * std::sin(T * 30 + i), -5} * s, from + V{i * 19.f + 12 * WIND, 12.f + 5 * i} * s, 2.4f * s, RED);
    }
}

enum Face { CALM, SQUINT, PROUD, AGOG };
// The sculptor's head at `c`: a bald dome, grey tufts, a long nose over a drooping mustache. `side` is where he faces.
static void head(V c, float tilt, float side, Face f, V look) {
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * side) + w * y; };
    for (int i = 0; i < 6; i++) oval(P(-40 - 5 * std::sin(i * 1.9f) - WIND * 16, -18 + i * 10.f + 4 * WIND * std::sin(T * 22 + i)), 19, 14, GREY, 2.5f);
    oval(c, 43, 52, SKIN, 3.5f, 1, tilt);
    oval(P(10, -34), 16, 9, WHITE, 0, .35f, tilt);
    for (float k : {-1.f, 1.f}) bend(P(-6, -50), P(2 + k * 10 + 26 * WIND, -70), P(k * 20 + 36 * WIND, -64 + 5 * std::sin(T * 17 + k)), 3, GREY);
    oval(P(-20, 6), 10, 14, SKIN, 2.5f);
    bool blink = std::fmod(T + 1.1f, 3.1f) < .11f;
    for (float x : {4.f, 32.f}) {
        V e = P(x, -8);
        if (f == PROUD || blink) bend(P(x - 10, -6), P(x, -15), P(x + 10, -6), 3.2f, INK);
        else {
            float r = f == AGOG ? 12.f : 9.f;
            oval(e, r, f == SQUINT ? (x > 10 ? 4.f : 8.f) : r * 1.1f, WHITE, 2.2f);
            oval(e + look * 3.5f, 4.6f, f == SQUINT && x > 10 ? 3.5f : 5.f, INK);
            oval(e + look * 3 + V{-1.5f, -2}, 1.6f, 1.6f, WHITE);
        }
        float lift = f == AGOG ? -12.f : f == PROUD ? -5.f : f == SQUINT ? (x > 10 ? 7.f : -8.f) : 0;
        line(P(x - 13, -23 + lift), P(x + 12, -26 + lift), 6, 5, GREY, 2);
    }
    blob({P(16, -6), P(30, 4), P(58, 20), P(52, 32), P(32, 30), P(18, 14)}, mix(SKIN, RED, .16f), 3);
    for (float k : {-1.f, 1.f})
        blob({P(28, 28), P(28 + k * 14, 26), P(28 + k * 34, 36), P(28 + k * 40, 54 + 2 * std::sin(T * 3)), P(28 + k * 20, 44), P(28, 42)}, GREY, 3);
    if (f == AGOG) oval(P(26, 50), 8, 10, rgb(0x5a1c24), 2.5f);
    else if (f == PROUD) bend(P(14, 46), P(27, 60), P(40, 46), 4.5f, rgb(0x7a2a30));
}

struct Pose {
    V hip, chest, head, lh, rh, lf, rf;
    float tilt = 0, side = 1;
    Face face = CALM;
    V look{1, 0};
    float kl = -1, kr = -1, el = 1, er = 1;
    float flap = 0;   // the coat's front, over his eyes
    int tool = 0;     // 1 a hammer in the right hand, 2 also a chisel in the left
    V tip{0, 0};      // where the chisel's point is
    bool sewn = false;
    float swing = 0;  // the hammer's angle from upright
    bool pat = false;  // the right hand lies flat
};
static void limb(V a, V b, float half, float s, float r0, float r1, C c) {
    V k = joint(a, b, half, s);
    line(a, k, r0, (r0 + r1) / 2, c, 3);
    line(k, b, (r0 + r1) / 2, r1, c, 3);
}
// A closed hand round a shaft: three knuckles and the thumb laid over them, none of them standing up.
static void fist(V c, float ang) {
    V u = unit(ang), w{-u.y, u.x};
    oval(c, 17, 16, SKIN, 3, 1, ang);
    for (int i = -1; i <= 1; i++) oval(c + u * (i * 10.f) + w * 9.f, 6, 9, SKIN, 2.2f, 1, ang);
    line(c - u * 11 - w * 9, c + u * 7 - w * 5, 6.5f, 5.5f, SKIN, 2.2f);
}
static void hammer(V h, float ang) {
    V top = h + unit(ang - PI / 2) * 62;
    line(h + unit(ang + PI / 2) * 16, top, 7, 7, WOOD, 2.5f);
    V a = unit(ang);
    line(top - a * 26, top + a * 26, 19, 19, IRON, 3.5f);
}
// The man, four heads tall, in a long blue coat with three marble buttons, the middle one gone until `sewn`.
static void man(const Pose &p) {
    V d = p.chest - p.hip;
    float l = max(1.f, len(d));
    V up = d * (1 / l), n{-up.y, up.x};  // `n` points to the picture's right when he stands
    for (V f : {p.lf, p.rf}) {
        float s = f.x == p.lf.x && f.y == p.lf.y ? p.kl : p.kr;
        limb(p.hip, f, 88, s, 21, 13, rgb(0x54424f));
        line(f + V{-6 * p.side, 0}, f + V{38 * p.side, 6}, 15, 11, rgb(0x5a3324), 3);
    }
    V shl = p.chest - n * 40, shr = p.chest + n * 40;
    limb(shl, p.lh, 78, p.el, 23, 14, mix(COAT, VIOLET, .3f));
    if (p.tool != 2) hand(p.lh, joint(shl, p.lh, 78, p.el), SKIN, .95f);
    float flare = WIND * 40;
    V hem = p.hip - up * 74;
    blob({p.chest + up * 26 - n * 24, p.chest + up * 26 + n * 24, shr + n * 8, p.chest - up * 70 + n * 40, p.hip + n * 46,
          hem + n * (62 + flare + 9 * std::sin(T * 13) * WIND), hem + n * 8 + up * 8, hem - n * (58 - flare * .6f), p.hip - n * 46,
          p.chest - up * 70 - n * 40, shl - n * 8}, COAT, 4);
    blob({p.chest - up * 20 - n * 40, p.hip - n * 40, hem - n * 44 + up * 10, hem - n * 16 + up * 14, p.chest - up * 50 - n * 16}, mix(COAT, VIOLET, .45f), 0, .7f);
    line(p.chest + up * 14 + n * 10, hem + n * 14 + up * 12, 2.5f, 2.5f, mix(COAT, INK, .5f));
    V b0 = p.chest - up * 4 + n * 26, b1 = p.chest - up * 56 + n * 26, b2 = p.chest - up * 108 + n * 26;
    button(b0, 13);
    if (p.sewn) button(b1, 13), line(b1 + V{-3, -3}, b1 + V{3, -3}, 1.5f, 1.5f, RED), line(b1 + V{-3, 3}, b1 + V{3, 3}, 1.5f, 1.5f, RED);
    else {
        // The front parts where nothing holds it: the shirt shows through a slit that opens with the wind.
        float g = 5 + 22 * WIND + 3 * WIND * std::sin(T * 19);
        blob({b1 + up * 34, b1 + n * g + up * 2, b1 - up * 34, b1 - n * g - up * 2}, rgb(0xf1e3c4), 3);
        stub(b1, 1.15f);
    }
    if (p.sewn && WIND > .05f) {
        // The same wind drags both halves apart above and below the button, and the cloth creases toward it.
        float g = 13 * WIND + 2 * std::sin(T * 23) * WIND;
        for (float k : {-1.f, 1.f}) {
            blob({b1 + up * (k * 46), b1 + up * (k * 30) + n * g, b1 + up * (k * 14), b1 + up * (k * 30) - n * g}, rgb(0xf1e3c4), 2.5f);
            for (float j : {-1.f, 1.f}) bend(b1 + up * (k * 4) + n * (j * 16), b1 + up * (k * 6) + n * (j * 30), b1 + up * (k * 18) + n * (j * 42), 2.2f * WIND, mix(COAT, INK, .55f));
        }
        button(b1, 13 + 1.5f * std::sin(T * 31) * WIND);
        line(b1 + V{-3, -3}, b1 + V{3, -3}, 1.5f, 1.5f, RED), line(b1 + V{-3, 3}, b1 + V{3, 3}, 1.5f, 1.5f, RED);
    }
    button(b2, 13);
    line(p.chest + up * 24, mix(p.chest, p.head, .55f), 16, 15, SKIN, 2.5f);
    head(p.head, p.tilt, p.side, p.face, p.look);
    blob({p.chest + up * 22 - n * 30, p.chest + up * 8, p.chest + up * 34 - n * 4}, mix(COAT, WHITE, .14f), 3);
    blob({p.chest + up * 22 + n * 30, p.chest + up * 8, p.chest + up * 34 + n * 4}, mix(COAT, WHITE, .14f), 3);
    auto arm = [&]() {
        if (p.tool) hammer(p.rh, p.swing);
        limb(shr, p.rh, 78, p.er, 23, 14, COAT);
        if (p.tool) fist(p.rh, p.swing + PI / 2);
        else if (p.pat) {
            for (int i = 0; i < 3; i++) line(p.rh + V{6, i * 7.f - 6}, p.rh + V{34, 8 + i * 6.f}, 6, 5, SKIN, 2.2f);
            oval(p.rh + V{2, 2}, 19, 13, SKIN, 3, 1, .3f);
        } else hand(p.rh, joint(shr, p.rh, 78, p.er), SKIN, .95f);
    };
    if (p.flap > .5f) arm();
    if (p.flap > .01f) {
        // The whole front of the coat, blown up from below and hung from the shoulders: its hem lies across the crown
        // of his head, one corner streams behind him, and the shirt is bare to the waist. The tip of his nose and one end
        // of his mustache stick out past it, so a face is plainly behind the cloth. No button and no thread shows on it,
        // or it reads as a mask with eyes.
        float g = p.flap, q = std::sin(T * 24) * 9 * g, r = std::sin(T * 17 + 2) * 6 * g;
        C under = mix(COAT, WHITE, .07f), fold = mix(COAT, INK, .42f), seam = mix(COAT, WHITE, .3f);
        V low = hem + up * 14;
        blob({p.chest + up * 14 - n * 22, p.chest + up * 14 + n * 34, p.chest - up * 60 + n * 40, low + n * 44, low + up * 6 + n * 14, low - n * 24, p.chest - up * 60 - n * 26}, rgb(0xf1e3c4), 3);
        line(p.chest - up * 6 + n * 10, low + up * 4 + n * 12, 2, 2, mix(rgb(0xf1e3c4), INK, .45f));
        for (int i = 0; i < 3; i++) oval(p.chest - up * (20 + 36.f * i) + n * 17, 3.5f, 3.5f, mix(rgb(0xf1e3c4), INK, .5f));
        auto to = [&](V from, float x, float y) { return mix(from, p.head + V{x, y}, g); };
        V sl = p.chest - n * 46, sr = p.chest + n * 46;  // where it still hangs from
        V side = to(low + n * 70, 46, 42), front = to(low + n * 56, 64, -20 + q * .4f), crown = to(low + n * 30, 30, -37 + r),
          mid = to(low, -8, -30 - r), back = to(low - n * 30, -56, -42 + q * .6f), tail = to(low - n * 60, -146, -26 + q * 2.4f),
          notch = to(low - n * 50, -76, -2 + q);
        blob({sl, sr, mix(sr, side, .5f) + n * 30, side, front, crown, mid, back, tail, notch, mix(notch, sl, .5f) - n * 12}, under, 4.5f);
        bend(p.chest - n * 14, to(p.chest, -38, 44), back + V{4, 20}, 3.5f, fold, g);
        bend(p.chest + n * 18, to(p.chest, 34, 40), crown + V{2, 24}, 3.5f, fold, g);
        bend(sl + up * 6, to(sl, -46, 30), notch + V{6, -8}, 3, fold, g);
        // the hem, turned toward us, with its stitching
        V lift{0, 9};
        bend(side + V{-9, -6}, front + V{-10, 6}, crown + lift, 3, seam, g);
        bend(crown + lift, mid + lift * 1.6f, back + lift, 3, seam, g);
        bend(back + lift, mix(back, tail, .5f) + V{0, 2}, tail + V{14, 4}, 3, seam, g);
        if (g > .7f) button(mix(tail, notch, .42f) + V{8, -2}, 12);
        if (g > .7f) {
            auto F = [&](float x, float y) { return p.head + V{x * p.side, y}; };
            blob({F(44, 6), F(66, 16), F(80, 30), F(68, 38), F(50, 34)}, mix(SKIN, RED, .16f), 3);
            blob({F(46, 36), F(66, 38), F(78, 54 + 2 * std::sin(T * 3)), F(66, 68), F(62, 52), F(46, 46)}, GREY, 3);
        }
    }
    if (p.tool == 2) {  // the chisel: a steel shank from the left fist to its point
        V dir = p.tip - p.lh;
        float m = max(1.f, len(dir));
        dir = dir * (1 / m);
        line(p.lh - dir * 30, p.tip - dir * 12, 8, 7, IRON, 2.5f);
        line(p.tip - dir * 16, p.tip, 7, 1.5f, mix(IRON, WHITE, .4f), 2);
        fist(p.lh, std::atan2(dir.y, dir.x));
    }
    if (p.flap <= .5f) arm();
}
static Pose standing(float x, float side = 1) {
    Pose p{{x, 1290}, {x + side * 6, 1158}, {x + side * 14, 1074}, {x - 56, 1270}, {x + 68, 1266}, {x - 30, 1450}, {x + 34, 1450}};
    p.side = side, p.look = {side, 0}, p.el = 1, p.er = -1;
    return p;
}

// ---- the statues, each standing on the plinth whose top is at y = 1330
static const V BASE{650, 1330};

static const std::vector<V> ARM{{690, 862}, {748, 830}, {800, 760}, {820, 660}, {808, 620}, {840, 590}, {874, 612}, {872, 668}, {854, 686}, {838, 790}, {776, 880}, {712, 920}};
// The half-carved giant; `armed` keeps the raised arm on.
static void giant(bool armed) {
    marble({{560, 1330}, {548, 1180}, {566, 1070}, {538, 950}, {556, 860}, {618, 830}, {682, 834}, {730, 880}, {716, 960}, {700, 1060}, {740, 1180}, {752, 1330}, {670, 1330}, {652, 1200}, {636, 1330}});
    marble({{564, 862}, {530, 900}, {500, 990}, {520, 1040}, {552, 990}, {592, 910}});
    marble({{600, 760}, {612, 706}, {652, 690}, {690, 716}, {694, 778}, {668, 830}, {624, 828}});
    bend({618, 752}, {634, 744}, {646, 752}, 3, SHADE), bend({660, 752}, {672, 744}, {684, 752}, 3, SHADE);
    line({652, 750}, {660, 784}, 3, 5, SHADE);
    bend({628, 804}, {656, 792}, {682, 804}, 5, SHADE);
    for (float k : {-1.f, 1.f}) {
        oval({648 + k * 19, 756}, 5, 4, VIOLET);
        bend({648 + k * 8, 742}, {648 + k * 20, 732}, {648 + k * 34, 742}, 4, VIOLET);
        marble({{648, 786}, {648 + k * 20, 782}, {648 + k * 40, 812}, {648 + k * 16, 800}}, 3);
        marble({{648, 848}, {648 + k * 58, 826}, {648 + k * 62, 862}, {648 + k * 22, 888}}, 3.5f);
    }
    if (armed) marble(ARM);
    else poly({{698, 852}, {712, 876}, {704, 884}, {726, 890}, {716, 908}, {736, 916}, {712, 922}, {690, 870}}, SHADE, 3);
}
// The horse; `leg` 0 is whole, above 0 its near foreleg has broken off and fallen that far.
static void horse(float leg, float lean) {
    V about{560, 1330};
    auto M = [&](std::vector<V> p) { return moved(p, {0, 0}, lean, about); };
    auto limbm = [&](float x, float top, float kx) { marble(M({{x - 20, top}, {x + 22, top}, {x + kx + 12, 1240}, {x + 16, 1312}, {x + 24, 1330}, {x - 18, 1330}, {x - 12, 1310}, {x + kx - 14, 1244}})); };
    limbm(548, 1150, -18);
    limbm(710, 1150, -14);
    bend(M({{512, 1100}})[0], M({{466, 1110}})[0], M({{480 - WIND * 20, 1220}})[0], 17, MARBLE);
    limbm(580, 1160, -16);
    marble(M({{516, 1090}, {590, 1074}, {680, 1090}, {726, 1040}, {752, 992}, {796, 1010}, {760, 1120}, {740, 1180}, {660, 1200}, {570, 1196}, {514, 1154}}));
    marble(M({{738, 1004}, {760, 958}, {790, 942}, {822, 990}, {868, 1042}, {852, 1070}, {806, 1052}, {772, 1028}}));
    for (float x : {752.f, 778.f}) marble(M({{x - 10, 962}, {x - 4, 918}, {x + 14, 958}}), 3);
    for (int i = 0; i < 5; i++) marble(M({{748 - i * 14.f, 960 + i * 25.f}, {722 - i * 15.f - WIND * 14, 964 + i * 27.f}, {726 - i * 14.f, 998 + i * 24.f}, {748 - i * 13.f, 990 + i * 24.f}}), 2.5f);
    V eye = M({{790, 988}})[0];
    bend(eye + V{-9, -3}, eye + V{0, 4}, eye + V{9, -3}, 3, VIOLET);
    std::vector<V> near{{700, 1150}, {742, 1148}, {750, 1240}, {770, 1310}, {780, 1330}, {736, 1330}, {738, 1310}, {722, 1246}, {696, 1190}};
    if (leg <= 0) marble(M(near));
    else {
        marble(moved(near, {leg * 110, leg * 40}, -leg * 1.35f, {740, 1330}));
        poly(M({{694, 1162}, {714, 1176}, {724, 1164}, {744, 1178}, {740, 1150}, {702, 1146}}), SHADE, 3);
    }
}
// The dog; `off` above 0 has its head broken off and fallen that far.
static void dog(float off) {
    marble({{560, 1250}, {600, 1226}, {668, 1230}, {700, 1200}, {736, 1210}, {726, 1262}, {706, 1280}, {712, 1330}, {684, 1330}, {676, 1286}, {620, 1284}, {612, 1330}, {584, 1330}, {578, 1284}, {556, 1274}});
    bend({566, 1246}, {526, 1230}, {520, 1180 - 6 * std::sin(T * 6)}, 11, MARBLE);
    std::vector<V> h{{690, 1208}, {700, 1166}, {734, 1150}, {766, 1166}, {796, 1188}, {792, 1210}, {756, 1214}, {728, 1232}, {700, 1228}};
    V by{off * 34, off * off * 205};
    float r = off * 1.9f;
    marble(moved(h, by, r, {730, 1195}));
    marble(moved({{706, 1158}, {688, 1176}, {678, 1224}, {700, 1228}, {718, 1188}}, by, r, {730, 1195}), 3);
    V e = moved({{744, 1180}}, by, r, {730, 1195})[0], nose = moved({{794, 1192}}, by, r, {730, 1195})[0];
    bend(e + V{-8, -2}, e + V{0, 4}, e + V{8, -2}, 3, VIOLET);
    oval(nose, 7, 6, VIOLET);
    if (off > 0) poly({{690, 1210}, {704, 1222}, {712, 1208}, {726, 1222}, {730, 1204}, {700, 1198}}, SHADE, 3);
}
// The mouse at `c`; `bits` above 0 sends its ears and tail flying, and what is left is a button.
static void mouse(V c, float s, float bits) {
    V by{bits * 120, -bits * 90 + bits * bits * 220};
    bend(c + V{-30, 12} * s + by * -.6f, c + V{-66, 30} * s + V{-by.x, by.y}, c + V{-72, -10} * s + V{-by.x, by.y}, 4.5f * s, MARBLE);
    if (bits <= 0) marble({c + V{-38, 8} * s, c + V{-18, -26} * s, c + V{18, -26} * s, c + V{52, 4} * s, c + V{44, 18} * s, c + V{0, 24} * s, c + V{-30, 22} * s});
    for (float k : {0.f, 1.f}) {
        V e = c + V{6 + k * 26, -30 - k * 2} * s + V{by.x * (k * 2 - 1), by.y};
        oval(e, 14 * s, 16 * s, MARBLE, 3);
        oval(e, 7 * s, 9 * s, SHADE, 0, .7f);
    }
    if (bits <= 0) {
        oval(c + V{26, -5} * s, 3.6f * s, 4 * s, INK);
        oval(c + V{53, 6} * s, 5 * s, 5 * s, mix(SHADE, RED, .5f), 1.5f);
        for (float a : {-.2f, .25f}) line(c + V{48, 6} * s, c + V{48, 6} * s + unit(a) * (30 * s), 1.2f, .8f, VIOLET);
    }
}

// The last giant: a stone man in a stone coat whose one button is as big as his head. `k` scales it about its feet.
static void colossus() {
    for (float x : {590.f, 710.f}) marble({{x - 40, 1240}, {x + 40, 1240}, {x + 44, 1330}, {x + 74, 1360}, {x + 70, 1390}, {x - 44, 1390}, {x - 40, 1330}});
    marble({{590, 560}, {710, 560}, {780, 600}, {792, 760}, {770, 900}, {812, 1100}, {830, 1270}, {736, 1286}, {650, 1262}, {566, 1286}, {470, 1270}, {490, 1100}, {532, 900}, {508, 760}, {520, 600}}, 5);
    marble({{524, 610}, {478, 680}, {458, 830}, {482, 960}, {526, 968}, {528, 840}, {560, 700}});
    marble({{776, 610}, {822, 680}, {842, 830}, {818, 960}, {774, 968}, {772, 840}, {740, 700}});
    for (float x : {502.f, 798.f}) marble({{x - 26, 958}, {x + 26, 958}, {x + 24, 1012}, {x, 1030}, {x - 24, 1012}});
    marble({{594, 462}, {606, 402}, {650, 380}, {694, 402}, {706, 462}, {690, 540}, {650, 568}, {610, 540}}, 5);
    for (float k : {-1.f, 1.f}) {
        bend({650 + k * 12, 448}, {650 + k * 28, 434}, {650 + k * 44, 448}, 6, SHADE);
        bend({650 + k * 14, 466}, {650 + k * 27, 458}, {650 + k * 40, 466}, 3.5f, VIOLET);
        marble({{650, 500}, {650 + k * 22, 494}, {650 + k * 62, 524}, {650 + k * 70, 560}, {650 + k * 34, 532}, {650, 522}}, 3);
        marble({{650 + k * 10, 566}, {650 + k * 66, 566}, {650 + k * 26, 640}}, 4);
    }
    marble({{642, 450}, {658, 450}, {670, 506}, {650, 516}, {630, 506}}, 3);
    line({650, 660}, {650, 700}, 4, 4, SHADE), line({650, 900}, {650, 1250}, 4, 4, SHADE);
    bend({540, 930}, {650, 962}, {760, 930}, 7, SHADE);
    button({650, 800}, 92);
    for (float k : {-1.f, 1.f}) bend({650 - 24, 800 - k * 24}, {650, 800}, {650 + 24, 800 + k * 24}, 6, mix(SHADE, VIOLET, .3f));
}

static void chips(V c, float since, float s, int n = 26) {
    if (since < 0 || since > 1.3f) return;
    float a = 1 - smooth(.8f, 1.3f, since);
    for (int i = 0; i < n; i++) {
        V d = unit(-PI * hash(float(i), 31) * 1.2f + .1f * PI);
        float v = (220 + 420 * hash(float(i), 32)) * s;
        V q = c + d * (v * since) + V{0, 700 * s * since * since};
        q.y = min(q.y, 1440 + 20 * hash(float(i), 33));
        float r = (7 + 15 * hash(float(i), 34)) * s, an = i * 1.7f + since * 6;
        poly({q + unit(an) * r, q + unit(an + 2.2f) * (r * .8f), q + unit(an + 4) * r}, i % 3 ? MARBLE : mix(MARBLE, SHADE, .5f), 2.5f, a);
    }
}
static void dust(V c, float since, float s = 1) {
    if (since < 0 || since > .9f) return;
    float g = smooth(0, .4f, since), a = 1 - smooth(.3f, .9f, since);
    for (int i = 0; i < 9; i++) {
        V d = unit(2 * PI * i / 9 + hash(float(i), 8));
        oval(c + V{d.x * 120 * g, d.y * 55 * g - 24 * since} * s, (22 + 30 * g) * s, (18 + 24 * g) * s, CREAM, 0, a * .85f);
    }
}
static void burst(V c, float since) {  // the flash of a blow
    if (since < 0 || since > .22f) return;
    for (int i = 0; i < 9; i++) {
        V d = unit(2 * PI * i / 9 + .3f);
        line(c + d * (20 + 200 * since), c + d * (52 + 320 * since), 6, 1, WHITE);
    }
}

// The yard: sky, a wall with an arch, a tree, the second block, sand, and the plinth.
static void yard(bool block, bool plinth) {
    for (int y = 0; y < H; y++) {
        C c = mix(rgb(0x4f93a8), rgb(0xf6d29a), smooth(.08f, .6f, y / float(H)));
        std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, c);
    }
    for (int i = 0; i < 4; i++) {
        float x = std::fmod(150 + i * 390 + T * (14 + 380 * 0), 1500.f) - 200, y = 330 + 90 * hash(float(i), 2);
        for (int k = 0; k < 4; k++) oval({x + k * 52.f, y - 18 * std::sin((k + .5f) * PI / 4)}, 54, 26, CREAM, 0, .75f);
    }
    poly({{-500, 1030}, {330, 1030}, {330, 1330}, {-500, 1330}}, WALL, 4);
    poly({{-500, 1000}, {352, 1000}, {352, 1040}, {-500, 1040}}, mix(WALL, CREAM, .35f), 4);
    poly({{330, 1100}, {1500, 1100}, {1500, 1330}, {330, 1330}}, mix(WALL, VIOLET, .18f), 4);
    for (int i = 0; i < 46; i++) {
        float x = hash(float(i), 61) * 1500 - 300, y = 1060 + hash(float(i), 62) * 240;
        box(x, y, x + 46, y + 16, mix(WALL, i % 2 ? VIOLET : CREAM, .22f), 0, .8f);
    }
    blob({{40, 1330}, {50, 1170}, {110, 1110}, {170, 1170}, {180, 1330}, {110, 1350}}, mix(VIOLET, INK, .2f), 4);
    float lean = 6 * std::sin(T * 1.7f) + WIND * 90;
    line({150, 1010}, {160 + lean * .4f, 830}, 18, 11, WOOD, 3);
    for (int i = 0; i < 46; i++) {
        V q{150 + (hash(float(i), 71) - .5f) * 310, 780 + (hash(float(i), 72) - .5f) * 210};
        q.x += lean * (.5f + hash(float(i), 73)) + 7 * std::sin(T * 4 + i) * (.3f + WIND * 2);
        oval(q, 40, 26, mix(LEAF, i % 3 ? rgb(0x3f6040) : rgb(0xc9b04a), .25f + .4f * hash(float(i), 74)), 2.5f, 1, .5f * hash(float(i), 75) + WIND * .5f);
    }
    poly({{-500, 1330}, {1600, 1330}, {1600, 2500}, {-500, 2500}}, SAND, 4);
    for (int i = 0; i < 150; i++) {
        V q{hash(float(i), 81) * 1700 - 300, 1345 + hash(float(i), 82) * 520};
        oval(q, 3 + 9 * hash(float(i), 83), 2 + 4 * hash(float(i), 84), i % 4 ? mix(SAND, VIOLET, .3f) : MARBLE, i % 4 ? 0 : 1.5f);
    }
    if (block) {
        oval({950, 1385}, 160, 26, VIOLET, 0, .35f);
        poly({{850, 940}, {1010, 920}, {1050, 960}, {1052, 1376}, {850, 1384}}, MARBLE, 5);
        poly({{1010, 966}, {1050, 960}, {1052, 1376}, {1010, 1378}}, mix(MARBLE, SHADE, .7f), 3);
        poly({{850, 940}, {1010, 920}, {1050, 960}, {1010, 966}}, WHITE, 3);
        bend({868, 1040}, {930, 1110}, {900, 1220}, 2.5f, SHADE), bend({960, 1180}, {990, 1260}, {946, 1340}, 2.5f, SHADE);
    }
    if (plinth) {
        oval({650, 1446}, 200, 30, VIOLET, 0, .35f);
        box(500, 1350, 800, 1442, mix(WALL, CREAM, .55f), 5);
        box(482, 1328, 818, 1356, mix(WALL, CREAM, .7f), 5);
    }
}
static void wind() {
    if (WIND < .02f) return;
    for (int i = 0; i < 9; i++) {
        float x = std::fmod(hash(float(i), 91) * 1400 + T * 1500, 1600.f) - 250, y = 620 + hash(float(i), 92) * 760;
        bend({x - 150, y}, {x - 60, y - 26}, {x, y - 6}, 3.5f, WHITE, .75f * WIND);
    }
    for (int i = 0; i < 11; i++) {
        float x = std::fmod(hash(float(i), 93) * 1300 + T * (900 + 300 * hash(float(i), 94)), 1500.f) - 200;
        float y = 700 + hash(float(i), 95) * 700 + 50 * std::sin(T * 7 + i);
        oval({x, y}, 17, 8, i % 2 ? LEAF : rgb(0xd8a23a), 2, min(1.f, WIND * 1.5f), T * 9 + i);
    }
}
static float gust(float a, float b) { return smooth(a, a + .3f, T) * (1 - smooth(b - .25f, b, T)); }

static void cam(V c, float z) { CX = c.x, CY = c.y, Z = z; }
static const V WIDE{540, 1090};

// He chisels away between two works: hammer up and down, chips everywhere.
static Pose carving(float x, V at_) {
    Pose p = standing(x);
    float beat = std::fabs(std::sin(T * 14));
    p.lh = at_ + V{-70, 10}, p.tip = at_, p.tool = 2, p.rh = {x + 50 + 30 * beat, 1150 - 110 * beat}, p.swing = 1.5f - 1.6f * beat, p.er = 1, p.el = -1;
    p.head.x += 10, p.face = SQUINT, p.look = {1, .4f};
    return p;
}
static Pose proud(float x, float t0) {
    Pose p = standing(x);
    float up = at(t0, t0 + .25f);
    p.lh = mix(p.lh, V{x - 116, 1120}, up), p.rh = mix(p.rh, V{x + 130, 1108}, up), p.el = 1, p.er = -1;
    p.face = PROUD, p.head.y -= 8 * up, p.tilt = -.16f * up;
    return p;
}
/* One blind blow. He stoops beside the work with the chisel on the chalk cross `aim`; at `t0` the wind takes his coat,
   the chisel wanders to `slip` while he cannot see, the hammer falls at `t0 + 1.15`, and the coat drops at `t0 + 1.6`.
   `t0` may be later than the scene's cut, so that he is seen aiming first. */
static Pose blow(float x, V aim, V slip, float t0) {
    Pose p{{x - 30, 1300}, {x + 6, 1172}, {x + 36, 1092}, {0, 0}, {0, 0}, {x - 74, 1450}, {x + 16, 1450}};
    float drift = at(t0 + .4f, t0 + .95f), hit = t0 + 1.15f;
    V tip = mix(aim, slip, drift);
    V dir = tip - V{x + 40, 1140};
    dir = dir * (1 / max(1.f, len(dir)));
    p.lh = tip - dir * 74, p.tip = tip, p.tool = 2, p.el = 1;
    p.head = {x + 30, 1076};
    float lift = smooth(t0 + .5f, hit - .2f, T), fall = smooth(hit - .12f, hit, T);
    V back{x - 50, 1060}, strike = p.lh - dir * 52 - unit(std::atan2(dir.y, dir.x) - PI / 2) * 62;
    V ready = mix(V{x - 62, 1224}, back, lift);
    p.rh = mix(ready, strike, fall), p.er = fall > .5f ? 1.f : -1.f;
    p.swing = mix(mix(.5f, -.8f, lift), std::atan2(dir.y, dir.x) + 0, fall);
    p.flap = smooth(t0 + .1f, t0 + .4f, T) * (1 - smooth(t0 + 1.6f, t0 + 1.8f, T));
    p.face = T > t0 + 1.7f ? AGOG : T > hit ? PROUD : SQUINT;
    p.look = T > t0 + 1.7f ? (T < t0 + 2.05f ? V{.5f, 1} : V{1, -.5f}) : V{1, .2f};
    return p;
}
static void cross(V c, float a) {
    if (a <= 0) return;
    line(c + V{-20, -20}, c + V{-20, -20} + V{40, 40} * min(1.f, a * 2), 5.5f, 5.5f, CHALK);
    if (a > .5f) line(c + V{20, -20}, c + V{20, -20} + V{-40, 40} * (a - .5f) * 2, 5.5f, 5.5f, CHALK);
}
static float shake(float since) { return since > 0 ? std::sin(since * 60) * 12 * std::exp(-since * 9) : 0; }

static void film() {
    WIND = max(gust(-1, 1.0f), max(gust(6.4f, 8.25f), max(gust(11.95f, 13.8f), max(gust(15.0f, 16.0f), gust(19.5f, 21.0f)))));
    WIND = max(WIND, max(gust(2.35f, 3.55f), gust(24.6f, 29.5f)));
    if (T < 2.3f) {  // the arm falls past him; he pushes his coat down
        float since = T - .7f;
        cam(mix(V{545, 1040}, V{525, 1090}, at(0, 2.3f)) + V{shake(since), shake(since) * .6f}, mix(1.5f, 1.58f, at(0, 2.3f)));
        yard(true, true);
        giant(false);
        Pose p = standing(330);
        p.tool = 1, p.flap = 1 - at(.95f, 1.2f), p.swing = 1.2f;
        p.rh = {418, 1180};
        float push = at(.8f, 1.0f) * (1 - at(1.25f, 1.5f));
        p.lh = mix(p.lh, p.head + V{30 + 0 * T, -30 + 80 * at(.95f, 1.2f)}, push);
        if (T > 1.3f) p.face = AGOG, p.look = T < 1.75f ? V{.6f, 1} : V{1, -.8f}, p.tilt = T < 1.75f ? .2f : -.15f;
        man(p);
        if (T < .7f) {
            float k = clamp01((T + .18f) / .88f);
            marble(moved(ARM, {-150 * k, 560 * k * k}, 1.5f * k, {780, 780}));
            for (int i = 0; i < 4; i++) line({600.f + i * 45 - 100 * k, 660 + 520 * k * k - i * 8}, {620.f + i * 45 - 100 * k, 720 + 520 * k * k}, 4, 2, WHITE);
        } else {
            for (int i = 0; i < 3; i++) marble(moved({{-34, -18}, {10, -30}, {36, -4}, {22, 22}, {-24, 18}}, {430.f + i * 130 + i * 30 * at(.7f, 1), 1455 - 20.f * (i == 1)}, i * 1.9f, {0, 0}));
            dust({620, 1420}, since, 1.7f);
            chips({620, 1420}, since, 1.1f, 34);
        }
        wind();
    } else if (T < 3.6f) {  // a squint, a shrug
        cam({mix(360.f, 372.f, at(2.3f, 3.6f)), 1120}, mix(3.0f, 3.2f, at(2.3f, 3.6f)));
        yard(false, true);
        giant(false);
        Pose p = standing(330);
        float shrug = at(2.95f, 3.15f) * (1 - at(3.4f, 3.6f));
        p.face = T < 3.0f ? SQUINT : PROUD, p.look = T < 2.95f ? V{.3f, 1} : V{1, -.5f};
        p.chest.y -= 12 * shrug, p.head.y += 6 * shrug, p.tilt = .3f * (1 - at(2.85f, 2.95f)) + .18f * shrug;
        p.lh = mix(p.lh, V{204, 1188}, shrug), p.rh = mix(p.rh, V{488, 1184}, shrug), p.el = mix(1.f, .25f, shrug), p.er = mix(-1.f, -.25f, shrug);
        man(p);
    } else if (T < 6.0f) {  // the giant goes; a horse stands there
        cam(WIDE, mix(1.36f, 1.45f, at(3.6f, 6.0f)));
        yard(true, true);
        if (T < 4.4f) giant(false);
        else horse(0, 0);
        man(T < 4.7f ? carving(T < 4.4f ? 440.f : 430.f, {560, 1080}) : proud(350, 4.75f));
        for (int i = 0; i < 4; i++) chips({610.f + 40 * (i % 2), 960 + i * 70.f}, T - 3.7f - i * .24f, .9f, 18);
        dust({640, 1100}, T - 4.2f, 2.6f);
        dust({660, 960}, T - 4.3f, 2.0f);
    } else if (T < 9.0f) {  // blind blow one: meant for the neck, it takes the leg
        float since = T - 7.5f;
        V aim{722, 1034}, slip{712, 1160};
        cam(V{600, 1150} + V{shake(since), shake(since)}, mix(2.05f, 2.2f, at(6.0f, 9.0f)));
        yard(false, true);
        horse(at(7.55f, 7.95f), .07f * at(7.65f, 8.05f));
        cross(aim, at(6.0f, 6.3f));
        man(blow(486, aim, slip, 6.35f));
        burst(slip, since);
        chips(slip, since, .55f, 16);
        dust({850, 1420}, T - 7.9f);
        wind();
    } else if (T < 10.0f) {  // three legs
        cam(WIDE, 1.42f);
        yard(true, true);
        horse(1, .07f + .2f * at(9.2f, 9.7f));
        Pose p = standing(350);
        float shrug = at(9.45f, 9.65f);
        p.face = shrug > .5f ? PROUD : AGOG, p.chest.y -= 12 * shrug, p.tilt = .18f * shrug;
        p.lh = mix(p.lh, V{242, 1188}, shrug), p.rh = mix(p.rh, V{472, 1184}, shrug), p.el = mix(1.f, -1.f, shrug), p.er = mix(-1.f, 1.f, shrug), p.look = {1, .3f};
        man(p);
    } else if (T < 11.6f) {  // the dog
        cam(mix(V{600, 1180}, V{590, 1170}, at(10, 11.6f)), mix(1.75f, 1.9f, at(10, 11.6f)));
        yard(false, true);
        if (T < 10.45f) horse(1, .27f);
        else dog(0);
        if (T < 10.55f) man(carving(440, {600, 1150}));
        else {  // he scratches it behind the ear
            Pose p = standing(430);
            float k = at(10.55f, 10.85f);
            p.chest = mix(p.chest, V{486, 1180}, k), p.head = mix(p.head, V{540, 1110}, k), p.hip = mix(p.hip, V{424, 1300}, k);
            p.rh = mix(p.rh, V{690 + 9 * std::sin(T * 22), 1150}, k), p.pat = true, p.er = -1, p.face = PROUD, p.lf.x -= 24;
            man(p);
        }
        for (int i = 0; i < 3; i++) chips({620.f + 30 * i, 1060 + i * 80.f}, T - 10.05f - i * .14f, .8f, 16);
        dust({640, 1180}, T - 10.25f, 2.4f);
        dust({600, 1100}, T - 10.3f, 1.8f);
    } else if (T < 14.0f) {  // blind blow two: meant for the tail, it takes the head
        float since = T - 13.05f;
        V aim{548, 1222}, slip{694, 1212};
        cam(V{585, 1185} + V{shake(since), shake(since)}, mix(2.2f, 2.35f, at(11.6f, 14.0f)));
        yard(false, true);
        dog(at(13.1f, 13.55f));
        cross(aim, at(11.6f, 11.85f));
        Pose p = blow(400, aim, slip, 11.9f);
        man(p);
        burst(slip, since);
        chips(slip, since, .45f, 14);
        dust({800, 1330}, T - 13.5f, .8f);
        wind();
    } else if (T < 15.0f) {  // the mouse
        cam({470, 1140}, mix(2.6f, 2.8f, at(14, 15)));
        yard(false, true);
        Pose p = standing(400);
        p.rh = {566, 1172}, p.er = 1, p.face = PROUD, p.head = {436, 1080}, p.tilt = .2f, p.lh = {470, 1215}, p.el = 1;
        if (T < 14.35f) p.face = SQUINT, p.look = {1, .8f};
        man(p);
        mouse({580, 1140}, 1, 0);
        dust({590, 1160}, T - 14.0f, .5f);
        chips({560, 1150}, T - 14.0f, .4f, 16);
    } else if (T < 16.3f) {  // blind blow three, quickly: the ears and tail go
        float since = T - 15.7f;
        V at_{590, 1302};
        cam(V{530, 1180} + V{shake(since), shake(since)}, 2.5f);
        yard(false, true);
        Pose p = blow(390, at_ + V{-18, -28}, at_ + V{12, -34}, 14.8f);
        p.flap = smooth(15.05f, 15.3f, T) * (1 - smooth(16.0f, 16.2f, T));
        float fall = smooth(15.6f, 15.7f, T);
        p.rh = mix(V{380, 1080}, p.lh + V{-40, -52}, fall), p.swing = mix(-.6f, 1.0f, fall), p.face = SQUINT;
        man(p);
        mouse(at_, 1, max(0.f, since) * 1.6f);
        if (since > 0) button(at_ + V{0, -2}, 30);
        burst(at_ + V{0, -30}, since);
        chips(at_, since, .3f, 10);
        wind();
    } else if (T < 19.4f) {  // the button, the gap, a red thread
        cam({mix(372.f, 366.f, at(16.3f, 19.4f)), mix(1160.f, 1150.f, at(16.3f, 19.4f))}, mix(3.5f, 3.75f, at(16.3f, 19.4f)));
        yard(false, false);
        Pose p = standing(330);
        V gap{362, 1213};
        float bring = at(16.85f, 17.4f), sewn = at(18.55f, 18.6f);
        V held = mix(V{455, 1135}, gap, bring);
        p.sewn = sewn > .5f, p.el = 1, p.er = -1;
        p.lh = held + V{-26, 14};
        float pull = std::fabs(std::sin((T - 17.5f) * PI / .36f)) * (T > 17.5f && T < 18.55f);
        p.rh = T < 17.45f ? V{452, 1240} : mix(gap + V{22, 8}, gap + V{86, -40}, pull);
        p.head = {340 + 10 * at(16.3f, 16.6f), 1076}, p.tilt = T < 16.85f ? -.05f : .32f;
        p.look = T < 16.85f ? V{1, .5f} : V{.3f, 1};
        p.face = T < 16.85f ? SQUINT : T < 17.4f ? AGOG : T < 18.6f ? CALM : PROUD;
        if (T > 18.75f) p.lh = mix(held + V{-26, 14}, V{262, 1262}, at(18.75f, 19.1f)), p.rh = mix(p.rh, V{416, 1256}, at(18.75f, 19.1f)), p.tilt = -.05f;
        man(p);
        if (T < 18.55f) {
            button(held, 14);
            hand(p.lh, p.chest, SKIN, .6f);
        }
        if (T > 17.5f && T < 18.6f) {
            line(p.rh, p.rh + V{-18, -6}, 2, 1, mix(IRON, WHITE, .6f), 1);
            bend(held + V{3, 3}, mix(held, p.rh, .5f) + V{0, 26 * (1 - pull)}, p.rh, 1.6f, RED);
        }
    } else if (T < 21.0f) {  // the same wind, and this time the coat stays shut
        float away = at(20.3f, 20.7f);
        cam(mix(V{352, 1170}, V{410, 1130}, away), mix(3.3f, 2.3f, away));
        yard(true, false);
        Pose p = standing(330);
        p.sewn = true;
        float raise = at(20.35f, 20.6f);
        p.face = T < 20.0f ? SQUINT : T < 20.35f ? AGOG : PROUD;
        p.look = T < 20.0f ? V{-.6f, 0} : T < 20.35f ? V{.3f, 1} : V{1, -.2f};
        p.tilt = T > 20.0f && T < 20.35f ? .35f : -.05f;
        p.lh = {252, 1262}, p.rh = {440, 1256};
        p.rh = mix(p.rh, V{452, 1020}, raise), p.lh = mix(p.lh, V{262, 1150}, raise), p.tool = raise > .1f ? 1 : 0, p.swing = .7f, p.er = mix(-1.f, 1.f, raise);
        man(p);
        float glint = std::sin(PI * clamp01((T - 20.05f) / .4f));
        for (int i = 0; i < 4 && T < 20.45f; i++) {
            V d = unit(i * PI / 2 + PI / 4), c{362, 1213};
            line(c + d * 17, c + d * (17 + 22 * glint), 3.5f * glint, .5f, WHITE);
        }
        wind();
    } else if (T < 22.2f) {  // the block
        cam({mix(720.f, 760.f, at(21, 22.2f)), 1130}, 1.55f);
        yard(false, false);
        float k = at(21.1f, 22.0f);
        if (k < .55f) {
            poly({{850, 940}, {1010, 920}, {1050, 960}, {1052, 1376}, {850, 1384}}, MARBLE, 5);
            poly({{1010, 966}, {1050, 960}, {1052, 1376}, {1010, 1378}}, mix(MARBLE, SHADE, .7f), 3);
        } else marble({{880, 940}, {960, 930}, {1000, 1000}, {1040, 1120}, {1030, 1376}, {860, 1384}, {850, 1140}, {870, 1010}});
        Pose p = carving(690, {860, 1100});
        p.sewn = true;
        man(p);
        for (int i = 0; i < 6; i++) chips({940.f - 20 * (i % 3), 960 + i * 75.f}, T - 21.05f - i * .16f, 1.1f, 20);
        dust({950, 1080}, T - 21.7f, 2.1f);
        dust({940, 1290}, T - 21.85f, 1.9f);
    } else {  // the giant, in his coat, with one enormous button
        float out = at(22.6f, 23.6f), push = at(24.0f, 29.0f);
        cam(mix(mix(V{650, 815}, V{540, 700}, out), V{546, 708}, push), mix(mix(3.0f, .92f, out), .96f, push));
        yard(false, false);
        oval({650, 1398}, 240, 30, VIOLET, 0, .35f);
        colossus();
        dust({650, 800}, T - 22.2f, 1.4f);
        chips({650, 700}, T - 22.2f, .8f, 20);
        float go = at(24.7f, 26.0f), sit = at(26.1f, 26.6f);
        float x = mix(300.f, 548.f, go), step = go < 1 ? std::sin(go * PI * 5) : 0;
        Pose p = standing(x);
        p.lf.x += 38 * step, p.rf.x -= 38 * step;
        p.lf.y -= 30 * max(0.f, step), p.rf.y -= 30 * max(0.f, -step);
        p.sewn = true;
        float up = at(23.3f, 23.7f);
        p.tilt = -.34f * up, p.head.x -= 8 * up, p.look = {.8f, -1}, p.face = T < 26.6f ? CALM : PROUD;
        p.lh = mix(p.lh, V{x - 32, 1262}, up), p.rh = mix(p.rh, V{x + 40, 1262}, up), p.el = 1, p.er = -1;
        p.hip = mix(p.hip, V{566, 1352}, sit), p.chest = mix(p.chest, V{558, 1226}, sit), p.head = mix(p.head, V{552, 1142}, sit);
        p.lh = mix(p.lh, V{506, 1340}, sit), p.rh = mix(p.rh, V{626, 1336}, sit);
        p.lf = mix(p.lf, V{694, 1448}, sit), p.rf = mix(p.rf, V{728, 1444 - 24 * std::fabs(std::sin(T * 5))}, sit);
        if (sit > .5f) p.kl = p.kr = -1, p.tilt = -.12f, p.look = {.4f, -1};
        float pat = at(27.7f, 28.0f);
        p.rh = mix(p.rh, V{590, 1250 + 8 * std::sin(T * 14)}, pat);  // a hand on his own button
        man(p);
        float land_ = at(26.2f, 27.1f);  // a pigeon lets the wind drop it onto the button
        V b = mix(V{1150, 420}, V{662, 692}, land_) + V{0, -60 * std::sin(PI * land_)};
        float flaps = land_ < 1 ? std::sin(T * 26) : 0;
        oval(b, 34, 23, rgb(0x7d7f98), 3);
        oval(b + V{-24, -20}, 16, 15, rgb(0x6a6c88), 3);
        oval(b + V{-28, -23}, 3.5f, 3.5f, INK);
        line(b + V{-39, -19}, b + V{-55, -14}, 5, 1.5f, rgb(0xe8a23a), 2);
        line(b + V{30, -4}, b + V{58, 2}, 10, 4, rgb(0x55566e), 2);
        blob({b + V{-8, -8}, b + V{18, -12 - 46 * flaps}, b + V{40, -4 - 30 * flaps}, b + V{14, 8}}, rgb(0x9a9cb4), 3);
        for (float k : {-8.f, 8.f}) line(b + V{k, 20}, b + V{k, 32}, 3, 3, CHALK);
        wind();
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
