class_name EntityVariant
extends Resource
## One way an entity must be handled. Each session picks one variant per entity,
## so a strategy that worked last night may be wrong tonight.

## An id from Responses.
@export var correct: StringName
## How long a held response, such as watching, must be kept up.
@export var hold_seconds: float = 5.0
@export var forbidden: Array[StringName] = []
@export_multiline var do_text: String
@export_multiline var avoid_text: String


func conflicts_with(other: EntityVariant) -> bool:
	return (
		forbidden.has(other.correct)
		or other.forbidden.has(correct)
		or Responses.are_opposed(correct, other.correct)
	)
