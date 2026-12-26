/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * Set A: the two sides of the nose from the front, as flesh with two tunnels in it.
 *
 * The flesh fills z < 0 and the tunnels run back along -z, bending a little upward, to a glow at their end: the air
 * comes from the camera's side. On the outer wall of each tunnel, just inside, sits a cushion whose swelling is one number.
 * A plane at depth `cut` slices the front away; what it cuts is painted as a section, layered like a shell. At the start it
 * runs in front of the cushions, which are whole behind it; deeper, a cut cushion shows its sponge.
 */
#pragma once
#include "simd.h"

struct Spot { float x, y, z, r, g, b, size; };

/** What the film moves in set A. */
struct Nose {
  float swellL = .1f, swellR = 1, cut = .1f, t = 0;
  float dayX = 0, dayY = -9, moonX = 0, moonY = -9;   // the lights that pass behind the wall between the tunnels
  float day = .5f, deep = 1;                           // warmth of the light behind, and how strong it is
  float blood = .5f;                                   // how full the sponge looks
  std::vector<Spot> spots;
};

constexpr float TUNX = .53f, TUNA = .40f, TUNB = .80f, CUSHZ = .66f;

/** Center of a tunnel at depth s, for the right side. */
inline F tunX(F s) { return F(TUNX) - F(.045f) * s; }
inline F tunY(F s) { return F(.045f) * s * s; }

/** `ell` with a size of its own for every lane. */
inline F ell2(F x, F y, F z, F a, F b, F c) {
  F ux = x / a, uy = y / b, uz = z / c, k0 = vsqrt(ux * ux + uy * uy + uz * uz), k1 = vsqrt(sq(ux / a) + sq(uy / b) + sq(uz / c));
  return k0 * (k0 - F(1.f)) / vmax(k1, 1e-4f);
}

/** Below zero in the air of a tunnel; `side` 1 is the one on the point's own side, -1 the other. */
inline F tunnel(F ax, F y, F s, float side, F& qx, F& qy) {
  qx = F(side) * ax - tunX(s); qy = y - tunY(s);
  qx = qx + qy * F(.10f) + F(.05f) * sq(qy);          // each tunnel leans toward the other at its top
  F narrow = F(1.f) / (F(1.f) - F(.055f) * vmin(s, 5.f));
  F ux = qx * narrow * F(1 / TUNA), uy = qy * narrow * F(1 / TUNB);
  F k0 = vsqrt(ux * ux + uy * uy), k1 = vsqrt(sq(ux * F(1 / TUNA)) + sq(uy * F(1 / TUNB)));
  return k0 * (k0 - F(1.f)) / vmax(k1, 1e-3f);
}

struct Flesh { F d, wall, cush, rim; };
inline Flesh fleshMap(const Nose& n, V3 p) {
  F s = vmax(-p.z, 0.f), ax = vsqrt(p.x * p.x + F(.0002f));
  F swell = sel(p.x > F(0.f), F(n.swellR), F(n.swellL));
  F qx, qy, tun = tunnel(ax, p.y, s, 1.f, qx, qy);
  F wall = -tun + F(.016f) * vsin(s * F(9.f) + qy * F(5.f)) * smooth(.2f, .8f, s);
  // the cushion: one large in front, a smaller one behind it that follows
  F R = F(.09f) + F(.60f) * swell;
  F cz = p.z + F(CUSHZ), cy = qy + F(.03f), cx = qx - F(.45f);
  F cu = ell2(cx, cy, cz, R, F(.24f) + F(.47f) * swell, F(.36f) + F(.12f) * swell);
  F R2 = F(.10f) + F(.40f) * swell;
  F cu2 = ell2(qx - F(.40f), qy - F(.22f), p.z + F(1.55f), R2, R2 * F(1.1f), F(.45f));
  F cush = vmin(cu, cu2);
  F inner = smin(wall, cush, .06f);
  // the outline of the whole nose, a little wider below
  F wide = F(1.20f) - F(.27f) * p.y + F(.10f) * sq(p.y);
  F rim = (vsqrt(sq(p.x / wide) + sq((p.y + F(.04f)) * F(1 / 1.40f))) - F(1.f)) * F(1.12f);
  return {smax(vmax(inner, p.z + F(n.cut)), rim, .05f), wall, cu, rim};
}

/** Color and distance along each ray for set A. */
inline void shadeNose(const Nose& n, V3 o, V3 d, F sx, F sy, F px, V3& color, F& far) {
  F t = vmax((F(.30f) - o.z) / vmin(d.z, -.05f), .02f);
  t = sel(o.z > F(.30f), t, .02f);
  M alive = 0xffff, got = 0, within = 0;               // `within` is a ray that has gone into the flesh's outline, so into a tunnel
  for (int i = 0; i < 150 && alive; ++i) {
    Flesh f = fleshMap(n, o + d * t);
    M close = (f.d < px * t * F(.5f)) & alive;
    within |= alive & (f.rim < F(-.08f)) & (o.z + d.z * t < F(-n.cut));
    got |= close; alive &= ~close;
    t = sel(alive, t + f.d * F(.80f), t);
    alive &= (o.z + d.z * t) > F(-6.f);
  }
  got |= alive;                                        // a ray that grazes the wall all the way is on the wall
  V3 p = o + d * t;
  got |= within;                                       // and one that runs out at the back of a tunnel is in the glow, wherever the bend has taken it
  far = sel(got, t, 50.f);
  Flesh f = fleshMap(n, p);
  F e0 = vmax(px * t * F(.8f), .0015f);
  V3 nn{0.f, 0.f, 0.f};
  const float k[4][3] = {{1, -1, -1}, {-1, -1, 1}, {-1, 1, -1}, {1, 1, 1}};
  for (auto& c : k) { V3 v{c[0], c[1], c[2]}; nn += v * fleshMap(n, p + v * e0).d; }
  nn = norm(nn);
  F s = -p.z;
  M onCut = (vabs(p.z + F(n.cut)) < px * t * F(.7f) + F(.002f)) & (nn.z > F(.93f)) & (n.cut > 0 ? M(0xffff) : M(0));
  // a wet, uneven surface
  V3 q{p.x * F(9.f), p.y * F(9.f), p.z * F(6.f)};
  F f0 = fbm(q), fx = fbm(q + V3{.35f, 0.f, 0.f}), fy = fbm(q + V3{0.f, .35f, 0.f}), fz = fbm(q + V3{0.f, 0.f, .35f});
  F rough = sel(onCut, F(.10f), F(.36f));
  V3 bump = norm(nn - V3{fx - f0, fy - f0, fz - f0} * rough);
  V3 v = d * F(-1.f);
  F ao(0.f), w(1.f);
  for (int i = 1; i <= 4; ++i) { float l = .03f * i * i + .02f; ao += (F(l) - fleshMap(n, p + nn * F(l)).d) * w * F(2.2f); w *= F(.62f); }
  ao = vexp(-vmax(ao, 0.f) * F(1.1f));
  // light: from the far end of the tunnels, from above in front, and a weak rose one from below
  V3 toBack = norm(V3{sel(p.x > F(0.f), F(1.f), F(-1.f)) * tunX(s + F(1.6f)) - p.x, tunY(s + F(1.6f)) - p.y, F(-1.5f)});
  V3 backC = mix(V3{.92f, .13f, .24f}, V3{1.38f, .32f, .15f}, F(n.day)) * F(n.deep);
  V3 key = norm(V3{-.55f, .85f, .36f}), low = norm(V3{.6f, -.7f, .5f});
  F sh(1.f), st(.04f);
  for (int i = 0; i < 8; ++i) { F m = fleshMap(n, p + nn * F(.015f) + key * st).d; sh = vmin(sh, sat(F(.5f) + F(4.f) * m / st)); st += clampf(m, .03f, .2f); }
  sh = sh * sh * (F(3.f) - F(2.f) * sh);
  F thin = sat(F(.5f) + fleshMap(n, p + toBack * F(.13f)).d * F(3.8f));
  F nv = sat(dot(bump, v)), fres = pw(F(1.f) - nv, 4);
  F isCush = smooth(.03f, -.0f, f.cush) * smooth(1.0f, .7f, vabs(s - F(CUSHZ)));
  V3 alb = mix(V3{.60f, .110f, .125f}, V3{.84f, .27f, .225f}, f0);
  F out = smooth(.25f, 1.5f, -f.wall);
  alb = mix(alb, V3{.20f, .025f, .065f}, out * F(.92f));
  alb = mix(alb, mix(V3{.88f, .27f, .30f}, V3{.95f, .42f, .40f}, f0), isCush);
  F vein = smooth(.035f, .0f, vabs(fbm(p * F(4.5f) + V3{7.f, 3.f, 1.f}) - F(.5f)));
  alb = mix(alb, V3{.52f, .055f, .10f}, vein * F(.13f) * isCush);
  F inside = smooth(.05f, .9f, s);
  F kd = sat((dot(bump, key) + F(.25f)) * F(.8f));
  V3 keyC{1.35f, .74f, .60f};
  V3 c = alb * V3{kd, kd * kd * F(.6f) + kd * F(.4f), kd * kd * F(.6f) + kd * F(.4f)} * keyC * (sh * F(.84f) + F(.16f)) * (F(1.f) - inside * F(.65f));
  c += alb * V3{.30f, .075f, .15f} * ao * (F(1.f) + F(.5f) * sat(dot(bump, low)));
  F bl = sat(dot(bump, toBack) * F(.85f) + F(.25f));
  c += alb * backC * (bl * vsqrt(ao) * smooth(-.2f, .8f, s) * (F(.50f) + F(.22f) * vmin(s, 4.f)));
  c += V3{1.6f, .24f, .13f} * (pw(thin, 3) * F(.50f * n.deep) * (F(.3f) + F(.7f) * ao));
  c += backC * (fres * F(.38f) * smooth(-.1f, .5f, s) * ao);
  // wet highlights
  V3 h1 = norm(key + v), h2 = norm(toBack + v), h3 = norm(low + v);
  F wet = pw(sat(dot(bump, h1)), 48) * F(.34f) + pw(sat(dot(bump, h1)), 320) * F(1.0f);
  c += V3{1.f, .88f, .80f} * (wet * (sh * F(.85f) + F(.15f)) * (F(1.f) - inside * F(.4f)));
  c += backC * (pw(sat(dot(bump, h2)), 40) * F(.34f) * ao * smooth(.0f, .6f, s));
  c += V3{.9f, .34f, .42f} * (pw(sat(dot(bump, h3)), 90) * F(.35f) * ao);
  // the glow at the end of the tunnel: a haze around the ray that looks down its middle, over the walls and the end alike, so
  // that the bend has no outline against it
  V3 deep = o + d * ((F(-2.6f) - o.z) / vmin(d.z, -.05f));
  F hx = deep.x - sel(deep.x > F(0.f), F(1.f), F(-1.f)) * tunX(F(2.6f)), hy = deep.y - tunY(F(2.6f));
  F haze = vexp((sq(hx * F(1 / .40f)) + sq(hy * F(1 / .74f))) * F(-.85f));
  V3 glow = backC * (F(.48f) + F(.92f) * haze);
  c = mix(c, glow, vmax(smooth(1.5f, 3.8f, s), haze * smooth(.75f, 2.3f, s) * F(.90f)));
  // the section
  if (onCut) {
    F e = f.wall;                                      // how far into the flesh, negative there
    F ux, uy, ax = vabs(p.x);                          // bands around both tunnels at once, without a crease between them
    F depth = vmax(smin(tunnel(ax, p.y, s, 1.f, ux, uy), tunnel(ax, p.y, s, -1.f, ux, uy), .45f), 0.f);
    F grain = mix(noise(V3{p.x * F(5.f), p.y * F(5.f), F(4.f)}), fbm(V3{p.x * F(18.f), p.y * F(18.f), F(4.f)}), .35f);
    F lay = vsqrt(depth + F(.01f)) * F(7.2f) + (grain - F(.5f)) * F(.20f) + F(.16f) * vsin(p.y * F(4.f) + p.x * F(3.f));
    F band = fract(lay), id = vfloor(lay);
    F tone_ = hash3(_mm512_cvtps_epi32(id.v), _mm512_set1_epi32(2), _mm512_set1_epi32(5));
    V3 layer = mix(V3{.50f, .070f, .110f}, V3{.88f, .27f, .21f}, tone_);
    layer = mix(layer, V3{1.f, .52f, .38f}, vexp(band * F(-9.f)) * F(.60f));
    layer = mix(layer, V3{.16f, .018f, .055f}, smooth(.10f, .85f, depth) * F(.90f));
    V3 cc = layer * (F(.62f) + F(.5f) * grain);
    // sponge inside the cushion
    F full(n.blood);
    F sw = sel(p.x > F(0.f), F(n.swellR), F(n.swellL));
    F scale = F(11.5f) - F(4.0f) * sw;
    Cells ce = cells(p.x * scale + (grain - F(.5f)) * F(.6f), p.y * scale);
    F cav = smooth(.09f, .22f, ce.wall);
    V3 blood = mix(V3{.20f, .008f, .030f}, V3{.70f, .030f, .040f}, sat(ce.id * F(.45f) + F(.55f) * full + F(.18f) * vsin(ce.id * F(40.f) + F(n.t * 3.2f))));
    V3 sponge = mix(mix(V3{.90f, .27f, .28f}, V3{.97f, .42f, .37f}, grain), blood, cav);
    sponge += V3{1.f, .55f, .45f} * (vexp(-sq((ce.wall - F(.24f)) * F(16.f))) * F(.18f));
    F body = smooth(-.035f, -.055f, f.cush), skinB = smooth(.004f, -.004f, f.cush);
    F reach = smooth(-.13f, -.24f, f.rim);
    cc = mix(cc, V3{.95f, .36f, .32f}, skinB * reach);
    cc = mix(cc, sponge, body * reach);
    // the skin outside: a pale layer and a lit edge
    cc = mix(cc, V3{.92f, .36f, .26f} * (F(.8f) + F(.3f) * grain), smooth(-.115f, -.085f, f.rim));
    cc = mix(cc, V3{.62f, .13f, .12f}, vexp(-sq((f.rim + F(.10f)) * F(90.f))) * F(.7f));
    cc += V3{1.9f, .55f, .30f} * (smooth(-.075f, .0f, f.rim) * F(.75f));
    // a bright wet line where the section meets the air
    F rimD = vmin(vabs(smin(f.wall, f.cush, .06f)), 1.f);
    F lineB = smooth(.030f, .012f, rimD);
    cc = mix(cc, V3{1.25f, .55f, .42f}, lineB * F(.85f));
    F l = F(.72f) + F(.42f) * dot(bump, key);
    cc = cc * V3{.98f, .80f, .78f} * l;
    cc += V3{1.5f, .26f, .13f} * (vexp(vabs(e) * F(-7.f)) * F(.20f * n.deep) * (F(1.f) - skinB));
    cc += V3{1.f, .85f, .78f} * (pw(sat(dot(bump, h1)), 60) * F(.20f));
    c = sel(onCut, cc, c);
  }
  // sun and moon behind the flesh: brighter where it is thin
  F through = vexp(-sq(p.x * F(1.9f))) * smooth(1.2f, .2f, s);
  if (n.dayY > -5) {
    F r = vsqrt(sq(p.x - F(n.dayX)) + sq(p.y - F(n.dayY)));
    F a = vatan2(p.y - F(n.dayY), p.x - F(n.dayX));
    F ray = F(.5f) + F(.5f) * vsin(a * F(12.f) + F(n.t * 1.5f));
    c += (V3{3.0f, 1.25f, .30f} * (smooth(.165f, .135f, r) * F(1.25f)) + V3{2.2f, .55f, .13f} * (vexp(-r * F(4.2f)) * F(.55f) + ray * smooth(.18f, .20f, r) * smooth(.34f, .20f, r) * F(.8f))) * through;
  }
  if (n.moonY > -5) {
    F r = vsqrt(sq(p.x - F(n.moonX)) + sq(p.y - F(n.moonY)));
    F r2 = vsqrt(sq(p.x - F(n.moonX + .075f)) + sq(p.y - F(n.moonY + .035f)));
    c += (V3{1.7f, 1.25f, 1.35f} * (smooth(.165f, .145f, r) * smooth(.125f, .15f, r2) * F(1.3f)) + V3{.75f, .33f, .62f} * (vexp(-r * F(4.6f)) * F(.6f))) * through;
  }
  for (auto& sp : n.spots) {
    F r2 = sq(p.x - F(sp.x)) + sq(p.y - F(sp.y)) + sq(p.z - F(sp.z));
    F g = vexp(r2 * F(-1.f / (sp.size * sp.size))) + F(.35f) * vexp(r2 * F(-.16f / (sp.size * sp.size)));
    F cover = sat(g * vmax(vmax(F(sp.r), F(sp.g)), F(sp.b)));       // the scent's light takes the place of the red, or green would turn yellow
    c = c * (F(1.f) - F(.80f) * cover) + V3{sp.r, sp.g, sp.b} * (g * (F(.40f) + F(.6f) * f0));
  }
  // behind it all, a dark room with the light that comes around the edge
  if (got != 0xffff) {
    V3 far_ = o + d * ((F(-1.f) - o.z) / vmin(d.z, -.05f));
    F r = vsqrt(sq(far_.x * F(.92f)) + sq(far_.y * F(.76f)));
    V3 bg = mix(V3{.055f, .010f, .038f}, V3{.115f, .022f, .052f}, smooth(-1.7f, 1.7f, sy + sx * F(.3f)));
    bg += backC * (vexp(-vmax(r - F(1.0f), 0.f) * F(2.9f)) * F(.42f));
    for (int i = 0; i < 9; ++i) {
      float a = i * 2.4f + n.t * .05f, big = .16f + .10f * std::sin(i * 5.1f);
      F b = vsqrt(sq(sx - F(.95f * std::sin(a) + .1f * std::sin(n.t * .3f + i))) + sq(sy - F(1.55f * std::cos(a * 1.3f)))) - F(big);
      bg += V3{.20f, .038f, .045f} * (smooth(.03f, -.03f, b) * F(.35f + .25f * std::sin(i * 1.9f)));
    }
    c = sel(got, c, bg);
  }
  color = c;
}
