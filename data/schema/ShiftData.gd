class_name ShiftData
extends Resource
## Everything that defines one night: pacing, money and official rules.

@export var title: String
@export_range(1, 12) var end_hour: int = 6
@export_range(1.0, 600.0) var seconds_per_hour: float = 90.0
@export var starting_debt: int = 48000
@export var hourly_wage: int = 12
@export var max_strikes: int = 3
@export var rules: Array[RuleData] = []
