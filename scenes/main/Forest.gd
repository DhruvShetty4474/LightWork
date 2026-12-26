@tool
class_name Forest
extends Node3D
## The woods around the station: trees, the trails through them and the glades they lead to.
## Same seed, same forest. Rects are on the ground plane: x = world X, y = world Z.

const GROUP: StringName = &"forest"
## The station and its yard. Everything beyond counts as the woods.
const LOT: Rect2 = Rect2(-18.5, -15.5, 37.0, 35.0)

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
## Beyond this the fog and the dark hide them anyway.
@export var visible_range: float = 95.0

@export_group("Trails")
## Paths trodden through the trees, as points on the ground.
@export var trails: Array[PackedVector2Array] = []
@export var trail_width: float = 1.7
## Open spots: x and z of the middle, then the radius.
@export var glades: Array[Vector3] = []
@export var trail_material: Material
@export var trail_height: float = -0.12


func _ready() -> void:
	add_to_group(GROUP)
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
					_add_layer(chunks[key], (part as MeshInstance3D).mesh, key)
		model.free()
	_lay_trails()
	if not Engine.is_editor_hint():
		_add_collision(spots)


static func is_in_woods(point: Vector3) -> bool:
	return not LOT.has_point(Vector2(point.x, point.z))


## On a trail or in a glade, or within margin of one.
func is_open_ground(spot: Vector2, margin: float = 0.0) -> bool:
	for glade: Vector3 in glades:
		if Vector2(glade.x, glade.y).distance_to(spot) < glade.z + margin:
			return true
	for trail: PackedVector2Array in trails:
		for i: int in trail.size() - 1:
			var nearest: Vector2 = Geometry2D.get_closest_point_to_segment(spot, trail[i], trail[i + 1])
			if nearest.distance_to(spot) < trail_width * 0.5 + margin:
				return true
	return false


func _scatter() -> Array[Transform3D]:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = forest_seed
	var placed: Array[Transform3D] = []
	# One tree per square at most, so that only the squares around a spot need looking at.
	var taken: Dictionary[Vector2i, Vector2] = {}
	var square: float = min_spacing / sqrt(2.0)
	for attempt: int in tree_count * 10:
		if placed.size() >= tree_count:
			break
		var spot: Vector2 = area.position + Vector2(rng.randf(), rng.randf()) * area.size
		var cell: Vector2i = Vector2i((spot / square).floor())
		if not _is_free(spot, cell, taken):
			continue
		taken[cell] = spot
		var size: float = rng.randf_range(0.8, 1.45)
		var tree_basis: Basis = Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * size)
		placed.append(Transform3D(tree_basis, Vector3(spot.x, -0.05, spot.y)))
	return placed


func _is_free(spot: Vector2, cell: Vector2i, taken: Dictionary[Vector2i, Vector2]) -> bool:
	for clearing: Rect2 in clearings:
		if clearing.has_point(spot):
			return false
	for x: int in range(-2, 3):
		for y: int in range(-2, 3):
			var near: Vector2i = cell + Vector2i(x, y)
			if taken.has(near) and taken[near].distance_to(spot) < min_spacing:
				return false
	return not is_open_ground(spot, 0.7)


func _add_layer(spots: Array, mesh: Mesh, key: Vector3i) -> void:
	var middle: Vector3 = Vector3((key.x + 0.5) * chunk_size, 0.0, (key.y + 0.5) * chunk_size)
	var multimesh: MultiMesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = mesh
	multimesh.instance_count = spots.size()
	for i: int in spots.size():
		multimesh.set_instance_transform(i, (spots[i] as Transform3D).translated(-middle))
	var instance: MultiMeshInstance3D = MultiMeshInstance3D.new()
	instance.multimesh = multimesh
	instance.position = middle
	instance.layers = RoomLayers.OUTSIDE
	instance.visibility_range_end = visible_range
	add_child(instance)


## Bare earth where people have walked.
func _lay_trails() -> void:
	if trail_material == null:
		return
	var tool: SurfaceTool = SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	tool.set_normal(Vector3.UP)
	tool.set_tangent(Plane(1.0, 0.0, 0.0, 1.0))
	for trail: PackedVector2Array in trails:
		for i: int in trail.size() - 1:
			var side: Vector2 = (trail[i + 1] - trail[i]).normalized().orthogonal() * trail_width * 0.5
			_add_quad(tool, [trail[i] + side, trail[i + 1] + side, trail[i + 1] - side, trail[i] - side], 0.0)
			_add_disc(tool, trail[i + 1], trail_width * 0.5, 0.003)
	for glade: Vector3 in glades:
		_add_disc(tool, Vector2(glade.x, glade.y), glade.z * 0.8, 0.006)
	var ground: MeshInstance3D = MeshInstance3D.new()
	ground.mesh = tool.commit()
	ground.material_override = trail_material
	ground.layers = RoomLayers.OUTSIDE
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ground)


func _add_disc(tool: SurfaceTool, middle: Vector2, radius: float, lift: float) -> void:
	const SIDES: int = 18
	for i: int in SIDES:
		var a: float = TAU * i / SIDES
		var b: float = TAU * (i + 1) / SIDES
		_add_triangle(tool, middle, middle + Vector2.from_angle(a) * radius, middle + Vector2.from_angle(b) * radius, lift)


func _add_quad(tool: SurfaceTool, corners: Array[Vector2], lift: float) -> void:
	_add_triangle(tool, corners[0], corners[1], corners[2], lift)
	_add_triangle(tool, corners[0], corners[2], corners[3], lift)


## Always faces up, whichever way round the corners come.
func _add_triangle(tool: SurfaceTool, a: Vector2, b: Vector2, c: Vector2, lift: float) -> void:
	var corners: Array[Vector2] = [a, b, c]
	if (b - a).cross(c - a) < 0.0:
		corners = [a, c, b]
	for corner: Vector2 in corners:
		tool.set_uv(corner)
		tool.add_vertex(Vector3(corner.x, trail_height + lift, corner.y))


func _add_collision(spots: Array[Transform3D]) -> void:
	var body: StaticBody3D = StaticBody3D.new()
	add_child(body)
	var trunk: CylinderShape3D = CylinderShape3D.new()
	trunk.radius = 0.25
	trunk.height = 3.0
	for tree: Transform3D in spots:
		if not reachable.has_point(Vector2(tree.origin.x, tree.origin.z)):
			continue
		var shape: CollisionShape3D = CollisionShape3D.new()
		shape.shape = trunk
		shape.position = tree.origin + Vector3.UP * 1.5
		body.add_child(shape)
