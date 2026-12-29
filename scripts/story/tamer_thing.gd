class_name TamerThing
extends RefCounted
## Something small the tamer holds while it shows it: an item out of the bag, a gift, a badge (ItemModel), or what it reads
## (PHONE, MAP: made here). It appears in the hand as the hand has got it, and is gone as the hand lets go. The world (Tamer.act()) and the fights (FightTamer) use it.

## How tall it is drawn (m).
const TALL: float = 0.26
## From the wrist to the middle of what lies in the hand, in the hand bone's own axes.
const IN_HAND := Vector3(0.0, 0.10, 0.045)
## For each move that shows something: from and until when it is held (seconds), in which hands ("R", "L" or "LR"), and how much of it is
## under the hand (a share of its height: it stands on an open palm, a fist holds it by the middle).
const HELD: Dictionary[StringName, Array] = {&"item": [0.30, 1.05, "R", 0.4], &"hold_up": [0.30, 2.02, "R", 0.08], &"give": [0.20, 0.82, "LR", 0.1],
	&"read": [0.18, INF, "L", 0.0], &"look_map": [0.18, INF, "LR", 0.0]}
## What it reads: a message on its phone (&"read"), by a signpost an unfolded map (&"look_map"). How far back they lean, for its eyes.
const PHONE: String = "phone"
const MAP: String = "map"
const READ_LEAN: float = -0.75
## The phone lies this far off the middle of the fist, towards the face: on the palm and the fingers, not through them.
const PHONE_UP: float = 0.034
const PHONE_SIZE := Vector3(0.095, 0.165, 0.014)
const PHONE_CASE := Color(0.16, 0.24, 0.30)
const PHONE_SCREEN := Color(0.62, 0.90, 0.95)
## The map's folds: panels side by side, each turned this far (radians) against the next.
const MAP_PANEL := Vector3(0.115, 0.27, 0.003)
const MAP_FOLD: float = 0.38
const MAP_PANELS: Array[Color] = [Color(0.93, 0.86, 0.68), Color(0.80, 0.86, 0.62), Color(0.93, 0.86, 0.68), Color(0.72, 0.83, 0.86)]
## Seconds it takes to come out and to go away, in a few sparks (how many, how big in metres, how long in seconds).
const POP: float = 0.12
const SPARKS: int = 9
const SPARK_SIZE: float = 0.055
const SPARK_FOR: float = 0.38
const SPARK_COLOUR := Color(1.0, 0.90, 0.55)

## The toon paint of the items as they are in a hand, by the paint every copy of the item shares (ItemModel): out in the
## world it takes the hour's light, which the bag's picture of the same item must not.
static var _in_hand: Dictionary[ShaderMaterial, ShaderMaterial] = {}

var node: Node3D
var _reads: bool = false
var _size: Vector3 = Vector3.ONE
var _skeleton: Skeleton3D
var _sparks: CPUParticles3D


func _init(skeleton: Skeleton3D) -> void:
	_skeleton = skeleton
	_sparks = _make_sparks()
	_skeleton.add_child(_sparks)


## Takes `item` (an ItemModel id, PHONE or MAP; one without a model, or "", is empty hands).
func take(item: String) -> void:
	drop()
	if item == PHONE:
		node = _phone()
	elif item == MAP:
		node = _map()
	elif ItemModel.has_model(item):
		node = ItemModel.make(item, TALL)
	else:
		return
	_reads = item == PHONE or item == MAP
	node.name = "Thing"
	node.visible = false
	_size = node.scale
	_skeleton.add_child(node)
	_light()


## Lights it as the hour lights the tamer; in a fight, which has a light of its own, as at noon.
func _light() -> void:
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		for i: int in mesh.get_surface_override_material_count():
			var paint := mesh.get_surface_override_material(i) as ShaderMaterial
			if paint == null or paint.shader == null or not paint.shader.resource_path in DayCycle.SHADE_SHADERS:
				continue
			if not _in_hand.has(paint):
				_in_hand[paint] = paint.duplicate() as ShaderMaterial
			_in_hand[paint].set_shader_parameter(&"shade_light", Vector3.ONE)
			_in_hand[paint].set_shader_parameter(&"back_light", Vector3.ZERO)
			mesh.set_surface_override_material(i, _in_hand[paint])
	var above: Node = _skeleton
	while above != null:
		var day := above.get_node_or_null(^"DayCycle") as DayCycle
		if day != null:
			day.light_newcomer(node, false)
			return
		above = above.get_parent()


## Puts it away: gone from the hand at once, in a blink for the eye.
func drop() -> void:
	if node == null:
		return
	if node.visible and node.is_inside_tree():
		_spark(node.position)
		var away: Tween = node.create_tween()
		away.tween_property(node, "scale", node.scale * 0.05, POP)
		away.tween_callback(node.queue_free)
	else:
		node.queue_free()
	node = null


## Call once a frame, after the moves have posed the skeleton: `move` plays, `seconds` into it.
func step(move: StringName, seconds: float) -> void:
	if node == null:
		return
	var held: Array = HELD.get(move, [])
	if held.is_empty() or seconds >= float(held[1]):
		drop()
		return
	var out: bool = seconds >= float(held[0])
	var comes: bool = out and not node.visible
	node.visible = out
	var hands: String = held[2]
	var at: Vector3 = in_hand(_skeleton, hands[0])
	if hands.length() > 1:
		at = (at + in_hand(_skeleton, hands[1])) / 2.0
	node.position = at + (Vector3(0.0, 0.03, 0.0) if _reads else Vector3(0.0, -TALL * float(held[3]), 0.0))
	if comes:
		_spark(node.position)
	node.scale = _size * clampf((seconds - float(held[0])) / POP, 0.05, 1.0)


## The middle of something in a hand ("L" or "R"), in the skeleton's space.
static func in_hand(skeleton: Skeleton3D, side: String) -> Vector3:
	return skeleton.get_bone_global_pose(skeleton.find_bone("hand." + side)) * IN_HAND


func _spark(at: Vector3) -> void:
	_sparks.position = at + Vector3(0.0, TALL * 0.4, 0.0)
	_sparks.restart()


static func _make_sparks() -> CPUParticles3D:
	var sparks := CPUParticles3D.new()
	sparks.name = "Sparks"
	sparks.emitting = false
	sparks.one_shot = true
	sparks.explosiveness = 1.0
	sparks.amount = SPARKS
	sparks.lifetime = SPARK_FOR
	sparks.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
	sparks.emission_sphere_radius = TALL * 0.45
	sparks.direction = Vector3.UP
	sparks.spread = 180.0
	sparks.gravity = Vector3.ZERO
	sparks.initial_velocity_min = 0.25
	sparks.initial_velocity_max = 0.55
	var shrink := Curve.new()
	shrink.add_point(Vector2(0.0, 1.0))
	shrink.add_point(Vector2(1.0, 0.0))
	sparks.scale_amount_curve = shrink
	var gem := SphereMesh.new()
	gem.radius = SPARK_SIZE * 0.35
	gem.height = SPARK_SIZE
	gem.radial_segments = 4
	gem.rings = 1
	var glow := StandardMaterial3D.new()
	glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	glow.albedo_color = SPARK_COLOUR
	gem.material = glow
	sparks.mesh = gem
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return sparks


static func _phone() -> Node3D:
	var phone := Node3D.new()
	phone.rotation.x = READ_LEAN
	_slab(phone, PHONE_SIZE, Vector3(0.0, 0.0, PHONE_UP), PHONE_CASE)
	var screen: MeshInstance3D = _slab(phone, PHONE_SIZE * Vector3(0.82, 0.84, 0.4), Vector3(0.0, 0.0, PHONE_UP + PHONE_SIZE.z * 0.4), PHONE_SCREEN)
	(screen.mesh.surface_get_material(0) as StandardMaterial3D).shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return phone


static func _map() -> Node3D:
	var sheet := Node3D.new()
	sheet.rotation.x = READ_LEAN
	var step: float = MAP_PANEL.x * cos(MAP_FOLD)
	for i: int in MAP_PANELS.size():
		var panel: MeshInstance3D = _slab(sheet, MAP_PANEL, Vector3((i - (MAP_PANELS.size() - 1) / 2.0) * step, 0.0, 0.0), MAP_PANELS[i])
		panel.rotation.y = MAP_FOLD if i % 2 == 0 else -MAP_FOLD
	return sheet


static func _slab(parent: Node3D, size: Vector3, at: Vector3, colour: Color) -> MeshInstance3D:
	var slab := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 0.9
	box.material = paint
	slab.mesh = box
	slab.position = at
	slab.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(slab)
	return slab
