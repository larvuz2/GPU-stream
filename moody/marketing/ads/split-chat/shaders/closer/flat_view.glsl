// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

// The camera of c04 (orbit.glsl, included first) seen from the orbit's own plane, for the drawn
// looks: y is the plane's normal and the holes move in y = 0.
//
// q is the screen point in frame widths, x rightward and y up, zero at the pair's center.

vec3 gRo;            // camera, in plane coordinates
mat3 gCam;           // camera axes to plane coordinates
float gFocal;        // in frame widths
vec3 gHoleA, gHoleB; // hole centers in the plane
float gOrbitA, gOrbitB, gPhase;

vec2 pairQ(vec2 screenPx) { return vec2(screenPx.x - ORBIT_CENTER.x, ORBIT_CENTER.y - screenPx.y) / 1080.0; }

vec2 fragQ(vec2 fragCoord) {
    return pairQ(vec2(fragCoord.x, iResolution.y - fragCoord.y) * 1080.0 / iResolution.x);
}

void pairView(float T) {
    float c = cos(ORBIT_ROLL), s = sin(ORBIT_ROLL);
    vec3 e1 = vec3(c, s, 0.0);
    vec3 e2 = normalize(vec3(-s * 0.5, c * 0.5, -0.85));
    mat3 toPlane = transpose(mat3(e1, cross(e1, e2), -e2));
    gRo = toPlane * vec3(0.0, 0.0, ORBIT_CAM);
    gCam = toPlane;
    gFocal = ORBIT_PXU * orbitZoom(T) * ORBIT_CAM / 1080.0;
    gHoleA = toPlane * orbitPosA(T);
    gHoleB = toPlane * orbitPosB(T);
    gOrbitA = 0.47 * orbitSeparation(T);
    gOrbitB = 0.53 * orbitSeparation(T);
    gPhase = orbitPhase(T);
}

// The hole's center on screen (xy, in q) and its black disc's radius (z, frame widths).
vec3 holeDisc(vec3 screen, float rs) { return vec3(pairQ(screen.xy), 2.6 * rs * screen.z / 1080.0); }
