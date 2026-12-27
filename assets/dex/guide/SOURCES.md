# Glim, the Titan-dex's guide: where its pictures and its voice come from

| File | What | Where from | Licence |
|---|---|---|---|
| `glim.webp` | Glim, a little lantern firefly: twelve faces and three wing beats | our own design, made in Blender by `scripts/dex/blender/build_glim.py`, laid on one sheet by `pack_glim.py` | self-made |
| `light.ogg` | the shimmer when a hologram is drawn | sine waves and a little noise, `scripts/dex/voice/make_light.py` | self-made |
| `talks.json` | what Glim says, when each word starts, its mouth | written in `scripts/dex/voice/lines.json`, from what the game says about each titan | self-made |
| `voice/<titan>/<tab>-<n>.ogg` | Glim's voice, one sentence a file (one that fits several titans is there once, under the first of them) | spoken by Kokoro v1.0 (hexgrad), voice `af_heart`, by `scripts/dex/voice/make_voice.py`; then played 10 % higher and faster | Apache 2.0 (the model and its voices) |

**The voice.** Kokoro-82M is a free, open speech model (https://huggingface.co/hexgrad/Kokoro-82M, licence Apache 2.0). The files used are
`kokoro-v1.0.onnx` and `voices-v1.0.bin` from https://github.com/thewh1teagle/kokoro-onnx, release `model-files-v1.0`. Only the
sound it made is in the game, not the model.
