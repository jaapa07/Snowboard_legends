class_name RaceHUD
extends Control
## Per-player HUD. Listens to rider/race signals; never touches physics.
## Big position, lap + time + coins, two power slots, speed/turbo gauge, minimap, progress line with the four
## portraits in race order (10 Hz, stable on ties), live trick counter, rival name tags, warnings and countdown.
## On phones the on-screen buttons own the lower corners, so everything else moves to the top and the bottom centre.

var race: RaceManager
var rider: RiderController
var scale_f: float = 1.0
var phone := false
var lbl_pos: Label
var lbl_lap: Label
var lbl_coins: Label
var lbl_center: Label
var lbl_msg: Label
var lbl_timer: Label
var coin_icon: TextureRect
var gauge: SpeedGauge
var trick: TrickPopup
var tags: RivalTags
var coach: Coach
var slot_off: TextureRect
var slot_util: TextureRect
var warn: Label
var bar: Control
var portraits: Dictionary = {}
var minimap: MinimapView
var fog_overlay: ColorRect
var slots: HBoxContainer
var toast: PanelContainer            ## "mission complete" card (one at a time, the others wait)
var _toasts: Array[int] = []
var _toast_busy := false
var _missions: Dictionary = {}       ## mission index -> already announced in this race
var _center_t: float = 0.0
var _msg_t: float = 0.0
var _tick: float = 0.0
var _last_place: int = 0
var _last_coins: int = 0
var _last_order: Array = []

func setup(r: RaceManager, rd: RiderController, screens: int) -> void:
	race = r
	rider = rd
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	scale_f = 1.0 if screens == 1 else (0.75 if screens == 2 else 0.6)
	phone = TouchControls.enabled() and screens == 1 and rider.device == "touch"
	fog_overlay = _overlay(Color(0.85, 0.82, 0.95, 0.0))
	flash_rect = _overlay(Color(1, 1, 1, 0))   # full-screen flash for pit falls (white fade = "you fell in, back on the slope")
	speed_lines = SpeedLines.new()
	speed_lines.set_anchors_preset(Control.PRESET_FULL_RECT)
	speed_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(speed_lines)
	if race.riders.size() > 1:
		tags = RivalTags.new()
		tags.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(tags)
		tags.setup(race, rider, race.cameras[race.huds.size()], scale_f)
	lbl_pos = _label(118, UiKit.GOLD, HORIZONTAL_ALIGNMENT_LEFT)
	lbl_lap = _label(38, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT)
	lbl_timer = _label(32, Color(0.9, 0.95, 1), HORIZONTAL_ALIGNMENT_LEFT)
	lbl_coins = _label(38, Color(1, 0.84, 0.25), HORIZONTAL_ALIGNMENT_LEFT)
	coin_icon = TextureRect.new()
	coin_icon.texture = load("res://assets/sprites/items/coin.png")
	coin_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	coin_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	coin_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(coin_icon)
	lbl_center = _label(130, Color.WHITE, HORIZONTAL_ALIGNMENT_CENTER)
	lbl_msg = _label(36, Color(1, 0.6, 0.4), HORIZONTAL_ALIGNMENT_CENTER)
	warn = _label(40, Color(1, 0.3, 0.25), HORIZONTAL_ALIGNMENT_CENTER)
	warn.text = "CUIDADO! PODER VINDO" if Game.lang() != "en" else "INCOMING!"
	warn.visible = false
	trick = TrickPopup.new()
	add_child(trick)
	trick.setup(rider, scale_f)
	gauge = SpeedGauge.new()
	add_child(gauge)
	gauge.setup(rider, scale_f)
	# power slots (offense red frame, utility green frame) with icon + key hint; on phones the buttons show them
	slots = HBoxContainer.new()
	slots.add_theme_constant_override("separation", int(12 * scale_f))
	add_child(slots)
	slot_off = _slot(slots, Color(1, 0.3, 0.3), _key_hint("offense"), UiShapes.G.BURST)
	slot_util = _slot(slots, Color(0.25, 0.8, 0.7), _key_hint("utility"), UiShapes.G.SHIELD)
	slots.visible = not phone
	_build_bar()
	minimap = MinimapView.new()
	minimap.setup(race, rider)
	add_child(minimap)
	_build_banner()
	_layout()
	if screens > 1:
		var human_idx := race.riders.filter(func(x): return x.is_human).find(rider)
		var tag := _label(40, [Color(1, 0.5, 0.4), Color(0.4, 0.75, 1), Color(0.5, 1, 0.55), Color(1, 0.85, 0.3)][clampi(human_idx, 0, 3)], HORIZONTAL_ALIGNMENT_RIGHT)
		_pin(tag, 0, 1, 30, -212, 180, 54)   # right above the position number
		tag.text = "%s%d" % [Game.t("player_short"), human_idx + 1]
	if Coach.wanted(race, rider, screens):
		coach = Coach.new()
		add_child(coach)
		coach.setup(race, rider)
		coach.anchor_left = 0.5; coach.anchor_right = 0.5; coach.anchor_top = 1.0; coach.anchor_bottom = 1.0
		coach.offset_top = -270; coach.offset_bottom = -200
	race.countdown.connect(_on_count)
	race.lap_changed.connect(_on_lap)
	race.rider_finished.connect(_on_finish)
	rider.trick_landed.connect(_on_trick)
	rider.message.connect(_on_msg)
	rider.got_hit.connect(_on_hit)
	rider.items_changed.connect(func(_r): _refresh_slots())
	rider.respawned.connect(_on_respawn)
	race.items.item_event.connect(_on_item_event)
	_refresh_slots()
	if race.stats and race.stats.rider == rider:
		race.stats.changed.connect(_check_missions)
	rider.turbo_gained.connect(_on_turbo)
	rider.crashed.connect(_on_crash)
	race.start_judged.connect(_on_start)

func _overlay(col: Color) -> ColorRect:
	var c := ColorRect.new()
	c.color = col
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)
	return c

func _pin(c: Control, ax: float, ay: float, x: float, y: float, w: float, h: float) -> void:
	## Places a control relative to an anchor point (0..1 of the view) in HUD units, whatever the screen size.
	c.anchor_left = ax; c.anchor_right = ax; c.anchor_top = ay; c.anchor_bottom = ay
	c.offset_left = x * scale_f; c.offset_top = y * scale_f
	c.offset_right = (x + w) * scale_f; c.offset_bottom = (y + h) * scale_f

func _layout() -> void:
	if phone:
		var vs := get_viewport_rect().size
		var sr := TouchControls.safe_rect(vs)
		var x := sr.position.x + 6.0
		var y := sr.position.y + 4.0
		var xr := vs.x - sr.end.x
		var yb := vs.y - sr.end.y
		_pin(lbl_pos, 0, 0, x, y, 190, 122)
		_pin(lbl_lap, 0, 0, x + 178, y, 420, 50)
		_pin(lbl_timer, 0, 0, x + 178, y + 44, 460, 44)
		_pin(coin_icon, 0, 0, x + 176, y + 88, 44, 44)
		_pin(lbl_coins, 0, 0, x + 228, y + 84, 200, 50)
		_pin(minimap, 1, 0, -xr - 196, y, 190, 190)
		_pin(gauge, 0.5, 1, -150, -yb - 104, 300, 104)
		bar.anchor_left = 0; bar.anchor_right = 0; bar.anchor_top = 0; bar.anchor_bottom = 1
		bar.offset_left = x + 6; bar.offset_right = x + 62; bar.offset_top = y + 150; bar.offset_bottom = -(yb + 330)
	else:
		_pin(lbl_lap, 0, 0, 24, 14, 420, 50)
		_pin(lbl_timer, 0, 0, 24, 58, 460, 44)
		_pin(slots, 0, 0, 270, 16, 180, 84)
		_pin(coin_icon, 0, 0, 474, 30, 52, 52)
		_pin(lbl_coins, 0, 0, 534, 30, 200, 52)
		_pin(lbl_pos, 0, 1, 24, -160, 260, 150)
		_pin(gauge, 1, 1, -330, -124, 300, 104)
		_pin(minimap, 1, 1, -240, -350, 210, 210)
		bar.anchor_left = 1; bar.anchor_right = 1; bar.anchor_top = 0; bar.anchor_bottom = 1
		bar.offset_left = -76 * scale_f; bar.offset_right = -20 * scale_f; bar.offset_top = 80 * scale_f; bar.offset_bottom = -400 * scale_f
	_pin(trick, 0.5, 0, -450, 96, 900, 120)
	_pin(lbl_msg, 0.5, 0, -450, 214, 900, 52)
	_pin(lbl_center, 0.5, 0.16, -600, 0, 1200, 160)
	_pin(warn, 0.5, 1, -450, -200, 900, 56)   # below the rider, above the speed

func _build_bar() -> void:
	bar = Control.new()
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bar)
	var line := ColorRect.new()
	line.color = Color(1, 1, 1, 0.55)
	line.anchor_left = 0.5; line.anchor_right = 0.5; line.anchor_bottom = 1.0
	line.offset_left = -4 * scale_f; line.offset_right = 4 * scale_f
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.add_child(line)
	bar.visible = race.riders.size() > 1
	for rr in race.riders:
		var tex := TextureRect.new()
		var pth := rr.def.portrait_path
		if ResourceLoader.exists(pth):
			tex.texture = load(pth)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		var d := (62.0 if rr == rider else 50.0) * scale_f
		tex.size = Vector2(d, d)
		var frame := Panel.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = rr.def.color.darkened(0.2)
		sb.set_corner_radius_all(int(d * 0.5))
		sb.border_color = UiKit.GOLD if rr == rider else Color(1, 1, 1, 0.8)
		sb.set_border_width_all(int((4 if rr == rider else 2) * scale_f))
		frame.add_theme_stylebox_override("panel", sb)
		frame.size = tex.size
		frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
		frame.add_child(tex)
		bar.add_child(frame)
		portraits[rr] = frame

func _build_banner() -> void:
	# power banner: big, high-contrast panel with the item icon and its name
	banner = PanelContainer.new()
	var bsb := StyleBoxFlat.new()
	bsb.bg_color = Color(0.05, 0.08, 0.2, 0.82)
	bsb.set_corner_radius_all(int(18 * scale_f))
	bsb.set_border_width_all(int(4 * scale_f))
	bsb.content_margin_left = 16 * scale_f; bsb.content_margin_right = 22 * scale_f
	bsb.content_margin_top = 6 * scale_f; bsb.content_margin_bottom = 6 * scale_f
	banner.add_theme_stylebox_override("panel", bsb)
	banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", int(14 * scale_f))
	banner.add_child(hb)
	banner_icon = TextureRect.new()
	banner_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	banner_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	banner_icon.custom_minimum_size = Vector2(60, 60) * scale_f
	hb.add_child(banner_icon)
	banner_lbl = Label.new()
	banner_lbl.add_theme_font_size_override("font_size", int(30 * scale_f))
	banner_lbl.add_theme_color_override("font_outline_color", Color(0.05, 0.08, 0.2))
	banner_lbl.add_theme_constant_override("outline_size", int(8 * scale_f))
	banner_lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hb.add_child(banner_lbl)
	banner.modulate.a = 0.0
	add_child(banner)

func _pop(c: Control, from: float = 1.5) -> void:
	c.pivot_offset = c.size * 0.5
	c.scale = Vector2.ONE * from
	c.create_tween().tween_property(c, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _key_hint(slot: String) -> String:
	var act := "item_offense" if slot == "offense" else "item_utility"
	if rider.device.begins_with("joy"):
		return "Y" if slot == "offense" else "B"
	if rider.device == "kb_right":
		return "1" if slot == "offense" else "2"
	return Inputs.key_name(act)

var flash_rect: ColorRect
var speed_lines: SpeedLines
var banner: PanelContainer
var banner_icon: TextureRect
var banner_lbl: Label
var _banner_t: float = 0.0

func _item_name(id: StringName) -> String:
	var d := Registry.item(id)
	if d == null:
		return String(id)
	return d.display_name if Game.lang() != "en" else d.display_name_en

func _show_banner(id: StringName, txt: String, col: Color, dur: float = 2.4) -> void:
	banner_icon.texture = Registry.item_texture(id) if id != &"" else null
	banner_icon.visible = banner_icon.texture != null
	banner_lbl.text = txt
	banner_lbl.add_theme_color_override("font_color", col)
	(banner.get_theme_stylebox("panel") as StyleBoxFlat).border_color = col
	banner.reset_size()
	banner.position = Vector2((size.x - banner.size.x) * 0.5, 268.0 * scale_f)   # position is absolute: centre it on this player's view
	_banner_t = dur

func _button_name(slot: String) -> String:
	var touch := rider.device == "touch"
	if Game.lang() == "en":
		return ("tap ATTACK" if touch else "F / Y") if slot == "offense" else ("tap SUPPORT" if touch else "R / B")
	return ("toque em ATAQUE" if touch else "F / Y") if slot == "offense" else ("toque em APOIO" if touch else "R / B")

func _on_item_event(r: RiderController, kind: String, id: StringName) -> void:
	var d := Registry.item(id)
	if d == null:
		return
	var en := Game.lang() == "en"
	if r == rider and kind == "bought":
		var hint := _button_name(d.slot)
		_show_banner(id, ("New power: %s  ·  %s" if en else "Novo poder: %s  ·  %s") % [_item_name(id).to_upper(), hint], Color(0.6, 1.0, 0.6))
	elif r == rider and kind == "used":
		_show_banner(id, ("%s!" % _item_name(id).to_upper()), Color(1.0, 0.85, 0.3), 1.4)
	elif r == rider and kind == "hit" and race.items.last_victim:
		_show_banner(id, Game.t("hit_rival") % race.items.last_victim.def.display_name.to_upper(), Color(0.6, 1.0, 0.6), 1.8)
	elif r != rider and kind == "used" and d.slot == "offense" and r.global_position.distance_to(rider.global_position) < 70.0:
		_show_banner(id, ("%s used %s" if en else "%s usou %s") % [r.def.display_name, _item_name(id)], Color(1.0, 0.6, 0.45), 1.6)

func _check_missions(_what: String) -> void:
	## A mission met during the race is announced at once (it is paid with the results).
	for a in Missions.state(Save.profile()).active:
		var i := int(a.i)
		if not _missions.has(i) and Missions.progress(a, race.stats.v) >= int(Missions.entry(i).need):
			_missions[i] = true
			_toasts.append(i)
	_next_toast()

func _next_toast() -> void:
	if _toast_busy or _toasts.is_empty():
		return
	_toast_busy = true
	var i: int = _toasts.pop_front()
	var w := 620.0
	toast = PanelContainer.new()
	toast.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb := UiKit.flat(Color(0.06, 0.34, 0.2, 0.95), 14, UiKit.GREEN, 3, UiKit.SLANT)
	sb.content_margin_left = 18; sb.content_margin_right = 22; sb.content_margin_top = 6; sb.content_margin_bottom = 8
	toast.add_theme_stylebox_override("panel", sb)
	var h := UiKit.hbox(14)
	toast.add_child(h)
	h.add_child(UiKit.glyph(Missions.icon(i), 48))
	var v := UiKit.vbox(-4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(v)
	v.add_child(UiKit.label(Game.t("mission_done"), 22, Color(0.75, 1, 0.8)))
	var l := UiKit.label(Missions.text(i, Game.lang()), 27, Color.WHITE, true)
	l.clip_text = true
	l.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	v.add_child(l)
	h.add_child(UiKit.label("+%d" % int(Missions.entry(i).reward), 30, UiKit.GOLD, true))
	h.add_child(UiKit.texture("res://assets/sprites/items/coin.png", Vector2(34, 34)))
	add_child(toast)
	var top := (TouchControls.safe_rect(get_viewport_rect().size).position.y if phone else 0.0) + 8.0
	_pin(toast, 0.5, 0, -w * 0.5 + (0.0 if phone else 60.0), top, w, 84)
	toast.scale = Vector2.ONE * scale_f
	Audio.play("mission", -2.0)
	var y := toast.position.y
	toast.position.y = y - 160.0
	var tw := toast.create_tween()
	tw.tween_property(toast, "position:y", y, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(2.6)
	tw.tween_property(toast, "position:y", y - 160.0, 0.25).set_ease(Tween.EASE_IN)
	tw.tween_callback(func():
		toast.queue_free()
		toast = null
		_toast_busy = false
		_next_toast())

func _on_respawn(_r: RiderController, reason: String) -> void:
	if reason == "pit":
		flash_rect.color = Color(1, 1, 1, 0.85)
		_show_msg("Caiu no buraco!  Pule na rampa para atravessar" if Game.lang() != "en" else "Fell in the gap!  Jump off the ramp to clear it", Color(0.6, 0.85, 1.0))

func _label(fs: int, col: Color, al: int) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", load(UiKit.FONT_BLACK))
	l.add_theme_font_size_override("font_size", int(fs * scale_f))
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0.05, 0.08, 0.2))
	l.add_theme_constant_override("outline_size", int(clampf(fs * 0.24, 9, 18) * scale_f))
	l.clip_text = false
	l.horizontal_alignment = al as HorizontalAlignment
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l

func _slot(parent: Container, col: Color, hint: String, glyph: int) -> TextureRect:
	var p := Panel.new()
	p.custom_minimum_size = Vector2(84, 84) * scale_f
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.08, 0.2, 0.65)
	sb.border_color = col
	sb.set_border_width_all(int(4 * scale_f))
	sb.set_corner_radius_all(int(14 * scale_f))
	p.add_theme_stylebox_override("panel", sb)
	parent.add_child(p)
	var g := TextureRect.new()   # what the slot is for, shown while it is empty
	g.texture = UiShapes.icon(glyph)
	g.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	g.set_anchors_preset(Control.PRESET_FULL_RECT)
	g.offset_left = 18 * scale_f; g.offset_top = 18 * scale_f; g.offset_right = -18 * scale_f; g.offset_bottom = -18 * scale_f
	g.modulate = Color(col, 0.55)
	p.add_child(g)
	var t := TextureRect.new()
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	t.offset_left = 8 * scale_f; t.offset_top = 8 * scale_f; t.offset_right = -8 * scale_f; t.offset_bottom = -8 * scale_f
	p.add_child(t)
	var k := Label.new()
	k.text = hint
	k.add_theme_font_size_override("font_size", int(20 * scale_f))
	k.add_theme_constant_override("outline_size", int(6 * scale_f))
	k.position = Vector2(8, 84) * scale_f
	p.add_child(k)
	return t

func _refresh_slots() -> void:
	for pair in [[slot_off, rider.offense_item], [slot_util, rider.utility_item]]:
		var tr: TextureRect = pair[0]
		var had := tr.texture != null
		tr.texture = Registry.item_texture(pair[1]) if pair[1] != &"" else null
		(tr.get_parent().get_child(0) as Control).visible = tr.texture == null
		if tr.texture != null and not had:
			_pop(tr.get_parent() as Control, 1.4)

func _process(delta: float) -> void:
	_tick += delta
	if _tick >= 0.1:   # 10 Hz HUD refresh
		_tick = 0.0
		_refresh()
	if _center_t > 0.0:
		_center_t -= delta
		lbl_center.modulate.a = clampf(_center_t * 2.0, 0, 1)
	if _msg_t > 0.0:
		_msg_t -= delta
		lbl_msg.modulate.a = clampf(_msg_t * 2.0, 0, 1)
	warn.visible = race.items.incoming_for(rider) and int(Time.get_ticks_msec() / 150) % 2 == 0
	if _banner_t > 0.0:
		_banner_t -= delta
		banner.modulate.a = clampf(_banner_t * 3.0, 0, 1)
	if speed_lines:
		var want := 0.0
		if bool(Save.settings().motion) and rider.state != RiderController.State.LIFT:
			want = 1.0 if rider.boost_t > 0.0 else clampf((rider.speed - 27.0) / 12.0, 0.0, 0.55)
		speed_lines.level = lerpf(speed_lines.level, want, clampf(delta * 6.0, 0.0, 1.0))
		speed_lines.tint = Color(0.7, 1.0, 0.95) if rider.boost_t > 0.0 else Color.WHITE
	if flash_rect and flash_rect.color.a > 0.0:
		flash_rect.color.a = maxf(0.0, flash_rect.color.a - delta * 1.6)
	fog_overlay.color.a = lerpf(fog_overlay.color.a, 0.72 if rider.fog_t > 0.0 else 0.0, clampf(delta * 5.0, 0, 1))

func _refresh() -> void:
	var L := race.laps
	var lap_txt: String
	if race.mode == Game.Mode.TRICK_ATTACK or race.mode == Game.Mode.SKILL_LANDING:
		lap_txt = "%s  %d" % [Game.t("score"), rider.trick_points_total] if race.mode == Game.Mode.TRICK_ATTACK else "%s  %d" % [Game.t("landing"), race.landings_clean]
		lbl_timer.text = "%d:%02d" % [int(race.trick_time_left) / 60, int(race.trick_time_left) % 60]
	else:
		lap_txt = "%s %d/%d" % [Game.t("lap"), mini(rider.lap + 1, L), L]
		lbl_timer.text = _fmt(race.race_time)
		if race.mode == Game.Mode.SKILL_SNOWMEN:
			lbl_timer.text += "   %s %d/%d" % [Game.t("snowmen_hit"), race.snowmen_hit, race.targets.size()]
		if race.specials and (race.mode == Game.Mode.SKILL_FLAKES or race.specials.flakes_of(rider).size() > 0):
			lbl_timer.text += "   ★ %d" % race.specials.flakes_of(rider).size()
		if race.mode == Game.Mode.SKILL_TARGETS:
			lbl_timer.text += "   %s %d/%d" % [Game.t("targets_hit"), race.targets_hit, race.targets.size()]
		if race.mode == Game.Mode.SKILL_SLALOM:
			lbl_timer.text += "   %s %d  ×%d" % [Game.t("gates"), race.gates_passed, race.gates_missed]
	lbl_lap.text = lap_txt
	var p := rider.place
	lbl_pos.visible = race.riders.size() > 1
	if p != _last_place:
		lbl_pos.text = UiKit.place_text(p)
		lbl_pos.add_theme_color_override("font_color", [UiKit.GOLD, Color(0.88, 0.94, 1.0), Color(1.0, 0.66, 0.36), Color(0.62, 0.82, 1.0)][clampi(p - 1, 0, 3)])
		if _last_place != 0 and race.phase == RaceManager.Phase.RACE:
			_pop(lbl_pos, 1.6)
			_on_place_change(p)
	_last_place = p
	_last_order = race.riders.duplicate()
	_last_order.sort_custom(func(a, b): return a.place < b.place)
	lbl_coins.text = str(rider.race_coins)
	# 20 coins buy a power at a station: below that the counter stays pale
	lbl_coins.add_theme_color_override("font_color", Color(1, 0.84, 0.25) if rider.race_coins >= ItemSystem.PRICE else Color(0.8, 0.86, 0.95))
	if rider.race_coins > _last_coins:
		_pop(coin_icon, 1.45)
	_last_coins = rider.race_coins
	_refresh_bar(L)

func _on_place_change(p: int) -> void:
	if p < _last_place:
		_show_msg(Game.t("overtake"), Color(0.5, 1, 0.6))
		Audio.play("overtake", -5.0)
		return
	# who went by? the rider that was behind in the last order and is now ahead
	for r in race.riders:
		if r != rider and r.place < p and _last_order.find(r) > _last_order.find(rider):
			_show_msg(Game.t("passed_by") % r.def.display_name, Color(1.0, 0.66, 0.4))
			return

func _refresh_bar(L: int) -> void:
	## Vertical progress: normalized progress within the whole race, portraits kept apart in race order.
	var h := bar.size.y
	var total := race.track.length * maxf(1.0, float(mini(L, 99)))
	if race.mode == Game.Mode.TRICK_ATTACK or race.mode == Game.Mode.SKILL_LANDING:
		total = race.track.length
	var order := _last_order
	var gap := 50.0 * scale_f
	var ys: Array[float] = []
	for rr in order:
		var t := clampf(fmod(rr.progress, total + 0.001) / total if total > 0 else 0.0, 0.0, 1.0)
		if rr.finished:
			t = 1.0
		ys.append(h - t * h)
	for i in range(1, ys.size()):          # leader on top; push the others down...
		ys[i] = maxf(ys[i], ys[i - 1] + gap)
	var over := (ys[-1] - h) if ys.size() > 0 else 0.0
	if over > 0.0:                          # ...and back up when the line runs out
		for i in range(ys.size() - 1, -1, -1):
			var lim := h - (ys.size() - 1 - i) * gap
			ys[i] = minf(ys[i], lim)
	for i in order.size():
		var fr: Control = portraits[order[i]]
		var y := ys[i] - fr.size.y * 0.5
		fr.position = Vector2(bar.size.x * 0.5 - fr.size.x * 0.5, lerpf(fr.position.y, y, 0.35))
		fr.z_index = 10 if order[i] == rider else 0

func _fmt(t: float) -> String:
	return "%d:%02d.%02d" % [int(t) / 60, int(t) % 60, int(fmod(t, 1.0) * 100)]

func _show_center(txt: String, dur: float, col: Color = Color.WHITE) -> void:
	lbl_center.text = txt
	lbl_center.add_theme_color_override("font_color", col)
	lbl_center.modulate.a = 1.0
	_center_t = dur
	_pop(lbl_center, 1.9)

func _show_msg(txt: String, col: Color) -> void:
	lbl_msg.text = txt
	lbl_msg.add_theme_color_override("font_color", col)
	lbl_msg.modulate.a = 1.0
	_msg_t = 1.6

func _on_count(v: int) -> void:
	if v > 0:
		_show_center(str(v), 0.9, Color(1, 0.9, 0.3))
	else:
		_show_center(Game.t("go"), 1.2, Color(0.4, 1, 0.5))

func _on_start(r: RiderController, quality: String) -> void:
	if r != rider:
		return
	if quality == "early":
		_show_msg(Game.t("start_early"), Color(1, 0.6, 0.4))
	else:
		_show_center(Game.t("start_" + quality), 1.4, UiKit.GOLD if quality == "perfect" else Color(0.4, 1, 0.5))

func _on_lap(r: RiderController) -> void:
	if r != rider:
		return
	if r.lap == race.laps - 1:
		_show_center(Game.t("final_lap"), 1.8, Color(1, 0.4, 0.3))
	else:
		_show_center("%s %d" % [Game.t("lap"), r.lap + 1], 1.2)

func _on_finish(r: RiderController) -> void:
	if r == rider:
		_show_center(Game.t("finish") + "  " + UiKit.place_text(r.place), 3.0, Color(1, 0.85, 0.2))

func _on_trick(_r: RiderController, label: String, pts: int, coins: int, quality: String) -> void:
	trick.landed(label, pts, coins, quality, TurboRules.trick(rider.tuning, pts, quality))
	if quality == "perfect":
		Audio.play("perfect")

func _on_turbo(_r: RiderController, kind: String, _secs: float) -> void:
	Audio.play("turbo", -3.0)
	if kind == "draft":
		_show_msg(Game.t("draft_msg"), Color(0.6, 1.0, 1.0))
	flash_rect.color = Color(1.0, 0.8, 0.4, 0.16)

func _on_crash(_r: RiderController) -> void:
	if rider.crash_cause == "landing":
		_show_msg(Game.t("crooked"), Color(1.0, 0.66, 0.4))

func _on_msg(_r: RiderController, key: String) -> void:
	var txt := Game.t(key) if key != "repair_hint" else ("Use o reparador durante uma queda" if Game.lang() != "en" else "Use the repair kit while fallen")
	_show_msg(txt, Color(1, 0.55, 0.4))

func _on_hit(_r: RiderController, kind: String, blocked: bool) -> void:
	var en := Game.lang() == "en"
	var id := StringName(kind)
	var nm := _item_name(id) if Registry.item(id) != null else ("collision" if en else "batida")
	if blocked:
		_show_banner(&"shield", ("Shield blocked the %s!" if en else "O escudo bloqueou: %s!") % nm, Color(0.5, 0.9, 1.0), 1.8)
	elif kind != "collision":
		_show_banner(id, ("Hit by %s!" if en else "Atingido por %s!") % nm.to_upper(), Color(1.0, 0.4, 0.3), 1.8)
	if not blocked and race.cameras.size() > 0:
		for c in race.cameras:
			if c.target == rider:
				c.add_shake(0.8)
