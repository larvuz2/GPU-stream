// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Neon grid run: a low flight up an avenue of lit towers that surges forward twice.
// Towers are one box (plus a crown) per grid cell, walked cell by cell, so hits are exact and cheap.
// A half-frame shutter smears what rushes past.
const float FPS = 30.0;
const float SHUTTER = 0.5 / FPS;
const int SAMPLES = 14;
const float CELL = 5.0;
const float CRUISE = 13.0;
const float SURGE_A = 0.85;   // first surge, seconds
const float SURGE_B = 2.45;   // second surge
const vec3 CYAN = vec3(0.02, 0.75, 1.0);
const vec3 PINK = vec3(1.0, 0.04, 0.42);
const vec3 VIOLET = vec3(0.32, 0.08, 1.0);
const vec3 AMBER = vec3(1.0, 0.38, 0.04);
const vec3 HAZE = vec3(0.075, 0.012, 0.11);

// Speed kick: 0 before x = 0, sharp rise, slower fall.
float kick(float x) {
    return x <= 0.0 ? 0.0 : (1.0 - exp(-x / 0.05)) * exp(-x / 0.38);
}

// Integral of kick.
float kickDistance(float x) {
    if (x <= 0.0) return 0.0;
    float k = 1.0 / (1.0 / 0.05 + 1.0 / 0.38);
    return 0.38 * (1.0 - exp(-x / 0.38)) - k * (1.0 - exp(-x / k));
}

// Cruise speed steps up after each surge and stays.
float stepDistance(float x) {
    return x <= 0.0 ? 0.0 : x - 0.2 * (1.0 - exp(-x / 0.2));
}

float travelled(float t) {
    return CRUISE * t + 80.0 * (kickDistance(t - SURGE_A) + 1.15 * kickDistance(t - SURGE_B))
         + 6.0 * (stepDistance(t - SURGE_A) + stepDistance(t - SURGE_B));
}

vec3 neon(float h) {
    if (h < 0.40) return CYAN;
    if (h < 0.76) return PINK;
    if (h < 0.93) return VIOLET;
    return AMBER;
}

// Coverage of a line of half-width w at distance d, for a pixel footprint fp; thin lines fade, not flicker.
float line(float d, float w, float fp) {
    float e = max(w, fp);
    return (1.0 - smoothstep(e - fp, e + fp, abs(d))) * (w / e);
}

struct Hit { float t; vec3 n; vec2 cell; vec3 center; vec3 halfSize; };

void testBox(vec3 ro, vec3 ird, vec3 c, vec3 b, vec2 cell, inout Hit h) {
    vec3 a = (c - b - ro) * ird, z = (c + b - ro) * ird;
    vec3 lo = min(a, z), hi = max(a, z);
    float near = max(max(lo.x, lo.y), lo.z), far = min(min(hi.x, hi.y), hi.z);
    if (near > far || near < 0.0 || near >= h.t) return;
    vec3 n = near == lo.x ? vec3(1.0, 0.0, 0.0) : (near == lo.y ? vec3(0.0, 1.0, 0.0) : vec3(0.0, 0.0, 1.0));
    h = Hit(near, -n * sign(ird), cell, c, b);
}

Hit traceCity(vec3 ro, vec3 rd, int steps) {
    Hit h = Hit(1e5, vec3(0.0), vec2(0.0), vec3(0.0), vec3(0.0));
    vec3 ird = 1.0 / (rd + vec3(equal(rd, vec3(0.0))) * 1e-6);
    vec2 cell = floor(ro.xz / CELL + 0.5);
    vec2 stp = sign(ird.xz);
    vec2 delta = abs(CELL * ird.xz);
    vec2 side = ((cell + 0.5 * stp) * CELL - ro.xz) * ird.xz;
    for (int i = 0; i < steps; i++) {
        if (abs(cell.x) > 0.5) {
            vec4 r = vec4(hash32(cell), hash12(cell + 71.0));
            bool front = abs(cell.x) < 1.5;
            float height = front ? 4.0 + 13.0 * r.x * r.x + 3.0 * r.w : 6.0 + 26.0 * r.x * r.x;
            vec2 w = vec2(1.35, 1.45) + 0.7 * r.yz;
            vec3 c = vec3(cell.x * CELL, 0.5 * height, cell.y * CELL);
            testBox(ro, ird, c, vec3(w.x, 0.5 * height, w.y), cell, h);
            if (r.w > 0.45) {
                float crown = 1.0 + 4.0 * r.z;
                testBox(ro, ird, vec3(c.x, height + 0.5 * crown, c.z), vec3(w.x * 0.6, 0.5 * crown, w.y * 0.6), cell, h);
            }
        }
        float leave = min(side.x, side.y);
        if (h.t <= leave) break;
        if (side.x < side.y) { side.x += delta.x; cell.x += stp.x; }
        else { side.y += delta.y; cell.y += stp.y; }
        if (abs(cell.x) > 9.0 || leave > 170.0) break;
    }
    return h;
}

vec3 sky(vec3 rd) {
    float y = max(rd.y, 0.0);
    vec3 c = mix(HAZE, vec3(0.004, 0.004, 0.022), smoothstep(0.0, 0.55, y));
    float ahead = max(rd.z, 0.0);
    c += PINK * 0.55 * exp(-y * 11.0) * pow(ahead, 14.0);
    c += CYAN * 0.30 * exp(-y * 30.0) * pow(ahead, 60.0);
    vec2 s = rd.xy / max(abs(rd.z), 0.2) * 90.0;
    float star = step(0.985, hash12(floor(s)));
    c += star * (1.0 - smoothstep(0.1, 0.3, length(fract(s) - 0.5))) * smoothstep(0.15, 0.5, y) * 0.5;
    return c;
}

vec3 facade(vec3 p, Hit h, float fp) {
    vec3 q = p - h.center;
    float r = hash12(h.cell + 13.0);
    vec3 tint = neon(hash12(h.cell + 29.0));
    vec3 other = neon(hash12(h.cell + 47.0));
    vec3 base = vec3(0.006, 0.007, 0.018);
    if (h.n.y > 0.5) return base + tint * line(min(h.halfSize.x - abs(q.x), h.halfSize.z - abs(q.z)), 0.08, fp) * 3.0;
    bool sideWall = abs(h.n.x) > 0.5;
    float u = sideWall ? q.z : q.x;
    float half_ = sideWall ? h.halfSize.z : h.halfSize.x;
    float edge = half_ - abs(u);
    float top = h.halfSize.y - q.y;
    vec2 grid = vec2(u / 0.42, p.y / 0.55);
    float win = facadeWindowMask(grid, vec2(0.6, 0.42), vec2(fp / 0.42, fp / 0.55));
    vec2 room = floor(grid + 0.5);
    float on = step(0.68, hash13(vec3(room.x, room.y, r * 91.0 + (sideWall ? 7.0 : 0.0))));
    on = mix(on, 0.3, smoothstep(0.25, 0.9, fp / 0.42));
    vec3 c = base + win * on * mix(vec3(0.16, 0.28, 0.6), tint, 0.45) * 0.75;
    // corner tubes and roof band, with their spill on the wall
    c += tint * (line(edge - 0.09, 0.055, fp) * 4.5 + exp(-edge * 4.0) * 0.16);
    c += tint * (line(top - 0.16, 0.07, fp) * 4.0 + exp(-top * 2.5) * 0.14);
    if (r > 0.5) {
        float floorGap = 1.6 + 2.0 * hash12(h.cell + 5.0);
        float d = (fract(p.y / floorGap) - 0.5) * floorGap;
        c += other * line(d, 0.04, fp) * 2.2;
    }
    // hanging sign with stacked glyph blocks
    if (sideWall && hash12(h.cell + 83.0) > 0.45) {
        vec2 s = vec2(u - (r - 0.5) * half_, p.y - 2.2 - 3.0 * r);
        vec2 b = vec2(0.42, 1.35);
        float d = sdBox(s, b);
        c += other * (line(d, 0.04, fp) * 4.0 + exp(-max(d, 0.0) * 3.0) * 0.2);
        if (d < 0.0) {
            vec2 g = vec2(s.x / 0.17, s.y / 0.17);
            float bit = step(0.45, hash12(floor(g) + h.cell * 17.0)) * step(abs(fract(s.y / 0.55) - 0.5), 0.33) * step(abs(s.x), 0.27);
            c = other * (0.12 + 2.4 * mix(bit, 0.4, smoothstep(0.04, 0.15, fp)));
        }
    }
    // street-level glow
    c += tint * exp(-p.y * 1.8) * 0.22;
    return c;
}

vec3 ground(vec3 p, float fpx, float fpz) {
    vec3 c = vec3(0.004, 0.004, 0.012);
    float gx = (fract(p.x / 1.25 + 0.5) - 0.5) * 1.25;
    float gz = (fract(p.z / 2.5 + 0.5) - 0.5) * 2.5;
    float road = 1.0 - smoothstep(2.7, 2.9, abs(p.x));
    c += VIOLET * (line(gx, 0.018, fpx) * 1.2 + line(gz, 0.025, fpz) * 1.6) * (0.5 + 0.5 * road);
    c += CYAN * (line(abs(p.x) - 2.85, 0.07, fpx) * 4.5 + exp(-abs(abs(p.x) - 2.85) * 3.5) * 0.22);
    float dash = 1.0 - smoothstep(1.3 - fpz, 1.3 + fpz, abs(mod(p.z, 5.0) - 2.5));
    c += PINK * (line(p.x, 0.07, fpx) * 4.0 + exp(-abs(p.x) * 5.0) * 0.12) * dash;
    return c;
}

vec3 scene(vec2 uv, float t) {
    float surge = kick(t - SURGE_A) + 1.15 * kick(t - SURGE_B);
    vec3 ro = vec3(0.55 * sin(t * 1.7 + 0.4), 1.55 - 0.45 * surge, travelled(t));
    float focal = 1.05 - 0.36 * surge;
    float roll = -0.045 * cos(t * 1.7 + 0.4) + 0.025 * surge * sin(t * 38.0);
    vec2 s = mat2(cos(roll), sin(roll), -sin(roll), cos(roll)) * uv;
    vec3 rd = normalize(vec3(s.x, s.y + 0.16, focal));
    float pixel = 2.0 / (iResolution.y * focal);

    Hit h = traceCity(ro, rd, 48);
    float tg = rd.y < -1e-4 ? -ro.y / rd.y : 1e5;
    vec3 color;
    float dist;
    if (tg < h.t && tg < 170.0) {
        dist = tg;
        vec3 p = ro + rd * tg;
        float fp = tg * pixel;
        float smear = (travelled(t + 0.5 * SHUTTER / float(SAMPLES)) - travelled(t - 0.5 * SHUTTER / float(SAMPLES)));
        color = ground(p, fp * 0.7, fp / max(-rd.y, 0.04) * 0.7 + smear);
        vec3 rr = vec3(rd.x, -rd.y, rd.z);
        Hit m = traceCity(vec3(p.x, 0.001, p.z), rr, 14);
        vec3 mirrored = m.t < 1e4 ? facade(p + rr * m.t, m, (tg + m.t) * pixel * 2.0) : sky(rr);
        float puddle = 0.6 + 0.4 * gradientNoise(vec3(p.x * 0.7, p.z * 0.25, 0.0));
        color += mirrored * (0.12 + 0.55 * pow(1.0 - clamp(-rd.y, 0.0, 1.0), 4.0)) * puddle;
    } else if (h.t < 1e4) {
        dist = h.t;
        vec3 p = ro + rd * h.t;
        color = facade(p, h, h.t * pixel / max(sqrt(abs(dot(h.n, rd))), 0.3));
    } else {
        return sky(rd);
    }
    float fog = 1.0 - exp(-dist * 0.016);
    vec3 far_ = sky(normalize(vec3(rd.x, 0.02, rd.z)));
    return mix(color, far_, fog);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float jitter = interleavedGradientNoise(fragCoord, iFrame);
    vec3 light = vec3(0.0);
    for (int i = 0; i < SAMPLES; i++) {
        float f = (float(i) + jitter) / float(SAMPLES);
        vec2 aa = fract(vec2(0.5, 0.5) + float(i) * vec2(0.7548777, 0.5698403)) - 0.5;
        vec2 uv = (2.0 * (fragCoord + aa) - iResolution.xy) / iResolution.y;
        light += scene(uv, iTime + SHUTTER * (f - 0.5));
    }
    light /= float(SAMPLES);
    vec2 uv = (2.0 * fragCoord - iResolution.xy) / iResolution.y;
    float surge = kick(iTime - SURGE_A) + kick(iTime - SURGE_B);
    // speed streaks out of the vanishing point while surging
    vec2 v = uv - vec2(0.0, -0.16);
    float a = atan(v.y, v.x + 1e-5) * 28.0;
    float streak = step(0.8, hash12(vec2(floor(a), floor(iTime * 30.0)))) * (1.0 - smoothstep(0.05, 0.4, abs(fract(a) - 0.5)));
    light += mix(CYAN, vec3(1.0), 0.4) * streak * smoothstep(0.3, 1.1, length(v)) * surge * smoothstep(0.55, 0.95, fract(length(v) * 1.3 - iTime * 5.0 + hash12(vec2(floor(a), 3.0)))) * 0.45;
    light *= (1.0 + 0.45 * surge) * (1.0 - 0.18 * dot(uv * 0.7, uv * 0.7));
    fragColor = vec4(linearToSrgb(tonemapAgXPunchy(light * 1.15)) + ditherTPDF(fragCoord, iFrame), 1.0);
}
