shader_type spatial;
uniform int style;
uniform vec3 timber : source_color = vec3(0.44,0.215,0.11);
varying vec2 pos;
void vertex() {
	pos = (MODEL_MATRIX * vec4(VERTEX,1.0)).xz;
}
void fragment() {
	vec2 p = pos;
	float grain = sin(p.x * 83. + sin(p.y * 2. + 3. * p.x) + sin(8. * p.x)) * 0.06;
	if (style == 0) {
		p.x *= 3.0;
		p.y = p.y * 0.45 + fract(floor(p.x) * 0.37);
		ALBEDO = timber * (0.93 + grain + 0.13 * sin(floor(p.x)*7.0+floor(p.y)));
	} else {
		p = mat2(vec2(0.707,0.707),vec2(-0.707,0.707)) * p * 1.37;
		float checker = mod(floor(p.x) + floor(p.y),2.);
		vec3 dark = style == 1 ? vec3(0.051,0.047,0.066) : vec3(0.43,0.315,0.23);
		ALBEDO = mix(dark,vec3(0.83,0.74,0.57),checker) * (1.0+grain);
		if (style == 3) ALBEDO = mix(vec3(0.17,0.085,0.05),vec3(0.25,0.16,0.12),checker);
	}
	vec2 line = min(fract(p),1.0-fract(p)) / max(fwidth(p),vec2(0.00001));
	ALBEDO *= 0.65 + 0.35 * smoothstep(0.,1.,min(line.x,line.y));
	ROUGHNESS = style == 1 ? 0.16 : 0.49;
}
