class_name EntitySounds
extends Node3D
## Everything an entity can be heard doing: its presence, footsteps, voice and attack.

const STEP_LENGTH: float = 0.75

var _data: EntityData
var _voice: VoiceData
var _murmur: float = randf_range(3.0, 6.0)
var _walked: float = 0.0
var _has_alerted: bool = false

@onready var presence: AudioStreamPlayer3D = $Presence
@onready var voice: AudioStreamPlayer3D = $Voice
@onready var steps: AudioStreamPlayer3D = $Steps
@onready var _footstep: AudioStream = steps.stream


func setup(data: EntityData, body_name: StringName) -> void:
	_data = data
	var suited: Array[VoiceData] = data.voices.filter(
		func(each: VoiceData) -> bool: return each.bodies.is_empty() or each.bodies.has(body_name)
	)
	if not suited.is_empty():
		_voice = suited.pick_random() as VoiceData
	if data.loop_sound != null:
		presence.stream = data.loop_sound
		presence.play(randf() * data.loop_sound.get_length())


## Something only the cameras can see is only heard through the monitor.
func play_from(node: Node3D) -> void:
	top_level = true
	global_position = node.global_position


func tick(delta: float, dangerous: bool) -> void:
	if _data.is_customer():
		return
	if dangerous and not _has_alerted:
		_has_alerted = true
		if _data.alert_sound != null:
			_play_loose(_data.alert_sound, -4.0)
	_murmur -= delta
	if _murmur <= 0.0:
		_murmur = randf_range(5.0, 9.0) if dangerous else randf_range(9.0, 16.0)
		greet()


func add_distance(distance: float) -> void:
	_walked += distance
	var pitch: float = _data.appearance.step_pitch
	if _walked >= STEP_LENGTH and pitch > 0.0:
		_walked = 0.0
		play_once(_footstep, pitch * randf_range(0.9, 1.1), 4.0 if pitch < 0.7 else -8.0)


## A single noise at its feet or hands.
func play_once(stream: AudioStream, pitch: float, volume: float) -> void:
	steps.stream = stream
	steps.pitch_scale = pitch
	steps.volume_db = volume
	steps.play()


func greet() -> void:
	if _voice != null:
		_say(_voice.greet)


func thank() -> void:
	if _voice != null:
		_say(_voice.thanks)


func complain() -> void:
	if _voice != null:
		_say(_voice.refused)


func give_up() -> void:
	if _voice != null:
		_say(_voice.gave_up)


func attack() -> void:
	voice.stop()
	presence.stop()
	if _data.attack_sound != null:
		_play_loose(_data.attack_sound, 2.0)


func _say(recordings: Array[AudioStream]) -> void:
	if recordings.is_empty():
		return
	voice.stream = recordings.pick_random() as AudioStream
	voice.play()
	if _data.is_customer():
		# Recordings are named after the words in them.
		EventBus.subtitle_shown.emit(voice.stream.resource_path.get_file().get_basename().capitalize())


## Plays in the player's head, and outlives the entity.
func _play_loose(stream: AudioStream, volume: float) -> void:
	var player: AudioStreamPlayer = AudioStreamPlayer.new()
	player.stream = stream
	player.volume_db = volume
	player.finished.connect(player.queue_free)
	owner.get_parent().add_child(player)
	player.play()
