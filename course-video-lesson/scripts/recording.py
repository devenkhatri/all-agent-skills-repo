#!/usr/bin/env python3
"""Time the lesson to the presenter's own audio: <lesson_dir>/audio/<video name>.(mp3|wav|m4a).
Usage: recording.py <lesson_dir> [profile_dir]     Exit 3 = no recordings."""
import json, pathlib, subprocess, sys
from common import align, sentences, spoken, tokens, whisper_model

skill = pathlib.Path(__file__).resolve().parent.parent
lesson = pathlib.Path(sys.argv[1]).resolve()
prof = json.loads(((pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else skill / "assets/profiles/dhimahi") / "profile.json").read_text())
spec = json.loads((lesson / "lesson.json").read_text())
files = {f.stem: f for f in sorted((lesson / "audio").glob("*")) if f.suffix.lower() in (".mp3", ".wav", ".m4a")}
if not files: sys.exit(3)
unknown = set(files) - {v["name"] for v in spec["videos"]}
if unknown: raise SystemExit(f"audio/ has files that match no video: {sorted(unknown)}; name them {[v['name'] for v in spec['videos']]}")
model = whisper_model(prof.get("tts", {}))
if not model: raise SystemExit("a whisper model is needed to time a recording; set WHISPER_MODEL")
store = lesson / "build/audio"; store.mkdir(parents=True, exist_ok=True)
index = {}
for video in spec["videos"]:
    name = video["name"]
    if name not in files: print(f"{name}: no recording, will be silent"); continue
    parts = []
    for s in video["slides"] + [{"narration": video.get("end_narration", [])}]:
        n = s.get("narration", [])
        parts += [p for p in ([n] if isinstance(n, str) else n) if isinstance(p, str)]
    script = [x for p in parts for x in sentences(p)]
    full, small = store / f"rec-{name}.wav", store / f"rec-{name}.16k.wav"
    for target, rate in ((full, "48000"), (small, "16000")):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(files[name]), "-ar", rate, "-ac", "1", "-c:a", "pcm_s16le", str(target)], check=True)
    total = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(full)]))
    print(f"{name}: listening to {total / 60:.1f} minutes of audio...", flush=True)
    subprocess.run(["whisper-cli", "-m", str(model), "-f", str(small), "-t", "8", "-ml", "1", "-sow", "-oj", "-of", str(store / name)], check=True, capture_output=True)
    heard = json.loads((store / f"{name}.json").read_text(errors="replace"))["transcription"]
    heard = [(t, w["offsets"]["from"] / 1000, w["offsets"]["to"] / 1000) for w in heard for t in tokens(w["text"])]
    written = " ".join(script)
    words, score = align(written, spoken(written, spec.get("say", {})), heard, total)
    print(f"{name}: recording matches the script {score:.0%}")
    if score < 0.7: raise SystemExit(f"{name}: the recording does not match the script closely enough to time it")
    at = 0
    for i, sentence in enumerate(script):
        mine = words[at:at + len(sentence.split())]; at += len(mine)
        start = max(mine[0][1] - 0.08, words[at - len(mine) - 1][2] if at > len(mine) else 0)
        end = min(mine[-1][2] + 0.15, words[at][1] if at < len(words) else total)
        end = max(end, start + 0.2)
        clip = store / f"rec-{name}-{i:03d}.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{end - start:.3f}", "-i", str(full), "-c:a", "pcm_s16le", str(clip)], check=True)
        index[f"{name}|{sentence}"] = {"wav": str(clip), "dur": end - start, "words": [[w, a - start, b - start] for w, a, b in mine]}
    full.unlink(); small.unlink(); (store / f"{name}.json").unlink()
(store / "index.json").write_text(json.dumps(index))
