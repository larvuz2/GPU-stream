// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The deepest hole on Earth: falling down a borehole through bands of colored rock, hotter the
// deeper. Loops every LOOP s.

const float LOOP = 5.0;
const float SPAN = 12.0;   // depth of one loop, in rock units

vec3 rockColor(float id) {
    int k = int(mod(id, 8.0));
    return k == 0 ? vec3(0.72, 0.20, 0.015) : k == 1 ? vec3(1.0, 0.40, 0.02) : k == 2 ? vec3(0.13, 0.030, 0.018)
        : k == 3 ? vec3(0.95, 0.56, 0.12) : k == 4 ? vec3(0.42, 0.045, 0.012) : k == 5 ? vec3(1.0, 0.26, 0.01)
        : k == 6 ? vec3(0.22, 0.09, 0.06) : vec3(0.85, 0.34, 0.04);
}

// Noise on the shaft's wall that repeats round it and down it.
float wall(float a, float z, float scale, float seed) {
    float w = 6.2831853 * z / SPAN;
    float k = scale * SPAN / 6.2831853;
    return gradientNoise(vec3(cos(a) * scale + cos(w) * k, sin(a) * scale + seed, sin(w) * k));
}

// Blocks round the shaft, repeating in x every 26 and in y every 60: distance to the joint, the
// block's own tone, and the offset from its middle.
vec4 blocks(vec2 p) {
    vec2 cell = floor(p);
    float first = 8.0, second = 8.0, tone = 0.0;
    vec2 from = vec2(0.0);
    for (int j = -1; j <= 1; j++) {
        for (int i = -1; i <= 1; i++) {
            vec2 c = cell + vec2(float(i), float(j));
            vec3 h = hash32(vec2(mod(c.x, 26.0), mod(c.y, 60.0)));
            vec2 d = p - (c + 0.15 + 0.7 * h.xy);
            float l = length(d);
            if (l < first) { second = first; first = l; tone = h.z; from = d; }
            else if (l < second) second = l;
        }
    }
    return vec4(second - first, tone, from);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    float t = mod(iTime, LOOP);
    float w = 6.2831853 * t / LOOP;
    vec2 p = (fragCoord - vec2(0.5 * iResolution.x, 0.37 * iResolution.y)) / W;
    p += 0.008 * vec2(sin(w * 3.0), cos(w * 2.0));
    float a = atan(p.y, p.x) + 0.06 * sin(w);
    float r = length(p);
    // the wall is rough: blocks of it stand in from the round
    float rough = 1.0 + 0.16 * wall(a, t / LOOP * SPAN + 0.30 / (r + 0.02), 2.6, 3.0) + 0.07 * wall(a, t / LOOP * SPAN + 0.30 / (r + 0.02), 7.0, 9.0);
    float z = 0.42 * rough / (r + 0.012);
    float depth = z + t / LOOP * SPAN;
    float bend = 0.20 * wall(a, depth, 1.3, 1.0) + 0.07 * wall(a, depth, 4.0, 2.0);
    float s = (depth + bend) * 2.0 / 1.0;
    float id = floor(s);
    float f = fract(s);
    float foot = fwidth(z) * 2.0 + 0.001;
    vec3 rock = rockColor(id);
    rock = mix(rockColor(id - 1.0), rock, smoothstep(0.0, clamp(foot, 0.01, 0.9), f));
    // the wall is laid in blocks, each with its own face, lit from the heat below
    float fade = 1.0 - smoothstep(3.0, 9.0, z);
    vec4 block = blocks(vec2(a / 6.2831853 * 26.0, depth * 5.0) + 0.45 * vec2(wall(a, depth, 4.0, 5.0), wall(a, depth, 4.0, 7.0)));
    float joint = smoothstep(0.02, 0.14, block.x);
    float face = 0.78 + 0.45 * block.y + 0.45 * clamp(-block.w * 1.6, -0.5, 0.7);
    float grain = 0.90 + 0.35 * wall(a, depth, 22.0, 9.0);
    rock *= mix(1.0, face * grain * (0.35 + 0.65 * joint), fade);
    // the lip of each band juts out: bright edge, shadow under it
    rock *= 1.0 - 0.7 * smoothstep(0.75, 1.0, f) * fade;
    rock += vec3(1.0, 0.55, 0.15) * smoothstep(0.09, 0.0, f) * smoothstep(0.0, 0.025, f) * 0.55 * fade;
    // down the shaft it goes dark, until the heat at the bottom
    float light = 0.04 + 1.25 * smoothstep(0.04, 0.62, r);
    vec3 col = rock * light * (0.9 + 0.3 * cos(a - 2.2));
    col += vec3(1.0, 0.16, 0.0) * exp(-r * 13.0) * 0.55;
    col += vec3(1.0, 0.45, 0.05) * exp(-r * 30.0) * 1.3 + vec3(1.0, 0.85, 0.5) * exp(-r * 75.0) * 1.8;
    // grit falling with us
    for (int i = 0; i < 50; i++) {
        vec3 h = hash32(vec2(float(i), 33.0));
        float zz = fract(h.z - t / LOOP * 2.0);
        float rr = 0.06 / (zz + 0.06) * (0.2 + 0.6 * h.x);
        vec2 at = vec2(cos(h.y * 6.2832), sin(h.y * 6.2832)) * rr;
        vec2 rel = p - at;
        vec2 ax = normalize(at);
        float along = clamp(dot(rel, ax), -0.07 * (1.0 - zz) * (1.0 - zz), 0.0);
        col += vec3(1.0, 0.75, 0.4) * exp(-length(rel - ax * along) * W * 0.55) * (1.0 - zz) * (1.0 - zz) * 0.9;
    }
    col *= 1.0 - 0.45 * smoothstep(0.55, 1.2, r);
    col = linearToSrgb(tonemapACES(col * 1.05)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
