extends Node
## Plays every sound that isn't an entity's own voice, from a fixed pool of players: by id,
## with variations, limits, priorities, fades and muffling through walls.

const FOLDER: String = "res://data/sounds"
const VOICES: int = 24
const FLAT_VOICES: int = 8
const SILENT_DB: float = -60.0
## What a wall does to a sound.
const WALL_DB: float = -8.0
const WALL_CUTOFF: float = 900.0
const OPEN_CUTOFF: float = 20500.0
const OCCLUSION_SECONDS: float = 0.15
const INDOOR_GROUP: StringName = &"indoors"

var sounds: Dictionary[StringName, SoundData] = {}
## Drops everything in the background, for the moments when quiet is worse.
var hush: float = 0.0

var _pool: Array[AudioStreamPlayer3D] = []
var _flat: Array[AudioStreamPlayer] = []
var _loops: Dictionary[StringName, AudioStreamPlayer] = {}
var _loop_levels: Dictionary[StringName, float] = {}
var _playing: Dictionary[Node, SoundData] = {}
var _ready_at: Dictionary[StringName, int] = {}
var _last_pick: Dictionary[StringName, int] = {}
## Players elsewhere in the game that walls should muffle too, with their own volume.
var _tracked: Dictionary[AudioStreamPlayer3D, float] = {}
var _occlusion_timer: float = 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for file: String in ResourceLoader.list_directory(FOLDER):
		var sound: SoundData = load(FOLDER.path_join(file)) as SoundData
		if sound != null:
			sounds[sound.id] = sound
	for i: int in VOICES:
		var voice: AudioStreamPlayer3D = AudioStreamPlayer3D.new()
		voice.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(voice)
		_pool.append(voice)
	for i: int in FLAT_VOICES:
		var voice: AudioStreamPlayer = AudioStreamPlayer.new()
		add_child(voice)
		_flat.append(voice)


func _process(delta: float) -> void:
	for id: StringName in _loops:
		_update_loop(id, delta)
	_occlusion_timer -= delta
	if _occlusion_timer <= 0.0:
		_occlusion_timer = OCCLUSION_SECONDS
		_update_occlusion()


## A sound at a place in the world. An empty bus uses the sound's own.
func play_at(
	id: StringName, position: Vector3, volume_db: float = 0.0, pitch: float = 1.0, bus: StringName = &""
) -> AudioStreamPlayer3D:
	var sound: SoundData = _allow(id)
	if sound == null:
		return null
	var ear: Vector3 = _get_ear()
	if ear.distance_to(position) > sound.max_distance:
		return null
	var voice: AudioStreamPlayer3D = _find_voice(_pool, sound) as AudioStreamPlayer3D
	if voice == null:
		return null
	voice.stream = _pick(sound)
	voice.global_position = position
	voice.bus = sound.bus if bus == &"" else bus
	voice.pitch_scale = maxf(sound.pitch * pitch * (1.0 + randf_range(-1.0, 1.0) * sound.pitch_variation), 0.05)
	voice.max_distance = sound.max_distance
	voice.unit_size = sound.unit_size
	voice.attenuation_model = sound.attenuation
	voice.volume_db = sound.volume_db + volume_db + randf_range(-1.0, 1.0) * sound.volume_variation
	voice.attenuation_filter_cutoff_hz = OPEN_CUTOFF
	if sound.is_occluded and _is_behind_wall(ear, position):
		voice.volume_db += WALL_DB
		voice.attenuation_filter_cutoff_hz = WALL_CUTOFF
	voice.play()
	_playing[voice] = sound
	return voice


## A sound with no place: the interface, or something in the player's own head.
func has_sound(id: StringName) -> bool:
	return sounds.has(id)


func play_ui(id: StringName, volume_db: float = 0.0) -> void:
	var sound: SoundData = _allow(id)
	if sound == null:
		return
	var voice: AudioStreamPlayer = _find_voice(_flat, sound) as AudioStreamPlayer
	if voice == null:
		return
	voice.stream = _pick(sound)
	voice.bus = sound.bus
	voice.pitch_scale = sound.pitch * (1.0 + randf_range(-1.0, 1.0) * sound.pitch_variation)
	voice.volume_db = sound.volume_db + volume_db
	voice.play()
	_playing[voice] = sound


## How loud a background loop should be, from 0 to 1. It fades there and stops at 0.
func set_loop(id: StringName, level: float) -> void:
	if not sounds.has(id):
		return
	if not _loops.has(id):
		if level <= 0.0:
			return
		var player: AudioStreamPlayer = AudioStreamPlayer.new()
		player.stream = sounds[id].streams[0]
		player.bus = sounds[id].bus
		player.volume_db = SILENT_DB
		add_child(player)
		_loops[id] = player
	_loop_levels[id] = level


func stop_loops() -> void:
	for id: StringName in _loop_levels:
		_loop_levels[id] = 0.0


func is_playing(id: StringName) -> bool:
	return _count(id) > 0 or (_loops.has(id) and _loops[id].playing)


## Lets walls muffle a player that belongs to something else. It is forgotten once freed.
func track(player: AudioStreamPlayer3D) -> void:
	if not _tracked.has(player):
		player.tree_exiting.connect(func() -> void: _tracked.erase(player), CONNECT_ONE_SHOT)
	_tracked[player] = player.volume_db


## Changes how loud a tracked player is in the open.
func set_tracked_volume(player: AudioStreamPlayer3D, volume_db: float) -> void:
	_tracked[player] = volume_db
	player.volume_db = volume_db


func is_indoors(point: Vector3) -> bool:
	for node: Node in get_tree().get_nodes_in_group(INDOOR_GROUP):
		var shape: CollisionShape3D = node.get_node("CollisionShape3D") as CollisionShape3D
		var local: Vector3 = shape.to_local(point).abs()
		var half: Vector3 = (shape.shape as BoxShape3D).size * 0.5
		if local.x < half.x and local.y < half.y and local.z < half.z:
			return true
	return false


func _allow(id: StringName) -> SoundData:
	if not sounds.has(id):
		push_warning("No sound called %s" % id)
		return null
	var sound: SoundData = sounds[id]
	var now: int = Time.get_ticks_msec()
	if now < _ready_at.get(id, 0) or _count(id) >= sound.max_instances:
		return null
	if sound.chance < 1.0 and randf() > sound.chance:
		return null
	_ready_at[id] = now + int(sound.cooldown * 1000.0)
	return sound


func _count(id: StringName) -> int:
	var count: int = 0
	for voice: Node in _playing:
		if _playing[voice].id == id and voice.get("playing") as bool:
			count += 1
	return count


## A free voice, or else the least important one if it matters less than this.
func _find_voice(voices: Array, sound: SoundData) -> Node:
	var weakest: Node = null
	for voice: Node in voices:
		if not voice.get("playing") as bool:
			return voice
		if weakest == null or _playing[voice].priority < _playing[weakest].priority:
			weakest = voice
	return weakest if _playing[weakest].priority < sound.priority else null


func _pick(sound: SoundData) -> AudioStream:
	var index: int = randi() % sound.streams.size()
	if index == _last_pick.get(sound.id, -1):
		index = (index + 1) % sound.streams.size()
	_last_pick[sound.id] = index
	return sound.streams[index]


func _update_loop(id: StringName, delta: float) -> void:
	var player: AudioStreamPlayer = _loops[id]
	var sound: SoundData = sounds[id]
	var level: float = _loop_levels[id] * (1.0 - hush)
	var target: float = sound.volume_db + linear_to_db(maxf(level, 0.001))
	var seconds: float = sound.fade_in_seconds if target > player.volume_db else sound.fade_out_seconds
	player.volume_db = move_toward(player.volume_db, target, delta * 50.0 / maxf(seconds, 0.05))
	if level > 0.0 and not player.playing:
		player.play(randf() * player.stream.get_length())
	elif level <= 0.0 and player.volume_db <= SILENT_DB + sound.volume_db + 1.0:
		player.stop()


func _update_occlusion() -> void:
	if get_viewport().get_camera_3d() == null:
		return
	var ear: Vector3 = _get_ear()
	for player: AudioStreamPlayer3D in _tracked.keys():
		if not player.playing:
			continue
		var is_muffled: bool = _is_behind_wall(ear, player.global_position)
		var base: float = _tracked[player]
		player.volume_db = lerpf(player.volume_db, base + (WALL_DB if is_muffled else 0.0), 0.5)
		player.attenuation_filter_cutoff_hz = lerpf(
			player.attenuation_filter_cutoff_hz, WALL_CUTOFF if is_muffled else OPEN_CUTOFF, 0.5
		)


func _get_ear() -> Vector3:
	var camera: Camera3D = get_viewport().get_camera_3d()
	return camera.global_position if camera != null else Vector3.ZERO


## World only. Closed doors count as walls, glass doesn't.
func _is_behind_wall(ear: Vector3, point: Vector3) -> bool:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera == null or ear.distance_squared_to(point) < 0.5:
		return false
	# Stops short, so that a thing lying on the floor isn't muffled by it.
	var target: Vector3 = point.lerp(ear, 0.04) + Vector3.UP * 0.15
	var query: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(ear, target, 1)
	return not camera.get_world_3d().direct_space_state.intersect_ray(query).is_empty()
