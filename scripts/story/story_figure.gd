class_name StoryFigure
extends StaticBody3D
## One person of the story standing in the world (StoryLife places them from data/story/): a people
## model with a skin, hair and clothes of their own (PeopleLooks), the person's colour their main
## piece, in the style's toon shading and alive (PersonLife); it blocks the tamer like a post. walk_to() walks it over
## the ground (no collision: only for short walks up to the tamer and back), playing its walk.
## A "!" above the head shows when a trainer spots the tamer (exclaim()).
## A model "titan:<id>" is that titan's own 3D model (TitanModel; the villains are titans), made
## TITAN_HEIGHT tall; for a titan with no model a person stands in.

## The data's model "leader": a gym leader's own model (PeopleLooks.leader_path). Every figure's front is -z, like the
## tamer's.
const LEADER: String = "leader"
## A model id starting with this is a titan's (the rest is its id).
const TITAN: String = "titan:"
## A titan standing in the story is made this tall (m).
const TITAN_HEIGHT: float = 1.9
const RADIUS: float = 0.35
const HEIGHT: float = 1.6
## Walking speed (m/s).
const WALK_SPEED: float = 2.2
## How strong a titan's colour lies over the model's own (0 none, 1 all).
const TINT_SHARE: float = 0.5
## People get simpler this much nearer than other things (GeometryInstance3D.lod_bias): from about 5 m on, half their
## triangles, with no difference to be seen; talking, close by, they have all of them.
const LOD_BIAS: float = 0.5
const IDLE: StringName = &"idle"
const WALK: StringName = &"walk"
const TALK: StringName = &"talk"

var id: String = ""
## The data's model id ("tamer", "healer", "leader" or a titan's).
var model_id: String = ""
var model: Node3D
var player: AnimationPlayer
var mark: Label3D
## Blinks, glances and habits (null for a titan).
var life: PersonLife


static func make(person_id: String, model_id: String, tint: Color) -> StoryFigure:
	var f := StoryFigure.new()
	f.id = person_id
	f.model_id = model_id
	f.name = "Person_" + person_id
	var shape := CollisionShape3D.new()
	var cylinder := CylinderShape3D.new()
	cylinder.radius = RADIUS
	cylinder.height = HEIGHT
	shape.shape = cylinder
	shape.position.y = HEIGHT / 2.0
	f.add_child(shape)
	if model_id.begins_with(TITAN) and TitanModel.has_model(model_id.trim_prefix(TITAN)):
		f._titan_look(model_id.trim_prefix(TITAN), tint)
	elif model_id.begins_with(TITAN):
		push_warning("StoryFigure: '%s' has no 3D model; a person stands in" % model_id)
	var path: String = PeopleLooks.leader_path(person_id) if model_id == LEADER else PeopleLooks.path_of(PeopleLooks.model_of(person_id, model_id))
	if f.model == null and ResourceLoader.exists(path):
		f.model = (load(path) as PackedScene).instantiate() as Node3D
		f.model.name = "Model"
		f.add_child(f.model)
		LookToon.apply(f.model)
		if model_id != LEADER:
			PeoplePaint.dress(f.model, PeopleLooks.colours_of(person_id, model_id, tint))
			f.model.scale *= PeopleLooks.size_of(person_id, model_id)
		for part: Node in f.model.find_children("*", "MeshInstance3D", true, false):
			(part as MeshInstance3D).lod_bias = LOD_BIAS
		f.life = PersonLife.give(f.model)
		if f.life != null:
			f.player = f.life.player
	SoftPatches.put_under(f, f._patch_size())
	f.mark = Label3D.new()
	f.mark.name = "Mark"
	f.mark.text = "!"
	f.mark.font_size = 160
	f.mark.outline_size = 32
	f.mark.modulate = GameTheme.SUN
	f.mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	f.mark.no_depth_test = true
	f.mark.position.y = HEIGHT + 0.6
	f.mark.visible = false
	f.add_child(f.mark)
	return f


## The soft patch under it: a person's, or as big as the titan that stands here.
func _patch_size() -> Vector2:
	if not model is TitanModel:
		return SoftPatches.PERSON
	var box: AABB = _bounds(model, Transform3D.IDENTITY)
	return SoftPatches.size_for(Vector2(box.size.x, box.size.z), TITAN_HEIGHT)


## The titan `titan_id`'s own model, TITAN_HEIGHT tall, its feet on the ground, turned to the
## figure's front; washed with `tint` unless that is white.
func _titan_look(titan_id: String, tint: Color) -> void:
	var titan := TitanModel.new()
	titan.name = "Model"
	add_child(titan)
	if titan.load_titan(titan_id) != OK:
		titan.free()
		return
	model = titan
	# A titan looks along +z; a figure's front is -z (as the tamer's).
	titan.rotation.y = PI
	var box: AABB = _bounds(titan, Transform3D.IDENTITY)
	if box.size.y > 0.01:
		var grow: float = TITAN_HEIGHT / box.size.y
		titan.scale = Vector3.ONE * grow
		titan.position.y = -box.position.y * grow
	LookToon.apply(titan)
	if tint != Color.WHITE:
		tint_model(titan, tint)
	BuildingList.cheap_shadows(titan)
	player = titan.animation_player()


## Every mesh's box under `node`, in `node`'s parent's space (at rest).
static func _bounds(node: Node3D, to_parent: Transform3D) -> AABB:
	var out: AABB = AABB()
	var first: bool = true
	var here: Transform3D = to_parent * node.transform
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		out = here * (node as MeshInstance3D).mesh.get_aabb()
		first = false
	for child: Node in node.get_children():
		if child is Node3D:
			var inner: AABB = _bounds(child as Node3D, here)
			if inner.size == Vector3.ZERO:
				continue
			out = inner if first else out.merge(inner)
			first = false
	return out


## The world kit's people look (StoryLife.people_look): the model `grow` times its size and a hat
## model (a res:// file, toon-lit like the body) on its head, at `hat_at` (on top of the head when
## Vector3.INF); the quest mark rises with the head. Nothing for 1 and "".
func dress(grow: float, hat: String, hat_at: Vector3 = Vector3.INF) -> void:
	if model == null:
		return
	if not is_equal_approx(grow, 1.0):
		model.scale *= grow
		SoftPatches.put_under(self, _patch_size() * (1.0 if model is TitanModel else grow))
		if mark != null:
			mark.position.y = HEIGHT * grow + 0.6
	if hat.is_empty():
		return
	if not ResourceLoader.exists(hat):
		push_warning("StoryFigure: no hat model at %s" % hat)
		return
	var worn: Node3D = (load(hat) as PackedScene).instantiate() as Node3D
	worn.name = "Hat"
	var place: Array = PeopleLooks.hat_on(id, model_id, hat_at, grow)
	worn.position = place[0]
	worn.scale *= float(place[1])
	LookToon.apply(worn)
	add_child(worn)
	if life == null:
		return
	life.carry(worn)
	# A hat on the head holds the hair down; a scarf round the neck does not.
	var head: Vector2 = PeopleLooks.HEADS.get(PeopleLooks.model_of(id, model_id), Vector2.ZERO)
	if head != Vector2.ZERO and worn.position.y > head.x * PeopleLooks.size_of(id, model_id) * grow - 0.1:
		PeoplePaint.dress(model, PeoplePaint.worn(model), [Vector3(0.0, head.x, 0.0), head.y])


## Puts a wash of `tint` over every mesh of `root` (a see-through overlay, TINT_SHARE strong), so
## people made from one model still look like different people. Returns how many meshes it washed.
static func tint_model(root: Node, tint: Color) -> int:
	var wash := StandardMaterial3D.new()
	wash.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	wash.albedo_color = Color(tint, TINT_SHARE)
	wash.roughness = 1.0
	var count: int = 0
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).material_overlay = wash
		count += 1
	return count


func _ready() -> void:
	play(IDLE)


func play(move: StringName) -> void:
	if player == null:
		return
	var which: StringName = move if player.has_animation(move) else IDLE
	if not player.has_animation(which):
		return
	player.get_animation(which).loop_mode = Animation.LOOP_LINEAR
	if life != null:
		player.active = true
	if player.current_animation != which:
		player.play(which, 0.2)


## While they say their lines (StoryLife): hands and head go along with it.
func talk(on: bool) -> void:
	if life != null and player != null and (on or player.current_animation == TALK):
		play(TALK if on else IDLE)


## Stands at `at` (x, z) on the ground, facing `yaw_degrees` (0 north, 90 west... Godot's turn).
func stand_at(at: Vector2, yaw_degrees: float = 0.0) -> void:
	global_position = Vector3(at.x, ground_height(at.x, at.y), at.y)
	rotation.y = deg_to_rad(yaw_degrees)


## The ground's height at (x, z): Hearthfield's land (WildLayout), or the flat ground of the island's
## other places (PlaceMaps).
static func ground_height(x: float, z: float) -> float:
	if not PlaceMaps.place_at(Vector3(x, 0.0, z)).is_empty():
		return 0.0
	return WildLayout.height(x, z)


## Turns to look at `target` on the ground.
func face(target: Vector3) -> void:
	var to: Vector3 = target - global_position
	if Vector2(to.x, to.z).length() > 0.01:
		rotation.y = atan2(-to.x, -to.z)


## Walks to `target` (on the ground, height from the land), stopping `short` metres before it.
## Awaitable; returns at once when already there.
func walk_to(target: Vector3, short: float = 0.0) -> void:
	var from: Vector2 = Vector2(global_position.x, global_position.z)
	var to: Vector2 = Vector2(target.x, target.z)
	var gap: float = from.distance_to(to) - short
	if gap <= 0.01:
		return
	var goal: Vector2 = from + (to - from).normalized() * gap
	face(Vector3(goal.x, 0.0, goal.y))
	play(WALK)
	var tree: SceneTree = get_tree()
	while is_inside_tree():
		var here: Vector2 = Vector2(global_position.x, global_position.z)
		var step: float = WALK_SPEED * get_physics_process_delta_time()
		if here.distance_to(goal) <= step:
			here = goal
		else:
			here += (goal - here).normalized() * step
		global_position = Vector3(here.x, ground_height(here.x, here.y), here.y)
		if here == goal:
			break
		await tree.physics_frame
	play(IDLE)


func exclaim(on: bool) -> void:
	mark.visible = on
