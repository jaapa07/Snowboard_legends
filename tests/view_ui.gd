extends Node
## Dev viewer for interface pieces that only show for a moment. args: --ui cover|pause|toast [--track id] [--lang en] [--touch] --out x.png
func _arg(k: String, d: String) -> String:
	var a := OS.get_cmdline_user_args(); var i := a.find(k)
	return a[i + 1] if i >= 0 else d

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Save.settings().lang = _arg("--lang", "pt")
	Game.track_id = StringName(_arg("--track", "vale_pinheiros"))
	Game.mode = Game.Mode.GRAND_PRIX
	match _arg("--ui", "cover"):
		"cover":
			await Game.show_cover(Game.track_id)
			await Game.cover_step(0.6)
		"pause":
			add_child(PauseMenu.new())
			get_tree().paused = true
		"toast":   # mission card over the HUD of a real race
			Game.mode = Game.Mode.QUICK_RACE
			Game.laps = 2
			Game.headless_autoplay = true
			Game.default_participants("niko", "starter")
			Game.set_meta("show_results", true)
			var race := (load("res://scenes/race/race.tscn") as PackedScene).instantiate()
			RenderingServer.render_loop_enabled = false
			add_child(race)
			var rm := race.get_node("RaceManager") as RaceManager
			while rm.race_time < 12.0:
				await get_tree().process_frame
			RenderingServer.render_loop_enabled = true
			(rm.huds[0] as RaceHUD)._toasts.append(int(_arg("--mission", "1")))
			(rm.huds[0] as RaceHUD)._next_toast()
			for i in 26:
				await get_tree().process_frame
	for i in 12:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(_arg("--out", "user://ui.png"))
	get_tree().quit()
