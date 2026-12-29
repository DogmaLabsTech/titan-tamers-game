shader_type canvas_item;
// A place's postcard (MapCard): the painting, or its pencil drawing while the place is closed (what looks like the
// picture's see-through part is the drawing: 1 is bare paper). `opened` washes the paint over it from the left.

uniform sampler2D sea : filter_linear_mipmap, repeat_enable;
uniform float opened : hint_range(0.0, 1.0) = 1.0;
uniform vec2 box = vec2(400.0, 275.0);
uniform float corner = 16.0;

varying vec4 tint;
varying vec2 local;

const vec3 PAPER = vec3(0.940, 0.870, 0.720);
const vec3 LEAD = vec3(0.360, 0.270, 0.250);

void vertex() {
	tint = COLOR;
	local = VERTEX;  // The picture is cropped to its box, so UV does not end where the box does.
}

void fragment() {
	vec4 both = texture(TEXTURE, UV);
	vec2 px = local;
	float along = px.x / box.x;
	vec3 grains = texture(sea, px / 460.0).rgb;
	float lead = clamp((1.0 - both.a) / 0.9, 0.0, 1.0);
	vec3 drawn = mix(PAPER * (0.95 + 0.10 * grains.b), LEAD, lead * 0.78);
	float line = opened * 1.5 - 0.25 + (grains.r - 0.5) * 0.35;
	float wet = smoothstep(-0.02, 0.02, line - along);
	float rim = smoothstep(0.05, 0.0, abs(line - along)) * step(0.01, opened) * step(opened, 0.99);
	vec3 all = mix(drawn, both.rgb * (1.0 - rim * 0.25), wet);
	vec2 q = abs(px - box * 0.5) - box * 0.5 + corner;
	float edge = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	all *= mix(vec3(1.06, 1.025, 0.98), vec3(0.80, 0.89, 1.0), smoothstep(0.32, 1.0, px.y / box.y) * wet);
	all *= 1.0 - 0.22 * smoothstep(-23.0, 0.0, edge);
	COLOR = vec4(all, smoothstep(0.7, -0.7, edge)) * tint;
}
