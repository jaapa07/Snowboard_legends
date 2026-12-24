class_name ResultsScreen
extends Node
## Results: podium on the run-out of the course that was just raced (kept from the race scene, see Game.take_course),
## top three playing their own victory clips, race table, credits counted up line by line, missions of the save's owner
## advancing, unlocks. Applies progression once through Game.process_results().

const PROPS_GLB := "res://assets/models/props/props.glb"
const BOARDS_GLB := "res://assets/models/boards/boards.glb"
const HEIGHT := {1: 1.3, 2: 0.9, 3: 0.6}
const SPOT := {1: 0.0, 2: -2.2, 3: 2.2}
const PLACE_COL: Array[Color] = [Color(1, 0.82, 0.2), Color(0.88, 0.92, 1.0), Color(1.0, 0.64, 0.38), Color(0.75, 0.84, 0.96)]

var world: Node3D
var podium: Node3D            ## frame of the podium: +Z looks at the camera, y = 0 on the snow
var track: TrackRuntime       ## null when there was no race to take the course from (tests)
var cam: Camera3D
var ui: CanvasLayer
var root: Control
var summary: Dictionary
var me: Dictionary = {}       ## row of the best placed human
var _podium_s := 0.0
var _t: float = 0.0
var _rise: Array[Dictionary] = []
var _free_w := 0.52           ## part of the screen left of the panel

func _ready() -> void:
	summary = Game.process_results()
	for row in summary.rows:
		if row.human and (me.is_empty() or int(row.place) < int(me.place)):
			me = row
	_build_world()
	_build_ui()
	Audio.play_music("res://assets/audio/music/victory.ogg" if int(me.get("place", 4)) == 1 else "res://assets/audio/music/results.ogg")

func t(k: String) -> String:
	return Game.t(k)

# ---------------------------------------------------------------- 3D podium
func _mat(tex: String, col: Color, uv: float = 1.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.albedo_texture = load(tex)
	m.uv1_triplanar = true
	m.uv1_scale = Vector3.ONE * uv
	m.roughness = 0.75
	return m

func _prop(name_: String, pos: Vector3, rot_y: float = 0.0, sc: float = 1.0) -> void:
	var n := Registry.prop_mesh(PROPS_GLB, name_)
	if n:
		podium.add_child(n)
		n.position = pos
		n.rotation.y = rot_y
		n.scale = Vector3.ONE * sc

func _build_world() -> void:
	world = Node3D.new()
	world.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF   # everything here moves in _process
	add_child(world)
	podium = Node3D.new()
	world.add_child(podium)
	if not _on_course():
		_simple_stage()
	_build_podium()
	_build_riders()
	_build_confetti()
	cam = Camera3D.new()
	cam.fov = 50
	cam.far = 2600.0
	world.add_child(cam)
	cam.current = true
	_place_cam()

func _on_course() -> bool:
	## Puts the podium on the run-out below the finish arch, public and landmarks included.
	var kept := Game.take_course()
	if kept.is_empty():
		return false
	track = kept.track
	world.add_child(track)
	_podium_s = track.finish_s + 15.0
	track.focus_s = _podium_s
	var life := kept.life as TrackLife
	if life:
		world.add_child(life)
		life.race = null
		if life._murmur:
			life._murmur.play()
		life.fireworks(6)
	var f := track.fwd[track.idx_at(_podium_s)]
	podium.position = track.point_at(_podium_s)
	podium.rotation.y = atan2(f.x, f.z)   # faces down the hill, the arch and the slope behind it
	return true

func _ground(x: float, z: float) -> float:
	## Height of the snow in the podium's frame.
	return podium.to_local(track.point_at(_podium_s + z, -x)).y if track else 0.0

func _simple_stage() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new(); var sm := ProceduralSkyMaterial.new()
	sm.sky_top_color = Color(0.25, 0.5, 0.95); sm.sky_horizon_color = Color(0.75, 0.88, 1.0)
	sm.ground_horizon_color = Color(0.75, 0.88, 1.0); sm.ground_bottom_color = Color(0.6, 0.7, 0.85)
	sky.sky_material = sm
	e.background_mode = Environment.BG_SKY; e.sky = sky
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var compat := TrackRuntime.is_compat()   # web renderer: light adds up in display space, keep the sum low
	if compat:
		e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
		e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		e.ambient_light_color = Color(0.68, 0.77, 0.98); e.ambient_light_energy = 0.6
	env.environment = e
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 28, 0)
	sun.light_energy = 0.55 if compat else 1.2
	sun.light_color = Color(1.0, 0.94, 0.84)
	sun.shadow_enabled = DisplayServer.get_name() != "headless"
	world.add_child(sun)
	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(160, 160)
	ground.mesh = pm
	ground.material_override = _mat("res://assets/textures/snow_piste_albedo.png", Color(0.78, 0.83, 0.92), 0.25)
	world.add_child(ground)
	_prop("gate_arch", Vector3(0, 0, -7.5))
	for i in 7:
		_prop(["tree_pine_a", "tree_pine_b"][i % 2], Vector3(-15 + i * 5.0, 0, -16 - (i % 3) * 3.0), i * 0.7, 1.0 + (i % 3) * 0.15)

func _build_podium() -> void:
	## Wooden blocks with a snow cap; they reach below the surface because the run-out slopes.
	for place in [1, 2, 3]:
		if summary.rows.size() == 1 and place > 1:
			continue
		var h: float = HEIGHT[place]
		var blk := MeshInstance3D.new()
		var bm := BoxMesh.new(); bm.size = Vector3(2.0, h + 1.6, 1.8)
		blk.mesh = bm
		blk.material_override = _mat("res://assets/textures/cc0/wood_planks_albedo.jpg", [Color(1, 0.85, 0.45), Color(0.85, 0.88, 0.95), Color(0.95, 0.7, 0.5)][place - 1], 0.6)
		blk.position = Vector3(SPOT[place], h - bm.size.y * 0.5, 0)
		podium.add_child(blk)
		var cap := MeshInstance3D.new()
		var cm := BoxMesh.new(); cm.size = Vector3(2.12, 0.12, 1.92)
		cap.mesh = cm
		cap.material_override = _mat("res://assets/textures/cc0/snow_powder_albedo.jpg", Color(0.72, 0.8, 0.95) if TrackRuntime.is_compat() else Color(0.92, 0.95, 1.0), 0.5)
		cap.position = Vector3(SPOT[place], h + 0.06, 0)
		podium.add_child(cap)
		var num := Label3D.new()
		num.text = str(place)
		num.font = load(UiKit.FONT_BLACK)
		num.font_size = 150
		num.outline_size = 26
		num.modulate = PLACE_COL[place - 1]
		num.outline_modulate = UiKit.NAVY
		num.position = Vector3(SPOT[place], h * 0.5, 0.92)
		podium.add_child(num)

func _build_riders() -> void:
	var side_x := [-3.45, 4.4, -5.6, 5.8]
	var k := 0
	for row in summary.rows:
		var p := int(row.place)
		if summary.rows.size() == 1:
			p = 1
		var holder := Node3D.new()
		podium.add_child(holder)
		var model := (load(Registry.rider(StringName(row.rider)).model_path) as PackedScene).instantiate() as Node3D
		holder.add_child(model)
		var board := Registry.board(StringName(row.board))
		var bn := Registry.prop_mesh(BOARDS_GLB, board.node_name) if board else null
		var on := p <= 3
		var target: Vector3
		if on:
			target = Vector3(SPOT[p], HEIGHT[p] + 0.12, 0.1)
			if bn:   # the board stands behind its rider, deck to the camera
				var post := Node3D.new()
				holder.add_child(post)
				post.position = Vector3(0.62, 0.8, -0.5)
				post.rotation = Vector3(deg_to_rad(82), 0, deg_to_rad(-7))
				post.add_child(bn)
		else:
			target = Vector3(side_x[k % 4], 0, 1.55 if k == 0 else 0.9)
			target.y = _ground(target.x, target.z)
			k += 1
			if bn:
				bn.rotation.y = PreviewStage.RIDER_FACE
				holder.add_child(bn)
		model.rotation.y = PreviewStage.RIDER_FACE - target.x * 0.06
		holder.position = target + Vector3(0, -2.5, 0)   # rises into place
		_rise.append({"node": holder, "to": target, "delay": 0.4 + (3 - mini(p, 3)) * 0.35})
		var ap := model.find_child("AnimationPlayer", true, false) as AnimationPlayer
		var clip := "victory" if on else "defeat"
		if ap and ap.has_animation(clip):
			ap.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
			ap.play(clip)

func _build_confetti() -> void:
	var conf := GPUParticles3D.new()
	conf.amount = 220 if Game.quality() >= 1 else 80
	conf.lifetime = 4.0
	conf.position = Vector3(0, 7, 0)
	var ppm := ParticleProcessMaterial.new()
	ppm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	ppm.emission_box_extents = Vector3(7, 0.5, 3)
	ppm.gravity = Vector3(0, -1.6, 0)
	ppm.initial_velocity_min = 0.2; ppm.initial_velocity_max = 1.0
	ppm.angular_velocity_min = -180; ppm.angular_velocity_max = 180
	ppm.turbulence_enabled = Game.quality() >= 1; ppm.turbulence_noise_strength = 0.6
	var grad := Gradient.new()
	grad.set_color(0, Color(1, 0.35, 0.4)); grad.set_color(1, Color(0.3, 0.8, 1))
	grad.add_point(0.5, Color(1, 0.9, 0.3))
	var gt := GradientTexture1D.new(); gt.gradient = grad
	ppm.color_initial_ramp = gt
	conf.process_material = ppm
	var qm := QuadMesh.new(); qm.size = Vector2(0.1, 0.17)
	var cmat := StandardMaterial3D.new()
	cmat.vertex_color_use_as_albedo = true
	cmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	cmat.cull_mode = BaseMaterial3D.CULL_DISABLED
	qm.material = cmat
	conf.draw_pass_1 = qm
	podium.add_child(conf)

func _place_cam() -> void:
	## Slow sway in front of the podium, which is kept in the free part of the screen (left of the panel, above the missions).
	var a := sin(_t * 0.25) * 0.2
	var vs := get_viewport().get_visible_rect().size
	var solo: bool = summary.rows.size() == 1
	var mid := -0.5 if summary.rows.size() > 3 else 0.0      # fourth place stands beside the blocks, on the left
	var wide := 9.4 if summary.rows.size() > 3 else 7.0       # metres that have to fit in the free part, sway included
	var k := 2.0 * tan(deg_to_rad(cam.fov * 0.5))
	var dist := 7.0 if solo else clampf(wide / (k * vs.x / vs.y * _free_w), 9.4, 13.0)
	cam.global_position = podium.to_global(Vector3(mid + sin(a) * dist, 2.7, cos(a) * dist))
	cam.look_at(podium.to_global(Vector3(mid, 1.45, 0)), Vector3.UP)
	var tall := k * dist
	cam.h_offset = tall * vs.x / vs.y * (0.5 - _free_w * 0.5)
	cam.v_offset = -tall * 0.07

func _process(delta: float) -> void:
	_t += delta
	_place_cam()
	for r in _rise:
		var n: Node3D = r.node
		var k := clampf((_t - float(r.delay)) / 0.7, 0.0, 1.0)
		var e := 1.0 - pow(1.0 - k, 3.0)
		n.position = (r.to as Vector3) + Vector3(0, -2.5 * (1.0 - e) + sin(k * PI) * 0.4, 0)

# ---------------------------------------------------------------- UI
func _build_ui() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.theme = load("res://assets/ui/theme.tres")
	ui.add_child(root)
	var vs := get_viewport().get_visible_rect().size
	var safe := Rect2(24, 20, vs.x - 48, vs.y - 40)
	if TouchControls.enabled():
		safe = safe.intersection(TouchControls.safe_rect(vs))
	var pw := clampf(safe.size.x * 0.47, 690.0, 860.0)
	_free_w = (safe.end.x - pw) / vs.x
	_headline(safe, safe.size.x - pw - 30.0)
	if summary.has("missions"):
		_missions_panel(safe, minf(safe.size.x - pw - 30.0, 640.0))
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", UiKit.glass())
	root.add_child(panel)
	panel.position = Vector2(safe.end.x - pw, safe.position.y)
	panel.size = Vector2(pw, safe.size.y)
	var v := UiKit.vbox(9)
	panel.add_child(v)
	var inner := pw - 48.0
	var mode: int = int(summary.mode)
	var delay := 0.5
	var skill := String(summary.skill_kind) != ""
	if skill or mode == Game.Mode.TIME_TRIAL:
		_solo_result(v, inner)
	else:
		var head := UiKit.hbox(12)
		v.add_child(head)
		head.add_child(UiKit.label(t("final_standings") if summary.cup_done else t("results"), 32, UiKit.GOLD, true))
		var lines := earnings().size() + 1
		var cards := ceili(mini(4, summary.unlocks.size()) * 0.5)
		var spare := safe.size.y - 32.0 - 48.0 - lines * 46.0 - cards * 80.0 - 110.0
		var row_h := clampf(spare / summary.rows.size() - 9.0, 58.0, 84.0)
		for row in _table_order():
			var r := _row(row, row_h)
			v.add_child(r)
			_appear(r, delay)
			delay += 0.12
	delay = _earnings_box(v, delay + 0.3)
	_unlock_cards(v, inner, delay)
	v.add_child(UiKit.gap())
	_buttons(v, inner)

func _headline(safe: Rect2, w: float) -> void:
	# soft shade under the title: the finish banner behind it has letters too
	var g := Gradient.new()
	g.set_color(0, Color(0.03, 0.07, 0.2, 0.86)); g.set_color(1, Color(0.03, 0.07, 0.2, 0.0))
	g.add_point(0.5, Color(0.03, 0.07, 0.2, 0.62))
	var gt := GradientTexture2D.new()
	gt.gradient = g; gt.fill_to = Vector2(0, 1); gt.width = 4; gt.height = 128
	var shade := TextureRect.new()
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	shade.size = Vector2(get_viewport().get_visible_rect().size.x, safe.position.y + 250.0)
	root.add_child(shade)
	var box := UiKit.hbox(18)
	box.position = safe.position
	root.add_child(box)
	var mode: int = int(summary.mode)
	var place := int(me.get("place", 4))
	var big := ""
	var medal := -1
	if String(summary.skill_kind) != "":
		medal = clampi(int(summary.medal), 0, 3)
		big = t(["no_medal", "medal_bronze", "medal_silver", "medal_gold"][medal]).to_upper() + ("!" if medal > 0 else "")
	elif mode == Game.Mode.TIME_TRIAL:
		big = t("new_record") if summary.record else (t("did_not_finish") if float(me.get("time", 0.0)) <= 0.0 else t("finished_big"))
	elif summary.cup_done:
		medal = clampi(int(summary.medal), 0, 3)
		big = t("cup_win") if medal == 3 else t("cup_place") % UiKit.place_text(_cup_place())
	else:
		big = t("win_big") if place == 1 else t("place_big") % UiKit.place_text(place)
	if medal > 0:
		var ic := UiKit.medal_icon(medal, 124)
		box.add_child(ic)
		_pop(ic, 0.35)
	var v := UiKit.vbox(0)
	box.add_child(v)
	var size_ := 88
	var font: Font = load(UiKit.FONT_BLACK)
	while size_ > 44 and font.get_string_size(big, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x > w - (150.0 if medal > 0 else 10.0):
		size_ -= 4
	var l := UiKit.label(big, size_, PLACE_COL[clampi(place - 1, 0, 3)] if medal < 0 else (PLACE_COL[3 - medal] if medal > 0 else Color.WHITE), true)
	l.add_theme_constant_override("outline_size", 18)
	l.add_theme_color_override("font_outline_color", UiKit.NAVY)
	v.add_child(l)
	_pop(l, 0.15)
	var td := Registry.track(StringName(summary.track))
	var sub := td.display_name if Game.lang() != "en" else td.display_name_en
	if mode == Game.Mode.GRAND_PRIX:
		var cup: Dictionary = Registry.CUPS[Game.cup_index]
		sub = "%s  ·  %s %d/%d" % [cup.name if Game.lang() != "en" else cup.name_en, t("race_word"), Game.cup_race + 1, cup.tracks.size()]
	var sl := UiKit.label(sub, 30, Color.WHITE, true)
	sl.add_theme_constant_override("outline_size", 10)
	sl.add_theme_color_override("font_outline_color", UiKit.NAVY)
	v.add_child(sl)

func _cup_place() -> int:
	for i in summary.standings.size():
		if int(summary.standings[i][0]) == int(me.get("index", -1)):
			return i + 1
	return 4

func _table_order() -> Array:
	## Finishing order; the last race of a cup lists the cup's own order.
	if not summary.cup_done:
		return summary.rows
	var out: Array = []
	for st in summary.standings:
		for row in summary.rows:
			if int(row.index) == int(st[0]):
				out.append(row)
	return out

func _row(row: Dictionary, h_: float) -> Control:
	var mine := bool(row.human)
	var place := int(row.place)
	if summary.cup_done:
		place = _table_order().find(row) + 1
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(0, h_)
	var sb := UiKit.flat(Color(0.16, 0.36, 0.78, 0.92) if mine else Color(0.09, 0.17, 0.38, 0.8), 10, UiKit.GOLD if mine else Color(0.5, 0.75, 1, 0.25), 3 if mine else 1, UiKit.SLANT)
	sb.content_margin_left = 18; sb.content_margin_right = 18; sb.content_margin_top = 3; sb.content_margin_bottom = 3
	p.add_theme_stylebox_override("panel", sb)
	var h := UiKit.hbox(12)
	p.add_child(h)
	var pl := UiKit.label(UiKit.place_text(place), 38, PLACE_COL[clampi(place - 1, 0, 3)], true)
	pl.custom_minimum_size = Vector2(66, 0)
	h.add_child(pl)
	var def := Registry.rider(StringName(row.rider))
	h.add_child(UiKit.texture(def.portrait_path, Vector2.ONE * (h_ - 8.0)))
	var nm := def.display_name
	if mine and Game.human_count() > 1:   # split screen: say whose rider this is
		var hn := Game.participants.slice(0, int(row.index) + 1).filter(func(x): return x.type == "human").size()
		nm += " (%s%d)" % [t("player_short"), hn]
	var nl := UiKit.label(nm, 30, UiKit.GOLD if mine else Color.WHITE, mine)
	nl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	nl.clip_text = true
	h.add_child(nl)
	if not summary.cup_done:
		h.add_child(_cell("★ %d" % int(row.tricks), 24, Color(0.6, 1, 0.9), 104))
		h.add_child(_cell(UiKit.fmt_time(float(row.time)) if float(row.time) > 0.0 else t("dnf"), 28, Color.WHITE, 134))
	if int(summary.mode) == Game.Mode.GRAND_PRIX:
		h.add_child(_cell("+%d" % int(summary.race_points.get(int(row.index), 0)), 27, UiKit.GREEN, 58))
		h.add_child(_cell("%d %s" % [int(Game.cup_points.get(int(row.index), 0)), t("points_short")], 29, UiKit.GOLD, 100))
	return p

func _cell(text: String, size_: int, col: Color, w: float) -> Label:
	var l := UiKit.label(text, size_, col, true)
	l.custom_minimum_size = Vector2(w, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return l

func _solo_result(v: VBoxContainer, w: float) -> void:
	## Time trial and skill games: the number that matters, its goals and the record.
	var row: Dictionary = summary.rows[0]
	if int(summary.mode) == Game.Mode.TIME_TRIAL:
		v.add_child(UiKit.label(t("time"), 28, UiKit.ICE, true))
		v.add_child(UiKit.label(UiKit.fmt_time(float(row.time)) if float(row.time) > 0.0 else t("dnf"), 76, Color.WHITE, true))
		var best := Save.record(String(summary.track), String(row.board))
		if best > 0.0:
			v.add_child(UiKit.chip(UiShapes.icon(UiShapes.G.CLOCK), "%s: %s" % [t("best"), UiKit.fmt_time(best)], UiKit.GOLD))
		return
	var kind := String(summary.skill_kind)
	var val := "%d" % int(summary.skill_value)
	if kind == "targets":
		val = "%d/%d" % [int(row.get("targets", 0)), int(row.get("targets_total", 0))]
	elif kind == "slalom_missed":
		val = "%d/%d  (%s)" % [int(row.gates), int(row.gates) + int(row.missed), UiKit.fmt_time(float(row.time) + int(row.missed) * 2.0)]
	var lab: String = {"trick": t("score"), "landing": t("landing"), "coins": t("coins"), "slalom_missed": t("gates"), "targets": t("targets_hit"), "snowmen": t("snowmen_hit"), "flakes": t("golden_flakes")}[kind]
	v.add_child(UiKit.label(lab, 28, UiKit.ICE, true))
	v.add_child(UiKit.label(val, 72, Color.WHITE, true))
	if summary.record:
		v.add_child(UiKit.label(t("new_record"), 34, UiKit.GOLD, true))
	var th: Array = Game.SKILL_THRESHOLDS[kind]
	var h := UiKit.hbox(14)
	v.add_child(h)
	for i in th.size():
		var got := int(summary.medal) >= i + 1
		var c := UiKit.chip(UiKit.medal_icon(i + 1).texture, ("≤ %s" if kind == "slalom_missed" else "%s") % str(th[i]), UiKit.GOLD if got else Color(0.7, 0.78, 0.9))
		c.modulate = Color.WHITE if got else Color(1, 1, 1, 0.6)
		h.add_child(c)

func earnings() -> Array:
	## [[label, amount]] whose sum is exactly what was added to the save.
	var out: Array = []
	var flakes := int(summary.get("flakes", 0)) * Game.FLAKE_CREDITS
	var tricks := int(summary.trick_bonus)
	if int(summary.mode) == Game.Mode.QUICK_RACE:
		tricks = int(tricks * Game.QUICK_RACE_CREDIT_FACTOR)
	var race := int(summary.credits) - flakes - tricks
	if race > 0: out.append([t("earn_race"), race])
	if tricks > 0: out.append([t("earn_tricks"), tricks])
	if flakes > 0: out.append(["%s (%d)" % [t("golden_flakes"), int(summary.flakes)], flakes])
	if summary.has("missions"):
		var m: Dictionary = summary.missions
		var ranks := (int(m.rank_after) - int(m.rank_before)) * Missions.RANK_BONUS
		if int(m.credits) - ranks > 0: out.append([t("missions"), int(m.credits) - ranks])
		if ranks > 0: out.append([t("earn_rank"), ranks])
	return out

func _earnings_box(v: VBoxContainer, delay: float) -> float:
	var list := earnings()
	var sum := 0
	for e in list:
		sum += int(e[1])
	for e in list:
		var h := UiKit.hbox(8)
		var l := UiKit.label(String(e[0]), 28, Color(0.88, 0.94, 1))
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		var n := UiKit.label("+0", 30, UiKit.GOLD, true)
		h.add_child(n)
		h.add_child(UiKit.texture("res://assets/sprites/items/coin.png", Vector2(30, 30)))
		v.add_child(h)
		_count_up(n, 0, int(e[1]), delay, "+%d")
		_appear(h, delay - 0.1)
		delay += 0.35
	var tot := UiKit.hbox(8)
	var tl := UiKit.label(t("your_credits"), 30, Color.WHITE, true)
	tl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tot.add_child(tl)
	var line := HSeparator.new()
	line.modulate = Color(1, 1, 1, 0.35)
	v.add_child(line)
	var tn := UiKit.label(str(Save.credits() - sum), 36, UiKit.GOLD, true)
	tot.add_child(tn)
	tot.add_child(UiKit.texture("res://assets/sprites/items/coin.png", Vector2(36, 36)))
	v.add_child(tot)
	if sum > 0:
		_count_up(tn, Save.credits() - sum, Save.credits(), delay, "%d", "buy")
		delay += 0.6
	return delay

func _unlock_cards(v: VBoxContainer, w: float, delay: float) -> void:
	if summary.unlocks.is_empty():
		return
	var g := GridContainer.new()
	g.columns = 2 if summary.unlocks.size() > 1 else 1
	g.add_theme_constant_override("h_separation", 10)
	g.add_theme_constant_override("v_separation", 8)
	v.add_child(g)
	for i in mini(4, summary.unlocks.size()):
		var u := String(summary.unlocks[i])
		var p := PanelContainer.new()
		var sb := UiKit.flat(Color(0.08, 0.36, 0.2, 0.95), 12, UiKit.GREEN, 2, UiKit.SLANT)
		sb.content_margin_left = 14; sb.content_margin_right = 14; sb.content_margin_top = 4; sb.content_margin_bottom = 4
		p.add_theme_stylebox_override("panel", sb)
		p.custom_minimum_size = Vector2((w - 10.0) / g.columns if g.columns > 1 else w, 70)
		var h := UiKit.hbox(12)
		p.add_child(h)
		h.add_child(_unlock_picture(u))
		var tx := UiKit.vbox(-4)
		tx.alignment = BoxContainer.ALIGNMENT_CENTER
		tx.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(tx)
		tx.add_child(UiKit.label(t("unlocked_short"), 20, Color(0.75, 1, 0.8)))
		var nl := UiKit.label(_unlock_name(u), 25, Color.WHITE, true)
		nl.clip_text = true
		nl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		tx.add_child(nl)
		g.add_child(p)
		_pop(p, delay + i * 0.25, "unlock" if i == 0 else "")

func _unlock_picture(u: String) -> Control:
	var p := u.split(":")
	match p[0]:
		"rider":
			return UiKit.texture(Registry.rider(StringName(p[1])).portrait_path, Vector2(62, 62))
		"board":
			return UiKit.texture("res://assets/sprites/boards/board_%s.png" % p[1], Vector2(62, 62))
		"cup":
			return UiKit.glyph(UiShapes.G.TROPHY, 54, UiKit.GOLD)
	return UiKit.glyph(UiShapes.G.STAR, 50, UiKit.ICE)

func _unlock_name(u: String) -> String:
	var p := u.split(":")
	match p[0]:
		"cup":
			var c: Dictionary = Registry.CUPS[int(p[1]) - 1]
			return c.name if Game.lang() != "en" else c.name_en
		"rider":
			return Registry.rider(StringName(p[1])).display_name
		"board":
			return Registry.board(StringName(p[1])).display_name
		"flake":
			var td := Registry.track(StringName(p[1]))
			return "%s (%s)" % [t("golden_flakes"), (td.display_name if Game.lang() != "en" else td.display_name_en) if td else p[1]]
	return u

func _missions_panel(safe: Rect2, w: float) -> void:
	var m: Dictionary = summary.missions
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UiKit.glass(0.8))
	root.add_child(p)
	p.custom_minimum_size = Vector2(w, 0)
	p.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	p.offset_left = safe.position.x
	p.offset_bottom = safe.end.y - get_viewport().get_visible_rect().size.y
	p.offset_top = p.offset_bottom
	p.offset_right = p.offset_left + w
	p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	var v := UiKit.vbox(6)
	p.add_child(v)
	var h := UiKit.hbox(10)
	v.add_child(h)
	h.add_child(UiKit.label(t("missions"), 27, UiKit.GOLD, true))
	h.add_child(UiKit.gap(true))
	var up := int(m.rank_after) > int(m.rank_before)
	var done := int(Save.profile().missions.done)
	var rl := UiKit.label((t("rank_up") % Missions.rank(done, Game.lang()).name) if up else String(Missions.rank(done, Game.lang()).name), 26, UiKit.GREEN if up else UiKit.ICE, true)
	h.add_child(rl)
	var delay := 1.2
	for r in m.rows:
		var line := MissionRow.make(int(r.i), int(r.before), w - 48.0, 21)
		v.add_child(line)
		line.fill(int(r.before), int(r.after), delay)
		delay += 0.45 if int(r.after) > int(r.before) else 0.0
	if up:
		_pop(rl, delay + 0.4, "unlock")

func _buttons(v: VBoxContainer, w: float) -> void:
	var mode: int = int(summary.mode)
	var hgt := 88.0 if TouchControls.enabled() else 74.0
	var list: Array = []   # [text, glyph, colour, action]
	var green := Color(0.2, 0.78, 0.35)
	if mode == Game.Mode.GRAND_PRIX and not summary.cup_done:
		list.append([t("next_race"), UiShapes.G.FLAG, green, Game.next_cup_race])
	elif mode == Game.Mode.GRAND_PRIX:
		list.append([t("continue_btn"), UiShapes.G.PLAY, green, func(): Game.goto_menu("main")])
	else:
		list.append([t("retry"), UiShapes.G.SPIN, green, Game.goto_race])
		if mode in [Game.Mode.QUICK_RACE, Game.Mode.TIME_TRIAL]:
			list.append([t("other_course"), UiShapes.G.FLAG, MainMenu.COL.quick, func(): Game.goto_menu("track")])
		else:
			list.append([t("other_event"), UiShapes.G.TARGET, MainMenu.COL.skill, func(): Game.goto_menu("challenges")])
	if not (mode == Game.Mode.GRAND_PRIX and summary.cup_done):
		list.append([t("menu_word"), UiShapes.G.BACK, MainMenu.COL.plain, func(): Game.goto_menu("main")])
	var h := UiKit.hbox(12)
	v.add_child(h)
	var made: Array = []
	for i in list.size():
		var e: Array = list[i]
		var share: float = 1.0 if list.size() == 1 else ([0.62, 0.38] if list.size() == 2 else [0.36, 0.38, 0.26])[i]
		var b := MenuCard.make(e[0], "", e[2], Vector2((w - 12.0 * (list.size() - 1)) * share, hgt), 28).with_glyph(e[1], 52)
		var cb: Callable = e[3]
		b.pressed.connect(func():
			Audio.play("ui_ok")
			cb.call())
		h.add_child(b)
		made.append(b)
	UiKit.link([made])
	(made[0] as Control).grab_focus.call_deferred()

# ---------------------------------------------------------------- motion
func _pop(c: Control, delay: float, sfx: String = "") -> void:
	c.modulate.a = 0.0
	var tw := c.create_tween()
	tw.tween_interval(maxf(0.01, delay))
	tw.tween_callback(func():
		c.pivot_offset = c.size * 0.5
		c.scale = Vector2.ONE * 1.5
		if sfx != "": Audio.play(sfx, -3.0))
	tw.tween_property(c, "modulate:a", 1.0, 0.12)
	tw.parallel().tween_property(c, "scale", Vector2.ONE, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _appear(c: Control, delay: float) -> void:
	c.modulate.a = 0.0
	var tw := c.create_tween()
	tw.tween_interval(maxf(0.01, delay))
	tw.tween_property(c, "modulate:a", 1.0, 0.2)

func _count_up(l: Label, from: int, to: int, delay: float, form: String, sfx: String = "coin") -> void:
	var tw := l.create_tween()
	tw.tween_interval(maxf(0.01, delay))
	tw.tween_callback(func(): Audio.play(sfx, -8.0))
	tw.tween_method(func(x: float): l.text = form % int(x), float(from), float(to), 0.4 if to - from < 100 else 0.6)
