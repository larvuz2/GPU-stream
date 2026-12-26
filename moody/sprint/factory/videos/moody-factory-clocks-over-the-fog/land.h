/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The hills at night: painted sheets, one behind the other, with fog between them that is worked out anew for every frame.
 *
 * A shell of light leaves a clock as a sphere. Where it cuts the flat of a sheet it is a circle, and it reaches the far sheets before
 * the near ones, so one shell shows as a thin ring on every hill and in every bank of fog, each a little behind the last.
 */
#pragma once
#include "actors.h"

inline float one(F v) { return _mm512_cvtss_f32(v.v); }
constexpr float LEFT = -260, WIDE = 1600;

/** A shell on its way: where its clock hangs, how far it has come, its color, and how bright it is. */
struct Shell { P2 from; float gone; P3 c; float power = 1; };
/** Its radius on a sheet at `depth`, 0 far to 1 near. */
inline float reach(const Shell& s, float depth) { float a = 90 + 420 * depth, q = s.gone * s.gone - a * a; return s.gone > 0 && q > 0 ? std::sqrt(q) : -1; }

/** The light of all shells at a place: `line` is the thin ring, `after` the milky glow it leaves behind. */
inline void shine(const std::vector<Shell>& shells, float depth, F x, F y, V3& line, V3& after) {
  line = after = V3(0.f);
  if (shells.empty()) return;
  F wob = (fbm2(x * F(.0045f), y * F(.0045f), 60) - F(.5f)) * F(22.f) + (noise2(x * F(.021f), y * F(.021f), 61) - F(.5f)) * F(3.f), thin = F(.55f) + noise2(x * F(.013f), y * F(.013f), 62) * F(.9f);
  for (const Shell& s : shells) {
    float r = reach(s, depth);
    if (r < 0 || s.power <= 0) continue;
    F d = vsqrt(sq(x - F(s.from.x)) + sq(y - F(s.from.y))) + wob * F(std::min(1.f, r / 400)) - F(r);
    float fade = s.power / (1 + r * .0007f);
    F l = vexp(-sq(d * F(1 / 5.5f))) * thin + vexp(-sq(d * F(1 / 20.f))) * F(.22f), a = sel(d < F(0.f), vexp(d * F(1 / 120.f)), vexp(-d * F(1 / 14.f)));
    line += wide(s.c) * (l * F(fade)); after += wide(s.c) * (a * F(fade * .42f));
  }
}
/** Like `shine`, on a surface whose depth changes from place to place, so that a ring runs from a wall onto the ground in one line. */
inline void flow(const std::vector<Shell>& shells, F depth, F x, F y, V3& line, V3& after) {
  line = after = V3(0.f);
  F wob = (fbm2(x * F(.0045f), y * F(.0045f), 60) - F(.5f)) * F(22.f), thin = F(.55f) + noise2(x * F(.013f), y * F(.013f), 62) * F(.9f), plane = sq(F(90.f) + depth * F(420.f));
  for (const Shell& s : shells) {
    if (s.gone <= 0 || s.power <= 0) continue;
    F q = F(s.gone * s.gone) - plane, r = vsqrt(vmax(q, 0.f)), there = smooth(F(0.f), F(9000.f), q);
    F d = vsqrt(sq(x - F(s.from.x)) + sq(y - F(s.from.y))) + wob * vmin(r * F(1 / 400.f), 1.f) - r;
    F fade = there * F(s.power) / (F(1.f) + r * F(.0007f));
    line += wide(s.c) * ((vexp(-sq(d * F(1 / 5.5f))) * thin + vexp(-sq(d * F(1 / 20.f))) * F(.22f)) * fade);
    after += wide(s.c) * (sel(d < F(0.f), vexp(d * F(1 / 120.f)), vexp(-d * F(1 / 14.f))) * fade * F(.42f));
  }
}
/** How much of the ring's light lies on something small at a place: for the figures. */
inline float touch(const Shell& s, float depth, P2 p) { float r = reach(s, depth); if (r < 0) return 0; float d = len(p - s.from) - r; return s.power * (std::exp(-d * d / 1800) * 1.5f + (d < 0 ? std::exp(d / 130) * .28f : 0)); }

/** A pine: tiers whose tips hang, lighter on the side of the moon. */
inline void pine(const Brush& b, float x, float y, float h, P3 dark, P3 lit, int seed) {
  float w = h * (.17f + .08f * rnd(seed, 1)), tiers = 5 + std::floor(rnd(seed, 2) * 4), bend = (rnd(seed, 3) - .5f) * .08f * h;
  b.fill(x - w * 1.5f, y - h * 1.04f, x + w * 1.5f, y + 6, [&](F X, F Y, V3& c, F& a) {
    F v = (F(y) - Y) * F(1 / h), dx = X - F(x) - v * v * F(bend), ax = vabs(dx) * F(1 / w);
    F hang = v + ax * F(.10f) + (noise2(X * F(9 / w), Y * F(9 / w), seed & 63) - F(.5f)) * F(.05f);
    F saw = fract(hang * F(tiers)), half = (F(1.f) - vmin(vmax(hang, 0.f), 1.f)) * (F(.52f) + F(.62f) * (F(1.f) - saw)) + F(.015f);
    F e = F(b.k * 1.2f / w);
    a = (F(1.f) - smooth(half - e, half + e, ax)) * smooth(F(.05f), F(.07f), v) * (F(1.f) - smooth(F(.985f), F(1.02f), v));
    F trunk = (F(1.f) - smooth(F(.035f), F(.05f), ax)) * smooth(F(-.02f), F(0.f), v) * (F(1.f) - smooth(F(.2f), F(.3f), v));
    a = vmax(a, trunk);
    F tone = sat(F(.25f) + dx * F(.45f / w) + saw * F(.35f) - F(.1f) + (noise2(X * F(16 / w), Y * F(16 / w), 63) - F(.5f)) * F(.5f));
    c = mix(wide(dark), wide(lit), tone);
  });
}
/** A round tree of many leaves, thin where the sky shows through. */
inline void leafy(const Brush& b, float x, float y, float h, P3 dark, P3 lit, int seed) {
  stroke(b, Curve({{x, y + 6}, {x + h * .03f, y - h * .3f}, {x - h * .02f, y - h * .62f}}), h * .035f, h * .015f, dark * .5f, dark);
  for (float s : {-1.f, 1.f}) stroke(b, Curve({{x + h * .02f, y - h * .28f}, {x + s * h * .13f, y - h * .45f}, {x + s * h * .20f, y - h * .62f}}), h * .016f, h * .006f, dark * .5f, dark);
  for (int i = 0; i < 230; ++i) {
    float a = rnd(seed + i, 5) * 6.28f, r = std::sqrt(rnd(seed + i, 6)), px = x + std::cos(a) * r * h * .33f, py = y - h * .66f + std::sin(a) * r * h * .30f, q = clamp01(.5f - std::sin(a) * r * .45f + std::cos(a) * r * .2f + (rnd(seed + i, 8) - .5f) * .5f);
    b.dab(px, py, h * (.022f + .03f * rnd(seed + i, 7)), h * .018f, rnd(seed + i, 9) * 3, lerp(dark, lit, q), .92f);
  }
}
/** Blades of grass along a line of ground. */
template <class H> void blades(const Brush& b, const H& ground, float x0, float x1, int n, float tall, P3 dark, P3 lit, int seed, float sway = 0, float t = 0) {
  for (int i = 0; i < n; ++i) {
    float x = lerp(x0, x1, rnd(seed + i, 11)), h = tall * (.35f + .9f * rnd(seed + i, 12) * rnd(seed + i, 13)), y = ground(x) + 5, lean = (rnd(seed + i, 14) - .35f) * h * .7f + sway * h * .16f * std::sin(t * 1.7f + x * .011f + rnd(seed + i, 15));
    if (!b.sees(x - h, y - h, x + h, y)) continue;
    P3 c = lerp(dark, lit, rnd(seed + i, 16));
    stroke(b, Curve({{x, y}, {x + lean * .3f, y - h * .55f}, {x + lean, y - h}}, h * .22f), tall * .022f + .7f, .35f, c * .55f, c);
  }
}

/** The house with the orange window: field stone, a mossy slate roof, a chimney, a plank door that opens by `open`. Feet of the wall at `at`. */
inline void hut(const Brush& b, P2 at, float s, float open, float lit, float t, P3 dim = {1, 1, 1}) {
  const V3 night = wide(dim);
  auto X = [&](float x) { return at.x + x * s; }; auto Y = [&](float y) { return at.y + y * s; };
  // Walls.
  b.fill(X(-1.05f), Y(-.95f), X(1.05f), Y(.05f), [&](F x, F y, V3& c, F& a) {
    F u = (x - F(at.x)) * F(1 / s), v = (y - F(at.y)) * F(1 / s), e(b.k / s);
    a = (F(1.f) - smooth(F(.94f) - e, F(.94f) + e, vabs(u) + (noise2(v * F(14.f), F(1.f), 71) - F(.5f)) * F(.03f))) * (F(1.f) - smooth(F(-.0f), F(.0f) + e * F(2.f), v - noise2(u * F(9.f), F(2.f), 72) * F(.03f)));
    F row = v * F(10.f) + (noise2(u * F(2.f), v * F(2.f), 73) - F(.5f)) * F(.8f);
    Cells q = cells(u * F(5.2f) + vfloor(row) * F(.37f), row);
    F joint = smooth(F(.03f), F(.13f), q.wall);
    c = mix(wide(hex(0x4d5462)), wide(hex(0x97a0ac)), q.id * F(.8f) + fbm2(u * F(20.f), v * F(20.f), 74) * F(.4f) - F(.1f)) * mix(F(.32f), F(1.f), joint) * (F(.62f) + F(.4f) * smooth(F(-.0f), F(-.5f), v)) * (F(1.f) - F(.55f) * smooth(F(-.74f), F(-.88f), v)) * night;
  });
  // Window, with a sill, a frame, and a curtain; the light inside comes from low on the right.
  const float wx = -.42f, wy = -.50f;
  b.fill(X(wx - .30f), Y(wy - .28f), X(wx + .30f), Y(wy + .30f), [&](F x, F y, V3& c, F& a) {
    F u = (x - F(X(wx))) * F(1 / s), v = (y - F(Y(wy))) * F(1 / s), e(b.k / s);
    F frame = slab(u, v, 0, 0, .235f, .215f, .01f), pane = vmin(vmin(slab(u, v, -.100f, -.093f, .088f, .080f, .004f), slab(u, v, .100f, -.093f, .088f, .080f, .004f)), vmin(slab(u, v, -.100f, .093f, .088f, .080f, .004f), slab(u, v, .100f, .093f, .088f, .080f, .004f)));
    a = F(1.f) - smooth(-e, e, vmin(frame, slab(u, v, 0, .235f, .275f, .025f, .01f)));
    F glow = vexp(-(sq((u - F(.05f)) * F(4.2f)) + sq((v - F(.06f)) * F(4.6f)))), curtain = smooth(F(.09f), F(.13f), vabs(u) + v * F(.12f)) * (F(.72f) + F(.28f) * vsin(u * F(120.f)));
    V3 in = wide(WINDOW) * (F(1.25f) + glow * F(2.6f)) * (F(1.f) - curtain * F(.55f)) * F(lit) + V3(F(.010f), F(.014f), F(.024f)) * F(1 - lit);
    c = mix(in, wide(hex(0x5a4636)) * F(.55f) * night, smooth(-e, e, pane));
  });
  // The doorway, what is in it, and the leaf that swings in front of it.
  b.fill(X(.16f), Y(-.74f), X(.90f), Y(.03f), [&](F x, F y, V3& c, F& a) {
    F u = (x - F(X(.46f))) * F(1 / s), v = (y - F(at.y)) * F(1 / s), e(b.k / s);
    F frame = slab(u, v, 0, -.33f, .235f, .365f, .02f), hole = slab(u, v, 0, -.31f, .19f, .33f, .008f);
    a = F(1.f) - smooth(-e, e, frame);
    F glow = vexp(-(sq((u + F(.04f)) * F(3.6f)) + sq((v + F(.36f)) * F(2.6f))));
    V3 in = wide(WINDOW) * (F(.70f) + glow * F(1.5f));
    in = mix(in, wide(WINDOW) * F(.10f), F(1.f) - smooth(-e, e, vmin(slab(u, v, .12f, -.12f, .08f, .012f, .004f), vmin(slab(u, v, .07f, -.05f, .008f, .07f, .002f), slab(u, v, .17f, -.05f, .008f, .07f, .002f)))));
    c = mix(in * F(lit), wide(hex(0x4a382c)) * F(.7f) * night, smooth(-e, e, hole));
    // The hinge is on the right. An open leaf is seen thinner, and its edge catches the light.
    float w = .38f * std::cos(open * 1.32f), tall = 1 + .06f * std::sin(open * 1.32f);
    F k = (F(.19f) - u) * F(1 / w), vy = v * F(1.f) * (F(1.f) - k * F((tall - 1)));
    F leaf = vmax(vmax(-k, k - F(1.f)) * F(w), vmax(-vy - F(.64f), vy - F(.02f)));
    F plank = fract(k * F(4.f)), gap = smooth(F(.02f), F(.07f), vmin(plank, F(1.f) - plank)), wood = noise2(k * F(30.f), v * F(3.f), 75);
    V3 door = mix(wide(hex(0x3d5a55)), wide(hex(0x5f8078)), wood) * mix(F(.3f), F(1.f), gap) * F(1.f - .35f * open) * night;
    F bar = vmin(vabs(v + F(.52f)), vabs(v + F(.13f))); door = mix(door, wide(hex(0x1c1a1a)), (F(1.f) - smooth(F(.014f), F(.018f), bar)) * F(.8f));
    F knob = vsqrt(sq((k - F(.88f)) * F(w)) + sq(v + F(.32f))); door = mix(door, wide(hex(0xc9a25a)), F(1.f) - smooth(F(.014f), F(.019f), knob));
    door += wide(WINDOW) * (vexp((k - F(1.f)) * F(16.f)) * F(open > .02f ? 1.6f * lit : 0));
    F on = F(1.f) - smooth(-e, e, leaf);
    c = mix(c, door, on); a = vmax(a, on);
  });
  // The roof: slates in rows, an eave that throws a shadow, moss.
  b.fill(X(-1.2f), Y(-1.62f), X(1.2f), Y(-.72f), [&](F x, F y, V3& c, F& a) {
    F u = (x - F(at.x)) * F(1 / s), v = (y - F(at.y)) * F(1 / s), e(b.k * 1.5f / s);
    F up = (F(-.80f) - v) * F(1 / .66f), sag = vsin((u + F(1.f)) * F(1.57f)) * F(.02f), half = F(1.10f) - up * F(.24f);
    a = (F(1.f) - smooth(-e, e, vabs(u) - half)) * smooth(-e, e, up + sag * F(1.5f)) * (F(1.f) - smooth(-e, e, up - F(1.f) + sag * F(2.f)));
    F row = up * F(9.f), r = vfloor(row), k = fract(row), col = u * F(9.f) / (F(1.f) - up * F(.18f)) + r * F(.5f), id = hash2(_mm512_cvtps_epi32(r.v), _mm512_cvtps_epi32(vfloor(col).v), 76), side = vabs(fract(col) - F(.5f));
    F moss = smooth(F(.52f), F(.70f), fbm2(u * F(3.f), v * F(4.f), 77) + (F(1.f) - up) * F(.12f));
    c = mix(wide(hex(0x3b4557)), wide(hex(0x8592a6)), id * F(.7f) + up * F(.3f)) * mix(F(.42f), F(1.f), smooth(F(0.f), F(.25f), k)) * mix(F(.5f), F(1.f), smooth(F(.5f), F(.44f), side));
    c = mix(c, wide(hex(0x4d6b52)) * (F(.5f) + id * F(.6f)), moss * F(.75f)) * night;
  });
  // Chimney and smoke.
  b.fill(X(.46f), Y(-1.86f), X(.80f), Y(-1.36f), [&](F x, F y, V3& c, F& a) {
    F u = (x - F(X(.63f))) * F(1 / s), v = (y - F(at.y)) * F(1 / s), e(b.k / s);
    a = F(1.f) - smooth(-e, e, vmin(slab(u, v, 0, -1.58f, .115f, .20f, .01f), slab(u, v, 0, -1.77f, .145f, .035f, .01f)));
    Cells q = cells(u * F(9.f), v * F(12.f)); c = mix(wide(hex(0x565c68)), wide(hex(0x9aa0a8)), q.id) * mix(F(.4f), F(1.f), smooth(F(.03f), F(.12f), q.wall)) * (F(.8f) + u * F(2.f)) * night;
  });
  if (t >= 0) for (int i = 0; i < 9; ++i) { float q = std::fmod(t * .16f + i / 9.f, 1.f); b.light(X(.63f) + s * (q * q * .75f + .05f * std::sin(t + i * 2)), Y(-1.86f - q * 1.1f), s * (.07f + .30f * q), {.30f, .34f, .42f}, .30f * (1 - q) * std::min(1.f, q * 8)); }
}

/** An ordinary street: three houses that share their walls, a pavement, and a road that is still wet. The lamp's own light is added later. */
inline void houses(const Brush& b) {
  struct House { float x0, x1, eave, peak; P3 wall; bool brick; };
  const House row[4] = {{500, 742, 838, 716, hex(0xa8705f), true}, {742, 968, 792, 664, hex(0x9fb0ac), false}, {968, 1230, 850, 730, hex(0x94687c), true}, {1230, 1500, 800, 690, hex(0xa89f8a), false}};
  const float foot = 1236;
  int n = 0;
  for (const House& h : row) {
    const float w = h.x1 - h.x0, mid = (h.x0 + h.x1) * .5f; const int id = n++;
    // The roof with its tiles, the wall, a gutter with a down pipe.
    b.fill(h.x0 - 14, h.peak - 6, h.x1 + 14, h.eave + 20, [&](F x, F y, V3& c, F& a) {
      F up = (F(h.eave + 8) - y) * F(1 / (h.eave + 8 - h.peak)), e(b.k / 60);
      a = smooth(-e, e, up) * (F(1.f) - smooth(F(1) - e, F(1) + e, up)) * (F(1.f) - smooth(F(-b.k), F(b.k), vabs(x - F(mid)) - F(w * .5f + 9)));
      F r = up * F(11.f), ir = vfloor(r), q = x * F(1 / 15.f) + ir * F(.5f), k = hash2(_mm512_cvtps_epi32(ir.v), _mm512_cvtps_epi32(vfloor(q).v), 131 + id);
      c = mix(wide(hex(0x343b4e)), wide(hex(0x6f7b92)), k * F(.55f) + up * F(.35f)) * mix(F(.5f), F(1.f), smooth(F(0.f), F(.25f), fract(r))) * mix(F(.75f), F(1.f), smooth(F(.5f), F(.42f), vabs(fract(q) - F(.5f))));
    });
    b.fill(h.x0, h.eave, h.x1, foot, [&](F x, F y, V3& c, F& a) {
      a = F(1.f);
      F r = (y - F(h.eave)) * F(1 / 11.f), ir = vfloor(r), q = x * F(1 / 25.f) + ir * F(.5f), k = hash2(_mm512_cvtps_epi32(ir.v), _mm512_cvtps_epi32(vfloor(q).v), 141 + id);
      F joint = smooth(F(0.f), F(.16f), fract(r)) * smooth(F(.5f), F(.44f), vabs(fract(q) - F(.5f))), stain = fbm2(x * F(.012f), y * F(.02f), 151 + id);
      F tone = (F(.62f) + stain * F(.6f)) * (F(1.f) - F(.45f) * vexp((F(h.eave) - y) * F(1 / 22.f))) * (F(1.f) - F(.30f) * smooth(F(foot - 90), F(foot), y + stain * F(60.f)));
      c = wide(h.wall) * tone * (h.brick ? mix(F(.55f), F(1.f), joint) * (F(.72f) + k * F(.5f)) : F(.95f) + bristle(x, y * F(.4f), 161) * F(.2f));
      c = c * (F(1.f) - F(.55f) * vexp(-vabs(x - F(h.x0 + 4)) * F(1 / 5.f)));
    });
    b.fill(h.x0 - 10, h.eave - 3, h.x1 + 10, h.eave + 9, [&](F, F y, V3& c, F& a) { a = F(.95f); c = mix(wide(hex(0x8b93a0)), wide(hex(0x2b303c)), (y - F(h.eave - 3)) * F(1 / 12.f)); });
    b.fill(h.x1 - 20, h.eave + 6, h.x1 - 12, foot, [&](F x, F, V3& c, F& a) { a = F(.95f); c = mix(wide(hex(0x7d8593)), wide(hex(0x2b303c)), (x - F(h.x1 - 20)) * F(1 / 8.f)); });
    // A chimney with two pots.
    b.fill(h.x0 + 26, h.peak - 62, h.x0 + 84, h.peak + 34, [&](F x, F y, V3& c, F& a) {
      F d = vmin(slab(x, y, h.x0 + 55, h.peak - 4, 21, 32, 2), vmin(slab(x, y, h.x0 + 45, h.peak - 45, 7, 13, 2), slab(x, y, h.x0 + 65, h.peak - 43, 7, 11, 2)));
      a = F(1.f) - smooth(F(-b.k), F(b.k), d); c = wide(h.wall) * (F(.5f) + fbm2(x * F(.1f), y * F(.2f), 171) * F(.5f)) * mix(F(.6f), F(1.f), smooth(F(0.f), F(.2f), fract(y * F(.1f))));
    });
    // Windows: a stone lintel, a sash, a curtain, now and then a pale light or a plant.
    auto window = [&](float cx, float cy, int k) {
      const float lit = (k * 7 + id * 3) % 5 == 0 ? .75f : (k * 5 + id) % 4 == 1 ? .28f : 0;
      b.fill(cx - 44, cy - 56, cx + 44, cy + 60, [&](F x, F y, V3& c, F& a) {
        F out = vmin(slab(x, y, cx, cy, 32, 45, 2), vmin(slab(x, y, cx, cy - 49, 39, 6, 1), slab(x, y, cx, cy + 49, 41, 5, 1))), pane = vmin(slab(x, y, cx, cy - 20, 26, 17, 1), slab(x, y, cx, cy + 20, 26, 17, 1));
        a = F(1.f) - smooth(F(-b.k), F(b.k), out);
        F drape = smooth(F(12.f), F(17.f), vabs(x - F(cx)) + (y - F(cy)) * F(.12f)), fold = F(.7f) + F(.3f) * vsin(x * F(.9f));
        V3 in = mix(V3(F(.020f), F(.030f), F(.055f)), V3(F(1.9f), F(1.75f), F(1.35f)), F(lit)); in = mix(in, in * F(.4f) + V3(F(.10f), F(.11f), F(.13f)) * fold * F(.3f + lit * 2), drape);
        c = mix(in, wide(hex(0xb9bcc0)) * F(.55f), smooth(F(-b.k), F(b.k), pane));
      });
      if (k % 3 == 1) for (int i = 0; i < 26; ++i) b.dab(cx - 26 + 52 * rnd(i + k * 40, 181), cy + 38 - 16 * rnd(i + k * 40, 182), 5, 3, rnd(i, 183) * 3, lerp(hex(0x2d4a38), i % 5 ? hex(0x6f9a72) : hex(0xc98aa0), rnd(i, 184)), .95f);
    };
    window(h.x0 + w * .27f, h.eave + 88, id * 4); window(h.x0 + w * .72f, h.eave + 88, id * 4 + 1);
    const bool left = id & 1; window(h.x0 + w * (left ? .72f : .27f), foot - 118, id * 4 + 2);
    const float dx = h.x0 + w * (left ? .27f : .72f); const P3 paint = id == 0 ? hex(0x2f6a70) : id == 1 ? hex(0x7c3a52) : hex(0x3d5a86);
    b.fill(dx - 48, foot - 176, dx + 48, foot + 10, [&](F x, F y, V3& c, F& a) {
      F frame = slab(x, y, dx, foot - 78, 36, 86, 2), leaf = slab(x, y, dx, foot - 68, 29, 70, 1), light = slab(x, y, dx, foot - 151, 28, 9, 1), step = slab(x, y, dx, foot + 2, 44, 7, 2);
      a = F(1.f) - smooth(F(-b.k), F(b.k), vmin(frame, step));
      F panel = vabs(vmin(slab(x, y, dx, foot - 98, 18, 26, 2), slab(x, y, dx, foot - 36, 18, 22, 2)));
      V3 wood = wide(paint) * (F(.8f) + noise2(x * F(.6f), y * F(.03f), 185) * F(.4f)) * (F(1.f) - F(.5f) * vexp(-panel * F(.7f)));
      F knob = vsqrt(sq(x - F(dx + 21)) + sq(y - F(foot - 68))); wood = mix(wood, wide(hex(0xd8c48c)), F(1.f) - smooth(F(2.6f), F(3.8f), knob));
      c = mix(wood, wide(hex(0xc2c3c0)) * F(.6f), smooth(F(-b.k), F(b.k), leaf)); c = mix(c, V3(F(.42f), F(.40f), F(.33f)), F(1.f) - smooth(F(-b.k), F(b.k), light)); c = mix(c, wide(hex(0x8f959c)), F(1.f) - smooth(F(-b.k), F(b.k), step));
    });
  }
  // Pavement, curb, and a wet road of setts.
  b.fill(LEFT, foot, LEFT + WIDE, 1920, [&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F z = F(260.f) / (y - F(foot - 150)), px = (x - F(800.f)) * z, pz = z * F(620.f);
    F slabs = smooth(F(0.f), F(.05f), fract(px * F(1 / 74.f))) * smooth(F(0.f), F(.10f), fract((y - F(foot)) * F(1 / 22.f)));
    V3 walk = wide(hex(0x6d7683)) * (F(.6f) + fbm2(px * F(.03f), pz * F(.05f), 191) * F(.7f)) * mix(F(.6f), F(1.f), slabs);
    Cells q = cells(px * F(1 / 30.f), pz * F(1 / 26.f)); F wet = smooth(F(.45f), F(.65f), fbm2(px * F(.006f), pz * F(.012f), 192));
    V3 road = mix(wide(hex(0x2a313f)), wide(hex(0x5c677a)), q.id * F(.7f)) * mix(F(.35f), F(1.f), smooth(F(.05f), F(.25f), q.wall)); road = mix(road, wide(hex(0x7f90ab)) * F(.75f), wet * F(.6f));
    F curb = y - F(foot + 96);
    c = sel(curb < F(0.f), walk, sel(curb < F(14.f), wide(hex(0xa3a9b0)) * (F(1.f) - curb * F(.045f)), road));
  });
  // A bicycle that leans on the wall, a bit crooked, with a basket.
  {
    const float x = 926, y = 1262, r = 41; const P3 dark = hex(0x14171e), steel = hex(0xa9b1bb), paint = hex(0x4f9a8a);
    auto line = [&](P2 a, P2 c, float w, P3 col) { stroke(b, Curve({{x + a.x, y + a.y}, {x + c.x, y + c.y}}, 0), w, w, col * .45f, col); };
    for (float s : {-1.f, 1.f}) {
      float cx = x + s * 62, cy = y - r;
      b.fill(cx - 50, cy - 50, cx + 50, cy + 50, [&](F X, F Y, V3& c, F& a) {
        F dx = (X - F(cx)) * F(1.06f) , dy = Y - F(cy), d = vsqrt(dx * dx + dy * dy), an = vatan2(dy, dx) * F(9 / PI);
        F tyre = F(1.f) - smooth(F(2.4f), F(3.6f), vabs(d - F(r - 3))), rimm = F(1.f) - smooth(F(.7f), F(1.7f), vabs(d - F(r - 7.5f))), spoke = (F(1.f) - smooth(F(.4f), F(1.1f), vabs(an - vfloor(an + F(.5f))) * d * F(PI / 9))) * (F(1.f) - smooth(F(r - 8), F(r - 7), d)) * F(.55f);
        a = vmax(tyre, vmax(rimm, spoke)); c = mix(wide(steel), wide(dark), tyre);
      });
    }
    P2 back{-62, -r}, crank{-8, -r + 4}, seat{-26, -92}, head{42, -96}, frontHub{62, -r};
    line(back, crank, 2.4f, paint); line(back, seat, 2.0f, paint); line(crank, seat, 3.0f, paint); line(crank, head, 3.2f, paint); line(seat, {43, -93}, 3.0f, paint); line({39, -108}, frontHub, 2.8f, steel);
    line({-27, -92}, {-31, -106}, 2.2f, steel); b.dab(x - 33, y - 109, 17, 5, -.08f, dark, 1); line({38, -108}, {33, -120}, 2.4f, steel); line({18, -118}, {52, -122}, 2.4f, steel); b.dab(x + 17, y - 118, 8, 3.4f, 0, dark, 1);
    b.fill(x + 46, y - 118, x + 92, y - 82, [&](F X, F Y, V3& c, F& a) { F d = slab(X, Y, x + 68, y - 101, 20, 14, 4); a = F(1.f) - smooth(F(-1), F(1), d); c = wide(hex(0xa0855a)) * (F(.55f) + F(.45f) * vabs(vsin(X * F(.55f)) * vsin(Y * F(.55f)))); });
    line(crank, {-2, -r + 22}, 2.f, steel); b.dab(x - 1, y - r + 24, 8, 2.6f, 0, dark, 1);
    b.fill(x - 40, y - 60, x + 20, y - 15, [&](F X, F Y, V3& c, F& a) { F d = vabs(vsqrt(sq(X - F(x - 8)) + sq(Y - F(y - r + 4))) - F(10)); a = F(1.f) - smooth(F(1.f), F(2.2f), d); c = wide(steel); });
  }
}

/** The painted sheets of the ridge and of the way to the hut. */
struct Land {
  Sheet far, mid, near, ridge, meadow, fore, street;
  static float farAt(float x) { return 745 - 70 * std::sin(x * .0043f + 1.2f) - 34 * std::sin(x * .0113f + .4f) - 10 * std::sin(x * .031f); }
  static float midAt(float x) { return 885 + 60 * std::sin(x * .0051f + 3.9f) + 26 * std::sin(x * .0137f) + 5 * std::sin(x * .043f); }
  static float nearAt(float x) { return 1080 - 95 * std::sin(x * .0037f + 2.35f) + 24 * std::sin(x * .0121f + 2) + 4 * std::sin(x * .05f); }
  static float ridgeAt(float x) { return 1326 + .00016f * (x - 520) * (x - 520) - 9 * std::sin(x * .013f + 1) + 3 * std::sin(x * .041f); }
  /** The meadow of the later shots: it dips after the walker and climbs to the hut. */
  static float meadowAt(float x) { float q = clamp01((x - 380) / 420); return 1265 - 165 * q * q * (3 - 2 * q) - 8 * std::sin(x * .017f); }

  template <class H> static void hill(const Brush& b, const H& at, P3 dark, P3 lit, int seed, float rough) {
    constexpr int N = 200; static_assert(N > 1);
    std::vector<float> line(int(WIDE) + 34);
    for (size_t i = 0; i < line.size(); ++i) line[i] = at(LEFT + float(i));
    b.fill(LEFT, 0, LEFT + WIDE, 1920, [&](F x, F y, V3& c, F& a) {
      __m512i i = _mm512_cvtps_epi32(clampf(x - F(LEFT), 0.f, WIDE + 24).v);
      F h(_mm512_i32gather_ps(i, line.data(), 4)), h2(_mm512_i32gather_ps(_mm512_add_epi32(i, _mm512_set1_epi32(8)), line.data(), 4));
      F d = y - h + (noise2(x * F(.09f), F(4.f), seed) - F(.5f)) * F(rough);
      a = smooth(F(-b.k * .8f), F(b.k * .8f), d);
      F slope = (h2 - h) * F(1 / 8.f), body = fbm2(x * F(.006f) + d * F(.002f), d * F(.013f) - x * F(.002f), seed + 3);
      F tone = F(.42f) + slope * F(1.0f) + (body - F(.5f)) * F(1.3f) + vexp(-d * F(1 / 26.f)) * F(.35f) - smooth(F(40.f), F(420.f), d) * F(.25f) + bristle(x + d * F(1.4f), d * F(.8f) - x * F(.1f), seed + 7) * F(.28f);
      c = mix(wide(dark), wide(lit), sat(tone));
    });
  }
  explicit Land(float S) : far(WIDE, 1920, S), mid(WIDE, 1920, S), near(WIDE, 1920, S), ridge(WIDE, 1920, S), meadow(WIDE, 1920, S), fore(WIDE, 1920, S), street(WIDE, 1920, S) {
    auto on = [&](Sheet& s, auto paint) { bands(s, [&](const Brush& q) { Brush b = q; b.ox = LEFT; paint(b); }); };
    on(far, [](const Brush& b) { hill(b, farAt, hex(0x56698c), hex(0x9fb1cf), 101, 5); });
    on(mid, [](const Brush& b) {
      P3 d = hex(0x2c3d58), l = hex(0x6d86a6);
      for (int i = 0; i < 210; ++i) { float x = LEFT + WIDE * rnd(i, 21), clump = std::sin(x * .013f + 2) + std::sin(x * .031f); if (clump < -.35f) continue; pine(b, x, midAt(x) + 7, 26 + 46 * rnd(i, 22) * rnd(i, 23) + 9 * clump, d * .75f, l * .8f, i); }
      hill(b, midAt, d, l, 111, 7);
      for (int i = 0; i < 260; ++i) { float x = LEFT + WIDE * rnd(i, 24), y = midAt(x) + 18 + 200 * rnd(i, 25), clump = std::sin(x * .021f + y * .02f); if (clump < .1f) continue; pine(b, x, y, 26 + 26 * rnd(i, 26), d * .7f, l * .72f, i + 300); }
    });
    on(near, [](const Brush& b) {
      P3 d = hex(0x18263a), l = hex(0x4c6c84);
      for (int i = 0; i < 95; ++i) { float x = LEFT + WIDE * rnd(i, 31), clump = std::sin(x * .011f + .6f) + .7f * std::sin(x * .027f + 1); if (clump < -.1f) continue; pine(b, x, nearAt(x) + 14, 62 + 120 * rnd(i, 32) * rnd(i, 33) + 22 * clump, d * .7f, l * .85f, i + 700); }
      hill(b, nearAt, d, l, 121, 10);
      for (int i = 0; i < 120; ++i) { float y = 60 + 230 * rnd(i, 34), x = LEFT + WIDE * rnd(i, 35); if (std::sin(x * .017f + y * .013f) < .25f) continue; pine(b, x, nearAt(x) + y, 70 + 60 * rnd(i, 36), d * .62f, l * .8f, i + 900); }
    });
    on(ridge, [](const Brush& b) {
      P3 d = hex(0x15221f), l = hex(0x5b7a56);
      hill(b, ridgeAt, d, l, 131, 14);
      blades(b, [](float x) { return ridgeAt(x); }, LEFT, LEFT + WIDE, 900, 44, d, l * 1.15f, 2000);
      blades(b, [](float x) { return ridgeAt(x) + 26 + 40 * rnd(int(x * 3), 41); }, LEFT, LEFT + WIDE, 900, 46, d, l, 4000);
    });
    on(meadow, [](const Brush& b) {
      P3 d = hex(0x172622), l = hex(0x64845c);
      hill(b, meadowAt, d, l, 141, 12);
      blades(b, [](float x) { return meadowAt(x); }, LEFT, LEFT + WIDE, 760, 34, d, l * 1.1f, 6000);
      // The path: pale earth, wider toward us, with two wheel tracks.
      b.fill(-260, 1080, 1340, 1920, [&](F x, F y, V3& c, F& a) {
        F q = sat((y - F(1105.f)) * F(1 / 330.f)), mid = mix(F(812.f), F(250.f), F(1.f) - sq(F(1.f) - q)) + vsin(q * F(5.2f)) * F(46.f) * (F(1.f) - q * F(.4f)), half = F(8.f) + q * F(105.f);
        F e = (vabs(x - mid) + (noise2(x * F(.05f), y * F(.09f), 78) - F(.5f)) * (F(6.f) + q * F(46.f))) / half;
        a = (F(1.f) - smooth(F(.82f), F(1.08f), e)) * smooth(F(1106.f), F(1114.f), y);
        F stones = cells(x * F(.055f), y * F(.10f)).id, track = vexp(-sq((e - F(.55f)) * F(5.f)));
        c = mix(wide(hex(0x4b4a48)), wide(hex(0xa39a88)), fbm2(x * F(.03f), y * F(.06f), 79) * F(.9f) + stones * F(.25f) - F(.08f) - track * F(.22f));
      });
      // A trodden way that leaves the path to the right, level and pale: the dog trots along it.
      b.fill(330, 1270, 1100, 1600, [&](F x, F y, V3& c, F& a) {
        F stalk = noise2(x * F(.19f) + y * F(.05f), y * F(.06f), 83), patchy = fbm2(x * F(.013f), y * F(.02f), 84);
        a = smooth(F(1276.f), F(1316.f), y) * (F(1.f) - smooth(F(1390.f), F(1590.f), y)) * smooth(F(340.f), F(440.f), x) * F(.80f);
        c = mix(wide(hex(0x34502f)), wide(hex(0x86a870)), sat(stalk * F(.26f) + patchy * F(.95f) - F(.08f)));
      });
      b.fill(300, 1270, 1000, 1390, [&](F x, F y, V3& c, F& a) {
        F half = (F(20.f) + (noise2(x * F(.031f), F(3.f), 80) - F(.5f)) * F(12.f)) * (F(1.f) - smooth(F(780.f), F(980.f), x)), e = vabs(y - F(1326.f) - vsin(x * F(.021f)) * F(4.f)) + (noise2(x * F(.23f), y * F(.10f), 81) - F(.5f)) * F(9.f);
        a = (F(1.f) - smooth(half - F(9.f), half + F(7.f), e)) * smooth(F(310.f), F(360.f), x) * F(.92f);
        c = mix(wide(hex(0x5e5a52)), wide(hex(0xaea28c)), fbm2(x * F(.03f), y * F(.09f), 82) * F(.8f) + cells(x * F(.06f), y * F(.14f)).id * F(.28f));
      });
      blades(b, [](float x) { return 1296 + 4 * std::sin(x * .021f); }, 390, 940, 130, 26, d, l * 1.25f, 9100);
      blades(b, [](float x) { return 1356 + 5 * std::sin(x * .021f); }, 390, 980, 260, 30, hex(0x263a28), l * 1.3f, 9400);
      blades(b, [](float x) { return 1384 + 170 * rnd(int(x * 3), 43); }, 420, 1080, 420, 34, hex(0x2b4229), l * 1.15f, 8000);
      // A dry wall that follows the path up to the hut, from where the trodden way has left it.
      for (int i = 20; i < 74; ++i) {
        float q = i / 74.f, x = lerp(470, 726, q) + 26 * std::sin(q * 5), y = lerp(1290, 1116, q * (1.6f - .6f * q)), s = lerp(27, 9, q);
        for (int row = 0; row < 3; ++row) { P3 c = lerp(hex(0x434b57), hex(0x98a2ac), rnd(i * 3 + row, 51)); b.dab(x + (rnd(i, 52 + row) - .5f) * s * .5f, y - row * s * .72f, s * (.62f + .25f * rnd(i, 55 + row)), s * .43f, (rnd(i, 58 + row) - .5f) * .5f, c * .4f, 1); b.dab(x + (rnd(i, 52 + row) - .5f) * s * .5f, y - row * s * .72f - s * .08f, s * (.52f + .22f * rnd(i, 55 + row)), s * .32f, (rnd(i, 58 + row) - .5f) * .5f, c, 1); }
      }
      leafy(b, 985, 1112, 330, hex(0x1b2f2b), hex(0x6d8f68), 9000);
      pine(b, 640, 1118, 170, hex(0x14241f), hex(0x4a6e5c), 9301); pine(b, 590, 1136, 130, hex(0x14241f), hex(0x4a6e5c), 9302); pine(b, 1085, 1120, 250, hex(0x14241f), hex(0x456656), 9303); pine(b, 1190, 1130, 300, hex(0x14241f), hex(0x456656), 9304);
      hut(b, {812, 1118}, 104, 0, 1, -1);
      blades(b, [](float x) { return 1124 + 4 * std::sin(x * .07f); }, 700, 940, 120, 20, d, l, 9500);
      blades(b, [](float x) { return meadowAt(x) + 60 + 90 * rnd(int(x * 3), 42); }, LEFT, 180, 260, 44, d, l, 9700);
      blades(b, [](float x) { return 1240 + 60 * rnd(int(x * 3), 42); }, 640, LEFT + WIDE, 460, 40, d, l, 9900);
    });
    on(fore, [](const Brush& b) {
      P3 d = hex(0x0d1519), l = hex(0x2c4241);
      auto g = [](float x) { return 1640 + 40 * std::sin(x * .006f + 2) + 10 * std::sin(x * .03f); };
      blades(b, g, LEFT, LEFT + WIDE, 620, 190, d, l, 12000);
      hill(b, [g](float x) { return g(x) - 22; }, d * .6f, d, 151, 24);
    });
    on(street, [](const Brush& b) { houses(b); });
  }
};

/** Where the ground has been painted already: inside a circle with a ragged edge. */
struct Known { P2 at; float r = 1e9f; bool bare = false; };

/** A look at the hills. */
struct View {
  float t; P2 cam{540, 960}; float zoom = 1; P2 gap{600, 520}; float gapSize = 380; float thick = 1, lift = 0;
  bool hutland = false; Known known{}; std::vector<Shell> shells; P2 lamp{0, 0}; float lampPower = 0; float lampReach = 260; float glowWindow = 0;
};
inline Brush through(const Brush& b, const View& v, float depth) { float p = .25f + .75f * depth; return b.view(540 + (v.cam.x - 540) * p, 960 + (v.cam.y - 960) * p, 1 + (v.zoom - 1) * p); }

/** Fog as a cloud that drifts and folds: 0 to 1. */
inline F mist(F x, F y, float t, int seed, float size = 1) {
  float k = .0021f / size;
  F wx = noise2(x * F(k * 1.7f) + F(t * .05f), y * F(k * 3.f) - F(t * .03f), seed) * F(1.6f);
  return fbm2(x * F(k) + wx - F(t * .045f), y * F(k * 2.6f) + wx * F(.7f) + F(t * .012f), seed + 1);
}

inline void sky(const Brush& s, const View& v) {
  Brush b = through(s, v, 0);
  b.all([&](F x, F y, V3& c, F& a) {
    a = F(1.f);
    F h = sat(y * F(1 / 900.f));
    c = mix(V3(F(.0045f), F(.008f), F(.021f)), V3(F(.030f), F(.052f), F(.095f)), h * h);
    // Stars, few and uneven.
    F gx = x * F(1 / 38.f), gy = y * F(1 / 38.f), ix = vfloor(gx), iy = vfloor(gy); __m512i i = _mm512_cvtps_epi32(ix.v), j = _mm512_cvtps_epi32(iy.v);
    F pick = hash2(i, j, 81), dx = gx - ix - F(.2f) - F(.6f) * hash2(i, j, 82), dy = gy - iy - F(.2f) - F(.6f) * hash2(i, j, 83), big = smooth(F(.70f), F(1.f), pick);
    F twinkle = F(.75f) + F(.25f) * vsin(F(v.t * 2.6f) + pick * F(400.f));
    c += V3(F(.8f), F(.9f), F(1.1f)) * (vexp(-(dx * dx + dy * dy) * F(420.f)) * big * twinkle * F(1.5f) * smooth(F(1000.f), F(500.f), y));
    // The clouds leave one gap, and the clock hangs in it.
    F away = vsqrt(sq(x - F(v.gap.x)) + sq((y - F(v.gap.y)) * F(1.2f)));
    F m = mist(x, y, v.t, 84, 1.25f), dens = smooth(F(.36f), F(.80f), m + smooth(F(v.gapSize * .55f), F(v.gapSize * 1.5f), away) * F(.42f) - F(.16f) + h * F(.10f));
    V3 line, after; shine(v.shells, .0f, x, y, line, after);
    V3 cloud = mix(V3(F(.030f), F(.045f), F(.078f)), V3(F(.105f), F(.145f), F(.215f)), smooth(F(.35f), F(.85f), m + h * F(.2f)));
    c = mix(c, cloud, dens * F(.92f)) + line * (F(.35f) + dens * F(.9f)) + after * (F(.06f) + dens * F(.35f));
  });
}

/** One sheet with the light on it, and the fog that lies in front of it. */
inline void sheet(const Brush& s, const View& v, const Sheet& p, float depth, float amb, float base, float top, float dens, int seed, bool gate, float lampOn) {
  Brush b = through(s, v, depth);
  float px = 540 + (v.cam.x - 540) * (.25f + .75f * depth); (void)px;
  b.all([&](F x, F y, V3& c, F& a) {
    V3 alb; F cov; sample(p, x - F(LEFT), vmin(y, F(1917.f)), alb, cov);  // under its last row a sheet goes on as it ends
    V3 line, after; shine(v.shells, depth, x, y, line, after);
    V3 light = V3(F(.17f), F(.225f), F(.33f)) * F(amb) + line * F(2.6f) + after * F(.75f);
    F q(0.f);
    if (v.lampPower > 0) {
      F dx = x - F(v.lamp.x), dy = (y - F(v.lamp.y)) * F(1.15f); q = vexp(-vsqrt(dx * dx + dy * dy + F(900.f)) * F(1 / v.lampReach)) * F(v.lampPower);
      light += wide(LAMP) * (q * F(lampOn * 2.6f));
    }
    V3 lit = alb * light + (line * F(.55f) + after * F(.05f)) * cov;
    if (gate) {
      // What nobody has told the map yet is bare paper. The edge is a dry brush, with a pencil line running ahead of it.
      F d = vsqrt(sq(x - F(v.known.at.x)) + sq(y - F(v.known.at.y))) + (fbm2(x * F(.008f), y * F(.011f), 85) - F(.5f)) * F(190.f) + (noise2(x * F(.045f), y * F(.06f), 86) - F(.5f)) * F(34.f) - F(v.known.r);
      F blank = smooth(F(-9.f), F(9.f), d);
      // Bare: not even the outline of what stands there is given away, only that the ground goes on.
      if (v.known.bare && depth > .9f) { F q = sat((x - F(380.f)) * F(1 / 420.f)), line = F(1265.f) - q * q * (F(3.f) - F(2.f) * q) * F(165.f); F stay = F(1.f) - blank * (F(1.f) - smooth(line - F(8.f), line + F(2.f), y)); cov = cov * stay; lit = lit * stay; }
      if (v.known.bare && depth < .9f) blank = F(0.f);
      F tooth = noise2(x * F(.35f), y * F(.35f), 87) * F(.5f) + noise2(x * F(.05f), y * F(.4f), 88) * F(.5f);
      V3 paper = V3(F(.215f), F(.240f), F(.275f)) * (F(.80f) + tooth * F(.28f)) + wide(LAMP) * (q * F(.22f));
      F lines = vabs(fract(d * F(1 / 34.f)) - F(.5f)) * F(34.f), pencil = (F(1.f) - smooth(F(.7f), F(2.2f), lines)) * vexp(-vmax(d, 0.f) * F(1 / 70.f)) * smooth(F(0.f), F(14.f), d);
      paper = mix(paper, V3(F(.05f), F(.10f), F(.12f)), pencil * F(.75f));
      lit = mix(lit, paper * cov, blank);
      lit += V3(F(.9f), F(.95f), F(.8f)) * (vexp(-sq(d * F(1 / 7.f))) * cov * F(v.known.r > 480 ? .30f : 0.f));
    }
    // Fog: it lies low, its top is torn, and it glows where a ring goes through it or the lamp is near.
    F m = mist(x + F(seed * 311.f), y, v.t * (.8f + depth * .7f), 90 + seed, .7f + depth * .8f);
    F low = smooth(F(top), F(base), y + (m - F(.5f)) * F(250.f));
    F f = sat(low * (F(.40f) + m * F(1.05f)) * F(dens * v.thick));
    V3 milk = mix(V3(F(.050f), F(.072f), F(.115f)), V3(F(.200f), F(.262f), F(.355f)), smooth(F(.25f), F(.80f), m + low * F(.12f))) * F(.72f + .5f * (1 - depth));
    milk += line * F(.62f) + after * F(.62f) + wide(LAMP) * (q * F(lampOn * .42f));
    c = lit * (F(1.f) - f) + milk * f; a = F(1.f);
    // Premultiplied: what is already there shows where neither paint nor fog is.
    F keep = (F(1.f) - cov) * (F(1.f) - f); a = F(1.f) - keep; c = c * (F(1.f) / vmax(a, 1e-4f));
  });
}

/** Everything behind the figures. */
inline void behind(const Brush& b, const View& v, const Land& l) {
  sky(b, v);
  sheet(b, v, l.far, .08f, 1.0f, 1010, 690, .92f, 1, false, .05f);
  sheet(b, v, l.mid, .30f, .85f, 1150, 850, .90f, 2, false, .12f);
  sheet(b, v, l.near, .58f, .72f, 1330, 1020, .86f, 3, v.hutland, .35f);
}
inline void ground(const Brush& b, const View& v, const Land& l) {
  sheet(b, v, v.hutland ? l.meadow : l.ridge, 1.f, .62f, 1900, 1290, .34f, 4, v.hutland, 1.f);
}
/** The dark grass right in front of us, out of the light. */
inline void front(const Brush& b, const View& v, const Land& l) { sheet(b, v, l.fore, 1.35f, .9f, 2050, 1500, .55f, 5, false, .10f); }
