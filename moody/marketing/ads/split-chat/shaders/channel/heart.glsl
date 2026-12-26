// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// What a heartbeat looks like: the electric front leaves its node, sweeps the muscle, and the
// heart squeezes behind it. Six beats a loop of LOOP s.

const float LOOP = 5.0;
const float BEATS = 6.0;

// A full heart, its point at the bottom, about 1 wide.
float heartSdf(vec2 p) { return sdHeart(p * 1.7 + vec2(0.0, 0.56)) / 1.7; }

float trace(float u) {
    return -0.52 + 0.022 * exp(-pow((u - 0.18) * 22.0, 2.0)) - 0.035 * exp(-pow((u - 0.36) * 60.0, 2.0))
        + 0.14 * exp(-pow((u - 0.41) * 48.0, 2.0)) - 0.05 * exp(-pow((u - 0.46) * 55.0, 2.0)) + 0.038 * exp(-pow((u - 0.72) * 13.0, 2.0));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    vec2 p = (fragCoord - vec2(0.5 * iResolution.x, 0.40 * iResolution.y)) / W;
    float t = mod(iTime, LOOP);
    float b = fract(t * BEATS / LOOP + 0.22);
    float w = 6.2831853 * t / LOOP;
    float px = 1.0 / W;
    float squeeze = smoothstep(0.30, 0.44, b) * (1.0 - smoothstep(0.52, 0.86, b));
    float kick = exp(-pow((b - 0.44) * 11.0, 2.0));
    vec2 q = p * (1.0 + 0.11 * squeeze - 0.025 * kick);
    q.x += q.y * 0.06;
    float d = heartSdf(q / 1.06) * 1.06;

    vec3 col = vec3(0.012, 0.0, 0.004);
    col += vec3(0.55, 0.01, 0.03) * exp(-max(d, 0.0) * 11.0) * (0.30 + 0.9 * kick);
    // rings of the beat leaving the heart
    for (int k = 0; k < 2; k++) {
        float age = b - 0.42 + float(k);
        if (age > 0.0) col += vec3(1.0, 0.24, 0.05) * exp(-abs(d - age * 0.45) * 90.0) * exp(-age * 3.2) * 0.8;
    }

    vec2 node = vec2(-0.20, 0.20);
    vec2 warp = 0.035 * vec2(gradientNoise(q * 9.0), gradientNoise(q * 9.0 + 5.0));
    float fromNode = length(q + warp - node);
    float inside = smoothstep(px, -px, d);
    // the muscle drawn as fronts of charge: nested lines that close in as it contracts
    float iso = d * 17.0 + squeeze * 2.2 - kick * 0.4 + 0.45 * gradientNoise(vec2(q * 7.0 + vec2(cos(w), sin(w)) * 1.2));
    float gap = abs(fract(iso) - 0.5) / (17.0 * px);
    float lines = clamp(1.6 - gap, 0.0, 1.0) + exp(-gap * 0.35) * 0.35;
    // and the ripples leaving the node, crossing them
    float rip = abs(fract(fromNode * 13.0 - t * BEATS / LOOP) - 0.5) / (13.0 * px);
    float ripples = clamp(1.4 - rip, 0.0, 1.0) * 0.6 + exp(-rip * 0.3) * 0.15;
    vec3 flesh = mix(vec3(0.20, 0.0, 0.02), vec3(0.05, 0.0, 0.006), smoothstep(0.0, -0.22, d));
    flesh += vec3(0.95, 0.015, 0.06) * lines * 0.95 + vec3(0.8, 0.05, 0.02) * ripples * 0.55;
    // the front and what it leaves lit
    float front = smoothstep(0.02, 0.50, b) * 0.95;
    float lead = fromNode - front;
    float wave = exp(-abs(lead) * 42.0) * (1.0 - smoothstep(0.55, 0.66, b));
    float wake = smoothstep(0.0, -0.05, lead) * exp(lead * 5.5) * (1.0 - smoothstep(0.52, 0.8, b));
    flesh += vec3(1.0, 0.42, 0.02) * wake * (0.18 + 2.4 * lines + 1.2 * ripples);
    flesh += vec3(1.0, 0.75, 0.22) * wave * 2.4 + vec3(1.0, 0.45, 0.05) * exp(-abs(lead) * 12.0) * 0.45;
    col = mix(col, flesh, inside);
    col += vec3(1.0, 0.22, 0.06) * exp(-abs(d) * 150.0) * 1.2 + vec3(1.0, 0.7, 0.3) * exp(-abs(d) * 420.0) * (0.8 + 1.5 * kick);
    col += vec3(1.0, 0.85, 0.4) * exp(-length(q - node) * 75.0) * (0.5 + 3.5 * exp(-b * 9.0));

    // the trace along the bottom, one bump a beat
    float shift = fract(t * BEATS / LOOP + 0.22);
    float u = fract(p.x * 1.9 + shift);
    float best = 1e3;
    vec2 prev = vec2(-0.03, trace(fract(u - 0.057)));
    for (int i = -9; i <= 10; i++) {
        vec2 next = vec2(float(i) * 0.003, trace(fract(u + float(i) * 0.0057)));
        best = min(best, sdSegment(vec2(0.0, p.y), prev, next));
        prev = next;
    }
    float glow = clamp((0.0036 - best) / px + 0.5, 0.0, 1.0) + exp(-best * 90.0) * 0.35;
    col += vec3(1.0, 0.55, 0.08) * glow * (1.3 - fract(0.5 - p.x * 0.95) * 0.9) * 1.5;
    col = linearToSrgb(tonemapACES(col)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
