# Source Media Extraction & Visual Integration

> Load this reference during Step 0 whenever the input (or an existing folder) references an **article/blog URL**, **GitHub repository**, or **video file/URL**, and during Stage 2 (`cover.svg`) and Stage 4 (`carousel-creator`) when `assets/` contains extracted images.

---

## 1. Source Type Detection

Check the input argument (and, in Mode A, existing folder files) for source media references:

| Input Signal | Source Type | Extraction Strategy |
|---|---|---|
| `http(s)://github.com/<owner>/<repo>...` or `raw.githubusercontent.com/...` or local git repo path | **GitHub Repository** | Parse `README.md`, inspect `docs/`, `assets/`, `images/`, `media/`, `screenshots/`, resolve relative/blob URLs to raw files |
| `http(s)://...` (blog, Substack, Medium, docs, news) or local `.html` / `.md` article | **Article / Web Page** | Parse `<article>` / `<main>` images & markdown `![alt](url)`, fallback to `og:image` / `twitter:image` |
| `.mp4`, `.mov`, `.mkv`, `.webm` path or YouTube / Loom / Vimeo URL | **Video** | Download if URL (`yt-dlp`), sample timeline frames with `ffmpeg`, select **face-free** UI/diagram/code frames |
| Plain text topic/idea with no URL, repo, or video | **Text Only** | Skip extraction; use pure vector SVG graphics in Stage 2 and Stage 4 |

If multiple sources are provided (e.g., a blog post linking to a GitHub repo and demo video), extract from all available sources and curate the strongest 1–6 visuals.

---

## 2. Extraction Workflows by Source Type

Create `{FOLDER_PATH}/assets/` only when candidate images are actually found and kept.

### A. Article / Web Page Extraction

1. **Fetch the page HTML** (or read local `.html` / `.md` file):
   ```bash
   curl -sL --max-time 20 -A "Mozilla/5.0" "<ARTICLE_URL>" -o /tmp/cp_article.html
   ```
   *(If `curl` is blocked by Cloudflare/JS rendering, use web-fetch or Playwright/browser inspection if available; never stall the pipeline if a site blocks automated fetches.)*
2. **Extract candidate image URLs in priority order**:
   - **Priority 1 — Body visuals:** `<img>` tags inside `<article>`, `<main>`, `[role="main"]`, or markdown `![alt](url)` (also check `data-src`, `data-original`, and largest entry in `srcset`). Capture the `alt` text and nearby `<figcaption>` for context.
   - **Priority 2 — Social hero fallback:** `<meta property="og:image">` and `<meta name="twitter:image">` if body images are absent or unusable.
3. **Resolve relative URLs** against the page base URL (`urllib.parse.urljoin`).
4. **Filter out low-value / noisy URLs before or after downloading**:
   - Skip `data:image/svg+xml` tiny placeholders, `1x1` tracking pixels, analytics beacons, favicon/apple-touch-icon, author headshots/avatars (`avatar`, `profile`, `gravatar`), social share icons, and ad networks.
   - Skip images whose rendered or actual dimensions are smaller than **200×150 px** (unless it is a crisp vector `.svg` diagram).
5. **Download and normalize** into `{FOLDER_PATH}/assets/` as `article-1.<ext>`, `article-2.<ext>`, etc.

### B. GitHub Repository Extraction

1. **Locate README & visual folders**:
   - Convert `https://github.com/<owner>/<repo>` → fetch `README.md` from `main`, falling back to `master` (or query `https://api.github.com/repos/<owner>/<repo>/readme` and `.../git/trees/HEAD?recursive=1`).
   - Also check repository directories commonly holding diagrams/screenshots: `docs/`, `assets/`, `images/`, `img/`, `media/`, `screenshots/`, `.github/`.
   - If a local repo path was given, inspect `README.md` and those directories directly on disk.
2. **Extract candidate images from README & HTML blocks**:
   - Match both markdown `![alt](path)` and HTML `<img src="path">` tags.
   - **Convert GitHub URLs to raw image URLs:**
     - Relative path `./assets/arch.png` or `docs/ui.png` → `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>`
     - Blob URL `https://github.com/<owner>/<repo>/blob/<branch>/<path>` → `https://raw.githubusercontent.com/<owner>/<repo>/<branch>/<path>`
3. **Filter out badges & avatars**:
   - Skip `img.shields.io`, `shields.io`, `badgen.net`, `badge.fury.io`, `codecov.io`, `coveralls.io`, `github.com/.../workflows/.../badge.svg`, `contrib.rocks`, `avatars.githubusercontent.com`, and `star-history` badges if tiny.
   - Prefer architecture diagrams, UI screenshots, terminal output captures, charts, and workflow visuals.
4. **Handle animated GIFs (`.gif`)**:
   - Many GitHub READMEs showcase demos as `.gif` files. Keep the `.gif` if useful for social uploads, AND extract a sharp static keyframe (`.png`) for SVG/PDF embedding:
     ```bash
     magick "assets/repo-demo.gif[0]" "assets/repo-demo-frame.png"
     # Or pick a representative middle frame with ffmpeg:
     ffmpeg -y -i "assets/repo-demo.gif" -vf "select=eq(n\,10)" -vframes 1 "assets/repo-demo-frame.png"
     ```
5. **Fallback**: If the README has zero non-badge images, check `docs/` or repo files for `.png`/`.jpg`/`.svg` diagrams; if none exist, skip cleanly.

### C. Video File / Video URL Extraction

Follow the face-free extraction workflow (aligned with `carousel-creator`):

1. **Acquire or locate the video**:
   - Local file (`.mp4`, `.mov`, `.mkv`, `.webm`): use directly.
   - Video URL (YouTube, Loom, etc.): if `yt-dlp` is available, download a clean MP4 (or extract metadata + thumbnail if download is unavailable/restricted):
     ```bash
     yt-dlp -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best" \
       -o "{FOLDER_PATH}/assets/review/source-video.mp4" "<VIDEO_URL>"
     ```
2. **Sample timeline frames for inspection**:
   ```bash
   mkdir -p "{FOLDER_PATH}/assets/review"
   ffmpeg -y -i "<VIDEO_PATH>" -vf "fps=1/10,scale=640:-1" "{FOLDER_PATH}/assets/review/thumb_%03d.png"
   ```
   *(For short videos <60s, use `fps=1/3` or scene detection `select='gt(scene,0.25)'`.)*
3. **Select 2–6 high-signal, FACE-FREE frames**:
   - Inspect sampled thumbnails (via `read_file` on key frames or a contact sheet) and pick moments showing:
     - Software UI, dashboards, or product demos
     - Code editors, terminal commands, or benchmark outputs
     - Architecture diagrams, slide charts, or workflow graphs
   - **Face-Free Rule:** Strictly avoid talking-head frames. If a critical UI/code frame has a small corner webcam/PiP bubble, crop out the webcam corner with `magick` or `ffmpeg`:
     ```bash
     magick "{FOLDER_PATH}/assets/video-frame-1.png" -gravity NorthWest -crop 80%x100%+0+0 +repage "{FOLDER_PATH}/assets/video-frame-1.png"
     ```
4. **Extract full-resolution PNG frames** at the chosen timestamps:
   ```bash
   ffmpeg -y -ss 00:01:24 -i "<VIDEO_PATH>" -frames:v 1 -q:v 2 "{FOLDER_PATH}/assets/video-frame-1.png"
   ```
5. **Clean up heavy temporary review artifacts** (delete `assets/review/source-video.mp4` if downloaded solely for frame extraction so the output folder stays lightweight, unless the user supplied or requested the video file).

---

## 3. Validation, Format Normalization & Curation

Before using any downloaded/extracted image in SVGs or social posts:

1. **Verify integrity & dimensions**:
   ```bash
   python3 -c "
   import subprocess, pathlib
   for p in sorted(pathlib.Path('{FOLDER_PATH}/assets').glob('*')):
       if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.webp','.gif','.svg'}:
           out = subprocess.check_output(['file', str(p)], text=True).strip()
           print(out)
   "
   ```
   Delete any HTML error pages masquerading as `.png`/`.jpg`, corrupted downloads, or tiny `< 200×150` images.
2. **Convert `.webp` / `.avif` to `.png`** for universal SVG, ImageMagick (`magick`), and social platform compatibility:
   ```bash
   magick "assets/article-1.webp" "assets/article-1.png" && rm "assets/article-1.webp"
   ```
3. **Curate top 1–6 images**: Remove duplicates and low-information banners. Keep only visuals that genuinely strengthen comprehension or proof.
4. **Write `{FOLDER_PATH}/assets/media-guide.md`**:
   Document each kept image cleanly so the creator and downstream stages know where each visual goes:
   - Filename (`assets/<name>.png`)
   - Source (Article section / Repo path / Video timestamp)
   - Dimensions (`W×H`)
   - Description of visual content
   - Recommended usage (`cover.svg`, Carousel slide #, LinkedIn post image, Twitter Thread Tweet N, Skool post, Facebook post)

---

## 4. Embedding Source Images in SVGs (`cover.svg` & Carousel Slides)

### Critical Technical Rules

1. **Use SVG 2 `href="..."`** (NOT `xlink:href="..."` without declaring `xmlns:xlink`), otherwise Python `xml.etree.ElementTree.parse()` will fail with an unbound prefix error.
2. **Use correct relative paths:**
   - Inside `{FOLDER_PATH}/cover.svg` → `href="assets/<filename>"`
   - Inside `{FOLDER_PATH}/slides/{slug}-slide-N.svg` → `href="../assets/<filename>"`
3. **Choose `preserveAspectRatio` intentionally:**
   - Diagrams, architecture charts, terminal screenshots, and UI screens → `preserveAspectRatio="xMidYMid meet"` inside a subtle dark/light frame card (`fill="#0F172A"` or `#FFFFFF` depending on screenshot background) so edges and labels are never cropped off.
   - Editorial hero photos / illustrations → `preserveAspectRatio="xMidYMid slice"` inside a clipped rounded frame.
4. **Verify rasterization:** Run `magick cover.svg /tmp/cover-check.png` (or `python3` + browser preview) after generating `cover.svg` to ensure the embedded image renders cleanly inside the 1000×500 safe zone with zero clipping or broken-image icons.

### Cover Image Split-Showcase Layout (`1200×627`, safe zone `1000×500`)

When a strong landscape/square image exists in `assets/`, use a balanced split layout inside the safe zone (`x: 100..1100`, `y: 63..563`):

```xml
<svg width="1200" height="627" viewBox="0 0 1200 627" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="coverBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B132B"/>
      <stop offset="100%" stop-color="#1C2541"/>
    </linearGradient>
    <clipPath id="coverImgClip">
      <rect x="610" y="105" width="470" height="417" rx="16"/>
    </clipPath>
  </defs>

  <rect width="1200" height="627" fill="url(#coverBg)"/>

  <!-- Left column (safe zone x=100..570): Category pill + Hero insight + @devengoratela -->
  <!-- ... -->

  <!-- Right column (safe zone x=610..1080): Framed source visual -->
  <rect x="610" y="105" width="470" height="417" rx="16" fill="#0F172A"/>
  <image href="assets/source-1.png" x="622" y="117" width="446" height="393"
         preserveAspectRatio="xMidYMid meet" clip-path="url(#coverImgClip)"/>
  <rect x="610" y="105" width="470" height="417" rx="16" fill="none"
        stroke="#FFFFFF" stroke-opacity="0.22" stroke-width="2"/>
</svg>
```

---

## 5. Graceful Fallback Rules

Never fail or stall the pipeline because an image could not be retrieved:

- If a URL is paywalled, 403-blocked, or has no usable non-badge images → log `"No usable source images found (reason)"`, omit `assets/`, and produce crisp pure-vector `cover.svg` and SVG carousel slides.
- If a video has only talking-head footage with no screen shares, diagrams, or demos → skip face-heavy frames and proceed with pure-vector visuals.
- If a partial set succeeds (e.g., 1 hero image from an article), use that 1 image in `cover.svg`, in 1–2 carousel slides, and recommend it in `assets/media-guide.md` for LinkedIn/Twitter/Facebook/Skool.
