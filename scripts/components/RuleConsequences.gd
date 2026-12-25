class_name RuleConsequences
extends AudioStreamPlayer
## Makes the store itself react when a house rule is broken.


func _ready() -> void:
	EventBus.house_rule_broken.connect(_on_house_rule_broken)


func _on_house_rule_broken(rule: HouseRule) -> void:
	if rule.sound != null:
		stream = rule.sound
		play()
	if rule.disturbance != &"":
		ShiftManager.set_disturbance(rule.disturbance, true)
		var tween: Tween = create_tween()
		tween.tween_interval(rule.disturbance_seconds)
		tween.tween_callback(ShiftManager.set_disturbance.bind(rule.disturbance, false))
