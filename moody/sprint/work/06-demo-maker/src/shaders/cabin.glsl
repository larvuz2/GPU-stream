// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V36's second film, in the same cut paper as the harbor: a cabin under mountains on a snowy night.

float h1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y);
}
float box(vec2 p, vec2 b) { vec2 d = abs(p) - b; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }
float tri(vec2 p, float w, float h) { return max(-p.y, (abs(p.x) * h + p.y * w - w * h) / length(vec2(h, w))); }
float cov(float d) { return clamp(0.5 - d * iResolution.x, 0.0, 1.0); }

void sheet(inout vec3 col, float d, float dShadow, vec3 ink) {
    col *= 1.0 - 0.35 * smoothstep(0.035, -0.01, dShadow);
    col = mix(col, ink, cov(d));
}
float range(vec2 p, float base, float amp, float period, float shift) {
    float x = (p.x + shift) / period;
    float peak = 1.0 - abs(fract(x) - 0.5) * 2.0;
    return p.y - (base + amp * peak * (0.6 + 0.4 * h1(floor(x) + shift * 7.0)));
}
float pine(vec2 p, float s) {
    p /= s;
    float d = min(tri(p - vec2(0, 0.25), 0.3, 0.45), tri(p, 0.4, 0.5));
    d = min(d, tri(p - vec2(0, 0.52), 0.21, 0.4));
    return min(d, box(p - vec2(0, -0.08), vec2(0.05, 0.1))) * s;
}
float snowLine(float x) { return 0.86 + 0.035 * sin(x * 5.0 + 1.0); }

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 p = fragCoord / iResolution.x + vec2(0.0, 0.05);
    vec2 c = vec2(0.55, 1.05);
    p = c + (p - c) * (1.0 - 0.16 * smoothstep(PUSH_FROM, PUSH_FROM + 7.0, t));
    vec3 col = mix(vec3(0.28, 0.34, 0.58), vec3(0.07, 0.09, 0.22), smoothstep(0.95, 1.7, p.y));
    col += step(0.997, h2(floor(p * 150.0))) * (0.45 + 0.4 * sin(t * 3.0 + p.x * 70.0));
    vec2 moon = vec2(0.24, 1.42);
    for (int i = 2; i >= 0; i--) {
        float r = 0.07 + 0.05 * float(i) + 0.003 * sin(t * 1.5 + float(i));
        sheet(col, length(p - moon) - r, length(p - moon - vec2(-0.012, 0.012)) - r, mix(vec3(0.99, 0.95, 0.82), col, 0.3 * float(i)));
    }
    sheet(col, range(p, 1.02, 0.3, 0.62, 0.02), range(p + vec2(0.012, -0.014), 1.02, 0.3, 0.62, 0.02), vec3(0.45, 0.45, 0.68));
    sheet(col, range(p, 0.94, 0.2, 0.47, 0.31), range(p + vec2(0.012, -0.014), 0.94, 0.2, 0.47, 0.31), vec3(0.3, 0.32, 0.55));
    for (int i = 0; i < 9; i++) {
        float fi = float(i);
        vec2 q = p - vec2(0.02 + 0.12 * fi, 0.92 + 0.02 * h1(fi));
        if (abs(fi - 5.0) > 1.0) sheet(col, pine(q, 0.11 + 0.05 * h1(fi + 3.0)), pine(q + vec2(0.012, -0.01), 0.11 + 0.05 * h1(fi + 3.0)), vec3(0.12, 0.24, 0.3));
    }
    sheet(col, p.y - snowLine(p.x), p.y - 0.016 - snowLine(p.x), vec3(0.8, 0.84, 0.95));
    // Smoke: paper discs rising from the chimney.
    for (int i = 0; i < 6; i++) {
        float a = fract(t * 0.16 + float(i) / 6.0);
        vec2 q = p - vec2(0.69 + 0.09 * a * a + 0.015 * sin(a * 9.0 + float(i)), 1.09 + 0.3 * a);
        float r = (0.014 + 0.03 * a) * smoothstep(1.0, 0.75, a) - 0.001;
        sheet(col, length(q) - r, length(q + vec2(0.01, -0.01)) - r, vec3(0.86, 0.85, 0.92));
    }
    vec2 h = p - vec2(0.59, 0.87);
    sheet(col, box(h - vec2(0.1, 0.19), vec2(0.022, 0.05)), box(h - vec2(0.088, 0.2), vec2(0.022, 0.05)), vec3(0.45, 0.2, 0.2));
    sheet(col, box(h - vec2(0, 0.065), vec2(0.135, 0.075)), box(h - vec2(-0.012, 0.075), vec2(0.135, 0.075)), vec3(0.6, 0.3, 0.24));
    sheet(col, tri(h - vec2(0, 0.135), 0.175, 0.11), tri(h - vec2(-0.012, 0.145), 0.175, 0.11), vec3(0.96, 0.96, 1.0));
    float glow = 0.9 + 0.1 * sin(t * 7.0) * sin(t * 3.3);
    float win = min(box(h - vec2(-0.066, 0.065), vec2(0.032, 0.034)), box(h - vec2(0.066, 0.065), vec2(0.032, 0.034)));
    col += vec3(1.0, 0.62, 0.2) * 0.3 * glow * exp(-max(win, 0.0) * 22.0);
    col = mix(col, vec3(1.0, 0.84, 0.4) * glow, cov(win));
    col = mix(col, vec3(0.45, 0.2, 0.18), cov(min(abs(h.x + 0.066), abs(h.x - 0.066)) - 0.003) * cov(win));
    sheet(col, box(h - vec2(0, 0.035), vec2(0.022, 0.048)), box(h - vec2(-0.01, 0.042), vec2(0.022, 0.048)), vec3(0.3, 0.14, 0.14));
    float bank = 0.78 + 0.03 * sin(p.x * 7.0 + 4.0);
    sheet(col, p.y - bank, p.y - 0.018 - bank, vec3(0.9, 0.92, 1.0));
    for (int i = 0; i < 3; i++) {
        vec2 q = p - vec2(0.07 + 0.11 * float(i) + 0.62 * float(i / 2), 0.74 + 0.02 * float(i % 2));
        sheet(col, pine(q, 0.2), pine(q + vec2(0.016, -0.012), 0.2), vec3(0.09, 0.2, 0.26));
    }
    float low = 0.62 + 0.025 * sin(p.x * 9.0);
    sheet(col, p.y - low, p.y - 0.02 - low, vec3(0.72, 0.77, 0.92));
    for (int i = 0; i < 3; i++) {
        float s = 14.0 + 7.0 * float(i);
        vec2 q = p * s + vec2(0.35 * sin(t * 0.7 + float(i)), t * (0.9 + 0.35 * float(i)));
        vec2 id = floor(q);
        float flake = length(fract(q) - 0.2 - 0.6 * vec2(h2(id), h2(id + 9.0))) - 0.05;
        col = mix(col, vec3(1.0), smoothstep(0.03, -0.01, flake) * step(0.55, h2(id + 3.0)) * 0.9);
    }
    fragColor = vec4(clamp(col * (0.94 + 0.1 * vn(p * 420.0)), 0.0, 1.0), 1.0);
}
