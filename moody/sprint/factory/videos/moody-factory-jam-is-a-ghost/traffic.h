/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The traffic. Every driver repeats what the car ahead did, a moment later and a car length further back (Newell's car-following
 * rule), so a dip in speed runs backward through the row. Each scene is a table of speeds summed to places once. */
#pragma once
#include "things.h"

constexpr float AROUND = 6.2831853f * RING;

/** How much of its speed a driver gives up: down from `on` within `down`, held, and back within `up`. */
inline float dip(float t, float on, float down, float hold, float up) { return smooth1(on, on + down, t) * (1 - smooth1(on + down + hold, on + down + hold + up, t)); }

/** Places, brake lamps, and the dip of the nose of `n` cars over time. */
struct Traffic {
  static constexpr float STEP = 1.f / 120;
  int n = 0; float from = 0; int steps = 0;
  std::vector<float> s, v, lamp, nose;
  template <class Speed> void build(int cars, float t0, float t1, const std::vector<float>& start, Speed speed, const std::vector<char>& dark = {}) {
    n = cars; from = t0; steps = int((t1 - t0) / STEP) + 2;
    for (auto* x : {&s, &v, &lamp, &nose}) x->assign(size_t(n) * steps, 0);
    for (int i = 0; i < n; ++i) {
      float at = start[i], l = 0, p = 0, dp = 0, was = speed(i, t0);
      for (int k = 0; k < steps; ++k) {
        float now = speed(i, t0 + k * STEP), a = (now - was) / STEP; was = now; at += now * STEP;
        bool lit = (a < -.9f || now < .25f) && (dark.empty() || !dark[i]);
        l += ((lit ? 1.f : 0.f) - l) * (lit ? .22f : .10f);
        dp += ((-a * .017f - p) * 170 - dp * 13) * STEP; p += dp * STEP;
        size_t o = size_t(i) * steps + k; s[o] = at; v[o] = now; lamp[o] = l; nose[o] = p;
      }
    }
  }
  float get(const std::vector<float>& x, int i, float t) const { float k = std::clamp((t - from) / STEP, 0.f, steps - 1.01f); int j = int(k); size_t o = size_t(i) * steps + j; return lerp(x[o], x[o + 1], k - j); }
  /** The smallest space between two bumpers over the whole table; `closed` joins the last car to the first. */
  float tightest(bool closed) const {
    float m = 1e9f;
    for (int k = 0; k < steps; ++k) for (int i = closed ? 0 : 1; i < n; ++i) m = std::min(m, (i ? s[size_t(i - 1) * steps + k] : s[size_t(n - 1) * steps + k] + AROUND) - s[size_t(i) * steps + k] - LONG);
    return m;
  }
};
inline P2 ring_at(float s, float r = RING) { return {r * std::cos(s / RING), -r * std::sin(s / RING)}; }
inline P2 ring_dir(float s) { return {-std::sin(s / RING), -std::cos(s / RING)}; }
