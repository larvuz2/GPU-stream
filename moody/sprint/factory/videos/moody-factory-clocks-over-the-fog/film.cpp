/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Clocks over the fog: the shots, their times, and the frames. See design.md. */
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include "lens.h"
#include "worlds.h"

/** The light a figure stands in, from what the view knows. */
Light lightOn(const View& v, P2 at, float size, float power, float reachBy = 1.5f) {
  Light l;
  l.lamp = v.lamp; l.reach = size * reachBy; l.lampPower = power; l.air = {.10f, .135f, .20f};
  for (const Shell& s : v.shells) {
    float k = touch(s, .92f, at); l.ring = l.ring + s.c * (k * .72f);
    if (k > .05f) { P2 d = s.from - at; l.from = d * (1 / std::max(1.f, len(d))); }
  }
  return l;
}

/** What a foot of width `w` leaves on the ground: a dark soft patch right under it, and a long faint one away from the lamp. */
void tread(const Brush& b, P2 at, float w, float dark, P2 lamp, float longer) {
  const float way = std::clamp((at.x - lamp.x) / 60, -1.f, 1.f), L = longer * std::abs(way) + 1, side = way < 0 ? -1.f : 1.f;
  b.fill(at.x - L * 2.4f - w * 2, at.y - w * 1.4f, at.x + L * 2.4f + w * 2, at.y + w * 1.4f + L * .5f, [&](F x, F y, V3& c, F& a) {
    F dx = x - F(at.x), dy = y - F(at.y), u = dx * F(side), v = dy - vmax(u, 0.f) * F(.15f);
    F under = vexp(-(sq(dx * F(1 / w)) + sq((dy - F(w * .06f)) * F(1 / (w * .30f)))) * F(1.1f)) * F(dark);
    F cast = vexp(-vmax(u, 0.f) * F(1 / L)) * smooth(F(-w * .6f), F(w * .4f), u) * vexp(-sq(v / (F(w * .30f) + vmax(u, 0.f) * F(.13f)))) * F(dark * .72f * std::abs(way));
    a = F(1.f) - (F(1.f) - under) * (F(1.f) - cast); c = V3(F(.006f), F(.010f), F(.014f));
  });
}
/** The shadows of the walker, one for each boot: a lifted boot leaves less. */
void treadWalker(const Brush& b, P2 at, float size, const Stride& s, P2 lamp) {
  b.fill(at.x - size * .3f, at.y - size * .06f, at.x + size * .3f, at.y + size * .08f, [&](F x, F y, V3& c, F& a) { a = vexp(-(sq((x - F(at.x)) * F(1 / (size * .13f))) + sq((y - F(at.y + size * .012f)) * F(1 / (size * .044f))))) * F(.62f); c = V3(F(.006f), F(.010f), F(.014f)); });
  for (int i = 0; i < 2; ++i) {
    float side = i ? 1.f : -1.f, up = std::max(0.f, std::sin(s.phase + (i ? 0 : PI))) * s.step + (i ? s.lift : 0);
    tread(b, {at.x + (side * .066f + (i ? .045f * (1 - s.step) + s.lift * .10f : 0)) * size, at.y + size * .004f}, size * .064f, .92f * (1 - .8f * std::min(1.f, up)), lamp, size * .34f);
  }
}
/** The shadows of the dog's four paws, and a faint one under its belly. */
void treadDog(const Brush& b, P2 at, float size, const Dog& d, P2 lamp, float dark = 1) {
  b.fill(at.x - size * .6f, at.y - size * .10f, at.x + size * .6f, at.y + size * .12f, [&](F x, F y, V3& c, F& a) { a = vexp(-(sq((x - F(at.x)) * F(1 / (size * .27f))) + sq((y - F(at.y + size * .016f)) * F(1 / (size * .056f))))) * F(.60f * dark); c = V3(F(.006f), F(.010f), F(.014f)); });
  for (int i = 0; i < 4; ++i) { Paw p = pawOf(d, i & 1, i & 2); tread(b, {at.x + (p.at.x + .018f) * size, at.y + size * ((i & 2) ? .002f : -.010f)}, size * .066f, .92f * dark * (1 - 9 * p.up), lamp, size * .32f); }
}
/** Short grass in front of feet, from `x0` to `x1` on the line `y`, in the light that falls there. */
void tufts(const Brush& b, const View& v, float x0, float x1, float y, int n, float tall, int seed, float bright = 1) {
  for (int i = 0; i < n; ++i) {
    float x = lerp(x0, x1, (i + rnd(seed + i, 401)) / n), h = tall * std::min(1.f, .45f + 5 * std::min(x - x0, x1 - x) / (x1 - x0)) * (.45f + .75f * rnd(seed + i, 402)), foot = y + (bright < 1 ? 17 : 5) * rnd(seed + i, 403), lean = (rnd(seed + i, 404) - .42f) * h * .8f + h * .10f * std::sin(v.t * 1.7f + x * .011f);
    P3 light = P3{.17f, .225f, .33f} * .75f + LAMP * (1.9f * v.lampPower * std::exp(-len(P2{x, y} - v.lamp) / v.lampReach));
    for (const Shell& s : v.shells) light = light + s.c * (touch(s, 1, {x, y}) * .9f);
    light = light * bright;
    P3 leaf = lerp(hex(0x2c4230), hex(0x86a878), rnd(seed + i, 405)), c{leaf.x * light.x, leaf.y * light.y, leaf.z * light.z};
    stroke(b, Curve({{x, foot}, {x + lean * .3f, foot - h * .55f}, {x + lean, foot - h}}, h * .25f), tall * .036f + .9f, .4f, c * .5f, c);
  }
}

/** The one long shadow of a whole figure of height `size` over the grass in front of it, away from the lamp. */
void fall(const Brush& b, P2 at, float size, P2 lamp) { tread(b, {at.x, at.y + size * .062f}, size * .15f, .50f, lamp, size * .42f); }

/** 0.0: a shell of amber light comes down over the ridge, through a walker and a dog, and on. */
void hook(const Brush& b, const Land& land, float t) {
  View v; v.t = t;
  const P2 clock{668, 590};
  float push = ease(-1, 2.9f, t);
  v.cam = {540, 992 - 4 * t}; v.zoom = 1.0f + .035f * push; v.gap = {clock.x, clock.y - 10}; v.gapSize = 330;
  for (int i = 0; i < 3; ++i) v.shells.push_back({clock, 1120 * (t + .47f - 1.66f * i), CLOCK[0], i ? .85f : 1.15f});
  Stride s; s.swing = .16f * std::sin(t * 3.4f + .4f) + .10f * std::exp(-std::pow((t - .62f) / .3f, 2.f)); s.breeze = .5f + .5f * std::sin(t * 1.3f) + .8f * std::exp(-std::pow((t - .6f) / .25f, 2.f)); s.phase = .3f + .2f * std::sin(t * 1.4f); s.step = .10f;
  const P2 man{392, 1336}; const float tall = 392;
  P2 hang = lampAt(s); v.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; v.lampPower = 1; v.lampReach = 190;
  behind(b, v, land);
  Brush far = through(b, v, .06f);
  clockSat(far, {clock.x, clock.y + 5 * std::sin(t * 1.1f)}, 96, 0, .14f + t * .035f, t);
  ground(b, v, land);
  Brush n = through(b, v, 1);
  treadWalker(n, man, tall, s, v.lamp);
  Dog d; float whip = ease(.62f, .86f, t), back = ease(1.75f, 2.15f, t);
  d.look = lerp(lerp(.95f, -.96f, whip), .95f, back); d.tilt = lerp(lerp(.45f, .10f, whip), .5f, back);
  d.lag = 1.5f * std::exp(-std::pow((t - .80f) / .12f, 2.f)) - 1.1f * std::exp(-std::pow((t - 1.0f) / .10f, 2.f)) - .7f * std::exp(-std::pow((t - 2.0f) / .14f, 2.f)) + .12f * std::sin(t * 2.3f);
  d.tail = .3f; d.wag = t * 5; d.blink = std::exp(-std::pow((t - 1.42f) / .05f, 2.f)) > .5f ? 1 : 0;
  const P2 paws{748, 1346};
  treadDog(n, paws, 330, d, v.lamp);
  walker(n, man, tall, s, lightOn(v, {man.x, man.y - 200}, tall, 1.25f));
  dog(n, paws, 330, d, lightOn(v, {748, 1250}, 330, 1.15f));
  tufts(n, v, 334, 468, man.y + 9, 34, 25, 100); tufts(n, v, 632, 872, paws.y + 7, 58, 25, 200);
  fall(n, man, tall, v.lamp); fall(n, paws, 330, v.lamp);
  blades(n, [](float x) { return Land::ridgeAt(x) + 34; }, 200, 900, 90, 34, hex(0x0d1712), hex(0x31452f), 5000, 1, t);
  front(b, v, land);
}

/** 2.6: up and back with the shell, until the ridge is a crumb on the curve of the Earth and four clocks beat above it. */
void rise(const Brush& b, float t) {
  float q = ease(2.35f, 3.75f, t), zoom = std::exp((1 - q) * std::log(4.3f)) * (1 + .10f * ease(4.5f, 5.9f, t));
  P2 stand{520, 1192}, seen = lerp(P2{387, 1326}, P2{520, 1192 - 12 * ease(4.5f, 5.9f, t)}, q);
  planet(b.view(stand.x - (seen.x - 540) / zoom, stand.y - (seen.y - 960) / zoom, zoom), t, clamp01((t - 4.88f) / 1.15f), std::exp(-std::pow((t - 5.02f) / .13f, 2.f)));
}

/** 6.0: two rings land on the phone, each with the hands its clock had when it left. */
void listen(const Brush& b, const Land& land, const Words& words, float t) {
  View v; v.t = t; v.gap = {520, 420}; v.gapSize = 520; v.cam = {540, 900 - 6 * (t - 6)}; v.zoom = 1.04f; v.thick = 1.1f;
  const P2 clock[2] = {{236, 640}, {846, 372}}; const float R[2] = {74, 56};
  const float leave[2] = {5.98f, 7.18f}, land_[2] = {6.86f, 8.08f}, stretch[2] = {7.35f, 8.45f};
  for (int i = 0; i < 2; ++i) for (int k = 0; k < 3; ++k) v.shells.push_back({clock[i], 420 * (t - leave[i] + 1.24f * float(k)), CLOCK[i], .30f});
  behind(b, v, land);
  const P2 at{540, 1012}; const float size = 306, turn = -.035f; const float c = std::cos(turn), s = std::sin(turn);
  const P2 dial{at.x + (DIAL.x * c - DIAL.y * s) * size, at.y + (DIAL.x * s + DIAL.y * c) * size};
  Screen p; p.dial = true; p.t = t;
  p.hand = -1.02f + .56f * (std::min(t, land_[1]) - 6.0f);
  const float handAt[2] = {-1.02f + .56f * (land_[0] - 6.0f), -1.02f + .56f * (land_[1] - 6.0f)}; const float late[2] = {.25f, .66f};
  for (int i = 0; i < 2; ++i) { p.late[i] = late[i]; p.stamp[i] = handAt[i] - late[i]; p.glow[i] = ease(land_[i] - .03f, land_[i] + .10f, t) * (1.0f + .5f * std::exp(-(t - land_[i]) * 5)); }
  for (int i = 0; i < 2; ++i) clockSat(b, clock[i], R[i] * (1 + .07f * std::exp(-std::max(0.f, t - leave[i]) * 6)), i, (p.stamp[i] + .56f * (t - land_[i])) / (2 * PI) + (i ? .02f : 0), t, i ? .2f : -.22f, t > leave[i] ? 1.1f : .75f);
  Light l; l.lamp = {860, 1240}; l.reach = 420; l.lampPower = .85f; l.night = {.17f, .22f, .33f};
  for (int i = 0; i < 2; ++i) l.ring = l.ring + CLOCK[i] * (.5f * std::exp(-std::pow((t - land_[i]) / .12f, 2.f)));
  phone(b, at, size, turn, p, 0, l, words);
  for (int i = 0; i < 2; ++i) {
    // On its way: the ring, and the hands as they stood when it left.
    float q = (t - leave[i]) / (land_[i] - leave[i]);
    if (q > 0 && q < 1.12f) {
      float e = clamp01(q); e = e * e * (3 - 2 * e) * .55f + e * .45f; P2 m = lerp(clock[i], dial, e); m.x += (i ? -1.f : 1.f) * 34 * std::sin(e * PI);
      float r = lerp(R[i], size * (i ? .335f : .235f), e), fade = std::min(1.f, q * 7) * (q > 1 ? 1 - (q - 1) / .12f : 1.f);
      b.fill(m.x - r - 60, m.y - r - 60, m.x + r + 60, m.y + r + 60, [&](F x, F y, V3& col, F& a) {
        F ring = ripple(x, y, m, r, 4.2f, uneven(x, y, 4), F(.9f) + noise2(x * F(.02f), y * F(.02f), 62) * F(.5f));
        F hand = limb(x, y, m, {m.x + r * .86f * std::sin(p.stamp[i]), m.y - r * .86f * std::cos(p.stamp[i])}, 4.2f, 2.2f), hour = limb(x, y, m, {m.x + r * .48f * std::sin(p.stamp[i] + 2.2f), m.y - r * .48f * std::cos(p.stamp[i] + 2.2f)}, 4.6f, 3.f);
        F ink = F(1.f) - smooth(F(-.6f), F(1.2f), hand), ink2 = (F(1.f) - smooth(F(-.6f), F(1.2f), hour)) * F(q < .9f ? 1.f : std::max(0.f, (1 - q) * 10));
        F d = vsqrt(sq(x - F(m.x)) + sq(y - F(m.y))), veil = smooth(F(r), F(r * .5f), d) * F(.05f) + (F(1.f) - smooth(F(r - 3), F(r), d)) * F(.05f);
        a = vmin(ring + vmax(ink, ink2) + veil, 1.6f) * F(fade); col = wide(CLOCK[i]) * F(1.7f);
      }, 1);
      b.light(m.x, m.y, r * 1.2f, CLOCK[i], .14f * fade);
    }
    // The sliver stretches into a line back to its clock: the wider, the longer.
    float g = ease(stretch[i], stretch[i] + .50f, t);
    if (g > 0) {
      float mid = p.stamp[i] + p.late[i] * .5f + turn, rr = size * (i ? .335f : .235f);
      P2 from{dial.x + rr * std::sin(mid), dial.y - rr * std::cos(mid)}, way = clock[i] - from; way = way * (1 / len(way)); P2 end = clock[i] - way * (R[i] * 1.25f), to = lerp(from, end, g);
      const float wide0 = size * (i ? .30f : .21f) * p.late[i] * .42f;
      b.fill(std::min(from.x, to.x) - 60, std::min(from.y, to.y) - 60, std::max(from.x, to.x) + 60, std::max(from.y, to.y) + 60, [&](F x, F y, V3& col, F& a) {
        F dx = x - F(from.x), dy = y - F(from.y), u = dx * F(way.x) + dy * F(way.y), n = vabs(dy * F(way.x) - dx * F(way.y)); float L = len(to - from);
        F w = F(3.4f) + F(wide0) * vexp(-vmax(u, 0.f) * F(1 / 34.f)), on = smooth(F(-3.f), F(3.f), u) * (F(1.f) - smooth(F(L - 5), F(L + 2), u));
        F mark = fract(u * F(1 / 46.f)); F notch = (F(1.f) - smooth(F(1.2f), F(2.4f), vmin(mark, F(1.f) - mark) * F(46.f))) * (F(1.f) - smooth(F(9.f), F(11.f), n)) * smooth(F(40.f), F(60.f), u);
        a = vmin((F(1.f) - smooth(w - F(1.4f), w + F(1.4f), n)) + notch + vexp(-n * F(1 / 9.f)) * F(.20f), 1.1f) * on; col = wide(CLOCK[i]) * F(1.55f);
      }, 1);
      b.light(to.x, to.y, 24, CLOCK[i], (1 - ease(stretch[i] + .5f, stretch[i] + .9f, t)) * 1.2f);
    }
  }
}

/** 9.15: the circles on the hills from above: anywhere on one, a small triangle of three, one point of four; then down through that point. */
void find(const Brush& b, float t) {
  Fix f;
  auto out = [&](float a, float z) { float q = clamp01((t - a) / (z - a)); return q >= 1 ? 1.f : 1 - (1 - q) * (1 - q) * (1 - .35f * q); };
  f.grown[0] = t > 9.2f ? out(9.2f, 10.02f) : 0; f.grown[1] = t > 10.12f ? out(10.12f, 10.78f) : 0; f.grown[2] = t > 10.80f ? out(10.80f, 11.36f) : 0; f.grown[3] = t > 11.50f ? out(11.50f, 11.98f) : 0;
  // All of them were wrong by the same step. They lean back, then snap, and settle.
  float s = t - 12.30f;
  f.off = 56 * (1 + .16f * ease(12.02f, 12.24f, t)); if (s > -.06f) f.off = s < 0 ? 65 * (1 - ease(-.06f, 0, s)) : -9 * std::exp(-s * 11) * std::sin(s * 42);
  f.small = ease(11.30f, 11.50f, t) * (1 - ease(12.22f, 12.30f, t));
  f.maybe[0] = clamp01((t - 9.95f) / .55f) * (1 - ease(10.62f, 10.85f, t)); f.maybe[1] = ease(10.68f, 10.86f, t) * (1 - ease(11.95f, 12.2f, t)); f.maybe[2] = ease(11.18f, 11.34f, t);
  f.flare = s > 0 ? .55f + .9f * std::exp(-s * 5) + .06f * std::sin(t * 17) : 0;
  float q = ease(12.62f, 13.75f, t), zoom = (1 + .05f * ease(9.1f, 12.3f, t)) * std::exp(q * std::log(13.f)); f.fog = q;
  P2 seen = lerp(P2{SPOT.x, SPOT.y}, P2{540, 880}, q);
  chart(b.view(SPOT.x - (seen.x - 540) / zoom, SPOT.y - (seen.y - 960) / zoom, zoom), t, f);
  // Fog rushes past on the way down.
  if (q > 0) b.all([&](F x, F y, V3& c, F& a) {
    F dx = x - F(540.f), dy = y - F(880.f), d = vsqrt(dx * dx + dy * dy), an = vatan2(dy, dx), rush = vexp(F(-q * 3.2f)) * F(1.f);
    F m = fbm2(dx * rush * F(.006f) + F(7.f), dy * rush * F(.006f), 311) * F(.6f) + noise2(an * F(5.f), d * rush * F(.004f), 312) * F(.4f);
    a = sat(smooth(F(.30f), F(.75f), m) * F(1.5f)) * F(std::sin(std::min(1.f, q * 1.05f) * PI * .62f) * .93f) * smooth(F(20.f), F(300.f), d); c = V3(F(.27f), F(.35f), F(.47f)) * (F(.35f) + m * F(1.1f));
  });
}

/** 13.35: back in the fog. The white point was the walker's lamp. */
void lantern(const Brush& b, const Land& land, float t) {
  View v; v.t = t; v.gap = {668, 560}; v.gapSize = 300; v.thick = 1.12f;
  float q = settle(13.05f, 14.7f, t), zoom = lerp(3.0f, 1.30f, q);
  Stride s; s.swing = .10f * std::sin(t * 3.1f); s.breeze = .5f + .5f * std::sin(t * 1.3f); s.phase = .3f; s.step = .1f;
  const P2 man{430, 1336}; const float tall = 300; P2 hang = lampAt(s);
  v.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; v.lampPower = 1.15f; v.lampReach = 170; P2 seen = lerp(P2{540, 880}, P2{560, 1010}, q);
  v.zoom = zoom; v.cam = {v.lamp.x - (seen.x - 540) / zoom, v.lamp.y - (seen.y - 960) / zoom};
  for (int i = 0; i < 4; ++i) v.shells.push_back({{lerp(200, 900, i / 3.f), 420}, 700 * (t - 12.85f - .16f * i), CLOCK[i], .6f});
  behind(b, v, land); ground(b, v, land);
  Brush n = through(b, v, 1);
  Dog d; d.look = lerp(.10f, .95f, ease(13.78f, 14.06f, t)); d.tilt = .2f; d.wag = t * 6; d.tail = .3f; d.lag = .2f * std::sin(t * 3);
  const P2 paws{700, 1346}; treadWalker(n, man, tall, s, v.lamp); treadDog(n, paws, 250, d, v.lamp);
  walker(n, man, tall, s, lightOn(v, {man.x, man.y - 160}, tall, 1.25f));
  dog(n, paws, 250, d, lightOn(v, {700, 1260}, 250, 1.1f));
  tufts(n, v, 386, 490, man.y + 8, 30, 20, 100); tufts(n, v, 612, 796, paws.y + 6, 52, 20, 200);
  fall(n, man, tall, v.lamp); fall(n, paws, 250, v.lamp);
  b.light(seen.x, seen.y, 260, {1, 1, 1}, .9f * (1 - ease(13.35f, 13.95f, t))); 
}

/** A view of the way to the hut, with the four clocks small in the sky and their rings going over everything. */
View way(float t, float power) {
  View v; v.t = t; v.hutland = true; v.gap = {540, 430}; v.gapSize = 520;
  const P2 at[4] = {{210, 560}, {470, 400}, {905, 470}, {700, 620}}; const float every[4] = {1.9f, 2.3f, 2.1f, 2.6f};
  for (int i = 0; i < 4; ++i) for (int k = 0; k < 2; ++k) v.shells.push_back({at[i], 560 * (std::fmod(t + i * .63f, every[i]) + every[i] * float(k)), CLOCK[i], power});
  return v;
}
void clocks(const Brush& b, const View& v, float t, float by) {
  Brush far = through(b, v, .05f); const float R[4] = {46, 34, 40, 26};
  for (int i = 0; i < 4; ++i) clockSat(far, v.shells[size_t(i) * 2].from, R[i] * by, i, .17f * i + t * .05f, t, i & 1 ? .2f : -.22f, .95f);
}

/** 14.2: four bars go out, the dot stays, and around it is nothing. */
void bars(const Brush& b, const Land& land, const Words& words, float t) {
  View v = way(t, .6f); v.hutland = false; v.thick = 1.35f; v.cam = {540, 1010}; v.zoom = 1.08f; v.gapSize = 200;
  behind(b, v, land);
  Screen p; p.t = t; const float out[4] = {15.30f, 15.05f, 14.80f, 14.55f};
  for (int i = 0; i < 4; ++i) p.bars[i] = 1 - ease(out[i], out[i] + .20f, t);
  float beat = t / .62f; p.pulse = beat - std::floor(beat); p.voice = int(beat) % 4;
  Light l; l.lamp = {900, 1240}; l.reach = 520; l.lampPower = .9f; l.night = {.19f, .24f, .35f};
  phone(b, {540, 900 + 5 * std::sin(t * 1.3f)}, lerp(418, 440, ease(14.2f, 16.9f, t)), -.03f + .008f * std::sin(t * .9f), p, 0, l, words);
}

/** 16.95: a foot in the air over ground that nobody has told the map about. */
void blank(const Brush& b, const Land& land, float t) {
  View v = way(t, .7f); v.known = {{70, 1230}, 402, true}; v.zoom = 1.50f + .06f * ease(17, 18.5f, t); v.cam = {478, 1090};
  Stride s; float up = ease(17.35f, 17.72f, t); s.lift = up * (1 + .06f * std::sin(t * 13)); s.lean = -.085f * ease(17.45f, 17.80f, t) + .012f * std::sin(t * 9) * up; s.swing = -.42f * std::exp(-std::max(0.f, t - 17.72f) * 2.2f) * ease(17.5f, 17.72f, t) * std::cos((t - 17.72f) * 7) + .08f * std::sin(t * 3); s.phase = .25f; s.step = .1f; s.breeze = .6f + .4f * std::sin(t * 1.7f);
  const P2 man{424, 1290}; const float tall = 232; P2 hang = lampAt(s); v.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; v.lampPower = 1; v.lampReach = 150;
  behind(b, v, land); clocks(b, v, t, 1); ground(b, v, land);
  Brush n = through(b, v, 1);
  Dog d; d.back = ease(17.62f, 17.92f, t) * (1 + .08f * std::sin(t * 8)); d.look = .92f; d.tilt = -.35f * d.back + .1f; d.lag = -.9f * std::exp(-std::pow((t - 17.75f) / .12f, 2.f)); d.tail = .3f; d.wag = t * 5 * (1 - d.back);
  const P2 paws{296, 1320}; treadWalker(n, man, tall, s, v.lamp); treadDog(n, paws, 190, d, v.lamp);
  walker(n, man, tall, s, lightOn(v, {man.x, man.y - 120}, tall, 1.25f));
  dog(n, paws, 190, d, lightOn(v, {296, 1240}, 190, .55f, 1.2f));
  tufts(n, v, 208, 262, paws.y + 6, 16, 14, 200); tufts(n, v, 386, 416, man.y + 6, 9, 13, 100);
  front(b, v, land);
}

/** 18.5: the thumb on the tab; the page fills, and the hills behind it fill with it. */
void saved(const Brush& b, const Land& land, const Words& words, float t) {
  View v = way(t, .7f); const float tap = 19.12f; float q = settle(tap + .16f, tap + 1.75f, t);
  v.zoom = 1.50f + .04f * (t - 18.5f); v.cam = {742, 1262}; v.known = {{610, 1420}, t < tap + .10f ? -400.f : lerp(60, 1950, q * q * .5f + q * .5f)}; v.glowWindow = 1;
  behind(b, v, land); clocks(b, v, t, .8f); ground(b, v, land);
  Brush n = through(b, v, 1); float lit = ease(tap + .55f, tap + 1.1f, t); n.light(768, 1066, 26, WINDOW, 1.1f * lit); n.light(768, 1066, 90, WINDOW, .40f * lit);
  Screen p; p.t = t; for (float& x : p.bars) x = 0;
  p.tab = 1; p.press = ease(tap - .06f, tap, t) * (1 - ease(tap + .14f, tap + .34f, t)); p.known = t < tap ? 0 : 1.75f * settle(tap, tap + 1.25f, t);
  float beat = t / .62f; p.pulse = beat - std::floor(beat); p.voice = int(beat) % 4;
  float thumb = ease(18.62f, tap, t) * (1 - ease(tap + .28f, tap + .80f, t));
  Light l; l.lamp = {900, 1420}; l.reach = 460; l.lampPower = .9f; l.night = {.19f, .24f, .35f};
  phone(b, {520, 1126 + 5 * std::sin(t * 1.4f) + 5 * p.press + 40 * ease(20.2f, 21.2f, t)}, 336, -.03f, p, thumb, l, words);
}

/**
 * The street that stands where the hill was, right of the seam, and the bank of fog, `broad` across, that brought it and stays to hide the seam.
 * The bank is opaque from the roofs to the ground; only along the way of the dog it thins, where the trodden earth runs into the pavement.
 */
void street(const Brush& s, const View& v, const Land& l, float seam, float broad, float t) {
  Brush b = through(s, v, 1);
  const P2 lamp{716, 872};
  b.fill(seam - broad - 260, 0, LEFT + WIDE, 1920, [&](F x, F y, V3& c, F& a) {
    F m = mist(x, y, t * 2.2f, 321, .8f), torn = fbm2(x * F(.0125f) - F(t * .30f), y * F(.0105f) + F(t * .16f), 324) - F(.5f), edge = x - F(seam), swell = vsin(y * F(.0105f) + F(t * .5f)) * F(16.f);
    V3 alb; F cov; sample(l.street, x - F(LEFT), y, alb, cov);
    // On the walls a ring is nearly as wide as in the sky behind the roofs; from the foot of the walls it runs out toward us over the ground.
    V3 line, after; flow(v.shells, smooth(F(1236.f), F(1480.f), y), x, y, line, after);
    F dx = x - F(lamp.x), dy = y - F(lamp.y), q = vexp(-vsqrt(dx * dx + dy * dy + F(2500.f)) * F(1 / 300.f));
    F pool = vexp(-(sq((x - F(lamp.x)) * F(1 / 230.f)) + sq((y - F(1318.f)) * F(1 / 75.f)))) * F(.55f);
    V3 street = alb * (V3(F(.20f), F(.26f), F(.37f)) + wide(LAMP) * (q * F(1.10f) + pool) + line * F(2.2f) + after * F(.7f)) + line * F(.45f);
    // A little ground fog, only in front of the road.
    V3 milk = V3(F(.150f), F(.200f), F(.285f)) * (F(.55f) + m * F(.75f) + torn * F(.55f)) + wide(LAMP) * (q * F(.17f));
    F low = smooth(F(1370.f), F(1560.f), y + (m - F(.5f)) * F(160.f)) * F(.40f);
    street = street * (F(1.f) - low) + (milk + line * F(.5f)) * low;
    F way = vexp(-sq((y - F(1325.f)) * F(1 / 27.f))), here = smooth(F(-30.f) - way * F(50.f), F(30.f) + way * F(50.f), edge) * cov;
    // The bank: a torn outline, an opaque heart, and a top that comes apart in the sky.
    F lean = edge + swell, spill = smooth(F(760.f), F(1290.f), y), left = smooth(F(20.f), F(-20.f), lean);
    F out = vabs(lean) + torn * F(150.f) - left * spill * F(110.f), heart = F(1.f) - smooth(F(broad * .5f - 34), F(broad * .5f + 52) + left * F(110.f), out);
    F top = smooth(F(600.f), F(830.f), y + torn * F(260.f) - left * vabs(edge) * F(.35f)), thick = heart * top * (F(1.f) - way * F(.80f));
    F veil = (F(1.f) - smooth(F(broad * .5f), F(broad * .5f + 190) + left * F(150.f), out)) * (F(.16f) + left * F(.24f)) * top * (F(1.f) - way);
    thick = F(1.f) - (F(1.f) - thick) * (F(1.f) - veil);
    // Premultiplied, the bank in front of the street.
    V3 lay = street * (here * (F(1.f) - thick)) + (milk + after * F(.35f)) * thick;
    a = F(1.f) - (F(1.f) - here) * (F(1.f) - thick); c = lay * (F(1.f) / vmax(a, 1e-3f));
  });
  float on = clamp01((lamp.x - seam - broad * .4f) / 70);
  if (on > 0) {
    Light g; g.lamp = {lamp.x, lamp.y + 10}; g.reach = 160; g.lampPower = .8f; g.night = {.2f, .26f, .38f};
    tread(b, {lamp.x, 1301}, 26, .8f * on, {lamp.x, 0}, 1);
    b.begin(lamp.x - 80, lamp.y - 80, lamp.x + 80, 1330);
    Figure p{b, {lamp.x, 1300}, 430, 0, 1, g};
    auto fade = [&](F, F, V3&, F&) {};
    p.body({-.08f, -1.0f}, {.08f, .02f}, [&](F x, F y) { return smin(smin(limb(x, y, {0, 0}, {0, -.90f}, .016f, .010f), slab(x, y, 0, -.05f, .030f, .06f, .01f), F(.02f)), slab(x, y, 0, -.72f, .055f, .006f, .004f), F(.01f)); }, hex(0x46505e), .014f, 0, fade);
    p.body({-.1f, -1.12f}, {.1f, -.88f}, [&](F x, F y) { return vmin(vmax(vabs(x) - F(.052f) + (y + F(.99f)) * F(.25f), vabs(y + F(.985f)) - F(.065f)), vmax(vabs(x) * F(.8f) + (F(-1.10f) - y), y + F(1.048f))); }, hex(0x46505e), .012f, 0, [&](F x, F y, V3& c, F& self) { F in = smooth(F(0.f), F(-.006f), vmax(vabs(x) - F(.043f) + (y + F(.99f)) * F(.25f), vabs(y + F(.985f)) - F(.054f))); self = sel(in > F(.5f), F(-1.f), F(0.f)); c = mix(c, V3(F(3.6f), F(3.0f), F(2.0f)), in); });
    b.light(lamp.x, lamp.y, 60, LAMP, .9f * on); b.light(lamp.x, lamp.y, 190, LAMP, .15f * on);
  }
}

/** 21.1: on toward the light; on "your street" the fog on the right closes, and opens on a street. */
void walk(const Brush& b, const Land& land, float t) {
  View v = way(t, .95f); v.zoom = 1.16f; v.cam = {548 + 10 * (t - 21), 1080};
  const float phase = (t - 21) * 5.4f;
  Stride s; s.phase = phase; s.step = 1; s.swing = .16f * std::sin(phase - .6f); s.breeze = .5f + .5f * std::sin(t * 1.3f);
  const P2 man{302 + 14 * (t - 21), 1312 - 5 * (t - 21)}; const float tall = 226; P2 hang = lampAt(s); v.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; v.lampPower = 1; v.lampReach = 150;
  behind(b, v, land); clocks(b, v, t, 1); ground(b, v, land);
  Brush n = through(b, v, 1); n.light(768, 1066, 16, WINDOW, 1.1f); n.light(768, 1066, 60, WINDOW, .35f);
  // The bank comes from the right, broad, and by 23.0 it stands narrow at the edge of the first house.
  const float come = ease(21.82f, 22.92f, t), seam = lerp(1500, 474, come), broad = 150 + 210 * std::sin(PI * std::min(1.f, come * 1.02f));
  if (seam < 1420) street(b, v, land, seam, broad, t);
  float go = (t - 21) / 3.5f; const P2 paw{lerp(420, 838, go * go * .4f + go * .6f), 1328};
  Dog d; d.phase = (t - 21) * 9.5f; d.trot = 1; d.look = lerp(.93f, .08f, ease(23.62f, 23.84f, t)); d.tilt = .1f + .06f * std::sin(d.phase * 2); d.lag = .35f * std::sin(d.phase * 2 - .8f); d.tail = .5f; d.wag = t * 11;
  // The street lamp takes over from the walker's as the light the dog stands in.
  const float over = ease(560, 660, paw.x); View near = v; near.lamp = lerp(v.lamp, P2{716, 930}, over);
  Light l = lightOn(near, {paw.x, paw.y - 90}, 200, 1.15f); l.reach = lerp(300, 330, over);
  treadWalker(n, man, tall, s, v.lamp); treadDog(n, paw, 204, d, lerp(v.lamp, P2{716, 930}, over));
  walker(n, man, tall, s, lightOn(v, {man.x, man.y - 120}, tall, 1.25f));
  dog(n, paw, 204, d, l);
  front(b, v, land);
}

/** 24.5: the hut's door opens, and orange light falls on a wet dog. */
void home(const Brush& b, const Land& land, float t) {
  View v = way(t, .5f); v.hutland = false; v.thick = 1.35f; v.zoom = 1.0f + .03f * (t - 24.5f); v.cam = {560, 1082 - 60 * ease(25.9f, 26.9f, t)};
  float open = ease(24.72f, 25.20f, t) * (1 + .05f * std::sin((t - 25.2f) * 9) * std::exp(-std::max(0.f, t - 25.2f) * 5));
  const P2 house{640, 1322}; const float S = 418; const P2 door{house.x + .46f * S, house.y - .34f * S};
  v.lamp = {door.x, door.y + 60}; v.lampPower = 0;
  behind(b, v, land);
  ground(b, v, land);
  Brush n = through(b, v, 1);
  // The ground falls away at both ends of the wall: earth under it, and grass in front of its foot.
  n.fill(house.x - .93f * S, house.y - 8, house.x + .93f * S, house.y + 44, [&](F, F y, V3& c, F& a) { a = F(1.f) - smooth(F(house.y + 26), F(house.y + 44), y); c = V3(F(.012f), F(.019f), F(.018f)); });
  hut(n, house, S, open, 1, t, {.36f, .44f, .60f});
  blades(n, [&](float x) { return house.y + 14 + .00012f * (x - 600) * (x - 600) * .6f; }, house.x - S, door.x - .24f * S, 210, 30, hex(0x0d1512), hex(0x2c3f2e), 7000, .6f, t);
  blades(n, [&](float x) { return house.y + 14 + .00012f * (x - 600) * (x - 600) * .6f; }, door.x + .22f * S, house.x + S, 90, 30, hex(0x0d1512), hex(0x2c3f2e), 7300, .6f, t);
  n.light(house.x - .42f * S, house.y - .50f * S, 150, WINDOW, .28f);
  // Light on the grass: from the window, and a long wedge out of the door.
  n.fill(200, 1300, 1300, 1720, [&](F x, F y, V3& c, F& a) {
    F down = y - F(house.y - 4), z = sat(down * F(1 / 330.f)), blade = F(.45f) + noise2(x * F(.16f), y * F(.03f), 331) * F(1.1f);
    F l = F(door.x - .19f * S) - z * F(330.f), r = F(door.x + .19f * S) + z * F(70.f), soft = F(4.f) + z * F(60.f);
    F wedge = smooth(l - soft, l + soft, x) * (F(1.f) - smooth(r - soft, r + soft, x)) * smooth(F(0.f), F(6.f), down) * vexp(-z * F(2.0f)) * F(open);
    F pane = vexp(-sq((x - F(house.x - .42f * S - 30)) / (F(70.f) + z * F(110.f)))) * smooth(F(0.f), F(30.f), down) * vexp(-z * F(3.2f)) * F(.22f);
    a = F(1.f); c = V3(F(1.0f), F(.40f), F(.10f)) * ((wedge * F(.62f) + pane) * blade);
  }, 1);
  Stride s; s.phase = .4f + 2.2f * (1 - ease(24.3f, 25.0f, t)); s.step = 1 - ease(24.6f, 25.0f, t) * .9f; s.swing = .12f * std::sin(t * 3); s.breeze = .4f; s.lean = .02f;
  const P2 man{196, 1356}; const float tall = 372; P2 hang = lampAt(s);
  Light m; m.lamp = {man.x + hang.x * tall, man.y + hang.y * tall}; m.reach = tall * 1.25f; m.lampPower = .9f;
  m.ring = WINDOW * (.55f * open); m.from = {.96f, -.2f};
  treadWalker(n, man, tall, s, door);
  walker(n, man, tall, s, m);
  float shake = ease(25.28f, 25.42f, t) * (1 - ease(25.98f, 26.25f, t));
  Dog d; d.wet = 1; d.shake = shake > .01f ? (t - 25.28f) * 58 : 0; d.look = lerp(.93f, .10f, ease(26.2f, 26.42f, t)); d.tilt = .25f * (1 - shake) - .15f * shake; d.lag = shake * .8f * std::sin((t - 25.28f) * 58 - 1.1f); d.tail = .35f; d.wag = t * 9 + shake * std::sin(t * 60); d.blink = shake > .3f ? 1 : 0;
  const P2 paws{602, 1392}; Light w; w.lamp = {door.x - 10, door.y + 70}; w.warm = {1.0f, .52f, .18f}; w.reach = 520; w.lampPower = .25f + 2.0f * open; w.night = {.15f, .20f, .31f};
  treadDog(n, paws, 330, d, {door.x + 40, door.y});
  dog(n, paws, 330, d, w);
  View by = v; by.lampPower = .30f * open; tufts(n, by, 100, 330, man.y + 9, 48, 24, 100, .62f); tufts(n, by, 400, 800, paws.y + 7, 76, 24, 200, .62f);
  fall(n, paws, 330, door);
  // Drops fly off in fans and catch the light of the door.
  for (int i = 0; i < 150; ++i) {
    float born = 25.34f + .62f * rnd(i, 341), age = t - born; if (age < 0 || age > .55f) continue;
    float an = (rnd(i, 342) - .5f) * 2.7f - PI / 2, sp = 340 + 520 * rnd(i, 343); P2 o{paws.x - 110 + 250 * rnd(i, 344), paws.y - 120 - 90 * rnd(i, 345)};
    P2 vel{std::cos(an) * sp, std::sin(an) * sp + 1500 * age}; P2 p = o + P2{std::cos(an) * sp * age, std::sin(an) * sp * age + 750 * age * age};
    float warm = .5f + .5f * clamp01((p.x - 420) / 400), fade = 1 - age / .55f;
    n.dab(p.x, p.y, 1.8f + len(vel) * .0022f, 1.7f, std::atan2(vel.y, vel.x), lerp(P3{.6f, .75f, 1.f}, P3{2.6f, 1.25f, .45f}, warm), .85f * fade, 1);
  }
  front(b, v, land);
}

/** 26.4: up through the fog, and it is a calm sea with one lit window. */
void last(const Brush& b, float t) { float q = settle(26.1f, 28.8f, t); sea(b.view(540, 960 + 70 * (1 - q), 1.10f - .10f * q), t, t - 26.32f + 1.18f, q); }

/** One shot by its number. */
void shot(const Brush& b, const Land& l, const Words& w, int n, float t) {
  switch (n) {
    case 0: hook(b, l, t); break;
    case 1: rise(b, t); break;
    case 2: listen(b, l, w, t); break;
    case 3: find(b, t); break;
    case 4: lantern(b, l, t); break;
    case 5: bars(b, l, w, t); break;
    case 6: blank(b, l, t); break;
    case 7: saved(b, l, w, t); break;
    case 8: walk(b, l, t); break;
    case 9: home(b, l, t); break;
    default: last(b, t);
  }
}
/** When each shot has taken over from the one before, and how long the fog between them takes. */
constexpr float CUT[] = {0, 2.95f, 6.05f, 9.22f, 13.75f, 14.40f, 17.0f, 18.62f, 21.2f, 24.62f, 26.62f, 99};
constexpr float WASH[] = {0, .42f, .30f, .26f, .42f, .30f, .24f, .22f, .30f, .36f, .46f, 0};

/** One frame of the film, in linear light. */
void scene(const Brush& b, const Land& l, const Words& w, float t) {
  int n = 0;
  while (t >= CUT[n + 1]) ++n;
  shot(b, l, w, n, t);
  float left = CUT[n + 1] - t;
  if (left >= WASH[n + 1]) return;
  // Every change goes through a breath of fog.
  const float q = 1 - left / WASH[n + 1];
  thread_local std::unique_ptr<Sheet> other;
  if (!other || other->w != b.s.w) other = std::make_unique<Sheet>(1080, 1920, b.s.S);
  Brush o(*other, b.top, b.bottom);
  shot(o, l, w, n + 1, t);
  auto veil = [&](F x, F y) { return fbm2(x * F(.0021f) - F(t * .35f), y * F(.0032f) + F(t * .5f), 351); };
  b.all([&](F x, F y, V3& c, F& a) { F skip; sample(*other, x, y, c, skip); a = smooth(F(-.30f), F(.30f), F(q * 1.5f - .75f) + (veil(x, y) - F(.5f)) * F(.9f)); });
  b.all([&](F x, F y, V3& c, F& a) { F m = veil(x, y); a = sat(F(.35f) + m) * F(.72f * std::sin(q * PI)); c = V3(F(.20f), F(.265f), F(.37f)) * (F(.45f) + m * F(1.0f)); });
}

int main(int count, char** words) {
  float scale = count > 1 ? float(std::atof(words[1])) : 1;
  std::vector<float> times;
  if (count > 4 && !std::strcmp(words[2], "from")) for (int i = 0; i < std::atoi(words[4]); ++i) times.push_back(float(std::atoi(words[3]) + i) / 30.f);
  else for (int i = 2; i < count; ++i) times.push_back(float(std::atof(words[i])));
  auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
  double start = now();
  Land land(scale);
  Words tab(std::getenv("WORDS") ? std::getenv("WORDS") : "words.bin");
  std::fprintf(stderr, "land %.1f s\n", now() - start);
  Sheet sheet(1080, 1920, scale);
  Lens lens;
  std::vector<unsigned char> bytes;
  for (float t : times) {
    double from = now();
    bands(sheet, [&](const Brush& b) { scene(b, land, tab, t); });
    lens.develop(sheet, bytes, int(t * 30 + .5f));
    std::fwrite(bytes.data(), 1, bytes.size(), stdout);
    if (times.size() < 40) std::fprintf(stderr, "%.2f: %.2f s\n", t, now() - from);
  }
}
