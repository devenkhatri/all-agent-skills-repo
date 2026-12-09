# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

A collection of Claude Code skills installable via `npx skills add devenkhatri/all-agent-skills-repo`. Each skill lives in its own subdirectory containing `SKILL.md` (the main instructions) and optional reference files.

## Installing Skills

```bash
# Install all skills
npx skills add devenkhatri/all-agent-skills-repo

# Install a single skill
npx skills add devenkhatri/all-agent-skills-repo/<skill-name>
```

## Available Skills

| Slash Command | Trigger |
|---|---|
| `/carousel-creator` | "Create a carousel about..." / "Make an Instagram carousel" |
| `/codebase-to-course` | "Turn this into a course" / "Teach me how this code works" |
| `/codebase-to-demo` | "Create a demo for this" / "Make a pitch deck from this codebase" |
| `/content-pipeline` | "Run the content pipeline on..." / "Create a LinkedIn + Skool package" / "Repurpose for LinkedIn and Skool" |
| `/excalidraw-diagram` | "Draw a diagram of..." / Default for all diagram requests |
| `/frontend-slides` | "Create a presentation" / "Make slides" |
| `/raw-video-editor` | "Edit this raw video" / "Remove silences and retakes" / "Edit it in the style of this reference" |
| `/readme-to-presentation` | "Turn this GitHub README into slides" / "Create a presentation from this repo" / "Convert README to HTML deck" |
| `/skill-builder` | "Help me build a skill" / "Audit this skill" |
| `/remotion-generator` | "Generate a video" / "Create a video" / "Generate remotion" |
| `/visa-validator` | "Scan visa documents, validate against country checklists, perform gap analysis, and generate approval probability scores" |

## Skill Architecture

Every skill follows this structure:
```
<skill-name>/
├── SKILL.md          # Required: frontmatter + instructions
├── README.md         # Optional: human-facing docs
└── references/       # Optional: supporting files loaded on-demand
    ├── design-system.md
    └── interactive-elements.md
```

**Frontmatter fields in SKILL.md** (YAML block at top):
- `name` — matches directory name, becomes the `/slash-command`
- `description` — controls when Claude auto-invokes the skill; write as "Use when someone asks to [action]..."
- `disable-model-invocation: true` — set for skills with side effects (file generation, API calls)
- `argument-hint`, `context`, `model`, `allowed-tools` — set only when needed

Supporting reference files are **not loaded automatically** — they load only when explicitly referenced from the workflow steps in SKILL.md.

## Skill-Specific Notes

### carousel-creator
- Output: SVG files (1080×1350px, 4:5 ratio) saved to `YYYYMMDD-HHMM/slides/` with a `caption.md`
- CTAs must include "Follow @devengoratela for more"
- Minimum 5 slides; SVG output only — no HTML/CSS/JS wrappers

### codebase-to-demo / codebase-to-course
- Output: single self-contained HTML file (inline CSS/JS, no dependencies except Google Fonts)
- Both skills use the same reference file pattern: `references/design-system.md` and `references/interactive-elements.md`
- `codebase-to-demo` uses Playwright to capture real app screenshots and embeds them as base64; it also calculates API costs in INR (₹) with USD toggle
- `codebase-to-course` targets "vibe coders" (non-CS background); `codebase-to-demo` targets non-technical buyers

### frontend-slides
- Every slide **must** fit in 100vh — never scroll within a slide
- Always read `viewport-base.css` and include its full contents in every generated presentation
- Use `clamp()` for all font sizes and spacing — never fixed px/rem
- Helper scripts: `scripts/extract-pptx.py` (PPTX → content), `scripts/export-pdf.sh`, `scripts/deploy.sh`

### skill-builder
- Runs a 6-round Discovery Interview before writing any files
- See `skill-builder/reference.md` for full frontmatter field reference and advanced patterns
- SKILL.md files should stay under 500 lines; move detailed reference material to supporting files

### remotion-generator
- Checks and installs dependencies (Remotion CLI, FFmpeg) if needed
- Creates Remotion project with YouTube-ready settings (1080p, 60fps, high bitrate)
- Uses reference files: `references/design-system.md` for visual styling, `references/script-format.md` for input format
- Output: MP4 file in current directory with timestamp prefix

### content-pipeline
- Multi-platform package: LinkedIn, Instagram, Twitter, YouTube, Facebook, Skool, Cover Image, and Carousel
- Accepts a topic/idea, article URL, GitHub repo URL/path, video file/URL (generates full suite in `YYYYMMDD-HHMM/`) OR an existing folder path (detects existing files, extracts context, and generates only missing channels into that folder)
- Source-First Visual Inclusion: when given or referencing an article, GitHub repo, or video, always attempts to extract real diagrams, screenshots, and face-free video frames into `assets/` (`assets/media-guide.md`) via `references/source-media.md`, embeds them into `cover.svg` and Stage 4 carousel slides, and falls back gracefully to pure SVG if none are available
- Hyperframes Motion Graphics: Stage 4 instructs `/carousel-creator` to layer abundant, topic-relevant GSAP motion graphics across every slide in `{slug}-hyperframes.mp4` (animated connectors, screenshot callout highlights, stat roll-ups, staggered reveals, kinetic accents) while keeping the `5.0s`/slide constant pace
- Strict Zero Extra Markdown rule: No `**bold**`, `*italic*`, `###`, `---`, or `[links](url)` in copyable post bodies; files must be 100% clean copy-paste ready for native feeds without code fences
- Outputs: `assets/*` (when source media available), `linkedin-post.md`, `cover.svg` + `cover-prompt.md`, `skool-post.md`, `instagram-post.md`, `twitter-post.md` (standalone tweet + thread), `youtube.md` (3 titles, description with timestamps, tags), `facebook-post.md`, and carousel (`slides/`, `caption.md`, `.pdf`, `.mp4`) via `/carousel-creator` subagent
- CTA tone (urgent/educational/inspirational) is inferred and applied consistently across all channels

### raw-video-editor
- **No Python helpers:** everything runs as inline shell in SKILL.md (ffmpeg/ffprobe, shasum, awk) plus the HyperFrames CLI (`npx -y hyperframes` with a Node ≥ 22 found inline via nvm/fnm/volta). The skill has no `scripts/` folder. Claude builds the Level 2 cut plan itself from the transcript (`work/keep.txt` → awk filter graph → ffmpeg)
- **Never modifies the original:** `shasum -a 256` at start, `shasum -c` must print OK before delivery; every ffmpeg write uses `-n` (never overwrite); user B-roll folders are catalogued, never renamed
- Each iteration renders a new `renders/<stem>-edited-vN.mp4`; never overwrite
- 6-level ladder in `references/levels.md`; one pass per round, Level 2 (clean cut) always before overlay passes
- Transcription is `hf transcribe` (whisper.cpp): ~30× realtime on this Intel Mac and it can corrupt Devanagari, so SKILL.md checks for U+FFFD and offers English (`small.en`) or an imported SRT
- Any generated speech uses the creator's cloned voice first: `~/tools/chatterbox/say.py` (voice `voices/deven.wav`; slow on CPU, run in the background); Kokoro `hf tts` only if Chatterbox is missing
- Persistent styles, B-roll catalogs and preferences live in `~/.raw-video-editor/`

### readme-to-presentation
- Accepts GitHub repo URLs (`https://github.com/user/repo`) or raw README URLs
- Auto-converts repo URL to raw URL; tries `main` branch then `master`
- AI-infers slide structure — does NOT create one slide per heading
- Output: single self-contained HTML (inline CSS/JS, no external dependencies except Google Fonts/Fontshare)
- Dark mode is default; toggle button persists preference via `localStorage`
- Navigation: keyboard arrow keys + on-screen buttons + clickable dot indicators
- Reference files: `references/design-system.md` (CSS tokens, fonts, slide specs, syntax highlighting)
- Style can be overridden by user: `minimal`, `bold`, `techy`, `corporate`, `elegant`, `colorful`

## Output Conventions

- `carousel-creator` → `YYYYMMDD-HHMM/` in current directory
- `codebase-to-demo` → `<project-name>-demo.html` in current directory
- `codebase-to-course` → `<project-name>-course.html` in current directory
- `content-pipeline` → `YYYYMMDD-HHMM/` (or existing folder) containing `assets/` (when source media available), `linkedin-post.md`, `cover.svg`, `cover-prompt.md`, `skool-post.md`, `instagram-post.md`, `twitter-post.md`, `youtube.md`, `facebook-post.md`, plus `slides/`, `caption.md`, and carousel exports (`.pdf`, `.mp4`, `-hyperframes.mp4`) from Stage 4
- `frontend-slides` → single `.html` file in current directory
- `excalidraw-diagram` → `.excalidraw` file in current directory
- `remotion-generator` → `YYYYMMDD-HHMM-video.mp4` in current directory
- `raw-video-editor` → `YYYYMMDD-HHMM-<stem>-edit/` in current directory with `renders/<stem>-edited-vN.mp4`, `edit-plan.md`, `credits.md`, `original.sha256`, `probe.json`, `work/`, `assets/`
- `readme-to-presentation` → `YYYYMMDD-<project-name>-presentation.html` in current working directory
