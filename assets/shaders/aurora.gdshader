shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
// Northern lights: a tall ribbon far behind the mountains; folds slide along it.

uniform vec3 low : source_color = vec3(0.15, 0.95, 0.55);
uniform vec3 high : source_color = vec3(0.45, 0.25, 0.95);
uniform float power = 0.55;

void vertex() {
	VERTEX.xz *= 1.0 + 0.05 * sin(UV.x * 14.0 + TIME * 0.10) + 0.03 * sin(UV.x * 33.0 - TIME * 0.07);
}

void fragment() {
	float x = UV.x * 26.0;
	float f = 0.5 + 0.5 * sin(x + 2.2 * sin(x * 0.31 + TIME * 0.13) + TIME * 0.10);
	float g = 0.72 + 0.28 * sin(x * 5.1 - TIME * 0.45 + 3.0 * sin(x * 0.9));
	float v = 1.0 - UV.y;
	float a = smoothstep(0.0, 0.10 + 0.10 * f, v) * pow(1.0 - v, 1.5) * (0.25 + 0.75 * f) * g;
	a *= smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);
	ALBEDO = mix(low, high, smoothstep(0.10, 0.75, v)) * a * power;
}
