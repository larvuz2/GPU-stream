/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** The sender's dune, at dusk and in moonlight, with the letter in its ripples, the parcel, and the feather that answers. */
#pragma once
#include "letters.h"

/** What the dune looks like at one moment. */
struct DuneAt {
  float t = 0;
  /** 0 is dusk, 1 is moonlight. */
  float night = 0;
  const Writing* first = nullptr;
  float firstPen = 0, firstDepth = 1;
  const Writing* second = nullptr;
  float secondPen = 0;
  /** Where the moon stands, 0 below the ridge to 1, and where its light runs along the second writing; `pass` is a second, softer run. */
  float moon = 0, shine = -1, pass = -1;
  /** Sand blowing over the whole face, and grains that take light, both 0 to 1. */
  float gust = 0, lift = 0;
};

inline F crest(F x) {
  F d = vabs(x - F(800.f));
  return F(455.f) + F(262.f) * (F(1.f) - vexp(d * F(-1 / 330.f))) + vsin(x * F(1 / 118.f)) * F(9.f) - F(12.f);
}
inline float crestAt(float x) { return 455 + 262 * (1 - std::exp(-std::abs(x - 800) / 330)) + std::sin(x / 118) * 9 - 12; }

inline void dune(const Brush& b, const DuneAt& at) {
  const float t = at.t, n = at.night;
  static const Pal dusk(0x35142f, 0x7b2a38, 0xc4512b, 0xf08a35, 0xffcb80), moonlit(0x0d0c2a, 0x231d4c, 0x46407c, 0x8583b0, 0xe9e2d4);
  static const Pal duskFar(0x5a2347, 0x8f3447, 0xc8583f, 0xf18f4a, 0xffc987), moonFar(0x131337, 0x201f4d, 0x343568, 0x5a5c8e, 0x9b9ab8);
  const Pal sand(dusk, moonlit, n), range(duskFar, moonFar, n);
  const P3 high = lerp(hex(0x3a1a4c), hex(0x070a24), n), middle = lerp(hex(0xb0405a), hex(0x1b1f55), n), low = lerp(hex(0xffa04a), hex(0x6d4a78), n);
  const P3 smoke = lerp(hex(0xffc27a), hex(0xcfd0e6), n);
  const float mx = 410, my = lerp(800, 368, at.moon), sunY = 560;

  b.fill(-200, -200, 1300, 900, [&](F x, F y, V3& c, F& a) {
    F g = y * F(1 / 640.f) + bristle(x, y, 11) * F(.14f);
    c = mix(wide(high), wide(middle), smooth(F(-.05f), F(.62f), g));
    c = mix(c, wide(low), smooth(F(.52f), F(1.02f), g));
    F streak = noise2(x * F(.0032f) - F(t * .03f), y * F(.03f), 21) * F(.65f) + noise2(x * F(.011f) - F(t * .05f), y * F(.075f), 22) * F(.35f);
    F cloud = smooth(F(.56f), F(.66f), streak + bristle(x, y, 13) * F(.12f)) * smooth(F(60.f), F(200.f), y);
    c = mix(c, wide(lerp(hex(0xff9d62), hex(0x3a3a78), n)), cloud * F(lerp(.55f, .4f, n)));
    F ds = vsqrt(sq(x - F(250.f)) + sq(y - F(sunY)));
    c += wide(hex(0xffa640)) * (vexp(ds * F(-1 / 190.f)) * F(.9f * clamp01(1 - 1.7f * n)));
    c = mix(c, wide(hex(0xfff0bd)) * F(1.5f), (F(1.f) - smooth(F(64.f), F(67.f), ds + bristle(x, y, 14) * F(5.f))) * F(clamp01(1 - 3 * n)));
    if (n > 0) {
      F star = hash3(_mm512_cvtps_epi32(vfloor(x * F(1 / 34.f)).v), _mm512_cvtps_epi32(vfloor(y * F(1 / 34.f)).v), _mm512_set1_epi32(5));
      F sx = fract(x * F(1 / 34.f)) - F(.15f) - fract(star * F(37.f)) * F(.7f), sy = fract(y * F(1 / 34.f)) - F(.15f) - fract(star * F(91.f)) * F(.7f), tw = F(.7f) + F(.3f) * vsin(star * F(900.f) + F(t * 3));
      c += wide(hex(0xdfe4ff)) * (vexp((sx * sx + sy * sy) * F(-300.f)) * sel(star > F(.66f), tw, F(0.f)) * F(n) * (F(1.f) - smooth(F(300.f), F(560.f), y)));
      F dm = vsqrt(sq(x - F(mx)) + sq(y - F(my)));
      F disc = F(1.f) - smooth(F(103.f), F(105.f), dm + bristle(x, y, 15) * F(3.f));
      F seas = smooth(F(.5f), F(.62f), fbm2((x - F(mx)) * F(.016f) + F(4.f), (y - F(my)) * F(.016f) + F(9.f), 31));
      V3 face = mix(wide(hex(0xfff6dc)) * F(1.25f), wide(hex(0xc9bfb4)), seas * F(.75f));
      c += wide(hex(0xb9b4e0)) * (vexp(dm * F(-1 / 150.f)) * F(.55f * n * clamp01(at.moon * 2)));
      c = mix(c, face, disc * F(n));
    }
    a = F(1.f);
  });

  for (int k = 0; k < 3; ++k) {
    float base = 575 + k * 32.f, tall = 34 + k * 14.f, wave = 165 + k * 60.f, haze = .62f - k * .2f;
    Pal p = range.toward(low, haze);
    b.fill(-200, base - tall * 2, 1300, 900, [&](F x, F y, V3& c, F& a) {
      F q = (x - (y - F(base)) * F(.6f)) * F(1 / wave) + F(k * 2.3f), f = fract(q), up = smooth(F(0.f), F(.7f), f) - smooth(F(.7f), F(1.f), f);
      F top = F(base) - up * F(tall) * (F(.6f) + noise2(vfloor(q), F(3.f), 40 + k) * F(.8f)) + noise2(x * F(.02f), F(1.f), 44) * F(6.f);
      F lit = mix(F(.62f), sel(f < F(.7f), F(.8f), F(.2f)), vexp((y - top) * F(-1 / 60.f))) - (y - top) * F(.0015f) + bristle(x + y * F(.7f), y, 41 + k) * F(.3f);
      c = ramp(p, lit); a = smooth(F(-b.k), F(b.k), y - top);
    });
  }

  // Sand smoking off the crest, behind it and in front of it.
  auto smoking = [&](float strong, int seed) {
    b.fill(-200, 40, 1300, 860, [&](F x, F y, V3& c, F& a) {
      F up = crest(x) - y, run = x - F(t * 330);
      F w = noise2(run * F(.0052f) + y * F(.006f), (y + x * F(.14f)) * F(.02f), seed) * F(.6f) + noise2(run * F(.017f) + y * F(.012f), (y + x * F(.18f)) * F(.055f), seed + 1) * F(.4f);
      a = smooth(F(.32f), F(.64f), w) * vexp(vmax(up, 0.f) * F(-1 / 74.f)) * smooth(F(-14.f), F(3.f), up) * F(strong) * (F(.35f) + smooth(F(200.f), F(820.f), x) * F(.65f));
      c = wide(smoke);
    });
  };
  smoking(lerp(1.7f, .62f, n), 50);

  const float lx = lerp(-.80f, -.62f, n), ly = lerp(-.38f, -.5f, n), lz = .5f;
  b.fill(-200, 380, 1300, 2100, [&](F x, F y, V3& c, F& a) {
    F yc = crest(x), down = y - yc;
    // The ripples follow the ridge, but round its peak.
    F yr = F(440.f) + F(262.f) * (F(1.f) - vexp((vsqrt(sq(x - F(800.f)) + F(200.f * 200.f)) - F(60.f)) * F(-1 / 330.f)));
    F edge = F(800.f) + (y - F(455.f)) * F(.42f) + vsin((y - F(455.f)) * F(1 / 120.f)) * F(46.f) + (noise2(y * F(.05f), F(2.f), 60) - F(.5f)) * F(10.f);
    F shade = smooth(F(-3.f), F(3.f), x - edge);
    F d1(400.f), s1(2.f), d2(400.f), s2(2.f);
    if (at.first) at.first->read(x, y, d1, s1);
    if (at.second) at.second->read(x, y, d2, s2);
    F on1 = sat((F(at.firstPen) - s1) * F(130.f)) * F(at.firstDepth), on2 = sat((F(at.secondPen) - s2) * F(130.f));
    F warpA = noise2(x * F(.0036f), y * F(.0052f), 61) * F(3.6f) + noise2(x * F(.012f), y * F(.02f), 62) * F(.8f);
    // Height of the sand: ripples that turn to run along the pen's line, and the groove with its banks.
    auto height = [&](F px, F py, F e1, F e2) {
      F dn = vmax(py - yr, 0.f);
      F ph = vsqrt(dn + F(30.f)) * F(1.62f) + warpA + px * F(.006f);
      auto rip = [](F q) { F f = fract(q); return smooth(F(0.f), F(.68f), f) - smooth(F(.66f), F(1.f), f); };
      F size = (F(1.35f) + dn * F(.0028f)) * (F(.55f) + noise2(px * F(.006f), py * F(.009f), 63) * F(.9f)), h = rip(ph) * size;
      auto press = [&](F e, F on) {
        F close = vexp(sq(e * F(1 / 46.f)) * F(-1.f)) * on;
        F ring = F(.5f) - F(.5f) * vcos(e * F(6.2832f / 23.f));
        h = mix(h, ring * F(1.9f) * smooth(F(16.f), F(32.f), e), close);
        h += on * (vexp(sq((e - F(14.f)) * F(1 / 5.5f)) * F(-1.f)) * F(5.f) - vexp(sq(e * F(1 / 7.2f)) * F(-1.f)) * F(9.f));
      };
      press(e1, on1); press(e2, on2);
      return h;
    };
    const float step = 1.6f;
    F e1x(400.f), e1y(400.f), e2x(400.f), e2y(400.f), skip;
    if (at.first) { at.first->read(x + F(step), y, e1x, skip); at.first->read(x, y + F(step), e1y, skip); }
    if (at.second) { at.second->read(x + F(step), y, e2x, skip); at.second->read(x, y + F(step), e2y, skip); }
    F h0 = height(x, y, d1, d2), hx = (height(x + F(step), y, e1x, e2x) - h0) * F(1 / step), hy = (height(x, y + F(step), e1y, e2y) - h0) * F(1 / step);
    F flat = F(1.f) - shade * F(.72f);
    hx *= flat; hy *= flat;
    F inv = F(1.f) / vsqrt(hx * hx + hy * hy + F(1.f));
    F light = (F(lz) - hx * F(lx) - hy * F(ly)) * inv;
    F groove = vexp(sq(d1 * F(1 / 7.f)) * F(-1.f)) * on1 + vexp(sq(d2 * F(1 / 7.f)) * F(-1.f)) * on2;
    F tone = F(.2f) + light * F(.78f) - groove * F(.26f) + bristle(x + y * F(.35f), y - x * F(.12f), 64) * F(.2f) + (noise2(x * F(.003f), y * F(.0045f), 65) - F(.5f)) * F(.22f);
    tone += vexp(down * F(-1 / 26.f)) * F(.24f) - smooth(F(1150.f), F(1900.f), y) * F(.26f);
    F dark = F(.13f) + light * F(.16f) + bristle(x * F(.6f) + y, x, 66) * F(.16f) + vexp(vabs(x - edge) * F(-1 / 9.f)) * F(.12f);
    tone = mix(tone, dark, shade);
    c = ramp(sand, tone, .3f);
    // Grains that catch the light, and the light that runs along the fresh words.
    F spark = hash3(_mm512_cvtps_epi32(vfloor(x * F(.5f)).v), _mm512_cvtps_epi32(vfloor(y * F(.5f)).v), _mm512_set1_epi32(9));
    c += wide(lerp(hex(0xffd9a0), hex(0xdfe6ff), n)) * (sel(spark > F(.9965f), F(.55f), F(0.f)) * tone * (F(1.f) - shade));
    if (at.shine > -.5f) {
      F run = vexp(sq((s2 - F(at.shine)) * F(9.f)) * F(-1.f)), kept = smooth(F(0.f), F(.05f), F(at.shine) - s2) * (F(.62f) + F(.34f) * noise2(s2 * F(11.f) - F(t * 1.6f), F(1.f), 69));
      run = vmax(run, vexp(sq((s2 - F(at.pass)) * F(7.f)) * F(-1.f)) * F(.85f));
      F core = vexp(sq(d2 * F(1 / 11.f)) * F(-1.f)), halo = vexp(d2 * F(-1 / 26.f));
      c += wide(hex(0xfff0c8)) * ((core * F(1.05f) + halo * F(.20f)) * vmax(run, kept) * on2 * (F(.30f) + light * F(.95f)));
    }
    if (at.lift > 0) c += wide(hex(0xffb94a)) * (sel(spark > F(.985f), F(1.6f), F(0.f)) * F(at.lift) * vexp(down * F(-1 / 300.f)));
    if (at.gust > 0) {
      F w = noise2((x - F(t * 900)) * F(.004f), y * F(.02f) - x * F(.002f), 67) * F(.6f) + noise2((x - F(t * 1200)) * F(.012f), y * F(.06f), 68) * F(.4f);
      c = mix(c, wide(lerp(hex(0xf0a45e), hex(0x8f8bb8), n)), smooth(F(.42f), F(.8f), w) * F(at.gust * .8f) * (F(1.f) - shade * F(.8f)));
    }
    a = smooth(F(-b.k * .8f), F(b.k * .8f), down);
  });
  smoking(lerp(.62f, .28f, n), 54);
}

/** The dark dune at the bottom with its dry grass: the nearest plane. */
inline void grass(const Brush& b, float t, float n) {
  const P3 deep = lerp(hex(0x2a0f28), hex(0x07071c), n), rim = lerp(hex(0x9a3a35), hex(0x34346a), n), straw = lerp(hex(0xd97a3a), hex(0x6a6a9c), n);
  b.fill(-200, 1600, 1300, 2100, [&](F x, F y, V3& c, F& a) {
    F top = F(1748.f) + vsin(x * F(1 / 190.f) + F(.6f)) * F(52.f) + noise2(x * F(.03f), F(4.f), 70) * F(9.f);
    F down = y - top;
    c = mix(wide(rim), wide(deep), smooth(F(2.f), F(46.f), down + bristle(x, y, 71) * F(50.f)));
    a = smooth(F(-b.k), F(b.k), down);
  });
  for (int i = 0; i < 46; ++i) {
    bool left = i % 2;
    float x = left ? 20 + rnd(i, 1) * 190 : 1075 - rnd(i, 1) * 215, y = 1800 + 52 * std::sin(x / 190 + .6f) - 40 + rnd(i, 2) * 30, tall = 110 + rnd(i, 3) * 230;
    float lean = (rnd(i, 4) - .35f) * 90 + 34 * std::sin(t * 2.3f + x * .012f + rnd(i, 5) * 1.4f) + 30;
    Curve c({{x, y}, {x + lean * .18f, y - tall * .45f}, {x + lean * .62f, y - tall * .82f}, {x + lean * 1.35f, y - tall}}, 30);
    stroke(b, c, 4.6f, .7f, deep, rnd(i, 6) > .5f ? straw : rim);
  }
}

/** Sand that flies off the pen: each puff was let go when the wind passed, and drifts right and up. */
inline void penDust(const Brush& b, const Writing& w, float from, float to, float t, P3 c) {
  for (int i = 0; i < 420; ++i) {
    float q = (i + rnd(i, 1)) / 420, born = lerp(from, to, q), age = t - born;
    if (age < 0 || age > 1.1f) continue;
    P2 p = w.pen(q);
    float go = age * (1 + rnd(i, 2)), fade = (1 - age / 1.1f);
    p = p + P2{go * 150 + 26 * std::sin(age * 5 + i), -go * (30 + 90 * rnd(i, 3)) + 60 * age * age};
    if (i % 3 == 0) b.dab(p.x, p.y, 12 + go * 46, 7 + go * 20, -.3f, c, .11f * fade * fade, .5f);
    else b.dab(p.x, p.y, 2.2f + 2 * rnd(i, 4), 1.8f, 0, c, .95f * fade);
  }
}

/** A parcel of sand at (`cx`, `cy`), `r` half as wide, tied with a twist of wind; `form` 0 to 1 gathers it, `crumbs` lets it fall apart. */
inline void parcel(const Brush& b, float cx, float cy, float r, float turn, float form, float t, float crumbs = 0) {
  static const Pal sand(0x4a1c30, 0x8a3a34, 0xc9612f, 0xf19a48, 0xffd796);
  const float ca = std::cos(turn), sa = std::sin(turn);
  b.fill(cx - r * 1.7f, cy - r * 1.7f, cx + r * 1.7f, cy + r * 1.7f, [&](F x, F y, V3& c, F& a) {
    F dx = (x - F(cx)) * F(1 / r), dy = (y - F(cy)) * F(1 / r), u = dx * F(ca) + dy * F(sa), v = dy * F(ca) - dx * F(sa);
    F crumble = (fbm2(u * F(7.f) + F(3.f), v * F(7.f), 80) - F(.5f)) * F(.16f);
    // Three faces of a soft box: the front, the lid above it, the side to the right.
    auto box = [&](F px, F py, float hx, float hy, float round) { F ax = vabs(px) - F(hx - round), ay = vabs(py) - F(hy - round); return vsqrt(sq(vmax(ax, 0.f)) + sq(vmax(ay, 0.f))) + vmin(vmax(ax, ay), 0.f) - F(round); };
    F front = box(u + F(.12f), v - F(.16f), .84f, .72f, .16f);
    F lid = box(u + F(.12f) - (F(-.56f) - v) * F(.9f) * F(.5f) - F(.12f), v + F(.68f), .84f, .20f, .1f);
    F side = box(u - F(.84f), v - F(.0f) + (u - F(.84f)) * F(.55f), .17f, .74f, .1f);
    F all = vmin(front, vmin(lid, side)) + crumble;
    F grain = (noise2(u * F(41.f) + v * F(23.f), v * F(41.f) - u * F(23.f), 81) + noise2(u * F(70.f) - v * F(50.f), v * F(70.f) + u * F(50.f), 84)) * F(.5f) - F(.5f);
    F marks = bristle(u * F(240.f), v * F(170.f), 82) * F(.3f) + grain * F(.42f);
    F tone = F(.6f) - v * F(.12f) - u * F(.1f) + marks;
    tone = sel(side < front, F(.24f) + marks, tone);
    tone = sel(vmin(front, side) > lid, F(.86f) + marks, tone);
    tone -= smooth(F(-.09f), F(0.f), front) * smooth(F(.1f), F(0.f), vabs(v + F(.52f))) * F(.12f);
    c = ramp(sand, tone, .3f);
    // The string: two bands of moving wind with a shadow under them.
    F wave = vsin(v * F(5.f) + F(t * 7)) * F(.03f), wave2 = vsin(u * F(5.f) - F(t * 7)) * F(.03f);
    F s1 = vabs(u + F(.12f) + wave), s2 = vabs(v - F(.16f) + wave2);
    F band = vmax(F(1.f) - smooth(F(.045f), F(.075f), s1), (F(1.f) - smooth(F(.045f), F(.075f), s2)));
    F under = vmax(F(1.f) - smooth(F(.07f), F(.16f), vabs(u + F(.09f) + wave)), F(1.f) - smooth(F(.07f), F(.16f), vabs(v - F(.21f) + wave2)));
    c = c * (F(1.f) - under * F(.45f));
    c = mix(c, wide(hex(0xffeccb)) * (F(.85f) + F(.35f) * noise2((u + v) * F(9.f) - F(t * 6), u * F(3.f), 83)), band);
    F gone = smooth(F(form * (1 - crumbs) * 1.25f - .22f), F(form * (1 - crumbs) * 1.25f), fbm2(u * F(3.f), v * F(3.f), 85));
    a = (F(1.f) - smooth(F(-.015f), F(.03f), all)) * (F(1.f) - gone);
  });
  float tie = ease(.55f, 1, form);
  if (tie <= 0) return;
  auto at = [&](float u, float v) { return P2{cx + (u * ca - v * sa) * r, cy + (v * ca + u * sa) * r}; };
  float w = .05f * std::sin(t * 8);
  for (int s = -1; s <= 1; s += 2) {
    Curve loop({at(-.12f, -.66f), at(-.12f + s * .34f * tie, -1.02f - w * s), at(-.12f + s * .62f * tie, -.98f + w), at(-.12f + s * .5f * tie, -.74f), at(-.12f, -.64f)}, 10);
    stroke(b, loop, r * .05f, r * .035f, hex(0xe0a368), hex(0xfff0d2), tie);
    Curve tail({at(-.12f, -.64f), at(-.12f + s * .3f * tie, -.5f + w), at(-.12f + s * .52f * tie, -.42f - w * 2), at(-.12f + s * .78f * tie, -.5f + w * 3)}, 10);
    stroke(b, tail, r * .045f, r * .008f, hex(0xe0a368), hex(0xfff0d2), tie);
  }
  b.dab(at(-.12f, -.66f).x, at(-.12f, -.66f).y, r * .1f, r * .08f, 0, hex(0xffe3b4), tie);
}

/** A red feather whose quill lies at `p` and points along `angle`; `curl` bends it and `flat` narrows it as it turns in the air. */
inline void feather(const Brush& b, P2 p, float length, float angle, float curl, float flat, float shadow, P3 light = {1, 1, 1}) {
  static const Pal red(0x4c0a1c, 0x9c1022, 0xe3202b, 0xff4a35, 0xff9a62);
  const float ca = std::cos(angle), sa = std::sin(angle), m = length * 1.15f;
  if (shadow > 0) {
    b.fill(p.x - m, p.y - m, p.x + m, p.y + m, [&](F x, F y, V3& c, F& a) {
      F dx = x - F(p.x + 8), dy = y - F(p.y + 15), u = (dx * F(ca) + dy * F(sa)) * F(1 / length), v = (dy * F(ca) - dx * F(sa)) * F(1 / length) - u * (F(1.f) - u) * F(curl);
      F w = vsqrt(sat(u * F(1.6f))) * vsqrt(sat((F(1.02f) - u) * F(1.8f))) * F(.15f * flat);
      c = V3(.015f, .01f, .04f); a = (F(1.f) - smooth(w - F(.03f), w + F(.05f), vabs(v))) * smooth(F(-.02f), F(.1f), u) * (F(1.f) - smooth(F(.94f), F(1.04f), u)) * F(shadow);
    });
  }
  b.fill(p.x - m, p.y - m, p.x + m, p.y + m, [&](F x, F y, V3& c, F& a) {
    F dx = x - F(p.x), dy = y - F(p.y), u = (dx * F(ca) + dy * F(sa)) * F(1 / length), v = (dy * F(ca) - dx * F(sa)) * F(1 / length) - u * (F(1.f) - u) * F(curl);
    F half = vsqrt(sat((u - F(.16f)) * F(3.4f))) * vsqrt(sat((F(1.f) - u) * F(2.4f))) * F(.128f * flat), av = vabs(v);
    // Barbs run forward from the shaft; now and then two of them part.
    F barb = u - av * F(1.5f), cut = noise2(barb * F(26.f), sel(v > F(0.f), F(3.f), F(8.f)), 88);
    half *= F(1.f) - smooth(F(.74f), F(.86f), cut) * F(.5f);
    half += (noise2(barb * F(90.f), F(2.f), 89) - F(.5f)) * F(.012f);
    F px(1.2f * b.k / length);
    F vane = (F(1.f) - smooth(half - px, half + px, av)) * smooth(F(.15f), F(.2f), u) * (F(1.f) - smooth(F(.982f), F(.995f), u));
    F down = vexp(sq((u - F(.17f)) * F(1 / .05f)) * F(-1.f)) * (F(1.f) - smooth(F(.03f), F(.08f), av + noise2(u * F(80.f), v * F(60.f), 87) * F(.04f)));
    F shaft = (F(1.f) - smooth(F(.008f), F(.008f) + px, av + smooth(F(.6f), F(1.f), u) * F(.006f))) * smooth(F(-.01f), F(.01f), u) * (F(1.f) - smooth(F(.95f), F(.98f), u));
    F tone = F(.56f) + sel(v < F(0.f), F(.16f), F(-.12f)) + (noise2(barb * F(60.f), av * F(8.f), 86) - F(.5f)) * F(.5f) - smooth(F(.8f), F(1.f), u) * F(.16f);
    c = ramp(red, tone, .35f) * wide(light);
    c = mix(c, wide(hex(0xffd9c0)) * wide(light), vmax(shaft, down * F(.7f)));
    a = vmax(vmax(vane, shaft), down * F(.8f));
  });
}
