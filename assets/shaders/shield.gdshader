shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;
// Aurora shield: a bubble that is bright at the rim and nearly clear in the middle, so the rider stays readable inside.

uniform vec3 cold : source_color = vec3(0.16, 0.80, 1.0);
uniform vec3 green : source_color = vec3(0.30, 1.0, 0.62);
uniform float power = 1.0;

void fragment() {
	float f = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float band = 0.5 + 0.5 * sin(UV.y * 13.0 + sin(UV.x * 12.566 + TIME * 1.6) * 1.3 - TIME * 3.2);
	float rim = pow(f, 2.2);
	ALBEDO = mix(mix(cold, green, band), vec3(1.0), smoothstep(0.72, 1.0, f) * 0.6);
	ALPHA = power * clamp(0.08 + 0.10 * band + 0.85 * rim, 0.0, 0.95);
}
