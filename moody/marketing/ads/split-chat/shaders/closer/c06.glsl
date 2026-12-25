// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// c06: we ride the light to a small blue Earth, then everything stills and, far above it, the one
// hole left shows its ring.

const float T_CRUISE = 2.6;     // s at full speed before the braking starts
const float T_STILL = 3.4;      // the hard quiet beat: flight over, only the Earth turns ("So..." is at 3.23)
const float T_RING = 4.50;      // "already": the ring lights
const float EARTH_R = 0.220;    // final radius, frame widths
const float EARTH_Y = 0.455;    // Earth's center, from the top
const float RING_Y = 0.205;     // the ring's, from the top
const float RING_R = 0.040;

const vec3 AMBER = vec3(1.0, 0.50, 0.11);

// Distance flown (1 a second at cruise) and the speed.
vec2 flight(float t) {
    float span = max(T_STILL - T_CRUISE, 1e-3);
    float x = clamp((t - T_CRUISE) / span, 0.0, 1.0);
    float d = min(t, T_CRUISE) + span * (x - x * x * x / 3.0);
    return vec2(d, t >= T_STILL ? 0.0 : 1.0 - x * x);
}

float flownAtEnd() { return T_CRUISE + (T_STILL - T_CRUISE) * 2.0 / 3.0; }

vec3 starTint(float h) {
    return h < 0.55 ? vec3(0.70, 0.83, 1.0) : h < 0.8 ? vec3(1.0, 0.95, 0.88) : h < 0.92 ? vec3(1.0, 0.68, 0.34) : vec3(0.62, 0.50, 1.0);
}

// Stars on radial lanes about the vanishing point, smeared by the speed.
vec3 streaks(vec2 q, vec2 fl, float W) {
    float r = length(q);
    float a = atan(q.y, q.x) / 6.2831853 + 0.5;
    float px = 1.0 / W;
    float S = W / 1080.0;
    vec3 sum = vec3(0.0);
    for (int l = 0; l < 4; l++) {
        float lanes = l == 0 ? 67.0 : l == 1 ? 131.0 : l == 2 ? 233.0 : 397.0;
        float cell = floor(a * lanes);
        for (int j = -1; j <= 1; j++) {
            float id = mod(cell + float(j), lanes);
            vec3 h = hash32(vec2(id, float(l) * 37.0 + 3.0));
            float lane = (cell + float(j) + 0.15 + 0.7 * h.x) / lanes;
            float side = abs(a - lane) * 6.2831853 * r;
            float z = fract(h.y - fl.x * (0.34 + 0.12 * float(l)));
            float z2 = z + fl.y * (0.075 - 0.01 * float(l));
            float head = 0.085 / (z + 0.03);
            float tail = 0.085 / (z2 + 0.03);
            float along = clamp(r, tail, head);
            float d = length(vec2(side, r - along));
            float grow = clamp((head - 0.06) * 1.6, 0.0, 1.0);
            float width = (0.55 + 1.9 * h.z * h.z * grow) * S + 0.25 * px * W * S;
            float taper = head - tail > 0.002 ? mix(0.12, 1.0, clamp((r - tail) / (head - tail), 0.0, 1.0)) : 1.0;
            float fade = smoothstep(0.0, 0.18, 1.0 - z) * grow;
            float core = exp(-d * d / (width * width * px * px));
            sum += starTint(h.z) * (core * (0.8 + 1.8 * h.z) + exp(-d / (6.0 * S * px)) * 0.10 * h.z * h.z) * taper * fade;
        }
    }
    return sum;
}

vec3 galaxy(vec2 p, float seed, float spin, vec3 armColor) {
    float r = length(p);
    if (r > 1.6) return vec3(0.0);
    float a = atan(p.y, p.x);
    float wind = 2.0 * a - 7.0 * log(r + 0.05) + spin;
    float arms = 0.5 + 0.5 * cos(wind);
    float clump = fbm(vec2(r * 8.0, (a - 3.5 * log(r + 0.05)) * 3.0) + seed * 11.0, 4) * 0.5 + 0.5;
    float disc = exp(-r * r * 2.4);
    float dust = smoothstep(0.55, 0.75, valueNoise(vec2(r * 14.0, (a - 3.5 * log(r + 0.05)) * 6.0) + seed));
    vec3 col = armColor * disc * (0.09 + 2.2 * pow(arms, 3.0) * clump * clump);
    col *= 1.0 - 0.55 * dust * smoothstep(0.1, 0.35, r);
    col += vec3(1.0, 0.80, 0.52) * (exp(-r * r * 18.0) * 1.3 + exp(-r * r * 130.0) * 2.5);
    col += vec3(1.0, 0.40, 0.55) * pow(clump, 9.0) * arms * disc * 9.0;
    vec2 g = p * 60.0 + seed;
    vec3 h = hash32(floor(g));
    col += vec3(0.8, 0.9, 1.0) * exp(-dot(fract(g) - 0.5, fract(g) - 0.5) * 30.0) * step(0.90, h.x) * disc * arms * 2.5;
    return col * smoothstep(1.6, 0.9, r);
}

vec3 earth(vec2 q, float R, float t, float W) {
    vec2 p = q / R;
    float r = length(p);
    vec3 L = normalize(vec3(-0.80, 0.40, 0.30));
    vec3 col = vec3(0.0);
    if (r < 1.0 + 1.5 / (R * W)) {
        float z = sqrt(max(1.0 - r * r, 0.0));
        vec3 n = vec3(p, z);
        vec3 m = n;
        m.yz = rot2(0.38) * m.yz;
        m.xz = rot2(2.2 + t * 0.11) * m.xz;
        m.xy = rot2(-0.30) * m.xy;
        float detail = smoothstep(40.0, 200.0, R * W);
        vec3 warp = vec3(fbm(m * 2.3 + 5.0, 4, 2.02, 0.5), fbm(m * 2.3 + 11.0, 4, 2.02, 0.5), fbm(m * 2.3 + 17.0, 4, 2.02, 0.5));
        float height = fbm(m * 1.55 + warp * 0.55 + 2.0, 6, 2.05, 0.55);
        float land = smoothstep(0.035, 0.06, height);
        float fine = fbm(m * 9.0, 4, 2.02, 0.55) * detail;
        float lat = abs(m.y);
        vec3 ocean = mix(vec3(0.004, 0.035, 0.16), vec3(0.006, 0.15, 0.32), smoothstep(-0.10, 0.045, height));
        vec3 ground = mix(vec3(0.028, 0.075, 0.030), vec3(0.24, 0.16, 0.080), smoothstep(-0.15, 0.3, fine + warp.x * 0.6 - lat * 0.4 + 0.1));
        ground = mix(ground, vec3(0.13, 0.10, 0.075), smoothstep(0.16, 0.32, height + fine * 0.15));
        vec3 albedo = mix(ocean, ground, land);
        albedo = mix(albedo, vec3(0.72, 0.78, 0.85), smoothstep(0.80, 0.88, lat + fine * 0.12));

        vec3 sw = m + warp * 0.30;
        sw.xz = rot2(sw.y * 1.9) * sw.xz;
        float cloud = fbm(sw * vec3(2.3, 4.6, 2.3) + vec3(t * 0.02, 0.0, 0.0), 6, 2.1, 0.58);
        cloud = smoothstep(-0.04, 0.36, cloud + 0.10 * fbm(m * 17.0, 3, 2.0, 0.5) * detail);

        float nl = dot(n, L);
        float day = smoothstep(-0.10, 0.28, nl);
        vec3 lit = albedo * (max(nl, 0.0) * 2.1 + 0.015);
        vec3 half0 = normalize(L + vec3(0.0, 0.0, 1.0));
        lit += vec3(1.0, 0.85, 0.65) * pow(max(dot(n, half0), 0.0), 60.0) * (1.0 - land) * 0.9;
        lit = mix(lit, vec3(0.85, 0.88, 0.93) * (max(nl, 0.0) * 1.35 + 0.012), cloud * 0.92);
        lit += vec3(0.6, 0.20, 0.06) * smoothstep(0.22, 0.02, abs(nl - 0.04)) * (0.10 + 0.5 * cloud) * 0.35;
        // cities on the night side
        vec3 cg = m * 70.0;
        float town = smoothstep(0.08, 0.30, fbm(m * 7.0 + 3.0, 3, 2.0, 0.5)) * step(0.62, hash13(floor(cg)));
        float spark = exp(-dot(fract(cg) - 0.5, fract(cg) - 0.5) * 14.0);
        lit += vec3(1.0, 0.58, 0.20) * town * spark * land * (1.0 - day) * (1.0 - cloud) * 1.5 * detail;
        lit += vec3(0.002, 0.005, 0.016) * (1.0 - day);
        // air seen along the limb
        float limb = pow(1.0 - z, 2.6);
        lit = mix(lit, vec3(0.10, 0.38, 1.0) * (0.04 + 1.3 * smoothstep(-0.25, 0.5, nl)), limb * 0.85);
        col = lit * clamp((1.0 - r) * R * W + 0.5, 0.0, 1.0);
    }
    vec2 dir = p / max(r, 1e-4);
    float sunSide = smoothstep(-0.45, 0.75, dot(dir, normalize(L.xy)));
    float out0 = max(r - 1.0, 0.0);
    float air = exp(-out0 * 38.0) * 1.1 + exp(-out0 * 9.0) * 0.12;
    col += vec3(0.12, 0.48, 1.0) * air * (0.05 + 0.95 * sunSide) * smoothstep(0.985, 1.0, r);
    col += vec3(0.6, 0.85, 1.0) * exp(-abs(r - 1.012) * R * W * 0.55) * sunSide * sunSide * 0.7;
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    float H = iResolution.y;
    float S = W / 1080.0;
    float t = iTime;
    vec2 q = vec2(fragCoord.x / W - 0.5, (fragCoord.y - (1.0 - EARTH_Y) * H) / W);
    vec2 fl = flight(t);
    float left = flownAtEnd() - fl.x;
    float quiet = step(T_STILL, t);
    float R = EARTH_R / (1.0 + 9.0 * left);
    float rq = length(q);

    vec3 col = vec3(0.0015, 0.002, 0.007);
    float neb = fbm(q * 2.2 + vec2(7.0, 3.0), 5);
    col += mix(vec3(0.030, 0.008, 0.075), vec3(0.004, 0.030, 0.070), smoothstep(-0.3, 0.3, q.x + neb)) * smoothstep(0.0, 0.7, neb) * (1.0 - 0.8 * quiet);

    // the far stars, still ones
    {
        vec2 g = fragCoord / (34.0 * S);
        vec3 h = hash32(floor(g));
        float d = length(fract(g) - 0.2 - 0.6 * h.xy) * 34.0;
        float clear0 = smoothstep(0.05, 0.22, length(q - vec2(0.0, (EARTH_Y - RING_Y) * H / W)));
        col += starTint(h.z) * exp(-d * d * 0.5) * step(0.85, h.z) * (0.12 + 1.3 * pow(h.x, 5.0)) * mix(1.0, clear0, quiet);
    }
    // the flight's own stars die into points as it brakes
    col += streaks(q, fl, W) * mix(1.0, 0.0, smoothstep(T_STILL - 0.35, T_STILL, t)) * smoothstep(R * 0.6, R * 1.9 + 0.03, rq);

    // galaxies going by
    for (int i = 0; i < 7; i++) {
        vec3 h = hash32(vec2(float(i), 91.0));
        // direction on screen, and the distance flown at which it passes the eye
        float ang = i == 0 ? 2.45 : i == 1 ? 0.35 : i == 2 ? 4.15 : i == 3 ? 1.25 : i == 4 ? 5.55 : i == 5 ? 2.9 : 0.9;
        float pass = i == 0 ? 0.62 : i == 1 ? 1.05 : i == 2 ? 1.55 : i == 3 ? 1.98 : i == 4 ? 2.34 : i == 5 ? 2.75 : 3.25;
        float z = pass - fl.x;
        if (z < 0.06 || z > 2.2) continue;
        vec2 at = vec2(cos(ang), sin(ang)) * (0.17 / z) * vec2(1.0, i == 3 ? 1.5 : 1.15);
        float rad = 0.105 / z;
        vec2 p = (q - at) / rad;
        if (dot(p, p) > 3.0) continue;
        p = rot2(h.x * 6.28) * p;
        p.y /= 0.36 + 0.42 * h.y;
        vec3 arm = i % 3 == 0 ? vec3(0.30, 0.55, 1.0) : i % 3 == 1 ? vec3(0.65, 0.42, 1.0) : vec3(0.30, 0.82, 1.0);
        col += galaxy(p, float(i) + 1.0, h.z * 6.0 + t, arm) * smoothstep(2.2, 1.2, z) * smoothstep(0.06, 0.2, z) * (1.0 - quiet);
    }

    // the light we ride: it runs ahead of us into the Earth
    float run = clamp(t / (T_STILL - 0.25), 0.0, 1.0);
    vec2 head = vec2(0.05 * sin(t * 2.3) * (1.0 - run), -0.50 * pow(1.0 - run, 1.7));
    float alive = 1.0 - smoothstep(T_STILL - 0.5, T_STILL - 0.12, t);
    if (alive > 0.0) {
        vec2 tail = vec2(-head.x * 2.0, head.y - 0.95 * (1.0 - 0.7 * run));
        vec2 ax = tail - head;
        float s = clamp(dot(q - head, ax) / dot(ax, ax), 0.0, 1.0);
        vec2 off = q - head - ax * s;
        float side = dot(off, normalize(vec2(-ax.y, ax.x)));
        float end0 = length(off - normalize(vec2(-ax.y, ax.x)) * side);
        float width = mix(0.004, 0.075, s) * (1.0 - 0.6 * run);
        vec3 beam = vec3(0.0);
        for (int k = 0; k < 5; k++) {
            float fk = float(k);
            float wave = sin(s * (13.0 + 3.0 * fk) - t * (21.0 + 2.0 * fk) + fk * 2.2) * width * (0.25 + 0.17 * fk);
            beam += mix(AMBER, vec3(1.0, 0.85, 0.55), fk / 4.0) * exp(-abs(side - wave) * W / (2.2 * S)) * 0.45;
        }
        beam += AMBER * exp(-side * side / (width * width)) * 0.35;
        beam *= (1.0 - s) * (1.0 - s) * exp(-end0 * 60.0);
        float d = length(q - head);
        float size = mix(0.022, 0.006, run);
        beam += vec3(1.0, 0.90, 0.68) * exp(-d * d / (size * size)) * 3.0 + AMBER * exp(-d / (size * 2.6)) * 0.75;
        beam += AMBER * exp(-abs(q.y - head.y) * W / (2.0 * S)) * exp(-abs(q.x - head.x) / (size * 7.0)) * 0.5;
        col += beam * alive;
    }
    // what is left of the pair's glow, behind us
    col += AMBER * 0.22 * exp(-(q.y + 0.85) * (q.y + 0.85) * 6.0 - q.x * q.x * 3.0) * (1.0 - smoothstep(0.0, 1.4, t));

    // Earth
    vec3 planet = earth(q, R, t, W);
    float body = clamp((R - rq) * W + 0.5, 0.0, 1.0);
    col = col * (1.0 - body) + planet;
    // while it is only a point, a blue spark
    col += vec3(0.20, 0.55, 1.0) * exp(-rq / (R * 0.8 + 0.004)) * 0.9 * (1.0 - smoothstep(0.01, 0.09, R));

    // the one ring, tiny and far
    if (t > T_RING) {
        float on = smoothstep(T_RING, T_RING + 0.09, t);
        float flare = exp(-max(t - T_RING - 0.1, 0.0) * 4.0);
        vec2 c = q - vec2(0.0, (EARTH_Y - RING_Y) * H / W);
        float r = length(c);
        float a = atan(c.y, c.x);
        float grain = 0.8 + 0.35 * valueNoise(vec2(a * 5.0 - t * 1.6, 0.5)) + 0.25 * sin(a - t * 0.9);
        float d = abs(r - RING_R) * W / S;
        vec3 ring = vec3(1.0, 0.82, 0.50) * exp(-d * d / 14.0) * 3.0 * grain;
        ring += AMBER * (exp(-d / 13.0) * 0.55 * step(RING_R, r) + exp(-d / 5.0) * 0.25 * step(r, RING_R));
        ring += AMBER * exp(-r / (RING_R * 2.6)) * 0.11 * smoothstep(RING_R * 0.9, RING_R * 1.15, r);
        // it has not finished ringing
        float wave = fract((t - T_RING) * 0.55);
        for (int k = 0; k < 2; k++) {
            float ph = fract(wave + 0.5 * float(k));
            float born = step(0.5 * float(k), (t - T_RING) * 0.55);
            ring += AMBER * exp(-abs(r - RING_R * (1.3 + 4.0 * ph)) * W / (1.6 * S)) * (1.0 - ph) * (1.0 - ph) * 0.34 * born;
        }
        float spike = exp(-abs(c.y) * W / (1.6 * S)) * exp(-abs(c.x) / 0.07) + exp(-abs(c.x) * W / (1.6 * S)) * exp(-abs(c.y) / 0.045);
        ring += vec3(1.0, 0.75, 0.45) * spike * smoothstep(RING_R, RING_R * 1.4, r) * (0.22 + 1.2 * flare);
        col += ring * on * (1.0 + 0.7 * flare);
    }

    col = filmGrain(col, 0.012, hash13(vec3(fragCoord, iFrame)) * 2.0 - 1.0);
    col = linearToSrgb(tonemapACES(col * 1.15)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
