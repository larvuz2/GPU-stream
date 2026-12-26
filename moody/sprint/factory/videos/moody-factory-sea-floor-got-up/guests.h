/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The fish's neighbors: a glassy squid, a moon jelly, and the hunter that is only a shadow. */
#pragma once
#include "fish.h"

/** A squid one length long that swims with the point of its mantle ahead; `beat` pumps it, `ring` is the echo in it. */
inline void squid(const Brush& b, float x, float y, float L, float nose, bool right, float beat, const Lamp& l, float ring = 0) {
  const float c = std::cos(nose), sn = std::sin(nose), pk = b.k / L, pump = .5f + .5f * std::sin(beat);
  // Arms and the two long tentacles, bundled by the jet and loose between two of them.
  std::vector<std::vector<P2>> arms;
  for (int i = 0; i < 10; ++i) {
    bool longer = i >= 8;
    float side = longer ? (i == 8 ? -.30f : .32f) : (i - 3.5f) / 3.5f, size = longer ? .44f : .22f + .07f * rnd(i, 3), wide = lerp(.115f, .045f, pump) * (longer ? .55f : 1);
    std::vector<P2> p;
    for (int j = 0; j <= 9; ++j) {
      float u = j / 9.f, curl = std::sin(beat * .5f - u * 3.6f + i * 1.3f) * .022f * u + (longer ? 0 : side * .035f * std::pow(u, 5.f));
      p.push_back({.555f + size * u, side * .032f + side * wide * std::sin(u * 1.5f) + curl - .015f * u * u});
    }
    arms.push_back(p);
  }
  const P3 rose = hex(0xd9808f), deep = hex(0x7a2f4c), glass = hex(0x9fc4dc);
  float reach = L * .62f;
  b.fill(x - reach, y - reach, x + reach, y + reach, [&](F X, F Y, V3& col, F& al) {
    F dx = (X - F(x)) * F(1 / L), dy = (F(y) - Y) * F(1 / L);
    if (right) dx = -dx;
    F u = dx * F(c) - dy * F(sn) + F(.45f), v = dx * F(sn) + dy * F(c);
    if (!M((vabs(v) < F(.26f)) & (u > F(-.03f)) & (u < F(1.05f)))) return;
    V3 o(0.f); F a(0.f); const F soft(std::max(pk, .0012f));
    V3 lightUp = wide(l.above * 1.8f + l.keyColor * .55f), lightLow = wide(l.below * 2.f + l.keyColor * .12f);
    auto over = [&](V3 q, F k) { o = o * (F(1.f) - k) + q * k; a = a + (F(1.f) - a) * k; };
    if (M(u > F(.5f))) for (int i : {8, 9, 0, 7, 1, 6, 2, 5, 3, 4}) {
      F s, d = strand(arms[i], u, v, i >= 8 ? .0075f : .0165f, i >= 8 ? .0042f : .0022f, &s);
      if (i >= 8) d = vmin(d, strand({arms[i][8], arms[i][9]}, u, v, .010f, .004f));
      F w = mix(F(.016f), F(.003f), s), z = vsqrt(sat(F(1.f) - sq(F(1.f) + d / w)));
      F band = F(.72f) + F(.28f) * vsin(s * F(60.f) + F(i * 1.f)), sucker = vexp(-sq((fract(s * F(17.f)) - F(.5f)) * F(5.f))) * smooth(F(.2f), F(.8f), z);
      V3 q = mix(wide(deep), wide(rose), z * F(.8f) + F(.1f)) * band * mix(lightLow, lightUp, z * F(.6f) + F(.4f)) * F(1.5f) + wide(glass) * lightUp * (F(1.f) - z) * F(.45f) + lightUp * sucker * F(.18f);
      over(q, inside(d, std::max(pk, .0012f)) * F(.86f));
    }
    // Two fins like wings at the point.
    for (float side : {-1.f, 1.f}) {
      F fu = (u - F(.115f)) * F(1 / .125f), wave = vsin(F(beat * 1.5f) - u * F(24.f)) * F(.016f), fv = (v * F(side) + wave * F(side)) * F(1 / .165f);
      F edge = vsqrt(vmax(F(1.f) - sq(fu + (F(1.f) - fv) * F(.10f)), 0.f)), k = smooth(F(0.f), F(.10f), edge - fv) * smooth(F(-.02f), F(.06f), fv) * smooth(F(0.f), F(.05f), edge);
      F rim = vexp(-sq((edge - fv) * F(9.f))), ray = F(.8f) + F(.2f) * vsin(fu * F(40.f));
      over((wide(rose) * F(.55f) * ray + wide(glass) * rim * F(.6f)) * lightUp, k * (F(.38f) + F(.4f) * rim));
    }
    // The mantle: glass, so most of its color stands at its edge.
    F m = u * F(1 / .46f), r = F(.088f + .012f * (1 - pump)) * vsqrt(sat(m * F(2.6f)) * (F(2.f) - sat(m * F(2.6f)))) * (F(1.f) - F(.62f) * sq(vmax(m - F(.45f), 0.f)));
    F e = v / vmax(r, .001f), z = vsqrt(sat(F(1.f) - e * e)), body = smooth(F(-1.f), F(1.f), (r - vabs(v)) / soft) * smooth(F(0.f), F(.008f), u) * (F(1.f) - smooth(F(.452f), F(.462f), u - z * F(.012f)));
    // The head comes out of the collar and carries the eyes.
    F hr = F(.052f) - sq((u - F(.505f)) * F(3.2f)), he = v / vmax(hr, .001f), hz = vsqrt(sat(F(1.f) - he * he)), headIn = smooth(F(-1.f), F(1.f), (hr - vabs(v)) / soft) * smooth(F(.44f), F(.445f), u) * (F(1.f) - smooth(F(.560f), F(.590f), u));
    F lit = sat(e * F(.5f) + z * F(.35f) + F(.35f));
    auto spots = [&](F s1, F s2) { Cells q = cells(s1, s2); return smooth(F(.16f), F(.42f), q.wall) * smooth(F(.25f), F(.5f), q.id + F(.12f) * F(std::sin(beat))); };
    F dots = spots(u * F(58.f), vatan2(e, z) * F(8.f) + F(30.f));
    over(mix(wide(deep), wide(rose), hz) * mix(lightLow, lightUp, he * F(.5f) + F(.5f)) * (F(1.05f) + dots * F(.5f)), headIn * F(.92f));
    F organ = vexp(-sq((u - F(.345f)) * F(17.f)) - sq((v + F(.006f)) * F(42.f))), gland = vexp(-sq((u - F(.235f)) * F(22.f)) - sq((v - F(.010f)) * F(62.f))), pen = vexp(-sq((v - r * F(.55f)) * F(300.f))) * smooth(F(.05f), F(.1f), u);
    V3 in = mix(wide(hex(0x24324f)), wide(rose) * F(.9f), F(1.f) - z * F(.82f)) * mix(lightLow, lightUp, lit) * F(1.5f);
    in = mix(in, wide(hex(0xb8472f)) * lightUp * F(1.7f), organ * F(.75f)); in = mix(in, wide(hex(0xe8d3b0)) * lightUp * F(1.5f), gland * F(.7f));
    in += wide(glass) * lightUp * pen * F(.25f);
    in = mix(in, wide(deep) * lightUp * F(.9f), dots * F(.62f));
    F gloss = vexp(-sq((e - F(.52f)) * F(9.f))) * (F(.4f) + F(.6f) * noise2(u * F(22.f), F(3.f), 61)), rim = pw(F(1.f) - z, 2);
    in += wide(l.keyColor + l.above) * (gloss * F(.75f) + rim * F(.38f));
    in += V3(F(.7f), F(1.4f), F(1.2f)) * F(ring) * (organ * F(1.3f) + F(.18f));
    over(in, body * (F(.62f) + F(.36f) * rim + F(.3f) * vmax(organ, vmax(gland, dots * F(.8f)))));
    F collar = vexp(-sq((u - F(.449f) - z * F(.012f)) * F(170.f))) * inside(vabs(v) - r, .002f); over(wide(rose) * lightUp * F(1.6f), collar * F(.7f));
    // The eye, nearly as wide as the head.
    F ex = (u - F(.512f)) * F(1 / .034f), ey = (v - F(.006f)) * F(1 / .034f), er = vsqrt(ex * ex + ey * ey), aa(std::max(pk / .034f, .03f));
    V3 eye = mix(V3(F(.004f), F(.01f), F(.018f)) + V3(F(.02f), F(.10f), F(.13f)) * sat(-ey) * F(.8f), wide(hex(0xd8c9b2)) * lightUp * (F(1.2f) + F(.5f) * ey), smooth(F(.68f), F(.74f), er));
    eye += V3(F(1.6f), F(1.8f), F(1.9f)) * (F(1.f) - smooth(F(.13f), F(.22f), vsqrt(sq(ex + F(.25f)) + sq(ey - F(.32f)))));
    over(eye * (F(1.f) - smooth(F(.85f), F(1.05f), er) * F(.5f)), F(1.f) - smooth(F(1.f) - aa, F(1.f) + aa, er));
    F lamp(0.f); for (int i = 0; i < 5; ++i) lamp += vexp(-(sq(u - F(.488f + i * .012f)) + sq(v + F(.034f - .004f * std::abs(i - 2.f)))) * F(1 / (.0042f * .0042f)));
    o += V3(F(1.0f), F(1.5f), F(1.6f)) * lamp * F(l.pearls); a = vmax(a, sat(lamp));
    al = sat(a); col = o * (F(1.f) / vmax(al, 1e-3f));
  });
}

/** A moon jelly, `R` from its middle to its rim, tilted so that we look a little under it; `beat` breathes, `lean` rolls it. */
inline void jelly(const Brush& b, float x, float y, float R, float lean, float beat, const Lamp& l, float ring = 0) {
  const float squeeze = .5f + .5f * std::sin(beat), W = 1.02f - .14f * squeeze, H = .56f + .12f * squeeze, tilt = .34f + .05f * std::sin(beat * .5f), st = std::sin(tilt), ct = std::cos(tilt), c = std::cos(lean), sn = std::sin(lean), pk = b.k / R;
  const P3 ice = l.above * 1.5f + l.keyColor * .55f, warm = hex(0xe6a9c4);
  std::vector<std::vector<P2>> arms;
  for (int i = 0; i < 4; ++i) {
    std::vector<P2> p;
    for (int j = 0; j <= 10; ++j) { float u = j / 10.f; p.push_back({(i - 1.5f) * .085f + std::sin(beat * .5f - u * 3.4f + i * 1.9f) * (.03f + .10f * u) + (i - 1.5f) * .10f * u, .12f - u * (1.02f + .16f * rnd(i, 71))}); }
    arms.push_back(p);
  }
  b.fill(x - R * 1.75f, y - R * 1.75f, x + R * 1.75f, y + R * 1.75f, [&](F X, F Y, V3& col, F& al) {
    F dx = (X - F(x)) * F(1 / R), dy = (F(y) - Y) * F(1 / R), u = dx * F(c) - dy * F(sn), v = dx * F(sn) + dy * F(c);
    if (!M((vabs(u) < F(1.3f)) & (v < F(.85f)) & (v > F(-1.35f)))) return;
    V3 o(0.f); F a(0.f);
    auto over = [&](V3 q, F k) { k = sat(k); o = o * (F(1.f) - k) + q * k; a = a + (F(1.f) - a) * k; };
    // The fringe: many threads hung from the rim, the far half first.
    auto fringe = [&](float front) {
      F q = sat(F(1.f) - sq(u / F(W))), ry = -F(front * st * W) * vsqrt(q), ang = vatan2(vsqrt(q) * F(front), u / F(W)), t = ang * F(34.f), id = vfloor(t);
      F h = hash2(_mm512_cvtps_epi32(id.v), _mm512_set1_epi32(int(front) + 3), 5), drop = ry - v, len(.18f + .10f * (1 - squeeze));
      F sway = vsin(F(beat - .7f) + drop * F(7.f) + ang * F(3.f)) * drop * F(2.6f), th = vexp(-sq((fract(t + sway) - F(.5f)) * F(4.2f)));
      F fade = smooth(F(-.01f), F(.01f), drop) * (F(1.f) - smooth(F(.25f), F(1.f), drop / (len * (F(.55f) + F(.75f) * h))));
      over(wide(ice) * F(1.3f), th * fade * (vabs(u) < F(W * .995f) ? F(1.f) : F(1.f)) * sel(vabs(u) < F(W * .99f), F(1.f), F(0.f)) * F(front > 0 ? .62f : .30f));
    };
    fringe(-1);
    // The bell is half an egg: the ray meets its far wall and its near one.
    F A(1 / (W * W)), qy = v, ay = F(ct), az(st);
    // Position along the ray: (u, v * ct + w * st, -v * st + w * ct), y up along the bell's axis.
    F y0 = qy * ay, z0 = -qy * az, B1(1 / (H * H)), qa = az * az * B1 + ay * ay * A, qb = F(2.f) * (y0 * az * B1 + z0 * ay * A), qc = u * u * A + y0 * y0 * B1 + z0 * z0 * A - F(1.f), disc = qb * qb - F(4.f) * qa * qc;
    F root = vsqrt(disc), in = smooth(F(0.f), F(.05f), disc);
    auto wall = [&](F w, float near) {
      F py = y0 + w * az, pz = z0 + w * ay, k = in * smooth(F(-.012f), F(.012f), py);
      V3 n = norm(V3{u * A, py * B1, pz * A});
      F face = vabs(n.y * az + n.z * ay), rim = F(1.f) / (F(.16f) + face), rad = vsqrt(u * u + pz * pz) * F(1 / W), ang = vatan2(pz, u);
      F sector = ang * F(16 / 6.2831853f), sid = vfloor(sector + F(.5f)), dc = (sector - sid) * F(.39f) * rad, fork = smooth(F(.42f), F(.85f), rad) * F(.075f), wob = (noise2(rad * F(11.f), sid + F(50.f), 81) - F(.5f)) * F(.05f);
      F canal = (vexp(-sq((vabs(dc + wob) - fork) * F(52.f))) + vexp(-sq((dc + wob) * F(60.f))) * F(.7f)) * smooth(F(.25f), F(.42f), rad) * F(clamp01(.012f / pk * .5f));
      F edge = vexp(-sq(py * F(24.f))), lit = sat(n.y * F(.65f) + F(.45f)), grain = fbm2(u * F(12.f) + F(near * 7), pz * F(12.f), 85);
      V3 q = wide(ice) * (F(.35f) + F(1.0f) * lit) + wide(warm) * wide(ice) * F(.35f);
      over(q, k * (F(.050f) * rim * (F(.7f) + F(.6f) * grain) + canal * F(.17f) + edge * F(.42f)) * F(near > 0 ? 1.f : .7f));
      F gl = vexp(-sq((n.y - F(.80f)) * F(12.f)) - sq((n.x + F(.32f)) * F(3.f)));
      if (near > 0) o += wide(l.keyColor + l.above) * gl * k * F(.35f);
    };
    wall((-qb - root) / (F(2.f) * qa), 0);
    // Four ruffled arms.
    for (int i : {0, 3, 1, 2}) {
      F s, d = strand(arms[i], u, v, .045f, .008f, &s);
      F frill = (noise2(u * F(26.f) + F(i * 9.f), v * F(17.f) + F(beat * .3f), 95) - F(.45f)) * F(.085f), k = inside(d + frill * (F(1.f) - s * F(.5f)), .012f) * (F(1.f) - smooth(F(.55f), F(1.f), s)) * smooth(F(0.f), F(.08f), s);
      F fold = F(.55f) + F(.45f) * vsin(s * F(46.f) + d * F(70.f)), line = vexp(-sq((d + frill) * F(60.f)));
      over((wide(ice) * F(.8f) + wide(warm) * wide(ice) * F(.8f)) * (F(.45f) + F(.75f) * fold + line * F(.5f)), k * (F(.34f) + F(.3f) * line));
    }
    // Four horseshoes on the roof of the stomach.
    F gv = (v - F(H * ct * .62f)) * F(1 / std::max(st + .16f, .1f)), gx = u;
    for (int i = 0; i < 4; ++i) {
      float q = i * 1.5707963f + .5f + .1f * std::sin(beat * .25f), cx = std::cos(q) * .25f, cy = std::sin(q) * .25f;
      F px = gx - F(cx), py = gv - F(cy), rr = vsqrt(px * px + py * py), an = vatan2(py * F(std::cos(q)) - px * F(std::sin(q)), px * F(std::cos(q)) + py * F(std::sin(q)));
      F gap = smooth(F(2.0f), F(2.5f), vabs(an)), ruff = vsin(an * F(17.f)) * F(.008f), k = (F(1.f) - smooth(F(.026f), F(.050f), vabs(rr - F(.125f) + ruff))) * smooth(F(.45f), F(.85f), vabs(an) * F(1.f)) ;
      (void)gap;
      over(wide(warm) * (wide(ice) * F(1.1f) + V3(F(.10f), F(.05f), F(.09f))) * (F(.8f) + F(.6f) * vexp(-sq((rr - F(.145f)) * F(50.f)))), k * F(.78f));
    }
    wall((-qb + root) / (F(2.f) * qa), 1);
    fringe(1);
    o += V3(F(.5f), F(1.2f), F(1.1f)) * F(ring * .22f) * in * a;
    F blue = vexp(-sq(v * F(5.f) + F(.1f)) - sq((vabs(u) - F(.9f)) * F(4.f)));
    o += V3(F(.05f), F(.22f), F(.38f)) * blue * F(l.pearls * .35f) * a;
    al = sat(a); col = o * (F(1.f) / vmax(al, 1e-3f));
  });
}

/** The hunter: a tuna's outline `L` long, dark, soft, and thin at its edges in the light behind it. */
inline void hunter(const Brush& b, float x, float y, float L, float nose, float beat, P3 shade, float a, float soft) {
  const float c = std::cos(nose), sn = std::sin(nose);
  float reach = L * .62f;
  b.fill(x - reach, y - reach * .6f, x + reach, y + reach * .6f, [&](F X, F Y, V3& col, F& al) {
    F dx = (X - F(x)) * F(-1 / L), dy = (F(y) - Y) * F(1 / L), u = dx * F(c) - dy * F(sn) + F(.5f), v = dx * F(sn) + dy * F(c);
    v += F(.012f) * vsin(F(beat) - u * F(4.f)) * u * F(2.2f);
    F half = F(.128f) * vsqrt(sat(u * F(3.0f)) * (F(2.f) - sat(u * F(3.0f)))) * (F(1.f) - smooth(F(.32f), F(.96f), u) * F(.93f)), d = vabs(v) - half;
    d = vmax(d, vmax(-u, u - F(.955f)));
    // Sickles: the tail, two on the back and belly, and a long one at the breast.
    auto sickle = [&](float at, float side, float size, float root, float sweep) {
      F h = (v * F(side)) * F(1 / size), lead = u - F(at) - F(sweep) * vsqrt(sat(h)), w = F(root) * (F(1.f) - sat(h)) * (F(1.f) + F(.6f) * sat(h)) + F(.004f);
      F e = vmax(vmax(-lead, lead - w), vmax(-h, h - F(1.f)) * F(size));
      d = vmin(d, e);
    };
    sickle(.925f, 1, .175f, .05f, .10f); sickle(.925f, -1, .175f, .05f, .10f);
    sickle(.545f, 1, .185f, .06f, .115f); sickle(.565f, -1, .180f, .06f, .115f); sickle(.36f, 1, .150f, .13f, .06f); sickle(.30f, -1, .175f, .055f, .14f);
    for (int i = 0; i < 6; ++i) { sickle(.67f + i * .042f, 1, .075f - i * .008f, .018f, .02f); sickle(.67f + i * .042f, -1, .075f - i * .008f, .018f, .02f); }
    F k = inside(d, std::max(soft, b.k / L));
    F back = sat(v * F(5.f) + F(.2f));
    col = wide(shade) * (F(1.f) + back * F(1.4f) * (F(.5f) + F(.8f) * noise2(X * F(.012f), Y * F(.012f), 90)));
    al = k * F(a);
  });
}
