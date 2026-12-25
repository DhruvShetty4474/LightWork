class_name CounterDrawer
extends Node3D
## Slides open to reveal the Rule Book, which can only be read while it is open.

const OPEN_DISTANCE: float = 0.42

var is_open: bool = false

@onready var tray: Node3D = $Tray
@onready var front: Interactable = $Tray/FrontBody/Interactable
@onready var book: Interactable = $Tray/RuleBook/Interactable


func _ready() -> void:
	front.interacted.connect(_on_front_interacted)
	book.interacted.connect(func(_player: Node3D) -> void: EventBus.rule_book_opened.emit())


func _on_front_interacted(_player: Node3D) -> void:
	is_open = not is_open
	book.can_interact = is_open
	front.prompt_text = "Close drawer" if is_open else "Open drawer"
	AudioManager.play_at(&"drawer_open" if is_open else &"drawer_close", global_position)
	var tween: Tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(tray, "position:z", OPEN_DISTANCE if is_open else 0.0, 0.45)
