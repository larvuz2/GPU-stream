// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The pair's motion, shared by every look of "Closer". All times are c04's own: its 0 is ad time
// ORBIT_C04_AT, so a clip that starts at ad time A passes t = iTime + A - ORBIT_C04_AT (negative
// before c04, which is fine: far apart, constant speed).
//
// Screen positions are in pixels of a 1080x1920 frame, x rightward and y DOWNWARD:
//   vec3 a = orbitScreenA(t), b = orbitScreenB(t);  // xy the center, z pixels per world unit there
//   shadow radius in px = 2.6 * ORBIT_RS_A * a.z    (the black disc), ORBIT_RS_B for b
//   px = vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x;
// orbitDepth(t) > 0 means B is the nearer of the two.
//
// The beats, set to the recorded voice, in c04's own time. This is their one definition.
const float T_DRAG1_A = 1.90;  // the slider's first drag, 8 to 55
const float T_DRAG1_B = 2.35;
const float T_DRAG2_A = 2.80;  // its second, 55 to 100
const float T_DRAG2_B = 3.25;
const float T_PRESS = 3.67;    // "Set the distance"
const float T_SURE = 4.05;     // "Are you sure?": the trembling hold
const float T_INHALE = 5.64;   // all light drawn inward
const float T_MERGE = 6.84;    // flash, one hole, the shock
const float T_END = 8.50;

const float ORBIT_C04_AT = 8.40;
const vec2 ORBIT_CENTER = vec2(540.0, 691.0);  // the pair's center, 36% down the frame
const float ORBIT_PXU = 36.0;                   // pixels per world unit at the center, zoom 1
const float ORBIT_CAM = 70.0;                   // camera distance in world units, looking along -z
const float ORBIT_RS_A = 1.0;                   // Schwarzschild radii: A is left at phase 0
const float ORBIT_RS_B = 0.82;
const float ORBIT_ROLL = 0.12;                  // the orbit ellipse leans, right side up
const float ORBIT_W0 = 0.24;                    // angular speed far apart, rad/s
const float ORBIT_PHASE0 = 0.55;                // the phase at t = 0

float orbitEase(float a, float b, float t) {
    float x = clamp((t - a) / (b - a), 0.0, 1.0);
    return x * x * (3.0 - 2.0 * x);
}

// The integral of orbitEase(a, b, .) up to t.
float orbitEaseSum(float a, float b, float t) {
    float x = clamp((t - a) / (b - a), 0.0, 1.0);
    return (b - a) * (x * x * x - 0.5 * x * x * x * x) + max(t - b, 0.0);
}

// The panel's slider, Far 0 to Touching 100.
float orbitSlider(float t) {
    return 8.0 + 47.0 * orbitEase(T_DRAG1_A, T_DRAG1_B, t) + 45.0 * orbitEase(T_DRAG2_A, T_DRAG2_B, t);
}

// Center to center distance in world units. After the drags the inhale pulls them together.
float orbitSeparation(float t) {
    float s = orbitSlider(t);
    float d = s < 55.0 ? mix(15.0, 10.0, (s - 8.0) / 47.0) : mix(10.0, 5.6, (s - 55.0) / 45.0);
    float fall = clamp((t - T_INHALE) / (T_MERGE - T_INHALE), 0.0, 1.0);
    return d * (1.0 - 0.8 * fall * fall * fall);
}

// The continuous integral of an angular speed that steps up as the pair closes.
float orbitPhase(float t) {
    return ORBIT_PHASE0 + ORBIT_W0 * t
        + 0.31 * orbitEaseSum(T_DRAG1_A, T_DRAG1_B, t)
        + 1.15 * orbitEaseSum(T_DRAG2_A, T_DRAG2_B, t)
        + 3.6 * orbitEaseSum(T_INHALE, T_MERGE, t);
}

// The camera's push, a factor on ORBIT_PXU.
float orbitZoom(float t) {
    return 1.0 + 0.12 * orbitEase(T_DRAG1_A, T_DRAG1_B + 0.4, t) + 0.24 * orbitEase(T_DRAG2_A, T_DRAG2_B + 0.4, t)
        + 0.07 * orbitEase(T_SURE, T_INHALE, t);
}

// Unit offset of B from the pair's center for a phase: x, y on the screen's plane, z toward the camera.
vec3 orbitDir(float phase) {
    vec3 d = vec3(cos(phase), 0.5 * sin(phase), -0.85 * sin(phase));
    float c = cos(ORBIT_ROLL), s = sin(ORBIT_ROLL);
    return vec3(c * d.x - s * d.y, s * d.x + c * d.y, d.z);
}

vec3 orbitPosA(float t) { return -0.47 * orbitSeparation(t) * orbitDir(orbitPhase(t)); }
vec3 orbitPosB(float t) { return 0.53 * orbitSeparation(t) * orbitDir(orbitPhase(t)); }

// World point to screen: xy in 1080x1920 pixels (y down), z pixels per world unit at that depth.
vec3 orbitProject(vec3 p, float zoom, vec2 center) {
    float k = ORBIT_PXU * zoom * ORBIT_CAM / (ORBIT_CAM - p.z);
    return vec3(center + vec2(p.x, -p.y) * k, k);
}

vec3 orbitScreenA(float t) { return orbitProject(orbitPosA(t), orbitZoom(t), ORBIT_CENTER); }
vec3 orbitScreenB(float t) { return orbitProject(orbitPosB(t), orbitZoom(t), ORBIT_CENTER); }
float orbitDepth(float t) { return orbitPosB(t).z - orbitPosA(t).z; }
