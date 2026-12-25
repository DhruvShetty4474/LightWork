extends TestSuite
## Several people at once, and the things that pass for people.


func run() -> void:
	speed_up(10.0)
	await _crowd()
	await _disguises()


## Three at once: nobody inside anybody, everyone through the till.
func _crowd() -> void:
	var visits: Array[Encounter] = []
	for i: int in 3:
		visits.append(make_encounter(human))
		await wait(3.0)
	var overlap: float = 0.0
	var served: int = 0
	var left: float = 260.0
	while served < 3 and left > 0.0:
		await get_tree().process_frame
		var delta: float = get_process_delta_time()
		left -= delta
		for a: Encounter in visits:
			for b: Encounter in visits:
				if a != b and is_instance_valid(a.entity) and is_instance_valid(b.entity) \
						and a.entity.global_position.distance_to(b.entity.global_position) < 0.35:
					overlap += delta
		for visit: Encounter in visits:
			if visit.outcome == Encounter.Outcome.NONE and visit.entity.is_waiting:
				visit.last_action = Responses.SERVE
				visit._finish(Encounter.Outcome.HANDLED)
		served = visits.filter(func(visit: Encounter) -> bool: return visit.outcome == Encounter.Outcome.HANDLED).size()
		if visits.all(func(visit: Encounter) -> bool: return visit.outcome != Encounter.Outcome.NONE):
			break
	check(served == 3, "all three get served: %s" % [visits.map(func(visit: Encounter) -> String: return "%s %s" % [Encounter.Outcome.keys()[visit.outcome], visit.last_action])])
	check(overlap < 3.0, "they keep out of each other (%.1f s overlapping)" % overlap)
	await wait_until(func() -> bool: return get_tree().get_nodes_in_group(&"entities").is_empty(), 40.0)
	_tidy_up()
	await wait_physics(3)


## Everything that passes for a customer runs the same errands.
func _disguises() -> void:
	for resource: Resource in load_folder("res://data/entities"):
		var data: EntityData = resource as EntityData
		if not data.is_customer():
			continue
		var encounter: Encounter = make_encounter(data, "commuter")
		var entity: Entity = encounter.entity
		check(await wait_until(func() -> bool: return entity.is_waiting, 150.0), "%s shops and queues like anybody, got to %s" % [data.id, CustomerBehaviour.Step.keys()[(entity.behaviour as CustomerBehaviour)._step] if is_instance_valid(entity) else "the door"])
		encounter.is_noticed = true
		encounter.last_action = Responses.REFUSE
		encounter._finish(Encounter.Outcome.HANDLED)
		await wait_until(func() -> bool: return get_tree().get_nodes_in_group(&"entities").is_empty(), 60.0)
		_tidy_up()
		await wait_physics(3)
