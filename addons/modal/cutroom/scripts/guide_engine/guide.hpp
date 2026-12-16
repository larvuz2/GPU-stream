// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/** Scene data and the shared interface for the fixed Linux guide renderer. */
#pragma once

#include <cmath>
#include <cstdio>
#include <vector>

namespace guide {

constexpr double pi = 3.141592653589793;

/** Vector in meters, except when used for angles, directions, or RGB. */
struct Vec {
    double x = 0, y = 0, z = 0;

    Vec operator+(Vec b) const { return {x + b.x, y + b.y, z + b.z}; }
    Vec operator-(Vec b) const { return {x - b.x, y - b.y, z - b.z}; }
    Vec operator*(double scale) const { return {x * scale, y * scale, z * scale}; }
    Vec times(Vec b) const { return {x * b.x, y * b.y, z * b.z}; }
    double dot(Vec b) const { return x * b.x + y * b.y + z * b.z; }
    Vec cross(Vec b) const { return {y*b.z-z*b.y, z*b.x-x*b.z, x*b.y-y*b.x}; }
    double length() const { return std::sqrt(dot(*this)); }
    Vec unit() const {
        const double magnitude = length();
        return magnitude > 1e-12 ? *this * (1 / magnitude) : Vec{};
    }
};

inline Vec mix(Vec from, Vec to, double fraction) { return from + (to - from) * fraction; }

constexpr Vec axisX{1, 0, 0}, axisY{0, 1, 0}, axisZ{0, 0, 1};

/** Geometry supported by the plan grammar. */
enum class Shape { person, box, ball, cylinder, tree, car, plane };

/** Body poses in the person rig. */
enum class Pose { stand, walk, run, reach, point, crouch, turn, sit, idle };

/** Shading and inspection views of the same geometry. */
enum class Pass { guide, wire, depth, ids, clean };

/** Camera coordinates, focal length in mm, and roll in degrees at a cut-local frame. */
struct CameraKey {
    int frame;
    Vec eye, target;
    double lens, roll;
};

/** Actor state at a cut-local frame. Y is up and local +Z is forward. */
struct ObjectKey {
    int frame;
    Vec position, rotation;
    Pose pose;
    bool visible;
};

/** Identity and dimensions shared across an object's keyed performance. */
struct Object {
    Shape shape;
    Vec color, size;
    std::vector<ObjectKey> keys;
};

/** One cut with immutable input tracks. */
struct Shot {
    std::vector<CameraKey> camera;
    std::vector<Object> objects;
};

/** Lit world-space face. Vertex order follows the outward normal. */
struct Triangle {
    Vec a, b, c, color;
    int object;
};

/** Geometry and view basis sampled for one frame. */
struct Scene {
    Vec eye, right, up, forward;
    double lens = 36;
    double focus = 1;
    std::vector<Triangle> triangles;
};

/** Samples a shot deterministically from its absolute local frame. */
void sample(const Shot& shot, int frame, Pass pass, Scene& scene);

/** Streams ordered, top-down RGB24 frames to output. Returns a process status. */
int render(const Shot& shot, int width, int height, int frames, Pass pass, std::FILE* output);

}  // namespace guide
