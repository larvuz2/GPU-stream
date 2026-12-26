// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "The last window": a tower block's face running away into a rainy night, its lit windows going
// dark from the far end towards us until only one, with somebody standing in it, is left. Loops over
// five seconds. Pixels are those of a 1080x1920 frame, y downward; the wall is a single plane.

const float TAU = 6.2831853;
const float FOCAL = 1500.0;
const float HORIZON = 1110.0;
const vec3 A = vec3(-0.20, 1.12, -3.55);    // the last window's center
const vec3 U = vec3(0.3511, 0.0, -0.9363); // along the wall, away from us
const vec3 N = vec3(0.9363, 0.0, 0.3511);  // out of the wall
const vec2 CELL = vec2(1.34, 1.52);
const float ROOF = 7.0;                    // the top row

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

// How lit the window of a cell is: 1 burning, 0 out.
float burning(vec2 cell, float t) {
    bool last = cell == vec2(0.0);
    if (!last && hsh(cell + 17.0) < 0.22 && length(cell) > 1.5) return 0.0;
    float far = max(cell.x, 0.0) + abs(cell.y) * 1.5 + max(-cell.x, 0.0) * 3.0;
    float off = 0.25 + 3.15 * pow(clamp(1.0 - (far - 1.0) / 19.0, 0.0, 1.0), 1.25) + 0.16 * hsh(cell);
    if (last) off = 4.55;
    float d = t - off;
    float on = d < 0.0 ? 1.0 : d < 0.05 ? 0.15 : d < 0.11 ? 0.7 : 0.0;
    // Everything comes back for the next round.
    float back = last ? 4.82 : 4.80 + 0.12 * hsh(cell + 5.0);
    return max(on, smoothstep(back, back + 0.06, t));
}

vec3 sky(vec3 rd, float t) {
    float h = max(rd.y, 0.0);
    vec3 c = mix(vec3(0.085, 0.060, 0.062), vec3(0.008, 0.012, 0.028), smoothstep(0.0, 0.65, h));
    vec2 q = vec2(rd.x, rd.y * 1.7) / max(-rd.z, 0.3);
    float cloud = fb(q * 2.6 + vec2(0.06 * sin(TAU * t / 5.0), 0.0));
    c *= 0.55 + 1.1 * cloud;
    return c;
}

// The room seen in one window; q is in wall units from the window's center.
vec3 interior(vec2 cell, vec2 q, float soft) {
    float kind = hsh(cell + 2.0);
    bool last = cell == vec2(0.0);
    vec3 warm = last ? vec3(1.00, 0.58, 0.22)
              : kind < 0.62 ? vec3(1.0, 0.55, 0.20) : kind < 0.82 ? vec3(1.0, 0.76, 0.46) : vec3(0.45, 0.66, 0.95);
    vec2 lamp = vec2((hsh(cell + 4.0) - 0.5) * 0.5, 0.22);
    if (last) lamp = vec2(0.02, 0.24);
    float glow = 0.42 + 0.95 * exp(-dot(q - lamp, q - lamp) * (last ? 3.6 : 6.0));
    vec3 c = warm * glow * (last ? 1.05 : 0.30 + 0.30 * hsh(cell + 8.0));
    c *= 0.75 + 0.5 * vn(q * 9.0 + cell * 3.0);
    // Curtains drawn part way.
    float side = last ? 0.33 : 0.20 + 0.22 * hsh(cell + 6.0);
    float fold = 0.5 + 0.5 * sin(q.x * 55.0 + 2.0 * sin(q.y * 3.0));
    float curtain = smoothstep(side - 0.02 - soft, side + soft, abs(q.x) + 0.03 * sin(q.y * 4.0 + kind * 9.0) * step(0.0, q.x));
    c = mix(c, warm * vec3(0.36, 0.17, 0.12) * (0.55 + 0.6 * fold), curtain);
    // A shelf, a picture, something lived with.
    float shelf = step(abs(q.y + 0.04), 0.014) * step(0.14, q.x) * step(q.x, 0.34);
    float thing = step(abs(q.y - 0.03), 0.055) * step(abs(q.x - 0.24), 0.04);
    float frame = step(abs(q.y - 0.14), 0.085) * step(abs(q.x + 0.22), 0.07);
    c *= 1.0 - (0.55 * max(shelf, thing) + 0.35 * frame) * (1.0 - curtain);
    if (last) {
        // Somebody, quite still, looking out.
        vec2 p = q - vec2(-0.015, 0.0);
        float head = length((p - vec2(0.004, 0.068)) * vec2(1.08, 0.98)) - 0.090;
        float neck = length(max(abs(p - vec2(0.0, -0.035)) - vec2(0.030, 0.050), 0.0)) - 0.008;
        // Sloped shoulders over a torso that widens into the sill.
        vec2 s = vec2(abs(p.x), p.y + 0.075);
        float shoulder = length(s / vec2(0.175, 0.085) + vec2(0.0, 0.85)) * 0.085 - 0.085;
        float body = max(abs(p.x) - 0.150 - 0.02 * smoothstep(-0.2, -0.5, p.y), max(p.y + 0.145, -p.y - 0.7));
        float d = min(min(head, neck), min(shoulder, body));
        c = mix(vec3(0.012, 0.006, 0.004), c, smoothstep(-soft, soft + 0.004, d));
    }
    return c;
}

// The wall at (u, v); w is the width of a pixel on it, in wall units.
vec3 wall(vec2 uv, float w, float t) {
    vec2 cell = floor(uv / CELL + 0.5);
    vec2 q = uv - cell * CELL;
    bool last = cell == vec2(0.0);
    vec2 half_ = last ? vec2(0.48, 0.56) : vec2(0.40, 0.48);
    float streak = vn(vec2(uv.x * 9.0, uv.y * 0.7));
    vec3 conc = vec3(0.022, 0.026, 0.038) * (0.55 + 0.9 * fb(uv * 3.0)) * (1.0 - 0.45 * smoothstep(0.5, 0.8, streak));
    vec3 c = conc;
    // Floor slabs jutting out, wet along the lip.
    float slab = q.y + CELL.y * 0.5 - 0.09;
    c += vec3(0.028, 0.040, 0.068) * smoothstep(0.030 + w, 0.0, abs(slab));
    c *= 1.0 - 0.6 * smoothstep(0.10, 0.0, -slab) * step(slab, -0.03);
    c *= 1.0 - 0.45 * smoothstep(0.035 + w, 0.0, abs(abs(q.x) - CELL.x * 0.5));
    // Light spilling from the window and its neighbor below onto the concrete.
    float lit = burning(cell, t);
    float above = burning(cell + vec2(0.0, 1.0), t);
    vec3 spillColor = vec3(1.0, 0.52, 0.18);
    vec2 o = max(abs(q) - half_, 0.0);
    c += spillColor * lit * 0.085 * exp(-length(o) * 8.0);
    c += spillColor * above * 0.050 * exp(-abs(q.y - CELL.y * 0.5) * 7.0) * smoothstep(0.6, 0.1, abs(q.x));
    float d = max(abs(q.x) - half_.x, abs(q.y) - half_.y);
    // Reveal and sill.
    c = mix(c, conc * 0.4 + spillColor * lit * 0.12, smoothstep(w, -w, d - 0.055));
    float sill = smoothstep(w, -w, max(abs(q.x) - half_.x - 0.07, abs(q.y + half_.y + 0.055) - 0.025));
    c = mix(c, vec3(0.040, 0.050, 0.072) + spillColor * lit * 0.30, sill);
    float glass = smoothstep(w, -w, d);
    if (glass > 0.0) {
        vec3 dark = vec3(0.008, 0.013, 0.028) + vec3(0.030, 0.040, 0.068) * smoothstep(0.25, 0.9, fb((uv + vec2(q.y, -q.x) * 0.5) * 2.1));
        vec3 pane = mix(dark, interior(cell, q, max(w, 0.006)), lit);
        float bar = min(abs(q.x - (last ? 0.20 : 0.0)), abs(q.y - half_.y * 0.46));
        bar = min(bar, -d);
        pane *= 0.10 + 0.90 * smoothstep(0.014 - w, 0.014 + w, bar);
        // Water running down the glass.
        vec2 g = vec2(q.x * 26.0 + cell.x * 7.0, q.y * 2.2 + cell.y * 3.0);
        float lane = floor(g.x);
        float run = fract(g.y * 0.5 + t * 0.4 * (1.0 + floor(hsh(vec2(lane, 3.0)) * 2.0)) + hsh(vec2(lane, 9.0)));
        float drop = smoothstep(0.30, 0.05, abs(fract(g.x) - 0.5)) * smoothstep(0.86, 0.99, run) * step(0.6, hsh(vec2(lane, 1.0)));
        pane += (pane * 0.7 + vec3(0.02, 0.03, 0.05)) * drop * smoothstep(0.02, 0.008, w);
        c = mix(c, pane, glass);
    }
    return c;
}

float rain(vec2 px, float t, float scale, float speed, float seed) {
    vec2 p = px;
    p.x += p.y * 0.13;
    vec2 g = p / vec2(scale, scale * 17.0);
    float lane = floor(g.x);
    // A whole number of cells per loop keeps the fall seamless.
    float fall = g.y - t / 5.0 * speed + hsh(vec2(lane, seed));
    vec2 id = vec2(lane, mod(floor(fall), speed));
    float f = fract(fall);
    float x = abs(fract(g.x) - 0.2 - 0.6 * hsh(id + seed));
    float line = smoothstep(1.2 / scale + 0.03, 0.0, x);
    return line * smoothstep(0.0, 0.30, f) * smoothstep(0.55, 0.30, f) * step(0.45, hsh(id + seed + 4.0));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = mod(iTime, 5.0);
    float zoom = 1080.0 / iResolution.x;
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * zoom;
    // Breathing closer to the last window as the others die.
    float push = 1.0 + 0.09 * (0.5 - 0.5 * cos(TAU * t / 5.0));
    vec2 aim = vec2(540.0 + FOCAL * A.x / -A.z, HORIZON - FOCAL * A.y / -A.z);
    vec2 sp = aim + (px - aim) / push;
    vec3 rd = normalize(vec3((sp.x - 540.0) / FOCAL, (HORIZON - sp.y) / FOCAL, -1.0));
    vec3 col = sky(rd, t);
    // A farther block, with a few windows of its own.
    vec2 b = vec2(sp.x - 700.0, HORIZON - sp.y);
    if (b.x > 0.0 && b.y < 640.0) {
        vec2 id = floor(b / vec2(34.0, 40.0));
        vec2 f = fract(b / vec2(34.0, 40.0));
        col = vec3(0.022, 0.022, 0.034);
        float on = step(0.86, hsh(id + 41.0)) * step(t, 0.3 + 3.0 * hsh(id + 2.0)) + step(0.86, hsh(id + 41.0)) * step(4.85, t);
        col += vec3(0.30, 0.17, 0.07) * on * step(abs(f.x - 0.5), 0.22) * step(abs(f.y - 0.5), 0.2);
    }
    float hit = dot(A, N) / dot(rd, N);
    float depth = 40.0;
    if (hit > 0.0) {
        vec3 p = rd * hit;
        vec2 uv = vec2(dot(p - A, U), p.y - A.y);
        float w = hit / (FOCAL * push) * zoom * 1.3 / max(abs(dot(rd, N)), 0.12);
        if (uv.y < ROOF * CELL.y + 0.75 && uv.x < 60.0) {
            vec3 c = wall(uv, min(w, 0.3), t);
            c += vec3(0.07, 0.09, 0.14) * step(ROOF * CELL.y + 0.66, uv.y);
            float mist = 1.0 - exp(-max(hit - 5.0, 0.0) * 0.040);
            col = mix(c, vec3(0.050, 0.043, 0.060), mist);
            depth = hit;
        }
    }
    // Street level: wet ground giving the lit windows back.
    float ground = -1.6 / min(rd.y, -1e-3);
    if (rd.y < 0.0 && ground < depth) {
        vec3 p = rd * ground;
        float ripple = (vn(p.xz * vec2(7.0, 3.0) + vec2(0.0, 2.0 * sin(TAU * t / 5.0))) - 0.5) * 0.032;
        vec3 r = normalize(vec3(rd.x + ripple * 0.3, -rd.y + ripple, rd.z));
        float t2 = dot(A - p, N) / dot(r, N);
        vec3 back = vec3(0.01, 0.012, 0.022);
        if (t2 > 0.0) {
            vec3 hp = p + r * t2;
            back = wall(vec2(dot(hp - A, U), hp.y - A.y), 0.12, t);
        }
        col = vec3(0.004, 0.005, 0.009) + back * 0.24;
    }
    // Glow round the last window through the wet air.
    float lit = burning(vec2(0.0), t);
    vec2 d = (sp - aim) / vec2(1.0, 1.15);
    col += vec3(1.0, 0.48, 0.15) * lit * (0.055 * exp(-length(d) / 190.0) + 0.020 * exp(-length(d) / 520.0))
         * (0.6 + 0.8 * smoothstep(2.6, 3.6, t));
    float glowing = 0.25 + 0.75 * lit * exp(-length(px - aim) / 420.0);
    vec3 drops = vec3(0.34, 0.42, 0.62) * (0.4 + glowing) + vec3(0.5, 0.25, 0.05) * lit * exp(-length(px - aim) / 250.0);
    col += drops * (rain(px, t, 16.0, 7.0, 1.0) * 0.10 + rain(px, t, 29.0, 6.0, 7.0) * 0.15
                    + rain(px + 300.0, t, 61.0, 4.0, 13.0) * 0.20);
    col *= 1.08;
    col = clamp(col * (2.51 * col + 0.03) / (col * (2.43 * col + 0.59) + 0.14), 0.0, 1.0);
    col = pow(col, vec3(1.0 / 2.2));
    vec2 v = fragCoord / iResolution.xy - vec2(0.48, 0.60);
    col *= 1.0 - 0.6 * smoothstep(0.06, 0.55, dot(v, v * vec2(1.5, 0.85)));
    col += (hsh(floor(px * 0.5) + fract(t * 7.31) * 400.0) - 0.5) * 0.028;
    fragColor = vec4(col, 1.0);
}
