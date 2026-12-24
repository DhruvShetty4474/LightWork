class_name AutoDoor
extends StaticBody3D
## Slides aside for customers. Its collision never moves, so the player stays in.

const OPEN_DISTANCE: float = 1.8
const TRIGGER_DISTANCE: float = 2.0

@onready var panel: MeshInstance3D = $Panel


func _process(delta: float) -> void:
	var should_open: bool = false
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		if (node as Node3D).global_position.distance_to(global_position) < TRIGGER_DISTANCE:
			should_open = true
	panel.position.x = move_toward(panel.position.x, OPEN_DISTANCE if should_open else 0.0, delta * 4.0)
