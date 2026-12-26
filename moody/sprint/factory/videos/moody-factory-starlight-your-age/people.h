/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** People as shapes grown from tapered limbs: shadows on a curtain, a walker in profile, and one figure from behind. */
#pragma once
#include "paint.h"

inline P2 polar(float angle, float r) { return {std::cos(angle) * r, std::sin(angle) * r}; }

/** A body: limbs that run from `ra` to `rb` thick, each welded to the ones before it over `k` units. */
struct Body {
  struct Limb { P2 a, b; float ra, rb, k; };
  std::vector<Limb> limbs;
  Body& limb(P2 a, P2 b, float ra, float rb, float k = 5) { limbs.push_back({a, b, ra, rb, k}); return *this; }
  Body& dot(P2 a, float r, float k = 5) { return limb(a, a + P2{.01f, 0}, r, r, k); }
  /** Two bones from `a` to `b` whose middle joint bends to the side of `bend`; returns that joint. */
  P2 joint(P2 a, P2 b, float l1, float l2, float bend, float r0, float r1, float r2, float k = 4) {
    P2 d = b - a; float l = std::min(len(d), (l1 + l2) * .999f), along = (l * l + l1 * l1 - l2 * l2) / (2 * std::max(l, .01f)), up = std::sqrt(std::max(0.f, l1 * l1 - along * along)) * bend;
    P2 u = d * (1 / std::max(len(d), .01f)), m = a + u * along + P2{-u.y, u.x} * up, e = a + u * l;
    limb(a, m, r0, r1, k); limb(m, e, r1, r2, std::min(k, 3.f));
    return m;
  }
  /** A hand at `p` that looks along `angle`: a palm, a thumb, and four fingers spread by `open`; `point` leaves only the first one out. */
  void hand(P2 p, float angle, float size, float open, float point = 0, float side = 1) {
    dot(p + polar(angle, size * .45f), size * .47f, size * .3f);
    for (int i = 0; i < 4; ++i) {
      float a = angle + side * (i - 1.5f) * (.12f + .26f * open), far = size * (i == 0 || i == 3 ? .92f : 1.06f) * lerp(.75f, 1.f, open);
      if (i == 0) { a = lerp(a, angle, point); far = lerp(far, size * 1.35f, point); } else far *= 1 - .5f * point;
      P2 root = p + polar(angle + side * (i - 1.5f) * .42f, size * .62f);
      limb(root, root + polar(a, far), size * .155f, size * .105f, size * .08f);
    }
    P2 root = p + polar(angle - side * .9f, size * .35f);
    limb(root, root + polar(angle - side * lerp(.5f, 1.05f, open), size * .72f), size * .17f, size * .12f, size * .12f);
  }
  F dist(F x, F y) const {
    F d(1e6f);
    for (const Limb& l : limbs) {
      float ex = l.b.x - l.a.x, ey = l.b.y - l.a.y;
      F wx = x - F(l.a.x), wy = y - F(l.a.y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / std::max(1e-6f, ex * ex + ey * ey)));
      F q = vsqrt(sq(wx - h * F(ex)) + sq(wy - h * F(ey))) - mix(F(l.ra), F(l.rb), h);
      d = smin(d, q, std::max(l.k, .05f));
    }
    return d;
  }
  void box(float& x0, float& y0, float& x1, float& y1) const {
    x0 = y0 = 1e9f; x1 = y1 = -1e9f;
    for (const Limb& l : limbs) {
      float r = std::max(l.ra, l.rb) + 3;
      x0 = std::min({x0, l.a.x - r, l.b.x - r}); x1 = std::max({x1, l.a.x + r, l.b.x + r}); y0 = std::min({y0, l.a.y - r, l.b.y - r}); y1 = std::max({y1, l.a.y + r, l.b.y + r});
    }
  }
};

/** Where a body stands on the picture and how large it is. */
struct Place {
  P2 at; float size = 1, turn = 1;
  P2 operator()(P2 p) const { return at + P2{p.x * turn, p.y} * size; }
};
/** Fills a body with `paint(x, y, d)`: its own coordinates and how deep inside its edge the pixel lies. */
template <class T> void draw(const Brush& b, const Body& q, Place at, float soft, float alpha, const T& paint) {
  if (q.limbs.empty() || alpha <= 0) return;
  float x0, y0, x1, y1; q.box(x0, y0, x1, y1);
  P2 a = at({x0, y0}), c = at({x1, y1});
  float e = std::max(soft, b.k * .7f / at.size), m = e * at.size + 1;
  if (a.x > c.x) std::swap(a.x, c.x);
  if (!b.sees(a.x - m, a.y - m, c.x + m, c.y + m)) return;
  b.fill(a.x - m, a.y - m, c.x + m, c.y + m, [&](F x, F y, V3& col, F& cover) {
    F X = (x - F(at.at.x)) * F(at.turn / at.size), Y = (y - F(at.at.y)) * F(1 / at.size), d = q.dist(X, Y);
    cover = (F(1.f) - smooth(F(-e), F(e), d)) * F(alpha);
    col = paint(X, Y, -d);
  });
}

/** The parent in profile who lifts the newborn; `up` raises it and `open` spreads its hand. Coordinates are the small window's. */
inline Body cradle(float t, float up, float open) {
  Body q;
  float sway = std::sin(t * 1.7f) * 1.5f, look = up * 4;
  P2 head{-44 + sway, -26 - look * .4f}, chest{-52 + sway * .6f, 28}, baby{lerp(4, 24, up) + sway, lerp(50, -8, up) + std::sin(t * 2.6f) * 1.5f};
  q.limb({-58, 132}, chest, 38, 27, 1).limb(chest, {-49 + sway, 4}, 25, 9, 14).limb({-49 + sway, 4}, head + P2{-2, 10}, 9, 9, 6);
  // The head: a skull, a face that looks at the child, a nose, a chin, and a loose knot of hair.
  q.limb(head + P2{-4, -5}, head + P2{3, 3}, 20, 17, 6).limb(head + P2{14, 2}, head + P2{21, 5 - look * .5f}, 4.2f, 2.2f, 5).dot(head + P2{13, 15 - look * .3f}, 5.5f, 7);
  q.limb(head + P2{-14, -10}, head + P2{-25, -4}, 15, 12, 7).dot(head + P2{-31, -17}, 11, 3);
  for (int i = 0; i < 4; ++i) q.limb(head + P2{-30, -20.f + i * 6}, head + P2{-42 - 2.f * i, -26.f + i * 12 + std::sin(t * 2 + i) * 1.5f}, 1.4f, .5f, 2);
  // Both arms go under the child.
  P2 under = baby + P2{-7, 13}, back = baby + P2{-9, -5};
  q.joint(chest + P2{8, -10}, under, 38, 40, 1, 11, 8, 5.2f, 8); q.limb(under, under + P2{17, 2}, 5, 3, 3);
  q.joint(chest + P2{12, -14}, back, 36, 38, 1, 9, 7, 5, 6); q.limb(back, back + P2{4, -12}, 4.6f, 2.6f, 3);
  // The newborn: a bundle with a big head, a tuft, a foot, and one arm that reaches for the glass.
  q.limb(baby + P2{-3, 0}, baby + P2{18, 9}, 12, 10, 3).limb(baby + P2{20, 9}, baby + P2{31, 5 + std::sin(t * 6) * 2}, 5, 3.4f, 3).limb(baby + P2{31, 5}, baby + P2{33, -1}, 3, 2, 2);
  P2 crown = baby + P2{-1, -19};
  q.dot(crown, 13.5f, 2).limb(crown + P2{10, 1}, crown + P2{14, 0}, 3, 2, 3).limb(crown + P2{0, -12}, crown + P2{4, -19}, 2, .5f, 2);
  P2 wrist = lerp(baby + P2{20, -8}, baby + P2{31, -29}, open);
  q.limb(baby + P2{7, -4}, wrist, 5, 3.4f, 3);
  q.hand(wrist, lerp(-.3f, -1.05f, open) + std::sin(t * 5) * .1f, 10.5f, open);
  return q;
}

/** A child of one year who gets up, takes two steps, and sits down with a bump. */
inline Body toddler(float t) {
  const float floor = 113;
  float stand = ease(2.72f, 3.28f, t) * (1 - ease(4.92f, 5.10f, t)), crouch = std::sin(3.14f * clamp01((t - 2.62f) / .34f)) * 5;
  float wobble = std::sin(t * 9.5f) * std::exp(-std::pow((t - 3.5f) / .35f, 2.f)) * 7 + std::sin(t * 11) * std::exp(-std::pow((t - 4.8f) / .2f, 2.f)) * 9;
  float bump = t > 5.08f ? std::exp(-(t - 5.08f) * 7) * std::sin((t - 5.08f) * 21) * 7 : 0;
  float one = ease(3.72f, 4.16f, t), two = ease(4.2f, 4.66f, t), x = lerp(-52, -20, one) + 34 * two;
  P2 hip{x + 2, lerp(floor - 13, floor - 45, stand) + crouch + bump - 3 * std::sin(3.14f * one) - 3 * std::sin(3.14f * two)};
  P2 chest = hip + P2{wobble * .6f + 3 * stand - 5 * ease(4.86f, 5.08f, t) * (1 - ease(5.1f, 5.3f, t)), -30}, head = chest + P2{wobble * .5f + 2, -27 + bump * .4f};
  float lx = -58 + 46 * one, rx = -44 + 66 * two;
  P2 left{lerp(hip.x + 30, lx + 0, stand), floor - 4 - 10 * std::sin(3.14f * one)}, right{lerp(hip.x + 26, rx, stand), floor - 4 - 10 * std::sin(3.14f * two)};
  Body q;
  q.limb(hip, chest, 14.5f, 12.5f, 6).dot(hip + P2{-5, 2}, 13.5f, 6).limb(chest + P2{0, -8}, head + P2{0, 8}, 7, 8, 5);
  q.dot(head, 20.5f, 4).dot(head + P2{9, 7}, 12, 6).limb(head + P2{17, 2}, head + P2{23, 2}, 3.5f, 2.2f, 4);
  q.limb(head + P2{-3, -18}, head + P2{3 - wobble * .3f, -24}, 5, 3, 6).limb(head + P2{3 - wobble * .3f, -24}, head + P2{8 - wobble * .4f + std::sin(t * 7), -22}, 2.6f, 1.2f, 1.5f).dot(head + P2{-15, 3}, 4.5f, 3);
  float bend = lerp(-.95f, -.5f, stand);
  for (P2 foot : {left, right}) { q.joint(hip + P2{0, 4}, foot, 22, 21, bend, 8.6f, 6.8f, 5.6f, 3); q.limb(foot, foot + P2{10, 1 - 6 * (1 - stand)}, 5.2f, 4.2f, 3); }
  // Arms out for balance; after the bump they fly up, and then they clap.
  float fly = ease(4.95f, 5.12f, t), clap = ease(5.3f, 5.45f, t) * (.5f + .5f * std::sin((t - 5.35f) * 17));
  P2 h1 = chest + P2{lerp(26, 27, fly), lerp(-8 + wobble, -32 + clap * 20, fly)}, h2 = chest + P2{lerp(-24, 18, fly), lerp(-10 - wobble, -36 + clap * 18, fly)};
  h1 = lerp(hip + P2{20, 8}, h1, std::max(stand, fly)); h2 = lerp(hip + P2{-16, 12}, h2, std::max(stand, fly));
  q.joint(chest + P2{3, -8}, h1, 16, 15, .6f, 6.5f, 5.2f, 4.2f, 4); q.hand(h1, std::atan2(h1.y - chest.y + 6, h1.x - chest.x), 8, 1);
  q.joint(chest + P2{-2, -8}, h2, 16, 15, -.6f, 6.5f, 5.2f, 4.2f, 4); q.hand(h2, std::atan2(h2.y - chest.y + 6, h2.x - chest.x), 8, 1, 0, -1);
  return q;
}
/** The arms that wait for the child at the edge of the window. */
inline Body waiting(float t) {
  Body q;
  float reach = ease(3.1f, 3.6f, t) * 9 + 3 * std::sin(t * 2.3f), joy = std::sin(t * 14) * 3 * ease(5.2f, 5.4f, t);
  P2 head{88, 2 + joy * .5f};
  q.limb({116, 130}, {108, 52}, 40, 27, 1).limb({106, 40}, head + P2{4, 10}, 12, 9, 8).limb(head + P2{4, -4}, head + P2{-2, 3}, 20, 17, 5).limb(head + P2{-16, 3}, head + P2{-22, 6}, 4, 2.2f, 4).dot(head + P2{-11, 16}, 5.5f, 6);
  q.limb(head + P2{14, -8}, head + P2{25, -2}, 15, 12, 6).dot(head + P2{31, -14}, 11, 3);
  P2 a{58 - reach, 66 + joy}, c{62 - reach, 88 - joy};
  q.joint({98, 48}, a, 28, 27, -1, 10, 7, 5, 6); q.hand(a, 3.2f, 9.5f, .8f);
  q.joint({100, 58}, c, 28, 27, -1, 10, 7, 5, 6); q.hand(c, 3.05f, 9.5f, .8f, 0, -1);
  return q;
}

/** The two shadows of the last window, back to front: the bodies, and the arms that lie on them. */
struct Family {
  enum { PARENT, CHILD, SEAT, REAR, BACK, POINT, ALL };
  Body part[ALL];
  /** Where each arm grows out of its body: no line is drawn there. */
  P2 root[ALL] = {{-900, 0}, {-900, 0}};
  F dist(F x, F y, int from = 0, int to = ALL) const { F d(1e6f); for (int i = from; i < to; ++i) d = vmin(d, part[i].dist(x, y)); return d; }
  void box(float& x0, float& y0, float& x1, float& y1) const {
    x0 = y0 = 1e9f; x1 = y1 = -1e9f;
    for (const Body& q : part) { float a, b, c, d; q.box(a, b, c, d); x0 = std::min(x0, a); y0 = std::min(y0, b); x1 = std::max(x1, c); y1 = std::max(y1, d); }
  }
};
/**
 * The person from the path, years later, with a child held against the chest: one forearm and its hand under the seat,
 * the other arm around the back. `point` lifts the child's arm toward the star along `aim` while its other hand stays
 * on the parent's shoulder; the parent looks down at the child, then along the finger. The two rock from foot to foot.
 */
inline Family family(float t, float point, float follow, float aim) {
  Family f; Body &parent = f.part[Family::PARENT], &seatArm = f.part[Family::SEAT], &child = f.part[Family::CHILD], &rear = f.part[Family::REAR], &back = f.part[Family::BACK], &pointing = f.part[Family::POINT];
  const float rock = std::sin(t * 1.55f), sway = 2.6f * rock, dip = 1.3f * std::cos(t * 3.1f) + 1.6f * std::sin(3.1416f * clamp01((t - 24.35f) / .6f)), breath = std::sin(t * 2.1f) * .5f;
  // The parent: hips under the load, chest leaning back from it.
  P2 hip{58 - sway * .5f, 134}, chest{55 + sway * .6f, 40 + dip * .5f}, nape{57 + sway * .8f, 8 + dip * .5f};
  parent.limb(hip, chest, 37, 28.5f + breath, 1).limb(chest + P2{-1, -14}, nape + P2{1, 6}, 24, 15, 9);
  const float turn = lerp(-.30f, .40f, follow) + .03f * std::sin(t * 2.3f) - .02f * rock, ca = std::cos(turn), sa = std::sin(turn);
  P2 head{lerp(46, 49, follow) + sway, lerp(-35, -39, follow) + dip * .4f};
  auto on = [&](float x, float y) { return head + P2{x * ca - y * sa, x * sa + y * ca}; };
  parent.limb(nape + P2{0, 6}, on(5, 11), 11.5f, 9.5f, 9);
  parent.limb(on(4, -5), on(-1, 2), 20, 17.5f, 5).dot(on(-4.5f, -8), 13.6f, 6).limb(on(-15, -4), on(-21.4f, 1.8f), 2.8f, 1.9f, 4).limb(on(-14, 3.6f), on(-20.6f, 2.8f), 2.8f, 1.8f, 3);
  const float smile = .7f + .3f * std::sin(t * 5);
  parent.dot(on(-16.4f, 7.9f), 2.1f, 2.5f).dot(on(-15.9f, 11.4f + smile), 2.2f, 2).limb(on(-11.6f, 17.6f), on(-5, 17), 4.5f, 5, 5);
  // Loose hair to the shoulder: a mass, then three locks that swing late, and a strand or two.
  P2 crown = on(7, -9), low = on(15, 8); const float late = std::sin(t * 1.55f - .7f) * 2.4f;
  parent.limb(crown, low, 17.5f, 14, 6).limb(low, nape + P2{12, -6}, 13.5f, 9, 6).limb(on(-5, -20), on(-13, -15), 5.5f, 2.6f, 6);
  parent.limb(low + P2{4, 2}, nape + P2{21 - late * .4f, -5}, 10, 5.5f, 4).limb(nape + P2{21 - late * .4f, -5}, nape + P2{29 - late, -3.5f}, 5.5f, .8f, 3);
  parent.limb(nape + P2{12, -8}, nape + P2{17 - late * .4f, 6}, 8, 4.5f, 3).limb(nape + P2{17 - late * .4f, 6}, nape + P2{25 - late * 1.1f, 9.5f}, 4.5f, .7f, 2);
  parent.limb(on(22, 0), on(27, 8), 4, 2.4f, 4).limb(on(27, 8), on(32, 11) - P2{late * .5f, 0}, 2.4f, .5f, 2);
  parent.limb(on(4, -25), on(12, -29.5f), 1, .3f, 2);

  // The child leans on that chest and sits on the forearm.
  P2 seat{15 + sway * .8f, 66 + dip}, belly{16 + sway * .85f, 48 + dip}, ribs{17 + sway * .9f, 32 + dip}, face{6 + sway + 1.5f * point, 2.5f + dip * .9f - 1.5f * point};
  child.limb(seat, belly, 14.5f, 13.5f, 6).limb(belly, ribs, 13.5f, 12, 6).limb(ribs + P2{-2, -8}, face + P2{3, 9}, 7, 7.5f, 6);
  const float up = lerp(.04f, .46f, point), cu = std::cos(up), su = std::sin(up);
  auto at = [&](float x, float y) { return face + P2{x * cu - y * su, x * su + y * cu}; };
  child.limb(at(3, -4), at(1, -3), 17, 17, 4).dot(at(-6.5f, 4.5f), 9.6f, 6).limb(at(-14, 1), at(-18.4f, 3), 2.2f, 1.6f, 3).dot(at(-15.2f, 8), 1.9f, 1.8f).dot(at(-10.5f, 12), 3.8f, 4);
child.limb(at(4, -18), at(2, -23), 3.4f, 2.4f, 3).limb(at(2, -23), at(-4, -23.5f + std::sin(t * 3) * .7f), 2.4f, .9f, 2).limb(at(8, -4), at(9, 6), 11.5f, 7, 6);
  // Legs over the forearm; the feet beat with joy.
  const float kick = std::sin(t * 4.2f) * 3.4f * (.4f + .6f * point); P2 k1 = seat + P2{-30, 0}, k2 = seat + P2{-26, 4}, f1{k1.x + 1 + kick, k1.y + 24}, f2{k2.x + 5 - kick * .8f, k2.y + 27};
  child.limb(seat + P2{-2, 2}, k2, 10.5f, 8, 4).limb(k2, f2, 7.4f, 5, 3).limb(f2, f2 + P2{-9, 2}, 5, 4, 3);
  child.limb(seat + P2{-3, -1}, k1, 11, 8.2f, 4).limb(k1, f1, 7.6f, 5, 3).limb(f1, f1 + P2{-9.5f, .5f}, 5, 4, 3);
  // Under the seat, the other forearm, and a hand whose fingers close round the thigh.
  P2 wrist{25 + sway * .8f, 88 + dip}, palm0 = wrist + P2{-13, -2.5f}; f.root[Family::SEAT] = {62, 88};
  seatArm.limb({62, 88 + dip * .4f}, wrist, 11, 7.2f, 4).limb(wrist, palm0, 7, 6, 3).limb(palm0, palm0 + P2{-7, -1}, 6, 4.4f, 3);
  for (int i = 0; i < 4; ++i) { P2 r = palm0 + P2{-10.5f + 4.7f * i, -2.f + .5f * i}, m = r + P2{-1.6f, -5.5f}; seatArm.limb(r, m, 2.2f, 2.15f, .4f).limb(m, m + P2{.6f, i == 0 ? -4.f : i == 3 ? -4.6f : -6.f}, 2.15f, 1.7f, .4f); }
  // The near arm comes from the shoulder, around the back, and its hand lies spread on the ribs.
  f.root[Family::BACK] = {66, 22}; P2 elbow{54 + sway * .5f, 68 + dip * .7f}, palm{19 + sway * .85f, 46 + dip};
  back.limb({66 + sway * .6f, 26 + dip * .4f}, elbow, 12, 9.6f, 4).limb(elbow, palm + P2{6, 3}, 9.4f, 6, 4).limb(palm + P2{6, 3}, palm + P2{-1, 0}, 6, 6, 3);
  const float press = std::sin(t * 2.1f) * .4f;
  for (int i = 0; i < 4; ++i) { float a = 3.1416f + (i - 1.3f) * -.25f; P2 r = palm + polar(a, 5) + P2{0, 0}; back.limb(r, r + polar(a, i == 0 || i == 3 ? 9 + press : 11 + press), 2.35f, 1.7f, .5f); }
  back.limb(palm + P2{1, -4}, palm + P2{-3.5f, -11.5f}, 2.7f, 2, 1.2f);
  // The child's other hand holds on to the shoulder.
  P2 hand{45 + sway * .8f, 14 + dip * .6f};
  f.root[Family::REAR] = ribs + P2{4, -6};
  rear.joint(ribs + P2{4, -6}, hand, 17, 16, -.35f, 6.4f, 5.4f, 4.2f, 4); rear.dot(hand + P2{2, 0}, 4.8f, 2);
  for (int i = 0; i < 4; ++i) { float a = -.35f + i * .34f; P2 r = hand + P2{2, 0} + polar(a, 3); rear.limb(r, r + polar(a + .15f, 6.6f), 1.75f, 1.35f, .4f); }
  // The arm that points: the elbow goes forward, the forearm along the way to the star.
  P2 root = ribs + P2{-8, -5}; float a = lerp(2.4f, aim + 6.2832f, point) + (1 - point) * std::sin(t * 3) * .08f;
  P2 bend = root + polar(lerp(2.2f, 3.55f, point), 18), tip = bend + polar(a, 19);
  f.root[Family::POINT] = root;
  pointing.limb(root, bend, 6.8f, 5.6f, 3).limb(bend, tip, 5.6f, 4, 3); pointing.hand(tip, a, 12, .25f, point, -1);
  return f;
}

/** The grown child in profile with a bag, `x` units along the path; feet hold the ground while they carry. */
inline void walker(const Brush& b, Place at, float x, float t, float alpha) {
  const float step = 58; float ph = x / step, bob = std::abs(std::sin(ph * 3.1416f)) * 3;
  P2 hip{0, -84 - bob}, chest{4, -124 - bob}, head{9, -157 - bob};
  auto foot = [&](float p) {
    float c = p - std::floor(p), s = c * 2;
    return s < 1 ? P2{step * (.5f - s), -5} : P2{step * (-.5f + ease(0, 1, s - 1)), -5 - 15 * std::sin(3.1416f * (s - 1))};
  };
  P2 f1 = foot(ph * .5f), f2 = foot(ph * .5f + .5f);
  auto cloth = [&](P3 dark, P3 mid, P3 rim) {
    return [=](F X, F Y, F d) {
      F edge = (F(1.f) - smooth(F(.5f), F(3.4f), d)) * smooth(F(2.f), F(-9.f), X + Y * F(.15f) - F(4.f));
      return mix(mix(wide(dark), wide(mid), sat(bristle(Y * F(3.f), X * F(3.f), 5) + F(.4f))), wide(rim), edge * F(.20f));
    };
  };
  auto coat = cloth(hex(0x0c1626), hex(0x1c3444), hex(0x7f93c4)), leg = cloth(hex(0x070b18), hex(0x141c33), hex(0x56659a)), skin = cloth(hex(0x3a1d26), hex(0x7b4435), hex(0xc79a94)), hair = cloth(hex(0x0d070d), hex(0x2a161c), hex(0x6a5a80)), bag = cloth(hex(0x2a1220), hex(0x632b38), hex(0xa88098)), wool = cloth(hex(0x3c1428), hex(0x8a3044), hex(0xc88aa0));
  b.dab(at.at.x, at.at.y + 1, 46 * at.size, 6 * at.size, 0, hex(0x03060f), .55f * alpha);
  Body far; far.joint(hip, f2, 41, 41, -1, 11, 8.5f, 6); far.limb(f2, f2 + P2{13, 1}, 5.5f, 4, 3); draw(b, far, at, .3f, alpha, leg);
  float swing = std::sin(ph * 3.1416f) * .5f;
  Body arm2; P2 h2 = chest + polar(1.57f - swing, 46); arm2.joint(chest + P2{0, -6}, h2, 25, 25, 1, 9, 7, 5); draw(b, arm2, at, .3f, alpha, coat);
  Body near; near.joint(hip, f1, 41, 41, -1, 12, 9, 6); near.limb(f1, f1 + P2{14, 1}, 6, 4, 3); draw(b, near, at, .3f, alpha, leg);
  Body torso; torso.limb(hip + P2{-1, 10}, chest, 16, 16.5f, 8).limb(hip + P2{-2, 16}, hip + P2{6, 14}, 14, 12, 6).limb(chest, head + P2{-3, 12}, 12, 7, 8); draw(b, torso, at, .3f, alpha, coat);
  Body face; face.limb(head + P2{0, -3}, head + P2{3, 3}, 14, 12, 5).limb(head + P2{13, 1}, head + P2{18, 4}, 2.8f, 1.7f, 3).dot(head + P2{10, 12}, 4, 5); draw(b, face, at, .3f, alpha, skin);
  Body hr; hr.limb(head + P2{2, -10}, head + P2{-9, 0}, 11, 11, 6).limb(head + P2{-9, 0}, head + P2{-12, 13}, 11, 7, 5).limb(head + P2{6, -13}, head + P2{13, -9}, 5, 2, 4);
  for (int i = 0; i < 4; ++i) hr.limb(head + P2{-14, 2.f + 4 * i}, head + P2{-26 - 2.f * i, 4 + 5.f * i + std::sin(t * 6 + i) * 2}, 2.4f, .4f, 3);
  draw(b, hr, at, .3f, alpha, hair);
  Body sc; sc.limb(head + P2{-8, 17}, head + P2{8, 18}, 6, 5.5f, 3).limb(head + P2{-9, 18}, head + P2{-30, 25 + std::sin(t * 7) * 4}, 5, 6, 3).limb(head + P2{-30, 25 + std::sin(t * 7) * 4}, head + P2{-48, 22 + std::sin(t * 7 - 1) * 8}, 6, 4, 4); draw(b, sc, at, .3f, alpha, wool);
  P2 h1 = chest + polar(1.62f + swing * .35f, 47);
  Body duffel; duffel.limb(h1 + P2{-21, 22}, h1 + P2{19, 22}, 14, 14, 4); draw(b, duffel, at, .3f, alpha, bag);
  Body strap; strap.limb(h1 + P2{-14, 10}, h1, 1.8f, 1.8f, 1).limb(h1, h1 + P2{14, 10}, 1.8f, 1.8f, 1); draw(b, strap, at, .3f, alpha, bag);
  Body arm; arm.joint(chest + P2{0, -6}, h1, 25, 25, 1, 10, 7.5f, 5.5f); draw(b, arm, at, .3f, alpha, coat);
  Body fist; fist.dot(h1 + P2{0, 2}, 5.5f, 2); draw(b, fist, at, .3f, alpha, skin);
}

/** A smooth closed outline through `knots`, about `step` units between its points. */
inline std::vector<P2> loop(const std::vector<P2>& knots, float step = 2.5f) {
  std::vector<P2> out; const size_t n = knots.size();
  for (size_t i = 0; i < n; ++i) {
    P2 a = knots[(i + n - 1) % n], b = knots[i], c = knots[(i + 1) % n], d = knots[(i + 2) % n];
    int parts = std::max(1, int(len(c - b) / step + .5f));
    for (int j = 0; j < parts; ++j) { float t = float(j) / parts, t2 = t * t, t3 = t2 * t; out.push_back((b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t2 + (b * 3 - a - c * 3 + d) * t3) * .5f); }
  }
  return out;
}
/** Fills an outline with `paint(x, y, d)` as `draw` does a body. */
template <class T> void shape(const Brush& b, const std::vector<P2>& p, Place at, float soft, float alpha, const T& paint) {
  float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
  for (P2 q : p) { x0 = std::min(x0, q.x); x1 = std::max(x1, q.x); y0 = std::min(y0, q.y); y1 = std::max(y1, q.y); }
  float e = std::max(soft, b.k * .7f / at.size); P2 a = at({x0 - e, y0 - e}), c = at({x1 + e, y1 + e});
  if (alpha <= 0 || !b.sees(a.x, a.y, c.x, c.y)) return;
  b.fill(a.x, a.y, c.x, c.y, [&](F x, F y, V3& col, F& cover) {
    F X = (x - F(at.at.x)) * F(1 / at.size), Y = (y - F(at.at.y)) * F(1 / at.size), d(1e12f), s(1.f);
    for (size_t i = 0, j = p.size() - 1; i < p.size(); j = i++) {
      float ex = p[j].x - p[i].x, ey = p[j].y - p[i].y;
      F wx = X - F(p[i].x), wy = Y - F(p[i].y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / std::max(1e-6f, ex * ex + ey * ey)));
      d = vmin(d, sq(wx - h * F(ex)) + sq(wy - h * F(ey)));
      M up = _mm512_cmp_ps_mask(Y.v, F(p[i].y).v, _CMP_GE_OQ), lo = Y < F(p[j].y), left = (F(ex) * wy > F(ey) * wx);
      s = sel((up & lo & left) | (M(~up) & M(~lo) & M(~left)), -s, s);
    }
    d = s * vsqrt(d); cover = (F(1.f) - smooth(F(-e), F(e), d)) * F(alpha); col = paint(X, Y, -d);
  });
}

/**
 * The same person from behind, standing on the path with both hands in the coat: the weight is on the right leg, so
 * the right hip is up and the right shoulder is down. `up` turns the head to the left and tips it back, until the
 * whorl of the hair has rolled down and a cheek, a nose, and lashes stand against the sky; `lit` is the light that
 * falls from there. Drawn to be seen ten times its size.
 */
inline void backward(const Brush& b, Place at, float t, float up, float lit, float alpha) {
  if (alpha <= 0) return;
  const float breath = std::sin(t * 1.9f) * .7f, wind = std::sin(t * 2.3f) * .6f + std::sin(t * 3.7f + 1) * .4f;
  auto cloth = [&](P3 dark, P3 mid, P3 light, P3 rim, float grain, float middle = 0) {
    return [=](F X, F Y, F d) {
      F from = (F(middle) - X * F(.80f) - (Y + F(95.f)) * F(.16f)) * F(1 / 24.f);
      F edge = (F(1.f) - smooth(F(.15f), F(1.9f), d)) * smooth(F(-.1f), F(.9f), from);
      F tone = sat(F(.40f) + from * F(.36f) + bristle(Y * F(5.f) + X, X * F(5.f), 5) * F(grain) + (noise2(X * F(.09f), Y * F(.07f), 19) - F(.5f)) * F(.34f)) * (F(.45f) + F(.55f) * smooth(F(-.2f), F(2.6f), d));
      V3 c = mix(mix(wide(dark), wide(mid), smooth(F(0.f), F(.55f), tone)), wide(light), smooth(F(.55f), F(1.05f), tone) * F(.75f));
      return mix(c, wide(rim), edge * F(.14f + .34f * lit));
    };
  };
  const P3 ink = hex(0x060d18), coatLit = hex(0x47788a), red = hex(0x3a1024), redLit = hex(0xd96a72);
  auto coat = cloth(hex(0x0b1828), hex(0x21495b), hex(0x3a7080), hex(0xa9bdf0), .75f), leg = cloth(hex(0x050813), hex(0x161e38), hex(0x2c3860), hex(0x6474ac), .6f), boot = cloth(hex(0x0a0508), hex(0x2c1814), hex(0x5a3426), hex(0x8a7c9c), .5f);
  auto skin = cloth(hex(0x45202e), hex(0x8f5044), hex(0xc88468), hex(0xe6c8d0), .22f), wool = cloth(hex(0x44132a), hex(0x9c3448), hex(0xcc5860), hex(0xe8b0c0), .55f), hair = cloth(hex(0x0b050b), hex(0x2a1418), hex(0x4c2a26), hex(0x8d7cae), .8f);
  auto line = [&](std::vector<P2> p, float w0, float w1, P3 dark, P3 light, float a = 1, bool root = true) {
    for (P2& q : p) q = at(q);
    stroke(b, Curve(p, std::max(1.6f * b.k, .9f * at.size)), w0 * at.size, w1 * at.size, dark, light, a * alpha, root);
  };
  /** A fold in cloth: the shadow in it, and the ridge beside it that catches the light. */
  auto fold = [&](P2 p, P2 m, P2 q, float w, P3 dark, P3 light, P2 ridge = {-1.1f, -.5f}, float a = .8f) {
    line({p + ridge, m + ridge, q + ridge}, w * .8f, .1f, light, light, a * .42f); line({p, m, q}, w, .1f, dark, dark, a);
  };
  b.dab(at.at.x + 12 * at.size, at.at.y + 1, 42 * at.size, 6.5f * at.size, 0, hex(0x03060f), .6f * alpha);

  // Legs: the right one carries, the left one rests on its toes.
  Body lazy; lazy.joint({-7, -76}, {-21, -10}, 36, 36, .42f, 11, 8.3f, 6.4f); draw(b, lazy, at, .3f, alpha, leg);
  Body firm; firm.joint({11, -80}, {5, -8}, 38, 37, -.05f, 12, 9.2f, 7.2f); draw(b, firm, at, .3f, alpha, leg);
  const P3 deepLeg = hex(0x04060e), litLeg = hex(0x3a4872);
  fold({-24, -43}, {-19, -40}, {-13, -42}, .8f, deepLeg, litLeg); fold({-23, -39}, {-19, -37}, {-15, -38}, .7f, deepLeg, litLeg); fold({-25, -20}, {-20, -16.5f}, {-15, -19}, .8f, deepLeg, litLeg); fold({0, -17}, {5, -14}, {11, -16}, .8f, deepLeg, litLeg); fold({1, -22}, {6, -20}, {11, -22}, .7f, deepLeg, litLeg); fold({3, -42}, {8, -39}, {14, -41}, .7f, deepLeg, litLeg); fold({15, -54}, {11, -48}, {6, -46}, .8f, deepLeg, litLeg);
  shape(b, loop({{-27, -14.5f}, {-15, -13}, {-14.5f, -7}, {-15.5f, -3}, {-20, -1}, {-27.5f, .4f}, {-32, -.4f}, {-29.5f, -5}}), at, .3f, alpha, boot);
  shape(b, loop({{-2, -13}, {11.5f, -13}, {12, -6}, {14, -1}, {6, .8f}, {-1.8f, -.2f}, {-2.4f, -6}}), at, .3f, alpha, boot);
  line({{-32, .3f}, {-26, 1}, {-19.5f, -.4f}, {-15.5f, -2.4f}}, 1, .7f, hex(0x050306), hex(0x150c0c), 1, false); line({{-2, .2f}, {6, 1.2f}, {14, -.4f}}, 1, .8f, hex(0x050306), hex(0x150c0c), 1, false);
  line({{-28.5f, -9.5f}, {-21, -8.6f}, {-15, -9.4f}}, .5f, .4f, hex(0x0a0508), hex(0x6a4636), .8f, false); line({{-2.2f, -8.6f}, {5, -7.8f}, {12, -8.6f}}, .5f, .4f, hex(0x0a0508), hex(0x6a4636), .8f, false);

  // The coat: shoulders that tilt against the hips, a waist, and a skirt the wind opens at the vent.
  const float f = wind * 1.6f;
  shape(b, loop({{-7, -135 - breath}, {-15, -132.5f - breath}, {-22, -127.5f - breath}, {-21, -114}, {-17.5f, -100}, {-17.5f, -88}, {-19.8f, -73}, {-21.5f, -55}, {-12, -52.6f}, {-1, -54}, {3, -55 - f * .3f}, {13 + f, -52.5f}, {26 + f, -57.5f}, {26, -73}, {21.8f, -87}, {18, -98}, {20.5f, -111}, {23, -122.5f - breath}, {16, -129.5f - breath}, {8, -134 - breath}}), at, .25f, alpha, coat);
  line({{-19, -117}, {-8, -114}, {2, -113.3f}, {12, -112.5f}, {20, -113.5f}}, .55f, .5f, ink, ink, .85f, false); line({{-19, -116.2f}, {-8, -113.2f}, {2, -112.5f}, {12, -111.7f}, {20, -112.7f}}, .35f, .3f, coatLit, coatLit, .5f, false);
  line({{1, -113}, {1.4f, -100}, {1.5f, -88}, {2, -74}}, .5f, .5f, ink, ink, .8f, false);
  shape(b, loop({{2, -74}, {2.8f, -66}, {4.5f + f * .7f, -54.2f}, {-.5f, -53.8f}, {.8f, -64}}, 2), at, .4f, alpha * .95f, [](F, F, F) { return wide(hex(0x050a14)); });
  line({{2, -74}, {.6f, -64}, {-.7f, -54}}, .5f, .5f, coatLit, coatLit, .55f, false);
  // Folds hang from the shoulder blades, gather over the hip that carries, and open toward the hem.
  fold({-17, -113}, {-11, -105}, {-3, -97}, 1.3f, ink, coatLit); fold({18, -110}, {13, -104}, {6, -97}, 1.3f, ink, coatLit); fold({-16, -101}, {-10, -97}, {-5, -95}, 1, ink, coatLit); fold({18, -99}, {13, -96}, {8, -94}, 1, ink, coatLit);
  fold({18.5f, -86}, {10, -81}, {-4, -80}, 1.3f, ink, coatLit); fold({20, -79}, {12, -75}, {4, -75}, 1.1f, ink, coatLit); fold({-10, -82}, {-12.5f, -70}, {-14, -56}, 1.5f, ink, coatLit); fold({9, -78}, {11, -66}, {13 + f * .5f, -54}, 1.4f, ink, coatLit); fold({17, -74}, {19, -65}, {20 + f * .8f, -56}, 1.2f, ink, coatLit); fold({-4, -78}, {-5.5f, -66}, {-6, -55.5f}, 1.1f, ink, coatLit);
  // A half belt with two buttons.
  shape(b, loop({{-10.5f, -91.6f}, {1, -90}, {12, -90.6f}, {12.3f, -86.6f}, {1, -85.6f}, {-10.5f, -87.4f}}, 2), at, .2f, alpha, cloth(hex(0x0d1b2c), hex(0x275264), hex(0x447c8c), hex(0xa9bdf0), .5f));
  line({{-10.5f, -87.2f}, {1, -85.4f}, {12.3f, -86.4f}}, .6f, .5f, ink, ink, .9f, false);
  for (P2 q : {P2{-8, -89.3f}, P2{9.8f, -88.6f}}) { P2 w = at(q); b.dab(w.x + .3f * at.size, w.y + .4f * at.size, 1.5f * at.size, 1.5f * at.size, 0, ink, alpha); b.dab(w.x, w.y, 1.25f * at.size, 1.2f * at.size, 0, hex(0x8a6a4a), alpha); b.dab(w.x - .35f * at.size, w.y - .35f * at.size, .45f * at.size, .4f * at.size, 0, hex(0xe0c8b0), alpha); }

  // Sleeves: elbows out, wrists gone into the pockets.
  const P2 el{-31.5f, -99 - breath * .5f}, er{32.5f, -96 - breath * .5f}, wl{-20.5f, -79}, wr{22, -77};
  auto sleeve = [&](P2 shoulder, P2 elbow, P2 wrist, float side) {
    auto turned = cloth(hex(0x0a1625), hex(0x214a5c), hex(0x3d7484), hex(0xa9bdf0), .75f, elbow.x * .55f);
    P2 along = (wrist - elbow) * (1 / len(wrist - elbow)), out{-along.y, along.x};
    Body sl; sl.limb(shoulder, elbow, 8.8f, 7.2f, 3).limb(elbow, wrist + along * 5, 7, 6.2f, 4);
    // The sleeve is one with the coat at the shoulder and comes away from it on the way down.
    draw(b, sl, at, .25f, alpha, [&](F X, F Y, F d) { return mix(coat(X, Y, d + F(6.f)), turned(X, Y, d), smooth(F(shoulder.y - 1), F(shoulder.y + 13), Y)); });
    line({shoulder + P2{-side * 7.5f, -4}, shoulder + P2{-side * 8.6f, 4}, shoulder + P2{-side * 6.8f, 13}}, .55f, .3f, ink, ink, .75f, false); line({shoulder + P2{-side * 6.8f, 9}, shoulder + P2{-side * 6, 14}, shoulder + P2{-side * 4.6f, 19}}, 1.3f, .2f, ink, ink, .6f);
    fold(elbow + P2{-side * 6, -2.5f}, elbow + P2{-side * 1.5f, -3}, elbow + P2{side * 4, -6}, 1.2f, ink, coatLit); fold(elbow + P2{-side * 5.5f, 1.5f}, elbow + P2{-side, 1.2f}, elbow + P2{side * 4.4f, .5f}, 1.1f, ink, coatLit); fold(elbow + P2{-side * 5, -6}, elbow + P2{-side * 1.5f, -8}, elbow + P2{side * 1.5f, -13}, .9f, ink, coatLit);
    fold(shoulder + P2{-side * 5, 9}, shoulder + P2{-side * 1, 11}, shoulder + P2{side * 3, 10}, .9f, ink, coatLit); fold(lerp(elbow, wrist, .5f) - out * 4.2f, lerp(elbow, wrist, .62f), lerp(elbow, wrist, .56f) + out * 3.6f, .9f, ink, coatLit);
    // The cuff, and the pocket that swallows the hand.
    P2 c = lerp(elbow, wrist, .86f), m = wrist + along * 6;
    line({c - out * 6, c + along * 1.2f, c + out * 6}, .6f, .5f, ink, ink, .9f, false); line({c - out * 5.6f - along * 1.1f, c + along * .1f, c + out * 5.6f - along * 1.1f}, .4f, .4f, coatLit, coatLit, .5f, false);
    P2 p0 = m + P2{side * 5.5f, -4.5f}, p1 = m + P2{-side * 7.5f, 3.5f};
    shape(b, loop({p0, p1, p1 + P2{side * .5f, 11}, m + P2{side * 5.5f, 11}, p0 + P2{side * .6f, 6}}, 2), at, .25f, alpha, coat);
    line({p0, lerp(p0, p1, .5f) + P2{0, .7f}, p1}, 1.5f, 1.3f, coatLit, hex(0x1c3e50), 1, false); line({p0 + P2{0, 1.7f}, lerp(p0, p1, .5f) + P2{0, 2.4f}, p1 + P2{0, 1.7f}}, .5f, .5f, ink, ink, .9f, false);
    line({p0 + P2{-side * .5f, -1.3f}, lerp(p0, p1, .5f) + P2{0, -1}, p1 + P2{0, -1.3f}}, 1.1f, .8f, ink, ink, .8f, false);
  };
  sleeve({-17, -121.5f - breath}, el, wl, -1); sleeve({18, -117.5f - breath}, er, wr, 1);

  // The head. The face is hidden at first; it comes round on the left as the head turns and tips back.
  const float tip = .52f * up, ca = std::cos(tip), sa = std::sin(tip), hide = 9 * (1 - up);
  const P2 head = lerp(P2{0, -152 - breath}, P2{-2.5f, -150.5f - breath}, up);
  auto on = [&](P2 q) { q.x += hide; return head + P2{q.x * ca - q.y * sa, q.x * sa + q.y * ca}; };
  Body neck; neck.limb({0, -131 - breath}, head + P2{-1, 6}, 7.6f, 7.4f, 2); draw(b, neck, at, .3f, alpha, skin);
  if (up > .02f) {
    shape(b, loop({on({-10.5f, -13}), on({-13.8f, -8.5f}), on({-14.3f, -4.6f}), on({-13.9f, -2}), on({-15, .4f}), on({-16.9f, 3}), on({-17.1f, 4.4f}), on({-15.6f, 5.6f}), on({-15.1f, 7}), on({-15.3f, 9.4f}), on({-14.2f, 12.6f}), on({-11.4f, 15.6f}), on({-6, 17}), on({0, 15}), on({4, 0}), on({-2, -12})}, 1.2f), at, .2f, alpha, cloth(hex(0x4a2230), hex(0x9a5648), hex(0xd8946f), hex(0xf0d4d8), .2f, -4));
    // Blood in the cheek, the shade of the hair on it, the lashes, and the brow.
    { P2 q = at(on({-11.8f, 6})); b.light(q.x, q.y, 3.4f * at.size, hex(0xd8583c), .20f * up * alpha); q = at(on({-7.5f, 3})); b.dab(q.x, q.y, 3 * at.size, 10 * at.size, tip, hex(0x3a1822), .5f * up * alpha); }
    line({on({-13.2f, -1.6f}), on({-15.2f, -2.4f}), on({-16.2f, -4})}, .32f, .06f, hex(0x0a0508), hex(0x0a0508), up, false); line({on({-13, -1.2f}), on({-15.3f, -1.4f}), on({-16.6f, -2.7f})}, .32f, .06f, hex(0x0a0508), hex(0x0a0508), up, false); line({on({-13.2f, -7.4f}), on({-11.4f, -8.3f}), on({-9, -7.8f})}, .8f, .3f, hex(0x0e070c), hex(0x1c0f14), up * .9f, false);
  }

  // The scarf: three turns of wool around the neck, a short end, and a long one that the wind has.
  auto ribbon = [&](const std::vector<P2>& knots, float w0, float w1, int seed) {
    Curve c(knots, 1.6f); std::vector<P2> one, two; const int n = int(c.p.size());
    for (int i = 0; i < n; ++i) { P2 way; P2 q = c.place(c.at[i], &way); float u = float(i) / (n - 1), w = lerp(w0, w1, u) * (1 + .16f * std::sin(u * 7 - t * 4.2f + seed)); one.push_back(q + P2{-way.y, way.x} * w); two.push_back(q - P2{-way.y, way.x} * w); }
    P2 way, end = c.place(c.length, &way), n0{-way.y, way.x};
    for (int i = 0; i < 8; ++i) { P2 r = end + n0 * (w1 * (i / 3.5f - 1) * .92f); float flap = std::sin(t * 6 - i * .5f + seed) * 1.3f; line({r - way * 1, r + way * 3 + n0 * (flap * .4f), r + way * (5.6f + rnd(i, seed) * 1.6f) + n0 * flap}, .75f, .28f, red, redLit, 1, false); }
    std::vector<P2> all = one; all.insert(all.end(), two.rbegin(), two.rend());
    shape(b, all, at, .2f, alpha, wool);
    for (int k = 0; k < 4; ++k) { std::vector<P2> v; float o = (k - 1.5f) * .46f; for (int i = 0; i < n; i += 3) { P2 w; P2 q = c.place(c.at[i], &w); float u = float(i) / (n - 1); v.push_back(q + P2{-w.y, w.x} * (lerp(w0, w1, u) * (o + .22f * std::sin(u * 9 - t * 4.2f + k * 1.7f + seed)))); } line(v, .75f, .35f, k % 2 ? redLit : red, k % 2 ? redLit : red, k % 2 ? .45f : .75f, true); }
    for (int k = 0; k < 2; ++k) { P2 w; P2 q = c.place(c.length * (.88f - .07f * k), &w); P2 m{-w.y, w.x}; float h = w1 * .86f; line({q - m * h, q + w * .6f, q + m * h}, .9f, .9f, hex(0xe9c9a8), hex(0xb98a80), .8f, false); }
  };
  const float nx = lerp(0, -1, up), ny = -breath;
  auto turnOf = [&](P2 p, P2 m, P2 q, float w) {
    for (P2* e : {&p, &m, &q}) { e->x += nx; e->y += ny; }
    line({p + P2{0, 1.6f}, m + P2{0, 1.9f}, q + P2{0, 1.6f}}, w, w * .96f, ink, ink, .6f, false);
    Body band; Curve c({p, m, q}, 4); for (size_t i = 1; i < c.p.size(); ++i) band.limb(c.p[i - 1], c.p[i], w, w, .3f); draw(b, band, at, .2f, alpha, wool);
    for (int k = 0; k < 4; ++k) { float o = (k - 1.4f) * .44f * w; line({p + P2{.6f, o * .8f}, m + P2{0, o + .5f}, q + P2{-.6f, o * .7f}}, .6f, .25f, k % 2 ? redLit : red, k % 2 ? redLit : red, k % 2 ? .5f : .75f); }
  };
  ribbon({{-4, -133 + ny}, {-6.5f, -124}, {-6 + wind * 1.2f, -115}, {-3.5f + wind * 2.6f, -107}}, 4.4f, 4.8f, 2);
  turnOf({-12.5f, -132}, {0, -127.6f}, {13.5f, -130.5f}, 4.4f);
  ribbon({{6, -132 + ny}, {15, -131 + ny}, {24, -127.5f + wind * 1.4f}, {34, -127 - wind * 2.4f}, {45, -121 + wind * 3.2f}, {57, -123 - wind * 5}}, 4.6f, 6, 5);
  turnOf({-12, -138.5f}, {1, -133.8f}, {12.5f, -138}, 4.1f); turnOf({-10.5f, -141.5f}, {3, -139.4f}, {12.5f, -133.4f}, 3.5f);

  // Hair: the round of the skull, locks that swing from it one by one, the strands on both, and the few that got away.
  const float w = 1.8f * wind + 2.2f;
  const P2 A[] = {{-8, -17.5f}, {0, -19.4f}, {8, -17.8f}, {14, -11.8f}, {15.8f, -3}, {15.8f, 5}, {14, 11.5f}, {5, 13.5f}, {-5, 13.5f}, {-13, 11}, {-15.8f, 5}, {-15.6f, -4}, {-12.8f, -12}};
  const P2 B[] = {{-6.5f, -17}, {1.5f, -18.4f}, {9.5f, -15.6f}, {15.4f, -8.6f}, {17.6f, .5f}, {17.8f, 8}, {15.8f, 14.5f}, {8.5f, 17}, {1, 16}, {-5.6f, 12.5f}, {-8.2f, 4}, {-9.6f, -4}, {-9.4f, -11.5f}};
  std::vector<P2> mass; for (int i = 0; i < 13; ++i) mass.push_back(head + lerp(A[i], B[i], up));
  const P3 deep = hex(0x080309), warm = hex(0x5e3730), pale = lerp(hex(0x6e5668), hex(0x9484b8), lit);
  auto fall = [&](float u, float reach, float beat) {
    // One way from the side of the head down into the wind: it hugs the skull, bends, and flicks up at its tip.
    float x = lerp(lerp(-14, 14.6f, u), lerp(-7.4f, 16.2f, u), up), swing = (w + 2.2f * beat) * (.5f + .9f * u), low = lerp(8, 10, up) + 3 * (1 - (2 * u - 1) * (2 * u - 1));
    P2 r = head + P2{x, low - 9}; return std::vector<P2>{r, r + P2{.5f + swing * .2f, 7}, r + P2{1.2f + swing * .9f, 12 + reach * .55f}, r + P2{4 + swing * 2.1f, 14.5f + reach - 1.2f * beat}, r + P2{8 + swing * 2.9f, 13.5f + reach * .9f - 2.4f * beat}};
  };
  for (int i = 0; i < 17; ++i) { float u = (i * 7 % 17 + .5f) / 17, beat = std::sin(t * 2.9f + u * 3.2f + (i % 3) * .5f); line(fall(u, 5.5f * rnd(i, 331), beat), 3.1f, .15f, deep, lerp(hex(0x2a1418), hex(0x43241f), rnd(i, 332)), 1, false); }
  shape(b, loop(mass, 1.2f), at, .3f, alpha, hair);
  const P2 whorl = head + lerp(P2{1.5f, -14.5f}, P2{4.5f, -5}, up);
  for (int i = 0; i < 96; ++i) {
    float u = (i * 29 % 96 + .8f * rnd(i, 301)) / 96, v = 2 * u - 1, beat = std::sin(t * 2.9f + u * 3.2f + rnd(i, 304) * 1.4f);
    P2 side = lerp(P2{lerp(-15.2f, 15.4f, u), -1}, P2{lerp(-8.4f, 17.2f, u), 2}, up); side.y -= 4 * (1 - v * v) * (1 - up) - 3 * rnd(i, 303);
    P2 out = whorl + P2{v * 6.5f, -2.4f * (1 - std::abs(v)) + std::abs(v) * 1.2f};
    std::vector<P2> way{whorl + P2{v * 1.2f, 0}, out, head + side}, end = fall(clamp01(u + .04f * (rnd(i, 305) - .5f)), 5.5f * rnd(i, 302), beat); if (rnd(i, 306) > .35f) way.erase(way.begin());
    way.insert(way.end(), end.begin() + 1, end.end() - (rnd(i, 307) > .6f ? 1 : 0));
    bool bright = i % 3 == 0; float rimmed = clamp01(-v * 1.4f - .3f) * (.4f + .6f * rnd(i, 308)); P3 shine = lerp(warm, pale, rimmed);
    line(way, bright ? .5f : .85f, .12f, bright ? shine : deep, bright ? shine : hex(0x1e0f13), bright ? .55f + .2f * rnd(i, 309) : .8f);
  }
  for (int i = 0; i < 44; ++i) {
    // Over the top of the head, once it is seen from above.
    float a = lerp(-3.05f, .15f, (i + rnd(i, 311)) / 44), r = 17; P2 e = head + P2{std::cos(a) * r * .94f, std::sin(a) * r}; if (std::cos(a) < -.2f) e = lerp(e, head + P2{-9.2f, -10 + 16 * (std::sin(a) + .9f)}, up * .85f);
    bool bright = i % 4 == 1; float from = .10f + .45f * rnd(i, 312), to = bright ? .75f + .2f * rnd(i, 313) : 1; P2 q = lerp(whorl, e, from), z = lerp(whorl, e, to);
    line({q, lerp(q, z, .5f) + P2{(e.y - whorl.y) * -.10f, (e.x - whorl.x) * .10f}, z}, bright ? .42f : .8f, .12f, bright ? lerp(warm, pale, .55f * clamp01(-std::cos(a))) : deep, bright ? warm : hex(0x1e0f13), bright ? .55f : .7f);
  }
  for (int i = 0; i < 11; ++i) {
    float u = rnd(i, 321), beat = std::sin(t * 3.4f + i * 1.3f); P2 r = head + lerp(P2{lerp(-12, 17, u), 9 + 5 * rnd(i, 322)}, P2{lerp(-4, 19, u), 12 + 5 * rnd(i, 322)}, up);
    line({r, r + P2{4 + 2 * beat, 6}, r + P2{9 + 3 * beat + 6 * rnd(i, 323), 8.5f - 2 * beat}, r + P2{15 + 4 * beat + 8 * rnd(i, 323), 6.5f - 5 * beat - 4 * rnd(i, 324)}}, .62f, .08f, hex(0x120809), hex(0x3c2222), .95f);
  }
  for (int i = 0; i < 4; ++i) { float beat = std::sin(t * 2.8f + i * 2); P2 r = head + P2{-3 + 5.f * i, -17.5f + std::abs(i - 1.2f) * 1.3f}; line({r, r + P2{3, -2.4f - .5f * beat}, r + P2{7.5f + beat, -1.8f - beat}}, .42f, .06f, hex(0x120809), hex(0x4a3040), .8f); }
}
