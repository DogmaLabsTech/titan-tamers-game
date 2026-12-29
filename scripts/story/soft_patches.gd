class_name SoftPatches
extends MultiMeshInstance3D
## The soft dark patch on the ground under everything that moves in Story Mode, so nothing seems to float: the tamer
## (on foot, on the bike and carried by the wind), the people, the staff in the rooms, Hearthfield's animals,
## the crystals that are pushed. It is the wild titans' own patch (look_contact.gdshader, TitanFigure.stand_on_ground),
## all of them in one MultiMesh: one draw call, however many there are.
## What stands still for good needs none: its shade is baked into its paint (docs/art-style.md).
##
## Something new that moves gets one in one of two ways:
## - a node of its own: SoftPatches.put_under(node, size), once; the patch goes where the node goes, on the ground at the
##   node's own height, and goes with it when it is hidden or freed;
## - many in one MultiMesh, or something that leaves the ground: add the node that moves them to ROWS and give it
##   lay_patches(on: SoftPatches), which calls on.lay() for each of them, each frame.
## tests/story/test_soft_patches.gd looks for things that move without one.
##
## The patch leans with the ground, shrinks and fades as a body leaves it (gone GONE m up), and is fainter where the
## sun's (or the moon's) own shadow already darkens the ground, so the two never add up to a black hole.
## GroundMarks adds it, as what else lies on the ground: it stays in the rooms and in the other places.

const GROUP: StringName = &"soft_patches"
const ROWS: StringName = &"soft_patch_rows"
const SIZE: StringName = &"soft_patch_size"
const CASTS: StringName = &"soft_patch_casts"
const LEANS: StringName = &"soft_patch_leans"
## The most patches at once (the tamer's comes first).
const MOST: int = 64
## A person's patch (m, across and along), as the tamer's in a fight (FightTamer.CONTACT_WIDE), and the bike's with its rider.
const PERSON := Vector2(0.95, 0.75)
const BIKE := Vector2(0.8, 1.9)
## How dark the middle is: under something that throws no shadow, and under something that does.
const ALONE: float = TitanFigure.CONTACT_STRENGTH
const WITH_SHADOW: float = 0.5
## Over the ground by this much (m) a body has no patch left, and how much smaller it is by then (a share).
const GONE: float = TitanFigure.CONTACT_GONE
const SHRINKS: float = 0.4
## How high it lies (m): over the other places' trodden path (PlaceArea.LIFT), under a shoe's upper.
const LIFT: float = 0.028
## Further than this from the camera (m) a patch is a few pixels: it fades out over the last FAR_FADE m. A small one's
## way is shorter: FAR_LEAST and FAR_MORE for each metre of it.
const FAR: float = 48.0
const FAR_FADE: float = 8.0
const FAR_LEAST: float = 16.0
const FAR_MORE: float = 36.0
## Drawn before every other see-through thing (dust, lamplight, glow lie over it), but after what is itself the ground.
const PRIORITY: int = -1
const GROUND_PRIORITY: int = -2
## How fast the tamer's patch leans with new ground (a share a second), and how far down it looks for ground (m).
const LEAN: float = 14.0
const LOOK_UP: float = 0.6

var tamer: Tamer
var _sun: DirectionalLight3D
var _eye: Vector3
var _looks: Vector3
var _shadow_to: float = 0.0
## This frame's patches as the MultiMesh takes them, all at once: the transform's three rows, then the colour (its alpha
## the strength), NUMBERS for each; and how many there are.
const NUMBERS: int = 16
var _drawn: PackedFloat32Array = []
var count: int = 0
var _box_at := Vector3(INF, INF, INF)
var _tamer_up: Vector3 = Vector3.UP


## Gives `who` a patch `size` big (m, across and along its front). `casts`: it throws the sun's shadow too.
static func put_under(who: Node3D, size: Vector2, casts: bool = true) -> void:
	who.set_meta(SIZE, size)
	who.set_meta(CASTS, casts)
	who.add_to_group(GROUP)


## How big a patch a body needs that covers `spread` m of ground (across, along) and is `tall` m high: a titan's rule.
static func size_for(spread: Vector2, tall: float) -> Vector2:
	return (spread.max(Vector2.ONE * tall * TitanFigure.CONTACT_LEAST) * TitanFigure.CONTACT_WIDER).min(Vector2.ONE * TitanFigure.CONTACT_MOST)


func _init() -> void:
	name = "SoftPatches"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# After everything has moved (the tamer's look, the people, the animals), and after the camera.
	process_priority = 60
	var square := PlaneMesh.new()
	square.size = Vector2.ONE
	# A middle of its own, for the shader's rim.
	square.subdivide_width = 1
	square.subdivide_depth = 1
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.use_colors = true
	many.mesh = square
	many.instance_count = MOST
	many.visible_instance_count = 0
	multimesh = many
	var soft := ShaderMaterial.new()
	soft.shader = load(TitanFigure.CONTACT_SHADER) as Shader
	soft.set_shader_parameter(&"strength", 1.0)
	soft.render_priority = PRIORITY
	material_override = soft
	# In the world's own space.
	top_level = true
	_drawn.resize(MOST * NUMBERS)
	_drawn.fill(1.0)


func _ready() -> void:
	var world: Node = get_parent().get_parent() if get_parent() != null else null
	if world != null:
		tamer = world.get_node_or_null("Tamer") as Tamer
		_sun = world.get_node_or_null("Sun") as DirectionalLight3D


func _process(delta: float) -> void:
	count = 0
	if is_visible_in_tree():
		_lay_all(delta)
	if count > 0:
		multimesh.buffer = _drawn
	multimesh.visible_instance_count = count


## Patch `i` of this frame: its middle and size on the ground, and how strong it is (tests read them).
func spot_of(i: int) -> Transform3D:
	var k: int = i * NUMBERS
	return Transform3D(Vector3(_drawn[k], _drawn[k + 4], _drawn[k + 8]), Vector3(_drawn[k + 1], _drawn[k + 5], _drawn[k + 9]),
			Vector3(_drawn[k + 2], _drawn[k + 6], _drawn[k + 10]), Vector3(_drawn[k + 3], _drawn[k + 7], _drawn[k + 11]))


func strength_of(i: int) -> float:
	return _drawn[i * NUMBERS + 15]


func _lay_all(delta: float) -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	if camera == null:
		return
	_eye = camera.global_position
	_looks = -camera.global_basis.z
	if _eye.distance_to(_box_at) > 10.0:
		# The box it is culled by goes along with the camera: the places lie far apart.
		_box_at = _eye
		custom_aabb = AABB(_eye - Vector3.ONE * (FAR + 12.0), Vector3.ONE * (FAR + 12.0) * 2.0)
	_shadow_to = _sun.directional_shadow_max_distance if _sun != null and _sun.shadow_enabled and _sun.is_visible_in_tree() else 0.0
	_lay_tamer(delta)
	var here: World3D = get_world_3d()
	for node: Node in get_tree().get_nodes_in_group(GROUP):
		var who := node as Node3D
		if who.global_position.distance_squared_to(_eye) < FAR * FAR and who.is_visible_in_tree() and who.get_world_3d() == here:
			var out: Vector3 = who.global_basis.z
			lay(who.global_position, 0.0, who.get_meta(SIZE), atan2(out.x, out.z), who.get_meta(CASTS), _lean_of(who))
	for node: Node in get_tree().get_nodes_in_group(ROWS):
		var row := node as Node3D
		if row.is_visible_in_tree() and row.get_world_3d() == here:
			row.call(&"lay_patches", self)


## The tamer's: on the ground under it, found with a ray (it walks over steps, bridges and slopes, and the wind carries
## it over gaps with no ground at all).
func _lay_tamer(delta: float) -> void:
	if tamer == null or not tamer.is_visible_in_tree():
		return
	var feet: Vector3 = tamer.drawn_position()
	var ray := PhysicsRayQueryParameters3D.create(feet + Vector3.UP * LOOK_UP, feet + Vector3.DOWN * GONE)
	ray.exclude = [tamer.get_rid()]
	var hit: Dictionary = tamer.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty():
		return
	var ground: Vector3 = hit["position"]
	# A ray that grazes a wall's or a rock's side would stand the patch on its edge.
	_tamer_up = _tamer_up.lerp(Tamer.foot_tilt(hit["normal"]), 1.0 - exp(-LEAN * delta)).normalized()
	lay(ground, feet.y - ground.y, BIKE if tamer.is_riding() else PERSON, tamer.drawn_yaw(), true, _tamer_up)


## Which way is up for the ground under `who`, looked up again only when it has moved.
static func _lean_of(who: Node3D) -> Vector3:
	var at: Vector3 = who.global_position
	var known: Array = who.get_meta(LEANS, [])
	if known.is_empty() or not (known[0] as Vector3).is_equal_approx(at):
		known = [at, lean_at(at)]
		who.set_meta(LEANS, known)
	return known[1]


## Which way is up for the ground at `at`: Hearthfield's wild land rolls, every other ground is flat.
static func lean_at(at: Vector3) -> Vector3:
	if at.z >= WildLayout.SOUTH or BuildingList.in_rooms(at) or not PlaceMaps.place_at(at).is_empty():
		return Vector3.UP
	return WildGround.normal_at(at.x, at.z)


## One patch for this frame, on the ground at `at`: under a body `up` m over it that covers `size` (m, across and along)
## and faces `yaw`; `lean` is the ground's up.
func lay(at: Vector3, up: float, size: Vector2, yaw: float, casts: bool = true, lean: Vector3 = Vector3.UP) -> void:
	# Behind the camera (by more than its own size), too far to see or too high over the ground: nothing to work out.
	var way: Vector3 = at - _eye
	var wide: float = maxf(size.x, size.y)
	var far: float = way.length()
	var last: float = minf(FAR, FAR_LEAST + FAR_MORE * wide)
	if up >= GONE or far >= last or way.dot(_looks) < -wide:
		return
	var high: float = maxf(up, 0.0) / GONE
	var strength: float = strength_at(far, casts, _shadow_to) * (1.0 - high) * clampf((last - far) / FAR_FADE, 0.0, 1.0)
	if strength <= 0.01 or count >= MOST:
		return
	var small: float = 1.0 - SHRINKS * high
	var side: Vector3 = lean.cross(Vector3(sin(yaw), 0.0, cos(yaw))).normalized()
	var along: Vector3 = side.cross(lean) * size.y * small
	side *= size.x * small
	var middle: Vector3 = at + lean * LIFT
	var k: int = count * NUMBERS
	for row: int in 3:
		_drawn[k] = side[row]
		_drawn[k + 1] = lean[row]
		_drawn[k + 2] = along[row]
		_drawn[k + 3] = middle[row]
		k += 4
	_drawn[k + 3] = strength
	count += 1


## How dark the middle of a patch is, `far` m from the camera, where cast shadows are drawn up to `shadow_to` m.
static func strength_at(far: float, casts: bool, shadow_to: float) -> float:
	if not casts or shadow_to <= 0.0:
		return ALONE
	# The renderer fades the sun's shadows out over the last tenth of the way: the patch takes over there.
	return lerpf(WITH_SHADOW, ALONE, smoothstep(shadow_to * 0.85, shadow_to, far))
