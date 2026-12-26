/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The lens and the paper: lights bleed a little, one tone curve that keeps the hue, a darker rim, and a tooth of grain. */
#pragma once
#include "paint.h"

struct Lens {
  std::vector<float> s, t, sum;
  int bw = 0, bh = 0;
  void blur(int rad) {
    float n = 1.f / float(2 * rad + 1);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y)
      for (int q = 0; q < 3; ++q) {
        float acc = 0; const float* from = &s[size_t(y) * bw * 3 + q]; float* to = &t[size_t(y) * bw * 3 + q];
        for (int x = -rad; x <= rad; ++x) acc += from[std::clamp(x, 0, bw - 1) * 3];
        for (int x = 0; x < bw; ++x) { to[x * 3] = acc * n; acc += from[std::min(x + rad + 1, bw - 1) * 3] - from[std::max(x - rad, 0) * 3]; }
      }
#pragma omp parallel for schedule(static)
    for (int c = 0; c < 8; ++c) {
      int a = bw * 3 * c / 8, z = bw * 3 * (c + 1) / 8;
      std::vector<float> acc(size_t(z - a), 0.f);
      auto row = [&](int y) { return &t[size_t(std::clamp(y, 0, bh - 1)) * bw * 3]; };
      for (int y = -rad; y <= rad; ++y) for (int i = a; i < z; ++i) acc[size_t(i - a)] += row(y)[i];
      for (int y = 0; y < bh; ++y) { float* to = &s[size_t(y) * bw * 3]; const float *in = row(y + rad + 1), *out = row(y - rad); for (int i = a; i < z; ++i) { to[i] = acc[size_t(i - a)] * n; acc[size_t(i - a)] += in[i] - out[i]; } }
    }
  }
  void develop(const Sheet& f, std::vector<unsigned char>& out, int seed) {
    const int k = 4;
    bw = f.w / k; bh = f.h / k;
    s.assign(size_t(bw) * bh * 3, 0); t = s; sum = s;
#pragma omp parallel for
    for (int y = 0; y < bh; ++y)
      for (int x = 0; x < bw; ++x) {
        float c[3] = {0, 0, 0};
        for (int j = 0; j < k; ++j) for (int i = 0; i < k; ++i) { size_t at = size_t(y * k + j) * f.stride + x * k + i; c[0] += std::min(f.r[at], 5.f); c[1] += std::min(f.g[at], 5.f); c[2] += std::min(f.b[at], 5.f); }
        float l = (c[0] * .35f + c[1] * .45f + c[2] * .2f) / (k * k), m = std::max(0.f, l - .32f) / std::max(l, 1e-4f) / (k * k);
        for (int q = 0; q < 3; ++q) s[size_t(y * bw + x) * 3 + q] = c[q] * m;
      }
    const float size[3] = {.007f, .022f, .070f}, share[3] = {.34f, .26f, .20f};
    for (int p = 0; p < 3; ++p) {
      int rad = std::max(1, int(size[p] * float(bw)));
      blur(rad); blur(rad);
      for (size_t i = 0; i < sum.size(); ++i) sum[i] += s[i] * share[p];
    }
    out.resize(size_t(f.w) * f.h * 3);
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < f.h; ++y) {
      alignas(64) float v[3][16];
      const F lane(_mm512_setr_ps(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15));
      float fy = std::clamp((float(y) + .5f) / k - .5f, 0.f, float(bh) - 1.01f); int iy = int(fy); fy -= float(iy);
      for (int x = 0; x < f.w; x += 16) {
        size_t at = size_t(y) * f.stride + x;
        F X = (F(float(x)) + lane) * F(1 / f.S), Y(float(y) / f.S);
        F tooth = noise2(X * F(.40f), Y * F(.40f), 200) * F(.5f) + noise2(X * F(.13f), Y * F(.13f), 201) * F(.5f) - F(.5f);
        F grain = hash3(_mm512_cvtps_epi32((F(float(x)) + lane).v), _mm512_set1_epi32(y), _mm512_set1_epi32(seed)) - F(.5f);
        F cx = (X - F(540.f)) * F(1 / 540.f), cy = (Y - F(960.f)) * F(1 / 960.f), dim = F(1.f) - smooth(F(.6f), F(2.2f), cx * cx + cy * cy) * F(.42f);
        F fx = clampf((F(float(x)) + lane + F(.5f)) * F(1.f / k) - F(.5f), 0.f, float(bw) - 1.01f), ix = vfloor(fx); fx = fx - ix;
        __m512i i0 = _mm512_mullo_epi32(_mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_set1_epi32(iy * bw)), _mm512_set1_epi32(3));
        V3 c{F(_mm512_loadu_ps(&f.r[at])), F(_mm512_loadu_ps(&f.g[at])), F(_mm512_loadu_ps(&f.b[at]))};
        F* ch[3] = {&c.x, &c.y, &c.z};
        for (int q = 0; q < 3; ++q) {
          auto G = [&](int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(i0, _mm512_set1_epi32(o + q)), sum.data(), 4)); };
          *ch[q] = vmax((*ch[q] + mix(mix(G(0), G(3), fx), mix(G(bw * 3), G(bw * 3 + 3), fx), F(fy))) * dim * (F(1.f) + tooth * F(.16f)) * F(1.12f), 0.f);
        }
        // The curve works on the strongest channel, so that a bright amber stays amber; only the very hot goes toward white.
        F top = vmax(vmax(c.x, c.y), vmax(c.z, 1e-5f)), to = top * (top * F(2.51f) + F(.10f)) / (top * (top * F(2.43f) + F(.62f)) + F(.14f)), hot = smooth(F(1.1f), F(7.f), top) * F(.75f);
        for (int q = 0; q < 3; ++q) {
          F u = sat(mix(*ch[q] / top, F(1.f), hot) * to), r = vsqrt(u), g = F(.662002687f) * r + F(.684122060f) * vsqrt(r) - F(.323583601f) * vsqrt(vsqrt(r)) - F(.0225411470f) * u;
          g = sel(u < F(.0031308f), u * F(12.92f), g);
          _mm512_store_ps(v[q], (sat(g + grain * F(.016f)) * F(255.f) + F(.5f)).v);
        }
        for (int i = 0; i < 16 && x + i < f.w; ++i) for (int q = 0; q < 3; ++q) out[(size_t(y) * f.w + x + i) * 3 + q] = (unsigned char)v[q][i];
      }
    }
  }
};
