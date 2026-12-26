extends Node
## Global signal hub. Systems talk through here instead of through node paths.

@warning_ignore_start("unused_signal")

# Shift
signal shift_started
signal shift_ended(survived: bool)
signal restart_requested
signal clock_changed(hour: int, minute: int)
signal hour_changed(hour: int)

# Gameplay
signal chore_completed(chore_id: StringName, pay: int)
## Part of a chore was done, or came undone when units is negative.
signal chore_progressed(chore_id: StringName, units: int)
## The to-do list looks different now.
signal chores_changed
## A line on the list that nobody wrote.
signal chore_whispered(text: String)
signal rule_violated(rule_id: StringName)
signal strikes_changed(strikes: int, max_strikes: int)
signal money_changed(paycheck: int, debt: int)
signal anomaly_started(anomaly_id: StringName)
signal anomaly_reported(anomaly_id: StringName, was_correct: bool)
## An instant response (see Responses). target is null for store-wide actions.
signal player_action(action: StringName, target: Node)
## The action achieved nothing: no entity was asking for it.
signal action_wasted(action: StringName)
signal player_hurt
## Something got hold of the clerk. The screen stays black for this long.
signal caught(seconds: float)
signal house_rule_broken(rule: HouseRule)
signal zone_occupied(rule: ForbiddenZoneRule, is_occupied: bool)
signal disturbance_changed(kind: StringName, is_active: bool)

# Products and stock
signal shelf_changed(shelf: ProductShelf)
## The clerk put goods from a carton on a shelf.
signal shelf_restocked(units: int)
signal box_changed(box: StockBox)
signal product_used(product: ProductData)
signal product_broken(product: ProductData)
signal spill_made
signal held_changed(text: String)

# Checkout
signal checkout_changed(state: int)
signal sale_completed(total: int)

# Entities
signal entity_observed(entity: EntityData, trigger: StringName)
signal encounter_ended(encounter: Encounter)
signal diary_updated
## An entity did something to the store. what is written for the diary.
signal entity_meddled(entity: EntityData, what: String, product: ProductData)

# Reading: any of the opened signals locks the player until reading_closed
signal note_discovered(note: RuleNoteData)
signal note_opened(note: RuleNoteData)
signal rule_book_opened
signal diary_opened
signal reading_closed

# UI and CCTV
signal prompt_changed(text: String)
signal message_shown(text: String)
signal subtitle_shown(text: String)
signal stamina_changed(ratio: float)
signal battery_changed(ratio: float, is_on: bool)
signal fear_changed(fear: float)
signal pause_changed(is_paused: bool)
signal camera_switched(camera_label: String)

@warning_ignore_restore("unused_signal")
