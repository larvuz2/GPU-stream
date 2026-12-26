// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// c02, Blueprint: the pair drafted on blue paper, space sagging into two wells.

#include "orbit.glsl"
#include "flat_view.glsl"

const float AD_AT = 4.81;       // ad time of this clip's 0: the orbit runs on into c04
const float DRAW_ON = 0.5;      // s the lines take to draw themselves
const float DEPTH = 15.0;       // of each well, world units
const float MOUTH = 4.6;
const float GRID = 2.6;

vec2 gWa, gWb;
float wellAt(vec2 x, vec2 c) { vec2 d = x - c; return 1.0 / (1.0 + dot(d, d) / (MOUTH * MOUTH)); }
float sheet(vec2 x) { return -DEPTH * (wellAt(x, gWa) + wellAt(x, gWb)); }

float cover(float distPx, float halfW) { return clamp(halfW + 0.5 - distPx, 0.0, 1.0); }

float lineSet(float coord, vec2 grad, float halfW) {
    float g = max(length(grad), 1e-5);
    float d = abs(fract(coord + 0.5) - 0.5);
    return cover(d / g, halfW) * (1.0 - smoothstep(0.07, 0.22, g));
}

float segPx(vec2 q, vec2 a, vec2 b, float W) { return sdSegment(q, a, b) * W; }

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    float H = iResolution.y;
    float S = W / 1080.0;                       // line weights are written for 1080 wide
    float t = iTime;
    float draw = 1.0 - pow(1.0 - clamp(t / DRAW_ON, 0.0, 1.0), 2.0);

    pairView(t + AD_AT - ORBIT_C04_AT);
    gWa = gHoleA.xz;
    gWb = gHoleB.xz;
    vec2 q = fragQ(fragCoord);
    vec3 rv = gCam * vec3(q, -gFocal);
    float rl = length(rv);
    vec3 rd = rv / rl;

    // paper
    vec2 pp = fragCoord / S;
    float mottle = fbm(pp * 0.004, 4);
    float fibre = valueNoise(pp * vec2(0.5, 0.09)) - 0.5 + valueNoise(pp * vec2(0.08, 0.45) + 17.0) - 0.5;
    vec2 v = vec2(q.x, q.y * 0.5625);
    vec3 col = mix(vec3(0.055, 0.235, 0.56), vec3(0.008, 0.062, 0.205), smoothstep(0.05, 0.75, length(v * vec2(1.0, 1.25))));
    col *= 1.0 + 0.10 * mottle;
    col += 0.016 * fibre + 0.022 * (hash12(floor(pp * 0.6)) - 0.5);

    const vec3 WHITE = vec3(0.93, 0.98, 1.0);
    const vec3 CYAN = vec3(0.50, 0.88, 1.0);

    // fine paper ruling behind everything
    float fine = max(cover(abs(fract(pp.x / 54.0 + 0.5) - 0.5) * 54.0 * S, 0.5 * S),
                     cover(abs(fract(pp.y / 54.0 + 0.5) - 0.5) * 54.0 * S, 0.5 * S));
    col = mix(col, CYAN, 0.055 * fine);

    // the sheet of space
    if (rd.y < -0.004) {
        float t0 = gRo.y / -rd.y;
        float tc = t0;
        if (t0 < 260.0) {
            float prev = t0;
            for (int i = 0; i < 110; i++) {
                vec3 p = gRo + rd * tc;
                float gap = p.y - sheet(p.xz);
                if (gap < 0.0004 * tc) break;
                prev = tc;
                tc += clamp(gap * 0.32, 0.15, 16.0);
            }
            float lo = prev, hi = tc;
            for (int i = 0; i < 7; i++) {
                float m = 0.5 * (lo + hi);
                vec3 p = gRo + rd * m;
                if (p.y - sheet(p.xz) < 0.0) hi = m; else lo = m;
            }
            tc = hi;
        }
        vec3 p = gRo + rd * tc;
        vec2 e = vec2(0.08, 0.0);
        vec3 n = normalize(vec3(-(sheet(p.xz + e.xy) - sheet(p.xz - e.xy)) / 0.16, 1.0,
                                -(sheet(p.xz + e.yx) - sheet(p.xz - e.yx)) / 0.16));
        float nr = min(dot(n, rd), -0.02);
        vec3 ex = gCam[0] / W, ey = gCam[1] / W;
        vec3 dpx = tc / rl * (ex - rd * dot(n, ex) / nr);
        vec3 dpy = tc / rl * (ey - rd * dot(n, ey) / nr);

        float depth = clamp(-p.y / DEPTH, 0.0, 1.0);
        float far = 1.0 - smoothstep(100.0, 210.0, tc);
        col = mix(col, vec3(0.004, 0.03, 0.12), 0.75 * smoothstep(0.08, 0.9, depth));

        float rr = length(p.xz);
        float front = draw * 180.0;
        float ink = smoothstep(front + 3.0, front - 3.0, rr);
        float alpha = mix(0.34, 1.0, ink);
        float pen = exp(-abs(rr - front) * 0.28) * (1.0 - smoothstep(0.85, 1.0, draw));

        const float G = GRID;
        vec2 gx = vec2(dpx.x, dpy.x) / G, gz = vec2(dpx.z, dpy.z) / G;
        float minor = max(lineSet(p.x / G, gx, 0.75 * S), lineSet(p.z / G, gz, 0.75 * S));
        float major = max(lineSet(p.x / (4.0 * G), gx / 4.0, 1.4 * S), lineSet(p.z / (4.0 * G), gz / 4.0, 1.4 * S));
        float grid = max(minor * (0.50 + 0.35 * depth), major * 0.9) * far;
        col = mix(col, mix(CYAN, WHITE, major), grid * alpha);
        col += CYAN * pen * 0.55 * (minor + 0.15) * far;

        // equal-depth contours, running down the funnels
        float lv = -p.y / 2.4 - t * 0.9;
        vec2 gl = vec2(dpx.y, dpy.y) / 2.4;
        float cont = lineSet(lv, gl, 0.9 * S) * smoothstep(1.3, 2.7, -p.y);
        col = mix(col, vec3(0.72, 0.97, 1.0), cont * 0.9 * ink);
            }
    // orbit and construction ellipses in the orbital plane
    if (rd.y < -0.004) {
        float tp = gRo.y / -rd.y;
        vec3 p = gRo + rd * tp;
        vec3 n = vec3(0.0, 1.0, 0.0);
        vec3 ex = gCam[0] / W, ey = gCam[1] / W;
        vec3 dpx = tp / rl * (ex - rd * ex.y / rd.y);
        vec3 dpy = tp / rl * (ey - rd * ey.y / rd.y);
        float r = length(p.xz);
        vec2 radial = p.xz / max(r, 1e-4);
        float fw = length(vec2(dot(radial, dpx.xz), dot(radial, dpy.xz)));
        float ang = atan(-p.z, p.x);
        float sweep = step(mod(ang + 2.4, 6.2831853), draw * 6.2832);
        float dash = smoothstep(0.0, 0.08, 0.32 - abs(fract((ang - t * 1.9) * 40.0 / 6.2831853) - 0.5));
        col = mix(col, WHITE, cover(abs(r - gOrbitB) / fw, 2.0 * S) * dash * sweep);
        col = mix(col, CYAN, cover(abs(r - gOrbitB) / fw, 0.6 * S) * 0.6 * sweep);
        col = mix(col, WHITE, cover(abs(r - gOrbitA) / fw, 1.2 * S) * dash * sweep * 0.8);
        float d2 = step(0.5, fract((ang + t * 0.25) * 90.0 / 6.2831853));
        col = mix(col, CYAN, cover(abs(r - 12.4) / fw, 0.9 * S) * d2 * 0.75 * sweep);
        col = mix(col, CYAN, cover(abs(r - 17.5) / fw, 0.8 * S) * 0.45 * sweep);
        // degree ticks on the outer ellipse
        float tickA = abs(fract(ang * 72.0 / 6.2831853 + 0.5) - 0.5) * 6.2831853 / 72.0 * r;
        float tw = length(vec2(dot(vec2(-radial.y, radial.x), dpx.xz), dot(vec2(-radial.y, radial.x), dpy.xz)));
        col = mix(col, CYAN, cover(tickA / tw, 0.8 * S) * step(17.5, r) * step(r, 18.6) * 0.7 * sweep);
    }

    // the big drafting circle that carries the upper sheet
    vec2 cq = q - vec2(0.0, 0.02);
    float cr = length(cq);
    float ca = atan(cq.y, cq.x);
    float upper = smoothstep(0.08, 0.16, q.y);
    float arcOn = step(abs(ca - 1.5708), draw * 2.6) * upper;
    col = mix(col, CYAN, cover(abs(cr - 0.455) * W, 0.8 * S) * 0.6 * arcOn);
    col = mix(col, CYAN, cover(abs(cr - 0.49) * W, 0.6 * S) * step(0.45, fract(ca * 22.0 - t * 0.6)) * 0.45 * arcOn);
    float tk = abs(fract(ca * 90.0 / 6.2831853 + 0.5) - 0.5) * 6.2831853 / 90.0 * cr * W;
    float tl = mod(floor(ca * 90.0 / 6.2831853 + 0.5), 5.0) < 0.5 ? 0.03 : 0.014;
    col = mix(col, WHITE, cover(tk, 0.8 * S) * step(0.455 - tl, cr) * step(cr, 0.455) * 0.65 * arcOn);

    // sheet frame with registration ticks
    vec2 px = fragCoord / S;
    vec2 size = iResolution.xy / S;
    vec2 m = min(px, size - px);
    float border = max(cover(abs(m.x - 34.0) * S, 1.0 * S) * step(34.0, m.y), cover(abs(m.y - 34.0) * S, 1.0 * S) * step(34.0, m.x));
    float ticks = max(step(m.x, 34.0) * step(16.0, m.x) * cover(abs(fract(px.y / 108.0) - 0.5) * 108.0 * S, 0.9 * S),
                      step(m.y, 34.0) * step(16.0, m.y) * cover(abs(fract(px.x / 108.0) - 0.5) * 108.0 * S, 0.9 * S));
    col = mix(col, CYAN, max(border, ticks) * 0.55 * draw);

    // holes, far one first
    float T = t + AD_AT - ORBIT_C04_AT;
    vec3 pa = holeDisc(orbitScreenA(T), ORBIT_RS_A), pb = holeDisc(orbitScreenB(T), ORBIT_RS_B);
    bool aFar = orbitDepth(T) > 0.0;
    for (int i = 0; i < 2; i++) {
        vec3 c = (i == 0) == aFar ? pa : pb;
        float rad = c.z;
        vec2 d = q - c.xy;
        float r = length(d);
        float a = atan(d.y, d.x);
        float rpx = (r - rad) * W;
        col = mix(col, vec3(0.002, 0.010, 0.040), cover(rpx, 0.0));
        float on = 0.35 + 0.65 * step(mod(a + 1.6 + float(i) * 2.0, 6.2831853), draw * 6.2832);
        col = mix(col, WHITE, cover(abs(rpx), 3.4 * S) * on);
        col = mix(col, CYAN, cover(abs(r - rad * 0.80) * W, 0.8 * S) * 0.75 * on);
        col = mix(col, CYAN, cover(abs(r - rad * 0.55) * W, 0.6 * S) * step(0.5, fract(a * 24.0 / 6.2831853 - t * 0.7)) * 0.6 * on);
        float dashr = step(0.42, fract(a * 28.0 / 6.2831853 + t * (i == 0 ? 0.9 : -0.9)));
        col = mix(col, WHITE, cover(abs(r - rad * 1.30) * W, 1.2 * S) * dashr * 0.9 * on);
        float ta = abs(fract(a * 48.0 / 6.2831853 + 0.5) - 0.5) * 6.2831853 / 48.0 * r * W;
        col = mix(col, CYAN, cover(ta, 0.8 * S) * step(rad * 1.42, r) * step(r, rad * 1.54) * 0.8 * on);
        // center cross and drafting axes
        float cross0 = max(cover(abs(d.x) * W, 0.8 * S) * step(abs(d.y), rad * 0.22), cover(abs(d.y) * W, 0.8 * S) * step(abs(d.x), rad * 0.22));
        col = mix(col, WHITE, cross0 * draw);
        float chain = step(0.22, fract(length(d) / 0.024)) * step(rad * 1.08, r) * step(r, rad * 1.85 * draw);
        float axes = max(cover(abs(d.x) * W, 0.7 * S), cover(abs(d.y) * W, 0.7 * S));
        col = mix(col, WHITE, axes * chain * 0.7);
    }

    // dimension along the line between the two holes, stood off above it
    vec2 l = pa.x < pb.x ? pa.xy : pb.xy;
    vec2 r2 = pa.x < pb.x ? pb.xy : pa.xy;
    float span = max(length(r2 - l), 1e-3);
    vec2 ax = (r2 - l) / span;
    vec2 ay = vec2(-ax.y, ax.x);
    vec2 lq = vec2(dot(q - 0.5 * (l + r2), ax), dot(q - 0.5 * (l + r2), ay));
    float off = 0.185 + 0.05 * (1.0 - smoothstep(0.1, 0.35, span));
    float grow = smoothstep(0.1, DRAW_ON + 0.1, t);
    float hw = 0.5 * span * grow;
    float ex2 = abs(abs(lq.x) - 0.5 * span);
    col = mix(col, WHITE, cover(ex2 * W, 0.8 * S) * step(0.11, lq.y) * step(lq.y, off + 0.018) * 0.75 * grow);
    vec2 ar = vec2(abs(lq.x) - hw, lq.y - off);
    col = mix(col, WHITE, cover(abs(ar.y) * W, 1.3 * S) * step(ar.x, 0.0));
    float arrow = max(ar.x, abs(ar.y) + ar.x * 0.34) * W;
    col = mix(col, WHITE, cover(arrow, 0.0) * step(-min(0.034, 0.45 * span), ar.x) * step(0.03, hw));
    float n12 = abs(fract(lq.x / span * 12.0 + 0.5) - 0.5) * span / 12.0 * W;
    float inside = step(abs(lq.x), hw - 0.02) * step(off, lq.y) * step(lq.y, off + 0.012);
    col = mix(col, CYAN, cover(n12, 0.8 * S) * inside);

    // a few drafted stars
    vec2 cell = floor(px / 150.0);
    vec3 h = hash32(cell + 3.0);
    vec2 sp = px - (cell + 0.2 + 0.6 * h.xy) * 150.0;
    float star = max(cover(abs(sp.x) * S, 0.7 * S) * step(abs(sp.y), 9.0), cover(abs(sp.y) * S, 0.7 * S) * step(abs(sp.x), 9.0));
    col = mix(col, WHITE, star * step(0.66, h.z) * smoothstep(0.42, 0.5, q.y) * (0.45 + 0.35 * sin(t * 4.0 + h.x * 30.0)) * draw);

    col += ditherTPDF(fragCoord, iFrame) * 1.5;
    fragColor = vec4(col, 1.0);
}
