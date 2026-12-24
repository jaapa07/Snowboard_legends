class_name UiShapes
## Discs, rings and glyphs drawn from one shared atlas (tools/gen_ui_icons.py): the engine batches them, while
## draw_circle/draw_arc cost one GPU call each (the touch buttons alone were ~60 calls per frame on phones).

## Glyph cells, in atlas order.
enum G { JUMP, SPIN, GRAB, STAR, BURST, SHIELD, PAUSE, STEER, COIN, FLAG, CLOCK, TROPHY, BOLT, GEAR, BOARD, PERSON,
	TARGET, PEOPLE, CHECK, WIND, BACK, PLAY, FLIP, CAMERA }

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

static func region(g: int) -> Rect2:
	return Rect2(512 + (g % 4) * 128, (g / 4) * 128, 128, 128) if g < 8 else Rect2(((g - 8) % 8) * 128, 256 + ((g - 8) / 8) * 128, 128, 128)

static func glyph(ci: CanvasItem, g: int, c: Vector2, size: float, col: Color = Color.WHITE, mirror: bool = false) -> void:
	var r := region(g)
	if mirror:
		ci.draw_set_transform(c, 0.0, Vector2(-1, 1))
		ci.draw_texture_rect_region(tex(), Rect2(Vector2(size, size) * -0.5, Vector2(size, size)), r, col)
		ci.draw_set_transform(Vector2.ZERO)
	else:
		ci.draw_texture_rect_region(tex(), Rect2(c - Vector2(size, size) * 0.5, Vector2(size, size)), r, col)

static func icon(g: int) -> AtlasTexture:
	## The same glyph as a texture for TextureRect / Button icons.
	var a := AtlasTexture.new()
	a.atlas = tex()
	a.region = region(g)
	return a
