class_name WarmUp
## Prepares everything a race can show while the loading cover is up. On the web/phone renderer a material is only
## compiled the first time it is drawn, which froze the race for 50-170 ms every time something new appeared.

static func run(race: RaceManager, world: Node3D) -> void:
	var tree := race.get_tree()
	await tree.process_frame   # the scene is still being entered: nothing can be added yet
	var cam: Camera3D = race.cameras[0]
	var spot := cam.global_position - cam.global_basis.z * 8.0
	# one of every power model, in front of the camera
	var spawned: Array = []
	for kind in ["item_snowball", "item_penguin", "item_icemine", "item_fog", "item_wave", "item_comet", "item_whirl"]:
		var n := race.items._node(kind)
		n.global_position = spot
		spawned.append([kind, n])
	race.items._burst(spot, true)
	# draw everything once, whatever its position, distance or visibility
	var geo: Array = []; var hidden: Array = []
	for n in world.find_children("*", "Node3D", true, false):
		if not n.visible:
			hidden.append(n); n.visible = true
		if n is GeometryInstance3D:
			geo.append([n, n.extra_cull_margin, n.visibility_range_end, n.emitting if n is GPUParticles3D else false])
			n.extra_cull_margin = 16384.0; n.visibility_range_end = 0.0
			if n is GPUParticles3D:
				n.emitting = true
	# riders at rest switch their own spray and trail off every frame: hold that logic while warming
	var held: Array = []; var trails: Array = []
	for n in world.find_children("*", "", true, false):
		if n is RiderVisual:
			held.append(n); n.hold = true
		elif n is CarveTrail:
			trails.append(n); n.warm(true)
	register_sounds()
	for i in 4:
		await tree.process_frame
	for g in geo:
		if is_instance_valid(g[0]):
			g[0].extra_cull_margin = g[1]; g[0].visibility_range_end = g[2]
			if g[0] is GPUParticles3D and not (g[0] is ImpactBurst):
				if not g[3]:
					g[0].restart()   # drops the particles born while warming
				g[0].emitting = g[3]
	for n in held:
		n.hold = false
	for n in trails:
		n.warm(false)
	for n in hidden:
		if is_instance_valid(n):
			n.visible = false
	for s in spawned:
		race.items._release(s[0], s[1])

static func register_sounds() -> void:
	## Web: sounds are handed to the browser once, here, instead of the first time each one plays.
	if not OS.has_feature("web"):
		return
	for f in ResourceLoader.list_directory("res://assets/audio/sfx"):
		var st := Audio.stream(f.get_basename())
		if st and not AudioServer.is_stream_registered_as_sample(st):
			AudioServer.register_stream_as_sample(st)
