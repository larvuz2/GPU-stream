/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Sixteen pixels at a time: a float, a mask, and a vector of AVX-512 lanes, with the noise and blends both sets share. */
#pragma once
#include <immintrin.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

constexpr int LANES = 16;
using M = __mmask16;

/** Sixteen floats. */
struct F {
  __m512 v;
  F() = default;
  F(float a) : v(_mm512_set1_ps(a)) {}
  F(__m512 a) : v(a) {}
};
inline F operator+(F a, F b) { return _mm512_add_ps(a.v, b.v); }
inline F operator-(F a, F b) { return _mm512_sub_ps(a.v, b.v); }
inline F operator*(F a, F b) { return _mm512_mul_ps(a.v, b.v); }
inline F operator/(F a, F b) { return _mm512_div_ps(a.v, b.v); }
inline F operator-(F a) { return F(0.f) - a; }
inline F& operator+=(F& a, F b) { return a = a + b; }
inline F& operator-=(F& a, F b) { return a = a - b; }
inline F& operator*=(F& a, F b) { return a = a * b; }
inline M operator<(F a, F b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_LT_OQ); }
inline M operator>(F a, F b) { return _mm512_cmp_ps_mask(a.v, b.v, _CMP_GT_OQ); }
inline F sel(M m, F a, F b) { return _mm512_mask_blend_ps(m, b.v, a.v); }
inline F vmin(F a, F b) { return _mm512_min_ps(a.v, b.v); }
inline F vmax(F a, F b) { return _mm512_max_ps(a.v, b.v); }
inline F vabs(F a) { return _mm512_abs_ps(a.v); }
inline F vsqrt(F a) { return _mm512_sqrt_ps(_mm512_max_ps(a.v, _mm512_setzero_ps())); }
inline F vfloor(F a) { return _mm512_roundscale_ps(a.v, _MM_FROUND_TO_NEG_INF | _MM_FROUND_NO_EXC); }
inline F fract(F a) { return a - vfloor(a); }
inline F sat(F a) { return vmin(vmax(a, 0.f), 1.f); }
inline F clampf(F a, F lo, F hi) { return vmin(vmax(a, lo), hi); }
inline F mix(F a, F b, F t) { return a + (b - a) * t; }
inline F sq(F a) { return a * a; }
inline F smooth(F a, F b, F x) { F t = sat((x - a) / (b - a)); return t * t * (F(3.f) - F(2.f) * t); }

/** e to the x, good to about four digits. */
inline F vexp(F x) {
  x = clampf(x, -60.f, 60.f) * F(1.44269504f);
  F i = vfloor(x), f = x - i;
  F p = F(1.f) + f * (F(.69314718f) + f * (F(.24022651f) + f * (F(.05550411f) + f * (F(.00961813f) + f * F(.00133336f)))));
  return _mm512_scalef_ps(p.v, i.v);
}
inline F vsin(F x) {
  F k = _mm512_roundscale_ps((x * F(.15915494f)).v, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC);
  x = x - k * F(6.2831853f);
  x = sel(x > F(1.5707963f), F(3.1415927f) - x, x);
  x = sel(x < F(-1.5707963f), F(-3.1415927f) - x, x);
  F s = x * x;
  return x * (F(1.f) + s * (F(-.16666667f) + s * (F(.00833333f) + s * F(-.000195f))));
}
inline F vcos(F x) { return vsin(x + F(1.5707963f)); }
inline F vatan2(F y, F x) {
  F ax = vabs(x), ay = vabs(y), a = vmin(ax, ay) / vmax(vmax(ax, ay), 1e-9f), s = a * a;
  F r = ((F(-.0464964749f) * s + F(.15931422f)) * s - F(.327622764f)) * s * a + a;
  r = sel(ay > ax, F(1.5707963f) - r, r);
  r = sel(x < F(0.f), F(3.1415927f) - r, r);
  return sel(y < F(0.f), -r, r);
}
/** x to the n for a whole n that is a power of two times three at most; cheap highlights. */
inline F pw(F x, int n) { F r(1.f); while (n) { if (n & 1) r *= x; x *= x; n >>= 1; } return r; }

/** Three lanes of sixteen: a place, a direction, or a color. */
struct V3 {
  F x, y, z;
  V3() = default;
  V3(F a) : x(a), y(a), z(a) {}
  V3(F a, F b, F c) : x(a), y(b), z(c) {}
};
inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V3 operator*(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline V3 operator*(V3 a, F b) { return {a.x * b, a.y * b, a.z * b}; }
inline V3& operator+=(V3& a, V3 b) { return a = a + b; }
inline V3& operator*=(V3& a, F b) { return a = a * b; }
inline V3& operator*=(V3& a, V3 b) { return a = a * b; }
inline F dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline F length(V3 a) { return vsqrt(dot(a, a)); }
inline V3 norm(V3 a) { return a * (F(1.f) / vmax(length(a), 1e-9f)); }
inline V3 mix(V3 a, V3 b, F t) { return a + (b - a) * t; }
inline V3 sel(M m, V3 a, V3 b) { return {sel(m, a.x, b.x), sel(m, a.y, b.y), sel(m, a.z, b.z)}; }

/** Polynomial blends of two distances: a round weld and a round cut. */
inline F smin(F a, F b, F k) { F h = vmax(k - vabs(a - b), 0.f) / k; return vmin(a, b) - h * h * k * F(.25f); }
inline F smax(F a, F b, F k) { return -smin(-a, -b, k); }

/** Distance to an ellipsoid with its center at the origin, a good bound near its surface. */
inline F ell(V3 p, float a, float b, float c) {
  V3 q{p.x * F(1 / a), p.y * F(1 / b), p.z * F(1 / c)};
  V3 g{q.x * F(1 / a), q.y * F(1 / b), q.z * F(1 / c)};
  F k0 = length(q), k1 = length(g);
  return k0 * (k0 - F(1.f)) / vmax(k1, 1e-5f);
}
/** Distance to a capsule whose radius runs from `ra` to `rb`. */
inline F cap(V3 p, const float (&a)[3], const float (&b)[3], float ra, float rb) {
  V3 ba{b[0] - a[0], b[1] - a[1], b[2] - a[2]}, pa{p.x - F(a[0]), p.y - F(a[1]), p.z - F(a[2])};
  F h = sat(dot(pa, ba) / dot(ba, ba));
  return length(pa - ba * h) - mix(F(ra), F(rb), h);
}

inline F hash3(__m512i x, __m512i y, __m512i z) {
  __m512i h = _mm512_xor_si512(_mm512_mullo_epi32(x, _mm512_set1_epi32(0x5f356495)),
                               _mm512_xor_si512(_mm512_mullo_epi32(y, _mm512_set1_epi32(0x6c8e9cf5)), _mm512_mullo_epi32(z, _mm512_set1_epi32(0x1b873593))));
  h = _mm512_mullo_epi32(_mm512_xor_si512(h, _mm512_srli_epi32(h, 15)), _mm512_set1_epi32(0x2c1b3c6d));
  h = _mm512_xor_si512(h, _mm512_srli_epi32(h, 13));
  return F(_mm512_cvtepi32_ps(_mm512_and_si512(h, _mm512_set1_epi32(0xffffff)))) * F(1.f / 16777216.f);
}
/** Smooth value noise in space, 0 to 1. */
inline F noise(V3 p) {
  F ix = vfloor(p.x), iy = vfloor(p.y), iz = vfloor(p.z);
  F fx = p.x - ix, fy = p.y - iy, fz = p.z - iz;
  fx = fx * fx * (F(3.f) - F(2.f) * fx); fy = fy * fy * (F(3.f) - F(2.f) * fy); fz = fz * fz * (F(3.f) - F(2.f) * fz);
  __m512i x = _mm512_cvtps_epi32(ix.v), y = _mm512_cvtps_epi32(iy.v), z = _mm512_cvtps_epi32(iz.v), one = _mm512_set1_epi32(1);
  __m512i x1 = _mm512_add_epi32(x, one), y1 = _mm512_add_epi32(y, one), z1 = _mm512_add_epi32(z, one);
  F a = mix(mix(hash3(x, y, z), hash3(x1, y, z), fx), mix(hash3(x, y1, z), hash3(x1, y1, z), fx), fy);
  F b = mix(mix(hash3(x, y, z1), hash3(x1, y, z1), fx), mix(hash3(x, y1, z1), hash3(x1, y1, z1), fx), fy);
  return mix(a, b, fz);
}
/** Three octaves of `noise`, 0 to 1. */
inline F fbm(V3 p) {
  F a = noise(p) * F(.55f);
  p = V3{p.y * F(2.03f) + F(3.1f), p.z * F(2.03f) + F(7.7f), p.x * F(2.03f) + F(1.3f)};
  a += noise(p) * F(.28f);
  p = V3{p.y * F(2.01f) + F(3.1f), p.z * F(2.01f) + F(7.7f), p.x * F(2.01f) + F(1.3f)};
  return a + noise(p) * F(.17f);
}

/** Cells of a sponge in a plane: the distance to the nearest wall between two cells, and a number for the cell. */
struct Cells { F wall, id; };
inline Cells cells(F x, F y) {
  F ix = vfloor(x), iy = vfloor(y), fx = x - ix, fy = y - iy, a(9.f), b(9.f), id(0.f);
  __m512i cx = _mm512_cvtps_epi32(ix.v), cy = _mm512_cvtps_epi32(iy.v);
  for (int j = -1; j <= 1; ++j)
    for (int i = -1; i <= 1; ++i) {
      __m512i gx = _mm512_add_epi32(cx, _mm512_set1_epi32(i)), gy = _mm512_add_epi32(cy, _mm512_set1_epi32(j));
      F hx = hash3(gx, gy, _mm512_set1_epi32(3)), hy = hash3(gx, gy, _mm512_set1_epi32(11));
      F d = vsqrt(sq(F(float(i)) + F(.14f) + F(.72f) * hx - fx) + sq(F(float(j)) + F(.14f) + F(.72f) * hy - fy));
      M near = d < a;
      b = sel(near, a, vmin(b, d));
      id = sel(near, hx, id);
      a = vmin(a, d);
    }
  return {b - a, id};
}
