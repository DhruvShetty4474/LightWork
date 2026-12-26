class_name SessionPlan
extends RefCounted
## Everything decided before a session starts.

var seed_value: int
var shift: ShiftData
## What the store carries tonight.
var products: Array[ProductData] = []
## Things that go wrong by themselves: {minute, kind}.
var events: Array[Dictionary] = []
## clear, fog, rain or storm
var weather: StringName = &"clear"
var lineup: Array[EntityData] = []
## Entity id to the EntityVariant in force tonight.
var variants: Dictionary[StringName, EntityVariant] = {}
var encounters: Array[PlannedEncounter] = []
var house_rules: Array[HouseRule] = []
var rules: Array[RuleData] = []
var notes: Array[RuleNoteData] = []
## Minutes at which something comes out of the woods for the clerk.
var hunts: Array[int] = []
## Tonight's to-do list.
var chores: Array[ChoreData] = []
