"""Colour combination for a lesson: picked at random once, then kept in <lesson>/theme.json."""
import json, pathlib, random, re

THEMES = json.loads((pathlib.Path(__file__).resolve().parent.parent / "assets/themes.json").read_text())
CLASSIC = THEMES["navy"]  # the colours written in the stylesheets
SLOTS = ("bg1", "bg2", "code", "accent", "good", "muted")

def _saved(folder):
    try: return json.loads((folder / "theme.json").read_text())["name"]
    except (OSError, KeyError, ValueError): return None

def choose(lesson, requested=None):
    """requested (lesson.json "theme") wins, then the saved choice. A new lesson gets a random theme
    that sibling lessons have not used yet; a lesson built before themes existed stays navy."""
    name = requested or _saved(lesson)
    if not name and (lesson / "build/manifest.json").exists(): name = "navy"
    if not name:
        used = {_saved(d) for d in lesson.parent.iterdir() if d.is_dir() and d != lesson}
        name = random.choice([n for n in THEMES if n not in used] or list(THEMES))
    if name not in THEMES: raise SystemExit(f"unknown theme '{name}'; choose from: {', '.join(THEMES)}")
    (lesson / "theme.json").write_text(json.dumps({"name": name, **THEMES[name]}) + "\n")
    return name

def recolour(css, name):
    """One pass, so a new colour is never replaced a second time."""
    swap = {CLASSIC[s]: THEMES[name][s] for s in SLOTS}
    swap["#7cc0ba"] = THEMES[name]["doc_light"]
    return re.sub("|".join(swap), lambda m: swap[m[0]], css)
