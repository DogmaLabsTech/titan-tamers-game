extends GameTest
## The menu's scene: its layers rendered in Blender (sky, clouds, city, hill, the tamer and titan, leaves)
## move at different depths; the small loops run (clouds drift, city lights twinkle, grass and
## leaves sway, the tamer and titan breathe, birds now and then, sparkles); and on both screen
## sizes the tamer and titan are never covered by the logo or a card.

const LAYERS: PackedStringArray = ["Sky", "City", "Hill", "Heroes", "LeavesTop", "LeavesBottom"]
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## The size the scene's layers are rendered at (scripts/menu/blender/build_menu_scene.py).
const PAINTING := Vector2(1920.0, 1080.0)

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	menu().skip_intro()
	await wait_frames(2)
	the_layers_are_menu_pictures()
	the_shaders_draw_the_pictures_as_they_are()
	the_mode_pictures_shrink_smoothly()
	await the_zoom_centres_on_the_tamer_and_titan()
	await far_layers_drift_less_than_near_ones()
	await the_loops_run()
	await birds_fly_now_and_then()
	for size: Vector2i in SIZES:
		await nothing_covers_the_tamer_and_titan(size)
	root.size = BASE_SIZE
	await wait_frames(4)


func menu() -> MainMenu:
	return current_scene as MainMenu


func layer(layer_name: String) -> Control:
	return menu().get_node("Scene/" + layer_name) as Control


func the_layers_are_menu_pictures() -> void:
	for layer_name: String in LAYERS:
		var rect: TextureRect = layer(layer_name) as TextureRect
		check(rect != null and rect.texture != null and rect.texture.resource_path.begins_with("res://assets/menu/"),
				"%s is a picture from assets/menu" % layer_name)
		# Its place in the painting has the picture's own shape (a stale place would stretch it).
		var place: Rect2 = rect.get_meta("art_rect")
		var place_shape: float = place.size.x * MainMenu.ART_ASPECT / place.size.y
		var picture_shape: float = float(rect.texture.get_width()) / rect.texture.get_height()
		check(absf(place_shape / picture_shape - 1.0) < 0.02,
				"%s sits in a place shaped like its picture (%.3f vs %.3f)" % [layer_name, place_shape, picture_shape])
		# The layers are cut from a 1920x1080 render: a place copied stale from another render (a
		# moved camera or model) would not match its picture's size.
		if layer_name != "Sky":
			var expected: Vector2 = place.size * PAINTING
			var got := Vector2(rect.texture.get_width(), rect.texture.get_height())
			check(absf(got.x - expected.x) <= 1.5 and absf(got.y - expected.y) <= 1.5,
					"%s's place is its picture's size in the 1920x1080 render (%s vs %s)" % [layer_name, got, expected])
	var clouds: Control = menu().get_node("Scene/Clouds") as Control
	check(clouds.get_child_count() >= 2, "there are clouds in the sky (got %d)" % clouds.get_child_count())
	var order: Array[int] = []
	for layer_name: String in LAYERS:
		order.append(layer(layer_name).get_index())
	var sorted: Array[int] = order.duplicate()
	sorted.sort()
	check(order == sorted, "the layers are drawn back to front: sky, city, hill, tamer and titan, leaves")


## In a canvas shader's fragment(), COLOR already holds the picture times the node's colour (Godot
## 4). A shader that multiplies the picture by COLOR again draws it darker than it was rendered (each
## colour squared), so the scene would not look like its pictures.
func the_shaders_draw_the_pictures_as_they_are() -> void:
	check(reads_the_picture_twice("void fragment() { vec4 c = texture(TEXTURE, UV) * COLOR; }"), "the guard sees picture * COLOR")
	check(reads_the_picture_twice("void fragment() { COLOR = COLOR * texture(TEXTURE, UV); }"), "the guard sees COLOR * picture")
	check(reads_the_picture_twice("void fragment() { COLOR.rgb *= texture(TEXTURE, UV).rgb; }"), "the guard sees COLOR *= picture")
	check(reads_the_picture_twice("void fragment() { vec4 t = texture(TEXTURE, UV); COLOR = t * COLOR; }"), "the guard sees the picture kept in a variable")
	check(not reads_the_picture_twice("void fragment() { COLOR = texture(TEXTURE, at) * tint; }"), "the guard lets a plain tint through")
	check(not reads_the_picture_twice("void fragment() { if (a) { b = 1.0; } COLOR = texture(TEXTURE, at) * tint; }"),
			"the guard lets a plain tint through after a block")
	var shaders: Dictionary[String, Shader] = {}
	for layer_name: String in ["City", "Hill", "LeavesTop", "LeavesBottom"]:
		var m: ShaderMaterial = layer(layer_name).material as ShaderMaterial
		shaders[m.shader.resource_path] = m.shader
	for card: Button in menu().tiles():
		var face: ShaderMaterial = card.get_node("Face").material as ShaderMaterial
		shaders[face.shader.resource_path] = face.shader
	check(shaders.size() == 3, "the twinkle, sway and card shaders are all looked at (got %s)" % [shaders.keys()])
	for path: String in shaders:
		check(not reads_the_picture_twice(shaders[path].code), "%s does not multiply the picture by itself" % path.get_file())


## Whether a shader statement reads the picture (texture(TEXTURE, ...), or a variable that was set
## from it) and uses COLOR in the same statement, other than as the plain target of an assignment
## (`COLOR = ...`).
func reads_the_picture_twice(code: String) -> bool:
	var reads := RegEx.create_from_string("texture\\s*\\(\\s*TEXTURE\\b")
	var kept := RegEx.create_from_string("^\\s*(?:\\w+\\s+)?(\\w+)\\s*=[^=]")
	var target := RegEx.create_from_string("^\\s*COLOR(\\.\\w+)?\\s*=(?!=)")
	var uses := RegEx.create_from_string("\\bCOLOR\\b")
	var holders: PackedStringArray = []
	for statement: String in code.split(";"):
		# Only the code after the last brace: a block's opening or closing brace starts a new statement too.
		var body: String = statement.get_slice("{", statement.get_slice_count("{") - 1)
		body = body.get_slice("}", body.get_slice_count("}") - 1)
		var reads_picture: bool = reads.search(body) != null
		for holder: String in holders:
			if RegEx.create_from_string("\\b%s\\b" % holder).search(body) != null:
				reads_picture = true
		if not reads_picture:
			continue
		var set_from_picture: RegExMatch = kept.search(body)
		if set_from_picture != null and set_from_picture.get_string(1) != "COLOR":
			holders.append(set_from_picture.get_string(1))
		var found: RegExMatch = target.search(body)
		if found != null:
			body = body.substr(found.get_end())
		if uses.search(body) != null:
			return true
	return false


## The mode pictures are drawn at about half size or less on the grey cards: they have mipmaps and
## the picture is drawn with them, so they do not shimmer as the row slides.
func the_mode_pictures_shrink_smoothly() -> void:
	for card: Button in menu().tiles():
		var picture: TextureRect = card.get_node("Face/Picture") as TextureRect
		check(picture.texture.get_image().has_mipmaps(), "%s's picture has mipmaps" % card.name)
		check(picture.texture_filter == CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS, "%s's picture is drawn with its mipmaps" % card.name)


## The scene's slow drift moves near layers more than far ones (the depth).
func far_layers_drift_less_than_near_ones() -> void:
	var moved: Dictionary[String, float] = {}
	var start: Dictionary[String, Vector2] = {}
	menu()._time = 0.0
	await wait_frames(1)
	for layer_name: String in LAYERS:
		start[layer_name] = layer(layer_name).position
	# Far along the drift (a quarter of its slow swing), without waiting for it.
	menu()._time = PI / 2.0 / MainMenu.DRIFT_SPEED
	await wait_frames(1)
	for layer_name: String in LAYERS:
		moved[layer_name] = layer(layer_name).position.distance_to(start[layer_name])
	check(moved["Sky"] > 0.5, "the sky drifts a little (%.1f px)" % moved["Sky"])
	check(moved["Sky"] < moved["City"] and moved["City"] < moved["Hill"], "the city drifts more than the sky, the hill more than the city (%s)" % moved)
	check(moved["Hill"] < moved["LeavesTop"], "the leaves in front drift most (%s)" % moved)
	check(moved["LeavesTop"] < 60.0, "the drift stays small (%.1f px)" % moved["LeavesTop"])


func the_loops_run() -> void:
	var cloud: Control = menu().get_node("Scene/Clouds").get_child(0) as Control
	var cloud_x: float = cloud.position.x
	var heroes: Control = layer("Heroes")
	var smallest: float = INF
	var biggest: float = -INF
	var until: int = Time.get_ticks_msec() + 2500
	while Time.get_ticks_msec() < until:
		await process_frame
		smallest = minf(smallest, heroes.scale.y)
		biggest = maxf(biggest, heroes.scale.y)
	check(cloud.position.x > cloud_x + 1.0, "a cloud drifts right (%.1f to %.1f)" % [cloud_x, cloud.position.x])
	check(biggest - smallest > MainMenu.BREATH * 0.5, "the tamer and titan breathe (height %.4f to %.4f)" % [smallest, biggest])
	check(biggest - 1.0 < 0.02 and 1.0 - smallest < 0.02, "and only a little")
	var city: CanvasItem = layer("City")
	check(city.material is ShaderMaterial and (city.material as ShaderMaterial).shader.resource_path.ends_with("twinkle.gdshader"), "the city's lights twinkle")
	for layer_name: String in ["Hill", "LeavesTop", "LeavesBottom"]:
		var m: ShaderMaterial = layer(layer_name).material as ShaderMaterial
		check(m != null and m.shader.resource_path.ends_with("sway.gdshader") and float(m.get_shader_parameter("amount")) > 0.0, "%s sways in the wind" % layer_name)
	var sparkles: CPUParticles2D = heroes.get_node("Sparkles") as CPUParticles2D
	check(sparkles.emitting and sparkles.amount <= 16, "a few sparkles rise round the tamer and titan")
	check(sparkles.local_coords, "the sparkles move with the tamer and titan (the opening's rise, the drift)")


## Birds come by themselves now and then, cross the sky and go.
func birds_fly_now_and_then() -> void:
	var birds: Node2D = menu().get_node("Scene/Birds") as Node2D
	menu()._next_birds = 0.05
	await create_timer(0.2).timeout
	check(birds.visible, "birds come by on their own")
	var x: float = birds.position.x
	await create_timer(1.0).timeout
	check(birds.position.x > x + 10.0, "they fly across the sky (%.0f to %.0f)" % [x, birds.position.x])
	check(birds.position.y < menu().heroes_rect().position.y + menu().heroes_rect().size.y * 0.3, "they fly high, in the sky")
	check(menu()._next_birds > MainMenu.BIRDS_TIME, "the next birds wait at least the crossing's time")
	menu()._birds_left = 0.01
	await wait_frames(3)
	check(not birds.visible, "after crossing, they are gone")


## How many of the tamer's and titan's painted pixels (sampled every 3 px) lie inside `area`.
func hero_pixels_in(area: Rect2, image: Image) -> int:
	var heroes: TextureRect = layer("Heroes") as TextureRect
	var shown: Rect2 = menu().heroes_rect()
	var overlap: Rect2 = shown.intersection(area)
	if overlap.size.x <= 0.0 or overlap.size.y <= 0.0:
		return 0
	var count: int = 0
	var y: float = overlap.position.y
	while y < overlap.end.y:
		var x: float = overlap.position.x
		while x < overlap.end.x:
			var uv: Vector2 = (Vector2(x, y) - shown.position) / shown.size
			var px := Vector2i(clampi(int(uv.x * image.get_width()), 0, image.get_width() - 1), clampi(int(uv.y * image.get_height()), 0, image.get_height() - 1))
			if image.get_pixelv(px).a > 0.3:
				count += 1
			x += 3.0
		y += 3.0
	if heroes.texture == null:
		return -1
	return count


## On this screen size, through the slow drift and with the front card grown by the highlight,
## no painted pixel of the tamer or titan is under the logo or any card. They are fully on screen.
func nothing_covers_the_tamer_and_titan(size: Vector2i) -> void:
	root.size = size
	await wait_frames(4)
	await press_key(KEY_UP)  # keyboard: the front card wears the ring and grows
	await create_timer(0.3).timeout
	var image: Image = (layer("Heroes") as TextureRect).texture.get_image()
	if image.is_compressed():
		image.decompress()
	var title: Control = menu().find_child("Title", true, false) as Control
	var worst: int = 0
	var worst_what: String = ""
	for step: int in 8:
		menu()._time = step * (TAU / MainMenu.DRIFT_SPEED) / 8.0
		await wait_frames(1)
		var covers: Array[Control] = [title]
		for card: Button in menu().tiles():
			covers.append(card)
		for cover: Control in covers:
			var xform: Transform2D = cover.get_global_transform()
			var area := Rect2(xform.origin, cover.size * xform.get_scale())
			var hit: int = hero_pixels_in(area, image)
			if hit > worst:
				worst = hit
				worst_what = "%s at drift step %d" % [cover.name, step]
		check(root.get_visible_rect().encloses(menu().heroes_rect().grow(-8.0)), "%s: the tamer and titan are on screen (step %d)" % [size, step])
	check(worst == 0, "%s: nothing covers the tamer and titan (worst: %d samples under %s)" % [size, worst, worst_what])
	await tap(title)
	await wait_frames(2)


## The intro's glide and the open moment zoom round the tamer and titan where they stand at rest,
## also during the opening (when they are still lowered below the screen).
func the_zoom_centres_on_the_tamer_and_titan() -> void:
	menu().play_intro(true)
	await create_timer(0.3).timeout
	check(menu().is_opening_playing() and menu().scene_zoom() > 1.01, "the opening plays, the scene drawn bigger")
	var pivot: Vector2 = (menu().get_node("Scene") as Control).pivot_offset
	var art: Rect2 = MainMenu.art_rect(menu().size)
	var at_rest: Rect2 = layer("Heroes").get_meta("art_rect")
	var rest := Rect2(art.position + at_rest.position * art.size, at_rest.size * art.size)
	check(rest.grow(-20.0).has_point(pivot), "the zoom centres on where the tamer and titan stand at rest (pivot %s, they stand in %s)" % [pivot, rest])
	menu().skip_intro()
	await wait_frames(2)
