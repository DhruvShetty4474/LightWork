class_name Placement
## Finds room for things, so that whatever is put down stands upright and clear of its neighbours.

const SOLID: int = 57  # World + Barrier + Entity + Items
const SUPPORT: int = 33  # World + Items
const LIFT: float = 0.012
const STEP: float = 0.07
const MAX_RING: int = 6
const FLAT: float = 0.8


## The nearest clear standing spot to a point on a surface. Returns null when there is none.
static func find_spot(
	world: World3D, item: Carryable, near: Vector3, yaw: float, rings: int = MAX_RING
) -> Variant:
	var space: PhysicsDirectSpaceState3D = world.direct_space_state
	var size: Vector3 = item.get_size()
	var basis: Basis = Basis(Vector3.UP, yaw)
	for ring: int in rings + 1:
		for i: int in maxi(ring * 8, 1):
			var angle: float = TAU * i / maxi(ring * 8, 1)
			var foot: Vector3 = near + Vector3(cos(angle), 0.0, sin(angle)) * STEP * ring
			var floor_point: Variant = _find_support(space, foot, item)
			if floor_point == null:
				continue
			var spot: Transform3D = Transform3D(basis, (floor_point as Vector3) + Vector3.UP * LIFT)
			if _is_supported(space, spot, size, item) and _is_clear(space, spot, item):
				return spot
	return null


static func _find_support(space: PhysicsDirectSpaceState3D, foot: Vector3, item: Carryable) -> Variant:
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		foot + Vector3.UP * 0.06, foot - Vector3.UP * 0.1, SUPPORT, [item.get_rid()]
	)
	var hit: Dictionary = space.intersect_ray(query)
	if hit.is_empty() or (hit["normal"] as Vector3).y < FLAT:
		return null
	return hit["position"]


## No part of its base may hang over an edge.
static func _is_supported(
	space: PhysicsDirectSpaceState3D, spot: Transform3D, size: Vector3, item: Carryable
) -> bool:
	for corner: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
		var from: Vector3 = spot * Vector3(corner.x * size.x * 0.4, 0.02, corner.y * size.z * 0.4)
		var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
			from, from - Vector3.UP * 0.06, SUPPORT, [item.get_rid()]
		)
		if space.intersect_ray(query).is_empty():
			return false
	return true


static func _is_clear(space: PhysicsDirectSpaceState3D, spot: Transform3D, item: Carryable) -> bool:
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = item.get_shape()
	query.transform = spot.translated(Vector3.UP * item.get_size().y * 0.5)
	query.collision_mask = SOLID
	query.exclude = [item.get_rid()]
	return space.intersect_shape(query, 1).is_empty()
