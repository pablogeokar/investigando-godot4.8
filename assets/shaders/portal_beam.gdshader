shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;
uniform vec4 tint : source_color;
void fragment() {
	float thread = pow(0.5 + 0.5 * sin(UV.x * 81.68 + TIME * 3.0), 6.0);
	ALBEDO = tint.rgb;
	ALPHA = (0.15 + 0.28 * thread) * UV.y * UV.y;
}
