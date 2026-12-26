// V81, "Why the sun goes red". Written for this film; no published shader code is used. The scattering
// ratios are the Rayleigh coefficients of the shaders skill's atmosphere library (Hillaire, EGSR 2020).
//
// Two pictures, both computed. The shore: each height of the sun's disk has its own air mass (Kasten and
// Young), and its color is what Rayleigh scattering leaves of white light through that much air. The
// globe: sunlight comes from the top of the frame, and every point of the air integrates how much air the
// light crossed to reach it, so the noon side turns out blue and the rim red with no color painted in.
// The air is drawn far thicker and denser than it is. Frame coordinates are 1080x1920, y down.

const float PI = 3.14159265;
const vec3 RAYLEIGH = vec3(5.802, 13.558, 33.1);
const vec2 CENTER = vec2(540.0, 1240.0);
const float R = 420.0, H = 130.0, HS = 34.0;
const float DEPTH = 0.0046;

float hash(float n) { return fract(sin(n * 91.3458) * 47453.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float n = i.x + i.y * 57.0;
    return mix(mix(hash(n), hash(n + 1.0), f.x), mix(hash(n + 57.0), hash(n + 58.0), f.x), f.y);
}
float fbm(vec2 p) { return 0.55 * noise(p) + 0.3 * noise(p * 2.1) + 0.15 * noise(p * 4.3); }
float seg(vec2 p, vec2 a, vec2 b) {
    vec2 q = p - a, d = b - a;
    return length(q - d * clamp(dot(q, d) / dot(d, d), 0.0, 1.0));
}
float cover(float d, float soft) { return 1.0 - smoothstep(-soft, soft, d); }

// ---------------------------------------------------------------- the shore

// Sunlight left after the air at `elevation` degrees.
vec3 sunlight(float elevation) {
    float e = max(elevation, 0.0);
    float airmass = 1.0 / (sin(radians(e)) + 0.50572 * pow(e + 6.07995, -1.6364));
    return exp(-RAYLEIGH * 0.008 * airmass);
}

// A child with a butterfly net, feet at the origin; `swing` turns the net. Returns coverage.
float child(vec2 p, float swing) {
    float d = length(p - vec2(0.0, -208.0)) - 36.0;
    d = min(d, seg(p, vec2(-8.0, -232.0), vec2(-34.0, -250.0)) - 9.0);
    d = min(d, seg(p, vec2(0.0, -168.0), vec2(-6.0, -92.0)) - 30.0);
    d = min(d, seg(p, vec2(-12.0, -92.0), vec2(-34.0, 0.0)) - 13.0);
    d = min(d, seg(p, vec2(0.0, -92.0), vec2(26.0, 0.0)) - 13.0);
    vec2 hand = vec2(52.0, -178.0) + 10.0 * vec2(sin(swing), cos(swing));
    d = min(d, seg(p, vec2(2.0, -158.0), hand) - 11.0);
    d = min(d, seg(p, vec2(-6.0, -156.0), hand - vec2(22.0, -20.0)) - 10.0);
    vec2 along = vec2(sin(swing), -cos(swing));
    vec2 ring = hand + along * 190.0;
    d = min(d, seg(p, hand - along * 30.0, ring) - 5.0);
    float net = cover(d, 1.2);
    vec2 q = p - ring - along * 52.0;
    vec2 local = vec2(dot(q, vec2(-along.y, along.x)), dot(q, along));
    float hoop = abs(length(local / vec2(58.0, 52.0)) - 1.0) * 52.0 - 5.0;
    net = max(net, cover(hoop, 1.2));
    float inside = cover((length(local / vec2(58.0, 52.0)) - 1.0) * 52.0, 1.0);
    float mesh = max(cover(abs(fract((local.x + local.y) / 17.0) - 0.5) * 17.0 - 7.2, 1.0),
                     cover(abs(fract((local.x - local.y) / 17.0) - 0.5) * 17.0 - 7.2, 1.0));
    return max(net, inside * mesh * 0.75);
}

vec3 shore(vec2 p, float t, float elevation, float swing) {
    const float HORIZON = 1180.0, RADIUS = 370.0;
    vec2 sun = vec2(560.0, HORIZON - 190.0 + 16.0 * t);
    float perDegree = RADIUS * 2.0 / 4.0;
    vec3 low = sunlight(elevation);
    vec3 glow = low * vec3(1.0, 1.1, 1.6) + vec3(0.02, 0.0, 0.01);
    vec3 color;
    bool water = p.y > HORIZON;
    vec2 q = p;
    if (water) {
        float depth = p.y - HORIZON;
        float wave = sin(depth * 0.11 - t * 2.6) + 1.6 * (fbm(vec2(p.x * 0.012 - t * 0.2, depth * 0.09 + t)) - 0.5) * 2.0;
        q = vec2(p.x + wave * (6.0 + depth * 0.13), HORIZON - depth * 0.85 - 6.0 * wave);
    }
    float up = clamp((HORIZON - q.y) / HORIZON, 0.0, 1.0);
    color = mix(vec3(0.55, 0.16, 0.055), vec3(0.20, 0.045, 0.085), smoothstep(0.0, 0.28, up));
    color = mix(color, vec3(0.028, 0.017, 0.065), smoothstep(0.22, 0.85, up));
    float r = length(q - sun);
    color += glow * (0.55 * exp(-max(r - RADIUS, 0.0) / 120.0) + 0.16 * exp(-max(r - RADIUS, 0.0) / 450.0));
    // Each height of the disk is seen through its own air.
    float height = (HORIZON - q.y) / perDegree;
    vec3 face = sunlight(height) * vec3(2.3, 2.6, 3.0);
    float granule = 0.94 + 0.12 * fbm((q - sun) * 0.045 + t * 0.15);
    float limb = 0.62 + 0.38 * sqrt(max(1.0 - r * r / (RADIUS * RADIUS), 0.0));
    color = mix(color, face * granule * limb, cover(r - RADIUS, 1.5));
    float band = fbm(vec2(q.x * 0.0035 - t * 0.03, q.y * 0.03));
    color = mix(color, vec3(0.16, 0.035, 0.06) + 0.35 * glow * exp(-r / 500.0),
                smoothstep(0.55, 0.72, band) * smoothstep(0.02, 0.10, up) * (1.0 - smoothstep(0.30, 0.48, up)) * 0.85);
    if (water) {
        float depth = p.y - HORIZON;
        color *= 0.62 - 0.30 * clamp(depth / 700.0, 0.0, 1.0);
        float column = exp(-pow((p.x - sun.x) / (150.0 + depth * 0.35), 2.0));
        float spark = smoothstep(0.62, 0.86, fbm(vec2(p.x * 0.03, depth * 0.16 - t * 3.0)));
        color += glow * column * spark * 0.9;
    }
    // The rock the child stands on, and the child.
    float rock = p.y - (1390.0 + 0.0007 * pow(p.x - 190.0, 2.0) + 26.0 * (fbm(vec2(p.x * 0.02, 3.0)) - 0.5));
    float dark = max(cover(-rock, 1.5), child((p - vec2(215.0, 1394.0)) / 1.28, swing));
    return mix(color, vec3(0.012, 0.006, 0.014), dark);
}

// ---------------------------------------------------------------- the globe

float air(vec2 p) {
    float h = length(p - CENTER) - R;
    return h < 0.0 || h > H ? 0.0 : exp(-h / HS) * (1.0 - smoothstep(H * 0.7, H, h));
}

// Air the light has crossed to reach `p`, coming down from the top; huge where the planet shades it.
float crossed(vec2 p) {
    float dx = p.x - CENTER.x, top = R + H;
    if (abs(dx) >= top) return 0.0;
    if (abs(dx) < R && p.y > CENTER.y) return 4000.0;
    float from = CENTER.y - sqrt(top * top - dx * dx);
    if (p.y <= from) return 0.0;
    float step_ = (p.y - from) / 20.0, sum = 0.0;
    for (int i = 0; i < 20; i++) sum += air(vec2(p.x, from + (float(i) + 0.5) * step_)) * step_;
    return sum;
}

vec3 kept(float depth) { return exp(-RAYLEIGH / RAYLEIGH.g * DEPTH * depth); }

vec2 onGlobe(float theta, float radius) { return CENTER - radius * vec2(sin(theta), cos(theta)); }

// A person standing on the globe at `theta`, about `size` pixels tall.
float person(vec2 p, float theta, float size, float raise) {
    vec2 up = -vec2(sin(theta), cos(theta)), side = vec2(-up.y, up.x);
    vec2 q = p - onGlobe(theta, R);
    vec2 l = vec2(dot(q, side), dot(q, up)) / size;
    float d = length(l - vec2(0.0, 0.84)) - 0.15;
    d = min(d, seg(l, vec2(0.0, 0.64), vec2(0.0, 0.34)) - 0.10);
    d = min(d, seg(l, vec2(0.0, 0.34), vec2(-0.14, 0.0)) - 0.055);
    d = min(d, seg(l, vec2(0.0, 0.34), vec2(0.14, 0.0)) - 0.055);
    d = min(d, seg(l, vec2(0.0, 0.62), vec2(-0.26, 0.40 + 0.55 * raise)) - 0.045);
    d = min(d, seg(l, vec2(0.0, 0.62), vec2(0.26, 0.40 + 0.55 * raise)) - 0.045);
    return d * size;
}

// The six colors the beam is made of, and the wavelength of each in micrometers.
const vec3 HUE[6] = vec3[6](vec3(0.20, 0.10, 1.00), vec3(0.00, 0.45, 1.00), vec3(0.00, 0.90, 0.45),
                            vec3(0.85, 0.95, 0.00), vec3(1.00, 0.50, 0.00), vec3(1.00, 0.04, 0.03));
const float WAVE[6] = float[6](0.440, 0.480, 0.520, 0.570, 0.610, 0.660);

// `theta` is where the viewer stands, `front` how far down the light has come, `shed` shows the falling
// blue, `other` the second person, under the blue.
vec3 globe(vec2 p, float t, float theta, float front, float shed, float other) {
    vec3 color = vec3(0.008, 0.008, 0.026);
    vec2 cell = floor(p / 46.0);
    float star = hash(cell.x * 13.0 + cell.y * 171.0);
    color += step(0.8, star) * cover(length(p - (cell + vec2(hash(star), hash(star + 2.0))) * 46.0) - 1.6, 1.0) * (0.25 + 0.2 * sin(t * 2.0 + star * 40.0));
    // The sun, past the top of the frame, and its light coming straight down.
    float high = length(p - vec2(540.0, -380.0));
    color += vec3(1.0, 0.93, 0.80) * (cover(high - 470.0, 2.0) * 1.3 + 0.35 * exp(-max(high - 470.0, 0.0) / 130.0));
    float rays = smoothstep(0.75, 1.0, sin(p.x * 0.085)) * smoothstep(0.55, 1.0, sin(p.y * 0.02 - t * 9.0 + floor(p.x * 0.085 / 6.2832) * 2.4));
    color += vec3(0.9, 0.85, 0.75) * rays * 0.10 * step(length(p - CENTER), 2000.0) * (1.0 - smoothstep(560.0, 700.0, p.y));

    float rad = length(p - CENTER);
    vec2 n = (p - CENTER) / rad;
    float density = air(p);
    if (density > 0.0 || (rad < R + H && rad >= R)) {
        float depth = crossed(p);
        vec3 light = kept(depth);
        vec3 scattered = light * RAYLEIGH / RAYLEIGH.b;
        // The light that gets through dusk colors the air it crosses.
        vec3 through = light * (1.0 - light.b) * 0.55;
        color += (scattered * 1.55 + through) * pow(density, 0.6) * 1.05 * (1.0 - smoothstep(CENTER.y - 40.0, CENTER.y + 150.0, p.y));
    }
    color += vec3(0.06, 0.09, 0.18) * cover(abs(rad - R - 5.0) - 3.0, 1.5) * smoothstep(CENTER.y - 40.0, CENTER.y + 120.0, p.y);
    if (rad < R) {
        // The planet turns under the light: the ground turns with the viewer.
        float c = cos(theta), s = sin(theta);
        vec2 g = mat2(c, s, -s, c) * (p - CENTER);
        float land = smoothstep(0.52, 0.56, fbm(g * 0.012 + 7.0));
        float cloud = smoothstep(0.55, 0.8, fbm(g * 0.02 + vec2(t * 0.05, 40.0)));
        vec3 ground = mix(vec3(0.012, 0.10, 0.24), vec3(0.055, 0.20, 0.09), land);
        ground = mix(ground, vec3(0.55, 0.58, 0.65), cloud * 0.6);
        vec3 dayLight = kept(crossed(CENTER + n * (R + 1.0)));
        float day = smoothstep(-0.05, 0.5, -n.y);
        float inner = smoothstep(R * 0.55, R, rad);
        color = ground * (0.10 + 0.95 * day * mix(vec3(1.0), dayLight, 0.7));
        color += vec3(0.10, 0.28, 0.75) * inner * inner * day * 0.55;
    }
    // The beam to the viewer: six colors side by side, each thinned by the air it has crossed.
    vec2 me = onGlobe(theta, R);
    float x = p.x - me.x;
    float endY = me.y - 40.0 * cos(theta);
    float side_ = R * sin(theta);
    float startY = CENTER.y - sqrt((R + H) * (R + H) - side_ * side_);
    // How much of its air the light has for this viewer, against the most it ever has, at sunset.
    float most = crossed(vec2(CENTER.x - R, CENTER.y));
    float amount = crossed(me) / most;
    // A dark lane behind the beam, so that a color that is gone is seen to be gone.
    if (p.y < endY) color *= 1.0 - 0.7 * cover(abs(x) - 62.0, 12.0) * smoothstep(0.0, 25.0, front - p.y) * smoothstep(startY - 60.0, startY, p.y);
    if (abs(x) < 57.0 && p.y < endY) {
        int i = clamp(int((x + 54.0) / 18.0), 0, 5);
        float offset = -45.0 + 18.0 * float(i);
        // Spread evenly along the measured path, where the real air takes most at the very end, so that the
        // colors are seen to go one after another.
        float along = clamp((p.y - startY) / (endY - startY), 0.0, 1.0);
        float share = pow(0.55 / WAVE[i], 4.0);
        float left = exp(-1.12 * share / pow(0.55 / 0.66, 4.0) * amount * along);
        // A color thins away as the air takes it.
        float stripe = cover(abs(x - offset) - 7.5 * smoothstep(0.12, 0.5, left), 1.0) * smoothstep(0.0, 25.0, front - p.y);
        float flow = 0.82 + 0.18 * sin(p.y * 0.05 - t * 14.0 + float(i));
        color = mix(color, HUE[i] * flow * 1.05, stripe * smoothstep(0.13, 0.21, left));
    }
    // What falls out of the beam: each mote leaves where the blue was lost and drifts off it.
    if (shed > 0.0) {
        float lowest = min(front, endY);
        for (int k = 0; k < 90; k++) {
            float seed = float(k) * 7.31;
            float born = hash(seed);
            float from = mix(startY, endY, 0.08 + 0.55 * born);
            if (from > lowest) continue;
            float age = fract(t * (0.35 + 0.25 * hash(seed + 1.0)) + hash(seed + 2.0));
            float dir = hash(seed + 3.0) < 0.5 ? -1.0 : 1.0;
            vec2 at = vec2(me.x + dir * (20.0 + age * (60.0 + 150.0 * hash(seed + 4.0))), from + age * (hash(seed + 5.0) - 0.3) * 150.0);
            // While the second person stands under the blue, some of it goes down to them.
            vec2 them = onGlobe(0.66, R + 100.0);
            if (k < 34 && other > 0.0) at = mix(vec2(me.x, endY - 40.0 - 200.0 * born), them + 55.0 * vec2(hash(seed + 6.0) - 0.5, hash(seed + 7.0) - 0.5), age) + vec2(0.0, -60.0 * sin(age * PI));
            float d = length(p - at);
            vec3 blue = mix(vec3(0.15, 0.45, 1.0), vec3(0.45, 0.2, 1.0), hash(seed + 8.0));
            color += blue * shed * sin(age * PI) * (cover(d - 6.0, 2.0) * 0.95 + 0.25 * exp(-d / 14.0));
        }
    }
    // How much air this light crosses on its way to the viewer, and, beside it, how much it was at noon.
    if (shed > 0.0) {
        float top = R + H, side = R * sin(theta);
        float a = CENTER.y - sqrt(top * top - side * side), b = me.y;
        float bx = me.x - 84.0;
        float mark = min(seg(p, vec2(bx, a), vec2(bx, b)), min(seg(p, vec2(bx - 16.0, a), vec2(bx + 16.0, a)), seg(p, vec2(bx - 16.0, b), vec2(bx + 16.0, b))));
        color = mix(color, vec3(1.0), cover(mark - 4.0, 1.0) * shed);
        float old = seg(p, vec2(bx + 30.0, b - H), vec2(bx + 30.0, b));
        float dash = step(0.4, fract(p.y / 22.0));
        color = mix(color, vec3(0.75, 0.8, 0.9), cover(old - 3.0, 1.0) * dash * smoothstep(0.3, 0.9, theta));
    }
    // The viewer, and whoever stands under the blue.
    vec3 lit = kept(crossed(onGlobe(theta, R + 3.0)));
    float a = person(p, theta, 82.0, 0.0);
    color = mix(color, vec3(0.02, 0.01, 0.02), cover(a, 1.2));
    color += lit * cover(abs(a - 2.5) - 1.8, 1.2) * 1.2;
    if (other > 0.0) {
        float b = person(p, 0.66, 108.0, 0.15);
        color = mix(color, vec3(0.62, 0.78, 1.0), cover(b, 1.2) * other);
        color += vec3(0.1, 0.35, 1.0) * other * 0.55 * exp(-length(p - onGlobe(0.66, R + 90.0)) / 75.0);
    }
    return color;
}

// Under somebody else's sky: the same light overhead, seen from the ground.
vec3 noon(vec2 p, float t, float arrive) {
    float up = clamp((1480.0 - p.y) / 1480.0, 0.0, 1.0);
    vec3 color = mix(vec3(0.42, 0.66, 0.92), vec3(0.02, 0.17, 0.62), pow(up, 0.8));
    float high = length(p - vec2(850.0, 130.0));
    float spokes = 0.7 + 0.3 * sin(atan(p.y - 130.0, p.x - 850.0) * 14.0 + t);
    color = mix(color, vec3(1.0, 0.9, 0.45), cover(high - 105.0, 2.0));
    color += vec3(1.0, 0.85, 0.45) * 0.55 * spokes * exp(-max(high - 105.0, 0.0) / 120.0);
    float cloud = smoothstep(0.56, 0.8, fbm(vec2(p.x * 0.004 + t * 0.05, p.y * 0.008)));
    color = mix(color, vec3(0.9, 0.93, 0.98), cloud * 0.7 * smoothstep(0.1, 0.3, up) * (1.0 - smoothstep(0.75, 0.9, up)));
    for (int k = 0; k < 110; k++) {
        float seed = float(k) * 3.17;
        float age = fract(t * (0.16 + 0.1 * hash(seed)) + hash(seed + 1.0));
        vec2 at = vec2(hash(seed + 2.0) * 1080.0 + 40.0 * sin(age * 6.0 + seed), age * 1450.0 - 40.0);
        float d = length((p - at) * vec2(1.0, 0.22));
        color += vec3(0.2, 0.55, 1.0) * arrive * (cover(d - 7.0, 3.0) * 0.6 + 0.2 * exp(-d / 16.0));
    }
    float hill = p.y - (1420.0 - 130.0 * exp(-pow((p.x - 640.0) / 420.0, 2.0)) + 20.0 * fbm(vec2(p.x * 0.01, 9.0)));
    color = mix(color, mix(vec3(0.05, 0.22, 0.05), vec3(0.015, 0.07, 0.03), clamp(hill / 400.0, 0.0, 1.0)), cover(-hill, 1.5));
    // Somebody lying on the hill, one knee up, pointing at the sky.
    vec2 q = p - vec2(640.0, 1288.0);
    float d = length(q - vec2(-118.0, -26.0)) - 34.0;
    d = min(d, seg(q, vec2(-90.0, -12.0), vec2(20.0, -6.0)) - 26.0);
    d = min(d, seg(q, vec2(20.0, -6.0), vec2(78.0, -90.0)) - 15.0);
    d = min(d, seg(q, vec2(78.0, -90.0), vec2(122.0, -2.0)) - 13.0);
    d = min(d, seg(q, vec2(20.0, -2.0), vec2(150.0, 4.0)) - 14.0);
    d = min(d, seg(q, vec2(-62.0, -20.0), vec2(-30.0, -170.0 - 6.0 * sin(t * 3.0))) - 11.0);
    return mix(color, vec3(0.015, 0.02, 0.06), cover(d, 1.2));
}

// ---------------------------------------------------------------- the cuts

// Zoom about `at`: what was at `at` stands at `to`, `k` times larger.
vec2 camera(vec2 p, vec2 at, vec2 to, float k) { return at + (p - to) / k; }

vec3 frame(vec2 p, float t) {
    if (t < 4.6) {
        // Two sweeps of the net, both empty.
        float swing = 0.5 + 0.75 * sin(smoothstep(0.2, 1.3, t) * 2.0 * PI) - 1.3 * smoothstep(2.6, 3.0, t) + 1.3 * smoothstep(3.3, 4.2, t);
        float zoom = 1.0 + 0.012 * t;
        return shore(camera(p, vec2(540.0, 1100.0), vec2(540.0, 1100.0), zoom), t, 1.7 - 0.22 * t, swing);
    }
    if (t < 16.0) {
        float theta = 0.5 * PI * smoothstep(8.0, 12.4, t);
        float front = mix(-60.0, 1300.0, smoothstep(4.8, 6.6, t));
        float shed = smoothstep(6.2, 7.0, t);
        // Pull back from the light to the planet, then close on the grazing ray.
        float near = smoothstep(12.3, 13.4, t);
        float k = mix(1.0, 1.75, near);
        vec2 at = mix(vec2(540.0, 960.0), vec2(150.0, 1090.0), near);
        vec2 to = mix(vec2(540.0, 960.0), vec2(410.0, 930.0), near);
        return globe(camera(p, at, to, k), t, theta, front, shed, 0.0);
    }
    if (t < 18.3) {
        float swing = 0.2 + 0.15 * sin(t * 1.4);
        return shore(camera(p, vec2(560.0, 1050.0), vec2(560.0, 1050.0), 1.1 - 0.015 * (t - 15.8)), t - 7.0, 0.35 - 0.14 * (t - 15.8), swing);
    }
    if (t < 21.0) {
        float near = smoothstep(18.3, 19.4, t);
        float k = mix(1.0, 1.5, near);
        vec2 at = mix(vec2(540.0, 960.0), vec2(250.0, 930.0), near);
        vec2 to = mix(vec2(540.0, 960.0), vec2(520.0, 900.0), near);
        return globe(camera(p, at, to, k), t, 0.5 * PI, 1300.0, 1.0, smoothstep(18.5, 19.2, t));
    }
    return noon(p, t, smoothstep(21.0, 21.8, t));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float scale = 1080.0 / iResolution.x;
    vec2 p = vec2(fragCoord.x, iResolution.y - fragCoord.y) * scale;
    vec3 color = frame(p, iTime);
    color *= 1.0 - 0.22 * pow(length((p - vec2(540.0, 960.0)) / vec2(900.0, 1400.0)), 2.0);
    color += (hash(dot(fragCoord, vec2(1.0, 113.0)) + float(iFrame)) - 0.5) / 255.0;
    fragColor = vec4(clamp(color, 0.0, 1.0), 1.0);
}
