/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** A small working boat with one lit window and somebody at its rail, and the sonar room of long ago. */
#pragma once
#include "draw.h"

/** A turn of `p` by `angle`, clockwise as seen on the picture. */
inline P2 turned(P2 p, float angle) { float c = std::cos(angle), s = std::sin(angle); return {p.x * c - p.y * s, p.x * s + p.y * c}; }
inline P2 toward(float angle, float far) { return {std::cos(angle) * far, std::sin(angle) * far}; }

/**
 * The joints of the person at the rail, in the boat's units. The weight rests on one forearm; to greet, the shoulder goes first,
 * then the elbow, then the wrist, and the body straightens along. `s` counts seconds from the moment the hand leaves the rail.
 */
struct Person {
  static constexpr float RAIL = -36, UPPER = 15.5f, FORE = 14.5f;
  P2 hip{-79, -14}, neck, skull, near, elbow, wrist, far, farElbow, farWrist;
  float lean, nod, palm, spread, lid, smile;
  explicit Person(float s, float t) {
    auto up = [&](float a, float b) { return ease(a, b, s) * (1 - ease(3.7f + a, 4.0f + b, s)); };
    const float a = up(0, .72f), b = up(.05f, .46f), c = up(.20f, .92f), beat = (s - .74f) * 7.6f, swing = up(.62f, 1.0f) * (1 - .35f * ease(1.6f, 2.8f, s)), dip = bump((s + .02f) / .15f), breath = std::sin(t * 1.6f);
    lean = lerp(.15f, -.02f, a) + .035f * dip + .030f * swing * std::sin(beat + .5f) + .006f * breath;
    nod = lerp(.70f, .44f, up(.05f, .8f)) + .05f * dip + .045f * swing * std::sin(beat + .1f) + .012f * breath; lid = bump((s + .42f) / .06f) + bump((s - 1.78f) / .06f); smile = up(.3f, 1.0f);
    neck = hip + turned({.5f, -41.5f}, lean); skull = neck + turned({1.8f, -4.6f}, lean + .25f * nod);
    near = hip + turned({10.5f, -35.5f}, lean) + P2{0, -lerp(2.2f, 2.6f, a) - .25f * breath}; far = hip + turned({-11.5f, -36.5f}, lean);
    const float rest = std::asin(std::min(.98f, (RAIL - 3.5f - near.y) / UPPER));
    elbow = near + toward(lerp(rest, -.50f, a) + .06f * swing * std::sin(beat + .7f), UPPER);
    const float fore = lerp(3.10f, 4.98f, b) + .27f * swing * std::sin(beat);
    // Halfway up the hand swings out toward us, past the face and not over it.
    wrist = elbow + toward(fore, FORE * (1 - .60f * std::sin(3.14159f * b))); palm = fore + lerp(-.16f, .02f, c) - .30f * up(.05f, .45f) * (1 - c) + .36f * swing * std::sin(beat - .9f); spread = c;
    farWrist = {-93.5f, RAIL - 2.2f}; farElbow = lerp(far, farWrist, .55f) + P2{-8.5f, 1.5f};
  }
};

/** The boat in its own units: 210 long, its waterline at y = 0, up is negative. */
struct Boat {
  Outline hull{{{-104, -15}, {-60, -16}, {20, -17}, {62, -22}, {112, -40}, {96, -8}, {84, 9}, {40, 16}, {-86, 15}, {-100, 6}}, 0};
  Outline house{{{-34, -14}, {-34, -60}, {16, -60}, {27, -36}, {28, -14}}, 0};
  Outline roof{{{-40, -59}, {-39, -65}, {22, -65}, {26, -59}}, 0};
  Outline glass{{{-9, -53}, {11, -53}, {17, -38}, {-9, -38}}, 0};
  Outline coat{{{-11, 3}, {-11.6f, -10}, {-12.6f, -22}, {-14.6f, -31}, {-13.4f, -37}, {-7.5f, -40.5f}, {0, -42.5f}, {7, -40.8f}, {12.4f, -37}, {13.8f, -31}, {12.2f, -22}, {11.4f, -10}, {11.6f, 3}}, 4};
  Outline face{{{-1, -10.4f}, {4.4f, -9.4f}, {7.2f, -6.2f}, {7.5f, -4.3f}, {6.7f, -2.8f}, {7.8f, -1.0f}, {9.2f, .6f}, {8.6f, 1.5f}, {7.3f, 1.8f}, {7.8f, 2.9f}, {7.1f, 3.5f}, {7.4f, 4.5f}, {6.6f, 5.3f}, {7.0f, 6.9f}, {5.6f, 8.2f}, {2.6f, 7.7f}, {-1.2f, 5.6f}, {-4.4f, 4.6f}, {-7.0f, 1.8f}, {-8.2f, -3}, {-6.2f, -8.2f}}, 4};

  /** Adds the boat at (x, y); `who` stands at its rail, `echo` turns it to a green trace, `lamp` is the window. */
  void at(F x, F y, V3& c, F& a, float soft, const Person& who, float echo, float lamp, P3 sky) const {
    auto over = [&](V3 q, F k) { c = c * (F(1.f) - k) + q * k; a = a + (F(1.f) - a) * k; };
    const P3 line = lerp(sky, hex(0x7fd8a4), echo), amber = P3{2.6f, 1.08f, .19f} * lamp;
    auto tone = [&](P3 p) { return wide(lerp(p, hex(0x04120e), echo)); };
    auto shell = [&](const Outline& o, V3 paint, float rim) {
      F d = o.at(x, y);
      over(paint, inside(d, soft)); over(wide(line), vexp(-sq(d * F(1 / (soft + .9f)))) * F(rim));
      return d;
    };
    // Mast, boom, stays, and the rail.
    F thin = vmin(strand({{-26, -62}, {-24, -118}}, x, y, 1.5f, .8f), strand({{-25, -76}, {-58, -106}}, x, y, 1.1f, .7f));
    thin = vmin(thin, vmin(strand({{-24, -116}, {-98, -34}}, x, y, .3f, .3f), strand({{-24, -116}, {104, -40}}, x, y, .3f, .3f)));
    over(tone(sky * .55f + hex(0x10131c)), inside(thin, soft)); over(wide(line), inside(thin + F(.6f), soft) * F(.35f + .4f * echo));
    // Light from the window lies on the air around it.
    over(wide(amber) * F(.25f), vexp(-(sq(x - F(3.f)) + sq(y + F(46.f))) * F(1 / 900.f)) * F(.35f));
    // The rail stands behind the arms and in front of the coat.
    F rail = strand({{-103, Person::RAIL}, {-38, Person::RAIL}}, x, y, 1.1f, 1.1f);
    for (float p : {-102.f, -58.f, -40.f}) rail = vmin(rail, strand({{p, Person::RAIL}, {p, -14}}, x, y, .7f, .7f));
    auto bar = [&] { over(tone(sky * .5f + hex(0x222633)), inside(rail, soft)); over(wide(line), vexp(-sq((rail + F(.8f)) * F(1.4f))) * sat((F(Person::RAIL) - y) * F(.8f) + F(.2f)) * F(.30f + .5f * echo)); };
    const M here = (x > F(-116.f)) & (x < F(-34.f)) & (y > F(-100.f)) & (y < F(-8.f));
    if (here) figure(x, y, over, tone, bar, soft, who, echo, lamp, sky); else bar();
    // House, hull, window.
    F planks = F(.85f) + F(.15f) * vsin(x * F(1.4f));
    F d = shell(house, tone(sky * .3f + hex(0x1c2230)) * planks, .25f + .6f * echo); (void)d;
    shell(roof, tone(sky * .5f + hex(0x46281f)), .25f + .6f * echo);
    F stain = noise2(x * F(.12f), y * F(.05f), 401), wash = smooth(F(-2.f), F(9.f), y);
    shell(hull, mix(tone(sky * .5f + hex(0x142436)), tone(hex(0x4c1f1c) * .7f), wash) * (F(.65f) + F(.7f) * stain), .28f + .7f * echo);
    over(tone(sky * .7f + hex(0x9aa3a8) * .4f), inside(vabs(y - F(-13.5f) + smooth(F(20.f), F(110.f), x) * F(22.f)) - F(1.2f), soft) * inside(hull.at(x, y), soft) * F(.8f));
    for (float q : {-80.f, -50.f, -20.f}) { F r = vsqrt(sq(x - F(q)) + sq(y + F(1.f))); over(tone(hex(0x0a0b10)), inside(vabs(r - F(3.8f)) - F(1.4f), soft)); }
    over(wide(amber), inside(vmin(hull.at(x, y), house.at(x, y)), soft) * vexp(-(sq(x - F(6.f)) + sq((y + F(38.f)) * F(1.2f))) * F(1 / 700.f)) * F(.11f));
    F g = glass.at(x, y);
    over(wide(amber * .16f + hex(0x05070a)), inside(g - F(1.6f), soft)); over(wide(amber) * (F(.85f) + F(.35f) * vexp(-(sq(x - F(6.f)) + sq(y + F(49.f))) * F(.02f))), inside(g, soft));
    over(wide(amber * .10f), inside(vmin(vabs(x - F(3.f)) - F(.7f), vabs(y + F(45.5f) - F(20.f))), soft) * inside(g, soft) * F(.85f));
  }
  /** The person: one coat from shoulders to hips, a face turned down to the water, the lamp on one side and the moon on the other. */
  template <class O, class T, class B> void figure(F x, F y, const O& over, const T& tone, const B& bar, float soft, const Person& w, float echo, float lamp, P3 sky) const {
    const V3 warm = wide(P3{.95f, .37f, .065f} * (lamp * lerp(1.f, .35f, echo))), cold = wide(lerp(P3{.055f, .115f, .19f}, P3{.02f, .06f, .04f}, echo));
    const V3 cloth = tone(sky * .30f + hex(0x15172a)), skin = tone(sky * .25f + hex(0x5a3226)), wool = tone(sky * .25f + hex(0x6a1420)), dark = tone(sky * .15f + hex(0x120d12));
    auto local = [](F px, F py, P2 from, float angle, F& u, F& v) { F dx = px - F(from.x), dy = py - F(from.y); float c = std::cos(angle), s = std::sin(angle); u = dx * F(c) + dy * F(s); v = dy * F(c) - dx * F(s); };
    // Paints a shape by where its edge looks: warm toward the window, cold toward the moon, its own color between.
    auto solid = [&](const auto& shape, V3 paint, float gloss, float glow) {
      F d = shape(x, y), lit = smooth(F(-.35f), F(1.f), (shape(x + F(2.94f), y + F(.51f)) - d) * F(1 / 3.f)), moon = smooth(F(0.f), F(1.f), (shape(x - F(1.35f), y - F(2.67f)) - d) * F(1 / 3.f));
      F rim = vexp(-sq((d + F(.55f)) * F(1.05f))), wrap = vexp(d * F(.30f));
      over(paint + warm * lit * (rim * F(gloss) + wrap * F(glow)) + cold * moon * (rim * F(.9f) + wrap * F(.25f)), inside(d, soft));
      return d;
    };
    auto crease = [&](const std::vector<P2>& line, F where, float wide, float dark) { over(tone(hex(0x07060c)), inside(strand(line, x, y, wide, wide * .3f), soft) * where * F(dark)); };
    auto body = [&](P2 p) { return w.hip + turned(p, w.lean); };
    // Coat and the arm that holds the rail.
    F bx, by; local(x, y, w.hip, w.lean, bx, by);
    auto chest = [&](F px, F py) { F u, v; local(px, py, w.hip, w.lean, u, v); return coat.at(u, v); };
    auto hold = [&](F px, F py) { return smin(strand({w.far + P2{1.5f, .8f}, w.farElbow}, px, py, 5.0f, 4.1f), strand({w.farElbow, w.farWrist + P2{-2.2f, -.6f}}, px, py, 4.1f, 3.3f), F(1.5f)); };
    auto raised = [&](F px, F py) { return strand({w.near, w.elbow}, px, py, 5.2f, 4.3f); };
    auto both = [&](F px, F py) { return smin(smin(chest(px, py), hold(px, py), F(2.5f)), raised(px, py), F(5.f)); };
    F d = solid(both, cloth, .85f, .10f), within = inside(d + F(.4f), soft), knit = noise2(bx * F(.5f), by * F(.16f), 451);
    over(cloth * F(1.7f), smooth(F(.55f), F(.9f), knit) * within * F(.35f));
    over(warm, within * vexp(-sq((bx - F(7.5f) - by * F(.05f)) * F(.17f))) * smooth(F(-6.f), F(-24.f), by) * F(.045f));
    crease({body({-9.4f, -32}), body({-9.0f, -25}), body({-9.6f, -17})}, within, .55f, .75f);
    crease({body({1.6f, -39}), body({2.6f, -24}), body({2.8f, 2})}, within, .38f, .8f);
    crease({body({11.5f, -25}), body({6.5f, -21.5f}), body({3.6f, -22.5f})}, within, .5f, .55f); crease({body({-10, -20}), body({-5, -17}), body({-1, -18.5f})}, within, .5f, .5f);
    { P2 u = (w.elbow - w.near) * (1 / Person::UPPER), n{-u.y, u.x}; crease({w.near + n * 5.4f - u * .5f, w.near + n * 1.5f - u * 3.2f, w.near - n * 3.6f - u * 2.6f}, within, .30f, .7f); crease({w.near + n * 4.6f + u * 2.f, lerp(w.near, w.elbow, .5f) + n * 4.5f, lerp(w.near, w.elbow, .8f) + n * 4.2f}, within * F(1 - w.spread), .55f, .8f);
      for (float k : {.35f, .55f}) crease({lerp(w.near, w.elbow, k) + n * 4.4f, lerp(w.near, w.elbow, k - .12f) + n * .6f}, within * F(w.spread), .42f, .5f); }
    crease({w.farElbow + P2{1.8f, -2.6f}, w.farElbow + P2{4.4f, .2f}}, within, .5f, .7f);
    for (float at : {-29.f, -20.f}) { P2 q = body({-.4f, at}); over(tone(hex(0x6a5a48)), inside(vsqrt(sq(x - F(q.x)) + sq(y - F(q.y))) - F(.75f), soft) * F(.8f)); }
    // Neck, then the collar around it.
    solid([&](F px, F py) { return strand({w.neck + P2{0, 1}, w.skull + P2{.6f, -2}}, px, py, 4.0f, 3.8f); }, skin * F(.55f), .5f, .10f);
    auto collar = [&](F px, F py) { return strand({body({-6.6f, -42.6f}), body({-1.5f, -39.6f}), body({3.2f, -38.6f}), body({8.0f, -42.4f})}, px, py, 2.1f, 2.0f); };
    solid(collar, cloth * F(1.5f), .9f, .14f);
    bar();
    // Four fingers over the rail.
    for (int i = 0; i < 4; ++i) { P2 k = w.farWrist + P2{-2.6f + 2.0f * i, -.3f + .25f * std::abs(i - 1.4f)}; solid([&](F px, F py) { return strand({k, k + P2{.25f, 2.6f}, k + P2{.1f, 4.4f}}, px, py, 1.25f, 1.0f); }, skin * F(.95f - .06f * i), .75f, .20f); }
    // A cuff is a band across the sleeve, open toward the hand: `from` its middle, along `way`.
    auto cuff = [&](P2 from, P2 way, float half) {
      solid([&](F px, F py) { F u = (px - F(from.x)) * F(way.x) + (py - F(from.y)) * F(way.y), v = (py - F(from.y)) * F(way.x) - (px - F(from.x)) * F(way.y); return vmax(vabs(v) - F(half), vabs(u + v * v * F(.045f)) - F(1.55f)); }, cloth * F(1.55f), .55f, .16f);
    };
    cuff(w.farWrist + P2{-3.6f, -.9f}, P2{.94f, .34f}, 3.75f);
    // The head, bowed: everything in its own axes, nose to the right.
    F hx, hy; local(x, y, w.skull, w.nod, hx, hy); hx = hx + F(-1.8f); hy = hy + F(5.4f);
    auto head = [&](F px, F py) { F u, v; local(px, py, w.skull, w.nod, u, v); return face.at(u - F(1.8f), v + F(5.4f)); };
    F fd = solid(head, skin, 1.0f, .16f), on = inside(fd + F(.15f), soft);
    over(warm + skin * F(.6f), on * smooth(F(-.5f), F(7.5f), hx + hy * F(.10f)) * F(.42f));
    over(skin * F(.35f), on * vexp(-sq((hx - F(5.6f)) * F(.42f)) - sq((hy + F(2.9f)) * F(.75f))) * F(.6f));
    over(warm * F(1.1f), on * vexp(-sq((hx - F(4.2f)) * F(.42f)) - sq((hy - F(1.3f)) * F(.6f))) * F(.28f));
    over(skin * F(.35f), on * smooth(F(3.5f), F(8.f), hy + (F(4.f) - hx) * F(.45f)) * F(.55f));
    F eyeX = (hx - F(5.3f)) * F(1 / 1.65f), open(1.05f * (1 - .92f * std::min(1.f, w.lid))), slit = vsqrt(sq(eyeX) + sq((hy + F(2.1f)) / open)) - F(1.f);
    over(tone(P3{.50f, .40f, .32f}), inside(slit * F(.8f), soft * .6f) * F(.95f)); over(tone(hex(0x0a0608)), inside(vsqrt(sq(hx - F(5.7f)) + sq(hy + F(1.55f))) - F(.80f), soft * .5f) * inside(slit * F(.8f), soft * .6f));
    auto stroke = [&](const std::vector<P2>& p, float w0, float w1, V3 paint, float k) { over(paint, inside(strand(p, hx, hy, w0, w1), soft * .7f) * F(k)); };
    stroke({{3.6f, -2.0f}, {4.5f, -3.0f}, {5.6f, -3.25f}, {6.9f, -2.6f}}, .20f, .30f, dark, .95f); stroke({{3.0f, -4.3f}, {4.6f, -5.2f}, {6.9f, -5.35f}}, .48f, .34f, dark, .9f);
    stroke({{7.3f, 3.35f}, {6.4f, 3.55f - .05f * w.smile}, {5.5f, 3.35f - .25f * w.smile}, {4.7f, 2.9f - .6f * w.smile}}, .26f, .16f, dark, .8f); stroke({{8.0f, 1.5f}, {7.5f, 1.2f}}, .3f, .2f, dark, .6f);
    F hairEdge = vmax(fd - F(.3f), vmax(hx + F(1.6f) + (hy + F(3.f)) * F(.30f), hy - F(2.8f))); over(dark * F(1.3f), inside(hairEdge + (noise2(hx * F(1.3f), hy * F(.7f), 452) - F(.5f)) * F(1.2f), soft));
    F ear = vsqrt(sq((hx + F(.7f) + hy * F(.15f)) * F(1 / 1.75f)) + sq((hy - F(.1f)) * F(1 / 2.5f))) - F(1.f); over(skin * F(1.15f) + warm * F(.30f) * smooth(F(-2.f), F(1.f), hx), inside(ear * F(1.8f), soft)); over(skin * F(.35f), inside(vabs(ear * F(1.8f) + F(1.1f)) - F(.28f), soft * .7f) * F(.7f));
    // A knit cap with a turned-up edge, a little slack at the back.
    F tilt = hy + F(5.8f) - hx * F(-.10f) + hx * hx * F(.010f), dome = smin(fd - F(1.3f), (vsqrt(sq((hx + F(2.2f)) * F(1 / 8.6f)) + sq((hy + F(8.6f)) * F(1 / 6.0f))) - F(1.f)) * F(6.2f), F(2.f)), capD = vmax(dome, tilt), fold = vmax(dome - F(.55f), vmax(tilt - F(.4f), F(-3.5f) - tilt));
    F capLit = smooth(F(-6.f), F(8.f), hx + hy * F(.25f)), rib = F(.74f) + F(.26f) * vsin((hx + (hy + F(6.f)) * hx * F(.06f)) * F(3.6f));
    auto wooled = [&](F e, float k, F lines) { over((wool * F(k) + warm * capLit * capLit * (F(.17f) + vexp(-sq((e + F(.6f)) * F(1.0f))) * F(.75f)) + cold * vexp(-sq((e + F(.6f)) * F(1.0f))) * sat(F(-.05f) - hy * F(.05f) - hx * F(.05f)) * F(1.1f)) * lines, inside(e, soft)); };
    wooled(capD, .95f, F(.9f) + rib * F(.12f)); over(dark, inside(vabs(tilt + F(3.6f)) - F(.25f), soft) * inside(dome, soft) * F(.55f)); wooled(fold, 1.0f, F(.55f) + rib * F(.5f));
    const P2 fore = (w.wrist - w.elbow) * (1 / len(w.wrist - w.elbow));
    // The forearm that greets: a sleeve with its cuff, a palm, a thumb.
    auto sleeve = [&](F px, F py) { return strand({w.elbow, w.wrist - fore * 1.6f}, px, py, 4.3f, 3.3f); };
    const P2 aim = toward(w.palm, 1), side{-aim.y, aim.x};
    auto hand = [&](F px, F py) {
      F h = strand({w.wrist - fore * 1.5f, w.wrist + aim * 2.2f, w.wrist + aim * 4.0f}, px, py, 2.3f, 3.0f);
      for (int i = 0; i < 4; ++i) { float k = i - 1.5f, open_ = lerp(.05f, .20f, w.spread), far = 5.4f - .55f * std::abs(i - 1.3f); P2 q = w.wrist + aim * 4.4f + side * (k * 1.35f), go = aim + side * (k * open_), bent = go * .75f + side * lerp(-.40f, .0f, w.spread); h = smin(h, strand({q, q + go * (far * .5f), q + go * (far * .5f) + bent * (far * .5f)}, px, py, 1.12f, .85f), F(.5f)); }
      return h;
    };
    auto thumb = [&](F px, F py) { return strand({w.wrist + aim * .8f + side * -1.6f, w.wrist + aim * 3.0f + side * -4.0f, w.wrist + aim * 5.6f + side * -lerp(3.6f, 5.2f, w.spread)}, px, py, 1.5f, 1.0f); };
    solid(thumb, skin * F(1.0f), .9f, .30f); F pd = solid(hand, skin * F(1.15f), 1.0f, .36f);
    for (int i = 0; i < 3; ++i) { P2 q = w.wrist + aim * 4.9f + side * ((i - 1) * 1.35f); over(skin * F(.4f), inside(strand({q, q + aim * 1.8f}, x, y, .16f, .08f), soft * .6f) * inside(pd, soft) * F(.6f)); }
    F sd = solid(sleeve, cloth, .85f, .10f), into = inside(sd + F(.4f), soft);
    const P2 up = (w.elbow - w.near) * (1 / Person::UPPER), fold_ = (fore - up) * (1 / std::max(.2f, len(fore - up)));
    for (float k : {-.6f, .1f, .8f}) crease({w.elbow + fold_ * 4.0f + fore * (k + .8f), w.elbow + fold_ * .6f + fore * (k * 2.2f + .6f)}, into, .42f, .55f);
    cuff(w.wrist - fore * 1.4f, fore, 3.85f);
  }
  /** The boat on a frame, its waterline at (x, y), `size` times as large, rolled by `lean`. */
  void put(const Brush& b, float x, float y, float size, float lean, const Person& who, float echo, float lamp, P3 sky) const {
    float c = std::cos(lean), s = std::sin(lean);
    b.fill(x - 128 * size, y - 135 * size, x + 128 * size, y + 34 * size, [&](F X, F Y, V3& col, F& al) {
      F dx = (X - F(x)) * F(1 / size), dy = (Y - F(y)) * F(1 / size); V3 q(0.f); F a(0.f);
      at(dx * F(c) + dy * F(s), dy * F(c) - dx * F(s), q, a, std::max(.55f, .8f * b.k / size), who, echo, lamp, sky);
      al = sat(a); col = q * (F(1.f) / vmax(al, 1e-3f));
    });
    if (lamp > 0) { b.light(x + 3 * size, y - 46 * size, 26 * size, {1.f, .40f, .07f}, .34f * lamp); b.light(x + 3 * size, y - 46 * size, 80 * size, {1.f, .38f, .06f}, .07f * lamp); }
  }
};

/** The room: an operator from behind against a round lamp, a paper trace whose bottom bends up, a pencil that stops at `halt`. */
struct Room {
  Outline back{{{442, 1020}, {428, 1070}, {346, 1108}, {248, 1150}, {206, 1240}, {214, 1400}, {238, 1620}, {244, 1970}, {774, 1970}, {782, 1620}, {806, 1400}, {806, 1250}, {764, 1152}, {664, 1108}, {582, 1070}, {568, 1020}}, 4};
  Outline skull{{{505, 772}, {568, 784}, {606, 832}, {612, 900}, {598, 962}, {572, 1012}, {560, 1040}, {448, 1040}, {436, 1012}, {410, 962}, {397, 900}, {402, 832}, {442, 784}}, 5};

  /** The length of the operator's upper arm, and of the forearm. */
  static constexpr float BONE = 282;
  /** The line of the bottom as it was written at `w`. */
  static float line(float w) { return 575 - 190 * ease(3.05f, 4.75f, w) + 7 * std::sin(w * 9) + 5 * std::sin(w * 23 + 1) + 4 * std::sin(w * 41); }

  static F ease5(F w) { F u = sat((w - F(3.05f)) * F(1 / 1.7f)); return u * u * u * (u * (u * F(6.f) - F(15.f)) + F(10.f)); }
  void show(const Brush& b, float t, float from, float halt) const {
    const float s = t - from, roll = std::sin(t * 1.1f) * 5, flick = 1 + .04f * std::sin(t * 31) * std::sin(t * 7.3f), penX = 770, run = 150, zoom = 1 + .035f * s;
    const P3 green = hex(0xa9f0c4), amber = {.72f, .27f, .040f};
    auto X = [&](float x) { return 540 + (x - 540) * zoom; }; auto Y = [&](float y) { return 800 + (y - 800) * zoom; };
    b.all([&](F px, F py, V3& c, F& a) {
      a = F(1.f);
      F x = (px - F(540.f)) * F(1 / zoom) + F(540.f), y = (py - F(800.f)) * F(1 / zoom) + F(800.f);
      F lampD = vsqrt(sq(x - F(505 + roll * .5f)) + sq(y - F(900.f)));
      // The wall: riveted plates with paint worn off, lit by the lamp and by the paper.
      F plate = vmin(vabs(x - F(66.f)), vmin(vabs(x - F(1010.f)), vabs(y - F(742.f)))), wear = fbm2(x * F(.012f), y * F(.02f), 301), seam = vexp(-sq(plate * F(.35f)));
      F rx = fract(x * F(1 / 74.f)) - F(.5f), rivet = vexp(-(sq(rx * F(74.f)) + sq(y - F(722.f))) * F(.03f)) + vexp(-(sq(rx * F(74.f)) + sq(y - F(762.f))) * F(.03f));
      F fall = vexp(-lampD * F(1 / 330.f)), top = vexp(-vabs(y - F(470.f)) * F(1 / 260.f)) * vexp(-sq((x - F(540.f)) * F(1 / 620.f)));
      c = (wide(amber) * fall * F(.30f * flick) + wide(green) * top * F(.050f)) * (F(.35f) + wear) * (F(1.f) - seam * F(.7f)) * (F(1.f) + rivet * F(1.1f));
      // The round lamp: glass with rings of light in it, and a heavy rim with bolts.
      F ring = vabs(lampD - F(282.f)), ang = vatan2(y - F(900.f), x - F(505.f)), bolt = fract(ang * F(12 / 6.2831853f)) - F(.5f);
      V3 glass = wide(amber) * (F(.95f) + F(1.15f) * vexp(-sq(lampD * F(1 / 150.f))) + F(.16f) * vsin(lampD * F(.16f))) * F(flick) * (F(.86f) + F(.28f) * noise2(x * F(.01f), y * F(.01f), 305));
      F sweep = ang - F(t * 2.4f), lead = fract(sweep * F(1 / 6.2831853f)); glass += V3(F(.75f), F(.42f), F(.12f)) * pw(lead, 12) * (F(1.f) - smooth(F(.972f), F(1.f), lead)) * F(.6f);
      c = mix(c, glass, F(1.f) - smooth(F(258.f), F(262.f), lampD));
      F lipIn = inside(ring - F(24.f), 1.5f), bevel = (lampD - F(282.f)) * F(1 / 24.f);
      c = mix(c, (wide(hex(0x0c1a14)) + wide(amber) * vexp(-sq((bevel + F(.8f)) * F(3.f))) * F(.7f) + wide(green) * vexp(-sq((bevel - F(.55f)) * F(4.f))) * sat((F(900.f) - y) * F(.004f)) * F(.20f)) * (F(1.f) - vexp(-(sq(bolt * F(140.f)) + sq((lampD - F(284.f)))) * F(.02f)) * F(.6f)), lipIn);
      // The recorder: a case, and paper that runs to the left under a glass bar.
      F cx = vabs(x - F(540.f)) - F(415.f), cy = vabs(y - F(465.f)) - F(168.f), box = vmax(cx, cy) , paper = vmax(vabs(x - F(520.f)) - F(368.f), vabs(y - F(465.f)) - F(134.f));
      F caseIn = inside(box - F(14.f), 1.5f);
      c = mix(c, wide(hex(0x0b1c16)) * (F(.6f) + F(.8f) * wear) + wide(green) * vexp(-sq((y - F(284.f)) * F(.25f))) * F(.16f) + wide(amber) * vexp(-sq((y - F(645.f)) * F(.2f))) * F(.22f), caseIn);
      F u = x + F(s * run), fiber = noise2(u * F(.35f), y * F(.05f), 311) * F(.5f) + noise2(u * F(.04f), y * F(.6f), 312) * F(.5f);
      V3 sheet = wide(green) * (F(.34f) + F(.14f) * fiber) * (F(1.f) - smooth(F(80.f), F(400.f), vabs(x - F(520.f))) * F(.4f));
      F grid = vexp(-sq((fract(y * F(1 / 44.f)) - F(.5f)) * F(30.f))) * F(.18f) + vexp(-sq((fract(u * F(1 / 88.f)) - F(.5f)) * F(60.f))) * F(.14f);
      sheet = sheet * (F(1.f) - grid);
      // What was written when the pen stood over this place.
      F wrote = F(t) - (F(penX) - x) * F(1.f / run), k = ease5(wrote);
      F yl = F(575.f) - F(190.f) * k + F(7.f) * vsin(wrote * F(9.f)) + F(5.f) * vsin(wrote * F(23.f) + F(1.f)) + F(4.f) * vsin(wrote * F(41.f));
      F under = y - yl, scratch = noise2(u * F(.9f), y * F(.06f), 315), ink = vexp(-sq(under * F(1 / 5.f))) * F(.95f) + smooth(F(0.f), F(4.f), under) * vexp(-under * F(1 / 34.f)) * smooth(F(.25f), F(.75f), scratch) * F(.85f);
      ink += smooth(F(.90f), F(.97f), noise2(u * F(.5f), y * F(.35f), 316)) * F(.35f) + vexp(-sq((y - F(352.f)) * F(.25f))) * F(.7f) * smooth(F(.2f), F(.7f), scratch);
      ink = ink * inside(x - F(penX), 1.f);
      sheet = sheet * (F(1.f) - sat(ink) * F(.92f));
      c = mix(c, sheet, inside(paper, 1.f));
      F bar = vabs(x - F(penX + 9)) - F(5.f); c = mix(c, wide(hex(0x14241d)) + wide(green) * vexp(-sq((bar + F(5.f)) * F(.6f))) * F(.18f), inside(vmax(bar, vabs(y - F(465.f)) - F(140.f)), 1.f));
      F knob(9e9f); for (int i = 0; i < 3; ++i) knob = vmin(knob, vsqrt(sq(x - F(918.f)) + sq(y - F(372.f + i * 92))) - F(20.f));
      c = mix(c, wide(hex(0x06100c)) + wide(green) * vexp(-sq((knob + F(5.f)) * F(.3f))) * sat((F(470.f) - y) * F(.004f) + F(.5f)) * F(.25f), inside(knob, 1.2f));
    });
    // Steam off a mug on the shelf, in front of the lamp.
    b.fill(X(-30), Y(640), X(360), Y(1230), [&](F px, F py, V3& c, F& a) {
      F x = (px - F(540.f)) * F(1 / zoom) + F(540.f), y = (py - F(800.f)) * F(1 / zoom) + F(800.f), up = (F(1080.f) - y) * F(1 / 330.f);
      F way = F(165.f) + vsin(up * F(5.f) - F(t * 1.6f)) * up * F(30.f), d = vabs(x - way) / (F(9.f) + up * F(40.f));
      c = wide(P3{.9f, .45f, .14f}); a = vexp(-d * d) * smooth(F(0.f), F(.08f), up) * (F(1.f) - smooth(F(.35f), F(1.f), up)) * smooth(F(.3f), F(.8f), noise2(x * F(.03f), y * F(.014f) + F(t * 1.4f), 320)) * F(.16f);
      F mug = vmax(vabs(x - F(165.f)) - F(44.f), vabs(y - F(1122.f)) - F(44.f)), ear = vabs(vsqrt(sq(x - F(118.f)) + sq(y - F(1120.f))) - F(20.f)) - F(5.f);
      F board = vmax(x - F(330.f), vabs(y - F(1180.f)) - F(13.f)); F m = inside(vmin(vmin(mug, ear), board), 1.2f); c = mix(c, wide(hex(0x050a08)) + wide(amber) * (vexp(-sq((x - F(204.f)) * F(.14f))) * F(.45f) * inside(mug, 1.f) + vexp(-sq((y - F(1170.f)) * F(.3f))) * vexp((x - F(330.f)) * F(1 / 130.f)) * F(.5f) * inside(board, 1.f)), m); a = vmax(a, m);
    });
    // The operator. A head, a neck, shoulders that lean a little, and an arm that goes up to the paper.
    const float still = std::min(t, halt), lag = std::max(0.f, t - halt), tipX = penX - 34 - (t < halt ? 0 : settle(0, .5f, lag) * 8), tipY = line(still - .22f) - 13 + (t < halt ? std::sin(t * 17) * 3 : 0) - settle(halt, halt + .4f, t) * 4;
    const float nod = 6 * ease(4.0f, 4.7f, t), breathe = std::sin(t * 1.7f) * 3;
    // Two bones of one length: the wrist follows the pencil, the shoulder gives way to it, and the elbow is wherever both allow.
    const P2 tip{tipX, tipY}, wrist = tip + P2{122, 184};
    const float reach = clamp01((562 - tipY) / 190), tilt = -.040f * reach;
    const P2 shoulder = lerp(P2{772, 1172}, P2{802, 1098}, reach) + P2{0, breathe}, gap = wrist - shoulder;
    const float far = std::min(len(gap), 2 * BONE - 1), out = std::sqrt(BONE * BONE - far * far / 4);
    const P2 go = gap * (1 / len(gap)), elbow = shoulder + go * (far / 2) + P2{-go.y, go.x} * out, up = (elbow - shoulder) * (1 / BONE), fore = (wrist - elbow) * (1 / BONE), upN{up.y, -up.x}, foreN{fore.y, -fore.x};
    b.fill(0, Y(320), 1080, 1920, [&](F px, F py, V3& c, F& a) {
      F x = (px - F(540.f)) * F(1 / zoom) + F(540.f), y = (py - F(800.f)) * F(1 / zoom) + F(800.f);
      V3 o(0.f); a = F(0.f); auto over = [&](V3 q, F k) { o = o * (F(1.f) - k) + q * k; a = a + (F(1.f) - a) * k; };
      F lit = vexp(-sq((x - F(505.f)) * F(1 / 420.f))) * vexp(-vmax(y - F(1100.f), 0.f) * F(1 / 260.f));
      const float ct = std::cos(tilt), st = std::sin(tilt);
      auto lean = [&](F px, F py, F& u, F& v) { F dx = px - F(505.f), dy = py - F(1500 + breathe); u = dx * F(ct) + dy * F(st) + F(505.f); v = dy * F(ct) - dx * F(st) + F(1500.f); };
      // Back, slope of the neck, upper arm, and the muscle under it are one skin, so that the arm grows out of the back.
      auto trunk = [&](F px, F py) {
        F u, v; lean(px, py, u, v);
        F d = smin(back.at(u, v), strand({P2{610, 1092 + breathe}, shoulder + P2{-46, 26}}, px, py, 30, 62), F(50.f));
        d = smin(d, strand({P2{262, 1226}, P2{208, 1440}, P2{196, 1680}, P2{228, 2020}}, u, v, 62, 52), F(14.f));
        d = smin(d, strand({shoulder + P2{-14, 60}, P2{742, 1470}}, px, py, 66, 40), F(60.f));
        return smin(d, strand({shoulder, elbow}, px, py, 70, 55), F(70.f));
      };
      auto sleeve = [&](F px, F py) { return strand({elbow, wrist - fore * 14}, px, py, 55, 38); };
      F wear = noise2(x * F(.05f), y * F(.012f), 331), weave = noise2(x * F(.45f), y * F(.45f), 332);
      // Cloth takes light where its edge looks at the lamp, wide and thin; the paper above gives it a little green.
      auto cloth = [&](const auto& shape, float k, float low = 9e3f) {   // below `low` only the edge stays warm
        F d = shape(x, y), gx = (shape(x + F(36.f), y) - d) * F(1 / 36.f), gy = (shape(x, y + F(36.f)) - d) * F(1 / 36.f), lx = F(505.f) - x, ly = F(890.f) - y, l = vsqrt(lx * lx + ly * ly) + F(1.f);
        F face = smooth(F(-.35f), F(.9f), (gx * lx + gy * ly) / l), near = vexp(-vmax(l - F(300.f), 0.f) * F(1 / 330.f)), rim = vexp(-sq((d + F(4.f)) * F(.17f))), wrap = vexp(d * F(1 / 34.f)) * vexp(-vmax(y - F(low), 0.f) * F(1 / 62.f));
        V3 q = wide(hex(0x0a1512)) * (F(.65f) + F(.35f) * wear + F(.30f) * weave) * F(k) + wide(amber) * face * near * (rim * F(1.25f) + wrap * F(.30f)) + wide(green) * sat(-gy) * (rim * F(.10f) + wrap * F(.03f)) * vexp(-vmax(y - F(560.f), 0.f) * F(1 / 700.f)) + wide(green) * rim * F(.012f);
        over(q, inside(d, 1.3f)); return d;
      };
      F body = cloth(trunk, 1.f, 1125), on = inside(body + F(3.f), 3.f), bu, bv; lean(x, y, bu, bv);
      // Folds and bones: a dark line with light on the side that looks up to the lamp.
      auto fold = [&](std::vector<P2> line, F where, float wide_, float k) {
        if (line.size() == 3) { P2 p = line[0], q = line[1] * 2 + (line[0] + line[2]) * -.5f, r = line[2]; line.clear(); for (int i = 0; i <= 7; ++i) { float u_ = i / 7.f; line.push_back(p * ((1 - u_) * (1 - u_)) + q * (2 * u_ * (1 - u_)) + r * (u_ * u_)); } }
        F far_, d = strand(line, x, y, wide_, 0, &far_), e = strand(line, x, y + F(wide_ * 2.4f), wide_, 0), ends = line.size() == 5 ? smooth(F(0.f), F(.3f), far_) : F(1.f) - far_ * far_, glow = vexp(-vmax(y - F(1040.f), 0.f) * F(1 / 260.f));
        over(wide(amber), vexp(-vmax(e, 0.f) * F(.09f)) * ends * where * glow * F(.09f * k)); over(wide(hex(0x010302)), vexp(-vmax(d, 0.f) * F(.12f)) * ends * where * F(.62f * k));
      };
      auto hill = [&](float cx, float cy, float rx, float ry, float turn, float k) {   // a shoulder blade: lit above, dark below
        F dx = x - F(cx), dy = y - F(cy); float c1 = std::cos(turn), s1 = std::sin(turn); F u = (dx * F(c1) + dy * F(s1)) * F(1 / rx), v = (dy * F(c1) - dx * F(s1)) * F(1 / ry), h = vexp(-(u * u + v * v)), l = (dx * F((505 - cx) / 400) + dy * F((900 - cy) / 400)) * F(1 / 90.f);
        over(wide(amber) * F(.34f), sat(h * l * F(k)) * on); over(wide(hex(0x010302)), sat(-h * l * F(k * 1.2f)) * on);
      };
      hill(372, 1262 + breathe, 92, 128, .22f, .40f); hill(lerp(638, 664, reach), lerp(1262, 1218, reach) + breathe, 92, 128, lerp(-.25f, -.62f, reach), .46f);
      F spine = bu - F(505.f) - F(8.f) * vsin(bv * F(.006f)); over(wide(hex(0x020504)), vexp(-sq(spine * F(1 / 10.f))) * smooth(F(1130.f), F(1230.f), bv) * on * F(.62f)); over(wide(amber), (vexp(-sq((spine + F(24.f)) * F(1 / 12.f))) + vexp(-sq((spine - F(24.f)) * F(1 / 12.f)))) * smooth(F(1130.f), F(1210.f), bv) * vexp(-vmax(bv - F(1210.f), 0.f) * F(1 / 170.f)) * (F(.5f) + weave * F(.3f) + wear * F(.4f)) * on * F(.032f));
      const P2 pit = shoulder - upN * 62 + P2{-6, 74};   // the armpit pulls the cloth
      fold({pit + P2{4, 30}, pit + P2{-70, 74}, pit + P2{-150, 82}}, on, 6, .8f); fold({pit + P2{6, 78}, pit + P2{-52, 140}, pit + P2{-128, 172}}, on, 6, .7f); fold({pit + P2{0, 130}, pit + P2{-30, 210}, pit + P2{-84, 262}}, on, 5, .6f);
      fold({{266, 1330}, {258, 1480}, {256, 1640}, {276, 1960}, {280, 2300}}, on, 7, 1.1f); fold({{300, 1560}, {360, 1600}, {440, 1604}}, on, 5, .5f); fold({{706, 1590}, {640, 1640}, {566, 1648}}, on, 5, .5f);
      // The seam where the sleeve is set in.
      fold({shoulder + upN * 72 - up * 26, shoulder + upN * 30 - up * 62, shoulder - upN * 14 - up * 66, shoulder - upN * 50 - up * 34, pit + P2{6, 10}}, on, 3.2f, .75f);
      fold({elbow - upN * 40 - up * 92, elbow - upN * 6 - up * 74}, on, 5, .6f); fold({elbow - upN * 46 - up * 50, elbow - upN * 4 - up * 40}, on, 5, .7f);
      // The hand, with a thumb, closed around the pencil.
      const P2 ax = P2{.553f, .833f}, nx{ax.y, -ax.x}, G = tip + ax * 72, H = tip + ax * 158 + nx * 14;
      F pencil = strand({tip + ax * 15, tip + ax * 176}, x, y, 5.5f, 5.5f), lead = strand({tip, tip + ax * 17}, x, y, .8f, 5.f);
      auto finger = [&](P2 p, P2 q, P2 r, float w0, float w1) { std::vector<P2> k; for (int i = 0; i <= 8; ++i) { float u = i / 8.f; k.push_back(p * ((1 - u) * (1 - u)) + q * (2 * u * (1 - u)) + r * (u * u)); } return strand(k, x, y, w0, w1); };
      F palm = smin(smin(strand({H + ax * 26 + nx * 2, H - ax * 6}, x, y, 32, 37), strand({H + ax * 20, wrist - fore * 30}, x, y, 29, 25), F(12.f)), strand({H - nx * 14 - ax * 12, H + nx * 20 - ax * 18}, x, y, 24, 20), F(16.f));
      F index = finger(H + nx * 24 - ax * 16, G + nx * 62 + ax * 14, G + nx * 7 - ax * 4, 15, 9.5f), middle = finger(H + nx * 6 - ax * 26, G + nx * 44 + ax * 34, G - nx * 1 + ax * 18, 15, 10);
      F ring = finger(H - nx * 12 - ax * 24, H - nx * 18 - ax * 74, H - nx * 34 - ax * 30, 14, 11), little = finger(H - nx * 30 - ax * 10, H - nx * 44 - ax * 50, H - nx * 48 - ax * 10, 12, 9.5f), thumb = finger(H - nx * 24 + ax * 16, G - nx * 46 + ax * 44, G - nx * 8 + ax * 8, 17, 10.5f);
      auto flesh = [&](F d, float k) {
        F round = sat(F(.35f) - d * F(1 / 22.f)), fromLamp = sat((y - F(H.y - 10)) * F(.016f));
        over(wide(hex(0x8a4a30)) * (F(.10f) + F(.42f) * round) * F(k) + wide(green) * vexp(-sq((d + F(2.f)) * F(.30f))) * F(.035f) + wide(amber) * vexp(-sq((d + F(4.f)) * F(.18f))) * fromLamp * F(.30f), inside(d, 1.2f));
        over(wide(hex(0x140805)), vexp(-sq((d - F(1.f)) * F(.55f))) * inside(palm, 1.f) * F(.45f));
      };
      flesh(little, .75f); flesh(ring, .85f); flesh(middle, .92f); flesh(palm, .95f);
      // The sleeve and its cuff: a band of the same cloth, open toward the hand, and the wrist comes out of it.
      F along = (x - F(wrist.x)) * F(fore.x) + (y - F(wrist.y)) * F(fore.y), across = (x - F(wrist.x)) * F(foreN.x) + (y - F(wrist.y)) * F(foreN.y), mouth = along + across * across * F(1 / 210.f) - F(2.f);
      auto cuffed = [&](F px, F py) { return smax(sleeve(px, py), (px - F(wrist.x)) * F(fore.x) + (py - F(wrist.y)) * F(fore.y) + F(20.f), F(4.f)); };
      auto band_ = [&](F px, F py) { F v = (px - F(wrist.x)) * F(foreN.x) + (py - F(wrist.y)) * F(foreN.y); return vabs(v) - F(42.f); };
      F fd = cloth(cuffed, 1.f), sleeveOn = inside(fd + F(3.f), 3.f);
      fold({elbow - foreN * 44 + fore * 34, elbow - foreN * 2 + fore * 22}, sleeveOn, 5, .7f); fold({elbow - foreN * 42 + fore * 78, elbow + foreN * 2 + fore * 58}, sleeveOn, 5, .55f); fold({elbow + foreN * 34 + fore * 150, elbow - foreN * 10 + fore * 176}, sleeveOn, 4, .4f);
      F cuff = vmax(vabs(across) - F(42.f) + sq(along + F(20.f)) * F(.004f), vmax(mouth, F(-44.f) - along - across * across * F(1 / 420.f)));
      { V3 rest = o; F was = a; cloth(band_, 1.5f); F k = inside(cuff, 1.3f); o = mix(rest, o, k); a = mix(was, a, k); }
      over(wide(hex(0x020504)), vexp(-sq((along + across * across * F(1 / 420.f) + F(44.f)) * F(.30f))) * inside(vabs(across) - F(40.f), 1.5f) * F(.8f)); over(wide(green), vexp(-sq((mouth + F(4.f)) * F(.4f))) * inside(cuff, 1.f) * F(.05f));
      over(wide(hex(0x020504)), (F(.5f) + F(.5f) * vsin(across * F(.9f))) * inside(cuff + F(4.f), 2.f) * F(.35f));
      over(wide(hex(0xd08a34)) * (F(.35f) + F(.4f) * inside(pencil + F(3.f), 1.5f)), inside(pencil, 1.2f)); over(wide(hex(0x0a0a0a)), inside(lead, 1.f));
      flesh(vmax(smin(palm + F(9.f), index, F(12.f)), -vmin(cuff, fd)), 1.f); flesh(vmax(smin(palm + F(12.f), thumb, F(12.f)), -vmin(cuff, fd)), 1.05f);
      F nail = vsqrt(sq((x - F((G + nx * 9 - ax * 1).x)) * F(1 / 6.5f)) + sq((y - F((G + nx * 9 - ax * 1).y)) * F(1 / 5.f))); over(wide(hex(0xc88f70)) * F(.45f), F(1.f) - smooth(F(.8f), F(1.1f), nail));
      // The head: hair cut short at the nape, ears under cups, the band over the crown.
      F hx = x, hy = y - F(nod + breathe * .5f), skull_ = skull.at(hx, hy), hair = noise2(hx * F(.22f), hy * F(.045f), 340);
      F nape = smooth(F(972.f), F(988.f), hy + (hair - F(.5f)) * F(26.f)), edge = vexp(-sq((skull_ + F(3.f)) * F(.19f)));
      over(mix(wide(hex(0x070504)) * (F(.6f) + hair), wide(hex(0x2c150c)), nape) + wide(amber) * edge * (F(.8f) + F(.5f) * hair) * (F(1.f) - smooth(F(955.f), F(995.f), hy)), inside(skull_ + (hair - F(.5f)) * F(5.f), 1.4f));
      F br = vsqrt(sq((hx - F(505.f)) * F(1 / 122.f)) + sq((hy - F(905.f)) * F(1 / 152.f))), band = vmax(vabs(br - F(1.f)) * F(122.f) - F(9.f), hy - F(905.f));
      over(wide(hex(0x050807)) + wide(amber) * vexp(-sq((br - F(1.05f)) * F(40.f))) * F(.9f), inside(band, 1.3f));
      for (float side : {-1.f, 1.f}) {
        F qx = vabs(hx - F(505 + side * 121)) - F(9.f), qy = vabs(hy - F(918.f)) - F(34.f), cup = vsqrt(sq(vmax(qx, 0.f)) + sq(vmax(qy, 0.f))) + vmin(vmax(qx, qy), 0.f) - F(16.f);
        over(wide(hex(0x060a08)) + wide(amber) * vexp(-sq((cup + F(4.f)) * F(.24f))) * F(.75f), inside(cup, 1.3f));
      }
      auto collar = [&](F px, F py) { F u, v; lean(px, py, u, v); v = v - sq((u - F(505.f)) * F(1 / 84.f)) * F(-17.f); F qx = vabs(u - F(505.f)) - F(72.f), qy = vabs(v - F(1074.f)) - F(10.f); return vsqrt(sq(vmax(qx, 0.f)) + sq(vmax(qy, 0.f))) + vmin(vmax(qx, qy), 0.f) - F(18.f); };
      F cd = cloth(collar, 1.6f), cv; { F cu; lean(x, y, cu, cv); cv = cv + sq((cu - F(505.f)) * F(1 / 84.f)) * F(17.f); over(wide(hex(0x020504)), (F(.5f) + F(.5f) * vsin(cu * F(.62f))) * inside(cd + F(4.f), 2.f) * F(.35f)); }
      over(wide(hex(0x020504)), vexp(-sq((cv - F(1103.f)) * F(.22f))) * inside(vabs(x - F(505.f)) - F(88.f), 4.f) * F(.7f));
      std::vector<P2> wire; for (int i = 0; i <= 22; ++i) { float u = i / 22.f; wire.push_back({626 + 40 * std::sin(u * 6.4f) + 26 * u, 955 + nod * (1 - u) + 1060 * u}); }
      F cord = strand(wire, x, y, 4, 4); over(wide(hex(0x030605)) + wide(amber) * lit * vexp(-sq((cord + F(1.f)) * F(.7f))) * F(.25f), inside(cord, 1.2f));
      c = o * (F(1.f) / vmax(a, 1e-3f));
    });
  }
};
