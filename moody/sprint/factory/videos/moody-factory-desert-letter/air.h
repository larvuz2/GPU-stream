/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The way over: the coast of West Africa from the air, the ocean at night under the edge of the Earth, and the cloud that takes the dust in. */
#pragma once
#include "paint.h"

const P3 TAN = hex(0xd99a58), GOLD = hex(0xffdf96);

/** The coast, looking south: land on the left, sea on the right, night coming up on the far side. `x` is how far we have flown. */
inline void coast(const Brush& frame, float t, float x0) {
  Brush b = frame.view(540 + x0, 960, 1);
  static const Pal land(0x6b2a34, 0xa04a34, 0xcf7438, 0xeea04e, 0xffd590), sea(0x0c1838, 0x12365c, 0x1c6480, 0x3f9d9c, 0xbfe3c4);
  auto shore = [](F y) { return F(600.f) + vsin(y * F(.0030f) - F(1.2f)) * F(210.f) + (noise2(y * F(.0065f), F(3.f), 400) - F(.5f)) * F(110.f) + vsin(y * F(.0087f)) * F(34.f) + (noise2(y * F(.021f), F(7.f), 404) - F(.5f)) * F(20.f); };
  b.all([&](F x, F y, V3& c, F& a) {
    F off = x - shore(y), night = smooth(F(500.f), F(2300.f), x + y * F(.12f));
    F field = fbm2(x * F(.0035f) + F(4.f), y * F(.0035f), 406), dunes = vsin((x * F(.045f) + y * F(.075f)) + field * F(16.f));
    F t0 = F(.55f) + (field - F(.5f)) * F(.9f) + dunes * F(.11f) * smooth(F(-60.f), F(-260.f), off) + bristle(x + y * F(.5f), y, 408) * F(.24f) + smooth(F(-46.f), F(0.f), off) * F(.24f);
    V3 ground = ramp(land, t0, .3f);
    // Low acacia scrub where the land is greener, near the water.
    F scrub = smooth(F(.54f), F(.62f), fbm2(x * F(.021f) + y * F(.012f), y * F(.021f) - x * F(.012f), 409)) * smooth(F(-330.f), F(-90.f), off) * (F(1.f) - smooth(F(-60.f), F(-30.f), off));
    ground = mix(ground, wide(hex(0x5d4a2c)), scrub * F(.8f));
    F shallow = vexp(vmax(off, 0.f) * F(-1 / 170.f)), wave = noise2(x * F(.05f) + y * F(.02f) - F(t * 1.6f), y * F(.016f) - x * F(.006f), 410);
    V3 water = ramp(sea, F(.14f) + shallow * F(.66f) + (wave - F(.5f)) * F(.24f) + (fbm2(x * F(.004f), y * F(.004f), 413) - F(.5f)) * F(.3f) + bristle(x + y * F(.4f), (y - x * F(.4f)) * F(.6f), 411) * F(.10f), .36f);
    F surf = vexp(sq((off - F(12.f) - vsin(F(t * 1.6f) + y * F(.02f)) * F(6.f)) * F(1 / 6.f)) * F(-1.f)) + vexp(sq((off - F(44.f) - vsin(F(t * 1.3f) + y * F(.013f)) * F(9.f)) * F(1 / 5.f)) * F(-1.f)) * F(.5f);
    water = mix(water, wide(hex(0xfff3dc)), sat(surf * smooth(F(.25f), F(.6f), noise2(y * F(.03f), F(t * .5f), 412))));
    c = mix(ground, water, smooth(F(-1.5f), F(1.5f), off));
    c = mix(c, c * wide(hex(0x5a6cc0)) * F(.55f), night);
    a = F(1.f);
  });
  std::vector<P2> k{{-500, 1240}, {-120, 1130}, {260, 960}, {620, 860}, {1000, 900}, {1400, 820}, {1800, 700}, {2300, 640}};
  for (P2& p : k) p.y += 16 * std::sin(t * 1.4f + p.x * .004f);
  std::vector<P2> under = k;
  for (P2& p : under) { p.x += 70; p.y += 190; }
  Curve c(k, 60), dark(under, 60);
  auto half = [](F u) { return F(150.f) + vsin(u * F(9.f)) * F(34.f); };
  ribbon(b, dark, half, 190, t, 700, hex(0x1a0f28), hex(0x1a0f28), .38f, 0, 420);
  ribbon(b, c, half, 190, t, 760, TAN, GOLD, .95f, .12f, 424);
  ribbon(b, c, [](F u) { return F(60.f) + u * F(20.f); }, 90, t + 3, 980, hex(0xe0a050), hex(0xfff0c0), .5f, .7f, 428);
  for (int i = 0; i < 160; ++i) {
    float s = std::fmod(rnd(i, 430) * c.length + t * (700 + 500 * rnd(i, 431)), c.length), o = (rnd(i, 432) + rnd(i, 433) - 1) * 210;
    P2 p = c.place(s); p.y += o + 14 * std::sin(t * 3 + i);
    b.light(p.x, p.y, 9, hex(0xffb040), .55f); b.dab(p.x, p.y, 3.2f, 2.4f, 0, hex(0xffedb8), .95f);
  }
}

/** The ocean at night, looking south over it: Africa's dunes on the left, the forest on the right, and the ribbon between them. */
inline void ocean(const Brush& frame, float t, float down) {
  Brush b = frame.view(540 + 26 * std::sin(t * .5f), 960 + down, 1.03f);
  const float R = 2300, top = 760;
  auto limb = [&](F x) { return F(top) + (x - F(540.f)) * (x - F(540.f)) * F(1 / (2 * R)); };
  const float shipX = 690 - (t - 12) * 26, shipY = 1236 + 5 * std::sin(t * 2.4f);
  static const Pal ink(0x050a1e, 0x0a1734, 0x12284e, 0x25476e, 0x6f8ba0);
  b.fill(-300, -300, 1400, 1100, [&](F x, F y, V3& c, F& a) {
    F up = limb(x) - y, g = up * F(1 / 900.f);
    c = ramp(Pal(0x16244e, 0x101a42, 0x0b1233, 0x080d28, 0x050820), g + bristle(x, y, 440) * F(.2f), .4f);
    F cell = F(1 / 34.f), sx = x * cell, sy = y * cell, id = hash3(_mm512_cvtps_epi32(vfloor(sx).v), _mm512_cvtps_epi32(vfloor(sy).v), _mm512_set1_epi32(441));
    F fx = fract(sx) - F(.15f) - fract(id * F(37.f)) * F(.7f), fy = fract(sy) - F(.15f) - fract(id * F(91.f)) * F(.7f);
    c += wide(hex(0xe6ecff)) * (vexp((fx * fx + fy * fy) * F(-260.f)) * sel(id > F(.62f), F(.55f) + F(.45f) * vsin(id * F(990.f) + F(t * 4)), F(0.f)) * smooth(F(60.f), F(200.f), up));
    // The milky band, and the airglow: green over a thread of orange.
    F band = (x * F(.5f) + y - F(300.f)) * F(1 / 130.f);
    c += wide(hex(0x5a6ab0)) * (vexp(band * band * F(-1.f)) * F(.22f) * (F(.4f) + fbm2(x * F(.01f), y * F(.01f), 442)));
    F wob = vsin(x * F(.006f) + F(t * .5f)) * F(2.5f);
    c += wide(hex(0x6be08a)) * (vexp(sq((up - F(44.f) + wob) * F(1 / 9.f)) * F(-1.f)) * F(.55f) + vexp(vabs(up - F(40.f)) * F(-1 / 38.f)) * F(.17f));
    c += wide(hex(0xffa860)) * (vexp(vmax(up, 0.f) * F(-1 / 12.f)) * F(.45f));
    a = F(1.f);
  });
  // The ribbon over the edge of the Earth, from one shore to the other.
  std::vector<P2> k{{-90, 760}, {40, 690}, {190, 570}, {400, 478}, {640, 470}, {850, 560}, {1000, 676}, {1130, 776}};
  for (P2& p : k) p.y += 12 * std::sin(t * 1.5f + p.x * .006f);
  Curve c(k, 40);
  // The strands that sag out of it on "Some falls in" are painted as a thin, streaked curtain down to the water.
  const float fall = ease(13.35f, 14.3f, t);
  b.fill(-300, 700, 1400, 2300, [&](F x, F y, V3& c0, F& a) {
    F off = y - limb(x), p = vsqrt(vmax(off, 0.f) + F(3.f));
    F swell = noise2((x - F(540.f)) / (F(34.f) + off * F(.20f)) + F(t * .35f), p * F(1.55f) - F(t * .6f), 444) * F(.62f) + noise2((x - F(560.f)) / (F(14.f) + off * F(.08f)) - F(t * .5f), p * F(3.3f) + F(t * .5f), 445) * F(.38f);
    F tone = F(.05f) + swell * F(.72f) + bristle(x, y, 446) * F(.12f) - smooth(F(200.f), F(1100.f), off) * F(.16f) + vexp(off * F(-1 / 40.f)) * F(.25f);
    c0 = ramp(ink, tone, .3f);
    // The ribbon's own light on the water, and the lamp's.
    F lane = vexp(sq((x - F(430.f)) * F(1 / 330.f)) * F(-1.f)) * vexp(off * F(-1 / 330.f)), glint = smooth(F(.55f), F(.7f), swell);
    c0 += wide(hex(0xd89048)) * (lane * (glint * F(.75f) + F(.06f)));
    F sx = (x - F(shipX)) * F(1 / 34.f), sy = y - F(shipY + 24);
    c0 += wide(hex(0xffb85a)) * (vexp(sx * sx * F(-1.f)) * smooth(F(0.f), F(12.f), sy) * vexp(vmax(sy, 0.f) * F(-1 / 95.f)) * (glint * F(1.6f) + F(.12f)));
    a = smooth(F(-1.f), F(1.f), off);
  });
  // The two shores: dunes on the left, crowns on the right.
  b.fill(-300, 600, 340, 900, [&](F x, F y, V3& c0, F& a) {
    F f = fract((x - (y - F(740.f)) * F(.8f)) * F(1 / 118.f) + F(.3f)), h = (smooth(F(0.f), F(.65f), f) - smooth(F(.65f), F(1.f), f)) * F(38.f) * smooth(F(330.f), F(150.f), x) + smooth(F(300.f), F(20.f), x) * F(52.f);
    F top0 = limb(x) - h + F(4.f);
    c0 = mix(wide(hex(0xc8683a)), wide(hex(0x3a1c38)), sat(smooth(F(.6f), F(.7f), f) + (y - top0) * F(.02f)));
    a = smooth(F(-1.f), F(1.f), y - top0) * (F(1.f) - smooth(F(-4.f), F(2.f), y - limb(x) - F(12.f) + smooth(F(180.f), F(320.f), x) * F(26.f)));
  });
  for (int i = 0; i < 90; ++i) {
    float x = 770 + rnd(i, 450) * 400, rise = clamp01((x - 760) / 220), y = 760 + (x - 540) * (x - 540) / (2 * R) - 4 - 58 * rise * (1 - float(i) / 90), z = 12 + 17 * rnd(i, 452) * (.4f + .6f * rise);
    b.dab(x, y + 6, z * 1.2f, z, 0, lerp(hex(0x061a1c), hex(0x0f3a34), rnd(i, 453)), 1);
    for (int j = 0; j < 9; ++j) { float q = rnd(i * 9 + j, 455) * 6.28f, e = rnd(i * 9 + j, 456); b.dab(x + std::cos(q) * z * e * 1.1f - z * .1f, y + std::sin(q) * z * e * .7f, z * .26f, z * .15f, q * .4f, lerp(hex(0x14463c), hex(0x4a8a5c), rnd(i * 9 + j, 457) * (std::sin(q) < 0 ? 1.f : .4f)), .9f); }
  }
  auto half = [](F u) { return F(20.f) + vsin(u * F(3.1416f)) * F(62.f) + vsin(u * F(11.f)) * F(9.f); };
  ribbon(b, c, half, 100, t, 420, TAN, GOLD, .92f, .1f, 454);
  ribbon(b, c, [](F u) { return F(24.f) + vsin(u * F(3.1416f)) * F(120.f); }, 170, t + 2, 300, hex(0x8a5a3a), hex(0xd09a60), .3f, .5f, 458);
  if (fall > 0)
    b.fill(60, 430, 980, 1500, [&](F x, F y, V3& c0, F& a) {
      F sway = x + vsin(y * F(.007f) + F(t * 1.2f)) * F(18.f), s1 = noise2(sway * F(.02f), y * F(.0016f) - F(t * .55f), 460), s2 = noise2(sway * F(.06f), y * F(.004f) - F(t * .9f), 461);
      F front = F(lerp(420, 1350, fall)) + (noise2(sway * F(.03f), F(3.f), 462) - F(.5f)) * F(260.f);
      a = smooth(F(.42f), F(.78f), s1 * F(.6f) + s2 * F(.4f)) * smooth(F(460.f), F(560.f), y) * (F(1.f) - smooth(front - F(260.f), front, y)) * vexp(sq((x - F(470.f)) * F(1 / 260.f)) * F(-1.f)) * F(.30f);
      c0 = mix(wide(TAN), wide(GOLD), smooth(F(.5f), F(.8f), s2));
    }, .55f);
  // Grains that fall like snow; where one meets the water there is a small ring of light.
  for (int i = 0; i < 420; ++i) {
    float born = 13.25f + rnd(i, 470) * 1.5f, x = 210 + (rnd(i, 471) + rnd(i, 472)) * 290, land = 960 + rnd(i, 473) * 640, near = .6f + (land - 900) / 520, speed = 330 + 330 * near, y = 470 + (t - born) * speed;
    if (t < born) continue;
    float px = x + 20 * std::sin(t * 2 + i) * near, after = (y - land) / speed;
    if (after < 0) { b.dab(px, y, 2.1f * near, 2.4f * near, 0, hex(0xffe2a0), .95f); b.light(px, y, 7 * near, hex(0xffa840), .4f); }
    else if (after < .5f) b.dab(px, land, (4 + after * 60) * near, (1.4f + after * 13) * near, 0, hex(0xffc878), .4f * (1 - after * 2), .8f);
  }
  // One small ship: a dark hull, two warm windows, and a lamp on the mast.
  b.light(shipX - 12, shipY - 68, 100, hex(0xff9a38), .42f);
  Brush s = b; float roll = .035f * std::sin(t * 2.1f);
  s.fill(shipX - 90, shipY - 110, shipX + 90, shipY + 40, [&](F x, F y, V3& c0, F& a) {
    F dx = x - F(shipX), dy = y - F(shipY), u = dx + dy * F(roll), v = dy - dx * F(roll);
    F hull = vmax(vmax(F(-2.f) - v + smooth(F(20.f), F(62.f), vabs(u)) * F(-9.f), v - F(23.f)), vabs(u) - (F(63.f) - vmax(v, 0.f) * F(.75f)));
    F house = vmax(vabs(u - F(20.f)) - F(19.f), vmax(F(-27.f) - v, v)), bridge = vmax(vabs(u - F(22.f)) - F(11.f), vmax(F(-41.f) - v, v)), mast = vmax(vabs(u + F(12.f)) - F(1.5f), vmax(F(-66.f) - v, v)), crane = vmax(vabs(v + F(30.f) + (u + F(12.f)) * F(.6f)) - F(1.2f), vmax(vabs(u + F(30.f)) - F(18.f), F(-99.f)));
    F body = vmin(vmin(hull, house), vmin(vmin(bridge, mast), crane));
    c0 = mix(wide(hex(0x03060f)), wide(hex(0x4a2a3a)), smooth(F(12.f), F(18.f), v));
    c0 = mix(c0, wide(hex(0x2c3a5a)), smooth(F(2.5f), F(.5f), vabs(body)) * F(.7f));
    F win = vmax(vabs(vabs(u - F(20.f)) - F(8.f)) - F(3.2f), vabs(v + F(15.f)) - F(4.f));
    c0 = mix(c0, wide(hex(0xffc866)) * F(1.3f), smooth(F(.8f), F(-.8f), win));
    a = F(1.f) - smooth(F(-.9f), F(.9f), body);
  });
  P2 lamp{shipX - 12 + 66 * roll, shipY - 68};
  b.light(lamp.x, lamp.y, 26, hex(0xffc870), .9f); b.dab(lamp.x, lamp.y, 5, 5, 0, hex(0xfff6d8), 1);
}

/** The rain cloud over the forest at first light: the ribbon goes in, and every drop that comes out has gold in it. */
inline void cloud(const Brush& frame, float t, float down) {
  Brush b = frame.view(540, 960 + down, 1);
  b.all([&](F x, F y, V3& c, F& a) {
    F g = (y - F(down * .55f)) * F(1 / 1920.f) + bristle(x, y, 480) * F(.12f) - x * F(.00016f);
    c = ramp(Pal(0x143048, 0x1a4654, 0x2f7068, 0x6fa87c, 0xecd08a), g, .45f);
    F d = vsqrt(sq(x - F(1010.f)) + sq(y - F(1560.f + down * .5f)));
    c += wide(hex(0xffc860)) * (vexp(d * F(-1 / 420.f)) * F(.5f));
    a = F(1.f);
  });
  auto puffs = [&](int from, int to) {
    for (int i = from; i < to; ++i) {
      float row = float(i) / 74, a = rnd(i, 481) * 6.28f, spread = std::sqrt(rnd(i, 482));
      float r = lerp(215, 105, row) * (.7f + .55f * rnd(i, 483)), x = (i < 50 ? 720 : 860) + std::cos(a) * spread * (i < 50 ? 500 : 330) + 16 * std::sin(t * .8f + i), y = 600 + std::sin(a) * spread * 280 + row * 150 + 9 * std::sin(t * 1.1f + i * 2);
      static const Pal gray(0x1c3a44, 0x2f5a60, 0x5b8580, 0xa9bd9c, 0xffeab8);
      b.fill(x - r * 1.2f, y - r * 1.2f, x + r * 1.2f, y + r * 1.2f, [&](F px, F py, V3& c, F& al) {
        F u = (px - F(x)) * F(1 / r), v = (py - F(y)) * F(1 / r), w = (fbm2(px * F(.015f) + F(i * 3.f), py * F(.015f) - F(t * .1f), 484) - F(.5f)) * F(1.1f) + (fbm2(px * F(.05f), py * F(.05f) + F(i * 1.f), 488) - F(.5f)) * F(.3f);
        F q = u * u + v * v + w * F(.9f), z = vsqrt(vmax(F(1.f) - q, 0.f));
        F tone = F(.50f) + (px - F(640.f)) * F(.00030f) - (py - F(640.f)) * F(.00085f) + u * F(.13f) - v * F(.30f) - z * F(.02f) + w * F(.22f) + bristle(px, py, 486) * F(.10f);
        c = ramp(gray, tone, .34f); al = F(1.f) - smooth(F(.86f), F(1.0f), q);
      });
    }
  };
  puffs(0, 50);
  std::vector<P2> k{{-300, 330}, {-60, 400}, {170, 540}, {400, 640}, {600, 590}, {780, 650}, {740, 790}, {560, 780}};
  for (P2& p : k) p.y += 14 * std::sin(t * 1.7f + p.x * .008f);
  Curve c(k, 30);
  ribbon(b, c, [](F u) { return F(118.f) - u * F(104.f); }, 140, t, 620, TAN, GOLD, .97f, .15f, 490, .38f);
  ribbon(b, c, [](F u) { return F(42.f) - u * F(38.f); }, 60, t, 900, hex(0xffb050), hex(0xfff0c0), .6f, .8f, 494, .38f);
  b.light(600, 620, 150, hex(0xffa840), .42f + .06f * std::sin(t * 6)); b.light(690, 700, 240, hex(0xff9a34), .22f);
  puffs(50, 74);
  for (int i = 0; i < 26; ++i) { float a = rnd(i, 496) * 6.28f; b.light(620 + std::cos(a) * 330 * rnd(i, 497), 800 + std::sin(a) * 150, 60 + 40 * rnd(i, 498), hex(0xffa838), .10f + .10f * std::sin(t * 5 + i * 2)); }
  // Drops: each a small clear bag of water that hangs from a streak, with one spark in it.
  for (int i = 0; i < 90; ++i) {
    float near = i < 60 ? .35f + .45f * rnd(i, 500) : 1 + 1.2f * rnd(i, 500), born = 14.75f + rnd(i, 501) * 1.1f, x = 270 + rnd(i, 502) * 740, age = t - born;
    if (age < 0) continue;
    float y = 930 + 90 * rnd(i, 503) + 260 * near * age + 1150 * near * age * age, l = (24 + 60 * std::min(age, .6f)) * near, w = 13 * near;
    b.fill(x - w * 1.6f, y - l * 2.2f, x + w * 1.6f, y + w * 1.6f, [&](F px, F py, V3& c0, F& a) {
      F dx = (px - F(x)) * F(1 / w), dy = py - F(y), taper = sat((dy + F(l * 2)) * F(1 / (l * 2)));
      F d = sel(dy > F(0.f), vsqrt(dx * dx + sq(dy * F(1 / w))), vabs(dx) / vmax(taper * taper, .02f));
      a = (F(1.f) - smooth(F(.88f), F(1.04f), d)) * (F(.30f) + smooth(F(.4f), F(1.f), d) * F(.5f)) * smooth(F(-l * 2), F(-l * .6f), dy + F(.01f));
      c0 = mix(wide(hex(0xcfeee0)), wide(hex(0x4f9a98)), smooth(F(.1f), F(.8f), dx)); c0 = mix(c0, wide(hex(0xffffff)), vexp((sq(dx + F(.4f)) + sq(dy * F(1 / w) + F(.3f))) * F(-22.f)));
    });
    b.light(x, y, w * 2.1f, hex(0xff961a), .7f); b.dab(x, y, w * .46f, w * .42f, 0, hex(0xfff2b8), 1);
  }
}
