class_name Interactable
extends Node
## Add as a child of any physics body to make it usable.
## The parent connects to the signals and does the actual work.

signal interacted(player: Node3D)
signal alt_interacted(player: Node3D)
## Used with something in hand. Only sent when `item_prompt` allows it.
signal item_used(item: Carryable, player: Node3D)

@export var can_interact: bool = true
## Leave empty when there is only the second action.
@export var prompt_text: String = "Interact"
## Leave empty when there is no second action.
@export var alt_prompt_text: String = ""
## Seconds before it can be used again.
@export var cooldown: float = 0.0
## More than 0: holding the key repeats an item action this often.
@export var repeat_seconds: float = 0.0

## Asked what would happen with the item in hand: func(item: Carryable) -> String.
## An empty answer means nothing would.
var item_prompt: Callable

var _ready_at: int = 0


func interact(player: Node3D) -> void:
	if can_interact and not prompt_text.is_empty() and _is_rested():
		interacted.emit(player)


func alt_interact(player: Node3D) -> void:
	if can_interact and not alt_prompt_text.is_empty() and _is_rested():
		alt_interacted.emit(player)


func use_item(item: Carryable, player: Node3D) -> void:
	if can_interact and not get_item_prompt(item).is_empty():
		item_used.emit(item, player)


func get_item_prompt(item: Carryable) -> String:
	return item_prompt.call(item) as String if can_interact and item_prompt.is_valid() else ""


func get_prompt() -> String:
	var parts: PackedStringArray = []
	if not prompt_text.is_empty():
		parts.append("[%s] %s" % [Settings.key_name(&"interact"), prompt_text])
	if not alt_prompt_text.is_empty():
		parts.append("[%s] %s" % [Settings.key_name(&"alt_interact"), alt_prompt_text])
	return "     ".join(parts)


func _is_rested() -> bool:
	if Time.get_ticks_msec() < _ready_at:
		return false
	_ready_at = Time.get_ticks_msec() + int(cooldown * 1000.0)
	return true


## Returns the Interactable attached to a raycast hit, or null.
static func find_on(collider: Object) -> Interactable:
	var node: Node = collider as Node
	if node == null:
		return null
	for child: Node in node.get_children():
		if child is Interactable:
			return child as Interactable
	return null
