shader_type spatial;

uniform vec3 field : source_color = vec3(0.44, 0.10, 0.17);
uniform vec3 ink : source_color = vec3(0.085, 0.13, 0.17);
uniform vec3 thread : source_color = vec3(0.86, 0.63, 0.34);

float stripe(float d, float radius) {
	float aa = max(0.003, fwidth(d) * 0.6);
	return 1.0 - smoothstep(radius - aa, radius + aa, abs(d));
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(8.1, 6.24);
	vec2 edge = vec2(4.05, 3.12) - abs(p);
	float border = min(edge.x, edge.y);
	float along = edge.x < edge.y ? p.y : p.x;
	float diamond = abs(fract(along * 2.2) - 0.5) * 0.44 + abs(border - 0.32);
	float angle = atan(p.y, p.x + 0.00001);
	float rose = length(p) / (1.0 + 0.15 * cos(8.0 * angle));
	vec2 tile = abs(fract(p * 1.32 + 0.5) - 0.5);
	float sprig = stripe(tile.x + tile.y - 0.14, 0.035);
	vec3 wool = field * (0.94 + 0.23 * sprig);
	wool = mix(ink, wool, step(0.57, border));
	wool = mix(wool, thread, max(stripe(border - 0.06, 0.035), stripe(border - 0.54, 0.025)));
	wool = mix(wool, thread, stripe(diamond - 0.163, 0.022) + stripe(diamond, 0.05));
	wool = mix(wool, ink, 1.0 - step(1.27, rose));
	wool = mix(wool, field, 1.0 - step(0.89, rose));
	float embroidery = max(stripe(rose - 1.27, 0.026), stripe(rose - 0.91, 0.028));
	embroidery = max(embroidery, stripe(rose - 0.63 * abs(cos(angle * 4.0)), 0.035));
	ALBEDO = mix(wool, thread, embroidery);
	ROUGHNESS = 0.94;
}
