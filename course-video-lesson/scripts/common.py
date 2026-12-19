"""Shared by tts.py and build.py, so both split and name narration the same way."""
import difflib, os, pathlib, re

def sentences(text, shortest=40):
    """Sentences, with short ones joined to a neighbour: some voices refuse very short input."""
    out = []
    for s in re.split(r"(?<=[.?!:])\s+", " ".join(text.split())):
        if not s: continue
        if out and (len(out[-1]) < shortest or len(s) < shortest): out[-1] += " " + s
        else: out.append(s)
    return out

def spoken(text, say):
    """Script text -> what the voice should read."""
    for k, v in say.items():
        text = text.replace(k, v)
    return " ".join(text.replace("_", " ").split())

def tokens(word):
    return [t for t in re.split(r"[^a-z0-9]+", word.lower()) if t]

def whisper_model(cfg):
    paths = [os.environ.get("WHISPER_MODEL", ""), cfg.get("whisper_model", ""),
             "~/.cache/hyperframes/whisper/models/ggml-base.en.bin", "~/.cache/whisper/ggml-base.en.bin"]
    return next((p for p in (pathlib.Path(x).expanduser() for x in paths if x) if p.is_file()), None)

def align(written, said, heard, dur):
    """Give each written word a time from what was heard. Returns (words, share of spoken tokens recognised)."""
    words = written.split()
    mine = [(i, t) for i, w in enumerate(words) for t in tokens(w)]
    match = difflib.SequenceMatcher(None, [t for _, t in mine], [h[0] for h in heard], autojunk=False)
    times = {}
    for a, b, n in match.get_matching_blocks():
        for k in range(n):
            i = mine[a + k][0]; s, e = heard[b + k][1:]
            times[i] = (min(s, times.get(i, (s, e))[0]), max(e, times.get(i, (s, e))[1]))
    out, i = [], 0
    while i < len(words):
        if i in times: out.append([words[i], *times[i]]); i += 1; continue
        j = i
        while j < len(words) and j not in times: j += 1
        start = out[-1][2] if out else 0.0
        end = max(times[j][0] if j < len(words) else dur, start)
        total = sum(len(w) for w in words[i:j]) or 1
        for w in words[i:j]:
            step = (end - start) * len(w) / total; out.append([w, start, start + step]); start += step
        i = j
    said_tokens = [t for w in said.split() for t in tokens(w)]
    score = difflib.SequenceMatcher(None, said_tokens, [h[0] for h in heard], autojunk=False).ratio()
    return out, score

