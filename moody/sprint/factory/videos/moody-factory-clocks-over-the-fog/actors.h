/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Who and what acts: the walker, the shaggy dog, the clocks in the sky, and the phone in its glove; soft shapes under several lights. */
#pragma once
#include "paint.h"

/** The colors of the four clocks: amber, rose, mint, and pale blue. */
inline const P3 CLOCK[4] = {hex(0xffb035), hex(0xff5a86), hex(0x4fe0a0), hex(0x6cb4ff)};
inline const P3 LAMP = {1.0f, .78f, .46f}, WINDOW = {1.0f, .36f, .06f};
/** The faces of the clocks, paler than their light. */
inline const P3 FACE[4] = {{1.0f, .80f, .38f}, {1.0f, .62f, .68f}, {.62f, 1.0f, .82f}, {.70f, .86f, 1.0f}};
constexpr float PI = 3.14159265f;

/** What falls on a figure: the night from above, the walker's lamp, and a ring in the moment it passes. */
struct Light {
  P3 night{.16f, .21f, .32f};
  P2 lamp{0, 0}; float reach = 1; P3 warm = LAMP; float lampPower = 0;
  P2 from{0, -1}; P3 ring{0, 0, 0};
  float fog = 0; P3 air{.12f, .16f, .23f};
};

inline F oval(F x, F y, float cx, float cy, float a, float b) {
  F u = (x - F(cx)) * F(1 / a), v = (y - F(cy)) * F(1 / b), k = vsqrt(u * u + v * v), g = vsqrt(sq(u * F(1 / a)) + sq(v * F(1 / b)));
  return k * (k - F(1.f)) / vmax(g, 1e-4f);
}
/** A limb from `a` to `b` whose half width runs from `ra` to `rb`. */
inline F limb(F x, F y, P2 a, P2 b, float ra, float rb) {
  float ex = b.x - a.x, ey = b.y - a.y, l2 = std::max(ex * ex + ey * ey, 1e-8f);
  F dx = x - F(a.x), dy = y - F(a.y), h = sat((dx * F(ex) + dy * F(ey)) * F(1 / l2));
  return vsqrt(sq(dx - h * F(ex)) + sq(dy - h * F(ey))) - mix(F(ra), F(rb), h);
}
inline F slab(F x, F y, float cx, float cy, float a, float b, float r) {
  F u = vabs(x - F(cx)) - F(a - r), v = vabs(y - F(cy)) - F(b - r);
  return vsqrt(sq(vmax(u, 0.f)) + sq(vmax(v, 0.f))) + vmin(vmax(u, v), 0.f) - F(r);
}

/** One figure: its place, its size, its turn, and the light on it. Local units, y down, the feet at 0. */
struct Figure {
  const Brush& b;
  P2 at; float size, turn = 0, flip = 1;
  const Light& light;
  /** How far apart the slope of the surface is felt; wide for fur, so that locks roughen the outline and not the form. */
  float feel = .0025f;
  /** Which way the shadow of a part is shifted on what lies behind it. */
  P2 cast{.004f, .010f};
  P2 out(P2 p) const { float c = std::cos(turn), s = std::sin(turn), x = p.x * flip; return {at.x + (x * c - p.y * s) * size, at.y + (x * s + p.y * c) * size}; }

  /**
   * A soft body inside `shape(x, y)` in local units. The distance to its edge is taken as the height of a cushion `round` deep,
   * its slope as the way the surface faces. `paint(x, y, color, gloss)` may change the color; `shade` darkens what lies behind.
   * Where `melt(x, y)` goes to 0 the part loses its edge, its rim, and its shadow, and so grows out of what is behind it.
   */
  template <class S, class T, class U> void body(P2 lo, P2 hi, const S& shape, P3 color, float round, float shade, const T& paint, const U& melt) const {
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f, pad = shade > 0 ? .05f : .01f;
    for (int i = 0; i < 4; ++i) {
      P2 q = out({i & 1 ? hi.x + pad : lo.x - pad, i & 2 ? hi.y + pad : lo.y - pad});
      x0 = std::min(x0, q.x); x1 = std::max(x1, q.x); y0 = std::min(y0, q.y); y1 = std::max(y1, q.y);
    }
    if (!b.sees(x0, y0, x1, y1)) return;
    const float c = std::cos(turn), s = std::sin(turn), inv = 1 / size, e = b.k * inv, n = std::max(e, feel);
    auto in = [&](F x, F y, F& u, F& v) { F dx = (x - F(at.x)) * F(inv), dy = (y - F(at.y)) * F(inv); u = (dx * F(c) + dy * F(s)) * F(flip); v = dy * F(c) - dx * F(s); };
    if (shade > 0) b.within(x0, y0, x1, y1, [&](F x, F y, V3& col, F& a) {
      F u, v; in(x, y, u, v);
      a = (F(1.f) - smooth(F(-.01f), F(.034f), shape(u - F(cast.x), v - F(cast.y)))) * F(shade) * melt(u, v);
      col = V3(F(.004f), F(.006f), F(.012f));
    });
    b.fill(x0, y0, x1, y1, [&](F x, F y, V3& col, F& a) {
      F u, v; in(x, y, u, v);
      F d = shape(u, v);
      F whole = melt(u, v); a = (F(1.f) - smooth(F(-e * .75f), F(e * .75f), d)) * whole;
      if (!_mm512_cmp_ps_mask(a.v, _mm512_set1_ps(.001f), _CMP_GT_OQ)) { a = F(0.f); col = V3(0.f); return; }
      F gx = (shape(u + F(n), v) - shape(u - F(n), v)) * F(.5f / n), gy = (shape(u, v + F(n)) - shape(u, v - F(n))) * F(.5f / n);
      F edge = smooth(F(-round), F(0.f), d) * whole;
      F nx = clampf(gx, -1.2f, 1.2f) * edge, ny = clampf(gy, -1.2f, 1.2f) * edge, nz = vsqrt(F(1.f) - vmin(nx * nx + ny * ny, .96f));
      V3 base = wide(color); F gloss(0.f);
      paint(u, v, base, gloss);
      // The lamp hangs a little in front of the figure, so that what faces us catches some of it as well.
      F lx = F(light.lamp.x) - x, ly = F(light.lamp.y) - y, away = vsqrt(lx * lx + ly * ly), q = F(1.f) / vmax(away, 1.f);
      F worldX = (nx * F(flip * c) - ny * F(s)), worldY = nx * F(flip * s) + ny * F(c);
      F lit = vmax(worldX * lx * q + worldY * ly * q + nz * F(.42f), 0.f) * vexp(-away * F(1 / light.reach)) * F(light.lampPower);
      F ring = vmax(worldX * F(light.from.x) + worldY * F(light.from.y) + F(.35f), 0.f) * (F(.35f) + edge);
      F sky = F(.42f) - worldY * F(.48f) + nz * F(.16f);
      F rim = edge * edge * edge * F(.55f) * (F(.6f) - worldY * F(.5f));
      col = base * (wide(light.night) * vmax(sky, .12f) + wide(light.warm) * lit + wide(light.ring) * ring) + wide(light.night) * (rim * F(.35f));
      if (_mm512_cmp_ps_mask(gloss.v, _mm512_setzero_ps(), _CMP_GT_OQ)) col += wide(light.warm) * (pw(sat(lit), 4) * gloss) + wide(light.night) * (gloss * sat(-worldY) * F(.4f));
      // A gloss below 0 marks what shines by itself: a screen.
      col = sel(gloss < F(0.f), base, mix(col, wide(light.air), F(light.fog)));
    });
  }
  template <class S, class T> void body(P2 lo, P2 hi, const S& shape, P3 color, float round, float shade, const T& paint) const { body(lo, hi, shape, color, round, shade, paint, [](F, F) { return F(1.f); }); }
  template <class S> void body(P2 lo, P2 hi, const S& shape, P3 color, float round = .05f, float shade = .5f) const { body(lo, hi, shape, color, round, shade, [](F, F, V3&, F&) {}); }
};
/** What the walker is doing. */
struct Stride { float phase = 0, step = 0, lift = 0, lean = 0, swing = 0, breeze = 0; };

/** Where the lamp hangs, in local units of the walker. */
inline P2 lampAt(const Stride& s) {
  P2 hand{.262f, -.515f + .010f * std::sin(s.phase * 2)};
  return {hand.x + std::sin(s.swing) * .125f, hand.y + std::cos(s.swing) * .125f};
}

/** The walker from behind: hood, coat, pack, stick, and a lamp. About four heads tall. */
inline void walker(const Brush& b, P2 at, float size, const Stride& s, const Light& l, bool lampOn = true) {
  const float bob = .010f * std::abs(std::sin(s.phase)) * s.step, sway = .012f * std::sin(s.phase) * s.step;
  Figure f{b, {at.x + sway * size, at.y - bob * size}, size, s.lean + .02f * std::sin(s.phase) * s.step, 1, l};
  Figure g{b, at, size, 0, 1, l};
  const P3 coat = hex(0x2f6a70), coatDark = hex(0x1c3f47), pack = hex(0x9a6b3c), roll = hex(0xb9b3a6), boot = hex(0x3a2a22), trouser = hex(0x2a2f3d), wool = hex(0xa04452);
  auto weave = [&](F x, F y, V3& c, F&) { c = c * (F(.86f) + noise2(x * F(150.f), y * F(150.f), 31) * F(.3f)); };
  b.begin(at.x - size * .7f, at.y - size * 1.2f, at.x + size * .7f, at.y + size * .1f);
  // Legs: each one lifts in turn, the boot shows its sole to us as it leaves the ground.
  for (int i = 0; i < 2; ++i) {
    float side = i ? 1.f : -1.f, up = std::max(0.f, std::sin(s.phase + (i ? 0 : PI))) * s.step * .055f + (i ? s.lift * .15f : 0), ahead = i ? s.lift * .10f : 0;
    const float ease_ = i ? .030f * (1 - s.step) : 0;  // the right leg rests, the left one carries
    P2 hip{side * .056f, -.36f}, knee{side * (.066f + up * .25f) + ease_ * 1.3f + ahead * .9f, -.20f - up * .55f}, foot{side * (.062f + up * .1f) + ease_ * 1.6f + ahead, -.035f - up};
    g.body({-.2f, -.45f}, {.2f, .02f}, [&](F x, F y) { return smin(limb(x, y, hip, knee, .060f, .046f), limb(x, y, knee, foot, .046f, .040f), F(.02f)); }, trouser, .05f, .5f, weave);
    g.body({-.2f, -.2f}, {.2f, .03f}, [&](F x, F y) { return smin(slab(x, y, foot.x, foot.y - .012f, .043f, .045f, .02f), slab(x, y, foot.x + side * .006f, foot.y + .022f, .050f, .018f, .012f), F(.012f)); }, boot, .03f, .3f,
           [&](F, F y, V3& c, F& gl) { M sole = y > F(foot.y + .022f); c = sel(sole, V3(F(.012f)), c); gl = F(.12f); });
  }
  // The stick, and the arm that holds it.
  P2 grip{-.215f, -.455f - .02f * std::sin(s.phase) * s.step};
  g.body({-.36f, -.62f}, {-.1f, .02f}, [&](F x, F y) { return limb(x, y, {grip.x + .012f, grip.y - .13f}, {grip.x - .03f, -.005f}, .0085f, .006f); }, hex(0x8b6a45), .008f, .3f);
  f.body({-.3f, -.80f}, {-.03f, -.38f}, [&](F x, F y) { return smin(limb(x, y, {-.105f, -.715f}, {-.185f, -.575f}, .058f, .046f), limb(x, y, {-.185f, -.575f}, grip, .046f, .036f), F(.02f)); }, coat, .05f, .5f, weave);
  g.body({-.3f, -.55f}, {-.12f, -.36f}, [&](F x, F y) { return smin(oval(x, y, grip.x, grip.y, .033f, .030f), limb(x, y, {grip.x + .01f, grip.y - .01f}, {grip.x + .03f, grip.y + .012f}, .013f, .011f), F(.01f)); }, wool, .03f, .2f, weave);
  // The coat: it hangs from the shoulders, flares, and its hem trails in the wind.
  const float w = s.breeze;
  f.body({-.3f, -.80f}, {.32f, -.18f}, [&](F x, F y) {
    F h = sat((y + F(.755f)) * F(1 / .50f)), drift = h * h * F(.035f * w) + vsin(y * F(16.f) + F(s.phase)) * h * F(.006f);
    F half = F(.112f) + h * F(.072f) + smooth(F(0.f), F(.16f), h) * F(.022f);
    F hem = F(-.245f) + vsin(x * F(24.f) + F(s.phase * .7f + w * 2)) * F(.010f) - x * F(.05f);
    return smax(smax(vabs(x - drift) - half, F(-.775f) - y + vabs(x) * F(.35f), F(.05f)), y - hem, F(.018f));
  }, coat, .085f, .55f, [&](F x, F y, V3& c, F& g_) {
    F h = sat((y + F(.72f)) * F(2.2f)), fold = vsin(x * F(46.f) + noise2(x * F(9.f), y * F(4.f), 32) * F(7.f) - y * F(5.f));
    c = mix(c, wide(coatDark), smooth(F(.1f), F(.95f), fold) * h * F(.8f)) * (F(1.f) + smooth(F(.3f), F(1.f), -fold) * h * F(.28f));
    M seam = vabs(x - F(.004f)) < F(.0035f); c = sel(seam & (y > F(-.44f)), c * F(.35f), c);
    weave(x, y, c, g_);
  });
  // The pack: canvas, a flap, two buckles, and a roll on top.
  f.body({-.17f, -.74f}, {.17f, -.36f}, [&](F x, F y) { return slab(x, y, .0f, -.545f, .118f + 0.f, .142f, .045f) + vsin(y * F(14.f)) * F(.003f); }, pack, .075f, .75f, [&](F x, F y, V3& c, F& g_) {
    F flap = y + F(.535f) + x * x * F(1.6f);
    c = c * (F(1.f) - vexp(-sq((flap) * F(85.f))) * F(.7f)) * mix(F(.72f), F(1.08f), smooth(F(.01f), F(-.01f), flap));
    for (float bx : {-.058f, .058f}) {
      F strap = F(1.f) - smooth(F(.009f), F(.011f), vabs(x - F(bx))); M on = y < F(-.455f);
      c = mix(c, V3(F(.045f), F(.026f), F(.016f)), sel(on, strap, F(0.f)));
      F buckle = vmax(vabs(x - F(bx)) - F(.0135f), vabs(y + F(.500f)) - F(.011f)); c = sel(buckle < F(0.f), V3(F(.75f), F(.62f), F(.36f)), c); g_ = sel(buckle < F(0.f), F(1.f), g_);
    }
    F pocket = vabs(slab(x, y, 0, -.435f, .075f, .030f, .012f)); c = c * (F(1.f) - F(.45f) * vexp(-pocket * F(330.f)));
    weave(x, y, c, g_);
  });
  f.body({-.19f, -.78f}, {.19f, -.62f}, [&](F x, F y) { return slab(x, y, .0f, -.700f, .142f, .040f, .038f); }, roll, .042f, .7f, [&](F x, F y, V3& c, F& g_) {
    for (float bx : {-.062f, .062f}) c = mix(c, V3(F(.06f), F(.03f), F(.018f)), F(1.f) - smooth(F(.007f), F(.0095f), vabs(x - F(bx))));
    c = c * (F(.8f) + F(.3f) * vsin(y * F(260.f) + x * F(9.f)) * F(.3f) + F(.1f)); weave(x, y, c, g_);
  });
  // The scarf's end and the hood, whose tip lags behind.
  f.body({-.2f, -.84f}, {.2f, -.70f}, [&](F x, F y) { return slab(x, y, 0.f, -.762f, .098f, .030f, .028f); }, wool, .03f, .45f, [&](F x, F y, V3& c, F& g_) { c = c * (F(.78f) + F(.35f) * vabs(vsin(x * F(120.f)))); weave(x, y, c, g_); });
  P2 tip{.055f + .03f * w + .02f * std::sin(s.phase - .8f), -.985f};
  f.body({-.2f, -1.03f}, {.24f, -.72f}, [&](F x, F y) { return smin(smin(oval(x, y, 0, -.862f, .106f, .108f), limb(x, y, {.02f, -.925f}, tip, .058f, .014f), F(.05f)), oval(x, y, 0, -.79f, .09f, .036f), F(.04f)); }, coat, .085f, .5f, [&](F x, F y, V3& c, F& g_) {
    F fold = vsin((y + F(.80f)) * F(75.f) - vabs(x) * F(60.f)); c = c * (F(1.f) - smooth(F(.5f), F(1.f), fold) * F(.35f) * smooth(F(-.90f), F(-.80f), y));
    c = sel(vabs(x - F(.012f)) < F(.003f), c * F(.45f), c); weave(x, y, c, g_);
  });
  // The arm with the lamp.
  P2 hand{.262f, -.515f + .010f * std::sin(s.phase * 2)}, hang = lampAt(s);
  f.body({.03f, -.80f}, {.32f, -.42f}, [&](F x, F y) { return smin(limb(x, y, {.108f, -.715f}, {.198f, -.60f}, .058f, .046f), limb(x, y, {.198f, -.60f}, hand, .046f, .036f), F(.02f)); }, coat, .05f, .5f, weave);
  f.body({.2f, -.58f}, {.33f, -.45f}, [&](F x, F y) { return smin(oval(x, y, hand.x, hand.y, .032f, .029f), limb(x, y, {hand.x - .012f, hand.y - .006f}, {hand.x - .03f, hand.y + .014f}, .013f, .010f), F(.01f)); }, wool, .03f, .2f, weave);
  const float a = s.swing;
  Figure lamp{b, f.out(hand), size, -a, 1, l};
  const P3 metal = hex(0x4a4238);
  lamp.body({-.05f, -.01f}, {.05f, .08f}, [&](F x, F y) { return vabs(vsqrt(sq(x) + sq((y - F(.055f)) * F(.85f))) - F(.043f)) - F(.0035f); }, metal, .004f, 0);
  lamp.body({-.06f, .05f}, {.06f, .20f}, [&](F x, F y) { return smin(slab(x, y, 0, .072f, .030f, .014f, .01f), slab(x, y, 0, .176f, .036f, .014f, .008f), F(.004f)); }, metal, .012f, 0);
  P2 c = f.out(hang);
  (void)c;
  P2 mid = lamp.out({0, .125f});
  if (lampOn) {
    lamp.body({-.05f, .08f}, {.05f, .17f}, [&](F x, F y) { return slab(x, y, 0, .124f, .030f + 0.f, .040f, .018f); }, {1, 1, 1}, .01f, 0, [&](F x, F y, V3& col, F&) { F q = vexp(-(sq(x * F(38.f)) + sq((y - F(.13f)) * F(26.f)))); col = V3(F(2.4f), F(1.6f), F(.7f)) + V3(F(9.f), F(7.4f), F(4.6f)) * q; });
    b.light(mid.x, mid.y, size * .10f, LAMP, 1.1f); b.light(mid.x, mid.y, size * .34f, LAMP, .20f);
  }
  for (float x : {-.028f, 0.f, .028f}) lamp.body({x - .01f, .07f}, {x + .01f, .18f}, [&](F u, F v) { return limb(u, v, {x, .08f}, {x, .17f}, .0022f, .0022f); }, metal, .002f, 0);
}

/** What the dog is doing; `look` is 1 to its front, 0 at us, -1 over its back. */
struct Dog { float phase = 0, trot = 0, look = 1, tilt = 0, lag = 0, tail = 0, wag = 0, back = 0, mouth = 0, shake = 0, wet = 0, blink = 0; };

/** One paw: where it is in local units, how high it is lifted, and how far the leg swings. */
struct Paw { P2 at; float up, reach; };
inline Paw pawOf(const Dog& s, bool front, bool near) {
  float ph = s.phase + (front == near ? 0 : PI), reach = std::sin(ph) * .115f * s.trot, up = std::max(0.f, std::cos(ph)) * .075f * s.trot;
  return {{(front ? .205f + .035f * s.back : -.235f) + reach + (near ? 0 : .045f), -.020f - up}, up, reach};
}

/** A shaggy dog from the side, facing right; about as tall at the shoulder as half its size. */
inline void dog(const Brush& b, P2 at, float size, const Dog& s, const Light& l, float flip = 1) {
  const float wob = std::sin(s.shake) * (s.shake != 0 ? 1.f : 0.f);
  const float bounce = std::abs(std::sin(s.phase)) * .022f * s.trot;
  Figure g{b, at, size, 0, flip, l, .03f};
  Figure f{b, {at.x - s.back * .10f * size * flip, at.y + (s.back * .02f - bounce) * size}, size, (-s.back * .12f + wob * .035f) * flip, flip, l, .03f};
  const P3 cream = hex(0xd8c7a6), brown = hex(0x6e5140), dark = hex(0x3b2c28);
  const float damp = 1 - .30f * s.wet;
  b.begin(at.x - size, at.y - size * 1.2f, at.x + size, at.y + size * .1f);
  // Fur: locks that hang down and back; they roughen the edge as well as the color.
  auto lock = [&](F x, F y, float seed) { return noise2(x * F(38.f) + y * F(16.f) + noise2(x * F(9.f), y * F(9.f), 40) * F(5.f) + F(seed), y * F(9.f) - x * F(4.f), 41) * F(.5f) + noise2(x * F(105.f) + y * F(38.f), y * F(19.f) + F(seed), 42) * F(.5f); };
  auto coat = [&](F x, F y, V3& c, F& gl) {
    F k = lock(x, y, 3);
    c = c * (F(.60f) + k * F(.72f)) * F(damp); gl = smooth(F(.62f), F(.85f), k) * F(.25f + .6f * s.wet);
  };
  // Legs in two pairs that swing across each other; the far pair is darker. A near leg has no top of its own: the shoulder and the
  // thigh fade into the coat, and the hair of the flank hangs over them in locks.
  Figure limbs = g; limbs.cast = {-.020f, .004f};
  auto leg = [&](bool front, bool near) {
    const Paw paw = pawOf(s, front, near); const P2 foot = paw.at; const float up = paw.up, reach = paw.reach;
    P2 top = front ? P2{.200f, -.385f} : P2{-.215f, -.385f};
    if (s.back > 0) top = top + P2{-.10f * s.back, .02f * s.back};
    // The elbow sits under the chest and points back, the wrist folds forward; the stifle points forward, the heel back.
    P2 knee = front ? P2{top.x - .034f + reach * .30f, -.258f - up * .35f} : P2{top.x + .050f + reach * .35f, -.245f - up * .40f};
    P2 bend = front ? P2{lerp(knee.x, foot.x, .62f) + .014f + up * .60f, lerp(knee.y, foot.y, .62f) - up * .20f} : P2{lerp(knee.x, foot.x, .62f) - .060f - up * .45f, lerp(knee.y, foot.y, .55f) - up * .30f};
    P3 c = near ? cream : lerp(cream, dark, .62f);
    auto shape = [&](F x, F y) {
      F d = smin(limb(x, y, top, knee, front ? .080f : .102f, front ? .050f : .068f), limb(x, y, knee, bend, front ? .046f : .058f, front ? .029f : .030f), F(.025f));
      d = smin(d, limb(x, y, bend, foot, front ? .029f : .030f, .025f), F(.015f));
      F hair = lock(x, y, near ? 7.f : 19.f) - F(.55f), low = smooth(F(-.26f), F(-.05f), y);
      d = d + hair * mix(F(.040f), F(.017f), low);
      return smin(d, oval(x, y, foot.x + .020f, foot.y - .003f, .045f, .027f) + hair * F(.010f), F(.018f));
    };
    auto toes = [&](F x, F y, V3& col, F& gl) {
      coat(x, y, col, gl);
      for (float q : {.028f, .046f}) col = col * (F(1.f) - F(.55f) * (F(1.f) - smooth(F(.0015f), F(.0045f), limb(x, y, {foot.x + q, foot.y + .004f}, {foot.x + q + .005f, foot.y + .024f}, .001f, .001f))));
    };
    if (near) limbs.body({-.5f, -.52f}, {.5f, .03f}, shape, c, .05f, .42f, toes, [&](F x, F y) { return smooth(F(-.350f), F(-.262f), y + (lock(x, y, 0) - F(.5f)) * F(.085f)); });
    else limbs.body({-.5f, -.52f}, {.5f, .03f}, shape, c, .05f, 0, toes);
  };
  leg(false, false); leg(true, false);
  // The tail: a plume whose tip follows late.
  {
    P2 p[4]; p[0] = {-.33f, -.47f};
    float a = -2.45f + .35f * s.tail;
    for (int i = 1; i < 4; ++i) { a += .42f + std::sin(s.wag - i * .75f) * .30f - .15f * s.tail; p[i] = p[i - 1] + P2{std::cos(a), std::sin(a)} * .105f; }
    if (s.back > .3f) { p[1] = {-.42f, -.38f}; p[2] = {-.45f, -.28f}; p[3] = {-.41f, -.19f}; }
    f.body({-.75f, -.85f}, {-.2f, -.1f}, [&](F x, F y) {
      F d = smin(limb(x, y, p[0], p[1], .045f, .062f), smin(limb(x, y, p[1], p[2], .062f, .060f), limb(x, y, p[2], p[3], .060f, .014f), F(.03f)), F(.03f));
      return d + (lock(x, y, 11) - F(.5f)) * F(.060f);
    }, cream, .05f, .3f, coat);
  }
  // The body in one coat, brown over the back.
  f.body({-.45f, -.68f}, {.42f, -.12f}, [&](F x, F y) {
    F d = smin(oval(x, y, .175f, -.415f, .175f, .165f), oval(x, y, -.205f, -.420f, .165f, .150f), F(.10f));
    d = smin(d, slab(x, y, 0, -.415f, .20f, .125f, .09f), F(.05f));
    d = smin(d, limb(x, y, {.22f, -.48f}, {.335f, -.640f}, .115f, .090f), F(.05f));
    F under = smooth(F(-.42f), F(-.24f), y);
    return d + (lock(x, y, 0) - F(.48f)) * (F(.030f) + under * F(.085f)) - under * F(.012f);
  }, cream, .10f, .45f, [&](F x, F y, V3& c, F& gl) {
    F patch = smooth(F(-.38f), F(-.49f), y + (noise2(x * F(9.f), y * F(9.f), 43) - F(.5f)) * F(.16f)) * smooth(F(.27f), F(.12f), x);
    c = mix(c, wide(brown), patch); coat(x, y, c, gl);
  });
  leg(false, true); leg(true, true);

  // The head is a ball that turns: every feature has an angle on it, and goes round with it.
  const float yaw = s.look * PI * .5f * .94f + wob * .75f, sy = std::sin(yaw), cy = std::cos(yaw);
  Figure h{b, f.out({.355f, -.700f}), size, (s.tilt * -.55f * (s.look > 0 ? 1.f : -1.f) + wob * .5f) * flip, flip, l, .022f};
  auto place = [&](float angle, float r, float y, float& z) { float a = yaw + angle; z = std::cos(a) * r; return P2{std::sin(a) * r, y}; };
  auto ear = [&](float side) {
    float z; P2 root = place(side * 1.45f, .098f, -.070f, z);
    float fly = s.lag * .16f + wob * .12f * side, out = std::clamp((root.x - .02f * sy) / .03f, -1.f, 1.f);
    P2 mid = root + P2{out * (.030f + .018f * std::abs(std::cos(yaw)) + std::abs(s.lag) * .02f) - fly * .5f, .055f - std::abs(fly) * .25f}, end = root + P2{out * (.022f + .022f * std::abs(std::cos(yaw))) - fly, .150f - std::abs(fly) * .55f - .05f * s.back};
    h.body({-.42f, -.25f}, {.42f, .24f}, [&](F x, F y) { return smin(limb(x, y, root, mid, .036f, .048f), limb(x, y, mid, end, .048f, .022f), F(.02f)) + (lock(x, y, 23 + side) - F(.5f)) * F(.030f); }, z > 0 ? brown : lerp(brown, dark, .5f), .04f, z > -.02f ? .5f : 0.f, coat);
    return z;
  };
  bool first = std::cos(yaw + 1.45f) < 0, second = std::cos(yaw - 1.45f) < 0;
  if (first) ear(1);
  if (second) ear(-1);
  // A skull, and a muzzle that sticks out of it toward where the dog looks: below the eyes when it faces us, in front of them from the side.
  const float side_ = std::abs(sy); const bool faces = cy > -.05f;
  const P2 root{sy * .055f, .024f}, end{sy * .176f, lerp(.056f, .042f, side_)}, nose{sy * .222f, lerp(.030f, .014f, side_)};
  auto tuft = [&](F x, F y) { return lock(x, y, 31) - F(.5f); };
  h.body({-.32f, -.25f}, {.32f, .26f}, [&](F x, F y) {
    F d = smin(oval(x, y, -sy * .008f, -.018f, .114f, .108f), oval(x, y, sy * .012f, .045f, .085f, .068f), F(.05f));
    return d + tuft(x, y) * (F(.022f) + smooth(F(.02f), F(.12f), y) * F(.035f));
  }, cream, .08f, .55f, [&](F x, F y, V3& c, F& gl) {
    // Brown over the crown and round each eye; a pale blaze runs down to the muzzle.
    F blaze = smooth(F(.018f), F(.050f), vabs(x - F(sy * .118f)) + (noise2(x * F(24.f), y * F(24.f), 45) - F(.5f)) * F(.02f));
    F cap = smooth(F(.012f), F(-.050f), y + (noise2(x * F(20.f), y * F(20.f), 44) - F(.5f)) * F(.05f)) * blaze;
    c = mix(c, wide(brown), cap * F(.85f)); coat(x, y, c, gl);
  });
  if (faces) {
    for (float side : {-1.f, 1.f}) {
      float z; P2 e = place(side * lerp(.54f, .74f, side_), .108f, -.028f, z);
      // Past a third of a turn the bridge of the muzzle hides the far eye with its brow.
      const float thin = ease(.030f, .058f, z), open = 1 - s.blink;
      if (thin < .15f) continue;
      h.body({e.x - .05f, e.y - .05f}, {e.x + .05f, e.y + .05f}, [&](F x, F y) { return oval(x, y, e.x, e.y, .0185f * thin, .0205f * std::max(open, .12f)); }, hex(0x120c0a), .012f, .45f);
      if (open > .5f) h.body({e.x - .03f, e.y - .03f}, {e.x + .03f, e.y + .03f}, [&](F x, F y) { return oval(x, y, e.x + .006f * thin, e.y - .007f, .0060f * thin, .0060f); }, {1, 1, 1}, .003f, 0, [](F, F, V3& c, F&) { c = V3(F(5.f), F(5.2f), F(5.8f)); });
      h.body({e.x - .06f, e.y - .07f}, {e.x + .06f, e.y + .01f}, [&](F x, F y) { return limb(x, y, {e.x - side * .020f * thin, e.y - .035f}, {e.x + side * .026f * thin, e.y - .023f}, .010f * thin, .008f * thin) + tuft(x, y) * F(.018f); }, cream, .02f, .2f, coat);
    }
    P2 along = end - root + P2{0, .034f}; along = along * (1 / len(along));
    h.body({-.32f, -.12f}, {.32f, .22f}, [&](F x, F y) {
      F d = limb(x, y, root, end, .066f, .053f);
      d = smin(d, limb(x, y, {end.x * .78f, .070f}, {end.x * .84f, .112f + s.mouth * .03f}, .048f, .030f), F(.03f));  // the beard, short
      return d + tuft(x, y) * (F(.014f) + smooth(F(.05f), F(.11f), y) * F(.036f));
    }, lerp(cream, P3{1, 1, 1}, .10f), .055f, .50f, [&](F x, F y, V3& c, F& gl) {
      coat(x, y, c, gl);
      // The mouth, from under the nose back to its corners, half hidden by hair.
      F line(1.f); const P2 lip{sy * .208f, lerp(.078f, .066f, side_)};
      for (float side : {-1.f, 1.f}) { float z; P2 corner = place(side * .46f, .126f, lerp(.072f, .058f, side_), z); if (z > -.01f) line = vmin(line, limb(x, y, lip, corner, .0022f, .0010f)); }
      line = vmin(line, limb(x, y, nose, lip, .0016f, .0016f));
      c = c * (F(1.f) - F(.80f) * (F(1.f) - smooth(F(0.f), F(.006f), line + tuft(x, y) * F(.006f))));
    }, [&](F x, F y) { return smooth(F(-.012f), F(.050f), (x - F(root.x)) * F(along.x) + (y - F(root.y)) * F(along.y) + tuft(x, y) * F(.04f)); });
    if (s.mouth > .05f) h.body({-.3f, 0.f}, {.3f, .2f}, [&](F x, F y) { return oval(x, y, end.x * .95f, .088f, .030f + .012f * cy, .012f + .030f * s.mouth); }, hex(0x7a2230), .02f, .3f);
    h.body({-.32f, -.06f}, {.32f, .09f}, [&](F x, F y) { return smin(oval(x, y, nose.x, nose.y, lerp(.031f, .026f, side_), .023f), oval(x, y, nose.x, nose.y + .013f, .014f, .018f), F(.01f)); }, hex(0x17110f), .02f, .4f, [&](F x, F y, V3& c, F& gl) { gl = F(1.f); c = mix(c, V3(F(.9f), F(1.f), F(1.2f)), vexp(-(sq((x - F(nose.x + .004f)) * F(110.f)) + sq((y - F(nose.y - .012f)) * F(190.f)))) * F(.8f)); });
  }
  if (!first) ear(1);
  if (!second) ear(-1);
}

/** A clock that flies: a round lit face with ticks and two hands, a rim, an antenna, and two wings of dark glass. */
inline void clockSat(const Brush& b, P2 at, float R, int which, float hour, float t, float tilt = -.22f, float power = 1) {
  const P3 c = CLOCK[which];
  b.begin(at.x - 3 * R, at.y - 3 * R, at.x + 3 * R, at.y + 3 * R);
  Light l; l.night = lerp(P3{.2f, .25f, .36f}, c, .55f) * 1.5f; l.lamp = at; l.reach = R * 2.6f; l.warm = c; l.lampPower = 1.7f * power;
  b.light(at.x, at.y, R * 3.3f, c, .15f * power); b.light(at.x, at.y, R * 1.65f, c, .42f * power);
  Figure f{b, at, R, tilt + .03f * std::sin(t * .9f + at.x), 1, l};
  for (float side : {-1.f, 1.f}) {
    f.body({side > 0 ? .9f : -1.5f, -.1f}, {side > 0 ? 1.5f : -.9f, .1f}, [&](F x, F y) { return limb(x, y, {side * .95f, 0}, {side * 1.4f, 0}, .06f, .045f); }, hex(0x9a8a78), .05f, 0);
    f.body({side > 0 ? 1.25f : -2.6f, -.5f}, {side > 0 ? 2.6f : -1.25f, .5f}, [&](F x, F y) { return slab(x, y + x * F(.02f), side * 1.93f, 0, .60f, .42f, .05f); }, hex(0x23365c), .06f, 0, [&](F x, F y, V3& col, F& gl) {
      F u = fract((x - F(side * 1.93f)) * F(1 / .30f)), v = fract((y + x * F(.02f)) * F(1 / .28f) + F(.5f));
      F line = vmin(vmin(u, F(1.f) - u), vmin(v, F(1.f) - v)), sheen = smooth(F(.35f), F(.8f), noise2(x * F(2.3f) + y * F(1.7f) + F(t * .15f), F(3.f), 51));
      col = mix(wide(hex(0xb49a70)), mix(wide(hex(0x16264a)), wide(hex(0x4c78b8)), sheen), smooth(F(.03f), F(.10f), line)); gl = F(.25f);
    });
  }
  f.body({-.2f, -1.75f}, {.2f, -.9f}, [&](F x, F y) { return smin(limb(x, y, {0, -.95f}, {.05f, -1.42f}, .035f, .025f), oval(x, y, .055f, -1.48f, .085f, .085f), F(.02f)); }, hex(0xb59d80), .05f, 0);
  f.body({-1.2f, -1.2f}, {1.2f, 1.2f}, [&](F x, F y) { return vsqrt(x * x + y * y) - F(1.08f); }, hex(0xb08a5c), .16f, 0, [&](F, F, V3&, F& gl) { gl = F(.6f); });
  const float mh = hour * 2 * PI, hh = hour * 2 * PI / 12 + 5.1f;
  f.body({-1.f, -1.f}, {1.f, 1.f}, [&](F x, F y) { return vsqrt(x * x + y * y) - F(.93f); }, {1, 1, 1}, .05f, 0, [&](F x, F y, V3& col, F&) {
    F r = vsqrt(x * x + y * y), a = vatan2(y, x) * F(12 / (2 * PI));
    F stain = fbm2(x * F(2.6f) + F(at.x), y * F(2.6f), 52);
    V3 face = mix(wide(FACE[which]) * F(1.7f), wide(lerp(c, FACE[which], .25f)) * F(1.15f), smooth(F(.1f), F(.95f), r)) * (F(.72f) + stain * F(.55f));
    F near = vabs(a - vfloor(a + F(.5f))) * r * F(2 * PI / 12), tick = (F(1.f) - smooth(F(.022f), F(.034f), near)) * smooth(F(.70f), F(.72f), r) * (F(1.f) - smooth(F(.84f), F(.86f), r));
    F quarter = vabs(a * F(1 / 3.f) - vfloor(a * F(1 / 3.f) + F(.5f))) * r * F(2 * PI / 4), big = (F(1.f) - smooth(F(.040f), F(.052f), quarter)) * smooth(F(.62f), F(.64f), r) * (F(1.f) - smooth(F(.84f), F(.86f), r));
    F hands = vmin(limb(x, y, {-.12f * std::sin(mh), .12f * std::cos(mh)}, {.72f * std::sin(mh), -.72f * std::cos(mh)}, .050f, .022f), limb(x, y, {0, 0}, {.46f * std::sin(hh), -.46f * std::cos(hh)}, .066f, .040f));
    hands = vmin(hands, r - F(.095f));
    F ink = vmax(vmax(tick, big), F(1.f) - smooth(F(-.012f), F(.012f), hands));
    col = mix(face, wide(c) * F(.035f), ink * F(.96f)) * F(power) ;
  });
}
