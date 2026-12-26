/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** One picture in linear light: the camera, the pixels and their depth, what is painted over them, and the lens at the end. */
#pragma once
#include <cstdio>
#include <functional>
#include "simd.h"

struct P3 { float x = 0, y = 0, z = 0; };
inline P3 operator+(P3 a, P3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline P3 operator-(P3 a, P3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline P3 operator*(P3 a, float b) { return {a.x * b, a.y * b, a.z * b}; }
inline float dot(P3 a, P3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline P3 cross(P3 a, P3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float len(P3 a) { return std::sqrt(dot(a, a)); }
inline P3 unit(P3 a) { return a * (1 / std::max(len(a), 1e-9f)); }
inline float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
inline P3 lerp(P3 a, P3 b, float t) { return a + (b - a) * t; }
/** 0 before `a`, 1 after `b`, and eased between. */
inline float ease(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * t * (t * (t * 6 - 15) + 10); }
inline float bell(float x) { return std::exp(-x * x); }
inline float rnd(int i, int k = 0) { uint32_t h = uint32_t(i) * 0x5f356495u ^ uint32_t(k + 7) * 0x6c8e9cf5u; h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 13; h *= 0x297a2d39u; h ^= h >> 16; return float(h & 0xffffff) / 16777216.f; }

struct Camera {
  P3 at, right{1, 0, 0}, up{0, 1, 0}, ahead{0, 0, -1};
  float zoom = 2;
  /** Looks at `to` from `from`; `roll` in radians. */
  static Camera look(P3 from, P3 to, float zoom, float roll = 0) {
    Camera c;
    c.at = from; c.zoom = zoom;
    c.ahead = unit(to - from);
    P3 r = unit(cross(c.ahead, {0, 1, 0})), u = cross(r, c.ahead);
    c.right = r * std::cos(roll) + u * std::sin(roll);
    c.up = u * std::cos(roll) - r * std::sin(roll);
    return c;
  }
};

struct Canvas {
  int w, h;
  std::vector<float> r, g, b, z;
  Camera cam;
  bool under = false;                                 // what is painted now shines from under the skin, so brows and lashes stay dark in front of it
  float half;
  Canvas(int w_, int h_) : w(w_), h(h_), r(w_ * h_), g(w_ * h_), b(w_ * h_), z(w_ * h_), half(w_ * .5f) {}

  /** Pixel place of a point: x and y in pixels, z the distance along the ray; false behind the lens. */
  bool project(P3 p, P3& s) const {
    P3 q = p - cam.at;
    float a = dot(q, cam.ahead);
    if (a < .03f) return false;
    s = {half + dot(q, cam.right) / a * cam.zoom * half, h * .5f - dot(q, cam.up) / a * cam.zoom * half, len(q)};
    return true;
  }
  /** Pixels that one unit covers at the distance of `p`. */
  float scaleAt(P3 p) const { return cam.zoom * half / std::max(.03f, dot(p - cam.at, cam.ahead)); }

  /** Shades every pixel with `shader(o, d, sx, sy, px, color, far)`, then the edges again with three more rays each. */
  template <class S> void shade(const S& shader) {
    const V3 o{cam.at.x, cam.at.y, cam.at.z};
    auto shoot = [&](F px, F py, V3& c, F& f) {
      F sx = (px - F(half)) / F(half), sy = (F(h * .5f) - py) / F(half);
      F u = sx / F(cam.zoom), v = sy / F(cam.zoom);
      V3 d = norm(V3{F(cam.ahead.x) + F(cam.right.x) * u + F(cam.up.x) * v, F(cam.ahead.y) + F(cam.right.y) * u + F(cam.up.y) * v, F(cam.ahead.z) + F(cam.right.z) * u + F(cam.up.z) * v});
      shader(o, d, sx, sy, F(1.f / (half * cam.zoom)), c, f);
    };
    const F steps(_mm512_setr_ps(0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3)), rows(_mm512_setr_ps(0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3));
#pragma omp parallel for schedule(dynamic, 2)
    for (int by = 0; by < h / 4; ++by)
      for (int bx = 0; bx < w / 4; ++bx) {
        V3 c; F f;
        shoot(F(bx * 4 + .5f) + steps, F(by * 4 + .5f) + rows, c, f);
        float cr[16], cg[16], cb[16], cf[16];
        _mm512_storeu_ps(cr, c.x.v); _mm512_storeu_ps(cg, c.y.v); _mm512_storeu_ps(cb, c.z.v); _mm512_storeu_ps(cf, f.v);
        for (int i = 0; i < 16; ++i) { int at = (by * 4 + i / 4) * w + bx * 4 + i % 4; r[at] = cr[i]; g[at] = cg[i]; b[at] = cb[i]; z[at] = cf[i]; }
      }
    std::vector<int> edge;
    auto tone = [&](int i) { float l = r[i] * .4f + g[i] * .5f + b[i] * .1f; return l / (l + .25f); };
    for (int y = 1; y < h - 1; ++y)
      for (int x = 1; x < w - 1; ++x) {
        int i = y * w + x;
        float m = tone(i), e = std::max({std::abs(m - tone(i + 1)), std::abs(m - tone(i + w)), std::abs(m - tone(i - 1)), std::abs(m - tone(i - w))});
        if (e > .045f) edge.push_back(i);
      }
    const float jx[3] = {-.33f, .36f, .05f}, jy[3] = {-.12f, -.30f, .37f};
#pragma omp parallel for schedule(dynamic, 8)
    for (int k = 0; k < int(edge.size() + 15) / 16; ++k) {
      float ax[16], ay[16];
      for (int i = 0; i < 16; ++i) { int at = edge[std::min<size_t>(k * 16 + i, edge.size() - 1)]; ax[i] = at % w + .5f; ay[i] = at / w + .5f; }
      V3 sum{0.f};
      for (int j = 0; j < 3; ++j) { V3 c; F f; shoot(F(_mm512_loadu_ps(ax)) + F(jx[j]), F(_mm512_loadu_ps(ay)) + F(jy[j]), c, f); sum += V3{c.x / (F(1.f) + c.x), c.y / (F(1.f) + c.y), c.z / (F(1.f) + c.z)}; }
      float cr[16], cg[16], cb[16];
      _mm512_storeu_ps(cr, sum.x.v); _mm512_storeu_ps(cg, sum.y.v); _mm512_storeu_ps(cb, sum.z.v);
      auto join = [](float a, float s) { float m = std::min(.985f, (a / (1 + a) + s) * .25f); return m / (1 - m); };
      for (int i = 0; i < 16 && k * 16 + i < int(edge.size()); ++i) { int at = edge[k * 16 + i]; r[at] = join(r[at], cr[i]); g[at] = join(g[at], cg[i]); b[at] = join(b[at], cb[i]); }
    }
  }

  /** Lays a color over a pixel; `add` above 0 makes it glow through instead of cover. */
  void put(int x, int y, P3 c, float a, float add) {
    int i = y * w + x;
    float keep = 1 - a * (1 - add);
    r[i] = r[i] * keep + c.x * a; g[i] = g[i] * keep + c.y * a; b[i] = b[i] * keep + c.z * a;
  }
  /** How much of something at distance `d` is in front of what is at the pixel, soft over `s`. */
  float ahead(int x, int y, float d, float s) const { return clamp01((z[y * w + x] - d) / s + .5f); }

  /** Paints a square of side 2`rad` around a point: `paint(u, v, color, alpha, add)` with u to the right, v up, both -1 to 1. */
  template <class S> void sprite(P3 p, float rad, float turn, float soft, const S& paint) {
    P3 s;
    if (!project(p, s)) return;
    float pr = rad * scaleAt(p);
    disc(s.x, s.y, pr, s.z, turn, soft, paint);
  }
  template <class S> void disc(float cx, float cy, float pr, float depth, float turn, float soft, const S& paint) {
    if (pr < .3f || pr > 6000) return;
    float reach = pr * 1.42f, co = std::cos(turn), si = std::sin(turn);
    int x0 = std::max(0, int(cx - reach)), x1 = std::min(w - 1, int(cx + reach) + 1), y0 = std::max(0, int(cy - reach)), y1 = std::min(h - 1, int(cy + reach) + 1);
    if (x0 > x1 || y0 > y1) return;
#pragma omp parallel for schedule(static) if ((x1 - x0) * (y1 - y0) > 40000)
    for (int y = y0; y <= y1; ++y)
      for (int x = x0; x <= x1; ++x) {
        float a = (x + .5f - cx) / pr, b_ = -(y + .5f - cy) / pr, u = a * co + b_ * si, v = b_ * co - a * si;
        if (std::abs(u) > 1 || std::abs(v) > 1) continue;
        P3 c; float al = 0, add = 0;
        paint(u, v, 1 / pr, c, al, add);
        if (al <= 0) continue;
        if (soft > 0) al *= ahead(x, y, depth, soft);
        if (al > 0) put(x, y, c, al, add);
      }
  }

  struct Knot { P3 p, side; float u, a; };
  /**
   * A band through `knots`, `side` being half its width: `paint(u, v, color, alpha, add)` runs along u and across v from -1 to 1.
   * Coverage is gathered first and laid down once, so a fold never shows its triangles.
   */
  template <class S> void band(const std::vector<Knot>& knots, float soft, const S& paint) {
    struct At { P3 l, r; float u, a; bool ok; };
    std::vector<At> q;
    for (auto& k : knots) {
      At a; a.u = k.u; a.a = k.a;
      a.ok = project(k.p - k.side, a.l) & project(k.p + k.side, a.r);
      float dx = a.r.x - a.l.x, dy = a.r.y - a.l.y, l = std::hypot(dx, dy);
      if (l < 1.6f && l > 1e-4f) { float m = (1.6f - l) * .5f / l; a.l.x -= dx * m; a.l.y -= dy * m; a.r.x += dx * m; a.r.y += dy * m; a.a *= l / 1.6f; }
      if (l > w * 1.6f) a.ok = false;
      q.push_back(a);
    }
    for (size_t i = 0; i + 1 < q.size(); ++i) {
      const At &a = q[i], &b_ = q[i + 1];
      if (!a.ok || !b_.ok || (a.a <= 0 && b_.a <= 0)) continue;
      float minx = std::min({a.l.x, a.r.x, b_.l.x, b_.r.x}), maxx = std::max({a.l.x, a.r.x, b_.l.x, b_.r.x}), miny = std::min({a.l.y, a.r.y, b_.l.y, b_.r.y}), maxy = std::max({a.l.y, a.r.y, b_.l.y, b_.r.y});
      int x0 = std::max(0, int(minx)), x1 = std::min(w - 1, int(maxx) + 1), y0 = std::max(0, int(miny)), y1 = std::min(h - 1, int(maxy) + 1);
      tri(a.l, a.r, b_.l, a, a, b_, -1, 1, -1, x0, x1, y0, y1, soft, paint);
      tri(b_.r, b_.l, a.r, b_, b_, a, 1, -1, 1, x0, x1, y0, y1, soft, paint);
    }
  }
  template <class S, class A> void tri(P3 a, P3 b_, P3 c, const A& ka, const A& kb, const A& kc, float va, float vb, float vc, int x0, int x1, int y0, int y1, float soft, const S& paint) {
    float area = (b_.x - a.x) * (c.y - a.y) - (b_.y - a.y) * (c.x - a.x);
    if (std::abs(area) < 1e-3f) return;
    float inv = 1 / area;
    auto own = [&](P3 p, P3 q) { float s = area > 0 ? 1.f : -1.f; float dy = (q.y - p.y) * s, dx = (q.x - p.x) * s; return dy > 0 || (dy == 0 && dx < 0); };
    bool ea = own(b_, c), eb = own(c, a), ec = own(a, b_);
    for (int y = y0; y <= y1; ++y)
      for (int x = x0; x <= x1; ++x) {
        float px = x + .5f, py = y + .5f;
        float wa = ((b_.x - px) * (c.y - py) - (b_.y - py) * (c.x - px)) * inv, wb = ((c.x - px) * (a.y - py) - (c.y - py) * (a.x - px)) * inv, wc = 1 - wa - wb;
        if (wa < 0 || wb < 0 || wc < 0 || (wa == 0 && !ea) || (wb == 0 && !eb) || (wc == 0 && !ec)) continue;
        float u = wa * ka.u + wb * kb.u + wc * kc.u, v = wa * va + wb * vb + wc * vc, al0 = wa * ka.a + wb * kb.a + wc * kc.a;
        P3 col; float al = 0, add = 0;
        paint(u, v, col, al, add);
        al = std::min(.96f, al * al0) * ahead(x, y, wa * a.z + wb * b_.z + wc * c.z, soft);
        if (under) { int i = y * w + x; al *= ease(.035f, .13f, r[i] * .4f + g[i] * .5f + b[i] * .1f); }
        if (al > 0) put(x, y, col, al, add);
      }
  }

  /** Bloom, vignette, one tone curve, and a breath of grain, written as 8-bit color. */
  void develop(std::vector<uint8_t>& out, float exposure, float gleam, int seed) {
    const int k = 4, bw = w / k, bh = h / k;
    std::vector<float> s(bw * bh * 3), t(bw * bh * 3);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y)
      for (int x = 0; x < bw; ++x) {
        float c[3] = {0, 0, 0};
        for (int j = 0; j < k; ++j) for (int i = 0; i < k; ++i) { int at = (y * k + j) * w + x * k + i; c[0] += std::min(r[at], 6.f); c[1] += std::min(g[at], 6.f); c[2] += std::min(b[at], 6.f); }
        float l = (c[0] * .4f + c[1] * .5f + c[2] * .1f) / (k * k), m = std::max(0.f, l - .55f) / std::max(l, 1e-4f) / (k * k);
        for (int q = 0; q < 3; ++q) s[(y * bw + x) * 3 + q] = c[q] * m;
      }
    std::vector<float> sum(bw * bh * 3, 0.f);
    for (int pass = 0; pass < 3; ++pass) {
      int rad = std::max(1, int((pass == 0 ? .008f : pass == 1 ? .025f : .07f) * bw));
      for (int rep = 0; rep < 2; ++rep) { blur(s, t, bw, bh, rad); }
      float g_ = pass == 0 ? .40f : pass == 1 ? .34f : .30f;
      for (size_t i = 0; i < sum.size(); ++i) sum[i] += s[i] * g_;
    }
    out.resize(w * h * 3);
#pragma omp parallel for
    for (int y = 0; y < h; ++y)
      for (int x = 0; x < w; ++x) {
        int i = y * w + x;
        float fx = std::clamp((x + .5f) / k - .5f, 0.f, bw - 1.001f), fy = std::clamp((y + .5f) / k - .5f, 0.f, bh - 1.001f);
        int ix = int(fx), iy = int(fy); fx -= ix; fy -= iy;
        float dx = (x - half) / half, dy = (y - h * .5f) / (h * .5f), vig = 1 - .30f * std::pow(clamp01((dx * dx + dy * dy) * .5f), 1.3f);
        float c[3] = {r[i], g[i], b[i]};
        for (int q = 0; q < 3; ++q) {
          auto S = [&](int a, int b_) { return sum[((iy + b_) * bw + ix + a) * 3 + q]; };
          float bl = lerp(lerp(S(0, 0), S(1, 0), fx), lerp(S(0, 1), S(1, 1), fx), fy);
          c[q] = (c[q] + bl * gleam) * vig * exposure;
        }
        // light that overflows one channel spills into the others, so a hot red turns to gold and not to flat red
        float over = std::max(0.f, c[0] - 1.f) * .12f + std::max(0.f, c[1] - 1.f) * .06f;
        c[1] += over; c[2] += over * .7f;
        float gr = (rnd(i, seed) - .5f) * .012f;
        for (int q = 0; q < 3; ++q) {
          float v = c[q];
          v = v * (2.51f * v + .03f) / (v * (2.43f * v + .59f) + .14f);
          v = std::pow(clamp01(v), 1 / 2.2f) + gr;
          out[i * 3 + q] = uint8_t(clamp01(v) * 255 + .5f);
        }
      }
  }
  static void blur(std::vector<float>& s, std::vector<float>& t, int bw, int bh, int rad) {
    float n = 1.f / (2 * rad + 1);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y)
      for (int q = 0; q < 3; ++q) {
        float acc = 0;
        for (int x = -rad; x <= rad; ++x) acc += s[(y * bw + std::clamp(x, 0, bw - 1)) * 3 + q];
        for (int x = 0; x < bw; ++x) { t[(y * bw + x) * 3 + q] = acc * n; acc += s[(y * bw + std::min(x + rad + 1, bw - 1)) * 3 + q] - s[(y * bw + std::max(x - rad, 0)) * 3 + q]; }
      }
#pragma omp parallel for
    for (int x = 0; x < bw; ++x)
      for (int q = 0; q < 3; ++q) {
        float acc = 0;
        for (int y = -rad; y <= rad; ++y) acc += t[(std::clamp(y, 0, bh - 1) * bw + x) * 3 + q];
        for (int y = 0; y < bh; ++y) { s[(y * bw + x) * 3 + q] = acc * n; acc += t[(std::min(y + rad + 1, bh - 1) * bw + x) * 3 + q] - t[(std::max(y - rad, 0) * bw + x) * 3 + q]; }
      }
  }
};
