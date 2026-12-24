class_name UiKit
extends RefCounted
## Small factory for menu widgets that share the project theme. Every interactive widget is focusable
## (keyboard / gamepad) and plays UI sounds; the theme supplies the visible focus ring.

const FONT_BLACK := "res://assets/fonts/Inter-Black.otf"
const GOLD := Color(1, 0.84, 0.25)
const ICE := Color(0.55, 0.88, 1)
const NAVY := Color(0.035, 0.075, 0.2, 0.88)
const GREEN := Color(0.42, 0.95, 0.55)
const SLANT := 0.07   ## sideways lean of cards and chips
const MEDAL_TEX := ["", "res://assets/sprites/ui/medal_bronze.png", "res://assets/sprites/ui/medal_silver.png", "res://assets/sprites/ui/medal_gold.png"]

static func fs(size: int) -> int:
	## Phones show the interface at under half size: nothing smaller than this stays readable there.
	return maxi(size, 24) if TouchControls.enabled() else size

static func label(text: String, size: int = 26, col: Color = Color(0.95, 0.98, 1), heavy: bool = false) -> Label:
	size = fs(size)
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	if heavy:
		l.add_theme_font_override("font", load(FONT_BLACK))
		l.add_theme_constant_override("outline_size", maxi(6, size / 6))
	return l

static func title(text: String) -> Label:
	var l := label(text, 54, GOLD, true)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	return l

static func button(text: String, cb: Callable, min_w: float = 360.0, h: float = 60.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(min_w, h)
	b.focus_mode = Control.FOCUS_ALL
	b.pressed.connect(func(): Audio.play("ui_ok"); cb.call())
	b.focus_entered.connect(func(): Audio.play("ui_move", -6.0))
	b.mouse_entered.connect(func(): if not b.disabled: b.grab_focus())
	return b

static func panel() -> PanelContainer:
	return PanelContainer.new()

static func vbox(sep: int = 12) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v

static func hbox(sep: int = 12) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h

static func stat_bar(name_: String, value: float, max_v: float, col: Color = ICE, width: float = 260.0) -> HBoxContainer:
	var row := hbox(10)
	var l := label(name_, 22)
	l.custom_minimum_size = Vector2(170, 0)
	row.add_child(l)
	var pb := ProgressBar.new()
	pb.max_value = max_v
	pb.value = value
	pb.show_percentage = false
	pb.custom_minimum_size = Vector2(width, 18)
	pb.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var fill := StyleBoxFlat.new()
	fill.bg_color = col
	fill.set_corner_radius_all(6)
	pb.add_theme_stylebox_override("fill", fill)
	row.add_child(pb)
	return row

static func texture(path: String, size: Vector2) -> TextureRect:
	var t := TextureRect.new()
	if path != "" and ResourceLoader.exists(path):
		t.texture = load(path)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.custom_minimum_size = size
	return t

static func medal_icon(m: int, size: float = 40.0) -> TextureRect:
	return texture(MEDAL_TEX[clampi(m, 0, 3)] if m > 0 else "", Vector2(size, size))

static func fmt_time(t: float) -> String:
	if t <= 0.0:
		return "--:--.--"
	return "%d:%02d.%02d" % [int(t) / 60, int(t) % 60, int(fmod(t, 1.0) * 100)]

static func place_text(p: int) -> String:
	if Game.lang() == "en":
		var suf := "th"
		if p % 100 < 11 or p % 100 > 13:
			suf = {1: "st", 2: "nd", 3: "rd"}.get(p % 10, "th")
		return "%d%s" % [p, suf]
	return "%dº" % p

static func flat(bg: Color, radius: int = 14, border: Color = Color.TRANSPARENT, bw: int = 0, skew: float = 0.0) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.set_corner_radius_all(radius)
	sb.border_color = border
	sb.set_border_width_all(bw)
	sb.skew = Vector2(skew, 0)
	return sb

static func glass(alpha: float = 0.88) -> StyleBoxFlat:
	## Dark translucent panel that sits over a 3D scene.
	var s := flat(Color(NAVY.r, NAVY.g, NAVY.b, alpha), 18, Color(0.5, 0.78, 1, 0.45), 2)
	s.content_margin_left = 24; s.content_margin_right = 24; s.content_margin_top = 14; s.content_margin_bottom = 16
	return s

static func glyph(g: int, size: float, col: Color = Color.WHITE) -> TextureRect:
	var r := TextureRect.new()
	r.texture = UiShapes.icon(g)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = Vector2(size, size)
	r.modulate = col
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

static func chip(icon: Texture2D, text: String, col: Color = GOLD, icon_col: Color = Color.WHITE) -> PanelContainer:
	## Small slanted tag: icon + short text (credits, rank, course facts).
	var p := PanelContainer.new()
	var sb := flat(NAVY, 10, Color(col, 0.55), 2, SLANT)
	sb.content_margin_left = 16; sb.content_margin_right = 20; sb.content_margin_top = 6; sb.content_margin_bottom = 6
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var h := hbox(10)
	p.add_child(h)
	if icon:
		var t := texture("", Vector2(38, 38))
		t.texture = icon
		t.modulate = icon_col
		h.add_child(t)
	var l := label(text, 26, col, true)
	l.name = "Text"
	h.add_child(l)
	return p

static func credits_chip(n: int) -> PanelContainer:
	return chip(load("res://assets/sprites/items/coin.png"), thousands(n), GOLD)

static func thousands(n: int) -> String:
	var s := str(absi(n))
	var sep := "." if Game.lang() != "en" else ","
	for i in range(s.length() - 3, 0, -3):
		s = s.insert(i, sep)
	return ("-" if n < 0 else "") + s

static func wrap(text: String, size: int, width: float, col: Color = Color(0.9, 0.95, 1)) -> Label:
	var l := label(text, size, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(width, 0)
	return l

static func gap(h: bool = false) -> Control:
	## Pushes what follows to the end of the row / column.
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if h:
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	else:
		c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return c

static func bar(value: float, max_v: float, size: Vector2, col: Color) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.max_value = maxf(max_v, 0.001)
	pb.step = 0.0
	pb.value = value
	pb.show_percentage = false
	pb.custom_minimum_size = size
	pb.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pb.add_theme_stylebox_override("background", flat(Color(0.01, 0.03, 0.1, 0.75), int(size.y * 0.5)))
	pb.add_theme_stylebox_override("fill", flat(col, int(size.y * 0.5)))
	return pb

static func pips(name_: String, value: int, max_v: int, col: Color, name_w: float = 170.0, pip: Vector2 = Vector2(44, 16)) -> HBoxContainer:
	## Attribute as filled blocks: easier to compare at a glance than a thin bar.
	var row := hbox(6)
	var l := label(name_, 24)
	l.custom_minimum_size = Vector2(name_w, 0)
	row.add_child(l)
	for i in max_v:
		var p := Panel.new()
		p.custom_minimum_size = pip
		p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		p.add_theme_stylebox_override("panel", flat(col if i < value else Color(1, 1, 1, 0.13), 4, Color.TRANSPARENT, 0, 0.2))
		row.add_child(p)
	return row

static func link(rows: Array) -> void:
	## Arrow / d-pad neighbours of cards laid out in rows (each row an Array of Controls already in the tree). The
	## automatic search works on the drawn rectangles and is thrown off by the enlarged card in focus.
	for r in rows.size():
		var row: Array = rows[r]
		for i in row.size():
			var c := row[i] as Control
			if i > 0:
				c.focus_neighbor_left = c.get_path_to(row[i - 1])
			if i < row.size() - 1:
				c.focus_neighbor_right = c.get_path_to(row[i + 1])
			for d in [-1, 1]:
				if r + d < 0 or r + d >= rows.size():
					continue
				var other: Array = rows[r + d]
				var to := other[clampi(int((i + 0.5) / row.size() * other.size()), 0, other.size() - 1)] as Control
				if d < 0: c.focus_neighbor_top = c.get_path_to(to)
				else: c.focus_neighbor_bottom = c.get_path_to(to)

static func link_grid(grid: GridContainer) -> void:
	var rows: Array = []
	for i in grid.get_child_count():
		if i % grid.columns == 0:
			rows.append([])
		rows[-1].append(grid.get_child(i))
	# a short last row keeps its columns: going down from a column without a card lands on the last one
	link(rows)
	if rows.size() > 1 and rows[-1].size() < grid.columns:
		var last: Array = rows[-1]
		for i in grid.columns:
			var up := rows[-2][i] as Control
			up.focus_neighbor_bottom = up.get_path_to(last[mini(i, last.size() - 1)])
		for i in last.size():
			(last[i] as Control).focus_neighbor_top = (last[i] as Control).get_path_to(rows[-2][i])
