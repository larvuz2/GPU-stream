// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V168, "The quietest man in town": our own flat gouache painter. Usage: baby FRAME, writes one 1080x1920 RGB frame at
// 30 fps. A baby will not sleep, every noise the house makes makes it worse, and a burglar on tiptoe is the only one
// who knows how to be quiet. Each shot has its own stage in screen units at zoom 1; `CX`, `CY`, `Z` are the camera.
#include "prims.inc"
#include <functional>

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xe04a2f), SKIN = rgb(0xeeb08a), DARK = rgb(0x5a1a2a),
               WOOD = rgb(0x9a6238), IRON = rgb(0x2b2a40), WALL = rgb(0xe6b862), TEAL = rgb(0x1f6f7a), NIGHT = rgb(0x123246),
               CORAL = rgb(0xe8826a), MINT = rgb(0x8cc8b0), HAIR = rgb(0x8a3a22), BLUE = rgb(0x3f5aa0), NAVY = rgb(0x26365c);

static void cam(float x, float y, float z) { CX = x, CY = y, Z = z; }
static float ease(float a, float b) { return smooth(a, b, T); }
static float pulse(float a, float len_) { float u = (T - a) / len_; return u < 0 || u > 1 ? 0 : std::sin(u * PI); }
static void glow(V c, float r, C col, float a) {
    for (int i = 6; i >= 1; i--) oval(c, r * i / 6, r * i / 6, col, 0, a / 6);
}
static void fill(C top, C low) {
    for (int y = 0; y < H; y++) std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, mix(top, low, y / float(H)));
}
static void arc(V c, float rx, float ry, float a0, float a1, float r, C col, float al = 1) {
    for (int i = 0; i < 14; i++) {
        float p = mix(a0, a1, i / 14.f), q = mix(a0, a1, (i + 1) / 14.f);
        line(c + V{std::cos(p) * rx, std::sin(p) * ry}, c + V{std::cos(q) * rx, std::sin(q) * ry}, r, r, col, 0, al);
    }
}

// Lettered sounds, drawn as strokes: 't', 'i', 'p', 's', and 'h', each 60 units wide.
static void word(const char *w, V at, float k, float al) {
    if (al <= 0) return;
    for (int pass = 0; pass < 2; pass++) {
        float x = 0;
        for (const char *c = w; *c; c++, x += 62) {
            auto L = [&](float x0, float y0, float x1, float y1) {
                line(at + V{x + x0, y0} * k, at + V{x + x1, y1} * k, (pass ? 8 : 13) * k, (pass ? 8 : 13) * k, pass ? CREAM : INK, 0, al);
            };
            if (*c == 'z') L(8, -20, 42, -20), L(42, -20, 8, 30), L(8, 30, 42, 30);
            if (*c == 't') L(18, -46, 18, 22), L(18, 22, 34, 30), L(0, -20, 40, -20);
            if (*c == 'i') L(20, -18, 20, 30), L(20, -44, 20, -42);
            if (*c == 'p') L(8, -20, 8, 60), L(8, -16, 34, -20), L(34, -20, 48, 4), L(48, 4, 32, 30), L(32, 30, 8, 22);
            if (*c == 's') L(42, -16, 24, -22), L(24, -22, 8, -10), L(8, -10, 24, 4), L(24, 4, 42, 14), L(42, 14, 26, 30), L(26, 30, 6, 24);
            if (*c == 'h') L(8, -48, 8, 30), L(8, -6, 26, -22), L(26, -22, 42, -8), L(42, -8, 42, 30);
        }
    }
}
// A sound that pops up at `t0` and floats away.
static void pop(const char *w, float t0, V at, float k, float life = .7f) {
    float u = (T - t0) / life;
    if (u < 0 || u >= 1) return;
    float g = k * (.7f + .4f * smooth(0, .2f, u));
    word(w, at + V{0, -60 * u}, g, 1 - smooth(.65f, 1, u));
}
static void note(V p, float s, float al) {
    oval(p, 20 * s, 15 * s, INK, 0, al, -.4f);
    line(p + V{17, -4} * s, p + V{17, -70} * s, 5 * s, 5 * s, INK, 0, al);
    line(p + V{17, -70} * s, p + V{42, -52} * s, 7 * s, 3 * s, INK, 0, al);
}

struct Face { float open = 1, brow = 0, mouth = 0, smile = 0; V look{0, 0}; };  // mouth: 0 shut, 1 gaping
static void eyes(V c, float r, const Face &f, float spread = .38f) {
    bool blink = std::fmod(T + c.x * .007f, 2.9f) < .1f && f.open < 1.2f && f.open > .6f;
    for (float k : {-1.f, 1.f}) {
        V e = c + V{k * r * spread, -r * .08f};
        if (blink || f.open < .2f) bend(e + V{-r * .18f, 0}, e + V{0, r * .13f}, e + V{r * .18f, 0}, r * .04f, INK);
        else {
            oval(e, r * .22f, r * .22f * f.open, WHITE, 3);
            oval(e + f.look * (r * .1f), r * .1f, r * .11f * min(1.f, f.open), INK);
            oval(e + f.look * (r * .1f) + V{-r * .035f, -r * .04f}, r * .033f, r * .033f, WHITE);
        }
        float top = -r * .23f * max(.7f, f.open) - r * .14f;
        line(e + V{-r * .2f, top + k * f.brow * r * .14f}, e + V{r * .2f, top - k * f.brow * r * .14f}, r * .06f, r * .045f, INK);
    }
}
static void mouth(V m, float r, const Face &f) {
    if (f.mouth > .15f) oval(m, r * .14f + r * .08f * f.mouth, r * .24f * f.mouth, DARK, 3);
    else bend(m + V{-r * .24f, -f.smile * r * .06f}, m + V{0, f.smile * r * .2f}, m + V{r * .24f, -f.smile * r * .06f}, r * .05f, DARK);
}
static void fist(V c, float s) {
    oval(c, 19 * s, 18 * s, SKIN, 3);
    for (int i = -1; i <= 1; i++) oval(c + V{i * 10.f, 10} * s, 6.5f * s, 9 * s, SKIN, 2);
}

// The baby's head at `c` of radius `r`; `cry` opens the mouth, `l` and `right` are how open each eye is.
static void baby_head(V c, float r, float cry, float l, float right, V look = {0, 0}) {
    for (float k : {-1.f, 1.f}) oval(c + V{k * r, r * .05f}, r * .17f, r * .22f, SKIN, 4);
    blob({c + V{0, -1.0f} * r, c + V{.86f, -.66f} * r, c + V{1.05f, .2f} * r, c + V{.7f, .88f} * r, c + V{0, 1.04f} * r, c + V{-.7f, .88f} * r,
          c + V{-1.05f, .2f} * r, c + V{-.86f, -.66f} * r}, mix(SKIN, RED, .28f * cry), 5);
    bend(c + V{-.04f, -1.0f} * r, c + V{.3f, -1.42f} * r, c + V{.36f, -1.1f} * r, r * .04f, HAIR);
    bend(c + V{.36f, -1.1f} * r, c + V{.34f, -.98f} * r, c + V{.22f, -1.08f} * r, r * .035f, HAIR);
    for (float k : {-1.f, 1.f}) {
        float open = k < 0 ? l : right;
        V e = c + V{k * .42f, -.3f - .08f * cry} * r;
        oval(c + V{k * .66f, .1f - .2f * cry} * r, r * .2f, r * .13f, RED, 0, .24f);
        if (cry > .4f) {
            line(e + V{-k * .2f, 0} * r, e + V{k * .16f, -.12f} * r, r * .045f, r * .03f, INK);
            line(e + V{-k * .2f, 0} * r, e + V{k * .18f, .07f} * r, r * .045f, r * .03f, INK);
            float u = std::fmod(T * 1.6f + (k > 0 ? .5f : 0), 1.f);
            V d = e + V{k * (.34f + .5f * u), -.05f - .5f * u + 1.3f * u * u} * r;
            oval(d, r * .055f, r * .075f, rgb(0x9fd8f4), 2.5f, 1 - u * u);
        } else if (open < .15f) bend(e + V{-r * .18f, 0}, e + V{0, r * .14f}, e + V{r * .18f, 0}, r * .035f, INK);
        else {
            oval(e, r * .19f, r * .21f * open, WHITE, 3.5f);
            oval(e + look * (r * .07f), r * .12f, r * .13f * open, INK);
            oval(e + look * (r * .07f) + V{-.04f, -.05f * open} * r, r * .038f, r * .038f, WHITE);
        }
        bend(e + V{-.2f, -.27f + .1f * cry * -k} * r, e + V{0, -.36f} * r, e + V{.2f, -.27f + .1f * cry * k} * r, r * .025f, HAIR);
    }
    oval(c + V{0, -.02f - .24f * cry} * r, r * .11f, r * .08f, mix(SKIN, RED, .3f), 3);
    if (cry > .15f) {
        float wob = 1 + .04f * std::sin(T * 31);
        V m = c + V{0, .34f} * r;
        oval(m, r * .64f * cry * wob, r * .52f * cry / wob, DARK, 6);
        oval(m + V{0, .28f * cry} * r, r * .4f * cry, r * .2f * cry, CORAL);
        oval(m + V{0, -.14f * cry} * r, r * .06f * cry, r * .12f * cry * (1 + .3f * std::sin(T * 23)), CORAL);
        oval(m + V{0, -.43f * cry / wob} * r, r * .26f * cry, r * .055f * cry, CREAM);
    } else bend(c + V{-.16f, .32f} * r, c + V{0, .44f} * r, c + V{.16f, .32f} * r, r * .035f, DARK);
}

// The cradle with its foot at `f`; the baby's head shows above the near side.
static void cradle(V f, float s, float cry, float l, float right, V look = {0, 0}) {
    auto P = [&](float x, float y) { return f + V{x, y} * s; };
    oval(f + V{0, 6}, 250 * s, 30 * s, INK, 0, .3f);
    arc(P(0, -150), 230 * s, 150 * s, .25f * PI, .75f * PI, 15 * s, WOOD);
    blob({P(-215, -250), P(-150, -330), P(0, -300), P(150, -330), P(215, -250), P(150, -100), P(-150, -100)}, mix(WOOD, INK, .25f), 4);
    blob({P(-95, -240), P(-60, -285), P(60, -285), P(95, -240), P(80, -200), P(-80, -200)}, MINT, 3.5f);
    baby_head(P(0, -310), 112 * s, cry, l, right, look);
    blob({P(-215, -240), P(-90, -212), P(0, -222), P(90, -212), P(215, -240), P(160, -82), P(0, -60), P(-160, -82)}, WOOD, 4.5f);
    for (float k : {-1.f, 1.f}) oval(P(k * 62, -232), 24 * s, 17 * s, SKIN, 3);
    for (int i = -2; i <= 2; i++) oval(P(i * 66.f, -130), 9 * s, 9 * s, CREAM, 2);
}

enum Kind { MOTHER, FATHER, BURGLAR, POLICE, GRAN, BALD, BAKER, LANKY };
struct Pose {
    float lean = 0;                     // how far the chest goes to the right of the hips
    V foot[2]{{-45, 0}, {45, 0}};
    V hand[2]{{-105, -190}, {105, -190}};
    float crouch = 0;
    bool cap = true;                    // the father's nightcap, the officer's cap
    float blown = 0;                    // hair and cap streaming: -1 to the left, 1 to the right
    bool night = false;                 // the burglar in his nightcap
};
struct Held { V left, right, head; };
/* A grown-up standing at `f`: `kind` gives the build, the clothes, and the head. Hands come back in stage units. */
static Held person(Kind kind, V f, float s, const Pose &p, const Face &fc) {
    static const float leg[8] = {180, 125, 90, 215, 100, 170, 140, 250}, body[8] = {190, 165, 135, 175, 140, 170, 210, 150},
                       wide[8] = {62, 92, 100, 48, 74, 66, 118, 44}, head[8] = {62, 66, 68, 58, 66, 62, 70, 54};
    static const C cloth[8] = {MINT, BLUE, CREAM, NAVY, rgb(0x9a5a96), rgb(0xd9a23c), rgb(0xf0c8c0), rgb(0x5f9a58)};
    auto P = [&](V q) { return f + q * s; };
    float w = wide[kind], r = head[kind] * s;
    oval(f + V{0, 4 * s}, (w + 40) * s, 17 * s, INK, 0, .3f);
    V hip = P({0, -leg[kind] + p.crouch}), chest = hip + V{p.lean, -body[kind] * .8f} * s;
    for (int k = 0; k < 2; k++) {
        float side = k ? 1.f : -1.f;
        V ft = P(p.foot[k]), h = hip + V{side * 28, 0} * s;
        V knee = joint(h, ft + V{0, -16 * s}, leg[kind] * .52f * s, -side * .6f);
        C c = kind == FATHER ? CREAM : kind == MOTHER || kind == GRAN || kind == BAKER ? SKIN : kind >= BALD ? cloth[kind] : IRON;
        line(h, knee, 26 * s, 19 * s, c, 3);
        line(knee, ft + V{0, -16 * s}, 19 * s, 13 * s, c, 3);
        oval(ft + V{side * 14, -13} * s, 36 * s, 17 * s, kind == MOTHER ? CORAL : kind == FATHER ? HAIR : kind == GRAN ? MINT : kind == BALD ? CORAL : kind == BAKER ? TEAL : kind == LANKY ? CREAM : IRON, 3.5f);
    }
    std::vector<V> trunk = {chest + V{-w * .75f, -34} * s, chest + V{0, -50} * s, chest + V{w * .75f, -34} * s, hip + V{w, -20} * s,
                            hip + V{w * .9f, 26} * s, hip + V{0, 38} * s, hip + V{-w * .9f, 26} * s, hip + V{-w, -20} * s};
    if (kind == MOTHER || kind == GRAN || kind == BAKER) trunk[3] = hip + V{52, -26} * s, trunk[4] = hip + V{112, 100} * s, trunk[5] = hip + V{0, 116} * s, trunk[6] = hip + V{-112, 100} * s, trunk[7] = hip + V{-52, -26} * s;
    blob(trunk, cloth[kind], 4.5f);
    if (kind == BURGLAR)
        for (int i = 0; i < 4; i++) {
            float y = -20.f + 34 * i, half = w * (.72f + .07f * i);
            line(mix(chest, hip, i / 4.f) + V{-half, y * .25f} * s, mix(chest, hip, i / 4.f) + V{half, y * .25f} * s, 8 * s, 8 * s, IRON);
        }
    if (kind == POLICE)
        for (int i = 0; i < 3; i++) oval(mix(chest, hip, i * .36f) + V{0, -6} * s, 9 * s, 9 * s, rgb(0xffc65c), 2.5f);
    if (kind == BALD)
        for (int i = 0; i < 14; i++) oval(mix(chest, hip, (i / 3) * .22f) + V{-36.f + (i % 3) * 36, -6} * s, 7 * s, 7 * s, CREAM);
    if (kind == LANKY)
        for (float x : {-22.f, 0.f, 22.f}) line(chest + V{x, -30} * s, hip + V{x * 1.3f, 24} * s, 4 * s, 4 * s, CREAM);
    V hands[2] = {P(p.hand[0]), P(p.hand[1])};
    V neck = chest + V{p.lean * .15f, -54} * s;
    V hd = neck + V{p.lean * .1f * s, -r * .8f};
    line(neck + V{0, 14 * s}, hd + V{0, r * .5f}, 21 * s, 21 * s, SKIN, 3);
    float b = p.blown, fl = std::sin(T * 29) * .12f * std::fabs(b);
    if (kind == MOTHER) {  // the loose bun and its strands
        oval(hd + V{.95f * b, -.82f} * r, r * .55f, r * .5f, HAIR, 4);
        oval(hd + V{.25f * b, -.12f} * r, r * 1.16f, r * 1.1f, HAIR, 4);
        for (int i = 0; i < 3; i++) {
            V a = hd + V{(b ? (b > 0 ? .7f : -.7f) : -.9f), -.5f + .4f * i} * r;
            bend(a, a + V{.8f * b - .2f, -.1f + fl} * r, a + V{1.7f * b - .15f, .2f - fl} * r, 5 * s, HAIR);
        }
    }
    blob({hd + V{0, -1.0f} * r, hd + V{.86f, -.6f} * r, hd + V{.96f, .2f} * r, hd + V{.6f, .86f} * r, hd + V{0, 1.02f} * r, hd + V{-.6f, .86f} * r,
          hd + V{-.96f, .2f} * r, hd + V{-.86f, -.6f} * r}, SKIN, 4);
    for (float k : {-1.f, 1.f}) oval(hd + V{k * .58f, .34f} * r, r * .18f, r * .12f, RED, 0, .26f);
    if (kind == BURGLAR) {
        blob({hd + V{-1.02f, -.36f} * r, hd + V{0, -.42f} * r, hd + V{1.02f, -.36f} * r, hd + V{.9f, .16f} * r, hd + V{0, .06f} * r, hd + V{-.9f, .16f} * r}, IRON, 2);
        for (int i = 0; i < 30; i++) oval(hd + V{(hash(float(i), 81) - .5f) * 1.2f, .6f + .3f * hash(float(i), 82)} * r, r * .018f, r * .018f, INK, 0, .45f);
    }
    eyes(hd + V{0, -.02f * r}, r, fc);
    oval(hd + V{0, .28f} * r, r * .15f, r * .14f, mix(SKIN, RED, .25f), 2.5f);
    mouth(hd + V{0, .66f} * r, r, fc);
    if (kind == MOTHER) blob({hd + V{-1.0f, -.35f} * r, hd + V{-.6f, -1.1f} * r, hd + V{.5f, -1.12f} * r, hd + V{1.0f, -.4f} * r, hd + V{.3f, -.72f} * r, hd + V{-.4f, -.66f} * r}, HAIR, 3);
    if (kind == FATHER) {
        for (float k : {-1.f, 1.f}) blob({hd + V{0, .44f} * r, hd + V{k * .55f, .4f} * r, hd + V{k * .82f, .66f} * r, hd + V{k * .3f, .62f} * r}, HAIR, 2.5f);
        V tip = hd + (p.cap ? V{1.45f + .4f * b, -1.0f + fl} : V{3.2f * b, -2.6f}) * r;
        V base = p.cap ? hd + V{0, -.62f} * r : tip + V{-1.2f * b, .4f} * r;
        blob({base + V{-.95f, .05f} * r, base + V{-.3f, -.75f} * r, tip, base + V{.6f, -.35f} * r, base + V{.95f, .02f} * r}, CORAL, 4);
        oval(tip, r * .22f, r * .22f, CREAM, 3);
    }
    if (kind == BURGLAR) {
        C c = p.night ? CORAL : TEAL;
        V tip = p.night ? hd + V{1.4f, -.9f} * r : hd + V{.1f, -1.55f} * r;
        blob({hd + V{-1.02f, -.46f} * r, hd + V{-.55f, -1.2f} * r, tip, hd + V{.7f, -1.12f} * r, hd + V{1.02f, -.46f} * r, hd + V{0, -.62f} * r}, c, 4);
        oval(tip, r * .2f, r * .2f, CREAM, 3);
    }
    if (kind == POLICE) {
        for (float k : {-1.f, 1.f}) bend(hd + V{0, .48f} * r, hd + V{k * .7f, .7f} * r, hd + V{k * 1.15f, .28f} * r, 9 * s, HAIR);
        if (p.cap) {
            blob({hd + V{-.9f, -.62f} * r, hd + V{-1.02f, -1.35f} * r, hd + V{0, -1.55f} * r, hd + V{1.02f, -1.35f} * r, hd + V{.9f, -.62f} * r}, NAVY, 4);
            line(hd + V{-.95f, -.62f} * r, hd + V{.95f, -.62f} * r, 11 * s, 11 * s, IRON, 2.5f);
            oval(hd + V{0, -1.08f} * r, r * .2f, r * .22f, rgb(0xffc65c), 2.5f);
        }
    }
    if (kind == GRAN) {  // curlers
        for (int i = 0; i < 5; i++) {
            V c = hd + unit(PI * (1.15f + .175f * i)) * (r * 1.02f);
            oval(c, r * .3f, r * .25f, rgb(0xf08ab0), 3);
            oval(c, r * .1f, r * .1f, CREAM);
        }
    }
    if (kind == BALD) {  // round glasses and two tufts
        for (float k : {-1.f, 1.f}) {
            oval(hd + V{k * .98f, -.2f} * r, r * .24f, r * .3f, CREAM, 3);
            arc(hd + V{k * .38f, -.1f} * r, r * .3f, r * .3f, 0, 2 * PI, 3 * s, INK);
        }
    }
    if (kind == BAKER) {  // a sleep mask pushed up, and a braid
        blob({hd + V{-1.0f, -.45f} * r, hd + V{-.5f, -1.15f} * r, hd + V{.5f, -1.15f} * r, hd + V{1.0f, -.45f} * r, hd + V{0, -.8f} * r}, HAIR, 3);
        for (float k : {-1.f, 1.f}) oval(hd + V{k * .36f, -.82f} * r, r * .34f, r * .24f, TEAL, 3.5f);
        for (int i = 0; i < 4; i++) oval(hd + V{1.0f + .06f * i, .05f + .34f * i} * r, r * .22f, r * .2f, HAIR, 3);
    }
    if (kind == LANKY) {  // a long pointed nightcap
        V tip = hd + V{-1.6f, -1.5f} * r;
        blob({hd + V{-.95f, -.55f} * r, hd + V{-.5f, -1.3f} * r, tip, hd + V{.3f, -1.5f} * r, hd + V{.96f, -.55f} * r, hd + V{0, -.72f} * r}, cloth[LANKY], 4);
        oval(tip, r * .24f, r * .24f, rgb(0xffc65c), 3);
    }
    for (int k = 0; k < 2; k++) {
        float side = k ? 1.f : -1.f;
        V sh = chest + V{side * w * .68f, -18} * s, el = joint(sh, hands[k], (kind == BURGLAR ? 74 : 96) * s, -side * .7f);
        line(sh, el, 22 * s, 17 * s, cloth[kind], 3.5f);
        line(el, hands[k], 17 * s, 12 * s, cloth[kind], 3.5f);
        fist(hands[k], s);
    }
    return {hands[0], hands[1], hd};
}

// Someone who has dropped asleep where they stood: a body along the floor at `f`, head to the side `dir`.
static void sleeper(Kind kind, V f, float dir) {
    float breathe = std::sin(T * 2.4f + dir) * 7;
    C c = kind == MOTHER ? MINT : BLUE;
    oval(f + V{0, 8}, 250, 30, INK, 0, .3f);
    for (float k : {-1.f, 1.f}) oval(f + V{-dir * 200, -16 + k * 14}, 40, 19, kind == MOTHER ? CORAL : HAIR, 3.5f);
    blob({f + V{-dir * 180, -40}, f + V{-dir * 60, -120 - breathe}, f + V{dir * 80, -105 - breathe}, f + V{dir * 110, -20}, f + V{-dir * 30, 0}, f + V{-dir * 175, -4}}, c, 4.5f);
    V hd = f + V{dir * 165, -72};
    if (kind == MOTHER) oval(hd + V{dir * 34, -26}, 76, 70, HAIR, 4);
    oval(hd, 62, 60, SKIN, 4);
    for (float k : {-1.f, 1.f}) bend(hd + V{k * 26 - 14, -8}, hd + V{k * 26, 4}, hd + V{k * 26 + 14, -8}, 3.5f, INK);
    oval(hd + V{0, 16}, 10, 9, mix(SKIN, RED, .25f), 2.5f);
    oval(hd + V{0, 36}, 9, 6 + breathe * .5f, DARK, 2.5f);
    if (kind == FATHER) {
        for (float k : {-1.f, 1.f}) blob({hd + V{0, 24}, hd + V{k * 36, 22}, hd + V{k * 52, 40}, hd + V{k * 20, 37}}, HAIR, 2);
        blob({hd + V{-50, -36}, hd + V{0, -76}, hd + V{dir * 112, -20}, hd + V{40, -44}}, CORAL, 4);
        oval(hd + V{dir * 112, -20}, 16, 16, CREAM, 3);
    }
    bend(f + V{dir * 40, -80}, f + V{dir * 120, 0}, f + V{dir * 215, -12}, 15, c);
    fist(f + V{dir * 222, -14}, 1);
}

// The nursery: striped wall, the window with the sky of `day` (0 night, 1 morning), a shelf, a lamp, and the floor.
static void room(float day) {
    fill(mix(mix(WALL, NIGHT, .42f), WALL, day * .6f), mix(mix(WALL, TEAL, .2f), WALL, day));
    for (int i = -6; i < 16; i++) box(i * 150.f, -900, i * 150.f + 52, 1500, mix(CREAM, WALL, .5f), 0, .16f);
    box(640, 420, 1000, 900, mix(NIGHT, rgb(0xffd98a), day), 7);
    if (day < .5f) {
        for (int i = 0; i < 16; i++) oval({660 + 320 * hash(float(i), 3), 440 + 420 * hash(float(i), 4)}, 4, 4, CREAM, 0, (1 - 2 * day) * (.5f + .4f * std::sin(T * 3 + i)));
        oval({910, 520}, 46, 46, CREAM, 0, 1 - 2 * day);
    }
    oval({820, 1000 - 440 * day}, 70 * day, 70 * day, rgb(0xfff0a8), 0, day);
    line({820, 420}, {820, 900}, 8, 8, CREAM, 2);
    line({640, 660}, {1000, 660}, 8, 8, CREAM, 2);
    if (T > 2.15f) {  // the pane the third howl cracked
        float g = ease(2.15f, 2.3f);
        V hit{748, 565};
        static const V kink[5] = {{722, 500}, {790, 512}, {784, 622}, {706, 604}, {690, 548}};
        static const V edge[5] = {{690, 424}, {814, 470}, {808, 656}, {646, 640}, {646, 520}};
        for (int i = 0; i < 5; i++) {
            V mid = mix(hit, kink[i], g);
            line(hit, mid, 3, 2.5f, CREAM, 0, .9f);
            line(mid, mix(mid, edge[i], g), 2.5f, 1, CREAM, 0, .9f);
        }
    }
    float sway = 10 * std::sin(T * 1.7f);
    for (float k : {-1.f, 1.f}) {
        float x = 820 + k * 200;
        blob({V{x - 55, 390}, V{x + 55, 390}, V{x + 30 + k * sway, 660}, V{x + 58 + sway, 935}, V{x - 50 + sway, 935}, V{x - 30, 660}}, CORAL, 4);
    }
    line({560, 390}, {1080, 390}, 11, 11, WOOD, 3);
    box(20, 700, 320, 730, WOOD, 4);
    box(75, 620, 135, 698, TEAL, 3.5f);
    oval({215, 662}, 38, 38, CORAL, 3.5f);
    glow({170, 300}, 420, rgb(0xffd070), .38f * (1 - day) * (1 + .05f * std::sin(T * 9)));
    line({170, -900}, {170, 250}, 5, 5, IRON);
    poly({{105, 320}, {140, 240}, {200, 240}, {235, 320}}, CORAL, 4);
    oval({170, 330}, 34, 20, CREAM);
    box(-900, 1500, 2000, 3000, mix(rgb(0x7a4a3a), NIGHT, .25f * (1 - day)), 4);
    for (int i = 0; i < 6; i++) line({-900, 1545.f + i * i * 16}, {2000, 1545.f + i * i * 16}, 3, 3, INK, 0, .35f);
    oval({540, 1590}, 430, 90, mix(TEAL, NIGHT, .2f), 3);
    if (T >= 10.4f) {  // his sack, dropped empty under the window
        V k{860, 1515};
        blob({k + V{-95, 8}, k + V{-60, -28}, k + V{10, -36}, k + V{70, -14}, k + V{105, -40}, k + V{122, 2}, k + V{80, 16}, k + V{-20, 24}}, rgb(0xa8905c), 4.5f);
        line(k + V{70, -30}, k + V{82, 8}, 5, 5, HAIR);
    }
}
// Strokes of noise flying out to both sides of `c`, stronger with `k`.
static void din(V c, float k, float r0) {
    for (int i = 0; i < 3; i++) {
        float u = std::fmod(T * 2.3f + i / 3.f, 1.f), r = r0 + 260 * u;
        for (float side : {0.f, PI})
            for (float a : {-.42f, 0.f, .42f}) {
                V d = unit(side + a);
                line(c + d * r, c + d * (r + 30 + 45 * k), 3 + 7 * k, 1.5f, CREAM, 0, (1 - u) * min(1.f, k + .2f));
            }
    }
}
// Very near: the open mouth, and two parents blown back by it.
static void wail() {
    float again = ease(1.15f, 1.35f), shake = std::sin(T * 47) * (5 + 6 * again);
    cam(540 + shake, 960, 1.0f + .06f * ease(0, 3.2f) + .05f * pulse(1.15f, .4f) + .06f * pulse(2.15f, .4f));
    room(0);
    float out = 30 * ease(0, .5f) + 80 * again + 45 * ease(2.15f, 2.35f);
    Pose mum, dad;
    mum.lean = -55 - out * .4f, mum.blown = -1, mum.hand[0] = {-200, -500 - out * .3f}, mum.hand[1] = {110, -470 - out * .5f};
    dad.lean = 55 + out * .4f, dad.blown = 1, dad.cap = again < .5f, dad.hand[0] = {-110, -430 - out * .5f}, dad.hand[1] = {190, -440 - out * .3f};
    Face shocked{1.3f, -.5f, .55f + .3f * again, 0, {.9f, .7f}}, shocked2 = shocked;
    shocked2.look = {-.9f, .7f};
    person(MOTHER, {300 - out * .6f, 1100}, 1.3f, mum, shocked);
    if (!dad.cap) {  // the cap takes off
        float u = ease(1.15f, 2.4f);
        V t{830 + 260 * u, 520 - 420 * u + 200 * u * u};
        blob({t + unit(u * 7) * 90, t + unit(u * 7 + 2.3f) * 70, t + unit(u * 7 + 4.2f) * 75}, CORAL, 4);
    }
    Pose d2 = dad;
    person(FATHER, {780 + out * .5f, 1030}, 1.3f, d2, shocked2);
    din({540, 1420}, .9f, 360);
    baby_head({540, 1360 + 6 * std::sin(T * 11)}, 315 + 30 * again + 18 * ease(2.15f, 2.35f), 1.0f + .06f * again, 0, 0);
}
// Each noise the house makes at it: a song, a drum, the officer's trumpet. The mouth grows with every one.
static void noises() {
    int step = T < 4.6f ? 0 : T < 6.0f ? 1 : 2;
    float shake = std::sin(T * 43) * (3 + 3 * step);
    cam(540 + shake, step == 2 ? 1040 : 1080, step == 0 ? 1.12f : step == 1 ? 1.08f : 1.02f);
    room(0);
    float beat = std::fabs(std::sin(T * PI / .35f));
    Pose mum, dad;
    Face fm{.1f, -.4f, .5f + .5f * beat, 0}, fd{.1f, -.4f, .4f + .6f * (1 - beat), 0};
    mum.lean = 14 * std::sin(T * 5), mum.hand[0] = {-150, -330 - 40 * beat}, mum.hand[1] = {110, -330 - 40 * (1 - beat)};
    dad.lean = -14 * std::sin(T * 5), dad.hand[0] = {-110, -330 - 40 * (1 - beat)}, dad.hand[1] = {140, -330 - 40 * beat};
    if (step >= 1) {
        fd = {1.1f, .4f, .2f, 0, {-.8f, .3f}};
        dad.lean = 0, dad.hand[0] = {-95, -215 - 120 * beat}, dad.hand[1] = {25, -215 - 120 * (1 - beat)};
    }
    if (step == 2) {  // the officer at the window, cheeks full
        Pose o;
        o.hand[0] = {-120, -395}, o.hand[1] = {-35, -390};
        Held h = person(POLICE, {730, 1500}, 1.42f, o, {.12f, -.5f, 0, 0});
        V mouthpiece = h.head + V{-22, 44}, bell{400 + 30 * std::sin(T * 9), 640};
        line(mouthpiece, bell, 9, 15, rgb(0xffc65c), 3.5f);
        poly({bell + V{6, -20}, bell + V{-78, -78}, bell + V{-96, 26}, bell + V{-4, 14}}, rgb(0xffc65c), 4);
        line(mix(mouthpiece, bell, .5f), mix(mouthpiece, bell, .5f) + V{6 * std::sin(T * 12), 90}, 8, 14, RED, 3);
        for (float k : {-1.f, 1.f}) oval(h.head + V{k * 58, 28}, 25, 23, mix(SKIN, RED, .3f), 0, .75f);
        fist(h.left, 1.05f);
    }
    person(MOTHER, {195, 1500}, 1.1f, mum, fm);
    Held d = person(FATHER, {885, 1520}, 1.15f, dad, fd);
    if (step >= 1) {  // the drum
        V c{825, 1310};
        box(c.x - 100, c.y, c.x + 100, c.y + 105, RED, 4);
        for (int i = 0; i < 5; i++) line({c.x - 100 + i * 50.f, c.y + 8}, {c.x - 75 + i * 50.f, c.y + 100}, 4, 4, CREAM);
        oval(c, 100, 28, CREAM, 4);
        line(d.left, {c.x - 40, c.y - 6 - 90 * (1 - beat)}, 8, 8, WOOD, 3);
        line(d.right, {c.x + 40, c.y - 6 - 90 * beat}, 8, 8, WOOD, 3);
        fist(d.left, 1.1f), fist(d.right, 1.1f);
    }
    for (int i = 0; i < 4 + 2 * step; i++) {
        float u = std::fmod(T * .8f + i * .37f, 1.f);
        note({(i % 2 ? 250.f : 820.f) + 70 * std::sin(u * 7 + i), 900 - 420 * u}, .8f + .25f * step, 1 - u);
    }
    float cry = .72f + .14f * step + .05f * beat;
    din({540, 1200}, .5f + .2f * step, 170 + 30 * step);
    cradle({540, 1560}, 1.12f + .1f * step, cry, 0, 0);
}
// Outside, a lit window that shakes with the noise, and somebody small on the wall below it: tip, tip, tip.
static void outside() {
    float u = ease(7.4f, 9.5f), peek = ease(9.6f, 10.1f);
    cam(mix(500.f, 570.f, ease(7.4f, 10.4f)), 1050, mix(1.12f, 1.24f, ease(7.4f, 10.4f)));
    fill(NIGHT, rgb(0x2f6a78));
    for (int i = 0; i < 60; i++) oval({hash(float(i), 1) * 1200 - 60, hash(float(i), 2) * 900}, 3, 3, CREAM, 0, .3f + .3f * std::sin(T * 3 + i));
    glow({190, 420}, 190, CREAM, .2f);
    oval({190, 420}, 62, 62, CREAM);
    box(300, 250, 1400, 2200, rgb(0x8a5a66), 5);
    for (float y = 300; y < 2000; y += 64)
        for (float x = 320 + std::fmod(y, 128.f); x < 1300; x += 170) line({x, y}, {x + 105, y}, 3, 3, INK, 0, .25f);
    float sh = 6 * std::sin(T * 40);
    glow({820 + sh, 790}, 420, rgb(0xffd070), .35f);
    box(650 + sh, 560, 990 + sh, 1000, rgb(0xffd98a), 8);
    baby_head({820 + sh, 888}, 105, 1.0f, 0, 0);
    line({820 + sh, 560}, {820 + sh, 800}, 7, 7, WOOD, 2);
    box(600, 1000, 1040, 1045, rgb(0xd8b090), 4);
    for (int i = 0; i < 3; i++) {
        float k = std::fmod(T * 1.3f + i * .33f, 1.f);
        note({700 - 260 * k, 720 - 200 * k + 30 * std::sin(k * 8 + i)}, .9f, 1 - k);
    }
    box(-200, 1070, 610, 2300, rgb(0x4c4560), 4);
    for (float y = 1140; y < 2000; y += 66)
        for (float x = -180 + std::fmod(y, 132.f); x < 520; x += 170) line({x, y}, {x + 100, y}, 3, 3, INK, 0, .3f);
    box(-200, 1040, 620, 1085, rgb(0xd8b090), 4);
    float ph = (T - 7.55f) * PI / .7f, lift = u < 1 ? std::fabs(std::sin(ph)) : 0;
    float dive = ease(9.75f, 10.38f);
    V f{mix(mix(130.f, 490.f, u), 840.f, dive), mix(1040 - 26 * lift, 1330.f, dive * dive) - 170 * std::sin(dive * PI)};
    Pose p;
    p.crouch = 14 - 14 * lift, p.lean = 18 + 40 * peek;
    p.foot[0] = {-40, -60 * max(0.f, std::sin(ph)) * (u < 1)}, p.foot[1] = {40, -60 * max(0.f, -std::sin(ph)) * (u < 1)};
    p.hand[0] = {-135, -285}, p.hand[1] = {140, -270};
    Face fc{1, -.1f, 0, .6f, {.9f, std::fmod(T, 1.4f) < .7f ? -.6f : .1f}};
    V sack = f + V{-150, -170};
    if (dive < .6f) blob({sack + V{0, -90}, sack + V{34, -50}, sack + V{80, 30}, sack + V{40, 90}, sack + V{-60, 80}, sack + V{-75, 10}, sack + V{-20, -55}}, rgb(0xa8905c), 4.5f);
    person(BURGLAR, f, 1.15f, p, fc);
    if (dive > .35f) {  // inside the window now: the sill and the wall hide what is below
        box(640, 1045, 1100, 1700, rgb(0x8a5a66), 0);
        box(600, 1000, 1040, 1045, rgb(0xd8b090), 4);
    }
    pop("tip", 7.55f, {200, 1180}, 1.0f);
    pop("tip", 8.25f, {330, 1220}, 1.0f);
    pop("tip", 8.95f, {440, 1180}, 1.0f);
}
static void candlestick(V base, float s) {
    line(base, base + V{0, -95} * s, 13 * s, 10 * s, rgb(0xd9d4c8), 3.5f);
    oval(base, 42 * s, 14 * s, rgb(0xd9d4c8), 3.5f);
    oval(base + V{0, -55} * s, 21 * s, 9 * s, rgb(0xd9d4c8), 3);
    box(base.x - 11 * s, base.y - 150 * s, base.x + 11 * s, base.y - 95 * s, CREAM, 3);
}
// The house has dropped where it stood. He has the candlestick; the baby draws breath; he puts it back, so softly.
static void freeze() {
    float near_ = ease(10.4f, 11.0f);
    cam(mix(540.f, 530.f, near_), mix(1180.f, 1150.f, near_), mix(1.02f, 1.13f, ease(10.4f, 13.8f)));
    room(0);
    sleeper(MOTHER, {300, 1690}, -1);
    float breath = ease(10.8f, 11.7f) * (1 - ease(12.9f, 13.6f)), back = ease(12.0f, 13.1f), jump = pulse(11.0f, .45f);
    Pose p;
    p.crouch = 24 * jump + 10;
    p.lean = -30 * back;
    float hush = ease(13.0f, 13.3f);
    p.hand[0] = T < 13.35f ? mix(V{-110, -215 - 40 * jump}, V{-150, -340}, back) : mix(V{-150, -340}, V{-120, -180}, ease(13.35f, 13.6f));
    p.hand[1] = mix(V{105, -250 - 30 * jump}, V{1.25f * p.lean + 3, -230}, hush);
    V f{660 - 24 * jump, 1520 - 40 * jump};
    Face fc{1.2f + .25f * breath, -.6f * breath, T > 13.2f ? 0.f : .3f * breath, T > 13.2f ? .5f : 0, {-1, .5f - .7f * back * (1 - ease(13.1f, 13.4f))}};
    Held h = person(BURGLAR, f, 1.15f, p, fc);
    box(400, 1146, 560, 1172, CREAM, 4);  // the little shelf it came from
    for (float x : {425.f, 535.f}) poly({{x - 12, 1172}, {x + 12, 1172}, {x, 1225}}, CREAM, 3.5f);
    candlestick(T < 13.35f ? mix(h.left + V{0, 50}, V{486, 1146}, ease(12.8f, 13.3f)) : V{486, 1146}, 1.0f);
    if (T < 13.35f) fist(h.left, 1.15f);
    if (hush > .7f) line(h.right + V{0, -9}, h.right + V{-2, -52}, 9, 8, SKIN, 2.5f);
    if (T > 13.2f) pop("shh", 13.25f, h.head + V{-30, -190}, .8f, .8f);
    sleeper(FATHER, {720, 1730}, 1);
    cradle({250, 1520}, 1.1f, .39f * breath, 1.0f, 1.0f, {1, -.3f});
    pop("zz", 10.45f, {60, 1590}, .9f, 1.1f);
    pop("zz", 11.2f, {880, 1620}, .9f, 1.1f);
    pop("zz", 12.6f, {60, 1590}, .9f, 1.1f);
}
// Tip, tip, tip round the cradle, and the mouth closes.
static void tiptoe() {
    cam(540, 1150, 1.14f);
    room(0);
    float u = ease(14.0f, 16.1f), ph = (T - 14.1f) * PI / .7f, lift = std::fabs(std::sin(ph)) * (u < 1);
    Pose p;
    p.crouch = 16 - 20 * lift, p.lean = -24;
    p.foot[0] = {-40, -70 * max(0.f, std::sin(ph)) * (u < 1)}, p.foot[1] = {40, -70 * max(0.f, -std::sin(ph)) * (u < 1)};
    p.hand[0] = {-140, -260 - 30 * lift}, p.hand[1] = {145, -255 - 30 * (1 - lift)};
    V f{mix(930.f, 190.f, u), 1430 - 30 * lift};
    person(BURGLAR, f, 1.1f, p, {1, -.1f, 0, .5f, {T < 15.2f ? .7f : .2f, .9f}});
    cradle({560, 1700}, 1.05f, 0, 1, 1, {(f.x - 560) / 400, -.6f});
    pop("tip", 14.2f, {800, 1570}, .95f);
    pop("tip", 14.9f, {560, 1640}, .95f);
    pop("tip", 15.6f, {120, 1570}, .95f);
}
// Held close: one eye closes, then the other.
static void eyelids(float l, float r, V look) {
    cam(540, 960, 1.0f + .06f * ease(16.1f, 18.2f));
    fill(mix(CREAM, WOOD, .3f), mix(CREAM, WOOD, .12f));  // the flat sheet under it
    glow({170, 300}, 520, rgb(0xffd070), .3f);
    baby_head({540, 1040 + 8 * std::sin(T * 2.2f)}, 350, 0, l, r, look);
    blob({V{330, 1400}, V{540, 1430}, V{750, 1400}, V{860, 1620}, V{800, 2100}, V{280, 2100}, V{220, 1620}}, MINT, 6);
    for (float k : {-1.f, 1.f}) {
        line({540 + k * 230, 1520}, {540 + k * 390, 1400}, 80, 58, MINT, 6);
        oval({540 + k * 410, 1370}, 70, 64, SKIN, 5);
    }
    for (int i = 0; i < 4; i++) oval({540, 1520.f + i * 110}, 17, 17, CREAM, 3);
}
static void asleep() {
    float l = 1 - ease(16.6f, 17.0f), r = 1 - ease(17.4f, 17.8f);
    eyelids(l, r, {0, .3f + .3f * ease(16.2f, 17.0f)});
}
// He creeps for the window.
static void leaving() {
    cam(620, 1080, 1.2f);
    room(0);
    float u = ease(18.3f, 19.2f), ph = (T - 18.3f) * PI / .45f, lift = std::fabs(std::sin(ph)) * (u < 1);
    Pose p;
    p.crouch = 16 - 16 * lift, p.lean = 26;
    p.foot[0] = {-40, -60 * max(0.f, std::sin(ph)) * (u < 1)}, p.foot[1] = {40, -60 * max(0.f, -std::sin(ph)) * (u < 1)};
    bool heard = T > 19.3f;
    if (heard) p.foot[1] = {90, -150};
    p.hand[0] = {-135, -275}, p.hand[1] = {135, -310};
    person(BURGLAR, {mix(520.f, 760.f, u), 1500 - 20 * lift}, 1.15f, p, {heard ? 1.4f : 1.f, heard ? -.7f : 0, heard ? .5f : 0, heard ? 0.f : .6f, {heard ? -1.f : 1.f, heard ? .5f : 0.f}});
    cradle({260, 1560}, 1.0f, 0, 0, 0);
    pop("tip", 18.35f, {640, 1590}, .9f);
    pop("tip", 18.85f, {780, 1620}, .9f);
}
static void one_eye() { eyelids(ease(19.75f, 19.95f), 0, {1, 0}); }
// So he walks until it is light.
static void until_light() {
    cam(540, 1150, 1.12f);
    float day = ease(20.7f, 22.5f);
    room(day);
    float ph = (T - 20.5f) * PI / .55f, x = 540 + 360 * std::cos((T - 20.5f) * 2.6f), tired = ease(20.9f, 22.3f);
    Pose p;
    p.crouch = 14 + 20 * tired, p.lean = std::sin((T - 20.5f) * 2.6f) > 0 ? -24.f : 24.f;
    p.foot[0] = {-40, -55 * max(0.f, std::sin(ph))}, p.foot[1] = {40, -55 * max(0.f, -std::sin(ph))};
    p.hand[0] = {-135, -250 + 90 * tired}, p.hand[1] = {140, -245 + 90 * tired};
    cradle({540, 1500}, 1.1f, 0, 0, 0);
    person(BURGLAR, {x, 1760}, 1.1f, p, {1 - .5f * tired, .5f * tired, .3f * tired, 0, {0, -.5f}});
}
// Morning. The officer lifts his handcuffs, they clink, and every finger goes to every lip.
static void morning() {
    cam(540, 1150, mix(1.08f, 1.16f, ease(22.5f, 24.6f)));
    room(1);
    float lift = ease(22.6f, 23.0f), hush = ease(23.35f, 23.55f);
    float jig = T > 23.0f && T < 23.4f ? 14 * std::sin(T * 40) : 0;
    Pose o;
    o.hand[0] = hush > 0 ? mix(V{-150, -500}, V{-60, -205}, hush) : mix(V{-105, -250}, V{-150, -500}, lift);
    o.hand[1] = mix(V{100, -250}, V{14, -385}, hush);
    Held h = person(POLICE, {850, 1520}, 1.08f, o, {1.0f + .4f * hush, hush > .5f ? -.8f : .3f, hush > .5f ? .0f : .4f * lift, 0, {-1, .3f}});
    for (float k : {0.f, 1.f}) {
        V c = h.left + V{k * 34 - 6 + jig * (k ? 1 : -1), 62 + k * 16};
        arc(c, 26, 28, 0, 2 * PI, 7, rgb(0xd9d4c8));
    }
    line(h.left, h.left + V{4, 36}, 4, 4, IRON);
    auto finger = [&](V hand, float k) {
        if (hush > .7f) line(hand + V{0, -8} * k, hand + V{-2, -48} * k, 8 * k, 7 * k, SKIN, 2.5f);
    };
    finger(h.right, 1.08f);
    auto shush = [&](Kind kind, V f, float s, float headh) {
        Pose p;
        p.hand[1] = hush > 0 ? mix(V{105, -190}, V{8, -headh}, hush) : V{105, -190};
        Held g = person(kind, f, s, p, {hush > 0 ? 1.1f : .7f, hush > 0 ? -.6f : 0, hush > 0 ? .2f : 0, 0, {hush > 0 ? 1.f : -.4f, .1f}});
        finger(g.right, s);
    };
    shush(MOTHER, {170, 1530}, 1.05f, 362);
    shush(FATHER, {410, 1470}, 1.0f, 290);
    shush(BURGLAR, {640, 1570}, 1.05f, 232);
    cradle({280, 1700}, .85f, 0, 0, 0);
    pop("shh", 23.45f, {150, 700}, 1.1f, 1.1f);
    pop("shh", 23.6f, {420, 790}, .9f, 1.0f);
}
static void pram(V f, float s, C hood, int babies) {
    for (float k : {-1.f, 1.f}) {
        V w = f + V{k * 52, -24} * s;
        arc(w, 22 * s, 22 * s, 0, 2 * PI, 6 * s, IRON);
    }
    for (int i = 0; i < babies; i++) {
        V b = f + V{-20.f + 58.f * i - 14.f * (babies - 1), -128} * s;
        oval(b, 31 * s, 29 * s, SKIN, 3);
        oval(b + V{0, 12} * s, 8 * s, (7 + 4 * std::sin(T * 7 + i * 3 + f.x)) * s, DARK, 2);
        for (float k : {-1.f, 1.f}) bend(b + V{k * 11 - 6, -4} * s, b + V{k * 11, -9} * s, b + V{k * 11 + 6, -4} * s, 2.5f * s, INK);
    }
    blob({f + V{-82, -112} * s, f + V{0, -96} * s, f + V{82, -112} * s, f + V{56, -48} * s, f + V{-56, -48} * s}, hood, 4);
    blob({f + V{86, -108} * s, f + V{88, -168} * s, f + V{50, -192} * s, f + V{18, -176} * s, f + V{52, -150} * s, f + V{58, -108} * s}, mix(hood, INK, .2f), 4);
    for (float k : {-1.f, 1.f})
        for (int i = 0; i < 4; i++) line(f + V{k * 52, -24} * s, f + V{k * 52, -24} * s + unit(i * PI / 2 + f.x * .02f) * (20 * s), 3 * s, 3 * s, IRON);
}
// His own door at night, and down the whole street the parents with prams; the officer last, with twins.
static void queue_() {
    float out = ease(24.9f, 27.0f), walk = ease(27.2f, 30.0f);
    float z = mix(1.3f, 1.0f, out);
    cam(mix(850.f, 540.f, out), 1540 - 580 / z, z);
    fill(NIGHT, rgb(0x2f6a78));
    for (int i = 0; i < 60; i++) oval({hash(float(i), 1) * 1200 - 60, hash(float(i), 2) * 900}, 3, 3, CREAM, 0, .3f + .3f * std::sin(T * 3 + i));
    oval({150, 640}, 50, 50, CREAM);
    for (int i = 0; i < 5; i++) {
        float x = i * 190.f - 60, hh = 300 + 190 * hash(float(i), 5);
        box(x, 1240 - hh, x + 175, 1240, mix(rgb(0x8a5a66), NIGHT, .5f), 3);
        poly({{x - 14, 1240 - hh}, {x + 88, 1140 - hh}, {x + 190, 1240 - hh}}, mix(rgb(0x8a5a66), NIGHT, .7f), 3);
        box(x + 60, 1290 - hh, x + 110, 1350 - hh, i % 2 ? rgb(0xffd98a) : mix(NIGHT, TEAL, .5f), 3);
    }
    box(-600, 1240, 1700, 2600, mix(rgb(0x55607a), NIGHT, .35f), 4);
    for (int i = 0; i < 70; i++) oval({hash(float(i), 71) * 1500 - 200, 1290 + 690 * hash(float(i), 72)}, 46, 13, rgb(0x55607a), 0, .5f);
    box(800, 640, 1300, 1240, rgb(0x8a5a66), 5);
    box(850, 760, 1010, 1240, mix(rgb(0xffd98a), WOOD, .1f), 6);
    glow({930, 1040}, 380, rgb(0xffd070), .5f);
    // his striped shirt, pegged to a line beside the door
    bend({420, 830}, {760, 925}, {1120, 815}, 5, CREAM);
    float sw = 9 * std::sin(T * 2);
    V sh{690, 878};
    for (float k : {-1.f, 1.f}) {
        line(sh + V{k * 62, 22}, sh + V{k * 122 + sw, 96}, 27, 20, CREAM, 4);
        for (float t : {.45f, .75f}) {
            V c = mix(sh + V{k * 62, 22}, sh + V{k * 122 + sw, 96}, t);
            line(c + V{-19, 13 * k}, c + V{19, -13 * k}, 6, 6, IRON);
        }
    }
    poly({sh + V{-74, 0}, sh + V{-24, 0}, sh + V{0, 24}, sh + V{24, 0}, sh + V{74, 0}, sh + V{66 + sw, 176}, sh + V{-66 + sw, 176}}, CREAM, 4);
    for (int i = 0; i < 4; i++) line(sh + V{-62 + sw * i / 4, 52.f + 32 * i}, sh + V{62 + sw * i / 4, 52.f + 32 * i}, 8, 8, IRON);
    for (float k : {-58.f, 58.f}) box(sh.x + k - 9, sh.y - 26, sh.x + k + 9, sh.y + 14, WOOD, 3);
    Pose b;
    b.night = true, b.hand[0] = {-130, -180}, b.hand[1] = {100, -190};
    float yawn = pulse(25.1f, 1.0f);
    bool sees = T > 26.2f;
    b.hand[0] = {-112, -180}, b.hand[1] = {86, -190};
    person(BURGLAR, {850 - 20 * ease(24.6f, 25.0f), 1530}, 1.22f, b, {sees ? 1.35f : .5f, sees ? -.6f : .2f, sees ? .4f : yawn, 0, {-1, 0}});
    struct Who { float x, y, s; Kind kind; C hood; int babies; };
    static const Who row[5] = {{665, 1640, .9f, BAKER, TEAL, 1}, {512, 1515, .84f, BALD, CORAL, 1}, {372, 1405, .78f, GRAN, MINT, 1},
                               {240, 1310, .68f, LANKY, rgb(0x9a5a96), 1}, {105, 1480, 1.3f, POLICE, rgb(0xffc65c), 2}};
    std::function<void()> twins;
    for (int i = 4; i >= 0; i--) {  // the far end first, so each stands behind the one nearer the door
        const Who &w = row[i];
        float rock = 7 * std::sin(T * 6 + i * 2), step = walk * 30 * (1 - .1f * i);
        V f{w.x - 20 + step, w.y};
        Pose p;
        p.cap = true, p.lean = 8;
        p.hand[0] = {-70, -180}, p.hand[1] = {62 + rock * .5f, -168};
        bool turns = i == 4 && T > 28.4f && T < 29.6f;
        Held h = person(w.kind, f, w.s, p, {turns ? 1.3f : .6f, turns ? -.6f : -.45f, turns ? .3f : 0, turns ? 0 : .2f, {turns ? -1.f : .9f, turns ? 0 : .1f}});
        V pf = f + V{(w.babies > 1 ? 80 : 68) * w.s + rock, 16};
        auto wheel = [w, h, pf] {
            line(h.right, pf + V{-70, -106} * w.s, 6, 6, IRON, 2);
            pram(pf, w.s * .72f, w.hood, w.babies);
            fist(h.right, w.s);
        };
        if (w.kind == POLICE) twins = wheel;  // in front of whoever stands before him
        else wheel();
    }
    twins();
}

static void film() {
    if (T < 3.2f) wail();
    else if (T < 7.4f) noises();
    else if (T < 10.4f) outside();
    else if (T < 14.0f) freeze();
    else if (T < 16.2f) tiptoe();
    else if (T < 18.3f) asleep();
    else if (T < 19.6f) leaving();
    else if (T < 20.5f) one_eye();
    else if (T < 22.5f) until_light();
    else if (T < 24.6f) morning();
    else queue_();
}

int main(int argc, char **argv) {
    T = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    film();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float g = (hash(float(x / 3), float(y / 3)) - .5f) * .03f;  // paper grain
            float dx = (x - 540) / 1100.f, dy = (y - 900) / 1500.f, v = 1 - .28f * (dx * dx + dy * dy);
            out[(y * W + x) * 3] = (unsigned char)(clamp01(c.r * v + g) * 255);
            out[(y * W + x) * 3 + 1] = (unsigned char)(clamp01(c.g * v * .99f + g) * 255);
            out[(y * W + x) * 3 + 2] = (unsigned char)(clamp01(c.b * v * .98f + g) * 255);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
