#!/usr/bin/env python3
"""lesson.json + brand profile -> slide decks, planned timelines, voice-over documents, captions, YouTube text.
Usage: build.py <lesson_dir> [profile_dir]      Generates no audio."""
import array, base64, html, json, pathlib, re, shutil, subprocess, sys, wave
import captions, shots, theme
from common import sentences, spoken as to_spoken, tokens

FPS = 30
skill = pathlib.Path(__file__).resolve().parent.parent
lesson = pathlib.Path(sys.argv[1]).resolve()
args = [a for a in sys.argv[1:] if a != "--silent"]
prof_dir = pathlib.Path(args[1]).resolve() if len(args) > 1 else skill / "assets/profiles/dhimahi"
spec = json.loads((lesson / "lesson.json").read_text())
prof = json.loads((prof_dir / "profile.json").read_text())
colours = theme.choose(lesson, spec.get("theme"))  # before build/ is created
print("colour theme:", colours)
out = lesson / "build"; out.mkdir(exist_ok=True)
index_file = out / "audio/index.json"
voice = json.loads(index_file.read_text()) if index_file.exists() and "--silent" not in sys.argv else {}
errors = []
sources, problems = shots.check(lesson)
if problems: raise SystemExit("FIX THESE:\n- " + "\n- ".join(problems))

def data_uri(name, mime): return f"data:{mime};base64," + base64.b64encode((prof_dir / name).read_bytes()).decode()
logo = data_uri(prof["logo"], "image/svg+xml" if prof["logo"].endswith(".svg") else "image/png")
photo = data_uri(prof["photo"], "image/jpeg" if prof["photo"].lower().endswith(("jpg", "jpeg")) else "image/png")

# ---------- slides: every element with class "s" is revealed in order ----------
def items(values, cls="row"): return "".join(f'<div class="s {cls}">{v}</div>' for v in values)
def card(c): return f'<div class="s card {c.get("tone", "")}">' + (f'<b>{c["label"]}</b>' if c.get("label") else "") + f'{c["text"]}</div>'
def body(s):
    t = s["type"]
    if t == "bullets": return items(s["items"], "row num")
    if t == "cards": return "".join(card(c) for c in s["cards"])
    if t == "grid": return '<div class="grid">' + items(s["items"], "tool " + s.get("tone", "")) + "</div>"
    if t == "flow": return '<div class="flow">' + '<i class="s">→</i>'.join(f'<div class="s node">{n}</div>' for n in s["nodes"]) + "</div>"
    if t == "loop": return '<div class="loop"><div class="ring"></div>' + "".join(f'<div class="s st p{i}">{v}</div>' for i, v in enumerate(s["steps"])) + f'<div class="s hub">{s.get("hub", "")}</div></div>'
    if t == "turns": return "".join(f'<div class="s turn {r.get("tone", "")}"><b>{r["who"]}</b><span>{r["text"]}</span>' + (f'<span class="badge">{r["badge"]}</span>' if r.get("badge") else "") + "</div>" for r in s["rows"])
    if t == "code": return "".join(f'<div class="s"><pre>{html.escape(c)}</pre></div>' for c in s["code"]) + "".join(card(c) for c in s.get("cards", []))
    if t == "trap": return (f'<pre>{html.escape(s["code"])}</pre>' if s.get("code") else "") + card({"label": "Why it tempts", "text": s["why"], "tone": "bad"}) + card({"label": "What is right", "text": s["right"], "tone": "good"})
    if t == "shot":
        f = (lesson / s["image"]).resolve()
        if f.parent != lesson / "shots" or not f.is_file(): raise SystemExit(f"screenshot {s['image']}: put the file in the lesson's shots/ folder")
        mime = "jpeg" if f.suffix.lower() in (".jpg", ".jpeg") else f.suffix.lower()[1:]
        note = " · ".join(x for x in (s.get("caption"), "Source: " + sources.get(f.name, "")) if x)
        wide = " wide" if s.get("wide") else ""
        return f'<div class="s shot{wide}"><img src="data:image/{mime};base64,{base64.b64encode(f.read_bytes()).decode()}" alt=""><p>{note}</p></div>'
    if t == "question":
        return f'<p class="q">{s["question"]}</p>' + "".join(f'<div class="opt{" right" if k in s["answer"] else ""}"><b>{k}</b>{v}</div>' for k, v in s["options"]) + '<div class="timer"></div>'
    raise SystemExit(f"unknown slide type: {t}")
def section(s):
    cls = {"trap": "trap", "question": "quiz"}.get(s["type"], "")
    return f'<section class="{cls}"><div class="kick">{s.get("kicker", "")}</div><h1>{s["title"]}</h1>{body(s)}</section>'
def count(markup): return len(re.findall(r'class="s[ "]', markup))

course, les = spec["course"], spec["lesson"]
TITLE = (f'<section class="title"><img src="{logo}"><div class="cert">{course["name"]}' + (f' ({course["code"]})' if course.get("code") else "") + "</div>"
         + (f'<div class="dom">{course["domain"]}</div>' if course.get("domain") else "") + f'<div class="les">LESSON {les["id"]}</div><h1>{les["title"]}</h1></section>')
def end_card(line=""):
    return f'<section class="end"><img src="{logo}"><h1>{prof["company"]}</h1><div class="site">{prof["website"]}</div><p class="note">{line}</p></section>'

def page(name, sections, vertical):
    css = (skill / "assets/deck.css").read_text().replace("#215b6f", prof["brand_color"])
    if vertical: css += (skill / "assets/deck-vertical.css").read_text()
    css = theme.recolour(css, colours)
    (out / f"{name}.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{name}</title><style>{css}</style></head><body><div id="stage">{"".join(sections)}<div id="me"><img src="{photo}" alt=""></div></div></body></html>')

def clock(s): return f"{int(s // 60)}:{int(s % 60):02d}"
def stamp(s):
    ms = round(s * 1000); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
def spoken(text): return to_spoken(text, spec.get("say", {}))
def estimate(sentence):
    """No audio yet: guess each word's time from the speaking rate."""
    said = spoken(sentence); dur = len(said) / prof["chars_per_second"]; words, at = [], 0.0
    for w in sentence.split():
        step = dur * (len(w) + 1) / (len(sentence) + 1); words.append([w, at, at + step]); at += step
    return {"dur": dur, "words": words}
def flat(words): return [(t, a) for w, a, _ in words for t in tokens(w)]
def find(cue, blocks):
    """Time at which the cue phrase starts; a cue may run across a sentence break."""
    want = [t for w in cue.split() for t in tokens(w)]
    heard = [x for _, _, words in blocks for x in flat(words)]
    for i in range(len(heard) - len(want) + 1):
        if [h[0] for h in heard[i:i + len(want)]] == want: return heard[i][1]
def write_voice(path, clips, seconds):
    rate = 48000; track = array.array("h", bytes(int(seconds * rate) * 2))
    for at, wav in clips:
        with wave.open(wav) as w: data = array.array("h", w.readframes(w.getnframes()))
        i = int(at * rate); data = data[:len(track) - i]; track[i:i + len(data)] = data
    with wave.open(str(path), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(track.tobytes())

youtube, manifest = [], []
for video in spec["videos"]:
    name, vertical = video["name"], video["format"] == "9:16"
    sections, timeline, rows, subs, chapters, t0 = [], [], [], [], [], 0.0
    clips, caption_words, voiced = [], [], True
    end = {"type": "end", "narration": video.get("end_narration", []), "title": "End card"}
    for n, s in enumerate(video["slides"] + [end], 1):
        markup = end_card(video.get("end_line", "")) if s["type"] == "end" else section(s)
        parts = s.get("narration", [])
        parts = [parts] if isinstance(parts, str) else parts
        t, blocks, countdown = 0.4, [], None
        for p in parts:
            if isinstance(p, dict):
                countdown = [t, t + p["pause"]]; t += p["pause"]
            else:
                for sentence in sentences(p):
                    clip = voice.get(f"{name}|{sentence}") or voice.get(sentence)
                    if not clip: voiced = False
                    else: clips.append((t0 + t, clip["wav"]))
                    clip = clip or estimate(sentence)
                    words = [[w, t + a, t + b] for w, a, b in clip["words"]]
                    blocks.append((t, t + clip["dur"], words)); t += clip["dur"] + 0.2
        dur = round(max(t + 0.6, 4 if s["type"] == "end" else 2.5) * FPS) / FPS
        total_items = count(markup)
        cues = []
        for c in s.get("cues", []):
            if isinstance(c, (int, float)): cues.append(float(c)); continue
            at = find(c, blocks)
            if at is None: errors.append(f"{name} slide {n}: cue '{c}' is not in the narration")
            else: cues.append(at)
        if not s.get("cues"):  # no cues given: spread the reveals over the narration
            cues = [0.4 + (dur - 1.4) * i / max(total_items, 1) for i in range(total_items)]
        if len(cues) != total_items: errors.append(f"{name} slide {n}: {total_items} animated items but {len(cues)} cues")
        if s["type"] == "question" and not countdown: errors.append(f"{name} slide {n}: a question needs a {{\"pause\": seconds}} before the answer")
        timeline.append({"frames": round(dur * FPS), "cues": cues, "countdown": countdown})
        label = re.sub("<[^>]+>", "", s["title"])
        if s.get("chapter"): chapters.append((t0, s["chapter"]))
        for a, b, words in blocks:
            text = " ".join(w for w, _, _ in words)
            rows.append((t0 + a, f"| {clock(t0 + a)} | {clock(t0 + b)} | {label} | {spoken(text)} |")); subs.append((t0 + a, t0 + b, text))
            caption_words.append([(w, t0 + x, t0 + y) for w, x, y in words])
        if countdown: rows.append((t0 + countdown[0], f"| {clock(t0 + countdown[0])} | {clock(t0 + countdown[1])} | {label} | *(silence: viewer chooses)* |"))
        sections.append(markup); t0 += dur
    page(name, sections, vertical)
    script = []
    for s in video["slides"] + [{"narration": video.get("end_narration", [])}]:
        p = s.get("narration", []); p = [p] if isinstance(p, str) else p
        text = " ".join(spoken(x) for x in p if isinstance(x, str))
        if text: script.append(text)
    (lesson / f"recording-script-{name}.txt").write_text("\n\n".join(script) + "\n")
    (out / f"timeline-{name}.json").write_text(json.dumps(timeline))
    intro = prof["intro_seconds"][video["format"]]
    if video.get("intro"):  # what the presenter reads on camera: written as displayed, not as pronounced
        (lesson / f"intro-script-{name}.txt").write_text(video["intro"].strip() + "\n")
        need = len(spoken(video["intro"])) / prof["chars_per_second"]
        print(f"{name}: intro script, about {need:.0f}s of {intro}s")
        if need > intro: errors.append(f"{name}: intro takes about {need:.0f}s, over the {intro}s allowed; shorten it")
    else: errors.append(f"{name}: no intro script; add \"intro\" to this video in lesson.json")
    if vertical and 3 + intro + t0 > 180:
        errors.append(f"{name}: {clock(t0)} of slides + 3s title + {intro}s intro exceeds the 3:00 Shorts limit; cut about {int((3 + intro + t0 - 180) * prof['chars_per_second'])} characters")
    stem = f"lesson-{les['id']}-{name}"
    md = lesson / f"voiceover-{name}.md"
    md.write_text(f'---\ntitle: "Voice-over: lesson {les["id"]}, {video["label"]}"\n---\n\nTimes are measured from the start of the slide video. Publishing order: 3 second title clip, your intro, then this video. Length: {clock(t0)}.\n\n| Start | End | Slide | Voice-over |\n|--|--|--------|------------------------|\n' + "\n".join(r for _, r in sorted(rows)) + "\n")
    subprocess.run(["pandoc", str(md), "-o", str(md.with_suffix(".docx"))], check=True)
    (out / f"{stem}.srt").write_text("".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{s}\n\n" for i, (a, b, s) in enumerate(subs, 1)))
    entry = {"name": name, "format": video["format"], "file": f"{stem}-silent.mp4"}
    if voiced and clips:
        write_voice(out / f"{stem}-voice.wav", clips, t0)
        (out / f"{stem}.ass").write_text(captions.ass(caption_words, vertical))
        entry.update(voice=f"{stem}-voice.wav", captions=f"{stem}.ass")
    elif clips: errors.append(f"{name}: some sentences have no audio; run the voice step again")
    manifest.append(entry)
    y = video["youtube"]
    block = f'## {video["label"]} ({video["format"]})\n\n**Title**\n\n{y["title"]}\n\n**Description**\n\n{y["description"]}\n'
    if chapters and not vertical:
        block += "\nChapters\n0:00 Introduction\n" + "".join(f"{clock(3 + intro + a)} {c}\n" for a, c in chapters)
    block += f'\n🌐 https://{prof["website"]}\n' + "".join(f"{k}: {u}\n" for k, u in prof["socials"]) + f'\n{prof["disclaimer"]}\n\n{y.get("hashtags", "")}\n'
    if len(y["title"]) > 100: errors.append(f"{name}: YouTube title is over 100 characters")
    youtube.append(block)
    print(f"{name}: {clock(t0)}, {len(sections)} slides, {'voiced' if voiced and clips else 'silent (planned timings)'}")

for fmt in sorted({v["format"] for v in spec["videos"]}):
    name = "title-vertical" if fmt == "9:16" else "title-wide"
    page(name, [TITLE], fmt == "9:16")
    (out / f"timeline-{name}.json").write_text(json.dumps([{"frames": 3 * FPS, "cues": [], "countdown": None}]))
    manifest.append({"name": name, "format": fmt, "file": f"lesson-{les['id']}-{name}.mp4"})
(out / "manifest.json").write_text(json.dumps(manifest))
(lesson / "youtube-titles-descriptions.md").write_text(f'# YouTube: lesson {les["id"]}\n\nChapter times assume a 3s title clip and the default intro length; adjust if your intro differs.\n\n' + "\n---\n\n".join(youtube))
if errors: raise SystemExit("FIX THESE:\n- " + "\n- ".join(errors))
