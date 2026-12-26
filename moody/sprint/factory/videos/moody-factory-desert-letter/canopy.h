/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The answer: a new leaf that uncurls as large as the frame, the whole forest at sunrise, and one red parrot. */
#pragma once
#include "forest.h"

/** A young leaf, still rolled along both edges, that opens toward us; `open` 0 to 1. The light comes through it from behind. */
inline void uncurl(const Brush& b, float t, float open) {
  static const Pal face(0x0b4a30, 0x1a7a42, 0x46ab48, 0xa5d452, 0xfff0a0), back(0x3c7a3c, 0x6fa84c, 0xa8cf68, 0xdcea94, 0xfffbd0);
  const float size = lerp(.55f, 1.32f, open), base = lerp(1500, 2020, open), tall = 1780 * size, lean = .10f * (1 - open) + .024f * std::sin(t * 3.4f);
  const float cl = std::cos(lean), sl = std::sin(lean);
  // The stalk it grows on, up out of the roots.
  Curve stalk({{540 - .02f * tall * sl, base - 30}, {548, base + 120}, {590, base + 300}, {640, base + 520}}, 20);
  stroke(b, stalk, 13 + 16 * open, 26 + 16 * open, hex(0x2f7a36), hex(0xb9da72));
  b.all([&](F x, F y, V3& c, F& a) {
    F dx = x - F(540.f), dy = F(base) - y, u = (dy * F(cl) + dx * F(sl)) * F(1 / tall), v = (dx * F(cl) - dy * F(sl)) * F(1 / tall);
    v += vsin(u * F(3.0f)) * F(.05f * (1 - open)) - F(.02f) * vsin(u * F(5.f));
    F av = vabs(v), side = sel(v > F(0.f), F(1.f), F(-1.f)), e = sat(F(1.f) - u);
    F full = vsqrt(sat(u * F(1.2f))) * vsqrt(e * vsqrt(e)) * F(.62f);
    full += (noise2(u * F(11.f), side + F(3.f), 520) - F(.5f)) * F(.02f);
    // It opens from the base to the tip, the right half a little after the left.
    F o = smooth(F(0.f), F(1.f), F(open * 1.65f) - u * F(.55f) - sel(v > F(0.f), F(.10f), F(0.f)));
    F reach = full * (F(.10f) + F(.90f) * o), roll = (F(1.f) - o) * full * F(.24f) + F(.004f);
    F px(1.2f * b.k / tall);
    F run = u - av * F(.62f), vq = fract(run * F(15.f)), rib = vmin(vq, F(1.f) - vq) * F(1 / 15.f);
    F mid = F(1.f) - smooth(F(.007f), F(.013f), av + u * F(.007f)), line = F(1.f) - smooth(F(.0011f), F(.0034f) + px, rib);
    F net = fbm2(u * F(14.f), v * F(16.f), 521), puff = vsin(vq * F(3.1416f));
    F sun = vexp((sq(x - F(660.f)) + sq(y - F(640.f))) * F(-1 / (620.f * 620.f)));
    F tone = F(.36f) + puff * F(.15f) + side * F(-.05f) + sun * F(.36f) + (net - F(.5f)) * F(.34f) + bristle(av * F(1000.f), run * F(620.f), 522) * F(.22f) - smooth(reach - roll * F(2.2f) - F(.03f), reach, av) * F(.2f) - vexp(av * F(-26.f)) * F(.08f);
    tone += vmax(line * F(.16f), mid * F(.4f));
    c = ramp(face, tone, .3f) + wide(hex(0xffd860)) * (sun * F(.14f));
    F leaf = (F(1.f) - smooth(reach - px, reach + px, av)) * sel((u > F(0.f)) & (u < F(1.f)), F(1.f), F(0.f));
    a = leaf;
    // The rolled edge: a tube whose outside is the pale underside of the leaf.
    F q = (av - reach) / vmax(roll, .001f), tube = (F(1.f) - smooth(F(.96f), F(1.03f), vabs(q))) * sel((u > F(.0f)) & (u < F(.9985f)), F(1.f), F(0.f)) * smooth(F(.0045f), F(.008f), roll);
    F turn = F(.62f) - q * side * F(.3f) - vabs(q) * vabs(q) * F(.28f) + bristle(u * F(900.f), q * F(24.f), 523) * F(.22f) + sun * F(.12f);
    F spiral = (F(1.f) - smooth(F(.03f), F(.09f), vabs(vabs(q + F(.2f)) - F(.42f)))) * F(.12f);
    c = mix(c, ramp(back, turn - spiral, .3f), tube);
    a = vmax(a, tube);
  });
  // Drops that sit on the open face with a spark of gold in them.
  for (int i = 0; i < 34; ++i) {
    float u = .16f + .66f * rnd(i, 530), v = (rnd(i, 531) - .5f) * .98f * std::sqrt(u * 1.2f) * std::pow(1 - u, .75f), on = ease(.45f, .8f, open * 1.5f - u * .5f - std::abs(v));
    if (on <= 0) continue;
    float slide = .02f * t * rnd(i, 532), x = 540 + v * tall, y = base - (u - slide) * tall, r = (10 + 17 * rnd(i, 533)) * on * size;
    b.dab(x + r * .2f, y + r * .5f, r * 1.05f, r * .95f, 0, hex(0x0c4a2c), .5f);
    b.dab(x, y, r, r * .92f, 0, hex(0xc8f0a0), .55f); b.light(x + r * .2f, y + r * .2f, r * .9f, hex(0xffb030), .8f);
    b.dab(x - r * .36f, y - r * .36f, r * .24f, r * .18f, -.6f, hex(0xffffff), .95f);
  }
}

/** A scarlet macaw flying to the right, wings at `beat` (-1 down to 1 up), `s` about its body's length. */
inline void parrot(const Brush& b, float x, float y, float s, float beat, float tilt) {
  const float ca = std::cos(tilt), sa = std::sin(tilt);
  auto at = [&](float u, float v) { return P2{x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s}; };
  const P3 red = hex(0xe3202b), deep = hex(0x8c0f24), hot = hex(0xff5a3a), yellow = hex(0xffc62e), blue = hex(0x1f63c4), navy = hex(0x12306e);
  auto wing = [&](float lag, bool far) {
    float k = beat * .95f + lag, lift = -.95f * k, fold = .25f * (1 - std::abs(k));
    // Nine long feathers fan from the wrist, red at the shoulder, yellow, then blue.
    P2 shoulder = at(.12f, -.06f), wrist = at(.20f + fold * .3f, -.06f + lift * .48f);
    for (int i = 0; i < 11; ++i) {
      float q = i / 10.f, spread = lerp(.15f, -.75f, q);
      P2 from = lerp(shoulder, wrist, .15f + .85f * (1 - q * .9f)), tip = at(.12f + spread - .1f, -.06f + lift * lerp(1.18f, .38f, q) + .10f * (1 - std::abs(k)) + q * .10f);
      Curve f({from, lerp(from, tip, .5f) + (at(.05f, 0) - at(0, 0)), tip}, s * .08f);
      stroke(b, f, s * .055f, s * .030f, far ? navy : lerp(navy, blue, .5f), far ? navy : blue);
      Curve m({from, lerp(from, tip, .36f) + (at(.04f, 0) - at(0, 0)), lerp(from, tip, .66f)}, s * .08f);
      stroke(b, m, s * .058f, s * .036f, far ? lerp(yellow, deep, .5f) : lerp(yellow, red, .3f), yellow);
      Curve r({from, lerp(from, tip, .25f) + (at(.02f, 0) - at(0, 0)), lerp(from, tip, .44f)}, s * .08f);
      stroke(b, r, s * .062f, s * .042f, deep, far ? deep : red);
    }
    Curve arm({shoulder, lerp(shoulder, wrist, .55f) + (at(.03f, 0) - at(0, 0)), wrist}, s * .06f);
    stroke(b, arm, s * .085f, s * .045f, deep, far ? deep : hot);
  };
  wing(.12f, true);
  for (int i = 0; i < 5; ++i) {
    float d = (i - 2) * .035f;
    Curve tail({at(-.34f, .02f), at(-.75f, .05f + d), at(-1.25f - .1f * (2 - std::abs(i - 2)), .10f + d * 2.2f + .03f * beat)}, s * .1f);
    stroke(b, tail, s * .05f, s * .014f, i == 2 ? deep : navy, i % 2 ? blue : red);
  }
  Curve body({at(-.42f, .03f), at(-.15f, .05f), at(.16f, .0f), at(.40f, -.08f)}, s * .06f);
  b.fill(body.x0 - s * .3f, body.y0 - s * .3f, body.x1 + s * .3f, body.y1 + s * .3f, [&](F px, F py, V3& c, F& a) {
    F d, l, side;
    body.near(px, py, d, l, side);
    F u = l * F(1 / body.length), w = F(s) * (F(.05f) + vsin(sat(u * F(.92f) + F(.06f)) * F(3.1416f)) * F(.13f) + smooth(F(.7f), F(1.f), u) * F(.07f));
    F v = d * side / w;
    c = mix(mix(wide(hot), wide(red), smooth(F(-.6f), F(-.2f), v)), wide(deep), smooth(F(.2f), F(.6f), v + bristle(l * F(200 / s), d * F(200 / s), 540) * F(.5f)));
    a = F(1.f) - smooth(w - F(b.k), w + F(b.k), d);
  });
  P2 face = at(.45f, -.07f), eye = at(.45f, -.115f);
  b.dab(face.x, face.y, s * .085f, s * .07f, tilt, hex(0xfff2e2), 1);
  Curve beak({at(.51f, -.11f), at(.60f, -.08f), at(.615f, .0f), at(.585f, .045f)}, s * .03f);
  stroke(b, beak, s * .05f, s * .006f, hex(0x6a5a4a), hex(0xfff4da));
  b.dab(at(.535f, -.005f).x, at(.535f, -.005f).y, s * .035f, s * .028f, tilt, hex(0x1c1416), 1);
  b.dab(eye.x, eye.y, s * .022f, s * .022f, 0, hex(0x1a1210), 1); b.dab(eye.x - s * .007f, eye.y - s * .008f, s * .008f, s * .008f, 0, hex(0xffffff), 1);
  wing(0, false);
}

struct Canopy {
  std::vector<Sheet> rows;
  static constexpr int N = 5;
  static float line(int k) { constexpr float y[N] = {735, 815, 960, 1210, 1580}; return y[k]; }

  explicit Canopy(float scale) {
    for (int k = 0; k < N; ++k) rows.emplace_back(1400, 1920, k < 2 ? scale : scale * .8f);
    for (int k = 0; k < N; ++k) bands(rows[k], [&](const Brush& b) { row(b, k); });
  }

  /** One row of crowns: each crown a heap of balls, each ball a hundred touches of the brush lit from the upper right. */
  static void row(const Brush& b, int k) {
    constexpr float size[N] = {24, 44, 84, 150, 255}, haze[N] = {.66f, .46f, .27f, .10f, 0};
    const P3 air = hex(0xffe3a0);
    static const Pal greens[6] = {Pal(0x07352c, 0x0f5c40, 0x2a8a4c, 0x7cba50, 0xf6e27a), Pal(0x0a2f36, 0x125450, 0x2b8168, 0x74b27a, 0xf2dc88), Pal(0x203a14, 0x44681c, 0x7f9c2c, 0xbfc848, 0xffe884),
                                 Pal(0x062a24, 0x0b4a38, 0x176a48, 0x4a9a50, 0xe0d068), Pal(0x2a3a12, 0x5c6a1c, 0xa0942e, 0xdcbc48, 0xffeaa0), Pal(0x0a3c22, 0x1a6e34, 0x4aa43c, 0xa4cf4c, 0xfff08c)};
    float r = size[k], y0 = line(k);
    int crowns = int(1500 / (r * .95f)) + 2;
    b.fill(-20, y0 + r * .3f, 1420, 1930, [&](F x, F y, V3& c, F& a) { c = wide(lerp(hex(0x062a24), air, haze[k])); a = smooth(F(0.f), F(r), y - F(y0 + r * .3f) + noise2(x * F(1.5f / r), F(1.f), 560) * F(r * .5f)); });
    for (int line = 0; line < 3; ++line)
      for (int i = 0; i < crowns; ++i) {
        int id = k * 1000 + line * 200 + i;
        float cx = (i + (rnd(id, 561) - .5f) * .8f + line * .37f) * r * .95f - 30, cr = r * (.62f + .62f * rnd(id, 562)), cy = y0 + line * r * .75f + (rnd(id, 563) - .5f) * r * .55f;
        if (!b.sees(cx - cr * 1.6f, cy - cr * 1.6f, cx + cr * 1.6f, cy + cr * 1.8f)) continue;
        Pal p = greens[int(rnd(id, 564) * 5.99f)].toward(air, haze[k]);
        int balls = 7 + int(rnd(id, 565) * 6), dabs = std::min(150, int(26 + r * .8f));
        for (int j = 0; j < balls; ++j) {
          int e = id * 17 + j;
          float q = float(j) / balls, a = rnd(e, 566) * 6.28f, bx = cx + std::cos(a) * cr * .72f * (1 - q * .4f), by = cy - cr * .12f + std::sin(a) * cr * .34f + q * cr * .22f, br = cr * (.34f + .22f * rnd(e, 567));
          b.dab(bx, by + br * .2f, br, br * .84f, 0, lerp(p.c[0], p.c[1], .4f), 1);
          for (int n = 0; n < dabs; ++n) {
            int g = e * 151 + n;
            float an = rnd(g, 568) * 6.28f, rr = std::sqrt(rnd(g, 569)) * 1.02f, ux = std::cos(an) * rr, uy = std::sin(an) * rr;
            float tone = .40f + ux * .26f - uy * .46f + (rnd(g, 570) - .5f) * .34f - q * .02f + (by < cy ? .06f : -.05f);
            float f = clamp01(tone) * 3.999f; int c = int(f); c = f - c > .5f ? c + 1 : c;
            float z = br * (.12f + .09f * rnd(g, 571));
            b.dab(bx + ux * br, by + uy * br * .86f, std::max(1.f, z * 1.3f), std::max(.8f, z * .62f), an * .5f + ux * .8f, p.c[c], 1);
          }
        }
        // Now and then a bare crown in bloom; a palm that stands over the rest.
        if (k > 1 && rnd(id, 572) > .86f)
          for (int n = 0; n < 11; ++n) { float an = -3.3f + n * .35f; P2 o{cx, cy - cr * .75f}; leaf(b, o, o + P2{std::cos(an) * cr * .8f, std::sin(an) * cr * .5f + cr * .2f}, .09f, n < 6 ? -.5f : .5f, p, -.10f, g0(n), 3); }
      }
  }
  static int g0(int n) { return n * 7 + 3; }

  /** A few birds far off against the sunrise. */
  static void egrets(const Brush& b, float t) {
    for (int i = 0; i < 9; ++i) {
      float x = 250 + (t - 18) * 92 - std::abs(i - 4) * 44 + 20 * rnd(i, 600), y = 540 + (i - 4) * 16 + 12 * std::sin(t * 1.2f + i), s = 21 + 5 * rnd(i, 601), k = std::sin(t * 11 + i * 1.1f);
      for (int side = -1; side <= 1; side += 2) { Curve w({{x, y}, {x + side * s * .6f, y - s * (.35f + .5f * k)}, {x + side * s * 1.35f, y - s * .75f * k}}, 5); stroke(b, w, 3.4f, .8f, hex(0x4a7a66), hex(0x6a9a7c)); }
      b.dab(x + 2, y + 1, s * .5f, 3.4f, -.1f, hex(0x4a7a66), 1);
    }
  }

  /** The forest breathing at sunrise, `go` 0 to 1 how far we have glided over it. */
  void show(const Brush& frame, float t, float go) const {
    Brush b = frame.view(540, 960, 1);
    b.all([&](F x, F y, V3& c, F& a) {
      F g = y * F(1 / 800.f) + bristle(x, y, 580) * F(.14f);
      c = ramp(Pal(0x5fae9e, 0x9ccfa4, 0xe2dc98, 0xffd070, 0xffb850), g, .45f);
      F cl = smooth(F(.56f), F(.68f), noise2(x * F(.003f) - F(t * .04f), y * F(.024f), 581) * F(.65f) + noise2(x * F(.01f), y * F(.07f), 582) * F(.35f));
      c = mix(c, wide(hex(0xfff0c4)), cl * F(.6f) * smooth(F(60.f), F(200.f), y));
      F dx = x - F(770.f), dy = y - F(600.f), d = vsqrt(dx * dx + dy * dy), an = vatan2(dy, dx);
      F rays = smooth(F(.45f), F(.75f), noise2(an * F(6.f) + F(20.f), F(t * .25f), 583));
      c += wide(hex(0xffc850)) * (vexp(d * F(-1 / 260.f)) * F(.6f) + rays * vexp(d * F(-1 / 520.f)) * F(.22f));
      c = mix(c, wide(hex(0xfffbe0)) * F(1.4f), F(1.f) - smooth(F(76.f), F(80.f), d + bristle(x, y, 584) * F(5.f)));
      a = F(1.f);
    });
    for (int k = 0; k < N; ++k) {
      float zoom = 1 + go * .06f * (k + 1), drift = -go * 34.f * (k + 1);
      if (k == 0) egrets(b, t);
      lay(b, rows[k], -140 + drift, 0, zoom, 540, 650, k * 1.1f, t);
      float base = line(k), tall = 60 + k * 66.f;
      b.fill(-20, base - tall, 1100, base + tall * 4, [&](F x, F y, V3& c, F& a) {
        F n = fbm2(x * F(.0052f / (1 + k * .5f)) - F(t * .16f + k), y * F(.012f / (1 + k * .5f)) + F(t * .10f), 590 + k);
        F mid = (y - F(base + tall * 1.5f)) * F(1 / (tall * 1.25f));
        a = smooth(F(.40f), F(.74f), n) * vexp(mid * mid * F(-1.f)) * F(.86f - k * .15f);
        c = mix(wide(hex(0xffe9b0)), wide(hex(0xd4ecd0)), smooth(F(.5f), F(.8f), n));
      });
    }
  }
};
