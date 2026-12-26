/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Gouache: opaque paints, tones broken by bristles, noise, and easing. */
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
inline P3 operator-(P3 a, P3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline float dot(P3 a, P3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline float len(P3 a) { return std::sqrt(dot(a, a)); }
inline P3 unit(P3 a) { return a * (1 / std::max(len(a), 1e-9f)); }
inline P3 cross(P3 a, P3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float sq1(float a) { return a * a; }
inline float smooth1(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
