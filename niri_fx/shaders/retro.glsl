// SPDX-License-Identifier: MIT
// Original recreations of the best known desktop effects of the Compiz years.
// Each motion is its own section, so an exported shader holds only the one in use.
@MATERIAL@
//@if GLIDE
// A stiff sheet tilts about its horizontal middle while it sinks away from the
// viewer. The camera looks at the middle, so both axes have an exact inverse.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    float angle = radians(@MATERIAL_ANGLE@) * q, c = cos(angle), s = sin(angle);
    float camera = 1.9 * max(size.x, size.y), away = camera * (0.12 + 0.34 * @RETRO_DEPTH@) * q;
    vec2 seen = px - size * 0.5;
    float below = camera * c - seen.y * s;
    if (below <= 0.0) return vec4(0.0);
    vec2 at;
    at.y = seen.y * (camera + away) / below;
    at.x = seen.x * (camera + away + at.y * s) / camera;
    vec4 color = fx_capture(at + size * 0.5, size);
    // The face turns away from the light as it tilts.
    color.rgb *= 1.0 - 0.35 * abs(s);
    return color * (1.0 - q * q * (1.5 - 0.5 * q));
}
//@end
//@if SPIN
// The window turns in place while it shrinks to a point.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    float angle = 6.2831853 * @RETRO_DEPTH@ * q, c = cos(angle), s = sin(angle);
    vec2 seen = (px - size * 0.5) / max(1.0 - q, 0.001);
    vec2 at = vec2(c * seen.x + s * seen.y, -s * seen.x + c * seen.y) + size * 0.5;
    return fx_capture(at, size) * (1.0 - smoothstep(0.55, 1.0, p));
}
//@end
//@if LAMP
// The lower edge is drawn into a narrow mouth below the window, then the whole
// sheet pours through it. Rows keep their order, so each output row has exactly
// one source row; the row's width only depends on how near it is to the mouth.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    float mouth = 62.0 * u, floor_y = size.y + 34.0 * u;
    if (px.y > floor_y) return vec4(0.0);
    float reach = p / 0.34, shape = 1.0 - pow(1.0 - min(reach, 1.0), 2.0);
    float slide = clamp((p - 0.2) / 0.8, 0.0, 1.0);
    slide = slide * slide * (1.6 - 0.6 * slide) * (floor_y + 4.0);
    // Stretch down to the mouth first; the sheet is then longer than the window.
    float length_y = mix(size.y, floor_y, shape);
    float row = (px.y - slide) * size.y / length_y;
    float depth = clamp(px.y / floor_y, 0.0, 1.0);
    // A steep S curve keeps the shoulders wide and the neck thin.
    float bend = 1.0 / (1.0 + exp(-9.0 * (depth - 0.56)));
    bend = (bend - 0.0064) / 0.9749;
    float wide = mix(size.x, mouth, shape * clamp(bend, 0.0, 1.0));
    float center = mix(size.x * 0.5, size.x * @MATERIAL_X@, shape * clamp(bend, 0.0, 1.0));
    // The wavy lamp swings from side to side on the way down.
    float sway = @RETRO_DEPTH@ * 0.17 * size.x * shape * sin(3.14159265 * depth) * sin(6.2831853 * (1.25 * depth - 1.1 * p));
    float squeeze = size.x / wide, across = (px.x - center - sway) * squeeze + size.x * 0.5;
    // Average neighbors where many columns share one pixel, or text shimmers.
    vec4 color = vec4(0.0);
    for (int i = 0; i < 4; i++) color += fx_capture(vec2(across + (float(i) - 1.5) * 0.25 * squeeze, row), size);
    color *= 0.25;
    // The sheet darkens where it curves into the neck.
    color.rgb *= 1.0 - 0.3 * shape * bend * (1.0 - 0.6 * abs(across / size.x - 0.5));
    return color * (1.0 - smoothstep(0.93, 1.0, p)) * clamp(floor_y - px.y, 0.0, 1.0);
}
//@end
//@if BEAM
// The picture closes toward its middle inside a curtain of tall light columns.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    vec2 middle = size * 0.5, half_open = middle * (1.0 - p);
    vec2 gap = half_open - abs(px - middle);
    float open_ = clamp(min(gap.x, gap.y) / (7.0 * u) + 0.5, 0.0, 1.0);
    if (p < 0.06) open_ = mix(1.0, open_, p / 0.06);
    vec4 color = fx_capture(px, size) * open_ * (1.0 - p * p);
    if (px.x < -26.0 * u || px.x > size.x + 26.0 * u) return color;
    // Every column belongs to a cell and is relit a few times with a new place,
    // height and brightness. Neighbors within two cells can reach this pixel.
    float cell = 13.0 * u, column = floor(px.x / cell), glow = 0.0;
    for (int i = -2; i <= 2; i++) {
        float id = column + float(i);
        for (int k = 0; k < 2; k++) {
            float seed = fx_hash(vec2(id, float(k) * 7.0 + 3.0)), clock = p * 4.2 + seed;
            float turn = floor(clock), age = fract(clock);
            vec2 r = fx_hash2(vec2(id + 31.0 * float(k), turn + 5.0));
            float x = (id + r.x) * cell, wide = (3.2 + 5.0 * r.y) * u * (1.0 - 0.5 * age);
            if (x < 0.0 || x > size.x) continue;
            float tall = middle.y * (1.0 - 0.86 * p) * (0.82 + 0.3 * r.y);
            float away = (px.x - x) / wide, end = abs(px.y - middle.y) / tall;
            glow += exp(-away * away) * (1.0 - smoothstep(0.35, 1.0, end)) * pow(1.0 - age, 1.4) * (0.35 + 0.65 * r.y);
        }
    }
    glow *= smoothstep(0.0, 0.12, p) * (1.0 - smoothstep(0.82, 1.0, p)) * @LIGHT_INTENSITY@;
    vec3 light = fx_edge_color() * min(glow * 0.62, 1.0) + vec3(1.0) * min(pow(glow, 3.0) * 0.12, 0.6);
    return fx_light(color, light, glow * 0.4);
}
//@end
//@if FIRE
// A level fire line eats the window from the top. Flames are soft sprites born
// on the line that rise and shrink; where they overlap red adds up to yellow.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    float burn = p / 0.86, line = burn * (size.y + 6.0 * u), below = px.y - line;
    vec4 color = fx_capture(px, size) * (p <= 0.0 ? 1.0 : clamp(below + 0.5, 0.0, 1.0));
    float lit = smoothstep(0.0, 0.05, p);
    color.rgb += color.a * mix(vec3(1.0, 0.32, 0.06), vec3(0.6), @RETRO_MIX@) * exp(-max(below, 0.0) / (26.0 * u)) * 0.35 * lit * @LIGHT_INTENSITY@;
    if (below > 34.0 * u || below < -250.0 * u || px.x < -50.0 * u || px.x > size.x + 50.0 * u) return color;
    // Births are spaced in time; a sprite lives for `life` and rises with `y`.
    const float BIRTHS = 46.0;
    float now = p * BIRTHS, cell = 15.0 * u, column = floor(px.x / cell), heat = 0.0;
    vec3 fire = vec3(0.0);
    for (int k = 0; k < 9; k++) {
        float turn = floor(now) - float(k), age = (now - turn) / 9.0, birth = turn / BIRTHS;
        if (birth < 0.0 || birth > 0.87) continue;
        float base = birth / 0.86 * (size.y + 6.0 * u);
        // Skip a whole birth row when this pixel is outside its rising band.
        float up = base - px.y, low = (-10.0 + 40.0 * age) * u, high = (26.0 + 170.0 * age) * u;
        if (up < low - 36.0 * u || up > high + 36.0 * u) continue;
        for (int i = -2; i <= 2; i++) {
            vec2 id = vec2(column + float(i), turn), r = fx_hash2(id), s = fx_hash2(id + 57.0);
            float x = (id.x + r.x) * cell + (s.x - 0.5) * 20.0 * u * age;
            if (x < 0.0 || x > size.x) continue;
            float rise = mix(low, high, r.y * r.y);
            float wide = (12.0 + 15.0 * s.y) * u * (1.0 - 0.6 * age);
            vec2 d = vec2(px.x - x, (up - rise) * 0.72) / wide;
            float spot = max(1.0 - dot(d, d), 0.0);
            spot *= spot * (1.0 - age) * (1.0 - age * 0.5);
            fire += mix(fx_edge_color(), clamp(abs(fract(s.x + vec3(0.0, 0.6666667, 0.3333333)) * 6.0 - 3.0) - 1.0, 0.0, 1.0), @RETRO_MIX@) * spot;
            heat += spot;
        }
    }
    float power = 0.8 * lit * @LIGHT_INTENSITY@ * (1.0 - smoothstep(0.93, 1.0, p));
    // Dense fire runs from its own color through yellow to white.
    fire = fire * power + vec3(1.0, 0.75, 0.3) * pow(heat * power, 2.0) * 0.2 * (1.0 - @RETRO_MIX@);
    return fx_light(color, min(fire, vec3(1.0)), heat * power * 0.75);
}
//@end
//@if DOMINO
// Rows of tiles topple one after another. A tile swings about its lower edge,
// shows its dark back and lands on the row below just as that row lets go.
vec4 retro_tile(vec2 id, vec2 at, vec2 count, vec2 cell, vec2 size, float p) {
    if (id.y < 0.0) return vec4(0.0);
    float order = id.y / count.y, jitter = 0.13 * fx_hash(vec2(id.x, 11.0));
    float turn = clamp((p - (order * 0.6 + jitter)) / 0.27, 0.0, 1.0);
    if (turn >= 1.0) return vec4(0.0);
    // Falling speeds up like a real tile, from almost standing to flat.
    turn *= mix(turn, 1.0, 0.25);
    float angle = 3.0 * turn, c = cos(angle), s = sin(angle), camera = 5.0 * cell.y;
    // Distance from the hinge as seen and along the tile; the exact inverse.
    float up = cell.y - at.y, below = camera * c + up * s;
    if (up * c < 0.0 || abs(below) < 0.001) return vec4(0.0);
    float along = up * camera / below;
    if (along < 0.0 || along > cell.y) return vec4(0.0);
    float near = camera / (camera - along * s), side = cell.x * 0.5 + (at.x - cell.x * 0.5) / near;
    float cover = clamp(cell.y - along + 0.5, 0.0, 1.0) * clamp(min(side, cell.x - side) + 1.0, 0.0, 1.0);
    if (turn <= 0.0) cover = 1.0;
    vec4 color = fx_capture(id * cell + clamp(vec2(side, cell.y - along), vec2(0.0), cell), size);
    // A flash as the face catches the light, then shade; the back stays dark.
    float light = 1.0 - 0.55 * s + 0.6 * @LIGHT_INTENSITY@ * exp(-pow((angle - 0.5) / 0.3, 2.0));
    if (c < 0.0) light = 0.34 + 0.25 * s;
    color.rgb = min(color.rgb * light, vec3(color.a));
    return color * cover * (1.0 - smoothstep(0.72, 1.0, turn));
}
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    vec2 count = max(floor(size / (vec2(50.0, 46.0) * u)), vec2(1.0)), cell = size / count;
    // The captured shadow and border leave first.
    vec4 rim = fx_outside(px, size) ? fx_capture(px, size) * (1.0 - smoothstep(0.0, 0.12, p)) : vec4(0.0);
    if (px.x < 0.0 || px.x > size.x || px.y < 0.0 || px.y > size.y + cell.y) return rim;
    vec2 id = floor(px / cell), at = px - id * cell;
    // Only the row above can hang into this cell, and it lies on top.
    vec4 under = id.y < count.y ? retro_tile(id, at, count, cell, size, p) : rim;
    vec4 over = retro_tile(id - vec2(0.0, 1.0), at + vec2(0.0, cell.y), count, cell, size, p);
    return over + under * (1.0 - over.a);
}
//@end
//@if FOLD
// Top and bottom close on the middle while the middle sinks back in a curve.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    vec2 seen = px - size * 0.5;
    float open_ = max(1.0 - p, 0.001), sink = 0.75 * @RETRO_DEPTH@ * sin(1.57079633 * p), row = seen.y / open_, near = 1.0;
    // Perspective narrows a row by its depth, which depends on the row itself.
    // The depth curve is flat in the middle, so a few passes settle the inverse.
    for (int i = 0; i < 5; i++) {
        float edge = min(abs(row) / (size.y * 0.5), 1.0);
        near = 1.0 / (1.0 + sink * (1.0 - pow(edge, 2.6)));
        row = seen.y / (open_ * near);
    }
    float slope = clamp(row / (size.y * 0.5), -1.0, 1.0);
    vec4 color = fx_capture(vec2(seen.x / near, row) + size * 0.5, size);
    color.rgb *= 1.0 - sink * (0.45 * (1.0 - slope * slope) + 0.3 * max(slope, 0.0));
    return color * (1.0 - smoothstep(0.25, 1.0, p));
}
//@end
//@if DREAM
// The picture sways in long waves and fades, like a film dream sequence.
vec4 retro_motion(vec2 px, vec2 size, float p, float q, float u) {
    float sway = 58.0 * @RETRO_DEPTH@ * u * p * (0.6 + 0.4 * p);
    px.x -= sway * sin(6.2831853 * (px.y / (210.0 * u) + 1.9 * p));
    return fx_capture(px, size) * (1.0 - smoothstep(0.1, 1.0, p));
}
//@end
@ACTION_ENTRY@
