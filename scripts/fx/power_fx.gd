class_name PowerFx
extends RefCounted
## Looks of the powers that are air and snow rather than objects: fog bank, snow wave, whirlwind and shield.
## Each is one mesh with one unshaded material (no light, no depth texture), so phones draw the same picture.

const WAVE_TIME := 0.7
const FOG_TIME := 5.0

static func _mat(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/%s.gdshader" % shader)
	return m

static func _instance(arrays: Array, mat: Material, box: AABB) -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.custom_aabb = box   # the shaders move the vertices far from where the mesh has them
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = mat
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

static func _arrays(v: PackedVector3Array, uv: PackedVector2Array, uv2: PackedVector2Array, idx: PackedInt32Array) -> Array:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_TEX_UV] = uv; a[Mesh.ARRAY_TEX_UV2] = uv2; a[Mesh.ARRAY_INDEX] = idx
	return a

static func fog() -> MeshInstance3D:
	## About 8 m around (the radius that blinds) and 4 m high.
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var uv2 := PackedVector2Array(); var idx := PackedInt32Array()
	var rng := RandomNumberGenerator.new(); rng.seed = 11
	for k in 16:
		var a := k * 2.39996
		var r := 5.6 * sqrt((k + 0.5) / 16.0)
		var c := Vector3(cos(a) * r, 0.9 + 2.0 * (1.0 - r / 5.6) + rng.randf() * 0.7, sin(a) * r)
		var b := v.size(); var s := Vector2(rng.randf_range(3.8, 5.4), rng.randf())
		for q in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
			v.append(c); uv.append(q); uv2.append(s)
		idx.append_array([b, b + 1, b + 2, b, b + 2, b + 3])
	var m := _mat("fog_bank")
	m.set_shader_parameter("tex", load("res://assets/sprites/fx/puff.png"))
	return _instance(_arrays(v, uv, uv2, idx), m, AABB(Vector3(-9, -2, -9), Vector3(18, 9, 18)))

static func wave() -> MeshInstance3D:
	## Profile from the inside out: long back, crest, overhanging front.
	var prof := [Vector2(-2.4, 0.0), Vector2(-1.3, 0.34), Vector2(-0.5, 0.74), Vector2(0.0, 1.0), Vector2(0.42, 0.80), Vector2(0.50, 0.40), Vector2(0.40, 0.0)]
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var uv2 := PackedVector2Array(); var idx := PackedInt32Array()
	var seg := 64; var rows := prof.size()
	for i in seg + 1:
		var a := TAU * i / seg
		for j in rows:
			v.append(Vector3(cos(a), prof[j].y, sin(a))); uv.append(Vector2(float(i) / seg, float(j) / (rows - 1))); uv2.append(Vector2(prof[j].x, 0))
	for i in seg:
		for j in rows - 1:
			var b := i * rows + j
			idx.append_array([b, b + 1, b + rows, b + 1, b + rows + 1, b + rows])
	return _instance(_arrays(v, uv, uv2, idx), _mat("snow_wave"), AABB(Vector3(-13, -2, -13), Vector3(26, 5, 26)))

static func whirl() -> MeshInstance3D:
	## Two funnels in one mesh, the inner one narrower.
	var v := PackedVector3Array(); var uv := PackedVector2Array(); var uv2 := PackedVector2Array(); var idx := PackedInt32Array()
	var seg := 22; var rows := 8
	for shell in 2:
		var first := v.size()
		for i in seg + 1:
			var a := TAU * i / seg
			for j in rows:
				var y := float(j) / (rows - 1)
				var r := (0.22 + 1.25 * pow(y, 1.5)) * (1.0 if shell == 0 else 0.62)
				v.append(Vector3(cos(a) * r, y * 3.1, sin(a) * r)); uv.append(Vector2(float(i) / seg, y)); uv2.append(Vector2(shell, 0))
		for i in seg:
			for j in rows - 1:
				var b := first + i * rows + j
				idx.append_array([b, b + 1, b + rows, b + 1, b + rows + 1, b + rows])
	return _instance(_arrays(v, uv, uv2, idx), _mat("whirl"), AABB(Vector3(-2, -0.5, -2), Vector3(4, 4.5, 4)))

static func shield() -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 1.3; s.height = 2.6; s.radial_segments = 28; s.rings = 14
	n.mesh = s
	n.material_override = _mat("shield")
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n

static func param(n: Node3D, name_: String, value: Variant) -> void:
	var g := n as GeometryInstance3D
	if g and g.material_override is ShaderMaterial:
		(g.material_override as ShaderMaterial).set_shader_parameter(name_, value)
