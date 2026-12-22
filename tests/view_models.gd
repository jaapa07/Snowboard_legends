extends Node3D
## Dev viewer: lines up models under race-like light and saves one PNG.
## args: --glb a.glb,b.glb [--node name,name] [--clip idle] [--t 0.3] [--yaw deg] [--gap m] [--cam y,dist,lookY] --out x.png
func _arg(k: String, d: String) -> String:
	var a := OS.get_cmdline_user_args(); var i := a.find(k)
	return a[i + 1] if i >= 0 else d

func _portraits(dir: String) -> void:
	## Menu portraits rendered from the shipped models (transparent background).
	var vp := SubViewport.new(); vp.size = Vector2i(256, 256); vp.own_world_3d = true; vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_4X; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; add_child(vp)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_CLEAR_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.72, 0.80, 1.0); e.ambient_light_energy = 0.6
	we.environment = e; vp.add_child(we)
	var s := DirectionalLight3D.new(); s.rotation_degrees = Vector3(-35, 30, 0); s.light_energy = 0.55; s.light_color = Color(1, 0.95, 0.86); vp.add_child(s)
	var rim := DirectionalLight3D.new(); rim.rotation_degrees = Vector3(-15, 205, 0); rim.light_energy = 0.4; rim.light_color = Color(0.6, 0.8, 1.0); vp.add_child(rim)
	var cam := Camera3D.new(); cam.fov = 22; vp.add_child(cam)
	for id in ["niko", "mika", "taro", "luna", "boro", "yuki", "zed", "kaito", "pippa"]:
		var m := (load("res://assets/models/riders/%s.glb" % id) as PackedScene).instantiate() as Node3D
		vp.add_child(m); m.rotation.y = deg_to_rad(-30)
		var ap := m.find_child("AnimationPlayer", true, false) as AnimationPlayer
		ap.play("idle"); ap.seek(0.0, true); ap.pause()
		var sk := m.find_child("Skeleton3D", true, false) as Skeleton3D
		await get_tree().process_frame
		var hb := sk.find_bone("head")
		var hx := sk.global_transform * sk.get_bone_global_pose(hb)
		var c := hx.origin + Vector3.UP * (0.30 if id != "pippa" else 0.40)
		# look at the face: the head bone's front follows the idle pose
		var rest := sk.global_transform * sk.get_bone_global_rest(hb)
		var face := (hx.basis * rest.basis.inverse()) * (m.global_basis * Vector3(sin(deg_to_rad(35)), 0, cos(deg_to_rad(35))))
		face.y = 0; face = face.normalized().rotated(Vector3.UP, deg_to_rad(18))
		cam.look_at_from_position(c + face * (3.1 if id != "pippa" else 3.6) + Vector3.UP * 0.12, c)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		vp.get_texture().get_image().save_png(dir + "/" + id + ".png")
		m.free()
	get_tree().quit()

func _ready() -> void:
	if _arg("--portraits", "") != "":
		_portraits(_arg("--portraits", ""))
		return
	var gap := float(_arg("--gap", "1.3"))
	var clip := _arg("--clip", "idle")
	var items: Array[Node3D] = []
	for g in _arg("--glb", "").split(",", false):
		var path := "res://assets/models/" + g
		if _arg("--node", "") != "":
			if g.begins_with("/"):
				var gd2 := GLTFDocument.new(); var gs2 := GLTFState.new()
				gd2.append_from_file(g, gs2)
				var sc := gd2.generate_scene(gs2)
				_vc(sc)
				for n in _arg("--node", "").split(","):
					var f := sc.find_child(n, true, false) as Node3D
					if f:
						f.get_parent().remove_child(f); f.owner = null; items.append(f)
				continue
			for n in _arg("--node", "").split(","):
				var pm := Registry.prop_mesh(path, n)
				if pm: items.append(pm)
		else:
			if g.begins_with("/"):   # look-dev file outside the project
				var gd := GLTFDocument.new(); var gs := GLTFState.new()
				gd.append_from_file(g, gs)
				items.append(gd.generate_scene(gs) as Node3D)
				_vc(items[-1])
			else:
				items.append((load(path) as PackedScene).instantiate())
	for i in items.size():
		add_child(items[i])
		if items[i] is Node3D and _arg("--node", "") == "":
			pass
		items[i].position = Vector3((i - (items.size() - 1) * 0.5) * gap, 0, 0)
		items[i].rotation.y = deg_to_rad(float(_arg("--yaw", "-35")))
		var ap := items[i].find_child("AnimationPlayer", true, false) as AnimationPlayer
		if ap and ap.has_animation(clip):
			ap.play(clip); ap.seek(float(_arg("--t", "0.3")), true); ap.pause()
	var we := WorldEnvironment.new(); var e := Environment.new()
	e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.5, 0.66, 0.86)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.62, 0.74, 1.0); e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = e; add_child(we)
	var s := DirectionalLight3D.new(); s.rotation_degrees = Vector3(-42, 35, 0); s.light_energy = 0.85; s.light_color = Color(1, 0.95, 0.86); s.shadow_enabled = true; add_child(s)
	var c := _arg("--cam", "1.1,5.5,0.8").split(",")
	var cam := Camera3D.new(); cam.fov = 35; add_child(cam)
	cam.look_at_from_position(Vector3(0, float(c[0]), float(c[1])), Vector3(0, float(c[2]), 0))
	for i in 4: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_arg("--out", "/tmp/v.png"))
	get_tree().quit()

func _vc(root: Node) -> void:   # same flags as scripts/core/vc_import.gd (importer class is not available at runtime)
	for n in root.find_children("*", "MeshInstance3D", true, false):
		var mesh := (n as MeshInstance3D).mesh
		for i in mesh.get_surface_count():
			var m := mesh.surface_get_material(i) as BaseMaterial3D
			if m and m.resource_name.begins_with("vc"):
				m.vertex_color_use_as_albedo = true; m.vertex_color_is_srgb = true
				m.rim_enabled = m.resource_name.begins_with("vcr_") and not m.resource_name.contains("glow"); m.rim = 0.3; m.rim_tint = 0.5
