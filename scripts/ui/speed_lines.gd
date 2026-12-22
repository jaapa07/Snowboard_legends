class_name SpeedLines
extends Control
## Radial wind streaks at the screen edges: appear near top speed and burst while boosting. A few triangles, no shader.
var level := 0.0
var _t := 0.0
var tint := Color(1, 1, 1)

func _process(delta: float) -> void:
	_t += delta
	visible = level > 0.02
	if visible:
		queue_redraw()

func _draw() -> void:
	var c := size * 0.5
	var rad := size.length() * 0.54
	var rng := RandomNumberGenerator.new()
	rng.seed = int(_t * 18.0)
	for i in 26:
		var a := (i + rng.randf_range(-0.4, 0.4)) * TAU / 26.0
		var d := Vector2(cos(a), sin(a))
		var inner := rad * rng.randf_range(0.66, 0.88)
		var w := rng.randf_range(2.0, 7.0) * (size.y / 720.0)
		var p := d.orthogonal() * w
		var col := Color(tint.r, tint.g, tint.b, level * rng.randf_range(0.12, 0.42))
		draw_polygon(PackedVector2Array([c + d * inner, c + d * rad + p, c + d * rad - p]),
			PackedColorArray([Color(col, 0.0), col, col]))
