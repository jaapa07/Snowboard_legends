class_name MainMenu
extends Node
## Front end: title over a live 3D course, main menu with the player's rider and missions, 4-slot participant setup,
## rider select (rigged model + confirm animation), board select, course select with pictures and map, cup select,
## skill games, garage/shop, profile/save, options with remapping. Fully keyboard/gamepad navigable
## (ui_* actions; the cards draw a visible focus ring). ui_cancel goes back one screen.
## Touch: the first tap on a card shows its details, a second tap (or the big button) confirms; solo modes use the
## rider and board shown on the main menu instead of asking again.

const KEY_ACTIONS := ["steer_left", "steer_right", "tuck", "brake", "jump", "spin_left", "spin_right", "grab", "item_offense", "item_utility", "pause"]
const ACTION_LABEL := {"jump": "jump_act", "pause": "pause_act"}
const LOCK_TEX := preload("res://assets/sprites/ui/lock.png")

var backdrop: MenuBackdrop
var ui: CanvasLayer
var root: Control
var content: MarginContainer
var footer: Label
var toast: Label
var loading: Control
var stage: PreviewStage
var screen: String = ""
var history: Array[String] = []
var _toast_t: float = 0.0
var _capture_action: String = ""
var _capture_btn: Button

# setup flow state
var flow_mode: int = Game.Mode.QUICK_RACE
var slots: Array[Dictionary] = []      ## {type: "human"/"ai"/"empty", device}
var pick_index: int = 0                ## which human is choosing
var picks: Array[Dictionary] = []      ## per human {rider, board}
var quick := {"laps": 0, "difficulty": int(Save.settings().get("difficulty", 1)), "items": true}   ## laps 0 = the course's own number of descents
var garage_filter: int = 0
var equip_return: String = ""          ## screen to come back to after changing rider / board from the main menu
var _back_btn: Button
var _confirm: Callable                 ## what the big button of the current screen does with the shown card
var _shown: Button                     ## card whose details are on screen (touch: a second tap confirms it)

const COL := {"gp": Color(1.0, 0.72, 0.15), "quick": Color(1.0, 0.42, 0.28), "local": Color(0.25, 0.75, 1.0), "tt": Color(0.25, 0.85, 0.5),
	"trick": Color(0.78, 0.42, 1.0), "skill": Color(1.0, 0.55, 0.75), "garage": Color(0.2, 0.8, 0.8), "plain": Color(0.45, 0.62, 0.95)}

func _safe_inset() -> Vector2:
	## Top/side inset of the display safe area (notch / Dynamic Island) in viewport units.
	return TouchControls.safe_rect(get_viewport().get_visible_rect().size).position

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	backdrop = MenuBackdrop.new()
	add_child(backdrop)
	backdrop.setup(&"vale_pinheiros", ["niko", "mika", "taro"])
	ui = CanvasLayer.new()
	add_child(ui)
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.theme = load("res://assets/ui/theme.tres")
	ui.add_child(root)
	var shade := TextureRect.new()
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var g := Gradient.new()
	g.set_color(0, Color(0.02, 0.05, 0.18, 0.80)); g.set_color(1, Color(0.02, 0.05, 0.18, 0.55))
	g.add_point(0.5, Color(0.03, 0.08, 0.24, 0.16))
	var gt := GradientTexture2D.new(); gt.gradient = g; gt.fill_from = Vector2(0, 0); gt.fill_to = Vector2(1, 0)
	shade.texture = gt
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	root.add_child(shade)
	content = MarginContainer.new()
	content.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(content)
	footer = UiKit.label("", 20, Color(0.8, 0.9, 1))
	footer.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	footer.offset_top = -46; footer.offset_left = 56
	root.add_child(footer)
	toast = UiKit.label("", 30, UiKit.GOLD, true)
	toast.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast.offset_top = 24; toast.offset_left = -500; toast.offset_right = 500
	toast.modulate.a = 0.0
	root.add_child(toast)
	stage = PreviewStage.new()
	Audio.play_music("res://assets/audio/music/menu.ogg")
	Audio.play_ambience(&"")
	var start: String = String(Game.get_meta("menu_screen", "title")) if Game.has_meta("menu_screen") else "title"
	if start in ["participants", "rider", "board", "track", "cup"]:
		# direct entry (evidence captures / tests): prepare a race-setup flow with the default slots
		flow_mode = Game.Mode.GRAND_PRIX if start == "cup" else Game.Mode.QUICK_RACE
		slots = [{"type": "human", "device": "kb"}, {"type": "ai", "device": ""}, {"type": "ai", "device": ""}, {"type": "ai", "device": ""}]
		picks = [{"rider": String(Save.profile().equipped.rider), "board": String(Save.profile().equipped.board)}]
		history.append("main")
	if Game.has_meta("menu_screen"):
		Game.remove_meta("menu_screen")
	if Save.last_error != "":
		show_toast(Save.last_error)
	go(start, false)

func t(k: String) -> String:
	return Game.t(k)

# ---------------------------------------------------------------- navigation
func go(name_: String, push: bool = true) -> void:
	if push and screen != "":
		history.append(screen)
	screen = name_
	_build()

func back() -> void:
	if _capture_action != "":
		return
	if history.is_empty():
		if screen != "title":
			go("title", false)
		return
	Audio.play("ui_back")
	screen = history.pop_back()
	if screen == equip_return:
		equip_return = ""
	# leaving a per-player pick screen walks back through players
	_build()

func _build() -> void:
	if stage.get_parent():
		stage.get_parent().remove_child(stage)
	for c in content.get_children():
		c.queue_free()
	_confirm = Callable()
	_shown = null
	var touch := TouchControls.enabled()
	footer.visible = not touch
	footer.text = "↑↓←→ / D-pad: %s    Enter / A: %s    Esc / B: %s" % (["navegar", "confirmar", "voltar"] if Game.lang() != "en" else ["navigate", "confirm", "back"])
	var ins := _safe_inset()
	var m := {"left": 44, "right": 44, "top": 30, "bottom": 58}
	if touch:   # phones: only the display's own safe area, every unit counts
		m = {"left": maxi(24, int(ins.x) + 8), "right": maxi(24, int(ins.x) + 8), "top": maxi(14, int(ins.y) + 6), "bottom": maxi(16, int(ins.y) + 14)}
	for side in m:
		content.add_theme_constant_override("margin_" + String(side), int(m[side]))
	if _back_btn:
		_back_btn.queue_free()
		_back_btn = null
	var focus: Control = call("_screen_" + screen)
	if focus:
		focus.grab_focus.call_deferred()
	if screen != "title":
		# always-visible back button (phones have no Esc / B; mouse users need one too), top-right inside the safe area
		_back_btn = MenuCard.make(t("back"), "", COL.plain, _back_size(), 26).with_glyph(UiShapes.G.BACK, 44)
		_back_btn.pressed.connect(back)
		_back_btn.focus_mode = Control.FOCUS_NONE   # keep d-pad/keyboard focus on the screen's own controls
		_back_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		_back_btn.offset_right = -float(m.right)
		_back_btn.offset_left = _back_btn.offset_right - _back_size().x
		_back_btn.offset_top = float(m.top)
		_back_btn.offset_bottom = _back_btn.offset_top + _back_size().y
		root.add_child(_back_btn)
	# short slide-in: the screen changes, it does not blink
	content.modulate.a = 0.0
	content.position.x = 46.0
	var tw := content.create_tween().set_parallel()
	tw.tween_property(content, "modulate:a", 1.0, 0.16)
	tw.tween_property(content, "position:x", 0.0, 0.22).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)

func _back_size() -> Vector2:
	return Vector2(214, 72) if TouchControls.enabled() else Vector2(178, 58)

func show_toast(msg: String, col: Color = UiKit.GOLD) -> void:
	toast.text = msg
	toast.add_theme_color_override("font_color", col)
	_toast_t = 2.4

func _process(delta: float) -> void:
	if _toast_t > 0.0:
		_toast_t -= delta
		toast.modulate.a = clampf(_toast_t * 2.0, 0.0, 1.0)

func _unhandled_input(e: InputEvent) -> void:
	if loading:
		return
	if screen == "title" and bool(Save.settings().get("lang_chosen", false)) and (e.is_action_pressed("ui_accept") or (e is InputEventJoypadButton and e.pressed and (e as InputEventJoypadButton).button_index == JOY_BUTTON_START)):
		Audio.play("ui_open")
		go("main")
		get_viewport().set_input_as_handled()
		return
	if e.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		back()

func _input(e: InputEvent) -> void:
	if screen == "participants" and e is InputEventJoypadButton and e.pressed and (e as InputEventJoypadButton).button_index == JOY_BUTTON_START:
		if _try_join("joy%d" % e.device):
			get_viewport().set_input_as_handled()
		return
	if _capture_action == "":
		return
	if e is InputEventKey and e.pressed and not e.echo:
		get_viewport().set_input_as_handled()
		var k := (e as InputEventKey).physical_keycode
		if k == KEY_ESCAPE:
			_capture_action = ""
			_build()
			return
		Inputs.remap(_capture_action, k)
		Save.settings().remaps = Inputs.current_key_map()
		Save.write()
		var a := _capture_action
		_capture_action = ""
		_build()
		show_toast("%s → %s" % [t(ACTION_LABEL.get(a, a)), OS.get_keycode_string(k)])

# ---------------------------------------------------------------- layout helpers
func _area() -> Vector2:
	## Room inside the margins, in interface units (a phone in landscape is much wider than 16:9).
	var vs := get_viewport().get_visible_rect().size
	return vs - Vector2(content.get_theme_constant("margin_left") + content.get_theme_constant("margin_right"),
		content.get_theme_constant("margin_top") + content.get_theme_constant("margin_bottom"))

func _page(title_text: String, chips: Array = []) -> HBoxContainer:
	## Header (title, chips, room for the back button) over a row that holds the screen's columns.
	var v := UiKit.vbox(14)
	content.add_child(v)
	var h := UiKit.hbox(16)
	h.custom_minimum_size = Vector2(0, _back_size().y)
	v.add_child(h)
	if title_text == "":   # main menu: the game's own name
		var logo := AtlasTexture.new()
		logo.atlas = load("res://assets/sprites/ui/logo.png")
		logo.region = Rect2(76, 36, 969, 365)   # without the transparent border
		var lt := UiKit.texture("", Vector2(_back_size().y * 969.0 / 365.0, _back_size().y))
		lt.texture = logo
		h.add_child(lt)
	else:
		var tl := UiKit.title(title_text)
		tl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(tl)
	h.add_child(UiKit.gap(true))
	for c in chips:
		h.add_child(c)
	var room := Control.new()
	room.custom_minimum_size = Vector2(_back_size().x + 8, 0)
	h.add_child(room)
	var body := UiKit.hbox(22)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(body)
	return body

func _scroll(parent: Control, w: float) -> VBoxContainer:
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(w + 22, 0)
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.follow_focus = true
	parent.add_child(sc)
	var mg := MarginContainer.new()   # room for the focus ring, which would be clipped at the scroll border
	for side in ["left", "right", "top", "bottom"]:
		mg.add_theme_constant_override("margin_" + side, 8)
	mg.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(mg)
	var left := UiKit.vbox(12)
	left.custom_minimum_size = Vector2(w, 0)
	mg.add_child(left)
	return left

func _side(parent: Control, w: float = 0.0, fill: bool = true) -> VBoxContainer:
	## Dark panel: keeps text readable over the bright 3D snow backdrop.
	var rp := UiKit.panel()
	rp.add_theme_stylebox_override("panel", _panel_box())
	if w > 0.0:
		rp.custom_minimum_size = Vector2(w, 0)
	else:
		rp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rp.size_flags_vertical = Control.SIZE_FILL if fill else Control.SIZE_SHRINK_BEGIN
	parent.add_child(rp)
	var right := UiKit.vbox(10)
	rp.add_child(right)
	return right

func _panel_box() -> StyleBoxFlat:
	var sb := UiKit.flat(Color(0.03, 0.07, 0.19, 0.86), 18, Color(0.5, 0.78, 1, 0.4), 2)
	sb.content_margin_left = 24; sb.content_margin_right = 24; sb.content_margin_top = 18; sb.content_margin_bottom = 18
	return sb

func _two_columns(title_text: String, left_w: float = 620.0) -> Array:
	var body := _page(title_text)
	return [_scroll(body, left_w), _side(body, 0.0, false)]

func _desc_panel(parent: Control, w: float = 480.0) -> Label:
	var l := UiKit.wrap("", 24, w)
	parent.add_child(l)
	return l

func _choice(b: Button, show_it: Callable, confirm: Callable) -> void:
	## A card with details. Focus shows them and accept confirms; on a touch screen the first tap only shows.
	b.focus_entered.connect(func():
		if b.is_queued_for_deletion():   # another screen was opened in the same frame
			return
		if _shown != b and not TouchControls.enabled():
			_show_choice(b, show_it, confirm)
		elif not is_instance_valid(_shown):
			_show_choice(b, show_it, confirm))
	b.pressed.connect(func():
		if TouchControls.enabled() and _shown != b:
			Audio.play("ui_move")
			_show_choice(b, show_it, confirm)
			return
		Audio.play("ui_ok")
		confirm.call())

func _show_choice(b: Button, show_it: Callable, confirm: Callable) -> void:
	if is_instance_valid(_shown) and _shown is MenuCard:   # (in this order: the card may be gone with its screen)
		(_shown as MenuCard).picked = false
	_shown = b
	if b is MenuCard:
		(b as MenuCard).picked = true
	_confirm = Callable() if b.disabled else confirm
	show_it.call()
	if _go_btn and is_instance_valid(_go_btn):
		_go_btn.disabled = b.disabled

var _go_btn: MenuCard

func _go_button(parent: Control, text: String, glyph: int = UiShapes.G.PLAY, col: Color = Color(0.2, 0.78, 0.35)) -> MenuCard:
	## Big button at the bottom of the details: does what the shown card does.
	_go_btn = MenuCard.make(text, "", col, Vector2(0, 86 if TouchControls.enabled() else 72), 34).with_glyph(glyph, 54)
	_go_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_go_btn.pressed.connect(func():
		if _confirm.is_valid():
			Audio.play("ui_ok")
			_confirm.call())
	parent.add_child(_go_btn)
	return _go_btn

func _name_of(d: Resource) -> String:
	return d.display_name if Game.lang() != "en" or not "display_name_en" in d else d.display_name_en

func _photo(id: StringName) -> Texture2D:
	## In-game picture of a course (tools/gen_postcards.sh); the drawn map stands in when there is none.
	var p := "res://assets/sprites/courses/%s.jpg" % id
	return load(p) if ResourceLoader.exists(p) else load(Registry.track(id).map_path)

# ---------------------------------------------------------------- title
func _screen_title() -> Control:
	var v := UiKit.vbox(26)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	content.add_child(v)
	var logo := UiKit.texture("res://assets/sprites/ui/logo.png", Vector2(760, 380))
	logo.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	v.add_child(logo)
	var s: Dictionary = Save.settings()
	var first_run := not bool(s.get("lang_chosen", false))
	var press := UiKit.label("Escolha o idioma  ·  Choose your language" if first_run
		else (t("tap_to_play") if TouchControls.enabled() else t("press_start")), 34, Color.WHITE, true)
	v.add_child(press)
	var tw := press.create_tween().set_loops()
	tw.tween_property(press, "modulate:a", 0.25, 0.8)
	tw.tween_property(press, "modulate:a", 1.0, 0.8)
	var b: Button = null
	if not first_run:
		b = UiKit.button(t("play"), func(): go("main"), 300)
		b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		v.add_child(b)
	# language picker: big on the very first launch (picking starts the game in that language), compact after
	var row := UiKit.hbox(16)
	row.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	v.add_child(row)
	var langs := [["pt", "PORTUGUÊS (BR)"], ["en", "ENGLISH"]]
	var first_btn: Button = null
	for l in langs:
		var code: String = l[0]
		var lb := UiKit.button(("✓ " if String(s.lang) == code and not first_run else "") + String(l[1]), func():
			s.lang = code
			s.lang_chosen = true
			Save.write()
			Audio.play("ui_open")
			if first_run:
				go("main")
			else:
				_build(), 300 if first_run else 240, 64 if first_run else 50)
		if not first_run and String(s.lang) != code:
			lb.modulate = Color(1, 1, 1, 0.7)
		row.add_child(lb)
		if first_btn == null or (first_run and code == _os_lang()):
			first_btn = lb
	footer.text = "v%s  ·  Godot %s" % [ProjectSettings.get_setting("application/config/version"), Engine.get_version_info().string]
	return first_btn if first_run else b

func _os_lang() -> String:
	return "pt" if OS.get_locale_language() == "pt" else "en"

# ---------------------------------------------------------------- main
func _screen_main() -> Control:
	var prof := Save.profile()
	var ms := Missions.state(prof)
	var rk := Missions.rank(int(ms.done), Game.lang())
	var body := _page("", [UiKit.chip(UiShapes.icon(UiShapes.G.STAR), String(rk.name), UiKit.ICE, UiKit.ICE), UiKit.credits_chip(Save.credits())])
	var area := _area()
	# --- modes
	var cw := clampf(area.x * 0.42, 600.0, 760.0)
	var left := UiKit.vbox(12)
	left.custom_minimum_size = Vector2(cw, 0)
	body.add_child(left)
	var half := (cw - 12.0) * 0.5
	var h := clampf((area.y - _back_size().y - 14.0 - 12.0 * 4.0 - 76.0 - 176.0) / 3.0, 96.0, 160.0)
	var gp := _next_cup()
	var gp_sub: String = (t("next_cup") % [_name_of_cup(gp), _name_of(Registry.track(Registry.CUPS[gp].tracks[0]))]) if gp >= 0 else t("gp_done")
	var first := MenuCard.make(t("grand_prix"), gp_sub, COL.gp, Vector2(cw, 176), 40).with_glyph(UiShapes.G.TROPHY, 104)
	first.pressed.connect(func(): Audio.play("ui_ok"); _begin(Game.Mode.GRAND_PRIX))
	var medals := UiKit.hbox(4)
	medals.alignment = BoxContainer.ALIGNMENT_END
	for c in Registry.CUPS:
		var md := UiKit.medal_icon(Save.medal(String(c.id)), 40) if Save.medal(String(c.id)) > 0 else UiKit.glyph(UiShapes.G.TROPHY, 30, Color(1, 1, 1, 0.25))
		medals.add_child(md)
	first.add_child(medals)
	medals.mouse_filter = Control.MOUSE_FILTER_IGNORE
	medals.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	medals.offset_left = -200; medals.offset_right = -18; medals.offset_top = 14; medals.offset_bottom = 54
	left.add_child(first)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	left.add_child(grid)
	var cards: Array = []
	for e in [["quick_race", "quick_short", COL.quick, UiShapes.G.FLAG, func(): _begin(Game.Mode.QUICK_RACE)],
			["local_mp", "local_short", COL.local, UiShapes.G.PEOPLE, func(): _begin_multiplayer()],
			["time_trial", "tt_short", COL.tt, UiShapes.G.CLOCK, func(): _begin(Game.Mode.TIME_TRIAL)],
			["tricks_card", "trick_short", COL.trick, UiShapes.G.STAR, func(): _begin(Game.Mode.TRICK_ATTACK)],
			["skill_game", "skill_short", COL.skill, UiShapes.G.TARGET, func(): go("challenges")],
			["garage", "garage_desc", COL.garage, UiShapes.G.BOARD, func(): go("garage")]]:
		var b := MenuCard.make(t(e[0]), t(e[1]), e[2], Vector2(half, h), 27).with_glyph(e[3], 62)
		var cb: Callable = e[4]
		b.pressed.connect(func(): Audio.play("ui_ok"); cb.call())
		grid.add_child(b)
		cards.append(b)
	var low := UiKit.hbox(12)
	left.add_child(low)
	var small := [["profile", UiShapes.G.PERSON, func(): go("profile")], ["options", UiShapes.G.GEAR, func(): go("options")]]
	if not (OS.has_feature("web") or OS.has_feature("mobile")):   # a browser tab or a phone app is closed by the system
		small.append(["quit", UiShapes.G.BACK, func(): get_tree().quit()])
	for e in small:
		var b := MenuCard.make(t(e[0]), "", COL.plain, Vector2((cw - 12.0 * (small.size() - 1)) / small.size(), 76), 26).with_glyph(e[1], 46)
		var cb: Callable = e[2]
		b.pressed.connect(func(): Audio.play("ui_ok"); cb.call())
		low.add_child(b)
	# --- the player's rider
	var mid := UiKit.vbox(6)
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(mid)
	stage.custom_minimum_size = Vector2(240, 300)
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	mid.add_child(stage)
	var rd := Registry.rider(StringName(prof.equipped.rider))
	var bd := Registry.board(StringName(prof.equipped.board))
	stage.show_rider(rd, bd)
	var swap := MenuCard.make(rd.display_name, "%s  ·  %s" % [bd.display_name, t("swap")], rd.color, Vector2(240, 96), 32).with_icon(load(rd.portrait_path), 80)
	swap.pressed.connect(func(): Audio.play("ui_ok"); _change_rider())
	mid.add_child(swap)
	UiKit.link([[first], cards.slice(0, 2), cards.slice(2, 4), cards.slice(4, 6), low.get_children()])
	for b in [first, cards[1], cards[3], cards[5], low.get_child(-1)]:
		(b as Control).focus_neighbor_right = (b as Control).get_path_to(swap)
	swap.focus_neighbor_left = swap.get_path_to(cards[5])
	# --- missions
	var right := _side(body, clampf(area.x * 0.27, 390.0, 480.0), false)
	_missions_box(right, ms, rk, clampf(area.x * 0.27, 390.0, 480.0) - 48.0)
	return first

func _missions_box(parent: Control, ms: Dictionary, rk: Dictionary, w: float) -> void:
	var hd := UiKit.hbox(10)
	parent.add_child(hd)
	hd.add_child(UiKit.label(t("missions"), 32, UiKit.GOLD, true))
	hd.add_child(UiKit.gap(true))
	hd.add_child(UiKit.label(String(rk.name), 26, UiKit.ICE, true))
	var from := int(rk.from); var to := int(rk.to)
	var pr := UiKit.hbox(10)
	parent.add_child(pr)
	var pb := UiKit.bar(int(ms.done) - from if not rk.last else 1, maxi(1, to - from), Vector2(80, 16), UiKit.GOLD)
	pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	pr.add_child(pb)
	pr.add_child(UiKit.label(t("rank_max") if rk.last else "%d/%d" % [int(ms.done) - from, to - from], 20, Color(0.8, 0.9, 1)))
	if not rk.last:
		parent.add_child(UiKit.wrap(t("rank_next") % [to - int(ms.done), String(Missions.rank(to, Game.lang()).name)], 20, w, Color(0.75, 0.86, 1)))
	for a in ms.active:
		parent.add_child(MissionRow.make(int(a.i), int(a.have), w))

func _next_cup() -> int:
	## First open cup still without a gold medal (-1: all gold).
	for i in Registry.CUPS.size():
		if i < int(Save.profile().cups_unlocked) and Save.medal(String(Registry.CUPS[i].id)) < 3:
			return i
	return -1

func _name_of_cup(i: int) -> String:
	return Registry.CUPS[i].name if Game.lang() != "en" else Registry.CUPS[i].name_en

func _equipped_pick() -> Dictionary:
	return {"rider": String(Save.profile().equipped.rider), "board": String(Save.profile().equipped.board)}

func _change_rider() -> void:
	## Rider + board picker opened from the main menu or from a course screen; comes back where it started.
	equip_return = screen
	slots = [{"type": "human", "device": "touch" if TouchControls.enabled() else "kb"}]
	pick_index = 0
	picks = [_equipped_pick()]
	go("rider")

func _begin(mode: int) -> void:
	flow_mode = mode
	slots.clear()
	slots.append({"type": "human", "device": "touch" if TouchControls.enabled() else "kb"})
	for i in 3:
		slots.append({"type": "ai" if mode in [Game.Mode.GRAND_PRIX, Game.Mode.QUICK_RACE] else "empty", "device": ""})
	if TouchControls.enabled():   # phone: straight to the course with the rider shown on the main menu
		pick_index = 0
		picks = [_equipped_pick()]
		_after_picks()
	elif mode in [Game.Mode.GRAND_PRIX, Game.Mode.QUICK_RACE]:
		go("participants")
	else:
		_start_picks()

func _begin_multiplayer() -> void:
	## Local multiplayer: two humans pre-seated (pads first, otherwise the two keyboard halves), CPUs fill the rest.
	flow_mode = Game.Mode.QUICK_RACE
	var pads := Input.get_connected_joypads()
	var d1 := "joy%d" % pads[0] if pads.size() >= 2 else ("touch" if TouchControls.enabled() else "kb_left")
	var d2 := ("joy%d" % pads[1]) if pads.size() >= 2 else ("joy%d" % pads[0] if pads.size() == 1 else "kb_right")
	slots = [{"type": "human", "device": d1}, {"type": "human", "device": d2}, {"type": "ai", "device": ""}, {"type": "ai", "device": ""}]
	go("participants")

const PLAYER_COLORS := [Color(1, 0.5, 0.4), Color(0.4, 0.75, 1), Color(0.5, 1, 0.55), Color(1, 0.85, 0.3)]

func _try_join(device: String) -> bool:
	## "Press A / Start to join": a free pad takes the first CPU/empty slot as a new human player.
	for s in slots:
		if s.type == "human" and String(s.device) == device:
			return false
	for i in range(1, 4):
		if slots[i].type != "human":
			slots[i] = {"type": "human", "device": device}
			Audio.play("unlock", -4.0)
			show_toast(t("player_joined") % [i + 1, _device_label(device)])
			_build()
			return true
	return false

# ---------------------------------------------------------------- participants (4 slots + device)
func _device_options() -> PackedStringArray:
	var out := PackedStringArray(["touch", "kb", "kb_left", "kb_right"]) if TouchControls.enabled() else PackedStringArray(["kb", "kb_left", "kb_right"])
	for j in Input.get_connected_joypads():
		out.append("joy%d" % j)
	for j in 4:
		if not ("joy%d" % j) in out:
			out.append("joy%d" % j)
	return out

func _device_label(d: String) -> String:
	if d.begins_with("joy"):
		var j := int(d.substr(3))
		var nm := Input.get_joy_name(j) if j in Input.get_connected_joypads() else ("—" if Game.lang() != "en" else "not connected")
		return "%s %d (%s)" % [t("joy"), j + 1, nm]
	return t(d)

func _screen_participants() -> Control:
	var cols := _two_columns(t("participants"), 920)
	var left: VBoxContainer = cols[0]
	var devs := _device_options()
	var dev_labels := PackedStringArray()
	for d in devs:
		dev_labels.append(_device_label(d))
	var first: Control
	for i in 4:
		var row := UiKit.hbox(14)
		left.add_child(row)
		var tag := UiKit.label("%s %d" % [t("slot"), i + 1], 28, PLAYER_COLORS[i], true)
		tag.custom_minimum_size = Vector2(130, 0)
		row.add_child(tag)
		var types := PackedStringArray([t("human"), t("cpu"), t("empty")]) if i > 0 else PackedStringArray([t("human")])
		var ty := Cycler.new().setup("", types, ["human", "ai", "empty"].find(String(slots[i].type)), 300)
		row.add_child(ty)
		var dv := Cycler.new().setup(t("device"), dev_labels, maxi(0, devs.find(String(slots[i].device))), 460)
		dv.set_enabled(slots[i].type == "human")
		row.add_child(dv)
		var idx := i
		ty.changed.connect(func(k):
			slots[idx].type = ["human", "ai", "empty"][k]
			if slots[idx].type == "human" and String(slots[idx].device) == "":
				slots[idx].device = _free_device(devs)
				dv.set_index(devs.find(String(slots[idx].device)))
			dv.set_enabled(slots[idx].type == "human"))
		dv.changed.connect(func(k): slots[idx].device = devs[k])
		if first == null:
			first = ty
	var cont := UiKit.button(t("continue_btn"), _participants_done, 420)
	left.add_child(cont)
	var info := _desc_panel(cols[1], 400)
	info.text = ("Aperte START num gamepad livre para entrar como novo jogador.\nVagas CPU são preenchidas pela IA (mesma física). Vagas vazias ficam fora da corrida.\nCada jogador humano precisa de um controle diferente. Com 2 jogadores a tela é dividida na horizontal; com 3–4, em grade." if Game.lang() != "en"
		else "Press START on a free gamepad to join as a new player.\nCPU slots are driven by the AI (same physics). Empty slots sit out.\nEach human needs a different device. 2 players split horizontally; 3–4 use a grid.")
	return first

func _free_device(devs: PackedStringArray) -> String:
	for d in devs:
		var used := false
		for s in slots:
			if s.type == "human" and String(s.device) == d:
				used = true
		if not used:
			return d
	return "kb"

func _participants_done() -> void:
	var seen := {}
	for s in slots:
		if s.type == "human":
			if seen.has(s.device):
				show_toast(t("device_conflict"), Color(1, 0.5, 0.4))
				Audio.play("buy_fail")
				return
			seen[s.device] = true
	# "kb" (whole keyboard) cannot be shared with the split keyboard halves
	if seen.has("kb") and (seen.has("kb_left") or seen.has("kb_right")):
		show_toast(t("device_conflict"), Color(1, 0.5, 0.4))
		Audio.play("buy_fail")
		return
	_start_picks()

func _humans() -> Array:
	return slots.filter(func(s): return s.type == "human")

func _start_picks() -> void:
	pick_index = 0
	picks.clear()
	for h in _humans():
		var eq: Dictionary = Save.profile().equipped
		picks.append({"rider": String(eq.rider) if picks.is_empty() else "", "board": String(eq.board) if picks.is_empty() else "starter"})
	go("rider")

# ---------------------------------------------------------------- rider select
func _rider_taken(id: String) -> bool:
	for i in pick_index:
		if picks[i].rider == id:
			return true
	return false

func _screen_rider() -> Control:
	var area := _area()
	var body := _page(t("choose_rider_p") % (pick_index + 1) if picks.size() > 1 else t("select_rider"), [UiKit.credits_chip(Save.credits())])
	var ch := clampf((area.y - _back_size().y - 14.0 - 2.0 * 12.0) / 3.0, 180.0, 240.0)
	var cw := ch * 0.86
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	body.add_child(grid)
	stage.custom_minimum_size = Vector2(260, 300)
	stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(stage)
	var iw := clampf(area.x * 0.31, 440.0, 540.0)
	var right := _side(body, iw)
	var name_l := UiKit.label("", 46, Color.WHITE, true)
	right.add_child(name_l)
	var tag_l := UiKit.wrap("", 23, iw - 48.0)
	right.add_child(tag_l)
	var stats := UiKit.vbox(6)
	right.add_child(stats)
	var sig := UiKit.vbox(2)
	right.add_child(sig)
	right.add_child(UiKit.gap())
	_go_button(right, t("choose"), UiShapes.G.CHECK)
	var focus: Control
	for rid in Registry.RIDER_IDS:
		var def := Registry.rider(rid)
		var owned := Save.has_rider(String(rid))
		var secret := rid == &"kaito" and not owned
		var b := MenuCard.make("???" if secret else def.display_name, "", def.color, Vector2(cw, ch), 25)
		b.with_picture(null if secret else load(def.portrait_path), 46.0)
		b.alignment = HORIZONTAL_ALIGNMENT_CENTER
		var back_ := ColorRect.new()   # the rider's own colour behind the portrait
		back_.color = def.color.darkened(0.35 if owned else 0.7)
		back_.show_behind_parent = true
		back_.mouse_filter = Control.MOUSE_FILTER_IGNORE
		back_.set_anchors_preset(Control.PRESET_FULL_RECT)
		back_.offset_left = 5; back_.offset_right = -5; back_.offset_top = 5; back_.offset_bottom = -5
		b.add_child(back_)
		b.move_child(back_, 0)
		(b.get_node("Picture") as TextureRect).offset_bottom = -44
		if secret:
			var q := UiKit.label("?", 96, Color(1, 1, 1, 0.5), true)
			q.set_anchors_preset(Control.PRESET_FULL_RECT)
			q.offset_bottom = -40
			q.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			q.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			q.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(q)
		b.locked(not owned)
		if owned and _rider_taken(String(rid)):
			b.disabled = true
		var d := def
		_choice(b, func():
			stage.show_rider(d, Registry.board(StringName(picks[pick_index].board if picks[pick_index].board != "" else "starter")), secret)
			name_l.text = "???" if secret else d.display_name
			name_l.add_theme_color_override("font_color", Color.WHITE if secret else d.color.lightened(0.55))
			tag_l.text = (t("secret") if secret else (d.tagline_pt if Game.lang() != "en" else d.tagline_en)) + ("" if owned else "\n%s — %s" % [t("locked"), _unlock_text(d.unlock)])
			_clear(stats); _clear(sig)
			for st in [["speed", d.speed], ["control", d.control], ["jump", d.jump], ["accel", d.accel], ["resist", d.resist]]:
				stats.add_child(UiKit.pips(t(st[0]), 0 if secret else int(st[1]), 5, d.color.lightened(0.15)))
			if not secret:
				var so := SignatureTricks.of(String(d.id))
				sig.add_child(UiKit.label("%s: %s" % [t("signature"), SignatureTricks.label(String(d.id), Game.lang())], 23, UiKit.GOLD))
				sig.add_child(UiKit.wrap(t("signature_touch") if TouchControls.enabled() else t("signature_hint"), 20, iw - 48.0, Color(0.78, 0.88, 1)))
				sig.add_child(UiKit.label("%d %s" % [int(so.points), t("points").to_lower()], 20, Color(0.78, 0.88, 1))),
			func():
				picks[pick_index].rider = String(d.id)
				stage.confirm()
				Audio.play("unlock", -4.0)
				_lock_input(1.1, func(): go("board")))
		grid.add_child(b)
		if String(rid) == picks[pick_index].rider or (focus == null and owned and not b.disabled):
			focus = b
	UiKit.link_grid(grid)
	return focus

func _clear(box: Control) -> void:
	for c in box.get_children():
		c.queue_free()

func _unlock_text(u: String) -> String:
	if u == "start":
		return ""
	var parts := u.split(":")
	var cup := int(parts[0].substr(3)) - 1
	var cname: String = Registry.CUPS[cup].name if Game.lang() != "en" else Registry.CUPS[cup].name_en
	var medal := t("medal_" + parts[1])
	return "%s: %s — %s" % [t("requirement"), cname, medal]

func _lock_input(sec: float, then: Callable) -> void:
	## Lets the confirm animation play; blocks input so the choice cannot be confirmed twice.
	var blocker := Control.new()
	blocker.set_anchors_preset(Control.PRESET_FULL_RECT)
	blocker.mouse_filter = Control.MOUSE_FILTER_STOP
	root.add_child(blocker)
	blocker.focus_mode = Control.FOCUS_ALL
	blocker.grab_focus()
	get_tree().create_timer(sec).timeout.connect(func():
		blocker.queue_free()
		then.call())

# ---------------------------------------------------------------- board select
func _board_card(bd: BoardDefinition, sub: String, sz: Vector2) -> MenuCard:
	var tint: Color = {"speed": COL.quick, "carving": COL.tt, "freestyle": COL.trick}.get(bd.category, COL.local)
	return MenuCard.make(bd.display_name, sub, tint, sz, 26).with_icon(load("res://assets/sprites/boards/board_%s.png" % bd.id), sz.y - 16.0)

func _screen_board() -> Control:
	var area := _area()
	var body := _page(t("choose_board_p") % (pick_index + 1) if picks.size() > 1 else t("select_board"), [UiKit.credits_chip(Save.credits())])
	var lw := clampf(area.x * 0.32, 440.0, 560.0)
	var left := _scroll(body, lw)
	stage.custom_minimum_size = Vector2(260, 300)
	stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(stage)
	var iw := clampf(area.x * 0.33, 480.0, 580.0)
	var right := _side(body, iw)
	var info := UiKit.label("", 40, Color.WHITE, true)
	right.add_child(info)
	var desc := UiKit.wrap("", 23, iw - 48.0)
	right.add_child(desc)
	var stats := UiKit.vbox(8)
	right.add_child(stats)
	right.add_child(UiKit.gap())
	_go_button(right, t("choose"), UiShapes.G.CHECK)
	var focus: Control
	var rdef := Registry.rider(StringName(picks[pick_index].rider))
	for bid in Registry.BOARD_IDS:
		if not Save.has_board(String(bid)):
			continue
		var bd := Registry.board(bid)
		var lv := Save.board_level(String(bid))
		var b := _board_card(bd, t(bd.category) + ("  ·  %s %d" % [t("upgrade_level"), lv] if lv > 0 else ""), Vector2(lw, 112))
		_choice(b, func():
			stage.show_board(bd)
			info.text = bd.display_name
			desc.text = bd.description_pt if Game.lang() != "en" else bd.description_en
			_fill_board_stats(stats, bd, null, Save.board_level(String(bd.id))),
			func():
				picks[pick_index].board = String(bd.id)
				stage.show_rider(rdef, bd)
				stage.confirm()
				_lock_input(0.8, _after_board))
		left.add_child(b)
		if String(bid) == picks[pick_index].board or focus == null:
			focus = b
	var more := MenuCard.make(t("more_boards"), "", COL.garage, Vector2(lw, 76), 24).with_glyph(UiShapes.G.BOARD, 48)
	more.pressed.connect(func(): Audio.play("ui_ok"); go("garage"))
	left.add_child(more)
	return focus

func _fill_board_stats(box: VBoxContainer, bd: BoardDefinition, cmp: BoardDefinition, level: int = 0) -> void:
	for c in box.get_children():
		c.queue_free()
	var bm := bd.mods(level)
	var cm := cmp.mods(Save.board_level(String(cmp.id))) if cmp else {}
	if level > 0:
		box.add_child(UiKit.label("%s %d/%d" % [t("upgrade_level"), level, BoardDefinition.MAX_LEVEL], 22, UiKit.GOLD))
	for st in [["speed", "speed"], ["control", "control"], ["jump", "jump"], ["accel", "accel"], ["spin", "spin"]]:
		var v := float(bm[st[1]])
		var row := UiKit.stat_bar(t(st[0]), (v + 0.12) * 100.0, 24.0, Color(0.45, 1, 0.6) if v > 0.001 else (Color(1, 0.5, 0.4) if v < -0.001 else UiKit.ICE), 260)
		var pct := UiKit.label("%+d%%" % roundi(v * 100.0), 20)
		row.add_child(pct)
		if cmp:
			var dv := v - float(cm[st[1]])
			var dl := UiKit.label(("▲ %+d" % roundi(dv * 100)) if dv > 0.001 else (("▼ %+d" % roundi(dv * 100)) if dv < -0.001 else "="), 20,
				Color(0.45, 1, 0.6) if dv > 0.001 else (Color(1, 0.5, 0.4) if dv < -0.001 else Color(0.8, 0.85, 0.9)))
			row.add_child(dl)
		box.add_child(row)

func _after_board() -> void:
	if pick_index == 0:
		Save.profile().equipped = {"rider": picks[0].rider, "board": picks[0].board}
		Save.write()
	if equip_return != "":   # only changing the main menu's rider
		while not history.is_empty() and history.back() != equip_return:
			history.pop_back()
		history.pop_back()
		var to := equip_return
		equip_return = ""
		go(to, false)
		return
	if pick_index < picks.size() - 1:
		pick_index += 1
		history.append("rider")   # back from next player's rider returns to previous board screen
		screen = "rider"
		_build()
		return
	_after_picks()

func _after_picks() -> void:
	match flow_mode:
		Game.Mode.GRAND_PRIX:
			go("cup")
		Game.Mode.TRICK_ATTACK:
			Game.track_id = &"parque_manobras"
			_launch()
		_:
			go("track")

func _rider_chip() -> Array:
	## Phones skip the rider screens: the course screens show who is riding and lead to the picker.
	if not TouchControls.enabled() or picks.is_empty():
		return []
	picks[0] = _equipped_pick()
	var rd := Registry.rider(StringName(picks[0].rider))
	var b := MenuCard.make(rd.display_name, t("swap"), rd.color, Vector2(250, _back_size().y), 24).with_icon(load(rd.portrait_path), 60)
	b.pressed.connect(func(): Audio.play("ui_ok"); _change_rider())
	return [b]

# ---------------------------------------------------------------- course select
func _track_unlocked(id: StringName) -> bool:
	if id in Registry.EXTRA_TRACK_IDS:
		return true
	var cup := Registry.cup_of(id)
	return cup < int(Save.profile().cups_unlocked)

func _screen_track() -> Control:
	var area := _area()
	var body := _page(t("select_track"), _rider_chip())
	var iw := clampf(area.x * 0.36, 520.0, 660.0)
	var lw := area.x - iw - 22.0 - 22.0 - 16.0
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	_scroll(body, lw).add_child(grid)
	var cw := (lw - 24.0) / 3.0
	var ch := maxf(170.0, (area.y - _back_size().y - 14.0 - 16.0 - 24.0) / 3.0)
	var right := _side(body, iw)
	var nm := UiKit.label("", 38, Color.WHITE, true)
	right.add_child(nm)
	var facts := UiKit.hbox(12)
	right.add_child(facts)
	var map := UiKit.texture("", Vector2(iw - 48.0, clampf(area.y * 0.26, 170.0, 250.0)))
	right.add_child(map)
	var desc := UiKit.wrap("", 22, iw - 48.0)
	right.add_child(desc)
	right.add_child(UiKit.gap())
	if flow_mode == Game.Mode.QUICK_RACE:
		var lap_opts := PackedStringArray([t("course_default")])
		for n in range(1, 10):
			lap_opts.append(str(n))
		var opts := UiKit.vbox(8)
		right.add_child(opts)
		var lc := Cycler.new().setup(t("laps"), lap_opts, int(quick.laps), iw - 48.0)
		lc.changed.connect(func(k): quick.laps = k)
		opts.add_child(lc)
		opts.add_child(_difficulty_cycler(iw - 48.0))
		var ic := Cycler.new().setup(t("items"), PackedStringArray([t("on"), t("off")]), 0 if quick.items else 1, iw - 48.0)
		ic.changed.connect(func(k): quick.items = k == 0)
		opts.add_child(ic)
	_go_button(right, t("race_now"), UiShapes.G.FLAG)
	var focus: Control
	var ids: Array = Registry.TRACK_IDS.duplicate()
	if flow_mode in [Game.Mode.QUICK_RACE, Game.Mode.TIME_TRIAL, Game.Mode.SKILL_LANDING, Game.Mode.SKILL_COINS]:
		ids += Registry.EXTRA_TRACK_IDS
	for tid in ids:
		var td := Registry.track(tid)
		var ok := _track_unlocked(tid)
		var b := MenuCard.make(_name_of(td), "", _track_color(tid), Vector2(cw, ch), 24).with_picture(_photo(tid), 48.0)
		b.locked(not ok)
		_choice(b, func():
			map.texture = load(td.map_path) if ResourceLoader.exists(td.map_path) else null
			nm.text = _name_of(td)
			_clear(facts)
			facts.add_child(UiKit.chip(UiShapes.icon(UiShapes.G.FLAG), "%d × %d m" % [td.default_laps, int(td.length_m)], UiKit.ICE))
			var bt := _best_time(String(tid))
			if bt > 0.0:
				facts.add_child(UiKit.chip(UiShapes.icon(UiShapes.G.CLOCK), UiKit.fmt_time(bt), UiKit.GOLD))
			desc.text = (td.description_pt if Game.lang() != "en" else td.description_en) + ("" if ok else "\n%s — %s" % [t("locked"), t("cup_locked")]),
			func():
				Game.track_id = td.id
				_launch())
		grid.add_child(b)
		if focus == null and ok:
			focus = b
	UiKit.link_grid(grid)
	return focus

func _difficulty_cycler(w: float) -> Cycler:
	var dc := Cycler.new().setup(t("difficulty"), PackedStringArray([t("easy"), t("normal"), t("expert")]), int(quick.difficulty), w)
	dc.changed.connect(func(k):
		quick.difficulty = k
		Save.settings()["difficulty"] = k   # remembered between sessions
		Save.write())
	return dc

func _best_time(tid: String) -> float:
	## Time trial record: with the board in use when racing the clock, otherwise the best of any board.
	if flow_mode == Game.Mode.TIME_TRIAL and picks.size() > 0:
		return Save.record(tid, String(picks[0].board))
	var best := 0.0
	for b in Save.data.records.get(tid, {}):
		var v := float(Save.data.records[tid][b])
		if best <= 0.0 or v < best:
			best = v
	return best

func _track_color(tid: StringName) -> Color:
	var c := Registry.cup_of(tid)
	return [COL.local, COL.quick, COL.tt, COL.gp][c] if c >= 0 else COL.trick

# ---------------------------------------------------------------- cup select
func _screen_cup() -> Control:
	var area := _area()
	var body := _page(t("select_cup"), _rider_chip())
	var iw := clampf(area.x * 0.34, 480.0, 600.0)
	var lw := area.x - iw - 22.0
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 14)
	grid.custom_minimum_size = Vector2(lw, 0)
	body.add_child(grid)
	var cw := (lw - 14.0) * 0.5
	var ch := (area.y - _back_size().y - 14.0 - 14.0) * 0.5
	var right := _side(body, iw)
	var nm := UiKit.label("", 42, Color.WHITE, true)
	right.add_child(nm)
	var med := UiKit.hbox(12)
	right.add_child(med)
	var desc := UiKit.wrap("", 24, iw - 48.0)
	right.add_child(desc)
	var prizes := UiKit.vbox(6)
	right.add_child(prizes)
	right.add_child(UiKit.gap())
	right.add_child(_difficulty_cycler(iw - 48.0))
	_go_button(right, t("start"), UiShapes.G.TROPHY)
	var focus: Control
	var want := maxi(0, _next_cup())
	for i in Registry.CUPS.size():
		var cup: Dictionary = Registry.CUPS[i]
		var ok := i < int(Save.profile().cups_unlocked)
		var md := Save.medal(String(cup.id))
		var b := MenuCard.make(_name_of_cup(i), "", _track_color(cup.tracks[0]), Vector2(cw, ch), 32).with_picture(_photo(cup.tracks[0]), 62.0)
		var p1 := b.get_node("Picture") as TextureRect   # the cup's two courses side by side
		var p2 := p1.duplicate() as TextureRect
		p2.texture = _photo(cup.tracks[1])
		b.add_child(p2)
		b.move_child(p2, 1)
		p1.anchor_right = 0.5; p1.offset_right = -3
		p2.anchor_left = 0.5; p2.offset_left = 3
		b.locked(not ok)
		if not ok:
			p2.modulate = p1.modulate
		elif md > 0:
			b.with_corner(UiKit.medal_icon(md, 76), 76)
		_choice(b, func():
			nm.text = _name_of_cup(i)
			_clear(med)
			med.add_child(UiKit.medal_icon(md, 56) if md > 0 else UiKit.glyph(UiShapes.G.TROPHY, 44, Color(1, 1, 1, 0.4)))
			med.add_child(UiKit.label(t(["no_medal", "medal_bronze", "medal_silver", "medal_gold"][md]), 28, UiKit.GOLD if md > 0 else Color(0.8, 0.88, 1), true))
			desc.text = "1.  %s\n2.  %s\n%s%s" % [_name_of(Registry.track(cup.tracks[0])), _name_of(Registry.track(cup.tracks[1])), t("cup_points"),
				"" if ok else "\n%s — %s" % [t("locked"), t("cup_locked")]]
			_clear(prizes)
			_cup_prizes(prizes, i),
			func(): _launch_cup(i))
		grid.add_child(b)
		if ok and (focus == null or i == want):
			focus = b
	UiKit.link_grid(grid)
	return focus

func _cup_prizes(box: Control, i: int) -> void:
	## Riders and boards still locked behind this cup's medals.
	var id := String(Registry.CUPS[i].id)
	var list: Array = []
	for rid in Registry.RIDER_IDS:
		var r := Registry.rider(rid)
		if String(r.unlock).begins_with(id + ":") and not Save.has_rider(String(rid)):
			list.append([String(r.unlock).get_slice(":", 1), load(r.portrait_path), "???" if rid == &"kaito" else r.display_name, rid == &"kaito"])
	for bid in Registry.BOARD_IDS:
		var bd := Registry.board(bid)
		if String(bd.unlock).begins_with(id + ":") and not Save.board_unlocked(String(bid)):
			list.append([String(bd.unlock).get_slice(":", 1), load("res://assets/sprites/boards/board_%s.png" % bid), bd.display_name, false])
	if list.is_empty():
		return
	box.add_child(UiKit.label(t("prizes"), 24, UiKit.GOLD, true))
	for e in list:
		var row := UiKit.hbox(10)
		row.add_child(UiKit.medal_icon(["", "bronze", "silver", "gold"].find(String(e[0])), 34))
		var pic := UiKit.texture("", Vector2(44, 44))
		pic.texture = e[1]
		if e[3]:
			pic.modulate = Color(0.05, 0.07, 0.15)
		row.add_child(pic)
		row.add_child(UiKit.label(String(e[2]), 23))
		box.add_child(row)

# ---------------------------------------------------------------- challenges
func _screen_challenges() -> Control:
	var area := _area()
	var body := _page(t("select_challenge"), _rider_chip() if not picks.is_empty() else [])
	var iw := clampf(area.x * 0.36, 480.0, 640.0)
	var lw := area.x - iw - 22.0 - 22.0 - 16.0
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	_scroll(body, lw).add_child(grid)
	var right := _side(body, iw)
	var nm := UiKit.label("", 38, Color.WHITE, true)
	right.add_child(nm)
	var desc := UiKit.wrap("", 25, iw - 48.0)
	right.add_child(desc)
	var goals := UiKit.vbox(8)
	right.add_child(goals)
	right.add_child(UiKit.gap())
	_go_button(right, t("play"), UiShapes.G.PLAY)
	var first: Control
	for e in [["trick_attack", "trick_desc", Game.Mode.TRICK_ATTACK, "trick", UiShapes.G.STAR, COL.trick, "points"],
			["targets", "targets_desc", Game.Mode.SKILL_TARGETS, "targets", UiShapes.G.TARGET, COL.quick, "targets_hit"],
			["snowmen", "snowmen_desc", Game.Mode.SKILL_SNOWMEN, "snowmen", UiShapes.G.BURST, COL.local, "snowmen_hit"],
			["flake_hunt", "flake_hunt_desc", Game.Mode.SKILL_FLAKES, "flakes", UiShapes.G.STAR, COL.gp, "golden_flakes"],
			["coin_rush", "coins_desc", Game.Mode.SKILL_COINS, "coins", UiShapes.G.COIN, COL.gp, "coins"],
			["slalom", "slalom_desc", Game.Mode.SKILL_SLALOM, "slalom_missed", UiShapes.G.FLAG, COL.tt, "missed_gates"],
			["landing", "landing_desc", Game.Mode.SKILL_LANDING, "landing", UiShapes.G.CHECK, COL.skill, "landing"]]:
		var th: Array = Game.SKILL_THRESHOLDS[e[3]]
		var md := 0
		for k in (Save.profile().skill_medals as Dictionary):   # best medal of this challenge on any course
			if String(k).get_slice(":", 0) == String(e[3]):
				md = maxi(md, int(Save.profile().skill_medals[k]))
		var b := MenuCard.make(t(e[0]), t("medal_" + ["", "bronze", "silver", "gold"][md]) if md > 0 else t("no_medal"), e[5], Vector2((lw - 12.0) * 0.5, 126), 27).with_glyph(e[4], 68)
		if md > 0:
			b.with_corner(UiKit.medal_icon(md, 52), 52)
		_choice(b, func():
			nm.text = t(e[0])
			desc.text = t(e[1])
			_clear(goals)
			for m in 3:
				var row := UiKit.hbox(12)
				row.add_child(UiKit.medal_icon(m + 1, 44))
				row.add_child(UiKit.label(("%s: %s %d" % [t(e[6]), t("up_to"), int(th[m])]) if e[3] == "slalom_missed" else "%s: %d" % [t(e[6]), int(th[m])], 25, UiKit.GOLD if md > m else Color.WHITE))
				if md > m:
					row.add_child(UiKit.glyph(UiShapes.G.CHECK, 30, UiKit.GREEN))
				goals.add_child(row),
			func(): _begin(int(e[2])))
		grid.add_child(b)
		if first == null:
			first = b
	UiKit.link_grid(grid)
	return first

# ---------------------------------------------------------------- launch (with real loading progress)
func _launch_cup(i: int) -> void:
	Game.difficulty = int(quick.difficulty)
	Game.items_enabled = true
	_set_participants()
	Game.mode = Game.Mode.GRAND_PRIX
	Game.cup_index = i
	Game.cup_race = 0
	Game.cup_points.clear()
	Game.cup_credits_earned = 0
	Game.track_id = Registry.CUPS[i].tracks[0]
	Game.laps = Registry.track(Game.track_id).default_laps
	_load_then(Game.goto_race)

func _launch() -> void:
	Game.mode = flow_mode
	Game.laps = int(quick.laps) if flow_mode == Game.Mode.QUICK_RACE and int(quick.laps) > 0 else Registry.track(Game.track_id).default_laps
	Game.difficulty = int(quick.difficulty)
	Game.items_enabled = bool(quick.items)
	Game.seed_value = int(Time.get_ticks_usec() % 100000)
	_set_participants()
	_load_then(Game.goto_race)

func _set_participants() -> void:
	var humans: Array = []
	var hi := 0
	for s in slots:
		if s.type == "human":
			humans.append({"type": "human", "device": String(s.device), "rider": picks[hi].rider, "board": picks[hi].board,
				"board_level": Save.board_level(picks[hi].board)})
			hi += 1
	var cpu := slots.filter(func(s): return s.type == "ai").size()
	Game.participants.clear()
	Game.participants.append_array(humans)
	var rng := RandomNumberGenerator.new()
	rng.seed = Game.seed_value
	var pool: Array = []
	for r in Registry.RIDER_IDS:
		if r == &"kaito" and not Save.has_rider("kaito"):
			continue   # the secret rider stays secret until unlocked
		if not humans.any(func(h): return h.rider == String(r)):
			pool.append(String(r))
	var boards := ["starter", "carver", "float", "rocket", "grip", "twin", "powder", "aurora"]
	for i in cpu:
		var k := rng.randi_range(0, pool.size() - 1)
		Game.participants.append({"type": "ai", "device": "", "rider": pool[k], "board": boards[rng.randi_range(0, boards.size() - 1)]})
		pool.remove_at(k)

func _load_then(cb: Callable) -> void:
	## Real loading screen: threaded load of the course GLB and every rider model, progress from ResourceLoader.
	loading = Control.new()
	loading.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(loading)
	var bg := ColorRect.new(); bg.color = Color(0.02, 0.05, 0.15, 0.92); bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	loading.add_child(bg)
	var td := Registry.track(Game.track_id)
	var v := UiKit.vbox(16)
	v.set_anchors_preset(Control.PRESET_CENTER)
	v.offset_left = -420; v.offset_right = 420; v.offset_top = -260; v.offset_bottom = 260
	loading.add_child(v)
	v.add_child(UiKit.texture(td.map_path, Vector2(840, 360)))
	v.add_child(UiKit.label("%s — %s" % [t("loading"), td.display_name if Game.lang() != "en" else td.display_name_en], 32, Color.WHITE, true))
	var pb := ProgressBar.new(); pb.custom_minimum_size = Vector2(840, 26); pb.max_value = 1.0
	v.add_child(pb)
	var paths: Array[String] = [td.scene_path, TrackRuntime.PROPS_GLB, TrackRuntime.ITEMS_GLB, PreviewStage.BOARDS_GLB]
	for p in Game.participants:
		var mp := Registry.rider(StringName(p.rider)).model_path
		if not mp in paths:
			paths.append(mp)
	for p in paths:
		ResourceLoader.load_threaded_request(p)
	var held: Array = []
	while true:
		var total := 0.0
		var done := true
		for p in paths:
			var prog := []
			var st := ResourceLoader.load_threaded_get_status(p, prog)
			if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				done = false
				total += float(prog[0]) if prog.size() > 0 else 0.0
			else:
				total += 1.0
		pb.value = total / paths.size()
		if done:
			break
		await get_tree().process_frame
	for p in paths:
		held.append(ResourceLoader.load_threaded_get(p))   # keep references alive across the scene change
	Game.set_meta("preloaded", held)
	cb.call()

# ---------------------------------------------------------------- options
func _screen_options() -> Control:
	var cols := _two_columns(t("options"), 700)
	var left: VBoxContainer = cols[0]
	var s: Dictionary = Save.settings()
	var first := Cycler.new().setup(t("language"), PackedStringArray(["Português (BR)", "English"]), 1 if String(s.lang) == "en" else 0, 680)
	first.changed.connect(func(k):
		s.lang = "en" if k == 1 else "pt"
		s.lang_chosen = true
		Save.write()
		_build())
	left.add_child(first)
	for vk in ["music", "sfx"]:   # no voice clips ship, so no (inert) voice slider
		var row := UiKit.hbox(14)
		var l := UiKit.label(t(vk), 26)
		l.custom_minimum_size = Vector2(200, 0)
		row.add_child(l)
		var sl := HSlider.new()
		sl.min_value = 0.0; sl.max_value = 1.0; sl.step = 0.05; sl.value = float(s[vk])
		sl.custom_minimum_size = Vector2(380, 40)
		sl.focus_mode = Control.FOCUS_ALL
		var pct := UiKit.label("%d%%" % roundi(sl.value * 100), 24)
		var key: String = vk
		sl.value_changed.connect(func(x):
			s[key] = x
			pct.text = "%d%%" % roundi(x * 100)
			Audio.apply_volumes()
			Audio.play("ui_move"))
		sl.drag_ended.connect(func(_c): Save.write())
		sl.focus_exited.connect(func(): Save.write())
		row.add_child(sl)
		row.add_child(pct)
		left.add_child(row)
	var q := Cycler.new().setup(t("quality"), PackedStringArray([t("low"), t("medium"), t("high")]), int(s.quality), 680)
	q.changed.connect(func(k): s.quality = k; Save.write())
	left.add_child(q)
	for tk in ["auto_quality", "show_fps", "fullscreen", "shake", "motion", "vibration", "assist"]:
		var key: String = tk
		var c := Cycler.new().setup(t(tk), PackedStringArray([t("on"), t("off")]), 0 if bool(s[tk]) else 1, 680)
		c.changed.connect(func(k):
			s[key] = k == 0
			Save.write()
			if key == "fullscreen":
				Game.apply_display()
			if key == "auto_quality":
				s.auto_scale = 1.0
			if key == "vibration":
				Inputs.vibration_enabled = bool(s.vibration))
		left.add_child(c)
	var tmodes := ["auto", "on", "off"]
	var tc := Cycler.new().setup(t("touch_controls"), PackedStringArray([t("auto"), t("on"), t("off")]), maxi(0, tmodes.find(String(s.get("touch_controls", "auto")))), 680)
	tc.changed.connect(func(k): s.touch_controls = tmodes[k]; Save.write(); _build())
	left.add_child(tc)
	var tl := Cycler.new().setup(t("tilt_steering"), PackedStringArray([t("off"), t("on")]), 1 if bool(s.get("tilt_steering", false)) else 0, 680)
	tl.changed.connect(func(k): s.tilt_steering = k == 1; Save.write())
	left.add_child(tl)
	var ch := Cycler.new().setup(t("coach"), PackedStringArray([t("on"), t("off")]), 0 if bool(s.get("coach", true)) else 1, 680)
	ch.changed.connect(func(k): s.coach = k == 0; Save.write())
	left.add_child(ch)
	left.add_child(UiKit.button(t("coach_again"), func():
		Coach.reset()
		s.coach = true
		Save.write()
		_build()
		show_toast(t("coach_reset")), 680))
	left.add_child(UiKit.button(t("controls"), func(): go("controls"), 680))
	left.add_child(UiKit.button(t("about_credits"), func(): go("credits"), 680))
	var desc := _desc_panel(cols[1])
	desc.text = ("Qualidade: muda a nitidez, as sombras e os efeitos.\nAjuste automático: se o jogo ficar lento, baixa a resolução 3D até voltar a rodar liso.\nAssistência de IA: quem fica para trás ganha até 5%% de velocidade.\nDicas: explicam os comandos durante as primeiras corridas." if Game.lang() != "en"
		else "Quality: changes sharpness, shadows and effects.\nAuto adjust: when the game slows down, 3D resolution drops until it runs smoothly again.\nAI assist: riders who fall behind get up to 5%% more speed.\nTips: explain the controls during the first races.").replace("%%", "%")
	return first

func _screen_controls() -> Control:
	var cols := _two_columns(t("controls"), 760)
	var left: VBoxContainer = cols[0]
	var first: Control
	for a in KEY_ACTIONS:
		var row := UiKit.hbox(14)
		var l := UiKit.label(t(ACTION_LABEL.get(a, a)), 24)
		l.custom_minimum_size = Vector2(420, 0)
		row.add_child(l)
		var act: String = a
		var b := UiKit.button(Inputs.key_name(a), func(): pass, 300, 52)
		b.pressed.connect(func():
			_capture_action = act
			_capture_btn = b
			b.text = t("press_key"))
		row.add_child(b)
		left.add_child(row)
		if first == null:
			first = b
	left.add_child(UiKit.button(t("reset_controls"), func():
		Inputs.reset_keyboard_defaults()
		Save.settings().remaps = {}
		Save.write()
		_build(), 400))
	var desc := _desc_panel(cols[1])
	desc.text = ("Gamepad: analógico esquerdo dirige, RT tuck, LT freio, A salto, X grab, LB/RB giro, Y item ofensivo, B utilitário, Start pausa. Zona morta 0,15.\nMultiplayer em um teclado: J1 usa WASD+Espaço+Q/E/Shift/F/R; J2 usa setas + numérico (0 salto, 4/6 giro, 5 grab, 1/2 itens)." if Game.lang() != "en"
		else "Gamepad: left stick steers, RT tuck, LT brake, A jump, X grab, LB/RB spin, Y offensive item, B utility, Start pause. Deadzone 0.15.\nShared keyboard: P1 WASD+Space+Q/E/Shift/F/R; P2 arrows + numpad (0 jump, 4/6 spin, 5 grab, 1/2 items).")
	return first

func _screen_credits() -> Control:
	## Third-party credits (mirrors ASSET_LICENSES.md).
	var area := _area()
	var w := minf(area.x, 1240.0)
	var left := _scroll(_side(_page(t("about_credits")), w), w - 90.0)
	var en := Game.lang() == "en"
	var rows := [
		["Snowboard Legends 3D", "Jogo, personagens, pistas, música e efeitos sonoros originais do projeto." if not en else "Game, characters, courses, music and sound effects are original to the project."],
		["Versilian Studios, Ivy Audio, Virtuosity Drums, Karoryfer Samples", "Gravações de instrumentos em domínio público (CC0) usadas nas músicas." if not en else "Public-domain (CC0) instrument recordings used in the music."],
		["TripoSG (VAST AI) · FLUX.2 klein (Black Forest Labs)", "Formas 3D e pintura dos pilotos, geradas com modelos abertos (MIT e Apache 2.0)." if not en else "3D shapes and painting of the riders, generated with open models (MIT and Apache 2.0)."],
		["Rokoko — Free Mocap", "Animações de captura de movimento: danças de vitória, esperas e queda. rokoko.com" if not en else "Motion-capture animation: victory dances, idles and fall. rokoko.com"],
		["Mixamo (Adobe)", "Animações: remada, tombo de costas, levantar e tropeço. mixamo.com" if not en else "Animation: push, knock-down, get-up and stumble. mixamo.com"],
		["Poly Haven · ambientCG", "Texturas fotográficas e céus HDRI (CC0)." if not en else "Photographic textures and HDRI skies (CC0)."],
		["Inter", "Fonte — The Inter Project Authors (SIL OFL 1.1)." if not en else "Typeface — The Inter Project Authors (SIL OFL 1.1)."],
		["Godot Engine", "Motor do jogo (MIT) — Godot Engine contributors." if not en else "Game engine (MIT) — Godot Engine contributors."],
	]
	for r in rows:
		left.add_child(UiKit.label(String(r[0]), 26, UiKit.GOLD, true))
		var d := UiKit.label(String(r[1]), 20)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size = Vector2(w - 90.0, 0)
		left.add_child(d)
	var ok := UiKit.button(t("back"), func(): back(), 360)
	left.add_child(ok)
	return ok

# ---------------------------------------------------------------- garage / shop
func _screen_garage() -> Control:
	var area := _area()
	var body := _page(t("garage"), [UiKit.credits_chip(Save.credits())])
	var cats := ["all", "balanced", "speed", "freestyle", "carving"]
	var cat_labels := PackedStringArray()
	for c in cats:
		cat_labels.append(t(c))
	var lw := clampf(area.x * 0.42, 620.0, 760.0)
	var lcol := UiKit.vbox(10)
	body.add_child(lcol)
	var fc := Cycler.new().setup(t("category"), cat_labels, garage_filter, lw)
	fc.changed.connect(func(k): garage_filter = k; _build())
	lcol.add_child(fc)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 12)
	grid.add_theme_constant_override("v_separation", 12)
	_scroll(lcol, lw).add_child(grid)
	stage.custom_minimum_size = Vector2(220, 300)
	stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stage.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(stage)
	var iw := clampf(area.x * 0.32, 470.0, 560.0)
	var right := _side(body, iw)
	var nm := UiKit.label("", 38, Color.WHITE, true)
	right.add_child(nm)
	var st := UiKit.wrap("", 22, iw - 48.0)
	right.add_child(st)
	var stats := UiKit.vbox(6)
	right.add_child(stats)
	right.add_child(UiKit.gap())
	var up := MenuCard.make(t("upgrade"), " ", COL.gp, Vector2(iw - 48.0, 84), 27).with_glyph(UiShapes.G.BOLT, 54)
	right.add_child(up)
	var act := _go_button(right, t("equip"), UiShapes.G.CHECK)
	var cur := [null]
	up.pressed.connect(func():
		if cur[0] != null:
			Audio.play("ui_ok")
			_confirm_upgrade(cur[0]))
	var equipped := Registry.board(StringName(Save.profile().equipped.board))
	var start: MenuCard = null
	for bid in Registry.BOARD_IDS:
		var bd := Registry.board(bid)
		if garage_filter > 0 and bd.category != cats[garage_filter]:
			continue
		var state := _board_state(bd)
		var lvl := Save.board_level(String(bd.id))
		var note: String = {"equipped": "★ " + t("equipped"), "owned": t("owned"), "buy": "● " + UiKit.thousands(bd.price), "locked": t("locked")}[state]
		if state in ["owned", "equipped"] and lvl > 0:
			note += "  ·  %s %d" % [t("upgrade_level"), lvl]
		var b := _board_card(bd, note, Vector2((lw - 12.0) * 0.5, 116))
		if state == "locked":
			b.with_corner(UiKit.texture("res://assets/sprites/ui/lock.png", Vector2(40, 40)), 40)
			b.modulate = Color(0.72, 0.76, 0.88)
		elif state == "buy" and Save.credits() >= bd.price:
			b._sub.add_theme_color_override("font_color", UiKit.GREEN)
		_choice(b, func():
			cur[0] = bd
			stage.show_board(bd)
			nm.text = bd.display_name
			var s2: String = t(bd.category) + "  ·  " + (bd.description_pt if Game.lang() != "en" else bd.description_en)
			if state == "locked":
				s2 += "\n%s — %s" % [t("locked"), _unlock_text(bd.unlock)]
			st.text = s2
			_fill_board_stats(stats, bd, equipped if state != "equipped" else null, lvl)
			up.visible = state in ["owned", "equipped"]
			up.disabled = lvl >= BoardDefinition.MAX_LEVEL
			up.text = t("max_level") if up.disabled else "%s  ● %d" % [t("upgrade"), BoardDefinition.upgrade_cost(lvl)]
			up.set_sub(t("upgrade_short_" + bd.category))
			act.text = {"equipped": t("equipped"), "owned": t("equip"), "buy": "%s  ● %d" % [t("buy"), bd.price], "locked": t("locked")}[state]
			act.set_deferred("disabled", state in ["equipped", "locked"]),
			func(): _garage_press(bd))
		grid.add_child(b)
		if start == null or bd == equipped:
			start = b
	UiKit.link_grid(grid)
	for i in mini(2, grid.get_child_count()):   # up from the first row: the category filter
		(grid.get_child(i) as Control).focus_neighbor_top = (grid.get_child(i) as Control).get_path_to(fc)
	return start if start else fc

func _dialog(title_text: String, body_text: String, on_yes: Callable) -> void:
	## Yes / No question over a dimmed screen. The answer runs once however many times it is pressed.
	var dim := ColorRect.new()
	dim.color = Color(0.01, 0.02, 0.08, 0.72)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(dim)
	var dlg := PanelContainer.new()
	var sb := _panel_box()
	sb.bg_color = Color(0.05, 0.1, 0.26, 1.0)
	sb.border_color = UiKit.GOLD
	dlg.add_theme_stylebox_override("panel", sb)
	dlg.set_anchors_preset(Control.PRESET_CENTER)
	dlg.offset_left = -390; dlg.offset_right = 390; dlg.offset_top = -160; dlg.offset_bottom = 160
	dim.add_child(dlg)
	var v := UiKit.vbox(18)
	dlg.add_child(v)
	v.add_child(UiKit.label(title_text, 36, UiKit.GOLD, true))
	v.add_child(UiKit.wrap(body_text, 25, 730))
	v.add_child(UiKit.gap())
	var h := UiKit.hbox(20)
	v.add_child(h)
	var done := [false]
	var bh := 84.0 if TouchControls.enabled() else 68.0
	var yes := UiKit.button(t("yes"), func():
		if done[0]:
			return   # a second confirm press never charges again
		done[0] = true
		dim.queue_free()
		on_yes.call()
		_build(), 355, bh)
	var no := UiKit.button(t("no"), func(): dim.queue_free(); _build(), 355, bh)
	h.add_child(yes); h.add_child(no)
	no.grab_focus.call_deferred()

func _confirm_upgrade(bd: BoardDefinition) -> void:
	var lvl := Save.board_level(String(bd.id))
	if lvl >= BoardDefinition.MAX_LEVEL:
		return
	var cost := BoardDefinition.upgrade_cost(lvl)
	_dialog(t("confirm_upgrade"), "%s  ·  %s %d → %d\n%s\n%d %s  (%s: %d)" % [bd.display_name, t("upgrade_level"), lvl, lvl + 1, t("upgrade_desc_" + bd.category),
		cost, t("credits").to_lower(), t("your_credits").to_lower(), Save.credits()], func():
		var r := Save.try_upgrade_board(String(bd.id))
		if r == "ok":
			Audio.play("buy")
			show_toast("%s: %s %d" % [bd.display_name, t("upgrade_level"), Save.board_level(String(bd.id))])
		else:
			Audio.play("buy_fail")
			show_toast(t("not_enough") if r == "credits" else t("max_level"), Color(1, 0.6, 0.5)))

func _board_state(bd: BoardDefinition) -> String:
	if String(Save.profile().equipped.board) == String(bd.id):
		return "equipped"
	if Save.has_board(String(bd.id)):
		return "owned"
	if Save.board_unlocked(String(bd.id)):
		return "buy"
	return "locked"

func _garage_press(bd: BoardDefinition) -> void:
	match _board_state(bd):
		"owned":
			Save.profile().equipped.board = String(bd.id)
			Save.write()
			show_toast("%s: %s" % [t("equipped"), bd.display_name])
			_build()
		"equipped":
			pass
		"locked":
			Audio.play("buy_fail")
			show_toast(t("locked") + " — " + _unlock_text(bd.unlock), Color(1, 0.6, 0.5))
		"buy":
			_confirm_buy(bd)

func _confirm_buy(bd: BoardDefinition) -> void:
	_dialog(t("confirm_buy"), "%s\n%d %s  (%s: %d)" % [bd.display_name, bd.price, t("credits").to_lower(), t("your_credits").to_lower(), Save.credits()], func():
		var r := Save.try_buy_board(String(bd.id), bd.price)
		if r == "ok":
			Audio.play("buy")
			show_toast(t("bought"))
		else:
			Audio.play("buy_fail")
			show_toast(t("not_enough") if r == "credits" else t(r), Color(1, 0.6, 0.5)))

# ---------------------------------------------------------------- profile
func _screen_profile() -> Control:
	var area := _area()
	var p: Dictionary = Save.profile()
	var ms := Missions.state(p)
	var rk := Missions.rank(int(ms.done), Game.lang())
	var body := _page(t("profile"), [UiKit.credits_chip(Save.credits())])
	var lw := clampf(area.x * 0.40, 560.0, 700.0)
	var left := _scroll(body, lw)
	# rank, then what has been collected
	var top := UiKit.hbox(16)
	left.add_child(top)
	top.add_child(UiKit.texture(Registry.rider(StringName(p.equipped.rider)).portrait_path, Vector2(120, 120)))
	var tv := UiKit.vbox(4)
	tv.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	top.add_child(tv)
	tv.add_child(UiKit.label(String(rk.name), 40, UiKit.GOLD, true))
	tv.add_child(UiKit.label("%d %s" % [int(ms.done), t("missions_done")], 24, UiKit.ICE))
	tv.add_child(UiKit.label(t("rank_max") if rk.last else t("rank_next") % [int(rk.to) - int(ms.done), String(Missions.rank(int(rk.to), Game.lang()).name)], 21))
	var focus: Control = null
	for i in Registry.CUPS.size():
		var id := String(Registry.CUPS[i].id)
		var md := Save.medal(id)
		var ok := i < int(p.cups_unlocked)
		var c := MenuCard.make(_name_of_cup(i), t(["no_medal", "medal_bronze", "medal_silver", "medal_gold"][md]) if ok else t("cup_locked"), _track_color(Registry.CUPS[i].tracks[0]), Vector2(lw, 88), 27)
		c.with_glyph(UiShapes.G.TROPHY, 52) if md == 0 else c.with_icon(load(UiKit.MEDAL_TEX[md]), 66)
		if not ok:
			c.with_corner(UiKit.texture("res://assets/sprites/ui/lock.png", Vector2(38, 38)), 38)
		c.pressed.connect(func():
			Audio.play("ui_ok")
			_begin(Game.Mode.GRAND_PRIX))
		left.add_child(c)
		if focus == null:
			focus = c
	for e in [[t("album"), (p.get("flake_album", {}) as Dictionary).size(), (Registry.TRACK_IDS.size() + Registry.EXTRA_TRACK_IDS.size()) * 3, "res://assets/sprites/items/special_flake.png"],
			[t("riders_n"), p.riders.size(), Registry.RIDER_IDS.size(), "res://assets/sprites/portraits/mika.png"],
			[t("boards_n"), p.boards_owned.size(), Registry.BOARD_IDS.size(), "res://assets/sprites/boards/board_rocket.png"]]:
		var row := UiKit.hbox(14)
		row.add_child(UiKit.texture(String(e[3]), Vector2(46, 46)))
		var l := UiKit.label(String(e[0]), 24)
		l.custom_minimum_size = Vector2(lw - 330, 0)
		row.add_child(l)
		var pb := UiKit.bar(int(e[1]), int(e[2]), Vector2(150, 16), UiKit.GOLD if int(e[1]) >= int(e[2]) else UiKit.ICE)
		pb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(pb)
		row.add_child(UiKit.label("%d/%d" % [int(e[1]), int(e[2])], 22))
		left.add_child(row)
	if not OS.has_feature("web"):   # a browser keeps its own copy and cannot hand files over
		left.add_child(UiKit.button(t("export_save"), func():
			var path := OS.get_user_data_dir().path_join("save_export.json")
			if Save.export_to("user://save_export.json"):
				show_toast("%s %s" % [t("export_ok"), path])
			else:
				show_toast(t("import_fail"), Color(1, 0.5, 0.4)), lw))
		left.add_child(UiKit.button(t("import_save"), func():
			if Save.import_from("user://save_export.json"):
				show_toast(t("import_ok"))
				_build()
			else:
				show_toast("%s: %s" % [t("import_fail"), Save.last_error], Color(1, 0.5, 0.4)), lw))
	var rw := area.x - lw - 22.0 - 38.0
	var side := _side(body)
	var right := _scroll(side, rw - 90.0)
	right.add_child(UiKit.label(t("records"), 32, UiKit.GOLD, true))
	for tid in Registry.TRACK_IDS + Registry.EXTRA_TRACK_IDS:
		var best := 0.0
		var best_board := ""
		for b in Save.data.records.get(String(tid), {}):
			var tv2 := float(Save.data.records[String(tid)][b])
			if best <= 0.0 or tv2 < best:
				best = tv2; best_board = b
		var trick := int(p.trick_best.get(String(tid), 0))
		var row := UiKit.hbox(14)
		var pic := UiKit.texture("", Vector2(92, 56))
		pic.texture = _photo(tid)
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		row.add_child(pic)
		var l := UiKit.label(_name_of(Registry.track(tid)), 23)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		if trick > 0:
			row.add_child(UiKit.label("★ %d" % trick, 23, Color(0.6, 1, 0.9)))
		row.add_child(UiKit.label(UiKit.fmt_time(best) + ("  (%s)" % Registry.board(StringName(best_board)).display_name if best_board != "" else ""), 23, UiKit.GOLD if best > 0.0 else Color(0.6, 0.68, 0.8)))
		right.add_child(row)
	var sk: Dictionary = p.skill_medals
	if not sk.is_empty():
		right.add_child(UiKit.label(t("skill_game"), 28, UiKit.GOLD, true))
		var names := {"trick": "trick_attack", "landing": "landing", "coins": "coin_rush", "slalom_missed": "slalom", "targets": "targets", "snowmen": "snowmen", "flakes": "flake_hunt"}
		var keys := sk.keys()
		keys.sort()
		for k in keys:
			var row := UiKit.hbox(12)
			row.add_child(UiKit.medal_icon(int(sk[k]), 36))
			var kind := String(k).get_slice(":", 0)
			row.add_child(UiKit.label("%s  ·  %s" % [t(String(names.get(kind, kind))), _name_of(Registry.track(StringName(String(k).get_slice(":", 1)))) if Registry.track(StringName(String(k).get_slice(":", 1))) else ""], 22))
			right.add_child(row)
	return focus
