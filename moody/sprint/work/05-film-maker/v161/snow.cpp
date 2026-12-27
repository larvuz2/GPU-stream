// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V161, "The footprints that got smaller": our own flat gouache painter. Usage: snow FRAME, writes one 1080x1920 RGB
// frame at 30 fps. Four men follow a giant's footprints as they shrink, to a low door where a girl wears one mitten.
// Each shot has its own stage in screen units at zoom 1; `CX`, `CY`, `Z` are the camera, `T` the film second.
#include "prims.inc"

static const C CREAM = rgb(0xfbf0d8), WHITE = rgb(0xffffff), RED = rgb(0xd6302b), SKIN = rgb(0xe8a47c), SNOW = rgb(0xeef3f8),
               SHADE = rgb(0xa9bcd9), DEEP = rgb(0x5f739c), PINE = rgb(0x2f5a55), AMBER = rgb(0xffc65c), WOOD = rgb(0x8a5636),
               IRON = rgb(0x55546a), GREEN = rgb(0x4f8f62), BROWN = rgb(0x7a4a30), NIGHT = rgb(0x1f2a50), HAIR = rgb(0x4a2a22),
               GREY = rgb(0xb9bcc8), OCHRE = rgb(0xc99a45), PLUM = rgb(0x6a4c78), TEAL = rgb(0x2a8d8a);

static void cam(V c, float z) { CX = c.x, CY = c.y, Z = z; }
static float ease(float a, float b) { return smooth(a, b, T); }
static float lerpf(float a, float b, float t) { return a + (b - a) * t; }
static void sky(C top, C low, float y0 = 0, float y1 = 1500) {
    for (int y = 0; y < H; y++) {
        float wy = (y - 960) / Z + CY;
        std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, mix(top, low, smooth(y0, y1, wy)));
    }
}
static void flakes(int n, float size, float speed, float a) {  // snow in screen space, over everything
    float cx = CX, cy = CY, z = Z;
    cam({540, 960}, 1);
    for (int i = 0; i < n; i++) {
        float s = size * (.5f + hash(float(i), 11));
        float y = std::fmod(hash(float(i), 12) * 2100 + T * speed * (.6f + hash(float(i), 13)), 2100.f) - 80;
        float x = std::fmod(hash(float(i), 14) * 1200 + 40 * std::sin(T * 1.3f + i), 1200.f) - 60;
        oval({x, y}, s, s, WHITE, 0, a);
    }
    CX = cx, CY = cy, Z = z;
}
static void glow(V c, float r, C col, float a) {
    for (int i = 4; i >= 1; i--) oval(c, r * i / 4, r * i / 4, col, 0, a / 4);
}

// The one foot of the story: heel toward -y, five toes toward +y, the little toe crooked. `L` is its length.
static std::vector<V> turned(const std::vector<V> &p, V c, float L, float rot, float squash) {
    V u = unit(rot), w{-u.y, u.x};
    std::vector<V> out;
    for (V q : p) { V r = u * (q.x * L) + w * (q.y * L); out.push_back(c + V{r.x, r.y * squash}); }
    return out;
}
static void foot_shape(V c, float L, C col, float rot, float squash, float edge, float a = 1) {
    static const std::vector<V> sole{{-.16f, -.46f}, {0, -.52f}, {.17f, -.45f}, {.17f, -.2f}, {.15f, -.02f}, {.22f, .16f}, {.2f, .28f},
                                     {0, .26f}, {-.22f, .24f}, {-.25f, .12f}, {-.17f, -.05f}, {-.2f, -.24f}};
    blob(turned(sole, c, L, rot, squash), col, edge, a);
    const float toes[5][5] = {{-.16f, .39f, .085f, .1f, 0}, {-.02f, .41f, .056f, .072f, 0}, {.09f, .39f, .05f, .064f, 0},
                              {.18f, .35f, .045f, .056f, 0}, {.335f, .31f, .04f, .085f, -.95f}};
    for (auto &t : toes) {
        std::vector<V> v;
        V u = unit(t[4]), w{-u.y, u.x};
        for (int i = 0; i < 10; i++) {
            V q = unit(2 * PI * i / 10);
            v.push_back(V{t[0], t[1]} + u * (q.x * t[2]) + w * (q.y * t[3]));
        }
        blob(turned(v, c, L, rot, squash), col, edge, a);
    }
}
// A footprint in the snow, with meltwater beside it in proportion to `wet`.
static void print_at(V c, float L, float rot = 0, float squash = .62f, float wet = 0) {
    for (int i = 0; i < int(wet * 7); i++) {
        V q = c + V{(hash(float(i), 31) - .5f) * L * 1.3f, (hash(float(i), 32) - .5f) * L * .8f};
        float r = L * (.07f + .09f * hash(float(i), 33)) * (.6f + wet * .5f);
        oval(q, r, r * .42f, rgb(0x86a6d0), 0, .75f);
        oval(q + V{-r * .25f, -r * .08f}, r * .3f, r * .08f, WHITE, 0, .9f);
    }
    foot_shape(c + V{0, -L * .018f}, L * 1.07f, WHITE, rot, squash, 0);
    foot_shape(c, L, DEEP, rot, squash, 0);
    foot_shape(c + V{L * .012f, L * .03f}, L * .9f, mix(DEEP, SHADE, .55f), rot, squash, 0);
    if (wet > 0) {
        oval(c + V{-L * .02f, -L * .08f}, L * .09f, L * .04f, rgb(0xcfe4f6), 0, .8f * min(1.f, wet));
        oval(c + V{L * .03f, L * .07f}, L * .05f, L * .016f, WHITE, 0, .9f * min(1.f, wet));
    }
}

struct Face { float open = 1, smile = 0, brow = 0; V look{0, 0}; bool steady = false; };
static void face(V c, float r, const Face &f, C skin = SKIN) {
    bool blink = !f.steady && std::fmod(T + c.x * .013f, 3.1f) < .11f;
    for (float k : {-1.f, 1.f}) {
        V e = c + V{k * r * .36f, -r * .1f};
        if (blink || f.open < .2f) bend(e + V{-r * .17f, 0}, e + V{0, r * .12f}, e + V{r * .17f, 0}, r * .045f, INK);
        else {
            oval(e, r * .18f, r * .2f * f.open, WHITE, 2);
            oval(e + f.look * (r * .07f), r * .095f, r * .105f * min(1.f, f.open), INK);
            oval(e + f.look * (r * .06f) + V{-r * .03f, -r * .04f}, r * .033f, r * .033f, WHITE);
        }
        line(e + V{-r * .2f, -r * .3f + k * f.brow * r * .14f}, e + V{r * .2f, -r * .3f - k * f.brow * r * .14f}, r * .055f, r * .055f, HAIR);
        oval(c + V{k * r * .6f, r * .25f}, r * .17f, r * .11f, RED, 0, .22f);
    }
    bend(c + V{0, -r * .02f}, c + V{r * .2f, r * .25f}, c + V{-r * .02f, r * .27f}, r * .05f, mix(skin, RED, .35f));
    V m = c + V{0, r * .55f};
    if (f.open > 1.15f && f.smile <= 0) oval(m + V{0, r * .06f}, r * .14f, r * .18f, rgb(0x6a1c28), 2);
    else if (f.smile > .6f) {
        blob({m + V{-r * .32f, -r * .06f}, m, m + V{r * .32f, -r * .06f}, m + V{r * .16f, r * .18f}, m + V{-r * .16f, r * .18f}}, rgb(0x6a1c28), 2.5f);
        line(m + V{-r * .18f, 0}, m + V{r * .18f, 0}, r * .045f, r * .045f, WHITE);
    } else bend(m + V{-r * .23f, 0}, m + V{0, f.smile * r * .3f}, m + V{r * .23f, 0}, r * .055f, rgb(0x7a2a30));
}
static void fist_at(V c, float s = 1) {
    oval(c, 14 * s, 13 * s, SKIN, 2.5f);
    for (int i = -1; i <= 1; i++) oval(c + V{i * 8.f, 7} * s, 5 * s, 7.5f * s, SKIN, 1.8f);
    line(c + V{-11, -6} * s, c + V{5, -9} * s, 6 * s, 4.5f * s, SKIN, 1.8f);
}
static void pitchfork(V grip, float ang, float s, float len_ = 300) {
    V u = unit(ang), n{-u.y, u.x};
    V tip = grip + u * (len_ * .62f * s), butt = grip - u * (len_ * .38f * s);
    line(butt, tip, 7 * s, 7 * s, WOOD, 2.5f);
    line(tip - n * (30 * s), tip + n * (30 * s), 6 * s, 6 * s, IRON, 2);
    for (float k : {-30.f, 0.f, 30.f}) line(tip + n * (k * s), tip + n * (k * s) + u * (66 * s), 5.5f * s, 1.5f * s, IRON, 2);
}
static void needle(V a, V b, float s) {
    line(a, b, 6 * s, 2.5f * s, rgb(0xd9dbe6), 2.5f);
    oval(a, 13 * s, 13 * s, OCHRE, 2.5f);
}
static void boot(V sole, float dir, C c, float s) {
    blob({sole + V{-19, -44} * s, sole + V{13, -46} * s, sole + V{17 * dir, -20} * s, sole + V{40 * dir, -15} * s, sole + V{40 * dir, 0} * s, sole + V{-21, 0} * s}, c, 3);
}

/* One of the four searchers, three and a half heads high, standing at `f`. Kind 0 is round with a fur hat and mustache,
   1 long with a green cap and a long nose, 2 old with a white beard, 3 a boy with a striped scarf. `brave` runs from
   knock-kneed and hunched (0) to chest out (1). `hr` is the right hand, which holds the fork unless `fork` is false. */
struct Man { int kind; float brave = 1; Face face{}; float lean = 0; float walk = 0; bool fork = true; float fang = -PI / 2; };
static void man(V f, float s, const Man &m, V dl = {-62, -108}, V dr = {66, -122}) {
    static const C coat[4] = {OCHRE, TEAL, PLUM, GREEN}, legs[4] = {BROWN, IRON, BROWN, IRON};
    float wide = m.kind == 0 ? 1.35f : m.kind == 1 ? .8f : 1, tall = m.kind == 1 ? 1.14f : m.kind == 3 ? .88f : 1;
    float cower = 1 - m.brave;
    float shake = cower * 2.5f * std::sin(T * 31 + m.kind * 2);
    auto P = [&](float x, float y) { return f + V{(x + m.lean * (-y) * .5f + shake * (y < -60)) * s, y * s * tall}; };
    oval(f + V{0, 3 * s}, 58 * s * wide, 11 * s, DEEP, 0, .35f);
    float crouch = 24 * cower;
    for (float k : {-1.f, 1.f}) {
        float lift = max(0.f, k * std::sin(m.walk)) * 16;
        V hip = P(k * 17 * wide, -92 + crouch), ft = P(k * 24 + 12 * std::sin(m.walk) * k, -lift);
        V knee = mix(hip, ft, .5f) + V{-k * 17 * cower * s, 0};
        line(hip, knee, 17 * s, 13 * s, legs[m.kind], 2.5f);
        line(knee, ft + V{0, -30 * s}, 13 * s, 10 * s, legs[m.kind], 2.5f);
        boot(ft, k, rgb(0x3d2a26), s * .85f);
    }
    V chest = P(0, -178 + crouch * 1.6f);
    blob({chest + V{-40 * wide, -16} * s, chest + V{0, -32 - 8 * m.brave} * s, chest + V{40 * wide, -16} * s, P(50 * wide, -100 + crouch), P(46 * wide, -62 + crouch),
          P(0, -70 + crouch), P(-46 * wide, -62 + crouch), P(-50 * wide, -100 + crouch)}, coat[m.kind], 3.5f);
    for (int i = 0; i < 2; i++) oval(chest + V{2, 14.f + 28 * i} * s, 6 * s, 6 * s, CREAM, 2);
    V hl = P(dl.x * wide, dl.y - 0), hrp = P(dr.x * wide, dr.y);
    if (m.fork) pitchfork(hrp + V{4 * s, 0}, m.fang + cower * .25f * std::sin(T * 11 + m.kind), s * .82f);
    for (int k = 0; k < 2; k++) {
        V sh = chest + V{(k ? 34.f : -34.f) * wide, -6} * s, to = k ? hrp : hl;
        V el = joint(sh, to, 56 * s, k ? -.8f : .8f);
        line(sh, el, 17 * s, 13 * s, coat[m.kind], 3);
        line(el, to, 13 * s, 10 * s, coat[m.kind], 3);
        fist_at(to, s * .95f);
    }
    V hd = P(0, -262 + crouch * 2.1f);
    float r = 46 * s;
    if (m.kind == 2) blob({hd + V{-44, 0} * s, hd + V{-34, 54} * s, hd + V{0, 92} * s, hd + V{34, 54} * s, hd + V{44, 0} * s, hd + V{0, 22} * s}, SNOW, 3);
    for (float k : {-1.f, 1.f}) oval(hd + V{k * 46, 4} * s, 10 * s, 14 * s, SKIN, 2.5f);
    oval(hd, r, r * (m.kind == 1 ? 1.12f : 1), SKIN, 3);
    face(hd, r, m.face);
    if (m.kind == 0) {
        for (float k : {-1.f, 1.f}) blob({hd + V{0, 16} * s, hd + V{k * 26, 13} * s, hd + V{k * 40, 30} * s, hd + V{k * 14, 27} * s}, BROWN, 2.5f);
        blob({hd + V{-52, -20} * s, hd + V{-44, -66} * s, hd + V{0, -76} * s, hd + V{44, -66} * s, hd + V{52, -20} * s, hd + V{0, -30} * s}, BROWN, 3.5f);
    } else if (m.kind == 1) {
        blob({hd + V{-2, -4} * s, hd + V{12, 8} * s, hd + V{16, 24} * s, hd + V{0, 22} * s}, mix(SKIN, RED, .15f), 2.5f);
        blob({hd + V{-50, -30} * s, hd + V{-26, -66} * s, hd + V{26, -70} * s, hd + V{62, -92} * s, hd + V{48, -28} * s, hd + V{0, -40} * s}, GREEN, 3.5f);
        oval(hd + V{66, -94} * s, 11 * s, 11 * s, CREAM, 2.5f);
    } else if (m.kind == 2) {
        for (float k : {-1.f, 1.f}) blob({hd + V{0, 17} * s, hd + V{k * 24, 14} * s, hd + V{k * 38, 34} * s, hd + V{k * 10, 28} * s}, WHITE, 2);
        line(hd + V{-58, -30} * s, hd + V{58, -30} * s, 9 * s, 9 * s, IRON, 3);
        blob({hd + V{-34, -34} * s, hd + V{-30, -74} * s, hd + V{30, -74} * s, hd + V{34, -34} * s}, IRON, 3);
    } else {
        for (int i = -2; i <= 2; i++) oval(hd + V{i * 17.f, -36 - 4.f * (2 - std::abs(i))} * s, 14 * s, 14 * s, rgb(0xd28a3a), 2);
        line(chest + V{-30, -30} * s, chest + V{30, -30} * s, 12 * s, 12 * s, CREAM, 3);
        V p = chest + V{22, -26} * s;
        for (int i = 0; i < 5; i++) {
            V q = p + V{6 + 3 * std::sin(T * 3 + i), 19} * s;
            line(p, q, 10 * s, 10 * s, i % 2 ? CREAM : TEAL, 1.5f);
            p = q;
        }
    }
}
static void lantern(V hook, float s) {
    float a = PI / 2 + .3f * std::sin(T * 9) * .5f;
    V c = hook + unit(a) * (44 * s);
    line(hook, c, 2.5f * s, 2.5f * s, INK);
    glow(c + V{0, 14 * s}, 110 * s, AMBER, .35f);
    box(c.x - 18 * s, c.y, c.x + 18 * s, c.y + 40 * s, AMBER, 3);
    box(c.x - 24 * s, c.y - 8 * s, c.x + 24 * s, c.y + 2 * s, IRON, 2.5f);
    box(c.x - 22 * s, c.y + 38 * s, c.x + 22 * s, c.y + 46 * s, IRON, 2.5f);
}
static void dog(V f, float s, float dir) {  // sits back on its haunches and would rather not
    auto P = [&](float x, float y) { return f + V{x * dir * s, y * s}; };
    oval(f + V{0, 2}, 55 * s, 9 * s, DEEP, 0, .35f);
    bend(P(-46, -24), P(-84, -12), P(-78, -2 + 5 * std::sin(T * 14)), 8 * s, BROWN);
    blob({P(-52, -6), P(-44, -52), P(-2, -66), P(30, -84), P(40, -50), P(16, -28), P(-8, -2)}, BROWN, 3);
    line(P(28, -50), P(48, 0), 10 * s, 8 * s, BROWN, 2.5f);
    oval(P(34, -94), 27 * s, 25 * s, BROWN, 3);
    blob({P(46, -98), P(78, -88), P(74, -74), P(44, -76)}, rgb(0x9a6a48), 2.5f);
    oval(P(78, -87), 7 * s, 6 * s, INK);
    blob({P(18, -112), P(2, -88), P(10, -68), P(28, -92)}, rgb(0x4a2c20), 2.5f);
    oval(P(42, -100), 6 * s, 7 * s, WHITE, 1.5f), oval(P(43, -98), 3.5f * s, 4 * s, INK);
}
static void pine(V f, float s) {
    line(f, f + V{0, -40 * s}, 12 * s, 12 * s, WOOD, 2);
    for (int i = 0; i < 4; i++) {
        float y = -30 - i * 58.f, w = 92 - i * 17.f;
        V top = f + V{std::sin(T * 1.2f + f.x) * i * 1.2f, (y - 92) * s};
        poly({f + V{-w, y} * s, top, f + V{w, y} * s}, PINE, 3);
        poly({top, top + V{-w * .36f, 40} * s, top + V{0, 28} * s, top + V{w * .3f, 42} * s}, SNOW, 0);
    }
}
static void house(V f, float w, float h, C wall, float lit) {  // stands on `f`
    oval(f + V{0, 4}, w * .62f, 18, DEEP, 0, .3f);
    box(f.x - w / 2, f.y - h, f.x + w / 2, f.y, wall, 4);
    box(f.x + w / 2 - w * .16f, f.y - h, f.x + w / 2, f.y, mix(wall, NIGHT, .25f), 0, .8f);
    box(f.x + w * .2f, f.y - h - w * .42f, f.x + w * .32f, f.y - h - w * .12f, BROWN, 3);
    for (int i = 0; i < 4; i++) {
        float u = std::fmod(T * .35f + i * .25f, 1.f);
        oval({f.x + w * .26f + 40 * u * u + 10 * std::sin(u * 7), f.y - h - w * .46f - 130 * u}, 12 + 26 * u, 10 + 20 * u, SNOW, 0, .55f * (1 - u));
    }
    poly({{f.x - w * .62f, f.y - h + 8}, {f.x, f.y - h - w * .46f}, {f.x + w * .62f, f.y - h + 8}}, SNOW, 4);
    for (float x : {-.26f, .26f}) {
        V c{f.x + w * x, f.y - h * .52f};
        box(c.x - w * .11f, c.y - h * .18f, c.x + w * .11f, c.y + h * .18f, mix(rgb(0x41567c), AMBER, lit), 3.5f);
        line(c + V{0, -h * .18f}, c + V{0, h * .18f}, 3, 3, BROWN);
        line(c + V{-w * .11f, 0}, c + V{w * .11f, 0}, 3, 3, BROWN);
    }
}
static void ground(float y0, C far_, C near_) {
    for (int y = 0; y < H; y++) {
        float wy = (y - 960) / Z + CY;
        if (wy > y0) std::fill(img.begin() + y * W, img.begin() + (y + 1) * W, mix(far_, near_, smooth(y0, y0 + 900, wy)));
    }
    for (int i = 0; i < 90; i++) {
        float u = hash(float(i), 71), x = hash(float(i), 72) * 2000 - 460;
        float y = y0 + 10 + u * u * 1400;
        oval({x, y}, 24 + 90 * u, 3 + 9 * u, i % 3 ? SHADE : WHITE, 0, .35f);
    }
}
static void mountain(V c, float s, C rock) {
    poly({c + V{-640, 0} * s, c + V{-250, -330} * s, c + V{-150, -280} * s, c + V{40, -560} * s, c + V{230, -300} * s, c + V{330, -370} * s, c + V{660, 0} * s}, rock, 3);
    poly({c + V{-97, -360} * s, c + V{40, -560} * s, c + V{180, -368} * s, c + V{105, -395} * s, c + V{50, -345} * s, c + V{-20, -400} * s}, SNOW, 0);
    poly({c + V{-250, -330} * s, c + V{-170, -262} * s, c + V{-225, -270} * s, c + V{-300, -288} * s}, SNOW, 0);
}
// The red mitten; `up` turns it, `s` is its size.
static void mitten(V c, float s, float rot = 0) {
    auto P = [&](float x, float y) { V u = unit(rot), w{-u.y, u.x}; return c + u * (x * s) + w * (y * s); };
    blob({P(-24, 30), P(-30, -10), P(-18, -40), P(12, -42), P(28, -14), P(25, 30)}, RED, 3);
    blob({P(-24, 4), P(-46, -6), P(-50, -26), P(-36, -30), P(-24, -12)}, RED, 3);
    blob({P(-28, 28), P(29, 28), P(30, 50), P(-29, 50)}, rgb(0xa8222c), 3);
    for (int i = -2; i <= 2; i++) line(P(i * 10.f, 33), P(i * 10.f, 46), 2 * s, 2 * s, rgb(0xe2625a));
    bend(P(-12, -18), P(2, -6), P(16, -18), 3 * s, CREAM);
}
/* The girl, three heads high, standing at `f`: brown braids, a green nightdress, the red mitten on the hand at her left
   in the picture, the other hand bare and open. */
static void girl(V f, float s, const Face &fc, V lh = {-66, -92}, V rh = {66, -92}, float tilt = 0, bool asleep = false) {
    auto P = [&](float x, float y) { return f + V{x, y} * s; };
    if (!asleep) {
        oval(f + V{0, 2}, 48 * s, 9 * s, INK, 0, .25f);
        for (float k : {-1.f, 1.f}) {
            line(P(k * 15, -46), P(k * 17, -8), 9 * s, 7 * s, SKIN, 2);
            oval(P(k * 21, -6), 16 * s, 8 * s, SKIN, 2);
        }
    }
    blob({P(-26, -126), P(26, -126), P(50, -40), P(0, -34), P(-50, -40)}, rgb(0x6aa07a), 3.5f);
    V hands[2] = {P(lh.x, lh.y), P(rh.x, rh.y)};
    for (int k = 0; k < 2; k++) {
        V sh = P(k ? 24 : -24, -116), el = joint(sh, hands[k], 34 * s, k ? -.7f : .7f);
        line(sh, el, 13 * s, 10 * s, rgb(0x6aa07a), 2.5f);
        line(el, hands[k], 8 * s, 6.5f * s, SKIN, 2.5f);
    }
    mitten(hands[0], .5f * s, PI * .97f);
    hand(hands[1], P(20, -116), SKIN, .62f * s);
    V hd = P(tilt * 14, -180);
    for (float k : {-1.f, 1.f}) {
        V p = hd + V{k * 46, 6} * s;
        for (int i = 0; i < 4; i++) oval(p + V{k * (3.f * i) + 2 * std::sin(T * 2 + i), 19.f * i} * s, (13 - i) * s, 13 * s, HAIR, 2.5f);
        line(p + V{k * 4, 74} * s, p + V{k * 16, 74} * s, 5 * s, 5 * s, rgb(0x2f5a55), 2);
    }
    oval(hd + V{0, -6} * s, 58 * s, 60 * s, HAIR, 3);
    oval(hd, 50 * s, 52 * s, SKIN, 3);
    blob({hd + V{-52, -8} * s, hd + V{-40, -50} * s, hd + V{4, -62} * s, hd + V{46, -44} * s, hd + V{52, -6} * s, hd + V{24, -32} * s, hd + V{2, -24} * s, hd + V{-22, -34} * s}, HAIR, 2.5f);
    face(hd + V{0, 4} * s, 50 * s, fc);
}

/* The giant of snow, standing at `f`, about six hundred units high at `s` 1: heaped snow, ice-blue hollows, lidded dark
   eyes, and the story's crooked little toe. `hl` and `hr` are his hands from `f`; `mit` puts the mittens on them. */
static void giant(V f, float s, V hl, V hr, V look, float smile, bool feet, float mit = 0, float held = 0, V held_at = {}) {
    auto P = [&](float x, float y) { return f + V{x, y} * s; };
    float br = 5 * std::sin(T * 1.8f);
    if (feet)
        for (float k : {-1.f, 1.f}) {
            line(P(k * 70, -190), P(k * 92, -40), 62 * s, 50 * s, SNOW, 3);
            foot_shape(P(k * 100, -26), 150 * s, SNOW, k * -.12f, .55f, 3);
        }
    blob({P(-150, -420 - br), P(-60, -470 - br), P(70, -468 - br), P(155, -415 - br), P(140, -300), P(175, -190), P(90, -130), P(0, -150), P(-90, -128), P(-172, -196), P(-138, -300)}, SNOW, 4);
    blob({P(40, -440), P(135, -400), P(128, -300), P(160, -195), P(90, -145), P(96, -260)}, SHADE, 0, .7f);
    for (int i = 0; i < 9; i++) oval(P((hash(float(i), 61) - .5f) * 230, -200 - 240 * hash(float(i), 62)), 24 * s, 11 * s, SHADE, 0, .45f);
    V hd = P(0, -540 - br);
    blob({hd + V{-95, 20} * s, hd + V{-78, -58} * s, hd + V{-20, -92} * s, hd + V{10, -70} * s, hd + V{46, -90} * s, hd + V{88, -44} * s, hd + V{94, 26} * s, hd + V{52, 74} * s, hd + V{-52, 76} * s}, SNOW, 4);
    for (float k : {-1.f, 1.f}) {
        V e = hd + V{k * 36, -10} * s;
        oval(e, 20 * s, 16 * s, SHADE);
        oval(e + look * (5 * s), 9 * s, 11 * s, INK);
        oval(e + look * (5 * s) + V{-3, -4} * s, 3.5f * s, 3.5f * s, WHITE);
        line(e + V{-24, -22 - 3 * k} * s, e + V{24, -22 + 3 * k} * s, 9 * s, 9 * s, SNOW, 3);
    }
    blob({hd + V{-18, 2} * s, hd + V{0, -8} * s, hd + V{18, 6} * s, hd + V{8, 30} * s, hd + V{-14, 26} * s}, mix(SNOW, SHADE, .6f), 3);
    bend(hd + V{-30, 46} * s, hd + V{0, 46 + 22 * smile} * s, hd + V{30, 46} * s, 6 * s, DEEP);
    for (int i = -3; i <= 3; i++) poly({hd + V{i * 22.f - 9, 70} * s, hd + V{i * 22.f + 9, 70} * s, hd + V{i * 22.f, 104 - 5.f * std::abs(i)} * s}, rgb(0xd6e8f8), 2);
    V hands[2] = {P(hl.x, hl.y), P(hr.x, hr.y)};
    if (held > 0) mitten(held_at, held, .12f);  // in front of his body, behind his hands
    for (int k = 0; k < 2; k++) {
        float d = k ? 1.f : -1.f;
        V sh = P(d * 135, -400 - br), el = joint(sh, hands[k], 150 * s, -d * .7f);
        line(sh, el, 58 * s, 46 * s, SNOW, 3.5f);
        line(el, hands[k], 46 * s, 34 * s, SNOW, 3.5f);
        if (mit <= 0) {
            oval(hands[k], 44 * s, 40 * s, SNOW, 3.5f);
            line(hands[k], hands[k] + V{-d * 36, -34} * s, 17 * s, 14 * s, SNOW, 3);
        }
    }
    if (mit > 0)
        for (int k = 0; k < 2; k++) mitten(hands[k] + V{0, -30 * s}, mit * s, k ? -.12f : .12f);
}

// The village square from above, for the first picture.
static void square() {
    float u = ease(0, 2.6f);
    cam(mix(V{540, 1010}, V{540, 930}, u), mix(1.28f, .9f, u));
    sky(mix(SNOW, SHADE, .15f), SNOW, 0, 1900);
    for (int i = 0; i < 140; i++) oval({hash(float(i), 1) * 1500 - 210, hash(float(i), 2) * 2300 - 150}, 40 + 40 * hash(float(i), 3), 9, i % 2 ? SHADE : WHITE, 0, .35f);
    house({130, 420}, 300, 180, rgb(0xd9876a), .7f);
    house({920, 370}, 330, 200, rgb(0x8fb0c4), .7f);
    house({-60, 1010}, 260, 190, rgb(0xdbb26a), .7f);
    house({1150, 1180}, 270, 180, rgb(0xb98aa8), .7f);
    pine({480, 330}, .9f), pine({610, 290}, .7f), pine({90, 1600}, 1.1f), pine({1010, 1660}, 1.3f);
    print_at({540, 1010}, 800, -.1f, .86f);
    // the four at its rim
    float jump = ease(1.5f, 1.65f) * (1 - ease(1.9f, 2.3f));
    man({190, 850}, .66f, {0, .15f, {1.25f, -.3f, -.8f, {1, .6f}}, .08f});
    man({905, 800}, .66f, {1, .1f, {1.2f, -.2f, -.8f, {-1, .6f}}, -.08f});
    man({185, 1330 - 24 * jump}, .7f, {2, .2f, {1, -.5f, -.6f, {1, -.4f}}});
    man({900, 1390}, .7f, {3, .05f, {1.3f, -.3f, -.9f, {-1, -.6f}}, -.1f, 0, false}, {-30, -190}, {30, -190});
    lantern({880, 1255}, .72f);
    dog({330, 1530}, .9f, -1);
    flakes(50, 5, 90, .8f);
}
// The trail comes down from the mountain: the largest print far off at the broken fence, the smallest near us, so the
// sizes run against the distance, and the four come toward us beside it.
static void trail() {
    cam({540, mix(990.f, 1040.f, ease(3.1f, 6.1f))}, mix(1.02f, 1.1f, ease(3.1f, 6.1f)));
    sky(rgb(0x8fbfe0), rgb(0xfde7cc), 100, 800);
    mountain({560, 700}, 1.05f, rgb(0x8799bf));
    ground(690, SHADE, SNOW);
    for (float x : {40.f, 150.f, 930.f, 1040.f, 260.f}) pine({x, 740 + 60 * hash(x)}, .65f + .3f * hash(x, 2));
    for (int k = 0; k < 11; k++) {  // the fence, with a gap stamped through it
        float x = -20 + k * 112.f;
        if (x > 330 && x < 760) continue;
        box(x, 800, x + 22, 912, WOOD, 3);
        box(x - 3, 794, x + 25, 806, SNOW, 2);
    }
    for (float y : {826.f, 870.f}) { line({-20, y}, {300, y}, 9, 9, WOOD, 2.5f); line({778, y}, {1110, y}, 9, 9, WOOD, 2.5f); }
    line({300, 826}, {350, 930}, 9, 7, WOOD, 2.5f), line({778, 870}, {726, 948}, 9, 7, WOOD, 2.5f);
    static const float PY[7] = {950, 1140, 1295, 1415, 1510, 1590, 1655}, PL[7] = {370, 270, 195, 138, 96, 66, 46};
    for (int i = 0; i < 7; i++) print_at({540 + (i % 2 ? 28.f : -28.f), PY[i]}, PL[i], (i % 2 ? .08f : -.08f), .55f, .1f * i);
    float go = ease(3.15f, 6.1f);
    float walk = T * 8;
    Face down{1.1f, -.2f, -.5f, {0, 1}};
    auto side = [&](float x0, float x1, float y0, float y1) { return mix(V{x0, y0}, V{x1, y1}, go); };
    man(side(285, 175, 1000, 1330), .62f + .36f * go, {0, .2f, {1.1f, -.2f, -.5f, {.8f, .8f}}, 0, walk});
    man(side(800, 910, 1020, 1350), .62f + .36f * go, {1, .15f, {1.1f, -.2f, -.5f, {-.8f, .8f}}, 0, walk + 1.7f});
    man(side(215, 190, 1090, 1570), .7f + .4f * go, {2, .25f, down, 0, walk + 3});
    V boy = side(830, 820, 1110, 1550);
    float bs = .7f + .4f * go;
    man(boy, bs, {3, 0, {1.3f, -.3f, -.9f, {-.8f, .7f}}, 0, walk + 4, false}, {-60, -110}, {84, -176});
    lantern(boy + V{92, -196} * bs, .9f * bs);
    float pull = std::sin(T * 6) * 8;
    V d = side(910, 960, 1240, 1710);
    dog(d + V{pull, 0}, .7f + .35f * go, -1);
    bend(d + V{pull - 30, -90 * (.7f + .35f * go)}, mix(d, boy, .5f) + V{0, -60}, boy + V{62, -100} * bs, 3, BROWN);
    flakes(45, 5, 90, .8f);
}
// Four prints, each smaller than the last, each measured with a body.
static void smaller() {
    int step = T < 8.0f ? 0 : T < 9.7f ? 1 : T < 11.1f ? 2 : 3;
    static const float FROM[4] = {6.1f, 8.0f, 9.7f, 11.1f};
    float since = T - FROM[step];
    cam({540, 1000}, 1.03f + .05f * since / 2);
    sky(rgb(0x9ccbe6), rgb(0xfdeacf), 100, 800);
    mountain({300 + step * 90.f, 640}, .7f, rgb(0x97a9cc));
    ground(630, SHADE, SNOW);
    for (int i = 0; i < 6; i++) pine({60.f + i * 200 + 40 * step, 660 + 50 * hash(float(i), float(step))}, .5f + .2f * hash(float(i), 7.f + step));
    for (int i = 1; i <= 3; i++) print_at({540 + (i % 2 ? 90.f : -70.f), 850 - i * 62.f}, (150 - 28 * step) * (.8f + i * .2f), 0, .5f, .2f * step);
    if (step == 0) {  // to lie down in: the round one lies in it, and just fits
        print_at({540, 1190}, 880, -PI / 2, .72f, .25f);
        float flop = smooth(6.25f, 6.7f, T);
        V c{540, 1190 - 130 * (1 - flop)};
        for (float k : {-1.f, 1.f}) {
            line(c + V{90, k * 30}, c + V{245, k * 75}, 34, 24, BROWN, 3);
            boot(c + V{268, k * 80 + 22}, 1, rgb(0x3d2a26), 1.25f);
            line(c + V{-60, k * 40}, c + V{-70 + 20 * std::sin(T * 6), k * 150}, 27, 18, OCHRE, 3);
            fist_at(c + V{-70 + 20 * std::sin(T * 6), k * 160}, 1.4f);
        }
        blob({c + V{-105, -40}, c + V{-20, -88}, c + V{100, -60}, c + V{115, 0}, c + V{100, 60}, c + V{-20, 88}, c + V{-105, 40}}, OCHRE, 4);
        V hd = c + V{-178, 0};
        oval(hd, 68, 68, SKIN, 3.5f);
        blob({hd + V{-40, -66}, hd + V{-108, -44}, hd + V{-118, 8}, hd + V{-100, 52}, hd + V{-42, 66}, hd + V{-58, 0}}, BROWN, 3.5f);
        face(hd, 68, {1, .8f, -.3f, {.2f, -1}});
        for (float k : {-1.f, 1.f}) blob({hd + V{0, 23}, hd + V{k * 38, 19}, hd + V{k * 58, 44}, hd + V{k * 20, 40}}, BROWN, 2.5f);
        man({140, 940}, .85f, {1, .3f, {1.1f, 0, -.5f, {.8f, .8f}}});
        man({930, 960}, .85f, {2, .35f, {1.1f, 0, -.5f, {-.8f, .8f}}});
    } else if (step == 1) {  // to sit in: the old one soaks his feet
        print_at({540, 1230}, 560, -.12f, .74f, .55f);
        oval({545, 1265}, 130, 80, rgb(0x86a6d0));
        man({540, 1345}, 1.35f, {2, .6f, {.15f, .9f, -.3f, {0, 0}}, 0, 0, false}, {-84, -84}, {84, -84});
        oval({542, 1290}, 168, 66, rgb(0x86a6d0), 0, .96f);
        for (int k = 0; k < 3; k++) {
            float u = std::fmod(T * .7f + k / 3.f, 1.f);
            oval({542, 1268}, 70 + 110 * u, 14 + 40 * u, WHITE, 0, .22f * (1 - u));
            oval({542, 1268}, 62 + 108 * u, 10 + 38 * u, rgb(0x86a6d0), 0, .9f);
        }
        for (float k : {-1.f, 1.f}) {  // his knees stand out of it
            oval({542 + k * 62, 1272}, 30, 25, BROWN, 3);
            oval({542 + k * 62, 1297}, 44, 8, WHITE, 0, .7f);
        }
        man({170, 1150}, .95f, {0, .55f, {1, .3f, 0, {1, .4f}}});
        man({910, 1170}, .95f, {3, .5f, {1, .5f, 0, {-1, .4f}}});
    } else if (step == 2) {  // a boot's size: the long one sets his own boot beside it
        print_at({650, 1330}, 270, 0, .7f, .75f);
        float put = smooth(9.9f, 10.4f, T);
        Man m{1, .75f, {1, .9f, -.2f, {.6f, 1}}, .06f};
        man({360, 1340}, 1.7f, m, {-62, -108}, {-10, -130});
        line({392, 1200}, mix(V{420, 1270}, V{505, 1300}, put), 24, 19, IRON, 3);
        boot(mix(V{420, 1300}, V{490, 1345}, put), 1, rgb(0x3d2a26), 2.6f);
        man({900, 1060}, .8f, {0, .7f, {1, .8f, 0, {-1, .8f}}});
    } else {  // a child's shoe: four chests out
        cam({540, 1190}, 1.3f + .06f * since);
        print_at({540, 1500}, 165, 0, .75f, 1);
        float w = T * 9;
        for (int i = 0; i < 4; i++) {
            static const float X[4] = {230, 430, 625, 810};
            man({X[i], 1300 + (i % 2) * 40.f}, 1.12f, {i, 1, {i == 2 ? .1f : 1.f, 1, .3f, {0, -.3f}}, -.04f, w + i * PI, true, -PI / 2 - .35f});
        }
    }
    flakes(35, 5, 90, .7f);
}
static void doorway(float open) {  // the low house: the door is no higher than a grown man's chest
    box(100, 300, 980, 1300, rgb(0xb4705a), 5);
    for (float y = 360; y < 1290; y += 74)
        for (float x = 100 + std::fmod(y, 148.f) / 2; x < 960; x += 150) line({x, y}, {min(980.f, x + 110), y}, 3, 3, mix(rgb(0xb4705a), INK, .25f));
    blob({{40, 420}, {180, 300}, {540, 180}, {900, 300}, {1040, 420}, {960, 470}, {880, 410}, {760, 455}, {540, 370}, {300, 450}, {200, 405}, {120, 470}}, SNOW, 4);
    for (float x : {190.f, 250.f, 320.f, 800.f, 880.f}) poly({{x - 13, 430}, {x + 13, 430}, {x, 500 + 40 * hash(x)}}, rgb(0xd6e8f8), 2);
    box(330, 610, 750, 1300, WOOD, 6);
    box(360, 640, 720, 1300, rgb(0x5a3a30), 4);
    if (open > 0) {
        box(360, 640, 720, 1300, mix(rgb(0x5a3a30), AMBER, min(1.f, open * 2)), 4);
        glow({540, 1080}, 420, AMBER, .35f * open);
    }
    float w = 360 * (1 - .82f * open);
    poly({{360, 640}, {360 + w, 640 + 34 * open}, {360 + w, 1300 - 34 * open}, {360, 1300}}, GREEN, 4);
    for (float k : {.33f, .67f}) line({360 + w * k, 650 + 30 * open}, {360 + w * k, 1290 - 30 * open}, 3, 3, mix(GREEN, INK, .35f));
    oval({360 + w * .84f, 990}, 15, 17, OCHRE, 3);
    for (float x : {190.f, 890.f}) {
        box(x - 70, 760, x + 70, 930, AMBER, 4);
        line({x, 760}, {x, 930}, 4, 4, BROWN), line({x - 70, 845}, {x + 70, 845}, 4, 4, BROWN);
    }
}
// The last print, no larger than the thumb laid beside it: four faces bend over it.
static void thumbprint() {
    float u = ease(12.6f, 13.9f);
    cam({540, 960}, 1.0f + .08f * u);
    sky(GREEN, mix(GREEN, INK, .2f), 0, 900);
    for (float x : {230.f, 450.f, 670.f, 890.f}) line({x, -100}, {x, 800}, 5, 5, mix(GREEN, INK, .35f));
    box(-100, 780, 1180, 2100, GREY, 6);
    box(-100, 780, 1180, 1330, SNOW, 4);
    for (float x : {-40.f, 985.f}) {
        box(x, -100, x + 135, 780, rgb(0xb4705a), 5);
        for (float y = 30; y < 760; y += 90) line({x, y}, {x + 135, y}, 4, 4, mix(rgb(0xb4705a), INK, .3f));
    }
    box(95, -100, 135, 780, WOOD, 4), box(945, -100, 985, 780, WOOD, 4);
    box(40, 1325, 1040, 1350, mix(GREY, INK, .25f), 3);
    print_at({470, 1060}, 190, 0, .9f, 1);
    float in = 30 * ease(12.6f, 13.4f);
    // the thumb
    line({900, 1150}, {690, 1105}, 80, 48, SKIN, 4);
    blob({{650, 1075}, {690, 1068}, {708, 1092}, {690, 1112}, {652, 1108}}, mix(SKIN, WHITE, .35f), 2.5f);
    line({1180, 1220}, {880, 1148}, 150, 100, PLUM, 4);
    auto peek = [&](V c, int kind, V look) {
        float r_ = 150;
        Face f{1.15f, -.1f, -.5f, look};
        if (kind == 0) blob({c + V{-190, 250}, c + V{-140, 90}, c + V{140, 90}, c + V{190, 250}}, OCHRE, 4);
        if (kind == 1) blob({c + V{-170, 250}, c + V{-120, 90}, c + V{120, 90}, c + V{170, 250}}, TEAL, 4);
        if (kind >= 2) blob({c + V{-190, 420}, c + V{-175, 190}, c + V{-90, 110}, c + V{90, 110}, c + V{175, 190}, c + V{190, 420}}, kind == 2 ? PLUM : GREEN, 4);
        if (kind == 2) blob({c + V{-130, 20}, c + V{-100, 200}, c + V{0, 280}, c + V{100, 200}, c + V{130, 20}, c + V{0, 90}}, SNOW, 4);
        for (float k : {-1.f, 1.f}) oval(c + V{k * 150, 15}, 32, 45, SKIN, 3);
        oval(c, r_, r_, SKIN, 4);
        face(c, r_, f);
        if (kind == 0) {
            for (float k : {-1.f, 1.f}) blob({c + V{0, 52}, c + V{k * 84, 42}, c + V{k * 130, 98}, c + V{k * 45, 88}}, BROWN, 3);
            blob({c + V{-170, -65}, c + V{-145, -215}, c + V{0, -248}, c + V{145, -215}, c + V{170, -65}, c + V{0, -98}}, BROWN, 4);
        } else if (kind == 1) {
            blob({c + V{-6, -10}, c + V{38, 28}, c + V{52, 78}, c + V{0, 72}}, mix(SKIN, RED, .15f), 3);
            blob({c + V{-163, -98}, c + V{-85, -215}, c + V{85, -228}, c + V{205, -300}, c + V{157, -92}, c + V{0, -130}}, GREEN, 4);
        } else if (kind == 2) {
            for (float k : {-1.f, 1.f}) blob({c + V{0, 55}, c + V{k * 80, 46}, c + V{k * 124, 110}, c + V{k * 32, 92}}, WHITE, 3);
            line(c + V{-188, -98}, c + V{188, -98}, 28, 28, IRON, 4);
            blob({c + V{-112, -110}, c + V{-98, -240}, c + V{98, -240}, c + V{112, -110}}, IRON, 4);
        } else {
            for (int i = -2; i <= 2; i++) oval(c + V{i * 55.f, -118 - 13.f * (2 - std::abs(i))}, 48, 48, rgb(0xd28a3a), 3);
            line(c + V{-100, 150}, c + V{100, 150}, 36, 36, CREAM, 4);
        }
    };
    peek({190, 620 + in}, 0, {.8f, 1});
    peek({830, 600 + in}, 1, {-.8f, 1});
    peek({200 + in, 1560 - in}, 2, {.6f, -1});
    peek({800 - in, 1590 - in}, 3, {-.6f, -1});
    flakes(20, 6, 80, .8f);
}
static void doorstep() {
    cam({540, 1100}, 1.12f + .06f * ease(14.0f, 14.9f));
    sky(rgb(0x9ccbe6), rgb(0xfdeacf), 100, 900);
    ground(1290, SHADE, SNOW);
    float open = ease(14.0f, 14.45f);
    doorway(open);
    if (open > 0) {
        CL = max(0, int(S({360 + 360 * (1 - .82f * open), 0}).x) + 2);
        girl({575, 1298}, 1.45f, {1.1f, T < 14.7f ? 0 : .2f, -.4f, {0, .2f}, true});
        CL = 0;
    }
    box(290, 1296, 790, 1350, GREY, 4);
    box(290, 1296, 790, 1312, SNOW, 3);
    print_at({540, 1325}, 56, 0, .8f, 1);
    float start = smooth(14.1f, 14.3f, T);
    Face peer{1, -.1f, -.3f, {0, 1}};
    Face jolt{1.3f, -.2f, -.9f, {0, -.6f}};
    Face f = T < 14.15f ? peer : jolt;
    float bendf = .5f - .5f * start;
    man({160 - 40 * start, 1500}, 1.2f, {0, .55f, f, bendf, 0, true, -PI / 2 + .5f});
    man({920 + 40 * start, 1500}, 1.2f, {1, .55f, f, -bendf, 0, true, -PI / 2 - .5f});
    man({330 - 70 * start, 1650}, 1.3f, {2, .4f, f, bendf * .8f, 0, false}, {-40, -90}, {60, -100});
    man({760 + 70 * start, 1650}, 1.3f, {3, .4f, f, -bendf * .8f, 0, false}, {-60, -100}, {40, -90});
    flakes(30, 5, 80, .7f);
}
static void room() {  // boards, and the warm wall
    sky(rgb(0x7a4638), rgb(0xc98a54), 200, 1100);
    box(-200, 1050, 1300, 2100, rgb(0x9a6440), 0);
    for (float x = -200; x < 1300; x += 170) line({540 + (x - 540) * .55f, 1050}, {540 + (x - 540) * 1.6f, 2100}, 3, 5, rgb(0x6a4028));
}
static void puddle_shot() {  // on the floor a puddle, and in it the other one
    cam({540, mix(1090.f, 1110.f, ease(14.9f, 16.3f))}, mix(1.05f, 1.2f, ease(14.9f, 16.3f)));
    room();
    blob({{190, 1230}, {350, 1110}, {620, 1140}, {860, 1100}, {930, 1260}, {760, 1390}, {480, 1350}, {260, 1390}}, rgb(0x86a6d0), 4);
    oval({420, 1180}, 110, 14, WHITE, 0, .6f, -.05f);
    float rip = std::fmod(T * .9f, 1.f);
    oval({600, 1250}, 70 + 130 * rip, 24 + 45 * rip, WHITE, 0, .28f * (1 - rip));
    mitten({570, 1235}, 3.0f, -.9f);
    for (float x : {700.f, 420.f}) oval({x, 1320}, 30, 9, rgb(0xcfe4f6), 0, .8f);
    for (float k : {-1.f, 1.f}) {  // her bare feet at the edge of it
        line({540 + k * 75, 740}, {540 + k * 82, 960}, 38, 27, SKIN, 3);
        oval({540 + k * 100, 975}, 66, 30, SKIN, 3);
    }
    blob({{330, 250}, {750, 250}, {790, 790}, {540, 820}, {290, 790}}, rgb(0x6aa07a), 4);
    for (float k : {-1.f, 1.f}) {
        V sh{540 + k * 175, 330}, el{540 + k * 280, 590}, h{540 + k * 290, 800};
        line(sh, el, 62, 46, rgb(0x6aa07a), 4);
        line(el, h, 32, 24, SKIN, 3.5f);
        if (k < 0) mitten(h + V{0, 40}, 1.5f, PI);
        else hand(h + V{0, 24}, el, SKIN, 1.8f);
    }
}
static void her_face() {
    float up = ease(16.95f, 17.35f);
    cam({505, mix(1050.f, 1040.f, ease(16.2f, 18.4f))}, mix(1.28f, 1.42f, ease(16.2f, 18.4f)));
    room();
    box(550, 330, 850, 730, WOOD, 6);  // the window, and the mountain she looks at
    box(575, 355, 825, 705, rgb(0xaed4ea), 4);
    V lo = S({575, 355}), hi = S({825, 705});
    CL = int(lo.x), CT = int(lo.y), CR = min(W - 1, int(hi.x)), CB = int(hi.y);
    mountain({700, 700}, .34f, rgb(0x7f92bd));
    box(575, 675, 825, 705, SNOW, 0);
    CL = 0, CT = 0, CR = W - 1, CB = H - 1;
    line({700, 355}, {700, 705}, 7, 7, WOOD, 2);
    Face f{up < .5f ? .7f : 1.15f, up < .5f ? -.3f : -.08f, up < .5f ? -.6f : -.8f, mix(V{-.3f, 1}, V{1, -.8f}, up), up > 0};
    girl({470 + 10 * up, 1860 - 16 * up}, 4.3f, f, {-64, -70}, {64, -70}, up);
}
static void peak() {  // once, quickly: he finds it, sets out, and grows smaller while the mitten does not
    float go = ease(20.1f, 22.1f);
    cam({540, 960}, 1.0f + .05f * ease(18.4f, 22.1f));
    sky(NIGHT, rgb(0x6c6aa8), 100, 1100);
    for (int i = 0; i < 60; i++) oval({hash(float(i), 91) * 1200 - 60, hash(float(i), 92) * 800}, 2.5f, 2.5f, WHITE, 0, .5f + .5f * std::sin(T * 3 + i));
    mountain({180, 1050}, 1.2f, rgb(0x43508a));
    blob({{-300, 900}, {200, 960}, {620, 1180}, {1350, 1360}, {1350, 2100}, {-300, 2100}}, mix(SNOW, NIGHT, .25f), 4);
    V village{895, 1520};
    glow(village + V{0, -20}, 260, AMBER, .5f);
    for (int i = 0; i < 4; i++) {
        V h = village + V{(i - 1.5f) * 100, (i % 2) * 36.f};
        box(h.x - 30, h.y - 46, h.x + 30, h.y, rgb(0x5a3a48), 3);
        poly({h + V{-42, -42}, h + V{0, -90}, h + V{42, -42}}, SNOW, 3);
        box(h.x - 12, h.y - 34, h.x + 12, h.y - 12, AMBER, 2);
    }
    const float M = 1.45f;  // the mitten's size, the same from the first picture of it to the last
    float s = lerpf(1.35f, .36f, go);
    V start{390, 1300}, f = mix(start, V{660, 1500}, go) + V{0, -26 * std::fabs(std::sin(go * PI * 5))};
    for (int i = 0; i < 6; i++) {
        float u = i / 6.f;
        if (go > u + .08f) print_at(mix(V{360, 1370}, V{660, 1530}, u) + V{i % 2 ? 30.f : -30.f, 0}, lerpf(170, 46, u), -.6f, .45f, .5f + u);
    }
    V lies = start + V{235, 70};  // at his own feet, far from the lights
    float reach = ease(19.0f, 19.4f), lift = ease(19.5f, 19.95f), both = ease(19.8f, 20.15f);
    V rest{215, -60}, down = (lies + V{0, -50} - start) * (1 / 1.35f), chest{0, -310};
    V grip_r{46 * M / s + 34, -310 + 40 * M / s}, grip_l{-60 * M / s - 34, -310 + 40 * M / s};
    V hand_r = mix(mix(rest, down, reach), mix(V{90, -380}, grip_r, both), lift);
    V hand_l = mix(V{-215, -230}, grip_l, both);
    V held = mix(f + hand_r * s + mix(V{0, 50}, V{-66, -26}, smooth(0, .4f, lift)), f + chest * s, both);
    V look = go > 0 ? V{1, .3f} : mix(V{.6f, 1}, V{.3f, .4f}, lift);
    if (lift <= 0) mitten(lies, M, .5f);
    giant(f, s, hand_l, hand_r, look, go > 0 ? 1 : .6f * lift, true, 0, lift > 0 ? M : 0, held);
    for (int i = 0; i < 16 && go > 0; i++) {  // meltwater drips off him
        float u = std::fmod(T * 1.6f + hash(float(i), 41), 1.f);
        V d = f + V{(hash(float(i), 42) - .5f) * 380, -520 + 330 * hash(float(i), 43) + 260 * u * u} * s;
        blob({d + V{0, -30} * max(.55f, s), d + V{11, -4} * max(.55f, s), d + V{0, 9} * max(.55f, s), d + V{-11, -4} * max(.55f, s)}, rgb(0x8fc4f0), 2, 1 - u * u);
    }
    flakes(60, 5, 70, .75f);
    float z = Z;
    cam({540, 960}, 1);
    for (int i = 0; i < 64; i++) {  // a cloudy rim: this is what she pictures
        float a = 2 * PI * i / 64;
        V d = unit(a);
        float k = 1 / std::pow(std::pow(std::fabs(d.x) / 590, 4.f) + std::pow(std::fabs(d.y) / 1020, 4.f), .25f);
        oval(V{540, 960} + d * k, 95 + 30 * hash(float(i), 44), 95 + 30 * hash(float(i), 45), CREAM, 0, .96f);
    }
    Z = z;
}
static void needles() {
    cam({540, mix(1010.f, 1040.f, ease(22.1f, 23.5f))}, T < 23.0f ? 1.6f : 1.04f);
    sky(rgb(0xb4705a), rgb(0x8a5040), 200, 1500);
    if (T < 23.0f) {  // he turns his fork round, and it has become a needle
        glow({540, 900}, 700, AMBER, .2f);
        float turn = ease(22.3f, 22.75f);
        float ang = -PI / 2 + PI * turn;
        V u = unit(ang);
        Man m{2, .8f, {1, turn > .8f ? 1.f : .1f, turn > .8f ? -.5f : .3f, {0, turn > .8f ? 0.f : 1.f}}, 0, 0, false};
        man({540, 1620}, 2.6f, m, {-30, -150}, {56, -150});
        V grip{540 + 56 * 2.6f, 1620 - 150 * 2.6f};
        if (turn < .6f) pitchfork(grip, ang, 1.4f, 330);
        else needle(grip - u * 230, grip + u * 250, 2.0f);
        if (turn >= .6f) {  // with the red yarn already on it
            float on = ease(22.6f, 22.8f);
            for (int i = 0; i < 6; i++) oval(grip + u * (45.f + 26 * i), 17 * on, 30 * on, RED, 2.5f, 1, PI * .75f);
            bend(grip + u * 45, grip + V{-260, 40}, {430, 1560}, 6, RED, on);
            oval({430, 1560}, 56 * on, 52 * on, RED, 3);
        }
        fist_at(grip, 2.6f);
    } else {  // the needles at work, once, close
        float c = std::sin(T * 12);
        V a{470 + 16 * c, 990}, b{610 - 16 * c, 990};
        blob({{330, 1020}, {750, 1020}, {730, 1330}, {350, 1330}}, RED, 4);
        for (int row = 0; row < 6; row++)
            for (int i = 0; i < 9; i++) bend({352.f + i * 44, 1062.f + row * 46}, {374.f + i * 44, 1092.f + row * 46}, {396.f + i * 44, 1062.f + row * 46}, 5, rgb(0xe9685a));
        needle({230, 820 - 50 * c}, b + V{100, 46}, 2.1f);
        needle({850, 820 + 50 * c}, a + V{-100, 46}, 2.1f);
        for (float k : {-1.f, 1.f}) {
            V h{540 + k * 280 + 14 * c, 870 + 30 * c * k};
            line(h + V{k * 70, 30}, h + V{k * 440, 240}, 90, 130, PLUM, 4);
            fist_at(h, 4.6f);
        }
        bend({350, 1320}, {180, 1420}, {300, 1520}, 9, RED);
        oval({330, 1560}, 80, 74, RED, 4);
        for (int i = 0; i < 4; i++) bend({265, 1530.f + i * 22}, {330, 1505.f + i * 22}, {398, 1545.f + i * 22}, 4, rgb(0xe9685a));
    }
}
// The first snow of the next winter, and behind the hill he looks at his hands.
static void winter() {
    float u = ease(23.7f, 26.6f), in = ease(27.0f, 28.3f);
    cam(mix(mix(V{540, 990}, V{540, 960}, u), V{572, 915}, in), mix(mix(1.08f, 1.0f, u), 1.16f, in));
    sky(rgb(0x252f62), rgb(0x9a84b8), 100, 1200);
    float fall = ease(23.7f, 24.85f);  // the new snow lies down on a bare mountain
    V top{900, 1570};
    mountain(top, .8f, mix(rgb(0x2b2a44), rgb(0x485490), fall));
    poly({top + V{-640, 0} * .8f, top + V{-250, -330} * .8f, top + V{-150, -280} * .8f, top + V{40, -560} * .8f, top + V{230, -300} * .8f,
          top + V{330, -370} * .8f, top + V{660, 0} * .8f}, SNOW, 0, .5f * fall);
    float look = ease(26.2f, 26.6f);
    V hl{-228, -640}, hr{228, -640};
    float rise = ease(24.95f, 26.45f);
    V f{540, 1700 + 900 * (1 - rise)};
    const float big = 1.14f;
    giant(f, big, hl, hr, mix(V{0, .2f}, V{1, -.4f}, look), 1, false, 2.6f);
    // she sleeps in the mitten at the right of the picture
    V m = f + (hr + V{0, -30}) * big;
    float br = 4 * std::sin(T * 2);
    float up = ease(26.45f, 26.95f);  // the girl comes last, out of the mitten
    V hd = m + V{-4, -132 + br + 190 * (1 - up)};
    CB = up < 1 ? max(0, min(H - 1, int(S(m + V{0, -80}).y))) : H - 1;
    blob({hd + V{-80, 90}, hd + V{-60, 40}, hd + V{60, 34}, hd + V{80, 96}}, rgb(0x6aa07a), 3.5f);
    oval(hd + V{0, -4}, 66, 64, HAIR, 3);
    oval(hd + V{2, 6}, 54, 52, SKIN, 3);
    blob({hd + V{-54, -2}, hd + V{-40, -46}, hd + V{10, -58}, hd + V{52, -34}, hd + V{56, 0}, hd + V{20, -30}, hd + V{-20, -28}}, HAIR, 2.5f);
    float wake = ease(27.9f, 28.3f);
    face(hd + V{2, 12}, 52, {wake, .5f + .5f * wake, -.2f - .3f * wake, {-1, .3f}});
    if (wake > 0) {  // she waves to him
        V h = hd + V{-92 - 14 * std::sin(T * 9), 6 - 40 * std::fabs(std::cos(T * 9)) * .3f};
        V sh = hd + V{-42, 66};
        line(sh, mix(sh, h, wake), 13, 9, SKIN, 3);
        hand(mix(sh, h, wake), sh, SKIN, wake);
    }
    CB = H - 1;
    blob({m + V{-90, -88}, m + V{-20, -70 + br}, m + V{86, -92}, m + V{70, -40}, m + V{-72, -40}}, RED, 3.5f);
    bend(m + V{-86, -86}, m + V{0, -58 + br}, m + V{82, -90}, 9, rgb(0xa8222c));
    if (wake <= 0)
        for (float k : {-22.f, 30.f}) if (up > .9f) fist_at(m + V{k, -74 + br}, 1.1f);
    for (int i = 0; i < 3 && wake <= 0; i++) {
        float a = std::fmod(T * .5f + i * .33f, 1.f);
        if (up < 1) break;
        V z = hd + V{60 + 50 * a, -50 - 110 * a};
        float r = 9 + 10 * a;
        line(z + V{-r, -r}, z + V{r, -r}, 3.5f, 3.5f, CREAM, 0, 1 - a);
        line(z + V{r, -r}, z + V{-r, r}, 3.5f, 3.5f, CREAM, 0, 1 - a);
        line(z + V{-r, r}, z + V{r, r}, 3.5f, 3.5f, CREAM, 0, 1 - a);
    }
    blob({{-300, 1560}, {200, 1420}, {560, 1500}, {900, 1400}, {1400, 1540}, {1400, 2200}, {-300, 2200}}, mix(rgb(0x3a3550), mix(SNOW, NIGHT, .3f), fall), 4);
    for (int i = 0; i < 5; i++) {
        V h{110.f + i * 215, 1650 + 40 * hash(float(i), 8)};
        house(h, 150, 100, i % 2 ? rgb(0x8a5a68) : rgb(0x56688c), 1);
    }
    pine({40, 1560}, 1.1f), pine({1040, 1580}, 1.2f);
    flakes(90, 7, 80, .85f);
    flakes(110, 15, 330, 1 - .8f * ease(24.7f, 25.3f));  // large flakes, thick, while it settles
}

static void film() {
    if (T >= 2.6f && T < 23.5f) T += .5f;  // the shots' own clock runs half a second ahead, up to the winter
    else if (T >= 23.5f) return winter();
    else return square();
    if (T < 6.1f) trail();
    else if (T < 12.6f) smaller();
    else if (T < 13.9f) thumbprint();
    else if (T < 14.9f) doorstep();
    else if (T < 16.3f) puddle_shot();
    else if (T < 18.5f) her_face();
    else if (T < 22.1f) peak();
    else needles();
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
