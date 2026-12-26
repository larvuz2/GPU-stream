// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V51, a soap bubble's last three seconds. A film of water (n = 1.33) of thickness h reflects, at each
// wavelength, 4 r sin^2(d/2) / ((1-r)^2 + 4 r sin^2(d/2)) with d = 4 pi n h cos(theta_t) / lambda. The
// spectrum is integrated beforehand: make.py writes FILM[] (color by optical path n h cos) and RIM[]
// (angle of the hole's edge over the burst), and puts them in place of the include line.
// Coordinates are pixels of a 1080x1920 frame, y down.

#include "table.glsl"

#define PI 3.14159265359

const vec2 CENTER = vec2(525.0, 872.0);
const float RADIUS = 455.0;
const float TILT = 0.62;
const float DRAIN = 13.2;
const float BURST = 13.6;
const float BURST_LAST = 3.8;
const float AGAIN = 17.7;

vec3 filmColor(float path) {
    float x = clamp(path / FILM_REACH, 0.0, 1.0) * float(FILM_SIZE - 1);
    int i = int(min(floor(x), float(FILM_SIZE - 2)));
    return mix(FILM[i], FILM[i + 1], x - float(i));
}

float rimAngle(float t) {
    float x = clamp((t - BURST) / BURST_LAST, 0.0, 1.0) * float(RIM_SIZE - 1);
    int i = int(min(floor(x), float(RIM_SIZE - 2)));
    return mix(RIM[i], RIM[i + 1], x - float(i));
}

// Thickness in nanometers at point q of the bubble (object space, +y the top) after `x` of its 3 s.
float thickness(vec3 q, float x, float t) {
    float s = acos(clamp(q.y, -1.0, 1.0)) / PI;
    float turn = 0.16 * t + 1.6 * q.y * sin(0.23 * t);
    vec3 p = q;
    p.xz = mat2(cos(turn), -sin(turn), sin(turn), cos(turn)) * p.xz;
    vec3 w = vec3(gradientNoise(p * 2.1 + vec3(0.0, 0.22 * t, 1.7)),
                  gradientNoise(p * 2.1 + vec3(4.1, 0.22 * t, 0.0)),
                  gradientNoise(p * 2.1 + vec3(0.0, 0.22 * t, 7.9)));
    float swirl = gradientNoise((p + 0.55 * w) * 3.2 + vec3(0.0, 0.35 * t, 0.0));
    float fine = gradientNoise((p + 0.7 * w) * 8.0 + vec3(0.0, 0.5 * t, 0.0));
    float level = s + 0.085 * swirl + 0.035 * fine;
    float black = mix(-0.22, 0.31, pow(x, 1.25));
    float thick = mix(250.0, 110.0, x) + mix(800.0, 650.0, x) * max(level - black, 0.0);
    // Thin patches rise into the black film's edge as round islands.
    float islands = smoothstep(0.34, 0.46, gradientNoise((p + 0.2 * w) * 9.0 - vec3(0.0, 0.9 * t, 0.0)))
                  * (1.0 - smoothstep(0.0, 0.16, level - black)) * smoothstep(0.2, 0.5, x);
    thick = mix(thick, 24.0, islands);
    return mix(14.0, thick, smoothstep(-0.006, 0.006, level - black));
}

vec3 softbox(vec3 d, vec3 toward, vec2 size, float soft) {
    vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), toward));
    vec3 up = cross(toward, right);
    vec2 a = vec2(dot(d, right), dot(d, up)) / max(dot(d, toward), 0.05);
    vec2 e = abs(a) - size;
    float out_ = length(max(e, 0.0)) + min(max(e.x, e.y), 0.0);
    return vec3((1.0 - smoothstep(-soft, soft, out_)) * step(0.0, dot(d, toward)));
}

// The room the bubble mirrors: a pale dome that is brighter above, and two windows.
vec3 room(vec3 d) {
    float dome = 3.2 + 2.6 * smoothstep(-0.7, 0.9, d.y) - 1.3 * smoothstep(0.3, 1.0, d.z);
    vec3 light = vec3(dome) * mix(0.3, 1.0, smoothstep(-1.0, 0.1, d.z));
    light += 11.0 * softbox(d, normalize(vec3(-0.75, 0.55, 0.45)), vec2(0.2, 0.3), 0.04);
    light += 6.0 * softbox(d, normalize(vec3(0.85, -0.25, 0.35)), vec2(0.07, 0.38), 0.03);
    return light;
}

vec3 toObject(vec3 p) {
    return vec3(p.x, cos(TILT) * p.y + sin(TILT) * p.z, -sin(TILT) * p.y + cos(TILT) * p.z);
}

// Light that one side of the bubble sends to the eye, and in w its thickness in nm, 0 where it is torn away.
vec4 skin(vec3 p, float x, float t, float hole) {
    vec3 q = toObject(p);
    float angle = acos(clamp(q.y, -1.0, 1.0));
    float ragged = hole + (hole > 0.0 ? 0.035 * gradientNoise(q * 14.0) * min(hole * 3.0, 1.0) : 0.0);
    if (t >= BURST && angle < ragged) return vec4(0.0);
    float h = thickness(q, x, t);
    float facing = abs(p.z);
    float inside = sqrt(1.0 - (1.0 - facing * facing) / (1.33 * 1.33));
    float r = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
    vec3 c = 4.0 * r * filmColor(1.33 * h * inside);
    vec3 reflectance = c / ((1.0 - r) * (1.0 - r) + c);
    vec3 n = p.z < 0.0 ? -p : p;
    vec3 light = reflectance * room(reflect(vec3(0.0, 0.0, -1.0), n));
    if (t >= BURST && hole > 0.0) {
        // The water the edge has swept up: a bright bead along it.
        float edge = angle - ragged;
        float bead = exp(-edge * edge / 0.0005) * min(hole * 5.0, 1.0);
        light += bead * vec3(0.55, 0.72, 0.9) * (0.55 + 0.45 * gradientNoise(q * 40.0));
    }
    return vec4(light, h);
}

vec3 picture(vec2 at, float t) {
    vec2 v = (at - CENTER) / RADIUS;
    v.y = -v.y;
    vec3 color = vec3(0.0045, 0.0055, 0.011) + vec3(0.008, 0.009, 0.022) * exp(-dot(v, v) * 0.55);
    // After the burst a second bubble swells into the same place, young and thick again.
    if (t >= AGAIN) {
        float a = min((t - AGAIN) / 1.3, 1.0) - 1.0;
        v /= max(1.0 + 2.2 * a * a * a + 1.2 * a * a, 0.001);
        t = t - AGAIN + 1.0;
    }
    float x = clamp(t / DRAIN, 0.0, 1.0);
    float hole = t >= BURST ? rimAngle(t) : 0.0;
    float wobble = 0.018 * sin(5.1 * t) * exp(-0.12 * t) + 0.008 * sin(3.3 * t);
    float lobe = atan(v.y, v.x);
    float shape = 1.0 + wobble * cos(2.0 * lobe) + 0.006 * sin(3.0 * lobe + 2.0 * t);
    float r = length(v) / shape;
    if (r < 1.0) {
        vec2 u = v / shape;
        float z = sqrt(1.0 - r * r);
        float cover = smoothstep(1.0, 1.0 - 2.5 / RADIUS, r);
        vec4 back = skin(vec3(u, -z), x, t, hole);
        vec4 front = skin(vec3(u, z), x, t, hole);
        // Where the near skin turns black the far side is dimmed with it, so the patch reads black.
        float veil = front.w > 0.0 ? smoothstep(25.0, 120.0, front.w) : 1.0;
        color = mix(color, color * veil, cover) + (front.rgb + 0.38 * veil * back.rgb) * cover;
    }
    return color;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float scale = iResolution.y / 1920.0;
    vec2 at = vec2(fragCoord.x, iResolution.y - fragCoord.y) / scale;
    vec3 color = picture(at, iTime);
    fragColor = vec4(linearToSrgb(tonemapAgXPunchy(color)) + ditherTPDF(fragCoord, iFrame), 1.0);
}
