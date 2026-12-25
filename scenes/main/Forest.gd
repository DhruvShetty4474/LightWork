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
## Models to pick from. Each may hold several meshes.
@export var trees: Array[PackedScene] = []
## The forest is drawn in squares this wide, so that what is behind the player costs nothing.
@export var chunk_size: float = 21.0


func _ready() -> void:
	var spots: Array[Transform3D] = _scatter()
	var chunks: Dictionary[Vector3i, Array] = {}
	for i: int in spots.size():
		var cell: Vector2 = Vector2(spots[i].origin.x, spots[i].origin.z) / chunk_size
		var key: Vector3i = Vector3i(floori(cell.x), floori(cell.y), i % trees.size())
		if not chunks.has(key):
			chunks[key] = []
		chunks[key].append(spots[i])
	for kind: int in trees.size():
		var model: Node = trees[kind].instantiate()
		for part: Node in model.find_children("*", "MeshInstance3D"):
			for key: Vector3i in chunks:
				if key.z == kind:
					_add_layer(chunks[key], (part as MeshInstance3D).mesh)
		model.free()
	if not Engine.is_editor_hint():
		_add_collision(spots)


func _scatter() -> Array[Transform3D]:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = forest_seed
	var placed: Array[Transform3D] = []
	for attempt: int in tree_count * 10:
		if placed.size() >= tree_count:
			break
		var spot: Vector2 = area.position + Vector2(rng.randf(), rng.randf()) * area.size
		if not _is_free(spot, placed):
			continue
		var size: float = rng.randf_range(0.8, 1.45)
		var tree_basis: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * size)
		placed.append(Transform3D(tree_basis, Vector3(spot.x, -0.05, spot.y)))
	return placed


func _is_free(spot: Vector2, placed: Array[Transform3D]) -> bool:
	for clearing: Rect2 in clearings:
		if clearing.has_point(spot):
			return false
	for tree: Transform3D in placed:
		if Vector2(tree.origin.x, tree.origin.z).distance_to(spot) < min_spacing:
			return false
	return true


func _add_layer(spots: Array, mesh: Mesh) -> void:
	var multimesh: MultiMesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = mesh
	multimesh.instance_count = spots.size()
	for i: int in spots.size():
		multimesh.set_instance_transform(i, spots[i] as Transform3D)
	var instance: MultiMeshInstance3D = MultiMeshInstance3D.new()
	instance.multimesh = multimesh
	instance.layers = RoomLayers.OUTSIDE
	add_child(instance)


func _add_collision(spots: Array[Transform3D]) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	add_child(body)
	for tree: Transform3D in spots:
		if not reachable.has_point(Vector2(tree.origin.x, tree.origin.z)):
			continue
		var cylinder: CylinderShape3D = CylinderShape3D.new()
		cylinder.radius = 0.25
		cylinder.height = 3.0
		var shape: CollisionShape3D = CollisionShape3D.new()
		shape.shape = cylinder
		shape.position = tree.origin + Vector3.UP * 1.5
		body.add_child(shape)
