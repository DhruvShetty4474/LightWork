class_name EntityFact
extends Resource
## One thing the player can learn about an entity, and how they learn it.

enum Field { APPEARANCE, BEHAVIOUR, SIGN, ABILITY, WEAKNESS }

@export var field: Field = Field.APPEARANCE
## seen, close, lit, camera, dangerous, handled or failed
@export var learned_by: StringName = &"seen"
@export_multiline var text: String
