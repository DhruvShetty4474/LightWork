class_name ChoreSpot
extends StaticBody3D
## A place where a chore is done by holding the interact key. What is under "Before" shows while there
## is work left, what is under "After" once it is done, or on nights when it isn't on the list.

const GROUP: StringName = &"chore_spots"
const SOUND_GAP: float = 0.7
## Interactable
const LAYER: int = 4

@export var chore_id: StringName
@export var verb: String = "Clean"
@export var seconds: float = 2.0
## Times it takes here, such as dishes in one sink.
@export var steps: int = 1
@export var sound: StringName = &"mop"

var is_needed: bool = false
var done_steps: int = 0

var _progress: float = 0.0
var _worker: Player
var _until_sound: float = 0.0

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	add_to_group(GROUP)
	set_process(false)
	interactable.interacted.connect(_on_interacted)
	_refresh()


func _process(delta: float) -> void:
	var is_working: bool = (
		is_needed and Input.is_action_pressed(&"interact") and _worker.get_aimed() == interactable
	)
	if not is_working:
		set_process(false)
		_refresh()
		return
	work(delta)


## Puts it on tonight's list, or takes it off.
func prepare(needed: bool) -> void:
	is_needed = needed
	done_steps = 0
	_progress = 0.0
	_refresh()


func work(delta: float) -> void:
	if not is_needed:
		return
	_progress += delta / seconds
	_until_sound -= delta
	if _until_sound <= 0.0:
		_until_sound = SOUND_GAP
		AudioManager.play_at(sound, global_position)
	if _progress >= 1.0:
		finish_step()
	_refresh()


func finish_step() -> void:
	if not is_needed:
		return
	_progress = 0.0
	done_steps += 1
	is_needed = done_steps < steps
	_refresh()
	EventBus.chore_progressed.emit(chore_id, 1)


## Something undid the last bit of it.
func undo_step() -> void:
	if done_steps == 0:
		return
	done_steps -= 1
	is_needed = true
	_refresh()
	EventBus.chore_progressed.emit(chore_id, -1)


func _on_interacted(player: Node3D) -> void:
	_worker = player as Player
	set_process(true)


func _refresh() -> void:
	interactable.can_interact = is_needed
	# Out of the way of whatever is behind it once it is done.
	collision_layer = LAYER if is_needed else 0
	var count: String = "  %d/%d" % [done_steps, steps] if steps > 1 else ""
	var share: String = "  %d%%" % int(_progress * 100.0) if _progress > 0.0 else "  (hold)"
	interactable.prompt_text = verb + count + share
	for state: String in ["Before", "After"]:
		var look: Node3D = get_node_or_null(state) as Node3D
		if look != null:
			look.visible = is_needed == (state == "Before")
