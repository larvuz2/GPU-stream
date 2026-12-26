/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The painter: ground, enamel, glass, and ghost light for what the eye meets, in linear light, and the lens in front of it. */
#pragma once
#include "ghost.h"

/** A picture in linear light. */
struct Sheet {
  int w = 0, h = 0, stride = 0; float S = 1; std::vector<float> r, g, b;
  void size(int W, int H) { w = W; h = H; stride = (W + 47) / 16 * 16; S = W / 1080.f; for (auto* p : {&r, &g, &b}) p->resize(size_t(stride) * h); }
};
/** Words as paint: three signs, 1024 by 448 each. */
struct Signs { std::vector<unsigned char> d; static constexpr int W = 1024, H = 448; };
struct Sign { int which = 0; P2 at; float wide = 10, alpha = 0, reveal = 1, tall = 1; };

/** What a frame holds. `hour` runs from noon (0) over gold (1) to dusk (2). */
struct Scene {
  Eye eye; P3 focus; float area = 40, hour = 0, t = 0, tilt_blur = 1, sharp_y = .5f;
  std::vector<Car> cars; std::vector<Ghost> ghosts;
  std::vector<Sign> signs;
  P2 robot; float radar = 0;
  float arrows = 0, arrow_run = 0, dust = 0, near_sun = 0;
  bool forecourt = false;
  float lamp = 0, highways = 0, vignette = 1;
  P3 lamp_at{0, 0, 4};
  P2 near_at;  ///< What the finer map of the sun, `near_sun` meters wide, lies around.
  int detail = 0;
};
/** Three long roads beside the ring, each a piece of a very large circle. */
struct Way { P2 c; float r; };
inline const Way WAYS[4] = {{{-341, 12}, 300}, {{344, -14}, 300}, {{-372, 4}, 300}, {{374, -4}, 300}};

/** Light that lies on the ground, on a map from above: how open it is to the sky, brake lamps, headlamps, ghosts. */
struct Floor {
  static constexpr int N = 832;
  float x0 = 0, y0 = 0, size = 1; std::vector<float> m = std::vector<float>(size_t(N) * N * 4);
  template <class Fn> void stamp(P2 c, float reach, Fn fn) {
    float k = N / size;
    int a = std::max(0, int((c.x - reach - x0) * k)), b = std::min(N - 1, int((c.x + reach - x0) * k) + 1), d = std::max(0, int((c.y - reach - y0) * k)), e = std::min(N - 1, int((c.y + reach - y0) * k) + 1);
    for (int y = d; y <= e; ++y) for (int x = a; x <= b; ++x) fn(P2{x0 + (x + .5f) / k - c.x, y0 + (y + .5f) / k - c.y}, &m[(size_t(y) * N + x) * 4]);
  }
  void light(const Scene& s) {
    size = s.area; x0 = s.focus.x - size / 2; y0 = s.focus.y - size / 2;
    for (size_t i = 0; i < m.size(); i += 4) { m[i] = 1; m[i + 1] = m[i + 2] = m[i + 3] = 0; }
    for (const Car& c : s.cars) {
      auto local = [&](P2 p) { return P2{p.x * c.dir.x + p.y * c.dir.y, -p.x * c.dir.y + p.y * c.dir.x}; };
      stamp(c.at, 3.4f, [&](P2 p, float* o) {
        P2 q = local(p); P2 e{std::fabs(q.x) - 1.75f, std::fabs(q.y) - .65f};
        float d = std::hypot(std::max(e.x, 0.f), std::max(e.y, 0.f)) + std::min(std::max(e.x, e.y), 0.f);
        o[0] *= 1 - .86f * std::exp(-sq1(std::max(0.f, d + .05f) / .42f));
      });
      if (c.brake > .02f) stamp(c.at - c.dir * 3.0f, 4.6f, [&](P2 p, float* o) {
        P2 q = local(p); q.x += -3.0f + 2.0f;  // zero at the lamps
        float f = 0; for (float y : {-.66f, .66f}) f += std::exp(-std::sqrt(sq1(std::min(q.x + .35f, 0.f) / .85f) + sq1(std::max(q.x + .35f, 0.f) / .25f) + sq1((q.y - y) / .52f)) * 1.25f);
        o[1] += c.brake * f * smooth1(4.6f, 2.8f, len(p));
      });
      if (c.beam > .02f) stamp(c.at + c.dir * 5.8f, 6.f, [&](P2 p, float* o) {
        P2 q = local(p); q.x += 3.8f; if (q.x < 0) return;
        float f = 0; for (float y : {-.6f, .6f}) f += std::exp(-sq1((q.y - y * (1 + q.x * .12f)) / (.42f + q.x * .22f)));
        o[2] += c.beam * f * smooth1(0, .9f, q.x) * std::exp(-q.x * .36f) * smooth1(6, 3.4f, len(p));
      });
    }
    for (const Ghost& g : s.ghosts) for (size_t i = 0; i + 1 < g.middle.size(); i += 3) {
      float w = g.wide[i] * .9f + .35f; P3 c = g.middle[i]; float e = g.glow * g.alpha * .30f * smooth1(3.5f, .0f, c.z - .4f) * std::min(1.f, g.wide[i] * 1.6f);
      if (e > .004f) stamp({c.x, c.y}, w * 2.4f, [&](P2 p, float* o) { o[3] += e * std::exp(-(p.x * p.x + p.y * p.y) / (w * w)); });
    }
  }
  struct Got { F open, red, beam, ghost; };
  Got at(F x, F y) const {
    F k(N / size), u = clampf((x - F(x0)) * k - F(.5f), 0.f, N - 1.01f), v = clampf((y - F(y0)) * k - F(.5f), 0.f, N - 1.01f), iu = vfloor(u), iv = vfloor(v); u -= iu; v -= iv;
    __m512i i = _mm512_slli_epi32(_mm512_add_epi32(_mm512_mullo_epi32(_mm512_cvtps_epi32(iv.v), _mm512_set1_epi32(N)), _mm512_cvtps_epi32(iu.v)), 2);
    auto g = [&](int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(i, _mm512_set1_epi32(o)), m.data(), 4)); };
    auto b = [&](int o) { return mix(mix(g(o), g(o + 4), u), mix(g(o + N * 4), g(o + N * 4 + 4), u), v); };
    // Past the map no lamp shines, and nothing stands on the ground.
    F side = vmax(vabs(x - F(x0 + size / 2)), vabs(y - F(y0 + size / 2))), in = smooth(F(size * .499f), F(size * .44f), side);
    return {mix(F(1.f), b(0), in), b(1) * in, b(2) * in, b(3) * in};
  }
};

struct Hour { P3 sun, amb, low, high, to_sun; };
inline Hour hour_at(float h) {
  const Hour k[3] = {{{2.75f, 2.35f, 1.72f}, {.34f, .33f, .70f}, {1.02f, .80f, .64f}, {.26f, .50f, .95f}, {-.56f, .45f, .74f}},
                     {{2.9f, 1.85f, .95f}, {.30f, .29f, .66f}, {1.5f, .78f, .42f}, {.30f, .28f, .66f}, {-.80f, .34f, .46f}},
                     {{.14f, .10f, .24f}, {.055f, .062f, .20f}, {.42f, .15f, .13f}, {.012f, .018f, .10f}, {-.80f, .34f, .40f}}};
  int i = h < 1 ? 0 : 1; float f = clamp01(h - i); const Hour &a = k[i], &b = k[i + 1];
  return {lerp(a.sun, b.sun, f), lerp(a.amb, b.amb, f), lerp(a.low, b.low, f), lerp(a.high, b.high, f), unit(lerp(a.to_sun, b.to_sun, f))};
}

struct Painter {
  Seen seen, veil, mask, sun, close; Floor floor; Signs signs;
  Hour H; Eye sun_eye, close_eye; bool closer = false;

  V3 sky(V3 d) const {
    F up = vmax(d.z, 0.f), k = vexp(up * F(H.sun.x < 1.5f ? -8.5f : -3.6f));
    V3 c = mix(wide(H.high), wide(H.low), k);
    F s = vmax(dot(d, wide(H.to_sun)), 0.f);
    return c + wide(H.sun) * (pw(s, 32) * F(.10f) + pw(s, 512) * F(.5f));
  }
  /** Stars: one to a cell of the sky's own grid, each a round point with a faint halo, a few bright and most of them small. */
  static V3 stars(V3 dir, float t) {
    const float GRID = 27.f, DOT = 1 / 1662.f;  // cells to a radian; radians to a pixel
    F az = vatan2(dir.x, dir.y) * F(GRID), up = dir.z * F(GRID), ia = vfloor(az), iu = vfloor(up);
    __m512i a = _mm512_cvtps_epi32(ia.v), u = _mm512_cvtps_epi32(iu.v);
    F size = hash2(a, u, 53), x = az - ia - F(.2f) - F(.6f) * hash2(a, u, 51), y = up - iu - F(.2f) - F(.6f) * hash2(a, u, 52);
    F d = vsqrt(x * x + y * y) * F(1 / (GRID * DOT)), bright = size * size * size, wide_ = F(.9f) + F(.9f) * bright;
    F light = vexp(-sq(d / wide_)) * (F(.35f) + F(2.4f) * bright) + vexp(-d * F(.42f)) * F(.16f) * bright;
    return mix(V3(1.f, .84f, .74f), V3(.80f, .86f, 1.f), hash2(a, u, 54)) * (light * smooth(F(.05f), F(.17f), dir.z) * (F(.8f) + F(.2f) * vsin(F(t * 4) + size * F(90.f))));
  }
  /** What the paint of a car mirrors: the sky above, warm ground below, and a soft window of sun. */
  V3 around(V3 d) const {
    V3 g = wide({H.low.x * .42f, H.low.y * .30f, H.low.z * .22f});
    return mix(g, sky(d), smooth(F(-.16f), F(.10f), d.z));
  }
  /** How much of the sun reaches a place. At bumper height a second, finer map around the nearest car takes over from the wide one. */
  F shade(V3 p, V3 N, float bias) const {
    F wide_map = shade_from(sun, sun_eye, p + N * F(.05f), bias, 1.f, 0);
    if (!closer) return wide_map;
    V3 q = p - wide(close_eye.at); F side = vmax(vabs(dot(q, wide(close_eye.right))), vabs(dot(q, wide(close_eye.up)))) * F(close_eye.f * 2);
    F in = smooth(F(.98f), F(.86f), side);
    if (!M(in > F(0.f))) return wide_map;
    return mix(wide_map, shade_from(close, close_eye, p + N * F(.07f), .06f, 4.5f, 15), in);
  }
  F shade_from(const Seen& sun, const Eye& sun_eye, V3 p, float bias, float spread, int more) const {
    V3 q = p - wide(sun_eye.at); float k = sun_eye.f * sun.w;
    F x = F(sun.w * .5f) + dot(q, wide(sun_eye.right)) * F(k), y = F(sun.h * .5f) - dot(q, wide(sun_eye.up)) * F(k), z = F(1000 + bias) - dot(q, wide(sun_eye.fwd)), l(0.f);
    const float off[5][2] = {{0, 0}, {1.4f, .5f}, {-.5f, 1.4f}, {-1.4f, -.5f}, {.5f, -1.4f}};
    const int taps = 5 + more;
    for (int tap = 0; tap < taps; ++tap) {
      float turn = 2.4f * tap, far = 1.9f * std::sqrt((tap + .5f) / taps); P2 o = more ? P2{std::cos(turn) * far, std::sin(turn) * far} : P2{off[tap][0], off[tap][1]};
      F a = x + F(o.x * spread) - F(.5f), b = y + F(o.y * spread) - F(.5f), ia = vfloor(a), ib = vfloor(b), fa = a - ia, fb = b - ib;
      M ok = (ia > F(0.f)) & (ib > F(0.f)) & (ia < F(sun.w - 2.f)) & (ib < F(sun.h - 2.f));
      __m512i i = _mm512_add_epi32(_mm512_mullo_epi32(_mm512_cvtps_epi32(clampf(ib, 0.f, sun.h - 2.f).v), _mm512_set1_epi32(sun.stride)), _mm512_cvtps_epi32(clampf(ia, 0.f, sun.w - 2.f).v));
      auto lit = [&](int d) { F s = _mm512_i32gather_ps(_mm512_add_epi32(i, _mm512_set1_epi32(d)), sun.iz.data(), 4); return sel(s > z, F(0.f), F(1.f)); };
      l += sel(ok, mix(mix(lit(0), lit(1), fa), mix(lit(sun.stride), lit(sun.stride + 1), fa), fb), F(1.f));
    }
    return l * F(1.f / taps);
  }
  F sign(const Sign& s, F x, F y) const {
    F u = (x - F(s.at.x - s.wide / 2)) * F(Signs::W / s.wide), v = (F(s.at.y) - y) * F(Signs::W / s.wide / s.tall) + F(Signs::H * .5f);
    M in = (u > F(0.f)) & (v > F(0.f)) & (u < F(Signs::W - 2.f)) & (v < F(Signs::H - 2.f)) & (u < F(Signs::W * s.reveal));
    if (!in) return 0.f;
    u = clampf(u, 0.f, Signs::W - 2.f); v = clampf(v, 0.f, Signs::H - 2.f);
    F iu = vfloor(u), iv = vfloor(v), fu = u - iu, fv = v - iv;
    __m512i i = _mm512_add_epi32(_mm512_mullo_epi32(_mm512_cvtps_epi32(iv.v), _mm512_set1_epi32(Signs::W)), _mm512_cvtps_epi32(iu.v));
    auto g = [&](int o) { return F(_mm512_cvtepi32_ps(_mm512_and_si512(_mm512_i32gather_epi32(_mm512_add_epi32(i, _mm512_set1_epi32(o + s.which * Signs::W * Signs::H)), signs.d.data(), 1), _mm512_set1_epi32(255)))); };
    return sel(in, mix(mix(g(0), g(1), fu), mix(g(Signs::W), g(Signs::W + 1), fu), fv) * F(s.alpha / 255.f), F(0.f));
  }

  /** The ground at a place: apricot sand, the worn ring of asphalt, its paint, and every light that falls on it. `px` is the size of a pixel there. */
  V3 ground(const Scene& s, V3 p, F px) const {
    F r = vsqrt(p.x * p.x + p.y * p.y), off = r - F(RING), along = vatan2(p.x, -p.y) * F(RING);
    F e = noise2(p.x * F(1.7f), p.y * F(1.7f), 60) * F(.26f) + noise2(p.x * F(6.f), p.y * F(6.f), 61) * F(.10f) - F(.18f);
    F edge = vabs(off) - F(HALF) + e, coarse = F(1.f) - smooth(F(.05f), F(.30f), px), fine = F(1.f) - smooth(F(.012f), F(.05f), px);
    F lane = off;
    if (s.highways > 0) for (const Way& w : WAYS) {
      F q = vsqrt(sq(p.x - F(w.c.x)) + sq(p.y - F(w.c.y))) - F(w.r); M near = vabs(q) - F(HALF * 1.0f) + e < edge;
      lane = sel(near, q, lane); along = sel(near, p.y, along); edge = vmin(edge, vabs(q) - F(HALF) + e);
    }
    // The lay-by: its rim is eaten by the sand, more here and less there.
    F yard = r - F(RING + HALF) - F(LAYBY_DEEP) * (F(1.f) - smooth(F(LAYBY_FROM), F(LAYBY_TO), vabs(vatan2(p.x, -p.y)))) + e * F(1.3f) + (noise2(p.x * F(.55f), p.y * F(.55f), 63) - F(.5f)) * F(.7f);
    yard = sel(p.y < F(0.f), vmax(yard, F(0.f) - off), F(99.f));
    if (s.forecourt) edge = vmin(edge, yard);
    F road = F(1.f) - smooth(F(-.05f), F(.07f), edge), rim = vexp(-sq(vmax(edge, 0.f) * F(1.3f)));
    // Sand.
    V3 c(0.f); F bump(0.f);
    if (road < F(.999f)) {
      F a = fbm2(p.x * F(.085f), p.y * F(.085f), 3), b = fbm2(p.x * F(.42f) + F(9.f), p.y * F(.42f), 7), g = noise2(p.x * F(5.1f), p.y * F(5.1f), 11), h = noise2(p.x * F(17.f), p.y * F(17.f), 12);
      V3 sand = mix(wide(hex(0xe2a477)), wide(hex(0xf0c698)), smooth(F(.32f), F(.68f), a));
      sand = mix(sand, wide(hex(0xc27a50)), smooth(F(.50f), F(.74f), b) * F(.55f));
      F dry = smooth(F(.52f), F(.70f), fbm2(p.x * F(.13f) - F(4.f), p.y * F(.13f) + F(2.f), 15)) * F(.5f) * (F(.5f) + g * F(.8f));
      sand = mix(sand, wide(hex(0xb79a55)), sat(dry));
      Cells st = cells(p.x * F(1.15f), p.y * F(1.15f));
      F stone = smooth(F(.90f), F(.93f), st.id) * smooth(F(.34f), F(.46f), st.wall) * coarse;
      sand = mix(sand, wide(hex(0xb98f7c)), stone * F(.8f));
      bump = ((b - fbm2(p.x * F(.42f) + F(9.f - .10f), p.y * F(.42f) + F(.09f), 7)) * F(5.f) + (g - noise2(p.x * F(5.1f) - F(.28f), p.y * F(5.1f) + F(.24f), 11)) * F(.30f) * coarse);
      sand *= F(1.f) + (h - F(.5f)) * F(.22f) * fine + (g - F(.5f)) * F(.12f) * coarse;
      c = sand * (F(1.f) - rim * F(.16f));
    }
    if (road > F(.001f)) {
      F n = fbm2(along * F(.22f), lane * F(.7f), 21), g1 = noise2(p.x * F(26.f), p.y * F(26.f), 24), g2 = noise2(p.x * F(9.f), p.y * F(9.f), 25);
      F cell = vfloor(along * F(1 / 6.5f)); __m512i ci = _mm512_cvtps_epi32(cell.v);
      F q = hash2(ci, _mm512_set1_epi32(4), 31), in = along * F(1 / 6.5f) - cell;
      F patch = smooth(F(.62f), F(.64f), q) * smooth(F(.10f), F(.115f), in) * smooth(F(.80f), F(.785f), in) * smooth(F(1.75f), F(1.70f), vabs(lane - (q - F(.82f)) * F(5.f)));
      V3 tar = mix(wide(hex(0x4a4450)), wide(hex(0x645b66)), smooth(F(.30f), F(.72f), n));
      tar = mix(tar, wide(hex(0x3b3642)), patch * F(.75f));
      F track = vexp(-sq((vabs(lane) - F(.84f)) * F(2.9f)));
      F skid = track * smooth(F(.54f), F(.72f), noise2(along * F(.16f), lane * F(1.6f), 27)) * (F(.6f) + F(.4f) * noise2(along * F(1.1f), lane * F(9.f), 28));
      tar = mix(tar, wide(hex(0x756b72)), track * F(.28f));
      tar = mix(tar, wide(hex(0x27232c)), skid * F(.72f));
      F crack = (F(1.f) - smooth(F(.0f), F(.016f), vabs(noise2(p.x * F(.55f), p.y * F(.55f), 33) + g2 * F(.05f) - F(.52f)))) * smooth(F(.5f), F(.62f), noise2(p.x * F(.21f), p.y * F(.21f), 34)) * coarse;
      tar *= (F(1.f) - crack * F(.55f)) * (F(1.f) + (g1 - F(.5f)) * F(.55f) * fine + (g2 - F(.5f)) * F(.16f) * coarse);
      F wear = smooth(F(.30f), F(.50f), noise2(along * F(1.9f), lane * F(4.f), 36) * F(.6f) + g2 * F(.4f) * coarse + F(.2f) * (F(1.f) - coarse));
      F line = smooth(F(.085f), F(.06f), vabs(vabs(lane) - F(2.42f)));
      if (s.forecourt) line = line * sel((lane > F(0.f)) & (yard < F(-1.1f)), smooth(F(.45f), F(.5f), fract(along * F(.5f))), F(1.f));
      tar = mix(tar, wide(hex(0xe9dfcf)), line * wear * F(.85f));
      tar = mix(tar, wide(hex(0xd9a479)), smooth(F(-.55f), F(.05f), edge) * F(.45f) * noise2(p.x * F(3.f), p.y * F(3.f), 38));
      if (s.forecourt) {
        F here = smooth(F(.1f), F(.8f), off - F(HALF)) * smooth(F(.1f), F(-.4f), yard);
        tar = mix(tar, wide(hex(0xc89672)), here * smooth(F(-1.5f), F(.1f), yard) * (F(.10f) + F(.62f) * smooth(F(.34f), F(.72f), fbm2(p.x * F(.9f), p.y * F(1.7f), 64) * F(.8f) + g2 * F(.2f))));
      }
      c = mix(c, tar, road); bump = bump * (F(1.f) - road) + (g1 - F(.5f)) * F(.12f) * fine * road;
    }
    // Paint laid by hand, and the arrows that the tires throw up.
    F brush = smooth(F(.24f), F(.42f), noise2(p.x * F(2.6f), p.y * F(7.f), 41) * F(.55f) + noise2(p.x * F(11.f), p.y * F(11.f), 42) * F(.45f) * coarse + F(.22f) * (F(1.f) - coarse));
    for (const Sign& g : s.signs) if (g.alpha > 0) c = mix(c, wide(hex(g.which == 2 ? 0xfffaf0 : 0x5a2f4a)), sign(g, p.x, p.y) * (F(.62f) + F(.38f) * brush));
    if (s.arrows > 0) {
      F a = (vatan2(p.y, p.x) * F(-RING) - F(s.arrow_run)) * F(1 / 26.18f), k = (a - vfloor(a)) * F(26.18f), w = vabs(off + F(6.1f));
      F shaft = smooth(F(.62f), F(.50f), w) * smooth(F(3.f), F(6.f), k) * smooth(F(14.2f), F(14.f), k);
      F tip = smooth(F(.06f), F(-.06f), w - (F(17.2f) - k) * F(.62f)) * smooth(F(13.7f), F(13.9f), k);
      F puff = noise2(p.x * F(1.3f) + F(s.t), p.y * F(1.3f), 44);
      c = mix(c, wide(hex(0xfffdf6)), vmax(shaft * (F(.55f) + puff * F(.5f)), tip) * F(s.arrows) * F(.96f));
    }
    // Two slow clouds that nobody sees but by their shade.
    F cloud = s.eye.at.z > 25 ? smooth(F(.50f), F(.66f), fbm2(p.x * F(.020f) - F(s.t * .055f), p.y * F(.020f) + F(s.t * .02f + 3.3f), 90)) * F(.42f * std::max(0.f, 1 - s.hour * .7f)) : F(0.f);
    F ping(0.f);
    if (s.radar > 0) { F d = vsqrt(sq(p.x - F(s.robot.x)) + sq(p.y - F(s.robot.y))), w = fract(d * F(1 / 4.5f) - F(s.t * 1.15f)); ping = smooth(F(.70f), F(.92f), w) * smooth(F(1.f), F(.95f), w) * smooth(F(9.f), F(3.f), d) * F(s.radar); }
    Floor::Got f = floor.at(p.x, p.y);
    F sun_on = (F(1.f) - cloud) * shade(p, V3(0.f, 0.f, .2f), .05f) * F(H.to_sun.z) * vmax(F(1.f) + bump * F(1.1f), 0.f);
    V3 light = wide(H.sun) * sun_on + wide(H.amb) * (f.open * (F(1.f) - F(.18f) * rim * (F(1.f) - road)));
    light += V3(1.f, .62f, .30f) * (f.beam * F(3.4f + 7 * smooth1(110, 210, s.eye.at.z))) + V3(1.f, .055f, .03f) * (f.red * F(4.2f)) + V3(1.f, .085f, .06f) * (f.ghost * F(3.2f));
    if (s.lamp > 0) light += lamp_light(s, p, V3(0.f, 0.f, 1.f));
    // A little of every glow is mirrored by the polished tar.
    V3 out = c * light + V3(1.f, .07f, .04f) * ((f.red * F(.22f) + f.ghost * F(.13f)) * (F(.4f) + F(.6f) * road));
    if (s.eye.at.z > 110) out += V3(1.f, .56f, .22f) * (f.beam * F(.5f * smooth1(110, 210, s.eye.at.z)));
    return out + V3(.25f, 1.5f, 1.55f) * (ping * F(.62f));
  }
  V3 lamp_light(const Scene& s, V3 p, V3 n) const {
    V3 d = wide(s.lamp_at) - p; F l2 = dot(d, d), l = vsqrt(l2);
    F cone = smooth(F(.28f), F(.80f), d.z / l);
    return V3(1.f, .60f, .26f) * (sat(dot(n, d) / l * F(.85f) + F(.15f)) * cone / (l2 + F(3.f)) * F(74.f * s.lamp));
  }

  void paint(const Scene& s, Sheet& f, const std::vector<const Mesh*>& solid, const std::vector<const Mesh*>& airy, const std::vector<const Mesh*>& face) {
    H = hour_at(s.hour);
    floor.light(s);
    sun.size(1536, 1536, true); std::vector<const Mesh*> solid_shades; for (const Mesh* m : solid) if (m->shades) solid_shades.push_back(m);
    sun_eye.flat = true; sun_eye.fwd = H.to_sun * -1; sun_eye.right = unit(cross(sun_eye.fwd, {0, 0, 1})); sun_eye.up = cross(sun_eye.right, sun_eye.fwd);
    sun_eye.f = 1 / (s.area * 1.12f); sun_eye.at = P3{s.focus.x, s.focus.y, 0} + H.to_sun * 60;
    draw(sun, solid_shades, sun_eye, true);
    if ((closer = s.near_sun > 0)) { close.size(2048, 2048, true); close_eye = sun_eye; close_eye.f = 1 / s.near_sun; close_eye.at = P3{s.near_at.x, s.near_at.y, .6f} + H.to_sun * 60; draw(close, solid_shades, close_eye, true); }
    seen.size(f.w, f.h); draw(seen, solid, s.eye);
    if (!airy.empty()) { veil.size(f.w, f.h); draw(veil, airy, s.eye); mask.size(f.w, f.h); draw(mask, face, s.eye); }
    alignas(64) static float cc[9][128]; int n = std::min<int>(128, int(s.cars.size()));
    for (int i = 0; i < n; ++i) { const Car& c = s.cars[i]; float q[9] = {c.paint.x, c.paint.y, c.paint.z, c.brake, c.beam, c.dir.x, c.dir.y, float(c.robot), c.roll}; for (int j = 0; j < 9; ++j) cc[j][i] = q[j]; }
    const F lanes(_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f));
    const Eye& e = s.eye; float k = 1 / (e.f * f.w);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < f.h; ++y) for (int x = 0; x < f.w; x += 16) {
      size_t o = size_t(y) * f.stride + x;
      F X = (F(float(x)) + lanes - F(f.w * .5f)) * F(k); float Y = (f.h * .5f - y - .5f) * k;
      V3 ray = wide(e.fwd) + wide(e.right) * X + wide(e.up * Y);
      F iz = _mm512_loadu_ps(&seen.iz[o]), id = _mm512_loadu_ps(&seen.id[o]);
      M thing = id > F(.5f), down = ray.z < F(-.0008f);
      V3 c(0.f); V3 dir = norm(ray);
      if (M(~thing)) {
        F d = F(e.at.z) / vmax(-ray.z, .0008f); V3 p = wide(e.at) + ray * d;
        V3 air = sky(dir);
        if (s.hour > 1.5f) {
          air += stars(dir, s.t) * F((s.hour - 1.5f) * 2);
        }
        // Far hills in two veils.
        F az = vatan2(dir.x, dir.y) * F(5.f);
        for (int q = 0; q < 2; ++q) { F top = F(.050f - .032f * q) + noise2(az * F(1.f + q), F(3.f + q), 70 + q) * F(.055f) + noise2(az * F(4.f + 3 * q), F(1.f), 72 + q) * F(.012f); air = mix(air, mix(wide(H.low * (.80f - .22f * q)), wide(H.amb * (s.hour > 1 ? 1.15f - .35f * s.hour : .8f)), F(.40f + .2f * q)), smooth(F(.003f), F(-.003f), dir.z - top)); }
        M g = M(~thing) & down & (d < F(900.f));
        if (g) { V3 q = ground(s, p, d * F(k)); F haze = F(1.f) - vexp(-vmax(d - F(e.at.z * 1.3f), 0.f) * F(1 / 210.f)); air = sel(g, mix(q, wide(H.low * .82f), haze), air); }
        c = sel(M(~thing), air, c);
      }
      if (thing) {
        F d = F(1.f) / vmax(iz, 1e-4f); V3 p = wide(e.at) + ray * d;
        V3 N = norm({F(_mm512_loadu_ps(&seen.nx[o])), F(_mm512_loadu_ps(&seen.ny[o])), F(_mm512_loadu_ps(&seen.nz[o]))});
        F u = _mm512_loadu_ps(&seen.u[o]), v = _mm512_loadu_ps(&seen.v[o]);
        F obj = vfloor(id * F(1 / 32.f)), mat = id - obj * F(32.f);
        __m512i who = _mm512_and_si512(_mm512_cvtps_epi32(obj.v), _mm512_set1_epi32(127));
        auto of = [&](int j) { return F(_mm512_i32gather_ps(who, cc[j], 4)); };
        auto is = [&](int m) { return M(_mm512_cmp_ps_mask(mat.v, _mm512_set1_ps(float(m)), _CMP_EQ_OQ) & thing); };
        V3 base(.5f), lit(0.f); F coat(0.f), gloss(1.f);
        M car = thing & (mat < F(6.5f));
        if (M b = is(BODY)) {
          V3 paint{of(0), of(1), of(2)};
          // Directions in the car's own frame tell the windshield from the roof.
          F nx = N.x * of(5) + N.y * of(6), ny = N.y * of(5) - N.x * of(6), ay = vabs(v), lift = p.z;
          F band = smooth(F(.965f), F(.99f), lift) * smooth(F(1.36f), F(1.335f), lift);
          F front = band * smooth(F(.40f), F(.46f), nx) * smooth(F(.68f), F(.65f), ay), back = band * smooth(F(-.40f), F(-.46f), nx) * smooth(F(.66f), F(.63f), ay);
          F side = band * smooth(F(.50f), F(.58f), vabs(ny)) * smooth(F(.92f), F(.89f), vabs(u + F(.28f))) * smooth(F(.045f), F(.06f), vabs(u + F(.22f)));
          F glass = vmax(front, vmax(back, side));
          F seam = vmin(vabs(u - F(.80f)) + (smooth(F(.86f), F(.90f), lift) + smooth(F(.30f), F(.26f), lift)) * F(9.f), vmin(vabs(u + F(.22f)) + (smooth(F(.92f), F(.96f), lift) + smooth(F(.30f), F(.26f), lift)) * F(9.f), vmin(vabs(u - F(.86f)) + smooth(F(.60f), F(.62f), ay) * F(9.f) + smooth(F(.80f), F(.76f), lift) * F(9.f), vabs(u + F(1.50f)) + smooth(F(.60f), F(.62f), ay) * F(9.f) + smooth(F(.80f), F(.76f), lift) * F(9.f))));
          paint *= F(1.f) - smooth(F(.026f), F(.010f), seam) * F(.55f);
          F dust = smooth(F(.62f), F(.30f), lift) * F(.34f);
          paint = mix(paint, wide(hex(0xd7a077)), dust);
          // Two cream stripes along the roof of every third car would be a pattern; one pale roof is enough to tell a toy.
          base = sel(b, mix(paint, V3(.012f, .030f, .040f), glass), base);
          coat = sel(b, mix(F(.9f), F(2.2f), glass), coat);
        }
        if (M b = is(WHEEL)) {
          F rr = vsqrt(sq(vabs(u) - F(1.24f)) + sq(p.z - F(.37f))), a = vatan2(p.z - F(.37f), vabs(u) - F(1.24f)) + of(8);
          F hub = smooth(F(.215f), F(.20f), rr), spoke = smooth(F(.35f), F(.6f), vabs(vsin(a * F(2.5f)))) ;
          base = sel(b, mix(V3(.022f, .020f, .026f), V3(.62f, .57f, .50f) * (F(.35f) + F(.65f) * vmax(spoke, smooth(F(.08f), F(.07f), rr))), hub), base); coat = sel(b, mix(F(.10f), F(.8f), hub), coat);
        }
        if (M b = is(TRIM)) { base = sel(b, wide(hex(0xefe6d6)) * F(.92f), base); coat = sel(b, F(1.f), coat); }
        if (M b = is(TAIL)) { F on = of(3); base = sel(b, V3(.30f, .012f, .014f), base); coat = sel(b, F(1.f), coat); F core = pw(sat(vabs(dot(N, dir))), 2); lit = sel(b, V3(8.5f, .34f, .13f) * on * (F(.35f) + core * F(.9f)), lit); }
        if (M b = is(HEAD)) { F on = of(4); base = sel(b, V3(.52f, .56f, .56f), base); coat = sel(b, F(2.4f), coat); lit = sel(b, V3(6.f, 4.1f, 2.1f) * on, lit); }
        if (M b = is(TIP)) { float on = std::pow(std::max(0.f, std::sin(s.t * 7.5f)), 3.f); base = sel(b, V3(.05f, .5f, .55f), base); coat = sel(b, F(1.f), coat); lit = sel(b, V3(.4f, 5.f, 5.2f) * F(.25f + on), lit); }
        if (M b = is(GRASS)) { base = sel(b, mix(mix(wide(hex(0x8d6a35)), wide(hex(0xc9a552)), u), wide(hex(0x9aa04e)), v * F(.55f)) * (F(.45f) + u * F(.6f)), base); N = sel(b, norm(N + V3(0.f, 0.f, 1.f)), N); }
        if (M b = is(TRUNK)) base = sel(b, V3(.17f, .09f, .06f) * (F(.6f) + noise(V3(p.x * F(6.f), p.y * F(6.f), p.z * F(1.5f))) * F(.8f)), base);
        if (M b = is(LEAF)) {
          F a = noise(p * F(3.1f)), l = noise(p * F(8.5f)), g = noise(p * F(1.1f));
          base = sel(b, mix(mix(wide(hex(0x4f7443)), wide(hex(0x8ba64c)), sat(g * F(.7f) + a * F(.6f) - F(.15f))), wide(hex(0xd3c566)), smooth(F(.60f), F(.85f), l) * F(.55f)) * (F(.42f) + l * F(.95f)), base);
          V3 w{noise(p * F(6.f)) - F(.5f), noise(p * F(6.f) + V3(9.f)) - F(.5f), noise(p * F(6.f) + V3(19.f)) - F(.4f)}; N = sel(b, norm(N + w * F(1.5f)), N);
        }
        if (M b = is(POST)) { base = sel(b, V3(.045f, .095f, .10f), base); coat = sel(b, F(.8f), coat); }
        if (M b = is(BULB)) lit = sel(b, V3(9.f, 5.6f, 2.5f) * F(s.lamp), lit);
        Floor::Got g = floor.at(p.x, p.y);
        F ndl = dot(N, wide(H.to_sun)), soft = sel(is(LEAF) | is(GRASS), sat(ndl * F(.7f) + F(.3f)), sat(ndl)), on = shade(p, N, .06f) * soft;
        F open = sat(F(.38f) + p.z * F(.55f)); open = sel(car, open, F(1.f));
        F sky_up = N.z * F(.5f) + F(.5f);
        V3 light = wide(H.sun) * on + (wide(H.amb) * sky_up + wide(P3{H.sun.x * .13f * H.to_sun.z, H.sun.y * .085f * H.to_sun.z, H.sun.z * .055f * H.to_sun.z}) * (F(1.f) - sky_up)) * open;
        F low = vexp(-p.z * F(1.15f)), beside = F(1.25f) - N.z * F(.55f);
        light += V3(1.f, .07f, .045f) * (g.ghost * F(5.0f) * low * beside + g.red * F(4.6f) * low * beside) + V3(1.f, .60f, .30f) * (g.beam * F(1.6f) * low * beside);
        if (s.lamp > 0) light += lamp_light(s, p, N);
        V3 r = dir - N * (F(2.f) * dot(N, dir)); F fres = F(.045f) + F(.75f) * pw(sat(F(1.f) + dot(N, dir)), 5);
        F spot = vmax(dot(r, wide(H.to_sun)), 0.f);
        V3 mirror = around(r) * fres + wide(H.sun) * ((pw(spot, 512) * F(2.6f) + pw(spot, 48) * F(.10f)) * shade(p, N, .06f));
        mirror += V3(1.f, .09f, .05f) * (g.ghost * F(.35f) * low * sat(F(.5f) - r.z));
        V3 q = base * light + mirror * coat * mix(open, F(1.f), F(.4f)) + lit;
        F haze = F(1.f) - vexp(-vmax(d - F(e.at.z * 1.3f), 0.f) * F(1 / 210.f));
        c = sel(thing, mix(q, wide(H.low * .82f), haze), c);
      }
      if (!airy.empty()) c = spirit(s, c, o, iz, dir, wide(e.at) + ray * (F(1.f) / vmax(F(_mm512_loadu_ps(&veil.iz[o])), 1e-4f)));
      _mm512_storeu_ps(&f.r[o], c.x.v); _mm512_storeu_ps(&f.g[o], c.y.v); _mm512_storeu_ps(&f.b[o], c.z.v);
    }
  }

  /** The ghost over what is behind it: light that is thin at the edge, pink in the rim, and only a glow where a roof covers it. */
  V3 spirit(const Scene& s, V3 c, size_t o, F iz, V3 dir, V3 p) const {
    F id = _mm512_loadu_ps(&veil.id[o]), z = _mm512_loadu_ps(&veil.iz[o]), look = _mm512_loadu_ps(&mask.id[o]);
    if (!M(id > F(.5f)) && !M(look > F(.5f))) return c;
    F u = _mm512_loadu_ps(&veil.u[o]), v;
    M front = z > iz * F(1.0002f);
    V3 N = norm({F(_mm512_loadu_ps(&veil.nx[o])), F(_mm512_loadu_ps(&veil.ny[o])), F(_mm512_loadu_ps(&veil.nz[o]))});
    for (size_t gi = 0; gi < s.ghosts.size(); ++gi) {
      const Ghost& g = s.ghosts[gi];
      auto mine = [&](int m, float n) { return M(_mm512_cmp_ps_mask(id.v, _mm512_set1_ps(m + 32 * n), _CMP_EQ_OQ)); };
      V3 hot = mix(V3(2.5f, .13f, .07f), V3(1.7f, .62f, .62f), F(g.pale)), rim = mix(V3(3.0f, .85f, .55f), V3(2.1f, 1.15f, 1.1f), F(g.pale));
      if (M m = mine(SKIN, float(gi))) {
        F nv = vabs(dot(N, dir)), film = smooth(F(.02f), F(.50f), nv), ring = smooth(F(.05f), F(.36f), nv) * smooth(F(.80f), F(.34f), nv);
        F flow = noise(V3(p.x * F(1.1f), p.y * F(1.1f) + F(s.t * 1.4f), p.z * F(1.1f)));
        F tail = F(1.f) - smooth(F(.45f), F(1.f), u) * F(.72f), a = film * (F(.50f) + flow * F(.36f)) * tail * F(g.alpha), lamps = vmin(floor.at(p.x, p.y).red, 1.4f) * vexp(-p.z * F(.8f));
        V3 k = mix(hot * (F(.42f) + F(.62f) * nv + flow * F(.42f)), rim, ring * F(.85f)) + V3(2.6f, .34f, .10f) * lamps; a = a + lamps * film * F(.25f * g.alpha);
        c = sel(m & front, mix(c, k, sat(a)), sel(m, c + k * (a * F(.10f)), c));
      }
    }
    if (!M(look > F(.5f))) return c;
    front = F(_mm512_loadu_ps(&mask.iz[o])) > iz * F(1.0002f); id = look; u = _mm512_loadu_ps(&mask.u[o]); v = _mm512_loadu_ps(&mask.v[o]);
    for (size_t gi = 0; gi < s.ghosts.size(); ++gi) {
      const Ghost& g = s.ghosts[gi];
      auto mine = [&](int m, float n) { return M(_mm512_cmp_ps_mask(id.v, _mm512_set1_ps(m + 32 * n), _CMP_EQ_OQ)); };
      // Under the lids, so that nothing of an eye leaves its socket.
      for (int i = 0; i < 2; ++i) if (M m = mine(EYE, gi * 2.f + i) & front) {
        float open = g.eye[i].open; F d = vsqrt(u * u + v * v), in = smooth(F(1.f), F(.93f), d), sock = smooth(F(1.16f), F(.98f), d);
        F lid = v + u * F(g.slant * (i ? -1.f : 1.f)) - F(-.42f + 1.48f * open) - sq(u) * F(.42f * (1 - open) - .16f);
        F iris_d = vsqrt(sq(u - F(g.look_x * .3f)) + sq((v - F(g.look_y * .3f + (open < .7f ? -.12f : 0.f))) * F(.86f))), iris = smooth(F(.66f), F(.60f), iris_d);
        V3 ball = mix(V3(1.5f, 1.22f, 1.0f), mix(V3(.055f, .010f, .03f), V3(.30f, .05f, .07f), smooth(F(.25f), F(.62f), iris_d)), iris);
        F glint = smooth(F(.20f), F(.15f), vsqrt(sq(u + F(.24f - g.look_x * .2f)) + sq(v - F(.30f + g.look_y * .2f)))) + F(.7f) * smooth(F(.10f), F(.06f), vsqrt(sq(u - F(.22f)) + sq(v + F(.22f))));
        ball = mix(ball, V3(3.f, 2.8f, 2.6f), sat(glint));
        F shut = vmax(smooth(F(-.05f), F(.05f), lid), F(smooth1(.12f, .03f, open)));
        V3 skin_c = mix(V3(1.7f, .11f, .07f), V3(1.45f, .50f, .50f), F(g.pale)); F crease = smooth(F(.20f), F(.08f), vabs(lid)) * smooth(F(1.02f), F(.9f), vabs(u));
        V3 q = mix(ball, skin_c, shut); q = mix(q, V3(.10f, .008f, .02f), crease);
        // A lid that is all the way down is a line on the skin, not a disc.
        const float seen_lid = smooth1(0, .10f, open); in = in * F(seen_lid); sock = sock * F(seen_lid);
        F a = vmax(in, crease * smooth(F(1.1f), F(1.0f), d));
        c = sel(m, mix(mix(c, V3(.55f, .02f, .03f), sock * F(.55f * g.alpha)), q, a * F(std::min(1.f, g.alpha * 1.15f))), c);
      }
      if (M m = mine(MOUTH, float(gi)) & front) {
        float open = g.mouth.open; F d = vsqrt(sq(u) + sq(v / F(std::max(.08f, open)))), in = smooth(F(1.f), F(.88f), d);
        F teeth = smooth(F(.0f), F(.10f), v - F(open * .35f) + vabs(fract(u * F(2.5f) + F(.5f)) - F(.5f)) * F(.9f)) * F(g.mean);
        V3 q = mix(mix(V3(.07f, .006f, .02f), V3(.85f, .10f, .13f), smooth(F(-.25f), F(-.65f), v / F(std::max(.1f, open)))), V3(1.6f, 1.4f, 1.2f), teeth);
        c = sel(m, mix(c, q, in * F(g.alpha)), c);
      }
    }
    return c;
  }
};

/** The lens: lights bleed, near and far edges of a miniature go soft, one tone curve that keeps the hue, a darker rim, fine grain. */
struct Lens {
  std::vector<float> s, t, sum, soft; int bw = 0, bh = 0;
  void blur(std::vector<float>& a, int rad) {
    float n = 1.f / float(2 * rad + 1);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y) for (int q = 0; q < 3; ++q) {
      float acc = 0; const float* from = &a[size_t(y) * bw * 3 + q]; float* to = &t[size_t(y) * bw * 3 + q];
      for (int x = -rad; x <= rad; ++x) acc += from[std::clamp(x, 0, bw - 1) * 3];
      for (int x = 0; x < bw; ++x) { to[x * 3] = acc * n; acc += from[std::min(x + rad + 1, bw - 1) * 3] - from[std::max(x - rad, 0) * 3]; }
    }
#pragma omp parallel for schedule(static)
    for (int c = 0; c < 8; ++c) {
      int l = bw * 3 * c / 8, z = bw * 3 * (c + 1) / 8; std::vector<float> acc(size_t(z - l), 0.f);
      auto row = [&](int y) { return &t[size_t(std::clamp(y, 0, bh - 1)) * bw * 3]; };
      for (int y = -rad; y <= rad; ++y) for (int i = l; i < z; ++i) acc[size_t(i - l)] += row(y)[i];
      for (int y = 0; y < bh; ++y) { float* to = &a[size_t(y) * bw * 3]; const float *in = row(y + rad + 1), *out = row(y - rad); for (int i = l; i < z; ++i) { to[i] = acc[size_t(i - l)] * n; acc[size_t(i - l)] += in[i] - out[i]; } }
    }
  }
  void develop(const Sheet& f, const Scene& sc, std::vector<unsigned char>& out, int seed) {
    const int k = 4; bw = f.w / k; bh = f.h / k;
    s.assign(size_t(bw) * bh * 3, 0); t = s; sum = s; soft = s;
#pragma omp parallel for
    for (int y = 0; y < bh; ++y) for (int x = 0; x < bw; ++x) {
      float c[3] = {0, 0, 0};
      for (int j = 0; j < k; ++j) for (int i = 0; i < k; ++i) { size_t at = size_t(y * k + j) * f.stride + x * k + i; c[0] += std::min(f.r[at], 6.f); c[1] += std::min(f.g[at], 6.f); c[2] += std::min(f.b[at], 6.f); }
      float l = std::max(c[0] * .75f, c[0] * .35f + c[1] * .45f + c[2] * .2f) / (k * k), m = std::max(0.f, l - 1.45f) / std::max(l, 1e-4f) / (k * k);
      for (int q = 0; q < 3; ++q) { s[size_t(y * bw + x) * 3 + q] = c[q] * m; soft[size_t(y * bw + x) * 3 + q] = c[q] / (k * k); }
    }
    const float size[3] = {.006f, .020f, .060f}, share[3] = {.34f, .26f, .20f};
    for (int p = 0; p < 3; ++p) { int rad = std::max(1, int(size[p] * float(bw))); blur(s, rad); blur(s, rad); for (size_t i = 0; i < sum.size(); ++i) sum[i] += s[i] * share[p]; }
    int near = std::max(1, int(.0065f * bw)); blur(soft, near); blur(soft, near);
    out.resize(size_t(f.w) * f.h * 3);
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < f.h; ++y) {
      alignas(64) float v[3][16];
      const F lane(_mm512_setr_ps(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15));
      float fy = std::clamp((float(y) + .5f) / k - .5f, 0.f, float(bh) - 1.01f); int iy = int(fy); fy -= float(iy);
      float far = float(y) / f.h - sc.sharp_y, haze = (far < 0 ? sc.tilt_blur : 1) * smooth1(.23f, .52f, std::fabs(far));
      for (int x = 0; x < f.w; x += 16) {
        size_t at = size_t(y) * f.stride + x; F X = (F(float(x)) + lane) * F(1 / f.S), Y(float(y) / f.S);
        F grain = hash3(_mm512_cvtps_epi32((F(float(x)) + lane).v), _mm512_set1_epi32(y), _mm512_set1_epi32(seed)) - F(.5f);
        F cx = (X - F(540.f)) * F(1 / 540.f), cy = (Y - F(960.f)) * F(1 / 960.f), dim = F(1.f) - smooth(F(.7f), F(2.3f), cx * cx + cy * cy) * F(.36f * sc.vignette);
        F fx = clampf((F(float(x)) + lane + F(.5f)) * F(1.f / k) - F(.5f), 0.f, float(bw) - 1.01f), ix = vfloor(fx); fx = fx - ix;
        __m512i i0 = _mm512_mullo_epi32(_mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_set1_epi32(iy * bw)), _mm512_set1_epi32(3));
        V3 c{F(_mm512_loadu_ps(&f.r[at])), F(_mm512_loadu_ps(&f.g[at])), F(_mm512_loadu_ps(&f.b[at]))};
        F* ch[3] = {&c.x, &c.y, &c.z};
        for (int q = 0; q < 3; ++q) {
          auto G = [&](const std::vector<float>& b, int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(i0, _mm512_set1_epi32(o + q)), b.data(), 4)); };
          auto B = [&](const std::vector<float>& b) { return mix(mix(G(b, 0), G(b, 3), fx), mix(G(b, bw * 3), G(b, bw * 3 + 3), fx), F(fy)); };
          if (haze > .003f) *ch[q] = mix(*ch[q], B(soft), F(haze));
          *ch[q] = vmax((*ch[q] + B(sum)) * dim * F(.78f), 0.f);
        }
        F top = vmax(vmax(c.x, c.y), vmax(c.z, 1e-5f)), to = top * (top * F(2.51f) + F(.10f)) / (top * (top * F(2.43f) + F(.62f)) + F(.14f)), hot = smooth(F(1.8f), F(9.f), top) * F(.50f);
        for (int q = 0; q < 3; ++q) {
          F u = sat(mix(*ch[q] / top, F(1.f), hot) * to), r = vsqrt(u), g = F(.662002687f) * r + F(.684122060f) * vsqrt(r) - F(.323583601f) * vsqrt(vsqrt(r)) - F(.0225411470f) * u;
          g = sel(u < F(.0031308f), u * F(12.92f), g);
          _mm512_store_ps(v[q], (sat(g + grain * F(.014f)) * F(255.f) + F(.5f)).v);
        }
        for (int i = 0; i < 16 && x + i < f.w; ++i) for (int q = 0; q < 3; ++q) out[(size_t(y) * f.w + x + i) * 3 + q] = (unsigned char)v[q][i];
      }
    }
  }
};
