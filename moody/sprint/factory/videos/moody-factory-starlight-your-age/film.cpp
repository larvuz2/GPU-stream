/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * "This starlight is as old as you": one grain of light falls from Vega while a person grows up at one window.
 *
 *     film <words> <scale> <time> [<time> ...]      frames at these seconds, raw RGB on stdout
 *     film <words> <scale> from <first> <count>     frames in a row
 */
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include "eye.h"

constexpr float END = 30.f, SET = .22f;
constexpr float EDGE = 190;

/** The birthday stars: which word, how many candles, light-years, the direction from the zenith in degrees, a tint, and when it is named. */
struct Birthday { int word, years; float far, way; uint32_t tint; float size, at; P2 label; float high; };
const Birthday STARS[] = {
  {1, 9, 8.6f, 57, 0xffffff, 9, 15.72f, {190, -6}, 104},
  {2, 25, 25.3f, -19.7f, 0xb9d2ff, 8, 16.70f, {10, -66}, 104},
  {3, 37, 36.7f, 34, 0xffa85a, 9, 18.02f, {-66, -66}, 98},
  {4, 17, 16.8f, -68, 0xf2f5ff, 5, 19.02f, {-66, -46}, 80},
  {5, 34, 33.7f, -50, 0xffdca8, 5, 19.12f, {52, -46}, 80},
  {6, 42, 42.2f, -31, 0xfff0b8, 5.5f, 19.24f, {6, -52}, 80},
  {7, 65, 65.1f, 8.f, 0xff9870, 5.5f, 19.36f, {-176, 2}, 80}};
/** The watcher on the crest: the feet, how large, and the head, where all strings begin; the ridge of the valley lies below that head. */
constexpr P2 CHART_FEET{540, 1446};
constexpr float CHART_SIZE = 1.12f;
constexpr P2 CHART_EYE{540, 1446 - 152 * 1.12f};
/** Units on the picture for one light-year. */
constexpr float UNIT = 15.5f;
inline P2 up(float degrees) { float a = degrees * .0174533f; return {std::sin(a), -std::cos(a)}; }

/** Everything that is made once. */
struct World {
  Sheet sky, dusk, far, near, fine, vale, brow, shine;
  Oak oak;
  std::vector<Word> words;
  explicit World(float s) : sky(1080 + 2 * EDGE, 1920 + 2 * EDGE, s * .8f), dusk(sky), far(1080 + 2 * EDGE, 1920 + 2 * EDGE, s), near(1080 + 2 * EDGE, 1920 + 2 * EDGE, s * 1.4f), fine(500, 840, s * 2.5f), vale(1080 + 2 * EDGE, 2300, s), brow(1080 + 2 * EDGE, 900, s), shine(240, 270, s * 1.2f) {}
  void paint() {
    auto shifted = [](Sheet& s, float x, float y, auto&& f) { bands(s, [&](Brush b) { b.ox = x; b.oy = y; f(b); }); };
    shifted(sky, -EDGE, -EDGE, [](const Brush& b) { heaven(b, 1250); });
    shifted(dusk, -EDGE, -EDGE, [](const Brush& b) { heaven(b, 1200); });
    shifted(far, -EDGE, -EDGE, [](const Brush& b) {
      range(b, 1236, 150, .0026f, 300, 0, hex(0x6b4a78), .72f); range(b, 1268, 110, .0040f, 310, 16, hex(0x4e3f74), .52f); range(b, 1312, 90, .0052f, 320, 30, hex(0x332f5e), .34f); range(b, 1370, 70, .0070f, 330, 44, hex(0x1b2048), .18f);
    });
    shifted(near, -EDGE, -EDGE, [](const Brush& b) { house(b); hill(b); });
    shifted(shine, -120, -135, [](const Brush& b) { b.all([](F, F, V3& c, F& a) { c = wide(hex(0x1a1020)); a = F(1.f); }); window(b, {{0, 0}, 1}, 1.9f, 1, [&](Place p, float) { shadow(b, p, cradle(1.9f, 1, 1), 1, 1.3f); }, 0); });
    shifted(fine, 100, 760, [](const Brush& b) { house(b); hill(b); });
    shifted(vale, -EDGE, 0, [](const Brush& b) { valley(b); });
    shifted(brow, -EDGE, 1200, [](const Brush& b) {
      b.fill(-400, 1200, 1700, 2200, [&](F x, F y, V3& c, F& a) {
        F top = F(1452.f) + sq((x - F(560.f)) * F(1 / 600.f)) * F(74.f) + vsin(x * F(.013f)) * F(5.f), d = y - top;
        a = smooth(F(-1.f), F(2.f), d + (noise2(x * F(.16f), y * F(.05f), 71) - F(.5f)) * F(8.f));
        c = ramp(GRASS, sat(F(.52f) * vexp(-d * F(.012f)) + F(.10f) + bristle(y * F(1.7f) + x * F(.4f), x * F(1.1f), 73) * F(.40f) + (fbm2(x * F(.007f), y * F(.012f), 75) - F(.5f)) * F(.4f)), .34f);
      });
      for (int i = 0; i < 3600; ++i) {
        float x = -200 + 1500 * rnd(i, 51), v = rnd(i, 52), y = 1452 + 74 * (x - 560) * (x - 560) / 360000 + 5 * std::sin(x * .013f) + 4 + 560 * v * v, s = 1 + 1.6f * v;
        b.dab(x, y - 6 * s, 10.f * s * (.6f + .8f * rnd(i, 54)), 1.3f * s, -1.57f + (rnd(i, 55) - .5f) * 1.1f, tuft((.72f - v * .65f) * (.4f + .6f * rnd(i, 53)), i), .85f);
      }
    });
  }
  /** Where cottage `i` stands in the valley, and how large it is. */
  static P2 home(int i, float& s) {
    static const float at[][2] = {{182, 1330}, {330, 1300}, {404, 1322}, {748, 1302}, {806, 1322}, {900, 1352}, {250, 1424}, {424, 1402}, {735, 1440}, {120, 1520}, {420, 1530}, {930, 1510}, {668, 1640}, {236, 1650}, {846, 1668}, {500, 1735}};
    s = lerp(.55f, 1.9f, (at[i][1] - 1290) / 450); return {at[i][0], at[i][1]};
  }
  static void valley(const Brush& b) {
    range(b, 1218, 120, .0046f, 404, 0, hex(0x73507e), .74f); range(b, 1240, 120, .0036f, 410, 14, hex(0x54427a), .56f); range(b, 1272, 80, .0050f, 420, 24, hex(0x3a3566), .42f);
    const Curve river({{700, 1284}, {600, 1318}, {500, 1350}, {640, 1410}, {830, 1470}, {760, 1545}, {520, 1610}, {330, 1700}, {420, 1830}, {640, 2000}, {700, 2300}}, 30);
    b.fill(-400, 1270, 1700, 2300, [&](F x, F y, V3& c, F& a) {
      F top = F(1292.f) - (fbm2(x * F(.004f), F(8.f), 430) - F(.5f)) * F(40.f), d = y - top, z = F(60.f) / vmax(d + F(60.f), 1.f);
      a = smooth(F(-1.f), F(2.f), d);
      // Fields in patches, each plowed its own way.
      Cells q = cells(x * z * F(.011f) + F(5.f), vsqrt(vmax(d + F(20.f), 1.f)) * F(.42f));
      F way = q.id * F(6.28f), run = bristle((x * vcos(way) + y * vsin(way)) * F(1.4f), (y * vcos(way) - x * vsin(way)) * F(1.2f), 433);
      F tone = F(.46f) + (q.id - F(.5f)) * F(.46f) + run * F(.40f) - d * F(.00020f) - smooth(F(.10f), F(.02f), q.wall) * F(.30f);
      c = mix(ramp(GRASS, sat(tone), .34f), wide(hex(0x453d70)), z * F(.55f));
      F e, s, side; river.near(x, y, e, s, side);
      F half = F(3.5f) + sq(s * F(1 / river.length)) * F(70.f) + s * F(.012f), in = smooth(half + F(1.5f), half - F(1.5f), e + (noise2(x * F(.03f), y * F(.06f), 435) - F(.5f)) * F(6.f));
      c = mix(c, wide(hex(0x070b1c)), smooth(half + F(7.f), half + F(1.f), e) * F(.5f));
      c = mix(c, ramp(Pal(0x1a2358, 0x33407f, 0x5a5f9f, 0x8f86bb, 0xd3c4de), sat(F(.55f) + bristle(x, y * F(2.5f), 437) * F(.7f) + side * e / half * F(.2f)), .3f), in);
    });
    for (int i = 0; i < 1500; ++i) {
      float v = rnd(i, 441), y = 1300 + 700 * v * v, x = -180 + 1440 * rnd(i, 442), s = lerp(.5f, 2.3f, (y - 1300) / 480);
      if (noise1(x * .008f / s, y * .02f) < .52f) continue;
      float e = 1e9f; for (size_t j = 0; j < river.p.size(); ++j) e = std::min(e, len(river.p[j] - P2{x, y})); if (e < 14 + 32 * v) continue;
      bool free_ = true; for (int j = 0; j < 16; ++j) { float k; P2 p = home(j, k); if (std::abs(p.x - x) < 44 * k && y > p.y - 40 * k && y < p.y + 26 * k) free_ = false; } if (!free_) continue;
      P3 dark = lerp(hex(0x091222), hex(0x3a3666), .5f * (1 - v)), lit = lerp(hex(0x2f5a52), hex(0x5a5a8c), .5f * (1 - v));
      b.dab(x + 3 * s, y + 1, 11 * s, 3 * s, 0, hex(0x050914), .5f);
      for (int j = 0; j < 9; ++j) b.dab(x + (rnd(i * 9 + j, 443) - .5f) * 14 * s, y - (4 + 15 * rnd(i * 9 + j, 444)) * s, 5 * s, 3.8f * s, rnd(i * 9 + j, 445) * 3, lerp(dark, lit, clamp01(j / 9.f * .8f + .3f * rnd(i * 9 + j, 446) - .15f)), .95f);
    }
  }
  static float noise1(float x, float y) { return at1(noise2(F(x), F(y), 447)); }
};

/** Lays a sheet that begins at (`x`, `y`) of its own world. */
inline void put(const Brush& b, const Sheet& s, float x, float y) { lay(b, s, x, y, 1, 0, 0, 0, 0); }

/** The grain itself: a small steady spark at the end of its hair-thin, straight thread. */
void grain(const Brush& b, P2 from, P2 p, float s, P3 c, float a, float trail = .8f) {
  hair(b, from, p, 1.7f * s, c, trail * .30f * a, trail * a);
  P2 d = from - p; float l = len(d); if (l > 1) hair(b, p + d * (std::min(1.f, 90 * s / l)), p, 3.2f * s, c, 0, .75f * a);
  b.light(p.x, p.y, 17 * s, c, .75f * a); b.light(p.x, p.y, 44 * s, c, .16f * a); b.dab(p.x, p.y, 4.6f * s, 4.6f * s, 0, {1, 1, 1}, a, .2f);
}

/** A birthday candle that stands on the thread; `on` is its flame and `smoke` the time since it was blown out. */
void candle(const Brush& b, P2 p, float s, int i, float on, float t, float a, float smoke = -1) {
  static const P3 wax[] = {hex(0xf3e3ea), hex(0xd98aa0), hex(0xa9b8ee), hex(0xf0c9b0)};
  if (a <= 0) return;
  float x = p.x, y = p.y; P3 c = lerp(wax[i % 4], hex(0xffd890), .25f * on);
  b.fill(x - 8 * s, y - 30 * s, x + 8 * s, y + 4 * s, [&](F X, F Y, V3& col, F& al) {
    F u = (X - F(x)) * F(1 / s), v = (Y - F(y)) * F(1 / s), d = vmax(vabs(u) - F(5.2f), vmax(-v - F(26.f), v - F(2.f)));
    F e(b.k / s); al = smooth(e, -e, d) * F(a);
    F twist = smooth(F(.32f), F(.42f), vabs(fract((v + u * F(.9f)) * F(1 / 9.f)) - F(.5f)) * F(1.4f));
    col = mix(wide(c), wide(lerp(c, hex(0x5a2440), .62f)), twist) * (F(.62f) - u * F(.055f) + F(.42f * on) * smooth(F(-6.f), F(-27.f), v));
  });
  hair(b, {x, y - 26 * s}, {x + .5f * s, y - 31 * s}, 1.6f * s, hex(0x140a12), a, a, 0);
  if (on > 0) {
    float f = std::sin(t * 13 + i * 2.3f) * .6f + std::sin(t * 7.1f + i) * .6f, h = (13 + f) * on;
    b.light(x, y - 36 * s, 23 * s, hex(0xffab38), .50f * on * a);
    b.dab(x + f * .5f * s, y - (30 + h * .62f) * s, 3.9f * s, (h * .74f + .5f) * s, 0, hex(0xffb52e), a, .25f); b.dab(x + f * .5f * s, y - (29 + h * .50f) * s, 2.2f * s, (h * .44f + .3f) * s, 0, hex(0xfff6cf), a, .25f);
  }
  if (smoke > 0 && smoke < 1.3f) for (int j = 0; j < 4; ++j) { float u = smoke / 1.3f; b.dab(x + (12 * u * u * (1 + .4f * j) + 4 * std::sin(u * 6 + j + i)) * s, y - (32 + 46 * u + 7 * j) * s, (2 + 7 * u) * s, (3 + 6 * u) * s, u, hex(0x8c8fc0), .20f * (1 - u) * a); }
}

/** Gold snow: light that has only just left a hundred other stars, each grain straight along its own way. */
void setting(const Brush& b, float t, float from, const View& v, float a, P2 keep = {-900, -900}) {
  for (int i = 0; i < 150; ++i) {
    float born = from + 1.5f * rnd(i, 201) * rnd(i, 202) + (i > 95 ? 6.f * rnd(i, 203) : 0), age = t - born; if (age < 0) continue;
    P2 p = v(starAt(i)); if (p.y < -60 || p.y > 1500 || len(p - keep) < 170) continue;
    P2 way = polar(1.5708f + (p.x - 540) * -.00055f + (rnd(i, 204) - .5f) * .16f, 1); float gone = (22 + 24 * rnd(i, 205)) * age * v.z, s = .42f + .40f * rnd(i, 206), in = clamp01(age * 4);
    b.light(p.x, p.y, 15, BUTTER, .8f * std::exp(-age * 3) * a);
    P2 q = p + way * gone; hair(b, p + way * std::max(0.f, gone - 74), q, 1.3f, BUTTER, 0, .50f * a * in);
    b.light(q.x, q.y, 15 * s, hex(0xffc040), .62f * a * in); b.dab(q.x, q.y, 3.7f * s, 3.7f * s, 0, hex(0xfff2b4), a * in, .2f);
  }
}

/** A wind full of leaves that carries the years away. */
void gust(const Brush& b, float t, float from, float to, bool gold) {
  float q = (t - from) / (to - from); if (q < 0 || q > 1) return;
  for (int i = 0; i < 90; ++i) {
    float u = q * 1.7f - .7f * rnd(i, 211), x = lerp(-80, 1180, u), y = 820 + 640 * rnd(i, 212) + 60 * std::sin(u * 7 + i) - 90 * u; if (u < 0 || u > 1) continue;
    float s = 5 + 8 * rnd(i, 213); b.dab(x, y, s, s * (.25f + .35f * std::abs(std::sin(t * 9 + i))), t * 6 + i, gold ? lerp(hex(0xa9561f), hex(0xe8a548), rnd(i, 214)) : lerp(hex(0x24523f), hex(0x6da06c), rnd(i, 214)), .92f);
  }
}

/** The camera over the hill. */
View lens(float t) {
  View v;
  v.z = lerp(1, 1.035f, ease(0, 5, t)); v.cy = lerp(946, 972, ease(0, 5.5f, t));
  float side = ease(6.1f, 8.1f, t); v.cx += 26 * side; v.z += .03f * side;
  if (t > 8.2f && t < 11) {
    float q = ease(8.25f, 9.5f, t), rush = ease(9.28f, 9.86f, t);
    v.z = lerp(v.z, 2.35f, q) * std::pow(11.f, rush); v.cx = lerp(v.cx, 800 - 40 / v.z, q); v.cy = lerp(v.cy, lerp(1262, 1222, rush), q);
  }
  if (t > 11 && t < 20) { float q = ease(11.8f, 12.75f, t), away = ease(15.32f, 15.95f, t); v.z = lerp(2.0f, 1, q) * lerp(1, .74f, away); v.cx = lerp(770, 540, q); v.cy = lerp(1190, 960, q) - 130 * away; }
  if (t > 20) { float q = ease(27.28f, 28.15f, t); v.z = lerp(lerp(2.42f, 2.56f, ease(23.6f, 27.4f, t)), lerp(1, 1.02f, ease(28, 30, t)), q); v.cx = lerp(350, 540, q); v.cy = lerp(1170, 960, q); }
  return v;
}

/** The hill with the house, at any time of the film. Gives back where Vega and the watcher's eye are on the frame. */
void hillside(const Brush& frame, const World& w, float t, P2& vega, P2& eye_) {
  View v = lens(t), s = v.behind(.30f), f = v.behind(.62f);
  if (t > 20) { float q = 1 - ease(27.28f, 28.15f, t); s.cx += 218 * q; s.cy -= 250 * q; }
  vega = s(VEGA); eye_ = v(EYE);
  const bool late = t > 20;
  Brush sb = s.on(frame), fb = f.on(frame), b = v.on(frame);
  put(sb, w.sky, -EDGE, -EDGE); stars(sb, t, 1);
  if (late) setting(frame, t, 20.95f, s, 1, vega);
  put(fb, w.far, -EDGE, -EDGE);

  // What the years do.
  float g = lerp(.50f, .56f, ease(2.7f, 6, t)), leaf = 0, hue = 1, snow = 0;
  if (t < 6.05f) { leaf = ease(3.05f, 3.5f, t) * (1 - ease(4.72f, 5.0f, t)); hue = 1 + ease(3.95f, 4.35f, t); snow = ease(4.98f, 5.3f, t); }
  else { g = lerp(.56f, .80f, ease(6.02f, 6.5f, t)); leaf = ease(6.02f, 6.4f, t); snow = 1 - ease(6.02f, 6.25f, t); if (t > 8.1f) { g = lerp(.80f, 1, ease(8.15f, 8.6f, t)); hue = 1 + ease(8.12f, 8.3f, t) * (1 - ease(8.5f, 8.8f, t)); } }
  if (late) { g = 1.04f; leaf = 1; hue = 1; }
  float on = ease(.16f, .34f, t) * (1 - ease(7.16f, 7.4f, t)); if (t > 2.45f && t < 2.95f) on *= 1 - .75f * std::exp(-std::pow((t - 2.68f) / .09f, 2.f)); if (t > 5.9f && t < 6.4f) on *= 1 - .75f * std::exp(-std::pow((t - 6.1f) / .09f, 2.f));
  if (late) on = 1;

  float slide = late ? -170 * (1 - ease(27.28f, 28.15f, t)) : 0;
  w.oak.show(b, {84 + slide, 1352}, g, t, leaf, hue, snow, late ? 0 : on * .4f);
  if (v.z > 1.75f && late) { put(b, w.near, -EDGE, -EDGE); put(b, w.fine, 100, 760); } else put(b, w.near, -EDGE, -EDGE);
  if (snow > 0) {
    b.fill(-300, 1300, 1500, 2300, [&](F x, F y, V3& c, F& a) { F d = y - hillYs(x); c = mix(wide(hex(0x8d9bd4)), wide(hex(0xc9d4f6)), noise2(x * F(.03f), y * F(.1f), 5)); a = smooth(F(-3.f), F(3.f), d) * vexp(-vmax(d, 0.f) * F(1 / 520.f)) * F(.80f * snow) * smooth(F(.1f), F(.5f), noise2(x * F(.02f), y * F(.05f), 9) + F(.42f) - d * F(.0004f)); });
    poly(b, {{194, 1040}, {262, 940}, {318, 850}, {380, 858}, {460, 864}, {540, 860}, {606, 852}, {652, 944}, {704, 1048}, {600, 1038}, {440, 1032}, {300, 1032}}, Pal(0x5f6ba8, 0x7f8dc8, 0x9fade0, 0xbfcaf2, 0xe2e9ff), [](F x, F y) { return F(.55f) + bristle(x, y * F(1.4f), 77) * F(.6f) - (y - F(940.f)) * F(.0014f); }, snow * .86f, 7);
    for (int i = 0; i < 130; ++i) { float u = std::fmod(rnd(i, 221) + t * (.22f + .2f * rnd(i, 222)), 1.f); b.dab(-40 + 1160 * rnd(i, 223) + 30 * std::sin(t * 1.4f + i), 560 + 900 * u, 2 + 2.6f * rnd(i, 224), 2 + 2.4f * rnd(i, 224), 0, hex(0xd5ddfa), snow * .8f); }
  }
  // Smoke from the chimney, and the lamp's light on everything around the glass.
  for (int i = 0; i < 9; ++i) { float u = std::fmod(t * .16f + i / 9.f, 1.f); b.dab(558 + 60 * u * u + 8 * std::sin(u * 8 + i), 770 - 150 * u, 7 + 26 * u, 6 + 17 * u, u * 2, hex(0x59588c), .20f * on * (1 - u) * std::min(1.f, u * 8)); }
  spill(b, WINDOW, 1, on, t);
  float aim = 0;
  window(b, {WINDOW, 1}, t, on, [&](Place p, float a) {
    if (t < 2.8f) shadow(b, p, cradle(t, ease(.35f, 1.25f, t), ease(1.15f, 1.7f, t)), a * (1 - ease(2.6f, 2.7f, t)));
    else if (t < 6.3f) { float in = ease(2.68f, 2.78f, t) * (1 - ease(6.02f, 6.1f, t)); shadow(b, p, waiting(t), a * in * .8f, 2); shadow(b, p, toddler(t), a * in); }
    else if (t < 8) { P2 far{lerp(-60, 170, ease(6.05f, 6.7f, t)), 0}; Body q; q.limb(far + P2{0, 140}, far + P2{0, 0}, 38, 27, 1).limb(far + P2{0, 0}, far + P2{4, -40}, 12, 10, 8).limb(far + P2{2, -58}, far + P2{8, -48}, 22, 17, 5).limb(far + P2{24, -50}, far + P2{31, -46}, 3, 2, 4).limb(far + P2{-8, -56}, far + P2{-20, -30}, 17, 10, 6); shadow(b, p, q, a * .85f, 2.4f); }
    else if (late) {
      P2 root = v(WINDOW + P2{-10, 8}); aim = std::min(std::atan2(vega.y - root.y, vega.x - root.x), -1.80f);
      Family f = family(t, settle(24.45f, 24.95f, t), ease(24.75f, 25.5f, t), aim);
      shadow(b, p, f, a, .9f);
      // Where one body lies on another, a thread of lamplight parts them.
      float x0, y0, x1, y1; f.box(x0, y0, x1, y1); Brush in = b; in.bottom = std::min(b.bottom, int((p.at.y + 114 - b.oy) / b.k));
      for (int i = 1; i < Family::ALL; ++i) {
        f.part[i].box(x0, y0, x1, y1);
        in.fill(p.at.x + x0, p.at.y + y0, p.at.x + std::min(x1, 100.f), p.at.y + y1, [&](F x, F y, V3& c, F& al) {
          F X = x - F(p.at.x), Y = y - F(p.at.y), d = f.part[i].dist(X, Y), under = f.dist(X, Y, 0, i), above = f.dist(X, Y, i + 1, Family::ALL);
          c = wide(hex(0xd88a2c)); al = vexp(-sq((d - F(.5f)) * F(1 / .8f))) * smooth(F(.2f), F(-2.2f), under) * smooth(F(-.4f), F(.8f), above) * F(.62f * a) * smooth(F(11.f), F(27.f), vsqrt(sq(X - F(f.root[i].x)) + sq(Y - F(f.root[i].y)))) * sel(X < F(100.f), F(1.f), F(0.f)); });
      }
    }
  });
  // The door opens on the lamp, and closes behind the one who goes.
  float door = ease(6.18f, 6.5f, t) * (1 - ease(7.0f, 7.3f, t));
  if (door > .01f && t < 8) {
    poly(b, {{549, 1355}, {618, 1356}, {620, 1180}, {552, 1179}}, Pal(0x5a2a10, 0xb06a18, 0xf0a52c, 0xffc94e, 0xffe79a), [](F x, F y) { return F(.72f) - (y - F(1180.f)) * F(.0016f) + bristle(y, x, 5) * F(.2f); }, std::min(1.f, door * 3), .6f);
    float e = lerp(549, 612, 1 - .82f * door); poly(b, {{549 - 3 * door, 1355 + 5 * door}, {e, 1356}, {e, 1180}, {552 - 3 * door, 1177 - 4 * door}}, Pal(0x0d0a18, 0x20152a, 0x3b2536, 0x5a3a42, 0x86604f), [](F x, F y) { return F(.34f) + bristle(y, x * F(1.2f), 7) * F(.5f); }, 1, .8f);
    b.fill(480, 1352, 800, 1480, [&](F x, F y, V3& c, F& a) { F Y = y - F(1356.f), X = x - F(586.f) - Y * F(.6f); c = wide(hex(0xffb43c)); a = smooth(F(46.f) + Y * F(.4f), F(20.f) + Y * F(.2f), vabs(X)) * smooth(F(0.f), F(5.f), Y) * vexp(-Y * F(.02f)) * F(.42f * door); }, 1);
  }
  if (t > 6.3f && t < 8.5f) { float x = 150 * std::max(0.f, t - 6.42f), px = 586 + x; walker(b, {{px, hillY(px) + lerp(6, 15, clamp01(x / 60))}, lerp(.86f, .97f, clamp01(x / 90))}, x, t, ease(6.36f, 6.52f, t) * (1 - ease(8.18f, 8.42f, t))); }
  if (t > 8.2f && t < 20) { float look = ease(8.75f, 9.35f, t); backward(b, {{800, 1374}, 1}, t, t > 11 ? 1 : look, .35f + .65f * look, ease(8.26f, 8.5f, t)); }
  gust(b, t, 8.02f, 8.72f, true); gust(b, t, 4.55f, 5.2f, true); gust(b, t, 5.98f, 6.55f, false);
  if (v.z < 3) blades((View{540, 960, 1 + (v.z - 1) * 1.25f}).on(frame), t, 1940 + 190 * (v.z - 1), 64, 330, snow, 0);
}

/** The two journeys: the grain on its way to where the person will stand, the year it has a name for, and the first candles. */
void journey(const Brush& b, const World& w, float t, P2 vega, P2 eye_) {
  float flare = std::exp(-std::pow((t - .2f) / .16f, 2.f)) + .35f * std::exp(-std::max(0.f, t - .2f) * 1.6f);
  star(b, vega, 7.5f + 6 * flare, PEARL, 1, 1 + .9f * flare + .12f * std::sin(t * 3)); if (t < 1.4f) b.light(vega.x, vega.y, 95, PEARL, .55f * flare);
  if (t < 9.9f) {
    float q = clamp01((t - SET) / (LANDING - SET)); P2 full = eye_ - vega, u = full * (1 / len(full)), aim = eye_ - u * (24 * lens(t).z), p = lerp(vega, aim, q), d = eye_ - vega, n{-u.y, u.x};
    if (t > SET) grain(b, vega, p, lerp(1.25f, 1, ease(0, 1, t)), PEARL, 1);
    float mark = ease(4.35f, 4.62f, t) * (1 - ease(6.0f, 6.3f, t));
    if (mark > 0) {
      // One of twenty-five equal pieces of the way: what light runs in a year.
      P2 a = vega + u * 13, c = vega + d * (1 / 25.f) + u * 8;
      hair(b, a, c, 4, hex(0xffffff), mark, mark); hair(b, a - n * 12, a + n * 12, 3, hex(0xffffff), mark, mark); hair(b, c - n * 12, c + n * 12, 3, hex(0xffffff), mark, mark);
      write(b, w.words[0], vega.x + 262, vega.y + 4, 108, hex(0xf4f1ff), mark, ease(4.45f, 5.25f, t), -.02f); write(b, w.words[9], vega.x + 186, vega.y + 72, 82, hex(0xb8bfe8), mark, ease(5.15f, 5.65f, t), -.02f);
    }
  }
}

/** The strings of candles from the watcher's eye to the stars. */
void chart(const Brush& b, const World& w, float t, P2 vega, P2 eye_) {
  const float away = ease(15.32f, 15.95f, t), blown = 20.58f;
  P2 eye2 = lerp(eye_, CHART_EYE, away);
  for (int k = 6; k >= 0; --k) {
    const Birthday& s = STARS[k]; const bool main = k == 1, quiet = k > 2;
    P2 end = CHART_EYE + up(s.way) * (s.far * UNIT); float pull = 1, name = ease(s.at + .12f, s.at + .62f, t), lit = 0, a = 1;
    if (main) { end = lerp(vega, end, away); name = ease(17.36f, 17.8f, t); }
    else {
      if (t < s.at - .1f) { continue; }
      // The string is slack at first, then snaps taut and hums.
      float q = (t - s.at + .1f) / .38f; pull = q < 1 ? ease(0, 1, q) : 1; a = clamp01(q * 2);
    }
    if (k == 0) name = ease(16.1f, 16.5f, t); if (k == 2) name = ease(18.72f, 19.2f, t);
    P2 d = end - eye2, u = d * (1 / len(d)), n{-u.y, u.x}; float l = len(d) * pull, since = t - s.at - .28f, hum = main ? (t > 16.7f && t < 18 ? 9 * std::exp(-(t - 16.7f) * 5) * std::sin((t - 16.7f) * 38) : 0) : since > 0 ? 10 * std::exp(-since * 5) * std::sin(since * 40) : 16 * (1 - pull);
    auto on = [&](float f) { return eye2 + u * (l * f) + n * (hum * std::sin(f * 3.1416f)); };
    float out = 1 - ease(20.68f, 21.02f, t), dim = quiet ? .5f : 1;
    for (int j = 0; j < 12; ++j) hair(b, on(j / 12.f), on((j + 1) / 12.f), main ? lerp(2.2f, 1.6f, away) : quiet ? 1.2f : 1.6f, lerp(PEARL, hex(0xffe7b0), .5f), .62f * a * out * dim, .62f * a * out * dim);
    float r = main ? lerp(7.5f, s.size, away) : s.size, pulse = std::exp(-std::pow((t - s.at - .3f) / .2f, 2.f)) + (main ? std::exp(-std::pow((t - 15.1f) / .22f, 2.f)) : 0);
    P2 tip = main || t > s.at + .28f ? end : end; star(b, tip, r * (1 + .5f * pulse), hex(s.tint), main ? out : clamp01((t - s.at + .1f) * 5) * out, (quiet ? .7f : 1.1f) + .7f * pulse);
    for (int j = 1; j <= s.years; ++j) {
      float f = float(j) / s.years * (1 - 7.f / len(d)), born = main ? 12.35f + (j - 1) * (2.55f / 24) : s.at + .02f + .30f * j / s.years, size = main ? lerp(1, .40f, away) : quiet ? .26f : .42f; P2 p = on(f);
      if (j == s.years && !main) f = 1;
      lit = settle(born, born + .16f, t); if (main && t > 15.3f) lit = lerp(1, .42f + .58f * ease(16.66f, 16.9f + .012f * j, t), away);
      float puff = blown + .34f * (p.x / 1080) + .05f * rnd(j, k), gone = 1 - ease(puff, puff + .09f, t);
      if (quiet) { b.light(p.x, p.y, 6, hex(0xffb040), .34f * lit * gone); b.dab(p.x, p.y, 2.1f, 2.1f, 0, hex(0xffdf90), .9f * lit * gone, .2f); continue; }
      float pop = main && t < 15 ? std::exp(-std::max(0.f, t - born) * 9) * (t > born) : 0; if (pop > .02f) b.light(p.x, p.y - 34 * size, 46, hex(0xffc040), .7f * pop);
      candle(b, p, size * (1 + .25f * pop), j, lit * gone, t, clamp01((t - born) * 14 + .0f) * a * out, t - puff);
    }
    if (name > 0) write(b, w.words[s.word], end.x + s.label.x, end.y + s.label.y, s.high, quiet ? hex(0xc6c9ea) : lerp(hex(s.tint), {1, 1, 1}, .35f), 1 - ease(20.5f, 20.8f, t), name, -.03f);
  }
}

/** The brow of the hill under the chart, and the valley that opens behind it. */
void lookout(const Brush& frame, const World& w, float t) {
  float crane = ease(20.80f, 22.05f, t), in = ease(23.2f, 24.02f, t);
  View s{540, 960 + 70 * crane, 1 + .01f * (t - 16)}, v{540, lerp(810, 1282, crane), lerp(1.0f, 1.05f, crane)}, n{540, 960 - 820 * crane + 90 * (1 - ease(15.3f, 15.95f, t)), lerp(1.35f, 1, ease(15.3f, 16.0f, t)) + .35f * crane};
  if (in > 0) {
    // We fall toward one lit window until it stands where the next picture has its own.
    P2 glass{657.5f, 1619}, at = lerp(v(glass), {662, 948}, in); v.z *= std::pow(17.f, in); v.cx = glass.x - (at.x - 540) / v.z; v.cy = glass.y - (at.y - 960) / v.z; s.z *= 1 + .5f * in;
  }
  Brush sb = s.on(frame), vb = v.on(frame), nb = n.on(frame);
  put(sb, w.dusk, -EDGE, -EDGE);
  float hush = t < 20.5f ? lerp(1, .55f, ease(15.6f, 16.4f, t)) : lerp(.55f, 1, ease(20.6f, 21.2f, t)); stars(sb, t, hush);
  if (t > 20.8f) setting(frame, t, 20.95f, s, 1);
  put(vb, w.vale, -EDGE, 0);
  static const int order[] = {7, 2, 8, 12, 4, 6, 10, 14, 0, 5, 13, 3, 11, 15, 9, 1};
  for (int i = 0; i < 16; ++i) { float k; int id = order[i]; P2 p = World::home(id, k); if (t > 20.4f) cottage(vb, p, k, id, ease(21.55f + .118f * i, 21.67f + .118f * i, t), t); else cottage(vb, p, k, id, 0, t); }
  if (crane < .98f) { put(nb, w.brow, -EDGE, 1184); backward(nb, {CHART_FEET, CHART_SIZE}, t, 1, 1, 1); blades(nb, t, 1960, 40, 260, 0, 9); }
}

/** Runs `other` on a sheet of its own and lays it over the frame with `cover(x, y)`. */
template <class S, class C> void over(const Brush& b, const S& other, const C& cover) {
  thread_local std::unique_ptr<Sheet> sheet;
  if (!sheet || sheet->w != b.s.w) sheet = std::make_unique<Sheet>(1080, 1920, b.s.S);
  other(Brush(*sheet, b.top, b.bottom));
  b.all([&](F x, F y, V3& c, F& a) { F skip; sample(*sheet, x, y, c, skip); a = cover(x, y); });
}

/** One frame of the film, in linear light. */
void scene(const Brush& b, const World& w, float t) {
  P2 vega, eye_;
  if (t < 9.72f || (t >= 11.86f && t < 15.75f)) {
    hillside(b, w, t, vega, eye_);
    float next = ease(15.4f, 15.74f, t);
    if (next > 0) over(b, [&](const Brush& o) { lookout(o, w, t); }, [&](F, F) { return F(next); });
    if (t < 11) journey(b, w, t, vega, eye_); else chart(b, w, t, vega, eye_);
    // We dive into the dark of the head, and come out of the dark of a blink.
    float dark = t < 11 ? ease(9.42f, 9.70f, t) : 1 - ease(11.86f, 12.1f, t);
    if (dark > 0) b.all([&](F x, F y, V3& c, F& a) { c = wide(hex(0x140a16)) * (F(.8f) + bristle(y, x, 3) * F(.6f)); a = F(dark); });
  } else if (t < 11.86f) {
    float open = settle(9.70f, 10.02f, t) * (1 - ease(11.70f, 11.85f, t)); View v{540, lerp(900, 930, ease(9.7f, 11.8f, t)), lerp(1.0f, 1.07f, ease(9.7f, 11.8f, t))};
    eye(v.on(b), w.shine, t, open);
    float dark = 1 - ease(9.70f, 9.86f, t) + ease(11.74f, 11.86f, t); if (dark > 0) b.all([&](F x, F y, V3& c, F& a) { c = wide(hex(0x140a16)) * (F(.8f) + bristle(y, x, 3) * F(.6f)); a = F(dark); });
    // The last dark: the grain runs away from us into the pupil and draws its thread in after it.
    P2 c = v(PUPIL), from{70, 262}; float q = clamp01((t - 9.86f) / (LANDING - 9.86f)), tail = clamp01((t - 10.35f) / (LANDING + .16f - 10.35f));
    if (q > 0 && tail < 1) {
      P2 p = lerp(from, c, 1 - std::pow(1 - q, 1.25f)), z = lerp(from, c, std::max(0.f, 1 - std::pow(1 - tail, 1.25f))); float s = lerp(3.1f, .55f, q);
      hair(b, z, p, lerp(3.0f, 1.8f, q), PEARL, 0, .85f);
      if (q < 1) { b.light(p.x, p.y, 19 * s, PEARL, .75f); b.light(p.x, p.y, 54 * s, PEARL, .15f); b.dab(p.x, p.y, 5 * s, 5 * s, 0, {1, 1, 1}, 1, .2f); }
    }
    float flash = t > LANDING ? std::exp(-(t - LANDING) * 6) : 0; if (flash > .01f) b.light(c.x, c.y, 210, hex(0xffd860), .8f * flash);
  } else if (t < 23.95f) {
    lookout(b, w, t);
    if (t < 22.2f) chart(b, w, t, CHART_EYE + up(STARS[1].way) * (STARS[1].far * UNIT), CHART_EYE);
    float next = ease(23.72f, 23.95f, t);
    if (next > 0) { P2 v2, e2; over(b, [&](const Brush& o) { hillside(o, w, t, v2, e2); star(o, v2, 9, PEARL, 1, 1.2f); }, [&](F, F) { return F(next); }); }
  } else {
    hillside(b, w, t, vega, eye_);
    star(b, vega, 9 + 2 * std::exp(-std::pow((t - 25.0f) / .3f, 2.f)), PEARL, 1, 1.2f + .15f * std::sin(t * 3));
    // A new grain has just left it, golden now, and brighter than the hundred others.
    View v = lens(t); P2 to = v(EYE), d = (to - vega) * (1 / len(to - vega));
    if (t > 24.95f) grain(b, vega, vega + d * (22 + 36 * (t - 24.95f)), .95f, BUTTER, 1);
    float say = ease(27.62f, 28.15f, t);
    if (say > 0) { P2 p = v({432, 1476}); b.light(p.x, p.y, 210, hex(0xffa92e), .13f * say); write(b, w.words[8], p.x + 2, p.y + 4, 176, hex(0x1a0f18), .55f * say, ease(27.5f, 28.3f, t), -.035f); write(b, w.words[8], p.x, p.y, 176, hex(0xffe28a), 1, ease(27.5f, 28.3f, t), -.035f); }
  }
}

/** Rough paper under the paint, a soft shoulder for the lights, and the bytes of the picture. */
void finish(const Sheet& s, std::vector<unsigned char>& out) {
  out.resize(size_t(s.w) * s.h * 3);
#pragma omp parallel for schedule(dynamic, 16)
  for (int y = 0; y < s.h; ++y) {
    alignas(64) float v[3][16];
    const F lane(_mm512_setr_ps(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15));
    for (int x = 0; x < s.w; x += 16) {
      size_t at = size_t(y) * s.stride + x;
      F X = (F(float(x)) + lane) * F(1 / s.S), Y(y / s.S);
      F tooth = noise2(X * F(.42f), Y * F(.42f), 200) * F(.5f) + noise2(X * F(.16f), Y * F(.16f), 201) * F(.5f) - F(.5f);
      F fiber = noise2(X * F(.02f), Y * F(.3f), 202) * F(.5f) + noise2(X * F(.3f), Y * F(.02f), 203) * F(.5f) - F(.5f);
      F cx = (X - F(540.f)) * F(1 / 540.f), cy = (Y - F(960.f)) * F(1 / 960.f);
      F k = (F(1.f) + tooth * F(.17f) + fiber * F(.10f)) * (F(1.f) - smooth(F(.7f), F(2.1f), cx * cx + cy * cy) * F(.30f)) * F(1.12f);
      const std::vector<float>* from[3] = {&s.r, &s.g, &s.b};
      for (int j = 0; j < 3; ++j) {
        F c = vmax(F(_mm512_loadu_ps(&(*from[j])[at])) * k, 0.f);
        c = sel(c > F(.6f), F(1.f) - F(.4f) * vexp((F(.6f) - c) * F(1 / .4f)), c);
        // The curve of sRGB, close enough for paint.
        F root = vsqrt(c), g = F(.662002687f) * root + F(.684122060f) * vsqrt(root) - F(.323583601f) * vsqrt(vsqrt(root)) - F(.0225411470f) * c;
        g = sel(c < F(.0031308f), c * F(12.92f), g);
        _mm512_store_ps(v[j], (sat(g) * F(255.f) + F(.5f)).v);
      }
      for (int i = 0; i < 16 && x + i < s.w; ++i)
        for (int j = 0; j < 3; ++j) out[(size_t(y) * s.w + x + i) * 3 + j] = (unsigned char)v[j][i];
    }
  }
}

int main(int count, char** words) {
  if (count < 4) return 1;
  float scale = float(std::atof(words[2]));
  std::vector<float> times;
  if (count > 5 && !std::strcmp(words[3], "from")) for (int i = 0; i < std::atoi(words[5]); ++i) times.push_back((std::atoi(words[4]) + i) / 30.f);
  else for (int i = 3; i < count; ++i) times.push_back(float(std::atof(words[i])));
  auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
  double start = now();
  auto world = std::make_unique<World>(scale);
  if (FILE* f = std::fopen(words[1], "rb")) {
    int size[2];
    while (std::fread(size, 4, 2, f) == 2) {
      std::vector<unsigned char> raw(size_t(size[0]) * size[1]); if (std::fread(raw.data(), 1, raw.size(), f) != raw.size()) return 1;
      Word q; q.w = size[0]; q.h = size[1]; for (unsigned char v : raw) q.v.push_back(v / 255.f); world->words.push_back(q);
    }
    std::fclose(f);
  }
  if (world->words.size() < 10) { std::fprintf(stderr, "no words in %s\n", words[1]); return 1; }
  world->paint();
  std::fprintf(stderr, "world %.1f s\n", now() - start);
  Sheet sheet(1080, 1920, scale);
  std::vector<unsigned char> bytes;
  for (float t : times) {
    double from = now();
    bands(sheet, [&](const Brush& b) { scene(b, *world, t); });
    finish(sheet, bytes);
    std::fwrite(bytes.data(), 1, bytes.size(), stdout);
    if (times.size() < 40) std::fprintf(stderr, "%.2f: %.2f s\n", t, now() - from);
  }
}
