extends Node
## Draw-call breakdown of a race in the phone profile: hides one group of nodes at a time and reports the difference.
## xvfb-run godot --rendering-method gl_compatibility res://tests/draws.tscn -- --phone --race <id> [--at m]
func _ready() -> void:
	Save.path = "user://draws.json"; Save.data = Save.default_data(); Save.settings().quality = 0
	Save.settings().touch_controls = "on"
	var a := OS.get_cmdline_user_args(); var i := a.find("--race")
	Game.track_id = StringName(a[i + 1]); Game.laps = 3; Game.mode = Game.Mode.QUICK_RACE; Game.seed_value = 3
	Game.default_participants("niko", "starter")
	var race := (load("res://scenes/race/race.tscn") as PackedScene).instantiate(); add_child(race)
	var rm: RaceManager = race.get_node("RaceManager")
	for k in 40: await get_tree().process_frame
	for c in rm.cameras: c.set_physics_process(false)
	var t := rm.track; var cam: Camera3D = rm.cameras[0]
	var si := a.find("--at")
	for s in [float(a[si + 1]) if si >= 0 else 60.0]:
		cam.global_position = t.point_at(s - 5.0, 0.0, 2.5); cam.look_at(t.point_at(s + 6.0, 0.0, 1.2))
		await _n()
		var base := await _n()
		print("AT %d total draws=%d tris=%d" % [s, base.x, base.y])
		var groups := {"hud": [race.get_node("UI")], "riders": rm.riders}
		for ch in t.get_children():
			if ch is Node3D and ch.visible:
				var g := "t:props" if ch.name.begins_with("MM_") else ("t:" + String(ch.get_class()) if ch.name.begins_with("@") else "t:" + ch.name)
				if not groups.has(g): groups[g] = []
				groups[g].append(ch)
		var out: Array = []
		for g in groups:
			if g == "hud":
				for h in rm.huds: h.visible = false
				for x in get_tree().root.find_children("*", "TouchControls", true, false): x.visible = false
			else:
				for n in groups[g]: n.visible = false
			var v := await _n()
			if base.x - v.x > 1 or base.y - v.y > 1500: out.append([base.x - v.x, base.y - v.y, g])
			if g == "hud":
				for h in rm.huds: h.visible = true
				for x in get_tree().root.find_children("*", "TouchControls", true, false): x.visible = true
			else:
				for n in groups[g]: n.visible = true
		out.sort_custom(func(p, q): return p[0] > q[0])
		for o in out.slice(0, 16): print("   ", o)
	get_tree().quit()

func _n() -> Vector2i:
	for k in 2: await RenderingServer.frame_post_draw
	return Vector2i(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
