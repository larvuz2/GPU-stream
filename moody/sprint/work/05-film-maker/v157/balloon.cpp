// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V157, "The balloon man who could not land": our own flat gouache painter. Usage: balloon FRAME, writes one
// 1080x1920 RGB frame at 30 fps. Too many balloons hold him above a town; he sinks one step for each he gives away, and
// the woman who takes the last one rises in his place. World units are screen pixels at zoom 1, the ground is at
// y = 3400, `CX`, `CY`, `Z` are the camera, `T` the film second.
#include "prims.inc"

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd5302c), SKIN = rgb(0xe8a47c), MUSTARD = rgb(0xd99a2b),
               BLUE = rgb(0x3b78b8), GREEN = rgb(0x4f9a5c), YELLOW = rgb(0xf4c430), GINGER = rgb(0xb8541f), VIOLET = rgb(0x4a3a6a),
               WOOD = rgb(0x8a5636), IRON = rgb(0x55546a), SLATE = rgb(0x5d6480), TEAL = rgb(0x2a9d8f), HAIR = rgb(0x33232c),
               STONE = rgb(0xb9a58f), ROSE = rgb(0xf0b49c);
static const float GROUND = 3400;

static void cam(V c, float z) { CX = c.x, CY = c.y, Z = z; }
static float ease(float a, float b) { return smooth(a, b, T); }
// A fall that overshoots and settles, from 0 to 1 starting at `t0`.
static float fall(float t0) {
    float s = T - t0;
    if (s <= 0) return 0;
    if (s < .45f) return (s / .45f) * (s / .45f) * 1.05f;
    return 1 + .05f * std::cos((s - .45f) * 12) * std::exp(-(s - .45f) * 5);
}
static float lerpf(float a, float b, float t) { return a + (b - a) * t; }
// A closed hand: a palm with three knuckles round whatever it holds.
static void fist_at(V c) {
    oval(c, 15, 14, SKIN, 3);
    for (int i = -1; i <= 1; i++) oval(c + V{i * 9.f, 7}, 5.5f, 8, SKIN, 2);
    line(c + V{-12, -6}, c + V{6, -9}, 6, 5, SKIN, 2);
}
// The height of his soles: still between gifts, one step down after each.
static float feetY() {
    float y = 900 - 70 * ease(3.9f, 4.9f) + 70 * ease(5.3f, 6.2f);
    y += 750 * fall(8.0f) + 850 * fall(11.7f) + 855 * fall(15.1f);
    if (T < 18.85f) y += 5 * std::sin(T * 2.6f);
    y += 45 * clamp01((T - 18.85f) / .18f);
    return min(y, GROUND);
}

struct Face { float open = 1, smile = 0, brow = 0; V look{0, 0}; };
// Eyes, brows, nose, and mouth on a head of radius `r` at `c`.
static void face(V c, float r, const Face &f, C skin) {
    bool blink = std::fmod(T + c.x * .013f, 3.3f) < .11f;
    for (float k : {-1.f, 1.f}) {
        V e = c + V{k * r * .36f, -r * .12f};
        if (blink || f.open < .2f) bend(e + V{-r * .17f, 0}, e + V{0, -r * .14f}, e + V{r * .17f, 0}, r * .045f, INK);
        else {
            oval(e, r * .18f, r * .2f * f.open, WHITE, 2);
            oval(e + f.look * (r * .07f), r * .095f, r * .105f * f.open, INK);
            oval(e + f.look * (r * .06f) + V{-r * .03f, -r * .04f}, r * .033f, r * .033f, WHITE);
        }
        line(e + V{-r * .2f, -r * .3f + k * f.brow * r * .13f}, e + V{r * .2f, -r * .3f - k * f.brow * r * .13f}, r * .055f, r * .055f, HAIR);
        oval(c + V{k * r * .58f, r * .24f}, r * .17f, r * .11f, RED, 0, .25f);
    }
    bend(c + V{0, -r * .05f}, c + V{r * .2f, r * .22f}, c + V{-r * .02f, r * .24f}, r * .05f, mix(skin, RED, .35f));
    V m = c + V{0, r * .55f};
    if (f.smile > .6f) {
        blob({m + V{-r * .34f, -r * .06f}, m + V{0, 0}, m + V{r * .34f, -r * .06f}, m + V{r * .18f, r * .2f}, m + V{-r * .18f, r * .2f}}, rgb(0x6a1c28), 2.5f);
        line(m + V{-r * .2f, 0}, m + V{r * .2f, 0}, r * .045f, r * .045f, WHITE);
    } else bend(m + V{-r * .24f, 0}, m + V{0, f.smile * r * .3f}, m + V{r * .24f, 0}, r * .055f, rgb(0x7a2a30));
}
static void arm(V sh, V to, float side, C sleeve, float l = 66, float w = 1) {
    V k = joint(sh, to, l, side);
    line(sh, k, 19 * w, 15 * w, sleeve, 3);
    line(k, to, 15 * w, 11 * w, sleeve, 3);
}
static void shoe(V sole, float dir, C c, float s = 1) {
    blob({sole + V{-20 * s, -18 * s}, sole + V{4 * s, -22 * s}, sole + V{34 * dir * s, -14 * s}, sole + V{38 * dir * s, -1}, sole + V{-22 * s, 0}}, c, 3);
}

/* Him: three and a half heads, ginger curls, a small green hat, a mustard jacket. `f` is between his soles, `a` and `b`
   where his left and right hands are (in the picture), `kick` swings his legs. */
static void man(V f, V a, V b, const Face &fc, float kick, float walk = 0, float dir = 1) {
    V hip = f + V{0, -112}, chest = f + V{0, -188}, hd = f + V{0, -270};
    float sw = kick * std::sin(T * 13);
    for (float k : {-1.f, 1.f}) {
        V foot = f + V{k * 26 + sw * k * 42 + walk * k * 34, -std::fabs(sw) * 14 * (k > 0) - max(0.f, walk * k) * 16};
        V knee = joint(hip + V{k * 18, 0}, foot + V{0, -16}, 58, -dir);
        line(hip + V{k * 18, 0}, knee, 21, 16, rgb(0x46557a), 3);
        line(knee, foot + V{0, -18}, 16, 12, rgb(0x46557a), 3);
        line(foot + V{0, -30}, foot + V{0, -16}, 9, 9, RED, 2);  // his socks
        shoe(foot, dir, rgb(0x5a3324));
    }
    blob({chest + V{-46, -20}, chest + V{0, -34}, chest + V{46, -20}, hip + V{52, -10}, hip + V{46, 24}, hip + V{0, 16}, hip + V{-46, 24}, hip + V{-52, -10}}, MUSTARD, 4);
    blob({chest + V{-18, -30}, chest + V{0, 14}, chest + V{18, -30}}, CREAM, 3);
    blob({chest + V{-8, -22}, chest + V{8, -22}, chest + V{12, 20}, chest + V{0, 34}, chest + V{-12, 20}}, TEAL, 2.5f);
    for (int i = 0; i < 2; i++) oval(chest + V{24, 24.f + 26 * i}, 6, 6, WOOD, 2);
    arm(chest + V{-40, -12}, a, a.y < chest.y - 60 ? -.5f : 1, MUSTARD);
    arm(chest + V{40, -12}, b, b.y < chest.y - 60 ? .5f : -1, MUSTARD);
    fist_at(a), fist_at(b);
    for (int i = 0; i < 9; i++) {
        float an = PI * (.82f + i * .17f);
        oval(hd + unit(an) * 50 + V{0, 4}, 19, 19, GINGER, 2.5f);
    }
    oval(hd, 50, 54, SKIN, 3.5f);
    for (float k : {-1.f, 1.f}) oval(hd + V{k * 50, 4}, 11, 15, SKIN, 2.5f);
    for (int i = -1; i <= 1; i++) oval(hd + V{i * 22.f, -44}, 17, 13, GINGER, 2);
    blob({hd + V{-30, -52}, hd + V{-24, -92}, hd + V{20, -96}, hd + V{28, -56}}, GREEN, 3.5f);
    line(hd + V{-48, -52}, hd + V{46, -60}, 7, 7, GREEN, 3);
    face(hd, 50, fc, SKIN);
}
/* Her: a grown woman with a dark bun, earrings, a long red dress, and a teal scarf the wind lifts. `hip` is her seat,
   `foot` where her shoes are, `a` and `b` her hands. */
static void woman(V hip, V foot, V a, V b, const Face &fc, bool sitting, float lean = 0) {
    V chest = hip + V{lean * 40, -96}, hd = chest + V{lean * 34, -96};
    for (float k : {-1.f, 1.f}) {
        V ft = foot + V{k * 15, k * 4};
        if (sitting) {
            V knee = hip + V{-72, 6 + k * 6};
            line(hip + V{0, 6}, knee, 26, 20, RED, 3);
            line(knee, ft + V{0, -14}, 13, 9, SKIN, 2.5f);
        } else line(hip + V{k * 12, 20}, ft + V{0, -14}, 13, 8, SKIN, 2.5f);
        shoe(ft, -1, HAIR, .8f);
    }
    float w = 6 * std::sin(T * 4);
    if (sitting) blob({chest + V{-24, -22}, chest + V{24, -22}, hip + V{38, 16}, hip + V{4, 30}, hip + V{-76, 34}, hip + V{-70, -14}, hip + V{-24, -18}}, RED, 4);
    else {
        V low = mix(hip, foot, .62f);
        blob({chest + V{-24, -22}, chest + V{24, -22}, chest + V{20, 50}, hip + V{34, 6}, low + V{56 + w, 4}, low + V{6, 16}, low + V{-52 + w, 0}, hip + V{-34, 6}, chest + V{-20, 50}}, RED, 4);
    }
    arm(chest + V{-22, -10}, a, 1, RED, 58, .72f);
    arm(chest + V{22, -10}, b, -1, RED, 58, .72f);
    for (V h : {a, b}) oval(h, 10, 9, SKIN, 2.5f);
    line(chest + V{0, -28}, hd + V{0, 30}, 11, 11, SKIN, 2.5f);
    oval(hd + V{8, -42}, 27, 24, HAIR, 3);
    oval(hd + V{0, -8}, 45, 46, HAIR, 3);
    oval(hd, 37, 43, SKIN, 3);
    blob({hd + V{-40, -10}, hd + V{-32, -40}, hd + V{4, -50}, hd + V{38, -30}, hd + V{40, -2}, hd + V{20, -24}, hd + V{-6, -30}}, HAIR, 2.5f);
    face(hd, 38, fc, SKIN);
    bend(hd + V{-10, 21}, hd + V{0, 24}, hd + V{10, 21}, 3, RED);
    for (float k : {-1.f, 1.f}) oval(hd + V{k * 39, 16}, 5, 8, YELLOW, 2);
    V s = chest + V{0, -30};
    line(s + V{-22, 0}, s + V{22, 2}, 10, 10, TEAL, 3);
    V p = s + V{18, 0};
    for (int i = 1; i <= 10; i++) {
        float u = i / 10.f;
        V q = s + V{18 + 116 * u, 24 * u * std::sin(T * 6 - u * 7) - 12 * u};
        line(p, q, 10 - 6 * u, 9.4f - 6 * u, TEAL);
        p = q;
    }
}
static void cup(V c) {
    bend(c + V{14, -20}, c + V{30, -14}, c + V{12, -6}, 4, WHITE);
    poly({c + V{-17, -28}, c + V{17, -28}, c + V{12, 0}, c + V{-12, 0}}, WHITE, 3);
    line(c + V{-14, -28}, c + V{14, -28}, 3.5f, 3.5f, WOOD);
    for (int i = 0; i < 2; i++)
        bend(c + V{-6.f + 12 * i, -36}, c + V{-16 + 12 * i + 12 * std::sin(T * 3 + i), -54}, c + V{-4.f + 12 * i, -72}, 3, WHITE, .65f);
}

static void balloon(V c, V knot, C col, float a = 1) {
    V mid = mix(c + V{0, 84}, knot, .5f) + V{10 * std::sin(T * 2 + c.x * .02f), 0};
    bend(c + V{0, 84}, mid, knot, 2.2f, INK);
    blob({c + V{0, -84}, c + V{62, -52}, c + V{68, 8}, c + V{34, 62}, c + V{0, 82}, c + V{-34, 62}, c + V{-68, 8}, c + V{-62, -52}}, col, 4, a);
    poly({c + V{-10, 92}, c + V{0, 80}, c + V{10, 92}}, col, 2.5f);
    oval(c + V{-28, -36}, 13, 27, WHITE, 0, .55f, .5f);
}

// A figure at a window: a head and shoulders, hands drawn by the caller.
static void neighbor(V c, C shirt, C hair, const Face &f, int kind) {
    blob({c + V{-52, 112}, c + V{-42, 46}, c + V{0, 34}, c + V{42, 46}, c + V{52, 112}}, shirt, 3.5f);
    if (kind == 1) for (float k : {-1.f, 1.f}) oval(c + V{k * 44, 8}, 19, 24, hair, 3);  // pigtails
    oval(c, 38, 41, SKIN, 3);
    if (kind == 0) blob({c + V{-44, -18}, c + V{-20, -52}, c + V{24, -50}, c + V{40, -20}, c + V{62, -14}, c + V{-4, -22}}, hair, 3);
    if (kind == 1) blob({c + V{-40, -6}, c + V{-28, -42}, c + V{10, -46}, c + V{40, -18}, c + V{6, -26}}, hair, 3);
    face(c, 38, f, SKIN);
    if (kind == 2) {  // the baker's tall white hat and mustache
        blob({c + V{-30, -28}, c + V{-52, -70}, c + V{-18, -96}, c + V{20, -98}, c + V{52, -72}, c + V{30, -28}}, WHITE, 3.5f);
        for (float k : {-1.f, 1.f}) blob({c + V{0, 14}, c + V{k * 30, 14}, c + V{k * 44, 30}, c + V{k * 14, 27}}, hair, 2.5f);
    }
}
static void pretzel(V c, float s) {
    C crust = rgb(0xb8742f);
    for (float k : {-1.f, 1.f}) {
        bend(c + V{0, 22} * s, c + V{k * 52, 16} * s, c + V{k * 34, -18} * s, 7 * s, crust);
        bend(c + V{k * 34, -18} * s, c + V{k * 10, -36} * s, c + V{-k * 16, 16} * s, 7 * s, crust);
    }
    for (int i = 0; i < 6; i++) oval(c + V{(hash(float(i), 4) - .5f) * 60, (hash(float(i), 5) - .5f) * 40} * s, 2.5f, 2.5f, WHITE);
}

static void window(V c, float w, float h, float glow) {
    box(c.x - w / 2 - 9, c.y - h / 2 - 9, c.x + w / 2 + 9, c.y + h / 2 + 9, CREAM, 3);
    box(c.x - w / 2, c.y - h / 2, c.x + w / 2, c.y + h / 2, mix(rgb(0x4a5a7a), rgb(0xffd56a), glow), 3);
    line(c + V{0, -h / 2}, c + V{0, h / 2}, 3, 3, CREAM);
    line(c + V{-w / 2, 0}, c + V{w / 2, 0}, 3, 3, CREAM);
}
static void house(float x0, float x1, float top, C wall, C roof, float glow, bool windows = true) {
    box(x0, top, x1, GROUND, wall, 4);
    poly({{x0 - 28, top}, {(x0 + x1) / 2, top - (x1 - x0) * .42f}, {x1 + 28, top}}, roof, 4);
    box(x1 - 34, top, x1, GROUND, mix(wall, VIOLET, .2f), 0, .8f);
    if (windows)
        for (float y = top + 90; y < GROUND - 190; y += 190)
            for (float x = x0 + 75; x < x1 - 50; x += 130) window({x, y}, 62, 86, glow * (hash(x, y) > .3f));
}

// The town under an open sky; `E` is how far the evening has come.
static void pocketed(V f) {
    pretzel(f + V{-27, -128}, .58f);
    poly({f + V{-46, -122}, f + V{-8, -122}, f + V{-11, -96}, f + V{-43, -96}}, mix(MUSTARD, INK, .12f), 2.5f);
}
static void town(float E) {
    for (int y = 0; y < H; y++) {
        float wy = (y - 960) / Z + CY, k = smooth(200, 3200, wy);
        C day = mix(rgb(0x3f8fc4), rgb(0xcfe8ea), k), eve = mix(rgb(0x3a3670), rgb(0xf6a96a), k);
        std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, mix(day, eve, E));
    }
    float high = 1 - smooth(1450, 1900, CY);
    if (high > 0 && Z > .9f) {
        float base = 1500 - (CY - 700) * .22f;
        for (int row = 0; row < 4; row++)
            for (int i = 0; i < 12; i++) {
                float s = .6f + .25f * row, x = std::fmod(i * 117.f * s + row * 53, 1300.f) - 110;
                float y = base + row * 105 + 40 * hash(float(i), row + 3.f);
                C wall = mix(rgb(0xe7c9a0), rgb(0x8fc0d4), .65f - .17f * row), roof = mix(rgb(0xb05a48), rgb(0x8ec4d8), .6f - .17f * row);
                raw({{x, y}, {x + 90 * s, y}, {x + 90 * s, 1940}, {x, 1940}}, wall, high);
                raw({{x - 10 * s, y}, {x + 45 * s, y - 48 * s}, {x + 100 * s, y}}, roof, high);
                if (i % 5 == 2 && row == 1) raw({{x + 36 * s, y}, {x + 45 * s, y - 190}, {x + 54 * s, y}}, mix(SLATE, rgb(0x8ec4d8), .4f), high);
            }
    }
    for (int i = 0; i < 14; i++) {
        float x = std::fmod(hash(float(i), 2) * 2400 + T * 26, 2600.f) - 800, y = 250 + i * 190.f;
        for (int k = 0; k < 4; k++) oval({x + k * 56.f, y - 24 * std::sin((k + .5f) * PI / 4)}, 62, 30, mix(CREAM, ROSE, E), 0, .7f);
    }
    blob({{-900, 2900}, {-300, 2560}, {300, 2760}, {900, 2520}, {1500, 2740}, {2100, 2600}, {2100, 3500}, {-900, 3500}}, mix(rgb(0x8fb3a0), VIOLET, .25f + .2f * E), 0);
    for (int row = 0; row < 3; row++)
        for (int i = 0; i < 17; i++) {
            float x = -800 + i * 165 + row * 61, top = 2830 + row * 170 + 110 * hash(float(i), float(row));
            C wall = mix(mix(rgb(0xe7c9a0), rgb(0xd08a6a), hash(float(i), row + 7.f)), rgb(0x9fc4d4), .5f - .18f * row);
            house(x, x + 138, top, mix(wall, VIOLET, .28f * E), mix(rgb(0xb05a48), rgb(0x8ea6c0), .4f - .15f * row), E, row == 2);
        }
    poly({{-1200, GROUND}, {2400, GROUND}, {2400, 4600}, {-1200, 4600}}, mix(STONE, VIOLET, .15f + .2f * E), 4);
    for (int i = 0; i < 180; i++) {
        V q{hash(float(i), 81) * 2800 - 900, GROUND + 14 + hash(float(i), 82) * 520};
        oval(q, 22 + 16 * hash(float(i), 83), 7 + 5 * hash(float(i), 84), mix(STONE, i % 2 ? VIOLET : CREAM, .25f), 0, .8f);
    }
}
// The three houses of the neighbors, and the church spire with its weathercock.
static void landmarks(float E) {
    // the attic house, left
    house(-60, 330, 1560, mix(rgb(0xe9b384), VIOLET, .2f * E), rgb(0x8c4a48), E, false);
    for (float y = 2000; y < 3150; y += 230)
        for (float x : {50.f, 210.f}) window({x, y}, 70, 100, E);
    window({190, 1500}, 156, 170, E);
    // the spire
    box(850, 900, 1050, GROUND, mix(rgb(0xd9c6a4), VIOLET, .2f * E), 4);
    poly({{826, 910}, {950, 520}, {1074, 910}}, SLATE, 4);
    oval({950, 1080}, 52, 52, CREAM, 4);
    line({950, 1080}, {950, 1046}, 4, 4, INK), line({950, 1080}, {976, 1092}, 4, 4, INK);
    for (float y : {1300.f, 1560.f}) window({950, y}, 56, 120, E);
    line({950, 520}, {950, 440}, 5, 5, IRON);
    blob({{920, 440}, {938, 402}, {962, 420}, {978, 390}, {1000, 414}, {976, 450}, {946, 456}}, YELLOW, 3.5f);
    // the baker's house, right
    house(770, 1190, 2040, mix(rgb(0xd96f5a), VIOLET, .2f * E), rgb(0x5a5a78), E, false);
    for (float y : {2760.f, 2990.f})
        for (float x : {880.f, 1060.f}) window({x, y}, 76, 108, E);
    window({860, 2290}, 140, 210, E);
}
static void railing(float x0, float x1, float y) {
    box(x0, y, x1, y + 22, CREAM, 4);
    for (float x = x0 + 14; x < x1; x += 30) line({x, y - 62}, {x, y}, 4, 4, IRON);
    line({x0, y - 66}, {x1, y - 66}, 7, 7, IRON, 2);
}

static const C COLS[4] = {YELLOW, BLUE, GREEN, RED};
static const V SLOT[4] = {{-168, -250}, {-74, -382}, {70, -376}, {170, -258}};
static void stand() {  // where the balloons came from: a pole with its strings torn loose
    line({190, GROUND}, {190, 3210}, 9, 7, WOOD, 3);
    oval({190, 3200}, 16, 16, RED, 3);
    for (int i = 0; i < 6; i++)
        bend({190, 3216}, {230.f + i * 11, 3180 - i * 16 + 12 * std::sin(T * 5 + i)}, {268.f + i * 14, 3206 - i * 24 + 26 * std::sin(T * 4 + i * 2)}, 2.5f, INK);
    box(150, 3384, 232, 3400, WOOD, 3);
    box(128, 3250, 252, 3346, CREAM, 4);
    line({190, 3304}, {200, 3338}, 2.5f, 2.5f, INK);
    oval({190, 3286}, 21, 26, RED, 3);
    oval({182, 3277}, 5, 9, WHITE, 0, .6f, .5f);
}
static void chair(V seat, float dir) {
    oval({seat.x, GROUND + 4}, 66, 11, VIOLET, 0, .3f);
    line(seat + V{-40, 4}, {seat.x - 46, GROUND}, 7, 6, IRON, 2.5f), line(seat + V{40, 4}, {seat.x + 46, GROUND}, 7, 6, IRON, 2.5f);
    line(seat + V{dir * 44, 0}, seat + V{dir * 62, -130}, 8, 8, IRON, 2.5f);
    bend(seat + V{dir * 62, -130}, seat + V{dir * 80, -176}, seat + V{dir * 34, -168}, 9, IRON);
    box(seat.x - 52, seat.y, seat.x + 52, seat.y + 14, IRON, 3);
}
static void table() {
    oval({680, GROUND + 6}, 100, 14, VIOLET, 0, .35f);
    line({680, 3290}, {680, GROUND - 4}, 9, 9, IRON, 3);
    line({635, GROUND}, {725, GROUND}, 7, 7, IRON, 2.5f);
    oval({680, 3282}, 96, 17, CREAM, 4);
}

static const V SEAT{820, 3322}, HERFOOT{742, 3400};
// The café corner. `her` 0 leaves her chair empty.
static void cafe(bool her, V a, V b, const Face &f, float lean, bool her_cup) {
    chair({575, 3322}, -1);
    chair(SEAT, 1);
    if (her) woman(SEAT + V{0, -10}, HERFOOT, a, b, f, true, lean);
    table();
    cup({646, 3270});
    if (her_cup) cup({718, 3270});
}
static void stork(V c, V look) {
    float flap = std::sin(T * 7);
    blob({c + V{-70, -6}, c + V{-20, -34}, c + V{50, -18}, c + V{40, 18}, c + V{-30, 22}}, WHITE, 3.5f);
    blob({c + V{-30, -18}, c + V{-60, -24 - 96 * flap}, c + V{-10, -14 - 70 * flap}, c + V{34, -14}}, mix(WHITE, SLATE, .25f), 3.5f);
    blob({c + V{-60, -10}, c + V{-124, -8}, c + V{-70, 14}}, INK, 2);
    bend(c + V{34, -16}, c + V{92, -10}, c + V{84, -78}, 11, WHITE);
    V hd = c + V{92, -88};
    oval(hd, 24, 21, WHITE, 3);
    poly({hd + V{16, -8}, hd + V{84, 6} + look * 8, hd + V{16, 10}}, RED, 3);
    oval(hd + V{6, -5}, 8, 8, CREAM, 2), oval(hd + V{6, -5} + look * 4, 4, 4, INK);
    line(hd + V{-6, -18}, hd + V{18, -14}, 3, 3, INK);
    for (float k : {0.f, 14.f}) line(c + V{-30 + k, 16}, c + V{-110 + k, 44}, 3.5f, 3, RED, 1.5f);
}
static void dust(V c, float since, float s) {
    if (since < 0 || since > .7f) return;
    float g = smooth(0, .35f, since), a = 1 - smooth(.2f, .7f, since);
    for (int i = 0; i < 8; i++) {
        V d = unit(2 * PI * i / 8);
        oval(c + V{d.x * 110 * g, d.y * 22 * g - 16 * since} * s, (10 + 20 * g) * s, (8 + 14 * g) * s, CREAM, 0, a * .8f);
    }
}
static void speed(V f, float since) {  // streaks above him as he drops
    if (since < .05f || since > .5f) return;
    for (int i = -2; i <= 2; i++) line(f + V{i * 34.f, -420 - 14.f * std::abs(i)}, f + V{i * 34.f, -610}, 4, .5f, WHITE, 0, 1 - since * 2);
}

/* Him and his balloons while he still holds some. Balloon `i` leaves at `GIVE[i]`: first his free hand draws its string
   out of the bunch toward the taker's hand, then the taker's hand closes on it and his falls open. */
static const float GIVE[4] = {7.45f, 11.05f, 14.45f, 18.55f};
static const V TAKER[4] = {{694, 810}, {332, 1486}, {704, 2320}, {652, 3184}};
// The giver grips the string this far above the taker.
static const V ABOVE{0, -60};
static float manX() { return 520 - 40 * smooth(15.1f, 15.8f, T); }
static void aloft(float kick, const Face &fc) {
    float x = manX();
    V f{x, feetY()};
    V bunch = f + V{-72.f + 144 * (ease(9.6f, 10.1f) - ease(12.5f, 13.0f)), -378};
    V a = f + V{-78, -140}, b = f + V{78, -140};
    int holding = -1;
    float reach = 0;
    for (int i = 0; i < 4; i++) {
        float g = GIVE[i];
        float k = ease(g - 1.1f, g - .3f) * (1 - ease(g + .3f, g + .6f));
        if (k > 0) holding = i, reach = k;
    }
    // the hand above his head keeps the bunch; the other one gives
    V keep = bunch;
    bool right = holding >= 0 && TAKER[holding].x > x;
    V give{0, 0};
    if (holding >= 0) {
        give = mix(right ? b : a, TAKER[holding] + ABOVE, reach);
        (right ? b : a) = give;
    }
    V &up = bunch.x > x ? b : a;
    bool any = T < GIVE[3] - .9f;
    if (any) up = keep;
    if (f.y > 2900) oval({f.x, GROUND + 4}, 62, 10, VIOLET, 0, .4f);
    man(f, a, b, fc, max(kick, .07f));
    for (int i = 0; i < 4; i++) {
        float g = GIVE[i], out = ease(g - 1.1f, g - .25f), taken = ease(g, g + .2f);
        V mine = bunch + SLOT[i] + V{9 * std::sin(T * 1.9f + i * 2), 7 * std::sin(T * 2.3f + i)};
        float side = TAKER[i].x > x ? 1.f : -1.f;
        V hand_at = mix(right && holding == i ? b : a, TAKER[i], taken);
        if (T < g - 1.1f) balloon(mine, bunch, COLS[i]);
        else if (i < 3 || T < g + .2f) {
            V knot = mix(bunch, hand_at, out);
            if (T > g + .2f) knot = TAKER[i];
            if (T > g - .3f) knot = TAKER[i];
            balloon(mix(mine, knot + V{0, -270}, out), knot, COLS[i]);
        }
    }
    if (any) fist_at(bunch);
    if (holding >= 0 && T < GIVE[holding] + .3f) fist_at(give);
}

static void film() {
    float E = ease(23.0f, 23.05f);
    Face grump{1, -.55f, .8f, {0, .3f}}, happy{1, 1, -.4f, {0, 0}}, kind{1, .45f, -.2f, {0, 0}};
    V F{520, feetY()};
    if (T < 3.0f) {  // two shoes over a town; a stork looks him up and down
        float out = ease(.25f, 1.5f);
        cam(mix(V{505, F.y - 90}, V{520, F.y - 330}, out), mix(1.9f, 1.12f, out));
        town(0), landmarks(0);
        Face f = grump;
        f.look = {T < 2.2f ? -1.f : 1.f, T < 1.8f ? .6f : -.2f};
        aloft(.25f + .5f * ease(.0f, .2f) * (1 - ease(1.0f, 1.4f)), f);
        float s = T;
        V c{250 + 140 * s + 95 * s * s, F.y + 150 - 90 * smooth(.9f, 1.9f, s)};
        stork(c, {.8f, -std::sin(PI * clamp01((s - .7f) / 1.4f))});
    } else if (T < 5.9f) {  // how far down his coffee is, and who waits with it
        if (T < 4.6f) cam({540, mix(1900.f, 1940.f, ease(3, 4.6f))}, mix(.5f, .515f, ease(3, 4.6f)));
        else cam({715, 3200}, mix(2.0f, 2.15f, ease(4.6f, 5.9f)));
        town(0), landmarks(0), railing(690, 960, 2400), stand();
        float wave = std::sin(T * 9);
        cafe(true, SEAT + V{-60, -60}, SEAT + V{34 + 46 * wave, -200}, Face{1, 1, -.4f, {-.4f, -1}}, 0, true);
        Face f = grump;
        f.look = {0, 1};
        aloft(ease(3.3f, 3.6f) * (1 - ease(5.0f, 5.3f)), f);
    } else if (T < 9.5f) {  // the first gift: the mender of the weathercock takes it by the string
        float down = fall(8.0f);
        cam({mix(615.f, 560.f, ease(8, 8.6f)), mix(560.f, 640.f, ease(5.9f, 7.4f)) + 700 * min(1.f, down)}, 1.22f);
        town(0), landmarks(0);
        Face m = T < 7.5f ? Face{1, -.1f, -.3f, {-1, 0}} : Face{1, 1, -.5f, {-.6f, -.8f}};
        V mh{808, 718};
        line({905, 700}, {860, 880}, 5, 5, WOOD, 2);
        for (float k : {0.f, 26.f}) line({812 + k, 800}, {806 + k, 900}, 13, 10, rgb(0x46557a), 3);
        neighbor(mh, BLUE, rgb(0x6a5a50), m, 0);
        V grab = mix(V{770, 850}, TAKER[0], ease(6.8f, 7.4f));
        arm(mh + V{-34, 62}, grab, 1, BLUE, 62, .85f);
        arm(mh + V{36, 62}, {916, 690}, -1, BLUE, 74, .85f);  // the other holds the spire
        fist_at({916, 690});
        Face f = T < 7.5f ? Face{1, -.3f, .2f, {1, -.2f}} : Face{1, .5f, 0, {.3f, 1}};
        aloft(0, f);
        if (T > 7.4f) fist_at(TAKER[0]);
        else hand(grab, mh, SKIN, .9f);
        speed(F, T - 8.0f);
    } else if (T < 13.1f) {  // the second: a girl reaches from her attic with both hands
        float down = fall(11.7f);
        cam({mix(430.f, 560.f, ease(11.7f, 12.4f)), 1390 + 820 * min(1.f, down)}, 1.22f);
        town(0), landmarks(0);
        float want = ease(10.2f, 10.9f);
        Face g = T < 11.1f ? Face{1.2f, .2f, -.5f, {1, -.4f}} : Face{1, 1, -.5f, {.3f, -1}};
        V gh{205, 1478};
        neighbor(gh, rgb(0xd96f9a), rgb(0x8a3a22), g, 1);
        V h = TAKER[1], h2 = h + V{-8, 30};
        V r1 = mix(V{240, 1575}, h, want), r2 = mix(V{150, 1575}, h2, want);
        arm(gh + V{-30, 62}, r2, 1, rgb(0xd96f9a), 76, .75f);
        arm(gh + V{32, 62}, r1, 1, rgb(0xd96f9a), 62, .75f);
        box(96, 1582, 292, 1604, CREAM, 4);
        for (int i = 0; i < 5; i++) oval({112.f + i * 40, 1578}, 20, 17, i % 2 ? GREEN : rgb(0xc94f62), 2.5f);
        Face f = T < 11.1f ? Face{1, .4f, -.2f, {-1, -.1f}} : Face{1, .7f, -.2f, {-.5f, 1}};
        aloft(0, f);
        fist_at(r2), fist_at(r1);
        speed(F, T - 11.7f);
    } else if (T < 16.5f) {  // the third: the baker takes it and pays with a pretzel
        float down = fall(15.1f);
        cam({mix(645.f, 560.f, ease(15.1f, 15.8f)), 2230 + 920 * min(1.f, down)}, 1.22f);
        town(0), landmarks(0);
        V bh{822, 2262};
        Face b = T < 14.5f ? Face{1, .5f, -.2f, {-1, 0}} : Face{.1f, 1, -.3f, {0, 0}};
        neighbor(bh, WHITE, rgb(0x6a4a3a), b, 2);
        V belly = mix(V{800, 2390}, TAKER[2], ease(14.0f, 14.4f));
        arm(bh + V{-36, 62}, belly, 1, WHITE, 58);
        railing(690, 960, 2400);
        aloft(0, T < 14.5f ? Face{1, .2f, 0, {1, -.2f}} : Face{1, 1, -.5f, {.6f, .4f}});
        fist_at(belly);
        float toss = ease(14.6f, 15.05f);
        V rest{884, 2330};
        V pz = mix(rest, F + V{-27, -122}, toss) + V{0, -120 * std::sin(PI * toss)};
        V hb = T < 14.6f ? rest + V{6, 24} : mix(V{820, 2250}, V{890, 2395}, ease(14.75f, 15.0f));
        arm(bh + V{36, 62}, hb, -1, WHITE, 58);
        pretzel(pz, 1 - .42f * toss);
        fist_at(hb);
        speed(F, T - 15.1f);
    } else if (T < 19.6f) {  // a hand's width above the stones, one left, and only her
        cam({560, mix(3160.f, 3180.f, ease(16.5f, 19.6f))}, mix(1.6f, 1.72f, ease(16.5f, 19.6f)));
        town(0), landmarks(0);
        float want = ease(17.9f, 18.5f);
        V reach = mix(SEAT + V{-50, -60}, TAKER[3], want);
        Face her = T < 17.6f ? Face{1, .3f, 0, {-1, 0}} : Face{1.15f, .9f, -.4f, {-1, -.4f}};
        cafe(true, reach, SEAT + V{-20, -50}, her, -.55f * want, true);
        Face f = T < 17.0f ? Face{1, -.5f, .8f, {0, 1}} : T < 17.7f ? Face{1, -.2f, -.6f, {-.2f, -1}} : Face{1, .5f, -.2f, {1, .1f}};
        aloft(0, f);
        pocketed(F);
        if (T > 18.75f) balloon(TAKER[3] + V{20, -270}, TAKER[3], RED), fist_at(TAKER[3]);
        dust({480, GROUND}, T - 19.02f, 1);
    } else if (T < 21.1f) {  // down at last; and her chair is empty
        float pan = ease(19.85f, 20.2f);
        cam(mix(V{450, 3200}, V{670, 3110}, pan), mix(1.75f, 1.45f, pan));
        town(0), landmarks(0);
        bool seated = T < 19.85f;
        cafe(seated, SEAT + V{-50, -90}, SEAT + V{-20, -50}, Face{1.15f, .9f, -.4f, {-1, 0}}, 0, seated);
        Face f = T < 20.05f ? Face{1, 1, -.5f, {0, 1}} : T < 20.65f ? Face{1.2f, .9f, -.5f, {1, 0}} : Face{1.3f, -.1f, -.9f, {.7f, -1}};
        man(F, F + V{-92, -130}, F + V{84 + 20 * ease(20.6f, 20.9f), -140 - 60 * ease(20.6f, 20.9f)}, f, 0);
        pocketed(F);
        fist_at(F + V{-92, -130});
        if (!seated) {
            V foot{mix(790.f, 690.f, ease(19.95f, 21.1f)), 3380 - 300 * (T - 19.85f)};
            V hip = foot + V{14, -150}, sip = hip + V{-54, -92}, hold = hip + V{78, -190};
            balloon(hold + V{40, -240}, hold, RED);
            woman(hip, foot, sip, hold, Face{1.2f, .6f, -.6f, {-.5f, -.6f}}, false, .1f);
            cup(sip + V{-6, 8});
            fist_at(hold);
        }
    } else if (T < 23.0f) {  // he catches her by one shoe
        float c = ease(21.55f, 21.95f), jerk = T > 21.95f ? std::sin((T - 21.95f) * 16) * std::exp(-(T - 21.95f) * 5) : 0;
        float z = mix(1.25f, 1.55f, ease(21.9f, 22.3f));
        cam(mix(V{600, 2990}, V{610, 3000}, ease(21.9f, 22.3f)), z);
        town(0), landmarks(0);
        cafe(false, {}, {}, {}, 0, false);
        V mf{480 + 130 * c, GROUND - 195 * std::sin(PI * clamp01((T - 21.55f) / .8f))};
        float held = ease(22.1f, 22.7f);
        V foot = mix(V{690, 3010 - 130 * (min(T, 21.95f) - 21.1f) + 16 * jerk}, V{668, 3112}, held);
        V hip = foot + V{14, -150 - 10 * jerk};
        V hold = hip + V{78, -190};
        balloon(hold + V{40, -240}, hold, RED);
        V sip = hip + V{-54, -92};
        woman(hip, foot, sip, hold, Face{1.2f, T < 21.95f ? .6f : 1.f, -.6f, {-.5f, T < 21.95f ? -.6f : 1.f}}, false, .1f);
        cup(sip + V{-6, 8});
        fist_at(hold);
        V grip = mix(mf + V{90, -160}, foot + V{-4, -22}, c);
        man(mf, mf + V{-90, -140 - 40 * c}, grip, Face{1.2f, T < 21.95f ? -.1f : 1.f, -.7f, {.6f, -1}}, T < 22.2f ? .2f : 0);
        fist_at(grip);
        if (T > 21.95f && T < 22.2f)
            for (int i = 0; i < 6; i++) line(grip + unit(i * PI / 3) * 34, grip + unit(i * PI / 3) * 58, 4, 1, WHITE);
    } else {  // evening: home, with her at the end of his arm
        float go = (T - 23) / 6;
        V mf{760 - 330 * go, GROUND};
        cam({mf.x + mix(95.f, 60.f, go), mix(2945.f, 2925.f, go)}, mix(1.48f, 1.56f, go));
        town(1), landmarks(1);
        // the other balloons, each at somebody's window
        const V at_[3] = {{262, 2752}, {824, 2806}, {600, 2900}};
        for (int i = 0; i < 3; i++) {
            V b = at_[i] + V{12 * std::sin(T * 1.6f + i), 8 * std::sin(T * 2.1f + i)};
            balloon(b + V{-46, -200}, at_[i], COLS[i], 1);
        }
        window({210, 2710}, 150, 180, 1);
        neighbor({210, 2696}, BLUE, rgb(0x6a5a50), Face{1, 1, -.4f, {1, .5f}}, 0);
        window({880, 2760}, 150, 180, 1);
        neighbor({880, 2746}, rgb(0xd96f9a), rgb(0x8a3a22), Face{1, 1, -.4f, {-1, .5f}}, 1);
        fist_at(at_[0]), fist_at(at_[1]);
        line({600, GROUND}, {600, 2890}, 9, 6, IRON, 3);  // the lamp the third one is tied to
        oval({600, 2874}, 18, 22, rgb(0xffd56a), 3);
        float step = std::sin(T * 7), bob = 6 * std::sin(T * 7 * 2);
        V grip = mf + V{66, -322 + bob};
        V foot = grip + V{2, 24};
        V hip = foot + V{26 + 10 * std::sin(T * 2.2f), -158};
        V hold = hip + V{84, -170};
        balloon(hold + V{46, -210}, hold, RED);
        float sip = std::pow(std::max(0.f, std::sin(T * 2.1f)), 2.f);
        V cp = hip + V{lerpf(-72, -26, sip), lerpf(-70, -172, sip)};
        woman(hip, foot, cp, hold, Face{sip > .6f ? .1f : 1.f, .7f, -.3f, {-.6f, .8f}}, false, .18f);
        cup(cp + V{-4, 8});
        fist_at(hold);
        V pocket = mf + V{-27, -122};
        man(mf, mf + V{-70 - 14 * step, -130}, grip, T > 27.4f && T < 28.3f ? Face{1.3f, -.2f, -.9f, {-1, -.7f}} : Face{1, .9f, -.3f, {-1, 0}}, 0, step, -1);
        fist_at(grip);
        float come = ease(26.0f, 27.3f), away = ease(27.45f, 28.9f);
        V beak = mix(mix(pocket + V{-560, -90}, pocket, come), pocket + V{-190, -370}, away);
        stork(beak - V{92 + 74, -88 + 2}, {0, come < 1 ? .5f : -.3f});
        if (T < 27.35f) pocketed(mf);
        else pretzel(beak + V{4, 6}, .58f);
    }
}

int main(int argc, char **argv) {
    T = (argc > 1 ? std::atoi(argv[1]) : 0) / 30.f;
    film();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float g = (hash(float(x / 3), float(y / 3)) - .5f) * .035f;  // paper grain
            float dx = (x - 540) / 1100.f, dy = (y - 900) / 1500.f, v = 1 - .3f * (dx * dx + dy * dy);
            out[(y * W + x) * 3] = (unsigned char)(clamp01(c.r * v + g) * 255);
            out[(y * W + x) * 3 + 1] = (unsigned char)(clamp01(c.g * v * .99f + g) * 255);
            out[(y * W + x) * 3 + 2] = (unsigned char)(clamp01(c.b * v * .97f + g) * 255);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
