class_name CCTVCamera
extends Node3D
## Place and aim this node (-Z is forward). It renders into its own SubViewport.

const GROUP: StringName = &"cctv_cameras"

@export var camera_index: int = 1
@export var camera_label: String = "CAM"

@onready var viewport: SubViewport = $SubViewport
@onready var camera: Camera3D = $SubViewport/Camera3D


func _ready() -> void:
	# A SubViewport breaks transform inheritance, so copy it across.
	camera.global_transform = global_transform
	camera.cull_mask &= ~EntityVisual.LAYER_EYE_ONLY


func get_feed() -> ViewportTexture:
	return viewport.get_texture()


## True when the point is in frame and not behind anything.
func covers(point: Vector3) -> bool:
	if not camera.is_position_in_frustum(point):
		return false
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(global_position, point, 1)
	return get_world_3d().direct_space_state.intersect_ray(query).is_empty()


## Where something this tall standing at the point is in the picture, from 0 to 1.
func get_box(feet: Vector3, height: float) -> Rect2:
	var top: Vector2 = camera.unproject_position(feet + Vector3.UP * (height + 0.1))
	var bottom: Vector2 = camera.unproject_position(feet)
	var half_width: float = maxf(absf(bottom.y - top.y) * 0.3, 8.0)
	var box: Rect2 = Rect2(top, Vector2.ZERO).expand(bottom).grow_individual(half_width, 0.0, half_width, 0.0)
	var size: Vector2 = viewport.size
	return Rect2(box.position / size, box.size / size)


func render_frame() -> void:
	camera.global_transform = global_transform
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
