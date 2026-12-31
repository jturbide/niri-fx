// Trading places in depth: the window heading right passes in front, the other
// one sinks back and both lean into the turn. The compositor moves the window;
// this only tilts and scales it, and rests exactly at both ends.
vec4 move_color(vec3 coords_geo, vec3 size_geo) {
    vec2 size = max(size_geo.xy, vec2(1.0)), px = coords_geo.xy * size;
    float p = niri_clamped_progress;
    if (p <= 0.0 || p >= 1.0) return fx_capture(px, size);
    // Smooth normalization stays continuous when a reversal passes through zero.
    vec2 heading = niri_move_impulse / sqrt(dot(niri_move_impulse, niri_move_impulse) + 0.04);
    float swing = @MOVEMENT_STRENGTH@ * pow(sin(3.14159265 * p), 2.0), side = heading.x - heading.y;
    float camera = 1.9 * max(size.x, size.y), away = camera * swing * (0.24 - 0.32 * side);
    float angle = -0.75 * swing * heading.x, c = cos(angle), s = sin(angle);
    vec2 seen = px - size * 0.5;
    float near = max(camera * c - seen.x * s, 1.0), across = seen.x * (camera + away) / near;
    vec4 color = fx_capture(vec2(across, seen.y * (camera + away + across * s) / camera) + size * 0.5, size);
    color.rgb *= 1.0 - 0.5 * swing * clamp(0.5 - 0.5 * side, 0.0, 1.0);
    return color;
}
