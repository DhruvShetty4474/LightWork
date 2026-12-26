class_name NavGrid
extends Node3D
## Pathfinding grid sampled from the level's World-layer collision at startup.

const CELL: float = 0.4

@export var area: Rect2 = Rect2(-8.0, -11.2, 16.0, 24.0)
@export var agent_radius: float = 0.28
## Behind the counter. Nobody but the clerk ever finds a way in.
@export var staff_only: Rect2 = Rect2()

const GROUP: StringName = &"nav_grid"
## Things on the floor can be stepped over, but only when there is no way round.
const CLUTTER_COST: float = 14.0
const CLUTTER_HEIGHT: float = 0.1
## Nothing higher than this counts as floor.
const HIGHEST_FLOOR: float = 0.25
const LOWEST_FLOOR: float = -0.6
const CHEST: float = 0.9

var is_built: bool = false

## Cells each carton on the floor is in the way of.
var _clutter: Dictionary[int, Array] = {}

## How high the floor is in each cell, row by row.
var _floors: PackedFloat32Array = []
var _grid: AStarGrid2D = AStarGrid2D.new()


func _ready() -> void:
	add_to_group(GROUP)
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
	var down: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.new()
	down.collision_mask = 1
	down.exclude = doors
	_floors.resize(_grid.region.size.x * _grid.region.size.y)
	for x: int in _grid.region.size.x:
		for y: int in _grid.region.size.y:
			var point: Vector2 = _grid.get_point_position(Vector2i(x, y))
			down.from = Vector3(point.x, HIGHEST_FLOOR, point.y)
			down.to = Vector3(point.x, LOWEST_FLOOR, point.y)
			var hit: Dictionary = space.intersect_ray(down)
			var level: float = (hit["position"] as Vector3).y if not hit.is_empty() else 0.0
			_floors[x + y * _grid.region.size.x] = level
			query.transform.origin = Vector3(point.x, level + CHEST, point.y)
			_grid.set_point_solid(Vector2i(x, y), staff_only.has_point(point) or not space.intersect_shape(query, 1).is_empty())
	_close_pockets()
	is_built = true


## Gaps nobody could get into count as solid, so that the nearest free cell is always one that
## can be walked to.
func _close_pockets() -> void:
	var seen: Dictionary[Vector2i, bool] = {}
	var largest: Dictionary[Vector2i, bool] = {}
	for x: int in _grid.region.size.x:
		for y: int in _grid.region.size.y:
			var start: Vector2i = Vector2i(x, y)
			if seen.has(start) or _grid.is_point_solid(start):
				continue
			var area_cells: Dictionary[Vector2i, bool] = {start: true}
			var waiting: Array[Vector2i] = [start]
			while not waiting.is_empty():
				var cell: Vector2i = waiting.pop_back()
				seen[cell] = true
				for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
					var next: Vector2i = cell + step
					if _grid.is_in_boundsv(next) and not area_cells.has(next) and not _grid.is_point_solid(next):
						area_cells[next] = true
						waiting.append(next)
			if area_cells.size() > largest.size():
				largest = area_cells
	for cell: Vector2i in seen:
		if not largest.has(cell):
			_grid.set_point_solid(cell, true)


## A carton came to rest here, so people walk around it.
func add_clutter(thing: Node3D, half_size: float) -> void:
	remove_clutter(thing)
	if not is_built or thing.global_position.y > get_floor(thing.global_position) + CLUTTER_HEIGHT:
		return
	var cells: Array[Vector2i] = []
	var reach: float = half_size + agent_radius
	var middle: Vector2 = Vector2(thing.global_position.x, thing.global_position.z)
	for x: int in _grid.region.size.x:
		for y: int in _grid.region.size.y:
			var cell: Vector2i = Vector2i(x, y)
			if _grid.get_point_position(cell).distance_to(middle) < reach:
				cells.append(cell)
				_grid.set_point_weight_scale(cell, CLUTTER_COST)
	_clutter[thing.get_instance_id()] = cells


func remove_clutter(thing: Node3D) -> void:
	var id: int = thing.get_instance_id()
	if not _clutter.has(id):
		return
	var cells: Array = _clutter[id]
	_clutter.erase(id)
	for cell: Vector2i in cells:
		var is_still_cluttered: bool = _clutter.values().any(func(others: Array) -> bool: return others.has(cell))
		if not is_still_cluttered:
			_grid.set_point_weight_scale(cell, 1.0)


## Height of the floor under a point.
func get_floor(point: Vector3) -> float:
	if _floors.is_empty():
		return 0.0
	var cell: Vector2i = Vector2i(((Vector2(point.x, point.z) - area.position) / CELL).floor())
	cell = cell.clamp(Vector2i.ZERO, _grid.region.size - Vector2i.ONE)
	return _floors[cell.x + cell.y * _grid.region.size.x]


func find_path(from: Vector3, to: Vector3) -> PackedVector3Array:
	var result: PackedVector3Array = []
	if not is_built:
		return result
	# Whoever is after the clerk comes up to the front of the counter, not round the back of the building.
	if staff_only.has_point(Vector2(to.x, to.z)):
		to.z = staff_only.end.y + CELL
	var points: PackedVector2Array = _grid.get_point_path(_nearest_cell(from), _nearest_cell(to))
	# Cut the corners off the grid, so that nobody walks in zigzags.
	var here: int = 0
	while here < points.size() - 1:
		var next: int = points.size() - 1
		while next > here + 1 and not _is_clear(points[here], points[next]):
			next -= 1
		var corner: Vector3 = Vector3(points[next].x, 0.0, points[next].y)
		corner.y = get_floor(corner)
		result.append(corner)
		here = next
	return result


## Whether somebody can stand here (x and z).
func is_walkable(point: Vector2) -> bool:
	var cell: Vector2i = Vector2i(((point - area.position) / CELL).floor())
	return _grid.region.has_point(cell) and not _grid.is_point_solid(cell)


func _is_clear(from: Vector2, to: Vector2) -> bool:
	var steps: int = ceili(from.distance_to(to) / (CELL * 0.25))
	for i: int in steps + 1:
		var point: Vector2 = from.lerp(to, float(i) / steps)
		var cell: Vector2i = Vector2i(((point - area.position) / CELL).floor())
		if _grid.is_point_solid(cell) or _grid.get_point_weight_scale(cell) > 1.0:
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
