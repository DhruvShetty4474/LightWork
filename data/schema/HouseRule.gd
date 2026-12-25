class_name HouseRule
extends Resource
## Base store rule that isn't tied to an entity. Duplicated for each session.

@export var id: StringName
## Always in the Rule Book, instead of being picked at random.
@export var always: bool = false
@export_multiline var text: String
@export var is_strike: bool = false
@export var pay_penalty: int = 10
@export var broken_message: String

@export_group("When broken")
## What goes wrong in the store. See DisturbanceAbility for the kinds.
@export var disturbance: StringName = &""
@export var disturbance_seconds: float = 4.0
@export var sound: AudioStream


## Roll any random details before the session begins.
func prepare(_rng: RandomNumberGenerator) -> void:
	pass


func get_text() -> String:
	return text


## Connect to EventBus here.
func begin() -> void:
	pass


## Called on every in-game minute.
func check(_total_minutes: int) -> void:
	pass


func break_rule() -> void:
	EventBus.message_shown.emit(broken_message)
	EventBus.house_rule_broken.emit(self)
	if is_strike:
		EventBus.rule_violated.emit(id)
	else:
		ShiftManager.add_pay(-pay_penalty)
