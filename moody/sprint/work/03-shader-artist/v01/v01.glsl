// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V01, "What falls into a black hole": a clock in free fall from rest far away, seen by a distant
// observer along its own line of fall. Units are the horizon radius rs = 1 and rs / c = 1.
//
// With u = sqrt(r / rs), light sent straight out arrives stretched by 1 + z = u / (u - 1), the
// clock's own time is tau = (2/3)(u0^3 - u^3), and the time we have watched is t0 - tObs(u) with
// tObs(u) = (2/3)u^3 + u^2 + 2u + 2 ln(u - 1). One film second is K = 1 / UNIT of these, so the
// film is real time where rs / c = UNIT seconds (about 61,000 solar masses).
//
// The photon bending (a = -1.5 h^2 p / r^5) is the standard Schwarzschild null-geodesic form, as
// used by many public black hole shaders. The clock's size and brightness are not to scale.

const float UNIT = 0.6;        // seconds of film per rs / c
const float U0 = 2.4494897;    // sqrt(6): the fall starts at r = 6 rs
const float PERIOD = 0.41412;  // the clock's tick, in rs / c of its own time: 22.05 fit before the horizon
const int TICKS = 22;
const vec2 CENTER = vec2(540.0, 740.0);
const float PXU = 82.0;        // pixels of the 1080x1920 frame per rs at the hole
const float CAM = 34.0;
const float TILT = 0.16;

float tObs(float u) { return 2.0 / 3.0 * u * u * u + u * u + 2.0 * u + 2.0 * log(u - 1.0); }

// ln(u - 1) at film time t. Newton from above on a convex, rising function.
float fallW(float t) {
    float T = tObs(U0) - t / UNIT;
    float w = min((T - 3.6667) * 0.5, log(U0 - 1.0));
    for (int i = 0; i < 9; i++) {
        float u = 1.0 + exp(w);
        w -= (2.0 / 3.0 * u * u * u + u * u + 2.0 * u + 2.0 * w - T) / (2.0 * u * u * u);
    }
    return w;
}

// The film time at which tick n reaches us.
float arrival(int n) {
    float u = pow(U0 * U0 * U0 - 1.5 * PERIOD * float(n), 1.0 / 3.0);
    return (tObs(U0) - tObs(u)) * UNIT;
}

float noise2(vec2 p, float wrap) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    vec2 a = vec2(i.x, mod(i.y, wrap)), b = vec2(i.x, mod(i.y + 1.0, wrap));
    return mix(mix(hash12(a), hash12(a + vec2(1.0, 0.0)), f.x), mix(hash12(b), hash12(b + vec2(1.0, 0.0)), f.x), f.y);
}

vec3 stars(vec3 d) {
    vec3 c = vec3(0.0);
    vec2 s = vec2(atan(d.x, -d.z), asin(clamp(d.y, -1.0, 1.0)));
    for (int k = 0; k < 3; k++) {
        float scale = 45.0 + 50.0 * float(k);
        vec2 g = s * scale, id = floor(g);
        float h = hash12(id + float(k) * 17.0);
        if (h > 0.90) {
            vec2 off = vec2(hash12(id + 3.1), hash12(id + 7.7)) * 0.6 + 0.2;
            float dist = length(fract(g) - off);
            vec3 tint = mix(vec3(0.6, 0.75, 1.0), vec3(1.0, 0.82, 0.6), hash12(id + 1.3));
            c += tint * exp(-dist * dist * 90.0) * (h - 0.90) * 14.0;
        }
    }
    float band = exp(-pow((s.y - 0.35 * s.x - 0.1) * 3.2, 2.0));
    c += band * vec3(0.018, 0.022, 0.042) * (0.4 + noise2(s * 9.0, 512.0) + 0.6 * noise2(s * 31.0, 512.0));
    return c;
}

vec4 disk(vec3 p, vec3 dir, float t) {
    float r = length(p.xz);
    if (r < 2.8 || r > 10.0) return vec4(0.0);
    float turn = atan(p.z, p.x) / 6.28318530718 + 0.1876 * t * pow(r, -1.5);
    float n = 0.55 * noise2(vec2(r * 2.3, turn * 24.0), 24.0) + 0.3 * noise2(vec2(r * 6.0, turn * 64.0), 64.0) + 0.15 * noise2(vec2(r * 15.0, turn * 128.0), 128.0);
    float a = smoothstep(2.8, 3.3, r) * (1.0 - smoothstep(6.0, 10.0, r));
    float v = sqrt(0.5 / max(r - 1.0, 0.5));
    vec3 orbit = normalize(vec3(-p.z, 0.0, p.x));
    float g = sqrt(1.0 - v * v) / (1.0 + v * dot(orbit, dir)) * sqrt(1.0 - 1.0 / r);
    vec3 col = mix(vec3(1.0, 0.30, 0.07), vec3(1.0, 0.78, 0.52), clamp((5.5 - r) / 2.6, 0.0, 1.0));
    col *= pow(3.2 / r, 1.6) * pow(g, 2.5) * (0.15 + 2.4 * n * n) * 1.5;
    return vec4(col * a, a * clamp(0.25 + n, 0.0, 0.92));
}

// The camera's slow push, which keeps the frozen end of the fall moving.
float zoom(float t) { return 1.0 + 0.16 * smoothstep(8.0, 24.5, t); }

vec3 space(vec2 px, float t) {
    vec2 q = (px - CENTER) / (PXU * zoom(t));
    q.y = -q.y;
    float s = sin(TILT), c = cos(TILT);
    vec3 ro = vec3(0.0, s, c) * CAM;
    vec3 fw = -ro / CAM, rt = vec3(1.0, 0.0, 0.0), up = cross(rt, fw);
    float roll = -0.16;
    q = mat2(cos(roll), sin(roll), -sin(roll), cos(roll)) * q;
    vec3 d = normalize(fw * CAM + rt * q.x + up * q.y);
    vec3 p = ro;
    vec3 h = cross(p, d);
    float h2 = dot(h, h);
    vec3 col = vec3(0.0);
    float cover = 0.0;
    if (h2 > 190.0) {
        vec3 toward = -(ro - d * dot(ro, d));
        return stars(normalize(d + normalize(toward) * 2.0 / sqrt(h2)));
    }
    for (int i = 0; i < 170; i++) {
        float r2 = dot(p, p), r = sqrt(r2);
        if (r < 1.02) return col;
        if (r > CAM && dot(p, d) > 0.0) break;
        float step_ = clamp(0.13 * (r - 0.8), 0.05, 4.0);
        d += -1.5 * h2 * p / (r2 * r2 * r) * step_;
        vec3 np = p + d * step_;
        if (np.y * p.y < 0.0) {
            vec4 e = disk(mix(p, np, p.y / (p.y - np.y)), normalize(d), t);
            col += (1.0 - cover) * e.rgb;
            cover += (1.0 - cover) * e.a;
        }
        p = np;
    }
    return col + (1.0 - cover) * stars(normalize(d));
}

float seg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

// Where the clock face points after n ticks: clockwise from twelve, 24 to a turn.
vec2 dial(float n) { float a = n / 24.0 * 6.28318530718; return vec2(sin(a), cos(a)); }

// The color light of the clock arrives in, by its stretch.
vec3 arrived(float stretch) {
    float x = clamp(log(stretch) / log(40.0), 0.0, 1.0);
    vec3 c = mix(vec3(0.85, 0.93, 1.0), vec3(1.0, 0.72, 0.30), smoothstep(0.0, 0.3, x));
    c = mix(c, vec3(1.0, 0.30, 0.10), smoothstep(0.25, 0.6, x));
    return mix(c, vec3(0.62, 0.04, 0.03), smoothstep(0.55, 1.0, x));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    float t = iTime;
    float w = fallW(t);
    float u = 1.0 + exp(w), r = u * u, stretch = u / (u - 1.0);
    float tau = 2.0 / 3.0 * (U0 * U0 * U0 - u * u * u);

    vec3 col = space(px, t);

    // The clock, centered on the hole: it shrinks toward the middle as it falls.
    float R = 82.0 + 180.0 * pow(max(r - 1.0, 0.0) / 5.0, 0.75) + 20.0 * exp(-t * 2.5);
    R *= zoom(t);
    vec2 p = vec2(px.x - CENTER.x, CENTER.y - px.y);
    float dist = length(p);
    vec3 light = arrived(stretch);
    float bright = 0.34 + 0.66 * pow(stretch, -0.45);

    float aa = 1.5;
    float face = 1.0 - smoothstep(R - aa, R + aa, dist);
    col = mix(col, light * 0.035 * bright + vec3(0.004), face * 0.93);
    float ink = 1.0 - smoothstep(-aa, aa, abs(dist - R) - R * 0.045);
    ink = max(ink, 0.35 * (1.0 - smoothstep(-aa, aa, abs(dist - R * 0.86) - 1.0)));
    for (int n = 0; n < TICKS; n++) {
        vec2 v = dial(float(n));
        float len = (n % 6 == 0) ? 0.66 : 0.75;
        ink = max(ink, 1.0 - smoothstep(-aa, aa, seg(p, v * R * len, v * R * 0.84) - R * 0.014));
    }
    // The hand steps once a tick of the clock's own time, so the step itself slows as we see it.
    float n = tau / PERIOD;
    float hand = max(floor(n) - 1.0 + smoothstep(0.0, 0.22, fract(n)), 0.0);
    vec2 hv = dial(hand);
    ink = max(ink, 1.0 - smoothstep(-aa, aa, seg(p, -hv * R * 0.14, hv * R * 0.78) - R * 0.028));
    ink = max(ink, 1.0 - smoothstep(-aa, aa, dist - R * 0.075));
    col = mix(col, light * bright * 1.5, ink);
    col += light * bright * 0.22 * exp(-abs(dist - R) / (R * 0.12));
    // The horizon on the dial: 22.05 ticks, which the hand never reaches.
    vec2 hz = dial(22.05);
    float red = 1.0 - smoothstep(-aa, aa, seg(p, hz * R * 0.9, hz * R * 1.22) - 4.0);
    col = mix(col, vec3(1.4, 0.06, 0.04), red);

    // Each tick that reaches us leaves the clock as a ring, in the color it arrived in.
    for (int k = 1; k <= TICKS; k++) {
        float a = arrival(k);
        float age = t - a;
        if (age < 0.0 || age > 1.8) continue;
        float uk = pow(U0 * U0 * U0 - 1.5 * PERIOD * float(k), 1.0 / 3.0);
        float radius = R + 430.0 * age - 60.0 * age * age;
        float x = (dist - radius) / (3.0 + 9.0 * age);
        col += arrived(uk / (uk - 1.0)) * exp(-x * x) * exp(-age * 1.8) * 0.9;
    }

    vec2 v = (px - vec2(540.0, 860.0)) / vec2(900.0, 1300.0);
    col *= 1.0 - 0.45 * dot(v, v);
    // The lower third is kept dark for the words.
    col *= 1.0 - 0.6 * smoothstep(1040.0, 1200.0, px.y);
    col = col / (1.0 + col * 0.35);
    col = pow(max(col * 1.08, 0.0), vec3(1.0 / 2.2));
    fragColor = vec4(col + (hash12(fragCoord + fract(t)) - 0.5) / 255.0, 1.0);
}
