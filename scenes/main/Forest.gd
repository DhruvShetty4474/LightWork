@tool
class_name Forest
extends Node3D
## Scatters low-poly pines around the station. Same seed, same forest.
## Rects are on the ground plane: x = world X, y = world Z.

@export var forest_seed: int = 7
@export var tree_count: int = 260
@export var min_spacing: float = 2.4
@export var area: Rect2 = Rect2(-42, -40, 84, 88)
## No trees grow inside these (station lot, road).
@export var clearings: Array[Rect2] = []
## Only trees the player can reach get collision.
@export var reachable: Rect2 = Rect2(-16, -17, 32, 34)
@export var trunk_material: Material
@export var leaf_material: Material


func _ready() -> void:
	var trees: Array[Transform3D] = _scatter()
	var trunk: CylinderMesh = _cone(0.13, 0.2, 3.0)
	_add_layer(trees, trunk, trunk_material, 1.5)
	_add_layer(trees, _cone(0.0, 1.7, 2.8), leaf_material, 3.6)
	_add_layer(trees, _cone(0.0, 1.3, 2.4), leaf_material, 5.0)
	_add_layer(trees, _cone(0.0, 0.85, 2.0), leaf_material, 6.3)
	if not Engine.is_editor_hint():
		_add_collision(trees)


func _scatter() -> Array[Transform3D]:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = forest_seed
	var trees: Array[Transform3D] = []
	for attempt: int in tree_count * 10:
		if trees.size() >= tree_count:
			break
		var spot: Vector2 = area.position + Vector2(rng.randf(), rng.randf()) * area.size
		if not _is_free(spot, trees):
			continue
		var size: float = rng.randf_range(0.8, 1.45)
		var tree_basis: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * size)
		trees.append(Transform3D(tree_basis, Vector3(spot.x, -0.05, spot.y)))
	return trees


func _is_free(spot: Vector2, trees: Array[Transform3D]) -> bool:
	for clearing: Rect2 in clearings:
		if clearing.has_point(spot):
			return false
	for tree: Transform3D in trees:
		if Vector2(tree.origin.x, tree.origin.z).distance_to(spot) < min_spacing:
			return false
	return true


func _cone(top: float, bottom: float, height: float) -> CylinderMesh:
	var mesh: CylinderMesh = CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	mesh.radial_segments = 6
	mesh.rings = 1
	return mesh


func _add_layer(trees: Array[Transform3D], mesh: Mesh, material: Material, height: float) -> void:
	var multimesh: MultiMesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = mesh
	multimesh.instance_count = trees.size()
	for i: int in trees.size():
		multimesh.set_instance_transform(i, trees[i].translated_local(Vector3.UP * height))
	var instance: MultiMeshInstance3D = MultiMeshInstance3D.new()
	instance.multimesh = multimesh
	instance.material_override = material
	add_child(instance)


func _add_collision(trees: Array[Transform3D]) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	add_child(body)
	for tree: Transform3D in trees:
		if not reachable.has_point(Vector2(tree.origin.x, tree.origin.z)):
			continue
		var cylinder: CylinderShape3D = CylinderShape3D.new()
		cylinder.radius = 0.25
		cylinder.height = 3.0
		var shape: CollisionShape3D = CollisionShape3D.new()
		shape.shape = cylinder
		shape.position = tree.origin + Vector3.UP * 1.5
		body.add_child(shape)
