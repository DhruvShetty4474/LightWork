class_name NavGrid
extends Node3D
## Pathfinding grid sampled from the level's World-layer collision at startup.

const CELL: float = 0.4

@export var area: Rect2 = Rect2(-8.0, -11.2, 16.0, 24.0)
@export var agent_radius: float = 0.28

var is_built: bool = false

var _grid: AStarGrid2D = AStarGrid2D.new()


func _ready() -> void:
	add_to_group(&"nav_grid")
	# CSG collision only exists after the first physics frames.
	await get_tree().physics_frame
	await get_tree().physics_frame
	build()


func build() -> void:
	_grid.region = Rect2i(Vector2i.ZERO, Vector2i((area.size / CELL).round()))
	_grid.cell_size = Vector2(CELL, CELL)
	_grid.offset = area.position + Vector2(CELL, CELL) * 0.5
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_grid.update()
	var shape: CylinderShape3D = CylinderShape3D.new()
	shape.radius = agent_radius
	shape.height = 1.4
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.collision_mask = 1
	# Entities open doors themselves, so closed ones don't block a path.
	var doors: Array[RID] = []
	for door: Node in get_tree().get_nodes_in_group(Door.GROUP):
		doors.append((door as Door).get_rid())
	query.exclude = doors
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	for x: int in _grid.region.size.x:
		for y: int in _grid.region.size.y:
			var point: Vector2 = _grid.get_point_position(Vector2i(x, y))
			query.transform.origin = Vector3(point.x, 0.9, point.y)
			_grid.set_point_solid(Vector2i(x, y), not space.intersect_shape(query, 1).is_empty())
	is_built = true


func find_path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var result: PackedVector3Array = []
	if not is_built:
		return result
	var points: PackedVector2Array = _grid.get_point_path(_nearest_cell(from), _nearest_cell(to))
	# Cut the corners off the grid, so that nobody walks in zigzags.
	var here: int = 0
	while here < points.size() - 1:
		var next: int = points.size() - 1
		while next > here + 1 and not _is_clear(points[here], points[next]):
			next -= 1
		result.append(Vector3(points[next].x, 0.0, points[next].y))
		here = next
	return result


func _is_clear(from: Vector2, to: Vector2) -> bool:
	var steps: int = ceili(from.distance_to(to) / (CELL * 0.25))
	for i: int in steps + 1:
		var point: Vector2 = from.lerp(to, float(i) / steps)
		if _grid.is_point_solid(Vector2i(((point - area.position) / CELL).floor())):
			return false
	return true


func _nearest_cell(point: Vector3) -> Vector2i:
	var cell: Vector2i = Vector2i(((Vector2(point.x, point.z) - area.position) / CELL).floor())
	cell = cell.clamp(Vector2i.ZERO, _grid.region.size - Vector2i.ONE)
	for radius: int in 6:
		for x: int in range(-radius, radius + 1):
			for y: int in range(-radius, radius + 1):
				var near: Vector2i = cell + Vector2i(x, y)
				if _grid.is_in_boundsv(near) and not _grid.is_point_solid(near):
					return near
	return cell
