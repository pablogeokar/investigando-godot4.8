shader_type sky;
void sky() {
	vec3 d = EYEDIR;
	vec2 p = d.xz / (0.35 + abs(d.y)) * 130.0;
	float seed = fract(sin(dot(floor(p), vec2(13.62,77.91))) * 19231.6);
	float star = step(0.976, seed) * (1.0-smoothstep(0.0,0.105,length(fract(p)-0.5)));
	vec3 dusk = mix(vec3(0.051,0.082,0.149),vec3(0.133,0.196,0.29),pow(1.0-abs(d.y),4.0));
	COLOR = dusk + vec3(0.62,0.70,0.93) * star * smoothstep(0.03,0.21,d.y);
}
