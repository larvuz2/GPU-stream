// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V32, "The night train": a fox watches the train go by. Nobody looks out, except one child, who runs back through
// the cars to stay level with it, runs out of train, and throws it a red scarf.
//
// A frame is painted back to front from distance functions: sky, far hills, the train with a room behind every
// window, the snow bank, and the fox. The train moves left by `travel(t)`; a child running right at the same speed
// stays put on the screen while the windows go by, which is the idea of the film. Red is the scarf's alone.
// Everything is a function of the time.
//
// `train FIRST COUNT WIDTH` writes raw RGB frames of WIDTH x WIDTH*16/9 at 30 fps. World coordinates are pixels of
// the 1080x1920 picture before the camera.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <vector>

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }
static float lerp(float a, float b, float t) { return a + (b - a) * t; }
static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float smooth(float a, float b, float v) { float t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }
static float hash(int x, int y = 0) {
    uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u;
    h = (h ^ (h >> 13)) * 1103515245u;
    return float((h ^ (h >> 16)) & 0xffffff) / float(0xffffff);
}
static float noise(float x, int seed = 0) {
    int i = int(std::floor(x));
    float f = x - i;
    return lerp(hash(i, seed), hash(i + 1, seed), f * f * (3 - 2 * f));
}
struct Mark { float t, v; };
static float key(float t, std::initializer_list<Mark> marks) {
    Mark last = *marks.begin();
    for (Mark m : marks) {
        if (t <= m.t) return m.t <= last.t ? m.v : lerp(last.v, m.v, smooth(last.t, m.t, t));
        last = m;
    }
    return last.v;
}

struct P { float x, y; };

static float sdCircle(P p, P c, float r) { return std::hypot(p.x - c.x, p.y - c.y) - r; }
static float sdEllipse(P p, P c, float rx, float ry) {
    float x = p.x - c.x, y = p.y - c.y;
    float k0 = std::hypot(x / rx, y / ry), k1 = std::hypot(x / (rx * rx), y / (ry * ry));
    return k1 > 0 ? k0 * (k0 - 1) / k1 : -std::min(rx, ry);
}
static float sdCapsule(P p, P a, P b, float ra, float rb) {
    float bx = b.x - a.x, by = b.y - a.y, px = p.x - a.x, py = p.y - a.y;
    float h = clamp01((px * bx + py * by) / std::max(bx * bx + by * by, 1e-6f));
    return std::hypot(px - bx * h, py - by * h) - lerp(ra, rb, h);
}
static float sdBox(P p, float x0, float y0, float x1, float y1, float r) {
    float qx = std::fabs(p.x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, qy = std::fabs(p.y - (y0 + y1) / 2) - (y1 - y0) / 2 + r;
    return std::hypot(std::max(qx, 0.f), std::max(qy, 0.f)) + std::min(std::max(qx, qy), 0.f) - r;
}
static float sdTriangle(P p, P a, P b, P c) {
    auto edge = [&](P u, P v) {
        float ex = v.x - u.x, ey = v.y - u.y, px = p.x - u.x, py = p.y - u.y;
        float h = clamp01((px * ex + py * ey) / (ex * ex + ey * ey));
        return std::hypot(px - ex * h, py - ey * h);
    };
    auto side = [&](P u, P v) { return (v.x - u.x) * (p.y - u.y) - (v.y - u.y) * (p.x - u.x); };
    float d = std::min({edge(a, b), edge(b, c), edge(c, a)});
    float s0 = side(a, b), s1 = side(b, c), s2 = side(c, a);
    bool inside = (s0 >= 0 && s1 >= 0 && s2 >= 0) || (s0 <= 0 && s1 <= 0 && s2 <= 0);
    return inside ? -d : d;
}

// The picture, and the camera and window that everything painted on it goes through.
struct Canvas {
    int W, H;
    std::vector<C> px;
    float zoom = 1, ox = 0, oy = 0;           // screen = world * zoom + (ox, oy), in 1080-wide units
    bool clipped = false;
    float cx0 = 0, cy0 = 0, cx1 = 0, cy1 = 0, cr = 0;

    Canvas(int w) : W(w), H(w * 16 / 9), px(size_t(W) * H) {}

    // Paint where `sd` (in world units) is inside, over the box it lies in. `soft` widens the edge.
    template <typename F>
    void fill(float x0, float y0, float x1, float y1, C color, const F& sd, float alpha = 1, float soft = 0) {
        float unit = W / 1080.f, s = zoom * unit;
        if (clipped) x0 = std::max(x0, cx0), y0 = std::max(y0, cy0), x1 = std::min(x1, cx1), y1 = std::min(y1, cy1);
        int ax = std::max(0, int((x0 * zoom + ox) * unit) - 2), ay = std::max(0, int((y0 * zoom + oy) * unit) - 2);
        int bx = std::min(W, int((x1 * zoom + ox) * unit) + 3), by = std::min(H, int((y1 * zoom + oy) * unit) + 3);
        for (int y = ay; y < by; ++y)
            for (int x = ax; x < bx; ++x) {
                P p{((x + .5f) / unit - ox) / zoom, ((y + .5f) / unit - oy) / zoom};
                float d = sd(p) * s;
                if (clipped) d = std::max(d, sdBox(p, cx0, cy0, cx1, cy1, cr) * s);
                float a = soft > 0 ? clamp01(.5f - d / (1 + soft * s)) : clamp01(.5f - d);
                if (a > 0) {
                    C& o = px[size_t(y) * W + x];
                    o = mix(o, color, a * alpha);
                }
            }
    }
    void circle(P c, float r, C color, float alpha = 1, float soft = 0) {
        float m = r + soft;
        fill(c.x - m, c.y - m, c.x + m, c.y + m, color, [&](P p) { return sdCircle(p, c, r); }, alpha, soft);
    }
    void ellipse(P c, float rx, float ry, C color, float alpha = 1) {
        fill(c.x - rx, c.y - ry, c.x + rx, c.y + ry, color, [&](P p) { return sdEllipse(p, c, rx, ry); }, alpha);
    }
    void capsule(P a, P b, float ra, float rb, C color, float alpha = 1) {
        float m = std::max(ra, rb);
        fill(std::min(a.x, b.x) - m, std::min(a.y, b.y) - m, std::max(a.x, b.x) + m, std::max(a.y, b.y) + m, color,
             [&](P p) { return sdCapsule(p, a, b, ra, rb); }, alpha);
    }
    void box(float x0, float y0, float x1, float y1, float r, C color, float alpha = 1) {
        fill(x0, y0, x1, y1, color, [&](P p) { return sdBox(p, x0, y0, x1, y1, r); }, alpha);
    }
    void triangle(P a, P b, P c, C color, float round = 0) {
        fill(std::min({a.x, b.x, c.x}) - round, std::min({a.y, b.y, c.y}) - round, std::max({a.x, b.x, c.x}) + round,
             std::max({a.y, b.y, c.y}) + round, color, [&](P p) { return sdTriangle(p, a, b, c) - round; });
    }
    // Light added over what is there, fading from the middle.
    void glow(P c, float rx, float ry, C color, float strength) {
        float unit = W / 1080.f;
        float X = (c.x * zoom + ox) * unit, Y = (c.y * zoom + oy) * unit, RX = rx * zoom * unit, RY = ry * zoom * unit;
        for (int y = std::max(0, int(Y - RY)); y < std::min(H, int(Y + RY) + 1); ++y)
            for (int x = std::max(0, int(X - RX)); x < std::min(W, int(X + RX) + 1); ++x) {
                float q = 1 - std::hypot((x - X) / RX, (y - Y) / RY);
                if (q <= 0) continue;
                C& o = px[size_t(y) * W + x];
                float k = strength * q * q;
                o = {o.r + color.r * k, o.g + color.g * k, o.b + color.b * k};
            }
    }
};

// ---- The clock ----------------------------------------------------------------------------------------------------

static const float SPOT = 4.5f;    // the child sees the fox
static const float RUN = 4.95f;     // and starts to run
static const float END = 11.3f;     // the train runs out
static const float THROW = 12.15f;
static const float CATCH = 13.35f;

static float speed(float t) { return key(t, {{0, 640}, {9.8f, 640}, {11.6f, 330}, {12.9f, 330}, {13.9f, 900}}); }
static float travel(float t) {
    float d = 0;
    for (float u = 0; u < t; u += 1 / 120.f) d += speed(u) / 120.f;
    return d;
}

static const float PITCH = 470, WIDE = 370, TOP = 620, SILL = 1060;
// A window's middle, along the train. The first one's place puts window 15 level with the fox at `END`.
static float windowAt(int k) { return 638 + k * PITCH; }

static const int CHILD_WINDOW = 6;

static const int LAST_WINDOW = 15;
static float trainEnd() { return windowAt(LAST_WINDOW) + WIDE / 2 + 105; }

// The child's place along the train, for the time `t`: seated, running level with the fox, and out of the tail door.
static float childAlong(float t) {
    float seated = windowAt(CHILD_WINDOW);
    if (t <= RUN) return seated;
    float level = travel(std::min(t, END)) + 640;
    float along = lerp(seated, level, smooth(RUN, RUN + 1.0f, t));
    return lerp(along, trainEnd() + 95, smooth(END, END + .75f, t));
}

// ---- People -------------------------------------------------------------------------------------------------------

static const C SKIN[3] = {rgb(0xe8b48c), rgb(0xb9805a), rgb(0x8a5a3e)};
static const C INK = rgb(0x1d1622);
static const C RED = rgb(0xff2e3a);
static const C RED_DARK = rgb(0xc4142c);

static void eye(Canvas& cv, P c, float r, float closed, P look) {
    if (closed > .5f) {
        cv.capsule({c.x - r * 1.2f, c.y}, {c.x + r * 1.2f, c.y}, r * .35f, r * .35f, INK);
    } else {
        cv.circle({c.x + look.x, c.y + look.y}, r, INK);
        cv.circle({c.x + look.x + r * .35f, c.y + look.y - r * .35f}, r * .32f, {1, 1, 1});
    }
}

static void scarfRound(Canvas& cv, P neck, float s, float flutter, float wind) {
    cv.capsule({neck.x - 34 * s, neck.y - 4 * s}, {neck.x + 34 * s, neck.y + 4 * s}, 19 * s, 19 * s, RED);
    P mid{neck.x - (20 + 40 * wind) * s, neck.y + (40 - 30 * wind + 10 * std::sin(flutter)) * s};
    P tip{neck.x - (30 + 110 * wind) * s, neck.y + (85 - 70 * wind + 18 * std::sin(flutter + 1.4f)) * s};
    cv.capsule(neck, mid, 17 * s, 16 * s, RED);
    cv.capsule(mid, tip, 16 * s, 14 * s, RED_DARK);
}

// The child, drawn about the hips' point `at`. `run` 0..1 bends from sitting to running; `surprise` opens the face.
static void child(Canvas& cv, P at, float t, float run, float surprise, float wave, bool scarf, float doze = 0) {
    C sweater = rgb(0x2bb3a6), legs = rgb(0x39406e), skin = SKIN[1], hair = rgb(0x2a1a18);
    float phase = t * 15, bounce = run * 16 * std::fabs(std::sin(phase));
    P hip{at.x, at.y - bounce}, neck{at.x + 18 * run, at.y - 120 - bounce}, head{neck.x + 10 * run + 22 * doze, neck.y - 80 + 24 * doze};
    for (float side : {0.f, 3.14159f}) {
        float swing = std::sin(phase + side) * run;
        P knee{hip.x + 55 * swing, hip.y + 62 - 18 * std::max(0.f, std::cos(phase + side)) * run};
        P foot{knee.x - 20 * run + 30 * swing, knee.y + 58 - 34 * std::max(0.f, -swing)};
        cv.capsule(hip, knee, 24, 20, legs);
        cv.capsule(knee, foot, 20, 16, legs);
        cv.ellipse({foot.x + 10, foot.y + 4}, 24, 14, rgb(0xf2c14e));
    }
    float armBack = std::sin(phase + 3.14159f) * run;
    cv.capsule({neck.x, neck.y + 22}, {neck.x - 62 * armBack - 30, neck.y + 90 - 30 * std::fabs(armBack)}, 19, 13, rgb(0x1f8f86));
    cv.capsule(hip, neck, 48, 40, sweater);
    cv.circle(head, 74, skin);
    // Hair: a cap and a tuft that bounces.
    cv.fill(head.x - 90, head.y - 100, head.x + 90, head.y + 10, hair, [&](P p) {
        return std::max(sdCircle(p, {head.x - 4, head.y - 6}, 80), p.y - (head.y - 28 + 14 * std::sin((p.x - head.x) * .07f)));
    });
    cv.ellipse({head.x - 58 - 10 * run, head.y - 36 - 5 * std::sin(phase)}, 34, 26, hair);
    P look{-7 * (1 - run) + 4 * run, 4 * (1 - run)};
    float blink = doze > .5f ? 1.f : 0.f;
    float big = 11 + 5 * surprise;
    eye(cv, {head.x - 24, head.y + 2}, big, blink, look);
    eye(cv, {head.x + 28, head.y + 2}, big, blink, look);
    cv.circle({head.x - 46, head.y + 28}, 12, rgb(0xe0605a), .45f);
    cv.circle({head.x + 50, head.y + 28}, 12, rgb(0xe0605a), .45f);
    if (doze > .5f) cv.capsule({head.x - 10, head.y + 36}, {head.x + 14, head.y + 36}, 4, 4, rgb(0x5a2a2a));
    else if (surprise > .5f && run < .5f) cv.ellipse({head.x + 2, head.y + 39}, 13, 16, rgb(0x4a1420));
    else {
        float open = 4 + 12 * std::max(run, wave);
        cv.fill(head.x - 24, head.y + 28, head.x + 28, head.y + 34 + open, rgb(0x4a1420),
                [&](P p) { return std::max(sdEllipse(p, {head.x + 2, head.y + 32}, 22, open), head.y + 32 - p.y); });
    }
    if (scarf) scarfRound(cv, {neck.x, neck.y - 2}, 1, t * 16, run);
    // The near arm: pumps while running, waves at the end, presses the glass when it first sees.
    P hand{neck.x + 62 * armBack + 34, neck.y + 88 - 34 * std::fabs(armBack)};
    if (surprise > 0 && run < 1) hand = {lerp(hand.x, neck.x - 96, surprise * (1 - run)), lerp(hand.y, neck.y - 20, surprise * (1 - run))};
    if (wave > 0) hand = {lerp(hand.x, neck.x - 90 + 36 * std::sin(t * 9), wave), lerp(hand.y, neck.y - 110, wave)};
    cv.capsule({neck.x, neck.y + 24}, hand, 20, 14, sweater);
    cv.circle(hand, 19, skin);
}

// A grown person seated, head at `h`. `asleep` drops the head; `jolt` throws it up with eyes wide.
static void grown(Canvas& cv, P h, C coat, C skin, C hair, float asleep, float jolt, float look, float t) {
    h.y += 18 * asleep - 40 * jolt;
    h.x += 16 * asleep;
    cv.capsule({h.x - 8, h.y + 130}, {h.x - 8, h.y + 330}, 80, 100, coat);
    cv.circle(h, 62, skin);
    cv.fill(h.x - 70, h.y - 80, h.x + 70, h.y, hair,
            [&](P p) { return std::max(sdCircle(p, {h.x, h.y - 4}, 68), p.y - (h.y - 24)); });
    float closed = jolt > .2f ? 0.f : asleep;
    eye(cv, {h.x - 22 + look, h.y + 4}, 8 + 6 * jolt, closed, {0, 0});
    eye(cv, {h.x + 22 + look, h.y + 4}, 8 + 6 * jolt, closed, {0, 0});
    if (jolt > .2f) cv.ellipse({h.x + look, h.y + 36}, 12, 15, rgb(0x4a1420));
    else cv.capsule({h.x - 10 + look, h.y + 34}, {h.x + 10 + look, h.y + 34}, 3.5f, 3.5f, rgb(0x5a2a2a));
    (void)t;
}

// The room behind window `k`, whose glass is centered at `x` on the screen's world.
static void room(Canvas& cv, int k, float x, float t) {
    const int walls[4] = {0xffc774, 0xf6b86a, 0xffd48a, 0xeeb277};
    float passed = childAlong(t) - windowAt(k);
    bool running = t > RUN && t < END + .3f;
    float jolt = running && k != CHILD_WINDOW && passed > -40 ? std::max(0.f, 1 - std::fabs(passed - 120) / 260) : 0;
    cv.box(x - 200, TOP, x + 200, SILL, 0, rgb(walls[((k % 4) + 4) % 4]));
    cv.glow({x, TOP + 40}, 210, 190, {1, .9f, .6f}, .35f);
    cv.ellipse({x, TOP + 12}, 52, 24, rgb(0xfff3cc));
    cv.box(x - 190, TOP + 70, x + 190, TOP + 84, 4, rgb(0xa8704a));   // the luggage rack
    cv.box(x - 170, SILL - 190, x - 30, SILL, 30, rgb(0x8c4f63));      // seat backs
    cv.box(x + 40, SILL - 190, x + 180, SILL, 30, rgb(0x8c4f63));
    switch (k) {
    case 0:
    case 7:   // asleep
        grown(cv, {x, 840}, rgb(0x54648f), SKIN[0], rgb(0x9a9aa6), 1, jolt, -6, t);
        for (int i = 0; i < 3 && jolt < .2f; ++i) {
            float a = std::fmod(t * .7f + i / 3.f, 1.f);
            P z{x + 80 + 40 * a, 790 - 110 * a};
            float s = 9 + 12 * a;
            cv.capsule({z.x - s, z.y - s}, {z.x + s, z.y - s}, 4, 4, rgb(0x6a4a7a), 1 - a);
            cv.capsule({z.x + s, z.y - s}, {z.x - s, z.y + s}, 4, 4, rgb(0x6a4a7a), 1 - a);
            cv.capsule({z.x - s, z.y + s}, {z.x + s, z.y + s}, 4, 4, rgb(0x6a4a7a), 1 - a);
        }
        break;
    case 1:
    case 8: {   // the newspaper, which flies up when the child goes by
        grown(cv, {x, 800}, rgb(0x7a5a86), SKIN[2], rgb(0x241820), .6f, jolt, 0, t);
        float up = jolt * 150;
        cv.box(x - 130, 820 - up, x - 4, 990 - up, 6, rgb(0xf4efe2));
        cv.box(x + 4, 820 - up * 1.3f, x + 130, 990 - up * 1.3f, 6, rgb(0xe9e3d4));
        for (int i = 0; i < 6; ++i) {
            cv.box(x - 112, 848 + i * 22 - up, x - 24, 856 + i * 22 - up, 3, rgb(0x8a8a98));
            cv.box(x + 24, 848 + i * 22 - up * 1.3f, x + 112, 856 + i * 22 - up * 1.3f, 3, rgb(0x8a8a98));
        }
        break;
    }
    case 2:
    case 9:   // two who share a pot of soup
        grown(cv, {x - 92, 830}, rgb(0x4d7d5a), SKIN[1], rgb(0xd8d8de), .6f, jolt, 14, t);
        grown(cv, {x + 96, 820}, rgb(0xa8655a), SKIN[0], rgb(0xb0b0b8), .6f, jolt, -14, t);
        cv.box(x - 66, 960 - 90 * jolt, x + 66, 1040 - 90 * jolt, 28, rgb(0x4a6a9a));
        for (int i = 0; i < 3; ++i) cv.circle({x - 30 + 30 * i + 12 * std::sin(t * 3 + i), 920 - 120 * jolt - 12 * i}, 18, {1, 1, 1}, .4f, 16);
        break;
    case 3:
    case 10:   // a cat alone on a seat
        cv.ellipse({x, 940 - 90 * jolt}, 70, 84, rgb(0x54586e));
        cv.circle({x, 850 - 120 * jolt}, 56, rgb(0x54586e));
        cv.triangle({x - 52, 826 - 120 * jolt}, {x - 40, 764 - 120 * jolt}, {x - 8, 802 - 120 * jolt}, rgb(0x54586e), 5);
        cv.triangle({x + 52, 826 - 120 * jolt}, {x + 40, 764 - 120 * jolt}, {x + 8, 802 - 120 * jolt}, rgb(0x54586e), 5);
        for (float s : {-22.f, 22.f}) {
            if (jolt < .15f) {
                cv.capsule({x + s - 13, 848}, {x + s + 13, 848}, 4, 4, INK);
                continue;
            }
            cv.circle({x + s, 848 - 120 * jolt}, 12 + 5 * jolt, rgb(0xd8f06a));
            cv.ellipse({x + s, 848 - 120 * jolt}, 3 + 3 * jolt, 10, INK);
        }
        break;
    case 4:   // reading a small book
    case 11:
        grown(cv, {x + 20, 830}, rgb(0x3f6f86), SKIN[0], rgb(0x7a4a2a), .7f, jolt, -10, t);
        cv.box(x - 62, 952 - 70 * jolt, x + 78, 1030 - 70 * jolt, 8, rgb(0x2f5a4a));
        cv.box(x + 4, 956 - 70 * jolt, x + 12, 1028 - 70 * jolt, 2, rgb(0xf4efe2));
        break;
    case CHILD_WINDOW:
        break;
    case 5:   // asleep on a suitcase
    case 12:
        cv.box(x - 40, 930, x + 130, 1040, 16, rgb(0x8a5a2e));
        grown(cv, {x - 30, 870}, rgb(0x8a7a3e), SKIN[1], rgb(0x2a2030), 1, jolt, 4, t);
        break;
    default:   // cases past the written ones: a suitcase and an empty seat
        cv.box(x - 80, 920, x + 80, 1040, 16, rgb(0x8a5a2e));
        cv.box(x - 30, 896, x + 30, 924, 10, rgb(0x5a3a22));
    }
    cv.box(x - 200, SILL - 34, x + 200, SILL, 0, rgb(0x6a3a30));
}

// ---- The train ----------------------------------------------------------------------------------------------------

static void train(Canvas& cv, float t) {
    float go = travel(t), end = trainEnd() - go;
    if (end < -500) return;
    float right = std::min(end, 1800.f);
    // Body, roof with snow, a cream band under the windows.
    cv.box(-700, 560, right, 1190, 26, rgb(0x1f4a5c));
    cv.box(-700, 530, right - 8, 584, 24, rgb(0x14303e));
    cv.box(-700, 516, right - 20, 548, 16, rgb(0xdfe8ff));
    cv.box(-700, 1096, right, 1126, 0, rgb(0xf0dcae));
    cv.box(-700, 1180, right - 30, 1212, 10, rgb(0x10202c));
    for (int i = -2; i < 90; ++i) {
        float x = i * PITCH / 2 + 200 - go;
        if (x < -400 || x > right - 90 || x > 1500) continue;
        cv.circle({x, 1232}, 50, rgb(0x0b0e18));
        cv.circle({x, 1232}, 20, rgb(0x4a5068));
        float a = go / 50;
        cv.capsule({x - 18 * std::cos(a), 1232 - 18 * std::sin(a)}, {x + 18 * std::cos(a), 1232 + 18 * std::sin(a)}, 4, 4, rgb(0x9aa0b8));
    }
    float child_x = childAlong(t) - go;
    float surprise = smooth(SPOT, SPOT + .18f, t);
    float run = smooth(RUN - .05f, RUN + .25f, t) * (1 - smooth(END + .45f, END + .75f, t));
    for (int k = -2; k < 40; ++k) {
        float x = windowAt(k) - go;
        if (x < -600 || x > 1700 || windowAt(k) + WIDE / 2 > trainEnd() - 60) continue;
        cv.box(x - WIDE / 2 - 18, TOP - 18, x + WIDE / 2 + 18, SILL + 18, 52, rgb(0xc99a58));
        cv.clipped = true;
        cv.cx0 = x - WIDE / 2, cv.cx1 = x + WIDE / 2, cv.cy0 = TOP, cv.cy1 = SILL, cv.cr = 40;
        room(cv, k, x, t);
        if (std::fabs(child_x - x) < 320)
            child(cv, {child_x, 985}, t, run, surprise, 0, t < THROW, 1 - smooth(SPOT - .2f, SPOT - .05f, t));
        // A streak on the glass.
        cv.capsule({x - 150, SILL - 40}, {x + 20, TOP - 20}, 16, 16, {1, 1, 1}, .08f);
        cv.clipped = false;
        // Warm light thrown on the snow under each window.
        cv.glow({x - 40, 1340}, 250, 90, {1, .66f, .3f}, .30f);
    }
    // The open platform at the tail: a door, a rail, a lamp.
    if (end < 1700) {
        cv.box(end - 30, 640, end + 8, 1190, 10, rgb(0x14303e));
        cv.box(end, 1082, end + 190, 1120, 8, rgb(0x10202c));
        cv.circle({end + 60, 1150}, 40, rgb(0x0b0e18));
        // Out through the tail door: only what is past the end of the car shows here.
        cv.clipped = true;
        cv.cx0 = end + 8, cv.cx1 = end + 420, cv.cy0 = 500, cv.cy1 = 1200, cv.cr = 0;
        float wave = smooth(THROW - .14f, THROW + .04f, t);     // the arm that throws stays up to wave
        child(cv, {child_x, 985}, t, run, t > END + .75f && t < THROW ? .3f : 0, wave, t < THROW);
        cv.clipped = false;
        for (float x = end + 20; x <= end + 190; x += 56) cv.capsule({x, 990}, {x, 1090}, 6, 6, rgb(0xc99a58));
        cv.capsule({end, 990}, {end + 190, 990}, 10, 10, rgb(0xc99a58));
        cv.circle({end + 4, 600}, 22, rgb(0xffd27a));
        cv.glow({end + 4, 600}, 130, 130, {1, .7f, .3f}, .6f);
    }
}

// ---- The fox ------------------------------------------------------------------------------------------------------

struct Fox {
    float look, tilt, droop, open, happy, wag, up, scarf, blown, pupil;
};

static Fox fox(float t) {
    Fox f{};
    // Where it looks: -1 left, 1 right. It follows window after window, then finds the child and stays on them.
    if (t < SPOT - .2f) {
        float s = std::fmod(t * 1.36f, 1.f);
        f.look = key(s, {{0, .8f}, {.75f, -.7f}, {1, .8f}}) * key(t, {{0, 1}, {2.6f, 1}, {4.0f, .35f}});
    } else {
        f.look = key(t, {{SPOT - .2f, .2f}, {SPOT + .3f, .75f}, {THROW, .6f}, {THROW + .4f, -.2f}, {CATCH - .2f, .1f}, {14.6f, 0},
                         {15.4f, -.75f}, {17.2f, -.8f}, {17.7f, 0}});
    }
    f.pupil = f.look;
    f.tilt = key(t, {{0, -.02f}, {3.0f, 0}, {3.8f, -.12f}, {SPOT, -.1f}, {SPOT + .3f, .14f}, {RUN + 1, .06f}, {END, .08f}, {END + .5f, -.14f},
                     {THROW, -.14f}, {THROW + .5f, .1f}, {CATCH, .0f}, {14.2f, .14f}, {15.4f, 0}, {17.7f, 0}, {18.2f, .13f}});
    f.droop = key(t, {{0, 0}, {2.6f, 0}, {3.9f, 1}, {SPOT, 1}, {SPOT + .2f, -.15f}, {END, -.1f}, {END + .6f, .7f}, {THROW, .7f}, {THROW + .2f, -.15f}});
    f.open = key(t, {{0, 1}, {3.0f, 1}, {4.0f, .55f}, {SPOT, .55f}, {SPOT + .2f, 1.3f}, {6.4f, 1.1f}});
    for (float at : {1.2f, 3.55f, 8.2f, 15.9f, 18.7f}) f.open *= 1 - clamp01(1 - std::fabs(t - at) / .09f);
    f.happy = std::max(smooth(CATCH + .25f, CATCH + .45f, t) * (1 - smooth(14.9f, 15.1f, t)), smooth(17.8f, 18.0f, t));
    float thump = smooth(RUN + .3f, RUN + .8f, t) * (1 - smooth(END, END + .5f, t)) + smooth(CATCH, CATCH + .4f, t);
    f.wag = thump * std::sin(t * 9) + .12f * std::sin(t * 1.7f);
    f.up = key(t, {{0, 0}, {RUN, 0}, {RUN + .15f, 1}, {RUN + .45f, .25f}, {CATCH - .1f, .25f}, {CATCH + .15f, -.6f}, {CATCH + .5f, .2f}});
    f.scarf = t >= CATCH ? 1 : 0;
    f.blown = 1 - smooth(13.2f, 14.0f, t);
    return f;
}

static const P FOX{330, 1470};   // the middle of its chest

static void drawFox(Canvas& cv, float t) {
    Fox f = fox(t);
    C fur = rgb(0xf07a28), deep = rgb(0xc4561c), white = rgb(0xfff2e2), dark = rgb(0x3a2026);
    float breathe = 4 * std::sin(t * 3);
    float lift = 34 * f.up - 30 * smooth(17.8f, 18.3f, t);
    cv.ellipse({FOX.x + 40, 1668}, 260, 34, rgb(0x2a3566), .45f);
    // It bounces on the spot while the child runs level with it.
    float hop = 30 * std::fabs(std::sin(t * 7.5f)) * smooth(RUN + .5f, RUN + .9f, t) * (1 - smooth(END - .4f, END, t));
    float ground = cv.oy;
    cv.oy -= hop * cv.zoom;
    // Tail, sweeping the snow.
    P a{FOX.x + 80, 1610}, b{FOX.x + 215, 1620 - 30 * f.wag}, c{FOX.x + 265, 1510 - 90 * f.wag};
    cv.capsule(a, b, 52, 76, fur);
    cv.capsule(b, c, 76, 30, fur);
    cv.capsule({lerp(b.x, c.x, .6f), lerp(b.y, c.y, .6f)}, c, 48, 24, white);
    // Haunches, body, chest, and forelegs.
    cv.ellipse({FOX.x - 72, 1590}, 92, 84, deep);
    cv.ellipse({FOX.x + 76, 1590}, 92, 84, deep);
    cv.capsule({FOX.x, 1420 - lift + breathe}, {FOX.x, 1565}, 88, 138, fur);
    cv.ellipse({FOX.x + 10 * f.look, 1490 - lift * .6f}, 76, 128, white);
    for (float side : {-1.f, 1.f}) {
        cv.capsule({FOX.x + side * 44, 1540 - lift}, {FOX.x + side * 48, 1650}, 30, 24, fur);
        cv.capsule({FOX.x + side * 48, 1610}, {FOX.x + side * 49, 1652}, 25, 25, dark);
        cv.ellipse({FOX.x + side * 56, 1660}, 36, 20, dark);
    }
    // Head, turned by sliding its face and rolled about the neck.
    P neck{FOX.x, 1360 - lift};
    float ct = std::cos(f.tilt), st = std::sin(f.tilt);
    auto H = [&](float x, float y) { return P{neck.x + x * ct - y * st, neck.y + x * st + y * ct + breathe}; };
    float turn = f.look * 46;
    for (float side : {-1.f, 1.f}) {
        float out = side * (118 + 60 * f.droop) - 40 * std::max(0.f, f.droop) * (side > 0 ? 0 : 0);
        P tip = H(out - turn * .3f + 14 * f.blown * std::sin(t * 23 + side), -310 + 105 * f.droop);
        cv.triangle(H(side * 130 - turn * .2f, -140), H(side * 36 - turn * .2f, -200), tip, fur, 14);
        P mid = H(side * 90 - turn * .2f, -176);
        cv.triangle({lerp(mid.x, H(side * 112, -150).x, .5f), lerp(mid.y, H(side * 112, -150).y, .5f)},
                    H(side * 58 - turn * .2f, -188), {lerp(mid.x, tip.x, .62f), lerp(mid.y, tip.y, .62f)}, dark, 8);
        cv.triangle({lerp(tip.x, H(side * 120, -150).x, .3f), lerp(tip.y, H(side * 120, -150).y, .3f)},
                    {lerp(tip.x, H(side * 46, -198).x, .3f), lerp(tip.y, H(side * 46, -198).y, .3f)}, tip, dark, 9);
    }
    P skull = H(0, -105);
    cv.ellipse(skull, 158, 124, fur);
    for (float side : {-1.f, 1.f}) {
        cv.triangle(H(side * 112, -130), H(side * 206, -54), H(side * 70, -20), fur, 12);
        cv.triangle(H(side * 100 + turn * .5f, -66), H(side * 186, -48), H(side * 46 + turn * .5f, -8), white, 14);
    }
    cv.ellipse(H(turn * .9f, -46), 96, 62, white);
    cv.ellipse(H(turn * 1.2f, -76), 32, 23, dark);
    cv.circle(H(turn * 1.2f - 9, -83), 6, white, .8f);
    for (float side : {-1.f, 1.f}) {
        P e = H(side * 66 + turn * .9f, -126);
        if (f.happy > .5f) {
            cv.fill(e.x - 34, e.y - 34, e.x + 34, e.y + 14, dark, [&](P p) {
                return std::max(std::fabs(sdCircle(p, {e.x, e.y + 9}, 25)) - 7, p.y - (e.y + 6));
            });
        } else if (f.open < .15f) {
            cv.capsule({e.x - 24, e.y}, {e.x + 24, e.y}, 6, 6, dark);
        } else {
            cv.ellipse(e, 25, 30 * f.open, dark);
            cv.circle({e.x + 9 * f.pupil + 4, e.y - 11 * f.open}, 9, white);
            cv.circle({e.x + 9 * f.pupil - 8, e.y + 10 * f.open}, 4, white, .8f);
        }
    }
    float grin = std::max(f.happy, smooth(RUN + .3f, RUN + .6f, t) * (1 - smooth(END, END + .4f, t)));
    if (grin > .3f) {
        P m = H(turn * 1.1f, -46);
        cv.fill(m.x - 34, m.y - 4, m.x + 34, m.y + 36, rgb(0x5a1a24),
                [&](P p) { return std::max(sdEllipse(p, m, 28, 28 * grin), m.y - p.y); });
        cv.ellipse({m.x, m.y + 20 * grin}, 13, 8 * grin, rgb(0xff8a94));
    } else {
        cv.capsule(H(turn * 1.15f, -52), H(turn * 1.1f, -32), 4, 4, dark);
    }
    if (f.scarf > 0) {
        float since = t - CATCH;
        float fit = 1 + .25f * std::exp(-since * 7) * std::cos(since * 20);
        cv.capsule({neck.x - 104 * fit, neck.y - 6}, {neck.x, neck.y + 40}, 38, 40, RED);
        cv.capsule({neck.x, neck.y + 40}, {neck.x + 104 * fit, neck.y - 6}, 40, 38, RED);
        P mid{neck.x + 80, neck.y + 120 + 8 * std::sin(t * 6)};
        P tip{neck.x + 108 + 12 * std::sin(t * 6 + 1), neck.y + 200};
        cv.capsule({neck.x + 52, neck.y + 40}, mid, 32, 30, RED);
        cv.capsule(mid, tip, 30, 28, RED_DARK);
        for (int i = -1; i <= 1; ++i) cv.capsule({tip.x + i * 16, tip.y + 20}, {tip.x + i * 20, tip.y + 46}, 5, 4, RED_DARK);
    }
    cv.oy = ground;
}

// The scarf in the air between the platform and the fox.
static void flyingScarf(Canvas& cv, float t) {
    if (t < THROW || t >= CATCH + .3f) return;     // its tail runs in after the fox has it
    float u = (t - THROW) / (CATCH - THROW);
    float fromX = trainEnd() - travel(THROW) + 90, fromY = 840;
    auto at = [&](float q) {
        q = clamp01(q);
        float x = lerp(fromX, FOX.x, q), y = lerp(fromY, 1360, q) - 420 * std::sin(q * 3.14159f);
        float loose = 1 - smooth(.75f, 1, q);
        return P{x + 30 * loose * std::sin(q * 26 - t * 14), y + 62 * loose * std::sin(q * 44 - t * 19)};
    };
    P prev = at(u);
    for (int i = 1; i <= 14; ++i) {
        P next = at(u - i * .017f);
        cv.capsule(prev, next, 27 - i, 26 - i, i % 6 < 3 ? RED : RED_DARK);
        prev = next;
    }
    if (t < CATCH) cv.glow(at(u), 110, 110, {1, .2f, .2f}, .25f);
}

// ---- The night ----------------------------------------------------------------------------------------------------

static void sky(Canvas& cv, float t) {
    for (int y = 0; y < cv.H; ++y) {
        float v = y * 1920.f / cv.H;
        C c = mix(rgb(0x0a0f2c), rgb(0x1d2a63), smooth(0, 800, v));
        c = mix(c, rgb(0x5a5a9c), smooth(800, 1250, v));
        for (int x = 0; x < cv.W; ++x) cv.px[size_t(y) * cv.W + x] = c;
    }
    cv.zoom = 1, cv.ox = 0, cv.oy = 0;
    for (int i = 0; i < 160; ++i) {
        float twinkle = .55f + .45f * std::sin(t * (2 + 3 * hash(i, 3)) + i);
        cv.circle({1080 * hash(i, 1), 1100 * hash(i, 2) * hash(i, 4)}, 1.5f + 3 * hash(i, 5) * hash(i, 6), {1, .97f, .9f}, twinkle);
    }
    cv.glow({950, 150}, 300, 300, {.6f, .65f, 1}, .3f);
    cv.circle({950, 150}, 74, rgb(0xfdf3d4));
    cv.circle({928, 132}, 15, rgb(0xe8dcb8));
    cv.circle({968, 176}, 20, rgb(0xe8dcb8));
}

// Snow land that stands still: two ranges of hills with pines.
static void land(Canvas& cv, float t) {
    auto ridge = [&](float base, float height, float wave, int seed, C color) {
        auto top = [=](float x) { return base - height * (noise(x / wave, seed) * .75f + noise(x / wave * 3, seed + 1) * .25f); };
        cv.fill(-400, base - height, 1500, 1960, color, [&](P p) { return top(p.x) - p.y; });
        for (int i = 0; i < 40; ++i) {
            float x = -300 + i * 44 + 30 * hash(i, seed + 2), s = 24 + 40 * hash(i, seed + 3);
            if (hash(i, seed + 4) < .45f) continue;
            float y = top(x) + 14;
            C pine = mix(color, rgb(0x0a1030), .45f);
            cv.triangle({x - s * .5f, y}, {x + s * .5f, y}, {x, y - s * 1.3f}, pine, 3);
            cv.triangle({x - s * .38f, y - s * .6f}, {x + s * .38f, y - s * .6f}, {x, y - s * 1.8f}, pine, 3);
        }
    };
    ridge(1000, 260, 330, 7, rgb(0x39457f));
    // Far off, once the train has gone by us, its lights cross the far hill.
    float gone = (t - 14.2f) / 5.6f;
    if (gone > 0) {
        float x = 1000 - 760 * gone;
        float small = 1 - .35f * gone, y = 868 - 46 * gone;
        for (int i = 0; i < 6; ++i) {                  // smoke left behind the engine
            float age = std::fmod(t * 1.3f + i / 6.f, 1.f);
            cv.circle({x - 20 + 150 * small * age, y - 30 - 34 * age}, (7 + 20 * age) * small, rgb(0xaab4e0), .5f * (1 - age), 6);
        }
        for (int i = 0; i < 7; ++i) {
            float wx = x + i * 40 * small, wy = y - i * 1.6f;
            cv.box(wx - 17 * small, wy - 15 * small, wx + 18 * small, wy + 13 * small, 5, rgb(0x10202c));
            if (i == 0) cv.box(wx - 14 * small, wy - 30 * small, wx - 2 * small, wy - 12 * small, 3, rgb(0x10202c));
            cv.glow({wx, wy}, 34, 30, {1, .7f, .35f}, .4f);
            cv.box(wx - 9 * small, wy - 8 * small, wx + 10 * small, wy + 4 * small, 2, rgb(0xffd890));
        }
    }
    ridge(1150, 210, 260, 17, rgb(0x48549a));
    cv.box(-500, 1150, 1600, 2000, 0, rgb(0x6d7bbd));
    // The rails.
    cv.box(-500, 1270, 1600, 1284, 4, rgb(0x2a3058));
    for (int i = -8; i < 30; ++i) cv.box(i * 70.f, 1284, i * 70.f + 34, 1304, 4, rgb(0x3b3f68));
    // The bank we watch from.
    auto bank = [](float x) { return 1530 - 60 * noise(x / 290, 31) - 22 * std::sin(x * .006f); };
    cv.fill(-500, 1400, 1600, 2000, rgb(0xaab8e8), [&](P p) { return bank(p.x) - p.y; });
    cv.fill(-500, 1520, 1600, 2000, rgb(0x93a2da), [&](P p) { return bank(p.x + 400) + 190 - p.y; });
}

static void snowfall(Canvas& cv, float t) {
    cv.zoom = 1, cv.ox = 0, cv.oy = 0;
    float wind = travel(t) * .16f;
    for (int i = 0; i < 420; ++i) {
        float depth = hash(i, 40);
        float y = std::fmod(hash(i, 41) * 2000 + t * (60 + 150 * depth), 2000.f) - 40;
        float x = std::fmod(hash(i, 42) * 1300 - wind * (.4f + depth) + 40 * std::sin(t + i) + 13000000.f, 1200.f) - 60;
        float r = 1.6f + 6 * depth * depth * depth;
        cv.circle({x, y}, r, {.93f, .95f, 1}, .35f + .4f * depth, depth > .9f ? 6 : 0);
    }
}

static void frame(int number, Canvas& cv, std::vector<uint8_t>& out) {
    float t = number / 30.f;
    sky(cv, t);
    // The camera: close on the fox, back to see the train, close again for the scarf, back for the night.
    float zoom = key(t, {{0, 1.34f}, {.7f, 1.3f}, {2.2f, 1}, {4.3f, 1}, {4.9f, 1.07f}, {6.2f, 1}, {12.9f, 1}, {13.8f, 1.42f}, {14.8f, 1.42f}, {15.9f, 1.08f}, {19.5f, 1.14f}});
    float fx = key(t, {{0, 430}, {.7f, 440}, {2.2f, 540}, {12.9f, 540}, {13.8f, 390}, {14.8f, 390}, {15.9f, 480}, {19.5f, 470}});
    float fy = key(t, {{0, 1170}, {.7f, 1160}, {2.2f, 960}, {12.9f, 960}, {13.8f, 1280}, {14.8f, 1280}, {15.9f, 1010}, {19.5f, 1040}});
    cv.zoom = zoom, cv.ox = 540 - fx * zoom, cv.oy = 960 - fy * zoom;
    land(cv, t);
    train(cv, t);
    // Its windows light the fox as they pass.
    float go = travel(t), near = 0;
    for (int k = -2; k < 40; ++k)
        if (windowAt(k) + WIDE / 2 < trainEnd() - 60) near = std::max(near, 1 - std::fabs(windowAt(k) - go - FOX.x) / 340);
    cv.glow({FOX.x, 1440}, 420, 380, {1, .62f, .25f}, .16f * std::max(0.f, near));
    drawFox(cv, t);
    flyingScarf(cv, t);
    // A mark over the head that has just seen something.
    auto mark = [&](P at, float since) {
        if (since < 0 || since > .8f) return;
        float s = 1 + .5f * std::exp(-since * 14);
        for (int pass = 0; pass < 2; ++pass) {
            float extra = pass ? 0 : 9;
            C c = pass ? rgb(0xffe25a) : INK;
            cv.capsule({at.x, at.y - 76 * s}, {at.x, at.y - 24 * s}, 17 * s + extra, 10 * s + extra, c);
            cv.circle({at.x, at.y + 14 * s}, 13 * s + extra, c);
        }
    };
    mark({windowAt(CHILD_WINDOW) - go + 118, 735}, t < RUN ? t - SPOT : -1);
    snowfall(cv, t);

    out.assign(size_t(cv.W) * cv.H * 3, 0);
    for (int y = 0; y < cv.H; ++y)
        for (int x = 0; x < cv.W; ++x) {
            C c = cv.px[size_t(y) * cv.W + x];
            float ux = float(x) / cv.W - .5f, uy = float(y) / cv.H - .5f, fall = 1 - .45f * (ux * ux + uy * uy);
            float grain = (hash(x + number * 7919, y) - .5f) * .012f;
            auto tone = [&](float v) { v *= fall; return clamp01((v < .8f ? v : .8f + .2f * (1 - std::exp(-(v - .8f) * 3))) + grain); };
            uint8_t* o = &out[(size_t(y) * cv.W + x) * 3];
            o[0] = uint8_t(tone(c.r) * 255 + .5f);
            o[1] = uint8_t(tone(c.g) * 255 + .5f);
            o[2] = uint8_t(tone(c.b) * 255 + .5f);
        }
}

int main(int argc, char** argv) {
    if (argc < 4) return std::fprintf(stderr, "usage: train FIRST COUNT WIDTH\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]), W = std::atoi(argv[3]);
    const int batch = 12;
    for (int from = 0; from < count; from += batch) {
        int n = std::min(batch, count - from);
        std::vector<std::vector<uint8_t>> out(n);
#pragma omp parallel for schedule(dynamic, 1)
        for (int i = 0; i < n; ++i) {
            Canvas cv(W);
            frame(first + from + i, cv, out[i]);
        }
        for (const auto& o : out)
            if (std::fwrite(o.data(), 1, o.size(), stdout) != o.size()) return 1;
    }
    return 0;
}
