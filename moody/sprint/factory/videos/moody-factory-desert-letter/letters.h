/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The desert's hand: joined letters drawn as pen strokes, and the field that presses them into sand.
 *
 * A letter is a list of points on a grid where the baseline is 0 and a small letter is 1 high. The points of a word
 * run into one line, dots and crossbars follow it, and each place on the line knows when the pen passes it.
 */
#pragma once
#include <map>
#include <string>
#include "paint.h"

struct Glyph { std::vector<P2> line; float step; std::vector<std::vector<P2>> after; bool high = false; };

inline const std::map<char, Glyph>& hand() {
  static const std::map<char, Glyph> all{
    {'D', {{{.42f, 1.78f}, {.38f, 1.2f}, {.32f, .5f}, {.22f, .06f}, {.02f, .1f}, {.12f, .26f}, {.5f, .06f}, {1.f, .06f}, {1.42f, .5f}, {1.44f, 1.2f}, {1.f, 1.8f}, {.4f, 2.f}, {-.05f, 1.72f}}, 1.62f, {}}},
    {'e', {{{0, .08f}, {.34f, .34f}, {.6f, .74f}, {.44f, 1.f}, {.18f, .74f}, {.16f, .28f}, {.42f, .0f}, {.8f, .16f}}, .8f, {}}},
    {'a', {{{0, .1f}, {.34f, .66f}, {.72f, .98f}, {.36f, .96f}, {.1f, .5f}, {.24f, .04f}, {.52f, .16f}, {.76f, .92f}, {.74f, .38f}, {.86f, .02f}, {1.12f, .16f}}, 1.12f, {}}},
    {'r', {{{0, .1f}, {.2f, .62f}, {.28f, 1.12f}, {.42f, .92f}, {.7f, .92f}, {.66f, .5f}, {.72f, .06f}, {1.f, .16f}}, 1.f, {}}},
    {'i', {{{0, .1f}, {.24f, .56f}, {.32f, .98f}, {.28f, .4f}, {.4f, .02f}, {.68f, .16f}}, .68f, {{{.42f, 1.5f}, {.46f, 1.56f}}}}},
    {'n', {{{0, .1f}, {.18f, .62f}, {.26f, .98f}, {.26f, .5f}, {.24f, .02f}, {.36f, .6f}, {.62f, .98f}, {.76f, .74f}, {.74f, .3f}, {.86f, .02f}, {1.12f, .16f}}, 1.12f, {}}},
    {'m', {{{0, .1f}, {.18f, .62f}, {.26f, .98f}, {.26f, .5f}, {.24f, .02f}, {.36f, .62f}, {.6f, .98f}, {.72f, .7f}, {.7f, .02f}, {.82f, .62f}, {1.06f, .98f}, {1.2f, .74f}, {1.18f, .3f}, {1.3f, .02f}, {1.56f, .16f}}, 1.56f, {}}},
    {'f', {{{0, .1f}, {.34f, .72f}, {.6f, 1.6f}, {.46f, 1.98f}, {.3f, 1.5f}, {.26f, .4f}, {.22f, -.56f}, {.4f, -.7f}, {.48f, -.2f}, {.36f, .08f}, {.86f, .16f}}, .86f, {}}},
    {'o', {{{0, .1f}, {.24f, .56f}, {.58f, .98f}, {.24f, .84f}, {.12f, .38f}, {.4f, .0f}, {.72f, .3f}, {.7f, .8f}, {.5f, .98f}, {.68f, .8f}, {1.02f, .88f}}, 1.02f, {}, true}},
    {'s', {{{0, .1f}, {.3f, .6f}, {.42f, 1.1f}, {.52f, .72f}, {.66f, .3f}, {.4f, .0f}, {.12f, .1f}, {.42f, .04f}, {.92f, .16f}}, .92f, {}}},
    {'t', {{{0, .1f}, {.24f, .8f}, {.36f, 1.66f}, {.32f, .8f}, {.36f, .1f}, {.54f, .02f}, {.76f, .16f}}, .8f, {{{.02f, 1.2f}, {.36f, 1.24f}, {.76f, 1.3f}}}}},
    {',', {{}, .4f, {{{.14f, .1f}, {.17f, -.04f}, {.02f, -.36f}}}}}};
  return all;
}

/** Writing on the sand: for each design unit of a 1080 by 800 patch, the distance to the pen's line and the moment (0 to 1) it passes. */
struct Writing {
  static constexpr int W = 1088, H = 800;
  float top;
  std::vector<float> d, s;
  std::vector<Curve> lines;
  std::vector<float> begins;
  float total = 0;
  explicit Writing(float y) : top(y), d(W * H, 400.f), s(W * H, 2.f) {}

  /** Adds a word whose baseline starts at (`x`, `y`), letters `size` high; the baseline follows the dune up to the right. */
  void word(const std::string& text, float x, float y, float size, float spread = 1) {
    std::vector<std::vector<P2>> parts, late;
    std::vector<P2> run;
    float pen = 0;
    bool high = false;
    auto put = [&](P2 q) { float gx = x + (pen + q.x) * size * spread + q.y * size * .24f; return P2{gx, y - q.y * size - (gx - x) * .045f + 5 * std::sin(gx * .013f)}; };
    for (char c : text) {
      const Glyph& g = hand().at(c);
      if (c != 'D') for (size_t i = (high || run.empty()) ? (run.empty() ? 0 : 1) : 1; i < g.line.size(); ++i) run.push_back(put(g.line[i]));
      else { std::vector<P2> cap; for (P2 q : g.line) cap.push_back(put(q)); parts.push_back(cap); }
      for (auto& extra : g.after) { std::vector<P2> e; for (P2 q : extra) e.push_back(put(q)); late.push_back(e); }
      high = g.high; pen += g.step;
    }
    if (!run.empty()) parts.push_back(run);
    for (auto& e : late) parts.push_back(e);
    for (auto& e : parts) { lines.emplace_back(e, 4.f); begins.push_back(total); total += lines.back().length + 26; }
  }
  /** Measures the field once all words are in. */
  void press() {
    for (size_t n = 0; n < lines.size(); ++n) {
      const Curve& c = lines[n];
      for (size_t i = 1; i < c.p.size(); ++i) {
        P2 a = c.p[i - 1], e = c.p[i] - a;
        float l2 = std::max(e.x * e.x + e.y * e.y, 1e-5f);
        for (int y = std::max(0, int(a.y - top - 74)); y < std::min(H, int(a.y - top + 74)); ++y)
          for (int x = std::max(0, int(a.x - 74)); x < std::min(W, int(a.x + 74)); ++x) {
            float dx = x + .5f - a.x, dy = y + .5f + top - a.y, h = clamp01((dx * e.x + dy * e.y) / l2);
            float q = std::hypot(dx - h * e.x, dy - h * e.y);
            float& old = d[y * W + x];
            if (q < old) { old = q; s[y * W + x] = (begins[n] + c.at[i - 1] + h * std::sqrt(l2)) / total; }
          }
      }
    }
  }
  /** Where the pen is at `now` from 0 to 1. */
  P2 pen(float now) const {
    float at = now * total;
    size_t n = 0;
    while (n + 1 < lines.size() && begins[n + 1] <= at) ++n;
    return lines[n].place(at - begins[n]);
  }
  /** The nearest line's distance and moment for sixteen places. */
  void read(F x, F y, F& dist, F& when) const {
    y = y - F(top + .5f); x = x - F(.5f);
    M in = (x > F(1.f)) & (y > F(1.f)) & (x < F(W - 3.f)) & (y < F(H - 3.f));
    x = clampf(x, 1.f, W - 3.f); y = clampf(y, 1.f, H - 3.f);
    F ix = vfloor(x), iy = vfloor(y), fx = x - ix, fy = y - iy;
    __m512i at = _mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_mullo_epi32(_mm512_cvtps_epi32(iy.v), _mm512_set1_epi32(W)));
    auto g = [&](const std::vector<float>& p, int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(at, _mm512_set1_epi32(o)), p.data(), 4)); };
    dist = sel(in, mix(mix(g(d, 0), g(d, 1), fx), mix(g(d, W), g(d, W + 1), fx), fy), F(400.f));
    when = sel(in, g(s, 0), F(2.f));
  }
};
