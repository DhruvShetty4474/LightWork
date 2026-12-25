extends TestSuite
## Every entity: its look, sounds and powers, being dealt with, and failing to be.


func run() -> void:
	speed_up(3.0)
	await stand(Vector3(-5.75, 0.05, -7.45), Vector3(0.0, 1.0, -3.0))
	for resource: Resource in load_folder("res://data/entities"):
		await _check_entity(resource as EntityData)


func _check_entity(data: EntityData) -> void:
	_check_data(data)
	var met: Array[String] = []
	var note: Callable = func(entity: EntityData, what: String, _product: ProductData) -> void:
		if entity == data:
			met.append(what)
	EventBus.entity_meddled.connect(note)
	var encounter: Encounter = make_encounter(data)
	var entity: Entity = encounter.entity
	director.active.clear()
	EventBus.entity_observed.emit(data, &"seen")
	await wait_physics(4)
	check(entity.visual.has_body() or data.id == &"the_hum", "%s has a body" % data.id)
	var tricks: int = 0
	for ability: EntityAbility in entity.abilities:
		if not (ability is ProductAbility or ability is DoorAbility):
			continue
		tricks += 1
		if data.id == &"shelf_crawler" or data.id == &"long_arm" or data.id == &"stock_thing":
			entity.global_position = Vector3(0.5, 0.0, -3.35)
		var seen: int = met.size()
		for i: int in 400:
			ability.tick(entity, player, 0.5)
			if met.size() > seen:
				break
		check(met.size() > seen, "%s's trick works: %s" % [data.id, ability.get("what")])
		await wait_physics(3)
	check(tricks > 0 or data.is_customer(), "%s does something to the store" % data.id)
	if tricks > 0:
		check((Diary.entries[data.id]["changes"] as Array).size() == tricks, "%s's tricks are in the diary" % data.id)
		check(Diary.get_pages().any(func(page: String) -> bool: return not met.is_empty() and page.contains(met[0])), "and can be read there")
	EventBus.entity_meddled.disconnect(note)
	_check_attack(encounter)
	await wait(1.4)
	check(not is_instance_valid(entity), "%s is gone after its attack" % data.id)
	for kind: StringName in [&"lights", &"blackout", &"cameras", &"flashlight", &"slow"]:
		check(not ShiftManager.is_disturbed(kind), "%s leaves no %s trouble behind" % [data.id, kind])
	await _check_handled(data)
	for node: Node in get_tree().get_nodes_in_group(Carryable.GROUP):
		if node is Product:
			node.queue_free()
	await wait_physics(2)


func _check_data(data: EntityData) -> void:
	check(data.facts.size() >= 4, "%s has enough for a diary page" % data.id)
	check(data.variants.size() >= 2, "%s has rules that can change" % data.id)
	check(not data.identify_text.is_empty() and not data.consequence_text.is_empty(), "%s's rule is complete" % data.id)
	check(data.attack_sound != null, "%s screams" % data.id)
	if not data.is_customer():
		check(data.loop_sound != null and data.alert_sound != null, "%s can be heard coming" % data.id)


func _check_attack(encounter: Encounter) -> void:
	var id: StringName = encounter.get_data().id
	ShiftManager.strikes = 0
	encounter.is_noticed = true
	encounter._finish(Encounter.Outcome.ATTACKED)
	check(ShiftManager.strikes == 1, "%s's attack is one strike" % id)
	ShiftManager.strikes = 0
	check(int(Diary.entries[id]["failed"]) > 0, "%s's attack is in the diary" % id)


## Doing what tonight's rule says ends it, for each version of the rule.
func _check_handled(data: EntityData) -> void:
	for variant: EntityVariant in data.variants:
		var encounter: Encounter = make_encounter(data)
		encounter.planned.variant = variant
		encounter.is_noticed = true
		encounter.entity.is_waiting = true
		var strikes: int = ShiftManager.strikes
		if Responses.INSTANT.has(variant.correct):
			EventBus.player_action.emit(variant.correct, null if variant.correct in [Responses.RING_BELL, Responses.BREAKER, Responses.REPORT] else encounter.entity)
			check(encounter.outcome == Encounter.Outcome.HANDLED, "%s goes when told: %s" % [data.id, variant.correct])
		else:
			check(Responses.HELD.has(variant.correct) or variant.correct == Responses.IGNORE, "%s's answer '%s' is one the game knows" % [data.id, variant.correct])
			encounter._finish(Encounter.Outcome.HANDLED)
		check(ShiftManager.strikes == strikes, "%s costs nothing when handled" % data.id)
		if is_instance_valid(encounter.entity):
			encounter.entity.free()
		await wait_physics(2)
