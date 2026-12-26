// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V03, "One drop": a 4.6 mm drop into water, drawn 100 times slower than life, as a 20 s loop.
// One world unit is 1 cm and one film second is 10 ms, so the drop's 2.4 cm per film second is
// 2.4 m/s and gravity is 0.098 cm per film second squared. The shapes (crater, crown, jet, the
// thrown droplets, the ripple packets) are a hand-made model timed on those scales, not a
// simulation. Every motion is a function of the loop's phase, so the last frame runs into the first.
//
// The smooth minimum is the polynomial one published by Inigo Quilez (iquilezles.org).

const float LOOP = 20.0;
const float HIT = 1.6;      // film seconds at which the drop lands
const float FALL = 3.0;     // the drop is in the air this long before it lands
const float SPEED = 2.4;
const float G = 0.098;
const float PI = 3.14159265;

float T;       // loop time
float A;       // time since the drop landed
float CALM;    // 1 while the water moves, 0 before the loop closes

float smin(float a, float b, float k) { float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0); return mix(b, a, h) - k * h * (1.0 - h); }
float bump(float x) { return exp(-x * x); }
float capsule(vec3 p, vec3 a, vec3 b, float ra, float rb) {
    vec3 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
    return length(pa - ba * h) - mix(ra, rb, h);
}

// A ring of capillary waves born at time `born`: the packet travels at `speed`, its crests slip through it.
float packet(float r, float born, float speed, float k, float amp) {
    float a = A - born;
    if (a <= 0.0) return 0.0;
    float front = 0.35 + speed * a;
    float width = 0.28 + 0.07 * a;
    float x = (r - front) / width;
    return amp * smoothstep(0.0, 0.8, a) * bump(x) * cos(k * (r - 1.35 * front)) / (1.0 + 0.55 * front);
}

float height(float r) {
    float h = 0.0;
    if (A > 0.0 && A < 5.0) {
        float depth = 0.85 * sin(PI * clamp(A / 4.4, 0.0, 1.0));
        float rc = 0.25 + 0.62 * sqrt(A);
        float x = r / rc;
        h -= depth * exp(-x * x * x * x);
    }
    h += packet(r, 0.6, 0.31, 10.0, 0.34);
    h += packet(r, 1.8, 0.23, 12.5, 0.16);
    h += packet(r, 7.6, 0.33, 9.5, 0.24);
    h += packet(r, 9.0, 0.25, 12.0, 0.12);
    h += packet(r, 13.8, 0.3, 11.0, 0.16);
    // The mound the jet stands on.
    h += 0.22 * bump((A - 5.2) / 1.8) * bump(r / 0.55);
    return h * CALM;
}

// Droplets thrown by the crown, the jet's own drop, and the drop that started it.
float drops(vec3 p, float th, float r) {
    float d = 1e3;
    if (A > 0.9 && A < 13.0) {
        const float N = 17.0;
        float cell = floor(th / (2.0 * PI) * N + 0.5);
        for (float j = -1.0; j <= 1.0; j += 1.0) {
            float i = mod(cell + j, N);
            float s1 = fract(i * 0.6180339), s2 = fract(i * 0.4142135 + 0.3), s3 = fract(i * 0.7320508 + 0.7);
            float a = A - 0.9 - 0.5 * s3;
            if (a <= 0.0) continue;
            float ang = (i + 0.35 * (s2 - 0.5)) * 2.0 * PI / N;
            float rr = 0.82 + (0.13 + 0.2 * s1) * a;
            float y = 0.62 + (0.24 + 0.34 * s2) * a - 0.5 * G * a * a;
            if (y < -0.25) continue;
            vec3 c = vec3(rr * cos(ang), y, rr * sin(ang));
            d = min(d, length(p - c) - (0.038 + 0.05 * s3));
        }
    }
    // The jet's drop leaves at 5.6 and is back in the water at 13.8.
    if (A > 5.4 && A < 13.8) {
        float a = A - 5.6;
        float y = 1.65 + 0.2 * a - 0.5 * G * a * a;
        float wob = 0.12 * sin(5.0 * a) * exp(-0.35 * max(a, 0.0));
        vec3 q = p - vec3(0.0, y, 0.0);
        q.y /= 1.0 + wob;
        d = min(d, (length(q) - 0.17) * (1.0 - abs(wob)));
    }
    float tau = mod(T - HIT + FALL, LOOP);
    if (tau < FALL + 0.25) {
        float y = SPEED * (FALL - tau) + 0.23;
        float wob = 0.09 * sin(2.0 * PI * tau * 1.1);
        vec3 q = p - vec3(0.0, y, 0.0);
        q.y /= 1.0 + wob;
        d = min(d, (length(q) - 0.23) * (1.0 - abs(wob)));
    }
    return d;
}

float crown(vec3 p, float th, float r) {
    if (A <= 0.0 || A > 4.6) return 1e3;
    float rise = sin(PI * clamp(A / 4.6, 0.0, 1.0));
    float base = 0.3 + 0.55 * sqrt(A);
    float teeth = pow(0.5 + 0.5 * cos(17.0 * th), 3.0) + 0.25 * sin(5.0 * th + 1.0);
    float top = 1.05 * pow(rise, 0.8) * (1.0 + 0.3 * teeth * smoothstep(0.2, 1.4, A));
    float y = p.y - height(r) * 0.3;
    float u = clamp(y / max(top, 0.02), 0.0, 1.0);
    float wall = base + 0.34 * top * u * u;
    float thick = mix(0.085, 0.022, u) * smoothstep(0.0, 0.2, rise);
    vec2 q = vec2(r - wall, y - clamp(y, -0.15, top));
    float sheet = length(q) - thick;
    float rim = length(vec2(r - base - 0.34 * top, p.y - top)) - 0.05 * rise * (1.0 + 0.6 * teeth);
    return min(sheet, rim) * 0.72;
}

float jet(vec3 p, float r) {
    if (A <= 3.2 || A > 10.5) return 1e3;
    float up = smoothstep(3.2, 5.6, A), down = smoothstep(5.8, 9.6, A);
    float top = 1.5 * up * (1.0 - down);
    float neck = 1.0 - 0.6 * smoothstep(4.6, 5.6, A) * (1.0 - smoothstep(5.6, 6.2, A));
    float d = capsule(p, vec3(0.0, -0.5, 0.0), vec3(0.0, top, 0.0), 0.34 * (1.0 - 0.3 * down), 0.11 * neck);
    d = smin(d, length(p - vec3(0.0, top, 0.0)) - 0.13 * (1.0 - smoothstep(5.5, 6.0, A)) * up, 0.12);
    return d + down * down * 0.4;
}

// Distance to the water's surface, and in y the distance to what has left the flat of it.
vec2 map(vec3 p) {
    float r = length(p.xz);
    float th = atan(p.z, p.x + 1e-5);
    float water = (p.y - height(r)) * 0.55;
    float splash = 1e3;
    float bound = max(r - 2.9, p.y - 2.3);
    if (bound < 0.2) splash = min(crown(p, th, r), jet(p, r));
    else splash = bound + 0.1;
    float d = smin(water, splash, 0.16);
    float far = max(r - 4.6, p.y - 3.4);
    float thrown = far < 0.3 || (r < 0.6 && p.y < 9.0) ? drops(p, th, r) : max(far, 0.2);
    d = smin(d, thrown, 0.09);
    return vec2(d, min(splash, thrown));
}

vec3 normalAt(vec3 p) {
    const vec2 e = vec2(1.0, -1.0) * 0.006;
    return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x);
}

float box(vec2 q, vec2 half_, float soft) { vec2 d = abs(q) - half_; return 1.0 - smoothstep(0.0, soft, max(d.x, d.y)); }

// A dark studio with a warm sunset sweep behind, two soft boxes, and a teal strip.
vec3 env(vec3 d) {
    float az = atan(d.x, -d.z), el = asin(clamp(d.y, -1.0, 1.0));
    vec3 c = mix(vec3(0.012, 0.016, 0.045), vec3(0.002, 0.003, 0.012), smoothstep(0.05, 0.9, el));
    float back = exp(-az * az * 0.55);
    c += back * vec3(1.0, 0.24, 0.22) * 0.55 * exp(-pow((el - 0.02) / 0.13, 2.0));
    c += back * vec3(0.35, 0.07, 0.55) * 0.55 * exp(-pow((el - 0.2) / 0.22, 2.0));
    c += vec3(1.0, 0.72, 0.45) * 0.8 * exp(-pow((el - 0.03) / 0.035, 2.0)) * exp(-az * az * 3.0);
    c += vec3(0.95, 0.97, 1.0) * 3.2 * box(vec2(az + 1.15, el - 0.55), vec2(0.22, 0.3), 0.06);
    c += vec3(0.1, 0.85, 0.95) * 1.9 * box(vec2(az - 1.35, el - 0.35), vec2(0.07, 0.4), 0.05);
    c += vec3(0.7, 0.75, 1.0) * 1.3 * box(vec2(az - 0.35, el - 1.05), vec2(0.5, 0.1), 0.08);
    c += vec3(1.0, 0.55, 0.3) * 1.2 * box(vec2(abs(az) - 2.5, el - 0.4), vec2(0.25, 0.2), 0.1);
    c += vec3(0.25, 0.16, 0.6) * 0.35 * box(vec2(az + 0.35, el - 0.52), vec2(0.03, 0.2), 0.12);
    c += vec3(0.1, 0.5, 0.7) * 0.22 * box(vec2(az - 0.42, el - 0.45), vec2(0.015, 0.22), 0.1);
    return c;
}

vec3 camPos, camF, camR, camU;
const float FOCAL = 2.6;     // of half the frame's height

vec3 shadeRay(vec3 ro, vec3 rd) {
    float t = 0.0;
    vec2 m;
    bool hit = false;
    // Skip the empty air above the splash.
    float skip = (9.0 - ro.y) / min(rd.y, -1e-3);
    t = max(skip, 0.0);
    for (int i = 0; i < 150; i++) {
        vec3 p = ro + rd * t;
        m = map(p);
        if (m.x < 0.0012 * t * 0.25) { hit = true; break; }
        t += min(m.x, 0.9) * 0.92;
        if (t > 70.0) break;
    }
    vec3 haze = env(normalize(vec3(rd.x, 0.13, rd.z))) * 0.8;
    if (!hit) return rd.y > 0.0 ? env(rd) : haze;
    vec3 p = ro + rd * t;
    vec3 n = normalAt(p);
    // Fine far waves alias; flatten them with distance.
    n = normalize(mix(n, vec3(0.0, 1.0, 0.0), smoothstep(22.0, 55.0, t)));
    float ndv = clamp(dot(n, -rd), 0.0, 1.0);
    float fres = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
    vec3 refl = reflect(rd, n);
    if (refl.y < 0.0 && p.y < 0.2) refl.y *= -0.6;
    float away = smoothstep(0.02, 0.14, m.y < 0.03 ? max(p.y, 0.15) : p.y - height(length(p.xz)));
    float loose = max(away, smoothstep(0.05, 0.0, m.y));
    vec3 through = refract(rd, n, 0.752);
    // A drop or a sheet lets the studio show through it, bent; the pool is deep and dark.
    vec3 deep = vec3(0.003, 0.011, 0.024) + vec3(0.02, 0.08, 0.11) * pow(1.0 - n.y, 0.7);
    vec3 glass = env(normalize(through + vec3(0.0, 0.45, -0.25) - n * 0.5)) * vec3(0.8, 0.93, 1.0) * 0.9 + vec3(0.01, 0.045, 0.07);
    vec3 body = mix(deep, glass, loose);
    float boost = mix(1.0, 2.4, loose);
    vec3 col = mix(body, env(refl) * boost, clamp(fres + 0.05 + 0.1 * loose, 0.0, 1.0));
    col += loose * pow(1.0 - ndv, 3.0) * vec3(0.3, 0.45, 0.7) * 0.6;
    vec3 key = normalize(vec3(-0.6, 0.7, -0.1));
    col += vec3(1.0, 0.95, 0.9) * pow(max(dot(reflect(rd, n), key), 0.0), 180.0) * 3.0;
    return mix(col, haze, smoothstep(14.0, 60.0, t));
}

// Screen position, in the 1080x1920 frame with y down, of a world point.
vec2 project(vec3 w) {
    vec3 v = w - camPos;
    vec2 s = vec2(dot(v, camR), dot(v, camU)) * FOCAL / dot(v, camF);
    return vec2(540.0 + s.x * 960.0, 960.0 - s.y * 960.0);
}

float sdBox(vec2 p, vec2 c, vec2 half_) { vec2 d = abs(p - c) - half_; return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0); }

// The pixel "o" of Moody's mark: eight cells wide, its corners out.
float eye(vec2 p, float u) {
    float d = min(sdBox(p, vec2(0.0, -3.0 * u), vec2(2.0 * u, u)), sdBox(p, vec2(0.0, 3.0 * u), vec2(2.0 * u, u)));
    return min(d, min(sdBox(p, vec2(-3.0 * u, 0.0), vec2(u, 2.0 * u)), sdBox(p, vec2(3.0 * u, 0.0), vec2(u, 2.0 * u))));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    T = mod(iTime, LOOP);
    A = T - HIT;
    CALM = 1.0 - smoothstep(16.0, 18.3, T);
    float sway = 2.0 * PI * T / LOOP;
    float yaw = 0.16 * sin(sway);
    float elev = 0.385 + 0.02 * cos(sway);
    float dist = 12.8 - 0.6 * sin(sway * 1.0 + 0.6);
    vec3 target = vec3(0.0, 0.75, 0.0);
    camPos = target + dist * vec3(sin(yaw) * cos(elev), sin(elev), cos(yaw) * cos(elev));
    camF = normalize(target - camPos);
    camR = normalize(cross(camF, vec3(0.0, 1.0, 0.0)));
    camU = cross(camR, camF);

    float k = 1920.0 / iResolution.y;
    vec2 px = vec2(fragCoord.x * k, 1920.0 - fragCoord.y * k);
    vec3 col = vec3(0.0);
    vec2 off[2] = vec2[2](vec2(-0.25, -0.25), vec2(0.25, 0.25));
    for (int i = 0; i < 2; i++) {
        vec2 s = (2.0 * (fragCoord + off[i]) - iResolution.xy) / iResolution.y;
        vec3 rd = normalize(camF * FOCAL + camR * s.x + camU * s.y);
        col += shadeRay(camPos, rd);
    }
    col *= 0.5;

    // The last ripple lifts off the water, parts in two, and becomes the mark.
    float show = smoothstep(11.6, 12.6, T) * (1.0 - smoothstep(18.4, 19.2, T));
    if (show > 0.0) {
        float m = smoothstep(13.0, 14.8, T);
        float R = 0.35 + 0.31 * min(A - 0.6, 11.0) * 0.8;
        vec2 c0 = project(vec3(0.0));
        float ax = 0.5 * (project(camR * R).x - project(-camR * R).x);
        vec3 fwd = normalize(vec3(camF.x, 0.0, camF.z));
        float by = 0.5 * (project(-fwd * R).y - project(fwd * R).y);
        float d = 1e4;
        for (int i = 0; i < 2; i++) {
            float side = i == 0 ? -1.0 : 1.0;
            vec2 e = px - c0;
            vec2 g = e / vec2(ax, abs(by));
            float line = abs((length(g) - 1.0) * length(g) / max(length(g / vec2(ax, abs(by))), 1e-4)) - 3.0;
            float mark = eye(px - vec2(515.0 + side * 150.0, 640.0), 30.0);
            d = min(d, mix(line, mark, m));
        }
        col *= 1.0 - 0.55 * show * m;
        vec3 ink = mix(vec3(1.0, 0.62, 0.42) * 1.2, vec3(1.6), m);
        float solid = smoothstep(1.5, -1.5, d);
        col = mix(col, ink, solid * show);
        col += ink * exp(-max(d, 0.0) / mix(14.0, 34.0, m)) * 0.22 * show * (1.0 - solid);
    }

    vec2 v = fragCoord / iResolution.xy - 0.5;
    col *= 1.0 - 0.35 * dot(v, v);
    col = col * 1.15;
    col = (col * (2.51 * col + 0.03)) / (col * (2.43 * col + 0.59) + 0.14);
    col = pow(clamp(col, 0.0, 1.0), vec3(1.0 / 2.2));
    col += (fract(52.9829189 * fract(dot(fragCoord, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0;
    fragColor = vec4(col, 1.0);
}
