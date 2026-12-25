class_name CCTVMonitor
extends StaticBody3D
## Counter-top monitor. Shows one CCTVCamera at a time; interact to switch or report.

const CLEAR_NOISE: float = 0.08
const JAMMED_NOISE: float = 0.6
const WATCH_DISTANCE: float = 3.0
## Beyond this the picture is too small to be worth drawing.
const DRAW_DISTANCE: float = 8.0
const MOTION_CHECK_SECONDS: float = 0.5

@export_range(1.0, 30.0) var feed_fps: float = 10.0

var _cameras: Array[CCTVCamera] = []
var _current: int = 0
var _frame_timer: float = 0.0
var _motion_timer: float = 0.0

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
	if _frame_timer <= 0.0 and _is_on_screen():
		_frame_timer = 1.0 / feed_fps
		_cameras[_current].render_frame()
		_update_motion_box()
	_motion_timer -= delta
	if _motion_timer <= 0.0:
		_motion_timer = MOTION_CHECK_SECONDS
		_update_label()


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
	_update_label()
	_frame_timer = 0.0


func _is_on_screen() -> bool:
	var view: Camera3D = get_viewport().get_camera_3d()
	return (
		view != null
		and view.global_position.distance_to(screen.global_position) < DRAW_DISTANCE
		and view.is_position_in_frustum(screen.global_position)
	)


## Names the shown camera, and any other one that has picked something up.
func _update_label() -> void:
	if _cameras.is_empty():
		return
	label.text = _get_name(_cameras[_current])
	for i: int in _cameras.size():
		if i != _current and _find_motion(_cameras[i]) != null:
			label.text += "\nMOTION  CAM %02d" % _cameras[i].camera_index
			return


## Frames whatever the shown camera has picked up, like a real recorder does.
func _update_motion_box() -> void:
	var entity: Entity = _find_motion(_cameras[_current])
	var box: Rect2 = Rect2()
	if entity != null:
		box = _cameras[_current].get_box(entity.global_position, entity.data.appearance.height)
	(screen.material_override as ShaderMaterial).set_shader_parameter(
		"motion_box", Vector4(box.position.x, box.position.y, box.end.x, box.end.y)
	)


func _find_motion(security_camera: CCTVCamera) -> Entity:
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		var entity: Entity = node as Entity
		if entity.visible_to_camera and security_camera.covers(entity.get_eye_point()):
			return entity
	return null


func _get_name(security_camera: CCTVCamera) -> String:
	return "CAM %02d  %s" % [security_camera.camera_index, security_camera.camera_label]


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
	EventBus.camera_switched.emit(_get_name(_cameras[_current]))


func _on_disturbance_changed(kind: StringName, is_active: bool) -> void:
	if kind == &"cameras":
		(screen.material_override as ShaderMaterial).set_shader_parameter(
			"noise_amount", JAMMED_NOISE if is_active else CLEAR_NOISE
		)
