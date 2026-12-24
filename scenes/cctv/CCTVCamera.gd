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


func get_feed() -> ViewportTexture:
	return viewport.get_texture()


func render_frame() -> void:
	camera.global_transform = global_transform
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
