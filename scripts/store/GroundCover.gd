class_name GroundCover
extends Node3D
## Grass and bushes, scattered over flat rectangles. Drawn in squares, so that only the near ones cost.

const GROUP: StringName = &"ground_cover"

@export var model: PackedScene
@export var count: int = 1000
@export var sizes: Vector2 = Vector2(0.8, 1.4)
## Where they grow. The position is a corner on the ground, and the height is ignored.
@export var regions: Array[AABB] = []
@export var chunk_size: float = 9.0
@export var visible_range: float = 46.0
@export var scatter_seed: int = 5

var _chunks: Array[MultiMeshInstance3D] = []


func _ready() -> void:
	add_to_group(GROUP)
	var source: Node = model.instantiate()
	var mesh: Mesh = (source.find_children("*", "MeshInstance3D")[0] as MeshInstance3D).mesh
	source.free()
	var squares: Dictionary[Vector2i, Array] = {}
	for spot: Transform3D in _scatter():
		var key: Vector2i = Vector2i((Vector2(spot.origin.x, spot.origin.z) / chunk_size).floor())
		if not squares.has(key):
			squares[key] = []
		squares[key].append(spot)
	for key: Vector2i in squares:
		_add_square(squares[key], mesh, Vector3((key.x + 0.5) * chunk_size, 0.0, (key.y + 0.5) * chunk_size))


## 1 shows all of them.
func set_density(share: float) -> void:
	for chunk: MultiMeshInstance3D in _chunks:
		chunk.multimesh.visible_instance_count = ceili(chunk.multimesh.instance_count * share)


func _scatter() -> Array[Transform3D]:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = scatter_seed
	# What is close to the station gets more than its share.
	var weights: PackedFloat32Array = []
	for region: AABB in regions:
		weights.append(pow(region.size.x * region.size.z, 0.7))
	var forest: Forest = get_tree().get_first_node_in_group(Forest.GROUP) as Forest
	var spots: Array[Transform3D] = []
	for i: int in count:
		var region: AABB = regions[rng.rand_weighted(weights)]
		var at: Vector3 = region.position + Vector3(rng.randf() * region.size.x, 0.0, rng.randf() * region.size.z)
		if forest != null and forest.is_open_ground(Vector2(at.x, at.z)):
			continue
		var turn: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(sizes.x, sizes.y))
		spots.append(Transform3D(turn, at))
	return spots


func _add_square(spots: Array, mesh: Mesh, middle: Vector3) -> void:
	var plants: MultiMesh = MultiMesh.new()
	plants.transform_format = MultiMesh.TRANSFORM_3D
	plants.mesh = mesh
	plants.instance_count = spots.size()
	for i: int in spots.size():
		plants.set_instance_transform(i, (spots[i] as Transform3D).translated(-middle))
	var chunk: MultiMeshInstance3D = MultiMeshInstance3D.new()
	chunk.multimesh = plants
	chunk.position = middle
	chunk.layers = RoomLayers.OUTSIDE
	chunk.visibility_range_end = visible_range
	chunk.visibility_range_end_margin = 6.0
	chunk.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
	chunk.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(chunk)
	_chunks.append(chunk)
