extends TestSuite
## Three hundred nights, planned but not played.

const SEEDS: int = 100
const SHIFTS: Array[String] = ["easy", "normal", "hard"]


func run() -> void:
	var lineups: Dictionary[String, bool] = {}
	var rule_counts: Dictionary[int, bool] = {}
	var weathers: Dictionary[StringName, bool] = {}
	for level: String in SHIFTS:
		var shift: ShiftData = load("res://data/shifts/%s.tres" % level) as ShiftData
		var previous: SessionPlan = null
		for seed_value: int in SEEDS:
			var plan: SessionPlan = SessionGenerator.generate(shift, seed_value, previous, true)
			_check_plan(plan, level)
			lineups[_describe(plan)] = true
			rule_counts[plan.rules.size()] = true
			weathers[plan.weather] = true
			if seed_value < 10:
				check(_describe(plan) == _describe(SessionGenerator.generate(shift, seed_value, previous, true)), "%s night %d can be repeated" % [level, seed_value])
			previous = plan
			_check_roster(SessionGenerator.generate(shift, seed_value), "%s night %d" % [level, seed_value])
	check(lineups.size() > SEEDS * SHIFTS.size() * 0.97, "hardly any two nights alike: %d of %d" % [lineups.size(), SEEDS * SHIFTS.size()])
	check(rule_counts.size() >= 5, "rule books of many lengths: %s" % [rule_counts.keys()])
	check(weathers.size() >= 4, "every kind of weather: %s" % [weathers.keys()])


## What the game itself plays: only those switched on, and each of them at least once in its hours.
func _check_roster(plan: SessionPlan, label: String) -> void:
	var roster: EntityRoster = load(EntityRoster.PATH) as EntityRoster
	for entity: EntityData in plan.lineup:
		check(roster.allows(entity), "%s: %s is switched on" % [label, entity.id])
		if not entity.is_customer():
			var visits: Array[PlannedEncounter] = plan.encounters.filter(func(planned: PlannedEncounter) -> bool: return planned.entity == entity)
			check(not visits.is_empty(), "%s: %s comes" % [label, entity.id])
			for visit: PlannedEncounter in visits:
				check(visit.minute >= entity.earliest_hour * 60 and visit.minute < entity.latest_hour * 60, "%s: %s keeps its hours" % [label, entity.id])


func _describe(plan: SessionPlan) -> String:
	var parts: PackedStringArray = []
	for encounter: PlannedEncounter in plan.encounters:
		parts.append("%d %s %s" % [encounter.minute, encounter.entity.id, encounter.variant.correct])
	return " ".join(parts)


func _check_plan(plan: SessionPlan, level: String) -> void:
	var label: String = "%s night %d" % [level, plan.seed_value]
	var shift: ShiftData = plan.shift
	check(plan.lineup.size() >= shift.min_entities and plan.lineup.size() <= shift.max_entities, "%s has %d entities" % [label, plan.lineup.size()])
	check(plan.rules.size() >= 5, "%s has %d rules" % [label, plan.rules.size()])
	for entity: EntityData in plan.lineup:
		check(plan.rules.any(func(rule: RuleData) -> bool: return rule.id == entity.id), "%s explains %s" % [label, entity.id])
	for rule: RuleData in plan.rules:
		var is_relevant: bool = (
			plan.lineup.any(func(entity: EntityData) -> bool: return entity.id == rule.id)
			or plan.house_rules.any(func(house: HouseRule) -> bool: return house.id == rule.id)
		)
		check(is_relevant and not rule.text.is_empty(), "%s: rule %s belongs tonight" % [label, rule.id])
	for encounter: PlannedEncounter in plan.encounters:
		check(encounter.minute >= shift.first_minute and encounter.minute <= shift.last_minute, "%s: %s at %d" % [label, encounter.entity.id, encounter.minute])
		check(encounter.entity.is_human() or plan.lineup.has(encounter.entity), "%s: %s is in the lineup" % [label, encounter.entity.id])
		check(not encounter.entity.is_customer() or encounter.profile != null, "%s: %s knows how to shop" % [label, encounter.entity.id])
	check(plan.encounters.filter(func(visit: PlannedEncounter) -> bool: return visit.entity.is_human()).size() <= 2, "%s has two customers at most" % label)
	check(plan.hunts.size() >= shift.min_hunts and plan.hunts.size() <= shift.max_hunts and plan.hunts[-1] <= shift.last_minute, "%s has its hunts: %s" % [label, plan.hunts])
	for area: int in ChoreData.Area.values():
		check(plan.chores.any(func(chore: ChoreData) -> bool: return chore.area == area), "%s has work in area %d" % [label, area])
	for chore: ChoreData in plan.chores:
		check(plan.chores.count(chore) == 1, "%s lists %s once" % [label, chore.id])
	check(plan.products.size() > 30, "%s sells %d products" % [label, plan.products.size()])
	check(plan.events.size() >= shift.min_events, "%s has events" % label)
	for type: StringName in [&"dry", &"candy", &"cold", &"frozen", &"auto"]:
		check(plan.products.any(func(product: ProductData) -> bool: return product.shelf_type == type), "%s has something %s" % [label, type])
