class_name ShelfUnit
extends Node3D
## A piece of furniture with several shelves. Splits itself into ProductShelf bays.
## Origin: bottom centre of the back. +X runs along it and +Z points at the shopper.

## dry, candy, cold, frozen or auto
@export var shelf_type: StringName = &"dry"
@export var length: float = 3.0
@export var depth: float = 0.35
@export var bays: int = 3
## Height of each shelf surface.
@export var tiers: PackedFloat32Array = [0.24, 0.69, 1.14]
## Free height above the topmost shelf.
@export var top_clearance: float = 0.5
@export_range(0.0, 1.0) var low_share: float = 0.34
## Lit from inside, like a fridge.
@export var is_lit: bool = false
## Only stock products handled this way, such as bag. Empty takes any that fit.
@export var only_handling: StringName = &""

var shelves: Array[ProductShelf] = []


func _ready() -> void:
	var width: float = length / bays
	for tier: int in tiers.size():
		var above: float = tiers[tier + 1] - 0.05 if tier + 1 < tiers.size() else tiers[tier] + top_clearance
		for bay: int in bays:
			var shelf: ProductShelf = ProductShelf.new()
			add_child(shelf)
			shelf.position = Vector3((bay + 0.5) * width - length * 0.5, tiers[tier], 0.0)
			shelf.setup(
				StringName("%s_%d_%d" % [_unit_name(), tier + 1, bay + 1]), shelf_type,
				Vector3(width - 0.03, above - tiers[tier], depth), is_lit
			)
			shelf.low_share = low_share
			shelf.only_handling = only_handling
			shelf.door = get_parent().get_node_or_null("Door") as Door
			shelves.append(shelf)
	add_to_group(&"shelf_units")


func _unit_name() -> String:
	return String(get_parent().name if name == &"Shelves" else name).to_snake_case()
