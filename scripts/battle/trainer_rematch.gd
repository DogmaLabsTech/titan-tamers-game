class_name TrainerRematch
extends MultiMeshInstance3D
## A beaten trainer's rematch. The day goes on behind the fight (BattleLife.AWAKE), so the ring
## can have the same sky, sun and showers as the walk.

## Two greetings and two goodbyes each. Either team might win.
const WORDS: Dictionary[String, Array] = {
	"puddle": [["Bubbo missed you!", "One more splash?"], ["Bubbo had fun too!", "See you by the pond!"]],
	"clover": [["Back for more fun?", "Here by the river!"], ["I love our games!", "Same spot next time!"]],
	"gravel": [["Ready, Pebblump?", "Let's rock again!"], ["You rock!", "High five, pal!"]],
	"coral": [["More bubbles!", "Hi again, pal!"], ["That was fun!", "Nap time for my team!"]],
	"reed": [["The fish can wait!", "Shh! Ready again?"], ["Even the fish watched!", "Let's go fishing!"]],
	"flint": [["All warmed up?", "Ready again, pal?"], ["Phew! That was fun!", "Let's rest on a rock."]],
	"ashley": [["Let's try again!", "I practiced too!"], ["Good practice!", "See you on the trail!"]],
	"skye": [["Whoosh! Again!", "Race the wind?"], ["You made the flowers dance!", "See you in the wind!"]],
	"gusty": [["Zap! Hi again!", "Sparks ready?"], ["That was a blast!", "My team likes you!"]],
	"astra": [["Hi again, star!", "One more game?"], ["You shine, pal!", "Let's count stars!"]],
	"vega": [["You came back!", "Up here again!"], ["What a team!", "Stay for the view!"]],
	"tansy": [["Shh! It's us again!", "A quiet game?"], ["Even the shy ones came out!", "See you soon, pal!"]],
	"flo": [["Splash! You're back!", "One more wave?"], ["I like your style!", "See you by the pool!"]],
	"dash": [["Boom! Hi again!", "Ready to fly?"], ["That was fast!", "Let's fly again!"]],
	"smudge": [["Ash on my nose?", "Let's roll again!"], ["Now we're both dusty!", "Time to wash up!"]],
	"orin": [["Hi again, star!", "Shine again!"], ["I lost count again!", "See you in the garden!"]],
}

## A fifth of the walk's box round the ring, a fifth of its drops.
const SHARE: float = 0.2

var hello: String
var goodbye: String
var _sun: DirectionalLight3D
var _outside: DirectionalLight3D
var _weather: Weather
var _falling: MultiMeshInstance3D


func _init(id: String) -> void:
	name = "TrainerRematch"
	var words: Array = WORDS.get(id, [["Hi again!"], ["Thanks for playing!"]])
	hello = words[0].pick_random()
	goodbye = words[1].pick_random()


## Share the walk's sky and haze. The fight keeps its own sun and shadow map.
func dress(ring: FightSet, world: Node3D) -> void:
	var stage: Node = ring.get_parent()
	var sky := stage.get_node("LookEnvironment") as WorldEnvironment
	sky.environment = (world.get_node("WorldEnvironment") as WorldEnvironment).environment
	_sun = stage.get_node("Sun") as DirectionalLight3D
	_outside = world.get_node("Sun") as DirectionalLight3D
	_weather = (world.get_node("DayCycle") as DayCycle).weather
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visible = false
	ring.add_child(self)
	_follow()


func _process(_delta: float) -> void:
	_follow()


func _follow() -> void:
	_sun.global_basis = _outside.global_basis
	_sun.light_color = _outside.light_color
	_sun.light_energy = _outside.light_energy
	_sun.shadow_opacity = _outside.shadow_opacity
	var row: MultiMeshInstance3D = _weather.falling_row()
	visible = row != null
	if row == null:
		return
	if row != _falling:
		_falling = row
		var rng := RandomNumberGenerator.new()
		rng.seed = 483
		multimesh = Weather.cards(ceili(row.multimesh.instance_count * SHARE), row.multimesh.mesh, rng)
		material_override = row.material_override.duplicate()
		# The camera comes close to the titans. Shorter drops leave their faces clear.
		var size := Vector2(0.012, 0.4) if _weather.kind == Weather.RAIN else Vector2(0.045, 0.045)
		Weather._look(self, {&"middle": Vector3(0.0, 2.0, 0.0), &"half_box": Vector3(7.0, 3.5, 7.0), &"size": size})
	multimesh.visible_instance_count = ceili(row.multimesh.visible_instance_count * SHARE)
	var look := row.material_override as ShaderMaterial
	(material_override as ShaderMaterial).set_shader_parameter(&"colour", look.get_shader_parameter(&"colour"))
