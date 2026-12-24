extends Node3D
## Looks at any place of a course without racing: fast visual check of scenery.
## godot --rendering-method gl_compatibility ... res://tests/view_spots.tscn -- --phone --track vale_pinheiros
##   --spots "60:0:3:30,120:-4:2:20" (metres down the course : lateral : camera height : how far ahead it looks[:lateral of the target]) --out dir/prefix [--excite 1]

func _ready() -> void:
	var a := {}; var args := OS.get_cmdline_user_args()
	for i in args.size() - 1:
		if args[i].begins_with("--"): a[args[i].substr(2)] = args[i + 1]
	var tr := TrackRuntime.new(); add_child(tr)
	tr.setup(Registry.track(StringName(a.get("track", "vale_pinheiros"))), int(a.get("q", "0")), true)
	var life := TrackLife.new(); add_child(life)
	life.setup(tr)
	var cam := Camera3D.new(); cam.fov = 66.0; cam.far = 2600.0; add_child(cam); cam.current = true
	var n := 0
	for sp in String(a.get("spots", "60:0:3:30")).split(","):
		var v := sp.split(":")
		var s := float(v[0]); var lat := float(v[1]); var h := float(v[2]); var ds := float(v[3])
		cam.global_position = tr.point_at(s, lat, h)
		cam.look_at(tr.point_at(clampf(s + ds, 1.0, tr.length - 1.0), float(v[4]) if v.size() > 4 else 0.0, 1.2), Vector3.UP)
		if a.has("excite"):
			life.cheer(cam.global_position, float(a.excite), 200.0)
		for i in 7: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s_%02d.png" % [String(a.get("out", "spot")), n])
		n += 1
	get_tree().quit()
