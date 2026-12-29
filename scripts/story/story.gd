class_name StoryScreen
extends SectionScreen
## Story Mode: the first town. The tamer walks round it by keys, controller or the on-screen stick,
## and the camera follows. Built by scenes/story/build_story.gd; the town's layout is TownLayout.
## B and Backspace never leave it (_unhandled_input): Escape and Start open the pause menu (PauseMenu),
## and its "Quit to menu" goes back to the main menu. There is no Back button on the screen:
## fingers have the Pause button, which shows only for them. StoryPlace keeps where the tamer stands and puts it back;
## PlaceTravel takes it to the island's other places from the signposts.

## Shadow quality while Story Mode is open. These are settings for the whole game (the project's
## Mobile default draws hard, stair-stepped shadow edges), so leaving puts the project's own back.
const SHADOW_FILTER: RenderingServer.ShadowQuality = RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM
const SHADOW_ATLAS: int = 4096

## True while Story Mode's soft shadows are switched on (tests read it).
static var shadows_soft: bool = false


func _ready() -> void:
	super()
	soften_shadows(true)
	StoryControls.ensure_actions()
	var walker: Tamer = tamer()
	walker.stick = stick()
	camera().target = walker
	camera().ride_button = get_node_or_null("RideButton") as RideButton
	var clear := ClearView.new()
	clear.name = "ClearView"
	clear.camera = camera()
	clear.tamer = walker
	clear.world = get_node("World") as Node3D
	add_child(clear)
	RoomShell.attach(self)
	HearthEdges.attach(self)
	walker.moved_to_start.connect(camera().snap)
	walker.back_to_start()
	BattleLife.attach(self)
	PlaceTravel.attach(self)
	Weather.attach(self)
	StarGate.attach(self)
	(get_node("RoomLife") as RoomLife).come_back()
	LabDoor.attach(self)
	StoryPlace.attach(self)
	PauseMenu.attach(self)
	if StoryLife.wanted():
		StoryLife.attach(self)
	else:
		# No story, no goal line: the screen's name would only hide the signs at the top of the
		# view.
		var title: Label = get_node_or_null("Title") as Label
		if title != null:
			title.visible = false
	StoryMusic.attach(self)
	TownPieces.apply_wind(get_node("World"))
	dress_tamer(walker)
	var fader: SeeThrough = see_through()
	fader.camera = camera()
	fader.tamer = walker
	fader.watch(get_node("World") as Node3D)
	preload("res://scripts/story/low_view_cost.gd").attach(self)


## The tamer and its bike in the style's toon shading (LookToon, as in the look test); DayCycle
## lights their shade and back light. Returns how many materials it changed.
static func dress_tamer(walker: Tamer) -> int:
	var count: int = LookToon.apply(walker.get_node("Look"))
	Tamer.soften(walker.find_child("Skeleton3D", true, false) as Skeleton3D)
	return count


## No Back button here: the pause menu leads out.
func has_back() -> bool:
	return false


## Cancel (B, Escape, Backspace) stops here instead of reaching the router's Back, which would throw a
## player who presses B while walking out to the main menu. What takes cancel for itself (the pause
## menu, a talk box, a fight, the shop's and the signpost's panels) is under this screen and gets it first.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action("ui_cancel"):
		get_viewport().set_input_as_handled()


func _exit_tree() -> void:
	soften_shadows(false)


## Switches the soft shadow filter and a sharp shadow map on (or back to the project's settings).
static func soften_shadows(on: bool) -> void:
	var filter: int = SHADOW_FILTER
	var atlas: int = SHADOW_ATLAS
	if not on:
		filter = ProjectSettings.get_setting_with_override("rendering/lights_and_shadows/directional_shadow/soft_shadow_filter_quality")
		atlas = ProjectSettings.get_setting_with_override("rendering/lights_and_shadows/directional_shadow/size")
	RenderingServer.directional_soft_shadow_filter_set_quality(filter as RenderingServer.ShadowQuality)
	var sixteen_bits: bool = ProjectSettings.get_setting_with_override("rendering/lights_and_shadows/directional_shadow/16_bits")
	RenderingServer.directional_shadow_atlas_set_size(atlas, sixteen_bits)
	shadows_soft = on


func tamer() -> Tamer:
	return get_node("World/Tamer") as Tamer


func camera() -> FollowCamera:
	return get_node("World/Camera") as FollowCamera


func see_through() -> SeeThrough:
	return get_node("SeeThrough") as SeeThrough


func stick() -> TouchStick:
	return get_node("TouchStick") as TouchStick
