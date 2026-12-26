/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The lanternfish: a solid that rays are marched into, one body length long, snout at x = 0, back up, its left side toward the
 * viewer. The same solid is drawn once in eight beats of its tail and nine turns, and those pictures are the crowd.
 */
#pragma once
#include "draw.h"

/** What lights an animal; directions are seen from the viewer: right, up, toward us. */
struct Lamp {
  P3 key{-.35f, .85f, .4f}, keyColor{.55f, .8f, 1.f};
  P3 above{.10f, .22f, .32f}, below{.015f, .04f, .07f};
  P3 side{1, 0, .2f}, sideColor{0, 0, 0};
  float pearls = 1;
};
/** How a fish holds itself. `turn` brings its snout toward us, `bank` shows its belly, `ring` is the echo inside it. */
struct Pose {
  float x, y, length, nose = 0;
  bool right = false;
  float turn = 0, bank = 0, beat = 0, lid = 0, lookX = 0, lookY = 0, ring = 0, amber = 0, gape = 0, swing = 1;
};

/** Reads a table of sixteen knots at `u`, 0 to 15, with a smooth curve through them. */
inline F knots(const float (&t)[16], F u) {
  u = clampf(u, 0.f, 14.999f);
  F i = vfloor(u), f = u - i;
  __m512 table = _mm512_loadu_ps(t);
  __m512i n = _mm512_cvtps_epi32(i.v), lo = _mm512_setzero_si512(), hi = _mm512_set1_epi32(15);
  auto at = [&](int k) { return F(_mm512_permutexvar_ps(_mm512_min_epi32(_mm512_max_epi32(_mm512_add_epi32(n, _mm512_set1_epi32(k)), lo), hi), table)); };
  F a = at(-1), b = at(0), c = at(1), d = at(2);
  return (b * F(2.f) + (c - a) * f + (a * F(2.f) - b * F(5.f) + c * F(4.f) - d) * f * f + (b * F(3.f) - a - c * F(3.f) + d) * f * f * f) * F(.5f);
}

constexpr float BACK[16] = {.050f, .068f, .088f, .100f, .107f, .109f, .107f, .102f, .095f, .087f, .077f, .066f, .055f, .046f, .040f, .040f};
constexpr float BELLY[16] = {.044f, .066f, .084f, .097f, .105f, .108f, .106f, .100f, .092f, .082f, .070f, .057f, .046f, .038f, .034f, .037f};
constexpr float WIDTH[16] = {.034f, .046f, .054f, .056f, .055f, .053f, .050f, .046f, .041f, .036f, .031f, .025f, .019f, .014f, .010f, .007f};
constexpr float KNOT = 15 / .84f;
/** Where the pearls sit: how far back, and how high between the belly line (-1) and the back (1). */
constexpr float PEARLS[][2] = {{.185f, -.86f}, {.212f, -.88f}, {.240f, -.89f}, {.268f, -.89f}, {.297f, -.88f}, {.330f, -.87f}, {.362f, -.86f}, {.394f, -.85f}, {.426f, -.84f},
  {.472f, -.82f}, {.500f, -.80f}, {.528f, -.79f}, {.556f, -.77f}, {.584f, -.75f}, {.612f, -.73f}, {.640f, -.70f}, {.720f, -.62f}, {.748f, -.60f}, {.776f, -.58f},
  {.262f, -.30f}, {.284f, -.56f}, {.346f, -.42f}, {.372f, -.12f}, {.470f, -.48f}, {.494f, -.16f}, {.516f, .16f}, {.634f, -.22f}, {.812f, .30f}, {.815f, -.25f}, {.050f, -.62f}, {.138f, -.50f}, {.112f, -.88f}};

struct Fish {
  Pose p;
  Lamp l;
  float cn, sn, ct, st, cb, sb, swing;
  P3 toward, key, side;
  Fish(const Pose& pose, const Lamp& lamp) : p(pose), l(lamp) {
    cn = std::cos(p.nose); sn = std::sin(p.nose); ct = std::cos(p.turn); st = std::sin(p.turn); cb = std::cos(p.bank); sb = std::sin(p.bank);
    swing = .055f * p.swing;
    toward = local({0, 0, 1}); key = local(unit(l.key)); side = local(unit(l.side));
  }
  static P3 unit(P3 a) { return a * (1 / std::sqrt(a.x * a.x + a.y * a.y + a.z * a.z)); }
  /** A direction seen by the viewer, in the fish's own axes. */
  P3 local(P3 v) const {
    if (p.right) v.x = -v.x;
    float u = v.x * cn - v.y * sn, w = v.x * sn + v.y * cn, X = u * ct - v.z * st, Z = u * st + v.z * ct;
    return {X, w * cb - Z * sb, w * sb + Z * cb};
  }
  /** Where a point of the body stands on the screen. */
  P2 screen(float X, float Y, float Z = 0) const {
    float w = Y * cb + Z * sb, z = -Y * sb + Z * cb, u = (X - .38f) * ct + z * st;
    float dx = u * cn + w * sn, dy = -u * sn + w * cn;
    return {p.x + (p.right ? -dx : dx) * p.length, p.y - dy * p.length};
  }
  F bend(F X) const { return F(swing) * (F(.10f) + X * X * F(1.5f)) * vsin(F(p.beat) - X * F(5.2f)); }
  /**
   * How far along a ray the bent sheet in the middle of the body lies. The slope that divides each step is held away from 0, so
   * that the search settles on one fin even where the tail bends toward the line of sight.
   */
  F middle(V3 o, V3 d) const {
    const float face = toward.z < 0 ? -1.f : 1.f;
    F w(0.f);
    for (int i = 0; i < 7; ++i) {
      F X = o.x + d.x * w, at = bend(X), slope = (bend(X + F(.004f)) - at) * F(250.f), steep = vmax((d.z - d.x * slope) * F(face), .45f * std::max(std::abs(toward.z), .5f));
      w = w - (o.z + d.z * w - at) * F(face) / steep;
    }
    return w;
  }
  /** Distance to the body; also how high between belly and back, -1 to 1. */
  F body(V3 q, F* high = nullptr) const {
    F X = q.x, u = X * F(KNOT), nose = vsqrt(sat(X * F(1 / .055f)) * (F(2.f) - sat(X * F(1 / .055f))));
    F top = knots(BACK, u) * nose, low = knots(BELLY, u) * nose, wide = knots(WIDTH, u) * nose, mid = (top - low) * F(.5f) - F(.004f);
    F ry = vmax((top + low) * F(.5f), .002f), rz = vmax(wide, .0015f), y = (q.y - mid) / ry, z = (q.z - bend(X)) / rz;
    F r = vsqrt(y * y + z * z + F(1e-9f)), d = (r - F(1.f)) * vmin(ry, rz) * F(.85f);
    d = vmax(d, vmax(-X, X - F(.85f)));
    if (high) *high = clampf(y, -1.f, 1.f);
    return d;
  }
  /** A webbed fin: `u` from its front ray to its last, `h` from root to edge, `rays` of them. Adds itself over `c`. */
  void web(F u, F h, float rays, F lit, V3& c, F& a, float strong, F soft) const {
    F in = smooth(-soft, soft, u) * smooth(-soft, soft, F(1.f) - u) * smooth(F(-.04f), F(.03f), h);
    F tear = F(1.f) - vabs(fract(u * F(rays)) - F(.5f)) * F(.16f);
    in = in * (F(1.f) - smooth(tear - F(.12f), tear, h));
    F ray = vexp(-sq((fract((u - F(.5f)) * F(rays) * (F(1.f) - h * F(.16f)) + F(.5f)) - F(.5f)) * F(6.5f)));
    F v = in * (F(.38f) + F(.34f) * ray) * F(strong) * (F(1.f) - h * F(.35f));
    V3 col = (V3(F(.10f), F(.22f), F(.32f)) + V3(F(.24f), F(.36f), F(.46f)) * ray) * lit;
    c = c * (F(1.f) - v) + col * v; a = a + (F(1.f) - a) * v;
  }
  void draw(const Brush& b) const {
    const float L = p.length, pk = b.k / L, reach = .66f;
    P2 mid = screen(.5f, 0);
    const float front = std::max(.30f, .14f + .52f * std::abs(st));  // a tail that turns toward us still lies behind where rays start
    const int steps = 34 + int(60 * (front - .30f));
    const float ex = std::abs(ct * cn) * .54f + std::abs(sn) * .24f + std::abs(st) * .1f + .08f, ey = std::abs(ct * sn) * .54f + std::abs(cn) * .24f + .06f;
    const float fine = clamp01((1 / 44.f / pk - 2.5f) / 5);
    b.fill(mid.x - ex * L, mid.y - ey * L, mid.x + ex * L, mid.y + ey * L, [&](F x, F y, V3& col, F& al) {
      F dx = (x - F(p.x)) * F(1 / L), dy = (F(p.y) - y) * F(1 / L);
      if (p.right) dx = -dx;
      F u = dx * F(cn) - dy * F(sn), v = dx * F(sn) + dy * F(cn);
      if (!M((vabs(v) < F(.26f)) & (vabs(u) < F(reach + .04f)))) return;
      // The ray: a point in the plane of the screen, and the way toward the viewer.
      V3 o{u * F(ct) + F(.38f), v * F(cb) - u * F(st) * F(sb), v * F(sb) + u * F(st) * F(cb)}, d = wide(toward);
      // Fins that stand in the middle of the body.
      F w = middle(o, d);
      V3 f = o + d * w;
      F slope = (bend(f.x + F(.01f)) - bend(f.x)) * F(100.f), lit = F(.55f) + F(.45f) * vabs(slope * F(.6f) + F(.3f)), soft(std::max(pk * 9, .03f));
      V3 light = wide(l.above * 1.3f + l.keyColor * .35f + l.sideColor * .3f + P3{.05f, .08f, .1f});
      V3 c(0.f); F a(0.f);
      F tx = (f.x - F(.822f)) * F(1 / .178f), span = F(.034f) + F(.100f) * vmax(tx, 0.f) * (F(1.35f) - F(.35f) * tx), tv = f.y / span;
      F fork = F(.40f) + F(.62f) * vabs(tv) * vabs(tv);
      F tail = smooth(F(-.16f), F(-.04f), tx) * (F(1.f) - smooth(F(.90f), F(1.02f), vabs(tv))) * (F(1.f) - smooth(fork - F(.06f), fork + F(.03f), tx + vabs(fract(tv * F(8.f)) - F(.5f)) * F(.07f)));
      F tr = vexp(-sq((fract(tv * F(8.f) + F(.5f)) - F(.5f)) * F(4.5f)));
      F ta = tail * (F(.42f) + F(.34f) * tr) * (F(1.f) - F(.35f) * vmax(tx, 0.f));
      c = (V3(F(.09f), F(.20f), F(.30f)) + V3(F(.26f), F(.38f), F(.48f)) * tr) * lit * ta; a = ta;
      F topLine = knots(BACK, f.x * F(KNOT)) * F(.99f), lowLine = knots(BELLY, f.x * F(KNOT)) * F(.99f), flutter = vsin(F(p.beat * .5f) + f.x * F(9.f)) * F(.05f);
      F h = (f.y - topLine + F(.01f)) * F(1 / .108f);
      web((f.x - F(.345f) - h * F(.085f) + flutter * h * F(.2f)) * F(1 / .150f), h / (F(1.02f) - F(.55f) * sat((f.x - F(.36f)) * F(5.f))), 11, lit, c, a, .85f, soft);
      h = (-f.y - lowLine + F(.01f)) * F(1 / .082f);
      web((f.x - F(.480f) - h * F(.055f)) * F(1 / .215f), h / (F(1.02f) - F(.68f) * sat((f.x - F(.50f)) * F(4.2f))), 15, lit, c, a, .8f, soft);
      web((f.x - F(.330f) - h * F(.050f)) * F(1 / .040f), h * F(1.15f), 5, lit, c, a, .75f, soft * F(1.6f));
      h = (f.y - topLine + F(.004f)) * F(1 / .034f);
      web((f.x - F(.690f) - h * F(.02f)) * F(1 / .026f), h, 2, lit, c, a, .6f, soft * F(2.f));
      c = c * light * F(1.9f);

      // The body.
      F along(front), least(9.f), nearest(front);
      M live = 0xffff, hit = 0;
      for (int i = 0; i < steps && live; ++i) {
        F q = body(o + d * along);
        nearest = sel(M(live & (q < least)), along, nearest);
        least = sel(live, vmin(least, q), least);
        M now = live & (q < F(std::max(pk * .4f, .0006f)));
        hit |= now; live &= ~now;
        along = sel(live, along - vmax(q, .0008f), along);
        live &= along > F(-.04f - front);
      }
      along = nearest;  // a ray that only grazes the body takes its color where it came closest
      F cover = sel(hit, F(1.f), F(1.f) - sat(least * F(1 / (pk * 1.1f))));
      if (_mm512_cmp_ps_mask(cover.v, _mm512_set1_ps(.01f), _CMP_GT_OQ)) {
        V3 q = o + d * along;
        const F fx0 = o.x + d.x * along, fy0 = o.y + d.y * along;
        cover = cover * (F(1.f) - smooth(F(.796f), F(.842f), vmax(fx0, f.x) + sq(fy0 * F(24.f)) * F(.022f)));
        F high, e(.0032f), at = body(q, &high);
        V3 n = norm(V3{body(q + V3(e, F(0.f), F(0.f))) - at, body(q + V3(F(0.f), e, F(0.f))) - at, body(q + V3(F(0.f), F(0.f), e)) - at});
        F X = q.x, Y = q.y, near = smooth(F(-.004f), F(.006f), q.z - bend(X)), head = F(1.f) - smooth(F(.212f), F(.222f), X + sq(Y + F(.008f)) * F(4.2f));
        // Scales: rows that overlap toward the tail, each with its own tilt.
        F sx = X * F(44.f) + fbm2(X * F(20.f), Y * F(20.f), 5) * F(.5f), sy = high * F(4.6f) + F(20.f), row = vfloor(sy), fy = sy - row - F(.5f);
        F shift = sx + (row - F(2.f) * vfloor(row * F(.5f))) * F(.5f) + F(1.6f) * fy * fy, id = vfloor(shift), fx = shift - id;
        F tilt = hash2(_mm512_cvtps_epi32(id.v), _mm512_cvtps_epi32(row.v), 3), body01 = (F(1.f) - head) * F(fine);
        F edge = smooth(F(.80f), F(.98f), fx) * body01, lip = vexp(-sq((fx - F(.70f)) * F(8.f))) * body01;
        V3 m = norm(n + V3((fx - F(.5f)) * F(.24f) * body01, (tilt - F(.5f)) * F(.20f) * body01 + fy * F(.16f) * body01, F(0.f)));
        F fleck = fbm2(X * F(70.f), Y * F(90.f), 21);
        // Dark above, silver at the flank, pale below.
        V3 skin = mix(wide(hex(0xb9d3de)), wide(hex(0x5f93b8)), smooth(F(-.85f), F(-.1f), high));
        skin = mix(skin, wide(hex(0x14283c)), smooth(F(.12f), F(.86f), high + (fleck - F(.5f)) * F(.3f)));
        skin = mix(skin, wide(hex(0x6d97ad)), head * (F(1.f) - smooth(F(.2f), F(.8f), high)) * F(.8f));
        skin = skin * (F(.80f) + F(.42f) * fleck) * (F(1.f) - edge * F(.55f)) * (F(1.f) + (tilt - F(.4f)) * F(.20f) * body01);
        F seam = vexp(-sq((high - F(.12f) + X * F(.2f)) * F(26.f))) * (F(1.f) - head) * F(fine);
        skin = skin * (F(1.f) - seam * F(.45f));
        // Gill cover, cheek, mouth.
        F gill = vsqrt(sq((X - F(.128f)) * F(.86f)) + sq(Y + F(.012f))), gate = smooth(F(.13f), F(.17f), X + vabs(Y) * F(.3f));
        F slit = vexp(-sq((gill - F(.083f)) * F(260.f))) * gate, flap = vexp(-sq((gill - F(.076f)) * F(150.f))) * gate;
        F plate = vexp(-sq((gill - F(.056f)) * F(300.f))) * gate * (F(1.f) - smooth(F(.0f), F(.05f), Y));
        F my = F(-.020f) - X * F(.29f) - F(.0022f) * vsin(X * F(38.f)), run = F(1.f) - smooth(F(.140f), F(.158f), X), open = F(.0021f + p.gape * .016f) * (F(1.f) - X * F(6.f) * F(clamp01(p.gape * 2)));
        F mouth = (F(1.f) - smooth(F(.6f), F(1.5f), vabs(Y - my) / vmax(open, .0012f))) * run, lipLight = vexp(-sq((Y - my + F(.0075f)) * F(230.f))) * run;
        F upper = vexp(-sq((Y - my - F(.011f)) * F(170.f))) * run;
        skin = skin * (F(1.f) - slit * F(.75f)) * (F(1.f) - plate * F(.4f)) * (F(1.f) + flap * F(.35f) + lipLight * F(.55f) + upper * F(.2f));
        skin = mix(skin, V3(F(.012f), F(.012f), F(.02f)), mouth);
        F nostril = vexp(-(sq((X - F(.026f)) * F(210.f)) + sq((Y - F(.030f)) * F(320.f))));
        skin = skin * (F(1.f) - nostril * F(.8f));

        F up = m.y * F(cb * cn) + m.x * F(-sn), lamp = sat(dot(m, wide(key)) * F(.8f) + F(.2f)), face = sat(dot(m, wide(toward)));
        V3 bright = mix(wide(l.below), wide(l.above), up * F(.5f) + F(.5f)) + wide(l.keyColor) * lamp * F(.75f) + wide(l.sideColor) * sat(dot(m, wide(side)) * F(.75f) + F(.25f));
        V3 r = m * (F(2.f) * dot(m, wide(toward))) - wide(toward);
        F ry = dot(r, wide(local({0, 1, 0}))), rs = dot(r, wide(side)), rk = dot(r, wide(key));
        F silver = (F(1.f) - smooth(F(.35f), F(.95f), high)) * (F(.62f) + F(.30f) * tilt * body01 + F(.35f) * lip + head * F(.35f)) * (F(1.f) - mouth);
        V3 mirror = wide(l.above * 1.5f + l.keyColor * .35f) * vexp(-sq((ry - F(.45f)) * F(2.4f))) + wide(l.keyColor) * pw(sat(rk), 24) * F(1.6f) + wide(l.sideColor) * pw(sat(rs), 10) * F(1.4f);
        V3 out = skin * bright + mirror * silver;
        out += (wide(l.above) + wide(l.keyColor) * F(.25f)) * pw(F(1.f) - face, 3) * F(.8f) * sat(up + F(.6f));

        // Pearls: a dark cup, a bright bead, and its light on the skin around it.
        F bead(0.f), halo(0.f), cup(0.f);
        for (auto& e2 : PEARLS) {
          F px(e2[0]), dx2 = X - px;
          F dv = (high - F(e2[1])) * F(.072f), s2 = dx2 * dx2 + dv * dv * F(1.3f);
          bead = vmax(bead, F(1.f) - smooth(F(.0044f), F(.0074f), vsqrt(s2))); cup = vmax(cup, F(1.f) - smooth(F(.0085f), F(.0115f), vsqrt(s2)));
          halo += vexp(-s2 * F(1 / (.0165f * .0165f)));
        }
        out = out * (F(1.f) - cup * F(.65f)) + (wide(P3{1.9f, 1.62f, 1.2f}) * bead + wide(P3{.10f, .36f, .62f}) * halo) * F(l.pearls);
        // The echo comes back from the gas inside.
        F inner = vexp(-sq((X - F(.345f)) * F(12.f)) - sq((Y - F(.022f)) * F(30.f)));
        out += V3(F(.75f), F(1.5f), F(1.25f)) * (inner * F(p.ring * 1.6f)) + V3(F(.10f), F(.32f), F(.30f)) * F(p.ring * .55f);

        // The eye.
        constexpr float EX = .086f, EY = .026f, ER = .0425f;
        F qx = (X - F(EX)) * F(1 / ER), qy = (Y - F(EY)) * F(1 / ER), r2 = vsqrt(qx * qx + qy * qy), so(std::max(pk / ER, .02f));
        F ball = (F(1.f) - smooth(F(1.f) - so, F(1.f) + so, r2)) * near, socket = (F(1.f) - smooth(F(1.f), F(1.20f), r2)) * near;
        out = out * (F(1.f) - socket * F(.62f));
        F lx = qx - F(p.lookX * .16f), ly = qy - F(p.lookY * .16f), pr = vsqrt(lx * lx + ly * ly);
        F angle = vatan2(ly, lx), fiber = noise2(angle * F(9.f) + F(40.f), pr * F(3.f), 31) * F(.5f) + noise2(angle * F(23.f) + F(90.f), pr * F(5.f), 32) * F(.5f);
        F round = vsqrt(sat(F(1.f) - r2 * r2)), dome = F(.35f) + F(.65f) * sat(qy * F(.55f) + round * F(.6f) + F(.15f));
        V3 iris = mix(wide(hex(0x9db7c4)), wide(hex(0xe9d6a4)), fiber) * (F(.45f) + F(.9f) * fiber) * dome;
        iris = iris * (wide(l.above * 2.2f + l.keyColor * .55f + l.sideColor * .5f) + V3(.10f));
        V3 pupil = V3(F(.002f), F(.006f), F(.012f)) + V3(F(.006f), F(.07f), F(.10f)) * sat(-ly * F(.8f) + F(.1f)) * (F(1.f) - smooth(F(.2f), F(.78f), pr)) * F(1.6f);
        V3 eye = mix(pupil, iris, smooth(F(.70f), F(.70f) + so * F(1.5f) + F(.03f), pr));
        eye = eye * (F(1.f) - smooth(F(.80f), F(1.f), r2) * F(.65f));
        auto spot = [&](float cx, float cy, float rad) { return F(1.f) - smooth(F(rad * .72f), F(rad * 1.2f), vsqrt(sq(qx - F(cx)) + sq((qy - F(cy)) * F(1.15f)))); };
        eye += V3(F(1.7f), F(1.95f), F(2.1f)) * (spot(-.30f, .36f, .17f) * F(1 - p.amber * .75f)) + V3(F(.22f), F(.42f), F(.55f)) * spot(.30f, -.40f, .10f);
        eye += V3(F(3.4f), F(1.35f), F(.22f)) * (spot(-.20f, .40f, .22f) * F(p.amber)) + V3(F(.55f), F(.19f), F(.03f)) * (vexp(-(sq(qx + F(.2f)) + sq(qy - F(.4f))) * F(5.f)) * F(p.amber));
        eye += wide(l.above) * pw(F(1.f) - round, 3) * F(.5f);
        if (p.lid > 0) {
          F arch = vsqrt(sat(F(1.f) - qx * qx * F(.8f))), topLid = F(lerp(1.25f, -.10f, p.lid)) * arch, lowLid = F(lerp(-1.25f, -.12f, p.lid)) * arch;
          F shut = vmax(smooth(-so, so, qy - topLid), smooth(-so, so, lowLid - qy)), line = vexp(-sq((qy - topLid) * F(9.f)));
          V3 cloth = (mix(wide(hex(0x7fa6bb)), wide(hex(0x2f5069)), sat(qy * F(.6f) + F(.4f))) * (F(.55f) + F(.6f) * round) * (F(1.f) - line * F(.6f))) * (bright + wide(l.sideColor) * F(.4f));
          eye = mix(eye, cloth, shut);
        }
        out = mix(out, eye, ball);
        c = c * (F(1.f) - cover) + out * cover; a = a + (F(1.f) - a) * cover;

        // The near breast fin, fanned over the flank.
        F bx = X - F(.232f), by = Y + F(.030f), flap2(std::sin(p.beat * .5f + 1) * .35f - .35f), cf = vcos(flap2), sf = vsin(flap2);
        F fu = (bx * cf - by * sf) * F(1 / .125f), fv = (bx * sf + by * cf) * F(1 / .125f), spread = fv / (F(.10f) + F(.34f) * vmax(fu, 0.f)) * F(.5f) + F(.5f);
        V3 over = c; F keep = a;
        web(spread, fu, 7, F(1.f), over, keep, .9f, soft);
        V3 tinted = c * F(.72f) + (over - c * F(.72f)) * wide(l.above * 1.6f + l.keyColor * .5f + l.sideColor * .4f + P3{.05f, .06f, .07f});
        F m2 = near * cover * smooth(F(0.f), F(.03f), fu) * (F(1.f) - smooth(F(.95f), F(1.02f), fu)) * smooth(F(-.02f), F(.06f), spread) * smooth(F(-.02f), F(.06f), F(1.f) - spread);
        c = mix(c, tinted, m2 * F(.85f));
      }
      al = sat(a);
      col = c * (F(1.f) / vmax(al, 1e-3f));
    });
    if (l.pearls > .3f && L > 380) for (auto& e : PEARLS) if (e[1] < -.4f) {
      float u = e[0] * KNOT; int i = std::min(int(u), 14); float half = (lerp(BACK[i], BACK[i + 1], u - i) + lerp(BELLY[i], BELLY[i + 1], u - i)) / 2;
      P2 q = screen(e[0], e[1] * half, .02f);
      b.light(q.x, q.y, L * .020f, {.10f, .30f, .50f}, .16f * l.pearls);
    }
  }
};

/** One picture at several sizes, the largest first; its own units run from 0 to 1.2 across and 0 to `tall` down, its middle at the animal's. */
struct Stamp {
  std::vector<Sheet> size;
  float cx, cy;
  Stamp(float wide, float tall, float px, float x, float y, const std::function<void(Sheet&)>& paint) : cx(x), cy(y) {
    size.emplace_back(wide, tall, px); paint(size[0]);
    while (size.back().S > 24) size.push_back(size.back().half());
  }
  /** Lays the picture down `length` long; `air` is what `far` of its color has turned into, `soft` blurs it, `glow` adds light of its own. */
  void put(const Brush& b, float x, float y, float length, float nose, bool right, P3 tint, P3 air, float far, float alpha, float soft = 0, float squash = 1) const {
    float reach = length * .72f;
    if (alpha <= .004f || !b.sees(x - reach, y - reach, x + reach, y + reach)) return;
    float px = length * b.s.S / std::exp2(soft); size_t n = 0;
    while (n + 1 < size.size() && size[n + 1].S > px * .8f) ++n;
    const Sheet& s = size[n];
    float c = std::cos(nose), sn = std::sin(nose), wide = s.w / s.S, tall = s.h / s.S;
    float ex = (std::abs(c) * wide * .56f + std::abs(sn) * tall * .56f) * length, ey = (std::abs(sn) * wide * .56f + std::abs(c) * tall * .56f) * length;
    b.fill(x - ex, y - ey, x + ex, y + ey, [&](F X, F Y, V3& col, F& a) {
      F dx = (X - F(x)) * F(1 / length), dy = (F(y) - Y) * F(1 / length);
      if (right) dx = -dx;
      F u = (dx * F(c) - dy * F(sn)) * F(1 / squash) + F(cx), v = F(cy) - (dx * F(sn) + dy * F(c));
      sample(s, u, v, col, a);
      F inv = F(1.f) / vmax(a, 1e-3f);
      col = mix(col * inv * wide_(tint), wide_(air), F(far)); a = a * F(alpha);
    });
  }
  static V3 wide_(P3 c) { return {F(c.x), F(c.y), F(c.z)}; }
};

constexpr int TURNS = 9, BEATS = 8;
/** How far the crowd turns to either side, and the step between two of its pictures. */
constexpr float TURN = .6f, STEP = 2 * TURN / (TURNS - 1);
/** The crowd's fish: nine turns by eight beats. */
struct School {
  std::vector<Stamp> cut;
  explicit School(float px) {
    cut.reserve(TURNS * BEATS);
    for (int i = 0; i < TURNS * BEATS; ++i) {
      Lamp l; l.above = {.16f, .32f, .44f}; l.below = {.03f, .07f, .11f}; l.pearls = 1.5f;
      cut.emplace_back(1.2f, .6f, px, .48f, .30f, [&](Sheet& s) {
        Pose p{.48f, .30f, 1.f}; p.turn = i / BEATS * STEP - TURN; p.beat = (i % BEATS) * 6.2831853f / BEATS; p.bank = .08f; p.swing = 1.3f;
        Fish f(p, l);
        bands(s, [&](const Brush& b) { f.draw(b); }, 8);
      });
    }
  }
  /** One fish, as in `Stamp::put`. The picture nearest to its turn is drawn to the length of the turn itself, so no step shows. */
  void put(const Brush& b, float turn, float beat, float x, float y, float length, float nose, bool right, P3 tint, P3 air, float far, float alpha, float soft = 0) const {
    turn = std::clamp(turn, -TURN, TURN);
    int t = int(std::lround((turn + TURN) / STEP)), n = int(std::floor(beat / 6.2831853f * BEATS)) % BEATS;
    cut[size_t(t * BEATS + (n + BEATS) % BEATS)].put(b, x, y, length, nose, right, tint, air, far, alpha, soft, std::cos(turn) / std::cos(t * STEP - TURN));
  }
};
