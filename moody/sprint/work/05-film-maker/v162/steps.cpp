// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V162, "The steps behind him": our own flat gouache painter. Usage: steps FRAME, writes one 1080x1920 RGB frame at
// 30 fps. A long thin man is followed home by tapping; at his door the eyes in the dark come lower and lower, and are
// a very small old woman. Each shot has its own stage in screen units at zoom 1; `CX`, `CY`, `Z` are the camera.
#include "prims.inc"

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd6302b), SKIN = rgb(0xe8a47c), AMBER = rgb(0xffc65c),
               WOOD = rgb(0x8a5636), IRON = rgb(0x2b2a40), MOSS = rgb(0x5c7a4a), NIGHT = rgb(0x151a38), BRICK = rgb(0x5a3a58),
               HAIR = rgb(0x3a2420), PLUM = rgb(0x8a4f86), TEAL = rgb(0x2a8d8a), OCHRE = rgb(0xc99a45), BLUE = rgb(0x3f5aa0);

static void cam(V c, float z) { CX = c.x, CY = c.y, Z = z; }
static float ease(float a, float b) { return smooth(a, b, T); }
static float pulse(float a, float len_) { float u = (T - a) / len_; return u < 0 || u > 1 ? 0 : std::sin(u * PI); }
static void sky(C top, C low, float y0 = 0, float y1 = 1500) {
    for (int y = 0; y < H; y++) {
        float wy = (y - 960) / Z + CY;
        std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, mix(top, low, smooth(y0, y1, wy)));
    }
}
static void glow(V c, float r, C col, float a) {
    for (int i = 6; i >= 1; i--) oval(c, r * i / 6, r * i / 6, col, 0, a / 6);
}

// The times her stick strikes, in film seconds; the sound and the rings on screen both follow them.
static const float TAPS[] = {.35f, 1.55f, 2.45f, 5.0f, 7.9f, 9.0f, 9.5f, 10.0f, 10.5f,
                             11.2f, 11.45f, 11.7f, 11.95f, 12.2f, 12.45f, 12.7f, 12.95f, 13.2f, 13.45f,
                             14.2f, 15.1f, 16.0f, 17.8f, 18.5f, 24.3f, 24.9f};
// A knock on the cobbles at `p` for every tap between `from` and `to`: a flat ripple and short sparks flying up.
static void rings(V p, float from, float to, float s = 1) {
    for (float t0 : TAPS) {
        float u = (T - t0) / .42f;
        if (t0 < from || t0 >= to || u < 0 || u >= 1) continue;
        float r = (40 + 120 * u) * s;
        for (int i = 0; i < 20; i++) {
            V a = unit(2 * PI * i / 20), b = unit(2 * PI * (i + 1) / 20);
            line(p + V{a.x * r, a.y * r * .3f}, p + V{b.x * r, b.y * r * .3f}, 6 * s, 6 * s, CREAM, 0, (1 - u) * .9f);
        }
        for (int i = 0; i < 5; i++) {
            V d = unit(-PI / 2 + (i - 2) * .55f);
            line(p + d * ((40 + 90 * u) * s), p + d * ((100 + 110 * u - std::abs(i - 2) * 14) * s), 11 * s, 3 * s, CREAM, 0, 1 - u * u);
        }
    }
}
// How hard the latest tap still jolts, 1 at the strike.
static float struck() {
    float k = 0;
    for (float t0 : TAPS)
        if (T >= t0 && T - t0 < .45f) k = max(k, 1 - (T - t0) / .45f);
    return k;
}

static void lamp(V foot, float h, float s = 1, bool post = true) {
    V top = foot + V{0, -h};
    float f = 1 + .05f * std::sin(T * 13 + foot.x) + .03f * std::sin(T * 29);
    glow(top, 330 * s * f, AMBER, .5f);
    oval(foot + V{0, 8}, 230 * s, 46 * s, AMBER, 0, .2f * f);
    if (post) {
        line(foot, top + V{0, 40 * s}, 14 * s, 9 * s, IRON, 2);
        line(foot, foot + V{0, -60 * s}, 24 * s, 18 * s, IRON, 2);
        line(top + V{-40, 110} * s, top + V{40, 110} * s, 6 * s, 6 * s, IRON, 2);
    }
    poly({top + V{-34, -30} * s, top + V{34, -30} * s, top + V{24, 40} * s, top + V{-24, 40} * s}, mix(AMBER, WHITE, .35f), 4);
    poly({top + V{-48, -30} * s, top + V{0, -70} * s, top + V{48, -30} * s}, IRON, 3);
    line(top + V{0, -30 * s}, top + V{0, 40 * s}, 3 * s, 3 * s, IRON);
}
static void stars(float a) {
    for (int i = 0; i < 70; i++) oval({hash(float(i), 1) * 1500 - 200, hash(float(i), 2) * 800}, 3, 3, CREAM, 0, a * (.35f + .35f * std::sin(T * 3 + i)));
}
static void moon(V c, float r) {
    glow(c, r * 3, CREAM, .14f);
    oval(c, r, r, CREAM, 0, .95f);
    oval(c + V{r * .4f, -r * .25f}, r * .9f, r * .9f, mix(NIGHT, BLUE, .25f), 0, .96f);
}
// A row of gabled houses along `base`, shifted by `shift`, each its own height and color.
static void houses(float base, float shift, float dim, float lit = 1) {
    for (int i = -3; i < 9; i++) {
        float x = i * 270.f - std::fmod(shift, 270.f), k = std::floor(shift / 270) + i;
        float h = 260 + 220 * hash(k, 5);
        C wall = mix(mix(BRICK, BLUE, hash(k, 6) * .7f), NIGHT, dim);
        box(x, base - h, x + 250, base, wall, 3);
        poly({{x - 16, base - h}, {x + 125, base - h - 110 - 70 * hash(k, 7)}, {x + 266, base - h}}, mix(wall, NIGHT, .45f), 3);
        box(x + 180, base - h - 100, x + 210, base - h - 30, mix(wall, NIGHT, .3f), 2);
        for (int j = 0; j < 3; j++) {
            float u = std::fmod(T * .3f + j * .33f + hash(k, 8), 1.f);
            oval({x + 195 + 40 * u * u, base - h - 110 - 110 * u}, 10 + 22 * u, 9 + 16 * u, CREAM, 0, .16f * (1 - u));
        }
        for (int r = 0; r < 2; r++)
            for (int c = 0; c < 2; c++) {
                V w{x + 50.f + c * 100, base - h + 50.f + r * 100};
                if (w.y > base - 70) continue;
                bool on = hash(k * 7 + r, float(c)) > .72f;
                box(w.x, w.y, w.x + 50, w.y + 62, on ? mix(AMBER, wall, 1 - lit * .8f) : mix(wall, NIGHT, .55f), 3);
                line({w.x + 25, w.y}, {w.x + 25, w.y + 62}, 2.5f, 2.5f, mix(wall, NIGHT, .6f));
            }
    }
}
static void street(float base, float shift, float dim) {
    box(-700, base, 1800, base + 1100, mix(rgb(0x3b3a5c), NIGHT, dim), 0);
    box(-700, base, 1800, base + 26, mix(rgb(0x77749a), NIGHT, dim), 2);
    for (int i = 0; i < 120; i++) {
        float u = hash(float(i), 71);
        float x = std::fmod(hash(float(i), 72) * 2100 - shift * (.8f + u * .5f), 2100.f);
        if (x < 0) x += 2100;
        oval({x - 500, base + 50 + u * u * 520}, 30 + 40 * u, 8 + 12 * u, mix(rgb(0x55527a), NIGHT, dim), 0, .8f);
    }
}

struct Face { float open = 1, brow = 0, mouth = 0, smile = 0; V look{0, 0}; };  // mouth: 0 shut, 1 gaping
static void eyes(V c, float r, const Face &f, float spread = .36f) {
    bool blink = std::fmod(T + c.x * .007f, 2.7f) < .1f && f.open < 1.2f;
    for (float k : {-1.f, 1.f}) {
        V e = c + V{k * r * spread, -r * .1f};
        if (blink || f.open < .2f) bend(e + V{-r * .18f, 0}, e + V{0, r * .13f}, e + V{r * .18f, 0}, r * .035f, INK);
        else {
            oval(e, r * .25f, r * .25f * f.open, WHITE, 3);
            oval(e + f.look * (r * .12f), r * .1f, r * .11f * min(1.f, f.open), INK);
            oval(e + f.look * (r * .11f) + V{-r * .035f, -r * .04f}, r * .036f, r * .036f, WHITE);
        }
        float top = -r * .25f * max(.7f, f.open) - r * .14f;
        line(e + V{-r * .22f, top + k * f.brow * r * .15f}, e + V{r * .22f, top - k * f.brow * r * .15f}, r * .065f, r * .045f, HAIR);
    }
}
static void mouth(V m, float r, const Face &f) {
    if (f.mouth > .15f) oval(m, r * .12f + r * .05f * f.mouth, r * .2f * f.mouth, rgb(0x6a1c28), 2.5f);
    else bend(m + V{-r * .24f, -f.smile * r * .06f}, m + V{0, f.smile * r * .2f}, m + V{r * .24f, -f.smile * r * .06f}, r * .05f, rgb(0x7a2a30));
}

// The man's head at `c`, `r` wide from ear to middle: hat, long nose, stubble. `hop` lifts the hat off.
static void man_head(V c, float r, const Face &f, float hop = 0) {
    for (float k : {-1.f, 1.f}) oval(c + V{k * r * .98f, 0}, r * .2f, r * .3f, SKIN, 3);
    blob({c + V{-.92f, -.5f} * r, c + V{0, -.95f} * r, c + V{.92f, -.5f} * r, c + V{.9f, .45f} * r, c + V{.45f, 1.18f} * r, c + V{-.45f, 1.18f} * r, c + V{-.9f, .45f} * r}, SKIN, 4);
    for (int i = 0; i < 26; i++) oval(c + V{(hash(float(i), 81) - .5f) * 1.1f, .74f + .36f * hash(float(i), 82)} * r, r * .016f, r * .016f, INK, 0, .4f);
    for (float k : {-1.f, 1.f}) {
        oval(c + V{k * r * .6f, r * .3f}, r * .2f, r * .13f, RED, 0, .2f);
        blob({c + V{k * .9f, -.45f} * r, c + V{k * 1.08f, -.2f} * r, c + V{k * .9f, .28f} * r, c + V{k * .8f, -.2f} * r}, HAIR, 2);
    }
    eyes(c, r, f);
    blob({c + V{-.08f, -.08f} * r, c + V{.1f, -.08f} * r, c + V{.2f, .42f} * r, c + V{.04f, .52f} * r, c + V{-.14f, .4f} * r}, mix(SKIN, RED, .22f), 3);
    mouth(c + V{0, r * .78f}, r, f);
    V h = c + V{0, -r * .55f - hop * r * .7f};
    float tip = .1f + .12f * hop;
    blob({h + V{-.72f, -.1f} * r, h + V{-.64f + tip, -1.35f} * r, h + V{-.1f + tip, -1.2f} * r, h + V{.55f + tip, -1.45f} * r, h + V{.74f, -.1f} * r}, IRON, 4);
    box(h.x - r * .71f, h.y - r * .34f, h.x + r * .72f, h.y - r * .12f, OCHRE, 2);
    blob({h + V{-1.35f, .02f} * r, h + V{-.6f, -.14f} * r, h + V{.6f, -.14f} * r, h + V{1.35f, -.04f} * r, h + V{.8f, .14f} * r, h + V{-.8f, .16f} * r}, IRON, 4);
}

static void shoe(V sole, float dir, float s, float tilt = 0, C c = rgb(0x2a1c20)) {
    V u = unit(tilt * dir);
    auto P = [&](float x, float y) { V q{x * dir, y}; return sole + V{q.x * u.x - q.y * u.y, q.x * u.y + q.y * u.x} * s; };
    blob({P(-24, -40), P(10, -44), P(22, -22), P(78, -24), P(88, -6), P(70, 2), P(-24, 2)}, c, 3);
}
static void fist(V c, float s) {
    oval(c, 17 * s, 16 * s, SKIN, 3);
    for (int i = -1; i <= 1; i++) oval(c + V{i * 9.f, 9} * s, 6 * s, 8.5f * s, SKIN, 2);
    line(c + V{-13, -7} * s, c + V{6, -11} * s, 7 * s, 5.5f * s, SKIN, 2);
}
// The red scarf from his neck through the points given, striped toward its end.
static void scarf(V neck, const std::vector<V> &path, float s) {
    V p = neck;
    for (size_t k = 0; k < path.size(); k++) {
        V q = path[k], mid = mix(p, q, .5f) + V{0, (24 * std::sin(T * 4 + k * 2) + 30) * s};
        bend(p, mid, q, 17 * s, rgb(0x701818));
        bend(p, mid, q, 13 * s, RED);
        p = q;
    }
}

struct Pose {
    V hip{0, -330};                  // from the ground point
    float lean = 0;                  // how far the chest goes ahead of the hips
    V foot[2]{{-55, 0}, {55, 0}};    // the soles
    float tilt[2]{0, 0};
    V hand[2]{{-110, -270}, {110, -270}};
    V head{0, 0};                    // moves the head off the neck
    float dir = 1;                   // which way he and his shoes face
};
/* The man, long and thin, standing at `f`: returns his neck and two hands in stage units for what he wears and holds. */
struct Held { V neck, left, right; };
static Held man(V f, float s, const Pose &p, const Face &fc, float hop = 0) {
    auto P = [&](V q) { return f + q * s; };
    oval(f + V{0, 6 * s}, 120 * s, 18 * s, NIGHT, 0, .45f);
    V hip = P(p.hip), chest = hip + V{p.lean, -175} * s;
    for (int k = 0; k < 2; k++) {
        V ft = P(p.foot[k]), h = hip + V{k ? 26.f : -26.f, 0} * s;
        V knee = joint(h, ft + V{0, -30 * s}, 168 * s, -.75f * p.dir * (k ? 1.f : .85f));
        line(h, knee, 27 * s, 19 * s, rgb(0x46405e), 3);
        line(knee, ft + V{0, -30 * s}, 19 * s, 12 * s, rgb(0x46405e), 3);
        shoe(ft, p.dir, s, p.tilt[k]);
    }
    blob({chest + V{-66, -22} * s, chest + V{0, -48} * s, chest + V{66, -22} * s, hip + V{56, -30} * s, hip + V{92 - p.lean * .3f, 80} * s,
          hip + V{0, 62} * s, hip + V{-92 - p.lean * .3f, 80} * s, hip + V{-56, -30} * s}, MOSS, 4);
    line(chest + V{0, -20} * s, hip + V{0, 56} * s, 2.5f * s, 2.5f * s, mix(MOSS, INK, .5f));
    for (int i = 0; i < 3; i++) oval(chest + V{16, 10.f + 52 * i} * s, 8 * s, 8 * s, OCHRE, 2.5f);
    V hands[2] = {P(p.hand[0]), P(p.hand[1])};
    for (int k = 0; k < 2; k++) {
        V sh = chest + V{k ? 56.f : -56.f, -12} * s, el = joint(sh, hands[k], 112 * s, k ? -.7f : .7f);
        line(sh, el, 24 * s, 18 * s, MOSS, 3.5f);
        line(el, hands[k], 18 * s, 13 * s, MOSS, 3.5f);
        fist(hands[k], s * 1.1f);
    }
    V neck = chest + V{p.lean * .15f * s, -52 * s};
    V hd = neck + (p.head + V{0, -74}) * s;
    line(neck, hd + V{0, 40 * s}, 22 * s, 22 * s, SKIN, 3);
    man_head(hd, 72 * s, fc, hop);
    line(neck + V{-44, 4} * s, neck + V{44, 4} * s, 25 * s, 25 * s, rgb(0x701818));
    line(neck + V{-42, 2} * s, neck + V{42, 2} * s, 21 * s, 21 * s, RED);
    return {neck, hands[0], hands[1]};
}

// A lantern hanging from `hook`, lit or dead; a dead one smokes.
static void lantern(V hook, float s, float lit) {
    float a = PI / 2 + .12f * std::sin(T * 4 + hook.x * .01f);
    V c = hook + unit(a) * (30 * s);
    line(hook, c, 3 * s, 3 * s, INK);
    if (lit > 0) glow(c + V{0, 30 * s}, 120 * s, AMBER, .4f * lit);
    box(c.x - 24 * s, c.y, c.x + 24 * s, c.y + 56 * s, mix(rgb(0x596080), mix(AMBER, WHITE, .3f), lit), 3.5f);
    line(c + V{0, 4 * s}, c + V{0, 52 * s}, 3 * s, 3 * s, IRON);
    box(c.x - 32 * s, c.y - 12 * s, c.x + 32 * s, c.y + 2 * s, IRON, 3);
    box(c.x - 29 * s, c.y + 54 * s, c.x + 29 * s, c.y + 66 * s, IRON, 3);
    if (lit <= 0)
        for (int i = 0; i < 4; i++) {
            float u = std::fmod(T * .6f + i * .25f, 1.f);
            oval(c + V{14 * std::sin(u * 8 + i), -20 - 90 * u} * s, (6 + 12 * u) * s, (6 + 12 * u) * s, CREAM, 0, .35f * (1 - u));
        }
}

// The old woman, half his height, standing at `f`: stick in the hand at her right, lantern in the one at her left.
static void woman(V f, float s, const Face &fc, float lit, V stick_tip, V hold, bool holding = true) {
    auto P = [&](float x, float y) { return f + V{x, y} * s; };
    oval(f + V{0, 4 * s}, 90 * s, 15 * s, NIGHT, 0, .45f);
    for (float k : {-1.f, 1.f}) shoe(P(k * 30, 0), k, .62f * s);
    blob({P(-42, -200), P(42, -200), P(86, -28), P(0, -16), P(-86, -28)}, rgb(0x46628c), 4);
    for (int i = 0; i < 9; i++) oval(P(-52.f + (i % 5) * 26 + (i / 5) * 13, -100.f + (i / 5) * 40), 5 * s, 5 * s, CREAM, 0, .7f);
    blob({P(-62, -186), P(0, -238), P(62, -186), P(40, -140), P(0, -108), P(-40, -140)}, PLUM, 4);
    V hr = holding ? hold : P(92, -150), hl = P(-96, -130);
    V sh = P(48, -186), el = joint(sh, hr, 56 * s, -.6f);
    line(stick_tip, hr + (hr - stick_tip) * .12f, 6 * s, 8 * s, WOOD, 3);
    line(sh, el, 18 * s, 15 * s, PLUM, 3);
    line(el, hr, 15 * s, 10 * s, PLUM, 3);
    fist(hr, .85f * s);
    V shl = P(-48, -186), ell = joint(shl, hl, 52 * s, .6f);
    line(shl, ell, 18 * s, 15 * s, PLUM, 3);
    line(ell, hl, 15 * s, 10 * s, PLUM, 3);
    lantern(hl + V{0, 8 * s}, s, lit);
    fist(hl, .85f * s);
    V hd = P(fc.look.x * 8, -286);
    float r = 62 * s;
    oval(hd + V{0, -.95f * r}, r * .5f, r * .44f, rgb(0xe6e4ee), 3.5f);
    oval(hd + V{0, -.1f * r}, r * 1.08f, r * 1.02f, rgb(0xe6e4ee), 3.5f);
    blob({hd + V{-.86f, -.3f} * r, hd + V{0, -.6f} * r, hd + V{.86f, -.3f} * r, hd + V{.8f, .5f} * r, hd + V{0, 1.0f} * r, hd + V{-.8f, .5f} * r}, SKIN, 3.5f);
    for (float k : {-1.f, 1.f}) oval(hd + V{k * .55f, .38f} * r, r * .2f, r * .13f, RED, 0, .28f);
    eyes(hd + V{0, .08f * r}, r, fc, .38f);
    for (float k : {-1.f, 1.f})
        for (int i = 0; i < 16; i++) {
            V c = hd + V{k * .38f * r, -.02f * r};
            line(c + unit(2 * PI * i / 16) * (.31f * r), c + unit(2 * PI * (i + 1) / 16) * (.31f * r), 2.6f * s, 2.6f * s, OCHRE);
        }
    line(hd + V{-.09f, -.04f} * r, hd + V{.09f, -.04f} * r, 2.6f * s, 2.6f * s, OCHRE);
    oval(hd + V{0, .33f} * r, r * .15f, r * .13f, mix(SKIN, RED, .25f), 2.5f);
    mouth(hd + V{0, .66f} * r, r, fc);
}

// One of those who came after her: a body, a face, a hat of its kind, a dead lantern, and a hand on the coat ahead.
static void follower(V f, float s, int kind, V grab, const Face &fc) {
    static const C coat[5] = {OCHRE, TEAL, rgb(0xb5604a), rgb(0x7a78a8), BLUE};
    static const float tall[5] = {.92f, 1.12f, .8f, 1.0f, 1.22f}, wide[5] = {.9f, .8f, 1.15f, .95f, 1.3f};
    float t = tall[kind], w = wide[kind], step = std::sin(T * 7 + kind * 2);
    auto P = [&](float x, float y) { return f + V{x * w, y * t} * s; };
    oval(f, 70 * s * w, 13 * s, NIGHT, 0, .45f);
    for (float k : {-1.f, 1.f}) {
        V ft = P(k * 26, -max(0.f, k * step) * 14);
        line(P(k * 20, -120), ft + V{0, -20 * s}, 16 * s, 11 * s, IRON, 3);
        shoe(ft, 1, .6f * s);
    }
    blob({P(-40, -250), P(40, -250), P(68, -90), P(0, -80), P(-68, -90)}, coat[kind], 4);
    V hd = P(0, -305);
    float r = 48 * s;
    oval(hd, r, r * 1.05f, SKIN, 3.5f);
    eyes(hd, r, fc);
    oval(hd + V{6 * s, .3f * r}, r * .17f, r * .2f, mix(SKIN, RED, .22f), 2.5f);
    mouth(hd + V{0, .68f} * r, r, fc);
    if (kind == 0) {  // an old man in a flat cap, with a white mustache
        for (float k : {-1.f, 1.f}) blob({hd + V{0, .46f} * r, hd + V{k * .6f, .44f} * r, hd + V{k * .8f, .76f} * r, hd + V{k * .2f, .66f} * r}, WHITE, 2);
        blob({hd + V{-1.1f, -.45f} * r, hd + V{0, -1.3f} * r, hd + V{1.1f, -.75f} * r, hd + V{1.35f, -.45f} * r}, rgb(0x6a5a4a), 3);
    } else if (kind == 1) {  // a tall woman with a feather
        oval(hd + V{0, -.8f} * r, r * 1.3f, r * .34f, PLUM, 3);
        oval(hd + V{0, -1.1f} * r, r * .66f, r * .5f, PLUM, 3);
        bend(hd + V{.3f, -1.3f} * r, hd + V{1.0f, -2.3f} * r, hd + V{1.6f, -1.8f} * r, 8 * s, CREAM);
    } else if (kind == 2) {  // the baker, round and floury
        blob({hd + V{-.8f, -.7f} * r, hd + V{-1.1f, -1.6f} * r, hd + V{0, -1.95f} * r, hd + V{1.1f, -1.6f} * r, hd + V{.8f, -.7f} * r}, CREAM, 3);
    } else if (kind == 3) {  // a bald one in a nightcap
        blob({hd + V{-1.0f, -.6f} * r, hd + V{.2f, -1.6f} * r, hd + V{1.5f, -1.1f} * r, hd + V{1.0f, -.55f} * r}, RED, 3);
        oval(hd + V{1.55f, -1.05f} * r, r * .24f, r * .24f, CREAM, 2.5f);
    } else {  // the policeman
        blob({hd + V{-.95f, -.6f} * r, hd + V{-.7f, -1.65f} * r, hd + V{0, -1.95f} * r, hd + V{.7f, -1.65f} * r, hd + V{.95f, -.6f} * r}, rgb(0x253466), 3.5f);
        oval(hd + V{0, -1.15f} * r, r * .25f, r * .28f, AMBER, 2.5f);
        line(hd + V{-1.1f, -.6f} * r, hd + V{1.1f, -.6f} * r, 9 * s, 9 * s, rgb(0x253466), 2.5f);
        for (int i = 0; i < 3; i++) oval(P(0, -220.f + 44 * i), 9 * s, 9 * s, AMBER, 2);
    }
    V sh = P(30, -235), el = joint(sh, grab, 62 * s, -.5f);
    line(sh, el, 17 * s, 14 * s, coat[kind], 3);
    line(el, grab, 14 * s, 11 * s, coat[kind], 3);
    fist(grab, .75f * s);
    V low = P(-62, -150);
    line(P(-30, -235), low, 17 * s, 11 * s, coat[kind], 3);
    lantern(low, .7f * s, 0);
    fist(low, .7f * s);
}

static void night(float shift, float dim = 0) {
    sky(NIGHT, rgb(0x4a4a86), 100, 1400);
    stars(1);
    moon({870, 300}, 62);
    houses(1430, shift * .4f, .25f + dim);
    street(1430, shift, dim);
}

// Very near: two wide eyes under a hat, and behind him a far light that goes out.
static void close_up() {
    float u = ease(0, 3);
    cam({540, 960}, 1.0f + .07f * u);
    night(100, .25f);
    lamp({980, 1500}, 1080, .9f);
    float lit = 1 - ease(.95f, 1.12f);  // her lantern, far off, blown out
    V far_{150, 1180};
    if (lit > 0) glow(far_, 130, AMBER, lit);
    oval(far_, 24 * (.3f + .7f * lit), 30 * (.3f + .7f * lit), mix(rgb(0x8a86a8), AMBER, lit), 0, lit);
    for (int i = 0; i < 6; i++) {
        float k = (T - 1.0f - i * .08f) / 1.1f;
        if (k > 0 && k < 1) oval(far_ + V{40 * k + 14 * std::sin(k * 9 + i), -150 * k}, 10 + 30 * k, 10 + 30 * k, CREAM, 0, .5f * (1 - k));
    }
    float j = struck();
    V look = key({{0, {0, 0}}, {.35f, {0, 0}}, {.55f, {-1, .1f}}, {1.55f, {-1, .1f}}, {1.75f, {0, 0}}, {2.45f, {0, 0}}, {2.6f, {-1.1f, .2f}}});
    Face f{1.0f + .3f * ease(.35f, .5f) + .12f * j, -.3f - .5f * ease(.35f, .5f), .35f * ease(2.5f, 2.7f), 0, look};
    V c{590, 1080 - 26 * j};
    blob({c + V{-520, 900}, c + V{-330, 430}, c + V{0, 340}, c + V{330, 430}, c + V{520, 900}}, MOSS, 6);
    man_head(c, 300, f, j * .25f);
    line(c + V{-250, 400}, c + V{250, 400}, 80, 80, RED, 5);
    scarf(c + V{-220, 410}, {c + V{-440, 480}, {-160, 1500}}, 2.6f);
    rings({60, 1540}, 0, 3, 1.5f);
}
// He stops with one shoe in the air, and waits.
static void shoe_up() {
    cam({520, 1180}, mix(1.55f, 1.68f, ease(3, 6.2f)));
    night(350);
    lamp({860, 1450}, 760);
    float tap = T >= 5.0f ? 1 - ease(5.6f, 6.0f) : 0;
    float wait = ease(3.1f, 3.45f);
    V up = mix(V{90, 0}, V{150, -185}, wait) + V{3 * std::sin(T * 23) * ease(4.2f, 5), 0};
    Pose p{{-10, -320}, -18 + 8 * tap, {{-45, 0}, up}, {0, -.35f * wait}, {{-175, -400}, {165, -430 - 80 * tap}}};
    Face f{1.15f + .2f * tap, -.5f - .4f * tap, .7f * tap, 0, {-1, T < 4.2f ? 0.f : .4f}};
    Held h = man({500, 1520}, 1.0f, p, f, pulse(5.0f, .5f));
    scarf(h.neck, {h.neck + V{-200, 80}, {-200, 1100}}, 1.1f);
    float drop = std::fmod(T - 3.4f, 1.3f);
    if (T > 3.4f) blob({V{585, 700 + 120 * drop * drop}, V{600, 728 + 120 * drop * drop}, V{585, 742 + 120 * drop * drop}, V{570, 728 + 120 * drop * drop}}, rgb(0x8fc4f0), 2.5f, max(0.f, 1 - drop));
    rings({190, 1520}, 3, 6.2f, 1.1f);
}
static void barrel(V f, float s) {
    oval(f + V{0, 8}, 150 * s, 24 * s, NIGHT, 0, .45f);
    blob({f + V{-105, -250} * s, f + V{105, -250} * s, f + V{140, -125} * s, f + V{105, 0} * s, f + V{-105, 0} * s, f + V{-140, -125} * s}, WOOD, 4);
    for (float x : {-70.f, -24.f, 24.f, 70.f}) bend(f + V{x, -246} * s, f + V{x * 1.32f, -125} * s, f + V{x, -6} * s, 2.5f, mix(WOOD, INK, .4f));
    for (float y : {-205.f, -55.f}) line(f + V{-127, y} * s, f + V{127, y} * s, 10 * s, 10 * s, IRON, 2);
    oval(f + V{0, -250 * s}, 105 * s, 24 * s, mix(WOOD, INK, .5f), 3);
    float u = std::fmod(T * 1.1f, 1.f);
    oval(f + V{20, -250} * s, (10 + 50 * u) * s, (3 + 10 * u) * s, CREAM, 0, .5f * (1 - u));
}
// He turns under the lamp to look back: only a barrel. Then a tap from behind it.
static void look_back() {
    cam({495, 1210}, mix(1.34f, 1.46f, ease(6.2f, 8.6f)));
    night(520);
    lamp({600, 1450}, 850);
    barrel({215, 1540}, 1.0f);
    float turn = ease(6.25f, 6.6f), sigh = ease(6.9f, 7.3f), again = ease(7.95f, 8.1f);
    Pose p{{0, -325 + 20 * sigh * (1 - again)}, -70 * turn + 40 * sigh * (1 - again), {{-70, 0}, {60, 0}}, {0, 0},
           {mix(V{-110, -270}, V{-190, -340}, turn), V{80, -250 + 40 * sigh}}, {-30 * turn, 0}, -1};
    Face f{again > 0 ? 1.4f : 1.2f - 1.05f * sigh, again > 0 ? -.9f : -.5f + .5f * sigh, again > 0 ? .8f : 0, again > 0 ? 0 : sigh,
           {again > 0 ? .9f : -1, again > 0 ? 0.f : .3f}};
    Held h = man({760, 1530}, .98f, p, f, pulse(7.9f, .5f));
    scarf(h.neck, {h.neck + V{-40, 210}, {420, 1500}, {-150, 1440}}, 1.05f);
    rings({195, 1280}, 6.2f, 8.6f, 1.0f);
}
// Tiptoe, and it tiptoes too.
static void tiptoe() {
    cam({520, 1180}, 1.5f);
    float go = (T - 8.6f);
    night(650 + go * 130);
    lamp({1180 - go * 260, 1450}, 760);
    lamp({260 - go * 260, 1450}, 760);
    float ph = (T - 9.0f) * PI * 2;  // one step a tap, twice a second
    float a = std::sin(ph), lift = std::fabs(std::cos(ph));
    Pose p{{0, -350 - 14 * lift}, 46, {{-60 + 100 * a, -18 - 95 * max(0.f, std::cos(ph))}, {20 - 100 * a, -18 - 95 * max(0.f, -std::cos(ph))}}, {.65f, .65f},
           {V{40 + 20 * a, -480}, V{175 - 20 * a, -455}}, {10, 8}};
    Face f{1.1f, -.2f, 0, 0, {T - std::floor(T * 2) / 2 < .2f ? -1.f : .3f, 0}};
    Held h = man({560, 1530}, 1.0f, p, f);
    scarf(h.neck, {h.neck + V{-220, 60}, {-200, 1010}}, 1.1f);
    rings({230, 1545}, 8.6f, 11, .9f);
}
// He runs, and it runs, twice as many steps as his.
static void run_shot() {
    cam({530, 1180}, 1.42f);
    float go = T - 11;
    night(900 + go * 900);
    for (int i = 0; i < 4; i++) lamp({1500 + i * 800 - go * 1100, 1450}, 760);
    float ph = go * 13;
    V ft[2];
    for (int k = 0; k < 2; k++) {
        float q = ph + k * PI;
        ft[k] = {180 * std::cos(q), -max(0.f, std::sin(q)) * 190 - 25};
    }
    Pose p{{-20, -300 - 30 * std::fabs(std::sin(ph))}, 110, {ft[0], ft[1]}, {.2f, .2f},
           {V{40 - 170 * std::cos(ph), -360 - 60 * std::sin(ph)}, V{120 + 150 * std::cos(ph), -420 + 60 * std::sin(ph)}}, {24, 14}};
    Face f{1.3f, -.9f, .9f, 0, {std::fmod(go, 1.2f) < .5f ? -1.f : 1.f, 0}};
    Held h = man({570, 1510}, .98f, p, f, .35f + .15f * std::sin(ph * 2));
    scarf(h.neck, {h.neck + V{-260, -40}, h.neck + V{-460, 30}, {-250, 830}}, 1.1f);
    for (int i = 0; i < 7; i++) {  // wind
        float x = 1200 - std::fmod(go * 1900 + i * 337, 1500.f), y = 620 + 130 * i;
        line({x, y}, {x + 150, y}, 3, 6, CREAM, 0, .35f);
    }
    for (int i = 0; i < 3; i++) oval({420 - 90.f * i - 40 * std::fmod(go * 5, 1.f), 1510.f}, 30.f - 6 * i, 18.f - 3 * i, CREAM, 0, .35f);
    rings({200, 1540}, 11, 13.6f, .8f);
}
// His own door, under its lamp.
static void doorstep() {
    sky(NIGHT, rgb(0x3a3a70), 100, 1400);
    stars(.8f);
    houses(1430, 700, .45f, .35f);
    street(1430, 700, .15f);
    box(640, 120, 1400, 1430, BRICK, 5);
    for (float y = 170; y < 1420; y += 62)
        for (float x = 660 + std::fmod(y, 124.f); x < 1360; x += 160) line({x, y}, {x + 100, y}, 3, 3, mix(BRICK, INK, .3f));
    box(745, 640, 1035, 1430, TEAL, 6);
    for (float x : {815.f, 890.f, 965.f}) line({x, 660}, {x, 1410}, 3, 3, mix(TEAL, INK, .35f));
    oval({780, 1060}, 17, 19, AMBER, 3);
    box(715, 1428, 1070, 1475, rgb(0x77749a), 4);
    lamp({890, 600}, 100, .95f, false);
}
// His furled umbrella from the hand to its `tip`, pale enough to read against the night.
static void umbrella(V hand, V tip) {
    V d = tip - hand, n = V{-d.y, d.x} * (1 / len(d));
    line(hand - d * .2f, tip + d * .1f, 8, 5, CREAM, 2);
    blob({hand + d * .18f + n * 10, hand + d * .45f + n * 40, tip, hand + d * .45f - n * 40, hand + d * .18f - n * 10}, OCHRE, 4);
    line(hand + d * .25f, tip, 3, 3, mix(OCHRE, INK, .4f));
    bend(hand - d * .2f, hand - d * .34f, hand - d * .26f + n * 34, 8, CREAM);
}
// Back to the door, umbrella up; two eyes come out of the dark, and get lower and lower.
static void eyes_come() {
    float u = ease(13.6f, 17.6f);
    cam(mix(V{540, 1090}, V{605, 1190}, u), mix(1.08f, 1.28f, u));
    doorstep();
    float slam = ease(13.6f, 13.9f), sink = ease(15.5f, 17.4f);
    float shake = 5 * std::sin(T * 34);
    Pose p{{20 + 40 * slam, -320 + 55 * sink}, 40 - 10 * sink, {{-70, 0}, {90, 0}}, {0, 0},
           {V{-120 - 10 * slam, -610 + 170 * sink}, V{-40, -390 + 120 * sink}}, {10 + shake * .4f, 0}, -1};
    Face f{1.35f, -.8f, .55f, 0, {-1, -.2f + 1.0f * sink}};
    Held h = man({830, 1465}, .9f, p, f, pulse(13.6f, .5f));
    scarf(h.neck, {h.neck + V{60, 190}, {560, 1420}, {-150, 1500}}, 1.0f);
    V hand = h.left, tip = hand + V{-200 + shake, -150 + 60 * sink};  // the umbrella, shut, raised like a club
    umbrella(hand, tip);
    fist(hand, 1.0f);
    V e = key({{14.0f, {110, 640}}, {14.2f, {120, 660}}, {15.1f, {190, 850}}, {16.0f, {270, 1060}}, {17.4f, {350, 1290}}});
    float near_ = ease(14.0f, 17.4f), there = ease(13.95f, 14.25f);
    float bob = 14 * struck();
    for (float k : {-1.f, 1.f}) {
        V c = e + V{k * (16 + 22 * near_), -bob};
        float r = 10 + 14 * near_;
        glow(c, r * 3.2f, CREAM, .3f * there);
        float shut = std::fmod(T, 1.9f) < .09f ? .12f : 1;
        oval(c, r, r * there * shut, CREAM, 0, there);
        oval(c + V{3, 2}, r * .42f, r * .45f * there * shut, INK, 0, there);
    }
    rings({max(230.f, e.x), 1500}, 13.6f, 17.6f, .9f);
}
// She comes into the light: tiny, a stick, a dead lantern, the end of his scarf, and she looks behind her.
static void meet() {
    float u = ease(17.6f, 22.2f);
    cam(mix(V{645, 1200}, V{655, 1200}, u), mix(1.42f, 1.52f, u));
    doorstep();
    float come = ease(17.6f, 18.5f), behind = ease(19.4f, 19.7f) * (1 - ease(20.6f, 20.9f)), his = ease(19.9f, 20.2f) * (1 - ease(20.9f, 21.2f));
    float soft = ease(21.0f, 21.5f);
    V f{mix(200.f, 405.f, come), 1490 - 16 * std::fabs(std::sin(come * PI * 2))};
    Pose p{{40, -270 - 20 * soft}, mix(-30.f, -80.f, ease(18.0f, 18.6f)), {{-60, 0}, {90, 0}}, {0, 0},
           {mix(V{-200, -280}, V{-90, -200}, soft), V{-10, -250 + 30 * soft}}, {-24 - 14 * his, 6}, -1};
    Face mine{soft > .5f ? .9f : 1.25f, -.7f + .8f * soft, soft > .5f ? 0.f : .4f, soft, {mix(-1.f, -1.3f, his), mix(.9f, -.1f, his)}};
    Held h = man({830, 1465}, .9f, p, mine);
    V hand = h.left, tip = hand + mix(V{-150, -110}, V{-30, 190}, soft);  // the umbrella comes down
    umbrella(hand, tip);
    fist(hand, 1.0f);
    V hold = f + V{96, -168};
    scarf(h.neck, {h.neck + V{10, 230}, {620, 1400}, hold}, .95f);
    float lift_stick = 40 * max(0.f, 1 - std::fabs(T - 18.3f) / .2f);
    Face hers{behind > .5f ? 1.15f : 1, behind > .5f ? -.6f : -.1f, 0, soft, {mix(.8f, -1.4f, behind), mix(-.7f, 0.f, behind)}};
    woman(f, .9f, hers, 0, f + V{150, 4 - lift_stick}, f + V{112, -125 - lift_stick});
    fist(hold, .75f);
    rings(f + V{150, 4}, 17.6f, 19, .7f);
}
// A whole day over the roofs: night, sunrise, noon, dusk, and night again.
static void a_day() {
    float u = clamp01((T - 22.2f) / 1.6f);
    cam({540, 960}, 1.0f);
    float day = smooth(.08f, .24f, u) * (1 - smooth(.76f, .92f, u));
    float rose = pulse(22.3f, .4f) + pulse(23.35f, .4f);
    C top = mix(mix(NIGHT, rgb(0x6fb4ea), day), rgb(0xb0508a), rose * .6f), low = mix(mix(rgb(0x4a4a86), rgb(0xdff2ff), day), rgb(0xffa46a), rose);
    sky(top, low, 100, 1400);
    stars(1 - day);
    V sun{-80 + 1240 * smooth(.08f, .9f, u), 1150 - 780 * std::sin(clamp01((u - .08f) / .82f) * PI)};
    glow(sun, 260, AMBER, .7f);
    oval(sun, 100, 100, rgb(0xffdf6a), 4);
    for (int i = 0; i < 12; i++) line(sun + unit(i * PI / 6 + T) * 130, sun + unit(i * PI / 6 + T) * 180, 9, 4, rgb(0xffdf6a));
    houses(1430, 1200, .25f * (1 - day), 1 - day);
    street(1430, 1200, .1f - .1f * day);
    lamp({860, 1450}, 700);
}
// The corner where the lamps end. He only happens to be passing, and behind her come five more.
static void corner() {
    float walk = ease(27.9f, 30.0f);
    cam(mix(V{730, 1200}, V{562, 1200}, ease(24.6f, 27.0f)) + V{40 * walk, 0}, mix(1.45f, 1.13f, ease(24.6f, 27.0f)));
    sky(NIGHT, rgb(0x4a4a86), 100, 1400);
    stars(1);
    moon({130, 870}, 56);
    houses(1430, 1500 + walk * 120, .3f);
    street(1430, 1500 + walk * 120, .05f);
    lamp({1040 - walk * 130, 1450}, 700);
    float roll = 40 * walk;
    float lead = 1 - ease(24.8f, 25.4f);
    float see = ease(24.45f, 24.7f);
    V mf{870 + roll, 1500};
    float ph = walk * 26;
    Pose p{{0, -325 - 8 * std::fabs(std::sin(ph))}, 8, {{-45 + 40 * std::sin(ph) * (walk > 0), -max(0.f, std::sin(ph)) * 30 * (walk > 0)},
           {50 - 40 * std::sin(ph) * (walk > 0), -max(0.f, -std::sin(ph)) * 30 * (walk > 0)}}, {0, 0}, {V{-60, -250}, V{130, -360}}, {4 * lead, -8 * lead}};
    Face mine{see > 0 ? .95f : .75f, see > 0 ? .1f : -.3f, see > 0 ? 0.f : .25f, see, {see > 0 && walk <= 0 ? -1.f : .6f, see > 0 ? .7f : -.9f}};
    if (see <= 0)  // he whistles at the moon
        for (int i = 0; i < 3; i++) {
            float k = std::fmod(T * .9f + i * .33f, 1.f);
            V n = mf + V{-80 - 130 * k, -640 - 140 * k + 20 * std::sin(k * 9)};
            oval(n, 17, 13, CREAM, 0, 1 - k, -.4f);
            line(n + V{14, -4}, n + V{14, -60}, 4, 4, CREAM, 0, 1 - k);
            line(n + V{14, -60}, n + V{36, -46}, 5, 3, CREAM, 0, 1 - k);
        }
    struct Who { float x, s, from; int kind; };
    static const Who W5[5] = {{605, .9f, 24.9f, 0}, {495, .9f, 25.4f, 1}, {385, .92f, 25.9f, 2}, {272, .9f, 26.4f, 3}, {145, .92f, 26.9f, 4}};
    float her = ease(23.9f, 24.5f);
    V wf{mix(100.f, 718.f, her) + roll, 1500 - 12 * std::fabs(std::sin(her * PI * 3))};
    V coat_end = mf + V{-80, -215};
    V prev_back = wf + V{-55, -130};
    V backs[5], fs[5];
    for (int i = 0; i < 5; i++) {
        float in = ease(W5[i].from - .7f, W5[i].from);
        fs[i] = {mix(-170.f, W5[i].x, in) + roll, 1500};
        backs[i] = fs[i] + V{-38, -150} * W5[i].s;
    }
    for (int i = 4; i >= 0; i--) {
        V ahead = i ? backs[i - 1] : prev_back;
        if (fs[i].x - roll < -160) continue;
        V reach{min(ahead.x, fs[i].x + 130), ahead.y};
        bool arrived = ease(W5[i].from - .7f, W5[i].from) >= 1;
        bool looks = i == 4 && T > 28.3f && T < 29.6f;
        Face f{looks ? 1.35f : 1, looks ? -.8f : -.15f, looks ? .5f : 0, arrived && !looks ? 1.f : 0, {looks ? -1.4f : .8f, looks ? 0.f : -.2f}};
        follower(fs[i], W5[i].s, W5[i].kind, reach, f);
    }
    Held h = man(mf, .9f, p, mine);
    Face hers{1, -.1f, 0, her >= 1 ? 1.f : 0, {1, -.7f}};
    woman(wf, .8f, hers, 0, wf + V{120, 4}, coat_end, her >= 1);
    scarf(h.neck, {h.neck + V{-70, 130}, h.neck + V{-110, 250}}, .8f);
    lantern(h.right + V{0, 12}, 1.15f, 1);
    fist(h.right, 1.0f);
    rings(wf + V{120, 6}, 23.8f, 25.5f, .7f);
    float drift = std::fmod(T * 40, 200.f);
    for (int i = 0; i < 26; i++) oval({std::fmod(hash(float(i), 61) * 1300 + drift, 1300.f) - 100, hash(float(i), 62) * 1900}, 4, 4, CREAM, 0, .25f);
}

static void film() {
    if (T < 3.0f) close_up();
    else if (T < 6.2f) shoe_up();
    else if (T < 8.6f) look_back();
    else if (T < 11.0f) tiptoe();
    else if (T < 13.6f) run_shot();
    else if (T < 17.6f) eyes_come();
    else if (T < 22.2f) meet();
    else if (T < 23.8f) a_day();
    else corner();
}

int main(int argc, char **argv) {
    T = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    film();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float g = (hash(float(x / 3), float(y / 3)) - .5f) * .032f;  // paper grain
            float dx = (x - 540) / 1100.f, dy = (y - 900) / 1500.f, v = 1 - .28f * (dx * dx + dy * dy);
            out[(y * W + x) * 3] = (unsigned char)(clamp01(c.r * v + g) * 255);
            out[(y * W + x) * 3 + 1] = (unsigned char)(clamp01(c.g * v * .99f + g) * 255);
            out[(y * W + x) * 3 + 2] = (unsigned char)(clamp01(c.b * v * .98f + g) * 255);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
