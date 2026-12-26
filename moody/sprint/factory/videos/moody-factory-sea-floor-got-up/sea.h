/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The water and what fills it. The floor that gets up is a hundred thousand points in relief: grains of echo while `alive` is 0,
 * animals with their own lights when it is 1. The crowd is the same fish near enough to have a shape.
 */
#pragma once
#include <functional>
#include "boat.h"
#include "guests.h"

/** The slice of sea from the surface down. `alive` runs from the echo's green to real color, `dawn` lifts the sky. */
struct View {
  float t = 0, alive = 0, dawn = 0, lamp = 1, sink = 0;
  float far = 1180, near = 2100, lift = 0, heave = 0, relief = 1, base = .45f, dim = 1, edge = 1;
  float ring[3] = {-1, -1, -1};
  bool bottom = false;
};
constexpr float BOATX = 560, SURF = 452;
inline float swell(float x, float t) { return 5 * std::sin(x * .011f + t * 1.3f) + 3 * std::sin(x * .023f - t * 1.9f) + 1.6f * std::sin(x * .061f + t * 2.7f); }

/** The points of one floor, placed for one moment. */
struct Floor {
  static constexpr int ROWS = 430, COLS = 400;
  struct Dot { float x, y, r, v; int id; };
  std::vector<Dot> dot;
  /** Height over the flat floor for a place across and into the picture. */
  static float height(float X, float z, const View& v) {
    float rough = fbm1(X * .0052f + 31, z * 5.2f + 7, 501), ridge = 1 - std::abs(2 * fbm1(X * .0030f + 11, z * 3.6f + 3, 511) - 1), fine = fbm1(X * .021f, z * 21, 521);
    float h = v.relief * (190 * rough + 210 * ridge * ridge + 55 * fine - 150 + 260 * (fbm1(X * .0016f + 5, z * .9f, 531) - .5f));
    // A sleeper sits up: a back first, a shoulder beside it, and folds that slide off.
    float a = bump((X - 90) / 470) * bump((z - 2.3f) / .72f), b = bump((X + 520) / 300) * bump((z - 2.1f) / .5f); a = 1 - (1 - a) * (1 - a); float fold = std::sin(X * .011f + z * 4 - v.t * 2.2f) * .10f;
    h += v.heave * (640 * a * (1 + fold) + 330 * b * (1 - fold));
    return h + 14 * std::sin(X * .006f + z * 3 + v.t * 1.4f) * (.3f + v.heave + v.alive);
  }
  void pose(const View& v) {
    dot.resize(size_t(ROWS) * COLS);
    const float zf = 3.4f, K = (v.near - v.far) / (1 - 1 / zf), hz = v.near - K;
#pragma omp parallel for schedule(static)
    for (int j = 0; j < ROWS; ++j) {
      float iz0 = lerp(1 / zf, 1, (j + .5f) / ROWS), before = 0;
      for (int i = 0; i < COLS; ++i) {
        int id = j * COLS + i;
        float iz = iz0 + (rnd(id, 1) - .5f) / ROWS, z = 1 / iz, sx = -70 + 1220 * (i + rnd(id, 2)) / COLS, X = (sx - 540) * z;
        float h = height(X, z, v), slope = i ? (h - before) / (1220.f / COLS * z) : 0; before = h;
        float y = hz + K * iz - h * iz - v.lift * iz - v.sink, x = sx;
        float light = clamp01(.42f - slope * .38f) * (.55f + .75f * rnd(id, 3)), depth = lerp(.55f, 1, clamp01((iz - .3f) * 2)), ragged = 1;
        if (v.edge < 1) ragged = clamp01((v.edge + .25f * (rnd(id, 9) - .5f) + .22f * (fbm1(sx * .008f, 3, 541) - .5f) - (iz - .294f) / .706f) * 9);
        float seen = v.base, D = std::hypot(x - BOATX, y - (SURF - v.sink));
        for (float R : v.ring) if (R > 0) { float d = (D - R) / 30; seen += 2.0f * std::exp(-d * d) + (D < R ? .85f * std::exp(-(R - D) / 620) : 0); }
        dot[size_t(id)] = {x, y, (1.75f + 2.1f * iz) * (.75f + .6f * rnd(id, 4)), light * depth * ragged * seen * v.dim, id};
        if (ragged < .05f) dot[size_t(id)].r = 0;
      }
    }
  }
  void draw(const Brush& b, const View& v) const {
    const P3 low = hex(0x0a3b2b), high = hex(0xc4ffd9);
    const P3 kin[5] = {hex(0x4a9be6), hex(0x86c8ff), hex(0xffeccb), hex(0xe58aa4), hex(0x3fd0d6)};
    for (const Dot& d : dot) {
      if (d.r <= 0) continue;
      float py = d.y * b.s.S; if (py < b.top - 8 || py > b.bottom + 8) continue;
      float g = d.v; P3 c = lerp(low, high, clamp01(g)) * std::min(g * 1.05f + .02f, 1.8f);
      if (v.alive > 0) {
        float k = rnd(d.id, 5), tw = .5f + .5f * std::sin(v.t * (1.5f + 3 * rnd(d.id, 6)) + 40 * rnd(d.id, 7)), spark = rnd(d.id, 8) > .90f ? 1.f : 0.f;
        P3 own = kin[k < .52f ? 0 : k < .80f ? 1 : k < .87f ? 2 : k < .92f ? 3 : 4];
        c = lerp(c, own * (g * (.08f + .20f * tw) + spark * (.25f + 3.4f * tw * tw * tw) * std::min(1.f, g * 1.6f)) + P3{.003f, .016f, .034f}, v.alive);
        b.point(d.x, d.y, d.r * lerp(1, spark > 0 ? 1.15f : .92f, v.alive), c, lerp(.94f, .80f, v.alive));
        // A tail, so that a grain is a fish that climbs.
        if (rnd(d.id, 10) < .45f) { float w = (rnd(d.id, 11) - .5f) * 1.5f + .35f * std::sin(v.t * 9 + d.id); for (int j = 1; j < 4; ++j) b.point(d.x + d.r * j * .95f * std::sin(w), d.y + d.r * j * .95f * std::cos(w), d.r * (1 - .24f * j), c, .75f * v.alive); }
      } else b.point(d.x, d.y, d.r, c, .94f);
    }
    // Grains that lose their hold: they come off the ragged underside of the false floor, dim until a ring goes by.
    if (v.edge < 1) for (int i = 0; i < 1100; ++i) {
      float turn_ = v.t * (.16f + .22f * rnd(i, 21)) + rnd(i, 22), life = turn_ - std::floor(turn_), x = -40 + 1160 * rnd(i, 23), small = rnd(i, 25), gap = fbm1(x * .0065f + 3, 5.f, 543);
      if (rnd(i, 28) > 1.7f * gap - .22f) continue;
      float y = lerp(v.far, v.near, .80f) - v.lift - v.sink + 230 * (fbm1(x * .008f, 3, 541) - .5f) + 320 * (gap - .5f) + 150 * rnd(i, 26) * rnd(i, 27) + life * life * 300 * (.3f + rnd(i, 24)), D = std::hypot(x - BOATX, y - (SURF - v.sink)), seen = .16f;
      for (float R : v.ring) if (R > 0) { float d = (D - R) / 34; seen += std::exp(-d * d) + (D < R ? .35f * std::exp(-(R - D) / 420) : 0); }
      b.point(x + 14 * std::sin(life * 7 + i), y, .8f + 2.6f * small * small * small, lerp(P3{.10f, .34f, .20f}, P3{.42f, .95f, .60f}, small * small), std::sin(life * 3.14f) * seen * (.35f + .65f * rnd(i, 29)) * v.dim, .8f);
    }
    // Grains that drift down from what gets up.
    if (v.heave > .02f) for (int i = 0; i < 900; ++i) {
      float life = std::fmod(v.t * (.35f + .4f * rnd(i, 21)) + rnd(i, 22), 1.f), x = -40 + 1160 * rnd(i, 23), top = lerp(v.far, v.near, .35f) - 620 * v.heave * bump((x - 600) / 300) + 60;
      float y = top + 30 + 230 * rnd(i, 26) * rnd(i, 27) + (1 - bump((x - 540) / 420)) * 60 + life * life * 420 * (.5f + rnd(i, 24)); float a = std::sin(life * 3.14f) * clamp01(v.heave * 1.6f) * v.dim;
      b.point(x + 14 * std::sin(life * 7 + i), y, 1.2f + 2.f * rnd(i, 25), lerp(P3{.28f, .75f, .45f}, P3{.35f, .7f, 1.f}, v.alive) * .8f, a, .8f);
    }
  }
};

/** Flakes that hang in all deep water: `scroll` moves them past the lens, the near ones faster and out of focus. */
inline void snow(const Brush& b, float t, float scroll, int n, P3 c, float a, float top = -50, float streak = 0) {
  for (int i = 0; i < n; ++i) {
    float z = .7f + 4.3f * rnd(i, 31), iz = 1 / z, span = 2100 - top, v = rnd(i, 32) + (scroll * iz + t * 9 * (.4f + rnd(i, 33))) / span; v -= std::floor(v);
    float x = -60 + 1200 * rnd(i, 34) + 22 * iz * drift(t * .5f, i), y = top + span * v, r = (z < 1.15f ? 9.f : 2.2f) * iz * (.6f + .8f * rnd(i, 35));
    if (r > 5) b.disk(x, y, r * 1.5f, c, a * .045f); else { b.point(x, y, r, c, a * (.25f + .6f * iz), 1); if (streak > 0) for (int k = 1; k < 7; ++k) b.point(x, y + streak * iz * k / 6, r * .9f, c, a * .3f * iz, 1); }
  }
}

/** The scratches, bands, and grit of an old paper trace, over everything. */
inline void trace(const Brush& b, float t, float a) {
  b.all([&](F x, F y, V3& c, F& al) {
    int f = int(t * 15);
    F line = noise2(x * F(.55f), y * F(.0011f) + F(float(f) * 3.1f), 601), grit = noise2(x * F(.6f), y * F(.6f), 603 + f % 7), band = noise2(F(2.f), y * F(.02f) - F(t * 3), 607);
    c = V3(F(0.f)); al = sat(smooth(F(.86f), F(.99f), line) * F(.55f) + (grit - F(.35f)) * F(.55f) + (band - F(.6f)) * F(.35f)) * F(a);
  });
  for (int i = 0; i < 5; ++i) {
    int f = int(t * 12) * 7 + i; if (rnd(f, 41) > .45f) continue;
    float x = 1080 * rnd(f, 42), y0 = 1900 * rnd(f, 43);
    b.fill(x - 3, y0, x + 3, y0 + 200 + 700 * rnd(f, 44), [&](F X, F Y, V3& c, F& al) { c = V3(F(.10f), F(.26f), F(.16f)); al = vexp(-sq((X - F(x) - vsin(Y * F(.01f)) * F(1.5f)) * F(1.1f))) * F(.5f * a); }, 1);
  }
}

/** Sky, sea, boat, and floor; `greet` as `s` of `Person`. */
inline void slice(const Brush& b, const View& v, const Boat& boat, const Floor& floor, const Floor* bottom, const View* deep, float greet = -9) {
  const float t = v.t, surf = SURF - v.sink, live = v.alive;
  const P3 night = lerp(lerp(P3{.0006f, .0022f, .0022f}, P3{.004f, .007f, .026f}, live), P3{.13f, .17f, .22f}, v.dawn * .8f), glow = lerp(lerp(P3{.001f, .006f, .005f}, P3{.010f, .030f, .065f}, live), P3{.40f, .36f, .36f}, v.dawn * .8f);
  const P3 top = lerp(lerp(P3{.0015f, .010f, .008f}, P3{.008f, .062f, .105f}, live), P3{.07f, .17f, .21f}, v.dawn * .75f), low = lerp(P3{.0003f, .0016f, .0016f}, P3{.0014f, .0030f, .017f}, live);
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F s = F(surf) + F(5.f) * vsin(x * F(.011f) + F(t * 1.3f)) + F(3.f) * vsin(x * F(.023f) - F(t * 1.9f)) + F(1.6f) * vsin(x * F(.061f) + F(t * 2.7f));
    F up = sat((s - y) * F(1 / 460.f)), haze = fbm2(x * F(.0022f) + F(t * .02f), y * F(.007f), 551);
    V3 sky = mix(wide(glow), wide(night), smooth(F(0.f), F(1.f), up)) * (F(.75f) + F(.5f) * haze);
    F down = vmax(y - s, 0.f), murk = fbm2(x * F(.0026f), y * F(.0016f) - F(t * .05f), 553), ray = noise2((x - F(540.f)) / (down * F(.0011f) + F(1.f)) * F(.008f) + F(t * .10f), F(t * .16f), 555);
    V3 sea = mix(wide(low), wide(top), vexp(-down * F(1 / 430.f)) * (F(.55f) + F(.9f) * murk)) + wide(top) * vexp(-down * F(1 / 300.f)) * smooth(F(.45f), F(.9f), ray) * F(.9f * live);
    // The lamp's light in the water: broken on the swell, then a soft column.
    F wob = (noise2(F(t * .8f), y * F(.045f) - F(t * 2.f), 557) - F(.5f)) * (F(26.f) + down * F(.20f)), col = vexp(-sq((x - F(BOATX + 8) - wob) / (F(20.f) + down * F(.16f)))) * vexp(-down * F(1 / 210.f)) * smooth(F(0.f), F(8.f), down);
    sea += wide(P3{1.f, .40f, .065f}) * col * (F(.30f) + F(.75f) * smooth(F(.35f), F(.8f), noise2(x * F(.02f), y * F(.09f) - F(t * 2.4f), 559))) * F(.62f * v.lamp);
    F skin = vexp(-sq((y - s) * F(1 / 2.6f)));
    c = mix(sky, sea, smooth(F(-1.2f), F(1.2f), y - s)) + wide(lerp(P3{.10f, .34f, .21f}, lerp(P3{.10f, .22f, .32f}, P3{.42f, .44f, .46f}, v.dawn), live)) * skin * F(.9f);
  });
  if (live > 0) for (int i = 0; i < 260; ++i) {
    float x = 1080 * rnd(i, 51), y = (surf - 24) * rnd(i, 52), tw = .6f + .4f * std::sin(t * (2 + 3 * rnd(i, 54)) + i);
    b.point(x, y, .8f + 1.5f * rnd(i, 53) * rnd(i, 55), rnd(i, 56) > .8f ? P3{1.f, .86f, .66f} : P3{.7f, .84f, 1.f}, live * (1 - v.dawn) * tw * .8f, 1);
  }
  if (bottom) bottom->draw(b, *deep);
  floor.draw(b, v);
  // The ping: a thin ring that falls through the water and is not quite round.
  for (float R : v.ring) if (R > 6) b.fill(0, surf, 1080, 1920, [&](F x, F y, V3& c, F& a) {
    F dx = x - F(BOATX), dy = y - F(surf), D = vsqrt(dx * dx + dy * dy), e = (D - F(R)) + (noise2(x * F(.02f), y * F(.02f), 561) - F(.5f)) * F(5.f), side = smooth(F(.05f), F(.55f), dy / vmax(D, 1.f));
    a = (vexp(-sq(e * F(1 / 2.6f))) + vexp(-sq((e + F(17.f)) * F(1 / 3.f))) * F(.30f) + sel(e < F(0.f), vexp(e * F(1 / 70.f)), F(0.f)) * F(.09f)) * side * F(std::exp(-R / 1500)) * smooth(F(0.f), F(6.f), dy);
    c = wide(lerp(P3{.62f, 1.25f, .82f}, P3{.5f, 1.f, 1.2f}, live));
  }, 1);
  boat.put(b, BOATX, surf + swell(BOATX, t) - 2, 1.12f, .022f * std::sin(t * 1.3f + 1), Person(greet, t), 1 - live, v.lamp, lerp(glow, P3{.02f, .05f, .10f}, live * (1 - v.dawn)));
}

/** A stretch of an animal's body with some room around it. */
struct Rod {
  P2 a, b;
  float r;
};
/** How much water lies between two of them; below 0 they touch. */
inline float between(const Rod& p, const Rod& q) {
  auto side = [](P2 a, P2 b, P2 c) { return (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x); };
  auto off = [](P2 a, P2 b, P2 c) { P2 e = b - a, w = c - a; float h = clamp01((w.x * e.x + w.y * e.y) / std::max(e.x * e.x + e.y * e.y, 1e-6f)); return len(w - e * h); };
  if (side(p.a, p.b, q.a) * side(p.a, p.b, q.b) < 0 && side(q.a, q.b, p.a) * side(q.a, q.b, p.b) < 0) return -p.r - q.r;
  return std::min(std::min(off(p.a, p.b, q.a), off(p.a, p.b, q.b)), std::min(off(q.a, q.b, p.a), off(q.a, q.b, p.b))) - p.r - q.r;
}

/**
 * Fish near enough to have a shape, in clumps with gaps between them; the far ones are only their lights. Whoever is longer than
 * `LARGE` was chosen by its whole way through the shot: it lies over none of the other large ones and over no guest, and it
 * holds itself nearly as its neighbors do.
 */
struct Crowd {
  static constexpr float LARGE = 78;
  struct One { float u, v, z, size, seed; int side = 0; float length() const { return 330 / z * size; } };
  /** What `draw` gets for a moment. */
  struct Flow { float scroll, nose, go; };
  /** One shot from `from` to `to`; `guests` are the bodies to keep clear of, and `bias` as in `draw`. */
  struct Shot {
    float from, to;
    std::function<Flow(float)> flow;
    std::function<std::vector<Rod>(float)> guests;
    float bias = 0;
    int large = 100;
  };
  std::vector<One> one;
  Crowd(int n, float zNear, float zFar, int seed, const Shot* shot = nullptr) {
    for (int i = 0; int(one.size()) < n && i < n * 40; ++i) {
      float u = rnd(i, seed), v = rnd(i, seed + 1), z = zNear * std::pow(zFar / zNear, std::pow(rnd(i, seed + 2), .72f));
      if (fbm1(u * 4.2f + z, v * 6.4f, seed) < .40f + .16f * rnd(i, seed + 3)) continue;
      one.push_back({u, v, z, .75f + .5f * rnd(i, seed + 4), rnd(i, seed + 5) * 100});
    }
    if (shot) { std::erase_if(one, [](const One& o) { return o.length() > LARGE; }); choose(*shot, zNear, seed); }
    std::sort(one.begin(), one.end(), [](const One& a, const One& b) { return !a.side == !b.side ? a.z > b.z : !a.side; });
  }
  /** Adds the large ones: a few out of focus in front, then the near ones, then those of middle size in the gaps. */
  void choose(const Shot& s, float zNear, int seed) {
    std::vector<float> when; std::vector<Flow> flow; std::vector<std::vector<Rod>> guests, ways; std::vector<One> kept;
    for (float t = s.from; t <= s.to; t += .05f) { when.push_back(t); flow.push_back(s.flow(t)); guests.push_back(s.guests(t)); }
    for (int i = 0; i < 40000 && int(kept.size()) < s.large; ++i) {
      const int tier = i < 1200 ? 0 : i < 12000 ? 1 : 2; const float r = rnd(i, seed + 12);
      if (int(kept.size()) >= (tier == 0 ? 2 : tier == 1 ? s.large / 5 : s.large)) continue;
      One o{rnd(i, seed + 10), rnd(i, seed + 11), tier == 0 ? zNear + .12f * r : tier == 1 ? 1.15f + .45f * r : 1.6f + 2.5f * r, .86f + .28f * rnd(i, seed + 13), rnd(i, seed + 14) * 100};
      if (o.length() <= LARGE || (tier && fbm1(o.u * 5.2f, o.v * 7.5f, seed + 15) < .37f)) continue;
      o.side = std::sin(o.u * 5.1f + o.v * 3.7f) > -s.bias ? 1 : -1;
      std::vector<Rod> way; bool good = true, seen = false;
      for (size_t k = 0; k < when.size() && good; ++k) {
        const Rod a = body(o, when[k], flow[k]); way.push_back(a);
        seen |= std::max(a.a.x, a.b.x) > 0 && std::min(a.a.x, a.b.x) < 1080 && std::max(a.a.y, a.b.y) > 0 && std::min(a.a.y, a.b.y) < 1920;
        for (const Rod& g : guests[k]) if (between(a, g) < 0) { good = false; break; }
        for (size_t j = 0; j < kept.size() && good; ++j) if (between(a, ways[j][k]) < (kept[j].side == o.side ? 0 : .30f * o.length())) good = false;
      }
      if (good && seen) { kept.push_back(o); ways.push_back(way); }
    }
    one.insert(one.end(), kept.begin(), kept.end());
  }
  struct Held { float x, y, lean, turn; };
  /** Where a large fish is, and how it holds itself: as the water around it says, with a little of its own. */
  static Held held(const One& o, float t, const Flow& w) {
    const int id = int(o.seed * 977); const float iz = 1 / o.z;
    float v = o.v + w.scroll * iz / 2700, u = o.u + o.side * w.go * iz * (.92f + .16f * rnd(id, 62)) / 1700; v -= std::floor(v); u -= std::floor(u);
    const float x = -310 + 1700 * u + 13 * iz * drift(t * .8f, id), y = -390 + 2700 * v + 11 * iz * drift(t * .9f, id + 50);
    return {x, y, w.nose + .14f * std::sin(x * .0031f + y * .0019f + t * .6f) + .05f * drift(t * .7f, id + 9), .40f * std::sin(x * .0026f - y * .0012f + t * .55f) + .16f * drift(t * .45f, id + 21)};
  }
  static Rod body(const One& o, float t, const Flow& w) {
    const Held h = held(o, t, w); const float L = o.length(); const P2 tail{-o.side * std::cos(h.lean), std::sin(h.lean)};
    return {P2{h.x, h.y} + tail * (-.36f * L), P2{h.x, h.y} + tail * (.56f * L), .135f * L};
  }
  /**
   * `scroll` carries all of them down the picture; `nose` is how steeply they climb; `go` how far they have swum; `air` is the color
   * they fade into; `ringAt` the radius of an echo around (540, `ringY`); `open` leaves room around the middle for whoever plays there.
   */
  void draw(const Brush& b, const School& school, float t, float scroll, float nose, float go, P3 tint, P3 air, float alpha, float ringAt = -1, float ringY = -900, float open = 0, float swim = 1, float bias = 0) const {
    for (const One& o : one) {
      int id = int(o.seed * 977); float iz = 1 / o.z, away = clamp01((o.z - 1) / 6.5f), L = o.length(), x, y, lean, turn; bool right;
      if (o.side) { const Held h = held(o, t, {scroll, nose, go}); x = h.x; y = h.y; lean = h.lean; turn = h.turn; right = o.side > 0; }
      else {
        right = std::sin(o.u * 5.1f + o.v * 3.7f + o.z) + .7f * (rnd(id, 61) - .5f) > -bias;
        float v = o.v + scroll * iz / 2700, u = o.u + (right ? 1 : -1) * go * iz * (.7f + .6f * rnd(id, 62)) / 1700; v -= std::floor(v); u -= std::floor(u);
        x = -310 + 1700 * u + 26 * iz * drift(t * .8f, id); y = -390 + 2700 * v + 22 * iz * drift(t * .9f, id + 50);
        if (open > 0 && o.z < 3) { float dx = (x - 540) / 430, dy = (y - 860) / 430, d = dx * dx + dy * dy; if (d < open) { float k = std::sqrt(open / std::max(d, .02f)); x = 540 + dx * 430 * k; y = 860 + dy * 430 * k; } }
        lean = nose + .22f * drift(t * .7f, id + 9) + .18f * (rnd(id, 63) - .5f); turn = TURN * drift(t * .45f + o.u * 3, id + 21);
      }
      float beat = (t * (8 + 5 * rnd(id, 64))) * swim + o.seed;
      float hit = 0; if (ringAt > 0) { float d = (std::hypot(x - 540, y - ringY) - ringAt) / 55; hit = d < 0 ? std::exp(d * .55f) : std::exp(-d * d * 4); }
      float blur = o.z < 1 ? (1 - o.z) * 7 : clamp01((o.z - 3.5f) / 4) * .8f;
      if (L > 26) {
        school.put(b, turn, beat, x, y, L, lean, right, tint * (1 + hit * .9f), air, away * .72f, alpha * (o.z < .8f ? .8f : 1), blur);
        if (o.z > 1.2f) b.light(x, y, L * .20f, tint * P3{.04f, .13f, .24f}, .22f * alpha * (1 - away));
      } else { b.point(x, y, std::max(1.1f, L * .07f), tint * P3{.55f, .85f, 1.f}, .5f * alpha, 1); b.point(x + L * .22f, y + 1, std::max(1.f, L * .05f), tint * P3{1.f, .85f, .6f}, .35f * alpha, 1); }
      if (hit > .03f) { b.light(x + (right ? 1 : -1) * L * .04f, y, std::max(3.f, L * .055f), {1.2f, 2.0f, 1.8f}, hit * 1.6f * alpha); b.light(x, y, L * .16f, {.12f, .42f, .40f}, hit * alpha * .8f); }
    }
  }
};

/**
 * The near fish of the day, in drifts that dive and rise together. Whoever is drawn large or at middle size was chosen by its whole
 * way through the shot: it never lies over another of them, and the large ones stay out of the words' place.
 */
struct Drifts {
  struct One { float u, v, z, size; int id; };
  /** Where the lens and the crowd are at a moment: as in `Crowd::draw`. */
  struct Tide { float scroll, nose, go; };
  struct Seen { float x, y, length, lean; };
  std::vector<One> one;
  /** The largest fish stay out of the caption's whole band until `read`, when its last word is gone. */
  Drifts(const std::function<Tide(float)>& tide, float from, float to, float read) {
    std::vector<Tide> when; std::vector<float> at; for (float t = from; t <= to; t += .025f) { at.push_back(t); when.push_back(tide(t)); }
    std::vector<std::vector<Seen>> ways;
    for (int i = 0; i < 14000 && one.size() < 80; ++i) {
      float r = rnd(i, 703); int tier = i < 1500 ? 0 : i < 7000 ? 1 : 2;
      One o{rnd(i, 701), rnd(i, 702), tier == 0 ? .62f + .10f * r : tier == 1 ? 1.22f + .16f * r : 1.8f + .4f * r, .92f + .16f * rnd(i, 704), i};
      if (int(one.size()) >= (tier == 0 ? 5 : tier == 1 ? 34 : 80) || (tier && fbm1(o.u * 5.2f, o.v * 7.5f, 707) < .47f)) continue;
      std::vector<Seen> way; bool good = true; float close = 1e9f;
      for (size_t k = 0; k < at.size() && good; ++k) {
        Seen a = place(o, at[k], when[k]); way.push_back(a);
        float ex = a.length * (.5f * std::abs(std::cos(a.lean)) + .1f), ey = a.length * (.5f * std::abs(std::sin(a.lean)) + .1f); close = std::min(close, std::hypot(a.x - 540, a.y - 960) - a.length);
        if (tier == 0 && at[k] < read && std::abs(a.x - 540) < 540 + ex && std::abs(a.y - 1450) < 115 + ey) good = false;
        if (tier == 1 && std::abs(a.x - 520) < 215 + ex * .6f && std::abs(a.y - 1450) < 70 + ey * .5f) good = false;
        for (size_t j = 0; j < ways.size() && good; ++j) {
          const Seen& c = ways[j][k]; float s = .5f * (a.lean + c.lean), dx = a.x - c.x, dy = a.y - c.y, along = dx * std::cos(s) - dy * std::sin(s), side = dx * std::sin(s) + dy * std::cos(s), both = .5f * (a.length + c.length);
          if (std::hypot(along / (both * 1.12f), side / (both * .42f)) < 1) good = false;
        }
      }
      if (good && close < 1000) { one.push_back(o); ways.push_back(way); }
    }
    std::sort(one.begin(), one.end(), [](const One& a, const One& b) { return a.z > b.z; });
  }
  static Seen place(const One& o, float t, const Tide& w) {
    float iz = 1 / o.z, v = o.v + w.scroll * iz / 2900, u = o.u + w.go * iz / 1800; v -= std::floor(v); u -= std::floor(u);
    float x = -360 + 1800 * u + 12 * iz * drift(t * .8f, o.id), y = -490 + 2900 * v + 12 * iz * drift(t * .9f, o.id + 50);
    return {x, y, 330 * iz * o.size, w.nose + .15f * std::sin(x * .0031f + y * .0019f + t * .9f) + .07f * drift(t * .7f, o.id + 9)};
  }
  void draw(const Brush& b, const School& school, float t, const Tide& w, P3 tint, P3 air, float swim = 1) const {
    for (const One& o : one) {
      Seen a = place(o, t, w); float away = clamp01((o.z - 1) / 6.5f), turn = .55f * std::sin(a.x * .0024f + t * .6f) + .16f * drift(t * .5f, o.id + 21);
      school.put(b, turn, t * (8 + 5 * rnd(o.id, 64)) * swim + o.id, a.x, a.y, a.length, a.lean, true, tint, air, away * .72f, o.z < 1 ? .85f : 1, o.z < 1 ? 1.6f : 0);
      if (o.z > 1.1f) b.light(a.x, a.y, a.length * .20f, tint * P3{.04f, .13f, .24f}, .22f * (1 - away));
    }
  }
};

/** Open water in color: `day` brings the sun's shaft, `dusk` turns it to copper; both at 0 leave the animals' own light. */
inline void water(const Brush& b, float t, float scroll, float day, float dusk, float depth) {
  const P3 deep = lerp(P3{.0022f, .0060f, .026f}, P3{.004f, .040f, .066f}, day), high = lerp(lerp(P3{.006f, .046f, .074f}, P3{.050f, .34f, .42f}, day), P3{.30f, .15f, .085f}, dusk * day), beam = lerp(P3{.75f, 1.05f, .86f}, P3{1.5f, .58f, .16f}, dusk);
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F q = y * F(1 / 1920.f), m = fbm2(x * F(.0021f) + F(t * .03f), (y - F(scroll * .25f)) * F(.0016f), 571), n = noise2(x * F(.006f) - F(t * .05f), (y - F(scroll * .4f)) * F(.005f), 575);
    c = mix(wide(high), wide(deep), smooth(F(-.25f), F(depth), q + (m - F(.5f)) * F(.55f))) * (F(.62f) + F(.55f) * m + F(.22f) * n);
    if (day > 0) {
      F ang = (x - F(640.f)) / (y + F(520.f)), w = noise2(ang * F(15.f) + F(t * .25f), F(t * .3f), 577) * F(.6f) + noise2(ang * F(37.f) - F(t * .3f), F(t * .4f), 578) * F(.4f);
      F core = vexp(-sq((ang + F(.10f)) * F(3.4f))), fan = core * (F(.30f) + F(1.5f) * smooth(F(.32f), F(.85f), w)) * vexp(-y * F(1 / lerp(500, 1150, day)));
      c += wide(beam) * fan * F(.62f * day);
      F ripple = noise2(x * F(.010f) + F(t * .7f), y * F(.045f) - F(t * .5f), 579); c += wide(beam) * smooth(F(.5f), F(.95f), ripple) * vexp(-y * F(1 / 130.f)) * F(.75f * day);
    }
  });
}

/** The wall of grains that turn out to be eyes. */
struct Eyes {
  struct One { float x, y, r, z; int id; };
  std::vector<One> one;
  static constexpr float HX = 430, HY = 830, HR = 74;
  Eyes() {
    for (int j = -9; j < 45; ++j) for (int i = -5; i < 23; ++i) {
      int id = j * 40 + i + 400; float x = (i + (j & 1) * .5f + .55f * (rnd(id, 71) - .5f)) * 72, y = (j + .55f * (rnd(id, 72) - .5f)) * 60, r = 24 + 27 * rnd(id, 73) * rnd(id, 74) + 6;
      if (std::hypot(x - HX, y - HY) < HR + r * .45f) continue;
      one.push_back({x, y, r, r + 9 * rnd(id, 75), id});
    }
    one.push_back({HX, HY, HR, 999, 0});
    std::sort(one.begin(), one.end(), [](const One& a, const One& b) { return a.z < b.z; });
  }
  /** `first`, `some`, `all`: when the first one, a hundred, and the rest wake. `out` clears them from the first eye outward. */
  void draw(const Brush& b, float t, float zoom, float first, float some, float all, float out) const {
    b.all([&](F x, F y, V3& c, F& a) { F n = noise2(x * F(.35f), y * F(.35f), 581), m = fbm2(x * F(.01f), y * F(.01f), 582); c = V3(F(.006f), F(.030f), F(.018f)) * n * (F(.4f) + m); a = F(1.f); if (out > 0) a = smooth(F(0.f), F(260.f), vsqrt(sq(x - F(HX)) + sq(y - F(HY))) - F(out)); });
    for (const One& o : one) {
      float dist = std::hypot(o.x - HX, o.y - HY), jig = 3 * drift(t * .8f, o.id), x = HX + (o.x - HX) * zoom + jig, y = HY + (o.y - HY) * zoom + 3 * drift(t * .7f, o.id + 5), r = o.r * zoom, fade = 1;
      if (o.id == 0) { x = HX; y = HY; }
      if (out > 0) { fade = clamp01((dist * zoom - out) / 200); if (o.id == 0) fade = 0; r *= .6f + .4f * fade; }
      if (fade <= 0) continue;
      float wake = o.id == 0 ? first : (rnd(o.id, 76) < .16f ? some + dist * .00022f + .22f * rnd(o.id, 77) : all + dist * .00030f + .16f * rnd(o.id, 78)), s = t - wake;
      float open = s < 0 ? 0 : o.id == 0 ? (s < .17f ? ease(0, .10f, s) * .9f : s < .30f ? .9f * (1 - ease(.17f, .28f, s)) : ease(.36f, .52f, s)) : ease(0, .13f, s);
      if (o.id && rnd(o.id, 79) < .5f) open *= 1 - bump((t - 10.75f - .55f * rnd(o.id, 80)) / .055f);
      float look = ease(10.95f, 11.15f, t + .1f * rnd(o.id, 81)), lx = lerp((rnd(o.id, 82) - .5f) * .5f, 0, look), ly = lerp((rnd(o.id, 83) - .5f) * .4f, .1f, look), shade = .55f + .55f * rnd(o.id, 84), tilt = (rnd(o.id, 85) - .5f) * .9f, ca = std::cos(tilt), sa = std::sin(tilt);
      b.fill(x - r * 1.25f, y - r * 1.25f, x + r * 1.25f, y + r * 1.25f, [&](F X, F Y, V3& c, F& a) {
        F dx = (X - F(x)) * F(1 / r), dy = (F(y) - Y) * F(1 / r), qx = dx * F(ca) - dy * F(sa), qy = dx * F(sa) + dy * F(ca), d = vsqrt(dx * dx + dy * dy), z = vsqrt(sat(F(1.f) - d * d)), soft(std::max(1.2f * b.k / r, .02f));
        F grain = noise2(X * F(.42f), Y * F(.42f), 583 + (o.id & 7)), spot = fbm2(qx * F(3.2f) + F(float(o.id)), qy * F(3.2f), 591);
        F lit = sat(dy * F(.5f) - dx * F(.25f) + z * F(.55f) + F(.12f));
        V3 lid = mix(wide(hex(0x0c3f2d)), wide(hex(0xb6f5cd)), lit * (F(.55f) + F(.6f) * spot)) * (F(.40f) + F(.85f) * grain) * F(shade);
        F room = sat(F(1.f) - qx * qx * F(1.12f + 5.f * (1 - open) * (1 - open))), arch = vsqrt(room) * mix(room, F(1.f), F(open)), up = arch * F(.80f * open), lo = arch * F(-.74f * open), gap = vmin(up - qy, qy - lo), in = smooth(-soft, soft, gap) * F(open > .02f ? 1.f : 0.f);
        F ex = qx - F(lx * .4f), ey = qy - F(ly * .4f), er = vsqrt(ex * ex + ey * ey), fiber = noise2(vatan2(ey, ex) * F(8.f) + F(30.f), er * F(4.f), 595);
        V3 eye = mix(V3(F(.001f), F(.008f), F(.005f)) + V3(F(.01f), F(.10f), F(.06f)) * sat(-ey - F(.1f)), wide(hex(0xa9f0c4)) * (F(.18f) + F(.55f) * fiber) * (F(.6f) + F(.5f) * dy), smooth(F(.55f), F(.61f), er));
        eye = eye * smooth(F(0.f), F(.16f), up - qy + F(.03f)) ;
        eye += V3(F(.95f), F(1.5f), F(1.12f)) * (F(1.f) - smooth(F(.11f), F(.19f), vsqrt(sq(dx + F(.24f)) + sq(dy - F(.27f))))) + V3(F(.1f), F(.3f), F(.2f)) * (F(1.f) - smooth(F(.05f), F(.11f), vsqrt(sq(dx - F(.22f)) + sq(dy + F(.25f)))));
        F lash = vexp(-sq(gap * F(11.f))) * F(open > .02f ? 1.f : 0.f), crease = open < .5f ? vexp(-sq((qy + F(.05f) + qx * qx * F(.22f)) * F(26.f))) * smooth(F(.95f), F(.7f), d) * F(o.id == 0 ? .65f : .3f) : F(0.f);
        c = mix(lid * (F(1.f) + lash * F(.55f)) * (F(1.f) - crease), eye, in);
        c = c * (F(1.f) - smooth(F(.80f), F(1.02f), d) * F(.55f));
        a = (F(1.f) - smooth(F(1.f) - soft, F(1.f) + soft, d)) * F(fade);
        F shadow = (F(1.f) - smooth(F(.85f), F(1.24f), vsqrt(sq(dx - F(.05f)) + sq(dy + F(.09f))))) * F(.6f * fade);
        c = c * (a / vmax(vmax(a, shadow), 1e-3f)); a = vmax(a, shadow);
      });
    }
  }
};
