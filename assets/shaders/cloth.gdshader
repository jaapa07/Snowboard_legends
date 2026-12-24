shader_type spatial;
render_mode specular_disabled;
// Flags, bunting, inflatable arches and boards. UV.x = freedom in the wind. With an atlas: printed boards, whose
// cell comes from `cell` or, for many boards in one draw, from INSTANCE_CUSTOM.x.

uniform bool printed = false;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform float cell = 0.0;
uniform float wind = 1.0;
varying vec3 tint;

vec3 lin(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	if (printed) {
		float c = floor(cell + INSTANCE_CUSTOM.x + 0.5);
		UV += vec2(mod(c, 2.0) * 0.5, floor(c * 0.5) * 0.125);
		tint = vec3(1.0);
	} else {
		float t = TIME * 5.5 * wind + MODEL_MATRIX[3].x * 0.7 + MODEL_MATRIX[3].z * 0.4;
		float k = UV.x * wind;
		VERTEX.z += (sin(t + VERTEX.x * 2.6 + VERTEX.y * 1.1) * 0.26 + 0.10) * k;
		VERTEX.x += sin(t * 0.7 + VERTEX.y * 0.8) * 0.06 * k;
		vec3 c = COLOR.rgb * (UV.y > 0.05 ? INSTANCE_CUSTOM.rgb : vec3(1.0));
		tint = OUTPUT_IS_SRGB ? c : lin(c);   // the web renderer works in sRGB
	}
}

void fragment() {
	ALBEDO = printed ? texture(atlas, UV).rgb : tint;
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * clamp(dot(NORMAL, LIGHT) * 0.62 + 0.38, 0.0, 1.0) / PI;
}
