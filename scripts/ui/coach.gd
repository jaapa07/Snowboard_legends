class_name Coach
extends Control
## In-race tutorial for new players: one short instruction at a time, shown only when the situation it is about is
## actually happening (a ramp is coming, the rider is in the air, a power is ready...), ticked off once the player
## does it and then never shown again (settings.coach_done). Works for touch, keyboard and gamepad.

const STEPS := ["start", "steer", "jump", "spin", "station", "power", "draft", "special", "grab", "lift"]
const MAX_SHOWS := 4          ## per race and step, so a hint never nags

static var force := false     ## evidence captures / tests

var race: RaceManager
var rider: RiderController
var _cur := ""
var _t := 0.0                 ## time the current hint has been on screen
var _ok_t := 0.0              ## "done" tick still showing
var _gap := 0.0
var _shows: Dictionary = {}
var _steer_t := 0.0
var _landed_spin := false
var _item_seen := &""
var _text := ""
var _glyph := 0
var _font: Font
var _tick := 0.0

static func wanted(rm: RaceManager, r: RiderController, screens: int) -> bool:
	if screens != 1 or not r.is_human or rm.mode in [Game.Mode.SKILL_SLALOM, Game.Mode.SKILL_COINS, Game.Mode.SKILL_TARGETS, Game.Mode.SKILL_SNOWMEN, Game.Mode.SKILL_FLAKES]:
		return false
	if force or "--coach" in OS.get_cmdline_user_args():
		return true
	if Game.headless_autoplay or not bool(Save.settings().get("coach", true)):
		return false
	return Coach.done_list().size() < STEPS.size()

static func done_list() -> Array:
	var s: Dictionary = Save.settings()
	if not (s.get("coach_done") is Array):
		s["coach_done"] = []
	return s.coach_done

static func reset() -> void:
	Save.settings()["coach_done"] = []

func setup(rm: RaceManager, r: RiderController) -> void:
	race = rm; rider = r
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(UiKit.FONT_BLACK)
	rider.trick_landed.connect(func(_r, label: String, pts: int, _c, q: String):
		if q != "sloppy" and pts >= 90 and "°" in label:
			_finish("spin")
		if q != "sloppy" and (Game.lang() == "en" and "grab" in label.to_lower() or "agarrada" in label.to_lower() or "method" in label.to_lower()):
			_finish("grab"))
	rider.jumped.connect(func(_r):
		if _cur == "jump":
			_finish("jump"))
	race.start_judged.connect(func(rr, q: String):
		if rr == rider and q != "early":
			_finish("start"))
	rider.turbo_gained.connect(func(_r, kind: String, _s):
		if kind == "draft":
			_finish("draft"))
	race.lap_changed.connect(func(rr):
		if rr == rider:
			_finish("lift"))

func _btn(id: String) -> String:
	var pt := Game.lang() != "en"
	if rider.device == "touch":
		var m := {"jump": ["SALTO", "JUMP"], "spin": ["GIRAR", "SPIN"], "grab": ["AGARRAR", "GRAB"], "off": ["ATAQUE", "ATTACK"], "util": ["APOIO", "SUPPORT"]}
		return m[id][0 if pt else 1]
	if rider.device.begins_with("joy"):
		return {"jump": "A", "spin": "LB / RB", "grab": "X", "off": "Y", "util": "B"}[id]
	if id == "spin":
		return "%s / %s" % [Inputs.key_name("spin_left"), Inputs.key_name("spin_right")]
	var k := Inputs.key_name({"jump": "jump", "grab": "grab", "off": "item_offense", "util": "item_utility"}[id])
	return "ESPAÇO" if k == "Space" and pt else k.to_upper()

func _ramp_ahead(max_d: float) -> bool:
	for rp in rider.track.ramps:
		var d := float(rp.s) - float(rp.l) * 0.5 - rider.s
		if d > -float(rp.l) and d < max_d and absf(float(rp.lat) - rider.lat) < float(rp.w) * 0.5 + 2.5:
			return true
	return false

func _station_ahead() -> String:
	for st in rider.track.stations:
		var d := float(st.s) - rider.s
		if d > 6.0 and d < 80.0:
			if String(st.slot) == "offense" and rider.offense_item == &"" or String(st.slot) == "utility" and rider.utility_item == &"":
				return String(st.slot)
	return ""

func _hint(id: String) -> String:
	## Text of a step when its situation is on right now, otherwise "".
	var pt := Game.lang() != "en"
	var touch := rider.device == "touch"
	var ground := rider.state == RiderController.State.GROUND
	var racing := race.phase == RaceManager.Phase.RACE
	match id:
		"start":
			if race.phase == RaceManager.Phase.COUNTDOWN:
				_glyph = UiShapes.G.BOLT
				return ("Aperte %s bem na hora do VAI! e largue com TURBO" if pt else "Press %s right on GO! for a TURBO start") % _btn("jump")
		"steer":
			if racing and ground and race.race_time > 0.8:
				_glyph = UiShapes.G.STEER
				if touch:
					return "Arraste o polegar esquerdo para os lados para virar" if pt else "Drag your left thumb sideways to steer"
				return "Vire com A / D ou as setas" if pt and not rider.device.begins_with("joy") else ("Vire com o analógico esquerdo" if pt else "Steer left and right")
		"jump":
			if racing and ground and _ramp_ahead(45.0):
				_glyph = UiShapes.G.JUMP
				if rider.last_cmd.jump_held:
					return "Agora SOLTE na ponta da rampa!" if pt else "Now LET GO at the lip!"
				return ("Rampa! SEGURE %s" if pt else "Ramp! HOLD %s") % _btn("jump")
		"spin":
			if rider.state == RiderController.State.AIR and (rider.time_to_land() > 0.45 or _cur == "spin"):
				_glyph = UiShapes.G.SPIN
				if absf(rider.spin_angle) > 0.5:
					return "Solte quando ficar VERDE = pouso limpo e TURBO" if pt else "Let go when it turns GREEN = clean landing and TURBO"
				return ("No ar: SEGURE %s" if pt else "In the air: HOLD %s") % _btn("spin")
		"grab":
			if "spin" in Coach.done_list() and rider.state == RiderController.State.AIR and (rider.time_to_land() > 0.6 or _cur == "grab"):
				_glyph = UiShapes.G.GRAB
				return ("%s no ar: mais pontos e mais TURBO" if pt else "%s in the air: more points, more TURBO") % _btn("grab")
		"special":
			if "spin" in Coach.done_list() and rider.signature_fits():
				_glyph = UiShapes.G.STAR
				if touch:
					return "Salto alto! Toque na ESTRELA para a manobra especial" if pt else "Big air! Tap the STAR for your special trick"
				return ("Salto alto! Aperte %s juntos: manobra especial" if pt else "Big air! Press %s together: special trick") % _btn("spin").replace("/", "+")
		"station":
			if racing and ground and rider.race_coins >= ItemSystem.PRICE and race.items.enabled:
				var sl := _station_ahead()
				if sl != "":
					_glyph = UiShapes.G.BURST if sl == "offense" else UiShapes.G.SHIELD
					if pt:
						return "Você tem 20 moedas: passe pela placa %s e ganhe um poder" % ("VERMELHA" if sl == "offense" else "AZUL")
					return "You have 20 coins: ride through the %s sign for a power" % ("RED" if sl == "offense" else "BLUE")
		"power":
			if racing and ground and (rider.offense_item != &"" or rider.utility_item != &""):
				var off := rider.offense_item != &""
				var d := Registry.item(rider.offense_item if off else rider.utility_item)
				_glyph = UiShapes.G.BURST if off else UiShapes.G.SHIELD
				return ("Poder pronto! %s usa: %s" if pt else "Power ready! %s uses: %s") % [_btn("off" if off else "util"), d.display_name if pt else d.display_name_en]
		"draft":
			if rider.drafting:
				_glyph = UiShapes.G.WIND
				return "Cole atrás do rival: o VÁCUO enche e vira TURBO" if pt else "Stay right behind: the SLIPSTREAM turns into TURBO"
		"lift":
			if rider.state == RiderController.State.LIFT and race.laps > 1 and race.laps < 90:
				_glyph = UiShapes.G.FLAG
				var left := race.laps - rider.lap - 1
				if pt:
					return "O teleférico leva você ao topo: %s" % ("falta 1 descida" if left == 1 else "faltam %d descidas" % left)
				return "The lift takes you back up: %d run%s to go" % [left, "" if left == 1 else "s"]
	return ""

func _finish(id: String) -> void:
	if id in Coach.done_list():
		return
	Coach.done_list().append(id)
	if _cur == id:
		_ok_t = 0.9
		Audio.play("gate", -6.0)
		queue_redraw()

func _process(d: float) -> void:
	_tick += d
	if _ok_t > 0.0:
		_ok_t -= d
		if _ok_t <= 0.0:
			_cur = ""; _gap = 0.5
			queue_redraw()
		return
	if _tick < 0.1:
		return
	var step := _tick
	_tick = 0.0
	_gap -= step
	if absf(rider.last_cmd.steer) > 0.35 and rider.state == RiderController.State.GROUND:
		_steer_t += step
		if _steer_t > 0.8:
			_finish("steer")
	var it := rider.offense_item if rider.offense_item != &"" else rider.utility_item
	if _item_seen != &"" and it != _item_seen:
		_finish("power")
	if it != &"" and _item_seen == &"":
		_finish("station")
	_item_seen = it
	# keep the current hint while its situation lasts, otherwise look for the next one that applies
	if _cur != "":
		var again := _hint(_cur)
		if again != "" and _t < 9.0:
			_t += step
			if again != _text:
				_text = again
				queue_redraw()
			return
		if _cur in ["lift", "draft"] and _t > 1.2:
			_finish(_cur)   # informational: seen once is enough
			return
		_cur = ""; _gap = 0.4
		queue_redraw()
		return
	if _gap > 0.0:
		return
	for id in STEPS:
		if id in Coach.done_list() or int(_shows.get(id, 0)) >= MAX_SHOWS:
			continue
		var txt := _hint(id)
		if txt != "":
			_cur = id; _text = txt; _t = 0.0
			_shows[id] = int(_shows.get(id, 0)) + 1
			modulate.a = 0.0
			create_tween().tween_property(self, "modulate:a", 1.0, 0.15)
			queue_redraw()
			return

func _draw() -> void:
	if _cur == "":
		return
	var fs := 32
	var ok := _ok_t > 0.0
	var txt := _text if not ok else ("Isso aí!" if Game.lang() != "en" else "Nice!")
	var tw := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var h := size.y
	var w := tw + 128.0
	var x := -w * 0.5
	draw_rect(Rect2(x, 0, w, h), Color(0.04, 0.07, 0.2, 0.86))
	draw_rect(Rect2(x, 0, 8, h), Color(0.35, 1.0, 0.5) if ok else UiKit.GOLD)
	UiShapes.glyph(self, UiShapes.G.CHECK if ok else _glyph, Vector2(x + 52, h * 0.5), 64, Color(0.45, 1.0, 0.55) if ok else UiKit.GOLD)
	draw_string(_font, Vector2(x + 98, h * 0.5 + fs * 0.36), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color.WHITE)
