class_name ShiftData
extends Resource
## Pacing, money and the limits the session generator works within.

@export var title: String
@export_range(1, 12) var end_hour: int = 6
@export_range(1.0, 600.0) var seconds_per_hour: float = 120.0
@export var starting_debt: int = 48000
@export var hourly_wage: int = 12
@export var max_strikes: int = 3
@export var human: EntityData

@export_group("Session limits")
@export var min_entities: int = 3
@export var max_entities: int = 6
@export var min_extra_house_rules: int = 1
@export var max_extra_house_rules: int = 3
@export var min_customers: int = 9
@export var max_customers: int = 13
@export var max_hauntings: int = 9
@export var first_minute: int = 20
@export var last_minute: int = 330
@export var customer_gap: int = 14
@export var haunting_gap: int = 24
