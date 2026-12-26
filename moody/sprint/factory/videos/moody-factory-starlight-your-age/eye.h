/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The eye the light lands in: lids, lashes, a wet ball, and an iris of fibers that turns to butter yellow from the pupil
 * outward. The window it all began at is a reflection in the ball: it is mixed into the ball before the lids are laid over
 * it, so that a blink closes over it.
 */
#pragma once
#include "places.h"

constexpr float LANDING = 10.75f;
constexpr P2 PUPIL{540, 845};
constexpr float IRIS = 338;

/** How the lids stand at `x`: `open` 0 is shut and 1 is wide. */
inline F upperLid(F x, float open) { F u = (x - F(565.f)) * F(1 / 700.f), s = F(1.f) - u * u * F(.92f); return mix(F(1040.f) - u * u * F(120.f), F(845.f) - s * F(272.f), F(open)); }
inline F lowerLid(F x, float open) { F u = (x - F(520.f)) * F(1 / 700.f), s = F(1.f) - u * u * F(.95f); return mix(F(1042.f) - u * u * F(120.f), F(845.f) + s * F(296.f), F(open)); }
inline float at1(F v) { alignas(64) float o[16]; _mm512_store_ps(o, v.v); return o[0]; }

inline void eye(const Brush& b, const Sheet& shine, float t, float open) {
  const float wide_ = lerp(.29f, .50f, ease(9.95f, 10.6f, t)) - .13f * ease(10.95f, 11.5f, t) + .008f * std::sin(t * 5), rp = IRIS * wide_, hit = t - LANDING;
  const float seen = settle(11.0f, 11.4f, t);
  const float wave = hit > 0 ? 1.35f * (1 - std::exp(-hit * 3.4f)) : -.5f, warm = clamp01(hit * 3) * (.92f + .08f * std::sin(t * 6));
  const Pal skin(0x140a1c, 0x37192a, 0x6b3535, 0xa35f4c, 0xd79f86), brown(0x1a0909, 0x4a1e10, 0x8b431b, 0xc87a31, 0xf2b765), gold(0x6b3208, 0xd0851a, 0xffc23a, 0xffdc6c, 0xfff5c0);
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F up = upperLid(x, open), low = lowerLid(x, open), dx = x - F(PUPIL.x), dy = y - F(PUPIL.y), r = vsqrt(dx * dx + dy * dy);
    // Skin: the ball bulges under it, the light of the night comes from the upper left.
    F over = up - y, under = y - low, bulge = vexp(-(sq(dx * F(1 / 640.f)) + sq((y - F(860.f)) * F(1 / 760.f))));
    F tone = F(.33f) + bulge * F(.25f) - dx * F(.00022f) - (y - F(840.f)) * F(.00005f) + bristle(x + dy * F(.5f), y - dx * F(.24f), 141) * F(.20f) + (fbm2(x * F(.012f), y * F(.012f), 143) - F(.5f)) * F(.20f);
    F fold = over - F(78.f * open + 30) - sq(dx * F(1 / 520.f)) * F(-26.f);
    tone -= vexp(-sq(fold * F(1 / 11.f))) * F(.40f); tone += vexp(-sq((fold - F(26.f)) * F(1 / 24.f))) * F(.16f) + vexp(-sq((over - F(34.f)) * F(1 / 26.f))) * F(.12f);
    tone -= vexp(-sq((under - F(74.f) - sq(dx * F(1 / 600.f)) * F(-40.f)) * F(1 / 15.f))) * F(.17f); tone += vexp(-sq((under - F(38.f)) * F(1 / 24.f))) * F(.10f);
    tone -= vexp(-vabs(over) * F(1 / 8.f)) * F(.62f);
    // Below the lid: a soft bag, two creases that run with it, and the round of the cheek, which turns from the light.
    F sag = under - sq(dx * F(1 / 600.f)) * F(-16.f), below = smooth(F(-2.f), F(6.f), under);
    F cheek = vexp(-(sq((x - F(430.f)) * F(1 / 520.f)) + sq((y - F(1500.f)) * F(1 / 300.f))));
    tone += below * (cheek * F(.16f) + vexp(-sq((sag - F(112.f)) * F(1 / 52.f))) * F(.10f) - vexp(-sq((sag - F(206.f) + dx * F(.07f)) * F(1 / 44.f))) * F(.17f) - vexp(-sq((sag - F(128.f) - dx * F(.10f)) * F(1 / 10.f))) * smooth(F(420.f), F(60.f), vabs(dx + F(170.f))) * F(.07f)
      + bristle(x + under * F(.25f), under * F(.9f), 157) * F(.14f));
    V3 flesh = ramp(skin, sat(tone), .42f);
    flesh = mix(flesh, wide(hex(0x5a6fb8)), sat((F(560.f) - x) * F(1 / 900.f) + (F(700.f) - y) * F(1 / 2400.f)) * smooth(F(.35f), F(.8f), tone) * F(.34f));
    // The lower half lies in the shadow of the brow: dim, violet, and darker toward the bottom, until the light warms it.
    F deep = below * smooth(F(0.f), F(90.f), under), fall = vexp(-vmax(under - F(120.f), 0.f) * F(1 / 430.f)), hold = F(warm) * vexp(-vmax(under, 0.f) * F(1 / 330.f)) * below;
    V3 night = mix(flesh * F(.80f), wide(hex(0x6a5ab8)) * (flesh.x * F(.9f) + flesh.y * F(1.2f)), F(.40f)); night = night * (F(.30f) + F(.70f) * fall);
    flesh = mix(flesh, night, deep); flesh = flesh * (F(1.f) + hold * F(.9f)) + V3(hold * flesh.x * F(1.5f), hold * flesh.x * F(.62f), F(0.f));
    // The ball.
    F tilt = vsqrt(sq(dx * F(1 / 620.f)) + sq(dy * F(1 / 520.f)));
    V3 white = ramp(Pal(0x2a1d38, 0x574a6e, 0x8f86a8, 0xc3bed4, 0xeeeaf2), sat(F(.86f) - tilt * F(.44f) + bristle(x, y, 145) * F(.12f)), .45f);
    F vein = noise2(x * F(.018f), y * F(.05f), 147); white = mix(white, wide(hex(0xb0586a)), smooth(F(.05f), F(0.f), vabs(vein - F(.5f))) * smooth(F(1.0f), F(1.5f), r * F(1 / IRIS)) * F(.34f));
    F inv = F(1.f) / vmax(r, 1.f), ca = dx * inv, sa = dy * inv;
    F rough = noise(V3(ca * F(9.f), sa * F(9.f), F(3.f))) - F(.5f), hole = F(rp) + rough * F(3.5f), s = sat((r - hole) * F(1.f) / (F(IRIS) - hole));
    // Fibers: three nets of threads that run outward, a collar around the pupil, hollows, and a dark rim.
    auto net = [&](float n, float m, float k) { F bend = noise(V3(ca * F(7.f), sa * F(7.f), s * F(3.f) + F(k))) * F(.9f); return noise(V3(ca * F(n) + bend, sa * F(n) - bend, s * F(m) + F(k * 3))); };
    F f1 = net(17, 1.6f, 1), f2 = net(38, 2.6f, 5), f3 = net(80, 4.f, 9), pits = noise(V3(ca * F(6.f), sa * F(6.f), s * F(5.f) + F(20.f)));
    F thread = sq(F(1.f) - vabs(f2 * F(2.f) - F(1.f))) * F(.5f) + sq(F(1.f) - vabs(f3 * F(2.f) - F(1.f))) * F(.3f);
    F collar = F(.30f) + (f1 - F(.5f)) * F(.16f), ring = vexp(-sq((s - collar) * F(14.f)));
    F it = F(.18f) + thread * F(.62f) + (f1 - F(.5f)) * F(.40f) + ring * F(.30f) - smooth(F(.60f), F(.92f), pits) * smooth(F(.25f), F(.4f), s) * F(.26f) - (dx + dy) * F(.00020f);
    it -= smooth(F(.74f), F(1.f), s) * F(.52f); it -= smooth(F(.10f), F(0.f), s) * F(.32f);
    it += smooth(F(-.2f), F(.9f), (dx * F(.6f) + dy) * F(1 / IRIS)) * F(.16f);
    F lit = smooth(F(wave), F(wave - .42f), s) * F(warm), front = vexp(-sq((s - F(wave - .16f)) * F(6.f))) * F(hit > 0 ? std::exp(-hit * 1.6f) : 0);
    V3 iris = mix(ramp(brown, sat(it), .4f), ramp(gold, sat(it * F(.9f) + F(.24f)), .4f), lit) * (F(1.f) + lit * F(.22f)); iris += wide(hex(0xffe9a0)) * (front * F(.55f));
    iris = mix(wide(hex(0x07040a)), iris, smooth(F(-2.5f), F(2.5f), r - hole));
    // Behind the pupil the light spreads on the back of the eye.
    F glow = vexp(-r * r * F(1 / (rp * rp * .55f))) * F(hit > 0 ? .95f * std::exp(-hit * 2.4f) + .035f : 0); iris += wide(lerp(hex(0xff7a18), hex(0xffc548), hit > 0 ? std::exp(-hit * 3) : 0)) * (glow * smooth(F(3.f), F(-3.f), r - hole));
    V3 ball = mix(iris, white + wide(hex(0xffb840)) * (lit * F(.10f)), smooth(F(IRIS - 8), F(IRIS + 9), r + rough * F(3.5f)));
    ball *= F(1.f) - vexp(-vmax(y - up, 0.f) * F(1 / 60.f)) * F(.72f); ball *= F(1.f) - vexp(-vmax(low - y, 0.f) * F(1 / 22.f)) * F(.45f);
    // The night in its shine, cool and pale at the upper left, and a wet line on the lower lid.
    F gx = x - F(425.f), gy = y - F(700.f) - sq(gx) * F(.0006f), sky = smooth(F(1.05f), F(.45f), vsqrt(sq(gx * F(1 / 128.f)) + sq(gy * F(1 / 88.f))));
    ball = mix(ball, wide(hex(0x4a62b4)) * F(.8f) + wide(hex(0x97a8e6)) * sat(F(.45f) - gy * F(.006f)) * F(.5f), sky * F(.46f * (1 - .85f * seen)));
    if (seen > 0) {
      // The window of the night it left. A round ball gathers what it mirrors toward its edge, so straight bars bow outward
      // there; the fibers and the edge of the pupil show through, and the picture has no border of its own.
      F swell = F(1.f) + r * r * F(.46f / (IRIS * IRIS)), wx = dx * swell + F(166.f), wy = dy * swell + F(146.f), u = wx * F(1 / 112.f), v = (wy - u * F(9.f)) * F(1 / 126.f);
      V3 pane; F skip; sample(shine, F(120.f) + u * F(103.f), F(135.f) + v * F(117.f), pane, skip);
      F edge = sq(u * u) + sq(v * v), fade = smooth(F(1.05f), F(.30f), edge) * (F(.34f) + F(.66f) * smooth(F(-6.f), F(8.f), r - hole)), light = sat((pane.x * F(.6f) + pane.y * F(.4f) - F(.05f)) * F(1.5f)), web = F(.62f) + sat(it) * F(.62f);
      V3 there = mix(ball * F(.17f) + wide(hex(0x4a1c08)) * F(.40f), ball * F(.50f) + wide(hex(0xffe68e)) * (F(.84f) * web), light);
      // The night around the glass is darker than the glass.
      ball = ball * (F(1.f) - V3(F(.26f), F(.42f), F(.60f)) * (smooth(F(5.5f), F(.9f), edge) * smooth(F(.45f), F(1.f), edge) * F(seen) * smooth(F(-6.f), F(8.f), r - hole)));
      ball = mix(ball, there, fade * F(.94f * seen));
    }
    F wet = vexp(-sq((low - y - F(5.f)) * F(1 / 4.5f)));
    ball += mix(wide(hex(0x8d9bd0)), wide(hex(0xffd070)), lit) * (wet * F(.42f) * smooth(F(.2f), F(.6f), noise2(x * F(.02f), F(2.f), 149)));
    F in = smooth(F(-1.6f), F(1.6f), y - up) * smooth(F(-1.6f), F(1.6f), low - y);
    V3 rim = mix(flesh, wide(hex(0xc98078)), smooth(F(16.f), F(4.f), under) * smooth(F(-1.f), F(3.f), under) * F(.55f));
    rim += wide(hex(0xff9c30)) * (vexp(-vmax(vmax(over, under), 0.f) * F(1 / 150.f)) * F(warm * .20f));
    c = mix(rim, ball, in);
  });
  b.dab(676, 968, 21, 9, -.7f, hex(0xc8d2ff), .5f * open, .5f);
  // Lashes ride on the lids.
  for (int i = 0; i < 58; ++i) {
    float u = (i + .9f * rnd(i, 151)) / 58, x = -90 + 1290 * u, y = at1(upperLid(F(x), open)), out = (u - .47f) * 2, l = (118 + 62 * rnd(i, 152)) * lerp(.9f, 1, open), curl = lerp(1.05f, -1, ease(0, 1, open));
    P2 p{x, y - 1}, m = p + P2{out * l * .34f + 7 * (rnd(i, 153) - .5f), curl * l * .42f + 13}, e = p + P2{out * l * .95f + 26 * (rnd(i, 154) - .5f), curl * l * 1.02f};
    stroke(b, Curve({p, m, e}, 24), 4.8f, .6f, hex(0x06030a), hex(0x1c1122));
  }
  for (int i = 0; i < 46; ++i) {
    // The lower ones grow from the rim in small tufts, thin out toward the nose, and curl away from the ball.
    float u = (i + .7f * rnd(i, 161)) / 46, x = -70 + 1230 * u, y = at1(lowerLid(F(x), open)) + 9, out = (u - .47f) * 2, l = (58 + 44 * rnd(i, 162)) * (1 - .35f * u), lean = ((i % 3) - 1) * -7.f + 10 * (rnd(i, 163) - .5f);
    P2 p{x, y}; stroke(b, Curve({p, p + P2{out * l * .22f, l * .52f}, p + P2{out * l * .74f + lean, l * .90f}, p + P2{out * l * 1.12f + lean * 1.4f, l * 1.02f}}, 9), 4.4f, .4f, hex(0x05020a), hex(0x1c1026), .95f, true);
  }
  for (int i = 0; i < 360; ++i) {
    float u = rnd(i, 171), v = rnd(i, 172), x = -60 + 1220 * u, mid = 352 - 86 * std::sin(clamp01((x + 160) / 1400) * 3.14f) + 60 * (1 - u) * .4f, y = mid + (v - .5f) * lerp(120, 60, u);
    P2 p{x, y}; float w = lerp(-1.1f, .35f, u) + (rnd(i, 173) - .5f) * .5f, l = 74 + 40 * rnd(i, 174);
    stroke(b, Curve({p, p + polar(w, l * .5f), p + polar(w + .28f, l)}, 24), 4.4f, .4f, hex(0x0a0610), hex(0x2d1920), .9f, true);
  }
}
