extends Node
## Global signal hub. Systems talk through here instead of through node paths.

@warning_ignore_start("unused_signal")

# Shift
signal shift_started
signal shift_ended(survived: bool)
signal clock_changed(hour: int, minute: int)
signal hour_changed(hour: int)

# Gameplay
signal chore_completed(chore_id: StringName, pay: int)
signal rule_violated(rule_id: StringName)
signal strikes_changed(strikes: int, max_strikes: int)
signal money_changed(paycheck: int, debt: int)
signal anomaly_started(anomaly_id: StringName)
signal anomaly_reported(anomaly_id: StringName, was_correct: bool)

# Notes: discovered fires once per note, opened fires on every read
signal note_discovered(note: RuleNoteData)
signal note_opened(note: RuleNoteData)
signal note_closed

# UI and CCTV
signal prompt_changed(text: String)
signal stamina_changed(ratio: float)
signal clipboard_toggled(is_open: bool)
signal camera_switched(camera_label: String)

@warning_ignore_restore("unused_signal")
