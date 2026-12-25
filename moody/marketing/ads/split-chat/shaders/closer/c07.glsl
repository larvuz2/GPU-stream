// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Cinematic end card, 4 s: the merged hole, calm, its disk turning, the frame falling to near black
// below it for the logo and the address.

#include "orbit.glsl"
#include "pair.glsl"

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    vec2 raw = px;
    float t = iTime;

    Pair s;
    s.a = lastHole();
    // The camera arcs slowly: the disk tips, and the sky slides behind it.
    s.a.normal = normalize(s.a.normal + vec3(0.10 * sin(0.55 * t - 0.8), 0.0, 0.11 * sin(0.45 * t)));
    s.b = Hole(vec3(0.0), 0.0, vec3(0.0, 1.0, 0.0), 0.0);
    s.tau = 6.0 + 1.7 * t;
    s.merge = 0.0;
    s.stretch = 0.0;
    s.phase = 0.0;
    s.pxu = 36.5 + 3.5 * (1.0 - exp(-t * 0.5));
    s.center = vec2(540.0, 560.0);
    s.yaw = 0.055 * t - 0.11;

    // The camera banks slowly around the hole.
    float roll = -0.10 + 0.05 * t;
    px = s.center + mat2(cos(roll), sin(roll), -sin(roll), cos(roll)) * (px - s.center);

    // A last faint ripple now and then.
    vec2 d = px - s.center;
    float r = length(d);
    float x = (r - mod(t * 520.0 + 500.0, 1500.0)) / 90.0;
    px = s.center + d * (1.0 - 30.0 * x * exp(-x * x) * smoothstep(380.0, 620.0, r) / max(r, 60.0));

    vec3 col = renderPair(s, px);
    col += holeGlow(px, vec3(s.center, s.pxu), s.a.rs, 1.3);
    col *= mix(1.0, 0.05, smoothstep(760.0, 1060.0, raw.y));
    vec3 graded = pairGrade(col, fragCoord, 1.0);
    graded *= mix(1.0, 0.75, smoothstep(860.0, 1300.0, raw.y));
    fragColor = vec4(graded, 1.0);
}
