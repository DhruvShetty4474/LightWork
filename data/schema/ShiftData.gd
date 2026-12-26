class_name ShiftData
extends Resource
## Pacing, money and the limits the session generator works within.

@export var title: String
@export_range(1, 12) var end_hour: int = 6
@export_range(1.0, 600.0) var seconds_per_hour: float = 180.0
@export var starting_debt: int = 48000
@export var hourly_wage: int = 12
@export var max_strikes: int = 5
@export var human: EntityData

@export_group("Session limits")
@export var min_entities: int = 5
@export var max_entities: int = 7
@export var min_extra_house_rules: int = 3
@export var max_extra_house_rules: int = 5
## Real people. Hardly anybody drives out here at night.
@export var min_customers: int = 0
@export var max_customers: int = 2
## Things that only look like customers.
@export var max_disguises: int = 2
@export var max_hauntings: int = 13
## Visits on top of the ones each entity makes anyway.
@export var extra_hauntings: int = 4
@export var first_minute: int = 20
@export var last_minute: int = 330
@export var customer_gap: int = 30
## Everyone inside at once, the one at the till included.
@export var max_customers_inside: int = 3
@export var haunting_gap: int = 18
@export var max_active_hauntings: int = 1

@export_group("Hunts")
## How often something comes for the clerk, and from when.
@export var min_hunts: int = 2
@export var max_hunts: int = 3
@export var first_hunt: int = 75
@export var hunt_gap: int = 55

@export_group("Chores")
## Picked at random, on top of those on the list every night.
@export var inside_chores: int = 5
@export var outside_chores: int = 2
@export var woods_chores: int = 2

@export_group("Entities")
## Multiplies speed and shortens warnings.
@export var min_intensity: float = 0.85
@export var max_intensity: float = 1.35
## Multiplies how likely disguised customers are to be picked.
@export var disguise_weight: float = 0.5
## How often entities use what they can do to the store.
@export var meddling: float = 1.0

@export_group("Stock")
@export_range(0.0, 1.0) var carried_share: float = 0.85
@export_range(0.0, 1.0) var min_shelf_fill: float = 0.35
@export_range(0.0, 1.0) var max_shelf_fill: float = 1.0
@export_range(0.0, 1.0) var empty_shelf_chance: float = 0.08
@export_range(0.0, 1.0) var min_box_fill: float = 0.5

@export_group("Atmosphere")
## Store-wide oddities per night, such as power cuts.
@export var min_events: int = 5
@export var max_events: int = 9
@export var weather_weights: Dictionary[StringName, float] = {
	&"clear": 0.8, &"fog": 1.4, &"rain": 0.9, &"storm": 0.6
}
