shader_type canvas_item;

// Planta da mansão sob o papel azul do dossiê.
varying vec2 page;
void vertex() {
	page = VERTEX;
}

void fragment() {
	vec3 map = texture(TEXTURE, UV).rgb;
	float ink = dot(map, vec3(0.31, 0.57, 0.12));
	vec2 p = (FRAGCOORD.xy * SCREEN_PIXEL_SIZE - 0.5) * 2.0;
	float light = 1.0 - smoothstep(0.14, 1.4, length(p + vec2(0.0, 0.22)));
	float paper = fract(52.982 * fract(dot(page, vec2(0.06711, 0.00584))));
	vec3 navy = mix(vec3(0.015, 0.036, 0.056), vec3(0.058, 0.135, 0.182), light);
	navy += ink * vec3(0.13, 0.17, 0.19) * (0.38 + light * 0.62);
	COLOR = vec4(navy + (paper - 0.5) * 0.024, 1.0);
}
