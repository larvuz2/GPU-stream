/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The two materials of the film: knitted cloth, one stitch stamped per cell, and one loose yarn laid over it.
 *
 * Both write height, slope, and dye into one sheet, so a single lamp lights them together: the yarn throws its shadow
 * on the stitches and the stitches throw theirs on each other. The unit everywhere is the width of one stitch.
 */
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <vector>

constexpr float PI = 3.14159265f, ROW = .83f;
struct C3 { float r = 0, g = 0, b = 0; };
inline C3 operator*(C3 a, float k) { return {a.r * k, a.g * k, a.b * k}; }
inline C3 operator+(C3 a, C3 b) { return {a.r + b.r, a.g + b.g, a.b + b.b}; }
inline float clamp01(float x) { return std::min(1.f, std::max(0.f, x)); }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
/** 0 before `a`, 1 after `b`, eased between. */
inline float ease(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
/** Like `ease`, but it runs a little past 1 and settles. */
inline float spring(float a, float b, float x) { float t = std::max(0.f, (x - a) / (b - a)); return 1 - std::exp(-4.2f * t) * std::cos(5.f * t); }
inline float bump(float a, float b, float c, float d, float x) { return ease(a, b, x) * (1 - ease(c, d, x)); }
inline float rnd(int i, int k = 0) { uint32_t h = uint32_t(i) * 0x5f356495u ^ uint32_t(k + 7) * 0x6c8e9cf5u; h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 13; h *= 0x297a2d39u; h ^= h >> 16; return float(h & 0xffffff) / 16777216.f; }
inline float noise(float x, float y, int k = 0) {
  int i = int(std::floor(x)), j = int(std::floor(y)); float f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g);
  auto at = [&](int a, int b) { return rnd(a * 7919 + b * 104729, k); };
  return lerp(lerp(at(i, j), at(i + 1, j), f), lerp(at(i, j + 1), at(i + 1, j + 1), f), g);
}
inline C3 dye(int hex) { auto f = [](int v) { return std::pow(v / 255.f, 2.2f); }; return {f(hex >> 16 & 255), f(hex >> 8 & 255), f(hex & 255)}; }

/** One stitch seen from the front: height over the cloth (below -1 where there is none), slope, and how light its fibers are. */
struct Tile {
  static constexpr float X = .72f, Y = .92f;          // half its width and height, in stitches
  float scale = 0; int w = 0, h = 0;
  std::vector<std::array<float, 4>> at;
};

/** The masters are drawn once at 112 pixels a stitch; kind 0 is the V, kind 1 the bare rung of a dropped stitch. */
struct Stitches {
  static constexpr int KINDS = 8;
  std::vector<Tile> master, now;
  Stitches() {
    for (int k = 0; k <= KINDS; ++k) master.push_back(draw(k, 112));
    now.resize(master.size());
  }
  static Tile draw(int k, float s) {
    Tile t; t.scale = s; t.w = int(2 * Tile::X * s); t.h = int(2 * Tile::Y * s); t.at.assign(t.w * t.h, {-2, 0, 0, 0});
    std::vector<float> h(t.w * t.h, -2.f), a(t.w * t.h, 0.f);
    bool rung = k == KINDS;
    float j1 = (rnd(k, 1) - .5f) * .05f, j2 = (rnd(k, 2) - .5f) * .05f, twist = rnd(k, 3) * 6;
    for (int y = 0; y < t.h; ++y) for (int x = 0; x < t.w; ++x) {
      float px = x / s - Tile::X, py = y / s - Tile::Y;
      for (int side = -1; side <= 1; side += 2) {
        if (rung && side > 0) break;
        float best = 9, bu = 0, off = 0, len = 0, br = 1, bz = 0;
        auto path = [&](float u, float& cx, float& cy, float& cz, float& r) {
          if (rung) { cx = -.6f + 1.2f * u; cy = .08f * std::sin(u * 9) ; cz = .16f; r = .115f; return; }
          float b = std::sin(PI * u);
          cx = side * (.085f + .185f * u + .055f * b + (side > 0 ? j1 : j2)); cy = .60f - 1.20f * u;
          cz = .02f + .27f * std::pow(b, .7f) + .07f * (1 - u); r = .125f + .125f * std::pow(b, .6f);
        };
        float ox = 0, oy = 0, z, r;
        for (int i = 0; i <= 36; ++i) {
          float u = i / 36.f, cx, cy; path(u, cx, cy, z, r);
          if (i) len += std::hypot(cx - ox, cy - oy);
          float d = std::hypot(px - cx, py - cy);
          if (d / r < best) { best = d / r; bu = len; br = r; bz = z; off = (px - cx) * (rung ? 0 : 1) + (rung ? (py - cy) : 0); }
          ox = cx; oy = cy;
        }
        if (best >= 1) continue;
        float ang = std::asin(std::clamp(off / br, -1.f, 1.f)), along = bu / .25f;
        float ply = std::cos(2.6f * along + 2.0f * ang + twist);
        float fib = noise(along * 2.2f + ang * 1.3f + k * 9, (ang - along * .42f) * 9 + 40, k) - .5f;
        float up = bz + br * std::sqrt(1 - best * best) + .030f * ply * (1 - best * best) + .035f * fib;
        int q = y * t.w + x;
        if (up > h[q]) { h[q] = up; a[q] = 1.f + .13f * ply + .42f * fib - .22f * std::pow(best, 4.f); }
      }
    }
    for (int y = 0; y < t.h; ++y) for (int x = 0; x < t.w; ++x) {
      int q = y * t.w + x; if (h[q] < -1) continue;
      auto g = [&](int X, int Y) { X = std::clamp(X, 0, t.w - 1); Y = std::clamp(Y, 0, t.h - 1); float v = h[Y * t.w + X]; return v < -1 ? h[q] - .03f : std::max(v, h[q] - .06f); };
      t.at[q] = {h[q], (g(x - 1, y) - g(x + 1, y)) * s * .5f, (g(x, y - 1) - g(x, y + 1)) * s * .5f, a[q]};
    }
    return t;
  }
  /** Shrinks the masters to `s` pixels a stitch, averaging, so the relief stays calm at every distance. */
  void fit(float s) {
    if (std::abs(now[0].scale - s) < 1e-3f) return;
    for (size_t k = 0; k < master.size(); ++k) {
      const Tile& m = master[k]; Tile t; t.scale = s; t.w = int(2 * Tile::X * s) + 2; t.h = int(2 * Tile::Y * s) + 2; t.at.resize(t.w * t.h);
      float q = m.scale / s;
      for (int y = 0; y < t.h; ++y) for (int x = 0; x < t.w; ++x) {
        int x0 = int(x * q), x1 = std::max(x0 + 1, int((x + 1) * q)), y0 = int(y * q), y1 = std::max(y0 + 1, int((y + 1) * q)), n = 0, all = 0;
        std::array<float, 4> c{0, 0, 0, 0};
        for (int j = y0; j < y1; ++j) for (int i = x0; i < x1; ++i) { ++all; if (i >= m.w || j >= m.h) continue; auto& v = m.at[j * m.w + i]; if (v[0] < -1) continue; ++n; for (int e = 0; e < 4; ++e) c[e] += v[e]; }
        if (n * 3 >= all && n) { for (auto& e : c) e /= n; t.at[y * t.w + x] = c; } else t.at[y * t.w + x] = {-2, 0, 0, 0};
      }
      now[k] = std::move(t);
    }
  }
};

struct Stamp { float x, y, sx, sy, turn, z, tx, ty; C3 c; int kind; };
struct Yarn { struct P { float x, y, z; }; std::vector<P> p; float r = .5f, fuzz = 1, run = 0; C3 c; bool loose0 = false, loose1 = false; };   // `loose0`, `loose1`: this end is a free one and thins out
struct Hair { float x, y, dx, dy, bend; C3 c; float a; };

struct Sheet {
  int W, H, w, h; float S, scale = 18, cx = 30, cy = 53;
  std::vector<float> z, nx, ny, r, g, b;
  std::vector<uint8_t> out;
  Stitches stitches;
  std::vector<Stamp> stamps; std::vector<Yarn> yarns; std::vector<Hair> hairs;
  float warm = 1, dusk = 0, night = 0, vx = 0, vy = 0;           // lamp, evening, and how far the camera moved since the last frame, in lit pixels
  /** `W` by `H` is what is delivered; the picture is lit at `S` times that and gathered at the end. */
  Sheet(int W_, int H_, float S_) : W(W_), H(H_), w(int(W_ * S_)), h(int(H_ * S_)), S(S_) { for (auto* v : {&z, &nx, &ny, &r, &g, &b}) v->resize(w * h); out.resize(W * H * 3); }
  float px(float x) const { return (x - cx) * scale + w * .5f; }
  float py(float y) const { return (y - cy) * scale + h * .5f; }

  void lay() {
    stitches.fit(scale);
    constexpr int BANDS = 24; int bh = (h + BANDS - 1) / BANDS;
    std::vector<std::vector<int>> of(BANDS);
    for (int i = 0; i < int(stamps.size()); ++i) {
      auto& s = stamps[i]; float y = py(s.y), e = (Tile::Y * s.sy + Tile::X * s.sx * std::abs(std::sin(s.turn))) * scale + 1;
      for (int k = std::max(0, int((y - e) / bh)); k <= std::min(BANDS - 1, int((y + e) / bh)); ++k) of[k].push_back(i);
    }
#pragma omp parallel for schedule(dynamic, 1)
    for (int k = 0; k < BANDS; ++k) {
      int top = k * bh, end = std::min(h, top + bh);
      for (int q = top * w; q < end * w; ++q) { z[q] = -.45f; nx[q] = ny[q] = 0; r[q] = .16f; g[q] = .115f; b[q] = .075f; }
      for (int i : of[k]) stamp(stamps[i], top, end);
      for (auto& y : yarns) yarn(y, top, end);
    }
  }
  void stamp(const Stamp& s, int top, int end) {
    const Tile& t = stitches.now[s.kind];
    float X = px(s.x), Y = py(s.y), co = std::cos(s.turn), si = std::sin(s.turn), ex = Tile::X * s.sx * scale, ey = Tile::Y * s.sy * scale;
    float bx = std::abs(co) * ex + std::abs(si) * ey, by = std::abs(si) * ex + std::abs(co) * ey;
    int x0 = std::max(0, int(X - bx)), x1 = std::min(w - 1, int(X + bx)), y0 = std::max(top, int(Y - by)), y1 = std::min(end - 1, int(Y + by));
    float ix = 1 / s.sx, iy = 1 / s.sy;
    for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) {
      float dx = x + .5f - X, dy = y + .5f - Y, u = (dx * co + dy * si) * ix + Tile::X * scale - .5f, v = (-dx * si + dy * co) * iy + Tile::Y * scale - .5f;
      int i = int(u), j = int(v); if (u < 0 || v < 0 || i + 1 >= t.w || j + 1 >= t.h) continue;
      float f = u - i, e = v - j; const auto *a = &t.at[j * t.w + i], *b_ = a + t.w;
      float w0 = (1 - f) * (1 - e), w1 = f * (1 - e), w2 = (1 - f) * e, w3 = f * e, sum = 0, c[4] = {0, 0, 0, 0};
      auto add = [&](const std::array<float, 4>& p, float q) { if (p[0] > -1) { sum += q; for (int n = 0; n < 4; ++n) c[n] += p[n] * q; } };
      add(a[0], w0); add(a[1], w1); add(b_[0], w2); add(b_[1], w3);
      if (sum < .5f) continue;
      float inv = 1 / sum, up = c[0] * inv + s.z + (dx * -s.tx + dy * -s.ty) / scale * .8f;
      int q = y * w + x; if (up <= z[q]) continue;
      float l = c[3] * inv;
      z[q] = up; nx[q] = c[1] * inv + s.tx; ny[q] = c[2] * inv + s.ty; r[q] = s.c.r * l; g[q] = s.c.g * l; b[q] = s.c.b * l;
    }
  }
  /** Rounds, twists, and roughens a line of points into yarn. */
  void yarn(const Yarn& t, int top, int end) {
    float run = t.run, all = run; for (size_t i = 1; i < t.p.size(); ++i) all += std::hypot(t.p[i].x - t.p[i - 1].x, t.p[i].y - t.p[i - 1].y);
    for (size_t i = 0; i + 1 < t.p.size(); ++i) {
      auto a = t.p[i], b_ = t.p[i + 1];
      float ax = px(a.x), ay = py(a.y), dx = px(b_.x) - ax, dy = py(b_.y) - ay, l2 = dx * dx + dy * dy, len = std::hypot(b_.x - a.x, b_.y - a.y), rr = t.r; if (t.loose0) rr *= std::min(1.f, .22f + run * .55f); if (t.loose1) rr *= std::min(1.f, .22f + (all - run) * .55f); float R = rr * scale;
      int y0 = std::max(top, int(std::min(ay, ay + dy) - R)), y1 = std::min(end - 1, int(std::max(ay, ay + dy) + R) + 1), x0 = std::max(0, int(std::min(ax, ax + dx) - R)), x1 = std::min(w - 1, int(std::max(ax, ax + dx) + R) + 1);
      float il = 1 / std::sqrt(std::max(l2, 1e-6f)), tx = dx * il, ty = dy * il;
      for (int y = y0; y <= y1; ++y) for (int x = x0; x <= x1; ++x) {
        float qx = x + .5f - ax, qy = y + .5f - ay, f = clamp01((qx * dx + qy * dy) / std::max(l2, 1e-6f)), ox = qx - dx * f, oy = qy - dy * f, d2 = ox * ox + oy * oy;
        if (d2 >= R * R) continue;
        float n = std::sqrt(1 - d2 / (R * R)), zz = lerp(a.z, b_.z, f) + rr * n; int q = y * w + x;
        if (zz <= z[q]) continue;
        float side = (-ox * ty + oy * tx) / R, ang = std::asin(std::clamp(side, -.99f, .99f)), along = (run + len * f) / t.r;
        float ply = std::cos(1.75f * along + 2.1f * ang), dp = -std::sin(1.75f * along + 2.1f * ang), fib = noise(along * 1.6f + ang, (ang - .35f * along) * 7 + 90, 5) - .5f;
        float k = std::min(2.6f, 1 / std::max(n, .2f)), gx = ox / R * k, gy = oy / R * k, m = -.42f * dp;
        z[q] = zz + .05f * ply * t.r; nx[q] = gx + m * (tx * .8f - ty * .55f); ny[q] = gy + m * (ty * .8f + tx * .55f);
        float lit = 1.f + .20f * ply + .5f * fib; r[q] = t.c.r * lit; g[q] = t.c.g * lit; b[q] = t.c.b * lit;
      }
      run += len;
    }
  }

  /** Lights the sheet with the lamp and the sky, draws the loose fibers in that light, and gathers it into `out`. */
  void light(int seed) {
    int q4 = 4, bw = w / q4 + 1, bh = h / q4 + 1; std::vector<float> lo(bw * bh), tmp(bw * bh);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y) for (int x = 0; x < bw; ++x) { float s = 0; int n = 0; for (int j = 0; j < 4; j += 1) for (int i = 0; i < 4; i += 2) { int X = x * 4 + i, Y = y * 4 + j; if (X < w && Y < h) { s += std::max(-.1f, z[Y * w + X]); ++n; } } lo[y * bw + x] = n ? s / n : 0; }
    int rad = std::max(1, int(scale * .55f / q4));
    for (int rep = 0; rep < 2; ++rep) {
#pragma omp parallel for
      for (int y = 0; y < bh; ++y) { float s = 0; for (int i = -rad; i <= rad; ++i) s += lo[y * bw + std::clamp(i, 0, bw - 1)]; for (int x = 0; x < bw; ++x) { tmp[y * bw + x] = s / (2 * rad + 1); s += lo[y * bw + std::min(bw - 1, x + rad + 1)] - lo[y * bw + std::max(0, x - rad)]; } }
#pragma omp parallel for
      for (int x = 0; x < bw; ++x) { float s = 0; for (int i = -rad; i <= rad; ++i) s += tmp[std::clamp(i, 0, bh - 1) * bw + x]; for (int y = 0; y < bh; ++y) { lo[y * bw + x] = s / (2 * rad + 1); s += tmp[std::min(bh - 1, y + rad + 1) * bw + x] - tmp[std::max(0, y - rad) * bw + x]; } }
    }
    // The lamp hangs left of the frame and above its middle, close enough that its light falls off across the picture.
    const float lx = -.42f * w, ly = .22f * h, lz = .60f * w;
    const C3 lamp = C3{lerp(1.30f, 1.48f, dusk), lerp(.93f, .84f, dusk), lerp(.60f, .40f, dusk)} * (2.75f * warm), sky = C3{.30f, .36f, .50f} * (.62f + .30f * night);
    static const float steps[9] = {.12f, .24f, .40f, .60f, .86f, 1.2f, 1.7f, 2.4f, 3.4f};
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; ++y) {
      for (int x = 0; x < w; ++x) {
        int q = y * w + x; float dx = lx - x, dy = ly - y, d = std::sqrt(dx * dx + dy * dy + lz * lz), id = 1 / d, Lx = dx * id, Ly = dy * id, Lz = lz * id;
        float flat = std::sqrt(Lx * Lx + Ly * Ly), ux = Lx / flat, uy = Ly / flat, slope = Lz / flat, h0 = z[q], dark = 0;
        for (float s : steps) {
          int X = int(x + ux * s * scale), Y = int(y + uy * s * scale); if (X < 0 || Y < 0 || X >= w || Y >= h) break;
          float over = (z[Y * w + X] - h0 - slope * s * .92f - .02f) / (.09f + .16f * s); dark = std::max(dark, over);
        }
        float shade = 1 - .93f * clamp01(dark), n = 1 / std::sqrt(nx[q] * nx[q] + ny[q] * ny[q] + 1), NX = nx[q] * n, NY = ny[q] * n, NZ = n;
        float dl = (NX * Lx + NY * Ly + NZ * Lz + .12f) / 1.12f, fall = std::pow(.88f * w / d, 1.7f) * 1.25f;
        float bl = lo[std::min(bh - 1, y / 4) * bw + std::min(bw - 1, x / 4)], ao = std::clamp(1 - .95f * (bl - h0 + .10f), .16f, 1.12f);
        float pile = std::pow(1 - NZ, 2.f) * .35f * shade;                                 // wool glows where it is seen along its fibers
        float k = std::max(0.f, dl) * shade * fall * (.45f + .55f * ao) + pile * fall, s = ao * (.62f + .38f * NZ - .16f * NY);
        r[q] *= lamp.r * k + sky.r * s; g[q] *= lamp.g * k + sky.g * s; b[q] *= lamp.b * k + sky.b * s;
      }
    }
    fibers();
    smear();
    gather(seed);
  }
  void fibers() {
#pragma omp parallel for schedule(dynamic, 256)
    for (int i = 0; i < int(hairs.size()); ++i) {
      auto& a = hairs[i]; float X = px(a.x), Y = py(a.y), DX = a.dx * scale, DY = a.dy * scale, len = std::hypot(DX, DY); if (X < -40 || Y < -40 || X > w + 40 || Y > h + 40 || len < 1) continue;
      int cx_ = std::clamp(int(X), 0, w - 1), cy_ = std::clamp(int(Y), 0, h - 1), q0 = cy_ * w + cx_; float seen = (r[q0] + g[q0] + b[q0]), own = a.c.r + a.c.g + a.c.b;
      float lit = std::clamp(seen / std::max(own, .02f), .05f, 2.2f) * .9f + .10f; int n = int(len) + 1;
      for (int s = 0; s <= n; ++s) {
        float f = float(s) / n, e = f * (1 - f) * 4 * a.bend * len, x = X + DX * f - DY / len * e - .5f, y = Y + DY * f + DX / len * e - .5f, al = a.a * (1 - f * .85f); int i0 = int(std::floor(x)), j0 = int(std::floor(y)); float fx = x - i0, fy = y - j0;
        for (int j = 0; j < 2; ++j) for (int k = 0; k < 2; ++k) { int xx = i0 + k, yy = j0 + j; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue; float c = al * (k ? fx : 1 - fx) * (j ? fy : 1 - fy); int q = yy * w + xx; r[q] += (a.c.r * lit - r[q]) * c; g[q] += (a.c.g * lit - g[q]) * c; b[q] += (a.c.b * lit - b[q]) * c; }
      }
    }
  }
  /** Half a frame of open shutter: a fast camera draws the cloth out along its way instead of strobing. */
  void smear() {
    float len = std::hypot(vx, vy) * .5f; if (len < 3) return; int n = std::min(28, int(len / 1.6f) + 2); std::vector<float> t(w * h);
    for (auto* v : {&r, &g, &b}) {
#pragma omp parallel for
      for (int y = 0; y < h; ++y) for (int x = 0; x < w; ++x) { float s = 0; for (int i = 0; i < n; ++i) { float f = (i + .5f) / n - .5f; s += (*v)[std::clamp(int(y + vy * .5f * f), 0, h - 1) * w + std::clamp(int(x + vx * .5f * f), 0, w - 1)]; } t[y * w + x] = s / n; }
      v->swap(t);
    }
  }
  void gather(int seed) {
    float R = std::max(.5f, S * .5f + .22f);
#pragma omp parallel for schedule(static)
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) {
      float X = (x + .5f) * S, Y = (y + .5f) * S, sum = 0; C3 c;
      for (int j = std::max(0, int(Y - R)); j <= std::min(h - 1, int(Y + R)); ++j) for (int i = std::max(0, int(X - R)); i <= std::min(w - 1, int(X + R)); ++i) {
        float a = std::min({1.f, X + R - i, i + 1 - X + R}), e = std::min({1.f, Y + R - j, j + 1 - Y + R}), k = a * e; if (k <= 0) continue; int q = j * w + i; sum += k; c.r += r[q] * k; c.g += g[q] * k; c.b += b[q] * k; }
      float u = (x + .5f) / W - .46f, v = ((y + .5f) / H - .45f), vig = 1 - .62f * std::pow(u * u * 1.25f + v * v * 1.35f, 1.1f), gr = 1 + .006f * (rnd(y * W + x, seed & 1023) - .5f);
      float in[3] = {c.r, c.g, c.b};
      for (int n = 0; n < 3; ++n) { float t = std::max(0.f, in[n] / sum * vig * gr * .80f); t = t * (2.51f * t + .03f) / (t * (2.43f * t + .59f) + .14f); out[(y * W + x) * 3 + n] = uint8_t(std::min(255.f, 255 * std::pow(clamp01(t), 1 / 2.2f) + rnd(x + n * 77, y))); }
    }
  }
};
