class_name CameraCheckRule
extends HouseRule
## The player must switch the monitor at least once an hour.

var _checked: bool = false


func begin() -> void:
	EventBus.camera_switched.connect(_on_camera_switched)
	EventBus.hour_changed.connect(_on_hour_changed)


func _on_camera_switched(_label: String) -> void:
	_checked = true


func _on_hour_changed(_hour: int) -> void:
	if not _checked:
		break_rule()
	_checked = false
