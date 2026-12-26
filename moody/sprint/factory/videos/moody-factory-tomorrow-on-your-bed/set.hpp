// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/// The set and its puppets: what `pose` in `bed.cpp` decides for one moment, and the distance from any point to all of it.
#pragma once
#include "field.hpp"

enum Stuff {
  NONE, WALL, FLOOR, WOOD, PILLOW, QUILT, SHEET, SKIN, HAIR, EYE, BROW, TOOTH, GLASS, STRAP, PAPER, INKLIMB, TIN, BATTER, CANDLE, WICK, LAMPFOOT, SHADE,
  PAGE, COVER, PENCIL, SLEEVE, CLOCKFACE, BRASS, FRAME, WORRY, WORRYEYE, SCREEN, LABCLOCK, CHART, MONITOR, WIRE, FLAT, CURTAIN, LINING, EYETOOTH, EYEBILL, EYECAKE,
  TONGUE, PICTURE, HEM, STUFFS = 64
};

struct Look { F3 gaze{0, 0, 1}; float lid = 0; };  ///< Where a pair of eyes points, in its head's frame, and how far it is shut.

struct Bed {
  F3 at; float size = 1;
  int hair = 0;
  Pose head; Look eyes; float brow = 0, mouth = 0;
  float pull = 0, breath = 0;   ///< How far the quilt is up at the nose, and the chest's rise.
  F3 dip[3]; float deep[3]{};   ///< Who stands on the quilt where, and how deep.
  float bump = 0; F3 bumpat;    ///< The thing that travels under the quilt.
  float hood = 0;               ///< How far the front hem is lifted, like a tent's flap, over whoever sits there.
  bool fingers = true; float tuck = 0;  ///< The hands on the hem, and how far the one on the lamp's side is under it.
  float quilt = 0;              ///< 0 the bedroom's patchwork, 1 the lab's.
};

struct Guest { bool on = false; Pose pose; Look eyes; float a = 0, b = 0, c = 0; };

struct Scene {
  Bed bed[2]; int beds = 1;
  Guest tooth, bill, cake;
  float room = -3.f, far = 0, side = 3.2f; bool lab = false;
  bool lampthere = true; F3 stand{1.8f, 0, -2.35f}, lamp{1.78f, 1.25f, -2.4f}; float standhalf = .45f; float lampon = 0, moon = 1;
  bool book = false; Pose bookpose; float words[3]{}, slot[3]{}, row = 0, flap = 0, puff = 0, flame = 0, smoke = 0; bool dozing = false;
  bool hand = false; F3 tip, grip, wrist, elbow; bool pencil = false;
  bool clock = false; Pose clockpose; float minute = 0;
  bool labthings = false; float minutes = 0; float doze[2]{};
  float doors = -1;             ///< The bedroom wall in front of the lab: 0 shut, 1 swung open, below 0 not there.
  bool worry = false; Pose worrypose; Look worryeyes; Pose screenpose; float forth = 0, screen = 0, bow = 0, hands = 0;
  float curtain = 0, time = 0;
};
inline Scene S;

/// The nearest distance so far and, when `M` asks for it, whose it is.
template <bool M> struct Near {
  V d = all(50.f); I who{};
  void take(V e, int what) {
    if constexpr (M) { I closer = e < d; who = closer ? I{} + what : who; }
    d = vmin(d, e);
  }
  bool past(P3 p, F3 c, float r) const { return !any(len(at(p, c)) - r < d); }
};

/// Where the quilt ends below the chin. Pulled up, it comes forward too, so that it passes in front of the nose.
inline float hemat(const Bed& b) { return -1.74f + 0.17f * std::max(0.f, b.pull); }

/// The height of the quilt over the bed's own floor plan.
inline V quilttop(const Bed& b, V x, V z) {
  V body = hill(x * x * 5.f) * (0.30f + b.breath * hill((z + 1.0f) * (z + 1.0f) * 3.f)) * sm((1.75f - z) * 1.2f);
  body = body + 0.10f * hill((x * x + (z - 1.1f) * (z - 1.1f)) * 14.f);
  V h = 1.14f + body;
  h = h + 0.022f * vsin(5.1f * x + 2.6f * z + 1.3f * vsin(2.2f * z + x)) + 0.014f * vsin(9.f * x - 5.f * z + 1.7f * vsin(3.f * x));
  for (int i = 0; i < 3; i++)
    if (b.deep[i] != 0) {
      V dx = x - b.dip[i].x, dz = z - b.dip[i].z, r2 = dx * dx + dz * dz;
      h = h - b.deep[i] * hill(r2 * 9.f) * (1.f + 0.13f * vsin(9.f * dx * dz * 3.f + 7.f * dx));
    }
  if (b.bump > 0) {
    V dx = x - b.bumpat.x, dz = z - b.bumpat.z;
    h = h + b.bump * hill((dx * dx + dz * dz) * 10.f);
  }
  V away = z - hemat(b) - 0.02f, rim = hill(away * away * 22.f) * hill(x * x * 1.3f);
  return h + rim * (0.10f + 0.30f * b.pull) + 0.02f * vsin(14.f * x) * rim;
}

/// The lifted front hem of the quilt, around whoever sits at `bumpat`: `h` is measured from there.
struct Tent { V cloak, arch, front; };
inline Tent tent(const Bed& b, P3 h) {
  float up = b.hood, big = .45f + .55f * std::min(1.f, up), top = mix(-1.05f, .80f, up), round = .42f * std::min(1.f, up) + .02f, middle = top - round;
  V cloak = egg(h, {0, mix(-.65f, .10f, up), .16f}, {.71f * big, mix(.30f, .84f, up), .60f * big});
  // The opening: round at the top, wider toward the floor, and without a lower edge.
  V over = vmax(h.y - middle, 0.f), under = vmax(middle - h.y, 0.f), half = .45f + .13f * under;
  V arch = vsqrt(h.x * h.x + over * over * (.45f * .45f / (round * round))) - half;
  return {cloak, arch, .22f - h.z};
}

/// A pair of eyes set at `±c.x`, with lids that close from above and a little from below.
template <bool M> inline void eyes(Near<M>& n, P3 q, F3 c, float r, float lid, float k, int eye, int lids, float slant = 0) {
  P3 e = at(P3{vabs(q.x), q.y, q.z}, c);
  V l = len(e);
  n.take((l - r) * k, eye);
  float up = mix(1.15f, -0.45f, lid), low = mix(-1.1f, -0.5f, lid);
  V top = -(e.y * cosf(up) - e.z * sinf(up)) + e.x * slant, bottom = e.y * cosf(low) - e.z * sinf(low);
  n.take(vmax(l - r * 1.10f, vmin(top, bottom)) * k, lids);
}

template <bool M> void headof(Near<M>& n, P3 w, const Bed& b, int me) {
  P3 q = b.head.in(w);
  float k = b.head.least;
  V skin = egg(q, {0, 0, 0}, {.40f, .43f, .38f});
  skin = melt(skin, egg(q, {0, -.20f, .09f}, {.29f, .24f, .28f}), .12f);
  P3 m{vabs(q.x), q.y, q.z};
  skin = melt(skin, egg(m, {.20f, -.13f, .24f}, {.13f, .11f, .12f}), .08f);
  skin = melt(skin, egg(m, {.41f, -.04f, .0f}, {.07f, .11f, .08f}), .03f);
  skin = melt(skin, ball(q, {0, -.075f, .405f}, .062f), .035f);
  skin = melt(skin, limb(q, {0, -.3f, -.05f}, {0, -.75f, -.15f}, .15f, .19f), .08f);
  n.take(skin * k, SKIN + me);
  eyes<M>(n, q, {.155f, .045f, .285f}, .118f, b.eyes.lid, k, EYE + me, SKIN + me);
  F3 in{.075f, .205f + b.brow * .035f, .405f}, out{.25f, .195f + b.brow * .008f, .345f};
  n.take(limb(m, in, out, .024f, .017f) * k, BROW + me);
  V hair = all(9.f);
  if (b.hair == 0) {
    static const F3 curl[] = {{0, .43f, .08f}, {.19f, .40f, .12f}, {-.20f, .41f, .10f}, {.35f, .27f, .06f}, {-.36f, .26f, .05f}, {.43f, .08f, -.05f}, {-.44f, .07f, -.06f},
                              {.10f, .47f, -.12f}, {-.13f, .48f, -.10f}, {.32f, .36f, -.14f}, {-.32f, .37f, -.14f}, {.09f, .37f, .25f}, {-.10f, .39f, .235f}, {-.27f, .32f, .19f}, {.27f, .30f, .20f}};
    int i = 0;
    for (F3 c : curl) { hair = melt(hair, ball(q, c, .115f + .035f * ((i * 7) % 5) / 4.f), .035f); i++; }
    hair = hair - .014f * vsin(38.f * q.x + 9.f * q.y) * vsin(34.f * q.y + 7.f * q.z) ;
    hair = vmin(hair, limb(q, {.03f, .36f, .33f}, {.09f, .27f, .41f}, .028f, .012f));
    hair = vmin(hair, limb(q, {-.33f, .47f, .02f}, {-.42f, .56f, .05f}, .024f, .009f));
    hair = hair * .8f;
  } else if (b.hair == 1) {
    V cap = vmax(egg(q, {0, .06f, -.05f}, {.45f, .47f, .43f}), -(q.y * .75f - q.z * .85f + .10f + .5f * vabs(q.x) * vabs(q.x)));
    hair = melt(cap, ball(q, {.02f, .60f, -.06f}, .20f), .05f) - .007f * vsin(34.f * q.x + 12.f * q.y);
    hair = vmin(hair, limb(m, {.40f, .12f, .10f}, {.40f, -.26f, .14f}, .045f, .015f)) * .8f;
  } else {
    V cap = vmax(egg(q, {0, .05f, -.05f}, {.435f, .45f, .42f}), -(q.y * .9f - q.z * .5f - .06f));
    hair = melt(cap, limb(q, {-.20f, .42f, .20f}, {.18f, .52f, .24f}, .11f, .14f), .06f) - .010f * vsin(40.f * q.x - 12.f * q.y);
    hair = vmin(hair, limb(q, {.18f, .52f, .24f}, {.31f, .60f, .22f}, .10f, .02f)) * .8f;
  }
  n.take(hair * k, HAIR + me);
}

template <bool M> void bedof(Near<M>& n, P3 p, const Bed& b, int me) {
  P3 q = at(p, b.at);
  float s = b.size;
  q = q * all(1 / s);
  V bound = box(q, {0, 1.1f, -.45f}, {1.6f, 1.75f, 2.8f}, .05f) * s;
  if (!any(bound < n.d)) return;
  V ax = vabs(q.x);
  // The mattress gives way below whoever stands on the quilt.
  n.take(box(q, {0, .78f, -1.95f}, {1.2f, .25f, .65f}, .12f) * s, SHEET + me);
  if (b.hood > 0) n.take(box(q, {0, .78f, -.45f}, {1.2f, .25f, 2.15f}, .12f) * s, SHEET + me);
  V top = 2.20f + .30f * (1.f - ax * ax * .6f);
  V board = vmax(vmax(ax - 1.30f, q.y - top), vabs(q.z + 2.74f) - .05f) - .03f;
  n.take(board * .9f * s, WOOD + me);
  V post = vmin(limb(P3{ax, q.y, q.z}, {1.36f, 0, -2.74f}, {1.36f, 2.35f, -2.74f}, .085f, .075f), ball(P3{ax, q.y, q.z}, {1.36f, 2.46f, -2.74f}, .125f));
  n.take(post * s, WOOD + me);
  V pil = box(q, {0, 1.32f, -2.28f}, {.92f, .26f, .46f}, .22f) + .05f * hill((q.x * q.x + (q.z + 2.2f) * (q.z + 2.2f)) * 4.f) - .012f * vsin(7.f * q.x + 9.f * q.y);
  n.take(pil * .85f * s, PILLOW + me);
  // The quilt hangs over three sides; its folds open toward the floor.
  float hem = hemat(b);
  V drop = sat((1.1f - q.y) * 1.3f), fx = vsin(6.3f * q.z + vsin(2.f * q.z)), fz = vsin(6.9f * q.x + 1.4f * vsin(2.3f * q.x));
  V sx = ax - (1.30f + drop * (.055f * fx + .04f)), sz = vmax(q.z - (1.80f + drop * (.055f * fz + .04f)), hem - q.z);
  V a = vmax(sx, 0.f), c = vmax(sz, 0.f), side = vsqrt(a * a + c * c) + vmin(vmax(sx, sz), 0.f);
  V quilt = -melt(-(q.y - quilttop(b, q.x, q.z)), -side, .16f);
  quilt = vmax(quilt, .30f + .03f * fz - q.y);
  if (b.hood > 0) {
    // The front hem is lifted over the worry: a shell of cloth, dark inside, with a rolled edge around the opening.
    Tent k = tent(b, at(q, b.bumpat));
    quilt = melt(quilt, k.cloak, .22f);
    V hollow = vmin(vmax(k.arch, k.front), vmax(vmax(k.arch - .08f, quilt + .10f), all(1.0f) - q.y)), cut = vmax(quilt, -hollow);
    if constexpr (M) {
      Near<M> cloth; cloth.take(cut * .62f * s, QUILT + me);
      I inside = -hollow > quilt - .003f;
      cloth.who = inside ? I{} + int(LINING + me) : cloth.who;
      I closer = cloth.d < n.d;
      n.who = closer ? cloth.who : n.who;
      n.d = vmin(n.d, cloth.d);
    } else n.take(cut * .62f * s, 0);
    V roll = vsqrt(k.arch * k.arch + quilt * quilt) - (.020f + .030f * sat((q.y - .3f) * 2.f)) - .006f * vsin(q.y * 21.f + 9.f * q.x);
    n.take(vmax(vmax(roll, k.front), .30f + .03f * fz - q.y) * .62f * s, HEM + me);
  } else n.take(quilt * .62f * s, QUILT + me);
  // The sheet folded over the quilt's upper end.
  V zz = q.z - (hem + .07f), yy = q.y - (quilttop(b, q.x, all(hem + .07f)) + .005f);
  V fold = vmax(vsqrt(zz * zz * .35f + yy * yy) - .062f, ax - 1.27f);
  n.take(fold * .7f * s, SHEET + me);
  if (b.fingers) {
    for (int i = 0; i < 4; i++) {
      float x = .30f + i * .082f, over = .125f + std::max(0.f, b.pull) * (.03f - .03f * i / 3) + (i == 1 || i == 2 ? .012f : 0);
      // Each finger lies on the folded sheet, as high as it is on that hand's own side.
      auto finger = [&](float hand, float down) {
        float lift = quilttop(b, all(hand * x), all(hem + .07f))[0] + over;
        return limb(P3{q.x * hand, q.y + .24f * down, q.z + .10f * down}, {x, lift - .02f, hem - .02f}, {x + .012f, lift - .075f, hem + .15f}, .040f, .036f) * s;
      };
      n.take(finger(-1, 0), SKIN + me);
      if (b.tuck < 1) n.take(finger(1, b.tuck), SKIN + me);
    }
  }
  P3 w = q;
  if (any(ball(w, b.head.at + F3{0, .06f, 0}, .95f) * s < n.d)) {
    Near<M> h; h.d = n.d * (1 / s); h.who = n.who;
    headof<M>(h, w, b, me);
    n.d = h.d * s; n.who = h.who;
  }
}

/// a: how far the arm is up at the mirror, b: which leg is in front, c: whether it grins.
template <bool M> void toothof(Near<M>& n, P3 w, const Guest& g) {
  if (n.past(w, g.pose.out({0, .7f, 0}), 1.15f * std::max({g.pose.size.x, g.pose.size.y, g.pose.size.z}))) return;
  P3 q = g.pose.in(w);
  float k = g.pose.least;
  P3 m{vabs(q.x), q.y, q.z};
  V body = box(q, {0, .84f, 0}, {.40f, .34f, .30f}, .21f);
  body = melt(body, ball(m, {.21f, 1.10f, 0}, .195f), .16f);
  body = melt(body, limb(q, {.18f, .55f, 0}, {.23f, .10f, g.b * .16f}, .165f, .10f), .14f);
  body = melt(body, limb(q, {-.18f, .55f, 0}, {-.23f, .10f, -g.b * .16f}, .165f, .10f), .14f);
  V arms = limb(q, {-.38f, .82f, .04f}, {-.56f, .60f, .16f}, .062f, .052f);
  arms = vmin(arms, limb(q, {-.56f, .60f, .16f}, {-.44f, .50f, .30f}, .052f, .066f));
  F3 hand = mix(F3{.46f, .52f, .30f}, F3{.17f, 1.30f, .46f}, g.a), elbow = mix(F3{.58f, .62f, .14f}, F3{.68f, 1.02f, .20f}, g.a);
  arms = vmin(arms, limb(q, {.38f, .84f, .04f}, elbow, .062f, .052f));
  arms = vmin(arms, vmin(limb(q, elbow, hand, .052f, .06f), limb(q, hand, hand + F3{-.05f, .07f, .01f}, .03f, .022f)));
  body = melt(body, arms, .04f);
  // A smile pressed into the enamel; its inside is painted by the shading.
  n.take(body * k, TOOTH);
  P3 e = at(q, {0, 1.11f, 0});
  V band = vmax(vabs(box(P3{e.x, all(0.f), e.z}, {}, {.42f, .5f, .30f}, .21f)) - .022f, vabs(e.y + .05f - e.z * .1f) - .042f);
  n.take(band * k * .9f, STRAP);
  P3 d = at(q, {0, 1.16f, .35f});
  V tilt = d.y * .97f + d.z * .24f, dz = d.z * .97f - d.y * .24f;
  n.take(disc(P3{d.x, tilt, dz}, {}, .025f, .155f, .015f) * k, GLASS);
  eyes<M>(n, q, {.155f, .875f, .240f}, .118f, g.eyes.lid, k, EYETOOTH, TOOTH);
}

/// a: how far its tongue of paper is out, b: the tapping foot.
template <bool M> void billof(Near<M>& n, P3 w, const Guest& g) {
  if (n.past(w, g.pose.out({0, .7f, g.a * .3f}), (1.12f + g.a * .5f) * std::max({g.pose.size.x, g.pose.size.y, g.pose.size.z}))) return;
  P3 q = g.pose.in(w);
  float k = g.pose.least;
  V f = q.y * 2.6f + .1f, zig = vabs(f - 2.f * _mm512_floor_ps(f * .5f) - 1.f) * .13f - .065f;
  V sheet = box(P3{q.x + .012f * vsin(q.y * 9.f), q.y, q.z - zig}, {0, .92f, 0}, {.38f, .60f, .022f}, .018f);
  n.take(sheet * k * .82f, PAPER);
  P3 m{vabs(q.x), q.y, q.z};
  V legs = vmin(limb(q, {-.19f, .34f, 0}, {-.21f, .05f, 0}, .030f, .026f), limb(q, {-.21f, .035f, 0}, {-.22f, .03f, .15f}, .045f, .05f));
  legs = vmin(legs, vmin(limb(q, {.19f, .34f, 0}, {.21f, .05f, 0}, .030f, .026f), limb(q, {.21f, .035f, 0}, {.23f, .03f + .10f * g.b, .15f}, .045f, .05f)));
  legs = vmin(legs, vmin(limb(m, {.38f, .92f, 0}, {.56f, .72f, .04f}, .028f, .026f), limb(m, {.56f, .72f, .04f}, {.38f, .60f, .13f}, .026f, .042f)));
  n.take(legs * k, INKLIMB);
  if (g.a > .01f) {
    float run = g.a;
    F3 from{0, .83f, .05f}, down{0, .05f, .36f}, end{0, .03f, .36f + run * .75f};
    V t = all(9.f);
    F3 low = mix(from, down, std::min(1.f, run * 2.2f));
    auto ribbon = [&](F3 a, F3 b) { return vmax(limb(P3{all(0.f), q.y, q.z + .02f * vsin(q.y * 14.f)}, a, b, .014f, .014f), vabs(q.x) - .19f); };
    t = ribbon(from, low);
    F3 last = low;
    if (run > .45f) { t = vmin(t, ribbon(down, end)); last = end; }
    t = vmin(t, vmax(vabs(len(P3{all(0.f), q.y - last.y - .06f, q.z - last.z}) - .055f) - .012f, vabs(q.x) - .19f));
    n.take(t * k * .85f, TONGUE);
  }
  eyes<M>(n, q, {.135f, 1.12f, .035f}, .088f, g.eyes.lid, k, EYEBILL, PAPER, .22f);
  n.take(limb(m, {.05f, 1.19f, .125f}, {.23f, 1.27f, .09f}, .022f, .018f) * k, INKLIMB);
}

/// a: the slop of the batter to one side, b: how far the drips have run, c: the wobble of the candles.
template <bool M> void cakeof(Near<M>& n, P3 w, const Guest& g) {
  if (n.past(w, g.pose.out({0, .5f, 0}), 1.0f * std::max({g.pose.size.x, g.pose.size.y, g.pose.size.z}))) return;
  P3 q = g.pose.in(w);
  float k = g.pose.least;
  P3 m{vabs(q.x), q.y, q.z};
  V ribs = .010f * vsin(vatan(q.z, q.x) * 22.f);
  V tin = tub(q, {0, .32f, 0}, .20f, .36f, .46f, .04f) + ribs * .8f;
  tin = vmin(tin, ring(q, {0, .52f, 0}, .47f, .026f));
  n.take(tin * k * .85f, TIN);
  V feet = vmin(limb(m, {.17f, .15f, .05f}, {.19f, .05f, .10f}, .06f, .055f), limb(m, {.19f, .045f, .08f}, {.20f, .045f, .19f}, .055f, .06f));
  feet = vmin(feet, limb(m, {.42f, .42f, .08f}, {.56f, .34f + .16f * g.c * g.c, .18f}, .04f, .055f));
  n.take(feet * k, INKLIMB);
  V lift = q.y - g.a * q.x * .55f - .03f * vsin(7.f * q.x + 4.f * q.z + g.a * 9.f);
  V dough = egg(P3{q.x, lift, q.z}, {0, .53f, 0}, {.45f, .17f, .45f});
  static const float where[6][3] = {{-1.05f, .22f, .95f}, {-.52f, .05f, .3f}, {.62f, .09f, .5f}, {.98f, .27f, 1.f}, {1.45f, .2f, .8f}, {-1.7f, .2f, .7f}};
  for (auto& d : where) {
    float x = .475f * sinf(d[0]), z = .475f * cosf(d[0]), run = .05f + d[1] * g.b * 1.15f;
    dough = melt(dough, limb(q, {x, .54f, z}, {x * .97f, .52f - run, z * .97f + .01f}, .045f, .052f), .06f);
  }
  n.take(dough * k * .85f, BATTER);
  for (int i = 0; i < 3; i++) {
    float x = (i - 1) * .21f, lean = g.c * (.10f + .05f * i) + (i - 1) * .05f, z = i == 1 ? -.06f : .06f;
    F3 foot{x, .60f, z}, top{x + lean, .93f + (i == 1 ? .06f : 0), z};
    n.take(limb(q, foot, top, .034f, .032f) * k, CANDLE);
    n.take(limb(q, top, top + F3{.012f, .075f, 0}, .009f, .006f) * k, WICK);
  }
  eyes<M>(n, q, {.13f, .36f, .355f}, .082f, g.eyes.lid, k, EYECAKE, TIN);
}

template <bool M> void handof(Near<M>& n, P3 p) {
  if (n.past(p, S.grip, 1.05f) && n.past(p, (S.wrist + S.elbow) * .5f, len(S.elbow - S.wrist) * .5f + .3f)) return;
  F3 fore = norm(S.wrist - S.elbow), up{0, 1, 0}, side = norm(cross(fore, up));
  up = cross(side, fore);
  auto in = [&](float f, float s, float u) { return S.wrist + fore * f + side * s + up * u; };
  if (S.pencil) {
    F3 axis = norm(S.grip - S.tip), tail = S.tip + axis * .86f;
    n.take(limb(p, S.tip + axis * .10f, tail, .030f, .030f), PENCIL);
    n.take(limb(p, S.tip, S.tip + axis * .11f, .006f, .028f), PENCIL);
    n.take(limb(p, tail, tail + axis * .05f, .032f, .032f), PENCIL);
  }
  // A side of -1 is the thumb's; the page's writer is right-handed.
  V palm = melt(limb(p, in(.04f, 0, .02f), in(.17f, -.02f, .03f), .10f, .105f), limb(p, in(.13f, .08f, .0f), in(.15f, -.07f, .02f), .08f, .08f), .06f);
  F3 knuckle = in(.25f, -.05f, .07f), bend = (knuckle + S.grip) * .5f + up * .085f;
  V f = vmin(limb(p, knuckle, bend, .054f, .047f), limb(p, bend, S.grip + up * .012f, .047f, .037f));
  F3 root = in(.08f, -.10f, .0f), mid = (root + S.grip) * .5f - side * .085f - up * .01f;
  f = melt(f, vmin(limb(p, root, mid, .062f, .052f), limb(p, mid, S.grip - side * .035f - up * .02f, .050f, .040f)), .02f);
  for (int i = 0; i < 3; i++) {
    F3 a = in(.245f - i * .03f, .02f + i * .068f, .055f - i * .018f), b = a + fore * (.115f - i * .012f) - up * .035f, c = b - up * .085f - fore * .045f;
    f = melt(f, vmin(limb(p, a, b, .051f, .046f), limb(p, b, c, .046f, .038f)), .018f);
  }
  palm = melt(palm, f, .045f);
  palm = melt(palm, limb(p, S.wrist, S.wrist - fore * .15f, .08f, .08f), .06f);
  n.take(palm, SKIN);
  F3 cuff = S.wrist - fore * .10f;
  V sleeve = limb(p, cuff, S.elbow, .098f, .125f) - .012f * vsin((p.x * fore.x + p.y * fore.y + p.z * fore.z) * 30.f);
  sleeve = vmin(sleeve, limb(p, cuff, cuff - fore * .06f, .110f, .110f));
  n.take(sleeve * .85f, SLEEVE);
}

template <bool M> void bookof(Near<M>& n, P3 p) {
  const Pose& b = S.bookpose;
  if (n.past(p, b.at, .60f * b.least)) return;
  P3 q = b.in(p);
  float k = b.least;
  n.take(box(q, {0, -.022f, 0}, {.335f, .012f, .455f}, .010f) * k, COVER);
  V bulge = .006f * vsin(q.x * 7.f + 1.f);
  if (S.flap > 0) {
    V v = q.z / .86f + .5f, edge = 1.02f - S.flap * .28f + .006f * vsin(q.x * 20.f);
    V on = sat((v - edge) * 26.f), hills = all(0.f);
    for (int i = 0; i < 3; i++) hills = hills + hill((q.x - (i - 1) * .185f) * (q.x - (i - 1) * .185f) * 190.f);
    bulge = bulge + on * (.010f + (.017f + S.puff) * hills * sm((1.03f - v) * 8.f));
  }
  n.take(box(P3{q.x, q.y - bulge, q.z}, {0, 0, 0}, {.31f, .014f, .43f}, .006f) * k * .75f, PAGE);
  V cell = q.x / .052f; cell = (cell - _mm512_roundscale_ps(cell, 0)) * .052f;
  V rings = vmax(len(P3{vsqrt((q.y - .0f) * (q.y - .0f) + (q.z + .432f) * (q.z + .432f)) - .030f, cell, all(0.f)}) - .0065f, vabs(q.x) - .30f);
  n.take(rings * k * .8f, BRASS);
}

template <bool M> void clockof(Near<M>& n, P3 p) {
  const Pose& c = S.clockpose;
  if (n.past(p, c.out({0, .26f, 0}), .46f * c.least)) return;
  P3 q = c.in(p), m{vabs(q.x), q.y, q.z};
  float k = c.least;
  n.take(disc(q, {0, .25f, 0}, .085f, .215f, .03f) * k, BRASS);
  n.take(disc(q, {0, .25f, .075f}, .015f, .180f, .004f) * k, CLOCKFACE);
  V b = vmin(vmax(ball(m, {.115f, .46f, 0}, .085f), .425f + m.x * .12f - q.y), limb(m, {.12f, .08f, 0}, {.17f, .02f, .03f}, .025f, .02f));
  b = vmin(b, vmin(limb(q, {0, .46f, 0}, {0, .55f, 0}, .012f, .012f), limb(m, {0, .56f, 0}, {.06f, .555f, 0}, .018f, .018f)));
  n.take(b * k, BRASS);
}

template <bool M> void worryof(Near<M>& n, P3 p) {
  if (n.past(p, S.worrypose.out({0, .3f, .15f}), 1.05f)) return;
  P3 q = S.worrypose.in(p), m{vabs(q.x), q.y, q.z};
  V body = egg(q, {0, .24f, 0}, {.36f, .40f, .30f});
  // Its two feelers lie flat on its head while it sits in the dark, and stand up as it comes forward.
  F3 bend = mix(F3{.15f, .58f, .14f}, F3{.17f, .73f, .17f}, S.forth), tip = mix(F3{.17f, .52f, .22f}, F3{.25f, .85f, .24f}, S.forth);
  V feeler = vmin(limb(m, {.13f, .56f, .10f}, bend, .060f, .036f), limb(m, bend, tip, .036f, .028f));
  body = melt(body, vmin(feeler, ball(m, tip, .050f)), .06f);
  body = body - .012f * vsin(31.f * q.x + 8.f * q.z) * vsin(27.f * q.y + 5.f * q.x);
  float size = S.worrypose.least;
  n.take(body * size * .8f, WORRY);
  eyes<M>(n, q, {.135f, .36f, .235f}, .092f, S.worryeyes.lid, size, WORRYEYE, WORRY);
  if (S.hands > 0) {
    P3 s = S.screenpose.in(p);
    float k = S.screenpose.least;
    n.take(box(s, {0, 0, 0}, {.30f, .40f, .010f}, .008f) * k, SCREEN);
    P3 t{vabs(s.x), s.y, s.z};
    V paw = egg(t, {.31f, -.10f, .02f}, {.07f, .075f, .06f});
    paw = vmin(paw, limb(t, {.33f, -.11f, -.02f}, {.40f, -.20f, -.30f}, .06f, .075f));
    n.take(paw * k * .9f, WORRY);
  }
}

template <bool M> void labof(Near<M>& n, P3 p) {
  n.take(disc(p, {0, 3.33f, -2.92f}, .06f, .62f, .03f), BRASS);
  n.take(disc(p, {0, 3.33f, -2.85f}, .015f, .555f, .004f), LABCLOCK);
  for (int i = 0; i < 2; i++) {
    float x = i ? 1.08f : -1.08f;
    P3 q{p.x - x * 1.02f, p.y, p.z};
    n.take(box(q, {0, 2.72f, -2.85f}, {.40f, .25f, .13f}, .05f), MONITOR + STUFFS * i);
    // Wires from the forehead, hanging in a curve up to the machine.
    const Bed& b = S.bed[i];
    for (int j = 0; j < 3; j++) {
      F3 a = b.head.out({(j - 1) * .13f, .245f - .02f * (j != 1), .372f}) * b.size + b.at, c{x * 1.02f + (j - 1) * .16f + .02f, 2.50f, -2.72f};
      F3 h = (a + c) * .5f + F3{(j - 1) * .15f, -.02f, .22f}, u = mix(mix(a, h, .5f), mix(h, c, .5f), .5f);
      n.take(ball(p, a, .026f), WIRE + STUFFS);
      n.take(vmin(vmin(limb(p, a, mix(a, h, .5f), .009f, .009f), limb(p, mix(a, h, .5f), u, .009f, .009f)), vmin(limb(p, u, mix(h, c, .5f), .009f, .009f), limb(p, mix(h, c, .5f), c, .009f, .009f))), WIRE);
    }
    // The chart hangs on the foot of the bed.
    P3 k = at(p, {x, .60f, 1.60f});
    V y = k.y * .97f + k.z * .24f, z = k.z * .97f - k.y * .24f;
    n.take(box(P3{k.x, y, z}, {0, 0, -.02f}, {.60f, .72f, .025f}, .02f), WOOD);
    n.take(box(P3{k.x, y, z}, {0, -.02f, .012f}, {.54f, .65f, .008f}, .004f), CHART + STUFFS * i);
    n.take(box(P3{k.x, y, z}, {0, .69f, .03f}, {.16f, .05f, .03f}, .02f), BRASS);
  }
}

/// The distance to everything. `Lit` leaves out what light passes through or comes from: the lamp and the wall doors.
template <bool M, bool Lit> Near<M> field(P3 p) {
  Near<M> n;
  n.take(p.y, FLOOR);
  n.take(p.z - S.room, WALL);
  n.take(S.side - vabs(p.x), WALL);
  if (S.far > 0) n.take(S.far - p.z, WALL);
  for (int i = 0; i < S.beds; i++) bedof<M>(n, p, S.bed[i], STUFFS * i);
  if (S.tooth.on) toothof<M>(n, p, S.tooth);
  if (S.bill.on) billof<M>(n, p, S.bill);
  if (S.cake.on) cakeof<M>(n, p, S.cake);
  if (S.book) bookof<M>(n, p);
  if (S.hand) handof<M>(n, p);
  if (S.clock) clockof<M>(n, p);
  if (S.worry) worryof<M>(n, p);
  if (S.labthings) labof<M>(n, p);
  if (!Lit) {
    // The window's frame and its curtain, the picture that hangs askew, the skirting board.
    float wx = S.lab ? 0.f : -1.12f, wy = S.lab ? 4.75f : 3.52f;
    P3 w = at(p, {wx, wy, S.room});
    if (any(box(w, {}, {.9f, 1.2f, .3f}, .01f) < n.d)) {
      V ox = vabs(w.x), oy = vabs(w.y);
      V rim = vmax(vmax(ox - .58f, oy - .78f), -vmax(ox - .49f, oy - .69f));
      rim = vmin(rim, vmin(vmax(ox - .025f, oy - .7f), vmax(vabs(w.y - .06f) - .025f, ox - .5f)));
      n.take(vmax(rim, vabs(w.z) - .07f) - .008f, FRAME);
      n.take(box(w, {0, -.82f, .08f}, {.68f, .045f, .14f}, .02f), FRAME);
      if (!S.lab) {
        V gust = w.z - .15f - .045f * vsin(17.f * w.x + S.curtain) - .05f * vsin(2.f * w.y + S.curtain) * sat(.6f - w.y);
        V cloth = vmax(vmax(vabs(gust) - .012f, vabs(ox - .70f + .05f * vsin(w.y * 1.6f + 1.f)) - .17f), vabs(w.y + .05f) - .98f);
        n.take(cloth * .7f, CURTAIN);
        n.take(limb(w, {-.98f, .96f, .15f}, {.98f, .96f, .15f}, .025f, .025f), BRASS);
      }
    }
    if (!S.lab) {
      P3 f = at(p, {.98f, 3.55f, S.room});
      P3 t{f.x * .995f + f.y * .087f, f.y * .995f - f.x * .087f, f.z};
      n.take(box(t, {}, {.36f, .44f, .05f}, .03f), WOOD);
      n.take(box(t, {0, 0, .03f}, {.29f, .37f, .03f}, .005f), PICTURE);
    }
    n.take(box(p, {0, .1f, S.room}, {4.f, .13f, .05f}, .02f), FRAME);
  }
  if (S.lampthere) {
    P3 q = at(p, S.stand);
    n.take(box(q, {0, 1.19f, 0}, {S.standhalf, .05f, .45f}, .03f), WOOD);
    n.take(box(q, {0, .62f, -.02f}, {S.standhalf - .06f, .55f, .40f}, .03f), WOOD);
    n.take(ball(q, {0, .86f, .42f}, .045f), BRASS);
    if (!Lit) {
      P3 l = at(p, S.lamp);
      V foot = melt(tub(l, {0, .03f, 0}, .03f, .19f, .17f, .02f), egg(l, {0, .22f, 0}, {.15f, .17f, .15f}), .05f);
      foot = vmin(foot, limb(l, {0, .3f, 0}, {0, .55f, 0}, .03f, .025f));
      n.take(foot, LAMPFOOT);
      n.take(limb(l, {-.10f, .42f, .08f}, {-.10f, .30f, .10f}, .012f, .012f), BRASS);
      n.take(ball(l, {-.10f, .27f, .10f}, .034f), BRASS);
      V r = vsqrt(l.x * l.x + l.z * l.z), k = sat((l.y - .52f) / .50f);
      V shade = vmax(vabs(r - (.40f - .17f * k)) - .012f, vabs(l.y - .77f) - .25f);
      n.take(shade * .85f, SHADE);
    }
  }
  if (!Lit && S.doors >= 0 && S.doors < 1) {
    // Two halves of the bedroom wall, hinged at the edges of the picture.
    for (int i = 0; i < 2; i++) {
      float sgn = i ? 1.f : -1.f, a = S.doors * 1.9f, wide = 1.62f;
      V x = p.x * sgn, hx = x - wide, hz = p.z - 2.4f;
      V u = -(hx * cosf(a)) + hz * sinf(a), v = hx * sinf(a) + hz * cosf(a);
      n.take(box(P3{u, p.y, v}, {wide * .5f, 3.f, 0}, {wide * .5f, 4.5f, .05f}, .01f) * .95f, FLAT + STUFFS * i);
    }
  }
  return n;
}
