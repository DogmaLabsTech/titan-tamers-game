class_name DexLeaf
extends ColorRect
## A page of the Titan-dex being turned (leaf.gdshader): what was on the page swings over the fold, and on its back comes
## the new one, which is already on the pages under it. It is only seen, never in the way of a press.

const SECONDS: float = 0.52
## The most of the turn one frame may take (seconds): the first is long when the new titan had to be loaded.
const STEP: float = 1.0 / 25.0

var _gone: float = 0.0
## The copy of the screen on the leaf's front, made on the graphics card (or by hand where the renderer has no RenderingDevice).
var _copy := RID()
var _copy_size := Vector2i.ZERO
var _copy_format: int = -1
var _shown: Texture2DRD


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	set_process(false)
	DexLook.wear(self, DexLook.leaf_look())


func _exit_tree() -> void:
	stop()
	_forget_copy()


## way 1: on to the next page (from right to left), -1: back. Call it before the new page is filled in.
func swing(way: int) -> void:
	stop()
	var old: Texture2D = _copy_screen()
	var look := material as ShaderMaterial
	look.set_shader_parameter(&"old", old)
	look.set_shader_parameter(&"has_old", old != null)
	look.set_shader_parameter(&"way", float(way))
	var seen: Vector2 = Vector2(get_viewport().get_texture().get_size()) if DisplayServer.get_name() != "headless" else Vector2.ONE
	var grown: Vector2 = get_viewport().get_final_transform().get_scale() * get_global_transform_with_canvas().get_scale()
	look.set_shader_parameter(&"per_pixel", grown / seen)
	_gone = 0.0
	_turn(0.0)
	visible = true
	set_process(true)


func stop() -> void:
	set_process(false)
	visible = false


func _process(delta: float) -> void:
	_gone += minf(delta, STEP) / SECONDS
	if _gone >= 1.0:
		stop()
	else:
		_turn(_gone)


## How far the turn is (0 to 1): slow, fast, slow.
func _turn(done: float) -> void:
	(material as ShaderMaterial).set_shader_parameter(&"turn", cos(smoothstep(0.0, 1.0, done) * PI))


## What the last frame showed. Null where there is no screen (the tests).
func _copy_screen() -> Texture2D:
	if DisplayServer.get_name() == "headless":
		return null
	var screen: ViewportTexture = get_viewport().get_texture()
	var card: RenderingDevice = RenderingServer.get_rendering_device()
	if card == null:
		var image: Image = screen.get_image()
		return ImageTexture.create_from_image(image) if image != null and not image.is_empty() else null
	var from: RID = RenderingServer.texture_get_rd_texture(screen.get_rid())
	if not from.is_valid():
		return null
	var format: RDTextureFormat = card.texture_get_format(from)
	var now := Vector2i(format.width, format.height)
	if not _copy.is_valid() or _copy_size != now or _copy_format != format.format:
		_forget_copy()
		var kind := RDTextureFormat.new()
		kind.width = format.width
		kind.height = format.height
		kind.format = format.format
		kind.usage_bits = RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_TO_BIT
		_copy = card.texture_create(kind, RDTextureView.new())
		if not _copy.is_valid():
			return null
		_copy_size = now
		_copy_format = format.format
		_shown = Texture2DRD.new()
		_shown.texture_rd_rid = _copy
	if card.texture_copy(from, _copy, Vector3.ZERO, Vector3.ZERO, Vector3(now.x, now.y, 1.0), 0, 0, 0, 0) != OK:
		return null
	return _shown


func _forget_copy() -> void:
	if _shown != null:
		(material as ShaderMaterial).set_shader_parameter(&"old", null)
		_shown.texture_rd_rid = RID()
		_shown = null
	if _copy.is_valid():
		RenderingServer.get_rendering_device().free_rid(_copy)
	_copy = RID()
	_copy_size = Vector2i.ZERO
