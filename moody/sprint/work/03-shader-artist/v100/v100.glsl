// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V100: a Moon that rises as large as a village church, and a pea at arm's length that hides it, low and
// high. The Moon's radius is one constant in every view, and the ring drawn around the low Moon travels up
// and fits the high one. Positions are pixels of the 1080x1920 frame with y down. The views are the child's
// open eye (the sky, the village, the hand with the pea) and the child seen from the front.

#define R 180.0
#define PEA 192.0
#define LOW vec2(540.0, 850.0)
#define HIGH vec2(600.0, 540.0)

float T;

float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float fbm(vec2 p) { return 0.55 * n2(p) + 0.3 * n2(p * 2.1 + 7.0) + 0.15 * n2(p * 4.3 + 3.0); }
vec3 col(int hex) { return srgbToLinear(vec3(float((hex >> 16) & 255), float((hex >> 8) & 255), float(hex & 255)) / 255.0); }
float cover(float d) { return 1.0 - smoothstep(-1.3, 1.3, d); }
void paint(inout vec3 c, vec3 k, float d) { c = mix(c, k, cover(d)); }
float disc(vec2 p, vec2 c, float r) { return length(p - c) - r; }
float box(vec2 p, vec2 c, vec2 h, float r) { vec2 q = abs(p - c) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
float oval(vec2 p, vec2 c, vec2 r) { vec2 q = (p - c) / r; return (length(q) - 1.0) * min(r.x, r.y); }
float cap(vec2 p, vec2 a, vec2 b, float ra, float rb) {
    vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}
float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
// a roof: an isosceles triangle with its tip at `tip`, `half_` wide on each side at `h` below
float roof(vec2 p, vec2 tip, float half_, float h) {
    vec2 q = vec2(abs(p.x - tip.x), p.y - tip.y);
    return max(dot(q, normalize(vec2(h, -half_))), q.y - h);
}
float ease(float a, float b) { return smoothstep(a, b, T); }

// ---- sky, Moon, village -----------------------------------------------------

float tilt() { float u = ease(10.0, 14.2); return u; }

vec3 sky(vec2 p, float u) {
    float y = p.y - 470.0 * u;
    vec3 c = mix(col(0x0a1030), col(0x253a72), smoothstep(-500.0, 900.0, y));
    c = mix(c, col(0x8a4d6e), (1.0 - u * 0.85) * smoothstep(650.0, 1150.0, y));
    vec2 s = p - vec2(0.0, 300.0 * u);
    vec2 cell = floor(s / 62.0);
    float h = hash12(cell + 3.0);
    if (h > 0.72) {
        vec2 at = (cell + 0.2 + 0.6 * vec2(hash12(cell + 11.0), hash12(cell + 29.0))) * 62.0;
        float tw = 0.7 + 0.3 * sin(T * (1.5 + 3.0 * h) + h * 40.0);
        c += col(0xdfe8ff) * cover(length(s - at) - 1.2 - 3.0 * pow(hash12(cell), 6.0)) * tw * (0.3 + 0.7 * u);
    }
    float cl = fbm(vec2(p.x / 260.0 - T * 0.05, y / 70.0));
    c = mix(c, col(0x33305e), smoothstep(0.55, 0.85, cl) * smoothstep(500.0, 900.0, y) * smoothstep(1200.0, 1000.0, y) * 0.6);
    return c;
}

vec2 moonAt() {
    float u = tilt();
    vec2 m = mix(LOW, HIGH, u);
    m.x += 60.0 * sin(3.14159 * u);
    m.y += 14.0 * (1.0 - ease(0.0, 9.0));
    return m;
}

void moon(inout vec3 c, vec2 p) {
    vec2 m = moonAt();
    float u = tilt();
    vec2 q = (p - m) / R;
    float r = length(q);
    vec3 warm = mix(col(0xffc063), col(0xf1f3ff), u);
    c += warm * (0.30 * exp(-max(r - 1.0, 0.0) * 5.0) + 0.14 * exp(-max(r - 1.0, 0.0) * 1.3));
    if (r > 1.02) return;
    float maria = smoothstep(0.44, 0.66, fbm(q * 2.3 + vec2(4.1, 1.7)));
    float pits = fbm(q * 9.0 + 2.0);
    vec3 face = mix(warm * 1.15, mix(col(0xc9793f), col(0xa9b0c8), u), maria * 0.75);
    face *= 0.92 + 0.16 * pits;
    face *= 1.0 - 0.16 * r * r * r;
    paint(c, face, (r - 1.0) * R);
}

void house(inout vec3 c, vec2 p, float x, float base, float w, float h, float seed) {
    vec3 wall = mix(col(0x171b3a), col(0x2a2b55), hash12(vec2(seed, 1.0)));
    paint(c, col(0x0d1028), box(p, vec2(x + w * 0.28, base - h - w * 0.55), vec2(10, 34), 2.0));
    paint(c, wall, box(p, vec2(x, base - h * 0.5 + 40.0), vec2(w * 0.5, h * 0.5 + 40.0), 2.0));
    float top = roof(p, vec2(x, base - h - w * 0.55), w * 0.62, w * 0.55);
    paint(c, col(0x0d1028), top);
    c += col(0xffb160) * 0.22 * cover(top) * cover(-top - 4.0);
    for (int i = 0; i < 2; i++) {
        float lit = hash12(vec2(seed, 7.0 + float(i)));
        if (lit < 0.45) continue;
        vec2 at = vec2(x + (float(i) - 0.5) * w * 0.45, base - h * 0.55);
        float d = box(p, at, vec2(w * 0.09, w * 0.11), 3.0);
        c += col(0xffa640) * 0.16 * exp(-max(d, 0.0) / 14.0);
        paint(c, col(0xffcf7a), d);
        paint(c, col(0x171b3a), min(box(p, at, vec2(1.6, w * 0.11), 0.0), box(p, at, vec2(w * 0.09, 1.6), 0.0)));
    }
}

void village(inout vec3 c, vec2 p, float u) {
    p.y -= 520.0 * u;
    // the village is far off, so that the low Moon is as large as its church
    p = (p - vec2(540, 1120)) / 0.76 + vec2(540, 1120);
    // far hills
    paint(c, col(0x1c2150), 1105.0 + 45.0 * sin(p.x / 190.0 + 1.0) + 20.0 * sin(p.x / 67.0) - p.y);
    // the church: a tower with a spire and clock, and the nave beside it
    vec3 stone = col(0x141734);
    paint(c, stone, box(p, vec2(385, 1085), vec2(55, 175), 3.0));
    float spire = roof(p, vec2(385, 735), 66.0, 180.0);
    paint(c, col(0x0b0e24), spire);
    paint(c, col(0x0b0e24), min(box(p, vec2(385, 718), vec2(3, 24), 1.0), box(p, vec2(385, 708), vec2(13, 3), 1.0)));
    c += col(0xffb160) * 0.25 * cover(spire) * cover(-spire - 5.0) * step(385.0, p.x);
    paint(c, col(0xffd58a), disc(p, vec2(385, 955), 22.0));
    paint(c, stone, min(cap(p, vec2(385, 955), vec2(385, 940), 2.0, 2.0), cap(p, vec2(385, 955), vec2(395, 960), 2.0, 2.0)));
    paint(c, stone, box(p, vec2(505, 1170), vec2(95, 85), 3.0));
    paint(c, col(0x0b0e24), roof(p, vec2(505, 1025), 112.0, 65.0));
    for (int i = 0; i < 3; i++) paint(c, col(0xffbe66) * 0.8, min(box(p, vec2(455.0 + 48.0 * float(i), 1140), vec2(9, 22), 2.0), disc(p, vec2(455.0 + 48.0 * float(i), 1118), 9.0)));
    house(c, p, -55.0, 1205.0, 135.0, 70.0, 6.0);
    house(c, p, -185.0, 1195.0, 130.0, 85.0, 7.0);
    house(c, p, 1140.0, 1215.0, 135.0, 66.0, 8.0);
    house(c, p, 1275.0, 1200.0, 140.0, 80.0, 9.0);
    house(c, p, 90.0, 1200.0, 140.0, 80.0, 1.0);
    house(c, p, 235.0, 1215.0, 120.0, 62.0, 2.0);
    house(c, p, 690.0, 1190.0, 130.0, 75.0, 3.0);
    house(c, p, 830.0, 1220.0, 150.0, 70.0, 4.0);
    house(c, p, 1000.0, 1195.0, 140.0, 95.0, 5.0);
    paint(c, col(0x0c0f26), 1232.0 + 14.0 * sin(p.x / 140.0) - p.y);
    for (int i = -2; i < 12; i++) {
        float fi = float(i);
        vec2 at = vec2(fi * 138.0 + 40.0 * hash12(vec2(fi, 2.0)), 1350.0 + 120.0 * hash12(vec2(fi, 5.0)));
        house(c, p, at.x, at.y, 110.0 + 50.0 * hash12(vec2(fi, 8.0)), 55.0, 20.0 + fi);
    }
    paint(c, col(0x070919), 1560.0 + 30.0 * sin(p.x / 90.0) - p.y);
}

void pea(inout vec3 c, vec2 p, vec2 at, float r, vec3 light) {
    vec2 q = (p - at) / r;
    float d = (length(q) - 1.0) * r;
    if (d > 2.0) return;
    float z = sqrt(max(1.0 - dot(q, q), 0.0));
    vec3 n = vec3(q.x, q.y, z);
    float back = pow(1.0 - z, 3.0);
    float lamp = max(dot(n, normalize(vec3(-0.55, -0.25, 0.55))), 0.0);
    vec3 k = col(0x2f5a2c) * 0.55 + col(0x74b33a) * 0.55 * lamp;
    k *= 0.9 + 0.2 * fbm(q * 5.0);
    k += light * back * 0.75;
    k += vec3(0.5) * pow(max(dot(n, normalize(vec3(-0.45, -0.5, 0.74))), 0.0), 40.0);
    paint(c, k, d);
}

// A bat that crosses the low Moon while the ring is drawn.
void bat(inout vec3 c, vec2 p) {
    if (T < 8.7 || T > 10.3) return;
    float u = (T - 8.7) / 1.6;
    vec2 q = p - vec2(mix(1180.0, -100.0, u), 800.0 - 190.0 * u + 26.0 * sin(u * 17.0));
    float flap = sin(T * 24.0);
    q.x = abs(q.x);
    float wing = cap(q, vec2(8, 0), vec2(48, -20.0 * flap), 13.0, 9.0);
    wing = min(wing, cap(q, vec2(48, -20.0 * flap), vec2(92, 8.0 - 34.0 * flap), 9.0, 1.0));
    float body = min(oval(q, vec2(0, 4), vec2(13, 22)), cap(q, vec2(6, -14), vec2(11, -28), 5.0, 1.0));
    paint(c, col(0x0b0d22), min(wing, body));
}

// The roofs below the child's window and the sill, with the bowl the pea came from.
void sill(inout vec3 c, vec2 p, float u) {
    p.y -= 260.0 * u;
    house(c, p, 130.0, 1560.0, 300.0, 100.0, 41.0);
    house(c, p, 600.0, 1600.0, 260.0, 80.0, 43.0);
    house(c, p, 990.0, 1540.0, 320.0, 110.0, 44.0);
    paint(c, col(0x4a3050), box(p, vec2(540, 1800), vec2(700, 130), 6.0));
    paint(c, col(0x8a5a68), box(p, vec2(540, 1672), vec2(700, 7), 2.0));
    paint(c, col(0x1a1430), box(p, vec2(540, 1980), vec2(700, 180), 0.0));
    for (int i = 0; i < 7; i++) {
        float fi = float(i);
        pea(c, p, vec2(160.0 + 34.0 * fi, 1650.0 - 16.0 * hash12(vec2(fi, 4.0))), 24.0, col(0xffc063));
    }
    float bowl = max(oval(p, vec2(262, 1656), vec2(150, 90)), 1656.0 - p.y);
    paint(c, mix(col(0x2f5f86), col(0x7fb0d0), smoothstep(380.0, 150.0, p.x)), bowl);
    paint(c, col(0xbfdcec), box(p, vec2(262, 1658), vec2(152, 7), 6.0));
}

// The dashed ring: drawn round the low Moon, left over the roofs, then carried up to the high Moon.
void ring(inout vec3 c, vec2 p) {
    if (T < 8.0 || T > 24.6) return;
    float draw = ease(8.0, 9.2);
    float go = ease(14.9, 16.9);
    vec2 left = LOW + vec2(0.0, 520.0 * tilt());
    vec2 at = mix(left, moonAt(), go);
    vec2 q = p - at;
    float a = atan(q.x, -q.y) / 6.28318 + 0.5;
    float d = abs(length(q) - R - 16.0) - 6.0;
    float dash = smoothstep(0.30, 0.34, abs(fract(a * 30.0 + go * 3.0) - 0.5));
    float fit = max(sin(clamp((T - 16.9) * 3.5, 0.0, 3.14159)), 0.0);
    float shown = step(a, draw);
    c += col(0xb6f36a) * (0.10 + 0.5 * fit) * exp(-max(d, 0.0) / 9.0) * shown;
    paint(c, col(0xd7ff9a), d + 30.0 * dash + 100.0 * (1.0 - shown));
}

// ---- the pea and the hand that holds it, seen through the child's open eye ----

vec3 skinTone(float light) { return mix(col(0x4a2a3a), col(0xd98a5e), light); }

void limb(inout vec3 c, vec2 p, float d, vec2 toward, vec2 centre, float base) {
    float rim = smoothstep(-30.0, 0.0, d) * clamp(dot(normalize(p - centre), toward) * 0.5 + 0.5, 0.0, 1.0);
    vec3 k = skinTone(base + 0.55 * rim) + col(0xffb870) * 0.25 * rim * rim;
    c *= 1.0 - 0.3 * exp(-max(d, 0.0) / 5.0) * step(0.0, d);
    paint(c, k, d);
}

// Thumb and forefinger pinch the pea from below; the arm leaves by the lower right corner.
void hand(inout vec3 c, vec2 p, vec2 at) {
    vec2 h = p - at;
    float arm = cap(h, vec2(190, 520), vec2(520, 1200), 92.0, 150.0);
    paint(c, col(0x33285a) + col(0xffb870) * 0.10 * smoothstep(-40.0, 0.0, arm) * step(h.x, 330.0), arm);
    float palm = smin(cap(h, vec2(120, 370), vec2(200, 530), 105.0, 88.0), cap(h, vec2(-20, 390), vec2(130, 440), 70.0, 90.0), 50.0);
    // the three fingers curled into the palm
    for (int i = 2; i >= 0; i--) {
        float fi = float(i);
        float curl = cap(h, vec2(180.0 + 34.0 * fi, 330.0 + 70.0 * fi), vec2(60.0 + 40.0 * fi, 330.0 + 74.0 * fi), 46.0, 40.0);
        limb(c, p, curl, vec2(-0.3, -1.0), at + vec2(120.0 + 30.0 * fi, 350.0 + 70.0 * fi), 0.16 - 0.03 * fi);
    }
    limb(c, p, palm, vec2(-0.6, -0.8), at + vec2(110, 420), 0.18);
    limb(c, p, smin(cap(h, vec2(215, 370), vec2(268, 232), 66.0, 52.0), cap(h, vec2(268, 232), vec2(176, 192), 52.0, 36.0), 18.0), vec2(-0.2, -1.0), at + vec2(230, 270), 0.14);
    float fore = smin(cap(h, vec2(195, 360), vec2(215, 190), 74.0, 58.0), cap(h, vec2(215, 190), vec2(112, 162), 58.0, 42.0), 20.0);
    limb(c, p, fore, vec2(-0.2, -1.0), at + vec2(185, 240), 0.24);
    float thumb = smin(cap(h, vec2(10, 440), vec2(-70, 305), 84.0, 62.0), cap(h, vec2(-70, 305), vec2(-28, 228), 62.0, 45.0), 20.0);
    limb(c, p, thumb, vec2(-0.9, -0.5), at + vec2(-20, 300), 0.28);
    paint(c, col(0xe9a98c), oval(h, vec2(-40, 228), vec2(20, 30)) + 2.0);
    float crease = min(cap(h, vec2(-92, 300), vec2(-52, 318), 3.0, 1.0), cap(h, vec2(-86, 316), vec2(-56, 331), 2.0, 1.0));
    crease = min(crease, min(cap(h, vec2(196, 168), vec2(206, 208), 3.0, 1.0), cap(h, vec2(182, 166), vec2(190, 200), 2.0, 1.0)));
    crease = min(crease, cap(h, vec2(40, 370), vec2(130, 340), 3.0, 1.0));
    paint(c, col(0x5a3038), crease);
}

vec2 peaAt() {
    vec2 m = moonAt();
    vec2 away = vec2(900.0, 1900.0);
    vec2 at;
    if (T < 7.0) {
        at = mix(m + vec2(190, 170), m, ease(0.1, 1.15));
        at += vec2(170, 100) * (ease(2.7, 3.1) - ease(3.35, 3.8));
    } else if (T < 10.0) {
        at = mix(m, away, ease(7.8, 8.4));
    } else {
        at = mix(away, m + vec2(250, 260), ease(17.4, 18.4));
        at = mix(at, m, ease(18.7, 19.6));
        // a last peek: aside and back, so the Moon is seen to be under it
        at += vec2(210, 120) * (ease(21.9, 22.4) - ease(23.0, 23.5));
    }
    return at + vec2(sin(T * 2.3) * 3.0, sin(T * 3.1) * 3.0);
}

// What the eye believes, as a thought: a big Moon low down and a little one high up.
void thought(inout vec3 c, vec2 p) {
    float on = ease(11.6, 12.1) - ease(15.0, 15.4);
    if (on <= 0.0) return;
    vec2 q = (p - vec2(255, 830)) / mix(0.6, 1.0, on) + vec2(255, 830);
    float cloud = box(q, vec2(255, 830), vec2(185, 150), 90.0);
    for (int i = 0; i < 10; i++) {
        float a = 0.628 * float(i);
        cloud = min(cloud, disc(q, vec2(255, 830) + vec2(165, 128) * vec2(cos(a), sin(a)), 52.0));
    }
    cloud = min(cloud, min(disc(p, vec2(135, 1050), 24.0), disc(p, vec2(95, 1100), 14.0)));
    vec3 k = col(0xf4eee2);
    float inside = cover(cloud);
    paint(k, col(0x26305e), box(q, vec2(255, 832), vec2(170, 122), 26.0));
    paint(k, col(0xffc063), disc(q, vec2(180, 866), 66.0));
    paint(k, col(0xf1f3ff), disc(q, vec2(362, 752), 19.0));
    paint(k, col(0x0d1028), max(924.0 - q.y + 12.0 * sin(q.x / 30.0), max(abs(q.x - 255.0) - 170.0, q.y - 954.0)));
    paint(k, col(0x0d1028), min(roof(q, vec2(150, 862), 26.0, 60.0), box(q, vec2(150, 935), vec2(17, 19), 1.0)));
    c = mix(c, k, inside * on);
}

vec3 eyeView(vec2 p) {
    float u = tilt();
    vec3 c = sky(p, u);
    moon(c, p);
    village(c, p, u);
    sill(c, p, u);
    thought(c, p);
    ring(c, p);
    bat(c, p);
    vec2 at = peaAt();
    if (at.y < 1750.0) {
        hand(c, p, at);
        pea(c, p, at, PEA, mix(col(0xffc063), col(0xdfe6ff), u));
    }
    return c;
}

// ---- the child --------------------------------------------------------------

void eye(inout vec3 c, vec2 p, vec2 at, float open, vec2 look) {
    vec2 q = p - at;
    if (open < 0.15) {
        float lid = max(abs(length(q - vec2(0, -20)) - 34.0) - 5.5, -q.y);
        paint(c, col(0x3a1e22), lid);
        for (int i = -1; i <= 1; i++) {
            vec2 root = vec2(0, -20) + 36.0 * vec2(sin(0.5 * float(i)), cos(0.5 * float(i)));
            paint(c, col(0x3a1e22), cap(q, root, root + 13.0 * vec2(sin(0.8 * float(i)), cos(0.8 * float(i))), 3.5, 1.5));
        }
        return;
    }
    float white = oval(q, vec2(0), vec2(36, 30.0 * open));
    paint(c, col(0xf4e9e0), white);
    float iris = max(disc(q, look, 21.0), white + 2.0);
    paint(c, col(0x6a3d22), iris);
    paint(c, col(0x140b10), max(disc(q, look, 11.0), white + 2.0));
    paint(c, col(0xffffff), max(disc(q, look + vec2(-7, -8), 6.0), white + 2.0));
    float upper = max(abs(white) - 3.5, q.y + 4.0);
    paint(c, col(0x3a1e22), upper);
}

// The child at the window of an attic, seen from where the Moon is, so the moonlight is on the face.
vec3 childView(vec2 p) {
    // the lamp-lit attic behind the child: boards, a shelf with a jar and books, and a paper moon on a thread
    vec3 c = mix(col(0x4a2a30), col(0x8a5238), exp(-length(p - vec2(900, 560)) / 420.0));
    c *= 0.9 + 0.1 * smoothstep(2.0, 8.0, abs(fract(p.x / 130.0) - 0.5) * 130.0);
    c += col(0xffb060) * 0.22 * exp(-length(p - vec2(930, 560)) / 130.0);
    paint(c, col(0x2c1822), box(p, vec2(930, 760), vec2(180, 12), 3.0));
    paint(c, col(0x3f6f6a), box(p, vec2(850, 705), vec2(17, 44), 3.0));
    paint(c, col(0xb04848), box(p, vec2(888, 712), vec2(16, 37), 3.0));
    paint(c, col(0xd9a54a), box(p, vec2(920, 701), vec2(13, 48), 3.0));
    paint(c, col(0x5a3a40), disc(p, vec2(930, 525), 14.0));
    paint(c, col(0xffd58a), max(disc(p, vec2(930, 562), 46.0), -disc(p, vec2(950, 548), 42.0)) + 100.0 * step(p.y, 500.0));
    float sway = 16.0 * sin(T * 1.3);
    vec2 toy = vec2(955.0 + sway, 990.0);
    paint(c, col(0x2c1822), cap(p, vec2(955, 772), toy, 2.0, 2.0));
    paint(c, col(0xf2c46a), disc(p, toy, 34.0));
    paint(c, col(0xc9893f), min(disc(p, toy + vec2(-8, -6), 8.0), disc(p, toy + vec2(12, 10), 6.0)));
    // the house wall around the window, in the Moon's light
    float hole = min(box(p, vec2(540, 1150), vec2(495, 570), 20.0), oval(p, vec2(540, 600), vec2(495, 330)));
    vec2 brick = vec2(p.x / 150.0 + 0.5 * mod(floor(p.y / 66.0), 2.0), p.y / 66.0);
    vec3 wall = mix(col(0x1b2048), col(0x333a6e), hash12(floor(brick) + 5.0));
    wall *= 0.75 + 0.25 * step(0.05, fract(brick.x)) * step(0.1, fract(brick.y));
    wall += col(0xffc063) * 0.07 * smoothstep(1400.0, 200.0, p.y);
    c = mix(c, wall, cover(-hole));
    paint(c, col(0x6e4660), abs(hole) - 17.0);
    c += col(0xffc063) * 0.18 * cover(abs(hole + 12.0) - 3.0) * step(p.x, 540.0);

    float breath = 4.0 * sin(T * 2.2);
    float eat = ease(25.3, 26.2);
    float eaten = step(26.25, T);
    float chew = eaten * max(sin((T - 26.25) * 13.0), 0.0) * (1.0 - ease(27.4, 27.9));
    float happy = ease(27.3, 27.9);
    float tiltHead = -0.05 + 0.04 * sin(T * 0.9) + 0.07 * happy;
    vec2 neck = vec2(430, 1080.0 + breath);
    vec2 q = p - neck;
    q = mat2(cos(tiltHead), -sin(tiltHead), sin(tiltHead), cos(tiltHead)) * q + neck;

    // pajamas and neck
    float body = smin(oval(p, vec2(430, 1430.0 + breath), vec2(300, 330)), box(p, vec2(430, 1760), vec2(320, 330), 60.0), 80.0);
    paint(c, col(0x33285a), body);
    for (int i = 0; i < 9; i++) {
        vec2 st = vec2(200.0 + 61.0 * float(i % 5) + 30.0 * float(i / 5), 1270.0 + 120.0 * float(i / 5) + breath);
        paint(c, col(0x7d6bb5), max(disc(p, st, 8.0), body + 8.0));
    }
    c += col(0xffb870) * 0.10 * cover(body) * smoothstep(-45.0, 0.0, body) * smoothstep(600.0, 300.0, p.x);
    paint(c, col(0xa8604c), cap(p, vec2(430, 1000), vec2(430, 1125.0 + breath), 66.0, 74.0));
    paint(c, col(0xd8d2f0), max(oval(p, vec2(430, 1128.0 + breath), vec2(108, 40)), -oval(p, vec2(430, 1108.0 + breath), vec2(78, 28))));

    // head
    float hairBack = oval(q, vec2(430, 760), vec2(275, 285));
    paint(c, col(0x3b2030), hairBack);
    float ears = min(oval(q, vec2(196, 855), vec2(38, 52)), oval(q, vec2(664, 855), vec2(38, 52)));
    paint(c, col(0xc97a62), ears);
    float face = smin(oval(q, vec2(430, 815), vec2(232, 245)), oval(q, vec2(430, 930.0 + 5.0 * chew), vec2(160, 140)), 60.0);
    float lit = clamp(1.15 - length(q - vec2(350, 730)) / 420.0, 0.0, 1.0);
    vec3 skin = mix(col(0xa65f52), col(0xf2b183), lit);
    paint(c, skin, face);
    c = mix(c, col(0xd4675c), cover(face) * 0.35 * (exp(-pow(length((q - vec2(285, 915)) / vec2(62, 40)), 2.0)) + exp(-pow(length((q - vec2(575, 915)) / vec2(62, 40)), 2.0))));
    paint(c, skin * 1.08, oval(q, vec2(600, 930), vec2(34, 26)) + 100.0 * (1.0 - chew));

    // the eyes: the left one shut to aim, until the pea is eaten
    float blink = 1.0 - max(sin(clamp((T - 6.1) * 14.0, 0.0, 3.14159)), 0.0) - max(sin(clamp((T - 28.9) * 14.0, 0.0, 3.14159)), 0.0);
    vec2 look = mix(vec2(12, 3), vec2(0, 0), happy);
    eye(c, q, vec2(335, 830), eaten > 0.5 ? blink : 0.0, look);
    eye(c, q, vec2(525, 830), blink, look);
    float brows = min(cap(q, vec2(292, 778.0 - 8.0 * happy), vec2(378, 772.0 - 14.0 * happy + 10.0 * (1.0 - eaten)), 9.0, 7.0),
                      cap(q, vec2(482, 768.0 - 14.0 * happy), vec2(568, 774.0 - 8.0 * happy), 7.0, 9.0));
    paint(c, col(0x3b2030), brows);
    paint(c, col(0xb3685a), cap(q, vec2(432, 872), vec2(440, 903), 11.0, 19.0));
    // mouth: a smile, open for the pea, chewing, then a grin
    float open = smoothstep(25.6, 25.95, T) - smoothstep(26.2, 26.3, T);
    if (open > 0.05) {
        paint(c, col(0x4a1420), oval(q, vec2(435, 968), vec2(46, 48.0 * open)));
    } else {
        float w = 62.0 + 26.0 * happy - 20.0 * chew;
        float smile = max(abs(length(q - vec2(432, 880.0 - 10.0 * happy)) - 92.0) - 7.0, max(942.0 - q.y, abs(q.x - 432.0) - w));
        float grin = max(disc(q, vec2(432, 880), 100.0), 950.0 - q.y);
        if (happy > 0.5) { paint(c, col(0x4a1420), grin); paint(c, col(0xfff4ea), max(grin + 4.0, q.y - 966.0)); }
        else paint(c, col(0x8a3440), smile);
    }
    // fringe and the red night cap
    float fringe = max(oval(q, vec2(430, 650), vec2(250, 130)), -oval(q, vec2(470, 790), vec2(205, 110)));
    fringe = min(fringe, cap(q, vec2(230, 650), vec2(205, 800), 34.0, 6.0));
    fringe = min(fringe, cap(q, vec2(630, 650), vec2(660, 790), 34.0, 6.0));
    paint(c, col(0x4a2836), fringe);
    float hat = max(oval(q, vec2(430, 640), vec2(262, 190)), q.y - 640.0);
    float tip = smin(cap(q, vec2(330, 520), vec2(190, 455), 95.0, 45.0), cap(q, vec2(190, 455), vec2(95, 590.0 + 9.0 * sin(T * 1.7)), 45.0, 18.0), 25.0);
    hat = smin(hat, tip, 30.0);
    // a striped nightcap with a tassel
    vec3 wool = mix(col(0x8c1f34), col(0xe04a4a), clamp(1.0 - length(q - vec2(400, 520)) / 280.0, 0.0, 1.0));
    float stripe = smoothstep(0.22, 0.27, abs(fract((q.y + 0.18 * q.x) / 70.0) - 0.5));
    paint(c, mix(wool, wool * 0.45, stripe), hat);
    paint(c, col(0x6d1a30), box(q, vec2(430, 640), vec2(256, 22), 20.0));
    for (int i = -2; i <= 2; i++) paint(c, col(0xf2c46a), cap(q, vec2(95.0, 600.0 + 9.0 * sin(T * 1.7)), vec2(95.0 + 13.0 * float(i), 672.0 + 9.0 * sin(T * 1.7)), 9.0, 3.0));

    // the arm held out toward us, the pea in a pinch; later the pea goes to the mouth
    vec2 reach = vec2(805, 925.0 + 6.0 * sin(T * 2.2 + 1.0));
    reach = mix(reach + vec2(90, 320) * (1.0 - ease(4.0, 4.9)), vec2(510, 1035), eat);
    reach = mix(reach, vec2(700, 1420), ease(26.3, 27.1));
    vec2 elbow = mix(vec2(735, 1300), vec2(760, 1330), eat);
    float sleeve = smin(cap(p, vec2(610, 1290.0 + breath), elbow, 90.0, 76.0), cap(p, elbow, reach + vec2(40, 150), 76.0, 62.0), 20.0);
    paint(c, col(0x453676) + col(0xffb870) * 0.08 * smoothstep(-35.0, 0.0, sleeve), sleeve);
    vec2 g = p - reach;
    float palm = cap(g, vec2(35, 75), vec2(40, 140), 62.0, 52.0);
    for (int i = 2; i >= 0; i--) {
        float fi = float(i);
        limb(c, p, cap(g, vec2(78.0 + 6.0 * fi, 45.0 + 36.0 * fi), vec2(22.0 + 16.0 * fi, 52.0 + 38.0 * fi), 23.0, 20.0), vec2(-0.3, -1.0), reach + vec2(50, 60.0 + 37.0 * fi), 0.6);
    }
    limb(c, p, palm, vec2(-0.8, -0.6), reach + vec2(40, 100), 0.6);
    limb(c, p, smin(cap(g, vec2(70, 80), vec2(72, -14), 34.0, 27.0), cap(g, vec2(72, -14), vec2(30, -30), 27.0, 20.0), 8.0), vec2(-0.3, -1.0), reach + vec2(50, 20), 0.68);
    limb(c, p, smin(cap(g, vec2(10, 120), vec2(-46, 56), 40.0, 31.0), cap(g, vec2(-46, 56), vec2(-20, 24), 31.0, 21.0), 8.0), vec2(-1.0, -0.3), reach + vec2(-10, 80), 0.7);
    if (eaten < 0.5) pea(c, p, reach, 38.0, col(0xffc063));

    // the sill the child leans on
    paint(c, col(0x4a3050), box(p, vec2(540, 1640), vec2(600, 50), 6.0));
    paint(c, col(0x6e4660), box(p, vec2(540, 1596), vec2(600, 9), 2.0));
    paint(c, col(0x1a1430), box(p, vec2(540, 1900), vec2(600, 212), 0.0));
    for (int i = 0; i < 5; i++) {
        float fi = float(i);
        pea(c, p, vec2(130.0 + 34.0 * fi, 1578.0 - 14.0 * hash12(vec2(fi, 9.0))), 23.0, col(0xffc063));
    }
    float bowl = max(oval(p, vec2(200, 1584), vec2(115, 70)), 1584.0 - p.y);
    paint(c, mix(col(0x2f5f86), col(0x7fb0d0), smoothstep(300.0, 110.0, p.x)), bowl);
    paint(c, col(0xbfdcec), box(p, vec2(200, 1586), vec2(117, 6), 5.0));
    return c;
}

// The child from the side, to show how: the arm long and straight, one eye shut, and the pea at its far end,
// on the line from the open eye to the Moon.
vec3 aimView(vec2 p) {
    vec3 c = sky(p, 0.0);
    vec2 moonCentre = vec2(850.0, 500.0);
    moon(c, p - moonCentre + moonAt());
    village(c, p - vec2(300.0, 290.0), 0.0);
    float breath = 3.0 * sin(T * 2.2);
    vec2 eyeOpen = vec2(318.0, 830.0 + breath);
    float up = ease(4.0, 5.1);
    vec2 shoulder = vec2(285.0, 1180.0 + breath);
    vec2 aim = normalize(moonCentre - eyeOpen);
    vec2 tip = eyeOpen + aim * 455.0;
    vec2 hold = tip + vec2(-12, 52);
    vec2 hand_ = shoulder + mix(vec2(90, 330), hold - shoulder, up);
    vec2 pea_ = hand_ + vec2(12, -52);

    // the sight line, from the eye through the pea to the Moon
    float along = clamp(dot(p - eyeOpen, aim), 45.0, distance(eyeOpen, moonCentre) - R - 14.0);
    float line = length(p - eyeOpen - aim * along) - 4.0;
    float dots = step(0.5, fract((along - T * 60.0) / 30.0));
    float drawn = step(along, mix(0.0, 700.0, ease(5.3, 6.3)));
    c = mix(c, col(0xd7ff9a), cover(line) * dots * drawn);

    // body, neck, and head turned toward the Moon
    float body = smin(oval(p, vec2(215.0, 1330.0 + breath), vec2(165, 300)), box(p, vec2(205, 1700), vec2(190, 260), 60.0), 70.0);
    paint(c, col(0x453676), body);
    c += col(0xffb870) * 0.14 * cover(body) * smoothstep(-45.0, 0.0, body) * smoothstep(200.0, 330.0, p.x);
    paint(c, col(0xb3685a), cap(p, vec2(220.0, 925.0), vec2(215, 1100.0 + breath), 46.0, 52.0));
    // the head, drawn raised so that the straight arm passes under the chin
    vec2 q = p - vec2(0.0, breath - 95.0);
    paint(c, col(0x3b2030), oval(q, vec2(200, 925), vec2(158, 162)));
    float face = smin(oval(q, vec2(235, 940), vec2(132, 142)), disc(q, vec2(375, 968), 20.0), 24.0);
    paint(c, mix(col(0xa65f52), col(0xf2b183), clamp(1.2 - length(q - vec2(340, 880)) / 270.0, 0.0, 1.0)), face);
    paint(c, col(0xc97a62), oval(q, vec2(118, 960), vec2(25, 36)));
    float lid = max(abs(length(q - vec2(236, 907)) - 24.0) - 4.5, 926.0 - q.y);
    paint(c, col(0x3a1e22), lid);
    eye(c, p, eyeOpen + vec2(8, 0), 0.62, vec2(11, -8));
    paint(c, col(0x3b2030), min(cap(q, vec2(206, 888), vec2(262, 884), 7.0, 6.0), cap(q, vec2(298, 877), vec2(350, 868), 6.0, 7.0)));
    paint(c, col(0x8a3440), cap(q, vec2(292, 1020), vec2(340, 1010), 6.0, 4.0));
    float hat = max(oval(q, vec2(205, 850), vec2(165, 120)), q.y - 848.0 + 0.1 * (q.x - 205.0));
    hat = smin(hat, smin(cap(q, vec2(130, 790), vec2(55, 800), 60.0, 30.0), cap(q, vec2(55, 800), vec2(45, 905), 30.0, 12.0), 18.0), 20.0);
    float stripe = smoothstep(0.22, 0.27, abs(fract((q.y + 0.3 * q.x) / 52.0) - 0.5));
    paint(c, mix(col(0xd84545), col(0x6d1a30), stripe), hat);
    paint(c, col(0xf2c46a), disc(q, vec2(45, 920), 20.0));

    // the straight arm, the pinch, and the pea
    float sleeve = cap(p, shoulder, mix(shoulder, hand_, 0.86), 58.0, 34.0);
    paint(c, col(0x55428c) + col(0xffb870) * 0.12 * smoothstep(-30.0, 0.0, sleeve), sleeve);
    vec2 g = p - hand_;
    limb(c, p, cap(g, vec2(-48, 30), vec2(-2, 4), 32.0, 30.0), vec2(0.3, -1.0), hand_, 0.6);
    limb(c, p, smin(cap(g, vec2(-12, -6), vec2(-20, -55), 17.0, 14.0), cap(g, vec2(-20, -55), vec2(0, -74), 14.0, 10.0), 6.0), vec2(0.3, -1.0), hand_, 0.66);
    limb(c, p, smin(cap(g, vec2(4, 10), vec2(36, -20), 19.0, 15.0), cap(g, vec2(36, -20), vec2(28, -44), 15.0, 11.0), 6.0), vec2(0.3, -1.0), hand_, 0.7);
    pea(c, p, pea_, 27.0, col(0xffc063));
    return c;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = vec2(fragCoord.x / iResolution.x * 1080.0, (1.0 - fragCoord.y / iResolution.y) * 1920.0);
    T = iTime;
    bool child = (T >= 4.0 && T < 7.6) || T >= 24.6;
    vec3 c;
    if (T >= 4.0 && T < 7.6) {
        float z = 1.0 - 0.04 * ease(4.0, 7.6);
        c = aimView((p - vec2(520, 850)) * z + vec2(520, 850));
    } else if (child) {
        // a slow push toward the face
        float z = 1.0 - 0.06 * ease(24.6, 30.0);
        c = childView((p - vec2(520, 900)) * z + vec2(520, 900));
    } else {
        c = eyeView(p);
    }
    vec2 v = (p - vec2(540, 900)) / 1500.0;
    c *= 1.0 - 0.3 * dot(v, v);
    fragColor = vec4(linearToSrgb(c / (1.0 + 0.08 * c) * 1.04), 1.0);
}
