---
name: course-video-lesson
description: Produce a complete branded video lesson package for any course or certification topic - full 16:9 slide video, two 9:16 YouTube Shorts, local AI voice narration, word-highlight captions, title clip, end card, voice-over text with timeline, captions, a detailed chapter guide PDF/Word with build prompts, and YouTube titles and descriptions. Use this whenever the user asks for a lesson, chapter or module video, the next lesson (e.g. "do CCAR-F 1.2"), course slides, Shorts for a lesson, a voice-over script with timings, or a chapter guide, even if they do not name the skill or list every deliverable.
---

# Course video lesson

One run produces one lesson's full package. Run unattended: no approval stops. The user reviews at the end.
The single exception: if the official syllabus or sample material for a course is missing, ask before writing.

## Fixed decisions (the user already made these; do not re-ask)
- Audience: working developers and architects, unless the course clearly needs another. Spoken English; code in TypeScript.
- Free course, published on YouTube and Skool.
- **Voice, in this order:** (1) the presenter's recordings in `<lesson>/audio/<video name>.mp3|wav|m4a`; (2) a local TTS
  service with the profile's cloned voice (Voicebox or an OpenAI-compatible server on localhost); (3) silent videos plus
  `recording-script-<name>.txt` for the presenter to record. Never use a cloud voice service, and never switch to a stock
  voice without asking. `NO_TTS=1` forces silent.
- **Word-highlight captions** on voiced videos: the spoken word turns orange. Deliver both clean and captioned files.
- Publishing order: title clip, then the on-camera intro, then the slide video.
- Every video gets its own `intro-script-<name>.txt` for the presenter to read on camera (the `intro` field in lesson.json).
- Still photo in a circle on the slides; logo and website on an end card.
- **Colours are random per lesson** (`assets/themes.json`: navy, forest, plum, graphite, ocean, wine). A new lesson gets one that
  sibling lessons have not used; it is saved in `<lesson>/theme.json`, so reruns keep it. Slides, title clips, end card and guide
  PDF match; the logo, photo and orange caption highlight do not change. Pin one with `"theme": "<name>"` in lesson.json.
  Name the chosen theme in the report.
- **Use screenshots wherever they help** (a UI, a settings screen, terminal output, a diagram in official docs), on slides, in
  Shorts and in the chapter guide. **The one rule: no face in any screenshot** (photos, avatars, video frames, drawings).
  build.py rejects any image in `shots/` where a face is detected; also look at every image yourself, since tiny avatars can
  be missed. Crop the face out or drop the shot. The presenter's photo circle and logo are branding, not screenshots.
  Capture public pages with `scripts/shoot.cjs`, or capture the product itself if it is installed. Never take them from
  third-party courses, videos or articles. Record each origin in `shots/sources.json`; slides show it. Skip or crop anything
  showing secrets or personal data. If nothing suitable exists, say so in the report; never mock up a fake screenshot.
- Branding comes from a profile folder (default `assets/profiles/dhimahi/`). For another brand, copy that folder, edit
  `profile.json`, logo and photo, and pass its path to the scripts.

## Workflow
1. **Identify** the course, domain, lesson number and title. Look for the syllabus, sample courses and earlier lessons in the project.
   Match earlier lessons' style and numbering.
2. **Research** using `references/guide-and-research.md`. While researching, list the screens worth showing and capture them
   into `<lesson>/shots/`; open each image and check it is legible, current, and has no face.
3. **Write** `<course folder>/course/lesson-<id>/lesson.json` (full lesson and both Shorts, each with its on-camera `intro`; choose what each Short
   contains from the lesson's purpose, not a fixed exam pattern: see section 4 of the format) using `references/lesson-format.md`.
4. **Write** `chapter-guide.md` beside it.
5. **Build** everything: `scripts/make.sh <lesson_dir> [profile_dir]`. Run it in the background. Narrating a long lesson on a CPU takes a
   long time; only changed sentences are redone on a rerun. Read `references/voice.md` if the voice step fails.
   - `LISTEN TO THESE` lists sentences whose audio may not match the script. Report them; reword and rerun if clearly wrong.
   - `FIX THESE` lists bad cues, over-long Shorts or titles. `LAYOUT PROBLEMS` lists overflowing slides. Fix lesson.json and rerun.
6. **Look** at the output: grab frames from each video with ffmpeg and view a few PDF pages. Check nothing is cut off or half revealed.
7. If the videos came out silent, ask the presenter to record each `recording-script-<name>.txt` into `audio/<name>.mp3`,
   then rerun make.sh: slides, question countdowns and highlighted captions follow the recording. No pauses needed for questions.
8. **Report** briefly: files, real lengths, what was not verified, and what the user must do (record intro, add voice, check claims).

## Outputs in the lesson folder
`build/lesson-<id>-{full,<shorts>}{,-captioned}.mp4` (voiced), `build/lesson-<id>-{full,<shorts>}-silent.mp4`, `build/lesson-<id>-title-{wide,vertical}.mp4`, `build/*.srt`,
`voiceover-<name>.md/.docx`, `recording-script-<name>.txt`, `intro-script-<name>.txt`, `youtube-titles-descriptions.md`, `chapter-guide.pdf/.docx`.

## Things that went wrong before
- Planned lengths from section timings were too optimistic. Trust build.py's figures, which use the narration text.
- Shorts over 3 minutes are not Shorts. Trim content; do not split unless asked.
- "Key takeaways" means a full summary section in the guide, not only a cheat card.
- Do not infer anything the user has not said; state assumptions in the report.
- Never deliver a lesson without intro scripts. build.py fails if any video lacks `intro`. Name the `intro-script-*.txt` files in the report. Keep intro recordings out of `audio/`.
- Without voice, times are planned from the profile's speaking rate; say clips may need nudging. With voice, they are real.
- Cloned AI speech can mispronounce or garble. Tell the user to listen before publishing.

## Requirements
macOS with Google Chrome (or set CHROME_PATH), python3, node, ffmpeg (with libass), pandoc; for voice, a local TTS service and
`whisper-cli` with an English model. puppeteer-core installs itself on first run.
