class_name RuleNoteData
extends Resource
## A hidden handwritten note, which may contradict official rules.

@export var id: StringName
@export var title: String
@export_multiline var body: String
@export var contradicts: Array[StringName] = []
