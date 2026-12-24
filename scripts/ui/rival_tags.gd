class_name RivalTags
extends Control
## Position and name floating over nearby rivals, plus a wind mark on the one being followed (slipstream).
## One text and one icon per rival in view, redrawn at 30 Hz.

const FAR := 55.0
var race: RaceManager
var rider: RiderController
var cam: Camera3D
var k := 1.0
var _t := 0.0
var _font: Font

func setup(r: RaceManager, rd: RiderController, c: Camera3D, scale_: float) -> void:
	race = r; rider = rd; cam = c; k = scale_
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(UiKit.FONT_BLACK)

func _process(d: float) -> void:
	_t -= d
	if _t <= 0.0:
		_t = 1.0 / 30.0
		queue_redraw()

func _draw() -> void:
	if race.phase != RaceManager.Phase.RACE or cam == null or rider.state == RiderController.State.LIFT:
		return
	var order: Array[RiderController] = race.riders.duplicate()
	order.sort_custom(func(a: RiderController, b: RiderController) -> bool: return a.place > b.place)   # the one right ahead keeps the name over the head
	var used: Array[Rect2] = []
	for r in order:
		if r == rider or r.finished or r.state == RiderController.State.LIFT:
			continue
		var head := r.global_position + Vector3.UP * 2.05
		var dist := cam.global_position.distance_to(head)
		if dist > FAR or dist < 3.2 or cam.is_position_behind(head):
			continue
		var p := cam.unproject_position(head)
		if p.x < 0.0 or p.x > size.x or p.y < 0.0 or p.y > size.y:
			continue
		var a := clampf((FAR - dist) / 14.0, 0.0, 1.0)
		var fs := int(clampf(34.0 - dist * 0.3, 20.0, 32.0) * k)
		var txt := "%s %s" % [UiKit.place_text(r.place), r.def.display_name]
		var w := 260.0 * k
		var tw := _font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + 12.0 * k
		var box := Rect2(p.x - tw * 0.5, p.y - fs * 0.9, tw, fs * 1.1)
		for u in used:   # rivals side by side: names one above the other
			if box.intersects(u):
				box.position.y = u.position.y - box.size.y - 2.0 * k
		used.append(box)
		p.y = box.position.y + fs * 0.9
		draw_string_outline(_font, p + Vector2(-w * 0.5, 0), txt, HORIZONTAL_ALIGNMENT_CENTER, w, fs, int(8 * k), Color(0.04, 0.07, 0.18, 0.85 * a))
		draw_string(_font, p + Vector2(-w * 0.5, 0), txt, HORIZONTAL_ALIGNMENT_CENTER, w, fs, Color(r.def.color.lightened(0.45), a))
		if rider.drafting and r.s > rider.s and dist < 26.0:
			UiShapes.glyph(self, UiShapes.G.WIND, p + Vector2(0, -fs * 1.7), (44.0 + rider.draft * 26.0) * k, Color(0.6, 1.0, 1.0, 0.95))
