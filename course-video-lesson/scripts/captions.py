"""Word-highlight captions (ASS) from [(word, start, end)] per sentence."""
WIDE = dict(size=(1920, 1080), font=54, left=200, right=340, bottom=42, max_words=8, max_chars=46)
TALL = dict(size=(1080, 1920), font=72, left=70, right=70, bottom=430, max_words=4, max_chars=24)

def phrases(words, style):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= style["max_words"] or len(" ".join(x[0] for x in cur + [w])) > style["max_chars"]):
            out.append(cur); cur = []
        cur.append(w)
        if w[0][-1] in ".?!:," and len(cur) >= 2: out.append(cur); cur = []
    if cur: out.append(cur)
    return out

def stamp(s):
    cs = round(s * 100); return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

def ass(sentences, vertical, highlight="#ffb454"):
    st = TALL if vertical else WIDE
    bgr = highlight[5:7] + highlight[3:5] + highlight[1:3]
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {st['size'][0]}
PlayResY: {st['size'][1]}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: C,Helvetica,{st['font']},&H00FFFFFF,&H00FFFFFF,&H00180C08,&H80000000,1,0,0,0,100,100,0,0,1,4,1,2,{st['left']},{st['right']},{st['bottom']},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    groups = [g for words in sentences for g in phrases(words, st)]
    for n, group in enumerate(groups):
        # hold the last word briefly, but never into the next caption: overlaps stack on screen
        limit = groups[n + 1][0][1] if n + 1 < len(groups) else float("inf")
        for i, (_, start, end) in enumerate(group):
            until = group[i + 1][1] if i + 1 < len(group) else min(end + 0.12, limit)
            text = " ".join(f"{{\\c&H{bgr}&}}{w}{{\\r}}" if k == i else w for k, (w, _, _) in enumerate(group))
            if until - start > 0.005: lines.append(f"Dialogue: 0,{stamp(start)},{stamp(until)},C,,0,0,0,,{text}")
    return head + "\n".join(lines) + "\n"
