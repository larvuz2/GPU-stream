// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// The flat gouache painter's primitives: polygons with ink edges, ovals, limbs, hands, keys, and smooth blobs, taken
// from V144's painter.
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
