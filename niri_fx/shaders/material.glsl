// SPDX-License-Identifier: MIT
// Shared helpers for the light and material families.
@NOISE@
@EDGE_COLOR@
// Bound lookups by the captured texture, not the window geometry, so borders and
// shadows are present on the first and last frame.
vec4 fx_capture(vec2 px, vec2 size) {
    vec2 t = (niri_geo_to_tex * vec3(px / size, 1.0)).xy;
    if (any(lessThan(t, vec2(0.0))) || any(greaterThan(t, vec2(1.0)))) return vec4(0.0);
    return texture2D(niri_tex, t);
}
float fx_inside(vec2 px, vec2 size) {
    vec2 d = min(px, size - px);
    return clamp(min(d.x, d.y) + 0.5, 0.0, 1.0);
}
bool fx_outside(vec2 px, vec2 size) { return any(lessThan(px, vec2(0.0))) || any(greaterThan(px, size)); }
vec2 fx_hash2(vec2 p) { return vec2(fx_hash(p), fx_hash(p + 37.3)); }
// Keep effect detail readable on small windows without overwhelming large ones.
float fx_unit(vec2 size) { return clamp(min(size.x, size.y) / 460.0, 0.55, 1.6) * @MATERIAL_SCALE@; }
// Light on top of premultiplied color. Coverage keeps it visible over white.
vec4 fx_light(vec4 base, vec3 light, float cover) {
    cover = clamp(cover, 0.0, 1.0);
    return vec4(base.rgb * (1.0 - cover) + light, base.a + (1.0 - base.a) * cover);
}
