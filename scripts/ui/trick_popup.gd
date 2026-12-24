class_name TrickPopup
extends Control
## Trick feedback. In the air it counts the rotation live (green = the board is aligned, you can touch down now;
## orange = still crooked); on landing it turns into the result: trick name, points, coins and turbo earned.

var rider: RiderController
var k := 1.0
var _name: Label
var _info: Label
var _live := false
var _hold := 0.0
var _count := 0

func setup(r: RiderController, scale_: float) -> void:
	rider = r; k = scale_
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_name = _lbl(54); _name.set_anchors_preset(Control.PRESET_TOP_WIDE); _name.offset_bottom = 70 * k
	_info = _lbl(34); _info.set_anchors_preset(Control.PRESET_TOP_WIDE); _info.offset_top = 66 * k; _info.offset_bottom = 116 * k
	modulate.a = 0.0

func _lbl(fs: int) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", load(UiKit.FONT_BLACK))
	l.add_theme_font_size_override("font_size", int(fs * k))
	l.add_theme_color_override("font_outline_color", Color(0.05, 0.08, 0.2))
	l.add_theme_constant_override("outline_size", int(12 * k))
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l

func pop(from: float = 1.5) -> void:
	pivot_offset = Vector2(size.x * 0.5, 40 * k)
	scale = Vector2.ONE * from
	create_tween().tween_property(self, "scale", Vector2.ONE, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

static func air_label(r: RiderController, pt: bool) -> String:
	## What the rider is doing right now, e.g. "360° + AGARRADA" ("" for a plain jump).
	if r.sig_active or r.sig_done:
		return SignatureTricks.label(String(r.def.id), "pt" if pt else "en").to_upper()
	var parts := PackedStringArray()
	var half := int(rad_to_deg(absf(r.spin_angle)) / 180.0 + 0.25)
	if half >= 1:
		parts.append("%d°" % (half * 180))
	var fl := int(rad_to_deg(absf(r.flip_angle)) / 360.0 + 0.25)
	if fl >= 1:
		parts.append(("%d× " % fl if fl > 1 else "") + ("MORTAL" if pt else "FLIP"))
	if r.grab_time > 0.3:
		parts.append("AGARRADA" if pt else "GRAB")
	return " + ".join(parts)

static func aligned(r: RiderController) -> bool:
	if r.sig_active:
		return false
	var a := fposmod(rad_to_deg(absf(r.spin_angle)), 180.0)
	var b := fposmod(rad_to_deg(absf(r.flip_angle)), 360.0)
	return minf(a, 180.0 - a) < r.tuning.land_clean_deg and minf(b, 360.0 - b) < r.tuning.land_clean_deg

func _process(d: float) -> void:
	if rider.state == RiderController.State.AIR:
		var txt := TrickPopup.air_label(rider, Game.lang() != "en")
		if txt != "":
			if not _live or txt != _name.text:
				_name.text = txt
				_info.text = ""
				pop(1.25)
				_count = _count + 1 if _live else 1
				if rider.is_human:
					Audio.play("tick", -4.0, minf(1.0 + _count * 0.08, 1.6))
			_live = true
			_hold = 0.0
			modulate.a = 1.0
			_name.add_theme_color_override("font_color", Color(0.45, 1.0, 0.55) if TrickPopup.aligned(rider) else Color(1.0, 0.68, 0.25))
	elif _live:
		_live = false
		if _hold <= 0.0:
			_hold = 0.25
	if _hold > 0.0:
		_hold -= d
		modulate.a = clampf(_hold * 2.5, 0.0, 1.0)

func landed(label: String, pts: int, coins: int, quality: String, turbo: float) -> void:
	_live = false
	_name.text = label.to_upper()
	var col: Color = {"perfect": Color(1.0, 0.86, 0.25), "sloppy": Color(0.85, 0.85, 0.9)}.get(quality, Color(0.5, 1.0, 0.95))
	_name.add_theme_color_override("font_color", col)
	var t := PackedStringArray()
	if quality == "perfect":
		t.append(Game.t("perfect"))
	t.append("+%d" % pts)
	if coins > 0:
		t.append("+%d %s" % [coins, Game.t("coins").to_lower()])
	if turbo > 0.0:
		t.append("TURBO!")
	_info.text = "   ".join(t)
	_info.add_theme_color_override("font_color", Color(1.0, 0.72, 0.25) if turbo > 0.0 else Color.WHITE)
	_hold = 2.2
	modulate.a = 1.0
	pop(1.6 if quality == "perfect" else 1.35)
