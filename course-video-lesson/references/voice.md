# Voice

## The presenter's recordings
One file per video in `<lesson>/audio/`, named `full`, `short-a`, `short-b` (mp3, wav or m4a), reading `recording-script-<name>.txt`.
A file that matches less than 70% of its script is rejected.

## Local TTS

Brand profile: `"tts": {"service": "voicebox", "url": "http://127.0.0.1:17493", "app": "Voicebox", "voice": "<profile name>", "engine": "luxtts", "device": "cpu"}`.
For another local server with an OpenAI-style `/v1/audio/speech`: `"service": "openai"`, `voice`, `engine` (model name).
Only localhost addresses are accepted. `tts.py` exits 3 when there is no service, voice or working engine.

## Creating a voice profile (Voicebox)
Only clone a voice whose owner asked for it. Needs a clean 10-30 s clip and its exact transcript:
`POST /profiles {"name", "voice_type": "cloned", "language": "en"}`, then `POST /profiles/{id}/samples` (multipart `file`, `reference_text`).

## Known problems (Voicebox 0.7.3 on an Intel Mac)
- It reports the graphics card as "Apple Silicon". LuxTTS then fails with `unsupported autocast device_type 'mps'`: use `"device": "cpu"`
  (the script restores the app's previous setting afterwards).
- Chatterbox (the profile default, best quality) fails with `torch has no attribute 'xpu'` on either device, so today the
  voice step ends in silent videos. Retry after a Voicebox update.
- LuxTTS runs but drops opening words, rushes, and garbles short sentences. Not good enough to publish.
- Kokoro is reliable and fast but has only stock voices: use it only if the presenter chooses it
  (a `preset` profile with `preset_engine: kokoro`, and set `voice` and `engine` to match).
- LuxTTS on CPU also needs `openai/whisper-tiny` in `~/.cache/huggingface/hub`; the app does not fetch it by itself
  (`huggingface-cli download openai/whisper-tiny`).
- `require_downloaded` errors mean a model file is missing, not that the text is wrong.

## Word timing
`whisper-cli` transcribes the generated audio, in packs of about 28 s, and timings are mapped onto the script's words.
Set `WHISPER_MODEL` or `tts.whisper_model` if the model is elsewhere.
