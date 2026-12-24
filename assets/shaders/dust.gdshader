shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Snow dust: camera-facing particle, sunlit on top and blue below, that crumbles away instead of just fading.
// Its depth is pulled towards the lens so the quads never show a straight cut where they cross the slope.

uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 light_col : source_color = vec3(1.0);
uniform vec3 shade_col : source_color = vec3(0.66, 0.77, 0.96);
uniform float pull = 0.9;
varying float age;
varying float near_fade;

void vertex() {
	float a = INSTANCE_CUSTOM.x;
	vec2 sc = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	vec2 p = VERTEX.xy * sc;
	p = vec2(p.x * cos(a) - p.y * sin(a), p.x * sin(a) + p.y * cos(a));
	vec4 v = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	v.xy += p;
	float d = length(v.xyz);
	vec4 c = PROJECTION_MATRIX * v;
	vec4 n = PROJECTION_MATRIX * vec4(v.xyz * max(0.2, 1.0 - pull / max(d, 0.01)), 1.0);
	c.z = n.z / n.w * c.w;
	POSITION = c;
	age = INSTANCE_CUSTOM.y;
	near_fade = smoothstep(1.6, 4.2, d);
	COLOR = COLOR;
	UV2 = vec2(0.0, p.y / max(sc.y, 0.001));   // height inside the puff, whatever its rotation
}

void fragment() {
	float m = texture(tex, UV).a;
	float a = smoothstep(age * 0.55, age * 0.55 + 0.45, m);
	ALBEDO = mix(shade_col, light_col, smoothstep(-0.30, 0.28, UV2.y)) * COLOR.rgb;
	ALPHA = a * COLOR.a * near_fade;
}
