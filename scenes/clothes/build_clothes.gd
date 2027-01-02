extends SceneBuilder
## Builds scenes/clothes/clothes.tscn, the clothing shop's screen: Back and the title. The room, the hero and the shelves are put
## in by scripts/clothes/clothes_shop.gd when it opens, from ClothesList and the save.
## Run: godot --headless --script scenes/clothes/build_clothes.gd

const SCENE_PATH: String = "res://scenes/clothes/clothes.tscn"


func _initialize() -> void:
	var root := Control.new()
	root.name = "ClothesShop"
	root.set_script(load("res://scripts/clothes/clothes_shop.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "clothes"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	var back: Button = ScreenKit.back_button()
	back.custom_minimum_size = Vector2(176.0, 84.0)
	back.offset_left = ClothesShop.EDGE
	back.offset_top = ClothesShop.HEAD_TOP
	back.offset_right = ClothesShop.EDGE + 176.0
	back.offset_bottom = ClothesShop.HEAD_TOP + 84.0
	screen.add_child(back)
	var title: Label = ScreenKit.title(GameRouter.TITLES["clothes"])
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.offset_left = ClothesShop.EDGE + 176.0 + 22.0
	title.offset_top = ClothesShop.HEAD_TOP
	title.offset_bottom = ClothesShop.HEAD_TOP + 84.0
	screen.add_child(title)
	save_scene(screen, SCENE_PATH)
