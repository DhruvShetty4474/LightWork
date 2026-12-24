class_name HUD
extends CanvasLayer
## Displays shift state, prompts, the rule clipboard and the note reader.

@onready var clock_label: Label = $Root/Clock
@onready var status_label: Label = $Root/Status
@onready var prompt_label: Label = $Root/Prompt
@onready var stamina_bar: ColorRect = $Root/Stamina
@onready var stamina_fill: ColorRect = $Root/Stamina/Fill
@onready var clipboard: Panel = $Root/Clipboard
@onready var clipboard_text: Label = $Root/Clipboard/Text
@onready var note_panel: Panel = $Root/Note
@onready var note_text: Label = $Root/Note/Text
@onready var ending_label: Label = $Root/Ending


func _ready() -> void:
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)
	EventBus.money_changed.connect(func(_pay: int, _debt: int) -> void: _refresh_status())
	EventBus.strikes_changed.connect(func(_count: int, _max: int) -> void: _refresh_status())
	EventBus.prompt_changed.connect(func(text: String) -> void: prompt_label.text = text)
	EventBus.stamina_changed.connect(_on_stamina_changed)
	EventBus.clipboard_toggled.connect(func(is_open: bool) -> void: clipboard.visible = is_open)
	EventBus.note_discovered.connect(func(_note: RuleNoteData) -> void: _refresh_clipboard())
	EventBus.note_opened.connect(_on_note_opened)
	EventBus.note_closed.connect(note_panel.hide)


func _refresh_status() -> void:
	status_label.text = "PAY $%d   DEBT $%d   STRIKES %d/%d" % [
		ShiftManager.paycheck, ShiftManager.debt, ShiftManager.strikes, ShiftManager.shift.max_strikes
	]


func _refresh_clipboard() -> void:
	var lines: PackedStringArray = ["MANAGER'S RULES", ""]
	for i: int in ShiftManager.shift.rules.size():
		lines.append("%d. %s" % [i + 1, ShiftManager.shift.rules[i].text])
	if not ShiftManager.discovered_notes.is_empty():
		lines.append("\nNOTES FOUND\n")
		for note: RuleNoteData in ShiftManager.discovered_notes:
			lines.append("- %s" % note.title)
	clipboard_text.text = "\n".join(lines)


func _on_shift_started() -> void:
	ending_label.hide()
	_refresh_status()
	_refresh_clipboard()


func _on_shift_ended(survived: bool) -> void:
	ending_label.text = "6:00 AM\nSHIFT COMPLETE" if survived else "YOU'RE FIRED"
	ending_label.show()


func _on_clock_changed(hour: int, minute: int) -> void:
	clock_label.text = "%d:%02d AM" % [12 if hour == 0 else hour, minute]


func _on_stamina_changed(ratio: float) -> void:
	stamina_bar.visible = ratio < 1.0
	stamina_fill.anchor_right = ratio


func _on_note_opened(note: RuleNoteData) -> void:
	note_text.text = "%s\n\n%s\n\n[E] Put away" % [note.title, note.body]
	note_panel.show()
