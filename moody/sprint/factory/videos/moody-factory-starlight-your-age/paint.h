/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Gouache on rough paper: sheets of linear light, a brush that fills shapes on them, tones broken by bristles, curves, and words. */
#pragma once
#include "simd.h"

struct P2 { float x = 0, y = 0; };
inline P2 operator+(P2 a, P2 b) { return {a.x + b.x, a.y + b.y}; }
inline P2 operator-(P2 a, P2 b) { return {a.x - b.x, a.y - b.y}; }
inline P2 operator*(P2 a, float k) { return {a.x * k, a.y * k}; }
inline float len(P2 a) { return std::sqrt(a.x * a.x + a.y * a.y); }
struct P3 { float x = 0, y = 0, z = 0; };
inline P3 operator+(P3 a, P3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline P3 operator*(P3 a, float b) { return {a.x * b, a.y * b, a.z * b}; }
inline float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
inline P2 lerp(P2 a, P2 b, float t) { return a + (b - a) * t; }
inline P3 lerp(P3 a, P3 b, float t) { return a * (1 - t) + b * t; }
/** 0 before `a`, 1 after `b`, and eased between. */
inline float ease(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * t * (t * (t * 6 - 15) + 10); }
/** Like `ease`, but quick at first and slow at the end. */
inline float settle(float a, float b, float x) { float t = 1 - clamp01((x - a) / (b - a)); return 1 - t * t * t; }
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

/** Five opaque paints from the darkest shadow to the light. */
struct Pal {
  P3 c[5];
  Pal(uint32_t a, uint32_t b, uint32_t d, uint32_t e, uint32_t f) : c{hex(a), hex(b), hex(d), hex(e), hex(f)} {}
  Pal(const Pal& a, const Pal& b, float t) { for (int i = 0; i < 5; ++i) c[i] = lerp(a.c[i], b.c[i], t); }
  Pal toward(P3 far, float t) const { Pal p = *this; for (P3& x : p.c) x = lerp(x, far, t); return p; }
};
/** The paint for a tone from 0 to 1; `soft` says how far two neighbors run into each other. */
inline V3 ramp(const Pal& p, F t, float soft = .24f) {
  t = clampf(t, 0.f, .9999f) * F(4.f);
  F i = vfloor(t), f = smooth(F(.5f - soft), F(.5f + soft), t - i);
  __m512i at = _mm512_cvtps_epi32(i.v), up = _mm512_add_epi32(at, _mm512_set1_epi32(1));
  auto pick = [&](float a, float b, float c, float d, float e) {
    __m512 table = _mm512_setr_ps(a, b, c, d, e, e, e, e, e, e, e, e, e, e, e, e);
    return mix(F(_mm512_permutexvar_ps(at, table)), F(_mm512_permutexvar_ps(up, table)), f);
  };
  return {pick(p.c[0].x, p.c[1].x, p.c[2].x, p.c[3].x, p.c[4].x), pick(p.c[0].y, p.c[1].y, p.c[2].y, p.c[3].y, p.c[4].y), pick(p.c[0].z, p.c[1].z, p.c[2].z, p.c[3].z, p.c[4].z)};
}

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
/** The marks a dry brush leaves when it runs along `u`: -0.5 to 0.5. */
inline F bristle(F u, F v, int k = 0) {
  u += noise2(v * F(.11f), F(.5f), k + 9) * F(420.f);
  return noise2(u * F(.012f), v * F(.16f), k) * F(.6f) + noise2(u * F(.03f), v * F(.5f), k + 5) * F(.4f) - F(.5f);
}

/** A sheet in linear light with its own coverage, rows padded to whole vectors. */
struct Sheet {
  int w, h, stride;
  float S;
  std::vector<float> r, g, b, a;
  /** `width` by `height` design units at `scale` pixels each. */
  Sheet(float width, float height, float scale) : w(int(width * scale + .5f)), h(int(height * scale + .5f)), stride((w + 31) / 16 * 16), S(scale), r(size_t(stride) * h), g(r.size()), b(r.size()), a(r.size()) {}
};

/** Paints on the rows of a sheet from `top` to `bottom`, through a camera. */
struct Brush {
  Sheet& s;
  int top, bottom;
  float k, ox = 0, oy = 0;
  Brush(Sheet& sheet, int from, int to) : s(sheet), top(from), bottom(to), k(1 / sheet.S) {}
  /** Puts the point (`cx`, `cy`) of the set in the middle of a 1080 by 1920 frame, `zoom` times as large. */
  Brush view(float cx, float cy, float zoom) const { Brush b = *this; b.k = 1 / (s.S * zoom); b.ox = cx - 540 / zoom; b.oy = cy - 960 / zoom; return b; }

  /** Runs `shader(x, y, color, cover)` over a box; `glow` adds light where 1 and covers where 0. */
  template <class T> void fill(float x0, float y0, float x1, float y1, const T& shader, float glow = 0) const {
    int left = std::max(0, int((x0 - ox) / k) - 1) / 16 * 16, right = std::min(s.w, int((x1 - ox) / k) + 2);
    int from = std::max(top, int((y0 - oy) / k) - 1), to = std::min(bottom, int((y1 - oy) / k) + 2);
    if (left >= right || from >= to || x1 < ox || y1 < oy) return;
    const F lane(_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f)), hold(1 - glow);
    for (int y = from; y < to; ++y)
      for (int x = left; x < right; x += 16) {
        size_t at = size_t(y) * s.stride + x;
        V3 c(0.f); F a(0.f);
        shader((F(float(x)) + lane) * F(k) + F(ox), F((float(y) + .5f) * k + oy), c, a);
        F keep = F(1.f) - a * hold;
        auto lay = [&](std::vector<float>& p, F v) { _mm512_storeu_ps(&p[at], (F(_mm512_loadu_ps(&p[at])) * keep + v * a).v); };
        lay(s.r, c.x); lay(s.g, c.y); lay(s.b, c.z); lay(s.a, hold);
      }
  }
  /** Everything the frame can see. */
  template <class T> void all(const T& shader, float glow = 0) const { fill(ox, oy, ox + s.w * k, oy + s.h * k, shader, glow); }
  bool sees(float x0, float y0, float x1, float y1) const {
    return x1 > ox && x0 < ox + s.w * k && y1 > oy + top * k && y0 < oy + bottom * k;
  }

  /** A soft round light. */
  void light(float x, float y, float radius, P3 c, float a) const {
    if (a <= 0 || !sees(x - radius * 2.4f, y - radius * 2.4f, x + radius * 2.4f, y + radius * 2.4f)) return;
    fill(x - radius * 2.4f, y - radius * 2.4f, x + radius * 2.4f, y + radius * 2.4f, [&](F px, F py, V3& col, F& al) {
      F d = (sq(px - F(x)) + sq(py - F(y))) * F(1 / (radius * radius));
      col = wide(c); al = vmax(vexp(-d) - F(.0035f), 0.f) * F(a);
    }, 1);
  }
  /** One touch of the brush: an ellipse with a rough edge, `lx` long along `angle` and `ly` wide. */
  void dab(float x, float y, float lx, float ly, float angle, P3 c, float a, float glow = 0) const {
    float m = std::max(lx, ly) + k;
    if (a <= 0 || !sees(x - m, y - m, x + m, y + m)) return;
    float ca = std::cos(angle), sa = std::sin(angle), soft = std::max(k / std::max(.3f * k, std::min(lx, ly)), .16f);
    fill(x - m, y - m, x + m, y + m, [&](F px, F py, V3& col, F& al) {
      F dx = px - F(x), dy = py - F(y), u = (dx * F(ca) + dy * F(sa)) * F(1 / lx), v = (dy * F(ca) - dx * F(sa)) * F(1 / ly);
      F d = vsqrt(u * u + v * v);
      col = wide(c); al = (F(1.f) - smooth(F(1 - soft), F(1 + soft), d)) * F(a);
    }, glow);
  }
};

/** Runs `paint(brush)` over all rows of a sheet, band by band, on every thread. */
template <class T> void bands(Sheet& s, const T& paint) {
  int count = 24;
#pragma omp parallel for schedule(dynamic, 1)
  for (int i = 0; i < count; ++i) paint(Brush(s, s.h * i / count, s.h * (i + 1) / count));
}

/** The color, already multiplied by its cover, and the cover of a sheet at a place in design units; nothing outside. */
inline void sample(const Sheet& s, F x, F y, V3& c, F& a) {
  x = x * F(s.S) - F(.5f); y = y * F(s.S) - F(.5f);
  M in = (x > F(-.6f)) & (y > F(-.6f)) & (x < F(float(s.w + 1))) & (y < F(float(s.h)));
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
/** Lays a painted sheet over the frame, moved by `dx`, `dy` and grown by `zoom` about the point (`px`, `py`), nodding by `sway`. */
inline void lay(const Brush& b, const Sheet& s, float dx, float dy, float zoom, float px, float py, float sway, float t, P3 tint = {1, 1, 1}, float lift = 0, P3 air = {}) {
  float iz = 1 / zoom;
  int from = b.top, to = b.bottom;
  const F lane(_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f));
  for (int y = from; y < to; ++y)
    for (int x = 0; x < b.s.w; x += 16) {
      size_t at = size_t(y) * b.s.stride + x;
      F X = (F(float(x)) + lane) * F(b.k) + F(b.ox), Y((float(y) + .5f) * b.k + b.oy);
      X = (X - F(px)) * F(iz) + F(px - dx); Y = (Y - F(py)) * F(iz) + F(py - dy);
      if (sway > 0) {
        F p = noise2(X * F(.004f), Y * F(.004f), 90) * F(9.f);
        X += vsin(p + F(t * 1.7f)) * F(sway); Y += vsin(p * F(1.3f) + F(t * 2.1f)) * F(sway * .7f);
      }
      V3 c; F a;
      sample(s, X, Y, c, a);
      c = c * wide(tint); c = mix(c, wide(air) * a, F(lift));
      F keep = F(1.f) - a;
      auto put = [&](std::vector<float>& p, F v) { _mm512_storeu_ps(&p[at], (F(_mm512_loadu_ps(&p[at])) * keep + v).v); };
      put(b.s.r, c.x); put(b.s.g, c.y); put(b.s.b, c.z);
    }
}

/** A line through points, with how far along each of them lies. */
struct Curve {
  std::vector<P2> p;
  std::vector<float> at;
  float length = 0, x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
  Curve() = default;
  /** Smooth through `knots`, about `step` units between points; `step` 0 keeps the knots. */
  explicit Curve(const std::vector<P2>& knots, float step = 14) {
    if (step <= 0) p = knots;
    else
      for (size_t i = 0; i + 1 < knots.size(); ++i) {
        P2 a = i ? knots[i - 1] : knots[0] * 2 - knots[1], b = knots[i], c = knots[i + 1], d = i + 2 < knots.size() ? knots[i + 2] : c * 2 - b;
        int n = std::max(1, int(len(c - b) / step + .5f));
        for (int j = 0; j < n + (i + 2 == knots.size()); ++j) {
          float t = float(j) / n, t2 = t * t, t3 = t2 * t;
          p.push_back((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t2 + (b * 3 - a - c * 3 + d) * t3) * .5f);
        }
      }
    measure();
  }
  void measure() {
    at.assign(p.size(), 0); length = 0;
    for (size_t i = 0; i < p.size(); ++i) {
      if (i) length += len(p[i] - p[i - 1]);
      at[i] = length;
      x0 = std::min(x0, p[i].x); x1 = std::max(x1, p[i].x); y0 = std::min(y0, p[i].y); y1 = std::max(y1, p[i].y);
    }
  }
  /** The place `s` units along, and which way the line runs there. */
  P2 place(float s, P2* way = nullptr) const {
    s = std::min(std::max(s, 0.f), length);
    size_t i = std::upper_bound(at.begin(), at.end(), s) - at.begin();
    i = std::min(std::max<size_t>(i, 1), p.size() - 1);
    float gap = std::max(at[i] - at[i - 1], 1e-4f);
    if (way) *way = (p[i] - p[i - 1]) * (1 / gap);
    return lerp(p[i - 1], p[i], (s - at[i - 1]) / gap);
  }
  /** For each pixel: distance to the line, how far along it, and on which side (-1 or 1). */
  void near(F x, F y, F& d, F& s, F& side) const {
    d = F(1e12f); s = F(0.f); side = F(1.f);
    for (size_t i = 1; i < p.size(); ++i) {
      float ex = p[i].x - p[i - 1].x, ey = p[i].y - p[i - 1].y, l2 = std::max(ex * ex + ey * ey, 1e-6f), l = std::sqrt(l2);
      F dx = x - F(p[i - 1].x), dy = y - F(p[i - 1].y), h = sat((dx * F(ex) + dy * F(ey)) * F(1 / l2));
      F q = sq(dx - h * F(ex)) + sq(dy - h * F(ey));
      M m = q < d;
      d = sel(m, q, d); s = sel(m, F(at[i - 1]) + h * F(l), s);
      side = sel(m, sel(dy * F(ex) - dx * F(ey) > F(0.f), F(1.f), F(-1.f)), side);
    }
    d = vsqrt(d);
  }
};
/** A stroke that runs from `w0` to `w1` wide, dark on one side: grass, a lash, a string; `root` lets its beginning grow out of nothing. */
inline void stroke(const Brush& b, const Curve& c, float w0, float w1, P3 dark, P3 lit, float alpha = 1, bool root = false) {
  float m = std::max(w0, w1) + 2;
  if (!b.sees(c.x0 - m, c.y0 - m, c.x1 + m, c.y1 + m)) return;
  b.fill(c.x0 - m, c.y0 - m, c.x1 + m, c.y1 + m, [&](F x, F y, V3& col, F& a) {
    F d, s, side;
    c.near(x, y, d, s, side);
    F w = mix(F(w0), F(w1), s * F(1 / c.length));
    if (root) w = w * (F(.08f) + F(.92f) * smooth(F(0.f), F(.42f), s * F(1 / c.length)));
    a = (F(1.f) - smooth(w - F(b.k), w + F(b.k), d)) * F(alpha);
    F v = side * d / vmax(w, .2f) + bristle(s, d * side, 3) * F(.8f);
    col = mix(wide(lit), wide(dark), smooth(F(-.35f), F(.35f), v));
  });
}

/** A straight hair of light from `p` to `q`, `w` wide, whose strength runs from `a0` to `a1`. */
inline void hair(const Brush& b, P2 p, P2 q, float w, P3 c, float a0, float a1, float glow = 1) {
  float m = w * 3 + 2 * b.k, dx = q.x - p.x, dy = q.y - p.y, l2 = dx * dx + dy * dy;
  if ((a0 <= 0 && a1 <= 0) || l2 < 1e-3f) return;
  float x0 = std::min(p.x, q.x) - m, y0 = std::min(p.y, q.y) - m, x1 = std::max(p.x, q.x) + m, y1 = std::max(p.y, q.y) + m;
  if (!b.sees(x0, y0, x1, y1)) return;
  float half = std::max(w * .5f, b.k * .5f), thin = std::min(1.f, w / b.k);
  b.fill(x0, y0, x1, y1, [&](F x, F y, V3& col, F& a) {
    F h = sat(((x - F(p.x)) * F(dx) + (y - F(p.y)) * F(dy)) * F(1 / l2));
    F d = vsqrt(sq(x - F(p.x) - h * F(dx)) + sq(y - F(p.y) - h * F(dy)));
    col = wide(c); a = (F(1.f) - smooth(F(half - b.k * .5f), F(half + b.k), d)) * mix(F(a0), F(a1), h) * F(thin);
  }, glow);
}

/** A drawn outline of straight edges, filled with a tone between five paints; `wob` roughens its edge and `soft` blurs it. */
template <class T> void poly(const Brush& b, const std::vector<P2>& p, const Pal& pal, const T& tone, float alpha = 1, float wob = 2.2f, float soft = 1, int seed = 0) {
  float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
  for (P2 q : p) { x0 = std::min(x0, q.x); x1 = std::max(x1, q.x); y0 = std::min(y0, q.y); y1 = std::max(y1, q.y); }
  float m = wob + soft + b.k;
  if (alpha <= 0 || !b.sees(x0 - m, y0 - m, x1 + m, y1 + m)) return;
  b.fill(x0 - m, y0 - m, x1 + m, y1 + m, [&](F x, F y, V3& col, F& a) {
    F d(1e12f), s(1.f);
    for (size_t i = 0, j = p.size() - 1; i < p.size(); j = i++) {
      float ex = p[j].x - p[i].x, ey = p[j].y - p[i].y;
      F wx = x - F(p[i].x), wy = y - F(p[i].y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / std::max(1e-6f, ex * ex + ey * ey)));
      d = vmin(d, sq(wx - h * F(ex)) + sq(wy - h * F(ey)));
      M up = _mm512_cmp_ps_mask(y.v, F(p[i].y).v, _CMP_GE_OQ), lo = y < F(p[j].y), left = (F(ex) * wy > F(ey) * wx);
      M turn = (up & lo & left) | (M(~up) & M(~lo) & M(~left));
      s = sel(turn, -s, s);
    }
    d = s * vsqrt(d) + (noise2(x * F(.06f), y * F(.06f), 60 + seed) - F(.5f)) * F(wob * 2);
    float e = std::max(soft, b.k);
    a = (F(1.f) - smooth(F(-e), F(e), d)) * F(alpha);
    col = ramp(pal, tone(x, y));
  });
}

/** Words drawn by hand, read once from a gray picture for each. */
struct Word { int w = 0, h = 0; std::vector<float> v; };
/** Lays a word with its middle at (`x`, `y`), `high` units from the top of its picture to the bottom, written from left to right up to `pen`. */
inline void write(const Brush& b, const Word& q, float x, float y, float high, P3 c, float alpha, float pen = 1, float tilt = 0, float glow = 0) {
  if (alpha <= 0 || pen <= 0 || !q.w) return;
  float k = high / q.h, half = q.w * k * .5f, up = high * .5f, rise = std::abs(tilt) * half;
  b.fill(x - half, y - up - rise, x + half, y + up + rise, [&](F px, F py, V3& col, F& a) {
    F u = (px - F(x - half)) * F(1 / k), v = (py - F(y - up) - (px - F(x)) * F(tilt)) * F(1 / k);
    M in = (u > F(1.f)) & (v > F(1.f)) & (u < F(q.w - 2.f)) & (v < F(q.h - 2.f));
    u = clampf(u, 1.f, q.w - 2.f); v = clampf(v, 1.f, q.h - 2.f);
    F iu = vfloor(u), iv = vfloor(v), fu = u - iu, fv = v - iv;
    __m512i at = _mm512_add_epi32(_mm512_cvtps_epi32(iu.v), _mm512_mullo_epi32(_mm512_cvtps_epi32(iv.v), _mm512_set1_epi32(q.w)));
    auto get = [&](int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(at, _mm512_set1_epi32(o)), q.v.data(), 4)); };
    F t = mix(mix(get(0), get(1), fu), mix(get(q.w), get(q.w + 1), fu), fv);
    a = sel(in, t, F(0.f)) * F(alpha) * (F(1.f) - smooth(F(pen * 1.06f - .06f), F(pen * 1.06f), (px - F(x - half)) * F(.5f / half)));
    col = wide(c);
  }, glow);
}
