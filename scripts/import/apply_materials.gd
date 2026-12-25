@tool
extends EditorScenePostImport
## Models made in tools/blender carry only material names. This hands them the real materials.

const FOLDER: String = "res://assets/materials/%s.tres"


func _post_import(scene: Node) -> Object:
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for surface: int in mesh.get_surface_count():
			var slot: String = mesh.surface_get_material(surface).resource_name
			if ResourceLoader.exists(FOLDER % slot):
				mesh.surface_set_material(surface, load(FOLDER % slot) as Material)
			else:
				push_warning("%s has no material for '%s'" % [get_source_file(), slot])
	return scene
