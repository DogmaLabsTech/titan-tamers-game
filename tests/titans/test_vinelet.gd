extends GameTest
## Vinelet against its card (assets/cards/vinelet.png): one S from head to tail, hair that arches clear of the skull, leaf hands
## closed like buds (its left one raised), eyes set into the head, and skin, leaf and wood that take the light each in their own
## way; moves that fill their time, a body that squashes and stretches, feet that step into a blow and stagger back from one, a walk
## that leans into it, no smile when it is hit. Also what the game reads of it by name: its bones and its moves with their lengths.
## In metres, +y up, +z its front, +x its own left; its shape is measured at rest.

const ID: String = "vinelet"
const BONES: Array[String] = ["root", "hips", "spine", "chest", "neck", "head", "eye.L", "eye.R", "laugh", "lock.1", "lock.2", "oh",
	"shut.L", "shut.R", "smile", "upperarm.L", "forearm.L", "hand.L", "fan.L.a", "fan.L.b", "upperarm.R", "forearm.R", "hand.R",
	"fan.R.a", "fan.R.b", "tail.1", "sprout", "tail.2", "tail.3", "tail.4", "tail.5", "thigh.L", "shin.L", "foot.L", "thigh.R",
	"shin.R", "foot.R"]
## Each move's length in frames (30 a second): the fight and the team page time theirs by them.
const MOVES: Dictionary[String, int] = {"idle": 96, "attack": 44, "hit": 27, "walk": 22}
const TALL: Vector2 = Vector2(0.78, 0.82)
## How far the middle of its trunk swings to its sides and from front to back, shares of its height (the card: 0.12 to the sides), and how
## far it leaves the straight line from its hips to its neck: a post that leans swings too, but does not bend.
const SWING: Vector2 = Vector2(0.08, 0.1)
const BEND: float = 0.04
## The heights between which its trunk is measured (shares of its height: over the legs, under the head), and in how many slices.
const TRUNK: Vector2 = Vector2(0.2, 0.58)
const SLICES: int = 8
## The daylight between its hair and its head, seen from the side (square metres: with 1.3 square cm the hair
## looks glued to its skull), and how fine it is looked for (m).
const DAYLIGHT: float = 0.0008
const CELL: float = 0.004
## How far an eye stands out of the skin under it at most (m): 20 to 22 mm looks like goggles, half of that sits in the face.
const EYE_OUT: float = 0.014
## A hand's half width as a share of its length: a bud is slim, an open flower (about 0.74) is not.
const BUD: float = 0.6
## Its left hand is this much higher than its right one (a share of its height; the card: 0.13).
const RAISED: float = 0.08

## What a stuff takes from the light, as look_titan.gdshaderinc reads the surface picture (0 to 1): next to nothing, and enough to see.
const NONE: float = 0.05
const SEEN: float = 0.2
## How far past its place a new face may come in the game (m): more and it hangs before the head. And how much of the way it has come at
## least three frames after the blow: it breaks through the skin at 0.8.
const PAST: float = 0.001
const THERE: float = 0.85
## In the last third of a move, but for its last three frames, the tip of its tail still travels this far (shares of its height): it does
## not stand still before the move is over.
const LATE: float = 0.08
## How far its body is squashed and drawn out at least in a strike and a knock (shares of its length).
const SQUASH: Vector2 = Vector2(0.9, 1.08)
## How far its head leans out ahead of its hips on the walk, on average, more than when it stands (a share of its height): it
## does not walk bolt upright.
const LEAN: float = 0.06
## A foot this little over the ground stands on it (m): the builder raises a sole that dips by 2 mm, more shows as standing in the air.
const STANDS: float = 0.003
## A foot that moves less than this in a frame is standing, not on its way (m).
const STILL: float = 0.0005
## A step: a foot comes at least this far off the ground and lands at least this far off its place (shares of its height):
## a foot lifted and set down in the same place is no step.
const STRIDE: Vector2 = Vector2(0.03, 0.03)

var _corners: Dictionary[String, PackedVector3Array] = {}
var _corner_bones: Dictionary[String, PackedStringArray] = {}
var _corner_uvs: Dictionary[String, PackedVector2Array] = {}


func run() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(titan.load_titan(ID) == OK, "vinelet loads (%s)" % titan.error_text)
	await process_frame
	var skeleton: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	_read(titan, skeleton)
	_check_names(titan.animation_player(), skeleton)
	var tall: float = _check_height()
	_check_swing(tall)
	_check_daylight(tall)
	_check_eyes()
	_check_mouths()
	_check_hands(skeleton, tall)
	_check_stuffs(titan)
	_check_moves(titan.animation_player(), skeleton, tall)
	_check_knocked_face(titan, skeleton)
	titan.free()


## Every triangle corner of the model by its material: where it is, the bone that moves it most and its place in the picture.
func _read(titan: Node, skeleton: Skeleton3D) -> void:
	for node: Node in titan.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for surface: int in mesh_node.mesh.get_surface_count():
			var arrays: Array = mesh_node.mesh.surface_get_arrays(surface)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = int(bones.size() / float(points.size()))
			var corners: PackedVector3Array = []
			var names: PackedStringArray = []
			var places: PackedVector2Array = []
			for v: int in (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array):
				var most: int = 0
				for w: int in per:
					if weights[v * per + w] > weights[v * per + most]:
						most = w
				var bind: int = bones[v * per + most]
				var bind_name: String = mesh_node.skin.get_bind_name(bind)
				corners.append(points[v])
				names.append(bind_name if not bind_name.is_empty() else skeleton.get_bone_name(mesh_node.skin.get_bind_bone(bind)))
				places.append(uvs[v])
			var material: String = mesh_node.mesh.surface_get_material(surface).resource_name
			_corners[material] = corners
			_corner_bones[material] = names
			_corner_uvs[material] = places


func _check_names(player: AnimationPlayer, skeleton: Skeleton3D) -> void:
	check(skeleton.get_bone_name(0) == "root", "root is the first bone (TitanLegs sinks it)")
	for bone: String in BONES:
		check(skeleton.find_bone(bone) >= 0, "it has the bone %s" % bone)
	for move: String in MOVES:
		check(player.has_animation(move), "it has the move %s" % move)
		if player.has_animation(move):
			var frames: float = player.get_animation(move).length * 30.0
			check(absf(frames - MOVES[move]) < 0.1, "%s lasts %d frames (%.1f)" % [move, MOVES[move], frames])


func _check_height() -> float:
	var low: float = INF
	var high: float = -INF
	for p: Vector3 in _corners["M_Body"]:
		low = minf(low, p.y)
		high = maxf(high, p.y)
	check(high >= TALL.x and high <= TALL.y and absf(low) < 0.005, "it stands on the ground, 0.80 m tall (%.3f to %.3f)" % [low, high])
	return high


## The middle of its trunk, slice by slice from the hips to the neck, runs in an S and not in a post, upright or leaning.
func _check_swing(tall: float) -> void:
	var middle: PackedVector3Array = []
	var weight: PackedFloat32Array = []
	middle.resize(SLICES)
	weight.resize(SLICES)
	var points: PackedVector3Array = _corners["M_Body"]
	var bones: PackedStringArray = _corner_bones["M_Body"]
	for t: int in range(0, points.size(), 3):
		var at: Vector3 = (points[t] + points[t + 1] + points[t + 2]) / 3.0
		var slice: int = floori((at.y / tall - TRUNK.x) / (TRUNK.y - TRUNK.x) * SLICES)
		if slice < 0 or slice >= SLICES or not bones[t] in ["hips", "spine", "chest", "neck"]:
			continue
		var area: float = (points[t + 1] - points[t]).cross(points[t + 2] - points[t]).length()
		middle[slice] += at * area
		weight[slice] += area
	var low := Vector3.INF
	var high := -Vector3.INF
	for slice: int in SLICES:
		check(weight[slice] > 0.0, "its trunk has skin in slice %d" % slice)
		middle[slice] /= weight[slice]
		low = low.min(middle[slice])
		high = high.max(middle[slice])
	var bend := Vector3.ZERO
	for at: Vector3 in middle:
		var straight: Vector3 = middle[0].lerp(middle[-1], inverse_lerp(middle[0].y, middle[-1].y, at.y))
		bend = bend.max((at - straight).abs() / tall)
	var swing: Vector3 = (high - low) / tall
	check(swing.x >= SWING.x, "its body swings to the sides (%.3f of its height)" % swing.x)
	check(bend.x >= BEND, "in an S, not leaning like a post (it leaves the straight line by %.3f)" % bend.x)
	check(swing.z >= SWING.y and bend.z >= BEND, "and from front to back (%.3f, %.3f off the straight line)" % [swing.z, bend.z])


## Seen from the side there is daylight between the hair's arch and the head: empty cells in the outline that no way leads out of.
func _check_daylight(tall: float) -> void:
	var from := Vector2(-0.34, tall * 0.5)
	var size := Vector2i(roundi(0.68 / CELL), roundi(tall * 0.56 / CELL))
	var filled: PackedByteArray = []
	filled.resize(size.x * size.y)
	var points: PackedVector3Array = _corners["M_Body"]
	var bones: PackedStringArray = _corner_bones["M_Body"]
	for t: int in range(0, points.size(), 3):
		if not (bones[t] in ["head", "neck"] or bones[t].begins_with("lock")):
			continue  # the raised hand would stand before it
		var a: Vector2 = (Vector2(points[t].z, points[t].y) - from) / CELL
		var b: Vector2 = (Vector2(points[t + 1].z, points[t + 1].y) - from) / CELL
		var c: Vector2 = (Vector2(points[t + 2].z, points[t + 2].y) - from) / CELL
		var least: Vector2 = a.min(b).min(c).floor().max(Vector2.ZERO)
		var most: Vector2 = a.max(b).max(c).ceil().min(Vector2(size))
		for y: int in range(int(least.y), int(most.y)):
			for x: int in range(int(least.x), int(most.x)):
				if filled[y * size.x + x] == 0 and Geometry2D.point_is_inside_triangle(Vector2(x + 0.5, y + 0.5), a, b, c):
					filled[y * size.x + x] = 1
	var open: Array[Vector2i] = [Vector2i.ZERO]
	filled[0] = 2
	while not open.is_empty():
		var at: Vector2i = open.pop_back()
		for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var to: Vector2i = at + step
			if to.x >= 0 and to.y >= 0 and to.x < size.x and to.y < size.y and filled[to.y * size.x + to.x] == 0:
				filled[to.y * size.x + to.x] = 2
				open.append(to)
	var area: float = filled.count(0) * CELL * CELL
	check(area >= DAYLIGHT, "from the side there is daylight between its hair and its head (%.1f of %.1f square cm)" % [area * 1e4, DAYLIGHT * 1e4])


## The middle of each eye stands only a little out of the skin under it.
func _check_eyes() -> void:
	var skin: PackedVector3Array = _corners["M_Body"]
	for side: int in [1, -1]:
		var middle := Vector3.ZERO
		var count: int = 0
		for p: Vector3 in _corners["M_EyePaint"]:
			if p.x * side > 0.0:
				middle += p
				count += 1
		middle /= count
		var out: Vector3 = (middle - Vector3(0.0, middle.y, 0.0)).normalized()
		var top: Vector3 = middle
		for p: Vector3 in _corners["M_EyePaint"]:
			if p.x * side > 0.0 and (p - middle).dot(out) > (top - middle).dot(out):
				top = p
		var far: float = INF
		for t: int in range(0, skin.size(), 3):
			var hit: Variant = Geometry3D.ray_intersects_triangle(top, -out, skin[t], skin[t + 1], skin[t + 2])
			if hit != null:
				far = minf(far, top.distance_to(hit))
		check(far <= EYE_OUT, "its %s eye sits in the face (stands %.1f mm out)" % ["left" if side > 0 else "right", far * 1000.0])


## Each of its mouths and its tongue is closed and faces outwards (the volume its triangles hold; the engine winds a front clockwise, so
## it comes out negative): a mouth that faces inwards is not drawn, and only the tongue shows.
func _check_mouths() -> void:
	for material: String in ["M_Mouth", "M_Tongue"]:
		var held: Dictionary[String, float] = {}
		var corners: PackedVector3Array = _corners[material]
		for i: int in range(0, corners.size(), 3):
			var bone: String = _corner_bones[material][i]
			held[bone] = held.get(bone, 0.0) - corners[i].dot(corners[i + 1].cross(corners[i + 2])) / 6.0
		check(held.has("laugh"), "%s: the laugh has it" % material)
		for bone: String in held:
			check(held[bone] > 0.0, "%s of '%s' faces outwards (it holds %.2f cubic cm)" % [material, bone, held[bone] * 1e6])


func _check_hands(skeleton: Skeleton3D, tall: float) -> void:
	var height: Dictionary[String, float] = {}
	for side: String in ["L", "R"]:
		var wrist: Vector3 = skeleton.get_bone_global_rest(skeleton.find_bone("hand." + side)).origin
		var leaves: PackedVector3Array = []
		var middle := Vector3.ZERO
		for i: int in _corners["M_Body"].size():
			if _corner_bones["M_Body"][i].begins_with("fan." + side):
				leaves.append(_corners["M_Body"][i])
				middle += _corners["M_Body"][i]
		middle /= leaves.size()
		height[side] = middle.y
		var axis: Vector3 = (middle - wrist).normalized()
		var long: float = 0.0
		var wide: float = 0.0
		for p: Vector3 in leaves:
			var along: float = (p - wrist).dot(axis)
			long = maxf(long, along)
			wide = maxf(wide, (p - wrist - axis * along).length())
		check(wide <= BUD * long, "the leaves of hand %s close like a bud (%.2f as wide as long)" % [side, wide / long])
	var over: float = (height["L"] - height["R"]) / tall
	check(over >= RAISED, "its left hand is raised over its right one (%.2f of its height)" % over)


## Its surface picture reaches the game, and what the shader makes of it tells its wood, its skin and its leaves apart.
func _check_stuffs(titan: Node) -> void:
	LookToon.apply(titan)
	var mesh := titan.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var drawn: ShaderMaterial = null
	for surface: int in mesh.mesh.get_surface_count():
		if mesh.mesh.surface_get_material(surface).resource_name == "M_Body":
			drawn = mesh.get_surface_override_material(surface) as ShaderMaterial
	var spots: bool = drawn != null and drawn.get_shader_parameter(&"use_surface") == true
	check(spots, "the game draws it spot by spot (a surface picture)")
	if not spots:
		return
	var surface_picture: Image = (drawn.get_shader_parameter(&"surface_texture") as Texture2D).get_image()
	var colour_picture: Image = (drawn.get_shader_parameter(&"albedo_texture") as Texture2D).get_image()
	surface_picture.decompress()
	colour_picture.decompress()
	var sums: Dictionary[String, Vector3] = {"wood": Vector3.ZERO, "skin": Vector3.ZERO, "leaf": Vector3.ZERO}  # shine, fuzz, how many
	for i: int in _corner_uvs["M_Body"].size():
		var uv: Vector2 = _corner_uvs["M_Body"][i]
		var bone: String = _corner_bones["M_Body"][i]
		var paint: Color = _pixel(colour_picture, uv)
		var stuff: String = ""
		if paint.r > paint.g * 1.15:  # only its wood is brown
			stuff = "wood"
		elif bone.begins_with("fan."):
			stuff = "leaf"
		elif bone.begins_with("thigh.") or bone.begins_with("foot."):
			stuff = "skin"
		if not stuff.is_empty():
			var seen: Color = _pixel(surface_picture, uv)
			sums[stuff] += Vector3(clampf((0.55 - seen.g) * 2.5, 0.0, 1.0), smoothstep(0.56, 1.0, seen.r), 1.0)
	for stuff: String in sums:
		check(sums[stuff].z > 1000.0, "there is %s on it (%d corners)" % [stuff, sums[stuff].z])
		sums[stuff] /= maxf(sums[stuff].z, 1.0)
	var said: String = "(shine %.2f, fuzz %.2f)"
	check(sums["wood"].x <= NONE and sums["wood"].y <= NONE, "its wood is dull and bare " + said % [sums["wood"].x, sums["wood"].y])
	check(sums["skin"].x <= NONE and sums["skin"].y >= SEEN, "its skin is soft and matte " + said % [sums["skin"].x, sums["skin"].y])
	check(sums["leaf"].x >= SEEN and sums["leaf"].y >= SEEN, "its leaves shine and let light through " + said % [sums["leaf"].x, sums["leaf"].y])


func _pixel(picture: Image, uv: Vector2) -> Color:
	var size: Vector2i = picture.get_size()
	return picture.get_pixelv((Vector2i(uv * Vector2(size))).clamp(Vector2i.ZERO, size - Vector2i.ONE))


func _check_moves(player: AnimationPlayer, skeleton: Skeleton3D, tall: float) -> void:
	var spine: int = skeleton.find_bone("spine")
	for move: String in ["attack", "hit"]:
		var frames: int = MOVES[move]
		var way: float = 0.0
		var before := Vector3.INF
		var drawn := Vector2(INF, -INF)
		for frame: int in frames + 1:
			_show(player, skeleton, move, frame)
			var long: float = skeleton.get_bone_pose_scale(spine).y
			drawn = Vector2(minf(drawn.x, long), maxf(drawn.y, long))
			if frame >= frames * 2 / 3.0 and frame <= frames - 3:
				var tip: Vector3 = skeleton.get_bone_global_pose(skeleton.find_bone("tail.5")).origin
				way += tip.distance_to(before) if before != Vector3.INF else 0.0
				before = tip
		check(way >= LATE * tall, "%s fills its time: the tail still moves at its end (%.3f of its height)" % [move, way / tall])
		check(drawn.x <= SQUASH.x and drawn.y >= SQUASH.y, "its body squashes and stretches in %s (%.2f to %.2f)" % [move, drawn.x, drawn.y])
	_check_step(player, skeleton, "attack", 1.0, tall)
	_check_step(player, skeleton, "hit", -1.0, tall)
	_check_standing(player, skeleton)
	for frame: int in range(2, 15):
		_show(player, skeleton, "hit", frame)
		check(_moved(skeleton, "smile") > 0.005, "no smile when it is hit (frame %d)" % frame)  # it stands 5 mm out: that far in, nothing of it shows
	var lean: float = 0.0
	for frame: int in MOVES["walk"]:
		_show(player, skeleton, "walk", frame)
		lean += _ahead(skeleton, false) / MOVES["walk"]
	lean = (lean - _ahead(skeleton, true)) / tall
	check(lean >= LEAN, "it leans into its walk (%.3f of its height)" % lean)


## In `move` one of its feet leaves the ground and after that comes down forwards (`way` 1) or back (-1) of where it stood.
func _check_step(player: AnimationPlayer, skeleton: Skeleton3D, move: String, way: float, tall: float) -> void:
	var best := Vector2.ZERO  # how high the foot that steps came, and how far off it landed
	for side: String in ["L", "R"]:
		var foot: int = skeleton.find_bone("foot." + side)
		var stood: Vector3 = skeleton.get_bone_global_rest(foot).origin
		var step := Vector2.ZERO
		for frame: int in MOVES[move] + 1:
			_show(player, skeleton, move, frame)
			var moved: Vector3 = (skeleton.get_bone_global_pose(foot).origin - stood) / tall
			step.x = maxf(step.x, moved.y)
			if step.x >= STRIDE.x and moved.y * tall < STANDS:
				step.y = maxf(step.y, moved.z * way)
		if step.y > best.y:
			best = step
	check(best.x >= STRIDE.x and best.y >= STRIDE.y, "it steps in %s (%.3f of its height up, %.3f along)" % [move, best.x, best.y])


## No foot stands in the air: one that keeps still is on the ground, and on every frame of the walk one of them is.
func _check_standing(player: AnimationPlayer, skeleton: Skeleton3D) -> void:
	for move: String in MOVES:
		var before: Dictionary[String, Vector3] = {}
		var hangs: String = ""
		for frame: int in MOVES[move] + 1:
			_show(player, skeleton, move, frame)
			var lowest: float = INF
			for side: String in ["L", "R"]:
				var foot: int = skeleton.find_bone("foot." + side)
				var at: Vector3 = skeleton.get_bone_global_pose(foot).origin
				var up: float = at.y - skeleton.get_bone_global_rest(foot).origin.y
				lowest = minf(lowest, up)
				if up > STANDS and before.has(side) and at.distance_to(before[side]) < STILL:
					hangs += " %s at frame %d (%.1f mm)" % [side, frame, up * 1000.0]
				before[side] = at
			if move == "walk" and lowest > STANDS:
				hangs += " both at frame %d (%.1f mm)" % [frame, lowest * 1000.0]
		check(hangs.is_empty(), "no foot stands in the air in %s:%s" % [move, hangs])


## Its first face keys of a knock lie past their place, for the game shows only a share of them while it blends the move in
## (build_vinelet.py: ahead()). As the game plays it, every eye and mouth is there after three frames, and none comes out further
## than its place.
func _check_knocked_face(titan: TitanModel, skeleton: Skeleton3D) -> void:
	var player: AnimationPlayer = titan.animation_player()
	var parts: Array[String] = ["shut.L", "shut.R", "oh"]
	var place: Dictionary[String, float] = {}
	_show(player, skeleton, "hit", 10)
	for part: String in parts:
		place[part] = _moved(skeleton, part)
		check(place[part] > 0.005, "%s is out when it is hit (%.1f mm)" % [part, place[part] * 1000.0])
	for rate: float in [30.0, 60.0]:
		player.play("idle", 0.0)
		player.advance(1.0 / rate)
		check(titan.play_once("hit"), "it can be hit")
		var most: float = -INF
		var late: String = ""
		for frame: int in int(rate * 0.3):
			player.advance(1.0 / rate)
			skeleton.force_update_all_bone_transforms()
			for part: String in parts:
				var out: float = _moved(skeleton, part)
				most = maxf(most, out - place[part])
				if (frame + 1) / rate >= 2.99 / 30.0 and out < THERE * place[part]:
					late += " %s %.2f" % [part, out / place[part]]
		check(most <= PAST, "its hurt face never hangs before its head (%.1f mm past its place at %d frames a second)" % [most * 1000.0, rate])
		check(late.is_empty(), "its hurt face is there three frames after the blow at %d frames a second:%s" % [rate, late])
		player.stop()


## How far a bone is from where it rests (m).
func _moved(skeleton: Skeleton3D, bone: String) -> float:
	var i: int = skeleton.find_bone(bone)
	return skeleton.get_bone_pose_position(i).distance_to(skeleton.get_bone_rest(i).origin)


func _show(player: AnimationPlayer, skeleton: Skeleton3D, move: String, frame: int) -> void:
	player.play(move, 0.0)
	player.seek(frame / 30.0, true)
	skeleton.force_update_all_bone_transforms()


## How far its head is ahead of its hips (m), standing at rest or as it is posed.
func _ahead(skeleton: Skeleton3D, rest: bool) -> float:
	var head: int = skeleton.find_bone("head")
	var hips: int = skeleton.find_bone("hips")
	if rest:
		return skeleton.get_bone_global_rest(head).origin.z - skeleton.get_bone_global_rest(hips).origin.z
	return skeleton.get_bone_global_pose(head).origin.z - skeleton.get_bone_global_pose(hips).origin.z
