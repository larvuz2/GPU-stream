// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Inside a snowflake: one crystal growing six arms, seen close, pale ice on a near white light.
// It grows for most of LOOP s and gives way to the next seed, so it loops.

const float LOOP = 5.0;

// Distance to the crystal grown to g (0 to 1), in one of its twelve mirrored wedges.
vec2 crystal(vec2 p, float g) {
    float a = atan(p.y, p.x);
    float sector = 1.0471976;
    a = abs(mod(a + 0.5 * sector, sector) - 0.5 * sector);
    vec2 q = length(p) * vec2(cos(a), sin(a));
    float len = 0.47 * g;
    // the main arm, a spear tapering out
    float along = clamp(q.x, 0.0, len);
    float d = length(q - vec2(along, 0.0)) - mix(0.020, 0.007, along / 0.47);
    float ridge = abs(q.y);
    // side branches, each begun when the tip passed it
    for (int i = 0; i < 5; i++) {
        float fi = float(i);
        float at = 0.085 + 0.070 * fi;
        float grown = max(len - at, 0.0);
        if (grown <= 0.0) continue;
        float l = min(grown * 0.9, fi == 4.0 ? 0.055 : 0.14 - 0.016 * abs(fi - 2.0) * 2.0);
        vec2 dir = vec2(0.5, 0.866);
        vec2 r = q - vec2(at, 0.0);
        float u = clamp(dot(r, dir), 0.0, l);
        float bd = length(r - dir * u) - mix(0.0105, 0.0035, u / max(l, 1e-4));
        if (bd < d) { d = bd; ridge = abs(dot(r, vec2(-dir.y, dir.x))); }
        // twigs on the longer ones
        for (int j = 1; j <= 2; j++) {
            float tat = l * 0.36 * float(j);
            float tl = min(max(l - tat, 0.0) * 0.55, 0.040);
            vec2 tr = r - dir * tat;
            float tu = clamp(tr.x, 0.0, tl);
            if (tl > 0.0) d = min(d, length(tr - vec2(tu, 0.0)) - 0.0042);
        }
    }
    // the hexagonal plate at its heart and one at each tip
    float ch = max(q.x * 0.866 + q.y * 0.5, q.y);
    float hub = ch - 0.075 * min(g * 2.2, 1.0);
    if (hub < d) { d = hub; ridge = abs(fract(ch * 42.0) - 0.5) / 42.0; }
    vec2 t = q - vec2(len, 0.0);
    float tip = max(abs(t.x) * 0.866 + abs(t.y) * 0.5, abs(t.y)) - 0.030 * smoothstep(0.35, 0.8, g);
    if (tip < d) { d = tip; ridge = abs(t.y); }
    return vec2(d, ridge);
}

vec3 flake(vec3 col, vec2 p, float g, float spin, float px) {
    vec2 q = rot2(spin) * p;
    vec2 c = crystal(q, g);
    float d = c.x;
    // a soft blue shadow under it
    float under = crystal(rot2(spin) * (p - vec2(0.022, -0.030)), g).x;
    col = mix(col, vec3(0.16, 0.45, 0.66), exp(-max(under, 0.0) * 60.0) * 0.45);
    // its slope catches the light from the upper left
    float e = 1.5 * px;
    vec2 n = vec2(crystal(rot2(spin) * (p + vec2(e, 0.0)), g).x - d, crystal(rot2(spin) * (p + vec2(0.0, e)), g).x - d) / e;
    float light = dot(normalize(n + 1e-5), vec2(-0.6, 0.8));
    vec3 ice = mix(vec3(0.015, 0.24, 0.52), vec3(0.30, 0.74, 0.90), smoothstep(-0.016, -0.001, d) * 0.4 + 0.5 * smoothstep(0.012, 0.0, c.y) + 0.1);
    ice += vec3(0.55, 0.85, 1.0) * max(light, 0.0) * smoothstep(-0.009, -0.001, d);
    ice = mix(ice, vec3(0.002, 0.07, 0.24), max(-light, 0.0) * smoothstep(-0.009, -0.001, d));
    ice += vec3(0.85, 0.97, 1.0) * smoothstep(0.0028, 0.0004, c.y) * 0.75;
    return mix(col, ice, smoothstep(px, -px, d));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    vec2 p = (fragCoord - vec2(0.5 * iResolution.x, 0.385 * iResolution.y)) / W * 0.9;
    float t = mod(iTime, LOOP);
    float w = 6.2831853 * t / LOOP;
    float px = 0.9 / W;
    vec3 col = mix(vec3(0.60, 0.83, 0.90), vec3(0.93, 0.975, 0.99), exp(-dot(p, p) * 2.6));
    col *= 1.0 + 0.05 * gradientNoise(p * 3.0 + vec2(cos(w), sin(w)) * 0.3);
    // flakes out of focus, falling
    for (int i = 0; i < 22; i++) {
        vec3 h = hash32(vec2(float(i), 2.0));
        float fall = fract(h.y - t / LOOP);
        vec2 at = vec2((h.x - 0.5) * 1.1 + 0.02 * sin(w + h.z * 6.0), (fall - 0.5) * 2.1);
        vec2 d = p - at;
        float rad = 0.008 + 0.030 * h.z * h.z;
        float a = atan(d.y, d.x) + w * (h.x > 0.5 ? 1.0 : -1.0);
        float hex = length(d) * cos(mod(a + 0.5236, 1.0472) - 0.5236);
        col = mix(col, h.x > 0.45 ? vec3(1.0) : vec3(0.38, 0.66, 0.82), smoothstep(rad + 0.012, rad - 0.012, hex) * 0.55);
    }
    float out0 = smoothstep(4.35, 5.0, t);
    float grow = 0.52 + 0.48 * (1.0 - pow(1.0 - clamp(t / 4.2, 0.0, 1.0), 1.5));
    float spin = 0.22 + t * 0.07;
    vec3 now = flake(col, p * (1.0 - 0.0), grow, spin, px);
    if (out0 > 0.0) {
        // the grown one drifts off toward the eye as the next seed forms
        vec3 next = flake(col, p, 0.52 * smoothstep(4.35, 5.0, t), 0.22 + (t - LOOP) * 0.07, px);
        vec3 leaving = flake(col, p / (1.0 + 0.9 * out0 * out0), grow, spin, px);
        now = mix(leaving, next, smoothstep(0.15, 0.95, out0));
    }
    col = now;
    // glints
    for (int i = 0; i < 9; i++) {
        vec3 h = hash32(vec2(float(i), 61.0));
        float a = float(i) * 1.0472 - spin;
        vec2 d = p - vec2(cos(a), sin(a)) * grow * (0.10 + 0.37 * h.x);
        float tw = pow(max(sin(w * 3.0 + h.y * 30.0), 0.0), 8.0);
        float star = exp(-abs(d.x) * 500.0 - abs(d.y) * 55.0) + exp(-abs(d.y) * 500.0 - abs(d.x) * 55.0);
        col = mix(col, vec3(1.0), clamp(star * tw * 1.4, 0.0, 1.0));
    }
    col += (hash13(vec3(fragCoord, iFrame)) - 0.5) / 140.0;
    fragColor = vec4(col, 1.0);
}
