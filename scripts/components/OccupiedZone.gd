class_name OccupiedZone
extends Area3D
## A room something uses for a while. It is really in there, the cameras show it, and walking in
## on it ends with the lights out. Driven by ForbiddenZoneRule.

const ENTITY_SCENE: PackedScene = preload("res://scenes/npcs/Entity.tscn")
## Time to get out if you were already inside when it came.
const GRACE_SECONDS: float = 8.0
const INTRUSION_SECONDS: float = 0.6
const DARK_SECONDS: float = 1.1

@export var slam_sound: AudioStream

var _rule: ForbiddenZoneRule
var _occupant: Entity
var _grace: float = 0.0
var _inside: float = 0.0


func _ready() -> void:
	EventBus.zone_occupied.connect(_on_zone_occupied)
	EventBus.shift_ended.connect(func(_survived: bool) -> void: _vacate())


func _physics_process(delta: float) -> void:
	if _occupant == null:
		return
	var player: Player = get_tree().get_first_node_in_group(&"player") as Player
	var is_intruding: bool = has_overlapping_bodies()
	_occupant.tick(player, delta, is_intruding)
	_grace -= delta
	_inside = _inside + delta if is_intruding and _grace <= 0.0 else 0.0
	if _inside >= INTRUSION_SECONDS:
		_spring(player)


func _on_zone_occupied(rule: ForbiddenZoneRule, is_occupied: bool) -> void:
	if not is_in_group(rule.zone_group):
		return
	if not is_occupied:
		_vacate()
		return
	_rule = rule
	_inside = 0.0
	_grace = 0.0
	_occupant = ENTITY_SCENE.instantiate() as Entity
	_occupant.setup(PlannedEncounter.new(rule.occupant, null, 0))
	add_child(_occupant)
	_occupant.appear(get_tree().get_first_node_in_group(&"player") as Player)
	if has_overlapping_bodies():
		_grace = GRACE_SECONDS
		EventBus.message_shown.emit("The room is taken now. Get out.")


func _vacate() -> void:
	if _occupant != null:
		_occupant.leave()
		_occupant = null


## The door slams, the lights die, and it is no longer where it was standing.
func _spring(player: Player) -> void:
	var occupant: Entity = _occupant
	_occupant = null
	ShiftManager.set_disturbance(&"blackout", true)
	occupant.stop()
	occupant.sounds.play_once(slam_sound, 0.5, 8.0)
	var tween: Tween = create_tween()
	tween.tween_interval(DARK_SECONDS)
	tween.tween_callback(occupant.attack.bind(player))
	tween.tween_interval(Entity.ATTACK_SECONDS)
	tween.tween_callback(EventBus.player_hurt.emit)
	tween.tween_callback(_rule.break_rule)
	tween.tween_interval(DARK_SECONDS)
	tween.tween_callback(ShiftManager.set_disturbance.bind(&"blackout", false))
