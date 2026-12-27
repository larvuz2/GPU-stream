// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V169, a test of its one move, not the film: from her in the snow, up through her sky and the glass of the
// globe she is in, to the man who is setting that globe down. Each world is drawn in its own units with the
// ground at `y = 0`; hers sits in his globe at `INNER` of his size, and the camera's width shrinks or grows by
// a constant factor per second, so that the pull reads at one speed across the two scales.

const vec3 LINE = vec3(0.12, 0.09, 0.16), SKIN = vec3(0.97, 0.75, 0.60), SNOW = vec3(0.95, 0.97, 1.0);
const vec3 RED = vec3(0.84, 0.20, 0.18), BLUE = vec3(0.14, 0.36, 0.72);
/** Her world's size in his, and where its globe's center is, in his units and in hers. */
const float INNER = 0.12, R = 6.0;
const vec2 HELD = vec2(1.45, 1.75), MID = vec2(0.0, 3.6);

float sat(float x) { return clamp(x, 0.0, 1.0); }
float limb(vec2 p, vec2 a, vec2 b, float r) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * sat(dot(pa, ba) / dot(ba, ba))) - r;
}
void ink(inout vec3 c, vec3 col, float d, float px) {
    c = mix(c, LINE, sat(0.5 - (d - 0.03) / px));
    c = mix(c, col, sat(0.5 - (d + 0.01) / px));
}

/** One of the two: red with long dark hair, or blue with a cap; `hand` is where both hands are. */
void person(inout vec3 c, vec2 p, bool her, vec2 hand, float px) {
    vec3 coat = her ? RED : BLUE;
    ink(c, coat * 0.5, min(limb(p, vec2(-0.3, 0.1), vec2(-0.15, 1.1), 0.16), limb(p, vec2(0.3, 0.1), vec2(0.15, 1.1), 0.16)), px);
    if (her) ink(c, vec3(0.28, 0.14, 0.10), limb(p, vec2(-0.2, 2.9), vec2(-0.55, 1.9), 0.32), px);
    ink(c, coat, limb(p, vec2(0.0, 1.2), vec2(0.0, 1.9), 0.45), px);
    ink(c, SKIN, length(p - vec2(0.0, 2.75)) - 0.52, px);
    for (int i = 0; i < 2; i++) c = mix(c, LINE, sat(0.5 - (length(p - vec2(0.12 + 0.24 * float(i), 2.78)) - 0.055) / px));
    if (her) ink(c, vec3(0.28, 0.14, 0.10), max(length(p - vec2(-0.05, 2.85)) - 0.57, 2.98 - p.y), px);
    else ink(c, coat * 0.8, min(max(length(p - vec2(0.0, 2.95)) - 0.54, 3.03 - p.y), limb(p, vec2(0.2, 3.06), vec2(0.75, 3.04), 0.08)), px);
    ink(c, coat * 0.85, limb(p, vec2(-0.2, 1.95), hand, 0.15), px);
    ink(c, coat, limb(p, vec2(0.3, 1.9), hand + vec2(0.2, 0.0), 0.15), px);
}

vec3 sky(vec2 p, float t, float px) {
    vec3 c = mix(vec3(0.66, 0.74, 0.90), vec3(0.22, 0.27, 0.50), sat(p.y / 9.0));
    for (int k = 0; k < 2; k++) {
        vec2 q = p * (1.3 + 0.8 * float(k));
        q += vec2(0.25 * sin(t + q.y), t * (0.9 + 0.3 * float(k)));
        vec2 f = fract(q) - 0.5;
        float h = fract(sin(dot(floor(q), vec2(41.3, 289.1))) * 43758.5);
        c = mix(c, SNOW, 0.85 * sat(0.5 - (length(f - (h - 0.5) * 0.6) - 0.05 - 0.05 * h) / (px * 2.0)));
    }
    return c;
}

/** Her world: a house, the drift she is buried in, and the small globe with him in it. */
vec3 hers(vec2 p, float t, float px) {
    vec3 c = sky(p, t, px);
    ink(c, vec3(0.45, 0.40, 0.55), max(abs(p.x + 2.8) - 1.2, p.y - 2.6), px);
    ink(c, RED * 0.7, max(abs(p.x + 2.8) * 0.8 + p.y - 3.9, 2.6 - p.y), px);
    // she sets the globe down
    float down = smoothstep(2.0, 4.5, t);
    vec2 g = mix(vec2(1.25, 2.0), vec2(1.7, 1.35), down);
    person(c, p, true, g - vec2(0.35, 0.5), px);
    float d = length(p - g) - 0.6;
    ink(c, sky((p - g) * 6.0 + vec2(0.0, 2.0), t, px * 6.0), d, px);
    if (d < 0.0) person(c, (p - g) * 6.0 + vec2(0.0, 2.2), false, vec2(0.7, 1.7), px * 6.0);
    c = mix(c, SNOW, sat(0.5 - (abs(length(p - g) - 0.52) - 0.02) / px) * step(g.y, p.y) * step(p.x, g.x));
    ink(c, SNOW, p.y - 1.0 - 0.12 * sin(p.x * 2.0), px);
    return c;
}

/** His world, with her globe in his hands. */
vec3 his(vec2 p, float t, float px) {
    vec3 c = mix(vec3(0.97, 0.80, 0.62), vec3(0.55, 0.62, 0.82), sat(p.y / 8.0));
    ink(c, vec3(0.50, 0.33, 0.28), p.y - 0.0, px);
    float down = smoothstep(7.0, 9.0, t);
    vec2 g = HELD - vec2(0.0, 0.45 * down);
    person(c, p, false, g - vec2(0.55, 0.6), px);
    vec2 q = (p - g) / INNER + MID;
    float d = (length(p - g) - R * INNER);
    ink(c, BLUE * 0.6, max(abs(p.x - g.x) - 0.55 - 0.3 * (g.y - 0.62 - p.y), abs(p.y - g.y + 0.82) - 0.17), px);
    if (d < 0.0) c = hers(q, t, px / INNER);
    c = mix(c, LINE, sat(0.5 - (abs(d) - 0.012) / px));
    c = mix(c, SNOW, sat(0.5 - (abs(d + 0.06) - 0.012) / px) * step(g.y + 0.1, p.y) * step(p.x, g.x - 0.1));
    return c;
}

void mainImage(out vec4 color, in vec2 frag) {
    float t = iTime;
    vec2 uv = (frag - 0.5 * iResolution.xy) / iResolution.x;
    // the camera is written in his units, so her close shot is `INNER` times her width
    float u = smoothstep(1.0, 8.0, t);
    float near = 6.0 * INNER, far = 7.0;
    float w = near * pow(far / near, u);
    vec2 a = HELD + (vec2(0.4, 2.2) - MID) * INNER, b = vec2(0.6, 2.6);
    // the center moves in step with the width, which keeps her from sliding out of the frame
    vec2 center = mix(a, b, (w - near) / (far - near));
    center.y -= 0.45 * smoothstep(7.0, 9.0, t) * (1.0 - u);
    color = vec4(his(center + uv * w, t, w / iResolution.x * 1.3), 1.0);
}
