// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.

/** Reads the bounded GUIDE1 track stream and writes one cut as raw RGB24. */
#include "guide.hpp"

#include <array>
#include <charconv>
#include <cmath>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>

namespace guide {
namespace {

int integer(std::string_view value) {
    int parsed = 0;
    const auto result = std::from_chars(value.data(), value.data() + value.size(), parsed);
    if (result.ec != std::errc{} || result.ptr != value.data() + value.size())
        throw std::runtime_error("Expected an integer argument");
    return parsed;
}

/** Applies finite bounds before a coordinate or count can reach the renderer. */
double bounded(double value, double min, double max, const char* label) {
    if (!std::isfinite(value) || value < min || value > max)
        throw std::runtime_error(std::string("Invalid ") + label);
    return value;
}

/** Typed extraction with an independent length limit on textual tokens. */
template<class T>
T read() {
    T value{};
    std::cin.width(64);
    if (!(std::cin >> value))
        throw std::runtime_error("Incomplete or invalid GUIDE1 input");
    return value;
}

Vec vector(double min, double max, const char* label) {
    return {bounded(read<double>(), min, max, label),
            bounded(read<double>(), min, max, label),
            bounded(read<double>(), min, max, label)};
}

/** Converts a grammar identifier to a fixed enum, rejecting all unknown values. */
template<class Enum, size_t Count>
Enum named(std::string_view value, const std::array<std::string_view, Count>& labels) {
    for (size_t index = 0; index < Count; ++index) {
        if (value == labels[index]) return static_cast<Enum>(index);
    }
    throw std::runtime_error("Unknown shape, pose, or render pass");
}

/** Reads a strictly increasing track starting at the first frame. */
template<class Key, class ReadKey>
std::vector<Key> track(int count, int frames, ReadKey readKey) {
    bounded(count, 1, 16, "track key count");
    std::vector<Key> result;
    result.reserve(count);
    int previous = -1;
    for (int index = 0; index < count; ++index) {
        const int frame = read<int>();
        if ((!index && frame != 0) || frame <= previous || frame >= frames)
            throw std::runtime_error("Invalid track frame");
        result.push_back(readKey(frame));
        previous = frame;
    }
    return result;
}

/** Reads a single cut without opening an output file until validation succeeds. */
Shot readShot(int frames) {
    constexpr double limit = 1e8;
    constexpr std::array<std::string_view, 7> shapes{
        "person", "box", "ball", "cylinder", "tree", "car", "plane"};
    constexpr std::array<std::string_view, 9> poses{
        "stand", "walk", "run", "reach", "point", "crouch", "turn", "sit", "idle"};
    if (read<std::string>() != "GUIDE1") throw std::runtime_error("Expected GUIDE1 header");
    const int cameraCount = read<int>();
    const auto objectCount = static_cast<int>(bounded(read<int>(), 1, 32, "object count"));
    Shot shot;
    shot.camera = track<CameraKey>(cameraCount, frames, [&](int frame) {
        const Vec eye = vector(-limit, limit, "camera eye");
        const Vec target = vector(-limit, limit, "camera target");
        if ((target - eye).length() <= 1e-9)
            throw std::runtime_error("Camera eye and target coincide");
        const double lens = bounded(read<double>(), 12, 150, "camera lens");
        const double roll = bounded(read<double>(), -limit, limit, "camera roll");
        return CameraKey{frame, eye, target, lens, roll};
    });
    shot.objects.reserve(objectCount);
    for (int index = 0; index < objectCount; ++index) {
        const Shape shape = named<Shape>(read<std::string>(), shapes);
        const auto channel = [] { return bounded(read<int>(), 0, 255, "color channel"); };
        const Vec color{channel(), channel(), channel()};
        const Vec size = vector(1e-12, limit, "object size");
        auto keys = track<ObjectKey>(read<int>(), frames, [&](int frame) {
            const Vec position = vector(-limit, limit, "object position");
            const Vec rotation = vector(-limit, limit, "object rotation");
            const Pose pose = named<Pose>(read<std::string>(), poses);
            const bool visible = bounded(read<int>(), 0, 1, "object visibility") == 1;
            return ObjectKey{frame, position, rotation, pose, visible};
        });
        shot.objects.push_back({shape, color, size, std::move(keys)});
    }
    std::cin >> std::ws;
    if (!std::cin.eof()) throw std::runtime_error("Unexpected content after shot");
    return shot;
}

}  // namespace
}  // namespace guide

int main(int argc, char** argv) {
    using namespace guide;
    try {
        if (argc != 5 && argc != 6) throw std::runtime_error(
            "Usage: guide_engine WIDTH HEIGHT FRAMES OUTPUT_RGB24_FILE [guide|wire|depth|ids|clean]");
        constexpr std::array<std::string_view, 5> passes{"guide", "wire", "depth", "ids", "clean"};
        const Pass pass = argc == 6 ? named<Pass>(argv[5], passes) : Pass::guide;
        const int width = integer(argv[1]);
        const int height = integer(argv[2]);
        const int frames = integer(argv[3]);
        bounded(width, 1, 4096, "width");
        bounded(height, 1, 4096, "height");
        bounded(frames, 1, 4320, "frame count");
        const Shot shot = readShot(frames);
        if (std::string_view(argv[4]) == "-") return render(shot, width, height, frames, pass, stdout);
        const auto close = [](std::FILE* file) { std::fclose(file); };
        const std::unique_ptr<std::FILE, decltype(close)> output(std::fopen(argv[4], "wb"), close);
        if (!output) throw std::runtime_error("Could not open the RGB24 output");
        return render(shot, width, height, frames, pass, output.get());
    } catch (const std::exception& error) {
        std::fprintf(stderr, "%s\n", error.what());
        return 1;
    }
}
