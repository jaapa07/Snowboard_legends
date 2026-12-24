class_name ImpactBurst
extends GPUParticles3D
## One-shot ice explosion: shards + stylised stars, self-freeing.

var silent := false
var tint := Color(0.55, 0.85, 1.0, 0.9)

func _ready() -> void:
	one_shot = true
	explosiveness = 1.0
	amount = 24
	lifetime = 0.8
	var q := QuadMesh.new(); q.size = Vector2(0.4, 0.4)
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA   # the camera flies through them: no giant stars at the lens
	m.distance_fade_min_distance = 1.5; m.distance_fade_max_distance = 4.2
	var t := "res://assets/sprites/fx/shard.png"
	if ResourceLoader.exists(t):
		m.albedo_texture = load(t)
	q.material = m
	draw_pass_1 = q
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.emission_sphere_radius = 0.4
	pm.spread = 180.0
	pm.initial_velocity_min = 3.0; pm.initial_velocity_max = 7.0
	pm.gravity = Vector3(0, -12, 0)
	pm.color = Color(0.8, 0.95, 1.0)
	var c := Curve.new(); c.add_point(Vector2(0, 1)); c.add_point(Vector2(1, 0))
	var ct := CurveTexture.new(); ct.curve = c
	pm.alpha_curve = ct
	process_material = pm
	pm.scale_min = 0.5; pm.scale_max = 1.4
	pm.angle_min = -180.0; pm.angle_max = 180.0
	emitting = true
	# short flash: tells at a glance where a power landed
	var h := GlowHalo.make(tint, 4.5, 0.0)
	h.set_process(false)
	h.floor_at(0.7)
	add_child(h)
	h.scale = Vector3.ONE * 0.3
	var tw := create_tween().set_parallel()
	tw.tween_property(h, "scale", Vector3.ONE, 0.22).set_ease(Tween.EASE_OUT)
	tw.tween_method(func(a: float) -> void: h.set_color(Color(tint.r, tint.g, tint.b, tint.a * a)), 1.0, 0.0, 0.3)
	finished.connect(queue_free)
	if not silent:
		Audio.play_3d("ice_burst", self, -2.0)
