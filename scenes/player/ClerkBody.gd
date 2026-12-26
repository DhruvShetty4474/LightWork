class_name ClerkBody
extends EntityVisual
## The clerk's own body. Bends its knees to crouch and puts its hands on whatever it is carrying.

## From the elbow to the palm, seen with the arm hanging: outwards, up, back.
const PALM: Vector3 = Vector3(-0.03, -0.31, -0.07)
## Shoulders give this much, in metres, before a hand falls short.
const SHOULDER_GIVE: float = 0.25

## How far the hips are lowered, in metres.
var crouch: float = 0.0

var _hand_points: Dictionary[String, Vector3] = {"L": Vector3.ZERO, "R": Vector3.ZERO}
var _hand_weights: Dictionary[String, float] = {"L": 0.0, "R": 0.0}


## Where a palm should be, in the world. side is "L" or "R", weight 0 lets the arm swing.
func set_hand(side: String, point: Vector3, weight: float) -> void:
	_hand_points[side] = point
	_hand_weights[side] = weight


func get_palm(side: String) -> Vector3:
	return _skeleton.global_transform * _palm(side)


func _process(delta: float) -> void:
	super(delta)
	if _skeleton == null:
		return
	_squat()
	for side: String in _hand_weights:
		_skeleton.set_bone_pose_position(_bone("Arm" + side), _skeleton.get_bone_rest(_bone("Arm" + side)).origin)
		if _hand_weights[side] > 0.01:
			_place_hand(side, _hand_weights[side])


func _squat() -> void:
	var drop: float = crouch / scale.y
	if drop < 0.01:
		return
	var leg: float = get_rest_height(&"LegL") - get_rest_height(&"FootL")
	var bend: float = acos(clampf(1.0 - drop / leg, 0.1, 1.0))
	var hips: int = _bone(&"Hips")
	_skeleton.set_bone_pose_position(hips, _skeleton.get_bone_pose_position(hips) + Vector3.DOWN * drop)
	var straight: float = bend
	for side: String in ["L", "R"]:
		bend = straight
		var foot: StringName = StringName("Foot" + side)
		var stood: float = _origin(foot).y + drop
		_fold(side, bend)
		# Legs are never quite straight to begin with, so the first guess lifts the foot.
		for attempt: int in 3:
			var lifted: float = _origin(foot).y - stood
			var give: float = clampf(lifted / (leg * maxf(sin(bend), 0.3)), -0.4, 0.4)
			bend -= give
			_fold(side, -give)


func _fold(side: String, angle: float) -> void:
	_bend("Leg" + side, Vector3(angle, 0.0, 0.0))
	_bend("Shin" + side, Vector3(-angle * 2.0, 0.0, 0.0))
	_bend("Foot" + side, Vector3(angle, 0.0, 0.0))


## Upper arm and forearm as two sides of a triangle, with the elbow low and out to the side.
func _place_hand(side: String, weight: float) -> void:
	var arm: StringName = StringName("Arm" + side)
	var fore: StringName = StringName("Fore" + side)
	var target: Vector3 = _skeleton.global_transform.affine_inverse() * _hand_points[side]
	var shoulder: Vector3 = _origin(arm)
	var upper: float = shoulder.distance_to(_origin(fore))
	var lower: float = _origin(fore).distance_to(_palm(side))
	var reach: float = (upper + lower) * 0.99
	var short: float = shoulder.distance_to(target) - reach
	if short > 0.0:
		var chest: Basis = _skeleton.get_bone_global_pose(_skeleton.get_bone_parent(_bone(arm))).basis
		var give: Vector3 = shoulder.direction_to(target) * minf(short, SHOULDER_GIVE) * weight
		_skeleton.set_bone_pose_position(_bone(arm), _skeleton.get_bone_pose_position(_bone(arm)) + chest.inverse() * give)
		shoulder = _origin(arm)
	var ahead: Vector3 = shoulder.direction_to(target)
	var far: float = clampf(shoulder.distance_to(target), absf(upper - lower) + 0.01, reach)
	var along: float = (upper * upper - lower * lower + far * far) / (2.0 * far)
	var outwards: Vector3 = Vector3(0.45 if side == "R" else -0.45, -1.0, 0.25)
	var pole: Vector3 = (outwards - ahead * outwards.dot(ahead)).normalized()
	var elbow: Vector3 = shoulder + ahead * along + pole * sqrt(maxf(upper * upper - along * along, 0.0))
	_swing(arm, _origin(fore) - shoulder, elbow - shoulder, weight)
	_swing(fore, _palm(side) - _origin(fore), shoulder + ahead * far - _origin(fore), weight)


func _swing(bone: StringName, from: Vector3, to: Vector3, weight: float) -> void:
	_turn(bone, Quaternion.IDENTITY.slerp(Quaternion(from.normalized(), to.normalized()), weight))


func _origin(bone: StringName) -> Vector3:
	return _skeleton.get_bone_global_pose(_bone(bone)).origin


func _palm(side: String) -> Vector3:
	return palm_of(_skeleton, _bone("Fore" + side), 1.0 if side == "R" else -1.0)


## In the skeleton's space, whichever way the bones of that skeleton point.
static func palm_of(skeleton: Skeleton3D, forearm: int, side: float) -> Vector3:
	var upright: Basis = skeleton.get_bone_global_rest(forearm).basis.inverse()
	return skeleton.get_bone_global_pose(forearm) * (upright * Vector3(PALM.x * side, PALM.y, PALM.z))
