// SPDX-License-Identifier: MIT
// Original page roll: exact cylinder mapping, paper back, shading and cast shadows.
@MATERIAL@
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    // The peel direction relaxes toward the roll axis as the page lifts.
    float angle = radians(@MATERIAL_ANGLE@ + 16.0 * (1.0 - p));
    vec2 e = vec2(cos(angle), sin(angle)), side = vec2(-e.y, e.x), middle = px - size * 0.5;
    float extent = 0.5 * (abs(e.x) * size.x + abs(e.y) * size.y);
    float radius = 40.0 * u * mix(0.75, 1.3, smoothstep(0.0, 0.7, p));
    float ease = p * p * (3.0 - 2.0 * p) * 0.55 + p * 0.45;
    float fold = mix(extent + radius * 0.2, -extent - radius * 2.6, ease);
    float s = dot(middle, e) - fold, across = dot(middle, side);
    float lifted = smoothstep(0.0, 0.08, p);
    vec4 result = vec4(0.0);
    // The flat part never moves, including its original shadow and border.
    if (s <= 0.0) {
        result = fx_capture(px, size);
        if (fx_outside(px, size)) result *= 1.0 - smoothstep(0.0, 0.3, p);
    } else if (fx_outside(px, size)) result = fx_capture(px, size) * (1.0 - smoothstep(0.0, 0.1, p));
    // Shade the desktop and page with the footprint of the lifted roll.
    vec2 contact = size * 0.5 + side * across + e * (fold + radius * 3.0);
    vec2 margin = min(contact, size - contact);
    float present = smoothstep(-radius * 1.6, radius * 0.8, min(margin.x, margin.y));
    float umbra = exp(-max(abs(s + radius * 0.1) - radius, 0.0) / (radius * (s > 0.0 ? 0.9 : 0.6))) * present * lifted;
    // A see-through page casts a lighter shadow, or none.
    if (umbra > 0.0) umbra *= fx_capture(clamp(contact, vec2(1.0), size - 1.0), size).a;
    float shadow = umbra * (s > 0.0 ? 0.36 : 0.5);
    result = vec4(result.rgb * (1.0 - shadow), result.a + (1.0 - result.a) * shadow * (s > 0.0 ? 1.0 : 0.6));
    if (abs(s) < radius) {
        float bend = asin(clamp(s / radius, -1.0, 1.0));
        float pixel = clamp(radius - abs(s), 0.0, 1.0);
        // Inner face, visible where the page corner leaves the roll open.
        if (s > 0.0) {
            vec2 inner = px + e * (radius * bend - s);
            float cover = fx_inside(inner, size) * pixel;
            vec4 color = fx_capture(inner, size);
            color.rgb *= mix(1.0, 0.38, smoothstep(0.0, 1.0, s / radius));
            result = mix(result, color + result * (1.0 - color.a), cover);
        }
        // Outer turns are nearer. Search from the innermost turn to the top.
        for (int i = 2; i >= 0; i--) {
            float arc = radius * (3.14159265 - bend + 6.2831853 * float(i));
            vec2 source = px + e * (arc - s);
            float cover = fx_inside(source, size) * pixel;
            if (cover <= 0.0) continue;
            vec4 page = fx_capture(source, size);
            // Paper keeps a trace of its print. Light follows the cylinder normal.
            vec3 paper = mix(vec3(0.94, 0.93, 0.91), fx_edge_color(), 0.1) * page.a;
            vec3 back = mix(paper, page.rgb, 0.16);
            vec3 normal = vec3(e * s / radius, sqrt(max(1.0 - s * s / (radius * radius), 0.0)));
            float diffuse = max(dot(normal, normalize(vec3(-0.5, -0.6, 0.75))), 0.0);
            float grain = (fx_noise(source / 2.2) - 0.5) * 0.03;
            back *= 0.36 + 0.7 * diffuse + grain;
            float gloss = pow(max(dot(normal, normalize(vec3(-0.27, -0.32, 0.9))), 0.0), 38.0);
            back = min(back + gloss * 0.2 * power * page.a, vec3(page.a));
            // A lit paper edge separates the free end from the turn beneath it.
            vec2 border = min(source, size - source);
            back *= mix(0.8, 1.0, smoothstep(0.0, 3.0, min(border.x, border.y)));
            result = mix(result, vec4(back, page.a) + result * (1.0 - page.a), cover);
        }
    }
    return result * (1.0 - smoothstep(0.9, 1.0, p));
}
