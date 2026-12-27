class_name TeamFace
extends Control
## A titan's face on a card: its own 3D model, head and shoulders (TeamStudio), before its type's painted place. Until
## the picture is taken its type's icon stands there; a titan without a model shows its card's cut-out.

const CORNER: float = 16.0
const DIM: float = 0.36
const CUT: String = "res://assets/game/team/cut.gdshader"

var species: GameTitans.Titan
var place: TextureRect
var face: TextureRect
## Worn out (sleep()).
var asleep: bool = false
var _hop: Tween


static func make(of_species: GameTitans.Titan) -> TeamFace:
	var made := TeamFace.new()
	made.name = "Face"
	made.species = of_species
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made._build()
	return made


func _build() -> void:
	place = TeamLook.place(species.type, false, CORNER)
	# Sky and hills behind a head; no two cards of a type show the very same part.
	TeamLook.set_look(place, &"focus", Vector2(0.5, 0.52))
	TeamLook.set_look(place, &"anchor", Vector2(0.5, 0.5))
	TeamLook.set_look(place, &"seen", 0.62)
	TeamLook.set_look(place, &"slide", (float(absi(hash(species.id)) % 9) / 8.0 - 0.5) * 0.36)
	add_child(place)
	face = TextureRect.new()
	face.name = "Picture"
	face.set_anchors_preset(Control.PRESET_FULL_RECT)
	face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	face.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(face)


## The picture it wants (TeamStudio).
func key() -> String:
	return TeamStudio.key_of(species.look_id(), asleep)


func _ready() -> void:
	_look_for_picture()


func _look_for_picture() -> void:
	set_process(false)
	remove_from_group(TeamStudio.WAITING)
	if TeamStudio.picture(key()) != null:
		_show_taken()
	elif TeamStudio.can_take(key()):
		if face.material == null:
			face.texture = TeamLook.icon(TeamLook.type_icon(species.type))
		set_process(true)
	elif ResourceLoader.exists(species.cutout):
		face.texture = load(species.cutout) as Texture2D


func _process(_delta: float) -> void:
	# Only a card that can be seen: one may have many titans at home.
	if not is_visible_in_tree() or not get_viewport_rect().intersects(get_global_rect()):
		if is_in_group(TeamStudio.WAITING):
			remove_from_group(TeamStudio.WAITING)
		return
	if TeamStudio.picture(key()) != null or TeamStudio.has_failed(key()):
		_come()
	elif not is_in_group(TeamStudio.WAITING):
		add_to_group(TeamStudio.WAITING)
		TeamStudio.ask(self, key())


## The picture is there: it comes as its icon goes.
func _come() -> void:
	var icon: TextureRect = null
	if face.material == null:
		icon = face.duplicate() as TextureRect
		add_child(icon)
	_look_for_picture()
	face.modulate.a = 0.0
	var tween: Tween = create_tween().set_parallel()
	tween.tween_property(face, "modulate:a", 1.0, 0.16)
	if icon != null:
		tween.tween_property(icon, "modulate:a", 0.0, 0.16)
		tween.chain().tween_callback(icon.queue_free)
	hop()


func _show_taken() -> void:
	face.stretch_mode = TextureRect.STRETCH_SCALE
	face.texture = TeamStudio.picture(key())
	if face.material == null:
		var look := ShaderMaterial.new()
		look.shader = load(CUT) as Shader
		look.set_shader_parameter(&"linear_light", TeamStudio.linear())
		look.set_shader_parameter(&"radius", CORNER)
		look.set_shader_parameter(&"cover", 1.0)
		face.material = look
		var on_size: Callable = func() -> void: look.set_shader_parameter(&"size", face.size)
		face.resized.connect(on_size)
		on_size.call()
	face.modulate = Color.WHITE
	TeamLook.set_look(face, &"dim", DIM if asleep else 0.0)
	var air: Array = TeamStudio.AIR.get(species.type, TeamStudio.AIR["water"])
	TeamLook.set_look(face, &"air", air[0])
	TeamLook.set_look(face, &"haze", air[2])


## Worn out: its eyes shut, in a bluer and quieter place.
func sleep(on: bool) -> void:
	asleep = on
	TeamLook.set_look(place, &"dim", DIM if on else 0.0)
	if face.material == null:
		face.modulate = Color(0.72, 0.78, 0.95) if on else Color.WHITE
	if is_inside_tree():
		_look_for_picture()


## A little jump inside its window.
func hop() -> void:
	if face.material == null or not is_inside_tree() or asleep or DisplayServer.get_name() == "headless":
		return
	if _hop != null:
		_hop.kill()
	var to: Callable = func(up: float) -> void: TeamLook.set_look(face, &"hop", Vector2(0.0, up))
	_hop = create_tween()
	_hop.tween_method(to, 0.0, 0.10, 0.10).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_hop.tween_method(to, 0.10, 0.0, 0.22).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
