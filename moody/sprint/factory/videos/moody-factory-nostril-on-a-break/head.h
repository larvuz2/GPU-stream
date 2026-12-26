/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * Set B: one head as a distance field, with its hands and its cup of tea, in a room with a window.
 *
 * y is up, z is where the face looks, x is to the right for somebody who faces it. The head tilts around the neck
 * and every feature hangs on it, so the profile and the front view are the same person.
 */
#pragma once
#include "simd.h"

/** What the film moves in set B, frame by frame. */
struct Head {
  float tilt = 0, breath = 0, flareL = 0, flareR = 0, pressL = 0, pressR = 0;
  float lidL = .2f, lidR = .2f, brow = 0, smile = .25f, gazeX = 0, gazeY = 0;
  float handL = 1.5f, handR = 1.5f;   // how far each hand is from the nose
  float morning = 0, cup = 0, cupX = 0, cupY = 0, cupZ = 0;
  float lines = 0, sweep = 9;         // the contour drawing, and how far down it has come
  float glow = 0, cushion = .8f;      // the nose lit from inside, and how plump the lazy cushion is
  float t = 0;
};

enum { SKIN, HAIR, EYE, LASH, CLOTH, NAIL, MUG, TEA };
struct Hit { F d; F id; };

inline V3 tilted(const Head& h, V3 p) {
  float c = std::cos(h.tilt), s = std::sin(h.tilt);
  F y = p.y + F(.9f), z = p.z + F(.2f);
  return {p.x, y * F(c) + z * F(s) - F(.9f), z * F(c) - y * F(s) - F(.2f)};
}

inline void pick(Hit& a, F d, int id) { M m = d < a.d; a.id = sel(m, F(float(id)), a.id); a.d = vmin(a.d, d); }

/** Upper and lower edge of the open eye for a point beside the eye's center: an almond. */
inline void lids(const Head& h, V3 e, F side, F& up, F& low) {
  F open = sel(side > F(0.f), F(h.lidR), F(h.lidL));
  F w = vmax(F(1.f) - sq(e.x * F(1 / .168f)), 0.f);
  w = vsqrt(w);
  F rest = F(-.40f) + F(.42f) * vmin(sq(e.x * F(1 / .168f)), 1.3f) * sat(F(1.f) - open * F(1.3f));   // a closed eye hangs in a bow
  up = rest + F(.06f) * sat(open * F(1.3f)) + (F(.90f) * open) * w + e.x * F(.10f);
  low = rest + F(.06f) * sat(open * F(1.3f)) - F(.20f) * sat(open * F(1.4f)) * w + e.x * F(.10f);
}

constexpr float KNUCKLE[3] = {.36f, -.25f, 1.055f};
/** A point as the hand of side `s` has it, `away` from the nose; at 0 its fingertip is pushed into the wing. */
inline V3 inHand(V3 p, float s, float away) { return {p.x * F(s) - F(.93f * away) + F(.052f), p.y + F(.62f * away) - F(.012f), p.z + F(.085f) - F(.10f * away)}; }
/** The last joint of the pointing finger, which is what dents the nose. */
inline F fingertip(V3 q) { const float tip[3] = {.215f, -.215f, .93f}; return cap(q, tip, KNUCKLE, .062f, .068f); }

/** The hand that presses from side `s` (1 the right of the picture), `away` from the nose. */
inline void hand(Hit& out, V3 p, float s, float away) {
  V3 q = inHand(p, s, away);
  F far = length(q - V3{.75f, -.75f, .95f}) - F(1.25f);
  if (!(far < out.d)) return;
  const float j2[3] = {.60f, -.345f, 1.13f}, k1[3] = {.93f, -.62f, 1.02f};
  F f = smin(fingertip(q), cap(q, KNUCKLE, j2, .068f, .076f), .03f);
  f = smin(f, cap(q, j2, k1, .076f, .10f), .04f);
  F d = f;
  for (int i = 0; i < 3; ++i) {                      // the other three, folded into the palm
    float o = .135f * float(i + 1);
    const float a[3] = {.95f + .02f * i, -.64f - o, 1.0f - .03f * i}, b[3] = {.70f + .035f * i, -.60f - o * 1.02f, 1.14f - .04f * i}, c[3] = {.80f + .03f * i, -.63f - o, .92f - .03f * i};
    F g = smin(cap(q, a, b, .088f, .076f), cap(q, b, c, .074f, .062f), .03f);
    d = smin(d, g, .025f);
  }
  const float ta[3] = {1.02f, -.72f, .84f}, tb[3] = {.77f, -.56f, .90f}, tc[3] = {.60f, -.49f, .985f};
  d = smin(d, smin(cap(q, ta, tb, .10f, .078f), cap(q, tb, tc, .076f, .062f), .03f), .025f);
  d = smin(d, ell(q - V3{1.05f, -.84f, .92f}, .20f, .28f, .15f), .10f);
  const float wa[3] = {1.12f, -1.0f, .88f}, wb[3] = {1.6f, -1.9f, .7f};
  d = smin(d, cap(q, wa, wb, .145f, .17f), .10f);
  const float sa[3] = {1.27f, -1.28f, .82f}, sb[3] = {1.9f, -2.4f, .6f};
  F nail = ell(q - V3{.268f, -.206f, 1.010f}, .054f, .036f, .026f);
  pick(out, d, SKIN);
  pick(out, nail, NAIL);
  pick(out, cap(q, sa, sb, .215f, .27f) + F(.010f) * vsin(q.y * F(46.f) - q.x * F(20.f)), CLOTH);
}

/** The mug, around its own center: a round wall with a rim, a handle, and tea in it. */
inline void mug(Hit& out, V3 p) {
  F r = vsqrt(p.x * p.x + p.z * p.z);
  F belly = F(.30f) - F(.10f) * sq(p.y + F(.05f)) * F(3.f);
  F wall = smax(vabs(r - belly) - F(.022f), vabs(p.y) - F(.25f), .035f);
  F base = smax(r - belly, vabs(p.y + F(.235f)) - F(.03f), .03f);
  F hr = vsqrt(sq(p.z - F(.31f)) + sq(p.y - F(-.01f)));
  F handle = vsqrt(sq(hr - F(.145f)) + sq(p.x * F(.8f))) - F(.036f);
  handle = smax(handle, F(.265f) - r, .02f);
  F d = smin(vmin(wall, base), handle, .03f);
  pick(out, d, MUG);
  pick(out, vmax(r - belly, vabs(p.y - F(.17f)) - F(.012f)), TEA);
  // four fingers around the near side, a palm behind, and an arm that comes from below
  F grip(9.f), turn = vatan2(p.z, p.x);
  for (int i = 0; i < 4; ++i) {
    float y = .115f - .098f * i, end = (i == 0 ? .62f : i == 1 ? .78f : i == 2 ? .72f : .50f), rad = .054f - .003f * i;
    F a = clampf(turn, -1.25f, end);
    V3 on{p.x - vcos(a) * F(.335f), p.y - F(y) - F(.03f) * a, p.z - vsin(a) * F(.335f)};
    grip = smin(grip, length(on) - F(rad) - F(.007f) * vexp(-sq((a - F(.05f)) * F(5.f))), .016f);
  }
  grip = smin(grip, ell(p - V3{.10f, -.06f, -.42f}, .15f, .23f, .13f), .08f);
  const float ua[3] = {.10f, -.20f, -.46f}, ub[3] = {.14f, -1.3f, -.95f}, va[3] = {.115f, -.46f, -.58f}, vb[3] = {.14f, -1.8f, -1.15f};
  grip = smin(grip, cap(p, ua, ub, .125f, .15f), .09f);
  pick(out, grip, SKIN);
  pick(out, cap(p, va, vb, .185f, .25f) + F(.008f) * vsin(p.y * F(46.f) + p.z * F(24.f)), CLOTH);
}

/** How far the wing beside a point is pressed in and how far it flares; the two sides go over into each other, so the middle has no seam. */
inline void sides(const Head& h, F x, F& press, F& flare) {
  F right = smooth(-.045f, .045f, x);
  press = mix(F(h.pressL), F(h.pressR), right); flare = mix(F(h.flareL), F(h.flareR), right);
}

inline Hit headMap(const Head& h, V3 w) {
  V3 p = tilted(h, w);
  F s = p.x, ax = vsqrt(p.x * p.x + F(.0003f));
  F press, flare;
  sides(h, s, press, flare);
  F d = smin(ell(p - V3{0.f, .42f, -.28f}, .73f, .80f, .86f), ell(p - V3{0.f, -.12f, .08f}, .60f, .88f, .60f), .28f);
  d = smin(d, ell(p - V3{0.f, -.80f, .46f}, .22f, .17f, .20f), .24f);
  V3 a{ax, p.y, p.z};
  d = smin(d, ell(a - V3{.335f, -.20f - .02f * h.smile, .41f}, .22f, .21f, .20f), .16f);
  d = smin(d, ell(a - V3{.215f, .385f + .03f * h.brow, .520f}, .235f, .105f, .125f), .20f);
  V3 e = a - V3{.285f, .165f, .455f};
  d = smax(d, -ell(a - V3{.275f, .155f, .80f}, .190f, .120f, .20f), .19f);
  // the nose: a bridge, a tip, two wings, and the two openings
  const float na[3] = {0.f, .30f, .62f}, nb[3] = {0.f, -.085f, .835f};
  F nose = cap(p, na, nb, .072f, .098f);
  nose = smin(nose, ell(p - V3{0.f, -.130f, .870f}, .126f, .113f, .125f), .07f);
  V3 wing{(ax - (F(.128f) + F(.020f) * flare - F(.062f) * press)) / (F(1.f) - F(.22f) * press), p.y + F(.205f), p.z - F(.785f)};
  nose = smin(nose, ell(wing, .082f, .092f, .125f), .045f);
  nose = smin(nose, ell(p - V3{0.f, -.235f, .81f}, .036f, .055f, .12f), .04f);
  nose = smin(nose, ell(p - V3{0.f, -.17f, .69f}, .165f, .12f, .15f), .06f);
  d = smin(d, nose, .10f);
  // mouth: a soft mound, two lips that weld late so that a line stays between them
  F my = p.y - F(.30f * h.smile) * ax * ax + F(.02f * h.smile);
  d = smin(d, ell(V3{p.x, my + F(.50f), p.z - F(.585f)}, .27f, .17f, .165f), .11f);
  F bow = vsqrt(p.x * p.x + F(.0022f));                // rounder than `ax`, so that no crease climbs from the lips to the nose
  F lipU = ell(V3{bow - F(.062f), my + F(.462f), p.z - F(.735f)}, .125f, .036f, .062f);
  F lipL = ell(V3{p.x, my + F(.535f), p.z - F(.722f)}, .135f, .044f, .068f);
  d = smin(d, vmin(lipU, lipL), .028f);
  V3 hole{ax - (F(.074f) + F(.012f) * flare - F(.026f) * press), p.y + F(.280f) - F(.10f) * (p.z - F(.82f)), p.z - F(.810f)};
  F squeeze = F(1.f) - F(.92f) * press + F(.18f) * flare;
  V3 hq{hole.x / squeeze, (hole.y - F(.022f) * press) / (F(1.f) - F(.42f) * press), hole.z};   // pressed shut, it is short as well: a line that ends above the lip
  d = smax(d, -ell(hq, .043f, .110f, .074f) * vmin(squeeze, 1.f), .028f * std::max(.3f, 1.f - .7f * std::max(h.pressL, h.pressR)));
  if (h.handL < .3f) d = smax(d, F(.003f) - fingertip(inHand(w, -1.f, h.handL)), .045f);   // flesh gives way under the fingertip
  if (h.handR < .3f) d = smax(d, F(.003f) - fingertip(inHand(w, 1.f, h.handR)), .045f);
  // the ear: a leaf with a bowl
  V3 er{ax - F(.70f), p.y - F(.05f), p.z + F(.22f)};
  V3 eq{er.x - F(.35f) * er.z * F(-1.f), er.y - F(.25f) * er.z, er.z};
  F ear = ell(eq, .062f, .245f, .165f);
  ear = smax(ear, -ell(eq - V3{.055f, .02f, .015f}, .05f, .155f, .085f), .035f);
  d = smin(d, ear, .05f);
  const float n0[3] = {0.f, -.75f, -.22f}, n1[3] = {0.f, -2.f, -.42f};
  d = smin(d, cap(p, n0, n1, .335f, .37f), .13f);
  Hit out{d, F(float(SKIN))};
  // eye and lids
  F ball = length(e) - F(.158f);
  F up, low;
  lids(h, e, s, up, low);
  F elev = e.y, z = vmax(e.z, .02f);
  F gap = vmax(elev - z * up, z * low - elev) * F(.86f);
  F lid = smax(length(e) - F(.176f), -gap, .012f);
  out.d = smin(out.d, smax(lid, -e.z - F(.02f), .02f), .022f);
  F lash = vmax(vabs(elev - z * up) - F(.0085f), vabs(length(e) - F(.185f)) - F(.017f));
  lash = vmax(lash, F(.04f) - e.z);
  pick(out, ball, EYE);
  pick(out, lash, LASH);
  // hair: a cap with a hairline, drawn back into a bun
  F cap_ = ell(p - V3{0.f, .49f, -.34f}, .795f, .84f, .90f);
  F line = (p.z - F(.30f)) * F(.80f) - (p.y - F(.60f)) * F(.62f) + F(.05f) * vabs(s);
  F strand = vsin(vatan2(p.x, p.y + F(-.55f) + F(.5f) * (p.z + F(1.f))) * F(46.f)) * F(.006f);
  F hair = smax(smax(cap_ + strand, line, .05f), F(-.22f) - p.y, .08f);
  V3 bun = p - V3{0.f, 1.02f, -1.12f};
  F knot = length(bun) - F(.36f) + F(.014f) * vsin(vatan2(bun.y, bun.z) * F(9.f) + length(V3{bun.x, 0.f, 0.f}) * F(22.f));
  pick(out, smin(hair, knot, .06f), HAIR);
  // a roll-neck and shoulders, which breathe
  const float c0[3] = {0.f, -1.20f, -.30f}, c1[3] = {0.f, -1.44f, -.34f};
  F knit = F(.009f) * vsin(vatan2(w.x, w.z + F(.3f)) * F(44.f)) * smooth(-1.055f, -1.13f, w.y);
  F cloth = smax(cap(w, c0, c1, .405f, .42f) + knit, w.y + F(1.055f) + F(.16f) * (w.z + F(.3f)), .07f);   // the roll-neck ends in a round, plain hem
  cloth = smin(cloth, ell(w - V3{0.f, -2.75f, -.35f}, 1.12f, 1.0f, .62f), .20f);
  cloth = smin(cloth, ell(w - V3{0.f, -2.06f + .03f * h.breath, -.40f}, 1.36f, .60f + .03f * h.breath, .56f + .05f * h.breath), .16f);
  pick(out, cloth, CLOTH);
  if (h.handL < 1.4f) hand(out, w, -1.f, h.handL);
  if (h.handR < 1.4f) hand(out, w, 1.f, h.handR);
  if (h.cup > 0) mug(out, w - V3{h.cupX, h.cupY, h.cupZ});
  return out;
}

/** The room out of focus: a tall window, its curtain moving, and a plant; by night plum, in the morning peach. */
inline V3 room(const Head& h, F x, F y) {
  F m(h.morning);
  V3 wall = mix(V3{.085f, .018f, .050f}, V3{.36f, .125f, .100f}, m);
  wall *= F(.55f) + F(.5f) * smooth(-1.9f, 1.4f, y);
  V3 sky = mix(V3{.98f, .23f, .15f}, V3{1.45f, .80f, .42f}, m);
  sky = mix(sky, mix(V3{.40f, .062f, .115f}, V3{1.05f, .42f, .28f}, m), smooth(-.3f, 1.5f, y));
  auto edge = [](F d) { return F(1.f) - smooth(-.09f, .09f, d); };
  F wx = x - F(.10f), wy = y - F(.55f);
  F pane = edge(vmax(vabs(wx) - F(.80f), vabs(wy) - F(1.30f)));
  F bars = F(1.f) - F(.72f) * edge(vmin(vabs(wx) - F(.035f), vabs(wy - F(.25f)) - F(.035f)));
  V3 c = mix(wall, sky * bars, pane);
  F sway = F(.05f) * vsin(y * F(2.1f) + F(h.t * 1.1f)) + F(.03f) * vsin(y * F(4.3f) - F(h.t * 1.7f));
  F fold = F(.62f) + F(.38f) * vsin((x + sway) * F(24.f) + F(1.6f) * vsin(y * F(1.3f) + F(h.t * .8f)));
  F cur = F(1.f) - smooth(-.10f, .10f, F(.50f) + sway * F(1.6f) + F(.12f) * y - x * F(1.f)) ;
  V3 cloth = mix(V3{.34f, .058f, .085f}, V3{.80f, .32f, .24f}, m) * (F(.45f) + F(.75f) * fold);
  c = mix(c, cloth, cur * F(.93f));
  F stem = x + F(.86f) - F(.16f) * sq(y + F(1.2f)) + F(.03f * std::sin(h.t * .8f)) * (y + F(1.2f));
  F leafs = vmax(vabs(stem) - F(.012f), vabs(y + F(.65f)) - F(.62f));
  for (int i = 0; i < 9; ++i) {                      // round leaves on a sprig that stands on the sill
    float ly = -1.05f + .135f * i, side = i % 2 ? 1.f : -1.f, big = .105f - .006f * i;
    F u = (stem - F(side * (.03f + big))) , v = y - F(ly) - F(.35f * side) * u;
    leafs = vmin(leafs, vsqrt(sq(u) + sq(v * F(1.45f))) - F(big));
  }
  F pot = vmax(vabs(x + F(.86f)) - F(.17f) - F(.12f) * (y + F(1.4f)), vabs(y + F(1.36f)) - F(.17f));
  c = mix(c, mix(V3{.040f, .008f, .028f}, V3{.15f, .045f, .048f}, m), (F(1.f) - smooth(-.03f, .04f, vmin(leafs, pot))) * F(.88f));
  return c;
}

/** Color and distance along each ray for set B. */
inline void shadeHead(const Head& h, V3 o, V3 d, F sx, F sy, F px, V3& color, F& far) {
  F t(0.f), least(9.f);
  Hit r{F(1.f), F(0.f)};
  // enter the ball that holds everything
  V3 oc = o - V3{0.f, -.2f, .2f};
  F b = dot(oc, d), q = b * b - dot(oc, oc) + F(2.6f * 2.6f);
  t = vmax(-b - vsqrt(q), .02f);
  M alive = _mm512_cmp_ps_mask(q.v, _mm512_setzero_ps(), _CMP_GT_OQ), got = 0;
  F end = -b + vsqrt(q);
  for (int i = 0; i < 90 && alive; ++i) {
    r = headMap(h, o + d * t);
    least = sel(alive, vmin(least, r.d), least);
    M close = (r.d < px * t * F(.45f)) & alive;
    got |= close;
    alive &= ~close;
    t = sel(alive, t + r.d * F(.86f), t);
    alive &= t < end;
  }
  V3 back = room(h, sx + d.x * F(.25f), sy + d.y * F(.10f));
  // rings of the distance field around the face, for the drawing
  F drawn = F(h.lines) * smooth(-.12f, .12f, F(-h.sweep) + sy);
  V3 paper = mix(V3{.050f, .010f, .040f}, V3{.085f, .020f, .062f}, smooth(-1.6f, 1.6f, sy));
  if (h.lines > 0) {
    F ring = vabs(fract(least * F(9.f) - F(h.t * .5f)) - F(.5f));
    paper += V3{.55f, .13f, .16f} * (smooth(.40f, .49f, ring) * vexp(least * F(-2.2f)) * F(.55f));
  }
  color = mix(back, paper, drawn);
  far = sel(got, t, F(50.f));
  if (!got) return;
  V3 p = o + d * t;
  r = headMap(h, p);
  F e0 = vmax(px * t * F(.8f), .0012f);
  V3 n{0.f, 0.f, 0.f};
  const float k[4][3] = {{1, -1, -1}, {-1, -1, 1}, {-1, 1, -1}, {1, 1, 1}};
  for (auto& c : k) { V3 v{c[0], c[1], c[2]}; n += v * headMap(h, p + v * e0).d; }
  n = norm(n);
  V3 v = d * F(-1.f), hp = tilted(h, p);
  float mo = h.morning;
  // light: a warm window behind and above, a rose fill in front, a low bounce
  V3 key = norm(V3{-.55f, .62f, .56f}), rim = norm(V3{.45f, .50f, -.74f}), rim2 = norm(V3{-.72f, .28f, -.63f});
  V3 keyC = V3{1.55f, .92f, .70f} * F(.86f + .62f * mo), rimC = mix(V3{2.7f, .74f, .50f}, V3{2.7f, 1.55f, .95f}, F(mo));
  V3 fillC = mix(V3{.31f, .105f, .175f}, V3{.42f, .235f, .235f}, F(mo));
  F sh(1.f), s(.02f);
  for (int i = 0; i < 13; ++i) {
    F m = headMap(h, p + n * F(.014f) + key * s).d;
    sh = vmin(sh, sat(F(.5f) + F(3.4f) * m / s));
    s += clampf(m * F(.8f), .018f, .13f);
  }
  sh = sh * sh * (F(3.f) - F(2.f) * sh);
  F ao(0.f), wgt(1.f);
  for (int i = 1; i <= 4; ++i) { float l = .035f * i * i * .55f + .02f; ao += (F(l) - headMap(h, p + n * F(l)).d) * wgt * F(2.6f); wgt *= F(.62f); }
  ao = vexp(-vmax(ao, 0.f) * F(1.25f));
  // how much light comes through from behind: the field sampled inward along the light
  F thin = sat(F(.5f) + headMap(h, p + rim * F(.13f)).d * F(3.6f)) * F(.6f) + sat(F(.5f) + headMap(h, p + rim2 * F(.11f)).d * F(4.f)) * F(.4f);
  F nv = sat(dot(n, v)), fres = pw(F(1.f) - nv, 4);
  // skin
  F mott = fbm(hp * F(7.f)), pore = noise(hp * F(120.f));
  V3 alb = mix(V3{.80f, .335f, .225f}, V3{.88f, .43f, .30f}, mott);
  F handAxis = vabs(hp.x);
  F blush = smooth(.84f, .74f, p.z) * vexp(-sq((handAxis - F(.36f)) * F(5.f)) - sq((hp.y + F(.20f)) * F(5.f))) + F(1.15f) * vexp(-sq(hp.x * F(5.5f)) - sq((hp.y + F(.17f)) * F(5.5f)) - sq((hp.z - F(.89f)) * F(4.5f)));
  alb = mix(alb, V3{.86f, .165f, .135f}, sat(blush) * F(.50f));
  F my = hp.y - F(.30f * h.smile) * hp.x * hp.x + F(.02f * h.smile);
  F lipM = smooth(.0f, .012f, F(.060f) - vabs(my + F(.497f)) - F(1.55f) * hp.x * hp.x + F(.010f) * vexp(-sq((handAxis - F(.05f)) * F(26.f)))) * smooth(.52f, .60f, hp.z);
  alb = mix(alb, V3{.60f, .085f, .105f}, lipM * F(.86f));
  F fcx = vfloor(hp.x * F(19.f)), fcy = vfloor(hp.y * F(19.f));   // freckles: at most one round, soft dot to a square of skin
  __m512i fi = _mm512_cvtps_epi32(fcx.v), fj = _mm512_cvtps_epi32(fcy.v);
  auto fr = [&](int k) { return hash3(fi, fj, _mm512_set1_epi32(k)); };
  F fdot = vsqrt(sq(hp.x * F(19.f) - fcx - F(.32f) - F(.36f) * fr(1)) + sq(hp.y * F(19.f) - fcy - F(.32f) - F(.36f) * fr(2))), fsize = F(.12f) + F(.15f) * fr(3);
  F freck = smooth(fsize, fsize * F(.35f), fdot) * smooth(.52f, .56f, fr(4)) * vexp(-sq((hp.y + F(.075f)) * F(7.f))) * smooth(.45f, .7f, hp.z) * smooth(.47f, .33f, handAxis);
  alb = mix(alb, V3{.56f, .15f, .08f}, freck * F(.42f));
  // brows: one tapered shape on the ridge, round at the nose and pointed at the temple, with fine strands that lean along it
  F bu = (handAxis - F(.105f)) * F(1 / .345f), bk = sat(bu);
  F arc = hp.y - F(.372f + .055f * h.brow) - F(.075f) * vsin(vmin(bk * F(2.35f), 3.f)) + F(.030f) * bk;
  F thick = F(.031f) * vsqrt(sat(bu * F(6.f))) * (F(1.f) - F(.93f) * bk * bk);
  F lean = noise(V3{(handAxis - arc * F(1.1f)) * F(95.f), arc * F(20.f), F(1.f)});
  F browM = smooth(.0075f, -.0065f, vabs(arc) - thick + (lean - F(.5f)) * F(.007f)) * smooth(-.01f, .05f, bu) * smooth(1.02f, .94f, bu) * smooth(.30f, .40f, hp.z);
  alb = mix(alb, mix(V3{.060f, .012f, .026f}, V3{.135f, .030f, .046f}, lean), browM * F(.94f));
  F kd = sat((dot(n, key) + F(.22f)) * F(1 / 1.22f)), shc = sh * F(.86f) + F(.14f);
  V3 soft = V3{sat(kd * F(1.10f) + F(.03f)), kd * kd * F(.45f) + kd * F(.55f), kd * kd * F(.65f) + kd * F(.35f)};
  F pressed, flared;
  sides(h, hp.x, pressed, flared);
  F inside = ell(V3{(handAxis - F(.074f) + F(.026f) * pressed) / (F(1.f) - F(.90f) * pressed), hp.y + F(.25f), hp.z - F(.80f)}, .055f, .10f, .075f);
  F dark = smooth(.030f, -.012f, inside) * smooth(-.19f, -.23f, hp.y);
  thin *= F(1.f) - dark;
  F touch(0.f);                                       // the shade a fingertip leaves on the skin around it
  if (std::min(h.handL, h.handR) < .5f) {
    F hd = vmin(fingertip(inHand(p, -1.f, h.handL)), fingertip(inHand(p, 1.f, h.handR)));
    Hit own{F(9.f), F(0.f)};                          // the finger does not shade itself
    hand(own, p, -1.f, h.handL); hand(own, p, 1.f, h.handR);
    touch = vexp(vmax(hd, 0.f) * F(-24.f)) * smooth(.002f, .007f, own.d);
  }
  ao *= F(1.f) - F(.92f) * dark;
  V3 aoC{vsqrt(ao), ao, ao * ao * F(.35f) + ao * F(.65f)};
  V3 c = alb * soft * keyC * shc;
  c += alb * fillC * aoC * (F(.95f) + F(.75f) * n.z + F(.25f) * n.y);
  F rl = sat(dot(n, rim) * F(.9f) + F(.12f)), rl2 = sat(dot(n, rim2) * F(.9f) + F(.12f));
  c += alb * rimC * (rl * F(.80f) + rl2 * F(.62f)) * vsqrt(ao);
  c += V3{1.55f, .20f, .10f} * (pw(thin, 3) * F(.50f + .15f * mo)) * (F(.35f) + F(.65f) * ao) * (F(1.f) - browM * F(.8f));
  c += rimC * (fres * F(.42f) * ao * (F(1.f) - F(.85f) * browM) * sat(F(.55f) + dot(n, rim) * F(.5f) + dot(n, rim2) * F(.4f)));
  V3 hv = norm(key + v), hr = norm(rim2 + v);
  F oily = F(.55f) + F(.5f) * pore;
  c = c * mix(V3{1.f}, V3{.60f, .36f, .40f}, touch);
  F spec = pw(sat(dot(n, hv)), 28) * F(.17f) + pw(sat(dot(n, hv)), 150) * F(.30f) * (F(.4f) + sat(blush) * F(1.2f) + lipM * F(2.2f));
  c += V3{1.f, .82f, .72f} * (spec * oily * sh * (F(1.f) - F(.92f) * browM));
  // the nose lit from inside, with the lazy cushion in it
  if (h.glow > 0) {
    F gy = hp.y + F(.125f), gz = hp.z - F(.800f), lean = gz + F(.45f) * gy;   // the inside of the nose follows its bridge
    float sw = h.cushion;
    F side = smooth(-.25f, .55f, n.x) * smooth(-.01f, .09f, hp.x);
    F q = sq((gy - F(.02f)) * F(1 / .215f)) + sq((lean - F(.005f)) * F(1 / .135f));
    F lit = vexp(-q * q * F(.60f)) * side * F(h.glow);                      // light that seeps through skin has no edge
    F cq = sq((gy + F(.012f)) * F(1.f / (.082f + .050f * sw))) + sq((lean + F(.040f) + F(.8f) * sq(gy)) * F(1.f / (.042f + .040f * sw)));
    F plump = smooth(1.70f, .20f, cq);
    c = mix(c, c * V3{.14f, .050f, .045f} + V3{1.02f, .078f, .040f}, lit * F(.93f));
    c = c * mix(V3{1.f}, V3{.44f, .30f, .62f}, plump * sat(lit * F(1.25f)));  // the cushion is only a shade in that light
  }
  // hair
  if ((r.id > F(.5f)) & (r.id < F(1.5f)) & got) {
    M m = (r.id > F(.5f)) & (r.id < F(1.5f));
    F str = noise(V3{vatan2(hp.x, hp.y - F(.55f) + F(.5f) * (hp.z + F(1.f))) * F(60.f), hp.z * F(3.f), hp.y * F(2.f)});
    V3 ha = mix(V3{.035f, .007f, .020f}, V3{.120f, .022f, .044f}, str);
    F band = pw(sat(F(1.f) - vabs(dot(n, norm(V3{0.f, .9f, .25f})) - F(.72f)) * F(2.1f)), 4);
    V3 hc = ha * keyC * (kd * shc * F(.9f)) + ha * fillC * ao * F(1.4f) + rimC * ha * (rl + rl2) * F(1.7f) + V3{.75f, .22f, .26f} * (band * str * F(.38f) * shc) + rimC * (fres * F(.16f) * (F(.4f) + str));
    c = sel(m, hc, c);
  }
  // eyes
  M me = (r.id > F(1.5f)) & (r.id < F(2.5f));
  if (me & got) {
    F sd = sel(hp.x > F(0.f), F(1.f), F(-1.f));
    V3 e = norm(V3{hp.x - sd * F(.285f), hp.y - F(.165f), hp.z - F(.455f)});
    V3 g = norm(V3{F(h.gazeX) - sd * F(.03f), F(h.gazeY), 1.f});
    F a = vsqrt(vmax(F(2.f) - F(2.f) * dot(e, g), 0.f));
    F iris = smooth(.545f, .515f, a), pupil = smooth(.245f, .215f, a), ringD = vexp(-sq((a - F(.525f)) * F(17.f)));
    F ang = vatan2(e.y - g.y, e.x - g.x), ray = noise(V3{ang * F(7.f), a * F(5.f), sd});
    V3 ic = mix(V3{.23f, .055f, .040f}, V3{.95f, .40f, .13f}, sat((a - F(.2f)) * F(2.6f)) * (F(.45f) + F(.75f) * ray));
    V3 ec = mix(V3{.86f, .70f, .66f}, ic, iris);
    ec *= F(1.f) - F(.78f) * ringD;
    ec *= F(1.f) - F(.95f) * pupil;
    F up, low;
    lids(h, V3{vabs(hp.x) - F(.285f), hp.y - F(.165f), hp.z - F(.455f)}, hp.x, up, low);
    F shade = smooth(-.01f, .30f, up - e.y / vmax(e.z, .1f));
    ec *= (fillC * F(1.7f) + keyC * (F(.35f) + F(.4f) * sh)) * (F(.25f) + F(.75f) * shade);
    V3 cl = norm(V3{-.34f, .30f, 1.f}), cl2 = norm(V3{.36f, -.22f, 1.f});
    ec += V3{1.9f, 1.7f, 1.55f} * (smooth(.992f, .9955f, dot(e, cl)));
    ec += V3{.9f, .38f, .30f} * (smooth(.986f, .999f, dot(e, cl2)) * F(.5f)) ;
    c = sel(me, ec, c);
  }
  c = sel((r.id > F(2.5f)) & (r.id < F(3.5f)), V3{.030f, .006f, .016f} + rimC * (fres * F(.03f)), c);
  M mc = (r.id > F(3.5f)) & (r.id < F(4.5f));
  if (mc & got) {
    F wool = noise(p * F(70.f));
    V3 wa = mix(V3{.085f, .018f, .050f}, V3{.17f, .035f, .080f}, wool);
    V3 cc = wa * keyC * (kd * shc) + wa * fillC * ao * F(1.7f) + rimC * wa * (rl + rl2) * F(1.35f) + rimC * (fres * F(.07f));
    c = sel(mc, cc, c);
  }
  M mn = (r.id > F(4.5f)) & (r.id < F(5.5f));
  c = sel(mn, c * V3{1.05f, 1.12f, 1.12f} + V3{.9f, .7f, .62f} * (pw(sat(dot(n, hv)), 60) * F(.5f)), c);
  M mm = (r.id > F(5.5f)) & (r.id < F(6.5f));
  if (mm & got) {
    F band = smooth(.10f, .085f, vabs(p.y - F(h.cupY - .02f)));
    V3 ma = mix(V3{.90f, .74f, .62f}, V3{.62f, .13f, .15f}, band);
    F wave = smooth(.018f, .006f, vabs(p.y - F(h.cupY - .02f) - F(.035f) * vsin(vatan2(p.x - F(h.cupX), p.z - F(h.cupZ)) * F(12.f))));
    ma = mix(ma, V3{.95f, .78f, .66f}, wave);
    V3 cc = ma * keyC * (kd * shc * F(.75f)) + ma * fillC * ao * F(1.5f) + rimC * ma * (rl + rl2) * F(.6f) + V3{1.f, .9f, .8f} * (pw(sat(dot(n, hv)), 120) * F(.8f) + pw(sat(dot(n, hr)), 60) * F(.5f)) + rimC * (fres * F(.2f));
    c = sel(mm, cc, c);
  }
  c = sel(r.id > F(6.5f), V3{.55f, .16f, .035f} * (F(.5f) + F(.5f) * ao) + rimC * F(.12f), c);
  if (h.lines > 0) {
    F depth = p.x * F(.62f) + p.y * F(.18f) + p.z * F(.9f);
    V3 dir = norm(V3{.62f, .18f, .9f});
    F grade = length(dir - n * dot(dir, n)) / vmax(nv, .12f);
    F u = vabs(fract(depth * F(30.f) - F(h.t * .25f)) - F(.5f)), wide = px * t * F(30.f) * grade * F(1.15f);
    F ln = smooth(wide, wide * F(.25f), F(.5f) - u) * sat(F(.40f) / vmax(wide, .001f));
    F u5 = vabs(fract(depth * F(6.f) - F(h.t * .05f)) - F(.5f)), w5 = wide * F(.42f);
    F l5 = smooth(w5, w5 * F(.3f), F(.5f) - u5);
    V3 dc = V3{.075f, .016f, .052f} + mix(V3{1.05f, .27f, .24f}, V3{1.9f, 1.05f, .78f}, l5) * vmax(ln, l5) + V3{.95f, .30f, .26f} * (fres * F(.8f));
    M em = me & got;
    dc = sel(em, dc + c * F(.55f), dc);
    c = mix(c, dc, drawn);
  }
  color = sel(got, c, color);
}
