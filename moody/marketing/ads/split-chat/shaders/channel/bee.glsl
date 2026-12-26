// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// How a bee sees a flower: a lens sweeps the bloom, our colors on one side of it, ultraviolet with
// its bullseye on the other. Loops every LOOP s.

const float LOOP = 5.0;
const int PETALS = 11;

// The petal ring nearest p: distance, and where along (x) and across (y) it p lies.
vec3 petals(vec2 p, float count, float turn, float len, float wide) {
    float a = atan(p.y, p.x) - turn;
    float step0 = 6.2831853 / count;
    float best = 1e3;
    vec2 at = vec2(0.0);
    for (int k = -1; k <= 1; k++) {
        float i = floor(a / step0 + 0.5) + float(k);
        vec2 q = rot2(-(i * step0 + turn)) * p;
        vec2 u = vec2((q.x - len * 0.56) / (len * 0.55), q.y / wide);
        float taper = 1.0 - 0.28 * clamp(u.x, -1.0, 1.0);
        float d = (length(vec2(u.x, u.y * taper)) - 1.0) * min(wide, len * 0.5);
        if (d < best) { best = d; at = vec2(q.x / len, u.y); }
    }
    return vec3(best, at);
}

vec3 bloom(vec2 p, float uv, float w, float px) {
    float r = length(p);
    float sway = 0.04 * sin(w);
    // out of focus leaves and blooms behind
    vec3 col = uv < 0.5 ? vec3(0.008, 0.095, 0.035) : vec3(0.075, 0.004, 0.19);
    float soft = fbm(p * 4.0 + vec2(cos(w), sin(w)) * 0.12, 4);
    col *= 1.0 + 1.3 * soft;
    for (int i = 0; i < 14; i++) {
        vec3 h = hash32(vec2(float(i), 8.0));
        vec2 at = (h.xy - 0.5) * vec2(1.3, 1.9) + 0.015 * vec2(cos(w + h.z * 6.0), sin(w + h.x * 6.0));
        float d = length(p - at) - (0.04 + 0.08 * h.z);
        col += (uv < 0.5 ? vec3(0.10, 0.28, 0.03) : vec3(0.02, 0.22, 0.42)) * smoothstep(0.04, -0.02, d) * 0.32;
    }
    col *= 1.0 - 0.5 * smoothstep(0.3, 0.9, r);
    col *= 1.0 - 0.6 * exp(-max(r - 0.35, 0.0) * 9.0);

    for (int layer = 0; layer < 2; layer++) {
        float len = layer == 0 ? 0.455 : 0.40;
        float turn = (layer == 0 ? 0.0 : 3.14159 / float(PETALS)) + sway;
        vec3 pt = petals(p, float(PETALS), turn, len, layer == 0 ? 0.092 : 0.088);
        float d = pt.x;
        float along = pt.y;
        float across = pt.z;
        float vein = pow(0.5 + 0.5 * cos(across * 17.0 + gradientNoise(vec2(along * 7.0, across * 3.0)) * 2.0), 3.0);
        float ridge = 1.0 - 0.30 * exp(-across * across * 30.0);
        vec3 ours = mix(vec3(1.0, 0.33, 0.0), vec3(1.0, 0.70, 0.005), smoothstep(0.15, 0.6, along));
        ours = mix(ours, vec3(1.0, 0.86, 0.04), smoothstep(0.6, 1.0, along));
        // what the bee gets: a dark heart, a ring of signal, pale tips, veins that point home
        float z = r + 0.012 * gradientNoise(p * 26.0);
        vec3 bee = mix(vec3(0.075, 0.0, 0.14), vec3(1.0, 0.0, 0.42), smoothstep(0.205, 0.225, z));
        bee = mix(bee, vec3(0.35, 0.88, 1.0), smoothstep(0.335, 0.37, z));
        bee = mix(bee, vec3(0.04, 0.0, 0.16), vein * 0.55 * smoothstep(0.42, 0.20, z));
        vec3 petal = uv < 0.5 ? ours * (1.0 - 0.28 * vein) : bee * (1.0 - 0.15 * vein);
        petal *= ridge * (layer == 0 ? 0.74 : 1.0) * (0.80 + 0.35 * smoothstep(-0.9, 0.9, across));
        float shade = 1.0 - 0.45 * exp(-max(d, 0.0) * 45.0);
        col *= layer == 1 ? shade : 1.0;
        col = mix(col, petal, smoothstep(px, -px, d));
        col += petal * smoothstep(0.010, 0.0, abs(d + 0.006)) * 0.16;
    }
    // the florets of the heart, on their spiral
    float R = 0.142;
    col *= 1.0 - 0.5 * exp(-abs(r - R) * 45.0) * step(R, r);
    if (r < R + 0.01) {
        vec3 seed = uv < 0.5 ? vec3(0.19, 0.045, 0.004) : vec3(0.015, 0.0, 0.05);
        float near = 1.0, tone = 0.0;
        for (int i = 0; i < 180; i++) {
            float fi = float(i) + 0.5;
            float rr = R * 0.97 * sqrt(fi / 180.0);
            float aa = fi * 2.39996 + sway * 2.0;
            float d = length(p - rr * vec2(cos(aa), sin(aa)));
            if (d < near) { near = d; tone = fi / 180.0; }
        }
        float bead = smoothstep(0.011, 0.002, near);
        vec3 pollen = uv < 0.5 ? mix(vec3(0.55, 0.16, 0.0), vec3(1.0, 0.62, 0.02), smoothstep(0.35, 0.9, tone))
                               : mix(vec3(0.10, 0.0, 0.24), vec3(0.9, 0.1, 0.8), smoothstep(0.65, 0.95, tone));
        vec3 heart = mix(seed, pollen * (0.6 + 0.8 * smoothstep(0.01, 0.0, near)), bead);
        col = mix(col, heart, smoothstep(px, -px, r - R));
    }
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    vec2 p = (fragCoord - vec2(0.5 * iResolution.x, 0.385 * iResolution.y)) / W;
    float t = mod(iTime, LOOP);
    float w = 6.2831853 * t / LOOP;
    float px = 1.0 / W;
    // the lens's edge sweeps the flower and back
    float edge = dot(p, normalize(vec2(1.0, 0.28))) - 0.40 * sin(w);
    float uv = step(0.0, edge);
    vec3 col = bloom(p, uv, w, px);
    if (uv > 0.5) {
        // through many lenses: the facets of a compound eye
        vec2 h = p * 38.0;
        vec2 r = vec2(1.0, 1.732);
        vec2 a = mod(h, r) - r * 0.5;
        vec2 b = mod(h - r * 0.5, r) - r * 0.5;
        vec2 cell = dot(a, a) < dot(b, b) ? a : b;
        float hex = max(abs(cell.x), dot(abs(cell), vec2(0.5, 0.866)));
        col *= 1.0 - 0.30 * smoothstep(0.40, 0.50, hex);
    }
    col += vec3(1.0, 0.95, 0.85) * exp(-abs(edge) * 260.0) * 1.1 + vec3(0.6, 0.5, 1.0) * exp(-abs(edge) * 34.0) * 0.22;

    // a bee looping over it
    vec2 bp = vec2(0.30 * cos(w + 0.9), -0.30 + 0.07 * sin(w * 2.0));
    vec2 v = vec2(-0.30 * sin(w + 0.9), 0.14 * cos(w * 2.0));
    vec2 q = rot2(-atan(v.y, abs(v.x) + 0.25)) * (p - bp);
    q.x *= v.x < 0.0 ? -1.0 : 1.0;
    q /= 1.25;
    float body = sdEllipse(q, vec2(0.072, 0.047));
    float head = length(q - vec2(0.078, 0.004)) - 0.030;
    float beat = 0.6 + 0.4 * sin(w * 60.0);
    float wing = min(sdEllipse(rot2(-0.9) * (q - vec2(-0.012, 0.070)), vec2(0.060, 0.026 * beat)),
                     sdEllipse(rot2(-1.9) * (q - vec2(0.022, 0.068)), vec2(0.050, 0.022 * beat)));
    float stripes = smoothstep(-0.15, 0.15, sin(q.x * 135.0));
    col = mix(col, vec3(0.85, 0.95, 1.0), smoothstep(px, -px, wing) * 0.7);
    col = mix(col, mix(vec3(0.02, 0.008, 0.0), vec3(1.0, 0.55, 0.0), stripes) * (0.6 + 6.0 * clamp(q.y + 0.02, 0.0, 0.1)), smoothstep(px, -px, body));
    col = mix(col, vec3(0.015, 0.006, 0.002), smoothstep(px, -px, head));
    col = linearToSrgb(col) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
