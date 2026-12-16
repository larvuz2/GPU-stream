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

/** Portable rasterizer with perspective depth, near clipping, and directional floor shadows. */
#include "guide.hpp"

#include <algorithm>
#include <cmath>
#include <condition_variable>
#include <cstdint>
#include <exception>
#include <mutex>
#include <stdexcept>
#include <thread>
#include <vector>

namespace guide {
namespace {

constexpr double nearPlane = .012;
constexpr Vec horizon{169, 190, 197}, zenith{79, 113, 144}, floorTint{78, 96, 111};
const Vec sun = Vec{-.62, .93, .71}.unit();

double clamp(double value) { return std::clamp(value, 0., 1.); }

unsigned char channel(double x) {
    return static_cast<unsigned char>(std::clamp(x + .5, 0., 255.));
}

/** Produces repeatable high-contrast object colors from stable object order. */
Vec matte(int object) {
    const unsigned hash = static_cast<unsigned>(object) * 0x9e3779b9u;
    return {58. + (hash & 191u), 58. + ((hash >> 8) & 191u), 58. + ((hash >> 16) & 191u)};
}

/** One frame of color and depth owned by a worker, with an implicit world floor. */
class Raster {
    const int width, height;
    const Pass pass;
    Scene scene;
    double focal = 1;
    double fogRange = 42;
    std::vector<float> invDepth;
    std::vector<unsigned char> shadowed;
    std::vector<unsigned char> rgb;

    void put(int pixel, Vec color) {
        auto* p = rgb.data() + 3 * pixel;
        p[0] = channel(color.x);
        p[1] = channel(color.y);
        p[2] = channel(color.z);
    }

    double fog(double inv) const {
        const double weight = 1 / (1 + fogRange * inv);
        return weight * weight * (2 - weight);
    }

    /** Lighter values correspond to surfaces closer to the camera. */
    Vec depth(double inv) const {
        const double value = 255 * (1 - 1 / (1 + scene.focus * inv));
        return {value, value, value};
    }

    /** Integrates a line across the estimated pixel footprint to reduce distant shimmer. */
    static double grid(double coordinate, double footprint, double spacing) {
        const double scaled = coordinate / spacing;
        const double distance = std::abs(scaled - std::floor(scaled + .5)) * spacing;
        const double line = .017 * spacing;
        const double spread = std::max(.001, footprint);
        return clamp((line + spread - distance) / (2 * spread)) *
            std::min(1., line / spread);
    }

    /** Shades the infinite floor in world coordinates to establish scale and parallax. */
    Vec floor(Vec ray, double z, double vignette) const {
        const Vec world = scene.eye + ray * z;
        const double distant = fog(1 / z);
        const double zStep = z / focal;
        const double slope = std::max(.015, std::abs(ray.y));
        const double sampleX = zStep * (1 + std::abs(ray.x) / slope);
        const double sampleZ = zStep * (1 + std::abs(ray.z) / slope);
        Vec color = floorTint;
        if (std::max(sampleX, sampleZ) < 1.4) {
            const double fine = std::max(grid(world.x, sampleX, 1), grid(world.z, sampleZ, 1));
            const double coarse = std::max(grid(world.x, sampleX, 5), grid(world.z, sampleZ, 5));
            const double checker = std::fmod(std::floor(world.x) + std::floor(world.z), 2.);
            color = color + Vec{12, 15, 18} * (fine * .66 + coarse * .57)
                - Vec{5, 6, 7} * (std::abs(checker) * (1 - clamp((sampleX + sampleZ) * 2)));
        }
        return mix(color, horizon, distant) * vignette;
    }

    void clear() {
        std::fill(invDepth.begin(), invDepth.end(), 0.f);
        std::fill(shadowed.begin(), shadowed.end(), 0);
        const Vec delta = scene.right * (1 / focal);
        const bool shaded = pass == Pass::guide || pass == Pass::clean;
        const double normalizeX = 2. / width, normalizeY = 2. / height;
        for (int y = 0; y < height; ++y) {
            const double offsetY = ((height-1) * .5 - y) / focal;
            const double vy = (y + .5) * normalizeY - 1;
            Vec ray = scene.forward + scene.up * offsetY - delta * ((width-1) * .5);
            for (int x = 0; x < width; ++x, ray = ray + delta) {
                const int i = y * width + x;
                const double vx = (x + .5) * normalizeX - 1;
                const double vignette = 1 - .065 * (vx*vx + vy*vy);
                const double z = std::abs(ray.y) > 1e-8 ? -scene.eye.y / ray.y : 0;
                if (z >= nearPlane && z < 1e7) {
                    invDepth[i] = static_cast<float>(1 / z);
                    if (shaded) put(i, floor(ray, z, vignette));
                    else if (pass == Pass::depth) put(i, depth(invDepth[i]));
                    else if (pass == Pass::wire) put(i, floor(ray, z, 1.) * .27);
                    else put(i, {11, 17, 23});
                } else {
                    const Vec sky = mix(horizon, zenith, clamp(std::max(0., ray.y) * 1.7));
                    if (shaded) put(i, sky * vignette);
                    else if (pass == Pass::wire) put(i, sky * .145);
                    else put(i, {});
                }
            }
        }
    }

    Vec camera(Vec world) const {
        const Vec relative = world - scene.eye;
        return {relative.dot(scene.right), relative.dot(scene.up), relative.dot(scene.forward)};
    }

    Vec project(Vec point) const {
        const double inv = 1 / point.z;
        return {(width-1)*.5 + focal*inv*point.x, (height-1)*.5 - focal*inv*point.y, inv};
    }

    /** Interpolates reciprocal depth at pixel centers after clipping and perspective divide. */
    void triangle(Vec a, Vec b, Vec c, Vec color, int object, bool shadow, bool splitA, bool splitC) {
        a = project(a);
        b = project(b);
        c = project(c);
        const Vec e = b - a, f = c - a;
        const double determinant = e.x*f.y - e.y*f.x;
        if (!std::isfinite(determinant) || std::abs(determinant) < 1e-10) return;
        const double left = std::max(0., std::min({a.x, b.x, c.x}));
        const double top = std::max(0., std::min({a.y, b.y, c.y}));
        const double right = std::min(width-1., std::max({a.x, b.x, c.x}));
        const double bottom = std::min(height-1., std::max({a.y, b.y, c.y}));
        if (left > right || top > bottom) return;
        const int x0 = int(std::ceil(left)), x1 = int(right);
        const int y0 = int(std::ceil(top)), y1 = int(bottom);
        const double ux = f.y/determinant, uy = -f.x/determinant;
        const double vx = -e.y/determinant, vy = e.x/determinant;
        const double du = std::max(1e-6, std::abs(ux)+std::abs(uy));
        const double dv = std::max(1e-6, std::abs(vx)+std::abs(vy));
        const double dw = std::max(1e-6, std::abs(ux+vx)+std::abs(uy+vy));
        const Vec label = matte(object);
        for (int y = y0; y <= y1; ++y) {
            double u = ux*(x0-a.x) + uy*(y-a.y);
            double v = vx*(x0-a.x) + vy*(y-a.y);
            for (int x = x0; x <= x1; ++x, u += ux, v += vx) {
                if (u < -1e-9 || v < -1e-9 || u+v > 1.000000001) continue;
                const int i = y*width + x;
                const float inv = static_cast<float>(a.z + e.z*u + f.z*v);
                if (shadow) {
                    if (shadowed[i] || std::abs(inv - invDepth[i]) > 1e-5 * inv) continue;
                    shadowed[i] = 1;
                    const auto* pixel = rgb.data() + 3*i;
                    const Vec current{double(pixel[0]), double(pixel[1]), double(pixel[2])};
                    put(i, mix(current, {34, 52, 67}, .46 * (1 - fog(inv))));
                    continue;
                }
                if (!(inv > invDepth[i])) continue;
                invDepth[i] = inv;
                if (pass == Pass::wire) {
                    double edge = (1-u-v) / dw;
                    if (!splitA) edge = std::min(edge, u / du);
                    if (!splitC) edge = std::min(edge, v / dv);
                    const Vec ink = mix({10, 19, 27}, label, .18);
                    put(i, mix(ink, label, clamp((1.22 - edge) / .97)));
                } else if (pass == Pass::depth) put(i, depth(inv));
                else if (pass == Pass::ids) put(i, label);
                else put(i, mix(color, horizon, fog(inv)));
            }
        }
    }

    /** Clips a triangle against the near plane before dividing by depth. */
    void draw(const Triangle& face, bool shadow) {
        Vec a = face.a, b = face.b, c = face.c;
        Vec color = face.color;
        if (shadow) {
            if (std::max({a.y, b.y, c.y}) <= 0) return;
            const auto cast = [](Vec p) { return p - sun * (std::max(p.y, 0.) / sun.y); };
            a = cast(a);
            b = cast(b);
            c = cast(c);
        } else {
            Vec normal = (b-a).cross(c-a).unit();
            // Cloth, fins, and a clipped camera can expose either side of a face.
            if (normal.dot(a - scene.eye) > 0) normal = normal * -1;
            const double light = .62 + .13 * normal.y + .36 * std::max(0., normal.dot(sun));
            color = color * light + Vec{6, 9, 13};
        }
        a = camera(a);
        b = camera(b);
        c = camera(c);
        if (std::min({a.z, b.z, c.z}) >= nearPlane) {
            triangle(a, b, c, color, face.object, shadow, false, false);
            return;
        }
        Vec points[4], previous = c;
        int count = 0;
        for (const Vec point : {a, b, c}) {
            if ((previous.z >= nearPlane) != (point.z >= nearPlane))
                points[count++] = mix(previous, point, (nearPlane - previous.z) / (point.z - previous.z));
            if (point.z >= nearPlane) points[count++] = point;
            previous = point;
        }
        for (int i = 2; i < count; ++i)
            triangle(points[0], points[i-1], points[i], color, face.object, shadow, i+1<count, i>2);
    }

public:
    Raster(int columns, int rows, Pass view) : width(columns), height(rows), pass(view),
        invDepth(width*height), shadowed(width*height), rgb(width*height*3) {}

    void frame(int index, const Shot& shot) {
        sample(shot, index, pass, scene);
        focal = scene.lens * std::max(width, height) / 36.;
        fogRange = std::clamp(scene.focus * 2.7, 28., 1700.);
        clear();
        if (pass == Pass::guide || pass == Pass::clean) {
            for (const auto& face : scene.triangles) draw(face, true);
        }
        for (const auto& face : scene.triangles) draw(face, false);
    }

    bool write(std::FILE* output) const {
        return std::fwrite(rgb.data(), 1, rgb.size(), output) == rgb.size();
    }
};

}  // namespace

int render(const Shot& shot, int width, int height, int frames, Pass pass, std::FILE* output) {
    const int requested = static_cast<int>(std::clamp(std::thread::hardware_concurrency(), 1u, 4u));
    const int pixelBudget = 8'388'608;
    const int workers = std::min({requested, frames, std::max(1, pixelBudget / (width * height))});
    std::mutex lock;
    std::condition_variable ready;
    bool failed = false;
    int next = 0;
    const auto fail = [&](const char* message) {
        const std::lock_guard<std::mutex> guard(lock);
        if (!failed) std::fprintf(stderr, "%s\n", message);
        failed = true;
        ready.notify_all();
    };
    const auto worker = [&](int id) {
        try {
            Raster image(width, height, pass);
            for (int index = id; index < frames; index += workers) {
                image.frame(index, shot);
                std::unique_lock<std::mutex> guard(lock);
                ready.wait(guard, [&] { return failed || next == index; });
                if (failed) return;
                if (!image.write(output)) throw std::runtime_error("Could not write RGB24 frame");
                ++next;
                ready.notify_all();
            }
        } catch (const std::exception& error) {
            fail(error.what());
        }
    };
    std::vector<std::thread> pool;
    try {
        pool.reserve(workers);
        for (int id = 0; id < workers; ++id) pool.emplace_back(worker, id);
    } catch (const std::exception& error) {
        fail(error.what());
    }
    for (auto& thread : pool) thread.join();
    if (failed) return 1;
    if (std::fflush(output) == 0) return 0;
    std::fprintf(stderr, "Could not flush RGB24 output\n");
    return 1;
}

}  // namespace guide
