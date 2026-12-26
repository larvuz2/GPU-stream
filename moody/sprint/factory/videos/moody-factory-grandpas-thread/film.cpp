/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * Pull this thread, and Grandpa disappears: the story, as one long piece of knitting that the camera travels along.
 *
 *     film <scale> from <first> <count>     raw rgb24 frames in a row
 *     film <scale> <second> [...]           single moments
 *
 * `scene` says for each stitch of the cloth which wool it is at a second; a stitch whose wool changes pops out and the
 * next one pops in. `threads` lays the loose red yarn. Every place has its own part of the cloth: Grandpa around x 30,
 * Grandma 96, the washing under her, then the girl 162, the child 228, the baby 294, the evening from 327, the family 508.
 */
#include <cstdlib>
#include <cstring>
#include <string>
#include "knit.h"
#include "people.h"

using Pt = Yarn::P;
constexpr int I0 = -70, J0 = -30, NI = 640, NJ = 420;
struct Knot { int now = -1, old = -1; int since = -100; float h = 0; bool rung = false, seen = false; int last = -100; };
static std::vector<Knot> cloth(NI * NJ);

/** A row front that runs back and forth, eating or making rows: where the yarn is held now, and which stitches it has passed. */
struct Front {
  float t0, t1, y0, y1, l, r; int sweeps; float power;
  float at(float t) const { return std::pow(clamp01((t - t0) / (t1 - t0)), power) * sweeps; }
  Pt hold(float t) const { float k = std::min(at(t), sweeps - .001f), f = k - std::floor(k); f = f * f * (3 - 2 * f); bool even = int(k) % 2 == 0; return {lerp(l, r, even ? f : 1 - f), lerp(y0, y1, (std::floor(k) + .5f + .5f * f) / sweeps), 0}; }
  bool passed(float x, float y, float t) const {
    float k = at(t), n = std::floor(k), f = k - n; f = f * f * (3 - 2 * f); float v = (y - y0) / (y1 - y0) * sweeps; if (v < n) return true; if (v >= n + 1) return false;
    float xa = lerp(l, r, int(n) % 2 == 0 ? f * 1.16f : 1 - f * 1.16f), lag = (v - n) * 5; return int(n) % 2 == 0 ? x < xa - lag : x > xa + lag;
  }
};
static const Front HEM{-.52f, 2.36f, 97, 55.0f, 6, 54, 11, 1.32f}, GIRL_ON{14.22f, 15.75f, 236, 288, 142, 182, 12, 1.1f}, GIRL_OFF{15.98f, 16.75f, 288, 232, 142, 182, 8, 1},
  CHILD_ON{16.2f, 17.0f, 236, 288, 208, 248, 8, 1}, CHILD_OFF{17.22f, 17.85f, 288, 232, 208, 248, 6, 1};
constexpr float GX = 30, GY = 40.5f, MX = 97, MY = 42, KY = 221, BX = 294, BY = 240, WATER = 255, RX = 27, RY = 9.6f, FAMILY = 34, SHORE = 454, EVENING = 335;

static float hatRows(float t) { return ease(17.45f, 18.42f, t) * .25f + .75f * clamp01((t - 17.45f) / .97f); }
static float yawn(float t) { return bump(19.45f, 19.8f, 20.1f, 20.45f, t); }
/** Where the red ball is: along the people who wait, a breath in front of the dog, then through the family to its rest. */
static float ballX(float t) { float u = clamp01((t - 23.62f) / 2.26f); return 334 + 115 * (.55f * u + .45f * u * u * (3 - 2 * u)) + 4 * ease(25.7f, 26.6f, t) + 78 * ease(26.45f, 27.7f, t) + 12 * ease(27.5f, 28.6f, t); }
static float ballY(float t) { float a = lerp(262.6f, 265.4f, ease(442, 466, ballX(t))), h = 0; for (auto [s, d, k] : {std::array{23.95f, .52f, 9.f}, std::array{24.47f, .30f, 3.f}}) if (t > s && t < s + d) { float u = (t - s) / d; h = k * 4 * u * (1 - u); } return a - h; }

static float blink(float t, std::initializer_list<float> at) { float b = 0; for (float s : at) b = std::max(b, bump(s, s + .07f, s + .10f, s + .20f, t)); return b; }
static Look grandpaLook(float t) {
  Look k; float down = bump(.28f, .42f, 1.0f, 1.14f, t); k.y = down * .95f; k.x = .12f * down; k.lid = std::max(down * .36f, blink(t, {.10f, 1.02f, 2.02f}));
  k.lid = std::max(k.lid, .10f); k.browR = .22f + spring(1.24f, 1.44f, t) * .95f * (t > 1.24f); k.browL = .22f - .25f * ease(1.24f, 1.4f, t) + .3f * down; k.y += .95f * ease(2.12f, 2.2f, t); k.twitch = t > 2.62f && t < 3.1f ? std::sin((t - 2.62f) * 26) : 0; return k;
}

/** The loose snow in the cloth: single stitches that sink row by row. */
static bool flake(int i, int j, float t, int gap, int k) {
  int a = int(std::floor(i / float(gap))); int c = a * gap + int(rnd(a, 11 + k) * gap); int per = 23 + int(rnd(a, 12 + k) * 12), y = int(std::floor(rnd(a, 13 + k) * per + t * (4.5f + 4 * rnd(a, 14 + k))));
  int s = int(std::floor(std::sin(y * .35f + a) * 1.2f)); return i == c + s && ((j - y) % per + per) % per == 0;
}
static Cell ground(int i, int j, float t) { if (flake(i, j, t, 6, 0)) return {SNOW, .14f}; return {rnd(i * 911 + j * 31, 21) < .10f ? CREAM2 : CREAM, 0}; }
static Cell night(int i, int j, float t) {
  if (flake(i, j, t, 5, 3) || flake(i, j, t * .7f, 9, 5) || flake(i + 1, j, t, 13, 7) || flake(i - 1, j, t, 13, 7) || flake(i, j + 1, t, 13, 7) || flake(i, j - 1, t, 13, 7) || flake(i, j, t, 13, 7)) return {SNOW, .5f};
  return {rnd(i * 911 + j * 31, 22) < .16f ? NIGHT2 : NIGHT, 0};
}
/** His head in bare stitches, `amount` high; brows, pupils, and mustache in the wool `mark`, his hair in `hair`. */
static void remember(Cell& o, float x, float y, int i, int j, float amount, const Look& k, int mark = FAINT, int hair = -1) {
  if (amount <= .01f) return;
  Pen q{x, y, i, j, {}}; grandpaHead(q, k); if (q.o.c < 0 || y > 19) return;
  float extra = q.o.c == BROWN || q.o.c == BROWN2 ? 1.5f : q.o.c == DARK ? -.35f : q.o.c == NOSE ? .6f : 0; o.h += (q.o.h * .85f + extra) * amount; if (extra != 0 && q.o.c != NOSE) o.c = amount > .25f ? mark : o.c; else if (hair >= 0 && amount > .25f && (q.o.c == GRAY || q.o.c == GRAY2)) o.c = hair; else if (amount > .25f && o.c == CREAM2) o.c = CREAM;
}

static Cell first(float x, float y, int i, int j, float t, bool& rung) {
  Look k = grandpaLook(t); Pen p{x - GX, y - GY, i, j, {}};
  sweater(p, 20, 24.5f, 7.6f, RED, RED2, RED3, 1); bool wool = p.o.c >= RED && p.o.c <= RED3; if (wool && HEM.passed(x, y, t)) p.o = {};
  Pen f{x - GX, y - GY, i, j, {}}; grandpaHead(f, k); if (f.o.c >= 0 && !(p.o.c >= 0 && f.y > 16.4f)) { wool = false; p.o = f.o; }
  Cell base = ground(i, j, t); if (wool && p.o.c >= 0) return p.o;
  if (t > 2.2f) remember(base, x - GX, y - GY, i, j, .5f * ease(2.4f, 3.0f, t), k);
  if (p.o.c < 0) return base;
  bool must = p.o.c == BROWN || p.o.c == BROWN2; must &= f.y > 4;
  float go = must ? 2.98f + .16f * rnd(i / 2, 33) : 2.30f + .40f * rnd(int(std::floor(i / 2.f)), 31) + (f.y + 20) / 40 * .34f;
  if (t < go) return p.o; if (t < go + .13f) { rung = true; return p.o; } return base;
}
/** Her two hands hold the coil from outside: the left one still, the right one winding. */
static Cell hands(Pen p, float t) {
  float a = 11.f * (t - 4), up = 1.5f * std::sin(a), ox = 1.4f * std::cos(a);
  for (int s = -1; s <= 1; s += 2) {
    float mx = s > 0 ? ox : 0, my = s > 0 ? up : 0; p.bar(s * 18.5f, 24, s * 22, 41, 5.4f, 5.4f, PINE, 2.6f, 2.4f); p.bar(s * 22, 41, s * 16.5f + mx, 47 + my, 5.2f, 4.0f, PINE, 3.2f, 2.6f);
    if (p.o.c == PINE && p.o.h > 2.6f && (p.i + p.j) % 7 == 0) p.o.c = PINE3;
    p.bar(s * 16.8f + mx, 46.8f + my, s * 15.6f + mx, 47.6f + my, 4.3f, 4.2f, PINE2, 4.4f, 1.6f); p.dot(s * 12.8f + mx, 48 + my, 3.9f, 3.7f, SKIN, 5.2f, 1.9f);
    for (int n = 0; n < 3; ++n) p.bar(s * 11.6f + mx, 46.6f + n * 1.9f + my, s * 8.4f + mx, 47.0f + n * 2.0f + my, 1.15f, .95f, n == 1 ? SKIN2 : SKIN, 6.0f, 1.2f);
    p.bar(s * 12.6f + mx, 45.4f + my, s * 9.6f + mx, 43.2f + my, 1.4f, 1.1f, SKIN, 6.2f, 1.3f);
  }
  return p.o;
}
static Cell second(float x, float y, int i, int j, float t) {
  Cell o = ground(i, j, t); float come = lerp(140, 52, ease(3.05f, 3.95f, t)) + 6 * rnd(j, 41); if (x < come || t > 6.62f + (y / 110) * .1f) return o;
  float wx = x - 79, wy = y - 37;                       // the window and the snow behind it
  if (std::abs(wx) < 17 && std::abs(wy) < 21) { if (std::abs(wx) > 14.6f || std::abs(wy) > 18.6f || std::abs(wx) < 1.0f || std::abs(wy + 3) < 1.0f) o = {std::abs(wx) > 16 || std::abs(wy) > 20 ? OAT2 : OAT, 1.5f}; else { o = night(i, j, t + 5); if (wy > 15 + 2 * noise(x * .2f, 3)) o = {SNOW, .8f}; o.h -= .7f; } }
  else if (std::abs(wx) < 19 && std::abs(wy - 22.4f) < 1.7f) o = {OAT2, 2.2f};
  else if (y > 97) { int m = ((i % 8) + 8) % 8, n = j - int(97 / ROW); o = {OAT, .2f}; if (n == 1 || n == 11) o.c = BROWN; else if (n > 2 && n < 10 && std::abs(n - 6) + std::abs(m - 4) <= 3) o.c = PINE; }
  Pen p{x - MX, y - MY, i, j, {}}; Look k; k.y = .95f; k.x = -.25f + .3f * std::sin(t * 4.5f); k.lid = std::max(.40f, blink(t, {4.6f, 5.9f}));
  p.dot(0, 58, 33, 20, PINE2, .6f, 3.0f); if (p.o.c == PINE2 && std::abs(std::fmod(p.x + 100, 9.f) - 4.5f) < .6f) p.o.c = PINE;
  grandma(p, k, .25f * std::sin(t * 2.2f)); p.o = hands(p, t); return p.o.c >= 0 ? p.o : o;
}
static const float RINGS[][2] = {{10.62f, 1.1f}, {10.82f, .8f}, {11.02f, .8f}, {11.38f, 1.1f}, {11.98f, .6f}, {12.32f, .6f}, {12.68f, .6f}, {13.22f, 1.0f}};
static Cell washing(float x, float y, int i, int j, float t) {
  Cell o = ground(i, j, t); float dx = x - 96, dy = y - WATER;
  if (std::abs(y - 205.4f) < 1.9f && std::abs(dx) < 19) o = {std::abs(y - 205.4f) < 1.0f ? OAT2 : OAT, 1.4f};
  if (Pen::in(x, y, 96, 205.6f, 2.5f, 2.3f) > 0) o = {BROWN2, 2.2f};
  float tub = RX + 2.6f - std::max(0.f, dy) * .13f; float under = RY * std::sqrt(std::max(0.f, 1 - dx * dx / (tub * tub)));
  if (std::abs(dx) < tub && dy > 0) { float a = std::asin(dx / tub) * 7; o = {std::abs(a - std::round(a)) < .10f ? BROWN2 : (int(std::round(a)) & 1 ? OAT : OAT2), .8f + 5 * std::sqrt(1 - dx * dx / (tub * tub))}; float hoop = dy - under; if ((hoop > 6 && hoop < 8.6f)) { o.c = BROWN; o.h += .5f; } }
  float rim = Pen::in(x, y, 96, WATER, RX + 2.6f, RY + 2.4f), wet = Pen::in(x, y, 96, WATER, RX, RY);
  if (rim > 0) o = {OAT, 5.6f - (dy < 0 ? .8f : 0.f)};
  if (wet > 0) {
    float d = std::sqrt(dx * dx + dy * dy * 6.6f), wave = .35f * std::sin(d * .7f - t * 3); int c = NIGHT;
    for (auto& r : RINGS) { float a = t - r[0]; if (a < 0 || a > 1.7f) continue; float e = d - a * 19, s = std::exp(-e * e / 5) * r[1] * (1 - a / 1.7f); wave += 2.6f * s; if (s > .30f) c = NIGHT3; if (s > .62f && std::abs(e) < .8f && r[0] > 11.2f) c = SNOW; }
    if (dy < -RY * .35f && wet < .28f) c = NIGHT2; if (c == NIGHT && std::abs(std::sin(d * .7f - t * 3) - .93f) < .07f && (i + j) % 3 == 0) c = NIGHT3; o = {c, 2.2f + wave * .8f};
  }
  for (float s : {11.98f, 12.32f, 12.68f, 13.22f}) { float a = (s - t) / .34f; if (a > 0 && a < 1) { float yy = lerp(253, 247, a * a * 1.f + 0 * a); yy = 253 - 7 * a * (2 - a); if (Pen::in(x, y, 96.4f, yy, 1.0f, 1.7f) > 0) o = {Pen::in(x, y, 96.0f, yy - .4f, .6f, .6f) > 0 ? SNOW : NIGHT3, 7.0f}; } }
  return o;
}
static Cell daughter(float x, float y, int i, int j, float t) {
  Pen p{x - 162, y - KY, i, j, {}}; Look k; k.lid = blink(t, {14.75f, 15.72f}); k.mouth = ease(14.85f, 15.05f, t); k.y = .8f * bump(14.3f, 14.4f, 14.75f, 14.86f, t); k.x = .55f * ease(15.6f, 15.75f, t); k.browL = 1.1f * k.mouth;
  Cell o = ground(i, j, t); float a = std::max(0.f, 17 - p.y); if (t < 14.05f + a * .013f + .07f * rnd(i * 71 + j, 51)) { if (p.y < 11 || p.y > 20) return o; }
  girl(p, k, .2f * std::sin(t * 2.4f), RED, RED2, RED3); bool red = p.o.c >= RED && p.o.c <= RED3;
  if (red) {
    if (p.y < 19 && std::abs(p.x) < 9.5f) { int n = i - int(152); float s = 13.55f + 1.0f * std::sqrt((n + .3f) / 21.f) * .75f; if (p.y > 15.6f) s += .32f; if (t < s) return o; }
    else if (!GIRL_ON.passed(x, y, t)) return o;
    if (GIRL_OFF.passed(x, y, t)) return o;
  } else if (p.y > 11 && t < 14.22f + (p.y - 11) * .012f) return o;
  return p.o.c >= 0 ? p.o : o;
}
static Cell narrator(float x, float y, int i, int j, float t) {
  Pen p{x - 228, y - KY, i, j, {}}; Look k; k.lid = blink(t, {16.45f, 17.05f}); k.browR = spring(16.55f, 16.72f, t) * (t > 16.55f); k.browL = -.2f * k.browR; k.x = -.5f * (1 - ease(16.4f, 16.5f, t)) + .5f * ease(17.1f, 17.2f, t);
  Cell o = ground(i, j, t); if (t < 15.98f + std::max(0.f, 17 - p.y) * .010f + .06f * rnd(i * 71 + j, 52)) return o;
  child(p, k, .2f * std::sin(t * 2.4f), RED, RED2, RED3, 4); bool red = p.o.c >= RED && p.o.c <= RED3;
  if (red && (!(CHILD_ON.passed(x, y, t) || (p.y < 19 && t > 16.1f + .1f * rnd(i, 5))) || CHILD_OFF.passed(x, y, t) || (p.y < 19 && t > 17.8f))) return o;
  return p.o.c >= 0 ? p.o : o;
}
static Look babyLook(float t) { Look k; k.mouth = yawn(t); k.browR = 0.95f * spring(20.92f, 21.14f, t) * (t > 20.92f); k.browL = .5f * k.mouth; k.browR += .5f * k.mouth * (t < 20.9f); return k; }
static Cell newborn(float x, float y, int i, int j, float t) {
  Cell o = ground(i, j, t); float breath = .45f * std::sin(t * 2.1f), rel = bump(20.95f, 21.45f, 22.65f, 23.15f, t) * (1 + .05f * std::sin(t * 3));
  if (rel > 0) {                                        // leaning a little to the left, so that the lifted brow is the high one
    float a = -.07f, gx = (x - 281.5f) / .92f, gy = (y - 194.6f) / .92f; Look g; g.browL = -.25f; g.browR = .3f + .95f * spring(21.0f, 21.3f, t) * (t > 21.0f); g.x = .5f; g.y = .55f; g.lid = .14f;
    remember(o, gx * std::cos(a) + gy * std::sin(a), gy * std::cos(a) - gx * std::sin(a), i, j, rel * 1.15f, g, OAT2, SNOW);
  }
  Pen p{x - BX, y - BY, i, j, {}}; if (t > 18.5f + .08f * rnd(i * 13 + j * 57, 55) + std::max(0.f, 46 - p.y) * .011f) cradle(p, breath);
  Pen b{(x - BX) * std::cos(.10f) - (y - BY) * std::sin(.10f), (y - BY) * std::cos(.10f) + (x - BX) * std::sin(.10f), i, j, p.o}; baby(b, babyLook(t), std::min(1.f, hatRows(t) * 1.06f - .05f * std::fmod((x - BX + 60) / 30, 1.f)), t - 18.38f, breath);
  return b.o.c >= 0 ? b.o : o;
}

/** Distance inside a round, a limb, for the people who wait in outline. */
static float round_(float x, float y, float cx, float cy, float rx, float ry) { float q = std::hypot((x - cx) / rx, (y - cy) / ry); return (1 - q) * std::min(rx, ry); }
static float limb(float x, float y, float ax, float ay, float bx, float by, float ra, float rb) { float dx = bx - ax, dy = by - ay, f = clamp01(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)); return lerp(ra, rb, f) - std::hypot(x - ax - dx * f, y - ay - dy * f); }
static float waiting(float x, float y, float t) {
  float d = -9, s = std::sin(t * 2) * .4f; auto add = [&](float v) { d = std::max(d, v); };
  add(round_(x, y, 345, 213 + s * .5f, 6.2f, 7.2f)); add(limb(x, y, 339.4f, 208 + s * .5f, 350.6f, 207 + s * .5f, 1.9f, 1.9f)); add(limb(x, y, 344.6f, 206, 345, 201.5f + s * .5f, 4.6f, 4.2f)); add(limb(x, y, 345, 226, 345, 250, 7.4f, 9.6f)); add(limb(x, y, 341, 255, 340.6f, 265, 3.4f, 3.0f)); add(limb(x, y, 349, 255, 350, 265, 3.4f, 3.0f)); add(limb(x, y, 338.5f, 225, 333.6f, 243, 3.2f, 2.6f)); add(limb(x, y, 351.5f, 224, 358.5f, 218, 3.2f, 2.8f)); add(limb(x, y, 358.5f, 218, 359.5f - s * 3, 208, 2.8f, 2.7f)); // tall, in a hat and a long coat, waving
  add(round_(x, y, 369, 228 - s * .5f, 7.0f, 6.8f)); add(round_(x, y, 371, 220.4f, 3.8f, 3.3f)); add(limb(x, y, 369, 238, 369, 250, 9.5f, 13.0f)); add(limb(x, y, 364.5f, 258, 364, 265, 3.4f, 3.0f)); add(limb(x, y, 373.5f, 258, 374, 265, 3.4f, 3.0f)); add(limb(x, y, 361, 238, 355.5f, 249, 3.2f, 2.8f));                      // round, with a bun
  add(round_(x, y, 391, 220 + s * .4f, 6.4f, 6.8f)); add(limb(x, y, 386, 216, 381.8f, 226 - s, 3.0f, 1.7f)); add(limb(x, y, 391, 232, 391, 249, 6.2f, 9.0f)); add(limb(x, y, 387.5f, 252, 387, 265, 3.0f, 2.8f)); add(limb(x, y, 394.5f, 252, 395, 265, 3.0f, 2.8f)); add(limb(x, y, 395.4f, 231, 398.4f, 241, 2.8f, 2.4f));                 // a ponytail, and a dog
  float w = std::cos((t - 25.93f) * 2 * PI / .48f), late = std::cos((t - 25.99f) * 2 * PI / .48f); x -= 13;      // the tail turns on every other note of the viola
  add(limb(x, y, 404, 255, 414, 254.4f, 5.0f, 5.2f)); add(limb(x, y, 415, 252, 418, 247, 4.0f, 4.4f)); add(round_(x, y, 419.0f, 244.6f, 5.4f, 4.9f)); add(limb(x, y, 421, 246.6f, 426.0f, 247.4f, 3.1f, 2.5f));
  for (float lx : {402.0f, 415.6f}) add(limb(x, y, lx, 257, lx, 264.3f, 3.0f, 2.6f)); add(limb(x, y, 416.0f, 241.6f, 411.8f + .5f * late, 247.0f, 1.8f, 2.5f));  // two pairs of legs, and a hanging ear
  add(limb(x, y, 401.0f, 252.5f, 399.6f + w * 1.2f, 244.5f, 2.6f, 2.4f)); add(limb(x, y, 399.6f + w * 1.2f, 244.5f, 398.8f + w * 1.8f + late * 2.2f, 235.5f + std::abs(late) * .8f, 2.4f, 2.3f));  // a tail that stands
  return d;
}
static float hill(float x) { return 263.4f + 1.6f * std::sin(x * .07f) - 1.0f * std::sin(x * .031f + 1); }
/** The Nordic border everything stands on: snow above, then bands of trees, stars, and waves. */
static Cell border(float x, float y, int i, int j, float edge) {
  int n = j - int(std::floor(edge / ROW)); if (n < 9) return {n < 1 || rnd(i * 7 + j * 131, 61) < .85f ? SNOW : CREAM, 1.2f + .4f * noise(x * .2f, y * .3f)};
  int m = ((i % 16) + 16) % 16, a = std::abs(m - 8); n -= 9;
  if (n < 2) return {PINE, .7f}; n -= 2; if (n < 13) { int w = n < 11 ? (n % 4) + n / 3 : 1; return {a <= w && n > 0 ? PINE : (m == 0 && n % 4 == 2 ? OAT2 : CREAM), a <= w ? .9f : .3f}; }
  n -= 13; if (n < 2) return {PINE, .7f}; n -= 2; if (n < 3) return {(i + n) & 1 ? NIGHT : CREAM, .4f}; n -= 3; if (n < 2) return {OAT2, .6f}; n -= 2;
  if (n < 15) { int b = std::abs(n - 7); bool star = (a <= 7 && b <= 7) && (a == b || (std::abs(a - b) <= 2 && a + b < 11 && a > 0 && b > 0) || a + b < 2); return {star ? SNOW : NIGHT, star ? .9f : .2f}; }
  n -= 15; if (n < 2) return {OAT2, .6f}; n -= 2; return {((i + n) % 6 + 6) % 6 < 3 ? OAT : BROWN2, .4f}; (void)x;
}
static Look familyLook(float t, int who) {
  Look k; if (who == 3) { float us = ease(28.02f, 28.14f, t); k.x = -.85f * (1 - us); k.y = .75f * (1 - us); k.lid = std::max(.22f * (1 - us), blink(t, {27.5f, 28.02f, 29.1f})); k.browR = spring(28.28f, 28.46f, t) * (t > 28.28f) * 1.05f; k.browL = -.2f * k.browR; }
  if (who == 0) { k.x = .7f; k.y = .5f; k.lid = std::max(.15f, blink(t, {27.8f, 29.0f})); } if (who == 1) { k.x = .7f; k.y = .5f; k.browL = .8f; k.lid = blink(t, {28.5f}); } if (who == 2) { k.y = .8f; k.x = -.1f; k.lid = std::max(.12f, blink(t, {28.7f})); k.browR = .6f; k.browL = .45f; } return k;
}
static Cell evening(float x, float y, int i, int j, float t) {
  Cell o = night(i, j, t); if (y > 238 - 10 * noise(x * .055f, 2) + 2 * noise(x * .4f, 5) + 32 * ease(432, 453, x) && x < SHORE) o = {rnd(i * 77 + j * 31, 23) < .1f ? NIGHT3 : DUSK, .5f};
  if (x < SHORE) for (int n = 0; n < 9; ++n) {            // spruces on the slope behind, none where the dog wags
    float tx = 333 + n * 11.6f + 4 * rnd(n, 74), high = 15 + 11 * rnd(n, 75), foot = 262.f, v = (y - foot + high) / high; if (v < 0 || v > 1 || tx > 401) continue; float tier = std::fmod(v * 4, 1.f), half = (.10f + v * .80f) * high * .30f * (.62f + .38f * tier), q = std::abs(x - tx); if (q < half) o = {tier < .30f && v > .05f ? SNOW : (q > half * .6f ? PINE : PINE2), 1.1f + .8f * (1 - q / half)};
  }
  if (x < SHORE) {
    if (y > hill(x)) o = border(x, y, i, j, hill(x));
    float d = waiting(x, y, t), b = ballX(t); if (y < hill(x) + 2.2f && d > 0) { if (d < 1.15f) { if (x < b - 3 - 2 * rnd(j, 71)) o = {RED, 2.0f}; } else if (x < b - 5 - 3 * rnd(i * 7 + j, 72)) o = {rnd(i * 911 + j * 31, 21) < .15f ? CREAM2 : CREAM, 1.2f + 1.6f * std::sqrt(std::min(1.f, d / 7))}; }
    return o;
  }
  auto put = [&](float cx, float cy, float s, float lean, auto draw) { float u = (x - FAMILY - cx) / s, v = (y - cy) / s; Pen p{u * std::cos(lean) + v * std::sin(lean), v * std::cos(lean) - u * std::sin(lean), i, j, {}}; draw(p); if (p.o.c >= 0) o = {p.o.c, p.o.h * .85f + .3f}; };
  if (y < 266) {
    put(442.5f, 225, .82f, .04f, [&](Pen& p) { grandma(p, familyLook(t, 0), .3f * std::sin(t * 2)); });
    put(503, 220, .87f, 0, [&](Pen& p) { sweater(p, 20, 23.5f, 7, BROWN2, BROWN, PINE3, 1); grandpaHead(p, familyLook(t, 3));
      if (p.bar(-9.5f, 20.5f, 9.5f, 20.5f, 3.6f, 3.6f, RED, 4.2f, 1.8f) || p.bar(-6, 21, -8.5f, 41, 3.3f, 3.7f, RED, 3.6f, 1.6f)) { if (((p.i + p.j) % 4 + 4) % 4 == 0) p.o.c = RED2; } });
    put(475.2f, 214.6f, .84f, 0, [&](Pen& p) { child(p, familyLook(t, 2), .3f * std::sin(t * 2.2f), PINE, PINE2, PINE3, 3, 1); });
    put(459.2f, 233.4f, .72f, .03f, [&](Pen& p) { girl(p, familyLook(t, 1), .3f * std::sin(t * 2.5f), NIGHT, NIGHT2, NIGHT3); });
    put(480.3f, 250, .58f, 0, [&](Pen& p) { cradle(p, .4f * std::sin(t * 2.1f)); Look k; k.browR = .8f * bump(28.75f, 28.9f, 29.4f, 29.9f, t); baby(p, k, 1, 9, 0); if (p.o.c >= 0) p.o.h += 2; });
  }
  float e = 263.2f + .8f * std::sin(x * .11f); if (y > e) o = border(x, y, i, j, 263.2f);
  return o;
}
static Cell scene(float x, float y, int i, int j, float t, bool& rung) {
  if (y < 118) { if (x < 63) return first(x, y, i, j, t, rung); return second(x, y, i, j, t); }
  if (x < 129) return y < 188 ? ground(i, j, t) : washing(x, y, i, j, t);
  if (x < 195) return daughter(x, y, i, j, t); if (x < 261) return narrator(x, y, i, j, t);
  float seam = 327 + 1.7f * std::sin(y * .5f) + (y > 235 ? (y - 235) * .15f : 0); if (x < seam) return newborn(x, y, i, j, t); return evening(x, y, i, j, t);
}

/* ---- the loose yarn ---- */
static float height(float x, float y) { int i = int(std::floor(x)) - I0, j = int(std::floor(y / ROW)) - J0; if (i < 0 || j < 0 || i >= NI || j >= NJ) return 0; return cloth[j * NI + i].h; }
/** A smooth line through `k`, `n` points long, evenly spaced. */
static std::vector<Pt> through(const std::vector<Pt>& k, int n) {
  std::vector<Pt> d; for (size_t i = 0; i + 1 < k.size(); ++i) for (int s = 0; s < 24; ++s) {
    auto at = [&](int e) { return k[std::clamp(e, 0, int(k.size()) - 1)]; }; Pt a = at(int(i) - 1), b = at(int(i)), c = at(int(i) + 1), e = at(int(i) + 2); float u = s / 24.f;
    auto f = [&](float A, float B, float C, float D) { return B + .5f * u * (C - A + u * (2 * A - 5 * B + 4 * C - D + u * (3 * (B - C) + D - A))); }; d.push_back({f(a.x, b.x, c.x, e.x), f(a.y, b.y, c.y, e.y), f(a.z, b.z, c.z, e.z)}); }
  d.push_back(k.back()); std::vector<float> l(d.size(), 0.f); for (size_t i = 1; i < d.size(); ++i) l[i] = l[i - 1] + std::hypot(d[i].x - d[i - 1].x, d[i].y - d[i - 1].y);
  std::vector<Pt> o(n); size_t q = 0; for (int i = 0; i < n; ++i) { float s = l.back() * i / (n - 1); while (q + 2 < d.size() && l[q + 1] < s) ++q; float f = clamp01((s - l[q]) / std::max(1e-5f, l[q + 1] - l[q])); o[i] = {lerp(d[q].x, d[q + 1].x, f), lerp(d[q].y, d[q + 1].y, f), lerp(d[q].z, d[q + 1].z, f)}; }
  return o;
}
/** Lays kinks along a line: `curl(u, y)` from 0 to 1 of `amp`, `turns` of them on the whole length, sliding by `slide`. `lie` rests it on the cloth. */
template <class F> static Yarn kink(std::vector<Pt> p, F curl, float amp, float turns, float slide, int seed, C3 c, float r = .5f, bool lie = true) {
  Yarn y; y.r = r; y.c = c; int n = int(p.size()); y.p.resize(n); float z = 0;
  for (int i = 0; i < n; ++i) {
    float u = float(i) / (n - 1); Pt a = p[std::max(0, i - 2)], b = p[std::min(n - 1, i + 2)]; float dx = b.x - a.x, dy = b.y - a.y, l = std::max(1e-4f, std::hypot(dx, dy)); dx /= l; dy /= l;
    float s = u * turns + slide, w = 2 * PI * (s + .55f * noise(s * .43f, 1, seed)), k = curl(u, p[i].y) * amp * (.62f + .75f * noise(s * .8f, 7, seed)), a1 = std::sin(w) * k, a2 = -std::sin(2 * w + .35f) * k * .46f;
    if (lie) { float t = height(p[i].x, p[i].y); z = i ? lerp(z, t, t > z ? .5f : .18f) : t; }
    y.p[i] = {p[i].x - dy * a1 + dx * a2, p[i].y + dx * a1 + dy * a2, p[i].z + (lie ? z + .42f : 0) + (1 + std::cos(w + .5f)) * k * .42f};
  }
  return y;
}
static std::vector<Pt> crop(const std::vector<Pt>& p, float a, float b, int n) { std::vector<Pt> o(n); for (int i = 0; i < n; ++i) { float s = lerp(a, b, float(i) / (n - 1)) * (p.size() - 1); int q = std::min(int(s), int(p.size()) - 2); float f = s - q; o[i] = {lerp(p[q].x, p[q + 1].x, f), lerp(p[q].y, p[q + 1].y, f), lerp(p[q].z, p[q + 1].z, f)}; } return o; }

/** His face as one line: chin, ear, skull, ear, brow, eye, nose, eye, lifted brow, and the mustache to and fro. */
static std::vector<Pt> faceLine() {
  std::vector<Pt> o; auto to = [&](float x, float y) { o.push_back({x, y, .2f}); }; auto ring = [&](float cx, float cy, float r, float from, float turns) { int n = int(turns * 8); for (int i = 0; i <= n; ++i) { float a = from + 2 * PI * i / 8.f; to(cx + r * std::cos(a), cy + r * 1.1f * std::sin(a)); } };
  to(-3, 21); to(3, 21); to(9, 18); to(13, 12); to(14.6f, 5); to(17.8f, 4); to(19.2f, 0); to(17.4f, -4); to(14.8f, -2.6f); to(13.8f, -9.5f); to(8.6f, -16.8f); to(0, -19.4f); to(-8.6f, -16.8f); to(-13.8f, -9.5f); to(-14.8f, -2.6f); to(-17.4f, -4); to(-19.2f, 0); to(-17.8f, 4); to(-14.6f, 3.2f); to(-13.6f, -3);
  for (int i = 0; i <= 13; ++i) { float u = i / 13.f; to(-10.8f + 8.0f * u, -7.2f - 1.4f * std::sin(PI * u) + (i & 1 ? 1.5f : -1.3f)); }
  ring(-6, -1.4f, 3.0f, -.6f, 1.0f); ring(-5.8f, -1.2f, .75f, -.6f, 1.6f); to(-2.2f, 1.6f); to(-3.6f, 4.6f); to(-1.4f, 6.4f); to(1.4f, 6.4f); to(3.6f, 4.6f); to(2.2f, 1.6f); ring(6, -1.4f, 3.0f, PI, 1.0f); ring(6.2f, -1.2f, .75f, PI, 1.6f);
  for (int i = 0; i <= 14; ++i) { float u = i / 14.f; to(2.8f + 8.0f * u, -9.8f - 3.4f * std::sin(PI * (.10f + .80f * u)) + (i & 1 ? 1.5f : -1.3f)); }
  to(13.4f, -6); to(14.0f, 2);
  for (int i = 0; i <= 32; ++i) { float u = i / 32.f, x = 12.2f - 24.4f * u, v = std::abs(x) / 12.2f, m = 9.9f + 1.2f * std::sin(PI * v) - 4.4f * v * v * v, h = 2.7f * (1 - .60f * v) * (v < .08f ? .6f : 1); to(x, m + (i & 1 ? h : -h)); }
  to(-13.2f, 11); to(-9, 17.4f); to(-5, 15.6f); to(-2.6f, 15.4f); to(0, 16.2f); to(2.6f, 15.2f); to(4.0f, 17.5f); return o;
}

static void ball(std::vector<Yarn>& out, float x, float y, float roll, float R) {
  float base = std::max(1.f, height(x, y)); Yarn core; core.r = R * .93f; core.c = wool(RED2); core.p = {{x, y, base}, {x + .01f, y, base}}; out.push_back(core);
  for (int k = 0; k < 17; ++k) {
    float a = rnd(k, 81) * 2 * PI, b = std::acos(rnd(k, 82) * 1.7f - .85f); std::array<float, 3> n{std::sin(b) * std::cos(a), std::sin(b) * std::sin(a), std::cos(b)}, u{-std::sin(a), std::cos(a), 0}, v{n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]};
    Yarn q; q.r = .52f; q.c = wool(k % 3 ? RED : RED3); q.fuzz = .6f; float off = (rnd(k, 83) - .5f) * .5f, m = std::sqrt(1 - off * off), co = std::cos(roll), si = std::sin(roll);
    for (int s = 0; s <= 56; ++s) { float f = 2 * PI * s / 56, X = R * (m * (u[0] * std::cos(f) + v[0] * std::sin(f)) + off * n[0]), Y = R * (m * (u[1] * std::cos(f) + v[1] * std::sin(f)) + off * n[1]), Z = R * (m * (u[2] * std::cos(f) + v[2] * std::sin(f)) + off * n[2]), xx = X * co - Y * si, yy = X * si + Y * co;
      if (Z > -.6f) q.p.push_back({x + xx, y + yy, base + Z}); else if (q.p.size() > 1) { out.push_back(q); q.p.clear(); } else q.p.clear(); }
    if (q.p.size() > 1) out.push_back(q);
  }
}
/** Every piece of loose yarn there is at second `t`. */
static std::vector<Yarn> threads(float t) {
  std::vector<Yarn> out; const C3 red = wool(RED); auto even = [](float k) { return [k](float, float) { return k; }; };
  if (t < 4.6f) {                                       // pulled out of the picture, then on its way to Grandma
    Pt a = HEM.hold(t); float side = std::sin(t * 7); a.x = lerp(a.x, 32, ease(2.25f, 2.5f, t)); float slack = ease(2.35f, 2.95f, t);
    std::vector<Pt> taut = {{a.x, a.y, .5f}, {lerp(a.x, 33, .10f), a.y + 1.6f, .7f}, {lerp(a.x, 34, .55f), lerp(a.y, 112, .30f), .4f}, {lerp(a.x, 34, .85f) + side * .5f, lerp(a.y, 112, .62f), .2f}, {34 + side, 113, .2f}};
    std::vector<Pt> gone = {{26, 70, .2f}, {31, 78, .2f}, {42, 88, .2f}, {60, 90, .2f}, {87, 87.5f, 3.f}}; for (int i = 0; i < 5; ++i) { float s = ease(0, 1, clamp01(slack * 1.25f - .06f * i)); taut[i] = {lerp(taut[i].x, gone[i].x, s), lerp(taut[i].y, gone[i].y, s) - 6 * s * (1 - s), taut[i].z}; }
    float lose = ease(3.5f, 4.5f, t); auto line = through(taut, 700); if (lose > 0) line = crop(line, std::min(.9f, lose), 1, 700);
    out.push_back(kink(line, [&](float u, float) { return lerp(.30f + .75f * std::exp(-u * 14), .9f, slack); }, .95f, lerp(18, 40, slack), -t * 5.5f * (1 - slack), 3, red, .52f)); out.back().loose0 = t > 2.36f;
  }
  if (t > 3.6f && t < 7.2f) {                           // the coil in her lap, loop by loop
    float n = 1.5f + 13 * clamp01((t - 3.9f) / 2.5f); int N = int(n * 90); std::vector<Pt> p(N); float cx = MX, cy = MY + 48;
    for (int i = 0; i < N; ++i) { float a = i / 90.f * 2 * PI, k = i / 90.f, r = 1 + .13f * (rnd(int(k), 91) - .5f) + .05f * std::sin(a * 1.7f + k), lift = k * .16f; p[i] = {cx + std::cos(a) * (11.6f - .10f * k) * r + (rnd(int(k), 92) - .5f) * 1.1f, cy + std::sin(a) * 6.0f * r - lift * 1.1f, 4.0f + lift * .75f + .6f * std::sin(a)}; }
    p.push_back({MX + 10.0f + 1.4f * std::cos(11 * (t - 4)), MY + 45.5f + 1.5f * std::sin(11 * (t - 4)), 6.4f}); out.push_back(kink(p, even(.55f), .55f, n * 11, 0, 9, red, .55f, false));
    std::vector<Pt> in = {{MX - 52, 92, .3f}, {MX - 34, 93, .3f}, {MX - 20, 90, .6f}, {MX - 11, MY + 48, 4.6f}}; auto line = through(in, 420); if (t < 4.55f) line = crop(line, .35f, 1, 420); out.push_back(kink(line, even(.8f), .9f, 26, -t * 3, 4, red, .52f, true));
  }
  if (t > 6.0f && t < 11.45f) {                         // the kinks, his face in them, and the fall into the water
    float X = 96, Y = 150, pull = bump(7.05f, 7.28f, 7.34f, 7.5f, t), wob = t > 7.34f ? std::exp(-(t - 7.34f) * 3.2f) * std::sin((t - 7.34f) * 19) : 0, open = clamp01(pull);
    std::vector<Pt> a = {{X + 4, 93, 1}, {X + 6, 108, .2f}, {X + 10, 119, .2f}}; for (int r = 0; r < 5; ++r) { float s = r & 1 ? 1 : -1, y = 127.0f + r * 11.4f, w = 2.5f * (1 - .85f * open) + 1.0f * wob; for (int q = 0; q <= 6; ++q) { float u = q / 6.f; a.push_back({X + s * lerp(-17.5f, 17.5f, u) * (1 + .05f * open), y + w * std::sin(u * 7 + r * 2.1f + .5f * std::sin(t * 1.7f)) + .8f * std::sin(t * 1.3f + r), .2f}); } a.push_back({X + s * 20.5f, y + 5.6f, .2f}); } a.push_back({X + 3, 196, .2f});
    std::vector<Pt> f; f.push_back({X - 32, Y + 34, .2f}); f.push_back({X - 17, Y + 27, .2f}); for (auto& p : faceLine()) f.push_back({X + p.x * 1.02f, Y + 3 + p.y * 1.02f, .2f}); f.push_back({X + 9, Y + 34, .2f}); f.push_back({X + 4, Y + 48, .2f});
    constexpr int N = 2800; static const auto B = through(f, N); auto A = through(a, N); std::vector<Pt> p(N);
    for (int i = 0; i < N; ++i) {
      float u = float(i) / N, s = spring(8.14f + .22f * u, 8.50f + .22f * u, t) * (t > 8.14f + .22f * u); p[i] = {lerp(A[i].x, B[i].x, s), lerp(A[i].y, B[i].y, s), .2f + 3 * s * (1 - s)};
      float g = 9.70f + .42f * noise(i / 170.f, 1, 95) + .16f * u, d = ease(g, g + .62f, t), an = u * 47 + (t - 10.4f) * 1.7f, far = .55f + .45f * std::sin(u * 163), hx = X + std::cos(an) * 12.5f * far, hy = WATER - .5f + std::sin(an) * 4.7f * far; float e = d * d; p[i].x = lerp(p[i].x, hx, d); p[i].y = lerp(p[i].y, hy, e); if (d > 0) p[i].z += 7 * std::sin(PI * d) * .5f;
      float sink = ease(g + .55f, g + 1.0f, t); p[i].z = lerp(p[i].z, -.72f, sink); if (t > 11.1f) p[i].z -= 3 * ease(11.10f, 11.30f, t);
    }
    float face = ease(8.2f, 8.6f, t); out.push_back(kink(p, [&](float, float) { return lerp(1.0f - .80f * open + .22f * wob, .36f, face) + .35f * ease(9.7f, 10.1f, t); }, 1.25f, lerp(96, 170, face), 0, 6, red * lerp(1.f, .75f, ease(10.6f, 11.f, t)), .52f));
  }
  if (t > 11.1f && t < 14.4f) {                         // the hank on its peg
    float rise = 1 - spring(11.10f, 12.45f, t), front = lerp(200, 262, ease(12.28f, 13.02f, t)), len = 34 + 7.5f * ease(12.35f, 13.05f, t), sway = std::exp(-(t - 11.5f) * 1.3f) * std::sin((t - 11.5f) * 6) * 1.6f * ease(11.4f, 11.7f, t); constexpr int L = 9, M = 260; std::vector<Pt> p;
    for (int k = 0; k < L; ++k) for (int i = 0; i < M; ++i) { float a = 2 * PI * i / M, w = 1.3f + .58f * ((k * 4) % L), g = std::sin(a / 2), yy = (1 - std::cos(a)) / 2, y = 204.6f + (len + 1.6f * (rnd(k, 97) - .5f)) * yy; p.push_back({96 - std::sin(a) * w * (.35f + .65f * g * g) - (k - 4) * .10f + sway * yy * yy, y + rise * 47, 5.2f + 1.5f * rnd(k * 2 + (i > M / 2), 98) + .8f * g}); }
    auto y = kink(p, [&](float, float yy) { return .06f + .94f * ease(front - 9, front + 5, yy); }, .85f, 9 * 26, 0, 12, red * lerp(.72f, 1.f, ease(11.8f, 13.2f, t)), .5f, false);
    for (auto& q : y.p) if (q.y > WATER - 2.5f) q.z -= (q.y - WATER + 2.5f) * 2.6f + 1.5f; out.push_back(y);
  }
  if (t > 13.05f && t < 15.9f) {                        // from the hank to the first collar
    float go = ease(13.05f, 13.75f, t); Pt b = t < 14.24f ? Pt{lerp(152, 172, clamp01((t - 13.55f) / .75f)), KY + 16.5f, 0} : GIRL_ON.hold(t); std::vector<Pt> k = {{97.5f, 242, 3}, {102, 251, 3}, {114, 268, .3f}, {130, 279, .2f}, {144, lerp(276, 281, go), .2f}, {b.x - 3, lerp(b.y, 281, .3f), .4f}, {b.x, b.y, .6f}}; auto line = through(k, 900); if (go < 1) line = crop(line, 0, std::max(.02f, go), 900);
    out.push_back(kink(line, even(.22f), .8f, 34, -t * 2, 15, red, .52f)); out.back().loose1 = go < 1;
  }
  if (t > 15.95f && t < 17.3f) {                        // out of her sweater into the child's
    Pt a = GIRL_OFF.hold(t), b = CHILD_ON.hold(t); if (t < 16.2f) b.x = lerp(a.x + 10, 208, ease(15.95f, 16.2f, t)); std::vector<Pt> k = {{a.x, a.y, .5f}, {a.x + 4, a.y + 4, .4f}, {187, 276, .3f}, {202, 281, .3f}, {b.x - 3, lerp(b.y, 281, .3f), .4f}, {b.x, b.y, .6f}}; out.push_back(kink(through(k, 700), even(.45f), .9f, 30, t * 4, 16, red, .52f));
  }
  if (t > 17.2f && t < 18.9f) {                         // out of the child's into the hat, round and round
    Pt a = CHILD_OFF.hold(t); float rows = hatRows(t), y = BY + lerp(-7, -25, rows), w = 14 * std::sqrt(std::max(.02f, 1 - std::pow(std::max(0.f, (BY - 9 - y) / 14.5f), 2.f))), s = std::sin(t * 21); Pt b{BX + 2.5f + w * s, y, 0}; if (t < 17.45f) { b.x = lerp(a.x + 8, BX - 12, ease(17.2f, 17.45f, t)); }
    if (rows >= 1) b = {BX + 2.4f, BY - 25, 0}; std::vector<Pt> k = {{a.x, a.y, .5f}, {a.x + 5, a.y + 6, .4f}, {252, 262, .3f}, {268, 256, .3f}, {BX - 20, b.y + 5, .3f}, {b.x < BX - 8 ? b.x - 3 : BX - 13, b.y + 1.2f, .4f}, {b.x, b.y, .8f}}; float eat = ease(17.95f, 18.5f, t); if (eat < 1) out.push_back(kink(crop(through(k, 700), eat, 1, 700), even(.45f), .9f, 30 * (1 - eat) + 1, t * 4, 17, red, .52f)); if (eat > 0 && !out.empty()) out.back().loose0 = true;
  }
  if (t > 18.4f) {                                      // out of the bobble, over the green sleeve, to the ball, which winds up what lies in the snow
    float bx = t < 23.7f ? 334 : ballX(t), by = ballY(t), go = ease(18.4f, 19.1f, t), sw = std::sin(t * 1.9f) * .7f; std::vector<Pt> k = {{BX + 2.6f, BY - 25, .8f}, {BX + 7, BY - 28 + sw, .3f}, {BX + 13, BY - 22 + sw, .3f}, {BX + 18, BY - 8, .3f}, {BX + 22, BY + 6, .3f}, {BX + 29, BY + 20, .3f}, {332, 265.5f, .3f}};
    if (bx > 342) for (float x = 342; x < bx - 4; x += 9) k.push_back({x, hill(x) + 3.3f + 1.1f * std::sin(x * .5f), .4f}); k.push_back({bx, by + 3.6f, .5f}); auto line = through(k, int(500 + (bx - 334) * 9)); if (go < 1) line = crop(line, 0, std::max(.02f, go), 500);
    float turns = 20 + (bx - 334) * .30f, wound = t > 27.75f ? lerp(.55f, .999f, ease(27.75f, 28.6f, t)) : 0; if (wound > 0) line = crop(line, wound, 1, std::max(60, int(line.size() * (1 - wound))));
    if (t < 28.6f) { out.push_back(kink(line, even(.40f), .85f, turns * (1 - wound), turns * wound, 18, red, .52f)); out.back().loose1 = go < 1; out.back().loose0 = wound > 0; } if (t > 22.5f) ball(out, bx, by, (bx - 334) / 4.6f, 4.8f);
  }
  if (t > 26.4f) {                                      // one thread through all of them
    float w = t * 2.1f; std::vector<Pt> k = {{408, 267, .3f}, {422, 262 + std::sin(w) * .6f, .4f}, {435, 253 + std::sin(w + 1) * .8f, .4f}, {447, 255 + std::sin(w + 2) * .8f, .4f}, {459, 258.5f + std::sin(w + 3) * .7f, .4f}, {468.5f, 251 + std::sin(w + 3.5f) * .5f, .4f}, {474, 241, .5f}, {480.6f, 235.6f, .5f}, {487.4f, 242, .4f}, {491, 252 + std::sin(w + 5) * .6f, .4f}, {495.6f, 255, .4f}};
    for (auto& p : k) p.x += FAMILY; float up = std::max(.02f, ease(26.4f, 27.2f, t)); out.push_back(kink(crop(through(k, 1000), 0, up, int(1000 * up)), even(.42f), .95f, 36 * up, t * .5f, 19, red, .55f)); out.back().loose1 = up < 1;
    Pt e{ballX(t) - 1, ballY(t) + 3, .5f}; if (t > 27.3f) { std::vector<Pt> q = {{496 + FAMILY, 254.5f, .4f}, {494 + FAMILY, 263, .4f}, {497 + FAMILY, 269, .4f}, {(497 + FAMILY + e.x) / 2, 271.5f + .4f * std::sin(w), .4f}, e}; out.push_back(kink(crop(through(q, 400), 1 - ease(27.3f, 28.0f, t) * .999f, 1, 400), even(.4f), .85f, 12, 0, 20, red, .52f)); }
  }
  return out;
}

struct Key { float t, x, y, zoom; };
static Key camera(float t) {
  static const Key k[] = {{0, 30, 53.3f, 1.05f}, {2.6f, 30, 53.3f, 1.0f}, {3.12f, 31, 53.3f, 1}, {3.98f, 96, 53.3f, 1}, {6.15f, 96, 54.3f, 1.06f}, {6.95f, 96, 150, 1.34f}, {9.75f, 96, 150.5f, 1.42f}, {10.5f, 96, 232, 1}, {13.15f, 96, 232, 1.04f}, {13.95f, 162, 232, 1}, {15.8f, 162, 231.5f, 1.05f}, {16.45f, 228, 232, 1}, {17.08f, 228, 232, 1.03f}, {17.75f, 294, 238, 1}, {20.4f, 294, 236, 1.05f}, {21.15f, 290.2f, 227.4f, .89f}, {22.95f, 290.0f, 226.9f, .90f}, {24.05f, 354, 230, .80f}, {25.95f, 415, 230, .73f}, {26.66f, 417.5f, 230, .73f}, {27.60f, 508.4f, 229.2f, .59f}, {29.7f, 508.6f, 228.6f, .574f}, {40, 508.6f, 228.6f, .574f}};
  int i = 0; while (t >= k[i + 1].t) ++i; float d = k[i + 1].t - k[i].t, f = (t - k[i].t) / d; bool drift = std::abs(k[i].x - k[i + 1].x) + std::abs(k[i].y - k[i + 1].y) < 34; f = f * f * (3 - 2 * f); (void)drift; return {t, lerp(k[i].x, k[i + 1].x, f), lerp(k[i].y, k[i + 1].y, f), k[i].zoom * std::pow(k[i + 1].zoom / k[i].zoom, f)};
}

/** Moves the cloth on by one frame, then stamps what the camera sees. */
static void step(Sheet& s, int frame, bool draw) {
  float t = frame / 30.f; Key c = camera(t); s.cx = c.x; s.cy = c.y; s.scale = 18.f * c.zoom * s.w / 1080.f; float hw = s.w * .5f / s.scale + 2, hh = s.h * .5f / s.scale + 3;
  int i0 = std::max(0, int(c.x - hw) - I0 - 1), i1 = std::min(NI - 1, int(c.x + hw) - I0 + 1), j0 = std::max(0, int((c.y - hh) / ROW) - J0 - 1), j1 = std::min(NJ - 1, int((c.y + hh) / ROW) - J0 + 1);
#pragma omp parallel for schedule(dynamic, 4)
  for (int j = j0; j <= j1; ++j) for (int i = i0; i <= i1; ++i) {
    // In the evening a stitch that changes again at once does so without its pop, so that a wagging tail stays whole.
    Knot& k = cloth[j * NI + i]; bool rung = false; Cell o = scene(i + I0 + .5f, (j + J0 + .5f) * ROW, i + I0, j + J0, t, rung);
    if (!k.seen) { k = {o.c, o.c, -100, o.h, rung, true}; continue; }
    if (o.c != k.now || rung != k.rung) { k.old = k.now; k.now = o.c; k.rung = rung; k.since = i + I0 > EVENING && frame - k.last < 18 ? -100 : frame; k.last = frame; } k.h += (o.h - k.h) * .55f;
  }
  if (!draw) return;
  s.stamps.clear(); s.hairs.clear(); auto H = [&](int i, int j) { auto& k = cloth[std::clamp(j, 0, NJ - 1) * NI + std::clamp(i, 0, NI - 1)]; return k.seen ? k.h : 0.f; };
  for (int j = j0; j <= j1; ++j) for (int i = i0; i <= i1; ++i) {
    const Knot& k = cloth[j * NI + i]; int id = i * 1009 + j * 9176; float x = i + I0 + .5f, y = (j + J0 + .5f) * ROW, wx = .10f * std::sin(y * .13f + t * 1.1f) + .06f * std::sin(x * .21f - t * .8f), wy = .10f * std::sin(x * .11f + t * .9f);
    x += wx + .05f * (rnd(id, 1) - .5f); y += wy + .06f * (rnd(id, 2) - .5f); float fold = .30f * std::sin(x * .085f + y * .030f + .4f * std::sin(t * .5f)) + .18f * std::sin(x * .19f - y * .07f + 2);
    // The slope comes from two stitches away on each side as well, so a padded form turns softly.
    float tx = (H(i - 1, j) - H(i + 1, j)) * .34f + (H(i - 2, j) - H(i + 2, j)) * .10f, ty = ((H(i, j - 1) - H(i, j + 1)) * .34f + (H(i, j - 2) - H(i, j + 2)) * .10f) / ROW; tx = std::clamp(tx, -1.3f, 1.3f) + fold * .22f; ty = std::clamp(ty, -1.3f, 1.3f);
    float v = .88f + .24f * rnd(id, 3), age = float(frame - k.since), sx = 1, sy = 1, up = 0; C3 a = wool(std::max(0, k.now)), dyed = {a.r * v * (1 + .05f * (rnd(id, 4) - .5f)), a.g * v, a.b * v * (1 + .08f * (rnd(id, 5) - .5f))}; int kind = int(rnd(id, 6) * Stitches::KINDS);
    if (k.rung) { s.stamps.push_back({x, y, 1, 1, 0, k.h * .3f, tx, ty, wool(CREAM) * v, kind}); s.stamps.push_back({x, y, 1.06f, 1, .12f * (rnd(id, 7) - .5f), k.h * .5f + .45f, 0, 0, dyed, Stitches::KINDS}); continue; }
    if (age < 6) {
      float f = (age + 1) / 7, g = f < .55f ? ease(0, .55f, f) * 1.14f : lerp(1.14f, 1, ease(.55f, 1, f)); sx = .35f + .65f * g; sy = .30f + .70f * g; up = .55f * std::sin(PI * f); bool freed = i + I0 < EVENING && k.old >= RED && k.old <= RED3 && (k.now < RED || k.now > RED3);
      if (freed) { sx = sy = 1; up = 0; if (age < 5) { C3 q = wool(k.old) * v; float e = age / 5; s.stamps.push_back({x + (rnd(id, 8) - .5f) * e * 1.2f, y + .7f * e, 1 + .35f * e, 1 - .55f * e, (rnd(id, 9) - .5f) * 2.4f * e, k.h + .35f + 1.3f * e, tx, ty, q, kind}); } }
      else if (age < 2) s.stamps.push_back({x, y, 1 - .3f * age, 1 - .35f * age, 0, k.h + .25f, tx, ty, wool(std::max(0, k.old)) * v, kind});
    }
    s.stamps.push_back({x, y, sx, sy, .10f * (rnd(id, 10) - .5f), k.h + up, tx, ty, dyed, kind});
    for (int n = 0; n < 3; ++n) { float an = rnd(id, 20 + n) * 2 * PI, l = .35f + .55f * rnd(id, 30 + n); s.hairs.push_back({x + (rnd(id, 40 + n) - .5f) * .8f, y + (rnd(id, 50 + n) - .5f) * .8f, std::cos(an) * l, std::sin(an) * l, (rnd(id, 60 + n) - .5f) * .8f, dyed * 1.35f + C3{.03f, .03f, .025f}, .30f}); }
  }
  s.yarns = threads(t); int m = 0;
  for (auto& y : s.yarns) { float run = 0; for (size_t i = 1; i < y.p.size(); ++i) { auto a = y.p[i - 1], b = y.p[i]; float dx = b.x - a.x, dy = b.y - a.y, l = std::hypot(dx, dy); run += l; if (a.z + y.r < height(a.x, a.y)) continue; if (run > .16f && std::abs(a.x - c.x) < hw && std::abs(a.y - c.y) < hh) { run = 0; ++m; int id = int(i) * 37 + m % 3; float sd = rnd(id, 70) < .5f ? -1 : 1, q = .55f + .8f * rnd(id, 71), il = 1 / std::max(l, 1e-4f), nx = -dy * il * sd, ny = dx * il * sd, al = (rnd(id, 72) - .5f) * 1.6f; s.hairs.push_back({a.x + nx * y.r * .8f, a.y + ny * y.r * .8f, (nx + dx * il * al) * q * y.r * 1.5f, (ny + dy * il * al) * q * y.r * 1.5f, (rnd(id, 73) - .5f) * 1.1f, y.c * 1.3f + C3{.05f, .012f, .012f}, .42f * y.fuzz}); } } }
  s.dusk = bump(9.9f, 10.6f, 13.2f, 14.0f, t); s.night = ease(320, 345, c.x); s.warm = lerp(1.f, 1.12f, bump(10.2f, 10.8f, 13.2f, 13.9f, t)) * lerp(1.f, 1.10f, s.night);
  Key o = camera(t - 1 / 30.f); s.vx = (c.x - o.x) * s.scale; s.vy = (c.y - o.y) * s.scale; s.lay(); s.light(frame);
}

int main(int n, char** a) {
  float k = n > 1 ? std::strtof(a[1], nullptr) : 1; Sheet s(int(1080 * k + .5f), int(1920 * k + .5f), std::getenv("SS") ? std::strtof(std::getenv("SS"), nullptr) : 1.5f);
  auto put = [&] { std::fwrite(s.out.data(), 1, s.out.size(), stdout); std::fflush(stdout); };
  if (n > 4 && !std::strcmp(a[2], "from")) { int f = std::atoi(a[3]), c = std::atoi(a[4]), e = std::getenv("EACH") ? std::atoi(std::getenv("EACH")) : 1; for (int i = f - 14; i < f + c; ++i) { bool d = i >= f && (i - f) % e == 0; step(s, i, d); if (d) put(); } return 0; }
  for (int m = 2; m < n; ++m) { for (auto& c : cloth) c = {}; int f = int(std::strtof(a[m], nullptr) * 30 + .5f); for (int i = f - 14; i <= f; ++i) step(s, i, i == f); put(); }
}
