// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V65: a dark wood, one firefly out of time, and the wood falling into step. Every blink is read from the
// table of `track.glsl`, which `sim.py` computes; nothing about when a firefly lights is painted here.
#include "track.glsl"

const vec2 CAM = vec2(0.50, 0.90);

float zoom(float t)
{
    return 1.0 - 0.55 * smoothstep(10.0, 14.2, t) + 0.55 * smoothstep(19.9, 21.9, t);
}

// How brightly firefly i shines at t.
float shine(int i, float t)
{
    float b = 0.0;
    for (int k = 0; k < BLINKS; k++) {
        float d = t - BLINK[i * BLINKS + k];
        if (d < -0.12) break;
        b += d < 0.0 ? exp(-d * d / 0.0016) : exp(-d / 0.18);
    }
    return min(b, 1.0);
}

float ellipse(vec2 p, vec2 r)
{
    float k0 = length(p / r);
    float k1 = length(p / (r * r));
    return k0 * (k0 - 1.0) / max(k1, 1e-5);
}

float segment(vec2 p, vec2 a, vec2 b)
{
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

mat2 turn(float a)
{
    return mat2(cos(a), sin(a), -sin(a), cos(a));
}

void paint(inout vec3 col, vec3 ink, float d, float px)
{
    col = mix(col, ink, 1.0 - smoothstep(-px, px, d));
}

// A firefly seen close: q in body units, `look` toward what its eyes follow, `b` its lantern, `happy` 0 to 1.
void bug(inout vec3 col, vec2 q, float px, vec2 look, float b, float happy, float t, float lit)
{
    if (length(q) > 3.2) return;
    vec3 lamp = vec3(0.80, 1.00, 0.28);
    vec2 tail = vec2(-0.28, -0.78);
    col += lamp * b * (0.55 * exp(-3.2 * dot(q - tail, q - tail)) + 0.20 * exp(-0.55 * dot(q - tail, q - tail)));
    vec3 light = vec3(0.45, 0.62, 0.85) * (0.75 + 0.5 * lit) + lamp * b * 0.6;

    // Wings, fluttering.
    float beat = 0.16 * sin(t * 37.128);
    vec2 w1 = turn(-0.75 - beat) * (q - vec2(-0.15, 0.10)) - vec2(-0.78, 0.0);
    vec2 w2 = turn(0.70 + beat) * (q - vec2(0.15, 0.10)) - vec2(0.78, 0.0);
    float wing = min(ellipse(w1, vec2(0.80, 0.30)), ellipse(w2, vec2(0.80, 0.30)));
    col = mix(col, vec3(0.50, 0.66, 0.90) + lamp * b * 0.2, 0.34 * (1.0 - smoothstep(-px, px, wing)));
    col += vec3(0.25, 0.33, 0.45) * (1.0 - smoothstep(0.0, 2.0 * px, abs(wing)));

    for (int i = 0; i < 3; i++) {
        float y = 0.12 - 0.24 * float(i);
        for (float s = -1.0; s <= 1.0; s += 2.0) {
            vec2 knee = vec2(s * 0.72, y - 0.12);
            float leg = min(segment(q, vec2(s * 0.3, y), knee), segment(q, knee, knee + vec2(s * 0.08, -0.30))) - 0.035;
            paint(col, vec3(0.10, 0.07, 0.07) * light * 2.0, leg, px);
        }
    }

    // The lantern.
    float abdomen = ellipse(turn(0.28) * (q - tail), vec2(0.42, 0.60));
    vec3 cold = vec3(0.34, 0.36, 0.16) * light * 1.2;
    vec3 hot = vec3(1.0, 1.0, 0.62);
    float inner = exp(-3.0 * dot(q - tail - vec2(0.0, -0.12), q - tail - vec2(0.0, -0.12)));
    paint(col, mix(cold, mix(lamp, hot, inner), b), abdomen, px);
    float rings = abs(fract((turn(0.28) * (q - tail)).y * 4.2) - 0.5);
    col *= 1.0 - 0.22 * (1.0 - smoothstep(0.04, 0.10, rings)) * step(abdomen, 0.0);

    // Back and head.
    float back = ellipse(q - vec2(0.0, -0.10), vec2(0.46, 0.52));
    paint(col, vec3(0.20, 0.09, 0.07) * light * 1.7, back, px);
    paint(col, vec3(0.95, 0.62, 0.18) * light, max(abs(back + 0.07) - 0.025, q.x * q.x - 0.10), px);
    paint(col, vec3(0.045, 0.025, 0.030), max(back, abs(q.x) - 0.012), px);
    vec2 head = q - vec2(0.05, 0.48);
    for (float s = -1.0; s <= 1.0; s += 2.0) {
        vec2 a = vec2(s * 0.22, 0.34), m = vec2(s * 0.52, 0.92), e = vec2(s * 0.86, 0.98 + 0.06 * sin(t * 3.1416 + s));
        float feeler = min(segment(head, a, m), segment(head, m, e)) - 0.030;
        paint(col, vec3(0.30, 0.20, 0.18) * light * 1.4, feeler, px);
        paint(col, vec3(0.55, 0.38, 0.28) * light, length(head - e) - 0.075, px);
    }
    paint(col, vec3(0.34, 0.15, 0.10) * light * 1.6, ellipse(head, vec2(0.52, 0.45)), px);
    float blinkEye = 1.0 - 0.9 * exp(-pow((mod(t + 0.7, 22.0 / 6.0) - 0.1) / 0.06, 2.0));
    for (float s = -1.0; s <= 1.0; s += 2.0) {
        vec2 e = head - vec2(s * 0.23, 0.06);
        float eye = ellipse(e, vec2(0.205, 0.235 * blinkEye));
        paint(col, vec3(0.86, 0.90, 0.95) * (0.55 + 0.45 * min(light, vec3(1.0))), eye, px);
        paint(col, vec3(0.03, 0.03, 0.06), max(length(e - look * 0.085) - 0.115, eye), px);
        paint(col, vec3(1.0), max(length(e - look * 0.085 - vec2(0.04, 0.05)) - 0.035, eye), px);
    }
    // The mouth: unsure at first, a smile once it is in step.
    vec2 mo = head - vec2(0.0, -0.25);
    float curve = mix(-0.9, 1.4, happy);
    float mouth = max(abs(mo.y - curve * mo.x * mo.x + 0.04 * happy) - 0.022, abs(mo.x) - 0.14);
    paint(col, vec3(0.03, 0.01, 0.01), mouth, px);
}

// One layer of trunks and the leaves above them; returns coverage.
float wood(vec2 w, float spacing, float width, float seed, float px)
{
    float cell = floor(w.x / spacing);
    float cover = 0.0;
    for (float o = -1.0; o <= 1.0; o += 1.0) {
        float c = cell + o;
        float x = (c + 0.2 + 0.6 * hash12(vec2(c, seed))) * spacing;
        float lean = (hash12(vec2(c, seed + 3.0)) - 0.5) * 0.10;
        float r = width * (0.5 + hash12(vec2(c, seed + 7.0)));
        float d = abs(w.x - x - lean * w.y - 0.012 * sin(w.y * 7.0 + c)) - r * (1.0 - 0.18 * w.y);
        float fork = 0.5 + 0.9 * hash12(vec2(c, seed + 11.0));
        float side = hash12(vec2(c, seed + 13.0)) < 0.5 ? -1.0 : 1.0;
        d = min(d, segment(w, vec2(x + lean * fork, fork), vec2(x + side * 0.22, fork + 0.34)) - r * 0.35);
        cover = max(cover, 1.0 - smoothstep(-px, px, d));
    }
    return cover;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord)
{
    float t = iTime;
    vec2 uv = fragCoord / iResolution.x;
    float z = zoom(t);
    vec2 w = CAM + (uv - CAM) / z;
    float px = 1.5 / (iResolution.x * z);
    float g = GLOW[clamp(int(t * 30.0 + 0.5) - GLOW_FIRST, 0, GLOW.length() - 1)];
    float flash = smoothstep(0.06, 0.60, g);

    // Night air, and what the wood's own light does to it.
    vec3 col = mix(vec3(0.022, 0.060, 0.098), vec3(0.055, 0.125, 0.235), smoothstep(0.2, 1.7, uv.y));
    col += vec3(0.11, 0.20, 0.05) * flash * (0.7 + 0.5 * valueNoise(w * 3.0));
    float moon = length(uv - vec2(0.80, 1.55));
    col += vec3(0.05, 0.09, 0.14) * exp(-3.0 * moon);
    for (int layer = 0; layer < 3; layer++) {
        float depth = 1.0 - 0.27 * float(2 - layer);
        vec2 q = CAM + (uv - CAM) / mix(1.0, z, depth);
        float cover = wood(q + vec2(float(layer) * 0.37, 0.0), 0.34 + 0.13 * float(layer), 0.012 + 0.012 * float(layer), 5.0 + float(layer) * 20.0, px * 2.0);
        vec3 bark = mix(vec3(0.020, 0.050, 0.082), vec3(0.005, 0.014, 0.028), float(layer) / 2.0);
        bark += vec3(0.05, 0.09, 0.02) * flash * (1.0 - 0.3 * float(layer));
        col = mix(col, bark, cover);
        float leaves = smoothstep(0.52, 0.60, valueNoise(q * 9.0 + float(layer) * 7.0) * 0.6 + valueNoise(q * 23.0) * 0.25 + 0.35 * smoothstep(1.35, 1.95, q.y) - 0.05);
        col = mix(col, bark * 0.8, leaves * smoothstep(1.30, 1.75, q.y));
    }
    // Ground and grass.
    float blade = 0.20 + 0.09 * valueNoise(vec2(w.x * 38.0, 2.0)) + 0.07 * valueNoise(vec2(w.x * 7.0, 5.0)) + 0.012 * sin(t * 1.428 + w.x * 9.0);
    float tuft = valueNoise(vec2(w.x * 26.0 + sin(w.y * 9.0), w.y * 7.0));
    vec3 soil = mix(vec3(0.006, 0.020, 0.028), vec3(0.012, 0.040, 0.050), tuft) + vec3(0.07, 0.13, 0.02) * flash * (0.3 + tuft);
    col = mix(col, soil, 1.0 - smoothstep(-px, px, w.y - blade));

    for (int i = 2; i < COUNT; i++) {
        float n = float(i);
        vec2 p = SPOT[i] + 0.014 * vec2(sin(t * 0.8568 + n * 2.1), sin(t * 1.1424 + n * 4.7));
        vec2 d = w - p;
        float r = length(d);
        if (r > 0.14) continue;
        float b = shine(i, t);
        float fade = 1.0 - smoothstep(0.08, 0.14, r);
        // At the start the group that is already in step shines larger and the rest fainter, so it reads as one.
        float open_ = 1.0 - smoothstep(2.6, 3.4, t);
        float big = 1.0, loud = 1.0;
        if (distance(SPOT[i], SPOT[0]) < GROUP) big += 1.3 * open_;
        else loud -= 0.6 * open_;
        col += vec3(0.72, 1.00, 0.24) * b * fade * loud * (0.95 * exp(-r * r / (0.00012 * big * big)) + 0.30 * exp(-r / (0.022 * big)));
        col += vec3(1.0, 1.0, 0.7) * b * loud * exp(-r * r / (0.000025 * big * big));
        float body = ellipse(turn(sin(n) * 0.5) * d, vec2(0.007, 0.012));
        col = mix(col, vec3(0.16, 0.20, 0.20), 0.8 * (1.0 - b) * (1.0 - smoothstep(-px, px, body)));
    }

    // Fireflies close to the camera, down in the grass and among the trunks, once it has pulled back. Each
    // repeats the blinks of one in the model.
    float wide = smoothstep(0.02, 0.40, 1.0 - z);
    for (int k = 0; k < 44 && wide > 0.0; k++) {
        float n = float(k);
        float row = floor(n / 4.0);
        vec2 p = vec2((mod(n, 4.0) + 0.15 + 0.7 * hash12(vec2(n, 3.0))) / 4.0, 0.03 + 0.062 * row + 0.05 * hash12(vec2(n, 8.0)));
        if (p.y > 0.46) p.y += 0.02 + (p.y - 0.46) * 0.6;
        p += 0.008 * vec2(sin(t * 1.1424 + n), sin(t * 0.8568 + n * 1.7));
        float near = 1.0 + 1.4 * (1.0 - smoothstep(0.05, 0.55, p.y)) * hash12(vec2(n, 5.0));
        float r = length(uv - p) / near;
        if (r > 0.08) continue;
        float b = shine(2 + (k * 37) % (COUNT - 2), t);
        float fade = wide * (1.0 - smoothstep(0.05, 0.08, r));
        col += vec3(0.72, 1.00, 0.24) * b * fade * (0.95 * exp(-r * r / 0.00006) + 0.30 * exp(-r / 0.014));
        col += vec3(1.0, 1.0, 0.7) * b * wide * exp(-r * r / 0.000014);
        col = mix(col, vec3(0.16, 0.20, 0.20), 0.7 * wide * (1.0 - b) * (1.0 - smoothstep(0.002, 0.004, r)));
    }

    vec2 bob0 = 0.012 * vec2(sin(t * 1.7136), sin(t * 2.2848));
    vec2 bob1 = 0.010 * vec2(sin(t * 1.428 + 2.0), sin(t * 1.9992 + 1.0));
    float happy = smoothstep(8.0, 8.8, t) * (1.0 - smoothstep(20.6, 21.0, t));
    vec2 p1 = SPOT[1] + bob1, p0 = SPOT[0] + bob0;
    vec2 toward = normalize(p1 - p0);
    // It looks up at its neighbor once it starts to watch.
    float watching = smoothstep(2.6, 3.0, t) * (1.0 - smoothstep(20.6, 21.0, t));
    vec2 look0 = mix(vec2(0.0, -0.1), toward, watching);
    float s1 = shine(1, t), s0 = shine(0, t);
    col += vec3(0.05, 0.08, 0.02) * s0 * exp(-4.0 * length(w - p0));
    bug(col, turn(0.18) * (w - p1) / 0.095, px / 0.095, mix(vec2(0.0), -toward, happy), s1, happy, t + 1.3, flash);
    bug(col, turn(-0.20 * watching) * (w - p0) / 0.175, px / 0.175, look0, s0, happy, t, flash);

    col = col / (1.0 + 0.18 * col);
    col *= 1.0 - 0.25 * smoothstep(0.55, 1.15, length((uv - vec2(0.5, 0.89)) * vec2(1.0, 0.75)));
    col += (hash12(fragCoord + fract(t)) - 0.5) / 255.0;
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
