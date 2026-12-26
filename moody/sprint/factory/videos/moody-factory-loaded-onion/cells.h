/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The set inside one onion layer: a skin above, a skin below, and four rows of juicy cells between them.
 *
 * Nothing here is simulated. The skin's outline under the blade is a curve, and the cells are drawn in the resting layer and
 * looked up through a map that keeps every column's area: where the layer is pressed to half its height its cells grow twice as
 * wide, so they flatten and shove their neighbors aside. A sharp blade uses a second map that parts the layer to both sides.
 */
#pragma once
#include "frame.h"

constexpr float SKY = .42f, TALL = 1.57f, FLOOR = SKY - TALL, ROW = TALL / 4, COL = .45f, THICK = .042f;
constexpr int SPAN = 1024;
constexpr float REACH = 3.2f;
constexpr float LX = .62f, LY = .78f;

/** A blade seen from its point, as a ship's bow is: a round tip of radius `round` and two flanks that open by `open` per unit of height. */
struct Blade {
  float x = 0, tip = 9, round = .16f, open = .25f, slide = 9, sharp = 0, scale = 1;
  float co() const { return 1 / std::sqrt(1 + open * open); }
  float si() const { return open * co(); }
};
inline F outside(const Blade& b, F x, F y) {
  F px = vabs(x - F(b.x)), py = y - F(b.tip + b.round);
  F line = px * F(b.co()) - py * F(b.si()) - F(b.round), arc = vsqrt(px * px + py * py) - F(b.round);
  return sel(px * F(b.si()) + py * F(b.co()) > F(0.f), line, arc);
}
inline F halfwide(const Blade& b, F h) {
  F arc = vsqrt(sq(F(b.round)) - sq(F(b.round) - vmin(h, F(b.round)))), line = F(b.round / b.co()) + (h - F(b.round)) * F(b.open);
  return sel(h > F(b.round * (1 - b.si())), line, sel(h > F(0.f), arc, F(0.f)));
}

/**
 * How far a sharp blade moves what it parts, at a height over its point: nothing at the point itself, and the wedge's own width a
 * little above it. The wedge starts with the width of its tip, and a shift that starts with it would be a step in every wall.
 */
inline F parting(const Blade& b, F h) { return halfwide(b, h) * smooth(F(0.f), F(.14f), h); }

/** Steel: the left flank answers the cold room, the right one the low sun, and the edge between them is a worn band or a bright hair. */
inline V3 steel(const Blade& b, F x, F y) {
  F h = (y - F(b.tip)) * F(1 / b.scale), s = clampf((x - F(b.x)) / vmax(halfwide(b, y - F(b.tip)), 1e-3f), -1.f, 1.f);
  float w = b.sharp > .5f ? .0006f : .09f;
  F n = s / vsqrt(s * s + F(w));
  F brush = noise(V3{s * F(46.f), h * F(1.3f), F(3.f)}) * F(.55f) + noise(V3{s * F(170.f), h * F(2.6f), F(9.f)}) * F(.45f);
  F sheen = noise(V3{h * F(1.15f) + s * F(.5f), F(b.slide * .6f), F(11.f)});
  F far = vabs(s), bevel = smooth(F(.60f), F(.63f), far);
  V3 cold = mix(V3{.060f, .125f, .27f}, V3{.014f, .028f, .080f}, bevel) * (F(.45f) + F(1.1f) * brush) * (F(.45f) + F(1.3f) * sheen);
  cold += V3{.10f, .22f, .46f} * vexp(-sq((far - F(.50f)) * F(6.f))) * F(.8f) * sheen;
  V3 warm = mix(V3{.36f, .19f, .16f}, V3{.055f, .036f, .075f}, bevel) * (F(.30f) + F(1.2f) * brush) * (F(.35f) + F(1.3f) * sheen);
  warm += V3{2.6f, 1.15f, .36f} * vexp(-sq((far - F(.985f)) * F(20.f)));
  V3 c = mix(cold, warm, sat(n * F(.5f) + F(.5f)));
  c += V3{.35f, .5f, .75f} * vexp(-sq((far - F(.615f)) * F(70.f))) * F(.35f);
  if (b.sharp > .5f) c += V3{1.2f, 1.45f, 1.7f} * vexp(-sq(s * F(26.f))) * F(1.2f);
  else {
    F worn = fbm(V3{s * F(5.f), h * F(9.f), F(5.f)}) * F(.75f) + noise(V3{s * F(90.f), h * F(5.f), F(1.f)}) * F(.35f);
    c += V3{.36f, .46f, .64f} * vexp(-sq((s - F(.05f)) * F(4.2f))) * (F(.22f) + F(.62f) * worn * worn);
  }
  F tip = vexp(-h * F(3.4f));
  c += V3{.34f, .40f, .20f} * tip * (F(.45f) + F(.55f) * vabs(s)) * F(.8f);
  c += V3{.9f, 1.05f, 1.25f} * vexp(-sq((h - F(b.slide) + s * F(.16f)) * F(11.f))) * (F(.05f) + brush * F(.7f)) * F(.62f);
  return c;
}

/** One state of the layer: how deep a blunt blade dents it, or how deep a sharp one parts it, and what each cell went through. */
struct Layer {
  Blade blade;
  float t = 0, dent = 0, bulge = 0, shake = 0, tear = 0, gape = 0, spent = 0, wobble = 1;
  float roof[SPAN], ground[SPAN], rest[SPAN], acid[64 * 8];

  float roofAt(float x) const {
    float d = std::abs(x - blade.x), y = SKY;
    if (blade.sharp < .5f) {
      float s = std::sqrt(d * d + .0025f) - .05f;
      y -= dent * std::exp(-s / .30f);
      y += bulge * (bell((d - .56f) / .25f) + .25f * bell((d - 1.05f) / .3f));
      y += shake * std::sin(t * 47 + x * 9) * bell((d - .55f) / .4f);
      float h = y - blade.tip, arc = blade.round;
      float w = h < arc * (1 - blade.si()) ? std::sqrt(std::max(0.f, arc * arc - (arc - std::max(h, 0.f)) * (arc - std::max(h, 0.f)))) : arc / blade.co() + (h - arc) * blade.open;
      if (d < w || d < .02f) {  // the skin lies against the steel, never through it
        float up = d < arc * blade.co() ? blade.tip + arc - std::sqrt(std::max(0.f, arc * arc - d * d)) : blade.tip + arc + (d - arc / blade.co()) / blade.open;
        y = std::min(y, up);
      }
    } else y -= dent * std::exp(-d / .10f);
    return y + .006f * std::sin(t * 2.1f + x * 5) * wobble;
  }
  void set() {
    float sum = 0, at0 = 0;
    for (int i = 0; i < SPAN; ++i) {
      float x = blade.x + (i + .5f) / SPAN * 2 * REACH - REACH;
      roof[i] = roofAt(x);
      ground[i] = FLOOR - .10f * dent * bell((x - blade.x) / .7f) * (1 - blade.sharp);
      float tall = (roof[i] - ground[i]) / TALL;
      sum += tall * 2 * REACH / SPAN;
      rest[i] = sum;
      if (i == SPAN / 2) at0 = sum;
    }
    for (float& r : rest) r += blade.x - at0;
    for (int j = 0; j < 8; ++j)
      for (int i = 0; i < 64; ++i) {
        float cx = (i - 32 + .5f + .5f * (j & 1)) * COL;
        int k = int(std::lower_bound(rest, rest + SPAN, cx) - rest);
        k = std::clamp(k, 0, SPAN - 1);
        float press = 0;
        for (int o : {-34, -17, 0, 17, 34}) { int q = std::clamp(k + o, 0, SPAN - 1); press = std::max(press, 1 - (roof[q] - ground[q]) / TALL); }
        float need = .20f + .09f * rnd(i, j) + .030f * (3 - (j & 3));
        acid[j * 64 + i] = blade.sharp > .5f || j > 3 ? 0.f : clamp01((press - need) / .10f) * (1 - .55f * spent);
      }
  }
  F look(const float* table, F x) const {
    F u = clampf((x - F(blade.x) + F(REACH)) * F(SPAN / (2 * REACH)) - F(.5f), 0.f, SPAN - 2.f), i = vfloor(u);
    __m512i k = _mm512_cvttps_epi32(i.v);
    F a = _mm512_i32gather_ps(k, table, 4), b = _mm512_i32gather_ps(_mm512_add_epi32(k, _mm512_set1_epi32(1)), table, 4);
    return mix(a, b, u - i);
  }
};

/** The cell a resting place lies in: the distance to its rounded wall, the way that wall faces, and how sour it is. */
struct Cell { F wall, nx, ny, acid, id, ox, oy; };
inline Cell cellAt(const Layer& l, F x, F y, int first) {
  F row = vfloor((y - F(FLOOR)) * F(1 / ROW)), dx[9], dy[9], d2[9], best(99.f), id(0.f), acid(0.f), bx(0.f), by(0.f);
  int n = 0;
  for (int j = -1; j <= 1; ++j) {
    F r = row + F(float(j)), odd = r - F(2.f) * vfloor(r * F(.5f));
    M none = (r < F(-.5f)) | (r > F(3.5f));
    F base = vfloor(x * F(1 / COL) - F(.5f) * odd);
    for (int i = -1; i <= 1; ++i) {
      F c = base + F(float(i));
      __m512i ci = _mm512_cvtps_epi32(c.v), ri = _mm512_cvtps_epi32(r.v);
      F h = hash3(ci, ri, _mm512_set1_epi32(5 + first)), g = hash3(ci, ri, _mm512_set1_epi32(17 + first));
      F cx = (c + F(.5f) + F(.5f) * odd + (h - F(.5f)) * F(.30f)) * F(COL) + vsin(F(l.t * 2.6f) + h * F(6.28f)) * F(.015f * l.wobble);
      F cy = (r + F(.5f) + (g - F(.5f)) * F(.24f)) * F(ROW) + F(FLOOR) + vsin(F(l.t * 3.1f) + g * F(6.28f)) * F(.013f * l.wobble);
      F ox = cx - x, oy = cy - y, q = sel(none, F(50.f), ox * ox + oy * oy);
      dx[n] = ox; dy[n] = oy; d2[n] = q; ++n;
      M near = q < best;
      __m512i at = _mm512_add_epi32(_mm512_and_epi32(_mm512_add_epi32(ci, _mm512_set1_epi32(32)), _mm512_set1_epi32(63)), _mm512_slli_epi32(_mm512_and_epi32(_mm512_add_epi32(ri, _mm512_set1_epi32(first)), _mm512_set1_epi32(7)), 6));
      acid = sel(near, F(_mm512_i32gather_ps(at, l.acid, 4)), acid);
      id = sel(near, h, id); bx = sel(near, ox, bx); by = sel(near, oy, by); best = vmin(best, q);
    }
  }
  const float k = .026f;
  F sum(0.f), nx(0.f), ny(0.f);
  auto wall = [&](F d, F ux, F uy) { F w = vexp(-d * F(1 / k)); sum += w; nx += ux * w; ny += uy * w; };
  for (int i = 0; i < 9; ++i) {
    F ux = dx[i] - bx, uy = dy[i] - by, len2 = ux * ux + uy * uy;
    M self = len2 < F(1e-7f);
    F inv = F(1.f) / vsqrt(vmax(len2, 1e-7f)), d = (d2[i] - best) * F(.5f) * inv;
    wall(sel(self, F(9.f), d), ux * inv, uy * inv);
  }
  wall(F(SKY) - y, 0.f, 1.f);
  wall(y - F(FLOOR), 0.f, -1.f);
  F inv = F(1.f) / vmax(vsqrt(nx * nx + ny * ny), 1e-6f), lin = F(1.f) / vmax(sum, 1e-9f);
  // log of the sum by its exponent and a short series: the wall of a smooth union
  F e = _mm512_getexp_ps(sum.v), m = _mm512_getmant_ps(sum.v, _MM_MANT_NORM_1_2, _MM_MANT_SIGN_zero), z = m - F(1.f);
  F log2 = e + z * (F(1.4249f) + z * (F(-.5889f) + z * F(.1640f)));
  F soft = sat(vsqrt(nx * nx + ny * ny) * lin);
  return {-log2 * F(.6931f * k), nx * inv * soft, ny * inv * soft, acid, id, -bx, -by};
}

/** The light that has come through the skin and stands in the juice. */
inline V3 juice(F x, F y) {
  F up = vexp(-vmax(F(SKY + .1f) - y, 0.f) * F(1.05f)), side = vexp(-sq((x - F(.85f)) * F(.85f)));
  V3 c = mix(V3{.095f, .065f, .20f}, V3{.66f, .74f, .50f}, sat(up * F(.95f) + side * F(.20f)));
  return c + V3{1.05f, .62f, .24f} * up * up * (F(.16f) + F(1.0f) * side);
}
/** One cell as a balloon of water: it turns the light behind it upside down, darkens at its wall, and wears the window as a highlight. */
inline V3 balloon(const Cell& c, F x, F y, F dim) {
  F u = sat((c.wall - F(.008f)) * F(1 / .185f)), k = F(1.f) - u, nx = c.nx * k, ny = c.ny * k, nz = vsqrt(F(1.f) - k * k);
  V3 through = juice(x - nx * F(.70f), y - ny * F(.85f));
  F toL = nx * F(LX) + ny * F(LY), across = nx * F(LY) - ny * F(LX);
  V3 tint = mix(V3{.99f, 1.05f, .82f} * (F(.86f) + F(.28f) * c.id), V3{1.05f, 1.42f, .045f}, c.acid);
  F speck = noise(V3{x * F(31.f), y * F(31.f), c.id * F(40.f)});
  V3 col = through * tint * (F(.22f) + F(.86f) * nz * nz) * (F(.88f) + F(.24f) * speck);
  col += tint * V3{.95f, .92f, .66f} * pw(sat(-toL * F(1.12f)), 3) * (F(.62f) + F(.35f) * c.acid) * sat(nz * F(2.2f)) * (F(.45f) + juice(x, y).y);
  col += tint * V3{.50f, .52f, .42f} * pw(sat(toL), 6) * F(.75f);
  col += tint * F(.05f) * c.acid;
  F hx = c.ox - F(.052f) + c.oy * F(.22f), hy = c.oy - F(.092f) + c.ox * F(.30f), ax = vabs(hx), ay = vabs(hy);
  F pane = smooth(F(.036f), F(.028f), ax) * smooth(F(.027f), F(.020f), ay) * smooth(F(.0010f), F(.0045f), ax) * smooth(F(.0010f), F(.0045f), ay) * smooth(F(.02f), F(.045f), c.wall);
  col += V3{2.0f, 1.55f, .95f} * pane * (F(.35f) + juice(x, y).x);
  col += V3{.9f, .75f, .5f} * vexp(-(sq(hx) + sq(hy)) * F(420.f)) * F(.22f);
  F nucleus = smooth(F(.034f), F(.024f), vsqrt(sq(c.ox + F(.035f)) + sq(c.oy + F(.030f)))) * sat(u * F(3.f));
  col = mix(col, col * V3{.72f, .80f, .70f}, nucleus * F(.55f));
  V3 gap = V3{.018f, .022f, .030f} + juice(x, y) * F(.085f);
  F in = smooth(F(.002f), F(.010f), c.wall);
  col += tint * V3{.7f, .75f, .55f} * vexp(-sq((c.wall - F(.0125f)) * F(260.f))) * (F(.20f) + F(.55f) * sat(F(.4f) + toL));
  return mix(gap, col, in) * dim;
}

/** Air over the skin: the kitchen, far out of focus. */
inline V3 haze(F x, F y, float t) {
  F d = vsqrt(sq(x - F(.95f)) + sq(y - F(1.25f)));
  V3 c = mix(V3{.030f, .013f, .055f}, V3{.13f, .040f, .085f}, sat(y * F(.35f) + F(.25f)));
  c += V3{1.35f, .50f, .13f} * vexp(-d * F(1.75f));
  static const float disc[7][4] = {{-.72f, 1.35f, .20f, .10f}, {-.38f, 1.02f, .12f, .07f}, {.42f, 1.52f, .25f, .22f}, {.84f, .92f, .21f, .26f}, {-.92f, .82f, .16f, .06f}, {.55f, .98f, .11f, .13f}, {.98f, 1.55f, .27f, .24f}};
  for (auto& b : disc) {
    F r = vsqrt(sq(x - F(b[0] + .012f * std::sin(t * .7f + b[2] * 40))) + sq(y - F(b[1] + .01f * std::cos(t * .6f + b[0] * 9))));
    c += V3{1.f, .45f, .15f} * F(b[3]) * smooth(F(b[2]), F(b[2] - .045f), r) * (F(.75f) + F(.5f) * smooth(F(b[2] * .5f), F(b[2]), r));
  }
  return c;
}

/** Where the tear runs on the outer skin, as a height over the skin's front edge. */
inline F seam(F x) { return F(.125f) + (noise(V3{x * F(11.f), F(2.f), F(1.f)}) - F(.5f)) * F(.075f) + (noise(V3{x * F(37.f), F(5.f), F(1.f)}) - F(.5f)) * F(.026f) + (noise(V3{x * F(110.f), F(5.f), F(4.f)}) - F(.5f)) * F(.009f); }

/** The whole inside set at one place. */
inline V3 inside(const Layer& l, F x, F y) {
  const Blade& b = l.blade;
  F out = outside(b, x, y), roof = l.look(l.roof, x), low = l.look(l.ground, x), qx, qy;
  if (b.sharp > .5f) {
    F d = x - F(b.x), w = parting(b, y - F(b.tip)), side = sel(d < F(0.f), F(-1.f), F(1.f));
    qx = x - side * w * vexp(-vmax(vabs(d) - w, 0.f) * F(1 / .75f));
    qy = y + (F(SKY) - roof) * vexp(-vmax(roof - y, 0.f) * F(1 / .15f));  // the dent under the point dies away with depth
  } else {
    F v = (y - low) / (roof - low), press = sat(F(1.f) - (roof - low) * F(1 / TALL));
    v = v + (v * v - v) * press * F(.55f);
    qx = l.look(l.rest, x);
    qy = F(FLOOR) + v * F(TALL);
  }
  F over = y - roof, under = low - y;
  V3 col = balloon(cellAt(l, qx, qy, 0), x, y, F(1.f));

  // the layer beneath, seen through its own skin
  M below = under > F(0.f);
  if (below) {
    F yy = qy + F(FLOOR) * F(0.f) + F(TALL + .14f) + (b.sharp > .5f ? F(0.f) : F(0.f));
    F deep = sel(below, F(SKY) - (under - F(.14f)), yy);
    V3 next = balloon(cellAt(l, x * F(.93f) + F(4.1f), deep, 4), x, y + F(.35f), F(.34f)) * V3{.95f, .72f, 1.55f};
    F skin = smooth(F(.14f), F(.125f), under);
    F fold = noise(V3{x * F(9.f), under * F(70.f), F(4.f)}) * F(.6f) + noise(V3{x * F(50.f), under * F(160.f), F(4.f)}) * F(.4f);
    V3 film = V3{.13f, .105f, .20f} * (F(.25f) + fold) + V3{.75f, .66f, .42f} * vexp(-sq((under - F(.012f)) * F(120.f))) * F(.7f);
    col = sel(below, mix(next, film, skin), col);
  }
  // the skin seen from the front, then its outer face going back, then the air
  M above = over > F(0.f);
  if (above) {
    F back = F(.255f) + (F(SKY) - roof) * F(.10f), far = sat(over / back);
    F cell = noise(V3{x * F(7.f) + over * F(10.f), over * F(75.f), F(7.f)}), fine = noise(V3{x * F(40.f), over * F(190.f), F(2.f)});
    F lit = F(.25f) + F(.75f) * smooth(F(-.9f), F(.9f), x);
    V3 face = mix(V3{.27f, .30f, .19f}, V3{.85f, .46f, .19f}, far) * lit * (F(.25f) + F(.60f) * cell + F(.45f) * fine);
    face += V3{1.5f, 1.05f, .55f} * pw(cell, 6) * F(1.6f) * lit;
    F tight = vexp(-sq((x - F(b.x)) * F(2.f))) * F(l.dent);
    face = mix(face, face * V3{.85f, 1.2f, .25f}, sat(tight * F(1.1f)));
    F ax = x - F(b.x);
    if (b.sharp < .5f) face = face * (F(1.f) - F(.72f) * vexp(-vmax(out, 0.f) * F(13.f)));
    else face = face * (F(1.f) - F(.55f) * vexp(-vmax(out, 0.f) * F(26.f)));
    face += V3{1.6f, .95f, .42f} * vexp(-sq((far - F(.97f)) * F(17.f))) * lit;
    if (l.tear > 0) {
      F from = ax - F(.17f), len(.70f * l.tear), inTear = smooth(F(0.f), F(.03f), from) * smooth(len, len * F(.80f), from);
      F mid = F(1.f) - sq(sat(from / len) * F(2.f) - F(1.f));
      F d = vabs(over - seam(x)) , wide = inTear * (F(.0042f + .0060f * l.tear) * (F(.55f) + F(.9f) * noise(V3{x * F(26.f), F(8.f), F(3.f)})) + F(.050f * l.gape) * mid);
      face = mix(face, V3{.03f, .035f, .01f}, sat(vexp(-vmax(d - wide * F(1.5f), 0.f) * F(130.f)) * inTear) * F(.85f));
      F in = smooth(wide + F(.0025f), wide * F(.7f), d) * sel(inTear > F(.02f), F(1.f), F(0.f));
      face = mix(face, V3{1.35f, 1.75f, .10f} * (F(.7f) + F(.8f) * l.gape), in);
      face += V3{.45f, .62f, .03f} * vexp(-d * F(24.f)) * inTear * F(.55f + .8f * l.gape);
    }
    V3 film = V3{.52f, .55f, .38f} * (F(.45f) + F(.5f) * fine) + V3{1.5f, 1.2f, .7f} * vexp(-sq((over - F(THICK * .82f)) * F(150.f))) * lit + V3{.5f, .6f, .4f} * vexp(-sq((over - F(.006f)) * F(260.f)));
    film = mix(film, film * V3{.95f, 1.35f, .2f}, sat(tight * F(1.2f)));
    V3 c = mix(film, face, smooth(F(THICK - .003f), F(THICK + .003f), over));
    c = mix(c, haze(x, y, l.t), smooth(back - F(.004f), back + F(.006f), over));
    col = sel(above, c, col);
  }
  // shade that the steel throws on what it presses, and its cold light on the cut
  F hug = vexp(-vmax(out, 0.f) * F(b.sharp > .5f ? 34.f : 17.f)) * smooth(F(.10f), F(-.05f), over);
  col = col * (F(1.f) - F(b.sharp > .5f ? .35f : .50f) * hug);
  if (b.sharp > .5f) col += V3{.55f, .75f, .85f} * vexp(-sq((out - F(.012f)) * F(120.f))) * smooth(F(.02f), F(-.05f), over) * smooth(F(b.tip - .02f), F(b.tip + .05f), y) * F(.7f);
  F aa = smooth(F(.003f), F(-.003f), out);
  return mix(col, steel(b, x, y), aa);
}
