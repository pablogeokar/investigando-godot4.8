shader_type canvas_item;

varying vec2 paper;

void vertex() {
	paper = VERTEX;
}

float grain(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float mottling(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(vec2(0.0), vec2(1.0), fract(p));
	return mix(mix(grain(i), grain(i + vec2(1, 0)), f.x),
			mix(grain(i + vec2(0, 1)), grain(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	// Keep the fibres anchored to the page as the drawer moves.
	float flecks = grain(floor(paper * 1.45)) - 0.5;
	float fibre = mottling(paper * vec2(0.24, 1.4)) - 0.5;
	float wash = mottling(paper * 0.04) - 0.5;
	float binding = 1.0 - smoothstep(0.0, 27.0, paper.x);
	COLOR.rgb *= 1.0 + 0.048 * flecks + 0.037 * fibre;
	COLOR.rgb *= vec3(1.0) + vec3(0.04, 0.065, 0.105) * wash
			- vec3(0.22, 0.27, 0.32) * binding;
}
