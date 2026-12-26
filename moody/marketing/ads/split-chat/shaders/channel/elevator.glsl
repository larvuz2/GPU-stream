// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "Floor -2": the inside of a lift, facing its doors. The indicator counts down past zero, the car
// stops, and the doors start to part on red light. Loops over five seconds; drawn flat, with the
// walls and floor in one-point perspective. Pixels are of a 1080x1920 frame, y downward.

float hsh(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float vn(vec2 p) {
    vec2 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + 1.0), f.x), f.y);
}

float fb(vec2 p) {
    return 0.5 * vn(p) + 0.27 * vn(p * 2.13 + 3.1) + 0.15 * vn(p * 4.37 + 7.7) + 0.08 * vn(p * 9.1 + 1.3);
}

// Filmic curve, vignette round (0.5, 0.58), and grain.
vec3 finish(vec3 col, vec2 fragCoord, vec2 px, float t) {
    col = clamp(col * (2.51 * col + 0.03) / (col * (2.43 * col + 0.59) + 0.14), 0.0, 1.0);
    col = pow(col, vec3(1.0 / 2.2));
    vec2 v = fragCoord / iResolution.xy - vec2(0.5, 0.58);
    col *= 1.0 - 0.55 * smoothstep(0.08, 0.55, dot(v, v * vec2(1.5, 0.85)));
    return col + (hsh(floor(px * 0.5) + fract(t * 7.31) * 400.0) - 0.5) * 0.026;
}

const vec4 DOORS = vec4(225.0, 620.0, 855.0, 1400.0); // left, top, right, bottom
const vec3 RED = vec3(1.0, 0.035, 0.015);

float boxd(vec2 p, vec2 c, vec2 h) {
    vec2 q = abs(p - c) - h;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0);
}

// A seven-segment figure, segments a to g in the mask's bits.
float figure(vec2 p, int mask) {
    float d = 1e4;
    for (int i = 0; i < 7; i++) {
        if (((mask >> i) & 1) == 0) continue;
        vec2 c = i == 0 ? vec2(0, -62) : i == 1 ? vec2(33, -31) : i == 2 ? vec2(33, 31)
               : i == 3 ? vec2(0, 62) : i == 4 ? vec2(-33, 31) : i == 5 ? vec2(-33, -31) : vec2(0, 0);
        bool flat_ = i == 0 || i == 3 || i == 6;
        d = min(d, boxd(p, c, flat_ ? vec2(24, 3) : vec2(3, 24)) - 4.0);
    }
    return d;
}

float opening(float t) {
    return (smoothstep(3.05, 3.35, t) * 0.22 + smoothstep(3.55, 4.7, t) * 0.78) * (1.0 - step(4.82, t));
}

vec3 steel(vec2 p, float base) {
    float brush = vn(vec2(p.x * 0.9, p.y * 0.012)) * 0.6 + vn(vec2(p.x * 0.23, p.y * 0.004)) * 0.6;
    return vec3(0.135, 0.140, 0.145) * base * (0.62 + 0.6 * brush) * (0.90 + 0.2 * fb(p * 0.008));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = mod(iTime, 5.0);
    float zoom = 1080.0 / iResolution.x;
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * zoom;
    // The car shudders while it travels and jolts as it stops.
    float moving = 1.0 - step(2.55, t);
    float jolt = t > 2.55 ? exp(-(t - 2.55) * 9.0) * sin((t - 2.55) * 40.0) : 0.0;
    vec2 p = px + vec2(sin(t * 61.0) * 1.2, sin(t * 47.0) * 2.0) * moving + vec2(0.0, 16.0 * jolt);
    float flick = 1.0 - 0.75 * (step(1.93, t) * step(t, 2.0) + step(2.07, t) * step(t, 2.11) + step(2.58, t) * step(t, 2.70));
    float open_ = opening(t);
    float half_ = 250.0 * open_;
    float lampLight = 0.78 * flick * (1.0 - 0.55 * open_);
    vec3 warm = vec3(1.0, 0.68, 0.36);

    // The end wall around the doors.
    vec3 col = steel(p, 0.40) * warm * lampLight * (0.30 + 1.1 * exp(-length((p - vec2(540, 210)) / vec2(520, 600))));
    // The car's side walls, floor and ceiling, meeting the end wall's edges.
    vec2 c = vec2(540.0, 900.0);
    vec2 n = (p - c) / vec2(455.0, p.y < c.y ? 640.0 : 500.0);
    float depth = max(abs(n.x), abs(n.y));
    if (depth > 1.0) {
        float z = 1.0 / depth;
        if (abs(n.x) > abs(n.y)) {
            vec2 w = vec2(z * 900.0, (p.y - c.y) * z);
            col = steel(w.xy * vec2(0.6, 1.0), 0.34) * warm * lampLight * (0.25 + 0.75 * z);
            col *= 1.0 - 0.7 * smoothstep(5.0, 0.0, abs(mod(w.x, 190.0) - 95.0) * depth);
            float rail = smoothstep(17.0, 9.0, abs(w.y - 120.0));
            col = mix(col, vec3(0.55, 0.42, 0.25) * lampLight * z * (0.4 + smoothstep(14.0, -8.0, w.y - 120.0)), rail);
        } else if (n.y > 0.0) {
            vec2 f = vec2((p.x - c.x) * z, z * 1300.0);
            float tile = hsh(floor(f / 105.0));
            col = vec3(0.040, 0.030, 0.026) * (0.6 + 0.8 * fb(f * 0.03) + 0.3 * tile) * (0.4 + lampLight);
            col += warm * 0.018 * lampLight * exp(-abs(p.x - c.x) / 260.0);
        } else {
            col = vec3(0.020, 0.017, 0.015) * (0.5 + lampLight);
        }
        col *= 1.0 - 0.6 * smoothstep(0.035, 0.0, depth - 1.0);
    }
    // The ceiling lamp.
    float lampBox = boxd(p, vec2(540, 112), vec2(150, 9));
    col += warm * lampLight * (1.9 * smoothstep(4.0, -4.0, lampBox) + 0.10 * exp(-max(lampBox, 0.0) / 70.0));

    // Frame and doors.
    float frame = boxd(p, vec2(540, 1010), vec2(343, 418));
    if (frame < 0.0) col = steel(p * vec2(0.3, 1.0), 0.75) * warm * lampLight * (0.55 + 0.45 * smoothstep(-28.0, 0.0, frame));
    float inside = boxd(p, vec2(540, 1010), vec2(315, 390));
    if (inside < 0.0) {
        float fromSeam = abs(p.x - 540.0);
        if (fromSeam < half_) {
            // Past the doors: a red corridor with no end to it.
            vec2 q = (p - vec2(540, 1010)) / vec2(315, 390);
            float far = max(abs(q.x) * 2.6, abs(q.y));
            float smoke = fb(vec2(q.x * 4.0, q.y * 2.5 - t * 0.35));
            vec3 hall = RED * (0.10 + 2.3 * exp(-far * 3.4)) * (0.55 + 0.9 * smoke);
            hall *= 0.65 + 0.35 * step(0.16, fract(1.6 / max(far, 0.08)));
            col = mix(hall, vec3(1.0, 0.28, 0.10) * 2.2, exp(-dot(q * vec2(7.0, 2.6), q * vec2(7.0, 2.6))));
        } else {
            float local = fromSeam - half_;
            vec2 dp = vec2(p.x - sign(p.x - 540.0) * half_, p.y);
            col = steel(dp, 0.95) * warm * lampLight * (0.45 + 0.85 * exp(-length((p - vec2(540, 700)) / vec2(330, 620))));
            col *= 0.55 + 0.45 * smoothstep(0.0, 40.0, -inside);
            col += warm * lampLight * 0.055 * exp(-pow((dp.x - 390.0) / 45.0, 2.0));
            col += RED * open_ * (1.6 * exp(-local / 7.0) + 0.16 * exp(-local / 90.0));
            col *= 1.0 - 0.85 * smoothstep(3.0, 0.5, local) * (1.0 - step(0.001, open_));
        }
    }
    // Red spilling over the floor and into the air.
    if (p.y > DOORS.w) {
        float z = (p.y - DOORS.w) / 500.0;
        float fan = smoothstep(half_ * (1.0 + 2.2 * z) + 40.0, half_ * (1.0 + 2.2 * z) - 30.0, abs(p.x - 540.0));
        col += RED * fan * min(open_ * 2.5, 1.0) * 0.55 * exp(-z * 1.5);
    }
    col += RED * open_ * 0.085 * exp(-length((p - vec2(540, 1050)) / vec2(300, 620)));

    // The indicator: 2, 1, 0, -1, -2.
    float panel = boxd(p, vec2(540, 455), vec2(150, 100)) - 12.0;
    if (panel < 0.0) col = vec3(0.004, 0.003, 0.003) + vec3(0.05) * smoothstep(-5.0, 0.0, panel);
    int floorAt = t < 0.55 ? 2 : t < 1.15 ? 1 : t < 1.75 ? 0 : t < 2.45 ? -1 : -2;
    if (t >= 4.82) floorAt = 2;
    int mask = abs(floorAt) == 2 ? 0x5B : abs(floorAt) == 1 ? 0x06 : 0x3F;
    vec2 g = p - vec2(540, 455);
    g.x += g.y * 0.07;
    float d = figure(g - vec2(floorAt < 0 ? 40.0 : 0.0, 0.0), mask);
    if (floorAt < 0) d = min(d, boxd(g, vec2(-58, 0), vec2(24, 4)) - 4.0);
    float blink = floorAt == -2 && t > 2.45 ? 0.55 + 0.45 * step(0.4, fract((t - 2.45) * 2.2)) : 1.0;
    vec3 ink = floorAt < 0 ? RED * 1.4 + vec3(0.0, 0.02, 0.0) : vec3(1.0, 0.45, 0.08);
    col += ink * blink * (2.4 * smoothstep(2.5, -2.5, d) + 0.22 * exp(-max(d, 0.0) / 18.0));
    // Arrow pointing down while it travels.
    vec2 a = p - vec2(540, 315);
    float arrow = max(abs(a.x) * 0.9 + a.y - 22.0, -a.y - 18.0);
    col += ink * moving * step(0.35, fract(t * 1.8)) * (1.5 * smoothstep(2.0, -2.0, arrow) + 0.08 * exp(-max(arrow, 0.0) / 20.0));
    fragColor = vec4(finish(col, fragCoord, px, t), 1.0);
}
