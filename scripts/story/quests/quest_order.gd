class_name QuestOrder
extends QuestThing
## Things to touch one after another in the right order ("order": which of "posts"), as a riddle or a picture says: lamps to
## light, stars to join ("lines": true draws a line of light from each to the next). A wrong one lets them all go out again; after
## TRIES mistakes the next one glows by itself. Each post has a "model" with a part "Glow" and a "colour" (COLOURS).

const COLOURS: Array[Color] = [Color(0.95, 0.12, 0.08), Color(1.0, 0.7, 0.04), Color(0.1, 0.72, 0.2), Color(0.08, 0.42, 1.0), Color(0.62, 0.45, 1.0)]
const POST_REACH: float = 1.35
const TRIES: int = 2
const LIGHT: String = "Light it"

## The posts touched so far, in order.
var lit: Array[int] = []
var mistakes: int = 0
var _posts: Array[Node3D] = []
var _looks: Array[StandardMaterial3D] = []
var _glow: Array[float] = []
var _lines: Array[Node3D] = []
var _bad: float = 0.0


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var posts: Array = thing.get("posts", [])
	var order: Array = thing.get("order", [])
	if posts.size() < 2 or order.is_empty() or not thing.has("sets"):
		out.append("'%s' has nothing to put in order" % thing_id)
	for i: Variant in order:
		if int(i) < 0 or int(i) >= posts.size() or order.count(i) > 1:
			out.append("'%s' has an order nobody can follow: %s" % [thing_id, order])
	return out


static func files(thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for post: Dictionary in thing.get("posts", []):
		if not out.has(MODELS % str(post["model"])):
			out.append(MODELS % str(post["model"]))
	return out


func build() -> void:
	super()
	for post: Dictionary in data["posts"]:
		var node := Node3D.new()
		node.name = "Post%d" % _posts.size()
		add_child(node)
		node.global_position = here(post["at"])
		node.global_rotation.y = deg_to_rad(float(post.get("face", 0.0)))
		var model: Node3D = model_of(str(post["model"]))
		node.add_child(model)
		if post.has("round"):
			node.add_child(QuestThing.post(float(post["round"]), 1.6))
		_looks.append(glowing(model, COLOURS[int(post.get("colour", 1))]))
		_posts.append(node)
		_glow.append(0.0)
	if is_solved():
		for i: Variant in data["order"]:
			_touch(int(i))
	_show(0.0)


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 8.0 if playing() else 0.0


func post_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = POST_REACH
	for i: int in _posts.size():
		var far: float = feet.distance_to(Vector2(_posts[i].global_position.x, _posts[i].global_position.z))
		if far < near_by:
			near_by = far
			best = i
	return best


func gap(feet: Vector2) -> float:
	if not playing():
		return super(feet)
	var best: float = INF
	for post: Node3D in _posts:
		best = minf(best, feet.distance_to(Vector2(post.global_position.x, post.global_position.z)))
	return best


func prompt(feet: Vector2) -> String:
	if not playing():
		return super(feet)
	var i: int = post_at(feet)
	return str(data.get("prompt", LIGHT)) if i >= 0 and not lit.has(i) else ""


func use(feet: Vector2) -> void:
	if not playing():
		super(feet)
		return
	var i: int = post_at(feet)
	if i < 0 or lit.has(i):
		return
	quests.story.tamer.turn_to(_posts[i].global_position)
	if int(data["order"][lit.size()]) != i:
		mistakes += 1
		_bad = 0.7
		_glow[i] = 1.0
		_go_out()
		GameAudio.of(self).sfx("weak_hit", 0.7)
		if mistakes == 1 and data.has("wrong"):
			quests.tell_event(str(data["wrong"]))
		return
	_touch(i)
	GameAudio.of(self).sfx("beat_good", 0.85 + 0.13 * lit.size())
	if lit.size() == (data["order"] as Array).size():
		GameAudio.of(self).sfx("ball_open", 0.9)
		solved()


func _touch(i: int) -> void:
	if data.get("lines", false) and not lit.is_empty():
		_lines.append(line_of_light(_posts[lit[-1]].position + Vector3(0.0, 0.32, 0.0), _posts[i].position + Vector3(0.0, 0.32, 0.0), COLOURS[1]))
		add_child(_lines[-1])
	lit.append(i)
	_glow[i] = 1.0


func _go_out() -> void:
	lit.clear()
	for line: Node3D in _lines:
		line.queue_free()
	_lines.clear()


func step(delta: float, _feet: Vector2, _free: bool) -> void:
	_show(delta)


func _show(delta: float) -> void:
	_bad = maxf(0.0, _bad - delta)
	var hint: int = int(data["order"][lit.size()]) if playing() and mistakes >= TRIES and _bad == 0.0 else -1
	for i: int in _posts.size():
		_glow[i] = move_toward(_glow[i], 1.0 if lit.has(i) else 0.0, delta / 0.5)
		var shine: float = _glow[i]
		if i == hint:
			shine = 0.35 + 0.25 * sin(Time.get_ticks_msec() / 160.0)
		set_glow(_looks[i], COLOURS[int(data["posts"][i].get("colour", 1))], shine)
