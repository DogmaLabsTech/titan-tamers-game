extends SceneTree
## Everybody of the game side by side, to see who is who by outline and outfit alone: as black outlines and in colour,
## THUMB px high (the size of a small picture), close, and from the game camera's distance. Not a test (the check does
## not run it). On a hidden screen, never on the real desktop, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --rendering-method gl_compatibility --audio-driver Dummy --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/story/cast_look.gd -- --out-dir <dir> [--set models|people|things] [--only hazel,girl]
##     [--parts sheets,game,near,faces,hands]
## --set models (the default) takes each model once, in its own colours; people takes everyone the story names and every
## passer-by, as the game dresses them; things takes each model once more for everything it offers to choose from
## (PeoplePaint.CHOICES). Writes into <dir>:
##   <set>-small.png    outline and colour, as small as they are, and four times bigger below
##   <set>-large.png    colour from the front, from three quarters and from behind, with the outline
##   <set>-game-N.png   eight at a time in the look test's light, as far away as somebody you walk up to
##   <set>-near-N.png   the same, twice as big
##   <set>-faces-N.png  heads and shoulders of four, from the front and turned away from the sun
##   <set>-hands-N.png  waists and hands of four, the same way
##   <set>-pairs.txt    whose outlines are nearly the same (share of the two they have in common), each one's
##                      height, how many heads tall they are, and their triangles
## Every picture stands to one scale, so a tall person is taller here too.

const FOLK: String = "res://assets/story/folk/"
const HERO: String = "res://assets/story/tamer/tamer.glb"
const MODELS: Array[String] = ["girl", "bob_girl", "puffs_girl", "waves_girl", "braids_girl", "boy", "curls_boy", "crop_boy", "curtains_boy", "cap_boy",
		"bun_lady", "short_lady", "wave_lady", "beard_man", "neat_man", "snow_grandpa", "knit_grandpa", "bun_granny", "curl_granny",
		"hazel", "marlo", "bram", "wren", "sol", "healer", "benny"]
## The small picture's height, and what of the world it shows (m): a grown man fills nine tenths of it.
const THUMB: int = 64
const FRAME: float = 2.1
const DRAWN: int = 512
## Turns of the model for the large sheet (degrees; 0 is the front).
const TURNS: Array[float] = [0.0, 40.0, 180.0]
## Two outlines that share this much are hard to tell apart; the very same model shares all of it.
const ALIKE: float = 0.86
## And colours this near (the mean way between two small pictures where both have paint, 0 to 1) make them the same person.
const SAME_COLOURS: float = 0.17
const PER_ROW: int = 13
const IN_A_LINE: int = 8
const INK := Color(0.09, 0.1, 0.13)
const PAPER := Color(0.93, 0.92, 0.89)

var _out: String
var _set: String
## [name, how to make them] of everybody asked for.
var _cast: Array[Array] = []


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	_out = _arg("--out-dir", "")
	_set = _arg("--set", "models")
	if _out.is_empty() or not _set in ["models", "people", "things"]:
		push_error("cast_look: give -- --out-dir <dir> [--set models|people|things] [--only a,b] [--parts sheets,game,near]")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(_out)
	var only: PackedStringArray = _arg("--only", "").split(",", false)
	var maker := StoryLife.new()
	maker.book = StoryBook.shared()
	_gather(maker, only)
	var parts: PackedStringArray = _arg("--parts", "sheets,game").split(",")
	if "sheets" in parts:
		await _sheets()
	if "game" in parts:
		await _in_the_game("game", 7.2, 1.25, 60.0)
	if "near" in parts:
		await _in_the_game("near", 6.4, 0.86, 36.0)
	if "faces" in parts:
		await _close("faces", 0.02, 0.62)
	if "hands" in parts:
		await _close("hands", -0.62, 0.95)
	maker.free()
	quit(0)


func _gather(maker: StoryLife, only: PackedStringArray) -> void:
	if _set != "things":
		_add("hero", _model.bind(HERO), only)
	if _set == "models":
		for one: String in MODELS:
			_add(one, _model.bind(FOLK + one + ".glb"), only)
		return
	if _set == "things":
		for one: String in MODELS:
			if not only.is_empty() and not one in only:
				continue
			var figure: Node3D = _model(FOLK + one + ".glb")
			var own: Mesh = PeoplePaint.meshes_of(figure)[0].get_meta(PeoplePaint.OWN_MESH)
			for thing: String in PeoplePaint.offers(own):
				if not thing.ends_with("_a"):
					_add(one + " " + thing, _model.bind(FOLK + one + ".glb", [thing]), [])
			figure.free()
		return
	for one: String in PeopleLooks.LEADERS + [PeopleLooks.HEALER, PeopleLooks.BENNY]:
		_add(one, _model.bind(FOLK + one + ".glb"), only)
	var all: Dictionary[String, Array] = TalkFace.everyone()
	var seen: Array[String] = []  # One person may have two names, before and after they take their hood off.
	for id: String in all:
		var data: Dictionary = all[id][1]
		var looks: String = str(data.get("as", id))
		if looks in seen:
			continue
		if str(data.get("where", "")) == "counter:gym" or id == PeopleLooks.HEALER or str(data.get("model", "")).begins_with(StoryFigure.TITAN):
			continue
		if id == "professor":
			continue  # Only in the opening, whose film draws them.
		seen.append(looks)
		_add(id, _person.bind(maker, str(all[id][0]), data), only)
	for place: String in TownFolk.PAIRS:
		for i: int in TownFolk.PAIRS[place].size():
			for k: int in 2:
				var id: String = "%s%s_%d%s" % [TownFolk.ID, place, i, "ab"[k]]
				if id in seen:
					continue
				_add("%s %d%s" % [place.left(6), i, "ab"[k]], _person.bind(maker, id, {"area": place, "tint": "#" + str(TownFolk.PAIRS[place][i][2 + k][5])}), only)


func _add(who: String, make: Callable, only: PackedStringArray) -> void:
	if only.is_empty() or who in only:
		_cast.append([who, make])


func _model(path: String, wears: Array = []) -> Node3D:
	var made := (load(path) as PackedScene).instantiate() as Node3D
	LookToon.apply(made)
	PeoplePaint.dress(made, {PeoplePaint.WEARS: wears})
	return made


func _person(maker: StoryLife, id: String, data: Dictionary) -> Node3D:
	var figure: StoryFigure = maker.make_figure(id, data)
	if data.has("bottom"):
		GymOutfit.wear(figure.model, Color.html(str(data["tint"])), Color.html(str(data["bottom"])))
	figure.mark.visible = false
	if figure.life != null:
		figure.life.set_process(false)
	return figure


## Stands still at the start of the idle.
func _hold(figure: Node3D) -> void:
	for node: Node in figure.find_children("*", "AnimationPlayer", true, false):
		var player := node as AnimationPlayer
		if player.has_animation(&"idle"):
			player.play(&"idle")
			player.seek(0.0, true)
			player.pause()


# ---------------------------------------------------------------- the sheets

func _sheets() -> void:
	var view: SubViewport = MenuIcon.make_view(DRAWN)
	MenuIcon.add_fill(view)
	(view.get_node("Sun") as DirectionalLight3D).light_energy = 1.0
	(view.get_node("Rim") as DirectionalLight3D).light_energy = 0.5
	(view.get_node("Fill") as DirectionalLight3D).light_energy = 0.2
	root.add_child(view)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = FRAME
	camera.position = Vector3(0.0, FRAME / 2.0 - 0.06, 5.0)
	view.add_child(camera)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var names: Array[String] = []
	var shots: Array[Array] = []
	var masks: Array[PackedByteArray] = []
	var paints: Array[Image] = []
	var heads: PackedStringArray = []
	for one: Array in _cast:
		var figure: Node3D = (one[1] as Callable).call()
		view.add_child(figure)
		_hold(figure)
		var turned: Array[Image] = []
		for turn: float in TURNS:
			figure.rotation_degrees.y = 180.0 + turn
			for n: int in 2:
				await process_frame
			await RenderingServer.frame_post_draw
			var picture: Image = view.get_texture().get_image()
			picture.convert(Image.FORMAT_RGBA8)
			turned.append(picture)
		names.append(one[0])
		shots.append(turned)
		var small: Image = _smaller(turned[0], THUMB)
		masks.append(_mask(small))
		paints.append(small)
		heads.append("%-14s %.2f m  %.1f heads tall  %d triangles, %d from afar" % ([one[0]] + _tall(figure) + _triangles(figure)))
		figure.free()
	view.free()
	var thumbs: Array[Array] = []
	for turned: Array in shots:
		var small: Image = _smaller(turned[0], THUMB)
		thumbs.append([_outline(small), _on(small, PAPER)])
	await _sheet(names, thumbs, THUMB, 4, "small")
	var large: Array[Array] = []
	for turned: Array in shots:
		var row: Array[Image] = [_outline(_smaller(turned[0], 256))]
		for picture: Image in turned:
			row.append(_on(_smaller(picture, 256), PAPER))
		large.append(row)
	await _sheet(names, large, 256, 1, "large")
	var pairs: Array[Array] = []
	for a: int in names.size():
		for b: int in range(a + 1, names.size()):
			var share: float = _in_common(masks[a], masks[b])
			if share >= ALIKE:
				pairs.append([share, names[a], names[b], _colours_apart(paints[a], paints[b])])
	pairs.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	var text: String = "Outlines %d px high that share %d %% or more:\n" % [THUMB, roundi(ALIKE * 100.0)]
	var twins: int = 0
	for pair: Array in pairs:
		var same: bool = pair[3] < SAME_COLOURS
		twins += 1 if same else 0
		text += "%3d %%  %s / %s, colours %.2f apart%s\n" % [roundi(pair[0] * 100.0), pair[1], pair[2], pair[3], "  <- NOT TO BE TOLD APART" if same else ""]
	text += "\n" + "\n".join(heads) + "\n"
	var file := FileAccess.open(_out.path_join(_set + "-pairs.txt"), FileAccess.WRITE)
	file.store_string(text)
	print("cast_look: %d people, %d pairs with nearly one outline, %d of them in nearly the same colours" % [names.size(), pairs.size(), twins])


func _smaller(picture: Image, high: int) -> Image:
	var out := picture.duplicate() as Image
	out.resize(high, high, Image.INTERPOLATE_LANCZOS if high > THUMB else Image.INTERPOLATE_TRILINEAR)
	return out


func _mask(picture: Image) -> PackedByteArray:
	var out := PackedByteArray()
	for y: int in picture.get_height():
		for x: int in picture.get_width():
			out.append(1 if picture.get_pixel(x, y).a > 0.5 else 0)
	return out


func _outline(picture: Image) -> Image:
	var out := Image.create_empty(picture.get_width(), picture.get_height(), false, Image.FORMAT_RGBA8)
	for y: int in picture.get_height():
		for x: int in picture.get_width():
			out.set_pixel(x, y, PAPER.lerp(INK, clampf(picture.get_pixel(x, y).a, 0.0, 1.0)))
	return out


func _on(picture: Image, paper: Color) -> Image:
	var out := Image.create_empty(picture.get_width(), picture.get_height(), false, Image.FORMAT_RGBA8)
	out.fill(paper)
	out.blend_rect(picture, Rect2i(Vector2i.ZERO, picture.get_size()), Vector2i.ZERO)
	return out


## What two outlines have in common over what either covers, at the shift where they lie best on each other.
func _in_common(a: PackedByteArray, b: PackedByteArray) -> float:
	var best: float = 0.0
	for up: int in range(-2, 3):
		for side: int in range(-2, 3):
			var both: int = 0
			var either: int = 0
			for y: int in range(2, THUMB - 2):
				for x: int in range(8, THUMB - 8):
					var one: int = a[y * THUMB + x]
					var other: int = b[(y + up) * THUMB + x + side]
					both += one & other
					either += one | other
			best = maxf(best, float(both) / maxf(either, 1.0))
	return best


## How far apart two small pictures' colours lie on average, where both have paint.
func _colours_apart(a: Image, b: Image) -> float:
	var sum: float = 0.0
	var count: int = 0
	for y: int in THUMB:
		for x: int in THUMB:
			var one: Color = a.get_pixel(x, y)
			var other: Color = b.get_pixel(x, y)
			if one.a > 0.5 and other.a > 0.5:
				sum += Vector3(one.r - other.r, one.g - other.g, one.b - other.b).length() / sqrt(3.0)
				count += 1
	return sum / maxi(count, 1)


## [height with the hair (m), how many times the head (chin to the top of the hair) goes into it].
func _tall(figure: Node3D) -> Array:
	var top: float = 0.0
	for mesh_node: Node in figure.find_children("*", "MeshInstance3D", true, false):
		var one := mesh_node as MeshInstance3D
		top = maxf(top, (one.global_transform * one.get_aabb()).end.y)
	var bones := figure.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	var at: int = bones.find_bone("head")
	# The head's bone starts at the top of the neck, a little over the chin.
	var chin: float = (bones.global_transform * bones.get_bone_global_rest(at)).origin.y
	return [top, top / maxf(top - chin, 0.01)]


## [close by, at the simplest level of detail] of the drawn body, without its shadow's copy.
func _triangles(figure: Node3D) -> Array:
	var near: int = 0
	var far: int = 0
	for node: Node in figure.find_children("*", "MeshInstance3D", true, false):
		var one := node as MeshInstance3D
		if one.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY or not one.mesh is ArrayMesh:
			continue
		for surface: int in one.mesh.get_surface_count():
			var most: int = (one.mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			var fewest: int = most
			var lods: Dictionary = PeoplePaint._lods(one.mesh)
			for edge: float in lods:
				fewest = mini(fewest, (lods[edge] as PackedInt32Array).size() / 3)
			near += most
			far += fewest
	return [near, far]


## One cell for each person: the pictures of `rows` beside or below each other, their name under them.
func _sheet(names: Array[String], rows: Array[Array], high: int, bigger: int, what: String) -> void:
	var across: int = rows[0].size()
	var wide: int = high * 3 / 5  # Nobody is wider than this, arms and all.
	var cell := Vector2i((wide * (across if bigger == 1 else 1)) * bigger, high * (across * bigger if bigger > 1 else 1) + (high if bigger > 1 else 0) + 26)
	if bigger > 1:
		cell.x = maxi(cell.x, wide * across)
	var line: int = mini(PER_ROW, names.size()) if bigger > 1 else 3
	var size := Vector2i(cell.x * line, cell.y * ceili(names.size() / float(line)))
	var paper := Image.create_empty(size.x, size.y, false, Image.FORMAT_RGBA8)
	paper.fill(PAPER)
	for i: int in names.size():
		var at := Vector2i(i % line * cell.x, i / line * cell.y)
		for k: int in across:
			var picture: Image = rows[i][k]
			if bigger == 1:
				paper.blit_rect(picture, Rect2i((high - wide) / 2, 0, wide, high), at + Vector2i(k * wide, 0))
				continue
			# As small as it is, then so much bigger, without smoothing.
			paper.blend_rect(picture, Rect2i((high - wide) / 2, 0, wide, high), at + Vector2i(cell.x / 2 - (1 - k) * wide, 0))
			var big := picture.duplicate() as Image
			big.resize(high * bigger, high * bigger, Image.INTERPOLATE_NEAREST)
			var cut: int = (high * bigger - cell.x) / 2
			paper.blit_rect(big, Rect2i(cut, 0, cell.x, high * bigger), at + Vector2i(0, high + k * high * bigger))
	var view := SubViewport.new()
	view.size = size
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var shown := TextureRect.new()
	shown.texture = ImageTexture.create_from_image(paper)
	view.add_child(shown)
	for i: int in names.size():
		var label := Label.new()
		label.text = names[i]
		label.add_theme_font_size_override("font_size", 17)
		label.add_theme_color_override("font_color", INK)
		label.add_theme_constant_override("outline_size", 0)
		label.add_theme_constant_override("shadow_offset_y", 0)
		label.position = Vector2(i % line * cell.x, (i / line + 1) * cell.y - 26)
		label.size = Vector2(cell.x, 24)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		view.add_child(label)
	for n: int in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(_out.path_join("%s-%s.png" % [_set, what]))
	view.free()


# ---------------------------------------------------------------- as the game shows them

## Four people from the front, below them the same four turned away from the sun, each in a square of `high` m that
## starts `over` m from the head's bone.
func _close(what: String, over: float, high: float) -> void:
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = high * 2.0
	world.add_child(camera)
	camera.position = Vector3(0.0, 20.0, 6.0)
	camera.make_current()
	var full: Vector2i = root.size
	var wide: float = full.x / float(full.y) * high * 2.0
	for from: int in range(0, _cast.size(), 4):
		var some: Array[Node3D] = []
		for one: Array in _cast.slice(from, from + 4):
			var figure: Node3D = (one[1] as Callable).call()
			world.add_child(figure)
			var bones := figure.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
			var head: float = (bones.global_transform * bones.get_bone_global_rest(bones.find_bone("head"))).origin.y
			figure.position = Vector3((some.size() - 1.5) * wide / 4.0, 20.0 - head - over - high * 0.3, 0.0)
			_hold(figure)
			some.append(figure)
		var both := Image.create_empty(full.x, full.y, false, Image.FORMAT_RGB8)
		for k: int in 2:
			for figure: Node3D in some:
				figure.rotation_degrees.y = 180.0 + 48.0 * k
			for n: int in 6:
				await process_frame
			await RenderingServer.frame_post_draw
			var taken: Image = root.get_texture().get_image()
			taken.convert(Image.FORMAT_RGB8)
			both.blit_rect(taken, Rect2i(0, full.y / 4, full.x, full.y / 2), Vector2i(0, k * full.y / 2))
		both.save_png(_out.path_join("%s-%s-%d.png" % [_set, what, from / 4 + 1]))
		for one: Node3D in some:
			one.free()
	world.free()


func _in_the_game(what: String, far: float, apart: float, fov: float) -> void:
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	world.add_child(LookGround.make())
	# The soft patches under the feet, as GroundMarks lays them in the game.
	var marks := Node3D.new()
	world.add_child(marks)
	marks.add_child(SoftPatches.new())
	var camera := Camera3D.new()
	camera.fov = fov
	world.add_child(camera)
	# The camera looks over the hero's shoulder (ShoulderRig, framing "c").
	camera.look_at_from_position(Vector3(0.0, 2.2, far), Vector3(0.0, 0.95, 0.0))
	camera.make_current()
	for from: int in range(0, _cast.size(), IN_A_LINE):
		var some: Array[Node3D] = []
		var here: Array = _cast.slice(from, from + IN_A_LINE)
		for i: int in here.size():
			var figure: Node3D = (here[i][1] as Callable).call()
			world.add_child(figure)
			figure.position.x = (i - (here.size() - 1) / 2.0) * apart
			figure.rotation_degrees.y = 180.0
			if not figure is StoryFigure:
				SoftPatches.put_under(figure, SoftPatches.PERSON)
			_hold(figure)
			var label := Label3D.new()
			label.text = here[i][0]
			label.font_size = 40
			label.pixel_size = 0.0035
			label.outline_size = 10
			label.position = Vector3(figure.position.x, 0.1, 0.85)
			world.add_child(label)
			some.append(figure)
			some.append(label)
		for n: int in 8:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(_out.path_join("%s-%s-%d.png" % [_set, what, from / IN_A_LINE + 1]))
		for one: Node3D in some:
			one.free()
	world.free()
