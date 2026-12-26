/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The night, the hill, the crooked house with its one window, the oak, and the valley. */
#pragma once
#include "people.h"

const P3 BUTTER = hex(0xffd45e), PEARL = hex(0xdfe9ff);
const Pal NIGHT(0x080c26, 0x111a47, 0x282463, 0x4d3170, 0x875277), GRASS(0x060a18, 0x0b1628, 0x122a33, 0x1f4140, 0x3f6455);
constexpr P2 VEGA{470, 300}, EYE{800, 1222}, WINDOW{395, 1165};

/** A frame's center in the world and how large the world is drawn. */
struct View {
  float cx = 540, cy = 960, z = 1;
  P2 operator()(P2 p) const { return {(p.x - cx) * z + 540, (p.y - cy) * z + 960}; }
  Brush on(const Brush& b) const { return b.view(cx, cy, z); }
  /** The same camera on a layer that lies `depth` (0 to 1) as near as the hill. */
  View behind(float depth) const { return {540 + (cx - 540) * depth, 960 + (cy - 960) * depth, std::pow(z, depth)}; }
};

/** The sky without its stars: five paints from ink to plum, brushed on the slant, and a river of star dust. */
inline void heaven(const Brush& b, float horizon) {
  b.all([&](F x, F y, V3& c, F& a) {
    F u = x * F(.93f) - y * F(.36f), v = x * F(.36f) + y * F(.93f);
    F tone = smooth(F(horizon - 1500), F(horizon + 120), y + (fbm2(x * F(.0021f), y * F(.0034f), 11) - F(.5f)) * F(430.f)) * F(.93f);
    tone += bristle(u * F(.55f), v * F(.7f), 12) * F(.13f);
    c = ramp(NIGHT, sat(tone), .42f);
    // The dust: soft clouds along a slanted band, with dark lanes in it.
    F band = v - F(560.f) + (noise2(u * F(.0024f), F(4.f), 21) - F(.5f)) * F(300.f), near = vexp(-sq(band * F(1 / 230.f)));
    F cloud = fbm2(u * F(.0062f), v * F(.0088f), 23), lane = smooth(F(.42f), F(.86f), fbm2(u * F(.0055f) + F(30.f), v * F(.012f), 27));
    F lit = near * smooth(F(.28f), F(.86f), cloud + bristle(u, v, 31) * F(.17f)) * (F(1.f) - lane * F(.75f));
    c = mix(c, wide(hex(0x6a78bd)), lit * F(.27f)); c = mix(c, wide(hex(0xb9a7d8)), sq(lit) * F(.20f)); c = mix(c, wide(hex(0x0a0d2b)), near * lane * F(.34f));
    F fine = noise2(x * F(.55f), y * F(.55f), 35);
    c += wide(hex(0xaab6e8)) * (smooth(F(.87f), F(.99f), fine) * (F(.10f) + near * F(.70f)));
    a = F(1.f);
  });
}

/** A star with a soft halo, a hard heart, and two hair-thin rays when it is large. */
inline void star(const Brush& b, P2 p, float r, P3 c, float a, float rays = 0) {
  b.light(p.x, p.y, r * 3.6f, c, .34f * a); b.dab(p.x, p.y, r, r, 0, lerp(c, {1, 1, 1}, .55f), std::min(1.f, a * 1.2f), .3f);
  if (rays > 0) for (int i = 0; i < 4; ++i) { P2 q = p + polar(.12f + i * 1.5708f, r * (i % 2 ? 5.4f : 7.5f) * rays); hair(b, p, q, r * .34f, lerp(c, {1, 1, 1}, .4f), a * .9f, 0); }
}
/** Where the small star `i` stands. */
inline P2 starAt(int i) { return {-150 + 1380 * rnd(i, 41), -120 + 1330 * std::pow(rnd(i, 42), 1.25f)}; }
/** All the small stars, twinkling, each with its own tint. */
inline void stars(const Brush& b, float t, float fade, int count = 230) {
  static const P3 tint[] = {hex(0xcfdcff), hex(0xffffff), hex(0xffe2c0), hex(0xb9c9ff), hex(0xffc9a0)};
  for (int i = 0; i < count; ++i) {
    P2 p = starAt(i); if (len(p - VEGA) < 60) continue;
    float big = std::pow(rnd(i, 43), 5.f), r = 1.1f + 2.6f * big, tw = .72f + .28f * std::sin(t * (1.6f + 3 * rnd(i, 44)) + i * 2.1f);
    b.dab(p.x, p.y, r, r, 0, tint[i % 5], tw * fade * (.45f + .55f * big + .2f * rnd(i, 45)), .4f);
    if (big > .3f) b.light(p.x, p.y, r * 4, tint[i % 5], .22f * tw * fade);
  }
}

/** The skyline of a range `n`: rolling hills with trees on them. */
inline F crest(F x, float base, float high, float pace, int n, float trees) {
  F y = F(base) - (fbm2(x * F(pace), F(2.f), n) - F(.4f)) * F(high);
  F t = noise2(x * F(.11f), F(1.f), n + 3) * F(.55f) + noise2(x * F(.29f), F(5.f), n + 4) * F(.45f);
  return y - smooth(F(.35f), F(.8f), t) * F(trees) * smooth(F(.36f), F(.56f), noise2(x * F(.012f), F(3.f), n + 6));
}
/** One range from its skyline down, in night paints that fade toward `air`. */
inline void range(const Brush& b, float base, float high, float pace, int n, float trees, P3 air, float fog, float to = 2400) {
  Pal p = GRASS.toward(air, fog);
  b.fill(-400, base - high - trees, 2000, to, [&](F x, F y, V3& c, F& a) {
    F top = crest(x, base, high, pace, n, trees), d = y - top;
    a = smooth(F(-1.2f), F(1.2f), d + (noise2(x * F(.3f), y * F(.3f), n) - F(.5f)) * F(2.f));
    F tone = F(.66f) - d * F(.0022f) + bristle(x + y * F(.4f), y * F(1.2f), n) * F(.42f) + vexp(-d * F(.08f)) * F(.28f);
    c = ramp(p, sat(tone), .36f);
    c = mix(c, wide(air), sat(d * F(.0016f)) * F(fog * .7f));
  });
}

inline float hillY(float x) { return 1350 + 26 * ease(660, 830, x) + 150 * clamp01((x - 830) / 520) * clamp01((x - 830) / 520) * 1.7f + 10 * std::sin(x * .011f) - 24 * ease(260, -120, x); }
inline F hillYs(F x) {
  F e = smooth(F(660.f), F(830.f), x), q = sat((x - F(830.f)) * F(1 / 520.f)), l = smooth(F(-120.f), F(260.f), x);
  return F(1350.f) + F(26.f) * e + q * q * F(255.f) + vsin(x * F(.011f)) * F(10.f) - F(24.f) * (F(1.f) - l);
}
inline P3 tuft(float lit, int i) { return lerp(lerp(hex(0x0a1524), hex(0x2c5550), lit), hex(0x5d8468), std::pow(rnd(i, 58), 6.f) * lit); }

/** A gabled tile roof, plaster walls that lean, a door, a chimney, and wear on all of it; the glass is painted later. */
inline void house(const Brush& b) {
  const Pal wall(0x15142e, 0x272347, 0x3d3560, 0x5b4d78, 0x86719a), roof(0x0b0a1e, 0x1a1534, 0x2f2148, 0x4a3058, 0x7a5272), wood(0x0d0a18, 0x20152a, 0x3b2536, 0x5a3a42, 0x86604f), stone(0x141329, 0x242445, 0x3b3b60, 0x5a5a80, 0x8a8aa8);
  poly(b, {{536, 905}, {582, 912}, {588, 792}, {530, 786}}, stone, [](F x, F y) { F r = vfloor(y * F(1 / 15.f)), j = fract((x + r * F(9.f)) * F(1 / 25.f)); return F(.62f) - (x - F(530.f)) * F(.006f) + (hash2(_mm512_cvtps_epi32(r.v), _mm512_cvtps_epi32(vfloor((x + r * F(9.f)) * F(1 / 25.f)).v), 4) - F(.5f)) * F(.3f) - (F(1.f) - smooth(F(.0f), F(.12f), vmin(fract(y * F(1 / 15.f)), j))) * F(.4f); });
  poly(b, {{522, 790}, {596, 796}, {594, 778}, {524, 772}}, stone, [](F x, F y) { return F(.8f) - (y - F(770.f)) * F(.02f) + bristle(x, y, 3) * F(.3f); });
  // The walls: plaster in brushed patches, timber at the edges, and moss at the foot.
  poly(b, {{238, 1362}, {634, 1364}, {650, 1014}, {254, 1006}}, wall, [](F x, F y) {
    F t = F(.56f) - (x - F(240.f)) * F(.0006f) + bristle(x * F(.8f), y * F(1.1f), 41) * F(.42f) + (fbm2(x * F(.016f), y * F(.02f), 43) - F(.5f)) * F(.36f);
    t -= smooth(F(1080.f), F(1015.f), y) * F(.42f);
    return t - smooth(F(1290.f), F(1360.f), y + noise2(x * F(.05f), F(1.f), 45) * F(30.f)) * F(.4f);
  });
  auto beam = [&](P2 p, P2 q, float w, int s) {
    P2 d = q - p, n = P2{-d.y, d.x} * (w * .5f / len(d));
    poly(b, {p + n, q + n, q - n, p - n}, wood, [&](F x, F y) { return F(.52f) + bristle((x * F(d.x) + y * F(d.y)) * F(1 / len(d)), (y * F(d.x) - x * F(d.y)) * F(1.6f / len(d)), s) * F(.7f); }, 1, 1.6f, 1, s);
  };
  beam({250, 1010}, {241, 1362}, 17, 1); beam({648, 1014}, {635, 1362}, 17, 2); beam({520, 1012}, {515, 1362}, 13, 3); beam({250, 1016}, {650, 1022}, 14, 4);
  beam({520, 1070}, {642, 1140}, 10, 5);
  // The door with its step and a small iron ring.
  poly(b, {{544, 1356}, {618, 1357}, {621, 1178}, {550, 1176}}, wood, [](F x, F y) { return F(.34f) + bristle(y, x * F(1.2f), 7) * F(.5f) - (F(1.f) - smooth(F(.0f), F(.10f), fract((x - F(545.f)) * F(1 / 18.6f)))) * F(.35f); }, 1, 1.5f);
  beam({541, 1360}, {548, 1172}, 9, 8); beam({623, 1360}, {625, 1172}, 9, 9); beam({543, 1172}, {629, 1174}, 11, 10);
  b.dab(606, 1272, 3.6f, 3.6f, 0, hex(0x9a86a4), 1);
  poly(b, {{532, 1370}, {632, 1371}, {626, 1354}, {538, 1353}}, stone, [](F x, F y) { return F(.75f) - (y - F(1352.f)) * F(.035f) + bristle(x, y, 13) * F(.4f); });
  // The roof sags in the middle; each row of tiles is a little out of line.
  std::vector<P2> r{{196, 1040}, {262, 946}, {318, 858}, {380, 866}, {460, 872}, {540, 868}, {604, 860}, {650, 944}, {700, 1048}, {600, 1040}, {440, 1034}, {300, 1034}};
  poly(b, r, roof, [](F x, F y) {
    F w = y + vsin(x * F(.012f)) * F(7.f) + (noise2(x * F(.03f), F(2.f), 51) - F(.5f)) * F(8.f), row = vfloor(w * F(1 / 19.f)), v = fract(w * F(1 / 19.f)), u = x * F(1 / 27.f) + fract(row * F(.5f)) + row * F(.13f), col = vfloor(u);
    F id = hash2(_mm512_cvtps_epi32(row.v), _mm512_cvtps_epi32(col.v), 6), s = fract(u);
    F gap = smooth(F(.0f), F(.10f), vmin(s, F(1.f) - s) + F(.02f)) * smooth(F(1.f), F(.82f), v);
    return F(.50f) + (id - F(.5f)) * F(.46f) + (F(.5f) - v) * F(.25f) + bristle(y * F(2.f), x * F(1.6f), 9) * F(.35f) - (F(1.f) - gap) * F(.42f) + smooth(F(880.f), F(862.f), y) * F(.35f) - (x - F(440.f)) * F(.0005f);
  }, 1, 4);
}

/** The hill in front: brushed grass, the path from the door over the brow, and a thousand tufts that break every edge. */
inline void hill(const Brush& b) {
  static const Curve path({{588, 1362}, {650, 1392}, {740, 1394}, {812, 1386}, {900, 1404}, {935, 1450}, {880, 1530}, {800, 1640}, {860, 1780}, {1040, 1960}, {1200, 2100}}, 26);
  b.fill(-400, 1280, 1700, 2400, [&](F x, F y, V3& c, F& a) {
    F top = hillYs(x), d = y - top;
    a = smooth(F(-1.f), F(2.f), d + (noise2(x * F(.16f), y * F(.05f), 71) - F(.5f)) * F(8.f));
    F tone = F(.60f) * vexp(-d * F(.0065f)) + F(.16f) + bristle(y * F(1.7f) + x * F(.7f), x * F(1.1f) - y * F(.4f), 73) * F(.42f) + (fbm2(x * F(.007f), y * F(.012f), 75) - F(.5f)) * F(.44f);
    c = ramp(GRASS, sat(tone), .34f);
    F e, s, side; path.near(x, y, e, s, side);
    F half = F(17.f) + s * F(.052f), on = F(1.f) - smooth(half - F(5.f), half + F(5.f), e + (noise2(x * F(.09f), y * F(.13f), 77) - F(.5f)) * F(16.f));
    F stone = noise2(x * F(.09f), y * F(.2f), 79);
    c = mix(c, ramp(Pal(0x17162f, 0x292443, 0x413757, 0x5f4f6d, 0x897590), sat(F(.62f) - d * F(.0011f) + (stone - F(.5f)) * F(.6f) + bristle(x, y * F(1.5f), 81) * F(.4f))), on * F(.92f));
  });
  for (int i = 0; i < 5200; ++i) {
    float x = -200 + 1500 * rnd(i, 51), v = rnd(i, 52), y = hillY(x) + 3 + 760 * v * v, s = 1 + 1.5f * v;
    float along = 0; for (size_t j = 0; j < path.p.size(); ++j) if (len(path.p[j] - P2{x, y}) < 13 + path.at[j] * .05f) along = 1;
    if (along > 0 && rnd(i, 57) > .06f) continue;
    float lit = (.75f - v * .6f) * (.4f + .6f * rnd(i, 53));
    b.dab(x, y - 5 * s, 9.f * s * (.6f + .8f * rnd(i, 54)), 1.3f * s, -1.57f + (rnd(i, 55) - .5f) * 1.1f, tuft(lit, i), .8f);
  }
  for (int i = 0; i < 260; ++i) { float x = 226 + 420 * rnd(i, 61); b.dab(x, 1362 - 7 * rnd(i, 62), 13 * (.5f + rnd(i, 63)), 1.7f, -1.57f + (rnd(i, 64) - .5f) * .9f, tuft(.5f * rnd(i, 65), i), .95f); }
}

/** The window: a curtain with a lamp behind it, the shadows on it, the bars, and the sill. Center (0, 0) lies at `at`; half as wide as 108, half as high as 122. */
template <class T> void window(const Brush& b, Place at, float t, float on, const T& figures, float frame = 1) {
  const Pal wood(0x120c1c, 0x2a1b2e, 0x4a2e3a, 0x6e4a48, 0xa27a5c), dark(0x080a1c, 0x0f1430, 0x181f45, 0x27305d, 0x4a5a92), glow(0x9a4a10, 0xd9861f, 0xffbd3c, 0xffd865, 0xfff3b8);
  float s = at.size;
  auto box = [&](float x0, float y0, float x1, float y1) { return std::vector<P2>{at({x0, y0}), at({x1, y0}), at({x1, y1}), at({x0, y1})}; };
  if (frame > 0) poly(b, box(-122, -137, 122, 134), wood, [&](F x, F y) { return F(.42f) + bristle((x + y) * F(1 / s), (x - y) * F(1 / s), 3) * F(.6f); }, frame, 1.6f * s, 1);
  b.fill(at.at.x - 108 * s, at.at.y - 122 * s, at.at.x + 108 * s, at.at.y + 122 * s, [&](F x, F y, V3& c, F& a) {
    F X = (x - F(at.at.x)) * F(1 / s), Y = (y - F(at.at.y)) * F(1 / s), wind = vsin(Y * F(.013f) + F(t * 1.1f)) * F(2.6f);
    F fold = vsin((X + wind) * F(.21f) + vsin(X * F(.05f)) * F(2.f)) * F(.5f) + vsin((X + wind) * F(.47f) + F(1.f)) * F(.24f);
    F lamp = vexp(-(sq(X - F(18.f)) + sq(Y + F(12.f))) * F(1 / 13500.f));
    F tone = F(.38f) + lamp * F(.52f) + fold * F(.085f) + bristle(Y * F(2.2f), X * F(1.6f), 7) * F(.17f) + F(.018f * std::sin(t * 7.3f) * std::sin(t * 3.1f));
    F edge = smooth(F(0.f), F(9.f), vmin(F(108.f) - vabs(X), F(122.f) - vabs(Y)));
    V3 lit = ramp(glow, sat(tone - (F(1.f) - edge) * F(.25f)), .45f) * F(1.12f);
    V3 off = ramp(dark, sat(F(.34f) + fold * F(.12f) + (X - Y) * F(.0011f) + bristle(X + Y, X - Y, 9) * F(.22f)), .4f);
    c = mix(off, lit, F(on)); a = sel((vabs(X) < F(105.f)) & (vabs(Y) < F(119.f)), F(1.f), F(0.f));
  });
  if (on > 0) figures(at, on);
  // The bars, a rail that carries the small panes on top, and the sill with a pot of clover.
  auto bar = [&](float x0, float y0, float x1, float y1) { poly(b, box(x0, y0, x1, y1), wood, [&](F x, F y) { return F(.30f) + bristle((x + y) * F(1 / s), (x - y) * F(1 / s), 5) * F(.5f); }, 1, .8f * s, 1); };
  bar(-108, -84, 108, -77); bar(-38, -122, -32, -82); bar(33, -122, 39, -82);
  bar(-108, -122, -101, 122); bar(101, -122, 108, 122); bar(-108, -122, 108, -115); bar(-108, 115, 108, 122);
  if (frame > 0) {
    poly(b, box(-134, 128, 134, 146), wood, [&](F x, F y) { return F(.86f) - (y - F(at.at.y + 128 * s)) * F(.035f / s) + bristle(x * F(1 / s), y * F(1 / s), 6) * F(.4f); }, frame, 1.4f * s, 1);
    poly(b, {at({80, 104}), at({112, 104}), at({108, 129}), at({84, 129})}, Pal(0x1a0c1a, 0x3a1826, 0x632c34, 0x8b4640, 0xb87058), [&](F x, F) { return F(.62f) - (x - F(at.at.x + 80 * s)) * F(.012f / s); }, frame, .8f * s, 1);
    for (int i = 0; i < 34; ++i) { P2 p = at({96 + 25 * (rnd(i, 81) - .5f) * 1.7f + std::sin(t * 1.6f + i) * .8f, 99 - 26 * rnd(i, 82)}); b.dab(p.x, p.y, 5.2f * s, 3.6f * s, rnd(i, 83) * 3, lerp(hex(0x0e2226), hex(0x3f6a52), rnd(i, 84)), frame); }
  }
}
/** Lays a body on the curtain as a shadow: brown, soft, and a little warmer at its edge. */
template <class Q> void shadow(const Brush& b, Place at, const Q& q, float alpha, float soft = 1.0f) {
  Brush c = b; float k = b.k;
  // Nothing of a shadow leaves the glass.
  c.top = std::max(b.top, int((at.at.y - 122 * at.size - b.oy) / k)); c.bottom = std::min(b.bottom, int((at.at.y + 122 * at.size - b.oy) / k));
  if (c.top >= c.bottom) return;
  if (alpha <= 0) return;
  float x0, y0, x1, y1; q.box(x0, y0, x1, y1); x0 = std::max(x0, -106.f); x1 = std::min(x1, 106.f);
  float e = std::max(soft, k * .7f / at.size), s = at.size;
  c.fill(at.at.x + (x0 - 2) * s, at.at.y + (y0 - 2) * s, at.at.x + (x1 + 2) * s, at.at.y + (y1 + 2) * s, [&](F x, F y, V3& col, F& a) {
    F X = (x - F(at.at.x)) * F(1 / s), Y = (y - F(at.at.y)) * F(1 / s), d = q.dist(X, Y);
    a = (F(1.f) - smooth(F(-e), F(e), d)) * F(alpha * .93f) * smooth(F(107.f), F(105.f), vabs(X));
    col = mix(wide(hex(0x9c4310)), wide(hex(0x3f1b22)), smooth(F(0.f), F(3.2f), -d));
    col = mix(col, wide(hex(0x2b1424)), sat(bristle(Y * F(2.2f), X * F(1.6f), 7) + F(.35f)) * F(.5f));
  });
}
/** What the lit window throws on the wall, the sill, and the grass. */
inline void spill(const Brush& b, P2 w, float s, float on, float t) {
  on *= 1 + .02f * std::sin(t * 7.3f) * std::sin(t * 3.1f);
  b.light(w.x, w.y, 190 * s, hex(0xff9c30), .10f * on);
  b.fill(w.x - 330 * s, w.y + 170 * s, w.x + 330 * s, w.y + 470 * s, [&](F x, F y, V3& c, F& a) {
    F Y = (y - F(w.y + 178 * s)) * F(1 / s), X = (x - F(w.x)) * F(1 / s) - Y * F(.10f), half = F(108.f) + Y * F(.45f);
    F in = smooth(half + F(16.f), half - F(24.f), vabs(X)) * smooth(F(0.f), F(14.f), Y) * vexp(-Y * F(.0075f)) * smooth(F(290.f), F(120.f), Y + noise2(x * F(.06f / s), F(1.f), 93) * F(60.f));
    F bar = F(1.f) - F(.45f) * (F(1.f) - smooth(F(3.f), F(9.f), vabs(Y - F(56.f))));
    F blade = smooth(F(-.25f), F(.3f), bristle(y * F(2.f / s), x * F(1.4f / s), 91));
    c = mix(wide(hex(0x8a5a12)), wide(hex(0xffc348)), blade); a = in * bar * (F(.16f) + blade * F(.34f)) * F(on);
  }, 1);
}

/** The oak. It grows from a sapling to a tree with the same limbs; `season` turns it from bare (0) to green (1), gold (2), and snow (3). */
struct Oak {
  struct Limb { P2 a, b; float r0, r1; int deep; };
  std::vector<Limb> limbs;
  std::vector<P2> tips;
  Oak() { grow({0, 0}, -1.50f, 150, 30, 0, 3); }
  void grow(P2 a, float way, float l, float r, int deep, int id) {
    P2 m = a + polar(way + .12f * (rnd(id, 5) - .5f), l * .5f), e = m + polar(way + .35f * (rnd(id, 6) - .5f), l * .5f);
    limbs.push_back({a, m, r, r * .84f, deep}); limbs.push_back({m, e, r * .84f, r * .68f, deep});
    if (deep >= 3) { tips.push_back(e); tips.push_back(m); }
    if (deep == 6) return;
    int n = deep == 0 ? 4 : 2 + (rnd(id, 7) > .62f);
    for (int i = 0; i < n; ++i) {
      float spread = deep == 0 ? 1.95f : 1.25f, at = n == 1 ? 0 : (float(i) / (n - 1) - .5f) * spread + .3f * (rnd(id * 7 + i, 8) - .5f);
      grow(i % 2 && deep ? lerp(m, e, .55f) : e, way * .9f - .157f + at, l * (.70f + .14f * rnd(id * 7 + i, 9)), r * (.52f + .14f * rnd(id * 7 + i, 10)), deep + 1, id * 7 + i + 1);
    }
  }
  /** `leaf` says how full it is (0 to 1), `hue` is the season, `snow` how much lies on it, `g` how far it has grown. */
  void show(const Brush& b, P2 root, float g, float t, float leaf, float hue, float snow, float near = 0) const {
    auto at = [&](P2 p) { float h = -p.y / 420; return root + P2{p.x * g + std::sin(t * 1.1f + p.y * .008f) * 5 * h * h * g, p.y * g}; };
    b.dab(root.x + 12, root.y + 4, 74 * g, 9 * g, 0, hex(0x04070f), .6f);
    for (int i = -2; i <= 2; ++i) { Curve c({root + P2{i * 9.f * g, -34 * g}, root + P2{i * 17.f * g, -7 * g}, root + P2{i * 34.f * g, 8 * g}}, 12); stroke(b, c, 11 * g, 1.5f, hex(0x0b0a18), hex(0x2b2336)); }
    const float thick = .55f + .45f * g;
    if (leaf > .55f) for (size_t i = 0; i < tips.size(); i += 3) { P2 p = at(tips[i]); float r = 44 * g * (.6f + .7f * rnd(int(i), 91)) * leaf; b.dab(p.x, p.y + 8, r, r * .8f, rnd(int(i), 92) * 3, lerp(hex(0x08141f), hex(0x3a1c22), clamp01(hue - 1)), .82f); }
    for (const Limb& l : limbs) {
      if (l.deep == 6 && leaf > .8f && l.r0 < 1.2f) continue;
      P2 p = at(l.a), q = at(l.b); float r0 = std::max(.6f, l.r0 * g * thick), r1 = std::max(.45f, l.r1 * g * thick), m = r0 + 2;
      float x0 = std::min(p.x, q.x) - m, y0 = std::min(p.y, q.y) - m, x1 = std::max(p.x, q.x) + m, y1 = std::max(p.y, q.y) + m, ex = q.x - p.x, ey = q.y - p.y, l2 = std::max(1e-4f, ex * ex + ey * ey), ll = std::sqrt(l2);
      if (!b.sees(x0, y0, x1, y1)) continue;
      b.fill(x0, y0, x1, y1, [&](F x, F y, V3& c, F& a) {
        F wx = x - F(p.x), wy = y - F(p.y), h = sat((wx * F(ex) + wy * F(ey)) * F(1 / l2)), r = mix(F(r0), F(r1), h), side = (wy * F(ex) - wx * F(ey)) * F(1 / ll), d = vsqrt(sq(wx - h * F(ex)) + sq(wy - h * F(ey)));
        F soft = vmax(F(b.k), F(.7f)); a = F(1.f) - smooth(r - soft, r + soft, d + (noise2(x * F(.12f), y * F(.12f), 95) - F(.5f)) * vmin(r * F(.35f), 3.f));
        F v = side / r * F(ex < 0 ? 1.f : -1.f) * F(ey < 0 ? 1.f : -1.f);
        F tone = F(.40f) + v * F(.26f) + bristle(h * F(ll) * F(1.5f), side * F(2.4f), 97) * F(.8f);
        c = ramp(Pal(0x080714, 0x171227, 0x2c2136, 0x4b3a4c, 0x7d6a7e), sat(tone));
        F white = smooth(F(-.1f), F(.35f), -side * F(ex > 0 ? 1.f : -1.f) / r) * F(snow * std::min(1.f, std::abs(ex) / ll * 1.8f));
        c = mix(c, wide(hex(0xaebbe6)), white);
      });
    }
    int each = 7; const Pal green(0x0a1c22, 0x14342f, 0x255443, 0x44805a, 0x86b57c), gold(0x35151c, 0x6e2c1e, 0xa9561f, 0xd68c30, 0xf0bd62);
    for (size_t i = 0; i < tips.size() * each && leaf > 0; ++i) {
      if (rnd(int(i), 101) > leaf) continue;
      P2 h = tips[i / each] + polar(rnd(int(i), 102) * 6.28f, 36 * std::sqrt(rnd(int(i), 103))), p = at(h);
      float s = (5.5f + 5 * rnd(int(i), 104)) * (.45f + .55f * g), flutter = std::sin(t * (2.4f + 2 * rnd(int(i), 105)) + i) * .35f;
      float tone = clamp01(.52f - (h.x + 40) * .0011f - (h.y + 330) * .0014f + .5f * (rnd(int(i), 106) - .5f)) * 3.99f; int k = int(tone);
      P3 c = lerp(lerp(green.c[k], green.c[k + 1], tone - k), lerp(gold.c[k], gold.c[k + 1], tone - k), clamp01((hue - 1) * 1.6f - .6f * rnd(int(i), 107)));
      b.dab(p.x + flutter * 3, p.y, s, s * .55f, rnd(int(i), 108) * 3.14f + flutter, lerp(c, hex(0xffb850), near * .13f), .96f);
    }
    if (snow > 0) for (size_t i = 0; i < tips.size(); ++i) { P2 p = at(tips[i]); b.dab(p.x, p.y - 2, 8 * g + 2, 3 * g + .8f, .2f, hex(0xb9c5ec), snow * .85f * (rnd(int(i), 109) > .25f)); }
  }
};

/** Blades and seed heads close to the lens, nodding. */
inline void blades(const Brush& b, float t, float base, int count, float high, float snow = 0, int seed = 0) {
  for (int i = 0; i < count; ++i) {
    float side = (i + rnd(i, 111 + seed)) / count, x = -40 + 1160 * side, edge = std::pow(std::abs(side - .5f) * 2, 1.5f), h = high * (.42f + .55f * rnd(i, 112 + seed)) * (.5f + .8f * edge), lean = (rnd(i, 113 + seed) - .5f) * 90 + std::sin(t * 1.4f + x * .006f + i) * (5 + h * .035f);
    P2 r{x, base}, m{x + lean * .35f, base - h * .55f}, e{x + lean * 1.3f, base - h};
    P3 d = lerp(hex(0x03050d), hex(0x0a1220), rnd(i, 114 + seed)), l = lerp(hex(0x0c1a26), hex(0x1f3c44), rnd(i, 115 + seed));
    stroke(b, Curve({r, m, e}, 40), 3.6f, .5f, d, lerp(l, hex(0x8090c0), snow * .5f));
    if (i % 5 == 2) for (int j = 0; j < 7; ++j) { P2 q = lerp(e, m, j * .05f); b.dab(q.x + (j % 2 ? 3 : -3), q.y, 6, 2.4f, -1.1f + (j % 2) * .9f + lean * .004f, lerp(hex(0x1c2f3c), hex(0x5a6f86), rnd(i + j, 116)), 1); }
  }
}

/** A far cottage; `on` lights its window. */
inline void cottage(const Brush& b, P2 p, float s, int id, float on, float t) {
  float lean = (rnd(id, 121) - .5f) * 6;
  const Pal wall(0x0f1230, 0x1c1f46, 0x2d2c58, 0x443e6e, 0x6a5f8c), roof(0x090b20, 0x141430, 0x231c42, 0x382a54, 0x574268);
  auto q = [&](float x, float y) { return p + P2{x, y} * s; };
  b.dab(p.x, p.y + 1, 34 * s, 4 * s, 0, hex(0x050818), .7f);
  poly(b, {q(-26, 0), q(26, 0), q(26 + lean * .3f, -27), q(-26 + lean * .3f, -27)}, wall, [&](F x, F y) { return F(.55f) - (x - F(p.x)) * F(.006f / s) + bristle(x, y, id) * F(.4f); }, 1, .8f);
  poly(b, {q(14 + lean, -44), q(21 + lean, -43), q(21 + lean, -62), q(14 + lean, -62)}, wall, [](F, F) { return F(.5f); }, 1, .5f);
  poly(b, {q(-33, -24), q(33, -25), q(20 + lean, -52), q(-18 + lean, -53)}, roof, [&](F x, F y) { return F(.6f) + bristle(y * F(2.f), x * F(2.f), id) * F(.6f) - (x - F(p.x)) * F(.005f / s); }, 1, 1.4f);
  P2 a = q(-14, -20), c = q(1, -6);
  b.fill(a.x, a.y, c.x, c.y, [&](F x, F y, V3& col, F& al) { col = mix(wide(hex(0x0c1130)), mix(wide(hex(0xffe58a)), wide(hex(0xffb93a)), (y - F(a.y)) * F(1 / (14 * s))) * F(1.1f), F(on)); al = sel(vabs(x - F((a.x + c.x) * .5f)) < F((c.x - a.x) * .5f), F(1.f), F(0.f)); });
  poly(b, {q(-7.3f, -20), q(-5.9f, -20), q(-5.9f, -6), q(-7.3f, -6)}, roof, [](F, F) { return F(.2f); }, 1, .1f, .5f);
  poly(b, {q(10, 0), q(19, 0), q(19, -17), q(10, -17)}, roof, [](F, F) { return F(.35f); }, 1, .5f);
  if (on > 0) { float f = on * (1 + .05f * std::sin(t * 6 + id)); b.light(q(-6, -13).x, q(-6, -13).y, 34 * s, hex(0xffa838), .42f * f); P2 g = q(-8, 7);
    b.fill(g.x - 60 * s, g.y - 14 * s, g.x + 60 * s, g.y + 22 * s, [&](F x, F y, V3& c, F& a) { c = wide(hex(0xffa838)); a = vmax(vexp(-sq((x - F(g.x)) * F(1 / (22 * s))) - sq((y - F(g.y)) * F(1 / (5 * s)))) - F(.001f), 0.f) * F(.34f * f); }, 1); }
  for (int i = 0; i < 5; ++i) { float u = std::fmod(t * .13f + i * .2f + rnd(id, 122), 1.f); P2 k = q(17 + lean + u * 12 + 4 * std::sin(u * 7 + id), -62 - u * 46); b.dab(k.x, k.y, (3 + 9 * u) * s, (2.4f + 6 * u) * s, u, hex(0x6a6b9a), .16f * on * (1 - u)); }
}
