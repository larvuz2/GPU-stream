// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "Me": a phone face up on a night table in a dark room, ringing, its cold light reaching the
// ceiling and an empty chair, with one warm strip under the door behind. The table and the phone are
// one ray-traced plane; the room behind is drawn flat. Loops over five seconds.

const float TAU = 6.2831853;
const float FOCAL = 1900.0;
const vec3 EYE = vec3(0.0, 1.55, 1.75);
const vec3 GLOW = vec3(0.30, 0.85, 0.80);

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

float boxd(vec2 p, vec2 c, vec2 h, float r) {
    vec2 q = abs(p - c) - h + r;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float seg(vec2 p, vec2 a, vec2 b) {
    vec2 ab = b - a;
    return length(p - a - ab * clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0));
}

// Two bursts of ringing in each half of the loop.
float ringing(float t) {
    float u = mod(t, 2.5);
    return smoothstep(0.0, 0.03, u) * smoothstep(0.66, 0.60, u) + smoothstep(0.90, 0.93, u) * smoothstep(1.56, 1.50, u);
}

// The word "Me", in the screen's own units, y running away from the holder.
float name_(vec2 p) {
    vec2 m = p - vec2(-0.075, 0.0);
    float d = min(seg(m, vec2(-0.070, -0.075), vec2(-0.070, 0.075)), seg(m, vec2(0.070, -0.075), vec2(0.070, 0.075)));
    d = min(d, min(seg(m, vec2(-0.070, 0.075), vec2(0.0, -0.020)), seg(m, vec2(0.070, 0.075), vec2(0.0, -0.020))));
    vec2 e = p - vec2(0.102, -0.025);
    float a = atan(e.y, e.x);
    float ring = abs(length(e) - 0.050);
    if (a < 0.0 && a > -0.85) ring = 1.0;
    d = min(d, min(ring, seg(e, vec2(-0.050, 0.0), vec2(0.050, 0.0))));
    return d - 0.013;
}

vec3 screen_(vec2 s, float w, float t) {
    float pulse = 0.82 + 0.18 * sin(TAU * t * 2.0);
    vec3 col = vec3(0.025, 0.11, 0.13) * (0.7 + 0.8 * smoothstep(-0.6, 0.6, s.y));
    float ink = smoothstep(w, -w, name_(s - vec2(0.0, 0.20)));
    // Whoever it is, their picture is blank.
    float head = length(s - vec2(0.0, 0.445)) - 0.085;
    col = mix(col, vec3(0.10, 0.30, 0.32), smoothstep(w, -w, head));
    col = mix(col, vec3(1.35, 1.6, 1.55), ink);
    for (int i = 0; i < 3; i++) {
        float x = -0.09 + 0.09 * float(i);
        col += GLOW * 0.5 * smoothstep(w, -w, length(s - vec2(x, 0.035)) - 0.013) * (0.3 + 0.7 * step(float(i), mod(t * 3.0, 3.0)));
    }
    float beat = fract(t * 1.6);
    for (int i = 0; i < 2; i++) {
        vec2 c = vec2(i == 0 ? -0.155 : 0.155, -0.36);
        vec3 key = i == 0 ? vec3(0.95, 0.07, 0.05) : vec3(0.05, 0.85, 0.25);
        float d = length(s - c) - 0.082;
        col = mix(col, key, smoothstep(w, -w, d));
        if (i == 1) col += key * 0.6 * smoothstep(0.008 + w, 0.0, abs(d - 0.07 * beat)) * (1.0 - beat);
        vec2 q = s - c;
        float handset = abs(length(q - vec2(0.0, i == 0 ? -0.035 : 0.035)) - 0.045) - 0.010;
        handset = max(handset, (i == 0 ? -1.0 : 1.0) * (q.y - (i == 0 ? -0.012 : 0.012)));
        col = mix(col, vec3(1.0), smoothstep(w, -w, handset));
    }
    return col * pulse;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = mod(iTime, 5.0);
    float zoom = 1080.0 / iResolution.x;
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * zoom;
    float ring = ringing(t);
    float light_ = 0.55 + 0.45 * ring * (0.85 + 0.15 * sin(TAU * t * 9.0));
    vec3 fwd = normalize(vec3(0.0, 0.02, 0.0) - EYE);
    vec3 up = cross(vec3(1.0, 0.0, 0.0), fwd);
    vec2 v = (px - vec2(540.0, 1040.0)) / FOCAL;
    vec3 rd = normalize(fwd + vec3(v.x, 0.0, 0.0) - up * v.y);

    // The room: wall, the glow climbing to the ceiling, the door's warm strip, and the chair.
    vec3 col = vec3(0.006, 0.010, 0.016) * (0.6 + 0.8 * fb(px * 0.006));
    float ceilingLine = 330.0 + 0.10 * abs(px.x - 540.0);
    float lit = exp(-length((px - vec2(520.0, 250.0)) / vec2(520.0, 330.0)));
    col += GLOW * light_ * lit * (px.y < ceilingLine ? 0.13 : 0.085) * (0.75 + 0.5 * fb(px * 0.012));
    col += GLOW * light_ * 0.05 * smoothstep(5.0, 0.0, abs(px.y - ceilingLine)) * lit;
    float door = boxd(px, vec2(170.0, 660.0), vec2(105.0, 235.0), 2.0);
    col *= 1.0 - 0.55 * smoothstep(2.0, -2.0, door);
    float strip = boxd(px, vec2(170.0, 897.0), vec2(103.0, 6.0), 3.0);
    col += vec3(1.0, 0.48, 0.14) * (1.6 * smoothstep(2.0, -2.0, strip) + 0.14 * exp(-max(strip, 0.0) / 30.0));
    // Chair: two posts, rails, seat, and legs, rimmed by the phone.
    vec2 q = (px - vec2(855.0, 590.0)) / 1.08;
    q.x += q.y * 0.07;
    float chair = min(seg(q, vec2(-105, -215), vec2(-92, 230)), seg(q, vec2(105, -215), vec2(92, 230))) - 13.0;
    chair = min(chair, boxd(q, vec2(0, -200), vec2(108, 30), 14.0));
    // Three spindles fanning from the seat to a bowed top rail.
    for (int i = -1; i <= 1; i++) {
        chair = min(chair, seg(q, vec2(52.0 * float(i), -190.0), vec2(36.0 * float(i), 45.0)) - 7.0);
    }
    chair = min(chair, seg(q, vec2(-70, -235), vec2(0, -248)) - 11.0);
    chair = min(chair, seg(q, vec2(0, -248), vec2(70, -235)) - 11.0);
    // The seat, seen a little from above.
    float seat = max(abs(q.y - 62.0) - 27.0, abs(q.x + 8.0) - 118.0 - (q.y - 62.0) * 0.9);
    chair = min(chair, seat);
    chair = min(chair, min(seg(q, vec2(-135, 85), vec2(-137, 260)), seg(q, vec2(128, 85), vec2(132, 260))) - 12.0);
    float body = smoothstep(1.5, -1.5, chair);
    col = mix(col, vec3(0.001, 0.002, 0.003), body);
    col += GLOW * light_ * 0.07 * smoothstep(1.5, -1.5, seat);
    col += GLOW * light_ * 0.20 * body * smoothstep(-9.0, -1.0, chair) * smoothstep(40.0, -160.0, q.x + q.y * 0.3);

    // The table and the phone on it.
    if (rd.y < 0.0) {
        float hit = -EYE.y / rd.y;
        vec3 p = EYE + rd * hit;
        float w = hit / FOCAL * zoom * 1.4;
        float table = max(abs(p.x) - 0.78, max(-p.z - 0.70, p.z - 1.4));
        if (table < 0.0) {
            float grain = fb(vec2(p.x * 3.0 + vn(p.xz * 2.0) * 1.5, p.z * 38.0));
            vec3 wood = mix(vec3(0.045, 0.022, 0.012), vec3(0.14, 0.072, 0.032), grain);
            float near = exp(-dot(p.xz * vec2(1.5, 1.1), p.xz * vec2(1.5, 1.1)) * 1.5);
            col = wood * (vec3(0.05, 0.06, 0.09) + GLOW * light_ * near * 2.2 + vec3(0.9, 0.45, 0.15) * 0.10 * exp(-length(p.xz - vec2(-0.9, -0.7)) * 1.6));
            col += GLOW * 0.09 * smoothstep(0.018, 0.0, -table) * light_;
            vec2 shake = vec2(sin(t * 190.0), cos(t * 157.0)) * 0.007 * ring;
            vec2 s = p.xz - shake;
            float a = -0.11 + 0.012 * ring * sin(t * 120.0);
            s = mat2(cos(a), sin(a), -sin(a), cos(a)) * s;
            float body_ = boxd(s, vec2(0.0), vec2(0.335, 0.665), 0.085);
            col *= 1.0 - 0.75 * exp(-max(body_, 0.0) * 30.0) * step(0.0, body_);
            col += GLOW * light_ * 0.20 * exp(-max(body_, 0.0) * 9.0) * step(0.0, body_);
            if (body_ < 0.0) {
                col = vec3(0.004, 0.006, 0.008) + GLOW * 0.20 * smoothstep(-0.018, 0.0, body_);
                float glass = boxd(s, vec2(0.0), vec2(0.305, 0.635), 0.062);
                if (glass < 0.0) col = screen_(vec2(s.x, -s.y), w, t) * (0.65 + 0.35 * ring);
                col = mix(col, vec3(0.003), smoothstep(w, -w, boxd(s, vec2(0.0, -0.59), vec2(0.070, 0.018), 0.018)));
            }
            // The buzz leaving it.
            for (int i = 0; i < 2; i++) {
                float wave = fract(t * 2.2 + 0.5 * float(i));
                float d = abs(body_ - 0.03 - 0.22 * wave);
                col += GLOW * ring * 0.17 * (1.0 - wave) * smoothstep(0.010 + w, 0.0, d);
            }
        }
    }
    col += GLOW * light_ * 0.030 * exp(-length((px - vec2(540.0, 1000.0)) / vec2(380.0, 420.0)));
    fragColor = vec4(finish(col * 1.1, fragCoord, px, t), 1.0);
}
