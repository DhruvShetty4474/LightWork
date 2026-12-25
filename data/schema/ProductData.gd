class_name ProductData
extends Resource
## One thing the store sells. Files in data/products are found automatically.

enum Use {
	NONE,
	EAT,  ## Gives stamina back.
	ENERGY,  ## Longer sprints for a while.
	CALM,  ## Settles the nerves.
	BATTERY,  ## Recharges the flashlight.
	CLEAN,  ## Wipes up a spill.
	SPILL,  ## Makes one.
}

const FOLDER: String = "res://data/products"

@export var id: StringName
@export var display_name: String
@export var brand: String
@export var category: StringName = &"food"
@export_multiline var description: String
@export var price: int = 2

@export_group("Body")
@export var mesh: Mesh
@export var size: Vector3 = Vector3(0.1, 0.1, 0.1)
## Its picture in assets/textures/products.png, counted in rows of eight.
@export var label_cell: int = 0
@export var is_round: bool = false
## Kilograms.
@export var weight: float = 0.3
## Decides the noises it makes: bag, box, can, bottle, jug or small.
@export var handling: StringName = &"box"
## Breaks and spills when it lands hard.
@export var is_fragile: bool = false
@export_range(0.0, 1.0) var bounce: float = 0.1
@export_range(0.0, 1.0) var friction: float = 0.8

@export_group("Storage")
## dry, candy, cold, frozen or auto
@export var shelf_type: StringName = &"dry"
@export var is_stackable: bool = false
## The most one shelf holds. Small shelves hold less.
@export var max_stock: int = 24
@export var box_quantity: int = 12

@export_group("Use")
@export var use: Use = Use.NONE
@export var use_seconds: float = 1.4
## How many times it can be used before it is gone.
@export var uses: int = 1

@export_group("Demand")
@export var buy_weight: float = 1.0
## Whether things that aren't customers may touch it.
@export var entities_can_move: bool = true


static func load_all() -> Array[ProductData]:
	var found: Array[ProductData] = []
	for file: String in ResourceLoader.list_directory(FOLDER):
		var product: ProductData = load(FOLDER.path_join(file)) as ProductData
		if product != null:
			found.append(product)
	return found


func use_verb() -> String:
	match use:
		Use.EAT:
			return "Eat"
		Use.ENERGY, Use.CALM:
			return "Drink" if category == &"drink" else "Use" if category == &"auto" else "Eat"
		Use.BATTERY:
			return "Load into flashlight"
		Use.SPILL:
			return "Pour out"
	return ""
