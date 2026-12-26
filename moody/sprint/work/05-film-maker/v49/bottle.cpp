// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V49, "A storm in a bottle": a model ship sits on a lamplit shelf; the lamp goes out, the sea in the bottle wakes,
// a storm throws the ship about, the cork blows out with a fish behind it, and the fish lands in a teacup of water. Staged in the manner of
// C++ 3D Styles (petergpt and contributors, MIT): every surface and movement is this file.
//
// A frame is ray traced: the room is analytic boxes and balls; the bottle is a solid of revolution found by marching
// its distance; the sea is a height field marched only inside the glass, and where a ray meets the glass below the
// surface it sees the water's side; the ship, cork, and fish are small distance solids marched inside a bounding
// sphere. Rain, spray, and lightning are projected over the result and tested against its depth.
//
// `bottle FIRST COUNT WIDTH` writes raw RGB frames of WIDTH x WIDTH*16/9 at 30 fps.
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
static V norm(V a) { return a * (1.0f / std::max(len(a), 1e-9f)); }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float smooth(float a, float b, float v) { float t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }
static V rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static float hash(int x, int y, int z = 0) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(z) * 1274126177u;
    h = (h ^ (h >> 13)) * 1103515245u;
    return float((h ^ (h >> 16)) & 0xffffff) / float(0xffffff);
}
static float noise(float x, float y) {
    int ix = int(std::floor(x)), iy = int(std::floor(y));
    float fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
    return mixf(mixf(hash(ix, iy), hash(ix + 1, iy), fx), mixf(hash(ix, iy + 1), hash(ix + 1, iy + 1), fx), fy);
}

// ---- The clock of the film -------------------------------------------------------------------------------------

static const float LAMP_OUT = 2.9f, POP = 14.3f, DAWN = 15.7f;
static const float STRIKES[] = {4.9f, 6.3f, 7.4f, 9.0f, 10.3f, 11.6f, 12.4f, 13.5f, POP};

struct State {
    float t, lamp, storm, flash, amp, level, rock;
    int strike;  // index of the latest bolt
    float age;   // seconds since it
};

static State state(float t) {
    State s{};
    s.t = t;
    s.lamp = t < LAMP_OUT ? 1.f : t < DAWN ? 0.f : smooth(DAWN, DAWN + .25f, t);
    if (t >= LAMP_OUT && t < LAMP_OUT + .3f) s.lamp = hash(int(t * 30), 3) > .55f ? .7f : 0.f;
    s.storm = smooth(3.2f, 7.6f, t) * (1 - smooth(POP + .1f, POP + 1.3f, t));
    s.strike = -1;
    s.age = 100;
    for (int i = 0; i < int(sizeof STRIKES / sizeof *STRIKES); ++i)
        if (t >= STRIKES[i]) s.strike = i, s.age = t - STRIKES[i];
    s.flash = s.age < .5f ? std::exp(-s.age * 9) * (.65f + .35f * std::cos(s.age * 55)) : 0;
    s.amp = .07f + .38f * s.storm;
    s.level = 1.02f;
    s.rock = s.storm * std::sin(t * 3.1f) * .045f;
    return s;
}

// The sea: three sharpened swells, and near the climax one wave that runs down the bottle under the ship.
static float sea(const State& s, float x, float z) {
    float t = s.t;
    auto swell = [](float a) { float v = .5f + .5f * std::sin(a); return 2 * v * v - .75f; };
    float h = swell(x * 2.6f + t * 3.4f) * .55f + swell(x * 1.3f - z * 2.9f + t * 2.3f) * .35f
        + std::sin(x * 6.1f + z * 4.3f + t * 6.0f) * .12f + std::sin(z * 7.7f - x * 3.1f + t * 4.4f) * .08f;
    float y = s.level + h * s.amp;
    float big = smooth(11.3f, 12.4f, t) * (1 - smooth(14.2f, 14.9f, t));
    if (big > 0) {
        float at = -2.3f + (t - 11.3f) * 1.15f;
        float d = x - at;
        y += big * .80f * std::exp(-d * d * 3.2f) * (1 - .12f * z * z);
    }
    return y;
}

// ---- Glass ----------------------------------------------------------------------------------------------------

static const float AXIS = 1.55f, RAD = 1.35f;

static float box2(float x, float r, float cx, float hx, float hr, float round) {
    float a = std::fabs(x - cx) - hx + round, b = r - hr + round;
    return std::min(std::max(a, b), 0.f) + std::hypot(std::max(a, 0.f), std::max(b, 0.f)) - round;
}

static float bottle(V p) {
    float r = std::hypot(p.y - AXIS, p.z);
    float body = box2(p.x, r, -.2f, 1.45f, RAD, .65f), neck = box2(p.x, r, 1.6f, .55f, .39f, .04f);
    float k = .42f, h = clamp01(.5f + .5f * (neck - body) / k);
    float d = mixf(neck, body, h) - k * h * (1 - h);
    float lip = box2(p.x, r, 2.15f, .08f, .47f, .06f);
    return std::min(d, lip);
}

static V bottleNormal(V p) {
    float e = .004f, d = bottle(p);
    return norm({bottle(p + V{e, 0, 0}) - d, bottle(p + V{0, e, 0}) - d, bottle(p + V{0, 0, e}) - d});
}

static bool slab(V o, V d, V lo, V hi, float& t0, float& t1) {
    t0 = -1e9f; t1 = 1e9f;
    const float O[3] = {o.x, o.y, o.z}, D[3] = {d.x, d.y, d.z}, L[3] = {lo.x, lo.y, lo.z}, H[3] = {hi.x, hi.y, hi.z};
    for (int k = 0; k < 3; ++k) {
        float inv = 1 / (std::fabs(D[k]) < 1e-6f ? 1e-6f : D[k]);
        float a = (L[k] - O[k]) * inv, b = (H[k] - O[k]) * inv;
        t0 = std::max(t0, std::min(a, b));
        t1 = std::min(t1, std::max(a, b));
    }
    return t1 > std::max(t0, 0.f);
}

// ---- Small distance solids: the ship, the cork, the fish ------------------------------------------------------

enum Shape { BALL, BOX, ROD, SAIL, HULL, CYL, CUP, DISC };
struct Prim { Shape shape; V c, h, b; float r; V color; float glow; };

static float sdf(const Prim& p, V q) {
    V l = q - p.c;
    switch (p.shape) {
    case BALL: {
        V k = {l.x / p.h.x, l.y / p.h.y, l.z / p.h.z};
        float k0 = len(k), k1 = len({k.x / p.h.x, k.y / p.h.y, k.z / p.h.z});
        return k0 * (k0 - 1) / std::max(k1, 1e-6f);
    }
    case ROD: {
        V ba = p.b - p.c;
        float h = clamp01(dot(l, ba) / dot(ba, ba));
        return len(l - ba * h) - p.r;
    }
    case CYL: {
        float a = std::hypot(l.y, l.z) - p.h.y, e = std::fabs(l.x) - p.h.x;
        return std::min(std::max(a, e), 0.f) + std::hypot(std::max(a, 0.f), std::max(e, 0.f)) - p.r;
    }
    case SAIL: l.x -= p.r * (1 - (l.y * l.y) / (p.h.y * p.h.y)) * (1 - .6f * (l.z * l.z) / (p.h.z * p.h.z)); [[fallthrough]];
    case BOX: {
        V e = {std::fabs(l.x) - p.h.x, std::fabs(l.y) - p.h.y, std::fabs(l.z) - p.h.z};
        V o = {std::max(e.x, 0.f), std::max(e.y, 0.f), std::max(e.z, 0.f)};
        float d = len(o) + std::min(std::max({e.x, e.y, e.z}), 0.f) - .006f;
        return p.shape == SAIL ? d * .7f : d;
    }
    case CUP: {
        // An upright cup: a cylinder hollowed from the top.
        float r = std::hypot(l.x, l.z);
        float wall = std::max(r - p.h.x, std::fabs(l.y) - p.h.y), hollow = std::max(r - p.h.x + p.r, -l.y - p.h.y + p.r);
        return std::max(wall, -hollow);
    }
    case DISC: return std::max(std::hypot(l.x, l.z) - p.h.x, std::fabs(l.y) - p.h.y);
    case HULL: {
        // Narrower toward the keel, pointed at the bow, square at the stern.
        float u = l.x / p.h.x;
        float beam = p.h.z * (u > 0 ? std::sqrt(std::max(0.f, 1 - u * u * u)) : 1 - .25f * u * u) * (.55f + .45f * clamp01((l.y + p.h.y) / (2 * p.h.y)));
        float sheer = p.h.y + .09f * u * u + (u < -.55f ? .09f : 0);
        float d = std::max({std::fabs(l.z) - beam, l.y - sheer, -l.y - p.h.y * (1 - .5f * u * u * u * u), std::fabs(l.x) - p.h.x});
        return d * .6f;
    }
    }
    return 1e9f;
}

struct Body {
    std::vector<Prim> prims;
    V origin{}, u{1, 0, 0}, v{0, 1, 0}, w{0, 0, 1};
    float radius = 1;
    V local(V p) const { V d = p - origin; return {dot(d, u), dot(d, v), dot(d, w)}; }
    V turn(V d) const { return {dot(d, u), dot(d, v), dot(d, w)}; }
    V world(V n) const { return u * n.x + v * n.y + w * n.z; }
    void orient(V forward, V up) {
        u = norm(forward);
        w = norm(cross(u, up));
        v = cross(w, u);
    }
    float dist(V p, const Prim** which) const {
        float best = 1e9f;
        for (const Prim& s : prims) {
            float d = sdf(s, p);
            if (d < best) best = d, *which = &s;
        }
        return best;
    }
};

struct Hit { float t = 1e9f; V n{}; V color{}; float glow = 0; };

static void trace(const Body& b, V o, V d, Hit& best) {
    if (b.prims.empty()) return;
    V oc = o - b.origin;
    float m = dot(oc, d), c = dot(oc, oc) - b.radius * b.radius, q = m * m - c;
    if (q < 0) return;
    float t = std::max(0.f, -m - std::sqrt(q)), end = std::min(best.t, -m + std::sqrt(q));
    V lo = b.local(o), ld = b.turn(d);
    for (int i = 0; i < 90 && t < end; ++i) {
        V p = lo + ld * t;
        const Prim* which = nullptr;
        float e = b.dist(p, &which);
        if (e < .0025f) {
            const float h = .003f;
            const Prim* x = nullptr;
            V n = norm({b.dist(p + V{h, 0, 0}, &x) - e, b.dist(p + V{0, h, 0}, &x) - e, b.dist(p + V{0, 0, h}, &x) - e});
            V color = which->color;
            if (which->shape == HULL) {
                if (p.y > which->c.y + which->h.y - .05f && n.y < .7f) color = rgb(0xe7b04a);
                else if (n.y > .7f) color = rgb(0xc89056);
                else color = color * (std::fmod(p.y + 3, .075f) < .012f ? .65f : 1.f);
            }
            best = {t, b.world(n), color, which->glow};
            return;
        }
        t += std::max(e, .002f);
    }
}

static Body ship(const State& s) {
    Body b;
    float x = -.3f + .10f * s.storm * std::sin(s.t * 1.7f), y = sea(s, x, 0);
    float pitch = std::clamp((sea(s, x + .45f, 0) - sea(s, x - .45f, 0)) / .9f, -.6f, .6f);
    float roll = std::clamp(s.storm * .28f * std::sin(s.t * 2.7f + 1) + .015f * std::sin(s.t * 1.9f), -.4f, .4f);
    b.origin = {x, y + .10f, 0};
    b.orient({1, pitch, 0}, {0, 1, roll});
    b.radius = 1.35f;
    auto add = [&](Prim p) { b.prims.push_back(p); };
    V wood = rgb(0x8a3f24), mast = rgb(0x5a3520), sail = rgb(0xf6ead0), red = rgb(0xd1453b);
    add({HULL, {0, 0, 0}, {.68f, .15f, .25f}, {}, 0, wood, 0});
    add({BOX, {-.46f, .24f, 0}, {.17f, .09f, .15f}, {}, 0, rgb(0xa5532c), 0});
    for (int i = -1; i <= 1; ++i) add({BOX, {-.46f + i * .09f, .25f, .152f}, {.024f, .028f, .004f}, {}, 0, rgb(0xffd36b), .9f});
    add({ROD, {.62f, .14f, 0}, {}, {1.0f, .34f, 0}, .017f, mast, 0});
    const float masts[2][2] = {{-.14f, 1.06f}, {.28f, .9f}};
    for (const auto& m : masts) {
        float mx = m[0], top = m[1];
        add({ROD, {mx, .1f, 0}, {}, {mx, top, 0}, .022f, mast, 0});
        for (int k = 0; k < 2; ++k) {
            float cy = .34f + (top - .5f) * .62f * k + .05f, half = (k ? .12f : .17f), wide = (k ? .18f : .25f);
            add({SAIL, {mx + .025f, cy, 0}, {.007f, half, wide}, {}, .11f, sail, 0});
            add({ROD, {mx, cy + half, -wide - .02f}, {}, {mx, cy + half, wide + .02f}, .012f, mast, 0});
        }
        add({SAIL, {mx - .09f, top + .07f, 0}, {.09f, .04f, .004f}, {}, 0, red, 0});
    }
    return b;
}

// The cork sits in the neck until the pop, then flies and lands on the shelf.
static Body cork(const State& s) {
    Body b;
    V from{2.22f, AXIS, 0}, to{3.0f, .17f, .15f};
    float u = clamp01((s.t - POP) / .75f);
    V at = mix(from, to, u) + V{u * (1 - u) * 1.2f, 4 * .75f * u * (1 - u), 0};
    if (s.t < POP) at.x += .025f * s.storm * std::max(0.f, std::sin(s.t * 23)) * smooth(12.8f, POP, s.t);
    b.origin = at;
    float a = u * 9.4f;
    b.orient({std::cos(a), std::sin(a), 0}, {-std::sin(a), std::cos(a), 0});
    b.radius = .5f;
    b.prims.push_back({CYL, {0, 0, 0}, {.17f, .18f, 0}, {}, .025f, rgb(0xd9a566), .08f});
    b.prims.push_back({CYL, {.06f, 0, 0}, {.025f, .188f, 0}, {}, .02f, rgb(0x8a5a30), .08f});
    return b;
}

// The teacup of water on the shelf, where the fish comes down.
static const V CUP_AT{2.35f, 0, 1.05f};
static const float RIM = .72f;

static Body cup() {
    Body b;
    b.origin = CUP_AT;
    b.radius = 1.1f;
    V china = rgb(0xf3e9d6), band = rgb(0x3d6fb0);
    b.prims.push_back({DISC, {0, .025f, 0}, {.62f, .025f, 0}, {}, 0, china, .05f});
    b.prims.push_back({CUP, {0, RIM / 2 + .03f, 0}, {.4f, RIM / 2 - .03f, 0}, {}, .05f, china, .05f});
    b.prims.push_back({CUP, {0, RIM * .55f, 0}, {.412f, .045f, 0}, {}, .06f, band, .1f});
    b.prims.push_back({DISC, {0, RIM - .13f, 0}, {.352f, .012f, 0}, {}, 0, rgb(0x5fb8d8), .45f});
    b.prims.push_back({ROD, {.39f, .55f, 0}, {}, {.6f, .47f, 0}, .045f, china, .05f});
    b.prims.push_back({ROD, {.6f, .47f, 0}, {}, {.57f, .28f, 0}, .045f, china, .05f});
    b.prims.push_back({ROD, {.57f, .28f, 0}, {}, {.37f, .2f, 0}, .045f, china, .05f});
    return b;
}

// When the fish meets the water in the cup.
static const float SPLASH = POP + 1.12f;

static Body fish(const State& s) {
    Body b;
    const V neck{1.75f, AXIS, 0}, mouth{2.55f, AXIS + .02f, 0}, perch = CUP_AT + V{0, RIM - .05f, 0};
    // Out through the mouth behind the cork, along the neck's axis, then over and down into the cup.
    float out = clamp01((s.t - POP - .12f) / .3f), u = clamp01((s.t - POP - .42f) / .7f);
    V at = u > 0 ? mix(mouth, perch, u) + V{u * (1 - u) * 2.0f, 4 * .8f * u * (1 - u), 0} : mix(neck, mouth, out);
    float a = u > 0 ? mixf(.2f, -4.95f, u) : .1f;
    if (s.t < POP + .12f) {
        // It lives in that sea: two leaps in the storm, then the big wave carries it into the neck.
        u = -1;
        for (float leap : {10.0f, 12.0f}) {
            float v = (s.t - leap) / .85f;
            if (v < 0 || v > 1) continue;
            float x = -.4f + .5f * v;
            at = {x, sea(s, x, .55f) - .2f + 3.4f * v * (1 - v), .55f};
            a = .9f - 1.8f * v;
            u = 0;
        }
        float ride = clamp01((s.t - 13.55f) / (POP + .12f - 13.55f));
        if (s.t >= 13.55f) {
            V from{.5f, sea(s, .5f, .4f) - .15f, .4f};
            at = mix(from, neck, ride) + V{0, ride * (1 - ride) * 1.6f, 0};
            a = .6f * (1 - ride);
            u = 0;
        }
        if (u < 0) return b;
    } else if (u >= 1) {
        // Head up over the rim, bobbing, with two happy jumps.
        float jump = 0;
        for (float from : {17.2f, 18.6f}) {
            float v = (s.t - from) / .55f;
            if (v > 0 && v < 1) jump = 4 * v * (1 - v);
        }
        at.y += .035f * std::sin((s.t - SPLASH) * 5) + .36f * jump;
        a = 1.33f + .12f * std::sin(s.t * 2.6f);
    }
    b.origin = at;
    b.orient({std::cos(a), std::sin(a), .25f}, {-std::sin(a), std::cos(a), 0});
    b.radius = .62f;
    V body = rgb(0xff8a2a), fin = rgb(0xffc04d);
    float wag = .09f * std::sin(s.t * 22);
    b.prims.push_back({BALL, {0, 0, 0}, {.29f, .15f, .11f}, {}, 0, body, .12f});
    b.prims.push_back({BALL, {-.31f, .08f, wag}, {.12f, .06f, .025f}, {}, 0, fin, .12f});
    b.prims.push_back({BALL, {-.31f, -.08f, wag}, {.12f, .06f, .025f}, {}, 0, fin, .12f});
    b.prims.push_back({BALL, {-.02f, .15f, 0}, {.12f, .07f, .02f}, {}, 0, fin, .12f});
    b.prims.push_back({BALL, {.17f, .05f, .09f}, {.052f, .052f, .03f}, {}, 0, rgb(0xffffff), .4f});
    b.prims.push_back({BALL, {.18f, .05f, .118f}, {.028f, .028f, .018f}, {}, 0, rgb(0x14101c), 0});
    return b;
}

// ---- The room -------------------------------------------------------------------------------------------------

struct Block { V lo, hi; V color; };
static std::vector<Block> room() {
    std::vector<Block> r;
    auto box = [&](V c, V h, V color) { r.push_back({c - h, c + h, color}); };
    box({0, -.16f, -.2f}, {6, .16f, 2.3f}, rgb(0x7a4a2a));                        // the shelf
    box({-1.1f, .13f, 0}, {.16f, .13f, .75f}, rgb(0x5b3319));                    // the cradle
    box({.65f, .13f, 0}, {.16f, .13f, .75f}, rgb(0x5b3319));
    const int covers[5] = {0x9c3b3b, 0x2f6f6a, 0xc9a24a, 0x3d4f8c, 0x7d5a8f};
    float x = -3.9f;
    for (int i = 0; i < 5; ++i) {
        float wide = .13f + .08f * hash(i, 1), tall = .85f + .35f * hash(i, 2);
        box({x + wide, tall, -1.6f}, {wide, tall, .4f}, rgb(covers[i]));
        box({x + wide, tall * 1.55f, -1.19f}, {wide * .9f, .025f, .012f}, rgb(0xf0d9a0));
        x += 2 * wide + .03f;
    }
    box({3.3f, .17f, -1.4f}, {.75f, .17f, .5f}, rgb(0x2f6f6a));
    box({3.25f, .46f, -1.4f}, {.65f, .12f, .45f}, rgb(0x9c3b3b));
    box({-2.75f, .09f, -.55f}, {.42f, .09f, .42f}, rgb(0x4a3a2a));                // the lamp's foot and stem
    box({-2.75f, 1.05f, -.55f}, {.05f, .95f, .05f}, rgb(0xb08a45));
    box({0, -2.9f, -1.7f}, {6, .1f, .8f}, rgb(0x6b4024));                         // the shelf below
    const int jars[6] = {0x3d4f8c, 0xc9a24a, 0x2f6f6a, 0x9c3b3b, 0x7d5a8f, 0x3d6f4a};
    for (int i = 0; i < 6; ++i) {
        float tall = .3f + .35f * hash(i, 7);
        box({-3.0f + i * 1.15f, -2.8f + tall, -1.6f}, {.3f + .12f * hash(i, 9), tall, .3f}, rgb(jars[i]));
    }
    // The window's frame.
    const V w{-.55f, 5.1f, -2.45f};
    for (int a = -1; a <= 1; a += 2) {
        box(w + V{a * 1.35f, 0, 0}, {.11f, 1.6f, .12f}, rgb(0xd9c3a0));
        box(w + V{0, a * 1.55f, 0}, {1.46f, .11f, .12f}, rgb(0xd9c3a0));
    }
    box(w, {.04f, 1.5f, .06f}, rgb(0xd9c3a0));
    box(w, {1.3f, .04f, .06f}, rgb(0xd9c3a0));
    return r;
}
static const std::vector<Block> ROOM = room();
static const V LAMP{-2.75f, 2.35f, -.55f};

struct Light { V lamp, moon, flash; };

static V lightAt(const State& s, V p, V n) {
    V toLamp = LAMP - p;
    float d2 = dot(toLamp, toLamp);
    float lamp = s.lamp * std::max(0.f, dot(n, norm(toLamp)) * .8f + .2f) * 8.5f / (4 + d2);
    float moon = std::max(0.f, dot(n, norm(V{-.3f, .75f, .55f})) * .7f + .3f);
    V toFlash = V{-.2f, 2.0f, 0} - p;
    float flash = s.flash * 5.f / (1.5f + dot(toFlash, toFlash)) * std::max(0.f, dot(n, norm(toFlash)) * .7f + .3f);
    V ambient = mix({.16f, .19f, .34f}, {.34f, .26f, .22f}, s.lamp);
    return ambient + V{1.35f, .92f, .55f} * lamp + V{.30f, .46f, .80f} * (moon * (1 - .8f * s.lamp)) + V{.75f, .85f, 1.15f} * flash;
}

// The room as a ray from `o` sees it; `t` receives the distance.
static V background(const State& s, V o, V d, float& t) {
    t = 1e9f;
    V color{}, n{};
    int what = 0;  // 1 block, 2 shade, 3 wall, 4 floor
    V base{};
    for (const Block& b : ROOM) {
        float a, z;
        if (slab(o, d, b.lo, b.hi, a, z) && a > 0 && a < t) {
            t = a;
            V p = o + d * a;
            const float e = .002f;
            n = p.x < b.lo.x + e ? V{-1, 0, 0} : p.x > b.hi.x - e ? V{1, 0, 0} : p.y < b.lo.y + e ? V{0, -1, 0}
                : p.y > b.hi.y - e ? V{0, 1, 0} : p.z < b.lo.z + e ? V{0, 0, -1} : V{0, 0, 1};
            base = b.color;
            what = 1;
        }
    }
    // The lamp's shade: a ball that glows.
    {
        V oc = o - LAMP;
        float m = dot(oc, d), q = m * m - dot(oc, oc) + .5f * .5f;
        if (q > 0) {
            float a = -m - std::sqrt(q);
            if (a > 0 && a < t) t = a, n = norm(o + d * a - LAMP), what = 2;
        }
    }
    if (d.z < -1e-4f) {
        float a = (-2.6f - o.z) / d.z;
        if (a > 0 && a < t) t = a, n = {0, 0, 1}, what = 3;
    }
    if (what == 0) return mix({.05f, .04f, .08f}, {.16f, .10f, .08f}, s.lamp);
    V p = o + d * t;
    if (what == 2) return mix(rgb(0x4b4470) * lightAt(s, p, n) , rgb(0xffdf9a) * (.85f + .25f * std::fabs(dot(n, d))), s.lamp);
    if (what == 3) {
        if (std::fabs(p.x + .55f) < 1.35f && std::fabs(p.y - 5.1f) < 1.55f) {
            // The night outside: a moon, stars, and clouds that cover it as the storm comes.
            V sky = mix(rgb(0x1a2350), rgb(0x40538f), clamp01((6.6f - p.y) / 3));
            float mx = p.x + .05f, my = p.y - 5.75f, r = std::hypot(mx, my);
            if (r < .33f) sky = rgb(0xfff3cf) * (.86f + .14f * noise(mx * 11, my * 11));
            else sky = sky + rgb(0xbfd0ff) * (.22f * std::exp(-(r - .33f) * 5));
            float gx = p.x * 7 + 100, gy = p.y * 7 + 100;
            float star = hash(int(gx), int(gy));
            if (star > .9f && r > .5f) {
                float away = std::hypot(gx - std::floor(gx) - .2f - .6f * hash(int(gx), int(gy), 1), gy - std::floor(gy) - .2f - .6f * hash(int(gx), int(gy), 2));
                sky = sky + V{.8f, .8f, .75f} * (clamp01(1 - away / .14f) * (.7f + .3f * std::sin(s.t * 3 + star * 300)));
            }
            float cloud = smooth(.45f, .75f, noise(p.x * 1.4f + s.t * .5f, p.y * 2.6f) * .65f + noise(p.x * 3.7f + s.t * .8f, p.y * 5) * .35f);
            sky = mix(sky, rgb(0x2b2f4a), cloud * s.storm);
            sky = mix(sky, rgb(0xffb27a), smooth(DAWN - .4f, DAWN + 1.6f, s.t) * clamp01((5.9f - p.y) / 2.2f));
            return sky + V{.5f, .55f, .7f} * s.flash * .6f;
        }
        base = std::fmod(p.x + 40.f, .7f) < .35f ? rgb(0x9a6a72) : rgb(0x8c5d68);
        float fx = std::fmod(p.x + 40.f, .7f) - .175f, fy = std::fmod(p.y + 40 + (std::fmod(p.x + 40.f, 1.4f) < .7f ? .35f : 0), .7f) - .35f;
        if (std::fabs(fx) + std::fabs(fy) < .09f) base = rgb(0xc79a82);
    }
    if (what == 1 && std::fabs(p.y) < .34f && p.z > -2.4f) base = base * (.82f + .3f * noise(p.x * 1.6f, p.z * 22));
    color = base * lightAt(s, p, n);
    if (what == 3) color = color * .78f;
    if (what == 1 && n.y > .5f && std::fabs(p.y) < .01f) {
        // The shade under the bottle, and the water the storm leaves behind.
        float under = std::hypot((p.x + .2f) / 2.3f, p.z / 1.1f);
        color = color * (.45f + .55f * smooth(.4f, 1.2f, under));
    }
    return color;
}

// ---- A pixel ---------------------------------------------------------------------------------------------------

static V seaColor(const State& s, V p, V d) {
    float e = .02f;
    V n = norm({sea(s, p.x - e, p.z) - sea(s, p.x + e, p.z), 2 * e, sea(s, p.x, p.z - e) - sea(s, p.x, p.z + e)});
    float fres = std::pow(1 - clamp01(-dot(d, n)), 3.f);
    V deep = mix(rgb(0x0e5f86), rgb(0x0a2f4c), s.storm), sky = mix(rgb(0x8fb4e8), rgb(0xffd9a0), s.lamp);
    V c = mix(deep, sky, .12f + .7f * fres);
    c = c * (.75f + .25f * clamp01(n.x * -.6f + n.y));
    V half = norm(norm(V{-.6f, .7f, .35f}) - d);
    c = c + V{1, .95f, .85f} * (std::pow(std::max(0.f, dot(n, half)), 60.f) * .9f);
    float big = smooth(11.3f, 12.4f, s.t) * (1 - smooth(14.2f, 14.9f, s.t));
    float crest = (p.y - s.level) / (std::max(s.amp, .05f) + .75f * big);
    float foam = smooth(.45f, .9f, crest + .9f * (noise(p.x * 9 + s.t * 2, p.z * 14) - .5f) + .3f * (noise(p.x * 25, p.z * 25 - s.t * 3) - .5f)) * smooth(.15f, .5f, s.storm);
    c = mix(c, rgb(0xe8f6ff) * (.8f + .2f * s.lamp), foam);
    return c + V{.25f, .32f, .48f} * s.flash;
}

static V shadeBody(const State& s, const Hit& h, V p, V d) {
    V c = h.color * (lightAt(s, p, h.n) * .85f + V{.22f, .22f, .26f});
    float rim = std::pow(1 - clamp01(-dot(d, h.n)), 3.f);
    c = c + mix({.35f, .5f, .9f}, {.6f, .4f, .2f}, s.lamp) * (rim * .5f);
    return mix(c, h.color * 1.15f, h.glow);
}

struct Frame { State s; Body boat, plug, swim, china; };

static V pixel(const Frame& f, V o, V d, float& depth) {
    const State& s = f.s;
    float bt;
    V c = background(s, o, d, bt);
    depth = bt;
    Hit outside;
    outside.t = bt;
    trace(f.plug, o, d, outside);
    trace(f.china, o, d, outside);
    trace(f.swim, o, d, outside);
    if (outside.t < bt) depth = outside.t, c = shadeBody(s, outside, o + d * outside.t, d);

    float a, z;
    if (!slab(o, d, {-1.85f, AXIS - RAD - .05f, -RAD - .05f}, {2.3f, AXIS + RAD + .05f, RAD + .05f}, a, z)) return c;
    float t = std::max(a, 0.f);
    bool glass = false;
    for (int i = 0; i < 64 && t < z; ++i) {
        float e = bottle(o + d * t);
        if (e < .003f) { glass = true; break; }
        t += e;
    }
    if (!glass || t > depth) return c;
    float enter = t;
    V p = o + d * t, n = bottleNormal(p);
    V in = norm(d - n * .07f);

    // The far wall: step along the inside until the glass is met again.
    float far = .03f;
    for (int i = 0; i < 70 && far < 7; ++i) {
        float e = -bottle(p + in * far);
        if (e < 0) break;
        far += std::max(e, .03f);
    }
    Hit boat;
    boat.t = far;
    trace(f.boat, p, in, boat);
    trace(f.swim, p, in, boat);

    V side = p;
    bool wet = side.y < sea(s, side.x, side.z);
    float surface = -1;
    if (!wet) {
        float u = 0, step = .045f, prev = 0;
        while (u < std::min(far, boat.t)) {
            u = std::min(u + step, far);
            V q = p + in * u;
            if (q.y < sea(s, q.x, q.z)) {
                float lo = prev, hi = u;
                for (int k = 0; k < 6; ++k) {
                    float m = (lo + hi) / 2;
                    V r = p + in * m;
                    (r.y < sea(s, r.x, r.z) ? hi : lo) = m;
                }
                surface = hi;
                break;
            }
            prev = u;
        }
    }

    V behind = c * V{.88f, .97f, .95f};  // what shows through the glass
    V inside = behind;
    float solid = 1e9f;
    if (wet) {
        // The water seen through the side of the glass: clear at the top, deep below, lit under the foam.
        float deep = clamp01((sea(s, side.x, side.z) - side.y) / .75f);
        V water = mix(mix(rgb(0x2aa6b8), rgb(0x147a9c), s.storm), rgb(0x05233d), deep);
        water = water * (.85f + .3f * noise(side.x * 3 - s.t, side.y * 5)) * mix({.8f, .9f, 1.1f}, {1.12f, 1.f, .85f}, s.lamp);
        float line = std::exp(-(sea(s, side.x, side.z) - side.y) * 28);
        water = mix(water, rgb(0xd8f4ff), line * (.45f + .5f * s.storm));
        float bx = (side.x - s.t * .3f) * 22 + 200, by = (side.y - s.t * .2f) * 22 + 200;
        float bubble = hash(int(bx), int(by), 5);
        if (bubble > .985f - .02f * s.storm && deep < .5f && std::hypot(bx - std::floor(bx) - .5f, by - std::floor(by) - .5f) < .2f + .2f * hash(int(bx), int(by), 6)) water = water + V{.25f, .3f, .3f};
        water = water + V{.3f, .45f, .65f} * (s.flash * (1 - .6f * deep));
        float thick = .62f + .3f * deep;
        if (boat.t < far && boat.t < .7f) water = mix(water, shadeBody(s, boat, p + in * boat.t, in) * V{.4f, .65f, .8f}, .55f * std::exp(-boat.t));
        inside = mix(behind, water, thick);
        solid = enter;
    } else if (surface > 0 && surface < boat.t) {
        inside = mix(behind, seaColor(s, p + in * surface, in), .94f);
        solid = enter + surface;
    } else if (boat.t < far) {
        inside = shadeBody(s, boat, p + in * boat.t, in);
        solid = enter + boat.t;
    } else {
        // Storm air inside the bottle.
        float height = p.y + in.y * far * .5f;
        float murk = s.storm * clamp01((height - .9f) / 1.4f) * (.45f + .55f * noise(p.x * 2.2f + s.t * 1.4f, p.y * 3.5f));
        inside = mix(behind, rgb(0x1d2440) + V{.5f, .55f, .8f} * s.flash, murk * .72f);
    }
    if (solid < 1e8f) depth = solid;

    // The glass itself: a bright rim, the lamp and the window in it, and two long soft streaks.
    V r = d - n * (2 * dot(d, n));
    float fres = std::pow(1 - clamp01(-dot(d, n)), p.x > 1.25f ? 1.6f : 3.f);
    V env = mix({.20f, .30f, .55f}, {.75f, .55f, .35f}, s.lamp) + V{.6f, .65f, .8f} * s.flash;
    inside = mix(inside, env, fres * .6f);
    float spot = std::pow(std::max(0.f, dot(r, norm(LAMP - p))), 90.f) * s.lamp
        + std::pow(std::max(0.f, dot(r, norm(V{-.6f, 5.4f, -2.4f} - p))), 120.f) * .6f;
    inside = inside + V{1, .93f, .8f} * spot;
    float radial = (p.y - AXIS) / RAD;
    float streak = std::exp(-std::pow((radial - .7f) * 20, 2.f)) * .28f + std::exp(-std::pow((radial - .55f) * 45, 2.f)) * .14f
        + std::exp(-std::pow((radial + .83f) * 26, 2.f)) * .16f;
    inside = inside + mix({.6f, .75f, 1.f}, {1.f, .88f, .7f}, s.lamp) * (streak * smooth(-1.6f, -1.15f, p.x) * (1 - smooth(.55f, 1.1f, p.x)));
    if (p.x > 2.05f) inside = mix(inside, rgb(0x9fd8c8), .14f);
    return inside;
}

// ---- Camera and what is drawn over the trace -----------------------------------------------------------------

struct Key { float t; V eye, at; };
static const Key KEYS[] = {
    {0.0f, {1.0f, 2.2f, 4.3f}, {-.3f, 1.55f, 0}},
    {2.8f, {3.2f, 3.0f, 8.1f}, {.45f, 1.9f, 0}},
    {4.2f, {2.4f, 2.8f, 6.8f}, {.25f, 2.1f, 0}},
    {5.4f, {1.9f, 2.6f, 6.3f}, {.15f, 1.9f, 0}},
    {6.95f, {1.2f, 2.3f, 5.4f}, {.0f, 1.75f, 0}},
    // inside the storm
    {7.0f, {1.0f, 1.85f, 3.9f}, {-.3f, 1.6f, 0}},
    {11.2f, {-.7f, 1.8f, 3.7f}, {-.35f, 1.65f, 0}},
    {11.25f, {.9f, 2.3f, 4.2f}, {-.45f, 1.7f, 0}},
    {13.2f, {-.6f, 2.5f, 5.0f}, {-.2f, 1.9f, 0}},
    {13.9f, {3.4f, 2.8f, 8.2f}, {.55f, 1.6f, 0}},
    {14.6f, {3.4f, 2.9f, 9.4f}, {1.15f, 1.4f, .4f}},
    {16.2f, {3.0f, 2.8f, 8.8f}, {1.15f, 1.15f, .6f}},
    {20.0f, {2.6f, 2.6f, 8.2f}, {1.25f, 1.05f, .7f}},
};

static void dab(std::vector<V>& col, const std::vector<float>& depth, int W, int H, float x, float y, float z, float radius, V color, float alpha) {
    for (int py = std::max(0, int(y - radius - 1)); py <= std::min(H - 1, int(y + radius + 1)); ++py)
        for (int px = std::max(0, int(x - radius - 1)); px <= std::min(W - 1, int(x + radius + 1)); ++px) {
            size_t i = size_t(py) * W + px;
            float a = alpha * clamp01(radius + .5f - std::hypot(px + .5f - x, py + .5f - y));
            if (a > 0 && z < depth[i] + .05f) col[i] = mix(col[i], color, a);
        }
}

static void frame(int n, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = n / 30.f;
    Frame fr{state(t), {}, {}, {}, {}};
    const State& s = fr.s;
    fr.boat = ship(s);
    fr.plug = cork(s);
    fr.swim = fish(s);
    fr.china = cup();
    int k = 0, last = int(sizeof KEYS / sizeof *KEYS) - 1;
    while (k < last - 1 && t >= KEYS[k + 1].t) ++k;
    float u = smooth(KEYS[k].t, KEYS[k + 1].t, t);
    u = mixf(u, clamp01((t - KEYS[k].t) / (KEYS[k + 1].t - KEYS[k].t)), .5f);
    V eye = mix(KEYS[k].eye, KEYS[k + 1].eye, u), target = mix(KEYS[k].at, KEYS[k + 1].at, u);
    float jolt = s.flash * .05f + s.storm * .012f;
    eye = eye + V{std::sin(t * 41) * jolt, std::sin(t * 33) * jolt, 0};
    V f = norm(target - eye), r = norm(cross(f, V{0, 1, 0})), up = cross(r, f);
    // The frame rolls with the sea once the camera is in close.
    float roll = s.storm * .05f * std::sin(t * 2.2f) * (t > 7.f && t < 13.2f ? 1.f : .25f);
    V r2 = r * std::cos(roll) + up * std::sin(roll), up2 = up * std::cos(roll) - r * std::sin(roll);
    float th = std::tan(25.f * 3.14159265f / 180);

    std::vector<V> col(size_t(W) * H);
    std::vector<float> depth(col.size());
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            float sy = (1 - 2 * (y + .5f) / H) * th, sx = (2 * (x + .5f) / W - 1) * th * W / H;
            V d = norm(f + r2 * sx + up2 * sy);
            col[size_t(y) * W + x] = pixel(fr, eye, d, depth[size_t(y) * W + x]);
        }

    auto project = [&](V p, float& x, float& y, float& z) {
        V q = p - eye;
        float w = dot(q, f);
        x = (dot(q, r2) / (w * th * W / H) + 1) * W / 2;
        y = (1 - dot(q, up2) / (w * th)) * H / 2;
        z = len(q);
        return w > .2f;
    };
    auto line = [&](V a, V b, float wide, V color, float alpha) {
        float ax, ay, az, bx, by, bz;
        if (!project(a, ax, ay, az) || !project(b, bx, by, bz)) return;
        float reach = std::min(std::hypot(bx - ax, by - ay), float(H));
        int steps = std::max(1, int(reach / std::max(1.f, wide * .7f)));
        for (int i = 0; i <= steps; ++i) {
            float v = float(i) / steps;
            dab(col, depth, W, H, mixf(ax, bx, v), mixf(ay, by, v), mixf(az, bz, v), wide, color, alpha);
        }
    };
    float unit = W / 1080.f;
    // Rain inside the glass.
    int drops = int(700 * s.storm);
    for (int i = 0; i < drops; ++i) {
        float x = -1.6f + 2.7f * hash(i, 11), z = -.95f + 1.9f * hash(i, 12);
        float fall = std::fmod(hash(i, 13) + t * (1.5f + hash(i, 14)), 1.f);
        V a{x - fall * .45f, 2.8f - fall * 1.9f, z};
        V b = a + V{-.035f, -.12f, 0};
        if (bottle(a) < -.08f && b.y > sea(s, x, z)) line(a, b, 1.1f * unit, {.72f, .84f, 1.f}, .38f);
    }
    // Spray torn off the crests.
    for (int i = 0; i < int(520 * s.storm * s.storm); ++i) {
        float x = -1.55f + 2.6f * hash(i, 21), z = -.9f + 1.8f * hash(i, 22);
        float life = std::fmod(hash(i, 23) + t * 1.9f, 1.f);
        float crest = sea(s, x, z);
        if (crest < s.level + s.amp * .2f) continue;
        V p{x - life * .25f, crest + 2.0f * life * (1 - life) * (.2f + .35f * hash(i, 24)), z};
        float px, py, pz;
        if (bottle(p) < -.06f && project(p, px, py, pz)) dab(col, depth, W, H, px, py, pz, (1.2f + 2.2f * hash(i, 25)) * unit, {.92f, .97f, 1.f}, .75f * (1 - life));
    }
    // A bolt from the top of the glass to the sea.
    if (s.age < .28f && s.strike >= 0) {
        float x = s.strike % 2 ? .5f : -1.05f, sky = AXIS + RAD - .08f;
        V a{x, sky, -.25f};
        float end = sea(s, x, -.25f);
        for (int i = 1; i <= 9; ++i) {
            float v = i / 9.f;
            V b{x + (hash(i, s.strike, 31) - .5f) * .42f, mixf(sky, end, v), -.25f + (hash(i, s.strike, 32) - .5f) * .3f};
            line(a, b, 7 * unit, {.55f, .65f, 1.f}, .22f);
            line(a, b, 2.2f * unit, {1.f, 1.f, 1.f}, .95f);
            if (i == 3 || i == 6) line(a, a + V{(hash(i, s.strike, 33) - .5f) * .9f, -.35f, 0}, 1.3f * unit, {.85f, .9f, 1.f}, .8f);
            a = b;
        }
    }
    // The splash in the cup, as the fish lands and after each jump.
    for (float hit : {SPLASH, 17.75f, 19.15f}) {
        float age = t - hit, px, py, pz;
        if (age < 0 || age > .6f) continue;
        for (int i = 0; i < 60; ++i) {
            float turn = hash(i, 51) * 6.283f, out = .25f + .6f * hash(i, 52);
            V p = CUP_AT + V{std::cos(turn) * (.2f + out * age), RIM + (1.0f + 1.6f * hash(i, 53)) * age - 4.5f * age * age, std::sin(turn) * (.2f + out * age)};
            if (project(p, px, py, pz)) dab(col, depth, W, H, px, py, pz - .05f, (2 + 4 * hash(i, 54)) * unit, {.75f, .92f, 1.f}, .9f * (1 - age / .6f));
        }
    }
    // What the storm throws out of the neck.
    float since = t - POP;
    if (since > 0 && since < 1.6f)
        for (int i = 0; i < 260; ++i) {
            float age = since - .5f * hash(i, 41);
            if (age < 0) continue;
            V p{2.22f, AXIS, 0};
            p = p + V{(.4f + 1.5f * hash(i, 42)) * age, (1.8f * hash(i, 43)) * age - 3.4f * age * age, (hash(i, 44) - .2f) * 1.5f * age};
            float px, py, pz;
            if (p.y > .02f && project(p, px, py, pz)) dab(col, depth, W, H, px, py, pz, (2 + 4 * hash(i, 45)) * unit, {.75f, .9f, 1.f}, .8f);
        }

    out.assign(size_t(W) * H * 3, 0);
    float white = t >= POP && t < POP + .25f ? .42f * (1 - (t - POP) / .25f) : 0;
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            size_t i = size_t(y) * W + x;
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f, fall = 1 - .55f * (ux * ux + uy * uy);
            float grain = (hash(x, y, n) - .5f) * .022f;
            V c = mix(col[i] * fall, {1, 1, 1}, white);
            // Soft shoulder, so that the lamp and the lightning do not clip flat.
            auto tone = [&](float v) { return clamp01((v < .8f ? v : .8f + .2f * (1 - std::exp(-(v - .8f) * 3))) + grain); };
            uint8_t* o = &out[i * 3];
            o[0] = uint8_t(tone(c.x) * 255 + .5f);
            o[1] = uint8_t(tone(c.y) * 255 + .5f);
            o[2] = uint8_t(tone(c.z) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: bottle FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
