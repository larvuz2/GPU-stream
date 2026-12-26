/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The lace: two strands with a fixed number of points, in shoe places where +x is the viewer's right, as named shapes that turn into each other.
 * Every crossing has its own height here. `bow` with `turn` 0 lies across the shoe (the strong knot), with a quarter turn along it (the weak one).
 */
#pragma once
#include "model.h"

constexpr int BEADS = 170;
constexpr float LONG = 31, KY = .6f, QUARTER = 1.5707963f;
using Strand = std::vector<P3>;
struct Lace { Strand a, b; };  ///< `a` comes out of the viewer's left eyelet, `b` out of the right one.
struct Bow {
  float turn = 0, loop_a = 1, loop_b = 1, loose = 0, lift = 0, whip = 0, phase = 0, nod = 0;
};
inline float knot_z() { return SOLE + high(KY) + .1f; }

/** The points at even gaps along the whole length of the lace; a path that is too short goes straight on. */
inline Strand even(std::vector<P3> c) {
  float l = 0;
  for (size_t i = 1; i < c.size(); ++i) l += len(c[i] - c[i - 1]);
  if (l < LONG) { P3 way = unit(c.back() - c[c.size() - 4]); c.push_back(c.back() + way * (LONG - l + .1f)); }
  Strand s; s.reserve(BEADS);
  size_t i = 1; float gone = 0;
  for (int k = 0; k < BEADS; ++k) {
    float want = LONG * k / (BEADS - 1);
    while (i + 1 < c.size() && gone + len(c[i] - c[i - 1]) < want) { gone += len(c[i] - c[i - 1]); ++i; }
    float g = len(c[i] - c[i - 1]);
    s.push_back(lerp(c[i - 1], c[i], g > 1e-6f ? clamp01((want - gone) / g) : 0));
  }
  return s;
}
/** Keeps a strand on or above the shoe and the street. */
inline void rest(Strand& s, float side, int from = 8) {
  for (int i = from; i < BEADS; ++i) s[i].z = std::max(s[i].z, top_of(s[i].x * side, s[i].y) + CORD * .9f);
  for (int k = 0; k < 8; ++k) for (int i = from; i + 1 < BEADS; ++i) s[i].z = std::max(s[i].z, (s[i - 1].z + s[i + 1].z) * .5f - .02f);
}
/** Lays a path given from above over the shoe and down its side, like a cord that has weight. */
inline Strand drape(const std::vector<P2>& k, float side, float over = 0) {
  std::vector<P3> c;
  for (P2 p : k) c.push_back({p.x, p.y, 0});
  Strand s = even(through(c));
  for (P3& p : s) p.z = top_of(p.x * side, p.y) + CORD;
  Strand base = s;
  for (int n = 0; n < 260; ++n) for (int i = 1; i + 1 < BEADS; ++i) s[i].z = std::max(base[i].z, (s[i - 1].z + s[i + 1].z) * .5f - .012f);
  s[0].z -= 1.0f; s[1].z -= .55f; s[2].z -= .2f;
  for (int i = 1; i < BEADS; ++i) s[i].z += over * std::exp(-sq1(float(i) - 30) / 200);
  return s;
}

inline Strand bow_strand(const Bow& w, bool second, float side) {
  struct K { float x, y, z, turn; int part; };  // part: 0 below, 1 knot, 2 loop, 3 tail
  static const std::vector<K> A{
    {-2.17f, -.35f, -1.0f, 0, 0}, {-2.0f, -.33f, .12f, 0, 0}, {-1.2f, -.12f, .18f, 0, 0}, {-.1f, .1f, .22f, .1f, 0}, {.62f, .42f, .35f, .8f, 1}, {.45f, .82f, .62f, 1, 1}, {-.35f, .52f, .75f, 1, 1},
    {-1.5f, 1.05f, 1.05f, 1, 2}, {-3.3f, 1.85f, 1.35f, 1, 2}, {-5.2f, 1.75f, 1.2f, 1, 2}, {-6.25f, .55f, .8f, 1, 2}, {-5.6f, -.75f, .45f, 1, 2}, {-3.6f, -1.05f, .5f, 1, 2}, {-1.5f, -.5f, .62f, 1, 2},
    {-.2f, -.12f, .55f, 1, 1}, {.75f, .55f, .42f, 1, 1}, {1.7f, 1.7f, .42f, 1, 3}, {2.6f, 3.2f, .35f, 1, 3}, {4.0f, 4.7f, .1f, 1, 3}, {5.9f, 5.7f, -.6f, 1, 3}};
  static const std::vector<K> B{
    {2.17f, -.35f, -1.0f, 0, 0}, {2.0f, -.33f, .06f, 0, 0}, {1.2f, -.12f, .0f, 0, 0}, {.1f, -.1f, -.12f, .1f, 0}, {-.5f, -.55f, .2f, .8f, 1}, {-.42f, -.98f, .75f, 1, 1}, {-.12f, -.55f, 1.42f, 1, 1}, {.08f, .2f, 1.62f, 1, 1}, {.2f, .85f, 1.05f, 1, 1}, {.55f, .75f, .5f, 1, 1},
    {1.5f, -.55f, .62f, 1, 2}, {3.4f, -1.15f, .5f, 1, 2}, {5.5f, -.85f, .45f, 1, 2}, {6.25f, .4f, .8f, 1, 2}, {5.3f, 1.65f, 1.2f, 1, 2}, {3.4f, 1.8f, 1.3f, 1, 2}, {1.5f, .95f, 1.0f, 1, 2},
    {.2f, .1f, .68f, 1, 1}, {-.7f, .65f, .4f, 1, 1}, {-1.6f, 1.8f, .42f, 1, 3}, {-2.3f, 3.4f, .35f, 1, 3}, {-3.8f, 5.0f, .1f, 1, 3}, {-5.6f, 6.3f, -.6f, 1, 3}};
  std::vector<P3> c;
  const float l = second ? w.loop_b : w.loop_a;
  for (K k : second ? B : A) {
    float x = k.x, y = k.y, z = k.z;
    if (k.part == 1) { x *= 1 + 1.1f * w.loose; y *= 1 + 1.3f * w.loose; z += .55f * w.loose * z; }
    if (k.part == 2) { float g = lerp(.12f, 1, l); x *= g; y *= lerp(.35f, 1, l); z += w.lift * (std::fabs(k.x) / 6) + w.nod * k.x / 6; y *= 1 + .25f * w.loose; }
    if (k.part == 3) { z += .35f * w.lift * len(P2{k.x, k.y}) / 6; }
    float a = w.turn * k.turn, ca = std::cos(a), sa = std::sin(a);
    float X = x * ca - y * sa, Y = x * sa + y * ca;
    // The loops follow the slope of the foot, and the one toward the ankle leans on the tongue.
    c.push_back({X, KY + Y, knot_z() + z - .34f * Y * (Y > 0 ? 1.f : .4f) - (k.part >= 2 ? .035f * X * X * (1 - .3f * l) : 0)});
  }
  Strand s = even(through(c, .1f));
  if (w.whip > 0)
    for (int i = BEADS * 3 / 4; i < BEADS; ++i) {
      float q = std::max(0.f, i - BEADS * .75f) / (BEADS * .25f), f = w.phase - q * 5.2f, g = w.whip * std::pow(q, 1.3f);
      s[i].z += g * (1.6f * std::sin(f) + 1.0f); s[i].x += g * .8f * std::cos(f * .9f) * (second ? -1 : 1); s[i].y += g * .5f * std::sin(f + 1);
    }
  rest(s, side, 12);
  return s;
}
inline Lace bow(const Bow& w, float side = 1) { return {bow_strand(w, false, side), bow_strand(w, true, side)}; }
/** Fallen open on the street. */
inline Lace open_lace(float side = 1) {
  return {drape({{-2.17f, .25f}, {-3.0f, 1.1f}, {-4.8f, 1.8f}, {-6.7f, .3f}, {-7.6f, 3.2f}, {-6.7f, 6.6f}, {-7.9f, 10.f}, {-7.1f, 13.6f}, {-9.f, 17.f}}, side),
          drape({{2.17f, .25f}, {2.7f, 1.5f}, {4.4f, 2.2f}, {6.4f, .5f}, {7.3f, 3.6f}, {7.0f, 7.f}, {7.9f, 10.6f}, {7.0f, 14.f}, {8.0f, 18.f}}, side)};
}
/** The two strands stand apart, on the way from one cross to the other. */
inline Lace apart(float side = 1) {
  return {drape({{-2.17f, .25f}, {-2.6f, 1.6f}, {-2.7f, 4.f}, {-3.6f, 6.6f}, {-5.6f, 8.6f}, {-7.6f, 11.f}, {-8.3f, 15.f}, {-8.5f, 20.f}}, side),
          drape({{2.17f, .25f}, {2.6f, 1.6f}, {2.7f, 4.f}, {3.6f, 6.6f}, {5.6f, 8.6f}, {7.6f, 11.f}, {8.3f, 15.f}, {8.5f, 20.f}}, side)};
}
/** One large cross; `top` 1 puts the strand from the left over the other, -1 the one from the right. */
inline Lace single_cross(float top, float side = 1) {
  auto one = [&](float m) {
    std::vector<P2> k{{-2.17f, .25f}, {-1.7f, 1.1f}, {0, 3.5f}, {2.2f, 6.2f}, {4.6f, 8.0f}, {6.8f, 9.8f}, {8.0f, 12.6f}, {8.4f, 16.f}, {8.5f, 20.f}};
    for (P2& p : k) p.x *= m;
    Strand s = drape(k, side);
    for (int i = 0; i < BEADS; ++i) {
      P3& p = s[i];
      const float was = p.z; float r = len(P2{p.x, p.y - 3.5f});
      p.z += .62f + (m > 0 ? top : -top) * .46f * std::exp(-r * r / 3.2f) - .62f * smooth1(4, 8, r) - .5f * smooth1(2.6f, 4, r) * (p.y < 2);
      p.z = lerp(was, p.z, smooth1(1, 12, float(i)));
    }
    return s;
  };
  return {one(1), one(-1)};
}
/** From one shape to another: `t` from 0 to 1 for each strand, in an arc `hop` high. */
inline Lace turn_into(const Lace& p, const Lace& q, float ta, float tb, float hop_a, float hop_b) {
  Lace o = p;
  for (int i = 0; i < BEADS; ++i) {
    float free = std::min(1.f, i / 25.f);
    auto go = [&](P3 x, P3 y, float t, float hop) { P3 r = lerp(x, y, t); r.z += hop * free * std::sin(3.14159f * t); return r; };
    o.a[i] = go(p.a[i], q.a[i], ta, hop_a); o.b[i] = go(p.b[i], q.b[i], tb, hop_b);
  }
  return o;
}
/** Cord and plastic tips as surfaces in the street. */
inline void lay_lace(std::vector<Mesh>& out, const Lace& l, const Pose& pose, int obj, int mat = LACE, float thick = CORD) {
  for (int k = 0; k < 2; ++k) {
    Strand s = k ? l.b : l.a;
    for (P3& p : s) p = pose.cord(p);
    int cut = BEADS - 11;
    Strand cord(s.begin(), s.begin() + cut + 1), tip(s.begin() + cut - 1, s.end());
    out.push_back(tube(cord, thick * pose.scale, mat, obj + 6 + k, 0, 14, 0, 1));
    out.push_back(tube(tip, thick * .82f * pose.scale, mat == GHOST ? GHOST : TIP, obj + 8 + k, 0, 12, 1, 1, thick * .66f * pose.scale));
  }
}
