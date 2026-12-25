class_name CustomerBehaviour
extends EntityBehaviour
## Walks in, usually takes something off a shelf, waits at the counter, then walks out.

@export var browse_group: StringName = &"browse_spot"
@export_range(0.0, 1.0) var browse_chance: float = 0.7

var _errand: Tween


func enter(entity: Entity) -> void:
	var spots: Array[Node] = entity.get_tree().get_nodes_in_group(browse_group)
	if spots.is_empty() or randf() > browse_chance:
		_go_to_counter(entity)
		return
	var spot: Node3D = spots.pick_random() as Node3D
	entity.arrived.connect(_on_reached_shelf.bind(entity, spot), CONNECT_ONE_SHOT)
	entity.move_to(spot.global_position, speed)


func tick(entity: Entity, player: Player, _delta: float, _dangerous: bool) -> void:
	if entity.is_waiting:
		entity.face(player.global_position)


func leave(entity: Entity) -> void:
	entity.set_waiting(false)
	if _errand != null:
		_errand.kill()
	for connection: Dictionary in entity.arrived.get_connections():
		entity.arrived.disconnect(connection["callable"] as Callable)
	entity.arrived.connect(entity.queue_free, CONNECT_ONE_SHOT)
	entity.move_to(entity.find_point(spawn_group), speed)


func _on_reached_shelf(entity: Entity, spot: Node3D) -> void:
	entity.face(spot.global_position - spot.global_basis.z)
	_errand = entity.create_tween()
	_errand.tween_interval(randf_range(0.8, 2.5))
	_errand.tween_callback(entity.visual.perform.bind(&"take"))
	_errand.tween_interval(4.4)
	_errand.tween_callback(_go_to_counter.bind(entity))


func _go_to_counter(entity: Entity) -> void:
	entity.arrived.connect(_on_arrived.bind(entity), CONNECT_ONE_SHOT)
	entity.move_to(entity.find_point(&"customer_spot"), speed)


func _on_arrived(entity: Entity) -> void:
	entity.set_waiting(true)
	entity.visual.reach()
	entity.sounds.greet()
