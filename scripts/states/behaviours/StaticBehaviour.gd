class_name StaticBehaviour
extends EntityBehaviour
## Stays where it appeared, facing the player.

## Throws itself at the glass once dangerous, making this noise.
@export var bang_sound: AudioStream
@export var bang_seconds: float = 2.2

var _until_bang: float = 0.0


func tick(entity: Entity, player: Player, delta: float, dangerous: bool) -> void:
	entity.face(player.global_position)
	_until_bang -= delta
	if dangerous and bang_sound != null and _until_bang <= 0.0:
		_until_bang = bang_seconds * randf_range(0.4, 1.3)
		entity.visual.lunge()
		entity.sounds.play_once(bang_sound, randf_range(0.45, 0.6), 2.0)
