// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V02, "Falling into a giant planet's storm": one push from orbit into Jupiter's Great Red Spot.
// Seconds 0 to 12 look at the planet as a sphere of radius 1, the spot's size true to it (16,000 by
// 12,000 km on a 69,900 km radius), and set Earth beside it at the same pixels per kilometer. From
// 11 s the camera falls through flat layers in perspective: ammonia, ammonium hydrosulfide, water,
// then the turning walls of the storm. Colors and cloud shapes are artwork, not data. Positions are
// pixels of the 1080x1920 frame, y down; `make.py` puts the words and the depth gauge on top.

#include "land.glsl"
const float PI = 3.14159265;
const vec2 AXIS = vec2(540.0, 820.0);
const float HALF = 0.36;
const float LAT0 = -0.384;
const vec2 SPOT = vec2(0.114, 0.084);
const float EARTH = 0.0911;

float ramp(float a, float b, float x) { return smoothstep(a, b, x); }

// Camera height above the cloud tops, in planet radii, eased between keys in its logarithm.
float heightKey(float t) {
    float h = mix(-0.36, -0.68, ramp(0.0, 3.4, t));
    h = mix(h, -0.80, clamp((t - 3.4) / 3.8, 0.0, 1.0));
    h = mix(h, -2.95, ramp(7.0, 12.6, t));
    return exp(h);
}

vec3 bandColor(float lat) {
    float d = lat * 180.0 / PI;
    vec3 col = vec3(0.71, 0.62, 0.50);
    col = mix(col, vec3(0.90, 0.85, 0.74), ramp(3.0, 7.0, abs(d)));
    col = mix(col, vec3(0.55, 0.30, 0.16), ramp(7.0, 9.0, -d) - ramp(17.0, 20.0, -d));
    col = mix(col, vec3(0.56, 0.33, 0.20), ramp(9.0, 11.0, d) - ramp(17.0, 19.0, d));
    col = mix(col, vec3(0.88, 0.82, 0.70), ramp(20.0, 23.0, abs(d)));
    col = mix(col, vec3(0.62, 0.46, 0.33), ramp(29.0, 31.0, abs(d)) - ramp(35.0, 37.0, abs(d)));
    col = mix(col, vec3(0.36, 0.33, 0.34), ramp(38.0, 62.0, abs(d)));
    return col;
}

// The cloud tops at a latitude and longitude; `px` is one screen pixel in radians of the planet.
vec3 surface(float lat, float lon, float t, float px) {
    vec2 at = vec2(lon * cos(LAT0), lat - LAT0);
    vec2 e = at / SPOT;
    float q = length(e);

    // Jets: each latitude drifts at its own rate, and the flow parts around the spot.
    float push = 0.042 * exp(-pow((q - 1.15) * 1.6, 2.0)) * sign(e.y + 0.001) * abs(e.y) / max(q, 0.01);
    float la = lat - push;
    float drift = 0.012 * sin(la * 23.0) * t;
    vec3 p = vec3((lon + drift) * 7.0, la * 30.0, 1.7);
    float warp = fbm(p * vec3(1.6, 0.8, 1.0), 4, 2.1, 0.55);
    float fine = fbmVolumeLod(p * vec3(2.2, 2.0, 1.0) + vec3(warp * 2.2, warp * 1.3, 3.0), 8, px * 66.0);
    vec3 col = bandColor(la + 0.020 * warp + 0.011 * fine);
    col *= 1.0 + 0.30 * fine;
    col = mix(col, vec3(0.95, 0.92, 0.85), clamp(fine * warp * 2.4, 0.0, 0.55));
    // The turbulent wake west of the spot.
    float wake = ramp(0.7, 1.9, -e.x) * (1.0 - ramp(2.6, 6.0, -e.x)) * exp(-pow((e.y - 0.55) * 1.5, 2.0));
    float churn = fbmVolumeLod(vec3(at * 70.0 + warp * 3.0, t * 0.12), 6, px * 70.0);
    col = mix(col, vec3(0.96, 0.93, 0.87), wake * ramp(-0.05, 0.4, churn) * 0.8);
    col = mix(col, vec3(0.50, 0.27, 0.15), wake * ramp(0.05, 0.4, -churn) * 0.7);

    // The hollow of pale cloud around the storm.
    col = mix(col, vec3(0.93, 0.89, 0.80) * (1.0 + 0.25 * fine), exp(-pow((q - 1.22 - 0.05 * warp) * 5.0, 2.0)) * 0.85);

    if (q < 1.35) {
        // Counterclockwise, fastest in the outer collar, slow at the heart. The noise is sampled
        // on the turned plane itself, not around an angle, so the middle has no pinch.
        float omega = 0.10 + 0.55 * exp(-pow((q - 0.82) * 3.2, 2.0));
        vec2 eddy = vec2(fbm(vec3(e * 3.0, t * 0.05), 4, 2.0, 0.55), fbm(vec3(e * 3.0, 9.0 + t * 0.05), 4, 2.0, 0.55));
        float turn = omega * t - 3.4 * q;
        vec2 g = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * (e + eddy * 0.22);
        float w = fbm(vec3(g * 2.4, q * 2.0), 4, 2.0, 0.55);
        float thread = fbmVolumeLod(vec3(g * 3.6 + w * 1.5, q * 9.0 + w * 3.0), 7, px / SPOT.y * 9.0);
        vec3 red = mix(vec3(0.52, 0.12, 0.05), vec3(0.74, 0.27, 0.11), ramp(0.05, 0.55, q + 0.45 * w));
        red = mix(red, vec3(0.90, 0.50, 0.27), ramp(0.50, 0.86, q + 0.3 * thread));
        red *= 1.0 + 0.55 * thread;
        red = mix(red, vec3(0.96, 0.80, 0.62), ramp(0.12, 0.45, thread * (0.4 + q)) * 0.7);
        red = mix(red, vec3(0.40, 0.14, 0.08), exp(-pow((q - 0.96) * 14.0, 2.0)) * 0.55);
        col = mix(col, red, 1.0 - ramp(0.96, 1.12, q + 0.07 * w + 0.05 * thread));
    }
    return col;
}

float landCell(ivec2 c) {
    int i = clamp(c.y, 0, 127) * 256 + (c.x & 255);
    return float((LAND[i >> 5] >> (i & 31)) & 1u);
}

// The share of land at a longitude and latitude in radians, smoothed between the map's cells.
float landAt(float lon, float lat) {
    vec2 at = vec2(lon / (2.0 * PI) + 0.5, 0.5 - lat / PI) * vec2(256.0, 128.0) - 0.5;
    ivec2 c = ivec2(floor(at));
    vec2 f = at - floor(at);
    return mix(mix(landCell(c), landCell(c + ivec2(1, 0)), f.x), mix(landCell(c + ivec2(0, 1)), landCell(c + ivec2(1, 1)), f.x), f.y);
}

// Africa faces the camera while Earth is beside the storm, and the globe turns eastward as ours does.
vec3 earth(vec2 d, float r, float t) {
    vec3 n = vec3(d.x, -d.y, sqrt(max(r * r - dot(d, d), 0.0))) / r;
    float spin = 1.55 - t * 0.09;
    vec3 m = vec3(n.x * cos(spin) + n.z * sin(spin), n.y, n.z * cos(spin) - n.x * sin(spin));
    float lat = asin(clamp(m.y, -1.0, 1.0));
    float lon = atan(m.x, m.z) - 1.1 + 0.33;
    float rough = fbm(m * 14.0, 4, 2.0, 0.55);
    float land = landAt(lon + rough * 0.035, lat + rough * 0.035);
    vec3 col = mix(vec3(0.015, 0.09, 0.25), vec3(0.03, 0.17, 0.36), ramp(0.05, 0.45, land));
    float dry = 1.0 - ramp(0.10, 0.24, abs(abs(lat) - 0.40) + 0.22 * rough);
    vec3 soil = mix(vec3(0.08, 0.25, 0.08), vec3(0.66, 0.50, 0.26), dry);
    soil *= 1.0 + 0.5 * fbm(m * 7.0, 4, 2.0, 0.5);
    col = mix(col, soil, ramp(0.44, 0.56, land));
    col = mix(col, vec3(0.92), ramp(1.17, 1.27, abs(lat) + 0.1 * rough));
    float cloud = fbm(m * vec3(2.6, 5.5, 2.6) + fbm(m * 3.0, 4, 2.0, 0.5) * 1.3, 6, 2.1, 0.55);
    col = mix(col, vec3(0.95), ramp(0.08, 0.55, cloud) * 0.8);
    float sun = max(dot(n, normalize(vec3(-0.55, 0.45, 0.70))), 0.0);
    col *= 0.08 + 1.15 * sun;
    col += vec3(0.20, 0.45, 1.0) * pow(1.0 - n.z, 2.6) * (0.35 + sun);
    return col;
}

vec3 orbit(vec2 px, float t) {
    float h = heightKey(t);
    vec3 c = vec3(0.0, sin(LAT0), cos(LAT0));
    vec3 north = vec3(0.0, cos(LAT0), -sin(LAT0));
    vec3 ro = c + h * normalize(c - 0.12 * north);
    vec3 fwd = normalize(c - ro);
    vec3 right = normalize(cross(fwd, north));
    vec3 up = cross(right, fwd);
    vec2 uv = (px - AXIS) / 540.0 * HALF;
    vec3 rd = normalize(fwd + uv.x * right - uv.y * up);

    vec3 col = vec3(0.004, 0.004, 0.010);
    vec2 cell = floor(px / 5.0);
    col += vec3(0.8, 0.85, 1.0) * step(0.997, hash12(cell)) * hash12(cell + 7.0) * 0.8;

    float b = dot(ro, rd), k = dot(ro, ro) - 1.0, disc = b * b - k;
    vec3 sun = normalize(vec3(-0.42, 0.18, 0.89));
    if (disc > 0.0) {
        float s = -b - sqrt(disc);
        vec3 n = ro + s * rd;
        float mu = max(dot(n, -rd), 0.0);
        float pix = s * HALF / 540.0 / max(mu, 0.25);
        vec3 ground = surface(asin(clamp(n.y, -1.0, 1.0)), atan(n.x, n.z), t, pix);
        ground = srgbToLinear(ground);
        float light = max(dot(n, sun), 0.0);
        col = ground * (0.05 + 1.25 * light) * (0.45 + 0.55 * pow(mu, 0.45));
        col = mix(col, vec3(0.45, 0.50, 0.62) * light, pow(1.0 - mu, 4.0) * 0.6);
    } else {
        float miss = sqrt(max(dot(ro, ro) - b * b, 0.0)) - 1.0;
        col += vec3(0.30, 0.45, 0.80) * exp(-max(miss, 0.0) * 140.0) * 0.5;
    }

    // Earth, at the storm's own pixels per kilometer.
    float show = ramp(2.7, 3.7, t) * (1.0 - ramp(7.0, 8.0, t));
    if (show > 0.0) {
        float r = 540.0 * EARTH / (HALF * length(ro - c));
        float come = 1.0 - ramp(2.7, 4.3, t), go = ramp(6.6, 8.0, t);
        vec2 at = AXIS + vec2(come * 760.0 - go * 800.0, 0.0);
        vec2 d = px - at;
        float dist = length(d);
        float shadow = exp(-pow(max(length(d - vec2(60.0, 50.0)) - r * 0.8, 0.0) / (r * 0.3), 2.0));
        col *= 1.0 - 0.5 * shadow * show * (1.0 - ramp(r - 2.0, r, r * 2.0 - dist));
        col += vec3(0.25, 0.55, 1.0) * exp(-max(dist - r, 0.0) / 9.0) * 0.5 * show * step(r, dist);
        col = mix(col, srgbToLinear(clamp(earth(d, r, t), 0.0, 1.0)), show * (1.0 - ramp(r - 1.5, r + 1.5, dist)));
    }
    return col;
}

// How far down the camera is, in layer units.
float depthKey(float t) {
    float d = mix(0.0, 3.2, clamp((t - 11.0) / 4.0, 0.0, 1.0));
    d += 5.3 * clamp((t - 15.0) / 3.6, 0.0, 1.0);
    d += 6.0 * ramp(18.6, 24.0, t) + 3.4 * clamp((t - 23.0) / 7.0, 0.0, 1.0);
    return d;
}

const int LAYERS = 26;

// The clouds of the last `fall` alone, premultiplied, and the share of what is behind them that shows.
vec3 deck = vec3(0.0);
float clear = 1.0;

vec3 fall(vec2 px, float t) {
    float depth = depthKey(t);
    vec2 uv = (px - AXIS) / 540.0;
    float far = length(uv);
    vec3 haze = mix(vec3(0.60, 0.42, 0.28), vec3(0.17, 0.09, 0.07), ramp(2.0, 6.0, depth));
    haze = mix(haze, vec3(0.045, 0.015, 0.016), ramp(8.0, 12.0, depth));
    vec3 sum = vec3(0.0);
    float through = 1.0;
    for (int i = 0; i < LAYERS; i++) {
        float z = 0.9 + 0.72 * float(i);
        float rel = z - depth;
        if (rel < 0.06 || rel > 6.0) continue;
        float kind = z < 3.6 ? 0.0 : z < 6.0 ? 1.0 : z < 8.6 ? 2.0 : 3.0;
        vec2 w = uv * rel * 1.15;
        float r = length(w);
        float turn = 0.16 * t + 0.9 * float(i) + 1.5 / (r + 0.7);
        vec2 s = vec2(cos(turn) * w.x + sin(turn) * w.y, cos(turn) * w.y - sin(turn) * w.x);
        float foot = rel * 0.0032;
        vec3 p;
        float cover;
        if (kind < 2.5) {
            p = vec3(s * vec2(1.5, 2.1), float(i) * 3.1);
            float warp = fbm(p * 0.9 + 11.0, 3, 2.0, 0.55);
            p.xy += warp * 1.1;
            float n = fbmVolumeLod(p * 1.4, 7, foot * 3.0);
            cover = ramp(-0.06, 0.34, n + (kind > 1.5 ? 0.13 : 0.0) - 0.34 * exp(-far * far * 5.0));
        } else {
            // Walls of the storm: spiral arms around an open middle.
            float a = atan(s.y, s.x);
            vec2 ring = vec2(cos(a + 2.2 * log(r + 0.2)), sin(a + 2.2 * log(r + 0.2)));
            float n = fbmVolumeLod(vec3(ring * 2.3, r * 2.4 + float(i) * 5.3), 6, foot * 7.0);
            p = vec3(ring * 2.3, r * 2.4 + float(i) * 5.3);
            cover = ramp(-0.10, 0.28, n * 1.5 + 0.55 * ramp(0.35, 2.6, r) - 0.30);
        }
        if (cover <= 0.003) continue;
        float lit = fbm(p * 2.7 + 5.0, 4, 2.0, 0.55) - fbm(p * 2.7 + 5.0 + vec3(0.18 * normalize(s + 1e-4), 0.0), 4, 2.0, 0.55);
        vec3 tint = kind < 0.5 ? vec3(0.95, 0.88, 0.74) : kind < 1.5 ? vec3(0.70, 0.40, 0.19) : kind < 2.5 ? vec3(0.34, 0.39, 0.50) : mix(vec3(0.62, 0.19, 0.08), vec3(0.90, 0.46, 0.18), hash11(float(i)) * 0.7);
        float shade = clamp(0.85 + (kind > 2.5 ? 3.4 : 1.9) * lit, 0.2, 1.9);
        vec3 c = tint * shade;
        if (kind > 2.5) c *= 0.34 + 2.1 * exp(-r * 0.95) + 0.55 * ramp(0.1, 0.5, cover * (1.0 - cover) * 2.0);
        if (kind > 2.5) c += vec3(1.0, 0.62, 0.30) * pow(ramp(0.0, 0.45, lit), 2.0) * exp(-r * 0.7) * 0.7;
        c = mix(c, haze, ramp(1.0, 5.6, rel) * 0.85);
        float alpha = cover * ramp(0.06, 0.55, rel) * (1.0 - ramp(4.6, 6.0, rel)) * (kind < 0.5 ? 0.9 : 0.95);
        sum += through * alpha * c;
        through *= 1.0 - alpha;
        if (through < 0.02) break;
    }
    float a = atan(uv.y, uv.x) + 3.0 * log(far + 0.08) - 0.35 * t;
    float swirl = fbm(vec3(cos(a) * 2.4, sin(a) * 2.4, far * 6.0 - t * 0.5), 5, 2.0, 0.55);
    vec3 back = mix(haze, vec3(0.42, 0.14, 0.07), ramp(1.0, 0.0, far * 1.4) * (1.0 - ramp(3.0, 7.0, depth)));
    back *= 1.0 + 0.5 * swirl;
    back += vec3(0.95, 0.42, 0.12) * ramp(8.0, 13.0, depth) * exp(-far * far * 6.0) * clamp(0.75 + 1.7 * swirl, 0.0, 1.8);
    back += vec3(0.30, 0.36, 0.45) * (1.0 - ramp(1.0, 5.0, depth)) * exp(-far * far * 2.0) * 0.3;
    deck = sum;
    clear = through;
    return srgbToLinear(clamp(sum + through * back, 0.0, 1.0));
}

// From 18.6 s the film runs its last stretch 1.3 times as fast, so that it ends at 27.4 s.
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime < 18.6 ? iTime : 18.6 + (iTime - 18.6) * (11.4 / 8.8);
    float k = 1920.0 / iResolution.y;
    vec2 px = vec2(fragCoord.x * k, 1920.0 - fragCoord.y * k);
    // The first clouds arrive in front of the storm, sharp behind them, before the view goes under.
    float come = ramp(10.8, 11.5, t), go = ramp(11.6, 12.5, t);
    vec3 col = vec3(0.0);
    if (go < 1.0) col = orbit(px, t);
    if (come > 0.0) {
        vec3 deep = fall(px, t);
        col = mix(col, deep, go);
        float cover = come * (1.0 - go) * (1.0 - clear);
        col = mix(col, srgbToLinear(clamp(deck / max(1.0 - clear, 0.001), 0.0, 1.0)), cover);
    }
    // The white of the first deck as the camera meets it.
    col = mix(col, vec3(0.75, 0.62, 0.46), exp(-pow((t - 11.9) / 0.35, 2.0)) * 0.2);
    vec2 v = (px - vec2(540.0, 900.0)) / vec2(900.0, 1400.0);
    col *= 1.0 - 0.45 * dot(v, v);
    col = col * 1.08 / (1.0 + 0.10 * col);
    col = linearToSrgb(clamp(col, 0.0, 1.0));
    col += (hash12(fragCoord + fract(t)) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
