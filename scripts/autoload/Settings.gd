extends Node
## Player preferences: volumes, graphics, mouse and keys. Saved to user://settings.cfg.

signal changed

const PATH: String = "user://settings.cfg"
## Read by the engine before anything else, because the renderer can't change while the game runs.
const RENDERER_PATH: String = "user://renderer.cfg"
## Audio bus to the name shown in the menu.
const VOLUMES: Dictionary[StringName, String] = {
	&"Master": "Master",
	&"SFX": "Sound effects",
	&"Environment": "Environment",
	&"Music": "Music",
	&"Voices": "Customer voices",
	&"Entities": "Entity sounds",
	&"Horror": "Horror effects",
	&"UI": "Interface",
	&"Movement": "Player movement",
}
## Actions that can be given another key, with the name shown in the menu.
const ACTIONS: Dictionary[StringName, String] = {
	&"move_forward": "Walk forward",
	&"move_back": "Walk back",
	&"move_left": "Walk left",
	&"move_right": "Walk right",
	&"sprint": "Sprint",
	&"crouch": "Crouch",
	&"jump": "Jump",
	&"interact": "Use, pick up, place",
	&"alt_interact": "Second action, drop",
	&"use_item": "Use held item",
	&"throw_item": "Throw held item",
	&"rotate_item": "Turn held item",
	&"stow_item": "Into or out of the basket",
	&"flashlight": "Flashlight",
	&"diary": "Diary",
	&"chores": "To-do list",
}
const DIFFICULTIES: Array[String] = ["Easy", "Normal", "Hard"]

var sensitivity: float = 1.0
var difficulty: int = 1
var show_subtitles: bool = false
## A ghost comes at the start of every hour, instead of at random times.
var hourly_ghost: bool = false
## Share of the window's resolution the world is drawn at.
var render_scale: float = 0.85
var field_of_view: float = 72.0
var brightness: float = 1.0
## Position in GraphicsOptions.PRESETS, or GraphicsOptions.CUSTOM.
var preset: int = 1
## Every option in GraphicsOptions.CHOICES, by position.
var graphics: Dictionary[StringName, int] = {}
## False until the speed of this computer has been measured once.
var is_calibrated: bool = false

var _volumes: Dictionary[StringName, float] = {}


func _ready() -> void:
	for bus: StringName in VOLUMES:
		_volumes[bus] = 1.0
	for key: StringName in GraphicsOptions.CHOICES:
		graphics[key] = GraphicsOptions.CHOICES[key].get("value", 0) as int
	_use_preset(GraphicsOptions.guess_preset())
	load_from(PATH)


func load_from(path: String) -> void:
	var file: ConfigFile = ConfigFile.new()
	if file.load(path) == OK:
		sensitivity = file.get_value("game", "sensitivity", sensitivity) as float
		difficulty = file.get_value("game", "difficulty", difficulty) as int
		show_subtitles = file.get_value("game", "subtitles", show_subtitles) as bool
		hourly_ghost = file.get_value("game", "hourly_ghost", hourly_ghost) as bool
		_load_graphics(file)
		for bus: StringName in VOLUMES:
			_volumes[bus] = file.get_value("volume", String(bus), 1.0) as float
		for action: StringName in ACTIONS:
			# Added to the game after these settings were saved.
			if not file.has_section_key("keys", String(action)):
				continue
			var event: InputEvent = file.get_value("keys", String(action), null) as InputEvent
			if event != null:
				_bind(action, event)
	apply()


func save() -> void:
	var file: ConfigFile = ConfigFile.new()
	file.set_value("game", "sensitivity", sensitivity)
	file.set_value("game", "difficulty", difficulty)
	file.set_value("game", "subtitles", show_subtitles)
	file.set_value("game", "hourly_ghost", hourly_ghost)
	file.set_value("graphics", "preset", preset)
	file.set_value("graphics", "measured", is_calibrated)
	file.set_value("graphics", "render_scale", render_scale)
	file.set_value("graphics", "field_of_view", field_of_view)
	file.set_value("graphics", "brightness", brightness)
	for key: StringName in graphics:
		file.set_value("graphics", String(key), graphics[key])
	for bus: StringName in _volumes:
		file.set_value("volume", String(bus), _volumes[bus])
	for action: StringName in ACTIONS:
		file.set_value("keys", String(action), InputMap.action_get_events(action)[0])
	if file.save(PATH) != OK:
		push_warning("Could not save the settings")


func apply() -> void:
	for bus: StringName in _volumes:
		var index: int = AudioServer.get_bus_index(bus)
		if index >= 0:
			AudioServer.set_bus_volume_db(index, linear_to_db(maxf(_volumes[bus], 0.0001)))
			AudioServer.set_bus_mute(index, _volumes[bus] <= 0.001)
	GraphicsOptions.apply_to_window(get_window(), graphics, render_scale)
	changed.emit()


## Everything at once, from Low to Ultra.
func set_preset(level: int) -> void:
	_use_preset(level)
	apply()


func set_graphics(key: StringName, choice: int) -> void:
	graphics[key] = choice
	if GraphicsOptions.CHOICES[key].has("presets"):
		preset = GraphicsOptions.CUSTOM
	if key == &"size":
		get_window().size = GraphicsOptions.SIZES[choice]
		get_window().move_to_center()
	apply()


func set_render_scale(share: float) -> void:
	render_scale = share
	preset = GraphicsOptions.CUSTOM
	apply()


## Takes effect the next time the game starts.
func set_basic_renderer(is_basic: bool) -> void:
	var file: ConfigFile = ConfigFile.new()
	if is_basic:
		file.set_value("rendering", "renderer/rendering_method", "gl_compatibility")
	if file.save(RENDERER_PATH) != OK:
		push_warning("Could not save the renderer")


func wants_basic_renderer() -> bool:
	var file: ConfigFile = ConfigFile.new()
	return file.load(RENDERER_PATH) == OK and file.has_section_key("rendering", "renderer/rendering_method")


func get_volume(bus: StringName) -> float:
	return _volumes[bus]


func set_volume(bus: StringName, volume: float) -> void:
	_volumes[bus] = volume
	apply()


## Gives an action a new key. Returns false when another action already uses it.
func rebind(action: StringName, event: InputEvent) -> bool:
	for other: StringName in ACTIONS:
		if other != action and InputMap.action_has_event(other, event):
			return false
	_bind(action, event)
	save()
	changed.emit()
	return true


func reset_keys() -> void:
	InputMap.load_from_project_settings()
	save()
	changed.emit()


## Short name of the key an action is on, for prompts.
func key_name(action: StringName) -> String:
	var event: InputEvent = InputMap.action_get_events(action)[0]
	if event is InputEventMouseButton:
		match (event as InputEventMouseButton).button_index:
			MOUSE_BUTTON_LEFT:
				return "LMB"
			MOUSE_BUTTON_RIGHT:
				return "RMB"
		return "Mouse %d" % (event as InputEventMouseButton).button_index
	var key: InputEventKey = event as InputEventKey
	var code: Key = key.physical_keycode if key.physical_keycode != KEY_NONE else key.keycode
	return OS.get_keycode_string(code)


func _use_preset(level: int) -> void:
	preset = level
	graphics.merge(GraphicsOptions.get_preset(level), true)
	render_scale = GraphicsOptions.SCALES[level]


func _load_graphics(file: ConfigFile) -> void:
	if not file.has_section("graphics"):
		return
	preset = file.get_value("graphics", "preset", preset) as int
	is_calibrated = file.get_value("graphics", "measured", false) as bool
	render_scale = file.get_value("graphics", "render_scale", render_scale) as float
	field_of_view = file.get_value("graphics", "field_of_view", field_of_view) as float
	brightness = file.get_value("graphics", "brightness", brightness) as float
	for key: StringName in graphics:
		var last: int = (GraphicsOptions.CHOICES[key]["choices"] as Array).size() - 1
		graphics[key] = clampi(file.get_value("graphics", String(key), graphics[key]) as int, 0, last)


func _bind(action: StringName, event: InputEvent) -> void:
	InputMap.action_erase_events(action)
	InputMap.action_add_event(action, event)
