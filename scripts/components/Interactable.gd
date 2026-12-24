class_name Interactable
extends Node
## Add as a child of any physics body or CSG shape to make it usable.
## The parent connects to `interacted` and does the actual work.

signal interacted(player: Node3D)
signal alt_interacted(player: Node3D)

@export var can_interact: bool = true
@export var prompt_text: String = "Interact"
## Leave empty when there is no second action.
@export var alt_prompt_text: String = ""


func interact(player: Node3D) -> void:
	if can_interact:
		interacted.emit(player)


func alt_interact(player: Node3D) -> void:
	if can_interact and not alt_prompt_text.is_empty():
		alt_interacted.emit(player)


func get_prompt() -> String:
	var prompt: String = "[E] " + prompt_text
	if not alt_prompt_text.is_empty():
		prompt += "     [Q] " + alt_prompt_text
	return prompt


## Returns the Interactable attached to a raycast hit, or null.
static func find_on(collider: Object) -> Interactable:
	var node: Node = collider as Node
	if node == null:
		return null
	for child: Node in node.get_children():
		if child is Interactable:
			return child as Interactable
	return null
