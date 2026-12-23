class_name CarveTrail
extends MeshInstance3D
## Double carving trail (two board edges) laid on the snow, fading with age. Pooled ring buffer of points.

const MAX_POINTS := 60
const SPACING := 0.9
const LIFETIME := 3.5
const HALF_GAP := 0.10
const WIDTH := 0.085

var rider: RiderController
var _pts: Array[Dictionary] = []   ## {p: Vector3, r: Vector3, n: Vector3, t: float, on: bool}
var _im: ArrayMesh
var _wait := 0.0

func _ready() -> void:
	_im = ArrayMesh.new()
	mesh = _im
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := StandardMaterial3D.new()
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true   # lit like the snow: no glowing white lines at night
	m.roughness = 0.9
	m.albedo_texture = _groove()
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	material_override = m

static var _tex: GradientTexture2D

static func _groove() -> Texture2D:
	## Cross-section of a cut edge: soft bright rims with a cool shaded groove between them.
	if _tex == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0.0)); g.set_color(1, Color(1, 1, 1, 0.0))
		g.add_point(0.20, Color(1.0, 1.0, 1.0, 0.9)); g.add_point(0.38, Color(0.80, 0.87, 0.98, 0.9))
		g.add_point(0.60, Color(0.76, 0.84, 0.97, 0.9)); g.add_point(0.82, Color(1.0, 1.0, 1.0, 0.9))
		_tex = GradientTexture2D.new(); _tex.gradient = g; _tex.width = 32; _tex.height = 4
	return _tex

func _process(delta: float) -> void:
	if rider == null:
		return
	for p in _pts:
		p.t += delta
	while _pts.size() > 0 and _pts[0].t > LIFETIME:
		_pts.pop_front()
	var on := rider.state == RiderController.State.GROUND and rider.speed > 3.0
	var here := rider.global_position + rider.ground_n * 0.04
	if _pts.is_empty() or _pts[-1].p.distance_to(here) > SPACING:
		var f := rider.forward_dir()
		var r := f.cross(rider.ground_n).normalized()
		_pts.append({"p": here, "r": r, "n": rider.ground_n, "t": 0.0, "on": on})
		if _pts.size() > MAX_POINTS:
			_pts.pop_front()
	# geometry is refreshed 30x/s for the player and 12x/s for rivals (every frame cost several ms on phones)
	_wait -= delta
	if _wait <= 0.0:
		_wait = 1.0 / 30.0 if rider.is_human else 1.0 / 12.0
		_rebuild()

func warm(on: bool) -> void:
	## Loading screen: draws a stub trail once so its material is ready before the first real carve.
	set_process(not on)
	_pts.clear()
	if on:
		for i in 2:
			_pts.append({"p": rider.global_position + Vector3(0, 0.05, i), "r": Vector3.RIGHT, "n": Vector3.UP, "t": 0.0, "on": true})
	_rebuild()

func _rebuild() -> void:
	_im.clear_surfaces()
	var n := _pts.size()
	if n < 2:
		return
	var v := PackedVector3Array(); var nr := PackedVector3Array(); var uv := PackedVector2Array(); var col := PackedColorArray()
	v.resize(n * 4); nr.resize(n * 4); uv.resize(n * 4); col.resize(n * 4)
	var idx := PackedInt32Array(); idx.resize((n - 1) * 12)
	var w := 0
	for i in n:
		var p: Dictionary = _pts[i]
		var c := Color(0.95, 0.97, 1.0, (1.0 - float(p.t) / LIFETIME) * 0.5 if p.on else 0.0)
		var o := i * 4
		for k in 4:
			var side := -HALF_GAP if k < 2 else HALF_GAP
			var e := -WIDTH if k % 2 == 0 else WIDTH
			v[o + k] = p.p + p.r * (side + e)
			nr[o + k] = p.n; col[o + k] = c; uv[o + k] = Vector2(k % 2, 0)
		if i < n - 1:
			for q in [o, o + 2]:
				idx[w] = q; idx[w + 1] = q + 1; idx[w + 2] = q + 4; idx[w + 3] = q + 1; idx[w + 4] = q + 5; idx[w + 5] = q + 4
				w += 6
	var arr := []; arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v; arr[Mesh.ARRAY_NORMAL] = nr; arr[Mesh.ARRAY_TEX_UV] = uv; arr[Mesh.ARRAY_COLOR] = col; arr[Mesh.ARRAY_INDEX] = idx
	_im.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
