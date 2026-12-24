shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// One firework = one mesh of spark quads: NORMAL holds the direction and speed of each spark, UV2.x its luck.

uniform float age = 0.0;
uniform float radius = 16.0;
uniform vec3 col_a : source_color = vec3(1.0, 0.7, 0.2);
uniform vec3 col_b : source_color = vec3(1.0, 0.3, 0.4);
varying float life;
varying vec3 tone;

void vertex() {
	float t = max(age - UV2.x * 0.05, 0.0);
	vec3 p = VERTEX * radius * (1.0 - exp(-2.6 * t)) + vec3(0.0, -3.4 * t * t, 0.0);
	vec3 q = VERTEX * radius * (1.0 - exp(-2.6 * max(t - 0.10, 0.0))) + vec3(0.0, -3.4 * max(t - 0.10, 0.0) * max(t - 0.10, 0.0), 0.0);
	vec4 a = MODELVIEW_MATRIX * vec4(p, 1.0);
	vec4 b = MODELVIEW_MATRIX * vec4(q, 1.0);
	vec2 d = a.xy - b.xy;
	float l = length(d);
	d = l > 0.001 ? d / l : vec2(0.0, 1.0);
	life = clamp(1.0 - t / (1.25 + UV2.x * 0.55), 0.0, 1.0);
	float s = radius * 0.026 * (0.4 + life);
	vec4 v = mix(b, a, UV.y);
	v.xy += vec2(-d.y, d.x) * (UV.x - 0.5) * 2.0 * s + d * (UV.y - 0.5) * 2.0 * s;
	POSITION = PROJECTION_MATRIX * v;
	tone = mix(col_a, col_b, step(0.62, UV2.x));
}

void fragment() {
	float x = 1.0 - abs(UV.x - 0.5) * 2.0;
	float twinkle = 0.65 + 0.35 * sin(TIME * 34.0 + UV2.x * 90.0);
	ALBEDO = mix(tone, vec3(1.0), smoothstep(0.55, 1.0, x * UV.y) * 0.8) * x * x * UV.y * life * twinkle * 1.6;
}
