/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The ghost: a soft skin around a line. It lies along the road and sits up, and both poses have the same corners, so one melts into the other; to sleep it gets a skin of its own. */
#pragma once
#include "traffic.h"

/** Half sizes along x and y of a flat piece of the face, where it lies, and how it feels. */
struct Patch { P3 at, x, y; float open = .5f; };
struct Ghost {
  static constexpr int ALONG = 44, ROUND = 32;
  std::vector<P3> body;          ///< Corners of the skin, from the crown to the end of the tail.
  std::vector<P3> middle;        ///< The line inside it, which lights the ground.
  std::vector<float> wide;
  Patch eye[2], mouth;
  Mesh own;                      ///< A skin of its own, where the pose is no line; then `body` is not drawn.
  std::vector<std::vector<P3>> arms;  ///< Lines from the shoulder to the hand.
  float alpha = 1, pale = 0, slant = 0, look_x = 0, look_y = 0, glow = 1, mean = 0, arm = .2f;
};
struct Slice { P3 c, side, up; float w, h; };
inline void wrap(Ghost& g, const std::function<Slice(float)>& at) {
  for (int k = 0; k <= Ghost::ALONG; ++k) {
    float q = float(k) / Ghost::ALONG; q = q < .3f ? q * q / .3f * .6f + q * .4f : q;
    Slice s = at(q);
    g.middle.push_back(s.c); g.wide.push_back(s.w);
    for (int j = 0; j <= Ghost::ROUND; ++j) { float a = 6.2831853f * j / Ghost::ROUND; g.body.push_back(s.c + s.side * (s.w * std::cos(a)) + s.up * (s.h * std::sin(a))); }
  }
}
/** Stretched out on the ring: the crown at `head`, the tail `length` further down the road; `upright` turns the face to the viewer. */
inline Ghost lying(float head, float length, float wide, float t, float upright) {
  Ghost g;
  auto frame = [&](float s, float side) { P2 a = ring_at(s, RING + side); return P3{a.x, a.y, 0}; };
  auto drift = [&](float q) { return (.75f * std::sin(q * 7.5f - t * 3.4f) + .3f * std::sin(q * 15 - t * 5)) * q * q; };
  wrap(g, [&](float q) {
    float s = head + q * length, hq = 2.9f / length, dome = q < hq ? std::sqrt(std::max(0.f, 1 - sq1((hq - q) / hq))) : 1;
    float w = wide * dome * (1 - .24f * smooth1(hq, hq * 2.2f, q)) * std::pow(std::max(0.f, 1 - sq1(std::max(0.f, q - .3f) / .7f)), .8f) * (1 + .05f * std::sin(q * 22 - t * 6));
    float r = RING + drift(q); P2 o = unit(P3{ring_at(s).x, ring_at(s).y, 0}).x == 0 ? P2{1, 0} : ring_at(s, 1.f);
    return Slice{frame(s, r - RING) + P3{0, 0, .32f}, {o.x, o.y, 0}, {0, 0, 1}, std::max(w, .02f), std::max(.62f * w / wide, .01f)};
  });
  float es = head + 1.95f; P2 o = ring_at(es, 1.f), d = ring_dir(es);
  P3 side{o.x, o.y, 0}, up{-d.x * upright, -d.y * upright, 0};
  // The face is not a mirror image when it is turned over.
  P3 right = cross(up, {0, 0, 1});
  for (int i = 0; i < 2; ++i) g.eye[i] = {frame(es, 0) + right * ((i ? 1 : -1) * wide * .60f) + P3{0, 0, .92f}, right * (wide * .215f), up * (wide * .27f), .5f};
  g.mouth = {frame(head + (upright > 0 ? 3.4f : .75f), 0) + P3{0, 0, .95f}, right * (wide * .16f), up * (wide * .10f), 0};
  for (int i = 0; i < 2; ++i) {
    float k = i ? 1.f : -1.f, sw = .35f * std::sin(t * 5 + i * 2);
    std::vector<P3> a;
    for (int j = 0; j <= 26; ++j) { float q = j / 26.f; a.push_back(frame(head + 3.6f - q * 1.5f + sw * q + 1.4f * q * q * (upright > 0 ? .2f : .2f), k * (wide * .70f + 1.0f * std::sin(q * 1.6f))) + P3{0, 0, .35f}); }
    g.arms.push_back(a);
  }
  g.arm = .30f;
  (void)side;
  return g;
}
/** Sitting up as ghosts do, `tall` high, looking along `face`. */
inline Ghost sitting(P2 at, P2 face, float tall, float wide, float t, float raise = 0) {
  Ghost g;
  P3 d{face.x, face.y, 0}, side = cross(d, {0, 0, 1}) * -1, o{at.x, at.y, 0};
  auto lean = [&](float q) { return side * (.06f * tall * std::sin(t * 2.1f - q * 3) * (1 - q)); };
  wrap(g, [&](float q) {
    float dome = q < .28f ? std::sqrt(std::max(0.f, 1 - sq1((.28f - q) / .28f))) : 1;
    float w = wide * dome * (.80f - .08f * smooth1(.25f, .6f, q) + .30f * smooth1(.6f, 1.f, q)) * (1 + .03f * std::sin(q * 14 - t * 4));
    return Slice{o + lean(q) + P3{0, 0, tall * (1 - q) + .02f}, side, d, std::max(w, .01f), std::max(w * .82f, .01f)};
  });
  // A wavy hem.
  for (int k = Ghost::ALONG - 8; k <= Ghost::ALONG; ++k) for (int j = 0; j <= Ghost::ROUND; ++j) {
    float q = float(k - Ghost::ALONG + 8) / 8, a = 6.2831853f * j / Ghost::ROUND;
    g.body[size_t(k) * (Ghost::ROUND + 1) + j].z += q * tall * .055f * (1 + std::sin(a * 6 + t * 2.5f));
  }
  P3 head = o + lean(.25f);
  for (int i = 0; i < 2; ++i) g.eye[i] = {head + side * ((i ? 1 : -1) * wide * .31f) + d * (wide * .68f) + P3{0, 0, tall * .735f}, side * (wide * .185f), P3{0, 0, wide * .235f}, .5f};
  g.mouth = {head + d * (wide * .69f) + P3{0, 0, tall * .52f}, side * (wide * .19f), P3{0, 0, wide * .19f}, 0};
  for (int i = 0; i < 2; ++i) {
    float k = i ? 1.f : -1.f; std::vector<P3> a;
    for (int j = 0; j <= 26; ++j) {
      float q = j / 26.f, up = raise * (.42f * q + .32f * q * q) + (1 - raise) * (-.20f * q);
      a.push_back(o + lean(.45f) + side * (k * wide * (.60f + (.28f + .62f * raise) * q)) + d * (wide * .35f * q * (1 - raise * .5f)) + P3{0, 0, tall * (.50f + up)});
    }
    g.arms.push_back(a);
  }
  g.arm = .13f * wide;
  return g;
}
/** Lying down to sleep at the foot of the post at `post`. The ghost of `sitting` sinks into a bun as `sink` goes from 0 to 1, and as `reach`
 * does, its tail grows out of its back and runs around the post until the tip lies before its face. With both at 0 this is `sitting`
 * itself, corner for corner, so that one can take over from the other. The body is one distance field and gets its own skin in every
 * frame, and the face is laid on that skin from in front, so nothing tears and no eye floats. */
inline Ghost nestling(P2 at, P2 face, float tall, float wide, float t, P2 post, float sink, float reach) {
  Ghost g = sitting(at, face, tall, wide, t);
  const float still = 1 - sink, crown = lerp(.28f, .94f, sink), flare = lerp(.30f, .10f, sink), lean = .06f * tall * still;
  const P3 d{face.x, face.y, 0}, side = cross(d, {0, 0, 1}) * -1, o{at.x, at.y, 0};
  // The tail: beads along an arc around the post, from inside the body to a thin tip.
  const P2 from = at - post; const float start = std::atan2(from.y, from.x), away = len(from);
  constexpr int BEADS = 26; std::vector<P3> bead; std::vector<float> fat;
  for (int i = 0; i <= BEADS; ++i) {
    float v = float(i) / BEADS, r = .40f * wide * smooth1(0, .22f, reach) * std::pow(1 - v, .62f) * (1 + .05f * std::sin(v * 7 - t * 2.4f)) + .022f * smooth1(0, .22f, reach);
    float a = start + reach * 4.75f * v, far = lerp(away, .285f + r, smooth1(0, .20f, v * reach));
    bead.push_back({post.x + std::cos(a) * far, post.y + std::sin(a) * far, r * .92f + .02f}); fat.push_back(r);
  }
  auto tail = [&](P3 p, float* where) {
    float best = 1e9f;
    for (int i = 0; i < BEADS; ++i) {
      P3 e = bead[i + 1] - bead[i], q = p - bead[i]; float h = clamp01(dot(q, e) / std::max(1e-9f, dot(e, e))), f = len(q - e * h) - lerp(fat[i], fat[i + 1], h);
      if (f < best) { best = f; if (where) *where = (i + h) / BEADS; }
    }
    return best;
  };
  Field body = [&](P3 p) {
    P3 l = p - o; float q = 1 - (l.z - .02f) / tall, qc = clamp01(q), bend = lean * std::sin(t * 2.1f - qc * 3) * (1 - qc);
    float x = dot(l, side) - bend, y = dot(l, d) / .82f;
    float w = wide * (.80f - .08f * still * smooth1(.25f, .6f, qc) + flare * smooth1(.6f, 1.f, qc)) * (1 + .03f * std::sin(qc * 14 - t * 4));
    float f = (std::sqrt((x * x + y * y) / (w * w) + sq1(std::max(0.f, crown - q) / crown)) - 1) * std::min(w * .82f, crown * tall);
    float hem = .02f + still * tall * .055f * (1 + std::sin(std::atan2(y, x) * 6 + t * 2.5f)) * clamp01((q - .82f) / .18f);
    return std::max(f, hem - l.z);
  };
  Field all = [&](P3 p) { return reach > .001f ? std::max(weld(body(p), tail(p, nullptr), .16f), .02f - p.z) : body(p); };
  const float room = wide * 1.25f + .05f;
  P3 lo{std::min(at.x - room, post.x - .72f), at.y - room, -.02f}, hi{std::max(at.x + room, post.x + .72f), std::max(at.y + room, post.y + .72f), tall + .08f};
  g.own = skin(all, lo, hi, .024f, SKIN);
  for (Vert& v : g.own.v) {
    float q = clamp01(1 - (v.p.z - .02f) / tall), u = q < .3f ? (std::sqrt(.16f + 8 * q) - .4f) / 4 : q, along = 0; u *= 1 - .62f * sink; u = std::max(u, lerp(u, .95f, sink * smooth1(.10f, .02f, v.p.z)));
    if (reach > .001f) { float f = tail(v.p, &along), b = body(v.p); u = lerp(u, std::max(lerp(.20f, .68f, along), .9f * smooth1(.08f, .02f, v.p.z)), smooth1(-.06f, .06f, b - f)); }
    v.u = u; v.v = 0;
  }
  // The road is lit by the bun and by the tail.
  for (size_t i = 0; i < g.middle.size(); ++i) if (i % 2) { size_t b = std::min<size_t>(BEADS, i * BEADS / g.middle.size()); g.middle[i] = lerp(g.middle[i], bead[b], reach); g.wide[i] = lerp(g.wide[i], fat[b], reach); }
  // The face looks a little up from its pillow, and one cheek hangs.
  const float nod = .42f * sink, roll = -.13f * sink;
  const P3 out = unit(d * std::cos(nod) + P3{0, 0, std::sin(nod)}), high = unit(P3{0, 0, 1} - out * out.z), up = unit(high * std::cos(roll) + side * std::sin(roll)), across = unit(side * std::cos(roll) - high * std::sin(roll));
  const P3 heart = o + side * (lean * std::sin(t * 2.1f - .75f) * .75f) + P3{0, 0, tall * .5f};
  auto on_skin = [&](float x, float y, float above) {
    P3 p = heart + across * x + up * y + out * 1.2f; for (int i = 0; i < 48; ++i) p = p - out * std::clamp(all(p) * .8f, -.02f, .08f);
    return p + out * above;
  };
  const float apart = wide * lerp(.31f, .34f, sink), sag = tall * lerp(.235f, .06f, sink);
  for (int i = 0; i < 2; ++i) {
    P3 a = on_skin((i ? 1 : -1) * apart, sag, .03f), b = g.eye[i].at; float k = smooth1(0, .25f, sink);
    g.eye[i] = {lerp(b, a, k), across * (wide * .185f), up * (wide * .235f), .5f};
  }
  P3 a = on_skin(0, tall * lerp(.02f, -.19f, sink), .03f); g.mouth = {lerp(g.mouth.at, a, smooth1(0, .25f, sink)), across * (wide * lerp(.19f, .11f, sink)), up * (wide * lerp(.19f, .10f, sink)), 0};
  // The hands go under the blanket.
  const float tuck = smooth1(0, .45f, sink); g.arm *= 1 - .5f * tuck;
  for (auto& arm : g.arms) for (P3& p : arm) p = lerp(p, heart + (p - heart) * .25f, tuck);
  if (tuck >= 1) g.arms.clear();
  return g;
}
inline Ghost melt(Ghost a, const Ghost& b, float t) {
  for (size_t i = 0; i < a.body.size(); ++i) a.body[i] = lerp(a.body[i], b.body[i], t);
  for (size_t i = 0; i < a.middle.size(); ++i) { a.middle[i] = lerp(a.middle[i], b.middle[i], t); a.wide[i] = lerp(a.wide[i], b.wide[i], t); }
  for (int i = 0; i < 2; ++i) for (size_t j = 0; j < a.arms[i].size(); ++j) a.arms[i][j] = lerp(a.arms[i][j], b.arms[i][j], t);
  auto patch = [&](Patch& p, const Patch& q) { p.at = lerp(p.at, q.at, t); p.x = lerp(p.x, q.x, t); p.y = lerp(p.y, q.y, t); p.open = lerp(p.open, q.open, t); };
  patch(a.eye[0], b.eye[0]); patch(a.eye[1], b.eye[1]); patch(a.mouth, b.mouth);
  a.arm = lerp(a.arm, b.arm, t);
  return a;
}
/** The ghost's skin, arms, and face as meshes; `number` ties them to its feelings in the painter. */
inline void raise(const Ghost& g, int number, std::vector<Mesh>& out, std::vector<Mesh>& face) {
  auto tube = [&](const std::vector<P3>& p, const std::vector<P3>& mid, int round, float from, float to) {
    Mesh m; m.mat = SKIN; m.obj = number;
    int rows = int(p.size()) / (round + 1);
    for (int k = 0; k < rows; ++k) for (int j = 0; j <= round; ++j) m.v.push_back({p[size_t(k) * (round + 1) + j], {}, lerp(from, to, float(k) / (rows - 1)), float(j)});
    for (int k = 0; k + 1 < rows; ++k) for (int j = 0; j < round; ++j) { int a = k * (round + 1) + j; m.quad(a, a + 1, a + round + 2, a + round + 1); }
    m.normals();
    for (int k = 0; k < rows; ++k) {
      Vert &a = m.v[size_t(k) * (round + 1)], &b = m.v[size_t(k) * (round + 1) + round]; a.n = b.n = unit(a.n + b.n);
      for (int j = 0; j <= round; ++j) { Vert& v = m.v[size_t(k) * (round + 1) + j]; if (dot(v.n, v.p - mid[k]) < 0) v.n = v.n * -1; }
    }
    out.push_back(std::move(m));
  };
  if (g.own.v.empty()) tube(g.body, g.middle, Ghost::ROUND, 0, 1); else { out.push_back(g.own); out.back().obj = number; }
  for (const auto& a : g.arms) {
    std::vector<P3> p, mid;
    for (size_t j = 0; j < a.size(); ++j) {
      float q = float(j) / (a.size() - 1), r = g.arm * (.72f + .75f * smooth1(.55f, .82f, q)) * std::sqrt(std::max(.0004f, 1 - sq1(std::max(0.f, q - .80f) / .20f)));
      P3 d = unit(a[std::min(j + 1, a.size() - 1)] - a[j ? j - 1 : 0]), s = unit(cross(d, std::fabs(d.z) > .8f ? P3{0, 1, 0} : P3{0, 0, 1})), u = cross(s, d);
      mid.push_back(a[j]);
      for (int i = 0; i <= 12; ++i) { float w = 6.2831853f * i / 12; p.push_back(a[j] + s * (r * std::cos(w)) + u * (r * std::sin(w))); }
    }
    tube(p, mid, 12, .1f, .1f);
  }
  auto flat = [&](const Patch& q, int mat, int obj) {
    Mesh m; m.mat = mat; m.obj = obj; P3 n = unit(cross(q.x, q.y));
    for (auto [u, v] : {std::pair{-1.2f, -1.2f}, {1.2f, -1.2f}, {1.2f, 1.2f}, {-1.2f, 1.2f}}) m.v.push_back({q.at + q.x * u + q.y * v, n, u, v});
    m.quad(0, 1, 2, 3); face.push_back(std::move(m));
  };
  flat(g.eye[0], EYE, number * 2); flat(g.eye[1], EYE, number * 2 + 1);
  if (g.mouth.open > .02f) flat(g.mouth, MOUTH, number);
}
