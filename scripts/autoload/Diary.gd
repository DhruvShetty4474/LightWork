extends Node
## The player's own journal. It remembers entities between sessions, and only
## records what the player has actually observed.

const FIELD_TITLES: Dictionary[int, String] = {
	EntityFact.Field.APPEARANCE: "Looks like",
	EntityFact.Field.BEHAVIOUR: "Behaviour",
	EntityFact.Field.SIGN: "How to tell",
	EntityFact.Field.ABILITY: "What it can do",
	EntityFact.Field.WEAKNESS: "Weakness",
}
const HISTORY_LENGTH: int = 3
const TOUCHED_LENGTH: int = 6

var night: int = 0
## Entity id to {facts, met, handled, failed, history, handling, mistakes, changes, touched}.
var entries: Dictionary[StringName, Dictionary] = {}

var _save_path: String = "user://diary.json"


func _ready() -> void:
	load_from(_save_path)
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.entity_observed.connect(_on_entity_observed)
	EventBus.encounter_ended.connect(_on_encounter_ended)
	EventBus.entity_meddled.connect(_on_entity_meddled)


func load_from(path: String) -> void:
	_save_path = path
	night = 0
	entries.clear()
	if not FileAccess.file_exists(path):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary:
		push_warning("Diary save is unreadable; starting a new one")
		return
	night = int((parsed as Dictionary).get("night", 0))
	var saved: Dictionary = (parsed as Dictionary).get("entries", {})
	for id: String in saved:
		entries[StringName(id)] = _new_entry().merged(saved[id] as Dictionary, true)


func save() -> void:
	var file: FileAccess = FileAccess.open(_save_path, FileAccess.WRITE)
	if file == null:
		push_warning("Could not save the diary")
		return
	file.store_string(JSON.stringify({"night": night, "entries": entries}, "\t"))


## One BBCode page per entity, most recently added last.
func get_pages() -> Array[String]:
	var pages: Array[String] = []
	var known: Dictionary[StringName, EntityData] = {}
	for entity: EntityData in SessionGenerator.load_entities():
		known[entity.id] = entity
	for id: StringName in entries:
		if known.has(id):
			pages.append(_write_page(known[id], entries[id]))
	return pages


func _write_page(entity: EntityData, entry: Dictionary) -> String:
	var is_named: bool = int(entry["handled"]) > 0
	var is_classified: bool = is_named or int(entry["failed"]) > 0
	var lines: PackedStringArray = [
		"[font_size=40]%s[/font_size]" % (entity.display_name if is_named else entity.unidentified_name + "?"),
		"[color=#6b1a14]%s[/color]" % (entity.category_name() if is_classified else "Kind: unknown"),
		"Met %d, dealt with %d, went badly %d" % [entry["met"], entry["handled"], entry["failed"]],
		"",
	]
	for field: int in FIELD_TITLES:
		var learned: PackedStringArray = []
		for i: int in entity.facts.size():
			if entity.facts[i].field == field and _has_fact(entry, i):
				learned.append(entity.facts[i].text)
		lines.append("[u]%s[/u]: %s" % [
			FIELD_TITLES[field], "[color=#8a8478]. . . ?[/color]" if learned.is_empty() else " ".join(learned)
		])
	var handling: Array = entry["handling"]
	lines.append("")
	lines.append("[u]What worked[/u]: " + (
		"[color=#8a8478]. . . ?[/color]" if handling.is_empty() else "\n".join(handling)
	))
	if not (entry["mistakes"] as Array).is_empty():
		lines.append("[u]Never again[/u]: " + "\n".join(entry["mistakes"] as Array))
	if not (entry["changes"] as Array).is_empty():
		lines.append("[u]In the store[/u]: " + " ".join(entry["changes"] as Array))
	if not (entry["touched"] as Array).is_empty():
		lines.append("[u]It touched[/u]: " + ", ".join(entry["touched"] as Array))
	if not (entry["history"] as Array).is_empty():
		lines.append("\n[color=#5a5348]" + "\n".join(entry["history"] as Array) + "[/color]")
	return "\n".join(lines)


func _new_entry() -> Dictionary:
	return {
		"facts": [], "met": 0, "handled": 0, "failed": 0, "history": [], "handling": [],
		"mistakes": [], "changes": [], "touched": [],
	}


## Loaded JSON holds floats, so compare as numbers.
func _has_fact(entry: Dictionary, index: int) -> bool:
	return (entry["facts"] as Array).any(func(known: Variant) -> bool: return int(known) == index)


func _learn(entity: EntityData, trigger: StringName) -> bool:
	var is_new: bool = not entries.has(entity.id)
	if is_new:
		entries[entity.id] = _new_entry()
	var entry: Dictionary = entries[entity.id]
	for i: int in entity.facts.size():
		if entity.facts[i].learned_by == trigger and not _has_fact(entry, i):
			(entry["facts"] as Array).append(i)
			is_new = true
	return is_new


func _on_shift_started() -> void:
	night += 1
	save()


func _on_entity_observed(entity: EntityData, trigger: StringName) -> void:
	if _learn(entity, trigger):
		EventBus.diary_updated.emit()


func _on_encounter_ended(encounter: Encounter) -> void:
	var entity: EntityData = encounter.get_data()
	var is_handled: bool = encounter.outcome == Encounter.Outcome.HANDLED
	if encounter.get_observed().is_empty() and not encounter.is_noticed:
		return
	for trigger: StringName in encounter.get_observed():
		_learn(entity, trigger)
	_learn(entity, &"handled" if is_handled else &"failed")

	var entry: Dictionary = entries[entity.id]
	entry["met"] = int(entry["met"]) + 1
	var result: String = "handled" if is_handled else "failed"
	entry[result] = int(entry[result]) + 1
	var history: Array = entry["history"]
	history.append("Night %d, %d:%02d - %s" % [
		night, 12 if ShiftManager.hour == 0 else ShiftManager.hour, ShiftManager.minute,
		"it left" if is_handled else "it went badly"
	])
	entry["history"] = history.slice(-HISTORY_LENGTH)
	if is_handled:
		# Rules change nightly, so only the latest night each method worked is kept.
		var method: String = encounter.planned.variant.do_text
		var handling: Array = (entry["handling"] as Array).filter(
			func(line: String) -> bool: return not line.begins_with(method)
		)
		handling.append("%s (night %d)" % [method, night])
		entry["handling"] = handling
	elif encounter.last_action != &"":
		_note(entry["mistakes"] as Array, encounter.planned.variant.avoid_text, TOUCHED_LENGTH)
	save()
	EventBus.diary_updated.emit()


## Only what the player could have noticed: it has to be an entity they already know of.
func _on_entity_meddled(entity: EntityData, what: String, product: ProductData) -> void:
	if not entries.has(entity.id):
		return
	var entry: Dictionary = entries[entity.id]
	var is_new: bool = _note(entry["changes"] as Array, what, TOUCHED_LENGTH)
	if product != null:
		_note(entry["touched"] as Array, product.display_name, TOUCHED_LENGTH)
	if is_new:
		EventBus.diary_updated.emit()


## Adds a line unless it is already there, dropping the oldest. Returns whether it was new.
func _note(lines: Array, line: String, limit: int) -> bool:
	if line.is_empty() or lines.has(line):
		return false
	lines.append(line)
	if lines.size() > limit:
		lines.pop_front()
	return true
