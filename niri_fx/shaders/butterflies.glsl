// SPDX-License-Identifier: MIT
// Original butterfly flight: the window crumbles along a soft front and lifts off as butterflies wearing its colors.
@MATERIAL@
@FAST_NOISE@
// Coverage of one butterfly in body units: wings reach about one unit from the
// body. `x` is already mirrored and unfolded. Second value: distance inside the rim.
vec2 fly_wing(vec2 q) {
    vec2 a = q - vec2(0.50, -0.36), b = q - vec2(0.36, 0.36);
    a = vec2(0.86 * a.x - 0.51 * a.y, 0.51 * a.x + 0.86 * a.y);
    b = vec2(0.80 * b.x + 0.60 * b.y, -0.60 * b.x + 0.80 * b.y);
    float upper = 1.0 - length(a / vec2(0.56, 0.37)), lower = 1.0 - length(b / vec2(0.41, 0.29));
    float rim = max(upper * 0.40, lower * 0.31);
    return vec2(rim, upper * 0.40 > lower * 0.31 ? 1.0 : 0.0);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    if (px.x < -230.0 * u || px.x > size.x + 230.0 * u || px.y < -330.0 * u || px.y > size.y + 60.0 * u) return vec4(0.0);
    float angle = radians(@MATERIAL_ANGLE@);
    vec2 dir = vec2(-sin(angle), cos(angle)), middle = size * 0.5;
    float span = abs(dir.x) * size.x + abs(dir.y) * size.y, reach = 60.0 * u;
    // The front crosses the window before the flight ends, leaving time to clear.
    float front = mix(-reach, span + reach, smoothstep(0.0, 1.0, p / 0.78) * 0.4 + min(p / 0.78, 1.0) * 0.6);
    float along = dot(px - middle, dir) + span * 0.5;
    float ragged = (fx_field(px / (52.0 * u) + 4.0) - 0.5) * 78.0 + (fx_field(px / (15.0 * u) + 9.0) - 0.5) * 30.0;
    float d = (along - front) / u + ragged;
    vec4 color = fx_capture(px, size);
    if (fx_outside(px, size)) color *= 1.0 - smoothstep(0.0, 0.25, p);
    float heat = smoothstep(0.0, 0.08, p);
    color.rgb += fx_edge_color() * color.a * exp(-max(d, 0.0) / 9.0) * 0.55 * heat * power;
    color.rgb = min(color.rgb, vec3(color.a));
    vec4 result = color * smoothstep(-1.0, 1.0, d);
    // Butterflies live on four sheets drifting along different headings. A cell
    // is wide enough for one butterfly plus its sway, so one lookup per sheet
    // is exact. Each appears where the front has just passed.
    float lift = p * (0.45 + 0.55 * p), ending = 1.0 - smoothstep(0.86, 1.0, p);
    for (int i = 0; i < 4; i++) {
        float layer = float(i), cell = (60.0 + 15.0 * layer) * u, skew = 0.45 + 0.8 * layer, time = p * (15.0 - 1.6 * layer);
        vec2 drift = vec2((layer - 1.5) * 92.0 * (mod(layer, 2.0) < 0.5 ? 1.0 : -1.0), -(240.0 + 60.0 * layer)) * lift * u;
        // Each sheet has its own turned lattice, so no rows or columns show.
        mat2 lattice = mat2(cos(skew), sin(skew), -sin(skew), cos(skew));
        vec2 s = (px - drift - middle) * lattice, id = floor(s / cell);
        vec2 r = fx_rand2(id + layer * 31.0), k = fx_rand2(id * 1.7 + layer * 17.0 + 5.0);
        vec2 home = middle + lattice * ((id + 0.34 + 0.32 * k) * cell);
        vec2 sway = vec2(sin(time * 0.62 + r.x * 6.28), cos(time * 0.81 + r.y * 6.28)) * 0.05 * cell;
        vec2 at = home + sway + drift;
        // Age in pixels travelled by the front since it met this butterfly.
        float passed = (front - dot(at - middle, dir) - span * 0.5) / u - (r.x - 0.5) * 60.0;
        vec2 root = home + drift * 0.35;
        if (passed <= 0.0 || r.y > 0.86 || any(lessThan(root, vec2(-0.3 * cell))) || any(greaterThan(root, size + 0.3 * cell))) continue;
        float grown = smoothstep(0.0, 46.0, passed), radius = cell * (0.27 + 0.05 * r.x) * grown * (1.0 - 0.3 * p);
        if (radius < 0.6) continue;
        float turn = (k.y - 0.5) * 1.5 + 0.35 * sin(time * 0.5 + r.y * 9.0) + drift.x / (260.0 * u);
        float c = cos(turn), n = sin(turn);
        vec2 q = (px - at) / radius;
        q = vec2(c * q.x + n * q.y, -n * q.x + c * q.y);
        // Wings fold about the body. The far wing is a little shorter: a tilted view.
        float beat = 0.5 + 0.5 * sin(time * (2.1 + 0.9 * k.x) + r.x * 6.28);
        float fold = mix(0.24, 1.0, beat) * (q.x * (k.y - 0.5) > 0.0 ? 1.0 : 0.84);
        vec2 w = vec2(abs(q.x) / fold, q.y + abs(q.x) * (1.0 - beat) * 0.35);
        vec2 wing = fly_wing(w);
        float pixel = 1.0 / radius, cover = smoothstep(0.0, 1.6 * pixel, wing.x);
        float body = smoothstep(1.6 * pixel, 0.0, length(vec2(q.x, max(abs(q.y + 0.02) - 0.34, 0.0))) - 0.055);
        // Soft shadow on whatever lies below.
        float under = clamp(1.0 - length((px - at - vec2(5.0, 12.0) * u) / (radius * vec2(0.95 * fold + 0.2, 0.9))), 0.0, 1.0);
        float shade = under * under * 0.34 * grown * ending;
        // Wings cut from a see-through place cast a lighter shadow, or none.
        if (shade > 0.0) shade *= fx_capture(clamp(root, vec2(1.0), size - 1.0), size).a;
        result = vec4(result.rgb * (1.0 - shade), result.a + (1.0 - result.a) * shade * 0.7);
        if (cover + body <= 0.0) {
            continue;
        }
        vec2 patch_at = clamp(root + vec2(w.x * sign(q.x), w.y) * radius * 1.35, vec2(1.0), size - 1.0);
        vec4 print = fx_capture(patch_at, size);
        // Wings keep the window's picture, lifted toward the glow color so dark
        // windows still release visible butterflies.
        float veins = smoothstep(0.05, 0.0, abs(fract(atan(w.y + 0.02, w.x + 0.05) * 2.6) - 0.5) - 0.02) * 0.16;
        vec3 tint = fx_edge_color() * mix(0.8, 1.1, k.y) + vec3(0.30, 0.18, 0.24) * (k.x - 0.35);
        // Plain dark or white areas take the glow color; colorful ones keep theirs.
        float vivid = max(print.r, max(print.g, print.b)) - min(print.r, min(print.g, print.b));
        float dim = 1.0 - smoothstep(0.15, 0.5, vivid);
        vec3 wings = mix(print.rgb * 1.1, clamp(tint, 0.0, 1.0) * print.a, clamp((0.22 + 0.62 * dim) * (0.7 + 1.5 * wing.x) * power, 0.0, 0.95));
        wings *= 0.72 + 0.42 * beat - veins;
        float border = 1.0 - smoothstep(0.035, 0.075, wing.x);
        wings *= 1.0 - 0.72 * border;
        float dots = border * smoothstep(0.35, 0.6, sin(atan(w.y, w.x) * 15.0)) * step(0.018, wing.x);
        wings += dots * 0.55 * print.a;
        float solid = max(cover, body) * grown * ending;
        vec3 look = mix(wings, vec3(0.06, 0.05, 0.07) * print.a, body);
        result = vec4(min(look, vec3(print.a)), print.a) * solid + result * (1.0 - print.a * solid);
    }
    // A little glittering dust where the window has just let go.
    vec2 g = px / u + vec2(sin(p * 9.0) * 6.0, p * -70.0);
    vec2 grain = floor(g / 7.0), h = fx_rand2(grain);
    float dust = step(0.8, h.x) * smoothstep(1.5, 0.3, length(g - (grain + 0.25 + 0.5 * h.yx) * 7.0));
    dust *= smoothstep(-70.0, -4.0, d) * step(d, 0.0) * heat * fx_inside(px, size) * (0.4 + 0.6 * sin(p * 40.0 + h.y * 30.0) * sin(p * 40.0 + h.y * 30.0));
    if (dust > 0.0) dust *= fx_capture(px, size).a;
    return fx_light(result, mix(vec3(1.0), fx_edge_color(), 0.6) * dust * power * ending, dust * 0.8 * ending);
}
