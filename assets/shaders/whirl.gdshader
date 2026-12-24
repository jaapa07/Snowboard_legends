shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Whirlwind power: a funnel of violet wind with bands that climb while they spin. UV = (around, height).

uniform vec3 wind : source_color = vec3(0.52, 0.24, 0.95);
uniform vec3 crest : source_color = vec3(0.97, 0.90, 1.0);
uniform float spin = 1.0;
varying float v_a;

void vertex() {
	float y = UV.y;
	vec2 sway = vec2(sin(TIME * 5.0 + y * 3.2), cos(TIME * 4.3 + y * 2.7)) * 0.16 * y;
	vec3 p = VERTEX;
	p.xz = p.xz * (1.0 + 0.10 * sin(TIME * 9.0 + y * 7.0)) + sway;
	vec4 v = MODELVIEW_MATRIX * vec4(p, 1.0);
	v_a = smoothstep(1.6, 4.4, length(v.xyz));
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	float band = 0.5 + 0.5 * sin(UV.x * 12.566 * spin + UV.y * 10.0 - TIME * 17.0 * spin);
	float thin = smoothstep(0.55, 0.95, band);
	ALBEDO = mix(wind, crest, thin);
	ALPHA = v_a * mix(0.42, 0.92, thin) * smoothstep(0.0, 0.06, UV.y) * (1.0 - smoothstep(0.86, 1.0, UV.y));
}
