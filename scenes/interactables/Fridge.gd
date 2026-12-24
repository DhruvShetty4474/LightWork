@tool
class_name Fridge
extends Node3D
## One glass-door drinks fridge. Change stock_seed for a different selection.

@export var stock_seed: int = 1
@export var drinks: ShelfStock.Shape = ShelfStock.Shape.BOTTLE


# Runs before the stock child's _ready, so the values arrive in time.
func _enter_tree() -> void:
	var stock: ShelfStock = $Stock
	stock.stock_seed = stock_seed
	stock.shape = drinks
