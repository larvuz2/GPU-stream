// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V30, "One more pancake": a bear cooks in a tiny clay kitchen, stacks, butters, and pours, and the last flip goes
// so high that it lands on the mouse who was waiting for it. The clay (thumbprints, soft wrap light, movement on
// twos) follows recipe 4 of C++ 3D Styles (petergpt and contributors, MIT).
//
// Every shape is a signed-distance solid with its own up axis, so a disc can spin in the air. Poses advance 12 times
// a second, as stop motion does, so `kitchen FIRST COUNT WIDTH` counts poses, not film frames; `make.py` holds each
// for its share of 30 fps.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static V norm(V a) { return a * (1.0f / len(a)); }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float smooth(float a, float b, float v) { float t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }
static V rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }

static float hash(int x, int y, int z = 0) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 1274126177u;
    h = (h ^ (h >> 13)) * 1103515245u;
    return float((h ^ (h >> 16)) & 0xffffff) / float(0xffffff);
}
static float noise(float x, float y, float z) {
    int ix = int(std::floor(x)), iy = int(std::floor(y)), iz = int(std::floor(z));
    float fx = x - ix, fy = y - iy, fz = z - iz;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
    float v[2];
    for (int k = 0; k < 2; ++k) {
        float a = hash(ix, iy, iz + k), b = hash(ix + 1, iy, iz + k), c = hash(ix, iy + 1, iz + k), d = hash(ix + 1, iy + 1, iz + k);
        v[k] = (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy;
    }
    return v[0] + (v[1] - v[0]) * fz;
}

enum Shape { BALL, DISC, ROD, BOX, RING };
enum Paint { WOOD, TILE, STOVE, PAN, FLAME, CAKE, BUTTER, SYRUP, PLATE, BEAR, MUZZLE, HAT, APRON, DARK, CHEEK, MOUSE, PINK, JAR_R, JAR_G, JAR_B, SKYBLUE, FRAME, SUN, CLOTH, METAL, PAINTS };
static const int colors[PAINTS] = {0xc98b57, 0xf3e3c8, 0x4f9a94, 0x33323c, 0xffa62b, 0xeab063, 0xffe27a, 0x9c4a12, 0xf6f4ee, 0xa8683f,
    0xf0cfa4, 0xfffdf6, 0xd64550, 0x1c1718, 0xf08a80, 0xa7a9b8, 0xf2a3a8, 0xd9483b, 0x6fa84f, 0x4472c4, 0x9fd8f0, 0x8a5a44, 0xffe9a0, 0xd64550, 0xb9bcc6};

// A solid at `c` with half sizes `h` in its own frame (x across, y up); `b` is a rod's far end and `r` its radius.
struct Prim { Shape shape; V c, h, u, v, w, b; float r; Paint paint; V mid; float bound; };

static float sdf(const Prim& p, V q) {
    if (p.shape == ROD) {
        V pa = q - p.c, ba = p.b - p.c;
        float h = clamp01(dot(pa, ba) / dot(ba, ba));
        return len(pa - ba * h) - p.r;
    }
    V d = q - p.c;
    V l = {dot(d, p.u), dot(d, p.v), dot(d, p.w)};
    if (p.shape == BALL) {
        V k = {l.x / p.h.x, l.y / p.h.y, l.z / p.h.z};
        float k0 = len(k), k1 = len({k.x / p.h.x, k.y / p.h.y, k.z / p.h.z});
        return k0 * (k0 - 1) / std::max(k1, 1e-6f);
    }
    if (p.shape == DISC) {
        float a = std::hypot(l.x, l.z) - p.h.x + p.r, b = std::fabs(l.y) - p.h.y + p.r;
        return std::min(std::max(a, b), 0.f) + std::hypot(std::max(a, 0.f), std::max(b, 0.f)) - p.r;
    }
    if (p.shape == RING) return std::hypot(std::hypot(l.x, l.z) - p.h.x, l.y) - p.h.y;
    V e = {std::fabs(l.x) - p.h.x + p.r, std::fabs(l.y) - p.h.y + p.r, std::fabs(l.z) - p.h.z + p.r};
    V o = {std::max(e.x, 0.f), std::max(e.y, 0.f), std::max(e.z, 0.f)};
    return len(o) + std::min(std::max({e.x, e.y, e.z}), 0.f) - p.r;
}

struct Scene {
    std::vector<Prim> prims;
    void add(Shape shape, V c, V h, V up, float r, Paint paint, V b, V mid, float bound) {
        V v = norm(up), u = norm(cross(v, std::fabs(v.z) < .9f ? V{0, 0, 1} : V{1, 0, 0}));
        prims.push_back({shape, c, h, u, v, cross(u, v), b, r, paint, mid, bound});
    }
    void ball(V c, V h, Paint paint, V up = {0, 1, 0}) { add(BALL, c, h, up, 0, paint, c, c, std::max({h.x, h.y, h.z})); }
    void ball(V c, float r, Paint paint) { ball(c, {r, r, r}, paint); }
    void disc(V c, float radius, float half, float r, Paint paint, V up = {0, 1, 0}) {
        add(DISC, c, {radius, half, radius}, up, r, paint, c, c, std::hypot(radius, half));
    }
    void ring(V c, float radius, float thick, Paint paint, V up = {0, 1, 0}) { add(RING, c, {radius, thick, radius}, up, 0, paint, c, c, radius + thick); }
    void rod(V a, V b, float r, Paint paint) { add(ROD, a, {}, {0, 1, 0}, r, paint, b, mix(a, b, .5f), len(b - a) / 2 + r); }
    void box(V c, V half, float r, Paint paint) {
        V up{0, 1, 0};
        prims.push_back({BOX, c, half, {1, 0, 0}, up, {0, 0, 1}, c, r, paint, c, len(half)});
    }
};

static float key(float t, const float* times, const float* values, int n) {
    if (t <= times[0]) return values[0];
    for (int i = 1; i < n; ++i)
        if (t < times[i]) return values[i - 1] + (values[i] - values[i - 1]) * smooth(times[i - 1], times[i], t);
    return values[n - 1];
}

// A thrown thing: where it is between leaving `from` at `t0` and landing on `to` at `t1`, `height` above their line.
static V arc(float t, float t0, float t1, V from, V to, float height) {
    float u = clamp01((t - t0) / (t1 - t0));
    return mix(from, to, u) + V{0, 4 * height * u * (1 - u), 0};
}

static const V PAN_AT{0, 1.32f, .25f}, PLATE_AT{2.5f, 1.02f, .35f}, MOUSE_AT{5.3f, 1.0f, .35f};
static const float FLIP2 = 2.0f, TO_PLATE = 4.3f, BUTTERED = 6.3f, SYRUP_ON = 7.0f, SYRUP_OFF = 9.2f, BIG = 10.4f, LAND = 14.2f, PEEK = 15.3f;

static void cake(Scene& s, V at, V up, float squash = 0, float radius = .66f) {
    s.disc(at, radius * (1 + squash * .18f), .095f * (1 - squash * .4f), .09f, CAKE, up);
}

// The bear stands behind the stove; `hand` is where its right paw holds the pan, `look` turns its head.
static void bear(Scene& s, V hand, float look, float up, bool happy) {
    V b{-1.2f, 0, -.75f};
    s.ball(b + V{0, 1.0f, 0}, {.68f, .95f, .58f}, BEAR);
    s.ball(b + V{.06f, .95f, .3f}, {.5f, .68f, .34f}, APRON);
    V h = b + V{.1f, 2.32f, .08f};
    V f = norm(V{std::sin(look), up, std::cos(look)}), side = norm(cross(V{0, 1, 0}, f)), top = cross(f, side);
    auto p = [&](float a, float u, float o) { return h + side * a + top * u + f * o; };
    s.ball(h, .56f, BEAR);
    s.ball(p(0, -.13f, .46f), {.27f, .21f, .2f}, MUZZLE);
    s.ball(p(0, -.04f, .66f), .08f, DARK);
    for (int a = -1; a <= 1; a += 2) {
        if (happy) s.rod(p(a * .26f, .14f, .5f), p(a * .14f, .17f, .53f), .03f, DARK);
        else s.ball(p(a * .2f, .15f, .5f), .062f, DARK);
        s.ball(p(a * .34f, -.1f, .41f), .09f, CHEEK);
        s.ball(p(a * .4f, .41f, -.02f), .18f, BEAR);
        s.ball(p(a * .4f, .41f, .12f), .1f, MUZZLE);
    }
    s.disc(p(0, .58f, -.02f), .3f, .14f, .05f, HAT, top);
    s.ball(p(0, .88f, -.02f), {.42f, .28f, .42f}, HAT, top);
    V shoulder = b + V{.52f, 1.5f, .15f};
    s.rod(shoulder, hand, .17f, BEAR);
    s.ball(hand, .2f, BEAR);
    s.rod(b + V{-.52f, 1.5f, .12f}, b + V{-.78f, .9f, .42f}, .17f, BEAR);
    s.ball(b + V{-.78f, .86f, .44f}, .19f, BEAR);
}

static void mouse(Scene& s, V at, float look, float nod, bool happy, bool arms) {
    s.ball(at + V{0, .24f, -.05f}, {.27f, .3f, .25f}, MOUSE);
    V h = at + V{0, .68f + nod, .04f};
    V f{std::sin(look), 0, std::cos(look)}, side{f.z, 0, -f.x};
    auto p = [&](float a, float u, float o) { return h + side * a + V{0, u, 0} + f * o; };
    s.ball(h, .28f, MOUSE);
    s.ball(p(0, -.07f, .26f), {.12f, .11f, .14f}, MOUSE);
    s.ball(p(0, -.05f, .4f), .05f, PINK);
    for (int a = -1; a <= 1; a += 2) {
        if (happy) s.rod(p(a * .15f, .07f, .24f), p(a * .07f, .11f, .27f), .018f, DARK);
        else s.ball(p(a * .1f, .07f, .25f), .036f, DARK);
        s.disc(p(a * .25f, .27f, -.03f), .19f, .035f, .03f, MOUSE, f + V{0, .2f, 0});
        s.disc(p(a * .25f, .27f, .01f), .12f, .015f, .012f, PINK, f + V{0, .2f, 0});
        for (int w = 0; w < 2; ++w) s.rod(p(a * .08f, -.1f - .03f * w, .33f), p(a * .36f, -.07f - .1f * w, .3f), .006f, DARK);
        if (arms) {
            s.rod(at + V{a * .2f, .36f, .05f}, at + V{a * .3f, .56f, .3f}, .06f, MOUSE);
            V paw = at + V{a * .3f, .58f, .31f};
            s.ball(paw, .07f, PINK);
            s.rod(paw + V{0, -.1f, .03f}, paw + V{0, .36f, .03f}, .025f, METAL);
            if (a < 0) for (int k = -1; k <= 1; ++k) s.rod(paw + V{k * .05f, .36f, .03f}, paw + V{k * .05f, .52f, .03f}, .014f, METAL);
            else s.ball(paw + V{0, .45f, .03f}, {.06f, .13f, .02f}, METAL);
        }
    }
}

static void room(Scene& s, float t) {
    s.box({2, 5.5f, -2.4f}, {9, 5.6f, .2f}, .02f, TILE);
    s.box({.15f, 4.2f, -2.18f}, {.95f, .85f, .07f}, .05f, FRAME);
    s.box({.15f, 4.2f, -2.1f}, {.82f, .72f, .03f}, .02f, SKYBLUE);
    s.ball({.55f, 4.55f, -2.05f}, {.22f, .22f, .04f}, SUN);
    s.box({.15f, 4.2f, -2.05f}, {.035f, .74f, .02f}, .01f, FRAME);
    s.box({2.75f, 3.45f, -2.0f}, {1.25f, .07f, .25f}, .04f, WOOD);
    const Paint jars[3] = {JAR_R, JAR_G, JAR_B};
    for (int i = 0; i < 3; ++i) {
        float x = 1.95f + i * .78f, tall = .26f + .06f * (i & 1);
        s.disc({x, 3.52f + tall, -2.0f}, .25f, tall, .12f, jars[i]);
        s.disc({x, 3.57f + 2 * tall, -2.0f}, .2f, .06f, .04f, WOOD);
    }
    for (int i = 0; i < 3; ++i) {
        V at{-2.6f + i * .7f, 3.7f - .15f * i, -2.12f};
        s.rod(at + V{0, .65f, 0}, at + V{0, .28f, 0}, .05f, DARK);
        s.disc(at, .3f - .03f * i, .07f, .05f, METAL, {0, 0, 1});
    }
    // The stove, its burner, and the flames under the pan.
    s.box({0, .5f, .15f}, {.95f, .5f, .8f}, .14f, STOVE);
    for (int i = -1; i <= 1; ++i) s.ball({i * .42f, .72f, .98f}, {.11f, .11f, .07f}, HAT);
    s.ring({0, 1.04f, .25f}, .55f, .055f, DARK);
    if (t < 9.6f)
        for (int i = 0; i < 9; ++i) {
            float a = i * .698f, tall = .09f + .07f * hash(i, int(t * 12));
            s.ball({.62f * std::cos(a), 1.04f + tall, .25f + .62f * std::sin(a)}, {.07f, tall, .07f}, FLAME);
        }
    // The table the plate stands on, and the mouse's end of it.
    s.box({3.9f, .9f, .35f}, {2.55f, .08f, .95f}, .05f, CLOTH);
    for (float x : {1.55f, 6.25f}) s.rod({x, 0, 1.0f}, {x, .86f, 1.0f}, .1f, WOOD);
    s.disc(PLATE_AT + V{0, -.01f, 0}, .84f, .035f, .03f, PLATE);
    s.ring(PLATE_AT + V{0, .03f, 0}, .8f, .03f, JAR_B);
}

static Scene build(float t) {
    Scene s;
    room(s, t);

    // The pan dips before each throw and jerks up with it.
    const float pt[] = {0, .06f, 1.35f, 1.8f, 2.0f, 2.25f, 3.9f, 4.3f, 4.55f, 9.8f, 10.3f, 10.55f, 11.2f};
    const float py[] = {.14f, 0, 0, -.1f, .2f, 0, 0, .18f, 0, 0, -.18f, .42f, 0};
    float lift = key(t, pt, py, 13), tip = smooth(3.9f, 4.3f, t) - smooth(4.6f, 5.1f, t);
    V pan = PAN_AT + V{tip * .35f, lift + tip * .25f, 0};
    V panup = norm(V{tip * .35f - lift * .5f, 1, 0});
    s.disc(pan, .84f, .07f, .05f, PAN, panup);
    s.ring(pan + panup * .11f, .84f, .075f, PAN, panup);
    V grip = pan + V{-1.0f, .12f, -.25f};
    s.rod(pan + V{-.82f, .06f, -.12f}, grip + V{-.12f, .02f, -.04f}, .09f, DARK);

    bool up = (t > FLIP2 + .15f && t < 3.1f) || (t > BIG + .1f && t < BIG + 1.3f);
    float look = (t < TO_PLATE ? .25f : t < BIG ? .75f : t < LAND ? .35f : .8f);
    bear(s, grip, look, up ? .75f : t < 1.2f ? .5f : .05f, t > SYRUP_ON && t < 9.8f);

    // The first cake is already in the air when the film opens.
    V rest = pan + panup * .16f;
    if (t < 1.25f) {
        float u = (t + .45f) / 1.7f, spin = 6.2832f * smooth(0, 1, u);
        cake(s, arc(t, -.45f, 1.25f, rest, rest, 1.55f), {0, std::cos(spin), std::sin(spin)});
    } else if (t < FLIP2) {
        cake(s, rest, panup, 1 - smooth(1.25f, 1.65f, t));
    } else if (t < 3.45f) {
        float spin = 12.5664f * smooth(FLIP2, 3.45f, t);
        cake(s, arc(t, FLIP2, 3.45f, rest, rest, 2.1f), {0, std::cos(spin), std::sin(spin)});
    } else if (t < TO_PLATE) {
        cake(s, rest, panup, 1 - smooth(3.45f, 3.85f, t));
    }

    // It hops to the plate, onto the three that are there already.
    int stacked = 3 + (t >= 5.2f);
    float wobble = t >= 5.2f && t < 5.9f ? std::sin((t - 5.2f) * 18) * (5.9f - t) * .12f : 0;
    for (int i = 0; i < stacked; ++i) {
        float lean = wobble * i * .35f;
        cake(s, PLATE_AT + V{(hash(i, 3) - .5f) * .1f + lean * .3f, .135f + i * .185f, (hash(i, 7) - .5f) * .1f}, {-lean * .3f, 1, 0});
    }
    V top = PLATE_AT + V{wobble * .35f, .135f + 4 * .185f, 0};
    if (t >= TO_PLATE && t < 5.2f) {
        float spin = 6.2832f * smooth(TO_PLATE, 5.2f, t);
        cake(s, arc(t, TO_PLATE, 5.2f, rest, top + V{0, -.185f, 0}, 1.1f), {std::sin(spin), std::cos(spin), 0});
    }

    // A pat of butter drops and bounces.
    if (t >= 5.7f) {
        float fall = clamp01((t - 5.7f) / .6f), bounce = t > BUTTERED && t < 6.6f ? .16f * std::sin((t - BUTTERED) / .3f * 3.14159f) : 0;
        s.box(top + V{0, -.02f + 1.1f * (1 - fall * fall) + bounce, 0}, {.17f, .085f, .17f}, .05f, BUTTER);
    }

    // The jug tips, a thread of syrup falls, spreads over the top, and runs down the sides.
    float in = smooth(6.4f, 7.0f, t) - smooth(9.2f, 9.8f, t);
    if (in > 0) {
        float pour = smooth(6.7f, 7.0f, t) - smooth(SYRUP_OFF, 9.5f, t);
        V jug = mix(PLATE_AT + V{1.9f, 2.5f, 0}, PLATE_AT + V{.55f, 1.85f, 0}, in);
        V axis = norm(V{-1.1f * pour - .1f, 1.1f - .6f * pour, 0});
        s.disc(jug, .3f, .36f, .16f, JAR_R, axis);
        s.disc(jug + axis * .4f, .18f, .08f, .05f, HAT, axis);
        s.ring(jug + V{.32f, 0, 0}, .2f, .05f, HAT, {0, 0, 1});
        if (pour > .5f) s.rod(jug + axis * .46f, top + V{0, .08f, 0}, .042f + .008f * std::sin(t * 30), SYRUP);
    }
    float spread = smooth(SYRUP_ON, SYRUP_OFF, t);
    if (t >= SYRUP_ON) {
        s.disc(top + V{0, -.088f, 0}, .16f + .48f * spread, .03f, .028f, SYRUP);
        for (int i = 0; i < 9; ++i) {
            float a = .35f + i * .72f, run = smooth(7.5f + .2f * i * .6f, 9.0f + .2f * i * .6f, t);
            if (run <= 0) continue;
            V edge = top + V{.66f * std::cos(a), -.1f, .66f * std::sin(a)};
            V end = edge + V{.02f * std::cos(a), -(.2f + .48f * hash(i, 11)) * run, .02f * std::sin(a)};
            s.rod(edge, end, .048f, SYRUP);
            s.ball(end, .065f, SYRUP);
        }
    }

    // The last throw: up and out of sight, and then down on the mouse.
    V perch = MOUSE_AT + V{0, .02f, -.05f};
    if (t >= BIG && t < 11.5f) {
        float u = (t - BIG) / 1.1f, spin = 18.85f * u;
        cake(s, rest + V{.6f * u, 6.5f * (1 - (1 - u) * (1 - u)), 0}, {0, std::cos(spin), std::sin(spin)}, 0, .82f);
    }
    if (t >= 12.9f && t < LAND) {
        float u = (t - 12.9f) / (LAND - 12.9f), spin = 6.2832f * (1 - u) * (1 - u);
        cake(s, perch + V{0, .85f + 2.3f * (1 - u * u * .6f - u * .4f), .05f}, {0, std::cos(spin), std::sin(spin)}, 0, .82f);
    }
    if (t < LAND) {
        float nod = .025f * std::sin(t * 7), aim = t < 11.6f ? -.75f : t < 13.3f ? -.1f : 0;
        mouse(s, MOUSE_AT, aim, nod, false, true);
    } else {
        float settle = smooth(LAND, LAND + .5f, t), squash = .2f * std::sin(std::min(1.f, (t - LAND) / .5f) * 3.14159f);
        // The cake drapes over the mouse like a hat: a flat dome and a soft rim.
        // The mouse pushes the cake up as its head comes out.
        V crown = perch + V{0, .74f - .1f * squash - .06f * settle + .14f * smooth(PEEK, PEEK + .45f, t), 0};
        V tilt = norm(V{.1f, 1, .12f});
        s.disc(crown, .86f + .1f * squash, .11f, .1f, CAKE, tilt);
        s.ball(crown + tilt * .06f, {.66f, .2f, .64f}, CAKE, tilt);
        // It lands bare. Syrup falls from above and spreads, and reaches over the rim where it is lowest.
        float fill = smooth(LAND + .3f, LAND + .8f, t), pour = clamp01((t - LAND - .15f) / .2f), tail = clamp01((t - LAND - .7f) / .15f);
        V top = crown + tilt * .2f, high = top + V{0, 2.8f, 0};
        if (pour > 0 && tail < 1) {
            V head = mix(high, top, pour);
            s.rod(mix(high, top, tail), head, .06f + .012f * std::sin(t * 30), SYRUP);
            s.ball(head, .09f, SYRUP);
        }
        if (pour >= 1) s.disc(top, .14f + .54f * fill, .07f, .065f, SYRUP, tilt);
        const float da[4] = {.55f, 1.2f, 1.95f, 2.6f}, dl[4] = {.2f, .07f, .24f, .1f};
        for (int i = 0; i < 4 && fill >= 1; ++i) {
            V out{std::cos(da[i]), 0, std::sin(da[i])};
            V flat = norm(out - tilt * dot(out, tilt));
            V brim = crown + flat * .64f + tilt * .2f, lip = crown + flat * .87f + tilt * .08f;
            V end = lip + V{0, -.04f - dl[i] * smooth(LAND + .8f, LAND + 2.2f, t), 0} + out * .02f;
            s.ball(brim, {.16f, .07f, .16f}, SYRUP, tilt);
            s.rod(brim, lip, .075f, SYRUP);
            s.rod(lip, end, .05f, SYRUP);
            s.ball(end, .068f, SYRUP);
        }
        s.ball(MOUSE_AT + V{0, .25f, -.05f}, {.27f, .3f, .25f}, MOUSE);
        for (int a = -1; a <= 1; a += 2) {
            s.ball(MOUSE_AT + V{a * .36f, .08f, .5f}, .09f, PINK);
            s.rod(MOUSE_AT + V{a * .5f, .08f, .65f}, MOUSE_AT + V{a * .95f, .06f, .5f}, .025f, METAL);
        }
        float out = smooth(PEEK, PEEK + .45f, t);
        if (out > 0) {
            V head = MOUSE_AT + V{0, .15f - .1f * (1 - out), .25f + .4f * out};
            V h = head + V{0, .2f, 0};
            s.ball(h, .27f, MOUSE);
            s.ball(h + V{0, -.07f, .25f}, {.12f, .11f, .13f}, MOUSE);
            s.ball(h + V{0, -.04f, .39f}, .05f, PINK);
            for (int a = -1; a <= 1; a += 2) {
                if (t > 16.2f) {
                    V eye = h + V{a * .11f, .06f, .26f};
                    s.rod(eye + V{-.05f, 0, 0}, eye + V{0, .05f, .02f}, .016f, DARK);
                    s.rod(eye + V{0, .05f, .02f}, eye + V{.05f, 0, 0}, .016f, DARK);
                } else s.ball(h + V{a * .1f, .07f, .25f}, .04f, DARK);
                s.disc(h + V{a * .29f, .17f, .05f}, .17f, .035f, .03f, MOUSE, {0, .15f, 1});
                s.disc(h + V{a * .29f, .17f, .09f}, .11f, .015f, .012f, PINK, {0, .15f, 1});
                for (int w = 0; w < 2; ++w) s.rod(h + V{a * .08f, -.1f - .03f * w, .32f}, h + V{a * .36f, -.07f - .1f * w, .3f}, .006f, DARK);
            }
        }
        // The butter comes last, and bounces once before the mouse looks out.
        if (t >= LAND + .7f) {
            float fall = clamp01((t - LAND - .7f) / .25f), hop = clamp01((t - LAND - .95f) / .2f);
            float lift = 2.4f * (1 - fall * fall) + .2f * std::sin(hop * 3.14159f);
            s.box(crown + V{.05f, .34f + lift, .05f}, {.14f, .07f, .14f}, .04f, BUTTER);
        }
    }
    return s;
}

struct Hit { float t; const Prim* p; V at, n; };

static bool near_ray(const Prim& p, V o, V d, float& a, float& b) {
    V m = o - p.mid;
    float along = dot(m, d), disc = along * along - dot(m, m) + p.bound * p.bound;
    if (disc < 0) return false;
    float r = std::sqrt(disc);
    a = std::max(0.f, -along - r); b = -along + r;
    return b > a;
}

static Hit trace(const std::vector<Prim>& all, V o, V d) {
    Hit h{60, nullptr, {}, {0, 1, 0}};
    bool ground = false;
    if (d.y < -1e-4f && -o.y / d.y < h.t) { h.t = -o.y / d.y; ground = true; }
    for (const Prim& p : all) {
        float a, b;
        if (!near_ray(p, o, d, a, b) || a >= h.t) continue;
        float t = a;
        for (int i = 0; i < 80 && t < b && t < h.t; ++i) {
            float e = sdf(p, o + d * t);
            if (e < .0012f) { h.t = t; h.p = &p; ground = false; break; }
            t += e;
        }
    }
    h.at = o + d * h.t;
    if (h.p) {
        const float e = .003f;
        V q = h.at;
        h.n = norm({sdf(*h.p, q + V{e, 0, 0}) - sdf(*h.p, q - V{e, 0, 0}), sdf(*h.p, q + V{0, e, 0}) - sdf(*h.p, q - V{0, e, 0}),
                    sdf(*h.p, q + V{0, 0, e}) - sdf(*h.p, q - V{0, 0, e})});
    } else if (!ground) h.t = 1e9f;
    return h;
}

static float shadow(const std::vector<Prim>& all, V o, V l) {
    float vis = 1;
    for (const Prim& p : all) {
        Prim wide = p;
        wide.bound = p.bound + .3f;
        float a, b;
        if (!near_ray(wide, o, l, a, b)) continue;
        float t = std::max(a, .03f);
        for (int i = 0; i < 24 && t < b; ++i) {
            float e = sdf(p, o + l * t);
            vis = std::min(vis, clamp01(8 * e / t));
            if (vis < .02f) return 0;
            t += std::clamp(e, .03f, .4f);
        }
    }
    return vis;
}

static float occlusion(const std::vector<Prim>& all, V p, V n) {
    V q = p + n * .2f;
    float near = q.y;
    for (const Prim& s : all) {
        V m = q - s.mid;
        float reach = s.bound + .4f;
        if (dot(m, m) < reach * reach) near = std::min(near, sdf(s, q));
    }
    return clamp01(.3f + .7f * near / .2f);
}

// Camera keys: time, eye, target. Two keys a twelfth of a second apart are a cut.
struct Key { float t; V eye, at; };
static const Key KEYS[] = {
    {0.0f, {.55f, 3.0f, 6.0f}, {-.3f, 2.35f, 0}},
    {1.9f, {.3f, 2.9f, 5.7f}, {-.35f, 2.2f, 0}},
    {2.6f, {.3f, 3.0f, 7.0f}, {-.25f, 2.75f, 0}},
    {3.4f, {.3f, 3.0f, 6.6f}, {-.2f, 2.3f, 0}},
    {4.2f, {.8f, 3.1f, 6.6f}, {.4f, 2.0f, 0}},
    {5.2f, {2.8f, 2.9f, 5.0f}, {2.45f, 1.75f, .3f}},
    {6.4f, {2.9f, 2.7f, 4.5f}, {2.6f, 1.85f, .3f}},
    {7.4f, {2.7f, 2.55f, 3.9f}, {2.55f, 1.6f, .3f}},
    {9.3f, {2.35f, 2.2f, 3.5f}, {2.5f, 1.45f, .3f}},
    {9.75f, {.4f, 3.0f, 6.4f}, {-.35f, 2.2f, 0}},
    {10.5f, {.4f, 3.0f, 6.2f}, {-.3f, 2.2f, 0}},
    {11.45f, {.6f, 2.2f, 6.6f}, {.1f, 4.0f, -.4f}},
    {11.55f, {5.1f, 2.1f, 3.6f}, {5.3f, 1.72f, .3f}},
    {12.8f, {5.25f, 2.0f, 3.25f}, {5.3f, 1.7f, .3f}},
    {13.5f, {5.1f, 2.1f, 4.9f}, {5.3f, 2.25f, .3f}},
    {14.4f, {5.15f, 2.2f, 4.4f}, {5.3f, 1.65f, .3f}},
    {15.3f, {5.2f, 2.35f, 4.3f}, {5.3f, 1.55f, .35f}},
    {18.0f, {5.05f, 2.15f, 4.0f}, {5.3f, 1.55f, .4f}},
};

static void frame(int n, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = n / 12.f;
    Scene s = build(t);
    int k = 0, last = int(sizeof KEYS / sizeof *KEYS) - 1;
    while (k < last - 1 && t >= KEYS[k + 1].t) ++k;
    float u = smooth(KEYS[k].t, KEYS[k + 1].t, t);
    V eye = mix(KEYS[k].eye, KEYS[k + 1].eye, u), target = mix(KEYS[k].at, KEYS[k + 1].at, u);
    // Once the last cake is out of sight, the mouse is the picture: the bear is not left alone under it.
    if (t >= 11.0f && t < 11.55f) eye = V{5.1f, 2.1f, 3.6f}, target = V{5.3f, 1.72f, .3f};
    V f = norm(target - eye), r = norm(cross(f, V{0, 1, 0})), up = cross(r, f);
    float th = std::tan(25.f * 3.14159265f / 180);
    V sun = norm({-.45f, .72f, .55f});
    std::vector<V> col(size_t(W) * H);
    std::vector<float> depth(col.size());
    float focus = len(target - eye);
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            float sy = (1 - 2 * (y + .5f) / H) * th, sx = (2 * (x + .5f) / W - 1) * th * W / H;
            V d = norm(f + r * sx + up * sy);
            Hit h = trace(s.prims, eye, d);
            V c = rgb(0xffe3c2);
            if (h.t < 1e8f) {
                Paint paint = h.p ? h.p->paint : WOOD;
                V a = rgb(colors[paint]), q = h.at;
                if (!h.p) a = rgb(0xb5764a) * (std::fmod(q.x + 40, .9f) < .03f ? .7f : .93f + .14f * noise(q.x * 3, 0, q.z * 18));
                if (paint == TILE && h.p) {
                    float gx = q.x * 1.6f, gy = q.y * 1.6f;
                    bool line = gx - std::floor(gx) < .05f || gy - std::floor(gy) < .05f;
                    a = line ? rgb(0xcdb89a) : ((int(std::floor(gx)) + int(std::floor(gy))) & 1) ? rgb(0xf6e7cd) : rgb(0xf0c9a0);
                }
                if (paint == CLOTH) {
                    int cx = int(std::floor(q.x * 3.2f)) & 1, cz = int(std::floor(q.z * 3.2f)) & 1;
                    a = cx && cz ? rgb(0xc8323e) : cx || cz ? rgb(0xea8a8a) : rgb(0xfbf1e6);
                }
                if (paint == CAKE) {
                    // Golden on its faces, pale round the side, and mottled where it met the pan.
                    float face = smooth(.6f, .9f, std::fabs(dot(h.n, h.p->v)));
                    a = mix(rgb(0xf3cc85), rgb(0xd5832f), face * (.55f + .6f * noise(q.x * 7, q.y * 7, q.z * 7)));
                }
                // Thumbprints: ridges that swirl in patches, over a lumpy surface.
                V b = q * 9.f;
                V bump = {noise(b.x, b.y, b.z) - .5f, noise(b.x + 31, b.y, b.z) - .5f, noise(b.x, b.y + 17, b.z) - .5f};
                float print = std::sin(noise(q.x * 2.6f, q.y * 2.6f, q.z * 2.6f) * 46) * smooth(.52f, .72f, noise(q.x * 1.9f, q.y * 1.9f, q.z * 1.9f + 5));
                V nn = norm(h.n + bump * .26f + V{print, print * .5f, print} * .08f);
                float lit = std::max(0.f, dot(h.n, sun)) > 0 ? shadow(s.prims, q + h.n * .02f, sun) : 0;
                float ao = occlusion(s.prims, q, h.n);
                float wrap = clamp01((dot(nn, sun) + .25f) / 1.25f) * (.3f + .7f * lit);
                V light = V{1.0f, .90f, .76f} * (wrap * .82f) + V{.40f, .42f, .54f} * ((.6f + .4f * nn.y) * ao) + V{.10f, .07f, .05f};
                if (t < 9.6f) {
                    V L = V{0, 1.1f, .25f} - q;
                    float r2 = dot(L, L);
                    light = light + V{1.f, .45f, .1f} * (std::max(0.f, dot(nn, L) / std::sqrt(r2)) * .5f / (1 + 2 * r2));
                }
                // The underside of a thrown cake would read as a black hole against the lit wall.
                if (paint == CAKE) light = light + V{.22f, .2f, .18f};
                c = a * light;
                float gloss = paint == SYRUP ? .8f : paint == PAN || paint == METAL || paint == PLATE ? .3f : .09f;
                float shine = paint == SYRUP ? 60.f : 22.f;
                c = c + V{1.f, .95f, .85f} * (gloss * std::pow(std::max(0.f, dot(norm(sun - d), nn)), shine) * lit);
                if (paint == SYRUP) c = c + rgb(0x8a3a00) * (.25f * std::max(0.f, dot(nn, V{0, 0, 1})));
                if (paint == FLAME) c = mix(rgb(0xff5a1f), rgb(0xffe27a), clamp01((q.y - 1.04f) * 5));
                if (paint == SUN) c = rgb(0xffdf6b);
                if (paint == SKYBLUE) c = rgb(0x9fd8f0) * (1.05f - .05f * q.y);
                if (paint == DARK && h.n.y + h.n.z > 1.1f) c = c + V{.25f, .25f, .28f} * std::pow(std::max(0.f, dot(norm(sun - d), h.n)), 30.f);
            }
            col[size_t(y) * W + x] = c;
            depth[size_t(y) * W + x] = std::min(h.t, 60.f);
        }

    // A small-scale lens: what is well off the focus, near or far, goes soft.
    out.assign(size_t(W) * H * 3, 0);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            size_t i = size_t(y) * W + x;
            float blur = std::min(1.f, std::max(0.f, std::fabs(depth[i] - focus) - .7f) / 3.5f) * W / 200.f;
            V c = col[i];
            if (blur > .7f) {
                V sum = c;
                float count = 1;
                for (int j = 0; j < 16; ++j) {
                    float a = j * 2.39996f, rad = blur * std::sqrt((j + .5f) / 16);
                    int px = std::clamp(x + int(std::lround(std::cos(a) * rad)), 0, W - 1), py = std::clamp(y + int(std::lround(std::sin(a) * rad)), 0, H - 1);
                    size_t q = size_t(py) * W + px;
                    if (depth[q] > focus - .7f || depth[i] < focus) { sum = sum + col[q]; count += 1; }
                }
                c = sum * (1 / count);
            }
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f, fall = 1 - .42f * (ux * ux + uy * uy);
            float grain = (hash(x, y, n) - .5f) * .025f;
            uint8_t* o = &out[i * 3];
            o[0] = uint8_t(clamp01(c.x * fall + grain) * 255 + .5f);
            o[1] = uint8_t(clamp01(c.y * fall + grain) * 255 + .5f);
            o[2] = uint8_t(clamp01(c.z * fall + grain) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: kitchen FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
