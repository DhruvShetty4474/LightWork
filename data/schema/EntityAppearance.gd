class_name EntityAppearance
extends Resource
## Describes the graybox body that EntityVisual builds.

enum Shape { NONE, HUMANOID, CRAWLER, HULK }

@export var shape: Shape = Shape.HUMANOID
@export var height: float = 1.75
@export var body_color: Color = Color(0.3, 0.3, 0.35)
@export var skin_color: Color = Color(0.75, 0.6, 0.5)
## Picks ordinary clothes, hair and height at random, so the look gives nothing away.
@export var random_clothes: bool = false
@export_range(0.1, 1.0) var alpha: float = 1.0
@export var eye_color: Color = Color(0.05, 0.05, 0.05)
@export var eyes_glow: bool = false
@export var eyes_glow_when_lit: bool = false
@export var glides: bool = false
## Extra parts, see EntityVisual: long_arms, no_face, tilted_head, long_hair, apron, wide_smile
@export var features: Array[StringName] = []
