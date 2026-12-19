#!/usr/bin/env python3
"""Join the rendered videos to their narration and burn word-highlight captions. Usage: mux.py <lesson_dir>"""
import json, pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

out = pathlib.Path(sys.argv[1]).resolve() / "build"
def ff(*a): subprocess.run(["ffmpeg", "-y", "-v", "error", *a], check=True, cwd=out)
def one(v):
    silent, final = v["file"], v["file"].replace("-silent", "")
    if v["name"].startswith("title"):  # a silent track, so it joins cleanly with the intro
        ff("-i", silent, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-shortest", "-c:v", "copy", "-c:a", "aac", "with-audio.tmp." + v["name"] + ".mp4")
        (out / f"with-audio.tmp.{v['name']}.mp4").replace(out / silent); return
    if not v.get("voice"): return
    ff("-i", silent, "-i", v["voice"], "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", final)
    captioned = final.replace(".mp4", "-captioned.mp4")
    ff("-i", final, "-vf", f"ass={v['captions']}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", captioned)
    print("voiced", final, "and", captioned)
with ThreadPoolExecutor(3) as pool: list(pool.map(one, json.loads((out / "manifest.json").read_text())))
