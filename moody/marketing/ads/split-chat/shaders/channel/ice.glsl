// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "Under the ice": black lake ice seen from straight above, and something very large and pale
// sliding beneath it. Loops over five seconds, the creature entering and leaving the frame within
// one pass. Positions are in frame widths from the frame's center, y upward.

const float TAU = 6.2831853;

float hsh(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

vec2 hsh2(vec2 p) {
    return vec2(hsh(p), hsh(p + 19.19));
}

float vn(vec2 p) {
    vec2 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + 1.0), f.x), f.y);
}

float fb(vec2 p) {
    return 0.5 * vn(p) + 0.27 * vn(p * 2.13 + 3.1) + 0.15 * vn(p * 4.37 + 7.7) + 0.08 * vn(p * 9.1 + 1.3);
}

// Distance to the nearest border between Voronoi cells, and that cell's number.
vec2 cracksAt(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 best = vec2(0.0), at = vec2(0.0);
    float near = 9.0;
    for (int y = -1; y <= 1; y++) {
        for (int x = -1; x <= 1; x++) {
            vec2 g = vec2(x, y);
            vec2 r = g + hsh2(i + g) - f;
            float d = dot(r, r);
            if (d < near) { near = d; best = r; at = i + g; }
        }
    }
    float edge = 9.0;
    for (int y = -2; y <= 2; y++) {
        for (int x = -2; x <= 2; x++) {
            vec2 g = at - i + vec2(x, y);
            vec2 r = g + hsh2(i + g) - f;
            vec2 d = r - best;
            if (dot(d, d) > 1e-4) edge = min(edge, dot(0.5 * (best + r), normalize(d)));
        }
    }
    return vec2(edge, hsh(at + 7.0));
}

float ellipse(vec2 p, vec2 r) {
    float k = length(p / r);
    return (k - 1.0) * min(r.x, r.y);
}

// The thing: x along its body, the head at +x. Returns the distance to its outline.
float creature(vec2 p, float t, out float along) {
    along = clamp((p.x + 1.15) / 1.75, 0.0, 1.0);
    // The wave that drives it grows towards the tail.
    float bend = sin(along * 5.2 + TAU * t * 2.0 / 5.0) * 0.085 * (1.0 - along) * (1.0 - along * 0.4);
    p.y -= bend;
    float width = 0.235 * pow(sin(3.14159 * clamp(pow(along, 1.25) * 0.93 + 0.012, 0.0, 1.0)), 0.75) + 0.012;
    width = mix(width, 0.19, smoothstep(0.80, 0.93, along));
    float body = max(abs(p.y) - width, max(-1.15 - p.x, p.x - 0.52));
    body = min(body, ellipse(p - vec2(0.48, 0.0), vec2(0.21, 0.19)));
    // Long pale limbs, too like arms.
    vec2 q = vec2(p.x, abs(p.y));
    float swing = 0.10 * sin(TAU * t * 2.0 / 5.0);
    vec2 a = vec2(0.20, 0.17), b = vec2(-0.10 + swing, 0.40), c = vec2(-0.52 + swing * 2.0, 0.43);
    vec2 ab = b - a, bc = c - b;
    float h1 = clamp(dot(q - a, ab) / dot(ab, ab), 0.0, 1.0);
    float h2 = clamp(dot(q - b, bc) / dot(bc, bc), 0.0, 1.0);
    float arm = min(length(q - a - ab * h1) - mix(0.062, 0.034, h1), length(q - b - bc * h2) - mix(0.034, 0.016, h2));
    for (int i = 0; i < 4; i++) {
        float ang = 2.55 + float(i) * 0.33;
        vec2 e = c + vec2(cos(ang), sin(ang)) * (0.17 - 0.012 * float(i));
        vec2 ce = e - c;
        float h = clamp(dot(q - c, ce) / dot(ce, ce), 0.0, 1.0);
        arm = min(arm, length(q - c - ce * h) - mix(0.013, 0.004, h));
    }
    vec2 f = p - vec2(-1.17, 0.0);
    float tail = ellipse(vec2(f.x + abs(f.y) * 0.75, f.y), vec2(0.07, 0.24));
    return min(min(body, arm), tail);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = mod(iTime, 5.0);
    float zoom = 1080.0 / iResolution.x;
    float px = zoom / 1080.0;
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.x;
    // The walker above it: two slow steps a loop.
    float step_ = sin(TAU * t * 2.0 / 5.0);
    p += vec2(0.004 * sin(TAU * t / 5.0), 0.007 * step_ * step_);
    vec2 bend = vec2(fb(p * 6.0), fb(p * 6.0 + 9.0)) - 0.5;

    // Deep water, barely lit.
    vec2 w = p * 2.0 + 0.35 * vec2(sin(TAU * t / 5.0), cos(TAU * t / 5.0));
    vec3 col = vec3(0.002, 0.007, 0.011) + vec3(0.004, 0.022, 0.028) * smoothstep(0.35, 0.8, fb(w + fb(w * 1.7)));

    // What swims there, from the upper right to the lower left and gone.
    vec2 heading = normalize(vec2(-0.50, -0.87));
    float travel = -1.0 + 3.5 * fract(t / 5.0 + 0.40);
    vec2 center = vec2(0.10, 0.20) + heading * (travel - 0.70);
    vec2 r = p + bend * 0.035 - center;
    vec2 q = vec2(dot(r, heading), dot(r, vec2(-heading.y, heading.x))) / 1.08;
    float along;
    float d = creature(q, t, along);
    float soft = 0.024 + px;
    float inside = smoothstep(soft, -soft, d);
    float depthGlow = exp(-max(d, 0.0) * 13.0);
    col += vec3(0.030, 0.105, 0.115) * depthGlow * 0.55;
    if (inside > 0.0) {
        float round_ = smoothstep(0.0, 0.14, -d);
        float mottle = fb(q * 9.0 + fb(q * 4.0) * 2.0);
        // Lit from above and lost into the depth towards its flanks and tail.
        vec3 skin = vec3(0.34, 0.47, 0.44) * (0.42 + 0.58 * round_) * (0.72 + 0.56 * mottle)
                  * (0.52 + 0.48 * smoothstep(0.0, 0.70, along));
        // Ribs and the ridge of a spine.
        float ribs = pow(0.5 + 0.5 * sin((q.x - abs(q.y) * 0.7) * 62.0), 3.0);
        skin *= 1.0 - 0.28 * ribs * smoothstep(0.30, 0.55, along) * smoothstep(0.80, 0.62, along) * smoothstep(0.02, 0.07, abs(q.y));
        skin *= 1.0 + 0.35 * smoothstep(0.035, 0.0, abs(q.y)) * smoothstep(0.1, 0.3, along) * smoothstep(0.85, 0.7, along)
                * (0.6 + 0.4 * sin(q.x * 90.0));
        // Two eyes, open, looking up.
        vec2 e = vec2(q.x - 0.545, abs(q.y) - 0.088);
        float socket = ellipse(e, vec2(0.052, 0.034));
        skin *= 0.20 + 0.80 * smoothstep(-0.022, 0.030, socket);
        skin = mix(skin, vec3(0.002, 0.004, 0.004), smoothstep(0.008, -0.008, ellipse(e, vec2(0.026, 0.014))));
        // One cold point in each, which is what says they are looking.
        skin += vec3(0.45, 0.62, 0.55) * smoothstep(0.0045 + px, 0.0, length(e - vec2(0.004, -0.002)));
        col = mix(col, skin, inside * 0.95);
    }

    // Bubbles frozen at three depths.
    for (int k = 0; k < 3; k++) {
        float depth = float(k);
        float scale = 8.0 + depth * 5.0;
        vec2 g = (p * (1.0 + depth * 0.05)) * scale + depth * 31.7;
        vec2 cluster = vec2(fb(g * 0.33 + 4.0), 0.0);
        if (cluster.x < 0.52) continue;
        vec2 id = floor(g);
        vec2 at = 0.25 + 0.5 * hsh2(id);
        float size = 0.05 + 0.20 * hsh(id + 3.0) * hsh(id + 4.0);
        vec2 o = fract(g) - at;
        float l = length(o);
        float aa = px * scale * (1.0 + (2.0 - depth));
        float disc = smoothstep(size + aa, size - aa, l) * step(0.45, hsh(id + 5.0));
        float ring = smoothstep(size * 0.45, size * 0.98, l);
        float glint = smoothstep(size * 0.35 + aa, 0.0, length(o - vec2(-0.35, 0.35) * size));
        float bright = 0.30 + 0.35 * depth;
        col += (vec3(0.20, 0.34, 0.40) * disc * (0.20 + ring) * bright * 0.6 + vec3(0.6, 0.75, 0.8) * disc * glint * bright) * 0.65;
    }

    // Cracks: deep ones soft and dim, the near ones sharp, each with the sheet of its face.
    vec2 wob = vec2(fb(p * 11.0), fb(p * 11.0 + 5.0)) - 0.5;
    vec2 deep = cracksAt(p * 3.3 + 8.0 + wob * 0.35 + bend);
    float present = smoothstep(0.45, 0.62, fb(p * 3.0 + 21.0));
    col += vec3(0.04, 0.11, 0.14) * smoothstep(0.035, 0.0, deep.x) * present * 0.8;
    vec2 cp = p * 1.55 + 2.7 + wob * 0.16;
    vec2 big = cracksAt(cp);
    float wide = 0.0022 + 0.007 * smoothstep(0.4, 0.8, fb(p * 5.0 + 2.0));
    float line = smoothstep(wide + px * 1.6, wide * 0.2, big.x);
    float face = exp(-big.x * 24.0) * smoothstep(0.35, 0.75, fb(cp * 3.0 + big.y * 9.0));
    float streaks = 0.55 + 0.9 * vn(p * vec2(160.0, 34.0) + big.y * 30.0);
    float keep = smoothstep(0.28, 0.52, fb(p * 2.2 + 13.0));
    col += (vec3(0.50, 0.68, 0.76) * line * 0.85 + vec3(0.07, 0.17, 0.21) * face * streaks * 0.75) * keep * 0.85;
    // Hairlines off them.
    vec2 fine = cracksAt(p * 7.0 + wob * 1.1);
    col += vec3(0.16, 0.26, 0.31) * smoothstep(px * 9.0, 0.0, fine.x) * smoothstep(0.12, 0.0, big.x) * step(0.45, fine.y);

    // The surface: snow blown thin, grain, and the low moon caught across it.
    float drift = smoothstep(0.56, 0.86, fb(p * vec2(2.4, 5.5) + fb(p * 3.0) * 1.6 + 30.0));
    col = mix(col, vec3(0.11, 0.15, 0.20) * (0.7 + 0.6 * vn(p * 190.0)), drift * 0.34);
    float speck = step(0.985, hsh(floor(p * 300.0))) * (0.3 + 0.7 * drift);
    col += vec3(0.30, 0.38, 0.48) * speck * 0.5;
    vec2 m = p - vec2(-0.33, 0.66);
    col += vec3(0.09, 0.13, 0.21) * exp(-dot(m, m) * 5.5) * (0.55 + 0.9 * fb(p * 14.0 + 40.0)) * 0.55;

    col *= 1.12;
    col = clamp(col * (2.51 * col + 0.03) / (col * (2.43 * col + 0.59) + 0.14), 0.0, 1.0);
    col = pow(col, vec3(1.0 / 2.2));
    vec2 v = fragCoord / iResolution.xy - vec2(0.5, 0.58);
    col *= 1.0 - 0.6 * smoothstep(0.07, 0.55, dot(v, v * vec2(1.5, 0.9)));
    col += (hsh(floor(fragCoord * zoom * 0.5) + fract(t * 7.31) * 400.0) - 0.5) * 0.026;
    fragColor = vec4(col, 1.0);
}
