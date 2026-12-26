// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V04, "Your song has a shape": a form built only from one track's analysis. The low band swells and
// weighs down a sphere, each drum hit breaks it into shards that fall back, and the middle band (the
// melody) draws a line once around it in the track's first 24 s, then holds the finished ring.
// The high band sets the sparks on the line. Positions are pixels of the 1080x1920 frame, y down.

#include "track.glsl"

// The line closes after this much of the track; the finished ring then holds and grows.
const float SONG = 24.0;
const float PI = 3.14159265;
const vec2 CENTER = vec2(512.0, 840.0);
const float ZOOM = 0.92;
const float FINAL_ZOOM = 1.10;
const int SHARDS = 19;

vec3 level(float t) {
    float x = clamp(t * 15.0, 0.0, 448.999);
    int i = int(x);
    return mix(LV[i], LV[i + 1], fract(x));
}

// The camera: close on the opening, in on the hits near 4 and 10 s until the shards fill the width, then back, and in a
// little on the finished ring.
float punch(float t, float at) {
    float a = t - at;
    return smoothstep(0.0, 0.16, a) * (1.0 - smoothstep(0.9, 2.3, a));
}
float zoomAt(float t) {
    float first = 0.0, second = 0.0;
    for (int i = 1; i < 24; i++) {
        if (first == 0.0 && DRUM[i] > 3.6) first = DRUM[i];
        if (second == 0.0 && DRUM[i] > 9.6) second = DRUM[i];
    }
    float z = mix(ZOOM, FINAL_ZOOM, smoothstep(SONG, SONG + 1.4, t));
    return z * (1.0 + 1.5 * max(punch(t, first), punch(t, second)) + 0.55 * punch(t, -0.5));
}

// The sphere's burst from the drum hits, 0 whole to 1 blown apart, and the number of the latest hit.
float burst(float t, out float hit) {
    float b = 0.0;
    hit = 0.0;
    for (int i = 0; i < 24; i++) {
        float a = t - DRUM[i];
        if (a < 0.0) break;
        float gap = i > 0 ? DRUM[i] - DRUM[i - 1] : 9.0;
        float force = i == 0 ? 0.85 : clamp(gap / 1.2, 0.22, 1.0);
        b += force * (1.0 - exp(-a * 30.0)) * exp(-a * 2.6);
        hit = float(i);
    }
    return min(b, 1.1);
}

float hashf(float n) { return fract(n * 0.6180339 + 0.137 * fract(n * n * 0.4142135)); }

vec2 seed(int i) {
    float r = sqrt((float(i) + 0.3) / float(SHARDS));
    float a = float(i) * 2.39996;
    return r * vec2(cos(a), sin(a)) * 0.95;
}

vec3 hue(float x) { return 0.55 + 0.45 * cos(2.0 * PI * (x + vec3(0.02, 0.36, 0.62))); }

// The line's radius at song time s: the melody.
float lineR(float s) {
    float m = 0.25 * (level(s - 0.12).y + level(s).y * 2.0 + level(s + 0.12).y);
    return 268.0 + 150.0 * m;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    float k = 1920.0 / iResolution.y;
    vec2 px = vec2(fragCoord.x * k, 1920.0 - fragCoord.y * k);
    vec3 lv = level(t);
    float hit;
    float b = burst(t, hit);
    vec2 p = (px - CENTER) / zoomAt(t);
    float done = smoothstep(SONG, SONG + 1.4, t);
    float rp = length(p);

    vec3 col = vec3(0.011, 0.010, 0.026) * (1.2 - rp / 1600.0);
    col += hue(t / SONG) * 0.10 * lv.x * exp(-rp / 420.0);
    // A shock ring from each hit.
    float since = 9.0;
    for (int i = 1; i < 24; i++) if (t >= DRUM[i]) since = t - DRUM[i];
    col += vec3(0.5, 0.6, 1.0) * 0.16 * exp(-abs(rp - 200.0 - 900.0 * since) / 7.0) * exp(-since * 3.5);

    // The mass.
    float R = (118.0 + 92.0 * lv.x) * max(1.0 - smoothstep(SONG - 0.2, SONG + 0.9, t), 0.001);
    vec2 sag = vec2(0.0, 34.0 * lv.x);
    vec2 q = (p - sag) / R;
    float spin = t * 0.22;
    vec2 local = vec2(0.0);
    float gapD = 1e9;
    int owner = -1;
    for (int i = 0; i < SHARDS; i++) {
        vec2 c = seed(i);
        float n = float(i) + 19.0 * hit;
        vec2 away = normalize(c + 0.001) * (0.18 + 0.85 * hashf(n)) * b * 0.8;
        float turn = (hashf(n + 7.0) - 0.5) * 1.7 * b;
        vec2 d = q - c - away;
        vec2 o = c + mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * d;
        if (dot(o, o) > 1.0) continue;
        float mine = length(o - c), other = 1e9;
        for (int j = 0; j < SHARDS; j++) if (j != i) other = min(other, length(o - seed(j)));
        float inside = other - mine;
        if (inside < 0.0) continue;
        // A later shard lies over an earlier one.
        owner = i;
        local = o;
        gapD = min(inside * 0.5, (1.0 - length(o)) * 4.0);
    }
    if (owner >= 0) {
        vec3 n = vec3(local.x, local.y, sqrt(max(1.0 - dot(local, local), 0.0)));
        vec3 l = normalize(vec3(-0.55, -0.65, 0.52));
        float dif = max(dot(n, l), 0.0);
        float rim = pow(1.0 - n.z, 2.5);
        float lon = atan(n.x, n.z) + spin;
        float bands = 0.5 + 0.5 * sin(n.y * 16.0 + 2.2 * sin(lon * 3.0 + n.y * 4.0) + lv.x * 3.0);
        vec3 body = mix(vec3(0.015, 0.014, 0.04), vec3(0.07, 0.05, 0.13), bands) * (0.4 + 1.6 * dif);
        body += hue(t / SONG) * rim * (0.35 + 1.2 * lv.x);
        body += vec3(0.8, 0.85, 1.0) * pow(max(dot(reflect(vec3(0.0, 0.0, -1.0), n), l), 0.0), 30.0) * 0.5;
        float edge = exp(-gapD * R / (2.0 + 5.0 * b));
        body += vec3(1.0, 0.55, 0.22) * edge * (0.05 + 2.2 * b);
        col = body;
    } else {
        col += hue(t / SONG) * exp(-max(length(q) - 1.0, 0.0) * 7.0) * 0.2 * (0.3 + lv.x) * (1.0 - min(b, 1.0));
    }
    col += hue(rp / 700.0 + t * 0.05) * done * (0.08 + 0.3 * lv.x) * exp(-rp / 160.0);
    // The heat inside shows between the shards.
    col += vec3(1.0, 0.45, 0.15) * b * exp(-rp * rp / (R * R * 0.5)) * (owner < 0 ? 1.0 : 0.15);

    // The line: one turn a song, clockwise from the top.
    float s = fract(atan(p.x, -p.y) / (2.0 * PI)) * SONG;
    float close = smoothstep(SONG - 1.0, SONG - 0.1, t);
    float r0 = lineR(s);
    float slope = (lineR(min(s + 0.05, SONG)) - lineR(max(s - 0.05, 0.0))) / (0.1 * 2.0 * PI / SONG * max(rp, 1.0));
    float wide = abs(rp - r0);
    float d = wide / min(sqrt(1.0 + slope * slope), 4.0);
    float age = t - s;
    if (age >= 0.0) {
        float fresh = exp(-age * 1.6);
        vec3 ink = hue(s / SONG);
        col += ink * (smoothstep(4.2, 2.0, d) * 1.1 + exp(-wide / (12.0 + 16.0 * fresh + 14.0 * close)) * (0.22 + 0.5 * fresh));
        // Under the line, a thread for every eighth of a second: as long as the melody is loud.
        float cell = (floor(s * 8.0) + 0.5) / 8.0;
        float arc = abs(s - cell) * 2.0 * PI / SONG * rp;
        // Once the ring is closed its threads reach in toward the middle.
        float inner = mix(252.0, 70.0 + 60.0 * lv.x, done);
        if (rp > inner && rp < lineR(cell)) col += ink * smoothstep(2.4, 0.8, arc) * (0.07 + 0.2 * fresh + 0.3 * done);
        // Sparks outside it, from the high band.
        float high = level(cell).z;
        float away = lineR(cell) + 12.0 + 52.0 * high * hashf(floor(s * 8.0));
        col += ink * smoothstep(5.0, 1.0, length(vec2(arc, rp - away))) * smoothstep(0.3, 0.8, high) * 0.9;
    } else {
        col += vec3(0.25, 0.27, 0.4) * smoothstep(2.0, 0.5, abs(rp - 268.0)) * 0.35;
    }
    float ha = min(t, SONG) / SONG * 2.0 * PI;
    vec2 head = lineR(min(t, SONG)) * vec2(sin(ha), -cos(ha));
    col += vec3(1.0) * (smoothstep(11.0, 7.0, length(p - head)) + exp(-length(p - head) / 22.0) * 0.6) * (1.0 - close);
    // Each hit leaves a mark on the dial.
    for (int i = 1; i < 24; i++) {
        float a = DRUM[i] / SONG * 2.0 * PI;
        if (t < DRUM[i] || DRUM[i] > SONG) break;
        vec2 dir = vec2(sin(a), -cos(a));
        float along = dot(p, dir), across = abs(dot(p, vec2(dir.y, -dir.x)));
        col += vec3(0.8, 0.85, 1.0) * smoothstep(2.5, 1.0, across) * step(228.0, along) * step(along, 248.0) * 0.6;
    }

    col = col / (1.0 + 0.25 * col);
    col = pow(clamp(col * 1.2, 0.0, 1.0), vec3(1.0 / 2.2));
    col += (fract(52.9829189 * fract(dot(fragCoord, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
