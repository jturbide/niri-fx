vec4 @ENTRY@(vec3 coords_geo, vec3 size_geo) {
    float p = @PROGRESS@;
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    if (p <= 0.0) return fx_capture(px, size);
    if (p >= 1.0) return vec4(0.0);
    // Leave quickly when closing; arrive softly when opening.
    float q = @OPENING@ ? p * p : 1.0 - (1.0 - p) * (1.0 - p);
    return retro_motion(px, size, p, q, fx_unit(size));
}
