class_name StationClock
extends Node3D
## The clock on the price sign. It keeps the shift's time.


func _ready() -> void:
	EventBus.clock_changed.connect(_show)
	EventBus.shift_started.connect(_show.bind(0, 0))


func _show(hour: int, minute: int) -> void:
	for label: Node in get_children():
		(label as Label3D).text = "%02d:%02d" % [hour, minute]
