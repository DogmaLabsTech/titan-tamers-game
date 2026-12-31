class_name RoomLife
extends Node
## What the rooms show and do beyond their walls. From the player's save (read only, never written):
## the home's card wall holds the cards the player owns (one per titan, Card1..Card4, in save order)
## and its titan bed and the Medical Center's nursery beds hold the player's titans (TitanSpot1..N);
## an empty save leaves the frames and beds empty.
## The shop's card wall (Card1..Card20) shows cards for sale: the titans in SHOP_CARDS, their card art
## (assets/cards/<id>.png), the second row starting three on so the rows differ.
## In the shop, standing at the counter (its Counter spot) shows a "Rip a pack" button: pressing it,
## or the accept button (Enter, Space, the controller's A), opens the pack screen (the router's
## "pack"), and its Back returns into the shop at the counter. Leaving Story Mode any other way and coming back starts in the town.
## The people stand at their rooms' Npc spots: the healer, the gym's leader (StoryLife changes them with
## the place) and Benny in his shop, each their own model (PeopleLooks; playing idle, in LookToon). Without his model
## Benny's flat shopkeeper picture (assets/pack/benny.webp) stands behind the counter. Placed when Story Mode
## starts, not baked into the scene.
## Built by scenes/story/build_story.gd as the screen's child "RoomLife".

## The building whose counter opens the pack screen.
const SHOP: String = "shop"
## Standing this close (m, on the floor) to the shop's Counter spot shows the button.
const COUNTER_REACH: float = 0.75
## A titan on a bed is scaled to this height (m), and never wider than BED_WIDTH.
const TITAN_HEIGHT: float = 0.8
const BED_WIDTH: float = 1.3
## A card on the wall (m): inside its gold frame (0.46 x 0.68, scripts/story/blender/build_home.py).
const CARD_SIZE: Vector2 = Vector2(0.44, 0.615)
## The card's picture, in pixels (CardView.DESIGN).
const CARD_PIXELS: Vector2i = Vector2i(430, 600)
const PROMPT_TEXT: String = "Rip a pack"
## The cards on the shop's wall, in turn (varied types).
const SHOP_CARDS: Array[String] = ["bubbo", "cinderpup", "drageen", "vinelet", "blazehound", "zaplet",
	"pebblump", "darklord", "magmite", "gustling"]
const SHOP_ART: String = "res://assets/cards/%s.png"
## A shop card's face (m; build_shop.py's CARD_W x CARD_H); its square art shows its middle.
const SHOP_CARD_SIZE: Vector2 = Vector2(0.46, 0.642)
## Cards in one row of the shop's wall: the second row starts SHOP_ROW_SHIFT cards on.
const SHOP_ROW: int = 10
const SHOP_ROW_SHIFT: int = 3
## Room -> its person's model; the shop's falls back to KEEPER_PICTURE.
const KEEPERS: Dictionary[String, String] = {
	"Shop": PeopleLooks.DIR + PeopleLooks.BENNY + ".glb",
	"Medical": PeopleLooks.DIR + PeopleLooks.HEALER + ".glb",
	"Gym": PeopleLooks.DIR + "hazel.glb",
}
const KEEPER_PICTURE: String = "res://assets/pack/benny.webp"
## The picture stands this tall (m), its feet on the floor (Benny's picture is 235 x 569 pixels).
const PICTURE_HEIGHT: float = 1.7
## The person's node at a room's Npc spot.
const KEEPER_NODE: String = "Keeper"
const IDLE: String = "idle"

## Set when the counter opens the pack screen: Story Mode comes back into this building, once.
static var come_back_to: String = ""

var tamer: Tamer
var doors: BuildingDoors
## Every card and titan shown, by room ("Home", "Medical"): tests read these.
var cards_shown: Array[String] = []
## The titans whose cards hang on the shop's wall, Card1 first.
var shop_cards_shown: Array[String] = []
var titans_shown: Dictionary[String, Array] = {}
var _prompt: Button
var _leaving: bool = false


func _ready() -> void:
	var screen: Node = get_parent()
	tamer = screen.get_node("World/Tamer") as Tamer
	doors = screen.get_node("Doors") as BuildingDoors
	var layer := CanvasLayer.new()
	layer.name = "Prompt"
	layer.layer = 10
	add_child(layer)
	_prompt = Button.new()
	_prompt.name = "RipAPack"
	_prompt.text = PROMPT_TEXT
	_prompt.focus_mode = Control.FOCUS_NONE
	_prompt.custom_minimum_size = Vector2(320.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 60)
	if ThumbPlace.wanted(self):
		ThumbPlace.put(_prompt, 0)
	_prompt.visible = false
	TextLook.button(_prompt, Color(0.80, 0.24, 0.42), "a", BattleLife.PROMPT_INSET)
	_prompt.pressed.connect(accept)
	layer.add_child(_prompt)
	for room: Node in tamer.get_parent().get_node("Rooms").get_children():
		var model: Node = room.get_node_or_null("Model")
		if model != null:
			BuildingList.cheap_shadows(model)
	for room_name: String in KEEPERS:
		place_keeper(room_name, KEEPERS[room_name], KEEPER_PICTURE if room_name == "Shop" else "")
	var save: GameSave = GameSave.of(self)
	fill(save.titans if save != null else ([] as Array[GameSave.OwnedTitan]))


## Fills the card wall and the beds from `owned` (the save's titans). Calling it again refills them.
func fill(owned: Array[GameSave.OwnedTitan]) -> void:
	var rooms: Node = tamer.get_parent().get_node("Rooms")
	var titans: GameTitans = GameTitans.of(self)
	cards_shown.clear()
	titans_shown.clear()
	var shop: Node3D = rooms.get_node_or_null("Shop") as Node3D
	if shop != null:
		fill_shop_wall(shop)
	var home: Node3D = rooms.get_node("Home") as Node3D
	for i: int in range(1, 100):
		var frame: Node3D = home.find_child("Card%d" % i, true, false) as Node3D
		if frame == null:
			break
		_clear(frame)
		var species: GameTitans.Titan = titans.get_titan(owned[i - 1].id) if i <= owned.size() and titans != null else null
		if species != null:
			frame.add_child(_card(species, owned[i - 1].card_version))
			cards_shown.append(species.id)
	for room_name: String in ["Home", "Medical"]:
		var room: Node3D = rooms.get_node(room_name) as Node3D
		var shown: Array[String] = []
		for i: int in range(1, 100):
			var bed: Node3D = room.find_child("TitanSpot%d" % i, true, false) as Node3D
			if bed == null:
				break
			_clear(bed)
			if i > owned.size() or not ResourceLoader.exists(TitanModel.path_for(owned[i - 1].id)):
				continue  # An empty bed, or a titan whose model is not made yet.
			var shown_titan: Node3D = _titan(owned[i - 1].id)
			bed.add_child(shown_titan)
			_fit_to_bed(shown_titan.get_node("Titan") as Node3D)
			shown.append(owned[i - 1].id)
		titans_shown[room_name] = shown


## The person standing at room `room_name`'s Npc spot ("Gym", "Medical", "Shop"), or null.
func keeper_of(room_name: String) -> Node3D:
	var room: Node = tamer.get_parent().get_node_or_null("Rooms/" + room_name)
	var spot: Node = room.find_child("Npc", true, false) if room != null else null
	return spot.get_node_or_null(KEEPER_NODE) as Node3D if spot != null else null


## Stands `room_name`'s person at its Npc spot, facing out of the room (+z): the model at
## `model_path` when it exists (idle, LookToon), else the flat `picture_path` when given, else no one.
## Returns the person's node, or null. Placing again replaces the one there; the same model stays as it is.
func place_keeper(room_name: String, model_path: String, picture_path: String = "") -> Node3D:
	var room: Node3D = tamer.get_parent().get_node("Rooms/" + room_name) as Node3D
	var spot: Node3D = room.find_child("Npc", true, false) as Node3D
	var old: Node = spot.get_node_or_null(KEEPER_NODE)
	if old is Node3D and not model_path.is_empty() and old.scene_file_path == model_path:
		return old as Node3D
	if old != null:
		spot.remove_child(old)
		old.queue_free()
	var keeper: Node3D = null
	if ResourceLoader.exists(model_path):
		keeper = (load(model_path) as PackedScene).instantiate() as Node3D
		if model_path.begins_with(PeopleLooks.DIR):  # the townsfolk's kind of model looks along -z
			keeper.rotation.y = PI
		LookToon.apply(keeper)
		BuildingList.cheap_shadows(keeper)
		var life: PersonLife = PersonLife.give(keeper)
		for found: Node in keeper.find_children("*", "AnimationPlayer", true, false):
			var player: AnimationPlayer = found as AnimationPlayer
			if life == null and player.has_animation(IDLE):
				player.get_animation(IDLE).loop_mode = Animation.LOOP_LINEAR
				player.play(IDLE)
	elif not picture_path.is_empty() and ResourceLoader.exists(picture_path):
		var picture := Sprite3D.new()
		picture.texture = load(picture_path) as Texture2D
		picture.pixel_size = PICTURE_HEIGHT / float(picture.texture.get_height())
		picture.centered = true
		picture.position.y = PICTURE_HEIGHT / 2.0
		picture.shaded = true
		picture.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
		picture.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		keeper = picture
	if keeper == null:
		return null
	keeper.name = KEEPER_NODE
	SoftPatches.put_under(keeper, SoftPatches.PERSON)
	spot.add_child(keeper)
	return keeper


## Puts a titan's card art on each of the shop's Card nodes (shop_cards_shown lists them).
func fill_shop_wall(shop: Node3D) -> void:
	shop_cards_shown.clear()
	for i: int in range(1, 100):
		var frame: Node3D = shop.find_child("Card%d" % i, true, false) as Node3D
		if frame == null:
			break
		_clear(frame)
		var pick: int = (i - 1) + (SHOP_ROW_SHIFT if i > SHOP_ROW else 0)
		var id: String = SHOP_CARDS[pick % SHOP_CARDS.size()]
		var art: Texture2D = load(SHOP_ART % id) as Texture2D if ResourceLoader.exists(SHOP_ART % id) else null
		if art == null:
			push_warning("RoomLife: no card art for %s (%s)" % [id, SHOP_ART % id])
			shop_cards_shown.append("")  # Kept in step with the frames.
			continue
		var holder := Node3D.new()
		holder.name = "Shown"
		var quad := MeshInstance3D.new()
		quad.name = "Card"
		var mesh := QuadMesh.new()
		mesh.size = SHOP_CARD_SIZE
		quad.mesh = mesh
		var look := StandardMaterial3D.new()
		look.albedo_texture = art
		# The art is square and the card narrower: its middle shows.
		var share: float = SHOP_CARD_SIZE.x / SHOP_CARD_SIZE.y
		look.uv1_scale = Vector3(share, 1.0, 1.0)
		look.uv1_offset = Vector3((1.0 - share) / 2.0, 0.0, 0.0)
		look.roughness = 0.8
		quad.material_override = look
		quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		quad.position.z = 0.002
		holder.add_child(quad)
		frame.add_child(holder)
		shop_cards_shown.append(id)


func _clear(spot: Node3D) -> void:
	for child: Node in spot.get_children():
		if child.name == "Shown":
			spot.remove_child(child)
			child.queue_free()


## A card on the wall: CardView drawn once into a picture, on a quad facing out of the wall (+z).
func _card(species: GameTitans.Titan, version: String) -> Node3D:
	var holder := Node3D.new()
	holder.name = "Shown"
	var view := SubViewport.new()
	view.name = "Picture"
	view.size = CARD_PIXELS
	view.transparent_bg = true
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	var card := CardView.new()
	view.add_child(card)
	card.show_titan(species, version)
	holder.add_child(view)
	var quad := MeshInstance3D.new()
	quad.name = "Card"
	var mesh := QuadMesh.new()
	mesh.size = CARD_SIZE
	quad.mesh = mesh
	var look := StandardMaterial3D.new()
	look.albedo_texture = view.get_texture()
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	look.roughness = 1.0
	quad.material_override = look
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # Flat on the wall.
	quad.position.z = 0.005
	holder.add_child(quad)
	return holder


## A titan asleep on its bed: its model (TitanModel), scaled to TITAN_HEIGHT and the bed's width,
## facing the camera.
func _titan(id: String) -> Node3D:
	var holder := Node3D.new()
	holder.name = "Shown"
	var model := TitanModel.new()
	model.name = "Titan"
	holder.add_child(model)
	model.load_titan(id)
	# Asleep in its bed, whose own shadow is enough: a titan's ~13k triangles in every shadow pass are not.
	for found: Node in model.find_children("*", "GeometryInstance3D", true, false):
		(found as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return holder


## Scales a titan on its bed (in the tree, so every mesh's own transform counts) to TITAN_HEIGHT,
## never wider than BED_WIDTH. One that floats when it is awake (Bubbo) lies down on it.
func _fit_to_bed(model: Node3D) -> void:
	model.scale = Vector3.ONE
	model.position.y = 0.0
	var box := AABB()
	var first: bool = true
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = found as MeshInstance3D
		var part: AABB = model.global_transform.affine_inverse() * mesh_node.global_transform * mesh_node.get_aabb()
		box = part if first else box.merge(part)
		first = false
	if not first and box.size.y > 0.0:
		model.scale = Vector3.ONE * minf(TITAN_HEIGHT / box.size.y, BED_WIDTH / maxf(box.size.x, box.size.z))
		model.position.y = -maxf(box.position.y, 0.0) * model.scale.y


## The tamer stands at the shop's counter (inside, not mid-fade).
func at_counter() -> bool:
	if doors == null or doors.trip != BuildingDoors.Trip.INSIDE or doors.building != SHOP:
		return false
	var spot: Vector3 = counter_spot(SHOP)
	var feet: Vector3 = tamer.global_position
	return Vector2(feet.x - spot.x, feet.z - spot.z).length() <= COUNTER_REACH


## Where the tamer stands at `building`'s counter, in the world.
func counter_spot(building: String) -> Vector3:
	var room: Node3D = tamer.get_parent().get_node("Rooms/" + building.capitalize()) as Node3D
	return (room.find_child("Counter", true, false) as Node3D).global_position


func _physics_process(_delta: float) -> void:
	if _leaving and not GameRouter.of(self).is_busy():
		# Still here with the router done: the pack screen did not open. Give the tamer back.
		_leaving = false
		come_back_to = ""
		tamer.held = false
	if _prompt != null:
		_prompt.visible = at_counter() and not _leaving


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept") and not event.is_echo() and at_counter():
		get_viewport().set_input_as_handled()
		accept()


## Opens the pack screen from the shop's counter; its Back comes into the shop again. If the screen
## fails to open (the router shows Story Mode again), _physics_process gives the tamer back.
func accept() -> void:
	var router: GameRouter = GameRouter.of(self)
	if _leaving or not at_counter() or router.is_busy():
		return
	_leaving = true
	come_back_to = SHOP
	tamer.held = true
	router.go("pack")


## Called by the Story screen once it has set the tamer at the start: back from the pack screen it
## stands the tamer at the shop's counter instead, facing it. Any other arrival clears the mark.
func come_back() -> void:
	var building: String = come_back_to
	come_back_to = ""
	if building.is_empty() or GameRouter.of(self).came_from != "pack":
		return
	doors.start_inside(building, counter_spot(building), 0.0)
