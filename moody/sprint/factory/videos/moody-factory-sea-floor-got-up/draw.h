/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Sheets of linear light, a brush that fills implicit shapes on them, outlines, points, stamps, and the finish with its bloom. */
#pragma once
#include <functional>
#include "simd.h"

struct P2 { float x = 0, y = 0; };
inline P2 operator+(P2 a, P2 b) { return {a.x + b.x, a.y + b.y}; }
inline P2 operator-(P2 a, P2 b) { return {a.x - b.x, a.y - b.y}; }
inline P2 operator*(P2 a, float k) { return {a.x * k, a.y * k}; }
inline float len(P2 a) { return std::sqrt(a.x * a.x + a.y * a.y); }
struct P3 { float x = 0, y = 0, z = 0; };
inline P3 operator+(P3 a, P3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline P3 operator*(P3 a, float b) { return {a.x * b, a.y * b, a.z * b}; }
inline P3 operator*(P3 a, P3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
inline P2 lerp(P2 a, P2 b, float t) { return a + (b - a) * t; }
inline P3 lerp(P3 a, P3 b, float t) { return a * (1 - t) + b * t; }
/** 0 before `a`, 1 after `b`, and eased between. */
inline float ease(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * t * (t * (t * 6 - 15) + 10); }
/** Like `ease`, but quick at first and slow at the end. */
inline float settle(float a, float b, float x) { float t = 1 - clamp01((x - a) / (b - a)); return 1 - t * t * t; }
inline float bump(float x) { return std::exp(-x * x); }
/** A number from 0 to 1 that belongs to `i` and `k`. */
inline float rnd(int i, int k = 0) {
  uint32_t h = uint32_t(i) * 0x5f356495u ^ uint32_t(k + 7) * 0x6c8e9cf5u;
  h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 13; h *= 0x297a2d39u; h ^= h >> 16;
  return float(h & 0xffffff) / 16777216.f;
}
/** A web color in linear light. */
inline P3 hex(uint32_t c) {
  auto l = [](uint32_t v) { float s = float(v & 255) / 255; return s < .04045f ? s / 12.92f : std::pow((s + .055f) / 1.055f, 2.4f); };
  return {l(c >> 16), l(c >> 8), l(c)};
}
inline V3 wide(P3 c) { return {F(c.x), F(c.y), F(c.z)}; }

inline F hash2(__m512i x, __m512i y, int k) { return hash3(x, y, _mm512_set1_epi32(k)); }
/** Smooth value noise in a plane, 0 to 1; `k` picks another sheet of it. */
inline F noise2(F x, F y, int k = 0) {
  F ix = vfloor(x), iy = vfloor(y), fx = x - ix, fy = y - iy;
  fx = fx * fx * (F(3.f) - F(2.f) * fx); fy = fy * fy * (F(3.f) - F(2.f) * fy);
  __m512i a = _mm512_cvtps_epi32(ix.v), b = _mm512_cvtps_epi32(iy.v), one = _mm512_set1_epi32(1), a1 = _mm512_add_epi32(a, one), b1 = _mm512_add_epi32(b, one);
  return mix(mix(hash2(a, b, k), hash2(a1, b, k), fx), mix(hash2(a, b1, k), hash2(a1, b1, k), fx), fy);
}
/** Three octaves of `noise2`, 0 to 1. */
inline F fbm2(F x, F y, int k = 0) {
  return noise2(x, y, k) * F(.55f) + noise2(x * F(2.1f) + F(3.7f), y * F(2.1f) - F(1.9f), k + 1) * F(.28f) + noise2(x * F(4.3f) - F(5.1f), y * F(4.3f) + F(8.2f), k + 2) * F(.17f);
}
/** `fbm2` for one place. */
inline float fbm1(float x, float y, int k = 0) { return _mm512_cvtss_f32(fbm2(F(x), F(y), k).v); }
/** A smooth walk between -1 and 1. */
inline float drift(float t, int k) { return std::sin(t * 1.1f + k * 1.7f) * .55f + std::sin(t * 1.83f + k * 2.9f) * .3f + std::sin(t * 2.71f + k * 4.1f) * .15f; }

/** A sheet in linear light with its own coverage, rows padded to whole vectors. */
struct Sheet {
  int w, h, stride;
  float S;
  std::vector<float> r, g, b, a;
  /** `width` by `height` design units at `scale` pixels each. */
  Sheet(float width, float height, float scale) : w(int(width * scale + .5f)), h(int(height * scale + .5f)), stride((w + 31) / 16 * 16), S(scale), r(size_t(stride) * h), g(r.size()), b(r.size()), a(r.size()) {}
  /** The same picture at half the size. */
  Sheet half() const {
    Sheet o(w / S, h / S, S / 2);
    const std::vector<float>* from[4] = {&r, &g, &b, &a}; std::vector<float>* to[4] = {&o.r, &o.g, &o.b, &o.a};
    for (int y = 0; y < o.h; ++y) for (int x = 0; x < o.w; ++x) for (int j = 0; j < 4; ++j) {
      const float* p = from[j]->data() + size_t(std::min(2 * y, h - 2)) * stride + std::min(2 * x, w - 2);
      (*to[j])[size_t(y) * o.stride + x] = (p[0] + p[1] + p[stride] + p[stride + 1]) * .25f;
    }
    return o;
  }
};
inline F lanes() { return F(_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f)); }

/** Paints on the rows of a sheet from `top` to `bottom`; `k` is a pixel in design units. */
struct Brush {
  Sheet& s;
  int top, bottom;
  float k;
  Brush(Sheet& sheet, int from, int to) : s(sheet), top(from), bottom(to), k(1 / sheet.S) {}

  /** Runs `shader(x, y, color, cover)` over a box; `glow` adds light where 1 and covers where 0. */
  template <class T> void fill(float x0, float y0, float x1, float y1, const T& shader, float glow = 0) const {
    int left = std::max(0, int(x0 / k) - 1) / 16 * 16, right = std::min(s.w, int(x1 / k) + 2);
    int from = std::max(top, int(y0 / k) - 1), to = std::min(bottom, int(y1 / k) + 2);
    if (left >= right || from >= to || x1 < 0 || y1 < 0) return;
    const F lane = lanes(), hold(1 - glow);
    for (int y = from; y < to; ++y)
      for (int x = left; x < right; x += 16) {
        size_t at = size_t(y) * s.stride + x;
        V3 c(0.f); F a(0.f);
        shader((F(float(x)) + lane) * F(k), F((float(y) + .5f) * k), c, a);
        F keep = F(1.f) - a * hold;
        auto lay = [&](std::vector<float>& p, F v) { _mm512_storeu_ps(&p[at], (F(_mm512_loadu_ps(&p[at])) * keep + v * a).v); };
        lay(s.r, c.x); lay(s.g, c.y); lay(s.b, c.z); lay(s.a, hold);
      }
  }
  template <class T> void all(const T& shader, float glow = 0) const { fill(0, 0, s.w * k, s.h * k, shader, glow); }
  bool sees(float x0, float y0, float x1, float y1) const { return x1 > 0 && x0 < s.w * k && y1 > top * k && y0 < bottom * k; }

  /** A soft round light. */
  void light(float x, float y, float radius, P3 c, float a) const {
    if (a <= 0 || !sees(x - radius * 2.4f, y - radius * 2.4f, x + radius * 2.4f, y + radius * 2.4f)) return;
    fill(x - radius * 2.4f, y - radius * 2.4f, x + radius * 2.4f, y + radius * 2.4f, [&](F px, F py, V3& col, F& al) {
      F d = (sq(px - F(x)) + sq(py - F(y))) * F(1 / (radius * radius));
      col = wide(c); al = vmax(vexp(-d) - F(.0035f), 0.f) * F(a);
    }, 1);
  }
  /** A small round point, `a` of cover; `glow` as in `fill`. Cheap enough for a hundred thousand. */
  void point(float x, float y, float radius, P3 c, float a, float glow = 0) const {
    float px = x * s.S - .5f, py = y * s.S - .5f, r = radius * s.S;
    if (r < .55f) { a *= r * r / .3025f; r = .55f; }
    int x0 = std::max(0, int(std::ceil(px - r - .5f))), x1 = std::min(s.w - 1, int(px + r + .5f)), y0 = std::max(top, int(std::ceil(py - r - .5f))), y1 = std::min(bottom - 1, int(py + r + .5f));
    for (int j = y0; j <= y1; ++j) for (int i = x0; i <= x1; ++i) {
      float d = std::sqrt((i - px) * (i - px) + (j - py) * (j - py)), v = a * clamp01(r + .5f - d), keep = 1 - v * (1 - glow);
      size_t at = size_t(j) * s.stride + i;
      s.r[at] = s.r[at] * keep + c.x * v; s.g[at] = s.g[at] * keep + c.y * v; s.b[at] = s.b[at] * keep + c.z * v;
    }
  }
  /** A round out-of-focus light: flat inside, a little brighter at its rim. */
  void disk(float x, float y, float radius, P3 c, float a, float soft = .25f) const {
    if (a <= 0 || !sees(x - radius * 1.3f, y - radius * 1.3f, x + radius * 1.3f, y + radius * 1.3f)) return;
    fill(x - radius * 1.3f, y - radius * 1.3f, x + radius * 1.3f, y + radius * 1.3f, [&](F px, F py, V3& col, F& al) {
      F d = vsqrt(sq(px - F(x)) + sq(py - F(y))) * F(1 / radius);
      col = wide(c); al = (F(1.f) - smooth(F(1 - soft), F(1 + soft), d)) * (F(.6f) + F(.4f) * d * d) * F(a);
    }, 1);
  }
};

/** Runs `paint(brush)` over all rows of a sheet, band by band, on every thread. */
template <class T> void bands(Sheet& s, const T& paint, int count = 24) {
#pragma omp parallel for schedule(dynamic, 1)
  for (int i = 0; i < count; ++i) paint(Brush(s, s.h * i / count, s.h * (i + 1) / count));
}

/** The color, already multiplied by its cover, and the cover of a sheet at a place in its own units; nothing outside. */
inline void sample(const Sheet& s, F x, F y, V3& c, F& a) {
  x = x * F(s.S) - F(.5f); y = y * F(s.S) - F(.5f);
  M in = (x > F(0.f)) & (y > F(0.f)) & (x < F(float(s.w - 2))) & (y < F(float(s.h - 2)));
  x = clampf(x, 0.f, float(s.w - 2)); y = clampf(y, 0.f, float(s.h - 2));
  F ix = vfloor(x), iy = vfloor(y), fx = x - ix, fy = y - iy;
  __m512i at = _mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_mullo_epi32(_mm512_cvtps_epi32(iy.v), _mm512_set1_epi32(s.stride)));
  __m512i to = _mm512_add_epi32(at, _mm512_set1_epi32(s.stride)), one = _mm512_set1_epi32(1);
  auto read = [&](const std::vector<float>& p) {
    F q = mix(mix(F(_mm512_i32gather_ps(at, p.data(), 4)), F(_mm512_i32gather_ps(_mm512_add_epi32(at, one), p.data(), 4)), fx),
              mix(F(_mm512_i32gather_ps(to, p.data(), 4)), F(_mm512_i32gather_ps(_mm512_add_epi32(to, one), p.data(), 4)), fx), fy);
    return sel(in, q, F(0.f));
  };
  c = {read(s.r), read(s.g), read(s.b)}; a = read(s.a);
}

/** A closed outline: smooth through its knots, or straight between them where `step` is 0. */
struct Outline {
  std::vector<P2> p;
  float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
  explicit Outline(const std::vector<P2>& knots, int step = 6) {
    int n = int(knots.size());
    if (!step) p = knots;
    else for (int i = 0; i < n; ++i) {
      P2 a = knots[(i + n - 1) % n], b = knots[i], c = knots[(i + 1) % n], d = knots[(i + 2) % n];
      for (int j = 0; j < step; ++j) {
        float t = float(j) / step, t2 = t * t, t3 = t2 * t;
        p.push_back((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t2 + (b * 3 - a - c * 3 + d) * t3) * .5f);
      }
    }
    for (P2 q : p) { x0 = std::min(x0, q.x); x1 = std::max(x1, q.x); y0 = std::min(y0, q.y); y1 = std::max(y1, q.y); }
  }
  /** The signed distance: below 0 inside. */
  F at(F x, F y) const {
    F d(1e12f); M in = 0;
    for (size_t i = 0, j = p.size() - 1; i < p.size(); j = i++) {
      float ex = p[j].x - p[i].x, ey = p[j].y - p[i].y;
      F wx = x - F(p[i].x), wy = y - F(p[i].y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / std::max(ex * ex + ey * ey, 1e-6f)));
      d = vmin(d, sq(wx - F(ex) * h) + sq(wy - F(ey) * h));
      M a = M(~(y < F(p[i].y))), b = y < F(p[j].y), c = F(ex) * wy > F(ey) * wx;
      in ^= (M(a & b & c)) | (M(~a & ~b & ~c));
    }
    d = vsqrt(d);
    return sel(in, -d, d);
  }
};
/** Distance to a line through points whose half width runs from `w0` to `w1`; `u` is how far along, 0 to 1. */
inline F strand(const std::vector<P2>& p, F x, F y, float w0, float w1, F* along = nullptr) {
  F d(1e9f), s(0.f); int n = int(p.size()) - 1;
  for (int i = 0; i < n; ++i) {
    float ex = p[i + 1].x - p[i].x, ey = p[i + 1].y - p[i].y;
    F wx = x - F(p[i].x), wy = y - F(p[i].y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / std::max(ex * ex + ey * ey, 1e-6f)));
    F u = (F(float(i)) + h) * F(1.f / n), q = vsqrt(sq(wx - F(ex) * h) + sq(wy - F(ey) * h)) - mix(F(w0), F(w1), u);
    M m = q < d; d = sel(m, q, d); s = sel(m, u, s);
  }
  if (along) *along = s;
  return d;
}
inline F inside(F d, float soft) { return F(1.f) - smooth(F(-soft), F(soft), d); }

/** Blurs one plane three times with a box `r` pixels to each side, which is close to a Gaussian. */
inline void blur(std::vector<float>& p, int w, int h, int r) {
  std::vector<float> q(p.size());
  float k = 1.f / (2 * r + 1);
  for (int pass = 0; pass < 3; ++pass) {
#pragma omp parallel for schedule(static)
    for (int y = 0; y < h; ++y) {
      const float* a = &p[size_t(y) * w]; float* b = &q[size_t(y) * w]; float sum = 0;
      for (int i = -r; i <= r; ++i) sum += a[std::clamp(i, 0, w - 1)];
      for (int x = 0; x < w; ++x) { b[x] = sum * k; sum += a[std::min(x + r + 1, w - 1)] - a[std::max(x - r, 0)]; }
    }
#pragma omp parallel for schedule(static)
    for (int x = 0; x < w; ++x) {
      float sum = 0;
      for (int i = -r; i <= r; ++i) sum += q[size_t(std::clamp(i, 0, h - 1)) * w + x];
      for (int y = 0; y < h; ++y) { p[size_t(y) * w + x] = sum * k; sum += q[size_t(std::min(y + r + 1, h - 1)) * w + x] - q[size_t(std::max(y - r, 0)) * w + x]; }
    }
  }
}

/** Light that spreads around what is bright, one tone curve, a little grain, and the bytes of the picture. */
inline void finish(const Sheet& s, std::vector<unsigned char>& out, int frame, float bloom, float exposure) {
  const int D = std::max(1, int(6 * s.S + .5f)), w = s.w / D, h = s.h / D;
  std::vector<float> near[3], far[3];
  const std::vector<float>* from[3] = {&s.r, &s.g, &s.b};
  for (int j = 0; j < 3; ++j) {
    near[j].resize(size_t(w) * h);
#pragma omp parallel for schedule(static)
    for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) {
      float sum = 0;
      for (int v = 0; v < D; ++v) for (int u = 0; u < D; ++u) sum += std::min((*from[j])[size_t(y * D + v) * s.stride + x * D + u], 6.f);
      near[j][size_t(y) * w + x] = sum / (D * D);
    }
    far[j] = near[j];
    blur(near[j], w, h, 2); blur(far[j], w, h, 10);
  }
  out.resize(size_t(s.w) * s.h * 3);
#pragma omp parallel for schedule(dynamic, 16)
  for (int y = 0; y < s.h; ++y) {
    alignas(64) float v[3][16];
    float fy = std::clamp((y + .5f) / D - .5f, 0.f, h - 1.001f); int iy = int(fy); fy -= iy;
    for (int x = 0; x < s.w; x += 16) {
      size_t at = size_t(y) * s.stride + x;
      F X = (F(float(x)) + lanes());
      F bx = clampf(X * F(1.f / D) - F(.5f), 0.f, float(w) - 1.001f), ix = vfloor(bx), fx = bx - ix;
      __m512i a = _mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_set1_epi32(iy * w)), one = _mm512_set1_epi32(1), b = _mm512_add_epi32(a, _mm512_set1_epi32(w));
      auto read = [&](const std::vector<float>& p) {
        return mix(mix(F(_mm512_i32gather_ps(a, p.data(), 4)), F(_mm512_i32gather_ps(_mm512_add_epi32(a, one), p.data(), 4)), fx),
                   mix(F(_mm512_i32gather_ps(b, p.data(), 4)), F(_mm512_i32gather_ps(_mm512_add_epi32(b, one), p.data(), 4)), fx), F(fy));
      };
      F cx = (X * F(1 / s.S) - F(540.f)) * F(1 / 540.f), cy(((y + .5f) / s.S - 960) / 960);
      F shade = (F(1.f) - smooth(F(.6f), F(2.3f), cx * cx + cy * cy) * F(.42f)) * F(exposure);
      F grain = (hash3(_mm512_cvtps_epi32(X.v), _mm512_set1_epi32(y), _mm512_set1_epi32(frame)) + hash3(_mm512_cvtps_epi32(X.v), _mm512_set1_epi32(y), _mm512_set1_epi32(frame + 5000)) - F(1.f)) * F(.016f);
      for (int j = 0; j < 3; ++j) {
        F c = vmax((F(_mm512_loadu_ps(&(*from[j])[at])) + read(near[j]) * F(bloom) + read(far[j]) * F(bloom * .55f)) * shade, 0.f);
        c = c * (F(2.51f) * c + F(.10f)) / (c * (F(2.43f) * c + F(.59f)) + F(.14f));
        F root = vsqrt(c), g = F(.662002687f) * root + F(.684122060f) * vsqrt(root) - F(.323583601f) * vsqrt(vsqrt(root)) - F(.0225411470f) * c;
        g = sel(c < F(.0031308f), c * F(12.92f), g) + grain;
        _mm512_store_ps(v[j], (sat(g) * F(255.f) + F(.5f)).v);
      }
      for (int i = 0; i < 16 && x + i < s.w; ++i)
        for (int j = 0; j < 3; ++j) out[(size_t(y) * s.w + x + i) * 3 + j] = (unsigned char)v[j][i];
    }
  }
}
