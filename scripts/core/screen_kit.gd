class_name ScreenKit
extends RefCounted
## Shared pieces for building screens (used by the scene builders), so every section looks and
## behaves the same: the Back button, a screen title and a coloured backdrop.

const BACK_BUTTON_NAME: String = "BackButton"
const MARGIN: int = 40


## Gives `control` the highlight once the screen has settled (end of this frame). Skips it when the
## player already left the screen by then, or it is resting under another one, which grab_focus would log.
static func focus_soon(control: Control) -> void:
	if not is_instance_valid(control):
		return
	# The first key after a tap can be Escape, closing the page in this same frame.
	var target: WeakRef = weakref(control)
	var focus_if_here: Callable = func() -> void:
		var button := target.get_ref() as Control
		if button != null and button.is_inside_tree() and button.get_focus_mode_with_override() != Control.FOCUS_NONE:
			button.grab_focus()
	focus_if_here.call_deferred()


## Gives `control` the highlight when the player uses a controller or keyboard: now if they used one
## last, else on their first button press (that press only shows the highlight, it does not move
## it). Touch and mouse players see no ring. Screens call this from _ready for their first button.
static func highlight_when_wanted(control: Control) -> void:
	var controls: GameInput = GameInput.of(control)
	if controls.wants_highlight():
		focus_soon(control)
		return
	var on_kind: Callable = func(_kind: String) -> void:
		if controls.wants_highlight() and is_instance_valid(control) and control.is_inside_tree() \
				and control.get_viewport().gui_get_focus_owner() == null:
			focus_soon(control)
	controls.kind_changed.connect(on_kind)
	control.tree_exiting.connect(func() -> void:
		if controls.kind_changed.is_connected(on_kind):
			controls.kind_changed.disconnect(on_kind)
	, CONNECT_ONE_SHOT)


## The big Back button, top left. SectionScreen connects it.
static func back_button() -> Button:
	var b := Button.new()
	b.name = BACK_BUTTON_NAME
	b.text = "Back"
	b.custom_minimum_size = Vector2(260.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	b.focus_mode = Control.FOCUS_ALL
	b.set_anchors_preset(Control.PRESET_TOP_LEFT)
	b.position = Vector2(MARGIN, MARGIN)
	return b


## A list that scrolls up and down with a finger, the wheel, and the controller's or keyboard's highlight. What is in it must
## let a drag through that starts on it: its mouse_filter is MOUSE_FILTER_PASS (a button takes a tap all the same).
static func scroll_list(node_name: String) -> ScrollContainer:
	var scroll := ScrollContainer.new()
	scroll.name = node_name
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	# A small wobble of a finger is still a tap.
	scroll.scroll_deadzone = 16
	return scroll


## A large outlined title centred at the top.
static func title(text: String) -> Label:
	var l := Label.new()
	l.name = "Title"
	l.text = text
	l.theme_type_variation = "HeadingLabel"
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.set_anchors_preset(Control.PRESET_TOP_WIDE)
	l.offset_top = MARGIN
	l.offset_bottom = MARGIN + GameTheme.BUTTON_MIN_HEIGHT
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## The circle that closes over a change of screen or place. Move color.a from 0 to 1 and back.
static func veil() -> ColorRect:
	var look := ShaderMaterial.new()
	look.shader = preload("res://assets/ui/iris.gdshader")
	look.set_shader_parameter(&"sky", GameTheme.SKY)
	look.set_shader_parameter(&"sun", GameTheme.SUN)
	var rect := ColorRect.new()
	rect.name = "Veil"
	rect.color = Color(GameTheme.INK, 0.0)
	rect.material = look
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.visible = false
	return rect


## A full-screen top-to-bottom gradient from `top` to a darker `bottom`.
static func backdrop(top: Color, bottom: Color) -> TextureRect:
	var gradient := Gradient.new()
	gradient.set_color(0, top)
	gradient.set_color(1, bottom)
	var tex := GradientTexture2D.new()
	tex.gradient = gradient
	tex.fill_from = Vector2(0.5, 0.0)
	tex.fill_to = Vector2(0.5, 1.0)
	tex.width = 8
	tex.height = 256
	var r := TextureRect.new()
	r.name = "Backdrop"
	r.texture = tex
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


## The placeholder a section shows until it is built: backdrop, name, Back, a friendly note.
static func placeholder(section: String, script_path: String) -> SectionScreen:
	var color: Color = GameTheme.SECTION_COLORS[section]
	var root := Control.new()
	root.name = section.capitalize().replace(" ", "")
	root.set_script(load(script_path))
	var screen: SectionScreen = root as SectionScreen
	screen.section = section
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(backdrop(color.lightened(0.25), color.darkened(0.35)))
	screen.add_child(title(GameRouter.TITLES[section]))
	var note := Label.new()
	note.name = "ComingSoon"
	note.text = "Coming soon!"
	note.theme_type_variation = "HeadingLabel"
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	note.set_anchors_preset(Control.PRESET_FULL_RECT)
	note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(note)
	screen.add_child(back_button())
	return screen
