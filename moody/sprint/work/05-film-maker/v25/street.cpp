// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// One street, drawn six ways. The geometry and the motion are one signed-distance scene; a look is only how the
// hits are shaded. The looks follow the recipes of C++ 3D Styles (petergpt and contributors, MIT): thumbprint
// clay (4), wet streets at night (503), ink wash (473), papel picado (286), and blueprint (526).
//
//   street FIRST COUNT WIDTH > frames.rgb     (30 fps, 9:16, packed RGB)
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
static float noise(float x, float y, float z = 0) {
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
static float fbm(float x, float y) { return noise(x, y) * .57f + noise(x * 2.1f, y * 2.1f) * .29f + noise(x * 4.3f, y * 4.3f) * .14f; }

enum Mat { SKY, ROAD, WALK, WALL, AWNING, SIGN, POLE, LAMP, TRUNK, LEAF, TAXI, GLASS, TYRE, HEADLIGHT, COAT, SKIN, UMBRELLA, BOOT };

// A rounded box (b half sizes, r rounding) or a capsule from c to d of radius r.
struct Prim { int cap; V c, b; float r; int mat, id; V lo, hi; };

static float sdf(const Prim& p, V q) {
    if (p.cap == 2) {
        V d = q - p.c;
        V k = {d.x / p.b.x, d.y / p.b.y, d.z / p.b.z};
        float e = (len(k) - 1) * p.b.y;
        float scallop = .07f * std::fabs(std::sin(std::atan2(d.z, d.x) * 4));
        return std::max({e, -(e + .05f), scallop - d.y});
    }
    if (p.cap) {
        V pa = q - p.c, ba = p.b - p.c;
        float h = clamp01(dot(pa, ba) / dot(ba, ba));
        return len(pa - ba * h) - p.r;
    }
    V d = {std::fabs(q.x - p.c.x) - p.b.x + p.r, std::fabs(q.y - p.c.y) - p.b.y + p.r, std::fabs(q.z - p.c.z) - p.b.z + p.r};
    V o = {std::max(d.x, 0.f), std::max(d.y, 0.f), std::max(d.z, 0.f)};
    return len(o) + std::min(std::max({d.x, d.y, d.z}), 0.f) - p.r;
}

struct Scene {
    std::vector<Prim> prims;
    int next = 1;
    void box(V c, V half, float r, int mat, int id = 0) {
        prims.push_back({0, c, half, r, mat, id ? id : next++, c - half, c + half});
    }
    void rod(V a, V b, float r, int mat, int id = 0) {
        V lo = {std::min(a.x, b.x) - r, std::min(a.y, b.y) - r, std::min(a.z, b.z) - r};
        V hi = {std::max(a.x, b.x) + r, std::max(a.y, b.y) + r, std::max(a.z, b.z) + r};
        prims.push_back({1, a, b, r, mat, id ? id : next++, lo, hi});
    }
    // The top half of a flattened ball, open below: cap type 2.
    void dome(V c, V radii, int mat, int id) { prims.push_back({2, c, radii, 0, mat, id, {c.x - radii.x, c.y - .05f, c.z - radii.z}, c + radii}); }
    void ball(V c, float r, int mat, int id = 0) { rod(c, c + V{0, .001f, 0}, r, mat, id); }
};

static Scene build(float t) {
    Scene s;
    for (int side = -1; side <= 1; side += 2) {
        float z = 6;
        for (int i = 0; z > -90; ++i) {
            float w = 3.4f + 2.6f * hash(i, side, 1), h = 5.0f + 5.5f * hash(i, side, 2), back = .5f * hash(i, side, 3);
            float x = side * (6.3f + back);
            s.box({x, h / 2, z - w / 2}, {1.7f, h / 2, w / 2 - .06f}, .12f, WALL, 100 + i * 2 + (side > 0));
            s.box({x, h + .12f, z - w / 2}, {1.85f, .14f, w / 2 - .02f}, .08f, AWNING, 300 + i * 2 + (side > 0));
            if (hash(i, side, 4) > .35f) s.box({side * (4.5f + back), 2.45f, z - w / 2}, {.55f, .09f, w * .34f}, .07f, AWNING);
            if (hash(i, side, 5) > .45f) s.box({side * (4.35f + back), 3.5f + hash(i, side, 6), z - w * .25f}, {.28f, .7f, .08f}, .05f, SIGN);
            z -= w;
        }
        s.box({side * 4.3f, .08f, -42}, {1.2f, .08f, 50}, .05f, WALK, 7 + side);
        for (int i = 0; i < 9; ++i) {
            float pz = -5.0f - i * 9.5f - (side > 0 ? 4.5f : 0);
            s.rod({side * 3.45f, 0, pz}, {side * 3.45f, 3.6f, pz}, .06f, POLE);
            s.rod({side * 3.45f, 3.6f, pz}, {side * 2.95f, 3.75f, pz}, .045f, POLE);
            s.ball({side * 2.9f, 3.62f, pz}, .17f, LAMP);
            float tz = pz - 4.6f;
            s.rod({side * 3.75f, 0, tz}, {side * 3.75f, 1.7f, tz}, .11f, TRUNK);
            int id = 500 + i * 2 + (side > 0);
            s.ball({side * 3.75f, 2.3f, tz}, .68f, LEAF, id);
            s.ball({side * 3.55f, 2.85f, tz + .2f}, .46f, LEAF, id);
            s.ball({side * 3.95f, 1.95f, tz - .25f}, .44f, LEAF, id);
        }
    }
    // Two taxis come up the left lane, one behind the other, and pass the camera near 9 s and 17 s.
    float tz = t < 10 ? -55 + 5 * t : -105 + 5 * t;
    float x = -1.55f;
    s.box({x, .66f, tz}, {.82f, .32f, 1.7f}, .22f, TAXI, 900);
    s.box({x, 1.17f, tz - .15f}, {.72f, .3f, .9f}, .24f, TAXI, 900);
    s.box({x, 1.19f, tz - .15f}, {.745f, .19f, .74f}, .1f, GLASS, 901);
    s.box({x, 1.55f, tz - .15f}, {.24f, .09f, .12f}, .05f, SIGN, 902);
    for (int a = -1; a <= 1; a += 2) {
        for (int b = -1; b <= 1; b += 2) s.rod({x + a * .7f, .34f, tz + b * 1.08f}, {x + a * .84f, .34f, tz + b * 1.08f}, .34f, TYRE);
        s.ball({x + a * .5f, .68f, tz + 1.64f}, .13f, HEADLIGHT);
    }
    // The walker keeps a steady pace: two steps a second, on the beat of the tune.
    float wz = -6.6f - 1.15f * t, wx = 1.0f, ph = t * 6.2831853f, bob = .05f * std::fabs(std::sin(ph));
    for (int a = -1; a <= 1; a += 2) {
        float swing = std::sin(ph) * a * .34f, lift = std::max(0.f, std::cos(ph) * a) * .13f;
        V hip = {wx + a * .13f, .92f + bob, wz}, foot = {wx + a * .15f, .12f + lift, wz - swing};
        s.rod(hip, foot, .095f, BOOT, 950);
        s.ball(foot + V{0, 0, -.07f}, .13f, BOOT, 950);
    }
    s.rod({wx, 1.0f + bob, wz}, {wx, 1.55f + bob, wz}, .29f, COAT, 951);
    s.rod({wx, .88f + bob, wz}, {wx, 1.15f + bob, wz}, .33f, COAT, 951);
    s.ball({wx, 1.98f + bob, wz}, .23f, SKIN, 952);
    s.rod({wx + .27f, 1.5f + bob, wz}, {wx + .16f, 1.55f + bob, wz - .2f}, .08f, COAT, 951);
    s.rod({wx + .16f, 1.55f + bob, wz - .2f}, {wx + .06f, 2.5f + bob, wz}, .025f, POLE);
    s.dome({wx + .05f, 2.28f + bob, wz}, {.98f, .52f, .98f}, UMBRELLA, 953);
    s.ball({wx + .05f, 2.83f + bob, wz}, .055f, POLE);
    // A balloon tied to nothing in particular rises out of a doorway.
    V bl = {-3.1f + .25f * std::sin(t * 1.3f), 2.2f + .22f * t, -13.5f - .75f * t};
    s.ball(bl, .34f, UMBRELLA, 960);
    s.rod(bl + V{0, -.34f, 0}, bl + V{.08f, -1.2f, 0}, .012f, POLE);
    return s;
}

struct Hit { float t; int mat, id; V p, n; };

static bool slab(const Prim& p, V o, V inv, float& a, float& b) {
    float x0 = (p.lo.x - o.x) * inv.x, x1 = (p.hi.x - o.x) * inv.x;
    float y0 = (p.lo.y - o.y) * inv.y, y1 = (p.hi.y - o.y) * inv.y;
    float z0 = (p.lo.z - o.z) * inv.z, z1 = (p.hi.z - o.z) * inv.z;
    a = std::max({std::min(x0, x1), std::min(y0, y1), std::min(z0, z1), 0.f});
    b = std::min({std::max(x0, x1), std::max(y0, y1), std::max(z0, z1)});
    return b > a;
}

static Hit trace(const std::vector<const Prim*>& list, V o, V d, float far = 90) {
    Hit h{far, SKY, 0, {}, {0, 1, 0}};
    const Prim* best = nullptr;
    V inv = {1 / (d.x == 0 ? 1e-6f : d.x), 1 / (d.y == 0 ? 1e-6f : d.y), 1 / (d.z == 0 ? 1e-6f : d.z)};
    if (d.y < -1e-4f) {
        float t = -o.y / d.y;
        if (t > 0 && t < h.t) { h.t = t; h.mat = ROAD; h.id = 3; }
    }
    for (const Prim* p : list) {
        float a, b;
        if (!slab(*p, o, inv, a, b) || a >= h.t) continue;
        float t = a;
        for (int i = 0; i < 48 && t < b && t < h.t; ++i) {
            float e = sdf(*p, o + d * t);
            if (e < .001f * (1 + t * .25f)) { h.t = t; h.mat = p->mat; h.id = p->id; best = p; break; }
            t += e;
        }
    }
    h.p = o + d * h.t;
    if (best) {
        const float e = .004f;
        V q = h.p;
        h.n = norm({sdf(*best, q + V{e, 0, 0}) - sdf(*best, q - V{e, 0, 0}), sdf(*best, q + V{0, e, 0}) - sdf(*best, q - V{0, e, 0}),
                    sdf(*best, q + V{0, 0, e}) - sdf(*best, q - V{0, 0, e})});
    }
    return h;
}

// Soft visibility of the sun from a point: the closest pass of the ray to anything, over the distance to it.
static float shadow(const std::vector<Prim>& all, V o, V l) {
    float vis = 1;
    V inv = {1 / l.x, 1 / l.y, 1 / l.z};
    for (const Prim& p : all) {
        Prim wide = p;
        wide.lo = p.lo - V{.3f, .3f, .3f}; wide.hi = p.hi + V{.3f, .3f, .3f};
        float a, b;
        if (!slab(wide, o, inv, a, b) || a > 30) continue;
        float t = std::max(a, .03f);
        for (int i = 0; i < 20 && t < b; ++i) {
            float e = sdf(p, o + l * t);
            vis = std::min(vis, clamp01(9 * e / t));
            if (vis < .02f) return 0;
            t += std::clamp(e, .04f, .5f);
        }
    }
    return vis;
}

static float occlusion(const std::vector<Prim>& all, V p, V n) {
    const float reach = .55f;
    V q = p + n * .28f;
    float near = q.y;
    for (const Prim& s : all) {
        if (q.x < s.lo.x - reach || q.x > s.hi.x + reach || q.y < s.lo.y - reach || q.y > s.hi.y + reach || q.z < s.lo.z - reach || q.z > s.hi.z + reach) continue;
        near = std::min(near, sdf(s, q));
    }
    return clamp01(.35f + .65f * near / .28f);
}

struct Px { float depth; int mat, id; V n, p; float sun, ao; };

static const int looks_clay = 0, looks_neon = 1, looks_ink = 2, looks_paper = 3, looks_blue = 4, looks_pixel = 5;

// Windows and doors are drawn on a wall's face, not built.
static int facade(const Px& g) {
    if (g.mat != WALL || std::fabs(g.n.x) < .7f) return 0;
    float u = g.p.z / 1.15f, v = (g.p.y - .2f) / 1.45f;
    float fu = u - std::floor(u), fv = v - std::floor(v);
    if (g.p.y < 2.1f) return fu > .2f && fu < .8f && g.p.y > .2f ? 2 : 0;
    if (g.p.y > 2.75f && fu > .24f && fu < .76f && fv > .2f && fv < .74f) return 1;
    return 0;
}
static float lit_window(const Px& g) { return hash(int(std::floor(g.p.z / 1.15f)), int(std::floor((g.p.y - .2f) / 1.45f)), g.p.x > 0); }

static V albedo(const Px& g, int look) {
    static const int wall_clay[] = {0xe07a5f, 0xf2cc8f, 0x81b29a, 0xd4a5c9, 0x6d8fc7, 0xf4a261};
    static const int wall_paper[] = {0xe63973, 0xf7b32b, 0x17bebb, 0x7b4fd6, 0xff6b35, 0x3fa34d};
    int k = (g.id * 7 + g.id / 6) % 6;
    if (g.mat == UMBRELLA && g.id == 953 && (int(std::floor((std::atan2(g.n.z, g.n.x) + 3.14159265f) * 4 / 3.14159265f)) & 1))
        return rgb(0xff5a4f);
    int f = facade(g);
    if (f) return f == 2 ? rgb(look == looks_paper ? 0xfff1d0 : 0x5b4a5e) : rgb(look == looks_paper ? 0xfff6e0 : 0x9ed0e6);
    switch (g.mat) {
    case ROAD: {
        V road = rgb(look == looks_paper ? 0x2b2d6e : 0x8d8791);
        bool dash = std::fabs(g.p.x) < .07f && std::fmod(std::fabs(g.p.z), 2.2f) < 1.2f;
        return dash ? rgb(0xfdf0c2) : road;
    }
    case WALK: return rgb(look == looks_paper ? 0xf4e9d8 : 0xc9bbad);
    case WALL: return rgb(look == looks_paper ? wall_paper[k] : wall_clay[k]);
    case AWNING: return (int(std::floor(g.p.z * 2.6f)) & 1) ? rgb(0xfaf3e0) : rgb(0xc8453c);
    case SIGN: return rgb(0xffd166);
    case POLE: return rgb(0x3d405b);
    case LAMP: return rgb(0xfff3b0);
    case TRUNK: return rgb(0x8a5a44);
    case LEAF: return rgb(look == looks_paper ? 0x0f8a5f : 0x6a994e);
    case TAXI: return rgb(0xffc300);
    case GLASS: return rgb(0x33536b);
    case TYRE: return rgb(0x2a2a2e);
    case HEADLIGHT: return rgb(0xfffbe6);
    case COAT: return rgb(0x2a5c99);
    case SKIN: return rgb(0xf1b598);
    case UMBRELLA: return rgb(0xe5232f);
    case BOOT: return rgb(0x33303a);
    default: return rgb(0xffffff);
    }
}

struct Cam { V o, f, r, u; float th; };
static V ray(const Cam& c, float x, float y, int w, int h) {
    float sy = (1 - 2 * (y + .5f) / h) * c.th, sx = (2 * (x + .5f) / w - 1) * c.th * w / h;
    return norm(c.f + c.r * sx + c.u * sy);
}

static int look_at(float t) {
    if (t < 18) return int(t / 3);
    if (t < 21) return int((t - 18) / .5f) % 6;
    return looks_clay;
}

static void render(int frame, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = frame / 30.f;
    int look = look_at(t);
    // Clay is animated on twos, as stop motion is.
    float mt = look == looks_clay ? std::floor(t * 12) / 12 : t;
    int gw = look == looks_pixel ? 180 : W;
    int gh = gw * 16 / 9;
    Scene s = build(mt);
    Cam c;
    c.o = {.15f + .25f * std::sin(t * .35f), 3.15f, -1.15f * mt};
    V target = {.35f, 2.05f, c.o.z - 8};
    c.f = norm(target - c.o);
    c.r = norm(V{-c.f.z, 0, c.f.x});
    c.u = {c.r.y * c.f.z - c.r.z * c.f.y, c.r.z * c.f.x - c.r.x * c.f.z, c.r.x * c.f.y - c.r.y * c.f.x};
    c.th = std::tan(33.f * 3.14159265f / 180);

    std::vector<const Prim*> visible;
    for (const Prim& p : s.prims)
        if (p.lo.z < c.o.z + 3 && p.hi.z > c.o.z - 85) visible.push_back(&p);
    std::sort(visible.begin(), visible.end(), [&](const Prim* a, const Prim* b) { return std::fabs(a->hi.z - c.o.z) < std::fabs(b->hi.z - c.o.z); });

    V sun = norm(look == looks_pixel ? V{.35f, .45f, -.6f} : V{-.45f, .8f, .4f});
    std::vector<Px> g(size_t(gw) * gh);
    std::vector<V> col(g.size());
    bool lit = look == looks_clay || look == looks_ink || look == looks_pixel || look == looks_blue;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < gh; ++y)
        for (int x = 0; x < gw; ++x) {
            V d = ray(c, x, y, gw, gh);
            Hit h = trace(visible, c.o, d);
            Px& p = g[size_t(y) * gw + x];
            p = {h.t, h.mat, h.id, h.n, h.p, 1, 1};
            if (lit && h.mat != SKY) {
                p.sun = dot(h.n, sun) > 0 ? shadow(s.prims, h.p + h.n * .02f, sun) : 0;
                p.ao = occlusion(s.prims, h.p, h.n);
            }
        }

    auto at = [&](int x, int y) -> const Px& { return g[size_t(std::clamp(y, 0, gh - 1)) * gw + std::clamp(x, 0, gw - 1)]; };
    // How much of a drawn line passes through a pixel, read at distance r around it.
    auto edge = [&](int x, int y, int r) {
        const Px& p = at(x, y);
        float e = 0;
        const int o[4][2] = {{r, 0}, {0, r}, {-r, 0}, {0, -r}};
        for (auto& k : o) {
            const Px& q = at(x + k[0], y + k[1]);
            if (q.id != p.id || q.mat != p.mat) e = std::max(e, q.depth >= p.depth - .02f ? 1.f : .5f);
            else if (p.mat != SKY) e = std::max(e, clamp01((1 - dot(p.n, q.n) - .15f) * 2.5f));
            if (facade(p) != facade(q)) e = std::max(e, .7f);
        }
        return e;
    };

#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < gh; ++y)
        for (int x = 0; x < gw; ++x) {
            const Px& p = at(x, y);
            V d = ray(c, x, y, gw, gh);
            float u = float(x) / gw, v = float(y) / gh;
            float U = u * 1080, Vv = v * 1920; // design units, so grain and lines keep their size
            V out_c{0, 0, 0};
            float diff = std::max(0.f, dot(p.n, sun)) * p.sun;
            if (look == looks_clay) {
                if (p.mat == SKY) out_c = mix(rgb(0xffe3c2), rgb(0x8ec5e8), clamp01(d.y * 2.2f)) + V{.05f, .05f, .05f} * smooth(.55f, .75f, fbm(d.x * 6, d.y * 9));
                else {
                    V q = p.p * 14.f;
                    V bump = {noise(q.x, q.y, q.z) - .5f, noise(q.x + 31, q.y, q.z) - .5f, noise(q.x, q.y + 17, q.z) - .5f};
                    float print = std::sin((noise(p.p.x * 2.3f, p.p.y * 2.3f, p.p.z * 2.3f) * 34));
                    V n = norm(p.n + bump * .28f + V{print, print * .5f, print} * (.07f * smooth(.55f, .7f, noise(p.p.x * 1.7f, p.p.y * 1.7f, p.p.z * 1.7f))));
                    float l = std::max(0.f, dot(n, sun)) * p.sun;
                    V light = V{1.0f, .91f, .78f} * (l * .85f) + V{.42f, .46f, .60f} * ((.55f + .45f * n.y) * p.ao) + V{.1f, .07f, .05f};
                    V a = albedo(p, look);
                    out_c = a * light;
                    float spec = std::pow(std::max(0.f, dot(norm(sun - d), n)), 24.f) * p.sun;
                    out_c = out_c + V{.12f, .11f, .1f} * spec;
                    out_c = mix(out_c, rgb(0xffe3c2), smooth(25, 85, p.depth) * .8f);
                }
            } else if (look == looks_neon) {
                auto night = [&](const Px& q, V dir) {
                    V sky = mix(rgb(0x2a1244), rgb(0x05060f), clamp01(dir.y * 3));
                    if (q.mat == SKY) return sky;
                    int f = facade(q);
                    V neon[] = {rgb(0xff2d7a), rgb(0x18e0d0), rgb(0xffb000), rgb(0x8a5cff)};
                    V c0 = albedo(q, look) * (.07f + .05f * std::max(0.f, q.n.z)) * V{.7f, .8f, 1.3f};
                    // Lamps light what is near them in sodium pools.
                    for (int side = -1; side <= 1; side += 2) {
                        float off = side > 0 ? 4.5f : 0, zz = q.p.z + 5 + off;
                        float i = std::clamp(std::round(-zz / 9.5f), 0.f, 8.f);
                        V L = V{side * 2.9f, 3.5f, -5 - off - i * 9.5f} - q.p;
                        float r2 = dot(L, L);
                        c0 = c0 + albedo(q, look) * V{1.f, .62f, .25f} * (std::max(0.f, dot(q.n, L) / std::sqrt(r2)) * 3.2f / (1 + r2));
                    }
                    if (f == 1 && lit_window(q) > .48f) c0 = mix(rgb(0xffc56e), neon[int(lit_window(q) * 97) % 4], lit_window(q) > .82f ? .9f : .1f) * .9f;
                    if (f == 2 && lit_window(q) > .3f) c0 = neon[(q.id + int(std::floor(q.p.z / 1.15f))) & 3] * (.35f + .4f * clamp01(1 - q.p.y / 2.1f));
                    if (q.mat == SIGN) {
                        float bar = std::fmod(q.p.y * 4.5f + 100, 1.f) < .62f ? 1.f : .2f;
                        c0 = neon[q.id % 4] * (bar * 1.35f);
                    }
                    if (q.mat == LAMP || q.mat == HEADLIGHT) c0 = rgb(0xffe2a8) * 1.6f;
                    if (q.mat == AWNING && q.p.y < 3) c0 = c0 + neon[q.id % 4] * (q.n.y < -.5f ? .5f : .03f);
                    if (q.mat == UMBRELLA) c0 = rgb(0xe5232f) * (.38f + .5f * std::max(0.f, q.n.y));
                    if (q.mat == TAXI) c0 = rgb(0xffc300) * (.22f + .35f * std::max(0.f, q.n.y));
                    float rim = std::pow(1 - std::fabs(dot(q.n, dir)), 3.f);
                    if (q.mat == COAT || q.mat == BOOT || q.mat == TYRE || q.mat == UMBRELLA) c0 = c0 + rgb(0x3ad0ff) * (rim * .45f);
                    return mix(c0, sky, smooth(18, 75, q.depth));
                };
                out_c = night(p, d);
                if (p.mat == ROAD || p.mat == WALK) {
                    float rx = noise(p.p.x * 2.5f, p.p.z * 7 + t * 3) - .5f, rz = noise(p.p.x * 7, p.p.z * 2.5f - t * 2) - .5f;
                    float puddle = smooth(.36f, .62f, fbm(p.p.x * .55f, p.p.z * .55f));
                    float rough = .035f + .09f * (1 - puddle);
                    V rd = norm(V{d.x + rx * rough, -d.y + rz * rough * 1.6f, d.z});
                    Hit h = trace(visible, p.p + V{0, .02f, 0}, rd, 50);
                    Px q{h.t + p.depth * .4f, h.mat, h.id, h.n, h.p, 0, 1};
                    out_c = out_c * (.6f + .3f * noise(p.p.x * 40, p.p.z * 40)) + night(q, rd) * (.42f + .5f * puddle);
                }
            } else if (look == looks_ink) {
                float wx = (fbm(U / 26, Vv / 26) - .5f) * 7, wy = (fbm(U / 26 + 9, Vv / 26) - .5f) * 7;
                const Px& w = at(x + int(std::lround(wx * gw / 360)), y + int(std::lround(wy * gw / 360)));
                V paper = rgb(0xf0e9da) * (1 - .09f * noise(U / 2.2f, Vv / 7) - .05f * fbm(U / 90, Vv / 90));
                float tone = 0;
                if (w.mat != SKY) {
                    V a = albedo(w, look);
                    float lum = dot(a, V{.3f, .55f, .15f});
                    float l = std::max(0.f, dot(w.n, sun)) * w.sun;
                    tone = clamp01(.88f - lum * .45f - l * .55f) + (1 - w.ao) * .45f;
                    if (facade(w)) tone += .3f;
                    if (w.mat == ROAD) tone = .06f + .22f * smooth(.5f, .75f, fbm(w.p.x * 1.4f, w.p.z * .3f)) + (1 - w.sun) * .25f;
                    tone *= .8f + .45f * fbm(w.p.z * 1.3f + w.p.x, w.p.y * 1.3f);
                    tone = std::floor(tone * 4 + fbm(U / 14, Vv / 14)) / 4;
                    tone *= 1 - smooth(11, 42, w.depth) * .92f;
                } else tone = .22f * smooth(.55f, .85f, fbm(U / 210 + t * .05f, Vv / 95));
                out_c = mix(paper, rgb(0x141318), clamp01(tone) * .92f);
                float dry = smooth(.18f, .5f, fbm(U / 9, Vv / 9));
                float line = std::max(edge(x + int(std::lround(wx * gw / 720)), y + int(std::lround(wy * gw / 720)), gw / 330), edge(x, y, fbm(U / 40, Vv / 40) > .55f ? gw / 120 : gw / 400) * .8f);
                out_c = mix(out_c, rgb(0x0c0b10), line * (.35f + .65f * dry) * (1 - smooth(16, 55, p.depth)));
                if (w.mat == UMBRELLA) out_c = mix(rgb(0xc62f25), rgb(0x7d150f), clamp01(tone * 1.1f)) * (.85f + .3f * noise(U / 11, Vv / 11));
            } else if (look == looks_paper) {
                V a = p.mat == SKY ? rgb(0x1b1464) : albedo(p, look);
                float shade = p.mat == SKY ? 1 : .82f + .18f * std::max(0.f, p.n.z) + .14f * std::max(0.f, p.n.y);
                if (p.mat == SIGN || p.mat == LAMP) shade = 1.15f;
                out_c = a * shade;
                // Punched holes: each sheet of wall is cut with a lattice of petals.
                if (p.mat == WALL && !facade(p)) {
                    float su = p.p.z * 3.1f + (std::fabs(p.n.z) > .7f ? p.p.x * 3.1f : 0), sv = p.p.y * 3.1f;
                    float fu = su - std::floor(su) - .5f, fv = sv - std::floor(sv) - .5f;
                    float petal = std::fabs(fu) + std::fabs(fv);
                    if (petal < .2f && p.p.y > 2.3f) out_c = out_c * .42f;
                }
                if (p.mat == SKY) {
                    // Strings of cut flags across the sky.
                    for (int row = 0; row < 3; ++row) {
                        float sag = 150 + row * 190 + 70 * std::sin(U / 1080 * 3.14159f) + 9 * std::sin(U / 130 + t * 3 + row);
                        float cell = (U + row * 47 + t * 22) / 128, fu = cell - std::floor(cell), fv = (Vv - sag) / 140;
                        if (std::fabs(Vv - sag) < 4) out_c = rgb(0xfff1d0);
                        else if (fv > 0 && fv < .78f + .12f * std::fabs(std::fmod(fu * 4, 1.f) - .5f) && fu > .08f && fu < .92f) {
                            static const int fl[] = {0xff3d7f, 0xffc233, 0x23d5c8, 0xff7a2f, 0x9b6bff};
                            V flag = rgb(fl[(int(std::floor(cell)) + row * 2 + 500) % 5]);
                            float a1 = std::fabs(fu - .5f) + std::fabs(fv - .36f);
                            float dots = std::hypot(std::fmod(fu * 5, 1.f) - .5f, std::fmod(fv * 6, 1.f) - .5f);
                            if (!(a1 < .2f && a1 > .08f) && !(dots < .24f && a1 > .3f && fv > .1f && fv < .65f && fu > .16f && fu < .84f)) out_c = flag;
                        }
                    }
                }
                // Each nearer sheet casts its shadow down and to the right onto the one behind.
                int off = std::max(2, gw / 75);
                const Px& q = at(x - off, y - off);
                if (q.id != p.id && q.depth < p.depth - .15f) out_c = out_c * .55f;
                if (edge(x, y, gw / 270) > .6f) out_c = mix(out_c, rgb(0xfff6e4), .75f);
                out_c = out_c * (.9f + .2f * noise(U / 2.5f, Vv / 2.5f));
            } else if (look == looks_blue) {
                out_c = mix(rgb(0x0d3f8f), rgb(0x0a2f6e), v) * (.9f + .2f * fbm(U / 120, Vv / 120));
                float gx = std::fmod(U, 54.f), gy = std::fmod(Vv, 54.f);
                if (gx < 2 || gy < 2) out_c = out_c + V{.07f, .1f, .14f};
                if (std::fmod(U, 270.f) < 2.5f || std::fmod(Vv, 270.f) < 2.5f) out_c = out_c + V{.08f, .11f, .14f};
                if (p.mat != SKY) {
                    if (p.sun < .4f && std::fmod(U + Vv, 17.f) < 2.4f) out_c = mix(out_c, rgb(0x9fc4ff), .55f);
                    if (p.mat == UMBRELLA) out_c = mix(out_c, rgb(0xffb347), .7f);
                }
                float e = std::max(edge(x, y, gw / 480), edge(x, y, gw / 270) * .5f);
                out_c = mix(out_c, rgb(0xf2f7ff), e * (1 - .65f * smooth(14, 70, p.depth)));
            } else {
                if (p.mat == SKY) {
                    out_c = mix(rgb(0xff9e5e), rgb(0x3b2a78), clamp01(d.y * 2.3f));
                    float sd = std::hypot(u - .56f, (v - .19f) * 1.78f);
                    if (sd < .11f && std::fmod(v * gh, 6.f) > (v > .19f ? 2 : 0)) out_c = rgb(0xffe27a);
                } else {
                    V a = albedo(p, look);
                    out_c = a * (V{1.15f, .82f, .6f} * diff + V{.45f, .36f, .62f} * (.5f + .5f * p.ao));
                    if ((facade(p) == 1 && lit_window(p) > .55f) || p.mat == LAMP || p.mat == SIGN) out_c = rgb(0xffe27a);
                    out_c = mix(out_c, rgb(0xff9e5e), smooth(20, 70, p.depth) * .7f);
                }
                static const int bayer[4][4] = {{0, 8, 2, 10}, {12, 4, 14, 6}, {3, 11, 1, 9}, {15, 7, 13, 5}};
                float dz = (bayer[y & 3][x & 3] / 16.f - .5f) / 8;
                out_c = {std::round(clamp01(out_c.x + dz) * 5) / 5, std::round(clamp01(out_c.y + dz) * 5) / 5, std::round(clamp01(out_c.z + dz) * 5) / 5};
            }
            col[size_t(y) * gw + x] = out_c;
        }

    if (look == looks_neon) { // bloom: a wide blur of what is bright, added back
        int sw = gw / 6, sh = gh / 6;
        std::vector<V> small(size_t(sw) * sh, V{0, 0, 0}), tmp = small;
        for (int y = 0; y < sh * 6; ++y)
            for (int x = 0; x < sw * 6; ++x) {
                V k = col[size_t(y) * gw + x];
                float l = std::max({k.x, k.y, k.z});
                if (l > .55f) small[size_t(y / 6) * sw + x / 6] = small[size_t(y / 6) * sw + x / 6] + k * ((l - .55f) / l / 36);
            }
        for (int pass = 0; pass < 4; ++pass) {
            int dx = pass & 1 ? 0 : 1, dy = pass & 1 ? 1 : 0;
            for (int y = 0; y < sh; ++y)
                for (int x = 0; x < sw; ++x) {
                    V a{0, 0, 0};
                    for (int k = -4; k <= 4; ++k) a = a + small[size_t(std::clamp(y + k * dy, 0, sh - 1)) * sw + std::clamp(x + k * dx, 0, sw - 1)] * ((5 - std::abs(k)) / 25.f);
                    tmp[size_t(y) * sw + x] = a;
                }
            small = tmp;
        }
        for (int y = 0; y < gh; ++y)
            for (int x = 0; x < gw; ++x) col[size_t(y) * gw + x] = col[size_t(y) * gw + x] + small[size_t(std::min(y / 6, sh - 1)) * sw + std::min(x / 6, sw - 1)] * 1.5f;
    }

    out.assign(size_t(W) * H * 3, 0);
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            V k;
            if (look == looks_pixel) k = col[size_t(y * gh / H) * gw + x * gw / W];
            else {
                float fx = (x + .5f) * gw / W - .5f, fy = (y + .5f) * gh / H - .5f;
                int x0 = std::clamp(int(std::floor(fx)), 0, gw - 1), y0 = std::clamp(int(std::floor(fy)), 0, gh - 1);
                int x1 = std::min(x0 + 1, gw - 1), y1 = std::min(y0 + 1, gh - 1);
                float ax = clamp01(fx - x0), ay = clamp01(fy - y0);
                k = mix(mix(col[size_t(y0) * gw + x0], col[size_t(y0) * gw + x1], ax), mix(col[size_t(y1) * gw + x0], col[size_t(y1) * gw + x1], ax), ay);
            }
            if (look == looks_neon) { // rain falls in front of the lens
                for (int layer = 0; layer < 2; ++layer) {
                    float cw = layer ? 23.f : 37.f, sx = (x * 1080.f / W + y * 1080.f / W * .09f) / cw;
                    int ci = int(std::floor(sx));
                    float sy = (y * 1080.f / W - t * (layer ? 1700 : 2600)) / (layer ? 420.f : 620.f) + hash(ci, layer) * 7;
                    float fy = sy - std::floor(sy), fx = sx - ci;
                    if (hash(ci, int(std::floor(sy)), layer) > .55f && fy < .22f && std::fabs(fx - .5f) < (layer ? .05f : .06f)) k = k + V{.3f, .38f, .5f} * (fy / .22f * (layer ? .5f : .8f));
                }
            }
            // Lens falloff, and a flash on the first two frames of each cut.
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f;
            float fall = look == looks_pixel || look == looks_blue ? 1 : 1 - .28f * (ux * ux + uy * uy) * 2;
            uint8_t* o = &out[(size_t(y) * W + x) * 3];
            o[0] = uint8_t(clamp01(k.x * fall) * 255 + .5f);
            o[1] = uint8_t(clamp01(k.y * fall) * 255 + .5f);
            o[2] = uint8_t(clamp01(k.z * fall) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: street FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        render(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
