class_name TrackRuntime
extends Node3D
## Instantiates an authored course (GLB) and its runtime data (JSON): materials, sky/light, feature colliders,
## instanced vegetation/props, coins, item stations, lift visuals. Provides spline projection for race logic and AI.

signal coin_taken(index: int)

const PROPS_GLB := "res://assets/models/props/props.glb"
const ITEMS_GLB := "res://assets/models/items/items.glb"
const COIN_RESPAWN := 6.0
const STATION_RESPAWN := 2.0

var def: TrackDefinition
var data: Dictionary = {}
var length: float = 0.0
var ds: float = 2.0
var pos: PackedVector3Array = PackedVector3Array()
var right: PackedVector3Array = PackedVector3Array()
var fwd: PackedVector3Array = PackedVector3Array()
var nrm: PackedVector3Array = PackedVector3Array()
var width: PackedFloat32Array = PackedFloat32Array()
var curv: PackedFloat32Array = PackedFloat32Array()
var checkpoints: PackedFloat32Array = PackedFloat32Array()
var finish_s: float = 0.0
var lift_s: float = 0.0
var zones: Array[Dictionary] = []
var ramps: Array[Dictionary] = []
var splits: Array[Dictionary] = []
var platforms: Array[Dictionary] = []
var rails: Array[Dictionary] = []      ## {a: Vector3, b: Vector3, pts: PackedVector3Array, s}
var hazards: Array[Dictionary] = []
var item_s: Array[float] = []
var coins: Array[Dictionary] = []      ## {p: Vector3, s, t_respawn}
var stations: Array[Dictionary] = []   ## {p, slot, node, cooldown}
var coin_mm: MultiMeshInstance3D
var sun: DirectionalLight3D
var env: WorldEnvironment
var lift_bottom: Vector3
var lift_top: Vector3
var spawn_points: Array[Vector3] = []
var _coin_spin: float = 0.0
var _mats: Dictionary = {}
var quality: int = 1

func setup(track_def: TrackDefinition, q: int = 1, with_visuals: bool = true) -> void:
	def = track_def
	quality = q
	# course dressing is static or animated in _process (coins, stations, cabins): no physics interpolation
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	name = "Track_" + String(def.id)
	data = JSON.parse_string(FileAccess.get_file_as_string(def.data_path))
	_parse()
	var scene := (load(def.scene_path) as PackedScene).instantiate()
	add_child(scene)
	_apply_materials(scene)
	_build_feature_colliders()
	if with_visuals:
		_build_environment()
		_build_props()
		_build_lift()
		_build_gates()
	_build_coins(with_visuals)
	_build_stations(with_visuals)

# ---------------------------------------------------------------- data
func _v(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func _parse() -> void:
	length = float(data.length)
	ds = float(data.ds)
	for smp in data.samples:
		pos.append(_v(smp.p)); right.append(_v(smp.r)); fwd.append(_v(smp.f)); nrm.append(_v(smp.n))
		width.append(float(smp.w)); curv.append(float(smp.c))
	for c in data.checkpoints:
		checkpoints.append(float(c))
	finish_s = float(data.finish_s)
	lift_s = float(data.lift_s)
	lift_bottom = _v(data.lift.bottom)
	lift_top = _v(data.lift.top)
	for sp in data.spawns:
		spawn_points.append(_v(sp.pos))
	for f in data.features:
		match String(f.type):
			"zone":
				zones.append({"kind": String(f.kind), "s0": float(f.s0), "s1": float(f.s1), "lat0": float(f.lat0), "lat1": float(f.lat1), "force": float(f.get("force", 0.0))})
			"ramp":
				ramps.append({"s": float(f.s), "lat": float(f.lat), "w": float(f.w), "h": float(f.h), "l": float(f.l), "corners": f.corners})
			"split":
				splits.append({"s0": float(f.s0), "s1": float(f.s1), "div": float(f.div), "kind": String(f.kind), "h": float(f.get("height", 1.6))})
			"platform":
				platforms.append({"s0": float(f.s0), "s1": float(f.s1), "lat": float(f.lat), "w": float(f.w), "h": float(f.h), "kind": String(f.kind)})
			"rail":
				var pts := PackedVector3Array()
				for p in f.points:
					pts.append(_v(p))
				rails.append({"s": float(f.s), "lat": float(f.lat), "pts": pts, "a": pts[0], "b": pts[pts.size() - 1]})
			"hazard":
				hazards.append({"s": float(f.s), "lat": float(f.lat), "kind": String(f.kind), "pos": _v(f.pos), "yaw": float(f.yaw)})
			"items":
				item_s.append(float(f.s))
			"coins":
				pass

func idx_at(s: float) -> int:
	return clampi(int(round(s / ds)), 0, pos.size() - 1)

func point_at(s: float, lat: float = 0.0, h: float = 0.0) -> Vector3:
	## Banked surface point (same math as the Blender builder).
	var i0 := clampi(int(floor(s / ds)), 0, pos.size() - 2)
	var t := clampf(s / ds - i0, 0.0, 1.0)
	var c := pos[i0].lerp(pos[i0 + 1], t)
	var r := right[i0].lerp(right[i0 + 1], t).normalized()
	var smp: Dictionary = data.samples[i0]
	var b := deg_to_rad(float(smp.b))
	return c + r * lat * cos(b) + Vector3.UP * (-lat * sin(b) + h)

func frame_at(s: float) -> Basis:
	var i := idx_at(s)
	var f := fwd[i]
	var n := nrm[i]
	var r := f.cross(n).normalized() * -1.0
	return Basis(r, n, -f).orthonormalized()

func project(p: Vector3, hint: int = -1) -> Dictionary:
	## Returns {idx, s, lat, dist, height}: nearest centreline sample in a window around hint (global search if none).
	var best := -1
	var best_d := INF
	var lo := 0
	var hi := pos.size() - 1
	if hint >= 0:
		lo = maxi(0, hint - 20)
		hi = mini(pos.size() - 1, hint + 30)
	var step := 1 if hint >= 0 else 4
	var i := lo
	if hint >= 0:   # normal tick: walk downhill from the last sample; the wide window is only for jumps/respawns
		best = clampi(hint, lo, hi)
		best_d = Vector2(p.x - pos[best].x, p.z - pos[best].z).length_squared()
		for dir in [1, -1]:
			var j: int = best + dir
			while j >= lo and j <= hi:
				var dj := Vector2(p.x - pos[j].x, p.z - pos[j].z).length_squared()
				if dj >= best_d:
					break
				best_d = dj; best = j
				j += dir
		if best_d < 900.0 and best > lo and best < hi:
			i = hi + 1   # found: skip the full scan
	while i <= hi:
		var d := Vector2(p.x - pos[i].x, p.z - pos[i].z).length_squared()
		if d < best_d:
			best_d = d; best = i
		i += step
	if hint < 0:
		var l2 := maxi(0, best - 6)
		var h2 := mini(pos.size() - 1, best + 6)
		for j in range(l2, h2 + 1):
			var d := Vector2(p.x - pos[j].x, p.z - pos[j].z).length_squared()
			if d < best_d:
				best_d = d; best = j
	var rel := p - pos[best]
	var along := rel.dot(fwd[best])
	var s := clampf(best * ds + along, 0.0, length)
	var lat := Vector2(rel.x, rel.z).dot(Vector2(right[best].x, right[best].z))
	return {"idx": best, "s": s, "lat": lat, "dist": sqrt(best_d), "height": rel.y}

func half_width(s: float) -> float:
	return width[idx_at(s)] * 0.5

func zone_at(s: float, lat: float) -> Dictionary:
	for z in zones:
		if s >= z.s0 and s <= z.s1 and lat >= z.lat0 and lat <= z.lat1:
			return z
	return {}

func zones_at(s: float, lat: float) -> Array:
	var out: Array = []
	for z in zones:
		if s >= z.s0 and s <= z.s1 and lat >= z.lat0 and lat <= z.lat1:
			out.append(z)
	return out

# ---------------------------------------------------------------- materials & environment
func _tex(name: String) -> Texture2D:
	return load("res://assets/textures/%s.png" % name)

## Photographic CC0 materials (Poly Haven / ambientCG, see tools/fetch_cc0.py): neutral-mean albedo + OpenGL
## normal + roughness. The stylised palette stays: each surface is tinted by its authored colour.
const SNOW_TINT := {"snow_day": Color(0.93, 0.96, 1.0), "snow_soft": Color(0.95, 0.97, 1.0), "snow_night": Color(0.66, 0.73, 0.98),
	"snow_ash": Color(0.86, 0.82, 0.82), "snow_storm": Color(0.88, 0.92, 0.97), "snow_sky": Color(0.97, 0.94, 1.0)}
const PHOTO := {"divider_rocks": "rock_cliff", "divider_lava_rocks": "rock_dark",
	"metal_dark": "metal_plate", "ramp_metal": "metal_plate", "platform_metal": "metal_plate",
	"platform_walkway": "wood_planks", "platform_roof": "wood_planks"}

func _cc0(name: String) -> Texture2D:
	return load("res://assets/textures/cc0/%s.jpg" % name)

func _photo(m: StandardMaterial3D, set_name: String, normal_scale: float = 1.0) -> void:
	m.albedo_texture = _cc0(set_name + "_albedo")
	m.normal_enabled = true; m.normal_texture = _cc0(set_name + "_normal"); m.normal_scale = normal_scale
	m.roughness_texture = _cc0(set_name + "_rough"); m.roughness_texture_channel = BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.roughness = 1.0

const SHADE_MARGIN := 60.0   ## same values as tools/blender/bake_shade.py
const SHADE_TEXEL := 0.7
var _shade: Texture2D
var _shade_rect := Vector4.ZERO

func _load_shade() -> void:
	## Baked light of this course (long shadows + contact shading), laid over the world from above.
	var path := "res://assets/textures/shade/%s.png" % String(data.id)
	if _shade or not ResourceLoader.exists(path):
		return
	_shade = load(path)
	var lo := Vector2(INF, INF)
	for p in pos:
		lo = lo.min(Vector2(p.x, p.z))
	lo -= Vector2.ONE * SHADE_MARGIN
	_shade_rect = Vector4(lo.x, lo.y, 1.0 / (_shade.get_width() * SHADE_TEXEL), 1.0 / (_shade.get_height() * SHADE_TEXEL))

func _shader(name: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/%s.gdshader" % name)
	if _shade:
		m.set_shader_parameter("shade_map", _shade)
		m.set_shader_parameter("shade_rect", _shade_rect)
	return m

func _snow(albedo: Texture2D, normal: Texture2D, tint: Color, uv: float, planar: float, depth: float) -> ShaderMaterial:
	var m := _shader("snow")
	m.set_shader_parameter("albedo_tex", albedo)
	m.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b))
	m.set_shader_parameter("uv_scale", uv)
	m.set_shader_parameter("planar", planar)
	if depth > 0.0:
		m.set_shader_parameter("normal_tex", normal)
	m.set_shader_parameter("normal_depth", depth)
	m.set_shader_parameter("sun_gain", 1.42 if is_compat() else 1.15)
	m.set_shader_parameter("real_range", (110.0 if quality >= 2 else 80.0) if real_shadows(quality) else 0.0)
	return m

func material(key: String, original: Material = null) -> Material:
	if _mats.has(key):
		return _mats[key]
	_load_shade()
	var light := quality == 0 and Game.perf_low()
	var tint: Color = SNOW_TINT.get(String(data.snow), Color(0.93, 0.96, 1.0))
	var out: Material
	match key:
		"track_groomed":
			out = _snow(_tex("snow_piste_albedo"), _tex("snow_piste_normal"), tint * 0.99, 1.5, 0.0, 0.8)
			(out as ShaderMaterial).set_shader_parameter("glitter", 0.0 if light else 1.6)
		"track_berm":
			out = _snow(_cc0("snow_powder_albedo"), _cc0("snow_powder_normal"), tint * 0.97, 1.2, 0.0, 0.0 if light else 1.0)
		"track_slush":
			out = _snow(_cc0("snow_powder_albedo"), _cc0("snow_powder_normal"), Color(0.66, 0.74, 0.84), 1.0, 0.0, 1.4)
		"track_ice":
			out = _shader("ice")
			(out as ShaderMaterial).set_shader_parameter("ice_tex", _cc0("ice_albedo"))
			(out as ShaderMaterial).set_shader_parameter("sun_gain", 1.25 if is_compat() else 1.1)
			if String(data.get("theme", "day")) == "night":
				(out as ShaderMaterial).set_shader_parameter("sky", Color(0.42, 0.52, 0.86))
		"track_boost":
			out = _shader("boost")
		"terrain_snow":
			out = _snow(_cc0("snow_powder_albedo"), _cc0("snow_powder_normal"), tint * 0.96, 1.0, 0.12, 0.0 if light else 0.9)
			(out as ShaderMaterial).set_shader_parameter("painted", true)
			(out as ShaderMaterial).set_shader_parameter("rock_tex", _tex("rock_face"))
		"ramp_snow":
			out = _snow(_tex("snow_piste_albedo"), _tex("snow_piste_normal"), tint, 1.0, 0.25, 0.0 if light else 0.6)
		"painted":   # tunnel insides: lamps, daylight at the mouths and rock shading are in the vertex colours
			var q := StandardMaterial3D.new()
			q.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			q.vertex_color_use_as_albedo = true; q.vertex_color_is_srgb = true
			q.cull_mode = BaseMaterial3D.CULL_DISABLED
			out = q
		"backdrop":   # painted mountains: their light and haze are already in the colours
			var b := StandardMaterial3D.new()
			b.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			b.vertex_color_use_as_albedo = true; b.vertex_color_is_srgb = true
			b.disable_fog = true
			out = b
		_:
			if not PHOTO.has(key) or not (original is StandardMaterial3D):
				return null
			var o := original as StandardMaterial3D
			var m := o.duplicate() as StandardMaterial3D
			_photo(m, String(PHOTO[key]), 1.2)
			m.uv1_triplanar = true
			m.uv1_scale = Vector3.ONE * 0.35
			m.albedo_color = Color(o.albedo_color.r * 1.35, o.albedo_color.g * 1.35, o.albedo_color.b * 1.35, o.albedo_color.a)
			if o.metallic > 0.3:
				m.metallic = o.metallic
			if light:
				m.roughness_texture = null; m.roughness = 0.85
				m.normal_enabled = false; m.normal_texture = null   # three samples per map: keep only the colour
			m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			out = m
	out.resource_name = key
	_mats[key] = out
	return out

func _apply_materials(root: Node) -> void:
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		for si in m.mesh.get_surface_count():
			var sm := m.mesh.surface_get_material(si)
			if sm == null:
				continue
			var rep := material(sm.resource_name, sm)
			if rep:
				m.set_surface_override_material(si, rep)
		if not real_shadows(quality):
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if m.name.begins_with("terrain") or m.name.begins_with("course_surface") or m.name.begins_with("mtn"):
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if m.name.begins_with("terrain") and quality == 0 and Game.perf_low():
			m.visibility_range_end = 760.0   # the camera reaches further only for the mountains

func _build_environment() -> void:
	env = WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var sm := ProceduralSkyMaterial.new()
	var top := Color(String(data.sky[0])); var hor := Color(String(data.sky[1]))
	sm.sky_top_color = top; sm.sky_horizon_color = hor
	sm.ground_horizon_color = hor; sm.ground_bottom_color = hor.darkened(0.3)
	sm.sun_angle_max = 22.0
	sm.sun_curve = 0.08
	sm.sky_curve = 0.12
	sm.sky_energy_multiplier = 1.05
	sm.ground_curve = 0.04
	var theme0 := String(data.theme)
	var pano_path := "res://assets/sky/sky_%s.jpg" % theme0
	if ResourceLoader.exists(pano_path) and OS.get_environment("SBL_NO_PANO") == "":
		# photographic CC0 sky dome (Poly Haven pure-sky HDRI, tone-mapped and graded per theme)
		var pm := PanoramaSkyMaterial.new()
		pm.panorama = load(pano_path)
		pm.filter = true
		pm.energy_multiplier = 1.0
		sky.sky_material = pm
		sky.radiance_size = Sky.RADIANCE_SIZE_64 if quality == 0 else Sky.RADIANCE_SIZE_128
		# turn the dome so the photographed sun sits where the course's sun light comes from
		var meta = JSON.parse_string(FileAccess.get_file_as_string("res://assets/sky/sky_meta.json"))
		if meta is Dictionary and (meta.sun_uv as Dictionary).has(theme0):
			var u := float(meta.sun_uv[theme0][0])
			e.sky_rotation = Vector3(0, deg_to_rad(float(data.sun[1])) - (u - 0.5) * TAU, 0)
	else:
		sky.sky_material = sm
	e.background_mode = Environment.BG_SKY; e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 0.6
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC; e.tonemap_exposure = 1.0; e.tonemap_white = 6.0
	e.fog_enabled = true; e.fog_light_color = Color(String(data.fog)); e.fog_density = 0.0016 if not (Game.perf_low() and quality == 0) else 0.0035
	e.fog_aerial_perspective = 0.55; e.fog_sky_affect = 0.35
	# valley haze: height fog thickens towards the lower slopes for depth
	e.fog_height = float(pos[pos.size() - 1].y) + 20.0; e.fog_height_density = 0.004
	e.glow_enabled = quality >= 1; e.glow_intensity = 0.45; e.glow_strength = 0.9; e.glow_bloom = 0.03; e.glow_hdr_threshold = 1.1
	e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	# contact shading around trees, props, riders and course edges
	e.ssao_enabled = quality >= 1; e.ssao_radius = 1.6; e.ssao_intensity = 1.6; e.ssao_power = 1.4; e.ssao_detail = 0.6
	e.ssao_light_affect = 0.15
	e.ssil_enabled = quality >= 2; e.ssil_radius = 4.0; e.ssil_intensity = 0.6
	e.adjustment_enabled = true; e.adjustment_saturation = 1.24; e.adjustment_contrast = 1.12
	var theme := String(data.theme)
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(float(data.sun[0]), float(data.sun[1]), 0)
	sun.light_energy = 1.25
	sun.light_color = Color(1.0, 0.97, 0.92)
	sun.shadow_enabled = real_shadows(quality)
	sun.shadow_blur = 1.4
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.2
	sun.light_angular_distance = 0.8   # slightly soft penumbra
	sun.directional_shadow_max_distance = 160.0 if quality >= 2 else 100.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if quality >= 2 else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_blend_splits = quality >= 2
	match theme:
		"night":
			# moonlit: brighter cool ambient so riders read against the snow; lanterns carry the warm accents
			sun.light_energy = 0.55; sun.light_color = Color(0.62, 0.72, 1.0); e.ambient_light_energy = 1.15
			e.tonemap_exposure = 1.15
			e.fog_density = 0.004; e.glow_intensity = 0.8; e.glow_hdr_threshold = 0.9
		"volcano":
			sun.light_color = Color(1.0, 0.8, 0.65); e.fog_density = 0.0028
		"storm":
			sun.light_energy = 0.8; e.fog_density = 0.0045
		"sky":
			sun.light_color = Color(1.0, 0.9, 0.95)
	if is_compat():
		_compat_light(e, theme)
	env.environment = e
	add_child(env)
	add_child(sun)
	_build_clouds(theme)

static func is_compat() -> bool:
	return RenderingServer.get_current_rendering_method() == "gl_compatibility"

static func real_shadows(q: int) -> bool:
	## The web renderer draws a shadowed sun in a second pass added in display space: the snow burns to white and every
	## object is drawn twice. There the baked light of the course (shade map) and the rider blobs do the job at any quality.
	return q >= 1 and not is_compat()

func _compat_light(e: Environment, theme: String) -> void:
	## The web renderer (Compatibility) adds light in display space, so the desktop light sum burnt the snow to flat
	## white. Here sunlit snow lands just under white and slopes turned away from the sun fall to a cool blue.
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	e.tonemap_exposure = 1.0
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_sky_contribution = 0.0
	var amb := Color(0.66, 0.76, 0.96); var amb_e := 0.66
	var sun_e := 0.78; var sun_c := Color(1.0, 0.94, 0.82)
	match theme:
		"night": amb = Color(0.76, 0.80, 0.94); amb_e = 0.56; sun_e = 0.40; sun_c = Color(0.92, 0.94, 1.0)
		"volcano": amb = Color(0.60, 0.60, 0.74); amb_e = 0.66; sun_e = 0.56; sun_c = Color(1.0, 0.80, 0.62)
		"storm": amb = Color(0.66, 0.75, 0.90); amb_e = 0.72; sun_e = 0.42; sun_c = Color(0.95, 0.97, 1.0)
		"sky": amb = Color(0.72, 0.72, 0.94); amb_e = 0.68; sun_e = 0.70; sun_c = Color(1.0, 0.91, 0.82)
		"station": amb = Color(0.62, 0.70, 0.86); amb_e = 0.68; sun_e = 0.56; sun_c = Color(1.0, 0.92, 0.80)
		"forest": amb = Color(0.58, 0.72, 0.88)
	e.ambient_light_color = amb; e.ambient_light_energy = amb_e
	sun.light_energy = sun_e; sun.light_color = sun_c
	e.adjustment_saturation = 1.08 if theme != "night" else 0.92; e.adjustment_contrast = 1.05
	e.glow_enabled = false
	e.fog_aerial_perspective = 0.35

var _clouds: MultiMeshInstance3D
var _cloud_base: Array[Transform3D] = []

func _build_clouds(theme: String) -> void:
	## Stylised cloud banks: soft billboard puffs scattered high above and around the course, drifting slowly.
	var lo := Vector3(INF, INF, INF); var hi := Vector3(-INF, -INF, -INF)
	for i in range(0, pos.size(), 8):
		lo = lo.min(pos[i]); hi = hi.max(pos[i])
	var ctr := (lo + hi) * 0.5
	var span := maxf(hi.x - lo.x, hi.z - lo.z) * 0.5 + 350.0
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	var count: int = [14, 26, 36][clampi(quality, 0, 2)]
	if Game.perf_low() and quality == 0:
		count = 6
	mm.instance_count = count * 4
	var q := QuadMesh.new(); q.size = Vector2(1, 1)
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.disable_fog = false
	if ResourceLoader.exists("res://assets/sprites/fx/puff.png"):
		m.albedo_texture = load("res://assets/sprites/fx/puff.png")
	q.material = m
	mm.mesh = q
	var col := {"night": Color(0.42, 0.48, 0.72, 0.75), "volcano": Color(0.55, 0.5, 0.5, 0.8), "storm": Color(0.82, 0.85, 0.92, 0.9), "sky": Color(1.0, 0.92, 0.96, 0.9)}.get(theme, Color(1, 1, 1, 0.9)) as Color
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(String(def.id))
	var k := 0
	for c in count:
		var a := rng.randf() * TAU
		var r := span * rng.randf_range(0.55, 1.15)
		var base := Vector3(ctr.x + cos(a) * r, hi.y + rng.randf_range(90.0, 200.0), ctr.z + sin(a) * r)
		var size := rng.randf_range(70.0, 150.0)
		for p in 4:   # each cloud = 4 overlapping puffs of different size and brightness
			var off := Vector3(rng.randf_range(-0.6, 0.6), rng.randf_range(-0.12, 0.2), rng.randf_range(-0.6, 0.6)) * size
			var sz := size * rng.randf_range(0.55, 1.0)
			var t := Transform3D(Basis().scaled(Vector3(sz * 1.6, sz, 1.0)), base + off)
			mm.set_instance_transform(k, t)
			mm.set_instance_color(k, col.lightened(rng.randf_range(0.0, 0.15)) * Color(1, 1, 1, rng.randf_range(0.7, 1.0)))
			_cloud_base.append(t)
			k += 1
	_clouds = MultiMeshInstance3D.new()
	_clouds.multimesh = mm
	_clouds.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_clouds.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_clouds)

func _drift_clouds(delta: float) -> void:
	if _clouds == null:
		return
	_cloud_t += delta
	_clouds.position = Vector3(1.6, 0, 0.6) * _cloud_t   # slow wind drift

var _cloud_t := 0.0

# ---------------------------------------------------------------- colliders for features
const LAYER_TERRAIN := 1
const LAYER_OBSTACLE := 4   ## loose obstacles (logs, rocks, wagons): a rider hopping over one ignores this layer for a moment

func _static(name_: String) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.name = name_
	b.collision_layer = 1
	b.collision_mask = 0
	add_child(b)
	return b

func _convex(body: StaticBody3D, pts: PackedVector3Array) -> void:
	var cs := CollisionShape3D.new()
	var sh := ConvexPolygonShape3D.new()
	sh.points = pts
	cs.shape = sh
	body.add_child(cs)

func _strip_convex(body: StaticBody3D, s0: float, s1: float, lat: float, w: float, h: float, step: float = 4.0, taper: float = 4.0) -> void:
	var s := s0
	while s < s1 - 0.01:
		var s2 := minf(s + step, s1)
		var pts := PackedVector3Array()
		for sv in [s, s2]:
			var t := 1.0 if taper <= 0.0 else clampf(minf((sv - s0) / taper, (s1 - sv) / taper), 0.0, 1.0)
			for dl in [-w * 0.5, w * 0.5]:
				pts.append(point_at(sv, lat + dl, -0.3))
				pts.append(point_at(sv, lat + dl * 0.8, maxf(0.05, h * t)))
		_convex(body, pts)
		s = s2

func _build_feature_colliders() -> void:
	var b := _static("FeatureColliders")
	for r in ramps:
		var pts := PackedVector3Array()
		for c in r.corners:
			pts.append(_v(c))
		pts.append(_v(r.corners[0]) + Vector3.DOWN * 0.3)
		pts.append(_v(r.corners[1]) + Vector3.DOWN * 0.3)
		_convex(b, pts)
	for sp in splits:
		_strip_convex(b, sp.s0, sp.s1, 0.0, sp.div, sp.h + 0.6)
	for pl in platforms:
		var L := 7.0
		var inp := PackedVector3Array([point_at(pl.s0, pl.lat - pl.w / 2, -0.05), point_at(pl.s0, pl.lat + pl.w / 2, -0.05),
			point_at(pl.s0 + L, pl.lat - pl.w / 2, pl.h), point_at(pl.s0 + L, pl.lat + pl.w / 2, pl.h),
			point_at(pl.s0 + L, pl.lat - pl.w / 2, -0.3), point_at(pl.s0 + L, pl.lat + pl.w / 2, -0.3)])
		_convex(b, inp)
		_strip_convex(b, pl.s0 + L - 0.3, pl.s1 - L + 0.3, pl.lat, pl.w * 1.25, pl.h, 4.0, 0.0)
		var outp := PackedVector3Array([point_at(pl.s1 - L, pl.lat - pl.w / 2, pl.h), point_at(pl.s1 - L, pl.lat + pl.w / 2, pl.h),
			point_at(pl.s1, pl.lat - pl.w / 2, -0.05), point_at(pl.s1, pl.lat + pl.w / 2, -0.05),
			point_at(pl.s1 - L, pl.lat - pl.w / 2, -0.3), point_at(pl.s1 - L, pl.lat + pl.w / 2, -0.3)])
		_convex(b, outp)
	for hz in hazards:
		var hb := _static("Hazard_" + hz.kind)
		hb.collision_layer = LAYER_OBSTACLE
		var cs := CollisionShape3D.new()
		match String(hz.kind):
			"log":
				var bx := BoxShape3D.new(); bx.size = Vector3(6.0, 0.9, 0.9); cs.shape = bx; cs.position = Vector3(0, 0.45, 0)
			"wagon":
				var bx := BoxShape3D.new(); bx.size = Vector3(2.6, 3.2, 7.0); cs.shape = bx; cs.position = Vector3(0, 1.6, 0)
			_:
				var sp := SphereShape3D.new(); sp.radius = 1.6; cs.shape = sp; cs.position = Vector3(0, 0.6, 0)
		hb.add_child(cs)
		hb.position = hz.pos
		hb.rotation.y = hz.yaw
		var lib_name: String = hz.kind
		var mesh := Registry.mesh_of(PROPS_GLB, lib_name)
		if mesh:
			var mi := MeshInstance3D.new(); mi.mesh = mesh
			hb.add_child(mi)

# ---------------------------------------------------------------- props & vegetation (instanced)
func _build_props() -> void:
	var groups: Dictionary = {}
	for arr_name in ["props", "vegetation"]:
		for pr in data.get(arr_name, []):
			var k: String = pr.kind
			if not groups.has(k):
				groups[k] = []
			groups[k].append(pr)
	# the list starts with the trees nearest to the course; the first 60 % also cast the baked shadows (bake_shade.py)
	var veg_scale: float = [0.6, 0.85, 1.0][clampi(quality, 0, 2)]
	var light: bool = Game.perf_low() and quality == 0
	if light:
		_build_props_merged(groups, veg_scale)
		groups = {}
	for k in groups:
		var mesh := Registry.mesh_of(PROPS_GLB, k)
		if mesh == null:
			continue
		var list: Array = groups[k]
		var is_tree := String(k).begins_with("tree") or String(k).begins_with("bush")
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		var use := list.size() if not is_tree else int(ceil(list.size() * veg_scale))
		mm.instance_count = use
		for i in use:
			var pr: Dictionary = list[i]
			var t := Transform3D(Basis(Vector3.UP, float(pr.yaw)).scaled(Vector3.ONE * float(pr.scale)), _v(pr.pos))
			mm.set_instance_transform(i, t)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_" + k
		mmi.multimesh = mm
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if (real_shadows(quality) and is_tree) else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.visibility_range_end = 420.0 if quality >= 1 else (170.0 if light else 260.0)
		add_child(mmi)
	if not real_shadows(quality) and _shade == null:
		_build_contact_shadows(veg_scale)
	_build_poles()
	if (String(data.theme) == "night" or String(data.theme) == "station") and not light:
		var n := 0
		for pr in data.props:
			if String(pr.kind).begins_with("lantern") and n < (14 if quality >= 1 else (3 if light else 6)):
				var l := OmniLight3D.new()
				l.light_color = Color(1.0, 0.75, 0.45); l.light_energy = 2.2; l.omni_range = 14.0
				l.position = _v(pr.pos) + Vector3(0, 2.8, 0)
				add_child(l)
				n += 1

static func blob_material(alpha: float = 0.5) -> StandardMaterial3D:
	## Soft round contact shadow (cheap stand-in for real shadows on phones).
	var g := Gradient.new()
	g.set_color(0, Color(0.10, 0.17, 0.36, alpha)); g.set_color(1, Color(0.10, 0.17, 0.36, 0.0))
	g.add_point(0.45, Color(0.10, 0.17, 0.36, alpha * 0.72))
	var t := GradientTexture2D.new()
	t.gradient = g; t.width = 64; t.height = 64; t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.0, 0.5)
	var m := StandardMaterial3D.new()
	m.albedo_texture = t
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.render_priority = -1
	return m

func _build_contact_shadows(veg_scale: float) -> void:
	## One draw call for every tree/bush/building: a soft blob on the slope, stretched away from the sun.
	var sd := Basis.from_euler(Vector3(deg_to_rad(float(data.sun[0])), deg_to_rad(float(data.sun[1])), 0)) * Vector3.FORWARD
	var flat := Vector3(sd.x, 0, sd.z).normalized()
	var xs: Array[Transform3D] = []
	var seen: Dictionary = {}; var totals: Dictionary = {}
	for pr in data.get("vegetation", []):
		totals[pr.kind] = int(totals.get(pr.kind, 0)) + 1
	for arr_name in ["vegetation", "props"]:
		for pr in data.get(arr_name, []):
			var k := String(pr.kind)
			var r := 0.0
			if k.begins_with("tree"): r = 9.0 if k == "tree_giant" else (2.2 if k in ["tree_dead", "tree_birch"] else 3.4)
			elif k.begins_with("bush") or k.begins_with("rock"): r = 1.9
			elif k.begins_with("building"): r = 7.0
			elif k.begins_with("sign"): r = 1.5
			if r == 0.0:
				continue
			if arr_name == "vegetation":   # same subset as the MultiMesh (trees and bushes are thinned out)
				seen[k] = int(seen.get(k, 0)) + 1
				if (k.begins_with("tree") or k.begins_with("bush")) and seen[k] > int(ceil(totals[k] * veg_scale)):
					continue
			var p := _v(pr.pos); var n := Vector3.UP
			if pr.has("n"): n = _v(pr.n).normalized()
			r *= float(pr.scale)
			var along := (flat - n * flat.dot(n)).normalized()
			var side := n.cross(along).normalized()
			xs.append(Transform3D(Basis(side * r * 1.7, n, along * r * 2.3), p + n * 0.32 + along * r * 0.45))
	if xs.is_empty():
		return
	var pm := PlaneMesh.new(); pm.size = Vector2(1, 1); pm.material = blob_material(0.42)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = pm; mm.instance_count = xs.size()
	for i in xs.size():
		mm.set_instance_transform(i, xs[i])
	var mi := MultiMeshInstance3D.new(); mi.name = "ContactShadows"; mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _build_poles() -> void:
	## Piste poles down both edges: they show where the course goes and rushing past them sells the speed.
	const STEP := 14.0
	var xs: Array[Transform3D] = []; var cs: Array[Color] = []
	var s := 40.0
	while s < lift_s - 10.0:
		for side in [-1.0, 1.0]:
			var p := point_at(s, side * (half_width(s) + 0.5), 0.0)
			xs.append(Transform3D(Basis.IDENTITY, p + Vector3.UP * 0.75))
			cs.append(Color("#ff5a1f") if side < 0 else Color("#1f7dff"))
		s += STEP
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := [[-1.0, 0.055], [0.72, 0.055], [0.80, 0.0]]
	for i in rings.size() - 1:
		for k in 6:
			var a0 := TAU * k / 6.0; var a1 := TAU * (k + 1) / 6.0
			var q: Array[Vector3] = []
			for e in [[a0, i], [a1, i], [a1, i + 1], [a0, i + 1]]:
				var rg: Array = rings[e[1]]
				q.append(Vector3(cos(e[0]) * float(rg[1]), float(rg[0]), sin(e[0]) * float(rg[1])))
			for v in [0, 2, 1, 0, 3, 2]:
				st.set_normal(Vector3(q[v].x, 0.2, q[v].z).normalized())
				st.add_vertex(q[v])
	var m := StandardMaterial3D.new(); m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true; m.roughness = 0.6
	st.set_material(m)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true
	mm.mesh = st.commit(); mm.instance_count = xs.size()
	for i in xs.size():
		mm.set_instance_transform(i, xs[i]); mm.set_instance_color(i, cs[i])
	var mi := MultiMeshInstance3D.new(); mi.name = "Poles"; mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visibility_range_end = 260.0
	add_child(mi)

# ---------------------------------------------------------------- lift
var cabins: Array[Node3D] = []
var _cable_pts: PackedVector3Array = PackedVector3Array()
var _cable_len: PackedFloat32Array = PackedFloat32Array()
var _tower_cable_y: PackedFloat32Array = PackedFloat32Array()
var _cabin_t: float = 0.0

func _build_lift() -> void:
	_build_cable_path()
	for p in [lift_bottom, lift_top]:
		var st := Registry.prop_mesh(PROPS_GLB, "lift_station")
		add_child(st)
		st.global_position = p + Vector3(0, -7.5, 0)
		var dir := (lift_top - lift_bottom); dir.y = 0
		st.rotation.y = atan2(dir.x, dir.z)
	var ti := 0
	for tw in data.lift.towers:
		if tw.has("half"):   # the cable runs along the piste here: a portal over it instead of a pole in the middle
			_portal(tw, _tower_cable_y[ti] if ti < _tower_cable_y.size() else float(tw.cable_y))
			ti += 1
			continue
		var t := Registry.prop_mesh(PROPS_GLB, "lift_tower")
		add_child(t)
		var base := _v(tw.pos)
		var cy: float = _tower_cable_y[ti] if ti < _tower_cable_y.size() else float(tw.cable_y)
		ti += 1
		var h := cy - base.y
		t.global_position = base
		t.scale = Vector3(1, maxf(0.3, h / 18.0), 1)
		var dir := (lift_top - lift_bottom); dir.y = 0
		t.rotation.y = atan2(dir.x, dir.z) + PI / 2
	# the cable runs over the tower heads (a single straight span cut through terrain and the course)
	for side in [-2.6, 2.6]:
		var off: Vector3 = (lift_top - lift_bottom).cross(Vector3.UP).normalized() * side
		_cable(off)
	for i in 10:
		var c := Registry.prop_mesh(PROPS_GLB, "lift_cabin_%d" % (i % 4))
		add_child(c)
		cabins.append(c)

func _portal(tw: Dictionary, cable_y: float) -> void:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var w := float(tw.half); var h := cable_y - float(tw.pos[1]); var bx := BoxMesh.new(); bx.size = Vector3.ONE
	var bars := [[Vector3(-w, h * 0.5 - 2.0, 0), Vector3(0.7, h + 4.0, 0.7), 0.0], [Vector3(w, h * 0.5 - 2.0, 0), Vector3(0.7, h + 4.0, 0.7), 0.0],
		[Vector3(0, h, 0), Vector3(w * 2.0 + 1.6, 0.6, 0.6), 0.0], [Vector3(0, h - 1.5, 0), Vector3(w * 2.0, 0.3, 0.3), 0.0],
		[Vector3(-w + 1.5, h - 1.8, 0), Vector3(0.28, 4.6, 0.28), -0.72], [Vector3(w - 1.5, h - 1.8, 0), Vector3(0.28, 4.6, 0.28), 0.72]]
	for b in bars:
		st.append_from(bx, 0, Transform3D(Basis(Vector3.BACK, float(b[2])) * Basis.from_scale(b[1]), b[0]))
	var m := StandardMaterial3D.new(); m.albedo_color = Color("#e8a33a"); m.roughness = 0.7
	st.set_material(m)
	var mi := MeshInstance3D.new(); mi.name = "LiftPortal"; mi.mesh = st.commit()
	mi.position = _v(tw.pos); mi.rotation.y = float(tw.yaw)
	add_child(mi)

func _cable(off: Vector3) -> void:
	## One tube mesh for the whole rope (one mesh per 12 m span used to cost over 100 GPU calls per frame).
	const R := 0.05; const K := 4
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in _cable_pts.size():
		var d := (_cable_pts[mini(i + 1, _cable_pts.size() - 1)] - _cable_pts[maxi(i - 1, 0)]).normalized()
		var x := d.cross(Vector3.UP).normalized(); var y := x.cross(d).normalized()
		for k in K:
			var n := x * cos(TAU * k / K) + y * sin(TAU * k / K)
			st.set_normal(n); st.add_vertex(_cable_pts[i] + off + n * R)
	for i in _cable_pts.size() - 1:
		for k in K:
			var p := i * K + k; var q := i * K + (k + 1) % K
			for v in [p, q, p + K, q, q + K, p + K]:
				st.add_index(v)
	var m := StandardMaterial3D.new(); m.albedo_color = Color(0.15, 0.16, 0.18); m.roughness = 0.5
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	st.set_material(m)
	var mi := MeshInstance3D.new(); mi.name = "Cable"; mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _build_props_merged(groups: Dictionary, veg_scale: float) -> void:
	## Phones: all scenery of a 70 m cell becomes one mesh per material, so a view costs a handful of GPU calls and
	## whatever is behind the camera or far away is skipped entirely.
	const CELL := 70.0
	var cells: Dictionary = {}   # Vector2i -> {material: SurfaceTool}
	var plain: Material = null   # colours live in the vertices: matte/gloss/metal can share one material here
	for k in groups:
		var mesh := Registry.mesh_of(PROPS_GLB, k)
		if mesh == null:
			continue
		var list: Array = groups[k]
		var is_tree := String(k).begins_with("tree") or String(k).begins_with("bush")
		for i in (list.size() if not is_tree else int(ceil(list.size() * veg_scale))):
			var pr: Dictionary = list[i]
			var p := _v(pr.pos)
			var t := Transform3D(Basis(Vector3.UP, float(pr.yaw)).scaled(Vector3.ONE * float(pr.scale)), p)
			var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
			if not cells.has(c):
				cells[c] = {}
			for si in mesh.get_surface_count():
				var m := mesh.surface_get_material(si)
				if m and (m.resource_name.ends_with("_matte") or m.resource_name.ends_with("_gloss") or m.resource_name.ends_with("_metal")):
					if plain == null and m.resource_name.ends_with("_matte"):
						plain = m
					if plain:
						m = plain
				if not cells[c].has(m):
					var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); st.set_material(m)
					cells[c][m] = st
				(cells[c][m] as SurfaceTool).append_from(mesh, si, t)
	for c in cells:
		var out := ArrayMesh.new()
		for m in cells[c]:
			(cells[c][m] as SurfaceTool).commit(out)
		var mi := MeshInstance3D.new(); mi.name = "Scenery_%d_%d" % [c.x, c.y]; mi.mesh = out
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visibility_range_end = 280.0
		add_child(mi)

const CABLE_CLEARANCE := 9.0   ## metres of air between the cable and any part of the course below it

func _course_height_near(p: Vector3, radius: float) -> float:
	var best := -INF
	for i in range(0, pos.size(), 2):
		var q := pos[i]
		if Vector2(q.x - p.x, q.z - p.z).length() < radius + width[i] * 0.5:
			best = maxf(best, q.y)
	return best

func _build_cable_path() -> void:
	## Cable polyline: bottom station -> tower heads -> top station, densified and lifted wherever the course
	## passes underneath (the straight lift line crosses winding courses, which put cabins at rider height).
	var raw := PackedVector3Array([lift_bottom])
	for tw in data.lift.towers:
		var p := _v(tw.pos)
		raw.append(Vector3(p.x, float(tw.cable_y), p.z))
	raw.append(lift_top)
	_cable_pts = PackedVector3Array()
	_tower_cable_y.clear()
	for k in raw.size() - 1:
		var a := raw[k]; var b := raw[k + 1]
		var steps := maxi(1, int(a.distance_to(b) / 12.0))
		for j in steps:
			var p := a.lerp(b, float(j) / steps)
			if k > 0 or j > 0:   # stations keep their height; everything in between keeps clearance
				var h := _course_height_near(p, 6.0)
				if h > -INF:
					p.y = maxf(p.y, h + CABLE_CLEARANCE)
			if j == 0 and k > 0:
				_tower_cable_y.append(p.y)
			_cable_pts.append(p)
	_cable_pts.append(lift_top)
	_cable_len = PackedFloat32Array([0.0])
	for k in range(1, _cable_pts.size()):
		_cable_len.append(_cable_len[k - 1] + _cable_pts[k - 1].distance_to(_cable_pts[k]))

func cable_point(t: float, up_side: bool) -> Vector3:
	## Point on the cable polyline (bottom -> tower heads -> top); t in 0..1 along its length.
	if _cable_pts.size() < 2:
		_build_cable_path()
	var off := (lift_top - lift_bottom).cross(Vector3.UP).normalized() * (2.6 if up_side else -2.6)
	var u := clampf(t if up_side else 1.0 - t, 0.0, 1.0) * _cable_len[_cable_len.size() - 1]
	var k := clampi(_cable_len.bsearch(u), 1, _cable_pts.size() - 1)
	var seg := maxf(0.001, _cable_len[k] - _cable_len[k - 1])
	return _cable_pts[k - 1].lerp(_cable_pts[k], clampf((u - _cable_len[k - 1]) / seg, 0.0, 1.0)) + off

func _build_gates() -> void:
	# (the start and finish arches belong to TrackLife)
	var ls := Registry.prop_mesh(PROPS_GLB, "sign_lift")
	add_child(ls)
	ls.global_position = point_at(lift_s - 30.0, half_width(lift_s - 30.0) + 3.0, 0.0)
	ls.rotation.y = atan2(-fwd[idx_at(lift_s)].x, -fwd[idx_at(lift_s)].z)

func _process(delta: float) -> void:
	_drift_clouds(delta)
	_coin_spin += delta * 3.0
	_cabin_t += delta / 14.0
	for i in cabins.size():
		var t := fmod(_cabin_t + float(i) / cabins.size(), 1.0)
		var up := t < 0.5
		var tt := t * 2.0 if up else (t - 0.5) * 2.0
		cabins[i].position = cable_point(tt, up)
	_update_coins(delta)
	for st in stations:
		if st.cooldown > 0.0:
			st.cooldown -= delta
		if st.node:
			var n: Node3D = st.node
			n.rotation.y += delta * 0.8
			n.scale = Vector3.ONE * (0.55 if st.cooldown > 0.0 else 1.0)

# ---------------------------------------------------------------- coins
func _build_coins(with_visuals: bool) -> void:
	for f in data.features:
		if String(f.type) != "coins":
			continue
		var n := int(f.n)
		for k in n:
			var s := float(f.s) + k * 3.0
			coins.append({"p": point_at(s, float(f.lat), 1.0), "s": s, "t": 0.0})
	if not with_visuals:
		return
	coin_mm = MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = Registry.mesh_of(ITEMS_GLB, "coin")
	mm.instance_count = coins.size()
	coin_mm.multimesh = mm
	coin_mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	coin_mm.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # spun in _process
	add_child(coin_mm)

func _update_coins(delta: float) -> void:
	for i in coins.size():
		if coins[i].t > 0.0:
			coins[i].t -= delta
	if coin_mm == null:
		return
	var mm := coin_mm.multimesh
	for i in coins.size():
		var c: Dictionary = coins[i]
		if focus_s >= 0.0 and _coins_ready and (c.s < focus_s - 25.0 or c.s > focus_s + 130.0):
			continue   # far from the only camera: leave it as it is
		var sc := 0.0 if c.t > 0.0 else 1.2
		mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, _coin_spin + i * 0.4).scaled(Vector3.ONE * maxf(sc, 0.001)), c.p + Vector3(0, sin(_coin_spin + i) * 0.12, 0)))
	_coins_ready = true

var focus_s := -1.0          ## descent position of the only camera (-1 = several views, animate everything)
var _coins_ready := false

func take_coins_near(p: Vector3, radius: float) -> int:
	var n := 0
	var r2 := radius * radius
	for i in coins.size():
		if coins[i].t <= 0.0 and coins[i].p.distance_squared_to(p) < r2:
			coins[i].t = COIN_RESPAWN
			n += 1
			coin_taken.emit(i)
	return n

# ---------------------------------------------------------------- item stations
func _build_stations(with_visuals: bool) -> void:
	for s in item_s:
		var hw := half_width(s)
		for slot in ["offense", "utility"]:
			var lat := -hw * 0.5 if slot == "offense" else hw * 0.5
			var p := point_at(s, lat, 0.0)
			var node: Node3D = null
			if with_visuals:
				node = Registry.prop_mesh(ITEMS_GLB, "station_" + slot)
				add_child(node)
				node.global_position = p
			stations.append({"p": p, "slot": slot, "node": node, "cooldown": 0.0, "s": s, "lat": lat})

func station_hit(p: Vector3) -> Dictionary:
	for st in stations:
		if st.cooldown <= 0.0 and Vector2(p.x - st.p.x, p.z - st.p.z).length() < 2.4 and absf(p.y - st.p.y) < 4.0:
			return st
	return {}
