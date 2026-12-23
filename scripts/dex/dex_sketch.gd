class_name DexSketch
extends ColorRect
## Where the photo of a titan not caught yet will be: a sheet of old drawing paper (sketch.gdshader) in the photo's frame,
## with question marks in its corners. The titan's shape in ink stands on its pencil ground.

## Round the shape: how far in from the left and from the top (shares), how big, how far tilted.
const MARKS: Array[Array] = [[0.10, 0.17, 78, -0.24], [0.90, 0.15, 58, 0.22], [0.93, 0.40, 40, 0.34], [0.065, 0.42, 34, -0.30]]


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	DexLook.wear(self, DexLook.sketch_look())
	resized.connect(_ground)
	_ground()
	for mark: Array in MARKS:
		var words: Label = MenuLook.rounded(MenuLook.ink("Mark", "?", mark[2], Color(DexLook.PENCIL, 0.42)))
		words.set_anchors_preset(Control.PRESET_CENTER)
		words.anchor_left = mark[0]
		words.anchor_right = mark[0]
		words.anchor_top = mark[1]
		words.anchor_bottom = mark[1]
		words.grow_horizontal = Control.GROW_DIRECTION_BOTH
		words.grow_vertical = Control.GROW_DIRECTION_BOTH
		words.rotation = mark[3]
		add_child(words)


## The ground lies at the feet of the shape (a square picture in the middle: DexDetail's Card).
func _ground() -> void:
	var side: float = minf(size.x, size.y) - 52.0
	(material as ShaderMaterial).set_shader_parameter(&"feet", size.y / 2.0 + side * (0.5 - DexPhoto.FEET))
