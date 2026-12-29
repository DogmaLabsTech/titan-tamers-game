extends SceneTree
## Takes the photo of every titan for the Titan-dex: assets/dex/photos/<id>.webp, its 3D model from head to feet, see-through
## round it, in the light of its home (the page's own lights and shader, so card and page look the same). And
## assets/dex/shapes/<id>.webp for the page of a titan not caught yet: its outline (alpha), its eyes (red) and how
## far inside the outline each spot is (green), for the ink, from the side that tells most (SIDE). Run it again after a titan's model changed (the page's own
## picture is the living model, only the small photos would be old), then import. On a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 640x480x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --rendering-method mobile --script scripts/dex/take_photos.gd [-- --only sparkit,driplet --out <folder> --side 0.4]

const SCENE: String = "res://scenes/dex/dex.tscn"
const STAGE: String = "Detail/Panel/Stage/CardFrame/Model/View/Viewport/Stage"
## Drawn this big and kept this big. (Drawn big and made small: MSAA draws black and white dots round the eyes.)
const DRAWN: int = 1536
const KEPT: int = 384
## The least an eye of a shape reaches from its middle, and its distance to the outline (pixels of the kept picture).
const EYE: float = 9.0
const EYE_ROOM: float = 5.0
## The least room between two.
const EYE_GAP: float = 4.0
## The deepest inside a shape that is told apart, as a share of its width (shape.gdshader has it too).
const DEEP: float = 0.09
## How far a titan turns from the camera (radians).
const TURN: float = 0.42
## Those whose outline tells more from another side: on all fours, with a tail or a back worth seeing, or with two great arms.
const SIDE: Dictionary[String, float] = {
	"cinderpup": 1.05, "blazehound": 1.15, "coalcub": 1.10, "sparkit": 1.05, "voltjaw": 1.15, "stormzilla": 1.10, "thornbeast": 1.25,
	"frostfang": 1.15, "frostnip": 0.75, "tsunamaw": 0.85, "gnashor": 0.95, "splashfin": 0.6, "emberclaw": 0.0, "magmaw": 0.0, "obsidraan": 0.0,
	"chugbug": 0.42, "boilhorn": 0.85, "fossiblaze": 1.05, "fizzfawn": 0.75, "thundeer": 0.55, "nibula": 0.75, "cometooth": 0.8, "galaxodon": 0.75, "gillagrin": 0.7, "trisnap": 0.35,
	"hailjaw": 1.10, "sizzlet": 0.0, "snolder": 1.10, "briarjaw": 0.95, "krakashell": 0.42, "voidgryph": 0.0,
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var side: float = float(_arg("--side", "99"))
	var out: String = _arg("--out", "res://assets/dex")
	var only: PackedStringArray = _arg("--only", "").split(",", false)
	for folder: String in ["photos", "shapes"]:
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out.path_join(folder)))
	var bad: int = 0
	var dex: Node = (load(SCENE) as PackedScene).instantiate()
	var stage: Node3D = dex.get_node(STAGE) as Node3D
	stage.get_node("Pivot").free()
	stage.owner = null
	stage.get_parent().remove_child(stage)
	# The model in linear light, then the same shader as on the page.
	var view: SubViewport = _view(true)
	view.own_world_3d = true
	view.add_child(stage)
	var camera: Camera3D = stage.get_node("Camera") as Camera3D
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.near = 0.01
	var paper: SubViewport = _view(false)
	var picture := TextureRect.new()
	picture.texture = view.get_texture()
	picture.size = Vector2(DRAWN, DRAWN)
	picture.material = DexLook.titan_look(true)
	(picture.material as ShaderMaterial).set_shader_parameter(&"shadow", 0.0)
	var ground: DexGround = stage.get_node("Ground") as DexGround
	paper.add_child(picture)
	for t: GameTitans.Titan in GameTitans.of(root).all() + GameTitans.of(root).fusions():
		if not only.is_empty() and not only.has(t.id):
			continue
		var stand := Node3D.new()
		stand.rotation.y = TURN
		stage.add_child(stand)
		var model := TitanModel.new()
		stand.add_child(model)
		if not TitanModel.has_model(t.id) or model.load_titan(t.id) != OK:
			push_warning("take_photos: no model of %s" % t.id)
			stand.free()
			continue
		LookToon.apply(model)
		_open_eyes(model)
		model.hold(TitanModel.IDLE, 0.0)
		DexLook.light_stage(stage, t.type)
		var box: AABB = ItemModel.bounds(model)
		var tall: float = maxf(box.size.y * 1.17, Vector2(box.size.x, box.size.z).length() * 0.88)
		var wide: float = Vector2(box.size.x, box.size.z).length()
		ground.fit(box.position.y, box.size.y, wide * 0.5 + Vector2(box.get_center().x, box.get_center().z).length())
		ground.visible = true
		if not _keep(await _shoot(camera, paper, box, tall, TURN), out.path_join("photos/%s.webp" % t.id)):
			bad += 1
		ground.visible = false
		_only_eyes(model)
		stand.rotation.y = SIDE.get(t.id, TURN) if side > 90.0 else side
		if not _keep(await _shoot(camera, paper, box, tall, stand.rotation.y), out.path_join("shapes/%s.webp" % t.id), true):
			bad += 1
		stand.free()
	dex.free()
	quit(1 if bad > 0 else 0)


## A picture of the titan in `box`, turned `turned`. Nothing of it may be cut off (a raised fist, a wing): then a step back.
func _shoot(camera: Camera3D, paper: SubViewport, box: AABB, tall: float, turned: float) -> Image:
	var image: Image
	for go: int in 8:
		var middle: Vector3 = Vector3(box.get_center().x, 0.0, box.get_center().z).rotated(Vector3.UP, turned)
		middle.y = box.position.y + tall * (0.5 - DexPhoto.FEET)
		camera.size = tall
		var eye: Vector3 = middle + Vector3(0.0, 0.17, 1.0).normalized() * 8.0
		camera.transform = Transform3D(Basis.looking_at(middle - eye), eye)
		for i: int in 4:
			await RenderingServer.frame_post_draw
		image = paper.get_texture().get_image()
		if Rect2i(0, 0, DRAWN, DRAWN).grow(-DRAWN / 60).encloses(image.get_used_rect()):
			break
		tall *= 1.06
	return image


## Makes the picture small and keeps it. False when that went wrong.
func _keep(image: Image, path: String, shape: bool = false) -> bool:
	image.convert(Image.FORMAT_RGBA8)
	image.resize(KEPT, KEPT, Image.INTERPOLATE_TRILINEAR)
	_unmultiply(image)
	if shape:
		_paint_eyes(image)
	var err: Error = image.save_webp(path, true, 0.92)
	if err != OK or image.is_invisible():
		push_error("take_photos: %s went wrong (%s)" % [path, error_string(err)])
		return false
	print("photo ", path)
	return true


## Paints a shape's eyes anew: round and clean, never too small to see, and inside its outline. (As the model has them
## they are cut off by its brows and its nose.) The far one of two, when little of it shows, is left out.
func _paint_eyes(image: Image) -> void:
	var wide: int = image.get_width()
	var seen: Dictionary[Vector2i, bool] = {}
	var eyes: Array[Dictionary] = []
	for y: int in wide:
		for x: int in wide:
			var here := Vector2i(x, y)
			if seen.has(here) or not _is_eye(image, here):
				continue
			# All that hangs together with this one, its middle and how it lies.
			var points: Array[Vector2i] = [here]
			seen[here] = true
			var i: int = 0
			while i < points.size():
				for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
					var next: Vector2i = points[i] + step
					if next.x >= 0 and next.y >= 0 and next.x < wide and next.y < wide and not seen.has(next) and _is_eye(image, next):
						seen[next] = true
						points.append(next)
				i += 1
			var middle := Vector2.ZERO
			for p: Vector2i in points:
				middle += Vector2(p)
			middle /= points.size()
			var xx: float = 0.0
			var yy: float = 0.0
			var xy: float = 0.0
			for p: Vector2i in points:
				var off: Vector2 = Vector2(p) - middle
				xx += off.x * off.x
				yy += off.y * off.y
				xy += off.x * off.y
			var mean: float = (xx + yy) / 2.0
			var more: float = sqrt(pow((xx - yy) / 2.0, 2.0) + xy * xy)
			eyes.append({"middle": middle, "area": points.size(), "turn": 0.5 * atan2(2.0 * xy, xx - yy),
					"reach": Vector2(2.0 * sqrt((mean + more) / points.size()), 2.0 * sqrt(maxf(0.0, mean - more) / points.size()))})
	var deep: PackedFloat32Array = _depth(image)
	eyes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["area"] > b["area"])
	for y: int in wide:
		for x: int in wide:
			image.set_pixel(x, y, Color(0.0, deep[y * wide + x], 0.0, image.get_pixel(x, y).a))
	var kept: Array[Dictionary] = []
	for eye: Dictionary in eyes:
		var share: float = float(eye["area"]) / float(eyes[0]["area"])
		if share < (0.42 if eyes.size() == 2 else 0.16):
			continue
		eye["reach"] = (eye["reach"] as Vector2).max(Vector2(EYE, EYE * 0.62))
		eye["middle"] = _inward(image, eye["middle"], (eye["reach"] as Vector2).x + EYE_ROOM)
		# Two that touch get a little smaller; one mostly behind another is left out.
		var hidden: bool = false
		for other: Dictionary in kept:
			var apart: Vector2 = (eye["middle"] as Vector2) - (other["middle"] as Vector2)
			var fits: float = (apart.length() - EYE_GAP) / maxf(1.0, _towards(eye, apart) + _towards(other, apart))
			hidden = hidden or fits < 0.62
			if fits >= 0.62 and fits < 1.0:
				eye["reach"] *= fits
				other["reach"] *= fits
		if not hidden:
			kept.append(eye)
	for eye: Dictionary in kept:
		var reach: Vector2 = eye["reach"]
		var middle: Vector2 = eye["middle"]
		for y: int in range(maxi(0, int(middle.y - reach.x - 2.0)), mini(wide, int(middle.y + reach.x + 3.0))):
			for x: int in range(maxi(0, int(middle.x - reach.x - 2.0)), mini(wide, int(middle.x + reach.x + 3.0))):
				var off: Vector2 = (Vector2(x, y) - middle).rotated(-float(eye["turn"]))
				var far: float = ((off / reach).length() - 1.0) * reach.y
				var was: Color = image.get_pixel(x, y)
				was.r = maxf(was.r, clampf(0.5 - far, 0.0, 1.0))
				image.set_pixel(x, y, was)


## How far inside the shape each pixel lies: 0 at its outline (and outside), 1 at DEEP of the picture's width and more.
func _depth(image: Image) -> PackedFloat32Array:
	var wide: int = image.get_width()
	var deep := PackedFloat32Array()
	deep.resize(wide * wide)
	for i: int in deep.size():
		deep[i] = 1e6 if image.get_pixel(i % wide, i / wide).a > 0.5 else 0.0
	for way: int in [1, -1]:
		for k: int in deep.size():
			var i: int = k if way > 0 else deep.size() - 1 - k
			var x: int = i % wide
			var y: int = i / wide
			if deep[i] == 0.0 or x == 0 or y == 0 or x == wide - 1 or y == wide - 1:
				continue
			for step: Array in [[-1, 1.0], [-wide, 1.0], [-wide - 1, 1.414], [-wide + 1, 1.414]]:
				deep[i] = minf(deep[i], deep[i + way * int(step[0])] + float(step[1]))
	for i: int in deep.size():
		deep[i] = clampf(deep[i] / (DEEP * wide), 0.0, 1.0)
	return deep


## How far an eye reaches from its middle in this direction.
func _towards(eye: Dictionary, way: Vector2) -> float:
	var on: Vector2 = way.normalized().rotated(-float(eye["turn"]))
	return 1.0 / (on / (eye["reach"] as Vector2)).length()


func _is_eye(image: Image, at: Vector2i) -> bool:
	var c: Color = image.get_pixel(at.x, at.y)
	return c.a > 0.5 and c.r > 0.5


## From `at` a little further in, until a circle this big round it lies (nearly) in the shape.
func _inward(image: Image, at: Vector2, reach: float) -> Vector2:
	var here: Vector2 = at
	for go: int in 12:
		var push := Vector2.ZERO
		for k: int in 24:
			var way := Vector2.from_angle(TAU * k / 24.0)
			var there := Vector2i(here + way * reach)
			var inside: bool = Rect2i(0, 0, image.get_width(), image.get_height()).has_point(there) and image.get_pixel(there.x, there.y).a > 0.5
			if not inside:
				push -= way
		if push.length() < 0.5:
			break
		here += push.normalized() * 1.5
	return here


## Everything black but its eyes.
func _only_eyes(model: Node) -> void:
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.get_surface_override_material_count():
			var own: Material = mesh.mesh.surface_get_material(i)
			var plain := StandardMaterial3D.new()
			plain.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			var is_eye: bool = own != null and (own.resource_name in [LookToon.EYE, LookToon.EYE_STILL] or own.resource_name in LookToon.EYE_PARTS)
			plain.albedo_color = Color.WHITE if is_eye else Color.BLACK
			mesh.set_surface_override_material(i, plain)


## No blinking while the photo is taken.
func _open_eyes(model: Node) -> void:
	for mesh: Node in model.find_children("*", "MeshInstance3D", true, false):
		for i: int in (mesh as MeshInstance3D).get_surface_override_material_count():
			var paint := (mesh as MeshInstance3D).get_surface_override_material(i) as ShaderMaterial
			if paint != null:
				paint.set_shader_parameter(&"blink", 0.0)


func _view(linear: bool) -> SubViewport:
	var view := SubViewport.new()
	view.size = Vector2i(DRAWN, DRAWN)
	view.transparent_bg = true
	view.use_hdr_2d = linear
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	return view


## The picture's colours come multiplied by their alpha; a file keeps them plain.
func _unmultiply(image: Image) -> void:
	for y: int in image.get_height():
		for x: int in image.get_width():
			var c: Color = image.get_pixel(x, y)
			if c.a > 0.0 and c.a < 1.0:
				image.set_pixel(x, y, Color(minf(c.r / c.a, 1.0), minf(c.g / c.a, 1.0), minf(c.b / c.a, 1.0), c.a))
