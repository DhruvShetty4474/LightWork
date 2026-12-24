class_name WastedActionRule
extends HouseRule
## Punishes using an action when nothing called for it.

@export var action: StringName


func begin() -> void:
	EventBus.action_wasted.connect(_on_action_wasted)


func _on_action_wasted(wasted: StringName) -> void:
	if wasted == action:
		break_rule()
