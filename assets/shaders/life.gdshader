shader_type spatial;
render_mode specular_disabled;
// Spectators, penguins, the yeti (kind 0), deer (1) and crows (2): all movement happens here, one draw per group.
// Vertex data from tools/blender/build_life.py: UV.x limb weight, UV.y part, UV2.x variant, UV2.y camera flash.
// INSTANCE_CUSTOM: x jacket colour, y accent colour, z what is worn, w own rhythm.

uniform int kind = 0;
uniform float excite = 0.15;             // 0 calm .. 1 wild (deer: gallop, crows: in flight)
uniform float clock = 0.0;               // own clock, so the rhythm can speed up without jumping
uniform vec3 palette[8] : source_color;
uniform vec3 skin[4] : source_color;
varying vec3 tint;
varying float glow;

vec3 lin(vec3 c) {
	return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThan(c, vec3(0.04045)));
}

void vertex() {
	vec4 cd = INSTANCE_CUSTOM;
	float w = UV.x;
	float part = floor(UV.y * 10.0 + 0.5);
	float var = floor(UV2.x * 10.0 + 0.5);
	float ph = clock + cd.w * 6.2832;
	glow = 0.0;
	if (kind == 0) {
		float e = clamp(excite * (0.75 + cd.w * 0.5), 0.0, 1.0);
		float beat = sin(ph);
		VERTEX.y += w * (mix(-0.62, 0.04, smoothstep(0.10, 0.65, e + cd.z * 0.15)));
		VERTEX.x += w * sin(ph + sign(VERTEX.x) * 0.5) * mix(0.05, 0.20, e);
		VERTEX.x += sin(ph * 0.5) * 0.045 * VERTEX.y;
		VERTEX.y += pow(abs(beat), 1.4) * mix(0.0, 0.40, e) * step(0.22, cd.z + e * 0.5);
		float hat = 1.0 + floor(cd.z * 2.99);
		float prop = 4.0 + floor(fract(cd.z * 7.31 + cd.w) * 4.99);
		if (UV2.y > 0.5) {
			float t = fract(TIME * 0.23 + cd.w * 17.0);
			glow = step(0.965, t);
			var = glow > 0.5 ? var : 9.0;
		}
		if (var > 0.5 && var != hat && var != prop) {
			VERTEX = vec3(0.0, 0.9, 0.0);   // not worn by this one
		}
	} else if (kind == 1) {
		float a = sin(ph + (w < 0.0 ? 2.2 : 0.0)) * excite;
		VERTEX.z += a * w * 0.62;
		VERTEX.y += abs(w) * max(0.0, a) * 0.18;
		VERTEX.y += (sin(ph * 1.0) * 0.5 + 0.5) * 0.34 * excite + VERTEX.z * cos(ph) * 0.13 * excite;
		VERTEX.y -= (1.0 - excite) * smoothstep(0.55, 1.3, VERTEX.z) * (0.45 + 0.45 * sin(TIME * 0.35 + cd.w * 6.0));   // grazing
	} else {
		float f = abs(w);
		VERTEX.x = mix(sign(VERTEX.x) * min(abs(VERTEX.x), 0.13), VERTEX.x, max(excite, 1.0 - step(0.02, f)));
		VERTEX.y += sin(ph * 2.2) * f * 0.42 * excite;
		VERTEX.y += (1.0 - excite) * max(0.0, sin(TIME * 2.0 + cd.w * 20.0) - 0.7) * 0.25 * step(VERTEX.z * -1.0, -0.12);
	}
	vec3 c = OUTPUT_IS_SRGB ? COLOR.rgb : lin(COLOR.rgb);   // the web renderer works in sRGB
	if (part == 1.0) {
		c *= palette[int(cd.x * 7.99)];
	} else if (part == 2.0) {
		c *= palette[int(cd.y * 7.99)];
	} else if (part == 3.0) {
		c *= skin[int(fract(cd.w * 9.7) * 3.99)];
	}
	tint = c;
}

void fragment() {
	ALBEDO = tint;
	EMISSION = vec3(glow);
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * clamp(dot(NORMAL, LIGHT) * 0.75 + 0.25, 0.0, 1.0) / PI;
}
