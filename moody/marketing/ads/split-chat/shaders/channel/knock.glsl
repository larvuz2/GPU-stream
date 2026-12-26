// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// "The Knock": a narrow hallway at night, traced analytically (planes and boxes, one small marched
// handle), so a full-size frame stays cheap. Metres; the door's wall is z = 0, the camera looks
// along -z. Pixels are those of a 1080x1920 frame, y downward. STILL 1 is the dull, eventless cut.

const float DOOR_HALF = 0.44;
const float DOOR_TOP = 2.05;
const float UNDER = 0.090;   // the gap below the door
const float HALL = 0.80;     // half width
const float CEIL = 2.65;
const float FOCAL = 1730.0;
const float HORIZON = 806.0;

// The state of the scene at iTime.
float gLamp, gJolt, gKnock, gHandle, gOpen, gFeet, gFeetX;

float hsh(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float vn(vec2 p) {
    vec2 i = floor(p), f = p - i;
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hsh(i), hsh(i + vec2(1, 0)), f.x), mix(hsh(i + vec2(0, 1)), hsh(i + 1.0), f.x), f.y);
}

float fb(vec2 p) {
    return 0.5 * vn(p) + 0.27 * vn(p * 2.13 + 3.1) + 0.15 * vn(p * 4.37 + 7.7) + 0.08 * vn(p * 9.1 + 1.3);
}

float knockAt(float t, float at) {
    float d = t - at;
    return d < 0.0 ? 0.0 : exp(-d * 9.0);
}

void direct(float t) {
#if STILL == 1
    gLamp = 0.55; gJolt = 0.0; gKnock = 0.0; gHandle = 0.0; gOpen = 0.0; gFeet = 0.0; gFeetX = 0.0;
#else
    gJolt = 0.0;
    gKnock = 0.0;
    for (int k = 0; k < 3; k++) {
        float at = float(k) * 0.45 - 0.012;
        float d = t - at;
        if (d >= 0.0) {
            gJolt += exp(-d * 10.0) * cos(d * 46.0);
            gKnock = max(gKnock, exp(-d * 9.0));
        }
    }
    float flick = 1.0 - gKnock * (0.45 + 0.45 * step(0.5, fract(t * 17.0)));
    // Out at 4.2 after a stutter, back at 5.0.
    float out_ = step(4.2, t) * (1.0 - step(5.0, t));
    out_ = max(out_, step(4.06, t) * (1.0 - step(4.11, t)));
    float back = t >= 5.0 && t < 5.22 ? step(0.5, fract((t - 5.0) * 11.0 + 0.6)) * 0.6 + 0.4 : 1.0;
    gLamp = max(flick, 0.25) * (1.0 - out_) * back;
    gFeet = step(1.55, t) * (1.0 - step(4.6, t));
    gFeetX = mix(0.62, 0.02, smoothstep(1.6, 2.45, t)) + 0.012 * sin(t * 2.1) * step(2.5, t);
    gHandle = smoothstep(6.0, 7.05, t) * 0.75;
    gOpen = smoothstep(7.4, 7.55, t) * 0.35 + smoothstep(7.65, 8.7, t) * 0.65;
#endif
}

// How much of the light below the door a place x along the gap lets through: two feet.
float feet(float x, float soft) {
    float a = smoothstep(0.080 + soft, 0.080 - soft, abs(x - gFeetX + 0.145));
    float b = smoothstep(0.080 + soft, 0.080 - soft, abs(x - gFeetX - 0.105));
    return 1.0 - 0.97 * gFeet * max(a, b);
}

const vec3 WARM = vec3(1.0, 0.50, 0.17);

// The slit the opening door leaves, seen from a point in the hallway: the light of the room through it.
float wedge(vec3 p) {
    if (gOpen <= 0.0 || p.z <= 0.0) return 0.0;
    vec3 src = vec3(0.78, 1.55, -0.95);
    float k = p.z / (p.z - src.z);
    vec3 q = mix(p, src, k);
    float gap = 0.068 * gOpen;
    float soft = 0.008 + 0.022 * p.z;
    float x = smoothstep(DOOR_HALF - gap - soft, DOOR_HALF - gap + soft, q.x)
            * smoothstep(DOOR_HALF + soft, DOOR_HALF - soft, q.x);
    float y = smoothstep(DOOR_TOP + soft, DOOR_TOP - soft, q.y) * step(0.0, q.y);
    return x * y * min(1.0, gap / (soft * 1.2 + 1e-3)) / (1.0 + 0.10 * dot(p - src, p - src));
}

float segDist(vec3 p, vec3 a, vec3 b) {
    vec3 ab = b - a;
    return length(p - a - ab * clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0));
}

// Everything that lights a surface point p with normal n.
vec3 lightAt(vec3 p, vec3 n) {
    // Cold night from a window somewhere behind the camera.
    vec3 moonDir = normalize(vec3(0.55, 0.55, 0.62));
    float open_ = 0.55 + 0.45 * smoothstep(0.0, 0.30, HALL - abs(p.x)) ;
    float corner = (0.45 + 0.55 * smoothstep(0.0, 0.35, p.y)) * (0.55 + 0.45 * smoothstep(0.0, 0.45, CEIL - p.y)) * open_;
    vec3 col = vec3(0.020, 0.034, 0.062) * (0.45 + 0.9 * max(dot(n, moonDir), 0.0)) * corner;
    col += vec3(0.030, 0.052, 0.095) * max(dot(n, vec3(0.8, 0.1, 0.6)), 0.0)
         * exp(-1.2 * (p.z - 2.2) * (p.z - 2.2)) * corner;
    // The gap under the door throws a fan across the floor.
    if (gLamp > 0.0 && p.z > -0.02) {
        float z = max(p.z, 0.015);
        float sum = 0.0;
        for (int i = 0; i < 6; i++) {
            float x = (float(i) - 2.5) * 0.145;
            vec3 l = vec3(x, 0.035, 0.0) - p;
            float d2 = dot(l, l);
            float facing = max(dot(n, l * inversesqrt(d2)), 0.0) * 0.75 + 0.25 * max(n.y, 0.0) / (1.0 + 3.0 * z);
            sum += feet(x, 0.02 + z * 0.05) * facing * (z / sqrt(d2)) / (0.10 + d2 * (1.0 + 0.55 * d2));
        }
        float streak = 1.0;
        if (p.y < 0.02) {
            float spread = 1.0 + 0.42 * z;
            float a = exp(-pow((p.x - (gFeetX - 0.145) * spread) / (0.055 + 0.05 * z), 2.0));
            float b = exp(-pow((p.x - (gFeetX + 0.105) * spread) / (0.055 + 0.05 * z), 2.0));
            streak = 1.0 - 0.93 * gFeet * max(a, b) * exp(-z * 0.22);
        }
        col += WARM * min(sum * 0.048, 0.125) * gLamp * streak;
        // Round the door's sides and top.
        float d = min(segDist(p, vec3(-DOOR_HALF, 0.05, 0.02), vec3(-DOOR_HALF, DOOR_TOP, 0.02)),
                      segDist(p, vec3(DOOR_HALF, 0.05, 0.02), vec3(DOOR_HALF, DOOR_TOP, 0.02)));
        d = min(d, segDist(p, vec3(-DOOR_HALF, DOOR_TOP, 0.02), vec3(DOOR_HALF, DOOR_TOP, 0.02)));
        col += WARM * gLamp * (0.040 / (d * d * 14.0 + 0.10) * 0.22 + 0.34 * exp(-d * 26.0)) * (1.0 + 1.4 * max(gJolt, 0.0));
    }
    float w = wedge(p);
    if (w > 0.0) {
        col += vec3(1.0, 0.62, 0.28) * w * 3.4 * max(dot(n, normalize(vec3(0.78, 1.55, -0.95) - p)), 0.03) * 1.6;
    }
    col += vec3(1.0, 0.55, 0.22) * gOpen * 0.045 / (1.0 + 2.0 * dot(p - vec3(0.4, 1.0, 0.0), p - vec3(0.4, 1.0, 0.0)));
    return col;
}

// Ray against a box; the entry distance or a large number, and the face's normal.
float box(vec3 ro, vec3 rd, vec3 lo, vec3 hi, out vec3 n) {
    vec3 inv = 1.0 / rd;
    vec3 a = (lo - ro) * inv, b = (hi - ro) * inv;
    vec3 near = min(a, b), far = max(a, b);
    float tn = max(max(near.x, near.y), near.z), tf = min(min(far.x, far.y), far.z);
    n = -sign(rd) * step(near.yzx, near.xyz) * step(near.zxy, near.xyz);
    return tn > 0.0 && tn < tf ? tn : 1e5;
}

float handleField(vec3 p) {
    vec3 c = vec3(0.315, 1.02, 0.0);
    vec3 q = p - c;
    float rose = max(length(q.xy) - 0.042, abs(q.z - 0.008) - 0.008);
    float neck = segDist(q, vec3(0.0, 0.0, 0.0), vec3(0.0, 0.0, 0.065)) - 0.015;
    vec3 tip = vec3(-0.135 * cos(gHandle), -0.135 * sin(gHandle), 0.072);
    float lever = segDist(q, vec3(0.0, 0.0, 0.066), tip) - 0.017 + 0.004 * clamp(-q.x / 0.13, 0.0, 1.0);
    return min(min(rose, neck), lever);
}

// What a ray meets: 0 nothing, 1 floor, 2 side wall, 3 end wall, 4 ceiling, 5 door, 6 frame,
// 7 moulding, 8 the lit room past the door, 9 brass, 10 picture.
struct Hit { float t; int id; vec3 n; vec2 uv; float cover; };

Hit trace(vec3 ro, vec3 rd, float blur) {
    Hit h = Hit(1e4, 0, vec3(0.0), vec2(0.0), 1.0);
    if (rd.y < 0.0) {
        float t = -ro.y / rd.y;
        if (t < h.t) h = Hit(t, 1, vec3(0, 1, 0), (ro + rd * t).xz, 1.0);
    } else if (rd.y > 0.0) {
        float t = (CEIL - ro.y) / rd.y;
        if (t < h.t) h = Hit(t, 4, vec3(0, -1, 0), (ro + rd * t).xz, 1.0);
    }
    if (rd.x != 0.0) {
        float side = sign(rd.x);
        float t = (side * HALL - ro.x) / rd.x;
        if (t > 0.0 && t < h.t) h = Hit(t, 2, vec3(-side, 0, 0), (ro + rd * t).zy, 1.0);
    }
    if (rd.z < 0.0) {
        // The door is in its own plane, shaken by a knock.
        float dz = 0.045 * gJolt - 0.012;
        float t0 = -ro.z / rd.z;
        float td = (dz - ro.z) / rd.z;
        vec3 p0 = ro + rd * t0;
        if (t0 < h.t) {
            if (abs(p0.x) < DOOR_HALF && p0.y < DOOR_TOP && p0.y > 0.0) {
                vec3 p = ro + rd * td;
                float right = DOOR_HALF - 0.007 - 0.070 * gOpen - 0.006 * max(gJolt, 0.0);
                float fw = blur * td / FOCAL;
                float sx = p.x - 0.014 * gJolt;
                float cx = clamp((sx + DOOR_HALF - 0.007) / fw + 0.5, 0.0, 1.0) * clamp((right - sx) / fw + 0.5, 0.0, 1.0);
                float under = UNDER + 0.022 * max(gJolt, 0.0);
                float cy = clamp((p.y - under) / fw + 0.5, 0.0, 1.0) * clamp((DOOR_TOP - 0.009 - p.y) / fw + 0.5, 0.0, 1.0);
                h = Hit(td, 5, vec3(0, 0, 1), p.xy, cx * cy);
            } else {
                h = Hit(t0, 3, vec3(0, 0, 1), p0.xy, 1.0);
            }
        }
    }
    vec3 n;
    float t;
    // The frame round the door.
    for (int k = 0; k < 3; k++) {
        vec3 lo = k == 0 ? vec3(-DOOR_HALF - 0.095, 0.0, 0.0) : k == 1 ? vec3(DOOR_HALF, 0.0, 0.0) : vec3(-DOOR_HALF - 0.12, DOOR_TOP, 0.0);
        vec3 hi = k == 0 ? vec3(-DOOR_HALF, DOOR_TOP, 0.045) : k == 1 ? vec3(DOOR_HALF + 0.095, DOOR_TOP, 0.045) : vec3(DOOR_HALF + 0.12, DOOR_TOP + 0.11, 0.06);
        t = box(ro, rd, lo, hi, n);
        if (t < h.t) {
            vec3 p = ro + rd * t;
            h = Hit(t, 6, n, abs(n.x) > 0.5 ? p.zy : p.xy, 1.0);
        }
    }
    // Skirting and the rail above the panelling, along both walls and the end.
    for (int k = 0; k < 4; k++) {
        float s = k < 2 ? -1.0 : 1.0;
        bool rail = k == 1 || k == 3;
        float y0 = rail ? 0.86 : 0.0, y1 = rail ? 0.905 : 0.13, deep = rail ? 0.035 : 0.022;
        t = box(ro, rd, vec3(min(s * HALL, s * (HALL - deep)), y0, 0.0), vec3(max(s * HALL, s * (HALL - deep)), y1, 7.0), n);
        if (t < h.t) h = Hit(t, 7, n, (ro + rd * t).zy, 1.0);
        t = box(ro, rd, vec3(min(s * HALL, s * (DOOR_HALF + 0.095)), y0, 0.0), vec3(max(s * HALL, s * (DOOR_HALF + 0.095)), y1, deep), n);
        if (t < h.t) h = Hit(t, 7, n, (ro + rd * t).xy, 1.0);
    }
    // Two frames on the walls, one hanging crooked.
    t = box(ro, rd, vec3(-HALL, 1.30, 1.15), vec3(-HALL + 0.035, 1.80, 1.55), n);
    if (t < h.t) h = Hit(t, 10, n, ((ro + rd * t).zy - vec2(1.35, 1.55)) / vec2(0.20, 0.25), 1.0);
    t = box(ro, rd, vec3(HALL - 0.03, 1.45, 0.55), vec3(HALL, 1.78, 0.80), n);
    if (t < h.t) h = Hit(t, 10, n, ((ro + rd * t).zy - vec2(0.675, 1.615)) / vec2(0.125, 0.165), 1.0);
    // The handle.
    vec3 oc = ro - vec3(0.25, 1.0, 0.05);
    float b = dot(oc, rd), disc = b * b - dot(oc, oc) + 0.04;
    if (disc > 0.0 && blur < 3.0) {
        float s = max(0.0, -b - sqrt(disc));
        float dz = 0.018 * gJolt - 0.012;
        for (int i = 0; i < 40; i++) {
            vec3 p = ro + rd * s - vec3(0.0, 0.0, dz);
            float d = handleField(p);
            if (d < 0.0006) {
                if (s < h.t) {
                    vec2 e = vec2(0.001, 0.0);
                    vec3 g = vec3(handleField(p + e.xyy) - handleField(p - e.xyy), handleField(p + e.yxy) - handleField(p - e.yxy),
                                  handleField(p + e.yyx) - handleField(p - e.yyx));
                    h = Hit(s, 9, normalize(g), p.xy, 1.0);
                }
                break;
            }
            s += d;
            if (s > -b + sqrt(disc)) break;
        }
    }
    return h;
}

vec3 wallpaper(vec2 uv, float fine) {
    float stripe = smoothstep(0.35, 0.5, abs(fract(uv.x / 0.17) - 0.5));
    vec2 m = fract(uv / vec2(0.17, 0.24) + vec2(0.0, 0.5 * floor(mod(uv.x / 0.17, 2.0)))) - 0.5;
    float motif = smoothstep(0.05, -0.02, length(m * vec2(1.6, 1.0)) - 0.20 - 0.07 * cos(6.0 * atan(m.y, m.x)));
    vec3 c = vec3(0.23, 0.215, 0.145) * (1.0 - 0.22 * stripe) + motif * vec3(0.085, 0.060, 0.022) * fine;
    float grime = fb(uv * 2.3);
    c *= 0.55 + 0.75 * grime;
    float drip = vn(vec2(uv.x * 17.0, uv.y * 0.7)) * smoothstep(1.2, CEIL, uv.y + 0.5 * vn(uv * 3.0));
    c = mix(c, vec3(0.085, 0.055, 0.030), smoothstep(0.35, 0.75, drip) * 0.8);
    // Where the paper has come away, old plaster shows, with a curled edge.
    vec2 q = uv * vec2(2.4, 1.6) + 11.0;
    float torn = fb(q);
    float above = fb(q + vec2(0.0, 0.055));
    float bare = smoothstep(0.668, 0.682, torn);
    vec3 plaster = vec3(0.17, 0.115, 0.070) * (0.5 + 0.9 * fb(uv * 14.0)) * (1.0 - 0.6 * smoothstep(0.02, 0.0, abs(fb(uv * 3.0 + 2.0) - 0.5)));
    plaster *= 0.45 + 0.55 * smoothstep(0.685, 0.72, above);
    c = mix(c, plaster, bare);
    c = mix(c, vec3(0.30, 0.27, 0.19), smoothstep(0.650, 0.668, torn) * (1.0 - bare) * 0.55);
    return c;
}

// Albedo and gloss of a surface, and the normal it is lit by.
vec3 surface(Hit h, vec3 p, out float gloss, inout vec3 n, float blur) {
    gloss = 0.05;
    float fine = 1.0 - smoothstep(2.0, 6.0, blur);
    if (h.id == 1) {
        float col_ = floor(h.uv.x / 0.135 + 20.0);
        float len = h.uv.y / 1.3 + hsh(vec2(col_, 3.0)) * 5.0;
        vec2 board = vec2(col_, floor(len));
        float grain = fb(vec2(h.uv.x * 70.0 + 9.0 * vn(vec2(h.uv.x * 9.0, h.uv.y * 2.0)), h.uv.y * 3.5) + board * 17.0);
        vec3 c = mix(vec3(0.075, 0.040, 0.020), vec3(0.20, 0.115, 0.055), grain) * (0.55 + 0.75 * hsh(board));
        float edge = abs(fract(h.uv.x / 0.135 + 20.0) - 0.5) * 2.0;
        float seam = max(smoothstep(0.92, 0.99, edge), smoothstep(0.012, 0.0, fract(len)));
        c *= 1.0 - 0.8 * seam;
        float wet = smoothstep(0.42, 0.58, fb(h.uv * vec2(2.1, 1.3) + 5.0));
        gloss = mix(0.22, 0.85, wet) * (1.0 - 0.7 * seam);
        c *= 1.0 - 0.45 * wet;
        vec2 bump = vec2(vn(h.uv * vec2(9.0, 4.0)) - 0.5, vn(h.uv * vec2(7.0, 5.0) + 7.0) - 0.5);
        float cup = (fract(h.uv.x / 0.135 + 20.0) - 0.5) * (hsh(board + 2.0) - 0.3);
        n = normalize(vec3(bump.x * mix(0.022, 0.003, wet) + cup * 0.022, 1.0, bump.y * mix(0.09, 0.035, wet)));
        return c;
    }
    if (h.id == 2 || h.id == 3) {
        if (p.y < 0.88) {
            vec2 cell = vec2(fract(h.uv.x / 0.46) - 0.5, (h.uv.y - 0.50) / 0.60);
            vec2 q = vec2(abs(cell.x) * 0.46 - 0.165, abs(cell.y) * 0.60 - 0.23);
            float d = max(q.x, q.y);
            float bevel = smoothstep(0.022, 0.0, abs(d)) ;
            vec3 c = vec3(0.070, 0.046, 0.032) * (0.6 + 0.8 * fb(h.uv * vec2(26.0, 3.0)));
            float flake = smoothstep(0.67, 0.70, fb(h.uv * 6.0 + 3.0));
            c = mix(c, vec3(0.11, 0.08, 0.06), flake * 0.7);
            c *= 1.0 + bevel * (q.y > q.x && cell.y > 0.0 ? 1.6 : -0.65);
            gloss = 0.16;
            return c;
        }
        return wallpaper(h.uv + (h.id == 3 ? vec2(3.7, 0.0) : vec2(p.x > 0.0 ? 9.1 : 0.0, 0.0)), fine);
    }
    if (h.id == 4) {
        float crack = smoothstep(0.012, 0.0, abs(fb(h.uv * 1.7) - 0.5));
        return vec3(0.12, 0.11, 0.095) * (0.5 + 0.8 * fb(h.uv * 3.0)) * (1.0 - 0.7 * crack);
    }
    if (h.id == 5) {
        float grain = fb(vec2(h.uv.x * 38.0 + 5.0 * vn(h.uv * vec2(6.0, 2.0)), h.uv.y * 2.4));
        vec3 c = mix(vec3(0.050, 0.022, 0.012), vec3(0.155, 0.072, 0.032), grain);
        // Four raised panels.
        vec2 g = vec2(abs(h.uv.x) - 0.19, h.uv.y > 1.0 ? abs(h.uv.y - 1.50) - 0.36 : abs(h.uv.y - 0.54) - 0.30);
        vec2 q = vec2(abs(g.x) - 0.125, g.y);
        float d = max(q.x, q.y);
        vec2 face = q.x > q.y ? vec2(sign(g.x), 0.0) : vec2(0.0, sign(h.uv.y - (h.uv.y > 1.0 ? 1.50 : 0.54)));
        float slope = smoothstep(0.042, 0.020, abs(d + 0.012)) * fine;
        n = normalize(vec3(face * slope * (d < -0.012 ? 0.9 : -0.9), 1.0));
        c *= 1.0 - 0.6 * smoothstep(0.006, 0.0, abs(d - 0.03)) * fine;
        c *= 0.8 + 0.4 * vn(h.uv * 3.0);
        gloss = 0.22;
        return c;
    }
    if (h.id == 6 || h.id == 7) {
        float mould = sin((h.id == 6 ? (abs(h.uv.x) - DOOR_HALF) : p.y) * 190.0);
        vec3 c = vec3(0.095, 0.072, 0.052) * (0.7 + 0.6 * fb(p.xy * vec2(30.0, 4.0) + p.z * 9.0)) * (1.0 + 0.28 * mould * fine);
        c = mix(c, vec3(0.13, 0.10, 0.07), smoothstep(0.70, 0.74, fb((p.xy + p.z) * 11.0)) * (h.id == 6 ? 0.25 : 1.0));
        gloss = 0.20;
        return c;
    }
    if (h.id == 9) {
        gloss = 0.9;
        return vec3(0.36, 0.23, 0.085) * (0.7 + 0.6 * vn(h.uv * 200.0));
    }
    if (h.id == 10) {
        vec2 a = abs(h.uv);
        if (max(a.x, a.y) > 0.80) {
            gloss = 0.3;
            return vec3(0.15, 0.095, 0.035) * (0.8 + 0.4 * sin(max(a.x, a.y) * 60.0));
        }
        // An old portrait too faded to make out.
        float head = smoothstep(0.05, -0.05, length((h.uv - vec2(0.0, 0.18)) * vec2(1.3, 1.0)) - 0.27);
        float body = smoothstep(0.05, -0.05, length((h.uv - vec2(0.0, -0.62)) * vec2(0.85, 1.1)) - 0.45);
        gloss = 0.35;
        return mix(vec3(0.075, 0.062, 0.045), vec3(0.022, 0.017, 0.013), max(head, body)) * (0.6 + 0.8 * fb(h.uv * 4.0));
    }
    gloss = 0.5;
    return vec3(0.14, 0.13, 0.11);
}

// The room past the door, seen through the gaps.
vec3 room(vec3 p) {
    float under = step(p.y, 0.13);
    // Two shoes at the door: they fill the gap, a little light slipping past each rounded welt.
    float high = clamp(p.y / 0.092, 0.0, 1.0);
    float wide = 0.090 - 0.010 * high * high * high * high;
    float shoe = max(smoothstep(wide + 0.014, wide - 0.014, abs(p.x - gFeetX + 0.145)),
                     smoothstep(wide + 0.014, wide - 0.014, abs(p.x - gFeetX - 0.105)));
    float through = under > 0.5 ? 1.0 - 0.996 * gFeet * shoe : 1.0;
    vec3 c = vec3(1.0, 0.56, 0.20) * 4.2 * gLamp * through;
    float open_ = smoothstep(DOOR_HALF - 0.095, DOOR_HALF - 0.03, p.x) * gOpen * step(0.1, p.y);
    c = mix(c, vec3(1.0, 0.66, 0.32) * (3.6 - 1.6 * smoothstep(0.7, 2.0, p.y)), open_);
    return c + vec3(0.004, 0.003, 0.002);
}

vec3 shadeHit(vec3 ro, vec3 rd, Hit h, out float gloss, out vec3 n, float blur) {
    gloss = 0.0;
    n = h.n;
    if (h.id == 0) return vec3(0.0);
    vec3 p = ro + rd * h.t;
    vec3 albedo = surface(h, p, gloss, n, blur);
    vec3 ng = h.id == 1 ? vec3(0, 1, 0) : n;
    vec3 col = albedo * lightAt(p, h.id == 1 ? vec3(0, 1, 0) : n) * 5.2;
    // A sheen where a glossy face turns the door's light or the night towards the eye.
    vec3 r = reflect(rd, n);
    if (h.id != 1) {
        float lit = pow(max(dot(r, normalize(vec3(0.0, 0.3, 0.0) - p)), 0.0), 18.0) * gLamp;
        col += gloss * (WARM * lit * 0.20 / (0.3 + dot(p, p) * 0.6) + vec3(0.04, 0.07, 0.13) * pow(1.0 - abs(dot(ng, rd)), 3.0));
    }
    if (h.id == 6) {
        float edge = smoothstep(0.012, 0.0, abs(abs(p.x) - DOOR_HALF - (p.x > 0.0 ? 0.006 : 0.089))) + smoothstep(0.010, 0.0, abs(p.y - DOOR_TOP - 0.102));
        col += vec3(0.05, 0.10, 0.20) * min(edge, 1.0) * (1.0 - gLamp) * step(0.5, iTime);
    }
    if (h.id == 9) {
        col += vec3(1.0, 0.7, 0.35) * pow(max(dot(r, normalize(vec3(0.1, -0.6, -0.1))), 0.0), 8.0) * gLamp * 0.5;
        col += vec3(0.35, 0.55, 0.9) * pow(max(dot(r, normalize(vec3(0.5, 0.5, 0.65))), 0.0), 24.0) * 0.9;
        col += vec3(1.0, 0.65, 0.3) * pow(max(dot(r, normalize(vec3(0.6, 0.0, 0.3))), 0.0), 20.0) * (gOpen * 1.5 + gLamp * 0.25);
    }
    if (h.id == 5) {
        // The keyhole, lit from the far side.
        vec2 k = h.uv - vec2(0.315, 0.905);
        float hole = min(length(k - vec2(0.0, 0.008)) - 0.009, max(abs(k.x) - 0.0045, abs(k.y + 0.008) - 0.014));
        col = mix(col, vec3(1.0, 0.55, 0.2) * 1.6 * gLamp + vec3(0.002), smoothstep(0.002, -0.002, hole));
        col += vec3(0.10, 0.07, 0.03) * smoothstep(0.012, 0.0, abs(hole - 0.006)) * (0.3 + gLamp);
    }
    if (h.cover < 1.0) col = mix(room(p), col, h.cover);
    return col;
}

vec3 render(vec2 px, vec3 ro, float shift) {
    vec3 rd = normalize(vec3((px.x - 540.0 - shift) / FOCAL, (HORIZON - px.y) / FOCAL, -1.0));
    float full = 1080.0 / iResolution.x;
    Hit h = trace(ro, rd, full);
    float gloss;
    vec3 n;
    vec3 col = shadeHit(ro, rd, h, gloss, n, full);
    vec3 p = ro + rd * h.t;
    if (h.id == 1 || (h.id == 5 && h.cover > 0.99) || h.id == 9) {
        float wetness = h.id == 1 ? gloss : gloss * 0.25;
        float fres = 0.035 + 0.965 * pow(1.0 - clamp(dot(-rd, n), 0.0, 1.0), 5.0);
        float amount = h.id == 1 ? wetness * clamp(fres * 2.6 + 0.10, 0.0, 0.9) : wetness * fres;
        if (amount > 0.01) {
            vec3 r = reflect(rd, n);
            if (h.id == 1) r.y = abs(r.y) + 0.002;
            float soft = full * (16.0 + 40.0 * (1.0 - gloss));
            Hit rh = trace(p + r * 0.003, r, soft);
            float g2;
            vec3 n2;
            vec3 rc = shadeHit(p + r * 0.003, r, rh, g2, n2, soft);
            // The boards are uneven, so what stands higher smears away sooner.
            float high = max((p + r * rh.t).y - 0.12, 0.0);
            col += min(rc, vec3(1.5, 0.95, 0.55) * exp(-1.7 * high)) * amount * exp(-0.22 * rh.t);
        }
    }
    if (h.id == 1 && gFeet > 0.0) {
        // Their shadows run down the boards towards the camera, taking the shine with them.
        float z = max(p.z, 0.0);
        float spread = 1.0 + 0.36 * z;
        float wide = 0.062 + 0.045 * z;
        float a = exp(-pow((p.x - (gFeetX - 0.145) * spread) / wide, 4.0));
        float b = exp(-pow((p.x - (gFeetX + 0.105) * spread) / wide, 4.0));
        col *= 1.0 - 0.80 * max(a, b) * exp(-z * 0.55) * step(0.05, gLamp);
    }
    // Light in the air: the glow round each gap, and the shaft through the dust.
    float far = min(h.t, 8.0);
    if (gLamp > 0.0) {
        float tz = -ro.z / rd.z;
        vec3 q = ro + rd * tz;
        float under = length(vec2(max(abs(q.x) - 0.40, 0.0), (q.y - 0.02) * 1.6));
        under *= 1.0;
        float sides = length(vec2(abs(abs(q.x) - 0.437), max(q.y - DOOR_TOP, 0.0)));
        sides = min(sides, length(vec2(max(abs(q.x) - DOOR_HALF, 0.0), abs(q.y - DOOR_TOP))));
        float mask = feet(clamp(q.x, -0.43, 0.43), 0.05);
        col += WARM * gLamp * (0.030 * exp(-under * 9.0) * mask + 0.050 * exp(-under * 45.0) * mask
                                + (0.016 * exp(-sides * 22.0) + 0.05 * exp(-sides * 90.0)) * step(0.0, q.y));
    }
    if (gOpen > 0.0) {
        float sum = 0.0;
        float jit = hsh(px + fract(iTime) * 91.0);
        float reach = min(far, 6.0);
        for (int i = 0; i < 22; i++) {
            float s = (float(i) + jit) / 22.0 * reach;
            vec3 q = ro + rd * s;
            float dust = 0.55 + 0.9 * vn(q.xz * 5.0 + vec2(q.y * 3.0 - iTime * 0.25, iTime * 0.1));
            sum += wedge(q) * dust;
        }
        col += vec3(1.0, 0.60, 0.27) * sum * reach / 22.0 * 0.17;
    }
    // Motes hanging in the air, lit by whatever reaches them.
    for (int k = 0; k < 4; k++) {
        float depth = 0.7 + float(k) * 0.75;
        float s = (depth - ro.z) / rd.z;
        if (s < 0.0 || s > h.t) continue;
        vec3 q = ro + rd * s;
        vec2 g = q.xy / 0.11 + vec2(sin(iTime * 0.3 + float(k)) * 0.4, -iTime * 0.12) + float(k) * 13.7;
        vec2 id = floor(g);
        if (hsh(id) < 0.62) continue;
        vec2 at = vec2(hsh(id + 3.1), hsh(id + 8.3)) * 0.6 + 0.2 + 0.12 * vec2(sin(iTime + 6.0 * hsh(id)), cos(iTime * 0.8 + 9.0 * hsh(id)));
        float d = length(g - id - at) * 0.11;
        float size = 0.0016 + 0.002 * hsh(id + 1.7);
        float blob = smoothstep(size * 1.8, size * 0.3, d);
        if (blob <= 0.0) continue;
        float glow = gLamp * 0.5 * exp(-length((q - vec3(0.0, 0.1, 0.0)) * vec3(1.0, 1.3, 0.8)) * 1.6) + wedge(q) * 1.3 + 0.010;
        col += vec3(1.0, 0.72, 0.42) * blob * glow;
    }
    // Dust shaken off the frame by each knock.
    if (gKnock > 0.02) {
        for (int k = 0; k < 3; k++) {
            float age = iTime - (float(k) * 0.45 - 0.012) + 0.10;
            if (age < 0.10 || age > 1.3) continue;
            vec3 at = vec3(0.0, DOOR_TOP + 0.05, 0.10);
            // Only near the lintel's fall.
            vec3 q = ro + rd * ((0.10 - ro.z) / rd.z);
            if (abs(q.x) > 0.7 || q.y < 0.7 || q.y > 2.3) continue;
            float cloud = 0.0;
            for (int i = 0; i < 70; i++) {
                float a = hsh(vec2(float(i), float(k) * 7.0)), b = hsh(vec2(float(i) + 9.0, float(k)));
                vec2 c = vec2((a - 0.5) * 1.05 + (b - 0.5) * 0.14 * age,
                              DOOR_TOP + 0.05 - age * (0.10 + 0.75 * b) - 0.75 * age * age * b);
                vec2 d = (q.xy - c) * vec2(1.0, 0.40);
                float size = 0.004 + 0.008 * hsh(vec2(a, b) * 40.0);
                cloud += smoothstep(size * (1.0 + age), 0.0, length(d));
            }
            // And the finer powder, as a veil that sinks and spreads.
            vec2 veil = (q.xy - vec2(0.0, DOOR_TOP + 0.02 - 0.35 * age)) / vec2(0.56, 0.10 + 0.24 * age);
            float puff = max(1.0 - dot(veil, veil), 0.0);
            cloud += puff * smoothstep(0.35, 0.75, fb(q.xy * vec2(11.0, 7.0) + vec2(float(k) * 5.0, age * 1.6))) * 0.85;
            col += vec3(0.55, 0.45, 0.34) * cloud * exp(-age * 1.9) * 0.55;
        }
    }
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    direct(t);
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
#if STILL == 1
    vec3 ro = vec3(0.0, 0.78, 4.55);
#else
    float creep = t / 9.0;
    vec3 ro = vec3(0.025 * sin(t * 0.55), 0.72 + 0.006 * sin(t * 1.9), 4.45 - 1.05 * creep);
    // Each knock jars the camera.
    px += vec2(sin(t * 83.0), cos(t * 67.0)) * 17.0 * gKnock * gKnock + vec2(0.0, 9.0 * gJolt);
#endif
    // Keep the door centred whatever the sway.
    vec3 col = render(px, ro, FOCAL * ro.x / ro.z);
#if STILL == 1
    float grey = dot(col, vec3(0.3, 0.55, 0.15));
    col = mix(vec3(grey), col, 0.5) * 0.85 + vec3(0.004);
    float exposure = 0.9 * smoothstep(0.0, 1.0, t);
#else
    float exposure = 1.12 + 0.35 * gKnock * step(0.0, gJolt);
#endif
    col *= exposure;
    col = clamp(col * (2.51 * col + 0.03) / (col * (2.43 * col + 0.59) + 0.14), 0.0, 1.0);
    col = pow(col, vec3(1.0 / 2.2));
    vec2 q = fragCoord / iResolution.xy - vec2(0.5, 0.57);
    col *= 1.0 - 0.55 * smoothstep(0.08, 0.55, dot(q, q * vec2(1.6, 0.8)));
    float grain = hsh(floor(px * 0.7) + fract(t * 7.31) * 400.0) - 0.5;
    col += grain * (0.020 + 0.020 * col * (1.0 - col));
    fragColor = vec4(col, 1.0);
}
