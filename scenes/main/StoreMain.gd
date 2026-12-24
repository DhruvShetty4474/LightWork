extends Node3D
## Entry point for a night: hands the shift data to ShiftManager.

@export var shift: ShiftData


func _ready() -> void:
	ShiftManager.start_shift(shift)
