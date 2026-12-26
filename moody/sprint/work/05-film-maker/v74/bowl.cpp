// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V74, "The goldfish and the paw": a goldfish wants the sea outside the window, its bowl stands far down a long table,
// and at night a paw comes over the edge. It does not go in: it pushes the bowl toward the window, a claw mark per
// push, until the two of them sit looking at the water. Staged in the manner of C++ 3D Styles (petergpt and
// contributors, MIT): every shape and movement is this file.
//
// The picture is distance shapes painted back to front in world coordinates, under one camera. The room, window,
// sea, and table come first; a copy of them is what the water bends; then the fish inside the glass, the glass, and
// the cat. Every pose is a list of keys over time, so a frame is a function of its time alone and nothing appears
// without a move that brings it.
//
// `bowl FIRST COUNT` writes raw RGB frames of 1080x1920 at 30 fps.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <utility>
#include <vector>

static const int W = 1080, H = 1920;
static const float PI = 3.14159265f;
struct C { float r, g, b; };
static C hex(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }
static C mul(C a, float k) { return {a.r * k, a.g * k, a.b * k}; }
static float mixf(float a, float b, float t) { return a + (b - a) * t; }
static float clamp01(float v) { return v < 0 ? 0 : v > 1 ? 1 : v; }
static float smooth(float a, float b, float v) { float t = clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }
static float pulse(float a, float b, float c, float d, float t) { return smooth(a, b, t) * (1 - smooth(c, d, t)); }
static float hash(int a, int b = 0) {
    unsigned h = unsigned(a) * 374761393u + unsigned(b) * 668265263u;
    h = (h ^ (h >> 13)) * 1103515245u;
    return float((h ^ (h >> 16)) & 0xffff) / 65535.f;
}
static float noise2(float x, float y) {
    int ix = int(std::floor(x)), iy = int(std::floor(y));
    float fx = x - ix, fy = y - iy;
    fx = fx * fx * (3 - 2 * fx), fy = fy * fy * (3 - 2 * fy);
    return mixf(mixf(hash(ix, iy), hash(ix + 1, iy), fx), mixf(hash(ix, iy + 1), hash(ix + 1, iy + 1), fx), fy);
}
struct K { float t, v; };
// The value at `t` of a list of keys, eased from each to the next.
static float key(float t, std::initializer_list<K> keys) {
    const K* p = keys.begin();
    if (t <= p->t) return p->v;
    for (const K* q = p + 1; q != keys.end(); ++p, ++q)
        if (t < q->t) return mixf(p->v, q->v, smooth(p->t, q->t, t));
    return p->v;
}

// ---- Painting --------------------------------------------------------------------------------------------------
static std::vector<C> img(size_t(W) * H), behind(size_t(W) * H);
// World to screen: screen = a * local + t.
struct Xf { float a, b, c, d, x, y; };
static Xf CAM{1, 0, 0, 1, 0, 0};
static Xf XF{1, 0, 0, 1, 0, 0};
static Xf then(Xf p, Xf q) {   // q applied first, then p
    return {p.a * q.a + p.b * q.c, p.a * q.b + p.b * q.d, p.c * q.a + p.d * q.c, p.c * q.b + p.d * q.d,
            p.a * q.x + p.b * q.y + p.x, p.c * q.x + p.d * q.y + p.y};
}
static Xf place(float x, float y, float angle, float sx, float sy) {
    float c = std::cos(angle), s = std::sin(angle);
    return {c * sx, -s * sy, s * sx, c * sy, x, y};
}
static void world() { XF = CAM; }
static void local(float x, float y, float angle, float sx, float sy) { XF = then(CAM, place(x, y, angle, sx, sy)); }

// Paints where the distance function, in local units, is negative; `shade` sees local coordinates.
template <typename D, typename S>
static void paint(float x0, float y0, float x1, float y1, D dist, S shade, float alpha = 1, float soft = 1.3f) {
    if (alpha <= 0) return;
    float det = XF.a * XF.d - XF.b * XF.c;
    if (std::fabs(det) < 1e-4f) return;
    float scale = std::sqrt(std::fabs(det));
    float lox = 1e9f, loy = 1e9f, hix = -1e9f, hiy = -1e9f;
    for (float px : {x0, x1})
        for (float py : {y0, y1}) {
            float sx = XF.a * px + XF.b * py + XF.x, sy = XF.c * px + XF.d * py + XF.y;
            lox = std::min(lox, sx), hix = std::max(hix, sx), loy = std::min(loy, sy), hiy = std::max(hiy, sy);
        }
    int ax = std::max(0, int(lox - soft - 1)), bx = std::min(W, int(hix + soft + 2));
    int ay = std::max(0, int(loy - soft - 1)), by = std::min(H, int(hiy + soft + 2));
    float ia = XF.d / det, ib = -XF.b / det, ic = -XF.c / det, id = XF.a / det;
#pragma omp parallel for schedule(static) if ((bx - ax) * (by - ay) > 30000)
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float dx = x + .5f - XF.x, dy = y + .5f - XF.y;
            float u = ia * dx + ib * dy, v = ic * dx + id * dy;
            float a = clamp01(.5f - dist(u, v) * scale / soft) * alpha;
            if (a > 0) {
                C& p = img[size_t(y) * W + x];
                p = mix(p, shade(u, v), a);
            }
        }
}
static float sdOval(float x, float y, float cx, float cy, float rx, float ry) {
    float k0 = std::hypot((x - cx) / rx, (y - cy) / ry), k1 = std::hypot((x - cx) / (rx * rx), (y - cy) / (ry * ry));
    return k1 < 1e-9f ? -std::min(rx, ry) : k0 * (k0 - 1) / k1;
}
static float sdLimb(float x, float y, float ax, float ay, float bx, float by, float ra, float rb) {
    float dx = bx - ax, dy = by - ay, u = clamp01(((x - ax) * dx + (y - ay) * dy) / std::max(dx * dx + dy * dy, 1e-4f));
    return std::hypot(x - ax - dx * u, y - ay - dy * u) - mixf(ra, rb, u);
}
static float blend(float a, float b, float k) {
    float h = clamp01(.5f + .5f * (b - a) / k);
    return mixf(b, a, h) - k * h * (1 - h);
}
static auto flat(C c) { return [c](float, float) { return c; }; }
static void oval(float cx, float cy, float rx, float ry, C c, float a = 1, float soft = 1.3f) {
    if (rx < .4f || ry < .4f) return;
    paint(cx - rx - soft, cy - ry - soft, cx + rx + soft, cy + ry + soft,
          [=](float x, float y) { return sdOval(x, y, cx, cy, rx, ry); }, flat(c), a, soft);
}
static void limb(float ax, float ay, float bx, float by, float ra, float rb, C c, float a = 1, float soft = 1.3f) {
    float r = std::max(ra, rb) + soft;
    paint(std::min(ax, bx) - r, std::min(ay, by) - r, std::max(ax, bx) + r, std::max(ay, by) + r,
          [=](float x, float y) { return sdLimb(x, y, ax, ay, bx, by, ra, rb); }, flat(c), a, soft);
}
static void rect(float x0, float y0, float x1, float y1, C c, float a = 1, float soft = 1.3f) {
    paint(x0 - soft, y0 - soft, x1 + soft, y1 + soft,
          [=](float x, float y) { return std::max({x0 - x, x - x1, y0 - y, y - y1}); }, flat(c), a, soft);
}
// A solid with volume: dark base, a soft lift toward the moon, and a thin bright edge on the moon's side.
template <typename D, typename T>
static void solid(float x0, float y0, float x1, float y1, D dist, T tone, C rim, float lx = 14, float ly = -18, float a = 1) {
    paint(x0, y0, x1, y1, dist, [=](float x, float y) {
        C c = tone(x, y);
        float lift = smooth(-60, 14, dist(x + lx * 3, y + ly * 3));
        c = mix(c, rim, .28f * lift);
        c = mix(c, rim, .75f * smooth(-3, 3, dist(x + lx * .65f, y + ly * .65f)));
        return c;
    }, a);
}
// Added light, falling off from a center.
static void glow(float cx, float cy, float r, C c, float amount) {
    if (amount <= 0) return;
    float scale = std::sqrt(std::fabs(XF.a * XF.d - XF.b * XF.c));
    float sx = XF.a * cx + XF.b * cy + XF.x, sy = XF.c * cx + XF.d * cy + XF.y;
    r *= scale;
    int ax = std::max(0, int(sx - r * 2)), bx = std::min(W, int(sx + r * 2));
    int ay = std::max(0, int(sy - r * 2)), by = std::min(H, int(sy + r * 2));
#pragma omp parallel for
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float d = ((x - sx) * (x - sx) + (y - sy) * (y - sy)) / (r * r);
            float k = std::max(0.f, std::exp(-d * 1.6f) - .002f) * amount;
            C& p = img[size_t(y) * W + x];
            p = {p.r + c.r * k * (1 - p.r * .6f), p.g + c.g * k * (1 - p.g * .6f), p.b + c.b * k * (1 - p.b * .6f)};
        }
}

// ---- The story's clock -----------------------------------------------------------------------------------------
static const float PUSH[5] = {3.0f, 9.4f, 11.4f, 12.7f, 14.0f};
static const float STEP[6] = {.10f, .24f, .42f, .60f, .78f, 1.0f};
// How far up the table the bowl has come.
static float along(float t) {
    float s = STEP[0];
    for (int i = 0; i < 5; ++i) {
        float u = clamp01((t - PUSH[i]) / (i == 4 ? 1.1f : .55f));
        s += (STEP[i + 1] - STEP[i]) * (1 - (1 - u) * (1 - u) * (1 - u));
    }
    return s;
}
struct Spot { float x, y, k; };   // the foot of the bowl, and its size with the distance
static Spot spot(float s) { return {mixf(520, 645, s), mixf(1450, 1012, s), mixf(1.04f, .76f, s)}; }
static const float RAD = 268;
// The days that pass between the pushes, as daylight from 0 to 1.
static float day(float t) {
    return std::max({pulse(5.9f, 6.45f, 6.55f, 7.1f, t), .7f * pulse(10.1f, 10.4f, 10.45f, 10.8f, t),
                     .7f * pulse(11.95f, 12.15f, 12.2f, 12.45f, t), .7f * pulse(13.25f, 13.45f, 13.5f, 13.75f, t)});
}
// How often the water has been shaken, and how hard it still moves.
static float shake(float t) {
    float s = 0;
    for (int i = 0; i < 5; ++i) {
        float u = t - PUSH[i];
        if (u > 0) s += (i == 4 ? .5f : 1) * std::exp(-u * 2.6f) * std::sin(u * 12);
    }
    return s;
}

// ---- The room, the window, and the sea -------------------------------------------------------------------------
static const float WX0 = 70, WX1 = 1010, WY0 = 120, WY1 = 905, HOR = 590, SILL = 960;
static C sky(float y, float d) {
    float v = clamp01((y - WY0) / (HOR - WY0));
    C night = mix(hex(0x0d1446), hex(0x2f6c9c), v * v), noon = mix(hex(0x5aa6dc), hex(0xffd2a0), v);
    return mix(night, noon, d);
}
static void sea(float t) {
    float d = day(t);
    world();
    paint(WX0, WY0, WX1, HOR + 1, [](float, float) { return -1.f; }, [=](float, float y) { return sky(y, d); });
    for (int i = 0; i < 46; ++i) {
        float tw = .65f + .35f * std::sin(t * (1.5f + 2 * hash(i, 3)) + i);
        oval(WX0 + 940 * hash(i, 1), WY0 + 370 * hash(i, 2), 3, 3, hex(0xeaf2ff), tw * (1 - d));
    }
    // The moon rides a little on through each night and goes down where a day passes.
    float mx = 735 + 40 * smooth(0, 6, t), my = 300 + 560 * d;
    glow(mx, std::min(my, HOR - 10), 130, hex(0x8fb4e8), .5f * (1 - d));
    if (d < .5f) {
        oval(mx, my, 66, 66, hex(0xfff6d6));
        oval(mx - 18, my - 12, 15, 13, hex(0xe9ddb4));
        oval(mx + 20, my + 18, 10, 9, hex(0xe9ddb4));
        oval(mx + 14, my - 30, 7, 7, hex(0xe9ddb4));
    }
    glow(320, mixf(HOR + 40, 400, d), 150, hex(0xffb060), .9f * d);
    for (int i = 0; i < 3; ++i) {
        float x = WX0 + std::fmod(160 + i * 340 + t * (9 + 3 * i), 1100.f) - 80, y = 190 + i * 110;
        C c = mix(hex(0x233a72), hex(0xffe6cc), d);
        oval(x, y, 120, 17, c, .55f);
        oval(x + 40, y - 12, 66, 17, c, .55f);
    }
    // A far headland with a lighthouse, so the water has a distance.
    paint(WX0, HOR - 70, 340, HOR + 2, [](float x, float y) { return std::max(sdOval(x, y, 90, HOR + 6, 240, 60), y - HOR); },
          flat(mix(hex(0x0a1030), hex(0x44566a), d)));
    limb(200, HOR - 52, 200, HOR - 122, 11, 7, mix(hex(0x1c2752), hex(0xf0ead8), d));
    oval(200, HOR - 128, 7, 7, hex(0xffe39a));
    float beam = std::pow(std::max(0.f, std::sin(t * 1.9f)), 6.f);
    glow(200, HOR - 128, 30 + 40 * beam, hex(0xffd070), (.4f + .5f * beam) * (1 - d));
    paint(WX0, HOR, WX1, WY1, [](float, float y) { return HOR - y; }, [=](float x, float y) {
        float v = (y - HOR) / (WY1 - HOR);
        C c = mix(mix(hex(0x1f5a86), hex(0x07183c), std::sqrt(clamp01(v))), mix(hex(0x66aec4), hex(0x17566e), v), d);
        float n = noise2(x / (16 + 70 * v) + t * .5f, (y - HOR) / (4 + 16 * v) - t * .8f);
        c = mix(c, hex(0x8fc8e8), .22f * smooth(.62f, .9f, n));
        float path = std::exp(-std::pow((x - mx) / (50 + 190 * v), 2.f));
        float glint = smooth(.48f, .72f, noise2(x / (9 + 30 * v) - t * 1.3f, (y - HOR) / (3 + 9 * v) + t * 2.1f));
        return mix(c, mix(hex(0xfff0c4), hex(0xffd9a0), d), path * (glint * .95f + .08f));
    });
    // A boat with a lamp crosses, slowly.
    float bx = 300 + 17 * t, by = HOR + 36 + 3 * std::sin(t * 2);
    paint(bx - 46, by - 4, bx + 46, by + 22, [=](float x, float y) { return std::max(sdOval(x, y, bx, by - 4, 46, 22), by - y); },
          flat(hex(0x080c24)));
    limb(bx, by, bx, by - 50, 2.5f, 2.5f, hex(0x080c24));
    paint(bx, by - 48, bx + 34, by - 8, [=](float x, float y) { return std::max({bx + 3 - x, y - (by - 10), (x - bx) * .9f - (y - by + 48) * .7f}); },
          flat(mix(hex(0xb8c4e0), hex(0xf6f2e6), d)));
    glow(bx - 22, by - 8, 14, hex(0xffc060), .9f);
}
static void curtain(float x, float dir, float t) {
    float sway = 14 * std::sin(t * 1.3f + dir);
    auto wave = [=](float y) { return x + dir * (86 - 52 * std::exp(-std::pow((y - 640) / 170, 2.f)) + sway * clamp01((y - 100) / 800)); };
    float lo = std::min(x, x + dir * 180) - 40, hi = std::max(x, x + dir * 180) + 40;
    paint(lo, 70, hi, SILL, [=](float px, float y) { return std::max({(px - wave(y)) * dir, 70 - y, y - SILL}); },
          [=](float px, float y) {
              float fold = .5f + .5f * std::sin((px - x) / (wave(y) - x) * dir * 13 * dir);
              return mix(hex(0x241438), hex(0x66407a), fold * (.55f + .45f * clamp01((px - x) * dir / 90)));
          });
}
static void room(float t) {
    float d = day(t);
    world();
    paint(-40, -40, 1120, SILL, [](float, float) { return -1.f; }, [=](float x, float y) {
        C c = mix(mix(hex(0x1a1c40), hex(0x2a2450), y / SILL), hex(0x8a6a78), d * .7f);
        float stripe = std::fmod(x + 30, 90.f) < 8 ? .025f : 0;
        return C{c.r + stripe, c.g + stripe, c.b + stripe};
    });
    rect(WX0 - 30, WY0 - 30, WX1 + 30, WY1 + 6, mix(hex(0x5a3a44), hex(0xa87868), d));
    sea(t);
    world();
    rect(WX0 - 4, WY0 - 4, WX1 + 4, WY0 + 8, hex(0x2c1a2a));
    curtain(WX0 - 40, 1, t);
    curtain(WX1 + 40, -1, t);
    rect(20, 56, 1060, 84, hex(0x7c5248));
    // The sill.
    rect(WX0 - 50, WY1 - 4, WX1 + 50, WY1 + 28, mix(hex(0x7a5260), hex(0xc0907a), d));
    rect(WX0 - 50, WY1 + 28, WX1 + 50, SILL, hex(0x3a2434));
}
static void table(float t) {
    float d = day(t);
    world();
    paint(-60, SILL - 16, 1140, 1980, [](float, float y) { return SILL - 16 - y; }, [=](float x, float y) {
        float depth = y - (SILL - 16) + 260, u = (x - 590) / depth * 620, v = 90000 / depth;
        float plank = std::fmod(u + 4000, 190.f);
        float tone = hash(int((u + 4000) / 190), 5);
        C c = mix(hex(0x3e2236), hex(0x603444), tone);
        float grain = noise2(u / 11, v * .12f) - .5f;
        c = mul(c, 1 + .2f * grain);
        if (plank < 4) c = mul(c, .55f);
        // Moonlight from the window lies down the middle of the table.
        float half = 190 + (y - SILL) * .48f, mid = 590 - (y - SILL) * .2f;
        float lit = smooth(half + 70, half - 40, std::fabs(x - mid));
        c = mix(c, mix(C{c.r * 1.5f + .05f, c.g * 1.7f + .08f, c.b * 1.6f + .17f}, hex(0xd0a080), d), lit * .8f);
        return mix(c, hex(0x1a0c1c), smooth(1650, 1950, y) * .6f);
    });
    rect(-60, SILL - 18, 1140, SILL - 8, hex(0xa07884));
}
// The row of claw marks: where the paw stood for each push, the ones from nights before among them.
static void claws(float s, float grow) {
    Spot p = spot(s);
    float x = p.x - RAD * p.k * .93f, y = p.y - 8, k = p.k;
    world();
    for (int i = 0; i < 3; ++i) {
        float ox = x + (i - 1) * 24 * k - 10 * k, oy = y + (i - 1) * 9 * k;
        float ex = ox - 62 * k, ey = oy + 66 * k;
        limb(ox + 3, oy + 3, mixf(ox, ex, grow) + 3, mixf(oy, ey, grow) + 3, 5.5f * k, 1.5f, hex(0x1c0c1c), grow);
        limb(ox, oy, mixf(ox, ex, grow), mixf(oy, ey, grow), 4.5f * k, 1.2f, hex(0xf2e2d8), grow);
    }
}
static void scratches(float t) {
    claws(-.17f, 1);
    claws(-.035f, 1);
    for (int i = 0; i < 5; ++i)
        if (t > PUSH[i]) claws(STEP[i], smooth(PUSH[i], PUSH[i] + .3f, t));
}

// ---- The goldfish ----------------------------------------------------------------------------------------------
struct Fish { float x, y, angle, tumble, face, size, wide, gazeX, gazeY, blink, happy, sea, beat; };
// Its width on screen for a `face` of -1 to 1: it never gets thinner than a three-quarter turn.
static float breadth(float face) { return std::fabs(face) < .3f ? (face < 0 ? -.3f : .3f) : face; }
// Move the fish until nose, fins, and tail are inside the glass and under the water line (bowl units). The samples
// are circles in the fish's own units: x, y, radius. Each pass moves by what sticks out, so the path stays smooth.
static void keepInside(Fish& f) {
    static const float body[][3] = {{92, 0, 10}, {45, -52, 30}, {-12, -92, 8}, {-152, -70, 34}, {-152, 70, 34}, {8, 62, 16}};
    float a = f.angle * f.face + f.tumble, c = std::cos(a), sn = std::sin(a);
    float sx = breadth(f.face) * f.size * 1.17f, sy = f.size * 1.17f;
    for (int pass = 0; pass < 12; ++pass)
        for (const auto& q : body) {
            float u = q[0] * sx, v = q[1] * sy, r = q[2] * f.size * 1.17f;
            float x = f.x + u * c - v * sn, y = f.y + u * sn + v * c;
            float d = std::hypot(x, y), over = d + r - (268 - 12);
            if (over > 0 && d > 1) f.x -= x / d * over, f.y -= y / d * over;
            float above = (-148 + 8) - (y - r);
            if (above > 0) f.y += above;
        }
}
// Its pose at `t`, relative to the middle of the bowl, in the bowl's own units.
static Fish fish(float t) {
    Fish f{};
    f.x = key(t, {{0, 20}, {.55f, 25}, {1.25f, 105}, {2.6f, 112}, {3.0f, 100}, {3.45f, -40}, {4.0f, 20}, {4.7f, 100}, {7.1f, 95},
                  {7.9f, -40}, {8.6f, -105}, {9.4f, -100}, {9.9f, 40}, {10.6f, 100}, {15.6f, 95}, {16.6f, 40}});
    f.y = key(t, {{0, -10}, {.55f, -5}, {1.25f, 75}, {2.6f, 82}, {3.0f, 70}, {3.5f, -20}, {4.0f, 25}, {4.6f, 30}, {5.1f, 110}, {5.6f, 100}, {6.0f, 0}, {6.6f, 60},
                  {7.1f, 55}, {7.9f, 25}, {9.4f, 40}, {9.9f, -55}, {10.6f, 0}, {15.6f, 5}, {16.6f, 15}});
    f.x += 5 * std::sin(t * 2.3f);
    f.y += 7 * std::sin(t * 3.1f) + 5 * std::sin(t * 41) * pulse(1.2f, 1.4f, 2.4f, 2.7f, t);
    // +1 faces the window side, -1 the paw.
    f.face = key(t, {{.55f, 1}, {.85f, -1}, {3.9f, -1}, {4.3f, 1}, {4.5f, 1}, {4.85f, -1}, {5.55f, -1}, {5.95f, 1}, {7.35f, 1}, {7.75f, -1}, {9.7f, -1}, {10.1f, 1}});
    f.angle = key(t, {{0, -.14f}, {.6f, -.14f}, {1.2f, .2f}, {3.0f, .1f}, {4.3f, 0}, {4.8f, .34f}, {5.5f, .30f}, {6.0f, -.30f}, {6.6f, .08f}, {7.9f, 0},
                      {9.0f, .15f}, {9.9f, -.1f}, {10.6f, -.2f}, {15.6f, -.2f}, {16.6f, -.12f}});
    // The first push tumbles it head over tail.
    f.tumble = 2 * PI * smooth(3.02f, 3.75f, t);
    f.angle += .06f * std::sin(t * 5) - .12f * shake(t);
    f.size = key(t, {{15.4f, 1}, {16.8f, 1.34f}}) * (1 - .18f * pulse(.7f, 1.2f, 2.6f, 3.0f, t));
    f.wide = std::max({pulse(.6f, .85f, 2.6f, 3.0f, t), .6f * pulse(3.6f, 3.9f, 5.5f, 6.0f, t), pulse(15.5f, 16.2f, 30, 31, t)});
    f.gazeX = key(t, {{0, .7f}, {.5f, .7f}, {.8f, .5f}, {4.4f, .5f}, {4.8f, -.2f}, {5.5f, -.2f}, {6.0f, .7f}});
    f.gazeY = key(t, {{0, -.5f}, {.6f, -.5f}, {1.0f, -.8f}, {2.7f, -.6f}, {3.0f, 0}, {4.4f, -.3f}, {4.9f, .9f}, {5.5f, .9f}, {6.0f, -.7f}, {9.0f, 0}, {10.4f, -.5f}});
    f.blink = std::max({pulse(4.05f, 4.12f, 4.16f, 4.25f, t), pulse(7.5f, 7.58f, 7.64f, 7.74f, t),
                        pulse(6.2f, 6.4f, 6.9f, 7.1f, t), pulse(17.2f, 17.28f, 17.34f, 17.44f, t), pulse(19.0f, 19.08f, 19.14f, 19.24f, t)});
    f.happy = std::max(pulse(8.1f, 8.4f, 9.3f, 9.5f, t), pulse(10.6f, 10.9f, 15.2f, 15.5f, t));
    f.sea = smooth(15.3f, 16.4f, t);
    f.beat = t * 7 + 9 * pulse(1.0f, 1.4f, 2.6f, 3.2f, t) * t * .25f;
    keepInside(f);
    return f;
}
static void drawFish(const Fish& f, float cx, float cy, float k, float t) {
    float turn = breadth(f.face);
    local(cx + f.x * k, cy + f.y * k, f.angle * f.face + f.tumble, turn * k * f.size * 1.17f, k * f.size * 1.17f);
    float wag = std::sin(f.beat) * (1 + .5f * f.happy);
    C dark = hex(0xc8401c), body = hex(0xff7a22), light = hex(0xffc04a);
    // Tail: two soft lobes that trail and fold.
    for (int i = -1; i <= 1; i += 2) {
        float tx = -150 + 10 * wag * i, ty = i * 50 + 20 * wag;
        solid(-215, -130, -40, 130, [=](float x, float y) { return blend(sdLimb(x, y, -68, 4 * i, tx, ty, 9, 35), sdLimb(x, y, -68, 0, -112, i * 14 + 8 * wag, 12, 22), 22); },
              [=](float x, float y) { return mix(body, light, clamp01((-x - 70) / 90) + .12f * std::sin(std::atan2(y, x + 50) * 34)); }, hex(0xffe2a0), 8, -10, .93f);
    }
    solid(-70, -105, 50, -30, [=](float x, float y) { return std::max(sdOval(x, y, -12 - 4 * wag, -48, 48, 40), -sdOval(x, y, -58, -40, 34, 40)); },
          flat(mix(body, light, .35f)), hex(0xffd890), 8, -10);
    auto shape = [](float x, float y) { return blend(sdOval(x, y, 8, 0, 82, 62), sdLimb(x, y, -30, 0, -78, 0, 36, 13), 24); };
    solid(-100, -75, 100, 75, shape, [=](float x, float y) {
        C c = mix(body, light, smooth(5, 55, y));
        c = mix(c, dark, smooth(0, -55, y) * .55f);
        float sc = std::fabs(std::sin((x + (int((y + 80) / 17) % 2) * 9) / 18 * PI)) * std::fabs(std::sin((y + 80) / 17 * PI));
        return mix(c, light, x < 20 ? .25f * (1 - sc) : 0);
    }, hex(0xffe6b0), 9, -14);
    // Gill, side fin, and mouth.
    paint(-10, -55, 50, 55, [](float x, float y) { return std::max(std::fabs(sdOval(x, y, 56, 4, 40, 50)) - 2.2f, x - 30); }, flat(dark), .7f);
    float fin = std::sin(t * 9);
    paint(-60, 5, 30, 80, [=](float x, float y) { return sdLimb(x, y, 2, 22, -34, 48 + 12 * fin, 8, 21); }, flat(light), .85f);
    float open = 4 + 3 * std::max(0.f, std::sin(t * 4)) + 5 * f.wide;
    if (f.happy > .5f)
        paint(64, 6, 94, 34, [](float x, float y) { return std::max(std::fabs(sdOval(x, y, 78, 10, 13, 13)) - 3.2f, 13 - y); }, flat(dark));
    else
        oval(83, 18, open * .75f, open, hex(0x7a1c14));
    // The eye, large, with the window in it at the end.
    float r = 27 + 6 * f.wide, ex = 45, ey = -13;
    oval(ex, ey, r + 3.5f, r + 3.5f, dark);
    oval(ex, ey, r, r, hex(0xfffaf0));
    float px = ex + f.gazeX * 7, py = ey + f.gazeY * 7, pr = r * mixf(.6f, .9f, f.sea) * (1 - .12f * f.wide * (1 - f.sea));
    oval(px, py, pr, pr, hex(0x150c22));
    if (f.sea > 0) {
        paint(px - pr, py - pr, px + pr, py + pr, [=](float x, float y) { return std::hypot(x - px, y - py) - pr * .93f; },
              [=](float x, float y) {
                  float v = (y - py) / pr;
                  if (v < .08f) return mix(hex(0x101a56), hex(0x4890c0), clamp01(v + 1));
                  float g = smooth(.5f, .8f, noise2(x / 3 - t * 3, y / 2.2f + t * 4)) * std::exp(-std::pow((x - px - pr * .3f) / (pr * .35f), 2.f));
                  return mix(mix(hex(0x14507c), hex(0x0a2048), v), hex(0xfff0c4), g);
              }, f.sea);
        oval(px + pr * .32f, py - pr * .42f, pr * .2f, pr * .2f, hex(0xfff6d6), f.sea);
    }
    oval(px - pr * .38f, py - pr * .4f, pr * .22f, pr * .22f, hex(0xffffff));
    oval(px + pr * .25f, py + pr * .5f, pr * .09f, pr * .09f, hex(0xffffff), .8f);
    if (f.blink > .01f) {
        float lid = ey - r - 4 + f.blink * (2 * r + 8);
        paint(ex - r - 5, ey - r - 5, ex + r + 5, ey + r + 5,
              [=](float x, float y) { return std::max(std::hypot(x - ex, y - ey) - r - 3.5f, y - lid); }, flat(mix(body, dark, .2f)));
        if (f.blink > .9f) paint(ex - r, ey - r, ex + r, ey + r, [=](float x, float y) { return std::max(std::fabs(std::hypot(x - ex, y - ey + 10) - r) - 3, ey + 8 - y); }, flat(dark));
    }
}

// ---- The bowl --------------------------------------------------------------------------------------------------
static const float WATER = -148, MOUTH = 170;   // the water line and half the opening, in bowl units
static float sdBowl(float x, float y) { return std::max({std::hypot(x, y) - RAD, -y - 223, y - 249}); }
static void bowlBack(float t, float cx, float cy, float k) {
    // Its shadow, and the moonlight the water gathers onto the table.
    local(cx, cy, 0, k, k);
    oval(-28, 257, 248, 46, hex(0x0e0618), .55f, 60);
    for (int i = 0; i < 3; ++i)
        oval(-70 - i * 40 + 16 * std::sin(t * 2 + i * 2) + 20 * shake(t), 286 + i * 17, 90 - i * 14, 9 - i, hex(0x9fd8e8), .45f - .1f * i, 26);
    behind = img;
    float sh = shake(t);
    auto surface = [=](float x) { return WATER + sh * 34 * (x / RAD) + 5 * std::sin(x / 46 + t * 3.4f) * (.4f + 2 * std::fabs(sh)); };
    float sx0 = XF.x, sy0 = XF.y, sc = XF.a;
    paint(-RAD, -232, RAD, 254, [=](float x, float y) { return std::max(sdBowl(x, y), surface(x) - y); }, [=](float x, float y) {
        // The water is a lens: what is behind it comes through mirrored and pulled toward the edge.
        float r2 = (x * x + y * y) / (RAD * RAD), bend = -.55f - .75f * r2 * r2;
        // Several samples down the glass, so the sill behind it does not read as a ring around it.
        C c{0, 0, 0};
        for (int i = -3; i <= 3; ++i) {
            int px = std::clamp(int(sx0 + x * bend * sc), 0, W - 1), py = std::clamp(int(sy0 + (y * (.35f + .5f * r2) - 90 + i * 13) * sc), 0, H - 1);
            C s = behind[size_t(py) * W + px];
            c = {c.r + s.r / 7, c.g + s.g / 7, c.b + s.b / 7};
        }
        c = mix(c, mix(hex(0x49b4c8), hex(0x17547c), clamp01((y + 140) / 370)), .42f);
        float ray = smooth(.55f, .85f, noise2((x + y * .45f) / 34 + t * .6f, t * .35f)) * smooth(200, -130, y);
        return mix(c, hex(0xbff4ff), ray * .14f);
    });
    // Gravel, and a sprig of weed.
    for (int i = 0; i < 64; ++i) {
        float gx = -160 + 320 * hash(i, 31), gy = 212 + 28 * hash(i, 32) - 15 * std::pow(gx / 160, 2.f);
        const int cs[4] = {0x8fa8c4, 0xd8c8b0, 0x6a7ea8, 0xb89c98};
        oval(gx, gy, 13 + 7 * hash(i, 33), 10, hex(cs[i % 4]), 1);
    }
    for (int j = 0; j < 3; ++j) {
        float px = -148 + j * 28, py = 216;
        for (int i = 1; i <= 6; ++i) {
            float qx = -148 + j * 28 + std::sin(t * 2 + i * .7f + j) * i * 2.6f + 40 * sh * i / 6.f, qy = 216 - i * (28 - j * 4);
            limb(px, py, qx, qy, 8 - i, 7 - i * .9f, hex(j == 1 ? 0x3fae7a : 0x2a8a70));
            px = qx, py = qy;
        }
    }
    world();
}
static void bubbles(float t, float cx, float cy, float k) {
    local(cx, cy, 0, k, k);
    const float starts[] = {.9f, 1.05f, 3.2f, 3.3f, 3.45f, 4.9f, 5.2f, 8.2f, 8.5f, 10.0f, 12.9f, 14.2f, 16.9f, 18.6f};
    int i = 0;
    for (float a : starts) {
        ++i;
        float u = t - a;
        if (u < 0 || u > 1.4f) continue;
        Fish was = fish(a);
        float x = was.x + (was.face > 0 ? 88 : -88) * was.size + 9 * std::sin(u * 9 + i), y = was.y + 10 - u * 150;
        if (y < WATER + 14) continue;
        float r = 7 + 5 * hash(i, 41);
        paint(x - r - 2, y - r - 2, x + r + 2, y + r + 2, [=](float px, float py) { return std::fabs(std::hypot(px - x, py - y) - r) - 1.8f; }, flat(hex(0xe4fbff)), .85f);
        oval(x - r * .35f, y - r * .35f, r * .25f, r * .25f, hex(0xffffff));
    }
}
static void bowlFront(float t, float cx, float cy, float k) {
    local(cx, cy, 0, k, k);
    float sh = shake(t);
    auto surface = [=](float x) { return WATER + sh * 34 * (x / RAD) + 5 * std::sin(x / 46 + t * 3.4f) * (.4f + 2 * std::fabs(sh)); };
    float half = std::sqrt(RAD * RAD - WATER * WATER);
    paint(-half - 4, WATER - 60, half + 4, WATER + 60,
          [=](float x, float y) { return std::max(std::fabs(y - surface(x)) - 3.5f, std::fabs(x) - half + 2); }, flat(hex(0xd4f8ff)), .9f);
    paint(-half, WATER - 40, half, WATER + 80, [=](float x, float y) { return std::max({surface(x) - y, y - surface(x) - 22, std::fabs(x) - half + 6}); },
          flat(hex(0xa8ecf8)), .28f);
    // The wall of the glass: bright toward the rim of the sphere.
    paint(-RAD - 4, -230, RAD + 4, 258, [](float x, float y) { return sdBowl(x, y); }, [](float x, float y) {
        return mix(hex(0x9fe0f0), hex(0xeaffff), clamp01((x - y) / 340));
    }, .07f);
    paint(-RAD - 6, -230, RAD + 6, 258, [](float x, float y) { return std::fabs(sdBowl(x, y) + 4) - 4; },
          [](float x, float y) { return mix(hex(0x74b8d8), hex(0xf4ffff), clamp01(.4f + (x - y) / 420)); }, .85f);
    paint(-RAD, -230, RAD, 258, [](float x, float y) { return std::max(sdBowl(x, y), -sdBowl(x * 1.14f, y * 1.14f)); }, flat(hex(0xbcecf8)), .12f);
    // Highlights: the moon's long one, and the window's small squares.
    paint(40, -200, RAD, 130, [](float x, float y) { return std::max({std::fabs(std::hypot(x, y) - RAD + 30) - 9 * clamp01(1 - std::fabs(y + 70) / 130.f), y - 60, -y - 185, 30 - x}); },
          flat(hex(0xffffff)), .85f, 2);
    oval(-196, 58, 9, 30, hex(0xffffff), .35f);
    for (int i = 0; i < 2; ++i) oval(-176 + i * 8, -88 + i * 34, 11 - i * 4, 14 - i * 4, hex(0xffffff), .7f);
    // The lip.
    paint(-MOUTH - 30, -266, MOUTH + 30, -188, [](float x, float y) { return std::fabs(sdOval(x, y, 0, -227, MOUTH, 25)) - 8; },
          [](float x, float y) { return mix(hex(0x86c4e0), hex(0xf6ffff), clamp01(.5f + (x - (y + 227) * 6) / 380)); }, .95f);
    world();
}

// ---- The cat ---------------------------------------------------------------------------------------------------
static const C FUR{.34f, .34f, .46f}, FURLIGHT{.62f, .66f, .84f}, WHITE{.86f, .85f, .92f};
struct Paw { float x, y, claws, press; };
// Where the paw is at `t`, in world coordinates; off the bottom of the picture when it is away.
static Paw paw(float t) {
    Spot a = spot(STEP[0]);
    float bx = a.x, cy = a.y - RAD * a.k * .93f, R = RAD * a.k;
    Paw p{-200, 2200, 0, 0};
    if (t < 7.0f) {
        // Night one: up and over the water, a long look, down to the side, and a push.
        p.x = key(t, {{-.3f, bx - R - 110}, {.55f, bx - R + 10}, {1.35f, bx - 135}, {1.95f, bx - 105}, {2.3f, bx - 150}, {2.75f, bx - R - 62}, {3.0f, bx - R - 42}});
        p.y = key(t, {{-.3f, cy + 300}, {.55f, cy - 70}, {1.35f, cy - R - 30}, {1.95f, cy - R + 10}, {2.3f, cy - R - 40}, {2.75f, cy + 100}, {3.0f, cy + 105}});
        p.claws = pulse(.9f, 1.3f, 2.2f, 2.5f, t) + pulse(2.8f, 3.0f, 3.5f, 3.8f, t);
    }
    Spot b = spot(along(t));
    if (t >= 3.0f) {
        // From the first touch on it goes with the bowl, and draws back between pushes.
        float back = 0;
        if (t < 7.0f) back = smooth(3.6f, 4.6f, t);
        else if (t < 9.4f) back = key(t, {{6.6f, 1}, {7.35f, .46f}, {7.85f, .58f}, {8.5f, .34f}, {8.8f, .42f}, {9.3f, 0}});
        else {
            for (int i = 1; i < 5; ++i) {
                float next = i < 4 ? PUSH[i + 1] : 100;
                if (t >= PUSH[i] && t < next) back = (i < 4 ? .4f * pulse(PUSH[i] + .55f, PUSH[i] + .85f, next - .45f, next - .08f, t) : smooth(14.5f, 15.3f, t));
            }
        }
        float R2 = RAD * b.k;
        float hx = b.x - R2 - 40, hy = b.y - R2 * .93f + 105 * b.k;
        p.x = mixf(hx, -180, back), p.y = mixf(hy, 2060, back);
        p.press = 1 - back;
        p.claws = std::max(p.claws, pulse(3.0f, 3.05f, 3.6f, 3.9f, t));
        for (int i = 1; i < 5; ++i) p.claws = std::max(p.claws, pulse(PUSH[i] - .2f, PUSH[i], PUSH[i] + .45f, PUSH[i] + .7f, t));
    }
    return p;
}
static void drawPaw(float t) {
    Paw p = paw(t);
    if (p.y > 2040) return;
    world();
    float k = mixf(1.04f, .78f, along(t));
    float x = p.x, y = p.y;
    // The arm comes from under the near edge of the table, with an elbow.
    float ex = mixf(x, -40, .62f) - 40, ey = mixf(y, 2050, .42f), rx = -90, ry = 2120;
    auto dist = [=](float u, float v) {
        float d = blend(sdLimb(u, v, rx, ry, ex, ey, 150 * k, 92 * k), sdLimb(u, v, ex, ey, x - 16 * k, y + 14 * k, 92 * k, 64 * k), 44);
        d = blend(d, sdOval(u, v, x, y, 92 * k, 80 * k), 34);
        for (int i = 0; i < 4; ++i) {
            float a = -1.25f + i * .62f;
            d = blend(d, sdOval(u, v, x + std::cos(a) * 74 * k, y + std::sin(a) * 68 * k, 33 * k, 31 * k), 9);
        }
        return d;
    };
    oval(x + 20, y + 120 * k + 40, 130 * k, 30 * k, hex(0x0c0616), .35f * p.press, 50);
    solid(-260, std::min(y, ey) - 200, std::max(x, ex) + 200, 2300, dist, [=](float u, float v) {
        float sock = smooth(190 * k, 120 * k, std::hypot(u - x, v - y));
        float stripe = smooth(.55f, .85f, std::sin((u * .55f - v * .83f) / 25 + 1.2f * noise2(u / 40, v / 40)));
        return mix(mix(FUR, mul(FUR, .66f), stripe), WHITE, sock);
    }, FURLIGHT, 12, -18);
    for (int i = 0; i < 4; ++i) {
        float a = -1.25f + i * .62f, ca = std::cos(a), sa = std::sin(a);
        float tx = x + ca * 74 * k, ty = y + sa * 68 * k;
        if (i) {   // the clefts between the toes
            float m = a - .31f;
            limb(x + std::cos(m) * 66 * k, y + std::sin(m) * 62 * k, x + std::cos(m) * 100 * k, y + std::sin(m) * 92 * k, 3.5f * k, 2, hex(0x55506c));
        }
        if (p.claws > .01f) {
            float l = 34 * k * p.claws;
            limb(tx + ca * 28 * k, ty + sa * 28 * k, tx + ca * (28 * k + l * .7f), ty + sa * (28 * k + l * .7f), 6 * k, 3.5f * k, hex(0xfff6e8));
            limb(tx + ca * (28 * k + l * .7f), ty + sa * (28 * k + l * .7f), tx + ca * (28 * k + l * .8f), ty + sa * (28 * k + l * .8f) + l * .55f, 3.5f * k, 1, hex(0xfff6e8));
        }
    }
}
// The whole cat: it leaps up beside the bowl and settles to watch the water with its friend.
static void drawCat(float t) {
    if (t < 14.85f) return;
    float go = smooth(14.9f, 16.0f, t), sit = smooth(15.55f, 16.35f, t);
    float ox = mixf(-120, 318, go), oy = mixf(1960, 1032, go) - 150 * std::sin(PI * go);
    float squash = .09f * std::sin(PI * clamp01((t - 15.95f) / .45f)) + .008f * std::sin(t * 2.4f);
    local(ox, oy, mixf(-.25f, 0, sit), 1 + squash * .7f, 1 - squash);
    float tail = smooth(16.0f, 17.6f, t), flick = std::sin(t * 2.1f);
    // Coordinates from where it sits: up is negative.
    auto tone = [](float u, float v) {
        float stripe = smooth(.6f, .9f, std::sin((v + .25f * u * u / 90) / 21 + 1.4f * noise2(u / 36, v / 36))) * smooth(-30, -100, u + 40 + .1f * v);
        return mix(FUR, mul(FUR, .62f), stripe);
    };
    oval(20, 6, 210 * sit, 34 * sit, hex(0x0c0616), .5f, 44);
    float hx = mixf(150, 46, sit), hy = mixf(-280, -440, sit);
    auto body = [=](float u, float v) {
        float leap = blend(sdLimb(u, v, -170, -60, 70, -210, 72, 96), sdLimb(u, v, 66, -190, 120, -70, 36, 28), 30);
        leap = blend(leap, sdLimb(u, v, -170, -60, -260, 60, 40, 24), 30);
        float seat = blend(sdOval(u, v, -10, -130, 158, 140), sdOval(u, v, 8, -270, 96, 120), 66);
        seat = blend(seat, sdLimb(u, v, 62, -250, 78, -26, 44, 30), 30);
        seat = blend(seat, sdOval(u, v, 92, -20, 46, 26), 14);
        return blend(mixf(leap, seat, sit), sdLimb(u, v, mixf(70, 14, sit), mixf(-220, -340, sit), hx - 10, hy + 46, 70, 60), 46);
    };
    solid(-330, -520, 320, 110, body, tone, FURLIGHT, 16, -16);
    limb(58, -200, 66, -50, 2.5f, 2.5f, hex(0x34324a), sit);
    // Head, ears, and face, turned a little to the bowl; the eyes close: nobody here is hunting.
    local(ox, oy, mixf(-.25f, 0, sit), 1 + squash * .7f, 1 - squash);
    float tilt = .13f * smooth(16.6f, 17.4f, t);
    XF = then(XF, place(hx, hy, tilt, 1, 1));
    auto ear = [](float u, float v, float bx, float tipx) { return sdLimb(u, v, bx, -52, tipx, -142, 42, 3); };
    auto head = [=](float u, float v) {
        float d = blend(sdOval(u, v, 0, 0, 114, 98), sdOval(u, v, 34, 34, 96, 62), 34);
        return blend(blend(d, ear(u, v, -62, -88), 10), ear(u, v, 54, 70), 10);
    };
    solid(-160, -180, 170, 130, head, [](float u, float v) {
        float stripe = smooth(.55f, .85f, std::sin(u / 13)) * smooth(-40, -80, v) * smooth(70, 40, std::fabs(u));
        C c = mix(FUR, mul(FUR, .62f), stripe);
        return mix(c, WHITE, smooth(8, -8, sdOval(u, v, 40, 46, 58, 34)));
    }, FURLIGHT, 12, -14);
    limb(-66, -72, -80, -116, 15, 2, hex(0xd8909c));
    limb(52, -72, 64, -116, 15, 2, hex(0xd8909c));
    float shut = smooth(16.7f, 17.15f, t) * (1 - .65f * pulse(18.6f, 18.9f, 19.0f, 19.4f, t));
    for (float ex : {2.f, 82.f}) {
        oval(ex, -8, 22, 24 * (1 - shut), hex(0xd8f07a));
        oval(ex + 6, -6, 11, 18 * (1 - shut), hex(0x140c1c));
        oval(ex + 1, -14, 5, 5 * (1 - shut), hex(0xffffff));
        paint(ex - 30, -26, ex + 30, 22, [=](float u, float v) { return std::max(std::fabs(std::hypot(u - ex, v + 22) - 27) - 4.5f, -6 - v); }, flat(hex(0x1c1228)), smooth(.75f, 1, shut));
    }
    oval(46, 30, 13, 9, hex(0xe08a98));
    for (int s : {-1, 1})
        paint(20, 30, 80, 66, [=](float u, float v) { float cx = 46 + s * 13; return std::max(std::fabs(std::hypot(u - cx, v - 40) - 13) - 2.6f, 42 - v); }, flat(hex(0x3a2c48)));
    for (int i = -1; i <= 1; ++i) {
        limb(70, 40 + i * 9, 158, 30 + i * 26, 2, .8f, hex(0xeef0ff), .85f);
        limb(18, 40 + i * 9, -70, 34 + i * 24, 2, .8f, hex(0xeef0ff), .85f);
    }
    // The tail comes round the foot of the bowl.
    local(ox, oy, 0, 1, 1);
    static const int N = 14;
    float qx[N + 1], qy[N + 1];
    for (int i = 0; i <= N; ++i) {
        float u = i / float(N);
        // Trailing low behind it as it arrives, so it is never taken for a raised arm.
        float ax = -120 - 190 * u, ay = -30 + 12 * std::sin(u * PI) - 40 * u * u + 12 * flick * u * u;
        float bx = mixf(-120, 390, u), by = -30 + 44 * std::sin(u * PI) - 26 * smooth(.75f, 1, u) - 8 * flick * u * u * u;
        qx[i] = mixf(ax, bx, tail), qy[i] = mixf(ay, by, tail);
    }
    // How far from the tail, and how far along it.
    auto spine = [&](float u, float v) {
        float d = 1e9f, at = 0;
        for (int i = 0; i < N; ++i) {
            float dx = qx[i + 1] - qx[i], dy = qy[i + 1] - qy[i];
            float h = clamp01(((u - qx[i]) * dx + (v - qy[i]) * dy) / std::max(dx * dx + dy * dy, 1e-4f));
            float e = std::hypot(u - qx[i] - dx * h, v - qy[i] - dy * h) - (38 - 12 * (i + h) / N);
            if (e < d) d = e, at = (i + h) / N;
        }
        return std::pair<float, float>(d, at);
    };
    solid(-330, -340, 450, 100, [&](float u, float v) { return spine(u, v).first; }, [&](float u, float v) {
        float at = spine(u, v).second, ring = smooth(.2f, .7f, std::sin(at * 34));
        return mix(mix(FUR, mul(FUR, .66f), ring), WHITE, smooth(.82f, .86f, at));
    }, FURLIGHT, 10, -14);
    world();
}

// ---- A frame ---------------------------------------------------------------------------------------------------
static void frame(float t) {
    // The camera stays close on the bowl, goes up the table with it, and stands before the window at the end.
    float zoom = key(t, {{0, 1.2f}, {2.6f, 1.14f}, {3.6f, 1.1f}, {9.4f, 1.12f}, {14.0f, 1.2f}, {15.8f, 1.36f}, {17.4f, 1.42f}, {20, 1.47f}});
    float fx = key(t, {{0, 455}, {2.6f, 470}, {3.8f, 530}, {9.4f, 525}, {14.0f, 575}, {15.8f, 532}});
    float fy = key(t, {{0, 1120}, {2.6f, 1090}, {4.0f, 1040}, {9.4f, 1030}, {11.4f, 980}, {12.7f, 930}, {14.0f, 870}, {15.8f, 780}});
    float tx = 540, ty = 990;
    fx = std::clamp(fx, tx / zoom, 1080 - (1080 - tx) / zoom);
    fy = std::clamp(fy, ty / zoom, 1920 - (1920 - ty) / zoom);
    CAM = {zoom, 0, 0, zoom, tx - fx * zoom, ty - fy * zoom};
    room(t);
    table(t);
    scratches(t);
    Spot p = spot(along(t));
    float k = p.k, cx = p.x, cy = p.y - RAD * k * .93f;
    Fish f = fish(t);
    bowlBack(t, cx, cy, k);
    drawFish(f, cx, cy, k, t);
    bubbles(t, cx, cy, k);
    bowlFront(t, cx, cy, k);
    drawPaw(t);
    drawCat(t);
    // The moon on everything, and dark corners.
    world();
    glow(cx + 40, cy - 40, 300 * k, hex(0x3c78a0), .14f * (1 - day(t)));
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            float u = (x - 540) / 900.f, v = (y - 960) / 1300.f;
            C& c = img[size_t(y) * W + x];
            c = mul(c, 1 - .42f * smooth(.35f, 1.1f, u * u + v * v));
        }
}
int main(int argc, char** argv) {
    int first = argc > 1 ? std::atoi(argv[1]) : 0, count = argc > 2 ? std::atoi(argv[2]) : 1;
    std::vector<unsigned char> out(size_t(W) * H * 3);
    for (int n = first; n < first + count; ++n) {
        frame(n / 30.f);
        for (size_t i = 0; i < img.size(); ++i) {
            float g = (hash(int(i), 7) - .5f) / 180;   // a fixed grain, against banding
            out[i * 3] = (unsigned char)(clamp01(img[i].r + g) * 255);
            out[i * 3 + 1] = (unsigned char)(clamp01(img[i].g + g) * 255);
            out[i * 3 + 2] = (unsigned char)(clamp01(img[i].b + g) * 255);
        }
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
}
