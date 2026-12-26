// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
// V05: a city from one equation. The tower on the square (x, y) of a grid is as high as the remainder of
// x*x + y*y after N. Nothing else places or sizes a building. N is 23, then a wave from the middle makes it
// 61. The grid is walked cell by cell (Amanatides and Woo's traversal) and each cell's one box is hit in
// closed form, so no tower is missed however far the ray runs. Before the view from above, the city lies flat
// and two towers are built by the rule, one floor for each unit of the remainder: 41 - 23 = 18 floors on
// (5, 4), then 58 - 23 - 23 = 12 on (3, 7).

const float FIRST = 23.0;
const float SECOND = 61.0;
const float TURN = 14.2;
const ivec2 ONE = ivec2(5, 4);
const ivec2 TWO = ivec2(3, 7);
const float FLOOR = 4.2 / (FIRST - 1.0);
const vec3 MARK = vec3(0.55, 1.0, 0.05);
const float TALL = 4.2;
const float TOP = TALL + 0.2;

float ease(float a, float b, float t) { return smoothstep(a, b, t); }

// The share of its full height that a remainder is, for the tower at `c`, with the wave of the new N.
float share(ivec2 c) {
    float r = length(vec2(c));
    int s = c.x * c.x + c.y * c.y;
    float old = float(s % int(FIRST)) / (FIRST - 1.0);
    float next = float(s % int(SECOND)) / (SECOND - 1.0);
    return mix(old, next, ease(0.0, 0.55, iTime - TURN - r * 0.045));
}

// How far the city is laid flat so that single towers can be built.
float focus() { return ease(3.2, 4.1, iTime) * (1.0 - ease(8.1, 9.0, iTime)); }

// The floors standing on a chosen tower's square.
float floorsOf(ivec2 c) {
    if (c == ONE) return 18.0 * clamp((iTime - 5.0) / 1.2, 0.0, 1.0);
    if (c == TWO) return 12.0 * clamp((iTime - 6.9) / 0.9, 0.0, 1.0);
    return 0.0;
}

// The light on the squares walked to reach a tower: x along one axis, then y along the other.
float path(ivec2 c, ivec2 goal, float from) {
    int step = -1;
    if (c.y == 0 && c.x >= 0 && c.x <= goal.x) step = c.x;
    if (c.x == goal.x && c.y > 0 && c.y <= goal.y) step = goal.x + c.y;
    if (step < 0) return 0.0;
    return ease(0.0, 0.15, iTime - from - float(step) * 0.07);
}

float height(ivec2 c) {
    float grow = mix(0.3, 1.0, ease(0.0, 1.0, (iTime + 0.5 - length(vec2(c)) * 0.07) / 1.6));
    float built = c == ONE || c == TWO ? 0.12 + floorsOf(c) * FLOOR : 0.12;
    return mix(0.12 + TALL * share(c) * grow, built, focus());
}

vec3 ramp(float v) {
    vec3 a = vec3(0.012, 0.016, 0.085), b = vec3(0.09, 0.05, 0.46), c = vec3(0.85, 0.04, 0.34),
         d = vec3(1.0, 0.36, 0.03), e = vec3(1.0, 0.86, 0.48);
    float x = v * 4.0;
    vec3 col = mix(a, b, clamp(x, 0.0, 1.0));
    col = mix(col, c, clamp(x - 1.0, 0.0, 1.0));
    col = mix(col, d, clamp(x - 2.0, 0.0, 1.0));
    return mix(col, e, clamp(x - 3.0, 0.0, 1.0));
}

// The nearest tower or the ground along the ray: its distance, the face's normal, and the cell.
float walk(vec3 ro, vec3 rd, int steps, out vec3 nor, out ivec2 cell) {
    vec3 inv = 1.0 / (rd + vec3(1e-6));
    float start = ro.y > TOP ? (TOP - ro.y) * inv.y : 0.0;
    float ground = -ro.y * inv.y;
    nor = vec3(0.0, 1.0, 0.0);
    cell = ivec2(0);
    if (start < 0.0) return 1e5;
    vec2 p = ro.xz + rd.xz * start;
    ivec2 c = ivec2(floor(p + 0.5));
    ivec2 way = ivec2(sign(rd.xz));
    vec2 next = (vec2(c) + 0.5 * sign(rd.xz) - ro.xz) * inv.xz;
    for (int i = 0; i < steps; i++) {
        float h = height(c);
        vec3 lo = vec3(float(c.x) - 0.39, 0.0, float(c.y) - 0.39);
        vec3 hi = vec3(float(c.x) + 0.39, h, float(c.y) + 0.39);
        vec3 t0 = (lo - ro) * inv, t1 = (hi - ro) * inv;
        vec3 mn = min(t0, t1), mx = max(t0, t1);
        float tn = max(mn.x, max(mn.y, mn.z)), tf = min(mx.x, min(mx.y, mx.z));
        if (tn < tf && tn > 0.0) {
            cell = c;
            nor = tn == mn.y ? vec3(0.0, -sign(rd.y), 0.0) : tn == mn.x ? vec3(-sign(rd.x), 0.0, 0.0) : vec3(0.0, 0.0, -sign(rd.z));
            return tn;
        }
        if (next.x < next.y) {
            if (rd.y > 0.0 && ro.y + rd.y * next.x > TOP) break;
            next.x += abs(inv.x);
            c.x += way.x;
        } else {
            if (rd.y > 0.0 && ro.y + rd.y * next.y > TOP) break;
            next.y += abs(inv.z);
            c.y += way.y;
        }
        if (ground > 0.0 && min(next.x - abs(inv.x), next.y - abs(inv.z)) > ground + 2.0) break;
    }
    if (ground > 0.0) {
        cell = ivec2(floor(ro.xz + rd.xz * ground + 0.5));
        return ground;
    }
    return 1e5;
}

// Elevation, turn, distance, and the height looked at, along the film.
void shot(float t, out float el, out float az, out float dist, out float aim) {
    float up = ease(8.4, 11.4, t);
    float down = ease(18.0, 21.3, t);
    el = mix(mix(0.50 - 0.04 * ease(0.0, 7.0, t), 1.5655, up), 0.36, down);
    az = 0.62 + 0.085 * min(t, 3.2) + 0.012 * clamp(t - 3.2, 0.0, 5.2);
    az += (0.785 * 2.0 - az) * up + 0.055 * clamp(t - 10.8, 0.0, 7.2) + 0.06 * max(t - 18.0, 0.0);
    dist = mix(mix(29.0 - 1.35 * min(t, 3.2) - 0.1 * clamp(t - 3.2, 0.0, 5.2), 80.0 + 2.2 * max(t - 11.4, 0.0), up), 27.0 + 0.7 * max(t - 21.0, 0.0), down);
    aim = mix(mix(1.2, 0.0, up), 2.4, down);
}

vec3 look(vec2 uv) {
    float el, az, dist, aim;
    shot(iTime, el, az, dist, aim);
    vec3 ta = mix(vec3(0.0, aim, 0.0), vec3(2.8, 1.1, 3.6), focus());
    vec3 back = vec3(cos(el) * sin(az), sin(el), cos(el) * cos(az));
    vec3 ro = ta + back * dist;
    vec3 ww = -back;
    vec3 uu = vec3(cos(az), 0.0, -sin(az));
    vec3 vv = cross(uu, ww);
    vec3 rd = normalize(uv.x * uu + uv.y * vv + 2.4 * ww);

    vec3 sky = mix(vec3(0.045, 0.012, 0.07), vec3(0.004, 0.006, 0.025), clamp(rd.y * 3.0 + 0.45, 0.0, 1.0));
    vec3 nor;
    ivec2 cell;
    float t = walk(ro, rd, 190, nor, cell);
    if (t > 9e4) return sky;
    vec3 p = ro + rd * t;
    float h = height(cell);
    float f = focus();
    bool chosen = cell == ONE || cell == TWO;
    float v = share(cell);
    vec3 hue = ramp(v);
    vec3 sun = normalize(vec3(-0.55, 0.72, 0.42));
    vec3 n2;
    ivec2 c2;
    float lit = max(dot(nor, sun), 0.0);
    if (lit > 0.0 && walk(p + nor * 0.01, sun, 14, n2, c2) < 9e4 && n2 != vec3(0.0, 1.0, 0.0)) lit *= 0.25;
    vec2 q = p.xz - vec2(cell);
    vec3 col;
    if (p.y < 0.02) {
        // Streets: the light of the towers beside them, and a thin line down each.
        float street = max(abs(q.x), abs(q.y));
        col = vec3(0.004, 0.005, 0.014) + hue * 0.10 * exp(-max(street - 0.39, 0.0) * 14.0) + vec3(0.02, 0.05, 0.12) * exp(-(0.5 - street) * 60.0);
    } else if (nor.y > 0.5) {
        float rim = max(abs(q.x), abs(q.y));
        col = hue * (0.16 + 0.34 * lit) + hue * 0.75 * ease(0.31, 0.37, rim);
    } else {
        float along = abs(nor.x) > 0.5 ? q.y : q.x;
        vec2 w = vec2(along * 5.2 + 2.0, p.y * 3.4);
        vec2 id = floor(w);
        vec2 f = fract(w);
        float pane = ease(0.14, 0.24, f.x) * (1.0 - ease(0.76, 0.86, f.x)) * ease(0.2, 0.32, f.y) * (1.0 - ease(0.7, 0.82, f.y));
        float on = step(0.55, hash13(vec3(id + vec2(cell) * 17.0, nor.x * 3.0 + nor.z * 7.0)));
        float fine = clamp(1.6 - t * 0.028, 0.0, 1.0);
        float glow = mix(0.12, pane * on, fine);
        col = hue * (0.03 + 0.17 * lit) * (0.35 + 0.65 * p.y / h);
        col += mix(hue, vec3(1.0, 0.72, 0.4), 0.55) * glow * 1.0;
        col += hue * 0.8 * ease(h - 0.09, h - 0.03, p.y);
    }
    col *= mix(1.0, 0.09, f);
    if (chosen && floorsOf(cell) > 0.0 && p.y > 0.02) {
        // One lit band a floor, so that they can be counted.
        float band = fract((p.y - 0.12) / FLOOR);
        float slab = ease(0.12, 0.24, band) * (1.0 - ease(0.82, 0.94, band));
        vec3 built = MARK * (nor.y > 0.5 ? 0.9 : mix(0.015, 0.34 + 0.4 * lit, slab));
        col = mix(col, built, f);
    }
    if (p.y < 0.2) {
        float inside = 1.0 - ease(0.36, 0.42, max(abs(q.x), abs(q.y)));
        float walked = max(path(cell, ONE, 3.9) * (1.0 - 0.7 * ease(6.3, 6.6, iTime)), path(cell, TWO, 6.3));
        col += MARK * 0.3 * walked * inside * f;
    }
    return mix(sky, col, exp(-max(t - dist, 0.0) * 0.028));
}

void mainImage(out vec4 o, in vec2 fc) {
    vec2 grid[4] = vec2[4](vec2(-0.375, -0.125), vec2(0.125, -0.375), vec2(0.375, 0.125), vec2(-0.125, 0.375));
    vec3 col = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        vec2 uv = (2.0 * (fc + grid[i]) - iResolution.xy) / iResolution.y;
        col += look(uv);
    }
    col /= 4.0;
    o = vec4(linearToSrgb(1.0 - exp(-col * 1.55)) + ditherTPDF(fc, iFrame), 1.0);
}
