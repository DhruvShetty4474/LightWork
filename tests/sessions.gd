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
			var plan: SessionPlan = SessionGenerator.generate(shift, seed_value, previous)
			_check_plan(plan, level)
			lineups[_describe(plan)] = true
			rule_counts[plan.rules.size()] = true
			weathers[plan.weather] = true
			if seed_value < 10:
				check(_describe(plan) == _describe(SessionGenerator.generate(shift, seed_value, previous)), "%s night %d can be repeated" % [level, seed_value])
			previous = plan
	check(lineups.size() > SEEDS * SHIFTS.size() * 0.97, "hardly any two nights alike: %d of %d" % [lineups.size(), SEEDS * SHIFTS.size()])
	check(rule_counts.size() >= 5, "rule books of many lengths: %s" % [rule_counts.keys()])
	check(weathers.size() >= 4, "every kind of weather: %s" % [weathers.keys()])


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
	check(plan.products.size() > 30, "%s sells %d products" % [label, plan.products.size()])
	check(plan.events.size() >= shift.min_events, "%s has events" % label)
	for type: StringName in [&"dry", &"candy", &"cold", &"frozen", &"auto"]:
		check(plan.products.any(func(product: ProductData) -> bool: return product.shelf_type == type), "%s has something %s" % [label, type])
