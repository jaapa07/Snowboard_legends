class_name LoadingCover
extends CanvasLayer
## Covers a scene change, so the wait never looks like a frozen game.
## On the way to a race: picture and name of the course, a tip, and a bar that follows the real loading steps.
## Between menus and results: a short plain fade.

const TIPS_PT := ["Segure SALTO para carregar e solte na ponta da rampa: o pulo vai mais alto.",
	"Aperte SALTO bem na hora do VAI! e largue com turbo.",
	"Manobra bem pousada dá TURBO. Quanto maior a manobra, mais tempo ele dura.",
	"Cole atrás de um rival para pegar o vácuo e ganhar velocidade.",
	"Agarrar a prancha no ar soma pontos, e pontos viram créditos.",
	"Passe por uma caixa com 20 moedas para ganhar um poder.",
	"Agachar deixa você mais rápido nas retas, mas vira menos.",
	"Os cristais no meio da pista dão um impulso de velocidade.",
	"Cada piloto tem uma manobra especial só dele. Precisa de um salto alto!",
	"Missões cumpridas pagam créditos extras e fazem você subir de posto."]
const TIPS_EN := ["Hold JUMP to charge it and let go at the lip of the ramp for a higher jump.",
	"Press JUMP right on GO! for a turbo start.",
	"A clean trick landing gives you TURBO. The bigger the trick, the longer it lasts.",
	"Tuck in behind a rival to catch their slipstream and gain speed.",
	"Grabbing the board in the air earns points, and points become credits.",
	"Ride through a box with 20 coins to get a power.",
	"Tucking makes you faster on the straights, but you turn less.",
	"Crystals on the racing line give you a burst of speed.",
	"Every rider has a signature trick. It needs a big jump!",
	"Missions pay extra credits and raise your rank."]

static var _last_tip := -1

var root: Control
var _bar: ProgressBar
var _tw: Tween

func _init() -> void:
	layer = 90
	visible = false

func is_open() -> bool:
	return visible

func open(track_id: StringName, head: String = "") -> void:
	if root:
		root.queue_free()
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_STOP   # taps must not reach the scene underneath
	add_child(root)
	_bar = null
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.1, 0.28)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(bg)
	if track_id != &"":
		_course(track_id, head)
	visible = true
	root.modulate.a = 0.0
	_fade(1.0, 0.12)
	await _tw.finished
	await get_tree().process_frame   # the full picture is on screen before the loading blocks

func step(x: float) -> void:
	## Shows how far the loading got; waits for one frame so it is really drawn.
	if not visible:
		return
	if _bar:
		_bar.value = maxf(_bar.value, x)
	await get_tree().process_frame

func close() -> void:
	if not visible or root == null:
		return
	if _bar:
		_bar.value = 1.0
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade(0.0, 0.3)
	_tw.tween_callback(func(): visible = false)

func _fade(to: float, secs: float) -> void:
	if _tw:
		_tw.kill()
	_tw = root.create_tween()
	_tw.tween_property(root, "modulate:a", to, secs)

static func photo(track_id: StringName) -> String:
	var p := "res://assets/sprites/courses/%s.jpg" % track_id
	return p if ResourceLoader.exists(p) else ""

func _course(track_id: StringName, head: String) -> void:
	var td := Registry.track(track_id)
	var en := Game.lang() == "en"
	var vs := get_viewport().get_visible_rect().size
	var ph := photo(track_id)
	if ph != "":
		var pic := TextureRect.new()
		pic.texture = load(ph)
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		pic.set_anchors_preset(Control.PRESET_FULL_RECT)
		root.add_child(pic)
	var g := Gradient.new()
	g.set_color(0, Color(0.02, 0.05, 0.16, 0.0)); g.set_color(1, Color(0.02, 0.05, 0.16, 0.94))
	g.set_offset(0, 0.35); g.set_offset(1, 0.86)
	var gt := GradientTexture2D.new(); gt.gradient = g; gt.fill_to = Vector2(0, 1); gt.width = 4; gt.height = 128
	var shade := TextureRect.new()
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(shade)
	var safe := Rect2(60, 40, vs.x - 120, vs.y - 84)
	if TouchControls.enabled():
		safe = safe.intersection(TouchControls.safe_rect(vs))
	var v := UiKit.vbox(10)
	v.alignment = BoxContainer.ALIGNMENT_END
	root.add_child(v)
	v.position = safe.position
	v.size = safe.size
	if head != "":
		v.add_child(UiKit.label(head, 32, UiKit.GOLD, true))
	var name_ := UiKit.label(td.display_name if not en else td.display_name_en, 84, Color.WHITE, true)
	name_.add_theme_constant_override("outline_size", 14)
	name_.add_theme_color_override("font_outline_color", UiKit.NAVY)
	v.add_child(name_)
	var tips: Array = TIPS_EN if en else TIPS_PT
	var k := randi() % tips.size()
	if k == _last_tip:
		k = (k + 1) % tips.size()
	_last_tip = k
	var h := UiKit.hbox(16)
	v.add_child(h)
	var chip := UiKit.chip(UiShapes.icon(UiShapes.G.STAR), "Tip" if en else "Dica", UiKit.GOLD)
	chip.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	h.add_child(chip)
	h.add_child(UiKit.wrap(tips[k], 30, safe.size.x - 200.0, Color(0.92, 0.96, 1)))
	_bar = UiKit.bar(0.04, 1.0, Vector2(safe.size.x, 16), UiKit.ICE)
	_bar.step = 0.0
	v.add_child(_bar)
