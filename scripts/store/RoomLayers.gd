class_name RoomLayers
extends Node3D
## Puts every piece of the building on its own room's visual layer, so that a lamp's cull mask can
## keep it from shining through walls without the cost of a shadow.

## Visual layers 5 to 12. Everything that moves stays on layers 1 to 3, which all lamps light.
const SHOP: int = 16
const HALL: int = 32
const TOILET: int = 64
const OFFICE: int = 128
const STORAGE: int = 256
const COLD: int = 512
const OUTSIDE: int = 1024
const STAFF: int = 2048

## How the name of a piece ends, longest first.
const ROOMS: Dictionary[String, int] = {
	"_storage_rear": STORAGE, "_storage": STORAGE, "_toilet": TOILET, "_office": OFFICE,
	"_cold": COLD, "_hall": HALL, "_staff": STAFF,
}

@export var shop_models: Array[Node3D] = []


func _ready() -> void:
	for model: Node in get_children():
		var layer: int = SHOP if shop_models.has(model) else OUTSIDE
		for piece: Node in model.find_children("*", "MeshInstance3D", true, false):
			(piece as MeshInstance3D).layers = _find_room(String(piece.name), layer)


static func _find_room(piece: String, otherwise: int) -> int:
	for ending: String in ROOMS:
		if piece.ends_with(ending):
			return ROOMS[ending]
	return otherwise
