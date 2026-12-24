class_name CCTVMonitor
extends StaticBody3D
## Counter-top monitor. Shows one CCTVCamera at a time; interact to switch or report.

const CLEAR_NOISE: float = 0.08
const JAMMED_NOISE: float = 0.6
const WATCH_DISTANCE: float = 3.0

@export_range(1.0, 30.0) var feed_fps: float = 10.0

var _cameras: Array[CCTVCamera] = []
var _current: int = 0
var _frame_timer: float = 0.0

@onready var screen: MeshInstance3D = $Screen
@onready var label: Label3D = $CameraLabel
@onready var interactable: Interactable = $Interactable


func _ready() -> void:
	interactable.interacted.connect(_on_interacted)
	interactable.alt_interacted.connect(
		func(_player: Node3D) -> void: EventBus.player_action.emit(Responses.REPORT, null)
	)
	EventBus.disturbance_changed.connect(_on_disturbance_changed)
	_setup_cameras.call_deferred()


func _process(delta: float) -> void:
	if _cameras.is_empty():
		return
	_frame_timer -= delta
	if _frame_timer <= 0.0:
		_frame_timer = 1.0 / feed_fps
		_cameras[_current].render_frame()


## True when the player is looking at the monitor and the shown camera covers the entity.
## An entity that cameras can't see still counts: its absence is the clue.
func is_player_watching(player: Player, entity: Entity) -> bool:
	if _cameras.is_empty():
		return false
	if player.global_position.distance_to(global_position) > WATCH_DISTANCE:
		return false
	return (
		player.sees_point(screen.global_position + global_basis.z * 0.05, 0.8)
		and _cameras[_current].covers(entity.get_eye_point())
	)


func show_camera(index: int) -> void:
	_current = wrapi(index, 0, _cameras.size())
	var active: CCTVCamera = _cameras[_current]
	(screen.material_override as ShaderMaterial).set_shader_parameter("feed", active.get_feed())
	label.text = "CAM %02d  %s" % [active.camera_index, active.camera_label]
	_frame_timer = 0.0


func _setup_cameras() -> void:
	for node: Node in get_tree().get_nodes_in_group(CCTVCamera.GROUP):
		_cameras.append(node as CCTVCamera)
	_cameras.sort_custom(
		func(a: CCTVCamera, b: CCTVCamera) -> bool: return a.camera_index < b.camera_index
	)
	if _cameras.is_empty():
		label.text = "NO SIGNAL"
		interactable.can_interact = false
		return
	show_camera(0)


func _on_interacted(_player: Node3D) -> void:
	show_camera(_current + 1)
	EventBus.camera_switched.emit(label.text)


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"cameras":
		(screen.material_override as ShaderMaterial).set_shader_parameter(
			"noise_amount", JAMMED_NOISE if is_active else CLEAR_NOISE
		)
