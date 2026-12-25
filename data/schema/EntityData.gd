class_name EntityData
extends Resource
## Everything that defines one entity. Files in data/entities are found automatically.

enum Category { HUMAN, ABNORMALITY, GHOST, MONSTER, ALIEN }

@export var id: StringName
@export var display_name: String
@export var unidentified_name: String = "Unidentified"
@export var category: Category = Category.ABNORMALITY
@export var appearance: EntityAppearance
@export var behaviour: EntityBehaviour
@export var abilities: Array[EntityAbility] = []
@export var facts: Array[EntityFact] = []
@export var variants: Array[EntityVariant] = []

@export_group("Sound")
## Recordings in data/voices. One that suits the model is picked at random.
@export var voices: Array[VoiceData] = []
@export var loop_sound: AudioStream
@export var alert_sound: AudioStream
@export var attack_sound: AudioStream

@export_group("Rule Book")
@export_multiline var identify_text: String
@export_multiline var consequence_text: String

@export_group("Encounters")
@export var weight: float = 1.0
@export_range(1, 5) var min_encounters: int = 1
@export_range(1, 5) var max_encounters: int = 2
@export_range(0, 5) var earliest_hour: int = 0
@export_range(1, 6) var latest_hour: int = 6
## The player knows at once, without having to see it.
@export var noticed_at_once: bool = false
## Seconds after being noticed before it turns dangerous.
@export var danger_delay: float = 8.0
## Seconds after being noticed before it acts, whatever the player does.
@export var patience: float = 40.0


func is_customer() -> bool:
	return behaviour is CustomerBehaviour


func is_human() -> bool:
	return category == Category.HUMAN


func category_name() -> String:
	return (Category.keys()[category] as String).capitalize()
