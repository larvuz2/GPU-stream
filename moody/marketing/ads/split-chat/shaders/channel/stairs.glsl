// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "The stairwell": straight down the well of a spiral stair, while a light climbs towards us floor
// by floor. The camera sits on the axis, so every ray keeps one azimuth and meets the helical treads
// and the balusters without marching. Loops over five seconds; pixels are of a 1080x1920 frame.

const float TAU = 6.2831853;
const float FOCAL = 1000.0;
const float INNER = 0.95;    // the handrail's radius
const float OUTER = 2.45;    // the wall
const float FLOOR = 2.6;     // height of one turn
const float STEPS = 18.0;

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

// Which floor the light stands on: it climbs in jumps from far down to just below us.
float lamp(float t) {
    // It returns to the bottom while everything is out.
    float k = (t - 5.0 * step(4.84, t) - 0.15) / 0.52;
    float f = floor(k) + smoothstep(0.0, 0.25, fract(k));
    return 8.6 - clamp(f, 0.0, 8.0);
}

vec3 lightAt(float depth, float theta, float rho, float t) {
    float at = lamp(t) * FLOOR + 0.6;
    float below = depth - at;
    // The lamp hangs on the wall of its floor; the stair above it shades what is higher.
    float reach = below > 0.0 ? exp(-below * 0.55) : exp(below * 0.50);
    float side = 0.62 + 0.38 * cos(theta - 1.2);
    float warm = 2.7 * (0.45 + 0.55 * smoothstep(0.6, 3.5, lamp(t))) * reach * side * (0.35 + 0.65 * smoothstep(0.3, OUTER, rho));
    return vec3(1.0, 0.52, 0.17) * warm + vec3(0.085, 0.175, 0.215) * exp(-depth * 0.070);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = mod(iTime, 5.0);
    float zoom = 1080.0 / iResolution.x;
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * zoom;
    vec2 d = px - vec2(545.0, 800.0);
    float tanA = max(length(d), 1.0) / FOCAL;
    float theta = atan(d.y, d.x) + 0.10 * sin(TAU * t / 5.0);
    float turn = fract(theta / TAU + 0.15);
    float pix = zoom / FOCAL;
    vec3 col = vec3(0.0);
    float wallDepth = OUTER / tanA;
    bool hit = false;
    for (int k = 0; k < 14; k++) {
        float step_ = floor(turn * STEPS);
        float plank = FLOOR * (float(k) + step_ / STEPS) + 2.7;
        // The handrail, a waist above the plank.
        float rail = plank - 0.95;
        float onRail = abs(rail * tanA - INNER);
        float w = 0.035 + rail * pix;
        if (onRail < w) {
            float round_ = 1.0 - onRail / w;
            vec3 wood = vec3(0.30, 0.13, 0.05) * (0.5 + 0.8 * vn(vec2(theta * 9.0, float(k))));
            col = wood * lightAt(rail, theta, INNER, t) * (0.5 + round_) + vec3(1.0, 0.6, 0.25) * pow(round_, 6.0) * lightAt(rail, theta, INNER, t).r * 0.35;
            hit = true;
            break;
        }
        // Balusters: upright, so seen as short spokes.
        float post = INNER / tanA;
        float across = abs(fract(turn * STEPS * 2.0) - 0.5) / (STEPS * 2.0) * TAU * INNER;
        if (post > rail && post < plank && across < 0.014 + post * pix * 0.6) {
            col = vec3(0.10, 0.09, 0.09) * lightAt(post, theta, INNER, t) * 2.0;
            hit = true;
            break;
        }
        float rho = plank * tanA;
        if (plank > wallDepth) {
            break;
        }
        if (rho >= INNER - 0.06) {
            float in_ = fract(turn * STEPS);
            vec2 q = rho * vec2(cos(theta), sin(theta));
            float wear = 0.55 + 0.75 * fb(q * 3.0 + float(k) * 7.0);
            vec3 stone = vec3(0.20, 0.17, 0.145) * wear;
            // A pale nosing on the leading edge and the dark under the next one.
            float nose = smoothstep(0.17, 0.06, in_);
            float under = smoothstep(0.55, 1.0, in_);
            stone = mix(stone * (1.0 - 0.80 * under), vec3(0.52, 0.42, 0.30), nose * 0.75);
            stone *= 0.45 + 0.55 * smoothstep(INNER - 0.06, INNER + 0.25, rho);
            stone *= 0.55 + 0.45 * smoothstep(OUTER, OUTER - 0.35, rho);
            col = stone * lightAt(plank, theta, rho, t);
            hit = true;
            break;
        }
    }
    if (!hit && wallDepth < 40.0) {
        float z = wallDepth;
        float brick = vn(vec2(theta * 14.0, z * 5.0));
        vec3 plaster = vec3(0.13, 0.14, 0.13) * (0.5 + 0.9 * fb(vec2(theta * 5.0, z * 1.4)) + 0.25 * brick);
        float dado = smoothstep(0.02, -0.02, abs(fract((z - 0.6) / FLOOR - theta / TAU) - 0.5) - 0.17);
        plaster = mix(plaster, vec3(0.045, 0.075, 0.070), dado);
        col = plaster * lightAt(z, theta, OUTER, t);
    }
    // The lamp itself on the wall, and its glow up the well.
    float at = lamp(t) * FLOOR + 0.6;
    vec2 bulb = vec2(cos(1.2 - 0.10 * sin(TAU * t / 5.0)), sin(1.2)) * OUTER * 0.92 / at * FOCAL;
    float near = 1.0 - smoothstep(0.0, 8.0, lamp(t));
    float r = length(d - bulb);
    col += vec3(1.0, 0.62, 0.25) * (2.5 * smoothstep(90.0 / at + 4.0, 0.0, r) + 0.22 * exp(-r / (40.0 + 500.0 / at)));
    col += vec3(1.0, 0.45, 0.12) * exp(-length(d) / (60.0 + 260.0 * near)) * (0.02 + 0.10 * near);
    // At the top it is here: everything goes out, and it starts again far below.
    col *= 1.0 - smoothstep(4.68, 4.74, t) * (1.0 - smoothstep(4.93, 5.0, t));
    fragColor = vec4(finish(col * 1.1, fragCoord, px, t), 1.0);
}
