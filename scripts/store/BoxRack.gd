@tool
class_name BoxRack
extends Node3D
## Marks where delivered boxes stand on a storage rack. Origin: floor, middle of the front edge.

@export var tiers: PackedFloat32Array = [0.158, 0.708, 1.258, 1.798]
@export var columns: int = 3
@export var pitch: float = 0.5
@export var inset: float = 0.23
@export var spot_group: StringName = &"box_spots"


func _enter_tree() -> void:
	if get_child_count() > 0 or Engine.is_editor_hint():
		return
	# The easiest shelves to reach fill up first.
	for tier: int in [1, 2, 0, 3]:
		for column: int in columns:
			if tier >= tiers.size():
				continue
			var spot: Marker3D = Marker3D.new()
			spot.position = Vector3((column - (columns - 1) * 0.5) * pitch, tiers[tier], -inset)
			spot.add_to_group(spot_group)
			add_child(spot)
