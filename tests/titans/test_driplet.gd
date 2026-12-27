extends GameTest
## Driplet's own moves, as Godot plays them.
## Its water: what it throws flies all the way to the ground and only then goes. Looked at in the whole of attack and hit,
## alone and from three places in idle with the way back. When one of them cuts the other short, the water that is up then
## goes where it is (TitanModel.CUT) and is never pulled home through the air; what the second move throws lands again.
## Its face stays on its skin: in every move, and in blends from each move into each other one, started from four places in
## the first.
## The mesh is posed by hand here, as in test_titan_motion.gd: a headless Godot cannot pose a skinned mesh.

const ID: String = "driplet"
const CLIPS: Array[String] = ["idle", "walk", "attack", "hit"]
## The water is looked at this often (s): between the keys too.
const FINE: float = 1.0 / 120.0
const FRAME: float = 1.0 / 30.0

## Loose water that reaches less far than this from its middle (m) is too small to see.
const SPECK: float = 0.006
## Nearer than this to where it rests in idle, in or beside the splash (m), it has not left it.
const HOME: float = 0.12
## Water has landed when its lowest point is this near the ground (m).
const LANDED: float = 0.02
## Where one move cuts the other short (s into it): its water still at home, just thrown, at its top, half way down, landing or just landed.
const CUTS: Array[float] = [0.1, 0.2, 0.35, 0.5, 0.65]
## Those of them at which at least three drops are up in both moves.
const UP: Array[float] = [0.35, 0.5]
## Water that goes because its move is cut short stays within this of where it was (m) and takes so many looks (FINE) to go: no blinking out.
const STAYS: float = 0.02
const GOING: int = 3
## The fastest anything Driplet throws may go (m/s): faster is a jump from one place to another. And the slowest in the air.
const FASTEST: float = 7.0
const SLOWEST: float = 0.25
## When the game's strike lands (s, FightFx.DASH_TIME to FightFx.MOVE_TIME), and how far in front of its eyes its water is then (m).
const STRIKE: Array[float] = [0.28, 0.30]
const IN_FRONT: float = 0.12

## The parts of the face, by the start of their bones' names: its eyes (one kind shows) and its mouths (one shows).
const EYES: Array[String] = ["eye", "shut"]
const MOUTHS: Array[String] = ["smile", "shout", "ouch"]
const FACE: Array[String] = ["eye", "shut", "brow", "smile", "shout", "ouch"]
## Every one of them, and all its water, has a bone of its own: one that lost it would go unchecked.
const FACE_BONES: Array[String] = ["brow.L", "brow.R", "eye.L", "eye.R", "ouch", "shout", "shut.L", "shut.R", "smile"]
const DROPS: Array[String] = ["drop.0", "drop.1", "drop.2", "drop.3", "drop.4", "drop.5"]
## How much farther off the skin than where it lies when the move has settled a part of the face may come (m). The worst of
## a good model is 3.8 mm (the mouth in a hit, as the drop squashes); an edge tipped up by 5 mm fails.
## The little room only keeps it from flaking: do not raise it to get a green test, seat the part deeper.
const FLOAT: float = 0.004
## A part stands on the skin, to be seen, when its highest point is this far over it (m).
const SHOWS: float = 0.001
## Settled, a part's lowest point is no farther over the skin than this (m): it touches it, and does not stand off all the time.
const GAP: float = 0.001
## So are its edges all round: in each of so many directions from its middle, for parts as far out as this share of its reach.
const EDGES: int = 8
const EDGE_OUT: float = 0.15
## And it goes into the skin within this share of its reach from there.
const SEAT: float = 0.4
## So many points of a part are looked at, from its lowest to its highest.
const PROBES: int = 24
## A part put away is smaller than this, a share of its size.
const AWAY: float = 0.3
## An eye put away lies this deep (m): the shader's blink still stretches it to a line as tall as the eye.
const EYE_DEEP: float = 0.012
## A point farther than this from every point of the skin round its part (m) has left that skin.
const ASIDE: float = 0.04

var _titan: TitanModel
var _player: AnimationPlayer
var _skeleton: Skeleton3D
## Bone name to the points (Vector3, in the bone's own space) of what rides on it alone.
var _on_bone: Dictionary[String, PackedVector3Array] = {}
## Where each piece of loose water rests as idle starts, in the head's own space.
var _home: Dictionary[String, Vector3] = {}
## The skin of the face, as [point, normal, influences] rows; where each row is now and which way it faces (_pose_skin).
var _skin: Array = []
var _skin_at: PackedVector3Array = []
var _skin_way: PackedVector3Array = []
## The skin's triangles: corners as numbers in what _read_mesh returns; and for each row of _skin the ones round it, by row.
var _body_tris: PackedInt32Array = []
var _round: Array[PackedInt32Array] = []
## Which rows lie round each part of the face, by its bone's name; and how high the part stands on them when settled (m).
var _skin_by: Dictionary[String, PackedInt32Array] = {}
var _settled: Dictionary[String, float] = {}
## The points of each part that _reach_of looks at, in its bone's own space.
var _probes: Dictionary[String, PackedVector3Array] = {}
## How far over the skin each stretch of its edge lies when settled (m), the lowest.
var _settled_edge: Dictionary[String, PackedFloat32Array] = {}
## The farthest point of a part in each direction, and how high each lies when settled (m), the lowest: an end that tips up rises most there.
var _rims: Dictionary[String, PackedVector3Array] = {}
var _settled_rim: Dictionary[String, PackedFloat32Array] = {}
## The points at each stretch of its edge, in its bone's own space (Array of PackedVector3Array).
var _edges: Dictionary[String, Array] = {}


func run() -> void:
	_titan = TitanModel.new()
	root.add_child(_titan)
	check(_titan.load_titan(ID) == OK, "driplet loads")
	await process_frame
	_player = _titan.animation_player()
	_skeleton = _titan.find_children("*", "Skeleton3D", true, false)[0]
	var skin: Array = _read_mesh()
	_check_water()
	_check_strike()
	_seat_the_face(skin)
	_check_face()
	_titan.free()


# --- its water ----------------------------------------------------------------------------------

func _loose() -> Array[String]:
	var out: Array[String] = []
	for bone: String in _on_bone:
		if bone.begins_with(TitanModel.LOOSE):
			out.append(bone)
	return out


func _check_water() -> void:
	var loose: Array[String] = _loose()
	loose.sort()
	check(loose == DROPS, "driplet has its six drops, each on a bone of its own (%s)" % [loose])
	_show("idle", 0.0)
	var head: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone("head"))
	for bone: String in loose:
		_home[bone] = head.affine_inverse() * _skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).origin
	for clip: String in ["attack", "hit"]:
		var length: float = _player.get_animation(clip).length
		var alone := func(t: float) -> void: _show(clip, t)
		check(_follow_water(clip, alone, length, loose) == loose.size(), "driplet %s: every drop leaves its splash" % clip)
		for from: float in [0.4, 1.9, 3.5]:
			_show("idle", from)
			check(_titan.play_once(clip), "driplet %s: plays from idle" % clip)
			var in_game := func(t: float) -> void:
				if t > 0.0:
					_player.advance(FINE)
			check(_follow_water("idle (%.1f s) into %s and back" % [from, clip], in_game, length + TitanModel.BLEND + 0.1, loose) >= 3,
				"driplet idle (%.1f s) into %s: at least three drops leave its splash" % [from, clip])
	for pair: Array in [["attack", "hit"], ["hit", "attack"]]:
		for cut: float in CUTS:
			var up: Array[int] = [0]
			_show("idle", 0.4)
			check(_titan.play_once(pair[0]), "driplet %s: plays from idle" % pair[0])
			var done: Array[bool] = [false]
			var both := func(t: float) -> void:
				if t >= cut and not done[0]:
					done[0] = true
					up[0] = _in_the_air(loose)
					check(_titan.play_once(pair[1]) and _player.current_animation == pair[1], "driplet %s: cut short by %s" % pair)
				if t > 0.0:
					_player.advance(FINE)
			check(_follow_water("%s cut short at %.2f s by %s" % [pair[0], cut, pair[1]], both,
				cut + _player.get_animation(pair[1]).length + TitanModel.BLEND + 0.1, loose, cut) >= 3,
				"driplet %s cut short at %.2f s by %s: the second move throws at least three drops" % [pair[0], cut, pair[1]])
			check(done[0] and (cut not in UP or up[0] >= 3), "driplet %s: at %.2f s at least three drops are in the air (%d)" % [pair[0], cut, up[0]])


## How many pieces of loose water can be seen away from the splash now.
func _in_the_air(loose: Array[String]) -> int:
	var out: int = 0
	var head: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone("head"))
	for bone: String in loose:
		var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
		var low := INF
		for p: Vector3 in _on_bone[bone]:
			low = minf(low, (_skeleton.global_transform * pose * p).y)
		out += int(pose.basis.get_scale().length() > 0.5 and low > LANDED and pose.origin.distance_to(head * _home[bone]) > HOME)
	return out


## Follows every piece of loose water while `step` (given the time) plays something. Returns how many left the splash.
## `cut`: when a move cuts another short in it (s); for the first half of TitanModel.CUT after that, water may go in the air.
func _follow_water(what: String, step: Callable, length: float, loose: Array[String], cut: float = INF) -> int:
	var was: Dictionary[String, Vector3] = {}
	var flying: Dictionary[String, float] = {}  # its lowest point, when last seen away from the splash and not landed yet
	var left: Dictionary[String, bool] = {}
	var gone_high: Dictionary[String, float] = {}
	var jumped: Dictionary[String, float] = {}
	var stood: Dictionary[String, float] = {}
	var at_cut: Dictionary[String, Vector3] = {}  # where each drop in the air was when the move was cut short, and how often it was seen since
	var seen_since: Dictionary[String, int] = {}
	var pulled: Dictionary[String, float] = {}
	var blinked: Array[String] = []
	var was_cut := false
	var fresh := false
	var head: int = _skeleton.find_bone("head")
	var t := 0.0
	while t <= length + 0.0001:
		if t >= cut and not was_cut:
			was_cut = true
			for bone: String in flying:
				at_cut[bone] = was[bone]
				seen_since[bone] = 0
		step.call(t)
		var going: bool = t >= cut and t <= cut + TitanModel.CUT * 0.5 + 2.0 * FINE
		if was_cut and not going and not fresh:  # from here on only what the second move throws counts
			fresh = true
			at_cut.clear()
			left.clear()
		_skeleton.force_update_all_bone_transforms()
		for bone: String in loose:
			var i: int = _skeleton.find_bone(bone)
			var pose: Transform3D = _skeleton.global_transform * _skeleton.get_bone_global_pose(i)
			var middle := Vector3.ZERO
			var low := INF
			var points: PackedVector3Array = _on_bone[bone]
			for p: Vector3 in points:
				var at: Vector3 = pose * p
				middle += at / points.size()
				low = minf(low, at.y)
			var reach := 0.0
			for p: Vector3 in points:
				reach = maxf(reach, (pose * p).distance_to(middle))
			var shows: bool = reach > SPECK
			var home: Vector3 = _skeleton.global_transform * _skeleton.get_bone_global_pose(head) * _home[bone]
			var away: bool = middle.distance_to(home) > HOME
			if at_cut.has(bone) and was.has(bone):  # until it is gone
				if shows:
					seen_since[bone] += 1
					if middle.distance_to(at_cut[bone]) > STAYS:
						pulled[bone] = maxf(pulled.get(bone, 0.0), middle.distance_to(at_cut[bone]))
				else:
					at_cut.erase(bone)
					if seen_since[bone] < GOING:
						blinked.append(bone)
			if shows and was.has(bone):
				var speed: float = middle.distance_to(was[bone]) / FINE
				if speed > FASTEST:
					jumped[bone] = maxf(jumped.get(bone, 0.0), speed)
				if away and low > LANDED and speed < SLOWEST and not going:
					stood[bone] = low
			if shows and away:
				left[bone] = true
				if low <= LANDED:
					flying.erase(bone)
				elif flying.has(bone) or not was.has(bone) or low > 0.1:
					flying[bone] = low
			elif flying.has(bone) and not shows:  # too small to see, without having landed (one its leaping head only catches up with flies on)
				if not going:
					gone_high[bone] = flying[bone]
				flying.erase(bone)
			if shows:
				was[bone] = middle
			else:
				was.erase(bone)
		t += FINE
	for bone: String in flying:  # still up, or pulled back to where it came from
		gone_high[bone] = flying[bone]
	check(gone_high.is_empty(), "driplet %s: its water falls to the ground before it goes (gone in the air, lowest point in m: %s)" % [what, gone_high])
	check(stood.is_empty(), "driplet %s: its water never stands still in the air (m up: %s)" % [what, stood])
	check(jumped.is_empty(), "driplet %s: its water never jumps from place to place (m/s: %s)" % [what, jumped])
	check(pulled.is_empty(), "driplet %s: the water in the air goes where it is (m from there: %s)" % [what, pulled])
	check(blinked.is_empty(), "driplet %s: the water in the air shrinks away, it does not blink out (%s)" % [what, blinked])
	return left.size()


## The game's strike lands 0.28 to 0.30 s into the move: two of its drops are out in front of the face by then
## (the others, thrown later or slower, are still beside and behind it).
func _check_strike() -> void:
	for t: float in STRIKE:
		_show("attack", t)
		var eyes: float = (_skeleton.get_bone_global_pose(_skeleton.find_bone("eye.L")).origin).z
		var out: Array[float] = []
		for bone: String in _loose():
			var front := -INF
			var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
			if pose.basis.get_scale().length() < 0.2:
				continue
			for p: Vector3 in _on_bone[bone]:
				front = maxf(front, (pose * p).z)
			out.append(front - eyes)
		check(out.filter(func(far: float) -> bool: return far >= IN_FRONT).size() >= 2,
			"driplet attack: its water is out in front of its eyes when the strike lands (%.2f s: %s m)" % [t, out])


# --- its face -----------------------------------------------------------------------------------

func _face_bones() -> Array[String]:
	var out: Array[String] = []
	for bone: String in _on_bone:
		if bone.get_slice(".", 0) in FACE:
			out.append(bone)
	return out


## Finds, for each part of the face, the skin round it and how high it stands on it when it has settled: the lowest its
## highest point lies while it shows at its full size.
func _seat_the_face(skin: Array) -> void:
	var bones: Array[String] = _face_bones()
	bones.sort()
	check(bones == FACE_BONES, "driplet has every part of its face, each on a bone of its own (%s)" % [bones])
	var most: Dictionary[String, float] = {}
	var best: Dictionary[String, Array] = {}
	for clip: String in CLIPS:
		for f: int in _frames(clip) + 1:
			_show(clip, f * FRAME)
			for bone: String in bones:
				var size: float = _size(bone)
				if size > most.get(bone, 0.0) + 0.001:
					most[bone] = size
					best[bone] = [clip, f * FRAME]
	var taken: Dictionary[int, int] = {}  # a skin point's number to its place in _skin: parts share them
	for bone: String in bones:
		_show(best[bone][0], best[bone][1])
		var at: Vector3 = _middle(bone)
		var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
		var reach := 0.0
		for p: Vector3 in _on_bone[bone]:
			reach = maxf(reach, (pose * p).distance_to(at))
		var near: PackedInt32Array = []
		for i: int in skin.size():
			if (_posed(skin[i])[0] as Vector3).distance_to(at) < reach + 0.02:
				if not taken.has(i):
					taken[i] = _skin.size()
					_skin.append(skin[i])
				near.append(taken[i])
		_skin_by[bone] = near
		check(near.size() > 10, "driplet %s: the skin round it was found (%d points)" % [bone, near.size()])
	_lay_triangles(skin, taken)
	for bone: String in bones:
		_show(best[bone][0], best[bone][1])
		_probes[bone] = _probes_of(bone)
		_edges[bone] = _edges_of(bone)
		check(_edges[bone].size() >= 4, "driplet %s: its edges were found (%d)" % [bone, _edges[bone].size()])
	var gap: Dictionary[String, float] = {}
	var edge: Dictionary[String, float] = {}
	for clip: String in CLIPS:
		for f: int in range(0, _frames(clip) + 1, 1 if clip in ["attack", "hit"] else 10):
			_show(clip, f * FRAME)
			_pose_skin()
			for bone: String in bones:
				if _size(bone) > most[bone] * 0.7:
					var reach: Vector2 = _reach_of(bone)
					if reach.y > SHOWS:
						_settled[bone] = minf(_settled.get(bone, INF), reach.y)
						gap[bone] = maxf(gap.get(bone, -INF), reach.x)
						var each: PackedFloat32Array = _edge_heights(bone)
						for h: float in each:
							edge[bone] = maxf(edge.get(bone, -INF), h)
						if _size(bone) > most[bone] * 0.95:
							for i: int in each.size() if _settled_edge.has(bone) else 0:
								each[i] = minf(each[i], _settled_edge[bone][i])
							_settled_edge[bone] = each
							var rim: PackedFloat32Array = _heights(bone, _rims[bone])
							for i: int in rim.size() if _settled_rim.has(bone) else 0:
								rim[i] = minf(rim[i], _settled_rim[bone][i])
							_settled_rim[bone] = rim
	for bone: String in bones:
		check(_settled.has(bone), "driplet %s: shows in some move" % bone)
		check(_settled_edge.has(bone) and _settled_rim.has(bone), "driplet %s: was looked at in full size, for the check that it does not tip up" % bone)
		check(gap.get(bone, 0.0) <= GAP, "driplet %s: it touches the skin when it has settled (%.1f mm between)" % [bone, gap.get(bone, 0.0) * 1000.0])
		check(edge.get(bone, INF) <= GAP, "driplet %s: its edges touch the skin all round when it has settled (%.1f mm between)" % [bone, edge.get(bone, INF) * 1000.0])


func _check_face() -> void:
	var bones: Array[String] = _face_bones()
	var worst: Dictionary[String, Array] = {}
	_each_pose(func(when: String, whole: bool) -> void: _look_at_face(bones, when, whole, worst))
	for bone: String in bones:
		var most: Array = worst.get(bone, [INF, "never seen", INF, "never seen", INF, "never seen"])
		print("driplet %s: settled %.1f mm over the skin, the most over that %.1f mm (%s); between its edge and the skin %.1f mm (%s); its edge risen %.1f mm (%s)" % [
			bone, _settled.get(bone, 0.0) * 1000.0, most[0] * 1000.0, most[1], most[2] * 1000.0, most[3], most[4] * 1000.0, most[5]])
		check(most[0] <= FLOAT, "driplet %s stays on the skin: %.1f mm farther off it than where it settles (%s)" % [bone, most[0] * 1000.0, most[1]])
		check(most[2] <= FLOAT, "driplet %s stays on the skin all round: %.1f mm between its edge and the skin (%s)" % [bone, most[2] * 1000.0, most[3]])
		check(most[4] <= FLOAT, "driplet %s does not tip up: its edge %.1f mm higher than settled (%s)" % [bone, most[4] * 1000.0, most[5]])


## Every pose the face is looked at in: each frame of each move, the blends and the moves cut short; `look` gets its name and whether it is a move's own frame.
func _each_pose(look: Callable) -> void:
	for clip: String in CLIPS:
		for f: int in _frames(clip) + 1:
			_show(clip, f * FRAME)
			look.call("%s frame %d" % [clip, f], true)
	for from: String in CLIPS:
		for to: String in CLIPS:
			if from == to:
				continue
			for share: float in [0.1, 0.35, 0.7, 0.85]:
				_show(from, _player.get_animation(from).length * share)
				check(_titan.play_once(to), "driplet %s: plays" % to)
				for i: int in 20:
					_player.advance(FRAME * 0.5)
					look.call("%s (%.2f) into %s, %.3f s" % [from, share, to, (i + 1) * FRAME * 0.5], false)
	for pair: Array in [["attack", "hit"], ["hit", "attack"]]:  # a move cut short, as in a fight
		for cut: float in CUTS:
			_show("idle", 0.4)
			_titan.play_once(pair[0])
			_player.advance(cut)
			_titan.play_once(pair[1])
			for i: int in ceili((TitanModel.CUT + 0.1) / FRAME * 2.0):
				_player.advance(FRAME * 0.5)
				look.call("%s cut short at %.2f s by %s, %.3f s" % [pair[0], cut, pair[1], (i + 1) * FRAME * 0.5], false)


## `whole`: on a move's own frame, where one kind of eyes and one mouth show; in a blend one may be going while the other comes.
func _look_at_face(bones: Array[String], when: String, whole: bool, worst: Dictionary[String, Array]) -> void:
	var seen: Dictionary[String, bool] = {}
	_skeleton.force_update_all_bone_transforms()
	_pose_skin()
	for bone: String in bones:
		var h: float = _reach_of(bone).y
		if h > SHOWS:
			if _skeleton.get_bone_pose_scale(_skeleton.find_bone(bone)).y >= AWAY:  # a dot is no mouth
				seen[bone] = true
			var lift: Vector3 = _lift(bone, h)
			if not worst.has(bone):
				worst[bone] = [-INF, when, -INF, when, -INF, when]
			for i: int in 3:
				if lift[i] > worst[bone][2 * i]:
					worst[bone][2 * i] = lift[i]
					worst[bone][2 * i + 1] = when
		if whole and _skeleton.get_bone_pose_scale(_skeleton.find_bone(bone)).y < AWAY:
			check(h < 0.0, "driplet %s, %s: put away, it lies under the skin (%.1f mm)" % [bone, when, h * 1000.0])
			if bone.begins_with("eye"):
				check(h < -EYE_DEEP, "driplet %s, %s: put away, it lies deep enough for a blink (%.1f mm)" % [bone, when, h * 1000.0])
	for side: String in ["L", "R"]:
		var eyes: int = 0
		for kind: String in EYES:
			eyes += int(seen.has("%s.%s" % [kind, side]))
		check(eyes == 1 if whole else eyes >= 1, "driplet %s: one eye shows on side %s (%d)" % [when, side, eyes])
	var mouths: int = 0
	for kind: String in MOUTHS:
		mouths += int(seen.has(kind))
	check(mouths == 1 if whole else mouths >= 1, "driplet %s: one mouth shows (%d)" % [when, mouths])


func _pose_skin() -> void:
	_skin_at.resize(_skin.size())
	_skin_way.resize(_skin.size())
	for i: int in _skin.size():
		var spot: Array = _posed(_skin[i])
		_skin_at[i] = spot[0]
		_skin_way[i] = spot[1]


## How far the part's lowest (x) and highest (y) point stand over the skin (m), as _pose_skin last posed it; less than
## nothing: under it.
func _reach_of(bone: String) -> Vector2:
	var out := Vector2(INF, -INF)
	for h: float in _heights(bone, _probes[bone]):
		out = Vector2(minf(out.x, h), maxf(out.y, h))
	return out


## How far each of these points of the part stands over the skin (m).
func _heights(bone: String, points: PackedVector3Array) -> PackedFloat32Array:
	var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
	var out: PackedFloat32Array = []
	var size: Vector3 = pose.basis.get_scale()
	if maxf(size.x, maxf(size.y, size.z)) < 0.05:  # put away, a speck: its points lie within 3 mm, its first and last say all
		out.resize(points.size())
		out.fill(_over_skin(pose * points[0], _skin_by[bone]))
		out[-1] = _over_skin(pose * points[-1], _skin_by[bone])
		return out
	for p: Vector3 in points:
		out.append(_over_skin(pose * p, _skin_by[bone]))
	return out


## How far each stretch of the part's edge is from the skin (m): its lowest point there.
func _edge_heights(bone: String) -> PackedFloat32Array:
	var out: PackedFloat32Array = []
	for stretch: PackedVector3Array in _edges[bone]:
		var least := INF
		for h: float in _heights(bone, stretch):
			least = minf(least, h)
		out.append(least)
	return out


## How far the part is off its place (m): x its highest point over where that settles; y the widest gap between its edge and the skin; z the
## most a stretch of its edge has risen (an eye's edge reaches down into the skin: tipped up, it shows no gap at first).
func _lift(bone: String, highest: float) -> Vector3:
	var out := Vector3(highest - _settled.get(bone, 0.0), -INF, -INF)
	var each: PackedFloat32Array = _edge_heights(bone)
	for i: int in each.size():
		out.y = maxf(out.y, each[i])
		if _settled_edge.has(bone):
			out.z = maxf(out.z, each[i] - _seat(bone, _settled_edge[bone][i]))
	if _settled_rim.has(bone):
		var rim: PackedFloat32Array = _heights(bone, _rims[bone])
		for i: int in rim.size():
			out.z = maxf(out.z, rim[i] - _seat(bone, _settled_rim[bone][i]))
	return out


## How high a point of the part that settles at this height lies when the part's own bone holds it smaller: it then reaches in less.
func _seat(bone: String, settled: float) -> float:
	return settled * minf(_skeleton.get_bone_pose_scale(_skeleton.find_bone(bone)).y, 1.0) if settled < 0.0 else settled


## The part's edge as the model is posed now: in each direction, the three points nearest its farthest one that lie under the skin. (Its
## outline itself hangs over the skin, as the side of any round thing does: that is no gap.)
func _edges_of(bone: String) -> Array:
	var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
	var middle: Vector3 = _middle(bone)
	var up := Vector3.ZERO
	for i: int in _skin_by[bone]:
		up += _skin_way[i] / (0.0001 + middle.distance_squared_to(_skin_at[i]))
	up = up.normalized()
	var side: Vector3 = up.cross(Vector3.UP).normalized()
	var over: Vector3 = side.cross(up)
	var reach := 0.0
	var far: Array = []  # each direction's farthest point: [how far, where]
	far.resize(EDGES)
	far.fill([0.0, Vector3.ZERO, Vector3.ZERO])
	for p: Vector3 in _on_bone[bone]:
		var at: Vector3 = pose * p
		var flat := Vector2((at - middle).dot(side), (at - middle).dot(over))
		var way: int = posmod(roundi(flat.angle() / TAU * EDGES), EDGES)
		reach = maxf(reach, flat.length())
		if flat.length() > far[way][0]:
			far[way] = [flat.length(), at, p]
	var out: Array = []
	_rims[bone] = PackedVector3Array()
	for spot: Array in far:
		if spot[0] < EDGE_OUT * reach:
			continue
		_rims[bone].append(spot[2])
		var seen: Dictionary[Vector3, bool] = {}
		var rows: Array = []
		for p: Vector3 in _on_bone[bone]:
			if not seen.has(p) and _over_skin(pose * p, _skin_by[bone]) < -GAP:
				seen[p] = true
				rows.append([(pose * p).distance_to(spot[1]), p])
		rows.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
		if rows.is_empty() or rows[0][0] > SEAT * reach:
			check(false, "driplet %s: goes into the skin near each edge (not within %.0f mm of one)" % [bone, SEAT * reach * 1000.0])
			continue
		var stretch: PackedVector3Array = []
		for row: Array in rows.slice(0, 3):
			stretch.append(row[1])
		out.append(stretch)
	return out


## Finds the triangles round each row of _skin: those at its place, and those that touch one of them.
func _lay_triangles(skin: Array, taken: Dictionary[int, int]) -> void:
	var places: Dictionary[Vector3, int] = {}  # points of one place are several rows where the picture has a seam
	var place_of: PackedInt32Array = []
	place_of.resize(_skin.size())
	for i: int in taken:
		var at: Vector3 = (skin[i][0] as Vector3).snappedf(0.00001)
		if not places.has(at):
			places[at] = places.size()
		place_of[taken[i]] = places[at]
	var tris: Array[PackedInt32Array] = []
	var here: Array[PackedInt32Array] = []
	here.resize(places.size())
	for t: int in range(0, _body_tris.size(), 3):
		var corners: PackedInt32Array = []
		for c: int in 3:
			if taken.has(_body_tris[t + c]):
				corners.append(taken[_body_tris[t + c]])
		if corners.size() == 3:
			for c: int in corners:
				here[place_of[c]].append(tris.size())
			tris.append(corners)
	_round.resize(_skin.size())
	for row: int in _skin.size():
		var seen: Dictionary[int, bool] = {}
		for t: int in here[place_of[row]]:
			for c: int in tris[t]:
				for next: int in here[place_of[c]]:
					seen[next] = true
		for t: int in seen:
			_round[row].append_array(tris[t])


## How far a point stands over the skin (m), less than nothing under it: its distance to the nearest spot on the skin's own
## triangles. (The nearest point's plane is not enough: a part's edge between two points would read up to 4 mm wrong.)
func _over_skin(q: Vector3, near: PackedInt32Array) -> float:
	var least := INF
	var at: int = 0
	for i: int in near:
		var d: float = q.distance_squared_to(_skin_at[i])
		if d < least:
			least = d
			at = i
	var tris: PackedInt32Array = _round[at]
	var best := INF
	var out := INF
	for t: int in range(0, tris.size(), 3):
		var a: Vector3 = _skin_at[tris[t]]
		var b: Vector3 = _skin_at[tris[t + 1]]
		var c: Vector3 = _skin_at[tris[t + 2]]
		var up: Vector3 = (c - a).cross(b - a).normalized()
		if up == Vector3.ZERO:  # a triangle without area says nothing
			continue
		if up.dot(_skin_way[tris[t]]) < 0.0:
			up = -up
		var h: float = (q - a).dot(up)
		if absf(h) >= best:
			continue
		var foot: Vector3 = q - up * h
		var turn: float = (b - a).cross(foot - a).dot(up)
		var inside: bool = turn * (c - b).cross(foot - b).dot(up) >= 0.0 and turn * (a - c).cross(foot - c).dot(up) >= 0.0
		var d: float = absf(h)
		if not inside:
			d = minf(q.distance_to(Geometry3D.get_closest_point_to_segment(q, a, b)), q.distance_to(Geometry3D.get_closest_point_to_segment(q, b, c)))
			d = minf(d, q.distance_to(Geometry3D.get_closest_point_to_segment(q, c, a)))
		if d < best:
			best = d
			out = d if h >= 0.0 else -d
	return maxf(out, sqrt(least)) if least > ASIDE * ASIDE else out  # beside the skin that was looked at: off it


## The points of a part to look at, as the model is posed now: all of them in order of their height over the skin, thinned
## out evenly, with the lowest and the highest.
func _probes_of(bone: String) -> PackedVector3Array:
	_pose_skin()
	var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
	var seen: Dictionary[Vector3, bool] = {}
	var rows: Array = []
	for p: Vector3 in _on_bone[bone]:
		if not seen.has(p):
			seen[p] = true
			rows.append([_over_skin(pose * p, _skin_by[bone]), p])
	rows.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out: PackedVector3Array = []
	var count: int = mini(PROBES, rows.size())
	for i: int in count:
		out.append(rows[roundi(float(i) * (rows.size() - 1) / maxi(count - 1, 1))][1])
	return out


func _middle(bone: String) -> Vector3:
	var pose: Transform3D = _skeleton.get_bone_global_pose(_skeleton.find_bone(bone))
	var sum := Vector3.ZERO
	for p: Vector3 in _on_bone[bone]:
		sum += pose * p
	return sum / _on_bone[bone].size()


func _size(bone: String) -> float:
	return _skeleton.get_bone_global_pose(_skeleton.find_bone(bone)).basis.get_scale().y


# --- the model, posed by hand -------------------------------------------------------------------

func _frames(clip: String) -> int:
	return roundi(_player.get_animation(clip).length / FRAME)


## Shows a move at a time, on its own (no blend).
func _show(clip: String, t: float) -> void:
	_player.stop()
	_player.play(clip, 0.0)
	_player.seek(minf(t, _player.get_animation(clip).length), true)
	_skeleton.force_update_all_bone_transforms()


## A skin row as it is now: [where it is, which way it faces].
func _posed(row: Array) -> Array:
	var at := Vector3.ZERO
	var way := Vector3.ZERO
	for influence: Array in row[2]:
		var moved: Transform3D = _skeleton.get_bone_global_pose(influence[0]) * (influence[1] as Transform3D)
		at += influence[2] * (moved * (row[0] as Vector3))
		way += influence[2] * (moved.basis.inverse().transposed() * (row[1] as Vector3))
	return [at, way.normalized()]


## Sorts the mesh: what rides one loose or face bone goes to _on_bone; the body's own skin is returned as
## [point, normal, [[bone, bind pose, weight], ...]] rows.
func _read_mesh() -> Array:
	var skin_rows: Array = []
	var shared: Dictionary[String, bool] = {}
	for node: Node in _titan.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		var skin: Skin = mesh_instance.skin
		if skin == null or mesh_instance.mesh == null:
			continue
		for surface: int in mesh_instance.mesh.get_surface_count():
			var arrays: Array = mesh_instance.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / maxi(verts.size(), 1)
			var first: int = skin_rows.size()
			var is_body: bool = mesh_instance.mesh.surface_get_material(surface).resource_name == "M_Body"
			if is_body:
				for v: int in arrays[Mesh.ARRAY_INDEX] as PackedInt32Array:
					_body_tris.append(first + v)
			for v: int in verts.size():
				var influences: Array = []
				for w: int in per:
					if weights[v * per + w] > 0.0:
						var bind: int = bones[v * per + w]
						var bone: int = skin.get_bind_bone(bind)
						influences.append([bone if bone >= 0 else _skeleton.find_bone(skin.get_bind_name(bind)), skin.get_bind_pose(bind), weights[v * per + w]])
				if is_body:
					skin_rows.append([verts[v], normals[v], influences])
				else:
					for influence: Array in influences:
						var rider: String = _skeleton.get_bone_name(influence[0])
						if not rider.begins_with(TitanModel.LOOSE) and rider.get_slice(".", 0) not in FACE:
							continue
						if influences.size() > 1:
							shared[rider] = true
							continue
						if not _on_bone.has(rider):
							_on_bone[rider] = PackedVector3Array()
						_on_bone[rider].append((influence[1] as Transform3D) * verts[v])
	check(shared.is_empty(), "driplet: every point of its face and its drops rides one bone (not so: %s)" % [shared.keys()])
	return skin_rows
