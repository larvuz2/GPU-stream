/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The paint: wet setts and their puddles, the evening they reflect, and the five tones of every material under a low copper sun. */
#pragma once
#include "lace.h"

/** Something that hit the street: when, where, how hard; it rings in the puddles, throws drops, and lifts leaves. */
struct Hit { float t; P2 at; float force; };

struct Light {
  P3 sun = unit(P3{.74f, .26f, .60f});
  float quiet = 0;          ///< 1 dims everything but the bow's lace
  float glow = 0;           ///< the lace gives light
  float door = 0, door_x = 0, door_wide = 16;  ///< warm light from an opening door at the top, the middle of its beam, and half its width
  float slab = 1e6f;        ///< where the doorstep begins, in y
  P2 text{0, 1e6f};         ///< the middle of the words in the wet stone
  float text_on = 0, wet = .5f;
  int pick = 0;             ///< the strand that is being named, by its object
  float picked = 0;
};
/** The words as a coverage of 1024 by 160, read once. */
struct Words { std::vector<float> a = std::vector<float>(1024 * 160 + 16, 0.f); };

inline V3 dir_paint(uint32_t c) { return wide(hex(c)); }

/** The street at evening as a puddle or an eye near the ground meets it: a copper sky, roofs against it, and lit windows. */
inline V3 evening(V3 d, float t) {
  F e = d.z / vmax(length(V3{d.x, d.y, d.z}), 1e-4f), az = vatan2(d.x, d.y);
  F cloud = fbm2(d.x / (e + F(.35f)) * F(2.2f) + F(t * .05f), d.y / (e + F(.35f)) * F(3.4f), 40);
  V3 c = mix(dir_paint(0xffb45e), dir_paint(0xe0785a), smooth(F(.03f), F(.22f), e));
  c = mix(c, dir_paint(0x8a5a8c), smooth(F(.18f), F(.5f), e));
  c = mix(c, dir_paint(0x4b558c), smooth(F(.45f), F(.95f), e));
  c = mix(c, dir_paint(0xffc88a), smooth(F(.52f), F(.72f), cloud) * F(.75f) * (F(1.f) - smooth(F(.6f), F(1.1f), e) * F(.4f)));
  // Roofs, each with its own height and gable.
  F k = az * F(11.f) + F(.3f), i = vfloor(k), f = k - i;
  __m512i n = _mm512_cvtps_epi32(i.v), z = _mm512_setzero_si512();
  F tall = F(.06f) + hash2(n, z, 3) * F(.055f), gable = (F(.5f) - vabs(f - F(.5f))) * F(.055f);
  F house = F(1.f) - smooth(F(-.006f), F(.006f), e - tall - gable);
  V3 wall = mix(dir_paint(0x4a3560), dir_paint(0x7a4a66), hash2(n, z, 5) * F(.7f) + bristle(az * F(300.f), e * F(420.f), 8) * F(.5f));
  F wx = fract(f * F(3.f)), wy = fract(e * F(46.f)), at = hash2(_mm512_cvtps_epi32(vfloor(k * F(3.f)).v), _mm512_cvtps_epi32(vfloor(e * F(46.f)).v), 11);
  F lit = smooth(F(.22f), F(.32f), wx) * (F(1.f) - smooth(F(.68f), F(.78f), wx)) * smooth(F(.18f), F(.3f), wy) * (F(1.f) - smooth(F(.7f), F(.82f), wy)) * sel(at > F(.62f), F(1.f), F(.0f)) * smooth(F(.02f), F(.03f), tall - e);
  wall = mix(wall, dir_paint(0xffc261), lit * F(.9f));
  return mix(c, wall, house);
}

/** Heights of the setts at a place: the stone's top is 0; also its own number. */
inline F setts(F x, F y, F& number) {
  y += (noise2(x * F(.045f), y * F(.01f), 20) - F(.5f)) * F(4.2f);
  F v = y * F(1 / 8.4f), row = vfloor(v), fy = v - row;
  __m512i r = _mm512_cvtps_epi32(row.v), zero = _mm512_setzero_si512();
  F wide_ = F(9.2f) + hash2(r, zero, 21) * F(4.2f), h = x / wide_ + hash2(r, zero, 22) * F(9.f), col = vfloor(h), fx = h - col;
  __m512i q = _mm512_cvtps_epi32(col.v);
  number = hash2(q, r, 23);
  F tight = F(.12f) + hash2(q, r, 24) * F(.35f);
  F px = vabs(fx - F(.5f)) * wide_, py = vabs(fy - F(.5f)) * F(8.4f), hx = wide_ * F(.5f) - tight - F(1.9f), hy = F(4.2f) - tight - F(1.9f);
  F ax = vmax(px - hx, 0.f), ay = vmax(py - hy, 0.f);
  F d = vsqrt(ax * ax + ay * ay) - F(1.9f) + (noise2(x * F(.55f), y * F(.55f), 25) - F(.5f)) * F(.7f);
  F dome = F(1.f) - smooth(F(-2.6f), F(.25f), d);
  return (dome - F(1.f)) * F(1.5f) - hash2(q, r, 26) * F(.35f);
}
/** Large flat stones of the doorstep. */
inline F flags(F x, F y, F& number) {
  F v = y * F(1 / 27.f), row = vfloor(v), h = x * F(1 / 40.f) + row * F(.43f) + F(.5f), col = vfloor(h);
  number = hash2(_mm512_cvtps_epi32(col.v), _mm512_cvtps_epi32(row.v), 27);
  F d = vmin((F(.5f) - vabs(h - col - F(.5f))) * F(40.f), (F(.5f) - vabs(v - row - F(.5f))) * F(27.f)) + (noise2(x * F(.6f), y * F(.6f), 28) - F(.5f)) * F(.6f);
  return (smooth(F(.1f), F(.9f), d) - F(1.f)) * F(.9f);
}

/** Everything a pixel of the frame needs to be painted. */
struct World {
  Seen eye, sun, water;
  std::vector<float> mr, mg, mb, ma;  // what the puddles mirror
  Eye e, s;
  Light light;
  std::vector<Hit> hits;
  Words words;
  float t = 0, scale = 1, soft = .3f;
};

/** How much sun reaches a place: 0 in shadow, with an edge as soft as `w.soft` centimeters. */
inline F sunlight(const World& w, V3 p, V3 n) {
  p += n * F(.10f);
  V3 d{p.x - F(w.s.at.x), p.y - F(w.s.at.y), p.z - F(w.s.at.z)};
  auto on = [&](P3 a) { return d.x * F(a.x) + d.y * F(a.y) + d.z * F(a.z); };
  const float k = w.s.f * w.sun.w, W = float(w.sun.w - 2);
  F x = on(w.s.right) * F(k) + F(w.sun.w * .5f), y = F(w.sun.h * .5f) - on(w.s.up) * F(k), z = F(1000.f) - on(w.s.fwd) + F(.06f);
  F sum(0.f);
  static const float tap[7][2] = {{0, 0}, {.9f, .2f}, {-.4f, .8f}, {-.7f, -.6f}, {.5f, -.8f}, {-1.1f, .3f}, {.3f, 1.2f}};
  for (auto& q : tap) {
    F sx = clampf(x + F(q[0] * w.soft * k), 1.f, W), sy = clampf(y + F(q[1] * w.soft * k), 1.f, W);
    __m512i at = _mm512_add_epi32(_mm512_cvttps_epi32(sx.v), _mm512_mullo_epi32(_mm512_cvttps_epi32(sy.v), _mm512_set1_epi32(w.sun.stride)));
    sum += sel(F(_mm512_i32gather_ps(at, w.sun.iz.data(), 4)) > z, F(0.f), F(1.f));
  }
  return sum * F(1 / 7.f);
}

struct Paints {
  Pal canvas{0x33254a, 0x74587f, 0xbd9a8c, 0xf0d9b0, 0xfff2d2}, rubber{0x2c2344, 0x685a84, 0xb3a3a6, 0xf0e2c6, 0xfffaea}, stripe{0x15122b, 0x232450, 0x35437a, 0x5a6a9c, 0x9db0cc};
  Pal lace{0x470b2b, 0x8f1530, 0xd62a22, 0xf4492b, 0xff9a66}, tip{0x5c4258, 0xa58a86, 0xe2cda4, 0xfff0c6, 0xffffff}, cloth{0x0e0c1e, 0x17142f, 0x211e40, 0x302b56, 0x5c4a68}, sock{0x241c3c, 0x453a66, 0x6a5a86, 0xa088a0, 0xe0b8a0};
  Pal stone{0x1b1a34, 0x343c62, 0x586992, 0x8796b2, 0xe6bd94}, slab{0x231e3f, 0x46436f, 0x706a8f, 0xa292a4, 0xe8c398}, leaf{0x54301f, 0x94551b, 0xd3921f, 0xf2bd3c, 0xffe292}, small{0x4a2f45, 0x94603f, 0xd69a3a, 0xf6cb62, 0xffeaa6};
};

/** Paints a run of sixteen pixels that all show the material `mat`; `p` is the place, `view` the way back to the eye. */
inline V3 paint(const World& w, const Paints& P, int mat, int who, V3 p, V3 n, V3 view, F u, F v, F shade, F ao, float px, int obj = 0) {
  const Light& L = w.light;
  const V3 sun = wide(L.sun);
  F lit = sat(dot(n, sun)) * shade, up = n.z * F(.5f) + F(.5f);
  F tone = F(.10f) + up * F(.26f) * ao + ao * F(.08f) + lit * F(.66f);
  F brush = (mat == CANVAS || mat == RUBBER ? bristle(v * F(11.f), (u + p.z * F(1.3f)) * F(13.f), 60 + mat) : bristle(u * F(9.f) + v * F(3.f), v * F(14.f), 60 + mat)) * F(.16f) + (fbm2(p.x * F(.7f), p.y * F(.7f) + p.z, 62) - F(.5f)) * F(.12f);
  F shine(0.f);
  V3 half = norm(view + sun);
  F gloss = sat(dot(n, half));
  F rim = pw(F(1.f) - sat(dot(n, view)), 3);
  V3 c;
  if (mat == CANVAS || mat == RUBBER) {
    const bool child = who >= 2;
    const Pal& body = child ? P.small : P.canvas;
    if (mat == CANVAS) {
      M tongue = u > F(90.f);
      F weave = vsin((u + p.z * F(.8f)) * F(26.f)) * vsin(v * F(26.f)) * F(.032f * (1 - smooth1(.012f, .026f, px)));
      F g = F(1.f) + (F(9.f) - v) * F(.048f), ax = vabs(u);
      F inrow = smooth(F(-4.2f), F(-3.8f), v) * (F(1.f) - smooth(F(9.2f), F(9.6f), v));
      F seam = (F(1.f) - smooth(F(.03f), F(.10f), vabs(ax - g - F(1.55f)))) * inrow * sel(fract(v * F(1.6f)) < F(.62f), F(1.f), F(0.f));
      F well = (F(1.f) - smooth(g - F(.25f), g + F(.05f), ax)) * inrow;
      // The toe cap is rubber; its edge is an arc.
      F cap = smooth(F(-.05f), F(.05f), v - F(10.4f) + u * u * F(.05f)), line = F(1.f) - smooth(F(.05f), F(.12f), vabs(v - F(10.0f) + u * u * F(.05f)));
      // Eyelets.
      F ring(9.f);
      for (float y : {8.1f, 6.4f, 4.7f, 3.0f, .25f}) { F gx = F(gap(y) + .75f); ring = vmin(ring, vsqrt(sq(ax - gx) + sq(v - F(y)))); }
      F hole = F(1.f) - smooth(F(.24f), F(.30f), ring), metal = (F(1.f) - smooth(F(.46f), F(.52f), ring)) - hole;
      F wear = smooth(F(.56f), F(.75f), fbm2(u * F(.9f), v * F(.9f), 64)) * F(.12f);
      F tn = tone + brush + weave - wear - sel(tongue, F(.10f), well * F(.16f)) - sel(tongue, F(0.f), seam * F(.22f) + line * F(.18f));
      c = ramp(body, tn);
      V3 capc = ramp(P.rubber, tone + brush * F(.6f) + F(.03f));
      c = sel(tongue, c, mix(c, capc, cap));
      c = sel(tongue, c, mix(c, ramp(P.tip, tone * F(.8f) + pw(gloss, 12) * F(.5f)), metal));
      c = sel(tongue, c, mix(c, dir_paint(0x1c1230), hole));
      shine = sel(tongue, F(0.f), cap * pw(gloss, 48) * shade * F(.8f));
    } else {
      F band = smooth(F(1.18f), F(1.24f), v) * (F(1.f) - smooth(F(1.66f), F(1.72f), v)), dirt = (F(1.f) - smooth(F(.1f), F(1.0f), v + (noise2(u * F(.8f), v * F(2.f), 66) - F(.5f)) * F(.9f))) * F(.22f);
      F ribs = smooth(F(.55f), F(.8f), vsin(u * F(7.f))) * (F(1.f) - smooth(F(.75f), F(.95f), v)) * F(.12f);
      c = mix(ramp(P.rubber, tone + brush * F(.7f) - dirt - ribs), ramp(P.stripe, tone + brush * F(.5f)), band);
      shine = pw(gloss, 40) * shade * F(.45f);
    }
  } else if (mat == LACE || mat == RUNG) {
    // Two families of threads that go around the cord against each other, one over the other in turn.
    F a = u * F(7.f), s = v * F(2.1f);
    F one = fract(a + s), two = fract(a - s), over = sel(fract((vfloor(a + s) + vfloor(a - s)) * F(.5f)) > F(.25f), F(1.f), F(0.f));
    F ridge = mix(vsin(one * F(3.14159f)), vsin(two * F(3.14159f)), over);
    float fine = 1 - smooth1(.035f, .11f, px);
    F tn = tone * F(.94f) + F(.03f) + (ridge - F(.62f)) * F(.30f * fine) + (over - F(.5f)) * F(.07f * fine) + brush * F(.35f);
    c = ramp(P.lace, tn, .34f);
    shine = pw(gloss, 14) * shade * F(.16f);
    if (mat == LACE && L.glow > 0) c = mix(c, ramp(P.lace, tn + F(.06f + (obj == L.pick ? .22f * L.picked : 0)), .34f) * F(1.12f) + dir_paint(0xff4a22) * (rim * F(.4f) + F(.10f)), F(L.glow));
  } else if (mat == TIP) {
    c = ramp(P.tip, tone + brush * F(.3f), .3f); shine = pw(gloss, 60) * F(1.1f) * (shade * F(.8f) + F(.2f));
  } else if (mat == CLOTH) {
    F twill = vsin((u * F(60.f) + v) * F(5.f)) * F(px < .05f ? .03f : 0.f);
    c = ramp(P.cloth, tone * F(.95f) + brush * F(1.1f) + twill + rim * shade * F(.25f));
  } else if (mat == SOCK) {
    c = ramp(P.sock, tone + brush + (smooth(F(.3f), F(.6f), vabs(fract(u * F(26.f)) - F(.5f)) * F(2.f)) - F(.5f)) * F(.14f));
  } else if (mat == GHOST) {
    c = mix(dir_paint(0xb9a9cf), dir_paint(0xf3e8ee), smooth(F(.2f), F(.9f), dot(n, view))) * F(.80f);
    return c;
  } else {
    F q = u - vfloor(u * F(.1f) + F(.5f)) * F(10.f), kind = (u - q) * F(.1f);
    F rib = F(1.f) - smooth(F(.03f), F(.11f), vabs(q)), vein = (F(1.f) - smooth(F(.0f), F(.16f), vabs(fract(v * F(7.f) - vabs(q) * F(1.4f)) - F(.5f)))) * F(.10f);
    c = ramp(P.leaf, tone * F(.92f) + F(.04f) + brush * F(1.1f) + rib * F(.16f) - vein - kind * F(.03f) - smooth(F(.7f), F(1.f), vabs(q)) * F(.1f));
    shine = pw(gloss, 30) * shade * F(.35f);
  }
  c += dir_paint(0xffd09a) * shine;
  c += dir_paint(0xff9a55) * (rim * shade * F(.22f));
  return c;
}

/** The warm light of an opening door on a place. */
inline F door_light(const Light& L, V3 p) {
  if (L.door <= 0) return F(0.f);
  F open = F(L.door_wide) + (F(60.f) - p.y) * F(.10f);
  return F(L.door) * (F(1.f) - smooth(open * F(.86f), open, vabs(p.x - F(L.door_x) + p.z * F(.25f))));
}

/** The wet street at a place on the ground; `far` is the distance to the eye. */
inline V3 street(const World& w, const Paints& P, V3 p, V3 view, F far, F shade, F ao, F fx, F fy, float px) {
  const Light& L = w.light;
  F number, number2, x = p.x, y = p.y;
  // Look down into the gaps a little.
  F h = setts(x, y, number), lean = vmin(F(1.f) / vmax(view.z, .3f), F(2.f));
  x += view.x * h * lean * F(.8f); y += view.y * h * lean * F(.8f);
  const F E(.3f);
  h = setts(x, y, number);
  F hx = setts(x + E, y, number2) - h, hy = setts(x, y + E, number2) - h;
  M step = y > F(L.slab);
  if (L.slab < 1e5f) {
    F other, k = flags(x, y, other), kx = flags(x + E, y, number2) - k, ky = flags(x, y + E, number2) - k;
    h = sel(step, k, h); hx = sel(step, kx, hx); hy = sel(step, ky, hy); number = sel(step, other, number);
  }
  float steep = 1 / .3f;
  F fade = F(1.f) - smooth(F(120.f), F(420.f), far);
  F grit = fbm2(x * F(1.3f), y * F(1.3f), 30);
  V3 n = norm(V3{-hx * F(steep) * fade + (grit - F(.5f)) * F(.25f) * fade, -hy * F(steep) * fade, F(1.f)});
  // Water stands where the street is low.
  F low = fbm2(x * F(.028f) + F(3.f), y * F(.028f), 33);
  F level = F(-1.12f) + smooth(F(.62f - .30f * w.light.wet), F(.90f - .30f * w.light.wet), low) * F(1.25f);
  level = sel(step, F(-.72f) + smooth(F(.55f), F(.75f), low) * F(.35f), level);
  F water = smooth(F(-.06f), F(.06f), level - h + (noise2(x * F(.7f), y * F(.7f), 34) - F(.5f)) * F(.16f)), brink = smooth(F(-.35f), F(-.02f), level - h) * (F(1.f) - water);
  F patch0 = fbm2(x * F(.10f), y * F(.10f), 37);
  // Rings that run out from every footfall, and a breath of wind.
  F bend = (patch0 - F(.5f)) * F(9.f);
  F rx = vsin(x * F(.62f) + y * F(.31f) + bend + F(w.t * 2.6f)) * F(.018f) + vsin(y * F(.83f) - x * F(.27f) - bend + F(w.t * 3.3f)) * F(.013f), ry = vsin(y * F(.71f) + x * F(.19f) + bend - F(w.t * 2.2f)) * F(.02f);
  for (const Hit& q : w.hits) {
    float a = w.t - q.t;
    if (a < 0 || a > 1.3f) continue;
    F dx = x - F(q.at.x), dy = y - F(q.at.y) , d = vsqrt(dx * dx * F(1.7f) + dy * dy * F(.45f)) + F(.01f);
    F z = d - F(5 + 34 * a), wave = vsin(z * F(1.5f)) * vexp(-z * z * F(.03f)) * F(.42f * q.force * std::exp(-2.6f * a));
    rx += wave * dx / d; ry += wave * dy / d;
  }
  F lit = sat(dot(n, wide(L.sun))) * shade;
  F patch = patch0;
  F tone = F(.07f) + ao * (F(.10f) + n.z * F(.16f)) + lit * F(.62f) + (number - F(.5f)) * F(.16f) + (grit - F(.5f)) * F(.24f) + bristle(x * F(14.f), y * F(16.f) + x * F(4.f), 38) * F(.13f) + (patch - F(.5f)) * F(.18f) - brink * F(.16f);
  tone *= F(.55f) + F(.45f) * smooth(F(-1.6f), F(-.5f), h);
  V3 c = sel(step, ramp(P.slab, tone), ramp(P.stone, tone));
  // What the wet gives back.
  V3 wn = norm(V3{rx, ry, F(1.f)}), m = norm(mix(n, wn, water));
  F nv = sat(dot(m, view)), fres = F(.05f) + F(.95f) * pw(F(1.f) - nv, 5);
  V3 r = m * (nv * F(2.f)) - view;
  r.z = vabs(r.z);
  V3 sky = evening(V3{r.x + p.x * F(.004f), r.y + p.y * F(.004f), r.z}, w.t);
  if (w.water.w) {
    const Seen& q = w.water;
    F mx = clampf(fx * F(.5f) + m.x * F(26.f * w.scale) * water, 0.f, float(q.w - 1)), my = clampf(fy * F(.5f) + (m.y + m.x * F(.6f)) * F(26.f * w.scale) * water, 0.f, float(q.h - 1));
    __m512i at = _mm512_add_epi32(_mm512_cvttps_epi32(mx.v), _mm512_mullo_epi32(_mm512_cvttps_epi32(my.v), _mm512_set1_epi32(q.stride)));
    auto get = [&](const std::vector<float>& v) { return F(_mm512_i32gather_ps(at, v.data(), 4)); };
    sky = mix(sky, V3{get(w.mr), get(w.mg), get(w.mb)}, get(w.ma));
  }
  V3 pool = mix(dir_paint(0x14142c), ramp(P.stone, tone * F(.55f)), F(.35f)) * F(.8f) + sky * vmax(fres, F(.40f)) * (F(.62f) + shade * F(.38f));
  c = mix(c + sky * (fres * F(.35f) + F(.05f)), pool, water);
  // Glints of the sun on wet edges, as dabs.
  F g = sat(dot(m, norm(view + wide(L.sun))));
  F spark = mix(pw(g, 24), pw(g, 96), water) * shade * smooth(F(.4f), F(.62f), fbm2(x * F(.9f) + y * F(.3f), y * F(.7f), 39));
  c += dir_paint(0xffc07a) * (spark * (F(.55f) + water * F(.8f)));
  if (L.slab < 1e5f) {  // The front of the step and its shadow on the street.
    F d = F(L.slab) - y;
    F face = smooth(F(-.2f), F(.1f), d) * (F(1.f) - smooth(F(1.6f), F(2.0f), d)), cast = smooth(F(1.6f), F(2.0f), d) * (F(1.f) - smooth(F(4.f), F(8.f), d));
    c = mix(c, ramp(P.slab, tone * F(.45f)), face); c *= F(1.f) - cast * F(.6f);
  }
  if (L.text_on > 0) {
    // The stone is darker where the words stand, as if they had been wetted with a finger.
    F away = vsqrt(sq((p.x - F(L.text.x)) * F(1 / 13.5f)) + sq((p.y - F(L.text.y)) * F(1 / 3.6f))) + (patch - F(.5f)) * F(1.1f);
    c = mix(c, c * dir_paint(0x7f70a4) , (F(1.f) - smooth(F(.7f), F(1.15f), away)) * F(L.text_on * .95f));
    F tx = (p.x - F(L.text.x)) * F(1024 / 22.f) + F(512.f), ty = F(80.f) - (p.y - F(L.text.y)) * F(1024 / 22.f);
    M in = (tx > F(1.f)) & (tx < F(1022.f)) & (ty > F(1.f)) & (ty < F(158.f));
    if (in) {
      auto read = [&](F ax, F ay) {
        ax = clampf(ax, 0.f, 1022.f); ay = clampf(ay, 0.f, 158.f);
        F ix = vfloor(ax), iy = vfloor(ay), qx = ax - ix, qy = ay - iy;
        __m512i at = _mm512_add_epi32(_mm512_cvtps_epi32(ix.v), _mm512_mullo_epi32(_mm512_cvtps_epi32(iy.v), _mm512_set1_epi32(1024))), one = _mm512_set1_epi32(1), down = _mm512_set1_epi32(1024);
        auto g = [&](__m512i i) { return F(_mm512_i32gather_ps(i, w.words.a.data(), 4)); };
        return mix(mix(g(at), g(_mm512_add_epi32(at, one)), qx), mix(g(_mm512_add_epi32(at, down)), g(_mm512_add_epi32(at, _mm512_set1_epi32(1025))), qx), qy);
      };
      F a = sel(in, read(tx, ty), F(0.f)) * F(L.text_on), dark = sel(in, read(tx - F(5.f), ty - F(5.f)), F(0.f)) * F(L.text_on);
      c = mix(c, dir_paint(0x1a1230), dark * F(.75f));
      F glim = noise2(x * F(.5f) + F(w.t * 1.2f), y * F(.7f), 41);
      c = mix(c, mix(dir_paint(0xffd27a), dir_paint(0xfff4cf), smooth(F(.4f), F(.7f), glim)), smooth(F(.35f), F(.65f), a));
    }
  }
  return mix(c, dir_paint(0xe79a6e), smooth(F(120.f), F(900.f), far) * F(.8f));
}
