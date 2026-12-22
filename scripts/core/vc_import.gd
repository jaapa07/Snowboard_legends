@tool
extends EditorScenePostImport
## Post-import step for the vertex-coloured models (materials named vc_*, see tools/blender/sculpt.py): colours are
## stored sRGB-encoded so they look the same in Forward+/Mobile and in the Compatibility (web) renderer.

func _post_import(scene: Node) -> Object:
	setup(scene)
	return scene

static func setup(root: Node) -> void:
	var list := root.find_children("*", "MeshInstance3D", true, false)
	if root is MeshInstance3D:
		list.append(root)
	for n in list:
		var mesh := (n as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i in mesh.get_surface_count():
			var m := mesh.surface_get_material(i) as BaseMaterial3D
			if m == null or not m.resource_name.begins_with("vc"):
				continue
			m.vertex_color_use_as_albedo = true
			m.vertex_color_is_srgb = true
			if m.resource_name.begins_with("vcr_") and not m.resource_name.contains("glow"):
				# riders: soft rim light so they separate from the snow
				m.rim_enabled = true
				m.rim = 0.3
				m.rim_tint = 0.5
