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

// The two pads locked together, centered at `c`, along `ang`: two spiral notepads, one under a cyan cover and one under
// a mustard cover, seen a little from above so that each shows its cover, its label, and the edges of its pages, which
// run shuffled through the middle. `half` is the distance from center to each spine, `thick` the shuffled stack's half
// height, and `done` how far the pages have been turned out, 0 to 1.
static void pads(V c, float ang, float half, float thick, float done) {
    V u = unit(ang), n{-u.y, u.x};
    float apart = done * done * 170;
    auto P = [&](float x, float y) { return c + u * x + n * y; };
    V deep = n * -105 + u * 30;  // from the page edges back across the cover
    float over = half * .5f * (1 - done) - done * 40;  // how far each block reaches past the center
    float h0 = thick * .5f, h1 = thick * .8f;
    for (int s : {-1, 1}) {
        float sp = s * (half + apart), mid = s * (half * .5f + apart), end = -s * over + s * apart;
        C cover = s < 0 ? CYAN : MUST;
        poly({P(sp, -h0), P(mid, -h1), P(mid, h1), P(sp, h0)}, CREAM, 3);
        poly({P(mid, -h1), P(end, -h1), P(end, h1), P(mid, h1)}, CREAM, 3);
        line(P(sp, h0), P(mid, h1), 13, 13, cover, 3.5f), line(P(mid, h1), P(end, h1), 13, 13, cover, 3.5f);
    }
    // the shuffled middle, a page of one pad and then of the other, each tinted like its own cover
    if (over > 0)
        for (int i = 0; i < 11; i++) {
            float y = (i - 5) * h1 * .17f;
            line(P(-over, y), P(over, y), h1 * .06f, h1 * .06f, mix(CREAM, i % 2 ? CYAN : MUST, .7f), 2);
        }
    for (int s : {-1, 1}) {
        float sp = s * (half + apart), mid = s * (half * .5f + apart), end = -s * over * .25f + s * apart;
        C cover = s < 0 ? CYAN : MUST;
        for (int i = -2; i <= 2; i++) line(P(sp, i * h0 * .38f), P(mid, i * h1 * .38f), 2.5f, 2.5f, mix(CREAM, INK, .45f));
        poly({P(sp, -h0), P(mid, -h1), P(end, -h1), P(end, -h1) + deep, P(mid, -h1) + deep, P(sp, -h0) + deep}, cover, 4.5f);
        V lab = P((mid + end) * .5f, -h1) + deep * .5f, a = u * (std::fabs(mid - end) * .36f), d = deep * .28f;
        poly({lab - a - d, lab + a - d, lab + a + d, lab - a + d}, CREAM, 3);
        for (float k : {-.4f, .4f}) line(lab - a * .7f + d * k, lab + a * .7f + d * k, 2.5f, 2.5f, INK, 0, .6f);
        line(P(sp, -h0), P(sp, h0), 9, 9, cover, 3.5f);
        for (int i = 0; i < 6; i++) {
            V q = P(sp, -h0) + deep * (i / 5.5f + .05f);
            bend(q + u * (s * -26), q + u * (s * 16) - n * 30, q + u * (s * 18) + n * 6, 5.5f, INK);
        }
    }
}

// An arrow from `a` to `b`, for the press of the pages.
static void arrow(V a, V b, float r, C c, float al = 1) {
    V d = b - a;
    if (len(d) < 1) return;
    V u = d * (1 / len(d)), n{-u.y, u.x};
    poly({a + n * r, b - u * (r * 2.6f) + n * r, b - u * (r * 2.6f) + n * (r * 2.4f), b, b - u * (r * 2.6f) - n * (r * 2.4f),
          b - u * (r * 2.6f) - n * r, a - n * r}, c, 4, al);
}

// The pads seen from the side and large. Sheets leave each spine close packed and fan out to the doubled stack, so each
// runs aslant; `pull` draws the spines apart and presses the stack, and the contacts light one after another.
static void section() {
    poly({{-200, -200}, {1280, -200}, {1280, 2200}, {-200, 2200}}, rgb(0x2b3563), 0);
    for (int i = 0; i < 40; i++) oval({hash(float(i), 7) * 1080, std::fmod(hash(float(i), 8) * 1900 - T * 20 + 3800, 1900.f)}, 7, 7, rgb(0x4a5690));
    float in = at(4.9f, 6.4f), pull = at(7.9f, 9.6f);
    float tug = pull * (1 + .1f * std::sin(T * 9) * at(9.6f, 10.0f));
    float cy = 940, spine = 265 + tug * 40 + (1 - in) * 330, gap = 82 - 30 * tug;
    for (int i = 0; i < 12; i++) {
        bool left = i % 2 == 0;
        float s = left ? -1 : 1, x0 = 540 + s * spine, k = (i / 2 - 2.5f);
        float y0 = cy + k * (30 - 6 * tug), y1 = cy + (i - 5.5f) * gap;
        float far = 540 - s * (185 - (1 - in) * 60) + s * (1 - in) * 330;
        V a{x0, y0}, b{540 + s * 140 + s * (1 - in) * 330, y1}, e{far, y1};
        C paper = left ? rgb(0xbfeaf0) : rgb(0xffe6a6);
        line(a, b, 19, 19, paper, 3), line(b, e, 19, 19, paper, 3);
    }
    for (float s : {-1.f, 1.f}) {
        float x = 540 + s * spine;
        line({x, cy - 150}, {x, cy + 150}, 50, 50, s < 0 ? CYAN : MUST, 5);
        arrow({x + s * 55, cy}, {x + s * (100 + 55 * tug), cy}, 24, CREAM, pull);
    }
    if (pull > 0)
        for (float x : {420.f, 540.f, 660.f}) {
            float reach = 40 + 60 * tug, edge = 6 * gap + 10;
            arrow({x, cy - edge - reach}, {x, cy - edge}, 20, RED, pull);
            arrow({x, cy + edge + reach}, {x, cy + edge}, 20, RED, pull);
        }
    for (int i = 0; i < 11; i++) {
        float lit = at(10.0f + i * .17f, 10.25f + i * .17f);
        if (lit <= 0) continue;
        float y = cy + (i - 5) * gap;
        std::vector<V> v;
        for (int k = 0; k <= 16; k++) v.push_back({405 + k * 17.f, y + (k % 2 ? -9.f : 9.f) * lit});
        for (int k = 0; k < 16; k++) line(v[k], v[k + 1], 5, 5, WHITE, 0, lit);
    }
    // the two who pull, peering up at it from below
    float strain = pull;
    for (float s : {-1.f, 1.f}) athlete_head({540 + s * (250 + 8 * std::sin(T * 9) * strain), 1520}, s < 0, strain, 0, s * .12f, V{-s, -1});
}

// The child, feet at `p`: round glasses, a mustard cap, and pajama green. `reach` lifts both hands to `hands`.
static void child(V p, V hands, V look, float open) {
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
    if (with_pads) pads(c, ang, half, 170 - 75 * hard, 0);
    else doughnut(c, 1.5f);
    for (float s : {-1.f, 1.f}) {  // their fists again, closed over what they hold
        V out = u * s, up{out.y, -out.x}, grip = c + out * (half + 14);
        if (up.y > 0) up = up * -1;
        fist(grip - up * 20, out, s < 0 ? SKIN : SKIN2);
        fist(grip + out * 4 + up * 30, out, s < 0 ? SKIN : SKIN2);
    }
}

static void frame() {
    if (T >= 4.9f && T < 12.3f) {
        CX = 540, CY = 960, Z = key({{4.9f, {1.0f, 0}}, {12.3f, {1.07f, 0}}}).x;
        section();
        return;
    }
    V cam{540, 960};
    float zoom = 1;
    if (T < 4.9f) cam = key({{0, {500, 1060}}, {2.6f, {540, 1080}}, {3.4f, {540, 1080}}, {4.9f, {500, 1090}}}), zoom = key({{0, {1.1f, 0}}, {3.2f, {1.0f, 0}}, {4.9f, {1.3f, 0}}}).x;
    else if (T < 16.8f) zoom = key({{12.3f, {1.0f, 0}}, {13.2f, {1.0f, 0}}, {14.8f, {1.13f, 0}}, {15.6f, {1.06f, 0}}, {16.8f, {1.12f, 0}}}).x, cam = key({{12.3f, {540, 1080}}, {13.2f, {540, 1080}}, {14.8f, {520, 990}}, {15.6f, {500, 1080}}});
    if (T >= 16.8f && T < 22.0f) cam = {530, 1390}, zoom = key({{16.8f, {1.14f, 0}}, {22.0f, {1.24f, 0}}}).x;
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
        // they sit winded on the sawdust, and the child turns the pages out
        float done = at(18.2f, 21.2f), drop = at(16.8f, 17.3f);
        for (float x : {200.f, 860.f}) winded(x, x < 540, at(19.0f, 20.0f), drop);
        V walk{525, mix(2200, 1760, at(17.0f, 17.9f))};
        float fall = at(16.8f, 17.6f);
        V held = mix(V{500, 1090}, walk + V{0, -140}, fall);
        child(walk, walk + V{0, -140}, V{0, fall < 1 ? -.9f : .9f}, 0);
        pads(held, .92f * (1 - fall), mix(205.f, 140.f, fall), 90, done);
        if (T > 18.2f && done < 1) {  // one page at a time goes over
            float t = std::fmod((T - 18.2f) / .375f, 1.f);
            V u = unit(PI * (1 - t));
            V root = held + V{0, -95}, tip = root + V{u.x * 190, -u.y * 210};
            V low = root + V{0, 70}, far = tip + V{0, 100};
            poly({root, tip, far, low}, WHITE, 3.5f);
            for (float k : {.3f, .55f, .8f}) line(mix(mix(root, low, k), mix(tip, far, k), .1f), mix(mix(root, low, k), mix(tip, far, k), .9f), 3, 3, CYAN);
        }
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
