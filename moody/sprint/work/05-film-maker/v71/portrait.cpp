// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V71, "The portrait that wanted the cake": two paintings in a museum at night and a guard with a flashlight. When
// his light wanders off the stern lady reaches out of her frame for the cake next door; when it comes back she is
// paint again, never quite as before. Staged in the manner of C++ 3D Styles (petergpt and contributors, MIT):
// every shape and movement is this file.
//
// The picture is layered distance shapes painted back to front: wall, frames, canvases, the lady (who may leave her
// canvas), the night and the flashlight's pool over all of that, then the guard in front. Every pose is a list of
// keys over time, so everything is a function of the time alone and nothing changes between one frame and the next
// without a move that shows it.
//
// `portrait FIRST COUNT` writes raw RGB frames of 1080x1920 at 30 fps.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <vector>

static const int W = 1080, H = 1920;
struct C { float r, g, b; };
static C hex(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float smooth(float a, float b, float v) { float t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }
// Overshooting arrival, for things that spring into place.
static float spring(float a, float dur, float t) {
    float u = clamp01((t - a) / dur) - 1;
    return t < a ? 0 : 1 + u * u * (2.7f * u + 1.7f);
}
static float hash(int a, int b = 0) {
    unsigned h = unsigned(a) * 374761393u + unsigned(b) * 668265263u;
    h = (h ^ (h >> 13)) * 1103515245u;
    return float((h ^ (h >> 16)) & 0xffff) / 65535.f;
}

static std::vector<C> img(size_t(W) * H);
static float CX0 = 0, CY0 = 0, CX1 = W, CY1 = H;   // the clip rectangle, on screen
static float ZOOM = 1, FX = 540, FY = 960;   // the camera: how much it magnifies, and the point that stays put
static float scr(float w, float f) { return f + (w - f) * ZOOM; }   // world to screen
static float wld(float s, float f) { return f + (s - f) / ZOOM; }   // screen to world
static void clip(float x0, float y0, float x1, float y1) { CX0 = scr(x0, FX), CY0 = scr(y0, FY), CX1 = scr(x1, FX), CY1 = scr(y1, FY); }
static void clip() { CX0 = 0, CY0 = 0, CX1 = W, CY1 = H; }

static float SQX = 540, SQK = 1;   // a horizontal squash about SQX, with which a shape turns around
// Paints where the distance function is negative, anti-aliased over `soft` pixels, inside a bounding box.
template <typename D, typename S>
static void paint(float x0, float y0, float x1, float y1, D dist, S shade, float alpha = 1, float soft = 1.2f) {
    if (alpha <= 0) return;
    x0 = SQX + (x0 - SQX) * SQK, x1 = SQX + (x1 - SQX) * SQK;
    int ax = std::max(int(std::max(CX0, 0.f)), int(scr(x0, FX) - soft - 1)), bx = std::min(int(std::min(CX1, float(W))), int(scr(x1, FX) + soft + 2));
    int ay = std::max(int(std::max(CY0, 0.f)), int(scr(y0, FY) - soft - 1)), by = std::min(int(std::min(CY1, float(H))), int(scr(y1, FY) + soft + 2));
    if (bx <= ax || by <= ay) return;
#pragma omp parallel for schedule(static) if ((bx - ax) * (by - ay) > 20000)
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float u = SQX + (wld(x + .5f, FX) - SQX) / SQK, v = wld(y + .5f, FY);
            float a = clamp01(.5f - dist(u, v) * SQK * ZOOM / soft) * alpha;
            if (a > 0) {
                C& p = img[size_t(y) * W + x];
                p = mix(p, shade(u, v), a);
            }
        }
}
static auto flat(C c) { return [c](float, float) { return c; }; }
static auto grad(C top, C bottom, float y0, float y1) {
    return [=](float, float y) { return mix(top, bottom, clamp01((y - y0) / (y1 - y0))); };
}

static void box(float x0, float y0, float x1, float y1, float r, C c, float a = 1, float soft = 1.2f) {
    float cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, hx = (x1 - x0) / 2, hy = (y1 - y0) / 2;
    r = std::min({r, hx, hy});
    paint(x0, y0, x1, y1, [=](float x, float y) {
        float qx = std::fabs(x - cx) - hx + r, qy = std::fabs(y - cy) - hy + r;
        return std::hypot(std::max(qx, 0.f), std::max(qy, 0.f)) + std::min(std::max(qx, qy), 0.f) - r;
    }, flat(c), a, soft);
}
static void oval(float cx, float cy, float rx, float ry, C c, float a = 1, float soft = 1.2f) {
    if (rx < .5f || ry < .5f) return;
    paint(cx - rx - soft, cy - ry - soft, cx + rx + soft, cy + ry + soft, [=](float x, float y) {
        float k = std::hypot((x - cx) / rx, (y - cy) / ry);
        return (k - 1) * std::min(rx, ry);
    }, flat(c), a, soft);
}
// A stroke whose radius runs from ra to rb.
static void limb(float ax, float ay, float bx, float by, float ra, float rb, C c, float a = 1) {
    float r = std::max(ra, rb), dx = bx - ax, dy = by - ay, dd = std::max(dx * dx + dy * dy, 1e-4f);
    paint(std::min(ax, bx) - r, std::min(ay, by) - r, std::max(ax, bx) + r, std::max(ay, by) + r, [=](float x, float y) {
        float u = clamp01(((x - ax) * dx + (y - ay) * dy) / dd);
        return std::hypot(x - ax - dx * u, y - ay - dy * u) - mixf(ra, rb, u);
    }, flat(c), a);
}
static void line(float ax, float ay, float bx, float by, float r, C c, float a = 1) { limb(ax, ay, bx, by, r, r, c, a); }
static void tri(float ax, float ay, float bx, float by, float cx, float cy, C c, float a = 1) {
    float s = ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) < 0 ? -1.f : 1.f;
    auto edge = [s](float x, float y, float px, float py, float qx, float qy) {
        float dx = qx - px, dy = qy - py;
        return -s * (dx * (y - py) - dy * (x - px)) / std::hypot(dx, dy);
    };
    paint(std::min({ax, bx, cx}), std::min({ay, by, cy}), std::max({ax, bx, cx}), std::max({ay, by, cy}),
          [=](float x, float y) { return std::max({edge(x, y, ax, ay, bx, by), edge(x, y, bx, by, cx, cy), edge(x, y, cx, cy, ax, ay)}); },
          flat(c), a);
}
// Added light, falling off from a center.
static void glow(float cx, float cy, float r, C c, float amount) {
    if (amount <= 0) return;
    cx = scr(cx, FX), cy = scr(cy, FY), r *= ZOOM;
    int ax = std::max(0, int(cx - r * 2)), bx = std::min(W, int(cx + r * 2));
    int ay = std::max(0, int(cy - r * 2)), by = std::min(H, int(cy + r * 2));
#pragma omp parallel for
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float d = ((x - cx) * (x - cx) + (y - cy) * (y - cy)) / (r * r);
            float k = std::max(0.f, std::exp(-d * 1.6f) - .002f) * amount;
            C& p = img[size_t(y) * W + x];
            p = {p.r + c.r * k * (1 - p.r * .6f), p.g + c.g * k * (1 - p.g * .6f), p.b + c.b * k * (1 - p.b * .6f)};
        }
}

// ---- Keys ------------------------------------------------------------------------------------------------------
struct K { float t, v; };
// The value at `t` of a list of keys, eased from each to the next.
static float key(float t, std::initializer_list<K> keys) {
    const K* p = keys.begin();
    if (t <= p->t) return p->v;
    for (const K* q = p + 1; q != keys.end(); ++p, ++q)
        if (t < q->t) return mixf(p->v, q->v, smooth(p->t, q->t, t));
    return p->v;
}
static const float PI = 3.14159265f;

// Brush strokes: what is painted keeps them, inside its canvas or out of it.
static float noise2(float x, float y) {
    int ix = int(std::floor(x)), iy = int(std::floor(y));
    float fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx), fy = fy * fy * (3 - 2 * fy);
    return mixf(mixf(hash(ix, iy), hash(ix + 1, iy), fx), mixf(hash(ix, iy + 1), hash(ix + 1, iy + 1), fx), fy);
}
static float PX = 0, PY = 0;   // the strokes travel with what they are on
static C brushed(C c, float x, float y) {
    float u = x - PX, v = y - PY;
    float n = noise2((u + v * .4f) / 26, (v - u * .2f) / 7) - .5f + .6f * (noise2(u / 5, v / 5) - .5f);
    float k = 1 + .16f * n;
    return {c.r * k, c.g * k, c.b * k};
}
static void dab(float cx, float cy, float rx, float ry, C c, float a = 1, float soft = 1.2f) {
    if (rx < .5f || ry < .5f) return;
    paint(cx - rx - soft, cy - ry - soft, cx + rx + soft, cy + ry + soft, [=](float x, float y) {
        return (std::hypot((x - cx) / rx, (y - cy) / ry) - 1) * std::min(rx, ry);
    }, [=](float x, float y) { return brushed(c, x, y); }, a, soft);
}
static void stroke(float ax, float ay, float bx, float by, float ra, float rb, C c, float a = 1) {
    float r = std::max(ra, rb), dx = bx - ax, dy = by - ay, dd = std::max(dx * dx + dy * dy, 1e-4f);
    paint(std::min(ax, bx) - r, std::min(ay, by) - r, std::max(ax, bx) + r, std::max(ay, by) + r, [=](float x, float y) {
        float u = clamp01(((x - ax) * dx + (y - ay) * dy) / dd);
        return std::hypot(x - ax - dx * u, y - ay - dy * u) - mixf(ra, rb, u);
    }, [=](float x, float y) { return brushed(c, x, y); }, a);
}

// ---- The wall and the frames -----------------------------------------------------------------------------------
struct R { float x0, y0, x1, y1; };
static const R LADY{20, 470, 560, 1250}, CAKE{650, 660, 1062, 1180};
static const float EDGE = 44;

static void wall() {
    paint(0, 0, W, H, [](float, float) { return -1.f; }, [](float x, float y) {
        float u = std::fmod(x + 40, 120.f) - 60, v = std::fmod(y + (int((x + 40) / 120) % 2) * 80, 160.f) - 80;
        float damask = std::fabs(u) / 34 + std::fabs(v) / 58 < 1 ? .035f : 0;
        C c = mix(hex(0x7a2438), hex(0x561a30), y / H);
        return C{c.r + damask, c.g + damask * .4f, c.b + damask * .5f};
    });
    box(0, 1560, W, H, 0, hex(0x3b2530));
    box(0, 1548, W, 1576, 6, hex(0x8a5a48));
    for (int i = -6; i < 7; ++i) line(540 + i * 130, 1576, 540 + i * 330, H, 3, hex(0x281820));
}
static void window() {
    auto arch = [](float grow, C c) {
        dab(540, 250, 190 + grow, 170 + grow, c);
        box(350 - grow, 250, 730 + grow, 392 + grow, 4, c);
    };
    arch(22, hex(0x8a5a48));
    arch(0, hex(0x1d2f66));
    dab(626, 190, 56, 56, hex(0xfff0c0));
    dab(603, 174, 48, 48, hex(0x1d2f66));
    for (int i = 0; i < 16; ++i) oval(385 + 310 * hash(i, 21), 140 + 230 * hash(i, 22), 3.5f, 3.5f, hex(0xdfe8ff));
    line(540, 82, 540, 392, 8, hex(0x8a5a48));
    line(350, 262, 730, 262, 8, hex(0x8a5a48));
    box(320, 392, 760, 420, 8, hex(0xa06c54));
}
static void frameAround(R r) {
    box(r.x0 + 18, r.y0 + 30, r.x1 + 18, r.y1 + 30, 14, hex(0x14060c), .5f, 34);   // its shadow on the wall
    box(r.x0, r.y0, r.x1, r.y1, 14, hex(0xc99838));
    box(r.x0 + 8, r.y0 + 8, r.x1 - 8, r.y1 - 8, 10, hex(0xf0cc6c));
    box(r.x0 + 17, r.y0 + 17, r.x1 - 17, r.y1 - 17, 8, hex(0xa97a2c));
    for (float x = r.x0 + 30; x < r.x1 - 20; x += 34) oval(x, r.y0 + 30, 7, 7, hex(0xf6d888)), oval(x, r.y1 - 30, 7, 7, hex(0x6f4c1c));
    for (float y = r.y0 + 62; y < r.y1 - 45; y += 34) oval(r.x0 + 30, y, 7, 7, hex(0xf6d888)), oval(r.x1 - 30, y, 7, 7, hex(0x6f4c1c));
    for (float x : {r.x0 + 6, r.x1 - 6})
        for (float y : {r.y0 + 6, r.y1 - 6}) oval(x, y, 24, 24, hex(0xf0cc6c)), oval(x, y, 11, 11, hex(0xa97a2c));
}
static void canvas(R r, C top, C bottom) {
    paint(r.x0 + EDGE, r.y0 + EDGE, r.x1 - EDGE, r.y1 - EDGE, [](float, float) { return -1.f; }, [=](float x, float y) {
        float v = (y - r.y0) / (r.y1 - r.y0);
        float halo = std::exp(-(std::pow((x - (r.x0 + r.x1) / 2) / 150, 2.f) + std::pow((v - .35f) / .28f, 2.f)));
        C c = mix(top, bottom, v);
        return brushed(C{c.r + .1f * halo, c.g + .09f * halo, c.b + .05f * halo}, x, y);
    });
}

// ---- The cake --------------------------------------------------------------------------------------------------
static const float CX = 856, PLATE = 1062;
struct Bite { float t, x, y, r; };
// Each bite opens as her mouth closes on it: the finger first, then three mouthfuls.
static const Bite BITES[] = {{10.0f, 775, 860, 105}, {10.55f, 900, 900, 125}, {11.1f, 850, 1000, 150}};

static float eaten(float t, float x, float y) {
    float d = -1e9f;
    for (const Bite& b : BITES) {
        float r = b.r * smooth(b.t, b.t + .12f, t);
        d = std::max(d, r - std::hypot(x - b.x, y - b.y) + 9 * std::sin(std::atan2(y - b.y, x - b.x) * 11) - 9);
    }
    return d;
}
static void cake(float t) {
    PX = PY = 0;
    dab(CX, PLATE + 14, 150, 30, hex(0xaab4c8));
    dab(CX, PLATE + 6, 146, 26, hex(0xf2f4f8));
    auto body = [t](float x0, float y0, float x1, float y1, float r, C c) {
        float cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, hx = (x1 - x0) / 2, hy = (y1 - y0) / 2;
        paint(x0, y0, x1, y1, [=](float x, float y) {
            float qx = std::fabs(x - cx) - hx + r, qy = std::fabs(y - cy) - hy + r;
            float d = std::hypot(std::max(qx, 0.f), std::max(qy, 0.f)) + std::min(std::max(qx, qy), 0.f) - r;
            return std::max(d, eaten(t, x, y));
        }, [=](float x, float y) { return brushed(c, x, y); });
    };
    body(740, 870, 972, 1060, 22, hex(0xf29ab4));
    body(740, 940, 972, 962, 4, hex(0xfff2e0));
    body(740, 1005, 972, 1027, 4, hex(0xfff2e0));
    body(732, 848, 980, 905, 26, hex(0xfff6ee));
    for (int i = 0; i < 6; ++i) body(742 + i * 40, 880, 772 + i * 40, 922 + 26 * hash(i, 3), 15, hex(0xfff6ee));
    for (int i = 0; i < 5; ++i) body(752 + i * 45, 824, 790 + i * 45, 862, 18, hex(0xfffdf8));
    float swipe = smooth(5.05f, 5.3f, t) * (1 - smooth(9.95f, 10.05f, t));
    if (swipe > 0) {
        stroke(760, 866, 760 + 62 * swipe, 884, 15, 19, hex(0xf29ab4));
        stroke(760, 874, 760 + 62 * swipe, 892, 6, 8, hex(0xd8708c));
    }
    if (eaten(t, CX, 800) < -20) {
        stroke(CX + 4, 790, CX + 36, 738, 4, 4, hex(0x3c6a30));
        dab(CX, 804, 31, 31, hex(0xd81e44));
        dab(CX - 10, 794, 8, 8, hex(0xff9aa8));
    }
    // What is left: the stalk, and crumbs that spill over the frame.
    float left = smooth(11.1f, 11.35f, t);
    if (left > 0) {
        stroke(905, PLATE - 4, 950, PLATE - 24, 4, 4, hex(0x3c6a30), left);
        for (int i = 0; i < 46; ++i) {
            float x = 720 + 270 * hash(i, 11), y = i < 24 ? PLATE - 8 + 20 * hash(i, 12) : 1130 + 30 * hash(i, 12);
            float fall = smooth(10.6f + .6f * hash(i, 13), 11.1f + .6f * hash(i, 13), t);
            C c = i % 3 == 0 ? hex(0xfff2e0) : hex(0xf29ab4);
            if (fall > 0) dab(x, mixf(900, y, fall * fall), 5 + 7 * hash(i, 14), 4 + 5 * hash(i, 15), c);
        }
    }
}

// ---- The lady --------------------------------------------------------------------------------------------------
// Where her head is from where it hangs, where her reaching hand is, and what her face does.
struct Pose { float dx, dy, hx, hy, look, lid, open, chew, cream, tilt; };

static Pose pose(float t) {
    Pose p;
    //                 first sneak             second: the finger, the lick         third: face first                          fork
    p.dx = key(t, {{0, 46}, {1.55f, 60}, {1.85f, 0}, {3.75f, 0}, {4.6f, 185}, {5.2f, 190}, {5.7f, 40}, {6.05f, 45}, {6.3f, 0}, {8.75f, 0}, {9.55f, 420}, {9.95f, 490}, {10.25f, 450}, {10.5f, 560}, {10.8f, 520}, {11.05f, 555}, {11.45f, 540}, {11.85f, 0}, {19.1f, 0}, {19.7f, 40}, {20.3f, 0}});
    p.dy = key(t, {{0, 8}, {1.55f, 8}, {1.85f, 0}, {3.75f, 0}, {4.6f, 40}, {5.2f, 45}, {5.7f, 6}, {6.3f, 0}, {8.75f, 0}, {9.55f, 110}, {9.95f, 140}, {10.25f, 80}, {10.5f, 185}, {10.8f, 130}, {11.05f, 240}, {11.45f, 200}, {11.85f, 0}});
    p.hx = key(t, {{0, 625}, {.7f, 668}, {1.45f, 712}, {1.85f, 300}, {3.75f, 300}, {4.55f, 750}, {4.95f, 772}, {5.15f, 808}, {5.65f, 408}, {6.05f, 415}, {6.3f, 440}, {8.75f, 440}, {8.95f, 320}, {11.45f, 330}, {11.85f, 300}, {18.75f, 300}, {19.25f, 578}, {19.45f, 578}, {19.95f, 415}});
    p.hy = key(t, {{0, 905}, {.7f, 880}, {1.45f, 872}, {1.85f, 1140}, {3.75f, 1140}, {4.55f, 890}, {4.95f, 872}, {5.15f, 900}, {5.65f, 902}, {6.05f, 905}, {6.3f, 950}, {8.75f, 950}, {8.95f, 1130}, {11.45f, 1130}, {11.85f, 1140}, {18.75f, 1140}, {19.25f, 870}, {19.45f, 870}, {19.95f, 930}});
    p.look = key(t, {{0, 1}, {1.85f, 1}, {2.55f, 1}, {2.7f, 0}, {3.5f, 0}, {3.7f, 1}, {5.6f, -.2f}, {6.25f, 1}, {6.9f, 1}, {7.05f, 0}, {8.55f, 0}, {8.7f, 1}, {11.6f, 1}, {11.9f, 0}, {13.3f, 0}, {13.45f, .9f}, {13.9f, .9f}, {14.05f, 0}, {17.1f, 0}, {17.3f, 1}, {17.9f, 0}, {18.6f, 1}, {19.9f, 1}, {20.1f, 0}});
    p.lid = key(t, {{0, 0}, {5.4f, 0}, {5.65f, .9f}, {5.95f, .9f}, {6.1f, .1f}, {20.25f, .1f}, {20.4f, .1f}});
    p.open = key(t, {{0, .15f}, {1.85f, 0}, {4.6f, .2f}, {5.5f, .55f}, {5.75f, 0}, {9.6f, 0}, {9.8f, 1}, {10.0f, .15f}, {10.3f, 1}, {10.55f, .15f}, {10.85f, 1}, {11.1f, .15f}, {11.5f, 0}});
    p.chew = smooth(11.9f, 12.1f, t) * (1 - smooth(12.5f, 12.7f, t)) + smooth(14.6f, 14.8f, t) * (1 - smooth(15.0f, 15.2f, t));
    p.cream = smooth(5.6f, 5.8f, t) * .45f + smooth(10.0f, 10.2f, t) * .55f;
    p.tilt = key(t, {{0, .1f}, {1.85f, 0}, {3.75f, 0}, {4.6f, .25f}, {6.0f, 0}, {8.75f, 0}, {9.8f, .45f}, {11.45f, .35f}, {11.85f, 0}});
    return p;
}

static void hand(float x, float y, float dirx, float diry, C skin) {
    float n = std::max(1.f, std::hypot(dirx, diry));
    dirx /= n, diry /= n;
    stroke(x - dirx * 16, y - diry * 16, x + dirx * 10, y + diry * 10, 37, 42, skin);
    for (int i = -1; i <= 2; ++i) {
        float a = i * .34f - .16f, c = std::cos(a), s = std::sin(a);
        float ex = dirx * c - diry * s, ey = dirx * s + diry * c, len = i == -1 ? 96 : 82;
        stroke(x + ex * 14, y + ey * 14, x + ex * len, y + ey * len, 16, 11, skin);
    }
}

// A small fork, `ang` radians from standing tines up, about its middle.
static void fork(float x, float y, float ang, float s) {
    float ux = std::sin(ang), uy = -std::cos(ang), vx = -uy, vy = ux;
    auto at = [&](float along, float side, float& px, float& py) { px = x + ux * along * s + vx * side * s, py = y + uy * along * s + vy * side * s; };
    auto seg = [&](float a0, float s0, float a1, float s1, float r0, float r1, C c) {
        float ax, ay, bx, by;
        at(a0, s0, ax, ay), at(a1, s1, bx, by);
        limb(ax, ay, bx, by, r0 * s, r1 * s, c);
    };
    for (int pass = 0; pass < 2; ++pass) {
        C c = pass ? hex(0xe9eef6) : hex(0x2a2430);
        float g = pass ? 0 : 3.5f;
        seg(-95, 0, 5, 0, 13 + g, 7 + g, c);
        seg(8, -24, 8, 24, 9 + g, 9 + g, c);
        for (float k : {-24.f, -8.f, 8.f, 24.f}) seg(10, k, 78, k, 6 + g, 4 + g, c);
    }
}

static void lady(float t) {
    Pose p = pose(t);
    C skin = hex(0xeac4a8), shade = hex(0xc8947e), dress = hex(0x1f4a40), ink = hex(0x2a1a22), ruff = hex(0xf4efe2);
    float out = clamp01(p.dx / 140);
    // Her shadow on the wall says she has left the paint.
    if (out > 0) {
        stroke(400 + p.dx * .4f, 1010 + p.dy, p.hx + 14, p.hy + 40, 40, 26, hex(0x1a0810), .28f * clamp01((p.hx - 540) / 100));
        oval(290 + p.dx + 36, 790 + p.dy + 46, 105, 125, hex(0x1a0810), .3f * clamp01((p.dx - 250) / 100), 30);
    }
    clip(LADY.x0 + EDGE, 0, W, LADY.y1 - EDGE);
    float bx = 290 + p.dx * .3f, hx = 290 + p.dx, hy = 760 + p.dy;
    PX = bx - 290, PY = 0;
    stroke(bx, 1070, bx, 1230, 120, 190, dress);                      // bodice
    stroke(bx - 8, 1030 + p.dy * .3f, hx - 8, hy + 150, 100, 62, dress);   // and as far after her head as it must go
    for (int i = 0; i < 4; ++i) dab(bx, 1045 + i * 42, 11, 11, hex(0xe6bc58));
    // The arm that stays.
    stroke(bx - 105, 1020, bx - 150, 1120, 46, 34, dress);
    float grip = smooth(170, 420, p.dx);
    float ox = mixf(bx - 22, 500, grip), oy = mixf(1146, 1180, grip);
    stroke(bx - 150, 1120, ox - 13, oy - 1, 34, 26, dress);
    hand(ox, oy, mixf(1, .3f, grip), mixf(.05f, 1, grip), skin);
    // Head and hair.
    PX = p.dx, PY = p.dy;
    float tx = std::sin(p.tilt), ty = std::cos(p.tilt);
    auto at = [&](float x, float y, float& px, float& py) { px = hx + x * ty - y * tx, py = hy + x * tx + y * ty; };
    auto spot = [&](float x, float y, float rx, float ry, C c, float a = 1) { float px, py; at(x, y, px, py); dab(px, py, rx, ry, c, a); };
    auto mark = [&](float x0, float y0, float x1, float y1, float r, C c) { float ax, ay, cx, cy; at(x0, y0, ax, ay); at(x1, y1, cx, cy); stroke(ax, ay, cx, cy, r, r, c); };
    C hair = hex(0x8d86a4);
    spot(0, -175, 66, 62, hair);
    spot(0, -122, 84, 58, hair);
    spot(0, -30, 118, 112, hair);
    spot(52, -188, 13, 13, hex(0xfdf6ea));
    mark(8, -158, 44, -182, 5, hex(0xe6bc58));
    spot(0, 8, 92, 116, skin);
    spot(-92, 40, 10, 16, hex(0xfdf6ea)), spot(92, 40, 10, 16, hex(0xfdf6ea));
    spot(0, -86, 74, 26, hair);
    float puff = p.chew * std::fabs(std::sin(t * 14));
    for (float s : {-1.f, 1.f}) spot(s * 52, 42, 24 + 12 * p.chew, 17 + 9 * puff, hex(0xe0807c), .5f);
    // The fork on its nail surprises her, and once it is in her hand she is pleased: it is a gift, not a charge.
    float rise = smooth(17.25f, 17.55f, t), soft = smooth(19.35f, 19.75f, t);
    for (float s : {-1.f, 1.f}) {
        spot(s * 36, -18, 24, 17, hex(0xfbf6ee));
        spot(s * 36 + 11 * p.look, -16 + 3 * p.look, 10, 11, ink);
        spot(s * 36 + 11 * p.look - 3, -20, 3, 3, hex(0xffffff));
        float lid = -33 + 30 * p.lid;
        mark(s * 36 - 25, lid, s * 36 + 25, lid, 6, shade);
        mark(s * 62, -58 - 10 * rise, s * 16, -44 - 28 * rise, 7, ink);   // the brows, stern until then
    }
    mark(-2, -14, 8, 34, 8, shade);
    spot(4, 38, 15, 10, shade);
    if (p.open > .1f) {
        spot(0, 74 + 8 * p.open, 20 + 24 * p.open, 8 + 34 * p.open, ink);
        spot(0, 88 + 22 * p.open, 18 * p.open, 10 * p.open, hex(0xc0505c));
    } else {
        float w = p.chew * 6 * std::sin(t * 14);
        float corner = 80 + w - 4 * soft, middle = 72 - w + 30 * soft, wide = 22 + 20 * soft;   // below the cream
        // A frown is two straight strokes, and the smile rounds them out.
        auto lip = [&](float u) { return corner + (middle - corner) * mixf(1 - std::fabs(u), 1 - u * u, soft); };
        for (int i = -4; i < 4; ++i) mark(wide * i / 4.f, lip(i / 4.f), wide * (i + 1) / 4.f, lip((i + 1) / 4.f), 6, hex(0xa8404e));
    }
    if (p.cream > .01f) {
        spot(0, 60, 40 * p.cream, 15 * p.cream, hex(0xffffff));
        spot(36, 70, 22 * p.cream, 20 * p.cream, hex(0xffffff));
        spot(-28, 56, 15 * p.cream, 13 * p.cream, hex(0xffffff));
        spot(38, 92, 10 * p.cream, 14 * p.cream, hex(0xffffff));
    }
    // The ruff goes where the head goes.
    for (int i = 0; i < 17; ++i) {
        float a = i / 17.f * 2 * PI;
        float x = std::cos(a) * 112, y = 148 + std::sin(a) * 34;
        if (y > 134) spot(x, y, 34, 30, i % 2 ? ruff : hex(0xd8d2c8));
    }
    for (int i = -4; i <= 4; ++i) spot(i * 25, 160 - std::abs(i) * 4, 22, 24, i % 2 ? hex(0xd8d2c8) : ruff);
    // The arm that wants cake.
    PX = p.dx * .5f, PY = 0;
    float sx = bx + 105, sy = 1015 + p.dy * .4f;
    float reach = std::hypot(p.hx - sx, p.hy - sy);
    float mx = (sx + p.hx) / 2 + 20 * (1 - out), my = (sy + p.hy) / 2 + std::max(0.f, 330 - reach) * .45f + 30;
    float ux = p.hx - mx, uy = p.hy - my, n = std::max(1.f, std::hypot(ux, uy));
    ux /= n, uy /= n;
    clip(LADY.x0 + EDGE, 0, W, p.hx > 520 || p.hy < 1100 ? H : LADY.y1 - EDGE);
    stroke(sx, sy, mx, my, 62, 46, dress);
    stroke(mx, my, p.hx - ux * 34, p.hy - uy * 34, 46, 32, dress);
    stroke(p.hx - ux * 56, p.hy - uy * 56, p.hx - ux * 30, p.hy - uy * 30, 30, 36, ruff);
    float rest = clamp01((p.hy - 1060) / 70) * clamp01((360 - p.hx) / 40);
    float wig = (1 - smooth(1.4f, 1.6f, t)) * .22f * std::sin(t * 13);
    hand(p.hx, p.hy, mixf(ux - uy * wig, -1, rest), mixf(uy + ux * wig, .05f, rest), skin);
    float dip = smooth(5.1f, 5.2f, t) * (1 - smooth(5.65f, 5.8f, t));
    if (dip > 0) dab(p.hx + ux * 70, p.hy + uy * 70, 24 * dip, 22 * dip, hex(0xfffaf2));
    clip();
}

// ---- The night and the flashlight ------------------------------------------------------------------------------
struct Beam { float x, y, r; };
static Beam beam(float t) {
    Beam b = {key(t, {{0, 40}, {1.25f, 60}, {1.85f, 290}, {3.35f, 290}, {3.95f, 40}, {5.75f, 60}, {6.25f, 360}, {7.3f, 290}, {8.35f, 320}, {8.95f, 40}, {11.35f, 60}, {11.9f, 290}, {12.6f, 290}, {13.2f, 300}, {13.8f, 856}, {14.8f, 856}, {15.4f, 310}, {16.2f, 330}, {17.0f, 605}, {18.3f, 540}, {18.9f, 960}, {19.8f, 920}, {20.4f, 310}}),
            key(t, {{0, 1760}, {1.25f, 1750}, {1.85f, 850}, {3.35f, 850}, {3.95f, 1770}, {5.75f, 1750}, {6.25f, 820}, {8.35f, 830}, {8.95f, 1770}, {11.35f, 1750}, {11.9f, 830}, {12.6f, 830}, {13.2f, 835}, {13.8f, 1040}, {14.8f, 1040}, {15.4f, 835}, {16.2f, 860}, {17.0f, 880}, {18.3f, 880}, {18.9f, 1730}, {19.8f, 1750}, {20.4f, 850}}),
            key(t, {{0, 250}, {1.85f, 330}, {6.25f, 330}, {7.6f, 250}, {8.35f, 250}, {8.95f, 250}, {11.9f, 330}, {12.6f, 330}, {13.2f, 150}, {13.8f, 230}, {14.8f, 230}, {15.4f, 170}, {16.2f, 280}, {17.0f, 300}, {20.4f, 430}})};
    b.x += 6 * std::sin(t * 2.7f), b.y += 5 * std::sin(t * 3.9f);   // no hand holds a light still
    return b;
}

static void night(Beam b) {
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int sx = 0; sx < W; ++sx) {
            float x = wld(float(sx), FX), wy = wld(float(y), FY);
            float flat = 1 + 1.6f * smooth(1100, 1600, b.y);
            float d = std::hypot(x - b.x, (wy - b.y) * flat) / b.r;
            float lit = 1 - smooth(.78f, 1.12f, d), ring = std::exp(-std::pow((d - .9f) / .07f, 2.f)) * .06f;
            float moon = .12f * std::exp(-std::pow((x + wy * .55f - 1100) / 330.f, 2.f));
            C& p = img[size_t(y) * W + sx];
            p = {p.r * mixf(.50f + moon, 1.18f, lit) + ring, p.g * mixf(.57f + moon, 1.10f, lit) + ring,
                 p.b * mixf(.90f + moon, .98f, lit) + ring * .5f};
        }
}

// ---- The guard -------------------------------------------------------------------------------------------------
static void cone(float ax, float ay, Beam b) {
    float dx = b.x - ax, dy = b.y - ay, len = std::max(1.f, std::hypot(dx, dy));
    float ux = dx / len, uy = dy / len;
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int sx = 0; sx < W; ++sx) {
            float x = wld(float(sx), FX), wy = wld(float(y), FY);
            float along = (x - ax) * ux + (wy - ay) * uy;
            if (along <= 0 || along >= len) continue;
            float across = std::fabs((x - ax) * -uy + (wy - ay) * ux), half = 16 + (b.r * .85f - 16) * along / len;
            float k = (1 - smooth(.55f, 1.f, across / half)) * .13f * (1 - .7f * along / len);
            C& p = img[size_t(y) * W + sx];
            p = {p.r + k, p.g + k * .9f, p.b + k * .6f};
        }
}

struct Guard { float x, y, headX, headY, eyeX, eyeY, open, brow, smile; };
static Guard guard(float t) {
    Guard g;
    g.x = key(t, {{15.7f, 820}, {16.9f, 790}, {17.5f, 790}, {18.3f, 820}});
    g.y = key(t, {{15.9f, 0}, {16.8f, -250}, {17.45f, -250}, {18.3f, 0}});
    // Content over his lunch, then up, and each look longer than the last.
    float up = key(t, {{1.2f, 0}, {1.65f, 1}, {3.25f, 1}, {3.8f, 0}, {5.7f, 0}, {6.1f, 1}, {8.3f, 1}, {8.85f, 0}, {11.3f, 0}, {11.75f, 1}, {18.3f, 1}, {18.8f, 0}, {20.05f, 0}, {20.45f, 1}});
    float lean = key(t, {{6.9f, 0}, {7.5f, 1}, {8.3f, 1}, {8.8f, 0}, {12.9f, 0}, {13.5f, 1}, {15.5f, 1}, {16.0f, 0}});
    g.headX = -20 * up - 46 * lean;
    g.headY = 24 * (1 - up) - 40 * lean;
    g.eyeX = up * key(t, {{13.3f, -1}, {13.6f, .1f}, {14.9f, .1f}, {15.2f, -1}});
    g.eyeY = mixf(1, -1, up);
    g.open = mixf(.12f, 1, up) * key(t, {{2.4f, 1}, {2.6f, .65f}, {3.6f, 1}, {7.2f, 1}, {7.5f, .5f}, {8.6f, 1}, {12.3f, 1}, {12.6f, .5f}, {13.3f, .5f}, {13.7f, 1.2f}, {15.4f, .7f}, {16.0f, 1}});
    g.brow = key(t, {{1.4f, 0}, {1.7f, .6f}, {3.5f, 0}, {5.9f, 0}, {6.2f, 1}, {8.6f, 0}, {11.7f, .6f}, {13.6f, 1.2f}, {15.6f, .3f}, {18.4f, .8f}});
    g.smile = std::max(1 - up, smooth(15.6f, 16.0f, t));
    g.brow += .8f * smooth(20.4f, 20.6f, t);
    return g;
}

static void drawGuard(float t, Beam b) {
    Guard g = guard(t);
    C coat = hex(0x2c4478), dark = hex(0x1d2c52), skin = hex(0xd99a74), ink = hex(0x241a26), white = hex(0xf2f2f2), brass = hex(0xe6bc58);
    float x = g.x, y = g.y + 5 * std::sin(t * 2.4f);
    float munch = (1 - std::min(1.f, g.open)) * std::fabs(std::sin(t * 7.5f));
    // Stool, legs.
    box(720, 1800, 930, 1836, 12, hex(0x6a4230));
    for (float lx : {740.f, 905.f}) line(lx, 1830, lx, 1920, 16, hex(0x4a2c20));
    float stand = clamp01(-y / 250);
    for (float s : {-1.f, 1.f}) {
        float kx = x + s * mixf(120, 62, stand), ky = mixf(1810, 1750, stand);
        limb(x + s * 60, 1750 + y, kx, ky, 56, 46, dark);
        limb(kx, ky, x + s * mixf(125, 66, stand), 1940, 46, 36, dark);
    }
    limb(x, 1590 + y, x, 1740 + y, 150, 112, coat);
    line(x, 1540 + y, x, 1830 + y, 5, dark);
    for (int i = 0; i < 3; ++i) oval(x + 24, 1590 + i * 60 + y, 12, 12, brass);
    oval(x - 80, 1575 + y, 22, 26, brass);
    // Head.
    float hx = x + g.headX, hy = 1400 + y + g.headY;
    box(hx - 40, hy + 80, hx + 40, hy + 140, 20, skin);
    oval(hx, hy, 112, 118, skin);
    for (float s : {-1.f, 1.f}) oval(hx + s * 112, hy + 12, 24, 30, skin);
    for (float s : {-1.f, 1.f}) {
        float ex = hx + s * 43 + g.eyeX * 9, ey = hy + 2 + g.eyeY * 5;
        if (g.open > .25f) {
            oval(ex, ey, 26, 24 * std::min(1.25f, g.open), white);
            oval(ex + g.eyeX * 12, ey + g.eyeY * 9 * std::min(1.f, g.open), 11, 12 * std::min(1.f, g.open), ink);
        } else
            line(ex - 24, ey, ex, ey + 10, 6, ink), line(ex, ey + 10, ex + 24, ey, 6, ink);
        float lift = g.brow * (s < 0 ? 30 : 10);
        line(ex - 30, hy - 36 - lift + s * 4, ex + 30, hy - 36 - lift - s * 4, 9, hex(0x5a4038));
    }
    oval(hx + g.eyeX * 12, hy + 38 + g.eyeY * 6, 25, 22, hex(0xc47e62));
    float mx = hx + g.eyeX * 8, my = hy + 66 + g.eyeY * 4 + 9 * munch;
    if (g.smile > .5f) line(mx - 26, my + 18, mx, my + 28, 6, ink), line(mx, my + 28, mx + 26, my + 18, 6, ink);
    for (float s : {-1.f, 1.f}) limb(mx, my, mx + s * 68, my + 14 - 18 * g.smile, 20, 7, hex(0x5a4038));
    // Cap.
    box(hx - 118, hy - 128, hx + 118, hy - 62, 36, coat);
    box(hx - 126, hy - 78, hx + 126, hy - 50, 14, dark);
    oval(hx + g.eyeX * 26, hy - 52, 96, 17, ink);
    oval(hx, hy - 96, 19, 22, brass);
    // Lunch box, on his knees at the left, the fork standing in it from the first frame.
    float take = smooth(15.55f, 15.95f, t), hang = smooth(16.0f, 16.95f, t);
    if (take <= 0) fork(560, 1475 + 3 * std::sin(t * 3), -.16f, 1.05f);
    box(430, 1520, 660, 1670, 30, hex(0xd8483c));
    box(430, 1520, 660, 1560, 16, hex(0xf06a50));
    line(500, 1570, 590, 1570, 7, hex(0x8a2a24));
    box(520, 1588, 570, 1628, 8, brass);
    limb(x - 130, 1580 + y, x - 190, mixf(1680, 1620, stand) + y * .6f, 52, 38, coat);
    // The hand with the fork: in the box, then up to the nail beside her frame, and back without it.
    float fx = 0, fy = 0;
    if (take > 0) {
        fx = mixf(560, 605, hang), fy = mixf(mixf(1475, 1400, take), 900, hang);
        float back = smooth(17.35f, 18.2f, t);
        float ax = mixf(mixf(x - 190, fx + 6, take), x - 190, back), ay = mixf(mixf(1560, fy + 78, take), 1680, back);
        limb(x - 130, 1580 + y, mixf(x - 130, ax, .5f) - 50, mixf(1580 + y, ay, .5f) + 60, 52, 38, coat);
        limb(mixf(x - 130, ax, .5f) - 50, mixf(1580 + y, ay, .5f) + 60, ax, ay, 38, 26, coat);
        oval(ax, ay, 36, 36, skin);
    } else {
        limb(x - 190, 1680, 645, 1590, 38, 26, coat);
        oval(645, 1590, 36, 34, skin);
    }
    // The flashlight.
    float gx = x + 165, gy = 1620 + y * .8f;
    float dx = b.x - gx, dy = b.y - gy, n = std::max(1.f, std::hypot(dx, dy));
    dx /= n, dy /= n;
    cone(gx + dx * 80, gy + dy * 80, b);
    limb(x + 125, 1570 + y, x + 195, 1690 + y * .8f, 52, 36, coat);
    limb(x + 195, 1690 + y * .8f, gx, gy, 36, 28, coat);
    limb(gx - dx * 45, gy - dy * 45, gx + dx * 55, gy + dy * 55, 24, 24, hex(0x8a90a8));
    limb(gx + dx * 55, gy + dy * 55, gx + dx * 82, gy + dy * 82, 28, 38, hex(0xb8bed4));
    oval(gx + dx * 86, gy + dy * 86, 13, 13, hex(0xfff0b0));
    glow(gx + dx * 92, gy + dy * 92, 30, hex(0xffe8a0), .45f);
    oval(gx, gy, 36, 36, skin);
}

static void frame(float t) {
    // Close on the arm until the light comes, and closer to the cake while she eats it.
    float intro = 1 - smooth(1.15f, 2.2f, t), feast = smooth(9.0f, 9.9f, t) * (1 - smooth(11.45f, 11.9f, t));
    ZOOM = 1 + .39f * intro * (1 - .06f * t) + .16f * feast;
    FX = intro > 0 ? 672.f : 720.f, FY = intro > 0 ? 850.f : 960.f;
    wall();
    window();
    // The nail, waiting.
    oval(605, 800, 9, 9, hex(0xd8c8a0));
    frameAround(LADY);
    frameAround(CAKE);
    canvas(LADY, hex(0x6a5030), hex(0x33241c));
    canvas(CAKE, hex(0x2f7078), hex(0x1a3440));
    clip(CAKE.x0 + EDGE, CAKE.y0 + EDGE, CAKE.x1 - EDGE, CAKE.y1 - EDGE);
    box(CAKE.x0, 1072, CAKE.x1, CAKE.y1, 0, hex(0x8a3a44));
    clip();
    cake(t);
    lady(t);
    // Once hung, the fork stays on the nail until her hand has it.
    float taken = smooth(19.3f, 19.45f, t);
    if (t >= 16.95f) {
        Pose p = pose(t);
        fork(mixf(605, p.hx + 10, taken), mixf(900, p.hy - 30, taken), mixf(0, -.3f, taken), 1.05f);
    }
    Beam b = beam(t);
    night(b);
    if (t >= 15.55f && t < 16.95f) {
        float take = smooth(15.55f, 15.95f, t), hang = smooth(16.0f, 16.95f, t);
        drawGuard(t, b);
        fork(mixf(560, 605, hang), mixf(mixf(1475, 1400, take), 900, hang), mixf(-.16f, 0, hang), 1.05f);
    } else
        drawGuard(t, b);
}
int main(int argc, char** argv) {
    int first = argc > 1 ? std::atoi(argv[1]) : 0, count = argc > 2 ? std::atoi(argv[2]) : 1;
    std::vector<unsigned char> out(size_t(W) * H * 3);
    for (int f = first; f < first + count; ++f) {
        frame(f / 30.f);
        for (size_t i = 0; i < img.size(); ++i) {
            float n = (hash(int(i), 7) - .5f) / 200;   // a fixed grain, against banding
            out[i * 3] = (unsigned char)(clamp01(img[i].r + n) * 255);
            out[i * 3 + 1] = (unsigned char)(clamp01(img[i].g + n) * 255);
            out[i * 3 + 2] = (unsigned char)(clamp01(img[i].b + n) * 255);
        }
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
}
