class_name LoopSource
extends AudioStreamPlayer3D
## A machine that hums in one place, muffled by walls. Dies with the power if it runs on it.

@export var needs_power: bool = false
@export var fade_seconds: float = 0.6

var _loudness: float = 0.0


func _ready() -> void:
	_loudness = volume_db
	AudioManager.track(self)
	play(randf() * stream.get_length())
	if needs_power:
		EventBus.disturbance_changed.connect(_on_disturbance_changed)


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind != &"blackout":
		return
	var tween: Tween = create_tween()
	var target: float = AudioManager.SILENT_DB if is_active else _loudness
	tween.tween_method(
		func(volume: float) -> void: AudioManager.set_tracked_volume(self, volume),
		_loudness if is_active else AudioManager.SILENT_DB, target, fade_seconds
	)
