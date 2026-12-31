shader_type spatial;
// The rain and the snow in the air (scripts/story/weather.gd): one row of cards, all in one draw, that the graphics
// card moves by itself. Each card falls through a box that stands before the camera and comes in again on the other
// side, so a run or a ride never leaves the shower. A drop is a long bright streak that lies along its fall, a flake a
// soft round spot that sways. Far ones never get thinner than about a pixel, only fainter: thinner they would flicker.
// The hour's haze is not drawn over them (they are the haze), and nothing here flashes.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, cull_disabled, fog_disabled;

#include "res://assets/story/shaders/town_noise.gdshaderinc"

uniform vec4 colour : source_color = vec4(0.86, 0.93, 1.0, 0.6);
uniform bool snow = false;
// The box: its middle and half its size (m).
uniform vec3 middle;
uniform vec3 half_box = vec3(13.0, 5.0, 13.0);
// The way it falls (m a second): down, and with the wind.
uniform vec3 fall = vec3(1.1, -11.0, 0.5);
// A drop's streak, or a flake: how wide and how long (m).
uniform vec2 size = vec2(0.017, 0.75);

varying float strength;

// How far a card has slid through the box by now: each way a whole number of times an hour, so TIME's restart never shows.
vec3 rain_slide(vec3 way, vec3 box, float time) {
	return box * fract(round(way * TOWN_LOOP / box) * (time / TOWN_LOOP));
}

void vertex() {
	vec4 own = INSTANCE_CUSTOM;
	vec3 way = fall * mix(0.82, 1.18, own.w);
	vec3 at = own.xyz * 2.0 * half_box + rain_slide(way, 2.0 * half_box, TIME);
	if (snow) {
		at.x += 0.35 * town_wave(TIME, 0.9 + own.w, own.y * 40.0);
		at.z += 0.3 * town_wave(TIME, 0.7 + own.x, own.w * 40.0);
	}
	vec3 off = mod(at - middle + half_box, 2.0 * half_box) - half_box;
	at = middle + off;
	vec3 to_eye = CAMERA_POSITION_WORLD - at;
	float away = max(length(to_eye), 0.01);
	// Half the height of a pixel out there.
	float pixel = away / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
	float wide = size.x * mix(0.7, 1.3, own.x);
	float drawn = max(wide, pixel * 1.7);
	strength = mix(0.55, 1.0, own.z) * mix(1.0, wide / drawn, 0.6);
	// Gone before it fills the view, and soft at the box's edges.
	strength *= smoothstep(0.7, 2.2, away);
	vec3 edge = half_box - abs(off);
	strength *= smoothstep(0.0, 2.5, min(edge.x, edge.z)) * smoothstep(0.0, 0.8, edge.y);
	vec3 along;
	vec3 across;
	if (snow) {
		along = INV_VIEW_MATRIX[1].xyz * drawn;
		across = INV_VIEW_MATRIX[0].xyz * drawn;
	} else {
		along = normalize(way);
		across = normalize(cross(along, to_eye / away)) * drawn;
		along *= size.y * mix(0.6, 1.2, own.y);
	}
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at + across * VERTEX.x * 2.0 + along * VERTEX.y, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	// A streak is bright at its head and thins out behind it.
	float shape = snow ? 1.0 - smoothstep(0.2, 1.0, dot(p, p)) : (1.0 - p.x * p.x) * smoothstep(0.0, 0.25, UV.y) * mix(1.0, 0.25, UV.y);
	ALBEDO = colour.rgb;
	ALPHA = colour.a * strength * shape;
}
