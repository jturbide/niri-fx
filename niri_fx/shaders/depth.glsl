const float FX_DEPTH = @DEPTH@;
// Darkness gathered below flying pieces. It stays separate from their color so
// a piece never dims its neighbors, only the gaps and the desktop behind them.
float fx_cast = 0.0;

// The capture includes the border and shadow outside the window geometry.
vec4 fx_capture(vec2 geo) {
    vec2 uv = (niri_geo_to_tex * vec3(geo, 1.0)).xy;
    if (any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(1.0)))) return vec4(0.0);
    return texture2D(niri_tex, uv);
}
// Sine of a piece's tilt toward the light: zero while it rests in the window.
float fx_tumble(float seed, float time) {
    return FX_DEPTH * 0.9 * sin(time * (2.4 + 2.6 * seed) * (seed < 0.5 ? -1.0 : 1.0));
}
// Foreshorten across a seeded axis. The factor only ever expands the inverse
// offset, so a tilted piece stays inside the bounds of its flat silhouette.
vec2 fx_tilt(vec2 offset, float seed, float tilt) {
    vec2 axis = vec2(cos(seed * 6.2831853), sin(seed * 6.2831853));
    return offset + axis * dot(offset, axis) * (inversesqrt(1.0 - tilt * tilt) - 1.0);
}
// Premultiplied shading with a narrow glint. Alpha is never changed.
vec4 fx_shade(vec4 color, float tilt) {
    float glint = max(tilt, 0.0);
    glint *= glint * glint;
    return vec4(min(color.rgb * (1.0 + 0.45 * tilt) + 0.24 * glint * color.a, vec3(color.a)), color.a);
}
// Soft round shadow. Offset plus reach stays within .8 of a piece, inside the
// cell neighborhood each renderer already searches. A piece is only as dark as
// the window is opaque at its center, so see-through areas cast nothing.
void fx_drop(vec2 offset, float piece, float weight, vec2 center) {
    offset -= vec2(0.08, 0.2) * piece;
    float reach = 1.0 - dot(offset, offset) / max(0.36 * piece * piece, 0.0001);
    if (reach > 0.0)
        fx_cast += (1.0 - fx_cast) * 0.5 * FX_DEPTH * weight * reach * reach * fx_capture(clamp(center, 0.0, 0.999)).a;
}
// Let the captured frame and shadow leave gradually instead of on one frame,
// then lay everything over the gathered piece shadows.
vec4 fx_ground(vec4 color, vec2 geo, float p) {
    if (p <= 0.0 || p >= 1.0) return color;
    if (p < 0.16 && (any(lessThan(geo, vec2(0.0))) || any(greaterThanEqual(geo, vec2(1.0)))))
        color += fx_capture(geo) * (1.0 - smoothstep(0.0, 0.16, p)) * (1.0 - color.a);
    color.a += fx_cast * (1.0 - color.a);
    return color;
}
