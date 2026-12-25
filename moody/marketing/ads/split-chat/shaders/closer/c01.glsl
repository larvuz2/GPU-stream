// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// Cinematic opening, 5.3 s from ad time 0: a colossal hole fills the first frame, the camera pulls
// back fast, and the second hole swings out from behind it. From PULL on the framing and the phase
// are orbit.glsl's, so the look pick takes over from the last frame.

#include "orbit.glsl"
#include "pair.glsl"

const float PULL = 1.7;  // seconds of the pull back

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
    float t = iTime - ORBIT_C04_AT;
    float left = 1.0 - clamp(iTime / PULL, 0.0, 1.0);
    float held = left * left * left;  // 1 at the first frame, 0 from PULL on
    float swing = 1.0 - smoothstep(0.0, 1.4, iTime);
    float home = smoothstep(3.5, 4.8, iTime);  // back to orbit.glsl's framing
    // The pair rides low while the ad's hook text covers y 14.5 to 24.5 %.
    float drop = 130.0 * smoothstep(0.2, 1.2, iTime) * (1.0 - home);
    vec2 middle = ORBIT_CENTER + vec2(0.0, drop);

    // The camera stays close and pushes in, then eases out to the look pick's distance.
    float close_ = 1.09 + 0.09 * smoothstep(1.4, 3.6, iTime);
    float zoom = exp(mix(mix(log(close_), 0.0, home), log(3.3), held));

    // B starts straight behind A, comes out to its right and a little below, and the view arcs on.
    float arc = mix(-0.55, -0.88, smoothstep(1.2, 3.8, iTime));
    float phase = mix(mix(arc, orbitPhase(t), home), 1.62, swing);
    float sep = orbitSeparation(t);
    vec3 dir = orbitDir(phase);
    // It comes round under the middle, so it never crosses the hook text on its way out.
    float under = 0.55 * smoothstep(0.1, 0.7, iTime) * (1.0 - smoothstep(1.0, 1.6, iTime));
    dir.y -= (0.42 * swing + under) * sin(phase);

    float over = sin(3.14159265 * clamp((iTime - 0.9) / 4.4, 0.0, 1.0));  // the arc's middle
    Pair s;
    s.a = Hole(-0.47 * sep * dir, ORBIT_RS_A, normalize(vec3(-0.17 + 0.16 * over, 1.0, 0.25 + 0.20 * over)), 8.5);
    s.b = Hole(0.53 * sep * dir, ORBIT_RS_B, normalize(vec3(0.02 + 0.14 * over, 1.0, 0.34 + 0.18 * over)),
               mix(8.5, 5.5, swing));
    s.tau = t + 1.3 * (orbitPhase(t) - ORBIT_PHASE0 - ORBIT_W0 * t) - 3.2 * pow(1.0 - clamp(iTime / 2.6, 0.0, 1.0), 2.0)
        - 1.2 * (1.0 - home) * smoothstep(1.0, 2.5, iTime) * (3.5 - iTime);
    s.merge = 0.0;
    s.stretch = 0.0;
    s.phase = phase;
    s.pxu = ORBIT_PXU * zoom;
    s.yaw = 0.34 * (1.0 - smoothstep(0.0, 5.3, iTime));

    // The camera holds A in the first frame and lets go of it as it pulls back.
    vec3 a = orbitProject(s.a.pos, zoom, vec2(0.0));
    vec2 settled = middle + a.xy;
    s.center = mix(settled, vec2(520.0, 720.0), smoothstep(0.0, 1.0, held)) - a.xy;

    // A tilt that rights itself, and a bank through the arc.
    float roll = 0.30 * held + 0.13 * over;
    vec2 pivot = mix(middle, s.center + a.xy, held);
    px = pivot + mat2(cos(roll), sin(roll), -sin(roll), cos(roll)) * (px - pivot);

    vec3 col = renderPair(s, px);
    col += holeGlow(px, orbitProject(s.a.pos, zoom, s.center), s.a.rs, 1.0 + 0.8 * held);
    col += holeGlow(px, orbitProject(s.b.pos, zoom, s.center), s.b.rs, 1.0 - swing);
    fragColor = vec4(pairGrade(col, fragCoord, 1.0 + 0.25 * held), 1.0);
}
