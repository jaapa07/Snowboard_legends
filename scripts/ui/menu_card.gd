class_name MenuCard
extends Button
## Slanted card used across the front end: icon or picture, title, one line of detail, lock / medal / tag in the corner.
## Focus (keyboard, gamepad, mouse) lights it up; `picked` keeps it lit as the current choice on touch screens.

var accent := Color(0.35, 0.7, 1.0)
var picked := false:
	set(v):
		picked = v
		_paint()
var _sub: Label
var _tw: Tween
var _text_left := 22.0
var _bottom := 8.0
var _pic := false
var _font := 28
var _fitted := ""      ## text and width the title size was last worked out for

static func make(title: String, sub: String, accent_: Color, min_size: Vector2, font: int = 28) -> MenuCard:
	var c := MenuCard.new()
	c.accent = accent_
	c.text = title
	c.custom_minimum_size = min_size
	c.focus_mode = Control.FOCUS_ALL
	c.alignment = HORIZONTAL_ALIGNMENT_LEFT
	c.clip_text = true
	c.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	c.add_theme_font_override("font", load(UiKit.FONT_BLACK))
	c._font = font
	c.add_theme_font_size_override("font_size", font)
	c.add_theme_constant_override("outline_size", 6)
	c.add_theme_color_override("font_outline_color", Color(0.02, 0.04, 0.14, 0.9))
	for k in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		c.add_theme_color_override(k, Color.WHITE)
	c.add_theme_color_override("font_disabled_color", Color(0.72, 0.76, 0.86))
	if sub != "":
		c._sub = UiKit.label(sub, 20, Color(0.86, 0.93, 1.0))
		c._sub.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
		c._sub.clip_text = true
		c._sub.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		c._sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.add_child(c._sub)
	c.focus_entered.connect(c._on_focus.bind(true))
	c.focus_exited.connect(c._on_focus.bind(false))
	c.mouse_entered.connect(func():
		if c.focus_mode != Control.FOCUS_NONE: c.grab_focus())
	c.draw.connect(c._fit_text)
	c._paint()
	return c

func _fit_text() -> void:
	## Long titles shrink to the card instead of ending in "...".
	var room := size.x - _text_left - 16.0
	var key := "%s|%d" % [text, int(room)]
	if key == _fitted or room < 20.0:
		return
	_fitted = key
	var f := get_theme_font("font")
	for l in ([[self, text, _font]] if _sub == null else [[self, text, _font], [_sub, _sub.text, 20]]):
		var fs := int(l[2])
		while fs > 15 and f.get_string_size(String(l[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x > room:
			fs -= 1
		(l[0] as Control).add_theme_font_size_override("font_size", fs)
	queue_redraw.call_deferred()   # this runs while drawing, when a normal request to draw again is ignored

func with_glyph(g: int, size: float = 58.0) -> MenuCard:
	var d := Panel.new()   # coloured badge behind the icon
	d.add_theme_stylebox_override("panel", UiKit.flat(accent.darkened(0.12), 12, Color(1, 1, 1, 0.35), 2, UiKit.SLANT))
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_badge(d, size)
	var ic := UiKit.glyph(g, size * 0.72)
	ic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, int(size * 0.13))
	d.add_child(ic)
	return self

func with_icon(tex: Texture2D, size: float = 84.0) -> MenuCard:
	var t := UiKit.texture("", Vector2(size, size))
	t.texture = tex
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_badge(t, size)
	return self

func _badge(c: Control, size: float) -> void:
	add_child(c)
	c.anchor_top = 0.5; c.anchor_bottom = 0.5
	c.offset_left = 20; c.offset_right = 20 + size
	c.offset_top = -size * 0.5; c.offset_bottom = size * 0.5
	_text_left = 20 + size + 18
	_paint()

func with_picture(tex: Texture2D, strip: float = 54.0) -> MenuCard:
	## Picture filling the card; the title sits on a dark strip along the bottom.
	_pic = true
	var t := TextureRect.new()
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	t.show_behind_parent = true
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.set_anchors_preset(Control.PRESET_FULL_RECT)
	t.offset_left = 5; t.offset_right = -5; t.offset_top = 5; t.offset_bottom = -5
	t.name = "Picture"
	add_child(t)
	var g := ColorRect.new()
	g.color = Color(0.02, 0.05, 0.16, 0.78)
	g.show_behind_parent = true
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	g.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	g.offset_left = 5; g.offset_right = -5; g.offset_top = -strip; g.offset_bottom = -5
	add_child(g)
	_bottom = strip
	_text_left = 18
	_paint()
	return self

func with_corner(c: Control, size: float = 46.0) -> MenuCard:
	add_child(c)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.anchor_left = 1.0; c.anchor_right = 1.0; c.anchor_top = 0.0; c.anchor_bottom = 0.0
	c.offset_left = -size - 12; c.offset_right = -12; c.offset_top = 10; c.offset_bottom = 10 + size
	return self

func locked(on: bool, sub: String = "") -> MenuCard:
	## Locked cards can still be focused so the requirement can be read.
	if on:
		disabled = true
		with_corner(UiKit.texture("res://assets/sprites/ui/lock.png", Vector2(44, 44)), 44)
		var p := get_node_or_null("Picture") as TextureRect
		if p:
			p.modulate = Color(0.42, 0.46, 0.6)
		if sub != "" and _sub:
			_sub.text = sub
	return self

func set_sub(s: String) -> void:
	if _sub:
		_sub.text = s
		_fitted = ""
		queue_redraw()

func _on_focus(on: bool) -> void:
	if on:
		Audio.play("ui_move", -6.0)
	_paint()
	pivot_offset = size * 0.5
	z_index = 1 if on else 0
	if _tw:
		_tw.kill()
	_tw = create_tween()
	_tw.tween_property(self, "scale", Vector2.ONE * (1.025 if on else 1.0), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _box(bg: Color, edge: Color, bw: int) -> StyleBoxFlat:
	var sb := UiKit.flat(bg, 12, edge, bw, 0.0 if _pic else UiKit.SLANT)
	if not _pic:
		sb.border_width_left = 9
	sb.content_margin_left = _text_left
	sb.content_margin_right = 14
	var h := custom_minimum_size.y
	if _pic:
		sb.content_margin_top = h - _bottom
		sb.content_margin_bottom = 6
	elif _sub:
		sb.content_margin_top = h * 0.12
		sb.content_margin_bottom = h * 0.42
	else:
		sb.content_margin_top = 4
		sb.content_margin_bottom = 4
	return sb

func _paint() -> void:
	var hot := has_focus() or picked
	var base := Color(0.045, 0.09, 0.23).lerp(accent, 0.12)
	base.a = 0.0 if _pic else 0.9
	var lit := accent.darkened(0.32)
	lit.a = 0.12 if _pic else 0.96
	var edge := Color(accent, 0.95) if hot else (Color(1, 1, 1, 0.35) if _pic else Color(accent, 0.8))
	add_theme_stylebox_override("normal", _box(lit if hot else base, edge, 5 if _pic and hot else (3 if _pic else 2)))
	add_theme_stylebox_override("hover", _box(lit, edge, 5 if _pic else 2))
	add_theme_stylebox_override("pressed", _box(accent if not _pic else Color(accent, 0.3), Color.WHITE, 4))
	var off := Color(0.1, 0.12, 0.2, 0.0 if _pic else 0.82)
	add_theme_stylebox_override("disabled", _box(off, Color(0.5, 0.55, 0.7, 0.9 if hot else 0.45), 4 if hot else 2))
	var ring := UiKit.flat(Color.TRANSPARENT, 15, UiKit.GOLD, 5, 0.0 if _pic else UiKit.SLANT)
	ring.draw_center = false
	ring.set_expand_margin_all(4)
	add_theme_stylebox_override("focus", ring)
	if _sub:
		_sub.offset_left = _text_left - 4.0
		_sub.offset_right = -14
		_sub.offset_top = -custom_minimum_size.y * 0.44
		_sub.offset_bottom = -custom_minimum_size.y * 0.12
