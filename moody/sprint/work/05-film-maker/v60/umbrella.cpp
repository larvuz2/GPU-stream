// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V60, "The robot and the umbrella": the robot of V55 rolls along in the rain under a small umbrella, finds its bird
// soaked on a wire, and holds the umbrella up to it on an arm that runs out like a telescope. The bird dries, the
// robot gets wet, and the bird brings it a leaf for a hat. Staged in the manner of C++ 3D Styles (petergpt and
// contributors, MIT): every surface and movement is this file.
//
// A frame is ray traced: the street is a ground plane, analytic boxes, and gabled roofs; the robot, the bird, the
// umbrella, and the leaf are distance solids marched inside bounding spheres. The wet ground mirrors all of them,
// wholly in puddles, where falling drops ring. Rain is drawn over the trace against its depth, and none is drawn in
// the column under the umbrella, so the dry place can be seen. Edge pixels are traced three more times. Everything
// is a function of the time alone.
//
// `umbrella FIRST COUNT WIDTH` writes raw RGB frames of WIDTH x WIDTH*16/9 at 30 fps.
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

static const V PERCH{.82f, 2.55f, -.25f};     // the bird on its wire
static const V LEAF_AT{-.66f, .025f, .72f};   // the leaf in the near puddle
static const float CANOPY_R = .74f, CANOPY_CUT = .44f, RIM = .595f;  // the umbrella: sphere, rim height in it, rim radius

struct State {
    float t;
    V pos;
    float heading, dip, lean;
    float headYaw, headPitch, headRoll, hop;
    float gazeX, gazeY, open, happy, wink;
    float antenna, roll;
    float wet, up;       // how soaked the robot is, how far the arm has run out
    float soak, fluff;   // the bird: drenched, then dry and puffed
};

static V path(float t) {
    return {key(t, {{-1.2f, -1.25f}, {2.6f, 0}, {20, 0}}), 0, key(t, {{-1.2f, .25f}, {2.6f, 0}, {20, 0}})};
}

static State state(float t) {
    State s{};
    s.t = t;
    s.pos = path(t);
    s.heading = key(t, {{0, .75f}, {1.6f, .55f}, {2.9f, .1f}, {20, .1f}});
    s.dip = key(t, {{0, 0}, {2.3f, 0}, {2.7f, .12f}, {3.1f, -.05f}, {3.4f, 0}, {8.3f, 0}, {8.6f, .09f}, {9.2f, -.1f}, {10.4f, -.07f}, {11.2f, 0},
                    {15.1f, 0}, {15.35f, .1f}, {15.7f, -.04f}, {16.0f, 0}});
    s.lean = key(t, {{0, 0}, {8.6f, 0}, {9.6f, -.06f}, {20, -.05f}});
    // It looks ahead, up at the bird, then: umbrella, bird, umbrella, bird.
    s.headYaw = key(t, {{0, -.25f}, {2.6f, -.1f}, {3.3f, .42f}, {5.0f, .42f}, {5.45f, -.05f}, {6.0f, -.05f}, {6.4f, .48f}, {7.0f, .48f},
                        {7.4f, -.08f}, {7.8f, -.08f}, {8.15f, .42f}, {12.6f, .3f}, {13.3f, .2f}, {14.0f, -.65f}, {14.6f, -.45f}, {15.1f, 0}, {16.0f, 0}, {16.7f, .38f}, {17.5f, .38f}, {17.9f, 0}});
    s.headPitch = key(t, {{0, .03f}, {2.8f, 0}, {3.4f, -.3f}, {5.0f, -.3f}, {5.45f, -.36f}, {6.0f, -.36f}, {6.4f, -.3f}, {7.0f, -.3f}, {7.4f, -.36f}, {7.8f, -.36f},
                          {8.15f, -.3f}, {13.2f, -.28f}, {13.9f, .26f}, {14.5f, .1f}, {15.0f, -.22f}, {15.35f, .1f}, {15.8f, 0}, {16.7f, -.24f}, {17.6f, -.22f}, {17.9f, 0}});
    s.headRoll = key(t, {{0, 0}, {3.6f, 0}, {4.1f, .15f}, {5.0f, 0}, {8.0f, 0}, {8.4f, -.1f}, {9.0f, 0}, {12.0f, 0}, {12.5f, .13f}, {13.2f, 0}, {17.8f, 0}, {18.2f, .16f}, {20, .14f}});
    s.hop = 0;
    s.gazeX = key(t, {{0, -.5f}, {2.7f, 0}, {3.2f, .9f}, {5.0f, .9f}, {5.35f, -.2f}, {6.0f, -.2f}, {6.35f, 1}, {7.0f, 1}, {7.35f, -.2f}, {7.8f, -.2f}, {8.1f, .9f},
                      {12.8f, .6f}, {13.4f, .4f}, {13.9f, -1}, {14.6f, -.7f}, {15.0f, 0}, {16.5f, 0}, {16.9f, .9f}, {17.5f, .9f}, {17.9f, 0}});
    s.gazeY = key(t, {{0, 0}, {3.0f, 0}, {3.4f, .8f}, {5.0f, .8f}, {5.35f, 1.1f}, {6.0f, 1.1f}, {6.35f, .8f}, {7.0f, .8f}, {7.35f, 1.1f}, {7.8f, 1.1f}, {8.1f, .8f},
                      {13.3f, .8f}, {13.9f, -.8f}, {14.6f, 0}, {15.0f, 1.1f}, {15.4f, 1.1f}, {15.8f, .2f}, {16.8f, .8f}, {17.5f, .8f}, {17.9f, 0}});
    s.open = key(t, {{0, 1}, {3.0f, 1}, {3.3f, 1.25f}, {4.4f, 1}, {8.0f, 1}, {8.4f, .75f}, {9.0f, 1}, {14.9f, 1}, {15.2f, 1.3f}, {15.7f, 1}});
    for (float at : {1.1f, 4.3f, 7.25f, 10.05f, 10.6f, 14.2f}) s.open *= 1 - clamp01(1 - std::fabs(t - at) / .09f);
    s.happy = std::max(smooth(11.1f, 11.35f, t) * (1 - smooth(13.3f, 13.5f, t)), smooth(15.55f, 15.75f, t) * (1 - smooth(16.5f, 16.65f, t)) + smooth(17.6f, 17.8f, t));
    s.wink = 0;
    s.antenna = .1f * std::sin(t * 5.1f) + .5f * s.dip + .55f * smooth(9.8f, 12.0f, t)
        + (t > 2.6f ? .4f * std::sin((t - 2.6f) * 17) * std::exp(-(t - 2.6f) * 3) : 0);
    float driven = 0;
    V at = path(0);
    for (int i = 1; i <= int(t * 30); ++i) {
        V next = path(i / 30.f);
        driven += std::hypot(next.x - at.x, next.z - at.z);
        at = next;
    }
    s.roll = driven / .23f;
    s.up = key(t, {{0, 0}, {8.45f, 0}, {8.75f, -.06f}, {9.5f, .5f}, {9.75f, .46f}, {10.6f, 1.04f}, {10.9f, 1}, {20, 1}});
    s.wet = smooth(9.6f, 11.6f, t);
    s.soak = 1 - smooth(11.1f, 11.5f, t);
    s.fluff = smooth(11.15f, 11.65f, t) + (t > 11.65f ? .12f * std::sin((t - 11.65f) * 15) * std::exp(-(t - 11.65f) * 4) : 0);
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

enum Mat { NONE, CHEST, PAINT, DARK, METAL, VISOR, SCARF, BULB, BIRD, BELLY, BEAK, CANOPY, LEAF, WHITE };

struct Near { float d = 1e9f; Mat m = NONE; V at{}; };
static void put(Near& n, float d, Mat m, V at = {}) { if (d < n.d) n = {d, m, at}; }

struct Rig {
    Frame3 body, head, bird, leaf;
    V canopy, grip, shoulder;   // the middle of the umbrella's rim, the hand on its stick, where that arm starts
    float flap;
};

static const V HEAD_HALF{.45f, .33f, .34f};

static V arc(V a, V b, float u, float lift) {
    V p = mix(a, b, smooth(0, 1, u));
    p.y += lift * std::sin(clamp01(u) * 3.14159f);
    return p;
}

static Rig rig(const State& s) {
    Rig r;
    float t = s.t;
    V feet = s.pos + V{0, s.hop, 0};
    r.body = turned(feet + V{0, .23f, 0}, s.heading, s.dip, s.lean);
    float bob = .012f * std::sin(t * 3.4f);
    r.head = turned(r.body.o + r.body.world({0, .93f + bob, .02f}), s.heading + s.headYaw, s.headPitch + s.dip * .5f, s.headRoll + s.lean);
    float sway = .012f * std::sin(t * 2.7f);
    r.shoulder = r.body.o + r.body.world({.28f, .44f, 0});
    r.canopy = mix(s.pos + V{.05f + sway, 1.78f, 0}, V{PERCH.x + .1f + sway, PERCH.y + .5f, PERCH.z}, s.up);
    r.grip = mix(s.pos + V{.54f, .74f, .2f}, V{PERCH.x + .15f, PERCH.y - .24f, PERCH.z + .2f}, s.up);
    // The bird: on the wire, down to the leaf, onto the robot's head with it, and back.
    V onHead = r.head.o + r.head.world({-.14f, HEAD_HALF.y + .25f, .02f});
    V pick = LEAF_AT + V{.06f, .19f, -.04f};
    V at = PERCH;
    float yaw = -.25f;
    r.flap = 0;
    if (t < 13.0f) {
        float sneeze = t > 4.55f && t < 4.8f ? std::sin((t - 4.55f) / .25f * 3.14159f) : 0;
        float shiver = s.soak * .006f * std::sin(t * 41);
        at = PERCH + V{shiver, .07f * sneeze, 0};
        yaw = -.25f - .25f * smooth(5.9f, 6.3f, t) + .25f * smooth(12.2f, 12.5f, t);
        if (t > 11.1f && t < 11.65f) yaw += .45f * std::sin((t - 11.1f) * 34), r.flap = std::sin(t * 44);
    } else if (t < 13.9f) {
        at = arc(PERCH, pick, (t - 13.0f) / .9f, .15f);
        r.flap = std::sin(t * 36); yaw = -.9f;
    } else if (t < 14.2f) {
        at = pick; yaw = -.5f;
    } else if (t < 15.15f) {
        at = arc(pick, onHead, (t - 14.2f) / .95f, .5f);
        r.flap = std::sin(t * 36); yaw = .8f;
    } else if (t < 15.95f) {
        at = onHead; yaw = .1f - .4f * smooth(15.5f, 15.7f, t);
    } else if (t < 16.8f) {
        at = arc(onHead, PERCH, (t - 15.95f) / .85f, .35f);
        r.flap = std::sin(t * 36); yaw = .7f;
    } else {
        float hop = t > 17.3f && t < 17.55f ? std::sin((t - 17.3f) / .25f * 3.14159f) : 0;
        at = PERCH + V{0, .07f * hop, 0};
        yaw = -.45f;
    }
    r.bird = turned(at, yaw, 0, 0);
    // The leaf: afloat, then in the bird's feet, then the robot's hat.
    V float_ = LEAF_AT + V{.012f * std::sin(t * 1.9f), .006f * std::sin(t * 3.1f), .01f * std::cos(t * 1.5f)};
    if (t < 14.15f) r.leaf = turned(float_, .7f + .12f * std::sin(t * .9f), 0, 0);
    else if (t < 15.15f) {
        float u = smooth(14.15f, 14.35f, t);
        r.leaf = turned(mix(float_, at + V{0, -.25f, .03f}, u), .7f - .5f * (t - 14.15f), .12f * std::sin(t * 9), .1f);
    } else {
        float u = smooth(15.15f, 15.35f, t);
        V hat = r.head.o + r.head.world({.08f, HEAD_HALF.y + .045f, .1f});
        V held = onHead + V{0, -.25f, .03f};
        r.leaf = turned(mix(held, hat, u), mixf(.2f, s.heading + s.headYaw + .35f, u), mixf(0, .2f + s.headPitch, u), mixf(.1f, -.14f + s.headRoll, u));
    }
    return r;
}

static Near robot(const State& s, const Rig& r, V p) {
    Near n;
    V b = r.body.local(p);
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
    {
        V q = b - V{0, .60f, 0};
        float ring = std::hypot(std::hypot(q.x, q.z) - .17f, q.y) - .075f;
        put(n, ring, SCARF, q);
        float wave = .02f * std::sin(s.t * 4.5f) * (1 - s.wet);
        put(n, rod(b, {.12f, .58f, .17f}, {.2f, .3f - .05f * s.wet, .29f + wave}, .052f), SCARF, q);
    }
    // The free arm hangs; it lifts to the leaf hat at the end.
    float cheer = smooth(17.7f, 18.1f, s.t);
    V hand{-.47f - .08f * cheer, .16f + .6f * cheer, .08f};
    put(n, rod(b, {-.28f, .42f, 0}, hand, .042f), METAL);
    put(n, ball(b - hand, {.08f, .08f, .08f}), PAINT);
    V h = r.head.local(p);
    put(n, roundBox(h, HEAD_HALF, .2f), PAINT, h);
    put(n, roundBox(h - V{0, -.02f, HEAD_HALF.z - .03f}, {.34f, .215f, .055f}, .05f), VISOR, h);
    for (float side : {-1.f, 1.f}) put(n, roundBox(h - V{side * (HEAD_HALF.x + .02f), 0, 0}, {.05f, .12f, .12f}, .045f), METAL);
    V tip{-.2f - .14f * std::sin(s.antenna), HEAD_HALF.y + .2f - .07f * s.wet, -.1f};
    put(n, rod(h, {-.2f, HEAD_HALF.y - .03f, -.1f}, tip, .016f), METAL);
    put(n, ball(h - tip, {.055f, .055f, .055f}), BULB);
    return n;
}

// The arm that holds the umbrella: three tubes, each thinner than the one it runs out of, with a collar at each mouth.
static Near umbrella(const State&, const Rig& r, V p) {
    Near n;
    V a = r.shoulder, b = r.grip;
    for (int i = 0; i < 3; ++i) {
        V from = mix(a, b, i / 3.f), to = mix(a, b, (i + 1) / 3.f);
        float thick = .058f - .012f * i;
        put(n, rod(p, from, to, thick), METAL);
        put(n, rod(p, mix(from, to, .9f), to, thick + .018f), PAINT);
    }
    put(n, ball(p - b, {.09f, .09f, .09f}), PAINT);
    V top = r.canopy + V{0, CANOPY_R - CANOPY_CUT, 0};
    V foot = b + norm(b - top) * .13f;
    put(n, rod(p, foot, top + V{0, .07f, 0}, .018f), DARK);
    put(n, rod(p, foot, foot + V{-.09f, -.04f, 0}, .026f), DARK);
    V c = p - r.canopy;
    float shell = std::fabs(len(c + V{0, CANOPY_CUT, 0}) - CANOPY_R) - .012f;
    float around = std::atan2(c.z, c.x);
    float edge = .055f * std::fabs(std::sin(around * 4)) - c.y;   // eight scallops
    put(n, std::max(shell, edge * .7f), CANOPY, c);
    for (int i = 0; i < 8; ++i) {
        float a8 = i * .785398f;
        put(n, ball(c - V{std::cos(a8) * RIM, 0, std::sin(a8) * RIM}, {.022f, .022f, .022f}), DARK);
    }
    return n;
}

static Near bird(const State& s, const Rig& r, V p) {
    Near n;
    const float size = 1.85f;
    V b = r.bird.local(p) * (1 / size);
    float thin = 1 - .14f * s.soak + .17f * s.fluff, droop = .03f * s.soak;
    put(n, ball(b, {.105f * thin, .10f * thin, .12f}), BIRD, b);
    put(n, ball(b - V{0, -.028f, .045f}, {.082f * thin, .07f * thin, .095f}), BELLY, b);
    V head{0, .092f - droop, .07f};
    put(n, ball(b - head, {.072f, .068f, .068f}), BIRD, b);
    put(n, rod(b, head + V{0, -.005f, .06f}, head + V{0, -.015f - droop, .125f}, .017f), BEAK);
    float lid = 1 - .55f * s.soak;
    for (float side : {-1.f, 1.f}) {
        V eye = b - head - V{side * .036f, .018f, .05f};
        put(n, ball(eye, {.028f, .028f * lid, .022f}), WHITE);
        put(n, ball(eye - V{side * .002f, -.002f, .019f}, {.015f, .016f * lid, .01f}), DARK);
    }
    put(n, rod(b, {0, .01f, -.09f}, {0, .05f - .11f * s.soak, -.2f}, .025f), BIRD);
    // Wet feathers stand out in points; dry ones make a crest.
    for (int i = 0; i < 3; ++i) {
        V root = head + V{(i - 1) * .025f, .058f, -.01f};
        put(n, rod(b, root, root + V{(i - 1) * .03f, .022f + .03f * s.fluff + (i == 1 ? .012f : 0), -.015f}, .008f), BIRD);
    }
    for (float side : {-1.f, 1.f}) {
        V tip = r.flap != 0 ? V{side * .24f, .03f + .13f * r.flap, -.03f} : V{side * .11f * thin, -.03f - .04f * s.soak, -.1f};
        put(n, rod(b, {side * .075f * thin, .02f, 0}, tip, .03f), BIRD);
        put(n, rod(b, {side * .035f, -.08f, .02f}, {side * .04f, -.14f, .04f}, .008f), BEAK);
    }
    n.d *= size;
    return n;
}

static Near leaf(const State&, const Rig& r, V p) {
    Near n;
    V q = r.leaf.local(p);
    float along = q.x / .25f;
    float wide = .16f * std::max(0.f, 1 - along * along) * (1 - .25f * along);
    float cup = q.y - .03f * (q.z * q.z) / .025f + .045f * along * along;
    float d = std::max({std::fabs(cup) - .009f, (std::fabs(q.z) - wide) * .7f, std::fabs(q.x) - .25f});
    put(n, d * .8f, LEAF, q);
    put(n, rod(q, {-.24f, -.045f, 0}, {-.33f, -.02f, 0}, .012f), LEAF, q);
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
};

static void solids(const Scene& sc, V o, V d, Hit& hit) {
    march([&](V p) { return robot(sc.s, sc.r, p); }, sc.r.body.o + V{0, .6f, 0}, 1.2f, o, d, hit);
    V arm = mix(sc.r.shoulder, sc.r.canopy, .5f);
    march([&](V p) { return umbrella(sc.s, sc.r, p); }, arm, .5f * len(sc.r.canopy - sc.r.shoulder) + .7f, o, d, hit);
    march([&](V p) { return bird(sc.s, sc.r, p); }, sc.r.bird.o, .56f, o, d, hit);
    march([&](V p) { return leaf(sc.s, sc.r, p); }, sc.r.leaf.o, .36f, o, d, hit);
}

// ---- The street -----------------------------------------------------------------------------------------------

struct Block { V lo, hi; int color; int kind; };  // kind 0 house, 1 gabled roof, 2 plain
static std::vector<Block> street() {
    std::vector<Block> b;
    auto box = [&](float x0, float x1, float y0, float y1, float z0, float z1, int color, int kind) {
        b.push_back({{x0, y0, z0}, {x1, y1, z1}, color, kind});
    };
    const int walls[6] = {0x9a6a66, 0x5d7488, 0xa89072, 0x6f6884, 0x5f8079, 0xa5766c};
    float x = -9.4f;
    for (int i = 0; i < 12; ++i) {
        float wide = 1.25f + .7f * hash(i, 3), tall = 1.55f + 1.0f * hash(i, 5);
        float z = -4.6f - .5f * hash(i, 8);
        box(x, x + wide, 0, tall, z - 1.5f, z, walls[i % 6], 0);
        box(x - .07f, x + wide + .07f, tall, tall + .45f + .35f * hash(i, 6), z - 1.6f, z + .12f, i % 2 ? 0x4a4c5e : 0x6b4a4a, 1);
        if (hash(i, 9) > .35f) {
            float c = x + wide * (.2f + .6f * hash(i, 10));
            box(c - .11f, c + .11f, tall, tall + .72f, z - .8f, z - .55f, 0x705058, 2);
        }
        x += wide + .1f;
        if (x > 9) break;
    }
    // The posts of the wire.
    box(-2.62f, -2.52f, 0, 2.75f, -.35f, -.15f, 0x4a4650, 2);
    box(2.3f, 2.4f, 0, 2.75f, -.35f, -.15f, 0x4a4650, 2);
    return b;
}
static const std::vector<Block> STREET = street();

static V skyColor(V d, float t) {
    float h = std::max(d.y, 0.f);
    V c = mix(rgb(0xdfe3e6), rgb(0xc4ccd6), smooth(.02f, .25f, h));
    c = mix(c, rgb(0x8d99ab), smooth(.25f, .75f, h));
    float cloud = noise(d.x * 3.5f + t * .05f + 4, d.y * 9) * .65f + noise(d.x * 9 + t * .08f, d.y * 21) * .35f;
    c = c * (.9f + .2f * cloud);
    float glow = std::max(0.f, dot(d, norm({-.3f, .35f, -1})));
    return c + V{1.f, .97f, .9f} * (std::pow(glow, 18.f) * .22f);
}

// A bright overcast from above with a soft key from the front.
static V lightAt(V n) {
    V key_ = norm({-.35f, .65f, .65f});
    return V{.56f, .60f, .68f} * (.8f + .3f * n.y) + V{.52f, .50f, .47f} * std::max(0.f, dot(n, key_));
}

static V fog(V c, V d, float t, float clock) {
    float f = 1 - std::exp(-std::max(0.f, t - 5.0f) * .075f);
    return mix(c, skyColor(norm({d.x, .05f, d.z}), clock), f * .85f);
}

// The first block or roof along a ray, shaded; the sky where there is none. `t` comes back as its distance.
static V scenery(const Scene& sc, V o, V d, float& t) {
    t = 1e9f;
    const Block* block = nullptr;
    V normal{0, 0, 1};
    for (const Block& b : STREET) {
        float t0 = -1e9f, t1 = 1e9f;
        V n0{0, 0, 1};
        auto plane = [&](V n, float off) {
            float speed = dot(n, d), gap = off - dot(n, o);
            if (std::fabs(speed) < 1e-6f) { if (gap < 0) t1 = -1e9f; return; }
            float at = gap / speed;
            if (speed < 0) { if (at > t0) t0 = at, n0 = n; }
            else t1 = std::min(t1, at);
        };
        plane({-1, 0, 0}, -b.lo.x); plane({1, 0, 0}, b.hi.x);
        plane({0, -1, 0}, -b.lo.y); plane({0, 0, -1}, -b.lo.z); plane({0, 0, 1}, b.hi.z);
        if (b.kind == 1) {
            // Two slopes that meet at a ridge running away from the street.
            float mid = (b.lo.x + b.hi.x) / 2, run = (b.hi.x - b.lo.x) / 2, rise = b.hi.y - b.lo.y;
            for (float side : {-1.f, 1.f}) {
                V n = norm({side * rise, run, 0});
                plane(n, n.x * mid + n.y * b.hi.y);
            }
        } else plane({0, 1, 0}, b.hi.y);
        if (t1 > std::max(t0, 0.f) && t0 > 0 && t0 < t) t = t0, block = &b, normal = n0;
    }
    if (!block) return skyColor(d, sc.s.t);
    V p = o + d * t, n = normal;
    V color = rgb(block->color) * lightAt(n);
    if (block->kind == 1) {
        float tile = std::fmod(p.y * 9 + 100, 1.f);
        color = color * (.85f + .15f * tile);
    }
    if (block->kind == 0 && n.z > .5f) {
        float wide = block->hi.x - block->lo.x;
        int across = std::max(1, int(wide / .55f));
        float u = (p.x - block->lo.x) / wide * across, v = (p.y - .62f) / .68f;
        float fu = u - std::floor(u), fv = v - std::floor(v);
        float door = block->lo.x + wide * .5f / across;
        if (std::fabs(p.x - door) < .15f && p.y < .55f) {
            color = rgb(0x3d3446) * lightAt(n);
            if (std::hypot(p.x - door - .08f, p.y - .28f) < .025f) color = rgb(0xd8b060);
        } else if (v > 0 && p.y < block->hi.y - .12f) {
            if (fu > .22f && fu < .78f && fv > .2f && fv < .84f) {
                bool lit = hash(int(u) + int(block->lo.x * 10), int(v), 4) > .7f;
                color = lit ? mix(rgb(0xffc468), rgb(0xffe7b0), fv) : mix(rgb(0x39435c), rgb(0x8c9ab4), fv * .7f);
                if (std::fabs(fu - .5f) < .025f || std::fabs(fv - .55f) < .03f) color = rgb(0xd6d4d0) * .8f;
            } else if (fu > .17f && fu < .83f && fv > .12f && fv <= .2f) color = rgb(0xd9d8d6) * .85f;
        }
        color = color * (.75f + .25f * smooth(0, .5f, p.y));
    }
    return fog(color, d, t, sc.s.t);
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
    V light = lightAt(h.n);
    V refl = d - h.n * (2 * dot(d, h.n));
    float spec = std::pow(std::max(0.f, dot(refl, norm({-.35f, .65f, .65f}))), 30.f);
    float occ = .7f + .3f * smooth(0, .5f, p.y);
    V base{1, 1, 1};
    float shine = .12f, edge = .3f;
    bool robotic = false;
    switch (h.m) {
    case CHEST:
    case PAINT: base = rgb(0xffb414); shine = .4f; robotic = true; break;
    case DARK: base = rgb(0x272733); shine = .3f; break;
    case METAL: base = rgb(0xaab0c8); shine = .5f; robotic = true; break;
    case VISOR: {
        V q = h.at;
        V c = q.z > HEAD_HALF.z - .02f && std::fabs(q.x) < .33f && std::fabs(q.y + .02f) < .21f ? face(s, q) : rgb(0x171b30);
        float streak = std::exp(-std::pow((q.x * .8f + q.y - .2f) * 14, 2.f)) * .12f;
        return c + V{.7f, .75f, 1} * (streak + fres * .25f);
    }
    case SCARF: base = mix(rgb(0x14a8a0), rgb(0x0c6e7c), std::sin(std::atan2(h.at.z, h.at.x) * 22) > .2f || std::fmod(h.at.y + 3, .08f) < .025f ? 1.f : 0.f) * (1 - .25f * s.wet); break;
    case BULB: return mix(rgb(0xff5a40), V{1, 1, 1}, .2f + .15f * std::sin(s.t * 6));
    case BIRD: base = mix(rgb(0x3f6ad6), rgb(0x3a4274), s.soak); shine = .15f + .5f * s.soak; break;
    case BELLY: base = mix(rgb(0xffa45c), rgb(0x9a6458), s.soak); break;
    case BEAK: base = rgb(0xf0a830); break;
    case WHITE: return rgb(0xf4f6ff) * (.8f + .2f * clamp01(h.n.y + .6f));
    case CANOPY: {
        float around = std::atan2(h.at.z, h.at.x);
        bool under = dot(h.n, h.at + V{0, CANOPY_CUT, 0}) < 0;
        bool wedge = std::sin(around * 4) > 0;
        base = wedge ? rgb(0xe8323c) : rgb(0xc81f35);
        float rib = std::fabs(std::sin(around * 4));
        if (rib < .06f) base = base * .55f;
        if (under) return base * V{.78f, .74f, .76f} + V{.08f, .03f, .03f};
        shine = .5f; edge = .5f;
        break;
    }
    case LEAF: {
        V q = h.at;
        float vein = std::min(std::fabs(q.z), std::fabs(std::fmod(q.x - std::fabs(q.z) * .9f + 1.f, .085f) - .042f) + .006f);
        base = mix(rgb(0x4fae3a), rgb(0xc4e860), 1 - smooth(.004f, .012f, vein));
        shine = .5f;
        break;
    }
    default: break;
    }
    if (robotic) base = base * (1 - .2f * s.wet), shine += .5f * s.wet, edge += .3f * s.wet;
    V c = base * light * occ;
    if (h.m == PAINT || h.m == CHEST) c = c + base * V{.1f, .08f, .05f};
    if (h.m == CHEST) {
        V q = h.at;
        if (std::fabs(q.y - .2f) < .008f && q.z > .1f) c = c * .7f;
        for (float side : {-1.f, 1.f})
            if (std::hypot(q.x - side * .1f, q.y - .3f) < .032f && q.z > .15f) c = rgb(0x7a5a20) * light + V{.15f, .1f, .05f};
    }
    return c + V{.8f, .86f, .95f} * (fres * edge) + V{1, .97f, .93f} * (spec * shine);
}

// Where the rings of landing drops tilt the water at (x, z): the slope along x and along z.
static void rings(float x, float z, float t, float& sx, float& sz) {
    sx = sz = 0;
    const float cell = .3f;
    int cx = int(std::floor(x / cell)), cz = int(std::floor(z / cell));
    for (int i = -1; i <= 1; ++i)
        for (int j = -1; j <= 1; ++j) {
            int a = cx + i, b = cz + j;
            float beat = t * 1.5f + hash(a, b, 1);
            int drop = int(beat);
            float age = beat - drop;
            float ox = (a + hash(a, b, drop + 2)) * cell, oz = (b + hash(a, b, drop + 3)) * cell;
            float dist = std::hypot(x - ox, z - oz), off = dist - age * .24f;
            if (std::fabs(off) < .03f && dist > 1e-4f) {
                float k = std::sin(off * 210) * (1 - std::fabs(off) / .03f) * (1 - age) * .11f;
                sx += k * (x - ox) / dist;
                sz += k * (z - oz) / dist;
            }
        }
}

static V ground(const Scene& sc, V p, V d, float dist) {
    const State& s = sc.s;
    bool road = p.z > .5f && p.z < 4.4f;
    float grain = noise(p.x * 30, p.z * 30) * .6f + noise(p.x * 7, p.z * 7) * .4f;
    V base = road ? rgb(0x565b68) : rgb(0x8b8886);
    base = base * (.86f + .28f * grain);
    if (road) {
        if (std::fabs(p.x) < 1.8f && std::fmod(p.x + 10.13f, .52f) < .27f && p.z > .95f && p.z < 3.9f) base = mix(base, rgb(0xd8d8d2), .7f);
    } else {
        float fx = std::fabs(std::fmod(p.x + 20.f, .7f) - .35f), fz = std::fabs(std::fmod(p.z + 20.f, .55f) - .275f);
        if (fx > .34f || fz > .265f) base = base * .7f;
    }
    if (std::fabs(p.z - .5f) < .035f) base = base * 1.25f;
    V color = base * lightAt({0, 1, 0}) * .85f;
    float near_leaf = std::hypot((p.x - LEAF_AT.x) * .75f, p.z - LEAF_AT.z);
    float pool = noise(p.x * 1.15f + 3.7f, p.z * 1.6f + 1.2f) * .75f + noise(p.x * 3.4f, p.z * 3.4f) * .25f;
    float puddle = std::max(smooth(.53f, .6f, pool), 1 - smooth(.36f, .46f, near_leaf));
    color = color * (1 - .3f * puddle);
    float under = std::hypot(p.x - s.pos.x, (p.z - s.pos.z) * 1.35f);
    color = color * mix(V{.5f, .52f, .6f}, {1, 1, 1}, smooth(.1f, .8f, under));
    if (dist < 16) {
        float sx = 0, sz = 0;
        if (puddle > .01f) rings(p.x, p.z, s.t, sx, sz);
        float rough = (1 - puddle) * .09f;
        V n = norm({sx + (noise(p.x * 19, p.z * 19) - .5f) * rough, 1, sz + (noise(p.x * 19 + 7, p.z * 19) - .5f) * rough});
        V m = norm(d - n * (2 * dot(d, n)));
        m.y = std::max(m.y, .01f);
        float far;
        V seen = scenery(sc, p, m, far);
        Hit hit;
        hit.t = far;
        solids(sc, p, m, hit);
        if (hit.t < far) seen = surface(sc, hit, p + m * hit.t, m);
        float fres = std::pow(1 - clamp01(-dot(d, n)), 3.f);
        color = mix(color, seen, clamp01(mixf(.1f + .3f * fres, .5f + .45f * fres, puddle)));
        color = color + V{.5f, .53f, .58f} * std::min(.25f, std::fabs(sx) + std::fabs(sz)) * puddle;
    }
    return color;
}

// The wire, sagging between its posts, as straight pieces: the ray's distance to it, and how near it passes.
static float wire(V o, V d, float limit) {
    auto at = [](float x) { float u = (x - PERCH.x); return V{x, PERCH.y - .255f + .016f * u * u, PERCH.z}; };
    float best = 1e9f;
    for (float x = -2.55f; x < 2.34f; x += .35f) {
        V a = at(x), b = at(x + .35f), e = b - a, w = o - a;
        float de = dot(d, e), ee = dot(e, e), dw = dot(d, w), ew = dot(e, w);
        float u = clamp01((ew - de * dw) / std::max(ee - de * de, 1e-9f));
        V q = a + e * u;
        float t = dot(q - o, d);
        if (t > 0 && t < limit && len(o + d * t - q) < .011f) best = std::min(best, t);
    }
    return best;
}

static V trace(const Scene& sc, V o, V d, float& depth) {
    V color = scenery(sc, o, d, depth);
    Hit hit;
    hit.t = depth;
    if (d.y < -1e-4f) {
        float g = -o.y / d.y;
        if (g < depth) hit.t = g;
    }
    float limit = hit.t;
    solids(sc, o, d, hit);
    if (hit.t < limit) depth = hit.t, color = surface(sc, hit, o + d * hit.t, d);
    else if (limit < depth) depth = limit, color = fog(ground(sc, o + d * limit, d, limit), d, limit, sc.s.t);
    float w = wire(o, d, depth);
    if (w < depth) depth = w, color = rgb(0x23232c);
    return color;
}

// ---- Camera and what is drawn over the trace ------------------------------------------------------------------

struct Key { float t; V eye, at; };
static const Key KEYS[] = {
    // rolling in under its umbrella, past the leaf
    {0.0f, {.1f, 1.55f, 3.55f}, {-.66f, 1.08f, .1f}},
    {2.9f, {.0f, 1.55f, 3.6f}, {.02f, 1.12f, 0}},
    // up to the bird
    {4.1f, {.25f, 2.05f, 3.3f}, {.66f, 2.25f, -.2f}},
    {5.0f, {.5f, 2.3f, 2.5f}, {.78f, 2.62f, -.25f}},
    // umbrella, bird, umbrella
    {5.05f, {-.25f, 1.6f, 3.95f}, {.3f, 1.74f, 0}},
    {8.4f, {-.15f, 1.6f, 3.65f}, {.31f, 1.76f, 0}},
    // up it goes
    {8.45f, {-.55f, 1.0f, 4.6f}, {.3f, 1.65f, 0}},
    {11.0f, {-.4f, 1.2f, 5.0f}, {.35f, 1.88f, -.1f}},
    // the bird dries
    {11.05f, {.45f, 2.3f, 2.5f}, {.86f, 2.64f, -.25f}},
    {12.3f, {.5f, 2.32f, 2.3f}, {.86f, 2.64f, -.25f}},
    // the robot, wet
    {12.35f, {-.25f, 1.55f, 3.0f}, {.02f, .92f, 0}},
    {13.15f, {-.2f, 1.55f, 2.75f}, {.02f, .95f, 0}},
    // the leaf
    {13.2f, {-.35f, 1.9f, 4.9f}, {.18f, 1.5f, .2f}},
    {14.15f, {-.55f, 1.6f, 4.0f}, {-.25f, .95f, .4f}},
    {15.2f, {-.2f, 1.65f, 3.25f}, {-.04f, 1.29f, 0}},
    {15.95f, {-.15f, 1.65f, 3.05f}, {-.02f, 1.26f, 0}},
    // the two of them
    {17.0f, {.1f, 1.5f, 5.75f}, {.5f, 1.08f, -.1f}},
    {20.0f, {.15f, 1.5f, 5.55f}, {.5f, 1.1f, -.1f}},
};
static void dab(std::vector<V>& col, const std::vector<float>& depth, int W, int H, float x, float y, float z, float radius, V color, float alpha, float soft) {
    for (int py = std::max(0, int(y - radius - 1)); py <= std::min(H - 1, int(y + radius + 1)); ++py)
        for (int px = std::max(0, int(x - radius - 1)); px <= std::min(W - 1, int(x + radius + 1)); ++px) {
            size_t i = size_t(py) * W + px;
            float a = alpha * clamp01((radius + .5f - std::hypot(px + .5f - x, py + .5f - y)) / (1 + soft * radius));
            if (a > 0 && z < depth[i]) col[i] = mix(col[i], color, a);
        }
}

// A thin streak between two projected points, hidden behind whatever is nearer.
static void streak(std::vector<V>& col, const std::vector<float>& depth, int W, int H, float x0, float y0, float x1, float y1, float z, float width, V color, float alpha) {
    int steps = int(std::hypot(x1 - x0, y1 - y0)) + 1;
    for (int i = 0; i <= steps; ++i) {
        float u = float(i) / steps;
        dab(col, depth, W, H, mixf(x0, x1, u), mixf(y0, y1, u), z, width * (.4f + .6f * u), color, alpha * (.25f + .75f * u), .2f);
    }
}

static void frame(int number, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = number / 30.f;
    Scene sc;
    sc.s = state(t);
    sc.r = rig(sc.s);
    const State& s = sc.s;

    int k = 0, last = int(sizeof KEYS / sizeof *KEYS) - 1;
    while (k < last - 1 && t >= KEYS[k + 1].t) ++k;
    float u = clamp01((t - KEYS[k].t) / (KEYS[k + 1].t - KEYS[k].t));
    u = mixf(u, u * u * (3 - 2 * u), .6f);
    if (KEYS[k + 1].t - KEYS[k].t < .07f) u = 0;   // a cut: no frame from between the two cameras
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
    float x, y, z, x2, y2, z2;
    V canopy = sc.r.canopy;
    auto sheltered = [&](V p) { return std::hypot(p.x - canopy.x, p.z - canopy.z) < RIM + .03f && p.y < canopy.y + .2f; };
    auto pixels = [&](float size, float dist) { return size * H / (2 * th * dist); };
    // The rain.
    for (int i = 0; i < 2600; ++i) {
        float speed = 4.6f + 1.4f * hash(i, 14);
        float fall = std::fmod(hash(i, 13) + t * speed / 5.f, 1.f);
        V p{-4.5f + 9 * hash(i, 11), 5.f * (1 - fall), -4.5f + 9 * hash(i, 12)};
        V tail = p + V{-.02f, .19f, 0};
        if (sheltered(p) || sheltered(tail)) continue;
        if (!project(p, x, y, z) || !project(tail, x2, y2, z2) || z < 1.3f) continue;
        streak(col, depth, W, H, x2, y2, x, y, z, std::max(.6f, std::min(3.f, pixels(.0042f, z))), {.93f, .95f, 1.f}, .55f);
    }
    // Drops breaking on what the rain reaches: the umbrella always, the bird and the robot when bare.
    auto spatter = [&](V from, int seed, float age, float alpha) {
        for (int j = 0; j < 4; ++j) {
            float a = hash(seed, j, 2) * 6.283f, v = .25f + .3f * hash(seed, j, 3);
            V p = from + V{std::cos(a) * v * age, (.5f + .5f * hash(seed, j, 4)) * age - 4.f * age * age, std::sin(a) * v * age};
            if (project(p, x, y, z)) dab(col, depth, W, H, x, y, z - .06f, pixels(.009f, z), {.96f, .98f, 1.f}, alpha * (1 - age / .2f), .2f);
        }
    };
    auto drizzle = [&](int count, int salt, float alpha, auto&& where) {
        for (int i = 0; i < count; ++i) {
            float beat = t * 4.2f + hash(i, salt);
            int drop = int(beat);
            float age = (beat - drop) / 4.2f;
            if (age < .2f) spatter(where(hash(i, drop, salt + 1), hash(i, drop, salt + 2)), i * 131 + drop * 7 + salt, age, alpha);
        }
    };
    drizzle(34, 21, .9f, [&](float a, float b) {
        float rad = std::sqrt(a) * RIM * .97f, ang = b * 6.283f;
        float height = std::sqrt(CANOPY_R * CANOPY_R - rad * rad) - CANOPY_CUT;
        return canopy + V{std::cos(ang) * rad, height + .015f, std::sin(ang) * rad};
    });
    V crown = sc.r.head.o;
    if (!sheltered(crown + V{-.2f, .34f, 0}))
        drizzle(16, 31, .95f, [&](float a, float b) { return crown + sc.r.head.world({-.4f + .8f * a, HEAD_HALF.y + .02f, -.28f + .56f * b}); });
    // Water running off: the umbrella's rim, the bird while soaked, the robot's chin and corners once wet.
    auto drip = [&](V from, float phase, float size, float alpha) {
        float age = std::fmod(t * 1.5f + phase, 1.f);
        float hang = std::min(1.f, age / .55f), gone = std::max(0.f, age - .55f) / 1.5f;
        V p = from + V{0, -.02f * hang - 4.9f * gone * gone, 0};
        if (p.y > 0 && project(p, x, y, z) && project(p + V{0, .025f + gone * .2f, 0}, x2, y2, z2))
            streak(col, depth, W, H, x2, y2, x, y, z - .05f, std::max(.8f, pixels(size * (.5f + .5f * hang), z)), {.9f, .95f, 1.f}, alpha);
    };
    for (int i = 0; i < 8; ++i) drip(canopy + V{std::cos(i * .785398f) * RIM, -.02f, std::sin(i * .785398f) * RIM}, hash(i, 41), .014f, .95f);
    if (s.soak > .05f) {
        drip(sc.r.bird.o + sc.r.bird.world({0, .02f, .27f}), .1f, .016f, s.soak);
        drip(sc.r.bird.o + sc.r.bird.world({0, .02f, -.3f}), .6f, .016f, s.soak);
        drip(sc.r.bird.o + sc.r.bird.world({.14f, -.08f, 0}), .35f, .013f, s.soak);
    }
    if (s.wet > .1f)
        for (int i = 0; i < 9; ++i)
            drip(sc.r.head.o + sc.r.head.world({-.36f + .09f * i, -HEAD_HALF.y + (i == 0 || i == 8 ? .07f : .02f), .26f}), hash(i, 51), .015f, s.wet * (i % 2 ? .7f : 1.f));
    // The shake that throws the water off the bird.
    if (t > 11.1f && t < 12.0f)
        for (int i = 0; i < 90; ++i) {
            float born = 11.1f + .45f * hash(i, 61), age = t - born;
            if (age < 0 || age > .45f) continue;
            float a = hash(i, 62) * 6.283f, v = .5f + .9f * hash(i, 63);
            V p = sc.r.bird.o + V{std::cos(a) * v * age, std::sin(a) * v * age - 2.f * age * age, .3f * (hash(i, 64) - .5f)};
            if (project(p, x, y, z)) dab(col, depth, W, H, x, y, z - .2f, pixels(.014f, z), {.97f, .99f, 1.f}, .95f * (1 - age / .45f), .2f);
        }
    // The splash as the leaf leaves its puddle.
    if (t > 14.18f && t < 14.6f) {
        float age = t - 14.18f;
        for (int j = 0; j < 4; ++j) spatter(LEAF_AT + V{.1f * (j - 1.5f), .02f, 0}, 900 + j, std::min(.19f, age * .5f), 1.f);
    }

    out.assign(size_t(W) * H * 3, 0);
#pragma omp parallel for
    for (int py = 0; py < H; ++py)
        for (int px = 0; px < W; ++px) {
            size_t i = size_t(py) * W + px;
            float ux = float(px) / W - .5f, uy = float(py) / H - .5f, fall = 1 - .26f * (ux * ux + uy * uy);
            float grain = (hash(px, py, number) - .5f) * .012f;
            V c = col[i] * fall;
            auto tone = [&](float v) { return clamp01((v < .8f ? v : .8f + .2f * (1 - std::exp(-(v - .8f) * 3))) + grain); };
            uint8_t* o = &out[i * 3];
            o[0] = uint8_t(tone(c.x) * 255 + .5f);
            o[1] = uint8_t(tone(c.y) * 255 + .5f);
            o[2] = uint8_t(tone(c.z) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: umbrella FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
