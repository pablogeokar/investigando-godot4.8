shader_type spatial;
render_mode cull_back;

uniform vec2 half_size;
uniform bool cutaway;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec4 glow : source_color = vec4(0.0);
uniform float strength = 0.0;

varying vec3 local_position;
varying flat vec2 view_direction;
varying vec3 foreground;

void vertex() {
	local_position = VERTEX;
	// A mesma orientação no passe principal e nas sombras.
	view_direction = MAIN_CAM_INV_VIEW_MATRIX[2].xz;
	// Altura do eixo da câmera sobre o piso e distância lateral até o eixo.
	vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	vec2 offset = eye.xz - (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	vec2 direction = normalize(view_direction);
	float slope = MAIN_CAM_INV_VIEW_MATRIX[2].y / max(length(view_direction), 0.001);
	foreground = vec3(eye.y - dot(offset, direction) * slope,
			dot(offset, vec2(-direction.y, direction.x)), eye.y);
}

void fragment() {
	// Apenas o trecho alto junto à câmera se dissolve durante a órbita.
	float rear = smoothstep(0.28, 0.59, -view_direction.y);
	float side = smoothstep(0.38, 0.64, sign(local_position.x) * view_direction.x);
	rear *= 1.0 - smoothstep(0.68, 0.93, half_size.y + local_position.z);
	side *= 1.0 - smoothstep(0.42, 0.72, half_size.x - abs(local_position.x));
	float fade = cutaway ? max(rear, side) * smoothstep(0.36, 0.64, local_position.y) * 0.94 : 0.0;
	// Em plano próximo, abra a linha de visão até o peão também nos móveis.
	float close_up = 1.0 - smoothstep(4.0, 7.0, foreground.z);
	float obstruction = smoothstep(0.65, 0.92, foreground.x)
			* (1.0 - smoothstep(0.82, 1.65, abs(foreground.y)));
	fade = max(fade, close_up * obstruction * smoothstep(0.2, 0.36, local_position.y));
	if (fade > 0.0) {
		float noise = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584))));
		if (noise < fade) { discard; }
	}
	// Os atributos de cor do glTF são lineares. O Compatibility ilumina em sRGB.
	vec3 paint = COLOR.rgb;
	if (OUTPUT_IS_SRGB) { paint = pow(paint, vec3(0.635)); }
	vec2 uv = vec2(local_position.z + local_position.y, local_position.x + local_position.y * 0.43);
	float patina = texture(grain, uv * vec2(0.57, 0.25)).r;
	float warmth = smoothstep(0.0, 0.29, paint.r - paint.b);
	ALBEDO = paint * (1.0 + (patina - 0.26) * (0.42 + warmth * 0.52));
	EMISSION = glow.rgb * strength;
	// Aplique o mesmo verniz e latão dos interiores nas peças em miniatura.
	float wood = warmth * (1.0 - smoothstep(0.55, 0.85, paint.r));
	float gold = warmth * smoothstep(0.50, 0.85, paint.r) * smoothstep(0.23, 0.55, paint.g);
	ROUGHNESS = clamp(0.76 - wood * 0.17 - gold * 0.35 + (patina - 0.26) * 0.33, 0.28, 0.91);
	METALLIC = gold * 0.35;
	SPECULAR = 0.19 + gold * 0.25;
}
