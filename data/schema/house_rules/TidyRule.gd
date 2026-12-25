class_name TidyRule
extends HouseRule
## At the top of every hour the shop floor has to be clear and the shelves have to hold something.

## Loose products and spills allowed on the floor.
@export var allowed_mess: int = 2
## Shelves that may stand empty.
@export var allowed_empty: int = 6
@export var checks_floor: bool = true

const FLOOR_HEIGHT: float = 0.25


func begin() -> void:
	EventBus.hour_changed.connect(_on_hour_changed)


func count_mess() -> int:
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	var count: int = tree.get_nodes_in_group(Spill.GROUP).size()
	for node: Node in tree.get_nodes_in_group(Carryable.GROUP):
		var item: Product = node as Product
		if item != null and not item.is_held and not item.is_reserved and item.global_position.y < FLOOR_HEIGHT:
			count += 1
	return count


func count_empty() -> int:
	var tree: SceneTree = Engine.get_main_loop() as SceneTree
	return tree.get_nodes_in_group(ProductShelf.GROUP).filter(
		func(shelf: Node) -> bool: return (shelf as ProductShelf).stock == 0
	).size()


func _on_hour_changed(_hour: int) -> void:
	if count_mess() > allowed_mess if checks_floor else count_empty() > allowed_empty:
		break_rule()
