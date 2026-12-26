/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The receiver's forest, from the crown to the river, painted twice: in gray-green rain and in gold after the dust has come.
 *
 * It is one tall set, 1080 by 3900. Three sheets hold what stands still (pale trunks, the great trunk with its roots, the
 * leaves close to us) and slide past at their own speeds; air, water, and gold are painted on every frame.
 */
#pragma once
#include "paint.h"

/** Which weather a sheet is painted in. */
struct Weather {
  Pal leaf, far, bark, soil;
  P3 high, low, mist, water, waterLit;
};
inline const Weather& weather(bool gold) {
  static const Weather rain{Pal(0x0e211f, 0x1f3f38, 0x3a6153, 0x64897a, 0xa9c4b4), Pal(0x4c6a66, 0x5d7d77, 0x74948c, 0x8fada4, 0xb0c8bf), Pal(0x161a1a, 0x2e3431, 0x4f544c, 0x7a7c70, 0xa9ab9e), Pal(0x15110f, 0x2b211a, 0x453527, 0x66523d, 0x8f785b),
                            hex(0x9fb8b0), hex(0x48625c), hex(0x9cb5ad), hex(0x4a3a28), hex(0x9a8460)};
  static const Weather sun{Pal(0x05271f, 0x0c5238, 0x1f8a4c, 0x7fc24a, 0xf4e07a), Pal(0x2f7a5a, 0x4c9a68, 0x7dbb74, 0xb9d684, 0xf6e6a0), Pal(0x24130f, 0x51291a, 0x8c4c24, 0xcf8434, 0xffcf78), Pal(0x1c0f0c, 0x3c2014, 0x6b3a1c, 0xa86228, 0xe89a44),
                           hex(0xfff0b4), hex(0x2f8060), hex(0xf4e39a), hex(0x6a4520), hex(0xf0b858)};
  return gold ? sun : rain;
}

/** A leaf from `p` to `q`, `wide` of its length across, its midrib bent by `bend`, `tone` lighter or darker. */
inline void leaf(const Brush& b, P2 p, P2 q, float broad, float bend, const Pal& pal, float tone, int seed, float veins = 13) {
  P2 way = q - p;
  float l = len(way), ca = way.x / l, sa = way.y / l, m = l * (broad + std::abs(bend) * .3f) + 4;
  float x0 = std::min(p.x, q.x) - m, x1 = std::max(p.x, q.x) + m, y0 = std::min(p.y, q.y) - m, y1 = std::max(p.y, q.y) + m;
  if (!b.sees(x0, y0, x1, y1)) return;
  float px = b.k / l;
  b.fill(x0, y0, x1, y1, [&](F x, F y, V3& c, F& a) {
    F dx = x - F(p.x), dy = y - F(p.y), u = (dx * F(ca) + dy * F(sa)) * F(1 / l), v = (dy * F(ca) - dx * F(sa)) * F(1 / l) - u * (F(1.f) - u) * F(bend);
    F av = vabs(v), e = sat(F(1.f) - u), w = vsqrt(sat(u)) * vsqrt(e * vsqrt(e)) * F(broad * 1.85f) * (F(1.f) - smooth(F(.72f), F(.96f), u) * F(.45f));
    w += (noise2(u * F(17.f), sel(v > F(0.f), F(1.f), F(5.f)) + F(float(seed)), 120) - F(.5f)) * F(broad * .13f);
    F run = u - av * F(.72f), vq = fract(run * F(veins)), rib = vmin(vq, F(1.f) - vq) * F(1 / veins);
    F side = sel(v > F(0.f), F(-.13f), F(.13f));
    F puff = vsin(vq * F(3.1416f)) * F(.13f);
    F t = F(.47f + tone) + side + puff + bristle(av * F(l), run * F(l) * F(.8f) + F(seed * 7.f), 121) * F(.30f) - smooth(F(.45f), F(1.f), av / vmax(w, 1e-4f)) * F(.1f) + (noise2(u * F(3.f), v * F(5.f) + F(float(seed)), 123) - F(.5f)) * F(.24f);
    F line = F(1.f) - smooth(F(.0016f), F(.0042f) + F(px), rib), mid = F(1.f) - smooth(F(.006f), F(.010f) + F(px), av + u * F(.005f));
    t += vmax(line * F(.13f), mid * F(.34f));
    c = ramp(pal, t, .3f);
    a = (F(1.f) - smooth(w - F(px), w + F(px), av)) * sel((u > F(0.f)) & (u < F(1.f)), F(1.f), F(0.f));
  });
}

/** One of the three great leaves. */
struct Big { P2 p, q; float broad, bend; };
constexpr Big BIG[3] = {{{-10, 520}, {900, 1110}, .27f, .10f}, {{1130, 1330}, {260, 1960}, .27f, .02f}, {{-60, 2070}, {730, 2650}, .24f, .06f}};

/** The way the water and the gold go: down three leaves, along a root, and out into the river. */
struct Way {
  std::vector<Curve> on;   // the parts that run over something
  Curve all;
  Way() {
    std::vector<P2> knots;
    auto rib = [&](const Big& g, float from) {
      P2 way = g.q - g.p;
      for (int i = 0; i < 5; ++i) { float u = lerp(from, .99f, i / 4.f); knots.push_back(g.p + way * u + P2{-way.y, way.x} * (u * (1 - u) * g.bend)); }
      on.emplace_back(std::vector<P2>(knots.end() - 5, knots.end()), 18);
    };
    rib(BIG[0], .07f); rib(BIG[1], .29f); rib(BIG[2], .42f);
    for (P2 p : {P2{668, 2752}, {560, 2872}, {420, 2992}, {330, 3096}, {360, 3190}, {560, 3290}, {900, 3350}, {1300, 3400}}) knots.push_back(p);
    all = Curve(knots, 18);
    on.emplace_back(std::vector<P2>(knots.begin() + 14, knots.begin() + 20), 18);
  }
};

struct Forest {
  static constexpr float TALL = 3900;
  Way way;
  std::vector<std::vector<Sheet>> sheets;   // [gold][plane]

  explicit Forest(float scale) {
    for (int g = 0; g < 2; ++g) {
      std::vector<Sheet> s;
      s.emplace_back(1240, 2900, scale * .5f);
      s.emplace_back(1240, TALL, scale);
      s.emplace_back(1240, TALL * 1.3f, scale * .6f);
      const Weather& w = weather(g);
      bands(s[0], [&](const Brush& b) { pale(b, w); });
      bands(s[1], [&](const Brush& b) { middle(b, w); });
      bands(s[2], [&](const Brush& b) { close(b, w); });
      sheets.push_back(std::move(s));
    }
  }

  /** Trunks far back in the mist, with crowns hanging between them. */
  static void pale(const Brush& b, const Weather& w) {
    for (int k = 0; k < 2; ++k)
      for (int i = 0; i < 9 + 3 * k; ++i) {
        float x = (i + .2f + .6f * rnd(i, 130 + k)) * 1240 / (9 + 3 * k), half = (k ? 26 : 15) * (.6f + rnd(i, 132) * .9f), lean = (rnd(i, 133) - .5f) * 90;
        Pal p = w.far.toward(w.mist, k ? .25f : .62f);
        b.fill(x - 200, 0, x + 200, 2900, [&](F px, F py, V3& c, F& a) {
          F mid = F(x) + (py - F(1450.f)) * F(lean / 2900) + vsin(py * F(.002f) + F(i * 1.f)) * F(16.f), wd = F(half) * (F(1.f) + vexp((py - F(2620.f)) * F(1 / 130.f)) * F(1.2f));
          F v = (px - mid) / wd;
          c = ramp(p, F(.42f) - v * F(.3f) + bristle(py, px, 134) * F(.35f), .3f);
          a = F(1.f) - smooth(F(.94f), F(1.04f), vabs(v));
        });
        for (int j = 0; j < 26; ++j) {
          float y = rnd(i * 31 + j, 135) * 2500, a = rnd(i * 31 + j, 136) * 6.28f, l = 70 + 90 * rnd(i * 31 + j, 137), sx = x + (rnd(i * 31 + j, 138) - .5f) * 260;
          leaf(b, {sx, y}, {sx + std::cos(a) * l, y + std::abs(std::sin(a)) * l + 20}, .26f, .3f, p, (rnd(j, 139) - .5f) * .3f, j, 5);
        }
      }
  }

  /** The great trunk with its buttress roots, vines, the bank, and the three leaves the water runs down. */
  void middle(const Brush& b, const Weather& w) const {
    // The sheet has 80 units of margin on the left; everything below speaks the set's own x.
    Brush q = b; q.ox -= 80;
    q.fill(-80, 2900, 1160, TALL, [&](F x, F y, V3& c, F& a) {
      F top = F(3040.f) + vsin(x * F(.006f)) * F(34.f) + noise2(x * F(.03f), F(1.f), 140) * F(20.f);
      F litter = noise2(x * F(.05f), y * F(.12f), 141);
      c = ramp(w.soil, F(.5f) - (y - top) * F(.0012f) + (litter - F(.5f)) * F(.5f) + bristle(x, y, 142) * F(.3f), .3f);
      a = smooth(F(-2.f), F(2.f), y - top);
    });
    q.fill(480, 0, 1160, 3160, [&](F x, F y, V3& c, F& a) {
      F flare = vexp((y - F(2960.f)) * F(1 / 200.f)), mid = F(850.f) + vsin(y * F(.0011f)) * F(28.f), wd = F(118.f) + flare * F(120.f) - (F(3000.f) - y) * F(.008f);
      F v = (x - mid) / wd, folds = noise2(x * F(.03f) + flare * v * F(2.f), y * F(.0016f), 143);
      F knot = fbm2(x * F(.02f), y * F(.004f), 144);
      F t = F(.5f) - v * F(.34f) + (folds - F(.5f)) * F(.6f) + (knot - F(.5f)) * F(.4f) + bristle(y, x, 146) * F(.34f);
      F moss = smooth(F(.5f), F(.66f), fbm2(x * F(.012f), y * F(.006f), 147) + (F(0.f) - v) * F(.12f));
      c = mix(ramp(w.bark, t, .3f), ramp(w.leaf, t - F(.04f), .3f), moss * F(.85f));
      a = (F(1.f) - smooth(F(.99f), F(1.f) + F(2.f) / wd, vabs(v) + (noise2(y * F(.04f), F(3.f), 148) - F(.5f)) * F(.04f))) * (F(1.f) - smooth(F(3050.f), F(3120.f), y + bristle(y * F(.5f), x, 149) * F(90.f)));
    });
    auto root = [&](std::vector<P2> k, float w0, float w1, int seed) {
      Curve c(k, 20);
      q.fill(c.x0 - w0, c.y0 - w0, c.x1 + w0, c.y1 + w0 + 40, [&](F x, F y, V3& col, F& a) {
        F d, s, side;
        c.near(x, y, d, s, side);
        F u = s * F(1 / c.length), wd = mix(F(w0), F(w1), vsqrt(u)) * (F(.25f) + F(.75f) * smooth(F(0.f), F(.3f), u)), v = d / wd * side;
        F t = F(.56f) + v * F(.4f) + bristle(s, d * side, 150 + seed) * F(.5f) + (noise2(s * F(.01f), d * F(.05f), 155) - F(.5f)) * F(.3f);
        F moss = smooth(F(.5f), F(.62f), fbm2(x * F(.014f), y * F(.014f), 157) + v * F(.14f));
        col = mix(ramp(w.bark, t, .3f), ramp(w.leaf, t, .3f), moss * F(.7f));
        F body = F(1.f) - smooth(F(1.f) - F(2.f) / wd, F(1.f) + F(1.f) / wd, vabs(v));
        F under = (F(1.f) - smooth(F(1.f), F(1.55f), vabs(v))) * F(.5f);
        a = body + (F(1.f) - body) * under; col = col * (body / vmax(a, .001f));
      });
    };
    root({{870, 2600}, {940, 2770}, {990, 2880}, {1090, 3020}, {1200, 3090}}, 92, 34, 0);
    root({{850, 2600}, {840, 2760}, {860, 2930}, {900, 3080}, {980, 3230}}, 88, 16, 1);
    root({{830, 2560}, {760, 2740}, {690, 2900}, {600, 3060}, {610, 3230}}, 88, 14, 2);
    root({{840, 2470}, {700, 2700}, {560, 2872}, {420, 2992}, {330, 3096}, {250, 3190}}, 92, 16, 3);
    root({{560, 2880}, {380, 2930}, {200, 3010}, {60, 3060}, {-90, 3060}}, 40, 14, 4);
    for (int i = 0; i < 7; ++i) {
      float x = 40 + rnd(i, 160) * 1000, y = -50 + rnd(i, 161) * 500, l = 900 + 1200 * rnd(i, 162), s = (rnd(i, 163) - .5f) * 260;
      Curve vine({{x, y}, {x + s * .2f + 20, y + l * .33f}, {x + s, y + l * .66f}, {x + s * .8f, y + l}}, 30);
      stroke(q, vine, 7, 4, w.bark.c[0], w.bark.c[3]);
      for (int j = 0; j < 12; ++j) { P2 at = vine.place(vine.length * (j + rnd(j, 164)) / 12); float d = j % 2 ? 1.f : -1.f, z = 46 + 40 * rnd(i * 13 + j, 165); leaf(q, at, at + P2{d * z, z * .75f}, .3f, d * .3f, w.leaf, (rnd(j, 166) - .4f) * .3f, i * 13 + j, 6); }
    }
    // Shrubs and ferns that close the sides and the foot of the set.
    for (int i = 0; i < 150; ++i) {
      bool left = rnd(i, 170) < .5f;
      float y = 120 + rnd(i, 171) * 3020, x = left ? -90 + rnd(i, 172) * 210 : 1160 - rnd(i, 172) * 190, l = 150 + 190 * rnd(i, 173), a = (left ? .1f : 3.04f) + (rnd(i, 174) - .5f) * 1.9f;
      leaf(q, {x, y}, {x + std::cos(a) * l, y + std::sin(a) * l + 40}, .2f + .16f * rnd(i, 175), (rnd(i, 176) - .5f) * .8f, w.leaf, (rnd(i, 177) - .62f) * .42f, i, 9);
    }
    for (int i = 0; i < 90; ++i) {
      float x = -60 + rnd(i, 180) * 1200, y = 3110 + rnd(i, 181) * 130, a = -1.57f + (rnd(i, 182) - .5f) * 2.2f, l = 60 + 130 * rnd(i, 183);
      if (x > 200 && x < 760 && rnd(i, 184) < .75f) continue;
      leaf(q, {x, y}, {x + std::cos(a) * l, y + std::sin(a) * l}, .15f, (rnd(i, 185) - .5f) * .9f, w.leaf, (rnd(i, 186) - .5f) * .4f, i, 7);
    }
    for (int i = 0; i < 3; ++i) big(q, BIG[i].p, BIG[i].q, BIG[i].broad, BIG[i].bend, w, 3 + i * 2);
  }
  /** One of the three great leaves, with the shadow it throws on what hangs behind it. */
  static void big(const Brush& b, P2 p, P2 q, float broad, float bend, const Weather& w, int seed) {
    P2 way = q - p;
    float l = len(way), ca = way.x / l, sa = way.y / l;
    b.fill(std::min(p.x, q.x) - 260, std::min(p.y, q.y) - 260, std::max(p.x, q.x) + 260, std::max(p.y, q.y) + 330, [&](F x, F y, V3& c, F& a) {
      F dx = x - F(p.x + 20), dy = y - F(p.y + 74), u = (dx * F(ca) + dy * F(sa)) * F(1 / l), v = (dy * F(ca) - dx * F(sa)) * F(1 / l) - u * (F(1.f) - u) * F(bend);
      F e = sat(F(1.f) - u), wd = vsqrt(sat(u)) * vsqrt(e * vsqrt(e)) * F(broad * 1.7f);
      c = wide(w.leaf.c[0]) * F(.6f);
      a = (F(1.f) - smooth(wd - F(.05f), wd + F(.05f), vabs(v))) * F(.72f);
    });
    leaf(b, p, q, broad, bend, w.leaf, .10f, seed, 13);
  }

  /** Dark leaves close to the lens, on both sides. */
  static void close(const Brush& b, const Weather& w) {
    Brush q = b; q.ox -= 80;
    Pal p = w.leaf.toward(hex(0x03100f), .62f);
    for (int i = 0; i < 44; ++i) {
      bool left = i % 2;
      float y = i * 118 + rnd(i, 190) * 90, x = left ? -150.f : 1230.f, l = 250 + 200 * rnd(i, 191), a = (left ? .25f : 2.9f) + (rnd(i, 192) - .5f) * 1.5f;
      if (y > 3700 && y < 4500) continue;
      leaf(q, {x, y}, {x + std::cos(a) * l, y + std::sin(a) * l}, .24f, (rnd(i, 193) - .5f) * .7f, p, -.12f + .2f * rnd(i, 194), i, 9);
    }
  }

  /** The set at `t`, its top edge `at` units above the frame's. */
  void show(const Brush& frame, float t, float at, bool gold, float zoom = 1) const {
    const Weather& w = weather(gold);
    Brush b = frame.view(540, at + 960, zoom);
    b.all([&](F x, F y, V3& c, F& a) {
      F g = (y - F(at)) * F(1 / 1920.f) * F(.55f) + F(at / 5200) + bristle(x, y, 195) * F(.1f);
      c = mix(wide(w.high), wide(w.low), smooth(F(.0f), F(.85f), g));
      if (gold) {
        F ray = noise2((x + y * F(.55f)) * F(.006f), F(t * .15f), 196) * F(.6f) + noise2((x + y * F(.55f)) * F(.017f), F(t * .2f + 4), 197) * F(.4f);
        c += wide(hex(0xffe08a)) * (smooth(F(.5f), F(.75f), ray) * F(.4f));
      }
      a = F(1.f);
    });
    const auto& s = sheets[gold];
    lay(b, s[0], -80, at * .5f, 1, 0, 0, 2, t);
    b.all([&](F x, F y, V3& c, F& a) {
      c = wide(w.mist);
      a = smooth(F(.35f), F(.85f), fbm2(x * F(.0018f) - F(t * .12f), y * F(.0035f), 198)) * F(gold ? .5f : .62f);
    });
    river(b, t, w, gold);
    lay(b, s[1], -80, 0, 1, 0, 0, 3.2f, t);
    river(b, t, w, gold, true);
    water(b, t, gold);
    lay(b, s[2], -80, -at * .3f, 1, 0, 0, 8, t);
    if (!gold) {
      b.all([&](F x, F y, V3& c, F& a) {
        c = wide(hex(0xd9ebe4)); a = F(0.f);
        for (int k = 0; k < 3; ++k) {
          F sx = (x + (y - F(at)) * F(.09f)) * F(1 / (11.f + k * 9)), col = vfloor(sx), id = hash3(_mm512_cvtps_epi32(col.v), _mm512_set1_epi32(k), _mm512_set1_epi32(77));
          F f = fract((y - F(at)) * F(1 / (520.f + k * 260)) - F(t * (3.4f + k * .5f)) + id * F(9.f));
          F thin = F(1.f) - smooth(F(0.f), F((.9f + k * .6f) / (11.f + k * 9)), vabs(sx - col - F(.5f)));
          a += thin * smooth(F(0.f), F(.22f), f) * (F(1.f) - smooth(F(.22f), F(.25f), f)) * sel(id > F(.4f), F(.34f + k * .1f), F(0.f));
        }
        a = vmin(a, .8f);
      });
    }
  }

  /** The brown river along the foot of the set, flowing to the right; `front` paints its near edge over the bank. */
  static void river(const Brush& b, float t, const Weather& w, bool gold, bool front = false) {
    if (!front) return;
    b.fill(-80, 3150, 1160, 3950, [&](F x, F y, V3& c, F& a) {
      F top = F(3222.f) + vsin(x * F(.008f) + F(1.f)) * F(16.f) + noise2(x * F(.02f), F(6.f), 210) * F(18.f), down = y - top;
      F p = vsqrt(vmax(down, 0.f) + F(20.f)), run = x - F(t * 300);
      F wave = noise2(run * F(.009f) + p * F(.2f), p * F(1.7f), 211) * F(.6f) + noise2(run * F(.024f), p * F(3.6f), 212) * F(.4f);
      F t0 = wave + bristle(run, y, 213) * F(.2f);
      c = mix(wide(w.water) * F(.6f), wide(w.water) * F(1.2f), smooth(F(.32f), F(.5f), t0));
      c = mix(c, wide(w.waterLit), smooth(F(.6f), F(.72f), t0) * F(gold ? .9f : .6f));
      c = mix(c, wide(w.waterLit) * F(1.2f), vexp(vabs(down - F(5.f)) * F(-1 / 4.f)) * F(.6f));
      a = smooth(F(-1.5f), F(1.5f), down);
    });
  }

  /** Water on the leaves and the root, and the gold it carries. In the rain the gold is washed away; after the dust it comes to stay. */
  void water(const Brush& b, float t, bool gold) const {
    if (!gold)
      for (size_t i = 0; i < way.on.size(); ++i) {
        const Curve& c = way.on[i];
        ribbon(b, c, [](F u) { return F(13.f) + u * F(9.f); }, 24, t, 900, hex(0x9fc0b8), hex(0xf2fffa), .8f, .0f, 220 + int(i));
      }
    // In gold the way ends where the root goes into the ground, which stays lit there.
    const float sink = way.all.length - 1330;
    if (gold) for (int i = 0; i < 9; ++i) { P2 p = way.all.place(sink * (.72f + .032f * i)); b.light(p.x, p.y + 10, 70, hex(0xff9a24), .30f + .1f * std::sin(t * 4 + i)); }
    for (int i = 0; i < 170; ++i) {
      float speed = 620 + 420 * rnd(i, 230), s = std::fmod(rnd(i, 231) * way.all.length + t * speed, way.all.length);
      float fade = 1;
      if (gold) { s = std::fmod(s, sink); fade = 1 - ease(sink * .86f, sink, s); }
      P2 dir, p = way.all.place(s, &dir);
      float off = (rnd(i, 232) - .5f) * (gold ? 74 : 34) * (p.y > 3200 ? 5 : 1), z = 3.4f + 4 * rnd(i, 233);
      p = p + P2{-dir.y, dir.x} * off;
      if (p.y > 3200) p.y += std::abs(off) * .5f + 20;
      float blink = .7f + .3f * std::sin(t * 9 + i);
      b.light(p.x, p.y, z * 4.2f, hex(0xffa62a), .75f * blink * fade);
      b.dab(p.x, p.y, z * 1.5f, z * .8f, std::atan2(dir.y, dir.x), hex(0xffe9a0), fade);
    }
  }
};
