// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V33, "One line": a mountain landscape in ink, drawn by one stroke that never lifts, and a bird that does.
//
// The whole drawing is a single polyline (`PATH`): a boat, its fisher, water, rocks, a pine, a house, a pagoda, the
// mountain and its folds, the sun, and last a bird. Time maps to arc length through `PACE`, so the brush tip is
// wherever the film needs it, and the camera stays on the tip until it pulls back as the summit is drawn. Ink is a
// distance field around the path, broken into bristle streaks along the stroke (the dry brush of ink wash, C++ 3D
// Styles recipe 473, petergpt and contributors, MIT); washes hang under the ridges and bleed in after the brush has
// passed; the paper is noise in world coordinates, so it moves with the camera. At `LIFT` the bird's part of the line
// leaves the paper and flies.
//
//   ink FIRST COUNT > frames.rgb     (30 fps, 1080x1920, packed RGB)
//   ink speed > speed.txt            (tip speed per frame, screen pixels)
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace {

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f, LIFT = 17.6f;

struct V2 { float x, y; };
V2 operator+(V2 a, V2 b) { return {a.x + b.x, a.y + b.y}; }
V2 operator-(V2 a, V2 b) { return {a.x - b.x, a.y - b.y}; }
V2 operator*(V2 a, float k) { return {a.x * k, a.y * k}; }
float dot(V2 a, V2 b) { return a.x * b.x + a.y * b.y; }
float len(V2 a) { return std::sqrt(dot(a, a)); }

struct RGB { float r, g, b; };
RGB rgb(int hex) { return {((hex >> 16) & 255) / 255.f, ((hex >> 8) & 255) / 255.f, (hex & 255) / 255.f}; }
RGB mix(RGB a, RGB b, float k) { return {a.r + (b.r - a.r) * k, a.g + (b.g - a.g) * k, a.b + (b.b - a.b) * k}; }

float clamp01(float x) { return std::clamp(x, 0.f, 1.f); }
float smooth(float a, float b, float x) { x = clamp01((x - a) / (b - a)); return x * x * (3 - 2 * x); }
float hash(int a, int b = 0) {
    uint32_t h = uint32_t(a) * 374761393u + uint32_t(b) * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return float(h ^ (h >> 16)) / 4294967296.f;
}
float noise(float x, float y) {
    int ix = int(std::floor(x)), iy = int(std::floor(y));
    float fx = x - ix, fy = y - iy, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
    float a = hash(ix, iy), b = hash(ix + 1, iy), c = hash(ix, iy + 1), d = hash(ix + 1, iy + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
float fbm(float x, float y) { return .55f * noise(x, y) + .3f * noise(x * 2.1f, y * 2.1f) + .15f * noise(x * 4.3f, y * 4.3f); }

// A section of the stroke: the time the brush finishes it, its width, how round its corners are (0 sharp, 1 a spline),
// how far a wash hangs under it, and its points. Each starts where the one before ends.
struct Part {
    float done, width, round, wash;
    std::vector<V2> at;
};

const std::vector<Part> PATH = {
    {.0f, 8, 1, 0, {{20, 1506}, {48, 1492}, {76, 1506}, {104, 1492}, {132, 1504}}},
    // The boat.
    {1.3f, 9, .25f, 0, {{150, 1484}, {162, 1462}, {188, 1500}, {212, 1520}, {326, 1520}, {356, 1494}, {394, 1446}, {330, 1466}, {236, 1472}}},
    // The fisher: rod out over the water, its line down and back, a straw hat.
    {2.4f, 7, .1f, 0, {{232, 1466}, {226, 1442}, {200, 1440}, {92, 1382}, {88, 1496}, {92, 1382}, {200, 1440}, {222, 1420}, {170, 1420},
                        {220, 1396}, {270, 1418}, {236, 1421}, {238, 1438}, {224, 1448}, {210, 1438}, {212, 1422}, {224, 1448},
                        {250, 1470}, {276, 1470}}},
    // Mast and sail.
    {3.9f, 8, .1f, 0, {{282, 1290}, {330, 1350}, {372, 1420}, {330, 1428}, {284, 1426}, {282, 1470}, {170, 1466}}},
    // Water under the hull, and the rocks.
    {4.9f, 8, 1, 0, {{150, 1508}, {180, 1546}, {215, 1532}, {250, 1548}, {290, 1534}, {330, 1548}, {370, 1532}, {420, 1546}, {470, 1528}}},
    {5.6f, 12, .3f, 90, {{492, 1484}, {532, 1470}, {556, 1438}, {604, 1430}, {628, 1454}, {650, 1450}}},
    // The pine: up the trunk, down its boughs.
    {6.9f, 10, .2f, 0, {{662, 1370}, {650, 1290}, {668, 1215}, {636, 1256}, {600, 1262}, {652, 1266}, {620, 1306}, {576, 1320}, {660, 1308},
                        {628, 1356}, {570, 1380}, {662, 1358}, {730, 1330}, {676, 1330}, {670, 1360}, {676, 1452}, {718, 1440}, {766, 1432}}},
    // The house with its door.
    {8.4f, 9, .06f, 0, {{768, 1350}, {718, 1360}, {752, 1340}, {846, 1266}, {940, 1340}, {974, 1360}, {922, 1348}, {920, 1430}, {874, 1430},
                        {872, 1374}, {826, 1374}, {824, 1430}, {768, 1430}, {768, 1452}, {880, 1448}, {1000, 1442}, {1064, 1394}}},
    // Back across the foot of the mountain.
    {9.5f, 10, .8f, 150, {{1030, 1304}, {940, 1236}, {860, 1228}, {770, 1244}, {650, 1156}, {560, 1186}, {440, 1112}, {370, 1138}, {290, 1074}}},
    // A pagoda on its crag.
    {10.7f, 7, .08f, 0, {{258, 1064}, {256, 1022}, {292, 1026}, {236, 996}, {176, 1026}, {210, 1022}, {212, 994}, {264, 994}, {284, 998},
                         {236, 968}, {190, 998}, {214, 994}, {218, 966}, {256, 966}, {236, 942}, {218, 966}, {236, 942}, {236, 906},
                         {236, 942}, {256, 966}, {256, 1022}, {204, 1040}, {160, 1070}, {120, 1130}, {44, 1170}}},
    // The great ridge.
    {13.4f, 18, .35f, 330, {{26, 1086}, {92, 984}, {148, 920}, {200, 892}, {262, 790}, {330, 764}, {398, 696}, {462, 652}, {508, 560},
                            {548, 532}, {584, 604}, {624, 592}, {700, 716}, {764, 744}, {830, 866}, {900, 902}, {962, 998}, {1056, 1066}}},
    // Its folds.
    {14.8f, 10, .5f, 110, {{950, 1056}, {868, 968}, {826, 1000}, {744, 912}, {712, 932}, {664, 824}, {604, 794}, {560, 654}, {540, 718},
                           {480, 796}, {500, 846}, {420, 940}, {440, 976}, {330, 960}, {236, 952}}},
    // The sun.
    {16.0f, 9, 1, 0, {{150, 930}, {100, 830}, {196, 744}, {138, 690}, {140, 614}, {202, 568}, {278, 590}, {306, 660}, {270, 730},
                      {196, 744}, {144, 700}, {146, 628}, {188, 574}}},
    // Across the sky, and the bird.
    // Which curls into a cloud.
    {16.6f, 6, 1, 0, {{270, 540}, {370, 548}, {420, 506}, {478, 500}, {496, 534}, {462, 548}, {446, 524}, {520, 476}, {620, 476},
                      {690, 520}, {700, 600}}},
    {17.4f, 12, .55f, 0, {{728, 658}, {774, 628}, {812, 640}, {838, 682}, {866, 634}, {912, 600}, {968, 606}}},
};

struct Sample {
    V2 p;
    float s, width, time, wash;
};
std::vector<Sample> line;
size_t bird_from = 0;

// Flatten `PATH` into samples three units apart, each with the time the brush passes it.
void build() {
    std::vector<V2> all;
    for (const Part& part : PATH) all.insert(all.end(), part.at.begin(), part.at.end());
    size_t base = 0;
    float s = 0, start = -.45f;
    for (size_t k = 0; k < PATH.size(); ++k) {
        const Part& part = PATH[k];
        if (k + 1 == PATH.size()) bird_from = line.size();
        std::vector<V2> dense;
        std::vector<float> where;
        for (size_t j = base; j < base + part.at.size(); ++j) {
            if (j == 0) continue;
            V2 p0 = all[j > 1 ? j - 2 : 0], p1 = all[j - 1], p2 = all[j], p3 = all[std::min(j + 1, all.size() - 1)];
            int n = std::max(1, int(len(p2 - p1) / 3));
            for (int i = 1; i <= n; ++i) {
                float u = float(i) / n, u2 = u * u, u3 = u2 * u;
                V2 curve = (p1 * 2 + (p2 - p0) * u + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * u2 + (p1 * 3 - p0 - p2 * 3 + p3) * u3) * .5f;
                V2 straight = p1 + (p2 - p1) * u;
                dense.push_back(straight + (curve - straight) * part.round);
            }
        }
        float total = 0;
        V2 last = base ? all[base - 1] : all[0];
        for (V2 p : dense) where.push_back(total += len(p - last)), last = p;
        float done = k == 0 ? .15f : part.done;
        V2 before = base ? all[base - 1] : all[0];
        for (size_t i = 0; i < dense.size(); ++i) {
            V2 d = dense[i] - (i ? dense[i - 1] : before);
            float l = len(d) + 1e-3f;
            s += l;
            // A brush presses on the way down and lightens on the way up.
            float press = .78f + .34f * std::max(0.f, d.y / l) + .42f * (noise(s * .02f, 3.f) - .5f);
            float ramp = smooth(0, 60, s);
            line.push_back({dense[i], s, part.width * press * (.45f + .55f * ramp), start + (done - start) * where[i] / total, part.wash});
        }
        start = done;
        base += part.at.size();
    }
}

size_t drawn(float t) {
    return std::upper_bound(line.begin(), line.end(), t, [](float v, const Sample& a) { return v < a.time; }) - line.begin();
}
V2 tip(float t) {
    size_t i = std::min(drawn(t), line.size() - 1);
    if (i == 0) return line[0].p;
    const Sample &a = line[i - 1], &b = line[i];
    return a.p + (b.p - a.p) * clamp01((t - a.time) / std::max(1e-4f, b.time - a.time));
}

// The handle leans the way the tip is heading, so that it stays off what is already drawn.
float lean(float t) {
    float sum = 0;
    for (int i = -12; i <= 12; ++i) sum += std::tanh((tip(t + i * .05f + .03f).x - tip(std::max(0.f, t + i * .05f - .03f)).x) * .25f);
    return std::clamp(sum / 9 + .25f, -1.f, 1.f);
}

struct Camera {
    V2 look;
    float zoom;
    V2 screen(V2 p) const { return (p - look) * zoom + V2{W / 2.f, H / 2.f}; }
    V2 world(V2 q) const { return (q - V2{W / 2.f, H / 2.f}) * (1 / zoom) + look; }
};

// The camera rides a mean of where the tip is and is about to be, then pulls back to the whole sheet.
Camera camera(float t) {
    V2 sum{0, 0};
    float weight = 0;
    for (int i = -14; i <= 14; ++i) {
        float w = 15 - std::abs(i);
        sum = sum + tip(std::max(0.f, t + i * .05f)) * w;
        weight += w;
    }
    V2 follow = sum * (1 / weight);
    float near = 3.5f - .4f * smooth(0, 3, t) - .5f * smooth(8.4f, 10, t);
    float out = smooth(10.3f, 13.5f, t);
    const V2 whole{540, 1012};
    float zoom = near * std::pow(.93f / near, out) * (1 + .025f * smooth(18, 22, t));
    float pull = smooth(10.1f, 12.9f, t);
    // The tip sits a little under the middle while the camera is close.
    V2 look = follow + V2{0, -140 / zoom} + (whole - follow - V2{0, -140 / zoom}) * pull;
    return {look, zoom};
}

std::vector<float> wash_a, wash_t;
constexpr int WW = 1080, WH = 1920;

void washes() {
    wash_a.assign(size_t(WW) * WH, 0);
    wash_t.assign(size_t(WW) * WH, 0);
    for (const Sample& a : line) {
        if (a.wash <= 0) continue;
        for (int x = std::max(0, int(a.p.x) - 3); x <= std::min(WW - 1, int(a.p.x) + 3); ++x) {
            float reach = a.wash * (.65f + .7f * fbm(x * .018f, a.p.y * .006f));
            for (int y = std::max(0, int(a.p.y)); y < std::min(WH, int(a.p.y + reach)); ++y) {
                float u = (y - a.p.y) / reach;
                float v = (1 - u) * (1 - u) * (.35f + .75f * fbm(x * .03f, y * .012f)) * (a.wash > 200 ? .62f : .34f);
                size_t i = size_t(y) * WW + x;
                if (v > wash_a[i]) wash_a[i] = v, wash_t[i] = a.time;
            }
        }
    }
}

struct Canvas {
    std::vector<RGB> px = std::vector<RGB>(size_t(W) * H);
    void over(int x, int y, RGB c, float a) {
        RGB& k = px[size_t(y) * W + x];
        k = mix(k, c, a);
    }
};

// A round-ended stroke from `a` to `b` whose radius goes from `ra` to `rb`, antialiased, in screen pixels.
void capsule(Canvas& c, V2 a, V2 b, float ra, float rb, RGB color, float alpha, float soft = 1) {
    float r = std::max(ra, rb) + soft;
    int x0 = std::max(0, int(std::min(a.x, b.x) - r)), x1 = std::min(W - 1, int(std::max(a.x, b.x) + r));
    int y0 = std::max(0, int(std::min(a.y, b.y) - r)), y1 = std::min(H - 1, int(std::max(a.y, b.y) + r));
    V2 ba = b - a;
    float bb = std::max(1e-4f, dot(ba, ba));
    for (int y = y0; y <= y1; ++y)
        for (int x = x0; x <= x1; ++x) {
            V2 pa = V2{x + .5f, y + .5f} - a;
            float h = clamp01(dot(pa, ba) / bb), d = len(pa - ba * h) - (ra + (rb - ra) * h);
            float v = clamp01(.5f - d / soft);
            if (v > 0) c.over(x, y, color, v * alpha);
        }
}

// The path up to sample `n` as ink coverage, the strongest segment winning so that joints do not darken.
void stroke(std::vector<float>& ink, const Camera& cam, size_t n) {
    for (size_t i = 1; i < n; ++i) {
        const Sample &a = line[i - 1], &b = line[i];
        V2 p = cam.screen(a.p), q = cam.screen(b.p);
        float ra = a.width * cam.zoom * .62f, rb = b.width * cam.zoom * .62f, r = std::max(ra, rb) * 1.25f + 2;
        int x0 = std::max(0, int(std::min(p.x, q.x) - r)), x1 = std::min(W - 1, int(std::max(p.x, q.x) + r));
        int y0 = std::max(0, int(std::min(p.y, q.y) - r)), y1 = std::min(H - 1, int(std::max(p.y, q.y) + r));
        if (x0 > x1 || y0 > y1) continue;
        V2 qp = q - p;
        float qq = std::max(1e-4f, dot(qp, qp)), l = std::sqrt(qq);
        // How dry the brush runs here: streaks open where it moves fast and close where it rests.
        float dry = .08f + .5f * smooth(.45f, .8f, noise(a.s * .006f, 7.f));
        for (int y = y0; y <= y1; ++y)
            for (int x = x0; x <= x1; ++x) {
                V2 v = V2{x + .5f, y + .5f} - p;
                float h = clamp01(dot(v, qp) / qq), rad = ra + (rb - ra) * h;
                V2 off = v - qp * h;
                float d = len(off);
                if (d > rad * 1.25f + 1) continue;
                float u = (off.x * qp.y - off.y * qp.x) / (l * rad + 1e-3f), s = a.s + (b.s - a.s) * h;
                float fray = (noise(s * .25f, u * 3 + 11) - .5f) * .34f * rad;
                float edge = clamp01((rad + fray - d) / 1.6f + .5f);
                float hair = noise(s * .012f, u * 7.5f + 31) * .75f + noise(s * .11f, u * 17.f) * .25f;
                float body = 1 - smooth(dry + .06f, dry - .1f, hair) * (.35f + .65f * clamp01(std::fabs(u)));
                float value = edge * body * (.9f + .1f * noise(s * .05f, u * 2));
                float& k = ink[size_t(y) * W + x];
                k = std::max(k, value);
            }
    }
}

const RGB INKC = rgb(0x15131a), RED = rgb(0xc8402c), PAPER = rgb(0xf1e8d5);

// The bird once it has left the paper: two swept wings and a body, in the same ink.
void flyer(Canvas& c, V2 at, float size, float flap) {
    auto wing = [&](float side) {
        V2 last = at;
        for (int i = 1; i <= 16; ++i) {
            float u = i / 16.f;
            V2 p = at + V2{side * u * 150, -std::sin(u * PI * .8f) * 62 - flap * u * u * 85} * size;
            float ra = (15 - 12 * (u - 1.f / 16)) * size, rb = (15 - 12 * u) * size;
            capsule(c, last, p, ra, rb, INKC, .96f);
            last = p;
        }
    };
    wing(-1);
    wing(1);
    capsule(c, at + V2{-6, -10} * size, at + V2{6, 26} * size, 17 * size, 8 * size, INKC, 1);
}

// The brush itself, standing on the tip: tuft, ferrule, and bamboo handle, with its shadow.
void brush(Canvas& c, V2 at, float size, float lean) {
    V2 dir{.52f * lean, -std::sqrt(1 - .27f * lean * lean)};
    for (int shadow = 1; shadow >= 0; --shadow) {
        V2 o = shadow ? V2{46, 26} * size : V2{0, 0};
        float a = shadow ? .16f : 1, soft = shadow ? 34 : 1.2f;
        V2 p = at + o, belly = p + dir * (46 * size), neck = p + dir * (104 * size), end = p + dir * (450 * size);
        capsule(c, p, belly, 3 * size, 27 * size, shadow ? INKC : rgb(0x17151c), a, soft);
        capsule(c, belly, neck, 27 * size, 19 * size, shadow ? INKC : rgb(0x2b241f), a, soft);
        capsule(c, neck, neck + dir * (24 * size), 22 * size, 22 * size, shadow ? INKC : RED, a, soft);
        capsule(c, neck + dir * (30 * size), end, 19 * size, 17 * size, shadow ? INKC : rgb(0x9a7440), a, soft);
        if (!shadow) capsule(c, neck + dir * (30 * size) + V2{-6, -4} * size, end + V2{-6, -4} * size, 4 * size, 4 * size, rgb(0xd8b77a), .9f);
    }
}

void frame(int number, std::vector<uint8_t>& out) {
    const float t = number / 30.f;
    const Camera cam = camera(t);
    Canvas c;
    const float bloom = smooth(13.6f, 16.5f, t);
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            V2 w = cam.world({x + .5f, y + .5f});
            float grain = fbm(w.x * .55f, w.y * .55f) - .5f, cloud = fbm(w.x * .006f, w.y * .006f) - .5f;
            float fibre = smooth(.72f, .9f, noise(w.x * .9f + w.y * .2f, w.y * .06f));
            float shade = 1 + grain * .075f + cloud * .07f - fibre * .035f;
            RGB k{PAPER.r * shade, PAPER.g * shade, PAPER.b * shade};
            // Washes, read from the sheet with a little wander so that their edges bleed.
            float wx = w.x + (noise(w.x * .05f, w.y * .05f) - .5f) * 16, wy = w.y + (noise(w.x * .05f + 9, w.y * .05f) - .5f) * 16;
            int ix = int(wx), iy = int(wy);
            if (ix >= 0 && iy >= 0 && ix < WW && iy < WH) {
                size_t i = size_t(iy) * WW + ix;
                float a = wash_a[i] * smooth(wash_t[i] + .15f, wash_t[i] + 1.8f, t) * (1 + .3f * bloom);
                k = mix(k, rgb(0x46505c), clamp01(a * (1 + grain * .5f)));
            }
            // Far peaks and mist come up once the camera is back.
            if (bloom > 0) {
                float ridge = 930 - 170 * fbm(w.x * .006f + 4, 1.f) - 140 * std::max(0.f, 1 - std::fabs(w.x - 860) / 260);
                float a = smooth(0, 6, w.y - ridge) * (1 - smooth(0, 210, w.y - ridge)) * smooth(590, 760, w.x);
                ridge = 900 - 150 * fbm(w.x * .008f + 12, 2.f) - 150 * std::max(0.f, 1 - std::fabs(w.x - 70) / 220);
                a = std::max(a, smooth(0, 6, w.y - ridge) * (1 - smooth(0, 190, w.y - ridge)) * (1 - smooth(230, 420, w.x)));
                k = mix(k, rgb(0x7d8894), a * .5f * bloom);
                float water = smooth(1440, 1520, w.y) * (1 - smooth(1540, 1640, w.y)) * smooth(.5f, .75f, noise(w.x * .012f + t * .5f * std::sin(w.y * .13f), w.y * .11f));
                k = mix(k, rgb(0x5d7486), water * .45f * bloom);
                // The sun fills with vermilion from its middle.
                float d = len(w - V2{222, 658}) + (fbm(w.x * .05f, w.y * .05f) - .5f) * 14;
                k = mix(k, RED, .92f * (1 - smooth(-4, 5, d - 80 * smooth(15.9f, 17.2f, t))));
            }
            c.px[size_t(y) * W + x] = k;
        }

    static std::vector<float> ink;
    ink.assign(size_t(W) * H, 0);
    size_t n = drawn(t);
    if (t >= LIFT) n = bird_from;
    stroke(ink, cam, n);
    for (size_t i = 0; i < ink.size(); ++i)
        if (ink[i] > 0) c.px[i] = mix(c.px[i], INKC, ink[i] * .95f);
    // Ink spatters where the brush turned hard.
    for (size_t i = 40; i < n; i += 97)
        for (int k = 0; k < 3; ++k) {
            V2 p = line[i].p + V2{hash(int(i), k) - .5f, hash(int(i), k + 9) - .5f} * (line[i].width * 7);
            float r = (.6f + 2.2f * hash(int(i), k + 19)) * cam.zoom;
            capsule(c, cam.screen(p), cam.screen(p), r, r, INKC, .6f);
        }
    // A wet bead where the brush stands.
    if (t < 17.4f) {
        V2 at = cam.screen(tip(t));
        float r = line[std::min(n, line.size() - 1)].width * cam.zoom;
        capsule(c, at, at, r, r, INKC, .95f, 3);
        brush(c, at, .52f + .2f * cam.zoom, lean(t));
    } else if (t < 18.6f) {
        float go = smooth(17.4f, 18.6f, t);
        brush(c, cam.screen(tip(17.39f)) + V2{900, -1500} * (go * go), .52f + .2f * cam.zoom + .2f * go, lean(17.39f));
    }
    // The bird peels off the paper, comes at us, and climbs away to the right of the summit.
    if (t >= LIFT) {
        float go = smooth(LIFT, 19.4f, t), away = smooth(19.4f, 22.5f, t);
        V2 from = cam.screen({842, 650});
        V2 near{600, 960}, to{760, 700};
        V2 p = from * ((1 - go) * (1 - go)) + near * (2 * go * (1 - go)) + to * (go * go) + V2{110, -130} * away;
        float size = cam.zoom * (1 + 1.7f * std::sin(go * PI)) * (1 - .3f * away);
        float flap = std::sin((t - LIFT) * 2 * PI * 2.4f);
        V2 shade = from + (p - from) * .7f + V2{40, 90} * go;
        capsule(c, shade, shade + V2{30, 8}, 30 * size, 24 * size, INKC, .12f * (1 - away), 60);
        flyer(c, p, size, flap);
    }
    // A seal, stamped once the picture is finished.
    if (t >= 18.6f) {
        float press = 1 + .7f * (1 - smooth(18.6f, 18.8f, t));
        V2 at = cam.screen({1002, 1185});
        float r = 30 * cam.zoom * press;
        for (int y = int(at.y - r); y <= int(at.y + r); ++y)
            for (int x = int(at.x - r); x <= int(at.x + r); ++x) {
                if (x < 0 || y < 0 || x >= W || y >= H) continue;
                V2 q{(x - at.x) / r, (y - at.y) / r};
                float d = std::max(std::fabs(q.x), std::fabs(q.y));
                if (d > 1 - .1f * noise(x * .15f, y * .15f)) continue;
                // A mountain cut out of the seal.
                float peak = std::min(std::fabs(q.x + .2f) * 1.3f - .45f, std::fabs(q.x - .35f) * 1.5f - .1f);
                bool cut = q.y > peak && q.y < peak + .24f;
                c.over(x, y, cut ? PAPER : RED, .9f * (.8f + .2f * noise(x * .4f, y * .4f)));
            }
    }

    out.resize(size_t(W) * H * 3);
#pragma omp parallel for
    for (int y = 0; y < H; ++y)
        for (int x = 0; x < W; ++x) {
            RGB k = c.px[size_t(y) * W + x];
            float ux = float(x) / W - .5f, uy = float(y) / H - .5f, fall = 1.035f - .3f * (ux * ux + uy * uy);
            uint8_t* o = &out[(size_t(y) * W + x) * 3];
            o[0] = uint8_t(clamp01(k.r * fall) * 255 + .5f);
            o[1] = uint8_t(clamp01(k.g * fall) * 255 + .5f);
            o[2] = uint8_t(clamp01(k.b * fall) * 255 + .5f);
        }
}

} // namespace

int main(int argc, char** argv) {
    build();
    // `ink speed` prints how fast the tip moves in each frame while it is down, for the sound of the brush.
    if (argc == 2) {
        for (int i = 0; i < 660; ++i) {
            float t = i / 30.f;
            std::printf("%f\n", t < LIFT ? len(tip(t + 1 / 30.f) - tip(t)) * camera(t).zoom : 0.f);
        }
        return 0;
    }
    if (argc < 3) return std::fprintf(stderr, "usage: ink FIRST COUNT | ink speed\n"), 2;
    washes();
    int first = std::atoi(argv[1]), count = std::atoi(argv[2]);
    std::vector<uint8_t> out;
    for (int i = 0; i < count; ++i) {
        frame(first + i, out);
        if (std::fwrite(out.data(), 1, out.size(), stdout) != out.size()) return 1;
    }
    return 0;
}
