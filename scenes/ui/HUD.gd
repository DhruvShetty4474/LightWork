class_name HUD
extends CanvasLayer
## Displays shift state, prompts, messages and loose notes. Books live in BookUI.

const LOW_BATTERY: float = 0.2
const WHISPER_SECONDS: float = 7.0

var _fades: Dictionary[Label, Tween] = {}
var _whisper: String = ""
var _whisper_id: int = 0

@onready var clock_label: Label = $Root/Clock
@onready var status_label: Label = $Root/Status
@onready var prompt_label: Label = $Root/Prompt
@onready var stamina_bar: ColorRect = $Root/Stamina
@onready var stamina_fill: ColorRect = $Root/Stamina/Fill
@onready var battery_label: Label = $Root/Battery
@onready var chores_label: RichTextLabel = $Root/Chores
@onready var held_label: Label = $Root/Held
@onready var fear_shade: ColorRect = $Root/Fear
@onready var note_panel: Panel = $Root/Note
@onready var note_text: Label = $Root/Note/Text
@onready var subtitle_label: Label = $Root/Subtitle
@onready var message_label: Label = $Root/Message
@onready var diary_label: Label = $Root/DiaryToast
@onready var hurt_flash: ColorRect = $Root/Hurt
@onready var black: ColorRect = $Root/Black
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
	EventBus.diary_updated.connect(func() -> void: _show(diary_label, "Diary updated  [%s]" % Settings.key_name(&"diary")))
	# It sits where an open book has its page numbers.
	EventBus.rule_book_opened.connect(diary_label.hide)
	EventBus.diary_opened.connect(diary_label.hide)
	EventBus.reading_closed.connect(diary_label.show)
	EventBus.player_hurt.connect(_on_player_hurt)
	EventBus.caught.connect(_on_caught)
	EventBus.stamina_changed.connect(_on_stamina_changed)
	EventBus.chores_changed.connect(_refresh_chores)
	EventBus.chore_whispered.connect(_on_chore_whispered)
	EventBus.held_changed.connect(func(text: String) -> void: held_label.text = text)
	EventBus.battery_changed.connect(_on_battery_changed)
	EventBus.fear_changed.connect(_on_fear_changed)
	EventBus.note_opened.connect(_on_note_opened)
	EventBus.reading_closed.connect(note_panel.hide)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("chores"):
		chores_label.visible = not chores_label.visible


func _refresh_chores() -> void:
	var list: ChoreList = ChoreList.find(get_tree())
	if list == null or list.chores.is_empty():
		chores_label.text = ""
		return
	var lines: PackedStringArray = [
		"[color=#c9c2a8]TO DO  %d/%d   [%s][/color]" % [
			list.chores.size() - list.count_left(), list.chores.size(), Settings.key_name(&"chores")
		]
	]
	for chore: ChoreData in list.chores:
		if list.is_done(chore.id):
			lines.append("[color=#7d7d74][s]%s[/s][/color]" % chore.title)
			continue
		var needed: int = list.get_needed(chore.id)
		lines.append(chore.title + ("  %d/%d" % [list.get_done(chore.id), needed] if needed > 1 else ""))
	if not _whisper.is_empty():
		lines.append("%s" % _whisper)
	chores_label.text = "\n".join(lines)


## It is gone again before anybody can show it to somebody else.
func _on_chore_whispered(text: String) -> void:
	_whisper = text
	_whisper_id += 1
	var id: int = _whisper_id
	_refresh_chores()
	await get_tree().create_timer(WHISPER_SECONDS, false).timeout
	if id == _whisper_id:
		_whisper = ""
		_refresh_chores()


func _show(label: Label, text: String) -> void:
	if _fades.has(label):
		_fades[label].kill()
	label.text = text
	label.modulate.a = 1.0
	_fades[label] = create_tween()
	_fades[label].tween_interval(4.0)
	_fades[label].tween_property(label, "modulate:a", 0.0, 1.0)


func _on_subtitle_shown(text: String) -> void:
	if Settings.show_subtitles:
		_show(subtitle_label, '"%s"' % text)


func _refresh_status() -> void:
	status_label.text = "PAY $%d   DEBT $%d   STRIKES %d/%d" % [
		ShiftManager.paycheck, ShiftManager.debt, ShiftManager.strikes, ShiftManager.shift.max_strikes
	]


func _on_shift_started() -> void:
	ending_label.hide()
	_refresh_status()
	_show(message_label, "The jobs are on your list. The rules are in the counter drawer.")


func _on_shift_ended(survived: bool) -> void:
	ending_label.text = (
		("6:00 AM\nSHIFT COMPLETE" if survived else "YOU'RE FIRED") + "\n\n[%s] Work another night" % Settings.key_name(&"interact")
	)
	ending_label.show()
	chores_label.hide()


func _on_clock_changed(hour: int, minute: int) -> void:
	clock_label.text = "%d:%02d AM" % [12 if hour == 0 else hour, minute]


func _on_player_hurt() -> void:
	hurt_flash.color.a = 0.75
	create_tween().tween_property(hurt_flash, "color:a", 0.0, 1.2)


func _on_caught(seconds: float) -> void:
	black.modulate.a = 1.0
	black.show()
	var tween: Tween = create_tween()
	tween.tween_interval(seconds + 0.6)
	tween.tween_property(black, "modulate:a", 0.0, 2.5)
	tween.tween_callback(black.hide)


func _on_stamina_changed(ratio: float) -> void:
	stamina_bar.visible = ratio < 1.0
	stamina_fill.anchor_right = ratio


## Only shown while the flashlight is on, or when it is nearly dead.
func _on_battery_changed(ratio: float, is_on: bool) -> void:
	battery_label.visible = is_on or ratio < LOW_BATTERY
	battery_label.text = "LIGHT %d%%" % ceili(ratio * 100.0)
	battery_label.modulate = Color(1.0, 0.35, 0.25) if ratio < LOW_BATTERY else Color.WHITE


func _on_fear_changed(fear: float) -> void:
	(fear_shade.material as ShaderMaterial).set_shader_parameter(&"strength", fear)


func _on_note_opened(note: RuleNoteData) -> void:
	note_text.text = "%s\n\n%s\n\n[%s] Put away" % [note.title, note.body, Settings.key_name(&"interact")]
	note_panel.show()
