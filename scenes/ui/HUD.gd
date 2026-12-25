class_name HUD
extends CanvasLayer
## Displays shift state, prompts, messages and loose notes. Books live in BookUI.

## Customers are voiced. Turn this on to show their words as well.
@export var show_subtitles: bool = false

var _fades: Dictionary[Label, Tween] = {}

@onready var clock_label: Label = $Root/Clock
@onready var status_label: Label = $Root/Status
@onready var prompt_label: Label = $Root/Prompt
@onready var stamina_bar: ColorRect = $Root/Stamina
@onready var stamina_fill: ColorRect = $Root/Stamina/Fill
@onready var note_panel: Panel = $Root/Note
@onready var note_text: Label = $Root/Note/Text
@onready var subtitle_label: Label = $Root/Subtitle
@onready var message_label: Label = $Root/Message
@onready var diary_label: Label = $Root/DiaryToast
@onready var hurt_flash: ColorRect = $Root/Hurt
@onready var ending_label: Label = $Root/Ending


func _ready() -> void:
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)
	EventBus.money_changed.connect(func(_pay: int, _debt: int) -> void: _refresh_status())
	EventBus.strikes_changed.connect(func(_count: int, _max: int) -> void: _refresh_status())
	EventBus.prompt_changed.connect(func(text: String) -> void: prompt_label.text = text)
	EventBus.subtitle_shown.connect(_on_subtitle_shown)
	EventBus.message_shown.connect(func(text: String) -> void: _show(message_label, text))
	EventBus.diary_updated.connect(func() -> void: _show(diary_label, "Diary updated  [Tab]"))
	EventBus.player_hurt.connect(_on_player_hurt)
	EventBus.stamina_changed.connect(_on_stamina_changed)
	EventBus.note_opened.connect(_on_note_opened)
	EventBus.reading_closed.connect(note_panel.hide)


func _show(label: Label, text: String) -> void:
	if _fades.has(label):
		_fades[label].kill()
	label.text = text
	label.modulate.a = 1.0
	_fades[label] = create_tween()
	_fades[label].tween_interval(4.0)
	_fades[label].tween_property(label, "modulate:a", 0.0, 1.0)


func _on_subtitle_shown(text: String) -> void:
	if show_subtitles:
		_show(subtitle_label, '"%s"' % text)


func _refresh_status() -> void:
	status_label.text = "PAY $%d   DEBT $%d   STRIKES %d/%d" % [
		ShiftManager.paycheck, ShiftManager.debt, ShiftManager.strikes, ShiftManager.shift.max_strikes
	]


func _on_shift_started() -> void:
	ending_label.hide()
	_refresh_status()
	_show(message_label, "Read the Rule Book. It's in the counter drawer.")


func _on_shift_ended(survived: bool) -> void:
	ending_label.text = (
		("6:00 AM\nSHIFT COMPLETE" if survived else "YOU'RE FIRED") + "\n\n[E] Work another night"
	)
	ending_label.show()


func _on_clock_changed(hour: int, minute: int) -> void:
	clock_label.text = "%d:%02d AM" % [12 if hour == 0 else hour, minute]


func _on_player_hurt() -> void:
	hurt_flash.color.a = 0.75
	create_tween().tween_property(hurt_flash, "color:a", 0.0, 1.2)


func _on_stamina_changed(ratio: float) -> void:
	stamina_bar.visible = ratio < 1.0
	stamina_fill.anchor_right = ratio


func _on_note_opened(note: RuleNoteData) -> void:
	note_text.text = "%s\n\n%s\n\n[E] Put away" % [note.title, note.body]
	note_panel.show()
