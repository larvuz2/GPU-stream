// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// c03, Neon: the pair as glass tubes of light over a black mirror.

#include "orbit.glsl"
#include "flat_view.glsl"

const float AD_AT = 6.79;       // ad time of this clip's 0: the orbit runs on into c04
const float IGNITE = 0.3;       // s of the switching-on burst
const float PULSE = 11.0;       // world units a second the rings travel
const float GAP = 5.0;          // between two rings
const float REACH = 27.0;       // where a ring has died
const float FLOOR = 9.0;        // the mirror, below the orbit's plane

const vec3 MAGENTA = vec3(1.0, 0.04, 0.58);
const vec3 VIOLET = vec3(0.44, 0.10, 1.0);
const vec3 CYAN = vec3(0.02, 0.86, 1.0);
const vec3 LIME = vec3(0.68, 0.96, 0.17);

float gT, gS, gPower;

// A glass tube d pixels away: a white-hot core, a colored rim, a tight halo.
vec3 tube(float d, float w, vec3 c) {
    float core = clamp(w * 0.55 + 0.5 - d, 0.0, 1.0);
    float body = clamp(w * 1.5 + 0.5 - d, 0.0, 1.0);
    float halo = exp(-max(d - w, 0.0) / (7.0 * gS)) * 0.42 + exp(-max(d - w, 0.0) / (30.0 * gS)) * 0.10;
    return c * (body * 0.9 + halo) + mix(c, vec3(1.0), 0.75) * core;
}

// Everything drawn flat in the orbit's plane, at point p, with the pixel's steps across it.
vec3 planeLights(vec2 p, vec2 dpx, vec2 dpy) {
    vec3 sum = vec3(0.0);
    for (int h = 0; h < 2; h++) {
        vec2 c = h == 0 ? gHoleA.xz : gHoleB.xz;
        vec3 tint = h == 0 ? MAGENTA : CYAN;
        vec2 d = p - c;
        float r = length(d);
        vec2 n = d / max(r, 1e-3);
        float fw = max(length(vec2(dot(n, dpx), dot(n, dpy))), 1e-5);
        float phase = gT * PULSE / GAP + float(h) * 0.5;
        // the two nearest rings of the train
        float k = (r - 3.0) / GAP - phase;
        for (int j = 0; j < 2; j++) {
            float ring = 3.0 + (floor(k) + float(j) + phase) * GAP;
            if (ring < 3.0 || ring > REACH) continue;
            float life = 1.0 - (ring - 3.0) / (REACH - 3.0);
            vec3 rc = mix(VIOLET, tint, smoothstep(0.25, 0.85, life));
            sum += tube(abs(r - ring) / fw, (0.8 + 3.2 * life) * gS, rc) * pow(life, 1.8) * 1.05;
        }
        // the burst as it switches on
        float burst = 3.0 + 42.0 * (1.0 - pow(1.0 - clamp(gT / 0.55, 0.0, 1.0), 2.0));
        sum += tube(abs(r - burst) / fw, 7.0 * gS, tint) * (1.0 - smoothstep(0.1, 0.6, gT)) * 1.3;
    }
    // wide contour rings leaving the pair as a whole, filling the dark
    float r = length(p);
    vec2 n = p / max(r, 1e-3);
    float fw = max(length(vec2(dot(n, dpx), dot(n, dpy))), 1e-5);
    float wide = (r - 14.0) / 15.0 - gT * 1.1;
    float off = abs(fract(wide + 0.5) - 0.5) * 15.0 / fw;
    sum += tube(off, 1.1 * gS, mix(MAGENTA, VIOLET, 0.6)) * smoothstep(12.0, 18.0, r) * (1.0 - smoothstep(30.0, 62.0, r)) * 0.32;
    // light trails along the two orbits
    float ang = atan(-p.y / 0.986, p.x);
    for (int h = 0; h < 2; h++) {
        float R = h == 0 ? gOrbitA : gOrbitB;
        float at = gPhase + (h == 0 ? 3.14159265 : 0.0);
        float behind = mod(at - ang, 6.2831853);
        float tail = exp(-behind * 0.75) * (1.0 - smoothstep(5.4, 6.2, behind));
        vec3 tint = h == 0 ? MAGENTA : CYAN;
        float dist = abs(r - R) / fw;
        sum += tube(dist, (1.0 + 7.0 * tail) * gS, tint) * tail * 1.5;
        sum += VIOLET * clamp(1.2 * gS - dist, 0.0, 1.0) * 0.75;
        // sparks running ahead on the track
        float run = fract((ang + gT * 2.4) * 36.0 / 6.2831853);
        sum += mix(tint, vec3(1.0), 0.4) * clamp(3.2 * gS - dist, 0.0, 1.0) * step(run, 0.28) * 0.55;
    }
    return sum;
}

// The two holes: black discs ringed with tube. Gives their light in rgb and how much they hide in a.
vec4 holeLights(vec3 ro, vec3 rd, float pixel) {
    vec3 light = vec3(0.0);
    float hide = 0.0;
    bool aFar = length(gHoleA - ro) > length(gHoleB - ro);
    for (int i = 0; i < 2; i++) {
        bool isA = (i == 0) == aFar;
        vec3 c = isA ? gHoleA : gHoleB;
        float along = dot(c - ro, rd);
        if (along < 0.0) continue;
        float fw = along * pixel;
        float rad = 2.6 * (isA ? ORBIT_RS_A : ORBIT_RS_B);
        vec3 near = ro + rd * along - c;
        float d = (length(near) - rad) / fw;
        float inside = clamp(0.5 - d, 0.0, 1.0);
        light *= 1.0 - inside;
        hide = max(hide, inside);
        vec3 tint = isA ? MAGENTA : CYAN;
        vec3 other = isA ? CYAN : MAGENTA;
        float a = atan(dot(near, gCam[1]), dot(near, gCam[0]));
        light += tube(abs(d), 6.0 * gS, tint) * (1.0 - 0.9 * inside * step(14.0 * gS, -d)) * 1.15;
        float spin = gT * (isA ? 3.2 : -3.9);
        float arc = smoothstep(0.1, 0.9, sin(a * 2.0 + spin));
        light += tube(abs(d + 17.0 * gS), 1.6 * gS, mix(VIOLET, other, 0.45)) * (0.25 + 0.75 * arc) * 0.8 * inside;
        float outer = abs(d - 25.0 * gS * (1.0 + 0.25 * sin(gT * 9.0 + float(i) * 3.0)));
        float seg = step(0.3, fract(a * 16.0 / 6.2831853 + spin * 0.25));
        light += mix(VIOLET, vec3(1.0), 0.25) * clamp(1.8 * gS + 0.5 - outer, 0.0, 1.0) * seg * 0.9;
    }
    return vec4(light, hide);
}

// What the plane shows along a ray that goes down through it.
vec3 throughPlane(vec3 ro, vec3 rd, float pixelStep) {
    if (rd.y > -0.02) return vec3(0.0);
    float t = -ro.y / rd.y;
    if (t < 0.0) return vec3(0.0);
    vec3 p = ro + rd * t;
    vec3 ex = gCam[0] * pixelStep, ey = gCam[1] * pixelStep;
    vec3 dpx = t * (ex - rd * ex.y / rd.y);
    vec3 dpy = t * (ey - rd * ey.y / rd.y);
    return planeLights(p.xz, dpx.xz, dpy.xz);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    gS = W / 1080.0;
    gT = iTime;
    float T = gT + AD_AT - ORBIT_C04_AT;
    pairView(T);
    vec2 q = fragQ(fragCoord);
    vec3 rv = gCam * vec3(q, -gFocal);
    vec3 rd = normalize(rv);
    float pixel = 1.0 / (gFocal * W);

    // beat of the arcade: the whole tube set breathes with each new ring
    float beat = exp(-fract(gT * PULSE / GAP) * 4.0);
    gPower = 1.0 + 0.22 * beat + 1.1 * (1.0 - smoothstep(0.0, IGNITE, gT));

    float r0 = length(q);
    vec3 col = vec3(0.004, 0.001, 0.012) + VIOLET * 0.055 * exp(-r0 * r0 * 5.0) * gPower;

    // the mirror and its grid
    float tf = (-FLOOR - gRo.y) / rd.y;
    if (rd.y < -0.02 && tf > 0.0) {
        vec3 p = gRo + rd * tf;
        vec3 ex = gCam[0] * pixel, ey = gCam[1] * pixel;
        vec3 dpx = tf * (ex - rd * ex.y / rd.y);
        vec3 dpy = tf * (ey - rd * ey.y / rd.y);
        const float CELL = 6.5;
        vec2 g = vec2(p.x, p.z + gT * 7.0) / CELL;
        vec2 gw = vec2(length(vec2(dpx.x, dpy.x)), length(vec2(dpx.z, dpy.z))) / CELL;
        vec2 d = abs(fract(g + 0.5) - 0.5) / gw;
        float line = min(d.x, d.y);
        float far = 1.0 - smoothstep(90.0, 190.0, tf);
        float below = smoothstep(0.03, -0.24, q.y);
        vec3 gc = mix(VIOLET, MAGENTA, smoothstep(0.15, 0.75, length(p.xz) / 60.0));
        col += tube(line, 0.8 * gS, gc) * 0.34 * far * (0.3 + 0.7 * below) * (1.0 + 0.6 * beat);

        // the reflection, rippled by the passing rings
        float ripple = sin(length(p.xz) * 1.1 - gT * 13.0) * 0.004 + (valueNoise(vec2(q.x * 14.0, q.y * 140.0 - gT * 6.0)) - 0.5) * 0.012;
        vec3 up = normalize(vec3(rd.x + ripple, -rd.y, rd.z + ripple));
        vec3 glow = vec3(0.0);
        float tp = FLOOR / up.y;
        vec3 hit = p + up * tp;
        vec3 ddx = (tf + tp) * (ex - rd * ex.y / rd.y), ddy = (tf + tp) * (ey - rd * ey.y / rd.y);
        float wob = 1.0;
        glow += planeLights(hit.xz, ddx.xz * wob, ddy.xz * wob);
        vec4 mh = holeLights(p, up, pixel * 1.9);
        glow = glow * (1.0 - mh.a) + mh.rgb;
        // broken into bands, so it reads as a wet mirror and not as a second pair
        float band = 0.35 + 0.65 * smoothstep(-0.6, 0.6, sin(q.y * 420.0 + gT * 8.0));
        col += glow * 0.34 * band * below * gPower;
    }

    vec4 holes = holeLights(gRo, rd, pixel);
    vec3 flat0 = throughPlane(gRo, rd, pixel);
    col *= 1.0 - holes.a * 0.96;
    col += (flat0 * (1.0 - holes.a) + holes.rgb) * gPower;

    // the space between the holes, charged
    vec2 a = holeDisc(orbitScreenA(T), ORBIT_RS_A).xy, b = holeDisc(orbitScreenB(T), ORBIT_RS_B).xy;
    float along = clamp(dot(q - a, b - a) / max(dot(b - a, b - a), 1e-5), 0.0, 1.0);
    vec2 axis = q - mix(a, b, along);
    float jag = (gradientNoise(vec2(along * 9.0 - gT * 7.0, gT * 5.0)) * 0.05 + gradientNoise(vec2(along * 23.0 + gT * 11.0, 3.0)) * 0.018) * sin(along * 3.14159);
    float bolt = abs(dot(axis, normalize(vec2(a.y - b.y, b.x - a.x))) - jag) * W;
    float ends = smoothstep(0.13, 0.24, along) * smoothstep(0.87, 0.76, along);
    col += tube(bolt, 1.8 * gS, LIME) * ends * (0.35 + 0.65 * beat) * (1.0 - holes.a);

    // pixel sparks in the dark overhead
    vec2 px = fragCoord / gS;
    vec2 cell = floor(px / 130.0);
    vec3 h = hash32(cell + 9.0);
    vec2 sp = (px - (cell + 0.2 + 0.6 * h.xy) * 130.0) * gS;
    float tw = pow(0.5 + 0.5 * sin(gT * (5.0 + 6.0 * h.x) + h.y * 40.0), 4.0);
    float arm = (3.0 + 13.0 * tw) * gS;
    float cross0 = max(clamp(1.6 * gS - abs(sp.x), 0.0, 1.0) * clamp(arm - abs(sp.y), 0.0, 1.0),
                       clamp(1.6 * gS - abs(sp.y), 0.0, 1.0) * clamp(arm - abs(sp.x), 0.0, 1.0));
    col += mix(CYAN, MAGENTA, h.x) * cross0 * step(0.72, h.z) * (0.3 + 0.7 * tw) * smoothstep(0.12, 0.3, q.y);

    col *= 1.0 - 0.5 * smoothstep(0.55, 1.25, length(q * vec2(1.3, 0.8)));
    col = 1.0 - exp(-col * 1.5);
    col += ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
