class_name SessionGenerator
## Builds a random SessionPlan before the shift starts.

const ENTITY_DIR: String = "res://data/entities"
const HOUSE_RULE_DIR: String = "res://data/house_rules"
## Entities from the previous session are less likely to come straight back.
const REPEAT_WEIGHT: float = 0.3


## Only entities switched on in the roster take part, unless everyone is asked for, as the tests do.
static func generate(
	shift: ShiftData, seed_value: int, previous: SessionPlan = null, everyone: bool = false
) -> SessionPlan:
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = seed_value
	var plan: SessionPlan = SessionPlan.new()
	plan.seed_value = seed_value
	plan.shift = shift
	_pick_lineup(plan, shift, rng, previous, load_entities() if everyone else load_enabled_entities())
	_schedule(plan, shift, rng)
	_pick_house_rules(plan, shift, rng)
	_write_rules(plan, rng)
	_write_notes(plan, rng)
	_pick_products(plan, shift, rng)
	_pick_events(plan, shift, rng)
	return plan


static func load_entities() -> Array[EntityData]:
	var found: Array[EntityData] = []
	for file: String in ResourceLoader.list_directory(ENTITY_DIR):
		var entity: EntityData = load(ENTITY_DIR.path_join(file)) as EntityData
		if entity != null:
			found.append(entity)
	return found


static func load_enabled_entities() -> Array[EntityData]:
	var roster: EntityRoster = load(EntityRoster.PATH) as EntityRoster
	return load_entities().filter(roster.allows)


static func _pick_lineup(
	plan: SessionPlan,
	shift: ShiftData,
	rng: RandomNumberGenerator,
	previous: SessionPlan,
	pool: Array[EntityData]
) -> void:
	# Rolling a bias per category is what makes one night ghostly and another alien.
	var bias: Dictionary[int, float] = {}
	for category: int in EntityData.Category.values():
		bias[category] = rng.randf_range(0.15, 1.5)
	var count: int = mini(rng.randi_range(shift.min_entities, shift.max_entities), pool.size())
	while plan.lineup.size() < count:
		var weights: PackedFloat32Array = []
		for entity: EntityData in pool:
			var weight: float = entity.weight * bias[entity.category]
			if entity.is_customer():
				weight *= shift.disguise_weight
			if previous != null and previous.lineup.has(entity):
				weight *= REPEAT_WEIGHT
			weights.append(weight)
		var chosen: EntityData = pool.pop_at(rng.rand_weighted(weights))
		plan.lineup.append(chosen)
		plan.variants[chosen.id] = chosen.variants[rng.randi() % chosen.variants.size()]


static func _schedule(plan: SessionPlan, shift: ShiftData, rng: RandomNumberGenerator) -> void:
	var aliens: Array[EntityData] = []
	var hauntings: Array[EntityData] = []
	for entity: EntityData in plan.lineup:
		(aliens if entity.is_customer() else hauntings).append(entity)

	var customer_count: int = rng.randi_range(shift.min_customers, shift.max_customers)
	var customer_times: Array[int] = _random_times(customer_count, shift.customer_gap, shift, rng)
	_assign(plan, _roll_encounters(aliens, floori(customer_count / 2.0), rng), customer_times, rng)
	for minute: int in customer_times:
		_add(plan, shift.human, shift.human.variants[0], minute, rng)

	var haunting_list: Array[EntityData] = _roll_encounters(hauntings, shift.max_hauntings, rng)
	var haunting_times: Array[int] = _random_times(
		haunting_list.size(), shift.haunting_gap, shift, rng
	)
	_assign(plan, haunting_list, haunting_times, rng)
	plan.encounters.sort_custom(
		func(a: PlannedEncounter, b: PlannedEncounter) -> bool: return a.minute < b.minute
	)


## Everyone gets one appearance before anyone gets a repeat.
static func _roll_encounters(
	entities: Array[EntityData], limit: int, rng: RandomNumberGenerator
) -> Array[EntityData]:
	var result: Array[EntityData] = entities.duplicate()
	var repeats: Array[EntityData] = []
	for entity: EntityData in entities:
		for i: int in rng.randi_range(entity.min_encounters, entity.max_encounters) - 1:
			repeats.append(entity)
	while not repeats.is_empty():
		result.append(repeats.pop_at(rng.randi() % repeats.size()))
	return result.slice(0, limit)


## Irregular times that still keep a minimum gap.
static func _random_times(
	count: int, gap: int, shift: ShiftData, rng: RandomNumberGenerator
) -> Array[int]:
	var slack: int = maxi(shift.last_minute - shift.first_minute - (count - 1) * gap, 0)
	var offsets: Array[int] = []
	for i: int in count:
		offsets.append(rng.randi_range(0, slack))
	offsets.sort()
	var times: Array[int] = []
	for i: int in count:
		times.append(shift.first_minute + offsets[i] + i * gap)
	return times


## Gives each entity a random free time within its hours, and removes used times.
static func _assign(
	plan: SessionPlan, entities: Array[EntityData], times: Array[int], rng: RandomNumberGenerator
) -> void:
	var ordered: Array[EntityData] = entities.duplicate()
	# The most restricted entities choose first.
	ordered.sort_custom(
		func(a: EntityData, b: EntityData) -> bool:
			return a.latest_hour - a.earliest_hour < b.latest_hour - b.earliest_hour
	)
	for entity: EntityData in ordered:
		var allowed: Array[int] = times.filter(
			func(minute: int) -> bool:
				return minute >= entity.earliest_hour * 60 and minute < entity.latest_hour * 60
		)
		if allowed.is_empty():
			# Every slot fell outside its hours. It still has to come once.
			if not plan.encounters.any(func(planned: PlannedEncounter) -> bool: return planned.entity == entity):
				var last: int = mini(entity.latest_hour * 60 - 1, plan.shift.last_minute)
				var first: int = maxi(entity.earliest_hour * 60, plan.shift.first_minute)
				_add(plan, entity, plan.variants[entity.id], rng.randi_range(first, last), rng)
			continue
		var minute: int = allowed[rng.randi() % allowed.size()]
		times.erase(minute)
		_add(plan, entity, plan.variants[entity.id], minute, rng)


static func _add(
	plan: SessionPlan,
	entity: EntityData,
	variant: EntityVariant,
	minute: int,
	rng: RandomNumberGenerator
) -> void:
	var planned: PlannedEncounter = PlannedEncounter.new(entity, variant, minute)
	planned.intensity = rng.randf_range(plan.shift.min_intensity, plan.shift.max_intensity)
	if entity.is_customer():
		planned.profile = _pick_profile(rng)
	plan.encounters.append(planned)


static func _pick_profile(rng: RandomNumberGenerator) -> CustomerProfile:
	var profiles: Array[CustomerProfile] = CustomerProfile.load_all()
	var weights: PackedFloat32Array = []
	for profile: CustomerProfile in profiles:
		weights.append(profile.weight)
	return profiles[rng.rand_weighted(weights)]


## A few lines are always out of stock with the supplier.
static func _pick_products(plan: SessionPlan, shift: ShiftData, rng: RandomNumberGenerator) -> void:
	var missing: Dictionary[StringName, Array] = {}
	for product: ProductData in ProductData.load_all():
		if rng.randf() < shift.carried_share:
			plan.products.append(product)
		else:
			missing.get_or_add(product.shelf_type, []).append(product)
	# But never everything of one kind, or a whole freezer would stand empty.
	for type: StringName in missing:
		if not plan.products.any(func(product: ProductData) -> bool: return product.shelf_type == type):
			plan.products.append(missing[type][rng.randi() % missing[type].size()] as ProductData)


## Power cuts, passing cars and the like, spread over the night.
static func _pick_events(plan: SessionPlan, shift: ShiftData, rng: RandomNumberGenerator) -> void:
	var kinds: Array[StringName] = shift.weather_weights.keys()
	var weights: PackedFloat32Array = []
	for kind: StringName in kinds:
		weights.append(shift.weather_weights[kind])
	plan.weather = kinds[rng.rand_weighted(weights)]
	for minute: int in _random_times(rng.randi_range(shift.min_events, shift.max_events), 25, shift, rng):
		plan.events.append({"minute": minute, "kind": Atmosphere.EVENTS[rng.randi() % Atmosphere.EVENTS.size()]})


static func _pick_house_rules(
	plan: SessionPlan, shift: ShiftData, rng: RandomNumberGenerator
) -> void:
	var optional: Array[HouseRule] = []
	for file: String in ResourceLoader.list_directory(HOUSE_RULE_DIR):
		var rule: HouseRule = load(HOUSE_RULE_DIR.path_join(file)) as HouseRule
		if rule != null:
			(plan.house_rules if rule.always else optional).append(rule.duplicate() as HouseRule)
	for i: int in rng.randi_range(shift.min_extra_house_rules, shift.max_extra_house_rules):
		if not optional.is_empty():
			plan.house_rules.append(optional.pop_at(rng.randi() % optional.size()))
	for rule: HouseRule in plan.house_rules:
		rule.prepare(rng)


static func _write_rules(plan: SessionPlan, rng: RandomNumberGenerator) -> void:
	for entity: EntityData in plan.lineup:
		var variant: EntityVariant = plan.variants[entity.id]
		var rule: RuleData = RuleData.new()
		rule.id = entity.id
		rule.text = " ".join([entity.identify_text, variant.do_text, variant.avoid_text])
		rule.consequence = entity.consequence_text
		plan.rules.append(rule)
	for house_rule: HouseRule in plan.house_rules:
		var rule: RuleData = RuleData.new()
		rule.id = house_rule.id
		rule.text = house_rule.get_text()
		plan.rules.append(rule)
	for i: int in range(plan.rules.size() - 1, 0, -1):
		var j: int = rng.randi_range(0, i)
		var swap: RuleData = plan.rules[i]
		plan.rules[i] = plan.rules[j]
		plan.rules[j] = swap


## One honest clue, and one piece of advice from a night when the rules were different.
static func _write_notes(plan: SessionPlan, rng: RandomNumberGenerator) -> void:
	if plan.lineup.is_empty():
		return
	var honest: EntityData = plan.lineup[rng.randi() % plan.lineup.size()]
	for fact: EntityFact in honest.facts:
		if fact.field == EntityFact.Field.SIGN:
			plan.notes.append(_make_note(
				&"note_clue", "Folded very small", "I finally worked it out.\n\n%s\n\nWrite it down before you forget. I keep forgetting." % fact.text
			))
			break
	var stale: EntityData = plan.lineup[rng.randi() % plan.lineup.size()]
	for variant: EntityVariant in stale.variants:
		if variant != plan.variants[stale.id]:
			var note: RuleNoteData = _make_note(
				&"note_stale",
				"In a different hand",
				"%s\n\n%s\n\nIt worked for me. Don't trust the book." % [stale.identify_text, variant.do_text]
			)
			note.contradicts.append(stale.id)
			plan.notes.append(note)
			break
	if rng.randf() < 0.5:
		plan.notes.reverse()


static func _make_note(id: StringName, title: String, body: String) -> RuleNoteData:
	var note: RuleNoteData = RuleNoteData.new()
	note.id = id
	note.title = title
	note.body = body
	return note
