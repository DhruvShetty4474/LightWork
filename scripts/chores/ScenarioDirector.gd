class_name ScenarioDirector
extends Node
## Keeps the night from ever feeling quite right. Voices among the trees, somebody busy in the next room,
## a thing that isn't where it was. Nothing shows itself, and whatever is heard stops when the clerk
## goes to look. A few times a night it also lets the Pursuer out.

## What may happen, with the hour from which it does.
const INSIDE: Dictionary[StringName, int] = {
	&"woods_voice": 0, &"steps": 0, &"busy": 0, &"murmur": 1, &"door": 1, &"moved": 1, &"dark_room": 1,
	&"undone": 2, &"extra_line": 2, &"back_door": 2, &"phone": 2, &"finished": 3, &"silence": 3,
}
const WOODS: Dictionary[StringName, int] = {
	&"woods_voice": 0, &"twig": 0, &"woods_murmur": 0, &"answer": 0, &"wood_knock": 0, &"followed": 1,
	&"left_on_path": 1, &"lantern_out": 1, &"silence": 2, &"station_dark": 2, &"whisper": 3,
}
## Too much of these gives the game away.
const LIMITS: Dictionary[StringName, int] = {
	&"moved": 3, &"left_on_path": 1, &"undone": 2, &"finished": 1, &"phone": 1, &"station_dark": 1, &"whisper": 2, &"back_door": 2,
}
## Rooms as a walk from one end to the other, and the lamp in each.
const ROOMS: Dictionary[StringName, Array] = {
	&"Storage": [Vector3(1.4, 0.0, -10.4), Vector3(3.7, 0.0, -10.4)],
	&"Cold": [Vector3(-3.2, 0.0, -10.4), Vector3(0.4, 0.0, -10.4)],
	&"Staff": [Vector3(4.8, 0.0, -10.7), Vector3(6.6, 0.0, -10.7)],
	&"Office": [Vector3(7.9, 0.0, -10.0), Vector3(9.3, 0.0, -10.0)],
	&"Toilet": [Vector3(6.6, 0.0, -5.2), Vector3(6.8, 0.0, -1.2)],
	&"ShopDoor": [Vector3(4.6, 0.0, -5.3), Vector3(-3.4, 0.0, -5.4)],
}
## Work somebody seems to be doing in there.
const WORK: Array[Array] = [
	[&"mop", &"mop", &"mop"], [&"place_can", &"place_can", &"place_box"], [&"pour", &"squeak", &"pour"],
	[&"box_open", &"bag_rustle", &"place_box"], [&"page", &"page", &"key_press"],
]
const LINES: Array[String] = [
	"Check the back room", "Bring the other one in", "Leave the light on for him", "Same as last night",
	"Wash the dishes again", "Don't answer it", "Three, not two",
]
## Where a thing from the shelves turns up.
const PLACES: Array[Vector3] = [
	Vector3(-9.45, 1.03, -2.6), Vector3(-9.45, 1.03, -4.6), Vector3(-6.6, 1.02, -8.45), Vector3(6.3, 0.78, -9.5), Vector3(8.2, 0.78, -11.4),
]
const LAMP_SECONDS: float = 40.0
## The clerk is this close, or sees this far into it, and it stops.
const HEARD_OUT: float = 3.6
const SEEN_OUT: float = 9.0
const STEP_GAP: float = 0.62

@export var early_gap: Vector2 = Vector2(38.0, 60.0)
@export var late_gap: Vector2 = Vector2(18.0, 34.0)
## Share of those gaps in the woods, where there is less to do than listen.
@export var woods_share: float = 0.6
@export var pace_early: float = 2.0
@export var pace_late: float = 2.75

var pursuer: Pursuer

var _wait: float = 0.0
var _counts: Dictionary[StringName, int] = {}
var _last: StringName = &""
var _steps_left: int = 0
var _until_step: float = 0.0
var _hunts: Array[int] = []
## Noises still to come: {after, id, at, volume, pitch}.
var _score: Array[Dictionary] = []
var _source: Vector3 = Vector3.ZERO
var _sounding: AudioStreamPlayer3D


func _ready() -> void:
	EventBus.shift_started.connect(_on_shift_started)
	EventBus.shift_ended.connect(_on_shift_ended)
	EventBus.clock_changed.connect(_on_clock_changed)


func _process(delta: float) -> void:
	_play_score(delta)
	_follow(delta)
	# When it is near, everything else holds its breath.
	if is_instance_valid(pursuer):
		return
	_wait -= delta
	if _wait > 0.0:
		return
	var is_away: bool = Forest.is_in_woods(_player().global_position)
	var lateness: float = float(ShiftManager.hour) / ShiftManager.shift.end_hour
	var gap: Vector2 = early_gap.lerp(late_gap, lateness)
	_wait = randf_range(gap.x, gap.y) * (woods_share if is_away else 1.0)
	var kinds: Dictionary[StringName, int] = WOODS if is_away else INSIDE
	var options: Array[StringName] = kinds.keys()
	options.shuffle()
	for kind: StringName in options:
		var is_spent: bool = _counts.get(kind, 0) >= LIMITS.get(kind, 99)
		if kind != _last and not is_spent and ShiftManager.hour >= kinds[kind] and play(kind):
			_last = kind
			_counts[kind] = _counts.get(kind, 0) + 1
			return


## Makes one happen now. Returns false when there is nothing for it to work with.
func play(kind: StringName) -> bool:
	match kind:
		&"woods_voice":
			return _sound(&"woods_voice", _among_trees(randf_range(20.0, 32.0)))
		&"woods_murmur":
			return _sound(&"room_murmur", _among_trees(randf_range(14.0, 20.0)), 5.0)
		&"answer":
			# First from one side, then from the other.
			var way: Vector3 = _direction() * 26.0
			_score = [
				{"after": 0.0, "id": &"woods_voice", "at": _player().global_position + way},
				{"after": 7.0, "id": &"woods_voice", "at": _player().global_position - way},
			]
			_source = Vector3.INF
			return true
		&"wood_knock":
			var trunk: Vector3 = _among_trees(randf_range(18.0, 28.0))
			_score.clear()
			for i: int in 3:
				_score.append({"after": 0.0 if i == 0 else 1.3, "id": &"twig", "at": trunk, "volume": 8.0, "pitch": 0.45})
			_source = trunk
			return true
		&"twig":
			return _sound(&"twig", _player().global_position + _player().global_basis.z * randf_range(6.0, 10.0))
		&"whisper":
			return _sound(&"near_whisper", _player().global_position + _player().global_basis.z * 2.5 + Vector3.UP * 1.5, -4.0)
		&"steps":
			return _walk_through(_pick_room())
		&"busy":
			return _work_in(_pick_room())
		&"murmur":
			var room: StringName = _pick_room()
			return room != &"" and _sound(&"room_murmur", _middle(room), 3.0)
		&"door":
			return _open_door()
		&"back_door":
			var handle: Vector3 = Vector3(9.95, 1.0, -6.8)
			return not _is_noticeable(handle) and _sound(&"rattle", handle)
		&"dark_room":
			return _darken(_pick_room())
		&"moved":
			return _move_something(PLACES.pick_random() as Vector3)
		&"left_on_path":
			return _leave_on_path()
		&"undone":
			return _undo([&"dishes", &"tables", &"windows", &"staff_table"])
		&"lantern_out":
			return _undo([&"lanterns"])
		&"finished":
			return _finish_one()
		&"extra_line":
			EventBus.chore_whispered.emit(LINES.pick_random() as String)
			return true
		&"phone":
			(get_tree().get_first_node_in_group(Phone.GROUP) as Phone).ring(16.0)
			return true
		&"followed":
			_steps_left = 14
			return true
		&"station_dark":
			# From out here it is only a light going out between the trees.
			_disturb(&"blackout", 6.0)
			return true
		&"silence":
			_go_quiet(randf_range(8.0, 14.0))
			return true
	return false


## Lets it out now.
func start_hunt() -> Pursuer:
	if is_instance_valid(pursuer):
		return pursuer
	_score.clear()
	_steps_left = 0
	var lateness: float = float(ShiftManager.hour) / ShiftManager.shift.end_hour
	pursuer = Pursuer.release(get_tree().current_scene, _player(), lerpf(pace_early, pace_late, lateness))
	return pursuer


func _on_shift_started() -> void:
	_counts.clear()
	_score.clear()
	_last = &""
	_steps_left = 0
	_hunts = ShiftManager.plan.hunts.duplicate()
	# Let the clerk read the list first.
	_wait = early_gap.y
	set_process(true)


func _on_shift_ended(_survived: bool) -> void:
	set_process(false)
	_hunts.clear()
	if is_instance_valid(pursuer):
		pursuer.queue_free()


func _on_clock_changed(hour: int, minute: int) -> void:
	if is_processing() and not _hunts.is_empty() and hour * 60 + minute >= _hunts[0]:
		_hunts.remove_at(0)
		start_hunt()


func _player() -> Player:
	return get_tree().get_first_node_in_group(&"player") as Player


func _direction() -> Vector3:
	var way: Vector2 = Vector2.from_angle(randf() * TAU)
	return Vector3(way.x, 0.0, way.y)


## Out in the trees around the clerk. From the store that means behind it.
func _among_trees(distance: float) -> Vector3:
	var player: Player = _player()
	if not Forest.is_in_woods(player.global_position):
		return Vector3(randf_range(-14.0, 14.0), 1.6, randf_range(-26.0, -19.0))
	return player.global_position + _direction() * distance + Vector3.UP * 1.6


func _middle(room: StringName) -> Vector3:
	return ((ROOMS[room][0] as Vector3) + (ROOMS[room][1] as Vector3)) * 0.5 + Vector3.UP


## A room the clerk isn't in and can't see into.
func _pick_room() -> StringName:
	var rooms: Array[StringName] = ROOMS.keys().filter(
		func(room: StringName) -> bool:
			return not _is_noticeable(_middle(room)) and not _is_noticeable(ROOMS[room][0] as Vector3 + Vector3.UP) \
				and not _is_noticeable(ROOMS[room][1] as Vector3 + Vector3.UP)
	)
	return &"" if rooms.is_empty() else rooms.pick_random() as StringName


## Near enough to walk in on, or in plain sight whichever way the clerk is looking.
func _is_noticeable(point: Vector3) -> bool:
	var player: Player = _player()
	var eye: Vector3 = player.camera.global_position
	var distance: float = eye.distance_to(point)
	return distance < HEARD_OUT or (distance < SEEN_OUT and player.has_clear_line(eye, point))


func _sound(id: StringName, at: Vector3, volume: float = 0.0) -> bool:
	_score = [{"after": 0.0, "id": id, "at": at, "volume": volume}]
	_source = at
	return true


func _walk_through(room: StringName) -> bool:
	if room == &"":
		return false
	var from: Vector3 = ROOMS[room][0]
	var to: Vector3 = ROOMS[room][1]
	if randf() < 0.5:
		from = ROOMS[room][1]
		to = ROOMS[room][0]
	var count: int = maxi(ceili(from.distance_to(to) / 0.6), 5)
	_score.clear()
	for i: int in count:
		var at: Vector3 = from.lerp(to, float(i) / (count - 1))
		_score.append({"after": 0.58, "id": StringName("step_" + Footsteps.get_surface(_player(), at + Vector3.UP * 0.05)), "at": at, "volume": 7.0, "pitch": 0.92})
	_source = _middle(room)
	return true


func _work_in(room: StringName) -> bool:
	if room == &"":
		return false
	_score.clear()
	for id: StringName in WORK.pick_random():
		_score.append({"after": randf_range(0.9, 1.6), "id": id, "at": _middle(room), "volume": 8.0})
	_source = _middle(room)
	return true


## Plays what was planned, one noise after another. Going to look ends it, in the middle of a word if need be.
func _play_score(delta: float) -> void:
	var is_sounding: bool = _sounding != null and _sounding.playing and _sounding.global_position.is_equal_approx(_source)
	if (is_sounding or not _score.is_empty()) and _source != Vector3.INF and _player().global_position.distance_to(_source) < 30.0:
		var is_caught: bool = _is_noticeable(_source) and not Forest.is_in_woods(_source)
		if is_caught:
			_score.clear()
			if is_sounding:
				_sounding.stop()
			return
	if _score.is_empty():
		return
	_score[0]["after"] = float(_score[0]["after"]) - delta
	if float(_score[0]["after"]) > 0.0:
		return
	var note: Dictionary = _score.pop_front()
	_sounding = AudioManager.play_at(
		note["id"] as StringName, note["at"] as Vector3, note.get("volume", 0.0) as float, note.get("pitch", 1.0) as float
	)


func _open_door() -> bool:
	var doors: Array[Node] = get_tree().get_nodes_in_group(Door.GROUP).filter(
		func(node: Node) -> bool: return not _is_noticeable((node as Door).get_doorway())
	)
	if doors.is_empty():
		return false
	var door: Door = doors.pick_random() as Door
	if door.is_open:
		door.close()
	else:
		door.open()
	return true


## Off while nobody is in there. It comes back by itself.
func _darken(room: StringName) -> bool:
	var lights: Node = get_tree().get_first_node_in_group(StoreLights.GROUP)
	var lamp: Light3D = lights.get_node_or_null(String(room)) as Light3D if room != &"" and room != &"ShopDoor" else null
	if lamp == null or not lamp.visible:
		return false
	lamp.hide()
	get_tree().create_timer(LAMP_SECONDS, false).timeout.connect(lamp.show)
	return true


## Something from the shelves, standing where nobody put it.
func _move_something(to: Vector3) -> bool:
	if _is_noticeable(to):
		return false
	var shelves: Array[ProductShelf] = StoreStock.find(get_tree()).get_shelves().filter(
		func(shelf: ProductShelf) -> bool: return shelf.stock > 1 and shelf.door == null and not _is_noticeable(shelf.global_position)
	)
	if shelves.is_empty():
		return false
	var item: Product = (shelves.pick_random() as ProductShelf).take_unit()
	item.release(get_tree().current_scene, Transform3D(Basis(Vector3.UP, randf() * TAU), to))
	return true


## The same, on a trail the clerk is walking.
func _leave_on_path() -> bool:
	var forest: Forest = get_tree().get_first_node_in_group(Forest.GROUP) as Forest
	var player: Player = _player()
	var spots: Array[Vector3] = []
	for trail: PackedVector2Array in forest.trails:
		for i: int in trail.size() - 1:
			for share: float in [0.1, 0.3, 0.5, 0.7, 0.9]:
				var on_trail: Vector2 = trail[i].lerp(trail[i + 1], share)
				var at: Vector3 = Vector3(on_trail.x, -0.1, on_trail.y)
				var distance: float = at.distance_to(player.global_position)
				if Forest.is_in_woods(at) and distance > 11.0 and distance < 26.0 and not player.sees_point(at + Vector3.UP * 0.3, 0.5):
					spots.append(at)
	return not spots.is_empty() and _move_something(spots.pick_random() as Vector3)


func _undo(ids: Array[StringName]) -> bool:
	var spots: Array[ChoreSpot] = []
	for id: StringName in ids:
		for spot: ChoreSpot in ChoreList.find(get_tree()).get_spots(id):
			if spot.done_steps > 0 and not _is_noticeable(spot.global_position):
				spots.append(spot)
	if spots.is_empty():
		return false
	(spots.pick_random() as ChoreSpot).undo_step()
	return true


## Ticked off, and nobody says a word about it.
func _finish_one() -> bool:
	var list: ChoreList = ChoreList.find(get_tree())
	var spots: Array[ChoreSpot] = []
	for chore: ChoreData in list.chores:
		for spot: ChoreSpot in list.get_spots(chore.id):
			if spot.is_needed and spot.steps == 1 and not _is_noticeable(spot.global_position):
				spots.append(spot)
	if spots.is_empty():
		return false
	(spots.pick_random() as ChoreSpot).finish_step()
	return true


func _disturb(kind: StringName, seconds: float) -> void:
	ShiftManager.set_disturbance(kind, true)
	get_tree().create_timer(seconds, false).timeout.connect(ShiftManager.set_disturbance.bind(kind, false))


func _go_quiet(seconds: float) -> void:
	var tween: Tween = create_tween()
	tween.tween_property(AudioManager, "hush", 0.6, 2.0)
	tween.tween_interval(seconds)
	tween.tween_property(AudioManager, "hush", 0.0, 4.0)


## Steps a little behind the clerk's own. They stop when the clerk does.
func _follow(delta: float) -> void:
	if _steps_left <= 0:
		return
	_until_step -= delta
	if _until_step > 0.0:
		return
	_until_step = STEP_GAP
	var player: Player = _player()
	if player.is_moving():
		_steps_left -= 1
		AudioManager.play_at(&"step_gravel", player.global_position + player.global_basis.z * 6.0, 1.0, 0.85)
