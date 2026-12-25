extends SceneTree
## Builds assets/models/entities/motion.res from motion.json. See tools/README.md.
##   godot --headless --path . --script <this file> -- <motion.json>


## Every exported bone rests at this angle: Blender's upright axes seen from Godot's.
const REST: Quaternion = Quaternion(-0.70710678, 0.0, 0.0, 0.70710678)


func _init() -> void:
	var clips: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
	var library: AnimationLibrary = AnimationLibrary.new()
	for clip_name: String in clips:
		var clip: Dictionary = clips[clip_name]
		var fps: float = clip["fps"]
		var animation: Animation = Animation.new()
		animation.step = 1.0 / fps
		animation.length = (clip["hips"].size() - 1) / fps
		animation.loop_mode = Animation.LOOP_LINEAR if clip["loop"] else Animation.LOOP_NONE
		# Hip heights per second, so the feet can be matched to the ground.
		animation.set_meta(&"speed", clip["speed"])
		for bone: String in clip["bones"]:
			var track: int = animation.add_track(Animation.TYPE_ROTATION_3D)
			animation.track_set_path(track, "Skeleton3D:" + bone)
			var keys: Array = clip["bones"][bone]
			for i: int in keys.size():
				var q: Array = keys[i]
				var turn: Quaternion = Quaternion(q[0], q[1], q[2], q[3]).normalized() * REST
				if bone != "Hips":
					turn = REST.inverse() * turn
				animation.rotation_track_insert_key(track, i / fps, turn)
		var hips: int = animation.add_track(Animation.TYPE_POSITION_3D)
		animation.track_set_path(hips, "Skeleton3D:Hips")
		for i: int in clip["hips"].size():
			var p: Array = clip["hips"][i]
			# Skeleton3D.motion_scale multiplies this by the body's own hip height.
			animation.position_track_insert_key(hips, i / fps, Vector3(p[0], 1.0 + p[1], p[2]))
		animation.optimize()
		library.add_animation(clip_name, animation)
	print(library.get_animation_list().size(), " clips, error ", ResourceSaver.save(library, "res://assets/models/entities/motion.res", ResourceSaver.FLAG_COMPRESS))
	quit()
