// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The cinematic look: one or two black holes with their disks, marched as bent light rays, over a
// lensed star field. Include orbit.glsl first. A world unit is hole A's Schwarzschild radius; the
// camera looks along -z from ORBIT_CAM. Pixels are those of a 1080x1920 frame, y downward.
//
// Each step bends the ray by -1.5 rs h^2 q / r^5 for each hole (exact for one Schwarzschild hole),
// with steps in proportion to the distance to the nearer one. Rays that pass both bounding spheres
// are not marched; their stars take the thin-lens deflection 2 rs / b.

struct Hole {
    vec3 pos;
    float rs;       // 0 removes it
    vec3 normal;    // of its disk
    float outer;    // disk's outer radius in rs
};

struct Pair {
    Hole a, b;
    float tau;      // disk time, runs faster as the pair closes
    float merge;    // 0..1, the two disks shredding into one spiral around both
    float stretch;  // 0..1, tidal reach of each disk toward the other
    float phase;    // the orbit's, turns the common spiral
    float pxu;      // pixels per world unit at the origin
    vec2 center;    // the origin's pixel
    float yaw;      // turns the sky, the camera's arc
};

const float DISK_IN = 2.7;

float pairHash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

// Value noise that repeats every `period` cells in y.
float ringNoise(vec2 p, float period) {
    vec2 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    float y0 = mod(i.y, period), y1 = mod(i.y + 1.0, period);
    return mix(mix(pairHash(vec2(i.x, y0)), pairHash(vec2(i.x + 1.0, y0)), f.x),
               mix(pairHash(vec2(i.x, y1)), pairHash(vec2(i.x + 1.0, y1)), f.x), f.y);
}

// Deep amber to white hot.
vec3 heatColor(float t) {
    vec3 c = mix(vec3(0.30, 0.050, 0.004), vec3(1.0, 0.30, 0.035), smoothstep(0.0, 0.42, t));
    c = mix(c, vec3(1.0, 0.64, 0.25), smoothstep(0.38, 0.72, t));
    return mix(c, vec3(1.0, 0.92, 0.82), smoothstep(0.68, 1.15, t));
}

// Streaks along the orbit: radius x, angle in turns, footprint of a pixel in x.
float filaments(float x, float turn, float fp) {
    float warp = ringNoise(vec2(x * 1.3, turn * 9.0), 9.0) - 0.5;
    float n1 = ringNoise(vec2(x * 2.3 + warp * 1.6, turn * 5.0), 5.0);
    float n2 = ringNoise(vec2(x * 6.1 + warp * 2.5, turn * 11.0 + 7.0), 11.0);
    float n3 = ringNoise(vec2(x * 15.0 + warp * 4.0, turn * 23.0 + 3.0), 23.0);
    n2 = mix(0.5, n2, 1.0 - smoothstep(0.05, 0.15, fp));
    n3 = mix(0.5, n3, 1.0 - smoothstep(0.018, 0.055, fp));
    return 0.34 * n1 + 0.38 * n2 + 0.28 * n3;
}

// Light (rgb) and opacity (a) of one hole's disk where the ray crosses its plane at rel.
vec4 holeDisk(Hole h, vec3 rel, vec3 rd, vec3 toward, float tau, float stretch, float fp) {
    float r = length(rel);
    float x = r / h.rs;
    vec3 e1 = normalize(cross(h.normal, vec3(0.0, 0.0, 1.0)));
    vec3 e2 = cross(h.normal, e1);
    float ang = atan(dot(rel, e2), dot(rel, e1));
    float lean = max(0.0, dot(rel / r, toward));
    float reach = h.outer * (1.0 + 0.75 * stretch * lean * lean * lean * lean * lean * lean);
    if (x < DISK_IN || x > reach) return vec4(0.0);
    float turns = ang / 6.28318530718;
    float omega = pow(DISK_IN / x, 1.5);
    float turn, n;
    if (h.rs < 1.3) {
        turn = turns - tau * 0.42 * omega;
        n = filaments(x, turn, fp / h.rs);
    } else {
        // The big hole's disk: shear winds noise into grooves without end, so it is bounded and
        // handed from one layer to a second half a period away.
        float ref = 0.555;
        turn = turns - tau * 0.42 * ref + 0.55 * log(x);
        float sum = 0.0, power = 0.0;
        for (int k = 0; k < 2; k++) {
            float phase = fract(tau / 3.2 + 0.5 * float(k));
            float weight = 1.0 - abs(2.0 * phase - 1.0);
            float local = turns - tau * 0.42 * ref - (omega - ref) * 0.42 * (phase - 0.5) * 3.2
                + 0.12 * x + 0.37 * float(k);
            float stir = ringNoise(vec2(x * 1.1 + 5.0 * float(k), local * 8.0), 8.0) - 0.5;
            sum += weight * (filaments(x + 0.7 * stir, local, fp / h.rs) - 0.5);
            power += weight * weight;
        }
        n = 0.5 + sum / sqrt(max(power, 1e-4));
    }
    float clump = ringNoise(vec2(x * 0.9 + 4.0, turn * 4.0), 4.0);
    // Short bright knots along the streaks, so the disk does not read as grooves.
    float knot = ringNoise(vec2(x * 1.7 + 9.0, (turn + x * 0.06) * 13.0), 13.0);
    float fil = smoothstep(0.30, 0.72, n) * (0.35 + 0.8 * clump) * (0.45 + 1.1 * knot);
    float inner = smoothstep(DISK_IN, DISK_IN + 0.25, x);
    float edge = (1.0 - smoothstep(reach * 0.55, reach, x + (n - 0.5) * 2.6)) * (1.0 - smoothstep(reach - 1.0, reach, x));
    float fall = pow(DISK_IN / x, 1.12);
    // Disk gas orbits with `turn` increasing; the side coming at the camera is brighter.
    vec3 vel = normalize(cross(h.normal, rel));
    float beta = 0.42 * sqrt(DISK_IN / x);
    float g = sqrt(1.0 - beta * beta) / (1.0 + beta * dot(vel, rd));
    float boost = g * g * g;
    float hot = clamp((fall * 1.05 + 0.3 * (fil - 0.5)) * (0.45 + 0.6 * g) - 0.05, 0.0, 1.15);
    float body = inner * edge * (0.09 + 1.25 * fil * fil);
    vec3 light = heatColor(hot) * body * (0.22 + 2.3 * fall * fall) * boost;
    light += vec3(1.0, 0.86, 0.66) * inner * exp(-6.0 * (x - DISK_IN)) * 1.2 * boost;
    float alpha = clamp(inner * edge * (0.25 + 0.9 * fil) * clamp(fall * 2.0, 0.3, 1.0), 0.0, 0.93);
    return vec4(light, alpha);
}

// The spiral the two disks are torn into, in the orbit's plane around both.
vec4 commonDisk(Pair s, vec3 rel, vec3 n, vec3 rd, float fp) {
    float r = length(rel);
    float sep = length(s.b.pos - s.a.pos);
    float rInner = 0.40 * sep + 2.2, rout = 1.15 * sep + 6.5;
    if (r < rInner || r > rout) return vec4(0.0);
    vec3 e1 = normalize(cross(n, vec3(0.0, 0.0, 1.0)));
    vec3 e2 = cross(n, e1);
    float ang = atan(dot(rel, e2), dot(rel, e1));
    float spin = ang - s.phase * 1.0;
    float wind = 7.5 * log(r);
    float arm = 0.5 + 0.5 * cos(2.0 * spin + wind);
    arm *= arm * arm;
    float fil = filaments(r * 0.75, ang / 6.28318530718 + wind * 0.11 - s.tau * 0.16, fp * 0.75);
    fil = smoothstep(0.3, 0.72, fil);
    float edge = smoothstep(rInner, rInner + 1.6, r + (fil - 0.5) * 1.2) * (1.0 - smoothstep(rout * 0.55, rout, r + (fil - 0.5) * 2.0));
    vec3 vel = normalize(cross(n, rel));
    float g = 1.0 / (1.0 + 0.25 * dot(vel, rd));
    float hot = clamp(0.25 + 0.75 * arm * (rInner / r) + 0.35 * (fil - 0.4), 0.0, 1.15);
    float body = edge * s.merge * (0.04 + 2.0 * arm * (0.3 + fil) + 0.25 * fil * fil);
    return vec4(heatColor(hot) * body * g * g * g * 1.25 * sqrt(rInner / r), clamp(edge * s.merge * (arm + 0.25 * fil), 0.0, 0.7));
}

float skyNoise(vec3 p) {
    vec3 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    vec2 o = i.xy + i.z * vec2(37.0, 17.0);
    float low = mix(mix(pairHash(o), pairHash(o + vec2(1.0, 0.0)), f.x),
                    mix(pairHash(o + vec2(0.0, 1.0)), pairHash(o + 1.0), f.x), f.y);
    o += vec2(37.0, 17.0);
    float high = mix(mix(pairHash(o), pairHash(o + vec2(1.0, 0.0)), f.x),
                     mix(pairHash(o + vec2(0.0, 1.0)), pairHash(o + 1.0), f.x), f.y);
    return mix(low, high, f.z);
}

// Stars, and a diagonal band of dust with warm and blue glow, by direction. `foot` is the angle one
// pixel covers after lensing: stars grow to it and dim, so magnified sky does not sparkle.
vec3 pairSky(vec3 d, float pixel, float foot) {
    vec3 col = vec3(0.0014, 0.0019, 0.0038);
    float cloud = 0.55 * skyNoise(d * 9.0 + 2.0) + 0.28 * skyNoise(d * 21.0 + 7.0) + 0.17 * skyNoise(d * 47.0);
    float across = dot(d, vec3(-0.60, 0.80, 0.0)) + 0.025 + 0.11 * (cloud - 0.5);
    float wide = exp(-across * across / 0.035);
    float band = exp(-across * across / 0.0075);
    float puff = smoothstep(0.34, 0.70, cloud);
    float hue = smoothstep(0.34, 0.60, skyNoise(d * 7.0 + 31.0));
    vec3 tint = mix(vec3(0.010, 0.019, 0.050), vec3(0.070, 0.034, 0.014), hue);
    col += vec3(0.0035, 0.0060, 0.0145) * wide + tint * band * (0.16 + 1.25 * puff * puff);
    col += vec3(0.003, 0.008, 0.021) * smoothstep(0.52, 0.80, skyNoise(d * 5.0 + 11.0))
         + vec3(0.012, 0.004, 0.010) * smoothstep(0.62, 0.85, skyNoise(d * 6.0 + 57.0));
    if (band > 0.02) {
        float rift = 0.6 * skyNoise(d * 34.0 + 3.0) + 0.4 * skyNoise(d * 83.0);
        col *= 1.0 - 0.72 * smoothstep(0.50, 0.68, rift) * exp(-across * across / 0.0030);
        float grain = mix(0.5, skyNoise(d * 290.0), 1.0 - smoothstep(0.25, 0.8, foot * 290.0));
        col *= 1.0 + 1.3 * band * (grain - 0.5);
    }
    vec2 uv = vec2(atan(d.x, -d.z), asin(clamp(d.y, -1.0, 1.0)));
    for (int k = 0; k < 3; k++) {
        float scale = k == 0 ? 21.0 : k == 1 ? 52.0 : 125.0;
        vec2 q = uv * scale + float(k) * 17.3;
        vec2 id = floor(q);
        float h = pairHash(id + float(k) * 71.0);
        float share = (k == 0 ? 0.24 : k == 1 ? 0.34 : 0.36) + (k == 0 ? 0.08 : 0.34) * band;
        if (h > share) continue;
        vec2 at = vec2(pairHash(id + 5.2), pairHash(id + 9.7)) * 0.7 + 0.15;
        float dist = length(q - id - at) / scale;
        float base = pixel * (k == 0 ? 1.55 : k == 1 ? 1.10 : 0.85);
        float size = min(max(base, foot * 0.85), 0.15 / scale);
        float flux = min(1.0, pow(base / size, 1.3));
        float vary = pairHash(id + 2.1);
        float bright = (k == 0 ? 0.85 : k == 1 ? 0.34 : 0.14) * (0.45 + 1.1 * pairHash(id + 13.4));
        float glint = pairHash(id + 4.4);
        if (glint > 0.6) bright *= 1.0 + 0.45 * sin(iTime * (2.0 + 5.0 * glint) + 40.0 * glint);
        vec3 star = vary < 0.45 ? vec3(0.50, 0.68, 1.0) : vary < 0.75 ? vec3(1.0, 0.96, 0.92) : vec3(1.0, 0.66, 0.34);
        col += star * bright * flux * exp(-dist * dist / (size * size));
        if (k == 0) col += star * 0.016 * flux * exp(-dist * dist / (size * size * 14.0));
    }
    return col;
}

vec3 bend(vec3 q, vec3 v, float rs) {
    float r2 = dot(q, q);
    vec3 h = cross(q, v);
    return q * (-1.5 * rs * dot(h, h) / (r2 * r2 * sqrt(r2)));
}

// Where the ray enters the sphere, or a large number if it never does.
float sphereEntry(vec3 ro, vec3 rd, vec3 c, float radius) {
    vec3 oc = ro - c;
    float b = dot(oc, rd);
    float disc = b * b - dot(oc, oc) + radius * radius;
    return disc < 0.0 ? 1e5 : max(0.0, -b - sqrt(disc));
}

// The share of a straight ray's deflection gathered between its closest approach and s, -1 to 1.
float gathered(float s, float b2) {
    return s * (2.0 * s * s + 3.0 * b2) / (2.0 * pow(s * s + b2, 1.5));
}

// The change of direction a hole gives outside the marched part, from start to end.
vec3 missed(Hole h, vec3 ro, vec3 rd, vec3 start, vec3 end, vec3 v) {
    vec3 q = h.pos - ro;
    vec3 perp = q - rd * dot(q, rd);
    float b2 = max(dot(perp, perp), 1.0);
    float inside = 0.5 * (gathered(dot(end - h.pos, v), b2) - gathered(dot(start - h.pos, rd), b2));
    return perp * ((2.0 * h.rs + 2.9 * h.rs * h.rs * inversesqrt(b2)) / b2) * clamp(1.0 - inside, 0.0, 1.0);
}

// The one hole the merger leaves.
Hole lastHole() {
    return Hole(vec3(0.0), 1.65, normalize(vec3(-0.13, 1.0, 0.24)), 7.6);
}

// The linear light seen at a pixel.
vec3 renderPair(Pair s, vec2 px) {
    float f = s.pxu * ORBIT_CAM;
    vec3 ro = vec3(0.0, 0.0, ORBIT_CAM);
    vec3 rd = normalize(vec3((px.x - s.center.x) / f, (s.center.y - px.y) / f, -1.0));
    float pixel = 1080.0 / (iResolution.x * f);
    bool two = s.b.rs > 0.0;
    vec3 mid = 0.5 * (s.a.pos + s.b.pos);
    float sep = two ? length(s.b.pos - s.a.pos) : 0.0;
    float reachA = s.a.rs * s.a.outer * (1.0 + 0.6 * s.stretch) + 0.5;
    float reachB = two ? s.b.rs * s.b.outer * (1.0 + 0.6 * s.stretch) + 0.5 : 0.0;
    float reachC = s.merge > 0.0 ? 1.15 * sep + 7.0 : 0.0;
    float enter = sphereEntry(ro, rd, s.a.pos, reachA);
    if (two) enter = min(enter, sphereEntry(ro, rd, s.b.pos, reachB));
    if (reachC > 0.0) enter = min(enter, sphereEntry(ro, rd, mid, reachC));

    // The thin-lens direction, and how near the ray passes in bounding radii.
    vec3 thin = rd + missed(s.a, ro, rd, ro, ro, rd);
    if (two) thin += missed(s.b, ro, rd, ro, ro, rd);
    float nearness = length(cross(s.a.pos - ro, rd)) / reachA;
    if (two) nearness = min(nearness, length(cross(s.b.pos - ro, rd)) / reachB);

    vec3 towardA = two ? (s.b.pos - s.a.pos) / max(sep, 1e-3) : vec3(0.0);
    vec3 nc = normalize(vec3(-0.45 * sin(ORBIT_ROLL) - 0.05, 0.9, 0.55));
    // Every marched ray starts at one depth, whichever sphere it is bound for: a start that
    // depended on the sphere would leave a hard edge where the bending before it differs.
    bool marched = enter < 9e4;
    float top = s.a.pos.z + reachA;
    if (two) top = max(top, max(s.b.pos.z + reachB, mid.z + 1.15 * sep + 7.0));
    vec3 p = ro + rd * (marched ? max(ORBIT_CAM - top, 0.0) / -rd.z : 0.0);
    vec3 v = rd;
    vec3 col = vec3(0.0);
    float trans = 1.0;
    bool escaped = true;
    vec3 start = p;
    float turned = 0.0;
    for (int i = 0; i < 110 && marched; i++) {
        vec3 qa = p - s.a.pos, qb = p - s.b.pos;
        float da = length(qa);
        float db = two ? length(qb) : 1e5;
        if (da < 1.04 * s.a.rs || db < 1.04 * s.b.rs) { escaped = false; break; }
        float near = min(da - 0.6 * s.a.rs, two ? db - 0.6 * s.b.rs : 1e5);
        float dt = clamp(0.17 * near, 0.09, 8.0);
        vec3 acc = bend(qa, v, s.a.rs);
        if (two) acc += bend(qb, v, s.b.rs);
        vec3 vm = normalize(v + acc * (0.5 * dt));
        vec3 pm = p + v * (0.5 * dt);
        acc = bend(pm - s.a.pos, vm, s.a.rs);
        if (two) acc += bend(pm - s.b.pos, vm, s.b.rs);
        vec3 p1 = p + vm * dt;
        vec3 v1 = normalize(v + acc * dt);

        float s0 = dot(qa, s.a.normal), s1 = dot(p1 - s.a.pos, s.a.normal);
        if (s0 * s1 < 0.0) {
            vec3 hit = mix(p, p1, s0 / (s0 - s1));
            float fp = length(hit - ro) * pixel / max(abs(dot(vm, s.a.normal)), 0.12) * (1.0 + 6.0 * (1.0 - dot(vm, rd)));
            vec4 d = holeDisk(s.a, hit - s.a.pos, vm, towardA, s.tau, s.stretch, fp);
            col += trans * d.rgb * (1.0 - 0.96 * smoothstep(2.8, 4.2, turned));
            trans *= 1.0 - d.a;
        }
        if (two) {
            s0 = dot(qb, s.b.normal);
            s1 = dot(p1 - s.b.pos, s.b.normal);
            if (s0 * s1 < 0.0) {
                vec3 hit = mix(p, p1, s0 / (s0 - s1));
                float fp = length(hit - ro) * pixel / max(abs(dot(vm, s.b.normal)), 0.12) * (1.0 + 6.0 * (1.0 - dot(vm, rd)));
                vec4 d = holeDisk(s.b, hit - s.b.pos, vm, -towardA, s.tau * 1.15 + 3.0, s.stretch, fp);
                col += trans * d.rgb * (1.0 - 0.96 * smoothstep(2.8, 4.2, turned));
                trans *= 1.0 - d.a;
            }
        }
        if (reachC > 0.0) {
            s0 = dot(p - mid, nc);
            s1 = dot(p1 - mid, nc);
            if (s0 * s1 < 0.0) {
                vec3 hit = mix(p, p1, s0 / (s0 - s1));
                float fp = length(hit - ro) * pixel / max(abs(dot(vm, nc)), 0.12);
                vec4 d = commonDisk(s, hit - mid, nc, vm, fp);
                col += trans * d.rgb;
                trans *= 1.0 - d.a;
            }
        }
        turned += length(acc) * dt;
        p = p1;
        v = v1;
        if (trans < 0.03) { escaped = false; break; }
        bool away = dot(p - s.a.pos, v) > 0.0 && length(p - s.a.pos) > reachA;
        if (two) away = away && dot(p - s.b.pos, v) > 0.0 && length(p - s.b.pos) > reachB;
        if (reachC > 0.0) away = away && dot(p - mid, v) > 0.0 && length(p - mid) > reachC;
        if (away) break;
    }
    // A ray still circling after the last step is caught.
    if (marched && escaped && min(length(p - s.a.pos), two ? length(p - s.b.pos) : 1e5) < 2.0) escaped = false;
    vec3 dir = thin;
    if (marched) {
        dir = v + missed(s.a, ro, rd, start, p, v);
        if (two) dir += missed(s.b, ro, rd, start, p, v);
        dir = mix(normalize(dir), normalize(thin), smoothstep(0.65, 1.0, nearness));
    }
    dir = normalize(dir);
    dir.xz = mat2(cos(s.yaw), sin(s.yaw), -sin(s.yaw), cos(s.yaw)) * dir.xz;
    float foot = clamp(length(fwidth(dir)) * 0.7, pixel, pixel * 14.0);
    vec3 sky = pairSky(dir, pixel, foot);
    if (escaped) col += trans * sky;
    return col;
}

// The soft bloom a camera would give a disk, outside the black disc.
vec3 holeGlow(vec2 px, vec3 screen, float rs, float amount) {
    float shadow = 2.6 * rs * screen.z;
    vec2 d = px - screen.xy;
    float c = cos(ORBIT_ROLL), s = sin(ORBIT_ROLL);
    d = vec2(c * d.x - s * d.y, s * d.x + c * d.y) / shadow;
    float disk = exp(-length(d * vec2(0.55, 1.9)) * 1.3);
    float round = exp(-length(d) * 1.1);
    return vec3(1.0, 0.46, 0.12) * (0.11 * disk + 0.035 * round) * smoothstep(0.85, 1.7, length(d)) * amount;
}

// Filmic curve that keeps blacks black, then sRGB, a vignette, grain, and dither.
vec3 pairGrade(vec3 c, vec2 fragCoord, float exposure) {
    c *= exposure;
    c = clamp(c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14), 0.0, 1.0);
    c = pow(c, vec3(1.0 / 2.2));
    vec2 q = fragCoord / iResolution.xy - 0.5;
    c *= 1.0 - 0.28 * dot(q, q) * 1.6;
    float grain = pairHash(floor(fragCoord * (1080.0 / iResolution.x) * 0.6) + fract(iTime * 7.31) * 400.0) - 0.5;
    c += grain * (0.012 + 0.022 * c * (1.0 - c));
    return c + ditherTPDF(fragCoord, iFrame);
}
