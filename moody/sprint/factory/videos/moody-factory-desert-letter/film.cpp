/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * "Dear rainforest, it's the desert": the shots in order, the washes between them, and the paper under all of it.
 *
 *     film <scale> <time> [<time> ...]      frames at these seconds, raw RGB on stdout
 *     film <scale> from <first> <count>     frames in a row
 */
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include "air.h"
#include "canopy.h"
#include "dune.h"
#include "grain.h"

constexpr float END = 28.8f;

/** Everything that is made once. */
struct World {
  Writing forest{650}, moon{650};
  Forest trees;
  Canopy crowns;
  explicit World(float scale) : trees(scale), crowns(scale) {
    forest.word("Dear", 128, 940, 104);
    forest.word("rainforest,", 88, 1210, 90, .93f);
    forest.press();
    moon.word("Dear", 128, 960, 118);
    moon.word("moon,", 200, 1250, 128);
    moon.press();
  }
};

/** 0 to 3.95: the wind writes, and the parcel rises out of the words and comes to us. */
void letter(const Brush& frame, const World& w, float t) {
  float push = 1 + .035f * ease(0, 3.6f, t);
  Brush b = frame.view(540, lerp(960, 975, ease(0, 3.6f, t)), push);
  // The pen is already in the middle of "Dear" when the film starts.
  float q = clamp01(.17f + .83f * (t / 1.85f));
  DuneAt at;
  at.t = t; at.first = &w.forest; at.firstPen = q;
  dune(b, at);
  penDust(b, w.forest, -.38f, 1.85f, t, hex(0xffd08c));
  if (q < 1) { P2 p = w.forest.pen(q); b.light(p.x, p.y, 40, hex(0xffc070), .5f); }

  // On "package" (2.57) a handful of sand leaves the words and holds together.
  float form = ease(2.35f, 3.05f, t), near = ease(3.15f, 3.95f, t), bob = 9 * std::sin(t * 4.2f);
  P2 home{545, lerp(1090, 905, settle(2.3f, 3.0f, t)) + bob};
  float r = lerp(118, 132, form) * std::pow(6.f, near);
  P2 c = lerp(home, {540, 930}, near);
  if (t > 2.2f) {
    float hollow = ease(2.2f, 2.7f, t);
    b.dab(550, 1262, 215, 34, 0, hex(0x3a1230), .5f * hollow * (1 - near));
    for (int i = 0; i < 900; ++i) {
      float off = 2.2f + rnd(i, 1) * .55f, go = clamp01((t - off) / (.38f + .3f * rnd(i, 2)));
      if (t < off || go >= 1) continue;
      float e = go * go * (3 - 2 * go), a = rnd(i, 4) * 6.28f + go * 5;
      P2 from{320 + rnd(i, 5) * 460, 1236 + rnd(i, 6) * 46}, to = c + P2{(rnd(i, 7) - .5f) * r * 1.6f, (rnd(i, 8) - .5f) * r * 1.5f};
      P2 p = lerp(from, to, e) + P2{std::cos(a), std::sin(a) * .5f} * (std::sin(go * 3.14f) * 95);
      b.dab(p.x, p.y, 3.4f + 3 * rnd(i, 9), 2.6f, a, lerp(hex(0xc4612f), hex(0xffd28a), rnd(i, 10)), .95f);
    }
    parcel(b, c.x, c.y, r, .07f * std::sin(t * 3.1f) - .05f, form, t, ease(3.45f, 3.95f, t) * .75f);
    for (int i = 0; i < 70; ++i) {
      float life = std::fmod(t * 1.3f + rnd(i, 21), 1.f);
      b.dab(c.x + (rnd(i, 22) - .5f) * r * 1.6f + life * 30, c.y + r * (.85f + life * 1.3f * rnd(i, 23)), 2.6f, 2.2f, 0, hex(0xffc47a), form * (1 - life) * .9f);
    }
  }
  grass(b, t, 0);
}

/** 3.6 to 7.65: the parcel is a swarm of grains; one of them has a lamp in it, and in the lamp's light a seedling stands up. */
void dust(const Brush& frame, float t) {
  const float lamp = ease(5.5f, 6.05f, t) * (1 + .06f * std::sin(t * 11) * std::sin(t * 7)), sprout = settle(6.45f, 7.2f, t);
  const float go = ease(3.6f, 5.3f, t), away = ease(7.2f, 7.8f, t);
  Brush b = frame.view(540, 960, 1);
  dustAir(b, t, lamp);
  // The far grains first; each flies out of the middle and hangs there, turning.
  for (int i = 0; i < 64; ++i) {
    float z = float(i) / 64, a = i * 2.4f + rnd(i, 300), out = 240 + 640 * rnd(i, 301), size = lerp(12, 86, z * z) * (.7f + .7f * rnd(i, 302)), open = lerp(.24f, 1, settle(3.5f, 4.9f, t)) * lerp(1, 1.35f, go * z);
    P2 p{540 + std::cos(a + t * .1f) * out * open + 14 * std::sin(t * 1.3f + i), 900 + std::sin(a + t * .1f) * out * 1.45f * open + 12 * std::cos(t * 1.1f + i * 2)};
    if (z > .3f && len(p - P2{540, 860}) < 470 * go) continue;
    float blur = std::abs(z - .45f) * .5f + .02f;
    grain(b, p.x, p.y, size, Turn(t * (rnd(i, 303) - .5f) * 3 + i, i * 1.3f + t * .6f), i * 5 + 11, blur, lamp * .0f, 0, .95f, .12f * (1 - z));
  }
  float r = lerp(70, 392, go) * (1 + .5f * away) + 6 * std::sin(t * 2);
  if (lamp > 0) b.light(540, 850, r * 1.5f, hex(0xff9a2c), .5f * lamp);
  grain(b, 540, 850 + 10 * std::sin(t * 1.6f), r, Turn(.4f + t * lerp(.55f, .12f, go), .3f + .1f * std::sin(t)), 7, .012f, lamp, sprout, 1);
  for (int i = 0; i < 90; ++i) {
    float a = rnd(i, 310) * 6.28f + t * .3f, d = r * (1.02f + 1.1f * rnd(i, 311)), y = std::fmod(rnd(i, 312) * 200 + t * 30, 200.f);
    b.dab(540 + std::cos(a) * d, 850 + std::sin(a) * d * 1.2f - y * .3f, 2 + 2.5f * rnd(i, 313), 2, a, lerp(hex(0xb0703c), hex(0xffc860), lamp), .8f);
  }
}

/** 9.7 to 10.85: the ridge again; the wind takes thousands of lit grains up off it and they become the ribbon. */
void ridge(const Brush& frame, float t) {
  Brush b = frame.view(lerp(610, 700, ease(9.6f, 10.9f, t)), lerp(720, 650, ease(9.6f, 10.9f, t)), lerp(1.35f, 1.5f, ease(9.6f, 10.9f, t)));
  DuneAt at;
  at.t = t; at.gust = .55f; at.lift = 1;
  dune(b, at);
  std::vector<P2> k{{60, 760}, {330, 640}, {560, 560}, {760, 420}, {960, 330}, {1300, 210}, {1700, 160}};
  for (P2& p : k) p.y += 12 * std::sin(t * 3 + p.x * .01f);
  Curve c(k, 40);
  ribbon(b, c, [](F u) { return F(26.f) + u * F(120.f); }, 150, t, 900, TAN, GOLD, .95f * ease(9.6f, 10.3f, t), .2f, 600);
  for (int i = 0; i < 1500; ++i) {
    float life = std::fmod(rnd(i, 610) + t * (.55f + .4f * rnd(i, 611)), 1.f), x = rnd(i, 612) * 1100, y = crestAt(x) + 14 + 230 * rnd(i, 613) * rnd(i, 614);
    P2 up = c.place(c.length * clamp01((x + 200 + 900 * life) / 1700)); up.y += (rnd(i, 615) - .5f) * (90 + 130 * life);
    P2 p = lerp({x + life * 260, y}, up, ease(0, .75f, life));
    float fade = std::sin(life * 3.14f), z = 1.5f + 2.2f * rnd(i, 616);
    if (i % 4 == 0) b.light(p.x, p.y, z * 4, hex(0xffa030), .5f * fade);
    b.dab(p.x, p.y, z * 1.5f, z * .8f, -.5f, lerp(hex(0xffb858), hex(0xfff0c0), rnd(i, 617)), fade);
  }
}

/** Where the feather is while it falls, how it is turned, and how wide we see it. */
void falling(float t, P2& p, float& angle, float& flat) {
  const float land = 21.35f, q = clamp01((t - 20.1f) / (land - 20.1f)), swing = std::sin(q * 9.4f + .6f) * (1 - q);
  p = {lerp(560, 688, q) + 190 * swing, lerp(330, 826, q) - 40 * std::abs(std::cos(q * 9.4f + .6f)) * (1 - q)};
  angle = -.30f - .75f * std::cos(q * 9.4f + .6f) * (1 - q); flat = 1 - .35f * std::abs(std::sin(q * 9.4f)) * (1 - q);
}

/** 20.35 to the end: the feather lands beside the old letter, the wind wipes the sand and writes "Dear moon," and the moon answers. */
void answer(const Brush& frame, const World& w, float t) {
  Brush b = frame.view(540, lerp(950, 962, ease(20.4f, 28, t)), lerp(1.0f, 1.045f, ease(20.4f, 28.6f, t)));
  const float wipe = ease(20.75f, 21.65f, t), pen = clamp01((t - 21.55f) / 1.75f);
  DuneAt at;
  at.t = t; at.night = lerp(.74f, 1, ease(20.4f, 23.4f, t));
  at.first = &w.forest; at.firstPen = 1; at.firstDepth = .72f * (1 - wipe);
  if (pen > 0) { at.second = &w.moon; at.secondPen = pen; }
  at.gust = .9f * ease(20.6f, 21.1f, t) * (1 - ease(21.4f, 22.1f, t));
  at.moon = settle(21.6f, 25.2f, t);
  at.shine = t > 24.3f ? lerp(-.15f, 1.25f, ease(24.35f, 25.9f, t)) : -1;
  // It runs along once more, softer, under "moody.tools".
  if (t > 26.1f) at.pass = lerp(-.3f, 1.4f, ease(26.1f, 28.2f, t));
  dune(b, at);
  if (at.shine > -.5f && at.shine < 1.1f && at.shine > 0) { P2 p = w.moon.pen(at.shine); b.light(p.x, p.y, 60, hex(0xffedc0), .55f); }
  penDust(b, w.moon, 21.55f, 23.3f, t, hex(0xe8dcd8));
  if (t > 24.3f)
    for (int i = 0; i < 60; ++i) {
      float born = 24.45f + rnd(i, 640) * 4, age = t - born;
      if (age < 0 || age > 1.6f) continue;
      P2 p = w.moon.pen(rnd(i, 641)); float up = std::sin(age / 1.6f * 3.14f);
      b.light(p.x + age * 40, p.y - age * 44, 8, hex(0xffd890), .6f * up); b.dab(p.x + age * 40, p.y - age * 44, 2.4f, 2.4f, 0, hex(0xfff4d0), up);
    }
  P2 p; float angle, flat;
  falling(t, p, angle, flat);
  // It lies on its own shadow; the wind works at its tip, most of all on "moody.tools".
  float rest = ease(21.3f, 21.6f, t), stir = rest * (.018f * std::sin(t * 9) + .012f * std::sin(t * 23) + .05f * std::exp(-std::pow((t - 26.75f) / .5f, 2.f)) * std::sin(t * 31));
  feather(b, p, 285, angle + stir, .16f + stir * 2.4f, flat, .55f * ease(20.7f, 21.35f, t), lerp({1, 1, 1}, {.86f, .84f, 1.0f}, at.night));
  grass(b, t, at.night);
}

void crowns(const Brush& b, const World& w, float t) {
  w.crowns.show(b, t, ease(17.6f, 20.9f, t));
  float q = (t - 18.95f) / 1.35f;
  if (q > 0 && q < 1.05f) {
    P2 p{lerp(-190, 1290, q), 1010 - 230 * std::sin(q * 2.2f) + 14 * std::sin(t * 18)};
    parrot(b, p.x, p.y, 225, std::sin(t * 19), -.16f + .22f * q);
  }
  // The feather leaves it in the middle of the frame and comes toward us.
  float f = (t - 19.62f) / .75f;
  if (f > 0) { float g = clamp01(f); feather(b, {lerp(560, 560, g) + 60 * std::sin(f * 4), lerp(850, 330, g) + 330 * std::sin(g * 3.14f)}, lerp(70, 285, g), -.4f + std::sin(f * 4.5f) * .8f, .2f, .8f, 0); }
}

/** One shot by its number. */
void shot(const Brush& b, const World& w, int n, float t) {
  switch (n) {
    case 0: letter(b, w, t); break;
    case 1: dust(b, t); break;
    case 2: w.trees.show(b, t, lerp(300, 1950, ease(7.45f, 9.8f, t)), false); break;
    case 3: ridge(b, t); break;
    case 4: coast(b, t, lerp(-60, 620, ease(10.4f, 12.6f, t))); break;
    case 5: ocean(b, t, lerp(-60, 120, ease(12.2f, 14.6f, t))); break;
    case 6: cloud(b, t, 700 * ease(15.2f, 16.2f, t) * ease(15.2f, 16.2f, t)); break;
    case 7: w.trees.show(b, t, lerp(240, 1500, ease(15.6f, 17.3f, t)), true, 1.0f); break;
    case 8: w.trees.show(b, t, 1500, true, 1.2f); b.all([](F, F, V3& c, F& a) { c = V3(.02f, .09f, .05f); a = F(.45f); }); uncurl(b, t, ease(16.65f, 18.0f, t)); break;
    case 9: crowns(b, w, t); break;
    default: answer(b, w, t);
  }
}

/** When each shot takes over from the one before, and how long the wash between them runs. */
constexpr float CUT[] = {0, 3.86f, 7.62f, 9.72f, 10.84f, 11.98f, 14.62f, 15.86f, 16.82f, 18.14f, 20.32f, 99};
constexpr float WASH[] = {0, .24f, .34f, .34f, .40f, .44f, .40f, .30f, .24f, .34f, .40f, 0};

/** One frame of the film, in linear light. */
void scene(const Brush& b, const World& w, float t) {
  int n = 0;
  while (t >= CUT[n + 1]) ++n;
  shot(b, w, n, t);
  float left = CUT[n + 1] - t;
  if (left >= WASH[n + 1]) return;
  // The next picture washes in from the left in the strokes of a dry brush; the first one breaks through the parcel as it falls apart.
  const float q = 1 - left / WASH[n + 1], edge = lerp(-420, 1500, q);
  thread_local std::unique_ptr<Sheet> other;
  if (!other || other->w != b.s.w) other = std::make_unique<Sheet>(1080, 1920, b.s.S);
  Brush o(*other, b.top, b.bottom);
  shot(o, w, n + 1, t);
  b.all([&](F x, F y, V3& c, F& a) {
    F wet;
    if (n == 0) wet = F(q * 2.6f - .9f) + (fbm2(x * F(.009f), y * F(.009f), 700) - F(.5f)) * F(1.5f) - vsqrt(sq(x - F(540.f)) + sq(y - F(900.f))) * F(.0008f);
    else wet = (F(edge) + (noise2(F(3.f), y * F(.0032f), 700 + n) - F(.5f)) * F(420.f) - x) * F(1 / 300.f) + bristle(x, y * F(.55f), 702 + n) * F(1.5f);
    a = smooth(F(-.07f), F(.07f), wet);
    F skip; sample(*other, x, y, c, skip);
  });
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
      F k = (F(1.f) + tooth * F(.2f) + fiber * F(.12f)) * (F(1.f) - smooth(F(.7f), F(2.1f), cx * cx + cy * cy) * F(.34f));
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
  float scale = count > 1 ? float(std::atof(words[1])) : 1;
  std::vector<float> times;
  if (count > 4 && !std::strcmp(words[2], "from")) for (int i = 0; i < std::atoi(words[4]); ++i) times.push_back((std::atoi(words[3]) + i) / 30.f);
  else for (int i = 2; i < count; ++i) times.push_back(float(std::atof(words[i])));
  auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
  double start = now();
  World world(scale);
  std::fprintf(stderr, "world %.1f s\n", now() - start);
  Sheet sheet(1080, 1920, scale);
  std::vector<unsigned char> bytes;
  for (float t : times) {
    double from = now();
    bands(sheet, [&](const Brush& b) { scene(b, world, t); });
    finish(sheet, bytes);
    std::fwrite(bytes.data(), 1, bytes.size(), stdout);
    if (times.size() < 40) std::fprintf(stderr, "%.2f: %.2f s\n", t, now() - from);
  }
}
