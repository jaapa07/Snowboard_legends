shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Fog power: a bank of soft puffs in one mesh (VERTEX = centre of the puff, UV = corner, UV2 = size and seed).
// The puffs open around the lens, so whoever rides through them (first of all the one who used the power) still sees
// the course, and they fade into the snow instead of being cut by it.

uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 top_col : source_color = vec3(0.95, 0.90, 1.0);
uniform vec3 low_col : source_color = vec3(0.47, 0.34, 0.84);
uniform float fade = 1.0;
varying float v_a;
varying float v_h;
varying float v_up;

void vertex() {
	float seed = UV2.y;
	float size = UV2.x * (0.5 + 0.5 * fade);
	vec3 up = normalize(MODEL_MATRIX[1].xyz);
	vec3 p = VERTEX * (0.55 + 0.45 * fade);
	p += vec3(sin(TIME * 0.9 + seed * 17.0), 0.35 * sin(TIME * 1.2 + seed * 29.0), cos(TIME * 0.8 + seed * 11.0)) * 0.45;
	vec3 w = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	vec4 v = VIEW_MATRIX * vec4(w, 1.0);
	v_a = smoothstep(4.5, 9.5, length(v.xyz)) * fade;
	vec2 k = UV - vec2(0.5);
	vec2 q = vec2(k.x, -k.y) * size * step(0.01, v_a);
	v_up = -k.y;
	v_h = dot(w + (INV_VIEW_MATRIX * vec4(q, 0.0, 0.0)).xyz - MODEL_MATRIX[3].xyz, up);
	v.xy += q;
	POSITION = PROJECTION_MATRIX * v;
	float a = seed * 6.28 + TIME * (seed - 0.5) * 0.8;
	UV = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * k + vec2(0.5);
}

void fragment() {
	float m = texture(tex, UV).a;
	ALBEDO = mix(low_col, top_col, smoothstep(-0.30, 0.24, v_up + (m - 0.5) * 0.18));
	ALPHA = smoothstep(0.10, 0.52, m) * v_a * 0.88 * smoothstep(0.0, 0.8, v_h);
}
