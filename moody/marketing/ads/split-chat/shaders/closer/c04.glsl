// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Cinematic, one shot from the look pick to the merger's shockwave, 8.5 s. iTime is c04's own time,
// ad time less ORBIT_C04_AT. The beats are the T_ constants at the top of orbit.glsl.

#include "orbit.glsl"
#include "pair.glsl"

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    float t = iTime;
    float phase = orbitPhase(t);
    float sep = orbitSeparation(t);
    float close = clamp((15.0 - sep) / 9.4, 0.0, 1.0);

    Pair s;
    s.a = Hole(orbitPosA(t), ORBIT_RS_A, normalize(vec3(-0.17, 1.0, 0.25)), 8.5);
    s.b = Hole(orbitPosB(t), ORBIT_RS_B, normalize(vec3(0.02, 1.0, 0.34)), 8.5);
    s.tau = t + 1.3 * (phase - ORBIT_PHASE0 - ORBIT_W0 * t);
    s.merge = 0.0;
    s.stretch = 0.0;
    s.phase = phase;
    s.pxu = ORBIT_PXU * orbitZoom(t);
    s.center = ORBIT_CENTER;
    s.yaw = 0.012 * t;  // a slow drift of the sky; none at the first frame

    fragColor = vec4(0.0);
    float exposure = 1.0;
    float after = t - T_MERGE;
    float shock = 0.0;
    vec3 front = vec3(0.0);
    if (after < 0.0) {
        float slider = orbitSlider(t);
        float mid = smoothstep(8.0, 55.0, slider), touching = smoothstep(55.0, 100.0, slider);
        float fall = smoothstep(T_INHALE, T_MERGE, t);
        s.stretch = 0.55 * mid + 0.45 * touching;
        s.merge = 0.12 * mid + 0.88 * touching;
        // Each disk is cut back by the other's tide as they close.
        s.a.outer = mix(mix(8.5, 6.8, mid), 4.4, touching);
        s.b.outer = s.a.outer;
        // Trembling in the hold and the inhale.
        float shake = smoothstep(T_PRESS, T_INHALE, t) * (1.0 + 1.6 * fall);
        s.center += shake * vec2(sin(t * 71.0) + 0.6 * sin(t * 113.0 + 2.0), sin(t * 89.0 + 1.0) + 0.6 * sin(t * 58.5)) * 3.2;
        s.tau += shake * 0.02 * sin(t * 47.0);
        // Light drawn inward: what is seen comes from further out, and turns as it falls.
        vec2 d = px - s.center;
        float r = length(d) / 1080.0;
        float pull = fall * fall;
        float turn = pull * 1.7 * exp(-r * 2.6);
        d = mat2(cos(turn), sin(turn), -sin(turn), cos(turn)) * d;
        px = s.center + d * (1.0 + pull * (0.45 + 1.1 * r));
        exposure = (1.0 + 0.15 * touching) * mix(1.0, 0.22, pull * fall);
    } else {
        // The one hole left, ringing.
        float ring = exp(-after * 1.9);
        s.a = lastHole();
        s.b = Hole(vec3(0.0), 0.0, vec3(0.0, 1.0, 0.0), 0.0);
        s.a.rs *= 1.0 + 0.10 * ring * sin(after * 17.0);
        s.a.normal = normalize(s.a.normal + ring * vec3(0.12 * sin(after * 13.0), 0.0, 0.10 * cos(after * 11.0)));
        s.tau = T_MERGE + 9.0 + after * (1.0 + 2.5 * exp(-after));
        s.pxu = ORBIT_PXU * mix(1.36, 1.12, 1.0 - exp(-after * 1.6));
        vec2 d = px - s.center;
        float r = length(d), th = atan(d.y, d.x);
        // A quadrupole wobble on the hole and what is near it.
        float wob = 0.085 * ring * sin(after * 18.5) * cos(2.0 * th - after * 5.0) * exp(-r / 600.0);
        // One torn front that bends and smears what it passes, and broken ripples behind it.
        float warp = 0.0, twist = 0.0;
        // From a sixth of a second on, the middle is left clear: the hole stands dark in it.
        float settled = smoothstep(0.06, 0.18, after);
        float around = th / 6.28318530718;
        for (int k = 0; k < 8; k++) {
            float lag = k < 4 ? float(k) * 0.12 : 0.36 + float(k - 3) * 0.19;
            if (after < lag) break;
            float a = after - lag;
            float j = float(k) * 7.0;
            float jag = ringNoise(vec2(j + a * 3.0, around * 7.0), 7.0) - 0.5
                + 0.45 * (ringNoise(vec2(j + a * 6.0, around * 23.0), 23.0) - 0.5);
            float radius = (2900.0 * (1.0 - exp(-a * 0.75)) + 300.0 * a)
                * (1.0 + 0.085 * cos(2.0 * th + 0.6 + float(k)) + 0.14 * jag);
            float width = (36.0 + radius * 0.075) * (0.55 + 0.9 * ringNoise(vec2(j + 2.0, around * 11.0), 11.0));
            float x = (r - radius) / width;
            float amp = (k == 0 ? 1.0 : 0.55 * pow(0.85, float(k - 1))) * exp(-a * 0.35);
            warp += amp * width * 2.0 * x * exp(-x * x);
            if (k == 0) {
                float bent = around + 0.035 * jag + 0.00004 * r + 0.022 * (ringNoise(vec2(r * 0.012 - a * 3.0, around * 23.0), 23.0) - 0.5);
                float streak = mix(ringNoise(vec2(r * 0.004 - a * 5.0, bent * 190.0), 190.0),
                                   ringNoise(vec2(r * 0.011 - a * 7.0, bent * 67.0), 67.0), 0.45);
                float clot = ringNoise(vec2(r * 0.013 - a * 9.0, (around - 0.00012 * r) * 37.0), 37.0);
                float torn = ringNoise(vec2((r - radius) * 0.028 + jag * 5.0, around * 17.0), 17.0);
                float ridge = 1.0 - abs(2.0 * torn - 1.0);
                ridge *= ridge * ridge * ridge;
                warp += amp * width * 0.9 * (streak - 0.5) * exp(-x * x * 0.5);
                twist += amp * 0.16 * jag * exp(-x * x);
                float body = x > 0.0 ? exp(-x * x * 7.0) : exp(x * 0.85);
                float edge = exp(-x * x * 16.0) * (0.25 + 1.5 * ringNoise(vec2(a * 4.0, around * 31.0), 31.0));
                float glow = body * (0.05 + 1.9 * streak * streak * clot * clot + 1.7 * ridge * clot) * smoothstep(80.0, 330.0, r) + 0.75 * edge;
                float warmth = smoothstep(0.42, 0.66, ringNoise(vec2(a * 2.0 + r * 0.004, around * 9.0), 9.0));
                front += amp * glow * mix(vec3(0.50, 0.66, 1.0), vec3(1.0, 0.66, 0.36), warmth)
                    * mix(1.0, smoothstep(230.0, 500.0, r), settled);
            } else {
                float broken = smoothstep(0.40, 0.72, ringNoise(vec2(j + r * 0.004, around * 13.0), 13.0));
                float thin = x * width / (2.5 + radius * 0.007);
                front += amp * broken * (k < 4 ? 0.30 : 0.13) * exp(-thin * thin) * vec3(0.62, 0.72, 1.0)
                    * mix(1.0, smoothstep(300.0, 560.0, r), settled);
            }
        }
        float clear_ = mix(1.0, smoothstep(250.0, 560.0, r), settled);
        warp *= smoothstep(0.0, 0.08, after) * clear_;
        d = mat2(cos(twist * clear_), sin(twist * clear_), -sin(twist * clear_), cos(twist * clear_)) * d;
        d += 24.0 * exp(-after * 4.5) * vec2(sin(after * 97.0), sin(after * 131.0 + 1.0));
        px = s.center + d * (1.0 + wob - warp / max(r, 60.0));
        s.yaw = 0.012 * t;
        shock = exp(-after * 12.0);
        exposure = 1.0 + 0.6 * exp(-after * 16.0);
    }

    vec3 col = renderPair(s, px);
    vec2 raw = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;

    if (after < 0.0) {
        vec3 a = orbitProject(s.a.pos, orbitZoom(t), s.center);
        vec3 b = orbitProject(s.b.pos, orbitZoom(t), s.center);
        col += holeGlow(px, a, s.a.rs, 1.0) + holeGlow(px, b, s.b.rs, 1.0);
        // Light arcing between the two.
        float arcing = smoothstep(55.0, 96.0, orbitSlider(t)) * (1.0 - smoothstep(T_MERGE - 0.35, T_MERGE, t));
        if (arcing > 0.0) {
            vec2 along = normalize(b.xy - a.xy), side = vec2(-along.y, along.x);
            vec2 wob = vec2(fbm(px * 0.022 + vec2(s.tau * 2.4, 0.0), 3), fbm(px * 0.022 + vec2(7.0, -s.tau * 2.4), 3));
            for (int k = 0; k < 3; k++) {
                float way = k == 1 ? -1.0 : 1.0;
                float high = k == 2 ? 0.45 : 1.0;
                vec2 from = a.xy + 2.75 * s.a.rs * a.z * (0.35 * along + 0.94 * way * side);
                vec2 to = b.xy + 2.75 * s.b.rs * b.z * (-0.35 * along + 0.94 * way * side);
                vec2 over = 0.5 * (from + to) + way * side * high * (165.0 + 25.0 * sin(t * 9.0 + float(k) * 2.0));
                vec2 at = px + wob * (k == 2 ? 22.0 : 11.0);
                float best = 1e9, where = 0.0;
                vec2 last = from;
                for (int i = 1; i <= 14; i++) {
                    float u = float(i) / 14.0;
                    vec2 next = mix(mix(from, over, u), mix(over, to, u), u);
                    vec2 seg = next - last;
                    float h = clamp(dot(at - last, seg) / max(dot(seg, seg), 1e-3), 0.0, 1.0);
                    float d2 = dot2(at - last - seg * h);
                    if (d2 < best) { best = d2; where = u - (1.0 - h) / 14.0; }
                    last = next;
                }
                float ends = smoothstep(0.0, 0.18, where) * (1.0 - smoothstep(0.82, 1.0, where));
                float flicker = 0.6 + 0.4 * sin(where * 15.0 - s.tau * 12.0 + float(k) * 2.4);
                float wide = k == 2 ? 6.0 : 22.0;
                col += (vec3(0.92, 0.88, 1.0) * exp(-best / wide) * 2.4 + vec3(0.40, 0.32, 0.95) * 0.40 * exp(-sqrt(best) / 20.0))
                    * ends * flicker * arcing;
            }
        }
        // Streaks falling in during the inhale.
        float fall = smoothstep(T_INHALE, T_INHALE + 0.5, t);
        if (fall > 0.0) {
            vec2 d = raw - s.center;
            float r = length(d), th = atan(d.y, d.x) + 460.0 / (r + 140.0) - 0.9 * (t - T_INHALE);
            float turns = th / 6.28318530718 * 90.0;
            float h = pairHash(vec2(mod(floor(turns), 90.0), 3.0));
            float run = fract(r / 520.0 + (t - T_INHALE) * (1.2 + 1.4 * (t - T_INHALE)) + h * 7.0);
            float thin = exp(-pow((fract(turns) - 0.5) * r / 90.0 * 2.2, 2.0));
            float streak = thin * smoothstep(0.0, 0.08, run) * exp(-run * 6.0) * step(0.45, h);
            col += vec3(0.9, 0.66, 0.38) * streak * fall * smoothstep(60.0, 300.0, r) * 0.8;
        }
    } else {
        col += holeGlow(px, orbitProject(vec3(0.0), s.pxu / ORBIT_PXU, s.center), s.a.rs, 1.0 + 2.0 * shock);
        col += front * (0.75 + 0.8 * exp(-after * 2.0));
        float r = length(raw - s.center);
        col += vec3(1.0, 0.82, 0.60) * 0.20 * exp(-after * 22.0) * exp(-r / 500.0);
    }

    vec3 graded = pairGrade(col, fragCoord, exposure);
    if (after >= 0.0) {
        float r = length(raw - s.center);
        float flash = exp(-max(after - 0.034, 0.0) * 24.0) * (0.96 - 0.12 * smoothstep(100.0, 1300.0, r)) * (1.0 - smoothstep(0.08, 0.12, after));
        graded = mix(graded, vec3(1.0, 0.95, 0.87), flash);
    }
    fragColor = vec4(graded, 1.0);
}
