class_name SoundData
extends Resource
## One noise the game can make, by id. Files in data/sounds are found automatically.

@export var id: StringName
## Recordings of the same thing. A different one each time.
@export var streams: Array[AudioStream] = []
@export var bus: StringName = &"SFX"
@export_range(-40.0, 12.0) var volume_db: float = 0.0
## Decibels of random difference either way.
@export var volume_variation: float = 1.0
@export var pitch: float = 1.0
## Share of random difference either way.
@export_range(0.0, 0.5) var pitch_variation: float = 0.05
@export_range(0.0, 1.0) var chance: float = 1.0

@export_group("Space")
## Metres. Nothing is heard beyond it.
@export var max_distance: float = 18.0
## Size of the source: larger carries further.
@export var unit_size: float = 3.0
@export var attenuation: AudioStreamPlayer3D.AttenuationModel = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
## Walls between it and the player muffle it.
@export var is_occluded: bool = true

@export_group("Limits")
## When every voice is busy, a higher number takes over a lower one.
@export_range(0, 10) var priority: int = 5
@export var max_instances: int = 4
## Seconds before it may play again.
@export var cooldown: float = 0.0

@export_group("Loop")
@export var is_loop: bool = false
@export var fade_in_seconds: float = 1.0
@export var fade_out_seconds: float = 1.5
