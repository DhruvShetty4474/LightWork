class_name RuleNote
extends StaticBody3D
## A handwritten note in the world. StoreMain fills in the note each session.

@export var note: RuleNoteData

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	interactable.interacted.connect(_on_interacted)


func _on_interacted(_player: Node3D) -> void:
	if note == null:
		push_warning("%s has no RuleNoteData assigned" % name)
		return
	ShiftManager.read_note(note)
