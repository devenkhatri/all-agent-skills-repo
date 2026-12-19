# Lesson file and writing rules

## Contents
1. lesson.json  2. Slide types  3. Full lesson  4. Shorts  5. Writing rules

## 1. lesson.json
`assets/example-lesson.json` is a complete, working example that uses every slide type. Copy it and replace the content.
Top level: `course` {name, code?, domain?}, `lesson` {id, title}, `say` (written form -> spoken form), `videos` [..].
Video: `name`, `label`, `format` ("16:9" | "9:16"), `youtube` {title (max 100 chars), description, hashtags}, `end_line`, `end_narration?`, `intro`, `slides`.
`intro` is required on every video. It is the on-camera script, saved as `intro-script-<name>.txt`. Full lesson: under 45s (about 90 words), open with a real
production problem. Shorts: a two-sentence hook, under 15s. Do not invent experiences for the presenter, and do not repeat slide 1.
Slide: `type`, `title`, `kicker?`, `chapter?` (starts a YouTube chapter), `narration` (string, or list mixing strings and {"pause": seconds}), `cues?`.
Cues: one per animated item, in on-screen order; each is a phrase from that slide's narration, or a number of seconds.
Leave `cues` out to spread reveals evenly. Add them where timing matters.

## 2. Slide types
| type | fields | animated items |
|---|---|---|
| bullets | items[] | each item |
| cards | cards[{label?, text, tone: good/bad}] | each card |
| grid | items[], tone? | each tile |
| flow | nodes[] | nodes and arrows (3 nodes = 5) |
| loop | steps[4], hub | 4 steps + hub |
| turns | rows[{who, text, badge?, tone: ai/res/err}] | each row |
| code | code[], cards? | each block and card |
| trap | code?, why, right (a mistake and its fix; set `kicker` to fit) | 2 |
| shot | image (`shots/x.png`), caption?, wide? (true for diagrams over 3:1, so their text stays readable) | 1 (the image); origin comes from `shots/sources.json` |
| question | question, options[[key,text]], answer | none; needs a pause in narration |

## 3. Full lesson (16:9)
Order: objectives, idea in plain language, how it works, worked walkthrough, exam traps (wrong answer, why it tempts, what is right),
2 scenario questions (one "choose two"), key takeaways card, your turn and next lesson.
No live demo section. Exam traps and key takeaways get extra weight. The presenter's on-camera intro is not part of the video.
Aim for 10 to 14 minutes; clarity beats hitting a number.

## 4. Shorts (9:16), two per lesson
The content of the Shorts follows the lesson; there is no fixed pair. First decide what a viewer wants from this lesson, then
pick the two angles below that the material supports best.

| Angle | Use when | Contains |
|---|---|---|
| Exam cram | the course has an exam | core idea, traps, takeaways, one question |
| Scenario first | an exam, or a real decision to get right | scenario and question, each option explained, the idea |
| Quick win | a tool or how-to | the problem, 2 to 4 steps, how to tell it worked |
| Common mistakes | people get something wrong in practice | the mistake, why it happens, the fix |
| One idea | a concept that needs a picture | a plain question, an analogy, a diagram, why it matters |
| Which one? | two or more choices get confused | when to use each, one deciding question |
| What changed | much online advice is out of date | old belief, what is true now, the source |

- Typical pairs: exam course: cram + scenario first. Tool: quick win + common mistakes. Concept: one idea + which one. These
  are starting points, not rules. The user can name the angles; a different angle is fine if the material calls for it.
- **No exam, no exam language.** Outside exam courses, never say exam, trap, or pass; call them mistakes.
- The two Shorts must differ in angle. Each stands alone, opens on its hook and leaves one thing to remember.
- Add a question or a "pause and choose" only where guessing first helps the point; it is not required.
- Include only what the angle needs. Do not fill a slot because another Short had it.
- Give each video's `label` as "Short: <angle>", and name both angles, with the reason, in the report.

Slides must run under about 2:25 (3:00 limit minus 3s title and 30s intro). build.py rejects longer ones.
Keep long walkthroughs out. Vertical slides hold less: at most about 4 rows or cards.

## 5. Writing rules
- Original wording, examples and questions. Third-party courses show what to cover, never what to copy.
- Never reproduce real exam questions (candidates sign a non-disclosure agreement).
- Plain spoken English, short sentences. Put code identifiers in `say` so they read naturally.
- Questions explain every option, right and wrong.
- Say when a walkthrough is only one likely run of a model.
- Invented stories are not presented as the presenter's own experience.

## 6. Screenshots
`shots/sources.json` maps file name to where it came from, e.g. `{"models.png": "docs.example.com/models"}`.
Crop to the part being discussed (`node scripts/shoot.cjs <url> <out.png> [css-selector]`); a full page is unreadable on video,
especially in 9:16. One screenshot per slide; the narration says what to look at. In the chapter guide use
`![Caption. Source: ...](shots/x.png)`. Check for faces on their own with `python3 scripts/shots.py <lesson_dir>`.
