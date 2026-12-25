extends TestSuite
## Sounds: all there, credited, from the right place, over the right floor, and not too many.

const SOURCES: Array[String] = ["res://scripts", "res://scenes", "res://data/entities"]
const LOOPS: Array[StringName] = [&"crickets", &"wind", &"rain", &"rain_roof", &"store_hum", &"dread", &"heartbeat"]
const BUSES: Array[StringName] = [&"SFX", &"Environment", &"Music", &"Voices", &"Entities", &"Horror", &"UI", &"Movement"]


func run() -> void:
	_check_files()
	_check_credits()
	for source: String in SOURCES:
		_check_calls(source)
	await _check_surfaces()
	await _check_limits()
	await _check_occlusion()
	_check_buses()


func _check_files() -> void:
	for id: StringName in AudioManager.sounds:
		var sound: SoundData = AudioManager.sounds[id]
		check(not sound.streams.is_empty() and not sound.streams.has(null), "%s has recordings" % id)
		check(AudioServer.get_bus_index(sound.bus) >= 0, "%s has a bus" % id)
		check(sound.is_loop == LOOPS.has(id), "%s is a loop only if it should be" % id)
		for stream: AudioStream in sound.streams:
			check(stream.get_length() > 0.05, "%s isn't empty" % stream.resource_path)
			if sound.is_loop:
				check((stream as AudioStreamOggVorbis).loop, "%s repeats" % stream.resource_path)
	for id: StringName in LOOPS:
		check(AudioManager.has_sound(id), "%s exists" % id)


func _check_credits() -> void:
	var text: String = FileAccess.get_file_as_string("res://CREDITS.md")
	if text.is_empty():
		return
	for file: String in DirAccess.get_files_at("res://assets/audio/sfx") + DirAccess.get_files_at("res://assets/audio/loops"):
		if file.get_extension() in ["wav", "ogg"]:
			var stem: String = file.get_basename().rstrip("0123456789").trim_suffix("_")
			check(text.contains("/" + stem), "%s is credited" % file)


## Every id written in code or data is a sound that exists.
func _check_calls(folder: String) -> void:
	for sub: String in DirAccess.get_directories_at(folder):
		_check_calls(folder.path_join(sub))
	var finder: RegEx = RegEx.create_from_string("(?:play_at\\(|play_ui\\(|set_loop\\(|sound(?:: StringName)? = )&\"(\\w+)\"")
	for file: String in DirAccess.get_files_at(folder):
		if not file.get_extension() in ["gd", "tscn", "tres"]:
			continue
		for found: RegExMatch in finder.search_all(FileAccess.get_file_as_string(folder.path_join(file))):
			var id: String = found.get_string(1)
			var is_prefix: bool = id.ends_with("_")
			check(is_prefix or AudioManager.has_sound(StringName(id)), "%s plays '%s'" % [file, id])


func _check_surfaces() -> void:
	Atmosphere.is_raining = false
	var places: Dictionary[StringName, Vector3] = {
		&"tile": Vector3(-3.9, 0.0, -2.6), &"wood": Vector3(5.2, 0.0, -8.3), &"metal": Vector3(-1.3, 0.0, -10.2), &"concrete": Vector3(1.9, 0.0, -10.4),
	}
	for surface: StringName in places:
		var found: StringName = Footsteps.get_surface(player, places[surface] + Vector3.UP * 0.02)
		check(found == surface, "%s underfoot at %s, found %s" % [surface, places[surface], found])
	for surface: String in ["tile", "concrete", "metal", "gravel", "wet", "carpet", "wood"]:
		check(AudioManager.sounds[StringName("step_" + surface)].streams.size() >= 4, "%s has enough different steps" % surface)
	Spill.make(store, Vector3(-3.9, 0.1, -2.6))
	await wait_physics(3)
	check(Footsteps.get_surface(player, Vector3(-3.9, 0.0, -2.6)) == &"wet", "a puddle sounds wet")
	Atmosphere.is_raining = true
	check(Footsteps.get_surface(player, Vector3(6.0, -0.12, 11.0)) == &"wet", "rain makes the forecourt wet")
	check(Footsteps.get_surface(player, Vector3(5.2, 0.0, -8.3)) == &"wood", "but not the office")
	Atmosphere.is_raining = false


func _check_limits() -> void:
	for i: int in 40:
		AudioManager.play_at(&"drop_can", Vector3(-3.9, 1.0, -3.0))
	await get_tree().process_frame
	check(AudioManager._count(&"drop_can") <= AudioManager.sounds[&"drop_can"].max_instances, "forty cans at once make %d sounds" % AudioManager._count(&"drop_can"))
	var where: Vector3 = Vector3(3.0, 1.0, -2.0)
	await wait(1.2)
	AudioManager.play_at(&"knock", where)
	check(AudioManager._pool.any(func(voice: AudioStreamPlayer3D) -> bool: return voice.playing and voice.global_position.is_equal_approx(where)), "a sound comes from its place")


func _check_occlusion() -> void:
	await stand(Vector3(-3.9, 0.05, -1.7), Vector3(-3.9, 1.0, -4.0))
	var ear: Vector3 = player.camera.global_position
	check(AudioManager._is_behind_wall(ear, Vector3(2.4, 1.2, -11.0)), "the storage room is behind walls")
	check(not AudioManager._is_behind_wall(ear, Vector3(-3.4, 1.5, -4.6)), "the next aisle isn't")
	check(AudioManager.is_indoors(ear) and not AudioManager.is_indoors(Vector3(1.4, 1.2, 9.0)), "inside and outside are told apart")


func _check_buses() -> void:
	for bus: StringName in BUSES:
		check(AudioServer.get_bus_index(bus) > 0, "%s can be turned down by itself" % bus)
