class_name GlowHalo
extends MeshInstance3D
## Soft coloured glow that always faces the camera and stands behind its owner: makes powers readable from the chase camera at speed
## (an icy snowball over white snow was nearly invisible). Cheap — one unshaded quad, no light — so it is used
## on phones too. Pulses gently; `flash()` gives a short bright burst (hits, pickups).

var base_size: float = 1.0
var pulse: float = 0.12
var _t: float = 0.0
var _flash_t: float = 0.0

static func make(color: Color, size: float, pulse_amount: float = 0.12) -> GlowHalo:
	var h := GlowHalo.new()
	h.base_size = size
	h.pulse = pulse_amount
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	h.mesh = q
	var m := ShaderMaterial.new()
	m.shader = load("res://assets/shaders/halo.gdshader")
	m.set_shader_parameter("color", color)
	h.material_override = m
	h.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return h

func set_color(c: Color) -> void:
	(material_override as ShaderMaterial).set_shader_parameter("color", c)

func floor_at(height: float, normal: Vector3 = Vector3.UP) -> void:
	## Height of the glow's centre above the snow and the slope there: the glow fades out before touching it.
	var m := material_override as ShaderMaterial
	m.set_shader_parameter("floor_h", height); m.set_shader_parameter("floor_n", normal)

func flash(dur: float = 0.35) -> void:
	_flash_t = dur

func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	var k := 1.0 + sin(_t * 7.0) * pulse
	if _flash_t > 0.0:
		_flash_t -= delta
		k += minf(_flash_t, 0.3) * 1.5
	scale = Vector3.ONE * k
