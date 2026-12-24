class_name TrackLife
extends Node3D
## Everything alive around the piste: spectators who react to the race, arches, boards, flags, animals and the sky
## events of each theme. Positions come from the course data ("life", tools/blender/build_tracks.py); movement happens
## in the vertex shaders, so each group costs one draw and no per-character processing.

const GLB := "res://assets/models/props/life.glb"
const JACKETS := ["#ff4b3e", "#ffb21f", "#19b5a5", "#2f7dff", "#8a4be8", "#ff6fae", "#5fbf3a", "#f4f6ff"]
const SKIN := ["#f6c9a4", "#d99a6c", "#a9693f", "#6f4327"]
const FLAGS := ["#ff6a1f", "#2b3a7a", "#ffcf2e"]
const SPARKS := [["#ffd45a", "#ff5a3c"], ["#7fe8ff", "#3f7dff"], ["#ff8ad0", "#b05aff"], ["#9dff8a", "#ffe45a"], ["#ffffff", "#ff6a1f"]]

var track: TrackRuntime
var race: RaceManager             ## null behind the menus
var low := false
var crowds: Array[Dictionary] = []
var herds: Array[Dictionary] = []
var balloons: Array[Node3D] = []
var _moving: Array[Dictionary] = []   ## landmark parts that turn or float
var cheers := 0                   ## how often the public celebrated (tests)
var _focus: Array[Vector3] = []
var _scan := 0.0
var _t := 0.0
var _cheer_wait := 0.0
var _murmur: AudioStreamPlayer
var _works: Array[Dictionary] = []
var _shots: Array[Dictionary] = []   ## fireworks still to come {t, p}
var _show_t := 3.0
var _bolt: MeshInstance3D
var _bolt_t := 7.0
var _star: MeshInstance3D
var _star_t := 4.0
var _rng := RandomNumberGenerator.new()

func setup(track_: TrackRuntime, race_: RaceManager = null) -> void:
	track = track_; race = race_; name = "TrackLife"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # moved in _process; interpolated MultiMeshes also lose their instance colours
	low = Game.perf_low() and Game.quality() == 0
	_rng.seed = hash(String(track.data.id))
	var L: Dictionary = track.data.get("life", {})
	_arches()
	for c in L.get("crowds", []):
		_crowd(c)
	_boards(L.get("boards", []))
	_flags(L.get("flags", []))
	_bunting(L.get("bunting", []))
	for c in L.get("critters", []):
		_herd(c)
	for b in L.get("balloons", []):
		var n := Registry.prop_mesh(GLB, "balloon_b" if int(b[3]) == 1 else "balloon_a")
		add_child(n)
		n.position = Vector3(b[0], b[1], b[2]); n.scale = Vector3.ONE * float(b[4])
		n.set_meta("home", n.position)
		_quiet(n)
		balloons.append(n)
	var theme := String(track.data.get("theme", "day"))
	if theme == "night":
		_aurora()
	if theme == "night" or race:
		for i in 4:
			_works.append(_firework())
	if theme == "storm" and race:
		_make_bolt()
	if theme == "sky":
		_make_star()
	for f in track.data.features:
		if f.has("top"):
			_plume(Vector3(f.top[0], f.top[1], f.top[2]))
		for m in f.get("moves", []):   # wheels, windmills and floating isles of the landmarks
			var n := track.find_child(String(m.node), true, false) as Node3D
			if n:
				n.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
				_moving.append({"n": n, "spin": float(m.get("spin", 0.0)), "bob": float(m.get("bob", 0.0)), "speed": float(m.get("speed", 0.0)), "y": n.position.y, "t": _moving.size() * 1.7})
	if race:
		for r in race.riders:
			r.trick_landed.connect(_on_trick)
		race.rider_finished.connect(_on_finish)
		race.lap_changed.connect(func(r: RiderController) -> void:
			if r.is_human: cheer(r.global_position, 1.0))
		if not crowds.is_empty():
			_murmur = _loop("crowd_loop")

func _quiet(n: Node) -> void:
	for m in ([n] if n is GeometryInstance3D else []) + n.find_children("*", "GeometryInstance3D", true, false):
		(m as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

# ---------------------------------------------------------------- building
static func _shader(name_: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/%s.gdshader" % name_)
	return m

func _life_mat(kind: int) -> ShaderMaterial:
	var m := _shader("life")
	m.set_shader_parameter("kind", kind)
	var a := PackedColorArray(); var b := PackedColorArray()
	for c in JACKETS: a.append(Color(c))
	for c in SKIN: b.append(Color(c))
	m.set_shader_parameter("palette", a); m.set_shader_parameter("skin", b)
	return m

func _cloth(printed: bool, cell: float = 0.0) -> ShaderMaterial:
	var m := _shader("cloth")
	m.set_shader_parameter("printed", printed); m.set_shader_parameter("cell", cell)
	if printed:
		m.set_shader_parameter("atlas", load("res://assets/textures/life/banners.png"))
	m.set_shader_parameter("wind", 1.7 if String(track.data.get("theme", "")) == "storm" else 1.0)
	return m

func _many(model: String, xs: Array, custom: Array, mats: Array, reach: float) -> MultiMeshInstance3D:
	var mesh := Registry.mesh_of(GLB, model)
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true
	mm.use_colors = true   # without it the web renderer reads the instance colour as black
	mm.mesh = mesh; mm.instance_count = xs.size()
	for i in xs.size():
		mm.set_instance_transform(i, xs[i]); mm.set_instance_custom_data(i, custom[i]); mm.set_instance_color(i, Color.WHITE)
	var mi := MultiMeshInstance3D.new(); mi.name = model.to_pascal_case(); mi.multimesh = mm
	if mats.size() == 1:
		mi.material_override = mats[0]
	mi.visibility_range_end = reach
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if low or model in ["crow", "deer"] else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	add_child(mi)
	return mi

static func _at(a: Array, sc: Variant = 1.0) -> Transform3D:
	var s: Vector3 = sc if sc is Vector3 else Vector3.ONE * float(sc)
	return Transform3D(Basis(Vector3.UP, float(a[3])) * Basis.from_scale(s), Vector3(a[0], a[1], a[2]))

func _arches() -> void:
	var en := String(Save.settings().get("lang", "pt")) == "en"
	for k in 2:
		var s: float = [30.0, track.finish_s][k]
		var n := Registry.prop_mesh(GLB, ["arch_start", "arch_finish"][k])
		add_child(n)
		var i := track.idx_at(s)
		n.position = track.point_at(s, 0.0, 0.0)
		n.basis = Basis(Vector3.UP, atan2(-track.fwd[i].x, -track.fwd[i].z)) * Basis.from_scale(Vector3((track.half_width(s) + float(track.data.berm_w) + 0.6) / 9.6, 1, 1))
		for m in ([n] if n is MeshInstance3D else []) + n.find_children("*", "MeshInstance3D", true, false):
			for si in (m as MeshInstance3D).mesh.get_surface_count():
				var nm := (m as MeshInstance3D).mesh.surface_get_material(si).resource_name
				(m as MeshInstance3D).set_surface_override_material(si, _cloth(nm.contains("atlas"), float(k * 2 + int(en))))
			if low:
				m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func _crowd(c: Dictionary) -> void:
	var fans: Array = c.fans
	var n := fans.size() if not low or c.kind != "fan" else ceili(fans.size() * 0.8)
	var xs := []; var cu := []
	for i in n:
		xs.append(_at(fans[i], fans[i][4]))
		cu.append(Color(_rng.randf(), _rng.randf(), _rng.randf(), _rng.randf()))
	var m := _life_mat(0)
	var node := _many(String(c.kind), xs, cu, [m], 150.0 if low else 220.0)
	crowds.append({"node": node, "mat": m, "p": Vector3(c.c[0], c.c[1], c.c[2]), "e": 0.12, "want": 0.12, "hold": 0.0, "clock": _rng.randf() * 9.0, "near": true, "kind": String(c.kind)})

func _by_stretch(list: Array) -> Dictionary:
	## Groups by 160 m of course, so whatever is behind the camera is not drawn.
	var out := {}
	for a in list:
		var k := int(track.project(Vector3(a[0], a[1], a[2])).s / 160.0)
		if not out.has(k): out[k] = []
		out[k].append(a)
	return out

func _boards(list: Array) -> void:
	var frame := _cloth(false); var print_ := _cloth(true)
	var g := _by_stretch(list)
	for k in g:
		var xs := []; var cu := []
		for a in g[k]:
			xs.append(_at(a)); cu.append(Color(float(a[4]), 0, 0, 1))
		var mi := _many("board", xs, cu, [], 240.0)
		var mesh := mi.multimesh.mesh.duplicate() as Mesh
		for si in mesh.get_surface_count():
			mesh.surface_set_material(si, print_ if mesh.surface_get_material(si).resource_name.contains("atlas") else frame)
		mi.multimesh.mesh = mesh

func _flags(list: Array) -> void:
	var m := _cloth(false); var g := _by_stretch(list)
	for k in g:
		var xs := []; var cu := []
		for a in g[k]:
			xs.append(_at(a)); cu.append(Color(FLAGS[int(a[4])]))
		_many("feather", xs, cu, [m], 240.0)

func _bunting(list: Array) -> void:
	var m := _cloth(false)
	for a in list:
		_many("bunting", [_at(a, Vector3(float(a[4]), 1, 1))], [Color.WHITE], [m], 260.0)

func _herd(c: Dictionary) -> void:
	var kind := String(c.kind); var xs := []; var cu := []; var ways := []
	for a in c.at:
		xs.append(_at(a, a[4])); cu.append(Color(_rng.randf(), _rng.randf(), _rng.randf(), _rng.randf()))
		var w := PackedVector3Array([Vector3(a[0], a[1], a[2])])
		if a.size() > 5:
			for q in range(0, a[5].size(), 3):
				w.append(Vector3(a[5][q], a[5][q + 1], a[5][q + 2]))
		ways.append(w)
	var m := _life_mat({"deer": 1, "crow": 2}.get(kind, 0))
	var node := _many(kind, xs, cu, [m], 200.0)
	var p := Vector3.ZERO
	for x in xs: p += x.origin / xs.size()
	if kind == "yeti":
		crowds.append({"node": node, "mat": m, "p": p, "e": 0.1, "want": 0.1, "hold": 0.0, "clock": 0.0, "near": true, "kind": kind})
		return
	node.extra_cull_margin = 90.0
	herds.append({"kind": kind, "node": node, "mat": m, "p": p, "home": xs, "ways": ways, "run": -1.0, "e": 0.0, "clock": 0.0})

# ---------------------------------------------------------------- the public
func cheer(p: Vector3, power: float = 1.0, radius: float = 70.0) -> void:
	var best := INF
	for c in crowds:
		var d: float = c.p.distance_to(p)
		if d < radius:
			c.hold = maxf(c.hold, 1.4 + 1.8 * power)
			if c.kind == "fan": best = minf(best, d)
	if best < radius and _cheer_wait <= 0.0:
		_cheer_wait = 3.5; cheers += 1
		Audio.play("cheer", lerpf(-5.0, -17.0, best / radius) + (power - 1.0) * 4.0, _rng.randf_range(0.94, 1.06))

func _on_trick(r: RiderController, _label: String, pts: int, _coins: int, quality: String) -> void:
	if r.is_human and quality != "sloppy":
		cheer(r.global_position, clampf(0.4 + pts / 2500.0, 0.4, 1.0))

func _on_finish(r: RiderController) -> void:
	cheer(r.global_position, 1.0 if r.is_human else 0.5, 90.0)
	if r.is_human:
		fireworks(5)

func fireworks(n: int) -> void:
	## A salute over the finish.
	for i in n:
		var side := -1.0 if i % 2 else 1.0
		_shots.append({"t": 0.15 + i * 0.42, "p": track.point_at(minf(track.finish_s + 26.0, track.length - 4.0), side * _rng.randf_range(12.0, 26.0), _rng.randf_range(20.0, 32.0))})

func _loop(sfx: String) -> AudioStreamPlayer:
	var st := Audio.stream(sfx)
	if not (st is AudioStreamWAV):
		return null
	var w := (st as AudioStreamWAV).duplicate() as AudioStreamWAV
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_end = w.data.size() / (2 * (2 if w.stereo else 1))
	var p := AudioStreamPlayer.new(); p.stream = w; p.bus = "SFX"; p.volume_db = -60.0
	add_child(p); p.play()
	return p

# ---------------------------------------------------------------- every frame
func _process(delta: float) -> void:
	_t += delta; _scan -= delta; _cheer_wait -= delta
	if _scan <= 0.0:
		_scan = 0.12
		_look_around()
	for c in crowds:
		if not c.near:
			continue
		c.hold = maxf(0.0, c.hold - delta)
		c.e = lerpf(c.e, 1.0 if c.hold > 0.0 else c.want, 1.0 - exp(-delta * 4.5))
		c.clock += delta * lerpf(2.6, 8.4, c.e)
		c.mat.set_shader_parameter("excite", c.e); c.mat.set_shader_parameter("clock", c.clock)
	for h in herds:
		_move_herd(h, delta)
	for i in balloons.size():
		var b := balloons[i]; var home: Vector3 = b.get_meta("home")
		b.position = home + Vector3(sin(_t * 0.05 + i * 2.0) * 14.0, sin(_t * 0.21 + i) * 2.5, cos(_t * 0.04 + i * 2.0) * 10.0)
	for m in _moving:
		if m.spin != 0.0:
			(m.n as Node3D).rotate_object_local(Vector3.BACK, m.spin * delta)
		else:
			(m.n as Node3D).position.y = m.y + sin(_t * m.speed + m.t) * m.bob
	_sky_events(delta)

func _look_around() -> void:
	_focus.clear()
	if race:
		for r in race.riders:
			if r.is_human or race.riders.size() == 1:
				_focus.append(r.global_position)
		if _focus.is_empty() and not race.riders.is_empty():
			_focus.append(race.riders[0].global_position)
	else:
		var cam := get_viewport().get_camera_3d()
		if cam: _focus.append(cam.global_position)
	var loud := INF
	for c in crowds:
		var d := INF
		for f in _focus: d = minf(d, f.distance_to(c.p))
		c.near = d < 230.0
		c.want = lerpf(0.62, 0.12, smoothstep(18.0, 60.0, d))
		if c.kind == "fan": loud = minf(loud, d)
	if _murmur:
		_murmur.volume_db = lerpf(-11.0, -46.0, clampf(loud / 95.0, 0.0, 1.0)) if loud < 95.0 else -80.0
	for h in herds:
		var d := INF
		for f in _focus: d = minf(d, f.distance_to(h.p))
		if h.run < 0.0 and d < (46.0 if h.kind == "deer" else 34.0):
			h.run = 0.0
		elif h.run > 6.0 and d > 190.0:   # back in place for the next descent
			h.run = -1.0; h.e = 0.0; h.node.visible = true
			h.mat.set_shader_parameter("excite", 0.0)
			for i in h.home.size(): h.node.multimesh.set_instance_transform(i, h.home[i])

func _move_herd(h: Dictionary, delta: float) -> void:
	if h.run < 0.0 or not h.node.visible:
		if h.run >= 0.0: h.run += delta
		return
	h.run += delta
	h.e = minf(1.0, h.e + delta * 3.0); h.clock += delta * (11.0 if h.kind == "deer" else 9.0)
	h.mat.set_shader_parameter("excite", h.e); h.mat.set_shader_parameter("clock", h.clock)
	var mm: MultiMesh = h.node.multimesh
	for i in h.home.size():
		var home: Transform3D = h.home[i]
		var t := maxf(0.0, float(h.run) - i * 0.12)
		if h.kind == "deer":
			var w: PackedVector3Array = h.ways[i]
			var u := minf(t * t * 0.9 if t < 0.8 else 0.576 + (t - 0.8) * 1.45, w.size() - 1.001)
			var k := int(u); var p := w[k].lerp(w[k + 1], u - k)
			var d := w[k + 1] - w[k]; var want := atan2(d.x, d.z)
			var yaw := lerp_angle(home.basis.get_euler().y, want, clampf(t * 2.2, 0.0, 1.0))
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, yaw).scaled(home.basis.get_scale()), p))
		else:
			var a: float = float(i) * 0.9 + 0.4
			var dir: Vector3 = Vector3(cos(a), 0.0, sin(a)) * 0.55 + track.fwd[track.idx_at(track.project(h.p).s)]
			var p := home.origin + dir * (t * 5.0 + t * t * 0.9) + Vector3.UP * (t * 2.6 + t * t * 0.45 + sin(t * 3.0 + a) * 0.3)
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, atan2(dir.x, dir.z)).scaled(home.basis.get_scale()), p))
	if h.run > 6.0:
		h.node.visible = false

# ---------------------------------------------------------------- sky
func _firework() -> Dictionary:
	const N := 84
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var u2 := PackedVector2Array(); var ix := PackedInt32Array()
	for i in N:
		var y := 1.0 - (i + 0.5) * 2.0 / N; var r := sqrt(1.0 - y * y); var a := i * 2.399963
		var d := Vector3(cos(a) * r, y, sin(a) * r) * _rng.randf_range(0.82, 1.0); var luck := _rng.randf()
		for q in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			v.append(d); uv.append(q); u2.append(Vector2(luck, 0))
		var b := i * 4
		ix.append_array(PackedInt32Array([b, b + 1, b + 2, b, b + 2, b + 3]))
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_TEX_UV2] = u2; arr[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new(); mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	mesh.custom_aabb = AABB(Vector3.ONE * -26.0, Vector3.ONE * 52.0)
	var mi := MeshInstance3D.new(); mi.name = "Firework"; mi.mesh = mesh; mi.material_override = _shader("firework")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mi.visible = false
	add_child(mi)
	return {"node": mi, "age": 9.0}

func _shoot(p: Vector3, size: float, db: float) -> void:
	for w in _works:
		if w.age > 1.9:
			var c: Array = SPARKS[_rng.randi() % SPARKS.size()]; var m: ShaderMaterial = w.node.material_override
			m.set_shader_parameter("col_a", Color(c[0])); m.set_shader_parameter("col_b", Color(c[1])); m.set_shader_parameter("radius", size)
			w.age = 0.0; w.node.global_position = p; w.node.visible = true
			if db > -50.0: Audio.play("firework", db, _rng.randf_range(0.85, 1.15))
			return

func _sky_events(delta: float) -> void:
	for w in _works:
		if w.age <= 1.9:
			w.age += delta; w.node.material_override.set_shader_parameter("age", w.age)
			if w.age > 1.9: w.node.visible = false
	for i in range(_shots.size() - 1, -1, -1):
		_shots[i].t -= delta
		if _shots[i].t <= 0.0:
			_shoot(_shots[i].p, _rng.randf_range(11.0, 16.0), -7.0)
			_shots.remove_at(i)
	if _focus.is_empty():
		return
	var theme := String(track.data.get("theme", "day"))
	if theme == "night" and not _works.is_empty():
		_show_t -= delta
		if _show_t <= 0.0:
			_show_t = _rng.randf_range(1.3, 3.4)
			var s := minf(float(track.project(_focus[0]).s) + _rng.randf_range(110.0, 190.0), track.length - 2.0)
			_shoot(track.point_at(s, _rng.randf_range(-75.0, 75.0), _rng.randf_range(38.0, 62.0)), _rng.randf_range(15.0, 25.0), -21.0)
	if _bolt:
		_bolt_t -= delta
		if _bolt_t <= 0.0:
			_bolt_t = _rng.randf_range(8.0, 15.0)
			_strike()
	if _star:
		_star_t -= delta
		if _star_t <= 0.0:
			_star_t = _rng.randf_range(3.0, 6.5)
			var a := _rng.randf() * TAU; var p := _focus[0] + Vector3(cos(a) * 700.0, _rng.randf_range(210.0, 330.0), sin(a) * 700.0)
			var d := Vector3(-sin(a), -0.35, cos(a)) * (1.0 if _rng.randf() < 0.5 else -1.0); d.y = -0.35
			_star.global_position = p; _star.visible = true
			_star.look_at(p + d, Vector3.UP)
			var tw := create_tween(); tw.tween_property(_star, "global_position", p + d * 330.0, 0.9)
			tw.tween_callback(func() -> void: _star.visible = false)

func _aurora() -> void:
	const N := 72
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var ix := PackedInt32Array()
	var mid := track.point_at(track.length * 0.5)
	for b in 2:   # two ribbons, over both ends of the valley
		for i in N + 1:
			var u := float(i) / N; var a: float = float(b) * PI + 0.35 + u * 2.5
			var r := 1250.0 + sin(u * 9.0 + b) * 90.0
			for y in 2:
				v.append(mid + Vector3(cos(a) * r, 170.0 + y * 330.0, sin(a) * r)); uv.append(Vector2(u, 1.0 - y))
			if i < N:
				var q := b * (N + 1) * 2 + i * 2
				ix.append_array(PackedInt32Array([q, q + 1, q + 2, q + 1, q + 3, q + 2]))
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_INDEX] = ix
	var mesh := ArrayMesh.new(); mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	var mi := MeshInstance3D.new(); mi.name = "Aurora"; mi.mesh = mesh; mi.material_override = _shader("aurora")
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _plume(p: Vector3) -> void:
	const N := 12
	var q := QuadMesh.new(); q.size = Vector2.ONE
	var m := _shader("smoke"); m.set_shader_parameter("tex", load("res://assets/sprites/fx/puff.png"))
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true
	mm.mesh = q; mm.instance_count = N
	for i in N:
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, p))
		mm.set_instance_color(i, Color.WHITE); mm.set_instance_custom_data(i, Color(float(i) / N, _rng.randf(), 0, 0))
	var mi := MultiMeshInstance3D.new(); mi.name = "Plume"; mi.multimesh = mm; mi.material_override = m
	mi.custom_aabb = AABB(p - Vector3(60, 10, 60), Vector3(190, 190, 120)); mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)

func _glow_mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = c; m.vertex_color_use_as_albedo = true; m.disable_fog = true; m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	return m

func _make_bolt() -> void:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var arm := func(p: Vector3, d: Vector3, n: int, w: float) -> Array:
		var pts := [p]
		for i in n:
			p += d + Vector3(_rng.randf_range(-9.0, 9.0), 0, 0); pts.append(p)
		for i in n:
			var w0 := w * (1.0 - float(i) / n * 0.7); var w1 := w * (1.0 - float(i + 1) / n * 0.7)
			var q := [pts[i] - Vector3(w0, 0, 0), pts[i] + Vector3(w0, 0, 0), pts[i + 1] + Vector3(w1, 0, 0), pts[i + 1] - Vector3(w1, 0, 0)]
			for k in [0, 1, 2, 0, 2, 3]:
				st.set_color(Color.WHITE); st.add_vertex(q[k])
		return pts
	var main: Array = arm.call(Vector3(0, 190, 0), Vector3(0, -19, 0), 10, 1.9)
	arm.call(main[4], Vector3(9, -14, 0), 5, 1.0)
	arm.call(main[6], Vector3(-10, -12, 0), 4, 0.8)
	_bolt = MeshInstance3D.new(); _bolt.name = "Bolt"; _bolt.mesh = st.commit(); _bolt.material_override = _glow_mat(Color(0.86, 0.93, 1.0))
	_bolt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _bolt.visible = false
	add_child(_bolt)

func _strike() -> void:
	## Lightning far ahead, a soft flash on the snow (one pulse, never a strobe) and thunder a moment later.
	var i := track.idx_at(track.project(_focus[0]).s); var f := track.fwd[i]
	var p := _focus[0] + Vector3(f.x, 0, f.z).normalized() * 420.0 + track.right[i] * _rng.randf_range(-190.0, 190.0)
	p.y = _focus[0].y - 60.0
	_bolt.global_position = p; _bolt.look_at(Vector3(_focus[0].x, p.y, _focus[0].z), Vector3.UP); _bolt.scale.x = -1.0 if _rng.randf() < 0.5 else 1.0
	_bolt.visible = true
	var tw := create_tween(); tw.tween_interval(0.16); tw.tween_callback(func() -> void: _bolt.visible = false)
	tw.tween_interval(_rng.randf_range(0.5, 1.4)); tw.tween_callback(func() -> void: Audio.play("thunder", -9.0, _rng.randf_range(0.85, 1.1)))
	if track.sun and bool(Save.settings().get("motion", true)):
		var base := track.sun.light_energy
		if not has_meta("sun"): set_meta("sun", base)
		base = float(get_meta("sun"))
		var fl := create_tween(); fl.tween_property(track.sun, "light_energy", base * 1.7, 0.05); fl.tween_property(track.sun, "light_energy", base, 0.45)

func _make_star() -> void:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for q in [Vector3(1, 0, 0), Vector3(0, 1, 0)]:
		var a: Vector3 = q * 1.6
		for t in [[Vector3(0, 0, -4), Color.WHITE], [a, Color(1, 0.95, 1.0)], [Vector3(0, 0, 95), Color(0, 0, 0)], [Vector3(0, 0, -4), Color.WHITE], [Vector3(0, 0, 95), Color(0, 0, 0)], [-a, Color(1, 0.95, 1.0)]]:
			st.set_color(t[1]); st.add_vertex(t[0])
	_star = MeshInstance3D.new(); _star.name = "ShootingStar"; _star.mesh = st.commit(); _star.material_override = _glow_mat(Color(1.0, 0.95, 1.0))
	_star.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _star.visible = false
	add_child(_star)
