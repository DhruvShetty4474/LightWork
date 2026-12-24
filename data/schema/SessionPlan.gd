class_name SessionPlan
extends RefCounted
## Everything decided before a session starts.

var seed_value: int
var lineup: Array[EntityData] = []
## Entity id to the EntityVariant in force tonight.
var variants: Dictionary[StringName, EntityVariant] = {}
var encounters: Array[PlannedEncounter] = []
var house_rules: Array[HouseRule] = []
var rules: Array[RuleData] = []
var notes: Array[RuleNoteData] = []
