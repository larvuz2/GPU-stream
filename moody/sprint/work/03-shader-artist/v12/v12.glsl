// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V12, "The last seconds before totality": a total solar eclipse with the camera still, and the Moon's
// lower edge magnified 8 times in a window below it. One world unit is the Sun's radius, and the Moon
// comes down over it. Baily's beads are not painted: they are the parts of the Sun's disk the Moon's
// rough edge does not cover, and their glare is summed from those same parts. The Moon is drawn
// larger and its mountains far taller than life so the beads can be seen. Times are film seconds and
// match `make.py`; the camera and the drawing are positions in the 1080x1920 frame, y down.

const float R = 360.0;                       // the Sun's radius in the frame
const vec2 SUN = vec2(540.0, 720.0);
const vec2 LENS = vec2(540.0, 1290.0);       // center of the magnified window
const vec2 LENS_HALF = vec2(350.0, 140.0);
const float MAG = 8.0;
const float MOON = 1.03;
const float LENS_Y = -0.988;                 // world height at the window's middle

float CY;          // the Moon's center above the Sun's
float DARK;        // how far the sky has come to totality

float h21(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y);
}
float fb(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { s += a * n2(p); p = p * 2.03 + 7.1; a *= 0.5; } return s; }

// The Moon's radius toward the angle `a`, counted from straight down: hills, and two deep valleys.
float limb(float a) {
    vec2 d = vec2(sin(a), -cos(a));
    float h = 0.022 * (n2(d * 45.0 + 3.0) - 0.5) + 0.011 * (n2(d * 110.0 + 9.0) - 0.5) + 0.004 * (n2(d * 300.0) - 0.5);
    h = max(h, -0.008);
    float v1 = (a - 0.021) / 0.011, v2 = (a + 0.058) / 0.010;
    h = mix(h, -0.020, exp(-v1 * v1));
    h = mix(h, -0.0135, exp(-v2 * v2));
    return MOON + h;
}

float moonCenter(float t) {
    const int N = 9;
    float T[N] = float[N](0.0, 2.2, 6.0, 9.6, 11.0, 12.6, 13.4, 14.4, 16.5);
    float Y[N] = float[N](0.13, 0.088, 0.045, 0.025, 0.0170, 0.0130, 0.0090, 0.003, 0.0);
    for (int i = 0; i < N - 1; i++)
        if (t < T[i + 1]) return mix(Y[i], Y[i + 1], clamp((t - T[i]) / (T[i + 1] - T[i]), 0.0, 1.0));
    return Y[N - 1];
}

// The world at `p`, `px` being the size of a frame pixel there.
vec3 sky(vec2 p, float px, bool lens) {
    float r = length(p), th = atan(p.x, -p.y);
    vec2 q = p - vec2(0.0, CY);
    float moonEdge = length(q) - limb(atan(q.x, -q.y));
    float outMoon = smoothstep(-px, px, moonEdge);
    // The window is the view through a solar filter: the Sun, the rock that covers it, and black sky.
    if (lens) {
        float rock = fb(q * 70.0 + 5.0), pit = fb(q * 240.0);
        float lip = exp(min(moonEdge, 0.0) * 180.0);
        vec3 moon_ = vec3(0.028, 0.032, 0.046) * (0.35 + 2.2 * rock * rock + 0.8 * pit) + vec3(0.09, 0.05, 0.025) * lip * smoothstep(1.012, 0.998, r);
        vec3 out_ = vec3(0.0006, 0.0008, 0.0016);
        float mu_ = sqrt(max(1.0 - r * r, 0.0));
        out_ = mix(out_, vec3(3.4, 1.9, 0.7) * (0.45 + 0.75 * sqrt(mu_)) * (0.72 + 0.56 * fb(p * 330.0 + iTime * 0.1)), smoothstep(px, -px, r - 1.0));
        return mix(moon_, out_, outMoon);
    }
    vec3 col = mix(vec3(0.004, 0.007, 0.018), vec3(0.001, 0.0016, 0.006), DARK);
    float st = h21(floor(p * 120.0));
    col += step(0.9985, st) * DARK * 0.5 * (0.5 + 0.5 * sin(iTime * 2.0 + st * 4000.0)) * smoothstep(1.5, 2.2, r);

    // Corona: fine rays, and a few long streamers, drifting outward very slowly.
    float x = max(r - 1.0, 0.0);
    float bend = th + 0.09 * sin(x * 2.2 + th * 3.0);
    vec2 bd = vec2(sin(bend), -cos(bend));
    float wide = fb(bd * 2.6 + vec2(11.0, x * 0.5 - iTime * 0.03));
    float fine = fb(bd * 17.0 + vec2(x * 1.4 - iTime * 0.06, 0.0));
    float rays = 0.25 + 1.7 * wide * wide + 1.1 * fine * fine;
    float long_ = 0.0;
    float at[5] = float[5](1.35, 1.9, -1.15, -2.0, 2.85);
    float wd[5] = float[5](0.26, 0.15, 0.3, 0.13, 0.2);
    for (int i = 0; i < 5; i++) {
        float d = atan(sin(bend - at[i]), cos(bend - at[i]));
        long_ += exp(-pow(d / (wd[i] / (1.0 + x * 1.6)), 2.0));
    }
    float cor = rays * (0.85 * exp(-x * 7.0) + 0.17 / pow(1.0 + x, 3.0)) + long_ * (0.3 + 1.3 * fine) * 0.22 * exp(-x * 1.25);
    col += vec3(0.82, 0.88, 1.0) * cor * pow(DARK, 1.6) * 1.15;

    // Prominences, and the thin red layer above the Sun's surface.
    float prom = 0.0;
    float pa[3] = float[3](0.36, -1.25, 2.2);
    float ps[3] = float[3](0.055, 0.075, 0.095);
    for (int i = 0; i < 3; i++) {
        vec2 c = vec2(sin(pa[i]), -cos(pa[i])) * (1.028 - CY * cos(pa[i]));
        vec2 o = p - c;
        float loop_ = abs(length(o * vec2(1.0, 1.25)) - ps[i] * (0.75 + 0.5 * fb(p * 22.0 + float(i)))) - 0.004 - 0.02 * fb(p * 48.0 - vec2(iTime * 0.04, 0.0));
        prom += smoothstep(0.012, -0.006, loop_) * smoothstep(0.995, 1.01, r) * smoothstep(0.25, 0.75, fb(p * 55.0 + 4.0)) * 1.8;
    }
    col += vec3(2.4, 0.09, 0.22) * prom * smoothstep(0.35, 1.0, DARK);
    col += vec3(1.3, 0.14, 0.22) * smoothstep(1.016, 1.004, r) * smoothstep(0.99, 1.0, r) * smoothstep(0.3, 0.8, DARK) * (0.4 + fb(p * 140.0));

    // The Sun's surface, darker toward its edge.
    float disk = smoothstep(px, -px, r - 1.0);
    float mu = sqrt(max(1.0 - r * r, 0.0));
    float grain = 0.82 + 0.36 * fb(p * 230.0 + iTime * 0.1);
    col = mix(col, vec3(3.4, 1.9, 0.7) * (0.45 + 0.75 * sqrt(mu)) * grain, disk);

    vec3 moon = vec3(0.0015, 0.0018, 0.003) + vec3(0.010, 0.012, 0.018) * pow(fb(q * 3.2 + 5.0), 2.0) * DARK;
    return mix(moon, col, outMoon);
}

// `limb` at the 120 angles `glare` sums over, read off the GPU once: it does not change with time, and
// working it out in every pixel made a frame several times slower.
const float EDGE[120] = float[120](
    1.035991, 1.026058, 1.027373, 1.028798, 1.037075, 1.021999, 1.032155, 1.031252, 1.031310, 1.032543,
    1.030489, 1.026589, 1.021999, 1.037487, 1.043597, 1.038503, 1.029418, 1.031695, 1.023204, 1.030935,
    1.028899, 1.041128, 1.026973, 1.029220, 1.041286, 1.021999, 1.030471, 1.031551, 1.031417, 1.032970,
    1.025072, 1.034936, 1.040145, 1.031173, 1.027297, 1.033458, 1.039001, 1.035085, 1.030065, 1.037945,
    1.032982, 1.026882, 1.029097, 1.031267, 1.025481, 1.023116, 1.018120, 1.017620, 1.020720, 1.026613,
    1.032573, 1.037005, 1.032146, 1.030825, 1.034011, 1.033965, 1.029342, 1.025127, 1.021761, 1.021694,
    1.021675, 1.021590, 1.022115, 1.023732, 1.025399, 1.022789, 1.016075, 1.010414, 1.013066, 1.025359,
    1.036843, 1.038335, 1.034282, 1.040395, 1.040023, 1.037160, 1.033935, 1.034145, 1.035680, 1.028917,
    1.028716, 1.035799, 1.039257, 1.036648, 1.035897, 1.038003, 1.024569, 1.026296, 1.032497, 1.036757,
    1.026424, 1.026513, 1.033101, 1.029210, 1.035525, 1.027974, 1.021999, 1.030324, 1.028835, 1.024291,
    1.021999, 1.028673, 1.027227, 1.023851, 1.033831, 1.032061, 1.038250, 1.037884, 1.028359, 1.024907,
    1.021999, 1.035695, 1.035317, 1.026091, 1.031191, 1.032232, 1.037307, 1.034383, 1.032332, 1.035790);

// The glare of every uncovered part of the Sun, seen from `p`; `core` sets how tight it is.
vec3 glare(vec2 p, float core, float bead) {
    float flux = 0.0, soft = 0.0, hard = 0.0;
    const int N = 120;
    for (int i = 0; i < N; i++) {
        float u = (float(i) + 0.5) / float(N) * 2.0 - 1.0;
        float a = sign(u) * u * u * 1.25;
        float da = max(abs(u), 0.01) * 5.0 / float(N);
        vec2 d = vec2(sin(a), -cos(a));
        float w = clamp(1.0 + CY * cos(a) - EDGE[i], 0.0, 0.08);
        if (w <= 0.0) continue;
        float f = w * da;
        vec2 o = p - d * (1.0 - 0.5 * w);
        float rr = dot(o, o);
        flux += f;
        soft += f / (rr + 0.012);
        hard += f / (rr + core);
    }
    if (flux <= 0.0) return vec3(0.0);
    float level = pow(flux, 0.42);
    return vec3(1.0, 0.78, 0.48) * ((soft / flux * 0.018 + hard / flux * core * 0.55) * level + hard * bead);
}

float box(vec2 p, vec2 half_, float round_) { vec2 d = abs(p) - half_ + round_; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0) - round_; }
float seg(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)); }

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float s = iResolution.x / 1080.0;
    vec2 P = vec2(fragCoord.x, iResolution.y - fragCoord.y) / s;
    CY = moonCenter(iTime);
    DARK = smoothstep(0.034, 0.006, CY);
    float zoom = mix(1.0, 0.68, smoothstep(13.6, 23.5, iTime));   // the camera pulls back through totality
    float px = 1.0 / (R * zoom * s);

    vec2 p = (P - SUN) * vec2(1.0, -1.0) / (R * zoom);
    vec3 col = sky(p, px, false) + glare(p, 0.00012, 0.55);

    // The diamond: a flare where the last valley still shows the Sun.
    float ring = smoothstep(0.026, 0.0165, CY) * smoothstep(0.0098, 0.0125, CY);
    if (ring > 0.0) {
        vec2 o = p - vec2(sin(0.021), -cos(0.021)) * 0.997;
        float d = length(o);
        float spikes = 0.0;
        for (int i = 0; i < 3; i++) {
            float a = 0.22 + float(i) * 1.0472;
            vec2 v = mat2(cos(a), -sin(a), sin(a), cos(a)) * o;
            spikes += exp(-abs(v.y) * 260.0) * exp(-abs(v.x) * 3.2);
        }
        col += vec3(1.0, 0.92, 0.8) * ring * (0.0022 / (d * d + 0.0007) + 0.9 * spikes);
    }

    float open_ = smoothstep(1.6, 2.4, iTime) * (1.0 - smoothstep(13.4, 14.3, iTime));
    if (open_ > 0.0) {
        float zw = 1.0 / (R * MAG);
        vec2 l = P - LENS;
        float inside = box(l, LENS_HALF, 26.0);
        vec2 spot = SUN + vec2(0.0, -LENS_Y) * R;          // where the window looks, on the Sun
        vec2 sh = LENS_HALF / MAG;
        float frame_ = min(abs(box(P - spot, sh, 4.0)),
            min(seg(P, spot + vec2(-sh.x, sh.y), LENS + vec2(-LENS_HALF.x + 8.0, -LENS_HALF.y)),
                seg(P, spot + vec2(sh.x, sh.y), LENS + vec2(LENS_HALF.x - 8.0, -LENS_HALF.y))));
        float line_ = smoothstep(2.6, 0.8, frame_) * step(0.0, inside);
        col = mix(col, vec3(0.45, 0.55, 0.8), line_ * 0.6 * open_);
        if (inside < 1.5) {
            vec2 w = vec2(-l.x * zw, LENS_Y + l.y * zw);      // half a turn: the Moon is the ground
            vec3 near_ = sky(w, zw / s, true) + glare(w, 0.00002, 0.0) * 0.4;
            col = mix(col, near_, smoothstep(1.0, -1.0, inside) * open_);
        }
        col = mix(col, vec3(0.6, 0.7, 0.95), smoothstep(3.0, 1.2, abs(inside)) * 0.8 * open_);
    }

    // A soft darkening behind the closing words.
    col *= 1.0 - 0.45 * smoothstep(1180.0, 1330.0, P.y) * smoothstep(1700.0, 1500.0, P.y) * smoothstep(14.3, 15.3, iTime);
    col = 1.0 - exp(-col * 1.05);
    col = mix(col * 12.92, 1.055 * pow(col, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, col));
    col += (h21(fragCoord + fract(iTime)) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
