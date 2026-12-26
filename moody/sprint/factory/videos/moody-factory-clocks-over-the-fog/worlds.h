/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The other scale: the Earth's edge under four clocks, the hills from straight above with the four circles on them, the sea of fog, and the phone. */
#pragma once
#include <cstdio>
#include "land.h"

/** A thin, slightly uneven ring around `at`. */
inline F ripple(F x, F y, P2 at, float r, float width, F wob, F thin) {
  F d = vabs(vsqrt(sq(x - F(at.x)) + sq(y - F(at.y))) + wob - F(r));
  return vexp(-sq(d * F(1 / width))) * thin + vexp(-sq(d * F(.24f / width))) * F(.16f);
}
inline F uneven(F x, F y, float amp) { return (fbm2(x * F(.0045f), y * F(.0045f), 60) - F(.5f)) * F(amp * 2) + (noise2(x * F(.021f), y * F(.021f), 61) - F(.5f)) * F(amp * .25f); }

/** Where the four hang in the sky of the planet, their size, how often each calls, and when. */
struct Caller { P2 at; float R, every, first; };
inline const Caller SKY[4] = {{{640, 872}, 60, 1.30f, .1f}, {{806, 520}, 66, 1.05f, .5f}, {{262, 660}, 74, 1.12f, .3f}, {{440, 345}, 60, 1.55f, .8f}};

/** The curve of the Earth with fog between its ridges, the walker a dot of light on it, and the four clocks beating. `cry` runs the phone's own small ring from 0 to 1. */
inline void planet(const Brush& b, float t, float cry, float bark) {
  constexpr float EY = 2380, R0 = 1200;
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F dx = x - F(540.f), dy = F(EY) - y, d = vsqrt(dx * dx + dy * dy), h = d - F(R0), u = dx / vmax(dy, 200.f) * F(R0);
    c = mix(V3(F(.0035f), F(.006f), F(.018f)), V3(F(.018f), F(.034f), F(.075f)), sat(y * F(1 / 1300.f)));
    for (int k = 0; k < 2; ++k) {
      float cell = k ? 21.f : 46.f;
      F gx = x * F(1 / cell), gy = y * F(1 / cell), ix = vfloor(gx), iy = vfloor(gy); __m512i i = _mm512_cvtps_epi32(ix.v), j = _mm512_cvtps_epi32(iy.v);
      F pick = hash2(i, j, 211 + k), sx = gx - ix - F(.2f) - F(.6f) * hash2(i, j, 213), sy = gy - iy - F(.2f) - F(.6f) * hash2(i, j, 214), big = smooth(F(k ? .82f : .72f), F(1.f), pick);
      c += mix(V3(F(.7f), F(.85f), F(1.15f)), V3(F(1.1f), F(.85f), F(.7f)), hash2(i, j, 215)) * (vexp(-(sx * sx + sy * sy) * F(cell * cell * .22f)) * big * (F(.8f) + F(.2f) * vsin(F(t * 3) + pick * F(300.f))) * F(k ? .5f : 1.6f));
    }
    // A faint river of stars, then the air: a blue haze that hugs the edge and one thin green line over it.
    F milky = fbm2(x * F(.004f) + y * F(.003f), (y * F(.8f) - x * F(.55f)) * F(.012f), 216); c += V3(F(.030f), F(.036f), F(.062f)) * (smooth(F(.45f), F(.8f), milky) * vexp(-sq((y - x * F(.5f) - F(250.f)) * F(1 / 260.f))));
    c += V3(F(.085f), F(.17f), F(.34f)) * vexp(-vmax(h, 0.f) * F(1 / 58.f)) + V3(F(.05f), F(.20f), F(.12f)) * (vexp(-sq((h - F(74.f)) * F(1 / 11.f))) * (F(.5f) + noise2(u * F(.008f), F(t * .3f), 217)));
    V3 ring(0.f); F wob = uneven(x, y, 7), thin = F(.5f) + noise2(x * F(.013f), y * F(.013f), 62);
    for (int i = 0; i < 4; ++i)
      for (int k = 0; k < 9; ++k) {
        float age = t + 8 * SKY[i].every - SKY[i].first - SKY[i].every * float(k + int((t + 8 * SKY[i].every - SKY[i].first) / SKY[i].every) - 8);
        if (age < 0) continue;
        float r = SKY[i].R + 330 * age; if (r > 1250) continue;
        float fade = std::exp(-r / 400) * std::min(1.f, age * 5);
        ring += wide(CLOCK[i]) * (ripple(x, y, SKY[i].at, r, 3.4f, wob, thin) * F(1.7f * fade));
      }
    c += ring;
    // The land: ridge behind ridge around the curve, each standing in the fog of the one before.
    for (int j = 0; j < 7; ++j) {
      float off = 8 + j * 40 + j * j * 13, k = 1 + j * .28f;
      F bed = u * F(.0052f / k) + F(j * 17.3f), top = F(R0 - off) + (noise2(bed, F(j * 3.f), 221) - F(.5f)) * F(j ? 92 * k : 16.f) + (noise2(bed * F(3.1f), F(j * 5.f), 222) - F(.5f)) * F(j ? 22 * k : 5.f);
      // Pines along the crest, in clumps with gaps, each with a height of its own. The fog follows the ground under them.
      F soil = top, row = u * F(1 / (13.f * k)) + F(j * 9.3f), cell = vfloor(row); __m512i ci = _mm512_cvtps_epi32(cell.v), cj = _mm512_set1_epi32(j);
      F tall = hash2(ci, cj, 223), wood = smooth(F(.50f), F(.60f), noise2(u * F(.011f / k), F(j * 5.f), 224)) * smooth(F(.22f), F(.30f), tall), slim = vabs(row - cell - F(.5f) - (hash2(ci, cj, 225) - F(.5f)) * F(.24f));
      if (j) top += vmax(F(1.f) - slim * F(2.5f) - (F(1.f) - fract(vmax(F(1.f) - slim * F(2.5f), 0.f) * F(4.f))) * F(.10f), 0.f) * (F(.35f) + tall * F(.65f)) * wood * F(24 * k);
      F in = top - d, m = mist(u + F(j * 400.f), y, t * 1.4f, 224 + j, .62f * k), on = smooth(F(0.f), F(b.k * 1.4f + .4f), in);
      float q = j / 6.f;
      V3 rock = mix(V3(F(.070f), F(.110f), F(.180f)), V3(F(.008f), F(.016f), F(.026f)), F(std::sqrt(q))) * (F(.8f) + vexp(-vabs(soil - d) * F(.09f)) * F(.6f));
      V3 milk = mix(V3(F(.060f), F(.090f), F(.150f)), V3(F(.260f), F(.340f), F(.470f)), smooth(F(.25f), F(.75f), m)) * F(1.05f - .55f * q);
      F f = smooth(F(10.f * k), F(62 * k), soil - d + (m - F(.5f)) * F(70 * k));
      c = mix(c, mix(rock + ring * F(.45f), milk + ring * F(.60f), f * F(.94f)), on);
    }
  });
  // The two of them, very small.
  Stride s; s.swing = .2f * std::sin(t * 3); s.breeze = .5f + .5f * std::sin(t);
  const P2 man{520, 1192}; const float tall = 92;
  Light l; P2 hang = lampAt(s); l.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; l.lampPower = .55f; l.reach = 80; l.night = {.15f, .21f, .33f};
  for (P2 foot : {P2{516, 1193}, P2{526, 1193}, P2{586, 1195}, P2{623, 1195}}) b.fill(foot.x - 22, foot.y - 6, foot.x + 22, foot.y + 9, [&](F x, F y, V3& c, F& a) { a = vexp(-(sq((x - F(foot.x)) * F(1 / 9.f)) + sq((y - F(foot.y)) * F(1 / 2.6f)))) * F(.62f); c = V3(F(.012f), F(.020f), F(.034f)); });
  walker(b, man, tall, s, l);
  Dog d; d.look = .95f; d.tilt = .4f + .7f * bark; d.mouth = bark; d.wag = t * 5; d.tail = .3f; dog(b, {604, 1194}, 82, d, l);
  b.light(l.lamp.x, l.lamp.y, 40, LAMP, .22f);
  // The phone's own call: small, crooked, broken, and gone long before it gets anywhere.
  if (cry > 0 && cry < 1) {
    const P2 from{l.lamp.x + 6, l.lamp.y - 14};
    for (int k = 0; k < 2; ++k) {
      float q = clamp01(cry * 1.25f - k * .25f); if (q <= 0) continue;
      float r = 18 + 128 * (1 - (1 - q) * (1 - q)), fade = (1 - q) * std::min(1.f, q * 8) * (k ? .6f : 1.f);
      b.fill(from.x - 260, from.y - 260, from.x + 260, from.y + 120, [&](F x, F y, V3& c, F& a) {
        F dx = x - F(from.x), dy = y - F(from.y), an = vatan2(dy, dx);
        F rr = vsqrt(dx * dx + dy * dy) + vsin(an * F(5.f) + F(t * 8)) * F(3.f + 7 * q) + vsin(an * F(9.f) - F(t * 6)) * F(1.5f + 2.5f * q);
        F gaps = smooth(F(.30f), F(.48f), noise2(an * F(4.f) + F(20.f), F(q * 3 + k), 231) + F(.25f * (1 - q)));
        a = vexp(-sq((rr - F(r)) * F(1 / 2.8f))) * gaps * smooth(F(70.f), F(-10.f), dy); c = V3(F(1.f), F(.90f), F(.70f)) * F(2.4f * fade);
      }, 1);
    }
  }
  for (int i = 0; i < 4; ++i) {
    float beat = std::fmod(t + 8 * SKY[i].every - SKY[i].first, SKY[i].every), kick = std::exp(-beat * 9);
    clockSat(b, SKY[i].at, SKY[i].R * (1 + .05f * kick), i, .13f * i + t * .05f, t, i & 1 ? .20f : -.22f, .85f + .35f * kick);
  }
}

/** The four circles on the map: where each clock stands over it, and the one place they all pass through. */
inline const P2 SPOT{560, 868};
inline const P2 OVER[4] = {{238, 520}, {892, 545}, {690, 1262}, {150, 1090}};

/** What the map shows: how far each circle has come (0 to 1), by how much all of them are wrong, the flare, the lanterns that wait on the circles, and the wash of fog. */
struct Fix { float grown[4]; float off = 58, flare = 0, maybe[3] = {0, 0, 0}, small = 0, fog = 0; };

/** The dark hills from straight above. */
inline void chart(const Brush& b, float t, const Fix& f) {
  auto height = [&](F x, F y, int more) {
    // Every octave is turned against the last, so that no grid shows; the crests are rounded, the valleys narrow.
    F wx = (noise2(x * F(.0021f), y * F(.0021f), 240) - F(.5f)) * F(210.f), wy = (noise2(x * F(.0021f) + F(9.f), y * F(.0021f), 241) - F(.5f)) * F(210.f);
    F X = (x + wx) * F(.0034f), Y = (y + wy) * F(.0034f), h(0.f); float amp = .50f;
    for (int o = 0; o < (more ? 5 : 3); ++o) {
      F n = noise2(X, Y, 242 + o); h += (o == 1 ? F(1.f) - sq(n * F(2.f) - F(1.f)) : n) * F(amp);
      F q = X * F(1.62f) - Y * F(1.18f) + F(3.7f); Y = X * F(1.18f) + Y * F(1.62f) + F(8.1f); X = q; amp *= .47f;
    }
    return h;
  };
  float r[4];
  for (int i = 0; i < 4; ++i) { float g = f.grown[i]; r[i] = (len(OVER[i] - SPOT) + f.off) * g; }
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F h = height(x, y, 1), hx = height(x + F(5.f), y, 1), hy = height(x, y + F(5.f), 1);
    F nx = (h - hx) * F(10.f), ny = (h - hy) * F(10.f), lit = sat(F(.40f) + nx * F(2.1f) - ny * F(2.5f));
    // Woods seen from the top: round crowns, lit on one side, with a shadow on the other.
    F trees = smooth(F(.50f), F(.58f), noise2(x * F(.0085f), y * F(.0085f), 247)) * smooth(F(.80f), F(.62f), h);
F leaf = sat((noise2(x * F(.15f), y * F(.15f), 248) + noise2(x * F(.15f) + F(.5f), y * F(.15f) - F(.5f), 248) * F(-.8f)) * F(1.6f) + F(.3f)) * F(.7f) + noise2(x * F(.31f), y * F(.31f), 249) * F(.4f);
    c = mix(V3(F(.0065f), F(.013f), F(.024f)), V3(F(.095f), F(.140f), F(.195f)), lit * lit * F(.9f) + smooth(F(.45f), F(.85f), h) * F(.16f));
    c = mix(c, V3(F(.012f), F(.026f), F(.034f)) + V3(F(.050f), F(.088f), F(.100f)) * leaf * (F(.35f) + lit), trees * F(.9f));
    F m = mist(x, y * F(.45f), t * 1.3f, 250, .85f), pool = smooth(F(.62f), F(.44f), h + (m - F(.5f)) * F(.30f));
    V3 milk = mix(V3(F(.045f), F(.066f), F(.108f)), V3(F(.215f), F(.285f), F(.395f)), smooth(F(.22f), F(.78f), m + (F(.5f) - h) * F(.35f)));
    F fogged = sat(pool * F(.84f)); c = mix(c, milk, fogged);
    F wob = uneven(x, y, 5) * F(f.off > 1 ? 1.f : f.off), thin = F(.62f) + noise2(x * F(.013f), y * F(.013f), 62) * F(.7f);
    V3 sum(0.f), wash(0.f); F all(1.f), much(1e-4f);
    for (int i = 0; i < 4; ++i) {
      if (r[i] <= 2) { all = F(0.f); continue; }
      F d = vsqrt(sq(x - F(OVER[i].x)) + sq(y - F(OVER[i].y))) + wob - F(r[i]);
      float moving = f.grown[i] < .995f ? 1.f : 0.f, w = 4.2f;
      F line = vexp(-sq(d * F(1 / w))) * thin * F(1.9f) + vexp(-sq(d * F(1 / 19.f))) * F(.30f);
      F inside = sel(d < F(0.f), vexp(d * F(1 / 95.f)), F(0.f)) * F(.05f + .22f * moving);
      // Two rings that cross do not add up to white: the stronger one keeps its color.
      sum += wide(CLOCK[i]) * (line * line * line); much += line * line; wash += wide(CLOCK[i]) * (inside * (F(.35f) + lit * F(.6f) + fogged * F(.7f)));
      all = all * vexp(-sq(d * F(1 / 15.f)));
    }
    c += sum * (F(1.f) / much) + wash;
    // Only where all four cross, the light turns white.
    c = mix(c, V3(F(5.f)), all);
  });
  // The small triangle that is left while the phone's own clock is off.
  if (f.small > 0) b.fill(SPOT.x - 190, SPOT.y - 190, SPOT.x + 190, SPOT.y + 190, [&](F x, F y, V3& c, F& a) {
    F d(-1e4f); for (int i = 0; i < 3; ++i) d = vmax(d, vsqrt(sq(x - F(OVER[i].x)) + sq(y - F(OVER[i].y))) - F(r[i]));
    a = (F(1.f) - smooth(F(-5.f), F(3.f), d)) * F(f.small) * (F(.36f) + F(.14f) * vsin(F(t * 11.f)) + F(.20f) * vexp(d * F(1 / 14.f))); c = V3(F(.95f), F(.97f), F(1.f));
  }, 1);
  // Lanterns: you could be here, or here. The next circle puts out all but the ones it passes.
  for (int i = 0; i < 15; ++i) {
    float an = i * 2 * PI / 15 + .19f; P2 p = OVER[0] + P2{std::cos(an), std::sin(an)} * r[0];
    float flick = .8f + .2f * std::sin(t * 9 + i * 2), up = clamp01(f.maybe[0] * 3 - i * .12f);
    b.light(p.x, p.y, 15, LAMP, 1.0f * up * flick); b.light(p.x, p.y, 4.5f, {2.6f, 2.2f, 1.5f}, up);
  }
  if (f.maybe[1] > 0) {
    // The two places where the first two circles cross.
    P2 u = OVER[1] - OVER[0]; float d = len(u), along = (d * d + r[0] * r[0] - r[1] * r[1]) / (2 * d), q = r[0] * r[0] - along * along, up = q > 0 ? std::sqrt(q) : 0; u = u * (1 / d);
    for (float s : {-1.f, 1.f}) { P2 p = OVER[0] + u * along + P2{-u.y, u.x} * (up * s); float k = f.maybe[1] * (s > 0 ? 1.f : 1 - f.maybe[2]) * (1 - f.small * (s > 0 ? 1 : 0)); b.light(p.x, p.y, 26, LAMP, 1.0f * k); b.light(p.x, p.y, 7, {3, 2.6f, 1.8f}, k); }
  }
  for (int i = 0; i < 4; ++i) if (f.grown[i] > 0 && f.fog < .5f) clockSat(b, OVER[i], 33 * std::min(1.f, f.grown[i] * 3), i, .2f * i + t * .05f, t, i & 1 ? .3f : -.35f, std::min(1.f, f.grown[i] * 4));
  if (f.flare > 0) {
    b.light(SPOT.x, SPOT.y, 22, {4, 4, 4}, f.flare); b.light(SPOT.x, SPOT.y, 90, {.9f, .95f, 1.0f}, .75f * f.flare); b.light(SPOT.x, SPOT.y, 300, {.6f, .7f, .85f}, .22f * f.flare);
  }
}

/** The fog from above: a calm silver sea, hilltops like islands, one window under it, and four rings that keep meeting there. */
inline const P2 HOME{560, 1010};
inline void sea(const Brush& b, float t, float since, float rise) {
  const float horizon = 640 + 70 * (1 - rise), H = 520;
  const float homeZ = H * 620 / (HOME.y - 640), homeX = (HOME.x - 540) * homeZ / 620;
  const P2 base[4] = {{homeX - 620, homeZ + 460}, {homeX + 690, homeZ + 380}, {homeX + 420, homeZ - 640}, {homeX - 500, homeZ - 560}};
  const float beat = 1.18f, speed = 640;
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F sky = sat(y * F(1 / horizon));
    V3 up = mix(V3(F(.004f), F(.008f), F(.024f)), V3(F(.085f), F(.135f), F(.225f)), sky * sky * sky);
    F gx = x * F(1 / 34.f), gy = y * F(1 / 34.f), ix = vfloor(gx), iy = vfloor(gy); __m512i i = _mm512_cvtps_epi32(ix.v), j = _mm512_cvtps_epi32(iy.v);
    F pick = hash2(i, j, 261), sx = gx - ix - F(.2f) - F(.6f) * hash2(i, j, 262), sy = gy - iy - F(.2f) - F(.6f) * hash2(i, j, 263);
    up += V3(F(.8f), F(.9f), F(1.1f)) * (vexp(-(sx * sx + sy * sy) * F(330.f)) * smooth(F(.66f), F(1.f), pick) * (F(.75f) + F(.25f) * vsin(F(t * 2.4f) + pick * F(400.f))) * F(1.5f) * (F(1.f) - sky * sky));
    F dy = vmax(y - F(horizon), 2.f), z = F(H * 620) / dy, X = (x - F(540.f)) * z * F(1 / 620.f), Z = z;
    auto swell = [&](F px, F pz) { return fbm2(px * F(.0021f) + F(t * .05f) + noise2(px * F(.0012f), pz * F(.0012f) - F(t * .06f), 264) * F(1.7f), pz * F(.0034f) - F(t * .035f), 265) * F(.75f) + noise2(px * F(.011f) - F(t * .10f), pz * F(.018f), 268) * F(.25f); };
    auto wisps = [&](F px, F pz) { F q = noise2(px * F(.004f), pz * F(.004f), 269) * F(3.f); return noise2(px * F(.021f) + q - F(t * .16f), pz * F(.052f) + q, 270) * F(.6f) + noise2(px * F(.052f) + q * F(1.7f) - F(t * .22f), pz * F(.115f), 271) * F(.4f); };
    F close = smooth(F(1500.f), F(420.f), z);
    F s = swell(X, Z), s2 = swell(X + F(26.f), Z + F(34.f)), facing = sat(F(.46f) + (s - s2) * F(3.4f) + (wisps(X, Z) - wisps(X + F(7.f), Z + F(9.f))) * close * F(.55f)), depth = sat(F(1.f) - z * F(1 / 9000.f));
    V3 silver = mix(V3(F(.030f), F(.048f), F(.085f)), V3(F(.42f), F(.52f), F(.66f)), smooth(F(.12f), F(.95f), facing * F(.72f) + s * F(.36f)));
    silver = mix(V3(F(.115f), F(.170f), F(.265f)), silver, depth * depth);
    // The window under the fog: its light soaks through and lies on the folds around it.
    F wx = X - F(homeX), wz = (Z - F(homeZ)) * F(.8f), wd = vsqrt(wx * wx + wz * wz);
    silver += wide(WINDOW) * ((vexp(-wd * F(1 / 62.f)) * F(1.5f) + vexp(-wd * F(1 / 210.f)) * F(.30f)) * (F(.35f) + facing * F(1.1f)));
    V3 sum(0.f);
    F wob = (fbm2(X * F(.004f), Z * F(.004f), 60) - F(.5f)) * F(26.f), px = z * F(1 / 620.f), thick = vmax(px * F(3.4f) * z * F(1 / 700.f), 3.6f);
    for (int k = 0; k < 4; ++k) {
      float reachHome = std::sqrt((base[k].x - homeX) * (base[k].x - homeX) + (base[k].y - homeZ) * (base[k].y - homeZ));
      F d0 = vsqrt(sq(X - F(base[k].x)) + sq(Z - F(base[k].y))) + wob * smooth(F(30.f), F(300.f), wd);
      for (int n = -1; n < 3; ++n) {
        float phase = std::fmod(since, beat), rr = reachHome + speed * (phase - n * beat); if (rr < 10) continue;
        F d = d0 - F(rr); float fade = std::exp(-std::max(0.f, rr - reachHome) / 900) * std::min(1.f, rr / 160);
        sum += wide(CLOCK[k]) * ((vexp(-sq(d / thick)) * F(1.25f) + vexp(-sq(d / (thick * F(5.f)))) * F(.20f)) * F(fade) * (F(.45f) + facing * F(.8f)));
      }
    }
    float phase = std::fmod(since, beat), meet = std::exp(-phase * 5.5f) + std::exp(-(beat - phase) * 16);
    sum += V3(F(1.f), F(.95f), F(.88f)) * (vexp(-sq(wd * F(1 / 34.f))) * F(2.6f * meet));
    silver += sum * smooth(F(4200.f), F(1700.f), z);
    c = mix(up, silver, smooth(F(horizon - 1), F(horizon + 1.5f), y));
    c = mix(c, V3(F(.165f), F(.235f), F(.350f)), vexp(-vabs(y - F(horizon)) * F(1 / 26.f)) * F(.75f));
  });
  // Islands: hilltops with a few pines whose feet are in the fog.
  struct Isle { float x, y, w, h; int seed; };
  const Isle isles[] = {{250, 742, 190, 42, 1}, {870, 722, 260, 54, 2}, {585, 700, 120, 20, 5}, {60, 905, 230, 66, 3}, {1010, 1000, 250, 84, 4}};
  for (const Isle& s : isles) {
    float y0 = s.y + horizon - 640;
    b.fill(s.x - s.w, y0 - s.h * 1.6f, s.x + s.w, y0 + s.h, [&](F x, F y, V3& c, F& a) {
      F u = (x - F(s.x)) * F(1 / s.w), top = F(y0) - F(s.h) * vmax(F(1.f) - u * u * F(1.3f), 0.f) * (F(.75f) + noise2(x * F(.03f), F(s.seed), 271) * F(.5f));
      F d = y - top, m = mist(x * F(1.8f), y * F(2.f), t * 1.5f, 272 + s.seed, .5f);
      a = smooth(F(-1.f), F(1.f), d) * smooth(F(y0 + s.h * .42f), F(y0 - s.h * .25f), y + (m - F(.5f)) * F(s.h * 1.4f)) * smooth(F(1.f), F(.75f), vabs(u));
      c = mix(V3(F(.022f), F(.038f), F(.062f)), V3(F(.090f), F(.140f), F(.200f)), vexp(-d * F(1 / 9.f)) + noise2(x * F(.05f), y * F(.1f), 273) * F(.4f));
    });
    for (int i = 0; i < 13; ++i) {
      float u = rnd(i + s.seed * 50, 275) * 1.5f - .75f, x = s.x + u * s.w, h = s.h * (.55f + .8f * rnd(i + s.seed * 50, 276)), top = y0 - s.h * std::max(0.f, 1 - u * u * 1.3f) * .95f;
      pine(b, x, top + h * .25f, h, {.010f, .020f, .032f}, {.070f, .115f, .160f}, i + s.seed * 77);
    }
  }
  // The window itself, small and warm, under a roof that is still above the fog.
  const float hy = HOME.y + horizon - 640, breathe = .94f + .06f * std::sin(t * 7) * std::sin(t * 3.1f), K = 1.75f;
  b.light(HOME.x, hy + 20, 200, WINDOW, .22f * breathe);
  b.fill(HOME.x - 60 * K, hy - 66 * K, HOME.x + 60 * K, hy + 34 * K, [&](F X, F Y, V3& c, F& a) {
    F x = (X - F(HOME.x)) * F(1 / K), y = (Y - F(hy)) * F(1 / K);
    F roof = vmax(vabs(x - F(3.f)) * F(.62f) - F(3.f) + (F(-44.f) - y), vmax(y + F(13.f), vabs(x - F(3.f)) - F(43.f))), wall = slab(x, y, 3, 0, 35, 16, 1), stack = slab(x, y, 26, -40, 6, 13, 1);
    F m = mist(X * F(2.f), Y * F(2.4f), t * 1.6f, 281, .5f), sink = smooth(F(20.f), F(-8.f), y + (m - F(.5f)) * F(30.f));
    F on = F(1.f) - smooth(F(-.6f), F(.6f), vmin(vmin(roof, stack), wall));
    F slate = smooth(F(.0f), F(.25f), fract(y * F(.22f)));
    a = on * sink * F(.97f); c = mix(V3(F(.026f), F(.036f), F(.056f)) * (F(.7f) + slate * F(.5f)), V3(F(.050f), F(.028f), F(.022f)), F(1.f) - smooth(F(-.6f), F(.6f), wall)) + V3(F(.09f), F(.12f), F(.16f)) * vexp(vmin(roof, F(0.f)) * F(.30f)) * F(.5f);
  });
  b.fill(HOME.x - 26 * K, hy - 20 * K, HOME.x + 20 * K, hy + 20 * K, [&](F X, F Y, V3& c, F& a) { F x = (X - F(HOME.x)) * F(1 / K), y = (Y - F(hy)) * F(1 / K); F d = vmin(vmin(slab(x, y, -5.6f, -5.2f, 5, 4.6f, .6f), slab(x, y, 5.6f, -5.2f, 5, 4.6f, .6f)), vmin(slab(x, y, -5.6f, 5.2f, 5, 4.6f, .6f), slab(x, y, 5.6f, 5.2f, 5, 4.6f, .6f))); a = F(1.f) - smooth(F(-.4f), F(.4f), d); c = V3(F(1.f), F(.50f), F(.13f)) * F(3.4f * breathe); });
  b.light(HOME.x, hy, 30, WINDOW, .30f * breathe);
  for (int i = 0; i < 7; ++i) { float q = std::fmod(t * .22f + i / 7.f, 1.f); b.light(HOME.x + 45 + q * q * 60, hy - 98 - q * 90, 8 + 22 * q, {.26f, .32f, .42f}, .30f * (1 - q) * std::min(1.f, q * 7)); }
  const P2 at[4] = {{176, 470}, {905, 430}, {742, 590}, {356, 596}}; const float R[4] = {40, 36, 24, 26};
  for (int k = 0; k < 4; ++k) { float phase = std::fmod(since, beat), kick = std::exp(-phase * 8); clockSat(b, {at[k].x, at[k].y + 40 * (1 - rise)}, R[k] * (1 + .05f * kick), k, .13f * k + t * .05f, t, k & 1 ? .2f : -.22f, .9f + .3f * kick); }
}

/** The words on the phone's tab, drawn once by words.py. */
struct Words {
  int w = 0, h = 0; std::vector<float> a;
  explicit Words(const char* file) { if (FILE* f = std::fopen(file, "rb")) { int s[2]; if (std::fread(s, 4, 2, f) == 2) { w = s[0]; h = s[1]; std::vector<unsigned char> q(size_t(w) * h); if (std::fread(q.data(), 1, q.size(), f) == q.size()) { a.resize(q.size()); for (size_t i = 0; i < q.size(); ++i) a[i] = q[i] / 255.f; } } std::fclose(f); } }
  /** Ink at (`u`, `v`), both 0 to 1 over the picture of the words. */
  F at(F u, F v) const {
    if (a.empty()) return F(0.f);
    F x = u * F(float(w)) - F(.5f), y = v * F(float(h)) - F(.5f); M in = (x > F(0.f)) & (y > F(0.f)) & (x < F(w - 2.f)) & (y < F(h - 2.f));
    x = clampf(x, 0.f, w - 2.f); y = clampf(y, 0.f, h - 2.f); F ix = vfloor(x), iy = vfloor(y); x = x - ix; y = y - iy;
    __m512i i = _mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_mullo_epi32(_mm512_cvtps_epi32(iy.v), _mm512_set1_epi32(w)));
    auto g = [&](int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(i, _mm512_set1_epi32(o)), a.data(), 4)); };
    return sel(in, mix(mix(g(0), g(1), x), mix(g(w), g(w + 1), x), y), F(0.f));
  }
};

/** What the phone shows. Angles of hands run clockwise from the top. */
struct Screen {
  bool dial = false; float hand = 0, late[2] = {0, 0}, stamp[2] = {0, 0}, glow[2] = {0, 0};
  float bars[4] = {1, 1, 1, 1}; float known = 0; float t = 0; float tab = 0, press = 0; float pulse = 0; int voice = 0;
};
inline const P2 DOT{.0f, -.10f}, DIAL{0, -.16f}, TAB{.06f, .72f};

/** The phone, its page, and the hand in its glove; `at` is the middle of the phone and `size` its width. `thumb` goes from its rest to the tab. */
inline void phone(const Brush& b, P2 at, float size, float turn, const Screen& s, float thumb, const Light& l, const Words& words) {
  b.begin(at.x - size * 1.6f, at.y - size * 1.6f, at.x + size * 1.6f, at.y + size * 3);
  Figure f{b, at, size, turn, 1, l, .006f};
  const P3 wool = hex(0xa04452), coat = hex(0x2f6a70);
  auto knit = [&](F x, F y, V3& c, F&) {
    F r = y * F(30.f) + vabs(fract(x * F(17.f)) - F(.5f)) * F(1.1f), st = fract(r), rib = vabs(fract(x * F(17.f)) - F(.5f));
    c = c * (F(.62f) + F(.55f) * smooth(F(0.f), F(.35f), st) * smooth(F(1.f), F(.75f), st)) * (F(.72f) + F(.40f) * smooth(F(.02f), F(.22f), rib)) * (F(.9f) + noise2(x * F(90.f), y * F(90.f), 291) * F(.2f));
  };
  // Behind the phone: the sleeve, a cuff, the ball of the hand.
  f.body({-1.3f, 1.0f}, {.6f, 3.0f}, [&](F x, F y) { return limb(x, y, {-.34f, 1.60f}, {-.66f, 2.9f}, .36f, .50f) + vsin(y * F(17.f) + x * F(6.f)) * F(.012f); }, coat, .30f, .4f, [&](F x, F y, V3& c, F&) { c = c * (F(.8f) + noise2(x * F(60.f), y * F(60.f), 292) * F(.35f)) * (F(1.f) - smooth(F(.4f), F(1.f), vsin(y * F(17.f) + x * F(9.f))) * F(.3f)); });
  f.body({-.95f, .1f}, {.6f, 1.75f}, [&](F x, F y) { return smin(limb(x, y, {-.40f, .60f}, {-.32f, 1.30f}, .34f, .31f), limb(x, y, {-.55f, .45f}, {-.42f, .95f}, .17f, .25f), F(.12f)); }, wool, .20f, .5f, knit);
  f.body({-.8f, 1.2f}, {.25f, 1.75f}, [&](F x, F y) { return slab(x + (y - F(1.45f)) * F(.24f), y - x * F(.24f), -.33f, 1.50f, .40f, .13f, .07f); }, wool * .8f, .12f, .6f, [&](F x, F, V3& c, F&) { c = c * (F(.55f) + F(.6f) * smooth(F(.05f), F(.35f), vabs(fract(x * F(13.f)) - F(.5f)))); });
  // The phone.
  f.body({-.56f, -1.1f}, {.56f, 1.1f}, [&](F x, F y) { return slab(x, y, 0, 0, .525f, 1.055f, .15f); }, hex(0x59606c), .03f, .7f, [&](F, F, V3&, F& g) { g = F(1.2f); });
  f.body({-.50f, -1.04f}, {.50f, 1.04f}, [&](F x, F y) { return slab(x, y, 0, 0, .500f, 1.030f, .13f); }, {0, 0, 0}, .01f, 0, [&](F x, F y, V3& c, F& self) {
    self = F(-1.f);
    F e(b.k / size), frame = slab(x, y, 0, 0, .462f, .992f, .10f), tooth = noise2(x * F(130.f), y * F(130.f), 293) * F(.5f) + noise2(x * F(22.f), y * F(140.f), 294) * F(.5f);
    F cloud = fbm2(x * F(2.0f) + F(s.t * .10f), y * F(2.8f), 295);
    V3 page;
    if (s.dial) {
      page = V3(F(.016f), F(.026f), F(.048f)) * (F(.8f) + cloud * F(.6f));
      F dx = x - F(DIAL.x), dy = y - F(DIAL.y), r = vsqrt(dx * dx + dy * dy), an = vatan2(dx, -dy);
      F face = F(1.f) - smooth(F(.400f), F(.400f) + e * F(2.f), r);
      page = mix(page, V3(F(.050f), F(.075f), F(.120f)) * (F(.8f) + tooth * F(.4f)), face);
      F rim = F(1.f) - smooth(F(.008f), F(.008f) + e * F(1.5f), vabs(r - F(.405f))), a12 = an * F(6 / PI), tick = (F(1.f) - smooth(F(.007f), F(.007f) + e * F(1.5f), vabs(a12 - vfloor(a12 + F(.5f))) * r * F(PI / 6))) * smooth(F(.335f), F(.34f), r) * (F(1.f) - smooth(F(.375f), F(.38f), r));
      page = mix(page, V3(F(.55f), F(.63f), F(.74f)), vmax(rim, tick));
      for (int i = 0; i < 2; ++i) if (s.glow[i] > 0) {
        // The sliver between the hand that came with the ring and the hand here.
        float mid = s.stamp[i] + s.late[i] * .5f, half = s.late[i] * .5f, inner = i ? .235f : .05f, outer = i ? .325f : .225f;
        F rel = an - F(mid); rel = rel - vfloor(rel * F(.5f / PI) + F(.5f)) * F(2 * PI);
        F in = (F(1.f) - smooth(F(half) , F(half) + e / vmax(r, .05f) * F(1.5f), vabs(rel))) * smooth(F(inner), F(inner) + e * F(2.f), r) * (F(1.f) - smooth(F(outer), F(outer) + e * F(2.f), r));
        page = mix(page, wide(CLOCK[i]) * F(1.7f), in * F(s.glow[i] * .92f)); page += wide(CLOCK[i]) * (vexp(-sq(vmax(vabs(rel) - F(half), 0.f) * r * F(26.f))) * smooth(F(inner - .02f), F(inner + .02f), r) * smooth(F(outer + .02f), F(outer - .02f), r) * F(.30f * s.glow[i]));
        F ghost = limb(x, y, {DIAL.x, DIAL.y}, {DIAL.x + (outer + .01f) * std::sin(s.stamp[i]), DIAL.y - (outer + .01f) * std::cos(s.stamp[i])}, .006f, .005f); page = mix(page, wide(FACE[i]) * F(1.6f), (F(1.f) - smooth(F(0.f), e * F(2.f), ghost)) * F(s.glow[i]));
      }
      F own = vmin(limb(x, y, {DIAL.x - .05f * std::sin(s.hand), DIAL.y + .05f * std::cos(s.hand)}, {DIAL.x + .345f * std::sin(s.hand), DIAL.y - .345f * std::cos(s.hand)}, .013f, .006f), r - F(.028f)); page = mix(page, V3(F(1.6f), F(1.65f), F(1.7f)), F(1.f) - smooth(F(0.f), e * F(2.f), own));
    } else {
      V3 empty = mix(V3(F(.200f), F(.225f), F(.262f)), V3(F(.330f), F(.362f), F(.405f)), smooth(F(.25f), F(.8f), cloud)) * (F(.92f) + tooth * F(.16f));
      // The map: rings of equal height, a path, a wall, trees, and the hut.
      auto high = [&](F u, F v) { return noise2(u * F(2.3f) + F(3.f), v * F(2.3f) + F(1.f), 296) * F(.7f) + noise2(u * F(5.1f), v * F(5.1f), 297) * F(.22f) + noise2(u * F(11.f), v * F(11.f), 298) * F(.06f); };
      F h = high(x, y), gx = (high(x + F(.004f), y) - h) * F(250.f), gy = (high(x, y + F(.004f)) - h) * F(250.f), lv = h * F(17.f), off = vabs(fract(lv) - F(.5f)) / vmax(vsqrt(gx * gx + gy * gy) * F(17.f), .4f);
      F five = fract(vfloor(lv) * F(.2f)); F w = sel(five < F(.1f), F(.0062f), F(.0034f)), line = F(1.f) - smooth(w, w + e * F(1.6f), off);
      V3 land = mix(wide(hex(0xc4d3bd)), wide(hex(0xf0ead6)), smooth(F(.32f), F(.62f), h)) * (F(.60f) + (gx - gy) * F(.045f)) * (F(.95f) + tooth * F(.1f));
      F wood = smooth(F(.55f), F(.60f), noise2(x * F(4.1f) + F(7.f), y * F(4.1f), 299)); land = mix(land, wide(hex(0x9dbb98)) * F(.62f), wood * F(.75f));
      land = mix(land, wide(hex(0x4e7f7c)) * F(.8f), line * F(.85f));
      F q = sat((F(DOT.y) - y) * F(1 / .46f)), px = F(.20f) * sq(q) + vsin(q * F(5.f)) * F(.05f), path = vabs(x - px), dash = smooth(F(.30f), F(.36f), fract(q * F(11.f)));
      land = mix(land, wide(hex(0x9b4a3c)), (F(1.f) - smooth(F(.008f), F(.008f) + e * F(1.6f), path)) * dash * sel((y < F(DOT.y - .06f)) & (y > F(DOT.y - .46f)), F(1.f), F(0.f)));
      F house = vmin(slab(x, y, .20f, -.60f, .050f, .034f, .004f), vmax(vabs(x - F(.20f)) * F(.72f) + (F(-.695f) - y), y + F(.63f))); land = mix(land, wide(hex(0x2b3240)), F(1.f) - smooth(F(.012f), F(.012f) + e * F(1.6f), house)); land = mix(land, wide(WINDOW) * F(1.5f), F(1.f) - smooth(F(0.f), e * F(1.6f), house));
      F d = vsqrt(sq(x - F(DOT.x)) + sq(y - F(DOT.y))) + (noise2(x * F(7.f), y * F(7.f), 300) - F(.5f)) * F(.22f) - F(s.known);
      F on = F(1.f) - smooth(F(-.012f), F(.012f), d); if (s.known <= 0) on = F(0.f);
      page = mix(empty, land, on); if (s.known > 0) page += V3(F(.9f), F(1.f), F(.85f)) * (vexp(-sq(d * F(28.f))) * F(.45f));
      // The dot, and the rings that reach it.
      F r = vsqrt(sq(x - F(DOT.x)) + sq(y - F(DOT.y)));
      float g = .07f + .25f * s.pulse; page = mix(page, wide(CLOCK[s.voice]) * F(1.1f), vexp(-sq((r - F(g)) * F(75.f))) * F(.9f * (1 - s.pulse)));
      page = page * (F(1.f) - F(.45f) * vexp(-sq(vmax(r - F(.050f), 0.f) * F(34.f))));
      page = mix(page, V3(F(1.7f)), F(1.f) - smooth(F(.062f), F(.062f) + e * F(1.6f), r)); page = mix(page, V3(F(.055f), F(.25f), F(.95f)) * F(1.25f + .5f * (1 - s.pulse)), F(1.f) - smooth(F(.044f), F(.044f) + e * F(1.6f), r));
    }
    // The strip on top with four bars. A bar that goes out falls and leaves its outline.
    F strip = smooth(F(-.80f), F(-.80f) - e * F(2.f), y); page = mix(page, V3(F(.020f), F(.030f), F(.050f)), strip * F(.94f));
    for (int i = 0; i < 4; ++i) {
      float cx = .150f + i * .070f, hh = .022f + i * .019f, gone = 1 - s.bars[i], drop = gone * gone * .10f;
      F box = slab(x, y, cx, -.845f - hh, .024f, hh, .008f), hollow = F(1.f) - smooth(F(.003f), F(.003f) + e * F(1.5f), vabs(box));
      page = mix(page, V3(F(.13f), F(.17f), F(.24f)), hollow * F(.9f));
      F full = F(1.f) - smooth(F(0.f), e * F(1.6f), slab(x, y, cx, -.845f - hh + drop, .024f, hh, .008f)); page = mix(page, V3(F(1.15f), F(1.2f), F(1.3f)), full * F(clamp01(s.bars[i] * 1.6f)));
    }
    if (s.tab > 0) {
      F box = slab(x, y, TAB.x, TAB.y + .03f * (1 - s.tab), .350f, .080f - .006f * s.press, .075f);
      page = page * (F(1.f) - F(.45f * s.tab) * (F(1.f) - smooth(F(0.f), F(.05f), box)));
      V3 pill = mix(V3(F(.024f), F(.075f), F(.090f)), V3(F(.09f), F(.36f), F(.34f)), F(s.press)); F ink = words.at((x - F(TAB.x - .205f)) * F(1 / .52f), (y - F(TAB.y - .053f)) * F(1 / .106f));
      pill = mix(pill, V3(F(1.4f), F(1.4f), F(1.3f)), ink);
      F mark = vmin(limb(x, y, {TAB.x - .285f, TAB.y + .002f}, {TAB.x - .265f, TAB.y + .022f}, .008f, .008f), limb(x, y, {TAB.x - .265f, TAB.y + .022f}, {TAB.x - .235f, TAB.y - .024f}, .008f, .008f)); pill = mix(pill, V3(F(.9f), F(1.4f), F(1.1f)), F(1.f) - smooth(F(0.f), e * F(1.5f), mark));
      page = mix(page, pill, (F(1.f) - smooth(F(0.f), e * F(1.6f), box)) * F(s.tab));
    }
    c = mix(page, V3(F(.008f), F(.010f), F(.015f)), smooth(F(0.f), e * F(1.6f), frame));
    // Night on the glass: a long pale streak.
    c += V3(F(.020f), F(.028f), F(.042f)) * (smooth(F(.20f), F(.26f), x * F(.8f) + y * F(.35f) + F(.12f)) * (F(1.f) - smooth(F(.44f), F(.50f), x * F(.8f) + y * F(.35f) + F(.12f))));
  });
  // The glass is its own light: it does not take the shade of the night. Fingers come around the right edge.
  for (int i = 0; i < 4; ++i) {
    float y = -.02f + i * .205f + (i == 3 ? -.02f : 0), in = .415f + (i == 0 ? .02f : i == 3 ? .035f : 0), w = i == 3 ? .070f : .084f, grip = .006f * std::sin(s.t * 1.7f + i);
    f.body({.25f, y - .16f}, {.78f, y + .2f}, [&](F u, F v) { return smin(limb(u, v, {.66f, y + .050f}, {.555f, y + .018f}, w * .98f, w), limb(u, v, {.555f, y + .018f}, {in + grip, y}, w, w * .82f), F(.03f)); }, wool, .085f, .8f, knit);
  }
  // The thumb, from its rest on the left edge to the tab and back.
  P2 base{-.62f, .74f}, joint = lerp(P2{-.665f, .34f}, P2{-.56f, .52f}, thumb), tip = lerp(P2{-.475f, .115f}, P2{-.245f, .700f}, thumb);
  if (thumb > .001f && thumb < .98f) { joint = joint + P2{-.03f, -.05f} * (4 * thumb * (1 - thumb)); tip = tip + P2{0, -.06f} * (4 * thumb * (1 - thumb)); }
  const float lift = 4 * thumb * (1 - thumb);
  f.body({-.95f, -.15f}, {.0f, 1.15f}, [&](F u, F v) { return smin(limb(u, v, base, joint, .150f, .112f), limb(u, v, joint, tip, .110f, .088f - .006f * s.press), F(.05f)); }, wool, .11f, .85f - .3f * lift, knit);
}
