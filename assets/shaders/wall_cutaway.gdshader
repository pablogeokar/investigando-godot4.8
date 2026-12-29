shader_type spatial;
render_mode cull_back;

uniform vec2 half_size;
uniform bool cutaway;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec4 glow : source_color = vec4(0.0);
uniform float strength = 0.0;

varying vec3 local_position;
varying flat vec2 view_direction;

void vertex() {
	local_position = VERTEX;
	// A mesma orientação no passe principal e nas sombras.
	view_direction = MAIN_CAM_INV_VIEW_MATRIX[2].xz;
}

void fragment() {
	// Apenas o trecho alto junto à câmera se dissolve durante a órbita.
	float rear = smoothstep(0.28, 0.59, -view_direction.y);
	float side = smoothstep(0.38, 0.64, sign(local_position.x) * view_direction.x);
	rear *= 1.0 - smoothstep(0.68, 0.93, half_size.y + local_position.z);
	side *= 1.0 - smoothstep(0.42, 0.72, half_size.x - abs(local_position.x));
	float fade = max(rear, side) * smoothstep(0.36, 0.64, local_position.y);
	if (cutaway && fade > 0.0) {
		float noise = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584))));
		if (noise < fade * 0.94) { discard; }
	}
	// Os atributos de cor do glTF são lineares. O Compatibility ilumina em sRGB.
	vec3 paint = COLOR.rgb;
	if (OUTPUT_IS_SRGB) { paint = pow(paint, vec3(0.635)); }
	vec2 uv = vec2(local_position.z + local_position.y, local_position.x + local_position.y * 0.43);
	float patina = texture(grain, uv * vec2(0.57, 0.25)).r;
	float warmth = smoothstep(0.0, 0.29, paint.r - paint.b);
	ALBEDO = paint * (1.0 + (patina - 0.26) * (0.42 + warmth * 0.52));
	EMISSION = glow.rgb * strength;
	ROUGHNESS = 0.74;
	SPECULAR = 0.22;
}
