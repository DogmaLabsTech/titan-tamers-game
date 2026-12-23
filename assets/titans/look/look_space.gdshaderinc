// Linear light in every renderer. The Mobile renderer (the iPad, the ROG) hands a shader its colours linear
// and takes ALBEDO and EMISSION linear. The Compatibility renderer (opengl3: the hidden test screens, old
// computers) hands colours over as sRGB and turns ALBEDO and EMISSION linear itself afterwards. A product of
// several colours (paint times shade tone times the hour's light) then gets darker three times over: the night's
// tree crowns come out near black there, and vertex colours, which the models store linear, far too deep.
// So a shader that multiplies colours together reads each colour with LOOK_IN, works in linear light, and writes
// ALBEDO and EMISSION with LOOK_OUT. Vertex colours are linear already: no LOOK_IN. On the Mobile renderer both
// are nothing at all (OUTPUT_IS_SRGB is a constant), so they cost no time there.

vec3 look_to_linear(vec3 c) {
	return c * (c * (c * 0.305306011 + 0.682171111) + 0.012522878);
}

vec3 look_to_srgb(vec3 c) {
	return max(1.055 * pow(max(c, vec3(0.0)), vec3(0.416666667)) - 0.055, vec3(0.0));
}

#define LOOK_IN(c) (OUTPUT_IS_SRGB ? look_to_linear(c) : (c))
#define LOOK_OUT(c) (OUTPUT_IS_SRGB ? look_to_srgb(c) : (c))
