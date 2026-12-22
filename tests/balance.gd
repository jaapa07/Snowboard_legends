extends "res://tests/run_all.gd"
## Rider balance: every rider on the same board, no items, 1 run, AI at expert level; groups of 3 reshuffled.
## Reports each rider's finishing time relative to the average of the course (percent; negative = faster) and wins.
## args: --tracks a,b [--rounds N] --report path
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Save.path = "user://bal_%d.json" % OS.get_process_id(); Save.data = Save.default_data()
	Game.set_meta("test_hold", true)
	var ids: Array = Registry.RIDER_IDS.duplicate()
	if not ids.has(&"kaito"): ids.append(&"kaito")
	var rng := RandomNumberGenerator.new(); rng.seed = 5
	var rows: Array = []
	for t in _arg("--tracks", "vale_pinheiros").split(","):
		for k in int(_arg("--rounds", "3")):
			var order := ids.duplicate()
			for i in range(order.size() - 1, 0, -1):
				var j := rng.randi_range(0, i); var x = order[i]; order[i] = order[j]; order[j] = x
			for g in 3:
				var ps: Array = []
				for q in 3:
					ps.append({"type": "ai", "rider": String(order[g * 3 + q]), "board": "starter"})
				var race := _new_race(StringName(t), 1, Game.Mode.QUICK_RACE, 100 + k * 13 + g, ps)
				var rm := _rm(race)
				rm.items.enabled = false
				for r in rm.riders: r.assist_mult = 1.0
				var done := [{}]
				rm.race_done.connect(func(s): done[0] = s)
				while done[0].is_empty():
					await get_tree().physics_frame
				for r in done[0].results:
					rows.append([t, String(r.rider), float(r.time)])
				await _end_race(race)
	var f := FileAccess.open(_arg("--report", "user://bal.json"), FileAccess.WRITE); f.store_string(JSON.stringify(rows)); f.close()
	get_tree().quit()
