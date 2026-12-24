class_name SpeedGauge
extends Control
## Speed readout with a segmented bar. The bar burns while turbo runs; the line above it fills while the rider sits
## in a rival's slipstream. Rects and one font only, redrawn at 20 Hz.

const SEG := 20
var rider: RiderController
var k := 1.0
var _shown := 0.0
var _t := 0.0
var _clock := 0.0
var _font: Font

func setup(r: RiderController, scale_: float) -> void:
	rider = r; k = scale_
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = load(UiKit.FONT_BLACK)

func _process(d: float) -> void:
	_clock += d
	_shown = lerpf(_shown, 0.0 if rider.state == RiderController.State.LIFT else rider.speed, 1.0 - exp(-d * 10.0))
	_t -= d
	if _t <= 0.0:
		_t = 0.05
		queue_redraw()

func _txt(p: Vector2, s: String, w: float, fs: int, col: Color, al: int) -> void:
	draw_string_outline(_font, p, s, al, w, fs, int(9 * k), Color(0.04, 0.07, 0.18, 0.9 * col.a))
	draw_string(_font, p, s, al, w, fs, col)

func _draw() -> void:
	var w := size.x
	var h := size.y
	var pt := Game.lang() != "en"
	var turbo := rider.boost_t > 0.0
	var top := rider.tuning.boost_speed
	var fill := clampf(_shown / top, 0.0, 1.0)
	var bw := w / SEG
	draw_rect(Rect2(-4 * k, h - 20 * k, w + 8 * k, 20 * k), Color(0.04, 0.07, 0.18, 0.55))
	for i in SEG:
		var f := (i + 0.5) / SEG
		var c := Color(1, 1, 1, 0.16)
		if f < fill:
			c = Color(0.35, 0.85, 1.0).lerp(Color(1.0, 0.85, 0.25), clampf((f - 0.35) / 0.45, 0.0, 1.0))
			if turbo:
				c = Color(1.0, 0.45, 0.1).lerp(Color(1.0, 0.95, 0.4), 0.5 + 0.5 * sin(_clock * 22.0 + i * 0.9))
		draw_rect(Rect2(i * bw + 1.5 * k, h - 16 * k, bw - 3.0 * k, 12 * k), c)
	if rider.draft > 0.02 and not turbo:
		draw_rect(Rect2(0, h - 28 * k, w * clampf(rider.draft, 0, 1), 6 * k), Color(0.6, 1.0, 1.0, 0.95))
	var base := h - 34 * k
	_txt(Vector2(0, base), "%d" % int(_shown * 3.6), w * 0.56, int(58 * k), Color(1, 0.92, 0.45) if turbo else Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT)
	_txt(Vector2(w * 0.60, base), "km/h", w * 0.4, int(24 * k), Color(0.85, 0.93, 1.0), HORIZONTAL_ALIGNMENT_LEFT)
	if turbo:
		_txt(Vector2(w * 0.60, base - 26 * k), "TURBO", w * 0.45, int(26 * k), Color(1.0, 0.72, 0.2), HORIZONTAL_ALIGNMENT_LEFT)
	elif rider.drafting:
		_txt(Vector2(w * 0.60, base - 26 * k), "VÁCUO" if pt else "DRAFT", w * 0.45, int(26 * k), Color(0.6, 1.0, 1.0), HORIZONTAL_ALIGNMENT_LEFT)
