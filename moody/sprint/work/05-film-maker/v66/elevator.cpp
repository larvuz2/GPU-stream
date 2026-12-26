// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V66, "Going up": a small shy ghost rides an elevator. Three floors see it and flee, its smile gets practiced in
// the mirror of the closed doors, and at the top floor the lights are out and a child needs exactly what scared
// everyone else: its glow. Staged in the manner of C++ 3D Styles (petergpt and contributors, MIT): every shape and
// movement is this file.
//
// The picture is layered distance shapes painted back to front: the floor behind the doorway, the two door leaves
// with the reflection on them, the car around them, the riders, then the dark and the light the ghost gives.
// Everything is a function of the time alone.
//
// `elevator FIRST COUNT` writes raw RGB frames of 1080x1920 at 30 fps.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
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
static float CX0 = 0, CY0 = 0, CX1 = W, CY1 = H;   // the clip rectangle
static void clip(float x0 = 0, float y0 = 0, float x1 = W, float y1 = H) { CX0 = x0, CY0 = y0, CX1 = x1, CY1 = y1; }

static float SQX = 540, SQK = 1;   // a horizontal squash about SQX, with which a shape turns around
// Paints where the distance function is negative, anti-aliased over `soft` pixels, inside a bounding box.
template <typename D, typename S>
static void paint(float x0, float y0, float x1, float y1, D dist, S shade, float alpha = 1, float soft = 1.2f) {
    if (alpha <= 0) return;
    x0 = SQX + (x0 - SQX) * SQK, x1 = SQX + (x1 - SQX) * SQK;
    int ax = std::max(int(CX0), int(x0 - soft - 1)), bx = std::min(int(CX1), int(x1 + soft + 2));
    int ay = std::max(int(CY0), int(y0 - soft - 1)), by = std::min(int(CY1), int(y1 + soft + 2));
#pragma omp parallel for schedule(static) if ((bx - ax) * (by - ay) > 20000)
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float u = SQX + (x + .5f - SQX) / SQK;
            float a = clamp01(.5f - dist(u, y + .5f) * SQK / soft) * alpha;
            if (a > 0) {
                C& p = img[size_t(y) * W + x];
                p = mix(p, shade(u, y + .5f), a);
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
    int ax = std::max(int(CX0), int(cx - r * 2)), bx = std::min(int(CX1), int(cx + r * 2));
    int ay = std::max(int(CY0), int(cy - r * 2)), by = std::min(int(CY1), int(cy + r * 2));
#pragma omp parallel for
    for (int y = ay; y < by; ++y)
        for (int x = ax; x < bx; ++x) {
            float d = ((x - cx) * (x - cx) + (y - cy) * (y - cy)) / (r * r);
            float k = std::max(0.f, std::exp(-d * 1.6f) - .002f) * amount;
            C& p = img[size_t(y) * W + x];
            p = {p.r + c.r * k * (1 - p.r * .6f), p.g + c.g * k * (1 - p.g * .6f), p.b + c.b * k * (1 - p.b * .6f)};
        }
}

// ---- The clock -------------------------------------------------------------------------------------------------
static const float DX0 = 96, DX1 = 984, DY0 = 470, DY1 = 1500;   // the doorway

struct Visit { float open, shut; };   // when the doors start to open and start to close
static const Visit VISITS[4] = {{-.35f, 2.45f}, {4.75f, 7.05f}, {9.35f, 11.75f}, {14.15f, 18.55f}};

static float doors(float t) {   // 0 shut, 1 open
    float o = 0;
    for (const Visit& v : VISITS) o = std::max(o, smooth(v.open, v.open + .65f, t) * (1 - smooth(v.shut, v.shut + .55f, t)));
    return o;
}
static int visit(float t) { return t < 3.9f ? 0 : t < 8.6f ? 1 : t < 13.2f ? 2 : 3; }
static float lamp(float t) {   // the car's own light: it dies on the way up and never quite comes back
    float v = 1;
    if (t > 12.75f) v = (std::fmod(t * 11, 1.f) > .45f && t < 13.15f) ? .75f : (t < 13.15f ? .25f : .1f);
    return v;
}

// ---- The ghost ---------------------------------------------------------------------------------------------------
// The sheet: a dome head, sides that flare, and a hem of waves that move.
static void sheet(float cx, float top, float w, float h, float t, float lean, C hi, C lo, float a) {
    float r = w * .5f, foot = top + h;
    paint(cx - w, top, cx + w, foot + 40, [=](float x, float y) {
        float v = clamp01((y - top) / h);
        float axis = cx + lean * (1 - v) * w * .5f;
        float half = y < top + r ? std::sqrt(std::max(0.f, r * r - (top + r - y) * (top + r - y))) : r * (1 + .28f * smooth(.45f, 1, v));
        float side = std::fabs(x - axis) - half;
        float hem = foot - 26 + 26 * std::fabs(std::sin((x - cx) / w * 3.14159f * 3.6f + t * 2.6f));
        return std::max(side, std::max(y - hem, top - y));
    }, [=](float x, float y) {
        float u = clamp01((x - (cx - r)) / w), v = clamp01((y - top) / h);
        C c = mix(hi, lo, clamp01(u * .75f + v * .45f - .1f));
        float fold = std::max(0.f, std::sin((x - cx) / w * 3.14159f * 3.6f + t * 2.6f)) * smooth(.55f, 1, v);
        return mix(c, lo, fold * .5f);
    }, a);
}

struct Face { float eye = 1, pupil = 1, grin = 0, teeth = 0, sad = 0, sparkle = 0, blush = .25f, smile = 0, tear = 0; };

static void face(float cx, float cy, float s, const Face& f, float lookX, float a) {
    C ink = hex(0x1d2140);
    for (float side : {-1.f, 1.f}) {
        float ex = cx + side * 68 * s + lookX * 14 * s, ey = cy;
        float rx = 30 * s * (1 + .9f * f.sparkle), ry = 42 * s * (1 + .65f * f.sparkle) * f.eye;
        if (f.smile > .5f) {   // eyes closed in happy arches
            for (int i = 0; i < 12; ++i) {
                float a0 = 3.34f + i * .23f, a1 = a0 + .23f;
                line(ex + std::cos(a0) * 34 * s, ey + 12 * s + std::sin(a0) * 34 * s, ex + std::cos(a1) * 34 * s, ey + 12 * s + std::sin(a1) * 34 * s, 8 * s, ink, a);
            }
        } else {
            oval(ex, ey, rx, std::max(5 * s, ry), ink, a);
            if (f.sparkle > .1f) {
                oval(ex - 18 * s, ey - 24 * s * f.eye, 20 * s * f.sparkle, 24 * s * f.sparkle * f.eye, hex(0xffffff), a);
                oval(ex + 18 * s, ey + 26 * s * f.eye, 10 * s * f.sparkle, 10 * s * f.sparkle * f.eye, hex(0xffffff), a);
            } else if (f.eye > .4f) oval(ex - 8 * s + lookX * 4 * s, ey - 13 * s, 8 * s * f.pupil, 11 * s * f.pupil, hex(0xffffff), a);
        }
        if (f.sad > .05f) line(ex - side * 36 * s, ey - 74 * s, ex + side * 30 * s, ey - 74 * s + 30 * s * f.sad, 7 * s, ink, a * f.sad);
        oval(cx + side * 128 * s, cy + 62 * s, 34 * s, 19 * s, hex(0xff8fa8), a * f.blush, 14);
    }
    float my = cy + 92 * s;
    if (f.grin > .02f) {   // the practiced grin: far too wide, far too many teeth
        float gw = 150 * s * f.grin, gh = 92 * s * f.grin;
        auto mouth = [=](float x, float y) {
            float u = (x - cx) / gw, top = my - 14 * s - 30 * s * u * u, bot = my - 14 * s + gh * std::max(0.f, 1 - u * u);
            return std::max({std::fabs(x - cx) - gw, top - y, y - bot});
        };
        paint(cx - gw, my - 60 * s, cx + gw, my + gh, mouth, flat(ink), a);
        if (f.teeth > 0)
            for (int i = -4; i < 4; ++i) {
                float x = cx + (i + .5f) * gw / 4.3f, u = (x - cx) / gw, top = my - 14 * s - 30 * s * u * u;
                float bot = my - 14 * s + gh * std::max(0.f, 1 - u * u);
                tri(x - gw / 9.5f, top + 1, x + gw / 9.5f, top + 1, x, top + (bot - top) * .46f, hex(0xfff6e0), a * f.teeth);
                tri(x - gw / 11, bot - 2, x + gw / 11, bot - 2, x, bot - (bot - top) * .34f, hex(0xfff6e0), a * f.teeth);
            }
    } else if (f.smile > .5f) {
        oval(cx, my, 40 * s, 30 * s, ink, a);
        box(cx - 50 * s, my - 40 * s, cx + 50 * s, my - 6 * s, 2, hex(0xe9eeff), a);
    } else {
        float bend = f.sad * 16 * s;
        line(cx - 26 * s, my + bend, cx, my - bend * .4f, 7 * s, ink, a);
        line(cx, my - bend * .4f, cx + 26 * s, my + bend, 7 * s, ink, a);
    }
    if (f.tear > 0) {
        float y = cy + 45 * s + 90 * s * f.tear;
        oval(cx - 96 * s, y, 13 * s, 19 * s, hex(0x6fb8ff), a);
    }
}

struct Ghost { float x, top, lean, shrink; };

static Ghost ghostAt(float t) {
    Ghost g{325, 1100, 0, 0};
    g.top += 12 * std::sin(t * 2.3f);
    // It droops after every scream, and leans toward each door that opens.
    float droop = smooth(1.9f, 2.7f, t) * (1 - smooth(3.3f, 3.8f, t)) + smooth(6.5f, 7.2f, t) * (1 - smooth(7.7f, 8.2f, t)) + smooth(11.3f, 12.0f, t) * (1 - smooth(15.8f, 16.3f, t));
    g.top += 55 * droop;
    g.lean = .28f * (smooth(.2f, .8f, t) * (1 - smooth(1.2f, 1.5f, t))) - .12f * droop;
    // At the top it backs away from the child, then comes forward.
    float hide = smooth(14.8f, 15.2f, t) * (1 - smooth(15.8f, 16.4f, t));
    g.x -= 90 * hide;
    g.shrink = .14f * hide;
    g.lean -= .25f * hide;
    return g;
}

// The ghost from behind: all we ever see of it directly.
static void ghostBack(float t, float fade) {
    Ghost g = ghostAt(t);
    float w = 385 * (1 - g.shrink), h = 550 * (1 - g.shrink), top = g.top + 550 * g.shrink;
    oval(g.x, 1662, 190, 34, hex(0x0a0c18), .35f * fade, 40);
    float hail = 0;
    for (float at : {.15f, 5.05f, 9.65f}) hail = std::max(hail, smooth(at, at + .25f, t) * (1 - smooth(at + .85f, at + 1.15f, t)));
    for (float side : {-1.f, 1.f}) {
        float hold = side > 0 ? smooth(17.3f, 17.7f, t) : 0;   // the hand the child takes
        float x0 = g.x + side * w * .42f, y0 = top + h * .5f;
        float bye = smooth(19.5f, 19.85f, t) * (1 - smooth(20.5f, 20.85f, t));
        float up = side > 0 ? hail : bye;
        limb(x0, y0, x0 + side * (60 + 60 * hold + 45 * up) + 30 * up * std::sin(t * 16), y0 + 90 - 40 * hold - 240 * up, 42, 26, mix(hex(0xeef2ff), hex(0xaab6e8), side > 0 ? .5f : .1f), fade);
    }
    sheet(g.x, top, w, h, t, g.lean, hex(0xf8faff), hex(0x9aa8e0), fade);
    // A seam and a small patch, so that it reads as a back.
    float px = g.x + g.lean * w * .2f + 56, py = top + h * .60f;
    box(px - 30, py - 28, px + 30, py + 28, 8, hex(0xc9d2f4), fade);
    for (int i = 0; i < 4; ++i) {
        line(px - 38 + i * 22, py - 34, px - 28 + i * 22, py - 34, 3, hex(0x6d78ac), fade);
        line(px - 38 + i * 22, py + 34, px - 28 + i * 22, py + 34, 3, hex(0x6d78ac), fade);
    }
}

// ---- Its face, in the mirror of the shut doors --------------------------------------------------------------------
static void mirrored(float t, float a) {
    Face f;
    float lookX = 0, tilt = 0;
    float cx = 560, top = 640;
    int v = visit(t);
    if (t < 3.45f) f.sad = .9f, f.eye = .75f, lookX = -.5f;
    else if (t < 5.0f) {   // try one: the big smile
        float k = spring(3.55f, .35f, t);
        f.sad = .9f * (1 - smooth(3.45f, 3.7f, t)); f.grin = k; f.teeth = clamp01(k); f.eye = 1.05f; f.blush = .1f; f.pupil = .7f;
    } else if (v == 1) f.sad = .9f, f.eye = .7f, lookX = -.4f;
    if (t >= 8.0f && t < 10.0f) {   // try two: the soft eyes
        float k = spring(8.05f, .35f, t);
        f = Face(); f.sparkle = std::max(0.f, k); f.blush = .25f + .7f * clamp01(k);
        tilt = .22f * k; f.sad = .9f * (1 - smooth(8.0f, 8.25f, t));
        f.eye = 1 - .9f * clamp01(1 - std::fabs(t - 8.75f) / .09f) - .9f * clamp01(1 - std::fabs(t - 9.0f) / .09f);
    } else if (t >= 10.0f) {
        f = Face(); f.sad = 1; f.eye = .6f; lookX = -.2f; f.tear = smooth(12.3f, 13.2f, t);
    }
    if (t > 18.6f) {   // the smile it never had to practice
        f = Face(); f.smile = 1; f.blush = .85f; tilt = .12f * smooth(19.2f, 19.8f, t); cx = 430;
    }
    float bob = ghostAt(t).top - 1100;
    sheet(cx, top + bob, 470, 740, t, tilt, hex(0xeef2ff), hex(0x9daada), a * .93f);
    face(cx + tilt * 80, top + 235 + bob, 1.05f, f, lookX, a);
}

// ---- People -------------------------------------------------------------------------------------------------------
struct Fright { float eye, mouth, jump, shake; };
static Fright fright(float t, float at) {
    float k = spring(at, .22f, t);
    float j = t > at ? std::max(0.f, std::sin(clamp01((t - at) / .5f) * 3.14159f)) : 0;
    float sh = t > at ? 9 * std::sin(t * 55) * std::exp(-(t - at) * 1.2f) : 0;
    return {1 + .9f * k, k, 90 * j, sh};
}

static void head(float x, float y, float r, C skin, const Fright& f, float lookX, float happy = 0) {
    C ink = hex(0x241a26);
    oval(x, y, r, r * 1.05f, skin);
    for (float side : {-1.f, 1.f}) {
        float ex = x + side * r * .38f, ey = y - r * .08f;
        if (f.mouth > .1f) {
            oval(ex, ey, r * .17f * f.eye, r * .19f * f.eye, hex(0xffffff));
            oval(ex + lookX * r * .05f, ey, r * .055f, r * .055f, ink);
            line(ex - r * .22f, ey - r * (.45f + .18f * f.mouth), ex + r * .22f, ey - r * (.45f + .18f * f.mouth) - side * r * .1f, r * .045f, ink);
        } else if (happy > .5f) {
            line(ex - r * .16f, ey + r * .03f, ex, ey - r * .11f, r * .05f, ink);
            line(ex, ey - r * .11f, ex + r * .16f, ey + r * .03f, r * .05f, ink);
        } else {
            oval(ex + lookX * r * .1f, ey, r * .085f, r * .11f, ink);
            oval(ex + lookX * r * .1f - r * .025f, ey - r * .035f, r * .028f, r * .03f, hex(0xffffff));
        }
        oval(x + side * r * .62f, y + r * .25f, r * .17f, r * .1f, hex(0xff7a80), .45f, 8);
    }
    if (f.mouth > .1f) {
        oval(x, y + r * .52f, r * .25f * f.mouth, r * .38f * f.mouth, ink);
        oval(x, y + r * .72f, r * .14f * f.mouth, r * .12f * f.mouth, hex(0xd8506a));
    } else if (happy > .5f) {
        oval(x, y + r * .42f, r * .34f, r * .27f, ink);
        box(x - r * .4f, y + r * .1f, x + r * .4f, y + r * .4f, 2, skin);
        oval(x, y + r * .6f, r * .16f, r * .07f, hex(0xd8506a));
    } else
        line(x - r * .2f, y + r * .48f, x + r * .2f, y + r * .48f, r * .045f, ink);
}

// Floor 2, an office: a man with a paper cup.
static void office(float t) {
    paint(DX0, DY0, DX1, DY1, [](float, float) { return -1.f; }, grad(hex(0xcfe3da), hex(0xa9c6bd), DY0, DY1));
    for (int i = 0; i < 3; ++i) {
        float x = DX0 + 40 + i * 300;
        box(x, 560, x + 230, 880, 10, hex(0xf4fbff));
        for (int k = 0; k < 7; ++k) box(x + 8, 580 + k * 42, x + 222, 590 + k * 42, 2, hex(0xb8d4e0));
    }
    box(DX0, 1360, DX1, DY1, 0, hex(0x6d8a86));
    box(830, 1180, 930, 1380, 20, hex(0xe8e8e4));            // a water cooler
    box(840, 1030, 920, 1185, 30, hex(0x7cc4f0), .9f);
    Fright f = fright(t, 1.05f);
    float walk = 1 - smooth(-.3f, .9f, t);
    float x = 690 + 150 * walk + f.shake + 60 * smooth(1.6f, 2.4f, t), y = -f.jump + 12 * std::fabs(std::sin(t * 9)) * walk;
    float swing = std::sin(t * 9) * 60 * walk;
    limb(x - 45, 1270 + y, x - 50 + swing, 1470 + y * .5f, 38, 30, hex(0x2c3048));
    limb(x + 45, 1270 + y, x + 50 - swing, 1470 + y * .5f, 38, 30, hex(0x2c3048));
    limb(x, 1020 + y, x, 1240 + y, 108, 96, hex(0x4a5a8c));
    tri(x - 44, 930 + y, x + 44, 930 + y, x, 1060 + y, hex(0xf6f6fa));
    tri(x - 14, 965 + y, x + 14, 965 + y, x, 1130 + y - 60 * f.mouth, hex(0xd8404a));
    head(x, 800 + y - 20 * f.mouth, 128, hex(0xf2b990), f, -1);
    for (int i = -3; i <= 3; ++i) {   // hair, which stands up
        float a = i * .28f, len = 34 + 100 * f.mouth;
        limb(x + std::sin(a) * 105, 800 + y - 20 * f.mouth - std::cos(a) * 118, x + std::sin(a) * (110 + len), 800 + y - 20 * f.mouth - std::cos(a) * (120 + len), 30, 4, hex(0x5a3626));
    }
    float up = clamp01(f.mouth);
    for (float side : {-1.f, 1.f}) {
        float hx = x + side * mixf(120, 215, up), hy = mixf(1150, 760, up) + y;
        if (side < 0) {
            float sip = smooth(.12f, .48f, t) * (1 - smooth(.78f, 1.02f, t));
            hx += 100 * sip, hy -= 245 * sip;
        }
        limb(x + side * 88, 1010 + y, hx, hy, 34, 26, hex(0x4a5a8c));
        oval(hx, hy, 34, 34, hex(0xf2b990));
    }
    // The cup: in his hand, then in the air, spilling.
    float u = t - 1.05f;
    float sip = smooth(.12f, .48f, t) * (1 - smooth(.78f, 1.02f, t));
    float cx = x - 135 + 100 * sip, cy = 1120 + y - 245 * sip;
    if (u > 0) cx = 555 - 90 * u, cy = 1090 - 620 * u + 900 * u * u;
    if (cy < 1500) {
        box(cx - 34, cy - 45, cx + 34, cy + 45, 8, hex(0xfafafa));
        box(cx - 35, cy - 8, cx + 35, cy + 20, 2, hex(0xc86a3c));
        if (u > 0)
            for (int i = 0; i < 9; ++i) oval(cx + (hash(i) - .5f) * 260 * u, cy - 60 - 140 * u * hash(i, 2) + 300 * u * u, 16 - i, 18 - i, hex(0x7a4324));
    }
}

// Floor 3, a gym: a very large person with a dumbbell.
static void gym(float t) {
    paint(DX0, DY0, DX1, DY1, [](float, float) { return -1.f; }, grad(hex(0xff9a4a), hex(0xc8452e), DY0, DY1));
    for (int i = 0; i < 6; ++i) tri(DX0 + i * 190 - 100, DY0, DX0 + i * 190 - 10, DY0, DX0 + i * 190 - 330, 1360, hex(0xffb050), .5f);
    box(DX0, 1360, DX1, DY1, 0, hex(0x3a2638));
    for (int i = 0; i < 3; ++i) {
        box(130 + i * 26, 1120 + i * 80, 320 - i * 26, 1145 + i * 80, 8, hex(0x46304a));
        for (float sx : {130.f, 290.f}) oval(sx + (sx < 200 ? i * 26 : -i * 26), 1132 + i * 80, 30, 45, hex(0x2a1c30));
    }
    Fright f = fright(t, 5.65f);
    float x = 700 + f.shake, y = -f.jump;
    float hop = t > 6.35f ? std::fabs(std::sin((t - 6.35f) * 11)) * 70 : 0;   // hopping on one foot
    y -= hop;
    C skin = hex(0x9a5b3c), shirt = hex(0x1fb59a);
    limb(x - 55, 1230 + y, x - 70, 1440 + y * .6f, 42, 30, skin);
    limb(x + 55, 1230 + y, x + 75 + (hop > 0 ? 40 : 0), 1440 + y - (hop > 0 ? 70 : 0), 42, 30, skin);
    box(x - 110, 1160 + y, x + 110, 1285 + y, 30, hex(0x2b2b44));
    limb(x, 940 + y, x, 1160 + y, 165, 92, shirt);
    head(x, 745 + y - 25 * f.mouth, 108, skin, f, -1);
    box(x - 112, 660 + y - 25 * f.mouth, x + 112, 694 + y - 25 * f.mouth, 14, hex(0xffe04a));   // headband
    box(x - 70, 824 + y - 25 * f.mouth, x + 70, 838 + y - 25 * f.mouth, 7, hex(0x3a2016), 1 - clamp01(f.mouth));   // mustache
    float curl = .5f + .5f * std::sin(t * 7);
    float up = clamp01(f.mouth);
    float lx = mixf(x - 215, x - 250, up), ly = mixf(mixf(1060, 900, curl), 690, up) + y;
    limb(x - 150, 930 + y, x - 235, 1070 + y - 120 * up, 58, 40, skin);
    limb(x - 235, 1070 + y - 120 * up, lx, ly, 42, 30, skin);
    limb(x + 150, 930 + y, x + 235, 1060 + y - 180 * up, 58, 40, skin);
    limb(x + 235, 1060 + y - 180 * up, x + mixf(150, 240, up), mixf(1160, 690, up) + y, 42, 30, skin);
    oval(x + mixf(150, 240, up), mixf(1160, 690, up) + y, 36, 36, skin);
    float u = t - 5.65f;
    float bx = lx, by = ly;
    if (u > 0) bx = 485 + 110 * std::min(u, .7f), by = std::min(1430.f, 960 + 100 * u + 1500 * u * u);
    line(bx - 75, by, bx + 75, by, 14, hex(0xd8dce8));
    for (float s : {-1.f, 1.f}) box(bx + s * 62 - 24, by - 58, bx + s * 62 + 24, by + 58, 14, hex(0x23202e));
    oval(lx, ly, 36, 36, skin);
    if (t > 6.3f && t < 6.8f)
        for (int i = 0; i < 6; ++i) {
            float a = i * 1.05f, k = (t - 6.3f) * 2;
            line(545 + std::cos(a) * 110 * k + 40, 1420 + std::sin(a) * 60 * k, 545 + std::cos(a) * 170 * k + 40, 1420 + std::sin(a) * 90 * k, 8, hex(0xffe9a0), 1 - k);
        }
}

// Floor 4, a castle: a knight, very brave until the visor.
static void castle(float t) {
    paint(DX0, DY0, DX1, DY1, [](float, float) { return -1.f; }, grad(hex(0x4a4468), hex(0x2c2844), DY0, DY1));
    for (int j = 0; j < 12; ++j)
        for (int i = -1; i < 7; ++i) {
            float x = DX0 + i * 170 + (j % 2) * 85, y = DY0 + j * 82;
            box(x + 5, y + 5, x + 165, y + 77, 12, mix(hex(0x5a5478), hex(0x6c648a), hash(i + 9, j)), .8f);
        }
    for (float tx : {200.f, 885.f}) {
        box(tx - 12, 800, tx + 12, 900, 5, hex(0x5a3a28));
        float fl = 8 * std::sin(t * 17 + tx);
        glow(tx, 760, 150, hex(0xff9030), .55f);
        oval(tx, 765, 28, 52 + fl, hex(0xffa030));
        oval(tx, 782, 14, 28 + fl * .5f, hex(0xffe060));
    }
    box(DX0, 1360, DX1, DY1, 0, hex(0x231f36));
    Fright f = fright(t, 10.35f);
    float rattle = t > 10.8f ? 7 * std::sin(t * 48) : 0;
    float x = 690 + f.shake + rattle + 70 * smooth(11.0f, 11.6f, t), y = -f.jump * .5f;
    C steel = hex(0xb9c2d8), dark = hex(0x6a7392);
    float duck = 40 * smooth(10.9f, 11.3f, t);
    limb(x - 50, 1230 + y, x - 62 + 30 * smooth(10.9f, 11.3f, t), 1450 + y * .5f, 40, 34, dark);
    limb(x + 50, 1230 + y, x + 62 - 30 * smooth(10.9f, 11.3f, t), 1450 + y * .5f, 40, 34, dark);
    y += duck;
    limb(x, 980 + y, x, 1200 + y, 128, 92, steel);
    line(x, 960 + y, x, 1180 + y, 6, dark);
    oval(x, 1040 + y, 30, 30, hex(0xd83c4c));
    float shut = spring(10.62f, .2f, t);
    float hy = 790 + y;
    // The plume, the helmet, the face, then the visor that slams over it.
    for (int i = 0; i < 5; ++i) limb(x + i * 8, hy - 118, x + 50 + i * 30 + 12 * std::sin(t * 6 + i), hy - 235 + i * 26, 16, 24, hex(0xe0364c));
    oval(x, hy, 132, 142, steel);
    if (shut < .99f) {
        head(x, hy + 14, 92, hex(0xe8a882), f, -1);
        if (t < 10.35f) box(x - 55, hy + 42, x + 55, hy + 56, 7, hex(0x6a3a20));
    }
    float vy = mixf(hy - 190, hy + 10, clamp01(shut)) + 14 * std::max(0.f, shut - 1);
    box(x - 118, vy - 80, x + 118, vy + 90, 40, hex(0xd2d9ea));
    box(x - 90, vy - 30, x + 90, vy - 6, 10, hex(0x1c1830));
    for (int i = -2; i <= 2; ++i) box(x + i * 30 - 6, vy + 20, x + i * 30 + 6, vy + 70, 6, dark);
    if (shut > .9f)   // two frightened eyes in the slit
        for (float s : {-1.f, 1.f}) oval(x + s * 34 + 5 * std::sin(t * 30), vy - 18, 11, 9, hex(0xffffff));
    float up = clamp01(f.mouth);
    float sx = mixf(x - 190, x - 120, up), sy = mixf(880, 1090, up) + y;   // the hand
    limb(x - 112, 960 + y, sx, sy, 40, 30, dark);
    float u = std::max(0.f, t - 10.45f);
    float ang = -1.62f * smooth(0, .5f, u);
    float px = x - 190 + 40 * std::min(u, .5f), py = std::min(1440.f, 880 + 1700 * u * u);
    line(px, py, px + std::sin(ang) * 270, py - std::cos(ang) * 270, 13, hex(0xeef2ff));
    line(px - 40 * std::cos(ang), py - 40 * std::sin(ang), px + 40 * std::cos(ang), py + 40 * std::sin(ang), 10, hex(0xd8a840));
    oval(sx, sy, 32, 32, steel);
    float shx = mixf(x + 165, x - 40, smooth(10.9f, 11.25f, t)), shy = 1060 + y;
    limb(x + 112, 960 + y, shx, shy, 40, 30, dark);
    oval(shx, shy, 95, 125, hex(0x3a66c8));
    box(shx - 12, shy - 90, shx + 12, shy + 90, 6, hex(0xffd860));
    box(shx - 70, shy - 30, shx + 70, shy - 6, 6, hex(0xffd860));
}

// The child of the top floor. `x` is its middle, `s` its scale, `back` turns it to face the doors with the ghost.
static void child(float t, float x, float feet, float s, float happy, bool back) {
    C skin = hex(0xc98660), pj = hex(0x5a7ae0), hair = hex(0x35201c);
    float y = feet;
    auto Y = [&](float v) { return y - v * s; };
    for (float side : {-1.f, 1.f}) {
        limb(x + side * 40 * s, Y(160), x + side * 45 * s, Y(30), 32 * s, 26 * s, pj);
        oval(x + side * 50 * s, Y(16), 40 * s, 22 * s, hex(0xf0b04a));
    }
    limb(x, Y(300), x, Y(160), 72 * s, 80 * s, pj);
    for (int i = 0; i < 9; ++i) oval(x + (hash(i, 5) - .5f) * 110 * s, Y(150 + hash(i, 6) * 170), 9 * s, 9 * s, hex(0xfff0a0));
    if (back) {
        oval(x, Y(430), 108 * s, 112 * s, hair);
        for (float side : {-1.f, 1.f}) oval(x + side * 92 * s, Y(505), 40 * s, 40 * s, hair);
        float hx = x - 135 * s;   // the hand that holds the ghost's
        limb(x - 62 * s, Y(285), hx, Y(215), 27 * s, 20 * s, pj);
        oval(hx, Y(212), 24 * s, 24 * s, skin);
        limb(x + 62 * s, Y(285), x + 92 * s, Y(190), 27 * s, 20 * s, pj);
        oval(x + 105 * s, Y(160), 36 * s, 42 * s, hex(0xb8864c));   // the bear, hanging
        oval(x + 105 * s, Y(214), 27 * s, 26 * s, hex(0xb8864c));
        for (float side : {-1.f, 1.f}) oval(x + 105 * s + side * 20 * s, Y(236), 11 * s, 11 * s, hex(0xb8864c));
        return;
    }
    for (float side : {-1.f, 1.f}) oval(x + side * 92 * s, Y(505), 40 * s, 40 * s, hair);
    oval(x, Y(440), 110 * s, 112 * s, hair);
    Fright calm{1, 0, 0, 0};
    head(x, Y(415), 92 * s, skin, calm, -.8f, happy);
    oval(x - 38 * s, Y(508), 70 * s, 30 * s, hair);
    oval(x + 45 * s, Y(505), 62 * s, 30 * s, hair);
    // The bear in one arm, the dead flashlight in the other.
    float bx = x - 60 * s, by = Y(235);
    oval(bx, by, 50 * s, 58 * s, hex(0xb8864c));
    oval(bx, by - 68 * s, 40 * s, 37 * s, hex(0xb8864c));
    for (float side : {-1.f, 1.f}) oval(bx + side * 30 * s, by - 100 * s, 16 * s, 16 * s, hex(0xb8864c));
    for (float side : {-1.f, 1.f}) oval(bx + side * 13 * s, by - 74 * s, 6 * s, 6 * s, hex(0x241a26));
    oval(bx, by - 54 * s, 17 * s, 13 * s, hex(0xf0d8b0));
    limb(x - 66 * s, Y(285), bx + 10 * s, by + 14 * s, 27 * s, 20 * s, pj);
    float reach = smooth(16.9f, 17.4f, t);
    float fx = x + mixf(105, -150, reach) * s, fy = Y(mixf(210, 250, reach));
    limb(x + 62 * s, Y(285), fx, fy, 27 * s, 20 * s, pj);
    if (reach < .5f) {
        limb(fx - 5 * s, fy, fx - 95 * s, fy - 20 * s, 24 * s, 32 * s, hex(0xd8404a));
        oval(fx - 98 * s, fy - 21 * s, 14 * s, 32 * s, hex(0x8a90a8));
    }
    oval(fx, fy, 24 * s, 24 * s, skin);
}

// Top floor: a hall with the power out. A window, a moon, and nothing that shines.
static void hall(float t) {
    paint(DX0, DY0, DX1, DY1, [](float, float) { return -1.f; }, grad(hex(0x8a6a8c), hex(0x5c4668), DY0, DY1));
    for (int i = 0; i < 9; ++i) box(DX0 + i * 110 + 30, DY0, DX0 + i * 110 + 60, 1360, 0, hex(0xa07c96), .45f);
    box(170, 610, 410, 930, 20, hex(0xe8d8c0));
    box(188, 628, 392, 912, 8, hex(0x243468));
    oval(330, 700, 42, 42, hex(0xfff2c0));
    oval(348, 688, 38, 38, hex(0x243468));
    for (int i = 0; i < 9; ++i) oval(205 + hash(i, 1) * 170, 640 + hash(i, 2) * 250, 3.5f, 3.5f, hex(0xffffff), .6f + .4f * std::sin(t * 4 + i));
    line(290, 628, 290, 912, 6, hex(0xe8d8c0));
    line(188, 770, 392, 770, 6, hex(0xe8d8c0));
    box(DX0, 1360, DX1, DY1, 0, hex(0x6a4438));
    for (int i = 0; i < 6; ++i) line(DX0 + i * 180, 1360, DX0 + i * 180 - 60, DY1, 3, hex(0x4a2c28));
}

// ---- The car ------------------------------------------------------------------------------------------------------
static void digit(int n, float x, float y, C c) {
    static const int SEG[6] = {0, 0b0110000, 0b1101101, 0b1111001, 0b0110011, 0b1011011};
    const float P[7][4] = {{-1, -2, 1, -2}, {1, -2, 1, 0}, {1, 0, 1, 2}, {-1, 2, 1, 2}, {-1, 0, -1, 2}, {-1, -2, -1, 0}, {-1, 0, 1, 0}};
    if (n == 1) {
        line(x + 2, y - 26, x + 2, y + 26, 6, c);
        line(x + 2, y - 26, x - 11, y - 14, 6, c);
        return;
    }
    for (int i = 0; i < 7; ++i)
        if (SEG[n] & (0b1000000 >> i)) line(x + P[i][0] * 14, y + P[i][1] * 13, x + P[i][2] * 14, y + P[i][3] * 13, 6, c);
}

static float floorAt(float t) {
    return 2 + smooth(3.3f, 4.5f, t) + smooth(7.9f, 9.1f, t) + smooth(12.5f, 13.9f, t);
}

static void car(float t) {
    float open = doors(t), slide = open * (DX1 - DX0) / 2;
    float mid = (DX0 + DX1) / 2;
    // The two leaves.
    for (int side = 0; side < 2; ++side) {
        float x0 = side ? mid + slide : DX0, x1 = side ? DX1 : mid - slide;
        if (x1 - x0 < 1) continue;
        clip(x0, DY0, x1, DY1);
        float shift = side ? slide : -slide;
        paint(x0, DY0, x1, DY1, [](float, float) { return -1.f; }, [=](float x, float y) {
            float u = x - shift;
            float brush = .025f * std::sin(u * .9f) * std::sin(u * .137f) + .12f * std::exp(-std::pow((u + y * .35f - 900) / 90, 2.f)) + .07f * std::exp(-std::pow((u + y * .35f - 1180) / 40, 2.f));
            C c = mix(hex(0x6c7894), hex(0x3c465e), (y - DY0) / (DY1 - DY0));
            return C{c.r + brush, c.g + brush, c.b + brush};
        });
        if (open < .3f) {
            float seen = 1 - open / .3f;
            mirrored(t, seen * .9f);
            float in = smooth(18.8f, 19.2f, t);
            if (in > 0) {   // the child beside it, in the same steel
                child(t, 760, 1420, 1.3f, 1, false);
                box(DX0, DY0, DX1, DY1, 0, hex(0x6c7894), 1 - .8f * in);
            }
            paint(x0, DY0, x1, DY1, [](float, float) { return -1.f; }, flat(hex(0xdfe8ff)), 0);
            for (float at : {700.f, 1330.f}) limb(at - 40, 540, at - 340, 1420, 34, 34, hex(0xdfe8ff), .09f * seen);
        }
        line(side ? x0 + 3 : x1 - 3, DY0, side ? x0 + 3 : x1 - 3, DY1, 4, hex(0x1c2238));
        clip();
    }
    // The walls around the doorway.
    auto wall = [](float x, float y) {
        float panel = std::fmod(x + 24, 126.f) < 4 ? -.05f : 0;
        C c = mix(hex(0xb0784c), hex(0x6a3e34), clamp01(y / 1500));
        return C{c.r + panel, c.g + panel, c.b + panel};
    };
    paint(0, 0, W, DY0, [](float, float) { return -1.f; }, wall);
    paint(0, DY0, DX0, DY1, [](float, float) { return -1.f; }, wall);
    paint(DX1, DY0, W, DY1, [](float, float) { return -1.f; }, wall);
    C brass = hex(0xe8bc6c);
    box(DX0 - 26, DY0 - 26, DX1 + 26, DY0, 6, brass);
    box(DX0 - 26, DY0, DX0, DY1, 4, brass);
    box(DX1, DY0, DX1 + 26, DY1, 4, brass);
    // The floor numbers; the lit one travels while the doors are shut.
    box(160, 278, 920, 404, 62, hex(0x2a1c26));
    float at = floorAt(t);
    for (int n = 1; n <= 5; ++n) {
        float x = 250 + (n - 1) * 145, lit = clamp01(1 - std::fabs(at - n));
        glow(x, 341, 72, hex(0xffb030), lit * .65f);
        oval(x, 341, 50, 50, mix(hex(0x4a3440), hex(0xffd868), lit));
        digit(n, x, 341, mix(hex(0xb89890), hex(0x3a2010), lit));
    }
    // Buttons on the right wall.
    box(1004, 900, 1062, 1180, 20, brass);
    for (int i = 0; i < 4; ++i) oval(1033, 1135 - i * 64, 19, 19, floorAt(t) > i + 1.5f ? hex(0xfff0a0) : hex(0x6a4a30));
    // The floor of the car.
    paint(0, DY1, W, H, [](float, float) { return -1.f; }, [](float x, float y) {
        float z = 260 / (y - DY1 + 110), u = (x - 540) * z / 150, v = z * 3.3f;
        bool odd = (int(std::floor(u)) + int(std::floor(v))) & 1;
        return mix(odd ? hex(0x7a3440) : hex(0x8e424c), hex(0x3a1c2c), clamp01((y - DY1) / 500));
    });
    box(0, DY1 - 4, W, DY1 + 14, 4, brass);
    // The ceiling lamp.
    float l = lamp(t);
    glow(540, 70, 330, hex(0xffe0a8), .5f * l);
    oval(540, 40, 190, 50, mix(hex(0x6a5a50), hex(0xfff4d8), l));
}

// The dark: everything dims, except where the ghost's own light reaches.
static void darken(float amount, float gx, float gy, float reach, float warm) {
    if (amount <= 0 && warm <= 0) return;
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            float dx = (x - gx) / reach, dy = (y - gy) / (reach * 1.15f);
            float lit = std::exp(-std::pow(dx * dx + dy * dy, 1.6f));
            C& p = img[size_t(y) * W + x];
            float amb = 1 - amount;
            float r = mixf(amb * .8f, 1.02f, lit), g = mixf(amb * .85f, 1.02f, lit), b = mixf(amb * 1.25f, 1.08f, lit);
            p = {p.r * r, p.g * g, p.b * b};
            p = mix(p, C{p.r * 1.22f + .05f, p.g * 1.1f + .025f, p.b * .9f}, warm);
        }
}

static void exclaim(float t, float at, float x, float y) {
    if (t < at || t > at + 1.1f) return;
    float k = spring(at, .25f, t) * (1 - smooth(at + .9f, at + 1.1f, t));
    for (int i = -1; i <= 1; ++i) {
        float px = x + i * 74 * k, py = y + std::abs(i) * 34, lean = i * 30 * k;
        limb(px + lean, py - 85 * k, px + lean * .3f, py - 10, 25 * k, 12 * k, hex(0x2a1020));
        oval(px, py + 34, 18 * k, 18 * k, hex(0x2a1020));
        limb(px + lean, py - 85 * k, px + lean * .3f, py - 10, 17 * k, 6 * k, hex(0xffe04a));
        oval(px, py + 34, 11 * k, 11 * k, hex(0xffe04a));
    }
}

static void frame(float t) {
    int v = visit(t);
    float open = doors(t);
    clip(DX0, DY0, DX1, DY1);
    if (open > 0) {
        if (v == 0) office(t);
        else if (v == 1) gym(t);
        else if (v == 2) castle(t);
        else {
            hall(t);
            if (t < 17.55f) child(t, mixf(720, 690, smooth(16.4f, 17.0f, t)) + 6 * std::sin(t * 37) * (1 - smooth(15.6f, 15.9f, t)), 1450 + 40 * smooth(16.4f, 17.0f, t), 1.0f + .12f * smooth(16.4f, 17.0f, t), smooth(15.85f, 16.05f, t), false);
        }
    }
    clip();
    car(t);
    if (v == 0) exclaim(t, 1.1f, 880, 650);
    if (v == 1) exclaim(t, 5.7f, 880, 620);
    if (v == 2) exclaim(t, 10.4f, 500, 660);
    // After the child has walked in, it stands beside the ghost, its back to us.
    float in = smooth(17.85f, 18.5f, t);
    Ghost g = ghostAt(t);
    float kidX = mixf(690, 640, in), kidFeet = 1490 + 170 * in, kidS = 1.12f + .03f * in;
    bool arrived = t >= 17.55f;
    // The dark of the top floor, and before it the dying lamp.
    float l = lamp(t);
    float dark = (1 - l) * .55f;
    float top = v == 3 ? smooth(14.0f, 14.4f, t) : 0;
    dark = mixf(dark, .66f, top);
    float grow = smooth(15.75f, 17.4f, t);
    float shy = smooth(14.8f, 15.2f, t) * (1 - smooth(15.6f, 16.0f, t));   // it tries to dim itself
    float reach = 300 + 40 * std::sin(t * 3) * .3f + 430 * grow - 110 * shy;
    float warm = .55f * smooth(17.0f, 18.2f, t);
    if (l < 1) darken(dark * (1 - .75f * warm), g.x + 120 * grow, g.top + 180 - 120 * grow, reach, warm);
    if (l < 1) glow(g.x, g.top + 240, 260 + 160 * grow, hex(0x8fb0ff), (.38f - .2f * shy) * (1 - .6f * warm));
    else glow(g.x, g.top + 260, 250, hex(0xa8c0ff), .16f);
    ghostBack(t, 1);
    if (arrived) {
        float turn = smooth(17.55f, 17.95f, t);
        SQX = kidX, SQK = std::max(.36f, std::fabs(std::cos(turn * 3.14159f)));
        child(t, kidX, kidFeet - 40 * std::sin(turn * 3.14159f), kidS, 1, turn >= .5f);
        SQK = 1;
    }
    if (v == 3 && t > 14.3f && t < 16.1f) {
        // Before the light finds the child: two eyes in the dark, and a flashlight that only clicks.
        float a = smooth(14.45f, 14.7f, t) * (1 - smooth(15.9f, 16.05f, t));
        float blink = 1 - clamp01(1 - std::fabs(t - 15.2f) / .09f) - clamp01(1 - std::fabs(t - 15.65f) / .09f);
        float shake = 6 * std::sin(t * 37) * (1 - smooth(15.6f, 15.9f, t));
        // Each click lights the child's face for a moment, and dies.
        for (float at : {14.7f, 15.2f, 15.65f}) {
            float k = clamp01(1 - std::fabs(t - at - .1f) / .16f) * (std::fmod(t * 17, 1.f) > .3f ? 1.f : .4f);
            glow(722, 1090, 170, hex(0xffd890), .5f * k);
            glow(733, 1240, 40, hex(0xfff0c0), k);
        }
        for (float side : {-1.f, 1.f}) {
            float ex = 720 + shake + side * 35, ey = 1450 - 415 - 92 * .08f;
            oval(ex - 4, ey, 19, 24 * std::max(.1f, blink), hex(0xffffff), a);
            oval(ex - 11, ey, 10, 13 * std::max(.1f, blink), hex(0x141020), a);
            line(ex - 20, ey - 36 - side * 9, ex + 14, ey - 36 + side * 9, 5, hex(0xb8a8d8), a);
        }
        float drop = std::fmod(std::max(0.f, t - 14.6f), 1.1f);
        oval(720 + shake + 58, 1062 + 60 * drop * drop, 9, 14, hex(0x8fd0ff), a * (1 - smooth(.8f, 1.1f, drop)));
        oval(720 + shake, 1082, 13, 8 + 3 * std::sin(t * 23), hex(0x9a80b0), a);
    }
    // A vignette holds the eye in the car.
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            float dx = (x - 540) / 1000.f, dy = (y - 960) / 1500.f;
            float k = 1 - .45f * std::max(0.f, dx * dx + dy * dy - .1f);
            C& p = img[size_t(y) * W + x];
            p = {p.r * k, p.g * k, p.b * k};
        }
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
