/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The bottom of the sea got up last night: ten shots, cut to the voice. `run.sh` builds it and paints frames. */
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "sea.h"

/** When each shot begins. */
constexpr float ROOM = 3.0f, SECOND = 5.62f, WALL = 8.95f, COLOR = 11.40f, DAY = 15.15f, RIDE = 18.60f, ALIVE = 21.62f, LOOK = 23.88f, DAWN = 27.72f, END = 30.6f;

/** When the hand leaves the rail to greet. */
constexpr float GREET = 24.95f;

/** The day's motion: the crowd sinks from the light, and at dusk most of it pours up. */
Drifts::Tide tide(float t) {
  const float q = t - DAY, rise = std::max(0.f, q - 2.05f);
  return {900 * ease(.15f, 1.6f, q) - 1500 * rise * rise * (1 - .1f * rise), lerp(-.75f * ease(0, .5f, q) * (1 - ease(1.2f, 2.0f, q)), 1.15f, ease(2.0f, 2.5f, q)), q * 60 + 90 * rise};
}

Lamp living() { Lamp l; l.above = {.045f, .125f, .20f}; l.below = {.006f, .022f, .050f}; l.keyColor = {.17f, .30f, .42f}; l.pearls = .95f; return l; }

/** A small animal or a large one: where it is and how big. */
struct Spot { float x, y, size; };
Rod rod(const Pose& p) { Fish f(p, Lamp{}); return {f.screen(.03f, 0), f.screen(.95f, 0), .15f * p.length}; }
/** A jelly's bell and its arms. */
void rods(std::vector<Rod>& to, const Spot& s) { to.push_back({{s.x - .45f * s.size, s.y}, {s.x + .45f * s.size, s.y}, .66f * s.size}); to.push_back({{s.x, s.y + .3f * s.size}, {s.x, s.y + 1.2f * s.size}, .34f * s.size}); }
Rod rod(const Spot& s, float nose) { P2 at{s.x, s.y}, tail{std::cos(nose), std::sin(nose)}; return {at + tail * (-.42f * s.size), at + tail * (.52f * s.size), .15f * s.size}; }

/** The shot in which color comes in: the crowd's motion and the three who pass on their own words. */
Crowd::Flow metFlow(float t) { return {t * 34, .10f, t * 95}; }
/** The first eye is this fish's; the lens falls back from it until the whole animal is in the picture, then it swims off. */
Pose metFish(float t) {
  const float q = t - COLOR;
  Pose p; p.length = lerp(1980, 880, ease(-.05f, 1.35f, q)); p.beat = t * 7.5f; p.turn = .10f + .16f * std::sin(q * 1.4f); p.bank = .10f; p.swing = lerp(.5f, 1.1f, ease(0, 1, q)); p.nose = lerp(0, .10f, ease(.3f, 1.2f, q));
  float ex = lerp(Eyes::HX, 236, ease(.1f, 1.35f, q)) - 900 * std::pow(std::max(0.f, q - 1.55f), 2.f), ey = lerp(Eyes::HY, 700, ease(.1f, 1.35f, q)) - 90 * std::max(0.f, q - 1.5f);
  Fish probe({0, 0, p.length, p.nose, false, p.turn, p.bank}, Lamp{}); P2 e = probe.screen(.086f, .026f, .045f); p.x = ex - e.x; p.y = ey - e.y;
  return p;
}
Spot metSquid(float t) { const float q = t - 12.62f; return {lerp(1420, -520, clamp01(q / 1.75f)), lerp(1330, 560, ease(-.1f, 1.7f, q)), 860 + 60 * std::sin(6.2f * q + 1)}; }
Spot metJelly(float t) { const float q = t - 13.12f; return {620 + 30 * std::sin(t), lerp(2250, 800, settle(0, 1.6f, q)) - 45 * std::max(0.f, q - 1.2f), 330}; }
Spot metSmallJelly(float t, int i) { return {1080 * rnd(i, 111) + 30 * drift(t, i), 300 + 1300 * rnd(i, 112) - 30 * (t - COLOR), 26 + 34 * rnd(i, 113)}; }
Spot metSmallSquid(float t, int i) { const float q = t - COLOR; return {1250 * rnd(i, 115) - 60 * q * (1 + rnd(i, 117)), 380 + 1250 * rnd(i, 116) - 30 * q, 120 + 60 * rnd(i, 118)}; }
std::vector<Rod> metGuests(float t) {
  std::vector<Rod> all;
  if (t > COLOR + .7f) all.push_back(rod(metFish(t)));
  if (t > 12.62f && t < 14.62f) all.push_back(rod(metSquid(t), .36f));
  if (t > 13.12f) rods(all, metJelly(t));
  for (int i = 0; i < 5; ++i) rods(all, metSmallJelly(t, i));
  for (int i = 0; i < 4; ++i) all.push_back(rod(metSmallSquid(t, i), .25f));
  return all;
}

/** The ride up: the crowd's motion, the fish beside us, and the boat's window far above. */
Crowd::Flow rideFlow(float t) { return {-(560 * (t - RIDE) + 250), .95f, 30 * std::sin(t)}; }
Pose rideFish(float t) {
  const float q = t - RIDE;
  Pose p; p.right = true; p.length = 1040 + 40 * std::sin(q * .9f); p.x = 500 + 18 * std::sin(q * 1.3f); p.y = 900 + 24 * std::sin(q * 1.7f + 1) - 14 * q; p.nose = .62f + .05f * std::sin(q * 1.9f); p.beat = t * 8.5f; p.turn = .24f + .10f * std::sin(q * 1.1f); p.bank = .10f + .05f * std::sin(q * 1.6f); p.swing = 1.2f;
  return p;
}
P2 rideLamp(float t) { return {700 + 6 * std::sin(t * 3), lerp(330, 372, ease(0, 3, t - RIDE))}; }
Spot rideJelly(float t, int i) { float v = rnd(i, 122) + (.09f + .07f * rnd(i, 123)) * (t - RIDE); return {120 + 860 * rnd(i, 121), -150 + 2200 * (v - std::floor(v)), 34 + 26 * rnd(i, 124)}; }
std::vector<Rod> rideGuests(float t) {
  const P2 lamp = rideLamp(t);
  std::vector<Rod> all{rod(rideFish(t)), {lamp, lamp, 80}};
  for (int i = 0; i < 4; ++i) rods(all, rideJelly(t, i));
  return all;
}

struct World {
  Boat boat;
  Room room;
  Eyes eyes;
  School school;
  Floor floor, bottom;
  const Crowd::Shot meet{COLOR, DAY, metFlow, metGuests}, along{RIDE, ALIVE, rideFlow, rideGuests, 9};
  Crowd near{170, .62f, 7.5f, 101, &meet}, ride{260, .75f, 9.f, 201, &along}, lights{2600, 6.f, 26.f, 301}, few{40, 3.6f, 6.f, 401}, haze{170, 3.0f, 7.5f, 501};
  Drifts drifts{tide, DAY, RIDE, 18.35f};
  explicit World(float scale) : school(std::max(140.f, 420 * scale)) {}
};
const P3 AIR = {.003f, .018f, .040f};

/** A ping that left the boat at `t0`: its radius, or -1. */
float ping(float t, float t0, float speed = 1050) { return t < t0 ? -1 : (t - t0) * speed; }

void hook(Sheet& s, World& w, float t) {
  View v; v.t = t; v.far = 1150; v.near = 2560; v.base = .46f;
  v.heave = 1.35f * settle(.42f, 2.3f, t) * ease(.36f, 1.3f, t) - .10f * bump((t - .42f) / .16f) + .05f * std::sin(t * 2.2f) * ease(1.6f, 2.2f, t);
  v.lift = 300 * ease(1.1f, 3.4f, t); v.ring[0] = ping(t + .22f, 0, 1450); v.ring[1] = ping(t, 1.75f, 1200);
  w.floor.pose(v);
  bands(s, [&](const Brush& b) { slice(b, v, w.boat, w.floor, nullptr, nullptr); snow(b, t, 0, 130, {.2f, .6f, .38f}, .5f, 480); trace(b, t, .55f); });
}
void second(Sheet& s, World& w, float t) {
  float q = t - SECOND, sink = 470 * ease(.5f, 3.2f, q) + 26 * q;
  View deep; deep.t = t; deep.far = 1560; deep.near = 2900; deep.base = .24f; deep.dim = .55f; deep.sink = sink * .55f; deep.relief = .8f;
  View v; v.t = t; v.sink = sink; v.base = .30f; v.edge = .72f; v.relief = .75f;
  float up = 60 * std::floor(q / .78f) + 60 * settle(0, .3f, std::fmod(q, .78f)); up += 200 * ease(2.2f, 3.3f, q);
  v.far = 1240 - up * .9f; v.near = 1780 - up * .4f + 500 * ease(1.6f, 3.3f, q);
  for (int i = 0; i < 3; ++i) { float at = -.35f + .78f * i; v.ring[i] = ping(q, at, 1500); if (v.ring[i] > 2600) v.ring[i] = -1; deep.ring[i] = v.ring[i] > 0 ? v.ring[i] * .9f : -1; }
  w.bottom.pose(deep); w.floor.pose(v);
  bands(s, [&](const Brush& b) { slice(b, v, w.boat, w.floor, &w.bottom, &deep); snow(b, t, -sink * 1.4f, 170, {.2f, .6f, .38f}, .55f, -50); trace(b, t, .55f); });
}
void wall(Sheet& s, World& w, float t) {
  float zoom = lerp(.62f, 1.0f, settle(WALL, WALL + .9f, t)) + .137f * ease(9.7f, COLOR, t);
  bands(s, [&](const Brush& b) { w.eyes.draw(b, t, zoom, 9.42f, 9.98f, 10.38f, -1); trace(b, t, .42f); });
}

void color(Sheet& s, World& w, float t) {
  const float q = t - COLOR, out = q < .75f ? 90 + 1900 * ease(-.12f, .72f, q) : 9e9f;
  const float ring = t > 11.75f && t < 13.4f ? (t - 11.75f) * 2100 + 500 : t > 14.05f ? (t - 14.05f) * 2300 + 500 : -1;
  auto echo = [&](float x, float y) { if (ring < 0) return 0.f; float d = (std::hypot(x - 540, y + 900) - ring) / 70; return d < 0 ? std::exp(d * .35f) : std::exp(-d * d * 4); };
  Pose p = metFish(t); p.ring = echo(p.x, p.y); p.lid = .95f * bump((q - .62f) / .07f); p.lookX = -.3f * ease(1, 1.4f, q);
  const float sq0 = t - 12.62f, j0 = t - 13.12f; const Spot glass = metSquid(t), bell = metJelly(t); const Crowd::Flow flow = metFlow(t);
  bands(s, [&](const Brush& b) {
    water(b, t, t * 30, 0, 0, 1.15f);
    w.lights.draw(b, w.school, t, t * 60, .1f, t * 40, {.8f, 1.f, 1.1f}, AIR, .7f, ring);
    w.near.draw(b, w.school, t, flow.scroll, flow.nose, flow.go, {.34f, .47f, .60f}, AIR, 1, ring, -900, 1.05f);
    for (int i = 0; i < 5; ++i) { const Spot s = metSmallJelly(t, i); jelly(b, s.x, s.y, s.size, .2f * drift(t * .4f, i + 7), t * 3 + i * 2, living(), echo(s.x, s.y) * 2); }
    for (int i = 0; i < 4; ++i) { const Spot s = metSmallSquid(t, i); squid(b, s.x, s.y, s.size, .25f, false, t * 5 + i * 2, living(), echo(s.x, s.y)); }
    Fish(p, living()).draw(b);
    if (sq0 > 0 && sq0 < 2) squid(b, glass.x, glass.y, glass.size, .36f, false, 6.2f * sq0 + 1, living(), echo(glass.x, glass.y));
    if (j0 > 0) jelly(b, bell.x, bell.y, bell.size, .10f * std::sin(t * 1.3f), t * 3.4f, living(), echo(bell.x, bell.y));
    if (ring > 0) b.all([&](F x, F y, V3& c, F& a) { F e = vsqrt(sq(x - F(540.f)) + sq(y + F(900.f))) - F(ring); c = V3(F(.32f), F(.85f), F(.80f)); a = vexp(-sq(e * F(1 / 3.2f))) * F(.75f) + sel(e < F(0.f), vexp(e * F(1 / 90.f)), F(0.f)) * F(.09f); }, 1);
    snow(b, t, t * 30, 190, {.35f, .65f, .8f}, .55f);
    if (out < 4000) w.eyes.draw(b, t, 1.137f, 0, 0, 0, out);
  });
}
void day(Sheet& s, World& w, float t) {
  const float q = t - DAY, sun = ease(-.1f, .55f, q) * (1 - ease(1.9f, 2.45f, q)), dusk = ease(1.15f, 1.8f, q), hide = ease(.15f, 1.6f, q), rise = std::max(0.f, q - 2.05f);
  const Drifts::Tide flow = tide(t); const float scroll = flow.scroll, pitch = flow.nose;
  P3 tint = lerp(lerp(P3{.34f, .47f, .60f}, P3{.42f, .62f, .60f}, sun), P3{.62f, .36f, .24f}, sun * dusk), air = lerp(AIR, lerp(P3{.010f, .075f, .10f}, P3{.09f, .045f, .03f}, dusk), sun);
  bands(s, [&](const Brush& b) {
    water(b, t, scroll * .5f, sun, dusk, 1.1f);
    hunter(b, lerp(-560, 1700, ease(-.35f, 2.5f, q)), 470 + 60 * std::sin(q * 1.5f), 1120, -.05f + .06f * std::cos(q * 1.5f), t * 6, lerp(P3{.003f, .022f, .030f}, P3{.030f, .012f, .012f}, dusk), .93f * ease(0, .25f, sun), .007f);
    w.lights.draw(b, w.school, t, scroll * 1.2f, pitch, t * 40, tint, air, .5f + .4f * (1 - sun));
    w.few.draw(b, w.school, t, 160 * hide + t * 14, -.05f, t * 50, tint * .8f, air, .8f, -1, 0, 0, 1, 3);
    w.haze.draw(b, w.school, t, scroll, pitch, flow.go, tint, air, 1, -1, 0, 0, 1 + .6f * (rise > 0), 3); w.drifts.draw(b, w.school, t, flow, tint, air, 1 + .6f * (rise > 0));
    snow(b, t, scroll * .8f, 160, lerp(P3{.4f, .7f, .7f}, P3{.8f, .5f, .3f}, dusk), .5f, -50, rise > .1f ? -60 * std::min(rise, 1.f) : 0);
  });
}
void ride(Sheet& s, World& w, float t) {
  const float q = t - RIDE, up = ease(0, 3, q), ax = rideLamp(t).x, ay = rideLamp(t).y, ar = lerp(3.2f, 9.5f, up * up);
  const Crowd::Flow flow = rideFlow(t); const float scroll = flow.scroll; Pose p = rideFish(t);
  p.lookX = lerp(.0f, -.45f, ease(1.3f, 1.55f, q)); p.lookY = lerp(-.1f, .4f, ease(1.3f, 1.55f, q)); p.amber = .75f * ease(1.4f, 2.6f, q); p.lid = bump((q - .75f) / .075f);
  Lamp l = living(); l.side = {.5f, .85f, .15f}; l.sideColor = P3{.30f, .115f, .02f} * (up * .8f);
  bands(s, [&](const Brush& b) {
    water(b, t, scroll * .5f, 0, 0, 1.25f);
    b.light(540, 250, 620, {.012f, .055f, .075f}, 1);
    w.lights.draw(b, w.school, t, scroll * 1.3f, 1.1f, 0, {1.f, 1.15f, 1.25f}, AIR, .95f);
    b.light(ax, ay, ar * 14, {.9f, .34f, .05f}, .16f + .16f * up); b.light(ax, ay, ar * 4, {1.1f, .45f, .08f}, .5f); b.light(ax, ay, ar, {3.2f, 1.5f, .35f}, 1);
    w.ride.draw(b, w.school, t, scroll, flow.nose, flow.go, {.36f, .50f, .62f}, AIR, 1, -1, 0, 1.1f, 1.3f, .55f);
    b.light(ax, ay, ar, {3.f, 1.35f, .3f}, .7f);
    for (int i = 0; i < 4; ++i) { const Spot s = rideJelly(t, i); jelly(b, s.x, s.y, s.size, 0, t * 3.4f + i, living()); }
    Fish(p, l).draw(b);
    snow(b, t, -scroll * 1.6f, 210, {.4f, .7f, .85f}, .6f, -50, 46);
  });
}
/** The slice in color, and once more at dawn when all of it sinks away. */
View living(float t, float rise) { View v; v.t = t; v.alive = 1; v.base = .95f; v.edge = .80f; v.heave = .35f + .55f * rise; v.lift = 60 + 330 * rise; v.far = 1150; v.near = 2060; return v; }
/** The nearest of the floor's animals, in a few drifts: neighbors share one side and nearly one slope. */
void swimmers(const Brush& b, const World& w, float t, float climb, float drop, float nose, float dim) {
  for (int i = 0; i < 300; ++i) {
    float u = rnd(i, 131), k = (i + .8f * rnd(i, 132)) / 300, x = -40 + 1160 * u + 20 * drift(t, i), y = lerp(860, 1880, std::pow(k, .75f)) + (1 - bump((x - 580) / 330)) * 170 - climb + drop * (.7f + .6f * rnd(i, 135)) + 14 * drift(t * .9f, i + 40), L = lerp(24, 112, k * k) * (.8f + .4f * rnd(i, 134));
    w.school.put(b, TURN * drift(t * .5f, i), t * 11 + i * 2.3f, x, y, L, nose + .15f * drift(t * .6f, i + 90), std::sin(u * 6.5f + k * 2.2f + 2.4f) + .12f * (rnd(i, 133) - .5f) > 0, P3{.44f, .58f, .72f} * dim, AIR, .25f, .95f);
  }
}
void alive(Sheet& s, World& w, float t) {
  const float q = t - ALIVE; View v = living(t, ease(-.6f, 2.6f, q)); w.floor.pose(v);
  bands(s, [&](const Brush& b) { slice(b, v, w.boat, w.floor, nullptr, nullptr); swimmers(b, w, t, 113 + 75 * q, 0, .85f, 1); snow(b, t, -90 * q, 150, {.4f, .7f, .9f}, .5f, 480); });
}
void look(Sheet& s, World& w, float t) {
  const float q = t - LOOK, size = 5.1f + .10f * q, BX = 655, BY = 836;
  Pose p; p.right = false; p.length = 960; p.beat = t * 4.2f; p.nose = lerp(.12f, .54f, ease(.15f, 1.05f, q)) + .02f * std::sin(q * 2); p.turn = .20f + .05f * std::sin(q * 1.3f); p.bank = .04f; p.swing = .7f;
  p.x = 520 - 8 * q; p.y = 1225 + 10 * std::sin(q * 1.6f) - 26 * ease(.1f, 1.1f, q); p.lookX = -.12f; p.lookY = .5f * ease(.05f, .35f, q); p.amber = ease(.3f, 1.0f, q); p.lid = bump((q - 2.55f) / .095f) + .8f * bump((q - 3.05f) / .07f);
  Lamp l = living(); l.above = {.05f, .125f, .20f}; l.side = {.25f, 1.f, .30f}; l.sideColor = P3{.62f, .235f, .040f} * ease(0, .8f, q); l.keyColor = {.12f, .22f, .32f};
  const Person who(t - GREET, t);
  bands(s, [&](const Brush& b) {
    // Up through the surface: sky and boat bent by every ripple, then the water's own bright skin, then the dark below.
    b.all([&](F x, F y, V3& c, F& a) {
      a = F(1.f);
      F low = y * F(1 / 800.f), n1 = noise2(x * F(.0042f) + F(t * .45f), y * F(.016f) - F(t * .7f), 621) - F(.5f), n2 = noise2(x * F(.011f) - F(t * .6f), y * F(.044f) + F(t * .9f), 622) - F(.5f), n3 = noise2(x * F(.02f), y * F(.10f) - F(t * 1.6f), 623) - F(.5f);
      F calm = F(1.f) - F(.62f) * vexp(-sq((x - F(290.f)) * F(1 / 150.f)) - sq((y - F(500.f)) * F(1 / 190.f)));  // the water lies still over a face
      F gain = (F(.35f) + F(.9f) * low * low) * calm, wx = x + (n1 * F(30.f) + n2 * F(13.f)) * gain, wy = y + (n1 * F(24.f) + n2 * F(14.f)) * gain;
      V3 sky = mix(V3(F(.006f), F(.012f), F(.040f)), V3(F(.020f), F(.060f), F(.105f)), sat(low));
      F moon = vsqrt(sq(wx - F(250.f)) + sq(wy - F(215.f)));
      sky += V3(F(.62f), F(.74f), F(.88f)) * (F(1.f) - smooth(F(40.f), F(50.f), moon)) * F(.8f) + V3(F(.03f), F(.055f), F(.09f)) * vexp(-moon * F(1 / 170.f));
      V3 q3(0.f); F k(0.f);
      w.boat.at((wx - F(BX)) * F(1 / size), (wy - F(BY)) * F(1 / size), q3, k, .42f, who, 0, 1.15f, {.016f, .04f, .075f});
      sky = sky * (F(1.f) - k) + q3;
      F gx = wx - F(BX + 3 * size), gy = wy - F(BY - 46 * size); sky += V3(F(1.f), F(.38f), F(.06f)) * (vexp(-(gx * gx + gy * gy) * F(1 / 52000.f)) * F(.20f) + vexp(-(gx * gx + gy * gy) * F(1 / 9000.f)) * F(.22f));
      // Facets of the swell seen from under.
      F net = F(1.f) - vabs(n1 * F(2.f) + n2 * F(1.1f)) * F(2.4f), lace = pw(sat(net), 6);
      F path = vexp(-sq((x - F(BX + 10) + n1 * F(120.f)) * F(1 / 150.f)));
      sky += (V3(F(.03f), F(.10f), F(.15f)) + V3(F(.75f), F(.28f), F(.045f)) * path * F(.8f)) * lace * (F(.10f) + F(.75f) * low * low) * calm;
      F s0 = F(846.f) + n1 * F(26.f) + F(9.f) * vsin(x * F(.012f) + F(t * 1.5f)), under = y - s0, d = vmax(under, 0.f);
      F murk = fbm2(x * F(.0028f) + F(t * .04f), y * F(.0024f), 625), beam = noise2((x - F(BX)) / (d * F(.0016f) + F(1.f)) * F(.014f), F(t * .5f), 627);
      V3 sea = mix(V3(F(.0026f), F(.010f), F(.034f)), V3(F(.010f), F(.066f), F(.100f)), vexp(-d * F(1 / 300.f))) * (F(.6f) + F(.8f) * murk);
      F cone = vexp(-sq((x - F(BX + 6)) / (F(95.f) + d * F(.40f)))) * vexp(-d * F(1 / 420.f));
      sea += V3(F(.62f), F(.225f), F(.035f)) * cone * (F(.14f) + F(.30f) * smooth(F(.1f), F(.95f), beam));
      // The keel hangs through the surface.
      F u = (x + n1 * F(16.f) - F(BX)) * F(1 / size), draft = F(17.f) * (F(1.f) - sq((u + F(4.f)) * F(1 / 98.f))) + F(5.f) * smooth(F(-85.f), F(-40.f), u) * (F(1.f) - smooth(F(40.f), F(80.f), u)), kd = (y - F(BY + 6)) * F(1 / size) - draft;
      V3 keel = V3(F(.003f), F(.010f), F(.020f)) + V3(F(.02f), F(.07f), F(.10f)) * vexp(-sq((kd + F(.6f)) * F(.7f))) + V3(F(.05f), F(.018f), F(.003f)) * vexp(kd * F(.2f));
      sea = mix(sea, keel, inside(kd, .45f) * F(.96f));
      // The bright skin of the water, thick where it curves toward us.
      F skin = vexp(-sq(under * F(1 / 7.f))), fold = vexp(-sq((under - F(24.f) + n2 * F(30.f)) * F(1 / 12.f))) * F(.35f);
      c = mix(sky, sea, smooth(F(-3.f), F(3.f), under)) + (V3(F(.10f), F(.26f), F(.34f)) + V3(F(1.2f), F(.45f), F(.075f)) * path) * (skin + fold) * (F(.5f) + n3);
    });
    for (int i = 0; i < 24; ++i) {
      float z = 1.3f + 4 * rnd(i, 141), iz = 1 / z; bool right = rnd(i, 142) > .5f; float x = 1500 * (rnd(i, 143) + (right ? 1 : -1) * t * .035f * (1 + rnd(i, 149))); x -= 1500 * std::floor(x / 1500); x -= 200;
      float y = 1000 + 830 * rnd(i, 144) + 26 * drift(t * .8f, i), dart = drift(t * 1.7f, i + 30);
      if (std::abs(x - 420) < 460 && std::abs(y - 1230) < 230 && z < 2.6f) y += y > 1230 ? 260 : -130;
      if (y < 960) continue;
      w.school.put(b, TURN * dart, t * 9 + i * 2, x, y, 300 * iz, .25f * dart, right, lerp(P3{.36f, .48f, .58f}, P3{.70f, .44f, .27f}, .45f * bump((x - BX) / 260)), AIR, clamp01((z - 1) / 6), 1);
    }
    jelly(b, 905 + 10 * std::sin(t), 1190 - 12 * q, 62, .15f, t * 3, l); jelly(b, 120, 1690 - 14 * q, 90, -.1f, t * 2.8f + 1, l);
    // What they came up to eat: specks that hop, amber where the lamp falls on them; a few drift in front of the fish.
    auto food = [&](int first, int last) {
      for (int i = first; i < last; ++i) {
        float f = t * (1.2f + rnd(i, 151)) + rnd(i, 152), hop = std::floor(f); f -= hop;
        float x = 60 + 1000 * rnd(i, 153) + 22 * (rnd(i + int(hop) * 211, 154) - .5f) * settle(0, .4f, f), y = 910 + 930 * rnd(i, 155) + 10 * f - 18 * settle(0, .3f, f) * rnd(i, 156), r = 1.3f + 2.6f * rnd(i, 157) * rnd(i, 158), way = 6.28f * rnd(i, 159);
        P3 c = lerp(P3{.16f, .34f, .44f}, P3{1.3f, .50f, .085f}, bump((x - BX) / (170 + (y - 850) * .40f)) * std::exp(-(y - 850) / 800));
        b.point(x, y, r, c, .8f, .8f); b.point(x + r * 1.2f * std::cos(way), y + r * 1.2f * std::sin(way), r * .6f, c, .6f, 1); b.light(x, y, r * 2.2f, c, .22f);
      }
    };
    food(0, 230); Fish(p, l).draw(b); food(230, 236);
    snow(b, t, 0, 60, {.35f, .6f, .75f}, .5f, 900);
  });
}
void dawn(Sheet& s, World& w, float t) {
  const float q = t - DAWN, down = ease(.15f, 2.7f, q);
  View v = living(t, 1 - down); v.dawn = ease(-.2f, 2.6f, q) * .85f; v.lift = lerp(390, -1080, down); v.heave *= 1 - .6f * down; v.base = lerp(1.f, .20f, down); v.lamp = 1 - ease(2.28f, 2.42f, q) ;
  w.floor.pose(v);
  Pose p; p.right = false; p.length = lerp(620, 330, ease(.1f, 1.9f, q)); p.beat = t * 9; p.nose = lerp(.30f, -1.05f, ease(.05f, .95f, q)); p.turn = lerp(.45f, -.75f, ease(.05f, 1.1f, q)); p.bank = .06f; p.swing = 1.3f; p.lid = .9f * bump((q - .28f) / .07f);
  p.x = 640 - 150 * ease(.1f, 1.5f, q); p.y = 1090 + 40 * q + 1000 * ease(.5f, 2.6f, q); Lamp l = living(); l.above = lerp(l.above, P3{.12f, .20f, .25f}, v.dawn);
  bands(s, [&](const Brush& b) {
    slice(b, v, w.boat, w.floor, nullptr, nullptr, t - GREET); swimmers(b, w, t, 283, 1050 * down, lerp(.6f, -1.1f, ease(0, .8f, q)), lerp(1, .8f, down));
    Fish(p, l).draw(b);
    // The light that is left on the water once the window is dark.
    b.fill(150, 480, 930, 800, [&](F x, F y, V3& c, F& a) { F n = noise2(x * F(.012f) + F(t * .4f), y * F(.07f) - F(t * .9f), 641); c = V3(F(1.f), F(.46f), F(.12f)); a = vexp(-sq((x - F(545.f)) * F(1 / 210.f)) - sq((y - F(640.f)) * F(1 / 80.f))) * smooth(F(.42f), F(.85f), n) * F(.20f * ease(.1f, .7f, q)); }, 1);
    snow(b, t, 260 * down, 130, {.4f, .65f, .8f}, .5f, 480);
  });
}

int main(int count, char** words) {
  float scale = count > 1 ? float(std::atof(words[1])) : 1;
  std::vector<float> times;
  if (count > 4 && !std::strcmp(words[2], "from")) for (int i = 0; i < std::atoi(words[4]); ++i) times.push_back((std::atoi(words[3]) + i) / 30.f);
  else for (int i = 2; i < count; ++i) times.push_back(float(std::atof(words[i])));
  auto now = [] { return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count(); };
  double start = now();
  static World world(scale);
  std::fprintf(stderr, "world %.1f s\n", now() - start);
  Sheet sheet(1080, 1920, scale);
  std::vector<unsigned char> bytes;
  for (float t : times) {
    double from = now(); float bloom = t < ROOM || t < WALL ? .30f : .20f, exposure = 1.15f;
    if (t < ROOM) hook(sheet, world, t);
    else if (t < SECOND) { bands(sheet, [&](const Brush& b) { world.room.show(b, t, ROOM, 4.75f); trace(b, t, .25f); }); bloom = .16f; exposure = 1.05f; }
    else if (t < WALL) second(sheet, world, t);
    else if (t < COLOR) { wall(sheet, world, t); bloom = .16f; }
    else if (t < DAY) color(sheet, world, t);
    else if (t < RIDE) day(sheet, world, t);
    else if (t < ALIVE) ride(sheet, world, t);
    else if (t < LOOK) alive(sheet, world, t);
    else if (t < DAWN) look(sheet, world, t);
    else dawn(sheet, world, t);
    finish(sheet, bytes, int(t * 30 + .5f), bloom, exposure);
    std::fwrite(bytes.data(), 1, bytes.size(), stdout);
    if (times.size() < 40) std::fprintf(stderr, "%.2f: %.2f s\n", t, now() - from);
  }
}
