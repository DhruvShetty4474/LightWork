extends SceneTree
## Splits products.glb into one mesh per product.
## godot --headless --path . --script res://tools/products/extract_meshes.gd

const SOURCE: String = "res://assets/models/products/products.glb"


func _init() -> void:
	var scene: Node = (load(SOURCE) as PackedScene).instantiate()
	var count: int = 0
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var path: String = "res://assets/models/products/%s.res" % node.name
		if ResourceSaver.save((node as MeshInstance3D).mesh.duplicate(), path, ResourceSaver.FLAG_COMPRESS) == OK:
			count += 1
	print("%d meshes" % count)
	scene.free()
	quit()
