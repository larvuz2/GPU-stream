// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Why the sea glows: a night wave curling over in living blue light. Loops every LOOP s.

const float LOOP = 5.0;

float waterTop(float x) {
    return x < 0.0 ? -0.52 + 0.72 * exp(-x * x * 7.0) : -0.50 + 0.70 * exp(-x * 11.0);
}

// The breaking wave's water as a distance: negative inside. curl is how far the lip has thrown.
float waveSdf(vec2 p, float curl) {
    vec2 c = vec2(0.06, -0.14);
    // the body: a back that rises from the left, a hollow face that falls away under the lip
    float x = p.x - c.x;
    float far = 1e3;
    vec2 prev = vec2(-0.66, waterTop(-0.66));
    for (int i = 1; i <= 56; i++) {
        float u = float(i) / 28.0 - 1.0;
        float sx = u * (0.30 + 0.36 * u * u);
        vec2 next = vec2(sx, waterTop(sx));
        far = min(far, sdSegment(vec2(x, p.y), prev, next));
        prev = next;
    }
    float body = p.y < waterTop(x) ? -far : far;
    // the lip: an arc thrown forward and down about the barrel's center
    vec2 d = p - c - vec2(0.02, 0.04);
    float r = length(d);
    float a = atan(d.y, d.x);
    float a0 = 2.0, a1 = 2.0 - curl;
    float u = clamp((a0 - a) / curl, 0.0, 1.0);
    float rr = 0.27 - 0.07 * u * u;
    float thick = mix(0.095, 0.006, pow(u, 0.8));
    float lip = abs(r - rr) - thick;
    if (a > a0 || a < a1) {
        vec2 e = c + vec2(0.02, 0.04) + (a > a0 ? vec2(cos(a0), sin(a0)) * 0.27 : vec2(cos(a1), sin(a1)) * 0.20);
        lip = length(p - e) - (a > a0 ? 0.095 : 0.006);
    }
    return smin(body, lip, 0.09);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float W = iResolution.x;
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / W;
    float t = mod(iTime, LOOP);
    float w = 6.2831853 * t / LOOP;
    float px = 1.0 / W;

    // night sky with a small moon and stars
    vec3 col = mix(vec3(0.010, 0.040, 0.105), vec3(0.001, 0.003, 0.018), smoothstep(-0.1, 0.75, p.y));
    vec2 g = fragCoord / W * 38.0;
    vec3 h = hash32(floor(g));
    col += vec3(0.5, 0.7, 1.0) * exp(-dot(fract(g) - 0.2 - 0.6 * h.xy, fract(g) - 0.2 - 0.6 * h.xy) * 90.0) * step(0.9, h.z) * (0.5 + 0.5 * sin(w * 3.0 + h.x * 20.0)) * step(0.0, p.y);
    float moon = length(p - vec2(0.33, 0.22)) - 0.042;
    col = mix(col, vec3(0.75, 0.85, 0.95), smoothstep(px, -px, moon));
    col += vec3(0.20, 0.35, 0.60) * exp(-max(moon, 0.0) * 22.0) * 0.35;
    // the far sea with glints
    if (p.y < -0.05) {
        float depth = 0.05 / (-0.05 - p.y + 0.012);
        vec3 sea = vec3(0.002, 0.012, 0.035);
        float rows = gradientNoise(vec2(p.x * depth * 14.0 + sin(w) * 0.5, depth * 7.0 + cos(w) * 0.6));
        sea += vec3(0.0, 0.25, 0.55) * smoothstep(0.35, 0.75, rows) * 0.5 * exp(-depth * 0.25);
        col = mix(sea, col, exp((p.y + 0.05) * 60.0));
    }

    float curl = 2.45 + 0.34 * sin(w - 0.8);
    vec2 s = p + vec2(0.025 * sin(w), -0.018 * sin(w * 2.0));
    s += 0.007 * vec2(gradientNoise(s * 14.0 + vec2(cos(w), sin(w)) * 1.5), gradientNoise(s * 14.0 + 7.0 + vec2(sin(w), cos(w)) * 1.5));
    float d = waveSdf(s, curl);

    float inside = smoothstep(px, -px, d);
    if (d < 0.01) {
        // streaks of light drawn up the face and over the lip
        vec2 c = vec2(0.08, -0.10);
        vec2 r = s - c;
        float rad = length(r);
        float ang = atan(r.y, r.x);
        vec2 round0 = vec2(cos(ang), sin(ang));
        float flow = gradientNoise(vec3(rad * 30.0 + cos(w) * 0.5, round0 * 2.2 + sin(w) * 0.6));
        float flow2 = gradientNoise(vec3(rad * 72.0 + sin(w) * 0.8, round0 * 4.0 + cos(w) * 1.2));
        float streak = pow(clamp(0.5 + 0.7 * flow + 0.45 * flow2, 0.0, 1.0), 3.0);
        float edge = exp(d * 16.0);
        float deep = smoothstep(-0.55, 0.05, s.y);
        vec3 water = mix(vec3(0.0, 0.012, 0.045), vec3(0.0, 0.10, 0.26), deep);
        water += vec3(0.0, 0.55, 1.0) * streak * (0.15 + 1.6 * edge) * (0.25 + deep);
        water += vec3(0.05, 0.75, 1.0) * edge * 0.55;
        water += vec3(0.55, 1.0, 1.0) * exp(d * 80.0) * 1.6;
        col = mix(col, water, inside);
    }
    col += vec3(0.0, 0.45, 1.0) * exp(-max(d, 0.0) * 14.0) * 0.45 * (1.0 - inside);

    // foam and spray, every mote alight
    vec2 cc = vec2(0.08, -0.10);
    float tipA = 2.0 - curl;
    vec2 tip = cc + vec2(cos(tipA), sin(tipA)) * 0.20 - vec2(0.025 * sin(w), -0.018 * sin(w * 2.0));
    for (int i = 0; i < 260; i++) {
        vec3 k = hash32(vec2(float(i), 5.0));
        float life = fract(k.z + t / LOOP * (2.0 + floor(k.x * 2.0)));
        vec2 at;
        if (i < 150) {
            // thrown from where the lip lands
            vec2 v = vec2((k.x - 0.35) * 0.55, 0.10 + k.y * 0.55);
            at = tip + vec2(0.02, -0.03) + v * life - vec2(0.0, 0.62) * life * life;
        } else {
            // torn off the crest and left behind
            float a = 2.3 - k.x * curl;
            at = cc + vec2(cos(a), sin(a)) * (0.34 + 0.02 * k.y) + vec2(-0.20, 0.10) * life * (0.4 + k.y) - vec2(0.0, 0.14) * life * life;
        }
        float pd = length(p - at);
        float size = (0.0016 + 0.0050 * k.y * k.y) * (1.0 - 0.6 * life);
        float fade = sin(3.14159 * life);
        col += mix(vec3(0.05, 0.6, 1.0), vec3(0.7, 1.0, 1.0), k.y * k.y) * (smoothstep(size + px, size - px, pd) + exp(-pd / (size * 2.4)) * 0.22) * fade * 1.4;
    }
    // near water in front, lit from within
    float near = -0.56 + 0.028 * sin(p.x * 9.0 - w * 2.0) + 0.012 * sin(p.x * 23.0 + w * 3.0);
    float nearDist = p.y - near;
    if (nearDist < 0.0) {
        float n = gradientNoise(vec3(p.x * 9.0 - cos(w), (p.y - near) * 26.0, sin(w)));
        vec3 front = vec3(0.001, 0.008, 0.03) + vec3(0.0, 0.5, 1.0) * pow(clamp(0.5 + n, 0.0, 1.0), 5.0) * 1.3 * exp(nearDist * 5.0);
        col = front;
    }
    col += vec3(0.25, 0.95, 1.0) * exp(-abs(nearDist) * 130.0) * (0.5 + 0.5 * gradientNoise(vec2(p.x * 16.0 - sin(w) * 2.0, cos(w) * 2.0)));
    col = linearToSrgb(tonemapACES(col * 1.05)) + ditherTPDF(fragCoord, iFrame);
    fragColor = vec4(col, 1.0);
}
