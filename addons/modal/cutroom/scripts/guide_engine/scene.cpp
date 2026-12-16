// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// This file incorporates work covered by the following copyright and permission
// notice:
//     MIT License
//
//     Copyright (c) 2026 Chase AI
//
//     Permission is hereby granted, free of charge, to any person obtaining a copy
//     of this software and associated documentation files (the "Software"), to deal
//     in the Software without restriction, including without limitation the rights
//     to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
//     copies of the Software, and to permit persons to whom the Software is
//     furnished to do so, subject to the following conditions:
//
//     The above copyright notice and this permission notice shall be included in all
//     copies or substantial portions of the Software.
//
//     THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
//     IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
//     FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
//     AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
//     LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
//     OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
//     SOFTWARE.

/** Analytic shot sampling, articulated body acting, and primitive scene meshes. */
#include "guide.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace guide {
namespace {

double ramp(double t) {
    t = std::clamp(t, 0., 1.);
    return t * t * (3 - 2*t);
}

/** An angle track takes the shorter path, even across the degree wrap. */
double angle(double from, double to, double fraction) {
    return from + std::remainder(to - from, 360.) * fraction;
}

/** Returns the index of the latest key at or before frame. */
template<class Key>
size_t active(const std::vector<Key>& keys, int frame) {
    const auto after = std::upper_bound(keys.begin(), keys.end(), frame,
        [](int value, const Key& key) { return value < key.frame; });
    return static_cast<size_t>(after - keys.begin() - 1);
}

/** Monotone cubic slope. Repeated keys hold and reversals approach zero speed. */
double slope(double before, double after) {
    return before * after <= 0 ? 0 : 2 * before * after / (before + after);
}

/** Chooses pace from both edges of a key without overshooting either end. */
Vec tangent(Vec before, Vec after) {
    return {slope(before.x, after.x), slope(before.y, after.y), slope(before.z, after.z)};
}

/** Samples a vector track with continuous velocity across intermediate keys. */
template<class Key>
Vec interpolate(const std::vector<Key>& keys, size_t index, int frame, Vec Key::*field) {
    const Key& left = keys[index];
    const Vec a = left.*field;
    if (index + 1 == keys.size()) return a;
    const Key& right = keys[index + 1];
    const Vec b = right.*field;
    const double duration = right.frame - left.frame;
    const double t = (frame - left.frame) / duration;
    const Vec speed = (b - a) * (1 / duration);
    Vec from = speed;
    Vec to{};
    if (index > 0) {
        const Key& previous = keys[index - 1];
        from = tangent((a - previous.*field) * (1. / (left.frame - previous.frame)), speed);
    }
    if (index + 2 < keys.size()) {
        const Key& following = keys[index + 2];
        to = tangent(speed, (following.*field - b) * (1. / (following.frame - right.frame)));
    }
    return mix(a, b, ramp(t)) + (from * (1 - t) - to * t) * (duration * t * (1 - t));
}

/** Local transform relative to an object whose stated size is one unit per axis. */
struct Transform {
    Vec origin, size, x, y, z;

    Vec operator()(Vec point) const {
        const Vec local = point.times(size);
        return origin + x * local.x + y * local.y + z * local.z;
    }
};

/** Local axes apply Euler rotations in fixed X, Y, Z order. */
Transform transform(Vec origin, Vec size, Vec rotation) {
    const Vec radians = rotation * (pi / 180.);
    const double sx = std::sin(radians.x), cx = std::cos(radians.x);
    const double sy = std::sin(radians.y), cy = std::cos(radians.y);
    const double sz = std::sin(radians.z), cz = std::cos(radians.z);
    return {origin, size,
            {cz*cy, sz*cy, -sy},
            {cz*sy*sx-sz*cx, sz*sy*sx+cz*cx, cy*sx},
            {cz*sy*cx+sz*sx, sz*sy*cx-cz*sx, cy*cx}};
}

/** Emits meshes into one object transform. Mesh coordinates use full unit dimensions. */
class Mesh {
    Scene& scene;
    const Transform frame;
    const int id;

public:
    Mesh(Scene& target, Transform object, int label) : scene(target), frame(object), id(label) {}

    void triangle(Vec a, Vec b, Vec c, Vec color) {
        scene.triangles.push_back({frame(a), frame(b), frame(c), color, id});
    }

    void quad(Vec a, Vec b, Vec c, Vec d, Vec color) {
        triangle(a, b, c, color);
        triangle(a, c, d, color);
    }

    /** Makes a tapered cuboid with an optional fore-aft offset on the top face. */
    void box(Vec center, Vec size, Vec color, Vec taper = {1, 1, 1}, double shear = 0) {
        std::array<Vec, 8> corners;
        for (int index = 0; index < 8; ++index) {
            Vec p = Vec{(index & 1) ? .5 : -.5, (index & 2) ? .5 : -.5,
                        (index & 4) ? .5 : -.5}.times(size);
            if (index & 2) {
                p = p.times(taper);
                p.z += shear;
            }
            corners[index] = center + p;
        }
        constexpr std::array<std::array<int, 4>, 6> faces{{
            {0, 2, 3, 1}, {4, 5, 7, 6}, {0, 1, 5, 4}, {2, 6, 7, 3}, {0, 4, 6, 2}, {1, 3, 7, 5}}};
        for (const auto& face : faces)
            quad(corners[face[0]], corners[face[1]], corners[face[2]], corners[face[3]], color);
    }

    /** Connects capped polygon rings in a metric that preserves joint proportions when bent. */
    void tube(Vec a, Vec b, double start, double end, Vec color, int sides = 8, double flat = 1,
              Vec metric = {1, 1, 1}) {
        const Vec along = (b - a).times(metric).unit();
        const Vec across = (std::abs(along.x) < .96 ? axisX : axisY).cross(along).unit();
        const Vec third = along.cross(across);
        const Vec inverse{1 / metric.x, 1 / metric.y, 1 / metric.z};
        Vec previous = across.times(inverse) * flat;
        for (int i = 1; i <= sides; ++i) {
            const double theta = 2 * pi * i / sides;
            const Vec radial = (across * (std::cos(theta) * flat) + third * std::sin(theta)).times(inverse);
            quad(a + previous * start, a + radial * start,
                 b + radial * end, b + previous * end, color);
            if (start > 0) triangle(a, a + radial * start, a + previous * start, color);
            if (end > 0) triangle(b, b + previous * end, b + radial * end, color);
            previous = radial;
        }
    }

    /** Shapes a faceted ellipsoid. Rings adjacent to the poles emit one triangle per side. */
    void ball(Vec center, Vec size, Vec color, int slices = 12) {
        std::array<Vec, 25> ring{};
        for (int j = 0; j <= slices / 2; ++j) {
            const double latitude = pi * (static_cast<double>(j) / (slices / 2) - .5);
            Vec previous{}, last{};
            for (int i = 0; i <= slices; ++i) {
                const double longitude = 2 * pi * i / slices;
                const Vec v = center + Vec{std::cos(latitude) * std::sin(longitude),
                    std::sin(latitude), std::cos(latitude) * std::cos(longitude)}.times(size) * .5;
                if (i && j) {
                    if (j > 1) triangle(previous, ring[i], v, color);
                    if (j < slices / 2) triangle(previous, v, last, color);
                }
                previous = ring[i];
                last = ring[i] = v;
            }
        }
    }
};

/** Body controls in normalized stature and width. Feet follow authored gait cycles. */
struct Body {
    double hip = .52;
    double tilt = .06;
    double twist = 0;
    double stride = 0;
    double lift = 0;
    double armSwing = 0;
    double reach = 0;
    double point = 0;
    double sit = 0;
    double look = 0;
};

Body controls(Pose pose, double time) {
    const double breath = std::sin(time * 2.9);
    switch (pose) {
        case Pose::stand:  return {.52 + .003*breath, .025};
        case Pose::walk:   return {.51, .11, .09, .73, .045, .42};
        case Pose::run:    return {.50, .33, .13, 1.28, .13, .73};
        case Pose::reach:  return {.48 + .002*breath, .40, -.15, 0, 0, 0, 1, 0, 0, .3};
        case Pose::point:  return {.51 + .002*breath, .10, -.19, 0, 0, 0, 0, 1, 0, .2};
        case Pose::crouch: return {.29 + .002*breath, .43, 0, 0, 0, 0, .40};
        case Pose::turn:   return {.50 + .01*breath, .10, .25, 0, 0, .073, 0, 0, 0, .6};
        case Pose::sit:    return {.27 + .002*breath, .04, 0, 0, 0, 0, 0, 0, 1};
        case Pose::idle:   return {.51 + .005*breath, .055, .033*breath};
    }
    return {};
}

/** Blends skeletal controls so a keyed pose is fully present on its exact frame. */
Body blend(const Body& a, const Body& b, double weight) {
    const auto lerp = [&](double x, double y) { return x + (y-x)*weight; };
    return {lerp(a.hip, b.hip), lerp(a.tilt, b.tilt), lerp(a.twist, b.twist),
            lerp(a.stride, b.stride), lerp(a.lift, b.lift), lerp(a.armSwing, b.armSwing),
            lerp(a.reach, b.reach), lerp(a.point, b.point), lerp(a.sit, b.sit),
            lerp(a.look, b.look)};
}

/** Derives cycle phase from keyed horizontal speed, with a gait for in-place poses. */
double gait(const Object& object, size_t index, int frame) {
    double cycles = 0.;
    for (size_t key = 0; key <= index; ++key) {
        const auto& start = object.keys[key];
        double rate = start.pose == Pose::run ? 2.2 : 1.45;
        if (key + 1 < object.keys.size()) {
            const auto& end = object.keys[key + 1];
            const Vec step = end.position - start.position;
            const double distance = std::hypot(step.x, step.z);
            if (distance > .04 * object.size.y) {
                const double length = object.size.y * (start.pose == Pose::run ? .9 : .55);
                rate = std::clamp(24 * distance / ((end.frame - start.frame) * length), .32, 3.6);
            }
            cycles += rate * (std::min(frame, end.frame) - start.frame) / 24.;
        } else {
            cycles += rate * (frame - start.frame) / 24.;
        }
    }
    return 2 * pi * cycles;
}

constexpr Vec stature{.31, 1, .22};

/** Uses a two-segment bend in a roughly forward direction. */
Vec knee(Vec hip, Vec ankle) {
    const Vec difference = (ankle - hip).times(stature);
    const Vec line = difference.unit();
    const Vec forward = (axisZ - line * line.z).unit();
    const double half = .5 * difference.length();
    const double bend = std::sqrt(std::max(.0, .233*.233 - half*half));
    return (hip + ankle) * .5 + (forward * bend).times({1/.31, 1, 1/.22});
}

/** Builds a stylized mannequin with pelvis, torso, head, and individually articulated limbs. */
void person(Mesh& mesh, Vec color, const Body& pose, double phase) {
    const Vec dark = mix(color, {27, 39, 52}, .66);
    const Vec accent = mix(color, {241, 227, 200}, .31);
    const Vec heel = mix(dark, {18, 29, 40}, .36);
    const Vec joint = mix(dark, color, .22);
    const double leftRight = std::sin(phase);
    const double pelvisY = pose.hip + std::abs(leftRight) * pose.lift * .33;
    const Vec pelvis{.024 * leftRight * pose.stride, pelvisY, -.15 * pose.sit};
    const double twist = pose.twist + leftRight * pose.armSwing * .19;
    const Vec torsoUp{0, std::cos(pose.tilt), std::sin(pose.tilt)*2.9};
    const Vec torsoSide{std::cos(twist), 0, 1.04*std::sin(twist)};
    mesh.ball(pelvis, {.59, .128, .61}, dark, 10);
    const auto limb = [&](Vec a, Vec b, double first, double last, Vec material, int sides, double flat = .78) {
        mesh.tube(a, b, first * stature.x, last * stature.x, material, sides, flat, stature);
    };
    const Vec waist = pelvis + torsoUp * .043, chest = pelvis + torsoUp * .22;
    limb(waist, chest, .266, .397, color, 10, .60);
    limb(chest, chest + torsoUp * .06, .397, .235, color, 10, .60);
    const Vec neck = pelvis + torsoUp * .31;
    limb(chest, neck + torsoUp * .026, .145, .125, dark, 8);
    const Vec head = neck + Vec{.028 * pose.look, .077, .08*pose.look};
    mesh.ball(head, {.39, .155, .64}, accent, 16);
    mesh.ball(head + Vec{.032*pose.look, .004 + .054*pose.point, .224 - .047*pose.point},
              {.328, .052, .185}, dark, 12);

    for (const double side : {-1., 1.}) {
        const double step = leftRight * side;
        const double height = std::max(0., std::cos(phase) * side) * pose.lift;
        const Vec hip = pelvis + Vec{side * .165, -.018, 0};
        const Vec ankle{side * (.229 + pose.sit * .034), .047 + height,
                        step * pose.stride + pose.sit * 1.16};
        const Vec bentKnee = knee(hip, ankle);
        limb(hip, bentKnee, .143, .101, dark, 8);
        mesh.ball(bentKnee, {.209, .053, .233}, joint, 8);
        limb(bentKnee, ankle, .099, .072, dark, 8);
        mesh.box(ankle + Vec{0, -.024, .091}, {.207, .046, .41}, heel, {.89, 1, .83}, -.015);

        const double pointing = side > 0 ? pose.point : 0;
        const double gesture = (side > 0 ? pose.reach : 0) + pointing;
        const double armsForward = -step * pose.armSwing;
        const Vec shoulder = chest + torsoSide * (.385 * side);
        const Vec elbow = shoulder + Vec{side*(.069 + .03*gesture),
            -.137 + .075*gesture + .13*pointing, .16 + armsForward*.52 + .50*gesture - .18*pointing};
        const Vec hand = elbow + Vec{side*(-.037 - .02*gesture),
            -.112 + .09*gesture + .165*pointing,
            .145 + armsForward*.62 + .45*gesture - .26*pointing + .25*pose.sit};
        mesh.ball(shoulder, {.24, .085, .37}, color, 8);
        limb(shoulder, elbow, .115, .079, color, 8);
        mesh.ball(elbow, {.156, .039, .19}, joint, 8);
        limb(elbow, hand, .080, .058, color, 8);
        mesh.ball(hand, {.137, .046, .195}, dark, 8);
    }
}

/** Low-poly canopy and trunk retain their silhouette at long distances. */
void tree(Mesh& mesh, Vec color) {
    const Vec bark = mix(color, {91, 67, 55}, .72);
    mesh.tube({0, 0, 0}, {0, .69, 0}, .073, .035, bark, 8);
    mesh.tube({0, .28, 0}, {0, .79, 0}, .50, .045, color, 9);
    mesh.tube({0, .49, 0}, {0, .92, 0}, .40, .025, mix(color, {116, 141, 124}, .14), 9);
    mesh.tube({0, .67, 0}, {0, 1, 0}, .26, 0, mix(color, {132, 154, 130}, .22), 9);
}

/** Wheels, hood, cabin, and lights make the heading legible. */
void car(Mesh& mesh, Vec color) {
    const Vec glass{50, 78, 94}, tires{25, 33, 41};
    mesh.box({0, .41, 0}, {.94, .45, 1.0}, color, {.90, 1, .95});
    mesh.box({0, .785, -.075}, {.84, .43, .61}, glass, {.76, 1, .7}, -.055);
    mesh.box({0, .984, -.127}, {.66, .032, .46}, color, {.88, 1, .91});
    mesh.box({0, .36, .493}, {.39, .093, .012}, tires);
    for (const double side : {-1., 1.}) {
        mesh.box({side*.32, .42, .495}, {.20, .13, .01}, {242, 222, 172});
        mesh.box({side*.33, .42, -.495}, {.14, .095, .012}, {194, 68, 55});
        for (const double z : {-.32, .31}) {
            const Vec axle{side*.50, .19, z};
            mesh.tube(axle - axisX*(side*.18), axle, .19, .19, tires, 12, .62);
            mesh.tube(axle, axle + axisX*(side*.006), .087, .087, glass, 10, .62);
        }
    }
}

/** Swept wing mesh around an orientable fuselage and canopy. */
void plane(Mesh& mesh, Vec color) {
    mesh.tube({0, .39, -.49}, {0, .39, .28}, .065, .117, color, 10);
    mesh.tube({0, .39, .28}, {0, .39, .5}, .117, 0, color, 10);
    mesh.ball({0, .48, .12}, {.19, .25, .29}, {48, 76, 91}, 10);
    for (double side : {-1., 1.}) {
        const Vec root{0, .37, .19}, tip{side*.5, .43, -.23};
        const Vec rear{side*.43, .40, -.32}, base{0, .34, -.23};
        mesh.quad(root, tip, rear, base, color);
        mesh.quad(base - axisY*.022, rear - axisY*.019, tip - axisY*.013, root - axisY*.022, color);
        mesh.quad(root, root - axisY*.022, tip - axisY*.013, tip, color);
        mesh.quad(tip, tip - axisY*.013, rear - axisY*.019, rear, color);
        mesh.triangle({0, .40, -.23}, {side*.22, .51, -.47}, {0, .40, -.49}, color);
    }
    const Vec finColor = mix(color, {216, 222, 218}, .31);
    mesh.triangle({0, .42, -.193}, {0, 1, -.404}, {0, .42, -.49}, finColor);
}

/** Builds the actor or prop visible at frame and applies its independent transform. */
void objectScene(const Object& object, int frame, int label, Scene& scene) {
    const size_t index = active(object.keys, frame);
    const ObjectKey& key = object.keys[index];
    if (!key.visible) return;
    const Vec position = interpolate(object.keys, index, frame, &ObjectKey::position);
    Vec rotation = key.rotation;
    const double time = frame / 24.;
    Body body = controls(key.pose, time);
    if (index + 1 < object.keys.size()) {
        const auto& next = object.keys[index + 1];
        const double elapsed = frame - key.frame;
        const double duration = next.frame - key.frame;
        const double fraction = elapsed / duration;
        rotation = {angle(rotation.x, next.rotation.x, fraction),
                    angle(rotation.y, next.rotation.y, fraction),
                    angle(rotation.z, next.rotation.z, fraction)};
        const double lead = std::min(12., duration);
        body = blend(body, controls(next.pose, time), ramp((elapsed - duration + lead) / lead));
    }
    Mesh mesh(scene, transform(position, object.size, rotation), label);
    const Vec c = object.color;
    switch (object.shape) {
        case Shape::person:   person(mesh, c, body, gait(object, index, frame)); break;
        case Shape::box:      mesh.box({0, .5, 0}, {1, 1, 1}, c); break;
        case Shape::ball:     mesh.ball({0, .5, 0}, {1, 1, 1}, c, 24); break;
        case Shape::cylinder: mesh.tube({}, axisY, .5, .5, c, 20); break;
        case Shape::tree:     tree(mesh, c); break;
        case Shape::car:      car(mesh, c); break;
        case Shape::plane:    plane(mesh, c); break;
    }
}

}  // namespace

void sample(const Shot& shot, int frame, Pass pass, Scene& scene) {
    scene.triangles.clear();
    const size_t index = active(shot.camera, frame);
    const CameraKey& key = shot.camera[index];
    scene.eye = interpolate(shot.camera, index, frame, &CameraKey::eye);
    const Vec target = interpolate(shot.camera, index, frame, &CameraKey::target);
    scene.forward = (target - scene.eye).unit();
    if (scene.forward.length() < .5) scene.forward = (key.target - key.eye).unit();
    const Vec right = scene.forward.cross(axisY).unit();
    scene.right = right.length() < .5 ? axisX : right;
    scene.up = scene.right.cross(scene.forward);
    scene.focus = std::max((target - scene.eye).length(), .01);
    scene.lens = key.lens;
    double roll = key.roll;
    if (index + 1 < shot.camera.size()) {
        const CameraKey& next = shot.camera[index + 1];
        const double fraction = static_cast<double>(frame - key.frame) / (next.frame - key.frame);
        scene.lens = key.lens + (next.lens - key.lens) * fraction;
        roll = angle(key.roll, next.roll, fraction);
    }
    const double radians = roll * pi / 180.;
    const Vec horizontal = scene.right;
    scene.right = horizontal * std::cos(radians) + scene.up * std::sin(radians);
    scene.up = scene.up * std::cos(radians) - horizontal * std::sin(radians);
    for (size_t i = 0; i < shot.objects.size(); ++i) {
        const auto& object = shot.objects[i];
        if (pass != Pass::clean || object.shape != Shape::person)
            objectScene(object, frame, static_cast<int>(i + 1), scene);
    }
}

}  // namespace guide
