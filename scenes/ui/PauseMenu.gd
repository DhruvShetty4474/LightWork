class_name PauseMenu
extends CanvasLayer
## Stops the night, and holds the settings and the credits.

const CREDITS_PATH: String = "res://data/credits.tres"

## The action waiting for a new key, or empty.
var _rebinding: StringName = &""
var _key_buttons: Dictionary[StringName, Button] = {}
var _choices: Dictionary[StringName, OptionButton] = {}
var _preset_button: OptionButton
var _scale_slider: HSlider

@onready var root: Control = $Root
@onready var tabs: TabContainer = $Root/Panel/Rows/Tabs
@onready var sound_rows: GridContainer = $Root/Panel/Rows/Tabs/Sound/Rows
@onready var graphics_rows: GridContainer = $Root/Panel/Rows/Tabs/Graphics/Rows
@onready var game_rows: GridContainer = $Root/Panel/Rows/Tabs/Game/Rows
@onready var key_rows: GridContainer = $Root/Panel/Rows/Tabs/Keys/Rows
@onready var credits: RichTextLabel = $Root/Panel/Rows/Tabs/Credits
@onready var resume_button: Button = $Root/Panel/Rows/Buttons/Resume
@onready var restart_button: Button = $Root/Panel/Rows/Buttons/Restart
@onready var quit_button: Button = $Root/Panel/Rows/Buttons/Quit


func _ready() -> void:
	root.hide()
	resume_button.pressed.connect(set_paused.bind(false))
	restart_button.pressed.connect(_on_restart_pressed)
	quit_button.pressed.connect(get_tree().quit)
	for bus: StringName in Settings.VOLUMES:
		var slider: HSlider = _add_slider(sound_rows, Settings.VOLUMES[bus], 0.0, 1.0, Settings.get_volume(bus))
		slider.value_changed.connect(func(value: float) -> void: Settings.set_volume(bus, value))
	_add_graphics_rows()
	_add_game_rows()
	for action: StringName in Settings.ACTIONS:
		var button: Button = Button.new()
		button.custom_minimum_size.x = 150.0
		button.pressed.connect(_on_key_pressed.bind(action))
		_add_row(key_rows, Settings.ACTIONS[action], button)
		_key_buttons[action] = button
	var reset: Button = Button.new()
	reset.text = "Reset all"
	reset.pressed.connect(func() -> void: Settings.reset_keys())
	_add_row(key_rows, "", reset)
	Settings.changed.connect(_refresh_keys)
	Settings.changed.connect(_refresh_graphics)
	_refresh_keys()
	credits.text = (load(CREDITS_PATH) as CreditsData).text if ResourceLoader.exists(CREDITS_PATH) else ""


func _input(event: InputEvent) -> void:
	if _rebinding != &"" and event.is_pressed() and (event is InputEventKey or event is InputEventMouseButton):
		get_viewport().set_input_as_handled()
		_finish_rebinding(event)
	elif event.is_action_pressed("pause"):
		get_viewport().set_input_as_handled()
		set_paused(not root.visible)


func set_paused(is_paused: bool) -> void:
	root.visible = is_paused
	get_tree().paused = is_paused
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if is_paused else Input.MOUSE_MODE_CAPTURED
	AudioManager.play_ui(&"menu_open" if is_paused else &"menu_close")
	EventBus.pause_changed.emit(is_paused)
	if is_paused:
		resume_button.grab_focus()
	else:
		_rebinding = &""
		Settings.save()


func _add_graphics_rows() -> void:
	_preset_button = _add_choice(graphics_rows, "Quality", GraphicsOptions.PRESETS + ["Custom"], Settings.preset)
	_preset_button.set_item_disabled(GraphicsOptions.CUSTOM, true)
	_preset_button.item_selected.connect(func(level: int) -> void: Settings.set_preset(level))
	var renderer: OptionButton = _add_choice(
		graphics_rows, "Renderer (after a restart)", ["Advanced", "Basic, for old computers"], 1 if Settings.wants_basic_renderer() else 0
	)
	renderer.item_selected.connect(func(index: int) -> void: Settings.set_basic_renderer(index == 1))
	_scale_slider = _add_slider(graphics_rows, "Resolution of the 3D picture", 0.5, 1.0, Settings.render_scale)
	_scale_slider.value_changed.connect(func(value: float) -> void: Settings.set_render_scale(value))
	var bright: HSlider = _add_slider(graphics_rows, "Brightness", 0.6, 1.6, Settings.brightness)
	bright.value_changed.connect(
		func(value: float) -> void:
			Settings.brightness = value
			Settings.apply()
	)
	var view: HSlider = _add_slider(graphics_rows, "Field of view", 60.0, 100.0, Settings.field_of_view)
	view.step = 1.0
	view.value_changed.connect(
		func(value: float) -> void:
			Settings.field_of_view = value
			Settings.apply()
	)
	for key: StringName in GraphicsOptions.CHOICES:
		var option: Dictionary = GraphicsOptions.CHOICES[key]
		_choices[key] = _add_choice(graphics_rows, option["title"] as String, option["choices"] as Array, Settings.graphics[key])
		_choices[key].item_selected.connect(func(index: int) -> void: Settings.set_graphics(key, index))
		if option.has("advanced") and not GraphicsOptions.is_advanced():
			_choices[key].disabled = true
			_choices[key].tooltip_text = "Only in the Advanced renderer"


func _add_game_rows() -> void:
	var speed: HSlider = _add_slider(game_rows, "Mouse sensitivity", 0.2, 3.0, Settings.sensitivity)
	speed.value_changed.connect(func(value: float) -> void: Settings.sensitivity = value)
	var level: OptionButton = _add_choice(game_rows, "Difficulty (from the next night)", Settings.DIFFICULTIES, Settings.difficulty)
	level.item_selected.connect(func(index: int) -> void: Settings.difficulty = index)
	var subtitles: CheckButton = CheckButton.new()
	subtitles.button_pressed = Settings.show_subtitles
	subtitles.toggled.connect(func(is_on: bool) -> void: Settings.show_subtitles = is_on)
	_add_row(game_rows, "Subtitles", subtitles)
	var hourly: CheckButton = CheckButton.new()
	hourly.button_pressed = Settings.hourly_ghost
	hourly.toggled.connect(func(is_on: bool) -> void: Settings.hourly_ghost = is_on)
	_add_row(game_rows, "Ghost every hour", hourly)


func _add_choice(rows: Control, title: String, choices: Array, selected: int) -> OptionButton:
	var button: OptionButton = OptionButton.new()
	for choice: String in choices:
		button.add_item(choice)
	button.selected = selected
	button.custom_minimum_size.x = 260.0
	_add_row(rows, title, button)
	return button


func _add_slider(rows: Control, title: String, low: float, high: float, value: float) -> HSlider:
	var slider: HSlider = HSlider.new()
	slider.min_value = low
	slider.max_value = high
	slider.step = 0.05
	slider.value = value
	slider.custom_minimum_size = Vector2(260.0, 26.0)
	_add_row(rows, title, slider)
	return slider


func _add_row(rows: Control, title: String, control: Control) -> void:
	var label: Label = Label.new()
	label.text = title
	label.custom_minimum_size.x = 290.0
	rows.add_child(label)
	rows.add_child(control)


func _on_key_pressed(action: StringName) -> void:
	_rebinding = action
	_key_buttons[action].text = "Press a key..."


func _finish_rebinding(event: InputEvent) -> void:
	var action: StringName = _rebinding
	_rebinding = &""
	if event.is_action("pause") or Settings.rebind(action, event):
		_refresh_keys()
	else:
		_refresh_keys()
		_key_buttons[action].text += "  (taken)"


func _refresh_keys() -> void:
	for action: StringName in _key_buttons:
		_key_buttons[action].text = Settings.key_name(action)


func _refresh_graphics() -> void:
	_preset_button.selected = Settings.preset
	_scale_slider.set_value_no_signal(Settings.render_scale)
	for key: StringName in _choices:
		_choices[key].selected = Settings.graphics[key]


func _on_restart_pressed() -> void:
	set_paused(false)
	EventBus.restart_requested.emit()
