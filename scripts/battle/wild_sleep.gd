class_name WildSleep
extends MultiMeshInstance3D
## A little Z over each napping wanderer. One row for the whole wild area, made at the first nap.

static func make() -> WildSleep:
	var row := WildSleep.new()
	row.name = "WildSleep"
	row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var card := QuadMesh.new()
	card.size = Vector2.ONE * 0.38
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_texture = _mark()
	card.material = look
	row.multimesh = MultiMesh.new()
	row.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	row.multimesh.mesh = card
	row.multimesh.instance_count = WildLife.WANDERERS
	row.multimesh.visible_instance_count = 0
	return row


## Three round strokes with a dark rim, tipped a little.
static func _mark() -> Texture2D:
	var image := Image.create_empty(64, 64, false, Image.FORMAT_RGBA8)
	var points := PackedVector2Array([Vector2(-15, -18), Vector2(15, -18), Vector2(-15, 18), Vector2(15, 18)])
	for y: int in 64:
		for x: int in 64:
			var at := (Vector2(x, y) - Vector2(31.5, 31.5)).rotated(0.18)
			var d: float = INF
			for i: int in 3:
				d = minf(d, at.distance_to(Geometry2D.get_closest_point_to_segment(at, points[i], points[i + 1])))
			var colour: Color = GameTheme.CREAM.lerp(GameTheme.INK, smoothstep(5.0, 6.0, d))
			colour.a = 1.0 - smoothstep(9.0, 10.0, d)
			image.set_pixel(x, y, colour)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func put(index: int, figure: TitanFigure) -> void:
	var at: Vector3 = figure.position + Vector3.UP * (figure.height + 0.32)
	multimesh.set_instance_transform(index, Transform3D(Basis.IDENTITY, at))


## The secret quest's shut eyes and the Team page's bowed head.
static func rest(figure: TitanFigure, asleep: bool) -> void:
	figure.walk(false)
	if figure.model == null:
		return
	figure.model.fall_asleep(asleep)
	for bones: Node in figure.model.find_children("*", "Skeleton3D", true, false):
		var nod := bones.get_node_or_null("Sleep") as TeamSleep
		if asleep and nod == null:
			nod = TeamSleep.new()
			nod.name = "Sleep"
			nod.bow = minf(TeamSleep.BOW, TitanGaze.ALL_HEAD.get(figure.model.titan_id, TeamSleep.BOW))
			bones.add_child(nod)
		if nod != null:
			nod.active = asleep
