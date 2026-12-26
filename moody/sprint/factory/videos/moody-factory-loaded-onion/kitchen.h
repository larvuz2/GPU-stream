/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The set outside: a maple board under one low window, with half an onion, a whetstone, a knife, and a very small carrot.
 *
 * Everything that stands is a flat picture on the plane at depth 1, lit from its own height field. The board is a true ground
 * plane: each of its points looks toward the sun through that plane, so the long shadows of onion, blade, and carrot fall where
 * the sun would lay them and grow as it sinks.
 */
#pragma once
#include "cells.h"

constexpr float EYE = .35f, BASE = -.62f, HORIZON = BASE + EYE, WIDE = .98f, HIGH = .92f;
constexpr float CARROT = 3.35f, STONE = 0.f, SLAB = .88f;

/** What the camera sees: the place in its middle, and how large the plane at depth 1 is drawn. */
struct View { float x = 0, y = 0, zoom = 1; };

/** The carrot as a picture of its own, with a softened outline that casts its shadow. */
struct Picture {
  static constexpr int W = 720, H = 1000;
  static constexpr float X = .36f, TOP = .98f, LOW = -.02f;
  std::vector<float> r, g, b, a, shade;
  Picture() : r(W * H), g(W * H), b(W * H), a(W * H), shade(W * H) {}
  static float px(float x) { return (x + X) / (2 * X) * W; }
  static float py(float y) { return (y - LOW) / (TOP - LOW) * H; }
  void clear() { for (auto* v : {&r, &g, &b, &a, &shade}) std::fill(v->begin(), v->end(), 0.f); }
  /** A capsule from `p` to `q`, lit from the side `lx`, `ly`, laid over what is there. */
  void stroke(P3 p, P3 q, float ra, float rb, P3 c, P3 rim) {
    float m = std::max(ra, rb) + .003f;
    int x0 = std::max(0, int(px(std::min(p.x, q.x) - m))), x1 = std::min(W - 1, int(px(std::max(p.x, q.x) + m)) + 1), y0 = std::max(0, int(py(std::min(p.y, q.y) - m))), y1 = std::min(H - 1, int(py(std::max(p.y, q.y) + m)) + 1);
    float dx = q.x - p.x, dy = q.y - p.y, l2 = std::max(1e-9f, dx * dx + dy * dy);
    for (int j = y0; j <= y1; ++j)
      for (int i = x0; i <= x1; ++i) {
        float x = (i + .5f) / W * 2 * X - X, y = (j + .5f) / H * (TOP - LOW) + LOW, h = clamp01(((x - p.x) * dx + (y - p.y) * dy) / l2);
        float ox = x - p.x - h * dx, oy = y - p.y - h * dy, d = std::sqrt(ox * ox + oy * oy), rad = lerp(ra, rb, h), al = clamp01((rad - d) * 900 + .5f);
        if (al <= 0) continue;
        float lit = clamp01(.5f + .5f * (ox * .85f + oy * .5f) / rad);
        P3 k = lerp(c * .45f, rim, lit * lit);
        int at = j * W + i;
        r[at] = lerp(r[at], k.x, al); g[at] = lerp(g[at], k.y, al); b[at] = lerp(b[at], k.z, al); a[at] = std::max(a[at], al);
      }
  }
  void soften() {
    std::vector<float> t(W * H);
    const int n = 5;
#pragma omp parallel for
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) { float s = 0; for (int k = -n; k <= n; ++k) s += a[y * W + std::clamp(x + k * 2, 0, W - 1)]; t[y * W + x] = s / (2 * n + 1); }
#pragma omp parallel for
    for (int y = 0; y < H; ++y) for (int x = 0; x < W; ++x) { float s = 0; for (int k = -n; k <= n; ++k) s += t[std::clamp(y + k * 2, 0, H - 1) * W + x]; shade[y * W + x] = s / (2 * n + 1); }
  }
  F read(const std::vector<float>& v, F x, F y) const {
    F u = (x + F(X)) * F(W / (2 * X)) - F(.5f), w = (y - F(LOW)) * F(H / (TOP - LOW)) - F(.5f);
    M in = (u > F(0.f)) & (u < F(W - 2.f)) & (w > F(0.f)) & (w < F(H - 2.f));
    if (!in) return F(0.f);
    u = clampf(u, 0.f, W - 2.f); w = clampf(w, 0.f, H - 2.f);
    F iu = vfloor(u), iw = vfloor(w);
    __m512i k = _mm512_add_epi32(_mm512_mullo_epi32(_mm512_cvttps_epi32(iw.v), _mm512_set1_epi32(W)), _mm512_cvttps_epi32(iu.v));
    auto at = [&](int o) { return F(_mm512_i32gather_ps(_mm512_add_epi32(k, _mm512_set1_epi32(o)), v.data(), 4)); };
    F c = mix(mix(at(0), at(1), u - iu), mix(at(W), at(W + 1), u - iu), w - iw);
    return sel(in, c, F(0.f));
  }
};

/** Everything outside at one moment. */
struct Kitchen {
  float t = 0, dent = 0, shake = 0, breath = 1, peel = -1, sour = 0, mist = -1, dusk = 0;
  float sunX = 3.f, sunY = .95f;
  float reach = 1;   // how far the carrot's shadow runs along the board
  float cut = 9;     // the deepest place the sharp blade has reached: from there up the onion stays open
  bool carrot = false, stone = false;
  float lean = 0, swell = 1;
  float knife = 9, glint = -1, flare = 0;  // the knife's place along the stone, and where the glint is on its edge
  Blade blade;
  const Picture* picture = nullptr;
};

/** The dome's outline over a place, before anything touches it. */
inline F dome(F x) { return F(BASE) + F(HIGH) * vsqrt(F(1.f) - sq(x * F(1 / WIDE))); }

inline V3 wall(const Kitchen& k, const View& v, F x, F y) {
  F bx = x - F(.83f * v.x), dx = bx - F(.62f), dy = y - F(.40f);
  V3 warm = mix(V3{1.f, .47f, .16f}, V3{1.f, .33f, .13f}, F(k.dusk));
  F r = vsqrt(dx * dx + dy * dy * F(.7f));
  V3 c = mix(V3{.024f, .012f, .050f}, V3{.060f, .022f, .075f}, sat(y * F(.5f) + F(.4f)));
  c += warm * vexp(-r * F(1.7f)) * F(.42f);
  c = c * (F(.86f) + F(.28f) * noise(V3{bx * F(1.8f), y * F(1.8f), F(3.f)}));
  // shelf with jars, soft
  auto box = [&](float cx, float cy, float hx, float hy, float s) { return smooth(F(hx + s), F(hx - s), vabs(bx - F(cx))) * smooth(F(hy + s), F(hy - s), vabs(y - F(cy))); };
  F dark = box(-.78f, .34f, .52f, .022f, .02f), jar(0.f);
  static const float jars[6][3] = {{-1.18f, .10f, .17f}, {-.93f, .075f, .25f}, {-.70f, .11f, .13f}, {-.47f, .07f, .20f}, {-1.45f, .1f, .2f}, {-.33f, .03f, .12f}};
  for (auto& j : jars) jar = vmax(jar, box(j[0], .36f + j[2], j[1], j[2], .028f));
  c = mix(c, V3{.030f, .016f, .045f}, vmax(dark, jar) * F(.85f));
  for (auto& j : jars) c += warm * box(j[0] + j[1] * .72f, .36f + j[2], .012f, j[2] * .82f, .02f) * F(.38f);
  // window
  F pane = box(.62f, .50f, .47f, .66f, .025f), bars = vmax(vmax(box(.62f, .5f, .022f, .7f, .014f), box(.62f, .28f, .5f, .02f, .014f)), box(.62f, .72f, .5f, .02f, .014f));
  F high = sat((y + F(.16f)) * F(1 / 1.3f));
  V3 sky = mix(mix(V3{2.1f, .78f, .17f}, V3{1.25f, .36f, .20f}, sat(high * F(1.7f))), V3{.34f, .13f, .33f}, sat(high * F(1.35f) - F(.35f)));
  sky = sky * F(1.f - .30f * k.dusk);
  F sd = vsqrt(sq(bx - F(.60f + .42f * k.dusk)) + sq(y - F(.42f - .37f * k.dusk)));
  sky += mix(V3{5.f, 3.1f, 1.3f}, V3{4.2f, 1.7f, .6f}, F(k.dusk)) * (smooth(F(.135f), F(.10f), sd) + vexp(-sd * F(6.f)) * F(.35f));
  F hill = F(-.06f) + F(.05f) * vsin(bx * F(5.f)) + F(.03f) * vsin(bx * F(13.f) + F(1.f));
  sky = mix(sky, V3{.50f, .17f, .14f}, smooth(hill + F(.02f), hill - F(.02f), y));
  c = mix(c, sky, pane);
  c = mix(c, V3{.13f, .055f, .07f}, sat(bars * pane));
  c += warm * (box(.62f, .5f, .53f, .72f, .03f) - pane) * F(.10f);
  // a cactus on the sill, because somebody has to watch
  auto rod = [&](float ax, float ay, float bx_, float by_, float rad) {
    const float a[3] = {ax, ay, 0}, b[3] = {bx_, by_, 0};
    return cap(V3{bx, y, F(0.f)}, a, b, rad, rad);
  };
  F cactus = vmin(vmin(rod(.50f, -.12f, .50f, .24f, .050f), vmin(rod(.50f, .02f, .60f, .04f, .026f), rod(.60f, .04f, .60f, .15f, .028f))), vmin(rod(.50f, .08f, .41f, .10f, .024f), rod(.41f, .10f, .41f, .19f, .025f)));
  F pot = vmax(vabs(bx - F(.50f)) - F(.075f) - (y + F(.16f)) * F(.18f), vabs(y + F(.145f)) - F(.055f));
  cactus = vmin(cactus, pot);
  c = mix(c, V3{.045f, .035f, .045f}, smooth(F(.012f), F(-.010f), cactus));
  c += V3{1.6f, .65f, .2f} * vexp(-sq((cactus + F(.004f)) * F(75.f))) * smooth(F(.49f), F(.53f), bx) * pane * F(.35f);
  // a curtain that breathes
  F edge = F(.21f) + F(.035f) * vsin(y * F(3.f) + F(k.t * .9f)) + F(.05f) * (y - F(.2f));
  F fold = vsin(bx * F(48.f) + F(4.f) * noise(V3{y * F(1.4f), F(k.t * .35f), F(1.f)}) + F(k.t * .8f)) * F(.5f) + F(.5f);
  F cloth = smooth(edge + F(.03f), edge - F(.03f), bx) * smooth(F(-.02f), F(.04f), bx) * smooth(F(-.27f), F(-.22f), y);
  c = mix(c, V3{.95f, .42f, .20f} * (F(.12f) + F(.55f) * fold) * F(1.f - .3f * k.dusk), cloth);
  F counter = smooth(F(-.250f), F(-.275f), y);
  return mix(c, V3{.050f, .024f, .050f} + warm * vexp(-sq((bx - F(.62f)) * F(1.6f))) * F(.30f), counter);
}

/** How much sun reaches a ground point: it looks back at the sun through the plane where things stand. */
inline F sunlight(const Kitchen& k, F X, F Z) {
  F s = vmax(F(1.f) - Z, 0.f), x = X + F(k.sunX) * s, h = F(k.sunY) * s, blur = F(.03f) + s * F(.16f), light(1.f);
  if (!k.stone) light = smooth(-blur, blur, vsqrt(sq(x * F(1 / WIDE)) + sq(h * F(1 / (HIGH * k.breath)))) - F(1.f));
  // the bars of the window, laid across the board
  F bar = X + Z * F(2.3f) - F(.55f), cell = bar * F(1 / 1.75f) + F(.5f);
  light = light * (F(.34f) + F(.66f) * smooth(F(.035f), F(.115f), vabs(cell - vfloor(cell) - F(.5f))));
  if (k.stone) light = light * smooth(-blur * F(.5f), blur * F(.5f), vmax(vabs(x - F(STONE)) - F(SLAB), h - F(.235f)));
  if (k.blade.tip < 4) light = light * smooth(-blur, blur, outside(k.blade, x, h + F(BASE)));
  if (k.carrot) {
    // it is round, so it shows the sun its full width: along the board by its height, across by its girth
    const float co = std::cos(.20f), si = std::sin(.20f);
    F gx = X - F(CARROT), gz = Z - F(1.f), away = -(gx * F(co) + gz * F(si)), wide = gz * F(co) - gx * F(si), up = away * F(.84f / k.reach);
    F al = k.picture->read(k.picture->shade, (wide * F(1.15f) + up * F(k.lean * 1.4f)) * F(1 / k.swell), up);
    light = light * (F(1.f) - F(.97f) * smooth(F(.10f), F(.62f), al) * smooth(F(-.01f), F(.03f), away));
  }
  return light;
}

inline V3 board(const Kitchen& k, const View& v, F x, F y) {
  F Z = F(EYE) / vmax(F(HORIZON) - y, .02f), X = F(v.x) + (x - F(v.x)) * Z;
  F bent = noise(V3{X * F(.9f), Z * F(2.f), F(1.f)});
  F g = Z * F(9.f) + bent * F(2.4f), grain = noise(V3{X * F(1.1f), g * F(3.5f), F(5.f)}), fine = noise(V3{X * F(5.f), Z * F(150.f) + bent * F(20.f), F(8.f)}), pore = noise(V3{X * F(26.f), Z * F(210.f), F(4.f)});
  F ring = F(.5f) + F(.5f) * vsin(g * F(7.f) + grain * F(5.f));
  V3 wood = mix(V3{.165f, .085f, .058f}, V3{.32f, .185f, .115f}, ring * F(.55f) + fine * F(.45f)) * (F(.78f) + F(.44f) * grain);
  wood = wood * (F(1.f) - F(.45f) * smooth(F(.78f), F(.97f), pore) * smooth(F(.4f), F(.7f), fine));
  // knife scars: each cell of the board may carry one straight cut
  F cut(0.f), lip(0.f);
  for (int i = 0; i < 4; ++i) {
    float a = -.42f + .37f * i, co = std::cos(a), si = std::sin(a);
    F u = (X * F(co) + Z * F(2.f * si)) * F(2.1f + i * .7f) + F(i * 3.7f) + F(.8f) * noise(V3{X, Z * F(2.f), F(30.f + i)}), w = (Z * F(2.f * co) - X * F(si)) * F(5.2f + i) + F(i * 1.3f);
    F iu = vfloor(u), iw = vfloor(w);
    __m512i a_ = _mm512_cvtps_epi32(iu.v), b_ = _mm512_cvtps_epi32(iw.v);
    F h = hash3(a_, b_, _mm512_set1_epi32(40 + i)), e = hash3(a_, b_, _mm512_set1_epi32(70 + i));
    F d = w - iw - F(.2f) - F(.6f) * h - (u - iu) * F(.12f), run = smooth(F(0.f), F(.15f), u - iu) * smooth(F(1.f), F(.75f), u - iu) * smooth(F(.72f), F(.98f), e);
    cut = vmax(cut, vexp(-sq(d * F(70.f))) * run);
    lip = vmax(lip, vexp(-sq((d - F(.028f)) * F(70.f))) * run);
  }
  wood = wood * (F(1.f) - F(.62f) * cut);
  F sun = sunlight(k, X, Z), wash = F(.72f) + F(.5f) * noise(V3{X * F(1.3f) + F(k.t * .03f), Z * F(2.f), F(12.f)});
  F fall = F(.35f) + F(.75f) * smooth(F(-2.2f), F(1.1f), x - F(v.x)) ;
  V3 warm = mix(V3{1.75f, 1.02f, .55f}, V3{1.75f, .80f, .38f}, F(k.dusk));
  V3 c = wood * (V3{.13f, .075f, .24f} + warm * sun * wash * fall);
  c += warm * lip * sun * F(.07f);
  // the window lies on the oiled wood as a long bright smear
  F gx = x - F(v.x * .75f) - F(.62f), smear = vexp(-sq(gx * F(2.3f))) * (F(.15f) + F(.85f) * smooth(F(.35f), F(.75f), fine * F(.5f) + pore * F(.5f)));
  c += warm * smear * (F(.10f) + F(.55f) * sun) * F(.62f) * smooth(F(-1.5f), F(-.4f), y);
  F edge = smooth(F(2.05f), F(2.15f), Z);
  V3 rim = V3{.42f, .19f, .08f};
  c = mix(c, rim, smooth(F(1.98f), F(2.03f), Z) * (F(1.f) - edge));
  return mix(c, wall(k, v, x, vmin(y, F(-.28f))), edge);
}

/**
 * Half an onion with its cut face to us, its layers bent by a dull blade or parted by a sharp one, and later its blanket.
 *
 * What a sharp blade has opened stays open: while the steel is in it the halves lie against the steel, and when it leaves they
 * lean back until a fine slit is left, from the deepest place of the edge up to a notch in the outer skin.
 */
inline F onion(const Kitchen& k, F x, F y, V3& out) {
  F top = dome(clampf(x, -.975f, .975f)), qx = x, qy = F(BASE) + (y - F(BASE)) * F(1 / k.breath), C = top, rift(0.f), lips(0.f);
  const Blade& b = k.blade;
  if (b.sharp > .5f) {
    F h = qy - F(k.cut), side = sel(x < F(0.f), F(-1.f), F(1.f));
    F slit = (F(.0030f) + F(.0125f) * sq(sat(h * F(1 / .92f)))) * smooth(F(0.f), F(.10f), h) * F(1 + 3 * (k.breath - 1));
    rift = vmax(parting(b, y - F(b.tip)), slit);
    qx = x - side * rift * vexp(-vmax(vabs(x) - rift, 0.f) * F(1 / .55f));
    lips = vexp(-vmax(vabs(x) - rift, 0.f) * F(1 / .013f)) * smooth(F(0.f), F(.05f), h);
  } else if (k.dent > 0) {
    F ax = vabs(x), env = F(k.dent) * vexp(-(vsqrt(x * x + F(.0064f)) - F(.08f)) * F(1 / .23f)) - F(k.dent * .24f) * vexp(-sq((ax - F(.38f)) * F(5.f)));
    env += F(k.shake) * vsin(F(k.t * 47.f) + x * F(11.f)) * vexp(-sq((ax - F(.35f)) * F(4.f)));
    C = top - env;
    qy = qy + env * vexp(-vmax(C - y, 0.f) * F(1 / .34f));
  }
  F ux = qx * F(1 / WIDE), uy = (qy - F(BASE)) * F(1 / HIGH), rho = vsqrt(ux * ux + uy * uy);
  F th = vatan2(uy, ux), slow = F(.45f) * vsin(th * F(3.f) + rho * F(5.f) + F(.6f)) + F(.22f) * vsin(th * F(7.f) - rho * F(8.f) + F(2.f));
  F skin = rho + (noise(V3{th * F(4.f), F(1.f), F(6.f)}) - F(.5f)) * F(.012f) + lips * lips * F(.010f);
  F in = smooth(F(1.003f), F(.997f), skin) * smooth(F(BASE - .004f), F(BASE + .002f), y);
  F ex = ux / vmax(rho, 1e-3f), ey = uy / vmax(rho, 1e-3f), toSun = ux * F(.80f) + uy * F(.60f);
  F L = (F(1.f) - skin) * F(6.8f) + slow * F(.34f) * smooth(F(1.f), F(.8f), rho) * smooth(F(.05f), F(.45f), rho) + F(.20f) * vsin(rho * F(9.f)) * smooth(F(1.f), F(.85f), rho);
  F i = vfloor(L), f = L - i, n1 = F(1.f) - F(2.f) * f, nr = n1 * n1 * n1;
  F strand = noise(V3{th * F(70.f), rho * F(5.f), i * F(3.1f)}), wide = noise(V3{th * F(16.f), rho * F(3.f), i * F(1.7f)}), wet = noise(V3{qx * F(9.f), qy * F(9.f), i});
  Cells ce = cells(qx * F(58.f), qy * F(58.f));
  F age = sat(L * F(1 / 6.5f));
  V3 pulp = mix(V3{.98f, .97f, .80f}, V3{.46f, .74f, .24f}, age * age * F(.9f) + F(.06f));
  pulp = pulp * (F(.66f) + F(.24f) * strand + F(.24f) * wide) * (F(.90f) + F(.14f) * smooth(F(0.f), F(.25f), ce.wall));
  F back = vexp(-(F(1.f) - toSun) * F(1.55f));
  V3 light = mix(V3{.22f, .155f, .42f}, V3{1.42f, 1.02f, .56f}, sat(back * F(1.35f) - F(.06f)));
  F tilt = nr * (ex * F(.80f) + ey * F(.60f));
  V3 c = pulp * light * (F(.74f) + F(.46f) * tilt + F(.35f) * back);
  // the clear skins between the layers: a dark seam with a bright lip toward the sun
  F gap = vmin(f, F(1.f) - f) * F(1 / 6.8f);
  c = c * (F(1.f) - F(.60f) * vexp(-gap * F(210.f)));
  c += V3{1.35f, 1.12f, .72f} * vexp(-sq((f - F(.085f)) * F(26.f))) * (F(.05f) + F(.55f) * sat(ex * F(.80f) + ey * F(.60f))) * (F(.4f) + back);
  c += V3{.50f, .46f, .74f} * vexp(-sq((f - F(.91f)) * F(26.f))) * F(.16f) * sat(-ex + F(.3f));
  c += V3{1.6f, 1.3f, .95f} * pw(smooth(F(.45f), F(.95f), wet * F(.6f) + strand * F(.4f)), 3) * F(1.1f) * (F(.15f) + back);
  // under a dull edge the first layer turns sour
  F press = vexp(-(sq(x * F(3.4f)) + sq((y - C) * F(4.6f)))) * F(k.sour);
  c = mix(c, c * V3{.86f, 1.42f, .12f} + V3{.16f, .24f, .0f}, sat(press));
  F lip = F(1.f) - skin;
  c += V3{2.3f, 1.35f, .55f} * vexp(-sq((lip - F(.006f)) * F(150.f))) * (F(.16f) + sat(ex * F(.80f) + ey * F(.60f)));
  c += V3{.30f, .34f, .62f} * vexp(-sq((lip - F(.006f)) * F(120.f))) * sat(-ex) * F(.5f);
  F husk = smooth(F(.026f), F(.018f), lip + (wide - F(.5f)) * F(.006f));
  c = mix(c, V3{.62f, .23f, .070f} * (F(.35f) + F(.8f) * wide) * (V3{.45f, .30f, .50f} + light * F(.9f)) + V3{2.3f, 1.20f, .40f} * vexp(-sq((lip - F(.004f)) * F(190.f))) * (F(.12f) + sat(ex * F(.80f) + ey * F(.60f))), husk);
  if (k.cut < 4) {
    // the slit: shade at its lips, the wall that faces the sun lit warm, the other one glowing a little from behind, a dark inside, and no light where the steel still lies
    F deep = smooth(F(0.f), F(.06f), qy - F(k.cut)), off = vabs(x) - rift, open = smooth(F(.0014f), F(-.0014f), off) * deep, high = F(.35f) + F(.65f) * sat((qy - F(BASE)) * F(1 / HIGH));
    c = c * (F(1.f) - F(.30f) * lips);
    c += V3{2.1f, 1.22f, .50f} * vexp(-sq((off - F(.0045f)) * F(230.f))) * deep * high * sel(x < F(0.f), F(1.f), F(.42f)) * smooth(F(.004f), F(.04f), outside(b, x, y));
    c = mix(c, V3{.030f, .013f, .022f} + V3{.10f, .045f, .015f} * sat(-x / vmax(rift, .002f)) * high, open);
    in = in * (F(1.f) - open * smooth(F(BASE + HIGH - .050f), F(BASE + HIGH - .034f), qy));
  }
  F hug = outside(b, x, y);
  c = c * (F(1.f) - F(b.tip < 4 ? .62f : 0.f) * vexp(-vmax(hug, 0.f) * F(15.f)));
  c = c * (F(.38f) + F(.62f) * smooth(F(0.f), F(.17f), y - F(BASE)));
  if (k.peel >= 0) {
    // the papery peel: ribs that meet at the crown, thin enough for the sun to come through
    qx = x; ux = x * F(1 / WIDE); rho = vsqrt(ux * ux + uy * uy); ex = ux / vmax(rho, 1e-3f); ey = uy / vmax(rho, 1e-3f); th = vatan2(uy, ux);
    F lift = F(.05f) * vsin(qy * F(8.f) + F(1.f)) + F(.024f) * vsin(qy * F(21.f) + F(k.t * 1.3f)), hem = F(1.30f - 1.62f * k.peel) + lift + (qy - F(BASE)) * F(.30f);
    F on = smooth(hem - F(.003f), hem + F(.003f), qx), rim = rho - F(.022f) - F(.012f) * vsin(th * F(9.f)), body = smooth(F(1.004f), F(.996f), rim) * smooth(F(BASE - .004f), F(BASE + .002f), y);
    c = c * (F(1.f) - F(.66f) * vexp(-vmax(hem - qx, 0.f) * F(13.f)));
    F m = ux / vsqrt(vmax(F(1.06f) - uy * uy, .02f)), rib = noise(V3{m * F(17.f), uy * F(1.2f), F(3.f)}), vein = noise(V3{m * F(74.f), uy * F(2.6f), F(5.f)}), crumple = noise(V3{ux * F(6.f), uy * F(6.f), F(8.f)});
    F line = pw(vein, 3);
    V3 paper = mix(V3{.36f, .115f, .050f}, V3{.70f, .34f, .145f}, rib * F(.7f) + crumple * F(.5f)) * (F(1.f) - F(.62f) * line) * (F(.80f) + F(.4f) * noise(V3{ux * F(60.f), uy * F(60.f), F(2.f)}));
    F nz = vsqrt(vmax(F(1.f) - rho * rho, 0.f)), face = sat(ux * F(.62f) + uy * F(.42f) + nz * F(.20f) + (rib - F(.5f)) * F(.7f) + (crumple - F(.5f)) * F(.5f));
    V3 p = paper * (V3{.20f, .12f, .26f} + V3{1.55f, 1.0f, .62f} * face + V3{1.2f, .8f, .4f} * back * F(.45f));
    p += V3{1.5f, .95f, .5f} * pw(sat(face * F(.72f) + rib * F(.35f)), 14) * F(.20f);
    p += V3{1.9f, 1.05f, .42f} * vexp(-sq((F(1.f) - rim - F(.008f)) * F(110.f))) * sat(ex * F(.80f) + ey * F(.60f)) * F(.9f);
    p += V3{1.5f, .92f, .45f} * vexp(-sq((qx - hem - F(.008f)) * F(130.f))) * F(.55f);
    p = p * (F(.62f) + F(.38f) * smooth(F(.008f), F(.045f), qx - hem)) * (F(.42f) + F(.58f) * smooth(F(0.f), F(.17f), y - F(BASE)));
    c = mix(c, p, on);
    in = mix(in, body, on);
  }
  out = c;
  return in;
}

/** A water stone on the bare maple, and the knife that is drawn along it. */
inline V3 whetstone(const Kitchen& k, F x, F y, V3 c) {
  F lx = x - F(STONE), top = F(-.395f), n = noise(V3{lx * F(190.f), y * F(190.f), F(2.f)}) * F(.6f) + noise(V3{lx * F(70.f), y * F(70.f), F(3.f)}) * F(.4f), big = fbm(V3{lx * F(3.f), y * F(5.f), F(4.f)});
  // it stands: a dark line where stone and wood meet, and a breath of shade around it
  F foot = F(-.632f) + F(.0025f) * noise(V3{lx * F(23.f), F(1.f), F(7.f)}), aside = vmax(vabs(lx) - F(SLAB), 0.f), below = vmax(foot - y, 0.f);
  c = c * (F(1.f) - (F(.80f) * vexp(-below * F(75.f)) + F(.18f) * vexp(-below * F(16.f))) * vexp(-aside * F(30.f)) * smooth(F(-.52f), F(-.60f), y));
  F ends = smooth(F(SLAB), F(SLAB - .005f), vabs(lx)), front = ends * smooth(foot - F(.002f), foot + F(.002f), y) * smooth(top, top - F(.004f), y);
  V3 clay = mix(V3{.13f, .13f, .24f}, V3{.62f, .34f, .20f}, sat(lx * F(.45f) + F(.45f))) * (F(.30f) + F(.30f) * n + F(.40f) * big) * (F(.42f) + F(.58f) * smooth(F(-.635f), F(-.47f), y));
  c = mix(c, clay, front);
  F back = smooth(F(-.350f), F(-.354f), y) * smooth(top - F(.004f), top, y) * smooth(F(.85f), F(.845f), vabs(lx));
  F wet = smooth(F(.35f), F(.6f), noise(V3{lx * F(3.f), y * F(30.f), F(6.f)}));
  V3 face = V3{.24f, .20f, .24f} * (F(.6f) + F(.5f) * n) + V3{1.7f, .92f, .42f} * wet * sat(lx * F(.6f) + F(.62f)) * F(.62f);
  // the knife: u runs from its point to its heel, w from its edge to its spine
  float a = -.010f, co = std::cos(a), si = std::sin(a);
  F px = lx - F(k.knife), py = y - F(-.374f), u = px * F(co) + py * F(si), w = py * F(co) - px * F(si);
  F reach = vexp(-sq(vmax(vabs(u - F(1.f)) - F(.95f), 0.f) * F(12.f)));
  face = face * (F(1.f) - F(.75f) * reach * vexp(-vabs(w + F(.012f)) * F(70.f)));
  c = mix(c, face, back);
  F belly = F(.34f) * pw(sat(F(1.f) - u * F(1 / .85f)), 2) * smooth(F(-.05f), F(.05f), u + F(.05f)), spine = F(.43f) - F(.12f) * pw(sat(F(1.f) - u * F(1 / 1.3f)), 2);
  F steelIn = smooth(belly - F(.002f), belly + F(.002f), w) * smooth(spine + F(.002f), spine - F(.002f), w) * smooth(F(-.004f), F(0.f), u) * smooth(F(2.06f), F(2.056f), u);
  F h = (w - belly) / vmax(spine - belly, 1e-3f), brush = noise(V3{u * F(1.5f), w * F(170.f), F(3.f)}) * F(.6f) + noise(V3{u * F(5.f), w * F(420.f), F(6.f)}) * F(.4f);
  V3 s = mix(V3{.035f, .065f, .15f}, V3{.13f, .22f, .42f}, h) * (F(.4f) + F(1.f) * brush);
  s += V3{1.25f, .60f, .24f} * vexp(-sq((u * F(.55f) + h * F(.35f) - F(.95f + .35f * k.knife)) * F(2.6f))) * (F(.25f) + F(.6f) * brush);
  F ground = smooth(F(.092f), F(.086f), w - belly);
  s = mix(s, V3{.26f, .37f, .55f} * (F(.55f) + F(.6f) * brush), ground);
  s += V3{.8f, .9f, 1.05f} * vexp(-sq((w - belly - F(.089f)) * F(260.f))) * F(.5f);
  s += V3{1.6f, 1.8f, 2.f} * vexp(-sq((w - belly - F(.004f)) * F(220.f))) * F(.7f);
  if (k.glint >= 0) s += V3{3.f, 3.2f, 3.4f} * vexp(-sq((u - F(k.glint)) * F(9.f)) - (w - belly) * F(12.f)) * F(.9f + k.flare);
  c = mix(c, s, steelIn);
  F haft = smooth(F(2.02f), F(2.03f), u) * smooth(F(3.3f), F(3.2f), u) * smooth(F(.145f), F(.140f), vabs(w - F(.265f) - F(.02f) * vsin(u * F(3.f)))), round = (w - F(.265f)) * F(1 / .145f);
  V3 wood = mix(V3{.10f, .030f, .025f}, V3{.26f, .09f, .045f}, noise(V3{u * F(3.f), w * F(60.f), F(1.f)})) * (F(.35f) + F(.9f) * sat(round * F(.6f) + F(.5f)));
  wood += V3{1.4f, .75f, .35f} * vexp(-sq((round - F(.55f)) * F(5.f))) * F(.45f);
  for (float r : {2.25f, 2.65f}) wood = mix(wood, V3{.9f, .85f, .75f}, smooth(F(.028f), F(.024f), vsqrt(sq(u - F(r)) + sq(w - F(.265f)))));
  return mix(c, wood, haft);
}

inline V3 outdoors(const Kitchen& k, const View& v, F x, F y) {
  M sky = y > F(HORIZON - .16f);
  V3 c = sky == 0xffff ? wall(k, v, x, y) : board(k, v, x, y);
  if (sky != 0xffff && sky) c = sel(sky, sel(y > F(HORIZON - .17f), wall(k, v, x, y), c), c);
  if (k.stone) return whetstone(k, x, y, c);
  // sunbeams through the dust
  F bx = x - F(.83f * v.x), across = (y - F(.45f)) * F(.93f) - (bx - F(.62f)) * F(.42f), along = F(.62f) - bx;
  F ray = noise(V3{across * F(6.f), F(k.t * .06f), F(2.f)}) * F(.6f) + noise(V3{across * F(15.f), F(k.t * .09f), F(5.f)}) * F(.4f);
  F beam = smooth(F(.62f), F(.25f), vabs(across)) * smooth(F(-.2f), F(.5f), along) * vexp(-vmax(along, 0.f) * F(.55f)) * smooth(F(.25f), F(.75f), ray) * smooth(F(-.9f), F(-.2f), y);
  c += V3{1.f, .46f, .17f} * beam * F(.20f);
  V3 o;
  M near = vabs(x) < F(1.12f);
  if (near) { F a = onion(k, x, y, o); c = mix(c, o, sel(near, a, F(0.f))); }
  if (k.carrot) {
    float co = std::cos(k.lean), si = std::sin(k.lean);
    F lx = x - F(CARROT), h = y - F(BASE), px = (lx * F(co) - h * F(si)) * F(1 / k.swell), py = (h * F(co) + lx * F(si)) * F(1 / k.swell);
    c = c * (F(1.f) - F(.75f) * vexp(-(sq(lx * F(17.f)) + sq((y - F(BASE - .008f)) * F(60.f)))));
    const Picture& p = *k.picture;
    F a = p.read(p.a, px, py);
    if (a > F(0.f)) c = mix(c, V3{p.read(p.r, px, py), p.read(p.g, px, py), p.read(p.b, px, py)} * (F(1.f) / vmax(a, .05f)), a);
  }
  if (k.blade.tip < 4) c = mix(c, steel(k.blade, x, y), smooth(F(.002f), F(-.002f), outside(k.blade, x, y)));
  if (k.mist >= 0) {
    // the sting climbs like gun smoke, bent by a slow draft
    float grow = 1 - std::exp(-k.mist * 1.5f);
    F up = y - F(.10f), lean = F(.13f) + F(.30f) * up * up + F(.05f) * vsin(up * F(5.f) - F(k.mist * 2.2f)), side = (x - lean) / (F(.13f) + up * F(.44f + .10f * grow));
    V3 q{x * F(2.4f) - lean * F(1.5f), up * F(1.9f) - F(k.mist * .75f), F(k.mist * .33f)};
    F warp = fbm(q * F(.9f)), smoke = fbm(V3{q.x + warp * F(1.6f), q.y + warp * F(.9f), q.z + F(4.f)});
    F body = smooth(F(.36f), F(.66f), smoke) * smooth(F(1.25f), F(.2f), vabs(side)) * smooth(F(1.75f * grow), F(1.75f * grow - .7f), up) * smooth(F(.0f), F(.34f), up);
    c = mix(c, mix(V3{.16f, .22f, .035f}, V3{.95f, 1.12f, .26f}, smooth(F(.42f), F(.74f), smoke) * (F(.45f) + F(.9f) * beam) + F(.12f)), sat(body * F(.60f)));
  }
  return c;
}
