shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never;
uniform vec4 tint : source_color;
uniform float pulse = 0.0;
void vertex() {
	// Halo alinhado à câmera, preservando a profundidade do emissor.
	MODELVIEW_MATRIX = mat4(vec4(1.,0.,0.,0.), vec4(0.,1.,0.,0.),
		vec4(0.,0.,1.,0.), MODELVIEW_MATRIX[3]);
}
void fragment() {
	vec2 p = 2.0 * UV - 1.0;
	float glow = pow(max(0., 1.0 - dot(p,p)), 3.8);
	float t = TIME * 5.0;
	ALBEDO = tint.rgb;
	ALPHA = tint.a * glow * (1.0 + pulse * (sin(t) + 0.55*sin(2.39*t)));
}
