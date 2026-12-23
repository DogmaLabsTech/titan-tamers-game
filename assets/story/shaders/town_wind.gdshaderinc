// The town's wind: one direction and one gust rhythm, shared by everything that moves in it (tree
// crowns and bushes here; chimney smoke reads the same numbers from scripts/story/town_wind.gd, so
// keep the two the same). The smoke runs on the game's clock and the shaders on TIME, so the two
// follow the same rhythm but not at exactly the same moment.
// Every speed here (and in piece_wind.gdshaderinc) repeats a whole number of times in an hour,
// because TIME starts again from 0 every hour (rendering/limits/time/time_rollover_secs): with these
// the wind carries on smoothly instead of jumping.

// Which way the wind blows, on the ground (x, z): from the north-west, towards the east-south-east.
const vec2 TOWN_WIND_DIR = vec2(0.92, 0.39);
// 2 pi / 3600: one turn an hour. A speed is a whole number of these.
const float TOWN_WIND_HOUR = 6.28318531 / 3600.0;

// How strong the wind is now, about 0 between gusts and 1 at the top of one: a slow gust every
// 14 s or so (250 an hour), drifting earlier and later over 48 s (75 an hour).
float town_gust(float time) {
	float wave = sin(time * TOWN_WIND_HOUR * 250.0 + 0.8 * sin(time * TOWN_WIND_HOUR * 75.0));
	return pow(max(wave, 0.0), 6.0);
}
