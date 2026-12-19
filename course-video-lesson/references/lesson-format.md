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
| trap | code?, why, right | 2 |
| shot | image (`shots/x.png`), caption? | 1 (the image); origin comes from `shots/sources.json` |
| question | question, options[[key,text]], answer | none; needs a pause in narration |

## 3. Full lesson (16:9)
Order: objectives, idea in plain language, how it works, worked walkthrough, exam traps (wrong answer, why it tempts, what is right),
2 scenario questions (one "choose two"), key takeaways card, your turn and next lesson.
No live demo section. Exam traps and key takeaways get extra weight. The presenter's on-camera intro is not part of the video.
Aim for 10 to 14 minutes; clarity beats hitting a number.

## 4. Shorts (9:16), two per lesson
- **Cram:** core idea, traps, takeaways, one question.
- **Scenario first:** a scenario and question, every option explained, the idea, the trap, takeaways.
Slides must run under about 2:25 (3:00 limit minus 3s title and 30s intro). build.py rejects longer ones.
Keep walkthroughs out. Vertical slides hold less: at most about 4 rows or cards.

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
