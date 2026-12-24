class_name Door
extends AnimatableBody3D
## Hinged door. The node origin is the hinge; the panel extends along local +X.
## It swings away from whoever opens it, unless opens_to_front is set.

@export var open_angle_degrees: float = 95.0
@export var swing_seconds: float = 0.5
## Always swing toward local +Z, like a fridge door.
@export var opens_to_front: bool = false
@export var panel_material: Material

var is_open: bool = false

var _closed_yaw: float = 0.0
var _tween: Tween

@onready var panel: MeshInstance3D = $Panel
@onready var interactable: Interactable = $Interactable
@onready var sound: AudioStreamPlayer3D = $Sound


func _ready() -> void:
	_closed_yaw = rotation.y
	if panel_material != null:
		panel.material_override = panel_material
	interactable.interacted.connect(_on_interacted)


func _on_interacted(player: Node3D) -> void:
	is_open = not is_open
	var yaw: float = _closed_yaw
	if is_open:
		var side: float = 1.0 if to_local(player.global_position).z > 0.0 else -1.0
		if opens_to_front:
			side = -1.0
		yaw += deg_to_rad(open_angle_degrees) * side
	interactable.prompt_text = "Close door" if is_open else "Open door"
	sound.play()
	if _tween != null:
		_tween.kill()
	_tween = create_tween().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	_tween.set_trans(Tween.TRANS_SINE).tween_property(self, "rotation:y", yaw, swing_seconds)
