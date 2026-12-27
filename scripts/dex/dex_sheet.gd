extends PanelContainer
## The sheet of paper on the right of a titan's page. (Its look is put on here: a scene would keep a copy of the picture.)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	var paper := MenuLook.paper().duplicate() as StyleBoxTexture
	paper.content_margin_left = 30.0
	paper.content_margin_right = 30.0
	paper.content_margin_top = 24.0
	paper.content_margin_bottom = 30.0
	add_theme_stylebox_override("panel", paper)
