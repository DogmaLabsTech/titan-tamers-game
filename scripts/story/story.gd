class_name StoryScreen
extends SectionScreen
## Story Mode: the first town. The tamer walks round it by keys, controller or the on-screen stick,
## and the camera follows. Built by scenes/story/build_story.gd; the town's layout is TownLayout.
## Back works by tap, click and the cancel buttons B and Backspace (Escape and Start open the pause
## menu, PauseMenu), but never takes the keyboard or controller highlight here: with it, Space, Enter
## or A while walking would press Back. StoryPlace keeps where the tamer stands and puts it back;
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
	walker.moved_to_start.connect(camera().snap)
	walker.back_to_start()
	BattleLife.attach(self)
	PlaceTravel.attach(self)
	(get_node("RoomLife") as RoomLife).come_back()
	StoryPlace.attach(self)
	PauseMenu.attach(self)
	if StoryLife.wanted():
		StoryLife.attach(self)
	else:
		# No story, no goal line: the screen's name would only hide the signs at the top of the
		# view. Back and Pause stay.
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
	var back: Button = find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Button
	if back == null:
		return  # SectionScreen has already logged the missing button.
	back.focus_entered.connect(_drop_highlight.bind(back), CONNECT_DEFERRED)


## The tamer and its bike in the style's toon shading (LookToon, as in the look test); DayCycle
## lights their shade and back light. Returns how many materials it changed.
static func dress_tamer(walker: Tamer) -> int:
	return LookToon.apply(walker.get_node("Look"))


## Takes the keyboard/controller highlight off Back. A finger or mouse press also focuses the button
## and must keep it until it is let go, or the press is cancelled (Controls drops it afterwards).
func _drop_highlight(back: Button) -> void:
	if GameInput.of(self).wants_highlight() and back.has_focus():
		back.release_focus()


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
