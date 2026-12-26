class_name BasketStack
extends StaticBody3D
## Baskets by the door. Take one, and bring it back when it is empty.

const MODEL: PackedScene = preload("res://assets/models/station/basket.glb")
const PITCH: float = 0.072
const MODEL_SCALE: float = 1.2

@export var count: int = 5

var _models: Array[Node3D] = []

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	interactable.interacted.connect(_on_interacted)
	EventBus.held_changed.connect(func(_text: String) -> void: _refresh())
	for i: int in count + 1:
		var model: Node3D = MODEL.instantiate() as Node3D
		model.scale = Vector3.ONE * MODEL_SCALE
		model.position.y = i * PITCH
		add_child(model)
		_models.append(model)
	_refresh()


func _on_interacted(player: Node3D) -> void:
	var hands: Hands = (player as Player).hands
	if hands.basket == null:
		if count > 0 and hands.take(ShoppingBasket.create()):
			count -= 1
	elif hands.basket.get_count() == 0:
		hands.discard_basket()
		count += 1
		AudioManager.play_at(&"place_small", global_position)
	else:
		EventBus.message_shown.emit("Empty it first.")
	_refresh()


func _refresh() -> void:
	for i: int in _models.size():
		_models[i].visible = i < count
	var player: Player = get_tree().get_first_node_in_group(&"player") as Player
	var has_basket: bool = player != null and player.hands != null and player.hands.basket != null
	interactable.prompt_text = "Put the basket back" if has_basket else "Take a basket" if count > 0 else ""
