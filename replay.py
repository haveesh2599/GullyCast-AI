"""The read-only, shareable scoreboard is drawn entirely from confirmed balls."""
from html import escape
from scoring import score, EVENTS


def replay_card(events, target, bat, bowl, language="en-IN"):
    state = score(events, target, language)
    dark, light, green, muted = "#0a322a", "#f4f8f1", "#d5fa6c", "#a9c9ba"
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" width="1280" height="720" role="img">']
    def rect(x, y, w, h, fill, r=0):
        lines.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}"/>')
    def dot(x, y, r, fill):
        lines.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')
    def stroke(x, y, x2, y2, color, w):
        lines.append(f'<line x1="{x}" y1="{y}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/>')
    def label(x, y, s, size=26, color=light, weight=600, anchor="start"):
        safe = escape("".join(ch for ch in str(s) if ch.isprintable()))
        lines.append(f'<text x="{x}" y="{y}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{safe}</text>')
    rect(0, 0, 1280, 720, dark)
    dot(72, 59, 23, green)
    stroke(79, 37, 64, 81, dark, 3)
    stroke(85, 38, 70, 82, dark, 2)
    label(111, 71, "GullyCast AI", 34, light, 700)
    label(1224, 68, "ONE-OVER CHASE    /    REPLAY", 21, muted, 600, "end")
    stroke(54, 107, 1226, 107, "#31564b", 2)
    label(53, 161, f"{bat}   vs   {bowl}", 28 if len(bat + bowl) < 30 else 22)
    label(48, 309, f"{state['runs']}/{state['wickets']}", 141, light, 700)
    overs = "1.0" if state["legal"] == 6 else f"0.{state['legal']}"
    label(54, 364, f"Overs  {overs}       Target  {target}", 28, muted)
    label(53, 431, state["summary"], 32 if len(state["summary"]) < 32 else 26, green, 700)
    rect(702, 139, 526, 311, "#124538", 24)
    label(736, 183, "RUNS BY DELIVERY", 19, muted)
    label(1192, 183, f"Target  {target}", 19, green, 600, "end")
    top = max(target, state["runs"], 1)
    span = max(6, len(events) + state["left"])
    def xy(n, runs):
        return 747 + round(436 * n / span), 385 - round(158 * runs / top)
    for row in (227, 306, 385):
        stroke(747, row, 1183, row, "#346455", 2)
    ty = xy(0, target)[1]
    for x in range(747, 1184, 18):
        stroke(x, ty, x+7, ty, "#92b35f", 2)
    total = 0
    last = xy(0, 0)
    dot(*last, 6, green)
    for i, event in enumerate(events):
        total += EVENTS[event][0]
        point = xy(i + 1, total)
        stroke(*last, *point, green, 5)
        dot(*point, 8, green)
        if span <= 10:
            label(point[0], 420, event, 19, light, 600, "middle")
        last = point
    label(54, 497, "THIS OVER" if len(events) <= 12 else "LAST 12 CALLS", 19, muted)
    for i, code in enumerate(events[-12:] + [""]*state["left"]):
        x = 231 + 54*i
        bg = {"W":"#ffad96", "Wd":"#ffd28b", "Nb":"#ffd28b", "4":green, "6":green, "":"#31584d"}.get(code, light)
        dot(x, 489, 21, bg)
        if code:
            label(x, 496, code, 19, dark, 700, "middle")
    label(1224, 497, {"en-IN":"ENGLISH", "kn-IN":"KANNADA", "hi-IN":"HINDI"}[language], 19, muted, 600, "end")
    rect(51, 546, 1177, 126, light, 20)
    for i,h in enumerate([14,33,54,28,43,20,9]):
        stroke(87+8*i,609-h//2,87+8*i,609+h//2,"#20654d",4)
    text = state["commentary"]
    label(171, 619, text, min(31, int(1660/max(1,len(text)))), dark, 600)
    return "".join(lines) + "</svg>"
