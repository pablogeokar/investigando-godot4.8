shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never;

// Duas marcas de sola úmida, em metros na faixa livre da garagem.
uniform float edge = 0.0;
varying vec2 floor_point;

void vertex() {
	floor_point = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float travel = -floor_point.y - 3.71;
	float centre = -0.155 + 0.163 * travel - 0.069 * smoothstep(3.35, 4.0, travel);
	float across = floor_point.x - centre + 0.009 * sin(travel * 8.2);
	float side = step(0.0, across);
	float width = abs(abs(across) - 0.196);
	float length = travel + side * 0.096;
	float trace = smoothstep(0.0, 0.15, length) * (1.0 - smoothstep(edge - 0.05, edge, length));
	float grain = 0.81 + 0.10 * sin(345.0 * width) + 0.09 * sin(11.5 * travel);
	ALBEDO = vec3(0.056, 0.045, 0.039);
	ALPHA = 0.29 * grain * trace * (1.0 - smoothstep(0.012, 0.064, width));
}
