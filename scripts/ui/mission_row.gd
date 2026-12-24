class_name MissionRow
extends HBoxContainer
## One mission: icon, goal, progress bar, reward. fill() animates the progress earned in the last race.

var need := 1
var _bar: ProgressBar
var _count: Label
var _tag: Label
var _disc: Panel

static func make(i: int, have: int, width: float, font: int = 22) -> MissionRow:
	var e := Missions.entry(i)
	var r := MissionRow.new()
	r.need = int(e.need)
	r.add_theme_constant_override("separation", 14)
	r.custom_minimum_size = Vector2(width, 0)
	r._disc = Panel.new()
	r._disc.custom_minimum_size = Vector2(54, 54)
	r._disc.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r._disc.add_theme_stylebox_override("panel", UiKit.flat(Color(0.12, 0.3, 0.62), 12, Color(0.6, 0.85, 1, 0.6), 2, UiKit.SLANT))
	var ic := UiKit.glyph(Missions.icon(i), 38)
	ic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 8)
	r._disc.add_child(ic)
	r.add_child(r._disc)
	var v := UiKit.vbox(4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	r.add_child(v)
	v.add_child(UiKit.wrap(Missions.text(i, Game.lang()), font, width - 54 - 14 - 100, Color.WHITE))
	var h := UiKit.hbox(10)
	v.add_child(h)
	r._bar = UiKit.bar(have, r.need, Vector2(60, 14), UiKit.ICE)
	r._bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	r._bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(r._bar)
	r._count = UiKit.label("", 20, Color(0.8, 0.9, 1))
	h.add_child(r._count)
	var pay := UiKit.hbox(4)
	pay.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	pay.add_child(UiKit.texture("res://assets/sprites/items/coin.png", Vector2(30, 30)))
	r._tag = UiKit.label(str(int(e.reward)), 26, UiKit.GOLD, true)
	pay.add_child(r._tag)
	r.add_child(pay)
	r._show(have)
	return r

func _show(x: float) -> void:
	_bar.value = x
	_count.text = "%d/%d" % [int(x), need]

func fill(from: int, to: int, delay: float) -> void:
	_show(from)
	if to <= from:
		return
	var tw := create_tween()
	tw.tween_interval(delay)
	tw.tween_method(_show, float(from), float(to), 0.7).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	if to >= need:
		tw.tween_callback(complete)

func complete() -> void:
	_show(need)
	Audio.play("mission", -3.0)
	_bar.add_theme_stylebox_override("fill", UiKit.flat(UiKit.GREEN, 7))
	_disc.add_theme_stylebox_override("panel", UiKit.flat(Color(0.1, 0.55, 0.25), 12, UiKit.GREEN, 3, UiKit.SLANT))
	_count.text = "✓"
	_tag.text = "+" + _tag.text
	pivot_offset = size * 0.5
	scale = Vector2.ONE * 1.06
	create_tween().tween_property(self, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
