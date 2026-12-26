// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V27, "Neon rain, a taxi waits": a taxi splashes to a stop under the windows of a sleeping house, the lights go out
// faster and faster, the door opens, and the passenger is a dog in a red raincoat. The ray tracer (boxes, capsules, sky, facade-free
// hits) is V25's `street.cpp`, included as it stands; this file is the set, the acting, and the night shading. The
// wet street follows recipe 503 of C++ 3D Styles (petergpt and contributors, MIT).
//
// Two clocks run. `t` is the film's; the windows, the arrival, the honks and the rain follow it. `u` is the story's,
// which the camera, the door, the dog and the drive off follow: it is squeezed before the door and then runs two
// seconds ahead, so the door opens at 7 s.
//
//   taxi FIRST COUNT WIDTH > frames.rgb     (30 fps, 9:16, packed RGB)
#define main street_main
#include "../v25/street.cpp"
#undef main

namespace night_taxi {

// Parts that are told apart by id, whatever their tracer material.
enum Id { BRICK = 1000, FRAME, DOORWAY, LEAFDOOR, STEP, BODY, CABIN, PANE, ROOF, TAIL, FRONT, FUR, RAINCOAT, NOSE,
          KNOB, SPLASH = 1090, NEON = 1100, WINDOW = 1200 };

static const float DOOR_X = 1.55f, WALL_Z = -8.6f, TAXI_Z = -3.9f;
// Seconds at which each window goes dark; the last is the one over the door.
static const float OFF[6] = {1.8f, 3.3f, 99.f, 4.5f, 5.4f, 6.1f};

// From here the camera rides beside the taxi: it stands still and the street slides past.
static const float RIDE = 14.8f;

// The film time at which the taxi stands still after rolling in from the right.
static const float STOP = .85f;

static float story(float t) { return t < 7.f ? t * 9.f / 7.f : t + 2.f; }

static float taxi_x(float t, float u) {
    if (u >= RIDE) return -1.25f;
    float in = 1 - clamp01(t / STOP), go = std::max(0.f, u - 13.6f);
    return -1.25f + 2.4f * in * in - 2.1f * go * go;
}

static float honk(float t) { return (t > .9f && t < 1.1f) || (t > 1.25f && t < 1.5f) || (t > 6.35f && t < 6.65f) ? 1.f : 0.f; }

static float key(float t, const float* times, const float* values, int n) {
    if (t <= times[0]) return values[0];
    for (int i = 1; i < n; ++i)
        if (t < times[i]) return values[i - 1] + (values[i] - values[i - 1]) * smooth(times[i - 1], times[i], t);
    return values[n - 1];
}

static void dog(Scene& s, V at, float yaw, float phase, float stride, float wag) {
    V f{std::sin(yaw), 0, std::cos(yaw)}, side{f.z, 0, -f.x};
    auto p = [&](float a, float up, float b) { return at + f * a + side * b + V{0, up, 0}; };
    float bob = .04f * stride * std::fabs(std::sin(phase));
    s.rod(p(-.28f, .48f + bob, 0), p(.24f, .53f + bob, 0), .23f, COAT, RAINCOAT);
    s.ball(p(.45f, .88f + bob, 0), .23f, SKIN, FUR);
    s.rod(p(.3f, .6f + bob, 0), p(.43f, .8f + bob, 0), .12f, SKIN, FUR);
    s.rod(p(.55f, .84f + bob, 0), p(.72f, .82f + bob, 0), .09f, SKIN, FUR);
    s.ball(p(.8f, .85f + bob, 0), .055f, TYRE, NOSE);
    for (int a = -1; a <= 1; a += 2) {
        s.ball(p(.61f, .97f + bob, a * .11f), .034f, TYRE, NOSE);
        s.rod(p(.38f, 1.07f + bob, a * .17f), p(.33f, .82f + bob, a * .27f), .07f, BOOT, NOSE + 40);
        for (int b = -1; b <= 1; b += 2) {
            float swing = stride * std::sin(phase + (a * b > 0 ? 0 : 3.14159f)) * .19f;
            s.rod(p(b * .22f, .4f + bob, a * .14f), p(b * .22f + swing, .06f, a * .15f), .065f, SKIN, FUR);
        }
    }
    s.rod(p(-.46f, .6f + bob, 0), p(-.66f, .9f + bob, std::sin(wag) * .2f), .05f, SKIN, FUR);
}

static Scene set(float t, float u) {
    Scene s;
    // The house: a wall, five windows, a door with its step, and two neighbors.
    s.box({.2f, 4.6f, WALL_Z - .6f}, {3.9f, 4.6f, .6f}, .1f, TRUNK, BRICK);
    s.box({.2f, 9.3f, WALL_Z - .3f}, {4.1f, .16f, .5f}, .06f, POLE, FRAME);
    const float wx[6] = {-2.3f, -.35f, 1.6f, -2.3f, -.35f, 1.6f}, wy[6] = {6.9f, 6.9f, 6.9f, 4.4f, 4.4f, 4.4f};
    for (int i = 0; i < 6; ++i) {
        s.box({wx[i], wy[i], WALL_Z}, {.62f, .8f, .06f}, .04f, GLASS, WINDOW + i);
        s.box({wx[i], wy[i] - .9f, WALL_Z + .08f}, {.76f, .08f, .14f}, .03f, POLE, FRAME);
    }
    s.box({DOOR_X, 1.45f, WALL_Z + .02f}, {.82f, 1.45f, .05f}, .04f, GLASS, DOORWAY);
    float open = smooth(9.0f, 9.8f, u);
    V hinge{DOOR_X - .8f, 0, WALL_Z + .14f}, free = hinge + V{std::cos(open * 1.9f), 0, std::sin(open * 1.9f)} * 1.55f;
    for (int i = 0; i <= 14; ++i) {
        V foot = mix(hinge, free, .05f + i * .064f);
        s.rod(foot + V{0, .2f, 0}, foot + V{0, 2.75f, 0}, .085f, TRUNK, LEAFDOOR);
    }
    s.ball(mix(hinge, free, .86f) + V{0, 1.35f, .12f}, .07f, SIGN, KNOB);
    s.box({DOOR_X, .08f, WALL_Z + .4f}, {1.05f, .08f, .4f}, .04f, WALK, STEP);
    s.box({-5.6f, 3.2f, WALL_Z - 1.4f}, {1.6f, 3.2f, .6f}, .1f, TRUNK, BRICK + 1);
    s.box({6.0f, 3.9f, WALL_Z - 1.4f}, {1.6f, 3.9f, .6f}, .1f, TRUNK, BRICK + 1);
    s.box({0, .05f, -6.9f}, {12, .05f, 1.7f}, .03f, WALK, STEP + 30);
    s.box({-3.0f, 3.2f, WALL_Z + .2f}, {.3f, 1.0f, .08f}, .05f, SIGN, NEON);
    s.box({DOOR_X, 3.2f, WALL_Z + .2f}, {.62f, .13f, .08f}, .05f, SIGN, NEON + 1);
    s.rod({3.4f, 0, -6.0f}, {3.4f, 4.6f, -6.0f}, .07f, POLE);
    s.ball({3.2f, 4.65f, -6.0f}, .22f, LAMP);

    if (u >= RIDE) {
        const size_t house = s.prims.size();
        for (size_t i = 0; i < house; ++i)
            for (int copy = 1; copy >= 0; --copy) {
                Prim p = i < s.prims.size() ? s.prims[i] : Prim{};
                V move{(u - RIDE) * 4.5f - copy * 10.4f, 0, 0};
                p.c = p.c + move; p.lo = p.lo + move; p.hi = p.hi + move;
                if (p.cap == 1) p.b = p.b + move;
                if (copy) s.prims.push_back(p); else s.prims[i] = p;
            }
    }

    // The taxi faces left, and shivers while it idles.
    float x = taxi_x(t, u), shiver = u < 13.6f ? .008f * std::sin(t * 55) : 0, y = shiver;
    float dip = u > 13.0f && u < 13.5f ? -.06f * std::sin((u - 13.0f) * 6.283f) : 0;
    if (t > STOP - .15f && t < STOP + .45f) dip = -.09f * std::sin((t - STOP + .15f) / .6f * 6.283f);
    y += dip;
    // The splash: water thrown ahead of both near wheels as it brakes.
    for (int i = 0; i < 90; ++i) {
        float age = t - .45f - .4f * hash(i, 1);
        float up = (2.2f + 3.0f * hash(i, 2)) * age - 7.5f * age * age;
        if (age <= 0 || up <= 0) continue;
        float wheel = i & 1 ? 1.18f : -1.18f;
        s.ball({taxi_x(.45f + .4f * hash(i, 1), 0) + wheel - (.4f + 2.2f * hash(i, 3)) * age, up, TAXI_Z + .9f + 1.4f * hash(i, 4) * age},
               .02f + .035f * hash(i, 5), GLASS, SPLASH);
    }
    s.box({x, .68f + y, TAXI_Z}, {1.85f, .34f, .82f}, .24f, TAXI, BODY);
    s.box({x + .2f, 1.22f + y, TAXI_Z}, {1.05f, .36f, .74f}, .28f, TAXI, CABIN);
    for (int a = -1; a <= 1; a += 2) s.box({x + .2f + a * .46f, 1.24f + y, TAXI_Z}, {.4f, .23f, .755f}, .09f, GLASS, PANE);
    float blink = honk(t);
    s.box({x + .1f, 1.68f + y, TAXI_Z}, {.3f, .11f, .14f}, .05f, SIGN, ROOF);
    for (int b = -1; b <= 1; b += 2) {
        for (int a = -1; a <= 1; a += 2) s.rod({x + b * 1.18f, .36f, TAXI_Z + a * .68f}, {x + b * 1.18f, .36f, TAXI_Z + a * .86f}, .36f, TYRE);
        s.ball({x - 1.82f, .72f + y, TAXI_Z + b * .5f}, .13f + .05f * blink, HEADLIGHT, FRONT);
        s.ball({x + 1.82f, .74f + y, TAXI_Z + b * .55f}, .11f, HEADLIGHT, TAIL);
    }

    // The dog: out of the door, along the step, round the back of the taxi, and in at the near door.
    if (u > 9.7f && u < 12.95f) {
        const float ts[] = {9.7f, 10.5f, 11.1f, 11.8f, 12.45f};
        const float px[] = {DOOR_X, DOOR_X + .05f, 1.5f, 1.0f, -.55f}, pz[] = {-9.0f, -7.6f, -5.4f, -2.7f, -2.75f};
        float ax = key(u, ts, px, 5), az = key(u, ts, pz, 5);
        float dx = key(u + .12f, ts, px, 5) - ax, dz = key(u + .12f, ts, pz, 5) - az;
        float moving = clamp01(std::hypot(dx, dz) * 5);
        float yaw = moving > .15f ? std::atan2(dx, dz) : .15f;
        float hop = smooth(12.6f, 12.9f, u);
        if (u > 12.5f) yaw = 3.14159f;
        float up = (ax > .9f && az < -7.6f ? .16f : 0) + .85f * hop;
        dog(s, {ax, up, az - .55f * hop}, yaw, t * 13, moving, t * 16);
    }
    if (u >= 13.0f) { // and looks out of the rear window
        V h{x + .66f, 1.3f + y, TAXI_Z + .78f};
        s.ball(h, .21f, SKIN, FUR);
        s.rod(h + V{-.04f, -.05f, .1f}, h + V{-.2f, -.07f, .14f}, .085f, SKIN, FUR);
        s.ball(h + V{-.29f, -.05f, .15f}, .05f, TYRE, NOSE);
        for (int a = -1; a <= 1; a += 2) {
            s.ball(h + V{-.07f + a * .09f, .05f, .2f}, .032f, TYRE, NOSE);
            float flap = u >= RIDE ? .12f + .05f * std::sin(t * 14 + a) : 0;
            s.rod(h + V{a * .17f, .17f, 0}, h + V{a * .25f + flap, -.08f + flap * .6f, .02f}, .065f, BOOT, NOSE + 40);
        }
        if (u >= RIDE) s.rod(h + V{-.17f, -.13f, .17f}, h + V{-.19f, -.22f - .015f * std::sin(t * 9), .2f}, .04f, COAT, RAINCOAT);
    }
    return s;
}

static void frame(int n, int W, std::vector<uint8_t>& out) {
    int H = W * 16 / 9;
    float t = n / 30.f;
    float u = story(t);
    Scene s = set(t, u);
    const float ts[] = {0, 4.5f, 7.6f, 9.6f, 11.6f, 13.4f, 15.2f};
    const float ox[] = {-1.6f, -.6f, .3f, 1.1f, -.2f, -.6f, .1f}, oy[] = {2.3f, 2.9f, 3.4f, 2.4f, 2.1f, 2.3f, 3.2f};
    const float oz[] = {4.4f, 4.9f, 5.3f, 3.3f, 3.4f, 4.0f, 7.2f};
    const float ax[] = {-1.5f, -.6f, .2f, 1.4f, -.25f, -.8f, -.2f}, ay[] = {1.6f, 2.8f, 3.5f, 1.7f, 1.1f, 1.3f, 2.8f};
    const float az[] = {-5, -6, -7, -8, -4.5f, -4.5f, -6};
    Cam c;
    c.o = {key(u, ts, ox, 7), key(u, ts, oy, 7), key(u, ts, oz, 7)};
    V target{key(u, ts, ax, 7), key(u, ts, ay, 7), key(u, ts, az, 7)};
    c.f = norm(target - c.o);
    c.r = norm(V{-c.f.z, 0, c.f.x});
    c.u = {c.r.y * c.f.z - c.r.z * c.f.y, c.r.z * c.f.x - c.r.x * c.f.z, c.r.x * c.f.y - c.r.y * c.f.x};
    if (u >= RIDE) {
        float near = smooth(RIDE, 19.f, u);
        c.o = {-.2f - .15f * near, 1.75f, -.55f - .35f * near};
        target = {-.7f, 1.36f, TAXI_Z};
        c.f = norm(target - c.o);
        c.r = norm(V{-c.f.z, 0, c.f.x});
        c.u = {c.r.y * c.f.z - c.r.z * c.f.y, c.r.z * c.f.x - c.r.x * c.f.z, c.r.x * c.f.y - c.r.y * c.f.x};
    }
    c.th = std::tan(30.f * 3.14159265f / 180);
    std::vector<const Prim*> all;
    for (const Prim& p : s.prims) all.push_back(&p);

    V pink = rgb(0xff2d7a), teal = rgb(0x18e0d0), amber = rgb(0xffb000), warm = rgb(0xffc56e);
    float doorlight = smooth(9.0f, 9.8f, u) * (1 - .75f * smooth(13.0f, 14.0f, u));
    float tx = taxi_x(t, u);
    auto shade = [&](const Hit& q, V dir) {
        V sky = mix(rgb(0x2a1244), rgb(0x05060f), clamp01(dir.y * 3));
        if (q.mat == SKY) return sky;
        int id = q.id;
        V base = id == BRICK ? rgb(0x8d5a78) : id == BRICK + 1 ? rgb(0x4a5a8a) : id == LEAFDOOR ? rgb(0x1f7a72)
               : id == RAINCOAT ? rgb(0xf0303a) : id == FUR ? rgb(0xd08c4c) : q.mat == BOOT ? rgb(0x8a5638)
               : q.mat == WALK ? rgb(0x8d8791) : q.mat == ROAD ? rgb(0x55506a) : q.mat == TAXI ? rgb(0xffc300)
               : q.mat == TYRE ? rgb(0x15151a) : rgb(0x3d405b);
        V col = base * V{.7f, .8f, 1.3f} * (.14f + .1f * std::max(0.f, q.n.z) + .08f * std::max(0.f, q.n.y));
        auto lamp = [&](V at, V color, float power) {
            V L = at - q.p;
            float r2 = dot(L, L), facing = std::max(0.f, dot(q.n, L) / std::sqrt(r2));
            col = col + base * color * (facing * power / (1 + r2));
        };
        lamp({3.1f, 4.4f, -5.6f}, rgb(0xff9e40), 7);
        lamp({-3.0f, 3.2f, WALL_Z + .9f}, pink, 3);
        lamp({DOOR_X, 3.1f, WALL_Z + .8f}, teal, 2.2f);
        lamp({DOOR_X, 1.7f, WALL_Z + .7f}, warm, 6 * doorlight);
        lamp({tx - 2.7f, .7f, TAXI_Z}, rgb(0xfff2c8), 3);
        lamp({.3f, 2.6f, -1.2f}, rgb(0x9a8cff), 4);
        if (q.mat == WALK) col = col * (std::fmod(std::fabs(q.p.x) + 8, .9f) < .03f ? .5f : 1.f);
        if (id == BRICK && q.n.z > .7f) {
            float row = q.p.y * 4.2f, run = q.p.x * 1.9f + (int(row) & 1) * .5f;
            if (row - std::floor(row) < .12f || run - std::floor(run) < .06f) col = col * .6f;
        }
        if (id >= WINDOW) {
            int i = id - WINDOW;
            float on = u >= RIDE ? float(i % 3 != 1) : 1 - smooth(OFF[i], OFF[i] + .12f, t);
            float fx = q.p.x + 2.3f - (i % 3) * 1.95f, fy = q.p.y - (i < 3 ? 6.9f : 4.4f);
            V glow = (i == 2 ? rgb(0x7fb8ff) * (.55f + .12f * noise(t * 9, 1)) : warm * .95f) * (1 - .25f * fy);
            V dark = rgb(0x151a33) + teal * .03f;
            col = mix(dark, glow, on);
            if (std::fabs(fx) < .035f || std::fabs(fy) < .035f) col = col * .3f;
        }
        if (id == DOORWAY) col = mix(rgb(0x070812), warm * (1.05f - .22f * q.p.y), smooth(9.0f, 9.6f, u));
        if (id >= NEON && id < WINDOW) {
            float flick = hash(int(t * 14), id) > .06f ? 1.f : .35f;
            float bar = std::fmod(q.p.y * 4.5f + 100, 1.f) < .62f || id != NEON ? 1.f : .25f;
            col = (id == NEON ? pink : teal) * (1.25f * bar * flick);
        }
        if (id == RAINCOAT) col = col + base * .42f;
        if (id == FUR || q.mat == BOOT) col = col * .85f + base * .26f;
        if (id == KNOB) col = rgb(0xffc56e);
        if (id == NOSE) col = rgb(0x08080c) + V{.5f, .55f, .7f} * std::pow(clamp01(q.n.y), 6.f);
        if (q.mat == LAMP) col = rgb(0xffe2a8) * 1.6f;
        if (id == FRONT) col = rgb(0xfff2c8) * (1.3f + 1.2f * honk(t));
        if (id == SPLASH) col = rgb(0xbfe0ff) * .95f;
        if (id == TAIL) col = rgb(0xff2030) * 1.3f;
        if (id == ROOF) col = warm * (std::fmod(q.p.x - tx + 9, .2f) < .12f ? 1.2f : .7f);
        if (q.mat == TAXI) {
            col = col + rgb(0xffc300) * (.16f + .3f * std::max(0.f, q.n.y));
            float lx = q.p.x - tx;
            if (q.n.z > .6f && q.p.y > .42f && q.p.y < .98f && (std::fabs(lx + .5f) < .015f || std::fabs(lx - .3f) < .015f || std::fabs(lx - 1.05f) < .015f)) col = col * .35f;
            if (q.p.y > .74f && q.p.y < .86f && std::fabs(q.n.z) > .6f && std::fmod(lx + 9, .24f) < .12f) col = rgb(0x101015);
        }
        if (id == PANE) col = rgb(0x0e2036) + teal * (.12f + .25f * std::pow(clamp01(1 - std::fabs(q.p.y - 1.35f - .3f * (q.p.x - tx)) * 9), 2.f));
        float rim = std::pow(1 - std::fabs(dot(q.n, dir)), 3.f);
        if (q.mat != WALK && id < WINDOW && q.mat != ROAD) col = col + rgb(0x3ad0ff) * (rim * .4f);
        return mix(col, sky, smooth(20, 60, q.t));
    };

    std::vector<V> col(size_t(W) * H);
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            V d = ray(c, x, y, W, H);
            Hit h = trace(all, c.o, d);
            V k = shade(h, d);
            if (h.mat == ROAD || h.mat == WALK) {
                float ring = 0;
                float cx = std::floor(h.p.x * 2.2f), cz = std::floor(h.p.z * 2.2f);
                float age = std::fmod(t * 1.6f + hash(int(cx), int(cz), 5), 1.f);
                float r = std::hypot(h.p.x * 2.2f - cx - .5f, h.p.z * 2.2f - cz - .5f);
                if (std::fabs(r - age * .45f) < .03f) ring = (1 - age) * .12f;
                float rx = noise(h.p.x * 2.5f, h.p.z * 7 + t * 3) - .5f, rz = noise(h.p.x * 7, h.p.z * 2.5f - t * 2) - .5f;
                float puddle = smooth(.36f, .62f, fbm(h.p.x * .55f, h.p.z * .55f));
                float rough = .03f + .08f * (1 - puddle);
                V rd = norm(V{d.x + rx * rough, -d.y + rz * rough * 1.6f, d.z});
                Hit m = trace(all, h.p + V{0, .02f, 0}, rd, 50);
                k = k * (.7f + .3f * noise(h.p.x * 40, h.p.z * 40)) + shade(m, rd) * (.4f + .45f * puddle) + V{ring, ring, ring * 1.4f};
            }
            col[size_t(y) * W + x] = k;
        }

    int sw = W / 6, sh = H / 6;
    std::vector<V> small(size_t(sw) * sh, V{0, 0, 0}), tmp = small;
    for (int y = 0; y < sh * 6; ++y)
        for (int x = 0; x < sw * 6; ++x) {
            V k = col[size_t(y) * W + x];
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

    out.assign(size_t(W) * H * 3, 0);
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            V k = col[size_t(y) * W + x] + small[size_t(std::min(y / 6, sh - 1)) * sw + std::min(x / 6, sw - 1)] * 1.3f;
            for (int layer = 0; layer < 2; ++layer) {
                float cw = layer ? 23.f : 37.f, sx = (x * 1080.f / W + y * 1080.f / W * .09f) / cw;
                int ci = int(std::floor(sx));
                float sy = (y * 1080.f / W - t * (layer ? 1700 : 2600)) / (layer ? 420.f : 620.f) + hash(ci, layer) * 7;
                float fy = sy - std::floor(sy), fx = sx - ci;
                if (hash(ci, int(std::floor(sy)), layer) > .55f && fy < .22f && std::fabs(fx - .5f) < (layer ? .05f : .06f)) k = k + V{.3f, .38f, .5f} * (fy / .22f * (layer ? .4f : .65f));
            }
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f, fall = 1 - .5f * (ux * ux + uy * uy);
            uint8_t* o = &out[(size_t(y) * W + x) * 3];
            o[0] = uint8_t(clamp01(k.x * fall) * 255 + .5f);
            o[1] = uint8_t(clamp01(k.y * fall) * 255 + .5f);
            o[2] = uint8_t(clamp01(k.z * fall) * 255 + .5f);
        }
}

} // namespace night_taxi

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: taxi FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        night_taxi::frame(first + i, W, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
