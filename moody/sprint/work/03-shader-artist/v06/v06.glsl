// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// V06: ink falls into water seen from the side, rolls into a vortex, fills the frame, and becomes the water for
// the next color. Three acts of 6 s; a frame depends on mod(iTime, 18) alone, so the loop joins exactly.
// The roll-up is a pair of Lamb-Oseen vortices and two smaller pairs that split from it; each pixel is traced
// backward through their velocity to where its water started.

const float ACT = 6.0;
const float START_Y = 0.52;
const float ZOOM = 1.3;
const float TRAVEL = 0.60;               // the curls stop above the strip of colors
const float PI2 = 6.28318531;

vec3 brand(int i) {
    return i == 0 ? vec3(0.055, 0.085, 0.24) : i == 1 ? vec3(1.0, 0.33, 0.26) : vec3(1.0, 0.91, 0.74);
}

float headY(float s) { return START_Y - TRAVEL * (1.0 - exp(-s / 1.25)); }

// Velocity of one vortex of circulation g and core c at distance r from its center.
vec2 vortex(vec2 r, float g, float c) {
    float d = dot(r, r) + 1e-6;
    return g / PI2 * (1.0 - exp(-d / (c * c))) / d * vec2(-r.y, r.x);
}

vec2 flow(vec2 p, float s, float seed) {
    float y = headY(s);
    float fall = TRAVEL / 1.25 * exp(-s / 1.25);
    float a = 0.065 + 0.17 * (1.0 - exp(-s / 1.3));
    float g = PI2 * a * (fall * 0.75 + 0.025);
    float lean = 0.0;
    // Each act's ring is lopsided its own way, so no two pours look alike.
    int act = int(seed / 1.7);
    float tip = act == 0 ? 0.04 : act == 1 ? 0.30 : -0.26;
    vec2 v = vortex(p - vec2(-a + lean, y), -g * (1.0 + tip), 0.055) + vortex(p - vec2(a + lean, y - 0.012 * sin(seed * 3.0)), g * (1.0 - tip), 0.055);
    float split = smoothstep(0.7, 1.6, s);
    if (split > 0.0) {
        float b = 0.05 + 0.02 * split;
        float h = 0.45 * g * split;
        for (int k = -1; k <= 1; k += 2) {
            float side = float(k);
            vec2 center = vec2(side * (a + 0.01 + 0.07 * split) + lean, y - (0.16 + 0.04 * sin(seed * 7.0 + side)) * split + 0.02);
            v += vortex(p - center - vec2(-b, 0.0), -h, 0.03) + vortex(p - center - vec2(b, 0.0), h, 0.03);
        }
    }
    return v;
}

void mainImage(out vec4 color, in vec2 frag) {
    vec2 res = iResolution.xy;
    vec2 p = (frag - 0.5 * res) / res.x;
    float time = mod(iTime, 3.0 * ACT);
    int act = int(time / ACT);
    float u = time - float(act) * ACT;
    float seed = float(act) * 1.7 + 0.4;
    vec3 water = brand(act), ink = brand((act + 1) % 3);

    // A faint shaft of light from the surface, the same at every act boundary.
    float light = smoothstep(-0.2, 0.95, p.y) * (0.6 + 0.4 * (0.5 + 0.5 * gradientNoise(vec2(p.x * 7.0 + p.y * 1.6, 3.0))));
    // The light lives only in the pour: a page a title stands on, and the act's boundary, are the exact color.
    float shine = 0.10 * light * smoothstep(0.1, 0.8, u) * (1.0 - smoothstep(2.4, 3.4, u)) * (act == 2 ? 0.0 : 1.0); // cream stays cream
    vec3 col = water * (1.0 + shine);

    // Once the pour has settled nothing is left to trace.
    if (u >= 4.5) {
        color = vec4(ink + (hash13(vec3(floor(frag), 1.0)) - 0.5) / 255.0, 1.0);
        return;
    }

    // The drop: falls in, then becomes the head of the plume.
    float born = smoothstep(0.26, 0.34, u);

    // The plume is drawn larger than the frame it was tuned in, about the point where the drop lands.
    vec2 landing = vec2(act == 0 ? -0.02 : act == 1 ? -0.09 : 0.08, START_Y);
    vec2 q = vec2(0.0, START_Y) + (p - landing) / ZOOM;
    float span = min(u, 4.5);
    const int STEPS = 36;
    float ds = span / float(STEPS);
    float s = span;
    for (int i = 0; i < STEPS; i++) {
        vec2 mid = q - 0.5 * ds * flow(q, s, seed);
        q -= ds * flow(mid, s - 0.5 * ds, seed);
        s -= ds;
    }
    vec2 wob = vec2(fbm(q * 11.0 + seed, 4), fbm(q * 11.0 + seed + 7.3, 4));
    vec2 o = q + 0.045 * wob;
    float dist = length((o - vec2(0.0, START_Y)) * vec2(1.0, 1.05));
    float blob = 1.0 - smoothstep(0.10, 0.135, dist);
    float stem = (1.0 - smoothstep(0.008, 0.035, abs(o.x + 0.012 * sin(o.y * 30.0 + seed)))) * step(START_Y, o.y)
        * (1.0 - smoothstep(START_Y + 0.15, 0.95, o.y));
    float veins = smoothstep(-0.35, 0.35, fbm(o * 30.0 + seed * 3.0, 3));
    float folds = smoothstep(-0.25, 0.3, fbm(q * 17.0 - seed, 4));
    // A thin veil around the ink gives the stretched filaments a body to hang in.
    float veil = exp(-dist * dist / 0.034) * folds;
    // The head forms as the drop lands; its trail and the veil bloom after it, so neither appears at once.
    float dye = max(blob * (0.3 + 1.2 * veins) * born, stem * (0.4 + 0.6 * veins) * smoothstep(0.28, 0.9, u))
        + 0.55 * veil * smoothstep(0.3, 1.4, u);

    // Then the clouds spread and take the whole frame, led by the plume's own folds.
    float grow = smoothstep(1.9, 4.2, u);
    if (grow > 0.0) {
        vec2 c = vec2(0.0, headY(u) + 0.02);
        float ragged = fbm(q * 4.5 + seed * 2.0 + vec2(0.0, u * 0.12), 5);
        float d = length((p - c) * vec2(1.05, 0.8)) + 0.55 * ragged;
        float edge = -0.3 + 1.75 * pow(grow, 1.6);
        float cloud = 1.0 - smoothstep(edge - 0.22, edge + 0.04, d);
        dye = dye + cloud * (0.45 + 1.4 * smoothstep(edge - 0.05, edge - 0.55, d) + 0.5 * veins);
    }

    float cover = 1.0 - exp(-3.2 * dye);
    // Thin ink lets the light through, so it reads paler than the body of the cloud.
    vec3 thin = mix(ink, vec3(1.0, 0.95, 0.92), 0.28);
    vec3 pigment = mix(thin, ink, smoothstep(0.15, 0.85, cover));
    pigment *= 1.0 - 0.22 * (1.0 - veins) * smoothstep(0.5, 0.9, cover) * (1.0 - smoothstep(2.5, 4.2, u));
    col = mix(col, pigment, cover);

    // Once it has settled the frame is exactly the new color, which is the next act's water.
    col = mix(col, ink, smoothstep(3.6, 4.15, u));

    float fallen = clamp(u / 0.3, 0.0, 1.0);
    float dropY = mix(0.72, START_Y, fallen * fallen);
    float present = 1.0 - born;
    vec2 r = p - vec2(landing.x, dropY);
    if (r.y > 0.0) {
        r.y *= 0.45;
        r.x /= max(1.0 - r.y / 0.05, 0.08);
    }
    float drop = (1.0 - smoothstep(0.048, 0.053, length(r))) * present;
    vec3 bead = ink + 0.6 * exp(-120.0 * length(p - vec2(landing.x - 0.016, dropY + 0.016)) * 2.0);
    col = mix(col, bead, drop);

    col += (hash13(vec3(floor(frag), 1.0)) - 0.5) / 255.0;
    color = vec4(col, 1.0);
}
