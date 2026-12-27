class_name MenuPortrait
extends TextureRect
## A titan's head and shoulders as a small picture, taken from its 3D model in the menu's light, so a titan
## looks the same on a card as it does standing on the first page. PortraitTaker takes them, one at a time, and
## keeps them while the game runs: PauseMenu asks for the team's ahead of time (prepare()), so they are there
## when the menu opens. One that is not there yet shows the dark outline of its model (the Titan-dex's photo of it,
## never the card picture, whose shape is another); a titan with no model its cut-out.
##   var face: MenuPortrait = MenuPortrait.make(fighter.species)
##   var all_of_it: MenuPortrait = MenuPortrait.make(fighter.species, true)  # from head to feet

const FADE: float = 0.16
## How long it bounces when it is given something, and stays happy after that.
const CHEER_TIME: float = 0.95
const STAY_HAPPY: float = 0.7
const OUTLINE: Color = Color(0.10, 0.13, 0.27, 0.42)

var species: GameTitans.Titan
## From head to feet, standing at the bottom of the picture, instead of head and shoulders.
var whole: bool = false
var _waiting: bool = false
## The picture it waits for.
var _wanted: PortraitTaker.Cut = PortraitTaker.Cut.HEAD
var _asleep: bool = false
var _happy: bool = false
## Its own picture is there (not the outline any more).
var _shown: bool = false
var _hop: Tween


static func make(of_species: GameTitans.Titan, head_to_feet: bool = false) -> MenuPortrait:
	var face := MenuPortrait.new()
	face.name = "Portrait"
	face.species = of_species
	face.whole = head_to_feet
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	face.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	face.resized.connect(face._fit)
	return face


## Has the pictures of these titans taken, a few frames apart, before anybody asks to see them.
static func prepare(near: Node, titans: Array[GameTitans.Titan], head_to_feet: bool = false) -> void:
	for titan: GameTitans.Titan in titans:
		PortraitTaker.ask(near, titan.look_id(), PortraitTaker.Cut.WHOLE if head_to_feet else PortraitTaker.Cut.HEAD, false)


func _ready() -> void:
	set_process(false)
	if not PortraitTaker.can_take(species.look_id()):
		_show_card()
		return
	if PortraitTaker.picture(species.look_id(), _cut()) != null:
		_show_taken()
		return
	_show_outline()
	_wait_for_it()


## Which picture shows how it is now. (Not every titan can close its eyes.)
func _cut() -> PortraitTaker.Cut:
	if whole:
		return PortraitTaker.Cut.WHOLE
	var closed: PortraitTaker.Cut = PortraitTaker.Cut.HAPPY if _happy else PortraitTaker.Cut.ASLEEP
	return closed if (_happy or _asleep) and PortraitTaker.can_take(species.look_id(), closed) else PortraitTaker.Cut.HEAD


func _wait_for_it() -> void:
	_waiting = true
	_wanted = _cut()
	PortraitTaker.ask(self, species.look_id(), _wanted, true)
	set_process(true)


func _process(_delta: float) -> void:
	if not _waiting:
		return
	var first: bool = not _shown
	if PortraitTaker.picture(species.look_id(), _cut()) != null:
		_show_taken()
		if first:
			modulate.a = 0.35
			create_tween().tween_property(self, "modulate:a", 1.0, FADE)
	elif not PortraitTaker.can_take(species.look_id(), _cut()):
		if not _shown:
			self_modulate = Color.WHITE  # No picture can be taken: the card's cut-out it is.
			_show_card()
	elif _wanted != _cut():
		_wait_for_it()
		return
	else:
		return
	_waiting = false
	set_process(false)


func _show_taken() -> void:
	self_modulate = Color.WHITE
	stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED if whole else TextureRect.STRETCH_KEEP_ASPECT_COVERED
	texture = PortraitTaker.picture(species.look_id(), _cut())
	if not _shown:
		material = MenuIcon.picture_look(0.45 if whole else 0.0)
	_shown = true
	if whole:
		_set_look(&"shadow_at", Vector2(0.5, 1.0 - PortraitTaker.FEET))
	else:
		_set_look(&"corner", 18.0)
	_asleep_look()
	_fit()


## It fell asleep, woke up or is happy: the picture that shows it, as soon as there is one.
func _change() -> void:
	_asleep_look()
	if not _shown:
		return
	if PortraitTaker.picture(species.look_id(), _cut()) != null:
		_show_taken()
	elif is_inside_tree():
		_wait_for_it()


func _show_card() -> void:
	_show_flat(species.cutout)


## The shape it will have, dark, until its picture comes.
func _show_outline() -> void:
	var photo: String = DexLook.PHOTO % species.id
	_show_flat(photo if ResourceLoader.exists(photo) else species.cutout)
	self_modulate = OUTLINE


func _show_flat(path: String) -> void:
	if ResourceLoader.exists(path):
		stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		texture = load(path) as Texture2D


func _set_look(what: StringName, value: Variant) -> void:
	if material is ShaderMaterial:
		(material as ShaderMaterial).set_shader_parameter(what, value)


func _fit() -> void:
	_set_look(&"size", size)


## Worn out: its eyes closed, dimmer and bluer.
func sleep(on: bool) -> void:
	if on != _asleep:
		_asleep = on
		_change()


func _asleep_look() -> void:
	_set_look(&"asleep", 1.0 if _asleep else 0.0)


## Has its happy picture taken, so it is there when it is needed.
func get_ready_to_cheer() -> void:
	if not whole:
		PortraitTaker.ask(self, species.look_id(), PortraitTaker.Cut.HAPPY, true)


## It was given something: its eyes close happily while it bounces from side to side.
func cheer() -> void:
	if not is_inside_tree():
		return
	_happy = true
	_change()
	if _hop != null:
		_hop.kill()
	_hop = create_tween()
	_hop.tween_method(func(t: float) -> void:
		var up: float = absf(sin(PI * 4.0 * t)) * (1.0 - t)
		_set_look(&"squash", Vector2(1.0 + 0.10 * (1.0 - t) - 0.16 * up, 1.0 - 0.10 * (1.0 - t) * float(t > 0.0) + 0.34 * up))
		_set_look(&"turn", 0.15 * sin(TAU * 2.0 * t) * (1.0 - t)), 0.0, 1.0, CHEER_TIME)
	_hop.tween_interval(STAY_HAPPY)
	_hop.tween_callback(_calm)


func _calm() -> void:
	_happy = false
	_change()


## A happy hop inside its window, `after` seconds from now (its card was picked, it got a potion).
func hop(after: float = 0.0) -> void:
	if not is_inside_tree():
		return
	var squash: Callable = func(to: Vector2) -> void: _set_look(&"squash", to)
	if _hop != null:
		_hop.kill()
		_set_look(&"turn", 0.0)
	if _happy:
		_calm()
	_hop = create_tween()
	var tween: Tween = _hop
	tween.tween_interval(maxf(after, 0.001))
	tween.tween_method(squash, Vector2.ONE, Vector2(1.08, 0.88), 0.09)
	tween.tween_method(squash, Vector2(1.08, 0.88), Vector2(0.95, 1.16), 0.13).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_method(squash, Vector2(0.95, 1.16), Vector2(1.05, 0.95), 0.12)
	tween.tween_method(squash, Vector2(1.05, 0.95), Vector2(0.98, 1.08), 0.12)
	tween.tween_method(squash, Vector2(0.98, 1.08), Vector2.ONE, 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
