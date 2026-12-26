/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * "This traffic jam is a ghost": one ring of road, one toy car, one ghost made of brake light.
 *
 * `traffic.h` moves the cars, `ghost.h` poses the ghost where the speeds are lowest, `painter.h` paints; this file is the story:
 * what each second shows and where the eye is. Writes raw frames to standard output.
 *
 *     film signs.raw scale 0 4.5 12      moments
 *     film signs.raw scale from 0 921    frames in a row
 *     film check                         the tightest gap between two bumpers in every scene
 */
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include "painter.h"

constexpr P2 POST_AT{1.22f, -29.35f};
constexpr float SPACE = AROUND / 22, CRUISE = 3.9f;

/** An eye that turns around a point: `lean` 0 looks straight down, 90 along the ground; `turn` is where it faces, 0 for north. */
struct View { P3 at; float dist, lean, turn; };
inline View go(const View& a, const View& b, float t) { return {lerp(a.at, b.at, t), std::exp(lerp(std::log(a.dist), std::log(b.dist), t)), lerp(a.lean, b.lean, t), lerp(a.turn, b.turn, t)}; }
inline Eye eye_of(const View& v) {
  float l = v.lean * .01745329f, c = std::cos(l), s = std::sin(l); P3 h{std::sin(v.turn), std::cos(v.turn), 0};
  Eye e; e.fwd = h * s + P3{0, 0, -c}; e.up = h * c + P3{0, 0, s}; e.right = {std::cos(v.turn), -std::sin(v.turn), 0}; e.f = 1.539f; e.at = v.at - e.fwd * v.dist;
  return e;
}
inline float bump(float a, float b, float c, float d, float t) { return smooth1(a, b, t) * (1 - smooth1(c, d, t)); }

struct Story {
  Traffic jam, chain, gap, calm;
  float center = 0, front = 0;  // of the even row, and of the first ghost
  int mint = 0;
  // The first ghost: every driver repeats the one ahead `LATE` seconds later and `BACK` meters further back.
  static constexpr float LATE = .7f, BACK = 4.85f, ROUND_TRIP = 22 * LATE;
  static float pace(float t) { float u = t - ROUND_TRIP * std::floor(t / ROUND_TRIP); return 3.975f * (1 - dip(u, .5f, .75f, 1.7f, 1.3f)); }
  static float onset(int j) { return j == 0 ? 7.44f : j == 1 ? 8.50f : 9.36f + .587f * (j - 2); }
  static constexpr float LEAD = 16.70f, WAIT = .95f;
  static float leader(float t) { return 4.6f * (1 - dip(t, LEAD, .75f, 1.5f, 1.4f)); }
  static float careful(float t) { return 4.6f * (1 - .60f * dip(t, 15.75f, 2.0f, 2.2f, 1.8f)); }
  static float give(int j) { return j < 4 ? 0.f : j <= 6 ? 1.f : std::max(0.f, 1 - .16f * (j - 6)); }
  static float calmed(int j, float t) {
    const float d = give(j); if (d <= 0) return CRUISE;
    float on = 19.9f + .52f * (j - 4), hold = 1.1f * d, lost = CRUISE * d * (.35f + hold + .6f), late = on + .7f + hold + 1.0f;
    return CRUISE * (1 - d * dip(t, on, .7f, hold, 1.2f)) + lost / 2.6f * bump(late, late + .8f, late + 2.6f, late + 3.4f, t);
  }

  Story() {
    auto travel = [](float a, float b) { float x = 0; int n = std::max(1, int(std::fabs(b - a) * 600)); for (int i = 0; i < n; ++i) x += pace(lerp(a, b, (i + .5f) / n)); return x * (b - a) / n; };
    std::vector<float> s(22);
    // At the first frame car 6 is about to brake at the lower end of the curve.
    front = 20.f; const float on = -.5f - 6 * LATE;
    for (int i = 0; i < 22; ++i) s[i] = front + 6 * BACK - i * BACK + travel(.5f, -4.f - i * LATE - on);
    jam.build(22, -4, 4, s, [&](int i, float t) { return pace(t - i * LATE - on); });
    for (int i = 0; i < 22; ++i) center += (jam.get(jam.s, i, 3.4f) - CRUISE * 3.4f + i * SPACE) / 22;
    float best = 1e9f;
    for (int i = 0; i < 22; ++i) { float d = std::fabs(std::remainder(even(i, clock(7.4f)) - (3.1416f * RING - 1.f), AROUND)); if (d < best) { best = d; mint = i; } }
    for (int j = 0; j < 22; ++j) s[j] = even(mint, clock(6.5f)) - j * SPACE;
    chain.build(22, 6.5f, 15.6f, s, [&](int j, float t) {
      const float depth[3] = {.42f, .80f, 1}, down[3] = {.55f, .62f, .55f}, hold[3] = {.25f, .55f, 2.1f}, up[3] = {.9f, 1.f, 1.3f};
      return CRUISE * (j < 3 ? 1 - depth[j] * dip(t, onset(j), down[j], hold[j], up[j]) : 1 - dip(t, onset(j), .62f, 2.0f, 1.3f));
    });
    // The row that meets the yellow car: seven cars ahead of it, four behind.
    std::vector<float> g(12); std::vector<char> dark(12, 0); for (int i = 7; i < 12; ++i) dark[i] = 1;
    auto speed = [&](int i, float t) { return i < 7 ? leader(t + WAIT * (6 - i)) : careful(t - .55f * (i - 7)); };
    float yellow = 0, shift = 0;
    for (int round = 0; round < 2; ++round) {
      for (int i = 0; i < 7; ++i) { float x = 0; for (int q = 0; q < 600; ++q) x += leader(14.9f + WAIT * (6 - i) * (q + .5f) / 600) * WAIT * (6 - i) / 600; g[i] = shift + x + 4.85f * (6 - i); }
      for (int i = 7; i < 12; ++i) g[i] = shift + yellow - (i - 7) * 7.3f;
      gap.build(12, 14.9f, 21.6f, g, speed, dark);
      if (!round) { yellow = gap.get(gap.s, 6, 18.9f) - LONG - 9.f - gap.get(gap.s, 7, 18.9f); shift = 3.1416f * RING - 3 - yellow - gap.get(gap.s, 7, 18.9f); }
    }
    std::vector<float> r(21); for (int j = 0; j < 21; ++j) { r[j] = -26 - CRUISE * 3 - j * AROUND / 21; }
    calm.build(21, 19.f, 31.f, r, calmed);
  }
  float even(int i, float t) const { return CRUISE * t + center - i * SPACE; }
  /** The clock of the first scene, which runs back to before the ghost was born. */
  static float clock(float t) { return t - 7.2f * ease(3.35f, 4.35f, t); }

  static P3 paint(int k) {
    static const uint32_t c[7] = {0x86d8b0, 0xf6ead0, 0x7fbdf2, 0x15898d, 0xf2e2c0, 0x8fdcc0, 0x5fa6e6};
    k = ((k % 22) + 22) % 22;
    return hex(k == 15 ? 0xffc21a : c[k % 7]);
  }
  Car car(const Traffic& r, int i, float t, int color) const {
    float s = r.get(r.s, i, t); Car c; c.at = ring_at(s); c.dir = ring_dir(s); c.brake = clamp01(r.get(r.lamp, i, t)); c.pitch = r.get(r.nose, i, t);
    c.squash = clamp01(c.pitch * .9f) * .55f; c.roll = s / .37f; c.paint = paint(color); c.seed = color; return c;
  }

  Scene at(float t) const {
    Scene s; s.t = t; View v{};
    const View whole{{0, -9.f, 0}, 97, 7, 0};
    if (t < 7.02f) {
      float T = clock(t), jammed = 1 - ease(3.4f, 4.25f, t);
      for (int i = 0; i < 22; ++i) {
        Car c = car(jam, i, std::max(T, -3.9f), i - mint); float a = jam.get(jam.s, i, std::max(T, -3.9f)), x = lerp(even(i, T), a, jammed);
        c.at = ring_at(x); c.dir = ring_dir(x); c.roll = x / .37f; c.brake *= smooth1(0, .5f, jammed); c.pitch *= jammed; c.squash *= jammed;
        if (i == 7) c.brake = std::max(c.brake, bump(3.95f, 4.05f, 4.2f, 4.45f, t));
        s.cars.push_back(c);
      }
      float head = front - BACK / LATE * (t < 3.35f ? t : 3.35f) - .3f, k = 1 - ease(3.36f, 4.12f, t);
      if (k > .02f) {
        float lamp = s.cars[7].at.x == 0 ? 0 : lerp(even(7, T), jam.get(jam.s, 7, std::max(T, -3.9f)), jammed) - 2.1f;
        float h = lerp(lamp, head, smooth1(0, 1, k));
        Ghost g = lying(h, std::max(.8f, 17.5f * k), 2.75f * std::pow(k, .6f), t * (t > 3.4f ? -2.f : 1.f), 1);
        float wake = bump(1.85f, 2.15f, 3.2f, 3.4f, t), blink = 1 - bump(.72f, .80f, .84f, .95f, t);
        g.eye[0].open = lerp(.42f * blink, .30f, wake); g.eye[1].open = lerp(.42f * blink, 1.05f, wake);
        g.look_x = lerp(-.3f + .3f * std::sin(t * 1.7f), -.1f, wake); g.look_y = lerp(.55f, -.15f, wake);
        if (t > 3.36f) g.eye[0].open = g.eye[1].open = 1;
        s.ghosts.push_back(g);
      }
      View close{{16.6f + 4.2f * smooth1(-.6f, 3.6f, t), -13.6f + 9.4f * smooth1(-.6f, 3.6f, t), 0}, 37.5f - .8f * t, 13, 0};
      v = go(close, whole, ease(3.4f, 4.75f, t));
      s.signs.push_back({0, {-.4f, .4f}, 27, smooth1(4.35f, 4.7f, t) * (1 - smooth1(6.75f, 7.0f, t)), smooth1(4.3f, 5.1f, t)});
      if (t > 6.2f) v = go(whole, chain_view(t), ease(6.25f, 7.35f, t));
      s.sharp_y = .45f;
    } else if (t < 15.1f) {
      for (int j = 0; j < 22; ++j) s.cars.push_back(car(chain, j, t, j));
      v = t < 7.4f ? go(whole, chain_view(t), ease(6.25f, 7.35f, t)) : go(chain_view(t), {{0, -9.f, 0}, 91, 9, 0}, ease(11.0f, 12.15f, t));
      float on = onset(3), stop = chain.get(chain.s, 3, on), head = stop + BACK - (t - onset(2)) * 4.86f / .587f - .5f;
      if (t > 10.0f) {
        float rear = chain.get(chain.s, 2, std::min(t, 11.6f)) - 2.1f, up = settle(10.05f, 10.55f, t), yawn = bump(10.45f, 10.7f, 11.0f, 11.25f, t);
        P2 o = ring_at(rear - .25f, RING + 1.75f), d = ring_dir(rear), out = ring_at(rear, 1.f); P2 face = P2{-d.x * .75f + out.x * .66f, -d.y * .75f + out.y * .66f};
        Ghost a = sitting(o, face, .12f + 1.50f * up * (1 + .10f * yawn), .30f + .42f * up, t, .75f * yawn);
        a.eye[0].open = a.eye[1].open = lerp(.48f, .0f, yawn); a.mouth.open = 1.05f * yawn; a.mouth.y = a.mouth.y * 1.25f;
        float k = ease(11.15f, 11.95f, t);
        if (k > 0) {
          Ghost b = lying(head, lerp(9, 21, ease(11.2f, 13.2f, t)), 3.6f, t, 1); b.eye[0].open = b.eye[1].open = .62f;
          b.look_y = .6f; float hop = std::sin(6.2831853f * (t - on) / .587f); b.glow = 1.1f + .12f * hop;
          a = melt(a, b, k); a.look_y = .5f * k; a.arm = lerp(a.arm, .3f, k); a.glow = b.glow;
        }
        a.alpha = smooth1(10.0f, 10.25f, t);
        s.ghosts.push_back(a);
      }
      s.arrows = bump(11.9f, 12.2f, 14.75f, 15.05f, t); s.arrow_run = CRUISE * 1.25f * (t - 12) + 4;
      s.tilt_blur = 1; s.sharp_y = t < 11.3f ? .50f : .45f;
    } else if (t < 21.2f) {
      const int color[12] = {1, 3, 2, 0, 4, 1, 2, 15, 0, 3, 1, 2};
      for (int i = 0; i < 12; ++i) s.cars.push_back(car(gap, i, t, color[i]));
      float mine = gap.get(gap.s, 7, t), rest = gap.get(gap.s, 6, 18.5f);
      P2 f = ring_at(mine + 4.6f + 13.f * (1 - ease(15.7f, 17.5f, t)), RING - .3f);
      v = {{f.x, f.y, 0}, 28.5f - 2.f * smooth1(16.5f, 19, t), 15, 0}; s.sharp_y = lerp(.36f, .47f, smooth1(16, 17.5f, t));
      float wall = rest - 2.1f - 2.6f, moving = gap.get(gap.s, 6, LEAD) + 1.4f - (t - LEAD) * 4.85f / WAIT, h = std::max(moving, wall) + .8f * std::exp(-std::fabs(moving - wall) * .8f);
      float fail = ease(19.75f, 21.0f, t), fed = bump(15.75f, 16.35f, 17.5f, 18.6f, t);
      Ghost g = lying(h - 1.6f * fail, lerp(lerp(15, 5.4f, ease(17.5f, 19.1f, t)), 8.5f, fail), lerp(2.45f + .55f * fed - .35f * smooth1(18, 19.2f, t), .9f, fail), t, -1);
      float reach = ease(18.35f, 19.35f, t) * (1 - ease(19.55f, 20.0f, t));
      if (reach > .12f) {
        std::vector<P3> a; float feel = std::sin(t * 9) * .55f * smooth1(18.9f, 19.3f, t);
        for (int j = 0; j <= 18; ++j) { float q = j / 18.f, x = h + 1.2f - (1.2f + 3.5f * reach) * q; P2 p = ring_at(x, RING + .22f * std::sin(q * 5 + t * 2) * q + feel * q * q); a.push_back({p.x, p.y, .45f + .35f * std::sin(q * 3.1f)}); }
        g.arms.push_back(a);
      }
      g.arm = .27f * (1 - .6f * fail);
      // The warm air takes it: up, and off the road.
      for (P3& p : g.body) p = p + P3{-2.8f * fail * fail + .5f * fail * std::sin(p.y * .9f + t * 2), 1.0f * fail, 1.5f * fail};
      for (auto& a : g.arms) for (P3& p : a) p = p + P3{-2.8f * fail * fail, 1.0f * fail, 1.5f * fail};
      for (Patch& p : g.eye) p.at = p.at + P3{-2.8f * fail * fail, 1.0f * fail, 1.5f * fail};
      g.pale = smooth1(19.4f, 20.4f, t); g.alpha = 1 - ease(19.9f, 21.05f, t); g.glow = 1.15f * (1 - fail);
      float blink = 1 - bump(17.55f, 17.62f, 17.68f, 17.8f, t), want = smooth1(18.2f, 18.6f, t), sad = smooth1(19.55f, 19.9f, t);
      g.eye[0].open = g.eye[1].open = lerp(lerp(.48f, .98f, want), .30f, sad) * blink * (1 - .45f * bump(15.8f, 16.0f, 16.5f, 16.8f, t)); g.look_y = -.8f; g.slant = -.35f * sad; g.look_x = .4f * std::sin(t * 5) * want;
      g.mouth.open = std::max(.95f * std::fabs(std::sin((t - 15.7f) * 7)) * bump(15.7f, 15.8f, 16.6f, 16.8f, t), .30f * want * (1 - sad));
      s.ghosts.push_back(g);
    } else {
      for (int j = 0; j < 21; ++j) { Car c = car(calm, j, t, j == 15 ? 5 : j == 0 ? 1 : j); c.beam = lerp(.30f, 1, smooth1(24, 25.4f, t)); if (j == 0) { c.robot = true; c.paint = hex(0xffffff); } if (j == 9) c.paint = hex(0xffc21a); if (t > 25.4f) c.brake = 0; s.cars.push_back(c); }
      const View post{{-.12f, -30.0f, 1.0f}, 10.6f, 67.5f, 0};
      const View high{{0, -14, 0}, 235, 6, 0};
      v = {{-.4f, -8.3f, 0}, 95 - 1.f * (t - 21.2f), 12, 0}; s.robot = s.cars[0].at; s.radar = smooth1(21.3f, 21.7f, t) * (1 - smooth1(24.0f, 24.5f, t));
      v = go(v, high, ease(24.0f, 25.0f, t)); v = go(v, post, ease(24.95f, 25.85f, t)); v.dist *= 1 - .055f * smooth1(25.8f, 30.7f, t);
      s.hour = 1 + .93f * smooth1(23.8f, 24.8f, t) + .07f * smooth1(25.2f, 27, t);
      s.signs.push_back({1, {0, .4f}, 36, smooth1(21.25f, 21.5f, t) * (1 - smooth1(24.1f, 24.6f, t)), 1});
      s.highways = t > 23.9f; s.forecourt = true;
      s.lamp = smooth1(24.6f, 25.2f, t) * (1 - .25f * bump(25.3f, 25.33f, 25.36f, 25.4f, t));
      float J = 4 + (t - 19.9f) / .52f, fade = 1 - ease(22.5f, 23.7f, t);
      if (fade > .01f) {
        float x = calm.get(calm.s, 4, 19.9f) - (AROUND / 21 - CRUISE * .52f) * (J - 4);
        Ghost g = lying(x + 1.2f, lerp(5, 16, fade), 2.8f * std::pow(fade, .4f), t, x > 60 ? -1 : -1);
        g.alpha = std::pow(fade, .6f); g.pale = 1 - fade; g.glow = fade; g.eye[0].open = g.eye[1].open = lerp(.2f, .85f, fade); g.slant = -.4f * (1 - fade); g.look_x = .3f; s.ghosts.push_back(g);
      }
      if (t > 23.9f) ways(s, t);
      const float X = POST_AT.x, Y = POST_AT.y;
      s.lamp_at = {X - 2.0f, Y, 3.75f};
      if (t > 24.2f) {
        float puff = ease(25.62f, 25.95f, t) * (1 + .13f * std::sin((t - 25.95f) * 16) * std::exp(-std::max(0.f, t - 25.95f) * 5)) * (1 - ease(28.12f, 28.62f, t)), look = bump(27.25f, 27.45f, 27.95f, 28.1f, t), shrug = bump(27.94f, 28.12f, 28.27f, 28.48f, t);
        float tremble = puff * .035f * std::sin(t * 21), side = std::sin((t - 27.33f) * 7.9f);
        // Two little hops to the post, smaller each time, before it lies down.
        float walk = smooth1(28.42f, 28.82f, t), small = 1 - .14f * smooth1(28.32f, 28.78f, t), up = .22f * std::fabs(std::sin(walk * 6.2831853f));
        const P2 bed{X - 2.0f + 1.86f * walk, Y - .15f - .42f * walk}, facing = unit2({.12f + .5f * look * side - .24f * walk, -1});
        const float bob = 1 - ease(28.82f, 29.2f, t), tall = (.98f + 1.12f * puff + .05f * std::sin(t * 5) * bob + .12f * shrug) * small, wide = (.52f + .56f * puff + tremble) * small;
        Ghost a = sitting(bed, facing, tall, wide, t, clamp01(puff * (1 - .75f * look) + .10f * std::sin(t * 9) * puff + .45f * shrug));
        float anger = puff * (1 - smooth1(27.25f, 27.45f, t));
        a.slant = .62f * anger - .2f * shrug; a.mean = anger; a.mouth.open = lerp(.12f, .95f + .1f * std::sin(t * 13), anger); a.mouth.x = a.mouth.x * (1 + .55f * anger); a.mouth.y = a.mouth.y * (1 + .25f * anger);
        a.eye[0].open = a.eye[1].open = lerp(lerp(.72f, .74f, anger), .92f, look) * (1 - bump(26.95f, 27.0f, 27.05f, 27.12f, t)); a.look_x = look * side * 1.0f; a.look_y = -.1f;
        for (P3& p : a.body) p.z += up; for (auto& q : a.arms) for (P3& p : q) p.z += up; for (Patch& p : a.eye) { p.at.z += up; p.open = lerp(p.open, .25f, walk); } a.mouth.at.z += up;
        if (t > 28.82f) {
          // It lands, gives, sinks past its bed and comes up again, and pulls its tail around the post after it.
          const float sink = ease(28.84f, 29.20f, t), give = .10f * std::sin((t - 28.82f) * 15) * std::exp(-(t - 28.82f) * 7), breath = .035f * std::sin((t - 29.3f) * 3.6f) * smooth1(29.2f, 29.5f, t);
          Ghost b = nestling(bed, facing, tall * lerp(1, .56f, sink) * (1 - give + breath), wide * (1 + .02f * sink + .5f * give + .3f * breath), t, {X, Y}, sink, ease(28.90f, 29.42f, t));
          const float lids = 1 - smooth1(28.82f, 29.08f, t); for (Patch& p : b.eye) p.open = .25f * lids;
          b.mouth.open = lerp(.12f, .30f + 3 * breath, sink); b.slant = a.slant * (1 - sink); b.mean = 0; b.look_y = a.look_y; b.look_x = a.look_x; a = b;
        }
        const float dawn = smooth1(24.2f, 24.95f, t); a.glow = .55f * dawn; a.alpha = .97f * dawn; s.ghosts.push_back(a);
      }
      s.signs.push_back({2, {-.20f, -32.05f}, 4.5f, smooth1(28.05f, 28.2f, t), smooth1(28.0f, 28.85f, t), 1.3f});
      s.tilt_blur = 1 - .85f * smooth1(25.2f, 25.7f, t); s.sharp_y = t > 25.6f ? .52f : .45f;
    }
    s.eye = eye_of(v);
    float flat = smooth1(30, 60, v.lean); P3 fore{std::sin(v.turn), std::cos(v.turn), 0};
    if (v.lean > 45) { s.near_sun = 13.f; s.near_at = {v.at.x - .6f * v.dist * .3f * fore.x, v.at.y - .6f * v.dist * .3f * fore.y}; }
    s.area = lerp(1920 / (1662 / v.dist) * 1.22f, 46.f, flat); s.focus = v.at + fore * (9 * flat); s.detail = v.dist < 20 ? 0 : v.dist < 60 ? 1 : v.dist < 130 ? 2 : 3;
    return s;
  }
  static P2 unit2(P2 a) { return a * (1 / len(a)); }
  /** Beside the row at bumper height: the eye slides from the first car that slows to the one that stops. */
  View chain_view(float t) const {
    float k = ease(7.95f, 8.75f, t) + ease(9.0f, 9.75f, t); int j = std::min(1, int(k)); float q = k - j, w = std::min(t, 11.3f);
    float x = lerp(chain.get(chain.s, j, w), chain.get(chain.s, j + 1, w), q) - 2.0f; P2 p = ring_at(x - .3f, RING + .35f), d = ring_dir(x);
    float h = std::atan2(d.x, d.y);
    return {{p.x, p.y, .95f}, 9.2f - 1.2f * smooth1(9.6f, 10.6f, t), 73.f, h + .56f};
  }
  /** The big roads of the evening: warm lamps in a row, small ghosts that drift against them and go out. */
  static void ways(Scene& s, float t) {
    for (int w = 0; w < 4; ++w) {
      float side = w % 2 ? -1.f : 1.f;
      struct { float y, life; } g[2] = {{(w % 2 ? -52.f : 30.f) + w * 9, 24.75f + .16f * w}, {(w % 2 ? 44.f : -62.f) + w * 5, 25.0f + .13f * w}};
      auto spot = [&](float y) { float a = y / WAYS[w].r; return P2{WAYS[w].c.x + side * WAYS[w].r * std::cos(a), WAYS[w].c.y + WAYS[w].r * std::sin(a)}; };
      float move = w % 2 ? 1.f : -1.f;  // which way the cars run
      for (int k = 0; k < 2; ++k) {
        float live = 1 - smooth1(g[k].life - .45f, g[k].life, t); g[k].y -= move * 7 * (t - 24.3f);
        if (live < .02f) continue;
        Ghost o; auto drift = [&](float q) { return 1.6f * std::sin(q * 8 - t * 6) * q; };
        wrap(o, [&](float q) { float dome = q < .22f ? std::sqrt(std::max(0.f, 1 - sq1((.22f - q) / .22f))) : 1; P2 p = spot(g[k].y + move * q * 15 * live); float wd = 3.6f * dome * std::pow(std::max(0.f, 1 - q * q), .6f) * std::sqrt(live); return Slice{{p.x + drift(q), p.y, .6f}, {1, 0, 0}, {0, 0, 1}, std::max(.02f, wd), std::max(.01f, wd * .3f)}; });
        P2 e = spot(g[k].y + move * 2.8f); for (int i = 0; i < 2; ++i) o.eye[i] = {{e.x + (i ? 1.5f : -1.5f), e.y, 1.9f}, {.75f, 0, 0}, {0, 1.0f, 0}, .7f};
        o.alpha = live; o.pale = 1 - live; o.glow = 1.2f * live; s.ghosts.push_back(o);
      }
      for (int i = -8; i < 9; ++i) {
        float u = i * 13.5f + (rnd(i, w) - .5f) * 3 + move * 7 * (t - 24.3f), y = u, red = 0;
        for (auto& q : g) { float live = 1 - smooth1(q.life - .45f, q.life, t), m = q.y + move * 6; y -= .42f * live * 9 * std::tanh((u - m) / 9); red = std::max(red, live * std::exp(-sq1((u - m) / 8))); }
        P2 p = spot(y), a = spot(y + move * .5f); Car c; c.at = p; c.dir = unit2(a - p); c.beam = 1.2f; c.brake = red > .35f ? 1.f : 0.f; c.paint = paint(i * 3 + w); s.cars.push_back(c);
      }
    }
  }
};

int main(int argc, char** argv) {
  Story story;
  if (argc > 1 && !std::strcmp(argv[1], "check")) {
    std::printf("jam %.2f, chain %.2f, gap %.2f, calm %.2f m between bumpers at the tightest\n", story.jam.tightest(true), story.chain.tightest(true), story.gap.tightest(false), story.calm.tightest(true));
    return 0;
  }
  Painter painter; { std::ifstream f(argv[1], std::ios::binary); painter.signs.d.assign(std::istreambuf_iterator<char>(f), {}); painter.signs.d.resize(size_t(Signs::W) * Signs::H * 3 + 64); }
  float scale = std::strtof(argv[2], nullptr); int W = int(1080 * scale + .5f), Hh = int(1920 * scale + .5f);
  std::vector<int> frames;
  if (!std::strcmp(argv[3], "from")) for (int i = 0; i < std::atoi(argv[5]); ++i) frames.push_back(std::atoi(argv[4]) + i);
  else for (int i = 3; i < argc; ++i) frames.push_back(int(std::strtof(argv[i], nullptr) * 30 + .5f));
  const CarKit kits[4] = {CarKit(.018f), CarKit(.085f), CarKit(.13f), CarKit(.22f)};
  const std::vector<P2> trees{{-9.5f, 9.8f}, {10.2f, -9.6f}, {-40, 26}, {38, -31}, {-37, -27}, {41, 24}, {-9, 37}, {13, 34.5f}, {-16, -45}, {19, -48}};
  std::vector<Mesh> wood; for (size_t i = 0; i < trees.size(); ++i) for (Mesh& m : tree(trees[i], 3.0f + .7f * rnd(int(i), 3), int(i))) wood.push_back(std::move(m));
  for (Mesh& m : lamp_post(POST_AT, 2.0f)) wood.push_back(std::move(m));
  Mesh blades = grass(RING, HALF, trees);
  std::vector<Mesh> set, moving, airy, face; Sheet sheet; sheet.size(W, Hh); Lens lens; std::vector<unsigned char> out;
  for (int f : frames) {
    float t = f / 30.f; Scene s = story.at(t);
    set = wood; set.push_back(blades); moving.clear(); airy.clear(); face.clear();
    for (Mesh& m : set) if (m.mat == GRASS) for (Vert& v : m.v) v.p.x += .09f * v.u * v.u * std::sin(t * 2.6f + v.p.x * .35f + v.p.y * .2f); else if (m.mat == LEAF) for (Vert& v : m.v) { float a = .09f * std::sin(t * 1.7f + v.p.z * .8f + v.p.y * .5f); v.p.x += a; v.p.y += .6f * a; }
    for (size_t i = 0; i < s.cars.size(); ++i) {
      P3 d = P3{s.cars[i].at.x, s.cars[i].at.y, .7f} - s.eye.at; float z = dot(d, s.eye.fwd);
      if (z < -3 || (s.highways <= 0 && len(P3{s.cars[i].at.x - s.focus.x, s.cars[i].at.y - s.focus.y, 0}) > s.area * .8f)) continue;
      int lod = std::clamp(int(z < 16 ? 0 : z < 60 ? 1 : z < 130 ? 2 : 3), 0, 3);
      place(kits[lod].parts, s.cars[i], int(i), moving); if (s.cars[i].robot) place(kits[lod].robot, s.cars[i], int(i), moving);
    }
    for (size_t i = 0; i < s.ghosts.size(); ++i) if (s.ghosts[i].alpha > .01f) raise(s.ghosts[i], int(i), airy, face);
    std::vector<const Mesh*> a, b, e; for (const Mesh& m : face) e.push_back(&m); for (const Mesh& m : set) if (s.forecourt || (m.mat != POST && m.mat != BULB)) a.push_back(&m); for (const Mesh& m : moving) a.push_back(&m); for (const Mesh& m : airy) b.push_back(&m);
    painter.paint(s, sheet, a, b, e); lens.develop(sheet, s, out, f);
    std::fwrite(out.data(), 1, out.size(), stdout);
  }
}
