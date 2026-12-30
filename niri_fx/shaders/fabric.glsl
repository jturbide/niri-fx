// SPDX-License-Identifier: MIT
// Original torn cloth: a rip runs down the weave, threads snap, and both halves swing away.
@MATERIAL@
@FAST_NOISE@
float cloth_rip(float y, vec2 size, float u) {
    return size.x * @MATERIAL_X@ + ((fx_field(vec2(y / (120.0 * u), 4.0)) - 0.5) * 120.0 + (fx_field(vec2(y / (23.0 * u), 8.0)) - 0.5) * 30.0) * u;
}
vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    float u = fx_unit(size), power = @LIGHT_INTENSITY@;
    float rip = clamp(p / 0.5, 0.0, 1.0), tip = (size.y + 60.0 * u) * rip * rip * (1.7 - 0.7 * rip);
    float free = clamp((p - 0.42) / 0.58, 0.0, 1.0), drop = free * free * (size.y * 0.75 + 240.0 * u);
    vec4 result = vec4(0.0);
    float joined = 0.0;
    for (int i = 0; i < 2; i++) {
        float hand = i == 0 ? -1.0 : 1.0;
        // Rigid swing first: each half hangs from its outer edge, then lets go.
        vec2 pivot = vec2(hand < 0.0 ? 0.0 : size.x, size.y * 0.75);
        float turn = hand * (0.05 * rip * rip + 0.62 * free * free);
        vec2 rel = px - pivot - vec2(hand * free * 95.0 * u, drop);
        float ct = cos(turn), st = sin(turn);
        vec2 s = vec2(ct * rel.x + st * rel.y, ct * rel.y - st * rel.x) + pivot;
        if (s.y < -60.0 * u || s.y > size.y + 40.0 * u) continue;
        // Above the tip the cloth parts and ripples, most at the free edge.
        float open = max(tip - s.y, 0.0) / size.y, inner = clamp(1.0 - abs(s.x - size.x * @MATERIAL_X@) / (size.x * 0.62), 0.0, 1.0);
        float part = pow(open, 1.45) * 118.0 * u * (0.35 + 0.65 * inner);
        float phase = s.y / (58.0 * u) + s.x * hand / (95.0 * u) - p * 13.0;
        float wave = sin(phase) + 0.45 * sin(phase * 1.9 + 1.3), loose = min(open * 1.7, 1.0) * (0.3 + 0.7 * inner) + free * 0.6;
        s.x -= hand * part + wave * 9.0 * u * loose;
        s.y -= wave * 5.0 * u * loose - open * open * 26.0 * u * inner;
        // The rip wanders at most 75 units. Farther away the answer needs no noise.
        float edge = hand * (s.x - size.x * @MATERIAL_X@);
        if (edge < -125.0 * u) continue;
        if (edge < 175.0 * u) edge = hand * (s.x - cloth_rip(s.y, size, u));
        float torn = smoothstep(0.0, 26.0 * u, tip - s.y) * smoothstep(0.0, 0.05, p);
        // Loose threads extend past the rip, each with its own length and droop.
        float row = floor(s.y / (2.6 * u)), hair = edge < 0.0 ? fx_rand2(vec2(row, hand * 3.0 + 7.0)).x : 0.0;
        float fringe = (4.0 + 26.0 * hair * hair * hair) * u * torn;
        float strand = 1.0 - smoothstep(0.18, 0.42, abs(fract(s.y / (2.6 * u)) - 0.5));
        // Below the tip the halves overlap slightly, so no hairline shows before the rip arrives.
        float whole = max(smoothstep(0.0, 24.0 * u, s.y - tip), 1.0 - smoothstep(0.0, 0.05, p)), cloth = clamp(edge + 0.5 + whole * 16.0 * u, 0.0, 1.0), thread = step(-fringe, edge) * strand * torn * (1.0 - cloth);
        if (cloth + thread <= 0.0) continue;
        vec2 look = vec2(edge < 0.0 ? s.x - hand * (edge - 1.5 * u) * (1.0 - whole) : s.x, s.y);
        vec4 color = fx_capture(look, size);
        if (fx_outside(look, size)) color *= 1.0 - smoothstep(0.0, 0.2, p);
        // Folds are lit from the slope of the ripple; the weave shows near the rip.
        float slope = cos(phase) + 0.85 * cos(phase * 1.9 + 1.3);
        float light = 1.0 + slope * 0.2 * loose * (0.6 + 0.4 * power) - 0.12 * loose;
        float worn = exp(-max(edge, 0.0) / (22.0 * u)) * torn;
        vec2 k = fract(s / (3.0 * u)) - 0.5;
        float weave = (abs(k.x) - abs(k.y)) * 0.5;
        light += weave * (0.16 * min(loose * 2.0, 1.0) + 0.7 * worn);
        color.rgb = color.rgb * light + mix(vec3(1.0), fx_edge_color(), 0.3) * color.a * (worn * 0.17 + thread * 0.22 + max(slope - 1.0, 0.0) * 0.05 * loose) * power;
        color.rgb = clamp(color.rgb, vec3(0.0), vec3(color.a));
        color *= max(cloth, thread);
        result += color * (1.0 - max(result.a, joined));
        joined = cloth * whole;
    }
    return result * (1.0 - smoothstep(0.8, 1.0, p));
}
