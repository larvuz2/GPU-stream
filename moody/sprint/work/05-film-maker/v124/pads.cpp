// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V124, "They are the glue": our own flat print painter. Usage: pads FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// The fact the film holds: in two pads with their pages shuffled together, the pages run aslant from each spine to the
// doubled stack, so a pull along them also presses them together, and every contact adds friction. `section` draws
// that slant. Nothing is asked of a pull when the pages leave one at a time.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using std::max;
using std::min;

constexpr int W = 1080, H = 1920;
constexpr float PI = 3.14159265f;

struct V { float x, y; V operator+(V o) const { return {x + o.x, y + o.y}; } V operator-(V o) const { return {x - o.x, y - o.y}; }
    V operator*(float k) const { return {x * k, y * k}; } };
static float dot(V a, V b) { return a.x * b.x + a.y * b.y; }
static float len(V a) { return std::sqrt(dot(a, a)); }
static V unit(float a) { return {std::cos(a), std::sin(a)}; }
static float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static float mix(float a, float b, float t) { return a + (b - a) * t; }
static V mix(V a, V b, float t) { return a + (b - a) * t; }
static float hash(float x, float y = 0) { float s = std::sin(x * 127.1f + y * 311.7f) * 43758.5453f; return s - std::floor(s); }

struct C { float r, g, b; };
static C rgb(int h) { return {((h >> 16) & 255) / 255.f, ((h >> 8) & 255) / 255.f, (h & 255) / 255.f}; }
static C mix(C a, C b, float t) { return {mix(a.r, b.r, t), mix(a.g, b.g, t), mix(a.b, b.b, t)}; }
static std::vector<C> img(W * H);

static float T = 0, CX = 540, CY = 960, Z = 1;
static float FX = 0, FS = 1;  // a child turning round is squeezed by FS about the line x = FX
static V S(V p) { p.x = FX + (p.x - FX) * FS; return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }
static const C INK{.13f, .12f, .2f};



// Fills a polygon given in screen pixels.
template <class P> static void raw(const std::vector<V> &v, P paint, float a) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(0, int(lo.x - 2)), x1 = min(W - 1, int(hi.x + 2));
    int y0 = max(0, int(lo.y - 2)), y1 = min(H - 1, int(hi.y + 2));
    std::vector<float> cut;
    // scanline coverage, four samples high, so that wide shapes cost their area and not their corners
    std::vector<float> cover(x1 >= x0 ? x1 - x0 + 1 : 0);
    for (int y = y0; y <= y1; y++) {
        std::fill(cover.begin(), cover.end(), 0.f);
        for (int s = 0; s < 4; s++) {
            float sy = y + (s + .5f) / 4;
            cut.clear();
            for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++)
                if ((v[i].y <= sy) != (v[j].y <= sy)) cut.push_back(v[i].x + (sy - v[i].y) / (v[j].y - v[i].y) * (v[j].x - v[i].x));
            std::sort(cut.begin(), cut.end());
            for (size_t k = 0; k + 1 < cut.size(); k += 2) {
                int from = max(x0, int(std::floor(cut[k]))), to = min(x1, int(std::floor(cut[k + 1])));
                for (int x = from; x <= to; x++) cover[x - x0] += .25f * clamp01(min(cut[k + 1], x + 1.f) - max(cut[k], float(x)));
            }
        }
        for (int x = x0; x <= x1; x++) {
            float cov = cover[x - x0];
            if (cov <= 0) continue;
            C &o = img[y * W + x];
            o = mix(o, paint(V{x + .5f, y + .5f}), min(1.f, cov) * a);
        }
    }
}

// A printed shape: its color, then a carved ink edge `edge` pixels wide.
static void poly(const std::vector<V> &w, C c, float edge = 3, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    raw(v, [=](V) { return c; }, a);
    if (edge <= 0) return;
    float r = edge * min(1.6f, Z) / 2;
    for (size_t i = 0, j = v.size() - 1; i < v.size(); j = i++) {
        V d = v[i] - v[j];
        float l = len(d);
        if (l < .5f) continue;
        V n{-d.y / l * r, d.x / l * r}, e = d * (r / l);
        raw({v[j] + n - e, v[i] + n + e, v[i] - n + e, v[j] - n - e}, [](V) { return INK; }, .85f * a);
    }
}
static std::vector<V> ring(V c, float rx, float ry, float rot = 0, int n = 32) {
    std::vector<V> v;
    V u = unit(rot), w{-u.y, u.x};
    for (int i = 0; i < n; i++) { V q = unit(2 * PI * i / n); v.push_back(c + u * (q.x * rx) + w * (q.y * ry)); }
    return v;
}
static void oval(V c, float rx, float ry, C col, float edge = 0, float a = 1, float rot = 0) { poly(ring(c, rx, ry, rot), col, edge, a); }
static std::vector<V> capsule(V a, V b, float ra, float rb) {
    V d = b - a;
    float an = std::atan2(d.y, d.x);
    std::vector<V> v;
    for (int i = 0; i <= 6; i++) v.push_back(b + unit(an - PI / 2 + PI * i / 6) * rb);
    for (int i = 0; i <= 6; i++) v.push_back(a + unit(an + PI / 2 + PI * i / 6) * ra);
    return v;
}
static void line(V a, V b, float ra, float rb, C c, float edge = 0, float al = 1) { poly(capsule(a, b, ra, rb), c, edge, al); }
static void bend(V a, V m, V b, float r, C c) {
    V p = a;
    for (int i = 1; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        line(p, q, r * (1 - .07f * (i - 1)), r * (1 - .07f * i), c);
        p = q;
    }
}
static float ease(float t) { t = clamp01(t); return t * t * (3 - 2 * t); }
static float at(float a, float b) { return ease((T - a) / (b - a)); }

struct K { float t; V p; };
// The value at the present time of a track of keys, eased between them.
static V key(const std::vector<K> &k) {
    if (T <= k[0].t) return k[0].p;
    for (size_t i = 1; i < k.size(); i++)
        if (T < k[i].t) return mix(k[i - 1].p, k[i].p, ease((T - k[i - 1].t) / (k[i].t - k[i - 1].t)));
    return k.back().p;
}

static const C CREAM = rgb(0xf6ecd2), WHITE = rgb(0xffffff), PLUM = rgb(0x3a2348), PLUMD = rgb(0x241532), RED = rgb(0xd23c34),
               MUST = rgb(0xf0b53c), CYAN = rgb(0x28a9b8), SKIN = rgb(0xf0b592), SKIN2 = rgb(0x9a603e), WOOD = rgb(0x8a5434),
               GREEN = rgb(0x5a9a50), PINK = rgb(0xe98ca0), SAND = rgb(0xd9a866);

// The big top: striped canvas, two lamps, bunting that stirs, the sawdust ring, and the heads of a crowd that bob.
static void tent() {
    poly({{-200, -200}, {1280, -200}, {1280, 2700}, {-200, 2700}}, PLUM, 0);
    for (int i = -6; i <= 6; i++) poly({{540, -500}, {540 + i * 200.f - 50, 1600}, {540 + i * 200.f + 50, 1600}}, rgb(0x4b2b55), 0);
    for (float s : {-1.f, 1.f}) {
        float x = 540 + s * 460, sw = std::sin(T * .9f + s) * 90;
        poly({{x, 80}, {540 - s * 120 + sw - 250, 1600}, {540 - s * 120 + sw + 250, 1600}}, rgb(0xfff0c0), 0, .09f);
    }
    for (int row = 0; row < 2; row++) {
        float y = 190 + row * 1190.f * 0;
        if (row) break;
        bend({-40, y}, {540, y + 120}, {1120, y}, 5, CREAM);
        for (int i = 0; i < 13; i++) {
            float t = (i + .5f) / 13, x = -40 + 1160 * t, yy = y + 240 * t * (1 - t);
            float f = std::sin(T * 3 + i) * 8;
            poly({{x - 34, yy}, {x + 34, yy}, {x + f, yy + 72}}, i % 3 == 0 ? RED : i % 3 == 1 ? MUST : CYAN, 3);
        }
    }
    oval({540, 1680}, 760, 200, SAND, 5);
    for (int i = 0; i < 90; i++) oval({hash(float(i), 1) * 1080, 1560 + hash(float(i), 2) * 260}, 6, 3, rgb(0xb98446));
    for (int i = 0; i < 9; i++) {
        float x = i * 135.f + 10, y = 1850 + std::sin(T * 4 + i * 1.7f) * 10 + (i % 2) * 30;
        oval({x, y + 90}, 90, 90, PLUMD);
        oval({x, y}, 52, 56, PLUMD);
    }
}

// A fist round something at `p`, knuckles across the direction `u`.
static void fist(V p, V u, C skin) {
    V n{-u.y, u.x};
    line(p + n * 30, p - n * 30, 30, 30, skin, 3.5f);
    for (float k : {-20.f, 0.f, 20.f}) line(p + n * k - u * 24, p + n * k + u * 8, 2, 2, INK, 0, .7f);
    line(p + u * 20 + n * 22, p - u * 12 + n * 4, 12, 11, skin, 3);
}

// A strong one's head at `c`. `man` is bald with a handlebar mustache, the other wears a high red bun. `strain` squeezes
// the eyes and bares the teeth; `gape` drops the jaw; `look` moves the irises.
static void athlete_head(V c, bool man, float strain, float gape, float tilt, V look) {
    float r = 108;
    V u = unit(tilt), w{-u.y, u.x};
    auto P = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    C skin = man ? SKIN : SKIN2, hair = man ? rgb(0x2b2033) : rgb(0xc8462c);
    skin = mix(skin, RED, strain * .22f);
    if (!man) oval(P(0, -1.18f), r * .5f, r * .42f, hair, 4);
    for (float s : {-1.f, 1.f}) oval(P(s * .96f, .08f), r * .18f, r * .24f, skin, 3);
    if (!man) for (float s : {-1.f, 1.f}) oval(P(s * .98f, .4f), r * .09f, r * .09f, MUST, 3);
    oval(P(0, 0), r * .97f, r * 1.04f, skin, 4, 1, tilt);
    if (man) {
        oval(P(-.3f, -.72f), r * .24f, r * .1f, WHITE, 0, .45f, tilt - .3f);
        for (float s : {-1.f, 1.f}) line(P(s * .9f, -.3f), P(s * .93f, .05f), r * .1f, r * .06f, hair);
    } else {
        std::vector<V> cap;
        for (int i = 0; i <= 16; i++) { float a = PI + PI * i / 16; cap.push_back(P(std::cos(a) * 1.02f, std::sin(a) * 1.08f)); }
        cap.push_back(P(.55f, -.55f)), cap.push_back(P(.05f, -.62f)), cap.push_back(P(-.5f, -.3f));
        poly(cap, hair, 4);
    }
    for (float s : {-1.f, 1.f}) {
        V e = P(s * .36f, -.08f);
        if (strain > .5f) bend(e - u * (s * r * .17f) - w * (r * .1f), e + u * (s * r * .12f), e - u * (s * r * .17f) + w * (r * .12f), r * .055f, INK);
        else {
            oval(e, r * .17f, r * .2f, WHITE, 2.5f);
            oval(e + look * (r * .07f), r * .09f, r * .1f, INK);
            oval(e + look * (r * .07f) + V{-3, -4}, 4, 4, WHITE);
        }
        line(P(s * .58f, -.4f + .0f * strain), P(s * .16f, -.36f + .14f * strain - .12f * gape), r * .06f, r * .05f, man ? hair : rgb(0x8a2a1a));
        oval(P(s * .62f, .28f), r * .18f, r * .11f, RED, 0, .2f + .35f * strain);
    }
    bend(P(-.1f, .02f), P(.02f, .3f), P(.13f, .2f), r * .045f, rgb(0x7a3a2a));
    if (strain > .5f) {
        std::vector<V> m{P(-.42f, .5f), P(.42f, .5f), P(.34f, .76f), P(-.34f, .76f)};
        poly(m, WHITE, 4);
        line(P(-.38f, .63f), P(.38f, .63f), 2, 2, INK);
        for (float x : {-.2f, 0.f, .2f}) line(P(x, .52f), P(x, .74f), 2, 2, INK);
    } else if (gape > .3f) oval(P(0, .66f), r * .18f, r * .24f * gape, rgb(0x6a2028), 3.5f);
    else bend(P(-.24f, .58f), P(0, .74f), P(.24f, .58f), r * .055f, INK);
    if (man)
        for (float s : {-1.f, 1.f}) {
            line(P(s * .03f, .4f), P(s * .42f, .47f), r * .11f, r * .08f, hair);
            bend(P(s * .42f, .47f), P(s * .74f, .55f), P(s * .72f, .22f), r * .055f, hair);
        }
}

// One strong one: fists at `grip`, the body trailing away along `u` with the head on the `up` side. The legs kick as
// `kick` runs. `man` picks which of the two.
static void athlete(V grip, V u, bool man, float strain, float gape, float kick, V look) {
    V n{u.y, -u.x};
    if (n.y > 0) n = n * -1;
    auto P = [&](float along, float up) { return grip + u * along + n * up; };
    C skin = man ? SKIN : SKIN2, suit = man ? RED : CYAN, stripe = man ? CREAM : MUST;
    V chest = P(250, 0), hip = P(425, -6);
    // the far arm and leg first, a shade darker
    auto limb = [&](V a, V b, V c, float r0, float r1, C col) { line(a, b, r0, r1, col, 3.5f), line(b, c, r1, r1 * .68f, col, 3.5f); };
    float k = std::sin(kick), k2 = std::sin(kick + 2.2f);
    V knee2 = P(535, -40 + k2 * 40), foot2 = P(650, -20 + k2 * 80);
    limb(hip, knee2, foot2, 50, 36, mix(skin, INK, .22f));
    oval(foot2 + u * 14, 46, 26, INK, 3, 1, std::atan2(u.y, u.x) + 1.2f);
    limb(P(250, -10), P(140, -25), P(8, 25), 46, 34, mix(skin, INK, .2f));
    V knee = P(545, 30 + k * 45), foot = P(665, 10 + k * 90);
    limb(hip, knee, foot, 54, 38, skin);
    oval(foot + u * 14, 48, 28, rgb(0x3a2630), 3, 1, std::atan2(u.y, u.x) + 1.2f);
    poly(capsule(chest, hip, 98, 60), suit, 4);
    for (int i = 1; i < 4; i++) {
        float a = 250 + i * 45.f, h = 98 - i * 9.f;
        line(P(a, h - 8), P(a, -h + 8), 9, 9, stripe);
    }
    line(P(400, 56), P(404, -66), 17, 17, INK);
    oval(P(403, -4), 22, 22, MUST, 3);
    line(P(250, 30), P(215, 130), 40, 36, skin, 3.5f);
    athlete_head(P(215, 150), man, strain, gape, u.x > 0 ? .18f : -.18f, look);
    // near arm over everything, with its swelling muscle
    V sh = P(245, -55), el = P(130, -92 - strain * 8);
    limb(sh, el, P(10, -22), 52, 36, skin);
    oval(mix(sh, el, .5f) - n * 10, 62 + strain * 12, 40 + strain * 8, skin, 3.5f, 1, std::atan2((el - sh).y, (el - sh).x));
    oval(sh, 46, 46, skin, 3.5f);
    fist(P(0, -20), u, skin);
    fist(P(4, 30), u, skin);
    if (strain > .5f)
        for (int i = 0; i < 3; i++) {
            float a = std::fmod(T * 1.6f + i / 3.f + man * .17f, 1.f);
            V d = P(215, 150) + n * (110 + a * 90) + u * ((i - 1) * 80.f);
            oval(d + V{0, a * a * 60}, 10, 15, rgb(0x9fe0f0), 3, 1 - a);
        }
}

// The two pads locked together, centered at `c`, along `ang`, lying flat and broad: many thin ruled pages shuffled
// through the middle and one notepad's cover and spiral at each end, cyan and mustard. `half` is the distance from
// center to each spine and `thick` how tall the shuffled stack's edge stands, which shrinks as the two pull.
static void pads(V c, float ang, float half, float thick) {
    V u = unit(ang), n{-u.y, u.x};
    float b = 112 + thick * .16f, e = 14 + thick * .42f, over = half * .46f;
    auto P = [&](float x, float y) { return c + u * x + n * y; };
    // the edge of the stack, doubled in the middle
    poly({P(-half, b), P(half, b), P(half, b + e * .5f), P(over, b + e), P(-over, b + e), P(-half, b + e * .5f)}, CREAM, 3.5f);
    for (int i = 1; i < 9; i++) {
        float k = i / 9.f;
        bend(P(-half, b + e * .5f * k), P(0, b + e * 1.5f * k), P(half, b + e * .5f * k), 1.6f, mix(CREAM, INK, i % 2 ? .65f : .4f));
    }
    poly({P(-half, -b), P(half, -b), P(half, b), P(-half, b)}, WHITE, 3.5f);
    for (float x = -half + 82; x < half - 74; x += 27) line(P(x, -b + 12), P(x, b - 12), 1.3f, 1.3f, rgb(0x8fb4d8));
    line(P(-half + 68, -b * .66f), P(half - 68, -b * .66f), 2, 2, rgb(0xe0807a));
    for (int i = 0; i < 3; i++) {  // somebody's notes, so that it reads as paper
        V from = P(over - 10 - i * 8, -b * .3f + i * b * .36f);
        for (int k = 0; k < 6; k++) bend(from - u * (k * 17.f), from - u * (k * 17.f + 8) - n * (k % 2 ? 11.f : -9.f), from - u * (k * 17.f + 15), 2.4f, rgb(0x34406a));
    }
    line(P(-over, -b), P(-over, b), 2.5f, 2.5f, mix(WHITE, INK, .5f));  // where the top page ends
    for (float s : {-1.f, 1.f}) {
        C cover = s < 0 ? CYAN : MUST;
        float sp = s * half, in = s * (half - 62);
        poly({P(in, -b), P(sp, -b), P(sp, b + e * .5f), P(in, b + e * .5f)}, cover, 4);
        poly({P(s * (half - 46), -b * .34f), P(s * (half - 16), -b * .34f), P(s * (half - 16), b * .34f), P(s * (half - 46), b * .34f)}, CREAM, 3);
        for (int i = 0; i < 7; i++) {
            float y = -b + 16 + i * (2 * b - 32) / 6;
            bend(P(s * (half - 14), y), P(s * (half + 34), y - 16), P(s * (half + 4), y + 12), 5, INK);
        }
    }
}

// A point of the table the pads lie on, seen from a little above: `x` across, `z` toward the viewer, `h` up.
static V table_at(V c, float k, float x, float z, float h) { return c + V{x, z * .62f - h * .85f} * k; }

constexpr float SPINE = 260, LEAF = 350, DEEP = 185;
constexpr int LEAVES = 10;

// One ruled leaf of the pad on side `s`, hinged at its spine `h` high, swung `a` radians from lying toward the other
// pad. Returns its front free corner, where a hand takes it.
static V leaf(V c, float k, float s, float a, float h) {
    float hx = s * SPINE, tx = hx - s * LEAF * std::cos(a), th = h + LEAF * std::sin(a);
    auto Q = [&](float t, float z) { return table_at(c, k, mix(hx, tx, t), z, mix(h, th, t)); };
    poly({Q(0, -DEEP), Q(1, -DEEP), Q(1, DEEP), Q(0, DEEP)}, mix(WHITE, CREAM, clamp01(a)), 3.5f);
    for (int i = 2; i < 10; i++) line(Q(i / 10.5f, -DEEP + 24), Q(i / 10.5f, DEEP - 24), 1.5f, 1.5f, s < 0 ? rgb(0x78b6d6) : rgb(0xe6ae5c));
    line(Q(.06f, -DEEP * .66f), Q(.94f, -DEEP * .66f), 1.8f, 1.8f, rgb(0xe0807a));
    return Q(1, DEEP);
}

// A hand `m` large pinching at `tip`, on an arm in the child's green sleeve from `from`.
static void pinch(V from, V tip, float m) {
    V d = tip - from;
    V u = d * (1 / max(1.f, len(d))), n{-u.y, u.x};
    V wrist = tip - u * (112 * m), elbow = mix(from, wrist, .5f) + V{wrist.x < from.x ? -46.f : 46.f, 58};
    auto H = [&](V base, float along, float across) { return base + u * (along * m) + n * (across * m); };
    float turn = std::atan2(u.y, u.x);
    line(from, elbow, 40 * m, 32 * m, GREEN, 3.5f), line(elbow, wrist, 32 * m, 25 * m, GREEN, 3.5f);
    line(H(wrist, -8, 0), H(wrist, 14, 0), 28 * m, 28 * m, CREAM, 3.5f);
    // thumb and forefinger close on the corner from either side; the other three curl beside them
    line(H(wrist, 40, -20), H(tip, -34, -34), 17 * m, 14 * m, SKIN, 3.5f);
    line(H(tip, -34, -34), H(tip, 4, -7), 14 * m, 11 * m, SKIN, 3.5f);
    line(H(wrist, 58, 14), H(tip, -24, 30), 15 * m, 13 * m, SKIN, 3.5f);
    line(H(tip, -24, 30), H(tip, 5, 8), 13 * m, 11 * m, SKIN, 3.5f);
    oval(H(wrist, 40, 3), 38 * m, 33 * m, SKIN, 3.5f, 1, turn);
    for (int i = 0; i < 3; i++) oval(H(wrist, 68.f - i * 13, 22.f + i * 7), 17 * m, 11 * m, SKIN, 3, 1, turn - .25f);
}

// The two ordinary pads lying end to end on `c`, `k` large. Leaves go over in turn, left, right, left, right: `laid`
// counts how many lie shuffled in the middle, and its fraction is the one in the air, held by its corner by a hand on
// an arm from `from`. `out` turns that around for the child, who lifts the top leaf back off. `apart` slides the two
// pads away from each other once nothing is laid.
static void weave(V c, float k, float laid, bool out, V from, float apart = 0) {
    int whole = int(laid);
    float part = laid - whole;
    auto side = [](int i) { return i % 2 ? 1.f : -1.f; };
    auto shift = [&](float s) { return c + V{s * apart * k, 0}; };
    for (float s : {-1.f, 1.f}) {  // the backing boards, one pad's color and the other's
        V o = shift(s);
        float x0 = s * (SPINE + 46), x1 = s * 6;
        poly({table_at(o, k, x0, -DEEP - 16, 0), table_at(o, k, x1, -DEEP - 16, 0), table_at(o, k, x1, DEEP + 16, 0), table_at(o, k, x0, DEEP + 16, 0)},
             s < 0 ? CYAN : MUST, 4.5f);
        poly({table_at(o, k, x0, DEEP + 16, 0), table_at(o, k, x1, DEEP + 16, 0), table_at(o, k, x1, DEEP + 16, -18), table_at(o, k, x0, DEEP + 16, -18)},
             mix(s < 0 ? CYAN : MUST, INK, .3f), 3);
    }
    const float up = PI * .53f;  // how a waiting leaf stands
    // waiting leaves, the next to go innermost; in the child's direction the lifted ones wait the same way
    for (float s : {-1.f, 1.f})
        for (int i = LEAVES - 1; i >= 0; i--) {
            bool waiting = i > whole - (part > 0 ? 0 : 1) || (part == 0 && i == whole);
            if (side(i) != s || !waiting || (part > 0 && i == whole)) continue;
            int rank = (i - whole) / 2;
            leaf(shift(s), k, s, up + .07f * rank, 8 + i * .5f);
        }
    for (int i = 0; i < whole; i++) leaf(shift(side(i)), k, side(i), 0, 10 + i * 7.f);
    for (float s : {-1.f, 1.f}) {
        V o = shift(s);
        for (int i = 0; i < 8; i++) {
            float z = -DEEP + 22 + i * (2 * DEEP - 44) / 7;
            bend(table_at(o, k, s * (SPINE - 12), z, 18), table_at(o, k, s * (SPINE + 12), z - 14, 78), table_at(o, k, s * (SPINE + 36), z, 8), 6 * k, INK);
        }
    }
    if (from.x == 0 && from.y == 0) return;
    // the leaf in the air and the hand: down or up with the corner, then across to the next one
    int i = min(whole, LEAVES - 1);
    float go = out ? 1 - part : part;  // how far this leaf's own movement has run
    float fall = smooth(0, .74f, go);
    float a = up * (out ? fall : 1 - fall);
    float s = side(i), h = 10 + i * 7.f;
    bool moving = part > 0;
    V corner = moving ? leaf(shift(s), k, s, a, h) : table_at(shift(s), k, s * SPINE - s * LEAF * std::cos(up), DEEP, h + LEAF * std::sin(up));
    int next = out ? i - 1 : i + 1;
    if (moving && go > .74f && next >= 0 && next < LEAVES) {
        float ns = side(next), na = out ? 0 : up, nh = 10 + next * 7.f;
        V to = table_at(shift(ns), k, ns * SPINE - ns * LEAF * std::cos(na), DEEP, nh + LEAF * std::sin(na));
        corner = mix(corner, to, smooth(.74f, 1, go)) + V{0, -70 * std::sin(PI * clamp01((go - .74f) / .26f))};
    }
    pinch(from, corner, out ? 1.05f : 1.6f);
}

// The table where the pages are laid into each other, large.
static void shuffle() {
    poly({{-200, -200}, {1280, -200}, {1280, 2200}, {-200, 2200}}, WOOD, 0);
    for (int i = 0; i < 14; i++) line({-60, i * 148.f + 20}, {1140, i * 148.f + 44}, 4, 4, rgb(0x6e3f26));
    for (int i = 0; i < 60; i++) line({hash(float(i), 3) * 1080, hash(float(i), 4) * 1900}, {hash(float(i), 3) * 1080 + 70, hash(float(i), 4) * 1900 + 2}, 2, 2, rgb(0xa06a44));
    oval({540, 1180}, 620, 420, rgb(0xfff0c0), 0, .12f);
    float laid = min(float(LEAVES), 1 + max(0.f, T - 5.05f) / .25f);
    weave({540, 1110}, 1.34f, laid, false, laid < LEAVES ? V{760, 1960} : V{0, 0});
}

// An arrow from `a` to `b`, for the press of the pages.
static void arrow(V a, V b, float r, C c, float al = 1) {
    V d = b - a;
    if (len(d) < 1) return;
    V u = d * (1 / len(d)), n{-u.y, u.x};
    poly({a + n * r, b - u * (r * 2.6f) + n * r, b - u * (r * 2.6f) + n * (r * 2.4f), b, b - u * (r * 2.6f) - n * (r * 2.4f),
          b - u * (r * 2.6f) - n * r, a - n * r}, c, 4, al);
}

// The pads seen from the side and large: many thin sheets of paper, each pad's cover and spiral at its end. Sheets
// leave each spine close packed and fan out to the doubled stack, so each runs aslant; `pull` draws the spines apart
// and presses the stack, and the contacts light one after another.
static void section() {
    poly({{-200, -200}, {1280, -200}, {1280, 2200}, {-200, 2200}}, rgb(0x2b3563), 0);
    for (int i = 0; i < 40; i++) oval({hash(float(i), 7) * 1080, std::fmod(hash(float(i), 8) * 1900 - T * 20 + 3800, 1900.f)}, 7, 7, rgb(0x4a5690));
    float pull = at(7.9f, 9.6f);
    float tug = pull * (1 + .1f * std::sin(T * 9) * at(9.6f, 10.0f));
    float cy = 900, spine = 300 + tug * 40, gap = 30 - 10 * tug;
    for (int i = 0; i < 22; i++) {
        bool left = i % 2 == 0;
        float s = left ? -1 : 1, x0 = 540 + s * spine, k = (i / 2 - 5.f);
        float y0 = cy + k * (15 - 3 * tug), y1 = cy + (i - 10.5f) * gap;
        V a{x0, y0}, b{540 + s * 170, y1}, e{540 - s * (190 + 6 * hash(float(i), 9)), y1};
        C paper = left ? WHITE : rgb(0xfff1cc);
        line(a, b, 7, 7, paper, 2), line(b, e, 7, 7, paper, 2);
    }
    for (float s : {-1.f, 1.f}) {
        float x = 540 + s * spine;
        C cover = s < 0 ? CYAN : MUST;
        line({x, cy - 118}, {x, cy + 118}, 24, 24, cover, 5);
        for (int i = 0; i < 6; i++) {
            float y = cy - 95 + i * 38.f;
            bend({x - s * 8, y}, {x + s * 58, y - 24}, {x + s * 14, y + 16}, 6, INK);
        }
        arrow({x + s * 62, cy}, {x + s * (112 + 55 * tug), cy}, 22, CREAM, pull);
    }
    if (pull > 0)
        for (float x : {420.f, 540.f, 660.f}) {
            float reach = 55 + 70 * tug, edge = 11 * gap + 16;
            arrow({x, cy - edge - reach}, {x, cy - edge}, 20, RED, pull);
            arrow({x, cy + edge + reach}, {x, cy + edge}, 20, RED, pull);
        }
    for (int i = 0; i < 21; i++) {
        float lit = at(10.0f + i * .09f, 10.2f + i * .09f);
        if (lit <= 0) continue;
        float y = cy + (i - 10) * gap;
        std::vector<V> v;
        for (int k = 0; k <= 24; k++) v.push_back({390 + k * 12.5f, y + (k % 2 ? -4.f : 4.f) * lit});
        for (int k = 0; k < 24; k++) line(v[k], v[k + 1], 3, 3, RED, 0, lit);
    }
    // the two who pull, shoulders and all, peering up at it
    for (float s : {-1.f, 1.f}) {
        V head{540 + s * (285 + 7 * std::sin(T * 9) * pull), 1395};
        C skin = s < 0 ? SKIN : SKIN2;
        line(head + V{0, 60}, head + V{0, 130}, 42, 42, skin, 3.5f);
        line(head + V{-s * 60, 215}, head + V{s * 70, 215}, 92, 92, s < 0 ? RED : CYAN, 4);
        line(head + V{-s * 100, 190}, V{540 + s * spine, cy + 150}, 36, 24, skin, 3.5f);
        fist({540 + s * spine, cy + 140}, V{0, -1}, skin);
        athlete_head(head, s < 0, pull, 0, s * .12f, V{-s, -1});
    }
}

// The child, feet at `p`: round glasses, a mustard cap, and pajama green. `reach` lifts both hands to `hands`.
static void child(V p, V hands, V look, float open, bool arms = true) {
    float bob = std::sin(T * 2.6f) * 4;
    for (float s : {-1.f, 1.f}) {
        line(p + V{s * 34, -150}, p + V{s * 44, -20}, 30, 22, rgb(0x39446e), 3.5f);
        oval(p + V{s * 56, -8}, 40, 20, RED, 3.5f);
    }
    V neck = p + V{0, -330 + bob};
    poly({neck + V{-38, 0}, neck + V{-74, 40}, neck + V{-62, 200}, neck + V{62, 200}, neck + V{74, 40}, neck + V{38, 0}}, GREEN, 4);
    V h = neck + V{0, -92};
    for (float s : {-1.f, 1.f}) oval(h + V{s * 98, 14}, 18, 24, SKIN, 3);
    oval(h, 100, 102, SKIN, 4);
    std::vector<V> cap;
    for (int i = 0; i <= 16; i++) { float a = PI + PI * i / 16; cap.push_back(h + V{std::cos(a) * 106, std::sin(a) * 112 - 14}); }
    poly(cap, MUST, 4);
    line(h + V{-106, -16}, h + V{106, -16}, 12, 12, RED, 3);
    for (float s : {-1.f, 1.f}) {
        V e = h + V{s * 40, 16};
        oval(e, 30, 30, WHITE, 4);
        oval(e + look * 9, 11, 12, INK);
        bend(e + V{-20, -42}, e + V{0, -50}, e + V{20, -42}, 5, rgb(0x6a3a1a));
    }
    line(h + V{-10, 14}, h + V{10, 14}, 3, 3, INK);
    if (open > .3f) oval(h + V{0, 68}, 16, 18 * open, rgb(0x6a2028), 3);
    else bend(h + V{-26, 60}, h + V{0, 80}, h + V{26, 60}, 6, INK);
    if (!arms) return;
    for (float s : {-1.f, 1.f}) {
        V sh = neck + V{s * 56, 40}, hand = hands + V{s * 190, 0}, el = mix(sh, hand, .5f) + V{s * 50, 50};
        line(sh, el, 28, 22, GREEN, 3.5f), line(el, hand, 22, 16, GREEN, 3.5f);
        oval(hand, 28, 26, SKIN, 3);
        line(hand + V{-s * 8, -10}, hand + V{-s * 30, -24}, 10, 9, SKIN, 3);
    }
}

// The thing they grab at last: a pink-iced ring cake with sprinkles.
static void doughnut(V p, float s) {
    oval(p, 100 * s, 84 * s, rgb(0xd99a50), 4);
    oval(p + V{0, -10 * s}, 88 * s, 66 * s, PINK, 3);
    for (int i = 0; i < 18; i++) {
        float a = i * 2.4f;
        V q = p + V{std::cos(a) * 60 * s, std::sin(a) * 42 * s - 10 * s};
        line(q, q + unit(a * 3) * (14 * s), 5 * s, 5 * s, i % 3 == 0 ? CYAN : i % 3 == 1 ? MUST : WHITE);
    }
    oval(p + V{0, -8 * s}, 28 * s, 20 * s, rgb(0x9a5a2a), 3);
}

// One strong one sat winded on the sawdust at `x`, legs stretched outward and a fist on each knee; `gape` drops the jaw.
static void winded(float x, bool man, float gape, float drop) {
    float s = x < 540 ? -1 : 1, y = mix(1150, 1400, drop), puff = std::sin(T * 6 + s) * 8 * (1 - gape);
    C skin = man ? SKIN : SKIN2, suit = man ? RED : CYAN;
    V neck{x, y - 130 + puff}, hip{x, y + 120};
    for (float d : {-1.f, 1.f}) {
        V foot = hip + V{d * 100, 170};
        line(hip + V{d * 40, 0}, foot, 48, 30, skin, 3.5f);
        oval(foot + V{d * 16, 14}, 48, 28, rgb(0x3a2630), 3);
    }
    poly(capsule(neck + V{0, 60}, hip, 102, 70), suit, 4);
    for (int i = 0; i < 3; i++) line(neck + V{-84.f + i * 8, 90.f + i * 44}, neck + V{84.f - i * 8, 90.f + i * 44}, 9, 9, man ? CREAM : MUST);
    for (float d : {-1.f, 1.f}) {
        V sh = neck + V{d * 92, 50}, el = sh + V{d * 50, 120}, hand = hip + V{d * 82, 72};  // a fist on each knee
        line(sh, el, 46, 34, skin, 3.5f), line(el, hand, 34, 24, skin, 3.5f);
        fist(hand, V{-d, 0}, skin);
    }
    line(neck + V{0, 30}, neck + V{0, -40}, 42, 40, skin, 3.5f);
    athlete_head(neck + V{-s * 6, -100}, man, 0, gape, -s * .12f, V{-s, .9f});
}

// Both strong ones tugging at `c`, their line at `ang`, stretched by `hard`.
static void tug(V c, float ang, float half, float hard, bool with_pads, float stunned = 0) {
    V u = unit(ang);
    float heave = std::sin(T * (8 + 9 * hard)) * (8 + 14 * hard) * (1 - stunned);
    V shake = u * heave;
    c = c + shake;
    float strain = 1 - stunned, kick = T * 7 * (1 - stunned * .8f);
    athlete(c - u * (half + 14), u * -1, true, strain, stunned * .8f, kick, V{0, 0});
    athlete(c + u * (half + 14), u, false, strain, stunned * .8f, kick + 1.4f, V{0, 0});
    if (with_pads) pads(c, ang, half, 170 - 75 * hard);
    else doughnut(c, 1.5f);
    for (float s : {-1.f, 1.f}) {  // their fists again, closed over what they hold
        V out = u * s, up{out.y, -out.x}, grip = c + out * (half + 14);
        if (up.y > 0) up = up * -1;
        fist(grip - up * 20, out, s < 0 ? SKIN : SKIN2);
        fist(grip + out * 4 + up * 30, out, s < 0 ? SKIN : SKIN2);
    }
}

static void frame() {
    if (T >= 4.9f && T < 7.55f) {
        CX = 540, Z = key({{4.9f, {1.0f, 0}}, {7.55f, {1.05f, 0}}}).x;
        CY = 1040;
        shuffle();
        return;
    }
    if (T >= 7.55f && T < 12.3f) {
        CX = 540, CY = 960, Z = key({{7.55f, {1.0f, 0}}, {12.3f, {1.07f, 0}}}).x;
        section();
        return;
    }
    V cam{540, 960};
    float zoom = 1;
    if (T < 4.9f) cam = key({{0, {500, 1060}}, {2.6f, {540, 1080}}, {3.4f, {540, 1080}}, {4.9f, {500, 1090}}}), zoom = key({{0, {1.1f, 0}}, {3.2f, {1.0f, 0}}, {4.9f, {1.3f, 0}}}).x;
    else if (T < 16.8f) zoom = key({{12.3f, {1.0f, 0}}, {13.2f, {1.0f, 0}}, {14.8f, {1.13f, 0}}, {15.6f, {1.06f, 0}}, {16.8f, {1.12f, 0}}}).x, cam = key({{12.3f, {540, 1080}}, {13.2f, {540, 1080}}, {14.8f, {520, 990}}, {15.6f, {500, 1080}}});
    if (T >= 16.8f && T < 22.0f) cam = {540, 960}, zoom = 1;
    CX = cam.x, CY = cam.y, Z = zoom;
    tent();
    if (T < 16.8f) {
        float hard = at(12.6f, 14.6f);
        float ang = .92f + std::sin(T * 1.5f) * .13f;
        tug({500, 1090}, ang, 150 + hard * 55, hard, true, at(15.7f, 15.9f));
        if (T > 15.3f) {  // the press comes from their own pull: arrows out along the two of them, and in on the pages
            float a = at(15.3f, 15.7f);
            V u = unit(ang), n{-u.y, u.x};
            for (float s : {-1.f, 1.f}) arrow(V{500, 1090} + n * (s * (400 - 60 * a)), V{500, 1090} + n * (s * 185), 28, WHITE, a);
        }
        return;
    }
    if (T < 22.0f) {
        // they sit winded behind, and the child takes the leaves back off, one by one, on a stool
        float drop = at(16.8f, 17.3f);
        float zoom = key({{16.8f, {1.02f, 0}}, {22.0f, {1.09f, 0}}}).x;
        CY = 1000, Z = zoom;
        for (float x : {160.f, 920.f}) winded(x, x < 540, at(19.0f, 20.0f), drop * -.3f);
        float taken = max(0.f, T - 18.05f) / .31f;
        float laid = max(0.f, LEAVES - taken), apart = at(21.2f, 21.9f) * 70;
        V top{540, 1270}, neck{540, 857};
        // the stool
        for (float s : {-1.f, 1.f}) line(top + V{s * 190, 40}, top + V{s * 250, 390}, 30, 24, mix(WOOD, INK, .2f), 4);
        line(top + V{-222, 250}, top + V{222, 250}, 16, 16, WOOD, 3.5f);
        CY = 960 + (CY - 960), Z = zoom * 1.3f;
        V was{CX, CY};
        CX = 540, CY = 1000;
        child({540, 1000 + (857 - 1000) / 1.3f + 330}, V{}, V{laid > 0 && int(laid) % 2 ? .9f : -.9f, .9f}, 0, false);
        CX = was.x, CY = was.y, Z = zoom;
        oval(top + V{0, 30}, 400, 150, mix(WOOD, INK, .25f), 4);
        oval(top + V{0, 0}, 400, 150, WOOD, 4);
        V rest = top + V{-372, 26};
        line(neck + V{-66, 60}, neck + V{-250, 190}, 36, 30, GREEN, 3.5f), line(neck + V{-250, 190}, rest, 30, 23, GREEN, 3.5f);
        oval(rest, 36, 32, SKIN, 3.5f);
        V down{0, -360 * (1 - at(16.8f, 17.6f))};  // the pads fall from the two onto the stool
        weave(top + down + V{0, -8}, .8f, laid, true, T < 17.6f ? V{0, 0} : neck + V{74, 62}, apart);
        if (T < 17.6f) line(neck + V{66, 60}, neck + V{230, 260}, 36, 26, GREEN, 3.5f), oval(neck + V{230, 260}, 34, 30, SKIN, 3.5f);
        return;
    }
    // once more: something else to pull at
    float go = at(22.0f, 22.8f);
    float ang = .92f + std::sin(T * 1.5f) * .13f;
    child({185, 1770}, V{185, 1570}, V{.9f, -.5f}, go);
    if (go < 1) {
        V c{500, 1090}, u = unit(ang);
        for (float s : {-1.f, 1.f}) athlete(c + u * (s * (138 + (1 - go) * 800)), u * s, s < 0, go, 0, T * 7, V{-s, 0});
        doughnut(mix(V{500, -150}, c, go * go), 1.5f);
    } else tug({500, 1090}, ang, 124, .5f + .5f * std::sin(T * 2), false);
}

int main(int, char **argv) {
    T = std::atoi(argv[1]) / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int i = 0; i < W * H; i++) {
        float x = float(i % W), y = float(i / W);
        C c = img[i];
        float light = 1.08f - .16f * smooth(100, 1700, len(V{x, y} - V{300, 700}));
        float g = (hash(std::floor(x / 3), std::floor(y / 3)) - .5f) * .045f;
        out[3 * i] = (unsigned char)(clamp01(c.r * light + g) * 255);
        out[3 * i + 1] = (unsigned char)(clamp01(c.g * light + g) * 255);
        out[3 * i + 2] = (unsigned char)(clamp01(c.b * light + g) * 255);
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
