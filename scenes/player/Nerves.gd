class_name Nerves
extends Node
## How frightened the clerk is, from 0 to 1. Something close, the dark and bad news raise it;
## light, quiet and a cold drink bring it down. It never punishes the player by itself.

@export var near_distance: float = 9.0
@export var rise_seconds: float = 7.0
@export var settle_seconds: float = 45.0
@export var hurt_jump: float = 0.45

var fear: float = 0.0

var _shown: float = -1.0

@onready var player: Player = owner as Player


func _ready() -> void:
	EventBus.player_hurt.connect(func() -> void: startle(hurt_jump))
	EventBus.house_rule_broken.connect(func(_rule: HouseRule) -> void: startle(0.15))


func _process(delta: float) -> void:
	var target: float = get_threat()
	if target > fear:
		fear = minf(fear + delta / rise_seconds, target)
	else:
		fear = maxf(fear - delta / settle_seconds, target)
	if absf(fear - _shown) > 0.01:
		_shown = fear
		EventBus.fear_changed.emit(fear)


func startle(amount: float) -> void:
	fear = minf(fear + amount, 1.0)


func calm(amount: float) -> void:
	fear = maxf(fear - amount, 0.0)


## What there is to be afraid of right now.
func get_threat() -> float:
	var threat: float = 0.0
	for node: Node in get_tree().get_nodes_in_group(&"entities"):
		var entity: Entity = node as Entity
		if entity.data == null or entity.data.is_customer() or not entity.visible_to_eye:
			continue
		var distance: float = entity.global_position.distance_to(player.global_position)
		var closeness: float = clampf(1.0 - distance / near_distance, 0.0, 1.0)
		threat = maxf(threat, closeness * (1.0 if entity.visual.is_dangerous else 0.55))
	if ShiftManager.is_disturbed(&"blackout"):
		threat = maxf(threat, 0.35)
	return threat
