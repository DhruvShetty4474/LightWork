class_name Phone
extends StaticBody3D
## The booth by the road. Nobody has paid for the line in years, and some nights it rings.

const GROUP: StringName = &"phone"
const RING_GAP: float = 2.4
const CALLS: Array[String] = [
	"Nobody. It sounds like outdoors.", "Nobody. Somewhere behind it, crickets.", "Someone puts the receiver down, carefully.",
	"You hear your own shop. The fridges. The clock.",
]

var _left: float = 0.0
var _until_ring: float = 0.0

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	add_to_group(GROUP)
	interactable.can_interact = false
	interactable.prompt_text = "Pick up the phone"
	interactable.interacted.connect(_on_interacted)
	set_process(false)


func _process(delta: float) -> void:
	_left -= delta
	_until_ring -= delta
	if _left <= 0.0:
		_stop()
	elif _until_ring <= 0.0:
		_until_ring = RING_GAP
		AudioManager.play_at(&"bell", global_position, 8.0, 0.8)


func ring(seconds: float) -> void:
	_left = seconds
	_until_ring = 0.0
	interactable.can_interact = true
	set_process(true)


func _stop() -> void:
	interactable.can_interact = false
	set_process(false)


func _on_interacted(player: Node3D) -> void:
	_stop()
	EventBus.message_shown.emit(CALLS.pick_random() as String)
	(player as Player).nerves.startle(0.1)
