shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Volcano plume: puffs that rise, grow and drift for ever. INSTANCE_CUSTOM.x = place in the cycle.

uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 hot : source_color = vec3(1.0, 0.55, 0.25);
uniform vec3 cold : source_color = vec3(0.34, 0.27, 0.31);
uniform float height = 120.0;
varying float age;

void vertex() {
	age = fract(TIME * 0.035 + INSTANCE_CUSTOM.x);
	vec3 p = MODEL_MATRIX[3].xyz + vec3(age * age * 62.0 + sin(age * 7.0 + INSTANCE_CUSTOM.y * 6.0) * 5.0, age * height, sin(age * 5.0 + INSTANCE_CUSTOM.y * 9.0) * 7.0);
	vec4 v = VIEW_MATRIX * vec4(p, 1.0);
	float a = INSTANCE_CUSTOM.y * 6.28 + age * 1.2;
	v.xy += mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * mix(17.0, 74.0, sqrt(age));
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	ALBEDO = mix(hot, cold, smoothstep(0.0, 0.20, age));
	ALPHA = texture(tex, UV).a * smoothstep(0.0, 0.06, age) * (1.0 - smoothstep(0.45, 1.0, age)) * 0.80;
}
