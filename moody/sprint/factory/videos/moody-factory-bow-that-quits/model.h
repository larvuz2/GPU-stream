/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The shoe, its laces, a leg, and a leaf, in centimeters: x to the right, y toward the toes, z up, the sole on 0. */
#pragma once
#include "raster.h"

enum Mat { GROUND = 0, CANVAS = 1, RUBBER, LACE, TIP, CLOTH, SOCK, LEAF, GHOST, RUNG, DOOR };

/** Smooth through a table of (place, value). */
inline float table(const std::vector<P2>& k, float x) {
  if (x <= k[0].x) return k[0].y;
  for (size_t i = 1; i < k.size(); ++i)
    if (x <= k[i].x) {
      float h = k[i].x - k[i - 1].x, t = (x - k[i - 1].x) / h;
      auto slope = [&](size_t j) { return j == 0 || j + 1 == k.size() ? 0.f : (k[j + 1].y - k[j - 1].y) / (k[j + 1].x - k[j - 1].x); };
      float a = slope(i - 1) * h, b = slope(i) * h, t2 = t * t, t3 = t2 * t;
      return k[i - 1].y * (2 * t3 - 3 * t2 + 1) + a * (t3 - 2 * t2 + t) + k[i].y * (3 * t2 - 2 * t3) + b * (t3 - t2);
    }
  return k.back().y;
}
constexpr float HEEL = -14, TOE = 15, SOLE = 2.3f, CORD = .36f, KNOT = .4f;
/** Half as wide as the sole at `y`, its middle line (the big toe is on +x), and the height of the upper above the sole. */
inline float half_wide(float y) {
  static const std::vector<P2> k{{-14, 3.5}, {-10, 3.9}, {-4, 3.7}, {2, 4.4}, {7, 5.1}, {11, 4.9}, {15, 4.0}};
  float e = y > 9 ? (y - 9) / (TOE - 9) : y < -10 ? (-10 - y) / 4 : 0;
  return table(k, y) * std::pow(std::max(0.f, 1 - std::pow(std::min(e, 1.f), 2.3f)), 1 / 2.3f);
}
inline float middle(float y) { return .9f * std::pow(clamp01((y - 1) / 14), 1.4f); }
inline float high(float y) {
  static const std::vector<P2> k{{-5, 7.2}, {-2, 7.0}, {1, 6.3}, {4, 5.1}, {7.5, 3.9}, {11, 3.1}, {15, 2.6}};
  float e = y > 10.5f ? (y - 10.5f) / (TOE - 10.5f) : 0;
  return table(k, y) * std::pow(std::max(0.f, 1 - std::pow(std::min(e, 1.f), 2.6f)), 1 / 2.6f);
}
/** Half of the gap that the tongue fills, between the two rows of eyelets. */
inline float gap(float y) { return 1.0f + .06f * (9 - y) * .8f; }
/** The top of the shoe over a place of the ground, 0 beside it. */
inline float top_of(float x, float y) {
  if (y <= HEEL || y >= TOE) return 0;
  float w = half_wide(y), q = std::fabs(x - middle(y));
  if (q >= w) return 0;
  float a = std::min(1.f, q / (w * .95f)), z = SOLE + high(y) * std::pow(std::max(0.f, 1 - std::pow(a, 2.5f)), 1 / 2.5f);
  if (y < -4) z = std::max(z, SOLE + 6.f);
  return z + 3.3f * smooth1(-1.5f, -5.6f, y);
}

/** A round cord along points; the ends are closed. `u` runs once around, `v` along it in centimeters from `v0`. */
inline Mesh tube(const std::vector<P3>& c, float r0, int mat, int obj, float v0 = 0, int sides = 12, float cap0 = 1, float cap1 = 1, float r1 = -1) {
  Mesh m; m.mat = mat; m.obj = obj;
  if (r1 < 0) r1 = r0;
  int n = int(c.size());
  P3 side{};
  float s = v0, total = 0;
  for (int i = 1; i < n; ++i) total += len(c[i] - c[i - 1]);
  for (int i = 0; i < n; ++i) {
    P3 way = unit(c[std::min(i + 1, n - 1)] - c[std::max(i - 1, 0)]);
    if (!i) side = unit(cross(way, std::fabs(way.z) < .9f ? P3{0, 0, 1} : P3{0, 1, 0}));
    side = unit(side - way * dot(side, way));
    P3 up = cross(side, way);
    if (i) s += len(c[i] - c[i - 1]);
    float a = (s - v0), b = total - a, r = lerp(r0, r1, a / std::max(total, .01f));
    auto dome = [&](float q, float on) { return on > 0 ? std::sqrt(clamp01(1 - sq1(1 - std::min(1.f, q / (r * on))))) : 1.f; };
    r *= std::min(dome(a, cap0), dome(b, cap1));
    for (int j = 0; j <= sides; ++j) {
      float f = j * 6.2831853f / sides;
      P3 d = side * std::cos(f) + up * std::sin(f);
      m.v.push_back({c[i] + d * r, d, float(j) / sides, s});
    }
    if (i) for (int j = 0; j < sides; ++j) { int q = i * (sides + 1) + j; m.quad(q, q + 1, q - sides, q - sides - 1); }
  }
  return m;
}
/** Smooth through knots, `step` between points. */
inline std::vector<P3> through(const std::vector<P3>& k, float step = .15f) {
  std::vector<P3> out;
  for (size_t i = 0; i + 1 < k.size(); ++i) {
    P3 a = i ? k[i - 1] : k[0] * 2 - k[1], b = k[i], c = k[i + 1], d = i + 2 < k.size() ? k[i + 2] : c * 2 - b;
    // Knots at uneven gaps: the centripetal form keeps cords from kinking.
    auto pace = [](P3 p, P3 q) { return std::sqrt(std::max(len(q - p), 1e-4f)); };
    float t0 = 0, t1 = t0 + pace(a, b), t2 = t1 + pace(b, c), t3 = t2 + pace(c, d);
    int n = std::max(1, int(len(c - b) / step + .5f));
    for (int j = 0; j < n + (i + 2 == k.size()); ++j) {
      float t = lerp(t1, t2, float(j) / n);
      auto mixp = [&](P3 p, P3 q, float u, float v) { return p * ((v - t) / (v - u)) + q * ((t - u) / (v - u)); };
      P3 A1 = mixp(a, b, t0, t1), A2 = mixp(b, c, t1, t2), A3 = mixp(c, d, t2, t3);
      out.push_back(mixp(mixp(A1, A2, t0, t2), mixp(A2, A3, t1, t3), t1, t2));
    }
  }
  return out;
}

/** The left shoe without its bow: sole, upper, collar, rungs of lace. The right one is its mirror. */
inline std::vector<Mesh> shoe() {
  std::vector<Mesh> all;
  auto along = [](float t) { return lerp(HEEL, TOE, .5f - .5f * std::cos(t * 3.14159265f)) * .55f + lerp(HEEL, TOE, t) * .45f; };
  {  // The sole: once around the outline, from the ground up over its edge.
    Mesh m; m.mat = RUBBER; m.obj = 1;
    const int n = 220;
    const P2 rim[] = {{-.5f, 0}, {-.12f, .05f}, {0, .35f}, {.06f, .9f}, {.06f, 1.5f}, {.0f, 2.1f}, {-.1f, 2.3f}, {-.28f, 2.36f}, {-.6f, 2.3f}};
    std::vector<P2> line;
    for (int i = 0; i < n; ++i) { float y = along(float(i) / n); line.push_back({middle(y) - half_wide(y), y}); }
    for (int i = 0; i < n; ++i) { float y = along(1 - float(i) / n); line.push_back({middle(y) + half_wide(y), y}); }
    float around = 0;
    int N = int(line.size());
    for (int i = 0; i <= N; ++i) {
      P2 a = line[(i + N - 1) % N], b = line[i % N], c = line[(i + 1) % N], w = c - a;
      float l = std::max(len(w), 1e-5f);
      P2 out{-w.y / l, w.x / l};
      if (i) around += len(b - a);
      for (P2 q : rim) m.v.push_back({{b.x + out.x * q.x, b.y + out.y * q.x, q.y}, {}, around, q.y});
      if (i) for (int j = 0; j < 8; ++j) { int q = i * 9 + j; m.quad(q, q + 1, q - 8, q - 9); }
    }
    m.normals({1, 0, 1.6f});
    all.push_back(m);
  }
  auto rim_z = [](float y) { static const std::vector<P2> k{{-14, 6.6}, {-12.5, 6.3}, {-9, 5.3}, {-6, 6.2}, {-4, 7.3}}; return table(k, y); };
  auto rim_x = [](float y) { return half_wide(y) * .70f; };
  {  // The upper: from the sole over the top to the other side, open around the ankle.
    Mesh m; m.mat = CANVAS; m.obj = 2;
    const int n = 170, h = 60;
    for (int i = 0; i <= n; ++i) {
      float y = along(std::min(.9995f, std::max(.0005f, float(i) / n))), w = half_wide(y) * .95f, H = high(y), o = smooth1(-3.4f, -5.0f, y), c = middle(y);
      for (int j = -h; j <= h; ++j) {
        float t = 1 - std::fabs(float(j) / h), a = t * 1.5707963f;  // 0 at the sole, 1 in the middle
        P3 closed{w * std::pow(std::max(0.f, std::cos(a)), .8f), 0, H * std::pow(std::sin(a), .8f)};
        float g = gap(y), on = smooth1(-4.4f, -3.4f, y) * (1 - smooth1(8.8f, 9.8f, y));
        closed.z += .26f * on * smooth1(g - .12f, g + .12f, closed.x) - .3f * on * (1 - smooth1(g - .12f, g + .12f, closed.x));
        P3 open;
        float rx = rim_x(y), rz = rim_z(y), endcap = clamp01((y - HEEL) / 1.2f); rz *= .6f + .4f * std::sqrt(endcap);
        if (t < .72f) { float b = t / .72f * 1.5707963f; open = {rx + (w - rx) * std::pow(std::max(0.f, std::cos(b)), .8f), 0, rz * std::pow(std::sin(b), .8f)}; }
        else { float b = (t - .72f) / .28f; open = {rx * (1 - b * .9f), 0, rz - std::min(1.f, b * 3) * 5.f}; }
        P3 p = lerp(closed, open, o);
        float x = j < 0 ? -p.x : p.x;
        m.v.push_back({{c + x, y, SOLE + p.z}, {}, x, y});
        if (i && j > -h) { int q = int(m.v.size()) - 1, d = 2 * h + 1; m.quad(q, q - 1, q - d - 1, q - d); }
      }
    }
    m.normals({1, 0, 1.f});
    all.push_back(m);
  }
  {  // A padded collar on the rim.
    std::vector<P3> c;
    for (int i = 0; i <= 40; ++i) { float y = lerp(-3.7f, -13.5f, i / 40.f); c.push_back({middle(y) - rim_x(y), y, SOLE + rim_z(y) - 1.3f * std::max(0.f, 1 - i / 4.f)}); }
    for (int i = 0; i <= 12; ++i) { float a = i / 12.f * 3.14159f; float r = rim_x(-13.5f); c.push_back({-r * std::cos(a), -13.5f - .1f * std::sin(a), SOLE + rim_z(-13.5f)}); }
    for (int i = 0; i <= 40; ++i) { float y = lerp(-13.5f, -3.7f, i / 40.f); c.push_back({middle(y) + rim_x(y), y, SOLE + rim_z(y) - 1.3f * std::max(0.f, (i - 36) / 4.f)}); }
    all.push_back(tube(through(c, .4f), .42f, CLOTH, 3, 0, 10));
  }
  {  // The tongue stands up behind the knot.
    Mesh m; m.mat = CANVAS; m.obj = 4;
    for (int i = 0; i <= 16; ++i) for (int j = -8; j <= 8; ++j) {
      float t = i / 16.f, x = j / 8.f * (1.35f + .95f * smooth1(0, .7f, t)) * std::sqrt(std::max(.02f, 1 - std::pow(t, 6.f)));
      m.v.push_back({{x, lerp(-1.8f, -4.6f, t), SOLE + 6.35f + 2.3f * t - x * x * .10f}, {}, x * 10 + 100, t * 4});
      if (i && j > -8) { int q = int(m.v.size()) - 1; m.quad(q, q - 1, q - 18, q - 17); }
    }
    m.normals({1, 0, 5.f});
    all.push_back(m);
  }
  for (float y : {8.1f, 6.4f, 4.7f, 3.0f}) {  // Straight rungs of lace.
    float g = gap(y) + .75f, z = SOLE + high(y);
    std::vector<P3> c;
    for (int i = -12; i <= 12; ++i) { float q = i / 12.f; c.push_back({middle(y) + q * g, y + .05f * q, z + .52f - .9f * std::pow(std::fabs(q), 5.f) - .08f * q * q}); }
    all.push_back(tube(c, CORD, RUNG, 5, y * 3, 12));
  }
  return all;
}

/** Moves a mesh of the shoe into the street. */
struct Pose {
  P3 at;                 ///< where the middle of the sole stands
  float yaw = 0, pitch = 0, roll = 0, scale = 1, squash = 1, side = 1;  ///< `side` -1 is the right shoe; `pitch` over 0 lifts the heel, under 0 the toes
  P3 point(P3 p, bool turn_only = false) const {
    p.x *= side;
    if (!turn_only) p.z *= squash;
    // The foot rolls over its ball or over its heel.
    float py = pitch > 0 ? 8.5f : -11.5f, c = std::cos(pitch), s = std::sin(pitch);
    float y = turn_only ? p.y : p.y - py, z = p.z;
    p.y = y * c + z * s + (turn_only ? 0 : py); p.z = -y * s + z * c;
    float rc = std::cos(roll), rs = std::sin(roll), x = p.x;
    p.x = x * rc + p.z * rs; p.z = -x * rs + p.z * rc;
    float yc = std::cos(yaw), ys = std::sin(yaw); x = p.x;
    p.x = x * yc - p.y * ys; p.y = x * ys + p.y * yc;
    if (turn_only) return p;
    return p * scale + at;
  }
  /** A cord that is given in shoe places, where +x is the viewer's right on both feet. */
  P3 cord(P3 p) const { p.x *= side; return point(p); }
  Mesh move(const Mesh& m, int add) const {
    Mesh o = m; o.obj += add;
    for (Vert& v : o.v) { v.p = point(v.p); v.n = point(v.n, true); v.u *= side; }
    return o;
  }
};

/** A leaf with a rib, lying on 0, about `size` long. */
inline Mesh leaf(float size, float curl, int seed) {
  Mesh m; m.mat = LEAF; m.obj = 9;
  for (int i = 0; i <= 18; ++i) for (int j = -6; j <= 6; ++j) {
    float t = i / 18.f, q = j / 6.f;
    float w = .40f * std::pow(std::sin(std::pow(t, .72f) * 3.14159f), .8f) * (1 - .10f * ((i % 3) == 0)) + .012f;
    if (t < .1f) w = .014f;
    float x = q * w, y = t - .5f;
    m.v.push_back({{x * size, y * size, size * (curl * (x * x * 1.3f + y * y * .5f) + .03f + .02f * std::sin(t * 9 + seed))}, {}, q + 10 * (seed % 5), t});
    if (i && j > -6) { int k = int(m.v.size()) - 1; m.quad(k, k - 1, k - 14, k - 13); }
  }
  m.normals();
  for (Vert& v : m.v) if (v.n.z < 0) v.n = v.n * -1;
  return m;
}
