// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V64: two people, one shower, two rainbows. x is right, y up, z away from the sun, in meters.
// The bow is every direction about 42 degrees from the line out of an eye that runs away from the sun
// (Descartes' angle), so it is computed per eye; the rain is a thin curtain 30 m ahead, which gives the
// bow a place on the ground. Drops light only while they fall across that angle.

const float SUN = radians(12.0);
const vec3 AXIS = vec3(0.0, -0.20791, 0.97815);
const float CURTAIN = 30.0;
const float TREE_X = 27.4, STACK_X = 35.4, APART = 8.0;
const float EYE = 1.55;
const vec3 HERS = vec3(1.0, 0.82, 0.1), HIS = vec3(0.2, 0.85, 1.0);

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + 1.0), f.x), f.y);
}
float ease(float a, float b, float t) { return smoothstep(a, b, t); }

// Her and his places along x.
float herX(float t) { return -1.3 * ease(17.6, 18.8, t) * (1.0 - step(24.6, t)) - 1.3 * step(24.6, t); }
float hisX(float t) { return mix(APART, 0.0, ease(16.3, 18.8, t)); }
// Whose eye the story camera follows: hers, then his.
float eyeX(float t) {
    if (t >= 24.6) return 0.0;
    if (t < 9.2) return APART * ease(3.5, 6.0, t);
    return hisX(t);
}
// How far the camera is from the story view toward the high one.
float high(float t) {
    return ease(9.1, 10.7, t) * (1.0 - ease(15.6, 16.4, t)) + ease(20.7, 21.6, t) * (1.0 - ease(24.3, 24.9, t));
}

vec3 spectrum(float degrees_) {
    float u = clamp((degrees_ - 40.4) / 2.2, 0.0, 1.0);
    vec3 c = mix(vec3(0.45, 0.15, 0.9), vec3(0.1, 0.45, 1.0), ease(0.0, 0.25, u));
    c = mix(c, vec3(0.1, 0.9, 0.35), ease(0.25, 0.45, u));
    c = mix(c, vec3(1.0, 0.92, 0.1), ease(0.45, 0.65, u));
    c = mix(c, vec3(1.0, 0.45, 0.05), ease(0.65, 0.8, u));
    return mix(c, vec3(1.0, 0.08, 0.08), ease(0.8, 1.0, u));
}

float segment(vec2 p, vec2 a, vec2 b) {
    vec2 d = b - a;
    return length(p - a - d * clamp(dot(p - a, d) / dot(d, d), 0.0, 1.0));
}

struct Camera { vec3 at, right, up, ahead; float spread; };

Camera camera(float t) {
    float h = high(t);
    vec3 story = vec3(eyeX(t) - 0.75, 1.9, -3.4);
    float yaw = radians(27.0), pitch = radians(10.0);
    vec3 at = mix(story, vec3(3.0, 8.5, -16.0), h);
    float y = mix(yaw, radians(1.5), h), p = mix(pitch, radians(2.5), h);
    Camera c;
    c.at = at;
    c.ahead = vec3(sin(y) * cos(p), sin(p), cos(y) * cos(p));
    c.right = normalize(vec3(cos(y), 0.0, -sin(y)));
    c.up = cross(c.ahead, c.right);
    c.spread = mix(0.75, 0.66, h);
    return c;
}

// A point of the world on the frame, in units of half its height; z < 0 is behind the camera.
vec3 project(Camera c, vec3 p) {
    vec3 v = p - c.at;
    float z = dot(v, c.ahead);
    return vec3(vec2(dot(v, c.right), dot(v, c.up)) / (z * c.spread), z);
}

// A line of the world, drawn `width` half-heights wide.
float line3(Camera c, vec2 uv, vec3 a, vec3 b, float width) {
    vec3 p = project(c, a), q = project(c, b);
    if (p.z < 0.5 || q.z < 0.5) return 0.0;
    return 1.0 - smoothstep(width - 0.0015, width + 0.0015, segment(uv, p.xy, q.xy));
}

// A person in a hooded raincoat seen from behind: `q` from the feet, `size` their height against 1.7 m,
// `toward` where the arm points once `raise` is 1. Returns the coverage of coat and arm, legs, and face.
vec3 person(vec2 q, float size, vec2 toward, float raise) {
    vec2 p = q / size;
    float hood = min(length(p - vec2(0.0, 1.53)) - 0.21, segment(p, vec2(0.0, 1.62), vec2(-0.06, 1.77)) - 0.07);
    float w = mix(0.34, 0.19, clamp((p.y - 0.6) / 0.7, 0.0, 1.0));
    float coat = max(abs(p.x) - w, max(0.6 - p.y, p.y - 1.28));
    coat = min(coat, segment(p, vec2(-0.08, 1.24), vec2(0.08, 1.24)) - 0.13);
    vec2 shoulder = vec2(0.17, 1.22);
    vec2 reach = normalize(mix(vec2(0.22, -1.0), normalize(toward - shoulder * size), raise));
    vec2 hand = shoulder + reach * 0.66;
    float arm = min(segment(p, shoulder, hand) - 0.085, segment(p, vec2(-0.18, 1.22), vec2(-0.33, 0.72)) - 0.08);
    float tip = min(length(p - hand - reach * 0.07) - 0.065, segment(p, hand, hand + reach * 0.2) - 0.026 * raise);
    float legs = min(segment(p, vec2(-0.11, 0.66), vec2(-0.14, 0.09)), segment(p, vec2(0.11, 0.66), vec2(0.14, 0.09))) - 0.085;
    float face = max(length(p - vec2(0.09, 1.51)) - 0.14, hood + 0.035);
    return vec3(min(hood, min(coat, arm)) * size, min(legs, tip) * size, max(face, -(p.x - 0.11)) * size);
}

vec3 storyBow(vec3 col, vec3 rd, float amount) {
    float angle = degrees(acos(clamp(dot(rd, AXIS), -1.0, 1.0)));
    float main_ = ease(40.0, 40.9, angle) * (1.0 - ease(42.2, 43.0, angle));
    float second = ease(49.8, 50.8, angle) * (1.0 - ease(52.6, 53.6, angle));
    col *= 1.0 + amount * (0.16 * (1.0 - ease(36.0, 41.0, angle)) - 0.12 * ease(43.0, 44.0, angle) * (1.0 - ease(49.0, 50.0, angle)));
    col = mix(col, spectrum(angle) * 1.05 + 0.06, amount * 0.82 * main_);
    return mix(col, spectrum(92.4 - angle + 0.0) * 0.9 + 0.1, amount * 0.22 * second);
}

vec3 landscape(Camera c, vec3 rd, float t, float story) {
    // Sky: a dark storm ahead, lit from low behind.
    float e = max(rd.y, 0.0);
    vec3 col = mix(vec3(0.42, 0.47, 0.57), vec3(0.09, 0.12, 0.22), ease(0.0, 0.6, e));
    vec2 cloud = rd.xz / (rd.y + 0.18);
    col *= 0.8 + 0.4 * (noise(cloud * 1.3 + t * 0.03) * 0.65 + noise(cloud * 3.7 - t * 0.05) * 0.35);
    float far = rd.y < 0.0 ? -c.at.y / rd.y : 1e9;
    float curtain = rd.z > 0.0 ? (CURTAIN - c.at.z) / rd.z : 1e9;
    // Far hills.
    float a = atan(rd.x, rd.z);
    float ridge = 0.035 + 0.05 * noise(vec2(a * 5.0, 1.0)) + 0.012 * noise(vec2(a * 23.0, 4.0));
    if (rd.y < ridge && far > 200.0) col = vec3(0.09, 0.14, 0.16) + 0.05 * (ridge - rd.y);
    if (far < 1e8) {
        vec3 p = c.at + rd * far;
        float n = noise(p.xz * 0.45) * 0.6 + noise(p.xz * 2.3) * 0.4 * exp(-far * 0.03);
        col = mix(vec3(0.07, 0.17, 0.04), vec3(0.42, 0.52, 0.09), n);
        col = mix(col, vec3(0.2, 0.28, 0.24), 1.0 - exp(-far * 0.006));
        // The shadow of an eye's head, which the bow circles.
        col *= 1.0 - 0.5 * (1.0 - ease(0.25, 0.6, length((p.xz - vec2(herX(t), EYE / tan(SUN))) * vec2(1.0, 0.45))));
        col *= 1.0 - 0.5 * (1.0 - ease(0.25, 0.6, length((p.xz - vec2(hisX(t), EYE / tan(SUN))) * vec2(1.0, 0.45))));
    }
    // The bow is in the drops: none where the ground is nearer than the curtain.
    col = storyBow(col, rd, story * (far > curtain ? 1.0 : ease(CURTAIN * 0.7, CURTAIN * 1.1, far)));
    // The tree and the haystack stand in the curtain.
    if (curtain < far) {
        vec2 q = (c.at + rd * curtain).xy;
        vec2 d = (q - vec2(TREE_X, 0.0)) / 1.4;
        float wobble = 0.7 * (noise(q * 1.4) - 0.5) + 0.3 * (noise(q * 4.0) - 0.5);
        float crown = min(length(d - vec2(0.0, 4.6)) - 2.3, min(length(d - vec2(-1.6, 3.6)) - 1.6, length(d - vec2(1.5, 3.8)) - 1.7)) + wobble;
        float trunk = segment(d, vec2(0.0, 0.0), vec2(0.0, 3.0)) - 0.35;
        float tree = min(crown, trunk);
        vec3 leaf = mix(vec3(0.015, 0.07, 0.04), vec3(0.12, 0.26, 0.07), noise(q * 2.5) * ease(2.0, 7.0, d.y));
        col = mix(col, leaf, (1.0 - ease(-0.03, 0.05, tree)));
        vec2 s = (q - vec2(STACK_X, 0.0)) / 1.35;
        float stack = max(length(s * vec2(0.8, 0.65)) - 2.3, -s.y) + 0.25 * (noise(q * vec2(7.0, 2.0)) - 0.5);
        vec3 straw = mix(vec3(0.55, 0.34, 0.05), vec3(1.0, 0.72, 0.18), noise(q * vec2(9.0, 2.5))) * (0.6 + 0.12 * s.y);
        col = mix(col, straw, 1.0 - ease(-0.03, 0.05, stack));
        // The bow shines in the rain in front of the two of them.
        col = storyBow(col, rd, story * 0.3 * (1.0 - ease(-0.03, 0.4, min(tree, stack))));
    }
    return col;
}

// The drops of the curtain, lit for an eye where they cross its angle.
vec3 drops(Camera c, vec3 col, vec3 rd, float t, vec3 eye, float amount, vec3 tint) {
    if (rd.z <= 0.0) return col;
    vec2 q = (c.at + rd * (CURTAIN - c.at.z) / rd.z).xy;
    if (q.y < 0.0 || q.y > 34.0) return col;
    const float CELL = 0.62;
    float column = floor(q.x / CELL);
    float fall = q.y + 2.0 * t + 13.0 * hash(vec2(column, 3.0));
    vec2 cell = vec2(column, floor(fall / CELL));
    vec2 offset = (vec2(hash(cell), hash(cell + 17.0)) - 0.5) * 0.4;
    vec2 local = vec2(q.x / CELL - column, fract(fall / CELL)) - 0.5 - offset;
    vec2 center = q - local * CELL;
    float angle = degrees(acos(dot(normalize(vec3(center, CURTAIN) - eye), AXIS)));
    float lit = ease(39.7, 40.5, angle) * (1.0 - ease(42.6, 43.4, angle));
    float r = length(local * vec2(1.0, 0.85)) * CELL;
    col += vec3(0.09, 0.11, 0.15) * amount * (1.0 - ease(0.05, 0.12, r));
    vec3 hue = spectrum(angle);
    col = mix(col, hue * 1.1 + 0.08, amount * lit * (1.0 - ease(0.21, 0.27, r)));
    col += hue * amount * lit * 0.25 * exp(-r * r * 14.0);
    return col;
}

// The one drop that is followed: it falls through her old place in the bow and goes dark.
vec3 tagged(Camera c, vec3 col, vec2 uv, float t, float amount) {
    float x = -9.0;
    float along = 43.3;
    // Height of the band's middle at x, for the eye at the origin.
    vec3 d = vec3(0.0);
    float lo = 6.0, hi = 30.0;
    for (int i = 0; i < 18; i++) {
        float mid = 0.5 * (lo + hi);
        d = normalize(vec3(x, mid - EYE, CURTAIN));
        if (degrees(acos(dot(d, AXIS))) > 41.5) hi = mid; else lo = mid;
    }
    float y = lo + 2.0 * (22.9 - t);
    float angle = degrees(acos(dot(normalize(vec3(x, y - EYE, CURTAIN)), AXIS)));
    float lit = ease(39.7, 40.5, angle) * (1.0 - ease(42.6, 43.4, angle));
    vec3 p = project(c, vec3(x, y, CURTAIN));
    float r = length(uv - p.xy);
    vec3 hue = mix(vec3(0.35, 0.4, 0.5), spectrum(angle) * 1.1 + 0.08, lit);
    col = mix(col, hue, amount * (1.0 - ease(0.017, 0.02, r)));
    col = mix(col, vec3(1.0), amount * (1.0 - ease(0.0025, 0.0045, abs(r - 0.045))));
    return col;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    float t = iTime;
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / (0.5 * iResolution.y);
    float px = 2.0 / iResolution.y;
    Camera c = camera(t);
    vec3 rd = normalize(c.ahead + c.spread * (uv.x * c.right + uv.y * c.up));
    float h = high(t);
    float story = 1.0 - ease(0.0, 0.6, h);
    vec3 col = landscape(c, rd, t, story);
    col *= 1.0 - 0.45 * h;

    vec3 her = vec3(herX(t), EYE, 0.0), him = vec3(hisX(t), EYE, 0.0);
    bool second = t > 18.0;
    // The second time up, only his eye is asked: he stands where she stood.
    if (second) {
        col = drops(c, col, rd, t, vec3(0.0, EYE, 0.0), h, HIS);
    } else {
        col = drops(c, col, rd, t, her, h, HERS);
        col = drops(c, col, rd, t, him, h * ease(11.0, 11.6, t), HIS);
    }

    // Falling streaks, two depths.
    for (int i = 0; i < 2; i++) {
        float k = float(i);
        vec2 g = vec2(uv.x * (38.0 + 30.0 * k) + uv.y * 3.0, uv.y * (4.0 + 2.0 * k) + t * (9.0 + 4.0 * k));
        float n = hash(floor(g) + 7.0 * k);
        float streak = step(0.82, n) * (1.0 - ease(0.05, 0.16, abs(fract(g.x) - 0.5))) * sin(3.14159 * fract(g.y));
        col += vec3(0.5, 0.6, 0.75) * streak * (0.13 - 0.05 * k) * (1.0 - 0.6 * h);
    }

    // Seeing lines: the head's shadow line, and rays to the drops that light for each.
    float lines = h * ease(10.4, 11.0, t);
    for (int who = 0; who < 2; who++) {
        vec3 eye = who == 0 ? her : him;
        vec3 tint = who == 0 ? HERS : HIS;
        float on = lines * (who == 0 ? 1.0 : ease(11.0, 11.8, t));
        if (second) {
            if (who == 0) continue;
            eye = vec3(0.0, EYE, 0.0);
            on = h;
        }
        // To the ground: the line away from the sun, dashed, ending in the head's shadow.
        vec3 shadow = eye + AXIS * (EYE / sin(SUN));
        float dash = step(0.45, fract(length(uv - project(c, eye).xy) * 24.0));
        col = mix(col, tint, on * ease(12.3, 13.0, t) * dash * line3(c, uv, eye, shadow, 0.006));
        for (int k = -1; k <= 1; k++) {
            float x = eye.x + float(k) * 9.0;
            float lo = 6.0, hi = 30.0;
            for (int i = 0; i < 14; i++) {
                float mid = 0.5 * (lo + hi);
                if (degrees(acos(dot(normalize(vec3(x, mid, CURTAIN) - eye), AXIS))) > 41.5) hi = mid; else lo = mid;
            }
            col = mix(col, tint, on * 0.7 * line3(c, uv, eye, vec3(x, lo, CURTAIN), 0.0028));
        }
    }
    if (t > 20.7) col = tagged(c, col, uv, t, h);

    // The marks of where each bow comes down.
    float storyOnly = 1.0 - ease(0.0, 0.3, h);
    for (int who = 0; who < 2; who++) {
        float x = who == 0 ? TREE_X : STACK_X;
        float on = storyOnly * (who == 0 ? ease(0.5, 0.9, t) : ease(6.2, 6.7, t) * (1.0 - ease(16.3, 17.0, t)));
        vec3 p = project(c, vec3(x, 0.0, CURTAIN));
        vec2 d = (uv - p.xy) * vec2(1.0, 2.6);
        float pulse = 0.13 + 0.008 * sin(6.0 * t);
        col = mix(col, vec3(0.0), on * 0.5 * (1.0 - ease(0.014, 0.018, abs(length(d) - pulse))));
        col = mix(col, who == 0 ? HERS : HIS, on * (1.0 - ease(0.008, 0.012, abs(length(d) - pulse))));
    }

    // The two, nearest last. An arm points at what the line of sight to its landmark crosses.
    for (int who = 0; who < 2; who++) {
        float x = who == 0 ? herX(t) : hisX(t);
        if (abs(rd.z) < 1e-4) continue;
        float dist = -c.at.z / rd.z;
        if (dist <= 0.0) continue;
        vec2 q = (c.at + rd * dist).xy - vec2(x, 0.0);
        float size = who == 0 ? 0.95 : 1.08;
        vec3 mark = who == 0 ? vec3(TREE_X, 6.0, CURTAIN) : vec3(t < 16.0 ? STACK_X : TREE_X, t < 16.0 ? 2.5 : 6.0, CURTAIN);
        vec2 toward = (c.at + (mark - c.at) * (-c.at.z / (mark.z - c.at.z))).xy - vec2(x, 0.0);
        float raise = who == 0 ? ease(0.15, 0.75, t) * (1.0 - ease(3.3, 3.9, t))
                               : ease(6.3, 6.9, t) * (1.0 - ease(8.9, 9.4, t)) + ease(19.0, 19.5, t) * (1.0 - ease(20.6, 21.0, t));
        vec3 d = person(q, size, toward, raise);
        float aa = dist * c.spread * px;
        vec3 coat = (who == 0 ? HERS : HIS) * (0.55 + 0.25 * ease(0.5, 1.6, q.y));
        float out_ = min(d.x, d.y);
        col = mix(col, vec3(0.02), 1.0 - ease(0.025, 0.025 + aa, out_));
        col = mix(col, coat, 1.0 - ease(-aa, aa, d.x));
        col = mix(col, vec3(0.62, 0.42, 0.30), 1.0 - ease(-aa, aa, d.z));
        col = mix(col, d.y < d.x && q.y > 0.9 * size ? vec3(0.62, 0.42, 0.30) : vec3(0.03, 0.04, 0.06), (1.0 - ease(-aa, aa, d.y)) * step(0.0, d.x));
    }

    col *= 1.0 - 0.18 * dot(uv * vec2(0.9, 0.45), uv * vec2(0.9, 0.45));
    col += (hash(fragCoord + fract(t)) - 0.5) / 255.0;
    fragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
