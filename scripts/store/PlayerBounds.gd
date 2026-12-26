class_name PlayerBounds
extends Area3D
## Tells the clerk to turn back near the edge of the woods, before they reach the invisible wall.

const LINES: Array[String] = [
	"You can't see the station lights any more. You turn back.",
	"The trees are closer together here. This isn't the way.",
	"You're on the clock. Go back.",
]


func _ready() -> void:
	body_exited.connect(func(_body: Node3D) -> void: EventBus.message_shown.emit(LINES.pick_random() as String))
