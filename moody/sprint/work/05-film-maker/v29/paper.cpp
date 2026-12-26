// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V29, "One paper bird": papel picado banners in the wind. A bird cut into the biggest banner tugs at its bridges, a
// gust tears it out, it climbs past the other banners, turning over like paper, and the last gust brings a bird out of every one of them.
//
// Everything is flat paper drawn from signed distances. A sheet is a distance function in its own coordinates (negative
// on paper); coverage is that distance measured against a pixel, and its shadow is the same function read at an offset
// with a wider edge, so a hole that is punched is punched in the light too, after recipe 286 of C++ 3D Styles
// (petergpt and contributors, MIT). The wind moves a sheet by bending the coordinates it is read at. The gusts fall at
// 0, 7.5, and 13.5 s and the last chord at 18 s: where the track written for this film puts them, less the two
// seconds `make.py` cuts from its climb.
//
//   paper FIRST COUNT > frames.rgb     (30 fps, 1080x1920, packed RGB)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f;

struct V2 { float x, y; };
V2 operator+(V2 a, V2 b) { return {a.x + b.x, a.y + b.y}; }
V2 operator-(V2 a, V2 b) { return {a.x - b.x, a.y - b.y}; }
V2 operator*(V2 a, float k) { return {a.x * k, a.y * k}; }
float dot(V2 a, V2 b) { return a.x * b.x + a.y * b.y; }
float len(V2 a) { return std::sqrt(dot(a, a)); }

struct RGB { float r, g, b; };
RGB rgb(int hex) { return {((hex >> 16) & 255) / 255.f, ((hex >> 8) & 255) / 255.f, (hex & 255) / 255.f}; }
RGB operator*(RGB a, float k) { return {a.r * k, a.g * k, a.b * k}; }
RGB mix(RGB a, RGB b, float k) { return {a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k}; }

float clamp01(float x) { return std::clamp(x, 0.f, 1.f); }
float smooth(float a, float b, float x) { x = clamp01((x - a) / (b - a)); return x * x * (3 - 2 * x); }
float hash(int a, int b = 0) {
    uint32_t h = uint32_t(a) * 374761393u + uint32_t(b) * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return float(h ^ (h >> 16)) / 4294967296.f;
}

float circle(V2 p, V2 c, float r) { return len(p - c) - r; }
float segment(V2 p, V2 a, V2 b, float r) {
    V2 pa = p - a, ba = b - a;
    return len(pa - ba * clamp01(dot(pa, ba) / dot(ba, ba))) - r;
}
float ellipse(V2 p, V2 c, float rx, float ry) {
    V2 q = p - c;
    float k = len({q.x / rx, q.y / ry});
    return (k - 1) * std::min(rx, ry);
}
float polygon(V2 p, const V2* v, int n) {
    float d = dot(p - v[0], p - v[0]), s = 1;
    for (int i = 0, j = n - 1; i < n; j = i++) {
        V2 e = v[j] - v[i], w = p - v[i], b = w - e * clamp01(dot(w, e) / dot(e, e));
        d = std::min(d, dot(b, b));
        bool c0 = p.y >= v[i].y, c1 = p.y < v[j].y, c2 = e.x * w.y > e.y * w.x;
        if ((c0 && c1 && c2) || (!c0 && !c1 && !c2)) s = -s;
    }
    return s * std::sqrt(d);
}

// The bird, 440 units from beak to tail, facing right; `flap` runs from -1 (wing down) to 1 (wing up).
float bird(V2 p, float flap, bool blink = false) {
    if (std::fabs(p.x) > 300 || std::fabs(p.y) > 300) return 100;
    float d = ellipse(p, {-10, 20}, 120, 72);
    d = std::min(d, circle(p, {112, -36}, 58));
    const V2 beak[] = {{160, -60}, {228, -34}, {158, -10}};
    d = std::min(d, polygon(p, beak, 3));
    const V2 tail[] = {{-100, 0}, {-232, -62}, {-188, 8}, {-236, 72}, {-96, 56}};
    d = std::min(d, polygon(p, tail, 5));
    float up = -150 * flap;
    const V2 wing[] = {{52, 2}, {10, up * .72f - 6}, {-48, up}, {-58, up * .62f + 4}, {-108, up * .66f + 8}, {-92, up * .28f + 22},
                       {-126, up * .26f + 34}, {-60, 30}};
    float w = polygon(p, wing, 8);
    // A cut line parts the wing from the body.
    d = std::max(d, -(std::fabs(w) - 7));
    d = std::min(d, w);
    for (int i = 0; i < 3; ++i) d = std::max(d, -segment(p, {-52.f + 34 * i, 66}, {-36.f + 34 * i, 50}, 6));
    d = std::max(d, -(blink ? segment(p, {108, -46}, {142, -46}, 5) : circle(p, {126, -46}, 15)));
    if (!blink) d = std::min(d, circle(p, {129, -46}, 7));
    return d;
}

// How hard the wind blows: a breeze, and three gusts that hit at once and die away.
float wind(float t) {
    float g = .35f;
    for (float at : {0.f, 7.5f, 13.5f})
        if (t >= at - .15f) g += smooth(at - .15f, at + .15f, t) * std::exp(-std::max(0.f, t - at) * .75f) * 1.15f;
    return g * (1 - .75f * smooth(18.f, 19.5f, t));
}
// The wind summed over time, so that a gust speeds the flutter up without ever jumping its phase.
float phase(float t) {
    float p = 0;
    for (float s = 0; s < t; s += 1.f / 60) p += (2.2f + 5.5f * wind(s)) / 60;
    return p;
}

struct Flag {
    V2 top;        // middle of the top edge, in the world
    float w, h;
    int color, motif, seed;
};

constexpr float WINDOW_Y = 430, WINDOW_R = 285; // of the hero banner, in its 760 by 900 units

// How far the captive bird has pulled itself from the middle of its window, on the eighth notes of the track.
V2 hero_tug(float t) {
    float tug = smooth(3.4f, 4.0f, t) * (1 - smooth(7.3f, 7.5f, t)), beat = std::sin(t * PI * 4);
    // Each pull reaches further than the one before.
    float reach = 24 + 46 * smooth(4.0f, 7.3f, t);
    return {10 + tug * reach * beat, tug * reach * .45f * std::fabs(beat)};
}

// The banner's paper in 760 by 900 units, with x from its middle. `motif` 0 is the hero's bird.
float banner(V2 p, const Flag& f, float t) {
    float scallop = 862 + 34 * std::fabs(std::sin(p.x * PI / 95));
    float d = std::max({std::fabs(p.x) - 380, -p.y, p.y - scallop});
    if (d > 60) return d;
    auto cut = [&](float hole) { d = std::max(d, -hole); };
    // Along the string and above the fringe.
    float cx = std::fmod(p.x + 380 + 7600, 76.f) - 38;
    cut(circle({cx, p.y - 44}, {0, 0}, 17));
    cut(circle({cx, p.y - 852}, {0, 0}, 15));
    cut(std::fabs(cx) * .9f + std::fabs(p.y - 795) * .55f - 26);
    cut(segment({cx, p.y}, {-20, 100}, {0, 82}, 6));
    cut(segment({cx, p.y}, {20, 100}, {0, 82}, 6));
    // Diamonds down both sides.
    float cy = std::fmod(p.y - 40 + 760, 92.f) - 46;
    if (p.y > 110 && p.y < 760) cut(std::fabs(std::fabs(p.x) - 335) * .9f + std::fabs(cy) * .65f - 24);
    // Rosettes in the corners.
    for (V2 at : {V2{-245, 165}, V2{245, 165}, V2{-245, 715}, V2{245, 715}}) {
        V2 q = p - at;
        float r = len(q), a = std::atan2(q.y, q.x);
        if (r < 90) {
            cut(std::max(r - 44 - 18 * std::cos(8 * a), 17 - r));
            cut(circle(q, {0, 0}, 8));
        }
    }
    V2 q = p - V2{0, WINDOW_Y};
    float r = len(q), a = std::atan2(q.y, q.x);
    // Teardrops around the window.
    float step = PI / 12, sector = a - step * std::floor(a / step + .5f);
    V2 s{r * std::cos(sector), r * std::sin(sector)};
    if (std::floor(a / step + .5f) != 6 && std::floor(a / step + .5f) != -6) cut(segment(s, {WINDOW_R + 30, 0}, {WINDOW_R + 56, 0}, 13));
    float window = r - WINDOW_R - 8 * std::cos(20 * a);
    if (f.motif == 0) { // the hero: the bird sits in its window, held by bridges until the second gust
        cut(window);
        if (t < 7.5f) {
            // The bridges that hold the bird, each breaking in turn as it pulls.
            V2 b = hero_tug(t);
            const V2 from[] = {{-270, -110}, {265, -110}, {-270, 90}, {60, 290}, {250, 145}};
            const V2 to[] = {{-95, -10}, {120, -40}, {-150, 50}, {0, 75}, {100, 20}};
            const float breaks[] = {4.0f, 5.0f, 6.0f, 6.5f, 7.0f};
            float bridges = 100;
            for (int i = 0; i < 5; ++i)
                if (t < breaks[i]) bridges = std::min(bridges, segment(q, from[i], to[i] + b, 13));
            d = std::min(d, std::max(bridges, window - 6));
        }
    } else if (f.motif == 1) { // a sun
        float sun = std::min(r - 120, std::max(r - 215 - 55 * std::cos(12 * a), 150 - r));
        cut(std::max(window, -sun));
        cut(circle(q, {0, 0}, 70));
        d = std::min(d, circle(q, {0, 0}, 32));
    } else if (f.motif == 2) { // a flower
        float petals = r - 120 - 130 * std::fabs(std::cos(3 * a));
        cut(std::max(window, -petals));
        cut(circle(q, {0, 0}, 58));
        cut(std::max(std::fabs(std::sin(3 * a)) * r - 7, std::max(80 - r, r - 190)));
    } else { // the hole a bird left, or has not left yet
        float open = t < 13.5f + .12f * (f.seed % 6) ? 0 : 1;
        float b = bird(q * (1 / 1.08f), .45f) * 1.08f;
        cut(open ? window : std::max(window, -b));
    }
    return d;
}

struct Canvas {
    std::vector<RGB> px = std::vector<RGB>(size_t(W) * H);
};

// Lay one piece of paper over the picture, throwing its shadow first. `sdf` takes screen pixels and answers in them.
template <class F>
void lay(Canvas& c, int x0, int y0, int x1, int y1, F sdf, RGB color, float shadow, float lift, float alpha = 1) {
    int sx = int(lift * .65f), sy = int(lift);
    x0 = std::max(0, x0), y0 = std::max(0, y0);
    int xs = std::min(W, x1 + sx + 30), ys = std::min(H, y1 + sy + 30);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = y0; y < ys; ++y)
        for (int x = x0; x < xs; ++x) {
            RGB& out = c.px[size_t(y) * W + x];
            V2 p{x + .5f, y + .5f};
            float d = sdf(p);
            float cover = clamp01(.5f - d) * alpha;
            if (cover < 1 && shadow > 0) {
                float soft = 4 + lift * .28f;
                float ds = sdf(p - V2{float(sx), float(sy)});
                out = out * (1 - shadow * clamp01(.5f - ds / soft));
            }
            if (cover > 0) {
                // A pale cut core along every edge, and the grain of the sheet.
                float grain = (hash(x / 2, y / 2) - .5f) * .05f;
                float edge = clamp01(1 + d / 3.f);
                RGB paper = mix(color * (1 + grain), RGB{1, .97f, .92f}, edge * .25f);
                out = mix(out, paper, cover);
            }
        }
}

struct Cam {
    V2 at;    // the world point in the middle of the screen
    float zoom, depth;
    V2 screen(V2 w) const { return {(w.x - at.x * depth - 540 * (1 - depth)) * zoom + 540, (w.y - at.y * depth - 960 * (1 - depth)) * zoom + 960}; }
    V2 world(V2 s) const { return {(s.x - 540) / zoom + at.x * depth + 540 * (1 - depth), (s.y - 960) / zoom + at.y * depth + 960 * (1 - depth)}; }
};

void draw_flag(Canvas& c, const Flag& f, const Cam& cam, float t, float ph, float back) {
    float unit = f.w / 760, gust = wind(t);
    V2 top = cam.screen(f.top);
    float k = unit * cam.zoom, half = 420 * k, tall = 930 * k;
    if (top.x + half < -120 || top.x - half > W + 120 || top.y + tall < -120 || top.y > H + 120) return;
    float turn = ph + f.seed * 1.7f;
    auto local = [&](V2 s) {
        V2 p = (s - top) * (1 / k);
        float v = std::clamp(p.y / 900, 0.f, 1.2f), u = p.x / 760;
        p.x -= gust * 62 * v * std::sqrt(v) * (.7f + std::sin(turn - v * 3.2f + u * 2));
        p.y += gust * 46 * v * std::sin(turn * .8f + u * 5.5f - v * 2);
        return p;
    };
    int x0 = int(top.x - half - 90 * k), x1 = int(top.x + half + 140 * k), y0 = int(top.y - 70 * k), y1 = int(top.y + tall + 60 * k);
    float lift = 46 * cam.zoom;
    int sx = int(lift * .65f), sy = int(lift), xa = std::max(0, x0), ya = std::max(0, y0);
    int xb = std::min(W, x1 + sx), yb = std::min(H, y1 + sy);
    RGB base = rgb(f.color);
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = ya; y < yb; ++y)
        for (int x = xa; x < xb; ++x) {
            RGB& out = c.px[size_t(y) * W + x];
            V2 s{x + .5f, y + .5f}, p = local(s);
            float d = banner(p, f, t) * k;
            float cover = clamp01(.5f - d);
            if (cover < 1) {
                float ds = banner(local(s - V2{float(sx), float(sy)}), f, t) * k;
                out = out * (1 - .34f * clamp01(.5f - ds / 14));
            }
            if (cover <= 0) continue;
            float v = std::clamp(p.y / 900, 0.f, 1.2f), u = p.x / 760;
            // Folds: the slope of the same wave that moves the sheet, and the tissue's creases.
            float slope = std::cos(turn - v * 3.2f + u * 7);
            float crease = std::max(0.f, 1 - std::fabs(std::fmod(p.x + 3800, 190.f) - 95) / 4) + std::max(0.f, 1 - std::fabs(p.y - 450) / 4);
            float shade = 1 + slope * (.07f + .09f * std::min(gust, 1.2f)) * (.3f + v) + .05f * crease;
            float grain = (hash(int(p.x / 3 + 999), int(p.y / 3 + 999)) - .5f) * .07f;
            RGB paper = mix(base * (shade + grain), RGB{1, .95f, .88f}, clamp01(1 + d / 3.f) * .28f);
            out = mix(out, mix(paper, rgb(0x2a1a55), back), cover * .965f);
        }
}

void string_line(Canvas& c, const Cam& cam, float y_world, float sag) {
    auto sdf = [&](V2 s) {
        V2 w = cam.world(s);
        float u = (w.x - 540) / 900;
        return (std::fabs(w.y - (y_world + sag * (1 - u * u))) - 5) * cam.zoom;
    };
    V2 a = cam.screen({-400, y_world - 200}), b = cam.screen({1480, y_world + sag + 20});
    if (b.y < -40 || a.y > H + 40) return;
    lay(c, 0, int(a.y), W, int(b.y), sdf, rgb(0x3a1c2e), .25f, 30 * cam.zoom);
}

// A free bird: a sheet of its own, turned to `angle` and `size` pixels to a bird unit.
// One paper bird. `facing` runs from 1 (to the right) to -1: between them the sheet is seen at a slant, narrowing to its
// edge and opening again on the other side, its shadow with it.
void flyer(Canvas& c, V2 at, float size, float angle, float flap, int color, float facing, float lift, bool blink = false) {
    float r = 280 * size, ca = std::cos(angle), sa = std::sin(angle);
    const float wide = std::max(.06f, std::fabs(facing)), side = facing < 0 ? -1.f : 1.f;
    if (at.x + r < 0 || at.x - r > W || at.y + r < 0 || at.y - r > H) return;
    auto sdf = [&](V2 s) {
        V2 p = (s - at) * (1 / size);
        V2 q{(p.x * ca + p.y * sa) * side / wide, -p.x * sa + p.y * ca};
        float d = bird(q, flap, blink);
        if (wide < .999f) {
            // The squeeze bends distances; dividing by the slope brings the edge back to one pixel.
            float gx = (bird(q + V2{.5f, 0}, flap, blink) - d) * 2 / wide, gy = (bird(q + V2{0, .5f}, flap, blink) - d) * 2;
            float slope = std::sqrt(gx * gx + gy * gy);
            d = slope > .2f ? d / slope : d * wide;
        }
        return d * size;
    };
    lay(c, int(at.x - r), int(at.y - r), int(at.x + r), int(at.y + r), sdf, rgb(color), .32f, lift);
}

const int INK[] = {0xff2d84, 0xff7a00, 0x00b8a9, 0x8a3ffc, 0x9ad400, 0xffc400, 0xe8233f, 0x1f7ae0};

// The banners: four to a row, a row every 760 units upward; the hero hangs alone in front.
const Flag HERO{{540, 470}, 800, 947, 0xff2d84, 0, 0};

std::vector<Flag> rows() {
    std::vector<Flag> out;
    int seed = 1;
    for (int row = 0; row < 8; ++row) {
        float y = 1500.f - row * 640;
        for (int i = -1; i <= 3; ++i) {
            float x = i * 430.f + (row & 1 ? 215.f : 40.f);
            float u = (x - 540) / 900;
            float yy = y + 70 * (1 - u * u);
            if (row == 2 && i >= 0 && i <= 2) continue; // the hero's own place
            if (row == 1 && i >= 0 && i <= 2) yy += 60;
            int motif = seed % 3 == 0 ? 3 : 1 + seed % 2;
            out.push_back({{x, yy}, 390, 462, INK[(i + 1 + row * 3) % 8], motif, seed});
            ++seed;
        }
    }
    return out;
}

void sky(Canvas& c, const Cam& cam, float t) {
    float dusk = smooth(11, 17, t);
#pragma omp parallel for
    for (int y = 0; y < H; ++y) {
        float v = float(y) / H;
        RGB top = mix(rgb(0x2b4a9b), rgb(0x1b1450), dusk), low = mix(rgb(0xffb27a), rgb(0xff6a5c), dusk);
        RGB col = mix(top, low, smooth(.05f, 1.f, v));
        for (int x = 0; x < W; ++x) c.px[size_t(y) * W + x] = col * (1 + (hash(x / 3, y / 3) - .5f) * .045f);
    }
    // A cut paper sun behind everything.
    Cam far = cam;
    far.depth = .12f;
    V2 sun = far.screen({800, 800});
    auto rays = [&](V2 s) {
        V2 q = s - sun;
        float a = std::atan2(q.y, q.x) + t * .08f;
        return len(q) - 230 - 45 * std::cos(14 * a);
    };
    lay(c, int(sun.x - 290), int(sun.y - 290), int(sun.x + 290), int(sun.y + 290), rays, rgb(0xffd25a), .18f, 26);
    lay(c, int(sun.x - 200), int(sun.y - 200), int(sun.x + 200), int(sun.y + 200), [&](V2 s) { return circle(s, sun, 165); }, rgb(0xff9b45),
        .18f, 18);
    // Two streets of paper roofs, the near one sliding faster.
    for (int layer = 0; layer < 2; ++layer) {
        Cam town = cam;
        town.depth = layer ? .34f : .22f;
        float base = layer ? 1700.f : 1520.f;
        auto roofs = [&](V2 s) {
            V2 w = town.world(s);
            float cell = std::floor(w.x / 190), in = w.x - cell * 190 - 95;
            float h = 90 + 170 * hash(int(cell) + 50, layer);
            float peak = hash(int(cell) + 9, layer) > .5f ? std::fabs(in) * .6f : 40 * smooth(20, 90, std::fabs(in));
            float d = base - h + peak - w.y;
            // Lit windows are holes.
            float wx = std::fabs(in) - 34, wy = std::fabs(std::fmod(w.y - base + 1900, 90.f) - 45) - 16;
            if (w.y > base - h + 90 && hash(int(cell), int((w.y - base + 1900) / 90)) > .5f) d = std::max(d, -std::max(std::fabs(wx) - 14, wy));
            return d * town.zoom;
        };
        V2 a = town.screen({540, base - 300});
        if (a.y < H)
            lay(c, 0, int(a.y), W, H, roofs, mix(layer ? rgb(0x6b2a63) : rgb(0xa8507a), rgb(0x241043), dusk * .5f), .2f, 24);
    }
}

// Where the hero bird is once it is out, in world units, and how big.
V2 hero_path(float t) {
    struct K { float t; V2 p; };
    static const K keys[] = {{7.5f, {550, 900}}, {8.3f, {690, 800}}, {9.5f, {340, 420}},  {10.7f, {500, -300}},
                             {12.0f, {640, -1050}}, {13.5f, {540, -1760}}, {16.0f, {560, -1900}}, {18.0f, {540, -1840}},
                             {20.0f, {540, -1835}}};
    const int n = sizeof keys / sizeof keys[0];
    if (t <= keys[0].t) return keys[0].p;
    for (int i = 0; i + 1 < n; ++i)
        if (t < keys[i + 1].t) {
            float u = (t - keys[i].t) / (keys[i + 1].t - keys[i].t);
            V2 p0 = keys[std::max(0, i - 1)].p, p1 = keys[i].p, p2 = keys[i + 1].p, p3 = keys[std::min(n - 1, i + 2)].p;
            float u2 = u * u, u3 = u2 * u;
            return (p1 * 2 + (p2 - p0) * u + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * u2 + (p1 * 3 - p0 - p2 * 3 + p3) * u3) * .5f;
        }
    return keys[n - 1].p;
}

// Which way the hero faces once out: it turns twice in the climb, each turn six frames long.
float heading(float t) {
    float f = 1;
    f *= std::cos(PI * clamp01((t - 8.55f) / .2f));
    f *= std::cos(PI * clamp01((t - 9.85f) / .2f));
    return f;
}

Cam camera(float t) {
    Cam c{{540, 910}, 1.12f, 1};
    // Two bars close on the bird while it pulls, then back out in time for the gust.
    if (t >= 5.0f && t < 7.0f) {
        c.at = {545, 935};
        c.zoom = 1.64f + .1f * smooth(5.0f, 7.0f, t);
    } else if (t < 7.5f) {
        c.zoom = 1.16f - .12f * smooth(0, 1.2f, t) + .16f * smooth(3.0f, 7.4f, t);
        c.at = {540, 940 - 40 * smooth(3.0f, 7.4f, t)};
    } else {
        float out = smooth(7.5f, 9.2f, t);
        V2 lead = hero_path(t + .25f);
        float follow = smooth(7.5f, 9.0f, t);
        c.at = {540 + (lead.x - 540) * .25f * follow, 900 + (lead.y - 900) * follow + 60 * follow};
        c.zoom = 1.32f - .48f * out + .1f * smooth(16.0f, 19.0f, t);
    }
    return c;
}

void frame(int n, std::vector<uint8_t>& out) {
    float t = n / 30.f, ph = phase(t), gust = wind(t);
    Canvas c;
    Cam cam = camera(t);
    sky(c, cam, t);

    static const std::vector<Flag> flags = rows();
    Cam mid = cam;
    for (int row = 7; row >= 0; --row) {
        float y = 1500.f - row * 640;
        string_line(c, mid, y, 70);
        for (const Flag& f : flags)
            if (std::fabs(f.top.y - y) < 180) draw_flag(c, f, mid, t, ph, .16f);
    }
    string_line(c, cam, HERO.top.y - 62, 66);
    draw_flag(c, HERO, cam, t, ph, 0);

    float bob = std::sin(t * 2 * PI) * 10;
    // The hero: white paper, so it reads over every banner. In its window it rides the banner's wave.
    if (t < 7.5f) {
        float v = WINDOW_Y / 900, turn = ph + HERO.seed * 1.7f, unit = HERO.w / 760;
        V2 at = V2{0, WINDOW_Y} + hero_tug(t);
        at.x += gust * 62 * v * std::sqrt(v) * (.7f + std::sin(turn - v * 3.2f));
        at.y -= gust * 46 * v * std::sin(turn * .8f - v * 2);
        float beat = std::sin(t * PI * 4), flap = t < 3.4f ? .45f + .2f * beat * (t > 2) : .45f + .55f * beat;
        float lean = smooth(3.4f, 4.0f, t) * -.16f * beat;
        flyer(c, cam.screen(HERO.top + at * unit), 1.1f * unit * cam.zoom, .03f * std::sin(turn) + lean, flap, 0xfff6ea, 1, 30,
              t > 1.5f && t < 1.72f);
    } else {
        V2 p = hero_path(t), v = hero_path(t + .05f) - hero_path(t - .05f);
        float pop = smooth(7.5f, 8.1f, t);
        if (t < 7.75f) p = p + V2{0, -30 * std::sin((t - 7.5f) * 4 * PI)};
        float facing = heading(t);
        float angle = std::clamp(std::atan2(v.y, std::fabs(v.x) + 30) * .6f, -.55f, .4f) * facing;
        float flap = std::sin((t - 7.5f) * 2 * PI * (t < 18 ? 3 : 1.5f));
        float start = 1.1f * HERO.w / 760 * cam.zoom;
        float size = t < 8.6f ? start + (1.55f - start) * smooth(7.5f, 8.6f, t) : 1.55f - .15f * smooth(9, 11, t) + .1f * smooth(13.5f, 15, t);
        flyer(c, cam.screen(p + V2{0, t > 13.5f ? bob : 0}), size, angle, flap, 0xfff6ea, facing, 30 + 40 * pop);
    }
    // A bird from every banner that had a hole, then more on the wind, wheeling around the hero.
    if (t >= 13.5f) {
        V2 centre = cam.screen(hero_path(t));
        for (int i = 0; i < 46; ++i) {
            float born = 13.5f + .045f * i, age = t - born;
            if (age < 0) continue;
            float go = smooth(0, 1.6f, age);
            float ring = 250 + 600 * hash(i, 3), a = i * 2.39996f + (t - 13.5f) * (.9f - .35f * hash(i, 4)) * (1 - .8f * smooth(17.6f, 19, t));
            V2 to = centre + V2{std::cos(a) * ring * .9f, std::sin(a) * ring * 1.35f};
            V2 from{540 + (hash(i, 5) - .5f) * 1300, 300 + 1700 * hash(i, 6)};
            V2 p = from + (to - from) * go;
            float flap = std::sin((t * (2.5f + hash(i, 7)) + hash(i, 8)) * 2 * PI);
            float facing = std::clamp(-std::sin(a) * 6, -1.f, 1.f);
            flyer(c, p, .24f + .3f * hash(i, 9), .2f * std::sin(a * 2), flap, INK[i % 8], facing, 20 + 30 * hash(i, 10));
        }
    }
    // Scraps: what the bridges shed, and confetti on each gust.
    const V2 torn = cam.screen(HERO.top + V2{0, WINDOW_Y * HERO.w / 760});
    for (int i = 0; i < 90; ++i) {
        V2 p;
        float size = 9 + 14 * hash(i, 11);
        if (i < 40) {
            float age = t - 7.5f;
            if (age < 0 || age > 2.5f) continue;
            float a = hash(i, 12) * 2 * PI, speed = 280 + 620 * hash(i, 13);
            float reach = (1 - std::exp(-age * 3)) / 3;
            p = torn + V2{std::cos(a) * speed * reach * 3 * .55f, std::sin(a) * speed * reach * 3 * .55f + 240 * age * age};
        } else {
            float speed = 120 + 260 * hash(i, 14);
            p = {std::fmod(hash(i, 15) * 1300 + ph * speed * .5f, 1300.f) - 110,
                 std::fmod(hash(i, 16) * 2100 + ph * speed * .18f + 60 * std::sin(ph + i), 2100.f) - 90};
            size *= .7f + .5f * std::min(1.f, gust);
        }
        float a = ph * (1 + hash(i, 17)) + i, squash = std::fabs(std::cos(a * 1.7f)) * .8f + .2f;
        auto sdf = [&](V2 s) {
            V2 q = s - p;
            V2 r{q.x * std::cos(a) + q.y * std::sin(a), -q.x * std::sin(a) + q.y * std::cos(a)};
            return (std::fabs(r.x) + std::fabs(r.y) / squash - size) * .7f;
        };
        lay(c, int(p.x - size - 2), int(p.y - size - 2), int(p.x + size + 2), int(p.y + size + 2), sdf, rgb(INK[i % 8]), .2f, 18);
    }

    // Each bridge that snaps throws its own scraps, big enough to be seen.
    const V2 snapped[] = {{-200, -80}, {200, -75}, {-220, 70}, {40, 200}, {190, 100}};
    const float breaks[] = {4.0f, 5.0f, 6.0f, 6.5f, 7.0f};
    for (int b = 0; b < 5; ++b) {
        float age = t - breaks[b];
        if (age < 0 || age > .9f) continue;
        V2 from = cam.screen(HERO.top + (V2{0, WINDOW_Y} + snapped[b]) * (HERO.w / 760));
        for (int i = 0; i < 14; ++i) {
            float a = hash(i, 20 + b) * 2 * PI, far = (90 + 230 * hash(i, 30 + b)) * (1 - std::exp(-age * 5));
            V2 p = from + V2{std::cos(a) * far, std::sin(a) * far + 520 * age * age};
            float size = (16 + 18 * hash(i, 40 + b)) * (1 - age * .8f);
            auto sdf = [&](V2 s) { V2 q = s - p; return (std::fabs(q.x) + std::fabs(q.y) * 1.8f - size) * .6f; };
            lay(c, int(p.x - size - 2), int(p.y - size - 2), int(p.x + size + 2), int(p.y + size + 2), sdf,
                i % 3 ? rgb(0xff2d84) : rgb(0xfff6ea), .25f, 16);
        }
    }

    out.resize(size_t(W) * H * 3);
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            RGB k = c.px[size_t(y) * W + x];
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f, fall = 1.04f - .34f * (ux * ux + uy * uy);
            uint8_t* o = &out[(size_t(y) * W + x) * 3];
            o[0] = uint8_t(clamp01(k.r * fall) * 255 + .5f);
            o[1] = uint8_t(clamp01(k.g * fall) * 255 + .5f);
            o[2] = uint8_t(clamp01(k.b * fall) * 255 + .5f);
        }
}

} // namespace

int main(int argc, char** argv) {
    if (argc < 3) return std::fprintf(stderr, "usage: paper FIRST COUNT\n"), 2;
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
