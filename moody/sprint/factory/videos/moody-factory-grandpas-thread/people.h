/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * The family as small pictures of stitches: every function answers, for one stitch, which wool it is and how far it is padded out.
 *
 * Coordinates are stitch widths with the middle of the head at 0,0 and y down. The raised eyebrow is one number, `browR`, that
 * Grandpa, the child, the baby, and nobody else uses.
 */
#pragma once
#include "knit.h"

enum Wool : uint8_t { CREAM, CREAM2, SNOW, OAT, OAT2, BROWN, BROWN2, PINE, PINE2, PINE3, NIGHT, NIGHT2, NIGHT3, RED, RED2, RED3, SKIN, SKIN2, SKIN3, BLUSH, NOSE, GRAY, GRAY2, DARK, LIP, HAIR, HAIR2, DUSK, FAINT, WOOLS };
inline const C3& wool(int i) {
  static const C3 c[WOOLS] = {dye(0xe9d9b8), dye(0xd6c29b), dye(0xfaf3e2), dye(0xc4a072), dye(0xa57f52), dye(0x53301f), dye(0x7a4c30), dye(0x1f5440), dye(0x143a2e), dye(0x3c7a5c), dye(0x1b2850), dye(0x141d3e), dye(0x43609a),
    dye(0xc91f28), dye(0x98121f), dye(0xe0403c), dye(0xdba57a), dye(0xc0835a), dye(0xecbd93), dye(0xd98468), dye(0xcf8d63), dye(0xb9b0a4), dye(0x8d857d), dye(0x231512), dye(0x96483c), dye(0x8a5229), dye(0x6b3c1d), dye(0x2c4170), dye(0xc6aa78)};
  return c[i];
}
struct Cell { int c = -1; float h = 0; };

/** One stitch under the brush. A shape that covers it replaces its wool and padding; `tint` keeps the padding. */
struct Pen {
  float x, y; int i, j; Cell o;
  static float in(float x, float y, float cx, float cy, float rx, float ry, float turn = 0) {
    x -= cx; y -= cy; if (turn != 0) { float c = std::cos(turn), s = std::sin(turn), t = x * c + y * s; y = y * c - x * s; x = t; }
    return 1 - (x * x) / (rx * rx) - (y * y) / (ry * ry);
  }
  bool dot(float cx, float cy, float rx, float ry, int c, float base, float dome, float turn = 0) { float q = in(x, y, cx, cy, rx, ry, turn); if (q <= 0) return false; o = {c, base + dome * std::sqrt(q)}; return true; }
  bool tint(float cx, float cy, float rx, float ry, int c, float up = 0, float turn = 0) { if (in(x, y, cx, cy, rx, ry, turn) <= 0) return false; o.c = c; o.h += up; return true; }
  float along(float ax, float ay, float bx, float by, float ra, float rb) const { float dx = bx - ax, dy = by - ay, f = clamp01(((x - ax) * dx + (y - ay) * dy) / std::max(dx * dx + dy * dy, 1e-5f)), r = lerp(ra, rb, f), d = std::hypot(x - ax - dx * f, y - ay - dy * f); return 1 - d * d / (r * r); }
  bool bar(float ax, float ay, float bx, float by, float ra, float rb, int c, float base, float dome) { float q = along(ax, ay, bx, by, ra, rb); if (q <= 0) return false; o = {c, base + dome * std::sqrt(q)}; return true; }
  bool line(float ax, float ay, float bx, float by, float r, int c, float up = 0) { if (along(ax, ay, bx, by, r, r) <= 0) return false; o.c = c; o.h += up; return true; }
};
struct Look { float x = 0, y = 0, lid = 0, browL = 0, browR = 0, twitch = 0, mouth = 0; };

/** An eye with a white, a pupil that looks, a glint, and a lid that comes down over it. */
inline void eye(Pen& p, float cx, float cy, float rx, float ry, float pr, const Look& k, int lid, bool lash = false) {
  if (Pen::in(p.x, p.y, cx, cy, rx + .9f, ry + .9f) <= 0) return;
  float edge = cy - ry + 2 * ry * k.lid;
  if (p.y < edge || k.lid > .85f) {
    p.tint(cx, cy, rx + .9f, ry + .9f, lid, .25f);
    float dx = (p.x - cx) / rx, fold = k.lid > .85f ? cy + ry * (.62f - .55f * dx * dx) : edge; if (std::abs(dx) < 1.12f && std::abs(p.y - fold) < .62f) p.o.c = DARK;
    return;
  }
  if (p.tint(cx, cy, rx, ry, SNOW, .3f)) {
    float ex = cx + k.x * (rx - pr * .75f), ey = cy + k.y * (ry - pr * .8f);
    if (p.tint(ex, ey, pr, pr * 1.18f, DARK, .1f)) p.tint(ex - pr * .38f, ey - pr * .45f, .62f, .56f, SNOW);
  }
  if (lash && std::abs(Pen::in(p.x, p.y, cx, cy, rx + .3f, ry + .3f)) < .32f && p.y < cy - ry * .45f) p.o.c = DARK;
}
/** A brow of three bends; `up` lifts it and arches it. */
inline void brow(Pen& p, float side, float in, float out, float y, float r, float up, int c, float h) {
  float a = y - up * 2.3f, m = y - 1.5f - up * 3.5f, b = y + .3f - up * 2.5f, mx = lerp(in, out, .50f);
  if (!p.bar(side * in, a, side * mx, m, r, r * 1.08f, c, h, .9f)) p.bar(side * mx, m, side * out, b, r * 1.08f, r * .62f, c, h, .9f);
}

inline void mustache(Pen& p, float fx, float fy, float twitch) {
  for (int s = -1; s <= 1; s += 2) {
    float up = twitch * (s > 0 ? 2.2f : -.8f);
    p.bar(fx + s * 9.6f, fy + 8.6f - up * .7f, fx + s * 11.6f, fy + 5.8f - up, 1.45f, .8f, BROWN, 3.6f, .9f);
    p.bar(fx + s * 5.2f, fy + 9.9f, fx + s * 9.7f, fy + 8.6f - up * .7f, 2.5f, 1.5f, BROWN, 3.6f, 1.2f);
    p.bar(fx + s * .6f, fy + 8.3f, fx + s * 5.2f, fy + 9.9f, 2.2f, 2.6f, BROWN, 3.7f, 1.3f);
  }
  if (p.o.c == BROWN && p.y > 4 && ((p.i * 2 + p.j * (p.x < fx ? 1 : -1)) % 5 + 5) % 5 == 0) p.o.c = BROWN2;
}
inline void grandpaHead(Pen& p, const Look& k, bool lip = true) {
  float fx = k.x * 1.5f, fy = k.y * 1.4f;
  p.bar(0, 11, 0, 13.5f, 7.0f, 7.0f, SKIN2, .4f, .7f);
  for (int s = -1; s <= 1; s += 2) { p.dot(s * 15.4f - fx * .4f, 1.2f, 3.1f, 4.4f, SKIN, .7f, .9f); p.tint(s * 15.6f - fx * .4f, 1.4f, 1.3f, 2.3f, SKIN2, -.4f); }
  bool head = p.dot(0, -.5f, 14.4f, 17.2f, SKIN, .8f, 3.0f); head |= p.dot(0, 7.5f, 12.8f, 10.8f, SKIN, .8f, 3.0f);
  if (head) {
    p.o.h = .8f + 3.0f * std::sqrt(std::max(0.f, std::max(Pen::in(p.x, p.y, 0, -.5f, 14.4f, 17.2f), Pen::in(p.x, p.y, 0, 7.5f, 12.8f, 10.8f))));
    if (Pen::in(p.x, p.y, -2.2f, .3f, 14.2f, 17.4f) <= 0) p.o.c = SKIN2;
    p.tint(-4.5f, -12.2f, 4.2f, 1.7f, SKIN3, 0, -.25f);
  }
  for (int s = -1; s <= 1; s += 2) { p.dot(s * 14.0f - fx * .2f, -5.2f, 3.3f, 6.6f, GRAY, 1.9f, 1.4f, -s * .12f); p.dot(s * 13.6f, 1.5f, 1.5f, 3.4f, GRAY, 1.9f, .8f); if (p.o.c == GRAY && (p.i + p.j) % 3 == 0) p.o.c = GRAY2; }
  if (Pen::in(p.x, p.y, 0, 2, 13, 18) > 0) {
  for (int s = -1; s <= 1; s += 2) p.tint(s * 9.0f + fx * .7f, 5.4f + fy, 3.1f, 2.3f, BLUSH, .5f);
  for (int s = -1; s <= 1; s += 2) { p.tint(s * 5.9f + fx, 1.7f + fy, 3.3f, 1.0f, SKIN2); eye(p, s * 5.9f + fx, -1.9f + fy, 3.35f, 3.3f, 1.75f, k, SKIN2); }
  p.bar(fx * 1.2f, -1.6f + fy, fx * 1.5f, 3.4f + fy, 1.5f, 2.4f, NOSE, 3.9f, 1.2f); p.dot(fx * 1.6f, 4.3f + fy * 1.2f, 3.7f, 3.4f, NOSE, 4.0f, 2.0f); p.tint(fx * 1.6f - 1.2f, 3.2f + fy * 1.2f, 1.2f, .9f, SKIN3);
  if (lip) { p.line(fx - 2.8f, fy + 12.9f, fx, fy + 13.7f, .75f, LIP); p.line(fx, fy + 13.7f, fx + 2.8f, fy + 12.9f, .75f, LIP); }
  }
  mustache(p, fx, fy, k.twitch);
  brow(p, -1, 2.9f, 9.2f, -7.2f + fy, 1.45f, k.browL, BROWN, 4.0f); brow(p, 1, 2.9f, 9.2f, -7.2f + fy, 1.45f, k.browR, BROWN, 4.0f);
}
/** The silhouette of the head, for the bare stitches that remember him: above 0 inside. */
inline float grandpaShape(float x, float y) {
  float a = std::max({Pen::in(x, y, 0, -.5f, 14.4f, 17.2f), Pen::in(x, y, 0, 7.5f, 12.8f, 10.8f), Pen::in(x, y, 15.4f, 0, 3.4f, 7), Pen::in(x, y, -15.4f, 0, 3.4f, 7)});
  return a;
}
/** A garment from the shoulders down in the given wools, with a rolled collar, ribs, and a lattice of raised diamonds. */
inline void sweater(Pen& p, float shoulder, float half, float neck, int c, int shade, int bright, int pattern) {
  float ax = std::abs(p.x), top = shoulder + std::pow(ax / half, 2.6f) * 8.5f, wide = half + std::max(0.f, p.y - shoulder - 7) * .10f;
  if (p.y > top && ax < wide) {
    float arm = half * .70f - (p.y - shoulder) * .03f, across = clamp01(1 - ax / wide), dome = std::sqrt(std::min(1.f, across * 2.4f)) * std::sqrt(clamp01((p.y - top) / 7));
    p.o = {c, .7f + 2.0f * dome};
    if (p.y > shoulder + 15 && std::abs(ax - arm) < .75f) { p.o.c = shade; p.o.h -= .9f; }
    else if (pattern == 1) {
      float m = std::fmod(std::abs(p.y * 1.0f + 200), 8.f), n = std::fmod(ax + 4, 8.f); float d = std::abs(m - 4) + std::abs(n - 4);
      if (std::abs(d - 3.4f) < .62f) { p.o.c = bright; p.o.h += .55f; } else if (d < .9f) { p.o.c = bright; p.o.h += .4f; } else if (d > 5.4f) p.o.c = shade;
    } else if (pattern == 2) {
      float m = std::fmod(p.y - shoulder + 100, 7.f); if (m < 1.7f) { p.o.c = shade; } else if (m > 3.6f && m < 4.6f && (p.i & 1)) { p.o.c = bright; p.o.h += .3f; }
    } else if (pattern == 3) { if ((p.i % 4 + 4) % 4 == 0) { p.o.c = shade; p.o.h -= .35f; } }
    else if (pattern == 4) { float m = p.y - shoulder - 6 - std::pow(ax / half, 2.f) * 3; if (m > 0 && m < 7) { int q = ((p.i % 6) + 6) % 6; float v = m - 3.4f; if (std::abs(v) < .5f || std::abs(std::abs(v) - std::abs(q - 3.f)) < .5f) { p.o.c = bright; p.o.h += .3f; } } }
  }
  if (p.bar(-neck, shoulder - 1.2f, neck, shoulder - 1.2f, 3.3f, 3.3f, c, 2.2f, 1.6f)) { if (p.i & 1) { p.o.c = shade; p.o.h -= .4f; } }
}

inline void grandma(Pen& p, const Look& k, float breath) {
  float fx = k.x * 1.2f, fy = k.y * 1.3f;
  p.dot(5.5f, -15.8f, 6.0f, 5.2f, GRAY, 1.0f, 2.4f); if (p.o.c == GRAY && std::abs(std::fmod(std::hypot(p.x - 5.5f, (p.y + 15.8f) * 1.1f), 2.4f) - 1.2f) < .5f) p.o.c = GRAY2;
  sweater(p, 16 - breath, 20, 5.5f, PINE, PINE2, PINE3, 4);
  p.bar(0, 8, 0, 14, 5, 5.5f, SKIN2, .9f, .6f);
  p.bar(-5.5f, 14.6f, 5.5f, 14.6f, 2.0f, 2.0f, CREAM, 2.6f, 1.1f);
  p.dot(0, -1.4f, 13.0f, 13.6f, GRAY, .8f, 2.6f); if (p.o.c == GRAY && (p.i * 2 + p.j) % 5 == 0 && p.y < 13) p.o.c = GRAY2;
  for (int s = -1; s <= 1; s += 2) p.dot(s * 11.2f, 3.5f, 1.5f, 2.6f, SKIN2, 2.2f, .5f);
  bool face = p.dot(0, 1.8f, 10.6f, 11.8f, SKIN, 1.6f, 2.6f);
  if (face && p.x > 6.8f) p.o.c = SKIN2;
  p.dot(-6.0f, -7.8f, 7.6f, 3.6f, GRAY, 3.0f, 1.2f, -.42f); p.dot(6.4f, -7.8f, 7.4f, 3.6f, GRAY, 3.0f, 1.2f, .42f);
  if (Pen::in(p.x, p.y, 0, 1.8f, 10.6f, 11.8f) <= 0) return;
  for (int s = -1; s <= 1; s += 2) p.tint(s * 6.3f + fx * .7f, 6.0f + fy, 2.5f, 1.8f, BLUSH, .4f);
  for (int s = -1; s <= 1; s += 2) {
    float cx = s * 4.7f + fx, cy = .6f + fy; eye(p, cx, cy, 2.6f, 2.5f, 1.5f, k, SKIN2);
    float q = std::sqrt(std::max(0.f, 1 - Pen::in(p.x, p.y, cx, cy, 3.9f, 3.9f))); if (std::abs(q - 1) < .15f) { p.o.c = BROWN; p.o.h += .7f; }
    p.line(cx - 2.4f, cy - 5.4f, cx + 2.2f, cy - 5.6f, .75f, GRAY2, .4f);
  }
  p.line(fx - .9f, fy + .3f, fx + .9f, fy + .3f, .6f, BROWN, .7f);
  p.dot(fx * 1.4f, 4.4f + fy, 1.8f, 1.7f, NOSE, 4.2f, 1.1f);
  p.line(fx - 3.0f, 8.4f + fy, fx, 9.3f + fy, .7f, LIP); p.line(fx, 9.3f + fy, fx + 3.0f, 8.2f + fy, .7f, LIP);
}
/** The narrator's mother as a girl: braids, freckles, and a gap where a tooth was. */
inline void girl(Pen& p, const Look& k, float breath, int c, int shade, int bright) {
  float fx = k.x * 1.3f, fy = k.y * 1.2f;
  p.bar(0, 9, 0, 14, 4.4f, 5, SKIN2, .9f, .5f);
  sweater(p, 17 - breath, 19, 5.2f, c, shade, bright, 2);
  p.dot(0, -2.0f, 14.2f, 14.4f, HAIR, .8f, 2.8f);
  bool face = p.dot(0, 1.8f, 11.4f, 12.0f, SKIN, 1.6f, 2.8f); if (face && p.x > 7.4f) p.o.c = SKIN2;
  p.dot(-7.2f, -8.0f, 8.0f, 4.4f, HAIR, 3.0f, 1.5f, -.45f); p.dot(6.6f, -8.4f, 8.6f, 4.2f, HAIR, 3.0f, 1.5f, .40f);
  if (p.o.c == HAIR && p.y < 8 && ((p.i + p.j * 2) % 4 + 4) % 4 == 0) p.o.c = HAIR2;
  if (p.o.c == HAIR && std::abs(p.x + .5f) < .6f && p.y < -9) p.o.c = SKIN2;
  for (int s = -1; s <= 1; s += 2) for (int n = 0; n < 5; ++n) { float bx = s * (13.6f + (n & 1 ? .8f : -.2f) + n * .35f), by = 4.5f + n * 3.9f; if (p.dot(bx, by, 2.9f, 2.7f, n & 1 ? HAIR2 : HAIR, 3.0f, 1.7f, s * (n & 1 ? .6f : -.6f))) {} if (n == 4) { p.dot(bx, by + 2.5f, 2.0f, 1.0f, NIGHT3, 3.4f, 1.0f); p.dot(bx, by + 4.6f, 1.8f, 1.9f, HAIR, 3.0f, 1.0f); } }
  if (Pen::in(p.x, p.y, 0, 1.8f, 11.4f, 12.0f) <= 0) return;
  for (int s = -1; s <= 1; s += 2) { p.tint(s * 7.0f + fx * .7f, 5.6f + fy, 2.6f, 1.8f, BLUSH, .3f); for (int n = 0; n < 3; ++n) if (std::abs(p.x - (s * (5.2f + n * 1.9f) + fx)) < .5f && std::abs(p.y - (3.9f + fy + (n & 1) * 1.1f)) < .45f) p.o.c = NOSE; }
  for (int s = -1; s <= 1; s += 2) { eye(p, s * 5.0f + fx, -.2f + fy, 2.8f, 3.0f, 1.8f, k, SKIN2, true); p.line(s * 2.9f + fx, -5.3f + fy - k.browL, s * 7.4f + fx, -5.0f + fy - k.browL, .8f, HAIR2, .5f); }
  p.dot(fx * 1.4f, 4.0f + fy, 1.6f, 1.4f, NOSE, 4.4f, 1.0f);
  float m = k.mouth; if (m > .05f) {                    // the grin: flat along the upper lip, round below, one tooth short
    float my = 6.6f + fy, wide = 5.6f * (.7f + .3f * m), deep = 1.0f + 4.4f * m;
    if (p.y > my - 1.0f && Pen::in(p.x, p.y, fx, my - .4f, wide + .9f, deep + 1.0f) > 0) p.o.c = SKIN2;
    if (p.y > my - .1f && Pen::in(p.x, p.y, fx, my, wide, deep) > 0) { float q = p.x - fx; p.o.c = DARK; p.o.h -= .6f; if (p.y < my + 1.55f && std::abs(q) < wide * .8f && !(q > -.2f && q < 1.8f)) { p.o.c = SNOW; p.o.h += .7f; } else if (Pen::in(p.x, p.y, fx, my + deep * .95f, wide * .55f, deep * .42f) > 0) p.o.c = BLUSH; }
  } else { p.line(fx - 3.4f, 7.6f + fy, fx, 8.9f + fy, .75f, LIP); p.line(fx, 8.9f + fy, fx + 3.4f, 7.6f + fy, .75f, LIP); }
}
/** The narrator: tousled dark hair and Grandpa's eyebrow. `grown` lengthens the face for the last picture. */
inline void child(Pen& p, const Look& k, float breath, int c, int shade, int bright, int pattern, float grown = 0) {
  float fx = k.x * 1.3f, fy = k.y * 1.2f + 1.5f, L = grown * 1.6f;
  p.bar(0, 9, 0, 14 + L, 4.6f, 5.2f, SKIN2, .9f, .5f);
  sweater(p, 17 + L - breath, 19 + 2 * grown, 5.2f, c, shade, bright, pattern);
  for (int s = -1; s <= 1; s += 2) { p.dot(s * 12.4f - fx * .3f, 2.4f, 2.4f, 3.2f, SKIN, 1.2f, .9f); p.tint(s * 12.6f - fx * .3f, 2.6f, 1.0f, 1.6f, SKIN2, -.3f); }
  bool face = p.dot(0, .4f + L * .5f, 11.8f, 13.6f + L, SKIN, 1.4f, 2.9f); if (face && p.x > 7.6f) p.o.c = SKIN2;
  for (int n = 0; n < 7; ++n) { float a = -2.62f + n * .35f; p.bar(std::cos(a) * 10.0f, -7.0f + std::sin(a) * 8.6f, std::cos(a + .14f) * 14.0f, -4.6f + std::sin(a + .14f) * (14.4f + (n % 3) * 1.0f), 3.1f, 1.1f, n % 3 == 1 ? NIGHT2 : DARK, 2.8f, 1.6f); }
  for (int s = -1; s <= 1; s += 2) p.dot(s * 11.4f, -4.6f, 1.6f, 4.6f, DARK, 2.8f, .8f);
  p.dot(-4.0f, -13.2f, 8.0f, 2.6f, DARK, 3.2f, 1.6f, -.25f); p.dot(6.0f, -13.6f, 6.2f, 2.3f, DARK, 3.0f, 1.5f, .30f);
  if (Pen::in(p.x, p.y, 0, 1.0f + L * .5f, 11.8f, 13.6f + L) <= 0 || p.o.c == DARK || p.o.c == NIGHT2) return;
  for (int s = -1; s <= 1; s += 2) p.tint(s * 7.0f + fx * .7f, 6.0f + fy, 2.6f, 1.8f, BLUSH, .3f);
  for (int s = -1; s <= 1; s += 2) eye(p, s * 5.0f + fx, .4f + fy, 2.8f, 2.9f, 1.75f, k, SKIN2);
  p.dot(fx * 1.4f, 4.8f + fy, 1.8f, 1.5f, NOSE, 4.4f, 1.0f);
  p.line(fx - 3.2f, 8.4f + fy, fx, 9.4f + fy, .72f, LIP); p.line(fx, 9.4f + fy, fx + 3.6f, 8.0f + fy, .72f, LIP);
  brow(p, -1, 2.3f, 7.8f, -5.0f + fy, 1.2f, k.browL, DARK, 3.9f); brow(p, 1, 2.3f, 7.8f, -5.0f + fy, 1.2f, k.browR, DARK, 3.9f);
}
/**
 * The newborn, two days old and asleep. `rows` is how far the hat has grown, 0 at its brim to 1 at the bobble; `face` is
 * the seconds since the face began to appear, stitch by stitch, or below 0.
 */
inline void baby(Pen& p, const Look& k, float rows, float face, float breath) {
  bool shown = face > 1.2f || rnd(p.i * 31 + p.j * 977, 4) * .10f + (p.y + 9) * .024f < face;
  if (shown) {
    p.dot(0, 1.6f, 13.2f, 12.8f, SKIN3, 2.6f, 3.0f); float q = p.o.c == SKIN3; if (q && p.x > 8.6f) p.o.c = SKIN;
    for (int s = -1; s <= 1; s += 2) { p.tint(s * 8.4f, 6.0f, 3.2f, 2.5f, BLUSH, .4f); }
    float y = 2.6f;
    for (int s = -1; s <= 1; s += 2) {                  // two closed lids with lashes
      float cx = s * 5.4f, dx = (p.x - cx) / 3.0f; if (std::abs(dx) < 1.1f) { float f = y + 1.5f - 1.5f * dx * dx - k.mouth * .5f; if (std::abs(p.y - f) < .62f) p.o.c = BROWN; else if (p.y < f && p.y > f - 2.6f + dx * dx * 1.2f && p.o.c == SKIN3) p.o.h += .5f; }
    }
    p.dot(0, 5.0f, 1.7f, 1.3f, NOSE, 5.6f, .9f);
    float m = k.mouth;
    if (m > .12f) { if (p.tint(0, 9.0f + m * .5f, 1.6f + 1.5f * m, .9f + 2.6f * m, DARK, -.9f)) if (p.y > 9.4f + m * 1.7f) p.o.c = LIP; }
    else { p.line(-1.5f, 8.8f, 0, 8.3f, .6f, LIP); p.line(0, 8.3f, 1.5f, 8.8f, .6f, LIP); }
    brow(p, -1, 3.2f, 7.8f, -1.6f, .9f, k.browL, BROWN, 5.4f); brow(p, 1, 3.2f, 7.8f, -1.6f, .95f, k.browR, BROWN, 5.6f);
  }
  // The hat: a ribbed brim, then rounds that close to the crown.
  float a = std::abs(p.x), brim = -9.3f + a * a * .014f, top = lerp(brim + 1.5f, -26.f, rows), wide = p.y < -9 ? 14.6f * std::sqrt(std::max(0.f, 1 - std::pow((-9 - p.y) / 13.4f, 2.f))) : 14.6f;
  if (p.y < brim && p.y > top && a < wide) {
    float q = std::sqrt(clamp01(1 - a * a / (wide * wide))); p.o = {RED, 3.2f + 2.8f * q};
    if (p.y > brim - 4.6f) { p.o.h += .9f; if (p.i & 1) { p.o.c = RED2; p.o.h -= .45f; } }
    else { float e = std::fmod(-p.y + 100 + a * a * .012f, 6.f); if (e < .9f) p.o.c = RED2; else if (e > 3 && e < 3.9f && (p.i & 1)) { p.o.c = RED3; p.o.h += .3f; } }
  }
  if (rows > .93f) { float g = ease(.93f, 1.f, rows); if (p.dot(0, -24.2f, 4.4f * g, 4.0f * g, RED, 5.0f, 2.8f) && (p.i * 3 + p.j * 5) % 4 == 0) p.o.c = (p.i + p.j) & 1 ? RED3 : RED2; }
  (void)breath;
}
/** The green arm that carries the baby, its hand, and the blanket. Drawn before the baby. */
inline void cradle(Pen& p, float breath) {
  p.dot(1, 25 - breath, 21, 17, OAT, .8f, 2.6f, .10f);
  if (p.o.c == OAT) { float d = std::fmod(std::abs(p.x + p.y * .6f) + 60, 7.f), e = std::fmod(std::abs(p.x - p.y * .6f) + 60, 7.f); if (d < 1 || e < 1) p.o.c = CREAM; if (std::abs(p.x - 2 - (p.y - 12) * .35f) < .7f) { p.o.c = OAT2; p.o.h -= .8f; } }
  p.bar(27, 44, 25, 20 - breath, 11, 9.5f, PINE, 1.6f, 3.4f); p.bar(27, 45, -2, 40 - breath, 11, 8.2f, PINE, 1.6f, 3.6f); p.bar(-2, 40 - breath, -15, 34 - breath, 8.0f, 5.6f, PINE, 1.6f, 3.4f);
  if (p.o.c == PINE) { float v = std::fmod(p.x * .5f + p.y + 90, 6.f); if (v < 1) { p.o.c = PINE2; p.o.h -= .3f; } else if (v > 3 && v < 4 && (p.i & 1)) p.o.c = PINE3; }
  if (p.bar(-15.5f, 33.2f - breath, -18, 30.6f - breath, 5.6f, 5.0f, PINE2, 3.0f, 2.2f) && (p.j & 1)) p.o.h -= .4f;
  p.dot(-20.5f, 26.2f - breath, 4.4f, 5.6f, SKIN, 3.4f, 1.8f, .5f);
  for (int n = 0; n < 4; ++n) { p.bar(-20.4f + n * 1.6f, 24.0f - breath + n * 2.0f, -13.6f + n * 1.3f, 19.6f - breath + n * 2.5f, 1.55f, 1.3f, SKIN, 3.8f, 1.5f); if (p.along(-20.0f + n * 1.6f, 25.5f - breath + n * 2.0f, -13.0f + n * 1.3f, 21.0f - breath + n * 2.5f, .5f, .4f) > 0) p.o.c = SKIN2; }
}
