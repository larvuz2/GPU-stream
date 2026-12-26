/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Does your bow point at your toes? A walk home on wet setts, two shoes, one lace, two knots; painted frame by frame. */
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <set>
#include "street.h"

constexpr float BEAT = 60 / 104.f, STEP = 14;
/** Where the picture cuts; the camera travels inside a shot. */
constexpr float DROP = 2.7f, SLAM = 5.42f, SLAM2 = 6.57f, SLOW = 8.05f, REAL = 10.0f, STOP = 12.0f, FLIP = 15.55f, TIE = 16.95f, KEY = 18.1f, BOTH = 18.95f, JUMP = 21.1f, HOME = 22.3f, TAP = 24.45f, LAST = 25.9f;

struct Shoe { Pose pose; Lace lace; bool tied = true; P3 leg{0, -14, 80}; bool has_leg = true; };
struct Leaf { P3 at; float yaw, size, tilt; int seed; int key = -1; };  ///< `key` is its place in the street, -1 for a leaf with a part of its own
struct Drop { P3 at, was; float r; };
struct Stage {
  Eye eye;
  std::vector<Shoe> shoes;
  std::vector<Mesh> extra;
  std::vector<Leaf> leaves;
  std::vector<Drop> drops;
  P3 focus{0, 0, 4};
  float reach = 34;
  bool mirror = false;
  float ghost = 1;  ///< how much of `extra` is seen, as a fade of the whole painted cord
};

inline float ring(float a, float slow, float fast) { return a < 0 ? 0 : std::exp(-slow * a) * std::sin(fast * a); }
/** 0 before, 1 after, with an overshoot that rings out. */
inline float spring(float a, float slow = 7, float fast = 21) { return a < 0 ? 0 : 1 - std::exp(-slow * a) * (std::cos(fast * a) + slow / fast * std::sin(fast * a)); }

/** One foot of the walk at `t`: it lands at `first + 2 n BEAT` on y = `from` + `STEP` for every beat. */
struct Gait { P3 at; float pitch, since; };
inline Gait walk(float t, float first, float from, float x) {
  float c = (t - first) / (2 * BEAT), n = std::floor(c), f = c - n;
  float here = from + 2 * STEP * n, held = .56f;
  Gait g{{x, here, 0}, 0, f * 2 * BEAT};
  if (f < held) {
    float off = smooth1(held * .52f, held, f), slap = 1 - smooth1(0, .045f, f);
    g.pitch = .62f * off * off - .16f * slap;
  } else {
    float s = (f - held) / (1 - held);
    g.at.y = here + 2 * STEP * (s * s * (3 - 2 * s) * .7f + s * .3f);
    g.at.z = 5.2f * std::pow(std::sin(3.14159f * std::pow(s, .8f)), 1.1f);
    g.pitch = lerp(.62f, -.16f, smooth1(0, .72f, s));
  }
  return g;
}

/** The answer of a bow to the landings of its own foot. */
inline Bow shaken(const std::vector<Hit>& hits, float x, float t) {
  Bow b;
  for (const Hit& h : hits) {
    float a = t - h.t;
    if (std::fabs(h.at.x - x) > 3 || a < 0) continue;
    b.lift -= 1.15f * h.force * ring(a + .02f, 5.5f, 24); b.nod += .55f * h.force * ring(a, 4.5f, 19);
    b.whip = std::max(b.whip, .55f * h.force * std::exp(-4 * a)); if (a < 1) b.phase = a * 26;
  }
  return b;
}

using Moves = std::map<int, int>;  ///< how often a leaf was laid elsewhere; `GONE` for one that found no place
constexpr int GONE = 20;
/** Carries a leaf from where it lay to where the hits so far have thrown it. */
inline void toss(Leaf& l, const World& w) {
  const int k = l.key;
  for (const Hit& h : w.hits) {
    float a = w.t - h.t; P2 d{l.at.x - h.at.x, (l.at.y - h.at.y) * .6f}; float r = len(d);
    // A leaf under a foot slips aside just before it lands.
    float e = std::hypot((l.at.x - h.at.x) / 9.2f, (l.at.y - h.at.y) / 19.5f), aside = smooth1(-.24f, -.04f, a) * (1 / std::max(e, .2f) - 1);
    if (e < 1 && aside > 0) { l.at.x += (l.at.x - h.at.x) * aside; l.at.y += (l.at.y - h.at.y) * aside; }
    if (a < 0 || r > 15) continue;
    float go = (1 - r / 15) * h.force, u = std::min(1.f, a / (.42f + .25f * go));
    l.at.x += d.x / std::max(r, 1.f) * go * 6 * u; l.at.y += d.y / std::max(r, 1.f) * go * 6 * u;
    l.at.z += 26 * go * u * (1 - u); l.tilt += 5 * go * u * (1 - u) * (rnd(k, 6) - .3f); l.yaw += 2.4f * go * u * (rnd(k, 7) - .5f);
  }
}
/** Leaves lie about; a hit nearby tosses them and they come down elsewhere. */
inline void scatter(Stage& s, const World& w, const Moves& moves, float y0, float y1, float x0, float x1, float often, float slab = 1e6f) {
  const float c = 11;
  for (int j = int(std::floor(y0 / c)); j <= int(y1 / c); ++j) for (int i = int(std::floor(x0 / c)); i <= int(x1 / c); ++i) {
    int k = i * 131 + j * 7919;
    if (rnd(k) > often) continue;
    const auto moved = moves.find(k);
    const int other = moved == moves.end() ? 0 : moved->second;
    if (other >= GONE) continue;
    P2 place{i + rnd(k, 1), j + rnd(k, 2)};
    if (other) place = {i + .5f + 2.4f * (rnd(k, 50 + other) - .5f), j + .5f + 2.4f * (rnd(k, 70 + other) - .5f)};
    Leaf l{{place.x * c, place.y * c, .12f}, rnd(k, 3) * 6.28f, 4.2f + 3.f * rnd(k, 4), .25f * (rnd(k, 5) - .5f), k & 1023, k};
    if (l.at.y > slab && rnd(k, 8) > .35f) continue;
    toss(l, w);
    s.leaves.push_back(l);
  }
}

/** Drops of every hit, at `slower` times the pull of the earth. */
inline void splash(Stage& s, const World& w, float pull = 520, float more = 1) {
  for (size_t q = 0; q < w.hits.size(); ++q) {
    const Hit& h = w.hits[q];
    float a = w.t - h.t;
    if (a < 0 || a > .9f) continue;
    int n = int(62 * h.force * more);
    for (int i = 0; i < n; ++i) {
      int k = int(q) * 1009 + i;
      float f = rnd(k) * 6.2832f, out = 14 + 52 * rnd(k, 1), up = (45 + 120 * rnd(k, 2) * rnd(k, 5)) * std::sqrt(h.force);
      P3 from{h.at.x + (3.6f + 3 * rnd(k, 6)) * std::cos(f), h.at.y + (10.5f + 4 * rnd(k, 7)) * std::sin(f), .1f}, v{out * std::cos(f), out * .8f * std::sin(f), up};
      auto place = [&](float b) { return P3{from.x + v.x * b, from.y + v.y * b, from.z + v.z * b - .5f * pull * b * b}; };
      const float late = a - .06f * rnd(k, 8);
      if (late < 0) continue;
      P3 p = place(late);
      if (p.z < 0) continue;
      s.drops.push_back({p, place(std::max(0.f, late - .022f)), .10f + .22f * rnd(k, 3) * rnd(k, 4)});
    }
  }
}

inline Pose foot(P3 at, float side, float pitch = 0) { Pose p; p.at = at; p.side = side; p.pitch = pitch; p.yaw = -.06f * side; return p; }

/** Everything that stands, moves, and shines in the street at the second `t`. */
Stage stage(World& w, const Moves& moves, float t) {
  Stage s;
  w.t = t; w.light = {}; w.hits.clear();
  const P3 TOES{0, 1, 0};
  const float LX = -6.5f, RX = 6.5f;
  if (t < SLOW) {
    // The walk, seen from the walker's eyes; the left foot comes down on the first beat and stays down in the end.
    const float l0 = .08f, r0 = l0 + BEAT;
    for (int n = 0; n < 3; ++n) w.hits.push_back({l0 + 2 * n * BEAT, {LX, 2 * STEP * n}, 1});
    for (int n = -1; n < 3; ++n) if (r0 + 2 * n * BEAT < 3.2f) w.hits.push_back({r0 + 2 * n * BEAT, {RX, STEP + 2 * STEP * n}, 1});
    w.hits.push_back({SLAM, {LX, 4 * STEP}, 1.5f}); w.hits.push_back({SLAM2, {LX, 4 * STEP}, 2.1f});
    float lt = std::min(t, l0 + 4 * BEAT + .3f), rt = std::min(t, r0 + 4 * BEAT + .25f);
    Gait l = walk(lt, l0, 0, LX), r = walk(rt, r0, STEP, RX);
    if (t > l0 + 4 * BEAT + .28f) {  // On the spot: the heel climbs like a cliff and comes down.
      l.at = {LX, 4 * STEP, 0};
      l.pitch = .60f * (smooth1(4.35f, 5.2f, t) * (1 - sq1(clamp01((t - 5.24f) / (SLAM - 5.24f)))) + smooth1(5.85f, 6.36f, t) * 1.15f * (1 - sq1(clamp01((t - 6.38f) / (SLAM2 - 6.38f)))));
      if (t > SLAM && t < 5.85f) l.pitch = 0;
      if (t > SLAM2) l.pitch = .25f * smooth1(7.4f, SLOW, t);
    }
    Shoe a, b;
    a.pose = foot(l.at, 1, l.pitch); b.pose = foot(r.at, -1, r.pitch);
    for (const Hit& h : w.hits) { Pose& p = h.at.x < 0 ? a.pose : b.pose; p.squash -= .055f * h.force * ring(t - h.t + .012f, 9, 26); }
    Bow k = shaken(w.hits, LX, t), g = shaken(w.hits, RX, t);
    k.turn = .52f + .60f * spring(t - l0, 5, 17) + .45f * spring(t - l0 - 2 * BEAT, 5, 17) + .02f * std::sin(t * 31) * smooth1(1.4f, 1.8f, t);
    float shy = smooth1(3.35f, 3.95f, t) * (1 - smooth1(4.16f, 4.22f, t));  // It tries to stand straight, and snaps back.
    k.turn -= .72f * shy - .72f * (t > 4.2f ? std::exp(-5 * (t - 4.2f)) * std::sin(26 * (t - 4.2f)) * .45f : 0);
    k.turn += .03f * shy * std::sin(t * 43); k.nod += .25f * shy;
    k.loose = .10f * smooth1(SLAM, SLAM + .1f, t) + .12f * smooth1(SLAM2, SLAM2 + .1f, t);
    a.lace = bow(k, 1); b.lace = bow(g, -1);
    // The walker slows down over the planted left foot, so that its whole bow stays high in the frame, over the words.
    const float brake = 2.14f, halt = .82f, pace = STEP / BEAT, on = clamp01((t - brake) / halt);
    float body = pace * (std::min(t, brake) - l0) - 1 + pace * halt * (on - .5f * on * on);
    a.leg = {-5, body - 23, 80}; b.leg = {5, body - 23, 80};
    s.shoes = {a, b};
    P3 eye{0, body + 3, 116}, to{0, body - 1.5f, 0};
    float go = ease(DROP, 3.5f, t), deg = lerp(14.6f, 35, go);
    P3 K{LX, 4 * STEP + .8f, 8.6f};
    float drift = clamp01((t - 3.2f) / 5);
    P3 ride = a.pose.cord({0, KY, knot_z()}) - P3{LX, 4 * STEP + KY, knot_z()}; if (t < 3.2f) ride = {};
    K = K + ride * .82f;
    P3 near = K + P3{-14.5f + 1.5f * drift, 16.5f - 1.5f * drift, 8.2f - 1.2f * drift}, low = K + P3{.1f, .2f, -.7f};
    float jolt = 0; for (const Hit& h : w.hits) if (t > 3.4f) jolt += h.force * ring(t - h.t, 8, 46);
    eye = lerp(eye, near, go) + P3{0, 0, .55f * jolt}; to = lerp(to, low, go) + P3{0, .15f * jolt, -.30f * jolt};
    P3 top = unit(lerp(TOES, {0, 0, 1}, go));
    to = to - top * (6.5f * go * (1 - go));  // While it falls, the eye looks a little under the knot: the bow stays over the words.
    s.eye = Eye::look(eye, to, deg, top);
    s.mirror = go > .4f; s.focus = {0, lerp(body, K.y, go), 3}; s.reach = lerp(40, 26, go);
    w.light.wet = lerp(.55f, .8f, go);
    scatter(s, w, moves, body - 40, body + (go > 0 ? 90 : 36), -24 - 10 * go, 24 + 60 * go, .30f);
    splash(s, w, t > 5 ? 330 : 520, t > 5 ? 2.2f : 1);
  } else if (t < REAL) {
    // Slow, near the knot: each crack of the ends lets the cords slide.
    const float c1 = 8.55f, c2 = 9.35f;
    Shoe a; float q = t - SLOW;
    a.pose = foot({LX, 0, 0}, 1, .10f + .16f * std::sin(q * 2.2f)); a.pose.at.z = .5f + .5f * std::sin(q * 1.8f);
    Bow k; k.turn = 1.5f + .05f * std::sin(q * 7); k.loose = .22f + .32f * spring(t - c1, 6, 14) + .46f * spring(t - c2, 6, 14);
    k.loop_a = 1 - .10f * smooth1(c1, c1 + .3f, t) - .14f * smooth1(c2, c2 + .3f, t);
    k.whip = 1.0f + .9f * (std::exp(-sq1((t - c1) * 6)) + std::exp(-sq1((t - c2) * 6))); k.phase = q * 7.8f;
    k.lift = .5f * std::sin(q * 7.8f) + .5f * ring(t - c1, 4, 15) + .6f * ring(t - c2, 4, 15);
    a.lace = bow(k, 1); a.leg = {-5, -18, 80};
    Shoe b; b.pose = foot({RX + 1, 13, 0}, -1); b.lace = bow({}, -1); b.leg = {5, -14, 80};
    s.shoes = {a, b};
    P3 K{LX, .8f, 9.2f};
    s.eye = Eye::look(K + P3{-9.5f + 1.5f * q, 16.5f - .8f * q, 15.f - .5f * q}, K + P3{.1f, .5f, -.2f}, 32);
    s.mirror = true; s.focus = K; s.reach = 22; w.light.wet = .8f;
    w.hits.push_back({SLOW - .15f, {LX, 0}, 1.2f});
    scatter(s, w, moves, -90, 30, -20, 60, .3f);
    for (int i = 0; i < 70; ++i) {  // Drops hang in the air.
      float g = rnd(i, 3) * 3, up = 26 * rnd(i, 1) * rnd(i, 2) + 1 + (g + q * .5f) * (3.2f - g - q * .8f);
      s.drops.push_back({{LX + 26 * (rnd(i, 4) - .5f), 26 * (rnd(i, 5) - .5f), up}, {LX + 26 * (rnd(i, 4) - .5f), 26 * (rnd(i, 5) - .5f), up + .15f}, .07f + .13f * rnd(i, 6)});
    }
  } else if (t < STOP) {
    // Real speed, from in front: one stride takes a loop, the next one the knot.
    const float l0 = 10.18f, r0 = l0 - BEAT, l1 = l0 + 2 * BEAT;
    for (int n = 0; n < 3; ++n) { w.hits.push_back({l0 + 2 * n * BEAT, {LX, 2 * STEP * n}, 1.2f}); w.hits.push_back({r0 + 2 * n * BEAT, {RX, -STEP + 2 * STEP * n}, 1.2f}); }
    float hold = std::min(t, l1 + .30f);
    Gait l = walk(hold, l0, 0, LX), r = walk(t, r0, -STEP, RX + 2);
    if (t > l1 + .28f) l.pitch = 0, l.at = {LX, 2 * STEP, 0};
    Shoe a, b; a.pose = foot(l.at, 1, l.pitch); b.pose = foot(r.at, -1, r.pitch);
    for (const Hit& h : w.hits) { Pose& p = h.at.x < 0 ? a.pose : b.pose; p.squash -= .05f * h.force * ring(t - h.t + .012f, 9, 26); }
    Bow k = shaken(w.hits, LX, t); k.turn = 1.5f; k.loose = .9f + .5f * smooth1(l0, l1, t); k.loop_a = 1 - .24f - .42f * smooth1(l0, l0 + .32f, t) - .22f * smooth1(l0 + .5f, l1, t);
    k.loop_b = 1 - .25f * smooth1(l0 + .5f, l1, t);
    float gone = smooth1(l1 - .03f, l1 + .42f, t), gb = smooth1(l1 + .03f, l1 + .52f, t);
    a.lace = turn_into(bow(k, 1), open_lace(1), gone, gb, 3.2f, 3.8f);
    rest(a.lace.a, 1); rest(a.lace.b, 1);
    b.lace = bow(shaken(w.hits, RX, t), -1);
    float body = STEP * (t - l0) / BEAT - 2, slow = std::min(body, STEP * 2.f + 5);
    a.leg = {-5, slow - 16, 80}; b.leg = {5, body - 16, 80};
    s.shoes = {a, b};
    float y = lerp(slow, 2 * STEP + 1, smooth1(l1 - .4f, l1 + .3f, t));
    s.eye = Eye::look({-12, y + 40, 33}, {-1.0f, y - 1, 4.5f}, 32);
    s.mirror = true; s.focus = {0, y, 4}; s.reach = 32; w.light.wet = .75f;
    scatter(s, w, moves, -120, 80, -50, 50, .3f);
    splash(s, w, 420, 1.2f);
  } else if (t < HOME) {
    // At the doorstep, from above. First one shoe alone, then both.
    const float slab = 19.5f;
    Shoe a, b; a.pose = foot({LX, 0, 0}, 1); b.pose = foot({RX + 2.5f * (1 - smooth1(17.1f, 17.7f, t)), -1, 0}, -1);
    float up = smooth1(12.35f, 13.05f, t), up2 = smooth1(12.6f, 13.35f, t);
    Lace first = single_cross(1), other = single_cross(-1), lace;
    if (t < FLIP) { lace = turn_into(open_lace(), first, up, up2, 6, 7); float hum = .10f * std::sin(t * 5.f) * up2; for (int i = 20; i < 60; ++i) { float e = std::sin((i - 20) * .0785f); lace.a[i].z += hum * e; } }
    else if (t < TIE) {
      float p = smooth1(FLIP, FLIP + .42f, t), q1 = spring((t - FLIP - .48f) * .9f, 8, 12) * (t > FLIP + .48f), q2 = smooth1(FLIP + .40f, FLIP + .85f, t);
      Lace mid = apart();
      lace = p < 1 ? turn_into(first, mid, p, smooth1(FLIP + .10f, FLIP + .5f, t), 5.5f, 1.f) : turn_into(mid, other, q2, std::min(q1, 1.04f), .2f, 6.f * (q1 < 1));
      if (p >= 1 && t < FLIP + .5f) lace.b = turn_into(first, mid, 1, smooth1(FLIP + .10f, FLIP + .5f, t), 0, 1.f).b;
    } else {
      Bow k; float a1 = smooth1(TIE, TIE + .72f, t), a2 = smooth1(TIE + .22f, TIE + .95f, t), pull = spring(t - TIE - .92f, 8, 24);
      k.turn = 1.45f * (1 - spring(t - KEY, 6.5f, 11)); k.loose = .9f * (1 - pull); k.nod = .6f * ring(t - KEY, 4, 17); k.lift = .5f * ring(t - KEY - .1f, 4, 21);
      k.whip = 1.3f * std::exp(-sq1((t - TIE - 1.02f) * 4.5f)) + .5f * (t > KEY) * std::exp(-4 * (t - KEY)); k.phase = t * 24;
      Bow g;
      if (t > BOTH) {
        w.hits.push_back({JUMP, {LX, 0}, 2.0f}); w.hits.push_back({JUMP + .015f, {RX, -1}, 2.0f});
        float crouch = smooth1(20.2f, 20.55f, t) * (1 - smooth1(20.62f, 20.7f, t)), f = clamp01((t - 20.66f) / (JUMP - 20.66f)), air = 4 * f * (1 - f);
        for (Shoe* q : {&a, &b}) { q->pose.at.z = 13 * air; q->pose.pitch = .16f * crouch + .20f * std::sin(6.28f * f) * (f < 1); q->pose.squash -= .11f * ring(t - JUMP + .012f, 7, 24) + .04f * crouch; }
        Bow hop = shaken(w.hits, LX, t), hop2 = shaken(w.hits, RX, t);
        float ride = 1.4f * std::cos(3.14f * f) * (f > 0 && f < 1);
        k.lift += hop.lift - ride; k.nod += hop.nod; k.whip += hop.whip + .5f * air; k.phase = t * 24; g = hop2; g.lift -= ride; g.whip += .5f * air; g.phase = t * 24;
      }
      Lace done = bow(k, 1);
      lace = a2 < 1 ? turn_into(other, done, a1, a2, 4.2f, 5) : done;
      b.lace = bow(g, -1);
    }
    if (t < TIE) b.lace = bow({}, -1);
    a.lace = lace; rest(a.lace.a, 1); rest(a.lace.b, 1);
    a.leg = {-5, -20, 80}; b.leg = {5, -20, 80};
    s.shoes = {a, b};
    float in = ease(12.1f, 13.3f, t), out = ease(18.55f, 19.5f, t), z = in * (1 - out);
    float drift = .4f * std::sin(t * .8f);
    s.eye = Eye::look({lerp(0, LX + .3f, z) + drift * .3f, lerp(1, 4.0f, z) - 1, 112}, {lerp(0, LX + .3f, z), lerp(-1.5f, 3.4f, z), 6 * z}, lerp(14.8f, 8.6f, z) + .25f * std::sin(t * .7f) + 1.5f * ease(20.0f, 20.9f, t), TOES);
    float jolt = t > JUMP ? ring(t - JUMP, 7, 44) : 0; s.eye.at.y += .5f * jolt; s.eye.at.z -= 2 * jolt;
    s.focus = {lerp(0, LX, z), 2, 3}; s.reach = lerp(32, 22, z);
    float hush = smooth1(12.9f, 13.6f, t) * (1 - smooth1(KEY - .2f, KEY + .5f, t));
    w.light.quiet = .88f * hush; w.light.pick = t < FLIP ? 13 : 14; w.light.picked = t < FLIP ? smooth1(14.5f, 14.8f, t) * (1 - smooth1(15.3f, FLIP, t)) : smooth1(16.1f, 16.4f, t) * (1 - smooth1(TIE - .1f, TIE + .1f, t)); w.light.glow = hush; w.light.slab = slab; w.light.wet = lerp(.45f, .95f, smooth1(18.6f, 19.3f, t));
    {  // The pale memory of the old cross: there once the right strand has left the toe, gone before a tip comes by.
      s.ghost = smooth1(16.24f, 16.44f, t) * (1 - smooth1(17.02f, 17.2f, t));
      if (s.ghost > .004f) {
        Lace g = first; Strand *q[2] = {&g.a, &g.b};
        for (Strand* v : q) { std::vector<P3> c; for (int i = 10; i < 62; ++i) c.push_back((*v)[i]);
          for (P3& p : c) { p = {p.x * .54f - .8f, (p.y - 3.5f) * .54f + 11.2f + .25f * std::sin(t * 2), 9.5f + (p.z - 8) * .5f}; p = a.pose.cord(p); }
          s.extra.push_back(tube(c, CORD * .74f, GHOST, v == q[0] ? 20 : 21, 0, 12, 1, 1)); }
      }
    }
    scatter(s, w, moves, -40, 45, -26, 26, .24f, slab);
    if (constexpr int beside = 1 << 20; !moves.contains(beside)) { Leaf l{{-13.6f, -6.5f, .12f}, 2.5f, 5.2f, .05f, 5, beside}; toss(l, w); s.leaves.push_back(l); }  // One keeps the left shoe company.
    splash(s, w, 520, 1.7f);
  } else {
    // Home. Small shoes come out to the big ones.
    const float SY = 34.5f, in1 = 22.62f, in2 = 22.98f, in3 = 23.3f;
    w.hits.push_back({in2 + .0f, {-5.2f, SY}, .45f}); w.hits.push_back({in3, {5.2f, SY}, .45f});
    Shoe a, b, c, d;
    a.pose = foot({LX, 0, 0}, 1); b.pose = foot({RX, 0, 0}, -1);
    auto step = [&](float x, float from, float to, float s2) { Pose p; float f = smooth1(from, to, t); p.at = {x, SY + 15 * (1 - f), 3.2f * std::sin(3.14159f * f)}; p.yaw = 3.14159f - .10f * s2; p.scale = .62f; p.side = s2; p.pitch = .25f * std::sin(6.28f * f) * (f < 1); return p; };
    c.pose = step(5.2f, in1, in2, 1); d.pose = step(-5.2f, in1 + .32f, in3, -1);   // its left foot is on the viewer's right
    float wiggle = t > 27.35f ? std::exp(-2.0f * (t - 27.35f)) * std::sin(19 * (t - 27.35f)) : 0;
    d.pose.pitch -= std::max(0.f, .30f * wiggle); d.pose.yaw += .16f * wiggle;
    for (Shoe* q : {&c, &d}) for (const Hit& h : w.hits) if (std::fabs(h.at.x - q->pose.at.x) < 2) q->pose.squash -= .05f * ring(t - h.t, 9, 26);
    float turned = spring(t - TAP - .16f, 5.5f, 12);
    Bow k; k.turn = 1.5f * (1 - turned) + .05f * std::sin(t * 9) * (t < TAP); k.lift = -.8f * ring(t - in2, 5, 22) + 1.6f * ring(t - TAP - .75f, 3.6f, 15); k.nod = .5f * ring(t - TAP, 4, 18);
    k.loose = .5f * std::exp(-sq1((t - TAP - .25f) * 5));
    Bow e; e.lift = -.8f * ring(t - in3, 5, 22) + .25f * wiggle; e.nod = .3f * wiggle;
    c.lace = bow(k, 1); d.lace = bow(e, -1);
    float ease_in = .04f * std::sin(t * 2.2f);
    Bow big; big.nod = ease_in; Bow big2; big2.nod = -ease_in; big2.lift = .25f * ring(t - TAP, 4, 14);
    a.lace = bow(big, 1); b.lace = bow(big2, -1);
    // One end of the big right lace leans over like a parent.
    float reach = ease(23.45f, TAP, t) * (1 - ease(25.0f, 25.75f, t)), poke = std::exp(-sq1((t - TAP) * 9)), stir = smooth1(TAP + .05f, TAP + .2f, t) * (1 - smooth1(TAP + .6f, TAP + .8f, t));
    if (reach > 0) {
      Strand& r = b.lace.a; const int at = 112; P3 from = r[at], way = unit(r[at] - r[at - 3]);
      P3 goal = c.pose.cord({-.2f, KY + .2f, knot_z() + 2.2f}); goal = {goal.x - b.pose.at.x, goal.y - b.pose.at.y, goal.z - 1.5f * poke + .5f * stir};
      goal.x += .9f * stir * std::cos(t * 13); goal.y += .9f * stir * std::sin(t * 13);
      P3 h1 = from + way * 6 + P3{0, 0, 6}, h2 = goal + P3{.8f, -3.5f, 9};
      for (int i = at; i < BEADS; ++i) {
        float q = float(i - at) / (BEADS - 1 - at), u = 1 - q;
        P3 z = from * (u * u * u) + h1 * (3 * u * u * q) + h2 * (3 * u * q * q) + goal * (q * q * q);
        float late = clamp01(reach * 1.35f - .35f * (1 - q)); r[i] = lerp(r[i], z, smooth1(0, 1, late));
      }
    }
    a.leg = {-6, -24, 80}; b.leg = {6, -24, 80}; c.leg = {5, 62, 60}; d.leg = {-5, 62, 60};
    s.shoes = {a, b, c, d};
    float r = ease(LAST - .1f, 27.2f, t), low = ease(HOME, 23.6f, t);
    P3 eye = lerp({lerp(21, 17, low), 3, lerp(72, 66, low)}, {0, 2, 128}, r), to = lerp({.0f, 15.8f, 3}, {0, 14.5f, 0}, r);
    s.eye = Eye::look(eye, to, lerp(lerp(29.f, 28.2f, low), 17.6f, r) - .25f * std::max(0.f, t - 27.2f), unit(P3{0, 1, .02f}));
    s.focus = {0, 15, 3}; s.reach = 40;
    w.light.slab = -26; w.light.door = lerp(.5f, 1.f, smooth1(LAST, 27.4f, t)) * smooth1(HOME - .4f, HOME + .5f, t);
    w.light.door_wide = lerp(9, 17, smooth1(LAST - .1f, 28.f, t)); w.light.door_x = lerp(9, 0, smooth1(LAST - .1f, 28.f, t));
    w.light.text = {0, 20.6f}; w.light.text_on = smooth1(26.05f, 26.5f, t);
    scatter(s, w, moves, -30, 60, -28, 28, .16f);
    std::erase_if(s.leaves, [](const Leaf& l) { return std::fabs(l.at.x) < 19 && l.at.y > 12; });
    splash(s, w, 520, 1);
    float f = clamp01((t - 26.0f) / 1.3f);  // The last leaf.
    if (t > 26) { P3 end = d.pose.cord({0, 11.5f, SOLE + 3.6f}), at = end + P3{(1 - f) * 7 * std::cos(f * 9), (1 - f) * 8, 34 * (1 - f)}; s.leaves.push_back({at, 1.2f + 5 * f + .5f * wiggle, 4.6f, .9f * (1 - f) * std::sin(f * 14) - .12f, 77}); }
  }
  return s;
}

/** The legs, seen only as dark cloth that leaves the frame. */
void leg(std::vector<Mesh>& out, const Shoe& s, int obj) {
  P3 a = s.pose.cord({0, -9.2f, 5}), b = s.pose.cord({0, -9.7f, 11}), c = lerp(b, s.leg, .16f), d = lerp(b, s.leg, .5f);
  const float k = s.pose.scale;
  c.x = b.x; out.push_back(tube(through({a, b, c}, .5f), 3.3f * k, SOCK, obj + 10, 0, 28, 0, 0));
  P3 cuff = lerp(b, c, .25f);
  Mesh m = tube(through({cuff, c, d, s.leg}, 1.2f), 4.7f * k, CLOTH, obj + 11, 0, 36, 0, 0, 7.5f * k);
  for (Vert& v : m.v) { float f = .22f * std::sin(v.v * .55f + 3 * std::sin(v.u * 6.28f)) * k; v.p = v.p + v.n * f; }
  // The hem is folded in, so that no edge is thin.
  out.push_back(m);
  std::vector<P3> hem; for (int i = 0; i <= 36; ++i) hem.push_back(m.v[i].p);
  out.push_back(tube(hem, .32f * k, CLOTH, obj + 11, 0, 8, 0, 0));
}

/** Whether a corner of a leaf is inside a shoe, a leg, or a cord of a lace. */
bool touches(const Mesh& leaf, const Shoe& s) {
  const Pose& q = s.pose;
  const float c = std::cos(q.pitch), n = std::sin(q.pitch), yc = std::cos(q.yaw), ys = std::sin(q.yaw), roll = q.pitch > 0 ? 8.5f : -11.5f;
  const P3 ankle = q.cord({0, -9.7f, 11}), up = s.leg - ankle;
  std::vector<P3> cords;
  for (const Strand* v : {&s.lace.a, &s.lace.b}) for (size_t i = 0; i < v->size(); i += 2) cords.push_back(q.cord((*v)[i]));
  for (const Vert& v : leaf.v) {
    P3 d = (v.p - q.at) * (1 / q.scale);
    // Back from the street into the shoe's own places.
    float x = (d.x * yc + d.y * ys) * q.side, w = -d.x * ys + d.y * yc, y = (w - roll) * c - d.z * n + roll, z = ((w - roll) * n + d.z * c) / q.squash;
    if (y > HEEL - .3f && y < TOE + .3f && z > -.1f && std::fabs(x - middle(y)) < half_wide(std::min(TOE - .3f, std::max(HEEL + .3f, y))) + .35f && z < std::max(SOLE, top_of(x, y)) + .4f) return true;
    float f = clamp01(dot(v.p - ankle, up) / dot(up, up));
    if (len(v.p - (ankle + up * f)) < lerp(5.2f, 7.9f, f) * q.scale && v.p.z > 6 * q.scale) return true;
    for (P3 k : cords) if (len(v.p - k) < CORD + .3f) return true;
  }
  return false;
}

struct Film {
  World w;
  std::vector<Mesh> body = shoe();
  Paints paints;
  int W, H; float S;
  std::vector<float> r, g, b;
  std::vector<unsigned char> bytes;
  explicit Film(float scale) : W(int(1080 * scale + .5f)), H(int(1920 * scale + .5f)), S(scale) { w.eye.size(W, H); w.sun.size(2048, 2048, true); w.scale = scale; for (auto* p : {&r, &g, &b}) p->resize(w.eye.iz.size()); }

  std::map<int, Moves> swept;  ///< the leaves that lie elsewhere in each shot

  /** A leaf where it lies or flies. */
  static Mesh laid(const Leaf& l) {
    Mesh m = leaf(l.size, .8f + rnd(l.seed, 9), l.seed);
    Pose p; p.at = l.at; p.yaw = l.yaw; p.roll = l.tilt;
    for (Vert& v : m.v) { v.p = p.point(v.p); v.n = p.point(v.n, true); }
    return m;
  }
  /** The stage of a shot in which no leaf goes through a shoe, a leg, or a lace at any frame: one that would is laid elsewhere from the start. */
  Stage swept_stage(float t) {
    static const float cuts[] = {0, SLOW, REAL, STOP, HOME, 29.2f};
    int shot = 0; while (shot < 4 && t >= cuts[shot + 1]) ++shot;
    if (!swept.contains(shot)) {
      Moves& moves = swept[shot];
      const int first = int(std::ceil(cuts[shot] * 30)), end = int(std::ceil(cuts[shot + 1] * 30));
      for (bool clear = false; !clear;) {
        std::set<int> caught;
        for (int i = first; i < end; ++i) {
          const Stage s = stage(w, moves, i / 30.f);
          for (const Leaf& l : s.leaves) {
            if (l.key == -1 || caught.contains(l.key)) continue;
            // One that was laid elsewhere does not land on another leaf either.
            if (moves.contains(l.key) && std::ranges::any_of(s.leaves, [&](const Leaf& o) { return o.key != l.key && !caught.contains(o.key) && len(o.at - l.at) < .5f * (o.size + l.size); })) { caught.insert(l.key); continue; }
            const Mesh m = laid(l);
            for (const Shoe& q : s.shoes) if (len(P2{l.at.x - q.pose.at.x, l.at.y - q.pose.at.y}) < 34 && touches(m, q)) { caught.insert(l.key); break; }
          }
        }
        for (int k : caught) ++moves[k];
        clear = caught.empty();
      }
      if (std::getenv("LEAVES")) for (auto [k, n] : moves) std::fprintf(stderr, "shot %d: leaf %d moved %d times%s\n", shot, k, n, n >= GONE ? ", gone" : "");
    }
    return stage(w, swept[shot], t);
  }

  const F lane{_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f)};

  void frame(float t) {
    Stage s = swept_stage(t);
    if (!s.extra.empty() && s.ghost < 1) {  // The picture without the ghost, then with it, and the way between them.
      Stage bare = s; bare.extra.clear();
      paint_stage(bare);
      std::vector<float> under[3] = {r, g, b};
      paint_stage(s);
      std::vector<float>* over[3] = {&r, &g, &b};
      for (int j = 0; j < 3; ++j) for (size_t i = 0; i < r.size(); ++i) (*over[j])[i] = lerp(under[j][i], (*over[j])[i], s.ghost);
    } else paint_stage(s);
    for (const Drop& d : s.drops) drop(d);
    if (t > SLAM2 - .02f && t < 7.9f) seven(t);
    if (w.light.glow > 0) halo(s);
    finish();
  }
  /** Paints and inks everything that is solid. */
  void paint_stage(Stage& s) {
    std::vector<Mesh> all;
    for (size_t i = 0; i < s.shoes.size(); ++i) {
      int obj = 1 + int(i) * 24;
      for (const Mesh& m : body) all.push_back(s.shoes[i].pose.move(m, obj));
      lay_lace(all, s.shoes[i].lace, s.shoes[i].pose, obj + 6);
      leg(all, s.shoes[i], obj);
    }
    for (Mesh& m : s.extra) { all.push_back(m); all.back().obj += 100; }
    int n = 120;
    for (const Leaf& l : s.leaves) {
      all.push_back(laid(l)); all.back().obj = n++;
    }
    std::vector<const Mesh*> list; for (const Mesh& m : all) list.push_back(&m);
    w.e = s.eye;
    w.s = Eye::look(s.focus + w.light.sun * 100, s.focus, 10); w.s.flat = true; w.s.f = .5f / s.reach;
    w.soft = .16f + .003f * s.reach;
    draw(w.sun, list, w.s, false, true);
    draw(w.eye, list, w.e);
    if (s.mirror) mirror(list); else w.water.w = 0;
    paint_all();
    ink();
  }

  /** The way from the eye through a pixel, and from a depth back to its place. */
  V3 ray(const Eye& e, F x, F y, int ww, int hh) const {
    F a = (x - F(ww * .5f)) * F(1 / (e.f * ww)), b2 = (F(hh * .5f) - y) * F(1 / (e.f * ww));
    return wide(e.fwd) + wide(e.right) * a + wide(e.up) * b2;
  }

  void mirror(const std::vector<const Mesh*>& list) {
    w.water.size(0, 0); w.water.size((W + 1) / 2, (H + 1) / 2);
    draw(w.water, list, w.e, true);
    Seen& q = w.water;
    for (auto* p : {&w.mr, &w.mg, &w.mb, &w.ma}) p->resize(q.iz.size());
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < q.h; ++y) for (int x = 0; x < q.w; x += 16) {
      size_t o = size_t(y) * q.stride + x;
      auto get = [&](std::vector<float>& p) { return F(_mm512_loadu_ps(&p[o])); };
      F id = get(q.id); M on = id > F(.5f);
      V3 c(0.f);
      if (on) {
        F z = F(1.f) / vmax(get(q.iz), 1e-6f);
        V3 d = ray(w.e, F(float(x)) + lane, F(y + .5f), q.w, q.h), p = wide(w.e.at) + d * z, n = norm(V3{get(q.nx), get(q.ny), get(q.nz)});
        p.z = -p.z - F(.5f);
        F sun = sunlight(w, p, n);
        each(id, on, [&](int mat, int obj, M m) { c = sel(m, paint(w, paints, mat, (obj - 1) / 24, p, n, V3{F(0.f), F(0.f), F(1.f)}, get(q.u), get(q.v), sun, F(.8f), .1f), c); });
      }
      _mm512_storeu_ps(&w.mr[o], c.x.v); _mm512_storeu_ps(&w.mg[o], c.y.v); _mm512_storeu_ps(&w.mb[o], c.z.v); _mm512_storeu_ps(&w.ma[o], sel(on, F(1.f), F(0.f)).v);
    }
  }
  /** Runs `f(material, object, which lanes)` once for each surface in sixteen pixels. */
  template <class T> void each(F id, M on, const T& f) const {
    alignas(64) float v[16]; _mm512_store_ps(v, id.v);
    while (on) {
      int i = __builtin_ctz(on), tag = int(v[i]);
      M m = _mm512_cmp_ps_mask(id.v, _mm512_set1_ps(v[i]), _CMP_EQ_OQ) & on;
      f(tag & 31, tag >> 5, m);
      on &= ~m;
    }
  }

  void paint_all() {
    Seen& q = w.eye;
    const Light& L = w.light;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; x += 16) {
      size_t o = size_t(y) * q.stride + x;
      auto get = [&](std::vector<float>& p) { return F(_mm512_loadu_ps(&p[o])); };
      F X = F(float(x)) + lane, Y(y + .5f), id = get(q.id), iz = get(q.iz);
      V3 d = ray(w.e, X, Y, W, H);
      M on = id > F(.5f), ground = _mm512_knot(on) & (d.z < F(-.004f));
      F gz = F(w.e.at.z) / vmax(-d.z, 1e-4f);
      F z = sel(on, F(1.f) / vmax(iz, 1e-6f), gz);
      V3 p = wide(w.e.at) + d * z, view = norm(d * F(-1.f)), n = sel(on, norm(V3{get(q.nx), get(q.ny), get(q.nz)}), V3{F(0.f), F(0.f), F(1.f)});
      n = sel(dot(n, view) < F(-.15f), n * F(-1.f), n);
      F sun = sunlight(w, p, n);
      // Corners that see little of the sky.
      F dark(0.f);
      float cm = w.e.f * W;
      for (int i = 0; i < 8; ++i) {
        float a = i * 2.4f + .3f, rad = .35f + .25f * i;
        F sx = clampf(X + F(std::cos(a) * rad * cm) / z, 0.f, float(W - 1)), sy = clampf(Y + F(std::sin(a) * rad * cm) / z, 0.f, float(H - 1));
        __m512i at = _mm512_add_epi32(_mm512_cvttps_epi32(sx.v), _mm512_mullo_epi32(_mm512_cvttps_epi32(sy.v), _mm512_set1_epi32(q.stride)));
        F tz = _mm512_i32gather_ps(at, q.iz.data(), 4);
        V3 td = ray(w.e, sx, sy, W, H);
        V3 v = td * (F(1.f) / vmax(tz, 1e-6f)) + wide(w.e.at) - p;
        F l = length(v), c = sat(dot(n, v) / vmax(l, .05f) - F(.12f)) * (F(1.f) - smooth(F(rad * 1.2f), F(rad * 3.2f), l));
        dark += sel(tz > F(1e-5f), c, F(0.f));
      }
      F ao = F(1.f) - sat(dark * F(.30f));
      V3 c(0.f);
      float px = 1 / cm * std::sqrt(dot(w.e.at - P3{0, w.e.at.y, 4}, w.e.at - P3{0, w.e.at.y, 4}));
      alignas(64) float zs[16]; _mm512_store_ps(zs, z.v);
      if (on) each(id, on, [&](int mat, int obj, M m) {
        float near = zs[__builtin_ctz(m)] / cm;
        V3 k = paint(w, paints, mat, obj > 96 ? 0 : (obj - 1) / 24, p, n, view, get(q.u), get(q.v), sun, ao, near, obj);
        if (L.quiet > 0 && mat != GHOST && !(mat == LACE && obj < 24) && !(mat == TIP && obj < 24)) k = k * wide(lerp(P3{1, 1, 1}, P3{.20f, .19f, .34f}, L.quiet));
        c = sel(m, k, c);
      });
      if (ground) {
        V3 k = street(w, paints, p, view, z, sun, ao, X, Y, px);
        if (L.quiet > 0) k = k * wide(lerp(P3{1, 1, 1}, P3{.16f, .17f, .32f}, L.quiet));
        c = sel(ground, k, c);
      }
      M sky = _mm512_knot(on | ground);
      if (sky) c = sel(sky, evening(d, w.t), c);
      if (L.door > 0) {
        F f = door_light(L, p) * (F(.45f) + F(.55f) * sat(n.y * F(.7f) + n.z * F(.6f))) * (F(.4f) + F(.6f) * ao);
        c = c * mix(V3(F(1.f)), wide({.66f, .62f, .88f}), F(L.door)) ; c = mix(c, c * wide({2.3f, 1.75f, 1.02f}) + wide({.07f, .036f, .008f}), f);
      }
      _mm512_storeu_ps(&r[o], c.x.v); _mm512_storeu_ps(&g[o], c.y.v); _mm512_storeu_ps(&b[o], c.z.v);
    }
  }

  /** A plum line of uneven weight where one thing ends in front of another. */
  void ink() {
    Seen& q = w.eye;
    const P3 plum = hex(0x24112f);
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 3; y < H - 3; ++y) for (int x = 0; x < W; x += 16) {
      size_t o = size_t(y) * q.stride + x;
      F id = _mm512_loadu_ps(&q.id[o]), iz = _mm512_loadu_ps(&q.iz[o]);
      F z = F(1.f) / vmax(iz, F(1e-3f)), line(0.f);
      const float base = 1.7f * S;
      F heavy = noise2((F(float(x)) + lane) * F(.012f / S), F(y * .012f / S), 80);
      for (int k = 0; k < 2; ++k) {
        int rr = std::max(1, int(base * (k ? 1.65f : .85f) + .5f));
        F any(0.f);
        for (auto [dx, dy] : {std::pair{rr, 0}, {-rr, 0}, {0, rr}, {0, -rr}}) {
          if (x + dx < 0) dx = 0;
          int yy = std::min(H - 1, std::max(0, y + dy));
          size_t a = size_t(yy) * q.stride + x + dx;
          F i2 = _mm512_loadu_ps(&q.id[a]), z2 = F(1.f) / vmax(F(_mm512_loadu_ps(&q.iz[a])), F(1e-3f));
          M e = (vabs(z2 - z) > F(.42f)) | (_mm512_cmp_ps_mask(i2.v, id.v, _CMP_NEQ_OQ) & (vabs(z2 - z) > F(.05f)));
          e &= (id > F(.5f)) | (i2 > F(.5f));
          any = sel(e, F(1.f), any);
        }
        line = vmax(line, any * (k ? smooth(F(.42f), F(.62f), heavy) : F(1.f)));
      }
      line = line * F(.80f);
      auto lay = [&](std::vector<float>& p, float c) { F v = _mm512_loadu_ps(&p[o]); _mm512_storeu_ps(&p[o], mix(v, F(c), line).v); };
      lay(r, plum.x); lay(g, plum.y); lay(b, plum.z);
    }
  }

  /** A place on the frame and its depth. */
  bool on_frame(P3 p, float& x, float& y, float& iz) const {
    P3 d = p - w.e.at; float z = dot(d, w.e.fwd); if (z < 2) return false;
    iz = 1 / z; float k = w.e.f * W * iz; x = W * .5f + dot(d, w.e.right) * k; y = H * .5f - dot(d, w.e.up) * k; return true;
  }
  /** One touch of opaque or glowing paint, behind whatever is nearer than `iz`. */
  void dab(float x, float y, float rx, float ry, float a, P3 c, float alpha, float iz = 1e9f, bool light = false, float soft = .25f) {
    float m = std::max(rx, ry) + 1, ca = std::cos(a), sa = std::sin(a);
    if (x + m < 0 || y + m < 0 || x - m > W || y - m > H) return;
    for (int j = std::max(0, int(y - m)); j < std::min(H, int(y + m) + 1); ++j) for (int i = std::max(0, int(x - m)); i < std::min(W, int(x + m) + 1); ++i) {
      size_t o = size_t(j) * w.eye.stride + i;
      if (w.eye.iz[o] > iz) continue;
      float dx = i + .5f - x, dy = j + .5f - y, u = (dx * ca + dy * sa) / rx, v = (dy * ca - dx * sa) / ry, d = std::sqrt(u * u + v * v);
      float k = alpha * (light ? std::exp(-3 * d * d) * (d < 1.6f) : 1 - smooth1(1 - soft, 1 + soft, d));
      if (k <= 0) continue;
      float keep = light ? 1 : 1 - k;
      r[o] = r[o] * keep + c.x * k; g[o] = g[o] * keep + c.y * k; b[o] = b[o] * keep + c.z * k;
    }
  }
  void drop(const Drop& d) {
    float x, y, z, x2, y2, z2;
    if (!on_frame(d.at, x, y, z) || !on_frame(d.was, x2, y2, z2)) return;
    float k = w.e.f * W * z * d.r, l = std::hypot(x - x2, y - y2) * .5f, a = std::atan2(y - y2, x - x2);
    k = std::min(std::max(k, 1.1f * S), 13 * S); l = std::min(l, 60 * S);
    if (z > 1 / 9.f) return;
    dab((x + x2) / 2, (y + y2) / 2, k + l + S, k + S, a, hex(0x2b2348), .55f, z);
    dab((x + x2) / 2, (y + y2) / 2, k + l, k, a, hex(0x9aa0cc), .8f, z);
    dab((x + x2) / 2 + k * .25f, (y + y2) / 2 - k * .25f, (k + l) * .55f, k * .5f, a, hex(0xffe6bf), .95f, z);
  }
  /** "7 g" in wet paint: it shakes in the spray, then cracks into some twenty flat pieces of its strokes, which fall behind the knot. */
  void seven(float t) {
    static const std::vector<std::vector<P2>> strokes{
      {{0, 0}, {.5f, -.02f}, {1, .02f}, {.72f, .6f}, {.5f, 1.15f}, {.38f, 1.7f}},
      {{2.45f, .78f}, {2.2f, .60f}, {1.85f, .72f}, {1.75f, 1.12f}, {1.95f, 1.45f}, {2.3f, 1.38f}, {2.48f, 1.05f}, {2.5f, .66f}, {2.5f, 1.2f}, {2.46f, 1.75f}, {2.2f, 2.12f}, {1.8f, 2.02f}}};
    struct Dab { P2 at; float wide; P3 paint; };
    static const std::vector<std::vector<Dab>> pieces = [] {
      std::vector<std::vector<Dab>> out; int n = 0;
      for (const auto& k : strokes) {
        std::vector<P3> c; for (P2 p : k) c.push_back({p.x, p.y, 0});
        c = through(c, .045f);
        int left = 0;
        for (size_t i = 0; i < c.size(); ++i, ++n) {
          if (left-- <= 0) { left = 3 + int(12 * rnd(int(out.size()), 41)); out.push_back({}); }
          out.back().push_back({{c[i].x, c[i].y}, 22 + 7 * std::sin(5.f * i / c.size()) + 5 * rnd(n, 4), lerp(hex(0xffe9bd), hex(0xffc46a), clamp01(.9f * rnd(n, 5) * rnd(n, 6) + .35f * c[i].y - .25f))});
        }
      }
      return out;
    }();
    const float a = t - SLAM2, in = spring(a, 9, 26), shake = 13 * std::exp(-3.2f * a) + 2.5f, size = 150 * (.55f + .45f * in), alpha = clamp01(a * 12);
    for (int pass = 0; pass < 2; ++pass) for (int j = 0; j < int(pieces.size()); ++j) {
      const auto& piece = pieces[j];
      const float late = std::max(0.f, a - .70f - .10f * rnd(j, 42)), whole = 1 - smooth1(.22f, .47f, late), turn = 7 * late * (rnd(j, 43) - .5f), ca = std::cos(turn), sa = std::sin(turn);
      if (whole < .03f) continue;
      const P2 mid = piece[piece.size() / 2].at, fly{late * 300 * (rnd(j, 44) - .62f), 2700 * late * late - late * 160 * rnd(j, 45)};
      const float deep = late > 0 ? 1 / 40.f : 1e9f;  // Whatever stands near hides a falling piece.
      for (const Dab& d : piece) {
        P2 q = (d.at - mid) * whole; q = {q.x * ca - q.y * sa, q.x * sa + q.y * ca};
        const float x = 400 + (mid.x + q.x - 1.2f) * size + shake * std::sin(t * 71 + (d.at.x > 1.6f) * 2) + fly.x, y = 590 + (mid.y + q.y - 2.f) * size + shake * std::cos(t * 83 + d.at.x) + fly.y, r0 = d.wide * whole;
        if (!pass) dab((x + 5 * whole) * S, (y + 7 * whole) * S, (r0 + 6 * whole) * S, (r0 + 5 * whole) * S, 0, hex(0x2a1236), alpha * .9f, deep, false, .12f);
        else dab(x * S, y * S, r0 * S, r0 * .9f * S, 0, d.paint, alpha, deep, false, .10f);
      }
    }
  }
  /** Light in the air around the cross. */
  void halo(const Stage& s) {
    float x, y, z; P3 p = s.shoes[0].pose.cord({0, 3.5f, 9});
    if (on_frame(p, x, y, z)) dab(x, y, 520 * S, 520 * S, 0, hex(0xff5a35), .085f * w.light.glow, 1e9f, true);
  }

  /** Rough paper under the paint, darker corners, a soft shoulder for the lights, and the bytes of the picture. */
  void finish() {
    bytes.resize(size_t(W) * H * 3);
#pragma omp parallel for schedule(dynamic, 16)
    for (int y = 0; y < H; ++y) {
      alignas(64) float v[3][16];
      for (int x = 0; x < W; x += 16) {
        size_t o = size_t(y) * w.eye.stride + x;
        F X = (F(float(x)) + lane) * F(1 / S), Y((y + .5f) / S);
        F tooth = noise2(X * F(.42f), Y * F(.42f), 200) * F(.5f) + noise2(X * F(.16f), Y * F(.16f), 201) * F(.5f) - F(.5f);
        F fiber = noise2(X * F(.02f), Y * F(.3f), 202) * F(.5f) + noise2(X * F(.3f), Y * F(.02f), 203) * F(.5f) - F(.5f);
        F cx = (X - F(540.f)) * F(1 / 540.f), cy = (Y - F(960.f)) * F(1 / 960.f);
        F k = (F(1.f) + tooth * F(.075f) + fiber * F(.06f)) * (F(1.f) - smooth(F(.7f), F(2.1f), cx * cx + cy * cy) * F(.38f)) * F(1.06f);
        const std::vector<float>* from[3] = {&r, &g, &b};
        for (int j = 0; j < 3; ++j) {
          F c = vmax(F(_mm512_loadu_ps(&(*from[j])[o])) * k, 0.f);
          c = sel(c > F(.6f), F(1.f) - F(.4f) * vexp((F(.6f) - c) * F(1 / .4f)), c);
          F root = vsqrt(c), h = F(.662002687f) * root + F(.684122060f) * vsqrt(root) - F(.323583601f) * vsqrt(vsqrt(root)) - F(.0225411470f) * c;
          h = sel(c < F(.0031308f), c * F(12.92f), h);
          _mm512_store_ps(v[j], (sat(h) * F(255.f) + F(.5f)).v);
        }
        for (int i = 0; i < 16 && x + i < W; ++i) for (int j = 0; j < 3; ++j) bytes[(size_t(y) * W + x + i) * 3 + j] = (unsigned char)v[j][i];
      }
    }
  }
};

/** film <words.raw> <scale> <seconds...>  or  film <words.raw> <scale> from <first> <count>: raw RGB frames on standard output. */
int main(int count, char** words) {
  if (count < 4) return 2;
  float scale = float(std::atof(words[2]));
  std::vector<float> times;
  if (count > 5 && !std::strcmp(words[3], "from")) for (int i = 0; i < std::atoi(words[5]); ++i) times.push_back((std::atoi(words[4]) + i) / 30.f);
  else for (int i = 3; i < count; ++i) times.push_back(float(std::atof(words[i])));
  static Film film(scale);
  if (FILE* f = std::fopen(words[1], "rb")) { std::vector<unsigned char> a(1024 * 160); if (std::fread(a.data(), 1, a.size(), f)) for (size_t i = 0; i < a.size(); ++i) film.w.words.a[i] = a[i] / 255.f; std::fclose(f); }
  for (float t : times) {
    auto from = std::chrono::steady_clock::now();
    film.frame(t);
    std::fwrite(film.bytes.data(), 1, film.bytes.size(), stdout);
    if (times.size() < 40) std::fprintf(stderr, "%.2f: %.2f s\n", t, std::chrono::duration<double>(std::chrono::steady_clock::now() - from).count());
  }
}
