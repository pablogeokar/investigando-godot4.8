shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never;

// A sombra do foco principal perde precisão junto às solas no mapa do OmniLight.
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float oval = max(0.0, 1.0 - dot(p, p));
	ALBEDO = vec3(0.038, 0.018, 0.011);
	ALPHA = 0.49 * oval * oval;
}
