// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V102, "Butter side down": our own painter. Usage: toast FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// One world in centimeters (x to the right, y up, the floor at 0) holds both tables, so they are to one scale by
// construction, and a camera (center and pixels per centimeter) is the only thing that changes between the kitchen,
// the climb to the giraffe, and the comparison. Shapes are 2D distance functions with a lit and a shaded rim. The
// slice is a slab in three dimensions, turned about the table edge and seen a little from above and from the side,
// so which face is up is what its geometry says.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f, DEG = PI / 180;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float hash(float x, float y) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }

static std::vector<C> img(W * H);
static float T = 0;

// Fills where `d` is negative inside `lo`..`hi` (screen pixels) with `paint`; `edge` sizes the rims, `soft` blurs.
template <class F, class G> static void fill_with(F d, G paint, V lo, V hi, float a, float edge, float soft) {
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(W - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
    const V sun{-.61f, -.79f};
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++) {
            V p{x + .5f, y + .5f};
            float v = d(p);
            float cov = soft > 0 ? 1 - smooth(-soft, soft, v) : clamp01(.5f - v);
            if (cov <= 0) continue;
            C c = paint(p);
            if (edge > 0) {
                float lit = clamp01(d(p + sun * edge) * .12f);
                float dark = clamp01(d(p - sun * (edge * 1.8f)) * .08f);
                c = mix(c, {min(1.f, c.r * 1.2f + .13f), min(1.f, c.g * 1.12f + .08f), c.b * 1.04f}, lit * .7f);
                c = mix(c, {c.r * .66f, c.g * .60f, c.b * .78f}, dark * .75f);
            }
            C &o = img[y * W + x];
            o = mix(o, c, cov * a);
        }
}
template <class F> static void fill(F d, V lo, V hi, C col, float a = 1, float edge = 0, float soft = 0) {
    fill_with(d, [=](V) { return col; }, lo, hi, a, edge, soft);
}

// Screen-space shapes.
static void s_oval(V c, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    if (rx < .5f || ry < .5f) return;
    fill([=](V p) { V q = p - c; return (len({q.x / rx, q.y / ry}) - 1) * min(rx, ry); }, c - V{rx, ry}, c + V{rx, ry}, col, a, edge, soft);
}
static auto capsule_d(V a, V b, float ra, float rb) {
    V ab = b - a;
    float l2 = max(1e-4f, dot(ab, ab));
    return [=](V p) { float h = clamp01(dot(p - a, ab) / l2); return len(p - a - ab * h) - mix(ra, rb, h); };
}
static void s_limb(V a, V b, float ra, float rb, C col, float al = 1, float edge = 0) {
    float r = max(ra, rb);
    fill(capsule_d(a, b, ra, rb), {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, col, al, edge);
}
static void s_poly(const std::vector<V> &v, C col, float a = 1, float edge = 0) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    fill([&](V p) {
        float d = 1e18f, s = 1;
        for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
            V e = v[j] - v[i], w = p - v[i], q = w - e * clamp01(dot(w, e) / max(1e-4f, dot(e, e)));
            d = min(d, dot(q, q));
            bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = e.x * w.y > e.y * w.x;
            if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
        }
        return s * std::sqrt(d) - .7f;
    }, lo, hi, col, a, edge);
}

// The camera: the world point at the middle of the picture, and pixels per centimeter.
static float CX, CY, Z;
static float MIRROR = 0;
static bool mirrored = false;  // draw shapes reversed about the world x of MIRROR
static V S(float x, float y) {
    if (mirrored) x = 2 * MIRROR - x;
    return {540 + (x - CX) * Z, 960 - (y - CY) * Z};
}

// World-space shapes, sizes in centimeters.
static void oval(float x, float y, float rx, float ry, C col, float a = 1, float edge = 0, float soft = 0) {
    s_oval(S(x, y), rx * Z, ry * Z, col, a, edge * Z, soft * Z);
}
static void disc(float x, float y, float r, C col, float a = 1, float edge = 0, float soft = 0) { oval(x, y, r, r, col, a, edge, soft); }
static void limb(float x0, float y0, float x1, float y1, float r0, float r1, C col, float edge = 0, float a = 1) {
    s_limb(S(x0, y0), S(x1, y1), r0 * Z, r1 * Z, col, a, edge * Z);
}
static void box(float x0, float y0, float x1, float y1, float r, C col, float a = 1, float edge = 0, float soft = 0) {
    V lo = S(x0, y1), hi = S(x1, y0), c = (lo + hi) * .5f, h = (hi - lo) * .5f;
    float rr = r * Z;
    fill([=](V p) { V q{std::fabs(p.x - c.x) - h.x + rr, std::fabs(p.y - c.y) - h.y + rr};
                    return len({max(q.x, 0.f), max(q.y, 0.f)}) + min(max(q.x, q.y), 0.f) - rr; }, lo, hi, col, a, edge * Z, soft * Z);
}
static void poly(std::initializer_list<V> w, C col, float a = 1, float edge = 0) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q.x, q.y));
    s_poly(v, col, a, edge * Z);
}

struct K { float t, v; };
static float track(std::initializer_list<K> k, float t) {
    const K *prev = k.begin();
    if (t <= prev->t) return prev->v;
    for (const K *it = k.begin() + 1; it != k.end(); ++it) {
        if (t <= it->t) return mix(prev->v, it->v, smooth(prev->t, it->t, t));
        prev = it;
    }
    return prev->v;
}

static const C INK = rgb(0x24182a), CREAM = rgb(0xfbefd8), BUTTER = rgb(0xffd93b), CRUST = rgb(0x8a4a1f),
               BREAD = rgb(0xd99a4a), BROWN = rgb(0xb56f30), WOOD = rgb(0x9b5a36), ORANGE = rgb(0xff8a2a),
               DOG = rgb(0xe9d3ac), PATCH = rgb(0x8d4f2c), HIDE = rgb(0xf0b650), SPOT = rgb(0x9a5324), RED = rgb(0xd5503f);

// ---- the slice ------------------------------------------------------------------------------------------------

struct P3 { float x, y, z; };
constexpr float YAW = 24 * DEG, PITCH = 33 * DEG;
// Turns a point of the slice by `th` about the axis toward us (its butter face tips to the right), then views it.
static P3 view(P3 p, float th) {
    float x = p.x * std::cos(th) + p.y * std::sin(th), y = -p.x * std::sin(th) + p.y * std::cos(th), z = p.z;
    float xx = x * std::cos(YAW) - z * std::sin(YAW), zz = x * std::sin(YAW) + z * std::cos(YAW);
    return {xx, y * std::cos(PITCH) - zz * std::sin(PITCH), zz * std::cos(PITCH) + y * std::sin(PITCH)};
}
// The outline of a sandwich loaf slice, in (x, z) half-widths; the two shoulders are at the far end.
static const V LOAF[] = {{-.82f, 1}, {.82f, 1}, {.9f, .9f}, {.9f, -.34f}, {1.04f, -.56f}, {1, -.84f}, {.78f, -1.02f}, {.4f, -1.1f},
                         {0, -1.02f}, {-.4f, -1.1f}, {-.78f, -1.02f}, {-1, -.84f}, {-1.04f, -.56f}, {-.9f, -.34f}, {-.9f, .9f}};
static const V PAT[] = {{-.42f, .34f}, {.02f, .52f}, {.5f, .28f}, {.44f, -.3f}, {.1f, -.62f}, {-.3f, -.42f}, {-.58f, -.14f}};

// Draws the slice with its middle at world (x, y), turned by `th`, `r` its half-width in centimeters.
static void toast(float x, float y, float th, float r, float a = 1, bool ghost = false) {
    const float h = r * .2f;
    auto at = [&](V q, float up) { P3 v = view({q.x * r, up, q.y * r}, th); return S(x + v.x, y + v.y); };
    const int n = sizeof(LOAF) / sizeof(*LOAF);
    float face = view({0, 1, 0}, th).z > 0 ? 1.f : -1.f;
    for (int i = 0; i < n; i++) {
            V p = LOAF[i], q = LOAF[(i + 1) % n], e = q - p, nn = V{e.y, -e.x} * (1 / max(1e-4f, len(e)));
            if (dot(nn, (p + q) * .5f) < 0) nn = nn * -1;
            P3 m = view({nn.x, 0, nn.y}, th);
            if (m.z <= 0) continue;
            float light = clamp01(.55f + .45f * (-m.x * .5f + m.y * .8f));
            s_poly({at(p, h), at(q, h), at(q, -h), at(p, -h)}, mix(rgb(0x5a2c14), CRUST, light), a);
        }
    std::vector<V> outer, inner, pat;
    for (V q : LOAF) outer.push_back(at(q, face * h)), inner.push_back(at(q * .86f, face * h));
    float light = clamp01(.6f + .5f * view({0, face, 0}, th).y);
    s_poly(outer, mix(CRUST, rgb(0xa8652c), light), a, ghost ? 0 : 2 * Z / 9);
    if (face > 0) {  // the buttered face
        s_poly(inner, mix(BROWN, rgb(0xf0bc66), light), a);
        for (V q : PAT) pat.push_back(at(q * 1.12f, h * 1.05f));
        s_poly(pat, mix(rgb(0xf0b91f), BUTTER, light), a, ghost ? 0 : 1.5f * Z / 9);
        if (!ghost) s_limb(at({-.28f, .1f}, h * 1.2f), at({.02f, -.3f}, h * 1.2f), r * Z * .07f, r * Z * .03f, rgb(0xfff6b8), a);
    } else {  // the plain face, with the toaster's bars
        s_poly(inner, mix(rgb(0x8d4f22), BREAD, light), a);
        if (!ghost)
            for (int i = -1; i <= 1; i++)
                s_limb(at({-.6f, i * .42f + .06f}, -h * 1.02f), at({.6f, i * .42f - .06f}, -h * 1.02f), r * Z * .055f, r * Z * .055f, rgb(0x8a4a1f), a * .7f);
    }
}
// Butter squeezed out around a slice that landed face down.
static void splat(float x, float amount, float r) {
    if (amount <= 0) return;
    oval(x, 1, r * 1.45f * amount, r * .42f * amount, BUTTER, 1, .5f);
    for (int i = 0; i < 7; i++) {
        float a = i * 2 * PI / 7 + .3f, d = r * (1.3f + .5f * hash(i, 3)) * amount;
        disc(x + std::cos(a) * d, 1 + std::sin(a) * d * .3f, r * .09f, BUTTER, 1, .3f);
    }
}

// ---- the path of the two falls ----------------------------------------------------------------------------------

constexpr float R = 12.5f;     // the slice's half-width, cm: drawn larger than life so that its face can be read
constexpr float TG = 200;      // the giraffe table's edge; the breakfast table's edge is at 0
struct Pose { float x, y, th; };

// On the table, over the edge, and down: `u` runs 0 to 1 slide and tip, 1 to 2 the fall of `height` to the floor.
static Pose path(float edge, float height, float turns, float u) {
    const float rest = height + R * .2f, tip = 28 * DEG;
    if (u < 1) {
        float over = smooth(.55f, 1, u);
        return {edge - 15 + 21 * u * u * (3 - 2 * u), rest - 3 * over * over, tip * over * over};
    }
    float f = u - 1;
    return {edge + 6 + 9 * std::sin(min(1.f, f) * PI * .5f), mix(rest - 3, 2.6f, f * f), mix(tip, turns * PI, f)};
}

// The clock of each fall as `u` above.
static float u_first(float t) {
    if (t < 1.55f) return 1.12f + .88f * (t / 1.55f);                                     // at speed, already off the edge
    if (t < 1.95f) return 2;                                                             // lies there
    if (t < 2.75f) return 2 * (1 - smooth(1.95f, 2.75f, t));                             // flies back up
    if (t < 4.7f) return track({{2.9f, 0}, {4.7f, 1}}, t);                               // slides, slowly
    if (t < 8.3f) return 1 + clamp01((t - 4.7f) / 3.6f);
    return 2;
}
static float u_second(float t) {
    if (t < 12.7f) return 0;
    if (t < 14.3f) return track({{12.7f, 0}, {14.3f, 1}}, t);
    return 1 + clamp01((t - 14.3f) / 4.7f);
}

// ---- the places -------------------------------------------------------------------------------------------------

static void room() {
    for (int y = 0; y < H; y++) {
        float wy = CY + (960 - y) / Z;
        C c = mix(rgb(0x2f7f86), rgb(0x57a6a4), clamp01(wy / 500));
        for (int x = 0; x < W; x++) img[y * W + x] = c;
    }
    const float tile = 30;
    float x0 = CX - 540 / Z, x1 = CX + 540 / Z, y0 = max(0.f, CY - 960 / Z), y1 = CY + 960 / Z;
    for (int j = int(y0 / tile); j <= int(min(y1, 150.f) / tile); j++)
        for (int i = int(std::floor(x0 / tile)) - 1; i <= int(x1 / tile) + 1; i++) {
            float x = i * tile + (j % 2) * tile / 2;
            box(x + .8f, j * tile + .8f, x + tile - .8f, j * tile + tile - .8f, 2.5f, mix(rgb(0x7fc0b8), rgb(0x94ccc0), hash(i, j)), .75f);
        }
    box(x0 - 10, 150, x1 + 10, 156, 1, CREAM, 1, 1);
    for (float x = std::floor(x0 / 60) * 60; x < x1 + 60; x += 60)  // wallpaper sprigs above the tiles
        for (int j = 0; j < 9; j++) {
            float yy = 185 + j * 55, xx = x + (j % 2) * 30;
            disc(xx, yy, 2.6f, rgb(0xbfe0cf), .6f);
            disc(xx - 4, yy - 4, 1.8f, rgb(0xbfe0cf), .5f);
            disc(xx + 4, yy - 4, 1.8f, rgb(0xbfe0cf), .5f);
        }
    // a window high on the left of each table, and its light
    for (auto [wx, wy] : {std::pair<float, float>{-30, 98}, {128, 352}}) {
        float ww = wy > 200 ? 44 : 34, hh = wy > 200 ? 62 : 40;
        disc(wx, wy, 80, rgb(0xffe2a0), .22f, 0, 60);
        box(wx - ww / 2 - 4, wy - hh / 2 - 4, wx + ww / 2 + 4, wy + hh / 2 + 4, 4, CREAM, 1, 2);
        box(wx - ww / 2, wy - hh / 2, wx + ww / 2, wy + hh / 2, 2, rgb(0xbfe6f2));
        disc(wx - ww * .2f, wy + hh * .2f, 7, rgb(0xfff2bd));
        disc(wx + ww * .18f, wy - hh * .15f, 6, rgb(0xffffff), .9f);
        disc(wx + ww * .3f, wy - hh * .12f, 4.5f, rgb(0xffffff), .9f);
        limb(wx, wy - hh / 2, wx, wy + hh / 2, .9f, .9f, CREAM);
        limb(wx - ww / 2, wy, wx + ww / 2, wy, .9f, .9f, CREAM);
    }
    // a shelf with jars over the breakfast table
    box(28, 101, 82, 104, .6f, WOOD, 1, .8f);
    box(34, 104, 43, 117, 2, rgb(0xe8a04b), 1, 1.5f);
    box(33, 117, 44, 120, .5f, CREAM);
    box(48, 104, 55, 113, 2, RED, 1, 1.5f);
    disc(69, 111, 7, rgb(0xfbefd8), 1, 1.5f);
    limb(69, 111, 69, 115, .5f, .5f, INK);
    limb(69, 111, 72, 110, .5f, .5f, INK);
    // the floor
    for (int y = max(0, int(S(0, 0).y)); y < H; y++) {
        float depth = y - S(0, 0).y;
        for (int x = 0; x < W; x++) {
            float wz = std::log(1 + depth / (8 * Z)) * 26, wx = (x - 540) / (Z * (1 + depth / (60 * Z))) + CX;
            bool odd = (int(std::floor(wx / 24)) + int(std::floor(wz / 14))) & 1;
            img[y * W + x] = mix(odd ? rgb(0xc47a4e) : rgb(0xd89563), rgb(0x8d4a43), clamp01(depth / 900));
        }
    }
    box(x0 - 10, -1.6f, x1 + 10, 1.2f, .5f, rgb(0x6d3b3f));
}

// A table with its edge at `edge`, its top `h` high; the breakfast things stand on it.
static void table(float edge, float h) {
    float left = edge - (h > 100 ? 85 : 92);
    oval((left + edge) / 2, 0, 56, 5, INK, .25f, 0, 3);
    for (float x : {left + 9, edge - 9}) {
        limb(x, h - 6, x, 1, 3.4f, 2.6f, WOOD, 2);
        if (h > 100)
            for (float y = 60; y < h - 30; y += 70) disc(x, y, 4.6f, rgb(0x7c4429), 1, 1.5f);
    }
    if (h > 100) limb(left + 9, 40, edge - 9, 40, 1.8f, 1.8f, WOOD, 1);
    box(left, h - 6, edge, h, 1.2f, WOOD, 1, 1.2f);
    // the cloth, checked, hanging to the edge
    box(left - 1, h - 3, edge - .5f, h + .6f, .8f, CREAM, 1, .6f);
    for (float x = left; x < edge - 6; x += 10) {
        poly({{x, h - 3}, {x + 10, h - 3}, {x + 5, h - 11}}, CREAM, 1, .6f);
        box(x + 1.5f, h - 3, x + 6.5f, h + .6f, 0, RED, .85f);
    }
    // mug, steam, jam jar, plate
    float mx = edge - 36;
    box(mx, h, mx + 12, h + 15, 2.4f, RED, 1, 2);
    for (float a = -1.4f; a < 1.4f; a += .25f) disc(mx + 12 + std::cos(a) * 5, h + 8 + std::sin(a) * 5, 1.5f, RED);
    disc(mx + 6, h + 7, 2.6f, CREAM);
    for (int k = 0; k < 2; k++)
        for (int i = 0; i < 14; i++) {
            float yy = h + 19 + i * 2.2f, xx = mx + 4 + k * 4 + std::sin(i * .5f - T * 2.4f + k * 2) * 2.2f * (i / 10.f);
            disc(xx, yy, 1.5f + i * .1f, CREAM, .32f * (1 - i / 14.f), 0, 1.2f);
        }
    float jx = edge - 49;
    box(jx, h, jx + 13, h + 17, 3, rgb(0x9b2f52), 1, 2);
    box(jx - .5f, h + 17, jx + 13.5f, h + 21, 1, CREAM, 1, 1);
    box(jx + 2.5f, h + 5, jx + 10.5f, h + 11, 1, CREAM);
    oval(edge - 15, h + 1.4f, 13, 2.2f, rgb(0xf7f3ea), 1, 1);
    limb(edge - 24, h + 3, edge - 7, h + 4.5f, .8f, 1.4f, rgb(0xc9ced6), .5f);
}

// ---- the dog ------------------------------------------------------------------------------------------------------

// Sits with its hind end at the right, looking left at (tx, ty). `down` lowers the head to the floor in front.
static void dog(float x, float tx, float ty, float down, float wag, float tongue, float happy) {
    oval(x, .5f, 20, 3.6f, INK, .3f, 0, 2);
    float tw = std::sin(T * (wag > .5f ? 17.f : 3.f)) * (.25f + .6f * wag);
    limb(x + 13, 9, x + 23 + 5 * std::sin(tw), 17 + 7 * tw, 3.4f, 1.6f, DOG, 1.4f);
    oval(x + 7, 12, 12.5f, 12, DOG, 1, 3);
    oval(x + 9, 17, 7, 6, PATCH, 1, 2);
    oval(x + 1, 2.6f, 8, 3.2f, DOG, 1, 1.5f);
    limb(x + 4, 16, x - 6, 27, 11, 9.5f, DOG, 3);
    for (float dx : {-9.f, -2.f}) {
        limb(x + dx, 24, x + dx - 1, 3.4f, 4, 3, dx < -5 ? DOG : rgb(0xd9bf96), 1.5f);
        oval(x + dx - 2.6f, 2.4f, 4.6f, 2.6f, DOG, 1, 1.2f);
    }
    float hx = x - 9, hy = 40;
    float ang = std::atan2(ty - hy, max(8.f, hx - tx));  // up is positive, facing left
    ang = std::fmin(1.05f, std::fmax(-.55f, ang));
    hx = mix(hx, x - 18, down), hy = mix(hy, 17, down), ang = mix(ang, -.42f, down);
    limb(x - 5, 28, hx + 2, hy - 2, 7.5f, 7, DOG, 2);
    {  // the collar lies across the neck wherever the neck goes, and its tag hangs from the throat end
        V n0{x - 5, 28}, n1{hx + 2, hy - 2}, along = (n1 - n0) * (1 / max(1.f, len(n1 - n0))), across{-along.y, along.x};
        if (across.x > 0) across = across * -1;
        V c = mix(n0, n1, .42f), e0 = c + across * 6.6f, e1 = c - across * 6.6f;
        limb(e0.x, e0.y, e1.x, e1.y, 1.7f, 1.7f, RED, .7f);
        disc(e0.x + .6f, e0.y - 2, 1.9f, BUTTER, 1, .7f);
    }
    V f{-std::cos(ang), std::sin(ang)}, up{std::sin(ang), std::cos(ang)};
    auto at = [&](float a, float b) { return V{hx, hy} + f * a + up * b; };
    auto dl = [&](V a, V b, float ra, float rb, C c, float e) { limb(a.x, a.y, b.x, b.y, ra, rb, c, e); };
    dl(at(-1, 0), at(0, 0), 11, 11, DOG, 3);
    dl(at(5, -2.5f), at(14, -2), 6.2f, 4.8f, CREAM, 1.8f);                 // muzzle
    if (tongue > 0) dl(at(12, -7), at(14 + tongue * 3, -8 - 6 * tongue), 2.4f, 2.8f, rgb(0xee7f8e), .8f);
    dl(at(3, -6), at(10.5f, -6.4f - tongue * 1.5f), 3.2f, 2, rgb(0xdcc097), .6f);  // jaw
    dl(at(6, -5.2f), at(14.5f, -4.8f), .55f, .45f, rgb(0x5a3448), 0);
    V nose = at(17.5f, -.2f);
    disc(nose.x, nose.y, 2.7f, INK, 1, .8f);
    disc(nose.x - .6f, nose.y + 1, .7f, rgb(0xffffff), .8f);
    V e = at(4.5f, 3);
    float blink = std::fmod(T + .7f, 2.7f) < .12f ? .15f : 1;
    if (happy > .5f) {
        V a = at(2, 2.6f), m = at(4.5f, 5), b = at(7, 2.6f);
        dl(a, m, .7f, .7f, INK, 0), dl(m, b, .7f, .7f, INK, 0);
    } else {
        oval(e.x, e.y, 3, 3.2f * blink, rgb(0xfffaf0));
        disc(e.x + f.x * .8f, e.y + f.y * .8f, 2.1f * blink, INK);
        disc(e.x + f.x * .2f - .5f, e.y + .9f, .65f * blink, rgb(0xffffff));
        dl(at(1.5f, 8), at(7.5f, 7.4f), 1, .8f, PATCH, 0);
    }
    float flop = std::sin(T * 3.1f) * .6f + (happy > .5f ? std::sin(T * 14) * 1.2f : 0);
    V root = at(-4, 7.5f), tip = {at(-10, 3).x - 1 + flop, at(-10, 3).y - 8};
    dl(root, tip, 3.6f, 5.4f, PATCH, 1.8f);
}

// ---- the giraffe --------------------------------------------------------------------------------------------------

// A limb of hide: patches are the cells of a jittered grid, kept in the hide's own centimeters.
static void hide(float x0, float y0, float x1, float y1, float r0, float r1, float cell = 15) {
    V a = S(x0, y0), b = S(x1, y1);
    float ra = r0 * Z, rb = r1 * Z, r = max(ra, rb);
    fill_with(capsule_d(a, b, ra, rb), [=](V p) {
        float u = (CX + (p.x - 540) / Z) / cell, v = (CY - (p.y - 960) / Z) / cell, d1 = 9, d2 = 9;
        for (int j = -1; j <= 1; j++)
            for (int i = -1; i <= 1; i++) {
                float gx = std::floor(u) + i, gy = std::floor(v) + j;
                V q{gx + .15f + .7f * hash(gx, gy) - u, gy + .15f + .7f * hash(gy, gx + 9) - v};
                float d = len(q);
                if (d < d1) d2 = d1, d1 = d; else d2 = min(d2, d);
            }
        return mix(HIDE, SPOT, smooth(.11f, .17f, d2 - d1));
    }, {min(a.x, b.x) - r, min(a.y, b.y) - r}, {max(a.x, b.x) + r, max(a.y, b.y) + r}, 1, 5 * Z, 0);
}

// Stands behind the tall table and reaches over it; `look` lowers its head to watch the slice go.
static void giraffe(float look) {
    for (auto [x, k] : {std::pair<float, float>{92, 0}, {112, 1}, {166, 1}, {184, 0}}) {
        hide(x, 215, x + (k ? 2 : -2), 104, 13, 7);
        hide(x + (k ? 2 : -2), 104, x + (k ? 1 : -3), 12, 7, 5.5f);
        box(x - 8 + (k ? 1 : -3), 0, x + 8 + (k ? 1 : -3), 13, 4, rgb(0x5b3526), 1, 2);
    }
    limb(92, 250, 70, 190, 3, 2, HIDE, 1);
    disc(68, 182, 8, SPOT, 1, 2);
    hide(108, 238, 168, 252, 36, 40, 19);
    float hx = 172 + 6 * look + std::sin(T * 1.3f) * 1.5f, hy = 395 - 24 * look;
    float mx = 152, my = 322 - 4 * look;
    hide(160, 260, mx, my, 27, 16);
    hide(mx, my, hx - 8, hy - 4, 16, 11.5f, 12);
    for (int i = 0; i < 14; i++) {  // the tufts down the neck
        float u = i / 14.f, x = mix(mix(150.f, 134.f, u), mix(134.f, hx - 18, u), u), y = mix(mix(280.f, 340.f, u), mix(340.f, hy + 8, u), u);
        limb(x, y, x - 7, y + 3 + std::sin(T * 2 + i) * 1.2f, 3.6f, 1.2f, SPOT, .5f);
    }
    float flick = std::sin(T * 2.1f) * 3 + (std::fmod(T, 2.3f) < .25f ? 6 : 0);
    for (float s : {-1.f, 1.f}) {
        limb(hx - 4 + s * 9, hy + 10, hx - 6 + s * 12, hy + 32, 3, 2.4f, s < 0 ? rgb(0xd99c3c) : HIDE, 1);
        disc(hx - 6 + s * 12, hy + 34, 4.6f, SPOT, 1, 1.5f);
    }
    limb(hx - 12, hy + 7, hx - 36, hy + 14 + flick, 8, 2, HIDE, 2);
    limb(hx - 15, hy + 8, hx - 30, hy + 12.5f + flick, 4, 1, rgb(0xe59a86), .5f);
    limb(hx - 4, hy + 2, hx + 2, hy - 1, 18, 18, HIDE, 4);
    float chew = std::sin(T * 7.5f);
    oval(hx + 21 + chew * 1.5f, hy - 14.5f - std::fabs(chew) * 1.5f, 11, 5.5f, rgb(0xe0a75a), 1, 2);  // lower lip, chewing sideways
    limb(hx + 6, hy - 3, hx + 28, hy - 10, 14, 10.5f, rgb(0xf6cf87), 3);
    disc(hx + 33, hy - 6, 2, INK);
    limb(hx + 15, hy - 15, hx + 34, hy - 15 + chew, 1, 1, rgb(0x7a3d28));
    disc(hx + 4, hy + 5, 7.4f, rgb(0xfffaf0), 1, 1);
    float blink = std::fmod(T + 1.3f, 3.1f) < .13f ? .12f : 1;
    oval(hx + 6, hy + 5 - 3 * look, 4.6f, 4.6f * blink, INK);
    disc(hx + 4.5f, hy + 7 - 3 * look, 1.4f * blink, rgb(0xffffff));
    limb(hx - 3, hy + 10.5f, hx + 12, hy + 10.5f, 2.2f, 1.6f, rgb(0xd99c3c), .6f);  // lid
    for (int i = 0; i < 3; i++) limb(hx - 2 + i * 4.f, hy + 11.5f, hx - 6 + i * 4.f, hy + 17, .9f, .3f, INK);
}

// ---- marks -----------------------------------------------------------------------------------------------------

// How far the slice has turned: a dial on the screen, filled clockwise from butter up.
static void dial(float th, float a) {
    if (a <= 0) return;
    V c{832, 700};
    s_oval(c, 104, 104, INK, .78f * a);
    for (float q = 0; q < th; q += .025f) s_limb(c + V{std::sin(q) * 56, -std::cos(q) * 56}, c + V{std::sin(q) * 86, -std::cos(q) * 86}, 7, 7, ORANGE, a);
    s_limb(c + V{0, -100}, c + V{0, -46}, 4, 4, CREAM, a);
    V end = c + V{std::sin(th), -std::cos(th)} * 84;
    s_limb(c, end, 10, 6, CREAM, a);
    s_oval(end, 17, 17, BUTTER, a);
    s_oval(c, 14, 14, CREAM, a);
}
// The height of a table, from the floor to its top.
static void height_mark(float x, float h, float grow) {
    if (grow <= 0) return;
    V a = S(x, 0), b = S(x, h * grow);
    s_limb(a, b, 7, 7, ORANGE);
    s_limb(a + V{-24, 0}, a + V{24, 0}, 7, 7, ORANGE);
    s_limb(b + V{-24, 0}, b + V{24, 0}, 7, 7, ORANGE);
}

// ---- the film ---------------------------------------------------------------------------------------------------

constexpr float CLIMB = 10.6f, WIDE = 20.3f;  // the camera leaves for the giraffe, and for the comparison

static void camera(float t) {
    const float ax = 15, ay = 45, az = 8.0f;
    CX = ax, CY = ay, Z = az;
    if (t < 9) Z = az * (1 + .05f * smooth(0, 8.5f, t));
    else if (t < CLIMB) Z = az * mix(1.05f, .97f, smooth(8.7f, 9.8f, t));
    else if (t < 13.0f) {  // climb to the giraffe
        float k = smooth(CLIMB, 13.0f, t);
        CX = mix(ax, 192, smooth(CLIMB, 12.2f, t)), CY = mix(ay, 345, k), Z = std::exp(mix(std::log(az * .97f), std::log(5.6f), k));
    } else if (t < WIDE) {  // follow the slice down, keeping it left of the dial
        Pose p = path(TG, 300, 2, u_second(t));
        float k = smooth(13.6f, 15.0f, t), low = smooth(18.2f, 19.4f, t);
        Z = mix(mix(5.6f, 8.2f, k), 8.2f, low);
        CX = mix(mix(192.f, p.x + 100 / Z, k), 232, low), CY = mix(mix(345.f, max(48.f, p.y - 4), k), 48, low);
    } else {
        float k = smooth(WIDE, 21.7f, t);
        CX = mix(232, 100, k), CY = mix(48, 128, k), Z = std::exp(mix(std::log(8.2f), std::log(2.75f), k)) * (1 + .025f * smooth(22, 26.8f, t));
    }
}

static void frame(float t) {
    camera(t);
    room();
    const bool wide = t >= WIDE + .5f;
    giraffe(smooth(14.2f, 15.4f, t) * (1 - smooth(21.5f, 22.5f, t)));
    table(TG, 300);
    table(0, 75);

    // the breakfast table's slice
    Pose a = path(0, 75, 1, u_first(t));
    if (t >= 8.3f) a = path(0, 75, 1, 2);
    bool down = (t >= 1.55f && t < 1.95f) || t >= 8.3f;
    if (down) splat(a.x, smooth(0, .18f, t >= 8.3f ? t - 8.3f : t - 1.55f), R);
    // faint copies of where it has been
    if (t > 4.7f && t < CLIMB + 1) {
        float u = u_first(t);
        for (float q : {1.02f, 1.5f, 1.76f})
            if (u > q + .05f) { Pose g = path(0, 75, 1, q); toast(g.x, g.y, g.th, R, .48f, true); }
    }
    if (wide)
        for (float q : {1.02f, 1.6f, 1.82f}) { Pose g = path(0, 75, 1, q); toast(g.x, g.y, g.th, R * 1.15f, .8f * smooth(20.8f, 21.8f, t)); }
    float dy = down ? std::sin(min(1.f, (t >= 8.3f ? t - 8.3f : t - 1.55f) * 4) * PI) * 2.5f : 0;
    toast(a.x, a.y + dy, a.th, R);

    // the giraffe table's slice, and the dog's claim on it
    float u2 = u_second(t);
    Pose b = path(TG, 300, 2, u2);
    const float landed = 19.0f;
    if (u2 > 1 && u2 < 2.01f)
        for (int i = 1; i <= 7; i++) {
            float q = 1 + i / 8.f;
            if (u2 > q + .03f && !wide) { Pose g = path(TG, 300, 2, q); toast(g.x, g.y, g.th, R, .42f, true); }
        }
    if (wide)
        for (int i = 0; i <= 6; i++) {
            Pose g = path(TG, 300, 2, 1 + i / 7.f);
            toast(g.x + 2, g.y, g.th, R * 1.15f, .85f * smooth(20.8f + i * .12f, 21.2f + i * .12f, t));
        }

    // the dog: under the breakfast table, then trotting to the tall one
    float go = smooth(CLIMB + .2f, 12.6f, t);
    float dx = mix(60, TG + 60, go), hop = std::fabs(std::sin(go * 17)) * 5 * (go > 0 && go < 1);
    Pose seen = t < CLIMB ? a : b;
    if (t > 8.45f && t < CLIMB) seen = {a.x, 8, 0};
    float take = smooth(19.55f, 20.05f, t);
    float lower = smooth(19.3f, 19.75f, t) * (1 - smooth(20.15f, 20.7f, t));
    float happy = smooth(20.2f, 20.4f, t);
    float wag = max(smooth(19.0f, 19.3f, t), smooth(.3f, .6f, t) * (1 - smooth(1.5f, 1.7f, t)));
    float lick = down && t > 9 && t < CLIMB ? .5f + .5f * std::sin(t * 9) : 0;
    if (hop > 0) {  // lift the whole dog through each step
        float keep = CY;
        CY -= hop, MIRROR = dx, mirrored = true;  // it faces the way it goes
        dog(dx, dx - 45, 40, 0, 1, 0, 0);
        CY = keep, mirrored = false;
    } else
        dog(dx, seen.x, seen.y, lower, wag, max(lick, lower * (1 - take) * .9f), happy);
    // in its mouth once taken, butter still up
    float hx = mix(dx - 37, dx - 33, 1 - lower), hy = mix(34.f, 7.f, lower);
    Pose show = b;
    if (t > landed) show = {mix(b.x, hx, take), mix(b.y, hy, take), 2 * PI};
    toast(show.x, show.y + (t > landed && t < landed + .3f ? std::sin((t - landed) / .3f * PI) * 4 : 0), show.th, R);
    if (t > landed && t < landed + .7f)
        for (int i = 0; i < 9; i++) {  // a little shine as it lands right side up
            float ang = i * 2 * PI / 9, d = R * (1.2f + (t - landed) * 2.2f);
            limb(b.x + std::cos(ang) * d, b.y + 4 + std::sin(ang) * d * .7f, b.x + std::cos(ang) * (d + 6), b.y + 4 + std::sin(ang) * (d + 6) * .7f,
                 1, .3f, rgb(0xfff6b8), 0, 1 - (t - landed) / .7f);
        }

    // breakfast goes on: one more slice from each table, so that the comparison is never still
    if (t > 22.8f) {
        float high = t < 24 ? track({{22.8f, 0}, {24, 1}}, t) : 1 + clamp01((t - 24) / 2.7f);
        Pose g = path(TG, 300, 2, high);
        toast(g.x + 2, g.y, g.th, R * 1.3f);
        float low = t < 24.6f ? track({{23.4f, 0}, {24.6f, 1}}, t) : 1 + clamp01((t - 24.6f) / 1.2f);
        Pose f = path(0, 75, 1, low);
        if (low >= 2) splat(f.x, smooth(25.8f, 26, t), R * 1.2f);
        toast(f.x, f.y, f.th, R * 1.3f);
    }

    if (t >= 8.6f && t < CLIMB + .5f) height_mark(-4, 75, smooth(8.7f, 9.5f, t));
    if (wide) {
        float k = smooth(21.6f, 22.4f, t);
        height_mark(9 - 13, 75, k);
        height_mark(TG + 6, 300, k);
    }
    dial(a.th, smooth(2.9f, 3.4f, t) * (1 - smooth(9.0f, 9.4f, t)));
    dial(b.th, smooth(13.2f, 13.7f, t) * (1 - smooth(19.9f, 20.3f, t)));
}

int main(int, char **argv) {
    int number = std::atoi(argv[1]);
    T = number / 30.f;
    frame(T);
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .3f * (vx * vx + vy * vy);
            float g = (hash(x + number * 13.f, y) - .5f) * .015f;
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v + g) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
