/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * "This onion is loaded": every frame from two sets, `kitchen.h` outside and `cells.h` inside one layer.
 *
 *     g++ -std=c++20 -O3 -march=native -ffast-math -fopenmp film.cpp -o film        (needs AVX-512)
 *     ./film still 1080 0.1,4,9.6 out.ppm            # moments side by side
 *     ./film clip 1080 0 29.6 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -c:v libx264 -crf 14 -pix_fmt yuv420p picture.mp4
 *
 * A frame is a function of its second alone. Both sets are shaded per pixel; drops, dust, and the drop on the lens are laid
 * over them, and the tears are a last look at the finished picture through running water.
 */
#include <cstdlib>
#include <cstring>
#include <string>
#include "kitchen.h"

/** The seconds that the voice decides. */
namespace at {
constexpr float dive = 2.40f, squeeze = 6.80f, gives = 8.72f, breath = 9.30f, burst = 10.10f, air = 11.18f, cry = 12.95f, turn = 13.72f, slips = 14.92f, split = 16.55f,
                forty = 17.18f, stone = 19.15f, stroke = 19.32f, slow = 20.42f, blanket = 21.55f, sleep = 22.25f, leave = 23.35f, lean = 27.25f, end = 29.6f;
}

struct Spot { float x, y; };

static Layer dull(float t) {
  Layer l;
  l.t = t;
  l.dent = .06f + .06f * ease(3.f, 5.f, t) + .24f * ease(5.2f, 6.6f, t) + .46f * ease(at::squeeze - .15f, 8.1f, t) + .05f * ease(8.1f, 9.3f, t) + .07f * ease(at::burst, at::burst + .5f, t);
  l.dent += .008f * std::sin(t * 9) * (1 - ease(9.f, 9.3f, t));
  l.bulge = .30f * l.dent * (1 - .75f * ease(at::burst, at::burst + .35f, t)) + .05f * std::sin((t - at::burst) * 16) * std::exp(-(t - at::burst) * 3) * (t > at::burst);
  l.shake = .013f * ease(6.8f, 7.6f, t) * (1 - ease(9.05f, 9.35f, t)) + .012f * (t > at::burst) * std::exp(-(t - at::burst) * 4);
  l.wobble = 1 - .85f * ease(9.0f, 9.3f, t) + 2.2f * (t > at::burst) * ease(at::burst, at::burst + .1f, t);
  l.tear = .62f * ease(at::gives - .08f, at::gives + .30f, t) + .38f * clamp01((t - at::gives - .3f) / 1.08f);
  l.gape = ease(at::burst - .04f, at::burst + .16f, t);
  l.spent = .75f * ease(at::burst + .1f, at::burst + 1.1f, t);
  l.blade = {0, SKY - l.dent, .16f, .25f, 1.9f - .55f * std::fmod(t * .8f, 4.f), 0, 1};
  l.set();
  return l;
}
/** The dull side of the comparison: pressed, torn, and holding still. */
static Layer dullHeld(float t) {
  Layer l;
  l.t = t;
  l.dent = .84f; l.bulge = .16f; l.wobble = 1; l.tear = 1; l.gape = .25f + .5f * ease(at::forty - .06f, at::forty + .1f, t);
  l.blade = {0, SKY - l.dent, .16f, .25f, 2.6f - 1.2f * (t - at::split), 0, 1};
  l.set();
  return l;
}
static Layer keen(float t) {
  Layer l;
  l.t = t;
  float in = ease(at::slips - .12f, at::slips + .78f, t);
  l.dent = .035f * ease(14.55f, at::slips, t) * (1 - ease(at::slips, at::slips + .1f, t)) + .004f;
  l.blade = {0, 1.02f - .57f * ease(13.9f, 14.75f, t) - .035f * ease(14.6f, at::slips, t) - 1.02f * in - .05f * ease(15.8f, 19.f, t), .006f, .25f, 1.9f - 1.6f * ease(14.2f, 15.4f, t), 1, 1};
  l.set();
  return l;
}

/** A drop of juice: it holds the light upside down, darkens at its rim, and keeps a small window. `u`, `v` run from -1 to 1. */
static void bead(float u, float v, float px, float blur, P3 tint, float alpha, const P3* seen, P3& c, float& al) {
  float r = std::sqrt(u * u + v * v), soft = px * 1.2f + blur;
  al = clamp01((1 - r) / soft + .5f * (blur < .01f)) * alpha;
  if (al <= 0) return;
  float k = std::min(r, 1.f), toL = u * LX + v * LY;
  float inner = .20f + .95f * std::pow(clamp01(.52f - .62f * toL), 1.6f);
  c = tint * (inner * (1 - .55f * k * k * k * k));
  if (seen) {  // large enough to look through: the room stands on its head in it, colored by the juice
    P3 through{seen->x * (.10f + .80f * tint.x), seen->y * (.10f + .80f * tint.y), seen->z * (.05f + .80f * tint.z)};
    c = lerp(c * .62f, through * 1.25f + tint * .10f, .62f * (1 - k * k * k)) * (1 - .45f * std::pow(k, 6.f));
  }
  float ring = std::pow(clamp01(-toL), 3.f) * bell((k - .80f) / .15f);
  c = c + tint * (1.5f * ring) + P3{.35f, .33f, .22f} * ring;
  float hx = u - .42f * LX - .08f, hy = v - .52f;
  float shine = std::exp(-(hx * hx + hy * hy) * 34);
  c = c + P3{2.6f, 2.3f, 1.7f} * shine;
}

struct Film {
  Canvas s, second;
  std::vector<float> under[3];  // the set without its drops, for the drops to bend
  Picture picture;
  float half;
  Film(int w, int h) : s(w, h), second(w, h), half(w * .5f) {}

  void keep(const Canvas& c) { under[0] = c.r; under[1] = c.g; under[2] = c.b; }
  void drop(Canvas& c, const View& v, float x, float y, float r, P3 tint, float alpha = 1, float blur = 0) {
    float cx = half + (x - v.x) * v.zoom * half, cy = c.h * .5f - (y - v.y) * v.zoom * half, pr = std::max(r * v.zoom * half, .8f);
    c.disc(cx, cy, pr * (1 + blur), 0, 0, 0, [&](float a, float b, float px, P3& col, float& al, float& add) {
      P3 seen;
      bool large = pr > 7;
      if (large) {
        float bend = .9f + 1.5f * (a * a + b * b);
        int x = std::clamp(int(cx - a * pr * bend), 0, c.w - 1), y = std::clamp(int(cy + b * pr * bend), 0, c.h - 1), q = y * c.w + x;
        seen = {std::min(under[0][q], 2.5f), std::min(under[1][q], 2.5f), std::min(under[2][q], 2.5f)};
      }
      bead(a * (1 + blur * .5f), b * (1 + blur * .5f), px, blur, tint, alpha, large ? &seen : nullptr, col, al);
      add = 0;
    });
  }
  /** A tube of juice along `line`, whose third number is its radius: dark at its walls, one long glint toward the window. */
  void thread(Canvas& c, const View& v, const std::vector<P3>& line, P3 tint) {
    std::vector<P3> q;
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f;
    for (auto& p : line) {
      P3 s_{half + (p.x - v.x) * v.zoom * half, c.h * .5f - (p.y - v.y) * v.zoom * half, std::max(p.z * v.zoom * half, .7f)};
      q.push_back(s_);
      x0 = std::min(x0, s_.x - s_.z - 2); x1 = std::max(x1, s_.x + s_.z + 2); y0 = std::min(y0, s_.y - s_.z - 2); y1 = std::max(y1, s_.y + s_.z + 2);
    }
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = std::max(0, int(y0)); y <= std::min(c.h - 1, int(y1)); ++y)
      for (int x = std::max(0, int(x0)); x <= std::min(c.w - 1, int(x1)); ++x) {
        float best = 9, side = 0, rad = 1;
        for (size_t i = 0; i + 1 < q.size(); ++i) {
          float dx = q[i + 1].x - q[i].x, dy = q[i + 1].y - q[i].y, ox = x + .5f - q[i].x, oy = y + .5f - q[i].y, h = clamp01((ox * dx + oy * dy) / std::max(1e-4f, dx * dx + dy * dy)), r = lerp(q[i].z, q[i + 1].z, h);
          float ex = ox - h * dx, ey = oy - h * dy, d = std::sqrt(ex * ex + ey * ey) / r;
          if (d < best) { best = d; side = (ex * LX - ey * LY) / r; rad = r; }
        }
        float al = clamp01((1 - best) * rad + .5f);
        if (al <= 0) continue;
        P3 col = tint * (.74f - .50f * side - .30f * best * best) + P3{1.3f, 1.2f, .7f} * bell((side - .45f) / .15f);
        if (rad > 3) {  // glass, not paint: what stands behind shows through the middle
          int behind = y * c.w + std::clamp(int(x - side * rad * 1.6f), 0, c.w - 1);
          P3 seen{std::min(under[0][behind], 2.f) * tint.x, std::min(under[1][behind], 2.f) * tint.y, std::min(under[2][behind], 2.f) * .12f};
          col = lerp(col, seen * 1.1f + tint * .16f + P3{1.3f, 1.2f, .7f} * bell((side - .45f) / .13f), .60f * (1 - best * best * best));
        }
        c.put(x, y, col, al, 0);
      }
  }
  void mote(Canvas& c, const View& v, float x, float y, float r, P3 col, float alpha) {
    float cx = half + (x - v.x) * v.zoom * half, cy = c.h * .5f - (y - v.y) * v.zoom * half;
    c.disc(cx, cy, std::max(r * v.zoom * half, 1.2f), 0, 0, 0, [&](float a, float b, float, P3& k, float& al, float& add) { float q = a * a + b * b; k = col; al = alpha * std::exp(-q * 3.2f) * clamp01((1 - q) * 4); add = 1; });
  }

  /** The dive is one push: the same number scales the board and, by the ratio of the two blades, the layer, so the steel never doubles. */
  static float push(float t) { return lerp(1.20f + .055f * std::min(t, 2.7f), .97f * .16f / .055f, ease(2.30f, 3.35f, t)); }
  static float nose(float t) { return lerp((crest(0) - .18f - .08f) * 1.33f, (SKY - .10f + .13f) * .97f, ease(2.30f, 3.2f, t)); }

  // ---- the layer from inside
  void inner(Canvas& c, const Layer& l, const View& v) {
    c.shade([&](V3, V3, F sx, F sy, F, V3& col, F& far) { col = inside(l, sx * F(1 / v.zoom) + F(v.x), sy * F(1 / v.zoom) + F(v.y)); far = F(1.f); });
    keep(c);
  }
  void floaters(Canvas& c, const View& v, float t) {
    for (int i = 0; i < 34; ++i) {
      float x = rnd(i, 1) * 3 - 1.5f + .06f * std::sin(t * .5f + i), y = .75f + std::fmod(rnd(i, 2) * 1.6f + t * (.02f + .03f * rnd(i, 3)), 1.6f);
      mote(c, v, x, y, .006f + .014f * rnd(i, 4) * rnd(i, 5), {1.4f, .75f, .32f}, .25f + .35f * std::sin(t * 1.4f + i * 2.f) * .5f + .2f);
    }
  }
  Spot crack(const Layer& l, float x) { return {x, l.roofAt(x) + .125f}; }

  void squeezeScene(Canvas& c, float t) {
    Layer l = dull(t);
    float into = ease(6.6f, 9.4f, t), out = ease(at::burst - .02f, at::burst + .6f, t), shut = t > at::burst ? std::exp(-(t - at::burst) * 5) : 0;
    float close = ease(8.0f, 9.6f, t);
    View v{.02f * std::sin(t * .6f) + (.06f * into + .32f * close) * (1 - .75f * out) + shut * .018f * std::sin(t * 61), -.13f + .10f * into + .20f * close * (1 - .2f * out) + shut * .02f * std::sin(t * 53), (.97f + .07f * ease(2.8f, 5.4f, t) + .10f * into + .42f * close * (1 - out) - .12f * out) * 1.f};
    if (t < 3.4f) { v.zoom = lerp(push(t) * .055f / .16f, v.zoom, ease(3.f, 3.4f, t)); v.y = lerp(l.blade.tip - nose(t) / v.zoom, v.y, ease(2.95f, 3.4f, t)); }
    inner(c, l, v);
    floaters(c, v, t);
    const P3 acid{1.15f, 1.55f, .10f};
    if (t > at::gives && t < at::burst + .3f) {
      Spot p = crack(l, .56f);
      float grow = std::pow(clamp01((t - at::gives - .15f) / (at::burst - at::gives - .15f)), 1.6f), gone = clamp01((t - at::burst) / .12f);
      float r = (.012f + .078f * grow) * ease(.50f, .58f, .17f + .60f * l.tear);
      drop(c, v, p.x + .003f * std::sin(t * 31) * grow, p.y + r * .55f, r * (1 + 1.4f * gone), acid, 1 - gone);
      for (int i = 0; i < 5; ++i) { float x = .27f + .11f * i + .02f * rnd(i, 9); if (std::abs(x - .56f) < .05f || l.tear * .58f + .17f < x) continue; Spot q = crack(l, x); drop(c, v, q.x, q.y + .008f, (.008f + .014f * rnd(i, 8)) * (.4f + .6f * grow), acid, 1 - gone); }
    }
    if (t > at::burst) spray(c, v, l, t);
  }
  void spray(Canvas& c, const View& v, const Layer& l, float t) {
    const P3 acid{1.10f, 1.50f, .09f}, pale{1.15f, 1.35f, .42f};
    struct Bit { float x, y, r, z, fog; P3 tint; };
    std::vector<Bit> bits;
    for (int jet = 0; jet < 13; ++jet) {
      float ox = .22f + .60f * (jet + .5f) / 13, a = 1.57f - (ox - .50f) * 2.1f + (rnd(jet, 1) - .5f) * .8f, speed = 1.5f + 2.1f * rnd(jet, 2), vz = -.25f + 1.15f * rnd(jet, 3);
      Spot o = crack(l, ox);
      for (int i = 0; i < 46; ++i) {
        float tau = t - at::burst - i * .0155f - .10f * rnd(jet, 4);
        if (tau <= .17f + .10f * rnd(jet * 97 + i, 12)) continue;
        float drag = 1.35f, go = (1 - std::exp(-drag * tau)) / drag, wild = tau * tau * .9f;
        float x = o.x + std::cos(a) * speed * go + (rnd(jet * 97 + i, 5) - .5f) * wild, y = o.y + std::sin(a) * speed * go - .42f * tau * tau + (rnd(jet * 97 + i, 6) - .5f) * wild;
        float z = 1 / std::max(.10f, 1 - vz * tau * (.8f + .4f * rnd(jet * 97 + i, 7)));
        float r = (.013f + .020f * rnd(jet, 8)) * (.35f + 1.25f * std::pow(rnd(jet * 97 + i, 9), 2.f)) * (.75f + .5f * clamp01(tau * 2));
        bits.push_back({o.x + (x - o.x) * z, o.y + (y - o.y) * z, r * z, z, clamp01((z - 2.2f) / 5) * .8f, lerp(acid, pale, rnd(jet * 97 + i, 10) * .6f)});
      }
    }
    for (int i = 0; i < 260; ++i) {
      float tau = t - at::burst - .5f * rnd(i, 21);
      if (tau <= 0) continue;
      float ox = .2f + .62f * rnd(i, 22), a = 1.57f + (rnd(i, 23) - .5f) * 2.7f, speed = .9f + 2.8f * rnd(i, 24), go = (1 - std::exp(-2.4f * tau)) / 2.4f;
      Spot o = crack(l, ox);
      bits.push_back({o.x + std::cos(a) * speed * go, o.y + std::sin(a) * speed * go - .12f * tau * tau, .003f + .008f * rnd(i, 25) * rnd(i, 26), .9f, 0, pale});
    }
    for (int jet = 0; jet < 13; ++jet) {  // close to the skin each jet is still one thread, swelling where it will break
      float age = t - at::burst - .10f * rnd(jet, 4), thin = clamp01(1.15f - age * 1.05f);
      if (age <= 0 || thin <= 0) continue;
      float ox = .22f + .60f * (jet + .5f) / 13, a = 1.57f - (ox - .50f) * 2.1f + (rnd(jet, 1) - .5f) * .8f, speed = 1.5f + 2.1f * rnd(jet, 2);
      Spot o = crack(l, ox);
      std::vector<P3> line;
      for (int i = 0; i <= 26; ++i) {
        float u = i / 26.f, tau = std::min(age, .30f) * u, go = (1 - std::exp(-1.35f * tau)) / 1.35f;
        line.push_back({o.x + std::cos(a) * speed * go, o.y - .012f + std::sin(a) * speed * go - .42f * tau * tau, (.0125f * thin * (1 - .62f * u) + .0025f) * (1 + .45f * u * std::sin(i * .75f - t * 26) + 1.5f * std::exp(-u * 14) + 1.2f * bell((u - .97f) / .045f))});
      }
      thread(c, v, line, acid);
    }
    std::sort(bits.begin(), bits.end(), [](const Bit& a, const Bit& b) { return a.z < b.z; });
    for (auto& b : bits) drop(c, v, b.x, b.y, b.r, b.tint, b.fog > 0 ? 1 - b.fog * .45f : 1, b.fog);
    float close = clamp01((t - 10.55f) / (at::air - 10.55f));
    if (close > 0) { Spot o = crack(l, .5f); float e = close * close * close; drop(c, v, lerp(o.x, v.x, std::sqrt(close)), lerp(o.y, v.y, std::sqrt(close)), .02f + 2.7f * e / v.zoom, acid, 1, .02f + .12f * e); }
  }

  void sharpScene(Canvas& c, float t) {
    Layer l = keen(t);
    View v{.03f * std::sin(t * .6f), -.13f, 1.04f + .05f * ease(14.5f, 16.5f, t)};
    inner(c, l, v);
    floaters(c, v, t);
  }

  /** Dull on the left, sharp on the right, and exactly forty drops against one. */
  void compare(Canvas& c, float t) {
    float wipe = ease(at::split, at::split + .50f, t), line = -1.02f + 1.02f * wipe, zoom = .64f;
    Layer a = dullHeld(t), b = keen(t);
    float zb = lerp(1.09f, zoom, wipe), cxb = lerp(0.f, .5f, wipe), lift = lerp(-.13f, -.02f, wipe), cxa = line - .5f;
    View va{-cxa / zoom, -.02f, zoom}, vb{-cxb / zb, lift, zb};
    c.shade([&](V3, V3, F sx, F sy, F, V3& col, F& far) {
      M left = sx < F(line);
      V3 p, q;
      if (left) p = inside(a, sx * F(1 / va.zoom) + F(va.x), sy * F(1 / va.zoom) + F(va.y));
      if (left != 0xffff) q = inside(b, sx * F(1 / vb.zoom) + F(vb.x), sy * F(1 / vb.zoom) + F(vb.y));
      col = left == 0xffff ? p : left ? sel(left, p, q) : q;
      F d = vabs(sx - F(line));
      col = mix(col, V3{.03f, .015f, .04f}, smooth(F(.013f), F(.010f), d));
      col += V3{1.5f, 1.1f, .6f} * vexp(-sq(d * F(300.f))) * F(.8f);
      far = F(1.f);
    });
    keep(c);
    const View flat{0, 0, 1};
    const P3 acid{1.15f, 1.55f, .10f};
    auto leap = [&](float x0, float y0, float x1, float y1, float r, float when, int seed) {
      float tau = (t - when) / .55f;
      if (tau <= 0) return;
      float k = 1 - std::exp(-tau * 5.2f) * std::cos(tau * 6.2f), arc = std::sin(clamp01(tau) * 3.14159f) * .10f;
      float x = lerp(x0, x1, k) + .006f * std::sin(t * 1.7f + seed), y = lerp(y0, y1, k) + arc + .009f * std::sin(t * 2.1f + seed * 1.7f);
      drop(c, flat, x, y, r * clamp01(tau * 4), acid);
    };
    // forty places: five across and eight up, each a little out of line, never touching
    for (int i = 0; i < 40; ++i) {
      int col = i % 5, row = i / 5;
      float x = -.875f + .1875f * col + (row & 1 ? .047f : -.047f) + (rnd(i, 31) - .5f) * .016f, y = .445f + .119f * row + (rnd(i, 32) - .5f) * .016f;
      leap(-.5f + .11f + .22f * rnd(i, 33), .30f, x, y, .040f + .007f * rnd(i, 34), at::forty + .32f * rnd(i, 35), i);
    }
    leap(.5f + .03f, .30f, .5f + .235f, .62f, .050f, at::forty + .14f, 77);
  }

  // ---- the board outside
  void outer(Canvas& c, const Kitchen& k, const View& v) {
    c.shade([&](V3, V3, F sx, F sy, F, V3& col, F& far) { col = outdoors(k, v, sx * F(1 / v.zoom) + F(v.x), sy * F(1 / v.zoom) + F(v.y)); far = F(1.f); });
    keep(c);
  }
  void dust(Canvas& c, const View& v, float t, float much) {
    const View flat{0, 0, 1};
    for (int i = 0; i < 84; ++i) {
      float deep = .4f + .6f * rnd(i, 41), x = std::fmod(rnd(i, 42) * 2.6f + 40 + t * (.020f + .03f * rnd(i, 43)) - v.x * v.zoom * deep * .6f, 2.6f) - 1.3f;
      float y = -.55f + 2.2f * rnd(i, 44) + .05f * std::sin(t * .7f + i * 1.3f) - .02f * t * rnd(i, 45);
      float tw = .5f + .5f * std::sin(t * (1 + rnd(i, 46)) + i), r = .004f + .009f * rnd(i, 47) * rnd(i, 48);
      mote(c, flat, x, y, i % 14 == 0 ? .035f + .03f * rnd(i, 49) : r, {1.5f, .78f, .32f}, (i % 14 == 0 ? .10f : .30f + .55f * tw) * much);
    }
  }
  static float env(const Kitchen& k, float x) {
    float ax = std::abs(x);
    return k.dent * std::exp(-(std::sqrt(x * x + .0064f) - .08f) / .23f) - k.dent * .24f * bell((ax - .38f) * 5) + k.shake * std::sin(k.t * 47 + x * 11) * bell((ax - .35f) * 4);
  }
  static float crest(float x) { return BASE + HIGH * std::sqrt(std::max(0.f, 1 - x * x / (WIDE * WIDE))); }
  void sweat(Canvas& c, const Kitchen& k, const View& v) {
    for (int i = 0; i < 26; ++i) {
      float a = .25f + 2.7f * rnd(i, 51), r = .34f + .60f * rnd(i, 52), x = WIDE * r * std::cos(a), y = BASE + HIGH * r * std::sin(a);
      y -= env(k, x) * std::exp(-std::max(0.f, crest(x) - y) / .34f);
      drop(c, v, x, y, .005f + .013f * rnd(i, 53) * rnd(i, 54), {.95f, .86f, .62f}, .8f);
    }
  }

  Kitchen blunt(float t) {
    Kitchen k;
    k.t = t;
    k.dent = t < 5 ? .085f + .097f * ease(-.35f, 1.9f, t) : .185f + .012f * ease(11, 13.5f, t);
    k.shake = t < 5 ? .0045f * ease(.7f, 1.6f, t) : .001f;
    k.sour = t < 5 ? .55f * ease(.6f, 2.2f, t) : .9f;
    k.blade = {0, crest(0) - k.dent, .055f, .25f, t < 5 ? 2.6f - 1.25f * t : 1.5f, 0, .5f};
    return k;
  }
  void hook(Canvas& c, float t) {
    Kitchen k = blunt(t);
    float in = ease(at::dive - .1f, 2.8f, t);
    View v{.02f * (1 - in), 0, push(t)};
    v.y = lerp(.03f + .02f * t, k.blade.tip - nose(t) / v.zoom, ease(2.0f, 2.55f, t));
    outer(c, k, v);
    sweat(c, k, v);
    float roll = clamp01((t - .15f) / 1.75f), x = .13f + .80f * roll * roll * (1.2f - .2f * roll), sl = (crest(x + .01f) - env(k, x + .01f) - crest(x) + env(k, x)) / .01f, n = 1 / std::sqrt(1 + sl * sl), r = .030f + .008f * std::sin(t * 9) * (1 - roll);
    drop(c, v, x - sl * n * r * .8f, crest(x) - env(k, x) + n * r * .8f, r, {1.25f, 1.02f, .55f});
    dust(c, v, t, 1 - in);
  }
  void smoke(Canvas& c, float t) {
    Kitchen k = blunt(t);
    k.mist = t - at::burst - .75f;
    View v{.03f, .28f + .05f * ease(11.2f, 13.5f, t), 1.10f - .05f * ease(11.2f, 13.4f, t)};
    outer(c, k, v);
    sweat(c, k, v);
    for (int i = 0; i < 1100; ++i) {
      float tau = t - at::air + .55f - 1.7f * rnd(i, 61) * rnd(i, 62);
      if (tau <= 0) continue;
      float side = rnd(i, 63) < .5f ? -1.f : 1.f, a = 1.57f - side * (.25f + .95f * rnd(i, 64)), speed = 1.6f + 3.4f * rnd(i, 65), go = (1 - std::exp(-3.4f * tau)) / 3.4f;
      float x = side * .09f + std::cos(a) * speed * go, y = .17f + std::sin(a) * speed * go + .16f * tau - .05f * tau * tau * rnd(i, 66);
      x += .10f * std::sin(y * 4 + t * 1.2f + i) * clamp01(tau) + .10f * tau * (rnd(i, 67) - .3f);
      float near = rnd(i, 68), lit = .55f + .45f * std::sin(t * 3 + i * 2.1f);
      float r = .0022f + .010f * std::pow(near, 6.f);
      drop(c, v, x, y, r, P3{1.35f, 1.75f, .16f} * (.6f + .6f * lit), .92f);
      if (near > .80f) mote(c, v, x, y, r * 4.f, {.55f, .75f, .05f}, .22f * lit);
    }
    dust(c, v, t, .8f);
    float leave = clamp01((t - at::air) / .16f);
    if (leave < 1) drop(c, v, v.x, v.y, 2.6f / v.zoom, {1.15f, 1.55f, .10f}, (1 - leave) * .9f, .12f);
    float come = clamp01((t - at::cry + .42f) / .42f);
    if (come > 0 && come < 1) drop(c, v, lerp(.35f, .20f, come), lerp(.9f, .62f, come), .012f + .26f * come * come * come, {1.15f, 1.55f, .10f}, 1, .04f * come);
  }
  void hone(Canvas& c, float t) {
    Kitchen k;
    k.t = t; k.stone = true; k.sunX = 1.6f; k.sunY = .52f;
    float s = clamp01((t - at::stroke) / .78f), e = s * s * (3 - 2 * s);
    k.knife = -.02f - .74f * e + .05f * (1 - ease(at::stroke - .2f, at::stroke, t));
    k.glint = 1.95f - 1.95f * ease(at::stroke + .30f, at::stroke + .98f, t);
    k.flare = .8f * bell((t - at::stroke - .80f) / .13f);
    View v{STONE + .06f - .16f * e, -.02f, 1.20f + .05f * ease(19.1f, 20.5f, t)};
    outer(c, k, v);
    float u = k.glint, bx = STONE + k.knife + u * .997f + .026f * clamp01(1 - u / .85f), by = -.374f - .010f * u + .34f * clamp01(1 - u / .85f) * clamp01(1 - u / .85f) * .95f;
    const View vv = v;
    float cx = half + (bx - vv.x) * vv.zoom * half, cy = c.h * .5f - (by - vv.y) * vv.zoom * half, power = clamp01(u * 5) * .35f + 1.0f * bell((t - at::stroke - .80f) / .14f);
    c.disc(cx, cy, half * .62f, 0, .22f, 0, [&](float a, float b, float, P3& col, float& al, float& add) {
      float star = std::exp(-std::abs(a) * 9 - b * b * 9000) + std::exp(-std::abs(b) * 11 - a * a * 9000) + .5f * std::exp(-(a * a + b * b) * 900);
      col = {2.4f, 2.7f, 3.f}; al = clamp01(star * power * clamp01((1 - a * a - b * b) * 3)); add = 1;
    });
    dust(c, v, t, .9f);
  }
  void rest(Canvas& c, float t) {
    Kitchen k;
    k.t = t;
    float down = ease(at::slow + .04f, at::slow + .84f, t), up = ease(at::slow + .90f, at::blanket + .20f, t);
    k.blade = {0, .62f - 1.235f * down + 2.7f * up, .003f, .25f, 1.7f - 2.2f * down, 1, .5f};
    k.cut = .62f - 1.235f * ease(at::slow + .04f, at::slow + .84f, std::min(t, at::slow + .90f));
    if (up >= .999f) k.blade.tip = 9;
    k.peel = t < at::blanket ? -1 : ease(at::blanket, at::blanket + 1.0f, t) + .05f * std::sin((t - at::blanket - .9f) * 7) * std::exp(-(t - at::blanket - .9f) * 3) * (t > at::blanket + .9f);
    float b = t - at::sleep;
    k.breath = 1 - .030f * bell((t - at::blanket - .35f) / .2f) + (b > 0 ? .050f * std::pow(std::sin(std::min(b, 40.f) * 3.14159f / 1.75f), 2.f) * ease(0, .5f, b) : 0);
    float go = ease(at::leave, 25.45f, t), last = ease(23.6f, 26.4f, t), creep = clamp01((t - 25.5f) / 4.1f);
    k.dusk = ease(22.5f, 26.5f, t);
    k.reach = .40f + .66f * ease(23.2f, 26.3f, t) + .08f * creep;
    k.carrot = true;
    float tip = clamp01((t - at::lean) / .75f);
    k.lean = -.045f + .012f * std::sin(t * 1.1f) + (tip > 0 ? .175f * (1 - std::exp(-tip * 5) * std::cos(tip * 7)) : 0);
    k.swell = 1 + .05f * ease(at::lean, at::lean + .8f, t);
    paintCarrot(t);
    k.picture = &picture;
    View v{lerp(.0f, CARROT - .37f, go) + .03f * creep, lerp(lerp(.06f, -.10f, ease(21.5f, 23.3f, t)), -.13f - .02f * creep, last), lerp(lerp(1.02f, 1.10f, ease(20.5f, 23.3f, t)), 1.17f + .08f * creep, last)};
    outer(c, k, v);
    dust(c, v, t, 1);
  }
  void paintCarrot(float t) {
    picture.clear();
    Picture& p = picture;
    const float tall = .385f;
    for (int i = 0; i < 11; ++i) {  // the crown: fronds that droop outward, each with its feathers
      int n = (i * 7) % 11;
      float f = (n - 5) / 5.f, a = 1.57f - f * .95f + (rnd(n, 81) - .5f) * .2f, len = (.44f - .13f * std::abs(f)) * (.85f + .3f * rnd(n, 82)), sway = .055f * std::sin(t * 1.5f + n * 1.9f) + .035f * std::sin(t * 3.7f + n) + .10f * bell((t - 25.35f) / .22f) * std::sin(t * 24 + n) + .12f * bell((t - at::lean - .28f) / .25f);
      P3 at0{f * .030f, tall - .012f, 0};
      float back = rnd(n, 83);
      P3 dark = lerp(P3{.012f, .045f, .030f}, P3{.030f, .10f, .035f}, back), rim = lerp(P3{.16f, .30f, .045f}, P3{.42f, .56f, .08f}, back);
      const int seg = 11;
      for (int s = 0; s < seg; ++s) {
        float u = (s + 1.f) / seg, an = a - f * .85f * u * u + sway * (.3f + u);
        P3 q = at0 + P3{std::cos(an), std::sin(an), 0} * (len / seg);
        p.stroke(at0, q, .0062f * (1.15f - u), .0062f * (1.05f - u), dark, rim);
        if (s > 2)
          for (float side : {-1.f, 1.f}) {
            float b = an + side * (.95f - .35f * u + .5f * (rnd(n * 20 + s, 87) - .5f)), l = (.074f * std::sin(u * 2.75f) + .012f) * (.55f + .8f * rnd(n * 20 + s + int(side) * 7, 84));
            P3 e = q + P3{std::cos(b), std::sin(b), 0} * l;
            p.stroke(q, e, .0045f, .0016f, dark, rim);
            for (int m = 1; m <= 3; ++m)
              for (float o : {-1.f, 1.f}) { P3 w = lerp(q, e, m * .30f); float g = b + o * .75f; p.stroke(w, w + P3{std::cos(g), std::sin(g), 0} * (l * (.46f - .09f * m)), .0050f, .0018f, dark, rim); }
          }
        at0 = q;
      }
    }
#pragma omp parallel for
    for (int j = 0; j < Picture::H; ++j)
      for (int i = 0; i < Picture::W; ++i) {
        float x = (i + .5f) / Picture::W * 2 * Picture::X - Picture::X, y = (j + .5f) / Picture::H * (Picture::TOP - Picture::LOW) + Picture::LOW, u = y / tall;
        if (u < -.01f || u > 1.02f) continue;
        u = clamp01(u);
        float rad = .020f + .080f * std::pow(u, .80f) + .0016f * std::sin(u * 41 + 1) * u;
        if (u > .84f) rad *= std::sqrt(std::max(0.f, 1 - std::pow((u - .84f) / .165f, 2.4f)));
        if (u < .10f) rad *= std::sqrt(std::max(0.f, 1 - std::pow((.10f - u) / .10f, 2.f)));
        float mid = .012f * std::sin(u * 4.4f), s = (x - mid) / std::max(rad, 1e-4f), al = clamp01((rad - std::abs(x - mid)) * 900 + .5f);
        if (al <= 0) continue;
        float nz = std::sqrt(std::max(0.f, 1 - s * s)), row = u * 21 + .35f * std::sin(s * 2), cell = std::floor(row), fr = row - cell, from = rnd(int(cell), 85) * 1.6f - 1.1f, run = .35f + .7f * rnd(int(cell), 86);
        float groove = bell((fr - .5f) / .13f) * clamp01((s - from) * 9) * clamp01((from + run - s) * 9);
        float lit = clamp01(.10f + .75f * s + .28f * nz), rim = std::pow(clamp01(s), 5.f), cool = std::pow(clamp01(-s), 3.f);
        P3 base = lerp(P3{.92f, .165f, .012f}, P3{.98f, .265f, .026f}, u);
        base = base * (1 - .5f * groove);
        P3 k = P3{base.x * (.20f + .78f * lit), base.y * (.10f + .74f * lit), base.z * (.4f + .6f * lit) + .035f * (1 - lit)};
        k = k + P3{1.7f, .66f, .13f} * (rim * .70f) + P3{.07f, .05f, .22f} * (cool * .35f) + P3{.8f, .5f, .25f} * (bell((s - .42f) / .13f) * .35f * (.4f + .6f * bell((u - .72f) / .2f)));
        k = k * (.55f + .45f * clamp01(u * 5));
        int q = j * Picture::W + i;
        p.r[q] = lerp(p.r[q], k.x, al); p.g[q] = lerp(p.g[q], k.y, al); p.b[q] = lerp(p.b[q], k.z, al); p.a[q] = std::max(p.a[q], al);
      }
    p.soften();
  }

  // ---- tears
  void tears(float t) {
    float wet = ease(at::cry, at::cry + .22f, t) * (1 - ease(13.95f, 14.85f, t));
    if (wet <= 0) return;
    const int k = 4, w = s.w, h = s.h, bw = w / k, bh = h / k;
    std::vector<float> a(bw * bh * 3), tmp(bw * bh * 3);
#pragma omp parallel for
    for (int y = 0; y < bh; ++y)
      for (int x = 0; x < bw; ++x) {
        float c[3] = {0, 0, 0};
        for (int j = 0; j < k; ++j) for (int i = 0; i < k; ++i) { int q = (y * k + j) * w + x * k + i; c[0] += s.r[q]; c[1] += s.g[q]; c[2] += s.b[q]; }
        for (int q = 0; q < 3; ++q) a[(y * bw + x) * 3 + q] = c[q] / (k * k);
      }
    for (int i = 0; i < 2; ++i) Canvas::blur(a, tmp, bw, bh, std::max(1, int(.028f * bw)));
    std::vector<float> r = s.r, g = s.g, b = s.b;
    float ring = (t - at::cry) * 2.4f, ringA = std::exp(-(t - at::cry) * 4.5f) * .16f;
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; ++y)
      for (int x = 0; x < w; ++x) {
        float u = (x + .5f - half) / half, v = (h * .5f - y - .5f) / half, dx = 0, dy = 0, clear = 0, shine = 0;
        dx += wet * (.040f * std::sin(v * 4.1f + t * 5.2f) + .018f * std::sin(v * 9.7f - t * 7 + u * 3));
        dy += wet * (.055f * std::sin(u * 3.7f + t * 4.4f) + .020f * std::sin(u * 8.3f + v * 5 + t * 6));
        float ex = u - .20f, ey = v - .36f, d = std::sqrt(ex * ex + ey * ey) + 1e-4f, wave = std::exp(-std::pow((d - ring) * 9, 2.f)) * ringA;
        dx += ex / d * wave; dy += ey / d * wave;
        for (int n = 0; n < 2; ++n) {
          float sx = (n ? .43f : -.41f) + .050f * std::sin(v * 3.1f + n * 2) + .018f * std::sin(v * 8 + n), start = 13.10f + .16f * n;
          float head = .95f - 3.1f * std::pow(clamp01((t - start) / 1.15f), 1.5f), tail = 1.95f - 4.2f * std::pow(clamp01((t - 13.75f - .1f * n) / 1.0f), 1.5f);
          float wide = .105f + .022f * std::sin(v * 5 + n * 3 + t * 2) + .055f * bell((v - head - .10f) / .16f);
          if (v < head) wide *= std::sqrt(std::max(0.f, 1 - std::pow((head - v) / .17f, 2.f)));
          if (v < head - .17f) wide = 0;
          if (v > tail) wide *= clamp01(1 - (v - tail) / .5f);
          if (wide < .004f) continue;
          float q = (u - sx) / wide;
          if (std::abs(q) >= 1) continue;
          float body = clamp01((1 - std::abs(q)) * 9);
          dx += -q * .30f * body * (.4f + .6f * q * q); dy += .10f * body * (1 - q * q);
          clear = std::max(clear, body);
          shine += bell((q - .62f) / .10f) * .55f * body + bell((q + .80f) / .10f) * .12f;
          shine -= .10f * bell((std::abs(q) - .95f) / .06f);
        }
        float px = x + dx * half, py = y - dy * half, soft = wet * (.90f - .62f * clear);
        auto fetch = [&](const std::vector<float>& m) { float cx = std::clamp(px, 0.f, w - 1.01f), cy = std::clamp(py, 0.f, h - 1.01f); int ix = int(cx), iy = int(cy); float fx = cx - ix, fy = cy - iy; int q = iy * w + ix; return lerp(lerp(m[q], m[q + 1], fx), lerp(m[q + w], m[q + w + 1], fx), fy); };
        auto blurred = [&](int q) { float cx = std::clamp(px / k - .5f, 0.f, bw - 1.01f), cy = std::clamp(py / k - .5f, 0.f, bh - 1.01f); int ix = int(cx), iy = int(cy); float fx = cx - ix, fy = cy - iy; int o = (iy * bw + ix) * 3 + q; return lerp(lerp(a[o], a[o + 3], fx), lerp(a[o + bw * 3], a[o + bw * 3 + 3], fx), fy); };
        int at_ = y * w + x;
        s.r[at_] = std::max(0.f, lerp(fetch(r), blurred(0), soft) + shine * 1.0f); s.g[at_] = std::max(0.f, lerp(fetch(g), blurred(1), soft) + shine * .95f); s.b[at_] = std::max(0.f, lerp(fetch(b), blurred(2), soft) + shine * .75f);
      }
  }

  void blend(float a) {
#pragma omp parallel for
    for (int i = 0; i < s.w * s.h; ++i) { s.r[i] = lerp(s.r[i], second.r[i], a); s.g[i] = lerp(s.g[i], second.g[i], a); s.b[i] = lerp(s.b[i], second.b[i], a); }
  }
  void frame(float t, std::vector<uint8_t>& out) {
    if (t < 2.58f) hook(s, t);
    else if (t < 2.84f) { hook(s, t); squeezeScene(second, t); blend(ease(2.58f, 2.84f, t)); }
    else if (t < at::air) squeezeScene(s, t);
    else if (t < at::turn - .12f) smoke(s, t);
    else if (t < at::turn + .16f) { smoke(s, t); sharpScene(second, t); blend(ease(at::turn - .12f, at::turn + .16f, t)); }
    else if (t < at::split) sharpScene(s, t);
    else if (t < at::stone) compare(s, t);
    else if (t < at::slow) hone(s, t);
    else rest(s, t);
    if (t >= at::cry && t < 14.9f) tears(t);
    s.develop(out, .92f, .62f, int(t * 30 + .5f));
  }
};

int main(int n, char** v) {
  if (n < 5) return 1;
  int w = std::atoi(v[2]) / 8 * 8, h = w * 16 / 9 / 4 * 4;
  Film film(w, h);
  std::vector<uint8_t> out;
  if (!std::strcmp(v[1], "still")) {
    std::vector<float> times;
    for (char* p = std::strtok(v[3], ","); p; p = std::strtok(nullptr, ",")) times.push_back(std::atof(p));
    int cols = std::min<int>(times.size(), n > 5 ? std::atoi(v[5]) : 6), rows = (int(times.size()) + cols - 1) / cols;
    std::vector<uint8_t> sheet(size_t(w) * cols * h * rows * 3);
    for (size_t i = 0; i < times.size(); ++i) {
      film.frame(times[i], out);
      for (int y = 0; y < h; ++y) std::memcpy(&sheet[((i / cols * h + y) * size_t(w) * cols + i % cols * w) * 3], &out[size_t(y) * w * 3], w * 3);
    }
    FILE* f = std::fopen(v[4], "wb");
    std::fprintf(f, "P6\n%d %d\n255\n", w * cols, h * rows);
    std::fwrite(sheet.data(), 1, sheet.size(), f);
    std::fclose(f);
    return 0;
  }
  int first = int(std::atof(v[3]) * 30 + .5f), last = int(std::atof(v[4]) * 30 + .5f), step = n > 5 ? std::atoi(v[5]) : 1;
  for (int i = first; i < last; i += step) { film.frame(i / 30.f, out); std::fwrite(out.data(), 1, out.size(), stdout); }
}
