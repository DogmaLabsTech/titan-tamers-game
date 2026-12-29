shader_type canvas_item;
// The old picture of a change from one view to another (SoftChange, scripts/story/soft_change.gd): it opens from `spot`
// outwards with a wide soft edge and comes a little nearer meanwhile, as if walked into.

uniform sampler2D picture : filter_linear, repeat_disable, source_color;
uniform vec2 spot = vec2(0.5);
uniform float wide = 1.78;
uniform float gone : hint_range(0.0, 1.0) = 0.0;
uniform float nearer = 0.10;

const float SOFT = 0.75;

void fragment() {
	float on = smoothstep(0.0, 1.0, gone);
	vec2 from = UV - spot;
	float away = length(from * vec2(wide, 1.0));
	float open = on * (1.6 + SOFT);
	float left = smoothstep(open - SOFT, open, away + 0.02);
	COLOR = vec4(texture(picture, spot + from / (1.0 + nearer * on)).rgb, left * (1.0 - smoothstep(0.7, 1.0, gone)));
}
