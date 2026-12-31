class_name QuestPick
extends QuestThing
## A few people (or things) in a row, and one of them is the one: who ate the pie, which hood is the real one. First each has
## their say ("tells": an event), then the button beside each is the player's answer ("answer"). A wrong one says why it is not
## them ("wrong") and nothing is lost; the right one ("true") solves it. "ones": [{"person" or "model", "at", "face", "tells",
## "wrong" or "true"}]. Away from them, at its own "at", "again" has them say it once more.

const LISTEN: String = "Listen"
const ANSWER: String = "It was you!"
const ONE_REACH: float = 1.5

var heard: Array[bool] = []
var _nodes: Array[Node3D] = []


static func problems(thing_id: String, thing: Dictionary) -> Array[String]:
	var ones: Array = thing.get("ones", [])
	var right: int = ones.filter(func(o: Dictionary) -> bool: return o.get("true", false)).size()
	var out: Array[String] = []
	if ones.size() < 2 or right != 1 or not thing.has("sets"):
		out.append("'%s' needs a few to pick from, one of them right, and a flag to set" % thing_id)
	for one: Dictionary in ones:
		if not one.get("true", false) and not one.has("wrong"):
			out.append("'%s' has a wrong one with nothing to say" % thing_id)
	return out


static func files(thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for one: Dictionary in thing.get("ones", []):
		if one.has("model") and not out.has(MODELS % str(one["model"])):
			out.append(MODELS % str(one["model"]))
	return out


func build() -> void:
	super()
	for one: Dictionary in data["ones"]:
		var node := Node3D.new()
		node.name = "One%d" % _nodes.size()
		add_child(node)
		node.global_position = here(one["at"])
		node.global_rotation.y = deg_to_rad(float(one.get("face", 0.0)))
		if one.has("person"):
			var who: String = str(one["person"])
			var figure: StoryFigure = quests.story.make_figure(who, quests.story.book.who(who))
			figure.rotation.y = PI
			node.add_child(figure)
		else:
			node.add_child(model_of(str(one["model"])))
			node.add_child(post(float(one.get("round", 0.4)), 1.4))
		_nodes.append(node)
		heard.append(not one.has("tells"))


func playing() -> bool:
	return not is_solved() and meets(data.get("plays", []))


func calm() -> float:
	return 8.0 if playing() else 0.0


func one_at(feet: Vector2) -> int:
	var best: int = -1
	var near_by: float = float(data.get("one_reach", ONE_REACH))
	for i: int in _nodes.size():
		var far: float = feet.distance_to(Vector2(_nodes[i].global_position.x, _nodes[i].global_position.z))
		if far < near_by:
			near_by = far
			best = i
	return best


func gap(feet: Vector2) -> float:
	var best: float = super(feet)
	for node: Node3D in _nodes:
		best = minf(best, feet.distance_to(Vector2(node.global_position.x, node.global_position.z)))
	return best


func prompt(feet: Vector2) -> String:
	if not playing():
		return super(feet)
	var i: int = one_at(feet)
	if i >= 0:
		return str(data.get("answer", ANSWER)) if not heard.has(false) else ("" if heard[i] else LISTEN)
	if data.has("again") and not heard.has(false) and feet.distance_to(Vector2(global_position.x, global_position.z)) < REACH:
		return str(data["again"])
	return super(feet) if feet.distance_to(Vector2(global_position.x, global_position.z)) < float(data.get("reach", REACH)) else ""


func use(feet: Vector2) -> void:
	var i: int = one_at(feet) if playing() else -1
	if i < 0:
		if playing() and data.has("again") and not heard.has(false):
			for k: int in heard.size():
				heard[k] = not data["ones"][k].has("tells")
			return
		super(feet)
		return
	quests.story.tamer.turn_to(_nodes[i].global_position)
	var one: Dictionary = data["ones"][i]
	if heard.has(false):
		heard[i] = true
		quests.tell_event(str(one["tells"]))
		if not heard.has(false) and data.has("met_then"):
			quests.tell_event(str(data["met_then"]))
	elif one.get("true", false):
		GameAudio.of(self).sfx("ball_open", 0.9)
		solved()
	else:
		GameAudio.of(self).sfx("weak_hit", 0.7)
		quests.tell_event(str(one["wrong"]))
