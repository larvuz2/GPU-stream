// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// c05: space itself rippling. A sheet of luminous threads, stars, and galaxies out to the horizon,
// crossed by the two-armed spiral of waves that the merged hole sends out. Each crest stretches
// what rides on it one way and then squeezes it.

const float CREST_AT = 0.4;       // s the first big crest passes the viewer ("space")
const float BIGGEST_AT = 1.3;     // s of the biggest one ("rippling.")
const float WAVE_HZ = 0.80;       // with the glide, a crest passes the viewer every 0.9 s
const float WAVELENGTH = 13.0;
const float SPIN0 = 3.75 + 6.2831853 * 1.108 * (CREST_AT - 0.4); // puts a crest before the viewer at CREST_AT
const float AMP = 1.45;           // height of the waves
const float STRAIN = 0.55;        // how far a galaxy stretches (log scale)
const float GLIDE = 4.0;          // camera, units a second
const float EYE = 19.0;
const float FOCAL = 1.25;         // in frame widths
const float HORIZON = 0.16;       // from the top
const vec3 SOURCE = vec3(0.0, 9.0, 55.0);

const vec3 AMBER = vec3(1.0, 0.52, 0.12);
const vec3 CYAN = vec3(0.10, 0.80, 1.0);
const vec3 VIOLET = vec3(0.27, 0.10, 0.62);

// The wave grows into its biggest crest and eases again.
float swell(float t) {
    float d = (t - BIGGEST_AT) / 0.45;
    return 1.0 + 0.40 * exp(-d * d);
}

// xy: height and strain phase's cosine; z: its sine; w: distance from the source.
vec4 wave(vec2 p, float t) {
    vec2 d = p - SOURCE.xz;
    float r = length(d);
    float a = atan(d.x, -d.y);
    float ph = 2.0 * a + 6.2831853 * (r / WAVELENGTH - WAVE_HZ * t) + SPIN0;
    float env = smoothstep(2.0, 9.0, r) * (1.0 - 0.45 * smoothstep(30.0, 140.0, r));
    float crest = pow(0.5 + 0.5 * cos(ph), 1.7);
    return vec4((2.0 * crest - 0.75) * AMP * swell(t) * env, cos(ph) * env, sin(ph) * env, r);
}

vec3 starColor(float h) {
    return h < 0.6 ? vec3(0.75, 0.85, 1.0) : h < 0.85 ? vec3(1.0, 0.86, 0.62) : vec3(0.55, 0.75, 1.0);
}

// A spiral galaxy in its own disc, radius 1.
vec3 galaxy(vec2 p, float seed, float spin) {
    float r = length(p);
    if (r > 1.5) return vec3(0.0);
    float a = atan(p.y, p.x);
    vec3 h = hash32(vec2(seed, 7.0));
    float arms = 0.5 + 0.5 * cos(2.0 * a - 7.5 * log(r + 0.05) + spin);
    float clump = valueNoise(vec2(r * 9.0, (a - 2.6 * log(r + 0.05)) * 5.0) + seed * 13.0);
    float disc = exp(-r * r * 2.6);
    vec3 armColor = h.x < 0.34 ? vec3(0.35, 0.62, 1.0) : h.x < 0.67 ? vec3(0.66, 0.50, 1.0) : vec3(0.45, 0.85, 1.0);
    vec3 col = armColor * disc * (0.12 + 1.5 * pow(arms, 3.0) * (0.45 + 1.1 * clump));
    col += vec3(1.0, 0.82, 0.55) * (exp(-r * r * 22.0) * 1.5 + exp(-r * r * 160.0) * 2.0);
    col += vec3(1.0, 0.45, 0.6) * pow(clump, 6.0) * arms * disc * 2.0;
    return col * smoothstep(1.5, 0.9, r);
}

// wave(p, t).x alone, for the march.
float waveHeight(vec2 p, float t) {
    vec2 d = p - SOURCE.xz;
    float r = length(d);
    float ph = 2.0 * atan(d.x, -d.y) + 6.2831853 * (r / WAVELENGTH - WAVE_HZ * t) + SPIN0;
    float env = smoothstep(2.0, 9.0, r) * (1.0 - 0.45 * smoothstep(30.0, 140.0, r));
    return (2.0 * pow(0.5 + 0.5 * cos(ph), 1.7) - 0.75) * AMP * swell(t) * env;
}

// Where a ray meets the sheet, or -1.
float march(vec3 ro, vec3 rd, float t) {
    float tHit = -1.0;
    if (rd.y < -0.01) {
        float t0 = (ro.y - AMP * 1.3 * swell(t)) / -rd.y;
        float t1 = (ro.y + AMP * 0.76 * swell(t)) / -rd.y;
        if (t0 > 220.0) {
            if (t0 < 1500.0) tHit = ro.y / -rd.y;
        } else {
            float step0 = (t1 - t0) / 36.0;
            float prev = t0, tc = t0;
            for (int i = 0; i < 37; i++) {
                vec3 p = ro + rd * tc;
                if (p.y < waveHeight(p.xz, t)) break;
                prev = tc;
                tc += step0;
            }
            for (int i = 0; i < 7; i++) {
                float m = 0.5 * (prev + tc);
                vec3 p = ro + rd * m;
                if (p.y < waveHeight(p.xz, t)) tc = m; else prev = m;
            }
            tHit = tc;
        }
    }
    return tHit;
}

// The sheet seen along a ray that met it at tHit, over the sky behind.
vec3 sheetColor(vec3 ro, vec3 rd, float tHit, vec3 col, vec3 hot, float t, float S, float W) {
    if (tHit > 0.0) {
        vec3 p = ro + rd * tHit;
        vec4 w = wave(p.xz, t);
        vec2 e = vec2(0.15, 0.0);
        vec3 n = normalize(vec3(-(wave(p.xz + e.xy, t).x - wave(p.xz - e.xy, t).x) / 0.3, 1.0,
                                -(wave(p.xz + e.yx, t).x - wave(p.xz - e.yx, t).x) / 0.3));
        vec3 toSource = normalize(SOURCE - p);
        float crest = pow(0.5 + 0.5 * w.y, 3.0) * smoothstep(3.0, 12.0, w.w);
        float near = exp(-w.w / 12.0);
        float lit = max(dot(n, toSource), 0.0);
        vec3 body = mix(vec3(0.004, 0.001, 0.016), vec3(0.028, 0.010, 0.085), smoothstep(-AMP, AMP, w.x));
        body += AMBER * (0.03 + 0.55 * near) * pow(lit, 2.0) * (0.35 + near);
        body += CYAN * 0.10 * pow(crest, 2.0);
        float ridgeLight = pow(0.5 + 0.5 * w.y, 40.0) * smoothstep(3.0, 9.0, w.w);
        float fade = exp(-max(tHit - 45.0, 0.0) / 90.0);
        body += mix(CYAN, vec3(0.7, 0.95, 1.0), 0.3) * ridgeLight * (0.55 + 0.45 * smoothstep(16.0, 32.0, tHit)) * swell(t) * swell(t) * fade;
        body += CYAN * pow(0.5 + 0.5 * w.y, 7.0) * smoothstep(3.0, 9.0, w.w) * 0.10 * fade;

        // threads of the sheet, bunched and spread by the wave
        vec2 dir = normalize(p.xz - SOURCE.xz);
        vec2 uv = (p.xz + dir * w.z * 1.5) / 1.8;
        vec3 n0 = n;
        vec3 ex = vec3(1.0 / (W * FOCAL), 0.0, 0.0) * rd.z, ey = vec3(0.0, 1.0 / (W * FOCAL), 0.0) * rd.z;
        float nr = min(dot(n0, rd), -0.03);
        vec3 dpx = tHit * (ex - rd * dot(n0, ex) / nr);
        vec3 dpy = tHit * (ey - rd * dot(n0, ey) / nr);
        vec2 gu = vec2(length(vec2(dpx.x, dpy.x)), length(vec2(dpx.z, dpy.z))) / 1.8;
        vec2 dist = abs(fract(uv + 0.5) - 0.5) / gu;
        vec2 vis = 1.0 - smoothstep(vec2(0.07), vec2(0.26), gu);
        vec2 cov = clamp(1.1 * S + 0.5 - dist, 0.0, 1.0) * vis + exp(-dist / (3.0 * S)) * 0.22 * vis;
        float thread = max(cov.x, cov.y);
        thread += (1.0 - min(vis.x, vis.y)) * 0.09;
        vec3 tc = mix(VIOLET * 1.3, CYAN, clamp(crest * 1.5, 0.0, 1.0));
        tc = mix(tc, AMBER * 1.3, clamp(near * 1.7, 0.0, 1.0));
        body += tc * thread * (0.13 + 1.2 * crest + 0.8 * near) * fade;

        // stars riding it, each stretched with the strain where it sits
        for (int k = 0; k < 2; k++) {
            float cell = k == 0 ? 1.55 : 0.72;
            vec2 g = (p.xz + dir * w.z * 1.3) / cell + float(k) * 17.3;
            vec3 h = hash32(floor(g));
            if (h.z < (k == 0 ? 0.72 : 0.88)) continue;
            vec2 d = (fract(g) - 0.25 - 0.5 * h.xy) * cell;
            float s = exp(STRAIN * 1.2 * w.y);
            d /= vec2(s, 1.0 / s);
            float foot = tHit / (W * FOCAL);
            float size = max(0.05 + 0.05 * h.x, foot * 1.2);
            float glow = exp(-dot(d, d) / (size * size)) * min(1.0, 0.11 / (foot * 1.4));
            vec2 inCell = min(fract(g), 1.0 - fract(g));
            glow *= smoothstep(0.0, 0.16, min(inCell.x, inCell.y));
            body += starColor(h.y) * glow * (1.2 + 2.6 * crest) * fade;
        }
        col = body + hot * (1.0 - fade) + AMBER * 0.05 * (1.0 - fade);
    }
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    float H = iResolution.y;
    float S = W / 1080.0;
    float t = iTime;
    vec2 q = vec2(fragCoord.x / W - 0.5, (fragCoord.y - (1.0 - HORIZON) * H) / W);
    vec3 ro = vec3(sin(t * 0.5) * 0.5, EYE - 0.35 * t, GLIDE * t);
    vec3 rd = normalize(vec3(q, FOCAL));
    float beat = 0.5 + 0.5 * sin(6.2831853 * WAVE_HZ * t);

    // sky
    vec3 sv = SOURCE - ro;
    vec2 sq = FOCAL * sv.xy / sv.z;
    float srad = FOCAL * 3.6 / sv.z;
    vec2 sd = q - sq;
    float sr = length(sd);
    vec3 col = mix(vec3(0.010, 0.004, 0.030), vec3(0.002, 0.001, 0.010), smoothstep(0.0, 0.35, q.y));
    float neb = fbm(vec2(q.x * 3.0, q.y * 7.0) + 4.0, 5);
    col += VIOLET * 0.09 * smoothstep(-0.1, 0.8, neb) * exp(-max(q.y, 0.0) * 5.0);
    {
        vec2 g = fragCoord / (26.0 * S);
        vec3 h = hash32(floor(g));
        float d = length(fract(g) - 0.2 - 0.6 * h.xy) * 26.0;
        col += starColor(h.z) * exp(-d * d * 0.45) * step(0.83, h.z) * (0.3 + 2.0 * pow(h.x, 4.0));
    }
    vec3 hot = AMBER * (0.50 * exp(-sr / (srad * 1.1)) + 0.035 * exp(-sr / (srad * 4.0))) * (1.0 + 0.2 * beat);
    col += hot;

    // the sheet
    // two rays through the pixel's top and bottom find the crests' outlines, which get four
    vec3 up = vec3(0.0, 0.42 / W, 0.0);
    float tLow = march(ro, normalize(vec3(q, FOCAL) - up), t);
    float tHigh = march(ro, normalize(vec3(q, FOCAL) + up), t);
    vec3 sky = col;
    if (abs(tHigh - tLow) > 0.035 * max(tLow, 1.0) || (tHigh < 0.0) != (tLow < 0.0)) {
        col = vec3(0.0);
        for (int i = 0; i < 4; i++) {
            vec2 o = vec2(float(i) * 0.25 - 0.375, fract(float(i) * 0.5 + 0.25) - 0.5 + (i < 2 ? -0.125 : 0.125));
            vec3 rdi = normalize(vec3(q + o / W, FOCAL));
            col += sheetColor(ro, rdi, march(ro, rdi, t), sky, hot, t, S, W);
        }
        col *= 0.25;
    } else {
        col = sheetColor(ro, rd, 0.5 * (tLow + tHigh), sky, hot, t, S, W);
    }

    // the haze of light where the sheet runs out of sight, hiding its last rows
    vec3 seam = mix(VIOLET * 0.55, AMBER * 0.6, exp(-abs(q.x) * 4.0));
    float below = max(-q.y, 0.0);
    col = mix(col, seam * 0.45 + hot * 0.7, exp(-below * 38.0) * step(q.y, 0.0));
    col += seam * exp(-abs(q.y) * 55.0) * 0.38;

    // galaxies, standing just over the sheet, far to near
    for (int i = 0; i < 17; i++) {
        float fi = float(i);
        vec3 h = hash32(vec2(fi, 31.0));
        // hand placed: x, distance, radius
        vec3 g = i == 0 ? vec3(-20.0, 74.0, 3.0) : i == 1 ? vec3(17.0, 69.0, 3.2) : i == 2 ? vec3(-8.0, 62.0, 2.0)
            : i == 3 ? vec3(25.0, 55.0, 2.6) : i == 4 ? vec3(-22.0, 49.0, 3.4) : i == 5 ? vec3(8.0, 42.0, 2.0)
            : i == 6 ? vec3(-10.0, 38.0, 2.5) : i == 7 ? vec3(15.0, 34.0, 2.7) : i == 8 ? vec3(-15.0, 30.0, 1.7)
            : i == 9 ? vec3(2.5, 30.0, 2.3) : i == 10 ? vec3(-6.5, 24.0, 2.4) : i == 11 ? vec3(10.0, 24.5, 1.7)
            : i == 12 ? vec3(5.6, 20.0, 2.0) : i == 13 ? vec3(-8.0, 18.0, 1.3) : i == 14 ? vec3(-2.6, 15.5, 1.55)
            : i == 15 ? vec3(7.6, 27.0, 1.0) : vec3(-4.0, 50.0, 1.8);
        vec4 w = wave(g.xy, t);
        vec3 c = vec3(g.x, w.x + 0.45 + 0.35 * g.z, g.y) - ro;
        if (c.z < 8.0) continue;
        vec2 at = FOCAL * c.xy / c.z;
        float rad = FOCAL * g.z * 1.12 / c.z;
        vec2 d = (q - at) / rad;
        float s = exp(STRAIN * swell(t) * w.y);
        d /= vec2(s, 1.0 / s);
        if (dot(d, d) > 4.0) continue;
        float tilt = (h.x - 0.5) * 1.4;
        vec2 local = rot2(tilt) * d;
        local.y /= 0.50 + 0.35 * h.y;
        vec3 light = galaxy(local, fi + 1.0, t * 1.5 + h.z * 6.0);
        float crest = pow(0.5 + 0.5 * w.y, 3.0);
        col += light * (0.85 + 0.7 * crest) * exp(-max(c.z - 40.0, 0.0) / 110.0);
        // its light pooled on the sheet below
        vec2 pool = (q - at + vec2(0.0, rad * 0.9)) / (rad * vec2(1.3 * s, 0.35 / s));
        col += vec3(0.25, 0.35, 0.8) * exp(-dot(pool, pool) * 1.6) * 0.07;
    }

    // the one hole left: a shadow in a ring of amber fire
    float u = (sr - srad) / srad;
    float inside = clamp(0.5 - (sr - srad) * W, 0.0, 1.0);
    col *= 1.0 - inside;
    float ang = atan(sd.y, sd.x);
    float fil = 0.75 + 0.5 * valueNoise(vec2(ang * 7.0 - t * 5.0, u * 9.0));
    col += vec3(1.0, 0.80, 0.45) * exp(-abs(u - 0.07) * 17.0) * 2.4 * fil;
    col += AMBER * exp(-max(u, 0.0) * 5.0) * step(0.0, u) * 0.9 * fil;
    // the thin disc seen nearly edge on, passing in front
    vec2 dq = vec2(sd.x, (sd.y + sd.x * 0.05 + srad * 0.10) * 10.0) / srad;
    float dr = length(dq);
    float streak = smoothstep(1.02, 1.3, dr) * exp(-max(dr - 1.3, 0.0) * 1.7);
    float grain = 0.55 + 0.9 * valueNoise(vec2(dr * 14.0, atan(dq.y, dq.x) * 3.0 - t * 6.0));
    float front = sd.y + srad * 0.10 < 0.0 ? 1.0 : step(srad, sr);
    col += mix(AMBER, vec3(1.0, 0.85, 0.55), exp(-max(dr - 1.2, 0.0) * 2.0)) * streak * grain * front * 1.5 * (1.0 - 0.35 * dq.x / (abs(dq.x) + 1.0));
    // a long flare across the lens
    col += AMBER * exp(-abs(sd.y + srad * 0.1) * W / (2.5 * S)) * exp(-abs(sd.x) / (srad * 3.5)) * (1.0 - inside) * 0.35;

    col *= 1.0 - 0.35 * smoothstep(0.35, 1.3, length(vec2(q.x * 1.5, (q.y + 0.54) * 0.8)));
    col = filmGrain(col, 0.02, hash13(vec3(fragCoord, iFrame)) * 2.0 - 1.0);
    col = linearToSrgb(tonemapACES(col * 1.15)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
