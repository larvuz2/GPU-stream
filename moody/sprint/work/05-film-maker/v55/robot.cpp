// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V55, "The robot at the red light": a small robot rolls up to a red light at dawn in a snowed, empty street, waits
// though nobody is there to see it, and rolls past us when the light turns green. Staged in the manner of
// C++ 3D Styles (petergpt and contributors, MIT): every surface and movement is this file.
//
// A frame is ray traced: the street is a ground plane and analytic boxes; the robot, the bird, and the signal are
// distance solids marched inside bounding spheres. The robot's eyes are drawn on its visor in the visor's own
// coordinates, its wheel tracks are the path it has driven, and snow and steam are projected over the result and
// tested against its depth. Edge pixels are traced three more times. Everything is a function of the time alone.
//
// `robot FIRST COUNT WIDTH` writes raw RGB frames of WIDTH x WIDTH*16/9 at 30 fps.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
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
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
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

// The value at second t of a track of {second, value} marks, easing between them.
struct Mark { float t, v; };
static float key(float t, std::initializer_list<Mark> marks) {
    Mark last = *marks.begin();
    for (Mark m : marks) {
        if (t <= m.t) return m.t <= last.t ? m.v : mixf(last.v, m.v, smooth(last.t, m.t, t));
        last = m;
    }
    return last.v;
}

// ---- The clock of the film -------------------------------------------------------------------------------------

static const float GREEN = 13.6f;

struct State {
    float t;
    V pos;                              // the robot's feet
    float heading, dip, lean;           // body yaw (0 faces the camera), forward pitch, sideways roll
    float headYaw, headPitch, headRoll, hop;
    float gazeX, gazeY, open, happy, wink;
    float cap, antenna, roll;           // snow on its head, antenna sway, how far the wheels have turned
    float green;
};

// Where the robot's feet are.
static V path(float t) {
    float x = key(t, {{-.7f, -1.45f}, {1.7f, 0}, {10.4f, 0}, {13.9f, 0}, {17.0f, -.02f}, {20.0f, .26f}});
    float z = key(t, {{-.7f, 1.05f}, {1.7f, 0}, {10.4f, 0}, {11.4f, .34f}, {12.1f, .34f}, {12.9f, 0}, {13.95f, 0}, {17.0f, 2.55f}, {20.0f, 2.95f}});
    return {x, 0, z};
}

static State state(float t) {
    State s{};
    s.t = t;
    s.pos = path(t);
    s.heading = key(t, {{0, .95f}, {1.0f, .8f}, {2.1f, .08f}, {13.9f, .08f}, {15.0f, -.05f}, {17.0f, .1f}, {20, .16f}});
    s.dip = key(t, {{0, 0}, {1.35f, -.02f}, {1.75f, .17f}, {2.15f, -.07f}, {2.5f, 0}, {10.4f, 0}, {11.0f, .1f}, {12.1f, .1f}, {12.5f, -.09f}, {13.0f, 0}, {13.75f, 0}, {13.95f, -.12f}, {14.6f, .09f}, {16.6f, .03f}, {17.0f, .12f}, {17.4f, -.04f}, {17.8f, 0}});
    s.lean = key(t, {{0, -.04f}, {2.0f, 0}, {5.6f, 0}, {6.1f, .05f}, {6.6f, 0}, {17.8f, 0}, {18.3f, -.07f}, {19.6f, -.07f}});
    // The head: it faces us, looks up at the light, then down each side of the empty road.
    s.headYaw = key(t, {{0, -.6f}, {1.6f, -.5f}, {2.1f, .1f}, {2.4f, .72f}, {3.3f, .72f}, {3.8f, -.85f}, {4.5f, -.85f}, {5.2f, .8f}, {5.8f, .8f}, {6.3f, 0},
                        {9.0f, 0}, {9.5f, .35f}, {9.9f, -.45f}, {10.35f, -.8f}, {10.9f, -.75f}, {11.3f, .12f}, {11.6f, -.85f}, {12.0f, -.85f}, {12.35f, .7f}, {13.0f, .1f}, {13.7f, .65f}, {14.2f, 0}, {17.6f, 0}, {18.0f, -.08f}});
    s.headPitch = key(t, {{0, 0}, {1.7f, .15f}, {2.1f, 0}, {2.5f, -.34f}, {3.3f, -.34f}, {3.8f, 0}, {5.8f, 0}, {7.0f, 0}, {7.25f, .16f}, {7.7f, -.12f}, {8.8f, -.05f},
                          {9.6f, -.2f}, {10.4f, .02f}, {11.5f, -.1f}, {12.2f, -.3f}, {12.8f, .12f}, {13.4f, .22f}, {13.75f, -.34f}, {14.3f, -.04f}, {17.0f, 0}, {17.3f, -.1f}, {18, 0}});
    s.headRoll = key(t, {{0, 0}, {2.6f, 0}, {3.0f, .16f}, {3.5f, 0}, {7.3f, 0}, {7.8f, -.13f}, {8.6f, .1f}, {9.2f, 0}, {12.8f, 0}, {13.3f, -.14f}, {13.7f, 0}, {17.6f, 0}, {18.1f, .17f}, {20, .14f}});
    s.hop = t > 14.0f && t < 14.5f ? .13f * std::sin((t - 14.0f) * 6.2832f) * (t < 14.5f ? 1 : 0) : 0;
    s.hop = std::max(s.hop, 0.f);
    s.gazeX = key(t, {{0, -.3f}, {2.0f, 0}, {2.4f, .7f}, {3.3f, .7f}, {3.6f, -1}, {4.5f, -1}, {4.9f, 1}, {5.8f, 1}, {6.2f, 0}, {9.0f, 0}, {9.4f, .5f}, {10.0f, -.6f}, {10.4f, -1}, {10.9f, 1}, {12.1f, .7f}, {12.9f, 0}, {13.5f, .7f}, {14.2f, 0}});
    s.gazeY = key(t, {{0, 0}, {2.2f, 0}, {2.5f, .8f}, {3.3f, .8f}, {3.6f, 0}, {6.95f, 0}, {7.15f, 1}, {8.7f, 1}, {9.3f, .4f}, {10.3f, 0}, {11.8f, 0}, {12.2f, .9f}, {12.8f, -.5f}, {13.3f, -.5f}, {13.65f, .9f}, {14.2f, 0}});
    s.open = key(t, {{0, 1}, {1.7f, .65f}, {2.0f, 1}, {12.4f, 1}, {13.0f, .34f}, {13.55f, .34f}, {13.72f, 1.3f}, {14.1f, 1.2f}});
    for (float at : {.95f, 2.9f, 6.35f, 8.15f, 11.95f, 17.45f}) s.open *= 1 - clamp01(1 - std::fabs(t - at) / .09f);
    s.happy = smooth(14.05f, 14.25f, t);
    s.wink = smooth(18.05f, 18.2f, t) * (1 - smooth(18.75f, 18.9f, t));
    s.cap = smooth(2.6f, 13.0f, t) * (1 - smooth(14.0f, 14.25f, t));
    s.antenna = .12f * std::sin(t * 5.3f) + .5f * s.dip + (t > 1.7f ? .45f * std::sin((t - 1.7f) * 17) * std::exp(-(t - 1.7f) * 3) : 0)
        + (t > 14.0f ? .5f * std::sin((t - 14) * 16) * std::exp(-(t - 14) * 2.2f) : 0);
    float driven = 0;
    V at = path(0);
    for (int i = 1; i <= int(t * 30); ++i) {
        V next = path(i / 30.f);
        driven += std::hypot(next.x - at.x, next.z - at.z) * (next.z < at.z && t > 12 ? -1 : 1);
        at = next;
    }
    s.roll = driven / .23f;
    s.green = smooth(GREEN, GREEN + .08f, t);
    return s;
}

// ---- Distance solids ------------------------------------------------------------------------------------------

struct Frame3 {
    V o, x, y, z;
    V local(V p) const { V d = p - o; return {dot(d, x), dot(d, y), dot(d, z)}; }
    V world(V n) const { return x * n.x + y * n.y + z * n.z; }
};

static Frame3 turned(V o, float yaw, float pitch, float roll) {
    float cy = std::cos(yaw), sy = std::sin(yaw), cp = std::cos(pitch), sp = std::sin(pitch), cr = std::cos(roll), sr = std::sin(roll);
    V x{cy, 0, -sy}, z{sy * cp, -sp, cy * cp};
    V y = cross(z, x);
    return {o, x * cr + y * sr, y * cr - x * sr, z};
}

static float roundBox(V p, V h, float r) {
    V q{std::fabs(p.x) - h.x + r, std::fabs(p.y) - h.y + r, std::fabs(p.z) - h.z + r};
    V o{std::max(q.x, 0.f), std::max(q.y, 0.f), std::max(q.z, 0.f)};
    return len(o) + std::min(std::max({q.x, q.y, q.z}), 0.f) - r;
}
static float ball(V p, V h) {
    V k{p.x / h.x, p.y / h.y, p.z / h.z};
    float k0 = len(k), k1 = len({k.x / h.x, k.y / h.y, k.z / h.z});
    return k0 * (k0 - 1) / std::max(k1, 1e-6f);
}
static float rod(V p, V a, V b, float r) {
    V pa = p - a, ba = b - a;
    return len(pa - ba * clamp01(dot(pa, ba) / dot(ba, ba))) - r;
}

enum Mat { NONE, CHEST, PAINT, DARK, METAL, VISOR, SCARF, SNOW, BULB, BIRD, BELLY, BEAK, POLE, HOUSING, LENS_R, LENS_Y, LENS_G };

struct Near { float d = 1e9f; Mat m = NONE; V at{}; };
static void put(Near& n, float d, Mat m, V at = {}) { if (d < n.d) n = {d, m, at}; }

struct Rig {
    Frame3 body, head;
    V bird;
    float birdYaw, flap;
    bool birdSeen;
};

static const V HEAD_HALF{.45f, .33f, .34f};

static Rig rig(const State& s) {
    Rig r;
    V feet = s.pos + V{0, s.hop, 0};
    r.body = turned(feet + V{0, .23f, 0}, s.heading, s.dip, s.lean);
    float bob = .012f * std::sin(s.t * 3.4f);
    r.head = turned(r.body.o + r.body.world({0, .93f + bob, .02f}), s.heading + s.headYaw, s.headPitch + s.dip * .5f, s.headRoll + s.lean);
    // The bird drops onto the robot's head, then crosses against the light.
    V perch = r.head.o + r.head.world({-.2f, HEAD_HALF.y + .10f + .1f * s.cap, .05f});
    float in = clamp01((s.t - 6.2f) / .85f), out = clamp01((s.t - 8.75f) / 1.7f);
    r.birdSeen = s.t > 6.2f && s.t < 10.38f;
    r.flap = 0;
    r.birdYaw = -.3f;
    if (s.t < 7.05f) {
        r.bird = mix(V{-1.7f, 2.9f, .7f}, perch, smooth(0, 1, in));
        r.bird.y += .25f * std::sin(in * 3.14159f);
        r.flap = std::sin(s.t * 38);
        r.birdYaw = 1.2f - 1.5f * in;
    } else if (s.t < 8.75f) {
        float hop = s.t > 7.85f && s.t < 8.1f ? std::sin((s.t - 7.85f) / .25f * 3.14159f) : 0;
        r.bird = perch + V{0, .09f * hop, 0};
        r.birdYaw = -.3f + 1.3f * smooth(7.8f, 8.0f, s.t) - 1.9f * smooth(8.45f, 8.65f, s.t);
    } else {
        V far{-1.35f, .95f, 3.1f};
        r.bird = mix(perch, far, out);
        r.bird.y += .45f * std::sin(out * 3.14159f);
        r.flap = std::sin(s.t * 36);
        r.birdYaw = -.9f;
    }
    return r;
}

static Near robot(const State& s, const Rig& r, V p) {
    Near n;
    V b = r.body.local(p);
    // Wheels, with a hub and four spokes that turn.
    for (float side : {-1.f, 1.f}) {
        V q = b - V{side * .40f, 0, 0};
        float radial = std::hypot(q.y, q.z) - .17f;
        float tire = std::hypot(std::max(radial, 0.f), std::max(std::fabs(q.x) - .05f, 0.f)) + std::min(std::max(radial, std::fabs(q.x) - .05f), 0.f) - .06f;
        put(n, tire, DARK);
        float c = std::cos(s.roll), si = std::sin(s.roll);
        V w{q.x, q.y * c - q.z * si, q.y * si + q.z * c};
        put(n, roundBox(w - V{side * .105f, 0, 0}, {.018f, .14f, .026f}, .012f), METAL);
        put(n, roundBox(w - V{side * .105f, 0, 0}, {.018f, .026f, .14f}, .012f), METAL);
        put(n, ball(q - V{side * .11f, 0, 0}, {.045f, .06f, .06f}), PAINT);
    }
    put(n, rod(b, {-.36f, 0, 0}, {.36f, 0, 0}, .045f), METAL);
    put(n, roundBox(b - V{0, .31f, 0}, {.29f, .27f, .24f}, .15f), CHEST, b);
    put(n, roundBox(b - V{0, .59f, 0}, {.11f, .10f, .11f}, .04f), METAL);
    // The scarf, and its end blown to one side.
    {
        V q = b - V{0, .60f, 0};
        float ring = std::hypot(std::hypot(q.x, q.z) - .17f, q.y) - .075f;
        put(n, ring, SCARF, q);
        float wave = .05f * std::sin(s.t * 6.5f);
        put(n, rod(b, {.12f, .58f, .17f}, {.24f, .34f, .29f + wave * .4f}, .052f), SCARF, q);
    }
    // Arms: they hang while it waits and lift when the light turns.
    for (float side : {-1.f, 1.f}) {
        float up = smooth(14.0f, 14.4f, s.t) * (1 - smooth(15.4f, 16.0f, s.t)) + (side > 0 ? smooth(16.9f, 17.3f, s.t) : 0);
        float wave = side > 0 && s.t > 17.2f ? .09f * std::sin((s.t - 17.2f) * 11) : 0;
        V hand{side * (.47f + .08f * up) + wave, .16f + .62f * up, .08f};
        put(n, rod(b, {side * .28f, .42f, 0}, hand, .042f), METAL);
        put(n, ball(b - hand, {.08f, .08f, .08f}), PAINT);
    }
    V h = r.head.local(p);
    put(n, roundBox(h, HEAD_HALF, .2f), PAINT, h);
    put(n, roundBox(h - V{0, -.02f, HEAD_HALF.z - .03f}, {.34f, .215f, .055f}, .05f), VISOR, h);
    for (float side : {-1.f, 1.f}) put(n, roundBox(h - V{side * (HEAD_HALF.x + .02f), 0, 0}, {.05f, .12f, .12f}, .045f), METAL);
    V tip{-.02f + .14f * std::sin(s.antenna), HEAD_HALF.y + .24f, -.06f};
    put(n, rod(h, {0, HEAD_HALF.y - .02f, -.06f}, tip, .016f), METAL);
    put(n, ball(h - tip, {.06f, .06f, .06f}), BULB);
    if (s.cap > .02f) {
        float k = s.cap;
        float lump = .012f * std::sin(h.x * 27) * std::sin(h.z * 23);
        put(n, ball(h - V{.02f, HEAD_HALF.y - .015f, 0}, {.33f * (.45f + .55f * k), .02f + .12f * k, .27f * (.45f + .55f * k)}) + lump, SNOW);
    }
    return n;
}

static Near bird(const State& s, const Rig& r, V p) {
    Near n;
    Frame3 f = turned(r.bird, r.birdYaw, 0, 0);
    V b = f.local(p);
    put(n, ball(b, {.105f, .10f, .12f}), BIRD);
    put(n, ball(b - V{0, -.028f, .04f}, {.08f, .07f, .095f}), BELLY);
    put(n, ball(b - V{0, .085f, .07f}, {.072f, .068f, .068f}), BIRD);
    put(n, rod(b, {0, .08f, .13f}, {0, .07f, .19f}, .017f), BEAK);
    put(n, ball(b - V{.047f, .105f, .115f}, {.015f, .015f, .015f}), DARK);
    put(n, ball(b - V{-.047f, .105f, .115f}, {.015f, .015f, .015f}), DARK);
    put(n, rod(b, {0, .01f, -.09f}, {0, .05f, -.2f}, .025f), BIRD);
    for (float side : {-1.f, 1.f}) {
        V tip = r.flap != 0 ? V{side * .25f, .03f + .13f * r.flap, -.03f} : V{side * .11f, -.01f, -.1f};
        put(n, rod(b, {side * .07f, .02f, 0}, tip, .03f), BIRD);
        put(n, rod(b, {side * .035f, -.08f, .02f}, {side * .04f, -.14f, .04f}, .008f), BEAK);
    }
    return n;
}

static const V SIGNAL{1.02f, 0, -.42f};
static const float LENS_Y_AT = 2.33f;

static Near signalPost(V p) {
    Near n;
    V q = p - SIGNAL;
    put(n, rod(q, {0, 0, 0}, {0, 1.95f, 0}, .06f), POLE);
    put(n, ball(q - V{0, .03f, 0}, {.17f, .09f, .17f}), SNOW);
    Frame3 f = turned(SIGNAL + V{0, LENS_Y_AT, 0}, -.78f, 0, 0);
    V h = f.local(p);
    put(n, roundBox(h, {.19f, .48f, .12f}, .06f), HOUSING);
    const Mat lens[3] = {LENS_R, LENS_Y, LENS_G};
    for (int i = 0; i < 3; ++i) {
        V c{0, .29f - .29f * i, .115f};
        put(n, ball(h - c, {.11f, .11f, .08f}), lens[i]);
        // A hood over each lens.
        float a = std::hypot(h.x - c.x, h.y - c.y) - .13f;
        float hood = std::max({std::fabs(a) - .014f, std::fabs(h.z - .17f) - .07f, c.y - h.y});
        put(n, hood, HOUSING);
    }
    put(n, ball(h - V{0, .50f, .02f}, {.2f, .07f, .14f}), SNOW);
    return n;
}

struct Hit { float t = 1e9f; Mat m = NONE; V n{}, at{}; };

template <typename F>
static void march(const F& field, V center, float radius, V o, V d, Hit& best) {
    V oc = o - center;
    float mid = dot(oc, d), c = dot(oc, oc) - radius * radius, q = mid * mid - c;
    if (q < 0) return;
    float t = std::max(0.f, -mid - std::sqrt(q)), end = std::min(best.t, -mid + std::sqrt(q));
    for (int i = 0; i < 110 && t < end; ++i) {
        V p = o + d * t;
        Near e = field(p);
        if (e.d < .0016f) {
            const float h = .002f;
            V a{1, -1, -1}, b{-1, -1, 1}, cc{-1, 1, -1}, dd{1, 1, 1};
            V n = norm(a * field(p + a * h).d + b * field(p + b * h).d + cc * field(p + cc * h).d + dd * field(p + dd * h).d);
            best = {t, e.m, n, e.at};
            return;
        }
        t += std::max(e.d * .85f, .0012f);
    }
}

struct Scene {
    State s;
    Rig r;
    std::vector<V> tracks[2];
};

static void solids(const Scene& sc, V o, V d, Hit& hit) {
    march([&](V p) { return robot(sc.s, sc.r, p); }, sc.r.body.o + V{0, .62f, 0}, 1.25f, o, d, hit);
    if (sc.r.birdSeen) march([&](V p) { return bird(sc.s, sc.r, p); }, sc.r.bird, .36f, o, d, hit);
    march(signalPost, SIGNAL + V{0, 1.45f, 0}, 1.55f, o, d, hit);
}

// ---- The street -----------------------------------------------------------------------------------------------

struct Block { V lo, hi; int color; int kind; };  // kind 0 house, 1 snow, 2 plain
static std::vector<Block> street() {
    std::vector<Block> b;
    auto box = [&](float x0, float x1, float y0, float y1, float z0, float z1, int color, int kind) {
        b.push_back({{x0, y0, z0}, {x1, y1, z1}, color, kind});
    };
    const int walls[6] = {0x9c5b58, 0x4f6d8f, 0xb98a5e, 0x6e5a86, 0x4d7d78, 0xa8736a};
    // The houses across the pavement behind the robot, with a lane between them that runs into the dawn.
    float x = -9.4f;
    for (int i = 0; i < 12; ++i) {
        float wide = 1.25f + .7f * hash(i, 3), tall = 1.75f + 1.15f * hash(i, 5);
        float z = -4.6f - .5f * hash(i, 8);
        if (x < -.55f && x + wide > -.55f) wide = -.55f - x;
        box(x, x + wide, 0, tall, z - 1.5f, z, walls[i % 6], 0);
        box(x - .06f, x + wide + .06f, tall, tall + .13f, z - 1.56f, z + .09f, 0xe8edfa, 1);
        if (hash(i, 9) > .35f) {
            float c = x + wide * (.25f + .5f * hash(i, 10));
            box(c - .13f, c + .13f, tall, tall + .55f, z - .8f, z - .5f, 0x6a4a52, 2);
            box(c - .16f, c + .16f, tall + .55f, tall + .66f, z - .83f, z - .47f, 0xe8edfa, 1);
        }
        x += wide + .04f;
        if (std::fabs(x + .55f) < .1f) x = .65f;
        if (x > 9) break;
    }
    box(-3.4f, -1.2f, 0, 1.3f, -12.5f, -12, 0x8a7096, 0);
    box(-1.3f, .4f, 0, 1.0f, -16.5f, -16, 0x9a7fa4, 0);
    box(.3f, 2.8f, 0, 1.6f, -13.5f, -13, 0x8a7096, 0);
    // A lamp post far down the pavement and a post box, both capped with snow.
    box(-2.33f, -2.25f, 0, 2.7f, -2.1f, -2.02f, 0x2c2a45, 2);
    box(-2.44f, -2.14f, 2.7f, 2.95f, -2.21f, -1.91f, 0xffd27a, 2);
    box(-2.48f, -2.10f, 2.95f, 3.05f, -2.25f, -1.87f, 0xe8edfa, 1);
    box(1.95f, 2.4f, 0, .78f, -1.9f, -1.5f, 0x2f4f6a, 2);
    box(1.92f, 2.43f, .78f, .9f, -1.93f, -1.47f, 0xe8edfa, 1);
    return b;
}
static const std::vector<Block> STREET = street();

static V skyColor(V d, float t) {
    float h = std::max(d.y, 0.f);
    V c = mix(rgb(0xffc09a), rgb(0xf29ab0), smooth(.02f, .16f, h));
    c = mix(c, rgb(0x9a86c8), smooth(.12f, .30f, h));
    c = mix(c, rgb(0x46558f), smooth(.28f, .6f, h));
    float glow = std::max(0.f, dot(d, norm({-.05f, .06f, -1})));
    c = c + rgb(0xffb060) * (std::pow(glow, 40.f) * .7f);
    float cloud = smooth(.52f, .8f, noise(d.x * 5 + t * .03f + 9, d.y * 22) * .65f + noise(d.x * 13, d.y * 40) * .35f);
    return mix(c, rgb(0xffb7a8), cloud * .5f * smooth(.05f, .14f, h) * (1 - smooth(.3f, .5f, h)));
}

static V signalColor(const State& s) { return mix(V{1.0f, .10f, .08f}, V{.12f, 1.0f, .52f}, s.green); }
static V signalLamp(const State& s) {
    Frame3 f = turned(SIGNAL + V{0, LENS_Y_AT, 0}, -.78f, 0, 0);
    return f.o + f.world({0, .29f - .58f * s.green, .3f});
}

// The dawn, the blue sky, and the signal on a surface at `p` facing `n`.
static V lightAt(const Scene& sc, V p, V n) {
    V sun = norm({-.55f, .45f, -.7f}), fill = norm({-.35f, .55f, .76f});
    V c = V{.40f, .46f, .70f} * (.72f + .28f * n.y) + V{1.0f, .56f, .40f} * (std::max(0.f, dot(n, sun)) * .75f)
        + V{.56f, .46f, .50f} * std::max(0.f, dot(n, fill));
    V to = signalLamp(sc.s) - p;
    float d2 = dot(to, to);
    float lit = std::max(0.f, dot(n, norm(to)) * .75f + .25f) * (1.5f + 1.5f * sc.s.green) / (1.1f + d2);
    return c + signalColor(sc.s) * lit;
}

static V fog(V c, V d, float t, float clock) {
    float f = 1 - std::exp(-std::max(0.f, t - 5.5f) * .05f);
    return mix(c, skyColor(norm({d.x, .04f, d.z}), clock), f * .8f);
}

static float trackAt(const Scene& sc, V p) {
    float best = 1e9f;
    for (const auto& line : sc.tracks)
        for (size_t i = 1; i < line.size(); ++i) {
            V a = line[i - 1], ba = line[i] - a, pa = p - a;
            float h = clamp01(dot(pa, ba) / std::max(dot(ba, ba), 1e-9f));
            V q = pa - ba * h;
            best = std::min(best, q.x * q.x + q.z * q.z);
        }
    return std::sqrt(best);
}

static V ground(const Scene& sc, V p, V d, float dist) {
    const State& s = sc.s;
    float e = .06f;
    auto relief = [](float x, float z) { return noise(x * 2.3f, z * 2.3f) * .7f + noise(x * 7, z * 7) * .25f + noise(x * 23, z * 23) * .05f; };
    float h = relief(p.x, p.z);
    V n = norm({(h - relief(p.x + e, p.z)) * .75f, 1, (h - relief(p.x, p.z + e)) * .75f});
    V base = mix(rgb(0xd6dcf2), rgb(0xf6f6ff), noise(p.x * 1.1f + 5, p.z * 1.1f));
    bool road = p.z > .52f && p.z < 4.4f;
    if (road) {
        // Slush on the road, with the crossing showing through where the snow is thin.
        float thin = smooth(.34f, .72f, noise(p.x * 1.7f, p.z * 1.2f) * .7f + noise(p.x * 6, p.z * 6) * .3f);
        base = mix(base, rgb(0x8d8fb0), .28f + .25f * thin);
        bool stripe = std::fabs(p.x) < 1.6f && std::fmod(p.x + 10.13f, .52f) < .27f && p.z > .72f && p.z < 3.9f;
        if (stripe) base = mix(base, rgb(0xfdfaf0), .45f + .5f * thin);
        else if (std::fabs(p.x) < 1.7f && p.z > .7f && p.z < 3.95f) base = mix(base, rgb(0x55586e), thin * .6f);
    }
    if (std::fabs(p.z - .49f) < .035f) base = base * .72f;
    V color = base * lightAt(sc, p, n) * .78f;
    if (dist < 14) {
        float track = trackAt(sc, p);
        float rut = 1 - smooth(.045f, .085f, track), ridge = smooth(.06f, .09f, track) * (1 - smooth(.09f, .13f, track));
        color = color * (1 - .34f * rut * (.8f + .2f * noise(p.x * 40, p.z * 40))) + V{.08f, .08f, .1f} * ridge;
    }
    // Contact shade under the robot and the signal.
    float under = std::hypot(p.x - s.pos.x, (p.z - s.pos.z) * 1.35f);
    color = color * mix(V{.42f, .46f, .66f}, {1, 1, 1}, smooth(.1f, .85f + s.hop, under));
    float long_ = std::hypot((p.x - s.pos.x - .45f) * .8f, (p.z - s.pos.z - .2f) * 2.2f);
    color = color * mix(V{.80f, .80f, .92f}, {1, 1, 1}, smooth(.25f, .9f, long_));
    color = color * (.6f + .4f * smooth(.06f, .3f, std::hypot(p.x - SIGNAL.x, p.z - SIGNAL.z)));
    // The signal's color pooled on the snow, and a warm one under the far lamp.
    float pool = std::exp(-((p.x - .25f) * (p.x - .25f) + (p.z - .1f) * (p.z - .1f)) * .55f);
    color = color + signalColor(s) * (pool * (.13f + .15f * s.green));
    color = color + rgb(0xffb050) * (.3f * std::exp(-((p.x + 2.3f) * (p.x + 2.3f) + (p.z + 2) * (p.z + 2)) * 1.6f));
    if (hash(int(p.x * 70 + 900), int(p.z * 70 + 900)) > .994f && dist < 9) color = color + V{.3f, .3f, .34f} * (.5f + .5f * std::sin(s.t * 4 + p.x * 90));
    return color;
}

static V street(const Scene& sc, V o, V d, float& t) {
    const State& s = sc.s;
    t = 1e9f;
    const Block* block = nullptr;
    for (const Block& b : STREET) {
        float t0 = -1e9f, t1 = 1e9f;
        const float O[3] = {o.x, o.y, o.z}, D[3] = {d.x, d.y, d.z}, L[3] = {b.lo.x, b.lo.y, b.lo.z}, H[3] = {b.hi.x, b.hi.y, b.hi.z};
        for (int k = 0; k < 3; ++k) {
            float inv = 1 / (std::fabs(D[k]) < 1e-6f ? 1e-6f : D[k]);
            float a = (L[k] - O[k]) * inv, c = (H[k] - O[k]) * inv;
            t0 = std::max(t0, std::min(a, c));
            t1 = std::min(t1, std::max(a, c));
        }
        if (t1 > std::max(t0, 0.f) && t0 > 0 && t0 < t) t = t0, block = &b;
    }
    if (d.y < -1e-4f) {
        float g = -o.y / d.y;
        if (g < t) {
            t = g;
            V p = o + d * g;
            return fog(ground(sc, p, d, g), d, g, s.t);
        }
    }
    if (!block) return skyColor(d, s.t);
    V p = o + d * t;
    const float e = .0015f;
    V n = p.x < block->lo.x + e ? V{-1, 0, 0} : p.x > block->hi.x - e ? V{1, 0, 0} : p.y > block->hi.y - e ? V{0, 1, 0}
        : p.y < block->lo.y + e ? V{0, -1, 0} : V{0, 0, 1};
    V base = rgb(block->color);
    if (block->color == 0xffd27a) return base * 1.15f;
    V color = base * lightAt(sc, p, n) * (block->kind == 1 ? .86f : .80f);
    if (block->kind == 0 && std::fabs(n.z) > .5f) {
        // Windows with a sill of snow; a few are lit, early risers behind drawn curtains.
        float wide = block->hi.x - block->lo.x;
        int across = std::max(1, int(wide / .55f));
        float u = (p.x - block->lo.x) / wide * across, v = (p.y - .25f) / .68f;
        float fu = u - std::floor(u), fv = v - std::floor(v);
        if (v > 0 && p.y < block->hi.y - .2f) {
            bool glass = fu > .24f && fu < .76f && fv > .24f && fv < .82f;
            if (glass) {
                float pick = hash(int(u) + int(block->lo.x * 10), int(v), 4);
                bool lit = pick > .66f;
                color = lit ? mix(rgb(0xffb14e), rgb(0xffe0a0), fv) * .98f : mix(rgb(0x2b3158), rgb(0x8a78a8), fv * .6f);
                if (std::fabs(fu - .5f) < .025f || std::fabs(fv - .55f) < .03f) color = color * .55f;
            } else if (fu > .2f && fu < .8f && fv > .17f && fv < .24f) {
                color = rgb(0xdfe4f8) * .9f;
            }
        }
    }
    return fog(color, d, t, s.t);
}

// ---- A ray ----------------------------------------------------------------------------------------------------

// The eyes, drawn on the visor: ovals that look and blink, turn into happy arches, and wink.
static V face(const State& s, V h) {
    V screen = mix(rgb(0x0b1024), rgb(0x1a2748), clamp01((h.y + .25f) * 2.0f));
    float x = h.x - .055f * s.gazeX, y = h.y + .02f - .04f * s.gazeY;
    float glow = 0, core = 0;
    for (float side : {-1.f, 1.f}) {
        float u = x - side * .14f, v = y;
        float open = std::max(.07f, s.open);
        if (side > 0) open = mixf(open, .07f, s.wink);
        float oval = (std::hypot(u / .068f, v / (.095f * open)) - 1) * std::min(.068f, .095f * open);
        float arch = std::max(std::fabs(std::hypot(u, v + .035f) - .085f) - .022f, -(v + .005f));
        float d = mixf(oval, arch, s.happy);
        core = std::max(core, 1 - smooth(-.004f, .006f, d));
        glow = std::max(glow, std::exp(-std::max(d, 0.f) * 38));
    }
    V color = screen + rgb(0x4fe8ff) * (glow * .42f);
    color = mix(color, rgb(0xd8ffff), core);
    for (float side : {-1.f, 1.f}) {
        float blush = std::hypot((h.x - side * .25f) / .05f, (h.y + .14f) / .026f);
        color = mix(color, rgb(0xff7a90), (1 - smooth(.6f, 1.2f, blush)) * s.happy);
    }
    return color;
}

static V surface(const Scene& sc, const Hit& h, V p, V d) {
    const State& s = sc.s;
    float fres = std::pow(1 - clamp01(-dot(d, h.n)), 3.f);
    V light = lightAt(sc, p, h.n);
    V refl = d - h.n * (2 * dot(d, h.n));
    float spec = std::pow(std::max(0.f, dot(refl, norm({-.35f, .55f, .76f}))), 30.f);
    float occ = .65f + .35f * smooth(0, .5f, p.y);
    V rim = mix(rgb(0xffa080), signalColor(s), dot(h.n, norm(signalLamp(s) - p)) > 0 ? .7f : 0);
    V base{1, 1, 1};
    float shine = .12f, edge = .45f;
    switch (h.m) {
    case CHEST:
    case PAINT: base = rgb(0xffb414); shine = .4f; break;
    case DARK: base = rgb(0x24242f); break;
    case METAL: base = rgb(0xaab0c8); shine = .5f; break;
    case VISOR: {
        V q = h.at;
        V c = q.z > HEAD_HALF.z - .02f && std::fabs(q.x) < .33f && std::fabs(q.y + .02f) < .21f ? face(s, q) : rgb(0x171b30);
        float streak = std::exp(-std::pow((q.x * .8f + q.y - .2f) * 14, 2.f)) * .12f;
        return c + V{.7f, .75f, 1} * (streak + fres * .25f);
    }
    case SCARF: base = mix(rgb(0x14a8a0), rgb(0x0c6e7c), std::sin(std::atan2(h.at.z, h.at.x) * 22) > .2f || std::fmod(h.at.y + 3, .08f) < .025f ? 1.f : 0.f); break;
    case SNOW: base = rgb(0xf2f4ff); edge = .2f; break;
    case BULB: return mix(signalColor(s), V{1, 1, 1}, .25f + .2f * std::sin(s.t * 6));
    case BIRD: base = rgb(0x4a4f86); break;
    case BELLY: base = rgb(0xf4a070); break;
    case BEAK: base = rgb(0xf0a830); break;
    case POLE: base = rgb(0x3a3d55); shine = .3f; break;
    case HOUSING: base = rgb(0x262940); shine = .2f; break;
    case LENS_R: return s.green < .5f ? mix(rgb(0xff2a1c), rgb(0xffd0a0), std::pow(clamp01(-dot(d, h.n)), 4.f)) : rgb(0x3a1218) + V{.2f, .2f, .25f} * spec;
    case LENS_Y: return rgb(0x3a2a10) + V{.2f, .2f, .25f} * spec;
    case LENS_G: return s.green > .5f ? mix(rgb(0x18e878), rgb(0xe0ffd8), std::pow(clamp01(-dot(d, h.n)), 4.f)) : rgb(0x0c2a22) + V{.2f, .2f, .25f} * spec;
    default: break;
    }
    V c = base * light * occ;
    if (h.m == PAINT || h.m == CHEST) c = c + base * V{.16f, .12f, .1f};
    if (h.m == CHEST) {
        // A seam and two rivets on the chest.
        V q = h.at;
        if (std::fabs(q.y - .2f) < .008f && q.z > .1f) c = c * .7f;
        for (float side : {-1.f, 1.f})
            if (std::hypot(q.x - side * .1f, q.y - .3f) < .032f && q.z > .15f) c = rgb(0x7a5a20) * light + V{.15f, .1f, .05f};
    }
    return c + rim * (fres * edge) + V{1, .9f, .85f} * (spec * shine);
}

static V trace(const Scene& sc, V o, V d, float& depth) {
    V color = street(sc, o, d, depth);
    Hit hit;
    hit.t = depth;
    solids(sc, o, d, hit);
    if (hit.t < depth) depth = hit.t, color = surface(sc, hit, o + d * hit.t, d);
    return color;
}

// ---- Camera and what is drawn over the trace ------------------------------------------------------------------

struct Key { float t; V eye, at; };
static const Key KEYS[] = {
    {0.0f, {-.4f, 1.42f, 3.75f}, {-.9f, 1.13f, .45f}},
    {2.0f, {-.25f, 1.45f, 3.95f}, {.05f, 1.28f, 0}},
    {3.5f, {-.3f, 1.55f, 4.4f}, {.22f, 1.55f, 0}},
    // the empty street
    {3.55f, {-.45f, 2.0f, 6.2f}, {.0f, 1.35f, -.5f}},
    {5.9f, {-.15f, 1.85f, 5.5f}, {.05f, 1.35f, -.4f}},
    // the bird
    {5.95f, {-.55f, 1.75f, 3.9f}, {-.1f, 1.52f, 0}},
    {8.7f, {-.2f, 1.7f, 3.6f}, {-.1f, 1.55f, 0}},
    {10.35f, {-.25f, 1.6f, 4.8f}, {-.15f, 1.38f, .2f}},
    // nobody is looking: it creeps to the kerb
    {10.4f, {-2.15f, 1.25f, 3.6f}, {.2f, 1.45f, .1f}},
    {12.2f, {-1.75f, 1.25f, 3.5f}, {.25f, 1.55f, .1f}},
    // the wait, close
    {12.25f, {.0f, 1.42f, 3.15f}, {.05f, 1.30f, 0}},
    {13.55f, {.02f, 1.42f, 2.85f}, {.04f, 1.30f, 0}},
    // green
    {13.6f, {-.4f, 1.5f, 4.6f}, {.22f, 1.55f, 0}},
    {14.5f, {-.35f, 1.55f, 5.0f}, {.15f, 1.45f, .3f}},
    {15.6f, {-.95f, 1.4f, 5.6f}, {.0f, 1.2f, 1.6f}},
    {17.0f, {.65f, 1.55f, 6.65f}, {-.02f, .95f, 2.55f}},
    {20.0f, {.95f, 1.52f, 6.85f}, {.18f, .95f, 2.95f}},
};

static void dab(std::vector<V>& col, const std::vector<float>& depth, int W, int H, float x, float y, float z, float radius, V color, float alpha, float soft) {
    for (int py = std::max(0, int(y - radius - 1)); py <= std::min(H - 1, int(y + radius + 1)); ++py)
        for (int px = std::max(0, int(x - radius - 1)); px <= std::min(W - 1, int(x + radius + 1)); ++px) {
            size_t i = size_t(py) * W + px;
            float a = alpha * clamp01((radius + .5f - std::hypot(px + .5f - x, py + .5f - y)) / (1 + soft * radius));
            if (a > 0 && z < depth[i]) col[i] = mix(col[i], color, a);
        }
}

static void frame(int number, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = number / 30.f;
    Scene sc;
    sc.s = state(t);
    sc.r = rig(sc.s);
    const State& s = sc.s;
    for (float u = -.7f; u < t; u += .1f) {
        for (int side = 0; side < 2; ++side) {
            V a = path(std::max(u, -.7f)), b = path(std::min(t, u + .1f));
            float heading = key(u, {{0, .95f}, {1.0f, .8f}, {2.1f, .08f}});
            V across{std::cos(heading), 0, -std::sin(heading)};
            V at = a + across * (side ? .40f : -.40f);
            if (sc.tracks[side].empty()) sc.tracks[side].push_back(at);
            V next = b + across * (side ? .40f : -.40f);
            if (len(next - sc.tracks[side].back()) > .05f) sc.tracks[side].push_back(next);
        }
    }

    int k = 0, last = int(sizeof KEYS / sizeof *KEYS) - 1;
    while (k < last - 1 && t >= KEYS[k + 1].t) ++k;
    float u = clamp01((t - KEYS[k].t) / (KEYS[k + 1].t - KEYS[k].t));
    u = mixf(u, u * u * (3 - 2 * u), .6f);
    V eye = mix(KEYS[k].eye, KEYS[k + 1].eye, u), target = mix(KEYS[k].at, KEYS[k + 1].at, u);
    V f = norm(target - eye), r = norm(cross(f, V{0, 1, 0})), up = cross(r, f);
    float th = std::tan(25.f * 3.14159265f / 180);

    std::vector<V> col(size_t(W) * H);
    std::vector<float> depth(col.size());
    auto shoot = [&](float px, float py, float& z) {
        float sy = (1 - 2 * py / H) * th, sx = (2 * px / W - 1) * th * W / H;
        return trace(sc, eye, norm(f + r * sx + up * sy), z);
    };
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) col[size_t(y) * W + x] = shoot(x + .5f, y + .5f, depth[size_t(y) * W + x]);
    // Three more rays where a pixel differs from its neighbor.
    std::vector<V> fine = col;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 1; y < H - 1; ++y)
        for (int x = 1; x < W - 1; ++x) {
            size_t i = size_t(y) * W + x;
            float worst = 0;
            for (size_t j : {i - 1, i + 1, i - W, i + W}) {
                V d = col[i] - col[j];
                worst = std::max({worst, std::fabs(d.x), std::fabs(d.y), std::fabs(d.z)});
            }
            if (worst < .09f) continue;
            float z;
            V sum = col[i] + shoot(x + .15f, y + .35f, z) + shoot(x + .65f, y + .15f, z) + shoot(x + .85f, y + .85f, z);
            fine[i] = sum * .25f;
        }
    col.swap(fine);

    auto project = [&](V p, float& x, float& y, float& z) {
        V q = p - eye;
        float w = dot(q, f);
        x = (dot(q, r) / (w * th * W / H) + 1) * W / 2;
        y = (1 - dot(q, up) / (w * th)) * H / 2;
        z = len(q);
        return w > .25f;
    };
    float unit = W / 1080.f, x, y, z;
    // Halos round the lit lamps.
    auto halo = [&](V p, float radius, V color, float strength) {
        if (!project(p, x, y, z)) return;
        float reach = radius * H / (2 * th * z);
        for (int py = std::max(0, int(y - reach)); py < std::min(H, int(y + reach)); ++py)
            for (int px = std::max(0, int(x - reach)); px < std::min(W, int(x + reach)); ++px) {
                float q = 1 - std::hypot(px - x, py - y) / reach;
                if (q > 0) col[size_t(py) * W + px] = col[size_t(py) * W + px] + color * (strength * q * q * q);
            }
    };
    halo(signalLamp(s), .62f + .25f * s.green, signalColor(s), .55f + .3f * s.green * std::exp(-std::max(0.f, t - GREEN) * 1.5f));
    halo({-2.29f, 2.82f, -2.06f}, .55f, rgb(0xffc060), .4f);
    // Snow in the air: flakes all through the street, a few large and soft near the lens.
    for (int i = 0; i < 1500; ++i) {
        float fall = std::fmod(hash(i, 13) + t * (.07f + .05f * hash(i, 14)), 1.f);
        V p{-7 + 14 * hash(i, 11) + .25f * std::sin(t * 1.3f + i), 5.2f * (1 - fall), -6 + 11.5f * hash(i, 12)};
        if (!project(p, x, y, z) || z < .9f) continue;
        float radius = std::min(16.f, (.011f + .009f * hash(i, 15)) * H / (2 * th * z)) ;
        float near = smooth(2.6f, 1.2f, z);
        dab(col, depth, W, H, x, y, z, radius, {.97f, .97f, 1.f}, .85f - .45f * near, near);
    }
    // Snow thrown up where it brakes, and the cap it shakes off at green.
    auto burst = [&](float since, V from, float spread, float rise, int seed) {
        float age = t - since;
        if (age < 0 || age > .9f) return;
        for (int i = 0; i < 90; ++i) {
            float a = hash(i, seed) * 6.283f, v = spread * (.3f + .7f * hash(i, seed + 1));
            V p = from + V{std::cos(a) * v * age, (rise * hash(i, seed + 2)) * age - 2.6f * age * age, std::sin(a) * v * age};
            if (p.y > 0 && project(p, x, y, z)) dab(col, depth, W, H, x, y, z + -.2f, (.012f + .02f * hash(i, seed + 3)) * H / (2 * th * z), {.98f, .98f, 1.f}, .9f * (1 - age / .9f), .3f);
        }
    };
    burst(1.55f, path(1.6f) + V{.1f, .08f, .25f}, .9f, 1.3f, 61);
    burst(14.02f, sc.r.head.o + V{0, .42f, 0}, 1.1f, 1.8f, 71);
    burst(12.55f, path(12.6f) + V{0, .06f, .3f}, .5f, .7f, 81);
    // A puff of breath-like steam from its sigh.
    if (t > 12.75f && t < 13.55f)
        for (int i = 0; i < 14; ++i) {
            float age = t - 12.75f - .012f * i;
            V p = sc.r.head.o + sc.r.head.world({.2f + .35f * age + .04f * hash(i, 5), -.3f + .18f * age + .05f * hash(i, 6), .42f});
            if (age > 0 && project(p, x, y, z)) dab(col, depth, W, H, x, y, z - .1f, (.025f + .06f * age) * H / (2 * th * z), {.9f, .9f, 1.f}, .28f * (1 - age / .8f), 1.f);
        }

    out.assign(size_t(W) * H * 3, 0);
    float flash = t >= GREEN ? .10f * std::exp(-(t - GREEN) * 5) : 0;
#pragma omp parallel for
    for (int py = 0; py < H; ++py)
        for (int px = 0; px < W; ++px) {
            size_t i = size_t(py) * W + px;
            float ux = float(px) / W - .5f, uy = float(py) / H - .5f, fall = 1 - .38f * (ux * ux + uy * uy);
            float grain = (hash(px, py, number) - .5f) * .012f;
            V c = mix(col[i] * fall, signalColor(s), flash);
            auto tone = [&](float v) { return clamp01((v < .8f ? v : .8f + .2f * (1 - std::exp(-(v - .8f) * 3))) + grain); };
            uint8_t* o = &out[i * 3];
            o[0] = uint8_t(tone(c.x) * 255 + .5f);
            o[1] = uint8_t(tone(c.y) * 255 + .5f);
            o[2] = uint8_t(tone(c.z) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: robot FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
