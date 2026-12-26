// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/// "Tomorrow is sitting on your bed": the whole film, from the acting of its puppets to the finished frame.
///
///     bed sprites.bin still out.ppm <width> <second> [<second> ...]     one row of moments
///     bed sprites.bin film <width> <first frame> <last frame>           1080x1920 RGB at 30 fps on standard output
///
/// `pose` sets the stage for a moment, `field` (in `set.hpp`) measures it, `paint` colors what a ray meets. The puppets are
/// exposed on twos, as in stop motion; the camera's own drift is laid over them at the full 30 frames a second. Outlines are
/// sampled four times more, and felt grows loose fibers along them.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "set.hpp"

struct Sprite {
  int w = 0, h = 0; std::vector<uint8_t> px;
  /// Coverage at `u`, `v` from 0 to 1, smoothly between the pixels.
  float at(float u, float v) const {
    float x = u * w - .5f, y = v * h - .5f;
    if (x < 0 || y < 0 || x >= w - 1 || y >= h - 1) return 0;
    int i = int(x), j = int(y); float a = x - i, b = y - j;
    const uint8_t* p = &px[size_t(j) * w + i];
    return (mix(mix(p[0], p[1], a), mix(p[w], p[w + 1], a), b)) / 255.f;
  }
};
enum { DENTIST, RENTLINE, CAKELINE, TOOTHUP, TOOTHDOWN, BILLUP, BILLDOWN, CAKEUP, CAKEDOWN, LISTLEFT, LISTRIGHT, RENTHEAD, SPRITES };
static Sprite sprite[SPRITES];

struct Camera { F3 eye, look; float lens = 3; float roll = 0; };
static Camera cam;
static float zoom = 1, shakex = 0, shakey = 0, soft = 0;

static float spring(float t, float speed, float fade) { return t < 0 ? 0 : expf(-fade * t) * cosf(2 * PI * speed * t); }
static float ring_(float t, float speed, float fade) { return t < 0 ? 0 : expf(-fade * t) * sinf(2 * PI * speed * t); }
static float arrive(float a, float b, float t) { float k = ss(a, b, t); return k + (t > b ? .10f * ring_(t - b, 2.6f, 7) : 0); }
static float blink(float t, std::initializer_list<float> when) { float k = 0; for (float w : when) k = std::max(k, 1 - clamp01(fabsf(t - w) / .11f)); return k; }

constexpr float MEDIUM = 5.86f, CLICK = 6.35f, CUT_PAGE = 7.3f, CUT_LAB = 10.8f, CUT_LIST = 18.7f, CUT_BED = 20.95f, OFF = 21.75f, CUT_WORRY = 22.3f, CUT_LAST = 26.7f;
constexpr float WRITE[3][2] = {{7.55f, 8.45f}, {8.75f, 9.25f}, {9.55f, 10.05f}}, FOLD[3] = {8.4f, 9.2f, 9.95f}, FOLDS[3] = {.85f, .75f, .65f};

static F3 pageat(float u, float v, float y = .02f) { return S.bookpose.out({(u - .5f) * .62f, y, (v - .5f) * .86f}); }

/// A gaze from a head at `from` toward `to`, in that head's own frame.
static F3 toward(const Pose& head, F3 to) { return norm(head.turned(to - head.at)); }

/// The sleeper's bed as it stands in the bedroom.
static void bedroom(float t) {
  Bed& b = S.bed[0];
  b.breath = .035f * sinf(t * 1.7f);
  b.head = Pose({0, 1.80f, -2.12f}, {0, -.16f, 0}, {1.12f, 1.12f, 1.12f});
  S.curtain = t * 1.1f;
}

/// The one move of the camera through the set, in the lab: from both beds and their lists up to the faces and the clock.
constexpr float MOVE[2] = {15.5f, 16.6f};
static void lablens(float t) {
  float k = ss(MOVE[0], MOVE[1], t);
  cam = {mix(F3{0, 4.55f, 9.0f}, F3{.10f, 3.85f, 8.4f}, k), mix(F3{0, 2.22f, -1.4f}, F3{.04f, 2.83f, -2.0f}, k), mix(4.55f, 5.95f, k)};
}

/// Keep a gaze where the eyes can show it: near the middle of the head and, for the camera, with the iris still in sight.
/// What is left of a turn is the head's to do. `view` points at the camera from the head, in its own frame; `most` is the angle between.
static void restrain(F3 view, float most, Look& eyes) {
  F3 g = norm(eyes.gaze);
  view = norm(view);
  float flat = std::max(.05f, hypotf(g.x, g.z)), yaw = std::min(.60f, std::max(-.60f, atan2f(g.x, g.z)));
  g = {flat * sinf(yaw), g.y, flat * cosf(yaw)};
  float away = acosf(std::min(1.f, dot(g, view)));
  if (away > most) g = norm(view * sinf(away - most) + g * sinf(most));
  eyes.gaze = g;
}

static void pose(float t) {
  S = Scene{};
  S.time = t;
  Bed& b = S.bed[0];
  zoom = 1, shakex = shakey = soft = 0;
  bedroom(t);
  if (t < CUT_PAGE || (t >= CUT_BED && t < CUT_WORRY)) {
    bool late = t > 15;
    cam = {{0, 4.75f, 5.9f}, {0, 1.86f, -.75f}, 3.62f};
    if (late || t >= MEDIUM) cam = {{.30f, 3.35f, 4.4f}, {.36f, 1.98f, -1.9f}, 3.75f};
    S.lampon = late ? (t < OFF ? 1.f : 0.f) : (t >= CLICK ? 1.f : 0.f);
    float lampflick = S.lampon > 0 && !late ? 1 - .5f * spring(t - CLICK, 6, 14) : 1;
    S.lampon *= lampflick;
    S.moon = 1;
    // The hand comes out from the quilt, finds the switch, and stays a moment.
    float reach = late ? ss(21.15f, 21.68f, t) - ss(21.82f, 22.2f, t) : ss(5.86f, 6.30f, t) - .25f * ss(6.7f, 7.2f, t);
    b.tuck = late ? ss(20.95f, 21.15f, t) : ss(5.40f, 5.62f, t);
    if (reach > .02f) {
      F3 knob = S.lamp + F3{-.10f, .25f, .13f}, rest{.70f, 1.10f, -1.72f};
      S.hand = true;
      S.grip = mix(rest, knob, reach) + F3{0, .10f * sinf(PI * reach), .10f * sinf(PI * reach)} - F3{0, .03f * blink(t, {late ? OFF : CLICK}), 0};
      S.tip = S.grip;
      S.wrist = S.grip + F3{-.33f, -.02f, .11f};
      // The elbow stays under the hem, which goes back as the quilt comes down.
      S.elbow = mix(F3{.45f, 1.05f, -1.55f}, mix(F3{.72f, 1.32f, -1.62f}, F3{.74f, 1.14f, -1.84f}, late ? 1 : ss(6.40f, 6.9f, t)), reach);
    }
    if (!late) {
      float land = .36f, step = ss(3.35f, 3.75f, t) + ss(4.2f, 4.5f, t) + ss(4.95f, 5.3f, t), small = .88f;
      bool near = t >= MEDIUM;
      // The tooth: already falling at the first frame.
      Guest& g = S.tooth;
      g.on = true;
      float fall = t < land ? 1.55f * (1 - (t / land) * (t / land)) : 0, squash = t < land ? -.10f : .30f * spring(t - land, 2.6f, 5.5f);
      float hopa = fabsf(sinf(PI * (ss(.0f, 1.f, step) + ss(1.f, 2.f, step) + ss(2.f, 3.f, step)))) * .10f;
      F3 at{-.74f - .05f * step, 1.20f + fall + hopa - .02f, .42f - .15f * step};
      if (near) at = {-.92f, 1.2f, .25f};
      float sway = .05f * sinf(t * 5.2f);
      g.pose = Pose(at, {.35f + .10f * sinf(t * 2.1f) + .25f * ss(3.6f, 3.9f, t), t < land ? .12f : .06f * ring_(t - land, 2, 4), sway + .16f * ss(3.0f, 3.2f, t) - .16f * ss(3.6f, 3.9f, t)},
                    F3{1 + squash * .55f, 1 - squash, 1 + squash * .55f} * small);
      float tap = ss(2.95f, 3.12f, t) - ss(3.75f, 4.0f, t);
      g.a = tap * (1 - .30f * blink(t, {3.27f}) - .30f * blink(t, {3.47f}));
      g.b = sinf(step * PI * 2);
      g.c = 1;
      g.eyes.lid = std::max(.0f, blink(t, {1.45f, 4.6f, 6.0f}));
      // The bill: over the right edge.
      Guest& r = S.bill;
      r.on = t > .75f;
      float up = arrive(.85f, 1.75f, t), hop = .22f * sinf(PI * ss(.85f, 1.75f, t)) + .05f * fabsf(sinf(t * 11)) * (t < 1.7f);
      r.pose = Pose({mix(1.75f, .78f, up) + .03f * step, mix(-.35f, 1.17f, up) + hop, .02f - .16f * step}, {-.30f - .1f * sinf(t * 1.7f), -.05f, -.75f * (1 - up) + .05f * sinf(t * 4.1f) - .10f * blink(t, {4.05f})},
                    F3{1, 1 + .10f * ring_(t - 1.7f, 3, 6) + .08f * ring_(t - 4.0f, 3, 5), 1} * small);
      if (near) r.pose = Pose({1.02f, 1.12f, 1.45f}, {-.5f, -.05f, .05f * sinf(t * 4.1f)}, F3{1, 1, 1} * .8f);
      r.a = t < 3.95f ? 0 : (ss(3.95f, 4.25f, t) + .12f * ring_(t - 4.25f, 3, 6)) * 1.0f;
      r.b = t > 1.8f ? std::max(0.f, sinf(t * 2 * PI * 2.6f)) : 0;
      r.eyes.lid = .12f + .88f * blink(t, {2.5f, 4.9f});
      // The cake: over the foot of the bed.
      Guest& c = S.cake;
      c.on = t > 1.35f;
      float cu = arrive(1.5f, 2.5f, t);
      float wob = ring_(t - 2.4f, 2.2f, 2.6f) + 1.25f * ring_(t - 4.72f, 2.6f, 2.1f) + .22f * sinf(t * 6.3f);
      c.pose = Pose({.10f + .05f * sinf(t * 9) * (t < 2.4f), mix(-.10f, 1.35f, cu) + .30f * sinf(PI * ss(1.5f, 2.5f, t)), mix(2.25f, 1.15f, cu) - .10f * step}, {-.38f + .12f * wob, .0f, .16f * wob}, F3{1, 1 - .07f * wob, 1} * .92f);
      if (near) c.pose.at = {-.12f, 1.08f, 1.95f};
      c.a = wob * .55f, c.c = wob;
      c.b = .25f * ss(1.8f, 3.2f, t) + .75f * ss(4.75f, 5.7f, t);
      c.eyes.lid = blink(t, {3.0f, 5.5f});
      b.dip[0] = at, b.dip[1] = r.pose.at, b.dip[2] = c.pose.at;
      b.deep[0] = t < land ? 0 : .10f + .22f * spring(t - land, 2.4f, 4.2f);
      b.deep[1] = .08f * up, b.deep[2] = .10f * cu;
      float jolt = t < land ? 0 : ring_(t - land, 2.4f, 4.2f);
      shakey = -.012f * jolt;
      // The sleeper: eyes first, the head an instant later.
      struct Cue { float t; F3 to; };
      const Cue cue[] = {{-1, {-.7f, 3.f, .4f}}, {.42f, {-.66f, 1.7f, .4f}}, {1.05f, {.9f, 1.7f, 0}}, {1.95f, {.1f, 1.6f, 1.2f}}, {2.75f, {0, 3.4f, 6}}, {3.15f, {-.66f, 1.9f, .2f}}, {4.0f, {.7f, 1.6f, .1f}}, {4.72f, {.1f, 1.5f, .9f}}, {5.55f, {1.7f, 1.9f, -1.7f}}, {6.6f, {-.3f, 1.8f, .4f}}, {6.95f, {.0f, 3.2f, 6}}};
      auto look = [&](float when) { F3 to = cue[0].to; for (const Cue& c : cue) to = mix(to, c.to, ss(c.t, c.t + .14f, when)); return to; };
      F3 eye = look(t), turn = look(t - .13f);
      float yaw = atan2f(turn.x, turn.z + 2.12f);
      b.head = Pose({.0f + .04f * sinf(yaw), 1.80f + .20f * std::max(-.4f, jolt), -2.12f}, {yaw * .55f, -.14f, -.05f * sinf(t * .9f) - yaw * .10f}, {1.12f, 1.12f, 1.12f});
      b.eyes.gaze = toward(b.head, eye);
      b.eyes.lid = std::max(.02f + .34f * ss(6.45f, 7.0f, t), blink(t, {.95f, 2.70f, 5.5f, 6.40f}));
      b.brow = mix(1.6f, .2f, ss(6.5f, 7.f, t));
      b.mouth = t < 3 ? .8f : .3f;
      b.pull = .35f * arrive(3.25f, 3.5f, t) + .35f * arrive(4.05f, 4.3f, t) + .35f * arrive(4.8f, 5.05f, t) - .95f * ss(6.45f, 7.0f, t);
      zoom = near ? 1 + .03f * (t - MEDIUM) : 1 + .075f * ss(-1, 6.6f, t);
    } else {
      b.head = Pose({0, 1.80f - .04f * ss(21, 22, t), -2.12f}, {.10f - .22f * ss(21.2f, 22.f, t), -.16f, .02f + .17f * ss(21.2f, 22.f, t)}, {1.12f, 1.12f, 1.12f});
      b.eyes.gaze = norm(mix(F3{.1f, .05f, 1}, F3{0, -.45f, 1}, ss(21, 21.5f, t)));
      b.eyes.lid = std::max(.40f + .16f * sinf(t * 5) * (t < 21.4f), ss(21.1f, 21.75f, t));
      b.brow = mix(.4f, -.2f, ss(21, 22, t));
      b.mouth = -1;
      zoom = 1 + .02f * (t - CUT_BED);
    }
  } else if (t < CUT_LAB || (t >= CUT_LIST && t < CUT_BED)) {
    // From the pillow: the page on the quilt, and whoever is still standing beyond it.
    bool list = t > 15;
    S.lampon = .72f, S.far = 4.6f, S.book = true;
    b.head.at = {0, -40, 0};
    b.fingers = false;
    S.bookpose = Pose({0, 1.665f, -.50f}, {PI, .26f, .0f}, {1.55f, 1.55f, 1.55f});
    cam = {{0.02f, 3.55f, -2.25f}, {0, 1.74f, .05f}, 2.5f};
    S.stand = {-1.8f, 0, -2.0f}, S.lamp = {-1.75f, 1.25f, -1.9f};
    for (int i = 0; i < 3; i++) S.words[i] = clamp01((t - WRITE[i][0]) / (WRITE[i][1] - WRITE[i][0])), S.slot[i] = ss(FOLD[i] + FOLDS[i] - .12f, FOLD[i] + FOLDS[i], t);
    if (!list) {
      Guest* who[3] = {&S.tooth, &S.bill, &S.cake};
      const F3 home[3] = {{-.74f, 1.20f, .72f}, {.72f, 1.18f, .66f}, {.0f, 1.42f, 1.02f}};
      for (int i = 0; i < 3; i++) {
        Guest& g = *who[i];
        float k = (t - FOLD[i]) / FOLDS[i], start = std::max(0.f, sinf(PI * clamp01(k / .3f))), flat = ss(.22f, .40f, k), go = ss(.42f, 1.f, k), worried = ss(FOLD[i] - .5f, FOLD[i] - .2f, t);
        g.on = k < 1;
        F3 to = pageat(.82f, .17f + .185f * i, .05f), at = mix(home[i], to, go) + F3{0, (i == 1 ? .12f : .28f) * start + .45f * sinf(PI * go), 0};
        float s = mix(1.02f, .17f, go), idle = sinf(t * 5 + i * 2);
        g.pose = Pose(at, {PI + (i == 0 ? -.2f : i == 1 ? .22f : 0) * (1 - go), -PI * .42f * go - .06f * worried, .05f * idle * (1 - flat) + .5f * sinf(PI * go) * (i == 1 ? -1 : 1)},
                      {s * (1 + .12f * flat * (1 - go) - .06f * start), s * (1 + .12f * start), s * mix(1, .07f, flat)});
        F3 watch = pageat(S.words[i] * .5f + .1f, .17f + .185f * i);
        g.eyes.gaze = toward(g.pose, k < 0 ? watch : cam.eye);
        g.eyes.lid = k < 0 ? blink(t, {7.7f + i * .4f, 9.0f + .2f * i}) : 0;
        b.dip[i] = home[i], b.deep[i] = .06f * (1 - ss(.15f, .4f, k));
      }
      S.tooth.c = 1, S.tooth.a = 0, S.tooth.b = .2f * sinf(t * 4);
      S.bill.b = std::max(0.f, sinf(t * 2 * PI * 2.6f)), S.bill.a = 0;
      S.cake.a = .25f * sinf(t * 6), S.cake.c = .3f * sinf(t * 6.3f), S.cake.b = .9f;
      // The writing hand: along each line, then down to the next.
      const float wide[3] = {.55f, .33f, .57f};
      F3 tip = pageat(.75f, .02f, .30f);
      for (int i = 0; i < 3; i++) {
        float k = S.words[i], v = .175f + .185f * i;
        F3 on = pageat(.06f + wide[i] * k, v + .022f * sinf(k * 62), .022f + .012f * std::max(0.f, sinf(k * 31)));
        F3 before = tip;
        tip = mix(before, on, ss(WRITE[i][0] - .22f, WRITE[i][0], t));
      }
      tip = mix(tip, pageat(.86f, .80f, .16f), ss(10.1f, 10.5f, t));
      S.hand = S.pencil = true;
      S.tip = tip;
      auto dir = [&](F3 v) { return F3{-v.x, v.y, -v.z}; };
      S.grip = tip + norm(dir({.62f, .72f, .30f})) * .34f;
      S.wrist = S.grip + dir({.30f, .02f, .24f});
      S.elbow = S.wrist + dir({.62f, .10f, .72f});
      S.clock = true;
      S.clockpose = Pose({-.86f, 1.30f, -.02f}, {PI - .35f, -.25f, .04f}, {.95f, .95f, .95f});
      S.minute = 2 + 5 * ss(7.5f, 10.4f, t);
      zoom = 1 + .02f * (t - CUT_PAGE);
    } else {
      cam = {{0.0f, 3.42f, -1.15f}, {0, 1.66f, -.43f}, 3.05f};
      S.words[0] = S.words[1] = S.words[2] = 1;
      S.row = arrive(18.95f, 19.7f, t), S.flap = arrive(19.75f, 20.45f, t);
      S.dozing = t > 20.5f;
      S.puff = .005f * sinf(t * 3.2f);
      zoom = 1 + .035f * (t - CUT_LIST);
      S.clock = false;
    }
  } else if (t < CUT_LIST) {
    // The lab: the same bed twice.
    lablens(t);
    S.lab = S.labthings = true, S.lampthere = false, S.beds = 2, S.side = 2.9f;
    S.minutes = 25 * clamp01((t - 11.9f) / 6.f);
    S.doors = ss(10.60f, 11.60f, t) + .02f * ring_(t - 11.60f, 2, 4);
    float left = ss(15.45f, 15.8f, t), right = ss(17.80f, 18.05f, t);
    S.doze[0] = ss(15.55f, 16.2f, t), S.doze[1] = ss(17.95f, 18.4f, t);
    for (int i = 0; i < 2; i++) {
      Bed& k = S.bed[i];
      k.at = {i ? 1.08f : -1.08f, 0, -.55f}, k.size = .76f, k.hair = i + 1, k.quilt = 1;
      k.breath = .035f * sinf(t * (i ? 2.4f : 1.6f)) * (i ? 1 : 1 + S.doze[0]);
      k.pull = 0;
    }
    Bed &a = S.bed[0], &c = S.bed[1];
    a.head = Pose({0, 1.80f + .015f * sinf(t * 1.6f), -2.12f}, {.05f + .10f * left, -.16f, .03f + .22f * left}, {1.12f, 1.12f, 1.12f});
    a.eyes.gaze = norm({.05f, .25f + .1f * sinf(t), 1});
    a.eyes.lid = std::max({.18f + .32f * ss(13.4f, 15.2f, t) + .14f * sinf(t * 4) * ss(14.2f, 14.8f, t) * (1 - left), blink(t, {12.4f, 13.5f, 14.6f}), left});
    a.mouth = -left;
    // Right: ceiling, neighbor, us, and gone in the middle of the look.
    float peek = ss(16.75f, 16.95f, t) - ss(17.40f, 17.52f, t), us = ss(17.40f, 17.55f, t), headpeek = ss(16.88f, 17.12f, t) - ss(17.48f, 17.66f, t);
    c.head = Pose({0, 1.80f, -2.12f}, {-.75f * headpeek, -.18f + .06f * us, -.24f * right + .03f * sinf(t)}, {1.12f, 1.12f, 1.12f});
    F3 ceiling{.25f * sinf(t * 1.3f), .85f, .8f}, side{-.9f, -.05f, .75f}, viewer{-.12f, .12f, 1};
    c.eyes.gaze = norm(mix(mix(ceiling, side, peek), viewer, us));
    c.eyes.lid = std::max({.02f + .30f * us, blink(t, {12.9f, 14.3f, 16.2f, 17.36f}), right});
    c.brow = 1.2f * (1 - us) + .1f, c.mouth = right > .5f ? -1 : .1f;
    zoom = 1 + .03f * ss(11.9f, 15.6f, t) + .03f * ss(16.4f, 18.7f, t);
  } else if (t < CUT_LAST) {
    // The worry under the quilt.
    float go = ss(22.2f, 23.08f, t), rise = arrive(23.0f, 23.40f, t), forth = arrive(23.54f, 23.84f, t), hold = arrive(23.78f, 24.16f, t), lit = ss(25.5f, 25.62f, t);
    b.head = Pose({0, 1.76f, -2.12f}, {-.12f, -.16f, .19f}, {1.12f, 1.12f, 1.12f});
    b.eyes.lid = 1, b.mouth = -1, b.brow = -.2f;
    b.bumpat = {.62f * cosf(go * 7.5f) * (1 - go * go), 1.24f, mix(-.55f, 1.22f, go)};
    b.bump = .42f * (1 - .5f * rise) + .05f * sinf(t * 16) * (go > 0 && go < 1);
    b.hood = rise;
    S.forth = clamp01(forth);
    S.lamp.y = 1.25f;
    S.worry = rise > .45f;
    float lean = .10f * sinf(t * 1.9f), shy = ss(24.3f, 24.6f, t) - ss(25.4f, 25.6f, t);
    S.worrypose = Pose({b.bumpat.x, mix(.72f, 1.17f, rise), b.bumpat.z + mix(-.02f, .27f, forth)}, {lean * .6f, .10f, lean * .5f + .10f * shy}, F3{1, 1, 1} * .86f);
    F3 to = t < 24.0f ? F3{.8f * sinf(t * 5), 2.2f, 5} : t < 25.55f ? F3{0, 2.6f, 5.4f} : F3{0, .9f, 1.75f};
    S.worryeyes.gaze = toward(S.worrypose, to);
    S.worryeyes.lid = std::max({1 - ss(23.38f, 23.50f, t), blink(t, {24.35f, 24.75f, 25.45f, 26.5f}), .10f});
    S.hands = hold > .02f ? 1.f : 0.f;
    float peekup = .03f * sinf(t * 2.3f);
    S.screenpose = Pose(S.worrypose.at + F3{0, mix(-.10f, -.02f, hold) + peekup, mix(.22f, .47f, ss(0, .7f, hold))}, {.10f * sinf(t * 1.5f), -.12f, .05f * sinf(t * 1.9f) + .05f}, F3{.80f, .74f, .8f} * mix(.30f, 1.f, hold));
    S.screen = lit;
    S.bow = ss(25.85f, 26.12f, t) - ss(26.42f, 26.65f, t);
    cam = {{.15f, 2.95f, 5.3f}, {0, 1.70f, .75f}, 3.7f};
    zoom = 1 + .07f * ss(22.3f, 27, t) + .14f * ss(25.35f, 26.3f, t), shakey = .035f * ss(25.35f, 26.3f, t);
  } else {
    // The page on the nightstand.
    S.standhalf = .74f, S.stand = {2.1f, 0, -2.3f}, S.lamp = {2.58f, 1.25f, -2.62f};
    S.book = true, S.bookpose = Pose({1.98f, 1.27f, -2.18f}, {.10f, 0, 0}, {1, 1, 1});
    S.words[0] = S.words[1] = S.words[2] = 1, S.row = 1, S.flap = 1, S.dozing = true, S.slot[0] = S.slot[1] = S.slot[2] = 1;
    S.puff = .008f * sinf((t - CUT_LAST) * 2.6f);
    float out = ss(27.55f, 27.75f, t);
    S.flame = (1 - out) * (1 + .12f * sinf(t * 23)), S.smoke = std::max(0.f, t - 27.6f);
    b.head = Pose({0, 1.76f, -2.12f}, {-.12f, -.16f, .19f}, {1.12f, 1.12f, 1.12f});
    b.eyes.lid = 1, b.mouth = -1;
    S.clock = true, S.clockpose = Pose({1.55f, 1.25f, -2.60f}, {.25f, 0, 0}, {.72f, .72f, .72f}), S.minute = 31;
    cam = {{1.95f, 2.75f, -1.42f}, {1.99f, 1.27f, -2.19f}, 3.75f};
    zoom = 1 + .13f * ss(26.2f, 30.6f, t);
  }
}

/// Set the stage for the moment `t`.
static void stage(float t) {
  pose(t);
  for (int i = 0; i < S.beds; i++) restrain(S.bed[i].head.turned((cam.eye - S.bed[i].at) * (1 / S.bed[i].size) - S.bed[i].head.at), .88f, S.bed[i].eyes);
  if (S.worry) restrain(S.worrypose.turned(cam.eye - S.worrypose.at), .55f, S.worryeyes);
}

// ---- color ---------------------------------------------------------------------------------------------------------------

static F3 hex(uint32_t c) {
  auto f = [](uint32_t v) { return powf((v & 255) / 255.f, 2.2f); };
  return {f(c >> 16), f(c >> 8), f(c)};
}
static const F3 INK = hex(0x1b2140), VIOLET = hex(0x6b5b8a), HONEY = hex(0xf6b24a), CREAM = hex(0xefe3cb), TOMATO = hex(0xe5402a);

struct Paint { F3 color, glow; float rough = 1, sheen = 0, bump = 0; bool felt = false; };

static float box2(float x, float y, float a, float b, float r) {
  x = fabsf(x) - a + r, y = fabsf(y) - b + r;
  return sqrtf(std::max(x, 0.f) * std::max(x, 0.f) + std::max(y, 0.f) * std::max(y, 0.f)) + std::min(std::max(x, y), 0.f) - r;
}
static float seg(float x, float y, float ax, float ay, float bx, float by) {
  float dx = bx - ax, dy = by - ay, h = clamp01(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy));
  return hypotf(x - ax - dx * h, y - ay - dy * h);
}

/// An eyeball: white with a warm edge, a dark iris, and a light that stays where the lamp is.
static Paint eyeball(F3 q, F3 c, const Look& look, F3 iris, float big) {
  if (q.x < 0) c.x = -c.x;
  F3 n = norm(q - c), g = norm(look.gaze + F3{q.x < 0 ? .05f : -.05f, 0, 0});
  float a = acosf(std::min(1.f, std::max(-1.f, dot(n, g))));
  Paint p;
  p.color = mix(hex(0xf7f1e6), hex(0xd9b7a6), ss(.9f, 1.5f, a));
  p.color = mix(iris * (.6f + 1.3f * ss(0, big, a)), p.color, ss(big - .05f, big + .05f, a));
  p.color = mix(hex(0x08070c), p.color, ss(big * .55f, big * .55f + .06f, a));
  F3 h = norm(g + F3{-.34f, .36f, 0});
  float s = acosf(std::min(1.f, dot(n, h)));
  p.glow = F3{1, .97f, .9f} * (.55f * (1 - ss(.13f, .20f, s)));
  p.rough = .15f;
  return p;
}

static F3 night(float x, float y, float cx, float cy) {
  F3 c = mix(hex(0x39407c), hex(0x141a40), ss(-.7f, .7f, y));
  float cellx = floorf(x * 9), celly = floorf(y * 9), r = hash(int(cellx) + 90, int(celly) + 70, 3);
  if (r > .72f) {
    float sx = (cellx + .2f + .6f * hash(int(cellx) + 9, int(celly), 1)) / 9, sy = (celly + .2f + .6f * hash(int(cellx), int(celly) + 9, 2)) / 9;
    c = c + F3{.9f, .9f, 1} * (1.2f * (.6f + .4f * sinf(S.time * 3 + r * 60)) * (1 - ss(.006f, .017f, hypotf(x - sx, y - sy))));
  }
  float d = hypotf(x - cx, y - cy), bite = hypotf(x - cx - .085f, y - cy - .045f);
  c = c + F3{.30f, .32f, .5f} * (.55f * expf(-d * 4.5f));
  float on = (1 - ss(.165f, .178f, d)) * ss(.150f, .164f, bite);
  return mix(c, F3{1.7f, 1.55f, 1.15f}, on);
}

/// The page: ruled paper, the red writing as far as it has got, the drawings where they are, and the paper blanket.
static Paint pagepaint(F3 q) {
  float u = q.x / .62f + .5f, v = q.z / .86f + .5f, k = .86f / .62f;
  Paint p;
  p.color = CREAM * (.93f + .07f * noise({u * 90, v * 120, 3}));
  auto rule = [&](float at, float strength) { return strength * (1 - ss(.0012f, .0026f, fabsf(at))); };
  float lines = v > .09f ? rule((v / .0617f - floorf(v / .0617f) - .5f) * .0617f, .45f) : 0;
  p.color = mix(p.color, hex(0x8f9cc4), lines);
  auto draw = [&](int id, float cx, float cy, float w, float reveal, float strength) {
    const Sprite& s = sprite[id];
    float h = w * s.h / s.w / k, a = (u - cx) / w + .5f, b = (v - cy) / h + .5f;
    if (a < 0 || b < 0 || a > 1 || b > 1 || a > reveal) return;
    p.color = mix(p.color, TOMATO * .72f, std::min(1.f, s.at(a, b) * (id >= TOOTHUP ? 2.4f : 1.5f)) * strength);
  };
  const float wide[3] = {.633f, .40f, .633f}, reach[3] = {.93f, .90f, .94f};
  float over = 1.02f - S.flap * .28f + .006f * sinf(q.x * 20);
  for (int i = 0; i < 3; i++) {
    if (S.words[i] > 0) draw(DENTIST + i, .05f + wide[i] * .5f, .17f + .185f * i, wide[i], S.words[i] >= 1 ? 1.f : S.words[i] * reach[i], 1);
    if (S.slot[i] > 0) {
      float r = S.row > 1 ? S.row : clamp01(S.row * 1.7f - (2 - i) * .35f), down = ss(0, .6f, r), over_ = ss(.35f, 1.f, r), x = mix(.82f, .20f + .30f * i, over_), y = mix(.17f + .185f * i, i == 2 ? .66f : .715f, down) - (i == 0 ? .13f * sinf(PI * std::min(1.f, over_)) : 0) - .012f * fabsf(sinf(r * 14)) * (1 - r), w = mix(.26f, .33f, r);
      draw(TOOTHUP + 2 * i + (S.dozing ? 1 : 0), x, y, w * (1 + .25f * (1 - S.slot[i])), 1, S.slot[i]);
    }
  }
  float cx = .80f, cy = .66f - .33f / k * .33f;
  if (S.flame > 0) {
    float x = (u - cx - .003f) * k / .9f, y = (cy - .018f - v) * k * 1.f, f = hypotf(x * 1.5f, y - .012f * S.flame) - .016f * S.flame * (1 - .5f * ss(0, .04f, y));
    p.glow = p.glow + HONEY * (1.6f * (1 - ss(-.002f, .003f, f)) + .35f * expf(-hypotf(x, y) * 26));
  }
  if (S.smoke > 0) {
    // One line of smoke that keeps curling up the page and thinning.
    float rise = (cy - .012f - v) * k, high = std::min(.60f, S.smoke * .33f);
    if (rise > 0 && rise < high) {
      float wind = .055f * ss(0, .16f, rise) * sinf(rise * 24 - S.smoke * 5) + .03f * sinf(rise * 9 - S.smoke * 2.2f) * ss(0, .3f, rise);
      float away = fabsf((u - cx) + wind), w = .0065f + .017f * rise;
      p.color = mix(p.color, hex(0x59507a), .82f * (1 - ss(w * .5f, w, away)) * (1 - ss(high * .55f, high, rise)) * (.75f + .25f * noise({u * 160, v * 160, 1})));
    }
  }
  if (S.flap > .02f) {
    p.color = p.color * (1 - .42f * ss(over - .035f, over, v) * (v < over));
    if (v > over) {
      p.color = mix(hex(0xb9b4d6), CREAM, .25f) * (.92f + .08f * noise({u * 90, v * 120, 5}));
      if (v < over + .042f) p.color = CREAM * 1.02f;
      else p.color = mix(p.color, hex(0x7f86b8), rule((v / .0617f - floorf(v / .0617f) - .5f) * .0617f, .5f));
      p.color = p.color * (1 - .30f * (1 - ss(0, .004f, fabsf(v - over - .042f))));
    }
  }
  p.bump = .10f;
  return p;
}

static Paint shade(int what, F3 p, F3 n) {
  int id = what % STUFFS, who = what / STUFFS;
  const Bed& b = S.bed[who & 1];
  Paint c;
  c.color = {.5f, .5f, .5f};
  auto felt = [&](F3 color, float sheen) { c.color = color, c.sheen = sheen, c.bump = .55f, c.felt = true; };
  F3 q = (p - b.at) * (1 / b.size);
  switch (id) {
    case WALL: {
      float wx = S.lab ? 0.f : -1.12f, wy = S.lab ? 4.75f : 3.52f;
      if (n.z > .7f && fabsf(p.x - wx) < .53f && fabsf(p.y - wy) < .73f) { c.color = {}, c.glow = night(p.x - wx, p.y - wy, .20f, .30f) * .85f, c.rough = 2; break; }
      if (S.lab) {
        float gx = p.x * 1.6f, gy = p.y * 1.6f;
        gx = fabsf(gx - roundf(gx)), gy = fabsf(gy - roundf(gy));
        c.color = mix(hex(0x6f8698), hex(0x8b9fac), noise(p * 1.3f)) * (.62f + .38f * ss(0, .03f, std::min(gx, gy)));
        if (p.y < 1.5f) c.color = c.color * .75f;
      } else {
        float s = (fabsf(n.z) > .5f ? p.x : p.z) / .42f, f = s - floorf(s) - .5f, row = p.y / .42f + (int(floorf(s)) & 1) * .5f, r = row - floorf(row) - .5f;
        c.color = mix(hex(0x5f5574), hex(0x51486a), ss(.42f, .46f, fabsf(f)));
        float leaf = std::min(hypotf(f * 1.1f, r + .05f) - .055f, std::min(hypotf((f - .09f) * 1.4f, (r - .10f)) - .055f, hypotf((f + .09f) * 1.4f, (r - .10f)) - .055f));
        c.color = mix(hex(0x85789c), c.color, ss(-.01f, .012f, leaf));
        c.color = c.color * (.85f + .3f * noise(p * 1.7f));
        c.bump = .25f;
      }
      break;
    }
    case FLOOR: {
      float board = p.x / .38f, f = board - floorf(board);
      c.color = mix(hex(0x5a3c3e), hex(0x7a5148), noise({p.x * 14, floorf(board) * 7, p.z * 1.1f})) * (.45f + .55f * ss(0, .04f, std::min(f, 1 - f)));
      if (S.lab) c.color = c.color * F3{.7f, 1.f, 1.3f};
      c.rough = .6f;
      break;
    }
    case WOOD: {
      float g = noise({p.x * 5 + 2 * noise(p * 3), p.y * 26, p.z * 26});
      c.color = mix(hex(0x3a4262), hex(0x505a80), g);
      if (noise(p * 9.f + F3{4, 0, 0}) > .85f) c.color = hex(0x8a6a50);  // Paint worn down to the wood.
      if (S.lab) c.color = mix(c.color, hex(0x8a6a50) * (.7f + .5f * g), .6f);
      c.rough = .45f, c.bump = .12f;
      break;
    }
    case PILLOW: case SHEET: {
      felt(mix(CREAM, hex(0xb7b0d8), .30f), .10f);
      float s = q.x / .16f; s = fabsf(s - floorf(s) - .5f);
      if (id == PILLOW) c.color = mix(c.color, hex(0x7c77b4), .55f * ss(.36f, .40f, s));
      c.bump = .22f, c.felt = false;
      if (b.hood > 0 && id == SHEET && q.z > -1.2f) c.color = c.color * F3{.17f, .14f, .26f};  // The mattress in the dark under the lifted hem.
      break;
    }
    case QUILT: {
      // The cloth as it lay before it hung: over an edge of the bed it goes on by as much as it has dropped.
      float ax = fabsf(q.x), a = std::min(ax, 1.31f), d = std::min(q.z, 1.81f);
      float foot = ss(-.10f, .10f, (q.z - 1.80f) - (ax - 1.30f)), top = quilttop(b, all(std::min(ax, 1.25f) * (q.x < 0 ? -1.f : 1.f)), all(std::min(q.z, 1.70f)))[0], drop = std::max(0.f, top - q.y);
      d += drop * foot * ss(1.52f, 1.74f, q.z), a += drop * (1 - foot) * ss(1.02f, 1.24f, ax);
      if (q.x < 0) a = -a;
      a = a / .44f + .5f, d = d / .44f + .5f;
      int i = int(floorf(a)), j = int(floorf(d));
      float u = a - i - .5f, v = d - j - .5f, r = hash(i + 50, j + 50, 11);
      static const uint32_t bedroom[6] = {0x3c4680, 0x6b5b8a, 0x8d77a6, 0x2f5b70, 0xc9a45c, 0x4d3f74}, lab[6] = {0x8397b4, 0x9fb0c0, 0x7b86ac, 0x93a4c0, 0xc4c8c4, 0x8a8cb0};
      F3 base = hex((b.quilt > 0 ? lab : bedroom)[int(r * 5.99f)]);
      float edge = .5f - std::max(fabsf(u), fabsf(v)), pattern = hash(i + 9, j + 2, 5);
      if (pattern < .3f) base = mix(base, base * 1.6f, ss(.10f, .13f, hypotf(u - roundf(u * 3) / 3, v - roundf(v * 3) / 3)) < .5f);
      else if (pattern < .55f) base = mix(base, base * .70f, ss(.18f, .22f, fabsf((u + v) * 3 - floorf((u + v) * 3) - .5f)));
      felt(base * (.80f + .4f * noise(q * 6.f)), .20f);
      c.color = c.color * (.42f + .58f * ss(0, .07f, edge));
      float along = fabsf(u) > fabsf(v) ? v : u, dash = along * 9;
      if (edge > .085f && edge < .125f && dash - floorf(dash) > .4f) c.color = CREAM * .8f;
      break;
    }
    case LINING: felt(hex(0x100e24), .03f); break;
    case HEM: felt(mix(hex(0x8d7fc0), hex(0xa99ad2), noise(q * 8.f)), .22f); c.bump = .3f, c.felt = false; break;
    case SKIN: {
      F3 tone = who == 0 ? (S.lab ? hex(0xb97a58) : hex(0xdb9a78)) : hex(0xeab595);
      felt(tone, .12f);
      c.bump = .16f, c.felt = false;
      if (id == SKIN && (b.head.at.y > 0)) {
        F3 h = b.head.in(q);
        if (len(h) < .62f && h.z > 0) {
          F3 m{fabsf(h.x), h.y, h.z};
          c.color = mix(c.color, tone * F3{1.12f, .62f, .55f}, .62f * expf(-(powf(m.x - .22f, 2) + powf(m.y + .12f, 2)) * 90) + .5f * expf(-(m.x * m.x + powf(m.y + .075f, 2)) * 300));
          // Tired rings under the eyes.
          float under = hypotf((m.x - .155f) * .95f, m.y - .045f);
          c.color = mix(c.color, tone * F3{.62f, .44f, .62f}, .50f * (1 - ss(.012f, .035f, fabsf(under - .148f))) * (m.y < .0f));
          float lash = hypotf(m.x - .155f, m.y - .045f);
          if (b.eyes.lid > .85f && lash < .135f) c.color = mix(c.color, hex(0x2c1a24), 1 - ss(.008f, .016f, fabsf(h.y - .045f + .055f - .9f * (m.x - .155f) * (m.x - .155f) * 2.f)));
          float curve = b.mouth < 0 ? 1.6f : b.mouth > .5f ? 0.f : -.7f, wide = b.mouth > .5f ? .035f : .085f, tall = b.mouth > .5f ? .040f : .010f;
          float my = h.y + .245f - curve * h.x * h.x;
          float d = b.mouth > .5f ? (hypotf(h.x / wide, my / tall) - 1) * .035f : std::max(fabsf(my) - tall, fabsf(h.x) - wide);
          c.color = mix(hex(0x4a1822), c.color, ss(-.002f, .008f, d));
        }
      }
      break;
    }
    case HAIR: {
      static const uint32_t dye[3] = {0x3a2430, 0x54301f, 0xa8572a};
      int k = S.lab ? b.hair : 0;
      float strand = noise({p.x * 40, p.y * 16, p.z * 40});
      felt(hex(dye[k]) * (.65f + .9f * strand), .22f);
      c.bump = .8f;
      break;
    }
    case BROW: { static const uint32_t dye[3] = {0x2c1a24, 0x40241a, 0x8a4522}; felt(hex(dye[S.lab ? b.hair : 0]), .1f); break; }
    case EYE: return eyeball(b.head.in(q), {.155f, .045f, .285f}, b.eyes, hex(0x5a3a20), .62f);
    case EYETOOTH: return eyeball(S.tooth.pose.in(p), {.155f, .875f, .240f}, S.tooth.eyes, hex(0x20324a), .60f);
    case EYEBILL: return eyeball(S.bill.pose.in(p), {.135f, 1.12f, .035f}, S.bill.eyes, hex(0x20222e), .46f);
    case EYECAKE: return eyeball(S.cake.pose.in(p), {.13f, .36f, .355f}, S.cake.eyes, hex(0x3a2430), .62f);
    case TOOTH: {
      F3 h = S.tooth.pose.in(p);
      felt(mix(hex(0xe2d3b4), hex(0xfaf4e8), ss(.15f, .8f, h.y)), .16f);
      c.bump = .20f;
      if (h.z > .12f && fabsf(h.x) < .34f && h.y > .45f && h.y < .82f && S.tooth.c > 0) {
        // The grin: a wide bowl with a row of teeth of its own.
        float lid = .725f + .55f * h.x * h.x, low = .555f + 1.55f * h.x * h.x, d = std::max(h.y - lid, low - h.y);
        if (d < .012f) {
          float t = h.x / .078f; t = fabsf(t - floorf(t) - .5f);
          F3 in = h.y > lid - .062f - .01f * cosf(h.x * 80) ? mix(CREAM * 1.05f, hex(0x6a4a50), ss(.44f, .48f, t)) : h.y < low + .05f - .3f * h.x * h.x ? hex(0xb05a62) : hex(0x3c1524);
          c.color = mix(in, hex(0x3c1524), ss(-.012f, -.004f, d));
          c.color = mix(c.color, hex(0xe2d3b4), ss(.004f, .012f, d));
          c.bump = .05f;
        }
      }
      F3 m{fabsf(h.x), h.y, h.z};
      if (h.z > .1f) c.color = mix(c.color, hex(0xe8a58f), .55f * expf(-(powf(m.x - .30f, 2) + powf(m.y - .74f, 2)) * 260));
      break;
    }
    case GLASS: {
      F3 r = n; c.color = mix(hex(0x9db1d8), hex(0xf2f4fa), .5f + .5f * sinf(r.x * 9 + r.y * 7 + 1)), c.rough = .08f;
      F3 h = S.tooth.pose.in(p); if (hypotf(h.x, h.y - 1.16f) < .03f) c.color = hex(0x14182c);
      if (hypotf(h.x, h.y - 1.16f) > .128f) c.color = hex(0x5c6890);
      break;
    }
    case STRAP: felt(hex(0x2c3a6c), .1f); break;
    case PAPER: case TONGUE: {
      F3 h = S.bill.pose.in(p);
      float f = h.y * 2.6f + .1f, fold = fabsf(f - floorf(f + .5f));
      c.color = mix(CREAM, hex(0xf6f0e2), noise(h * 30.f)) * (.80f + .20f * ss(0, .05f, fold)) * (int(floorf(f)) & 1 ? .90f : 1.f);
      c.rough = .9f, c.bump = .08f;
      float ink = 0;
      if (id == PAPER && h.z > -.02f) {
        ink = sprite[RENTHEAD].at((h.x + .27f) / .54f, (1.475f - h.y) / .22f);
        for (int i = 0; i < 3; i++) if (fabsf(h.y - .66f + i * .09f) < .011f && ((h.x > -.30f && h.x < .02f - .05f * i) || (h.x > .14f && h.x < .30f))) ink = .8f;
        float m = fabsf(h.y - .865f + .8f * h.x * h.x);
        if (m < .026f && fabsf(h.x) < .20f) ink = 1;
      } else if (id == TONGUE) {
        float along = (h.z + 1.2f - h.y) / .085f, k = along - floorf(along);
        if (k < .26f && h.x > -.155f && h.x < -.02f + .06f * hash(int(floorf(along)) + 30, 2, 2)) ink = .8f;
        if (k < .26f && h.x > .07f && h.x < .155f) ink = .8f;
      }
      c.color = mix(c.color, INK * 1.3f, ink);
      break;
    }
    case INKLIMB: felt(hex(0x232a52), .16f); break;
    case TIN: {
      F3 h = S.cake.pose.in(p);
      c.color = mix(hex(0x5f8398), hex(0x86a8b4), noise(h * 5.f)), c.rough = .25f, c.bump = .05f;
      float my = h.y - .235f - .9f * h.x * h.x;
      if (h.z > 0 && fabsf(my) < .012f && fabsf(h.x) < .055f) c.color = hex(0x1c1c30);
      break;
    }
    case BATTER: c.color = mix(hex(0xe9bf6a), hex(0xf6dc9c), noise(p * 7.f)), c.rough = .22f, c.sheen = .1f; break;
    case CANDLE: { F3 h = S.cake.pose.in(p); float s = h.y * 11 + h.x * 9; c.color = s - floorf(s) > .5f ? hex(0xf3ead8) : hex(0x9a83b4); c.rough = .5f; break; }
    case WICK: c.color = hex(0x17131c); break;
    case LAMPFOOT: c.color = mix(hex(0x2f5b70), hex(0x4a7e8c), noise(p * 6.f)), c.rough = .2f; break;
    case SHADE: {
      float pleat = atan2f(p.x - S.lamp.x, p.z - S.lamp.z) * 14, k = ss(1.02f, .52f, p.y - S.lamp.y);
      c.color = hex(0xe8c98e) * (.85f + .15f * sinf(pleat)), c.rough = .9f;
      c.glow = F3{1.9f, .98f, .32f} * (S.lampon * (.60f + .60f * k) * (.9f + .1f * sinf(pleat)));
      break;
    }
    case PAGE: { F3 h = S.bookpose.in(p); if (h.y > .004f) return pagepaint(h); c.color = CREAM * .8f; break; }
    case COVER: felt(hex(0x2c3a6c), .1f); break;
    case PENCIL: {
      F3 axis = norm(S.grip - S.tip); float l = dot(p - S.tip, axis);
      c.color = l < .035f ? TOMATO * .8f : l < .11f ? hex(0xe3b98a) : l > .86f ? hex(0xe8a0a0) : l > .80f ? hex(0xc9a45c) : TOMATO * 1.15f;
      c.rough = .25f;
      break;
    }
    case SLEEVE: { F3 fore = norm(S.wrist - S.elbow); float s = dot(p - S.elbow, fore) / .085f; felt(s - floorf(s) > .5f ? hex(0x7f8cc4) : hex(0xcfd0ea), .15f); break; }
    case CLOCKFACE: {
      F3 h = S.clockpose.in(p); float x = h.x, y = h.y - .25f, r = hypotf(x, y), a = atan2f(x, y);
      c.color = CREAM;
      float tick = a / (2 * PI) * 12; tick = fabsf(tick - roundf(tick)) * r * .52f;
      if (r > .135f && r < .160f && tick < .005f) c.color = INK;
      float m = S.minute / 60 * 2 * PI, o = (11.f + S.minute / 60) / 12 * 2 * PI;
      if (seg(x, y, 0, 0, .080f * sinf(o), .080f * cosf(o)) < .011f || seg(x, y, 0, 0, .135f * sinf(m), .135f * cosf(m)) < .008f) c.color = INK * .6f;
      c.rough = .3f;
      break;
    }
    case BRASS: c.color = S.lab ? hex(0x9fb2bd) : hex(0xc9983f), c.rough = .18f; break;
    case FRAME: c.color = S.lab ? hex(0xb9cad0) : hex(0xb9acd0) * (.9f + .2f * noise(p * 8.f)), c.rough = .5f; break;
    case CURTAIN: felt(hex(0x7d6aa6), .25f); break;
    case PICTURE: {
      float x = p.x - .98f, y = p.y - 3.55f;
      c.color = mix(hex(0x3f4f88), hex(0xc9a45c), ss(.15f, -.2f, y));
      if (y < -.12f + .05f * sinf(x * 14)) c.color = hex(0x2f5b70);
      if (hypotf(x - .1f, y - .10f) < .055f) c.color = CREAM;
      break;
    }
    case FLAT: {
      float s = p.x / .42f, f = s - floorf(s) - .5f, row = p.y / .42f + (int(floorf(s)) & 1) * .5f, r = row - floorf(row) - .5f;
      c.color = fabsf(n.z) > .3f || S.doors < .5f ? mix(hex(0x6d5a90), hex(0x5f4e82), ss(.42f, .46f, fabsf(f))) : hex(0x8a6a50);
      if (hypotf(f * 1.1f, r) < .06f && S.doors < .25f) c.color = hex(0x9a83b4);
      c.color = c.color * .7f;
      break;
    }
    case WORRY: felt(mix(hex(0x77689e), hex(0xa190c0), noise(p * 9.f)) * mix(.05f, 1, S.forth), .35f * S.forth); c.bump = .9f; break;
    case WORRYEYE: {
      F3 h = S.worrypose.in(p);
      c = eyeball(h, {.135f, .36f, .235f}, S.worryeyes, hex(0x3a2430), .58f);
      c.glow = c.glow + c.color * F3{1.15f, .82f, .36f} * .95f;
      break;
    }
    case SCREEN: {
      F3 h = S.screenpose.in(p);
      c.color = CREAM * (.93f + .07f * noise(h * 90.f));
      if (S.screen > 0 && h.z > 0) {
        // The page becomes a small screen, and the worry's shadow bows on it.
        float x = h.x / .30f, y = h.y / .40f, vig = 1 - .35f * (x * x + y * y);
        F3 light = mix(F3{1.5f, 1.05f, .45f}, F3{1.7f, 1.45f, .95f}, clamp01(.5f + y * .5f)) * vig;
        // It is this creature's own shape: an egg on two feet, with the same two feelers.
        float a = S.bow * .55f, sx = (x * .30f + .075f * S.bow) * .80f, sy = (y + .66f) * .40f * .80f, hipx = sx, hipy = sy - .035f;
        float rx = hipx * cosf(a) - hipy * sinf(a), ry = hipx * sinf(a) + hipy * cosf(a);
        float d = (hypotf(rx / .108f, (ry - .108f) / .120f) - 1) * .108f, late = .10f * S.bow;
        for (int i = -1; i <= 1; i += 2) {
          float mx = i * .051f + late * .3f, tx = i * .075f + late * .5f;
          d = std::min({d, seg(rx, ry, i * .039f, .205f, mx, .258f) - .013f, seg(rx, ry, mx, .258f, tx, .288f) - .009f, hypotf(rx - tx, ry - .288f) - .015f});
          d = std::min({d, seg(sx, sy, i * .040f, .05f, i * .046f, .006f) - .020f, seg(rx, ry, i * .09f, .10f, i * .128f, i > 0 ? .075f + .02f * S.bow : .075f + .07f * S.bow) - .020f});
        }
        float floorline = ss(-.012f, -.020f, sy);
        light = light * (1 - .45f * floorline);
        c.glow = mix(hex(0x2a1a3c), light, ss(-.003f, .005f, d)) * S.screen;
        c.color = c.color * (1 - S.screen);
      }
      break;
    }
    case LABCLOCK: {
      float x = p.x, y = p.y - 3.33f, r = hypotf(x, y), a = atan2f(x, y); if (a < 0) a += 2 * PI;
      c.color = mix(CREAM, hex(0xdfe6ea), .5f);
      float m = S.minutes / 60 * 2 * PI, mark = 16.f / 60 * 2 * PI;
      if (r < .43f && a < m) c.color = a < mark ? hex(0x6f7fc0) : HONEY;
      float t5 = a / (2 * PI) * 12, t1 = a / (2 * PI) * 60;
      if ((r > .43f && r < .52f && fabsf(t5 - roundf(t5)) * r * .52f < .016f) || (r > .48f && r < .52f && fabsf(t1 - roundf(t1)) * r * .105f < .005f)) c.color = INK;
      if (seg(x, y, 0, 0, .45f * sinf(m), .45f * cosf(m)) < .018f || r < .04f) c.color = INK * .7f;
      c.glow = c.color * .16f, c.rough = .3f;
      break;
    }
    case CHART: {
      float x = p.x - (who ? 1.08f : -1.08f), y = (p.y - .60f) / .97f;
      c.color = CREAM;
      c.color = mix(c.color, INK * .8f, sprite[LISTLEFT + who].at((x + .50f) / 1.f, (.56f - y) / 1.18f));
      c.glow = c.color * .06f;
      break;
    }
    case MONITOR: {
      float x = p.x - (who ? 1.10f : -1.10f), y = p.y - 2.72f;
      c.color = hex(0xc4d2d6), c.rough = .4f;
      if (n.z > .7f && fabsf(x) < .33f && fabsf(y) < .18f) {
        float calm = S.doze[who], u = x * 1.f + S.time * .35f;
        float wave = mix(.045f * sinf(u * 62) * sinf(u * 17) + .035f * sinf(u * 101), .085f * sinf(u * 17), calm);
        c.color = hex(0x101b2c), c.rough = .2f;
        c.glow = mix(F3{1.1f, .75f, .25f}, F3{.35f, .75f, 1.1f}, calm) * (1.1f * (1 - ss(.006f, .016f, fabsf(y - wave))) + .06f);
      }
      break;
    }
    case WIRE: c.color = who ? hex(0xf4f0fa) : hex(0xd8d4e6), c.rough = .4f; break;
    default: break;
  }
  return c;
}

// ---- light ---------------------------------------------------------------------------------------------------------------

struct Lane { P3 o, d; };
struct Hit { F3 color[N]; float depth[N]; int what[N]; F3 normal[N]; bool felt[N]; };
static F3 fwd, rightward, upward;

static void aim() {
  fwd = norm(cam.look - cam.eye);
  rightward = norm(cross(fwd, {0, 1, 0}));
  upward = cross(rightward, fwd);
}

static V shadow(P3 p, P3 d, V reach, float softness, I need) {
  V t = all(.05f), light = all(1.f);
  for (int i = 0; i < 60; i++) {
    I on = need & (t < reach) & (light > .02f);
    if (!any(on)) break;
    V h = field<false, true>(p + d * t).d;
    light = on ? vmin(light, softness * h / t) : light;
    t = on ? t + vmin(vmax(h * .55f, .028f), .55f) : t;  // Half steps: whole ones leave contour lines in grazing light.
  }
  return sm(light);
}

/// Follow sixteen rays, whose places on the picture are `x` from -1 to 1 and `y` in the same unit, upward.
static void trace(const float* x, const float* y, Hit& out) {
  V vx = _mm512_loadu_ps(x), vy = _mm512_loadu_ps(y);
  P3 d{fwd.x * cam.lens + rightward.x * vx + upward.x * vy, fwd.y * cam.lens + rightward.y * vx + upward.y * vy, fwd.z * cam.lens + rightward.z * vx + upward.z * vy};
  d = d * (1.f / len(d));
  P3 o{all(cam.eye.x), all(cam.eye.y), all(cam.eye.z)};
  V t = all(.35f); I live = t > 0.f;
  for (int i = 0; i < 100; i++) {
    V h = field<false, false>(o + d * t).d;
    live = live & (h > .0007f * t) & (t < 16.f);
    if (!any(live)) break;
    t = live ? t + h : t;
  }
  P3 p = o + d * t;
  I who = field<true, false>(p).who;
  const float e = .0022f;
  auto tap = [&](float a, float b, float c) { return field<false, false>(P3{p.x + a * e, p.y + b * e, p.z + c * e}).d; };
  V n1 = tap(1, -1, -1), n2 = tap(-1, -1, 1), n3 = tap(-1, 1, -1), n4 = tap(1, 1, 1);
  P3 n{n1 - n2 - n3 + n4, n3 + n4 - n1 - n2, n2 + n4 - n1 - n3};
  n = n * (1.f / vmax(len(n), 1e-6f));
  V dark = all(0.f);
  float weight = 1.f;
  for (int i = 1; i <= 4; i++) {
    float s = .035f * i * i * .7f + .02f;
    dark = dark + (s - vmin(field<false, true>(p + n * all(s)).d, all(s))) * (weight / s);
    weight *= .72f;
  }
  V open = sat(1.f - .36f * dark);
  P3 from = p + n * all(.012f);
  static const F3 moonway = norm({-.62f, .80f, .62f});
  P3 md{all(moonway.x), all(moonway.y), all(moonway.z)};
  V moonlit = shadow(from, md, all(4.5f), 9.f, dot(n, md) > 0.f);
  F3 bulb = S.lamp + F3{0, .78f, 0};
  P3 ld{bulb.x - from.x, bulb.y - from.y, bulb.z - from.z};
  V away = len(ld);
  ld = ld * (1.f / away);
  V lamplit = S.lampon > .01f ? shadow(from, ld, away - .1f, 7.f, dot(n, ld) > -.1f) : all(0.f);
  for (int i = 0; i < N; i++) {
    F3 q{p.x[i], p.y[i], p.z[i]}, m{n.x[i], n.y[i], n.z[i]}, view{-d.x[i], -d.y[i], -d.z[i]};
    int what = who[i];
    Paint c = shade(what, q, m);
    out.depth[i] = t[i], out.what[i] = what, out.normal[i] = m, out.felt[i] = c.felt;
    if (c.rough > 1.5f) { out.color[i] = c.glow; continue; }
    if (c.bump > 0) {
      // The nap of the felt: two sizes of noise that lean the surface and mottle its color.
      F3 a = q * 62.f, b = q * 150.f;
      F3 w{noise(a) + .7f * noise(b) - .85f, noise(a + F3{31, 7, 3}) + .7f * noise(b + F3{5, 1, 9}) - .85f, noise(a + F3{3, 17, 41}) - .5f};
      m = norm(m + w * (c.bump * .62f));
      c.color = c.color * (1 + w.x * c.bump * .55f);
    }
    float open_i = open[i], nv = std::max(0.f, dot(m, view)), edge = powf(1 - nv, 3);
    float ml = std::max(0.f, dot(m, moonway) * .85f + .15f) * moonlit[i];
    // The moon comes through a paned window that is out of the picture.
    F3 pane = q + moonway * ((3.2f - q.y) / moonway.y);
    float px = (pane.x + 1.95f) / .82f, pz = (pane.z - 1.55f) / 1.35f, gx = fabsf(px - roundf(px)), gz = fabsf(pz - roundf(pz));
    float window = (1 - ss(.92f, 1.08f, fabsf(px))) * (1 - ss(.92f, 1.08f, fabsf(pz))) * ss(.03f, .10f, gx) * ss(.02f, .07f, gz);
    F3 moon = F3{.50f, .63f, 1.08f} * (S.moon * ml * (.55f + 1.75f * window));
    F3 bounce = mix(F3{.080f, .068f, .140f}, F3{.165f, .175f, .33f}, m.y * .5f + .5f) * (1.15f * open_i);
    float front = std::max(0.f, dot(m, view)) * open_i;
    bounce = bounce + F3{.17f, .16f, .26f} * (.75f * front);
    F3 light = moon + bounce;
    if (S.lab) {
      F3 lab = F3{.50f, .66f, .82f} * (.95f * open_i * (.45f + .55f * std::max(0.f, m.y * .5f + m.z * .6f))) + F3{.55f, .70f, .95f} * (.5f * ml);
      light = light * .5f + lab;
      float share = ss(-.10f, .10f, q.x), shut = mix(S.doze[0], S.doze[1], share);
      if (what % STUFFS != LABCLOCK) light = light * mix(1.f, .40f, shut);
      else light = light * mix(1.f, .8f, S.doze[1]);
    }
    F3 l{ld.x[i], ld.y[i], ld.z[i]};
    float wrap = std::max(0.f, dot(m, l) * .82f + .18f), fall = 1 / (.55f + away[i] * away[i] * .30f);
    F3 honey{2.05f, 1.16f, .43f};
    light = light * mix(F3{1, 1, 1}, F3{.8f, .62f, .55f}, S.lampon) + honey * (S.lampon * wrap * lamplit[i] * fall * 1.35f)
            + F3{.46f, .27f, .17f} * (S.lampon * open_i * (.40f + .60f * front) * (.35f + 1.2f * fall));
    if (S.screen > 0) {
      F3 s = S.screenpose.at + F3{0, 0, .1f} - q; float r = len(s); s = s * (1 / r);
      light = light + F3{1.5f, 1.05f, .5f} * (S.screen * .35f * (.3f + .7f * std::max(0.f, dot(m, s))) / (.12f + r * r * 1.5f));
    }
    F3 rgb = c.color * light;
    // Where skin turns from light to dark it goes red.
    if (what % STUFFS == SKIN) rgb = rgb + F3{.16f, .025f, .02f} * (.5f * edge + .35f * (1 - fabsf(2 * clamp01(dot(m, l)) - 1)) * S.lampon * lamplit[i]);
    rgb = rgb + (light * .6f + F3{.10f, .11f, .22f}) * (c.sheen * edge) + c.color * light * (c.sheen * edge * 2);
    float gloss = (1 - c.rough);
    if (gloss > .1f) {
      F3 h1 = norm(moonway + view), h2 = norm(l + view);
      float power = 12 + 110 * gloss * gloss;
      rgb = rgb + F3{.5f, .6f, 1.f} * (gloss * moonlit[i] * (S.lab ? .5f : 1.f) * powf(std::max(0.f, dot(m, h1)), power) * .9f)
                + honey * (gloss * lamplit[i] * S.lampon * fall * powf(std::max(0.f, dot(m, h2)), power) * 1.3f) + light * (gloss * edge * .35f);
    }
    rgb = rgb + c.glow;
    // Air between us and the far wall.
    float air = 1 - expf(-std::max(0.f, t[i] - 5) * .035f);
    rgb = mix(rgb, S.lab ? F3{.07f, .11f, .18f} : mix(F3{.055f, .055f, .15f}, F3{.22f, .11f, .07f}, S.lampon), air);
    if (S.lampon > 0) {
      // The glow the lamp hangs in.
      F3 e2 = bulb - cam.eye; float along = std::min(t[i], std::max(0.f, -dot(e2, view))); F3 near = cam.eye - view * along - bulb;
      rgb = rgb + F3{.95f, .48f, .15f} * (S.lampon * .055f / (.10f + dot(near, near)));
    }
    out.color[i] = rgb;
  }
}

// ---- picture -------------------------------------------------------------------------------------------------------------

struct Frame { int w, h; std::vector<F3> px; std::vector<float> z; };

/// The small bloom picture `b` read smoothly at a point of its own.
static F3 bloomat(const std::vector<F3>& b, int w, int h, float x, float y) {
  x = std::min(w - 1.01f, std::max(0.f, x)), y = std::min(h - 1.01f, std::max(0.f, y));
  int i = int(x), j = int(y);
  return mix(mix(b[j * w + i], b[j * w + i + 1], x - i), mix(b[(j + 1) * w + i], b[(j + 1) * w + i + 1], x - i), y - j);
}

/// One pose of the stage at `w` pixels across, in linear light, with its fibers and its bloom.
static Frame expose(int w) {
  int h = w * 16 / 9;
  h -= h % 4;
  Frame f{w, h, std::vector<F3>(size_t(w) * h), std::vector<float>(size_t(w) * h)};
  std::vector<int> what(f.px.size()); std::vector<F3> nor(f.px.size()); std::vector<uint8_t> felt(f.px.size());
  aim();
  auto spot = [&](float x, float y, float& u, float& v) { u = (x + .5f - w * .5f) / (w * .5f), v = -(y + .5f - h * .5f) / (w * .5f); };
#pragma omp parallel for schedule(dynamic, 2)
  for (int by = 0; by < h / 4; by++)
    for (int bx = 0; bx < w / 4; bx++) {
      float x[N], y[N]; Hit hit;
      for (int k = 0; k < N; k++) spot(bx * 4 + k % 4, by * 4 + k / 4, x[k], y[k]);
      trace(x, y, hit);
      for (int k = 0; k < N; k++) {
        size_t at = size_t(by * 4 + k / 4) * w + bx * 4 + k % 4;
        f.px[at] = hit.color[k], f.z[at] = hit.depth[k], what[at] = hit.what[k], nor[at] = hit.normal[k], felt[at] = hit.felt[k];
      }
    }
  std::vector<int> edge;
  for (int y = 1; y < h - 1; y++)
    for (int x = 1; x < w - 1; x++) {
      int at = y * w + x; bool rough = false;
      for (int o : {-1, 1, -w, w}) rough |= what[at + o] != what[at] || fabsf(f.z[at + o] - f.z[at]) > .025f * f.z[at] || dot(nor[at + o], nor[at]) < .55f;
      if (!rough) { F3 a = f.px[at + 1] - f.px[at], b = f.px[at + w] - f.px[at]; float s = .02f + f.px[at].y; rough = std::max(fabsf(a.y), fabsf(b.y)) > .55f * s && f.px[at].y > .08f; }
      if (rough) edge.push_back(at);
    }
  std::vector<F3> fine(edge.size());
#pragma omp parallel for schedule(dynamic, 16)
  for (size_t g = 0; g < edge.size(); g += 4) {
    static const float jx[4] = {-.375f, .125f, -.125f, .375f}, jy[4] = {-.125f, -.375f, .375f, .125f};
    float x[N], y[N]; Hit hit;
    for (int k = 0; k < N; k++) { int at = edge[std::min(edge.size() - 1, g + k / 4)]; spot(at % w + jx[k % 4], at / w + jy[k % 4], x[k], y[k]); }
    trace(x, y, hit);
    for (int e = 0; e < 4 && g + e < edge.size(); e++) {
      F3 c{};
      for (int k = 0; k < 4; k++) { F3 a = hit.color[e * 4 + k]; c = c + a * (1 / (1 + a.y)); }
      c = c * .25f;
      fine[g + e] = c * (1 / std::max(.02f, 1 - c.y));
    }
  }
  for (size_t i = 0; i < edge.size(); i++) f.px[edge[i]] = fine[i];
  // Loose fibers: short curved hairs that start on the felt near its outline and reach over it.
  std::vector<F3> base = f.px;
  float unit = w / 720.f;
  for (int y = 2; y < h - 2; y++)
    for (int x = 2; x < w - 2; x++) {
      int at = y * w + x;
      if (!felt[at]) continue;
      F3 v = norm(fwd * -1.f);
      float facing = dot(nor[at], v), r = hash(x, y, 77);
      if (facing > .42f || r > .17f / unit) continue;
      float nx = dot(nor[at], rightward), ny = -dot(nor[at], upward), a = atan2f(ny, nx) + (hash(x, y, 5) - .5f) * 2.4f, bend = (hash(x, y, 9) - .5f) * .30f;
      float length = (what[at] % STUFFS == TOOTH ? .5f : 1.f) * (3.f + 7.f * hash(x, y, 13)) * unit * std::min(1.6f, 6.f / f.z[at]), px = x, py = y;
      F3 color = base[at] * 1.25f + F3{.010f, .010f, .018f};
      for (float s = 0; s < length; s += .5f) {
        px += cosf(a) * .5f, py += sinf(a) * .5f, a += bend * .5f / unit;
        int i = int(px), j = int(py);
        if (i < 0 || j < 0 || i >= w - 1 || j >= h - 1) break;
        float u = px - i, q = py - j, strong = .40f * (1 - s / length);
        for (int k = 0; k < 4; k++) {
          int to = (j + k / 2) * w + i + k % 2;
          float cover = (k % 2 ? u : 1 - u) * (k / 2 ? q : 1 - q) * strong;
          if (f.z[to] > f.z[at] - .05f) f.px[to] = mix(f.px[to], color, cover);
        }
      }
    }
  // Bloom, from an eighth of the size.
  int sw = w / 8, sh = h / 8;
  std::vector<F3> small(size_t(sw) * sh), other(small.size());
  for (int y = 0; y < sh; y++)
    for (int x = 0; x < sw; x++) {
      F3 c{};
      for (int j = 0; j < 8; j += 2) for (int i = 0; i < 8; i += 2) { F3 a = f.px[size_t(y * 8 + j) * w + x * 8 + i]; float l = std::max({a.x, a.y, a.z}); c = c + a * (std::max(0.f, l - .75f) / (l + .01f)); }
      small[y * sw + x] = c * (1 / 16.f);
    }
  for (int pass = 0; pass < 2; pass++) {
    const int r = 9;
    for (int y = 0; y < sh; y++) for (int x = 0; x < sw; x++) { F3 c{}; float s = 0; for (int k = -r; k <= r; k++) { float g = expf(-k * k / 26.f); int i = std::min(sw - 1, std::max(0, x + k)); c = c + small[y * sw + i] * g; s += g; } other[y * sw + x] = c * (1 / s); }
    for (int y = 0; y < sh; y++) for (int x = 0; x < sw; x++) { F3 c{}; float s = 0; for (int k = -r; k <= r; k++) { float g = expf(-k * k / 26.f); int j = std::min(sh - 1, std::max(0, y + k)); c = c + other[j * sw + x] * g; s += g; } small[y * sw + x] = c * (1 / s); }
  }
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { F3 b = bloomat(small, sw, sh, (x + .5f) / 8 - .5f, (y + .5f) / 8 - .5f); f.px[size_t(y) * w + x] = f.px[size_t(y) * w + x] + b * .55f; }
  return f;
}

static F3 grade(F3 c) {
  c = c * 1.30f;
  auto f = [](float x) { return clamp01((x * (2.51f * x + .03f)) / (x * (2.43f * x + .59f) + .14f)); };
  c = {f(c.x), f(c.y), f(c.z)};
  return {powf(c.x, 1 / 2.2f), powf(c.y, 1 / 2.2f), powf(c.z, 1 / 2.2f)};
}

/// The pose as a finished frame `W` across: tone-mapped once, enlarged with the camera's drift, with vignette and grain.
static std::vector<uint8_t> develop(const std::vector<F3>& tone, int w, int h, int W, int frame) {
  int H = W * 16 / 9;
  std::vector<uint8_t> out(size_t(W) * H * 3);
#pragma omp parallel for
  for (int Y = 0; Y < H; Y++)
    for (int X = 0; X < W; X++) {
      float u = (X + .5f) / W - .5f, v = (Y + .5f) / H - .5f, x = (u / zoom + .5f + shakex) * w - .5f, y = (v / zoom + .5f + shakey) * h - .5f;
      int i = int(floorf(x)), j = int(floorf(y)); float a = x - i, b = y - j;
      auto cubic = [](float t, float* k) { k[0] = t * (-.5f + t * (1 - .5f * t)), k[1] = 1 + t * t * (-2.5f + 1.5f * t), k[2] = t * (.5f + t * (2 - 1.5f * t)), k[3] = t * t * (-.5f + .5f * t); };
      float kx[4], ky[4]; cubic(a, kx), cubic(b, ky);
      F3 c{};
      for (int m = 0; m < 4; m++) { const F3* row = &tone[size_t(std::min(h - 1, std::max(0, j - 1 + m))) * w]; for (int n = 0; n < 4; n++) c = c + row[std::min(w - 1, std::max(0, i - 1 + n))] * (kx[n] * ky[m]); }
      float dim = 1 - .55f * ss(.28f, .78f, sqrtf(u * u * 1.1f + v * v)), grain = (hash(X, Y, frame / 2) - .5f) * .009f;
      float rgb[3] = {c.x, c.y, c.z};
      for (int k = 0; k < 3; k++) out[(size_t(Y) * W + X) * 3 + k] = uint8_t(clamp01(rgb[k] * dim + grain) * 255 + .5f);
    }
  return out;
}

static std::vector<F3> tones(const Frame& f) {
  std::vector<F3> t(f.px.size());
#pragma omp parallel for
  for (size_t i = 0; i < t.size(); i++) t[i] = grade(f.px[i]);
  return t;
}

int main(int argc, char** argv) {
  if (argc < 5) { fprintf(stderr, "bed sprites.bin still out.ppm width second... | film width first last\n"); return 2; }
  FILE* in = fopen(argv[1], "rb");
  int count = 0;
  if (!in || fread(&count, 4, 1, in) != 1 || count != SPRITES) { fprintf(stderr, "no sprites\n"); return 1; }
  for (Sprite& s : sprite) {
    if (fread(&s.w, 4, 1, in) != 1 || fread(&s.h, 4, 1, in) != 1) return 1;
    s.px.resize(size_t(s.w) * s.h);
    if (fread(s.px.data(), 1, s.px.size(), in) != s.px.size()) return 1;
  }
  fclose(in);
  if (!strcmp(argv[2], "still")) {
    int w = atoi(argv[4]) / 4 * 4, n = argc - 5, W = w, H = W * 16 / 9;
    std::vector<uint8_t> sheet(size_t(W) * n * H * 3);
    for (int k = 0; k < n; k++) {
      float t = atof(argv[5 + k]);
      stage(floorf(t * 15 + .01f) / 15);
      Frame f = expose(w);
      auto px = develop(tones(f), f.w, f.h, W, int(t * 30));
      for (int y = 0; y < H; y++) memcpy(&sheet[(size_t(y) * W * n + size_t(k) * W) * 3], &px[size_t(y) * W * 3], size_t(W) * 3);
    }
    FILE* o = fopen(argv[3], "wb");
    fprintf(o, "P6 %d %d 255\n", W * n, H);
    fwrite(sheet.data(), 1, sheet.size(), o);
    fclose(o);
    return 0;
  }
  int w = atoi(argv[3]) / 4 * 4, first = atoi(argv[4]), last = argc > 5 ? atoi(argv[5]) : first + 1;
  std::vector<F3> tone; Frame f; int held = -1;
  for (int frame = first; frame < last; frame++) {
    int pose = frame / 2;
    if (pose != held) { stage(pose / 15.f); f = expose(w), tone = tones(f), held = pose; }
    // The camera drifts between the poses, on every frame.
    float zoomed = zoom, sy = shakey;
    if (frame % 2) {
      Scene keep = S; Camera was = cam;
      float t = frame / 30.f, before = (frame - 1) / 30.f;
      bool same = true;
      for (float cut : {MEDIUM, CUT_PAGE, CUT_LAB, CUT_LIST, CUT_BED, CUT_WORRY, CUT_LAST}) same &= !(before < cut && t >= cut);
      if (same) stage(t), zoomed = zoom, sy = shakey;
      S = keep, cam = was;
    }
    zoom = zoomed, shakey = sy;
    if (float t = frame / 30.f; frame % 2 && t > MOVE[0] && t < MOVE[1]) lablens(t), tone = tones(expose(w));
    auto px = develop(tone, f.w, f.h, 1080, frame);
    if (fwrite(px.data(), 1, px.size(), stdout) != px.size()) return 1;
  }
  return 0;
}
