extends SceneTree
## Takes the picture of everyone who speaks in the story for the talking box: assets/story/faces/<id>.webp, a strip of
## TextFace.CELLS (mouth shut, a little open, open, eyes shut), head and shoulders of the person's own model in their own
## clothes, see-through round them. Run it again after somebody new came into the story (test_talk_face.gd names who is
## missing) or a person's model or clothes changed, then import. On a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 640x480x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --script scripts/story/take_faces.gd [-- --only hazel,wisp]

const DRAWN: int = 768
const KEPT: int = 384
## The words begin right of the picture: an arm that reaches further than this (px of KEPT) moves the whole picture left.
const WORDS_FROM: int = 312
const ASIDE_MOST: int = 34
## A three-quarter view, looking to the words at their right.
const TURN: float = 0.42
const FOV: float = 20.0
const FAR: float = 2.3
## How far the camera looks over the head bone, and stands over that (m).
const OVER_NECK: float = 0.06
const FROM_ABOVE: float = 0.10
const TALKING: StringName = &"talk"
const BLINK: StringName = &"blink"
## [the mouth's shape, the eyes'] in each cell.
const CELLS: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.42, 0.0), Vector2(0.95, 0.0), Vector2(0.0, 1.0)]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var only: PackedStringArray = args[args.find("--only") + 1].split(",") if args.has("--only") else PackedStringArray()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TalkFace.FOLDER.get_base_dir()))
	var maker := StoryLife.new()
	maker.book = StoryBook.shared()
	var bad: int = 0
	var all: Dictionary[String, Array] = TalkFace.everyone()
	for id: String in all:
		if not only.is_empty() and not only.has(id):
			continue
		if not await _take(maker, id, all[id][0], all[id][1]):
			bad += 1
	maker.free()
	print("faces: %d taken, %d went wrong" % [(only.size() if not only.is_empty() else all.size()) - bad, bad])
	quit(1 if bad > 0 else 0)


func _figure(maker: StoryLife, id: String, data: Dictionary) -> StoryFigure:
	if str(data.get("where", "")) == "counter:gym" or id == PeopleLooks.HEALER:
		return StoryFigure.make(id, StoryFigure.LEADER, Color.WHITE)
	var figure: StoryFigure = maker.make_figure(id, data)
	if data.has("bottom"):
		GymOutfit.wear(figure.model, Color.html(str(data["tint"])), Color.html(str(data["bottom"])))
	return figure


func _take(maker: StoryLife, id: String, story_id: String, data: Dictionary) -> bool:
	var view: SubViewport = MenuIcon.make_view(DRAWN)
	MenuIcon.add_fill(view)
	# Softer than a titan's light: skin and white shirts keep their drawing.
	(view.get_node("Sun") as DirectionalLight3D).light_energy = 1.0
	(view.get_node("Rim") as DirectionalLight3D).light_energy = 0.5
	(view.get_node("Fill") as DirectionalLight3D).light_energy = 0.2
	var edge := DirectionalLight3D.new()
	edge.rotation_degrees = Vector3(-24.0, -146.0, 0.0)
	edge.light_color = Color(1.0, 0.95, 0.85)
	edge.light_energy = 0.45
	view.add_child(edge)
	root.add_child(view)
	var figure: StoryFigure = _figure(maker, story_id, data)
	figure.mark.visible = false
	figure.rotation.y = PI + TURN
	view.add_child(figure)
	TitanFigure.in_full_light(figure.model)
	var titan: bool = figure.model is TitanModel
	var player: AnimationPlayer = figure.player
	if player != null and player.has_animation(StoryFigure.IDLE):
		player.play(StoryFigure.IDLE)
		player.seek(0.0, true)
		player.pause()
	if figure.life != null:
		figure.life.set_process(false)
	for i: int in 3:
		await process_frame
	var camera := Camera3D.new()
	camera.fov = FOV
	view.add_child(camera)
	var bones: Skeleton3D = figure.model.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	var head: int = bones.find_bone("head") if bones != null else -1
	var at := Vector3(0.0, 1.35, 0.0)
	if head >= 0:
		at = (bones.global_transform * bones.get_bone_global_pose(head)).origin + Vector3(0.0, OVER_NECK, 0.0)
	if not titan:
		at.x = 0.0
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	# A tall hat, a wing: a step back until nothing is cut off over the shoulders.
	var back: float = 1.0
	for go: int in 9:
		camera.look_at_from_position(at + Vector3(0.0, FROM_ABOVE + (back - 1.0) * 0.22, FAR * back), at + Vector3(0.0, (back - 1.0) * 0.22, 0.0))
		for n: int in 5:
			await process_frame
		await RenderingServer.frame_post_draw
		if not _is_cut(view.get_texture().get_image()):
			break
		back += 0.07 if not titan else 0.16
	var mesh: MeshInstance3D = figure.life.mesh if figure.life != null else null
	var aside: int = 0
	var strip := Image.create_empty(KEPT * CELLS.size(), KEPT, false, Image.FORMAT_RGBA8)
	for i: int in CELLS.size():
		if mesh != null:
			_shape(mesh, TALKING, CELLS[i].x)
			_shape(mesh, BLINK, CELLS[i].y)
		for n: int in 6 if i == 0 else 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var image: Image = view.get_texture().get_image()
		image.convert(Image.FORMAT_RGBA8)
		image.resize(KEPT, KEPT, Image.INTERPOLATE_TRILINEAR)
		if i == 0:
			aside = clampi(_reach(image) - WORDS_FROM, 0, ASIDE_MOST)
		strip.blit_rect(image, Rect2i(aside, 0, KEPT - aside, KEPT), Vector2i(i * KEPT, 0))
	view.queue_free()
	await process_frame
	strip.fix_alpha_edges()
	var err: Error = strip.save_webp(TalkFace.FOLDER % id, true, 0.88)
	print("%s (%s)" % [id, error_string(err)])
	return err == OK and not strip.is_invisible()


## How far right the lower half of the picture reaches (px).
func _reach(image: Image) -> int:
	for x: int in range(KEPT - 1, -1, -1):
		for y: int in range(KEPT / 2, KEPT, 3):
			if image.get_pixel(x, y).a > 0.25:
				return x
	return 0


## True when something in the upper two thirds of the picture touches its top or its sides.
func _is_cut(image: Image) -> bool:
	var room: int = DRAWN / 40
	for i: int in range(0, DRAWN, 4):
		if image.get_pixel(i, room).a > 0.1:
			return true
		if i < DRAWN * 0.62 and (image.get_pixel(room, i).a > 0.1 or image.get_pixel(DRAWN - 1 - room, i).a > 0.1):
			return true
	return false


func _shape(mesh: MeshInstance3D, shape: StringName, share: float) -> void:
	var i: int = mesh.find_blend_shape_by_name(shape)
	if i >= 0:
		mesh.set_blend_shape_value(i, share)
