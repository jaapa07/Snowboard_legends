class_name PauseMenu
extends Control
## Pause overlay: continue, restart, main menu; the missions as they stand in this race; music and sound switches.
## Keyboard, gamepad and touch.

signal closed

var race: RaceManager        ## optional: gives the missions their progress in this race

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_WHEN_PAUSED
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	theme = load("res://assets/ui/theme.tres")
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.05, 0.15, 0.66)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var touch := TouchControls.enabled()
	var mid := CenterContainer.new()
	mid.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(mid)
	var cols := UiKit.hbox(40)
	mid.add_child(cols)
	var left := UiKit.vbox(16)
	left.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	cols.add_child(left)
	var t := UiKit.label(Game.t("pause"), 76, Color.WHITE, true)
	t.add_theme_constant_override("outline_size", 14)
	t.add_theme_color_override("font_outline_color", UiKit.NAVY)
	left.add_child(t)
	var size_ := Vector2(520, 104 if touch else 84)
	var first := _card(left, "continue", UiShapes.G.PLAY, Color(0.2, 0.78, 0.35), size_, _resume)
	var again := _card(left, "restart", UiShapes.G.SPIN, MainMenu.COL.quick, size_, func(): get_tree().paused = false; Game.goto_race())
	var menu := _card(left, "to_menu", UiShapes.G.BACK, MainMenu.COL.plain, size_, func(): get_tree().paused = false; Game.goto_menu())
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiKit.glass(0.92))
	panel.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	cols.add_child(panel)
	var v := UiKit.vbox(14)
	v.custom_minimum_size = Vector2(640, 0)
	panel.add_child(v)
	v.add_child(UiKit.label(Game.t("missions"), 32, UiKit.GOLD, true))
	var stats: Dictionary = race.stats.v if race and race.stats else {}
	for a in Missions.state(Save.profile()).active:
		var have := Missions.progress(a, stats)
		v.add_child(MissionRow.make(int(a.i), have, 640.0, 24))
	v.add_child(UiKit.gap())
	var h := UiKit.hbox(14)
	v.add_child(h)
	var m := _switch(h, "music")
	var s := _switch(h, "sfx")
	UiKit.link([[first, m, s], [again, m, s], [menu, m, s]])
	m.focus_neighbor_left = m.get_path_to(first)
	first.grab_focus()
	Audio.play("ui_open")

func _card(parent: Control, key: String, glyph: int, col: Color, size_: Vector2, cb: Callable) -> MenuCard:
	var b := MenuCard.make(Game.t(key), "", col, size_, 32).with_glyph(glyph, 58)
	b.pressed.connect(func(): Audio.play("ui_ok"); cb.call())
	b.focus_entered.connect(func(): Audio.play("ui_move"))
	parent.add_child(b)
	return b

func _switch(parent: Control, key: String) -> MenuCard:
	## Music / effects on or off; "on" brings back the volume chosen in the options.
	var b := MenuCard.make("", "", UiKit.ICE, Vector2(313, 92 if TouchControls.enabled() else 76), 26)
	parent.add_child(b)
	var paint := func():
		b.text = Game.t(key + ("_on" if float(Save.settings()[key]) > 0.001 else "_off"))
	paint.call()
	b.pressed.connect(func():
		var st: Dictionary = Save.settings()
		if float(st[key]) > 0.001:
			st[key + "_was"] = st[key]
			st[key] = 0.0
		else:
			st[key] = maxf(0.2, float(st.get(key + "_was", 0.8)))
		Audio.apply_volumes()
		Audio.play("ui_ok")
		Save.write()
		paint.call())
	return b

func _resume() -> void:
	get_tree().paused = false
	closed.emit()
	queue_free()

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("pause") or e.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		_resume()
