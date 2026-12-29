shader_type spatial;
render_mode cull_disabled;

uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 local;
varying vec3 axis;

void vertex() {
	local = VERTEX;
	axis = abs(NORMAL);
}

void fragment() {
	// As cores do glTF e o sombreado de contato vêm do Blender em espaço linear.
	vec3 paint = COLOR.rgb;
	if (OUTPUT_IS_SRGB) { paint = pow(paint, vec3(0.615)); }
	// A fibra acompanha o tampo e as faces verticais sem esticar nas quinas.
	vec3 weights = pow(axis, vec3(4.0));
	weights /= max(dot(weights, vec3(1.0)), 0.001);
	vec2 scale = vec2(0.78, 0.31);
	float rings = dot(weights, vec3(texture(grain, local.zy * scale).r,
			texture(grain, local.zx * scale).r, texture(grain, local.xy * scale).r));
	float warmth = smoothstep(0.025, 0.27, paint.r - paint.b);
	float wood = warmth * (1.0 - smoothstep(0.55, 0.85, paint.r));
	float gold = warmth * smoothstep(0.50, 0.85, paint.r) * smoothstep(0.23, 0.55, paint.g);
	ALBEDO = paint * (1.0 + (rings - 0.255) * (0.36 + 1.22 * wood));
	ROUGHNESS = clamp(0.76 - wood * 0.17 - gold * 0.35 + (rings - 0.255) * 0.33, 0.28, 0.91);
	METALLIC = gold * 0.35;
	SPECULAR = 0.19 + gold * 0.25;
}
