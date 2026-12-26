/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** One grain of dust: a rough stone cut by flat faces, dull brown until the phosphorus in it lights up. */
#pragma once
#include "paint.h"

/** A turn about the vertical and then the level axis. */
struct Turn {
  float cy, sy, cx, sx;
  Turn(float a, float b) : cy(std::cos(a)), sy(std::sin(a)), cx(std::cos(b)), sx(std::sin(b)) {}
  P3 operator()(P3 p) const { P3 q{p.x * cy + p.z * sy, p.y, p.z * cy - p.x * sy}; return {q.x, q.y * cx - q.z * sx, q.z * cx + q.y * sx}; }
};

/**
 * A grain at (`cx`, `cy`), `r` in radius. `soft` blurs its rim, `lamp` 0 to 1 is the light inside, and `sprout` 0 to 1
 * the shadow of a seedling that stands up in that light.
 *
 * The stone is where thirty half spaces meet, so each ray's way in and out is a maximum and a minimum over the planes.
 */
inline void grain(const Brush& b, float cx, float cy, float r, Turn turn, int seed, float soft, float lamp, float sprout, float alpha, float dim = 0) {
  constexpr int N = 30;
  P3 n[N]; float d[N];
  for (int i = 0; i < N; ++i) {
    float z = 1 - 2 * (i + .5f) / N, a = i * 2.39996f + rnd(i, seed) * .9f, q = std::sqrt(1 - z * z);
    P3 p{q * std::cos(a) * 1.12f, z * .92f, q * std::sin(a)};
    float l = 1 / std::sqrt(p.x * p.x + p.y * p.y + p.z * p.z);
    n[i] = turn(p * l); d[i] = .8f + .17f * rnd(i, seed + 1);
  }
  static const Pal dirt(0x24121c, 0x4d2c2a, 0x7d5038, 0xa9764a, 0xd9ab70), lit(0x5a2414, 0xa84a18, 0xe8871f, 0xffc04a, 0xfff0b0);
  const float m = r * 1.25f + soft * r;
  b.fill(cx - m, cy - m, cx + m, cy + m, [&](F x, F y, V3& c, F& a) {
    F px = (x - F(cx)) * F(1 / r), py = (y - F(cy)) * F(1 / r);
    F bump = (fbm2(px * F(3.f) + F(float(seed % 17)), py * F(3.f), 100) - F(.5f)) * F(.05f);
    px += bump; py += bump * F(.7f);
    F near(9.f), second(9.f), far(-9.f), id(0.f), nx(0.f), ny(0.f), nz(1.f);
    for (int i = 0; i < N; ++i) {
      if (std::abs(n[i].z) < .02f) continue;
      F z = (F(d[i]) - px * F(n[i].x) - py * F(n[i].y)) * F(1 / n[i].z);
      if (n[i].z > 0) {
        M first = z < near;
        second = sel(first, near, vmin(second, z));
        near = vmin(near, z);
        id = sel(first, F(float(i)), id); nx = sel(first, F(n[i].x), nx); ny = sel(first, F(n[i].y), ny); nz = sel(first, F(n[i].z), nz);
      } else far = vmax(far, z);
    }
    F deep = near - far, edge = (second - near) * nz;
    F key = vmax(nx * F(-.55f) + ny * F(-.62f) + nz * F(.55f), 0.f), back = vmax(nx * F(.8f) + ny * F(.5f), 0.f);
    // Each face has its own brush direction.
    F ca = vcos(id * F(2.1f)), sa = vsin(id * F(2.1f));
    F marks = bristle((px * ca + py * sa) * F(330.f), (py * ca - px * sa) * F(330.f), 101) * F(.34f);
    F pits = smooth(F(.62f), F(.75f), fbm2(px * F(9.f) + id, py * F(9.f), 103));
    F tone = F(.1f) + key * F(.72f) + marks - pits * F(.16f) + (F(1.f) - smooth(F(0.f), F(.035f), edge)) * F(.16f) - F(dim);
    c = ramp(dirt, tone, .3f) + wide(hex(0x8a4a6a)) * (back * back * F(.35f));
    if (lamp > 0) {
      // The lamp seen through each face lies a little to the side, as it does in cut glass.
      F lx = px + nx * F(.17f), ly = py + ny * F(.17f) + F(.02f);
      F q = lx * lx + ly * ly, flick = noise2(id * F(1.7f), F(3.f), 105);
      F in = vexp(q * F(-2.1f)) * (F(.75f) + flick * F(.4f)) + vexp(q * F(-14.f)) * F(.3f);
      V3 fire = ramp(lit, in * F(1.05f) + marks * F(.55f) - pits * F(.1f), .34f) * (F(.55f) + in * F(1.0f));
      fire = fire * (F(1.f) - (F(1.f) - smooth(F(0.f), F(.02f), edge)) * F(.25f));
      if (sprout > 0) {
        // A stem that bends out of the dark ground, and two seed leaves that open last.
        float top = lerp(.62f, -.24f, sprout), open = ease(.45f, 1, sprout);
        F sy = py - F(top), bend = vsin((py - F(.62f)) * F(2.6f)) * F(.10f) * F(sprout);
        F stem = vabs(px - bend) - (F(.024f) + smooth(F(top), F(.62f), py) * F(.022f));
        stem = sel(py < F(top + .02f), F(9.f), stem);
        float tipx = std::sin((top - .62f) * 2.6f) * .10f * sprout;
        F leaf(9.f), vein(9.f);
        for (int s = -1; s <= 1; s += 2) {
          float ang = lerp(1.45f, .42f, open), size = lerp(.10f, s < 0 ? .46f : .40f, open);
          F qx = (px - F(tipx)) * F(float(s)), qy = F(0.f) - sy + F(.03f);
          F u = (qx * F(std::cos(ang)) + qy * F(std::sin(ang))) * F(1 / size), v = (qy * F(std::cos(ang)) - qx * F(std::sin(ang))) * F(1 / size) + u * (F(1.f) - u) * F(-.42f);
          F w = vsqrt(sat(u * F(1.5f))) * vsqrt(sat((F(1.f) - u) * F(1.35f))) * F(.33f);
          F l = sel((u > F(0.f)) & (u < F(1.f)), (vabs(v) - w) * F(size), F(9.f));
          leaf = vmin(leaf, l); vein = vmin(vein, sel(u > F(.05f), vabs(v) * F(size) + smooth(F(.6f), F(1.f), u) * F(.1f), F(9.f)));
        }
        F ground = F(.60f) - py + (noise2(px * F(9.f), F(2.f), 106) - F(.5f)) * F(.05f) + px * px * F(.18f);
        F body = vmin(vmin(stem, leaf), ground - F(0.f)), px1(1.4f * b.k / r);
        body = sel(ground < F(0.f), F(-1.f), body);
        F mask = F(1.f) - smooth(F(0.f) - px1, F(.006f) + px1, body), halo = vexp(vmax(body, 0.f) * F(-9.f));
        V3 shadow = mix(wide(hex(0x1d2a12)), wide(hex(0x3c1a10)), smooth(F(.3f), F(.62f), py)) * F(.8f);
        shadow = mix(shadow, wide(hex(0xd98a1e)), (F(1.f) - smooth(F(.004f), F(.012f), vein)) * sel(leaf < F(0.f), F(.7f), F(0.f)));
        fire = mix(fire * (F(1.f) - halo * F(.16f)), shadow, mask * F(.96f));
      }
      F on = F(lamp) * (F(1.f) - smooth(F(.75f), F(1.25f), q)) ;
      c = mix(c, fire, on);
    }
    float s = std::max(soft, 1.5f * b.k / r);
    a = smooth(F(0.f), F(s * 2.2f), deep) * F(alpha);
  });
}

/** The air among the dust: plum dark, a low orange light from the upper left, and grains out of focus. */
inline void dustAir(const Brush& b, float t, float lamp) {
  b.all([&](F x, F y, V3& c, F& a) {
    F d = vsqrt(sq(x - F(140.f)) + sq(y - F(300.f))) * F(1 / 1700.f);
    F tone = F(.62f) - d * F(.62f) + (fbm2(x * F(.0022f) - F(t * .1f), y * F(.0022f), 110) - F(.5f)) * F(.5f) + bristle(x * F(.8f) + y * F(.6f), y * F(.8f) - x * F(.6f), 112) * F(.22f);
    static const Pal air(0x1a0c20, 0x381634, 0x6a2a3e, 0xa84a3a, 0xe88a44);
    c = ramp(air, tone, .45f) * F(1 - .45f * lamp);
    a = F(1.f);
  });
}
