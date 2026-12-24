shader_type spatial;
render_mode specular_disabled;
// Snow of the course and of the hills. One colour and (optionally) one normal sample, plus the baked light of the
// course (tools/blender/bake_shade.py): long tree/house/hill shadows and contact shading without a shadow pass.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D shade_map : hint_default_white, filter_linear_mipmap, repeat_disable;
uniform vec4 shade_rect = vec4(0.0);     // world x, z of the map corner; 1 / size in metres
uniform vec3 tint = vec3(1.0);
uniform float uv_scale = 1.5;
uniform float planar = 0.0;              // > 0: texture laid flat on the world, tiles per metre
uniform float normal_depth = 0.8;        // 0 = flat (phones on the hills)
uniform bool painted = false;            // vertex colour = bare rock (or ice) of the place, its alpha = how much snow covers it
uniform sampler2D rock_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;   // tools/gen_rock.py: tone, ledges
uniform float rock_scale = 0.062;
uniform float real_range = 0.0;          // metres covered by real-time shadows: the baked ones take over beyond
uniform float glitter = 0.0;
uniform float sun_gain = 1.0;
uniform vec3 shadow_tint = vec3(0.88, 1.0, 1.17);   // snow in shadow mirrors the blue of the sky

varying float sun_vis;
varying vec3 wp;
varying vec3 wn;

vec3 to_linear(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	UV2 = (w.xz - shade_rect.xy) * shade_rect.zw;
	wp = w * rock_scale;
	wn = MODEL_NORMAL_MATRIX * NORMAL;
	if (planar > 0.0) {
		UV = w.xz * planar;
		TANGENT = normalize(vec3(1.0, 0.0, 0.0) - NORMAL * NORMAL.x);
		BINORMAL = normalize(vec3(0.0, 0.0, 1.0) - NORMAL * NORMAL.z);
	} else {
		UV *= uv_scale;
	}
	if (!painted) {
		COLOR = vec4(1.0);
	} else if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = to_linear(COLOR.rgb);   // colours are stored in sRGB
	}
}

void fragment() {
	float s = texture(shade_map, UV2).r;
	float dist = -VERTEX.z;
	sun_vis = real_range > 0.0 ? mix(1.0, s, smoothstep(real_range * 0.7, real_range, dist)) : s;
	vec3 col = texture(albedo_tex, UV).rgb * tint;
	if (painted) {
		vec3 dx = dFdx(wp); vec3 dy = dFdy(wp);
		if (COLOR.a < 0.97) {   // cliff: rock seen from the side, snow resting on its ledges
			vec2 k = abs(wn.xz); k = k * k * k; k /= k.x + k.y + 0.0001;
			vec2 r = textureGrad(rock_tex, wp.zy * vec2(1.0, -1.0), dx.zy, dy.zy).rg * k.x + textureGrad(rock_tex, wp.xy * vec2(1.0, -1.0), dx.xy, dy.xy).rg * k.y;
			float bare = smoothstep(0.40, 0.56, 1.0 - COLOR.a + (0.30 - r.g) * 0.75);
			col = mix(col, COLOR.rgb * (0.25 + 1.45 * r.r), bare);
		}
	}
	ALBEDO = col * mix(shadow_tint, vec3(1.0), sun_vis);
	AO = 0.70 + 0.20 * s;
	ROUGHNESS = 1.0;
	if (normal_depth > 0.0) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
	if (glitter > 0.0 && dist < 22.0) {   // ice crystals catching the sun: a few points that flash as the view moves
		vec2 g = floor(UV * 210.0);
		float h = fract(sin(dot(g, vec2(12.9898, 78.233))) * 43758.5453);
		float ph = fract(h * 91.7 + dot(VIEW, vec3(3.1, 5.3, 1.7)) * 1.4);
		float spark = step(0.988, h) * smoothstep(0.90, 1.0, ph) * s;
		EMISSION = vec3(glitter * spark * (1.0 - smoothstep(9.0, 22.0, dist)));
	}
}

void light() {
	float k = clamp(dot(NORMAL, LIGHT) * 0.88 + 0.12, 0.0, 1.0);   // snow scatters light: soft terminator
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * k * (LIGHT_IS_DIRECTIONAL ? sun_vis * sun_gain : 1.0) / PI;
}
