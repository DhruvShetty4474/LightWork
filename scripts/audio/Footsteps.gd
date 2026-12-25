class_name Footsteps
## Picks the footstep for whatever is underfoot. Floors carry a "surface" metadata entry.

const DEFAULT_SURFACE: StringName = &"concrete"
const WET_OUTSIDE: Array[StringName] = [&"concrete", &"gravel"]


static func play(who: Node3D, position: Vector3, pitch: float, volume_db: float, bus: StringName) -> void:
	AudioManager.play_at(
		&"step_" + get_surface(who, position), position + Vector3.UP * 0.05, volume_db, pitch, bus
	)


## tile, concrete, metal, gravel, wet, carpet or wood
static func get_surface(who: Node3D, position: Vector3) -> StringName:
	for node: Node in who.get_tree().get_nodes_in_group(Spill.GROUP):
		if (node as Node3D).global_position.distance_squared_to(position) < 0.3:
			return &"wet"
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(
		position + Vector3.UP * 0.3, position + Vector3.DOWN * 0.5, 1
	)
	var hit: Dictionary = who.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return DEFAULT_SURFACE
	var surface: StringName = (hit["collider"] as Node).get_meta(&"surface", DEFAULT_SURFACE)
	if Atmosphere.is_raining and WET_OUTSIDE.has(surface) and not AudioManager.is_indoors(position):
		return &"wet"
	return surface
