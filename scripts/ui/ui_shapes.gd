class_name UiShapes
## Discs and rings drawn from one shared texture: the engine batches them, while draw_circle/draw_arc cost one
## GPU call each (the touch buttons alone were ~60 calls per frame on phones).
static var _tex: Texture2D

static func tex() -> Texture2D:
	if _tex == null:
		_tex = load("res://assets/sprites/ui/shapes.png")
	return _tex

static func disc(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	var k := r * 128.0 / 124.0
	ci.draw_texture_rect_region(tex(), Rect2(c - Vector2(k, k), Vector2(k, k) * 2.0), Rect2(0, 0, 256, 256), col)

static func ring(ci: CanvasItem, c: Vector2, r: float, col: Color) -> void:
	var k := r * 128.0 / 121.0
	ci.draw_texture_rect_region(tex(), Rect2(c - Vector2(k, k), Vector2(k, k) * 2.0), Rect2(256, 0, 256, 256), col)
