/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/**
 * "One of your nostrils is on a break": every frame of the film, from its time alone.
 *
 *     g++ -std=c++20 -O3 -march=native -ffast-math -fopenmp film.cpp -o film        (needs AVX-512)
 *     ./film 864 1536 0 882 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 864x1536 -r 30 -i - -vf scale=1080:1920:flags=lanczos,format=yuv420p -crf 14 picture.mp4
 *     ./film 432 768 at 0,1.5,4.9 > sheet.ppm
 *
 * The camera and what the two sets do are written as eased functions of the second; the voice's times are in film.json.
 */
#include <cstdlib>
#include <cstring>
#include <string>
#include "frame.h"
#include "head.h"
#include "nose.h"

constexpr float END = 29.4f;
const P3 ICE{.26f, .72f, .98f}, MINT{.10f, .95f, .38f}, ANISE{.42f, .16f, 1.15f};
constexpr float PI = 3.14159265f;

/** Goes from 0 to 1 past its goal and settles, like something soft that arrives. */
float land(float a, float b, float t) {
  float x = clamp01((t - a) / (b - a)), e = ease(a, b, t);
  return e + std::sin(x * PI * 2.6f) * std::exp(-x * 3.4f) * x * .22f * (x < 1 ? 1.f : 0.f);
}
/** Up over `up` seconds from `a`, and down again until `b`. */
float pulse(float a, float b, float up, float t) { return ease(a, a + up, t) * (1 - ease(b - up, b, t)); }

/** A point that is fixed to the head, in the room. */
P3 onHead(const Head& h, P3 p) {
  float c = std::cos(h.tilt), s = std::sin(h.tilt), y = p.y + .9f, z = p.z + .2f;
  return {p.x, y * c - z * s - .9f, y * s + z * c - .2f};
}

/**
 * How one stream of air or scent looks. `funnel` is how much of its width is left where it enters a nostril, `dark` the place on
 * its path from which it fades into the dark in there, `dusk` how long that takes, `head` and `tail` how long its two ends take to fade, and `room` the
 * part of its width that the passage leaves it at each place. `pinch` is the stretch of the path over which it narrows, `rest` how much of
 * its turning it has lost at its far end, `pale` how white its highlights are (over a bright window they would only be haze), and
 * `full` how much of the picture behind the band covers between its strands. `veil` 1 draws it as light under skin instead: no strands and no edge.
 */
struct Look {
  P3 tint;
  float width = .05f, alpha = 1, speed = 1.6f, twist = 2.5f, glow = .32f, soft = .05f;
  P3 tint2{-1, 0, 0};
  float funnel = 1, dark = 2, dusk = .09f, head = .16f, tail = .12f, pinch[2] = {.42f, .80f}, rest = 0, pale = 1, full = 0, veil = 0;
  std::function<float(float)> room;
};

/**
 * A stream along `path(k)`, k from 0 to 1, drawn as a turning band with fine strands that run along it.
 * `from` and `to` are the part of the path that is there now.
 */
template <class P> void stream(Canvas& c, const P& path, const Look& l, float t, float from, float to, int seed) {
  const int n = 72;
  std::vector<Canvas::Knot> knots;
  float run = 0;
  P3 last = path(0), s{0, 0, 0};
  for (int i = 0; i <= n; ++i) {
    float k = float(i) / n;
    P3 p = path(k), q = path(std::min(1.f, k + .01f)), o = path(std::max(0.f, k - .01f));
    run += len(p - last); last = p;
    P3 tan = unit(q - o);
    // the band's own side is carried along the path, so it never spins where the path runs away from the lens
    s = i ? unit(s - tan * dot(s, tan)) : unit(cross(tan, unit(c.cam.at - p)));
    P3 up = cross(s, tan);
    float tw = l.twist * .55f * std::sin(run * 1.3f + seed * 1.7f + t * .9f) * (1 - l.rest * ease(.25f, .80f, k));
    float a = ease(from - .001f, from + l.head, k) * (1 - ease(to - l.tail, to + .001f, k)) * (1 - ease(l.dark, l.dark + l.dusk, k)) * l.alpha;
    float close = dot(p - c.cam.at, c.cam.ahead);
    float along = dot(tan, unit(c.cam.at - p));
    a *= ease(.12f, .7f, close) * lerp(.22f, 1.f, std::sqrt(std::max(0.f, 1 - along * along)));
    knots.push_back({p, (s * std::cos(tw) + up * std::sin(tw)) * (l.width * lerp(1.f, l.funnel, ease(l.pinch[0], l.pinch[1], k)) * (l.room ? l.room(k) : 1.f)), run, a});
  }
  c.under = l.veil > 0;
  c.band(knots, l.soft, [&](float u, float v, P3& col, float& al, float& add) {
    float e = std::abs(v), sway = std::sin(u * 5.f - t * l.speed * 3 + seed) * .35f;
    float strand = .5f + .5f * std::sin(v * 11.f + sway * 4 + seed * 2.1f), fine = .5f + .5f * std::sin(v * 27.f - sway * 6);
    float move = .5f + .5f * std::sin(u * 9.f - t * l.speed * 9 + v * 2.2f + seed * 1.3f);
    float rim = std::pow(e, 7.f) * (1 - ease(.93f, 1.f, e));
    float body = (.07f + .26f * strand * strand * (.25f + .75f * move) + .10f * fine * move) * (1 - ease(.80f, 1.f, e)) + rim * .42f;
    body += l.full * (1 - ease(.55f, 1.f, e));
    if (l.veil > 0) body = lerp(body, bell(v * 2.1f) * (1 - ease(.75f, 1.f, e)) * (.50f + .12f * move), l.veil);
    al = body * 1.25f; add = l.glow;
    col = l.tint;
    if (l.tint2.x >= 0) col = lerp(l.tint, l.tint2, ease(.38f, .62f, .5f + .5f * std::sin(v * 5 + u * 6 - t * l.speed * 2.2f)));
    col = lerp(col, {.95f, 1.12f, 1.18f}, (rim * .42f + strand * strand * move * .30f) * l.pale * (1 - l.veil));
  });
  c.under = false;
}

/** A cubic through four guides. */
P3 bez(P3 a, P3 b, P3 c, P3 d, float k) { float m = 1 - k; return a * (m * m * m) + b * (3 * m * m * k) + c * (3 * m * k * k) + d * (k * k * k); }

// ------------------------------------------------------------------ small things that float

/** A grain of pollen: a golden ball with blunt spikes. */
void pollen(Canvas& c, P3 p, float rad, float turn, float alpha = 1) {
  c.sprite(p, rad, turn, rad * .8f, [&](float u, float v, float px, P3& col, float& al, float&) {
    float r = std::hypot(u, v), a = std::atan2(v, u), edge = .80f + .13f * std::pow(.5f + .5f * std::cos(a * 11), 2.f);
    al = (1 - ease(edge - 2 * px, edge, r)) * alpha;
    if (al <= 0) return;
    float z = std::sqrt(std::max(0.f, 1 - r * r / (edge * edge)));
    float dots = std::pow(.5f + .5f * std::cos(std::asin(clamp01(r)) * std::cos(a) * 13) * std::cos(std::asin(clamp01(r)) * std::sin(a) * 13), 3.f);
    float ct = std::cos(turn), st = std::sin(turn), lx = u * ct - v * st, ly = u * st + v * ct;
    float light = clamp01(-.35f * lx + .62f * ly + .55f * z), rim = std::pow(1 - z, 3.f);
    col = P3{1.05f, .56f, .10f} * (.18f + .95f * light) + P3{1.f, .75f, .30f} * (dots * light * .5f) + P3{1.4f, .5f, .15f} * (rim * .35f);
  });
}
/** A red cell: a soft disc with a dent, seen at an angle. */
void cell(Canvas& c, P3 p, float rad, float turn, float lean, float alpha) {
  c.sprite(p, rad, turn, 0, [&](float u, float v, float px, P3& col, float& al, float&) {
    float y = v / lean, r = std::hypot(u, y);
    al = (1 - ease(.92f - 3 * px, .92f, r)) * alpha;
    if (al <= 0) return;
    float slope = std::cos(r * 4.6f) * (r < .92f ? 1.f : 0.f), up = clamp01(.55f + .45f * (y * .8f - u * .4f) * -slope);
    float dent = bell(r * 2.1f), rim = std::pow(r / .92f, 6.f);
    col = P3{1.05f, .075f, .055f} * (.30f + .85f * up) * (1 - .45f * dent) + P3{1.5f, .42f, .26f} * (rim * .55f) + P3{1.f, .8f, .7f} * (bell((r - .62f) * 9) * std::pow(up, 5.f) * .75f);
  });
}
/** A star of aniseed: eight boat-shaped points around a dot, violet and lit from inside. */
void star(Canvas& c, P3 p, float rad, float turn, float alpha, float soft) {
  c.sprite(p, rad, turn, soft, [&](float u, float v, float px, P3& col, float& al, float& add) {
    float r = std::hypot(u, v), a = std::atan2(v, u), w = PI / 4, m = std::remainder(a, w);
    float x = r * std::cos(m), y = std::abs(r * std::sin(m)), half = .20f * std::sin(PI * std::pow(clamp01(x / .95f), .75f));
    float d = y - half;
    al = (1 - ease(-2 * px, 2 * px, d)) * alpha; add = .15f;
    float ridge = clamp01(1 - y / std::max(half, .01f)), seed = bell((x - .52f) * 9) * bell(y * 22);
    col = lerp(P3{.20f, .06f, .62f}, P3{.62f, .34f, 1.45f}, ridge * (.5f + .5f * std::sin(m * 8 + 1))) + P3{1.1f, .85f, 1.5f} * (seed * .9f) + P3{.6f, .4f, 1.1f} * (bell(r * 7) * .8f);
    float halo = bell(r * 1.9f) * (1 - ease(.7f, 1.f, r)) * .30f * alpha;
    if (al < halo) { col = ANISE; al = halo; add = .8f; }
  });
}
/** A leaf of peppermint: toothed, folded along its middle, with side veins. */
void leaf(Canvas& c, P3 p, float rad, float turn, float alpha, float soft) {
  c.sprite(p, rad, turn, soft, [&](float u, float v, float px, P3& col, float& al, float& add) {
    float k = clamp01((u + .95f) / 1.9f), half = .52f * std::pow(std::sin(PI * std::pow(k, .8f)), .85f);
    half *= .93f + .07f * std::abs(std::sin(k * 26));
    float y = std::abs(v), d = y - half;
    al = (std::abs(u) < .95f ? 1 - ease(-2 * px, 2 * px, d) : 0) * alpha; add = .12f;
    float vein = std::max(bell(v * 34), .75f * bell(std::sin((u * 1.2f - y * 1.1f) * 13) * 4.2f) * ease(0, .06f, half - y));
    float light = v > 0 ? 1.f : .62f;
    col = lerp(P3{.015f, .36f, .15f}, P3{.10f, .95f, .42f}, clamp01(light * .75f + .3f * std::sin(u * 9 + y * 7))) + P3{.55f, 1.2f, .75f} * (vein * .55f);
    float halo = bell(std::hypot(u, v) * 1.9f) * .28f * alpha * (1 - ease(.75f, 1.f, std::hypot(u, v)));
    if (al < halo) { col = MINT; al = halo; add = .8f; }
  });
}
/** A mote of dust far out of focus. */
void mote(Canvas& c, P3 p, float rad, P3 tint, float alpha) {
  c.sprite(p, rad, 0, .1f, [&](float u, float v, float px, P3& col, float& al, float& add) {
    float r = std::hypot(u, v);
    al = (1 - ease(.80f - 2 * px, .95f, r)) * (.6f + .4f * ease(.5f, .85f, r)) * alpha; add = .8f; col = tint;
  });
}

/** A flower with six curled petals, painted in one scent's color: `hue` 0 is mint, 1 is anise, `open` how far it is out. */
void flower(Canvas& c, P3 p, float rad, float turn, float hue, float open, float alpha, float add_) {
  P3 deep = lerp(P3{.01f, .30f, .13f}, P3{.12f, .035f, .48f}, hue), light = lerp(P3{.25f, 1.25f, .60f}, P3{.80f, .48f, 1.75f}, hue);
  for (int ring = 0; ring < 2; ++ring)
    for (int i = 0; i < 6; ++i) {
      float a = turn + (i + ring * .5f) * PI / 3, size = rad * (ring ? .66f : 1.f) * open;
      P3 at = p + c.cam.right * (std::cos(a) * size * .52f) + c.cam.up * (std::sin(a) * size * .52f);
      c.sprite(at, size * .52f, a, 0, [&](float u, float v, float px, P3& col, float& al, float& add) {
        float k = clamp01((u + 1) / 2), half = .62f * std::pow(std::sin(PI * std::pow(k, 1.35f)), .7f) + .02f, y = v / half;
        al = (1 - ease(1 - 3 * px, 1 + 3 * px, std::abs(y))) * alpha; add = add_;
        if (al <= 0) return;
        float fold = std::sin((y * .5f + .1f) * PI) * .5f + .5f, vein = bell(std::sin(y * 7 + k * 1.5f) * 2.6f) * k * (1 - k) * 4;
        float curl = ease(.62f, 1.f, k);
        col = lerp(deep, light, clamp01(.12f + .55f * k * fold + .30f * curl)) * (1 - .35f * ease(.55f, 1.f, std::abs(y))) + light * (vein * .16f) + P3{1.f, 1.f, 1.f} * (curl * std::pow(fold, 6.f) * .35f);
        col = col * (ring ? 1.12f : .85f);
      });
    }
  c.sprite(p, rad * .20f * open, 0, 0, [&](float u, float v, float px, P3& col, float& al, float&) {
    float r = std::hypot(u, v), z = std::sqrt(std::max(0.f, 1 - r * r)), g = .5f + .5f * std::sin(u * 21) * std::sin(v * 21);
    al = (1 - ease(1 - 3 * px, 1.f, r)) * alpha; col = P3{1.35f, .72f, .16f} * (.25f + .7f * z * (.55f + .45f * v) + .35f * g * z);
  });
}

// ------------------------------------------------------------------ set A: what happens in the tunnels

/** A number of `fleshMap` at one point. */
float fleshAt(const Nose& n, P3 p) { float o[16]; _mm512_storeu_ps(o, fleshMap(n, V3{p.x, p.y, p.z}).d.v); return o[0]; }

/** Where the free air of a side lies at depth s and height y: its middle and half its width. */
void gap(const Nose& n, float side, float s, float y, float& mid, float& half) {
  Nose q = n; q.cut = -9;
  float x0 = side * (TUNX - .045f * s), lo = 0, hi = 0, before = -1;
  bool open = false, any = false;
  for (int i = -14; i <= 14; ++i) {                    // outward from the wall between the sides, up to the cushion
    float x = x0 + side * i * .03f, d = fleshAt(q, {x, y + .045f * s * s, -s}) - .012f;
    float edge = x - side * .03f * d / (std::abs(d - before) < 1e-5f ? 1e-5f : d - before);   // where it is just zero, so the edge moves smoothly
    if (d > 0 && !open) { lo = edge; open = any = true; }
    if (d <= 0 && open) { hi = edge; break; }
    if (open) hi = x;
    before = d;
  }
  if (!any) { mid = x0 - side * .30f; half = .01f; return; }
  mid = (lo + hi) * .5f; half = std::abs(hi - lo) * .5f + .012f;
}

/** Air into one side: many wide bands where it is open, a thread or two where it is narrow. */
void draught(Canvas& c, const Nose& n, float side, float strength, float t, int count, P3 tint, P3 tint2 = {-1, 0, 0}, bool jar = false, float grown = 1) {
  float mid0, half0;
  gap(n, side, CUSHZ, 0.f, mid0, half0);
  float open = clamp01((half0 - .03f) / .28f);
  const float order[8] = {-.12f, -.40f, .22f, -.70f, .48f, -.95f, .05f, -.55f};
  const float shown = std::max(jar ? 2.f : 1.f, count * (.18f + .82f * open) + (jar ? .5f : -.44f * (1 - open)));
  for (int i = 0; i < std::min(8, count); ++i) {
    const float here = clamp01(shown - i);
    if (here <= 0) break;
    float a = rnd(i, 3) * 2 - 1, b = order[i];
    Look l;
    l.tint = tint; l.tint2 = tint2; if (jar) l.glow = .08f;
    l.width = lerp(jar ? .014f : .022f, .080f + .045f * rnd(i, 9), open); l.speed = lerp(.45f, 2.2f, open); l.alpha = here * strength * 1.7f * lerp(1.2f, .85f, open); l.twist = lerp(1.2f, 2.6f, open);
    float shift = rnd(i, 11) * .10f;
    if (!jar) {                                        // it stays in the passage, from the lower end of the opening on
      // Open, the air sweeps along the floor and away into the depth; narrow, it climbs the crescent and slips by at its waist.
      const float s0 = n.cut - .03f, y0 = lerp(-.60f, -.68f + .30f * rnd(i, 13), open), waist = std::max(s0 + .02f, CUSHZ);
      const float sw[7] = {s0, s0 + .10f, s0 + .30f, s0 + .62f, s0 + 1.1f, s0 + 1.8f, s0 + 3.0f}, sn[7] = {s0, lerp(s0, waist, .3f), lerp(s0, waist, .6f), lerp(s0, waist, .9f), waist + .10f, waist + .5f, waist + 2.4f};
      const float yw[7] = {0, .16f, .34f, .54f, .74f, .90f, 1}, yn[7] = {0, .30f, .58f, .82f, 1, 1.08f, 1.1f};
      float ss[7], ys[7];
      for (int j = 0; j < 7; ++j) { ss[j] = lerp(sn[j], sw[j], open); ys[j] = lerp(lerp(y0, .06f, yn[j]), lerp(y0, .10f + .30f * b, yw[j]), open); }
      P3 at[7]; float free_[7];
      for (int j = 0; j < 7; ++j) {
        float m_, h_;
        gap(n, side, lerp(std::max(ss[j], CUSHZ), ss[j], open) < 2.4f ? lerp(std::max(ss[j], CUSHZ), ss[j], open) : 2.4f, ys[j], m_, h_);   // narrow, it keeps to the crescent that is seen from in front
        if (j == 6) { m_ = side * (TUNX - .045f * ss[j]); h_ = .2f; }
        at[j] = {m_ + a * h_ * .72f, ys[j] + .045f * ss[j] * ss[j], -ss[j]}; free_[j] = h_ * (1 - .62f * std::abs(a));
      }
      auto spline = [&](float k) {
        float x = clamp01(k) * 5.999f; int j = int(x); x -= j;
        P3 p0 = at[std::max(0, j - 1)], p1 = at[j], p2 = at[j + 1], p3 = at[std::min(6, j + 2)];
        return p1 + ((p2 - p0) + (p0 * 2.f - p1 * 5.f + p2 * 4.f - p3) * x + (p1 * 3.f - p0 - p2 * 3.f + p3) * (x * x)) * (.5f * x);
      };
      l.room = [&](float k) { float x = clamp01(k) * 5.999f; int j = int(x); return std::min(1.f, lerp(free_[j], free_[j + 1], x - j) * .85f / l.width) * lerp(.25f, 1.f, ease(-.08f, .30f, k)); };   // each band begins as a wisp
      l.head = .30f; l.tail = .40f; l.soft = .03f; l.alpha = here * strength * lerp(2.0f, 1.75f, open); l.glow = .12f; l.twist = lerp(.8f, 1.3f, open);
      stream(c, [&](float k) {
        float wob = std::sin(k * 11 - t * lerp(2.5f, 5.f, open) + i) * std::min(.014f, l.room(k) * l.width * .4f);
        P3 p = spline(k);
        return P3{p.x + wob, p.y, p.z};
      }, l, t, -.001f, lerp(.96f, 1.10f, open) - shift, i + int(side * 40) + 50);
      continue;
    }
    // Out of the jar: gathered in its neck, up in front of the cut, over the lip of the opening, and gone in the glow before it would turn away from the lens.
    const float y1 = lerp(.02f + .34f * b, .16f + .48f * b, open), s1 = lerp(CUSHZ, .80f, open), lane = (i + .5f) / std::min(8, count) * 2 - 1;
    float mid, half;
    gap(n, side, s1, y1, mid, half);
    const P3 s{side * .015f + .055f * lane, -1.27f, .72f}, e{mid + a * half * lerp(.4f, .62f, open), y1, -s1};
    const P3 up{s.x + side * .05f, -.80f, .98f}, over{lerp(e.x, side * .40f, .35f), y1 - lerp(.42f, .34f, open), .42f};
    l.pale = .45f; l.head = .17f; l.tail = .42f; l.rest = .9f; l.twist = lerp(.8f, 1.5f, open);
    l.room = [](float k) { return lerp(.30f, 1.f, ease(.04f, .42f, k)); };
    stream(c, [&](float k) {
      float wob = (std::sin(k * 9 + t * lerp(1.5f, 3.f, open) + i) * .020f * (.4f + open) + (1 - open) * .010f * std::sin(k * 26 - t * 8 + i * 2)) * ease(.05f, .3f, k) * (1 - ease(.45f, .95f, k));
      P3 p = bez(s, up, over, e, k);
      return P3{p.x + wob, p.y + wob * .5f, p.z};
    }, l, t, .02f, std::min(1.f, grown * 1.25f - shift), i + int(side * 40) + 50);
  }
}

/** Drops of blood cells that run into the sponge of the right cushion. */
void cellsIn(Canvas& c, const Nose& n, float t, float amount) {
  std::vector<Canvas::Knot> vessel;                    // the vessel they come through, under the skin
  for (int i = 0; i <= 40; ++i) {
    float k = i / 40.f;
    auto on = [](float q) { return bez({-.35f, -1.22f, 0}, {.75f, -1.36f, 0}, {1.18f, -.85f, 0}, {1.02f, -.10f, 0}, q); };
    P3 p = on(k), tan = unit(on(k + .01f) - p);
    p.z = -n.cut + .008f;
    vessel.push_back({p, P3{-tan.y, tan.x, 0} * (.078f + .008f * std::sin(k * 14 - t * 7)), k, amount * ease(0, .2f, k) * (1 - ease(.50f, .72f, k))});
  }
  c.band(vessel, 0.05f, [&](float, float v, P3& col, float& al, float&) {
    al = .9f * (1 - ease(.90f, 1.f, std::abs(v)));
    col = lerp(P3{.42f, .018f, .035f}, P3{.95f, .30f, .24f}, ease(.70f, .92f, std::abs(v))) + P3{1.f, .6f, .5f} * (bell((v - .45f) * 9) * .25f);
  });
  for (int i = 0; i < 46; ++i) {
    float life = std::fmod(t * (.42f + .12f * rnd(i, 1)) + rnd(i, 2), 1.f), lane = rnd(i, 3) - .5f;
    float R = .09f + .60f * n.swellR, tx = TUNX + .45f - R * (.75f * rnd(i, 4) - .05f), ty = (rnd(i, 5) - .5f) * 1.5f * R;
    P3 p = bez({-.35f, -1.22f + lane * .10f, 0}, {.75f, -1.36f + lane * .10f, 0}, {1.18f + lane * .1f, -.85f, 0}, {tx, ty, 0}, std::pow(life, .85f));
    p.x += .012f * std::sin(t * 5 + i); p.z = -n.cut + .012f;
    cell(c, p, .036f + .010f * rnd(i, 6), rnd(i, 7) * 6 + t * (rnd(i, 8) - .5f) * 3, .55f + .4f * std::abs(std::sin(t * 1.3f + i)), amount * ease(0, .08f, life) * (1 - ease(.86f, 1.f, life)));
  }
}

/** The glass jar with one mix of two scents in it, turning. */
void jar(Canvas& c, P3 p, float rad, float t, float alpha) {
  c.sprite(p, rad, 0, 0, [&](float u, float v, float px, P3& col, float& al, float& add) {
    float y = v / .86f, body = .80f - .10f * std::pow(std::abs(y), 6.f);
    float shoulder = y > .52f ? body - (body - .46f) * ease(.52f, .74f, y) : body;
    if (y < -.72f) shoulder = body - .16f * (1 - std::sqrt(std::max(0.f, 1 - std::pow((-.72f - y) / .22f, 2.f))));
    float d = std::abs(u) - shoulder;
    if (y > .92f || y < -.94f) d = .2f;
    float lip = (std::abs(y - .90f) < .055f) ? std::abs(u) - .52f : .2f;
    float in = 1 - ease(-2 * px, 2 * px, d), inLip = 1 - ease(-2 * px, 2 * px, lip);
    if (in <= 0 && inLip <= 0) { al = 0; return; }
    float w = std::clamp(u / std::max(shoulder, .1f), -1.f, 1.f), z = std::sqrt(1 - w * w), ang = std::asin(w);
    float sw = std::sin(ang * 2.2f + y * 5.2f - t * 2.1f + .9f * std::sin(y * 4 + t * 1.3f)), s2 = std::sin(ang * 5 - y * 8 + t * 2.8f + 1.4f * sw);
    float g = ease(-.35f, .35f, sw + .35f * s2);
    P3 mix_ = lerp(P3{.030f, .52f, .24f}, P3{.25f, .09f, .74f}, g) + P3{.5f, .75f, .9f} * (bell((sw + .35f * s2) * 4) * .35f);
    float full = 1 - ease(.40f, .46f, y + .02f * std::sin(u * 9 + t * 3));
    col = lerp(P3{.16f, .05f, .10f}, mix_ * (.35f + .9f * z), full);
    col = col + P3{.9f, .9f, 1.f} * (bell((y - .43f - .02f * std::sin(u * 9 + t * 3)) * 40) * .30f * z);
    float edge = std::pow(1 - z, 2.2f);
    col = col + P3{1.1f, .62f, .55f} * (edge * .55f) + P3{1.f, .92f, .88f} * (bell((w + .62f) * 13) * ease(-.75f, -.5f, y) * (1 - ease(.35f, .52f, y)) * .85f) + P3{1.f, .5f, .4f} * (bell((w - .80f) * 16) * .4f);
    al = std::max(in * lerp(.55f, .93f, full), in * edge);
    if (inLip > 0) { float q = (y - .90f) / .055f; col = lerp(col, P3{.75f, .42f, .38f} * (.5f + .5f * q) + P3{1.f, .95f, .9f} * (bell((u + .28f) * 7) * bell((q - .3f) * 2) * 1.1f), inLip); al = std::max(al, inLip * .9f); }
    al *= alpha; add = .05f;
  });
}

/** Where a scent lands on a wall of set A. */
struct Landing { P3 at, from; float when; bool mint; float turn; };
std::vector<Landing> landings(const Nose& n, float side, int count, float start, float span, float mintShare, int seed) {
  std::vector<Landing> out;
  Nose q = n; q.cut = -9;
  for (int i = 0; i < count * 3 && int(out.size()) < count; ++i) {
    float s = .34f + .95f * rnd(i, seed), y = (rnd(i, seed + 1) * 2 - 1) * .60f, mid, half;
    gap(q, side, s, y, mid, half);
    if (half < .02f) continue;
    float a = rnd(i, seed + 2) * 2 * PI, k = 0;
    P3 o{mid, y + .045f * s * s, -s}, d = unit(P3{std::cos(a), std::sin(a) * .8f, -.25f});
    for (int j = 0; j < 30; ++j) { float m = fleshAt(q, o + d * k); if (m < .008f) break; k += m * .8f; }
    P3 p = o + d * std::max(0.f, k - .015f);
    bool apart = true;
    for (auto& b : out) apart &= len(b.at - p) > .10f;
    if (!apart) continue;
    int m = int(out.size());
    out.push_back({p, {mid, .85f + .3f * rnd(i, seed + 3), -.25f}, start + span * (m + .5f) / count, std::fmod(m * .618034f + .2f, 1.f) < mintShare, rnd(i, seed + 4) * 6.28f});
  }
  return out;
}
/** Scents on their way and on the wall; each lights its place when it lands. */
void settle(const std::vector<Landing>& all, Nose& n, float t, float power) {
  for (auto& l : all) {
    float g = ease(l.when, l.when + .22f, t) * (1 + .8f * bell((t - l.when - .16f) * 7)) * power;
    if (g <= .001f) continue;
    P3 c = l.mint ? P3{.05f, 1.05f, .36f} : P3{.42f, .13f, 1.35f};
    n.spots.push_back({l.at.x, l.at.y, l.at.z, c.x * g, c.y * g, c.z * g, .105f});
  }
}
void scents(Canvas& c, const std::vector<Landing>& all, float t, float fall, float rad, float alpha) {
  for (auto& l : all) {
    float k = clamp01((t - l.when + fall) / fall);
    if (k <= 0) continue;
    float e = k * k * (3 - 2 * k);
    P3 p = lerp(l.from, l.at, e);
    p.x += std::sin(k * 7 + l.turn) * .035f * (1 - k); p.z += .05f * (1 - k);
    float squash = 1 + .35f * bell((t - l.when - .08f) * 12), a = alpha * ease(0, .15f, k), turn = l.turn + (1 - e) * 2.4f + .06f * std::sin(t * 2 + l.turn);
    if (l.mint) leaf(c, p, rad * 1.15f * squash, turn, a, .06f); else star(c, p, rad * squash, turn, a, .06f);
  }
}

// ------------------------------------------------------------------ the film

/** How plump the two cushions are at second t, and where the plane cuts. */
void cushions(Nose& n, float t) {
  float sigh = .5f + .5f * std::sin(t * 2.4f);
  // the cushions
  float right = t < 7.4f ? lerp(.74f, 1.0f, ease(1.25f, 2.0f, t)) + .06f * std::sin(clamp01((t - 2.0f) / .5f) * PI) - .13f * land(2.42f, 3.0f, t) + .015f * sigh
                         : lerp(.30f, 1.10f, land(8.75f, 10.45f, t)) + .02f * std::sin(t * 6.5f) * pulse(8.6f, 10.6f, .4f, t);
  float swap = land(12.05f, 12.95f, t);
  n.swellR = lerp(right, .12f, swap) + .012f * sigh;
  n.swellL = lerp(.10f, .95f, swap) + .012f * sigh;
  n.cut = t < 7.4f ? .10f : lerp(.10f, .66f, ease(7.75f, 8.55f, t)) - .54f * ease(12.95f, 13.55f, t);
}

/**
 * Pollen that queues at the slit: every grain rides the stream up through the opening, in the plane of the cut, until the
 * narrow place does not let it by. The walls and the other grains push it back, so it jostles and never overlaps the flesh.
 * It is played again from its start for every frame, which keeps each frame a function of its time.
 */
struct Grain { P3 p; float rad, age, turn; };
constexpr int GRAINS = 9;
constexpr float QUEUE_AT = 9.42f, QUEUE_STEP = .125f, QUEUE_OPEN = 12.42f;
std::vector<Grain> queueAt(float t) {
  constexpr float DT = 1 / 90.f, DEEP = CUSHZ;
  alignas(64) float x[16] = {}, y[16] = {}, vx[16] = {}, vy[16] = {}, rad[16] = {}, turn[16] = {}, d0[16], dx[16], dy[16];
  for (int i = 0; i < GRAINS; ++i) { rad[i] = .047f + .009f * rnd(i, 2); turn[i] = i * 2.f; }
  int born = 0, step = 0;
  float neck = 9;                                      // the height from which the slit is too narrow for a grain
  Nose n;
  for (float s = QUEUE_AT; s < t; s += DT) {
    cushions(n, s); n.cut = -9;
    while (born < GRAINS && s >= QUEUE_AT + QUEUE_STEP * born) {
      float mid, half;
      gap(n, 1, DEEP, -.58f, mid, half);
      x[born] = mid + (rnd(born, 1) - .5f) * std::max(0.f, half - rad[born]); y[born] = -.58f + .045f * DEEP * DEEP; vx[born] = 0; vy[born] = .5f; ++born;
    }
    for (int i = 0; i < born; ++i) {
      float age = s - QUEUE_AT - QUEUE_STEP * i;
      vy[i] += (.62f * (1 + .35f * std::sin(s * 9 + i * 2.1f)) - vy[i]) * DT * 7; vx[i] += (.10f * std::sin(s * 7 + i * 1.7f) - vx[i]) * DT * 7;
      x[i] += vx[i] * DT; y[i] += vy[i] * DT; turn[i] += DT * (1.2f + vy[i] * 2) * ease(0, .1f, age);
    }
    if (step++ % 5 == 0) {
      neck = 9;
      for (float q = -.50f; q < .1f && neck > 5; q += .02f) { float mid, half; gap(n, 1, DEEP, q, mid, half); if (half - .012f < .046f) neck = q + .045f * DEEP * DEEP; }
    }
    for (int pass = 0; pass < 5; ++pass) {
      for (int i = 0; i < born; ++i) if (y[i] > neck && y[i] < neck + .12f) { y[i] = neck; vy[i] = std::min(vy[i], 0.f); }
      for (int i = 0; i < born; ++i)
        for (int j = i + 1; j < born; ++j) {
          float ax = x[j] - x[i], ay = y[j] - y[i], d = std::hypot(ax, ay), over = (rad[i] + rad[j]) * .97f - d;
          if (over <= 0 || d < 1e-5f) continue;
          ax *= over * .5f / d; ay *= over * .5f / d;
          x[i] -= ax; y[i] -= ay; x[j] += ax; y[j] += ay;
          vx[i] -= ax * 14; vy[i] -= ay * 14; vx[j] += ax * 14; vy[j] += ay * 14;
        }
      const float E = .004f;
      F X = _mm512_load_ps(x), Y = _mm512_load_ps(y), Z(-DEEP);
      _mm512_store_ps(d0, fleshMap(n, V3{X, Y, Z}).d.v);
      _mm512_store_ps(dx, (fleshMap(n, V3{X + F(E), Y, Z}).d - fleshMap(n, V3{X - F(E), Y, Z}).d).v);
      _mm512_store_ps(dy, (fleshMap(n, V3{X, Y + F(E), Z}).d - fleshMap(n, V3{X, Y - F(E), Z}).d).v);
      for (int i = 0; i < born; ++i) {
        float over = rad[i] * 1.02f + .010f - d0[i], g = std::hypot(dx[i], dy[i]);
        if (over <= 0 || g < 1e-6f) continue;
        float ux = dx[i] / g, uy = dy[i] / g, in = vx[i] * ux + vy[i] * uy;
        x[i] += ux * over; y[i] += uy * over;
        if (in < 0) { vx[i] -= ux * in * 1.2f; vy[i] -= uy * in * 1.2f; }
      }
    }
  }
  std::vector<Grain> out;
  for (int i = 0; i < born; ++i) {
    float go = ease(QUEUE_OPEN + .03f * i, QUEUE_OPEN + .42f + .03f * i, t), s = DEEP + 2.4f * go;   // the way opens and the gale takes them along
    P3 far{TUNX - .045f * s, .045f * s * s, 0};
    P3 p = lerp(P3{x[i], y[i], 0}, far, go * .85f);
    out.push_back({{p.x, p.y, -s}, rad[i], t - QUEUE_AT - QUEUE_STEP * i, turn[i]});
  }
  return out;
}

/** Set A at second t. */
void drawNose(Canvas& c, float t) {
  Nose n;
  n.t = t;
  cushions(n, t);
  n.blood = ease(8.5f, 10.2f, t);
  float sun = (t - 10.85f) / .95f, moon = (t - 11.55f) / .95f;
  if (sun > 0 && sun < 1) { n.dayX = .10f * std::sin(sun * PI) - .05f; n.dayY = lerp(-1.55f, 1.55f, sun); }
  if (moon > 0 && moon < 1) { n.moonX = .10f * std::sin(moon * PI) - .05f; n.moonY = lerp(-1.55f, 1.55f, moon); }
  n.day = .62f + .38f * pulse(10.8f, 11.7f, .3f, t) - .62f * pulse(11.55f, 12.6f, .35f, t);
  n.deep = 1 + .12f * std::sin(t * 2.1f) + .25f * pulse(12.2f, 13.0f, .3f, t);
  // the camera: into the hook, the right side, both, the slow side, and back for the jar
  P3 at{.05f * std::sin(t * .9f), -.04f, lerp(3.75f, 2.80f, ease(1.0f, 2.5f, t))}, to{0, -.02f, -.6f};
  if (t > 7) {
    float a = ease(7.3f, 8.7f, t), b = ease(10.35f, 11.35f, t), d = ease(12.85f, 14.0f, t), e = ease(14.75f, 15.75f, t);
    at = lerp({.25f, 0, 3.4f}, {.86f, -.09f, 1.62f - .10f * ease(8.7f, 10.4f, t)}, a);
    to = lerp({.35f, 0, -.6f}, {.66f, -.13f, -.6f}, a);
    at = lerp(at, {0, 0, 3.15f}, b); to = lerp(to, {0, 0, -.6f}, b);
    at = lerp(at, {-.20f, .06f, 1.28f - .10f * ease(13.8f, 15.f, t)}, d); to = lerp(to, {-.37f, .03f, -.6f}, d);
    at = lerp(at, {0, -.48f, 4.30f - .12f * ease(15.6f, 20.2f, t)}, e); to = lerp(to, {0, -.50f, -.6f}, e);
    at.x += .03f * std::sin(t * 1.1f); at.y += .02f * std::sin(t * .8f);
    at.z -= 1.6f * ease(20.0f, 20.45f, t);
  } else at.z += 1.3f * ease(2.95f, 3.25f, t);
  c.cam = Camera::look(at, to, 2.6f, .012f * std::sin(t * .7f));

  std::vector<Landing> slow, fast, slow2;
  if (t > 12.9f && t < 20.6f) {
    Nose rest; rest.swellL = .95f; rest.swellR = .12f;
    slow = landings(rest, -1, 13, 14.05f, 1.0f, .12f, 21);
    float gone = 1 - ease(15.1f, 15.7f, t);
    settle(slow, n, t, gone * .85f);
    if (t > 15) {
      fast = landings(rest, 1, 22, 16.90f, 1.15f, .82f, 31);
      slow2 = landings(rest, -1, 18, 18.70f, 1.05f, .18f, 41);
      settle(fast, n, t, .80f); settle(slow2, n, t, .80f);
    }
  }
  c.shade([&](V3 o, V3 d, F sx, F sy, F px, V3& col, F& far) { shadeNose(n, o, d, sx, sy, px, col, far); });

  float gust = .78f + .22f * std::sin(t * 3.1f);
  if (t < 7) {
    float on = ease(1.0f, 1.5f, t);
    draught(c, n, -1, on * gust, t, 8, ICE); draught(c, n, 1, on * .9f, t, 8, ICE);
    for (int i = 0; i < 16; ++i) {                     // pollen that rides the gale
      float k = std::fmod(t * (.55f + .2f * rnd(i, 1)) + rnd(i, 2), 1.f), s = lerp(.08f, 2.4f, k * k), y = lerp(-.62f + .30f * rnd(i, 3), .30f * (rnd(i, 4) - .3f), std::pow(k, .7f)), mid, half;
      gap(n, -1, s, y, mid, half);
      P3 p{mid + (rnd(i, 6) * 2 - 1) * std::max(0.f, half - .06f) * .7f, y + .045f * s * s, -s};
      pollen(c, p, .022f + .014f * rnd(i, 5), t * 3 + i, on * ease(0, .1f, k) * (1 - ease(.8f, 1.f, k)));
    }
  } else if (t < 13.4f) {
    float side = ease(10.5f, 11.2f, t);
    float still = 1 - ease(12.95f, 13.3f, t);
    draught(c, n, -1, gust * std::max(.35f, side) * still, t, 8, ICE); draught(c, n, 1, gust * still, t, 8, ICE);
    float blood = pulse(8.25f, 10.95f, .4f, t);
    if (blood > 0) cellsIn(c, n, t, blood);
    if (t > QUEUE_AT && t < 13.2f)
      for (auto& g : queueAt(t)) {
        float in = ease(0, .22f, g.age);
        pollen(c, {g.p.x, g.p.y, g.p.z + .5f * g.rad}, g.rad * lerp(.55f, 1.f, in), g.turn, in * (1 - ease(12.8f, 13.15f, t)));
      }
  }
  if (t > 13 && t < 15.7f) {
    float on = pulse(13.0f, 15.6f, .4f, t);
    draught(c, n, -1, on, t, 7, ICE);
    scents(c, slow, t, .95f, .068f, on);
    for (int i = 0; i < 12; ++i) {
      float k = std::fmod(t * .16f + rnd(i, 1), 1.f);
      P3 p{-.40f + (rnd(i, 2) - .5f) * .7f, .8f - 1.6f * k, .15f + .5f * rnd(i, 3)};
      mote(c, p, .010f + .010f * rnd(i, 4), ANISE, .35f * on * std::sin(k * PI));
    }
  }
  if (t > 15) {
    float on = ease(15.4f, 15.8f, t), rise = ease(15.7f, 16.8f, t);
    draught(c, n, 1, rise * .95f, t, 7, MINT, ANISE, true, ease(15.8f, 17.0f, t));
    draught(c, n, -1, rise, t, 11, ANISE, MINT, true, ease(15.8f, 18.4f, t));
    jar(c, {0, -1.43f - .10f * (1 - land(15.4f, 16.0f, t)), .72f}, .37f, t, on);
    scents(c, fast, t, .7f, .082f, 1); scents(c, slow2, t, .85f, .078f, 1);
  }
}

/** Set B at second t. */
void drawHead(Canvas& c, float t) {
  Head h;
  h.t = t;
  h.breath = std::sin(t * 1.9f);
  h.tilt = .012f * std::sin(t * 1.3f);
  P3 to{0, -.05f, .60f};
  float yaw = 1.46f, el = 0, dist = 4.6f, zoom = 4.45f;
  auto blink = [&](float at) { return 1 - bell((t - at) * 13); };
  if (t < 2) {
    float a = ease(.28f, 1.25f, t), b = ease(.50f, 1.42f, t);
    yaw = lerp(1.46f, .02f, a); el = -1.02f * a; dist = lerp(4.6f, .50f, b); to = lerp(to, {0, -.27f, .80f}, ease(.2f, 1.0f, t));
    h.lidL = h.lidR = .10f; h.flareL = h.flareR = ease(0, .5f, t); h.breath = ease(0, 1.3f, t); h.tilt = -.06f * ease(0, .9f, t); h.smile = .4f;
  } else if (t < 7.8f) {
    float push = ease(3.0f, 7.2f, t);
    yaw = .10f * std::sin((t - 3) * .7f) - .05f; el = -.27f; to = {0, -.13f, .5f}; zoom = lerp(4.25f, 4.65f, push) + 2.6f * ease(7.35f, 7.75f, t); to.y -= .10f * ease(7.35f, 7.75f, t); to.x += .06f * ease(7.35f, 7.75f, t);
    h.handR = 1.4f * (1 - land(3.18f, 3.80f, t)) + 1.4f * ease(5.42f, 5.85f, t);
    h.handL = 1.4f * (1 - land(5.62f, 6.18f, t)) + 1.4f * ease(7.45f, 7.9f, t);
    h.pressR = ease(3.62f, 3.80f, t) * (1 - ease(5.42f, 5.60f, t)); h.pressL = ease(6.02f, 6.18f, t);
    float s1 = pulse(4.40f, 5.42f, .18f, t), s2 = pulse(6.42f, 7.50f, .18f, t);
    h.flareL = s1 * .9f; h.flareR = s2 * .5f; h.tilt = -.05f * s1 - .04f * s2 + .02f * h.pressR; h.breath = s1 + s2;
    float wake = land(6.72f, 7.02f, t);
    h.lidL = h.lidR = .05f + .05f * s1 + .92f * wake; h.brow = .35f * s1 + 1.25f * wake; h.smile = .30f - .25f * wake; h.gazeY = -.13f * wake;
    h.gazeX = .22f * (1 - ease(6.95f, 7.12f, t)) * wake;
  } else {
    float a = ease(22.5f, 23.9f, t), b = ease(26.45f, 27.7f, t);
    h.morning = ease(22.35f, 23.3f, t);
    yaw = lerp(.98f + .06f * std::sin(t * .6f), .50f, a); yaw = lerp(yaw, 1.36f - .10f * ease(27.6f, 29.4f, t), b);
    el = lerp(-.04f, .0f, a); el = lerp(el, .03f, b);
    to = lerp({0, .22f, .42f}, {0, -.07f, .42f}, a); to = lerp(to, {0, -.43f, .80f}, b);
    zoom = lerp(3.7f, 4.1f + .25f * ease(23.9f, 26.5f, t), a); zoom = lerp(zoom, 3.95f + .35f * ease(27.6f, 29.4f, t), b);
    zoom += 2.0f * (1 - ease(20.0f, 20.5f, t));
    float openE = land(22.75f, 23.15f, t) * (1 - ease(27.35f, 27.8f, t));
    h.lidL = h.lidR = .05f + .80f * openE * blink(23.75f) * blink(26.25f); h.brow = .55f * openE - .2f * b;
    h.gazeX = .10f + .55f * land(23.05f, 23.3f, t); h.gazeX *= (1 - b); h.gazeY = -.03f - .30f * b;
    h.smile = .45f + .25f * ease(21.8f, 22.4f, t) + .35f * ease(25.9f, 26.6f, t);
    h.flareR = h.flareL = .35f * std::max(0.f, std::sin(t * 1.9f)) + 1.0f * (bell((t - 23.95f) * 12) + bell((t - 24.18f) * 12));
    h.lines = pulse(24.60f, 26.15f, .22f, t); h.sweep = lerp(1.95f, -2.1f, ease(24.58f, 25.0f, t)) + 4.2f * ease(25.75f, 26.15f, t);
    float sip = ease(27.0f, 27.9f, t);
    h.tilt += .135f * sip - .05f * pulse(27.7f, 29.9f, .7f, t); h.breath = lerp(h.breath, ease(27.7f, 28.9f, t) * 1.4f, b);
    h.cup = t > 26.4f ? 1.f : 0.f; h.cupZ = 1.32f; h.cupY = lerp(-2.6f, -1.03f, land(26.5f, 27.55f, t)) + .012f * std::sin(t * 2);
    h.glow = ease(27.75f, 28.3f, t); h.cushion = .72f + .55f * land(28.30f, 28.95f, t) - .35f * ease(28.95f, 29.35f, t) + .05f * std::sin(t * 5);
    h.flareR += .7f * pulse(27.7f, 29.8f, .3f, t);
  }
  P3 dir{std::sin(yaw) * std::cos(el), std::sin(el), std::cos(yaw) * std::cos(el)};
  c.cam = Camera::look(to + dir * dist, to, zoom, .010f * std::sin(t * .8f));
  c.shade([&](V3 o, V3 d, F sx, F sy, F px, V3& col, F& far) { shadeHead(h, o, d, sx, sy, px, col, far); });

  auto hole = [&](float side) { return onHead(h, {side * .076f, -.305f, .835f}); };
  auto up = [&](float side) { return onHead(h, {side * .068f, -.19f, .795f}); };
  /** Air from far in front of the face to one nostril; `into` moves its end to the part of the opening that this camera sees. */
  auto inhale = [&](float side, P3 from, P3 bend, Look l, float a, float b, int seed, P3 into = {}) {
    P3 e = hole(side) + into, u = up(side) + into;
    l.funnel = std::min(1.f, .022f / l.width); l.dark = t < 2 ? .70f : l.dark < 1 ? l.dark : .83f; l.dusk = t < 2 ? .16f : .10f; l.soft = .014f; l.head = .10f;
    stream(c, [&](float k) {
      P3 p = k < .86f ? bez(from, bend, e + (t < 2 ? P3{0, -.24f, .26f} : P3{side * .02f, -.17f, .22f}), e, k / .86f) : lerp(e, u, (k - .86f) / .14f);
      float w = (1 - ease(.55f, .86f, k)) * .05f;
      return p + P3{w * std::sin(k * 11 - t * 5 + seed), w * std::cos(k * 9 - t * 4 + seed * 2), 0};
    }, l, t, a, b, seed);
  };
  if (t < 2) {
    for (int i = 0; i < 9; ++i) {
      float side = i % 3 == 2 ? 1.f : -1.f, thin = side > 0 ? .5f : 1.f;
      Look l; l.tint = ICE; l.width = (.045f + .055f * rnd(i, 1)) * thin; l.speed = 2.6f; l.alpha = 1.35f; l.twist = 2.0f; l.glow = .2f;
      inhale(side, {side * .3f + 1.2f * (rnd(i, 2) - .5f), -.9f + 1.9f * rnd(i, 3), 3.4f}, {side * .2f, -.75f + .9f * rnd(i, 4), 2.1f}, l, -.3f + 1.4f * ease(.92f, 1.24f, t), .72f + std::min(.45f, 1.7f * ease(-.15f, .75f, t) - .25f * rnd(i, 5)), i);   // the last of it is in before the tunnels show
    }
    for (int i = 0; i < 26; ++i) {
      float k = std::fmod(t * (.70f + .3f * rnd(i, 1)) + rnd(i, 2), 1.f), side = rnd(i, 6) < .7f ? -1.f : 1.f;
      P3 p = bez({1.4f * (rnd(i, 3) - .5f), -1.0f + 2.0f * rnd(i, 4), 3.2f}, {side * .1f, -.7f + .8f * rnd(i, 4), 1.9f}, hole(side) + P3{.16f * (rnd(i, 7) - .5f), -.25f, .22f}, hole(side) + P3{.03f * (rnd(i, 8) - .5f), 0, .05f * (rnd(i, 9) - .5f)}, std::pow(k, 1.25f));
      pollen(c, p, lerp(.024f, .009f, k) * (.7f + .6f * rnd(i, 5)), t * 4 + i, ease(0, .08f, k) * (1 - ease(.88f, .96f, k)) * (1 - ease(1.0f, 1.18f, t)));
    }
  } else if (t < 7.9f) {
    float s1 = pulse(4.36f, 5.62f, .2f, t), s2 = pulse(6.40f, 7.75f, .2f, t);
    if (s1 > 0)
      for (int i = 0; i < 7; ++i) {
        Look l; l.tint = ICE; l.width = .055f + .035f * rnd(i, 1); l.speed = 2.7f; l.alpha = s1 * 1.7f; l.twist = 1.7f; l.glow = .12f;
        inhale(-1, {-1.25f - .35f * rnd(i, 2), -1.10f + .22f * i, 1.7f + .3f * rnd(i, 3)}, {-.75f, -.95f + .10f * i, 1.45f}, l, -.3f + 1.3f * ease(4.98f, 5.46f, t), 1.3f * ease(4.32f, 4.72f, t) + .02f * i, i);
      }
    if (s2 > 0) {
      Look l; l.tint = ICE; l.width = .013f; l.speed = 1.1f; l.alpha = s2 * 1.4f; l.twist = 1.0f; l.glow = .4f; l.dark = .85f; l.soft = .014f;
      P3 e = hole(1), u = up(1);
      for (int j = 0; j < 2; ++j)
        stream(c, [&](float k) {
          P3 p = k < .88f ? bez({1.35f, -.98f, 1.7f}, {.80f, -.55f, 1.5f}, e + P3{.10f, -.42f, .24f}, e, k / .88f) : lerp(e, u, (k - .88f) / .12f);
          float w = (1 - ease(.70f, .88f, k)) * .040f;
          return p + P3{w * .5f * std::sin(k * 31 - t * 13), w * std::sin(k * 37 - t * 16 + j * .5f), 0};
        }, l, t, -.3f + 1.3f * ease(7.35f, 7.75f, t), 1.3f * ease(6.38f, 7.05f, t), j);
    }
  } else {
    float calm = pulse(23.0f, 27.4f, .5f, t) * (.72f + .28f * std::max(0.f, std::sin(t * 1.9f + .4f)));
    if (calm > 0)
      for (int i = 0; i < 4; ++i) {                    // only the wide side: a thread at the near one would hang on the lip like a drip
        Look l; l.tint = lerp({.040f, .37f, .60f}, {1.6f, .8f, .55f}, h.lines); l.width = .052f; l.alpha = calm * 1.5f; l.speed = 1.3f; l.twist = 1.1f; l.glow = lerp(0.f, .10f, h.lines);
        l.dark = .86f; l.pale = lerp(.65f, 1.f, h.lines); l.full = lerp(.26f, 0.f, h.lines); l.pinch[0] = .60f; l.pinch[1] = .86f;
        inhale(-1, {-.8f + .12f * i, -.95f + .10f * i, 3.0f}, {-.2f, -.74f + .05f * i, 1.9f}, l, -.3f, 1.3f, i + 7, {-.022f, .030f, -.006f});
      }
    float outside = 1.35f * ease(20.02f, 20.75f, t), inside = 1.35f * ease(20.35f, 21.25f, t), fade = 1 - ease(22.35f, 22.75f, t);
    if (fade > 0) {
      P3 meet = onHead(h, {.30f, .47f, .34f});
      float near = land(21.15f, 22.0f, t), out = ease(20.75f, 21.5f, t);
      P3 left = c.cam.right * (-.17f * (1 - near)), right = c.cam.right * (.17f * (1 - near));
      P3 fg = meet + left + c.cam.up * (.10f * (1 - near)), fv = meet + right + c.cam.up * (-.02f * (1 - near));
      c.sprite(meet, .62f, 0, 0, [&](float u, float v, float, P3& col, float& al, float& add) { al = bell(std::hypot(u, v) * 2.0f) * .55f * out * fade; col = P3{1.6f, .62f, .40f}; add = .75f; });
      // the room behind the brow: dark, soft at its edge, lit by what grows in it
      c.sprite(meet, .45f, 0, 0, [&](float u, float v, float, P3& col, float& al, float&) { float q = std::hypot(u, v * 1.12f); al = (1 - ease(.62f, .98f, q)) * .90f * out * fade; col = lerp(P3{.34f, .05f, .16f}, P3{.10f, .012f, .06f}, ease(.0f, .9f, q)) + P3{1.5f, .40f, .22f} * (bell((q - .84f) * 8) * .55f); });
      for (int j = 0; j < 2; ++j) {
        float side = j ? -1.f : 1.f;                   // the fast side is still the one on the right of the cutaway
        Look l; l.tint = j ? ANISE : MINT; l.tint2 = j ? MINT * .8f : ANISE; l.width = j ? .040f : .085f; l.speed = 1.6f; l.alpha = fade * 2.1f; l.twist = 1.4f; l.glow = .08f; l.pinch[0] = .50f; l.pinch[1] = .85f;
        P3 e = hole(side);
        inhale(side, e + P3{side * .35f, -1.75f, 1.7f}, e + P3{side * .2f, -.95f, 1.05f}, l, -.3f, outside, j + 3);
        // Inside, it is a light under the skin: up the bridge of the nose, beside the eye, and behind the brow.
        const float x = j ? -.020f : .034f;
        const P3 way[6] = {{side * .070f, -.235f, .820f}, {j ? -.030f : .055f, -.100f, .825f}, {x, .060f, .765f}, {x, .200f, .690f}, {}, {}};
        P3 at[6];
        for (int i = 0; i < 4; ++i) at[i] = onHead(h, way[i]);
        at[5] = j ? fv : fg;
        at[4] = (at[3] + at[5]) * .5f + c.cam.up * .060f - c.cam.right * .045f;   // it turns into the brow in one bow
        auto under = [&](float k) {
          float q = clamp01(k) * 4.999f; int i = int(q); q -= i;
          P3 a_ = at[std::max(0, i - 1)], b_ = at[i], c_ = at[i + 1], d_ = at[std::min(5, i + 2)];
          P3 p = b_ + ((c_ - a_) + (a_ * 2.f - b_ * 5.f + c_ * 4.f - d_) * q + (b_ * 3.f - a_ - c_ * 3.f + d_) * (q * q)) * (.5f * q);
          return p + c.cam.right * (.005f * std::sin(k * 15 - t * 5 + j * 2));
        };
        Look seep; seep.veil = 1; seep.soft = 50; seep.twist = 0; seep.speed = 1.2f; seep.head = .16f; seep.tail = .22f;
        seep.tint = {.62f, .050f, .045f}; seep.width = j ? .046f : .070f; seep.alpha = fade * .95f; seep.glow = .10f;   // the flesh around it, lit through
        stream(c, under, seep, t, 0, inside, j + 5);
        seep.tint = lerp(j ? P3{.55f, .26f, 1.45f} : P3{.05f, 1.05f, .46f}, {1.5f, .55f, .32f}, .07f); seep.width = j ? .018f : .032f; seep.alpha = fade * 1.45f; seep.glow = .06f;
        stream(c, under, seep, t, 0, inside, j + 5);
      }
      float one = ease(21.45f, 22.0f, t);
      float pop = out * (1 + .10f * bell((t - 22.05f) * 6)), sway = .05f * std::sin(t * 1.5f);
      flower(c, fv, .24f * (1 + .10f * one), -.25f * (1 - near) + sway + .26f * one, .94f, pop, fade * .97f, .05f);
      flower(c, fg, .24f * (1 - .22f * one), .18f * (1 - near) - sway, .06f, pop, fade * lerp(.96f, .93f, one), .05f);
    }
    if (t > 26.9f) {                                   // the steam: one wide and one narrow scent
      P3 cup{0, h.cupY + .20f, h.cupZ};
      float a = ease(27.2f, 28.1f, t), in = ease(27.6f, 28.1f, t);
      for (int j = 0; j < 5; ++j) {
        bool mint = j < 3;
        float side = mint ? -1.f : 1.f;
        P3 e = hole(side), u = up(side);
        Look l; l.tint = mint ? MINT : ANISE; l.tint2 = mint ? MINT * .6f : ANISE; l.width = mint ? .085f : .020f; l.speed = mint ? 1.5f : .8f; l.alpha = a * (mint ? 1.5f : 2.2f); l.twist = 1.6f; l.glow = .06f;
        stream(c, [&](float k) {
          P3 s = cup + P3{(j - 2) * .05f, 0, (mint ? .06f : -.10f) + .03f * j};
          P3 p = k < .88f ? bez(s, s + P3{0, .30f, mint ? .30f : .02f}, e + P3{0, -.12f, mint ? .42f : .20f}, e, k / .88f) : lerp(e, u, (k - .88f) / .12f);
          float w = .035f * std::sin(k * PI);
          return p + P3{0, w * std::sin(k * 9 - t * 3.2f + j), w * std::cos(k * 8 - t * 2.7f + j * 1.7f)};
        }, l, t, -.2f, 1.3f * in, j + 11);
      }
      Look seep; seep.tint = ANISE; seep.tint2 = lerp(ANISE, {1.1f, .8f, 1.5f}, .2f); seep.width = .019f; seep.speed = .8f; seep.twist = .5f; seep.soft = 50; seep.glow = .25f; seep.alpha = 1.35f * h.glow; seep.tail = .5f; seep.head = .22f;
      stream(c, [&](float k) {                         // the narrow one again inside, slipping by the cushion, seen through the skin
        const P3 way[6] = {{.10f, -.315f, .845f}, {.14f, -.255f, .872f}, {.16f, -.175f, .885f}, {.15f, -.085f, .858f}, {.12f, .01f, .800f}, {.09f, .10f, .735f}};
        float x = clamp01(k) * 4.999f; int j = int(x); x -= j;
        P3 a_ = way[std::max(0, j - 1)], b_ = way[j], c_ = way[j + 1], d_ = way[std::min(5, j + 2)];
        P3 p = b_ + ((c_ - a_) + (a_ * 2.f - b_ * 5.f + c_ * 4.f - d_) * x + (b_ * 3.f - a_ - c_ * 3.f + d_) * (x * x)) * (.5f * x);
        p.z += .006f * std::sin(k * 14 - t * 4) + .010f * (h.cushion - .7f) * bell((k - .45f) * 3);
        return onHead(h, p);
      }, seep, t, 0, 1.15f * ease(27.95f, 28.55f, t), 17);
      for (int i = 0; i < 9; ++i) {                    // steam that nobody breathes in
        float k = std::fmod(t * .32f + rnd(i, 1), 1.f);
        mote(c, cup + P3{.2f * (rnd(i, 2) - .5f), .75f * k, .15f + .30f * k * (rnd(i, 3) + .3f)}, .03f + .05f * k, {.9f, .7f, .55f}, .10f * a * std::sin(k * PI));
      }
    }
  }
  for (int i = 0; i < 16; ++i) {                       // dust in the light of the window
    float k = std::fmod(t * .05f + rnd(i, 1), 1.f);
    P3 p = to + P3{(rnd(i, 2) - .5f) * 2.6f, -1.4f + 2.8f * k, (rnd(i, 3) - .5f) * 1.6f};
    mote(c, p, .008f + .012f * rnd(i, 4), {1.3f, .7f, .45f}, .22f * std::sin(k * PI));
  }

  // the gauge: two channels, and how much air ran through each
  float g = pulse(4.05f, 7.62f, .3f, t);
  if (t > 3 && t < 7.7f && g > 0) {
    float S = c.half / 540.f;
    for (int j = 0; j < 2; ++j) {
      float x0 = (j ? 565 : 150) * S, x1 = (j ? 890 : 475) * S, y0 = 352 * S, H = 44 * S, fill = j ? ease(6.45f, 7.15f, t) : ease(4.42f, 5.0f, t), amp = j ? .11f : .84f;
      for (int y = int(y0 - H * 1.3f); y <= int(y0 + H * 1.3f); ++y)
        for (int x = int(x0 - H); x <= int(x1 + H); ++x) {
          float q = std::clamp(x + .5f, x0 + 0.f, x1 + 0.f), dist_ = std::hypot(x + .5f - q, y + .5f - y0), px = 1.2f * S;
          float shell = 1 - ease(H - px, H + px, dist_), wall = shell * ease(H - 3.6f * S - px, H - 3.6f * S + px, dist_);
          if (shell <= 0) continue;
          c.put(x, y, {.05f, .010f, .035f}, shell * .55f * g, 0);
          float u = (x - x0) / (x1 - x0), v = (y + .5f - y0) / (H * amp), wob = j ? .5f * std::sin(u * 26 - t * 17) : .05f * std::sin(u * 9 - t * 8);
          float d = std::hypot(std::max({0.f, (x0 - x) / (H * amp), (x - lerp(x0, x1, fill)) / (H * amp)}), v + wob * (j ? 1.f : 1.f));
          float in = (1 - ease(.88f, 1.0f, d)) * ease(0.f, .06f, fill);
          float st = .5f + .5f * std::sin(v * 8 + std::sin(u * 7 - t * 7) * 1.6f), mv = .5f + .5f * std::sin(u * 20 - t * 16 + v * 2);
          c.put(x, y, lerp(P3{.30f, .72f, .88f}, P3{1.1f, 1.2f, 1.25f}, st * mv), in * g * .92f, .1f);
          c.put(x, y, {.95f, .62f, .55f}, wall * .75f * g, .2f);
        }
    }
  }
}

/** One frame: set A, set B, or both while one goes over into the other. */
void draw(Canvas& c, Canvas& spare, float t) {
  struct Over { float from, to; bool toNose; };
  const Over cuts[] = {{1.20f, 1.42f, true}, {3.02f, 3.22f, false}, {7.52f, 7.72f, true}, {20.08f, 20.34f, false}};
  bool nose = false;
  for (auto& o : cuts) {
    if (t >= o.to) { nose = o.toNose; continue; }
    if (t > o.from) {
      drawHead(o.toNose ? c : spare, t); drawNose(o.toNose ? spare : c, t);
      float k = ease(o.from, o.to, t);
      for (size_t i = 0; i < c.r.size(); ++i) { c.r[i] = lerp(c.r[i], spare.r[i], k); c.g[i] = lerp(c.g[i], spare.g[i], k); c.b[i] = lerp(c.b[i], spare.b[i], k); }
      return;
    }
    break;
  }
  if (nose) drawNose(c, t); else drawHead(c, t);
}

int main(int argc, char** argv) {
  if (argc < 5) { std::fprintf(stderr, "film <width> <height> <first frame> <frames> | film <width> <height> at <s,s,...>\n"); return 2; }
  int w = std::atoi(argv[1]), h = std::atoi(argv[2]);
  Canvas c(w, h), spare(w, h);
  std::vector<uint8_t> out;
  if (!std::strcmp(argv[3], "at")) {
    std::vector<float> times;
    for (char* p = std::strtok(argv[4], ","); p; p = std::strtok(nullptr, ",")) times.push_back(float(std::atof(p)));
    int cols = std::min<int>(argc > 5 ? std::atoi(argv[5]) : 6, times.size()), rows = (int(times.size()) + cols - 1) / cols;
    std::vector<uint8_t> all(size_t(w) * cols * h * rows * 3, 90);
    for (size_t i = 0; i < times.size(); ++i) {
      draw(c, spare, times[i]);
      c.develop(out, .92f, .55f, int(times[i] * 30));
      for (int y = 0; y < h; ++y) std::memcpy(&all[((size_t(i / cols) * h + y) * w * cols + (i % cols) * w) * 3], &out[size_t(y) * w * 3], w * 3);
    }
    std::printf("P6\n%d %d\n255\n", w * cols, h * rows);
    std::fwrite(all.data(), 1, all.size(), stdout);
    return 0;
  }
  int first = std::atoi(argv[3]), count = std::atoi(argv[4]);
  for (int i = first; i < first + count; ++i) {
    draw(c, spare, i / 30.f);
    c.develop(out, .92f, .55f, i);
    std::fwrite(out.data(), 1, out.size(), stdout);
  }
}
