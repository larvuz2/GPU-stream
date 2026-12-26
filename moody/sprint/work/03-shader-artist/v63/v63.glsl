// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V63, "Thinner than paper". Three pictures in one film:
//   1. Saturn and its rings, ray cast to their true radii (1 unit = the equatorial radius, 60,268 km),
//      with 22 Earths laid across them, while the camera swings down to their edge;
//   2. a zoom into the edge, a cross-section in meters, down to a slab 10 m thick beside a house;
//   3. a model of the rings in paper 0.1 mm thick, 2.8 km across, laid over a town seen from above.
// Times are film seconds and match `make.py`. Positions are pixels of the 1080x1920 frame, y down.

#define PI 3.14159265
const float KM = 60268.0;                    // kilometers in a unit
const float RIM = 2.326;                     // the F ring's radius
const float S0 = 224.0;                      // frame pixels a unit when the whole system is in view
const vec2 MID = vec2(540.0, 860.0);
const float AIM = -2.02;                     // where on the ring line the zoom goes in
const float ZOOM_AT = 11.6, ZOOM_END = 14.4, TOWN = 18.6;
const float ENTER = 12.0;                    // the ring's tip is out of frame when the cross-section takes over
const float S_END = 34.0;                    // frame pixels a meter at the end of the zoom
const vec3 SUNDIR = normalize(vec3(-0.55, 0.42, 0.72));

float h11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float h21(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n1(float x) { float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(h11(i), h11(i + 1.0), f); }
float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h21(i), h21(i + vec2(1, 0)), f.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), f.x), f.y);
}
float ease(float a, float b, float x) { float u = clamp((x - a) / (b - a), 0.0, 1.0); return u * u * u * (u * (u * 6.0 - 15.0) + 10.0); }
float cover(float d, float soft) { return 1.0 - smoothstep(-soft, soft, d); }
float box(vec2 p, vec2 half_) { vec2 d = abs(p) - half_; return max(d.x, d.y); }

vec3 stars(vec2 p) {
    vec3 sum = vec3(0.0);
    for (int i = 0; i < 2; i++) {
        float cell = i == 0 ? 46.0 : 130.0;
        vec2 g = p / cell + float(i) * 17.0, id = floor(g);
        vec2 d = (fract(g) - 0.2 - 0.6 * vec2(h21(id), h21(id + 7.0))) * cell;
        float r = (i == 0 ? 0.9 : 1.9) * h21(id + 3.0);
        sum += mix(vec3(0.65, 0.75, 1.0), vec3(1.0, 0.9, 0.75), h21(id + 9.0)) * exp(-dot(d, d) / (r * r + 0.15)) * step(0.55, h21(id + 1.0));
    }
    return sum * 0.8;
}

// The rings at a radius: color, and how much they cover. Radii of the C, B, and A rings, the Cassini
// division, the Encke gap, and the F ring are Saturn's own.
vec4 ringAt(float r) {
    vec3 c = vec3(0.0);
    float a = 0.0;
    if (r > 1.236 && r < 1.527) { c = vec3(0.45, 0.38, 0.32); a = 0.22 + 0.10 * step(0.5, n1(r * 55.0)); }
    else if (r >= 1.527 && r < 1.951) { c = mix(vec3(0.86, 0.72, 0.54), vec3(1.0, 0.92, 0.77), ease(1.53, 1.80, r)); a = 0.94; }
    else if (r >= 1.951 && r < 2.027) { c = vec3(0.35, 0.29, 0.25); a = 0.12; }
    else if (r >= 2.027 && r < 2.269) { c = vec3(0.82, 0.76, 0.66); a = abs(r - 2.216) < 0.0045 ? 0.05 : 0.74; }
    a += abs(r - RIM) < 0.006 ? 0.75 : 0.0;
    if (abs(r - RIM) < 0.006) c = vec3(0.90, 0.86, 0.80);
    float grooves = 0.55 * n1(r * 90.0) + 0.30 * n1(r * 260.0) + 0.15 * n1(r * 700.0);
    c *= 0.62 + 0.72 * grooves;
    a *= 0.75 + 0.5 * n1(r * 130.0 + 4.0);
    return vec4(c, clamp(a, 0.0, 1.0));
}

vec4 ringOver(float r, float wide) {
    vec4 sum = vec4(0.0);
    for (int i = 0; i < 6; i++) {
        vec4 s = ringAt(r + (float(i) / 5.0 - 0.5) * wide);
        sum += vec4(s.rgb * s.a, s.a);
    }
    sum /= 6.0;
    return vec4(sum.rgb / max(sum.a, 1e-4), sum.a);
}

vec3 planetSkin(vec3 n) {
    float turn = iTime * 0.16;
    n.xz = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * n.xz;
    float lat = n.y + 0.012 * n2(vec2(atan(n.x, n.z) * 6.0, n.y * 20.0)) + 0.05 * (n2(n.xz * 5.0 + n.y * 9.0) - 0.5);
    float b = 0.5 * n1(lat * 13.0) + 0.3 * n1(lat * 34.0 + 3.0) + 0.2 * n1(lat * 90.0);
    vec3 c = mix(vec3(0.72, 0.52, 0.32), vec3(0.98, 0.86, 0.62), smoothstep(0.25, 0.72, b));
    return mix(c, vec3(0.34, 0.45, 0.55), smoothstep(0.70, 0.96, n.y));
}

// Saturn seen from `elev` above the ring plane, `q` being units right and up of its center.
vec3 saturn(vec2 q, float elev, float px, vec3 back) {
    float ce = cos(elev), se = sin(elev);
    vec3 fwd = vec3(0.0, -se, -ce), up = vec3(0.0, ce, -se);
    vec3 ro = vec3(q.x, 0.0, 0.0) + up * q.y - fwd * 8.0;
    vec3 col = back;
    const float FLAT = 0.902;
    vec3 o = ro * vec3(1.0, 1.0 / FLAT, 1.0), d = fwd * vec3(1.0, 1.0 / FLAT, 1.0);
    float A = dot(d, d), B = dot(o, d), C = dot(o, o) - 1.0, disc = B * B - A * C;
    float ts = 1e9;
    float miss = sqrt(max(dot(o, o) - B * B / A, 0.0)) - 1.0;
    float limb = cover(miss, px);
    if (limb > 0.0) {
        ts = (-B - sqrt(max(disc, 0.0))) / A;
        vec3 hit = ro + fwd * ts;
        vec3 n = normalize(hit * vec3(1.0, 1.0 / (FLAT * FLAT), 1.0));
        float day = smoothstep(-0.08, 0.45, dot(n, SUNDIR));
        float view = clamp(dot(n, -fwd), 0.0, 1.0);
        vec3 skin = planetSkin(n) * (0.035 + 1.05 * day) * (0.45 + 0.55 * pow(view, 0.45));
        // The rings' shadow.
        float tr = -hit.y / SUNDIR.y;
        if (tr > 0.0) skin *= 1.0 - 0.72 * ringOver(length((hit + SUNDIR * tr).xz), 0.03).a;
        col = mix(col, skin, limb);
    }
    col += vec3(0.95, 0.75, 0.50) * 0.16 * exp(-max(miss, 0.0) / 0.035) * (1.0 - limb);
    // Each pixel row is sampled across its height, so the rings stay whole when seen from the edge.
    vec4 ring = vec4(0.0);
    for (int i = 0; i < 4; i++) {
        vec3 r2 = ro + up * ((float(i) / 4.0 - 0.375) * px);
        float t = -r2.y / fwd.y;
        if (t > ts) continue;
        vec3 hit = r2 + fwd * t;
        float r = length(hit.xz);
        float wide = px * length(vec2(hit.x, hit.z / max(se, 0.03))) / max(r, 1e-3);
        vec4 s = ringOver(r, min(wide, 0.12));
        float b = dot(hit, SUNDIR), shade = b * b - (dot(hit, hit) - 0.93);
        float lit = (b < 0.0 && shade > 0.0) ? mix(1.0, 0.10, smoothstep(0.0, 0.05, shade)) : 1.0;
        float go = atan(hit.z, hit.x) - iTime * 1.1 / pow(max(r, 1.0), 1.5);
        s.rgb *= 0.80 + 0.40 * n2(vec2(cos(go), sin(go)) * 7.0 + r * 23.0);
        ring += vec4(s.rgb * lit * 1.08 * s.a, s.a) / 4.0;
    }
    return col * (1.0 - ring.a) + ring.rgb;
}

vec3 earth(vec2 d, float R, vec3 col, float soft) {
    float len = length(d);
    if (len > R + 2.0) return col;
    vec3 n = vec3(d.x, -d.y, sqrt(max(R * R - len * len, 0.0))) / R;
    float land = smoothstep(0.55, 0.62, n2(n.xy * 3.1 + 5.0) * 0.7 + n2(n.xy * 8.0) * 0.3);
    vec3 c = mix(vec3(0.06, 0.30, 0.75), vec3(0.20, 0.55, 0.24), land);
    c = mix(c, vec3(1.0), smoothstep(0.60, 0.85, n2(n.xy * vec2(4.0, 9.0) + 21.0)) * 0.8);
    c *= 0.18 + 0.95 * clamp(dot(n, normalize(vec3(-0.6, 0.4, 0.7))), 0.0, 1.0);
    c += vec3(0.25, 0.55, 1.0) * pow(1.0 - n.z, 2.5);
    return mix(col, c, cover(len - R, soft));
}

vec3 space(vec2 p, float t, float soft) {
    vec3 col = stars(p + vec2(t * 2.0, 0.0));
    float swing = ease(6.7, 10.6, t);
    float elev = mix(0.34 + 0.24 * ease(-0.6, 4.0, t), 0.0045, swing);
    // First it lies across the frame's diagonal, filling it; then it settles, to be measured.
    float settle = ease(3.5, 5.0, t);
    float roll = mix(mix(0.80 - 0.26 * ease(-0.6, 4.0, t), 0.10, settle), 0.0, ease(7.0, 10.4, t));
    float push = ease(ZOOM_AT, ZOOM_AT + 1.3, t);
    float S = mix(S0 * (1.06 + 0.012 * t), S0, settle) * (1.0 + 0.07 * ease(9.6, 11.8, t)) * exp(push * log(ENTER / 1.07));
    vec2 q = p - MID - vec2(0.0, 95.0 * (1.0 - settle));
    q = mat2(cos(roll), -sin(roll), sin(roll), cos(roll)) * q;
    float aim = AIM * ease(ZOOM_AT, ZOOM_AT + 1.2, t);
    elev = mix(elev, 0.0012, push); // so the line keeps its width as the eye closes in
    col = saturn(vec2(q.x / S + aim, -q.y / S), elev, 1.0 / (S / soft), col);
    // The width, measured: a line that runs from one side of the rings to the other as it is said.
    if (t < 4.0) {
        float end = RIM * S, at = -end + 2.0 * end * ease(0.4, 2.6, t);
        float line = max(abs(q.y) - 3.5, max(-end - q.x, q.x - at));
        line = min(line, max(abs(q.x + end) - 3.5, abs(q.y) - 34.0));
        if (t > 2.55) line = min(line, max(abs(q.x - end) - 3.5, abs(q.y) - 34.0));
        float there = ease(0.3, 0.5, t) * (1.0 - ease(3.5, 4.0, t));
        col = mix(col, vec3(0.02, 0.03, 0.06), cover(line - 3.0, soft) * there * 0.8);
        col = mix(col, vec3(0.78, 1.0, 0.24), cover(line, soft) * there);
    }
    // Twenty-two Earths, 12,742 km each, laid from one side of the rings to the other.
    if (t > 4.6 && t < 7.6) {
        float d = 12742.0 / KM, R = 0.5 * d * S0, row = 335.0;
        float x0 = -RIM * S0;
        float k = floor((q.x - x0) / (d * S0));
        float shown = (t - 4.75) * 15.0;
        float gone = ease(7.0, 7.5, t);
        if (k >= 0.0 && k < 22.0) {
            float grow = clamp(shown - k, 0.0, 1.0) * (1.0 - gone);
            if (grow > 0.0) col = earth(q - vec2(x0 + (k + 0.5) * d * S0, row), R * grow, col, soft);
        }
        // Dashed guides from the rings' two ends down to the row.
        for (int i = 0; i < 2; i++) {
            float x = (i == 0 ? -1.0 : 1.0) * RIM * S0;
            float line = max(abs(q.x - x) - 1.6, max(12.0 - q.y, q.y - (row + 46.0)));
            float dash = step(0.4, fract(q.y / 22.0));
            col = mix(col, vec3(0.78, 1.0, 0.24), cover(line, soft) * dash * ease(4.6, 5.1, t) * (1.0 - gone));
        }
    }
    return col;
}

// A house 10 m tall: three floors of windows under a roof. `q` is meters right and up of its base.
void house(inout vec3 col, vec2 q, float px) {
    float walls = box(q - vec2(0.0, 3.85), vec2(4.0, 3.85));
    float roof = max(abs(q.x) * 0.52 + q.y - 10.0, 7.7 - q.y);
    col = mix(col, vec3(0.86, 0.80, 0.68), cover(walls, px));
    col = mix(col, vec3(0.80, 0.30, 0.22), cover(roof, px));
    vec2 w = vec2(mod(q.x + 4.0, 2.667) - 1.333, mod(q.y - 0.3, 2.5) - 1.3);
    float inside = step(abs(q.x), 4.0) * step(0.3, q.y) * step(q.y, 7.8);
    bool door = abs(q.x) < 1.33 && q.y < 2.8;
    if (!door) col = mix(col, vec3(1.0, 0.82, 0.35), cover(box(w, vec2(0.62, 0.75)), px) * inside);
    col = mix(col, vec3(0.30, 0.18, 0.14), cover(box(q - vec2(0.0, 1.2), vec2(0.7, 1.2)), px));
}

// The ring's cross-section, `m` in meters right and above the ring plane, `S` frame pixels a meter.
vec3 section(vec2 p, float t, float S, float soft) {
    vec3 col = stars(p + vec2(t * 2.0, 0.0));
    vec2 v = p - MID;
    vec2 m = vec2(v.x, -v.y) / S + vec2(t * 0.12, 0.0);
    float px = soft / S;
    float thick = 10.0 * S;                                   // the slab's height on screen, pixels
    float near = smoothstep(9.0, 60.0, thick);
    // From far away it is one bright line; its knots spread apart as the eye closes in.
    float grain = 0.0;
    for (int i = 0; i < 9; i++) {
        float wave = pow(8.0, float(i)) * 9.0;                // meters
        float on = wave * S;                                   // pixels a knot spans
        float w = smoothstep(8.0, 40.0, on) * (1.0 - smoothstep(500.0, 2500.0, on));
        grain += (n1(m.x / wave + float(i) * 31.0) - 0.5) * w * 1.7;
    }
    float half_ = max(thick * 0.5, mix(1.8, 7.0, smoothstep(S0 * ENTER / KM / 1000.0, S0 * 150.0 / KM / 1000.0, S)));
    float arrive = ease(ZOOM_AT + 1.3, ZOOM_AT + 1.8, t);     // knots and ruler come in, they do not appear
    grain *= arrive;
    float line = cover(abs(v.y) - half_, soft);
    vec3 lit = vec3(0.93, 0.83, 0.67) * (0.95 + 0.9 * grain);
    col = mix(col, lit * mix(0.85, 1.0, arrive), line * (1.0 - near));
    col += vec3(0.55, 0.45, 0.32) * 0.35 * exp(-max(abs(v.y) - half_, 0.0) / 26.0) * (1.0 - line) * (1.0 - near) * arrive;
    // A ruler under the line: a tick at every power of ten meters that is wide enough to see.
    for (int i = 1; i < 9; i++) {
        float step_ = pow(10.0, float(i)), on = step_ * S;
        float w = smoothstep(45.0, 140.0, on) * (1.0 - near) * arrive;
        if (w <= 0.0) continue;
        float d = abs(fract(v.x / on + 0.5) - 0.5) * on;
        float tall = clamp(on * 0.12, 14.0, 70.0);
        float y = v.y - 70.0;
        col = mix(col, vec3(0.70, 0.78, 0.95), cover(d - 3.0, soft) * step(0.0, y) * step(y, tall) * w);
    }
    if (near <= 0.0) return col;
    // Up close: ice, from marbles to boulders, none of it outside the 10 m.
    col = mix(col, vec3(0.16, 0.13, 0.10), near * 0.55 * cover(abs(m.y) - 5.0, 1.2));
    for (int layer = 0; layer < 4; layer++) {
        float cell = layer == 0 ? 0.55 : layer == 1 ? 1.1 : layer == 2 ? 2.2 : 3.6;
        float drift = t * (0.10 + 0.07 * float(layer)) * (layer == 2 ? -1.0 : 1.0);
        vec2 g = vec2(m.x + drift, m.y) / cell + float(layer) * 7.3;
        vec2 base = floor(g);
        for (int j = -1; j <= 1; j++)
            for (int i = -1; i <= 1; i++) {
                vec2 id = base + vec2(i, j);
                if (h21(id + 0.7) > (layer == 3 ? 0.45 : 0.72)) continue;
                vec2 c = id + 0.2 + 0.6 * vec2(h21(id), h21(id + 5.0));
                float r = (0.14 + 0.34 * h21(id + 2.0));
                vec2 center = (c - float(layer) * 7.3) * cell;
                if (abs(center.y) + r * cell > 5.0) continue;
                vec2 d = (g - c) / r;
                float ang = atan(d.y, d.x);
                float len = length(d) / (1.0 + 0.22 * (n1(ang * 2.2 + h21(id) * 40.0) - 0.5));
                float a = cover((len - 1.0) * r * cell, px);
                if (a <= 0.0) continue;
                vec3 n = vec3(d, sqrt(max(1.0 - len * len, 0.0)));
                float sun = clamp(dot(normalize(n + 0.35 * (n2(d * 3.0 + id) - 0.5)), normalize(vec3(-0.6, 0.6, 0.55))), 0.0, 1.0);
                vec3 ice = mix(vec3(0.72, 0.62, 0.50), vec3(0.94, 0.93, 0.90), h21(id + 8.0));
                col = mix(col, ice * (0.14 + 0.98 * sun) * (0.62 + 0.13 * float(layer)), a * near);
            }
    }
    house(col, vec2(m.x - t * 0.12 - 8.6, m.y + 5.0), px);
    return col;
}

// The town from above: blocks 120 m apart, streets, parks, and a river. `w` is meters.
vec3 town(vec2 w, float px) {
    vec3 col = vec3(0.80, 0.78, 0.72);
    vec2 id = floor(w / 120.0), f = w - (id + 0.5) * 120.0;
    float park = step(0.86, h21(id + 4.0));
    float block = cover(box(f, vec2(50.0)), px);
    vec2 lot = floor((f + 50.0) / 25.0), lf = mod(f + 50.0, 25.0) - 12.5;
    float k = h21(id * 7.0 + lot);
    vec3 ground = vec3(0.34, 0.52, 0.28);
    vec3 roof = k < 0.35 ? vec3(0.66, 0.30, 0.22) : k < 0.55 ? vec3(0.55, 0.57, 0.62) : k < 0.8 ? vec3(0.74, 0.62, 0.45) : vec3(0.30, 0.42, 0.55);
    vec2 size = vec2(7.0 + 4.0 * h21(lot + id), 7.0 + 4.0 * h21(lot - id));
    float home = cover(box(lf, size), px);
    float shadow = cover(box(lf - vec2(3.0, -3.0), size), px);
    vec3 yard = mix(ground, ground * 0.55, shadow);
    vec3 built = mix(yard, roof * (lf.y * 0.02 + 0.9), home);
    float tree = cover(length(mod(w + 9.0 * vec2(n2(w / 30.0), n2(w / 30.0 + 9.0)), 18.0) - 9.0) - 6.0, px);
    vec3 green = mix(vec3(0.42, 0.66, 0.30), vec3(0.20, 0.46, 0.22), tree);
    vec3 fill = mix(built, green, park);
    // Far off, one roof is smaller than a pixel: the block takes its own average.
    // From far off a block still shows its rows of roofs.
    vec3 average = mix(vec3(0.66, 0.53, 0.44), vec3(0.78, 0.45, 0.34), h21(id + 11.0));
    average *= 0.86 + 0.24 * step(8.0, abs(f.y)) * step(8.0, abs(f.x));
    fill = mix(fill, mix(average, vec3(0.34, 0.60, 0.28), park), smoothstep(1.3, 4.0, px));
    col = mix(col, fill, block);
    float river = abs(w.y - 0.35 * w.x + 950.0 + 260.0 * sin(w.x / 700.0)) - 90.0;
    // Two avenues, the river, a park, and a stadium: things whose size is known.
    col = mix(col, vec3(0.97, 0.94, 0.84), cover(min(abs(w.x - 60.0), abs(w.y + 60.0)) - 22.0, px));
    col = mix(col, vec3(0.16, 0.52, 0.80), cover(river, px));
    vec2 g = w - vec2(220.0, -400.0);
    float park_ = box(g, vec2(210.0, 170.0));
    float wood = cover(length(mod(g + 14.0 * vec2(n2(g / 40.0), n2(g / 40.0 + 5.0)), 46.0) - 23.0) - 15.0, px);
    col = mix(col, mix(vec3(0.45, 0.72, 0.30), vec3(0.16, 0.44, 0.20), wood), cover(park_, px));
    col = mix(col, vec3(0.45, 0.78, 0.92), cover(length((g - vec2(-70.0, 30.0)) * vec2(1.0, 1.7)) - 80.0, px));
    vec2 s = w - vec2(-330.0, 300.0);
    float bowl = (length(s / vec2(135.0, 110.0)) - 1.0) * 110.0;
    col = mix(col, vec3(0.93, 0.93, 0.96), cover(bowl, px));
    col = mix(col, vec3(0.86, 0.34, 0.30), cover(bowl + 24.0, px));
    col = mix(col, vec3(0.26, 0.68, 0.28), cover(box(s, vec2(68.0, 45.0)), px));
    col = mix(col, vec3(1.0), cover(min(abs(box(s, vec2(60.0, 38.0))), box(s, vec2(2.0, 38.0))) - 2.0, px));
    return col * (0.93 + 0.14 * n2(w / 900.0));
}

vec3 paper(vec2 p, float t, float soft) {
    float u = ease(TOWN + 0.2, TOWN + 3.6, t);
    float S = exp(mix(log(5.5), log(0.355), u));                // frame pixels a meter
    vec2 look = mix(vec2(-1395.0, 60.0), vec2(0.0), ease(TOWN + 0.2, TOWN + 3.0, t));
    vec2 v = p - MID;
    vec2 w = vec2(v.x, -v.y) / S + look;
    float px = soft / S;
    vec3 col = town(w, px);
    // The model: the rings' own radii, the outermost at 1,400 m.
    float r = length(w) / 1400.0 * RIM;
    float sheet = cover((length(w) - 1403.0), px) * cover((1.236 / RIM * 1400.0 - length(w)), px);
    float shadow = cover(length(w - vec2(16.0, -16.0)) - 1403.0, px * 3.0 + 6.0) * cover(1.236 / RIM * 1400.0 - length(w - vec2(16.0, -16.0)), px * 3.0 + 6.0);
    col *= 1.0 - 0.45 * shadow * (1.0 - sheet);
    vec4 ring = ringOver(r, px / 1400.0 * RIM);
    vec3 cream = vec3(0.97, 0.95, 0.89) * (0.96 + 0.07 * n2(w / 3.0));
    vec3 ink = mix(cream, ring.rgb * vec3(1.0, 0.93, 0.84), 0.20 + 0.72 * ring.a);
    // Two creases, so it reads as a sheet of paper.
    vec2 c = mat2(0.94, -0.34, 0.34, 0.94) * w;
    float fold = smoothstep(-px, px, c.x) * 0.07 - smoothstep(-px, px, c.y) * 0.06;
    ink *= 0.97 + fold + 0.10 * cover(min(abs(c.x), abs(c.y)) - px * 1.5, px);
    col = mix(col, ink, sheet);
    // A walker crosses the whole sheet, and leaves the way behind.
    float walk = clamp((t - 22.3) / 4.6, 0.0, 1.0);
    float grown = ease(21.7, 22.3, t);
    if (grown > 0.0) {
        float lime_ = max(abs(v.y) - 5.0, max(-500.0 - v.x, v.x - (-500.0 + 1000.0 * grown)));
        float ends = min(box(v - vec2(-500.0, 0.0), vec2(5.0, 34.0)), grown > 0.99 ? box(v - vec2(500.0, 0.0), vec2(5.0, 34.0)) : 1e4);
        float dark = min(lime_, ends);
        col = mix(col, vec3(0.04, 0.05, 0.09), cover(dark - 4.0, soft));
        col = mix(col, vec3(0.78, 1.0, 0.24), cover(dark, soft));
        vec2 at = v - vec2(-500.0 + 1000.0 * walk, 0.0);
        float dot_ = length(at) - 21.0 - 3.0 * sin(t * 18.0);
        // The way walked, in the walker's color.
        float trail = max(abs(v.y) - 9.0, max(-500.0 - v.x, v.x - (-500.0 + 1000.0 * walk)));
        col = mix(col, vec3(1.0, 0.33, 0.26), cover(trail, soft) * step(22.2, t));
        col = mix(col, vec3(0.04, 0.05, 0.09), cover(dot_ - 6.0, soft) * step(22.2, t));
        col = mix(col, vec3(1.0, 0.33, 0.26), cover(dot_, soft) * step(22.2, t));
    }
    // Quiet ground under the words.
    col *= 1.0 - 0.38 * smoothstep(1340.0, 1460.0, p.y);
    col *= 1.0 - 0.5 * (1.0 - smoothstep(320.0, 400.0, p.y));
    return col;
}

// Frame pixels a meter in the cross-section: one smooth exponential from the whole line to the slab.
float sectionScale(float t) {
    float from = S0 * ENTER / (KM * 1000.0);
    float u = clamp((t - (ZOOM_AT + 1.3)) / (ZOOM_END - ZOOM_AT - 1.3), 0.0, 1.0);
    u = u * u * (3.0 - 2.0 * u);
    return exp(mix(log(from), log(S_END), u)) * (1.0 + 0.025 * max(t - ZOOM_END, 0.0));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float scale = 1080.0 / iResolution.x;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * scale;
    float t = iTime, soft = scale;
    vec3 col = t < ZOOM_AT + 1.3 ? space(p, t, soft) : t < TOWN ? section(p, t, sectionScale(t), soft) : paper(p, t, soft);
    vec2 v = p / vec2(1080.0, 1920.0) - 0.5;
    col *= 1.0 - (t < TOWN ? 0.45 : 0.15) * dot(v, v);
    col += (h21(fragCoord + fract(t) * 17.0) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
