class_name Bin
extends StaticBody3D
## Swallows whatever is thrown away. Empty cartons are the ones it is there for.

const CARTON_PAY: int = 1

@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	interactable.item_prompt = _describe_item
	interactable.item_used.connect(_on_item_used)


func _describe_item(item: Carryable) -> String:
	if item is Mop:
		return ""
	var box: StockBox = item as StockBox
	if box != null and box.quantity > 0:
		return ""
	return "Throw away " + item.get_label()


func _on_item_used(item: Carryable, player: Node3D) -> void:
	AudioManager.play_at(&"bin", global_position)
	if item is StockBox:
		EventBus.chore_completed.emit(&"rubbish", CARTON_PAY)
	elif item is Product and (item as Product).is_intact():
		(player as Player).charge((item as Product).data, "Thrown away")
	(player as Player).hands.discard()
