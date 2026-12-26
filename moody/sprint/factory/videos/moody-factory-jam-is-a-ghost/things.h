/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The things of the set as meshes: a toy car, two trees, dry grass, a lamp post. Shapes are distances, turned into skins once. */
#pragma once
#include <functional>
#include "raster.h"

enum Mat { BODY = 1, WHEEL, TRIM, TAIL, HEAD, TIP, GRASS, TRUNK, LEAF, POST, BULB, SKIN, EYE, MOUTH };

using Field = std::function<float(P3)>;
inline float box(P3 p, float a, float b, float c, float r) {
  P3 q{std::fabs(p.x) - a + r, std::fabs(p.y) - b + r, std::fabs(p.z) - c + r};
  P3 o{std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)};
  return len(o) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r;
}
inline float weld(float a, float b, float k) { float h = std::max(k - std::fabs(a - b), 0.f) / k; return std::min(a, b) - h * h * k * .25f; }
inline float carve(float a, float b, float k) { return -weld(-a, b, k); }
inline float stick(P3 p, P3 a, P3 b, float r0, float r1) { P3 d = b - a, q = p - a; float h = clamp01(dot(q, d) / dot(d, d)); return len(q - d * h) - lerp(r0, r1, h); }

/** The skin of a distance field by surface nets: one corner in each cell the surface crosses, pulled onto it. */
inline Mesh skin(const Field& f, P3 lo, P3 hi, float c, int mat) {
  Mesh m; m.mat = mat;
  int nx = int((hi.x - lo.x) / c) + 2, ny = int((hi.y - lo.y) / c) + 2, nz = int((hi.z - lo.z) / c) + 2;
  std::vector<float> d(size_t(nx) * ny * nz); std::vector<int> id(d.size(), -1);
  auto at = [&](int i, int j, int k) { return (size_t(k) * ny + j) * nx + i; };
  auto pt = [&](float i, float j, float k) { return P3{lo.x + i * c, lo.y + j * c, lo.z + k * c}; };
  for (int k = 0; k < nz; ++k) for (int j = 0; j < ny; ++j) for (int i = 0; i < nx; ++i) d[at(i, j, k)] = f(pt(i, j, k));
  auto grad = [&](P3 p) { float e = c * .12f; return P3{f(p + P3{e, 0, 0}) - f(p - P3{e, 0, 0}), f(p + P3{0, e, 0}) - f(p - P3{0, e, 0}), f(p + P3{0, 0, e}) - f(p - P3{0, 0, e})}; };
  for (int k = 0; k + 1 < nz; ++k) for (int j = 0; j + 1 < ny; ++j) for (int i = 0; i + 1 < nx; ++i) {
    int in = 0; for (int q = 0; q < 8; ++q) in += d[at(i + (q & 1), j + (q >> 1 & 1), k + (q >> 2))] < 0;
    if (in == 0 || in == 8) continue;
    P3 p = pt(i + .5f, j + .5f, k + .5f);
    for (int q = 0; q < 5; ++q) { P3 n = unit(grad(p)); p = p - n * std::clamp(f(p), -c * .5f, c * .5f); }
    id[at(i, j, k)] = int(m.v.size()); m.v.push_back({p, unit(grad(p)), p.x, p.y});
  }
  for (int k = 1; k + 1 < nz; ++k) for (int j = 1; j + 1 < ny; ++j) for (int i = 1; i + 1 < nx; ++i) {
    bool a = d[at(i, j, k)] < 0;
    if (a != (d[at(i + 1, j, k)] < 0)) m.quad(id[at(i, j, k)], id[at(i, j - 1, k)], id[at(i, j - 1, k - 1)], id[at(i, j, k - 1)]);
    if (a != (d[at(i, j + 1, k)] < 0)) m.quad(id[at(i, j, k)], id[at(i - 1, j, k)], id[at(i - 1, j, k - 1)], id[at(i, j, k - 1)]);
    if (a != (d[at(i, j, k + 1)] < 0)) m.quad(id[at(i, j, k)], id[at(i - 1, j, k)], id[at(i - 1, j - 1, k)], id[at(i, j - 1, k)]);
  }
  return m;
}

constexpr float RING = 25.f, HALF = 2.9f;  ///< The middle of the road from the middle of the ring, and half its width.
constexpr float LONG = 4.2f;  ///< A car from bumper to bumper, in meters.

/** The toy car, nose along +x: enamel shell with glass drawn on it later, fat wheels, cream bumpers, lamps that wrap the corners. */
struct CarKit {
  std::vector<Mesh> parts, robot;
  explicit CarKit(float c) {
    Field shell = [](P3 p) {
      float y = std::fabs(p.y), taper = 1 - .05f * smooth1(.9f, 2.f, std::fabs(p.x));
      float low = box({p.x, p.y / taper, p.z - .60f}, 2.0f, .94f, .32f, .29f);
      float arch = 1e9f;
      for (float x : {-1.24f, 1.24f}) low = weld(low, len(P3{p.x - x, (y - .74f) * 1.2f, p.z - .48f}) - .46f, .12f);
      float lift = clamp01((p.z - .85f) / .6f), nose = p.x + .28f - .10f * lift;
      float cab = box({nose / (1 - .30f * lift), p.y / (1 - .17f * lift), p.z - 1.02f}, 1.26f, .83f, .46f, .26f) * .8f;
      low = weld(low, cab, .16f);
      for (float x : {-1.24f, 1.24f}) arch = std::min(arch, std::max(std::hypot(p.x - x, p.z - .38f) - .46f, .62f - y));
      return carve(low, arch, .11f);
    };
    parts.push_back(skin(shell, {-2.3f, -1.25f, .1f}, {2.3f, 1.25f, 1.7f}, c, BODY));
    Field wheels = [](P3 p) {
      float r = std::hypot(std::fabs(p.x) - 1.24f, p.z - .37f), y = std::fabs(std::fabs(p.y) - .84f);
      P2 q{r - .27f, y - .06f};
      float d = std::hypot(std::max(q.x, 0.f), std::max(q.y, 0.f)) + std::min(std::max(q.x, q.y), 0.f) - .10f;
      return carve(d, std::max(r - .19f, .115f - y), .05f);
    };
    parts.push_back(skin(wheels, {-1.8f, -1.1f, -.1f}, {1.8f, 1.1f, .85f}, std::min(c, .1f), WHEEL));
    Field trim = [](P3 p) {
      float x = std::fabs(p.x) - 2.0f - (-.10f) * smooth1(.4f, .95f, std::fabs(p.y));
      return box({x, p.y, p.z - .43f}, .11f, .86f, .105f, .10f);
    };
    parts.push_back(skin(trim, {-2.3f, -1.3f, .2f}, {2.3f, 1.3f, .7f}, std::min(c, .08f), TRIM));
    // A mirror as small as this only smudges the door with its shade.
    Field mirror = [](P3 p) { return len(P3{(p.x - .60f) * 1.3f, std::fabs(p.y) - .97f, (p.z - .99f) * 1.2f}) - .09f; };
    parts.push_back(skin(mirror, {.4f, -1.2f, .8f}, {.8f, 1.2f, 1.2f}, std::min(c, .08f), TRIM)); parts.back().shades = false;
    auto lamp = [&](float x, float y, float a, float b, float h, float z, int mat) {
      return skin([=](P3 p) { P3 q{(p.x - x) / a, (std::fabs(p.y) - y) / b, (p.z - z) / h}; float l = std::pow(std::pow(std::fabs(q.x), 3.f) + std::pow(std::fabs(q.y), 3.f) + std::pow(std::fabs(q.z), 3.f), .3333f); return (l - 1) * std::min({a, b, h}); },
                  {x - a - .1f, -1.2f, z - h - .1f}, {x + a + .1f, 1.2f, z + h + .1f}, std::min(c, .06f), mat);
    };
    parts.push_back(lamp(-1.90f, .67f, .17f, .225f, .15f, .765f, TAIL));
    parts.push_back(lamp(1.90f, .62f, .125f, .20f, .135f, .69f, HEAD));
    Field mast = [](P3 p) { return std::min({len(P3{p.x + .35f, p.y, (p.z - 1.5f) * 1.7f}) - .30f, stick(p, {-.35f, 0, 1.5f}, {-.75f, 0, 2.5f}, .045f, .03f)}); };
    robot.push_back(skin(mast, {-1.1f, -.5f, 1.2f}, {.2f, .5f, 2.7f}, .06f, TRIM));
    Field tip = [](P3 p) { return len(p - P3{-.77f, 0, 2.56f}) - .15f; };
    robot.push_back(skin(tip, {-1.f, -.3f, 2.3f}, {-.5f, .3f, 2.8f}, .05f, TIP));
  }
};

/** Where a car is and what it feels: a place, a heading, the dip of its nose, and its lamps. */
struct Car {
  P2 at, dir{0, 1};
  float pitch = 0, squash = 0, brake = 0, beam = 0, roll = 0;
  P3 paint{.8f, .8f, .8f};
  bool robot = false;
  int seed = 0;
};
inline void place(const std::vector<Mesh>& kit, const Car& c, int number, std::vector<Mesh>& out) {
  float sp = std::sin(c.pitch), cp = std::cos(c.pitch);
  P3 f{c.dir.x, c.dir.y, 0}, l{-c.dir.y, c.dir.x, 0};
  for (const Mesh& m : kit) {
    out.push_back(m); Mesh& o = out.back(); o.obj = number;
    bool still = m.mat == WHEEL;
    for (Vert& v : o.v) {
      P3 p = v.p, n = v.n;
      if (!still) {
        p.z *= 1 - c.squash; p.x *= 1 + c.squash * .35f; p.y *= 1 + c.squash * .5f;
        float z = p.z - .4f; p = {p.x * cp + z * sp, p.y, z * cp - p.x * sp + .4f};
        n = {n.x * cp + n.z * sp, n.y, n.z * cp - n.x * sp};
      }
      v.p = P3{c.at.x, c.at.y, 0} + f * p.x + l * p.y + P3{0, 0, p.z};
      v.n = f * n.x + l * n.y + P3{0, 0, n.z};
    }
  }
}

/** A tree of leaf clumps on a leaning trunk, seen mostly from above. */
inline std::vector<Mesh> tree(P2 at, float r, int seed) {
  std::vector<P3> c; std::vector<float> s;
  for (int i = 0; i < 13; ++i) {
    float a = i * 2.4f + rnd(seed, i), q = std::sqrt((i + .3f) / 13.f) * r * .74f;
    c.push_back({at.x + std::cos(a) * q, at.y + std::sin(a) * q, r * (1.25f - .55f * q / r) + rnd(seed, i + 40) * .5f}); s.push_back(r * (.36f + .16f * rnd(seed, i + 20)));
  }
  Field leaf = [=](P3 p) {
    float d = 1e9f; for (size_t i = 0; i < c.size(); ++i) d = weld(d, len(p - c[i]) - s[i], .25f);
    return d + .16f * std::sin(p.x * 3.1f + seed) * std::sin(p.y * 3.4f) * std::sin(p.z * 3.7f) + .07f * std::sin(p.x * 7.3f) * std::sin(p.y * 6.7f + 1) * std::sin(p.z * 7.9f);
  };
  Field wood = [=](P3 p) { return stick(p, {at.x + .3f, at.y - .5f, -.1f}, {at.x, at.y, r}, .38f, .2f); };
  return {skin(leaf, {at.x - r * 1.5f, at.y - r * 1.5f, .3f}, {at.x + r * 1.5f, at.y + r * 1.5f, r * 2.2f}, .24f, LEAF), skin(wood, {at.x - 1.2f, at.y - 1.4f, -.2f}, {at.x + 1.2f, at.y + .8f, r + .4f}, .2f, TRUNK)};
}

/** The lay-by at the foot of the ring: how far from the middle of the ring its outer edge runs, `turn` radians from the street
 * lamp. It is widest around the lamp, and both ends run out along the road. */
constexpr float LAYBY_FROM = .14f, LAYBY_TO = .86f, LAYBY_DEEP = 6.0f;
inline float layby(float turn) { return RING + HALF + LAYBY_DEEP * (1 - smooth1(LAYBY_FROM, LAYBY_TO, std::fabs(turn))); }

/** Tufts of dry grass where the road is not, thicker near the trees. */
inline Mesh grass(float ring, float half, const std::vector<P2>& trees) {
  Mesh m; m.mat = GRASS;
  for (int i = 0; i < 2600; ++i) {
    P2 p{(rnd(i, 1) - .5f) * 90, (rnd(i, 2) - .5f) * 104};
    float r = len(p), near = 1e9f; for (P2 t : trees) near = std::min(near, len(p - t));
    if (std::fabs(r - ring) < half + .5f || (near > 7 && rnd(i, 3) > .42f) || (std::fabs(p.x) < 11 && std::fabs(p.y - 1) < 6) || (p.y < 0 && r > ring && r < layby(std::atan2(p.x, -p.y)) + .6f)) continue;
    int blades = 5 + int(rnd(i, 4) * 6);
    for (int b = 0; b < blades; ++b) {
      float a = 6.283f * rnd(i, 10 + b), h = (.35f + .55f * rnd(i, 30 + b)) * (near < 7 ? 1.25f : 1.f), w = .035f + .03f * rnd(i, 50 + b), out = .25f + .5f * rnd(i, 70 + b);
      P3 d{std::cos(a), std::sin(a), 0}, s{-d.y * w, d.x * w, 0}, o{p.x + d.x * .07f, p.y + d.y * .07f, 0};
      int k = int(m.v.size()); P3 n = unit(P3{d.x * .4f, d.y * .4f, 1});
      P3 mid = o + d * (h * out * .4f) + P3{0, 0, h * .62f}, tip = o + d * (h * out) + P3{0, 0, h * .9f};
      float tone = rnd(i, 5) * .7f + rnd(i, 90 + b) * .3f;
      m.v.push_back({o - s, n, 0, tone}); m.v.push_back({o + s, n, 0, tone}); m.v.push_back({mid + s * .8f, n, .6f, tone}); m.v.push_back({mid - s * .8f, n, .6f, tone}); m.v.push_back({tip, n, 1, tone});
      m.quad(k, k + 1, k + 2, k + 3); for (int q : {k + 3, k + 2, k + 4}) m.t.push_back(q);
    }
  }
  return m;
}
/** The street lamp that the last ghost sleeps under; its head hangs `reach` to the left of the pole. */
inline std::vector<Mesh> lamp_post(P2 at, float reach) {
  Field pole = [=](P3 q) {
    P3 p = q - P3{at.x, at.y, 0};
    float d = weld(stick(p, {0, 0, 0}, {0, 0, 3.6f}, .10f, .07f), std::max(std::hypot(p.x, p.y) - .22f, p.z - .32f) - .04f, .09f);
    d = weld(d, stick(p, {0, 0, 3.6f}, {-reach * .5f, 0, 4.15f}, .07f, .06f), .1f); d = weld(d, stick(p, {-reach * .5f, 0, 4.15f}, {-reach, 0, 4.0f}, .06f, .06f), .1f);
    P3 s = p - P3{-reach, 0, 3.86f};
    return std::min(d, std::max(len(P3{s.x, s.y, s.z * 1.5f}) - .42f, -s.z));
  };
  Field bulb = [=](P3 p) { return len(p - P3{at.x - reach, at.y, 3.83f}) - .24f; };
  return {skin(pole, {at.x - reach - .7f, at.y - .6f, -.1f}, {at.x + .5f, at.y + .6f, 4.5f}, .03f, POST), skin(bulb, {at.x - reach - .4f, at.y - .4f, 3.4f}, {at.x - reach + .4f, at.y + .4f, 4.2f}, .07f, BULB)};
}
