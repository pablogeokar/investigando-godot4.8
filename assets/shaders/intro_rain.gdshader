shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never;

uniform float seconds;
varying float strength;

void vertex() {
	vec3 drop = MODEL_MATRIX[3].xyz;
	float speed = 5.6 + 1.7 * fract(drop.x * 7.31);
	drop.y = mod(drop.y - seconds * speed, 4.0);
	drop.x += (4.0 - drop.y) * 0.17;
	vec4 view = VIEW_MATRIX * vec4(drop, 1.0);
	// Atenue as gotas perto da lente e nas extremidades da alameda.
	strength = smoothstep(0.85, 2.4, -view.z) * (1.0 - smoothstep(7.0, 13.0, -view.z));
	view.xy += VERTEX.xy + vec2(-0.17 * VERTEX.y * VIEW_MATRIX[0].x, 0.0);
	POSITION = PROJECTION_MATRIX * view;
}

void fragment() {
	ALBEDO = vec3(0.64, 0.76, 0.91);
	ALPHA = 0.22 * strength * (1.0 - abs(UV.y * 2.0 - 1.0));
}
