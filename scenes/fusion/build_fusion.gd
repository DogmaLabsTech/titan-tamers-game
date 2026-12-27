extends SceneBuilder
## Builds scenes/fusion/fusion.tscn, the Fusion Lab's screen: Back and the title. The room, the cards and the buttons are put
## in by scripts/fusion/fusion.gd when it opens, from data/fusions.json and the save.
## Run: godot --headless --script scenes/fusion/build_fusion.gd

const SCENE_PATH: String = "res://scenes/fusion/fusion.tscn"


func _initialize() -> void:
	var root := Control.new()
	root.name = "Fusion"
	root.set_script(load("res://scripts/fusion/fusion.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "fusion"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	var back: Button = ScreenKit.back_button()
	back.custom_minimum_size = Vector2(176.0, 84.0)
	back.offset_left = FusionScreen.EDGE
	back.offset_top = FusionScreen.HEAD_TOP
	back.offset_right = FusionScreen.EDGE + 176.0
	back.offset_bottom = FusionScreen.HEAD_TOP + 84.0
	screen.add_child(back)
	var title: Label = ScreenKit.title(GameRouter.TITLES["fusion"])
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.offset_left = FusionScreen.EDGE + 176.0 + 22.0
	title.offset_top = FusionScreen.HEAD_TOP
	title.offset_bottom = FusionScreen.HEAD_TOP + 84.0
	screen.add_child(title)
	save_scene(screen, SCENE_PATH)
