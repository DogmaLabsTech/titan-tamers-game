extends GameTest
## Every titan stands whole on our side of a fight, on an iPad's nearly square screen too: nothing of it is cut off at
## the screen's left edge while it waits, and the screens that are wide enough keep the view they had
## (TitanFigure.FAR_REACHING, FightCamera.make_room).

## So much of each titan's points are looked at (they are close together).
const POINTS: int = 1500

var stage: Node3D
var camera: FightCamera


func run() -> void:
	stage = Node3D.new()
	root.add_child(stage)
	camera = FightCamera.new()
	stage.add_child(camera)
	camera.current = true
	for t: GameTitans.Titan in GameTitans.of(root).all() + GameTitans.of(root).fusions():
		var seen: Rect2 = await stands(t)
		check(seen.position.x > 0.0, "%s is whole on the iPad: its left end is %.0f px in" % [t.id, seen.position.x])
	room_only_where_needed()
	stage.queue_free()


func room_only_where_needed() -> void:
	take(Vector2(1820.0, 1024.0), "abyssa")
	check(camera.position.is_equal_approx(FightCamera.WIDE_EYE), "a wide screen keeps the view it had")
	take(Vector2(1366.0, 1024.0), "abyssa")
	check(camera.position.x < FightCamera.WIDE_EYE.x - 0.4, "a nearly square one makes room for Abyssa")
	take(Vector2(1366.0, 1024.0), "bubbo")
	check(camera.shot_name == "wide", "another titan steps in while the view stands still")
	for i: int in 30:
		camera.advance(0.05)
	check(camera.position.is_equal_approx(FightCamera.WIDE_EYE), "and the view goes back for one that needs no room")


func take(size: Vector2, id: String) -> void:
	var up := Vector3(0.0, BattleScreen.PAD_TOP, 0.0)
	var tall: float = BattleScreen.tall_of(GameTitans.of(root).get_titan(id))
	camera.make_room(id, size)
	camera.set_up(BattleScreen.MINE_AT + up, BattleScreen.FOE_AT + up, tall, tall)
	if id == "abyssa":
		camera.home()


## Where `t` is on a 1366x1024 screen, waiting on our side.
func stands(t: GameTitans.Titan) -> Rect2:
	var figure: TitanFigure = TitanFigure.make(t, BattleScreen.tall_of(t), true)
	var at: Vector3 = BattleScreen.MINE_AT
	var to: Vector3 = BattleScreen.FOE_AT
	figure.position = at + Vector3(0.0, BattleScreen.PAD_TOP, 0.0)
	figure.rotation.y = atan2(to.x - at.x, to.z - at.z + 2.0)
	stage.add_child(figure)
	take(Vector2(root.size), t.id)
	camera.home()
	var box := Rect2()
	for look: int in 2:
		await process_frame
		if figure.model != null and figure.model.animation_player() != null:
			figure.model.animation_player().advance(0.7)
		for mesh: MeshInstance3D in figure.find_children("*", "MeshInstance3D", true, false):
			if mesh.skin != null and mesh.is_visible_in_tree():
				for point: Vector3 in points_of(mesh):
					var px: Vector2 = camera.unproject_position(point)
					box = box.expand(px) if box.has_area() or box.position != Vector2.ZERO else Rect2(px, Vector2.ONE)
	figure.queue_free()
	return box


## Some of a skinned mesh's points as its bones hold them now, in the world.
func points_of(mesh: MeshInstance3D) -> PackedVector3Array:
	var bones: Skeleton3D = mesh.get_node(mesh.skeleton) as Skeleton3D
	var moved: Array[Transform3D] = []
	for i: int in mesh.skin.get_bind_count():
		var bone: int = mesh.skin.get_bind_bone(i)
		if bone < 0:
			bone = bones.find_bone(mesh.skin.get_bind_name(i))
		moved.append(bones.global_transform * bones.get_bone_global_pose(bone) * mesh.skin.get_bind_pose(i))
	var out := PackedVector3Array()
	for surface: int in mesh.mesh.get_surface_count():
		var arrays: Array = mesh.mesh.surface_get_arrays(surface)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var held_by: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var share: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var each: int = held_by.size() / points.size()
		for i: int in range(0, points.size(), maxi(1, points.size() / POINTS)):
			var at := Vector3.ZERO
			for k: int in range(i * each, (i + 1) * each):
				if share[k] > 0.0:
					at += moved[held_by[k]] * points[i] * share[k]
			out.append(at)
	return out
