shader_type spatial;
render_mode specular_disabled;
// Lake and river ice: broad slabs of clear pale blue with thin cracks and frost patches, and a mirror of the sky that
// takes over at a glancing view. (With strong veins on a saturated blue it read as swimming-pool water.)

uniform sampler2D ice_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shade_map : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform vec4 shade_rect = vec4(0.0);
uniform vec3 deep : source_color = vec3(0.36, 0.64, 0.84);
uniform vec3 pale : source_color = vec3(0.78, 0.92, 0.99);
uniform vec3 sky : source_color = vec3(0.80, 0.91, 1.0);
uniform float sun_gain = 1.0;
varying float sun_vis;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	UV2 = (w.xz - shade_rect.xy) * shade_rect.zw;
}

void fragment() {
	float s = texture(shade_map, UV2).r;
	sun_vis = s;
	float fine = dot(texture(ice_tex, UV * 0.26).rgb, vec3(0.333));
	float wide = texture(ice_tex, UV * 0.055 + vec2(0.37, 0.11)).g;
	float crack = smoothstep(0.66, 0.95, fine);
	float frost = smoothstep(0.42, 0.80, wide);
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.0);
	vec3 c = mix(deep, pale, 0.10 + 0.50 * frost + 0.10 * fine);
	c = mix(c, sky, clamp(f * 0.85, 0.0, 0.85));
	// long soft streaks across the view: hills and sun mirrored in the ice
	float streak = smoothstep(0.50, 0.85, texture(ice_tex, vec2(UV.x * 0.10 + VIEW.x * 0.30, UV.y * 0.012)).g);
	c = mix(c, vec3(1.0), 0.42 * streak * (0.35 + 0.65 * f));
	ALBEDO = mix(c, vec3(0.97, 0.99, 1.0), crack * 0.55);
	AO = 0.74 + 0.22 * s;
	ROUGHNESS = 1.0;
}

void light() {
	float k = clamp(dot(NORMAL, LIGHT) * 0.85 + 0.15, 0.0, 1.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * k * (LIGHT_IS_DIRECTIONAL ? sun_vis * sun_gain : 1.0) / PI;
}
