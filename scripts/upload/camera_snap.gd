class_name CameraSnap
extends Node
## The device's camera (the iPad's back camera first): a live picture for the Camera view and
## snap(), which grabs what it shows. Godot hands the camera's frames over as textures; they are
## drawn into a small hidden viewport (turning the iPad's YCbCr frames into colours on the way),
## and that viewport is both the live picture and what a snap saves.
## iOS asks the player's grown-up for camera permission the first time available() or start() is
## called (the Upload screen does that only when Take a picture is pressed on a tablet; the text
## comes from the export settings).

## Draws the camera's frame turned the way the camera says (its feed_transform, which on a tablet
## follows how the device is held and flips the front camera), in colour from RGB or YCbCr frames.
const CAMERA_SHADER: String = """
shader_type canvas_item;
uniform bool ycbcr = false;
uniform sampler2D camera_y;
uniform sampler2D camera_cbcr;
uniform vec2 x_axis = vec2(1.0, 0.0);
uniform vec2 y_axis = vec2(0.0, 1.0);
uniform vec2 origin = vec2(0.0, 0.0);
void fragment() {
	vec2 uv = x_axis * UV.x + y_axis * UV.y + origin;
	if (ycbcr) {
		vec3 c;
		c.r = texture(camera_y, uv).r;
		c.gb = texture(camera_cbcr, uv).rg - vec2(0.5, 0.5);
		c = mat3(vec3(1.0, 1.0, 1.0), vec3(0.0, -0.18732, 1.8556), vec3(1.57481, -0.46813, 0.0)) * c;
		COLOR = vec4(c, 1.0);
	} else {
		COLOR = vec4(texture(camera_y, uv).rgb, 1.0);
	}
}
"""
const VIEW_SIZE: Vector2i = Vector2i(1600, 1200)

var _feed: CameraFeed
var _viewport: SubViewport
var _frames: CameraTexture
## Grows on every stop, so a snap that was waiting when the camera stopped gives nothing, even if
## the camera was started again meanwhile.
var _generation: int = 0


## True when the device has a camera Godot can see. Starts looking for cameras the first time.
static func available() -> bool:
	if not CameraServer.monitoring_feeds:
		CameraServer.monitoring_feeds = true
	return CameraServer.get_feed_count() > 0


## Starts the camera; false when there is none or it would not start.
func start() -> bool:
	if _viewport != null:
		return true # already running
	if not available():
		return false
	_feed = _pick_feed()
	if _feed == null:
		return false
	_feed.feed_is_active = true
	if not _feed.feed_is_active:
		push_warning("CameraSnap: the camera did not start")
		return false
	_build_view()
	return true


func stop() -> void:
	_generation += 1
	if _feed != null:
		_feed.feed_is_active = false
	_feed = null
	_frames = null
	if _viewport != null:
		_viewport.queue_free()
		_viewport = null


func _exit_tree() -> void:
	stop()


## The live camera picture for a TextureRect (null when not started).
func texture() -> Texture2D:
	return _viewport.get_texture() if _viewport != null else null


## What the camera shows now, as JPEG bytes ([] when it is not running).
func snap() -> PackedByteArray:
	if _viewport == null:
		return PackedByteArray()
	var generation: int = _generation
	await RenderingServer.frame_post_draw
	if _viewport == null or generation != _generation: # stopped while waiting for the frame
		return PackedByteArray()
	var image: Image = _viewport.get_texture().get_image()
	if image == null or image.is_empty():
		return PackedByteArray()
	return image.save_jpg_to_buffer(0.95)


func _pick_feed() -> CameraFeed:
	var best: CameraFeed = null
	for feed: CameraFeed in CameraServer.feeds():
		if best == null or feed.get_position() == CameraFeed.FEED_BACK:
			best = feed
	return best


## The picture's size for camera frames of `frame` px: their shape (turned when the camera's
## transform turns them a quarter), with the long edge at most VIEW_SIZE's, so nothing is stretched.
## Before the first frame (0 x 0) it is VIEW_SIZE, turned the same way.
static func view_size(t: Transform2D, frame: Vector2i = Vector2i.ZERO) -> Vector2i:
	var size: Vector2i = frame if frame.x > 0 and frame.y > 0 else VIEW_SIZE
	if absf(t.x.x) < 0.5:
		size = Vector2i(size.y, size.x)
	return PhotoPrep.fit_size(size.x, size.y, VIEW_SIZE.x)


func _process(_delta: float) -> void:
	if _viewport == null or _frames == null or _feed == null:
		return
	var wanted: Vector2i = view_size(_feed.feed_transform, Vector2i(_frames.get_size()))
	if _viewport.size != wanted:
		_viewport.size = wanted
		(_viewport.get_node("Picture") as Control).size = Vector2(wanted)


func _build_view() -> void:
	var turn: Transform2D = _feed.feed_transform
	_viewport = SubViewport.new()
	_viewport.size = view_size(turn)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var picture := TextureRect.new()
	picture.name = "Picture"
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	picture.size = Vector2(_viewport.size)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_SCALE
	var shader := Shader.new()
	shader.code = CAMERA_SHADER
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mat.set_shader_parameter("x_axis", turn.x)
	mat.set_shader_parameter("y_axis", turn.y)
	mat.set_shader_parameter("origin", turn.origin)
	var main := CameraTexture.new()
	main.camera_feed_id = _feed.get_id()
	main.camera_is_active = true
	_frames = main
	if _feed.get_datatype() == CameraFeed.FEED_RGB:
		mat.set_shader_parameter("ycbcr", false)
	else:
		main.which_feed = CameraServer.FEED_Y_IMAGE
		var cbcr := CameraTexture.new()
		cbcr.camera_feed_id = _feed.get_id()
		cbcr.which_feed = CameraServer.FEED_CBCR_IMAGE
		cbcr.camera_is_active = true
		mat.set_shader_parameter("ycbcr", true)
		mat.set_shader_parameter("camera_cbcr", cbcr)
	mat.set_shader_parameter("camera_y", main)
	picture.material = mat
	picture.texture = main
	_viewport.add_child(picture)
	add_child(_viewport)
