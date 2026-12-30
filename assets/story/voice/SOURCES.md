# The voices of the story's people: where they come from

| File | What | Where from | Licence |
|---|---|---|---|
| `<who>/<number>.ogg` | what each person of the story says, a line a file | spoken by Kokoro v1.0 (hexgrad) with `scripts/story/voice/make_voices.py`; each person is a mix of the model's own voices, some higher (kids), some lower, the villains with an echo or a crackle (`scripts/story/voice/cast.json`) | Apache 2.0 (the model and its voices) |
| `talks.json` | who says what in which file, its length and how open the mouth is | made by the same script from the game's own lines | self-made |

**The model.** Kokoro-82M, https://huggingface.co/hexgrad/Kokoro-82M (its model card: Apache 2.0, for "production environments" too,
trained on permissive or non-copyrighted audio, some of it made by other companies' speech programs, no "custom voice clones"). The files used are
those of https://github.com/thewh1teagle/kokoro-onnx, release `model-files-v1.0`: `kokoro-v1.0.onnx` and
`voices-v1.0.bin`. It runs locally: no text is sent to a service. Every voice is a mix of the model's own, none is copied from anybody.
The model itself is not in the game, only the sound it made.

The professor's lines have no recording: they are only read.
