shader_type spatial;

uniform vec3 water : source_color = vec3(0.29, 0.56, 0.63);
uniform vec3 reflection : source_color = vec3(0.70, 0.91, 0.90);
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	// Coordenadas de mundo mantêm a mesma escala de ondulações nas fontes e na piscina.
	vec2 p = world * 9.5;
	float t = TIME * 0.43;
	float a = sin(p.x + sin(p.y * 0.71 + t) + t * 0.8);
	float b = sin(p.y + sin(p.x * 0.65 - t * 0.9) - t * 0.4);
	float caustic = pow(1.0 - abs(a + b) * 0.5, 12.0);
	vec3 surface = mix(water, reflection, 0.12 + 0.06 * a + 0.29 * caustic);
	ALBEDO = surface;
	EMISSION = surface * 0.12;
	NORMAL = normalize(NORMAL + vec3(a, b, 0.0) * 0.035);
	ROUGHNESS = 0.33;
	SPECULAR = 0.21;
}
