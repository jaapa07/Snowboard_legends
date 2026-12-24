shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Snow wave power: a low ring of snow that runs outwards over the ground. The mesh is a unit ring: VERTEX.xz = direction,
// VERTEX.y = height on the profile (0..1), UV2.x = distance from the crest. `t` (0..1) opens it up to `reach` metres.

uniform float t = 0.0;
uniform float reach = 12.0;
uniform vec3 body_col : source_color = vec3(0.24, 0.66, 0.98);
uniform vec3 foam_col : source_color = vec3(1.0, 1.0, 1.0);
varying float v_h;
varying float v_a;

void vertex() {
	float ang = atan(VERTEX.z, VERTEX.x);
	float open = 1.0 - (1.0 - t) * (1.0 - t);
	float env = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.55, 1.0, t));
	float crest = 0.82 + 0.18 * sin(ang * 6.0 + t * 7.0) + 0.12 * sin(ang * 15.0 - t * 12.0);
	float ring = mix(1.0, reach, open);
	float r = ring + UV2.x * (0.5 + 0.5 * env) * clamp(ring / 4.0, 0.25, 1.0);   // a small ring keeps a hole in the middle
	v_h = VERTEX.y;
	vec3 p = vec3(VERTEX.x * r, mix(-0.5, 1.25 * crest * env, v_h), VERTEX.z * r);
	vec4 v = MODELVIEW_MATRIX * vec4(p, 1.0);
	v_a = env * smoothstep(1.6, 4.6, length(v.xyz)) * smoothstep(-2.4, -1.4, UV2.x);
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	float foam = smoothstep(0.62, 0.92, v_h);
	ALBEDO = mix(body_col, foam_col, foam);
	ALPHA = v_a * mix(0.70, 0.95, foam);
}
