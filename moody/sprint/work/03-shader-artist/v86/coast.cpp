/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

/**
 * V86: an invented island, walked round by an elephant, a child, and an ant.
 *
 * The coast is a midpoint-displaced polygon (a random Koch curve), fine to under a millimeter. Each walker's
 * path is a divider walk on it (Richardson's method): from a peg, the next peg is the first point of the coast
 * one step away in a straight line. The number of steps times the step is the length each one comes home with,
 * so every number on screen is measured on the curve that is drawn.
 *
 * A frame is a low camera over the ground plane. The land is a signed distance field rebuilt every frame as a
 * few nested grids around the camera's target, each four times coarser than the last, so the same code draws
 * the whole island and a grain of sand. The yaw follows the walker so that it always walks to the right:
 * nothing is ever mirrored.
 *
 * `coast --info` prints one line a frame: `t kind steps meters`, then the three totals.
 * `coast [t ...]` writes raw RGB24 frames at 1080x1920, of every frame or of the times given.
 */
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

constexpr int W = 1080, H = 1920, FPS = 30, FRAMES = 900;
constexpr double PI = 3.14159265358979323846;

struct V2 {
    double x, y;
    V2 operator+(V2 o) const { return {x + o.x, y + o.y}; }
    V2 operator-(V2 o) const { return {x - o.x, y - o.y}; }
    V2 operator*(double s) const { return {x * s, y * s}; }
    double len() const { return std::sqrt(x * x + y * y); }
};
struct C {
    float r, g, b;
    C operator+(C o) const { return {r + o.r, g + o.g, b + o.b}; }
    C operator*(float s) const { return {r * s, g * s, b * s}; }
    C operator*(C o) const { return {r * o.r, g * o.g, b * o.b}; }
};
static C mix(C a, C b, float t) { return a * (1 - t) + b * t; }
static double mix(double a, double b, double t) { return a * (1 - t) + b * t; }
static V2 mix(V2 a, V2 b, double t) { return a * (1 - t) + b * t; }
static float clampf(float v, float a = 0, float b = 1) { return v < a ? a : v > b ? b : v; }
static double smooth(double a, double b, double x) {
    double t = std::min(1.0, std::max(0.0, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
}
static C srgb(int hex) {
    auto f = [](int v) { return std::pow(v / 255.0f, 2.2f); };
    return {f(hex >> 16 & 255), f(hex >> 8 & 255), f(hex & 255)};
}
static float hashf(int64_t x, int64_t y) {
    uint64_t h = uint64_t(x) * 0x9E3779B97F4A7C15ull ^ uint64_t(y) * 0xC2B2AE3D27D4EB4Full;
    h ^= h >> 29;
    h *= 0xBF58476D1CE4E5B9ull;
    h ^= h >> 32;
    return float(h & 0xffffff) / float(0xffffff);
}
static float vnoise(double x, double y) {
    double fx = std::floor(x), fy = std::floor(y);
    int64_t ix = int64_t(fx), iy = int64_t(fy);
    float u = float(x - fx), v = float(y - fy);
    u = u * u * (3 - 2 * u);
    v = v * v * (3 - 2 * v);
    float a = hashf(ix, iy), b = hashf(ix + 1, iy), c = hashf(ix, iy + 1), d = hashf(ix + 1, iy + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
/** Noise of zero mean whose octaves run from `big` meters down to the pixel's footprint. */
static float detail(V2 p, double big, double foot) {
    float sum = 0, amp = 0.5f;
    for (double s = big; s > foot * 1.5; s *= 0.33) {
        sum += amp * (vnoise(p.x / s + 17.3, p.y / s - 4.1) - 0.5f);
        amp *= 0.72f;
        if (amp < 0.06f) amp = 0.06f;
    }
    return sum;
}

// ---------------------------------------------------------------- the coast
constexpr int DEPTH = 15;
static std::vector<V2> coast;  // closed, counterclockwise, 8 << DEPTH points

static void split(V2 a, V2 b, int depth, uint64_t id) {
    if (depth == DEPTH) {
        coast.push_back(a);
        return;
    }
    double k = (hashf(int64_t(id), 86) - 0.5) * 0.98;
    V2 d = b - a, m = (a + b) * 0.5 + V2{d.y, -d.x} * k;
    split(a, m, depth + 1, id * 2);
    split(m, b, depth + 1, id * 2 + 1);
}
static void make_coast() {
    const double radius[8] = {6.1, 5.0, 5.9, 4.6, 6.2, 5.4, 4.8, 5.6};
    std::vector<V2> base;
    for (int i = 0; i < 8; i++) {
        double a = -PI / 2 + i * PI / 4;
        base.push_back({radius[i] * std::cos(a), radius[i] * std::sin(a) * 0.95});
    }
    for (int i = 0; i < 8; i++) split(base[i], base[(i + 1) % 8], 0, 11 + i);
}

/** A divider walk: the pegs of one walker, from the first coast point round to it again. */
struct Walk {
    double step, length;
    std::vector<V2> peg;
    int steps;
    V2 at(double s) const {  // the point after s steps
        int n = int(peg.size()) - 1;
        s = std::fmod(std::fmod(s, double(steps)) + steps, double(steps));
        int i = std::min(int(s), n - 1);
        double f = i == n - 1 ? (s - i) / (steps - i) : s - i;
        return mix(peg[i], peg[i + 1], f);
    }
};
static Walk divide(double step) {
    Walk w{step, 0, {coast[0]}, 0};
    V2 from = coast[0];
    size_t i = 1;
    V2 prev = from;
    while (i <= coast.size()) {
        V2 p = coast[i % coast.size()];
        if ((p - from).len() >= step) {
            double lo = 0, hi = 1;
            for (int k = 0; k < 30; k++) {
                double m = (lo + hi) / 2;
                ((mix(prev, p, m) - from).len() < step ? lo : hi) = m;
            }
            from = prev = mix(prev, p, hi);
            w.peg.push_back(from);
        } else {
            prev = p;
            i++;
        }
    }
    double rest = (coast[0] - from).len();
    w.length = (w.peg.size() - 1) * step + rest;
    w.steps = int(w.peg.size());
    w.peg.push_back(coast[0]);
    return w;
}
static Walk walks[3];  // elephant, child, ant
static const C CORD[3] = {srgb(0xff5a4d), srgb(0xffd23f), srgb(0xd9ff66)};

// ---------------------------------------------------------------- the schedule
/** How many steps walker `who` has laid at `t`, and the fast finish that closes its ring. */
static double laid(int who, double t) {
    const Walk& w = walks[who];
    if (who == 0) return w.steps * std::min(1.0, std::max(0.0, (t + 0.1) / 5.0));
    double on = who == 1 ? 6.0 : 11.6, race = who == 1 ? 8.5 : 14.9, end = who == 1 ? 9.6 : 16.6;
    double rate = who == 1 ? 3.0 : 2.2;
    if (t < on) return 0;
    if (t < race) return (t - on) * rate;
    double done = (race - on) * rate, f = std::min(1.0, (t - race) / (end - race));
    return done + (w.steps - done) * std::pow(f, 2.2);
}

// ---------------------------------------------------------------- the camera
struct Cam {
    V2 target;       // on the ground, seen at (540, cy)
    double dist;     // to the target
    double yaw;      // heading of the view
    double pitch, f, cy;
};
static double heading(int who, double s, double window) {
    V2 d = walks[who].at(s + window) - walks[who].at(s - window);
    return std::atan2(d.y, d.x);
}
static double angle_mix(double a, double b, double t) { return a + std::remainder(b - a, 2 * PI) * t; }

/** The yaw that keeps walker `who` going right, smoothed over time so the island turns gently. */
static double follow(int who, double t) {
    double x = 0, y = 0;
    for (int k = -6; k <= 6; k++) {
        double u = t + k * 0.09, s = laid(who, std::min(u, who == 1 ? 8.5 : who == 2 ? 14.9 : u));
        double a = who == 0 ? std::atan2(walks[0].at(s).y, walks[0].at(s).x) + PI / 2
                            : heading(who, s, who == 1 ? 3.0 : 4.0);
        double weight = 7 - std::abs(k);
        x += weight * std::cos(a);
        y += weight * std::sin(a);
    }
    return std::atan2(y, x) + PI / 2;  // forward is left of the motion
}
static V2 soft_pos(int who, double t) {
    V2 sum{0, 0};
    double total = 0;
    for (int k = -5; k <= 5; k++) {
        // Never the fast finish: the camera would leave the walker to chase its thread.
        double u = std::min(t + k * 0.08, who == 1 ? 8.5 : who == 2 ? 14.9 : t + k * 0.08), weight = 6 - std::abs(k);
        sum = sum + walks[who].at(laid(who, u)) * weight;
        total += weight;
    }
    return sum * (1 / total);
}
static Cam island_cam(double yaw) {
    V2 ahead{std::cos(yaw), std::sin(yaw)};
    return {ahead * -1.2, 18.0, yaw, 0.47, 1750, 1070};
}
static Cam walker_cam(int who, double t, double dist) {
    double yaw = follow(who, t);
    V2 ahead{std::cos(yaw), std::sin(yaw)};
    Cam c{soft_pos(who, t) + ahead * (dist * 0.04), dist, yaw, 0.47, 1750, 1070};
    return c;
}
/** A zoom between two views: distance by its logarithm, the target closing in step with it. */
static Cam zoom(Cam a, Cam b, double g) {
    Cam c = a;
    c.dist = std::exp(mix(std::log(a.dist), std::log(b.dist), g));
    // The wider view's share of the target grows faster than the distance, so the coast stays in view up close.
    double k = 1 - g;
    if (std::abs(a.dist - b.dist) > 1e-6) {
        double u = std::pow(std::max(0.0, (c.dist - std::min(a.dist, b.dist)) / std::abs(a.dist - b.dist)), 2.4);
        k = a.dist > b.dist ? u : 1 - u;
    }
    c.target = mix(b.target, a.target, k);
    c.yaw = angle_mix(a.yaw, b.yaw, g);
    return c;
}
static constexpr double CHILD_DIST = 5.0, ANT_DIST = 0.047;
static Cam camera(double t) {
    Cam whole = island_cam(follow(0, std::min(t, 5.6)));
    if (t < 5.5) return whole;
    if (t < 6.6) return zoom(whole, walker_cam(1, t, CHILD_DIST), smooth(5.5, 6.6, t));
    if (t < 8.4) return walker_cam(1, t, CHILD_DIST);
    Cam wide = island_cam(follow(1, 8.5));
    if (t < 10.0) return zoom(walker_cam(1, std::min(t, 8.6), CHILD_DIST), wide, smooth(8.4, 9.7, t));
    if (t < 12.5) return zoom(wide, walker_cam(2, t, ANT_DIST), smooth(9.9, 12.5, t));
    if (t < 14.8) return walker_cam(2, t, ANT_DIST);
    Cam wide2 = island_cam(follow(2, 14.9));
    if (t < 17.0) {
        Cam rise = zoom(walker_cam(2, std::min(t, 14.9), ANT_DIST), wide2, smooth(14.8, 16.8, t));
        // Halfway up, the walker's heading looks out to sea: lean inland so the coast and its thread stay mid-frame.
        V2 ant = walks[2].at(laid(2, std::min(t, 14.9)));
        double lean = smooth(14.9, 15.4, t) * (1 - smooth(16.2, 16.8, t));
        rise.target = rise.target - ant * (rise.dist * 0.3 * lean / std::hypot(ant.x, ant.y));
        return rise;
    }
    wide2.yaw += (t - 17.0) * 0.012;
    if (t < 24.6) return wide2;
    Cam last = island_cam(wide2.yaw + (t - 24.6) * 0.05);
    last.dist = mix(18.0, 15.0, smooth(24.6, 30, t));
    return zoom(wide2, last, smooth(24.6, 26.0, t));
}

struct View {
    Cam c;
    V2 ahead, right;
    double sp, cp, camh, back;
    View(Cam cam) : c(cam) {
        ahead = {std::cos(c.yaw), std::sin(c.yaw)};
        right = {ahead.y, -ahead.x};
        sp = std::sin(c.pitch);
        cp = std::cos(c.pitch);
        camh = c.dist * sp;
        back = c.dist * cp;
    }
    /** The screen point of the ground point `p` raised `h`, and pixels per meter there. */
    bool project(V2 p, double h, V2& out, double& scale) const {
        V2 d = p - c.target;
        double x = d.x * right.x + d.y * right.y, z = d.x * ahead.x + d.y * ahead.y + back, y = h - camh;
        double depth = z * cp - y * sp, up = z * sp + y * cp;
        if (depth < c.dist * 0.08) return false;
        scale = c.f / depth;
        out = {540 + x * scale, c.cy - up * scale};
        return true;
    }
};

// ---------------------------------------------------------------- the land's distance field
constexpr int N = 640, LEVELS = 6;
struct Level {
    double texel = 0;
    V2 origin{};
    std::vector<float> d;  // meters, positive on land
};

static void edt1d(const float* f, float* out, int n) {
    static thread_local std::vector<int> v;
    static thread_local std::vector<float> z;
    v.resize(n);
    z.resize(n + 1);
    int k = 0;
    v[0] = 0;
    z[0] = -1e20f;
    z[1] = 1e20f;
    for (int q = 1; q < n; q++) {
        float s;
        while (true) {
            s = ((f[q] + float(q) * q) - (f[v[k]] + float(v[k]) * v[k])) / (2 * q - 2 * v[k]);
            if (s > z[k]) break;
            k--;
        }
        k++;
        v[k] = q;
        z[k] = s;
        z[k + 1] = 1e20f;
    }
    k = 0;
    for (int q = 0; q < n; q++) {
        while (z[k + 1] < q) k++;
        out[q] = float(q - v[k]) * (q - v[k]) + f[v[k]];
    }
}
static std::vector<float> edt(const std::vector<uint8_t>& mask, uint8_t want) {
    std::vector<float> g(N * N), out(N * N);
#pragma omp parallel for
    for (int x = 0; x < N; x++) {
        std::vector<float> f(N), o(N);
        for (int y = 0; y < N; y++) f[y] = mask[y * N + x] == want ? 0.f : 1e10f;
        edt1d(f.data(), o.data(), N);
        for (int y = 0; y < N; y++) g[y * N + x] = o[y];
    }
#pragma omp parallel for
    for (int y = 0; y < N; y++) edt1d(&g[y * N], &out[y * N], N);
    return out;
}
static void build(Level& l, V2 center, double texel) {
    l.texel = texel;
    l.origin = center - V2{N / 2.0, N / 2.0} * texel;
    int stride = 1;
    double fine = 4.6 / (1 << DEPTH) * 1.25;
    while (fine * stride * 2 < texel && stride < (1 << (DEPTH - 4))) stride *= 2;
    std::vector<std::vector<float>> cross(N);
    size_t n = coast.size();
    for (size_t i = 0; i < n; i += stride) {
        V2 a = (coast[i] - l.origin) * (1 / texel), b = (coast[(i + stride) % n] - l.origin) * (1 / texel);
        if (a.y == b.y) continue;
        double lo = std::min(a.y, b.y), hi = std::max(a.y, b.y);
        int y0 = std::max(0, int(std::ceil(lo - 0.5))), y1 = std::min(N - 1, int(std::ceil(hi - 0.5)) - 1);
        for (int y = y0; y <= y1; y++) cross[y].push_back(float(a.x + (y + 0.5 - a.y) / (b.y - a.y) * (b.x - a.x)));
    }
    std::vector<uint8_t> mask(N * N, 0);
    for (int y = 0; y < N; y++) {
        std::sort(cross[y].begin(), cross[y].end());
        for (size_t k = 0; k + 1 < cross[y].size(); k += 2) {
            int x0 = std::max(0, int(std::ceil(cross[y][k] - 0.5f))), x1 = std::min(N, int(std::ceil(cross[y][k + 1] - 0.5f)));
            for (int x = x0; x < x1; x++) mask[y * N + x] = 1;
        }
    }
    std::vector<float> toWater = edt(mask, 0), toLand = edt(mask, 1);
    l.d.resize(N * N);
#pragma omp parallel for
    for (int i = 0; i < N * N; i++)
        l.d[i] = float((mask[i] ? std::sqrt(toWater[i]) - 0.5f : -(std::sqrt(toLand[i]) - 0.5f)) * texel);
}
static float shore(const std::vector<Level>& lv, V2 p) {
    for (const Level& l : lv) {
        double x = (p.x - l.origin.x) / l.texel - 0.5, y = (p.y - l.origin.y) / l.texel - 0.5;
        if (x < 2 || y < 2 || x > N - 3 || y > N - 3) continue;
        int ix = int(x), iy = int(y);
        float u = float(x - ix), v = float(y - iy);
        const float* d = &l.d[iy * N + ix];
        float near = (d[0] * (1 - u) + d[1] * u) * (1 - v) + (d[N] * (1 - u) + d[N + 1] * u) * v;
        if (std::abs(near) > std::min({x, y, N - 1 - x, N - 1 - y}) * l.texel && &l != &lv.back()) continue;
        return near;
    }
    return -float(std::max(0.3, p.len() - 5.5));
}

// ---------------------------------------------------------------- the picture
static std::vector<C> img(W* H);
static const C SUN = {1.35f, 0.98f, 0.66f}, SHADE = {0.26f, 0.25f, 0.42f};

static C sky(double up, double across) {
    C low = srgb(0xffc08a), mid = srgb(0xd98aa0), high = srgb(0x3d4f86);
    C c = up < 0.06 ? mix(low, mid, float(smooth(0, 0.06, up))) : mix(mid, high, float(smooth(0.06, 0.3, up)));
    float cloud = vnoise(across * 7 + 3, up * 70) * 0.6f + vnoise(across * 19, up * 160) * 0.4f;
    return mix(c, srgb(0xffd7b0), float(smooth(0.55, 0.8, cloud) * smooth(0.0, 0.03, up) * 0.7));
}
static void ground(const View& view, const std::vector<Level>& lv, double t) {
    const Cam& c = view.c;
    double S = c.dist;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            double u = (x + 0.5 - 540) / c.f, v = (c.cy - y - 0.5) / c.f;
            double dz = view.cp + v * view.sp, dy = -view.sp + v * view.cp;
            if (dy > -0.004) {
                img[y * W + x] = sky(dy + 0.004, u + c.yaw);
                continue;
            }
            double k = view.camh / -dy, gx = u * k, gz = dz * k - view.back;
            V2 p = c.target + view.right * gx + view.ahead * gz;
            double foot = k / c.f;
            float d = shore(lv, p);
            double far = std::sqrt(gx * gx + (gz + view.back) * (gz + view.back)) / S;
            C col;
            // Grain sizes follow the view, so a beach is pebbles to an ant and tufts to an elephant.
            float big = detail(p, 2.0, foot);
            if (d > 0) {
                double in = d;
                float bumps = detail(p, 0.35, foot);
                C sand = srgb(0xe8c48a) * (1 + big * 0.35f + bumps * 0.5f);
                C grass = mix(srgb(0x4f7a34), srgb(0x93a843), clampf(0.5f + big * 1.6f)) * (1 + bumps * 0.9f);
                float green = float(smooth(0.55, 0.95, in + big * 0.9 + bumps * 0.25));
                col = mix(sand, grass, green);
                col = mix(col, srgb(0xa9824f), float(1 - smooth(0.0, 0.12, in)) * 0.8f);  // wet rim
                float light = 0.9f + bumps * 0.35f + big * 0.2f;
                col = col * (SHADE * 0.55f + SUN * (light * 0.82f));
            } else {
                double deep = -d;
                double ref = std::min(1.0, S / 16);  // waves shrink with the view
                C water = mix(srgb(0x49c9bd), srgb(0x12667f), float(smooth(0, 1.1 * std::max(ref, 0.012), deep)));
                water = mix(water, srgb(0x0b3552), float(smooth(1.0, 6, deep)));
                double wave = std::max(0.004, S * 0.03);
                float r1 = detail(p + V2{t * wave * 0.5, t * wave * 0.2}, wave, foot);
                float r2 = detail(p * 1.7 - V2{t * wave * 0.4, -t * wave * 0.6}, wave * 1.6, foot);
                col = water * (1 + (r1 + r2) * 0.34f);
                float mirror = float(smooth(0.6, 4.0, far));
                col = mix(col, srgb(0xc58a9c), mirror * 0.45f + clampf(r1 * 1.2f) * 0.3f);
                float spark = clampf((r1 + r2 * 0.6f - 0.27f) * 6);
                col = col + srgb(0xffd9a0) * (spark * (0.25f + mirror * 0.5f));
                // Foam: a lip on the shore and two lines rolling in.
                double foamw = std::max(0.0005, std::min(0.16, S * 0.009));
                double lip = smooth(foamw, 0, deep + (r1 * foamw * 3));
                double roll = std::fmod(deep / (foamw * 6) + t * 0.55, 1.0);
                double line = smooth(0.78, 0.92, roll) * smooth(1.0, 0.94, roll) * smooth(foamw * 14, foamw * 2, deep) *
                              clampf(0.6f + r2 * 3);
                col = mix(col, {0.93f, 0.9f, 0.86f}, float(std::max(lip, line * 0.7)));
            }
            // Pebbles: round stones in cells, at three sizes, lit from the left.
            for (double cell : {0.11, 0.016, 0.0032}) {
                float shown = float(smooth(foot * 3, foot * 7, cell) * smooth(S * 0.35, S * 0.15, cell));
                if (shown <= 0 || d < -cell * 0.1 || (d > 0 && d + big * 0.9f > 0.8f)) continue;
                double qx = p.x / cell, qy = p.y / cell;
                int64_t ix = int64_t(std::floor(qx)), iy = int64_t(std::floor(qy));
                for (int j = -1; j <= 1; j++)
                    for (int i = -1; i <= 1; i++) {
                        float h = hashf(ix + i, iy + j + int64_t(cell * 1e5));
                        if (h > 0.34f) continue;
                        double cx = ix + i + 0.5 + (hashf(iy + j, ix + i) - 0.5) * 0.7, cy = iy + j + 0.5 + (h * 2.9 - 0.5) * 0.7;
                        double r = 0.18 + h * 0.8, ex = qx - cx, ey = qy - cy, rr = std::sqrt(ex * ex + ey * ey * 1.3);
                        double sh = std::sqrt((ex - 0.18) * (ex - 0.18) + (ey + 0.14) * (ey + 0.14) * 1.3);
                        if (sh < r) col = col * mix(C{1, 1, 1}, {0.55f, 0.52f, 0.68f}, float(smooth(r, r * 0.6, sh)) * shown);
                        if (rr < r) {
                            double nx = ex / r, ny = ey / r, nz = std::sqrt(std::max(0.0, 1 - nx * nx - ny * ny));
                            double lit = std::max(0.0, -(nx * view.right.x + ny * view.right.y) * 0.75 + nz * 0.55);
                            C stone = mix(srgb(0xd2ad84), srgb(0x9c7256), hashf(ix + i + 9, iy + j)) * (0.55f + float(lit) * 0.9f);
                            col = mix(col, d > 0 ? stone : stone * 0.6f, float(smooth(r, r - foot / cell * 1.5, rr)) * shown);
                        }
                    }
            }
            float haze = float(smooth(2.2, 9.0, far));
            col = mix(col, srgb(0xf0a98e), haze);
            img[y * W + x] = mix(col, sky(0, u + c.yaw), float(smooth(-0.035, -0.004, dy)));
        }
}

// ---------------------------------------------------------------- shapes on screen
static void blend(int x, int y, C c, float a) {
    C& o = img[y * W + x];
    o = mix(o, c, a);
}
/** A rounded stroke from `a` to `b`, radius going from `ra` to `rb`. */
static float sd_taper(V2 p, V2 a, V2 b, double ra, double rb) {
    V2 ab = b - a, ap = p - a;
    double h = std::max(0.0, std::min(1.0, (ap.x * ab.x + ap.y * ab.y) / std::max(1e-9, ab.x * ab.x + ab.y * ab.y)));
    return float((ap - ab * h).len() - mix(ra, rb, h));
}
static void stroke(V2 a, V2 b, double ra, double rb, C col, float alpha = 1) {
    double r = std::max(ra, rb) + 1;
    int x0 = std::max(0, int(std::min(a.x, b.x) - r)), x1 = std::min(W - 1, int(std::max(a.x, b.x) + r));
    int y0 = std::max(0, int(std::min(a.y, b.y) - r)), y1 = std::min(H - 1, int(std::max(a.y, b.y) + r));
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            float d = sd_taper({x + 0.5, y + 0.5}, a, b, ra, rb);
            if (d < 0.7f) blend(x, y, col, clampf(0.7f - d) * alpha);
        }
}
static void soft_ellipse(V2 c, double rx, double ry, C col, float alpha) {
    for (int y = std::max(0, int(c.y - ry * 1.4)); y <= std::min(H - 1, int(c.y + ry * 1.4)); y++)
        for (int x = std::max(0, int(c.x - rx * 1.4)); x <= std::min(W - 1, int(c.x + rx * 1.4)); x++) {
            double d = std::hypot((x - c.x) / rx, (y - c.y) / ry);
            if (d < 1.35) blend(x, y, col, alpha * float(smooth(1.35, 0.55, d)));
        }
}

/** One part of a figure: a smooth union of tapered strokes, shaded as one rounded form. */
struct Blob {
    struct S {
        V2 a, b;
        double ra, rb;
    };
    std::vector<S> s;
    Blob& add(V2 a, V2 b, double ra, double rb) {
        s.push_back({a, b, ra, rb});
        return *this;
    }
};
/** Where a figure stands: its feet at `foot`, `k` pixels for each of its own units, y up. */
struct Pen {
    V2 foot;
    double k;
    V2 at(V2 q) const { return {foot.x + q.x * k, foot.y - q.y * k}; }
    void paint(const Blob& blob, C col, double soft, double weld = 0.0, C rim = {1.5f, 0.85f, 0.45f}) const {
        std::vector<Blob::S> s;
        double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
        for (const auto& q : blob.s) {
            Blob::S o{at(q.a), at(q.b), q.ra * k, q.rb * k};
            double r = std::max(o.ra, o.rb) + weld * k + 2;
            x0 = std::min({x0, o.a.x - r, o.b.x - r});
            x1 = std::max({x1, o.a.x + r, o.b.x + r});
            y0 = std::min({y0, o.a.y - r, o.b.y - r});
            y1 = std::max({y1, o.a.y + r, o.b.y + r});
            s.push_back(o);
        }
        double w = std::max(0.001, weld * k), sk = std::max(1.0, soft * k);
        auto sd = [&](V2 p) {
            float d = 1e9f;
            for (const auto& q : s) {
                float e = sd_taper(p, q.a, q.b, q.ra, q.rb);
                float h = clampf(float(0.5 + 0.5 * (d - e) / w));
                d = float(mix(d, e, h) - w * h * (1 - h));
            }
            return d;
        };
#pragma omp parallel for schedule(dynamic, 4)
        for (int y = std::max(0, int(y0)); y <= std::min(H - 1, int(y1)); y++)
            for (int x = std::max(0, int(x0)); x <= std::min(W - 1, int(x1)); x++) {
                V2 p{x + 0.5, y + 0.5};
                float d = sd(p);
                if (d >= 0.7f) continue;
                double gx = sd(p + V2{1, 0}) - sd(p - V2{1, 0}), gy = sd(p + V2{0, 1}) - sd(p - V2{0, 1});
                double gl = std::max(1e-6, std::hypot(gx, gy));
                double e = clampf(float(1 + d / sk));  // 1 at the edge, 0 well inside
                double nx = gx / gl * e, ny = gy / gl * e, nz = std::sqrt(std::max(0.0, 1 - e * e));
                float lit = float(std::max(0.0, -nx * 0.68 - ny * 0.5 + nz * 0.55));
                C c = col * (SHADE * 1.15f + SUN * (lit * 0.95f));
                float edge = float(smooth(0.55, 1.0, e) * std::max(0.0, -nx * 0.8 - ny * 0.6));
                c = c + col * rim * (edge * 0.7f);
                float grain = vnoise((p.x - foot.x) / k * 40, (p.y - foot.y) / k * 40) - 0.5f;
                blend(x, y, c * (1 + grain * 0.12f), clampf(0.7f - d));
            }
    }
    void dot(V2 q, double r, C col, float alpha = 1) const { stroke(at(q), at(q), r * k, r * k, col, alpha); }
    void line(V2 a, V2 b, double ra, double rb, C col, float alpha = 1) const { stroke(at(a), at(b), ra * k, rb * k, col, alpha); }
};

/** The knee or elbow of a two-bone limb from `top` to `end`; `side` picks the way it bends. */
static V2 joint(V2 top, V2 end, double a, double b, double side) {
    V2 d = end - top;
    double l = std::max(1e-6, std::min(d.len(), a + b - 1e-4));
    double x = (a * a - b * b + l * l) / (2 * l), h = std::sqrt(std::max(0.0, a * a - x * x));
    V2 u = d * (1 / d.len());
    return top + u * x + V2{-u.y, u.x} * (h * side);
}
/** Where a foot is in its cycle: planted and sliding back under the body, then lifted forward. */
static V2 footfall(double phase, double x, double stride, double lift) {
    double p = phase - std::floor(phase), stance = 0.65;
    if (p < stance) return {x + stride * (0.5 - p / stance), 0};
    double q = (p - stance) / (1 - stance), e = q * q * (3 - 2 * q);
    return {x + stride * (e - 0.5), lift * std::sin(q * PI)};
}

/** An elephant about 3.2 units tall, walking right. `moving` fades the gait to standing. */
static void elephant(const Pen& pen, double phase, double t, double moving) {
    const C skin = srgb(0x8f8798), far = srgb(0x6d6578), ear = srgb(0x81788c), pink = srgb(0xb98580), ivory = srgb(0xf2e6c8);
    double bob = 0.035 * std::sin(phase * 4 * PI) * moving;
    soft_ellipse(pen.at({0.45, 0.02}), 2.2 * pen.k, 0.34 * pen.k, srgb(0x3a2e58), 0.55f);
    auto leg = [&](double hipx, double hipy, double off, bool hind, C col) {
        V2 foot = footfall(phase + off, hipx, 0.8 * moving, 0.24 * moving), hip{hipx, hipy + bob};
        V2 ankle = foot + V2{0, 0.17};
        V2 knee = joint(hip, ankle, 0.82, 0.76, hind ? -1 : 1);
        knee = mix(knee, (hip + ankle) * 0.5, 0.45);
        Blob b;
        b.add(hip, knee, hind ? 0.42 : 0.34, 0.24).add(knee, ankle, 0.24, 0.2).add(ankle, foot + V2{0.02, 0.15}, 0.2, 0.235);
        pen.paint(b, col, 0.3, 0.08);
        for (int i = 0; i < 3; i++) pen.dot(foot + V2{0.01 + i * 0.09, 0.05}, 0.045, srgb(0xd8ccc0), 0.9f);
    };
    leg(-0.78, 1.55, 0.5, true, far);
    leg(0.98, 1.62, 0.75, false, far);
    Blob tail;
    double sw = 0.14 * std::sin(t * 3.1);
    tail.add({-1.36, 2.2 + bob}, {-1.62, 1.75 + bob}, 0.09, 0.055).add({-1.62, 1.75 + bob}, {-1.62 + sw, 1.12 + bob}, 0.055, 0.035);
    pen.paint(tail, far, 0.06);
    pen.line({-1.62 + sw, 1.12 + bob}, {-1.66 + sw * 1.5, 0.86 + bob}, 0.075, 0.02, srgb(0x453c4e));
    Blob body;
    body.add({-0.72, 1.95 + bob}, {0.62, 2.1 + bob}, 0.82, 0.88).add({-0.95, 1.85 + bob}, {-0.6, 2.1 + bob}, 0.6, 0.66)
        .add({0.55, 2.2 + bob}, {1.05, 2.35 + bob}, 0.72, 0.55);
    pen.paint(body, skin, 0.75, 0.3);
    for (int i = 0; i < 3; i++)
        pen.line({-0.55 + i * 0.28, 1.36 + bob + i * 0.02}, {-0.36 + i * 0.28, 1.31 + bob + i * 0.02}, 0.012, 0.004, far, 0.7f);
    leg(-0.95, 1.6, 0.0, true, skin);
    leg(0.72, 1.62, 0.25, false, skin);
    double nod = 0.05 * std::sin(phase * 4 * PI + 1) * moving;
    V2 h{1.5, 2.45 + bob + nod};
    // Trunk: a chain that hangs, swings late, and curls at the tip.
    Blob head;
    head.add(h, h + V2{0.12, 0.22}, 0.55, 0.45).add(h + V2{0.15, -0.1}, h + V2{0.42, -0.45}, 0.4, 0.28);
    V2 p = h + V2{0.42, -0.45};
    double a = -1.25;
    for (int i = 0; i < 8; i++) {
        a += -0.06 + 0.1 * std::sin(t * 2.3 - i * 0.55) + (i > 4 ? 0.34 : 0);
        V2 q = p + V2{std::cos(a), std::sin(a)} * 0.21;
        head.add(p, q, 0.27 - i * 0.024, 0.246 - i * 0.024);
        p = q;
    }
    pen.line(h + V2{0.3, -0.45}, h + V2{0.72, -0.88}, 0.085, 0.06, srgb(0xc9bb9c));
    pen.paint(head, skin, 0.35, 0.14);
    pen.line(h + V2{0.18, -0.48}, h + V2{0.5, -0.98}, 0.095, 0.065, ivory);
    pen.line(h + V2{0.5, -0.98}, h + V2{0.86, -1.02}, 0.065, 0.018, ivory);
    double flap = std::sin(t * 2.6) * 0.5 + 0.5;
    Blob e;
    V2 root = h + V2{-0.3, 0.28};
    e.add(root, root + V2{-0.34 - 0.2 * flap, -0.18}, 0.3, 0.42).add(root + V2{-0.34 - 0.2 * flap, -0.3}, root + V2{-0.12 - 0.08 * flap, -0.95}, 0.42, 0.2)
        .add(root, root + V2{-0.12, -0.6}, 0.3, 0.34);
    Blob rimb = e;
    for (auto& q : rimb.s) q.ra += 0.05, q.rb += 0.05;
    pen.paint(rimb, far, 0.2, 0.2);
    pen.paint(e, ear, 0.5, 0.2);
    pen.line(root + V2{-0.2, -0.2}, root + V2{-0.16, -0.66}, 0.13, 0.06, pink, 0.35f);
    double blink = std::fmod(t + 0.6, 3.1) < 0.12 ? 0.15 : 1.0;
    V2 eye = h + V2{0.2, 0.1};
    pen.line(eye + V2{-0.02, 0}, eye + V2{0.02, 0}, 0.075 * blink + 0.008, 0.075 * blink + 0.008, srgb(0x1b1424));
    if (blink > 0.5) pen.dot(eye + V2{0.035, 0.028}, 0.024, {1.2f, 1.1f, 1.0f});
    pen.line(eye + V2{-0.13, 0.1}, eye + V2{0.12, 0.13}, 0.028, 0.02, far);
}

/** A child about 1.25 units tall in a straw hat, walking right. */
static void child(const Pen& pen, double phase, double t, double moving) {
    const C skin = srgb(0xc98a62), shirt = srgb(0xe9604a), shorts = srgb(0x2f5d8c), hair = srgb(0x3a2418), straw = srgb(0xe6c265);
    double bob = 0.022 * std::cos(phase * 4 * PI) * moving;
    soft_ellipse(pen.at({0.14, 0.01}), 0.55 * pen.k, 0.09 * pen.k, srgb(0x3a2e58), 0.55f);
    V2 hip{0.0, 0.52 + bob}, neck{0.05, 0.87 + bob};
    auto leg = [&](double off, C trouser, C flesh) {
        V2 foot = footfall(phase + off, 0.02, 0.36 * moving, 0.13 * moving);
        V2 ankle = foot + V2{-0.01, 0.06};
        V2 knee = joint(hip, ankle, 0.25, 0.25, 1);
        Blob shin, thigh, shoe;
        shin.add(knee, ankle, 0.058, 0.038);
        pen.paint(shin, flesh, 0.05);
        thigh.add(hip, knee + (hip - knee) * 0.15, 0.09, 0.066);
        pen.paint(thigh, trouser, 0.07);
        shoe.add(ankle + V2{-0.02, -0.02}, ankle + V2{0.09, -0.03}, 0.048, 0.036);
        pen.paint(shoe, srgb(0x6b3b2a), 0.04);
    };
    auto arm = [&](double swing, C sleeve, C flesh) {
        V2 sh = neck + V2{-0.02, -0.06};
        V2 hand = sh + V2{0.26 * swing * moving + 0.03, -0.33 + 0.04 * std::abs(swing)};
        V2 elbow = joint(sh, hand, 0.19, 0.18, -1);
        Blob fore, up;
        fore.add(elbow, hand, 0.038, 0.028).add(hand, hand + V2{0.02, -0.035}, 0.038, 0.026).add(hand, hand + V2{0.055, 0.0}, 0.02, 0.014);
        pen.paint(fore, flesh, 0.035, 0.012);
        up.add(sh, elbow, 0.062, 0.042);
        pen.paint(up, sleeve, 0.05);
    };
    double swing = std::sin(phase * 2 * PI);
    arm(swing, shirt * 0.7f, skin * 0.75f);
    leg(0.5, shorts * 0.7f, skin * 0.75f);
    leg(0.0, shorts, skin);
    Blob seat, torso, neckb, head, hairb;
    seat.add(hip + V2{-0.02, 0.02}, hip + V2{0.02, 0.04}, 0.11, 0.1);
    pen.paint(seat, shorts, 0.08);
    torso.add(hip + V2{0, 0.09}, neck + V2{-0.01, -0.06}, 0.115, 0.13);
    pen.paint(torso, shirt, 0.12, 0.03);
    neckb.add(neck + V2{0, -0.02}, neck + V2{0.015, 0.06}, 0.042, 0.04);
    pen.paint(neckb, skin, 0.03);
    V2 h = neck + V2{0.035, 0.19};
    double flut = 0.015 * std::sin(t * 5);
    hairb.add(h + V2{-0.05, 0.02}, h + V2{-0.07, -0.08}, 0.155, 0.1).add(h + V2{-0.12, -0.08}, h + V2{-0.19 + flut, -0.14}, 0.05, 0.012);
    pen.paint(hairb, hair, 0.08, 0.03);
    head.add(h, h + V2{0.02, -0.02}, 0.16, 0.152).add(h + V2{0.13, -0.02}, h + V2{0.165, -0.035}, 0.028, 0.022);
    pen.paint(head, skin, 0.14, 0.03);
    double blink = std::fmod(t, 2.7) < 0.11 ? 0.2 : 1.0;
    pen.line(h + V2{0.092, -0.008 - 0.008 * blink}, h + V2{0.092, -0.008 + 0.012 * blink}, 0.017, 0.017, srgb(0x1a0f10));
    pen.dot(h + V2{0.099, 0.008}, 0.006, {1.2f, 1.15f, 1.1f}, float(blink));
    pen.line(h + V2{0.065, 0.035}, h + V2{0.122, 0.038}, 0.007, 0.005, hair);
    pen.line(h + V2{0.095, -0.082}, h + V2{0.135, -0.07}, 0.007, 0.006, srgb(0x7a3a30));
    pen.dot(h + V2{0.065, -0.05}, 0.028, srgb(0xe0705a), 0.35f);
    pen.dot(h + V2{-0.02, -0.02}, 0.035, skin * 0.85f);
    Blob fringe, brim, crown;
    fringe.add(h + V2{-0.12, 0.06}, h + V2{0.08, 0.11}, 0.06, 0.035);
    pen.paint(fringe, hair, 0.05);
    brim.add(h + V2{-0.22, 0.1}, h + V2{0.22, 0.135}, 0.03, 0.028);
    pen.paint(brim, straw, 0.03);
    crown.add(h + V2{-0.05, 0.17}, h + V2{0.04, 0.18}, 0.1, 0.095);
    pen.paint(crown, straw, 0.09);
    pen.line(h + V2{-0.135, 0.145}, h + V2{0.13, 0.165}, 0.022, 0.022, shorts);
    arm(-swing, shirt, skin);
}

/** An ant about 1 unit long, walking right. */
static void ant(const Pen& pen, double phase, double t, double moving) {
    const C shell = srgb(0x8a3f24), dark = srgb(0x4a1f16);
    double bob = 0.012 * std::sin(phase * 4 * PI) * moving;
    soft_ellipse(pen.at({0.0, 0.01}), 0.62 * pen.k, 0.09 * pen.k, srgb(0x3a2e58), 0.6f);
    auto legs = [&](int group, C col, double lift) {
        const double root[3] = {-0.04, 0.05, 0.14}, tip[3] = {-0.42, 0.06, 0.45};
        for (int i = 0; i < 3; i++) {
            V2 foot = footfall(phase + (i + group) % 2 * 0.5, tip[i], 0.2 * moving, 0.09 * moving) + V2{0, lift};
            V2 r{root[i], 0.27 + bob};
            V2 knee = (r + foot) * 0.5 + V2{(tip[i] < 0 ? -0.1 : 0.08), 0.2};
            pen.line(r, knee, 0.034, 0.024, col);
            pen.line(knee, foot + V2{0, 0.02}, 0.024, 0.012, col);
            pen.line(foot + V2{0, 0.02}, foot + V2{0.05, 0.012}, 0.012, 0.008, col);
        }
    };
    legs(1, dark * 0.6f, 0.05);
    Blob gaster, waist, thorax, head;
    gaster.add({-0.44, 0.36 + bob}, {-0.25, 0.33 + bob}, 0.165, 0.13);
    pen.paint(gaster, shell, 0.17, 0.06);
    pen.dot({-0.47, 0.44 + bob}, 0.03, {1.3f, 0.9f, 0.6f}, 0.8f);
    waist.add({-0.17, 0.31 + bob}, {-0.11, 0.3 + bob}, 0.035, 0.035);
    pen.paint(waist, dark, 0.03);
    thorax.add({-0.06, 0.31 + bob}, {0.14, 0.34 + bob}, 0.085, 0.1);
    pen.paint(thorax, shell, 0.09, 0.03);
    head.add({0.31, 0.41 + bob}, {0.38, 0.38 + bob}, 0.155, 0.125);
    pen.paint(head, shell, 0.15, 0.06);
    pen.line({0.46, 0.31 + bob}, {0.54, 0.27 + bob}, 0.026, 0.008, dark);
    double blink = std::fmod(t + 1.2, 2.9) < 0.1 ? 0.2 : 1.0;
    pen.line({0.37, 0.43 + bob - 0.018 * blink}, {0.37, 0.43 + bob + 0.018 * blink}, 0.048, 0.048, srgb(0x120a10));
    pen.dot({0.388, 0.452 + bob}, 0.016, {1.4f, 1.3f, 1.2f}, float(blink));
    for (int i = 0; i < 2; i++) {
        double w = 0.07 * std::sin(t * 7 + i * 2.2);
        V2 a{0.33 + i * 0.07, 0.54 + bob}, b{0.43 + i * 0.1, 0.72 + w + bob}, c{0.66 + i * 0.1 + w, 0.62 + w * 0.6 + bob};
        pen.line(a, b, 0.022, 0.017, i ? shell : dark);
        pen.line(b, c, 0.017, 0.012, i ? shell : dark);
    }
    legs(0, dark, 0);
}

static void palm(const Pen& pen, double t, int seed) {
    const C trunk = srgb(0x8a6038), leaf = srgb(0x3f7d32);
    soft_ellipse(pen.at({0.9, 0.03}), 1.3 * pen.k, 0.22 * pen.k, srgb(0x3a2e58), 0.45f);
    V2 p{0, 0};
    for (int i = 0; i < 9; i++) {
        V2 q = p + V2{0.02 + i * 0.012 * (seed % 2 ? 1 : -1), 0.32};
        Blob b;
        b.add(p, q, 0.13 - i * 0.008, 0.11 - i * 0.008);
        pen.paint(b, trunk, 0.1);
        p = q;
    }
    for (int i = 0; i < 7; i++) {
        double a = PI * (0.02 + 0.96 * i / 6.0) + 0.06 * std::sin(t * 1.7 + i + seed);
        V2 q = p;
        double ang = a;
        for (int k = 0; k < 6; k++) {
            V2 r = q + V2{std::cos(ang), std::sin(ang)} * 0.26;
            pen.line(q, r, 0.03, 0.02, leaf * 0.8f);
            for (int side = -1; side <= 1; side += 2) {
                double la = ang + side * 1.15;
                pen.line(r, r + V2{std::cos(la) * (0.4 - k * 0.05), std::sin(la) * (0.4 - k * 0.05) - 0.12}, 0.05 - k * 0.005, 0.004,
                         leaf * (side > 0 ? 1.45f : 0.85f));
            }
            q = r;
            ang += (std::cos(a) > 0 ? -0.24 : 0.24);
        }
    }
    pen.dot(p + V2{-0.1, -0.12}, 0.11, srgb(0x6d4a22));
    pen.dot(p + V2{0.1, -0.14}, 0.1, srgb(0x84602c));
}

// ---------------------------------------------------------------- cords and figures in the world
static double cord_width(const View& view) { return view.c.dist > 12 ? 1.0 : 1.35; }

/** The screen points of the first `s` steps of a walk, with the distance walked at each. */
static void cord_points(const View& view, int who, double s, std::vector<V2>& pts, std::vector<double>& arc, std::vector<bool>& ok) {
    const Walk& w = walks[who];
    int n = int(std::min(double(w.steps), std::floor(s)));
    auto push = [&](V2 p, double a) {
        V2 q{0, 0};
        double k;
        bool seen = view.project(p, 0, q, k);
        pts.push_back(q);
        arc.push_back(a);
        ok.push_back(seen);
    };
    for (int i = 0; i <= n; i++) push(w.peg[i], i == w.steps ? w.length : i * w.step);
    if (n < w.steps && s > n) push(w.at(s), s * w.step);
}
static void cord(const View& view, int who, double s, float alpha, double width) {
    if (s <= 0 || alpha <= 0) return;
    std::vector<V2> pts;
    std::vector<double> arc;
    std::vector<bool> ok;
    cord_points(view, who, s, pts, arc, ok);
    double pix = walks[who].length / walks[who].steps * view.c.f / view.c.dist;  // a step on screen
    double r = width * std::max(who == 2 ? 4.5 : 2.5, std::min(8.0, pix * 0.09));
    for (int pass = 0; pass < 2; pass++)
        for (size_t i = 0; i + 1 < pts.size(); i++) {
            if (!ok[i] || !ok[i + 1]) continue;
            V2 off = pass ? V2{0, -r * 0.5} : V2{r * 0.9, r * 0.6};
            stroke(pts[i] + off, pts[i + 1] + off, pass ? r : r * 1.1, pass ? r : r * 1.1,
                   pass ? CORD[who] * 1.05f : srgb(0x2a1c3c), alpha * (pass ? 1.f : 0.55f));
        }
    if (pix > 40)
        for (size_t i = 0; i < pts.size(); i++)
            if (ok[i]) {
                stroke(pts[i] + V2{0, -r * 0.4}, pts[i] + V2{0, -r * 2.4}, r * 0.8, r * 0.8, srgb(0x6a4028), alpha);
                stroke(pts[i] + V2{0, -r * 2.6}, pts[i] + V2{0, -r * 2.6}, r * 1.5, r * 1.5, CORD[who] * 1.25f, alpha);
            }
}

struct Thing {
    int kind;  // 0 elephant, 1 child, 2 ant, 3 palm, 4 tuft, 5 boulder
    V2 pos;
    double size, phase, moving;
    int seed;
};
static void draw_thing(const View& view, const Thing& o, double t) {
    V2 at{0, 0};
    double k;
    if (!view.project(o.pos, 0, at, k)) return;
    Pen pen{at, k * o.size};
    if (pen.k < 0.6 || at.x < -5 * pen.k || at.x > W + 5 * pen.k || at.y < -2 * pen.k || at.y > H + 5 * pen.k) return;
    if (o.kind == 0) elephant(pen, o.phase, t, o.moving);
    if (o.kind == 1) child(pen, o.phase, t, o.moving);
    if (o.kind == 2) ant(pen, o.phase, t, o.moving);
    if (o.kind == 3) palm(pen, t, o.seed);
    if (o.kind == 4) {
        soft_ellipse(pen.at({0.15, 0}), 0.6 * pen.k, 0.1 * pen.k, srgb(0x3a2e58), 0.4f);
        for (int i = 0; i < 11; i++) {
            double x = (i - 5) * 0.07, lean = x * 1.3 + 0.08 * std::sin(t * 2 + o.seed + i * 0.6);
            double h = 0.5 + 0.5 * hashf(o.seed, i);
            V2 m{x + lean * 0.3, h * 0.6};
            pen.line({x * 0.5, 0}, m, 0.035, 0.022, srgb(0x55782c) * (0.8f + 0.5f * hashf(i, o.seed)));
            pen.line(m, {x + lean, h}, 0.022, 0.004, srgb(0xa8b84c));
        }
    }
    if (o.kind == 5) {
        soft_ellipse(pen.at({0.25, 0.02}), 0.75 * pen.k, 0.16 * pen.k, srgb(0x3a2e58), 0.5f);
        Blob b;
        b.add({-0.25, 0.14}, {0.22, 0.16}, 0.2, 0.26).add({0.0, 0.24}, {0.1, 0.3}, 0.22, 0.14);
        pen.paint(b, srgb(0x9d8676) * (0.85f + 0.3f * hashf(o.seed, 3)), 0.22, 0.12);
    }
}
static std::vector<Thing> decor() {
    std::vector<Thing> d;
    d.push_back({3, {-1.4, 1.7}, 1.0, 0, 0, 1});
    d.push_back({3, {0.3, 2.5}, 0.8, 0, 0, 2});
    d.push_back({3, {2.0, 0.6}, 0.66, 0, 0, 3});
    std::vector<Level> lv(1);
    build(lv[0], {0, 0}, 18.0 / N);
    for (int i = 0, got = 0; i < 4000 && got < 46; i++) {
        V2 p{(hashf(i, 1) - 0.5) * 12, (hashf(i, 2) - 0.5) * 11};
        if (shore(lv, p) < 0.8f) continue;
        got++;
        d.push_back({got % 4 ? 4 : 5, p, 0.35 + 0.4 * hashf(i, 3), 0, 0, i});
    }
    return d;
}

/** Where walker `who` stands at `t`, how far through its gait, and whether it still walks. */
static Thing walker(int who, double t) {
    const Walk& w = walks[who];
    double s = laid(who, t);
    if (who == 0) {
        // After its lap it strolls to the far shore, out of the ant's way.
        double sw = w.steps * ((std::min(t, 5.0) + 0.1) / 5.0 + 0.48 * smooth(5.0, 9.5, t) + std::max(0.0, t - 9.5) * 0.004);
        return {0, w.at(sw), 1.0, sw * w.step / 1.25, 1, 0};
    }
    if (who == 1) {
        double u = std::min(t, 8.5);
        double sw = laid(1, u) + std::max(0.0, t - 8.5) * 1.4;
        sw = mix(sw, walks[1].steps * 0.34 + t * 0.6, smooth(8.8, 10.4, t));
        return {1, w.at(sw), 1.0, sw * w.step / 0.5, smooth(5.9, 6.3, t), 0};
    }
    double sw = laid(2, std::min(t, 14.9)) + std::max(0.0, t - 14.9);
    return {2, w.at(sw), 0.0062, sw * w.step / 0.0028, 1, 0};
}

/** A round lens that shows the ant at the end of the film, where it would be too small to see. */
static void lens(V2 c, double r, double t, V2 from) {
    for (int i = 0; i < 3; i++) stroke(from, c + V2{(i - 1) * r * 0.5, r * 0.7}, 1.5, 1.5, {1, 0.95f, 0.85f}, 0.4f);
    stroke(c, c, r + 9, r + 9, srgb(0x2a1c3c), 0.9f);
    stroke(c, c, r + 5, r + 5, CORD[2], 1);
    for (int y = int(c.y - r); y <= int(c.y + r); y++)
        for (int x = int(c.x - r); x <= int(c.x + r); x++) {
            double d = std::hypot(x - c.x, y - c.y);
            if (d > r || x < 0 || y < 0 || x >= W || y >= H) continue;
            double gx = x - c.x, gy = y - c.y;
            bool land = gy > r * 0.34;
            float n = vnoise((gx + t * 90) / 26, gy / 22);
            C col = land ? srgb(0xd9b47a) * (0.8f + n * 0.4f) : mix(srgb(0xd98aa0), srgb(0xffc89a), float(smooth(-r, r * 0.34, gy)));
            blend(x, y, col, float(clampf(float(r - d))));
        }
    Pen pen{{c.x - 8, c.y + r * 0.45}, r * 1.2};
    ant(pen, t * 3.2, t, 1);
}

static void render(double t, const std::vector<Thing>& deco) {
    Cam cam = camera(t);
    View view(cam);
    std::vector<Level> lv;
    double texel = cam.dist / cam.f * 1.3;
    for (int i = 0; i < LEVELS; i++) {
        double reach = texel * N * 0.5;
        lv.emplace_back();
        build(lv.back(), cam.target, texel);
        if (reach > std::max(14.0, cam.dist * 6)) break;
        texel *= 4;
    }
    ground(view, lv, t);

    // The walks on the ground. Each stays as a faint ring once its walker has gone.
    double lift = smooth(17.0, 19.0, t);
    if (t < 17.0) {
        float e = t < 6.0 ? 1.f : float(mix(0.0, 0.75, smooth(8.6, 9.6, t)) + (1 - smooth(5.6, 6.3, t)));
        if (t > 9.9) e = float(0.75 * (1 - smooth(10.2, 11.2, t)) + smooth(15.6, 16.6, t) * 0.9);
        cord(view, 0, laid(0, t), e, cord_width(view));
        float ch = t < 9.9 ? 1.f : float((1 - smooth(10.2, 11.2, t)) + smooth(15.6, 16.6, t) * 0.9);
        cord(view, 1, laid(1, t), ch, t > 15 ? 0.8 : cord_width(view));
        cord(view, 2, laid(2, t), 1, t > 15 ? 0.75 : cord_width(view));
    }

    std::vector<Thing> things = deco;
        // From the comparison on, the elephant and the child stroll to stand abreast on the near shore.
    double a = cam.yaw - PI + std::max(0.0, t - 17.0) * 0.035;
    auto rim = [&](double ang, double r) { return V2{std::cos(ang) * r, std::sin(ang) * r}; };
    double gather = smooth(15.6, 17.6, t);
    Thing big_one = walker(0, t), small_one = walker(1, t);
    big_one.pos = mix(big_one.pos, rim(a - 0.06, 3.9), gather);
    big_one.size = mix(1.0, 0.8, gather);
    small_one.pos = mix(small_one.pos, rim(a - 0.78, 4.3), gather);
    small_one.size = mix(1.0, 1.35, gather);
    small_one.moving = std::max(small_one.moving, gather);
    things.push_back(big_one);
    things.push_back(small_one);
    things.push_back(walker(2, t));
    std::sort(things.begin(), things.end(), [&](const Thing& a, const Thing& b) {
        auto depth = [&](V2 p) { V2 d = p - cam.target; return d.x * view.ahead.x + d.y * view.ahead.y; };
        return depth(a.pos) > depth(b.pos);
    });
    for (const Thing& o : things) draw_thing(view, o, t);

    if (t >= 17.0) {
        // The three walks lift off the island and pull straight; lengths share one scale.
        float dim = float(smooth(17.2, 18.4, t) * (1 - smooth(21.9, 22.4, t)));
        if (dim > 0)
            for (int y = 300; y < 960; y++)
                for (int x = 0; x < W; x++) {
                    float a = dim * 0.72f * float(smooth(300, 420, y) * smooth(960, 860, y));
                    blend(x, y, srgb(0x1d1836), a);
                }
        float gone = float(1 - smooth(21.9, 22.4, t));
        for (int who = 0; who < 3 && gone > 0; who++) {
            std::vector<V2> pts;
            std::vector<double> arc;
            std::vector<bool> ok;
            cord_points(view, who, walks[who].steps, pts, arc, ok);
            double g = smooth(17.15 + who * 0.25, 18.5 + who * 0.25, t), scale = 850.0 / walks[2].length;
            for (size_t i = 0; i < pts.size(); i++)
                pts[i] = mix(pts[i], {96 + arc[i] * scale, 520 + who * 150.0}, g);
            double r = mix(who == 2 ? 2.0 : 3.5, 9.0, lift);
            for (int pass = 0; pass < 2; pass++)
                for (size_t i = 0; i + 1 < pts.size(); i++)
                    stroke(pts[i] + V2{0, pass ? 0.0 : 6.0}, pts[i + 1] + V2{0, pass ? 0.0 : 6.0}, r, r,
                           pass ? CORD[who] * 1.1f : srgb(0x1a1228), gone * (pass ? 1.f : 0.7f));
            if (g > 0.99)
                for (double x : {96.0, 96 + walks[who].length * scale})
                    stroke({x, 500 + who * 150.0}, {x, 540 + who * 150.0}, 5, 5, {1, 0.97f, 0.9f}, gone);
        }
    }
    float cards = float(smooth(22.1, 22.7, t) * (1 - smooth(24.35, 24.75, t)));
    if (cards > 0) {
        // Two maps of the one island, one drawn with long steps and one with short.
        for (int m = 0; m < 2; m++) {
            double cx = m ? 718 : 272, cy = 640 + (1 - smooth(22.1, 22.8, t)) * (m ? 120 : 60);
            for (int y = int(cy - 250); y < int(cy + 250); y++)
                for (int x = int(cx - 210); x < int(cx + 210); x++) {
                    double dx = std::max(0.0, std::abs(x - cx) - 190), dy = std::max(0.0, std::abs(y - cy) - 230);
                    float a = clampf(float(20 - std::hypot(dx, dy)));
                    float grain = vnoise(x / 3.0, y / 3.0) * 0.08f + vnoise(x / 60.0, y / 60.0) * 0.12f;
                    blend(x, y, srgb(0xf3e3bd) * (0.9f + grain), a * cards);
                }
            const Walk& w = walks[m ? 2 : 0];
            int stride = m ? 4 : 1;
            V2 prev{0, 0};
            for (size_t i = 0;; i += stride) {
                size_t j = std::min(i, w.peg.size() - 1);
                V2 q{cx + w.peg[j].x * 29, cy - 20 - w.peg[j].y * 29};
                if (i) stroke(prev, q, m ? 2.2 : 4.5, m ? 2.2 : 4.5, m ? srgb(0x3d5a14) : srgb(0xb52a22), cards);
                prev = q;
                if (j == w.peg.size() - 1) break;
            }
        }
    }
    if (t > 17.4) {
        V2 c{845, 1235};
        double r = 122 * smooth(17.4, 18.0, t);
        V2 from{0, 0};
        double k;
        V2 shorep{std::cos(cam.yaw - PI + 0.75) * 4.4, std::sin(cam.yaw - PI + 0.75) * 4.4};
        view.project(shorep, 0, from, k);
        if (r > 3) lens(c, r, t, from);
    }
}

int main(int argc, char** argv) {
    make_coast();
    walks[0] = divide(2.5);
    walks[1] = divide(0.5);
    walks[2] = divide(0.01);
    if (argc > 1 && !strcmp(argv[1], "--info")) {
        for (int i = 0; i < FRAMES; i++) {
            double t = i / double(FPS);
            int kind = t < 6.0 ? 0 : t < 10.2 ? 1 : 2;
            double s = std::floor(laid(kind, t));
            printf("%d %d %.0f %.3f\n", i, kind, s, s >= walks[kind].steps - 0.5 ? walks[kind].length : s * walks[kind].step);
        }
        for (const Walk& w : walks) printf("total %g %d %.2f\n", w.step, w.steps, w.length);
        return 0;
    }
    std::vector<double> times;
    for (int i = 1; i < argc; i++) times.push_back(atof(argv[i]));
    if (times.empty())
        for (int i = 0; i < FRAMES; i++) times.push_back(i / double(FPS));
    std::vector<Thing> deco = decor();
    std::vector<uint8_t> out(W * H * 3);
    for (double t : times) {
        render(t, deco);
#pragma omp parallel for
        for (int y = 0; y < H; y++)
            for (int x = 0; x < W; x++) {
                C c = img[y * W + x];
                double vx = (x - 540) / 1400.0, vy = (y - 960) / 1700.0;
                c = c * float(1 - (vx * vx + vy * vy) * 0.5);
                float grain = (hashf(x + int(t * 977), y) - 0.5f) / 255;
                const float v[3] = {c.r, c.g, c.b};
                for (int i = 0; i < 3; i++) {
                    float l = v[i] <= 0.75f ? v[i] : 0.75f + 0.25f * (1 - std::exp(-(v[i] - 0.75f) / 0.25f));
                    out[(y * W + x) * 3 + i] = uint8_t(clampf(std::pow(std::max(0.f, l), 1 / 2.2f) + grain) * 255 + 0.5f);
                }
            }
        fwrite(out.data(), 1, out.size(), stdout);
    }
}
