/*
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/.
 */
/** Triangles to a sheet of depth, direction, and paint coordinates, sixteen pixels at a time, seen by an eye or by the sun. */
#pragma once
#include <omp.h>
#include "paint.h"

/** A corner: where it is, which way its surface looks, and its place on the material in centimeters. */
struct Vert { P3 p, n; float u, v; };
/** A surface of one material; `obj` keeps things apart that must have an ink line between them. */
struct Mesh {
  std::vector<Vert> v;
  std::vector<int> t;
  int mat = 0, obj = 0;
  void quad(int a, int b, int c, int d) { for (int i : {a, b, c, a, c, d}) t.push_back(i); }
  /** Directions from the triangles, for a surface that was only given places. */
  void normals(P3 inside_out = {0, 0, 0}) {
    for (Vert& x : v) x.n = {};
    for (size_t i = 0; i < t.size(); i += 3) {
      P3 n = cross(v[t[i + 1]].p - v[t[i]].p, v[t[i + 2]].p - v[t[i]].p);
      for (int j = 0; j < 3; ++j) v[t[i + j]].n = v[t[i + j]].n + n;
    }
    for (Vert& x : v) { x.n = unit(x.n); if (inside_out.x > 0 && dot(x.n, x.p - P3{0, 0, inside_out.z}) < 0) x.n = x.n * -1; }
  }
};

/** An eye: `f` is how many frame widths of 1080 a unit at distance one covers; `flat` looks along parallel rays. */
struct Eye {
  P3 at, right, up, fwd;
  float f = 1;
  bool flat = false;
  static Eye look(P3 from, P3 to, float wide_deg, P3 top = {0, 0, 1}) {
    Eye e; e.at = from; e.fwd = unit(to - from); e.right = unit(cross(e.fwd, top)); e.up = cross(e.right, e.fwd);
    e.f = .5f / std::tan(wide_deg * .00872665f);
    return e;
  }
};

/** What the eye meets first at each pixel: one over its distance, its direction, material place, and material and object. */
struct Seen {
  int w = 0, h = 0, stride = 0;
  std::vector<float> iz, nx, ny, nz, u, v, id;
  void size(int W, int H, bool deep_only = false) {
    if (w == W && h == H) return;
    w = W; h = H; stride = (W + 47) / 16 * 16;
    iz.resize(size_t(stride) * h);
    if (!deep_only) for (auto* p : {&nx, &ny, &nz, &u, &v, &id}) p->resize(iz.size());
  }
};

/** Draws meshes into `s`; `mirror` turns the world over at the water, `deep` keeps only the depth (larger is nearer). */
inline void draw(Seen& s, const std::vector<const Mesh*>& all, const Eye& e, bool mirror = false, bool deep = false) {
  struct Dot { float x, y, z; };
  static std::vector<std::vector<Dot>> at;
  at.resize(std::max(at.size(), all.size()));
  float k = e.f * s.w, cx = s.w * .5f, cy = s.h * .5f;
#pragma omp parallel for schedule(dynamic, 1)
  for (int m = 0; m < int(all.size()); ++m) {
    at[m].resize(all[m]->v.size());
    for (size_t i = 0; i < at[m].size(); ++i) {
      P3 p = all[m]->v[i].p;
      if (mirror) p.z = -p.z - .5f;
      P3 d = p - e.at;
      float z = dot(d, e.fwd);
      if (e.flat) at[m][i] = {cx + dot(d, e.right) * k, cy - dot(d, e.up) * k, 1000 - z};
      else { float q = z > 1.2f ? 1 / z : -1; at[m][i] = {cx + dot(d, e.right) * k * q, cy - dot(d, e.up) * k * q, q}; }
    }
  }
  const int strips = 16;
  const F lane(_mm512_setr_ps(.5f, 1.5f, 2.5f, 3.5f, 4.5f, 5.5f, 6.5f, 7.5f, 8.5f, 9.5f, 10.5f, 11.5f, 12.5f, 13.5f, 14.5f, 15.5f));
#pragma omp parallel for schedule(dynamic, 1)
  for (int strip = 0; strip < strips; ++strip) {
    int top = s.h * strip / strips, end = s.h * (strip + 1) / strips;
    std::fill(s.iz.begin() + size_t(top) * s.stride, s.iz.begin() + size_t(end) * s.stride, 0.f);
    if (!deep) std::fill(s.id.begin() + size_t(top) * s.stride, s.id.begin() + size_t(end) * s.stride, 0.f);
    for (size_t m = 0; m < all.size(); ++m) {
      const Mesh& q = *all[m];
      const float tag = float(q.mat + 32 * q.obj);
      for (size_t i = 0; i < q.t.size(); i += 3) {
        const Dot &a = at[m][q.t[i]], &b = at[m][q.t[i + 1]], &c = at[m][q.t[i + 2]];
        float y0 = std::min({a.y, b.y, c.y}), y1 = std::max({a.y, b.y, c.y});
        if (y1 < top || y0 > end) continue;
        float x0 = std::min({a.x, b.x, c.x}), x1 = std::max({a.x, b.x, c.x});
        if (x1 < 0 || x0 > s.w || a.z <= 0 || b.z <= 0 || c.z <= 0) continue;
        float area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
        if (std::fabs(area) < 1e-6f) continue;
        float r = 1 / area;
        // Weights of b and c, linear over the picture.
        float bx = (c.y - a.y) * r, by = -(c.x - a.x) * r, ccx = -(b.y - a.y) * r, ccy = (b.x - a.x) * r;
        int from = std::max(top, int(y0 - .5f)), to = std::min(end - 1, int(y1 + .5f)), l = std::max(0, int(x0 - .5f)), g = std::min(s.w - 1, int(x1 + .5f));
        const Vert &A = q.v[q.t[i]], &B = q.v[q.t[i + 1]], &C = q.v[q.t[i + 2]];
        for (int y = from; y <= to; ++y)
          for (int x = l; x <= g; x += 16) {
            F X = F(float(x) - a.x) + lane; float Y = y + .5f - a.y;
            F wb = X * F(bx) + F(Y * by), wc = X * F(ccx) + F(Y * ccy), wa = F(1.f) - wb - wc;
            M in = _mm512_cmp_ps_mask(vmin(wa, vmin(wb, wc)).v, _mm512_set1_ps(-1e-4f), _CMP_GE_OQ);
            if (!in) continue;
            float* z = &s.iz[size_t(y) * s.stride + x];
            F d = wa * F(a.z) + wb * F(b.z) + wc * F(c.z);
            in &= d > F(_mm512_loadu_ps(z));
            if (!in) continue;
            _mm512_mask_storeu_ps(z, in, d.v);
            if (deep) continue;
            size_t o = size_t(y) * s.stride + x;
            auto put = [&](std::vector<float>& p, float fa, float fb, float fc) { _mm512_mask_storeu_ps(&p[o], in, (wa * F(fa) + wb * F(fb) + wc * F(fc)).v); };
            put(s.nx, A.n.x, B.n.x, C.n.x); put(s.ny, A.n.y, B.n.y, C.n.y); put(s.nz, A.n.z, B.n.z, C.n.z);
            put(s.u, A.u, B.u, C.u); put(s.v, A.v, B.v, C.v);
            _mm512_mask_storeu_ps(&s.id[o], in, _mm512_set1_ps(tag));
          }
      }
    }
  }
}
