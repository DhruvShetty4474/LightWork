class_name ActionProp
extends StaticBody3D
## A fixture that performs one store-wide response, such as the bell or breaker.

@export var action: StringName
@export var sound: StringName


func _ready() -> void:
	($Interactable as Interactable).interacted.connect(
		func(_player: Node3D) -> void:
			AudioManager.play_at(sound, global_position)
			EventBus.player_action.emit(action, null)
	)
