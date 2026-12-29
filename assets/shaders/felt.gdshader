shader_type spatial;
render_mode unshaded;

uniform sampler2D wood : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec2 d = max(abs(world) - vec2(15.8, 16.6), vec2(0.0));
	float shadow = smoothstep(0.0, 2.2, length(d));
	float falloff = smoothstep(0.28, 0.78, length(SCREEN_UV - vec2(0.5)));
	float grain = fract(52.982 * fract(dot(FRAGCOORD.xy, vec2(0.06711, 0.00584))));
	vec3 walnut = texture(wood, world.yx / vec2(13.0, 29.0)).rgb;
	walnut = walnut * vec3(0.61, 0.79, 0.91) + vec3(0.104, 0.082, 0.072);
	float light = (0.38 + 0.62 * shadow) * (1.0 - 0.78 * falloff);
	ALBEDO = walnut * light + (grain - 0.5) * 0.016;
}
