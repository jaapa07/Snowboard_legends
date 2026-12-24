extends Node
## Uses every power in a real race and photographs it from the chase camera.
## xvfb-run godot --rendering-method gl_compatibility --fixed-fps 60 --resolution 1280x592 res://tests/view_powers.tscn -- --phone --touch --out <dir> [--race id] [--only a,b] [--frames 8,24] [--from s] [--slots]
func _ready() -> void:
	Save.path = "user://view_powers.json"; Save.data = Save.default_data(); Save.settings().quality = 0
	Save.settings().touch_controls = "on"
	var out := _arg("--out", "user://")
	var only := _arg("--only", "snowball,penguin,icemine,fog,wave,comet,whirl,gust,shield,magnet,hit,fogged,mine_ahead").split(",")
	Game.track_id = StringName(_arg("--race", "vale_pinheiros")); Game.laps = 3; Game.mode = Game.Mode.QUICK_RACE; Game.seed_value = int(_arg("--seed", "3"))
	Game.headless_autoplay = true
	Game.default_participants(_arg("--rider", "niko"), "starter")
	var race := (load("res://scenes/race/race.tscn") as PackedScene).instantiate(); add_child(race)
	var rm: RaceManager = race.get_node("RaceManager")
	RenderingServer.render_loop_enabled = false
	while rm.race_time < float(_arg("--from", "8")):
		await get_tree().process_frame
	var me := rm.riders[0]
	for id in only:
		# wait for a calm moment on the snow, with somebody ahead for the powers that chase
		var guard := 0
		while guard < 1200 and not (me.state == RiderController.State.GROUND and me.boost_t <= 0.0 and me.speed > 14.0 and me.s > 40.0 and me.s < rm.track.length - 140.0):
			guard += 1
			await get_tree().process_frame
		if id == "comet" and me.place == 1 or id == "fog":
			for k in range(1, rm.riders.size() if id == "fog" else 2):   # company ahead for the powers that need a target
				var at := me.s + 22.0 + 5.0 * k
				rm.riders[k].place_at(rm.track.point_at(at, me.lat + k - 2.0), rm.track.fwd[rm.track.idx_at(at)])
				rm.riders[k].s = at; rm.riders[k].progress = me.progress + at - me.s
		if "--slots" in OS.get_cmdline_user_args():   # fills the buttons too (the autopilot may use them)
			me.offense_item = [&"wave", &"comet", &"penguin", &"icemine", &"whirl", &"fog", &"snowball"][only.find(id) % 7]; me.utility_item = [&"shield", &"gust", &"magnet", &"spring", &"repair"][only.find(id) % 5]; me.items_changed.emit(me)
		if id == "hit": me.apply_hit("snowball")
		elif id == "fogged": me.fog_t = 2.0
		elif id == "mine_ahead":
			rm.items.use_item(me, &"icemine")
			var m: Dictionary = rm.items.mines.back()
			m.p = rm.track.point_at(me.s + 26.0, me.lat + 1.2, 0.1); m.node.global_position = m.p
		elif not rm.items.use_item(me, StringName(id)): print("SKIP ", id)
		var done := 0
		for f in _arg("--frames", "8,24").split(","):
			while done < int(f) - 2:
				done += 1
				await get_tree().process_frame
			RenderingServer.render_loop_enabled = true
			for k in 2: await get_tree().process_frame
			done += 2
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s_%02d.png" % [out, id, int(f)])
			RenderingServer.render_loop_enabled = false
		me.magnet_t = 0.0; me.shield_t = 0.0; me.boost_t = 0.0
		for k in 90: await get_tree().process_frame
	get_tree().quit()

func _arg(n: String, d: String) -> String:
	var a := OS.get_cmdline_user_args(); var i := a.find(n)
	return a[i + 1] if i >= 0 and i + 1 < a.size() else d
