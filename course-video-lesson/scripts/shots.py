"""Screenshots live in <lesson>/shots/ with their origin in shots/sources.json. None may show a face."""
import json, pathlib, subprocess

KINDS = (".png", ".jpg", ".jpeg", ".webp")

def check(lesson):
    """Return (sources, problems). Every image in shots/ is checked, used on a slide or not."""
    folder = lesson / "shots"
    files = sorted(f for f in folder.glob("*") if f.suffix.lower() in KINDS) if folder.is_dir() else []
    if not files: return {}, []
    try: sources = json.loads((folder / "sources.json").read_text())
    except (OSError, ValueError): sources = {}
    problems = [f"shots/{f.name}: add where it came from to shots/sources.json" for f in files if not sources.get(f.name)]
    run = subprocess.run(["swift", str(pathlib.Path(__file__).with_name("faces.swift")), *map(str, files)], capture_output=True, text=True)
    lines = [l.split("\t", 1) for l in run.stdout.splitlines() if "\t" in l]
    # Fail closed: if the detector did not answer for every file, nothing is approved.
    if len(lines) != len(files):
        return sources, problems + ["face check did not run: " + (run.stderr.strip()[-300:] or "no output")]
    for count, path in lines:
        name = pathlib.Path(path).name
        if count != "0": problems.append(f"shots/{name}: " + ("cannot be read" if count == "unreadable" else "has a face; remove or replace it"))
    return sources, problems

if __name__ == "__main__":
    import sys
    problems = check(pathlib.Path(sys.argv[1]).resolve())[1]
    print("\n".join(problems) or "screenshots ok"); sys.exit(1 if problems else 0)
