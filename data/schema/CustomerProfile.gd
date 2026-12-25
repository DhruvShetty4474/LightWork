class_name CustomerProfile
extends Resource
## How one kind of person shops. Things that only look like people borrow these too,
## so a habit alone never gives anyone away.

enum Payment { EITHER, CARD, CASH }

const FOLDER: String = "res://data/customers"

@export var id: StringName
@export var personality: String
## How often this kind turns up.
@export var weight: float = 1.0
@export var walk_speed: float = 1.35

@export_group("Shopping")
@export var min_items: int = 1
@export var max_items: int = 3
## Dollars.
@export var budget: int = 20
## Product categories, or ids, they look for first.
@export var likes: Array[StringName] = []
@export var like_bonus: float = 4.0
## Seconds spent reading the label of each thing.
@export var inspect_seconds: float = 1.6
@export_range(0.0, 1.0) var change_mind_chance: float = 0.12
@export_range(0.0, 1.0) var drop_chance: float = 0.04
## Whether they pick up what they dropped.
@export_range(0.0, 1.0) var tidy_chance: float = 0.6
## Chance of only paying for fuel.
@export_range(0.0, 1.0) var fuel_chance: float = 0.15

@export_group("At the till")
## Seconds they wait to be served.
@export var patience: float = 80.0
## Seconds they stand in line behind someone else.
@export var queue_patience: float = 110.0
@export var payment: Payment = Payment.EITHER


static func load_all() -> Array[CustomerProfile]:
	var found: Array[CustomerProfile] = []
	for file: String in ResourceLoader.list_directory(FOLDER):
		var profile: CustomerProfile = load(FOLDER.path_join(file)) as CustomerProfile
		if profile != null:
			found.append(profile)
	return found


func get_demand(product: ProductData) -> float:
	var is_liked: bool = likes.has(product.category) or likes.has(product.id)
	return product.buy_weight * (like_bonus if is_liked else 1.0)
