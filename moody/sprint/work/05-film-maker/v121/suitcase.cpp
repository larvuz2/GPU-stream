// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V121, "First, not forgotten": our own cut-paper painter. Usage: suitcase FRAME, writes one 1080x1920 RGB frame at 30 fps.
//
// The hall is drawn in screen units under a gentle camera. The lamps are a light map laid over the finished paper, so
// that they can go out one after another; the flight board is painted after it, being its own light. The plane on the
// board carries the zigzag of the suitcase's strap, which is the only thing that says why the suitcase waits: it flew
// ahead, and whoever it belongs to is still in the air.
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
static std::vector<float> own(W * H);
static float EMIT = 0;
static int CLIP = 1080;
static float T = 0, CX = 540, CY = 960, Z = 1;
static V S(V p) { return {540 + (p.x - CX) * Z, 960 + (p.y - CY) * Z}; }

static const C INK = rgb(0x1b1a2e), WHITE = rgb(0xffffff), CREAM = rgb(0xfaf0d7), BRASS = rgb(0xe9b84c),
               LEATHER = rgb(0xc4813f), LEATHERD = rgb(0x8c5327), TEAL = rgb(0x14a89c), SKIN = rgb(0xe8a982), BELT = rgb(0x34344a),
               STEEL = rgb(0x9aa3b8), MUSTARD = rgb(0xeaa52c), HAIR = rgb(0x3a2326);

// The strap's zigzag, in the strap's own coordinates: cream teeth on teal.
static C zigzag(float u, float v) {
    float m = u / 44 - std::floor(u / 44);
    return std::fabs(v - (std::fabs(m - .5f) * 40 - 10)) < 6.5f ? CREAM : TEAL;
}


// Fills a polygon given in screen pixels; `soft` blurs its edge.
template <class P> static void raw(const std::vector<V> &v, P paint, float a, float soft) {
    V lo{1e9f, 1e9f}, hi{-1e9f, -1e9f};
    for (V q : v) lo = {min(lo.x, q.x), min(lo.y, q.y)}, hi = {max(hi.x, q.x), max(hi.y, q.y)};
    int x0 = max(0, int(lo.x - 2 - soft)), x1 = min(CLIP - 1, int(hi.x + 2 + soft));
    int y0 = max(0, int(lo.y - 2 - soft)), y1 = min(H - 1, int(hi.y + 2 + soft));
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
            own[y * W + x] = mix(own[y * W + x], EMIT, min(1.f, cov) * a);
        }
    }
    (void)soft;
}
// A piece of paper: its shadow, then itself, with a little grain that stays with the piece.
template <class P> static void piece(const std::vector<V> &w, P paint, float lift = 1, float a = 1) {
    std::vector<V> v;
    for (V q : w) v.push_back(S(q));
    if (lift > 0)
        for (int i = 1; i <= 3; i++) {
            std::vector<V> s;
            for (V q : v) s.push_back(q + V{4.f * i, 6.f * i} * (lift * Z));
            raw(s, [](V) { return INK; }, .09f * a, 0);
        }
    V o = v[0];
    raw(v, [&](V p) {
        C c = paint(V{(p.x - 540) / Z + CX, (p.y - 960) / Z + CY});
        float g = (hash(std::floor((p.x - o.x) / 3), std::floor((p.y - o.y) / 3)) - .5f) * .035f;
        return C{c.r + g, c.g + g, c.b + g};
    }, a, 0);
}
static void poly(const std::vector<V> &v, C c, float lift = 1, float a = 1) { piece(v, [=](V) { return c; }, lift, a); }
static std::vector<V> ring(V c, float rx, float ry, float rot = 0, int n = 36) {
    std::vector<V> v;
    V u = unit(rot), w{-u.y, u.x};
    for (int i = 0; i < n; i++) { V q = unit(2 * PI * i / n); v.push_back(c + u * (q.x * rx) + w * (q.y * ry)); }
    return v;
}
static void oval(V c, float rx, float ry, C col, float lift = 0, float a = 1, float rot = 0) { poly(ring(c, rx, ry, rot), col, lift, a); }
static void glow(V c, float r, C col, float a) {
    for (int i = 6; i >= 1; i--) oval(c, r * i / 6, r * i / 6, col, 0, a / 4);
}
static void line(V a, V b, float ra, float rb, C c, float lift = 0, float al = 1) {
    V d = b - a;
    float an = std::atan2(d.y, d.x);
    std::vector<V> v;
    for (int i = 0; i <= 6; i++) v.push_back(b + unit(an - PI / 2 + PI * i / 6) * rb);
    for (int i = 0; i <= 6; i++) v.push_back(a + unit(an + PI / 2 + PI * i / 6) * ra);
    poly(v, c, lift, al);
}
static void bend(V a, V m, V b, float r, C c) {
    V p = a;
    for (int i = 1; i <= 10; i++) {
        float t = i / 10.f;
        V q = mix(mix(a, m, t), mix(m, b, t), t);
        line(p, q, r * (1 - .075f * (i - 1)), r * (1 - .075f * i), c);  // to a thin end, never a sawn one
        p = q;
    }
}

// ---- time -------------------------------------------------------------------------------------------------------

constexpr float LAP2 = 5.5f, LAP3 = 8.8f, DARK = 12.6f, STOP = 15.2f, LANDED = 16.0f, BANG = 17.4f, HUG = 19.6f, RELIT = 22.0f;
constexpr float DECK = 1330;  // where things stand on the belt

static float ease(float t) { return t * t * (3 - 2 * t); }
static float spring(float x, float k = 7, float f = 17) { return x <= 0 ? 0 : 1 - std::exp(-x * k) * std::cos(x * f); }
// how far the belt has run, in seconds of running: it slows to a stop
static float run() {
    float t = min(T, STOP);
    return t < STOP - 1.2f ? t : (STOP - 1.2f) + (t - STOP + 1.2f) - (t - STOP + 1.2f) * (t - STOP + 1.2f) / 2.4f;
}

// ---- people -----------------------------------------------------------------------------------------------------

// A head of 1 unit = `r`: hair behind, face, then eyes that are open (looking along `look`) or shut in a smile.
static void head(V c, float r, float tilt, C hair, bool shut, V look, int style, float mouth = 0) {
    V u = unit(tilt), w{-u.y, u.x};
    auto at = [&](float x, float y) { return c + u * (x * r) + w * (y * r); };
    if (style == 1) oval(at(-.15f, .15f), r * 1.18f, r * 1.3f, hair, .5f, 1, tilt);       // long
    if (style == 2) oval(at(0, -1.02f), r * .46f, r * .42f, hair, .5f);                    // a bun
    oval(at(0, 0), r, r * 1.06f, SKIN, 1, 1, tilt);
    oval(at(-.98f, .12f), r * .17f, r * .23f, SKIN, .2f);
    std::vector<V> cap;
    for (int i = 0; i <= 14; i++) { float a = PI + PI * i / 14; cap.push_back(at(std::cos(a) * 1.08f, std::sin(a) * 1.14f - .06f)); }
    cap.push_back(at(.72f, -.5f)), cap.push_back(at(.1f, -.62f)), cap.push_back(at(-.55f, -.42f)), cap.push_back(at(-.9f, .12f));
    poly(cap, hair, .3f);
    for (float s : {-1.f, 1.f}) {
        V e = at(s * .38f + .06f, .02f);
        if (shut) bend(e + u * (-.19f * r) + w * (.04f * r), e - w * (.2f * r), e + u * (.19f * r) + w * (.04f * r), r * .06f, INK);
        else {
            oval(e, r * .19f, r * .2f, WHITE);
            oval(e + look * (r * .07f), r * .12f, r * .12f, INK);
            oval(e + look * (r * .07f) + V{-r * .04f, -r * .05f}, r * .04f, r * .04f, WHITE);
        }
        line(at(s * .38f - .17f + .06f, -.3f - (s < 0 ? .02f : .08f) * !shut), at(s * .38f + .17f + .06f, -.3f - (s < 0 ? .08f : .02f) * !shut), r * .055f, r * .045f, hair);
        oval(at(s * .6f, .38f), r * .2f, r * .12f, rgb(0xe0604e), 0, .3f);
    }
    bend(at(.08f, .08f), at(.24f, .34f), at(.06f, .38f), r * .045f, rgb(0xb8705a));
    if (mouth > 0) oval(at(.06f, .64f), r * .2f, r * .2f * mouth, rgb(0x7c2b2b), 0, 1, tilt);
    else bend(at(-.22f, .58f), at(.06f, .82f), at(.36f, .56f), r * .055f, rgb(0x8c3b33));
    if (style == 3) for (float s : {-1.f, 1.f}) bend(at(.06f, .48f), at(.06f + s * .25f, .4f), at(.06f + s * .46f, .6f), r * .11f, hair);
}

// A hand: a palm, a thumb, and two creases where the fingers lie together. The thumb is always on the upper side: a
// mirrored hand with its thumb underneath reads as a rude gesture.
static void hand(V p, float an, float r) {
    V u = unit(an), w{-u.y, u.x};
    if (w.y < 0) w = w * -1;
    line(p - w * (r * .2f), p + u * (r * .5f) - w * (r * 1.05f), r * .3f, r * .22f, SKIN, .2f);
    oval(p + u * (r * .45f), r * .95f, r * .62f, SKIN, .4f, 1, an);
    for (int i = -1; i <= 1; i += 2) line(p + u * (r * .7f) + w * (i * r * .2f), p + u * (r * 1.3f) + w * (i * r * .2f), 1.6f, 1.6f, rgb(0xb8705a));
}

static void arm(V shoulder, V elbow, V wrist, C coat, float r) {
    line(shoulder, elbow, r, r * .82f, coat, .6f);
    line(elbow, wrist, r * .82f, r * .62f, coat, .4f);
    V d = wrist - elbow;
    hand(wrist + d * (r * .35f / max(1.f, len(d))), std::atan2(d.y, d.x), r * .6f);
}

// Somebody behind the belt who has found their own bag and holds it to them, swaying, then carries it off.
static void greeter(float from, float x0, C coat, C hair, int style, int bag) {
    float t = T - from;
    if (t < 0 || t > 3.4f) return;
    float in = ease(clamp01(t / .55f)), out = ease(clamp01((t - 2.2f) / 1.2f));
    float side = x0 < 540 ? -1.f : 1.f, x = x0 + side * 520 * (1 - in) + side * 640 * out;
    float step = std::fabs(std::sin(t * 9)) * 26 * ((1 - in) + out), sway = std::sin(t * 4.2f) * .09f;
    float y = 1000 - step;
    V sh{x + sway * 90, y + 20};
    poly({{sh.x - 92, sh.y}, {sh.x - 40, sh.y - 34}, {sh.x + 40, sh.y - 34}, {sh.x + 92, sh.y}, {x + 120, DECK - 40}, {x - 116, DECK - 40}}, coat, 1);
    line({sh.x, sh.y - 40}, {sh.x, sh.y - 8}, 26, 30, SKIN);
    head({sh.x + sway * 40, sh.y - 108}, 82, sway * 2, hair, in >= 1, {0, 1}, style);
    float lift = ease(clamp01((t - .55f) / .4f));
    V b = mix(V{x - side * 40, DECK - 70}, V{sh.x, sh.y + 120}, lift);
    if (bag == 0) {  // a soft green holdall
        poly({b + V{-130, -30}, b + V{-90, -78}, b + V{92, -74}, b + V{132, -20}, b + V{112, 66}, b + V{-116, 70}}, rgb(0x5d8f52), 1);
        bend(b + V{-50, -76}, b + V{0, -150}, b + V{52, -74}, 11, rgb(0x2f4d2c));
        line(b + V{-104, -10}, b + V{108, -8}, 5, 5, BRASS);
    } else {  // a round pink hat box
        poly({b + V{-112, -64}, b + V{112, -64}, b + V{112, 66}, b + V{-112, 66}}, rgb(0xe88aa6), 1);
        oval(b + V{0, -66}, 112, 30, rgb(0xf4a9bf), .4f);
        for (int i = -2; i <= 2; i++) line(b + V{i * 44.f, -34}, b + V{i * 44.f, 64}, 7, 7, CREAM);
    }
    for (float s : {-1.f, 1.f}) arm(sh + V{s * 76, 14}, mix(sh + V{s * 130, 150}, b + V{s * 158, 30}, lift), mix(sh + V{s * 120, 240}, b + V{s * 62, 26}, lift), coat, 30);
}

// ---- the suitcase -----------------------------------------------------------------------------------------------

struct Case { V at; float tilt = 0, squash = 0, handle = 0, shut = 1, sticker = 1; };

// `at` is the middle of its foot; it leans about that point, which is all the face it has.
static void suitcase(const Case &k) {
    float sx = 1 + k.squash * .5f, sy = 1 - k.squash;
    V u = unit(k.tilt), w{-u.y, u.x};
    auto at = [&](float x, float y) { return k.at + u * (x * sx) + w * (y * sy); };
    auto box = [&](float x0, float y0, float x1, float y1, float r) {
        std::vector<V> v;
        V c[4] = {{x1 - r, y0 + r}, {x1 - r, y1 - r}, {x0 + r, y1 - r}, {x0 + r, y0 + r}};
        for (int q = 0; q < 4; q++)
            for (int i = 0; i <= 5; i++) { float a = -PI / 2 + q * PI / 2 + i * PI / 10; v.push_back(at(c[q].x + r * std::cos(a), c[q].y + r * std::sin(a))); }
        return v;
    };
    // the telescoping handle, then the grip on top
    float up = 30 + 130 * k.handle;
    for (float s : {-1.f, 1.f}) line(at(s * 70, -320), at(s * 70, -340 - up), 11, 11, STEEL, .5f);
    line(at(-92, -340 - up), at(92, -340 - up), 20, 20, LEATHERD, .8f);
    for (float s : {-1.f, 1.f}) oval(at(s * 170, 6), 26, 24, INK, .5f);  // wheels
    poly(box(-230, -340, 230, 0, 56), LEATHER, 1.6f);
    poly(box(-214, -326, 214, -14, 44), rgb(0xd08f4a), 0);
    for (int i = 0; i < 9; i++) line(at(-180 + 45.f * i, -316), at(-184 + 45.f * i, -304), 2.5f, 2.5f, CREAM, 0, .8f);
    for (float s : {-1.f, 1.f}) {  // corners
        poly({at(s * 230, -76), at(s * 230, -44), at(s * 214, -8), at(s * 176, 0), at(s * 140, 0), at(s * 206, -30)}, LEATHERD, .2f);
        poly({at(s * 230, -264), at(s * 230, -296), at(s * 214, -332), at(s * 176, -340), at(s * 140, -340), at(s * 206, -310)}, LEATHERD, .2f);
    }
    // the strap, all the way round, with its zigzag
    V o = at(0, -170);
    for (float s : {-1.f, 1.f}) {
        float x = s * 112;
        piece({at(x - 27, -342), at(x + 27, -342), at(x + 27, 2), at(x - 27, 2)}, [=](V p) { V q = p - o; return zigzag(dot(q, w) , dot(q, u) - x); }, .5f);
        // a buckle, its tongue flapping until it is snapped shut
        V b = at(x, -238);
        poly({at(x - 40, -262), at(x + 40, -262), at(x + 40, -214), at(x - 40, -214)}, BRASS, .6f);
        poly({at(x - 24, -250), at(x + 24, -250), at(x + 24, -226), at(x - 24, -226)}, LEATHERD, 0);
        float open = (1 - clamp01(k.shut * 2 - (s > 0))) * (1 + .15f * std::sin(T * 9 + s));
        line(b, b + u * (s * 56 * open) + w * (44 * (1 - .9f * open)), 12, 9, BRASS, .4f);
    }
    // the travel sticker, crooked until it straightens: a sun over two waves
    float a = k.tilt + (1 - k.sticker) * .5f;
    V m = at(0, -118), p = unit(a), q{-p.y, p.x};
    oval(m, 58, 58, CREAM, .5f);
    oval(m + q * -12, 22, 22, rgb(0xf08a3c));
    for (float dy : {18.f, 34.f}) bend(m + p * -38 + q * dy, m + p * 0 + q * (dy - 16), m + p * 38 + q * dy, 5, TEAL);
    if (k.sticker < 1) poly({m + p * 30 + q * -50, m + p * 58 + q * -22, m + p * 62 + q * -58}, rgb(0xd9cfb8), .5f);
}

static void sparkle(V p, float r, float a) {
    if (a <= 0) return;
    poly({p + V{0, -r}, p + V{r * .2f, -r * .2f}, p + V{r, 0}, p + V{r * .2f, r * .2f}, p + V{0, r}, p + V{-r * .2f, r * .2f}, p + V{-r, 0}, p + V{-r * .2f, -r * .2f}}, rgb(0xfff3c4), 0, a);
}

// Where it is and how it holds itself: three times round, each time trying harder, then stopped in the middle.
static Case act() {
    Case k;
    float r = run();
    k.shut = 0, k.sticker = 0;
    if (T < 1.0f) {  // flung out of the flaps
        float t = clamp01((T + .34f) / 1.34f);
        k.at = {mix(40.f, 500.f, ease(t)), DECK - 330 * std::sin(t * PI)};
        k.tilt = -.55f * (1 - t);
    } else {
        float x = T - 1.0f;
        k.at = {505, DECK};
        k.squash = .22f * std::exp(-x * 7) * std::cos(x * 16);
        k.tilt = -.11f * spring(x - .35f);  // the pose: cocked to one side
        k.handle = spring(x - .45f);
        if (T > 2.6f) k.tilt = -.11f + .2f * ease(clamp01((T - 2.6f) / .8f)) * (T < 3.9f ? 1 : 1 - ease(clamp01((T - 3.9f) / .5f))), k.handle = 1 - ease(clamp01((T - 3.0f) / .8f));
        if (T > 4.6f) k.at.x = 505 + 660 * ease(clamp01((T - 4.6f) / .9f));  // off round the bend
    }
    for (float lap : {LAP2, LAP3}) {
        if (T < lap) continue;
        float t = T - lap;
        k.at = {-130 + 670 * ease(clamp01(t / .85f)), DECK};
        k.tilt = 0, k.squash = 0, k.handle = 0;
        if (lap == LAP2) {
            k.shut = clamp01((t - 1.2f) / .9f);
            for (float at : {1.45f, 1.95f}) if (t > at) k.squash += .12f * std::exp(-(t - at) * 8) * std::cos((t - at) * 22);
            k.at.x += 700 * ease(clamp01((t - 2.6f) / .8f));
        } else {
            k.shut = 1;
            k.handle = spring(t - 1.1f, 6, 15);
            k.sticker = spring(t - 1.8f, 9, 20);
            k.tilt = -.09f * spring(t - 2.2f);
        }
    }
    if (T >= DARK) {  // the handle sinks and it leans, a little further with every lamp
        k.shut = 1, k.sticker = 1;
        float sag = 0;
        for (float at : {12.9f, 13.6f, 14.3f, 15.0f}) sag += .25f * ease(clamp01((T - at) / .5f));
        k.handle = 1 - sag;
        k.tilt = -.09f + .24f * sag;
        k.squash = .07f * sag;
    }
    if (T > BANG + .25f) k.tilt = mix(k.tilt, 0, spring(T - BANG - .25f)), k.squash = 0, k.handle = spring(T - BANG - .4f);
    if (T > HUG) k.tilt = .06f * spring(T - HUG) + .025f * std::sin((T - HUG) * 3.2f), k.squash = .09f * std::exp(-(T - HUG) * 5) * std::cos((T - HUG) * 15);
    if (T > 25.6f) k.handle = 1 + .15f * std::sin(clamp01((T - 25.6f) / .5f) * PI);
    k.at.y -= (r > 0 && T < STOP) ? std::fabs(std::sin(r * 23)) * 3 : 0;
    return k;
}

// ---- the hall ---------------------------------------------------------------------------------------------------

static void flaps(float x, float kick) {
    poly({{x - 30, 1000}, {x + 250, 1000}, {x + 250, DECK + 10}, {x - 30, DECK + 10}}, rgb(0x141424), 1);
    for (int i = 0; i < 6; i++) {
        float x0 = x - 14 + i * 43;
        float swing = kick * (90 + 30 * std::sin(i * 1.7f)) + std::sin(T * 3 + i) * 4;
        poly({{x0, 1036}, {x0 + 39, 1036}, {x0 + 39 + swing, DECK - 6 - std::fabs(swing) * .5f}, {x0 + swing, DECK - std::fabs(swing) * .5f}}, i % 2 ? rgb(0x4b4a66) : rgb(0x565575), .6f);
    }
    line({x - 36, 1020}, {x + 256, 1020}, 24, 24, STEEL, 1);
}

static V route(float u) { return {mix(180.f, 690.f, u), 700 - 130 * std::sin(u * PI)}; }

// The flight board: a plane creeping along its line to the dot where we are, and a blink when it gets there.
static void board() {
    EMIT = 1;
    float got = T - LANDED;
    bool blink = got > 0 && got < 3 && std::fmod(got, .5f) < .3f;
    auto box = [](float x0, float y0, float x1, float y1, C c, float lift) { poly({{x0, y0}, {x1, y0}, {x1, y1}, {x0, y1}}, c, lift); };
    box(95, 505, 790, 778, rgb(0x0d1026), 1.4f);
    box(111, 521, 774, 762, got > 0 ? (blink ? rgb(0x1f8a5c) : rgb(0x17503f)) : rgb(0x18264d), 0);
    for (int i = 0; i <= 34; i++) {
        float u = i / 34.f;
        oval(route(u), 5, 5, u < clamp01(T / LANDED) ? rgb(0xffd166) : rgb(0x5b6a99));
    }
    oval(route(0), 14, 14, STEEL);
    oval(route(1), 22 + (got > 0 ? 10 * std::fabs(std::sin(got * 6)) * std::exp(-got) : 0), 22, rgb(0xffd166));
    oval(route(1), 9, 9, rgb(0x0d1026));
    float u = .06f + .94f * clamp01(T / LANDED);
    V p = route(u), d = route(min(1.f, u + .01f)) - route(u - .01f);
    if (got > 0) p = route(1) + V{-34, -6};
    float a = std::atan2(d.y, d.x);
    V f = unit(a), s{-f.y, f.x};
    auto at = [&](float x, float y) { return p + f * x + s * y; };
    poly({at(10, -12), at(-34, -74), at(-56, -74), at(-26, -12)}, STEEL, 0);
    poly({at(10, 12), at(-34, 74), at(-56, 74), at(-26, 12)}, STEEL, 0);
    poly({at(-60, -8), at(-84, -40), at(-100, -40), at(-86, -4)}, TEAL, 0);
    std::vector<V> body;
    for (int i = 0; i <= 10; i++) { float t = -PI / 2 + PI * i / 10; body.push_back(at(62 + 22 * std::cos(t), 24 * std::sin(t))); }
    body.push_back(at(-70, 24)), body.push_back(at(-96, 4)), body.push_back(at(-70, -24));
    poly(body, CREAM, .5f);
    piece({at(-46, -24), at(40, -24), at(40, 24), at(-46, 24)}, [=](V q) { V r = q - p; return zigzag(dot(r, f) * 1.6f, dot(r, s) * 1.1f); }, 0);
    for (int i = 0; i < 2; i++) oval(at(54 + 12.f * i, -8), 4, 4, rgb(0x18264d));
    EMIT = 0;
}

static void wall() {
    for (int y = 0; y < H; y++) {
        C c = mix(rgb(0x2f6d86), rgb(0x76aeb4), clamp01((y - 100) / 1200.f));
        for (int x = 0; x < W; x++) img[y * W + x] = c;
    }
    for (int i = -1; i < 6; i++) line({i * 250.f + 40, -200}, {i * 250.f + 40, 1330}, 5, 5, rgb(0x2b5f76), 0, .5f);
    // tall windows on a night sky
    for (float x : {30.f, 835.f}) {
        poly({{x, 100}, {x + 215, 100}, {x + 215, 470}, {x, 470}}, rgb(0x16213f), 1);
        for (int i = 0; i < 9; i++) oval({x + 20 + 180 * hash(i, x), 130 + 300 * hash(i, x + 1)}, 3, 3, CREAM, 0, .4f + .5f * std::sin(T * 2 + i) * std::sin(T * 2 + i));
        line({x + 107, 100}, {x + 107, 470}, 6, 6, STEEL), line({x, 285}, {x + 215, 285}, 6, 6, STEEL);
    }
    board();
    // the double door, at the back and to the right
    float open = T > BANG ? spring(T - BANG, 5, 11) : 0;
    poly({{825, 640}, {1065, 640}, {1065, DECK}, {825, DECK}}, open > .05f ? rgb(0xffe2a0) : rgb(0x1f4256), 1);
    if (open > .05f) {
        poly({{862, 700}, {1028, 700}, {1028, DECK}, {862, DECK}}, rgb(0xf6c470), 0);
        poly({{900, 760}, {990, 760}, {990, DECK}, {900, DECK}}, rgb(0xfff0c2), 0);
        line({825, 640}, {1065, 640}, 14, 14, STEEL, .5f);
    }
    for (float s : {-1.f, 1.f}) {
        float hinge = 945 + s * 120;
        float a = min(hinge, s < 0 ? (open < .05f ? 942.f : hinge + 34) : (open < .05f ? 948.f : hinge - 34)), b = max(hinge, s < 0 ? (open < .05f ? 942.f : hinge + 34) : (open < .05f ? 948.f : hinge - 34));
        poly({{a, 646}, {b, 646}, {b, DECK}, {a, DECK}}, rgb(0x35647a), .5f);
        oval({(a + b) / 2, 760}, min(30.f, (b - a) * .35f), 34, open < .05f ? rgb(0x9ad0d4) : rgb(0x2b5266), .2f);
    }
}

static void belt() {
    float r = run();
    poly({{-200, DECK - 34}, {1280, DECK - 34}, {1280, DECK + 24}, {-200, DECK + 24}}, BELT, 1);
    for (int i = -4; i < 20; i++) {
        float x = std::fmod(i * 96 + r * 300, 96.f * 24) - 400;
        line({x, DECK - 30}, {x - 26, DECK + 20}, 4, 5, rgb(0x55556f));
    }
    poly({{-200, DECK + 24}, {1280, DECK + 24}, {1280, DECK + 170}, {-200, DECK + 170}}, STEEL, 1.6f);
    line({-200, DECK + 46}, {1280, DECK + 46}, 7, 7, rgb(0xd8deea));
    for (int i = 0; i < 9; i++) oval({60 + i * 130.f, DECK + 110}, 17, 17, rgb(0x6b7389), .3f), line({60 + i * 130.f - 11, DECK + 110 - 11 * std::sin(r * 9)}, {60 + i * 130.f + 11, DECK + 110 + 11 * std::sin(r * 9)}, 3, 3, INK);
    poly({{-200, DECK + 170}, {1280, DECK + 170}, {1280, 2200}, {-200, 2200}}, rgb(0x3e5468), 1.4f);
    for (int i = -5; i <= 5; i++) line({540 + i * 150.f, DECK + 172}, {540 + i * 430.f, 2200}, 2, 6, rgb(0x2f4254));
    for (float y : {1610.f, 1790.f}) line({-200, y}, {1280, y}, 3, 3, rgb(0x2f4254));
    oval({540, DECK + 215}, 330, 30, INK, 0, .18f);
    line({-200, DECK + 222}, {1280, DECK + 222}, 11, 11, MUSTARD, 0, .75f);
    for (int i = 0; i < 26; i++) {
        V p{1080 * hash(i, 90), DECK + 260 + 320 * hash(i, 91)};
        line(p, p + V{30 + 60 * hash(i, 92), 8 * (hash(i, 93) - .5f)}, 3, 1, INK, 0, .14f);
    }
    bend({150, 1760}, {196, 1738}, {236, 1762}, 15, rgb(0x8c3b56));  // somebody's dropped mitten
    oval({150, 1760}, 30, 22, rgb(0x8c3b56), .5f);
}

// ---- whoever it belongs to --------------------------------------------------------------------------------------

static void leg(V hip, V knee, V foot, bool untied) {
    line(hip, knee, 46, 36, rgb(0x34466b), .7f);
    line(knee, foot, 36, 27, rgb(0x34466b), .5f);
    poly({foot + V{26, -26}, foot + V{10, 22}, foot + V{-86, 24}, foot + V{-88, -2}, foot + V{-40, -20}, foot + V{-6, -34}}, CREAM, .8f);
    line(foot + V{-86, 20}, foot + V{12, 20}, 8, 8, rgb(0xd9603c));
    V knot = foot + V{-34, -22};
    if (untied) {
        float f = std::sin(T * 14) * (T < HUG ? 30 : 4);
        bend(knot, knot + V{-60, -30 + f}, knot + V{-96, T < HUG ? 30 - f : 46}, 7, rgb(0xd9603c));
        bend(knot, knot + V{30, -50 - f}, knot + V{66, T < HUG ? 6 + f : 48}, 7, rgb(0xd9603c));
    } else for (float s : {-1.f, 1.f}) oval(knot + V{s * 15, -8}, 16, 8, rgb(0xd9603c), 0, 1, s * .5f);
}

// Out of the door, over the belt in one leap, and down on one knee with both arms round it.
static void owner(const Case &k) {
    if (T < BANG) return;
    C coat = MUSTARD;
    float leap = clamp01((T - BANG - .5f) / .9f), land = clamp01((T - BANG - 1.4f) / .8f);
    float hug = ease(clamp01((T - HUG + .35f) / .4f));
    V hip;
    if (T < HUG - .35f) {
        hip = mix(V{950, 1000}, V{900, 1400}, ease(leap));
        hip.y -= 420 * std::sin(leap * PI);
        hip.x = mix(hip.x, 850.f, land);
    } else hip = mix(V{850, 1400}, V{810, 1470}, hug);
    float grow = mix(.62f, 1.f, clamp01((T - BANG) / .9f)), breathe = std::sin((T - HUG) * 3.2f) * 7 * hug;
    float cyc = (T - BANG) * 13, air = std::sin(leap * PI);
    V lean{mix(-90.f, -130.f, hug), mix(-250.f, -230.f, hug)};
    V sh = hip + lean * grow + V{breathe, 0};
    // legs: running, then kneeling on the near one
    V k1 = mix(hip + V{-110 + 70 * std::sin(cyc), 120} * grow, V{655, 1645}, hug), f1 = mix(k1 + V{40 - 60 * std::cos(cyc), 170 - 80 * air} * grow, V{845, 1662}, hug);
    V k2 = mix(hip + V{60 - 70 * std::sin(cyc), 130} * grow, V{920, 1510}, hug), f2 = mix(k2 + V{120, 110 - 60 * air} * grow, V{935, 1668}, hug);
    V shl = sh + V{-30, 30} * grow;
    if (hug > .7f) hand({k.at.x - 236, 1150 + breathe}, .1f, 34);
    // the far arm goes round behind the case before the case is drawn again over it
    leg(hip, k2, f2, false);
    poly({sh + V{-66, -10} * grow, sh + V{30, -46} * grow, sh + V{104, 6} * grow, hip + V{92, 30} * grow, hip + V{-84, 44} * grow, hip + V{-96, -40} * grow}, coat, 1);
    line(hip + V{-80, -6} * grow, hip + V{80, -30} * grow, 9, 9, rgb(0xb97d16));
    leg(hip, k1, f1, true);
    // the scarf has the same zigzag
    V n = sh + V{6, -34} * grow;
    float flow = (1 - hug);
    V t1 = n + V{120 + 40 * flow, -10 + 120 * hug + std::sin(T * 9) * 20 * flow}, t2 = t1 + V{90 * flow + 6, 90 * hug + std::sin(T * 9 + 2) * 24 * flow};
    V o = n;
    piece({n + V{-10, -20}, t1 + V{0, -26}, t2 + V{6, -16}, t2 + V{-12, 34}, t1 + V{-20, 30}, n + V{-10, 24}}, [=](V p) { return zigzag(p.x - o.x, (p.y - o.y) * .5f - (p.x - o.x) * .12f); }, .6f);
    V face = mix(sh + V{-20, -150} * grow, V{700, 1080 + breathe}, hug);
    line(n, mix(n, face, .5f), 30 * grow, 32 * grow, SKIN);
    head(face, 96 * grow, mix(-.12f, -.42f, hug), HAIR, T > HUG && !(T > 23.3f && T < 25.0f), T > 23 ? V{-.8f, -1} : V{-1, .2f}, 1, T > BANG + .2f && T < HUG - .3f ? .9f : 0);
    line(n + V{-44, 4} * grow, n + V{50, -6} * grow, 24 * grow, 24 * grow, TEAL, .4f);
    // the near arm: pumping as they run, then across the front of the case
    V e = mix(shl + V{-60 - 60 * std::sin(cyc), 110} * grow, V{640, 1230}, hug), wr = mix(e + V{-100, -30 - 40 * std::sin(cyc)} * grow, V{450, 1190 + breathe}, hug);
    if (T > 22.6f) wr.y -= 46 * std::max(0.f, std::sin((T - 22.6f) * 9)) * (std::fmod(T - 22.6f, 2.0f) < .7f);
    arm(shl, e, wr, coat, 40 * grow);
    (void)k;
}

// ---- light and the board ----------------------------------------------------------------------------------------

static const float LAMPX[4] = {140, 410, 680, 950};
static const float OUT_AT[4] = {12.9f, 14.3f, 13.6f, 15.0f};

static float lamp_on(int i) {
    float on = T < OUT_AT[i] ? 1.f : 0.f;
    float back = RELIT + .45f * i;
    if (T > back) on = min(1.f, (T - back) * 6);
    return on;
}

static void light() {
    float on[4];
    for (int i = 0; i < 4; i++) on[i] = lamp_on(i);
    float door = T > BANG ? min(1.f, (T - BANG) * 5) * (1 - .75f * smooth(HUG, RELIT + 1, T)) : 0;
    for (int y = 0; y < H; y++) {
        float wy = (y - 960) / Z + CY;
        for (int x = 0; x < W; x++) {
            float wx = (x - 540) / Z + CX;
            float warm = 0;
            for (int i = 0; i < 4; i++) {
                if (on[i] <= 0 || wy < 90) continue;
                float spread = 110 + (wy - 90) * .2f, dx = (wx - LAMPX[i]) / spread;
                if (std::fabs(dx) < 1) warm += on[i] * (1 - dx * dx) * (1 - dx * dx);
            }
            float lit = (on[0] + on[1] + on[2] + on[3]) / 4;
            float amb = .42f + .5f * lit;
            float d = 0;
            if (door > 0) d = door * max(0.f, 1 - len({(wx - 940) * .8f, (wy - 1100) * .5f}) / 560);
            // while the hall is dark a little of the window's blue still finds the suitcase
            float moon = (1 - lit) * max(0.f, 1 - len({wx - 540, (wy - 1150) * 1.2f}) / 420) * .3f;
            C &c = img[y * W + x];
            C was = c;
            c.r = c.r * (amb + .1f * warm + .75f * d + moon * .7f) + .05f * warm * warm;
            c.g = c.g * (amb + .08f * warm + .55f * d + moon * .9f) + .03f * warm * warm;
            c.b = c.b * (amb + .05f * warm + .3f * d + moon * 1.3f + .12f * (1 - lit));
            c = mix(c, was, own[y * W + x]);
        }
    }
    for (int i = 0; i < 4; i++) {
        float x = LAMPX[i];
        line({x, -300}, {x, 60}, 4, 4, INK);
        poly({{x - 26, 56}, {x + 26, 56}, {x + 58, 104}, {x - 58, 104}}, rgb(0x2a3550), .5f);
        if (on[i] > 0) glow({x, 110}, 62, rgb(0xfff0c0), .8f * on[i]);
        oval({x, 106}, 34, 11, on[i] > 0 ? rgb(0xfff6d8) : rgb(0x55607a));
    }
}

// ---- the film ---------------------------------------------------------------------------------------------------

struct Key { float t, x, y, z; };

static void camera() {
    // held keys: the camera eases from one to the next, and a repeated time is a cut
    static const Key keys[] = {
        {0, 500, 910, 1.12f}, {1.6f, 540, 880, 1.06f}, {4.6f, 540, 870, 1.0f}, {6.2f, 540, 870, 1.0f}, {7.4f, 540, 940, 1.18f},
        {8.8f, 540, 940, 1.2f}, {9.6f, 540, 870, 1.02f}, {10.8f, 540, 910, 1.12f}, {12.4f, 540, 910, 1.16f}, {12.8f, 540, 830, 1.0f},
        {16.0f, 540, 830, 1.02f}, {17.4f, 540, 840, 1.04f}, {19.4f, 560, 910, 1.04f}, {21.6f, 570, 940, 1.14f}, {27.5f, 560, 920, 1.08f},
    };
    constexpr int n = sizeof keys / sizeof *keys;
    int i = 0;
    while (i + 2 < n && T >= keys[i + 1].t) i++;
    Key a = keys[i], b = keys[i + 1];
    float u = smooth(a.t, b.t, T);
    CX = mix(a.x, b.x, u), CY = mix(a.y, b.y, u), Z = mix(a.z, b.z, u);
}

static void frame() {
    camera();
    Case k = act();
    wall();
    float in = 0;  // the flaps fly when something comes through
    for (float at : {0.f, LAP2 + .12f, LAP3 + .12f}) if (T >= at) in += std::exp(-(T - at) * 4) * std::cos((T - at) * 9);
    float outk = 0;
    for (float at : {5.0f, 8.4f}) if (T > at) outk += std::exp(-(T - at) * 4) * std::sin((T - at) * 9);
    belt();
    flaps(850, outk);
    if (T < .9f) suitcase(k);
    flaps(-130, in);
    greeter(2.0f, 165, rgb(0x6c4f9c), rgb(0x57351f), 3, 0);
    greeter(2.7f, 905, rgb(0xd9603c), rgb(0xd8d4dc), 2, 1);
    if ((T > 4.6f && T < LAP2) || (T > LAP2 + 2.6f && T < LAP3)) CLIP = max(0, min(W, int(S({836, 0}).x)));
    if (T >= .9f) suitcase(k);
    CLIP = W;
    if (T > LAP2 && T < LAP2 + .5f) flaps(-130, in);
    if (T > LAP3 && T < LAP3 + .5f) flaps(-130, in);
    // it sparkles when it has made itself fine
    for (float at : {1.35f, 7.7f, 10.9f}) {
        float x = T - at;
        if (x > 0 && x < .7f) for (int i = 0; i < 4; i++) sparkle(k.at + V{-250 + 165.f * i, -420 + 70 * std::sin(i * 2.f)}, 50 * std::sin(clamp01((x - i * .08f) / .5f) * PI), 1);
    }
    owner(k);
    light();
}

int main(int, char **argv) {
    int number = std::atoi(argv[1]);
    T = number / 30.f;
    frame();
    std::vector<unsigned char> out(W * H * 3);
    for (int y = 0; y < H; y++)
        for (int x = 0; x < W; x++) {
            C c = img[y * W + x];
            float vx = (x - 540) / 900.f, vy = (y - 960) / 1400.f, v = 1 - .3f * (vx * vx + vy * vy);
            float ch[3] = {c.r, c.g, c.b};
            for (int i = 0; i < 3; i++) out[(y * W + x) * 3 + i] = (unsigned char)(clamp01(ch[i] * v) * 255 + .5f);
        }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
