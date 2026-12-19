#!/usr/bin/env python3
"""Narrate lesson.json with a LOCAL TTS service and time every word with whisper-cli.
Usage: tts.py <lesson_dir> [profile_dir]     Exit 3 = no local service/voice: build silently instead.
Cached per sentence in build/audio/, so only changed sentences are generated again."""
import atexit, difflib, hashlib, json, os, pathlib, platform, shutil, subprocess, sys, time, urllib.request, wave
from concurrent.futures import ThreadPoolExecutor
from common import align, sentences, spoken, tokens, whisper_model

skill = pathlib.Path(__file__).resolve().parent.parent
lesson = pathlib.Path(sys.argv[1]).resolve()
prof = json.loads(((pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else skill / "assets/profiles/dhimahi") / "profile.json").read_text())
cfg = prof.get("tts")
def skip(why): print(f"NO VOICE: {why}"); sys.exit(3)
if not cfg: skip("the brand profile has no tts section")
base = cfg["url"].rstrip("/")
if not base.startswith(("http://127.0.0.1", "http://localhost")): skip("only local services are allowed")

def call(path, body=None, timeout=1800):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r: return r.read()

def reachable():
    try: call("/health", timeout=10); return True
    except Exception: return False

if cfg["service"] == "voicebox":
    if not reachable() and cfg.get("app") and platform.system() == "Darwin":
        subprocess.run(["open", "-g", "-a", cfg["app"]], check=False)
        for _ in range(60):
            if reachable(): break
            time.sleep(1)
    if not reachable(): skip(f"Voicebox is not answering at {base}")
    voice = next((p for p in json.loads(call("/profiles")) if p["name"] == cfg["voice"]), None)
    if not voice: skip(f"Voicebox has no voice profile named {cfg['voice']}")
    if cfg.get("device"):  # set for this run only, then put the user's choice back
        def device(value=None):
            req = urllib.request.Request(base + "/settings/generation", method="PUT" if value else "GET",
                                         data=json.dumps({"device_preference": value}).encode() if value else None, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)["device_preference"]
        previous = device(); device(cfg["device"]); atexit.register(device, previous)

model = whisper_model(cfg)
if not shutil.which("whisper-cli") or not model: skip("whisper-cli or its model is missing (needed to time the words)")

class EngineError(Exception): pass

def generate(text, wav, seed):
    if cfg["service"] == "openai":  # any OpenAI-compatible local server
        raw = call("/v1/audio/speech", {"model": cfg["engine"], "voice": cfg["voice"], "input": text, "response_format": "wav"})
    else:
        job = json.loads(call("/generate", {"profile_id": voice["id"], "text": text, "engine": cfg["engine"], "seed": seed, "require_downloaded": True}))
        while job["status"] not in ("completed", "failed"):
            time.sleep(2); job = json.loads(call(f"/history/{job['id']}"))
        if job["status"] == "failed": raise EngineError(job.get("error"))
        raw = call(f"/audio/{job['id']}")
        urllib.request.urlopen(urllib.request.Request(f"{base}/history/{job['id']}", method="DELETE"), timeout=30).close()  # keep the app's history clean
    tmp = wav.with_suffix(".raw"); tmp.write_bytes(raw)
    # one common format, with leading and trailing silence trimmed
    trim = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-af", f"{trim},areverse,{trim},areverse", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)], check=True)
    tmp.unlink()

def length(wav):
    with wave.open(str(wav)) as w: return w.getnframes() / w.getframerate()

def transcribe(pack, n):
    """Whisper costs about the same for 3 seconds as for 28, so sentences are joined and heard together."""
    joined = store / f"pack{n}.wav"; spans, at = [], 0.0
    with wave.open(str(joined), "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(48000)
        for wav in pack:
            with wave.open(str(wav)) as w: out.writeframes(w.readframes(w.getnframes()))
            out.writeframes(bytes(int(0.6 * 48000) * 2))
            spans.append((wav, at, at + length(wav))); at += length(wav) + 0.6
    small, base_name = store / f"pack{n}.16k.wav", store / f"pack{n}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(joined), "-ar", "16000", str(small)], check=True)
    subprocess.run(["whisper-cli", "-m", str(model), "-f", str(small), "-t", "6", "-ml", "1", "-sow", "-oj", "-of", str(base_name)], check=True, capture_output=True)
    words = json.loads(pathlib.Path(f"{base_name}.json").read_text(errors="replace"))["transcription"]
    for f in (joined, small, pathlib.Path(f"{base_name}.json")): f.unlink()
    result = {wav: [] for wav in pack}
    for w in words:
        start, end = w["offsets"]["from"] / 1000, w["offsets"]["to"] / 1000
        wav, a, b = min(spans, key=lambda s: max(s[1] - start, start - s[2], 0))
        result[wav] += [(tk, max(start - a, 0), min(max(end - a, 0), b - a)) for tk in tokens(w["text"])]
    return result

def listen(wavs):
    """{wav: [(token, start, end)]} as heard by whisper."""
    packs, size = [[]], 0.0
    for wav in wavs:
        if packs[-1] and size + length(wav) > 28: packs.append([]); size = 0.0
        packs[-1].append(wav); size += length(wav) + 0.6
    heard = {}
    with ThreadPoolExecutor(2) as pool:
        for part in pool.map(transcribe, packs, range(len(packs))): heard.update(part)
    return heard

spec = json.loads((lesson / "lesson.json").read_text())
store = lesson / "build/audio"; store.mkdir(parents=True, exist_ok=True)
todo = []
for video in spec["videos"]:
    for s in video["slides"] + [{"narration": video.get("end_narration", [])}]:
        parts = s.get("narration", [])
        for p in [parts] if isinstance(parts, str) else parts:
            if isinstance(p, str): todo += [x for x in sentences(p) if x not in todo]
items = []
for written in todo:
    said = spoken(written, spec.get("say", {}))
    key = hashlib.sha1(f"{cfg['service']}|{cfg['voice']}|{cfg['engine']}|{said}".encode()).hexdigest()[:16]
    items.append((written, said, store / f"{key}.wav", store / f"{key}.json"))
pending = [i for i in items if not (i[2].exists() and i[3].exists())]
if pending:  # fail early and cleanly if the engine cannot run on this machine
    probe = store / "probe.wav"
    try: generate("This is a short test of the voice.", probe, 7); probe.unlink()
    except (EngineError, OSError) as error: skip(f"the {cfg['engine']} engine does not work here: {str(error)[:200]}")
best = {}
for seed in (7, 21, 99):  # regenerate the sentences whose audio does not say what was asked
    if not pending: break
    takes = {}
    for n, (written, said, wav, meta) in enumerate(pending, 1):
        take = wav.with_suffix(f".{seed}.wav"); started = time.time()
        generate(said, take, seed); takes[wav] = take
        print(f"[{n}/{len(pending)}] {length(take):.1f}s audio in {time.time() - started:.0f}s", flush=True)
    heard = listen(list(takes.values()))
    for written, said, wav, meta in pending:
        take = takes[wav]; words, score = align(written, said, heard[take], length(take))
        if wav not in best or score > best[wav][0]: best[wav] = (score, take, length(take), words)
    for written, said, wav, meta in [i for i in pending if best[i[2]][0] >= 0.8 or seed == 99]:
        score, take, dur, words = best[wav]
        take.replace(wav); meta.write_text(json.dumps({"dur": dur, "words": words, "score": score}))
    pending = [i for i in pending if best[i[2]][0] < 0.8 and seed != 99]
index, weak = {}, []
for written, said, wav, meta in items:
    data = json.loads(meta.read_text())
    if data["score"] < 0.8: weak.append(f"{data['score']:.0%}  {written}")
    index[written] = {"wav": str(wav), **data}
for extra in store.glob("*.*.wav"): extra.unlink()
if len(weak) > max(2, len(index) // 10):
    (store / "index.json").unlink(missing_ok=True)
    print("\n".join(weak[:10])); skip(f"{len(weak)} of {len(index)} sentences came out wrong, so this voice is not good enough to publish")
(store / "index.json").write_text(json.dumps(index))
if weak: print("LISTEN TO THESE (audio may differ from the script):\n- " + "\n- ".join(weak))
print(f"voice ready: {len(index)} sentences, {sum(v['dur'] for v in index.values()) / 60:.1f} minutes")
