shader_type spatial;
// The style's character shading for the townsfolk, trainers and gym leaders (LookToon puts it on every model that
// PeoplePaint can dress): the plain toon light, with skin, hair, cloth and shoes each taking it in their own way
// (look_person.gdshaderinc).
render_mode ambient_light_disabled;

#define LOOK_PERSON
#include "res://assets/titans/look/look_toon.gdshaderinc"
