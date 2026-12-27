shader_type spatial;
uniform int face = 1;
void vertex() {
	vec3 core = clamp(VERTEX, vec3(-0.223), vec3(0.223));
	NORMAL = normalize(VERTEX - core);
	VERTEX = core + NORMAL * 0.052;
}
float pip(vec2 p, float x, float y) {
	return length(p - vec2(x,y)*0.235);
}
void fragment() {
	vec2 p = UV - 0.5;
	float d = 1.0;
	if (face % 2 == 1) d = length(p);
	if (face >= 2) d = min(d,min(pip(p,1.,1.),pip(p,-1.,-1.)));
	if (face >= 4) d = min(d,min(pip(p,-1.,1.),pip(p,1.,-1.)));
	if (face == 6) d = min(d,min(pip(p,1.,0.),pip(p,-1.,0.)));
	float mask = smoothstep(0.067,0.078,d);
	ALBEDO = mix(vec3(0.064,0.022,0.012), vec3(0.98,0.875,0.668),mask);
	NORMAL_MAP = vec3(0.5-0.23*dFdx(mask),0.5+0.23*dFdy(mask),1.0);
	ROUGHNESS = mix(0.58,0.27,mask);
}
