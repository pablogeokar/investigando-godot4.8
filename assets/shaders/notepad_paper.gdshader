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
	// Keep fibres and aged parchment mottling anchored to the sheet.
	float flecks = grain(floor(paper * 1.35)) - 0.5;
	float fibre = mottling(paper * vec2(0.22, 1.35)) - 0.5;
	float wash = mottling(paper * 0.032) - 0.5;
	// Subtle shadow under the top brass spiral binding.
	float top_binding = 1.0 - smoothstep(0.0, 44.0, paper.y);
	// Soft antique edge darkening.
	vec2 edge_d = abs(UV - vec2(0.5)) * 2.0;
	float border = smoothstep(0.76, 1.0, max(edge_d.x, edge_d.y));
	COLOR.rgb *= 1.0 + 0.042 * flecks + 0.032 * fibre;
	COLOR.rgb *= vec3(1.0) + vec3(0.035, 0.058, 0.095) * wash
			- vec3(0.16, 0.21, 0.27) * top_binding * 0.72
			- vec3(0.09, 0.13, 0.18) * border * 0.55;
}
