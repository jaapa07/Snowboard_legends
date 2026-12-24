class_name TouchControls
extends Control
## On-screen controls for phones/tablets (device "touch"). Multi-touch, one thumb per side:
## - left half: floating thumb-stick that appears under the thumb (left/right steers; push up = tuck, pull down = brake;
##   in the air up/down = flips) or, with tilt steering on, the device accelerometer steers;
## - right thumb: ONE big button that changes with the situation (JUMP on the snow: hold to charge, release to jump;
##   SPIN in the air), GRAB beside it, the two power buttons above it (showing the power held) and a gold star that
##   only appears in the air while there is time to land the rider's signature trick; PAUSE at the top.
## Everything stays inside the display safe area (notch). InputRouter reads TouchControls.state for device "touch";
## physics never sees the UI.

signal pause_pressed

static var state := {"steer": 0.0, "tuck": false, "brake": false, "jump": false, "spin_l": false, "spin_r": false,
	"grab": false, "off": false, "util": false}
static var tilt_steering: bool = false

const STICK := 116.0
const BLUE := Color(0.16, 0.55, 1.0)
const PURPLE := Color(0.55, 0.32, 1.0)
const GOLD := Color(1.0, 0.8, 0.2)

var rider: RiderController
var _stick_touch := -1
var _stick_origin := Vector2.ZERO
var _stick_pos := Vector2.ZERO
var _buttons: Array[Dictionary] = []      ## {id, c (centre), r (radius), glyph, label, col, touch}
var _safe := Rect2()
var _font: Font
var _u := 1.0
var _main_mode := ""                      ## what the big button is doing while held: "jump" / "spin"
var _spin_dir := 1.0
var _special := false                     ## signature trick available right now
var _t := 0.0

static func safe_rect(vs: Vector2) -> Rect2:
	## Usable area in viewport units. Browsers report screen and safe area in different units (CSS vs device
	## pixels), which pushed the buttons off-screen on iPhone Safari: on the web use the whole canvas with a
	## notch-sized margin; elsewhere trust the OS safe area only when it is plausible.
	var full := Rect2(Vector2.ZERO, vs)
	if OS.has_feature("web"):
		return full.grow_individual(-vs.x * 0.04, -vs.y * 0.02, -vs.x * 0.04, -vs.y * 0.03)
	var screen := DisplayServer.screen_get_size()
	var sa := DisplayServer.get_display_safe_area()
	if screen.x <= 0 or screen.y <= 0 or sa.size.x <= 0:
		return full
	var k := vs / Vector2(screen)
	var r := Rect2(Vector2(sa.position) * k, Vector2(sa.size) * k)
	if r.size.x < vs.x * 0.6 or r.size.y < vs.y * 0.6 or not full.grow(2.0).encloses(r):
		return full
	return r

static func release_all() -> void:
	# (not called reset_state: that is a native Resource method, and TouchControls.reset_state() would run it instead)
	for k in state:
		state[k] = 0.0 if k == "steer" else false

static func enabled() -> bool:
	## Touch UI on phones/tablets, on touchscreens, or when forced (Options / --touch).
	if "--touch" in OS.get_cmdline_user_args():
		return true
	var s: Dictionary = Save.settings()
	var mode := String(s.get("touch_controls", "auto"))
	if mode == "on":
		return true
	if mode == "off":
		return false
	return OS.has_feature("mobile") or OS.has_feature("web_ios") or OS.has_feature("web_android") or DisplayServer.is_touchscreen_available()

func setup(r: RiderController) -> void:
	rider = r
	tilt_steering = bool(Save.settings().get("tilt_steering", false))
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load("res://assets/fonts/Inter-Black.otf")
	release_all()
	get_viewport().size_changed.connect(_layout)
	_layout()

func _layout() -> void:
	var vs := get_viewport_rect().size
	_safe = TouchControls.safe_rect(vs)
	var br := Vector2(_safe.end.x - 24.0, _safe.end.y - 20.0)
	_u = clampf(vs.y / 900.0, 0.6, 1.6)
	var u := _u
	var pt := Game.lang() != "en"
	var pause_at := Vector2(_safe.end.x - 292 * u, _safe.position.y + 54 * u)
	_buttons = [
		{"id": "jump", "c": br + Vector2(-128, -128) * u, "r": 108.0 * u, "glyph": UiShapes.G.JUMP, "label": "SALTO" if pt else "JUMP", "col": BLUE},
		{"id": "grab", "c": br + Vector2(-368, -92) * u, "r": 76.0 * u, "glyph": UiShapes.G.GRAB, "label": "AGARRAR" if pt else "GRAB", "col": Color(0.95, 0.62, 0.1)},
		{"id": "util", "c": br + Vector2(-316, -288) * u, "r": 76.0 * u, "glyph": UiShapes.G.SHIELD, "label": "APOIO" if pt else "SUPPORT", "col": Color(0.15, 0.7, 0.6)},
		{"id": "off", "c": br + Vector2(-112, -374) * u, "r": 76.0 * u, "glyph": UiShapes.G.BURST, "label": "ATAQUE" if pt else "ATTACK", "col": Color(1.0, 0.25, 0.28)},
		{"id": "special", "c": br + Vector2(-530, -246) * u, "r": 74.0 * u, "glyph": UiShapes.G.STAR, "label": "ESPECIAL" if pt else "SPECIAL", "col": GOLD},
		{"id": "pause", "c": pause_at, "r": 40.0 * u, "glyph": UiShapes.G.PAUSE, "label": "", "col": Color(0.4, 0.5, 0.7)},
	]
	for b in _buttons:
		b["touch"] = -1
	queue_redraw()

func airborne() -> bool:
	return rider != null and rider.state == RiderController.State.AIR and rider.air_time > 0.04

func _button_at(p: Vector2) -> int:
	var best := -1
	var best_k := 1.2
	for i in _buttons.size():
		if String(_buttons[i].id) == "special" and not _special:
			continue
		var k := p.distance_to(_buttons[i].c) / float(_buttons[i].r)
		if k < best_k:
			best_k = k; best = i
	return best

func _input(e: InputEvent) -> void:
	if not visible:
		return
	if e is InputEventScreenTouch:
		var t := e as InputEventScreenTouch
		if t.pressed:
			var bi := _button_at(t.position)
			if bi >= 0:
				_buttons[bi].touch = t.index
				_press(String(_buttons[bi].id), true)
				get_viewport().set_input_as_handled()
			elif t.position.x < _safe.position.x + _safe.size.x * 0.5 and _stick_touch < 0:
				_stick_touch = t.index
				_stick_origin = t.position
				_stick_pos = t.position
				_update_stick()
				get_viewport().set_input_as_handled()
		else:
			if t.index == _stick_touch:
				_stick_touch = -1
				state.steer = 0.0; state.tuck = false; state.brake = false
			for b in _buttons:
				if int(b.touch) == t.index:
					b.touch = -1
					_press(String(b.id), false)
		queue_redraw()
	elif e is InputEventScreenDrag:
		var d := e as InputEventScreenDrag
		if d.index == _stick_touch:
			_stick_pos = d.position
			_update_stick()
			queue_redraw()
			get_viewport().set_input_as_handled()

func _notification(what: int) -> void:
	# a finger lifted while the game is paused (or after leaving the app) is never reported: let go of everything
	if what == NOTIFICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_APPLICATION_PAUSED:
		_stick_touch = -1
		_main_mode = ""
		for b in _buttons:
			b["touch"] = -1
		release_all()

func _stick_r() -> float:
	return STICK * _u

func _update_stick() -> void:
	var v := (_stick_pos - _stick_origin) / _stick_r()
	if v.length() > 1.0:
		v = v.normalized()
	if not tilt_steering:
		var x := v.x
		var a := 0.0 if absf(x) < 0.1 else (absf(x) - 0.1) / 0.9
		state.steer = signf(x) * pow(a, 1.4)   # gentle near the centre, full lock at the rim
	state.tuck = v.y < -0.5
	state.brake = v.y > 0.55

func _press(id: String, on: bool) -> void:
	match id:
		"jump":
			if not on:
				state.jump = false; state.spin_l = false; state.spin_r = false
				_main_mode = ""
			elif airborne() and rider.time_to_land() > 0.16:
				_main_mode = "spin"
				if absf(float(state.steer)) > 0.2:
					_spin_dir = signf(float(state.steer))   # spins towards the side the thumb-stick points to
				state.spin_l = _spin_dir < 0.0
				state.spin_r = _spin_dir > 0.0
			else:
				_main_mode = "jump"
				state.jump = true
		"grab": state.grab = on
		"off": state.off = on
		"util": state.util = on
		"special":
			state.spin_l = on; state.spin_r = on   # both spins together = signature trick
		"pause":
			if on:
				pause_pressed.emit()
	if on and id != "pause" and bool(Save.settings().get("vibration", true)):
		Input.vibrate_handheld(12)

var _redraw_t := 0.0
var _was_air := false

func _process(delta: float) -> void:
	_t += delta
	if tilt_steering:
		var a := Input.get_accelerometer()   # landscape: lateral tilt reads on Y
		var x := clampf(a.y / 4.0, -1.0, 1.0)
		state.steer = 0.0 if absf(x) < 0.1 else x
	# touches redraw at once (_input); the rest (rings, item names) is fine at 12 Hz
	_redraw_t -= delta
	var air := airborne()
	if air != _was_air:
		_was_air = air
		_redraw_t = 0.0
	if _redraw_t <= 0.0 or (rider and rider.jump_charge > 0.0):
		_redraw_t = 1.0 / 12.0
		_special = air and rider.signature_fits()
		queue_redraw()

func _held(id: String) -> StringName:
	if rider and id == "off":
		return rider.offense_item
	if rider and id == "util":
		return rider.utility_item
	return &""

func _text(at: Vector2, txt: String, w: float, fs: int, outline: int, col: Color) -> void:
	draw_string_outline(_font, at, txt, HORIZONTAL_ALIGNMENT_CENTER, w, fs, outline, Color(0.05, 0.08, 0.2, 0.85 * col.a))
	draw_string(_font, at, txt, HORIZONTAL_ALIGNMENT_CENTER, w, fs, col)

func _look(b: Dictionary, air: bool) -> Dictionary:
	## How a button looks right now: {show, a (strength 0..1), col, glyph, label, mirror, glow}
	var id := String(b.id)
	var o := {"show": true, "a": 1.0, "col": b.col, "glyph": int(b.glyph), "label": String(b.label), "mirror": false, "glow": false}
	match id:
		"jump":
			if air or _main_mode == "spin":
				o.col = PURPLE; o.glyph = UiShapes.G.SPIN; o.label = "GIRAR" if Game.lang() != "en" else "SPIN"
				var dir := signf(float(state.steer)) if absf(float(state.steer)) > 0.2 and _main_mode != "spin" else _spin_dir
				o.mirror = dir < 0.0; o.glow = air
		"grab":
			o.a = 1.0 if air else 0.38
			o.glow = air
		"off", "util":
			var has := _held(id) != &""
			o.a = 1.0 if has else 0.38
			o.glow = has
		"special":
			o.show = _special or int(b.touch) >= 0
			o.glow = true
		"pause":
			o.a = 0.8
	return o

func _draw() -> void:
	var u := _u
	var pt := Game.lang() != "en"
	var air := airborne()
	var sr := _stick_r()
	var hint := Vector2(_safe.position.x + 190 * u, _safe.end.y - 178 * u)
	var pulse := sin(_t * 7.0) * 4.0 * u
	# 1) every disc, ring and glyph (shared atlas: one batch)
	if _stick_touch >= 0:
		UiShapes.disc(self, _stick_origin, sr, Color(0.04, 0.07, 0.18, 0.22))
		UiShapes.ring(self, _stick_origin, sr, Color(1, 1, 1, 0.55))
		UiShapes.disc(self, _stick_origin + (_stick_pos - _stick_origin).limit_length(sr), 50 * u, Color(1, 1, 1, 0.6))
	else:
		UiShapes.disc(self, hint, sr, Color(0.04, 0.07, 0.18, 0.2))
		UiShapes.ring(self, hint, sr, Color(1, 1, 1, 0.55))
		UiShapes.glyph(self, UiShapes.G.FLIP if tilt_steering or air else UiShapes.G.STEER, hint, 104 * u, Color(1, 1, 1, 0.7))
	var looks: Array[Dictionary] = []
	for b in _buttons:
		var o := _look(b, air)
		looks.append(o)
		if not o.show:
			continue
		var pressed := int(b.touch) >= 0
		var col: Color = o.col
		var r := float(b.r) * (1.07 if pressed else 1.0)
		var a := float(o.a)
		# dark backing so the buttons read on bright snow; buttons with nothing to do right now are dimmed
		UiShapes.disc(self, b.c, r, Color(0.04, 0.07, 0.18, 0.55 * a))
		UiShapes.disc(self, b.c, r * 0.95, Color(col.r, col.g, col.b, (0.95 if pressed else 0.62) * a))
		UiShapes.ring(self, b.c, r, Color(1, 1, 1, (1.0 if pressed else 0.85) * a))
		if o.glow:
			UiShapes.ring(self, b.c, r + 9.0 * u + pulse, Color(1, 0.85, 0.25, 0.95))
		if _held(String(b.id)) == &"":
			var small := String(o.label) == ""
			UiShapes.glyph(self, int(o.glyph), b.c + (Vector2.ZERO if small else Vector2(0, -r * 0.16)), r * (1.15 if small else 1.12), Color(1, 1, 1, minf(1.0, a + 0.15)), bool(o.mirror))
	# 2) power icons
	for b in _buttons:
		var id := _held(String(b.id))
		if id != &"":
			var s := float(b.r) * 1.45
			var tex := Registry.item_texture(id)
			if tex:
				draw_texture_rect(tex, Rect2(b.c - Vector2(s, s) * 0.5, Vector2(s, s)), false)
	# 3) text
	if _stick_touch < 0:
		var cap := "DIREÇÃO" if pt else "STEER"
		if air:
			cap = "↑ MORTAL ↓" if pt else "↑ FLIP ↓"
		elif tilt_steering:
			cap = "↑ AGACHAR  ↓ FREAR" if pt else "↑ TUCK  ↓ BRAKE"
		_text(hint + Vector2(-190 * u, sr + 32 * u), cap, 380 * u, int(25 * u), 7, Color(1, 1, 1, 0.95))
	for i in _buttons.size():
		var b := _buttons[i]
		var o := looks[i]
		if not o.show:
			continue
		var r := float(b.r)
		var id := _held(String(b.id))
		if id != &"":
			var d := Registry.item(id)
			if d:
				_text(b.c + Vector2(-r * 1.8, r + 26 * u), (d.display_name if pt else d.display_name_en).to_upper(), r * 3.6, int(24 * u), 7, Color(1, 0.92, 0.5))
			continue
		var lab := String(o.label)
		if lab != "":
			var fs := int(r * (0.33 if lab.length() <= 5 else 0.27))
			_text(b.c + Vector2(-r * 1.2, r * 0.62), lab, r * 2.4, fs, 7, Color(1, 1, 1, minf(1.0, float(o.a) + 0.25)))
		if String(b.id) == "jump" and rider and rider.jump_charge > 0.0:
			draw_arc(b.c, r + 10 * u, -PI / 2, -PI / 2 + TAU * clampf(rider.jump_charge / rider.tuning.jump_charge_max, 0, 1), 32, GOLD, 9.0 * u)
