// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/// Sixteen rays at a time: the vector type, the distance functions the set is built from, and scalar noise for its surfaces.
#pragma once
#include <immintrin.h>

#include <algorithm>
#include <cmath>
#include <cstdint>

using V = float __attribute__((vector_size(64)));
using I = int32_t __attribute__((vector_size(64)));
constexpr int N = 16;
constexpr float PI = 3.14159265f;

inline V all(float x) { return V{} + x; }
inline V vmin(V a, V b) { return _mm512_min_ps(a, b); }
inline V vmax(V a, V b) { return _mm512_max_ps(a, b); }
inline V vmin(V a, float b) { return vmin(a, all(b)); }
inline V vmax(V a, float b) { return vmax(a, all(b)); }
inline V vabs(V a) { return _mm512_abs_ps(a); }
inline V vsqrt(V a) { return _mm512_sqrt_ps(a); }
inline V sat(V a) { return vmin(vmax(a, 0.f), 1.f); }
inline V sm(V x) { x = sat(x); return x * x * (3.f - 2.f * x); }
inline bool any(I m) { return _mm512_test_epi32_mask((__m512i)m, (__m512i)m); }

/// A sine by a parabola with one correction: good to a thousandth, enough for folds.
inline V vsin(V x) {
  x = x * (0.5f / PI);
  x = x - _mm512_roundscale_ps(x, 0);
  V y = x * (8.f - 16.f * vabs(x));
  return y * (0.775f + 0.225f * vabs(y));
}

/// The angle of a point, near enough for the ribs of a baking tin.
inline V vatan(V y, V x) {
  V ax = vabs(x), ay = vabs(y), k = vmin(ax, ay) / vmax(vmax(ax, ay), 1e-6f), a = k * (1.f - .2146f * k);
  a = ay > ax ? .5f * PI - a : a;
  a = x < 0.f ? PI - a : a;
  return y < 0.f ? -a : a;
}

/// A soft hill of height one at zero that is gone by about three.
inline V hill(V q2) { V k = 1.f / (1.f + 0.6f * q2); return k * k; }

struct P3 { V x, y, z; };
inline P3 operator+(P3 a, P3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline P3 operator-(P3 a, P3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline P3 operator*(P3 a, V k) { return {a.x * k, a.y * k, a.z * k}; }
inline V dot(P3 a, P3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V len(P3 a) { return vsqrt(dot(a, a)); }

struct F3 {
  float x = 0, y = 0, z = 0;
};
inline F3 operator+(F3 a, F3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline F3 operator-(F3 a, F3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline F3 operator*(F3 a, float k) { return {a.x * k, a.y * k, a.z * k}; }
inline F3 operator*(F3 a, F3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline float dot(F3 a, F3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline float len(F3 a) { return std::sqrt(dot(a, a)); }
inline F3 norm(F3 a) { return a * (1.f / std::max(1e-6f, len(a))); }
inline F3 cross(F3 a, F3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
inline float ss(float a, float b, float x) { x = clamp01((x - a) / (b - a)); return x * x * (3 - 2 * x); }
inline float mix(float a, float b, float k) { return a + (b - a) * k; }
inline F3 mix(F3 a, F3 b, float k) { return a + (b - a) * k; }

inline P3 at(P3 p, F3 c) { return {p.x - c.x, p.y - c.y, p.z - c.z}; }

/// Where a puppet stands: turned by roll, then pitch, then yaw, stretched along its own axes, and moved.
struct Pose {
  F3 at, turn, size{1, 1, 1};
  float r[9]{1, 0, 0, 0, 1, 0, 0, 0, 1}, least = 1;
  Pose() = default;
  Pose(F3 where, F3 yaw_pitch_roll, F3 scale) : at(where), turn(yaw_pitch_roll), size(scale) {
    float a = turn.x, b = turn.y, c = turn.z, ca = cosf(a), sa = sinf(a), cb = cosf(b), sb = sinf(b), cc = cosf(c), sc = sinf(c);
    float m[9] = {ca * cc + sa * sb * sc, -ca * sc + sa * sb * cc, sa * cb, cb * sc, cb * cc, -sb, -sa * cc + ca * sb * sc, sa * sc + ca * sb * cc, ca * cb};
    std::copy(m, m + 9, r);
    least = std::min({size.x, size.y, size.z});
  }
  P3 in(P3 p) const {
    p = ::at(p, at);
    return {(r[0] * p.x + r[3] * p.y + r[6] * p.z) / size.x, (r[1] * p.x + r[4] * p.y + r[7] * p.z) / size.y, (r[2] * p.x + r[5] * p.y + r[8] * p.z) / size.z};
  }
  F3 in(F3 p) const {
    F3 q = turned(p - at);
    return {q.x / size.x, q.y / size.y, q.z / size.z};
  }
  F3 turned(F3 p) const { return {r[0] * p.x + r[3] * p.y + r[6] * p.z, r[1] * p.x + r[4] * p.y + r[7] * p.z, r[2] * p.x + r[5] * p.y + r[8] * p.z}; }
  F3 out(F3 p) const {
    p = p * size;
    return at + F3{r[0] * p.x + r[1] * p.y + r[2] * p.z, r[3] * p.x + r[4] * p.y + r[5] * p.z, r[6] * p.x + r[7] * p.y + r[8] * p.z};
  }
};

inline V ball(P3 p, F3 c, float r) { return len(at(p, c)) - r; }
inline V egg(P3 p, F3 c, F3 r) {
  p = at(p, c);
  P3 a{p.x / r.x, p.y / r.y, p.z / r.z}, b{p.x / (r.x * r.x), p.y / (r.y * r.y), p.z / (r.z * r.z)};
  V k = len(a);
  return k * (k - 1.f) / vmax(len(b), 1e-4f);
}
/// A limb from `a` to `b` that is `ra` thick at one end and `rb` at the other.
inline V limb(P3 p, F3 a, F3 b, float ra, float rb) {
  F3 d = b - a;
  P3 q = at(p, a);
  V h = sat((q.x * d.x + q.y * d.y + q.z * d.z) / std::max(1e-6f, dot(d, d)));
  return len(P3{q.x - d.x * h, q.y - d.y * h, q.z - d.z * h}) - (ra + (rb - ra) * h);
}
inline V box(P3 p, F3 c, F3 h, float r) {
  p = at(p, c);
  V x = vabs(p.x) - (h.x - r), y = vabs(p.y) - (h.y - r), z = vabs(p.z) - (h.z - r);
  return len(P3{vmax(x, 0.f), vmax(y, 0.f), vmax(z, 0.f)}) + vmin(vmax(x, vmax(y, z)), 0.f) - r;
}
/// A round thing on the y axis whose radius runs from `r0` at the bottom to `r1` at the top.
inline V tub(P3 p, F3 c, float half, float r0, float r1, float r) {
  p = at(p, c);
  V k = sat(p.y / (2 * half) + 0.5f), x = vsqrt(p.x * p.x + p.z * p.z) - (r0 + (r1 - r0) * k - r), y = vabs(p.y) - (half - r);
  V a = vmax(x, 0.f), b = vmax(y, 0.f);
  return (vsqrt(a * a + b * b) + vmin(vmax(x, y), 0.f) - r) * 0.92f;
}
/// A round thing that faces along z.
inline V disc(P3 p, F3 c, float half, float radius, float r) { return tub(P3{p.x - c.x, p.z - c.z, p.y - c.y}, {}, half, radius, radius, r); }
inline V ring(P3 p, F3 c, float radius, float r) {
  p = at(p, c);
  V a = vsqrt(p.x * p.x + p.z * p.z) - radius;
  return vsqrt(a * a + p.y * p.y) - r;
}
inline V melt(V a, V b, float k) {
  V h = vmax(k - vabs(a - b), 0.f) / k;
  return vmin(a, b) - h * h * k * 0.25f;
}
inline V carve(V a, V b, float k) { return -melt(-a, b, k); }

inline float hash(int x, int y, int z) {
  uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 2147483647u;
  h = (h ^ (h >> 13)) * 1274126177u;
  return float((h ^ (h >> 16)) & 0xffffff) / 16777216.f;
}
/// Smooth noise between 0 and 1.
inline float noise(F3 p) {
  float fx = floorf(p.x), fy = floorf(p.y), fz = floorf(p.z);
  int x = int(fx), y = int(fy), z = int(fz);
  float u = p.x - fx, v = p.y - fy, w = p.z - fz;
  u = u * u * (3 - 2 * u), v = v * v * (3 - 2 * v), w = w * w * (3 - 2 * w);
  auto row = [&](int j, int k) { return mix(hash(x, y + j, z + k), hash(x + 1, y + j, z + k), u); };
  return mix(mix(row(0, 0), row(1, 0), v), mix(row(0, 1), row(1, 1), v), w);
}
