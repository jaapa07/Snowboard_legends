shader_type spatial;
render_mode unshaded;
// Turbo strip: bright chevrons running downhill, readable from far away and clearly not snow.

uniform vec3 base : source_color = vec3(1.0, 0.62, 0.05);
uniform vec3 hot : source_color = vec3(1.0, 0.95, 0.45);

void fragment() {
	float x = abs(fract(UV.x) - 0.5) * 2.0;
	float v = fract(UV.y * 1.5 - x * 0.55 - TIME * 1.9);
	float band = smoothstep(0.0, 0.10, v) * (1.0 - smoothstep(0.42, 0.52, v));
	ALBEDO = mix(base, hot, band);
}
