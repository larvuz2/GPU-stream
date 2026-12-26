// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V69: an ant rides a sheet of paper, 0.1 mm thin, as it is folded in half forty-two times. One side view
// holds the whole film: every height is in meters and only the camera's scale changes, so the ground turns
// into the planet by itself. The ant, the paper's width, and the sizes of Earth and Moon are not to scale.
// `table.glsl`, written by `make.py`, holds the fold times and the camera's scale over time.
#include "table.glsl"

const float COL = 540.0;   // screen x of the stack
const float BASE = 1420.0; // screen y of the ground

// Folds made by t, counting each as it lands over 0.12 s.
float folds(float t)
{
    float n = 0.0;
    for (int i = 0; i < 42; i++) n += smoothstep(FOLD[i] - 0.06, FOLD[i] + 0.06, t);
    return n;
}

float height(float t) { return 1e-4 * exp2(folds(t)); }

float cover(float d, float soft) { return 1.0 - smoothstep(-soft, soft, d); }
void paint(inout vec3 col, vec3 ink, float d, float soft) { col = mix(col, ink, cover(d, soft)); }

float box(vec2 p, vec2 c, vec2 h) { vec2 q = abs(p - c) - h; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0); }
float seg(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)); }
float oval(vec2 p, vec2 r) { float k0 = length(p / r), k1 = length(p / (r * r)); return k0 * (k0 - 1.0) / max(k1, 1e-4); }

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

// How solidly a thing h pixels tall is drawn: it fades in as it shrinks into the picture and out as it vanishes.
float seen(float h) { return (1.0 - smoothstep(540.0, 680.0, h)) * smoothstep(10.0, 30.0, h); }

// The ant, its feet at the origin, about 200 px long; `up` tips its head, `wave` lifts a front leg.
void ant(inout vec3 col, vec2 p, float s, float up, float wave, vec2 look, float t, float soft)
{
    p /= s; soft /= s;
    if (abs(p.x) > 200.0 || p.y < -240.0 || p.y > 40.0) return;
    vec3 ink = vec3(0.23, 0.07, 0.05), lit = vec3(0.56, 0.20, 0.11);
    vec2 head = vec2(52.0, -96.0 - 10.0 * up);
    // Far legs, then the body, then near legs.
    float legs = 1e5;
    for (int i = 0; i < 3; i++) {
        float fi = float(i);
        vec2 hip = vec2(-14.0 + 20.0 * fi, -58.0);
        vec2 knee = vec2(-74.0 + 66.0 * fi, -74.0 + 4.0 * sin(t * 3.0 + fi));
        vec2 foot = vec2(-92.0 + 86.0 * fi, -3.0);
        if (i == 2) { knee = mix(knee, vec2(104.0, -108.0), wave); foot = mix(foot, vec2(112.0 + 24.0 * sin(t * 12.0), -176.0), wave); }
        legs = min(legs, min(seg(p, hip, knee) - 5.5, seg(p, knee, foot) - 4.0));
    }
    paint(col, ink, legs, soft);
    float rear = oval(p - vec2(-70.0, -68.0), vec2(52.0, 37.0));
    float mid = oval(p - vec2(-2.0, -62.0), vec2(30.0, 21.0));
    float face = oval(p - head, vec2(44.0, 41.0));
    float body = min(min(rear, mid), face);
    paint(col, ink, body - 4.0, soft);
    paint(col, lit, oval(p - vec2(-76.0, -80.0), vec2(30.0, 18.0)), 3.0);
    paint(col, lit, oval(p - head - vec2(-8.0, -20.0), vec2(22.0, 13.0)), 3.0);
    for (int i = 0; i < 2; i++) {
        float side = float(i);
        vec2 root = head + vec2(2.0 + 24.0 * side, -34.0);
        vec2 elbow = root + vec2(-12.0 + 40.0 * side, -46.0 - 6.0 * up);
        vec2 tip = elbow + vec2(34.0 + 6.0 * sin(t * 4.0 + side * 2.0), -16.0 - 14.0 * up);
        paint(col, ink, min(seg(p, root, elbow), seg(p, elbow, tip)) - 3.5, soft);
        // Eyes, looking up at what the ant wants.
        vec2 eye = head + vec2(-2.0 + 30.0 * side, -6.0);
        float blink = step(0.96, fract(t * 0.37));
        paint(col, vec3(1.0), oval(p - eye, vec2(14.0, mix(17.0, 3.0, blink))), soft);
        paint(col, vec3(0.04), length(p - eye - look) - 7.5 * (1.0 - blink), soft);
    }
}

void moon(inout vec3 col, vec2 p, float r, float glow, float soft)
{
    float d = length(p) - r;
    col += vec3(0.55, 0.62, 0.75) * exp(-max(d, 0.0) / (r * 0.8)) * 0.25 * glow;
    vec3 face = vec3(0.92, 0.91, 0.86);
    face -= 0.16 * cover(length(p - r * vec2(-0.30, -0.18)) - r * 0.28, soft + r * 0.06);
    face -= 0.12 * cover(length(p - r * vec2(0.26, 0.30)) - r * 0.20, soft + r * 0.05);
    face -= 0.10 * cover(length(p - r * vec2(0.22, -0.42)) - r * 0.13, soft + r * 0.04);
    paint(col, face, d, soft);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    float scale = 1080.0 / iResolution.x;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * scale;
    float t = iTime, soft = 1.2 * scale;
    float view = viewAt(t);            // log10 of the meters that span 700 px
    float ppm = 700.0 / pow(10.0, view);
    float base = mix(BASE, 1400.0, smoothstep(7.0, 8.4, view));

    // Sky: day near the ground, dark from tens of kilometers.
    float space = smoothstep(3.7, 5.2, view);
    float high = clamp((base - p.y) / base, 0.0, 1.0);
    vec3 col = mix(mix(vec3(0.98, 0.78, 0.58), vec3(0.16, 0.36, 0.68), smoothstep(0.0, 0.85, high)), vec3(0.012, 0.018, 0.045), space);
    // Stars, drawn out into falling streaks while the paper outruns the camera.
    float rush = smoothstep(12.6, 14.4, t) * (1.0 - smoothstep(16.3, 17.4, t));
    vec2 cell = vec2(p.x / 46.0, (p.y - 1400.0 * max(t - 12.6, 0.0) * rush) / (46.0 + 260.0 * rush));
    vec2 id = floor(cell), f = fract(cell) - 0.5;
    float star = step(0.93, hash(id)) * cover(length(f * vec2(46.0, mix(46.0, 14.0, rush))) - 2.2 - 2.0 * hash(id + 3.0), soft);
    col += vec3(0.8, 0.85, 1.0) * star * space * (0.5 + 0.5 * hash(id + 7.0));

    // The daytime moon the ant looks at, until the real one comes into view.
    moon(col, p - vec2(800.0, 610.0), 62.0, 1.0 - 0.5 * (1.0 - space), soft);
    vec3 nomoon = col;
    float wish = 1.0 - smoothstep(4.6, 5.4, view);
    if (wish < 1.0) col = mix(mix(vec3(0.012, 0.018, 0.045), vec3(0.8, 0.85, 1.0) * 0.8, star * space), nomoon, wish);

    // Things that stand beside the paper, at their true heights.
    float m = (base - p.y) / ppm;      // meters up
    // A cup, 10 cm.
    float hc = 0.10 * ppm;
    if (seen(hc) > 0.0) {
        vec3 under = col;
        vec2 q = vec2(p.x - 250.0, base - p.y) / hc;
        float cup = box(q, vec2(0.0, 0.5), vec2(0.38, 0.5)) - 0.02;
        float ear = abs(length((q - vec2(-0.40, 0.52)) * vec2(1.3, 1.0)) - 0.27) - 0.07;
        paint(col, vec3(0.86, 0.30, 0.24), min(cup, ear) * hc, soft);
        col = mix(under, col, seen(hc));
    }
    // A person, 1.7 m.
    float hp = 1.7 * ppm;
    if (seen(hp) > 0.0) {
        vec3 under = col;
        vec2 q = vec2(p.x - 830.0, base - p.y) / hp;
        float d = length(q - vec2(0.0, 0.91)) - 0.085;
        d = min(d, seg(q, vec2(0.0, 0.76), vec2(0.0, 0.46)) - 0.085);
        d = min(d, min(seg(q, vec2(-0.04, 0.46), vec2(-0.09, 0.03)), seg(q, vec2(0.04, 0.46), vec2(0.09, 0.03))) - 0.045);
        d = min(d, min(seg(q, vec2(-0.07, 0.75), vec2(-0.19, 0.48)), seg(q, vec2(0.07, 0.75), vec2(0.19, 0.48))) - 0.035);
        paint(col, vec3(0.12, 0.15, 0.24), d * hp, soft);
        col = mix(under, col, seen(hp));
    }
    // A block of flats, 50 m.
    float hb = 50.0 * ppm;
    if (seen(hb) > 0.0) {
        vec3 under = col;
        vec2 q = vec2(p.x - 790.0, base - p.y) / hb;
        float d = box(q, vec2(0.0, 0.5), vec2(0.22, 0.5));
        float lit = step(0.45, fract(q.y * 16.0)) * step(0.35, fract(q.x * 11.0));
        paint(col, mix(vec3(0.42, 0.25, 0.22), vec3(1.0, 0.86, 0.45), lit), d * hb, soft);
        col = mix(under, col, seen(hb));
    }
    // A tower, 828 m.
    float ht = 828.0 * ppm;
    if (seen(ht) > 0.0) {
        vec3 under = col;
        vec2 q = vec2(p.x - 270.0, base - p.y) / ht;
        float d = box(q, vec2(0.0, 0.17), vec2(0.085, 0.17));
        d = min(d, box(q, vec2(0.0, 0.42), vec2(0.060, 0.10)));
        d = min(d, box(q, vec2(0.0, 0.60), vec2(0.038, 0.09)));
        d = min(d, box(q, vec2(0.0, 0.75), vec2(0.022, 0.07)));
        d = min(d, seg(q, vec2(0.0, 0.80), vec2(0.0, 0.995)) - 0.006);
        vec3 glass = vec3(0.20, 0.27, 0.40) + 0.25 * step(0.62, fract(q.y * 60.0)) * step(0.3, fract(q.x * 70.0));
        paint(col, glass, d * ht, soft);
        col = mix(under, col, seen(ht));
    }
    // Everest, 8,849 m.
    float he = 8849.0 * ppm;
    if (seen(he) > 0.0) {
        vec3 under = col;
        vec2 q = vec2(p.x - 810.0, base - p.y) / he;
        float ridge = 1.0 - abs(q.x) * 0.95 - 0.05 * abs(sin(q.x * 17.0)) - 0.02 * abs(sin(q.x * 43.0));
        if (abs(q.x) < 0.02) ridge = max(ridge, 0.98);
        float d = max(q.y - ridge, -q.y) * 0.7;
        vec3 rock = mix(vec3(0.20, 0.22, 0.30), vec3(0.95, 0.97, 1.0), smoothstep(-0.02, 0.02, q.y - 0.70 - 0.05 * sin(q.x * 31.0)));
        paint(col, rock, d * he, soft);
        col = mix(under, col, seen(he));
    }

    // The ground, which is the planet: a circle of Earth's radius at the camera's scale.
    float radius = max(6.371e6 * ppm, 135.0);
    vec2 center = vec2(COL, base + radius);
    float ground = radius < 3000.0 ? length(p - center) - radius : base - p.y + (p.x - COL) * (p.x - COL) / (2.0 * radius);
    float away = smoothstep(5.2, 6.6, view);
    vec3 soil = mix(vec3(0.36, 0.22, 0.13), vec3(0.20, 0.11, 0.06), clamp((p.y - base) / 400.0, 0.0, 1.0));
    soil *= 0.93 + 0.07 * step(0.5, fract(p.x / 170.0 + 0.04 * sin(p.y * 0.03)));
    soil = mix(soil, vec3(0.20, 0.34, 0.24), smoothstep(1.8, 3.0, view));
    vec2 g = (p - center) / 46.0;
    float land = -0.12, grain = 0.6;
    for (int i = 0; i < 4; i++) {
        land += grain * sin(g.x * 1.3 + 1.7 * sin(g.y * 0.9)) * sin(g.y * 1.1 + 1.3 * sin(g.x * 0.7) + 2.0);
        g = mat2(1.6, 1.2, -1.2, 1.6) * g + 3.1;
        grain *= 0.55;
    }
    soil = mix(soil, land > 0.08 ? vec3(0.24, 0.55, 0.30) : vec3(0.10, 0.32, 0.68), away);
    col += vec3(0.3, 0.6, 1.0) * exp(-max(ground, 0.0) / 18.0) * away * 0.6 * step(0.0, ground);
    paint(col, soil, -ground, -1.0 * soft);
    paint(col, soil, ground, soft);

    // The real Moon, at its true height; drawn larger than it is.
    float moonY = base - 3.844e8 * ppm;
    if (wish < 1.0 && moonY > -100.0) moon(col, p - vec2(COL - 96.0, moonY), 78.0, 1.0 - wish, soft);

    // The paper: a stack as tall as it truly is, its width not to scale.
    float n = folds(t), h = 1e-4 * exp2(n);
    float top = base - max(h * ppm, 3.0);
    float half_w = mix(330.0, 85.0, smoothstep(0.0, 9.0, n));
    half_w = mix(half_w, 7.0, smoothstep(4.0, 7.4, view));
    float body = box(p, vec2(COL, (top + base) * 0.5), vec2(half_w, (base - top) * 0.5));
    vec3 paper = vec3(0.97, 0.95, 0.90) - 0.10 * smoothstep(-half_w, half_w, p.x - COL);
    // Leaves: a line each time the thickness halves, as long as they stay apart.
    float leaf = max(base - top, 3.0) / clamp(exp2(floor(n)), 1.0, 32.0);
    if (leaf > 7.0 && n >= 1.0) paper *= 1.0 - 0.22 * cover(abs(fract((p.y - top) / leaf + 0.5) - 0.5) * leaf - 1.5, soft);
    col += vec3(1.0, 0.95, 0.8) * exp(-max(body, 0.0) / 14.0) * 0.20 * space;
    paint(col, paper, body, soft);
    paint(col, vec3(0.25, 0.22, 0.22), abs(body) - 1.2, soft);

    // The half that folds over: it swings from the right onto the left, landing on its fold time.
    for (int i = 0; i < 16; i++) {
        float u = (t - FOLD[i] + (i == 0 ? 0.34 : 0.28)) / (i == 0 ? 0.40 : 0.30);
        if (u <= 0.0 || u >= 1.0) continue;
        float a = 3.14159 * u * u * (3.0 - 2.0 * u);
        vec2 hinge = vec2(COL, base - max(1e-4 * exp2(float(i)) * ppm, 3.0) - 6.0);
        vec2 end = hinge + half_w * vec2(cos(a), -sin(a));
        float d = seg(p, hinge, end) - 9.0;
        paint(col, vec3(0.25, 0.22, 0.22), d - 2.5, soft);
        paint(col, vec3(1.0, 0.98, 0.93), d, soft);
    }

    // The ride: close beside the ant while it climbs, so that the Moon can be seen to come down past it. The
    // pull-back carries the near Moon and stack onto the far ones before the near sky lets go.
    float rideIn = smoothstep(13.45, 14.25, t);
    float back = smoothstep(18.95, 19.75, t);
    float ride = rideIn * (1.0 - back);
    float arrive = smoothstep(16.35, 18.3, t);
    vec2 lune = vec2(195.0, mix(-260.0, 1285.0, arrive));
    vec2 below = vec2(COL - 96.0, base - 3.844e8 * ppm);
    float stackTop = base - max(1e-4 * exp2(folds(t)) * ppm, 3.0);
    if (rideIn > 0.0 && back < 1.0) {
        vec3 near = vec3(0.012, 0.018, 0.045);
        // Stars streaking down, slowing as the climb ends.
        float fast = 1.0 - smoothstep(16.6, 18.3, t);
        float fallen = 2600.0 * (min(t, 16.6) - 14.0) + 1500.0 * arrive;
        float stretch = 46.0 + 240.0 * fast;
        vec2 c = vec2(p.x / 46.0, (p.y - fallen) / stretch);
        vec2 i2 = floor(c), f2 = fract(c) - 0.5;
        float twinkle = step(0.93, hash(i2)) * cover(length(f2 * vec2(46.0, mix(46.0, 14.0, fast))) - 2.4 - 2.0 * hash(i2 + 3.0), soft);
        near += vec3(0.8, 0.85, 1.0) * twinkle * (0.5 + 0.5 * hash(i2 + 7.0));
        col = mix(col, near, rideIn * (1.0 - smoothstep(0.75, 1.0, back)));
        float k = smoothstep(0.0, 0.75, back);
        float there = rideIn * (1.0 - smoothstep(0.92, 1.0, back));
        vec3 drawn = col;
        moon(drawn, p - mix(lune, below, k), mix(140.0, 78.0, k), 1.0, soft);
        // The top of the stack, going down out of the picture.
        float head = mix(1150.0, stackTop, k), foot = mix(3150.0, base, k), wide = mix(150.0, 7.0, k);
        float column = box(p, vec2(mix(640.0, COL, k), 0.5 * (head + foot)), vec2(wide, 0.5 * (foot - head)));
        drawn += vec3(1.0, 0.95, 0.8) * exp(-max(column, 0.0) / 30.0) * 0.18;
        vec3 sheet = vec3(0.97, 0.95, 0.90) - 0.10 * smoothstep(-wide, wide, p.x - mix(640.0, COL, k));
        sheet *= 1.0 - 0.14 * cover(abs(fract((p.y - fallen * step(t, 16.6)) / 90.0) - 0.5) * 90.0 - 2.0, soft) * (1.0 - 0.7 * fast) * (1.0 - back);
        paint(drawn, sheet, column, soft);
        paint(drawn, vec3(0.25, 0.22, 0.22), abs(column) - 1.6, soft);
        col = mix(col, drawn, there);
    }

    // The ant on top of it all, hopping as each fold lands under it.
    float hop = 0.0;
    for (int i = 0; i < 42; i++) {
        float u = (t - FOLD[i]) / 0.3;
        if (u > 0.0 && u < 1.0) hop = sin(3.14159 * u) * 26.0;
    }
    float far = smoothstep(6.6, 8.2, view);
    float size = mix(1.25, 0.70, far);
    size = mix(size, 1.15, smoothstep(16.0, 17.0, t));
    vec2 seat = vec2(COL - 6.0 * size, max(top - hop * (1.0 - far), -500.0));
    // Riding, the ant holds on; the climb shakes it until it is over.
    float shake = 5.0 * sin(t * 37.0) * (1.0 - smoothstep(16.6, 18.0, t));
    if (t > 13.4) seat.y = max(seat.y, 600.0);  // Never up through the counter.
    seat = mix(seat, vec2(628.0, 1155.0 + shake), ride);
    size = mix(size, 2.55, ride);
    // It looks up at what it wants, follows the Moon down past itself, and keeps looking down at it.
    vec2 eyes = seat - vec2(-60.0, 100.0) * size;
    float seen_moon = smoothstep(16.45, 16.75, t);
    vec2 target = mix(below, lune, ride);
    vec2 look = mix(vec2(4.0, -5.0), 7.0 * normalize(target - eyes), seen_moon);
    float up = clamp(-look.y / 5.0, -0.6, 1.0);
    float wave = smoothstep(19.8, 20.15, t);
    col += vec3(1.0, 0.85, 0.6) * exp(-length(p - seat + vec2(0.0, 55.0)) / 45.0) * 0.35 * far * (1.0 - ride);
    ant(col, p - seat, size, up, wave, look, t, soft);

    vec2 v = p / vec2(1080.0, 1920.0) - 0.5;
    col *= 1.0 - 0.30 * dot(v, v) * 2.0;
    col += (hash(fragCoord + fract(t) * 17.0) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
