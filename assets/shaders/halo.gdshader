shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Glow that stands BEHIND its owner: a coloured rim around the rider or the power, never a white cloud over it.
// Mixed instead of added, so it also shows on sunlit snow. It fades out above the snow (floor_h, floor_n): cut by
// the ground it ended in a straight line and read as a coloured square.

uniform vec4 color : source_color = vec4(1.0);
uniform float back = 0.7;
uniform float floor_h = 100.0;                     // height of the centre above the snow, in metres
uniform vec3 floor_n = vec3(0.0, 1.0, 0.0);
uniform float floor_soft = 0.9;
varying float near_fade;
varying float over_snow;

void vertex() {
	vec4 o = VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0);
	vec4 v = o;
	v.xy += VERTEX.xy * length(MODEL_MATRIX[0].xyz);
	vec4 c = PROJECTION_MATRIX * v;
	vec3 deep = v.xyz * (1.0 + back / max(length(v.xyz), 0.01));
	vec4 n = PROJECTION_MATRIX * vec4(deep, 1.0);
	c.z = n.z / n.w * c.w;
	POSITION = c;
	near_fade = smoothstep(2.5, 7.5, length(v.xyz));   // a rival glowing right beside the lens must not tint the screen
	over_snow = floor_h + dot((INV_VIEW_MATRIX * vec4(deep - o.xyz, 0.0)).xyz, floor_n);
}

void fragment() {
	float r = clamp(1.0 - length(UV - vec2(0.5)) * 2.0, 0.0, 1.0);
	ALBEDO = mix(color.rgb, vec3(1.0), smoothstep(0.45, 1.0, r) * 0.35);
	ALPHA = near_fade * color.a * r * r * (3.0 - 2.0 * r) * smoothstep(0.0, floor_soft, over_snow);
}
