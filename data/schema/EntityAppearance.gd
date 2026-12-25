class_name EntityAppearance
extends Resource
## How an entity looks, moves and lights the room around it. Built by EntityVisual.

enum Motion {
	CAPTURED,  ## Moves like the person whose movement was recorded.
	POSED,  ## Stands frozen in a pose, and in a different one whenever it has moved.
	FLOATING,  ## Hangs in the air and sways.
	CRAWLING,  ## Scuttles on its arms.
}

## Models from tools/blender. One is picked at random; none means it has no body.
@export var bodies: Array[PackedScene] = []
@export var motion: Motion = Motion.CAPTURED
## Clips from assets/models/entities/motion.res. One of each is picked at random.
@export var idle_clips: Array[StringName] = [&"idle", &"idle_bus", &"idle_lady", &"idle_strong", &"idle_old"]
@export var walk_clips: Array[StringName] = [&"walk", &"walk_b"]
## Poses held per second, for things that move in jerks. 0 is smooth.
@export var jerk_rate: float = 0.0
## Plays its walk in reverse while moving forward.
@export var walks_backwards: bool = false
## Goes about its business as if nobody were there, until it turns dangerous.
@export var ignores_player: bool = false
@export var height: float = 1.75
## Picks ordinary clothes, hair and height at random, so the look gives nothing away.
@export var random_clothes: bool = false
@export var glides: bool = false
## Pitch of its footsteps. 0 makes none.
@export var step_pitch: float = 0.0
## Sideways lean of the head, in radians.
@export var head_tilt: float = 0.0
@export_range(0.1, 1.0) var alpha: float = 1.0
@export_range(0.0, 1.0) var static_amount: float = 0.0
@export var eyes_glow_when_lit: bool = false

@export_group("Light")
@export var light_color: Color = Color.WHITE
## 0 gives off no light at all.
@export var light_energy: float = 0.0
@export var light_range: float = 3.5
@export_range(0.0, 1.0) var light_flicker: float = 0.0
