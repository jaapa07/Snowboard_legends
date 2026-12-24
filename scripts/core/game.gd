extends Node
## Session state and scene flow. Holds the race configuration chosen in menus.

enum Mode { GRAND_PRIX, QUICK_RACE, TIME_TRIAL, TRICK_ATTACK, SKILL_SLALOM, SKILL_LANDING, SKILL_COINS, MENU_BACKGROUND, SKILL_TARGETS, SKILL_SNOWMEN, SKILL_FLAKES }
const FLAKE_CREDITS := 10   ## credits per golden snowflake collected in a race

var mode: int = Mode.QUICK_RACE
var track_id: StringName = &"vale_pinheiros"
var laps: int = 5
var difficulty: int = 1            ## 0 rookie (450 ms), 1 normal (250 ms), 2 expert (120 ms)
var items_enabled: bool = true
var seed_value: int = 1234
var cup_index: int = 0
var cup_race: int = 0
var cup_points: Dictionary = {}    ## participant index -> points
var cup_credits_earned: int = 0
## participant: {type: "human"/"ai", device, rider, board, name}
var participants: Array[Dictionary] = []
var last_results: Array = []
var pending_unlocks: Array[String] = []
var headless_autoplay: bool = false  ## tests: humans replaced by AI
var results_processed: bool = false
var last_summary: Dictionary = {}

## Progression rules (spec §11 / §21). Thresholds are configurable here.
const PLACE_POINTS := [10, 7, 4, 2]
const PLACE_CREDITS := [100, 70, 40, 25]
const TRICK_BONUS_CAP := 50
const TRICK_POINTS_PER_CREDIT := 40
const QUICK_RACE_CREDIT_FACTOR := 0.5
## medal thresholds [bronze, silver, gold]; slalom uses max missed gates (lower is better)
const SKILL_THRESHOLDS := {
	"trick": [1500, 3000, 5000],
	"landing": [5, 9, 14],
	"coins": [40, 70, 100],
	"slalom_missed": [4, 2, 0],
	"targets": [4, 7, 10],
	"snowmen": [5, 9, 13],
	"flakes": [8, 12, 16],
}

func lang() -> String:
	return String(Save.settings().lang)

func t(key: String) -> String:
	return I18n.t(key, lang())

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Inputs.apply_remaps(Save.settings().remaps)
	Inputs.vibration_enabled = bool(Save.settings().vibration)
	apply_display()
	get_tree().root.focus_exited.connect(_on_focus_lost)
	_apply_mobile_profile()

func is_mobile() -> bool:
	## native mobile, or the web build opened on a phone/tablet browser (e.g. Safari on iPhone)
	return OS.has_feature("mobile") or OS.has_feature("web_ios") or OS.has_feature("web_android")

func perf_low() -> bool:
	## Phones, tablets and the web build share a lighter profile.
	return is_mobile() or OS.has_feature("web") or "--phone" in OS.get_cmdline_user_args()   # --phone: test the phone profile on a PC

func _apply_mobile_profile() -> void:
	if perf_low():
		Engine.max_physics_steps_per_frame = 3   # no "spiral of death" stutter when a frame runs long
	## First launch on a phone/tablet: low quality preset (Mobile renderer, 0.75 render scale, no heavy effects).
	if (is_mobile() or OS.has_feature("web")) and not bool(Save.settings().get("mobile_profile_applied", false)):
		Save.settings().quality = 0
		Save.settings().mobile_profile_applied = true
		Save.write()

func _notification(what: int) -> void:
	# iOS/Android: app sent to background (home button, call, notification centre) -> pause and save
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		var race := get_tree().get_first_node_in_group("race_manager") if get_tree() else null
		if race and race.has_method("request_pause") and human_count() <= 1:
			race.request_pause()
		if what == NOTIFICATION_APPLICATION_PAUSED:
			Save.write()

func apply_display() -> void:
	if DisplayServer.get_name() == "headless" or OS.has_feature("mobile"):
		return
	var fs := bool(Save.settings().fullscreen)
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN if fs else DisplayServer.WINDOW_MODE_WINDOWED)

var _cover: CanvasLayer
const COVER_TIPS_PT := ["Segure PULAR para carregar o salto e solte na ponta da rampa.", "Agarrar a prancha no ar vale pontos, e pontos viram créditos.",
	"Passe por uma caixa com 20 moedas para ganhar um poder.", "Agachar deixa você mais rápido nas retas.", "Os cristais no meio da pista dão um impulso de velocidade."]
const COVER_TIPS_EN := ["Hold JUMP to charge it and let go at the lip of the ramp.", "Grabbing the board in the air earns points, and points become credits.",
	"Ride through a box with 20 coins to get a power.", "Tuck to go faster on the straights.", "Crystals on the racing line give you a burst of speed."]

func show_cover() -> void:
	## Loading screen: shown before a scene change so the wait never looks like a frozen game.
	if DisplayServer.get_name() == "headless":
		return
	if _cover == null:
		_cover = CanvasLayer.new(); _cover.layer = 90; add_child(_cover)
		var bg := ColorRect.new(); bg.color = Color(0.06, 0.14, 0.4); bg.set_anchors_preset(Control.PRESET_FULL_RECT); _cover.add_child(bg)
		var l := Label.new(); l.name = "Text"; l.set_anchors_preset(Control.PRESET_FULL_RECT)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.add_theme_font_size_override("font_size", 44); _cover.add_child(l)
		var tip := Label.new(); tip.name = "Tip"; tip.set_anchors_preset(Control.PRESET_FULL_RECT); tip.anchor_top = 0.58; tip.anchor_left = 0.1; tip.anchor_right = 0.9
		tip.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		tip.add_theme_font_size_override("font_size", 26); tip.add_theme_color_override("font_color", Color(0.75, 0.87, 1.0)); _cover.add_child(tip)
	var tips: Array = COVER_TIPS_EN if lang() == "en" else COVER_TIPS_PT
	(_cover.get_node("Text") as Label).text = "Preparando a neve..." if lang() != "en" else "Grooming the snow..."
	(_cover.get_node("Tip") as Label).text = tips[randi() % tips.size()]
	_cover.visible = true
	await get_tree().process_frame
	await get_tree().process_frame

func hide_cover() -> void:
	if _cover:
		_cover.visible = false

func _hide_cover_soon() -> void:
	if _cover == null:
		return
	for i in 4:
		await get_tree().process_frame
	hide_cover()

var _fps: Label
var _fps_t := 0.0

func _process(delta: float) -> void:
	## FPS counter (Options): lives here so it shows over menus and races alike.
	var on := bool(Save.settings().get("show_fps", false))
	if _fps == null:
		if not on:
			return
		var cl := CanvasLayer.new(); cl.layer = 100; add_child(cl)
		_fps = Label.new(); _fps.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP); _fps.position.y = 4
		_fps.add_theme_font_size_override("font_size", 22); _fps.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		_fps.add_theme_constant_override("outline_size", 6); _fps.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cl.add_child(_fps)
	_fps.visible = on
	_fps_t -= delta
	if on and _fps_t <= 0.0:
		_fps_t = 0.5
		var f := Engine.get_frames_per_second()
		_fps.text = "%d FPS" % int(f)
		_fps.add_theme_color_override("font_color", Color(0.5, 1, 0.5) if f >= 50 else (Color(1, 0.9, 0.3) if f >= 30 else Color(1, 0.4, 0.35)))

func quality() -> int:
	return int(Save.settings().quality)

func _on_focus_lost() -> void:
	## Pause the simulation when the window loses focus in single-human races.
	var race := get_tree().get_first_node_in_group("race_manager")
	if race and race.has_method("request_pause") and human_count() <= 1:
		race.request_pause()

func human_count() -> int:
	var n := 0
	for p in participants:
		if p.type == "human":
			n += 1
	return n

func default_participants(player_rider: String, player_board: String, humans: Array = []) -> void:
	participants.clear()
	participants.append({"type": "human", "device": "touch" if TouchControls.enabled() else "kb", "rider": player_rider, "board": player_board})
	for h in humans:
		participants.append(h)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var pool: Array = []
	for r in Registry.RIDER_IDS:
		if r == &"kaito" and not Save.has_rider("kaito"):
			continue   # secret rider only races once unlocked
		var taken := false
		for p in participants:
			if p.rider == String(r):
				taken = true
		if not taken:
			pool.append(String(r))
	var boards := ["starter", "carver", "float", "rocket", "grip", "twin", "powder", "aurora"]
	while participants.size() < 4:
		var i := rng.randi_range(0, pool.size() - 1)
		participants.append({"type": "ai", "device": "", "rider": pool[i], "board": boards[rng.randi_range(0, boards.size() - 1)]})
		pool.remove_at(i)

func start_grand_prix(cup: int) -> void:
	mode = Mode.GRAND_PRIX
	cup_index = cup
	cup_race = 0
	cup_points.clear()
	cup_credits_earned = 0
	track_id = Registry.CUPS[cup].tracks[0]
	laps = Registry.track(track_id).default_laps
	goto_race()

func _test_intercept(scene: String) -> bool:
	## In-process test runner (tests/run_all) records scene requests instead of switching scenes.
	if has_meta("test_hold"):
		set_meta("requested_scene", scene)
		return true
	return false

func goto_race() -> void:
	results_processed = false
	last_summary = {}
	if _test_intercept("race"):
		return
	get_tree().paused = false
	await show_cover()
	get_tree().change_scene_to_file("res://scenes/race/race.tscn")   # RaceManager removes the cover when the course is ready

func goto_menu(screen: String = "main") -> void:
	if _test_intercept("menu:" + screen):
		return
	get_tree().paused = false
	set_meta("menu_screen", screen)
	await show_cover()
	get_tree().change_scene_to_file("res://scenes/menus/main_menu.tscn")
	_hide_cover_soon()

var _course: Dictionary = {}   ## {track, life} of the race just finished: the podium stands on the same course

func take_course() -> Dictionary:
	## Hands the kept course over; the caller owns the nodes from here on.
	var c := _course
	_course = {}
	return c

func _keep_course() -> void:
	take_course().values().filter(func(n): return is_instance_valid(n)).map(func(n): (n as Node).queue_free())
	var rm := get_tree().get_first_node_in_group("race_manager") as RaceManager
	if rm == null or rm.track == null or rm.life == null:
		return
	for n in [rm.life, rm.track]:
		n.get_parent().remove_child(n)
	_course = {"track": rm.track, "life": rm.life}

func goto_results() -> void:
	if _test_intercept("results"):
		return
	get_tree().paused = false
	await show_cover()
	_keep_course()
	get_tree().change_scene_to_file("res://scenes/menus/results.tscn")
	_hide_cover_soon()

func next_cup_race() -> void:
	cup_race += 1
	track_id = Registry.CUPS[cup_index].tracks[cup_race]
	laps = Registry.track(track_id).default_laps
	goto_race()

func is_cup_last_race() -> bool:
	return cup_race >= Registry.CUPS[cup_index].tracks.size() - 1

# ---------------------------------------------------------------- progression rules (pure, unit-tested)
static func place_points(place: int) -> int:
	return PLACE_POINTS[clampi(place - 1, 0, 3)] if place >= 1 and place <= 4 else 0

static func trick_bonus(trick_points: int) -> int:
	return clampi(trick_points / TRICK_POINTS_PER_CREDIT, 0, TRICK_BONUS_CAP)

static func race_credits(place: int, trick_points: int) -> int:
	var base: int = PLACE_CREDITS[clampi(place - 1, 0, 3)] if place >= 1 and place <= 4 else 0
	return base + trick_bonus(trick_points)

static func cup_medal_for_place(place: int) -> int:
	## 1st gold (3), 2nd silver (2), 3rd bronze (1), else none
	return 3 if place == 1 else (2 if place == 2 else (1 if place == 3 else 0))

static func skill_medal(kind: String, value: float) -> int:
	var th: Array = SKILL_THRESHOLDS[kind]
	var m := 0
	for i in 3:
		if kind == "slalom_missed":
			if value <= float(th[i]):
				m = i + 1
		elif value >= float(th[i]):
			m = i + 1
	return m

static func standings(points: Dictionary) -> Array:
	## [[participant_index, points], ...] best first; ties keep lower index first (stable, deterministic)
	var out: Array = []
	for k in points:
		out.append([int(k), int(points[k])])
	out.sort_custom(func(a, b): return a[1] > b[1] if a[1] != b[1] else a[0] < b[0])
	return out

func _best_human(rows: Array) -> Dictionary:
	for row in rows:
		if row.human:
			return row
	return rows[0] if rows.size() > 0 else {}

func process_results() -> Dictionary:
	## Applies points, credits, records, medals and unlocks exactly once per race; returns a summary for the UI.
	if results_processed:
		return last_summary
	results_processed = true
	var rows: Array = last_results
	var s := {"mode": mode, "track": String(track_id), "rows": rows, "credits": 0, "trick_bonus": 0, "unlocks": [],
		"medal": -1, "cup_done": false, "standings": [], "race_points": {}, "record": false, "skill_value": 0.0, "skill_kind": ""}
	var me := _best_human(rows)
	match mode:
		Mode.GRAND_PRIX:
			for row in rows:
				var pts := place_points(int(row.place))
				cup_points[int(row.index)] = int(cup_points.get(int(row.index), 0)) + pts
				s.race_points[int(row.index)] = pts
			if not me.is_empty():
				s.credits = race_credits(int(me.place), int(me.tricks))
				s.trick_bonus = trick_bonus(int(me.tricks))
			cup_credits_earned += int(s.credits)
			s.standings = standings(cup_points)
			if is_cup_last_race():
				s.cup_done = true
				var my_place := 4
				for i in s.standings.size():
					if not me.is_empty() and int(s.standings[i][0]) == int(me.index):
						my_place = i + 1
				s.medal = cup_medal_for_place(my_place)
				s.unlocks = Save.award_medal(String(Registry.CUPS[cup_index].id), s.medal)
		Mode.QUICK_RACE:
			if not me.is_empty():
				s.credits = int(race_credits(int(me.place), int(me.tricks)) * QUICK_RACE_CREDIT_FACTOR)
				s.trick_bonus = trick_bonus(int(me.tricks))
		Mode.TIME_TRIAL:
			if not me.is_empty() and float(me.time) > 0.0:
				s.record = is_equal_approx(Save.record(String(track_id), String(me.board)), float(me.time))
				s.skill_value = float(me.time)
		Mode.TRICK_ATTACK:
			s.skill_kind = "trick"; s.skill_value = float(me.tricks)
		Mode.SKILL_LANDING:
			s.skill_kind = "landing"; s.skill_value = float(me.landings)
		Mode.SKILL_COINS:
			s.skill_kind = "coins"; s.skill_value = float(me.coins)
		Mode.SKILL_SLALOM:
			s.skill_kind = "slalom_missed"; s.skill_value = float(me.missed)
		Mode.SKILL_TARGETS:
			s.skill_kind = "targets"; s.skill_value = float(me.get("targets", 0))
		Mode.SKILL_SNOWMEN:
			s.skill_kind = "snowmen"; s.skill_value = float(me.get("snowmen", 0))
		Mode.SKILL_FLAKES:
			s.skill_kind = "flakes"; s.skill_value = float(me.get("flakes", 0))
	if s.skill_kind != "":
		var finished_ok: bool = mode != Mode.SKILL_SLALOM or float(me.time) > 0.0
		s.medal = skill_medal(s.skill_kind, s.skill_value) if finished_ok else 0
		var key := "%s:%s" % [s.skill_kind, String(track_id)]
		var prof: Dictionary = Save.profile()
		if int(s.medal) > int(prof.skill_medals.get(key, 0)):
			prof.skill_medals[key] = int(s.medal)
		if s.skill_kind == "trick" and s.skill_value > float(prof.trick_best.get(String(track_id), 0)):
			prof.trick_best[String(track_id)] = int(s.skill_value)
			s.record = true
	# golden snowflakes found during a race: credits + per-course album
	if not me.is_empty() and mode in [Mode.GRAND_PRIX, Mode.QUICK_RACE, Mode.TIME_TRIAL]:
		var ids: Array = me.get("flake_ids", [])
		s["flakes"] = ids.size()
		s.credits = int(s.credits) + ids.size() * FLAKE_CREDITS
		var album: Dictionary = Save.profile().get("flake_album", {})
		for fid in ids:
			if not album.has(fid):
				album[fid] = true
				s.unlocks.append("flake:" + String(fid))
		Save.profile()["flake_album"] = album
	# missions: progress of the save's owner; paid on top of the race credits
	var stats := {}
	for row in rows:   # split screen: always the first human, whoever finished ahead
		if stats.is_empty():
			stats = row.get("stats", {})
	if not stats.is_empty():
		s["missions"] = Missions.apply(Save.profile(), stats)
		Save.add_credits(int(s.missions.credits))
	Save.add_credits(int(s.credits))
	Save.write()
	pending_unlocks.assign(s.unlocks)
	last_summary = s
	return s
