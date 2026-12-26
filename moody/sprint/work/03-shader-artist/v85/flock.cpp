// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/**
 * The picture of V85, a starling murmuration over a reed bed.
 *
 * The flock is a simple model in the manner of Reynolds' boids, with the topological rule Ballerini et al. measured:
 * each bird lines up with its seven nearest neighbors, however far they are. Weak forces keep the whole cloud in the
 * picture, and the turns of the story are given to it as headings. The alarm runs over the model's own neighbor graph,
 * one link at a time, and the lines drawn from the hero end at the seven birds it follows in that run.
 *
 * `flock` writes every frame as raw RGB to standard output; `flock 3 9.5` writes only the frames at those seconds.
 */

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

namespace {

constexpr int W = 1080, H = 1920, FPS = 30, N = 3200, K = 7;
constexpr double SECONDS = 28.0, WARM = 8.0, FOCAL = 1900.0, DT = 1.0 / FPS, PI = 3.14159265358979;

struct V {
  double x = 0, y = 0, z = 0;
  V operator+(V o) const { return {x + o.x, y + o.y, z + o.z}; }
  V operator-(V o) const { return {x - o.x, y - o.y, z - o.z}; }
  V operator*(double s) const { return {x * s, y * s, z * s}; }
};
double dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
double len(V a) { return std::sqrt(dot(a, a)); }
V unit(V a) { return a * (1.0 / std::max(len(a), 1e-9)); }
V mix(V a, V b, double t) { return a * (1 - t) + b * t; }
double clamp01(double t) { return std::clamp(t, 0.0, 1.0); }
double smooth(double a, double b, double t) {
  t = clamp01((t - a) / (b - a));
  return t * t * (3 - 2 * t);
}

struct Frame {
  std::vector<V> p, v, a;
  std::array<int, K> follows;
};

struct Flock {
  std::vector<Frame> frames;
  std::vector<double> alarm;
  std::vector<int> hops;
  int hero = 0, seed_bird = 0;
};

constexpr double ALARM = 15.9, CLIMB = 11.15;

V falcon_at(double t) {
  struct Key {
    double t;
    V p;
  };
  static const Key keys[] = {{13.0, {17, 17, -62}},  {13.7, {4.5, 13.5, -61}}, {14.7, {0, 30, -40}},    {15.9, {9, 46, -8}},
                             {17.0, {-5, 49, 0}},    {18.3, {-24, 50, 10}},    {19.6, {-55, 58, 20}}};
  constexpr int n = 7;
  if (t <= keys[0].t) return keys[0].p;
  for (int i = 0; i + 1 < n; i++) {
    if (t > keys[i + 1].t) continue;
    const double span = keys[i + 1].t - keys[i].t, u = (t - keys[i].t) / span;
    const V p0 = keys[i].p, p1 = keys[i + 1].p;
    const V m0 = (keys[i + 1].p - keys[std::max(i - 1, 0)].p) * (span / (keys[i + 1].t - keys[std::max(i - 1, 0)].t));
    const V m1 = (keys[std::min(i + 2, n - 1)].p - keys[i].p) * (span / (keys[std::min(i + 2, n - 1)].t - keys[i].t));
    const double u2 = u * u, u3 = u2 * u;
    return p0 * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + p1 * (-2 * u3 + 3 * u2) + m1 * (u3 - u2);
  }
  return keys[n - 1].p;
}

/** The nearest `K` birds of each, found through a grid sorted along x. */
void neighbors(const std::vector<V>& p, std::vector<std::array<int, K>>& near) {
  std::vector<std::pair<double, int>> order(N);
  for (int i = 0; i < N; i++) order[i] = {p[i].x, i};
  std::sort(order.begin(), order.end());
#pragma omp parallel for schedule(dynamic, 64)
  for (int s = 0; s < N; s++) {
    const int i = order[s].second;
    std::array<double, K> best;
    best.fill(1e18);
    std::array<int, K> who{};
    auto offer = [&](int o) {
      const int j = order[o].second;
      const V d = p[j] - p[i];
      const double q = dot(d, d);
      if (q >= best[K - 1]) return;
      int at = K - 1;
      while (at > 0 && best[at - 1] > q) {
        best[at] = best[at - 1];
        who[at] = who[at - 1];
        at--;
      }
      best[at] = q;
      who[at] = j;
    };
    for (int o = s - 1; o >= 0; o--) {
      const double dx = order[s].first - order[o].first;
      if (dx * dx >= best[K - 1]) break;
      offer(o);
    }
    for (int o = s + 1; o < N; o++) {
      const double dx = order[o].first - order[s].first;
      if (dx * dx >= best[K - 1]) break;
      offer(o);
    }
    near[i] = who;
  }
}

/** The heading the whole flock is asked for at `t`: right, then back to the left, then slow circles. */
V course(double t) {
  double angle = PI * smooth(3.3, 5.9, t);
  angle += 0.0 * t;
  angle += PI * 0.9 * smooth(12.2, 14.8, t);
  angle += PI * 1.1 * smooth(19.6, 23.5, t);
  return {std::cos(angle), 0, std::sin(angle)};
}

double hash(int x, int y);

Flock simulate() {
  Flock f;
  std::mt19937 rng(85);
  std::normal_distribution<double> gauss(0, 1);
  std::vector<V> p(N), v(N), a(N);
  for (int i = 0; i < N; i++) {
    p[i] = {gauss(rng) * 7, 31 + gauss(rng) * 5, gauss(rng) * 4};
    v[i] = {10 + gauss(rng), gauss(rng), gauss(rng)};
  }
  std::vector<std::array<int, K>> near(N);
  f.alarm.assign(N, 1e9);
  f.hops.assign(N, 99);
  std::vector<double> climb(N, 1e9);
  double roost_x = 0;
  const int total = static_cast<int>((SECONDS + WARM) * FPS);
  for (int step = 0; step < total; step++) {
    const double t = step * DT - WARM;
    const int frame = step - static_cast<int>(WARM * FPS);
    if (step % 3 == 0) neighbors(p, near);
    V c, mean;
    for (int i = 0; i < N; i++) c = c + p[i], mean = mean + v[i];
    c = c * (1.0 / N);
    mean = mean * (1.0 / N);

    if (frame == static_cast<int>(7.3 * FPS)) {
      // The hero is a bird near the camera's side of the cloud, so that nothing stands in front of it.
      double best = -1e9;
      for (int i = 0; i < N; i++) {
        const V d = p[i] - c;
        const double score = -d.z - 0.55 * std::hypot(d.x, d.y - 3);
        if (score > best) best = score, f.hero = i;
      }
    }
    if (frame == static_cast<int>(10.4 * FPS)) {
      // The climb starts with the hero's seven and reaches everyone else after the hero.
      for (int i = 0; i < N; i++) climb[i] = CLIMB + 0.5 + len(p[i] - p[f.hero]) * 0.05;
      for (int j : near[f.hero]) climb[j] = CLIMB;
      climb[f.hero] = CLIMB + 0.42;
    }
    if (frame == static_cast<int>(ALARM * FPS) - 1) {
      double best = 1e18;
      for (int i = 0; i < N; i++) {
        const V d = p[i] - falcon_at(ALARM);
        const double q = dot(d, d) + 2.0 * (p[i].z - c.z) * (p[i].z - c.z);
        if (q < best) best = q, f.seed_bird = i;
      }
      // Who hears of it from whom: a bird follows its seven, so the alarm goes to whoever has the bird among them.
      std::vector<int> wave{f.seed_bird};
      f.hops[f.seed_bird] = 0;
      for (size_t at = 0; at < wave.size(); at++) {
        const int j = wave[at];
        for (int i = 0; i < N; i++) {
          if (f.hops[i] < 99) continue;
          if (std::find(near[i].begin(), near[i].end(), j) != near[i].end()) f.hops[i] = f.hops[j] + 1, wave.push_back(i);
        }
      }
      for (int i = 0; i < N; i++) {
        const int h = f.hops[i];
        if (h < 99) f.alarm[i] = ALARM + (h == 0 ? 0.0 : h == 1 ? 0.85 : h == 2 ? 1.6 : 1.6 + 0.062 * (h - 2));
      }
    }

    const V heading = course(t);
    if (frame == 21 * FPS) roost_x = c.x * 0.5;
    const double roost = smooth(21.8, 27.0, t);
    const V home = V{0, 31, 0};
    const V falcon = falcon_at(t);
#pragma omp parallel for
    for (int i = 0; i < N; i++) {
      V align, center, apart;
      for (int j : near[i]) {
        align = align + v[j];
        center = center + p[j];
        const V d = p[i] - p[j];
        const double q = len(d);
        if (q < 1.15) apart = apart + d * ((1.15 - q) / std::max(q, 0.05));
      }
      align = align * (1.0 / K) - v[i];
      center = center * (1.0 / K) - p[i];
      V acc = align * 3.2 + center * 0.7 + apart * 9.0;

      // A folding, breathing cloud: a flattened ellipsoid whose long axis rolls, with slow eddies through it.
      const double roll = 0.55 * std::sin(0.43 * t + 0.6) + 0.25 * std::sin(0.91 * t);
      const V d = p[i] - mix(c, home, 0.0);
      const double cr = std::cos(roll), sr = std::sin(roll);
      const double du = d.x * cr + d.y * sr, dv = -d.x * sr + d.y * cr;
      const double ru = 15.0 + 2.5 * std::sin(0.7 * t), rv = 10.5 + 3.5 * std::sin(0.53 * t + 2), rw = 7.0;
      const double out = std::sqrt(du * du / (ru * ru) + dv * dv / (rv * rv) + d.z * d.z / (rw * rw));
      if (out > 0.7) acc = acc - d * (1.1 * (out - 0.7) * (1 - roost));
      const V q = p[i] * 0.17;
      const V eddy = {std::sin(q.y * 1.3 + t * 1.1) + std::sin(q.z * 1.7 - t * 0.7), std::sin(q.x * 1.1 - t * 0.9) + std::sin(q.z * 1.2 + t),
                      std::sin(q.x * 0.9 + t * 0.8) + std::sin(q.y * 1.5 - t * 1.2)};
      acc = acc + eddy * 2.6;
      acc = acc + (home - c) * (0.35 * (1 - roost));
      // To roost: one bird after another gives up the cloud and drops into the reeds.
      const double down = smooth(21.0 + 3.6 * hash(i, 21), 22.0 + 3.6 * hash(i, 21), t);
      if (down > 0) {
        const V bed = {roost_x + (hash(i, 22) - 0.5) * 11, 0.3 + hash(i, 24), -30 + (hash(i, 23) - 0.5) * 9};
        acc = mix(acc, (unit(bed - p[i]) * 18.0 - v[i]) * 3.5, down);
      }

      const double speed = 10.0;
      V want = heading * speed;
      want.y = 0;
      double pull = 1.6;
      // Each link of the climb is a new direction, taken up and left to the right of the picture.
      const double up = smooth(climb[i], climb[i] + 0.45, t) * (1 - smooth(12.5, 13.6, t));
      if (up > 0) {
        want = mix(want, unit(V{heading.x, 0.85, heading.z}) * speed, up);
        pull = 1.6 + 3.2 * up;
      }
      acc = acc + (want - v[i]) * pull;

      const V from = p[i] - falcon;
      const double reach = len(from);
      if (reach < 9.0 && t > 14.5) acc = acc + unit(from) * ((9.0 - reach) * 4.0);
      const double since = t - f.alarm[i];
      if (since > 0 && since < 0.7) {
        V side = unit(cross(unit(v[i]), V{0, 1, 0}));
        acc = acc + (side * 0.8 + V{0, -0.7, 0}) * (26.0 * std::sin(PI * since / 0.7));
      }
      acc = acc + V{std::sin(i * 12.9 + t * 3.1), std::sin(i * 7.7 + t * 2.3), std::sin(i * 3.3 + t * 2.7)} * 1.2;
      const double size = len(acc);
      if (size > 45) acc = acc * (45 / size);
      a[i] = acc;
    }
    for (int i = 0; i < N; i++) {
      v[i] = v[i] + a[i] * DT;
      if (p[i].y < 1.4 && t > 21.0) {
        p[i].y = 0.5;
        v[i] = {v[i].x * 0.2, 0, v[i].z * 0.2};
        continue;
      }
      const double s = len(v[i]);
      v[i] = v[i] * (std::clamp(s, 7.5, t > 21.0 ? 18.0 : 13.5) / std::max(s, 1e-9));
      p[i] = p[i] + v[i] * DT;
    }
    if (frame >= 0) f.frames.push_back({p, v, a, near[f.hero]});
  }
  // The seven named on screen are the ones the hero followed when the lines came on.
  for (auto& fr : f.frames) fr.follows = f.frames[static_cast<int>(9.2 * FPS)].follows;
  return f;
}

struct Color {
  double r, g, b;
};
Color mix(Color a, Color b, double t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }

struct Canvas {
  std::vector<float> px = std::vector<float>(W * H * 3);
  void blend(int x, int y, Color c, double a) {
    float* q = &px[(y * W + x) * 3];
    q[0] += static_cast<float>((c.r - q[0]) * a);
    q[1] += static_cast<float>((c.g - q[1]) * a);
    q[2] += static_cast<float>((c.b - q[2]) * a);
  }
};

struct P {
  double x, y;
};

/** A filled polygon with four sub-rows a pixel and exact ends along each. */
void fill(Canvas& cv, const std::vector<P>& poly, Color color, double alpha = 1.0) {
  if (poly.size() < 3) return;
  double top = 1e9, bottom = -1e9, left = 1e9, right = -1e9;
  for (const P& p : poly) top = std::min(top, p.y), bottom = std::max(bottom, p.y), left = std::min(left, p.x), right = std::max(right, p.x);
  if (bottom < 0 || top >= H || right < 0 || left >= W) return;
  const int x0 = std::max(0, static_cast<int>(left)), x1 = std::min(W - 1, static_cast<int>(right) + 1);
  const int y0 = std::max(0, static_cast<int>(top)), y1 = std::min(H - 1, static_cast<int>(bottom) + 1);
  if (x1 < x0) return;
  std::vector<float> cover(x1 - x0 + 2);
  std::vector<double> cuts;
  for (int y = y0; y <= y1; y++) {
    std::fill(cover.begin(), cover.end(), 0.f);
    for (int sub = 0; sub < 4; sub++) {
      const double sy = y + (sub + 0.5) / 4;
      cuts.clear();
      for (size_t i = 0; i < poly.size(); i++) {
        const P a = poly[i], b = poly[(i + 1) % poly.size()];
        if ((a.y <= sy) != (b.y <= sy)) cuts.push_back(a.x + (sy - a.y) * (b.x - a.x) / (b.y - a.y));
      }
      std::sort(cuts.begin(), cuts.end());
      for (size_t i = 0; i + 1 < cuts.size(); i += 2) {
        const double from = std::max(cuts[i], static_cast<double>(x0)), to = std::min(cuts[i + 1], x1 + 1.0);
        for (int x = static_cast<int>(from); x < to; x++) cover[x - x0] += static_cast<float>((std::min(to, x + 1.0) - std::max(from, static_cast<double>(x))) / 4);
      }
    }
    for (int x = x0; x <= x1; x++)
      if (cover[x - x0] > 0) cv.blend(x, y, color, std::min(1.f, cover[x - x0]) * alpha);
  }
}

std::vector<P> ring(P c, double r, int n) {
  std::vector<P> out;
  for (int i = 0; i < n; i++) out.push_back({c.x + r * std::cos(2 * PI * i / n), c.y + r * std::sin(2 * PI * i / n)});
  return out;
}
void disc(Canvas& cv, P c, double r, Color color, double alpha = 1.0) { fill(cv, ring(c, r, r < 4 ? 8 : 24), color, alpha); }
void stroke(Canvas& cv, P a, P b, double wa, double wb, Color color, double alpha = 1.0) {
  const double dx = b.x - a.x, dy = b.y - a.y, l = std::max(std::hypot(dx, dy), 1e-6);
  const double nx = -dy / l, ny = dx / l;
  fill(cv, {{a.x + nx * wa, a.y + ny * wa}, {b.x + nx * wb, b.y + ny * wb}, {b.x - nx * wb, b.y - ny * wb}, {a.x - nx * wa, a.y - ny * wa}}, color, alpha);
}

struct Camera {
  V eye, f, r, u;
  double cy = 900;
  bool see(V p, P& out, double& depth) const {
    const V d = p - eye;
    depth = dot(d, f);
    if (depth < 0.25) return false;
    out = {W / 2.0 + FOCAL * dot(d, r) / depth, cy - FOCAL * dot(d, u) / depth};
    return true;
  }
};

Camera look(V eye, V at) {
  Camera c;
  c.eye = eye;
  c.f = unit(at - eye);
  c.r = unit(cross(c.f, V{0, 1, 0})) * -1.0;
  if (c.r.x < 0 && c.f.z > 0) c.r = c.r * -1.0;
  c.u = unit(cross(c.r, c.f));
  if (c.u.y < 0) c.u = c.u * -1.0;
  return c;
}

double hash(int x, int y) {
  uint32_t h = static_cast<uint32_t>(x) * 374761393u + static_cast<uint32_t>(y) * 668265263u;
  h = (h ^ (h >> 13)) * 1274126177u;
  return (h ^ (h >> 16)) / 4294967295.0;
}
double noise(double x, double y) {
  const int ix = static_cast<int>(std::floor(x)), iy = static_cast<int>(std::floor(y));
  double fx = x - ix, fy = y - iy;
  fx = fx * fx * (3 - 2 * fx);
  fy = fy * fy * (3 - 2 * fy);
  const double a = hash(ix, iy) + (hash(ix + 1, iy) - hash(ix, iy)) * fx, b = hash(ix, iy + 1) + (hash(ix + 1, iy + 1) - hash(ix, iy + 1)) * fx;
  return a + (b - a) * fy;
}
double fbm(double x, double y) {
  double s = 0, a = 0.5;
  for (int i = 0; i < 5; i++) s += a * noise(x, y), x = x * 2.03 + 11.7, y = y * 2.03 + 5.3, a *= 0.5;
  return s;
}

const V SUN = unit(V{-0.2, 0.06, 1});

/** The evening sky along a ray: teal above, apricot below, a low sun, and long clouds lit from under. */
Color sky(V d, double t) {
  const double h = std::max(d.y, 0.0);
  Color c = mix(Color{252, 205, 140}, Color{244, 172, 128}, smooth(0.0, 0.11, h));
  c = mix(c, Color{214, 180, 176}, smooth(0.09, 0.27, h));
  c = mix(c, Color{120, 168, 188}, smooth(0.22, 0.55, h));
  c = mix(c, Color{70, 112, 154}, smooth(0.5, 0.95, h));
  const double s = std::max(0.0, dot(d, SUN));
  c = mix(c, Color{255, 226, 160}, 0.55 * std::pow(s, 40));
  c = mix(c, Color{255, 246, 214}, 0.8 * std::pow(s, 500));
  const double az = std::atan2(d.x, d.z), k = 1.0 / (h + 0.13);
  const double n = fbm(az * 2.2 * (0.6 + 0.4 * k * 0.3) + t * 0.012, k * 3.1);
  const double cloud = smooth(0.46, 0.74, n) * smooth(0.015, 0.07, h) * (1 - smooth(0.45, 0.75, h));
  const Color lit = mix(Color{255, 214, 160}, Color{238, 170, 160}, smooth(0.08, 0.3, h));
  const Color shade = mix(Color{178, 122, 132}, Color{128, 132, 166}, smooth(0.1, 0.35, h));
  c = mix(c, mix(lit, shade, smooth(0.56, 0.78, n)), cloud * 0.85);
  if (dot(d, SUN) > 0.99985) c = {255, 250, 232};
  return c;
}

/** Sky above the horizon; below it, far hills, a tree line, and a flooded field that mirrors the sky. */
void background(Canvas& cv, const Camera& cam, double t) {
#pragma omp parallel for schedule(dynamic, 16)
  for (int y = 0; y < H; y++) {
    for (int x = 0; x < W; x++) {
      const V d = unit(cam.f + cam.r * ((x + 0.5 - W / 2.0) / FOCAL) - cam.u * ((y + 0.5 - cam.cy) / FOCAL));
      const double az = std::atan2(d.x, d.z), el = d.y;
      Color c;
      const double hills = 0.012 + 0.03 * fbm(az * 4 + 3, 1.0);
      const double trees = 0.004 + 0.02 * smooth(0.35, 0.8, fbm(az * 14, 7.0)) + 0.006 * noise(az * 260, el * 900);
      if (el > hills) {
        c = sky(d, t);
      } else if (el > trees && el > 0) {
        c = mix(Color{150, 116, 140}, Color{214, 148, 136}, 1 - el / std::max(hills, 1e-3));
      } else if (el > 0) {
        c = {86, 66, 84};
      } else {
        V m = {d.x + 0.012 * (noise(x * 0.015 + t * 0.6, y * 0.19) - 0.5), -d.y, d.z};
        const double deep = smooth(0.0, 0.2, -el);
        c = mix(mix(sky(unit(m), t), Color{84, 66, 88}, 0.28), Color{46, 38, 58}, deep);
        const double bank = fbm(az * 7 + 9, std::log(-el + 0.002) * 3.5);
        if (bank > 0.56) c = mix(c, Color{78, 56, 58}, smooth(0.56, 0.62, bank));
      }
      const double grain = (hash(x, y) - 0.5) * 3;
      float* q = &cv.px[(y * W + x) * 3];
      q[0] = static_cast<float>(c.r + grain);
      q[1] = static_cast<float>(c.g + grain);
      q[2] = static_cast<float>(c.b + grain);
    }
  }
}

/** Reeds standing in the foreground of the wide picture; `rise` lets them drop out as the camera goes to the hero. */
void reeds(Canvas& cv, double t, double drop) {
  std::mt19937 rng(7);
  std::uniform_real_distribution<double> u(0, 1);
  for (int layer = 0; layer < 3; layer++) {
    const Color stem = layer == 0 ? Color{112, 76, 78} : layer == 1 ? Color{74, 50, 62} : Color{38, 27, 42};
    const int count = layer == 0 ? 150 : layer == 1 ? 90 : 50;
    for (int i = 0; i < count; i++) {
      const double base = u(rng) * (W + 160) - 80;
      const double edge = std::abs(base - W / 2.0) / (W / 2.0);
      const double tall = (50 + 90 * layer + 130 * u(rng) * u(rng)) * (0.55 + 0.6 * edge);
      const double foot = 1760 + 80 * layer + 40 * u(rng) + drop;
      const double sway = std::sin(t * 1.4 + base * 0.008 + layer) * (5 + 5 * layer) + std::sin(t * 2.9 + i) * 2;
      const double lean = (u(rng) - 0.5) * 60;
      P prev{base, foot + 120};
      for (int s = 1; s <= 5; s++) {
        const double k = s / 5.0;
        const P next{base + (lean + sway) * k * k, foot - tall * k};
        stroke(cv, prev, next, (2.0 + layer * 1.3) * (1.15 - k * 0.8), (2.0 + layer * 1.3) * (0.95 - k * 0.8), stem);
        prev = next;
      }
      if (u(rng) < 0.55) {
        for (int s = 0; s < 14; s++) {
          const double k = s / 13.0;
          stroke(cv, {prev.x + sway * 0.5 * k, prev.y + k * 34}, {prev.x + (u(rng) - 0.5) * 26 + 14 * k + sway, prev.y + k * 40 + 10}, 1.6 + layer * 0.5, 0.3,
                 mix(stem, Color{214, 150, 110}, 0.45 - 0.15 * layer));
        }
      } else {
        stroke(cv, {base, foot - tall * 0.25}, {base + (i % 2 ? 70.0 : -70.0) + sway * 2, foot - tall * 0.55}, 3.0 + layer, 0.2, stem);
      }
    }
  }
}

struct Body {
  V at, f, r, u;
  double span, flap;
  V world(double a, double b, double c) const { return at + (f * a + r * b + u * c) * span; }
};

Body pose(V p, V v, V a, double span, double flap) {
  Body b;
  b.at = p;
  b.f = unit(v);
  const V side = unit(cross(V{0, 1, 0}, b.f));
  const V up = unit(cross(b.f, side));
  const double roll = std::clamp(dot(a, side) / 14.0, -1.1, 1.1);
  b.r = side * std::cos(roll) - up * std::sin(roll);
  b.u = up * std::cos(roll) + side * std::sin(roll);
  b.span = span;
  b.flap = flap;
  return b;
}

/** One starling: wings, tail, a teardrop body with a head and beak, and up close its sheen, speckles, and eye. */
void starling(Canvas& cv, const Camera& cam, const Body& b, Color ink, double alpha, double glow) {
  P c;
  double depth;
  if (!cam.see(b.at, c, depth)) return;
  const double size = FOCAL * b.span / depth;
  if (c.x < -size || c.x > W + size || c.y < -size || c.y > H + size) return;
  const bool close = size > 90;
  auto at = [&](double a, double s, double h) {
    P q{-1e5, -1e5};
    double d;
    cam.see(b.world(a, s, h), q, d);
    return q;
  };
  const double beat = std::sin(b.flap);
  auto wing = [&](double side, Color color) {
    static const double outline[][2] = {{0.10, 0.05}, {0.13, 0.15}, {0.105, 0.25}, {0.04, 0.37}, {-0.075, 0.50}, {-0.075, 0.42},
                                        {-0.085, 0.33}, {-0.105, 0.23}, {-0.125, 0.13}, {-0.09, 0.05}};
    std::vector<P> poly;
    for (const auto& k : outline) {
      const double out = k[1];
      const double angle = 0.72 * beat * (0.6 + 0.8 * out / 0.5) + 0.08;
      poly.push_back(at(k[0] - 0.05 * std::cos(b.flap) * out, side * out * std::cos(angle), out * std::sin(angle) + 0.02));
    }
    fill(cv, poly, color, alpha);
    if (close && ink.r < 120) {
      for (int i = 0; i < 7; i++) {
        const double out = 0.12 + 0.05 * i, angle = 0.72 * beat * (0.6 + 1.6 * out) + 0.08;
        const double back = -0.11 + 0.008 * i;
        stroke(cv, at(0.03, side * out * std::cos(angle), out * std::sin(angle) + 0.022),
               at(back, side * (out + 0.035) * std::cos(angle), (out + 0.035) * std::sin(angle) + 0.022), size * 0.0035, size * 0.001,
               mix(color, Color{196, 150, 116}, 0.32), alpha);
      }
    }
  };
  const double facing = dot(b.r, b.at - cam.eye);
  const double near_side = facing > 0 ? -1.0 : 1.0;
  wing(-near_side, mix(ink, Color{96, 72, 104}, close ? 0.45 : 0.0));
  fill(cv, {at(-0.16, -0.035, 0), at(-0.33, -0.085, 0), at(-0.30, 0, 0), at(-0.33, 0.085, 0), at(-0.16, 0.035, 0)}, ink, alpha);
  static const double stations[][3] = {{-0.22, 0.030, 0.0}, {-0.14, 0.062, -0.004}, {-0.05, 0.088, -0.012}, {0.04, 0.094, -0.008},
                                       {0.12, 0.074, 0.008},  {0.175, 0.056, 0.026}, {0.225, 0.064, 0.042},  {0.268, 0.040, 0.040}};
  std::array<P, 8> mid;
  std::array<double, 8> rad;
  for (int i = 0; i < 8; i++) mid[i] = at(stations[i][0], 0, stations[i][2]), rad[i] = stations[i][1] * size;
  if (size > 5) {
    for (int i = 0; i + 1 < 8; i++) stroke(cv, mid[i], mid[i + 1], rad[i], rad[i + 1], ink, alpha);
    for (int i = 1; i < 8; i += close ? 1 : 2) disc(cv, mid[i], rad[i] * 0.98, ink, alpha);
  }
  if (close && ink.r < 120) {
    for (int i = 1; i < 5; i++) stroke(cv, at(stations[i][0], 0, stations[i][2] - 0.028), at(stations[i + 1][0], 0, stations[i + 1][2] - 0.022), rad[i] * 0.55, rad[i + 1] * 0.55, {66, 42, 92}, alpha * 0.8);
    for (int i = 3; i < 6; i++) stroke(cv, at(stations[i][0], 0, stations[i][2] + 0.02), at(stations[i + 1][0], 0, stations[i + 1][2] + 0.015), rad[i] * 0.45, rad[i + 1] * 0.45, {36, 86, 84}, alpha * 0.85);
    for (int i = 0; i < 150; i++) {
      const double along = hash(i, 1) * 0.36 - 0.19, around = hash(i, 2) * 2 - 1;
      int s = 0;
      while (s < 6 && stations[s + 1][0] < along) s++;
      const double h = stations[s][2] + around * stations[s][1] * 0.88;
      const P q = at(along, 0, h);
      stroke(cv, q, {q.x + (at(along - 0.016, 0, h).x - q.x), q.y + (at(along - 0.016, 0, h).y - q.y)}, size * 0.0035, size * 0.0008,
             {222, 196, 170}, alpha * (0.35 + 0.5 * hash(i, 3)) * (around < 0.3 ? 1.0 : 0.5));
    }
    fill(cv, {at(0.29, 0, 0.062), at(0.395, 0, 0.030), at(0.29, 0, 0.018)}, {92, 66, 60}, alpha);
    stroke(cv, at(0.29, 0, 0.039), at(0.385, 0, 0.031), size * 0.002, size * 0.001, {30, 18, 26}, alpha);
    const P eye = at(0.242, near_side * 0.05, 0.055);
    disc(cv, eye, size * 0.017, {214, 160, 108}, alpha);
    disc(cv, eye, size * 0.013, {16, 10, 14}, alpha);
    disc(cv, {eye.x - size * 0.004, eye.y - size * 0.004}, size * 0.0042, {255, 250, 236}, alpha);
  } else if (size > 9) {
    stroke(cv, mid[6], at(0.36, 0, 0.035), size * 0.028, size * 0.004, ink, alpha);
  }
  wing(near_side, close ? mix(ink, Color{62, 40, 70}, 0.6) : ink);
  if (glow > 0 && size > 4) disc(cv, c, size * 0.14, {255, 226, 150}, glow * 0.7);
}

/** A peregrine: long pointed wings, a slate back, a barred pale breast, a black hood, and a hooked yellow-based beak. */
void falcon(Canvas& cv, const Camera& cam, const Body& b) {
  P c;
  double depth;
  if (!cam.see(b.at, c, depth)) return;
  const double size = FOCAL * b.span / depth;
  auto at = [&](double a, double s, double h) {
    P q{-1e5, -1e5};
    double d;
    cam.see(b.world(a, s, h), q, d);
    return q;
  };
  const Color slate{52, 60, 84}, dark{26, 28, 44}, pale{238, 218, 190}, gold{240, 178, 56};
  const double near_side = dot(b.r, b.at - cam.eye) > 0 ? -1.0 : 1.0;
  auto wing = [&](double side) {
    static const double outline[][2] = {{0.09, 0.05}, {0.16, 0.18}, {0.06, 0.34}, {-0.17, 0.53}, {-0.10, 0.34}, {-0.09, 0.18}, {-0.11, 0.05}};
    std::vector<P> poly;
    for (const auto& k : outline) {
      const double angle = 0.45 * std::sin(b.flap) * (0.5 + k[1]) + 0.05;
      poly.push_back(at(k[0], side * k[1] * std::cos(angle), k[1] * std::sin(angle)));
    }
    fill(cv, poly, side == near_side ? slate : dark);
    for (int i = 0; i < 6; i++) {
      const double out = 0.1 + 0.06 * i, angle = 0.45 * std::sin(b.flap) * (0.5 + out) + 0.05;
      stroke(cv, at(0.02, side * out * std::cos(angle), out * std::sin(angle) + 0.003), at(-0.09 - 0.008 * i, side * (out + 0.05) * std::cos(angle), (out + 0.05) * std::sin(angle) + 0.003),
             size * 0.004, size * 0.001, dark);
    }
  };
  wing(-near_side);
  fill(cv, {at(-0.18, -0.045, 0), at(-0.40, -0.07, 0), at(-0.40, 0.07, 0), at(-0.18, 0.045, 0)}, slate);
  for (int i = 0; i < 4; i++) stroke(cv, at(-0.24 - 0.045 * i, -0.06, 0.004), at(-0.24 - 0.045 * i, 0.06, 0.004), size * 0.006, size * 0.006, dark);
  static const double stations[][3] = {{-0.24, 0.040, 0.0}, {-0.1, 0.095, -0.01}, {0.02, 0.118, -0.012}, {0.11, 0.095, 0.006}, {0.19, 0.070, 0.035}, {0.245, 0.060, 0.050}};
  for (int i = 0; i + 1 < 6; i++) stroke(cv, at(stations[i][0], 0, stations[i][2]), at(stations[i + 1][0], 0, stations[i + 1][2]), stations[i][1] * size, stations[i + 1][1] * size, slate);
  for (int i = 1; i < 6; i++) disc(cv, at(stations[i][0], 0, stations[i][2]), stations[i][1] * size * 0.98, slate);
  for (int i = 1; i < 4; i++) stroke(cv, at(stations[i][0], 0, stations[i][2] - 0.045), at(stations[i + 1][0], 0, stations[i + 1][2] - 0.035), size * 0.062, size * 0.055, pale);
  for (int i = 0; i < 9; i++) stroke(cv, at(-0.07 + 0.024 * i, 0, -0.095 + 0.004 * i), at(-0.055 + 0.024 * i, 0, -0.035 + 0.004 * i), size * 0.0045, size * 0.003, {110, 90, 96});
  disc(cv, at(0.245, 0, 0.056), size * 0.062, dark);
  disc(cv, at(0.245, 0, 0.022), size * 0.036, pale);
  stroke(cv, at(0.262, near_side * 0.03, 0.065), at(0.25, near_side * 0.03, 0.002), size * 0.016, size * 0.006, dark);
  fill(cv, {at(0.29, 0, 0.085), at(0.335, 0, 0.066), at(0.29, 0, 0.038)}, gold);
  fill(cv, {at(0.325, 0, 0.072), at(0.355, 0, 0.048), at(0.342, 0, 0.022), at(0.33, 0, 0.052)}, dark);
  const P eye = at(0.265, near_side * 0.045, 0.07);
  disc(cv, eye, size * 0.020, gold);
  disc(cv, eye, size * 0.013, {14, 8, 10});
  disc(cv, {eye.x - size * 0.004, eye.y - size * 0.004}, size * 0.004, {255, 255, 255});
  wing(near_side);
}

/** A ring with a dark edge, for marking one bird against sky or birds. */
/** A starling as one flat shape of one tone: swept wings, a pointed head, and a forked tail. */
void silhouette(Canvas& cv, const Camera& cam, const Body& b, Color ink, double alpha) {
  static const double outline[][2] = {{0.34, 0.0},    {0.20, 0.06},   {0.11, 0.09},  {0.09, 0.25},   {-0.10, 0.52},  {-0.09, 0.24},
                                      {-0.11, 0.07},  {-0.19, 0.04},  {-0.32, 0.09}, {-0.27, 0.0},   {-0.32, -0.09}, {-0.19, -0.04},
                                      {-0.11, -0.07}, {-0.09, -0.24}, {-0.10, -0.52}, {0.09, -0.25}, {0.11, -0.09},  {0.20, -0.06}};
  const double beat = 0.72 * std::sin(b.flap);
  std::vector<P> poly;
  for (const auto& k : outline) {
    const double out = std::abs(k[1]) > 0.07 ? std::abs(k[1]) : 0.0;
    const double angle = beat * (0.6 + 1.2 * out);
    P q;
    double depth;
    if (!cam.see(b.world(k[0], k[1] * (out > 0 ? std::cos(angle) : 1.0), out * std::sin(angle)), q, depth)) return;
    poly.push_back(q);
  }
  fill(cv, poly, ink, alpha);
}

void halo(Canvas& cv, P c, double r, Color color, double alpha) {
  if (alpha <= 0) return;
  const int n = 40;
  for (int pass = 0; pass < 2; pass++)
    for (int i = 0; i < n; i++) {
      const double a = 2 * PI * i / n, b = 2 * PI * (i + 1.15) / n;
      const double w = pass == 0 ? 7 : 4;
      stroke(cv, {c.x + r * std::cos(a), c.y + r * std::sin(a)}, {c.x + r * std::cos(b), c.y + r * std::sin(b)}, w, w, pass == 0 ? Color{40, 24, 44} : color, alpha);
    }
}

V smoothed(const Flock& f, int frame, int who, int half) {
  V sum;
  int n = 0;
  for (int i = std::max(0, frame - half); i <= std::min(static_cast<int>(f.frames.size()) - 1, frame + half); i++, n++) {
    if (who >= 0) {
      sum = sum + f.frames[i].p[who];
    } else {
      V c;
      for (const V& p : f.frames[i].p) c = c + p;
      sum = sum + c * (1.0 / N);
    }
  }
  return sum * (1.0 / n);
}

/** The bird that is foremost as the film asks for a leader and, of those, ends furthest back after the turn. */
int foremost(const Flock& f) {
  const Frame& before = f.frames[static_cast<int>(2.3 * FPS)];
  const Frame& after = f.frames[static_cast<int>(6.4 * FPS)];
  std::vector<std::pair<double, int>> order;
  for (int i = 0; i < N; i++) order.push_back({before.p[i].x, i});
  std::sort(order.rbegin(), order.rend());
  int best = order[0].second;
  double score = -1e9;
  V c0, c1;
  for (int i = 0; i < N; i++) c0 = c0 + before.p[i] * (1.0 / N), c1 = c1 + after.p[i] * (1.0 / N);
  for (int k = 0; k < 40; k++) {
    const int i = order[k].second;
    // Heading left after the turn, so a larger x is further back.
    const double s = (after.p[i].x - c1.x) + 0.6 * (before.p[i].x - c0.x) - 0.2 * std::abs(before.p[i].y - c0.y);
    if (s > score) score = s, best = i;
  }
  int behind = 0;
  for (int i = 0; i < N; i++) behind += after.p[i].x < after.p[best].x;
  std::fprintf(stderr, "the front bird has %d of %d birds ahead of it after the turn\n", behind, N);
  return best;
}

void render(Canvas& cv, const Flock& f, int leader, int frame) {
  const double t = frame / static_cast<double>(FPS);
  const Frame& now = f.frames[frame];
  const V center = smoothed(f, std::min(frame, static_cast<int>(21.8 * FPS)), -1, 12);

  // The wide view stands on the bank and looks up into the cloud; it comes down with the flock as it goes to roost.
  const double push = 1.0 - 0.07 * smooth(0, 6, t) - 0.2 * smooth(13.0, 16.0, t) + 0.2 * smooth(19.0, 21.5, t) + 0.12 * smooth(23, 28, t);
  const double roost = smooth(21.8, 27.0, t);
  const V wide_at = mix(center, V{center.x * 0.3, 16, 0}, roost);
  const V wide_eye = {center.x * 0.6, 3.5, -57 * push * (0.86 + 0.14 * smooth(0.0, 3.0, t))};

  const V hero = smoothed(f, frame, f.hero, 3);
  double far = 0;
  V middle = hero * 3.0;
  for (int j : now.follows) middle = middle + now.p[j], far = std::max(far, len(now.p[j] - now.p[f.hero]));
  middle = middle * (1.0 / (3 + K));
  const double to_hero = smooth(7.1, 8.3, t) * (1 - smooth(12.9, 14.0, t));
  const double open = smooth(9.0, 9.9, t);
  const double fit = std::clamp(far * FOCAL / 500.0, 4.5, 14.0);
  // From the line about turning, the camera keeps its distance and follows little of the climb, so it is seen.
  const int held_frame = static_cast<int>(10.9 * FPS);
  const Frame& held = f.frames[std::min(frame, held_frame)];
  V held_middle = held.p[f.hero] * 3.0;
  double held_far = 0;
  for (int j : held.follows) held_middle = held_middle + held.p[j], held_far = std::max(held_far, len(held.p[j] - held.p[f.hero]));
  held_middle = held_middle * (1.0 / (3 + K));
  const double stay = smooth(10.9, 11.5, t);
  const double held_fit = std::clamp(held_far * FOCAL / 500.0, 4.5, 14.0);
  const double dist = std::exp(std::log(1.05) * (1 - open) + std::log(fit * (1 - stay) + std::min(fit, held_fit * 1.1) * stay) * open);
  const V side = unit(V{0.12, -0.16, -1});
  V near_at = mix(hero + unit(now.v[f.hero]) * 0.05, middle, open);
  near_at.y += (held_middle.y - near_at.y) * 0.65 * stay * open;
  const V near_eye = near_at + side * dist;

  V eye = wide_eye, at = wide_at;
  if (to_hero > 0) {
    // The distance to what is watched shrinks by ratio, so the approach reads as one steady flight in.
    at = mix(wide_at, near_at, std::sqrt(to_hero));
    const double d = std::exp(std::log(len(wide_eye - wide_at)) * (1 - to_hero) + std::log(len(near_eye - near_at)) * to_hero);
    eye = at + unit(mix(unit(wide_eye - wide_at), unit(near_eye - near_at), to_hero)) * d;
  }
  Camera cam = look(eye, at);
  cam.cy = 880;
  const double keep = smooth(1.0, 2.4, t) * (1 - smooth(6.4, 7.3, t));
  if (keep > 0) {
    P q;
    double depth;
    if (cam.see(smoothed(f, frame, leader, 12), q, depth)) {
      const double over = (q.x - 860) / 40;
      const double shift = 40 * std::log1p(std::exp(std::min(over, 30.0))) * depth / FOCAL * keep;
      cam = look(eye + cam.r * shift, at + cam.r * shift);
      cam.cy = 880;
    }
  }
  background(cv, cam, t);
  const std::vector<float> behind = cv.px;

  struct Item {
    double depth;
    int i;
  };
  std::vector<Item> order;
  for (int i = 0; i < N; i++) {
    const double d = dot(now.p[i] - cam.eye, cam.f);
    if (t > 21.0 && now.p[i].y < 1.4) continue;
    // Nothing is let between the eye and the hero.
    if (to_hero > 0.5 && i != f.hero && d < len(now.p[f.hero] - cam.eye) * 0.85 &&
        std::find(now.follows.begin(), now.follows.end(), i) == now.follows.end())
      continue;
    if (to_hero > 0.5 && open < 0.5 && i != f.hero && len(now.p[i] - now.p[f.hero]) < 1.7) continue;
    order.push_back({d, i});
  }
  std::sort(order.begin(), order.end(), [](const Item& a, const Item& b) { return a.depth > b.depth; });

  const double lines = smooth(9.3, 9.8, t) * (1 - smooth(12.7, 13.1, t));
  auto span_of = [&](int i) {
    const bool named = i == f.hero || std::find(now.follows.begin(), now.follows.end(), i) != now.follows.end();
    return 0.62 * (0.9 + 0.2 * hash(i, 9)) * (named ? 1.0 + 0.55 * to_hero * smooth(9.0, 9.9, t) : 1.0);
  };
  auto flap_of = [&](int i) { return t * 2 * PI * (4.6 + 1.4 * hash(i, 11)) + 40 * hash(i, 12); };
  auto draw = [&](int i, double depth) {
    const double since = t - f.alarm[i];
    const double lit = since < 0 ? 0 : smooth(0, 0.12, since) * (1 - smooth(19.3, 20.6, t));
    const double reach = len(now.p[f.hero] - cam.eye);
    const bool named = i == f.hero || std::find(now.follows.begin(), now.follows.end(), i) != now.follows.end();
    // Up close the rest of the flock stands back in the haze.
    const double haze = named ? 0.0 : to_hero * smooth(reach * 1.15, reach * 4.0, depth);
    const double fade = smooth(55, 120, depth);
    Color ink = mix(Color{30, 20, 40}, Color{158, 112, 130}, fade * 0.7 + 0.1 * hash(i, 4));
    const double thin = std::max(haze * 0.78, named ? 0.0 : lines * 0.7);
    P seen;
    double unused;
    if (thin > 0 && cam.see(now.p[i], seen, unused)) {
      const int x = std::clamp(static_cast<int>(seen.x), 0, W - 1), y = std::clamp(static_cast<int>(seen.y), 0, H - 1);
      const float* q = &behind[(y * W + x) * 3];
      ink = mix(ink, Color{q[0], q[1], q[2]}, thin);
    }
    ink = mix(ink, mix(Color{255, 244, 206}, Color{232, 66, 62}, smooth(0.0, 0.5, since)), lit * 0.95);
    double glow = 0;
    if (lines > 0 && std::find(now.follows.begin(), now.follows.end(), i) != now.follows.end()) ink = mix(ink, Color{156, 44, 60}, lines * 0.9);
    const Body body = pose(now.p[i], now.v[i], now.a[i], span_of(i), flap_of(i));
    const double plain = named ? 0.0 : smooth(0.15, 0.6, to_hero);
    if (plain <= 0) {
      starling(cv, cam, body, ink, 1.0, glow);
      return;
    }
    P c;
    double away;
    if (!cam.see(body.at, c, away)) return;
    const double kept = (hash(i, 21) < 0.4 ? 1.0 : 1.0 - plain) * (1.0 - plain * smooth(1080, 1180, c.y));
    if (kept <= 0.01) return;
    if (plain < 1) starling(cv, cam, body, ink, kept * (1 - plain), glow);
    silhouette(cv, cam, body, ink, kept * plain);
  };
  // The falcon the viewer sees is flown across the picture (place in the frame, then distance), so that it
  // crosses large and against open sky; the flock only knows the path `falcon_at` gives it.
  auto where = [&](double s) {
    static const double keys[][4] = {{13.45, 1280, 260, 8},  {14.2, 850, 560, 12},  {15.0, 560, 420, 19}, {15.9, 930, 540, 23},
                                     {16.8, 830, 450, 26},   {18.0, 330, 440, 34},  {19.6, -260, 330, 46}};
    int i = 0;
    while (i + 2 < 7 && s > keys[i + 1][0]) i++;
    const double u = clamp01((s - keys[i][0]) / (keys[i + 1][0] - keys[i][0]));
    double v[3];
    for (int k = 0; k < 3; k++) {
      const double p0 = keys[std::max(i - 1, 0)][k + 1], p1 = keys[i][k + 1], p2 = keys[i + 1][k + 1], p3 = keys[std::min(i + 2, 6)][k + 1];
      v[k] = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u * u * u);
    }
    return cam.eye + cam.f * v[2] + cam.r * ((v[0] - W / 2.0) * v[2] / FOCAL) + cam.u * ((cam.cy - v[1]) * v[2] / FOCAL);
  };
  const Body hunter = pose(where(t), where(t + 0.08) - where(t - 0.08), {0, 0, 0}, 2.7, t * 2 * PI * 2.6);
  const bool hunting = t > 13.45 && t < 19.6;
  for (const Item& it : order) {
    if (it.depth < 0.25) continue;
    if (lines > 0.5 && (it.i == f.hero || std::find(now.follows.begin(), now.follows.end(), it.i) != now.follows.end())) continue;
    draw(it.i, it.depth);
  }
  if (lines > 0.5)
    for (const Item& it : order)
      if (it.i == f.hero || std::find(now.follows.begin(), now.follows.end(), it.i) != now.follows.end()) draw(it.i, it.depth);

  // The falcon is always drawn over the flock, so that it is never lost in it.
  if (hunting) falcon(cv, cam, hunter);

  P h;
  double depth;
  if (lines > 0 && cam.see(now.p[f.hero], h, depth)) {
    for (int k = 0; k < K; k++) {
      const double on = smooth(9.3 + 0.13 * k, 9.5 + 0.13 * k, t) * (1 - smooth(12.7, 13.1, t));
      P q;
      if (on <= 0 || !cam.see(now.p[now.follows[k]], q, depth)) continue;
      const P tip{h.x + (q.x - h.x) * on, h.y + (q.y - h.y) * on};
      stroke(cv, h, tip, 6, 6, {52, 28, 48}, 0.75 * on);
      stroke(cv, h, tip, 3, 3, {255, 248, 226}, on);
      disc(cv, tip, 9, {255, 248, 226}, on);
    }
    halo(cv, h, 62, {198, 255, 61}, lines);
  }
  P q;
  const double asked = smooth(1.9, 2.15, t) * (1 - smooth(6.9, 7.3, t));
  if (asked > 0 && cam.see(now.p[leader], q, depth)) {
    starling(cv, cam, pose(now.p[leader], now.v[leader], now.a[leader], 0.9, flap_of(leader)), {214, 40, 66}, asked, 0);
    halo(cv, q, 40 + 60 * (1 - smooth(1.9, 2.4, t)), {255, 248, 226}, asked);
  }
  const double first = smooth(15.55, 15.85, t) * (1 - smooth(17.0, 17.5, t));
  if (first > 0 && cam.see(now.p[f.seed_bird], q, depth)) halo(cv, q, 36, {255, 248, 226}, first);
  // Those who hear it first are ringed, since a few birds changing color are too few to find.
  const double next = smooth(16.75, 16.95, t) * (1 - smooth(17.75, 18.05, t));
  if (next > 0)
    for (int i = 0; i < N; i++)
      if (f.hops[i] == 1 && cam.see(now.p[i], q, depth)) halo(cv, q, 17, {255, 214, 120}, next);
  const double way = smooth(4.9, 5.4, t) * (1 - smooth(6.8, 7.1, t));
  if (way > 0) {
    const V mid = smoothed(f, frame, -1, 6);
    const V dir = course(t);
    P a, b;
    double d;
    if (cam.see(mid, a, d) && cam.see(mid + dir * 8.0, b, d)) {
      const double sign = b.x < a.x ? -1.0 : 1.0;
      const P from{a.x - sign * 130, 330}, to{a.x + sign * 130, 330};
      for (int pass = 0; pass < 2; pass++) {
        const Color color = pass == 0 ? Color{40, 24, 44} : Color{255, 248, 226};
        const double w = pass == 0 ? 11 : 6;
        stroke(cv, from, to, w, w, color, way);
        stroke(cv, to, {to.x - sign * 46, to.y - 30}, w, w, color, way);
        stroke(cv, to, {to.x - sign * 46, to.y + 30}, w, w, color, way);
      }
    }
  }
  reeds(cv, t, 700 * to_hero - 40 * smooth(22, 27, t));
}

}  // namespace

int main(int argc, char** argv) {
  const Flock f = simulate();
  const int leader = foremost(f);
  int reached = 0, deepest = 0;
  for (int h : f.hops)
    if (h < 99) reached++, deepest = std::max(deepest, h);
  std::fprintf(stderr, "alarm reaches %d of %d birds in %d links\n", reached, N, deepest);
  std::vector<int> wanted;
  for (int i = 1; i < argc; i++) wanted.push_back(std::min(static_cast<int>(std::atof(argv[i]) * FPS), static_cast<int>(f.frames.size()) - 1));
  if (wanted.empty())
    for (int i = 0; i < static_cast<int>(SECONDS * FPS); i++) wanted.push_back(i);
  Canvas cv;
  std::vector<uint8_t> out(W * H * 3);
  for (int frame : wanted) {
    render(cv, f, leader, frame);
    for (size_t i = 0; i < out.size(); i++) out[i] = static_cast<uint8_t>(std::clamp(cv.px[i] + 0.5f, 0.f, 255.f));
    std::fwrite(out.data(), 1, out.size(), stdout);
  }
  return 0;
}
