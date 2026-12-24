class_name CustomerBehaviour
extends EntityBehaviour
## Walks in, waits at the counter, then walks out.


func enter(entity: Entity) -> void:
	entity.arrived.connect(_on_arrived.bind(entity), CONNECT_ONE_SHOT)
	entity.move_to(entity.find_point(&"customer_spot"), speed)


func tick(entity: Entity, player: Player, _delta: float, _dangerous: bool) -> void:
	if entity.is_waiting:
		entity.face(player.global_position)


func leave(entity: Entity) -> void:
	entity.set_waiting(false)
	for connection: Dictionary in entity.arrived.get_connections():
		entity.arrived.disconnect(connection["callable"] as Callable)
	entity.arrived.connect(entity.queue_free, CONNECT_ONE_SHOT)
	entity.move_to(entity.find_point(spawn_group), speed)


func _on_arrived(entity: Entity) -> void:
	entity.set_waiting(true)
	if not entity.data.lines.is_empty():
		EventBus.subtitle_shown.emit(entity.data.lines.pick_random() as String)
