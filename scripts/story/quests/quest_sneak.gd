class_name QuestSneak
extends QuestThing
## A guard with a lantern, who walks up and down ("guards": [{"person", "way": [[x, z]], "wait": seconds at each end}]). Its
## light is a round patch on the ground ("light": m); who stands in it, with nothing solid between, is told "Shh!" and stands at
## the last safe spot again ("safe": [[x, z]], the first is the beginning). There is always time to look first, and after TRIES
## times the guard yawns and walks slower. Solved at "goal" ([x, z]).

const LANTERN: String = "lantern"
const SPEED: float = 1.35
const SLOW: float = 0.8
const TRIES: int = 3
const SAFE_ROUND: float = 1.2
const SHH: String = "Shh! Who is there?"
const YAWN: String = "Yaaawn..."

var caught: int = 0
var guards: Array[Dictionary] = []
var _safe: int = 0
var _change: SoftChange
var _rest: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	if (thing.get("guards", []) as Array).is_empty() or (thing.get("safe", []) as Array).is_empty() or not thing.has("goal") or not thing.has("sets"):
		return ["'%s' has nobody to sneak past, no safe spot, no goal or no flag" % thing_id]
	return []


static func files(_thing: Dictionary) -> Array[String]:
	return [MODELS % LANTERN]


func light() -> float:
	return float(data.get("light", 1.9))


func build() -> void:
	super()
	_change = SoftChange.new()
	add_child(_change)
	for guard: Dictionary in data["guards"]:
		var node := Node3D.new()
		node.name = "Guard%d" % guards.size()
		add_child(node)
		var who: String = str(guard["person"])
		var figure: StoryFigure = quests.story.make_figure(who, quests.story.book.who(who))
		figure.rotation.y = PI
		node.add_child(figure)
		var lantern: Node3D = model_of(LANTERN)
		lantern.position = Vector3(0.34, 0.75, 0.32)
		node.add_child(lantern)
		set_glow(glowing(lantern, Color(1.0, 0.85, 0.45)), Color(1.0, 0.85, 0.45), 1.0)
		var patch := MeshInstance3D.new()
		var disc := CylinderMesh.new()
		disc.top_radius = light()
		disc.bottom_radius = light()
		disc.height = 0.02
		disc.radial_segments = 40
		disc.rings = 1
		var look := StandardMaterial3D.new()
		look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		look.albedo_color = Color(1.0, 0.86, 0.42, 0.34)
		disc.material = look
		patch.mesh = disc
		patch.position.y = 0.04
		patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(patch)
		var label := Label3D.new()
		label.font_size = 72
		label.outline_size = 20
		label.pixel_size = 0.0045
		label.modulate = GameTheme.SUN
		label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		label.no_depth_test = true
		label.position.y = 2.6 * float(quests.story.book.who(who).get("size", 1.0))
		node.add_child(label)
		var way: Array[Vector3] = []
		for spot: Array in guard["way"]:
			way.append(here(spot))
		node.global_position = way[0]
		guards.append({"node": node, "figure": figure, "patch": patch, "label": label, "way": way, "to": 1 % way.size(), "waits": 0.6,
				"wait": float(guard.get("wait", 2.0)), "on": 1})
	flags_changed()


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


## Nobody stands guard any more once it is solved.
func flags_changed() -> void:
	for guard: Dictionary in guards:
		(guard["node"] as Node3D).visible = playing()
		(guard["figure"] as StoryFigure).collision_layer = 0


func gap(_feet: Vector2) -> float:
	return INF


func step(delta: float, feet: Vector2, free: bool) -> void:
	if not playing():
		return
	_rest = maxf(0.0, _rest - delta)
	for guard: Dictionary in guards:
		_walk(guard, delta)
	if not free:
		return
	for i: int in range(_safe + 1, (data["safe"] as Array).size()):
		if feet.distance_to(_flat(here(data["safe"][i]))) < SAFE_ROUND:
			_safe = i
	if feet.distance_to(_flat(here(data["goal"]))) < 1.3:
		solved()
		return
	for guard: Dictionary in guards:
		if _rest == 0.0 and _sees(guard, feet):
			_catch(guard)
			return


static func _flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


func _walk(guard: Dictionary, delta: float) -> void:
	var node: Node3D = guard["node"]
	var figure: StoryFigure = guard["figure"]
	var label: Label3D = guard["label"]
	guard["waits"] = maxf(0.0, float(guard["waits"]) - delta)
	if _rest == 0.0:
		label.text = YAWN if float(guard["waits"]) > 0.4 and caught >= TRIES else ""
	if float(guard["waits"]) > 0.0:
		figure.play(StoryFigure.IDLE)
		return
	var way: Array[Vector3] = guard["way"]
	var to: Vector3 = way[int(guard["to"])]
	var off: Vector3 = to - node.global_position
	if off.length() < 0.03:
		guard["waits"] = float(guard["wait"]) * (1.5 if caught >= TRIES else 1.0)
		var next: int = int(guard["to"]) + int(guard["on"])
		if next < 0 or next >= way.size():
			guard["on"] = -int(guard["on"])
			next = int(guard["to"]) + int(guard["on"])
		guard["to"] = clampi(next, 0, way.size() - 1)
		return
	figure.play(StoryFigure.WALK)
	node.global_position = node.global_position.move_toward(to, (SLOW if caught >= TRIES else SPEED) * delta)
	node.rotation.y = rotate_toward(node.rotation.y, atan2(off.x, off.z), 5.0 * delta)


func _sees(guard: Dictionary, feet: Vector2) -> bool:
	var node: Node3D = guard["node"]
	return feet.distance_to(_flat(node.global_position)) < light() \
			and quests.sees(node.global_position + Vector3(0.0, 1.0, 0.0), quests.story.tamer.global_position + Vector3(0.0, 0.9, 0.0))


func _catch(guard: Dictionary) -> void:
	caught += 1
	_rest = 1.6
	(guard["label"] as Label3D).text = SHH
	GameAudio.of(self).sfx("dodge", 0.6)
	var tamer: Tamer = quests.story.tamer
	var camera: FollowCamera = quests.story.screen.camera()
	_change.begin(camera.get_viewport().get_visible_rect().size / 2.0)
	tamer.place_at(here(data["safe"][_safe]) + Vector3(0.0, 0.02, 0.0), deg_to_rad(float(data.get("safe_face", 0.0))))
	camera.snap()
	if caught == 1 and data.has("wrong"):
		quests.tell_event(str(data["wrong"]))
