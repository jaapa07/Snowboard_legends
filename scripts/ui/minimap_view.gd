class_name MinimapView
extends Control
## Top-down course outline with rider dots (drawn with Control draw calls — HUD only, not gameplay).

var race: RaceManager
var rider: RiderController
var _pts: PackedVector2Array = PackedVector2Array()
var _mid := Vector2.ZERO
var _span := 1.0

func setup(r: RaceManager, rd: RiderController) -> void:
	race = r; rider = rd
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tr := r.track
	var lo := Vector2(INF, INF); var hi := Vector2(-INF, -INF)
	for i in range(0, tr.pos.size(), 3):
		var p := Vector2(tr.pos[i].x, tr.pos[i].z)
		_pts.append(p)
		lo = lo.min(p); hi = hi.max(p)
	_mid = (lo + hi) * 0.5
	_span = maxf(hi.x - lo.x, hi.y - lo.y)

func _map(p: Vector3) -> Vector2:
	return size * 0.5 + (Vector2(p.x, p.z) - _mid) / _span * size.x * 0.82

var _t := 0.0
var _dots: Control

func _ready() -> void:
	# the outline never changes: only the dots layer is redrawn (15 Hz)
	_dots = Control.new(); _dots.set_anchors_preset(Control.PRESET_FULL_RECT); _dots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_dots)
	_dots.draw.connect(_draw_dots)
	resized.connect(queue_redraw)

func _process(d: float) -> void:
	_t -= d
	if _t <= 0.0:
		_t = 1.0 / 15.0
		_dots.queue_redraw()

func _draw() -> void:
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.04, 0.07, 0.18, 0.62)
	bg.set_corner_radius_all(int(size.x * 0.1))
	bg.border_color = Color(1, 1, 1, 0.5)
	bg.set_border_width_all(2)
	draw_style_box(bg, Rect2(Vector2.ZERO, size))
	var pl := PackedVector2Array()
	for p in _pts:
		pl.append(_map(Vector3(p.x, 0, p.y)))
	draw_polyline(pl, Color(1, 1, 1, 0.95), size.x * 0.042)
	draw_polyline(pl, Color(0.45, 0.68, 1.0), size.x * 0.018)
	UiShapes.glyph(self, UiShapes.G.FLAG, _map(race.track.pos[race.track.pos.size() - 1]), size.x * 0.17)

func _draw_dots() -> void:
	for st in race.track.stations:
		UiShapes.disc(_dots, _map(st.p), size.x * 0.02, Color(1, 0.35, 0.35) if st.slot == "offense" else Color(0.35, 0.6, 1))
	for pass_ in 2:   # the player's own dot is bigger and always on top
		for r in race.riders:
			if (r == rider) != (pass_ == 1):
				continue
			var rad := size.x * (0.052 if r == rider else 0.036)
			var at := _map(r.global_position)
			UiShapes.disc(_dots, at, rad * 1.35, Color.WHITE if r == rider else Color(0.03, 0.05, 0.15, 0.85))
			UiShapes.disc(_dots, at, rad, r.def.color)
