// SPDX-License-Identifier: MIT
// Original paper folding: the window folds in perspective into a paper plane, which glides away.
@MATERIAL@
// A flap turns about a crease. A point `s` beyond the crease appears at
// s cos(a) / (1 - s sin(a) / D) and rises toward the viewer; this is the exact
// inverse. Returns the distance along the paper and the perspective scale.
vec2 fold_flap(float seen, float angle, float distance) {
    float c = cos(angle), s = sin(angle), below = distance * c + seen * s;
    float along = abs(below) < 0.001 ? -1.0 : seen * distance / below;
    return vec2(along, distance / max(distance - along * s, 0.001));
}
// The back of the sheet: tinted paper with a faint trace of the picture.
vec4 fold_back(vec2 at, vec2 size, float light) {
    vec4 page = fx_capture(at, size);
    vec3 paper = mix(vec3(0.97, 0.96, 0.94), fx_edge_color(), 0.85 * @EDGE_SATURATION@);
    float grain = (fx_noise(at / 2.4) - 0.5) * 0.035 + (fx_noise(at / 23.0) - 0.5) * 0.03;
    // Washi print: overlapping wave scales, drawn as thin pale rings.
    vec2 wave = at / (34.0 * fx_unit(size));
    float ring = 0.0, first = floor((wave.y + 0.5) * 4.0);
    for (int i = 0; i < 4; i++) {
        float row = first - float(i);
        float reach = 2.0 * length(vec2(fract(wave.x + 0.5 * mod(row, 2.0)) - 0.5, wave.y - row * 0.25));
        if (reach >= 1.0) continue;
        ring = smoothstep(0.45, 0.8, abs(fract(reach * 3.0 + 0.5) - 0.5) * 2.0);
        break;
    }
    paper = mix(paper, mix(vec3(1.0, 0.97, 0.88), paper, 0.45), ring * 0.55);
    vec3 body = mix(paper * page.a, page.rgb, 0.05);
    return vec4(clamp(body * (light + grain), 0.0, page.a), page.a);
}
float fly_start(float t) { return smoothstep(0.0, 0.4, t); }
float fold_ease(float t) { t = clamp(t, 0.0, 1.0); return t * t * (3.0 - 2.0 * t); }
float fold_box(vec2 at, vec2 box, float blur) {
    vec2 e = smoothstep(vec2(-blur), vec2(blur), min(at, box - at));
    return e.x * e.y;
}
vec4 fold_over(vec4 top, vec4 under, float cover) {
    top *= cover;
    return top + under * (1.0 - top.a);
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@, D = 2.1 * max(size.x, size.y);
    const float PI = 3.14159265359;
    float one = fold_ease(p / 0.27), two = fold_ease((p - 0.25) / 0.21), three = fold_ease((p - 0.44) / 0.18);
    float toss = clamp((p - 0.58) / 0.42, 0.0, 1.0), fly = toss * toss * (1.5 - 0.5 * toss);
    // Keep the shrinking packet centered: every fold halves one side.
    vec2 middle = size * 0.5;
    vec2 center = middle - vec2(0.25 * one, 0.25 * two) * size;
    // The plane flies along a circular arc, so its heading is the arc's angle.
    // A small dip first gathers momentum.
    float bend = radians(@MATERIAL_ANGLE@), turn = 1.15 * fly, spin = turn + bend * fly_start(toss);
    vec2 arc = vec2(1.0 - cos(turn), -sin(turn)) * 470.0 * u;
    arc = vec2(cos(bend) * arc.x - sin(bend) * arc.y, sin(bend) * arc.x + cos(bend) * arc.y);
    arc.y += 22.0 * u * sin(min(toss * 2.6, 1.0) * PI);
    float zoom = mix(1.0, 0.42, fly), c = cos(spin), n = sin(spin), wings = smoothstep(0.0, 0.35, toss);
    vec2 q = px - middle - arc;
    q = vec2(c * q.x + n * q.y, -n * q.x + c * q.y) / zoom;
    // Raising the wings narrows the plane and sweeps their tips back.
    q.x /= mix(1.0, 0.66, wings);
    q.y -= abs(q.x) * 0.22 * wings;
    q += center;
    float held = smoothstep(0.0, 0.10, p), soft = 0.7 / zoom;
    // See-through paper casts a lighter shadow, or none.
    float paper = fx_capture(middle, size).a;
    vec4 result = vec4(0.0);
    if (p < 0.2 && fx_outside(q, size)) result = fx_capture(q, size) * (1.0 - smoothstep(0.0, 0.11, p));
    // Shadow of the packet on the desktop, wider and softer as it lifts.
    vec2 box = size * vec2(0.5 + 0.5 * max(cos(PI * one), 0.0), 0.5 + 0.5 * max(cos(PI * two), 0.0));
    float lift = (10.0 + 34.0 * toss) * u;
    float shadow = fold_box(q - vec2(0.25, 0.7) * lift, box, lift * 1.6) * 0.34 * paper * held * (1.0 - smoothstep(0.0, 0.2, three));
    result = vec4(result.rgb, result.a + (1.0 - result.a) * shadow);
    float halfway = size.x * 0.5, waist = size.y * 0.5, quarter = size.x * 0.25;
    // Stage one: the right half turns over the left, showing its paper back.
    if (one < 0.999) {
        float angle = PI * one;
        if (q.x <= halfway || one <= 0.0) {
            vec4 page = fx_capture(q, size);
            float gap = (halfway - q.x) / (halfway * (0.15 + 1.1 * one));
            page.rgb *= 1.0 - 0.55 * sin(angle * 0.5) * exp(-gap * gap * 2.0) * smoothstep(0.0, 0.35, one);
            result = fold_over(page, result, fx_inside(q, size));
        }
        vec2 flap = fold_flap(q.x - halfway, angle, D);
        vec2 at = vec2(halfway + flap.x, middle.y + (q.y - middle.y) / flap.y);
        if (flap.x > 0.0 && flap.y > 0.0) {
            float light = 0.62 + 0.38 * abs(cos(angle)) + 0.12 * power * exp(-pow((one - 0.62) / 0.12, 2.0));
            vec4 side = one < 0.5 ? fx_capture(at, size) * vec4(vec3(mix(1.0, 0.6, sin(angle))), 1.0) : fold_back(at, size, light);
            result = fold_over(side, result, fx_inside(at, size));
        }
        return result;
    }
    // Later stages fold the packet. Every visible face is a paper back; each
    // lookup unfolds the layers to the place on the sheet it came from.
    vec4 page = vec4(0.0);
    float cover = 0.0;
    if (two < 0.999) {
        float angle = PI * two;
        vec2 packet = vec2(halfway, size.y);
        if (q.y <= waist || two <= 0.0) {
            page = fold_back(vec2(size.x - q.x, q.y), size, 1.0);
            float gap = (waist - q.y) / (waist * (0.15 + 1.1 * two));
            page.rgb *= 1.0 - 0.5 * sin(angle * 0.5) * exp(-gap * gap * 2.0) * smoothstep(0.0, 0.35, two);
            result = fold_over(page, result, fx_inside(q, packet));
        }
        vec2 flap = fold_flap(q.y - waist, angle, D);
        vec2 at = vec2(quarter + (q.x - quarter) / flap.y, waist + flap.x);
        if (flap.x > 0.0 && flap.y > 0.0) {
            float light = 0.60 + 0.38 * abs(cos(angle)) + 0.12 * power * exp(-pow((two - 0.62) / 0.12, 2.0));
            result = fold_over(fold_back(two < 0.5 ? vec2(size.x - at.x, at.y) : at, size, light), result, fx_inside(at, packet));
        }
        return result;
    }
    // Last stage: both upper corners fold in along creases that meet at the nose.
    // The plane is symmetric, so one mirrored half describes both wings.
    vec2 packet = vec2(halfway, waist), m = vec2(abs(q.x - quarter), q.y);
    vec2 crease = normalize(vec2(0.84 * quarter, waist)), out_ = vec2(crease.y, -crease.x);
    float angle = PI * 0.97 * three, seen = dot(m, out_), run = dot(m, crease), side = q.x < quarter ? -1.0 : 1.0;
    // Opposite wings catch different light once they are raised.
    float wing = 1.0 + side * 0.17 * wings;
    // Shadow follows the folded outline and falls away from the plane in flight.
    vec2 cast_at = q - vec2(0.25, 0.7) * lift;
    float outline = -dot(vec2(abs(cast_at.x - quarter), cast_at.y), out_);
    float blur = lift * 0.8, dark = smoothstep(-blur, blur, outline) * smoothstep(-blur, blur, waist - cast_at.y) * 0.30 * paper * smoothstep(0.0, 0.25, three) * (1.0 - fly);
    result = vec4(result.rgb, result.a + (1.0 - result.a) * dark);
    if (seen <= 0.0 || three <= 0.0) {
        vec4 page = fold_back(vec2(q.x, size.y - q.y), size, 0.98);
        float shade = 1.0 - 0.45 * sin(angle * 0.5) * exp(seen / (0.28 * quarter)) * smoothstep(0.0, 0.35, three) * (1.0 - three);
        shade *= 1.0 - 0.30 * exp(-m.x / (2.5 * u)) * wings;
        page.rgb = min(page.rgb * shade * wing, vec3(page.a));
        result = fold_over(page, result, fx_inside(q, packet) * clamp(0.5 - seen + step(three, 0.0) * 1e4, 0.0, 1.0));
    }
    vec2 flap = fold_flap(seen, angle, D);
    if (three > 0.0 && flap.x > 0.0 && flap.y > 0.0) {
        float midway = 0.5 * length(vec2(quarter, waist));
        vec2 at = out_ * flap.x + crease * (midway + (run - midway) / flap.y);
        // The folded corners show the pale side of the paper.
        float cover = clamp(min(at.x, quarter - at.x) + 0.5, 0.0, 1.0) * clamp(min(at.y, waist - at.y) + 0.5, 0.0, 1.0);
        if (cover > 0.0) {
            vec2 source = vec2(quarter + side * at.x, at.y);
            float light = 0.60 + 0.38 * abs(cos(angle)) + 0.12 * power * exp(-pow((three - 0.62) / 0.12, 2.0));
            vec4 page = fold_back(three < 0.5 ? vec2(source.x, size.y - source.y) : source, size, light);
            if (three >= 0.5) page.rgb = mix(page.rgb, vec3(0.98, 0.97, 0.95) * page.a * light, 0.62);
            page.rgb *= 1.0 - 0.22 * exp(-abs(at.x - quarter) / (2.0 * u)) - 0.25 * exp(-m.x / (2.0 * u)) * three;
            page.rgb = min(page.rgb * wing, vec3(page.a));
            result = fold_over(page, result, cover);
        }
    }
    return result * (1.0 - smoothstep(0.86, 1.0, p));
}
