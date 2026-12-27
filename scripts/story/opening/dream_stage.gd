class_name DreamStage
extends Control
## The dream in the game's own 3D: yesterday's graduation in Hearthfield's square, seen by the hero from among the
## class (so the hero is never in the picture). A world of its own in a view over the whole screen, as a fight's is: the
## square (FightStage), the platform and the arch with the five crests (assets/story/opening/graduation.glb),
## the professor, four young tamers in caps and the titans each part is about.
## show_shot() puts up one of SHOTS and time runs on from 0; everything is a function of the shot and its time, so
## pictures and tests can jump (`time`). The professor's looks are PeopleLooks.LOOKS["professor"], the name is in
## data/story/opening.json.

const PROFESSOR: String = "professor"
const SET: String = "res://assets/story/opening/graduation.glb"
const CAP: String = "res://assets/story/opening/gradcap.glb"
## The platform's middle, the professor on it, and the class (x, z) before it.
const SET_AT: Vector3 = Vector3(0.0, 0.03, -2.0)
const PROFESSOR_AT: Vector3 = Vector3(0.0, 0.345, -1.55)
const CLASS_AT: Array[Vector2] = [Vector2(-1.95, 1.5), Vector2(-0.85, 2.0), Vector2(0.9, 1.9), Vector2(2.0, 1.45)]
## The crests on the arch (build_opening.py: ARCH_R, ARCH_UP, ARCH_Z), and the arch's top, where the star comes down.
const ARCH: Vector3 = Vector3(0.0, 1.75, -0.93)
const ARCH_RADIUS: float = 1.85
const STAR_FROM: Vector3 = Vector3(-5.5, 9.0, -9.0)
const STAR_FALLS: float = 1.5
## The star and its tail: how many lights, and how far apart in time (s).
const TRAIL: int = 11
const TRAIL_STEP: float = 0.035
## Shot: [eye, look at] at its start and once `over` seconds have gone by, its lens (degrees), whether the class is in
## it, whether the professor is out of it (their head would be cut off: `alone`), and its titans: [id, x, z, turn (degrees, 0 to the camera), height (m)].
const SHOTS: Dictionary[String, Dictionary] = {
	"square": {"from": [Vector3(0.0, 1.55, 5.2), Vector3(0.0, 1.75, -2.0)], "to": [Vector3(0.0, 1.5, 4.3), Vector3(0.0, 1.75, -2.0)],
		"over": 9.0, "fov": 44.0, "class": true, "titans": []},
	"star": {"from": [Vector3(-0.3, 1.2, 3.4), Vector3(1.2, 4.7, -4.0)], "to": [Vector3(0.0, 1.3, 3.2), Vector3(0.0, 2.75, -3.0)],
		"over": 1.7, "fov": 50.0, "class": false, "titans": []},
	"crests": {"from": [Vector3(-1.5, 1.7, 1.7), Vector3(-0.7, 2.6, -3.0)], "to": [Vector3(1.5, 1.7, 1.7), Vector3(0.7, 2.6, -3.0)],
		"over": 8.0, "fov": 44.0, "class": false, "titans": []},
	"friends": {"from": [Vector3(0.5, 1.7, 5.0), Vector3(0.0, 0.35, 0.0)], "to": [Vector3(-0.3, 1.6, 4.6), Vector3(0.0, 0.35, 0.0)],
		"over": 8.0, "fov": 40.0, "class": false,
		"titans": [["cinderpup", -1.45, 0.75, 22.0, 0.85], ["driplet", 0.05, 1.15, 0.0, 0.8], ["vinelet", 1.5, 0.7, -22.0, 0.85]]},
	"tired": {"from": [Vector3(-0.9, 1.6, 5.2), Vector3(0.0, 0.05, 0.6)], "to": [Vector3(0.2, 1.45, 4.7), Vector3(0.15, 0.1, 0.6)],
		"over": 7.0, "fov": 38.0, "class": false, "alone": true, "titans": [["cinderpup", -1.35, 0.95, 72.0, 0.85], ["zaplet", 1.35, 0.6, -60.0, 0.9]]},
	"catch": {"from": [Vector3(0.0, 1.5, 5.2), Vector3(0.35, 0.2, 0.6)], "to": [Vector3(0.35, 1.35, 4.5), Vector3(0.85, 0.15, 0.6)],
		"over": 3.5, "fov": 38.0, "class": false, "alone": true, "titans": [["zaplet", 1.35, 0.6, -40.0, 0.9]]},
	"types_a": {"from": [Vector3(0.0, 1.7, 5.7), Vector3(0.0, 0.25, 0.9)], "to": [Vector3(0.0, 1.65, 5.4), Vector3(0.0, 0.25, 0.9)],
		"over": 6.0, "fov": 40.0, "class": false, "alone": true, "chain": ["water", "fire", "nature"],
		"titans": [["driplet", -1.7, 0.9, 30.0, 0.95], ["cinderpup", 0.0, 0.9, 0.0, 0.95], ["vinelet", 1.7, 0.9, -30.0, 0.95]]},
	"types_b": {"from": [Vector3(0.0, 1.7, 5.7), Vector3(0.0, 0.25, 0.9)], "to": [Vector3(0.0, 1.65, 5.4), Vector3(0.0, 0.25, 0.9)],
		"over": 6.0, "fov": 40.0, "class": false, "alone": true, "chain": ["nature", "storm", "water"],
		"titans": [["vinelet", -1.7, 0.9, 30.0, 0.95], ["zaplet", 0.0, 0.9, 0.0, 0.95], ["driplet", 1.7, 0.9, -30.0, 0.95]]},
	"goal": {"from": [Vector3(0.9, 1.35, 3.3), Vector3(0.0, 1.95, -2.4)], "to": [Vector3(0.0, 1.3, 2.7), Vector3(0.0, 2.05, -2.4)],
		"over": 8.0, "fov": 48.0, "class": false, "titans": []},
	"sleep": {"from": [Vector3(0.35, 1.8, 1.5), Vector3(0.0, 1.78, -1.55)], "to": [Vector3(0.05, 1.86, 0.35), Vector3(0.0, 1.86, -1.55)],
		"over": 5.0, "fov": 34.0, "class": false, "titans": []},
}
## When the ball leaves in "catch" (s).
const THROW_AT: float = 0.7

## Three titans or a whole class at once: each drawn a little less finely than up close, and their shadows, which come
## from a copy that draws only them, much less so: [themselves, their shadow] (GeometryInstance3D.lod_bias).
const TITAN_LOD: Array[float] = [0.7, 0.08]
const PERSON_LOD: Array[float] = [0.35, 0.08]

var shot: String = ""
## Seconds since the shot began.
var time: float = 0.0
var camera: Camera3D
var professor: StoryFigure
var young: Array[StoryFigure] = []
var ball: BallThrow
var view: SubViewport
var chain: HBoxContainer
var _stage: Node3D
var _titans: Dictionary[String, TitanFigure] = {}
var _crests: Array[Node3D] = []
var _halos: Array[MeshInstance3D] = []
## The falling star, and the lights of its tail.
var _star: Array[MeshInstance3D] = []
var _acted: int = 0
## The plate under `chain`.
var _plate: PanelContainer


static func make(book: OpeningBook, titans: GameTitans) -> DreamStage:
	var stage := DreamStage.new()
	stage.name = "DreamStage"
	stage.set_anchors_preset(Control.PRESET_FULL_RECT)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage._build(book, titans)
	return stage


func _build(book: OpeningBook, titans: GameTitans) -> void:
	var container := SubViewportContainer.new()
	container.name = "View"
	container.stretch = true
	container.set_anchors_preset(Control.PRESET_FULL_RECT)
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(container)
	view = SubViewport.new()
	view.name = "Viewport"
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_2X
	view.gui_disable_input = true
	container.add_child(view)
	_stage = Node3D.new()
	_stage.name = "Square"
	view.add_child(_stage)
	camera = Camera3D.new()
	camera.name = "DreamCamera"
	view.add_child(camera)
	var views: Array[Transform3D] = []
	var widest: float = 0.0
	for id: String in SHOTS:
		for end: String in ["from", "to"]:
			var at: Array = SHOTS[id][end]
			views.append(Transform3D(Basis.IDENTITY, at[0]).looking_at(at[1]))
		widest = maxf(widest, float(SHOTS[id]["fov"]))
	var where: Dictionary = FightPlaces.where(GamePlaces.HEARTHFIELD, false)
	where["setting"] = FightPlaces.TOWN
	# The square a fight in town has, without the fight: no spots to stand on, no ring.
	var pads: Array[Vector3] = [Vector3(-1.9, 0.0, 1.0), Vector3(1.9, 0.0, -0.8)]
	var fight_set: FightSet = FightStage.add_to(_stage, pads, 0.04, views, widest, where)
	fight_set.wear_ring(0.0)
	for left_out: String in ["Pad0", "Pad1", "Ring"]:
		var part: Node3D = _stage.find_child(left_out, true, false) as Node3D
		if part != null:
			part.visible = false
	var set_piece: Node3D = (load(SET) as PackedScene).instantiate() as Node3D
	set_piece.name = "Graduation"
	set_piece.position = SET_AT
	_stage.add_child(set_piece)
	for i: int in GameGyms.ORDER.size():
		_add_crest(set_piece.find_child("Crest%d" % (i + 1), true, false) as Node3D, i)
	_add_people(book)
	for id: String in SHOTS:
		for entry: Array in SHOTS[id]["titans"]:
			if not _titans.has(str(entry[0])) and titans != null and titans.get_titan(str(entry[0])) != null:
				var figure: TitanFigure = TitanFigure.make(titans.get_titan(str(entry[0])), 1.0)
				figure.name = "Titan_" + str(entry[0])
				figure.visible = false
				_stage.add_child(figure)
				figure.stand_on_ground(true)
				_light_to_draw(figure, TITAN_LOD)
				_titans[str(entry[0])] = figure
	ball = BallThrow.new()
	_stage.add_child(ball)
	for i: int in TRAIL:
		var light: MeshInstance3D = _halo(Color(1.0, 0.86, 0.45) if i > 0 else Color(1.0, 0.95, 0.75), 2.0 if i == 0 else 1.5 - 0.11 * i)
		light.visible = false
		_stage.add_child(light)
		_star.append(light)
	var top := HBoxContainer.new()
	top.name = "Top"
	top.alignment = BoxContainer.ALIGNMENT_CENTER
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.offset_top = 140.0
	add_child(top)
	_plate = PanelContainer.new()
	_plate.name = "Plate"
	_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var paper: StyleBoxFlat = GameTheme.box(Color(GameTheme.NIGHT, 0.82), Color(GameTheme.CREAM, 0.8), 4)
	paper.set_corner_radius_all(90)
	paper.set_content_margin_all(16.0)
	_plate.add_theme_stylebox_override("panel", paper)
	top.add_child(_plate)
	chain = HBoxContainer.new()
	chain.name = "Chain"
	chain.add_theme_constant_override("separation", 26)
	chain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_plate.add_child(chain)


## The level of detail of someone and of their shadow (as GymLife's).
func _light_to_draw(someone: Node, lod: Array[float]) -> void:
	for found: Node in someone.find_children("*", "MeshInstance3D", true, false):
		var body := found as MeshInstance3D
		if body.skin == null or body.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
			continue
		var shadow := body.duplicate() as MeshInstance3D
		shadow.name = String(body.name) + "_shadow"
		shadow.material_overlay = null
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shadow.lod_bias = lod[1]
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.lod_bias = lod[0]
		body.add_sibling(shadow)


## The crest on the arch: its own glow, and a soft halo that comes up with it.
func _add_crest(crest: Node3D, i: int) -> void:
	if crest == null:
		return
	var colour: Color = GameTheme.TYPE_COLORS.get(str(GameGyms.GYMS[GameGyms.ORDER[i]]["type"]), GameTheme.SUN)
	for found: Node in [crest] + crest.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		if mesh == null or mesh.mesh == null:
			continue
		var own: BaseMaterial3D = mesh.get_active_material(0).duplicate() as BaseMaterial3D
		own.emission_enabled = true
		own.emission = colour
		own.emission_energy_multiplier = 0.0
		mesh.set_surface_override_material(0, own)
	_crests.append(crest)
	var halo: MeshInstance3D = _halo(colour, 1.5)
	halo.position = SET_AT + crest.position + Vector3(0.0, 0.0, -0.02)
	_stage.add_child(halo)
	_halos.append(halo)


static func _halo(colour: Color, size: float) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	var card := QuadMesh.new()
	card.size = Vector2.ONE * size
	out.mesh = card
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.disable_fog = true
	look.albedo_texture = FightSet.dot()
	look.albedo_color = Color(colour, 0.0)
	out.material_override = look
	out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return out


func _add_people(book: OpeningBook) -> void:
	professor = StoryFigure.make(PROFESSOR, str(book.professor.get("model", "healer")), Color.html(str(book.professor.get("tint", "#ffffff"))))
	professor.position = PROFESSOR_AT
	professor.rotation.y = PI
	professor.dress(1.0, CAP)
	_stage.add_child(professor)
	_light_to_draw(professor, [1.0, PERSON_LOD[1]])
	for i: int in mini(CLASS_AT.size(), book.class_list.size()):
		var kid: StoryFigure = StoryFigure.make("class_%s" % "abcd"[i], "tamer", Color.html(str(book.class_list[i].get("tint", "#ffffff"))))
		kid.position = Vector3(CLASS_AT[i].x, 0.03, CLASS_AT[i].y)
		kid.rotation.y = atan2(CLASS_AT[i].x, CLASS_AT[i].y - PROFESSOR_AT.z)
		kid.dress(1.0, CAP)
		_stage.add_child(kid)
		_light_to_draw(kid, PERSON_LOD)
		young.append(kid)


## Puts up shot `id` from its start.
func show_shot(id: String) -> void:
	if not SHOTS.has(id):
		push_error("DreamStage: no shot '%s'" % id)
		return
	shot = id
	time = 0.0
	_acted = 0
	ball.finish(true)
	for kid: StoryFigure in young:
		kid.visible = SHOTS[id]["class"]
	professor.visible = not bool(SHOTS[id].get("alone", false))
	for figure: TitanFigure in _titans.values():
		figure.visible = false
		figure.weary = 0.0
	for entry: Array in SHOTS[id]["titans"]:
		var figure: TitanFigure = _titans.get(str(entry[0]))
		if figure == null:
			continue
		figure.visible = true
		figure.position = Vector3(float(entry[1]), 0.03, float(entry[2]))
		figure.rotation.y = deg_to_rad(float(entry[3]))
		figure.scale = Vector3.ONE * float(entry[4])
	_show_chain(SHOTS[id].get("chain", []))
	pose()


## The professor talks (hands and mouth) while their line is up.
func talk(on: bool) -> void:
	professor.talk(on)


func _show_chain(types: Array) -> void:
	for old: Node in chain.get_children():
		old.free()
	_plate.visible = not types.is_empty()
	for i: int in types.size():
		if i > 0:
			var beats: Label = TeamLook.light("Beats%d" % i, "beats", 44, GameTheme.SUN)
			beats.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			chain.add_child(beats)
		var colour: Color = GameTheme.TYPE_COLORS.get(str(types[i]), GameTheme.SUN)
		var disc := PanelContainer.new()
		disc.name = str(types[i]).capitalize()
		disc.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var look: StyleBoxFlat = GameTheme.box(colour, GameTheme.CREAM, 6)
		look.set_corner_radius_all(70)
		look.set_content_margin_all(18.0)
		disc.add_theme_stylebox_override("panel", look)
		disc.add_child(TeamLook.picture(TeamLook.type_icon(str(types[i])), 84.0))
		chain.add_child(disc)


func _process(delta: float) -> void:
	if shot.is_empty() or not is_visible_in_tree():
		return
	time += delta
	pose()


## Everything as it is at `time` in this shot.
func pose() -> void:
	var data: Dictionary = SHOTS[shot]
	var share: float = smoothstep(0.0, 1.0, clampf(time / float(data["over"]), 0.0, 1.0))
	var eye: Vector3 = (data["from"][0] as Vector3).lerp(data["to"][0], share)
	camera.fov = float(data["fov"])
	camera.look_at_from_position(eye, (data["from"][1] as Vector3).lerp(data["to"][1], share))
	_pose_star()
	for i: int in _crests.size():
		_glow(i, _light_of(i))
	match shot:
		"tired":
			_pose_tired()
		"catch":
			_pose_catch()
		"friends", "types_a", "types_b":
			_take_turns()


## How lit crest `i` is in this shot (0 to 1).
func _light_of(i: int) -> float:
	match shot:
		"star":
			return clampf((time - STAR_FALLS - 0.5 - 0.16 * i) / 0.4, 0.0, 1.0)
		"crests":
			return 0.75 + 0.25 * sin(time * 1.8 - i * 0.9)
		"goal":
			# One after the other, as the badges are won.
			return clampf((time - 0.5 - 0.55 * i) / 0.35, 0.0, 1.0)
	return 0.12 if shot != "square" else 0.0


func _glow(i: int, lit: float) -> void:
	for found: Node in [_crests[i]] + _crests[i].find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		if mesh != null and mesh.get_surface_override_material(0) is BaseMaterial3D:
			(mesh.get_surface_override_material(0) as BaseMaterial3D).emission_energy_multiplier = lit * 0.7
	(_halos[i].material_override as StandardMaterial3D).albedo_color.a = lit * 0.55
	_halos[i].scale = Vector3.ONE * (0.8 + 0.3 * lit)


## The star falls to the top of the arch and breaks: a flash, then five lights that run out along the arch to the crests.
func _pose_star() -> void:
	var top: Vector3 = SET_AT + ARCH + Vector3(0.0, ARCH_RADIUS, 0.1)
	var burst: float = clampf((time - STAR_FALLS) / 0.45, 0.0, 1.0)
	for i: int in _star.size():
		var light: MeshInstance3D = _star[i]
		var fall: float = clampf((time - i * TRAIL_STEP) / STAR_FALLS, 0.0, 1.0)
		light.visible = shot == "star" and time < STAR_FALLS + 0.45 and (i == 0 or (fall > 0.0 and fall < 1.0))
		light.position = STAR_FROM.lerp(top, fall * fall)
		var strength: float = 1.0 - float(i) / _star.size()
		if i == 0:
			light.scale = Vector3.ONE * (0.9 + 0.12 * sin(time * 22.0) + 2.4 * sin(burst * PI))
			strength = 1.0 - burst * burst
		(light.material_override as StandardMaterial3D).albedo_color.a = strength


func _cue(at: float, number: int) -> bool:
	if _acted >= number or time < at:
		return false
	_acted = number
	return true


## The titans of the shot, from the left, each show themselves in turn.
func _take_turns() -> void:
	var cast: Array = SHOTS[shot]["titans"]
	for i: int in cast.size():
		if _cue(0.6 + 1.5 * i, i + 1):
			var figure: TitanFigure = _titans.get(str(cast[i][0]))
			if figure != null:
				figure.act("attack")


## Our titan has a go, and the wild one is worn out: it hangs its head, nothing worse.
func _pose_tired() -> void:
	var ours: TitanFigure = _titans.get(str(SHOTS[shot]["titans"][0][0]))
	var wild: TitanFigure = _titans.get(str(SHOTS[shot]["titans"][1][0]))
	if ours != null and (_cue(0.6, 1) or _cue(2.6, 2)):
		ours.act("attack")
	if wild != null:
		wild.weary = clampf((time - 1.2) / 2.4, 0.0, 1.0)


func _pose_catch() -> void:
	var wild: TitanFigure = _titans.get(str(SHOTS[shot]["titans"][0][0]))
	if wild == null:
		return
	if _cue(0.0, 1):
		wild.weary = 1.0
		ball.hold_at = Vector3(-0.75, 0.95, 1.7)
		ball.aim(wild, wild.position, Vector3(-0.1, 0.0, 1.0))
	var thrown: float = time - THROW_AT
	if thrown < 0.0:
		ball.wait_pose(time)
	elif thrown < BallThrow.THROW_TIME:
		ball.throw_pose(thrown)
	else:
		if _cue(0.0, 2):
			ball.decide(true)
		ball.outcome_pose(minf(thrown - BallThrow.THROW_TIME, BallThrow.OUTCOME_TIME))
